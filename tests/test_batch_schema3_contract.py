from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from jgr.alignment import (
    compose_display_text,
    compose_reading,
    compose_romaji,
    compose_spoken_text,
)
from jgr.content_contract import book_semantic_sha256
from jgr.io import load_book

BATCH_ROOT = Path(__file__).resolve().parents[1] / "books/level-0a/batch-0001"

BOOK_CONTRACTS = {
    "0002-aoi-kasa": (17, 5, "7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113", "a51d79ba6226ad9ea258cdec7db2b8a2d28ad1d7f9d85bcc475f4a04fa9601a8"),
    "0003-eki-de": (16, 5, "971f2dd56c1c32e00c3b236a09024db96f544ee44db752ab6babeaf795e220f1", "d108cd79c8b473c3bd99c788bc0679f3469785f29c79fcaddb38befb3c235149"),
    "0004-coffee-o-kudasai": (16, 5, "e7e2870da7dda75cba6eb6bdff79157447ed4ebb13e71d7cd6fe95befec3af7f", "48a6441e5a4e032ff507fc53ff5d2282591f1babef102ba01722468913bac892"),
    "0005-neko-wa-doko": (17, 5, "eef9df728765bd605b5523ed4ff3c73cd61c82349d3fd2226b05c794c8356280", "0713cac30d1f5ae3f2becf7d568e4330462d50fcb770d381047bfc6c5c832a58"),
    "0006-super-de": (17, 5, "a450230cf21b0192c1c6f7acf8b315749cbdd17b9390de20a21a5d5439f2fadd", "406b0876a4e200f89c53fa0a1a0c8174fb74a293c60e9bf2958c86306ffc1bee"),
    "0007-kyou-wa-yasumi": (17, 5, "4d51e83972bc26c7f2b292347e0d41ba7c88b35c24b08162c4a6c79b3675d6c5", "e6d33070a13b84f3d86c465894d4cbb8bfa3b66be3cf3b276568c540dcafc6b8"),
    "0008-shashin-o-torimasu": (19, 5, "72ec7d96e0410d290c59ff3fb796251df8d52f6339e05d7db912be8a572a4a2b", "27c4e63dc217b5f8862e4d65ab7a266d263019133f7991a2c7867e506435a796"),
    "0009-sanji-ni-kimasu": (20, 5, "fd911ac352e264ec2abd08f60c8c5ab2860b07a5e09d451d06c3d83af8d52596", "40bb9d3f2fe38cd6f1b8b8b8ffc54c7e61727730ba83be5bfb669ccdbc6d42c8"),
    "0010-aoi-shiori": (19, 5, "803a0247551d36fab3cb8e76c699bcb6e75f62ee153ebcbbdf6f37463a1cf44d", "36e6ce0e8536ce728f3e4e4ff7cece4c019849c95e045f788dca4c36affdbc02"),
}


def test_schema_three_rollout_covers_books_0002_through_0010() -> None:
    discovered = {
        path.parent.name
        for path in BATCH_ROOT.glob("*/book.yaml")
        if "0002" <= path.parent.name[:4] <= "0010"
    }
    assert discovered == set(BOOK_CONTRACTS)


@pytest.mark.parametrize(("directory_name", "contract"), BOOK_CONTRACTS.items())
def test_schema_three_book_contract(
    directory_name: str,
    contract: tuple[int, int, str, str],
) -> None:
    line_count, vocabulary_count, semantic_sha256, manifest_sha256 = contract
    book_dir = BATCH_ROOT / directory_name
    book = load_book(book_dir / "book.yaml")
    lines = [line for scene in book.scenes for line in scene.lines]

    assert book.schema_version == 3
    assert len(book.scenes) == 8
    assert len(lines) == line_count
    assert len(book.vocabulary) == vocabulary_count
    assert book_semantic_sha256(book) == semantic_sha256
    assert hashlib.sha256((book_dir / "manifest.json").read_bytes()).hexdigest() == manifest_sha256

    for line in lines:
        assert line.spans
        assert compose_display_text(line.spans) == line.display_text
        assert compose_spoken_text(line.spans) == line.spoken
        assert compose_romaji(line.spans) == line.romaji
        assert not line.spans[-1].space_after
        assert all(
            span.romaji and not any(character.isspace() for character in span.romaji)
            for span in line.spans
        )

    for item in book.vocabulary:
        assert item.spans
        assert compose_display_text(item.spans) == item.surface
        assert compose_reading(item.spans) == item.reading
        assert compose_romaji(item.spans) == item.romaji
        assert not item.spans[-1].space_after
