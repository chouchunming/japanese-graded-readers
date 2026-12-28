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


def make_schema_three_book(*, character_count: int = 200, scene_count: int = 8) -> BookSpec:
    raw = make_book(character_count=character_count, scene_count=scene_count).model_dump(
        mode="json"
    )
    raw["schema_version"] = 3
    for scene in raw["scenes"]:
        line = scene["lines"][0]
        count = len(line["spans"][0]["text"].removesuffix("。").split("。"))
        line["spans"] = [
            {"text": "猫。", "reading": "ねこ", "romaji": "neko."} for _ in range(count)
        ]
        line["romaji"] = "neko." * count
    raw["vocabulary"] = [
        {
            "surface": "猫",
            "reading": "ねこ",
            "romaji": "neko",
            "spans": [{"text": "猫", "reading": "ねこ", "romaji": "neko"}],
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


def test_vocabulary_translation_rejects_misplaced_scene_identifier() -> None:
    book = make_schema_two_book()
    invalid = book.vocabulary[0].model_copy(update={"translation_zh_tw": "s03"})
    report = validate_book(
        book.model_copy(update={"vocabulary": (invalid, *book.vocabulary[1:])}),
        load_level_profile("0A"),
    )

    issue, = (item for item in report.errors if item.code == "vocabulary_translation_is_scene_id")
    assert issue.path == "vocabulary[0].translation_zh_tw"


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


def test_schema_three_alignment_validation_uses_stable_codes_and_paths() -> None:
    book = make_schema_three_book()
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    missing_romaji = first_line.spans[0].model_copy(update={"romaji": None})
    final_boundary = first_line.spans[-1].model_copy(update={"space_after": True})
    invalid_line = first_line.model_copy(
        update={
            "spans": (missing_romaji, *first_line.spans[1:-1], final_boundary),
            "spoken": "ねこ",
            "romaji": "neko_",
        }
    )
    invalid_scene = first_scene.model_copy(update={"lines": (invalid_line,)})

    first_vocabulary = book.vocabulary[0]
    invalid_vocabulary_span = first_vocabulary.spans[0].model_copy(
        update={"romaji": "ne ko", "space_after": True}
    )
    invalid_vocabulary = first_vocabulary.model_copy(
        update={
            "surface": "犬",
            "reading": "いぬ",
            "romaji": "inu",
            "spans": (invalid_vocabulary_span,),
        }
    )
    invalid_book = book.model_copy(
        update={
            "scenes": (invalid_scene, *book.scenes[1:]),
            "vocabulary": (invalid_vocabulary, *book.vocabulary[1:]),
        }
    )

    report = validate_book(invalid_book, load_level_profile("0A"))
    issue_paths = {(issue.code, issue.path) for issue in report.errors}

    assert issue_paths >= {
        ("alignment_unit_romaji_required", "scenes[0].lines[0].spans[0].romaji"),
        ("alignment_final_boundary_invalid", "scenes[0].lines[0].spans[24].space_after"),
        ("line_spoken_alignment_mismatch", "scenes[0].lines[0].spoken"),
        ("line_romaji_alignment_mismatch", "scenes[0].lines[0].romaji"),
        ("alignment_unit_romaji_format_invalid", "vocabulary[0].spans[0].romaji"),
        ("alignment_final_boundary_invalid", "vocabulary[0].spans[0].space_after"),
        ("vocabulary_surface_alignment_mismatch", "vocabulary[0].surface"),
        ("vocabulary_reading_alignment_mismatch", "vocabulary[0].reading"),
        ("vocabulary_romaji_alignment_mismatch", "vocabulary[0].romaji"),
    }


@pytest.mark.parametrize(
    ("violation", "expected_code", "path_suffix"),
    [
        ("missing_unit_romaji", "alignment_unit_romaji_required", "spans[0].romaji"),
        ("final_space_after", "alignment_final_boundary_invalid", "space_after"),
        ("canonical_romaji_drift", "line_romaji_alignment_mismatch", "romaji"),
    ],
)
def test_schema_three_validation_rejects_story_alignment_contract_violations(
    violation: str,
    expected_code: str,
    path_suffix: str,
) -> None:
    book = make_schema_three_book()
    scene = book.scenes[0]
    line = scene.lines[0]
    if violation == "missing_unit_romaji":
        first = line.spans[0].model_copy(update={"romaji": None})
        invalid_line = line.model_copy(update={"spans": (first, *line.spans[1:])})
    elif violation == "final_space_after":
        final = line.spans[-1].model_copy(update={"space_after": True})
        invalid_line = line.model_copy(update={"spans": (*line.spans[:-1], final)})
    else:
        invalid_line = line.model_copy(update={"romaji": "wrong"})
    invalid_scene = scene.model_copy(update={"lines": (invalid_line,)})
    invalid_book = book.model_copy(
        update={"scenes": (invalid_scene, *book.scenes[1:])}
    )

    report = validate_book(invalid_book, load_level_profile("0A"))

    assert any(
        issue.code == expected_code and issue.path.endswith(path_suffix)
        for issue in report.errors
    )


def test_book_0002_reviewed_alignment_passes_level_validation() -> None:
    book = load_book(
        Path(__file__).resolve().parents[1]
        / "books/level-0a/batch-0001/0002-aoi-kasa/book.yaml"
    )

    report = validate_book(book, load_level_profile("0A"))

    assert report.errors == ()


@pytest.mark.parametrize("reading", [None, " "])
def test_schema_three_validation_reports_missing_kanji_readings_at_unit_paths(
    reading: str | None,
) -> None:
    book = make_schema_three_book()
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    story_span = first_line.spans[0].model_copy(update={"reading": reading})
    invalid_line = first_line.model_copy(
        update={
            "spans": (story_span, *first_line.spans[1:]),
            "spoken": ("猫。" if reading is None else f"{reading}。")
            + "ねこ。" * (len(first_line.spans) - 1),
        }
    )
    invalid_scene = first_scene.model_copy(update={"lines": (invalid_line,)})

    first_vocabulary = book.vocabulary[0]
    vocabulary_span = first_vocabulary.spans[0].model_copy(update={"reading": reading})
    invalid_vocabulary = first_vocabulary.model_copy(
        update={"reading": "猫" if reading is None else reading, "spans": (vocabulary_span,)}
    )
    invalid_book = book.model_copy(
        update={
            "scenes": (invalid_scene, *book.scenes[1:]),
            "vocabulary": (invalid_vocabulary, *book.vocabulary[1:]),
        }
    )

    report = validate_book(invalid_book, load_level_profile("0A"))

    assert {
        (issue.code, issue.path)
        for issue in report.errors
        if issue.code == "alignment_unit_reading_required"
    } == {
        ("alignment_unit_reading_required", "scenes[0].lines[0].spans[0].reading"),
        ("alignment_unit_reading_required", "vocabulary[0].spans[0].reading"),
    }


def test_level_zero_accepts_schema_three() -> None:
    report = validate_book(make_schema_three_book(), load_level_profile("0A"))

    assert "book_schema_version_required" not in {issue.code for issue in report.errors}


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


def test_level_0b_retains_level_0a_support_and_adds_sequencing() -> None:
    previous = load_level_profile("0A")
    profile = load_level_profile("0B")

    assert profile.id == "0B"
    assert set(previous.lexicon) <= set(profile.lexicon)
    assert set(previous.grammar_ids) <= set(profile.grammar_ids)
    assert {"te-sequence", "counter", "permission"} <= set(profile.grammar_ids)
    lemmas = {entry.lemma for entry in profile.lexicon}
    assert {"箱", "路線", "窓口", "予定", "枚", "入口", "博物館", "水族館"} <= lemmas
    assert profile.require_romaji and profile.require_kanji_readings
