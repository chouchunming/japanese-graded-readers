from __future__ import annotations

from pathlib import Path
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

LexiconCategory = Literal["core", "functional_exempt", "onomatopoeia"]


class FrozenModel(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


class CountRange(FrozenModel):
    min: int = Field(ge=0)
    max: int = Field(ge=0)

    @model_validator(mode="after")
    def maximum_must_not_be_below_minimum(self) -> Self:
        if self.max < self.min:
            raise ValueError("range maximum is below minimum")
        return self


class LexiconEntry(FrozenModel):
    lemma: str
    reading: str
    part_of_speech: str
    source_note: str
    category: LexiconCategory


class LevelProfile(FrozenModel):
    id: str
    character_count: CountRange
    scene_count: CountRange
    max_lines_per_scene: int = Field(ge=1)
    max_content_exceptions: int = Field(ge=0)
    require_translation: bool
    require_visual_support: bool
    require_romaji: bool
    require_kanji_readings: bool
    romanization_system: Literal["modified_hepburn"]
    vocabulary_count: CountRange
    allowed_speakers: tuple[str, ...]
    lexicon: tuple[LexiconEntry, ...]
    grammar_ids: tuple[str, ...]

    @model_validator(mode="after")
    def lexicon_lemmas_must_be_unique(self) -> Self:
        lemmas = [entry.lemma for entry in self.lexicon]
        if len(lemmas) != len(set(lemmas)):
            raise ValueError("duplicate lexicon lemma")
        return self


def _load_mapping(path: Path) -> dict[str, object]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return value


def load_level_profile(level: str, project_root: Path | None = None) -> LevelProfile:
    if project_root is None:
        project_root = Path(__file__).resolve().parents[2]
    filename = level.lower()
    level_data = _load_mapping(project_root / "config" / "levels" / f"{filename}.yaml")
    lexicon_data = _load_mapping(project_root / "config" / "lexicon" / f"{filename}.yaml")
    grammar_data = _load_mapping(project_root / "config" / "grammar" / f"{filename}.yaml")

    structures = grammar_data.get("structures")
    if not isinstance(structures, list):
        raise ValueError("Grammar configuration requires a structures list")  # noqa: TRY004
    grammar_ids = []
    for structure in structures:
        if not isinstance(structure, dict) or not isinstance(structure.get("id"), str):
            raise ValueError("Every grammar structure requires an id")  # noqa: TRY004
        grammar_ids.append(structure["id"])

    entries = lexicon_data.get("entries")
    if not isinstance(entries, list):
        raise ValueError("Lexicon configuration requires an entries list")  # noqa: TRY004

    return LevelProfile.model_validate(
        {**level_data, "lexicon": entries, "grammar_ids": grammar_ids}
    )
