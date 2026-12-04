from __future__ import annotations

import json
import re
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import asdict, dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Protocol

from jgr.audio import (
    AudioBuild,
    AudioLineArtifact,
    MediaArtifactVersion,
    NemoSynthesisClient,
    VocabularyAudioArtifact,
    VocabularyAudioBuild,
    load_pronunciation_dictionary,
    normalize_audio,
    synthesize_story,
    synthesize_vocabulary,
)
from jgr.io import dump_stable_json, load_book
from jgr.levels import load_level_profile
from jgr.manifest import (
    ArtifactCollisionError,
    advance_manifest,
    install_new_manifest,
    register_artifact,
    sha256_file,
)
from jgr.media_config import (
    FontBundle,
    VideoProfile,
    load_video_profile,
    load_voice_cast,
    validate_voice_cast_against_engine,
)
from jgr.media_qa import (
    FinalQaEvidence,
    LoudnessReport,
    MediaReport,
    QaReport,
    advance_after_final_qa,
    validate_audio_provenance,
    validate_video,
)
from jgr.models import AssetRef, BookSpec, BuildManifest, BuildState, TransitionEvidence
from jgr.nemo import NemoSpeaker
from jgr.subtitles import parse_srt, render_srt
from jgr.text_render import (
    EXACT_CREDIT_TEXT,
    render_cover,
    render_credit,
    render_illustration_frame,
    render_intermission,
    render_scene_frame,
    render_thumbnail,
)
from jgr.timeline import Timeline, TimelineCue, build_timeline
from jgr.validation import validate_book
from jgr.video import VideoBuild, cue_key, install_rendered_artifact, render_book_video
from jgr.vocabulary_render import render_vocabulary_card, render_vocabulary_intro


@dataclass(frozen=True)
class MediaPipelineResult:
    book_id: str
    artifact_version: str
    preview_path: Path
    final_path: Path
    thumbnail_path: Path
    ja_subtitle_path: Path
    zh_tw_subtitle_path: Path
    qa_report: QaReport
    manifest: BuildManifest


class MediaNemoClient(NemoSynthesisClient, Protocol):
    def engine_version(self) -> str: ...

    def speakers(self) -> tuple[NemoSpeaker, ...]: ...


def _require_resolved_directory(path: Path, *, label: str, exists: bool) -> Path:
    if not path.is_absolute():
        raise ValueError(f"{label} must be an absolute resolved path")
    try:
        resolved = path.resolve(strict=exists)
    except OSError as error:
        raise ValueError(f"{label} cannot be resolved: {path}") from error
    if resolved != path:
        raise ValueError(f"{label} must not contain symlinks or unresolved components: {path}")
    if exists and not path.is_dir():
        raise ValueError(f"{label} is not a directory: {path}")
    return path


def _safe_relative_path(root: Path, relative_uri: str, *, exists: bool) -> Path:
    relative = PurePosixPath(relative_uri)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"Artifact path must be relative and cannot traverse parents: {relative_uri}")
    path = root.joinpath(*relative.parts)
    try:
        resolved = path.resolve(strict=exists)
    except OSError as error:
        raise ValueError(f"Artifact path cannot be resolved: {relative_uri}") from error
    if resolved != path:
        raise ValueError(f"Artifact path must not contain symlinks: {relative_uri}")
    return path


def _safe_output_path(destination: Path, *, approved_root: Path) -> Path:
    try:
        destination.relative_to(approved_root)
    except ValueError as error:
        raise ValueError(f"Output path escapes approved root: {destination}") from error
    resolved = destination.resolve(strict=False)
    if resolved != destination or not resolved.is_relative_to(approved_root):
        raise ValueError(f"Output path must not contain symlinks: {destination}")
    return destination


def _prepare_output_directory(directory: Path, *, approved_root: Path) -> None:
    _safe_output_path(directory, approved_root=approved_root)
    directory.mkdir(parents=True, exist_ok=True)
    _safe_output_path(directory, approved_root=approved_root)


def _diagnostic_book_id(book_dir: Path) -> str | None:
    match = re.match(r"^(?P<book_id>[0-9]{4})(?:-|$)", book_dir.name)
    return match.group("book_id") if match is not None else None


def _prepare_diagnostic_directories(
    artifact_root: Path,
    *,
    book_id: str,
    artifact_version: MediaArtifactVersion,
) -> None:
    if re.fullmatch(r"[0-9]{4}", book_id) is None:
        return
    diagnostic_root = artifact_root / "video" / book_id / artifact_version
    _prepare_output_directory(
        diagnostic_root / "build-preview",
        approved_root=artifact_root,
    )
    _prepare_output_directory(
        diagnostic_root / "build-final",
        approved_root=artifact_root,
    )


def _install_text(
    value: str,
    destination: Path,
    staging_root: Path,
    *,
    approved_root: Path,
) -> None:
    candidate = staging_root / destination.name
    candidate.parent.mkdir(parents=True, exist_ok=True)
    candidate.write_text(value, encoding="utf-8")
    _install_candidate(candidate, destination, approved_root=approved_root)


def _install_candidate(
    candidate: Path,
    destination: Path,
    *,
    approved_root: Path,
) -> None:
    _safe_output_path(destination, approved_root=approved_root)
    _prepare_output_directory(destination.parent, approved_root=approved_root)
    _safe_output_path(destination, approved_root=approved_root)
    install_rendered_artifact(candidate, destination)


def _normalize_story(
    build: AudioBuild,
    *,
    artifact_root: Path,
    staging_root: Path,
    profile: VideoProfile,
    artifact_version: MediaArtifactVersion,
) -> AudioBuild:
    normalized: list[AudioLineArtifact] = []
    for line in build.lines:
        destination = (
            artifact_root
            / "audio"
            / build.book_id
            / artifact_version
            / build.pass_name
            / f"{line.line_id}-{line.cache_key}.wav"
        )
        candidate = staging_root / build.pass_name / destination.name
        report = normalize_audio(line.path, candidate, profile)
        _install_candidate(candidate, destination, approved_root=artifact_root)
        query_destination = destination.with_suffix(".query.json")
        if line.query_path.name != query_destination.name or line.path.stem != destination.stem:
            raise ValueError(f"Audio query path identity mismatch for {line.line_id}")
        query_path = _install_normalized_audio_audit(
            source_path=line.path,
            source_query_path=line.query_path,
            normalized_path=destination,
            query_destination=query_destination,
            staging_root=staging_root / build.pass_name / "audit",
            artifact_root=artifact_root,
        )
        normalized.append(
            replace(
                line,
                path=destination,
                query_path=query_path,
                sha256=report.sha256,
                duration_seconds=report.duration_seconds,
                source_path=line.path,
                source_query_path=line.query_path,
                source_sha256=sha256_file(line.path),
            )
        )
    return replace(build, lines=tuple(normalized))


def _install_normalized_audio_audit(
    *,
    source_path: Path,
    source_query_path: Path,
    normalized_path: Path,
    query_destination: Path,
    staging_root: Path,
    artifact_root: Path,
) -> Path:
    try:
        audit_value = json.loads(source_query_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise ValueError(f"Invalid synthesis query audit: {source_query_path}") from error
    if not isinstance(audit_value, dict):
        raise TypeError(f"Invalid synthesis query audit: {source_query_path}")
    source_sha256 = sha256_file(source_path)
    if audit_value.get("schema_version") != 1 or audit_value.get("wav_sha256") != source_sha256:
        raise ValueError(f"Synthesis query audit does not match source WAV: {source_query_path}")
    audit = dict(audit_value)
    audit.pop("wav_sha256", None)
    audit.update(
        {
            "schema_version": 2,
            "source_wav_uri": source_path.relative_to(artifact_root).as_posix(),
            "source_wav_sha256": source_sha256,
            "normalized_wav_uri": normalized_path.relative_to(artifact_root).as_posix(),
            "normalized_wav_sha256": sha256_file(normalized_path),
            "synthesis_query_uri": source_query_path.relative_to(artifact_root).as_posix(),
            "synthesis_query_sha256": sha256_file(source_query_path),
        }
    )
    _install_text(
        dump_stable_json(audit),
        query_destination,
        staging_root,
        approved_root=artifact_root,
    )
    return query_destination


def _normalize_vocabulary(
    build: VocabularyAudioBuild,
    *,
    artifact_root: Path,
    staging_root: Path,
    profile: VideoProfile,
    artifact_version: MediaArtifactVersion,
) -> VocabularyAudioBuild:
    def normalize(artifact: VocabularyAudioArtifact) -> VocabularyAudioArtifact:
        destination = (
            artifact_root
            / "audio"
            / build.book_id
            / artifact_version
            / "vocabulary"
            / f"{artifact.item_id}-{artifact.cache_key}.wav"
        )
        candidate = staging_root / "vocabulary" / destination.name
        report = normalize_audio(artifact.path, candidate, profile)
        _install_candidate(candidate, destination, approved_root=artifact_root)
        query_destination = destination.with_suffix(".query.json")
        if (
            artifact.query_path.name != query_destination.name
            or artifact.path.stem != destination.stem
        ):
            raise ValueError(f"Audio query path identity mismatch for {artifact.item_id}")
        query_path = _install_normalized_audio_audit(
            source_path=artifact.path,
            source_query_path=artifact.query_path,
            normalized_path=destination,
            query_destination=query_destination,
            staging_root=staging_root / "vocabulary" / "audit",
            artifact_root=artifact_root,
        )
        return replace(
            artifact,
            path=destination,
            query_path=query_path,
            sha256=report.sha256,
            duration_seconds=report.duration_seconds,
            source_path=artifact.path,
            source_query_path=artifact.query_path,
            source_sha256=sha256_file(artifact.path),
        )

    return replace(
        build,
        intro=normalize(build.intro),
        items=tuple(normalize(item) for item in build.items),
    )


def _audio_paths(
    timeline: Timeline,
    story_audio: Mapping[str, AudioBuild],
    vocabulary_audio: VocabularyAudioBuild,
) -> dict[str, Path]:
    guided = {line.line_id: line.path for line in story_audio["guided_story"].lines}
    listening = {line.line_id: line.path for line in story_audio["listening_story"].lines}
    vocabulary = {item.item_id: item.path for item in vocabulary_audio.items}
    paths: dict[str, Path] = {}
    for cue in timeline.audio_cues:
        key = cue_key(cue)
        if cue.kind == "guided_story_line" and cue.line_id is not None:
            paths[key] = guided[cue.line_id]
        elif cue.kind == "listening_story_line" and cue.line_id is not None:
            paths[key] = listening[cue.line_id]
        elif cue.kind == "vocabulary_intro":
            paths[key] = vocabulary_audio.intro.path
        elif cue.kind in {"vocabulary_prompt", "vocabulary_reveal"}:
            if cue.vocabulary_index is None:
                raise ValueError(f"Vocabulary cue has no index: {key}")
            paths[key] = vocabulary[f"v{cue.vocabulary_index:02}"]
        else:
            raise ValueError(f"Unsupported audio cue: {key}")
    return paths


def _durable_audio_paths(
    story_audio: Mapping[str, AudioBuild],
    vocabulary_audio: VocabularyAudioBuild,
) -> dict[str, Path]:
    def require_path(path: Path | None, *, logical_name: str) -> Path:
        if path is None:
            raise ValueError(f"Audio provenance is incomplete: {logical_name}")
        return path

    paths = {
        f"audio:guided-story:{line.line_id}": line.path
        for line in story_audio["guided_story"].lines
    }
    paths.update(
        {
            f"audio:listening-story:{line.line_id}": line.path
            for line in story_audio["listening_story"].lines
        }
    )
    paths["audio:vocabulary:intro"] = vocabulary_audio.intro.path
    paths.update(
        {
            f"audio:vocabulary:{item.item_id}": item.path
            for item in vocabulary_audio.items
        }
    )
    paths.update(
        {
            f"audio-query:guided-story:{line.line_id}": line.query_path
            for line in story_audio["guided_story"].lines
        }
    )
    paths.update(
        {
            f"audio-query:listening-story:{line.line_id}": line.query_path
            for line in story_audio["listening_story"].lines
        }
    )
    paths["audio-query:vocabulary:intro"] = vocabulary_audio.intro.query_path
    paths.update(
        {
            f"audio-query:vocabulary:{item.item_id}": item.query_path
            for item in vocabulary_audio.items
        }
    )
    paths.update(
        {
            f"audio-source:guided-story:{line.line_id}": require_path(
                line.source_path,
                logical_name=f"guided-story:{line.line_id}",
            )
            for line in story_audio["guided_story"].lines
        }
    )
    paths.update(
        {
            f"audio-source:listening-story:{line.line_id}": require_path(
                line.source_path,
                logical_name=f"listening-story:{line.line_id}",
            )
            for line in story_audio["listening_story"].lines
        }
    )
    paths["audio-source:vocabulary:intro"] = require_path(
        vocabulary_audio.intro.source_path,
        logical_name="vocabulary:intro",
    )
    paths.update(
        {
            f"audio-source:vocabulary:{item.item_id}": require_path(
                item.source_path,
                logical_name=f"vocabulary:{item.item_id}",
            )
            for item in vocabulary_audio.items
        }
    )
    paths.update(
        {
            f"audio-source-query:guided-story:{line.line_id}": require_path(
                line.source_query_path,
                logical_name=f"guided-story:{line.line_id}",
            )
            for line in story_audio["guided_story"].lines
        }
    )
    paths.update(
        {
            f"audio-source-query:listening-story:{line.line_id}": require_path(
                line.source_query_path,
                logical_name=f"listening-story:{line.line_id}",
            )
            for line in story_audio["listening_story"].lines
        }
    )
    paths["audio-source-query:vocabulary:intro"] = require_path(
        vocabulary_audio.intro.source_query_path,
        logical_name="vocabulary:intro",
    )
    paths.update(
        {
            f"audio-source-query:vocabulary:{item.item_id}": require_path(
                item.source_query_path,
                logical_name=f"vocabulary:{item.item_id}",
            )
            for item in vocabulary_audio.items
        }
    )
    return paths


def _render_frame(
    *,
    book: BookSpec,
    cue: TimelineCue,
    illustration_paths: Mapping[str, Path],
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> None:
    scenes = {scene.id: scene for scene in book.scenes}
    if cue.kind == "cover":
        first_scene = book.scenes[0]
        render_cover(
            book,
            illustration_path=illustration_paths[first_scene.image],
            output_path=output_path,
            font_bundle=font_bundle,
            profile=profile,
        )
    elif cue.kind == "guided_story_line":
        if cue.scene_id is None or cue.line_id is None:
            raise ValueError("Guided story cue is incomplete")
        scene = scenes[cue.scene_id]
        render_scene_frame(
            scene,
            active_line_id=cue.line_id,
            illustration_path=illustration_paths[scene.image],
            output_path=output_path,
            font_bundle=font_bundle,
            profile=profile,
        )
    elif cue.kind == "listening_transition":
        render_intermission(output_path=output_path, font_bundle=font_bundle, profile=profile)
    elif cue.kind == "listening_story_line":
        if cue.scene_id is None:
            raise ValueError("Listening story cue is incomplete")
        scene = scenes[cue.scene_id]
        render_illustration_frame(
            illustration_path=illustration_paths[scene.image],
            output_path=output_path,
            profile=profile,
        )
    elif cue.kind == "vocabulary_intro":
        render_vocabulary_intro(
            output_path=output_path,
            font_bundle=font_bundle,
            profile=profile,
        )
    elif cue.kind in {"vocabulary_prompt", "vocabulary_reveal"}:
        if cue.vocabulary_index is None:
            raise ValueError("Vocabulary cue is incomplete")
        item = book.vocabulary[cue.vocabulary_index - 1]
        render_vocabulary_card(
            item,
            state="prompt" if cue.kind == "vocabulary_prompt" else "reveal",
            index=cue.vocabulary_index,
            total=len(book.vocabulary),
            illustration_path=illustration_paths[scenes[item.scene_id].image],
            output_path=output_path,
            font_bundle=font_bundle,
            profile=profile,
        )
    elif cue.kind == "credit":
        render_credit(output_path=output_path, font_bundle=font_bundle, profile=profile)
    else:
        raise ValueError(f"Unsupported canonical frame cue: {cue.kind}")


def _render_frames(
    *,
    book: BookSpec,
    timeline: Timeline,
    illustration_paths: Mapping[str, Path],
    artifact_root: Path,
    frames_root: Path,
    staging_root: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> dict[str, Path]:
    frame_paths: dict[str, Path] = {}
    for index, cue in enumerate(timeline.cues):
        key = cue_key(cue)
        if key in frame_paths:
            raise ValueError(f"Duplicate cue frame key: {key}")
        destination = frames_root / f"{key}.png"
        candidate = staging_root / f"{index:03}-{key.replace(':', '-')}.png"
        _render_frame(
            book=book,
            cue=cue,
            illustration_paths=illustration_paths,
            output_path=candidate,
            font_bundle=font_bundle,
            profile=profile,
        )
        _install_candidate(candidate, destination, approved_root=artifact_root)
        frame_paths[key] = destination
    return frame_paths


def _qa_payload(
    *,
    book_id: str,
    artifact_version: str,
    qa: QaReport,
    artifact_root: Path,
    project_root: Path,
    artifact_paths: Mapping[str, Path],
    tracked_paths: Mapping[str, Path],
) -> dict[str, object]:
    return {
        "schema_version": 1,
        "book_id": book_id,
        "artifact_version": artifact_version,
        "passed": qa.passed,
        "errors": list(qa.errors),
        "duration_seconds": qa.media.duration_seconds,
        "media": {
            key: value
            for key, value in asdict(qa.media).items()
            if key != "path"
        },
        "loudness": asdict(qa.loudness),
        "black_intervals": qa.black_intervals,
        "outputs": {
            **{
                name: {
                    "path": path.relative_to(artifact_root).as_posix(),
                    "sha256": sha256_file(path),
                }
                for name, path in artifact_paths.items()
            },
            **{
                name: {
                    "path": path.relative_to(project_root).as_posix(),
                    "sha256": sha256_file(path),
                }
                for name, path in tracked_paths.items()
            },
        },
    }


def _manifest_input_paths(
    *,
    book: BookSpec,
    book_dir: Path,
    project_root: Path,
    illustration_paths: Mapping[str, Path],
) -> dict[str, Path]:
    level = book.level.lower()
    paths = (
        book_dir / "book.yaml",
        book_dir / "manifest.json",
        project_root / "config/video.yaml",
        project_root / "config/voice-cast.yaml",
        project_root / "config/pronunciation-dictionary.yaml",
        project_root / f"config/levels/{level}.yaml",
        project_root / f"config/lexicon/{level}.yaml",
        project_root / f"config/grammar/{level}.yaml",
        project_root / "assets/fonts/NotoSansCJKjp-VF.otf",
        project_root / "assets/fonts/OFL.txt",
        project_root / "src/jgr/media_pipeline.py",
        project_root / "src/jgr/io.py",
        project_root / "src/jgr/models.py",
        project_root / "src/jgr/levels.py",
        project_root / "src/jgr/validation.py",
        project_root / "src/jgr/media_config.py",
        project_root / "src/jgr/nemo.py",
        project_root / "src/jgr/audio.py",
        project_root / "src/jgr/timeline.py",
        project_root / "src/jgr/text_render.py",
        project_root / "src/jgr/vocabulary_render.py",
        project_root / "src/jgr/subtitles.py",
        project_root / "src/jgr/video.py",
        project_root / "src/jgr/media_qa.py",
        project_root / "src/jgr/manifest.py",
    )
    input_paths = {
        path.relative_to(project_root).as_posix(): path
        for path in paths
    }
    input_paths.update(
        {
            f"artifact:{image}": illustration_paths[image]
            for image in sorted(illustration_paths)
        }
    )
    if set(illustration_paths) != {scene.image for scene in book.scenes}:
        raise ValueError("Manifest illustration inputs are incomplete")
    return input_paths


def _snapshot_inputs(input_paths: Mapping[str, Path]) -> dict[str, str]:
    return {name: sha256_file(path) for name, path in input_paths.items()}


def _verify_input_snapshot(
    input_paths: Mapping[str, Path],
    expected_sha256: Mapping[str, str],
) -> None:
    for name, path in input_paths.items():
        try:
            actual = sha256_file(path)
        except OSError as error:
            raise ValueError(f"Input changed during media build: {name}") from error
        if actual != expected_sha256[name]:
            raise ValueError(f"Input changed during media build: {name}")


def _manifest_outputs(
    *,
    artifact_root: Path,
    project_root: Path,
    artifact_paths: Mapping[str, Path],
    tracked_paths: Mapping[str, Path],
) -> tuple[AssetRef, ...]:
    outputs: tuple[AssetRef, ...] = ()
    for logical_name, path in artifact_paths.items():
        outputs = register_artifact(
            outputs,
            logical_name=logical_name,
            external_relative_uri=path.relative_to(artifact_root).as_posix(),
            path=path,
        )
    for logical_name, path in tracked_paths.items():
        outputs = register_artifact(
            outputs,
            logical_name=logical_name,
            external_relative_uri=path.relative_to(project_root).as_posix(),
            path=path,
        )
    return outputs


def _manifest_output_path(
    asset: AssetRef,
    *,
    artifact_root: Path,
    project_root: Path,
) -> Path:
    root = (
        project_root
        if asset.logical_name in {"subtitle-ja", "subtitle-zh-TW", "media-qa"}
        else artifact_root
    )
    return _safe_relative_path(root, asset.uri, exists=True)


def _load_reusable_media_result(
    *,
    manifest_path: Path,
    book_id: str,
    artifact_version: MediaArtifactVersion,
    legacy_sha256: str,
    input_snapshot: Mapping[str, str],
    artifact_root: Path,
    project_root: Path,
) -> MediaPipelineResult | None:
    if not manifest_path.exists():
        return None
    try:
        manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, ValueError) as error:
        raise ValueError(f"Existing immutable manifest is invalid: {manifest_path}") from error
    if (
        manifest.schema_version != 2
        or manifest.book_id != book_id
        or manifest.artifact_version != artifact_version
        or manifest.state is not BuildState.FINAL_QC_PASSED
        or manifest.supersedes_manifest_sha256 != legacy_sha256
    ):
        raise ArtifactCollisionError(
            f"Existing immutable manifest does not match {book_id} {artifact_version}"
        )
    if manifest.input_sha256 != dict(input_snapshot):
        raise ArtifactCollisionError(
            f"Existing immutable manifest inputs differ for {book_id} {artifact_version}; "
            "use a new artifact version"
        )
    outputs = {asset.logical_name: asset for asset in manifest.outputs}
    if len(outputs) != len(manifest.outputs):
        raise ValueError("Existing immutable manifest contains duplicate output names")
    required = {
        "preview",
        "final",
        "thumbnail",
        "subtitle-ja",
        "subtitle-zh-TW",
        "media-qa",
    }
    missing = sorted(required - set(outputs))
    if missing:
        raise ValueError(
            f"Existing immutable manifest is missing outputs: {', '.join(missing)}"
        )
    output_paths: dict[str, Path] = {}
    for name, asset in outputs.items():
        try:
            path = _manifest_output_path(
                asset,
                artifact_root=artifact_root,
                project_root=project_root,
            )
        except (OSError, ValueError) as error:
            raise ValueError(f"Immutable output is unavailable: {name}") from error
        if path.stat().st_size != asset.size_bytes or sha256_file(path) != asset.sha256:
            raise ValueError(f"Immutable output SHA-256 does not match: {name}")
        output_paths[name] = path

    audit_paths = {
        name: output_paths[name]
        for name in outputs
        if name.startswith("audio-query:")
    }
    provenance_errors = validate_audio_provenance(artifact_root, audit_paths)
    if provenance_errors:
        raise ValueError(
            "Audio provenance QA did not pass: " + "; ".join(provenance_errors)
        )

    qa_report_path = output_paths["media-qa"]
    try:
        qa_value = json.loads(qa_report_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise ValueError(f"Existing media QA report is invalid: {qa_report_path}") from error
    if not isinstance(qa_value, dict):
        raise TypeError(f"Existing media QA report is invalid: {qa_report_path}")
    if (
        qa_value.get("book_id") != book_id
        or qa_value.get("artifact_version") != artifact_version
        or qa_value.get("passed") is not True
        or qa_value.get("errors") != []
    ):
        raise ValueError("Existing media QA report did not pass")
    qa_outputs = qa_value.get("outputs")
    if not isinstance(qa_outputs, dict) or set(qa_outputs) != set(outputs) - {"media-qa"}:
        raise ValueError("Existing media QA output inventory does not match the manifest")
    for name, output in qa_outputs.items():
        if not isinstance(output, dict):
            raise TypeError(f"Existing media QA output is invalid: {name}")
        asset = outputs[name]
        if output.get("path") != asset.uri or output.get("sha256") != asset.sha256:
            raise ValueError(f"Existing media QA output does not match the manifest: {name}")

    media = qa_value.get("media")
    loudness = qa_value.get("loudness")
    black_intervals = qa_value.get("black_intervals")
    if not isinstance(media, dict) or not isinstance(loudness, dict) or not isinstance(
        black_intervals, list
    ):
        raise TypeError("Existing media QA measurements are invalid")
    qa_report = QaReport(
        media=MediaReport(
            path=output_paths["final"],
            duration_seconds=float(media["duration_seconds"]),
            video_streams=int(media["video_streams"]),
            audio_streams=int(media["audio_streams"]),
            video_codec=str(media["video_codec"]),
            pixel_format=str(media["pixel_format"]),
            width=int(media["width"]),
            height=int(media["height"]),
            fps=float(media["fps"]),
            audio_codec=str(media["audio_codec"]),
            sample_rate=int(media["sample_rate"]),
            audio_channels=int(media["audio_channels"]),
            faststart=bool(media["faststart"]),
        ),
        loudness=LoudnessReport(
            integrated_lufs=float(loudness["integrated_lufs"]),
            true_peak_dbtp=float(loudness["true_peak_dbtp"]),
            loudness_range_lu=float(loudness["loudness_range_lu"]),
            threshold_lufs=float(loudness["threshold_lufs"]),
        ),
        black_intervals=tuple(
            (float(interval[0]), float(interval[1]))
            for interval in black_intervals
            if isinstance(interval, list) and len(interval) == 2
        ),
        errors=(),
    )
    if len(qa_report.black_intervals) != len(black_intervals):
        raise ValueError("Existing media QA black intervals are invalid")
    return MediaPipelineResult(
        book_id=book_id,
        artifact_version=artifact_version,
        preview_path=output_paths["preview"],
        final_path=output_paths["final"],
        thumbnail_path=output_paths["thumbnail"],
        ja_subtitle_path=output_paths["subtitle-ja"],
        zh_tw_subtitle_path=output_paths["subtitle-zh-TW"],
        qa_report=qa_report,
        manifest=manifest,
    )


def build_book_media(
    *,
    book_dir: Path,
    project_root: Path,
    artifact_root: Path,
    artifact_version: MediaArtifactVersion,
    nemo_client: MediaNemoClient,
    render_video: Callable[..., VideoBuild] = render_book_video,
    validate_rendered_video: Callable[..., QaReport] = validate_video,
) -> MediaPipelineResult:
    artifact_root = _require_resolved_directory(
        artifact_root,
        label="artifact root",
        exists=False,
    )
    artifact_root.mkdir(parents=True, exist_ok=True)
    diagnostic_book_id = _diagnostic_book_id(book_dir)
    diagnostic_artifact_version: MediaArtifactVersion = (
        artifact_version if artifact_version in {"v4", "v5"} else "v4"
    )
    if diagnostic_book_id is not None:
        _prepare_diagnostic_directories(
            artifact_root,
            book_id=diagnostic_book_id,
            artifact_version=diagnostic_artifact_version,
        )
    if artifact_version not in {"v4", "v5"}:
        raise ValueError("Only artifact versions v4 and v5 are supported")
    project_root = _require_resolved_directory(project_root, label="project root", exists=True)
    book_dir = _require_resolved_directory(book_dir, label="book directory", exists=True)

    book_path = book_dir / "book.yaml"
    book_sha256_before_load = sha256_file(book_path)
    book = load_book(book_path)
    if diagnostic_book_id is None:
        _prepare_diagnostic_directories(
            artifact_root,
            book_id=book.id,
            artifact_version=artifact_version,
        )
    expected_book_dir = (
        project_root
        / "books"
        / f"level-{book.level.lower()}"
        / book.batch
        / f"{book.id}-{book.slug}"
    )
    if book_dir != expected_book_dir:
        raise ValueError(f"Book directory does not match the canonical project path: {book_dir}")
    build_preview_dir = (
        artifact_root / "video" / book.id / artifact_version / "build-preview"
    )
    build_final_dir = artifact_root / "video" / book.id / artifact_version / "build-final"
    _prepare_output_directory(build_preview_dir, approved_root=artifact_root)
    _prepare_output_directory(build_final_dir, approved_root=artifact_root)
    if book.schema_version != 2:
        raise ValueError(f"Media {artifact_version} requires a schema-2 book")

    illustration_paths = {
        scene.image: _safe_relative_path(artifact_root, scene.image, exists=True)
        for scene in book.scenes
    }
    legacy_manifest_path = book_dir / "manifest.json"
    if not legacy_manifest_path.is_file():
        raise FileNotFoundError(f"Missing legacy manifest: {legacy_manifest_path}")
    legacy_sha256 = sha256_file(legacy_manifest_path)
    input_paths = _manifest_input_paths(
        book=book,
        book_dir=book_dir,
        project_root=project_root,
        illustration_paths=illustration_paths,
    )
    input_snapshot = _snapshot_inputs(input_paths)
    book_input_name = book_path.relative_to(project_root).as_posix()
    if input_snapshot[book_input_name] != book_sha256_before_load:
        raise ValueError(f"Input changed during media build: {book_input_name}")

    validation = validate_book(book, load_level_profile(book.level, project_root))
    if not validation.valid:
        codes = ", ".join(issue.code for issue in validation.errors)
        raise ValueError(f"Book failed level validation: {codes}")

    manifest_path = book_dir / f"manifest-{artifact_version}.json"
    reusable = _load_reusable_media_result(
        manifest_path=manifest_path,
        book_id=book.id,
        artifact_version=artifact_version,
        legacy_sha256=legacy_sha256,
        input_snapshot=input_snapshot,
        artifact_root=artifact_root,
        project_root=project_root,
    )
    if reusable is not None:
        return reusable

    for relative_directory in (
        "source/guided_story",
        "source/listening_story",
        "source/vocabulary",
        "guided_story",
        "listening_story",
        "vocabulary",
    ):
        _prepare_output_directory(
            artifact_root
            / "audio"
            / book.id
            / artifact_version
            / relative_directory,
            approved_root=artifact_root,
        )

    profile = load_video_profile(project_root / "config/video.yaml")
    font_bundle = FontBundle.from_project_root(project_root)
    cast = load_voice_cast(project_root / "config/voice-cast.yaml")
    validate_voice_cast_against_engine(
        cast,
        engine_version=nemo_client.engine_version(),
        speakers=nemo_client.speakers(),
    )
    undeclared_roles = set(book.speakers) - set(cast.roles)
    if undeclared_roles:
        raise ValueError(f"Book speakers are not in the locked voice cast: {min(undeclared_roles)}")
    pronunciation = load_pronunciation_dictionary(
        project_root / "config/pronunciation-dictionary.yaml"
    )

    with tempfile.TemporaryDirectory(
        prefix=f".media-{artifact_version}-",
        dir=artifact_root,
    ) as directory:
        staging_root = Path(directory)
        normalization_root = staging_root / "normalized"
        guided = synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=artifact_root,
            client=nemo_client,
            pronunciation_dictionary=pronunciation,
            artifact_version=artifact_version,
            durable_source_cache=True,
        )
        listening = synthesize_story(
            book,
            pass_name="listening_story",
            cast=cast,
            artifact_root=artifact_root,
            client=nemo_client,
            pronunciation_dictionary=pronunciation,
            artifact_version=artifact_version,
            durable_source_cache=True,
        )
        vocabulary = synthesize_vocabulary(
            book,
            cast=cast,
            artifact_root=artifact_root,
            client=nemo_client,
            pronunciation_dictionary=pronunciation,
            artifact_version=artifact_version,
            durable_source_cache=True,
        )
        guided = _normalize_story(
            guided,
            artifact_root=artifact_root,
            staging_root=normalization_root,
            profile=profile,
            artifact_version=artifact_version,
        )
        listening = _normalize_story(
            listening,
            artifact_root=artifact_root,
            staging_root=normalization_root,
            profile=profile,
            artifact_version=artifact_version,
        )
        vocabulary = _normalize_vocabulary(
            vocabulary,
            artifact_root=artifact_root,
            staging_root=normalization_root,
            profile=profile,
            artifact_version=artifact_version,
        )
        story_audio = {"guided_story": guided, "listening_story": listening}
        durable_audio_paths = _durable_audio_paths(story_audio, vocabulary)
        provenance_errors = validate_audio_provenance(
            artifact_root,
            {
                name: path
                for name, path in durable_audio_paths.items()
                if name.startswith("audio-query:")
            },
        )
        if provenance_errors:
            raise ValueError(
                "Audio provenance QA did not pass: " + "; ".join(provenance_errors)
            )
        timeline = build_timeline(book, story_audio, vocabulary, profile)
        frame_paths = _render_frames(
            book=book,
            timeline=timeline,
            illustration_paths=illustration_paths,
            artifact_root=artifact_root,
            frames_root=(
                artifact_root / "video" / book.id / artifact_version / "frames"
            ),
            staging_root=staging_root / "frames",
            font_bundle=font_bundle,
            profile=profile,
        )
        thumbnail_path = artifact_root / "thumbnails" / f"{book.id}-{artifact_version}.jpg"
        thumbnail_candidate = staging_root / "thumbnail.jpg"
        render_thumbnail(
            book,
            illustration_path=illustration_paths[book.scenes[0].image],
            output_path=thumbnail_candidate,
            font_bundle=font_bundle,
        )
        _install_candidate(
            thumbnail_candidate,
            thumbnail_path,
            approved_root=artifact_root,
        )

        subtitle_dir = book_dir / "subtitles" / artifact_version
        ja_subtitle_path = subtitle_dir / "ja.srt"
        zh_tw_subtitle_path = subtitle_dir / "zh-TW.srt"
        ja_srt = render_srt(timeline, "ja")
        zh_tw_srt = render_srt(timeline, "zh-TW")
        parse_srt(ja_srt)
        parse_srt(zh_tw_srt)
        _install_text(
            ja_srt,
            ja_subtitle_path,
            staging_root / "ja-subtitle",
            approved_root=book_dir,
        )
        _install_text(
            zh_tw_srt,
            zh_tw_subtitle_path,
            staging_root / "zh-subtitle",
            approved_root=book_dir,
        )

        audio_paths = _audio_paths(timeline, story_audio, vocabulary)
        preview_path = (
            artifact_root
            / "video"
            / book.id
            / f"{book.id}-preview-{artifact_version}.mp4"
        )
        preview_candidate = (
            build_preview_dir / f".{book.id}-preview-{artifact_version}.candidate.mp4"
        )
        _safe_output_path(preview_candidate, approved_root=artifact_root)
        preview_build = render_video(
            timeline,
            frame_paths=frame_paths,
            audio_paths=audio_paths,
            output_path=preview_candidate,
            build_dir=build_preview_dir,
            profile=profile,
            preview=True,
        )
        preview_qa = validate_rendered_video(preview_build, profile)
        if not preview_qa.passed:
            raise ValueError(f"Preview video QA did not pass: {preview_qa.errors}")
        _install_candidate(
            preview_build.output_path,
            preview_path,
            approved_root=artifact_root,
        )

        final_path = (
            artifact_root
            / "video"
            / book.id
            / f"{book.id}-final-{artifact_version}.mp4"
        )
        final_candidate = (
            build_final_dir / f".{book.id}-final-{artifact_version}.candidate.mp4"
        )
        _safe_output_path(final_candidate, approved_root=artifact_root)
        final_build = render_video(
            timeline,
            frame_paths=frame_paths,
            audio_paths=audio_paths,
            output_path=final_candidate,
            build_dir=build_final_dir,
            profile=profile,
            preview=False,
        )
        final_evidence = FinalQaEvidence(
            book=book,
            timeline=timeline,
            font_bundle=font_bundle,
            illustration_paths=illustration_paths,
            frame_paths=frame_paths,
            audio_paths=audio_paths,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            thumbnail_path=thumbnail_path,
            credit_text=EXACT_CREDIT_TEXT,
        )
        qa_report = validate_rendered_video(final_build, profile, evidence=final_evidence)
        if not qa_report.passed:
            raise ValueError(f"Final video QA did not pass: {qa_report.errors}")
        _install_candidate(
            final_build.output_path,
            final_path,
            approved_root=artifact_root,
        )
        qa_report = replace(qa_report, media=replace(qa_report.media, path=final_path))

        qa_report_path = (
            project_root
            / "reports"
            / book.batch
            / f"{book.id}-{artifact_version}-media-qa.json"
        )
        artifact_paths = {
            "preview": preview_path,
            "final": final_path,
            "thumbnail": thumbnail_path,
            **durable_audio_paths,
            **{f"frame:{key}": path for key, path in frame_paths.items()},
        }
        tracked_paths = {
            "subtitle-ja": ja_subtitle_path,
            "subtitle-zh-TW": zh_tw_subtitle_path,
        }
        qa_payload = _qa_payload(
            book_id=book.id,
            artifact_version=artifact_version,
            qa=qa_report,
            artifact_root=artifact_root,
            project_root=project_root,
            artifact_paths=artifact_paths,
            tracked_paths=tracked_paths,
        )
        _install_text(
            dump_stable_json(qa_payload),
            qa_report_path,
            staging_root / "qa-report",
            approved_root=project_root,
        )

    if sha256_file(legacy_manifest_path) != legacy_sha256:
        raise RuntimeError("Legacy manifest bytes changed during the versioned media build")
    outputs = _manifest_outputs(
        artifact_root=artifact_root,
        project_root=project_root,
        artifact_paths=artifact_paths,
        tracked_paths={**tracked_paths, "media-qa": qa_report_path},
    )
    inputs = input_snapshot
    qa_uri = qa_report_path.relative_to(project_root).as_posix()
    def transition_evidence(output_names: set[str]) -> TransitionEvidence:
        return TransitionEvidence(
            tool_version="jgr 0.1.0",
            input_sha256=inputs,
            outputs=tuple(
                output for output in outputs if output.logical_name in output_names
            ),
            qa_report=qa_uri,
        )

    output_names = {output.logical_name for output in outputs}
    asset_names = {
        name for name in output_names if name == "thumbnail" or name.startswith("frame:")
    }
    audio_names = {
        name
        for name in output_names
        if name.startswith(
            ("audio:", "audio-query:", "audio-source:", "audio-source-query:")
        )
    }
    preview_names = output_names - {"final", "media-qa"}
    manifest = BuildManifest(
        schema_version=2,
        book_id=book.id,
        artifact_version=artifact_version,
        supersedes_manifest_sha256=legacy_sha256,
        metadata={
            "duration_seconds": qa_report.media.duration_seconds,
            "qa_passed": qa_report.passed,
        },
    )
    manifest = advance_manifest(
        manifest,
        BuildState.CONTENT_VALIDATED,
        transition_evidence(set()),
    )
    manifest = advance_manifest(
        manifest,
        BuildState.STORYBOARD_READY,
        transition_evidence(set()),
    )
    manifest = advance_manifest(
        manifest,
        BuildState.ASSETS_READY,
        transition_evidence(asset_names),
    )
    manifest = advance_manifest(
        manifest,
        BuildState.AUDIO_QC_PASSED,
        transition_evidence(audio_names),
    )
    manifest = advance_manifest(
        manifest,
        BuildState.PREVIEW_RENDERED,
        transition_evidence(preview_names),
    )
    manifest = advance_after_final_qa(
        manifest,
        transition_evidence(output_names),
        qa_report,
    )
    _verify_input_snapshot(input_paths, input_snapshot)
    _safe_output_path(manifest_path, approved_root=book_dir)
    _prepare_output_directory(manifest_path.parent, approved_root=book_dir)
    install_new_manifest(manifest, manifest_path)
    return MediaPipelineResult(
        book_id=book.id,
        artifact_version=artifact_version,
        preview_path=preview_path,
        final_path=final_path,
        thumbnail_path=thumbnail_path,
        ja_subtitle_path=ja_subtitle_path,
        zh_tw_subtitle_path=zh_tw_subtitle_path,
        qa_report=qa_report,
        manifest=manifest,
    )
