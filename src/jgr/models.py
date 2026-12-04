from __future__ import annotations

import re
from datetime import datetime
from enum import StrEnum
from typing import Any, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class RubySpan(FrozenModel):
    text: str
    reading: str | None = None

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
        return "".join(span.text for span in self.spans)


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
    schema_version: Literal[1, 2] = 1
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
        if self.schema_version == 2 and not 4 <= len(self.vocabulary) <= 6:
            raise ValueError("schema 2 requires four to six vocabulary items")

        vocabulary_lemmas = [item.lemma for item in self.vocabulary]
        if len(vocabulary_lemmas) != len(set(vocabulary_lemmas)):
            raise ValueError("duplicate vocabulary lemma")
        for item in self.vocabulary:
            if item.scene_id not in known_scenes:
                raise ValueError(f"unknown vocabulary scene: {item.scene_id}")
        return self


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
        }
        if any(tracking) and not all(tracking):
            raise ValueError("complete artifact tracking requires book_dir, manifest, and manifest_sha256")
        if self.state in tracked_states and not all(tracking):
            raise ValueError("complete artifact tracking is required at assets_ready and later")
        return self


class Catalog(FrozenModel):
    schema_version: int = Field(default=1, ge=1)
    batch: str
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
