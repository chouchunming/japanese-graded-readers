from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from dataclasses import asdict, dataclass
from pathlib import Path

from jgr.manifest import ArtifactCollisionError, sha256_file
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
    timeline_sha256: str = ""
    frame_sha256: tuple[tuple[str, str], ...] = ()
    audio_sha256: tuple[tuple[str, str], ...] = ()
    segment_sha256: tuple[tuple[str, str], ...] = ()
    staged_sha256: str = ""
    output_sha256: str = ""


@dataclass(frozen=True)
class FrameSpan:
    start_frame: int
    end_frame: int

    @property
    def frame_count(self) -> int:
        return self.end_frame - self.start_frame


def cue_key(cue: TimelineCue) -> str:
    if cue.kind == "line":
        if cue.pass_name is None or cue.line_id is None:
            raise ValueError("Line cue is missing pass or line ID")
        return f"{cue.pass_name}:{cue.line_id}"
    if cue.kind in {"guided_story_line", "listening_story_line"}:
        if cue.line_id is None:
            raise ValueError(f"Story cue is missing line ID: {cue.kind}")
        pass_name = {
            "guided_story_line": "guided-story",
            "listening_story_line": "listening-story",
        }[cue.kind]
        return f"{pass_name}:{cue.line_id}"
    if cue.kind == "vocabulary_intro":
        return "vocabulary:intro"
    if cue.kind in {"vocabulary_prompt", "vocabulary_reveal"}:
        if cue.vocabulary_index is None:
            raise ValueError(f"Vocabulary cue is missing an index: {cue.kind}")
        state = "prompt" if cue.kind == "vocabulary_prompt" else "reveal"
        return f"vocabulary:{cue.vocabulary_index:02}:{state}"
    if cue.kind == "listening_transition":
        return "listening-transition"
    return cue.kind


def timeline_sha256(timeline: Timeline) -> str:
    payload = json.dumps(
        asdict(timeline),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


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


def plan_frame_spans(timeline: Timeline, *, fps: int) -> tuple[FrameSpan, ...]:
    if fps <= 0:
        raise ValueError("Frame rate must be positive")
    spans: list[FrameSpan] = []
    previous_end = 0
    for index, cue in enumerate(timeline.cues):
        if cue.start_ms != previous_end or cue.end_ms <= cue.start_ms:
            raise ValueError(f"Non-contiguous video cue at index {index}: {cue.kind}")
        start_frame = round(cue.start_ms * fps / 1000)
        end_frame = round(cue.end_ms * fps / 1000)
        if spans and start_frame != spans[-1].end_frame:
            raise ValueError(f"Non-contiguous frame plan at index {index}: {cue.kind}")
        if end_frame <= start_frame:
            raise ValueError(f"Video cue is shorter than one frame at index {index}: {cue.kind}")
        spans.append(FrameSpan(start_frame=start_frame, end_frame=end_frame))
        previous_end = cue.end_ms
    if previous_end != timeline.duration_ms:
        raise ValueError("Timeline duration does not equal its final cue")
    return tuple(spans)


def install_rendered_artifact(candidate: Path, destination: Path) -> None:
    try:
        os.link(candidate, destination)
    except FileExistsError:
        if sha256_file(candidate) != sha256_file(destination):
            raise ArtifactCollisionError(
                f"Artifact at {destination} has a different SHA-256; candidate retained at {candidate}"
            )
        candidate.unlink()
        return
    candidate.unlink()


def _temporary_output(destination: Path) -> Path:
    descriptor, name = tempfile.mkstemp(
        dir=destination.parent,
        prefix=f".{destination.stem}.rendering-",
        suffix=destination.suffix,
    )
    os.close(descriptor)
    candidate = Path(name)
    candidate.unlink()
    return candidate


def build_segment_command(
    cue: TimelineCue,
    *,
    frame_count: int,
    frame_path: Path,
    audio_path: Path | None,
    output_path: Path,
    profile: VideoProfile,
) -> list[str]:
    if frame_count <= 0:
        raise ValueError("Segment frame count must be positive")
    duration_seconds = frame_count / profile.fps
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
                f"[1:a]atrim=duration={duration_seconds:.9f}[a]",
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
                    f"atrim=duration={duration_seconds:.9f}[a]"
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
            f"{duration_seconds:.9f}",
            "-frames:v",
            str(frame_count),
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
            "-fflags",
            "+bitexact",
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


def encode_staged_video(
    *,
    staged_path: Path,
    output_path: Path,
    profile: VideoProfile,
    preview: bool,
    expected_duration_seconds: float,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_candidate = _temporary_output(output_path)
    _run(
        build_final_encode_command(
            staged_path=staged_path,
            output_path=output_candidate,
            profile=profile,
            preview=preview,
            expected_duration_seconds=expected_duration_seconds,
        )
    )
    install_rendered_artifact(output_candidate, output_path)
    return output_path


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
    frame_hashes: dict[str, str] = {}
    audio_hashes: dict[str, str] = {}
    frame_spans = plan_frame_spans(timeline, fps=profile.fps)
    cue_keys = tuple(cue_key(cue) for cue in timeline.cues)
    seen_keys: set[str] = set()
    for key in cue_keys:
        if key in seen_keys:
            raise ValueError(f"Duplicate cue frame key: {key}")
        seen_keys.add(key)
    for index, (cue, key, frame_span) in enumerate(
        zip(timeline.cues, cue_keys, frame_spans)
    ):
        frame_path = frame_paths.get(key)
        if frame_path is None or not frame_path.is_file():
            raise ValueError(f"Missing frame for cue: {key}")
        frame_hashes.setdefault(key, sha256_file(frame_path))
        audio_path = audio_paths.get(key) if cue.audio_path is not None else None
        if cue.audio_path is not None and (audio_path is None or not audio_path.is_file()):
            raise ValueError(f"Missing audio for cue: {key}")
        if audio_path is not None:
            audio_hashes.setdefault(key, sha256_file(audio_path))
        segment_path = build_dir / f"{index:03}-{key.replace(':', '-')}.mkv"
        segment_candidate = _temporary_output(segment_path)
        _run(
            build_segment_command(
                cue,
                frame_count=frame_span.frame_count,
                frame_path=frame_path,
                audio_path=audio_path,
                output_path=segment_candidate,
                profile=profile,
            )
        )
        install_rendered_artifact(segment_candidate, segment_path)
        segment_paths.append(segment_path)

    concat_path = build_dir / "segments.ffconcat"
    concat_path.write_text(
        "ffconcat version 1.0\n"
        + "".join(
            f"file '{_ffconcat_quote(path)}'\n"
            f"duration {span.frame_count / profile.fps:.9f}\n"
            for path, span in zip(segment_paths, frame_spans)
        ),
        encoding="utf-8",
    )
    staged_path = build_dir / "staged.mkv"
    staged_candidate = _temporary_output(staged_path)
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
            "-fflags",
            "+bitexact",
            str(staged_candidate),
        ]
    )
    install_rendered_artifact(staged_candidate, staged_path)
    expected_duration_seconds = frame_spans[-1].end_frame / profile.fps
    encode_staged_video(
        staged_path=staged_path,
        output_path=output_path,
        profile=profile,
        preview=preview,
        expected_duration_seconds=expected_duration_seconds,
    )
    return VideoBuild(
        book_id=timeline.book_id,
        output_path=output_path,
        staged_path=staged_path,
        segment_paths=tuple(segment_paths),
        expected_duration_seconds=expected_duration_seconds,
        preview=preview,
        timeline_sha256=timeline_sha256(timeline),
        frame_sha256=tuple(sorted(frame_hashes.items())),
        audio_sha256=tuple(sorted(audio_hashes.items())),
        segment_sha256=tuple((path.name, sha256_file(path)) for path in segment_paths),
        staged_sha256=sha256_file(staged_path),
        output_sha256=sha256_file(output_path),
    )
