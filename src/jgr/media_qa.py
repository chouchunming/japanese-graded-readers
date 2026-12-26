from __future__ import annotations

import array
import hashlib
import json
import math
import re
import struct
import subprocess
import sys
import tempfile
import wave
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Any, cast

from PIL import Image, ImageChops, ImageStat

from jgr.audio import inspect_wav
from jgr.manifest import advance_manifest, sha256_file
from jgr.media_config import FontBundle, VideoProfile
from jgr.models import BookSpec, BuildManifest, BuildState, SceneSpec, TransitionEvidence
from jgr.subtitles import SrtCue, SubtitleLanguage, parse_srt, render_srt
from jgr.text_render import (
    EXACT_CREDIT_TEXT,
    render_cover,
    render_credit,
    render_illustration_frame,
    render_intermission,
    render_scene_frame,
)
from jgr.timeline import Timeline, TimelineCue
from jgr.validation import beginner_level_requires_romaji
from jgr.video import VideoBuild, cue_key, plan_frame_spans, timeline_sha256
from jgr.vocabulary_render import CardState, render_vocabulary_card, render_vocabulary_intro

CREDIT_BACKGROUND = "#F6F0E3"
CREDIT_GLYPH_MASK_THRESHOLD = 10
CREDIT_GLYPH_ERROR_THRESHOLD = 20.0


@dataclass(frozen=True)
class MediaReport:
    path: Path
    duration_seconds: float
    video_streams: int
    audio_streams: int
    video_codec: str
    pixel_format: str
    width: int
    height: int
    fps: float
    audio_codec: str
    sample_rate: int
    audio_channels: int
    faststart: bool


@dataclass(frozen=True)
class LoudnessReport:
    integrated_lufs: float
    true_peak_dbtp: float
    loudness_range_lu: float
    threshold_lufs: float


@dataclass(frozen=True)
class QaReport:
    media: MediaReport
    loudness: LoudnessReport
    black_intervals: tuple[tuple[float, float], ...]
    errors: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.errors


@dataclass(frozen=True)
class FinalQaEvidence:
    book: BookSpec
    timeline: Timeline
    font_bundle: FontBundle
    illustration_paths: Mapping[str, Path]
    frame_paths: Mapping[str, Path]
    audio_paths: Mapping[str, Path]
    ja_subtitle_path: Path
    zh_tw_subtitle_path: Path
    thumbnail_path: Path
    credit_text: str


def _stable_json_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _audio_provenance_path(artifact_root: Path, uri: object) -> Path:
    if not isinstance(uri, str):
        raise TypeError("provenance URI is not a string")
    relative = PurePosixPath(uri)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError(f"provenance URI is unsafe: {uri}")
    path = artifact_root.joinpath(*relative.parts)
    resolved_root = artifact_root.resolve(strict=True)
    resolved = path.resolve(strict=True)
    if resolved != path or not resolved.is_relative_to(resolved_root):
        raise ValueError(f"provenance URI escapes artifact root: {uri}")
    return path


def validate_audio_provenance(
    artifact_root: Path,
    audit_paths: Mapping[str, Path],
) -> tuple[str, ...]:
    errors: list[str] = []
    shared_fields = (
        "cache_key",
        "engine_digest",
        "speaker_uuid",
        "style_id",
        "source_text",
        "spoken_text",
        "applied_pronunciation_rules",
        "query",
        "query_sha256",
    )
    for logical_name, audit_path in sorted(audit_paths.items()):
        try:
            if not audit_path.is_file():
                raise ValueError("provenance audit does not exist")
            audit_value = json.loads(audit_path.read_text(encoding="utf-8"))
            if not isinstance(audit_value, dict):
                raise TypeError("provenance audit is not an object")
            audit = cast(dict[str, Any], audit_value)
            if audit.get("schema_version") != 2:
                raise ValueError("provenance audit schema is not 2")
            query = audit.get("query")
            if not isinstance(query, dict):
                raise TypeError("provenance query is not an object")
            if audit.get("query_sha256") != _stable_json_sha256(query):
                raise ValueError("query SHA-256 does not match")

            source_path = _audio_provenance_path(
                artifact_root,
                audit.get("source_wav_uri"),
            )
            normalized_path = _audio_provenance_path(
                artifact_root,
                audit.get("normalized_wav_uri"),
            )
            synthesis_query_path = _audio_provenance_path(
                artifact_root,
                audit.get("synthesis_query_uri"),
            )
            source_sha256 = sha256_file(source_path)
            normalized_sha256 = sha256_file(normalized_path)
            synthesis_query_sha256 = sha256_file(synthesis_query_path)
            if audit.get("source_wav_sha256") != source_sha256:
                raise ValueError("source WAV SHA-256 does not match")
            if audit.get("normalized_wav_sha256") != normalized_sha256:
                raise ValueError("normalized WAV SHA-256 does not match")
            if audit.get("synthesis_query_sha256") != synthesis_query_sha256:
                raise ValueError("synthesis query SHA-256 does not match")

            synthesis_value = json.loads(
                synthesis_query_path.read_text(encoding="utf-8")
            )
            if not isinstance(synthesis_value, dict):
                raise TypeError("synthesis query audit is not an object")
            synthesis_audit = cast(dict[str, Any], synthesis_value)
            if synthesis_audit.get("schema_version") != 1:
                raise ValueError("synthesis query audit schema is not 1")
            if synthesis_audit.get("wav_sha256") != source_sha256:
                raise ValueError("synthesis query does not match source WAV")
            synthesis_query = synthesis_audit.get("query")
            if not isinstance(synthesis_query, dict):
                raise TypeError("synthesis query is not an object")
            if synthesis_audit.get("query_sha256") != _stable_json_sha256(
                synthesis_query
            ):
                raise ValueError("synthesis query SHA-256 does not match")
            mismatched = next(
                (
                    field
                    for field in shared_fields
                    if type(audit.get(field)) is not type(synthesis_audit.get(field))
                    or audit.get(field) != synthesis_audit.get(field)
                ),
                None,
            )
            if mismatched is not None:
                raise ValueError(
                    f"normalized provenance differs from synthesis audit: {mismatched}"
                )
        except (OSError, UnicodeError, json.JSONDecodeError, TypeError, ValueError) as error:
            errors.append(f"{logical_name}: {error}")
    return tuple(errors)


def advance_after_final_qa(
    manifest: BuildManifest,
    evidence: TransitionEvidence,
    qa: QaReport,
) -> BuildManifest:
    if not qa.passed:
        raise ValueError(f"final QA did not pass: {qa.errors}")
    return advance_manifest(manifest, BuildState.FINAL_QC_PASSED, evidence)


def _protected(command: list[str]) -> list[str]:
    return ["caffeinate", "-i", "-m", *command] if sys.platform == "darwin" else command


def _fraction(value: str) -> float:
    numerator, denominator = value.split("/", maxsplit=1)
    if float(denominator) == 0:
        raise ValueError(f"Invalid media frame rate: {value}")
    return float(numerator) / float(denominator)


def _has_faststart(path: Path) -> bool:
    atom_positions: dict[bytes, int] = {}
    with path.open("rb") as handle:
        position = 0
        file_size = path.stat().st_size
        while position + 8 <= file_size:
            header = handle.read(8)
            if len(header) != 8:
                break
            size, atom_type = struct.unpack(">I4s", header)
            header_size = 8
            if size == 1:
                extended = handle.read(8)
                if len(extended) != 8:
                    break
                size = struct.unpack(">Q", extended)[0]
                header_size = 16
            elif size == 0:
                size = file_size - position
            if size < header_size:
                break
            atom_positions.setdefault(atom_type, position)
            position += size
            if position > file_size:
                break
            handle.seek(position)
    return b"moov" in atom_positions and b"mdat" in atom_positions and atom_positions[b"moov"] < atom_positions[b"mdat"]


def probe_media(path: Path) -> MediaReport:
    command = _protected(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            (
                "format=duration:stream=index,codec_type,codec_name,pix_fmt,width,height,"
                "r_frame_rate,sample_rate,channels"
            ),
            "-of",
            "json",
            str(path),
        ]
    )
    try:
        completed = subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise ValueError(f"ffprobe failed for {path}: {error.stderr.strip()[-1000:]}") from error
    payload = cast(dict[str, Any], json.loads(completed.stdout))
    streams = cast(list[dict[str, Any]], payload.get("streams", []))
    video = [stream for stream in streams if stream.get("codec_type") == "video"]
    audio = [stream for stream in streams if stream.get("codec_type") == "audio"]
    if len(video) != 1 or len(audio) != 1:
        raise ValueError(f"Expected one video and one audio stream: {path}")
    video_stream = video[0]
    audio_stream = audio[0]
    duration = float(cast(dict[str, Any], payload["format"])["duration"])
    return MediaReport(
        path=path,
        duration_seconds=duration,
        video_streams=len(video),
        audio_streams=len(audio),
        video_codec=str(video_stream["codec_name"]),
        pixel_format=str(video_stream["pix_fmt"]),
        width=int(video_stream["width"]),
        height=int(video_stream["height"]),
        fps=_fraction(str(video_stream["r_frame_rate"])),
        audio_codec=str(audio_stream["codec_name"]),
        sample_rate=int(audio_stream["sample_rate"]),
        audio_channels=int(audio_stream["channels"]),
        faststart=_has_faststart(path),
    )


def measure_loudness(path: Path) -> LoudnessReport:
    command = _protected(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-nostats",
            "-i",
            str(path),
            "-vn",
            "-af",
            "loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ]
    )
    try:
        completed = subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        raise ValueError(
            f"loudness measurement failed for {path}: {error.stderr.strip()[-1000:]}"
        ) from error
    start = completed.stderr.rfind("{")
    end = completed.stderr.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"loudness measurement returned no JSON for {path}")
    payload = cast(dict[str, Any], json.loads(completed.stderr[start : end + 1]))
    return LoudnessReport(
        integrated_lufs=float(payload["input_i"]),
        true_peak_dbtp=float(payload["input_tp"]),
        loudness_range_lu=float(payload["input_lra"]),
        threshold_lufs=float(payload["input_thresh"]),
    )


def _decode_error(path: Path) -> str | None:
    completed = subprocess.run(
        _protected(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-i",
                str(path),
                "-f",
                "null",
                "-",
            ]
        ),
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode == 0:
        return None
    detail = completed.stderr.strip()[-1000:]
    return f"full decode failed: {detail}"


def _detect_black_intervals(path: Path) -> tuple[tuple[float, float], ...]:
    completed = subprocess.run(
        _protected(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-i",
                str(path),
                "-vf",
                "blackdetect=d=0.25:pix_th=0.02",
                "-an",
                "-f",
                "null",
                "-",
            ]
        ),
        check=False,
        capture_output=True,
        text=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.strip()[-1000:]
        raise ValueError(f"black-frame detection failed for {path}: {detail}")
    matches = re.finditer(
        r"black_start:(?P<start>\d+(?:\.\d+)?)\s+black_end:(?P<end>\d+(?:\.\d+)?)",
        completed.stderr,
    )
    return tuple((float(match.group("start")), float(match.group("end"))) for match in matches)


def _canonical_frame_mismatch(cue: TimelineCue, key: str) -> str:
    if cue.kind == "listening_story_line":
        return "listening frame is not image-only"
    if cue.kind == "vocabulary_prompt":
        return "vocabulary prompt contains translation"
    if cue.kind == "credit":
        return "credit frame does not match the canonical renderer"
    return f"frame does not match the canonical renderer: {key}"


def _validate_canonical_frames(
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    errors: list[str] = []
    scenes_by_id = {scene.id: scene for scene in evidence.book.scenes}

    def illustration_for(scene_id: str | None) -> tuple[SceneSpec, Path]:
        if scene_id is None or scene_id not in scenes_by_id:
            raise ValueError(f"unknown scene: {scene_id}")
        scene = scenes_by_id[scene_id]
        illustration = evidence.illustration_paths.get(scene.image)
        if illustration is None or not illustration.is_file():
            raise ValueError(f"missing approved illustration: {scene.image}")
        return scene, illustration

    with tempfile.TemporaryDirectory(prefix="jgr-canonical-frame-qa-") as directory:
        output_dir = Path(directory)
        for index, cue in enumerate(evidence.timeline.cues):
            key = cue_key(cue)
            output_path = output_dir / f"{index:03}.png"
            try:
                if cue.kind == "cover":
                    first_scene = evidence.book.scenes[0]
                    illustration = evidence.illustration_paths.get(first_scene.image)
                    if illustration is None or not illustration.is_file():
                        raise ValueError(
                            f"missing approved illustration: {first_scene.image}"
                        )
                    rendered = render_cover(
                        evidence.book,
                        illustration_path=illustration,
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                    )
                elif cue.kind in {"line", "guided_story_line"}:
                    scene, illustration = illustration_for(cue.scene_id)
                    active_line_id = cue.active_line_id or cue.line_id
                    if active_line_id is None:
                        raise ValueError("story cue is missing an active line ID")
                    rendered = render_scene_frame(
                        scene,
                        active_line_id=active_line_id,
                        illustration_path=illustration,
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                        show_romaji=beginner_level_requires_romaji(evidence.book.level),
                        picture_first=evidence.book.level.casefold()
                        in {"start", "1a", "1b", "1c", "1d"},
                    )
                elif cue.kind == "listening_story_line":
                    _, illustration = illustration_for(cue.scene_id)
                    rendered = render_illustration_frame(
                        illustration_path=illustration,
                        output_path=output_path,
                        profile=profile,
                    )
                elif cue.kind == "listening_transition":
                    rendered = render_intermission(
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                    )
                elif cue.kind == "vocabulary_intro":
                    rendered = render_vocabulary_intro(
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                    )
                elif cue.kind in {"vocabulary_prompt", "vocabulary_reveal"}:
                    if cue.vocabulary_index is None:
                        raise ValueError("vocabulary cue is missing an index")
                    vocabulary = evidence.book.vocabulary[cue.vocabulary_index - 1]
                    _, illustration = illustration_for(vocabulary.scene_id)
                    state: CardState = (
                        "prompt" if cue.kind == "vocabulary_prompt" else "reveal"
                    )
                    rendered = render_vocabulary_card(
                        vocabulary,
                        state=state,
                        index=cue.vocabulary_index,
                        total=len(evidence.book.vocabulary),
                        illustration_path=illustration,
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                        contain_illustration=evidence.book.level.casefold()
                        in {"1a", "1b", "1c", "1d"},
                        level=evidence.book.level,
                    )
                elif cue.kind == "credit":
                    rendered = render_credit(
                        output_path=output_path,
                        font_bundle=evidence.font_bundle,
                        profile=profile,
                    )
                else:
                    raise ValueError(f"unsupported cue kind: {cue.kind}")
            except (IndexError, OSError, ValueError) as error:
                errors.append(f"canonical frame validation failed for {key}: {error}")
                continue
            evidence_path = evidence.frame_paths.get(key)
            if (
                evidence_path is not None
                and evidence_path.is_file()
                and sha256_file(evidence_path) != rendered.sha256
            ):
                errors.append(_canonical_frame_mismatch(cue, key))
    return tuple(errors)


def _traditional_chinese_vocabulary_is_early(
    subtitles: Sequence[SrtCue],
    evidence: FinalQaEvidence,
) -> bool:
    prompt_start_by_index = {
        cue.vocabulary_index: cue.start_ms
        for cue in evidence.timeline.cues
        if cue.kind == "vocabulary_prompt" and cue.vocabulary_index is not None
    }
    for cue in evidence.timeline.cues:
        if cue.kind != "vocabulary_reveal" or cue.vocabulary_index is None:
            continue
        prompt_start = prompt_start_by_index.get(cue.vocabulary_index)
        if prompt_start is None:
            continue
        try:
            translation = evidence.book.vocabulary[
                cue.vocabulary_index - 1
            ].translation_zh_tw
        except IndexError:
            continue
        if any(
            subtitle.text == translation
            and prompt_start <= subtitle.start_ms < cue.start_ms
            for subtitle in subtitles
        ):
            return True
    return False


def validate_final_evidence(
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    errors: list[str] = []
    if evidence.book.id != evidence.timeline.book_id:
        errors.append("book ID does not match QA timeline")
    if any(
        cue.kind == "vocabulary_intro"
        and cue.end_ms - cue.start_ms != round(profile.vocabulary_intro_seconds * 1000)
        for cue in evidence.timeline.cues
    ):
        errors.append("vocabulary introduction duration does not match the video profile")
    expected_frame_keys = tuple(cue_key(cue) for cue in evidence.timeline.cues)
    expected_frames = set(expected_frame_keys)
    if len(expected_frames) != len(expected_frame_keys):
        errors.append("timeline cue frame keys are not unique")
    actual_frames = set(evidence.frame_paths)
    missing_frames = sorted(expected_frames - actual_frames)
    extra_frames = sorted(actual_frames - expected_frames)
    if missing_frames:
        errors.append(f"missing cue frames: {', '.join(missing_frames)}")
    if extra_frames:
        errors.append(f"unexpected cue frames: {', '.join(extra_frames)}")
    for key, path in evidence.frame_paths.items():
        try:
            with Image.open(path) as frame:
                frame.load()
                if frame.size != (profile.width, profile.height):
                    errors.append(f"frame {key} is {frame.width}x{frame.height}")
        except (OSError, ValueError) as error:
            errors.append(f"frame {key} is invalid: {error}")
    errors.extend(_validate_canonical_frames(evidence, profile))

    expected_audio = {cue_key(cue) for cue in evidence.timeline.audio_cues}
    actual_audio = set(evidence.audio_paths)
    missing_audio = sorted(expected_audio - actual_audio)
    extra_audio = sorted(actual_audio - expected_audio)
    if missing_audio:
        errors.append(f"missing audio lines: {', '.join(missing_audio)}")
    if extra_audio:
        errors.append(f"unexpected audio lines: {', '.join(extra_audio)}")
    missing_files = sorted(key for key, path in evidence.audio_paths.items() if not path.is_file())
    if missing_files:
        errors.append(f"audio files do not exist: {', '.join(missing_files)}")
    cue_by_audio_key = {
        cue_key(cue): cue
        for cue in evidence.timeline.audio_cues
        if cue.audio_start_ms is not None and cue.audio_end_ms is not None
    }
    for key, path in evidence.audio_paths.items():
        if not path.is_file():
            continue
        cue = cue_by_audio_key.get(key)
        if cue is None:
            errors.append(f"audio cue timing is missing: {key}")
            continue
        if (
            cast(int, cue.audio_start_ms) < cue.start_ms
            or cast(int, cue.audio_end_ms) > cue.end_ms
        ):
            errors.append(f"audio interval exceeds cue boundary: {key}")
        try:
            wav = inspect_wav(path)
        except (OSError, ValueError) as error:
            errors.append(f"audio {key} is invalid: {error}")
            continue
        if wav.sample_rate != profile.audio_sample_rate or wav.channels != 1:
            errors.append(
                f"audio {key} format is {wav.sample_rate} Hz/{wav.channels} channels"
            )
        expected_duration = cast(int, cue.audio_end_ms) - cast(int, cue.audio_start_ms)
        if abs(wav.duration_seconds - expected_duration / 1000) > 0.002:
            errors.append(
                f"audio {key} duration is {wav.duration_seconds:.6f}s; "
                f"expected {expected_duration / 1000:.6f}s"
            )

    subtitle_specs: tuple[tuple[str, Path, SubtitleLanguage], ...] = (
        ("Japanese", evidence.ja_subtitle_path, "ja"),
        ("Traditional Chinese", evidence.zh_tw_subtitle_path, "zh-TW"),
    )
    for label, path, language in subtitle_specs:
        try:
            value = path.read_text(encoding="utf-8")
            parsed = parse_srt(value)
            if language == "zh-TW" and _traditional_chinese_vocabulary_is_early(
                parsed, evidence
            ):
                errors.append(
                    "Traditional Chinese subtitles reveal vocabulary too early"
                )
            expected = render_srt(evidence.timeline, language)
            if value != expected:
                errors.append(f"{label} subtitles do not match the canonical timeline")
        except (OSError, UnicodeError, ValueError) as error:
            errors.append(f"{label} subtitles are invalid: {error}")

    try:
        with Image.open(evidence.thumbnail_path) as thumbnail:
            thumbnail.load()
            if thumbnail.size != (1280, 720):
                errors.append(f"thumbnail size is {thumbnail.width}x{thumbnail.height}")
    except (OSError, ValueError) as error:
        errors.append(f"thumbnail is invalid: {error}")
    if evidence.thumbnail_path.is_file() and evidence.thumbnail_path.stat().st_size > 2 * 1024 * 1024:
        errors.append("thumbnail exceeds 2 MB")
    if evidence.credit_text != EXACT_CREDIT_TEXT and "credit text is not exact" not in errors:
        errors.append("credit text is not exact")
    if evidence.timeline.duration_ms <= 0 or not evidence.timeline.cues:
        errors.append("timeline is empty")
    if profile.width != 1920 or profile.height != 1080:
        errors.append("video profile does not use the approved frame size")
    return tuple(errors)


def _validate_build_provenance(
    build: VideoBuild,
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    errors: list[str] = []
    required_values = (
        build.timeline_sha256,
        build.frame_sha256,
        build.audio_sha256,
        build.segment_sha256,
        build.staged_sha256,
        build.output_sha256,
    )
    if not all(required_values):
        errors.append("video build provenance is incomplete")
        return tuple(errors)

    if timeline_sha256(evidence.timeline) != build.timeline_sha256:
        errors.append("timeline SHA-256 does not match the video build")

    expected_frame_hashes = dict(build.frame_sha256)
    if len(expected_frame_hashes) != len(build.frame_sha256):
        errors.append("video build contains duplicate frame provenance keys")
    if set(expected_frame_hashes) != set(evidence.frame_paths):
        errors.append("frame provenance keys do not match QA evidence")
    for key, expected_hash in expected_frame_hashes.items():
        path = evidence.frame_paths.get(key)
        if path is not None and path.is_file() and sha256_file(path) != expected_hash:
            errors.append(f"frame SHA-256 does not match the video build: {key}")

    expected_audio_hashes = dict(build.audio_sha256)
    if len(expected_audio_hashes) != len(build.audio_sha256):
        errors.append("video build contains duplicate audio provenance keys")
    if set(expected_audio_hashes) != set(evidence.audio_paths):
        errors.append("audio provenance keys do not match QA evidence")
    for key, expected_hash in expected_audio_hashes.items():
        path = evidence.audio_paths.get(key)
        if path is not None and path.is_file() and sha256_file(path) != expected_hash:
            errors.append(f"audio SHA-256 does not match the video build: {key}")

    if len(build.segment_paths) != len(build.segment_sha256):
        errors.append("segment provenance count does not match the video build")
    segment_hashes = dict(build.segment_sha256)
    if len(segment_hashes) != len(build.segment_sha256):
        errors.append("video build contains duplicate segment provenance keys")
    if {path.name for path in build.segment_paths} != set(segment_hashes):
        errors.append("segment provenance paths do not match the video build")
    for path in build.segment_paths:
        if not path.is_file():
            errors.append(f"rendered segment does not exist: {path.name}")
        elif sha256_file(path) != segment_hashes.get(path.name):
            errors.append(f"rendered segment SHA-256 does not match: {path.name}")

    if not build.staged_path.is_file():
        errors.append("staged video does not exist")
    elif sha256_file(build.staged_path) != build.staged_sha256:
        errors.append("staged video SHA-256 does not match the video build")
    if not build.output_path.is_file():
        errors.append("output video does not exist")
    elif sha256_file(build.output_path) != build.output_sha256:
        errors.append("output video SHA-256 does not match the video build")

    spans = plan_frame_spans(evidence.timeline, fps=profile.fps)
    planned_duration = spans[-1].end_frame / profile.fps
    if abs(planned_duration - build.expected_duration_seconds) > 1 / profile.fps:
        errors.append("frame plan duration does not match the video build")
    if len(spans) != len(build.segment_paths):
        errors.append("frame plan cue count does not match rendered segments")
    return tuple(errors)


def _validate_rendered_frames(
    path: Path,
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    spans = plan_frame_spans(evidence.timeline, fps=profile.fps)
    frame_numbers = [span.start_frame + span.frame_count // 2 for span in spans]
    select = "+".join(f"eq(n\\,{number})" for number in frame_numbers)
    errors: list[str] = []
    with tempfile.TemporaryDirectory(prefix="jgr-frame-qa-") as directory:
        pattern = Path(directory) / "%04d.png"
        completed = subprocess.run(
            _protected(
                [
                    "ffmpeg",
                    "-nostdin",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(path),
                    "-vf",
                    f"select={select}",
                    "-fps_mode",
                    "vfr",
                    "-frames:v",
                    str(len(frame_numbers)),
                    str(pattern),
                ]
            ),
            check=False,
            capture_output=True,
            text=True,
        )
        if completed.returncode != 0:
            detail = completed.stderr.strip()[-1000:]
            return (f"cue frame extraction failed: {detail}",)
        extracted = sorted(Path(directory).glob("*.png"))
        if len(extracted) != len(evidence.timeline.cues):
            return (
                (
                    f"cue frame extraction produced {len(extracted)} frames; "
                    f"expected {len(evidence.timeline.cues)}"
                ),
            )
        for cue, actual_path in zip(evidence.timeline.cues, extracted):
            key = cue_key(cue)
            expected_path = evidence.frame_paths.get(key)
            if expected_path is None or not expected_path.is_file():
                continue
            try:
                with (
                    Image.open(expected_path).convert("RGB") as expected,
                    Image.open(actual_path).convert("RGB") as actual,
                ):
                    if actual.size != expected.size:
                        errors.append(f"rendered frame size mismatch: {key}")
                        continue
                    difference = ImageChops.difference(expected, actual)
                    mean_error = sum(ImageStat.Stat(difference).mean) / 3
                    tile_error = max(
                        sum(ImageStat.Stat(difference.crop((x, y, x + 120, y + 120))).mean)
                        / 3
                        for y in range(0, difference.height, 120)
                        for x in range(0, difference.width, 120)
                    )
                    if mean_error > 8.0 or tile_error > 8.0:
                        errors.append(
                            f"rendered frame mismatch: {key} "
                            f"(mean error {mean_error:.2f}, tile error {tile_error:.2f})"
                        )
                    if key == "credit":
                        credit_top = round(expected.height * 520 / 1080)
                        credit_bottom = round(expected.height * 650 / 1080)
                        credit_box = (0, credit_top, expected.width, credit_bottom)
                        expected_credit = expected.crop(credit_box)
                        actual_credit = actual.crop(credit_box)
                        background = Image.new(
                            "RGB", expected_credit.size, CREDIT_BACKGROUND
                        )
                        glyph_mask = (
                            ImageChops.difference(expected_credit, background)
                            .convert("L")
                            .point(
                                lambda value: (
                                    255
                                    if value > CREDIT_GLYPH_MASK_THRESHOLD
                                    else 0
                                )
                            )
                        )
                        glyph_pixels = glyph_mask.histogram()[255]
                        if glyph_pixels == 0:
                            errors.append("rendered credit text mask is empty")
                        else:
                            credit_difference = ImageChops.difference(
                                expected_credit, actual_credit
                            )
                            glyph_error = (
                                sum(
                                    ImageStat.Stat(
                                        credit_difference, mask=glyph_mask
                                    ).mean
                                )
                                / 3
                            )
                            if glyph_error > CREDIT_GLYPH_ERROR_THRESHOLD:
                                errors.append(
                                    "rendered credit text mismatch "
                                    f"(glyph error {glyph_error:.2f})"
                                )
            except (OSError, ValueError) as error:
                errors.append(f"rendered frame comparison failed for {key}: {error}")
    return tuple(errors)


def _read_wav_samples(path: Path) -> array.array[int]:
    with wave.open(str(path), "rb") as reader:
        samples = array.array("h")
        samples.frombytes(reader.readframes(reader.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def _audio_features(
    samples: Sequence[int],
    *,
    block_size: int,
) -> tuple[tuple[float, ...], tuple[float, ...]]:
    energy: list[float] = []
    zero_crossings: list[float] = []
    for offset in range(0, len(samples) - block_size + 1, block_size):
        block = samples[offset : offset + block_size]
        energy.append(math.log1p(sum(sample * sample for sample in block) / block_size))
        crossings = sum(
            (block[index] < 0) != (block[index - 1] < 0)
            for index in range(1, block_size)
        )
        zero_crossings.append(crossings / block_size)
    return tuple(energy), tuple(zero_crossings)


def _pearson_correlation(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or len(left) < 2:
        return 0.0
    left_mean = sum(left) / len(left)
    right_mean = sum(right) / len(right)
    left_energy = sum((value - left_mean) ** 2 for value in left)
    right_energy = sum((value - right_mean) ** 2 for value in right)
    if left_energy < 1e-9 or right_energy < 1e-9:
        return 0.0
    covariance = sum(
        (left_value - left_mean) * (right_value - right_mean)
        for left_value, right_value in zip(left, right)
    )
    return covariance / math.sqrt(left_energy * right_energy)


def _narration_fingerprint_score(
    source: Sequence[int],
    rendered: Sequence[int],
    *,
    expected_start: int,
    expected_end: int,
    sample_rate: int,
) -> float:
    block_size = sample_rate // 100
    pad_blocks = 12
    window_start = max(0, expected_start - pad_blocks * block_size)
    window_end = min(len(rendered), expected_end + pad_blocks * block_size)
    source_energy, source_crossings = _audio_features(source, block_size=block_size)
    window_energy, window_crossings = _audio_features(
        rendered[window_start:window_end],
        block_size=block_size,
    )
    feature_count = len(source_energy)
    if feature_count < 2 or len(window_energy) < feature_count:
        return 0.0
    best = -1.0
    for offset in range(len(window_energy) - feature_count + 1):
        energy_score = _pearson_correlation(
            source_energy,
            window_energy[offset : offset + feature_count],
        )
        crossing_score = _pearson_correlation(
            source_crossings,
            window_crossings[offset : offset + feature_count],
        )
        best = max(best, 0.7 * energy_score + 0.3 * crossing_score)
    return best


def _validate_rendered_narration(
    path: Path,
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    completed = subprocess.run(
        _protected(
            [
                "ffmpeg",
                "-nostdin",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(path),
                "-map",
                "0:a:0",
                "-ac",
                "1",
                "-ar",
                str(profile.audio_sample_rate),
                "-f",
                "s16le",
                "-",
            ]
        ),
        check=False,
        capture_output=True,
    )
    if completed.returncode != 0:
        detail = completed.stderr.decode("utf-8", errors="replace").strip()[-1000:]
        return (f"narration decode failed: {detail}",)
    samples = array.array("h")
    samples.frombytes(completed.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    errors: list[str] = []
    for cue in evidence.timeline.audio_cues:
        key = cue_key(cue)
        if cue.audio_start_ms is None or cue.audio_end_ms is None:
            errors.append(f"narration interval is missing: {key}")
            continue
        start = round(cue.audio_start_ms * profile.audio_sample_rate / 1000)
        end = round(cue.audio_end_ms * profile.audio_sample_rate / 1000)
        interval = samples[start:end]
        if not interval:
            errors.append(f"narration interval is outside decoded audio: {key}")
            continue
        rms = math.sqrt(sum(sample * sample for sample in interval) / len(interval))
        if rms < 50:
            errors.append(f"silent narration interval: {key} (RMS {rms:.2f})")
            continue
        source_path = evidence.audio_paths.get(key)
        if source_path is None or not source_path.is_file():
            continue
        try:
            source_samples = _read_wav_samples(source_path)
        except (OSError, EOFError, wave.Error) as error:
            errors.append(f"narration source decode failed for {key}: {error}")
            continue
        fingerprint_score = _narration_fingerprint_score(
            source_samples,
            samples,
            expected_start=start,
            expected_end=end,
            sample_rate=profile.audio_sample_rate,
        )
        if fingerprint_score < 0.9:
            errors.append(
                f"narration content mismatch: {key} (score {fingerprint_score:.3f})"
            )
    return tuple(errors)


def validate_technical_media(
    path: Path,
    profile: VideoProfile,
    *,
    expected_duration_seconds: float,
) -> QaReport:
    """Probe and validate the non-semantic final-media contract."""
    media = probe_media(path)
    loudness = measure_loudness(path)
    errors: list[str] = []
    decode_error = _decode_error(path)
    if decode_error is not None:
        errors.append(decode_error)
    black_intervals = _detect_black_intervals(path)
    malformed_black_interval = next(
        (
            interval
            for interval in black_intervals
            if len(interval) != 2
            or not all(math.isfinite(value) for value in interval)
            or interval[0] < 0
            or interval[1] < interval[0]
        ),
        None,
    )
    if malformed_black_interval is not None:
        errors.append(f"black interval is invalid: {malformed_black_interval}")
    if black_intervals:
        errors.append(f"unexpected black intervals: {black_intervals}")

    finite_measurements = {
        "duration": media.duration_seconds,
        "frame rate": media.fps,
        "expected duration": expected_duration_seconds,
        "integrated loudness": loudness.integrated_lufs,
        "true peak": loudness.true_peak_dbtp,
        "loudness range": loudness.loudness_range_lu,
        "loudness threshold": loudness.threshold_lufs,
    }
    for label, value in finite_measurements.items():
        if not math.isfinite(value):
            errors.append(f"{label} is not finite")

    expected_video_codec = (
        "h264" if profile.video_codec == "libx264" else profile.video_codec
    )
    checks = (
        (media.video_streams == 1, f"video streams is {media.video_streams}"),
        (media.audio_streams == 1, f"audio streams is {media.audio_streams}"),
        (media.video_codec == expected_video_codec, f"video codec is {media.video_codec}"),
        (media.pixel_format == profile.pixel_format, f"pixel format is {media.pixel_format}"),
        (
            (media.width, media.height) == (profile.width, profile.height),
            f"frame size is {media.width}x{media.height}",
        ),
        (abs(media.fps - profile.fps) < 0.001, f"frame rate is {media.fps}"),
        (media.audio_codec == profile.audio_codec, f"audio codec is {media.audio_codec}"),
        (media.sample_rate == profile.audio_sample_rate, f"sample rate is {media.sample_rate}"),
        (media.audio_channels == 2, f"audio channels is {media.audio_channels}"),
        (media.faststart, "faststart atom is missing"),
        (
            abs(media.duration_seconds - expected_duration_seconds) <= 1 / profile.fps,
            (
                f"duration is {media.duration_seconds:.3f}s; "
                f"expected {expected_duration_seconds:.3f}s"
            ),
        ),
        (
            abs(loudness.integrated_lufs - profile.loudness_lufs) <= 0.5,
            f"integrated loudness is {loudness.integrated_lufs:.2f} LUFS",
        ),
        (
            loudness.true_peak_dbtp <= profile.true_peak_dbtp,
            f"true peak is {loudness.true_peak_dbtp:.2f} dBTP",
        ),
    )
    errors.extend(message for passed, message in checks if not passed)
    return QaReport(
        media=media,
        loudness=loudness,
        black_intervals=black_intervals,
        errors=tuple(errors),
    )


def validate_video(
    build: VideoBuild,
    profile: VideoProfile,
    *,
    evidence: FinalQaEvidence | None = None,
) -> QaReport:
    technical = validate_technical_media(
        build.output_path,
        profile,
        expected_duration_seconds=build.expected_duration_seconds,
    )
    errors = list(technical.errors)
    if evidence is None:
        if not build.preview:
            errors.append("final QA evidence is required")
    else:
        if evidence.timeline.book_id != build.book_id:
            errors.append("QA timeline book ID does not match the video build")
        errors.extend(validate_final_evidence(evidence, profile))
        errors.extend(_validate_build_provenance(build, evidence, profile))
        errors.extend(_validate_rendered_frames(build.output_path, evidence, profile))
        errors.extend(_validate_rendered_narration(build.output_path, evidence, profile))
    return QaReport(
        media=technical.media,
        loudness=technical.loudness,
        black_intervals=technical.black_intervals,
        errors=tuple(errors),
    )
