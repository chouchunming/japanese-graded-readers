from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

import pytest
import yaml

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
BATCH_0002_REPORT_ROOT = PROJECT_ROOT / "reports/batch-0002"
PATTERN_MAP = PROJECT_ROOT / "docs/content/batch-0002-pattern-map.md"
REGISTERED_SPEAKERS = {"narrator", "mina", "yuki", "ken", "mugi"}

BOOK_CONTRACTS = {
    "0002-aoi-kasa": (
        17,
        5,
        "7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113",
        "a51d79ba6226ad9ea258cdec7db2b8a2d28ad1d7f9d85bcc475f4a04fa9601a8",
    ),
    "0003-eki-de": (
        16,
        5,
        "971f2dd56c1c32e00c3b236a09024db96f544ee44db752ab6babeaf795e220f1",
        "d108cd79c8b473c3bd99c788bc0679f3469785f29c79fcaddb38befb3c235149",
    ),
    "0004-coffee-o-kudasai": (
        16,
        5,
        "e7e2870da7dda75cba6eb6bdff79157447ed4ebb13e71d7cd6fe95befec3af7f",
        "48a6441e5a4e032ff507fc53ff5d2282591f1babef102ba01722468913bac892",
    ),
    "0005-neko-wa-doko": (
        17,
        5,
        "eef9df728765bd605b5523ed4ff3c73cd61c82349d3fd2226b05c794c8356280",
        "0713cac30d1f5ae3f2becf7d568e4330462d50fcb770d381047bfc6c5c832a58",
    ),
    "0006-super-de": (
        17,
        5,
        "a450230cf21b0192c1c6f7acf8b315749cbdd17b9390de20a21a5d5439f2fadd",
        "406b0876a4e200f89c53fa0a1a0c8174fb74a293c60e9bf2958c86306ffc1bee",
    ),
    "0007-kyou-wa-yasumi": (
        17,
        5,
        "4d51e83972bc26c7f2b292347e0d41ba7c88b35c24b08162c4a6c79b3675d6c5",
        "e6d33070a13b84f3d86c465894d4cbb8bfa3b66be3cf3b276568c540dcafc6b8",
    ),
    "0008-shashin-o-torimasu": (
        19,
        5,
        "72ec7d96e0410d290c59ff3fb796251df8d52f6339e05d7db912be8a572a4a2b",
        "27c4e63dc217b5f8862e4d65ab7a266d263019133f7991a2c7867e506435a796",
    ),
    "0009-sanji-ni-kimasu": (
        20,
        5,
        "fd911ac352e264ec2abd08f60c8c5ab2860b07a5e09d451d06c3d83af8d52596",
        "40bb9d3f2fe38cd6f1b8b8b8ffc54c7e61727730ba83be5bfb669ccdbc6d42c8",
    ),
    "0010-aoi-shiori": (
        19,
        5,
        "803a0247551d36fab3cb8e76c699bcb6e75f62ee153ebcbbdf6f37463a1cf44d",
        "36e6ce0e8536ce728f3e4e4ff7cece4c019849c95e045f788dca4c36affdbc02",
    ),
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
    "0011-akai-post": (16, "55b49dd336528aee7b1770496f1c6917ca7d3379046fb0e391a1639c51268da4"),
    "0012-pan-o-tsukurimasu": (
        16,
        "f212fa6da0397e9c88384ef9f8ce09abe92e4849325fcbe79bea470d2a7539fd",
    ),
    "0013-bus-wa-mada": (17, "ced4b4bb583befaa897ce95fcf0eb47744929dccf0396a0747ec17f772a4804d"),
    "0014-shizukana-toshokan": (
        17,
        "58481ea57720f20b145cf6f2df7d10a9b490947d089d025fec7bdbbc50859fab",
    ),
    "0015-atsui-hi": (16, "631cdd243da2d34e70b50ac579e8c168ada56a67529ca7f1155631ccfa97cbde"),
    "0016-migi-desu-ka-hidari-desu-ka": (
        17,
        "51dab44e9f94a031e559f92288c771f28440a0b3761143b04daabd9d649a1ffb",
    ),
    "0017-atarashii-kutsu": (
        18,
        "17900af7669ba6846609e73fa2026514597bfa78c46c5ebb85a41dd9a34ba858",
    ),
    "0018-omoi-kaban": (16, "7ddaf2e66aefddf529e14a094534f2281450fd6e56aeb37a657a2e5ce6251b00"),
    "0019-yoru-no-sanpo": (18, "f9de82189b305d536d7942f4c0ab6965f3a3a2ce4d39faaeffae40a24ca6db0f"),
    "0020-ocha-o-nomimashou": (
        16,
        "271aae4b0a84798d80e45a850cc1d04070d1114b59b16e1a468cfc09079c922a",
    ),
}

BATCH_0002_MANIFEST_SHA256 = {
    "0011-akai-post": "36b5188f1ff931a34913a0d277071f82f2956cb0f0f65b2f4ab7f24884b56e1a",
    "0012-pan-o-tsukurimasu": "4deb335710f3b179bf607a6808c4210c5dd1cc48417fc607a5b5208af439f981",
    "0013-bus-wa-mada": "25104bf6e22a49c937f234a07c2f57bf06dc2c9f2515b56a3fa685e113f40424",
    "0014-shizukana-toshokan": "5e7518e2aec7180129fce4a42d9bd108bbb85f7b25c486406e894f3177ba18e1",
    "0015-atsui-hi": "fdfe9e713d393de9c91693f285b0da28b2fc0a6b1434b509979bc9868c3a9f46",
    "0016-migi-desu-ka-hidari-desu-ka": "9f9d0a7e070582b594084022f985a8393fedd21aa477ad8560192f9f5535512d",
    "0017-atarashii-kutsu": "fa05fb3f6c0ad2f764e5d31364226ab96665016607a29cba85df7c5cbd22f674",
    "0018-omoi-kaban": "eafecf6a079c9364c23640051ff19f3b23e1b0734e28193bd61fac843884fedc",
    "0019-yoru-no-sanpo": "8c7f87f49cbe35b4d17b2be38ff76d11f0ff144571c53530f23456dd6f4c2554",
    "0020-ocha-o-nomimashou": "3647d3fd688beae5305551cc239a5bc45b7048a88cf1ad2730c8d7ddda2c0c8d",
}

BATCH_0002_PUBLISHED_MANIFEST_SHA256 = {
    "0011-akai-post": "77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b",
    "0012-pan-o-tsukurimasu": "8df9456647f46e767924575f6939649a4d4632293c08b3c2e3f48609241f276d",
    "0013-bus-wa-mada": "afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5",
    "0014-shizukana-toshokan": "1d0ec9b9b70d4f88fa00b4749b38856df7a6d08e8f72579ac54e6991abcb5c1d",
    "0015-atsui-hi": "b1f9b493b6410ccb0b6e46aa849c6e452c4e0b4d34390a4faea5a4561f36bf20",
    "0016-migi-desu-ka-hidari-desu-ka": "698aa3657784a6332547a1935fed3c4c657894e0cac73d0543b9f569ee170ae7",
    "0017-atarashii-kutsu": "2bdb63fe8869033bb378a32d51c8e46e8b60ac97f6baf76e11d9aaa2ca09eb53",
    "0018-omoi-kaban": "0e4ba887272c5e514fee4bf728f7db72b6dc5387dc7545b55616fc7142d28c50",
    "0019-yoru-no-sanpo": "94363570990765a733eccffaae95b5b81d15c88e9bd966b3e40f358d4728a3bb",
    "0020-ocha-o-nomimashou": "c488e4a141a2b7913bdb15c5ac238859a259cbb75e702329949c1a5ca2e3769d",
}

BATCH_0002_FINAL_QC_MANIFEST_SHA256: dict[str, str] = {}

BATCH_0002_PUBLISHED_MANIFEST_VERSION_OVERRIDES = {
    "0011-akai-post": "v9",
    "0013-bus-wa-mada": "v9",
}

BATCH_0002_GRAMMAR_WITNESSES = {
    "0011-akai-post": (
        ("location", "s08-l02", r"赤いポストは道の右にあります。"),
        ("existence", "s04-l01", r"道の右に赤いポストがあります。"),
        ("masu-present", "s06-l01", r"ミナは手紙をポストに入れます。"),
    ),
    "0012-pan-o-tsukurimasu": (
        ("masu-present", "s01-l02", r"ミナは温かいパンを作ります。"),
        ("invitation", "s07-l01", r"ユキさん、一緒に食べましょう。"),
        ("polite-adjective-predicate", "s07-l02", r"パンは温かいです。"),
    ),
    "0013-bus-wa-mada": (
        ("question", "s04-l01", r"ユキさん、バスはもうすぐ来ますか。"),
        ("masu-negative", "s03-l02", r"でも、バスはまだ来ません。"),
        ("masu-present", "s08-l02", r"ミナとユキは青いバスに乗ります。"),
    ),
    "0014-shizukana-toshokan": (
        ("location", "s02-l01", r"本は窓の近くの棚にあります。"),
        ("polite-adjective-predicate", "s06-l01", r"図書館は静かです。"),
        ("masu-present", "s07-l01", r"ミナは青い本を借ります。"),
    ),
    "0015-atsui-hi": (
        ("polite-adjective-predicate", "s04-l01", r"日陰は少し涼しいです。"),
        ("desire", "s02-l01", r"暑いです。水を飲みたいです。"),
        ("masu-negative", "s07-l02", r"いいえ、今日は走りません。"),
    ),
    "0016-migi-desu-ka-hidari-desu-ka": (
        ("question", "s02-l01", r"すみません。右ですか、左ですか。"),
        ("location", "s04-l01", r"小さい店は道の左にあります。"),
        ("masu-present", "s03-l01", r"ミナは一つ目の道を右に曲がります。"),
    ),
    "0017-atarashii-kutsu": (
        ("question", "s02-l02", r"どちらの靴がいいですか。"),
        ("polite-adjective-predicate", "s04-l01", r"この靴は小さいです。"),
        ("masu-present", "s08-l01", r"ミナは黒い靴を買います。"),
    ),
    "0018-omoi-kaban": (
        ("polite-adjective-predicate", "s01-l02", r"この鞄はとても重いです。"),
        ("question", "s03-l01", r"何が重いですか。"),
        ("masu-present", "s04-l01", r"ミナは本を一冊出します。"),
    ),
    "0019-yoru-no-sanpo": (
        ("existence", "s02-l01", r"空に大きい月があります。"),
        ("polite-adjective-predicate", "s02-l02", r"今日の月は明るいです。"),
        ("masu-present", "s04-l01", r"ミナとムギは川へ歩きます。"),
    ),
    "0020-ocha-o-nomimashou": (
        ("invitation", "s02-l01", r"ユキさん、ケンさん、一緒にお茶を飲みましょう。"),
        ("masu-present", "s06-l01", r"三人は一緒にお茶を飲みます。"),
        ("masu-past", "s07-l01", r"三人は今日のことを話しました。"),
    ),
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


@pytest.mark.parametrize(("directory_name", "manifest_sha256"), BATCH_0002_MANIFEST_SHA256.items())
def test_batch_0002_assets_ready_manifest_hashes_are_locked(
    directory_name: str,
    manifest_sha256: str,
) -> None:
    manifest_path = BATCH_0002_ROOT / directory_name / "manifest.json"

    assert manifest_path.is_file()
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == manifest_sha256


@pytest.mark.parametrize(
    ("directory_name", "manifest_sha256"), BATCH_0002_PUBLISHED_MANIFEST_SHA256.items()
)
def test_batch_0002_published_manifest_hashes_are_locked(
    directory_name: str,
    manifest_sha256: str,
) -> None:
    artifact_version = BATCH_0002_PUBLISHED_MANIFEST_VERSION_OVERRIDES.get(directory_name, "v8")
    manifest_path = BATCH_0002_ROOT / directory_name / f"manifest-{artifact_version}.json"

    assert manifest_path.is_file()
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == manifest_sha256


def test_batch_0002_catalog_tracks_locked_current_manifests() -> None:
    catalog = yaml.safe_load((PROJECT_ROOT / "catalog/books.yaml").read_text())
    entries = {entry["id"]: entry for entry in catalog["books"] if entry["batch"] == "batch-0002"}

    assert set(entries) == {f"{book_id:04}" for book_id in range(11, 21)}
    for directory_name, predecessor_sha256 in BATCH_0002_MANIFEST_SHA256.items():
        book_id = directory_name[:4]
        entry = entries[book_id]
        expected_book_dir = f"books/level-0a/batch-0002/{directory_name}"

        assert entry["book_dir"] == expected_book_dir
        if directory_name in BATCH_0002_PUBLISHED_MANIFEST_SHA256:
            artifact_version = BATCH_0002_PUBLISHED_MANIFEST_VERSION_OVERRIDES.get(
                directory_name, "v8"
            )
            assert entry["state"] == "youtube_public"
            assert entry["manifest"] == (f"{expected_book_dir}/manifest-{artifact_version}.json")
            assert entry["manifest_sha256"] == BATCH_0002_PUBLISHED_MANIFEST_SHA256[directory_name]
        elif directory_name in BATCH_0002_FINAL_QC_MANIFEST_SHA256:
            assert entry["state"] == "final_qc_passed"
            assert entry["manifest"] == f"{expected_book_dir}/manifest-v8.json"
            assert entry["manifest_sha256"] == BATCH_0002_FINAL_QC_MANIFEST_SHA256[directory_name]
        else:
            assert entry["state"] == "assets_ready"
            assert entry["manifest"] == f"{expected_book_dir}/manifest.json"
            assert entry["manifest_sha256"] == predecessor_sha256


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
def test_batch_0002_required_grammar_has_canonical_line_witnesses(
    directory_name: str,
    design: dict[str, object],
) -> None:
    book = load_book(BATCH_0002_ROOT / directory_name / "book.yaml")
    lines_by_id = {line.id: line for scene in book.scenes for line in scene.lines}
    witnesses = BATCH_0002_GRAMMAR_WITNESSES[directory_name]

    assert tuple(grammar_id for grammar_id, _, _ in witnesses) == design["grammar_ids"]
    for grammar_id, line_id, japanese_pattern in witnesses:
        line = lines_by_id[line_id]
        assert re.fullmatch(japanese_pattern, line.display_text), (
            f"{book.id} {grammar_id} witness {line_id} no longer matches "
            f"{japanese_pattern!r}: {line.display_text!r}"
        )


def test_batch_0002_tea_staging_keeps_tray_teapot_and_pouring_coherent() -> None:
    book = load_book(BATCH_0002_ROOT / "0020-ocha-o-nomimashou/book.yaml")
    scenes_by_id = {scene.id: scene for scene in book.scenes}
    lines_by_id = {line.id: line for scene in book.scenes for line in scene.lines}
    exceptions = {
        exception.lemma: exception.supporting_scene_ids for exception in book.lexical_exceptions
    }

    assert lines_by_id["s01-l02"].display_text == "お茶と急須とお湯をお盆に置きます。"
    assert lines_by_id["s01-l02"].translation_zh_tw == "她把茶葉、茶壺和熱水放到托盤上。"
    assert lines_by_id["s05-l01"].display_text == "お茶を三つのコップに注ぎます。"
    assert "托盤" in scenes_by_id["s01"].visual_zh_tw
    assert "teapot" in scenes_by_id["s01"].image_prompt_en
    assert "tray" in scenes_by_id["s01"].image_prompt_en
    assert "s01" in exceptions["急須"]
    assert "s01" in exceptions["お盆"]


def test_batch_0002_reports_do_not_contain_known_zh_tw_typo() -> None:
    report = (BATCH_0002_REPORT_ROOT / "0016-content-review.md").read_text(encoding="utf-8")

    assert "陬述" not in report
    assert "敘述" in report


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
        if not character.isspace() and not unicodedata.category(character).startswith(("P", "Z"))
    )


def test_no_identical_normalized_three_line_window_across_books_0001_to_0020() -> None:
    windows: dict[tuple[str, str, str], str] = {}
    duplicates: list[tuple[str, str, tuple[str, str, str]]] = []

    for book_path in sorted((PROJECT_ROOT / "books/level-0a").glob("batch-*/*/book.yaml")):
        book = load_book(book_path)
        if not "0001" <= book.id <= "0020":
            continue
        normalized_lines = [
            _normalize_line(line.spoken) for scene in book.scenes for line in scene.lines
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
