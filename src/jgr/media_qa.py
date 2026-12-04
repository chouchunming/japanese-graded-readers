from __future__ import annotations

import json
import re
import struct
import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from PIL import Image

from jgr.manifest import advance_manifest
from jgr.media_config import VideoProfile
from jgr.models import BuildManifest, BuildState, TransitionEvidence
from jgr.subtitles import SubtitleLanguage, parse_srt, render_srt
from jgr.timeline import Timeline

if TYPE_CHECKING:
    from jgr.video import VideoBuild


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
    timeline: Timeline
    audio_paths: Mapping[str, Path]
    ja_subtitle_path: Path
    zh_tw_subtitle_path: Path
    thumbnail_path: Path
    credit_text: str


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


def validate_final_evidence(
    evidence: FinalQaEvidence,
    profile: VideoProfile,
) -> tuple[str, ...]:
    errors: list[str] = []
    expected_audio = {
        f"{cue.pass_name}:{cue.line_id}"
        for cue in evidence.timeline.line_cues
        if cue.pass_name is not None and cue.line_id is not None
    }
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

    subtitle_specs: tuple[tuple[str, Path, SubtitleLanguage], ...] = (
        ("Japanese", evidence.ja_subtitle_path, "ja"),
        ("Traditional Chinese", evidence.zh_tw_subtitle_path, "zh-TW"),
    )
    for label, path, language in subtitle_specs:
        try:
            value = path.read_text(encoding="utf-8")
            parse_srt(value)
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
    if evidence.credit_text != "音声：VOICEVOX Nemo":
        errors.append("credit text is not exact")
    if evidence.timeline.duration_ms <= 0 or not evidence.timeline.cues:
        errors.append("timeline is empty")
    if profile.width != 1920 or profile.height != 1080:
        errors.append("video profile does not use the approved frame size")
    return tuple(errors)


def validate_video(
    build: VideoBuild,
    profile: VideoProfile,
    *,
    evidence: FinalQaEvidence | None = None,
) -> QaReport:
    media = probe_media(build.output_path)
    loudness = measure_loudness(build.output_path)
    errors: list[str] = []
    decode_error = _decode_error(build.output_path)
    if decode_error is not None:
        errors.append(decode_error)
    black_intervals = _detect_black_intervals(build.output_path)
    if black_intervals:
        errors.append(f"unexpected black intervals: {black_intervals}")
    if evidence is None:
        if not build.preview:
            errors.append("final QA evidence is required")
    else:
        if evidence.timeline.book_id != build.book_id:
            errors.append("QA timeline book ID does not match the video build")
        errors.extend(validate_final_evidence(evidence, profile))
    expected_video_codec = "h264" if profile.video_codec == "libx264" else profile.video_codec
    checks = (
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
            abs(media.duration_seconds - build.expected_duration_seconds) <= 1 / profile.fps,
            (
                f"duration is {media.duration_seconds:.3f}s; "
                f"expected {build.expected_duration_seconds:.3f}s"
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
