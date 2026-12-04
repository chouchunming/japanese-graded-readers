from __future__ import annotations

from copy import deepcopy
from pathlib import Path

import pytest

from jgr.io import load_book
from jgr.levels import load_level_profile
from jgr.models import BookSpec
from jgr.validation import validate_book


def make_book(*, character_count: int = 200, scene_count: int = 8) -> BookSpec:
    base, remainder = divmod(character_count, scene_count)
    scenes = []
    for index in range(scene_count):
        count = base + (1 if index < remainder else 0)
        scene_id = f"s{index + 1:02d}"
        scenes.append(
            {
                "id": scene_id,
                "image": f"assets/scenes/{scene_id}.webp",
                "visual_zh_tw": f"房間裡，米娜指著第 {index + 1} 張貓照片。",
                "image_prompt_en": "Mina points at a cat photo in a warm room.",
                "lines": [
                    {
                        "id": f"{scene_id}-l01",
                        "speaker": "narrator",
                        "spans": [{"text": "猫。" * count, "reading": "ねこ"}],
                        "spoken": "ねこ。" * count,
                        "translation_zh_tw": "貓。" * count,
                    }
                ],
            }
        )
    return BookSpec.model_validate(
        {
            "schema_version": 1,
            "id": "0001",
            "batch": "batch-0001",
            "level": "0A",
            "slug": "neko-desu",
            "title": "ねこです",
            "summary_zh_tw": "米娜看貓照片。",
            "speakers": ["narrator", "mina"],
            "scenes": scenes,
        }
    )


def make_schema_two_book(*, character_count: int = 200, scene_count: int = 8) -> BookSpec:
    raw = make_book(character_count=character_count, scene_count=scene_count).model_dump(
        mode="json"
    )
    raw["schema_version"] = 2
    for scene in raw["scenes"]:
        for line in scene["lines"]:
            line["romaji"] = "neko."
    raw["vocabulary"] = [
        {
            "surface": "猫",
            "reading": "ねこ",
            "romaji": "neko",
            "lemma": f"猫-{index}",
            "translation_zh_tw": f"貓-{index}",
            "scene_id": raw["scenes"][index - 1]["id"],
        }
        for index in range(1, 5)
    ]
    return BookSpec.model_validate(raw)


@pytest.mark.parametrize(
    ("character_count", "expected_codes"),
    [
        (199, {"character_count_below_minimum"}),
        (200, set()),
        (400, set()),
        (401, {"character_count_above_maximum"}),
    ],
)
def test_character_count_boundaries(character_count: int, expected_codes: set[str]) -> None:
    report = validate_book(
        make_schema_two_book(character_count=character_count), load_level_profile("0A")
    )

    assert {issue.code for issue in report.errors} == expected_codes
    if expected_codes:
        assert report.errors[0].path == "scenes"


@pytest.mark.parametrize(
    ("scene_count", "expected_codes"),
    [
        (7, {"scene_count_below_minimum"}),
        (8, set()),
        (12, set()),
        (13, {"scene_count_above_maximum"}),
    ],
)
def test_scene_count_boundaries(scene_count: int, expected_codes: set[str]) -> None:
    report = validate_book(make_schema_two_book(scene_count=scene_count), load_level_profile("0A"))

    assert {issue.code for issue in report.errors} == expected_codes


def test_level_zero_requires_schema_two_romaji_and_kanji_readings() -> None:
    raw = make_book().model_dump(mode="json")
    raw["schema_version"] = 2
    raw["vocabulary"] = [
        {
            "surface": "猫",
            "reading": "ねこ",
            "romaji": "neko",
            "lemma": f"猫-{i}",
            "translation_zh_tw": "貓",
            "scene_id": f"s{i:02d}",
        }
        for i in range(1, 5)
    ]
    for scene in raw["scenes"]:
        for line in scene["lines"]:
            line["romaji"] = "neko."
    raw["scenes"][0]["lines"][0]["romaji"] = None
    raw["scenes"][1]["lines"][0]["spans"] = [{"text": "猫。"}]
    report = validate_book(BookSpec.model_validate(raw), load_level_profile("0A"))
    assert {issue.code for issue in report.errors} >= {
        "romaji_required",
        "kanji_reading_required",
    }


@pytest.mark.parametrize("romaji", ["とうきょう", "Tokyo / 東京", "tokei_"])
def test_level_zero_rejects_noncanonical_romaji_characters(romaji: str) -> None:
    book = make_schema_two_book()
    line = book.scenes[0].lines[0].model_copy(update={"romaji": romaji})
    scene = book.scenes[0].model_copy(update={"lines": (line,)})
    report = validate_book(
        book.model_copy(update={"scenes": (scene, *book.scenes[1:])}),
        load_level_profile("0A"),
    )
    assert "romaji_format_invalid" in {issue.code for issue in report.errors}


@pytest.mark.parametrize(
    ("romaji", "expected_code"),
    [
        (None, "vocabulary_romaji_required"),
        (" ", "vocabulary_romaji_required"),
        ("tokei_", "vocabulary_romaji_format_invalid"),
    ],
)
def test_level_zero_requires_canonical_vocabulary_romaji(
    romaji: str | None,
    expected_code: str,
) -> None:
    book = make_schema_two_book()
    first = book.vocabulary[0].model_copy(update={"romaji": romaji})

    report = validate_book(
        book.model_copy(update={"vocabulary": (first, *book.vocabulary[1:])}),
        load_level_profile("0A"),
    )

    issue = next(issue for issue in report.errors if issue.code == expected_code)
    assert issue.path == "vocabulary[0].romaji"


def test_level_zero_policy_errors_use_contract_paths() -> None:
    profile = load_level_profile("0A")
    schema_report = validate_book(make_book(), profile)
    schema_issue = next(
        issue for issue in schema_report.errors if issue.code == "book_schema_version_required"
    )
    assert schema_issue.path == "schema_version"

    book = make_schema_two_book()
    first_line = book.scenes[0].lines[0].model_copy(update={"romaji": None})
    first_scene = book.scenes[0].model_copy(update={"lines": (first_line,)})
    second_line = (
        book.scenes[1]
        .lines[0]
        .model_copy(
            update={
                "romaji": "tokei_",
                "spans": (book.scenes[1].lines[0].spans[0].model_copy(update={"reading": None}),),
            }
        )
    )
    second_scene = book.scenes[1].model_copy(update={"lines": (second_line,)})
    invalid_book = book.model_copy(
        update={
            "scenes": (first_scene, second_scene, *book.scenes[2:]),
            "vocabulary": (),
        }
    )
    report = validate_book(invalid_book, profile)
    issue_paths = {issue.code: issue.path for issue in report.errors}
    assert issue_paths["romaji_required"] == "scenes[0].lines[0]"
    assert issue_paths["romaji_format_invalid"] == "scenes[1].lines[0]"
    assert issue_paths["kanji_reading_required"] == "scenes[1].lines[0]"
    assert issue_paths["vocabulary_count_invalid"] == "vocabulary"


def test_undeclared_speaker_is_reported_even_for_constructed_input() -> None:
    book = make_schema_two_book()
    scene = book.scenes[0]
    bad_line = scene.lines[0].model_copy(update={"speaker": "ghost"})
    bad_scene = scene.model_copy(update={"lines": (bad_line,)})
    bad_book = book.model_copy(update={"scenes": (bad_scene, *book.scenes[1:])})

    report = validate_book(bad_book, load_level_profile("0A"))

    assert "undeclared_speaker" in {issue.code for issue in report.errors}


def test_out_of_lexicon_content_lemma_is_reported() -> None:
    book = make_schema_two_book()
    scene = book.scenes[0]
    bad_line = scene.lines[0].model_copy(
        update={
            "spans": (scene.lines[0].spans[0].model_copy(update={"text": "宇宙船。"}),),
            "spoken": "うちゅうせん。",
        }
    )
    bad_scene = scene.model_copy(update={"lines": (bad_line,)})
    bad_book = book.model_copy(update={"scenes": (bad_scene, *book.scenes[1:])})

    report = validate_book(bad_book, load_level_profile("0A"))

    assert "out_of_lexicon" in {issue.code for issue in report.errors}


def test_blank_visual_support_and_duplicate_line_ids_are_reported() -> None:
    book = make_schema_two_book()
    scene = book.scenes[0]
    bad_scene = scene.model_copy(
        update={"visual_zh_tw": " ", "lines": (scene.lines[0], scene.lines[0])}
    )
    bad_book = book.model_copy(update={"scenes": (bad_scene, *book.scenes[1:])})

    report = validate_book(bad_book, load_level_profile("0A"))

    assert {"missing_visual_support", "duplicate_line_id"} <= {
        issue.code for issue in report.errors
    }


def test_declared_lexical_exception_allows_content_word() -> None:
    raw = make_schema_two_book().model_dump(mode="json")
    raw["scenes"][0]["lines"][0]["spans"] = [{"text": "宇宙船。"}]
    raw["scenes"][0]["lines"][0]["spoken"] = "うちゅうせん。"
    raw["lexical_exceptions"] = [
        {"lemma": "宇宙船", "reason": "中心となる絵の小道具", "supporting_scene_ids": ["s01"]}
    ]

    report = validate_book(BookSpec.model_validate(raw), load_level_profile("0A"))

    assert "out_of_lexicon" not in {issue.code for issue in report.errors}


def test_function_words_names_orthographic_variants_and_inflected_exceptions_are_allowed() -> None:
    raw = make_schema_two_book().model_dump(mode="json")
    raw["scenes"][0]["lines"][0]["spans"] = [
        {"text": "ミナは白い靴を履きます。青い空を見て、おいしいパンを食べます。"}
    ]
    raw["scenes"][0]["lines"][0]["spoken"] = (
        "ミナはしろいくつをはきます。あおいそらをみて、おいしいパンをたべます。"
    )
    raw["lexical_exceptions"] = [
        {"lemma": "靴", "reason": "visible clothing", "supporting_scene_ids": ["s01"]},
        {"lemma": "履く", "reason": "visible action", "supporting_scene_ids": ["s01"]},
    ]

    report = validate_book(BookSpec.model_validate(raw), load_level_profile("0A"))

    assert "out_of_lexicon" not in {
        issue.code for issue in report.errors if issue.path == "scenes[0].lines[0]"
    }


def test_human_review_warnings_and_notes_are_explicit() -> None:
    book = make_schema_two_book()
    raw = deepcopy(book.model_dump(mode="json"))
    raw["speakers"] = ["narrator", "mina", "ken", "yuki", "mugi", "sora"]
    for scene in raw["scenes"][:3]:
        scene["lines"][0]["spans"] = [{"text": "彼。" + "猫。" * 24}]
        scene["lines"][0]["spoken"] = "かれ。" + "ねこ。" * 24
        scene["lines"][0]["translation_zh_tw"] = scene["lines"][0]["spans"][0]["text"]
    warning_book = BookSpec.model_validate(raw)

    report = validate_book(warning_book, load_level_profile("0A"))

    warning_codes = {issue.code for issue in report.warnings}
    assert "too_many_named_characters" in warning_codes
    assert "pronoun_ambiguity" in warning_codes
    assert "repeated_scene_opening" in warning_codes
    assert "translation_matches_japanese" in warning_codes
    assert report.human_review_required is True
    assert "naturalness" in report.review_notes
    assert "image_semantics" in report.review_notes


def test_level_profile_has_exact_project_owned_lexicon() -> None:
    profile = load_level_profile("0A")

    assert len(profile.lexicon) == 350
    assert {entry.category for entry in profile.lexicon} >= {
        "core",
        "functional_exempt",
        "onomatopoeia",
    }


def test_minimal_fixture_is_valid() -> None:
    fixture = Path(__file__).parent / "fixtures" / "minimal-book" / "book.yaml"

    report = validate_book(load_book(fixture), load_level_profile("0A"))

    assert report.errors == ()
