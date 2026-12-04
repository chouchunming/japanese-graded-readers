from __future__ import annotations

import hashlib
import io
import math
import os
import subprocess
import sys
import tempfile
import wave
from array import array
from copy import deepcopy
from pathlib import Path
from typing import Any, Protocol

from PIL import Image, ImageDraw, ImageFont
from pydantic import BaseModel, ConfigDict, Field

from jgr.media_config import FontBundle
from jgr.nemo import NemoSpeaker

AUDITION_TEXT = """朝です。今日は、いい天気です。
青いかさは、どこですか。
コーヒーを一つ、ください。
三時に、駅で会いましょう。
ありがとうございます。"""

AUDITION_SPEEDS: tuple[tuple[str, float], ...] = (
    ("default", 1.0),
    ("guided-story", 0.88),
    ("listening-story", 0.96),
)


class AuditionVariant(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    sequence: int = Field(ge=1)
    speaker_name: str
    speaker_uuid: str
    style_name: str
    style_id: int
    speed_name: str
    speed_scale: float
    filename: str


class WavReport(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    channels: int
    sample_width_bytes: int
    sample_rate: int
    frame_count: int
    duration_seconds: float
    peak_ratio: float
    rms_ratio: float
    silent: bool
    clipped: bool


class AuditionArtifact(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    variant: AuditionVariant
    wav_sha256: str
    wav_report: WavReport
    query_kana: str | None = None


class NemoSynthesizer(Protocol):
    def audio_query(self, text: str, style_id: int) -> dict[str, Any]: ...

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes: ...


def build_audition_plan(speakers: tuple[NemoSpeaker, ...]) -> tuple[AuditionVariant, ...]:
    variants: list[AuditionVariant] = []
    for speaker in speakers:
        for style in speaker.styles:
            for speed_name, speed_scale in AUDITION_SPEEDS:
                sequence = len(variants) + 1
                variants.append(
                    AuditionVariant(
                        sequence=sequence,
                        speaker_name=speaker.name,
                        speaker_uuid=speaker.speaker_uuid,
                        style_name=style.name,
                        style_id=style.id,
                        speed_name=speed_name,
                        speed_scale=speed_scale,
                        filename=(
                            f"{sequence:02}-style-{style.id}-{speed_name}-{speed_scale:.2f}.wav"
                        ),
                    )
                )
    return tuple(variants)


def apply_audition_speed(query: dict[str, Any], speed_scale: float) -> dict[str, Any]:
    changed = deepcopy(query)
    changed["speedScale"] = speed_scale
    return changed


def inspect_wav_bytes(payload: bytes) -> WavReport:
    try:
        with wave.open(io.BytesIO(payload), "rb") as handle:
            if handle.getcomptype() != "NONE":
                raise ValueError("Audition WAV must use uncompressed PCM")
            channels = handle.getnchannels()
            sample_width = handle.getsampwidth()
            sample_rate = handle.getframerate()
            frame_count = handle.getnframes()
            frames = handle.readframes(frame_count)
    except wave.Error as error:
        raise ValueError(f"Invalid RIFF/WAVE audio: {error}") from error

    if sample_width != 2:
        raise ValueError(f"Audition WAV must use 16-bit PCM, received {sample_width * 8}-bit")
    samples = array("h")
    samples.frombytes(frames)
    if sys.byteorder != "little":
        samples.byteswap()
    if not samples or sample_rate <= 0:
        raise ValueError("Audition WAV contains no PCM frames")

    peak = max(abs(sample) for sample in samples)
    mean_square = sum(sample * sample for sample in samples) / len(samples)
    peak_ratio = peak / 32768.0
    rms_ratio = math.sqrt(mean_square) / 32768.0
    return WavReport(
        channels=channels,
        sample_width_bytes=sample_width,
        sample_rate=sample_rate,
        frame_count=frame_count,
        duration_seconds=frame_count / sample_rate,
        peak_ratio=peak_ratio,
        rms_ratio=rms_ratio,
        silent=rms_ratio < 0.001,
        clipped=peak >= 32767,
    )


def _audition_wav_errors(report: WavReport) -> tuple[str, ...]:
    errors: list[str] = []
    if report.channels != 1:
        errors.append(f"expected mono audio, received {report.channels} channels")
    if report.sample_width_bytes != 2:
        errors.append(f"expected 16-bit PCM, received {report.sample_width_bytes * 8}-bit")
    if report.sample_rate != 24000:
        errors.append(f"expected 24000 Hz, received {report.sample_rate} Hz")
    if report.duration_seconds < 5.0:
        errors.append(f"audio is too short for the full script: {report.duration_seconds:.3f}s")
    if report.silent:
        errors.append("audio is silent")
    if report.clipped:
        errors.append("audio reaches full-scale clipping")
    return tuple(errors)


def _write_bytes_atomically(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def generate_audition_audio(
    client: NemoSynthesizer,
    speakers: tuple[NemoSpeaker, ...],
    output_dir: Path,
) -> tuple[AuditionArtifact, ...]:
    output_dir.mkdir(parents=True, exist_ok=True)
    queries: dict[int, dict[str, Any]] = {}
    artifacts: list[AuditionArtifact] = []
    for variant in build_audition_plan(speakers):
        query = queries.get(variant.style_id)
        if query is None:
            query = client.audio_query(AUDITION_TEXT, variant.style_id)
            queries[variant.style_id] = query
        changed_query = apply_audition_speed(query, variant.speed_scale)
        payload = client.synthesize(changed_query, variant.style_id)
        report = inspect_wav_bytes(payload)
        errors = _audition_wav_errors(report)
        if errors:
            raise ValueError(f"{variant.filename}: {'; '.join(errors)}")
        _write_bytes_atomically(output_dir / variant.filename, payload)
        kana = changed_query.get("kana")
        artifacts.append(
            AuditionArtifact(
                variant=variant,
                wav_sha256=hashlib.sha256(payload).hexdigest(),
                wav_report=report,
                query_kana=kana if isinstance(kana, str) else None,
            )
        )
    return tuple(artifacts)


def render_audition_card(
    variant: AuditionVariant,
    output_path: Path,
    font_bundle: FontBundle,
    *,
    total_variants: int,
) -> Path:
    image = Image.new("RGB", (1920, 1080), "#f5f0e6")
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=96)
    detail_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=42)
    script_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=50)
    small_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=30)

    draw.rounded_rectangle((100, 80, 1820, 1000), radius=36, fill="#fffaf0", outline="#b78b5b", width=4)
    draw.text((150, 125), f"{variant.sequence:02} / {total_variants:02}", font=detail_font, fill="#8b5e34")
    draw.text((150, 210), variant.speaker_name, font=title_font, fill="#2d2926")
    draw.text(
        (150, 345),
        f"{variant.style_name}  |  Style ID {variant.style_id}  |  speedScale {variant.speed_scale:.2f} ({variant.speed_name})",
        font=detail_font,
        fill="#544b44",
    )
    draw.line((150, 425, 1770, 425), fill="#d8c1a5", width=3)
    draw.multiline_text((150, 480), AUDITION_TEXT, font=script_font, fill="#262321", spacing=24)
    draw.text(
        (150, 930),
        f"UUID {variant.speaker_uuid}  ·  VOICEVOX Nemo 0.26.0",
        font=small_font,
        fill="#756b63",
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=output_path.parent,
            prefix=f".{output_path.stem}.",
            suffix=".png",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
        image.save(temporary_path, format="PNG", optimize=True)
        temporary_path.replace(output_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return output_path


def combine_audition_wavs(
    artifacts: tuple[AuditionArtifact, ...],
    audio_dir: Path,
    output_path: Path,
    *,
    gap_seconds: float = 0.75,
) -> tuple[float, ...]:
    if not artifacts:
        raise ValueError("At least one audition artifact is required")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    first = artifacts[0].wav_report
    bytes_per_frame = first.channels * first.sample_width_bytes
    gap_frames = round(first.sample_rate * gap_seconds)
    silence = b"\x00" * gap_frames * bytes_per_frame
    durations: list[float] = []
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            dir=output_path.parent,
            prefix=f".{output_path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
        with wave.open(str(temporary_path), "wb") as destination:
            destination.setnchannels(first.channels)
            destination.setsampwidth(first.sample_width_bytes)
            destination.setframerate(first.sample_rate)
            for artifact in artifacts:
                report = artifact.wav_report
                comparable = (report.channels, report.sample_width_bytes, report.sample_rate)
                expected = (first.channels, first.sample_width_bytes, first.sample_rate)
                if comparable != expected:
                    raise ValueError(f"Inconsistent audition WAV format: {artifact.variant.filename}")
                with wave.open(str(audio_dir / artifact.variant.filename), "rb") as source:
                    destination.writeframes(source.readframes(source.getnframes()))
                destination.writeframes(silence)
                durations.append(report.duration_seconds + gap_seconds)
        temporary_path.replace(output_path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return tuple(durations)


def write_card_sequence(
    cards: tuple[Path, ...],
    durations: tuple[float, ...],
    output_path: Path,
) -> Path:
    if not cards or len(cards) != len(durations):
        raise ValueError("Card and duration counts must match and be non-empty")

    def escaped(path: Path) -> str:
        return str(path.resolve()).replace("'", "'\\''")

    lines = ["ffconcat version 1.0"]
    for card, duration in zip(cards, durations, strict=True):
        lines.extend((f"file '{escaped(card)}'", f"duration {duration:.6f}"))
    lines.append(f"file '{escaped(cards[-1])}'")
    _write_bytes_atomically(output_path, ("\n".join(lines) + "\n").encode())
    return output_path


def audition_ffmpeg_command(
    card_sequence: Path,
    combined_wav: Path,
    output_path: Path,
    *,
    duration_seconds: float,
) -> list[str]:
    return [
        "ffmpeg",
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(card_sequence),
        "-i",
        str(combined_wav),
        "-vf",
        "fps=30,format=yuv420p",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "24",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-t",
        f"{duration_seconds:.6f}",
        "-movflags",
        "+faststart",
        str(output_path),
    ]


def render_audition_video(
    card_sequence: Path,
    combined_wav: Path,
    output_path: Path,
    *,
    duration_seconds: float,
) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    command = audition_ffmpeg_command(
        card_sequence,
        combined_wav,
        output_path,
        duration_seconds=duration_seconds,
    )
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
    except subprocess.CalledProcessError as error:
        detail = error.stderr[-2000:].strip() if error.stderr else str(error)
        raise RuntimeError(f"ffmpeg could not render the audition video: {detail}") from error
    return output_path
