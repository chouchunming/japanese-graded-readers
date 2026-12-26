from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from jgr.alignment import (
    compose_display_text,
    compose_reading,
    compose_romaji,
    compose_spoken_text,
)


def _contains_kanji(value: str) -> bool:
    return any(0x3400 <= ord(character) <= 0x9FFF for character in value)


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RubySpan(FrozenModel):
    text: str
    reading: str | None = None
    romaji: str | None = None
    space_after: bool = False

    @field_validator("text")
    @classmethod
    def text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank span text")
        return value

    @field_validator("reading")
    @classmethod
    def reading_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("blank ruby reading")
        return value


class LineSpec(FrozenModel):
    id: str
    speaker: str
    spans: tuple[RubySpan, ...] = Field(min_length=1)
    spoken: str
    romaji: str | None = None
    translation_zh_tw: str

    @field_validator("id", "speaker", "spoken")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank required text")
        return value

    @field_validator("id")
    @classmethod
    def id_must_be_safe_and_separator_free(cls, value: str) -> str:
        if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value) is None:
            raise ValueError("line id must be a safe separator-free line ID")
        return value

    @field_validator("translation_zh_tw")
    @classmethod
    def translation_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank translation")
        return value

    @field_validator("romaji")
    @classmethod
    def romaji_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("blank romaji")
        return value

    @property
    def display_text(self) -> str:
        return compose_display_text(self.spans)


class SceneContinuity(FrozenModel):
    characters: tuple[str, ...] = ()
    location: str = ""
    time: str = ""
    character_details: tuple[str, ...] = ()
    location_details: tuple[str, ...] = ()
    carry_over: tuple[str, ...] = ()


class SceneSpec(FrozenModel):
    id: str
    image: str
    visual_zh_tw: str
    image_prompt_en: str = ""
    continuity: SceneContinuity = Field(default_factory=SceneContinuity)
    lines: tuple[LineSpec, ...] = Field(min_length=1)

    @field_validator("id", "image")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank required text")
        return value

    @model_validator(mode="after")
    def line_ids_must_be_unique(self) -> Self:
        ids = [line.id for line in self.lines]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate line id")
        return self


class LexicalException(FrozenModel):
    lemma: str
    reason: str
    supporting_scene_ids: tuple[str, ...] = Field(min_length=1)

    @field_validator("lemma", "reason")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank lexical exception field")
        return value


class VocabularySpec(FrozenModel):
    surface: str
    reading: str
    romaji: str | None = None
    spans: tuple[RubySpan, ...] = ()
    lemma: str
    translation_zh_tw: str
    scene_id: str

    @field_validator("surface", "reading", "romaji", "lemma", "translation_zh_tw", "scene_id")
    @classmethod
    def fields_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("blank vocabulary field")
        return value


class BookSpec(FrozenModel):
    schema_version: Literal[1, 2, 3] = 1
    id: str
    batch: str
    level: str
    slug: str
    title: str
    summary_zh_tw: str
    speakers: tuple[str, ...] = Field(min_length=1)
    lexical_exceptions: tuple[LexicalException, ...] = ()
    vocabulary: tuple[VocabularySpec, ...] = ()
    scenes: tuple[SceneSpec, ...] = Field(min_length=1)

    @field_validator("id", "batch", "level", "slug", "title", "summary_zh_tw")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank required text")
        return value

    @model_validator(mode="after")
    def cross_references_must_be_valid(self) -> Self:
        scene_ids = [scene.id for scene in self.scenes]
        if len(scene_ids) != len(set(scene_ids)):
            raise ValueError("duplicate scene id")

        declared_speakers = set(self.speakers)
        for scene in self.scenes:
            for line in scene.lines:
                if line.speaker not in declared_speakers:
                    raise ValueError(f"undeclared speaker: {line.speaker}")

        known_scenes = set(scene_ids)
        for exception in self.lexical_exceptions:
            unknown = set(exception.supporting_scene_ids) - known_scenes
            if unknown:
                raise ValueError(f"unknown supporting scene: {min(unknown)}")

        if self.schema_version == 1 and self.vocabulary:
            raise ValueError("schema 1 does not support vocabulary")
        if self.schema_version in {2, 3}:
            if re.fullmatch(r"1[A-D]", self.level, re.IGNORECASE):
                if not 5 <= len(self.vocabulary) <= 8:
                    raise ValueError("Level 1 requires five to eight vocabulary items")
            elif not 4 <= len(self.vocabulary) <= 6:
                raise ValueError(
                    f"schema {self.schema_version} requires four to six vocabulary items"
                )

        vocabulary_lemmas = [item.lemma for item in self.vocabulary]
        if len(vocabulary_lemmas) != len(set(vocabulary_lemmas)):
            raise ValueError("duplicate vocabulary lemma")
        for item in self.vocabulary:
            if item.scene_id not in known_scenes:
                raise ValueError(f"unknown vocabulary scene: {item.scene_id}")

        if self.schema_version == 3:
            self._validate_schema_three_alignment()
        return self

    def _validate_schema_three_alignment(self) -> None:
        for scene in self.scenes:
            for line in scene.lines:
                self._validate_schema_three_units(line.spans)
                if line.spoken != compose_spoken_text(line.spans):
                    raise ValueError("line spoken does not match alignment units")
                if line.romaji != compose_romaji(line.spans):
                    raise ValueError("line romaji does not match alignment units")

        for item in self.vocabulary:
            self._validate_schema_three_units(item.spans)
            if item.surface != compose_display_text(item.spans):
                raise ValueError("vocabulary surface does not match alignment units")
            if item.reading != compose_reading(item.spans):
                raise ValueError("vocabulary reading does not match alignment units")
            if item.romaji != compose_romaji(item.spans):
                raise ValueError("vocabulary romaji does not match alignment units")

    @staticmethod
    def _validate_schema_three_units(units: tuple[RubySpan, ...]) -> None:
        if any(
            _contains_kanji(unit.text)
            and (unit.reading is None or not unit.reading.strip())
            for unit in units
        ):
            raise ValueError("schema 3 requires readings on kanji alignment units")
        if any(
            unit.romaji is None
            or not unit.romaji.strip()
            or any(character.isspace() for character in unit.romaji)
            for unit in units
        ):
            raise ValueError("schema 3 requires whitespace-free unit romaji")
        if units and units[-1].space_after:
            raise ValueError("final alignment unit cannot set space_after")


class BuildState(StrEnum):
    DRAFT = "draft"
    CONTENT_VALIDATED = "content_validated"
    STORYBOARD_READY = "storyboard_ready"
    ASSETS_READY = "assets_ready"
    AUDIO_QC_PASSED = "audio_qc_passed"
    PREVIEW_RENDERED = "preview_rendered"
    FINAL_QC_PASSED = "final_qc_passed"
    GITHUB_RECORDED = "github_recorded"
    YOUTUBE_UNLISTED = "youtube_unlisted"
    YOUTUBE_PUBLIC = "youtube_public"


class CatalogEntry(FrozenModel):
    id: str
    batch: str
    level: str
    slug: str
    title: str
    state: BuildState = BuildState.DRAFT
    book_dir: str | None = None
    manifest: str | None = None
    manifest_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def artifact_tracking_must_be_complete(self) -> Self:
        tracking = (self.book_dir, self.manifest, self.manifest_sha256)
        tracked_states = {
            BuildState.ASSETS_READY,
            BuildState.AUDIO_QC_PASSED,
            BuildState.PREVIEW_RENDERED,
            BuildState.FINAL_QC_PASSED,
            BuildState.GITHUB_RECORDED,
            BuildState.YOUTUBE_UNLISTED,
            BuildState.YOUTUBE_PUBLIC,
        }
        if any(tracking) and not all(tracking):
            raise ValueError("complete artifact tracking requires book_dir, manifest, and manifest_sha256")
        if self.state in tracked_states and not all(tracking):
            raise ValueError("complete artifact tracking is required at assets_ready and later")
        return self


class Catalog(FrozenModel):
    schema_version: Literal[2] = 2
    books: tuple[CatalogEntry, ...] = ()


class AssetRef(FrozenModel):
    logical_name: str
    uri: str
    sha256: str
    size_bytes: int = Field(ge=0)
    media_type: str | None = None


class TransitionEvidence(FrozenModel):
    tool_version: str
    input_sha256: dict[str, str]
    outputs: tuple[AssetRef, ...]
    qa_report: str


class StateTransition(FrozenModel):
    from_state: BuildState
    to_state: BuildState
    timestamp_utc: datetime
    evidence: TransitionEvidence


class BuildManifest(FrozenModel):
    schema_version: Literal[1, 2] = 1
    book_id: str
    artifact_version: str = "legacy"
    supersedes_manifest_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    state: BuildState = BuildState.DRAFT
    input_sha256: dict[str, str] = Field(default_factory=dict)
    outputs: tuple[AssetRef, ...] = ()
    qa_report: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    history: tuple[StateTransition, ...] = ()
