from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import wave
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any, Literal, Protocol, Self

import yaml
from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from jgr.manifest import sha256_file
from jgr.media_config import VideoProfile, VoiceCast, VoicePassParameters
from jgr.models import BookSpec


@dataclass(frozen=True)
class WavReport:
    path: Path
    sha256: str
    channels: int
    sample_width_bytes: int
    sample_rate: int
    frame_count: int
    duration_seconds: float
    silence_ratio: float
    peak_ratio: float
    clipped: bool


class NemoSynthesisClient(Protocol):
    def audio_query(self, text: str, style_id: int) -> dict[str, Any]: ...

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes: ...


@dataclass(frozen=True)
class AudioLineArtifact:
    scene_id: str
    line_id: str
    speaker: str
    style_id: int
    source_text: str
    spoken_text: str
    cache_key: str
    path: Path
    query_path: Path
    sha256: str
    duration_seconds: float
    reused: bool


@dataclass(frozen=True)
class AudioBuild:
    book_id: str
    pass_name: str
    lines: tuple[AudioLineArtifact, ...]
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class PronunciationResult:
    spoken_text: str
    applied_sources: tuple[str, ...]


class PronunciationRule(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    source: str
    replacement_spoken: str
    reason: str
    reviewer: str
    checked_on: date

    @field_validator("source", "replacement_spoken", "reason", "reviewer")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("pronunciation rule fields must not be blank")
        return value


class PronunciationDictionary(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[1]
    entries: tuple[PronunciationRule, ...] = ()

    @model_validator(mode="after")
    def sources_must_be_unique(self) -> Self:
        sources = [entry.source for entry in self.entries]
        if len(sources) != len(set(sources)):
            raise ValueError("pronunciation dictionary sources must be unique")
        return self

    def apply(self, text: str) -> PronunciationResult:
        ordered = sorted(self.entries, key=lambda entry: len(entry.source), reverse=True)
        output: list[str] = []
        applied: list[str] = []
        offset = 0
        while offset < len(text):
            match = next((entry for entry in ordered if text.startswith(entry.source, offset)), None)
            if match is None:
                output.append(text[offset])
                offset += 1
                continue
            output.append(match.replacement_spoken)
            applied.append(match.source)
            offset += len(match.source)
        return PronunciationResult(spoken_text="".join(output), applied_sources=tuple(applied))


def load_pronunciation_dictionary(path: Path) -> PronunciationDictionary:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return PronunciationDictionary.model_validate(value)


def pronunciation_review_warnings(text: str) -> tuple[str, ...]:
    categories = (
        (
            "numeric or counter token",
            re.compile(r"(?:[0-9０-９]+|[一二三四五六七八九十百千万]+)(?:時|分|人|本|枚|個|つ|歳|円|階|冊)?"),
        ),
        (
            "mixed-script token",
            re.compile(r"[A-Za-z]+(?:[ァ-ヶー]+|[一-龠々]+)"),
        ),
        ("katakana or proper-name token", re.compile(r"[ァ-ヶー]{2,}")),
    )
    warnings: list[str] = []
    seen: set[tuple[str, str]] = set()
    for label, pattern in categories:
        for match in pattern.finditer(text):
            item = (label, match.group(0))
            if item not in seen:
                seen.add(item)
                warnings.append(f"{label}: {match.group(0)}")
    return tuple(warnings)


def inspect_wav(path: Path) -> WavReport:
    header = path.read_bytes()[:12]
    if len(header) < 12 or header[:4] != b"RIFF" or header[8:12] != b"WAVE":
        raise ValueError(f"Not a RIFF/WAVE file: {path}")

    try:
        with wave.open(str(path), "rb") as reader:
            channels = reader.getnchannels()
            sample_width = reader.getsampwidth()
            sample_rate = reader.getframerate()
            frame_count = reader.getnframes()
            compression = reader.getcomptype()
            frames = reader.readframes(frame_count)
    except (EOFError, wave.Error) as error:
        raise ValueError(f"Unreadable WAV file {path}: {error}") from error

    if compression != "NONE" or sample_width != 2:
        raise ValueError(f"Expected 16-bit PCM WAV: {path}")
    sample_count = frame_count * channels
    if sample_count == 0 or sample_rate <= 0:
        raise ValueError(f"Empty WAV file: {path}")
    expected_bytes = sample_count * sample_width
    if len(frames) != expected_bytes:
        raise ValueError(f"Truncated WAV data: {path}")

    samples = struct.unpack(f"<{sample_count}h", frames)
    peak = max(abs(sample) for sample in samples)
    silence_threshold = round(32_767 * 0.001)
    silent_samples = sum(abs(sample) <= silence_threshold for sample in samples)
    return WavReport(
        path=path,
        sha256=sha256_file(path),
        channels=channels,
        sample_width_bytes=sample_width,
        sample_rate=sample_rate,
        frame_count=frame_count,
        duration_seconds=frame_count / sample_rate,
        silence_ratio=silent_samples / sample_count,
        peak_ratio=min(peak / 32_767, 1.0),
        clipped=peak >= 32_767,
    )


def normalize_audio(input_path: Path, output_path: Path, profile: VideoProfile) -> WavReport:
    source = inspect_wav(input_path)
    if source.clipped:
        raise ValueError(f"Cannot normalize clipped source WAV: {input_path}")
    if source.silence_ratio >= 0.99:
        raise ValueError(f"Cannot normalize silent source WAV: {input_path}")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.stem}.",
        suffix=".wav",
        dir=output_path.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    temporary.unlink()
    ffmpeg_command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(input_path),
        "-filter:a",
        f"loudnorm=I={profile.loudness_lufs}:TP={profile.true_peak_dbtp}:LRA=11",
        "-ar",
        str(profile.audio_sample_rate),
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(temporary),
    ]
    command = ["caffeinate", "-i", "-m", *ffmpeg_command] if sys.platform == "darwin" else ffmpeg_command
    try:
        subprocess.run(command, check=True, capture_output=True, text=True)
        normalized = inspect_wav(temporary)
        if normalized.sample_rate != profile.audio_sample_rate or normalized.channels != 1:
            raise ValueError(f"Normalized WAV format mismatch: {temporary}")
        if normalized.clipped or normalized.silence_ratio >= 0.99:
            raise ValueError(f"Normalized WAV failed audio quality checks: {temporary}")
        os.replace(temporary, output_path)
    except subprocess.CalledProcessError as error:
        detail = error.stderr.strip()[-1000:]
        raise RuntimeError(f"ffmpeg audio normalization failed: {detail}") from error
    finally:
        temporary.unlink(missing_ok=True)
    return inspect_wav(output_path)


def _cache_key(
    *,
    engine_digest: str,
    style_id: int,
    spoken_text: str,
    pronunciation_override: str | None,
    query_overrides: Mapping[str, float],
) -> str:
    payload = {
        "engine_digest": engine_digest,
        "style_id": style_id,
        "spoken_text": spoken_text,
        "pronunciation_override": pronunciation_override,
        "query_overrides": dict(sorted(query_overrides.items())),
    }
    serialized = json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def _parameters_for_pass(
    cast: VoiceCast,
    pass_name: Literal["preview", "readalong"],
) -> VoicePassParameters:
    return cast.passes.preview if pass_name == "preview" else cast.passes.readalong


def synthesize_book(
    book: BookSpec,
    *,
    pass_name: Literal["preview", "readalong"],
    cast: VoiceCast,
    artifact_root: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
) -> AudioBuild:
    parameters = _parameters_for_pass(cast, pass_name)
    overrides = parameters.query_overrides()
    output_dir = artifact_root / "audio" / book.id / pass_name
    artifacts: list[AudioLineArtifact] = []
    warnings: list[str] = []

    for scene in book.scenes:
        for line in scene.lines:
            assignment = cast.roles.get(line.speaker)
            if assignment is None:
                raise ValueError(f"No locked voice assignment for speaker: {line.speaker}")
            result = (
                pronunciation_dictionary.apply(line.spoken)
                if pronunciation_dictionary is not None
                else PronunciationResult(spoken_text=line.spoken, applied_sources=())
            )
            spoken_text = result.spoken_text
            pronunciation_override = spoken_text if spoken_text != line.spoken else None
            for source in result.applied_sources:
                warnings.append(f"{line.id}: pronunciation override applied: {source}")
            for warning in pronunciation_review_warnings(spoken_text):
                warnings.append(f"{line.id}: pronunciation review required: {warning}")
            cache_key = _cache_key(
                engine_digest=cast.engine.image_digest,
                style_id=assignment.style_id,
                spoken_text=spoken_text,
                pronunciation_override=pronunciation_override,
                query_overrides=overrides,
            )
            stem = f"{line.id}-{cache_key[:12]}"
            wav_path = output_dir / f"{stem}.wav"
            query_path = output_dir / f"{stem}.query.json"
            wav_exists = wav_path.is_file()
            query_exists = query_path.is_file()
            if wav_exists != query_exists:
                raise ValueError(f"Incomplete cached audio artifact pair for {line.id}")
            reused = wav_exists and query_exists
            query: dict[str, Any] | None = None
            if reused:
                try:
                    audit = json.loads(query_path.read_text(encoding="utf-8"))
                    recorded_key = audit["cache_key"]
                    recorded_sha256 = audit["wav_sha256"]
                except (KeyError, TypeError, json.JSONDecodeError) as error:
                    raise ValueError(f"Invalid cached audio audit: {query_path}") from error
                if recorded_key != cache_key:
                    raise ValueError(f"Cache key collision for {line.id}: {recorded_key}")
                actual_sha256 = sha256_file(wav_path)
                if recorded_sha256 != actual_sha256:
                    raise ValueError(
                        f"Cached audio has a different SHA-256 for {line.id}: "
                        f"{recorded_sha256} != {actual_sha256}"
                    )
            if not reused:
                query = client.audio_query(spoken_text, assignment.style_id)
                query.update(overrides)
                wav = client.synthesize(query, assignment.style_id)
                _atomic_write(wav_path, wav)
            report = inspect_wav(wav_path)
            if report.clipped:
                raise ValueError(f"Cannot use clipped source WAV: {wav_path}")
            if report.silence_ratio >= 0.99:
                raise ValueError(f"Cannot use silent source WAV: {wav_path}")
            if query is not None:
                audit = {
                    "schema_version": 1,
                    "cache_key": cache_key,
                    "wav_sha256": report.sha256,
                    "engine_digest": cast.engine.image_digest,
                    "speaker_uuid": assignment.speaker_uuid,
                    "style_id": assignment.style_id,
                    "source_text": line.spoken,
                    "spoken_text": spoken_text,
                    "applied_pronunciation_rules": list(result.applied_sources),
                    "query": query,
                }
                _atomic_write(
                    query_path,
                    (json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode(
                        "utf-8"
                    ),
                )
            artifacts.append(
                AudioLineArtifact(
                    scene_id=scene.id,
                    line_id=line.id,
                    speaker=line.speaker,
                    style_id=assignment.style_id,
                    source_text=line.spoken,
                    spoken_text=spoken_text,
                    cache_key=cache_key,
                    path=wav_path,
                    query_path=query_path,
                    sha256=report.sha256,
                    duration_seconds=report.duration_seconds,
                    reused=reused,
                )
            )

    return AudioBuild(
        book_id=book.id,
        pass_name=pass_name,
        lines=tuple(artifacts),
        warnings=tuple(warnings),
    )
