from __future__ import annotations

import os
from pathlib import Path

import pytest
import yaml

from jgr.export import export_book
from jgr.io import load_book
from jgr.models import BookSpec

BOOK_0001_DIR = (
    Path(__file__).resolve().parents[1]
    / "books"
    / "level-0a"
    / "batch-0001"
    / "0001-asa-desu"
)


def two_scene_book() -> BookSpec:
    return BookSpec.model_validate(
        {
            "schema_version": 1,
            "id": "0001",
            "batch": "batch-0001",
            "level": "0A",
            "slug": "asa-desu",
            "title": "あさです",
            "summary_zh_tw": "米娜起床後看見一隻貓。",
            "speakers": ["narrator", "mina"],
            "scenes": [
                {
                    "id": "s01",
                    "image": "assets/scenes/s01.webp",
                    "visual_zh_tw": "清晨房間裡的鬧鐘。",
                    "image_prompt_en": "A clock in a warm room at dawn.",
                    "lines": [
                        {
                            "id": "s01-l01",
                            "speaker": "narrator",
                            "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です。"}],
                            "spoken": "あさです。",
                            "translation_zh_tw": "早上了。",
                        }
                    ],
                },
                {
                    "id": "s02",
                    "image": "assets/scenes/s02.webp",
                    "visual_zh_tw": "米娜在窗邊看著貓。",
                    "image_prompt_en": "Mina looks at a cat by the window.",
                    "lines": [
                        {
                            "id": "s02-l01",
                            "speaker": "mina",
                            "spans": [{"text": "猫", "reading": "ねこ"}, {"text": "です。"}],
                            "spoken": "ねこです。",
                            "translation_zh_tw": "是貓。",
                        }
                    ],
                },
            ],
        }
    )


def reviewable_book() -> BookSpec:
    value = two_scene_book().model_dump(mode="json")
    value["schema_version"] = 2
    value["scenes"][0]["lines"][0]["spans"][-1]["text"] = "です"
    value["scenes"][0]["lines"][0]["romaji"] = "asa desu."
    value["scenes"][1]["lines"][0]["romaji"] = "neko desu."
    value["vocabulary"] = [
        {
            "surface": "時計",
            "reading": "とけい",
            "romaji": "tokei",
            "lemma": "時計",
            "translation_zh_tw": "時鐘",
            "scene_id": "s01",
        },
        {
            "surface": "朝",
            "reading": "あさ",
            "romaji": "asa",
            "lemma": "朝",
            "translation_zh_tw": "早晨",
            "scene_id": "s01",
        },
        {
            "surface": "猫",
            "reading": "ねこ",
            "romaji": "neko",
            "lemma": "猫",
            "translation_zh_tw": "貓",
            "scene_id": "s02",
        },
        {
            "surface": "見ます",
            "reading": "みます",
            "romaji": "mimasu",
            "lemma": "見る",
            "translation_zh_tw": "看",
            "scene_id": "s02",
        },
    ]
    return BookSpec.model_validate(value)


def aligned_book() -> BookSpec:
    value = reviewable_book().model_dump(mode="json")
    value["schema_version"] = 3
    value["scenes"][0]["lines"][0].update(
        spans=[
            {"text": "朝", "reading": "あさ", "romaji": "asa", "space_after": True},
            {"text": "で", "romaji": "de"},
            {"text": "す。", "romaji": "su."},
        ],
        spoken="あさです。",
    )
    value["scenes"][1]["lines"][0].update(
        spans=[
            {"text": "猫", "reading": "ねこ", "romaji": "neko", "space_after": True},
            {"text": "で", "romaji": "de"},
            {"text": "す。", "romaji": "su."},
        ]
    )
    for item in value["vocabulary"]:
        item["spans"] = [
            {"text": item["surface"], "reading": item["reading"], "romaji": item["romaji"]}
        ]
    return BookSpec.model_validate(value)


def test_export_book_writes_exact_stable_text(tmp_path: Path) -> None:
    written = export_book(two_scene_book(), tmp_path)

    assert [path.name for path in written] == [
        "narration.ja.txt",
        "script.ja.md",
        "storyboard.yaml",
        "translation.zh-TW.md",
        "vocabulary.md",
    ]
    assert (tmp_path / "script.ja.md").read_text(encoding="utf-8") == (
        "# あさです\n\n"
        "## s01\n\n朝（あさ）です。\n\n"
        "## s02\n\n猫（ねこ）です。\n"
    )
    assert (tmp_path / "narration.ja.txt").read_text(encoding="utf-8") == (
        "s01-l01\tnarrator\tあさです。\n"
        "s02-l01\tmina\tねこです。\n"
    )
    assert (tmp_path / "translation.zh-TW.md").read_text(encoding="utf-8") == (
        "# あさです — 繁體中文\n\n"
        "## s01\n\n- s01-l01: 早上了。\n\n"
        "## s02\n\n- s02-l01: 是貓。\n"
    )
    assert "早上了" not in (tmp_path / "script.ja.md").read_text(encoding="utf-8")
    assert (tmp_path / "vocabulary.md").read_text(encoding="utf-8") == (
        "# あさです — ことば\n"
    )
    assert all(text.endswith("\n") for text in (path.read_text(encoding="utf-8") for path in written))

    storyboard = yaml.safe_load((tmp_path / "storyboard.yaml").read_text(encoding="utf-8"))
    assert storyboard[0] == {
        "scene_id": "s01",
        "image": "assets/scenes/s01.webp",
        "visual_zh_tw": "清晨房間裡的鬧鐘。",
        "image_prompt_en": "A clock in a warm room at dawn.",
        "speaker_line_ids": [{"speaker": "narrator", "line_id": "s01-l01"}],
    }


def test_export_includes_reviewable_romaji_and_vocabulary(tmp_path: Path) -> None:
    book = reviewable_book()
    generated = export_book(book, tmp_path)
    assert [path.name for path in generated] == [
        "narration.ja.txt",
        "script.ja.md",
        "storyboard.yaml",
        "translation.zh-TW.md",
        "vocabulary.md",
    ]
    assert "朝（あさ）です\n\n*asa desu.*" in (
        tmp_path / "script.ja.md"
    ).read_text(encoding="utf-8")
    assert "1. 時計（とけい） — *tokei* — 時鐘 — `s01`" in (
        tmp_path / "vocabulary.md"
    ).read_text(encoding="utf-8")


def test_schema_two_export_format_remains_unchanged(tmp_path: Path) -> None:
    export_book(reviewable_book(), tmp_path)

    assert (tmp_path / "script.ja.md").read_text(encoding="utf-8") == (
        "# あさです\n\n"
        "## s01\n\n朝（あさ）です\n\n*asa desu.*\n\n"
        "## s02\n\n猫（ねこ）です。\n\n*neko desu.*\n"
    )
    assert (tmp_path / "narration.ja.txt").read_text(encoding="utf-8") == (
        "s01-l01\tnarrator\tあさです。\n"
        "s02-l01\tmina\tねこです。\n"
    )
    assert (tmp_path / "vocabulary.md").read_text(encoding="utf-8") == (
        "# あさです — ことば\n\n"
        "1. 時計（とけい） — *tokei* — 時鐘 — `s01`\n\n"
        "2. 朝（あさ） — *asa* — 早晨 — `s01`\n\n"
        "3. 猫（ねこ） — *neko* — 貓 — `s02`\n\n"
        "4. 見ます（みます） — *mimasu* — 看 — `s02`\n"
    )


def test_schema_three_export_uses_canonical_public_fields_only(tmp_path: Path) -> None:
    generated = export_book(aligned_book(), tmp_path)

    assert [path.name for path in generated] == [
        "narration.ja.txt",
        "script.ja.md",
        "storyboard.yaml",
        "translation.zh-TW.md",
        "vocabulary.md",
    ]
    assert (tmp_path / "narration.ja.txt").read_text(encoding="utf-8") == (
        "s01-l01\tnarrator\tあさです。\n"
        "s02-l01\tmina\tねこです。\n"
    )
    assert (tmp_path / "translation.zh-TW.md").read_text(encoding="utf-8") == (
        "# あさです — 繁體中文\n\n"
        "## s01\n\n- s01-l01: 早上了。\n\n"
        "## s02\n\n- s02-l01: 是貓。\n"
    )
    public_text = "".join(path.read_text(encoding="utf-8") for path in generated)
    assert "space_after" not in public_text
    assert "romaji:" not in public_text


def test_book_0001_derived_exports_match_canonical_book(tmp_path: Path) -> None:
    generated = export_book(load_book(BOOK_0001_DIR / "book.yaml"), tmp_path)

    assert [path.name for path in generated] == [
        "narration.ja.txt",
        "script.ja.md",
        "storyboard.yaml",
        "translation.zh-TW.md",
        "vocabulary.md",
    ]
    for generated_path in generated:
        assert generated_path.read_bytes() == (BOOK_0001_DIR / generated_path.name).read_bytes()


@pytest.mark.parametrize("target", ["story", "vocabulary"])
def test_schema_three_export_rejects_unit_composition_drift(
    tmp_path: Path,
    target: str,
) -> None:
    book = aligned_book()
    if target == "story":
        scene = book.scenes[0]
        line = scene.lines[0]
        span = line.spans[0].model_copy(update={"romaji": "wrong"})
        invalid_line = line.model_copy(update={"spans": (span, *line.spans[1:])})
        invalid_scene = scene.model_copy(update={"lines": (invalid_line,)})
        invalid = book.model_copy(update={"scenes": (invalid_scene, *book.scenes[1:])})
    else:
        item = book.vocabulary[0]
        span = item.spans[0].model_copy(update={"text": "時"})
        invalid_item = item.model_copy(update={"spans": (span,)})
        invalid = book.model_copy(update={"vocabulary": (invalid_item, *book.vocabulary[1:])})

    with pytest.raises(ValueError, match="alignment units"):
        export_book(invalid, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("violation", "message"),
    [
        ("missing_unit_romaji", r"spans\[0\]\.romaji"),
        ("final_space_after", "cannot end with space_after"),
        ("canonical_romaji_drift", "romaji does not match alignment units"),
    ],
)
def test_schema_three_export_rejects_story_alignment_contract_violations(
    tmp_path: Path,
    violation: str,
    message: str,
) -> None:
    book = aligned_book()
    scene = book.scenes[0]
    line = scene.lines[0]
    if violation == "missing_unit_romaji":
        first = line.spans[0].model_copy(update={"romaji": None})
        invalid_line = line.model_copy(update={"spans": (first, *line.spans[1:])})
    elif violation == "final_space_after":
        final = line.spans[-1].model_copy(update={"space_after": True})
        invalid_line = line.model_copy(update={"spans": (*line.spans[:-1], final)})
    else:
        invalid_line = line.model_copy(update={"romaji": "asa de su."})
    invalid_scene = scene.model_copy(update={"lines": (invalid_line,)})
    invalid = book.model_copy(update={"scenes": (invalid_scene, *book.scenes[1:])})

    with pytest.raises(ValueError, match=message):
        export_book(invalid, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    ("target", "reading", "path_pattern"),
    [
        ("story", None, r"scenes\[0\].*reading"),
        ("story", " ", r"scenes\[0\].*reading"),
        ("vocabulary", None, r"vocabulary\[0\].*reading"),
        ("vocabulary", " ", r"vocabulary\[0\].*reading"),
    ],
)
def test_schema_three_export_rejects_missing_kanji_unit_reading(
    tmp_path: Path,
    target: str,
    reading: str | None,
    path_pattern: str,
) -> None:
    book = aligned_book()
    if target == "story":
        scene = book.scenes[0]
        line = scene.lines[0]
        span = line.spans[0].model_copy(update={"reading": reading})
        invalid_line = line.model_copy(
            update={
                "spans": (span, *line.spans[1:]),
                "spoken": "朝です。" if reading is None else f"{reading}です。",
            }
        )
        invalid_scene = scene.model_copy(update={"lines": (invalid_line,)})
        invalid = book.model_copy(update={"scenes": (invalid_scene, *book.scenes[1:])})
    else:
        item = book.vocabulary[0]
        span = item.spans[0].model_copy(update={"reading": reading})
        invalid_item = item.model_copy(
            update={"reading": "時計" if reading is None else reading, "spans": (span,)}
        )
        invalid = book.model_copy(update={"vocabulary": (invalid_item, *book.vocabulary[1:])})

    with pytest.raises(ValueError, match=path_pattern):
        export_book(invalid, tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_schema_two_export_rejects_unreviewable_line_romaji(tmp_path: Path) -> None:
    book = reviewable_book()
    scene = book.scenes[0]
    line = scene.lines[0].model_copy(update={"romaji": "asa_"})
    invalid_scene = scene.model_copy(update={"lines": (line,)})
    invalid = book.model_copy(update={"scenes": (invalid_scene, *book.scenes[1:])})

    with pytest.raises(ValueError, match="lines.*romaji"):
        export_book(invalid, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("romaji", [None, " ", "tokei_"])
def test_export_rejects_unreviewable_beginner_vocabulary_romaji(
    tmp_path: Path,
    romaji: str | None,
) -> None:
    book = reviewable_book()
    first = book.vocabulary[0].model_copy(update={"romaji": romaji})
    invalid = book.model_copy(update={"vocabulary": (first, *book.vocabulary[1:])})

    with pytest.raises(ValueError, match="vocabulary.*romaji"):
        export_book(invalid, tmp_path)

    assert list(tmp_path.iterdir()) == []


def test_export_does_not_replace_unchanged_files(tmp_path: Path) -> None:
    paths = export_book(two_scene_book(), tmp_path)
    fixed_timestamp = 1_700_000_000_000_000_000
    for path in paths:
        os.utime(path, ns=(fixed_timestamp, fixed_timestamp))

    export_book(two_scene_book(), tmp_path)

    assert {path.stat().st_mtime_ns for path in paths} == {fixed_timestamp}
