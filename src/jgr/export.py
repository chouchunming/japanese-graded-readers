from __future__ import annotations

import os
import tempfile
from pathlib import Path

import yaml

from jgr.alignment import (
    AlignmentUnit,
    compose_display_text,
    compose_reading,
    compose_romaji,
    compose_spoken_text,
)
from jgr.models import BookSpec, LineSpec
from jgr.validation import ROMAJI_PATTERN, beginner_level_requires_romaji


def _display_with_ruby(line: LineSpec) -> str:
    return "".join(
        f"{span.text}（{span.reading}）" if span.reading is not None else span.text
        for span in line.spans
    )


def _render_script(book: BookSpec) -> str:
    sections = [f"# {book.title}"]
    for scene in book.scenes:
        text = "\n\n".join(
            (
                f"{_display_with_ruby(line)}\n\n*{line.romaji}*"
                if line.romaji is not None
                else _display_with_ruby(line)
            )
            for line in scene.lines
        )
        sections.append(f"## {scene.id}\n\n{text}")
    return "\n\n".join(sections) + "\n"


def _render_narration(book: BookSpec) -> str:
    return "".join(
        f"{line.id}\t{line.speaker}\t{line.spoken}\n"
        for scene in book.scenes
        for line in scene.lines
    )


def _render_translation(book: BookSpec) -> str:
    sections = [f"# {book.title} — 繁體中文"]
    for scene in book.scenes:
        text = "\n".join(f"- {line.id}: {line.translation_zh_tw}" for line in scene.lines)
        sections.append(f"## {scene.id}\n\n{text}")
    return "\n\n".join(sections) + "\n"


def _render_storyboard(book: BookSpec) -> str:
    value = [
        {
            "scene_id": scene.id,
            "image": scene.image,
            "visual_zh_tw": scene.visual_zh_tw,
            "image_prompt_en": scene.image_prompt_en,
            "speaker_line_ids": [
                {"speaker": line.speaker, "line_id": line.id} for line in scene.lines
            ],
        }
        for scene in book.scenes
    ]
    return yaml.safe_dump(value, allow_unicode=True, sort_keys=False, width=100)


def _render_vocabulary(book: BookSpec) -> str:
    lines = [f"# {book.title} — ことば"]
    lines.extend(
        f"{index}. {item.surface}（{item.reading}） — *{item.romaji}* — "
        f"{item.translation_zh_tw} — `{item.scene_id}`"
        for index, item in enumerate(book.vocabulary, start=1)
    )
    return "\n\n".join(lines) + "\n"


def _write_fsynced(path: Path, content: str) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())


def _require_reviewed_romaji(value: str | None, path: str) -> None:
    if value is None or not value.strip() or ROMAJI_PATTERN.fullmatch(value) is None:
        raise ValueError(f"{path} must contain reviewed Modified Hepburn romaji")


def _guard_alignment_units(units: tuple[AlignmentUnit, ...], path: str) -> None:
    for unit_index, unit in enumerate(units):
        if any(0x3400 <= ord(character) <= 0x9FFF for character in unit.text) and (
            unit.reading is None or not unit.reading.strip()
        ):
            raise ValueError(
                f"{path}[{unit_index}].reading is required for kanji alignment units"
            )
        if (
            unit.romaji is None
            or not unit.romaji.strip()
            or any(character.isspace() for character in unit.romaji)
            or ROMAJI_PATTERN.fullmatch(unit.romaji) is None
        ):
            raise ValueError(
                f"{path}[{unit_index}].romaji must contain reviewed alignment units romaji"
            )
    if units and units[-1].space_after:
        raise ValueError(f"{path}[{len(units) - 1}] alignment units cannot end with space_after")


def _guard_schema_three_alignment(book: BookSpec) -> None:
    for scene_index, scene in enumerate(book.scenes):
        for line_index, line in enumerate(scene.lines):
            line_path = f"scenes[{scene_index}].lines[{line_index}]"
            _guard_alignment_units(line.spans, f"{line_path}.spans")
            if line.spoken != compose_spoken_text(line.spans):
                raise ValueError(f"{line_path}.spoken does not match alignment units")
            if line.romaji != compose_romaji(line.spans):
                raise ValueError(f"{line_path}.romaji does not match alignment units")

    for vocabulary_index, item in enumerate(book.vocabulary):
        item_path = f"vocabulary[{vocabulary_index}]"
        _guard_alignment_units(item.spans, f"{item_path}.spans")
        if item.surface != compose_display_text(item.spans):
            raise ValueError(f"{item_path}.surface does not match alignment units")
        if item.reading != compose_reading(item.spans):
            raise ValueError(f"{item_path}.reading does not match alignment units")
        if item.romaji != compose_romaji(item.spans):
            raise ValueError(f"{item_path}.romaji does not match alignment units")


def export_book(book: BookSpec, output_dir: Path) -> list[Path]:
    if book.schema_version in {2, 3} and beginner_level_requires_romaji(book.level):
        for scene_index, scene in enumerate(book.scenes):
            for line_index, line in enumerate(scene.lines):
                _require_reviewed_romaji(
                    line.romaji,
                    f"scenes[{scene_index}].lines[{line_index}].romaji",
                )
        for index, item in enumerate(book.vocabulary):
            _require_reviewed_romaji(item.romaji, f"vocabulary[{index}].romaji")
    if book.schema_version == 3:
        _guard_schema_three_alignment(book)
    rendered = {
        "script.ja.md": _render_script(book),
        "narration.ja.txt": _render_narration(book),
        "translation.zh-TW.md": _render_translation(book),
        "storyboard.yaml": _render_storyboard(book),
        "vocabulary.md": _render_vocabulary(book),
    }
    output_dir.parent.mkdir(parents=True, exist_ok=True)
    output_dir.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=f".{output_dir.name}.", dir=output_dir.parent) as temporary:
        staging_dir = Path(temporary)
        for filename, content in rendered.items():
            _write_fsynced(staging_dir / filename, content)
        for filename in sorted(rendered):
            staged = staging_dir / filename
            target = output_dir / filename
            if target.is_file() and target.read_bytes() == staged.read_bytes():
                continue
            staged.replace(target)
    return [output_dir / filename for filename in sorted(rendered)]
