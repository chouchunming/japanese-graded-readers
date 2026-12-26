from __future__ import annotations

import re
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
    warn_repeated_scene_openings: bool = True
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


def _load_level_items(path: Path, key: str) -> list[object]:
    data = _load_mapping(path)
    items = data.get(key)
    if not isinstance(items, list):
        raise ValueError(f"{path} requires a {key} list")  # noqa: TRY004
    base = data.get("extends")
    if base is None:
        return items
    if not isinstance(base, str) or not re.fullmatch(r"[0-4][a-d]", base) or base >= path.stem:
        raise ValueError(f"{path} must extend an earlier level")
    return [*_load_level_items(path.with_name(f"{base}.yaml"), key), *items]


def load_level_profile(level: str, project_root: Path | None = None) -> LevelProfile:
    if project_root is None:
        project_root = Path(__file__).resolve().parents[2]
    filename = level.lower()
    level_data = _load_mapping(project_root / "config" / "levels" / f"{filename}.yaml")
    config = project_root / "config"
    entries = _load_level_items(config / "lexicon" / f"{filename}.yaml", "entries")
    structures = _load_level_items(config / "grammar" / f"{filename}.yaml", "structures")

    grammar_ids = []
    for structure in structures:
        if not isinstance(structure, dict) or not isinstance(structure.get("id"), str):
            raise ValueError("Every grammar structure requires an id")  # noqa: TRY004
        grammar_ids.append(structure["id"])

    return LevelProfile.model_validate(
        {**level_data, "lexicon": entries, "grammar_ids": grammar_ids}
    )


def library_level_directory(level: str) -> str:
    """Return the canonical library folder for an internal difficulty level."""
    normalized = level.lower()
    if re.fullmatch(r"[1-4][a-d]", normalized):
        normalized = normalized[0]
    return f"level-{normalized}"
