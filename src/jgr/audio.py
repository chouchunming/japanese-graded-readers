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
from dataclasses import dataclass, replace
from datetime import date
from pathlib import Path
from typing import Any, Literal, Protocol, Self

import yaml
from pydantic import BaseModel, ConfigDict, field_validator, model_validator

from jgr.manifest import sha256_file
from jgr.media_config import VideoProfile, VoiceAssignment, VoiceCast, VoicePassParameters
from jgr.models import BookSpec

StoryPassName = Literal["guided_story", "listening_story"]
MediaArtifactVersion = Literal["v4", "v5", "v6", "v7", "v8", "v9"]


def required_book_schema(artifact_version: MediaArtifactVersion) -> Literal[2, 3]:
    return 3 if artifact_version in {"v6", "v7", "v8", "v9"} else 2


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
    source_path: Path | None = None
    source_query_path: Path | None = None
    source_sha256: str | None = None


@dataclass(frozen=True)
class AudioBuild:
    book_id: str
    pass_name: str
    lines: tuple[AudioLineArtifact, ...]
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class VocabularyAudioArtifact:
    item_id: str
    source_text: str
    spoken_text: str
    style_id: int
    cache_key: str
    path: Path
    query_path: Path
    sha256: str
    duration_seconds: float
    reused: bool
    source_path: Path | None = None
    source_query_path: Path | None = None
    source_sha256: str | None = None


@dataclass(frozen=True)
class VocabularyAudioBuild:
    book_id: str
    intro: VocabularyAudioArtifact
    items: tuple[VocabularyAudioArtifact, ...]
    warnings: tuple[str, ...] = ()


@dataclass(frozen=True)
class _ClipArtifact:
    source_text: str
    spoken_text: str
    style_id: int
    cache_key: str
    path: Path
    query_path: Path
    sha256: str
    duration_seconds: float
    reused: bool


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
        try:
            os.link(temporary, output_path)
        except FileExistsError:
            try:
                existing = inspect_wav(output_path)
            except (OSError, ValueError) as error:
                raise ValueError(
                    f"Invalid normalized audio destination: {output_path}"
                ) from error
            if existing.sha256 != normalized.sha256:
                raise ValueError(
                    "Normalized audio destination has a different SHA-256: "
                    f"{output_path}"
                )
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


def _stable_json_sha256(value: object) -> str:
    serialized = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def _query_bound_cache_key(*, request_cache_key: str, query_sha256: str) -> str:
    binding = _stable_json_sha256(
        {
            "request_cache_key": request_cache_key,
            "query_sha256": query_sha256,
        }
    )
    return request_cache_key[:12] + binding[:52]


def _atomic_write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as output:
            output.write(payload)
            output.flush()
            os.fsync(output.fileno())
        try:
            os.link(temporary, path)
        except FileExistsError as error:
            raise ValueError(f"Cached audio path already exists: {path}") from error
    finally:
        temporary.unlink(missing_ok=True)


def _cached_clip_paths(
    *,
    output_dir: Path,
    clip_id: str,
    request_cache_key: str,
) -> tuple[Path, Path] | None:
    if not output_dir.is_dir():
        return None
    prefix = f"{clip_id}-{request_cache_key[:12]}"
    wav_paths = sorted(
        path
        for path in output_dir.iterdir()
        if path.is_file() and path.name.startswith(prefix) and path.name.endswith(".wav")
    )
    query_paths = sorted(
        path
        for path in output_dir.iterdir()
        if path.is_file() and path.name.startswith(prefix) and path.name.endswith(".query.json")
    )
    if not wav_paths and not query_paths:
        return None
    if len(wav_paths) != 1 or len(query_paths) != 1:
        raise ValueError(f"Incomplete or ambiguous cached audio artifact pair for {clip_id}")
    wav_path = wav_paths[0]
    query_path = query_paths[0]
    if query_path.name != f"{wav_path.stem}.query.json":
        raise ValueError(f"Incomplete or ambiguous cached audio artifact pair for {clip_id}")
    return wav_path, query_path


def _safe_synthesis_path(output_dir: Path, filename: str) -> Path:
    output_root = output_dir.resolve(strict=False)
    candidate = output_dir / filename
    resolved = candidate.resolve(strict=False)
    if not resolved.is_relative_to(output_root):
        raise ValueError(f"Audio path escapes synthesis output directory: {candidate}")
    return candidate


def _synthesize_clip(
    *,
    clip_id: str,
    source_text: str,
    spoken_text: str,
    applied_pronunciation_rules: tuple[str, ...],
    assignment: VoiceAssignment,
    parameters: VoicePassParameters,
    engine_digest: str,
    output_dir: Path,
    client: NemoSynthesisClient,
) -> _ClipArtifact:
    pronunciation_override = spoken_text if spoken_text != source_text else None
    overrides = parameters.query_overrides()
    request_cache_key = _cache_key(
        engine_digest=engine_digest,
        style_id=assignment.style_id,
        spoken_text=spoken_text,
        pronunciation_override=pronunciation_override,
        query_overrides=overrides,
    )
    _safe_synthesis_path(output_dir, f"{clip_id}-{request_cache_key}.wav")
    cached_paths = _cached_clip_paths(
        output_dir=output_dir,
        clip_id=clip_id,
        request_cache_key=request_cache_key,
    )
    reused = False
    query: dict[str, Any] | None = None
    if cached_paths is not None:
        wav_path, query_path = cached_paths
        try:
            audit = json.loads(query_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid cached audio audit: {query_path}") from error
        if not isinstance(audit, dict):
            raise ValueError(f"Invalid cached audio audit: {query_path}")
        actual_sha256 = sha256_file(wav_path)
        expected_audit: dict[str, object] = {
            "schema_version": 1,
            "wav_sha256": actual_sha256,
            "engine_digest": engine_digest,
            "speaker_uuid": assignment.speaker_uuid,
            "style_id": assignment.style_id,
            "source_text": source_text,
            "spoken_text": spoken_text,
            "applied_pronunciation_rules": list(applied_pronunciation_rules),
        }
        for field, expected in expected_audit.items():
            actual = audit.get(field)
            if type(actual) is not type(expected) or actual != expected:
                if field == "wav_sha256":
                    raise ValueError(
                        f"Cached audio has a different SHA-256 for {clip_id}: "
                        f"{actual} != {expected}"
                    )
                raise ValueError(f"Cached audio audit mismatch for {clip_id}: {field}")
        recorded_query = audit.get("query")
        if not isinstance(recorded_query, dict):
            raise ValueError(f"Cached audio audit mismatch for {clip_id}: query")
        if any(recorded_query.get(key) != value for key, value in overrides.items()):
            raise ValueError(f"Cached audio audit mismatch for {clip_id}: query")
        recorded_query_sha256 = audit.get("query_sha256")
        if (
            not isinstance(recorded_query_sha256, str)
            or recorded_query_sha256 != _stable_json_sha256(recorded_query)
        ):
            raise ValueError(f"Cached audio audit mismatch for {clip_id}: query")
        cache_key = _query_bound_cache_key(
            request_cache_key=request_cache_key,
            query_sha256=recorded_query_sha256,
        )
        recorded_cache_key = audit.get("cache_key")
        if not isinstance(recorded_cache_key, str) or recorded_cache_key != cache_key:
            raise ValueError(f"Cache key collision for {clip_id}: {recorded_cache_key}")
        expected_stem = f"{clip_id}-{cache_key}"
        if wav_path.stem != expected_stem or query_path.name != f"{expected_stem}.query.json":
            raise ValueError(f"Cached audio path identity mismatch for {clip_id}")
        reused = True
    if not reused:
        query = client.audio_query(spoken_text, assignment.style_id)
        query.update(overrides)
        query_sha256 = _stable_json_sha256(query)
        cache_key = _query_bound_cache_key(
            request_cache_key=request_cache_key,
            query_sha256=query_sha256,
        )
        stem = f"{clip_id}-{cache_key}"
        wav_path = _safe_synthesis_path(output_dir, f"{stem}.wav")
        query_path = _safe_synthesis_path(output_dir, f"{stem}.query.json")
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
            "engine_digest": engine_digest,
            "speaker_uuid": assignment.speaker_uuid,
            "style_id": assignment.style_id,
            "source_text": source_text,
            "spoken_text": spoken_text,
            "applied_pronunciation_rules": list(applied_pronunciation_rules),
            "query": query,
            "query_sha256": query_sha256,
        }
        _atomic_write(
            query_path,
            (json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode(
                "utf-8"
            ),
        )
    return _ClipArtifact(
        source_text=source_text,
        spoken_text=spoken_text,
        style_id=assignment.style_id,
        cache_key=cache_key,
        path=wav_path,
        query_path=query_path,
        sha256=report.sha256,
        duration_seconds=report.duration_seconds,
        reused=reused,
    )


def _pronunciation_for_clip(
    *,
    clip_id: str,
    source_text: str,
    pronunciation_dictionary: PronunciationDictionary | None,
) -> tuple[PronunciationResult, tuple[str, ...]]:
    result = (
        pronunciation_dictionary.apply(source_text)
        if pronunciation_dictionary is not None
        else PronunciationResult(spoken_text=source_text, applied_sources=())
    )
    warnings = tuple(
        f"{clip_id}: pronunciation override applied: {source}"
        for source in result.applied_sources
    ) + tuple(
        f"{clip_id}: pronunciation review required: {warning}"
        for warning in pronunciation_review_warnings(result.spoken_text)
    )
    return result, warnings


def _parameters_for_story_pass(
    cast: VoiceCast,
    pass_name: StoryPassName,
) -> VoicePassParameters:
    if pass_name == "guided_story":
        return cast.passes.guided_story
    if pass_name == "listening_story":
        return cast.passes.listening_story
    raise ValueError(
        f"Unknown story pass {pass_name!r}; expected guided_story or listening_story"
    )


def synthesize_story(
    book: BookSpec,
    *,
    pass_name: StoryPassName,
    cast: VoiceCast,
    artifact_root: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
    artifact_version: MediaArtifactVersion = "v4",
    durable_source_cache: bool = False,
) -> AudioBuild:
    parameters = _parameters_for_story_pass(cast, pass_name)
    output_dir = artifact_root / "audio" / book.id / artifact_version
    if durable_source_cache:
        output_dir /= "source"
    output_dir /= pass_name
    artifacts: list[AudioLineArtifact] = []
    warnings: list[str] = []

    for scene in book.scenes:
        for line in scene.lines:
            assignment = cast.roles.get(line.speaker)
            if assignment is None:
                raise ValueError(f"No locked voice assignment for speaker: {line.speaker}")
            result, clip_warnings = _pronunciation_for_clip(
                clip_id=line.id,
                source_text=line.spoken,
                pronunciation_dictionary=pronunciation_dictionary,
            )
            warnings.extend(clip_warnings)
            clip = _synthesize_clip(
                clip_id=line.id,
                source_text=line.spoken,
                spoken_text=result.spoken_text,
                applied_pronunciation_rules=result.applied_sources,
                assignment=assignment,
                parameters=parameters,
                engine_digest=cast.engine.image_digest,
                output_dir=output_dir,
                client=client,
            )
            artifacts.append(
                AudioLineArtifact(
                    scene_id=scene.id,
                    line_id=line.id,
                    speaker=line.speaker,
                    style_id=clip.style_id,
                    source_text=clip.source_text,
                    spoken_text=clip.spoken_text,
                    cache_key=clip.cache_key,
                    path=clip.path,
                    query_path=clip.query_path,
                    sha256=clip.sha256,
                    duration_seconds=clip.duration_seconds,
                    reused=clip.reused,
                )
            )

    return AudioBuild(
        book_id=book.id,
        pass_name=pass_name,
        lines=tuple(artifacts),
        warnings=tuple(warnings),
    )


def _vocabulary_artifact(
    *,
    item_id: str,
    source_text: str,
    cast: VoiceCast,
    output_dir: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
) -> tuple[VocabularyAudioArtifact, tuple[str, ...]]:
    assignment = cast.roles["narrator"]
    result, warnings = _pronunciation_for_clip(
        clip_id=item_id,
        source_text=source_text,
        pronunciation_dictionary=pronunciation_dictionary,
    )
    clip = _synthesize_clip(
        clip_id=item_id,
        source_text=source_text,
        spoken_text=result.spoken_text,
        applied_pronunciation_rules=result.applied_sources,
        assignment=assignment,
        parameters=cast.passes.vocabulary,
        engine_digest=cast.engine.image_digest,
        output_dir=output_dir,
        client=client,
    )
    return (
        VocabularyAudioArtifact(
            item_id=item_id,
            source_text=clip.source_text,
            spoken_text=clip.spoken_text,
            style_id=clip.style_id,
            cache_key=clip.cache_key,
            path=clip.path,
            query_path=clip.query_path,
            sha256=clip.sha256,
            duration_seconds=clip.duration_seconds,
            reused=clip.reused,
        ),
        warnings,
    )


def synthesize_vocabulary(
    book: BookSpec,
    *,
    cast: VoiceCast,
    artifact_root: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
    artifact_version: MediaArtifactVersion = "v4",
    durable_source_cache: bool = False,
) -> VocabularyAudioBuild:
    output_dir = artifact_root / "audio" / book.id / artifact_version
    if durable_source_cache:
        output_dir /= "source"
    output_dir /= "vocabulary"
    intro, intro_warnings = _vocabulary_artifact(
        item_id="intro",
        source_text="ことば",
        cast=cast,
        output_dir=output_dir,
        client=client,
        pronunciation_dictionary=pronunciation_dictionary,
    )
    artifacts: list[VocabularyAudioArtifact] = []
    warnings = list(intro_warnings)
    for sequence, vocabulary in enumerate(book.vocabulary, start=1):
        artifact, artifact_warnings = _vocabulary_artifact(
            item_id=f"v{sequence:02}",
            source_text=vocabulary.reading,
            cast=cast,
            output_dir=output_dir,
            client=client,
            pronunciation_dictionary=pronunciation_dictionary,
        )
        artifacts.append(artifact)
        warnings.extend(artifact_warnings)
    return VocabularyAudioBuild(
        book_id=book.id,
        intro=intro,
        items=tuple(artifacts),
        warnings=tuple(warnings),
    )


def normalize_story_build(
    build: AudioBuild,
    artifact_root: Path,
    profile: VideoProfile,
) -> AudioBuild:
    output_dir = (
        artifact_root / "audio" / build.book_id / "v4" / f"{build.pass_name}-normalized"
    )
    return replace(
        build,
        lines=tuple(
            _normalize_artifact(line, output_dir=output_dir, profile=profile)
            for line in build.lines
        ),
    )


def normalize_vocabulary_build(
    build: VocabularyAudioBuild,
    artifact_root: Path,
    profile: VideoProfile,
) -> VocabularyAudioBuild:
    output_dir = artifact_root / "audio" / build.book_id / "v4" / "vocabulary-normalized"

    return replace(
        build,
        intro=_normalize_artifact(build.intro, output_dir=output_dir, profile=profile),
        items=tuple(
            _normalize_artifact(item, output_dir=output_dir, profile=profile)
            for item in build.items
        ),
    )


def _normalize_artifact[ArtifactT: (AudioLineArtifact, VocabularyAudioArtifact)](
    artifact: ArtifactT,
    *,
    output_dir: Path,
    profile: VideoProfile,
) -> ArtifactT:
    actual_sha256 = sha256_file(artifact.path)
    if actual_sha256 != artifact.sha256:
        raise ValueError(
            f"Source audio has a different SHA-256: {artifact.path}: "
            f"{actual_sha256} != {artifact.sha256}"
        )
    report = normalize_audio(artifact.path, output_dir / artifact.path.name, profile)
    return replace(
        artifact,
        path=report.path,
        sha256=report.sha256,
        duration_seconds=report.duration_seconds,
    )
