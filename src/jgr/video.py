from __future__ import annotations

import subprocess
import sys
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from jgr.media_config import VideoProfile
from jgr.timeline import Timeline, TimelineCue


@dataclass(frozen=True)
class VideoBuild:
    book_id: str
    output_path: Path
    staged_path: Path
    segment_paths: tuple[Path, ...]
    expected_duration_seconds: float
    preview: bool


def cue_key(cue: TimelineCue) -> str:
    if cue.kind == "line":
        if cue.pass_name is None or cue.line_id is None:
            raise ValueError("Line cue is missing pass or line ID")
        return f"{cue.pass_name}:{cue.line_id}"
    return cue.kind


def _protected(command: list[str]) -> list[str]:
    return ["caffeinate", "-i", "-m", *command] if sys.platform == "darwin" else command


def _run(command: list[str]) -> None:
    try:
        subprocess.run(_protected(command), check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip()[-2000:]
        raise RuntimeError(f"ffmpeg failed: {detail}") from error


def _ffconcat_quote(path: Path) -> str:
    return str(path.resolve()).replace("'", "'\\''")


def build_segment_command(
    cue: TimelineCue,
    *,
    frame_path: Path,
    audio_path: Path | None,
    output_path: Path,
    profile: VideoProfile,
) -> list[str]:
    duration_seconds = (cue.end_ms - cue.start_ms) / 1000
    command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-loop",
        "1",
        "-framerate",
        str(profile.fps),
        "-i",
        str(frame_path),
    ]
    if audio_path is None:
        command.extend(
            [
                "-f",
                "lavfi",
                "-i",
                f"anullsrc=channel_layout=mono:sample_rate={profile.audio_sample_rate}",
                "-filter_complex",
                f"[1:a]atrim=duration={duration_seconds:.3f}[a]",
            ]
        )
    else:
        if cue.audio_start_ms is None:
            raise ValueError(f"Line cue has no audio start: {cue.line_id}")
        delay_ms = cue.audio_start_ms - cue.start_ms
        command.extend(
            [
                "-i",
                str(audio_path),
                "-filter_complex",
                (
                    f"[1:a]adelay={delay_ms},apad,"
                    f"atrim=duration={duration_seconds:.3f}[a]"
                ),
            ]
        )
    command.extend(
        [
            "-map",
            "0:v:0",
            "-map",
            "[a]",
            "-t",
            f"{duration_seconds:.3f}",
            "-r",
            str(profile.fps),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "16",
            "-pix_fmt",
            profile.pixel_format,
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(profile.audio_sample_rate),
            "-ac",
            "1",
            str(output_path),
        ]
    )
    return command


def build_final_encode_command(
    *,
    staged_path: Path,
    output_path: Path,
    profile: VideoProfile,
    preview: bool,
    expected_duration_seconds: float,
) -> list[str]:
    return [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(staged_path),
        "-filter:a",
        f"loudnorm=I={profile.loudness_lufs}:TP={profile.true_peak_dbtp}:LRA=11",
        "-r",
        str(profile.fps),
        "-c:v",
        profile.video_codec,
        "-preset",
        "veryfast" if preview else "medium",
        "-crf",
        "28" if preview else "18",
        "-pix_fmt",
        profile.pixel_format,
        "-c:a",
        profile.audio_codec,
        "-b:a",
        "128k" if preview else "192k",
        "-ar",
        str(profile.audio_sample_rate),
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-t",
        f"{expected_duration_seconds:.3f}",
        str(output_path),
    ]


def render_book_video(
    timeline: Timeline,
    *,
    frame_paths: Mapping[str, Path],
    audio_paths: Mapping[str, Path],
    output_path: Path,
    build_dir: Path,
    profile: VideoProfile,
    preview: bool,
) -> VideoBuild:
    build_dir.mkdir(parents=True, exist_ok=True)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    segment_paths: list[Path] = []
    previous_end = 0
    for index, cue in enumerate(timeline.cues):
        if cue.start_ms != previous_end or cue.end_ms <= cue.start_ms:
            raise ValueError(f"Non-contiguous video cue at index {index}: {cue.kind}")
        key = cue_key(cue)
        frame_path = frame_paths.get(key)
        if frame_path is None or not frame_path.is_file():
            raise ValueError(f"Missing frame for cue: {key}")
        audio_path = audio_paths.get(key) if cue.kind == "line" else None
        if cue.kind == "line" and (audio_path is None or not audio_path.is_file()):
            raise ValueError(f"Missing audio for cue: {key}")
        segment_path = build_dir / f"{index:03}-{key.replace(':', '-')}.mkv"
        _run(
            build_segment_command(
                cue,
                frame_path=frame_path,
                audio_path=audio_path,
                output_path=segment_path,
                profile=profile,
            )
        )
        segment_paths.append(segment_path)
        previous_end = cue.end_ms
    if previous_end != timeline.duration_ms:
        raise ValueError("Timeline duration does not equal its final cue")

    concat_path = build_dir / "segments.ffconcat"
    concat_path.write_text(
        "ffconcat version 1.0\n"
        + "".join(f"file '{_ffconcat_quote(path)}'\n" for path in segment_paths),
        encoding="utf-8",
    )
    staged_path = build_dir / "staged.mkv"
    _run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(concat_path),
            "-c",
            "copy",
            str(staged_path),
        ]
    )
    _run(
        build_final_encode_command(
            staged_path=staged_path,
            output_path=output_path,
            profile=profile,
            preview=preview,
            expected_duration_seconds=timeline.duration_ms / 1000,
        )
    )
    return VideoBuild(
        book_id=timeline.book_id,
        output_path=output_path,
        staged_path=staged_path,
        segment_paths=tuple(segment_paths),
        expected_duration_seconds=timeline.duration_ms / 1000,
        preview=preview,
    )
