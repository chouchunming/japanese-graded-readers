from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Literal, Self, cast

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from jgr.manifest import sha256_file
from jgr.nemo import PINNED_NEMO_IMAGE, PINNED_NEMO_IMAGE_DIGEST, NemoSpeaker

APPROVED_VIDEO_PROFILE: dict[str, int | float | str] = {
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "cover_seconds": 3.0,
    "intermission_seconds": 2.0,
    "credit_seconds": 5.0,
    "vocabulary_intro_seconds": 2.0,
    "vocabulary_card_seconds": 7.0,
    "vocabulary_answer_delay_seconds": 2.0,
    "vocabulary_audio_lead_seconds": 0.25,
    "line_lead_seconds": 0.35,
    "line_tail_seconds": 0.65,
    "scene_min_seconds": 3.0,
    "text_safe_margin": 120,
    "text_panel_bottom": 1010,
    "audio_sample_rate": 48000,
    "loudness_lufs": -16.0,
    "true_peak_dbtp": -1.5,
    "video_codec": "libx264",
    "pixel_format": "yuv420p",
    "audio_codec": "aac",
}

NOTO_SANS_CJK_JP_SHA256 = "ab2728702f90d2ae900309f299dc3c2b075010888a1a8a67fbd5b4c6aff713a0"
NOTO_OFL_SHA256 = "6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2"


class VideoProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    width: int
    height: int
    fps: int
    cover_seconds: float
    intermission_seconds: float
    credit_seconds: float
    vocabulary_intro_seconds: float
    vocabulary_card_seconds: float
    vocabulary_answer_delay_seconds: float
    vocabulary_audio_lead_seconds: float
    line_lead_seconds: float
    line_tail_seconds: float
    scene_min_seconds: float
    text_safe_margin: int
    text_panel_bottom: int
    audio_sample_rate: int
    loudness_lufs: float
    true_peak_dbtp: float
    video_codec: str
    pixel_format: str
    audio_codec: str

    @model_validator(mode="after")
    def must_match_approved_output_contract(self) -> Self:
        actual = self.model_dump()
        if actual != APPROVED_VIDEO_PROFILE:
            changed = sorted(
                key for key, expected in APPROVED_VIDEO_PROFILE.items() if actual.get(key) != expected
            )
            raise ValueError(f"approved output contract differs at: {', '.join(changed)}")
        return self


@dataclass(frozen=True)
class FontBundle:
    sans_jp_path: Path
    license_path: Path

    @classmethod
    def from_project_root(cls, project_root: Path) -> FontBundle:
        bundle = cls(
            sans_jp_path=project_root / "assets" / "fonts" / "NotoSansCJKjp-VF.otf",
            license_path=project_root / "assets" / "fonts" / "OFL.txt",
        )
        missing = [path for path in (bundle.sans_jp_path, bundle.license_path) if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"Missing font bundle file: {missing[0]}")
        if sha256_file(bundle.sans_jp_path) != NOTO_SANS_CJK_JP_SHA256:
            raise ValueError("Noto Sans CJK JP font SHA-256 does not match the pinned release")
        if sha256_file(bundle.license_path) != NOTO_OFL_SHA256:
            raise ValueError("Noto Sans CJK JP license SHA-256 does not match the pinned release")
        return bundle


def load_video_profile(path: Path) -> VideoProfile:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return VideoProfile.model_validate(value)


class NemoEngineLock(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    version: Literal["0.26.0"]
    image: str
    image_digest: str
    validated_on: date


class VoiceAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    audition_card: int
    display_name: str
    speaker_uuid: str
    style_id: int


class FallbackVoices(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    female: tuple[VoiceAssignment, ...]
    male: tuple[VoiceAssignment, ...]


class VoicePassParameters(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, populate_by_name=True)

    speed_scale: float = Field(alias="speedScale")
    pitch_scale: float = Field(alias="pitchScale")
    intonation_scale: float = Field(alias="intonationScale")
    volume_scale: float = Field(alias="volumeScale")
    pre_phoneme_length: float = Field(alias="prePhonemeLength")
    post_phoneme_length: float = Field(alias="postPhonemeLength")

    def query_overrides(self) -> dict[str, float]:
        return cast(dict[str, float], self.model_dump(by_alias=True))


class VoicePasses(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    guided_story: VoicePassParameters
    listening_story: VoicePassParameters
    vocabulary: VoicePassParameters


class VoiceCast(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    schema_version: Literal[2]
    selection_status: Literal["locked"]
    decision_date: date
    decision_source: str
    credit: Literal["VOICEVOX Nemo"]
    engine: NemoEngineLock
    roles: dict[str, VoiceAssignment]
    fallback_voices: FallbackVoices
    passes: VoicePasses

    @model_validator(mode="after")
    def must_match_locked_batch_contract(self) -> Self:
        if self.engine.image != PINNED_NEMO_IMAGE:
            raise ValueError("voice cast does not use the pinned Nemo image")
        if self.engine.image_digest != PINNED_NEMO_IMAGE_DIGEST:
            raise ValueError("voice cast does not use the pinned Nemo image digest")
        required_roles = {"narrator", "mina", "yuki", "ken"}
        if not required_roles.issubset(self.roles):
            raise ValueError("voice cast must define narrator, mina, yuki, and ken")
        fallback_assignments = {
            *self.fallback_voices.female,
            *self.fallback_voices.male,
        }
        for role, assignment in self.roles.items():
            if role not in required_roles and assignment not in fallback_assignments:
                raise ValueError(
                    f"additional voice role {role} must reuse an approved fallback voice"
                )
        assignments = [
            *self.roles.values(),
            *self.fallback_voices.female,
            *self.fallback_voices.male,
        ]
        assignments_by_card: dict[int, VoiceAssignment] = {}
        for assignment in assignments:
            existing = assignments_by_card.setdefault(assignment.audition_card, assignment)
            if existing != assignment:
                raise ValueError("voice cast audition cards must not conflict")
        return self

    def all_assignments(self) -> tuple[VoiceAssignment, ...]:
        assignments = (
            *self.roles.values(),
            *self.fallback_voices.female,
            *self.fallback_voices.male,
        )
        unique: dict[int, VoiceAssignment] = {}
        for assignment in assignments:
            unique.setdefault(assignment.audition_card, assignment)
        return tuple(unique.values())


def load_voice_cast(path: Path) -> VoiceCast:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return VoiceCast.model_validate(value)


def validate_voice_cast_against_engine(
    cast_config: VoiceCast,
    *,
    engine_version: str,
    speakers: tuple[NemoSpeaker, ...],
) -> None:
    if engine_version != cast_config.engine.version:
        raise ValueError(
            f"VOICEVOX Nemo version mismatch: {engine_version} != {cast_config.engine.version}"
        )
    speakers_by_uuid = {speaker.speaker_uuid: speaker for speaker in speakers}
    for assignment in cast_config.all_assignments():
        speaker = speakers_by_uuid.get(assignment.speaker_uuid)
        if speaker is None:
            raise ValueError(f"Missing Nemo speaker UUID: {assignment.speaker_uuid}")
        if speaker.name != assignment.display_name:
            raise ValueError(
                f"Nemo speaker name mismatch for {assignment.speaker_uuid}: "
                f"{speaker.name} != {assignment.display_name}"
            )
        if assignment.style_id not in {style.id for style in speaker.styles}:
            raise ValueError(
                f"Missing Nemo style {assignment.style_id} for {assignment.speaker_uuid}"
            )
