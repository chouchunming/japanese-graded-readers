from __future__ import annotations

from pathlib import Path

from jgr.content_contract import book_semantic_projection, book_semantic_sha256
from jgr.io import load_book

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOOK_PATH = PROJECT_ROOT / "books/level-0a/batch-0001/0002-aoi-kasa/book.yaml"
EXPECTED_SHA256 = "7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113"


def test_book_semantic_projection_has_stable_book_0002_hash() -> None:
    book = load_book(BOOK_PATH)
    assert book_semantic_sha256(book) == EXPECTED_SHA256


def test_projection_excludes_only_schema_and_alignment_fields() -> None:
    book = load_book(BOOK_PATH)
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    changed_first_span = first_line.spans[0].model_copy(update={"romaji": "ignored"})
    changed_line = first_line.model_copy(
        update={"spans": (changed_first_span, *first_line.spans[1:])}
    )
    changed_scene = first_scene.model_copy(
        update={"lines": (changed_line, *first_scene.lines[1:])}
    )
    first_word = book.vocabulary[0]
    changed_word_span = first_word.spans[0].model_copy(update={"romaji": "ignored"})
    changed_word = first_word.model_copy(
        update={"spans": (changed_word_span, *first_word.spans[1:])}
    )
    alignment_only = book.model_copy(
        update={
            "schema_version": 2,
            "scenes": (changed_scene, *book.scenes[1:]),
            "vocabulary": (changed_word, *book.vocabulary[1:]),
        }
    )
    assert book_semantic_projection(alignment_only) == book_semantic_projection(book)


def test_projection_preserves_composed_display_text() -> None:
    book = load_book(BOOK_PATH)
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    changed_first_span = first_line.spans[0].model_copy(update={"text": "誤"})
    changed_line = first_line.model_copy(
        update={"spans": (changed_first_span, *first_line.spans[1:])}
    )
    changed_scene = first_scene.model_copy(
        update={"lines": (changed_line, *first_scene.lines[1:])}
    )
    changed_book = book.model_copy(
        update={"scenes": (changed_scene, *book.scenes[1:])}
    )
    assert book_semantic_sha256(changed_book) != EXPECTED_SHA256


def test_projection_covers_last_story_line_and_last_vocabulary_item() -> None:
    book = load_book(BOOK_PATH)
    last_scene = book.scenes[-1]
    last_line = last_scene.lines[-1]
    changed_line = last_line.model_copy(update={"translation_zh_tw": "不可接受的變更"})
    changed_scene = last_scene.model_copy(
        update={"lines": (*last_scene.lines[:-1], changed_line)}
    )
    changed_story = book.model_copy(
        update={"scenes": (*book.scenes[:-1], changed_scene)}
    )
    last_word = book.vocabulary[-1]
    changed_word = last_word.model_copy(update={"translation_zh_tw": "不可接受的變更"})
    changed_vocabulary = book.model_copy(
        update={"vocabulary": (*book.vocabulary[:-1], changed_word)}
    )
    assert book_semantic_sha256(changed_story) != EXPECTED_SHA256
    assert book_semantic_sha256(changed_vocabulary) != EXPECTED_SHA256
