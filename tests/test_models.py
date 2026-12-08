from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

import pytest
import yaml
from pydantic import ValidationError

from jgr.alignment import compose_romaji, compose_spoken_text, word_groups
from jgr.io import check_schemas, dump_stable_json, export_schemas, load_book, write_stable_json
from jgr.manifest import sha256_file
from jgr.models import BookSpec, BuildManifest, BuildState, Catalog, CatalogEntry, RubySpan

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOOK_0001_DIR = PROJECT_ROOT / "books" / "level-0a" / "batch-0001" / "0001-asa-desu"

BOOK_0001_LINE_ROMAJI = {
    "s01-l01": "asa desu. ima wa shichiji desu. tokei o mite, Mina wa me o akemasu.",
    "s01-l02": "ohayō. kyō mo ii asa desu.",
    "s02-l01": "Mina wa beddo kara okimasu. kyō mo shigoto ga arimasu.",
    "s02-l02": "mizu mo nomimasu. kyō mo hayaku okimashita.",
    "s03-l01": "kāten to mado o akemasu. sora wa aoi desu. ii tenki desu.",
    "s03-l02": "aoi sora ga suki desu.",
    "s04-l01": "kao o araimasu. shiroi shatsu o kimasu.",
    "s04-l02": "Mina wa genki desu.",
    "s05-l01": "daidokoro de pan o tabemasu. atatakai kōhī mo nomimasu.",
    "s05-l02": "oishii desu.",
    "s06-l01": "okane to denwa to kagi o mochimasu.",
    "s06-l02": "arimasu. daijōbu desu. kaban o mochimasu.",
    "s07-l01": "Mina wa genkan de kutsu o hakimasu. doa o shimemasu.",
    "s07-l02": "ittekimasu. kyō mo ikimasu.",
    "s08-l01": "akarui michi o yukkuri arukimasu. atarashii hi ga hajimarimasu.",
    "s08-l02": "kyō mo genki ni ikimasu.",
}

BOOK_0001_WORDS = {
    "s01-l01": (
        "朝",
        "です。",
        "今",
        "は",
        "七時",
        "です。",
        "時計",
        "を",
        "見て、",
        "ミナ",
        "は",
        "目",
        "を",
        "開けます。",
    ),
    "s01-l02": ("おはよう。", "今日", "も", "いい", "朝", "です。"),
    "s02-l01": (
        "ミナ",
        "は",
        "ベッド",
        "から",
        "起きます。",
        "今日",
        "も",
        "仕事",
        "が",
        "あります。",
    ),
    "s02-l02": ("水", "も", "飲みます。", "今日", "も", "早く", "起きました。"),
    "s03-l01": (
        "カーテン",
        "と",
        "窓",
        "を",
        "開けます。",
        "空",
        "は",
        "青い",
        "です。",
        "いい",
        "天気",
        "です。",
    ),
    "s03-l02": ("青い", "空", "が", "好き", "です。"),
    "s04-l01": ("顔", "を", "洗います。", "白い", "シャツ", "を", "着ます。"),
    "s04-l02": ("ミナ", "は", "元気", "です。"),
    "s05-l01": (
        "台所",
        "で",
        "パン",
        "を",
        "食べます。",
        "あたたかい",
        "コーヒー",
        "も",
        "飲みます。",
    ),
    "s05-l02": ("おいしい", "です。"),
    "s06-l01": ("お金", "と", "電話", "と", "鍵", "を", "持ちます。"),
    "s06-l02": ("あります。", "大丈夫", "です。", "鞄", "を", "持ちます。"),
    "s07-l01": ("ミナ", "は", "玄関", "で", "靴", "を", "履きます。", "ドア", "を", "閉めます。"),
    "s07-l02": ("いってきます。", "今日", "も", "行きます。"),
    "s08-l01": (
        "明るい",
        "道",
        "を",
        "ゆっくり",
        "歩きます。",
        "新しい",
        "日",
        "が",
        "始まります。",
    ),
    "s08-l02": ("今日", "も", "元気", "に", "行きます。"),
}

BOOK_0001_VOCABULARY_UNITS = {
    "時計": (("時", "と", "to"), ("計", "けい", "kei")),
    "起きます": (("起", "お", "o"), ("き", None, "ki"), ("ま", None, "ma"), ("す", None, "su")),
    "空": (("空", "そら", "sora"),),
    "飲みます": (("飲", "の", "no"), ("み", None, "mi"), ("ま", None, "ma"), ("す", None, "su")),
    "鍵": (("鍵", "かぎ", "kagi"),),
}

VALID_BOOK: dict[str, Any] = {
    "schema_version": 1,
    "id": "0001",
    "batch": "batch-0001",
    "level": "0A",
    "slug": "asa-desu",
    "title": "あさです",
    "summary_zh_tw": "早晨的日常。",
    "speakers": ["narrator", "mina"],
    "scenes": [
        {
            "id": "s01",
            "image": "assets/scenes/s01.webp",
            "visual_zh_tw": "清晨房間裡的鬧鐘。",
            "lines": [
                {
                    "id": "s01-l01",
                    "speaker": "narrator",
                    "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です"}],
                    "spoken": "あさです。",
                    "translation_zh_tw": "早上了。",
                }
            ],
        }
    ],
}

VALID_V2_BOOK = deepcopy(VALID_BOOK)
VALID_V2_BOOK.update(
    schema_version=2,
    vocabulary=[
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
            "surface": "見ます",
            "reading": "みます",
            "romaji": "mimasu",
            "lemma": "見る",
            "translation_zh_tw": "看",
            "scene_id": "s01",
        },
        {
            "surface": "目",
            "reading": "め",
            "romaji": "me",
            "lemma": "目",
            "translation_zh_tw": "眼睛",
            "scene_id": "s01",
        },
    ],
)
VALID_V2_BOOK["scenes"][0]["lines"][0]["romaji"] = "asa desu."

VALID_V3_BOOK = deepcopy(VALID_V2_BOOK)
VALID_V3_BOOK["schema_version"] = 3
VALID_V3_BOOK["scenes"][0]["lines"][0].update(
    spans=[
        {"text": "朝", "reading": "あさ", "romaji": "asa", "space_after": True},
        {"text": "で", "romaji": "de"},
        {"text": "す。", "romaji": "su."},
    ],
    spoken="あさです。",
    romaji="asa desu.",
)
VALID_V3_BOOK["vocabulary"][0]["spans"] = [
    {"text": "時", "reading": "と", "romaji": "to"},
    {"text": "計", "reading": "けい", "romaji": "kei"},
]
for item in VALID_V3_BOOK["vocabulary"][1:]:
    item["spans"] = [
        {"text": item["surface"], "reading": item["reading"], "romaji": item["romaji"]}
    ]

CATALOG_PROJECTION_FIELDS = (
    "id",
    "batch",
    "level",
    "slug",
    "title",
    "state",
    "manifest",
    "manifest_sha256",
)

LIBRARY_CATALOG_PROJECTION = (
    (
        "0001",
        "batch-0001",
        "0A",
        "asa-desu",
        "あさです",
        "youtube_public",
        "books/level-0a/batch-0001/0001-asa-desu/manifest-v9.json",
        "7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9",
    ),
    (
        "0002",
        "batch-0001",
        "0A",
        "aoi-kasa",
        "あおい かさ",
        "final_qc_passed",
        "books/level-0a/batch-0001/0002-aoi-kasa/manifest-v8.json",
        "5bde97ebdc319da80f226759d65971e564388ceaaf1ca4f0fb70c2f5cae99736",
    ),
    (
        "0003",
        "batch-0001",
        "0A",
        "eki-de",
        "えきで",
        "final_qc_passed",
        "books/level-0a/batch-0001/0003-eki-de/manifest-v8.json",
        "4393a51b0d8c0d4e5109b8af262c793e2cefdacb4da6f8edc64a23384b40f641",
    ),
    (
        "0004",
        "batch-0001",
        "0A",
        "coffee-o-kudasai",
        "コーヒーを ください",
        "final_qc_passed",
        "books/level-0a/batch-0001/0004-coffee-o-kudasai/manifest-v8.json",
        "61464224aa50eb3f519b91e2351070708ee234106dd3e45a08461b9d72d55fd0",
    ),
    (
        "0005",
        "batch-0001",
        "0A",
        "neko-wa-doko",
        "ねこは どこ？",
        "final_qc_passed",
        "books/level-0a/batch-0001/0005-neko-wa-doko/manifest-v8.json",
        "9c4c15dee6cddab5fafd612e026310cd2de0e926ac6258880caf2c515b5151f2",
    ),
    (
        "0006",
        "batch-0001",
        "0A",
        "super-de",
        "スーパーで",
        "final_qc_passed",
        "books/level-0a/batch-0001/0006-super-de/manifest-v8.json",
        "500772bc269214b25c64200c65ea3c11ffb71be41cf9c687b86510f8e53f0afc",
    ),
    (
        "0007",
        "batch-0001",
        "0A",
        "kyou-wa-yasumi",
        "きょうは やすみ",
        "final_qc_passed",
        "books/level-0a/batch-0001/0007-kyou-wa-yasumi/manifest-v8.json",
        "4876faa6bea4b590e225dda962f2513e32ed911d7c9ca4ee26dc4f9a2743ec05",
    ),
    (
        "0008",
        "batch-0001",
        "0A",
        "shashin-o-torimasu",
        "しゃしんを とります",
        "final_qc_passed",
        "books/level-0a/batch-0001/0008-shashin-o-torimasu/manifest-v8.json",
        "827f23e2c5d11d9d1b8ea23219c974b8cd0f77af38af9b260f7a588623e6ec0f",
    ),
    (
        "0009",
        "batch-0001",
        "0A",
        "sanji-ni-kimasu",
        "さんじに きます",
        "final_qc_passed",
        "books/level-0a/batch-0001/0009-sanji-ni-kimasu/manifest-v8.json",
        "849176867e11b6d34e6192ebe5fc68dcf2fdcbc6e79628655e5e5ab2af88d8f2",
    ),
    (
        "0010",
        "batch-0001",
        "0A",
        "aoi-shiori",
        "あおい しおり",
        "final_qc_passed",
        "books/level-0a/batch-0001/0010-aoi-shiori/manifest-v8.json",
        "043161cfefb1959b67965b11120834db36ad5ba26d22345b3400216b1cd2cf28",
    ),
    (
        "0011",
        "batch-0002",
        "0A",
        "akai-post",
        "あかい ポスト",
        "youtube_public",
        "books/level-0a/batch-0002/0011-akai-post/manifest-v9.json",
        "77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b",
    ),
    (
        "0012",
        "batch-0002",
        "0A",
        "pan-o-tsukurimasu",
        "パンを つくります",
        "youtube_public",
        "books/level-0a/batch-0002/0012-pan-o-tsukurimasu/manifest-v8.json",
        "8df9456647f46e767924575f6939649a4d4632293c08b3c2e3f48609241f276d",
    ),
    (
        "0013",
        "batch-0002",
        "0A",
        "bus-wa-mada",
        "バスは まだ？",
        "youtube_public",
        "books/level-0a/batch-0002/0013-bus-wa-mada/manifest-v9.json",
        "afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5",
    ),
    (
        "0014",
        "batch-0002",
        "0A",
        "shizukana-toshokan",
        "しずかな としょかん",
        "youtube_public",
        "books/level-0a/batch-0002/0014-shizukana-toshokan/manifest-v8.json",
        "1d0ec9b9b70d4f88fa00b4749b38856df7a6d08e8f72579ac54e6991abcb5c1d",
    ),
    (
        "0015",
        "batch-0002",
        "0A",
        "atsui-hi",
        "あつい ひ",
        "youtube_public",
        "books/level-0a/batch-0002/0015-atsui-hi/manifest-v8.json",
        "b1f9b493b6410ccb0b6e46aa849c6e452c4e0b4d34390a4faea5a4561f36bf20",
    ),
    (
        "0016",
        "batch-0002",
        "0A",
        "migi-desu-ka-hidari-desu-ka",
        "みぎですか、ひだりですか",
        "youtube_public",
        "books/level-0a/batch-0002/0016-migi-desu-ka-hidari-desu-ka/manifest-v8.json",
        "698aa3657784a6332547a1935fed3c4c657894e0cac73d0543b9f569ee170ae7",
    ),
    (
        "0017",
        "batch-0002",
        "0A",
        "atarashii-kutsu",
        "あたらしい くつ",
        "youtube_public",
        "books/level-0a/batch-0002/0017-atarashii-kutsu/manifest-v8.json",
        "2bdb63fe8869033bb378a32d51c8e46e8b60ac97f6baf76e11d9aaa2ca09eb53",
    ),
    (
        "0018",
        "batch-0002",
        "0A",
        "omoi-kaban",
        "おもい かばん",
        "youtube_public",
        "books/level-0a/batch-0002/0018-omoi-kaban/manifest-v8.json",
        "0e4ba887272c5e514fee4bf728f7db72b6dc5387dc7545b55616fc7142d28c50",
    ),
    (
        "0019",
        "batch-0002",
        "0A",
        "yoru-no-sanpo",
        "よるの さんぽ",
        "youtube_public",
        "books/level-0a/batch-0002/0019-yoru-no-sanpo/manifest-v8.json",
        "94363570990765a733eccffaae95b5b81d15c88e9bd966b3e40f358d4728a3bb",
    ),
    (
        "0020",
        "batch-0002",
        "0A",
        "ocha-o-nomimashou",
        "おちゃを のみましょう",
        "youtube_public",
        "books/level-0a/batch-0002/0020-ocha-o-nomimashou/manifest-v8.json",
        "c488e4a141a2b7913bdb15c5ac238859a259cbb75e702329949c1a5ca2e3769d",
    ),
    (
        "0021",
        "batch-0003",
        "0A",
        "koppu-ga-arimasu",
        "コップが あります",
        "youtube_public",
        "books/level-0a/batch-0003/0021-koppu-ga-arimasu/manifest-v8.json",
        "de54454c48ebb2469602800bf6752065c463ec3a8b397e65de77cea998b48283",
    ),
    (
        "0022",
        "batch-0003",
        "0A",
        "ringo-mo-arimasu",
        "りんごも あります",
        "youtube_public",
        "books/level-0a/batch-0003/0022-ringo-mo-arimasu/manifest-v8.json",
        "9d54c7e11331e0c1bc6142d5cf2fea9ab9562b3fc7a2782bd99ad986b1c62858",
    ),
    (
        "0023",
        "batch-0003",
        "0A",
        "supuun-wa-doko",
        "スプーンは どこ？",
        "youtube_public",
        "books/level-0a/batch-0003/0023-supuun-wa-doko/manifest-v8.json",
        "da60ebbf2555823667bda410cca3431acc04ebb0b554e33ace035949818b6e93",
    ),
    (
        "0024",
        "batch-0003",
        "0A",
        "yasai-o-araimasu",
        "やさいを あらいます",
        "youtube_public",
        "books/level-0a/batch-0003/0024-yasai-o-araimasu/manifest-v8.json",
        "5dac6920309fe8ac45662023158de52ee54b8a44a9898bc79bf86a74d313635c",
    ),
    (
        "0025",
        "batch-0003",
        "0A",
        "pan-o-erabimasu",
        "パンを えらびます",
        "youtube_public",
        "books/level-0a/batch-0003/0025-pan-o-erabimasu/manifest-v8.json",
        "2a80c596302da189571315d7fc31d405852ca6f9efac5ebc5a7a55e8dfcc2ea1",
    ),
    (
        "0026",
        "batch-0003",
        "0A",
        "kotori-no-asa",
        "ことりの あさ",
        "final_qc_passed",
        "books/level-0a/batch-0003/0026-kotori-no-asa/manifest-v8.json",
        "910f1fdd1d26cae084d806d04bbfbf6548edb979edc781b3b6d871292ad4cd0c",
    ),
    (
        "0027",
        "batch-0003",
        "0A",
        "kouen-e-ikimashou",
        "こうえんへ いきましょう",
        "final_qc_passed",
        "books/level-0a/batch-0003/0027-kouen-e-ikimashou/manifest-v8.json",
        "3873b9006c441145d3a292f6b834ce8066ec0c4b6da142caf5290bdbb1550419",
    ),
    (
        "0028",
        "batch-0003",
        "0A",
        "basutei-e-ikimashou",
        "バスていへ いきましょう",
        "final_qc_passed",
        "books/level-0a/batch-0003/0028-basutei-e-ikimashou/manifest-v8.json",
        "bff811704e1d698d420de159451e52ccc24393f541790e73540f37fa9e68e4e6",
    ),
    (
        "0029",
        "batch-0003",
        "0A",
        "kaban-o-mochimashou",
        "かばんを もちましょう",
        "final_qc_passed",
        "books/level-0a/batch-0003/0029-kaban-o-mochimashou/manifest-v8.json",
        "8fd93b6123e4645d16fc54e0a1eb175e61cab99b467f7fc5ff6a17243fcdcb23",
    ),
    (
        "0030",
        "batch-0003",
        "0A",
        "ame-no-okurimono",
        "あめの おくりもの",
        "final_qc_passed",
        "books/level-0a/batch-0003/0030-ame-no-okurimono/manifest-v8.json",
        "a72de0c383c2ac7d9834f6ef8a55bd6b69760cc2cb0cc23584c8d4518b65febb",
    ),
)

VALID_SCHEMA_TWO_CATALOG: dict[str, Any] = {
    "schema_version": 2,
    "books": [
        {
            "id": "0099",
            "batch": "batch-0099",
            "level": "0A",
            "slug": "schema-two-fixture",
            "title": "スキーマ2",
            "state": "youtube_public",
            "book_dir": "books/level-0a/batch-0099/0099-schema-two-fixture",
            "manifest": ("books/level-0a/batch-0099/0099-schema-two-fixture/manifest-v1.json"),
            "manifest_sha256": "a" * 64,
        }
    ],
}

VALID_SCHEMA_TWO_CATALOG_PROJECTION = (
    (
        "0099",
        "batch-0099",
        "0A",
        "schema-two-fixture",
        "スキーマ2",
        "youtube_public",
        "books/level-0a/batch-0099/0099-schema-two-fixture/manifest-v1.json",
        "a" * 64,
    ),
)


def _catalog_projection(value: dict[str, Any]) -> tuple[tuple[Any, ...], ...]:
    return tuple(
        tuple(entry.get(field) for field in CATALOG_PROJECTION_FIELDS) for entry in value["books"]
    )


def _assert_catalog_projection(
    value: dict[str, Any], expected: tuple[tuple[Any, ...], ...]
) -> None:
    assert value.get("schema_version") == 2
    assert _catalog_projection(value) == expected


def test_valid_book_exposes_display_text() -> None:
    book = BookSpec.model_validate(VALID_BOOK)

    assert book.scenes[0].lines[0].display_text == "朝です"
    assert book.scenes[0].continuity.character_details == ()


def test_schema_two_book_exposes_reviewed_romaji_and_vocabulary() -> None:
    book = BookSpec.model_validate(VALID_V2_BOOK)
    assert book.scenes[0].lines[0].romaji == "asa desu."
    assert book.vocabulary[0].lemma == "時計"
    assert book.vocabulary[0].scene_id == "s01"


def test_schema_three_alignment_units_compose_canonical_text() -> None:
    book = BookSpec.model_validate(VALID_V3_BOOK)
    line = book.scenes[0].lines[0]

    assert compose_romaji(line.spans) == "asa desu."
    assert word_groups(line.spans) == (line.spans[:1], line.spans[1:])


def test_irregular_compound_is_one_valid_alignment_unit() -> None:
    span = RubySpan(text="今日", reading="きょう", romaji="kyō")
    assert compose_spoken_text((span,)) == "きょう"
    assert compose_romaji((span,)) == "kyō"


def test_book_0001_uses_reviewed_schema_three_alignment() -> None:
    book = load_book(BOOK_0001_DIR / "book.yaml")
    lines = {line.id: line for scene in book.scenes for line in scene.lines}

    assert book.schema_version == 3
    assert set(lines) == set(BOOK_0001_LINE_ROMAJI)
    assert {
        line_id: compose_romaji(line.spans) for line_id, line in lines.items()
    } == BOOK_0001_LINE_ROMAJI
    assert {
        line_id: tuple("".join(span.text for span in group) for group in word_groups(line.spans))
        for line_id, line in lines.items()
    } == BOOK_0001_WORDS

    today_units = [span for line in lines.values() for span in line.spans if "今日" in span.text]
    assert len(today_units) == 5
    assert all(
        (span.text, span.reading, span.romaji) == ("今日", "きょう", "kyō") for span in today_units
    )

    vocabulary = {item.surface: item for item in book.vocabulary}
    assert set(vocabulary) == set(BOOK_0001_VOCABULARY_UNITS)
    for surface, expected_units in BOOK_0001_VOCABULARY_UNITS.items():
        item = vocabulary[surface]
        assert (
            tuple((span.text, span.reading, span.romaji) for span in item.spans) == expected_units
        )
        assert "".join(span.text for span in item.spans) == item.surface
        assert compose_spoken_text(item.spans) == item.reading
        assert compose_romaji(item.spans) == item.romaji
        assert all(not span.space_after for span in item.spans)


def test_book_0002_uses_reviewed_schema_three_alignment() -> None:
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0002-aoi-kasa/book.yaml")
    assert book.schema_version == 3
    assert "白色記號" in book.summary_zh_tw
    assert "黃色記號" not in book.summary_zh_tw
    assert all(
        compose_spoken_text(line.spans) == line.spoken and compose_romaji(line.spans) == line.romaji
        for scene in book.scenes
        for line in scene.lines
    )
    s04_l01 = next(line for scene in book.scenes for line in scene.lines if line.id == "s04-l01")
    assert s04_l01.display_text == "ケンは入口で雨を見ています。かさはありません。"
    assert s04_l01.spoken == "ケンはいりぐちであめをみています。かさはありません。"
    assert s04_l01.romaji == "Ken wa iriguchi de ame o mite imasu. kasa wa arimasen."
    assert s04_l01.translation_zh_tw == "健在入口處望著雨。他沒有傘。"


@pytest.mark.parametrize(
    "span_path",
    [
        ("scenes", 0, "lines", 0, "spans", 0),
        ("vocabulary", 0, "spans", 0),
    ],
)
@pytest.mark.parametrize("romaji", [None, " ", "to kei"])
def test_schema_three_requires_alignment_romaji_on_every_story_and_vocabulary_unit(
    span_path: tuple[str | int, ...],
    romaji: str | None,
) -> None:
    value = deepcopy(VALID_V3_BOOK)
    target: Any = value
    for part in span_path:
        target = target[part]
    if romaji is None:
        target.pop("romaji")
    else:
        target["romaji"] = romaji

    with pytest.raises(ValidationError, match="schema 3 requires whitespace-free unit romaji"):
        BookSpec.model_validate(value)


@pytest.mark.parametrize("target", ["story", "vocabulary"])
def test_schema_three_requires_reading_on_every_kanji_story_and_vocabulary_unit(
    target: str,
) -> None:
    value = deepcopy(VALID_V3_BOOK)
    if target == "story":
        value["scenes"][0]["lines"][0]["spans"][0].pop("reading")
        value["scenes"][0]["lines"][0]["spoken"] = "朝です。"
    else:
        value["vocabulary"][0]["spans"][0].pop("reading")
        value["vocabulary"][0]["reading"] = "時けい"

    with pytest.raises(
        ValidationError, match="schema 3 requires readings on kanji alignment units"
    ):
        BookSpec.model_validate(value)


@pytest.mark.parametrize("target", ["story", "vocabulary"])
def test_schema_three_alignment_validator_rejects_constructed_blank_kanji_reading(
    target: str,
) -> None:
    book = BookSpec.model_validate(VALID_V3_BOOK)
    if target == "story":
        scene = book.scenes[0]
        line = scene.lines[0]
        span = line.spans[0].model_copy(update={"reading": " "})
        invalid_line = line.model_copy(
            update={"spans": (span, *line.spans[1:]), "spoken": " です。"}
        )
        invalid_scene = scene.model_copy(update={"lines": (invalid_line,)})
        invalid = book.model_copy(update={"scenes": (invalid_scene,)})
    else:
        item = book.vocabulary[0]
        span = item.spans[0].model_copy(update={"reading": " "})
        invalid_item = item.model_copy(
            update={"reading": " けい", "spans": (span, *item.spans[1:])}
        )
        invalid = book.model_copy(update={"vocabulary": (invalid_item, *book.vocabulary[1:])})

    with pytest.raises(ValueError, match="schema 3 requires readings on kanji alignment units"):
        invalid._validate_schema_three_alignment()


@pytest.mark.parametrize(
    "span_path",
    [
        ("scenes", 0, "lines", 0, "spans"),
        ("vocabulary", 0, "spans"),
    ],
)
def test_schema_three_rejects_space_after_on_final_unit(
    span_path: tuple[str | int, ...],
) -> None:
    value = deepcopy(VALID_V3_BOOK)
    target: Any = value
    for part in span_path:
        target = target[part]
    target[-1]["space_after"] = True

    with pytest.raises(ValidationError, match="final alignment unit cannot set space_after"):
        BookSpec.model_validate(value)


def test_schema_three_rejects_line_romaji_drift() -> None:
    value = deepcopy(VALID_V3_BOOK)
    value["scenes"][0]["lines"][0]["romaji"] = "asa de su."

    with pytest.raises(ValidationError, match="line romaji does not match alignment units"):
        BookSpec.model_validate(value)


def test_schema_three_rejects_line_spoken_drift() -> None:
    value = deepcopy(VALID_V3_BOOK)
    value["scenes"][0]["lines"][0]["spoken"] = "あさです"

    with pytest.raises(ValidationError, match="line spoken does not match alignment units"):
        BookSpec.model_validate(value)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("surface", "時", "vocabulary surface does not match alignment units"),
        ("reading", "とき", "vocabulary reading does not match alignment units"),
        ("romaji", "toke", "vocabulary romaji does not match alignment units"),
    ],
)
def test_schema_three_rejects_vocabulary_surface_reading_and_romaji_drift(
    field: str,
    value: str,
    message: str,
) -> None:
    raw = deepcopy(VALID_V3_BOOK)
    raw["vocabulary"][0][field] = value

    with pytest.raises(ValidationError, match=message):
        BookSpec.model_validate(raw)


def test_schema_two_books_and_schema_two_manifests_remain_readable() -> None:
    legacy_value = deepcopy(VALID_V2_BOOK)
    legacy_value["scenes"][0]["lines"][0]["spans"][0].pop("reading")
    book = BookSpec.model_validate(legacy_value)
    manifest = BuildManifest.model_validate({"schema_version": 2, "book_id": book.id})

    assert book.schema_version == 2
    assert book.scenes[0].lines[0].spans[0].reading is None
    assert all(span.romaji is None for span in book.scenes[0].lines[0].spans)
    assert all(item.spans == () for item in book.vocabulary)
    assert manifest.schema_version == 2


@pytest.mark.parametrize("count", [0, 3, 7])
def test_schema_two_requires_four_to_six_vocabulary_items(count: int) -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["vocabulary"] = (value["vocabulary"] * 2)[:count]
    with pytest.raises(ValidationError, match="four to six vocabulary items"):
        BookSpec.model_validate(value)


def test_vocabulary_lemma_and_scene_reference_must_be_valid() -> None:
    duplicate = deepcopy(VALID_V2_BOOK)
    duplicate["vocabulary"][1]["lemma"] = "時計"
    with pytest.raises(ValidationError, match="duplicate vocabulary lemma"):
        BookSpec.model_validate(duplicate)
    unknown = deepcopy(VALID_V2_BOOK)
    unknown["vocabulary"][0]["scene_id"] = "s99"
    with pytest.raises(ValidationError, match="unknown vocabulary scene"):
        BookSpec.model_validate(unknown)


def test_schema_one_rejects_vocabulary() -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["schema_version"] = 1
    with pytest.raises(ValidationError, match="schema 1 does not support vocabulary"):
        BookSpec.model_validate(value)


def test_line_rejects_blank_romaji() -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["scenes"][0]["lines"][0]["romaji"] = " "
    with pytest.raises(ValidationError, match="blank romaji"):
        BookSpec.model_validate(value)


@pytest.mark.parametrize(
    "line_id",
    [
        "/absolute",
        "../escape",
        "nested/escape",
        r"nested\escape",
        "%2e%2e%2fescape",
        "..%2fescape",
    ],
)
def test_line_id_must_be_a_safe_separator_free_identifier(line_id: str) -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["scenes"][0]["lines"][0]["id"] = line_id

    with pytest.raises(ValidationError, match="safe separator-free line ID"):
        BookSpec.model_validate(value)


@pytest.mark.parametrize(
    "field",
    ["surface", "reading", "romaji", "lemma", "translation_zh_tw", "scene_id"],
)
def test_vocabulary_rejects_blank_strings(field: str) -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["vocabulary"][0][field] = " "
    with pytest.raises(ValidationError, match="blank vocabulary field"):
        BookSpec.model_validate(value)


def test_scene_continuity_accepts_canonical_character_location_and_time_ids() -> None:
    value = deepcopy(VALID_BOOK)
    value["scenes"][0]["continuity"] = {
        "characters": ["mina"],
        "location": "mina_apartment_bedroom",
        "time": "early_morning",
    }

    book = BookSpec.model_validate(value)

    assert book.scenes[0].continuity.characters == ("mina",)
    assert book.scenes[0].continuity.location == "mina_apartment_bedroom"
    assert book.scenes[0].continuity.time == "early_morning"


@pytest.mark.parametrize(
    ("mutator", "message"),
    [
        (
            lambda value: value["scenes"].append(deepcopy(value["scenes"][0])),
            "duplicate scene id",
        ),
        (
            lambda value: value["scenes"][0]["lines"].append(
                deepcopy(value["scenes"][0]["lines"][0])
            ),
            "duplicate line id",
        ),
        (
            lambda value: value["scenes"][0]["lines"][0].update(speaker="ghost"),
            "undeclared speaker",
        ),
        (
            lambda value: value["scenes"][0]["lines"][0].update(translation_zh_tw=" "),
            "blank translation",
        ),
        (
            lambda value: value["scenes"][0]["lines"][0]["spans"][0].update(reading=""),
            "blank ruby reading",
        ),
    ],
)
def test_invalid_book_structure_is_rejected(mutator: object, message: str) -> None:
    value = deepcopy(VALID_BOOK)
    mutator(value)  # type: ignore[operator]

    with pytest.raises(ValidationError, match=message):
        BookSpec.model_validate(value)


def test_lexical_exception_must_reference_an_existing_scene() -> None:
    value = deepcopy(VALID_BOOK)
    value["lexical_exceptions"] = [
        {"lemma": "珈琲", "reason": "story prop", "supporting_scene_ids": ["s99"]}
    ]

    with pytest.raises(ValidationError, match="unknown supporting scene"):
        BookSpec.model_validate(value)


def test_load_book_rejects_non_mapping_yaml(tmp_path: Path) -> None:
    path = tmp_path / "book.yaml"
    path.write_text("- not\n- a\n- mapping\n", encoding="utf-8")

    with pytest.raises(ValueError, match="YAML mapping"):
        load_book(path)


def test_load_book_and_stable_json(tmp_path: Path) -> None:
    path = tmp_path / "book.yaml"
    path.write_text(
        "schema_version: 1\n"
        "id: '0001'\n"
        "batch: batch-0001\n"
        "level: 0A\n"
        "slug: asa-desu\n"
        "title: あさです\n"
        "summary_zh_tw: 早晨的日常。\n"
        "speakers: [narrator, mina]\n"
        "scenes:\n"
        "  - id: s01\n"
        "    image: assets/scenes/s01.webp\n"
        "    visual_zh_tw: 清晨房間裡的鬧鐘。\n"
        "    lines:\n"
        "      - id: s01-l01\n"
        "        speaker: narrator\n"
        "        spans:\n"
        "          - {text: 朝, reading: あさ}\n"
        "          - {text: です}\n"
        "        spoken: あさです。\n"
        "        translation_zh_tw: 早上了。\n",
        encoding="utf-8",
    )

    assert load_book(path).id == "0001"
    assert dump_stable_json({"b": "朝", "a": 1}) == '{\n  "a": 1,\n  "b": "朝"\n}\n'


def test_atomic_json_write_replaces_complete_document(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    path.write_text('{"old": true}\n', encoding="utf-8")

    write_stable_json(path, {"new": True})

    assert json.loads(path.read_text(encoding="utf-8")) == {"new": True}
    assert list(tmp_path.iterdir()) == [path]


def test_schema_export_is_stable_and_detects_drift(tmp_path: Path) -> None:
    written = export_schemas(tmp_path)

    assert [path.name for path in written] == [
        "book.schema.json",
        "catalog.schema.json",
        "curriculum-batch.schema.json",
        "curriculum-master.schema.json",
        "manifest.schema.json",
    ]
    assert check_schemas(tmp_path) is True
    written[0].write_text("{}\n", encoding="utf-8")
    assert check_schemas(tmp_path) is False


def test_build_manifest_uses_shared_build_state() -> None:
    manifest = BuildManifest(book_id="0001")

    assert manifest.state is BuildState.DRAFT


def test_committed_schema_one_manifests_keep_legacy_revision_defaults() -> None:
    project_root = Path(__file__).resolve().parents[1]
    manifest_paths = sorted(project_root.glob("books/**/manifest.json"))

    assert len(manifest_paths) == 30
    for manifest_path in manifest_paths:
        manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
        assert manifest.schema_version == 1
        assert manifest.artifact_version == "legacy"
        assert manifest.supersedes_manifest_sha256 is None


def test_build_manifest_rejects_unknown_schema_versions() -> None:
    with pytest.raises(ValidationError, match="Input should be 1 or 2"):
        BuildManifest(schema_version=3, book_id="0001")


def test_catalog_accepts_exactly_schema_two_without_top_level_batch() -> None:
    catalog = Catalog.model_validate(VALID_SCHEMA_TWO_CATALOG)

    assert catalog.schema_version == 2
    assert catalog.books[0].batch == "batch-0099"

    schema_one = deepcopy(VALID_SCHEMA_TWO_CATALOG)
    schema_one["schema_version"] = 1
    with pytest.raises(ValidationError, match="Input should be 2"):
        Catalog.model_validate(schema_one)

    top_level_batch = deepcopy(VALID_SCHEMA_TWO_CATALOG)
    top_level_batch["batch"] = "batch-0099"
    with pytest.raises(ValidationError, match="Extra inputs are not permitted"):
        Catalog.model_validate(top_level_batch)


@pytest.mark.parametrize(
    ("entry_level", "deleted_fields"),
    [
        (False, ("schema_version",)),
        (True, ("batch",)),
        (True, ("level",)),
        (True, ("title",)),
        (True, ("manifest", "manifest_sha256")),
        (True, ("state",)),
    ],
    ids=[
        "schema-version",
        "entry-batch",
        "entry-level",
        "entry-title",
        "manifest-tracking",
        "youtube-public-state",
    ],
)
def test_schema_two_catalog_projection_detects_deleted_release_evidence(
    entry_level: bool, deleted_fields: tuple[str, ...]
) -> None:
    value = deepcopy(VALID_SCHEMA_TWO_CATALOG)
    target = value["books"][0] if entry_level else value
    for field in deleted_fields:
        target.pop(field)

    with pytest.raises(AssertionError):
        _assert_catalog_projection(value, VALID_SCHEMA_TWO_CATALOG_PROJECTION)


def test_assets_ready_catalog_entry_requires_complete_tracking_fields() -> None:
    value = {
        "id": "0001",
        "batch": "batch-0001",
        "level": "0A",
        "slug": "asa-desu",
        "title": "あさです",
        "state": "assets_ready",
    }

    with pytest.raises(ValidationError, match="complete artifact tracking"):
        CatalogEntry.model_validate(value)

    value.update(
        book_dir="books/level-0a/batch-0001/0001-asa-desu",
        manifest="books/level-0a/batch-0001/0001-asa-desu/manifest.json",
        manifest_sha256="a" * 64,
    )

    entry = CatalogEntry.model_validate(value)
    assert entry.book_dir == "books/level-0a/batch-0001/0001-asa-desu"
    assert entry.manifest_sha256 == "a" * 64


def test_youtube_public_catalog_entry_requires_complete_tracking_fields() -> None:
    value = {
        "id": "0002",
        "batch": "batch-0001",
        "level": "0A",
        "slug": "aoi-kasa",
        "title": "あおいかさ",
        "state": "youtube_public",
    }

    with pytest.raises(ValidationError, match="complete artifact tracking"):
        CatalogEntry.model_validate(value)

    value.update(
        book_dir="books/level-0a/batch-0001/0002-aoi-kasa",
        manifest="books/level-0a/batch-0001/0002-aoi-kasa/manifest.json",
        manifest_sha256="b" * 64,
    )

    entry = CatalogEntry.model_validate(value)
    assert entry.state is BuildState.YOUTUBE_PUBLIC


def test_committed_catalog_entries_have_truthful_revision_tracking() -> None:
    project_root = Path(__file__).resolve().parents[1]
    raw_catalog = yaml.safe_load((project_root / "catalog/books.yaml").read_text())
    _assert_catalog_projection(raw_catalog, LIBRARY_CATALOG_PROJECTION)

    catalog = Catalog.model_validate(raw_catalog)
    assert [entry.id for entry in catalog.books] == [f"{index:04}" for index in range(1, 31)]
    for entry in catalog.books:
        if entry.manifest is None:
            assert entry.state is BuildState.CONTENT_VALIDATED
            assert entry.book_dir is None
            assert entry.manifest_sha256 is None
            continue
        manifest_path = project_root / entry.manifest
        assert manifest_path.is_file()
        assert sha256_file(manifest_path) == entry.manifest_sha256
        manifest_state = BuildManifest.model_validate_json(manifest_path.read_text()).state
        if entry.state is BuildState.YOUTUBE_PUBLIC:
            assert manifest_state is BuildState.FINAL_QC_PASSED
        else:
            assert manifest_state is entry.state
