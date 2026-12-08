from __future__ import annotations

import csv
import io
import os
from pathlib import Path

import pytest
import yaml
from test_curriculum import PROJECT_ROOT, make_valid_corpus

from jgr.curriculum import validate_level_zero_curriculum
from jgr.curriculum_render import (
    CurriculumSourceChangedError,
    _find_spiral_gaps,
    build_curriculum_outputs,
    check_curriculum_outputs,
    render_coverage_report,
    render_master_csv,
    render_master_markdown,
)


def write_valid_project(project_root: Path) -> Path:
    corpus = make_valid_corpus()
    master_dir = project_root / "curriculum/level-0/master"
    batch_dir = project_root / "curriculum/level-0/batches"
    master_dir.mkdir(parents=True)
    batch_dir.mkdir(parents=True)
    for segment in corpus.master_segments:
        path = master_dir / f"{segment.range_start}-{segment.range_end}.yaml"
        path.write_text(
            yaml.safe_dump(
                segment.model_dump(mode="json"),
                allow_unicode=True,
                sort_keys=False,
            ),
            encoding="utf-8",
        )
    for batch in corpus.detailed_batches:
        path = batch_dir / (
            f"batch-{batch.batch}-{batch.range_start}-{batch.range_end}.yaml"
        )
        path.write_text(
            yaml.safe_dump(
                batch.model_dump(mode="json"),
                allow_unicode=True,
                sort_keys=False,
            ),
            encoding="utf-8",
        )
    (project_root / "catalog").mkdir()
    (project_root / "catalog/books.yaml").write_text(
        (PROJECT_ROOT / "catalog/books.yaml").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    os.symlink(PROJECT_ROOT / "books", project_root / "books", target_is_directory=True)
    return project_root


def test_master_markdown_contains_all_rows_and_required_headers() -> None:
    rendered = render_master_markdown(make_valid_corpus())

    assert "| 編號 | 暫定書名 | 情境與學習重點 | 主要句型 |" in rendered
    assert "| 0001 |" in rendered
    assert "| 1200 |" in rendered
    assert rendered.count("\n| ") == 1202


def test_master_csv_preserves_zero_padded_ids_and_complete_fields() -> None:
    rendered = render_master_csv(make_valid_corpus())
    rows = list(csv.DictReader(io.StringIO(rendered)))

    assert len(rows) == 1200
    assert rows[0]["id"] == "0001"
    assert rows[-1]["id"] == "1200"
    assert rows[0]["source_version"] == "1"
    assert rows[0]["planning_state"]


def test_coverage_report_contains_all_batches_and_counts() -> None:
    corpus = make_valid_corpus()
    report = validate_level_zero_curriculum(corpus)
    rendered = render_coverage_report(corpus, report)

    assert "Master books: 1200" in rendered
    assert "Detailed books: 100" in rendered
    assert "| 0001 |" in rendered
    assert "| 0120 |" in rendered
    assert rendered.count("\n| 0") >= 120
    assert "## 100-book segment coverage" in rendered
    assert "## Spiral review windows" in rendered
    assert "Grammar introductions checked:" in rendered
    assert "Vocabulary first appearances checked:" in rendered
    assert "grammar `1191`" not in rendered


def test_spiral_gap_check_does_not_fail_an_incomplete_terminal_horizon() -> None:
    books = tuple({"items": ()} for _number in range(30))

    gaps = _find_spiral_gaps(
        books,
        [(29, "0030", "new-item")],
        values_for_book=lambda book: book["items"],
    )

    assert gaps == []


def test_build_and_check_are_byte_deterministic(tmp_path: Path) -> None:
    project_root = write_valid_project(tmp_path)

    built = build_curriculum_outputs(project_root)
    checked = check_curriculum_outputs(project_root)

    assert built.current is True
    assert checked.current is True
    assert [path.name for path in built.paths] == [
        "level-0-master.md",
        "level-0-master.csv",
        "level-0-coverage-report.md",
    ]


def test_build_rejects_source_change_after_validation(tmp_path: Path) -> None:
    project_root = write_valid_project(tmp_path)
    source = project_root / "curriculum/level-0/master/0001-0100.yaml"

    def mutate_source() -> None:
        source.write_text(source.read_text(encoding="utf-8") + "\n", encoding="utf-8")

    with pytest.raises(CurriculumSourceChangedError):
        build_curriculum_outputs(project_root, before_replace=mutate_source)

    generated = project_root / "curriculum/level-0/generated"
    assert not (generated / "level-0-master.md").exists()
    assert not (generated / "level-0-master.csv").exists()
    assert not (generated / "level-0-coverage-report.md").exists()


def test_repository_curriculum_is_complete_valid_and_current() -> None:
    result = check_curriculum_outputs(PROJECT_ROOT)

    assert result.current is True
    assert result.report.valid is True
    assert result.report.master_book_count == 1200
    assert result.report.detailed_book_count == 100
