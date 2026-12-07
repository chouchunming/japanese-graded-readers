from __future__ import annotations

import hashlib
import importlib
import io
import json
import os
import shutil
import struct
import wave
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
import yaml
from PIL import Image

from jgr.audio import WavReport, inspect_wav
from jgr.io import dump_stable_json
from jgr.manifest import ArtifactCollisionError, sha256_file
from jgr.media_qa import LoudnessReport, MediaReport, QaReport
from jgr.models import BuildManifest, BuildState
from jgr.nemo import NemoSpeaker
from jgr.validation import ValidationReport
from jgr.video import VideoBuild, timeline_sha256

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _wav_bytes() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(48_000)
        samples = [1200, -1200] * 2400
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return output.getvalue()


def _speaker_inventory() -> tuple[NemoSpeaker, ...]:
    cast = yaml.safe_load((PROJECT_ROOT / "config/voice-cast.yaml").read_text(encoding="utf-8"))
    assignments = [
        *cast["roles"].values(),
        *cast["fallback_voices"]["female"],
        *cast["fallback_voices"]["male"],
    ]
    return tuple(
        NemoSpeaker.model_validate(
            {
                "name": assignment["display_name"],
                "speaker_uuid": assignment["speaker_uuid"],
                "styles": [{"name": "locked", "id": assignment["style_id"]}],
            }
        )
        for assignment in assignments
    )


class RecordingNemoClient:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def engine_version(self) -> str:
        self.events.append("engine-version")
        return "0.26.0"

    def speakers(self) -> tuple[NemoSpeaker, ...]:
        self.events.append("speakers")
        return _speaker_inventory()

    def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
        self.events.append(f"query:{text}:{style_id}")
        return {"text": text}

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
        self.events.append(f"synthesize:{query['text']}:{style_id}")
        return _wav_bytes()


def _write_one_scene_book(project_root: Path) -> Path:
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    book_dir.mkdir(parents=True)
    book = {
        "schema_version": 2,
        "id": "0001",
        "batch": "batch-0001",
        "level": "0A",
        "slug": "asa-desu",
        "title": "あさです",
        "summary_zh_tw": "早晨測試",
        "speakers": ["narrator"],
        "vocabulary": [
            {
                "surface": surface,
                "reading": reading,
                "romaji": romaji,
                "lemma": surface,
                "translation_zh_tw": translation,
                "scene_id": "s01",
            }
            for surface, reading, romaji, translation in (
                ("朝", "あさ", "asa", "早上"),
                ("空", "そら", "sora", "天空"),
                ("水", "みず", "mizu", "水"),
                ("本", "ほん", "hon", "書"),
            )
        ],
        "scenes": [
            {
                "id": "s01",
                "image": "images/0001/s01.webp",
                "visual_zh_tw": "房間裡看向窗外。",
                "lines": [
                    {
                        "id": "s01-l01",
                        "speaker": "narrator",
                        "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です。"}],
                        "spoken": "あさです。",
                        "romaji": "asa desu.",
                        "translation_zh_tw": "早上了。",
                    }
                ],
            }
        ],
    }
    (book_dir / "book.yaml").write_text(
        yaml.safe_dump(book, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    (book_dir / "manifest.json").write_text(
        '{"book_id":"0001","state":"final_qc_passed"}\n',
        encoding="utf-8",
    )
    return book_dir


def _prepare_pipeline_project(tmp_path: Path) -> tuple[Path, Path, Path]:
    project_root = tmp_path / "project"
    shutil.copytree(PROJECT_ROOT / "config", project_root / "config")
    shutil.copytree(PROJECT_ROOT / "assets/fonts", project_root / "assets/fonts")
    shutil.copytree(PROJECT_ROOT / "src", project_root / "src")
    book_dir = _write_one_scene_book(project_root)
    artifact_root = tmp_path / "artifacts"
    image_path = artifact_root / "images/0001/s01.webp"
    image_path.parent.mkdir(parents=True)
    Image.new("RGB", (1920, 1080), "#89A9C2").save(image_path, format="WEBP")
    return project_root, book_dir, artifact_root


def _promote_book_to_schema_three(book_dir: Path) -> None:
    book_path = book_dir / "book.yaml"
    book = yaml.safe_load(book_path.read_text(encoding="utf-8"))
    book["schema_version"] = 3
    line = book["scenes"][0]["lines"][0]
    line["spans"] = [
        {"text": "朝", "reading": "あさ", "romaji": "asa", "space_after": True},
        {"text": "です。", "romaji": "desu."},
    ]
    for vocabulary in book["vocabulary"]:
        vocabulary["spans"] = [
            {
                "text": vocabulary["surface"],
                "reading": vocabulary["reading"],
                "romaji": vocabulary["romaji"],
            }
        ]
    book_path.write_text(
        yaml.safe_dump(book, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )


def _write_v5_predecessor(book_dir: Path) -> Path:
    path = book_dir / "manifest-v5.json"
    path.write_text(
        dump_stable_json(
            BuildManifest(
                schema_version=2,
                book_id="0001",
                artifact_version="v5",
                state=BuildState.FINAL_QC_PASSED,
            )
        ),
        encoding="utf-8",
    )
    return path


def _write_v6_predecessor(book_dir: Path) -> Path:
    path = book_dir / "manifest-v6.json"
    path.write_text(
        dump_stable_json(
            BuildManifest(
                schema_version=2,
                book_id="0001",
                artifact_version="v6",
                state=BuildState.FINAL_QC_PASSED,
            )
        ),
        encoding="utf-8",
    )
    return path


def _write_v9_predecessor(book_dir: Path, artifact_version: str) -> Path:
    path = book_dir / f"manifest-{artifact_version}.json"
    path.write_text(
        dump_stable_json(
            BuildManifest(
                schema_version=2,
                book_id="0001",
                artifact_version=artifact_version,
                state=BuildState.FINAL_QC_PASSED,
            )
        ),
        encoding="utf-8",
    )
    return path


def _write_v8_baseline(
    book_dir: Path,
    *,
    book_id: str = "0001",
    artifact_version: str = "legacy",
    state: BuildState = BuildState.ASSETS_READY,
) -> Path:
    path = book_dir / "manifest.json"
    path.write_text(
        dump_stable_json(
            BuildManifest(
                schema_version=1,
                book_id=book_id,
                artifact_version=artifact_version,
                state=state,
            )
        ),
        encoding="utf-8",
    )
    return path


def _seed_book_0001_versioned_fixture_bytes(
    project_root: Path,
    book_dir: Path,
    artifact_root: Path,
) -> None:
    for artifact_version in ("v4", "v5", "v6", "v7"):
        paths = (
            book_dir / f"manifest-{artifact_version}.json",
            book_dir / f"subtitles/{artifact_version}/ja.srt",
            project_root / f"reports/batch-0001/0001-{artifact_version}-media-qa.json",
            artifact_root / f"audio/0001/{artifact_version}/fixture.wav",
            artifact_root / f"video/0001/{artifact_version}/frames/cover.png",
            artifact_root / f"video/0001/0001-preview-{artifact_version}.mp4",
            artifact_root / f"thumbnails/0001-{artifact_version}.jpg",
        )
        for path in paths:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"immutable-{artifact_version}:{path.name}\n".encode())


def _book_0001_baseline_and_versioned_fixture_bytes(
    project_root: Path,
    book_dir: Path,
    artifact_root: Path,
) -> dict[str, bytes]:
    snapshot: dict[str, bytes] = {}
    baseline = book_dir / "manifest.json"
    if baseline.is_file():
        snapshot[f"project:{baseline.relative_to(project_root).as_posix()}"] = (
            baseline.read_bytes()
        )
    for label, root in (("project", project_root), ("artifact", artifact_root)):
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            namespaced = f"/{relative}"
            if "0001" in relative and any(
                f"/{version}/" in namespaced
                or f"-{version}." in namespaced
                or f"-{version}-" in namespaced
                for version in ("v4", "v5", "v6", "v7")
            ):
                snapshot[f"{label}:{relative}"] = path.read_bytes()
    return snapshot


def _book_0001_v8_output_files(
    project_root: Path,
    artifact_root: Path,
) -> set[str]:
    outputs: set[str] = set()
    for label, root in (("project", project_root), ("artifact", artifact_root)):
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            namespaced = f"/{relative}"
            if "0001" in relative and (
                "/v8/" in namespaced or "-v8." in namespaced or "-v8-" in namespaced
            ):
                outputs.add(f"{label}:{relative}")
    return outputs


def _seed_book_0001_v9_historical_fixture_bytes(
    project_root: Path,
    book_dir: Path,
    artifact_root: Path,
    *,
    selected_predecessor: Path,
) -> None:
    for artifact_version in ("v4", "v5", "v6", "v7", "v8"):
        paths = [
            book_dir / f"subtitles/{artifact_version}/ja.srt",
            project_root / f"reports/batch-0001/0001-{artifact_version}-media-qa.json",
            artifact_root / f"audio/0001/{artifact_version}/fixture.wav",
            artifact_root / f"video/0001/{artifact_version}/frames/cover.png",
            artifact_root / f"video/0001/0001-preview-{artifact_version}.mp4",
            artifact_root / f"thumbnails/0001-{artifact_version}.jpg",
        ]
        manifest_path = book_dir / f"manifest-{artifact_version}.json"
        if artifact_version != "v8" or selected_predecessor == manifest_path:
            paths.append(manifest_path)
        for path in paths:
            if path == selected_predecessor:
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(f"immutable-{artifact_version}:{path.name}\n".encode())


def _book_0001_v9_history_fixture_bytes(
    project_root: Path,
    book_dir: Path,
    artifact_root: Path,
) -> dict[str, bytes]:
    snapshot: dict[str, bytes] = {}
    for label, root in (("project", project_root), ("artifact", artifact_root)):
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            namespaced = f"/{relative}"
            if "0001" in relative and any(
                f"/{version}/" in namespaced
                or f"-{version}." in namespaced
                or f"-{version}-" in namespaced
                for version in ("v4", "v5", "v6", "v7", "v8")
            ):
                snapshot[f"{label}:{relative}"] = path.read_bytes()
    return snapshot


def _book_0001_v9_output_files(
    project_root: Path,
    artifact_root: Path,
) -> set[str]:
    outputs: set[str] = set()
    for label, root in (("project", project_root), ("artifact", artifact_root)):
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            relative = path.relative_to(root).as_posix()
            namespaced = f"/{relative}"
            if "0001" in relative and (
                "/v9/" in namespaced or "-v9." in namespaced or "-v9-" in namespaced
            ):
                outputs.add(f"{label}:{relative}")
    return outputs


def _install_fast_pipeline_fakes(
    media_pipeline: Any,
    monkeypatch: pytest.MonkeyPatch,
    *,
    after_final_render: Any = None,
) -> tuple[Any, Any]:
    monkeypatch.setattr(
        media_pipeline,
        "validate_book",
        lambda *_: ValidationReport(errors=(), warnings=(), tokens=()),
    )

    def fake_normalize(source: Path, destination: Path, _profile: object) -> WavReport:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return inspect_wav(destination)

    monkeypatch.setattr(media_pipeline, "normalize_audio", fake_normalize)

    def fake_render_video(
        timeline: object,
        *,
        frame_paths: dict[str, Path],
        audio_paths: dict[str, Path],
        output_path: Path,
        build_dir: Path,
        profile: object,
        preview: bool,
    ) -> VideoBuild:
        _ = profile
        label = "preview" if preview else "final"
        assert frame_paths
        assert audio_paths
        build_dir.mkdir(parents=True, exist_ok=True)
        segment = build_dir / "000-cover.mkv"
        segment.write_bytes(f"segment-{label}".encode())
        staged = build_dir / "staged.mkv"
        staged.write_bytes(f"staged-{label}".encode())
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(f"video-{label}".encode())
        if not preview and after_final_render is not None:
            after_final_render()
        duration = timeline.duration_ms / 1000
        return VideoBuild(
            book_id="0001",
            output_path=output_path,
            staged_path=staged,
            segment_paths=(segment,),
            expected_duration_seconds=duration,
            preview=preview,
            timeline_sha256=timeline_sha256(timeline),
            frame_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in frame_paths.items())
            ),
            audio_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in audio_paths.items())
            ),
            segment_sha256=((segment.name, sha256_file(segment)),),
            staged_sha256=sha256_file(staged),
            output_sha256=sha256_file(output_path),
        )

    def fake_validate_video(
        build: VideoBuild,
        _profile: object,
        *,
        evidence: object | None = None,
    ) -> QaReport:
        assert (evidence is None) is build.preview
        return QaReport(
            media=MediaReport(
                path=build.output_path,
                duration_seconds=build.expected_duration_seconds,
                video_streams=1,
                audio_streams=1,
                video_codec="h264",
                pixel_format="yuv420p",
                width=1920,
                height=1080,
                fps=30.0,
                audio_codec="aac",
                sample_rate=48_000,
                audio_channels=2,
                faststart=True,
            ),
            loudness=LoudnessReport(
                integrated_lufs=-16.0,
                true_peak_dbtp=-1.5,
                loudness_range_lu=1.0,
                threshold_lufs=-26.0,
            ),
            black_intervals=(),
            errors=(),
        )

    def fake_validate_technical_media(
        path: Path,
        _profile: object,
        *,
        expected_duration_seconds: float,
    ) -> QaReport:
        return QaReport(
            media=MediaReport(
                path=path,
                duration_seconds=expected_duration_seconds,
                video_streams=1,
                audio_streams=1,
                video_codec="h264",
                pixel_format="yuv420p",
                width=1920,
                height=1080,
                fps=30.0,
                audio_codec="aac",
                sample_rate=48_000,
                audio_channels=2,
                faststart=True,
            ),
            loudness=LoudnessReport(
                integrated_lufs=-16.0,
                true_peak_dbtp=-1.5,
                loudness_range_lu=1.0,
                threshold_lufs=-26.0,
            ),
            black_intervals=(),
            errors=(),
        )

    monkeypatch.setattr(
        media_pipeline,
        "validate_technical_media",
        fake_validate_technical_media,
        raising=False,
    )
    return fake_render_video, fake_validate_video


class _ForbiddenNemoClient:
    def engine_version(self) -> str:
        raise AssertionError("rejected immutable reuse must not call Nemo")

    def speakers(self) -> tuple[NemoSpeaker, ...]:
        raise AssertionError("rejected immutable reuse must not call Nemo")

    def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
        raise AssertionError((text, style_id))

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
        raise AssertionError((query, style_id))


def _write_json(path: Path, value: object) -> None:
    path.write_text(
        json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def _replace_manifest_asset(
    manifest: dict[str, Any],
    logical_name: str,
    **changes: object,
) -> None:
    replacements = 0
    output_groups = [manifest["outputs"]]
    output_groups.extend(transition["evidence"]["outputs"] for transition in manifest["history"])
    for outputs in output_groups:
        for asset in outputs:
            if asset["logical_name"] == logical_name:
                asset.update(changes)
                replacements += 1
    assert replacements >= 1


def _rehash_media_qa(
    *,
    project_root: Path,
    book_dir: Path,
    report: dict[str, Any],
    artifact_version: str = "v5",
) -> tuple[Path, dict[str, Any]]:
    report_path = (
        project_root
        / f"reports/batch-0001/0001-{artifact_version}-media-qa.json"
    )
    _write_json(report_path, report)
    manifest_path = book_dir / f"manifest-{artifact_version}.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    _replace_manifest_asset(
        manifest,
        "media-qa",
        sha256=sha256_file(report_path),
        size_bytes=report_path.stat().st_size,
    )
    _write_json(manifest_path, manifest)
    return manifest_path, manifest


def test_build_book_media_orchestrates_v4_without_mutating_legacy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    build_book_media = media_pipeline.build_book_media
    project_root = tmp_path / "project"
    shutil.copytree(PROJECT_ROOT / "config", project_root / "config")
    shutil.copytree(PROJECT_ROOT / "assets/fonts", project_root / "assets/fonts")
    shutil.copytree(PROJECT_ROOT / "src", project_root / "src")
    book_dir = _write_one_scene_book(project_root)
    artifact_root = tmp_path / "artifacts"
    image_path = artifact_root / "images/0001/s01.webp"
    image_path.parent.mkdir(parents=True)
    Image.new("RGB", (1920, 1080), "#89A9C2").save(image_path, format="WEBP")
    legacy_manifest = book_dir / "manifest.json"
    legacy_before = legacy_manifest.read_bytes()
    events: list[str] = []

    monkeypatch.setattr(
        media_pipeline,
        "validate_book",
        lambda *_: ValidationReport(errors=(), warnings=(), tokens=()),
    )

    def fake_normalize(source: Path, destination: Path, _profile: object) -> WavReport:
        events.append(f"normalize:{destination.parent.name}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return inspect_wav(destination)

    monkeypatch.setattr(media_pipeline, "normalize_audio", fake_normalize)

    def fake_render_video(
        timeline: object,
        *,
        frame_paths: dict[str, Path],
        audio_paths: dict[str, Path],
        output_path: Path,
        build_dir: Path,
        profile: object,
        preview: bool,
    ) -> VideoBuild:
        _ = profile
        label = "preview" if preview else "final"
        events.append(f"render:{label}")
        assert frame_paths
        assert audio_paths
        build_dir.mkdir(parents=True, exist_ok=True)
        segment = build_dir / "000-cover.mkv"
        segment.write_bytes(f"segment-{label}".encode())
        staged = build_dir / "staged.mkv"
        staged.write_bytes(f"staged-{label}".encode())
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(f"video-{label}".encode())
        duration = timeline.duration_ms / 1000
        return VideoBuild(
            book_id="0001",
            output_path=output_path,
            staged_path=staged,
            segment_paths=(segment,),
            expected_duration_seconds=duration,
            preview=preview,
            timeline_sha256=timeline_sha256(timeline),
            frame_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in frame_paths.items())
            ),
            audio_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in audio_paths.items())
            ),
            segment_sha256=((segment.name, sha256_file(segment)),),
            staged_sha256=sha256_file(staged),
            output_sha256=sha256_file(output_path),
        )

    def fake_validate_video(
        build: VideoBuild,
        _profile: object,
        *,
        evidence: object | None = None,
    ) -> QaReport:
        label = "preview" if build.preview else "final"
        events.append(f"validate:{label}")
        assert (evidence is None) is build.preview
        return QaReport(
            media=MediaReport(
                path=build.output_path,
                duration_seconds=build.expected_duration_seconds,
                video_streams=1,
                audio_streams=1,
                video_codec="h264",
                pixel_format="yuv420p",
                width=1920,
                height=1080,
                fps=30.0,
                audio_codec="aac",
                sample_rate=48_000,
                audio_channels=2,
                faststart=True,
            ),
            loudness=LoudnessReport(
                integrated_lufs=-16.0,
                true_peak_dbtp=-1.5,
                loudness_range_lu=1.0,
                threshold_lufs=-26.0,
            ),
            black_intervals=(),
            errors=(),
        )

    result = build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v4",
        nemo_client=RecordingNemoClient(events),
        render_video=fake_render_video,
        validate_rendered_video=fake_validate_video,
    )

    assert events == [
        "engine-version",
        "speakers",
        "query:あさです。:10003",
        "synthesize:あさです。:10003",
        "query:あさです。:10003",
        "synthesize:あさです。:10003",
        "query:ことば:10003",
        "synthesize:ことば:10003",
        "query:あさ:10003",
        "synthesize:あさ:10003",
        "query:そら:10003",
        "synthesize:そら:10003",
        "query:みず:10003",
        "synthesize:みず:10003",
        "query:ほん:10003",
        "synthesize:ほん:10003",
        "normalize:guided_story",
        "normalize:listening_story",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "render:preview",
        "validate:preview",
        "render:final",
        "validate:final",
    ]
    assert result.preview_path.name == "0001-preview-v4.mp4"
    assert result.final_path.name == "0001-final-v4.mp4"
    assert result.thumbnail_path == artifact_root / "thumbnails/0001-v4.jpg"
    assert result.ja_subtitle_path.as_posix().endswith("subtitles/v4/ja.srt")
    assert result.zh_tw_subtitle_path.as_posix().endswith("subtitles/v4/zh-TW.srt")
    assert result.manifest.book_id == "0001"
    assert result.manifest.artifact_version == "v4"
    assert result.manifest.state is BuildState.FINAL_QC_PASSED
    assert [transition.to_state for transition in result.manifest.history] == [
        BuildState.CONTENT_VALIDATED,
        BuildState.STORYBOARD_READY,
        BuildState.ASSETS_READY,
        BuildState.AUDIO_QC_PASSED,
        BuildState.PREVIEW_RENDERED,
        BuildState.FINAL_QC_PASSED,
    ]
    assert legacy_manifest.read_bytes() == legacy_before
    assert len(list((artifact_root / "audio/0001/v4/guided_story").glob("s01-l01-*.wav"))) == 1
    assert len(list((artifact_root / "audio/0001/v4/listening_story").glob("s01-l01-*.wav"))) == 1
    assert len(list((artifact_root / "audio/0001/v4/vocabulary").glob("*.wav"))) == 5
    durable_wavs = sorted((artifact_root / "audio/0001/v4").rglob("*.wav"))
    durable_queries = sorted((artifact_root / "audio/0001/v4").rglob("*.query.json"))
    assert len(durable_wavs) == 14
    assert len(durable_queries) == 14
    assert {path.relative_to(artifact_root) for path in durable_queries} == {
        path.with_suffix(".query.json").relative_to(artifact_root) for path in durable_wavs
    }
    assert {
        path.name
        for path in (artifact_root / "video/0001/v4/frames").glob("*.png")
    } == {
        "cover.png",
        "guided-story:s01-l01.png",
        "listening-transition.png",
        "listening-story:s01-l01.png",
        "vocabulary:intro.png",
        "vocabulary:01:prompt.png",
        "vocabulary:01:reveal.png",
        "vocabulary:02:prompt.png",
        "vocabulary:02:reveal.png",
        "vocabulary:03:prompt.png",
        "vocabulary:03:reveal.png",
        "vocabulary:04:prompt.png",
        "vocabulary:04:reveal.png",
        "credit.png",
    }
    assert (book_dir / "manifest-v4.json").is_file()
    assert (project_root / "reports/batch-0001/0001-v4-media-qa.json").is_file()
    qa_payload = json.loads(
        (project_root / "reports/batch-0001/0001-v4-media-qa.json").read_text(encoding="utf-8")
    )
    assert qa_payload["passed"] is True
    audio_keys = {
        "audio:guided-story:s01-l01",
        "audio:listening-story:s01-l01",
        "audio:vocabulary:intro",
        "audio:vocabulary:v01",
        "audio:vocabulary:v02",
        "audio:vocabulary:v03",
        "audio:vocabulary:v04",
    }
    audio_query_keys = {
        "audio-query:guided-story:s01-l01",
        "audio-query:listening-story:s01-l01",
        "audio-query:vocabulary:intro",
        "audio-query:vocabulary:v01",
        "audio-query:vocabulary:v02",
        "audio-query:vocabulary:v03",
        "audio-query:vocabulary:v04",
    }
    audio_source_keys = {
        name.replace("audio:", "audio-source:", 1) for name in audio_keys
    }
    audio_source_query_keys = {
        name.replace("audio-query:", "audio-source-query:", 1)
        for name in audio_query_keys
    }
    frame_keys = {
        f"frame:{name.removesuffix('.png')}"
        for name in (
            "cover.png",
            "guided-story:s01-l01.png",
            "listening-transition.png",
            "listening-story:s01-l01.png",
            "vocabulary:intro.png",
            "vocabulary:01:prompt.png",
            "vocabulary:01:reveal.png",
            "vocabulary:02:prompt.png",
            "vocabulary:02:reveal.png",
            "vocabulary:03:prompt.png",
            "vocabulary:03:reveal.png",
            "vocabulary:04:prompt.png",
            "vocabulary:04:reveal.png",
            "credit.png",
        )
    }
    assert set(qa_payload["outputs"]) == {
        "preview",
        "final",
        "thumbnail",
        "subtitle-ja",
        "subtitle-zh-TW",
        *audio_keys,
        *audio_query_keys,
        *audio_source_keys,
        *audio_source_query_keys,
        *frame_keys,
    }
    manifest_outputs = {asset.logical_name: asset for asset in result.manifest.outputs}
    assert set(manifest_outputs) == {*qa_payload["outputs"], "media-qa"}
    assert all(not Path(asset.uri).is_absolute() for asset in manifest_outputs.values())
    assert all(len(asset.sha256) == 64 for asset in manifest_outputs.values())
    assert all(
        manifest_outputs[name].uri.endswith(".query.json") for name in audio_query_keys
    )
    transition_outputs = {
        transition.to_state: {asset.logical_name for asset in transition.evidence.outputs}
        for transition in result.manifest.history
    }
    assert frame_keys <= transition_outputs[BuildState.ASSETS_READY]
    assert (
        audio_keys | audio_query_keys | audio_source_keys | audio_source_query_keys
        <= transition_outputs[BuildState.AUDIO_QC_PASSED]
    )
    assert str(project_root) not in json.dumps(qa_payload)
    assert str(artifact_root) not in json.dumps(qa_payload)


def test_schema_failure_retains_diagnostic_directories_and_legacy_bytes(
    tmp_path: Path,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0001-legacy"
    book_dir.mkdir(parents=True)
    (book_dir / "book.yaml").write_text(
        yaml.safe_dump(
            {
                "id": "0001",
                "batch": "batch-0001",
                "level": "0A",
                "slug": "legacy",
                "title": "旧",
                "summary_zh_tw": "舊格式",
                "speakers": ["narrator"],
                "scenes": [
                    {
                        "id": "s01",
                        "image": "images/0001/s01.webp",
                        "visual_zh_tw": "房間裡。",
                        "lines": [
                            {
                                "id": "s01-l01",
                                "speaker": "narrator",
                                "spans": [{"text": "朝", "reading": "あさ"}],
                                "spoken": "あさ",
                                "romaji": "asa",
                                "translation_zh_tw": "早上",
                            }
                        ],
                    }
                ],
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    legacy_manifest = book_dir / "manifest.json"
    legacy_manifest.write_bytes(b"legacy-manifest\n")
    legacy_before = legacy_manifest.read_bytes()
    artifact_root = tmp_path / "artifacts"

    class UnusedNemoClient:
        def engine_version(self) -> str:
            raise AssertionError("engine must not be called for schema-1 content")

        def speakers(self) -> tuple[NemoSpeaker, ...]:
            raise AssertionError("engine must not be called for schema-1 content")

        def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
            raise AssertionError((text, style_id))

        def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
            raise AssertionError((query, style_id))

    with pytest.raises(ValueError, match="schema-2"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=UnusedNemoClient(),
        )

    assert (artifact_root / "video/0001/v4/build-preview").is_dir()
    assert (artifact_root / "video/0001/v4/build-final").is_dir()
    assert not (book_dir / "manifest-v4.json").exists()
    assert legacy_manifest.read_bytes() == legacy_before


def test_input_mutation_during_render_fails_before_manifest_install(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    legacy_manifest = book_dir / "manifest.json"
    legacy_before = legacy_manifest.read_bytes()
    book_path = book_dir / "book.yaml"

    def mutate_book() -> None:
        book_path.write_text(book_path.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
        after_final_render=mutate_book,
    )

    with pytest.raises(ValueError, match="Input changed during media build: books/.*/book.yaml"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert not (book_dir / "manifest-v4.json").exists()
    assert legacy_manifest.read_bytes() == legacy_before


@pytest.mark.parametrize("symlink_location", ["artifact-audio", "project-reports"])
def test_descendant_symlink_never_writes_outside_approved_roots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    symlink_location: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    if symlink_location == "artifact-audio":
        (artifact_root / "audio").symlink_to(outside, target_is_directory=True)
    else:
        (project_root / "reports").symlink_to(outside, target_is_directory=True)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    with pytest.raises(ValueError, match="Output path must not contain symlinks"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert list(outside.rglob("*")) == []
    assert not (book_dir / "manifest-v4.json").exists()


@pytest.mark.parametrize(
    ("failure_case", "expected_error"),
    [
        ("invalid-version", ValueError),
        ("invalid-project-root", ValueError),
        ("malformed-book", yaml.YAMLError),
        ("canonical-mismatch", ValueError),
    ],
)
def test_safe_book_scope_retains_diagnostics_for_pre_gate_rejections(
    tmp_path: Path,
    failure_case: str,
    expected_error: type[Exception],
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    artifact_root = tmp_path / "artifacts"
    project_root = tmp_path / "project"
    artifact_version = "v4"
    if failure_case == "invalid-version":
        project_root.mkdir()
        book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
        artifact_version = "v3"
    elif failure_case == "invalid-project-root":
        book_dir = tmp_path / "detached/0001-asa-desu"
        book_dir.mkdir(parents=True)
    elif failure_case == "malformed-book":
        book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
        book_dir.mkdir(parents=True)
        (book_dir / "book.yaml").write_text("scenes: [\n", encoding="utf-8")
    else:
        source = _write_one_scene_book(project_root)
        book_dir = project_root / "wrong/0001-asa-desu"
        book_dir.parent.mkdir()
        source.rename(book_dir)

    with pytest.raises(expected_error):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=RecordingNemoClient([]),
        )

    assert (artifact_root / "video/0001/v4/build-preview").is_dir()
    assert (artifact_root / "video/0001/v4/build-final").is_dir()
    assert not (book_dir / "manifest-v4.json").exists()


def test_invalid_artifact_root_never_bootstraps_diagnostics_through_symlink(
    tmp_path: Path,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root = tmp_path / "project"
    project_root.mkdir()
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    outside = tmp_path / "outside"
    outside.mkdir()
    artifact_root = tmp_path / "artifacts"
    artifact_root.symlink_to(outside, target_is_directory=True)

    with pytest.raises(ValueError, match="artifact root must not contain symlinks"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v3",
            nemo_client=RecordingNemoClient([]),
        )

    assert list(outside.rglob("*")) == []


def test_different_hash_collision_preserves_existing_output_and_withholds_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    existing_subtitle = book_dir / "subtitles/v4/ja.srt"
    existing_subtitle.parent.mkdir(parents=True)
    existing_bytes = b"preexisting-different-subtitle\n"
    existing_subtitle.write_bytes(existing_bytes)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert existing_subtitle.read_bytes() == existing_bytes
    assert not (book_dir / "manifest-v4.json").exists()


@pytest.mark.parametrize("rejected_stage", ["preview", "final"])
def test_video_qa_failure_retains_diagnostics_and_withholds_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    rejected_stage: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, passing_validate = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    def reject_selected_stage(
        build: VideoBuild,
        profile: object,
        *,
        evidence: object | None = None,
    ) -> QaReport:
        report = passing_validate(build, profile, evidence=evidence)
        stage = "preview" if build.preview else "final"
        if stage == rejected_stage:
            return replace(report, errors=(f"forced {stage} QA failure",))
        return report

    with pytest.raises(ValueError, match=rf"{rejected_stage.title()} video QA did not pass"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=reject_selected_stage,
        )

    rejected_build_dir = artifact_root / f"video/0001/v4/build-{rejected_stage}"
    assert rejected_build_dir.is_dir()
    assert (rejected_build_dir / f".0001-{rejected_stage}-v4.candidate.mp4").is_file()
    assert not (book_dir / "manifest-v4.json").exists()


def test_v5_build_retains_complete_audio_provenance_and_preserves_v4(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    media_qa = importlib.import_module("jgr.media_qa")
    validate_audio_provenance = getattr(media_qa, "validate_audio_provenance", None)
    assert validate_audio_provenance is not None
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    v4_manifest = book_dir / "manifest-v4.json"
    v4_manifest.write_bytes(b"immutable-v4-manifest\n")
    v4_report = project_root / "reports/batch-0001/0001-v4-media-qa.json"
    v4_report.parent.mkdir(parents=True)
    v4_report.write_bytes(b"immutable-v4-report\n")
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    assert result.artifact_version == "v5"
    assert (book_dir / "manifest-v5.json").is_file()
    assert (project_root / "reports/batch-0001/0001-v5-media-qa.json").is_file()
    assert v4_manifest.read_bytes() == b"immutable-v4-manifest\n"
    assert v4_report.read_bytes() == b"immutable-v4-report\n"
    outputs = {asset.logical_name: asset for asset in result.manifest.outputs}
    normalized_names = {name for name in outputs if name.startswith("audio:")}
    source_names = {name for name in outputs if name.startswith("audio-source:")}
    query_names = {name for name in outputs if name.startswith("audio-query:")}
    source_query_names = {
        name for name in outputs if name.startswith("audio-source-query:")
    }
    assert len(normalized_names) == 7
    assert len(source_names) == 7
    assert len(query_names) == 7
    assert len(source_query_names) == 7
    audit_paths = {
        name: artifact_root / outputs[name].uri
        for name in query_names
    }
    assert validate_audio_provenance(artifact_root, audit_paths) == ()
    for name, audit_path in audit_paths.items():
        audit = json.loads(audit_path.read_text(encoding="utf-8"))
        assert audit["schema_version"] == 2
        source_path = artifact_root / audit["source_wav_uri"]
        normalized_path = artifact_root / audit["normalized_wav_uri"]
        source_query_path = artifact_root / audit["synthesis_query_uri"]
        assert audit["source_wav_sha256"] == sha256_file(source_path)
        assert audit["normalized_wav_sha256"] == sha256_file(normalized_path)
        assert audit["synthesis_query_sha256"] == sha256_file(source_query_path)
        stem = name.removeprefix("audio-query:")
        assert outputs[f"audio-source:{stem}"].uri == audit["source_wav_uri"]
        assert outputs[f"audio:{stem}"].uri == audit["normalized_wav_uri"]
        assert outputs[f"audio-source-query:{stem}"].uri == audit["synthesis_query_uri"]


@pytest.mark.parametrize(
    "tampered_artifact",
    ["query", "source", "normalized", "source-query"],
)
def test_audio_provenance_qa_rejects_every_tampered_chain_link(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tampered_artifact: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    media_qa = importlib.import_module("jgr.media_qa")
    validate_audio_provenance = getattr(media_qa, "validate_audio_provenance", None)
    assert validate_audio_provenance is not None
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    outputs = {asset.logical_name: asset for asset in result.manifest.outputs}
    query_name = "audio-query:guided-story:s01-l01"
    query_path = artifact_root / outputs[query_name].uri
    audit = json.loads(query_path.read_text(encoding="utf-8"))
    if tampered_artifact == "query":
        audit["query"]["text"] = "tampered"
        query_path.write_text(
            json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
            encoding="utf-8",
        )
    elif tampered_artifact == "source":
        (artifact_root / audit["source_wav_uri"]).write_bytes(b"tampered source")
    elif tampered_artifact == "normalized":
        (artifact_root / audit["normalized_wav_uri"]).write_bytes(b"tampered normalized")
    else:
        (artifact_root / audit["synthesis_query_uri"]).write_bytes(
            b"tampered synthesis query"
        )

    errors = validate_audio_provenance(artifact_root, {query_name: query_path})

    assert errors
    assert any(query_name in error for error in errors)


@pytest.mark.parametrize(
    ("uri_field", "hash_field", "linked_prefix"),
    [
        ("source_wav_uri", "source_wav_sha256", "audio-source:"),
        ("normalized_wav_uri", "normalized_wav_sha256", "audio:"),
        (
            "synthesis_query_uri",
            "synthesis_query_sha256",
            "audio-source-query:",
        ),
    ],
)
def test_v5_retry_rejects_provenance_redirected_away_from_manifest_before_nemo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    uri_field: str,
    hash_field: str,
    linked_prefix: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    outputs = {asset.logical_name: asset for asset in result.manifest.outputs}
    query_name = "audio-query:guided-story:s01-l01"
    query_path = artifact_root / outputs[query_name].uri
    audit = json.loads(query_path.read_text(encoding="utf-8"))
    if linked_prefix == "audio-source-query:":
        original = artifact_root / audit[uri_field]
        redirected_path = original.with_name(f"redirected-{original.name}")
        shutil.copyfile(original, redirected_path)
        audit[uri_field] = redirected_path.relative_to(artifact_root).as_posix()
        audit[hash_field] = sha256_file(redirected_path)
    else:
        redirected = outputs[f"{linked_prefix}listening-story:s01-l01"]
        audit[uri_field] = redirected.uri
        audit[hash_field] = redirected.sha256
    _write_json(query_path, audit)
    report_path = project_root / "reports/batch-0001/0001-v5-media-qa.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["outputs"][query_name]["sha256"] = sha256_file(query_path)
    manifest_path, manifest = _rehash_media_qa(
        project_root=project_root,
        book_dir=book_dir,
        report=report,
    )
    _replace_manifest_asset(
        manifest,
        query_name,
        sha256=sha256_file(query_path),
        size_bytes=query_path.stat().st_size,
    )
    _write_json(manifest_path, manifest)

    with pytest.raises(ValueError, match="does not match manifest output"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v5",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


@pytest.mark.parametrize(
    "unsafe_case",
    [
        "traversal-source",
        "traversal-source-query",
        "symlink-source",
        "symlink-source-query",
    ],
)
def test_audio_provenance_qa_rejects_unsafe_source_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    unsafe_case: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    media_qa = importlib.import_module("jgr.media_qa")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    outputs = {asset.logical_name: asset for asset in result.manifest.outputs}
    query_name = "audio-query:guided-story:s01-l01"
    query_path = artifact_root / outputs[query_name].uri
    audit = json.loads(query_path.read_text(encoding="utf-8"))
    uri_field = (
        "synthesis_query_uri" if unsafe_case.endswith("source-query") else "source_wav_uri"
    )
    if unsafe_case.startswith("traversal"):
        audit[uri_field] = "../outside"
        _write_json(query_path, audit)
    else:
        source_path = artifact_root / audit[uri_field]
        outside = tmp_path / source_path.name
        source_path.rename(outside)
        source_path.symlink_to(outside)

    errors = media_qa.validate_audio_provenance(
        artifact_root,
        {query_name: query_path},
    )

    assert errors
    assert any(query_name in error for error in errors)


def test_identical_v5_retry_reuses_manifest_without_any_nemo_calls(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    first = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    manifest_path = book_dir / "manifest-v5.json"
    original_bytes = manifest_path.read_bytes()
    original_sha256 = sha256_file(manifest_path)
    fixed_timestamp = 1_700_000_000_000_000_000
    os.utime(manifest_path, ns=(fixed_timestamp, fixed_timestamp))

    class ForbiddenNemoClient:
        def engine_version(self) -> str:
            raise AssertionError("idempotent retry must not call Nemo")

        def speakers(self) -> tuple[NemoSpeaker, ...]:
            raise AssertionError("idempotent retry must not call Nemo")

        def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
            raise AssertionError((text, style_id))

        def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
            raise AssertionError((query, style_id))

    second = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=ForbiddenNemoClient(),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    assert second.manifest == first.manifest
    assert second.preview_path == first.preview_path
    assert second.final_path == first.final_path
    assert manifest_path.read_bytes() == original_bytes
    assert sha256_file(manifest_path) == original_sha256
    assert manifest_path.stat().st_mtime_ns == fixed_timestamp


@pytest.mark.parametrize("tamper", ["qa-uri", "history-output"])
def test_v5_retry_rejects_inconsistent_manifest_history_before_nemo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tamper: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    manifest_path = book_dir / "manifest-v5.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if tamper == "qa-uri":
        manifest["history"][0]["evidence"]["qa_report"] = "reports/wrong.json"
    else:
        manifest["history"][-1]["evidence"]["outputs"][0]["sha256"] = "0" * 64
    _write_json(manifest_path, manifest)

    with pytest.raises(ValueError, match="history"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v5",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


@pytest.mark.parametrize(
    "tamper",
    ["dimensions", "codec", "faststart", "loudness", "peak", "black"],
)
def test_v5_retry_rejects_hash_consistent_forged_qa_measurements_before_nemo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    tamper: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    report_path = project_root / "reports/batch-0001/0001-v5-media-qa.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if tamper == "dimensions":
        report["media"].update(width=1, height=1)
    elif tamper == "codec":
        report["media"]["video_codec"] = "vp9"
    elif tamper == "faststart":
        report["media"]["faststart"] = False
    elif tamper == "loudness":
        report["loudness"]["integrated_lufs"] = 999.0
    elif tamper == "peak":
        report["loudness"]["true_peak_dbtp"] = 999.0
    else:
        report["black_intervals"] = [[0.0, 1.0]]
    _rehash_media_qa(project_root=project_root, book_dir=book_dir, report=report)

    with pytest.raises(ValueError, match="QA measurements"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v5",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


@pytest.mark.parametrize(
    "removed_name",
    [
        "audio:guided-story:s01-l01",
        "audio:listening-story:s01-l01",
        "audio:vocabulary:intro",
        "audio:vocabulary:v01",
        "audio-query:guided-story:s01-l01",
        "audio-source:guided-story:s01-l01",
        "audio-source-query:guided-story:s01-l01",
        "frame:cover",
    ],
)
def test_v5_retry_rejects_hash_consistent_incomplete_inventory_before_nemo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    removed_name: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    report_path = project_root / "reports/batch-0001/0001-v5-media-qa.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["outputs"].pop(removed_name)
    manifest_path, manifest = _rehash_media_qa(
        project_root=project_root,
        book_dir=book_dir,
        report=report,
    )
    manifest["outputs"] = [
        asset for asset in manifest["outputs"] if asset["logical_name"] != removed_name
    ]
    for transition in manifest["history"]:
        transition["evidence"]["outputs"] = [
            asset
            for asset in transition["evidence"]["outputs"]
            if asset["logical_name"] != removed_name
        ]
    _write_json(manifest_path, manifest)

    with pytest.raises(ValueError, match="output inventory"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v5",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


@pytest.mark.parametrize(
    ("artifact_version", "redirected_version"),
    [("v4", "v5"), ("v5", "v4")],
)
def test_versioned_retry_rejects_hash_consistent_cross_namespace_redirect_before_nemo(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    artifact_version: str,
    redirected_version: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version=artifact_version,
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    logical_name = "audio:guided-story:s01-l01"
    asset = next(output for output in result.manifest.outputs if output.logical_name == logical_name)
    redirected_uri = asset.uri.replace(
        f"/{artifact_version}/",
        f"/{redirected_version}/",
    )
    redirected_path = artifact_root / redirected_uri
    redirected_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(artifact_root / asset.uri, redirected_path)
    report_path = (
        project_root
        / f"reports/batch-0001/0001-{artifact_version}-media-qa.json"
    )
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["outputs"][logical_name]["path"] = redirected_uri
    manifest_path, manifest = _rehash_media_qa(
        project_root=project_root,
        book_dir=book_dir,
        report=report,
        artifact_version=artifact_version,
    )
    _replace_manifest_asset(manifest, logical_name, uri=redirected_uri)
    _write_json(manifest_path, manifest)

    with pytest.raises(ValueError, match="namespace"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


def test_retry_after_pre_manifest_failure_reuses_durable_synthesis_cache(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, passing_validate = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    first_events: list[str] = []

    def reject_preview(
        build: VideoBuild,
        profile: object,
        *,
        evidence: object | None = None,
    ) -> QaReport:
        report = passing_validate(build, profile, evidence=evidence)
        return replace(report, errors=("forced preview failure",)) if build.preview else report

    with pytest.raises(ValueError, match="Preview video QA did not pass"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v5",
            nemo_client=RecordingNemoClient(first_events),
            render_video=render_video,
            validate_rendered_video=reject_preview,
        )
    assert any(event.startswith("synthesize:") for event in first_events)
    assert not (book_dir / "manifest-v5.json").exists()
    second_events: list[str] = []

    media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v5",
        nemo_client=RecordingNemoClient(second_events),
        render_video=render_video,
        validate_rendered_video=passing_validate,
    )

    assert not any(event.startswith(("query:", "synthesize:")) for event in second_events)
    assert (book_dir / "manifest-v5.json").is_file()


def test_v6_requires_schema_three_before_engine_calls(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)

    with pytest.raises(ValueError, match="schema-3"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v6",
            nemo_client=_ForbiddenNemoClient(),
        )


def test_v7_predecessor_is_v6_manifest(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    book_dir = tmp_path / "book"

    assert media_pipeline.predecessor_manifest(book_dir, "v7") == (
        book_dir / "manifest-v6.json"
    )


def test_v7_requires_schema_three_before_engine_calls(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)

    with pytest.raises(ValueError, match="schema-3"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v7",
            nemo_client=_ForbiddenNemoClient(),
        )


def test_v8_predecessor_is_assets_ready_baseline(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    book_dir = tmp_path / "0002-aoi-kasa"
    assert media_pipeline.predecessor_manifest(book_dir, "v8") == book_dir / "manifest.json"


def test_v9_prefers_v8_predecessor_and_falls_back_to_v7(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    book_dir = tmp_path / "book"
    book_dir.mkdir()
    v7 = book_dir / "manifest-v7.json"
    v7.write_text("{}\n", encoding="utf-8")
    assert media_pipeline.predecessor_manifest(book_dir, "v9") == v7
    v8 = book_dir / "manifest-v8.json"
    v8.write_text("{}\n", encoding="utf-8")
    assert media_pipeline.predecessor_manifest(book_dir, "v9") == v8


@pytest.mark.parametrize(
    ("failure_case", "expected_error"),
    [
        pytest.param("schema_two", "schema-3", id="schema_two"),
        pytest.param("missing_baseline", "Missing v8 predecessor", id="missing_baseline"),
        pytest.param("wrong_book", "Invalid v8 predecessor manifest", id="wrong_book"),
        pytest.param("wrong_state", "Invalid v8 predecessor manifest", id="wrong_state"),
        pytest.param("wrong_artifact", "Invalid v8 predecessor manifest", id="wrong_artifact"),
        pytest.param(
            "post_validation_mutation",
            "Input changed during media build: .*manifest.json",
            id="post_validation_mutation",
        ),
    ],
)
def test_v8_rejects_invalid_initial_rollout_lineage_before_nemo_or_output_install(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_case: str,
    expected_error: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    baseline = _write_v8_baseline(book_dir)
    if failure_case != "schema_two":
        _promote_book_to_schema_three(book_dir)
    if failure_case == "missing_baseline":
        baseline.unlink()
    elif failure_case == "wrong_book":
        _write_v8_baseline(book_dir, book_id="9999")
    elif failure_case == "wrong_state":
        _write_v8_baseline(book_dir, state=BuildState.FINAL_QC_PASSED)
    elif failure_case == "wrong_artifact":
        _write_v8_baseline(book_dir, artifact_version="v7")
    elif failure_case == "post_validation_mutation":
        original_sha256_file = media_pipeline.sha256_file
        baseline_bytes = baseline.read_bytes()

        def mutate_baseline_for_snapshot(path: Path) -> str:
            if path == baseline:
                baseline.write_bytes(baseline_bytes + b"mutation-after-validation\n")
                try:
                    return original_sha256_file(path)
                finally:
                    baseline.write_bytes(baseline_bytes)
            return original_sha256_file(path)

        monkeypatch.setattr(media_pipeline, "sha256_file", mutate_baseline_for_snapshot)

    _seed_book_0001_versioned_fixture_bytes(project_root, book_dir, artifact_root)
    immutable_before = _book_0001_baseline_and_versioned_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    )
    assert immutable_before
    assert _book_0001_v8_output_files(project_root, artifact_root) == set()

    with pytest.raises((FileNotFoundError, ValueError), match=expected_error):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v8",
            nemo_client=_ForbiddenNemoClient(),
        )

    assert _book_0001_baseline_and_versioned_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    ) == immutable_before
    assert _book_0001_v8_output_files(project_root, artifact_root) == set()


@pytest.mark.parametrize(
    ("artifact_version", "predecessor_version"),
    [
        pytest.param("v6", "v5", id="v6"),
        pytest.param("v7", "v6", id="v7"),
    ],
)
@pytest.mark.parametrize(
    "invalid_field",
    [
        pytest.param("schema_version", id="wrong_schema"),
        pytest.param("book_id", id="wrong_book"),
        pytest.param("artifact_version", id="wrong_version"),
        pytest.param("state", id="non_final"),
    ],
)
def test_versioned_media_rejects_structurally_invalid_predecessor_before_nemo(
    tmp_path: Path,
    artifact_version: str,
    predecessor_version: str,
    invalid_field: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _promote_book_to_schema_three(book_dir)
    predecessor_path = book_dir / f"manifest-{predecessor_version}.json"
    predecessor_payload: dict[str, object] = {
        "schema_version": 2,
        "book_id": "0001",
        "artifact_version": predecessor_version,
        "state": BuildState.FINAL_QC_PASSED.value,
    }
    invalid_values: dict[str, object] = {
        "schema_version": 1,
        "book_id": "9999",
        "artifact_version": artifact_version,
        "state": BuildState.PREVIEW_RENDERED.value,
    }
    predecessor_payload[invalid_field] = invalid_values[invalid_field]
    _write_json(predecessor_path, predecessor_payload)
    predecessor_bytes = predecessor_path.read_bytes()

    def artifact_snapshot() -> dict[str, bytes]:
        return {
            path.relative_to(artifact_root).as_posix(): path.read_bytes()
            for path in artifact_root.rglob("*")
            if path.is_file()
        }

    artifacts_before = artifact_snapshot()
    manifest_path = book_dir / f"manifest-{artifact_version}.json"
    subtitle_dir = book_dir / "subtitles" / artifact_version
    qa_report_path = (
        project_root / f"reports/batch-0001/0001-{artifact_version}-media-qa.json"
    )

    with pytest.raises(ValueError, match=rf"Invalid {artifact_version} predecessor manifest"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=_ForbiddenNemoClient(),
        )

    assert predecessor_path.read_bytes() == predecessor_bytes
    assert artifact_snapshot() == artifacts_before
    assert not manifest_path.exists()
    assert not subtitle_dir.exists()
    assert not qa_report_path.exists()


@pytest.mark.parametrize("predecessor_version", ["v7", "v8"])
@pytest.mark.parametrize(
    "invalid_field",
    ["schema_version", "book_id", "artifact_version", "state"],
)
def test_v9_rejects_structurally_invalid_predecessor_before_nemo_or_output_install(
    tmp_path: Path,
    predecessor_version: str,
    invalid_field: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _promote_book_to_schema_three(book_dir)
    predecessor_path = book_dir / f"manifest-{predecessor_version}.json"
    predecessor_payload: dict[str, object] = {
        "schema_version": 2,
        "book_id": "0001",
        "artifact_version": predecessor_version,
        "state": BuildState.FINAL_QC_PASSED.value,
    }
    invalid_values: dict[str, object] = {
        "schema_version": 1,
        "book_id": "9999",
        "artifact_version": "v9",
        "state": BuildState.PREVIEW_RENDERED.value,
    }
    predecessor_payload[invalid_field] = invalid_values[invalid_field]
    _write_json(predecessor_path, predecessor_payload)
    predecessor_bytes = predecessor_path.read_bytes()

    historical_before = _book_0001_v9_history_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    )

    with pytest.raises(ValueError, match="Invalid v9 predecessor manifest"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v9",
            nemo_client=_ForbiddenNemoClient(),
        )

    assert predecessor_path.read_bytes() == predecessor_bytes
    assert _book_0001_v9_history_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    ) == historical_before
    assert _book_0001_v9_output_files(project_root, artifact_root) == set()
    assert not (book_dir / "manifest-v9.json").exists()
    assert not (book_dir / "subtitles/v9").exists()
    assert not (project_root / "reports/batch-0001/0001-v9-media-qa.json").exists()


def test_v9_requires_v7_or_v8_predecessor_before_nemo_or_output_install(
    tmp_path: Path,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _promote_book_to_schema_three(book_dir)

    with pytest.raises(FileNotFoundError, match="Missing v9 predecessor"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v9",
            nemo_client=_ForbiddenNemoClient(),
        )

    assert _book_0001_v9_output_files(project_root, artifact_root) == set()
    assert not (book_dir / "manifest-v9.json").exists()
    assert not (book_dir / "subtitles/v9").exists()
    assert not (project_root / "reports/batch-0001/0001-v9-media-qa.json").exists()


@pytest.mark.parametrize("predecessor_version", ["v7", "v8"])
def test_v9_rejects_predecessor_change_after_structure_validation_without_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    predecessor_version: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _promote_book_to_schema_three(book_dir)
    predecessor = _write_v9_predecessor(book_dir, predecessor_version)
    _seed_book_0001_v9_historical_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
        selected_predecessor=predecessor,
    )
    predecessor_bytes = predecessor.read_bytes()
    historical_before = _book_0001_v9_history_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    )
    assert historical_before
    original_sha256_file = media_pipeline.sha256_file

    def mutate_predecessor_for_snapshot(path: Path) -> str:
        if path == predecessor:
            predecessor.write_bytes(predecessor_bytes + b"mutation-after-validation\n")
            try:
                return original_sha256_file(path)
            finally:
                predecessor.write_bytes(predecessor_bytes)
        return original_sha256_file(path)

    monkeypatch.setattr(media_pipeline, "sha256_file", mutate_predecessor_for_snapshot)

    with pytest.raises(
        ValueError,
        match=rf"Input changed during media build: .*manifest-{predecessor_version}.json",
    ):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v9",
            nemo_client=_ForbiddenNemoClient(),
        )

    assert predecessor.read_bytes() == predecessor_bytes
    assert _book_0001_v9_history_fixture_bytes(
        project_root,
        book_dir,
        artifact_root,
    ) == historical_before
    assert _book_0001_v9_output_files(project_root, artifact_root) == set()
    assert not (book_dir / "manifest-v9.json").exists()
    assert not (book_dir / "subtitles/v9").exists()
    assert not (project_root / "reports/batch-0001/0001-v9-media-qa.json").exists()


@pytest.mark.parametrize("artifact_version", ["v4", "v5"])
def test_v4_and_v5_still_require_schema_two(
    tmp_path: Path,
    artifact_version: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _promote_book_to_schema_three(book_dir)

    with pytest.raises(ValueError, match="schema-2"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=_ForbiddenNemoClient(),
        )


def test_v6_uses_only_v6_audio_video_thumbnail_subtitle_frame_and_qa_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v5_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v6",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    outputs = {asset.logical_name: asset.uri for asset in result.manifest.outputs}
    assert result.preview_path == artifact_root / "video/0001/0001-preview-v6.mp4"
    assert result.final_path == artifact_root / "video/0001/0001-final-v6.mp4"
    assert result.thumbnail_path == artifact_root / "thumbnails/0001-v6.jpg"
    assert result.ja_subtitle_path == book_dir / "subtitles/v6/ja.srt"
    assert result.zh_tw_subtitle_path == book_dir / "subtitles/v6/zh-TW.srt"
    assert all(
        uri.startswith("audio/0001/v6/")
        for name, uri in outputs.items()
        if name.startswith(
            ("audio:", "audio-query:", "audio-source:", "audio-source-query:")
        )
    )
    assert all(
        uri.startswith("video/0001/v6/frames/")
        for name, uri in outputs.items()
        if name.startswith("frame:")
    )
    assert outputs["preview"] == "video/0001/0001-preview-v6.mp4"
    assert outputs["final"] == "video/0001/0001-final-v6.mp4"
    assert outputs["thumbnail"] == "thumbnails/0001-v6.jpg"
    assert "/subtitles/v6/" in outputs["subtitle-ja"]
    assert "/subtitles/v6/" in outputs["subtitle-zh-TW"]
    assert outputs["media-qa"] == "reports/batch-0001/0001-v6-media-qa.json"


def test_v6_manifest_supersedes_exact_v5_manifest_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    predecessor = _write_v5_predecessor(book_dir)
    predecessor_bytes = predecessor.read_bytes()
    predecessor_sha256 = hashlib.sha256(predecessor_bytes).hexdigest()
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v6",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    predecessor_name = predecessor.relative_to(project_root).as_posix()
    assert result.manifest.schema_version == 2
    assert result.manifest.supersedes_manifest_sha256 == predecessor_sha256
    assert result.manifest.input_sha256[predecessor_name] == predecessor_sha256
    assert all(
        transition.evidence.input_sha256[predecessor_name] == predecessor_sha256
        for transition in result.manifest.history
    )


def test_v7_uses_only_v7_audio_video_thumbnail_subtitle_frame_and_qa_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v6_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v7",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    outputs = {asset.logical_name: asset.uri for asset in result.manifest.outputs}
    assert result.preview_path == artifact_root / "video/0001/0001-preview-v7.mp4"
    assert result.final_path == artifact_root / "video/0001/0001-final-v7.mp4"
    assert result.thumbnail_path == artifact_root / "thumbnails/0001-v7.jpg"
    assert result.ja_subtitle_path == book_dir / "subtitles/v7/ja.srt"
    assert result.zh_tw_subtitle_path == book_dir / "subtitles/v7/zh-TW.srt"
    assert all(
        uri.startswith("audio/0001/v7/")
        for name, uri in outputs.items()
        if name.startswith(
            ("audio:", "audio-query:", "audio-source:", "audio-source-query:")
        )
    )
    assert all(
        uri.startswith("video/0001/v7/frames/")
        for name, uri in outputs.items()
        if name.startswith("frame:")
    )
    assert outputs["preview"] == "video/0001/0001-preview-v7.mp4"
    assert outputs["final"] == "video/0001/0001-final-v7.mp4"
    assert outputs["thumbnail"] == "thumbnails/0001-v7.jpg"
    assert "/subtitles/v7/" in outputs["subtitle-ja"]
    assert "/subtitles/v7/" in outputs["subtitle-zh-TW"]
    assert outputs["media-qa"] == "reports/batch-0001/0001-v7-media-qa.json"


def test_v9_uses_only_v9_audio_video_thumbnail_subtitle_frame_and_qa_paths(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v9_predecessor(book_dir, "v8")
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v9",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    outputs = {asset.logical_name: asset.uri for asset in result.manifest.outputs}
    assert result.preview_path == artifact_root / "video/0001/0001-preview-v9.mp4"
    assert result.final_path == artifact_root / "video/0001/0001-final-v9.mp4"
    assert result.thumbnail_path == artifact_root / "thumbnails/0001-v9.jpg"
    assert result.ja_subtitle_path == book_dir / "subtitles/v9/ja.srt"
    assert result.zh_tw_subtitle_path == book_dir / "subtitles/v9/zh-TW.srt"
    assert all(
        uri.startswith("audio/0001/v9/")
        for name, uri in outputs.items()
        if name.startswith(
            ("audio:", "audio-query:", "audio-source:", "audio-source-query:")
        )
    )
    assert all(
        uri.startswith("video/0001/v9/frames/")
        for name, uri in outputs.items()
        if name.startswith("frame:")
    )
    assert outputs["preview"] == "video/0001/0001-preview-v9.mp4"
    assert outputs["final"] == "video/0001/0001-final-v9.mp4"
    assert outputs["thumbnail"] == "thumbnails/0001-v9.jpg"
    assert "/subtitles/v9/" in outputs["subtitle-ja"]
    assert "/subtitles/v9/" in outputs["subtitle-zh-TW"]
    assert outputs["media-qa"] == "reports/batch-0001/0001-v9-media-qa.json"
    assert (book_dir / "manifest-v9.json").is_file()


def test_v7_manifest_supersedes_exact_v6_manifest_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    predecessor = _write_v6_predecessor(book_dir)
    predecessor_bytes = predecessor.read_bytes()
    predecessor_sha256 = hashlib.sha256(predecessor_bytes).hexdigest()
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )

    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v7",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    predecessor_name = predecessor.relative_to(project_root).as_posix()
    assert result.manifest.schema_version == 2
    assert result.manifest.supersedes_manifest_sha256 == predecessor_sha256
    assert result.manifest.input_sha256[predecessor_name] == predecessor_sha256
    assert all(
        transition.evidence.input_sha256[predecessor_name] == predecessor_sha256
        for transition in result.manifest.history
    )


@pytest.mark.parametrize(
    "alignment_source",
    ["src/jgr/alignment.py", "src/jgr/alignment_render.py"],
)
def test_v7_alignment_sources_are_inputs_and_mutation_invalidates_fast_reuse(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    alignment_source: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v6_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v7",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    manifest_path = book_dir / "manifest-v7.json"
    manifest_bytes = manifest_path.read_bytes()
    required_sources = {"src/jgr/alignment.py", "src/jgr/alignment_render.py"}

    assert required_sources <= result.manifest.input_sha256.keys()
    assert all(
        required_sources <= transition.evidence.input_sha256.keys()
        for transition in result.manifest.history
    )

    source_path = project_root / alignment_source
    source_path.write_bytes(source_path.read_bytes() + b"\n# provenance mutation\n")

    with pytest.raises(ArtifactCollisionError, match="manifest inputs differ"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v7",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert manifest_path.read_bytes() == manifest_bytes


def test_v7_rejects_predecessor_substitution_after_structure_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    predecessor = _write_v6_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    validate_json = BuildManifest.model_validate_json
    substituted = False

    def validate_then_substitute(data: str | bytes) -> BuildManifest:
        nonlocal substituted
        manifest = validate_json(data)
        if not substituted:
            predecessor.write_bytes(
                b'{"schema_version":2,"book_id":"wrong","artifact_version":"v6"}\n'
            )
            substituted = True
        return manifest

    monkeypatch.setattr(
        BuildManifest,
        "model_validate_json",
        staticmethod(validate_then_substitute),
    )
    events: list[str] = []

    with pytest.raises(ValueError, match="Input changed during media build: .*manifest-v6.json"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v7",
            nemo_client=RecordingNemoClient(events),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert substituted
    assert events == []
    assert not (book_dir / "manifest-v7.json").exists()
    assert not (artifact_root / "video/0001/0001-preview-v7.mp4").exists()
    assert not (artifact_root / "video/0001/0001-final-v7.mp4").exists()
    assert not (artifact_root / "thumbnails/0001-v7.jpg").exists()
    assert not (project_root / "reports/batch-0001/0001-v7-media-qa.json").exists()


@pytest.mark.parametrize(
    "alignment_source",
    ["src/jgr/alignment.py", "src/jgr/alignment_render.py"],
)
def test_v6_alignment_sources_are_inputs_and_mutation_invalidates_fast_reuse(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    alignment_source: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v5_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v6",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    manifest_path = book_dir / "manifest-v6.json"
    manifest_bytes = manifest_path.read_bytes()
    required_sources = {"src/jgr/alignment.py", "src/jgr/alignment_render.py"}

    assert required_sources <= result.manifest.input_sha256.keys()
    assert all(
        required_sources <= transition.evidence.input_sha256.keys()
        for transition in result.manifest.history
    )

    source_path = project_root / alignment_source
    source_path.write_bytes(source_path.read_bytes() + b"\n# provenance mutation\n")

    with pytest.raises(ArtifactCollisionError, match="manifest inputs differ"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v6",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert manifest_path.read_bytes() == manifest_bytes


def test_v6_rejects_predecessor_substitution_after_structure_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    predecessor = _write_v5_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    validate_json = BuildManifest.model_validate_json
    substituted = False

    def validate_then_substitute(data: str | bytes) -> BuildManifest:
        nonlocal substituted
        manifest = validate_json(data)
        if not substituted:
            predecessor.write_bytes(
                b'{"schema_version":2,"book_id":"wrong","artifact_version":"v5"}\n'
            )
            substituted = True
        return manifest

    monkeypatch.setattr(
        BuildManifest,
        "model_validate_json",
        staticmethod(validate_then_substitute),
    )
    events: list[str] = []

    with pytest.raises(ValueError, match="Input changed during media build: .*manifest-v5.json"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v6",
            nemo_client=RecordingNemoClient(events),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert substituted
    assert events == []
    assert not (book_dir / "manifest-v6.json").exists()
    assert not (artifact_root / "video/0001/0001-preview-v6.mp4").exists()
    assert not (artifact_root / "video/0001/0001-final-v6.mp4").exists()
    assert not (artifact_root / "thumbnails/0001-v6.jpg").exists()
    assert not (project_root / "reports/batch-0001/0001-v6-media-qa.json").exists()


@pytest.mark.parametrize("redirected_output", ["audio", "frame"])
def test_v6_fast_reuse_rejects_redirected_or_mixed_version_outputs(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    redirected_output: str,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    _write_v5_predecessor(book_dir)
    _promote_book_to_schema_three(book_dir)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    result = media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v6",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )
    logical_name = (
        "audio:guided-story:s01-l01" if redirected_output == "audio" else "frame:cover"
    )
    asset = next(
        output for output in result.manifest.outputs if output.logical_name == logical_name
    )
    redirected_uri = asset.uri.replace("/v6/", "/v5/")
    redirected_path = artifact_root / redirected_uri
    redirected_path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(artifact_root / asset.uri, redirected_path)
    report_path = project_root / "reports/batch-0001/0001-v6-media-qa.json"
    report = json.loads(report_path.read_text(encoding="utf-8"))
    report["outputs"][logical_name]["path"] = redirected_uri
    manifest_path, manifest = _rehash_media_qa(
        project_root=project_root,
        book_dir=book_dir,
        report=report,
        artifact_version="v6",
    )
    _replace_manifest_asset(manifest, logical_name, uri=redirected_uri)
    _write_json(manifest_path, manifest)

    with pytest.raises(ValueError, match="v6 namespace"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v6",
            nemo_client=_ForbiddenNemoClient(),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )


def test_v6_collision_cannot_change_existing_v4_or_v5_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    for artifact_version in ("v4", "v5"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    def versioned_snapshot() -> dict[str, str]:
        snapshot: dict[str, str] = {}
        for label, root in (("project", project_root), ("artifact", artifact_root)):
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                relative = path.relative_to(root).as_posix()
                namespaced = f"/{relative}"
                if any(
                    f"/{version}/" in namespaced
                    or f"-{version}." in namespaced
                    or f"-{version}-" in namespaced
                    for version in ("v4", "v5")
                ):
                    snapshot[f"{label}:{relative}"] = sha256_file(path)
        return snapshot

    before = versioned_snapshot()
    assert before
    _promote_book_to_schema_three(book_dir)
    collision = book_dir / "subtitles/v6/ja.srt"
    collision.parent.mkdir(parents=True)
    collision.write_bytes(b"preexisting-v6-subtitle\n")

    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v6",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert versioned_snapshot() == before


def test_failed_v7_build_cannot_change_existing_v4_v5_or_v6_bytes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root, book_dir, artifact_root = _prepare_pipeline_project(tmp_path)
    render_video, validate_video = _install_fast_pipeline_fakes(
        media_pipeline,
        monkeypatch,
    )
    for artifact_version in ("v4", "v5"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version=artifact_version,
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )
    _promote_book_to_schema_three(book_dir)
    media_pipeline.build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v6",
        nemo_client=RecordingNemoClient([]),
        render_video=render_video,
        validate_rendered_video=validate_video,
    )

    def versioned_snapshot() -> dict[str, bytes]:
        snapshot: dict[str, bytes] = {}
        for label, root in (("project", project_root), ("artifact", artifact_root)):
            for path in root.rglob("*"):
                if not path.is_file():
                    continue
                relative = path.relative_to(root).as_posix()
                namespaced = f"/{relative}"
                if any(
                    f"/{version}/" in namespaced
                    or f"-{version}." in namespaced
                    or f"-{version}-" in namespaced
                    for version in ("v4", "v5", "v6")
                ):
                    snapshot[f"{label}:{relative}"] = path.read_bytes()
        return snapshot

    before = versioned_snapshot()
    assert before
    collision = book_dir / "subtitles/v7/ja.srt"
    collision.parent.mkdir(parents=True)
    collision.write_bytes(b"preexisting-v7-subtitle\n")

    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v7",
            nemo_client=RecordingNemoClient([]),
            render_video=render_video,
            validate_rendered_video=validate_video,
        )

    assert versioned_snapshot() == before
