from __future__ import annotations

import hashlib
import os
import re
import unicodedata
from pathlib import Path

import pytest
import yaml

from jgr.alignment import compose_display_text, compose_reading, compose_romaji, compose_spoken_text
from jgr.content_contract import book_semantic_sha256
from jgr.io import load_book
from jgr.manifest import sha256_file
from jgr.models import BuildManifest, BuildState
from jgr.validation import count_japanese_characters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BATCH_ROOT = PROJECT_ROOT / "books/level-0a/batch-0003"
PATTERN_MAP = PROJECT_ROOT / "docs/content/batch-0003-pattern-map.md"
REGISTERED_SPEAKERS = {"narrator", "mina", "yuki", "ken"}
ASSET_ROOT = Path(
    os.environ.get(
        "JGR_BATCH0003_ASSET_ROOT",
        "/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0003",
    )
)

BATCH_0003_MANIFEST_SHA256 = {
    "0021-koppu-ga-arimasu": "6c1e9dde47607d7989a96296c6761ac3b3085dfac459fb7936b22cda3813f39f",
    "0022-ringo-mo-arimasu": "9ef015420b957a5932fd606008e24e7fa8a41281ee84a00e65235361e383bb97",
    "0023-supuun-wa-doko": "5259266d47ec7e00c0429491b07b36cd2ec6c184e24688b9cc1580ebb2966bfd",
    "0024-yasai-o-araimasu": "6d7438cd28b84df653c311baaa170212ce754d9e6f556e5a9971d69d575d18aa",
    "0025-pan-o-erabimasu": "2d717bb9dd4de5f327efbe86eeb8fd7a201c721b21f33a0b61b351aa18bdfc23",
    "0026-kotori-no-asa": "454d6659b51b21cda6f17ba596c377961cb9545545c84f54813595d4556e188f",
    "0027-kouen-e-ikimashou": "31fb8c55ebbde4b333ad4f44570d7c230bb02725f9e127d9d7020bf3aefb1ea6",
    "0028-basutei-e-ikimashou": "8899432f126ed5bff918ab179ab72c381d1edf9ecdab606c007b45f0adea772d",
    "0029-kaban-o-mochimashou": "1af53103fb2991a2b3cd73149f63f04c82ba86f339e3a778df9ad244494baa7b",
    "0030-ame-no-okurimono": "5d7e150f1c54078700442f461f2286261776ffbd9c634ca8b9a6d7b2efdd0fa8",
}

BATCH_0003_PUBLISHED_MANIFEST_SHA256 = {
    "0021-koppu-ga-arimasu": "de54454c48ebb2469602800bf6752065c463ec3a8b397e65de77cea998b48283",
    "0022-ringo-mo-arimasu": "9d54c7e11331e0c1bc6142d5cf2fea9ab9562b3fc7a2782bd99ad986b1c62858",
    "0023-supuun-wa-doko": "da60ebbf2555823667bda410cca3431acc04ebb0b554e33ace035949818b6e93",
    "0024-yasai-o-araimasu": "5dac6920309fe8ac45662023158de52ee54b8a44a9898bc79bf86a74d313635c",
    "0025-pan-o-erabimasu": "2a80c596302da189571315d7fc31d405852ca6f9efac5ebc5a7a55e8dfcc2ea1",
}

BATCH_0003_FINAL_QC_MANIFEST_SHA256 = {
    "0026-kotori-no-asa": "910f1fdd1d26cae084d806d04bbfbf6548edb979edc781b3b6d871292ad4cd0c",
    "0027-kouen-e-ikimashou": "3873b9006c441145d3a292f6b834ce8066ec0c4b6da142caf5290bdbb1550419",
    "0028-basutei-e-ikimashou": "bff811704e1d698d420de159451e52ccc24393f541790e73540f37fa9e68e4e6",
    "0029-kaban-o-mochimashou": "8fd93b6123e4645d16fc54e0a1eb175e61cab99b467f7fc5ff6a17243fcdcb23",
    "0030-ame-no-okurimono": "a72de0c383c2ac7d9834f6ef8a55bd6b69760cc2cb0cc23584c8d4518b65febb",
}

BATCH_0003_DESIGN = {
    "0021-koppu-ga-arimasu": {
        "title": "コップが あります",
        "grammar_ids": ("existence",),
        "core_vocabulary": ("コップ", "水", "机", "朝"),
    },
    "0022-ringo-mo-arimasu": {
        "title": "りんごも あります",
        "grammar_ids": ("existence",),
        "core_vocabulary": ("りんご", "皿", "朝ごはん", "半分"),
    },
    "0023-supuun-wa-doko": {
        "title": "スプーンは どこ？",
        "grammar_ids": ("existence", "location", "question"),
        "core_vocabulary": ("スプーン", "引き出し", "布", "皿"),
    },
    "0024-yasai-o-araimasu": {
        "title": "やさいを あらいます",
        "grammar_ids": ("masu-present",),
        "core_vocabulary": ("野菜", "水", "ざる", "台所"),
    },
    "0025-pan-o-erabimasu": {
        "title": "パンを えらびます",
        "grammar_ids": ("masu-present", "polite-adjective-predicate"),
        "core_vocabulary": ("パン", "トレー", "丸い", "長い"),
    },
    "0026-kotori-no-asa": {
        "title": "ことりの あさ",
        "grammar_ids": ("masu-present", "existence"),
        "core_vocabulary": ("鳥", "水", "種", "木"),
    },
    "0027-kouen-e-ikimashou": {
        "title": "こうえんへ いきましょう",
        "grammar_ids": ("invitation", "masu-present"),
        "core_vocabulary": ("公園", "水", "時計", "帽子"),
    },
    "0028-basutei-e-ikimashou": {
        "title": "バスていへ いきましょう",
        "grammar_ids": ("invitation", "location", "masu-present"),
        "core_vocabulary": ("バス停", "地図", "道", "バス"),
    },
    "0029-kaban-o-mochimashou": {
        "title": "かばんを もちましょう",
        "grammar_ids": ("invitation", "masu-present"),
        "core_vocabulary": ("鞄", "水", "本", "タオル"),
    },
    "0030-ame-no-okurimono": {
        "title": "あめの おくりもの",
        "grammar_ids": ("existence", "masu-present", "invitation"),
        "core_vocabulary": ("雨", "傘", "カード", "公園"),
    },
}

BATCH_0003_CONTENT_CONTRACTS = {
    "0021-koppu-ga-arimasu": (
        21,
        "e64239f4a3daf7bf4d51974074aa30b450dcd5c615a169586814e05b953d3389",
    ),
    "0022-ringo-mo-arimasu": (
        22,
        "0585bd699d32d519353c27fff166c50724b4e0b410b802cf880306bb68d3e47f",
    ),
    "0023-supuun-wa-doko": (22, "ff2fca86080c5d6c6b3b218f42b57b1073b8d665fabf7c39a5d55b534737d825"),
    "0024-yasai-o-araimasu": (
        22,
        "472bad7ced7f70e334a55894208b6e529b1f858fb8f0a3b630edad1a69aaea7c",
    ),
    "0025-pan-o-erabimasu": (
        23,
        "3c64998bfea161e96a77b961beea5d43e9a1220ebf573836a05d0da5e68a9d7f",
    ),
    "0026-kotori-no-asa": (24, "7fb5b773c392b1a558d513f056d821830e6b5f6320ddb0a080bdf5657ed9019a"),
    "0027-kouen-e-ikimashou": (
        24,
        "7d064448b5892768d47ff3127470336db1099daf9bdef0ee9d8bb046020fa92d",
    ),
    "0028-basutei-e-ikimashou": (
        24,
        "e50fc8292a93ce807bc22faee9fca5da0bc0a78f621622c2bf4f15812b36d427",
    ),
    "0029-kaban-o-mochimashou": (
        24,
        "c1b622b3f853964760cd531cf2f503e16752fe10ef7a3165d56fef4a370dc8d8",
    ),
    "0030-ame-no-okurimono": (
        24,
        "36dcba50e67ce32a6063d14f655ccbbf9ae30d6a46b14f934af903fab1c100fc",
    ),
}

BATCH_0003_GRAMMAR_WITNESSES = {
    "0021-koppu-ga-arimasu": (("existence", "s02-l01", r"机の上に白いコップがあります。"),),
    "0022-ringo-mo-arimasu": (("existence", "s02-l01", r"机の上に赤いりんごがあります。"),),
    "0023-supuun-wa-doko": (
        ("existence", "s06-l02", r"スプーンがあります。"),
        ("location", "s04-l01", r"皿の左に青い布があります。"),
        ("question", "s02-l01", r"スプーンはどこですか。"),
    ),
    "0024-yasai-o-araimasu": (("masu-present", "s04-l01", r"赤い野菜を洗います。"),),
    "0025-pan-o-erabimasu": (
        ("masu-present", "s06-l01", r"丸いパンを選びます。"),
        ("polite-adjective-predicate", "s05-l01", r"丸いパンは小さいです。"),
    ),
    "0026-kotori-no-asa": (
        ("masu-present", "s04-l02", r"鳥は種を食べます。"),
        ("existence", "s01-l02", r"小さい木に小さい鳥がいます。"),
    ),
    "0027-kouen-e-ikimashou": (
        ("invitation", "s01-l03", r"公園へ行きましょう。"),
        ("masu-present", "s04-l01", r"ミナとユキは道を歩きます。"),
    ),
    "0028-basutei-e-ikimashou": (
        ("invitation", "s01-l03", r"バス停へ行きましょう。"),
        ("location", "s02-l02", r"バス停は右にあります。"),
        ("masu-present", "s04-l01", r"ここで右へ曲がります。"),
    ),
    "0029-kaban-o-mochimashou": (
        ("invitation", "s06-l03", r"鞄を持ちましょう。"),
        ("masu-present", "s02-l02", r"水を鞄に入れます。"),
    ),
    "0030-ame-no-okurimono": (
        ("existence", "s03-l02", r"カードに傘の絵があります。"),
        ("masu-present", "s04-l02", r"ユキはカードを渡します。"),
        ("invitation", "s07-l03", r"公園へ行きましょう。"),
    ),
}


def _book_path(directory_name: str) -> Path:
    return BATCH_ROOT / directory_name / "book.yaml"


def _load_or_skip(directory_name: str):
    path = _book_path(directory_name)
    if not path.is_file():
        pytest.skip(f"canonical source not authored yet: {path}")
    return load_book(path)


def _normalized_line(line: str) -> str:
    normalized = unicodedata.normalize("NFKC", line)
    return re.sub(r"[\s。、！？!?・「」『』（）()]+", "", normalized).casefold()


def _three_line_windows() -> dict[tuple[str, str, str], list[str]]:
    windows: dict[tuple[str, str, str], list[str]] = {}
    for book_path in sorted((PROJECT_ROOT / "books/level-0a").glob("batch-000[1-3]/*/book.yaml")):
        book = load_book(book_path)
        lines = [
            _normalized_line(compose_display_text(line.spans))
            for scene in book.scenes
            for line in scene.lines
        ]
        for index in range(len(lines) - 2):
            window = tuple(lines[index : index + 3])
            windows.setdefault(window, []).append(f"{book.id}:{index + 1}")
    return windows


def test_batch_0003_required_directories_exist() -> None:
    actual = {path.parent.name for path in BATCH_ROOT.glob("*/book.yaml") if path.is_file()}
    assert actual == set(BATCH_0003_DESIGN)


@pytest.mark.parametrize(("directory_name", "design"), BATCH_0003_DESIGN.items())
def test_batch_0003_books_match_content_contract(
    directory_name: str, design: dict[str, object]
) -> None:
    book = _load_or_skip(directory_name)
    lines = [line for scene in book.scenes for line in scene.lines]

    assert book.schema_version == 3
    assert book.id == directory_name[:4]
    assert book.batch == "batch-0003"
    assert book.level == "0A"
    assert book.slug == directory_name[5:]
    assert book.title == design["title"]
    assert book.speakers and set(book.speakers) <= REGISTERED_SPEAKERS
    assert len(book.scenes) == 8
    assert all(1 <= len(scene.lines) <= 3 for scene in book.scenes)
    assert 220 <= count_japanese_characters(book) <= 320
    assert len(book.vocabulary) == 5
    assert len({item.lemma for item in book.vocabulary}) == 5
    assert set(design["core_vocabulary"]) <= {item.surface for item in book.vocabulary}
    assert {item.scene_id for item in book.vocabulary} <= {scene.id for scene in book.scenes}

    for line in lines:
        assert compose_display_text(line.spans)
        assert compose_reading(line.spans)
        assert compose_romaji(line.spans)
        assert compose_spoken_text(line.spans) == line.spoken


def test_batch_0003_pattern_map_matches_approved_design() -> None:
    text = PATTERN_MAP.read_text(encoding="utf-8")
    for directory_name, design in BATCH_0003_DESIGN.items():
        book_id = directory_name[:4]
        vocabulary = "・".join(design["core_vocabulary"])
        assert f"| `{book_id}` | `{directory_name[5:]}` | {design['title']} |" in text
        assert vocabulary in text


@pytest.mark.parametrize(("directory_name", "contract"), BATCH_0003_CONTENT_CONTRACTS.items())
def test_batch_0003_content_is_semantically_locked(
    directory_name: str, contract: tuple[int, str]
) -> None:
    expected_line_count, expected_semantic_sha256 = contract
    book = load_book(_book_path(directory_name))

    assert sum(len(scene.lines) for scene in book.scenes) == expected_line_count
    assert book_semantic_sha256(book) == expected_semantic_sha256


@pytest.mark.parametrize(("directory_name", "witnesses"), BATCH_0003_GRAMMAR_WITNESSES.items())
def test_batch_0003_grammar_witnesses_remain_present(
    directory_name: str, witnesses: tuple[tuple[str, str, str], ...]
) -> None:
    book = load_book(_book_path(directory_name))
    lines = {
        line.id: compose_display_text(line.spans) for scene in book.scenes for line in scene.lines
    }
    expected_grammar_ids = set(BATCH_0003_DESIGN[directory_name]["grammar_ids"])

    assert {grammar_id for grammar_id, _, _ in witnesses} == expected_grammar_ids
    for _, line_id, pattern in witnesses:
        assert line_id in lines
        assert re.fullmatch(pattern, lines[line_id])


def test_books_0001_through_0030_have_unique_three_line_windows() -> None:
    if any(not _book_path(name).is_file() for name in BATCH_0003_DESIGN):
        pytest.skip("batch-0003 canonical sources are not complete")
    duplicates = {window: refs for window, refs in _three_line_windows().items() if len(refs) > 1}
    assert duplicates == {}


@pytest.mark.parametrize(("directory_name", "manifest_sha256"), BATCH_0003_MANIFEST_SHA256.items())
def test_batch_0003_assets_ready_manifests_are_complete_and_locked(
    directory_name: str,
    manifest_sha256: str,
) -> None:
    book_id = directory_name[:4]
    book_dir = BATCH_ROOT / directory_name
    manifest_path = book_dir / "manifest.json"
    report_path = PROJECT_ROOT / f"reports/batch-0003/{book_id}-content-review.md"

    assert report_path.is_file()
    assert "not professional Japanese-language or art review" in report_path.read_text(
        encoding="utf-8"
    )
    assert manifest_path.is_file()
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == manifest_sha256

    manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    assert manifest.book_id == book_id
    assert manifest.state == BuildState.ASSETS_READY
    assert manifest.qa_report == f"reports/batch-0003/{book_id}-content-review.md"
    assert [transition.to_state for transition in manifest.history] == [
        BuildState.CONTENT_VALIDATED,
        BuildState.STORYBOARD_READY,
        BuildState.ASSETS_READY,
    ]
    assert manifest.input_sha256["book.yaml"] == sha256_file(book_dir / "book.yaml")
    assert manifest.input_sha256["storyboard.yaml"] == sha256_file(book_dir / "storyboard.yaml")
    assert len(manifest.outputs) == 8
    for scene_number, output in enumerate(manifest.outputs, start=1):
        relative_uri = f"images/{book_id}/s{scene_number:02}.webp"
        image_path = ASSET_ROOT / relative_uri
        assert output.uri == relative_uri
        assert output.media_type == "image/webp"
        assert manifest.input_sha256[relative_uri] == output.sha256
        if ASSET_ROOT.is_dir():
            assert output.sha256 == sha256_file(image_path)


@pytest.mark.parametrize(
    ("directory_name", "manifest_sha256"),
    (BATCH_0003_PUBLISHED_MANIFEST_SHA256 | BATCH_0003_FINAL_QC_MANIFEST_SHA256).items(),
)
def test_batch_0003_final_qc_manifests_are_complete_and_locked(
    directory_name: str,
    manifest_sha256: str,
) -> None:
    book_dir = BATCH_ROOT / directory_name
    manifest_path = book_dir / "manifest-v8.json"

    assert manifest_path.is_file()
    assert sha256_file(manifest_path) == manifest_sha256
    manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    assert manifest.artifact_version == "v8"
    assert manifest.state == BuildState.FINAL_QC_PASSED
    assert manifest.supersedes_manifest_sha256 == BATCH_0003_MANIFEST_SHA256[directory_name]
    logical_names = {output.logical_name for output in manifest.outputs}
    assert {"preview", "final", "thumbnail", "subtitle-ja", "subtitle-zh-TW", "media-qa"} <= (
        logical_names
    )


def test_batch_0003_catalog_tracks_locked_current_manifests() -> None:
    catalog = yaml.safe_load((PROJECT_ROOT / "catalog/books.yaml").read_text())
    entries = {entry["id"]: entry for entry in catalog["books"] if entry["batch"] == "batch-0003"}

    assert set(entries) == {f"{book_id:04}" for book_id in range(21, 31)}
    current_manifests = BATCH_0003_PUBLISHED_MANIFEST_SHA256 | BATCH_0003_FINAL_QC_MANIFEST_SHA256
    for directory_name, manifest_sha256 in current_manifests.items():
        book_id = directory_name[:4]
        expected_book_dir = f"books/level-0a/batch-0003/{directory_name}"
        entry = entries[book_id]
        expected_state = (
            "youtube_public"
            if directory_name in BATCH_0003_PUBLISHED_MANIFEST_SHA256
            else "final_qc_passed"
        )
        assert entry["state"] == expected_state
        assert entry["book_dir"] == expected_book_dir
        assert entry["manifest"] == f"{expected_book_dir}/manifest-v8.json"
        assert entry["manifest_sha256"] == manifest_sha256
