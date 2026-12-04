from __future__ import annotations

import json
import struct
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, cast

from jgr.media_config import VideoProfile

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
    errors: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.errors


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
        raise ValueError(f"loudness measurement failed for {path}: {error.stderr.strip()[-1000:]}") from error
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


def validate_video(build: VideoBuild, profile: VideoProfile) -> QaReport:
    media = probe_media(build.output_path)
    loudness = measure_loudness(build.output_path)
    errors: list[str] = []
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
            loudness.true_peak_dbtp <= profile.true_peak_dbtp + 0.1,
            f"true peak is {loudness.true_peak_dbtp:.2f} dBTP",
        ),
    )
    errors.extend(message for passed, message in checks if not passed)
    return QaReport(media=media, loudness=loudness, errors=tuple(errors))
