from __future__ import annotations

from enum import StrEnum
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class InternalLevel(StrEnum):
    ZERO_A = "0A"
    ZERO_B = "0B"
    ZERO_C = "0C"
    ZERO_D = "0D"
    ONE_A = "1A"
    ONE_B = "1B"


class ContentType(StrEnum):
    PRACTICAL_DAILY = "practical-daily"
    INTERPERSONAL = "interpersonal"
    STORY = "story"
    PROCEDURAL = "procedural"
    INFORMATIONAL = "informational"


class PatternRole(StrEnum):
    REINFORCEMENT = "reinforcement"
    NEW_PATTERN = "new-pattern"
    CUMULATIVE = "cumulative"


class PlanningState(StrEnum):
    PLANNED = "planned"
    EXPANDED = "expanded"
    CURRICULUM_VALIDATED = "curriculum-validated"
    APPROVED_FOR_WRITING = "approved-for-writing"
    CONTENT_VALIDATED = "content-validated"
    ASSETS_READY = "assets-ready"
    MEDIA_QC_PASSED = "media-qc-passed"
    PUBLICATION_READY = "publication-ready"
    PUBLISHED = "published"


class MasterBookPlan(FrozenModel):
    id: str = Field(pattern=r"^\d{4}$")
    internal_level: InternalLevel
    batch: str = Field(pattern=r"^\d{4}$")
    title_ja_provisional: str
    title_zh_gloss: str
    situation_learning_focus: str
    primary_sentence_pattern: str
    grammar_ids: tuple[str, ...] = Field(min_length=1, max_length=3)
    new_grammar_ids: tuple[str, ...] = Field(max_length=1)
    pattern_role: PatternRole
    vocabulary_focus: tuple[str, ...] = Field(min_length=4, max_length=6)
    content_type: ContentType
    topic_tags: tuple[str, ...] = Field(min_length=1)
    planned_characters: tuple[str, ...] = Field(min_length=1)
    planned_locations: tuple[str, ...] = Field(min_length=1)
    series_relation: str | None = None
    planning_state: PlanningState
    source_version: int = Field(ge=1)
    revision_reason: str | None = None

    @field_validator(
        "title_ja_provisional",
        "title_zh_gloss",
        "situation_learning_focus",
        "primary_sentence_pattern",
    )
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank required curriculum text")
        return value

    @field_validator("series_relation", "revision_reason")
    @classmethod
    def optional_text_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is not None and not value.strip():
            raise ValueError("blank optional curriculum text")
        return value

    @field_validator(
        "grammar_ids",
        "new_grammar_ids",
        "vocabulary_focus",
        "topic_tags",
        "planned_characters",
        "planned_locations",
    )
    @classmethod
    def tuple_values_must_be_unique_and_nonblank(
        cls,
        value: tuple[str, ...],
    ) -> tuple[str, ...]:
        if any(not item.strip() for item in value):
            raise ValueError("blank curriculum list item")
        if len(value) != len(set(value)):
            raise ValueError("duplicate curriculum list item")
        return value

    @model_validator(mode="after")
    def version_and_pattern_role_must_be_consistent(self) -> Self:
        if self.source_version > 1 and self.revision_reason is None:
            raise ValueError("revision_reason is required after source_version 1")
        if self.pattern_role == PatternRole.NEW_PATTERN and len(self.new_grammar_ids) != 1:
            raise ValueError("new_grammar_ids must contain one item for a new-pattern book")
        if self.pattern_role != PatternRole.NEW_PATTERN and self.new_grammar_ids:
            raise ValueError("new_grammar_ids must be empty unless pattern_role is new-pattern")
        if not set(self.new_grammar_ids).issubset(self.grammar_ids):
            raise ValueError("new_grammar_ids must be included in grammar_ids")
        return self


class MasterSegment(FrozenModel):
    schema_version: Literal[1] = 1
    range_start: str = Field(pattern=r"^\d{4}$")
    range_end: str = Field(pattern=r"^\d{4}$")
    books: tuple[MasterBookPlan, ...] = Field(min_length=100, max_length=100)

    @model_validator(mode="after")
    def book_ids_must_be_unique(self) -> Self:
        ids = [book.id for book in self.books]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate master book id")
        return self


class SceneBeat(FrozenModel):
    scene_id: str = Field(pattern=r"^s(?:0[1-9]|1[0-2])$")
    beat_zh_tw: str
    visual_anchor: str

    @field_validator("beat_zh_tw", "visual_anchor")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank scene planning text")
        return value


class PlannedLexicalException(FrozenModel):
    lemma: str
    reason: str
    supporting_scene_ids: tuple[str, ...] = Field(min_length=1)

    @field_validator("lemma", "reason")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank lexical exception field")
        return value

    @field_validator("supporting_scene_ids")
    @classmethod
    def supporting_scenes_must_be_unique(
        cls,
        value: tuple[str, ...],
    ) -> tuple[str, ...]:
        if len(value) != len(set(value)):
            raise ValueError("duplicate supporting scene")
        return value


class PlanningRisks(FrozenModel):
    language: str
    pronunciation: str
    image: str
    culture: str

    @field_validator("language", "pronunciation", "image", "culture")
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank planning risk")
        return value


class DetailedBookPlan(FrozenModel):
    id: str = Field(pattern=r"^\d{4}$")
    summary_zh_tw: str
    scene_beats: tuple[SceneBeat, ...] = Field(min_length=8, max_length=12)
    primary_communicative_function: str
    vocabulary_review: tuple[str, ...] = Field(min_length=4, max_length=6)
    known_words: tuple[str, ...] = Field(min_length=1)
    lexical_exceptions: tuple[PlannedLexicalException, ...] = ()
    new_grammar_ids: tuple[str, ...] = Field(max_length=1)
    reviewed_grammar_ids: tuple[str, ...] = Field(min_length=1, max_length=3)
    planned_characters: tuple[str, ...] = Field(min_length=1)
    planned_locations: tuple[str, ...] = Field(min_length=1)
    expected_character_min: int = Field(ge=200, le=400)
    expected_character_max: int = Field(ge=200, le=400)
    nearby_book_relation: str
    risks: PlanningRisks
    originality_note: str

    @field_validator(
        "summary_zh_tw",
        "primary_communicative_function",
        "nearby_book_relation",
        "originality_note",
    )
    @classmethod
    def required_text_must_not_be_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("blank detailed planning text")
        return value

    @field_validator(
        "vocabulary_review",
        "known_words",
        "new_grammar_ids",
        "reviewed_grammar_ids",
        "planned_characters",
        "planned_locations",
    )
    @classmethod
    def tuple_values_must_be_unique_and_nonblank(
        cls,
        value: tuple[str, ...],
    ) -> tuple[str, ...]:
        if any(not item.strip() for item in value):
            raise ValueError("blank detailed planning list item")
        if len(value) != len(set(value)):
            raise ValueError("duplicate detailed planning list item")
        return value

    @model_validator(mode="after")
    def cross_references_must_be_valid(self) -> Self:
        scene_ids = [scene.scene_id for scene in self.scene_beats]
        if len(scene_ids) != len(set(scene_ids)):
            raise ValueError("duplicate scene beat id")
        known_scenes = set(scene_ids)
        for exception in self.lexical_exceptions:
            unknown = set(exception.supporting_scene_ids) - known_scenes
            if unknown:
                raise ValueError(f"unknown supporting scene: {min(unknown)}")
        if self.expected_character_min > self.expected_character_max:
            raise ValueError("expected character range minimum exceeds maximum")
        return self


class DetailedBatch(FrozenModel):
    schema_version: Literal[1] = 1
    batch: str = Field(pattern=r"^\d{4}$")
    range_start: str = Field(pattern=r"^\d{4}$")
    range_end: str = Field(pattern=r"^\d{4}$")
    books: tuple[DetailedBookPlan, ...] = Field(min_length=10, max_length=10)

    @model_validator(mode="after")
    def book_ids_must_be_unique(self) -> Self:
        ids = [book.id for book in self.books]
        if len(ids) != len(set(ids)):
            raise ValueError("duplicate detailed book id")
        return self
