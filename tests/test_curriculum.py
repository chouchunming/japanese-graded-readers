from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import yaml

from jgr.curriculum import (
    CurriculumCorpus,
    load_level_zero_curriculum,
    validate_level_zero_curriculum,
)
from jgr.curriculum_models import DetailedBatch, DetailedBookPlan, MasterBookPlan, MasterSegment
from jgr.models import BuildState, Catalog, CatalogEntry

PROJECT_ROOT = Path(__file__).resolve().parents[1]

CONTENT_TYPES = (
    "practical-daily",
    "interpersonal",
    "story",
    "procedural",
    "practical-daily",
    "informational",
    "interpersonal",
    "practical-daily",
    "practical-daily",
    "story",
)
PATTERN_ROLES = (
    "new-pattern",
    "reinforcement",
    "reinforcement",
    "new-pattern",
    "reinforcement",
    "reinforcement",
    "new-pattern",
    "reinforcement",
    "reinforcement",
    "cumulative",
)


def internal_level(number: int) -> str:
    if number <= 300:
        return "0A"
    if number <= 600:
        return "0B"
    if number <= 900:
        return "0C"
    return "0D"


def catalog_state_to_planning(state: BuildState) -> str:
    return {
        BuildState.DRAFT: "approved-for-writing",
        BuildState.CONTENT_VALIDATED: "content-validated",
        BuildState.STORYBOARD_READY: "content-validated",
        BuildState.ASSETS_READY: "assets-ready",
        BuildState.AUDIO_QC_PASSED: "assets-ready",
        BuildState.PREVIEW_RENDERED: "assets-ready",
        BuildState.FINAL_QC_PASSED: "media-qc-passed",
        BuildState.GITHUB_RECORDED: "publication-ready",
        BuildState.YOUTUBE_UNLISTED: "publication-ready",
        BuildState.YOUTUBE_PUBLIC: "published",
    }[state]


def load_real_catalog() -> Catalog:
    data = yaml.safe_load((PROJECT_ROOT / "catalog/books.yaml").read_text(encoding="utf-8"))
    return Catalog.model_validate(data)


def make_master_book(number: int, real_entries: dict[str, CatalogEntry]) -> MasterBookPlan:
    book_id = f"{number:04d}"
    position = (number - 1) % 10
    role = PATTERN_ROLES[position]
    entry = real_entries.get(book_id)
    title = entry.title if entry is not None else f"ほん {book_id}"
    state = catalog_state_to_planning(entry.state) if entry is not None else (
        "curriculum-validated" if 21 <= number <= 120 else "planned"
    )
    grammar_id = f"pattern-{((number - 1) // 10) % 12 + 1:02d}"
    return MasterBookPlan.model_validate(
        {
            "id": book_id,
            "internal_level": internal_level(number),
            "batch": f"{(number - 1) // 10 + 1:04d}",
            "title_ja_provisional": title,
            "title_zh_gloss": f"讀本 {book_id}",
            "situation_learning_focus": f"情境 {book_id}，練習可見的第 {number} 項溝通功能。",
            "primary_sentence_pattern": f"ぶんけい {book_id}。",
            "grammar_ids": [grammar_id],
            "new_grammar_ids": [grammar_id] if role == "new-pattern" else [],
            "pattern_role": role,
            "vocabulary_focus": [f"詞{book_id}一", f"詞{book_id}二", "見ます", "行きます"],
            "content_type": CONTENT_TYPES[position],
            "topic_tags": [f"topic-{(number - 1) // 10 + 1:03d}"],
            "planned_characters": ["Mina" if position in {0, 1, 9} else f"角色{position + 1}"],
            "planned_locations": [f"地點{number:04d}"],
            "series_relation": "Mina 日常" if position in {0, 1, 9} else None,
            "planning_state": state,
            "source_version": 1,
            "revision_reason": None,
        }
    )


def make_detailed_book(number: int, master: MasterBookPlan) -> DetailedBookPlan:
    return DetailedBookPlan.model_validate(
        {
            "id": f"{number:04d}",
            "summary_zh_tw": f"以八個清楚畫面完成讀本 {number:04d} 的溝通目標。",
            "scene_beats": [
                {
                    "scene_id": f"s{scene:02d}",
                    "beat_zh_tw": f"角色完成第 {scene} 個具體動作。",
                    "visual_anchor": f"畫面顯示讀本 {number:04d} 的物件 {scene}。",
                }
                for scene in range(1, 9)
            ],
            "primary_communicative_function": master.situation_learning_focus,
            "vocabulary_review": list(master.vocabulary_focus),
            "known_words": list(master.vocabulary_focus[:3]),
            "lexical_exceptions": [],
            "new_grammar_ids": list(master.new_grammar_ids),
            "reviewed_grammar_ids": list(master.grammar_ids),
            "planned_characters": list(master.planned_characters),
            "planned_locations": list(master.planned_locations),
            "expected_character_min": 220,
            "expected_character_max": 300,
            "nearby_book_relation": f"與 {number - 1:04d} 使用不同情境複習已知語言。",
            "risks": {
                "language": "避免加入未規劃的句型。",
                "pronunciation": "錄音前確認讀音。",
                "image": "每幕保留可見理解線索。",
                "culture": "避免把單一生活方式說成普遍規範。",
            },
            "originality_note": f"讀本 {number:04d} 使用獨立地點與行動結果。",
        }
    )


def make_valid_corpus() -> CurriculumCorpus:
    real_entries = {entry.id: entry for entry in load_real_catalog().books}
    books = [make_master_book(number, real_entries) for number in range(1, 1201)]
    segments = tuple(
        MasterSegment(
            range_start=f"{start:04d}",
            range_end=f"{start + 99:04d}",
            books=tuple(books[start - 1 : start + 99]),
        )
        for start in range(1, 1201, 100)
    )
    detailed = [make_detailed_book(number, books[number - 1]) for number in range(21, 121)]
    batches = tuple(
        DetailedBatch(
            batch=f"{(start - 1) // 10 + 1:04d}",
            range_start=f"{start:04d}",
            range_end=f"{start + 9:04d}",
            books=tuple(detailed[start - 21 : start - 11]),
        )
        for start in range(21, 121, 10)
    )
    return CurriculumCorpus(master_segments=segments, detailed_batches=batches)


def replace_master(
    corpus: CurriculumCorpus,
    book_id: str,
    **changes: Any,
) -> CurriculumCorpus:
    updated_segments: list[MasterSegment] = []
    for segment in corpus.master_segments:
        books = [
            MasterBookPlan.model_validate({**book.model_dump(mode="python"), **changes})
            if book.id == book_id
            else book
            for book in segment.books
        ]
        updated_segments.append(
            MasterSegment(
                range_start=segment.range_start,
                range_end=segment.range_end,
                books=tuple(books),
            )
        )
    return CurriculumCorpus(
        master_segments=tuple(updated_segments),
        detailed_batches=corpus.detailed_batches,
    )


def error_codes(corpus: CurriculumCorpus, project_root: Path | None = None) -> set[str]:
    report = validate_level_zero_curriculum(corpus, project_root=project_root)
    return {issue.code for issue in report.errors}


def test_complete_structural_corpus_is_valid() -> None:
    report = validate_level_zero_curriculum(make_valid_corpus())

    assert report.valid is True
    assert report.master_book_count == 1200
    assert report.detailed_book_count == 100


def test_detailed_acceptance_rejects_pre_validation_planning_state() -> None:
    corpus = replace_master(make_valid_corpus(), "0021", planning_state="expanded")

    assert "detail_planning_state_mismatch" in error_codes(corpus)


def test_internal_level_boundary_is_enforced() -> None:
    corpus = replace_master(make_valid_corpus(), "0301", internal_level="0A")

    assert "internal_level_mismatch" in error_codes(corpus)


def test_batch_boundary_is_enforced() -> None:
    corpus = replace_master(make_valid_corpus(), "0111", batch="0010")

    assert "batch_mismatch" in error_codes(corpus)


def test_content_type_quota_is_enforced() -> None:
    corpus = replace_master(make_valid_corpus(), "0007", content_type="story")

    assert "content_type_quota" in error_codes(corpus)


def test_pattern_role_quota_is_enforced() -> None:
    corpus = replace_master(
        make_valid_corpus(),
        "0008",
        pattern_role="new-pattern",
        new_grammar_ids=["pattern-01"],
    )

    assert "pattern_role_quota" in error_codes(corpus)


def test_duplicate_title_is_rejected() -> None:
    corpus = make_valid_corpus()
    title = corpus.master_segments[0].books[41].title_ja_provisional
    corpus = replace_master(corpus, "0043", title_ja_provisional=title)

    assert "duplicate_title" in error_codes(corpus)


def test_detailed_window_must_be_exact() -> None:
    corpus = make_valid_corpus()
    first_batch = corpus.detailed_batches[0]
    shortened = DetailedBatch.model_construct(
        schema_version=1,
        batch=first_batch.batch,
        range_start=first_batch.range_start,
        range_end=first_batch.range_end,
        books=first_batch.books[1:],
    )
    corpus = CurriculumCorpus(
        master_segments=corpus.master_segments,
        detailed_batches=(shortened, *corpus.detailed_batches[1:]),
    )

    assert "detail_id_set_mismatch" in error_codes(corpus)


def test_existing_books_reconcile_with_catalog_book_and_final_state() -> None:
    report = validate_level_zero_curriculum(make_valid_corpus(), project_root=PROJECT_ROOT)

    assert report.valid is True, report.errors


def test_existing_final_state_mismatch_is_rejected() -> None:
    corpus = replace_master(make_valid_corpus(), "0001", planning_state="planned")

    assert "catalog_state_mismatch" in error_codes(corpus, PROJECT_ROOT)


def make_reconciliation_project(tmp_path: Path) -> Path:
    (tmp_path / "catalog").mkdir()
    os.symlink(PROJECT_ROOT / "books", tmp_path / "books", target_is_directory=True)
    catalog = (PROJECT_ROOT / "catalog/books.yaml").read_text(encoding="utf-8")
    (tmp_path / "catalog/books.yaml").write_text(catalog, encoding="utf-8")
    return tmp_path


def test_existing_canonical_book_path_must_exist(tmp_path: Path) -> None:
    project_root = make_reconciliation_project(tmp_path)
    catalog_path = project_root / "catalog/books.yaml"
    catalog = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    catalog["books"][0]["book_dir"] = "books/missing-0001"
    catalog_path.write_text(
        yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    assert "canonical_book_invalid" in error_codes(make_valid_corpus(), project_root)


def test_manifest_final_state_must_meet_catalog_gate(tmp_path: Path) -> None:
    project_root = make_reconciliation_project(tmp_path)
    catalog_path = project_root / "catalog/books.yaml"
    catalog = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    catalog["books"][0]["manifest"] = "evidence/0001-low-state.json"
    catalog_path.write_text(
        yaml.safe_dump(catalog, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    evidence_path = project_root / "evidence/0001-low-state.json"
    evidence_path.parent.mkdir()
    manifest = json.loads(
        (PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/manifest-v9.json").read_text(
            encoding="utf-8"
        )
    )
    manifest["state"] = "assets_ready"
    evidence_path.write_text(json.dumps(manifest), encoding="utf-8")

    assert "manifest_final_state_mismatch" in error_codes(make_valid_corpus(), project_root)


def test_loader_rejects_master_file_without_schema_version(tmp_path: Path) -> None:
    master_dir = tmp_path / "master"
    master_dir.mkdir()
    damaged = {"range_start": "0001", "range_end": "0100", "books": []}
    (master_dir / "0001-0100.yaml").write_text(
        yaml.safe_dump(damaged, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    corpus = load_level_zero_curriculum(tmp_path)

    assert "master_file_invalid" in {issue.code for issue in corpus.load_issues}
