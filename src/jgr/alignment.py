from __future__ import annotations

import unicodedata
from collections.abc import Sequence
from typing import Protocol


class AlignmentUnit(Protocol):
    text: str
    reading: str | None
    romaji: str | None
    space_after: bool


def _is_punctuation(character: str) -> bool:
    return unicodedata.category(character).startswith("P")


def _spoken_unit(unit: AlignmentUnit) -> str:
    if unit.reading is None:
        return unit.text

    value: list[str] = []
    reading_inserted = False
    for character in unit.text:
        if _is_punctuation(character):
            value.append(character)
        elif not reading_inserted:
            value.append(unit.reading)
            reading_inserted = True
    return "".join(value)


def compose_display_text(units: Sequence[AlignmentUnit]) -> str:
    return "".join(unit.text for unit in units)


def compose_spoken_text(units: Sequence[AlignmentUnit]) -> str:
    return "".join(_spoken_unit(unit) for unit in units)


def compose_reading(units: Sequence[AlignmentUnit]) -> str:
    return "".join(
        character
        for character in compose_spoken_text(units)
        if not _is_punctuation(character)
    )


def compose_romaji(units: Sequence[AlignmentUnit]) -> str:
    return "".join(
        f"{unit.romaji or ''}{' ' if unit.space_after else ''}" for unit in units
    )


def word_groups[AlignmentUnitT: AlignmentUnit](
    units: Sequence[AlignmentUnitT],
) -> tuple[tuple[AlignmentUnitT, ...], ...]:
    groups: list[tuple[AlignmentUnitT, ...]] = []
    group: list[AlignmentUnitT] = []
    for unit in units:
        group.append(unit)
        if unit.space_after:
            groups.append(tuple(group))
            group = []
    if group:
        groups.append(tuple(group))
    return tuple(groups)
