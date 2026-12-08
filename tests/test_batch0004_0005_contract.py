from __future__ import annotations

import hashlib
import os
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
from jgr.manifest import sha256_file
from jgr.models import BuildManifest, BuildState
from jgr.validation import count_japanese_characters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOOKS_ROOT = PROJECT_ROOT / "books/level-0a"
PATTERN_MAP = PROJECT_ROOT / "docs/content/batch-0004-0005-pattern-map.md"
REGISTERED_SPEAKERS = {"narrator", "mina", "yuki", "ken"}
ASSET_ROOTS = {
    "batch-0004": Path(
        os.environ.get(
            "JGR_BATCH0004_ASSET_ROOT",
            "/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0004",
        )
    ),
    "batch-0005": Path(
        os.environ.get(
            "JGR_BATCH0005_ASSET_ROOT",
            "/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0005",
        )
    ),
}
CURRICULUM_PATHS = {
    "batch-0004": PROJECT_ROOT
    / "curriculum/level-0/batches/batch-0004-0031-0040.yaml",
    "batch-0005": PROJECT_ROOT
    / "curriculum/level-0/batches/batch-0005-0041-0050.yaml",
}

BATCH_DESIGN = {
    "0031-shiroi-shatsu-desu-ka": {
        "batch": "batch-0004",
        "title": "しろい シャツですか",
        "grammar_ids": ("question",),
        "core_vocabulary": ("シャツ", "服", "白い", "かご"),
    },
    "0032-kono-taoru-desu-ka": {
        "batch": "batch-0004",
        "title": "この タオルですか",
        "grammar_ids": ("question",),
        "core_vocabulary": ("タオル", "青い", "白い", "洗濯機"),
    },
    "0033-kutsushita-wa-dore": {
        "batch": "batch-0004",
        "title": "くつしたは どれ？",
        "grammar_ids": ("question",),
        "core_vocabulary": ("靴下", "星", "線", "かご"),
    },
    "0034-fuku-o-tatamimashita": {
        "batch": "batch-0004",
        "title": "ふくを たたみました",
        "grammar_ids": ("masu-past",),
        "core_vocabulary": ("服", "袖", "引き出し", "机"),
    },
    "0035-aoi-botoru-o-erabimashita": {
        "batch": "batch-0004",
        "title": "あおい ボトルを えらびました",
        "grammar_ids": ("masu-past",),
        "core_vocabulary": ("ボトル", "青い", "白い", "洗濯機"),
    },
    "0036-sentaku-no-maaku": {
        "batch": "batch-0004",
        "title": "せんたくの マーク",
        "grammar_ids": ("masu-past",),
        "core_vocabulary": ("印", "服", "水", "手"),
    },
    "0037-hangaa-wa-heya-ni-arimasu": {
        "batch": "batch-0004",
        "title": "ハンガーは へやに あります",
        "grammar_ids": ("location",),
        "core_vocabulary": ("ハンガー", "部屋", "ドア", "後ろ"),
    },
    "0038-sentakuki-wa-migi-ni-arimasu": {
        "batch": "batch-0004",
        "title": "せんたくきは みぎに あります",
        "grammar_ids": ("location",),
        "core_vocabulary": ("洗濯機", "右", "左", "入口"),
    },
    "0039-kawaita-fuku-wa-tana-ni": {
        "batch": "batch-0004",
        "title": "かわいた ふくは たなに",
        "grammar_ids": ("location",),
        "core_vocabulary": ("服", "棚", "かご", "乾いた"),
    },
    "0040-neko-wa-kago-no-naka": {
        "batch": "batch-0004",
        "title": "ねこは かごの なか",
        "grammar_ids": ("question", "masu-past", "location"),
        "core_vocabulary": ("猫", "かご", "服", "中"),
    },
    "0041-hana-ni-mizu-o-agemasu": {
        "batch": "batch-0005",
        "title": "はなに みずを あげます",
        "grammar_ids": ("masu-present",),
        "core_vocabulary": ("花", "水", "鉢", "土"),
    },
    "0042-akai-hana-o-mimasu": {
        "batch": "batch-0005",
        "title": "あかい はなを みます",
        "grammar_ids": ("masu-present",),
        "core_vocabulary": ("花", "赤い", "花びら", "鉢"),
    },
    "0043-tane-no-fukuro-o-sagashimasu": {
        "batch": "batch-0005",
        "title": "たねの ふくろを さがします",
        "grammar_ids": ("masu-present",),
        "core_vocabulary": ("種", "袋", "風", "机"),
    },
    "0044-tane-o-uemasu": {
        "batch": "batch-0005",
        "title": "たねを うえます",
        "grammar_ids": ("polite-adjective-predicate",),
        "core_vocabulary": ("種", "土", "水", "じょうろ"),
    },
    "0045-ookii-hachi": {
        "batch": "batch-0005",
        "title": "おおきい はち",
        "grammar_ids": ("polite-adjective-predicate",),
        "core_vocabulary": ("鉢", "大きい", "小さい", "苗"),
    },
    "0046-me-no-iro": {
        "batch": "batch-0005",
        "title": "めの いろ",
        "grammar_ids": ("polite-adjective-predicate",),
        "core_vocabulary": ("芽", "緑", "葉", "日"),
    },
    "0047-ohana-no-mizu-o-kudasai": {
        "batch": "batch-0005",
        "title": "おはなの みずを ください",
        "grammar_ids": ("request",),
        "core_vocabulary": ("水", "じょうろ", "花", "空"),
    },
    "0048-hinata-o-oshiete-kudasai": {
        "batch": "batch-0005",
        "title": "ひなたを おしえて ください",
        "grammar_ids": ("request",),
        "core_vocabulary": ("日向", "窓", "鉢", "店員"),
    },
    "0049-kono-hachi-o-kudasai": {
        "batch": "batch-0005",
        "title": "この はちを ください",
        "grammar_ids": ("request",),
        "core_vocabulary": ("鉢", "青い", "レジ", "袋"),
    },
    "0050-hajimete-no-hana": {
        "batch": "batch-0005",
        "title": "はじめての はな",
        "grammar_ids": (
            "masu-present",
            "polite-adjective-predicate",
            "request",
        ),
        "core_vocabulary": ("花", "写真", "朝", "笑顔"),
    },
}

# Filled only after canonical text is accepted, then treated as immutable evidence.
BATCH_CONTENT_CONTRACTS: dict[str, tuple[int, str]] = {}
BATCH_GRAMMAR_WITNESSES: dict[str, tuple[tuple[str, str, str], ...]] = {}
BATCH_ASSET_MANIFEST_SHA256: dict[str, str] = {}
BATCH_FINAL_MANIFEST_SHA256: dict[str, str] = {}


def _book_path(directory_name: str) -> Path:
    batch = str(BATCH_DESIGN[directory_name]["batch"])
    return BOOKS_ROOT / batch / directory_name / "book.yaml"


def _all_sources_exist() -> bool:
    return all(_book_path(name).is_file() for name in BATCH_DESIGN)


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
    for book_path in sorted((PROJECT_ROOT / "books").glob("**/book.yaml")):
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


def test_batch_0004_0005_required_directories_exist() -> None:
    actual = {
        path.parent.name
        for batch in ("batch-0004", "batch-0005")
        for path in (BOOKS_ROOT / batch).glob("*/book.yaml")
        if path.is_file()
    }
    if not actual:
        pytest.skip("batch-0004 and batch-0005 canonical sources are not authored yet")
    assert actual == set(BATCH_DESIGN)


@pytest.mark.parametrize(("directory_name", "design"), BATCH_DESIGN.items())
def test_batch_0004_0005_books_match_content_contract(
    directory_name: str, design: dict[str, object]
) -> None:
    book = _load_or_skip(directory_name)
    lines = [line for scene in book.scenes for line in scene.lines]

    assert book.schema_version == 3
    assert book.id == directory_name[:4]
    assert book.batch == design["batch"]
    assert book.level == "0A"
    assert book.slug == directory_name[5:]
    assert book.title == design["title"]
    assert book.speakers and set(book.speakers) <= REGISTERED_SPEAKERS
    assert len(book.scenes) == 8
    assert all(1 <= len(scene.lines) <= 3 for scene in book.scenes)
    assert 220 <= count_japanese_characters(book) <= 320
    assert len(book.vocabulary) == 5
    assert len({item.lemma for item in book.vocabulary}) == 5
    assert set(design["core_vocabulary"]) <= {
        item.surface for item in book.vocabulary
    }

    scenes = {scene.id: scene for scene in book.scenes}
    assert {item.scene_id for item in book.vocabulary} <= set(scenes)
    for item in book.vocabulary:
        supporting_scene = scenes[item.scene_id]
        assert supporting_scene.visual_zh_tw.strip()
        assert supporting_scene.image_prompt_en.strip()

    for line in lines:
        assert compose_display_text(line.spans)
        assert compose_reading(line.spans)
        assert compose_romaji(line.spans)
        assert compose_spoken_text(line.spans) == line.spoken


def test_batch_0004_0005_curriculum_matches_approved_design() -> None:
    rows: dict[str, dict[str, object]] = {}
    for batch, path in CURRICULUM_PATHS.items():
        curriculum = yaml.safe_load(path.read_text(encoding="utf-8"))
        for row in curriculum["books"]:
            rows[f"{row['id']}-{next(name[5:] for name in BATCH_DESIGN if name[:4] == row['id'])}"] = {
                "batch": batch,
                "grammar_ids": tuple(row["reviewed_grammar_ids"]),
                "core_vocabulary": tuple(row["vocabulary_review"]),
            }

    assert set(rows) == set(BATCH_DESIGN)
    for directory_name, design in BATCH_DESIGN.items():
        assert rows[directory_name]["batch"] == design["batch"]
        assert rows[directory_name]["grammar_ids"] == design["grammar_ids"]
        assert rows[directory_name]["core_vocabulary"] == design["core_vocabulary"]


def test_batch_0004_0005_pattern_map_matches_approved_design() -> None:
    text = PATTERN_MAP.read_text(encoding="utf-8")
    for directory_name, design in BATCH_DESIGN.items():
        vocabulary = "・".join(design["core_vocabulary"])
        assert f"| `{directory_name[:4]}` | `{directory_name[5:]}` | {design['title']} |" in text
        assert vocabulary in text
    assert "第五個詞" in text
    assert "scene_id" in text


def test_batch_0004_0005_content_is_semantically_locked() -> None:
    if not _all_sources_exist():
        pytest.skip("batch-0004 and batch-0005 canonical sources are not complete")
    assert set(BATCH_CONTENT_CONTRACTS) == set(BATCH_DESIGN)
    for directory_name, contract in BATCH_CONTENT_CONTRACTS.items():
        expected_line_count, expected_semantic_sha256 = contract
        book = load_book(_book_path(directory_name))
        assert sum(len(scene.lines) for scene in book.scenes) == expected_line_count
        assert book_semantic_sha256(book) == expected_semantic_sha256


def test_batch_0004_0005_grammar_witnesses_remain_present() -> None:
    if not _all_sources_exist():
        pytest.skip("batch-0004 and batch-0005 canonical sources are not complete")
    assert set(BATCH_GRAMMAR_WITNESSES) == set(BATCH_DESIGN)
    for directory_name, witnesses in BATCH_GRAMMAR_WITNESSES.items():
        book = load_book(_book_path(directory_name))
        lines = {
            line.id: compose_display_text(line.spans)
            for scene in book.scenes
            for line in scene.lines
        }
        expected_grammar_ids = set(BATCH_DESIGN[directory_name]["grammar_ids"])
        assert {grammar_id for grammar_id, _, _ in witnesses} == expected_grammar_ids
        for _, line_id, pattern in witnesses:
            assert line_id in lines
            assert re.fullmatch(pattern, lines[line_id])


def test_books_0001_through_0050_have_unique_three_line_windows() -> None:
    if not _all_sources_exist():
        pytest.skip("batch-0004 and batch-0005 canonical sources are not complete")
    duplicates = {
        window: refs
        for window, refs in _three_line_windows().items()
        if len(refs) > 1
    }
    assert duplicates == {}


def test_batch_0004_0005_assets_ready_manifests_are_locked() -> None:
    if not BATCH_ASSET_MANIFEST_SHA256:
        pytest.skip("assets-ready manifests are not accepted yet")
    assert set(BATCH_ASSET_MANIFEST_SHA256) == set(BATCH_DESIGN)
    for directory_name, manifest_sha256 in BATCH_ASSET_MANIFEST_SHA256.items():
        batch = str(BATCH_DESIGN[directory_name]["batch"])
        book_id = directory_name[:4]
        book_dir = _book_path(directory_name).parent
        manifest_path = book_dir / "manifest.json"
        report_path = PROJECT_ROOT / f"reports/{batch}/{book_id}-content-review.md"

        assert report_path.is_file()
        assert "not professional Japanese-language or art review" in report_path.read_text(
            encoding="utf-8"
        )
        assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == manifest_sha256
        manifest = BuildManifest.model_validate_json(
            manifest_path.read_text(encoding="utf-8")
        )
        assert manifest.book_id == book_id
        assert manifest.state == BuildState.ASSETS_READY
        assert manifest.input_sha256["book.yaml"] == sha256_file(book_dir / "book.yaml")
        assert manifest.input_sha256["storyboard.yaml"] == sha256_file(
            book_dir / "storyboard.yaml"
        )
        assert len(manifest.outputs) == 8
        for scene_number, output in enumerate(manifest.outputs, start=1):
            relative_uri = f"images/{book_id}/s{scene_number:02}.webp"
            image_path = ASSET_ROOTS[batch] / relative_uri
            assert output.uri == relative_uri
            assert output.media_type == "image/webp"
            assert manifest.input_sha256[relative_uri] == output.sha256
            if ASSET_ROOTS[batch].is_dir():
                assert output.sha256 == sha256_file(image_path)


def test_batch_0004_0005_final_qc_manifests_are_v8_and_locked() -> None:
    if not BATCH_FINAL_MANIFEST_SHA256:
        pytest.skip("final v8 manifests are not accepted yet")
    assert set(BATCH_FINAL_MANIFEST_SHA256) == set(BATCH_DESIGN)
    for directory_name, manifest_sha256 in BATCH_FINAL_MANIFEST_SHA256.items():
        book_dir = _book_path(directory_name).parent
        manifest_path = book_dir / "manifest-v8.json"
        assert sha256_file(manifest_path) == manifest_sha256
        manifest = BuildManifest.model_validate_json(
            manifest_path.read_text(encoding="utf-8")
        )
        assert manifest.artifact_version == "v8"
        assert manifest.state == BuildState.FINAL_QC_PASSED
        assert (
            manifest.supersedes_manifest_sha256
            == BATCH_ASSET_MANIFEST_SHA256[directory_name]
        )
        logical_names = {output.logical_name for output in manifest.outputs}
        assert {
            "preview",
            "final",
            "thumbnail",
            "subtitle-ja",
            "subtitle-zh-TW",
            "media-qa",
        } <= logical_names


def test_batch_0004_0005_catalog_tracks_final_qc_manifests() -> None:
    if not BATCH_FINAL_MANIFEST_SHA256:
        pytest.skip("final v8 manifests are not accepted yet")
    catalog = yaml.safe_load((PROJECT_ROOT / "catalog/books.yaml").read_text())
    entries = {
        entry["id"]: entry
        for entry in catalog["books"]
        if entry["batch"] in {"batch-0004", "batch-0005"}
    }
    assert set(entries) == {f"{book_id:04}" for book_id in range(31, 51)}
    for directory_name, manifest_sha256 in BATCH_FINAL_MANIFEST_SHA256.items():
        batch = str(BATCH_DESIGN[directory_name]["batch"])
        book_id = directory_name[:4]
        expected_book_dir = f"books/level-0a/{batch}/{directory_name}"
        entry = entries[book_id]
        assert entry["state"] == "final_qc_passed"
        assert entry["book_dir"] == expected_book_dir
        assert entry["manifest"] == f"{expected_book_dir}/manifest-v8.json"
        assert entry["manifest_sha256"] == manifest_sha256
