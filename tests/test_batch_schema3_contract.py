from __future__ import annotations

import hashlib
import unicodedata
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
from jgr.validation import count_japanese_characters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BATCH_ROOT = PROJECT_ROOT / "books/level-0a/batch-0001"
BATCH_0002_ROOT = PROJECT_ROOT / "books/level-0a/batch-0002"
PATTERN_MAP = PROJECT_ROOT / "docs/content/batch-0002-pattern-map.md"
REGISTERED_SPEAKERS = {"narrator", "mina", "yuki", "ken", "mugi"}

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

BATCH_0002_DESIGN = {
    "0011-akai-post": {
        "id": "0011",
        "slug": "akai-post",
        "title": "あかい ポスト",
        "purpose": "Find a postbox and mail a letter",
        "grammar_ids": ("location", "existence", "masu-present"),
        "vocabulary": ("手紙", "郵便局", "道", "右", "入れます"),
    },
    "0012-pan-o-tsukurimasu": {
        "id": "0012",
        "slug": "pan-o-tsukurimasu",
        "title": "パンを つくります",
        "purpose": "Follow a short bread-making sequence",
        "grammar_ids": ("masu-present", "invitation", "polite-adjective-predicate"),
        "vocabulary": ("パン", "作ります", "塩", "水", "食べます"),
    },
    "0013-bus-wa-mada": {
        "id": "0013",
        "slug": "bus-wa-mada",
        "title": "バスは まだ？",
        "purpose": "Wait for and ask about a bus",
        "grammar_ids": ("question", "masu-negative", "masu-present"),
        "vocabulary": ("バス", "待ちます", "時計", "来ます", "乗ります"),
    },
    "0014-shizukana-toshokan": {
        "id": "0014",
        "slug": "shizukana-toshokan",
        "title": "しずかな としょかん",
        "purpose": "Find, choose, and borrow a book",
        "grammar_ids": ("location", "polite-adjective-predicate", "masu-present"),
        "vocabulary": ("図書館", "本", "静か", "選びます", "借ります"),
    },
    "0015-atsui-hi": {
        "id": "0015",
        "slug": "atsui-hi",
        "title": "あつい ひ",
        "purpose": "Respond to a hot day with visible choices",
        "grammar_ids": ("polite-adjective-predicate", "desire", "masu-negative"),
        "vocabulary": ("暑い", "水", "帽子", "木", "休みます"),
    },
    "0016-migi-desu-ka-hidari-desu-ka": {
        "id": "0016",
        "slug": "migi-desu-ka-hidari-desu-ka",
        "title": "みぎですか、ひだりですか",
        "purpose": "Ask for and follow simple walking directions",
        "grammar_ids": ("question", "location", "masu-present"),
        "vocabulary": ("右", "左", "道", "曲がります", "着きます"),
    },
    "0017-atarashii-kutsu": {
        "id": "0017",
        "slug": "atarashii-kutsu",
        "title": "あたらしい くつ",
        "purpose": "Try and choose a pair of shoes",
        "grammar_ids": ("question", "polite-adjective-predicate", "masu-present"),
        "vocabulary": ("靴", "新しい", "履きます", "歩きます", "買います"),
    },
    "0018-omoi-kaban": {
        "id": "0018",
        "slug": "omoi-kaban",
        "title": "おもい かばん",
        "purpose": "Notice that a bag is heavy and repack it",
        "grammar_ids": ("polite-adjective-predicate", "question", "masu-present"),
        "vocabulary": ("鞄", "重い", "本", "出します", "軽い"),
    },
    "0019-yoru-no-sanpo": {
        "id": "0019",
        "slug": "yoru-no-sanpo",
        "title": "よるの さんぽ",
        "purpose": "Observe visible features on an evening walk",
        "grammar_ids": ("existence", "polite-adjective-predicate", "masu-present"),
        "vocabulary": ("夜", "月", "星", "川", "歩きます"),
    },
    "0020-ocha-o-nomimashou": {
        "id": "0020",
        "slug": "ocha-o-nomimashou",
        "title": "おちゃを のみましょう",
        "purpose": "Invite friends to tea and close the batch warmly",
        "grammar_ids": ("invitation", "masu-present", "masu-past"),
        "vocabulary": ("お茶", "飲みます", "一緒", "温かい", "話しました"),
    },
}

BATCH_0002_CONTRACTS = {
    "0011-akai-post": (16, "a3ae70c4a3d3b5a91bfa0d4d16aafc5bab02317096fc17477fde09ee15995af9"),
    "0012-pan-o-tsukurimasu": (16, "dc4d82f045b352e4d0a5d0c226dfba51cf8598ff16da1903b49ed30c81151aaf"),
    "0013-bus-wa-mada": (17, "dc730b74936c4390e3368ed92c1a60019e6937629e38bced151d70477e928d3e"),
    "0014-shizukana-toshokan": (17, "fb5ee2fe4e0efe08d2a76919b60516fc19569f914789d7d13ed358ac96d1bd3e"),
    "0015-atsui-hi": (16, "9b96acb50ad74d3cb270869d5c7c71e829a5f9375d99a68b8ebac6721c93eb8f"),
    "0016-migi-desu-ka-hidari-desu-ka": (17, "ed7104cea6918f3c276fdc413567e495e8185a374338944830e6c86173b5d34f"),
    "0017-atarashii-kutsu": (18, "ec26482f2c65eb6fcb2b14b06c611eff51d804e94a42bf109d5d392056224ad8"),
    "0018-omoi-kaban": (16, "9437f9f0811b8400a6371adfd42e60338480f5a4912820b1ecec86eebb77b550"),
    "0019-yoru-no-sanpo": (18, "a8cc46a8f19106532eb3c9e6f346e8bdabc1449e93d1dc6c857160c5acb4c52e"),
    "0020-ocha-o-nomimashou": (16, "01500602ec25d3c74f3b3c91c9754eee7ca05b915352cda8cf1c15ea9ae447c2"),
}


def test_schema_three_rollout_covers_books_0002_through_0010() -> None:
    discovered = {
        path.parent.name
        for path in BATCH_ROOT.glob("*/book.yaml")
        if "0002" <= path.parent.name[:4] <= "0010"
    }
    assert discovered == set(BOOK_CONTRACTS)


def test_batch_0002_discovery_matches_approved_design() -> None:
    discovered = {path.parent.name for path in BATCH_0002_ROOT.glob("*/book.yaml")}
    expected = set(BATCH_0002_DESIGN)
    missing = sorted(expected - discovered)
    unexpected = sorted(discovered - expected)
    assert not missing and not unexpected, f"missing={missing}; unexpected={unexpected}"


def test_batch_0002_pattern_map_matches_approved_design() -> None:
    pattern_map = PATTERN_MAP.read_text(encoding="utf-8")
    for contract in BATCH_0002_DESIGN.values():
        grammar = ", ".join(f"`{grammar_id}`" for grammar_id in contract["grammar_ids"])
        vocabulary = "・".join(contract["vocabulary"])
        expected_row = (
            f"| `{contract['id']}` | `{contract['slug']}` | {contract['title']} | "
            f"{contract['purpose']} | {grammar} | {vocabulary} |"
        )
        assert expected_row in pattern_map


@pytest.mark.parametrize(("directory_name", "design"), BATCH_0002_DESIGN.items())
def test_batch_0002_book_invariants(
    directory_name: str,
    design: dict[str, object],
) -> None:
    book_path = BATCH_0002_ROOT / directory_name / "book.yaml"
    if not book_path.exists():
        pytest.skip("missing books are reported by the batch discovery contract")

    book = load_book(book_path)
    lines = [line for scene in book.scenes for line in scene.lines]
    scene_ids = {scene.id for scene in book.scenes}
    expected_line_count, expected_semantic_sha256 = BATCH_0002_CONTRACTS[directory_name]

    assert book.schema_version == 3
    assert book.id == design["id"]
    assert book.batch == "batch-0002"
    assert book.level == "0A"
    assert book.slug == design["slug"]
    assert book.title == design["title"]
    assert 8 <= len(book.scenes) <= 12
    assert len(lines) == expected_line_count
    assert 200 <= count_japanese_characters(book) <= 400
    assert book_semantic_sha256(book) == expected_semantic_sha256
    assert all(1 <= len(scene.lines) <= 3 for scene in book.scenes)
    assert set(book.speakers) <= REGISTERED_SPEAKERS
    assert {line.speaker for line in lines} <= set(book.speakers)
    assert len(book.vocabulary) == 5
    assert len({item.lemma for item in book.vocabulary}) == 5
    assert tuple(item.surface for item in book.vocabulary) == design["vocabulary"]
    assert all(item.scene_id in scene_ids for item in book.vocabulary)
    assert all(scene.visual_zh_tw.strip() for scene in book.scenes)
    assert all(scene.image_prompt_en.strip() for scene in book.scenes)
    assert all(scene.continuity.location.strip() for scene in book.scenes)
    assert all(scene.continuity.time.strip() for scene in book.scenes)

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


def _normalize_line(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return "".join(
        character
        for character in normalized
        if not character.isspace()
        and not unicodedata.category(character).startswith(("P", "Z"))
    )


def test_no_identical_normalized_three_line_window_across_books_0001_to_0020() -> None:
    windows: dict[tuple[str, str, str], str] = {}
    duplicates: list[tuple[str, str, tuple[str, str, str]]] = []

    for book_path in sorted((PROJECT_ROOT / "books/level-0a").glob("batch-*/*/book.yaml")):
        book = load_book(book_path)
        if not "0001" <= book.id <= "0020":
            continue
        normalized_lines = [
            _normalize_line(line.spoken)
            for scene in book.scenes
            for line in scene.lines
        ]
        for offset in range(len(normalized_lines) - 2):
            window = tuple(normalized_lines[offset : offset + 3])
            previous = windows.setdefault(window, book.id)
            if previous != book.id:
                duplicates.append((previous, book.id, window))

    assert duplicates == []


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
