from __future__ import annotations

import csv
import hashlib
import io
import os
import tempfile
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from jgr.curriculum import (
    DETAIL_BATCH_RANGES,
    MASTER_SEGMENT_RANGES,
    CurriculumCorpus,
    CurriculumReport,
    load_level_zero_curriculum,
    validate_level_zero_curriculum,
)

OUTPUT_FILENAMES = (
    "level-0-master.md",
    "level-0-master.csv",
    "level-0-coverage-report.md",
)


class CurriculumValidationError(ValueError):
    def __init__(self, report: CurriculumReport) -> None:
        self.report = report
        codes = ", ".join(issue.code for issue in report.errors[:5])
        super().__init__(f"Curriculum validation failed: {codes}")


class CurriculumSourceChangedError(RuntimeError):
    pass


@dataclass(frozen=True)
class CurriculumOutputResult:
    paths: tuple[Path, ...]
    current: bool
    report: CurriculumReport


def _escape_markdown(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ").strip()


def render_master_markdown(corpus: CurriculumCorpus) -> str:
    lines = [
        "# 日文 0 級分級讀本總表",
        "",
        "| 編號 | 暫定書名 | 情境與學習重點 | 主要句型 |",
        "| --- | --- | --- | --- |",
    ]
    for book in sorted(corpus.master_books, key=lambda item: int(item.id)):
        lines.append(
            "| "
            + " | ".join(
                _escape_markdown(value)
                for value in (
                    book.id,
                    book.title_ja_provisional,
                    book.situation_learning_focus,
                    book.primary_sentence_pattern,
                )
            )
            + " |"
        )
    return "\n".join(lines) + "\n"


MASTER_CSV_FIELDS = (
    "id",
    "internal_level",
    "batch",
    "title_ja_provisional",
    "title_zh_gloss",
    "situation_learning_focus",
    "primary_sentence_pattern",
    "grammar_ids",
    "new_grammar_ids",
    "pattern_role",
    "vocabulary_focus",
    "content_type",
    "topic_tags",
    "planned_characters",
    "planned_locations",
    "series_relation",
    "planning_state",
    "source_version",
    "revision_reason",
)
LIST_FIELDS = {
    "grammar_ids",
    "new_grammar_ids",
    "vocabulary_focus",
    "topic_tags",
    "planned_characters",
    "planned_locations",
}


def _csv_value(field: str, value: Any) -> str | int:
    if field in LIST_FIELDS:
        return "|".join(str(item) for item in value)
    if value is None:
        return ""
    if hasattr(value, "value"):
        return str(value.value)
    if isinstance(value, int):
        return value
    return str(value)


def render_master_csv(corpus: CurriculumCorpus) -> str:
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=MASTER_CSV_FIELDS, lineterminator="\n")
    writer.writeheader()
    for book in sorted(corpus.master_books, key=lambda item: int(item.id)):
        writer.writerow(
            {
                field: _csv_value(field, getattr(book, field))
                for field in MASTER_CSV_FIELDS
            }
        )
    return output.getvalue()


def _find_spiral_gaps(
    books: tuple[Any, ...] | list[Any],
    introductions: list[tuple[int, str, str]],
    *,
    values_for_book: Callable[[Any], tuple[str, ...]],
) -> list[str]:
    gaps: list[str] = []
    for index, book_id, item in introductions:
        next_ten_window = books[index + 1 : index + 11]
        later_twenty_window = books[index + 11 : index + 31]
        missing: list[str] = []
        if len(next_ten_window) == 10:
            next_ten_count = sum(
                item in values_for_book(candidate) for candidate in next_ten_window
            )
            if next_ten_count < 2:
                missing.append(f"next-10={next_ten_count}/2")
        if len(later_twenty_window) == 20 and not any(
            item in values_for_book(candidate) for candidate in later_twenty_window
        ):
            missing.append("books-11-to-30=0/1")
        if missing:
            gaps.append(f"`{book_id}` `{item}` ({', '.join(missing)})")
    return gaps


def render_coverage_report(
    corpus: CurriculumCorpus,
    report: CurriculumReport,
) -> str:
    books = sorted(corpus.master_books, key=lambda item: int(item.id))
    by_batch: dict[str, list[Any]] = {}
    for book in books:
        by_batch.setdefault(book.batch, []).append(book)

    lines = [
        "# Level 0 curriculum coverage report",
        "",
        f"- Valid: {'yes' if report.valid else 'no'}",
        f"- Master books: {report.master_book_count}",
        f"- Detailed books: {report.detailed_book_count}",
        f"- Errors: {len(report.errors)}",
        f"- Review warnings: {len(report.warnings)}",
        "",
        "## Batch coverage",
        "",
        "| 批次 | 等級 | practical | interpersonal | story | procedural | informational | reinforcement | new | cumulative |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for batch in (f"{number:04d}" for number in range(1, 121)):
        batch_books = by_batch.get(batch, [])
        type_counts = Counter(book.content_type.value for book in batch_books)
        role_counts = Counter(book.pattern_role.value for book in batch_books)
        level = batch_books[0].internal_level.value if batch_books else "missing"
        lines.append(
            "| "
            + " | ".join(
                (
                    batch,
                    level,
                    str(type_counts["practical-daily"]),
                    str(type_counts["interpersonal"]),
                    str(type_counts["story"]),
                    str(type_counts["procedural"]),
                    str(type_counts["informational"]),
                    str(role_counts["reinforcement"]),
                    str(role_counts["new-pattern"]),
                    str(role_counts["cumulative"]),
                )
            )
            + " |"
        )

    lines.extend(
        (
            "",
            "## 100-book segment coverage",
            "",
            "| 範圍 | 等級 | 本數 | 主題數 | 句型數 | 詞彙數 | 角色數 | 地點數 |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        )
    )
    for start in range(1, 1201, 100):
        segment = [book for book in books if start <= int(book.id) <= start + 99]
        lines.append(
            "| "
            + " | ".join(
                (
                    f"{start:04d}–{start + 99:04d}",
                    segment[0].internal_level.value if segment else "missing",
                    str(len(segment)),
                    str(len({tag for book in segment for tag in book.topic_tags})),
                    str(len({item for book in segment for item in book.grammar_ids})),
                    str(len({item for book in segment for item in book.vocabulary_focus})),
                    str(len({item for book in segment for item in book.planned_characters})),
                    str(len({item for book in segment for item in book.planned_locations})),
                )
            )
            + " |"
        )

    grammar_introductions: list[tuple[int, str, str]] = []
    for index, book in enumerate(books):
        grammar_introductions.extend(
            (index, book.id, grammar_id) for grammar_id in book.new_grammar_ids
        )
    vocabulary_first_appearances: list[tuple[int, str, str]] = []
    seen_vocabulary: set[str] = set()
    for index, book in enumerate(books):
        for word in book.vocabulary_focus:
            if word not in seen_vocabulary:
                vocabulary_first_appearances.append((index, book.id, word))
                seen_vocabulary.add(word)

    grammar_gaps = _find_spiral_gaps(
        books,
        grammar_introductions,
        values_for_book=lambda book: book.grammar_ids,
    )
    vocabulary_gaps = _find_spiral_gaps(
        books,
        vocabulary_first_appearances,
        values_for_book=lambda book: book.vocabulary_focus,
    )
    lines.extend(
        (
            "",
            "## Spiral review windows",
            "",
            f"- Grammar introductions checked: {len(grammar_introductions)}",
            f"- Grammar review gaps: {len(grammar_gaps)}",
            f"- Vocabulary first appearances checked: {len(vocabulary_first_appearances)}",
            f"- Vocabulary review gaps: {len(vocabulary_gaps)}",
            "",
            "### Review-gap queue",
            "",
        )
    )
    all_gaps = [*(f"grammar {gap}" for gap in grammar_gaps), *(f"vocabulary {gap}" for gap in vocabulary_gaps)]
    if all_gaps:
        lines.extend(f"- {gap}" for gap in all_gaps[:200])
        if len(all_gaps) > 200:
            lines.append(f"- … {len(all_gaps) - 200} additional gaps omitted from this view.")
    else:
        lines.append("- None.")

    level_counts = Counter(book.internal_level.value for book in books)
    type_counts = Counter(book.content_type.value for book in books)
    topic_counts = Counter(tag for book in books for tag in book.topic_tags)
    grammar_counts = Counter(grammar for book in books for grammar in book.grammar_ids)
    vocabulary_counts = Counter(word for book in books for word in book.vocabulary_focus)
    character_counts = Counter(
        character for book in books for character in book.planned_characters
    )
    location_counts = Counter(location for book in books for location in book.planned_locations)

    def append_counter(title: str, counter: Counter[str], limit: int = 30) -> None:
        lines.extend(("", f"## {title}", "", "| 項目 | 次數 |", "| --- | ---: |"))
        for item, count in sorted(counter.items(), key=lambda pair: (-pair[1], pair[0]))[:limit]:
            lines.append(f"| {_escape_markdown(item)} | {count} |")

    append_counter("Sublevels", level_counts)
    append_counter("Content types", type_counts)
    append_counter("Topics", topic_counts)
    append_counter("Grammar", grammar_counts)
    append_counter("Vocabulary focus", vocabulary_counts)
    append_counter("Characters", character_counts)
    append_counter("Locations", location_counts)

    lines.extend(("", "## Validation errors", ""))
    if report.errors:
        lines.extend(f"- `{issue.code}`: {issue.message}" for issue in report.errors)
    else:
        lines.append("- None.")
    lines.extend(("", "## Similarity review queue", ""))
    if report.warnings:
        lines.extend(f"- `{issue.code}`: {issue.message}" for issue in report.warnings)
    else:
        lines.append("- None.")
    return "\n".join(lines) + "\n"


def _expected_curriculum_paths(project_root: Path) -> list[Path]:
    level_root = project_root / "curriculum/level-0"
    paths = [
        level_root / "master" / f"{start:04d}-{end:04d}.yaml"
        for start, end in MASTER_SEGMENT_RANGES
    ]
    paths.extend(
        level_root
        / "batches"
        / f"batch-{batch:04d}-{start:04d}-{end:04d}.yaml"
        for batch, start, end in DETAIL_BATCH_RANGES
    )
    return paths


def _source_paths(project_root: Path) -> tuple[Path, ...]:
    paths = _expected_curriculum_paths(project_root)
    catalog_path = project_root / "catalog/books.yaml"
    paths.append(catalog_path)
    catalog_data = yaml.safe_load(catalog_path.read_text(encoding="utf-8"))
    if not isinstance(catalog_data, dict) or not isinstance(catalog_data.get("books"), list):
        return tuple(paths)
    for entry in catalog_data["books"]:
        if not isinstance(entry, dict):
            continue
        book_id = entry.get("id")
        if not isinstance(book_id, str) or not "0001" <= book_id <= "0020":
            continue
        book_dir = entry.get("book_dir")
        manifest = entry.get("manifest")
        if isinstance(book_dir, str):
            paths.append(project_root / book_dir / "book.yaml")
        if isinstance(manifest, str):
            paths.append(project_root / manifest)
    return tuple(sorted(set(paths), key=lambda path: path.as_posix()))


def _snapshot(paths: tuple[Path, ...]) -> dict[str, str]:
    return {
        path.as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in paths
    }


def _load_and_validate(project_root: Path) -> tuple[CurriculumCorpus, CurriculumReport]:
    corpus = load_level_zero_curriculum(project_root / "curriculum/level-0")
    report = validate_level_zero_curriculum(corpus, project_root=project_root)
    if not report.valid:
        raise CurriculumValidationError(report)
    return corpus, report


def _render_outputs(
    corpus: CurriculumCorpus,
    report: CurriculumReport,
) -> tuple[tuple[str, str], ...]:
    return (
        ("level-0-master.md", render_master_markdown(corpus)),
        ("level-0-master.csv", render_master_csv(corpus)),
        ("level-0-coverage-report.md", render_coverage_report(corpus, report)),
    )


def build_curriculum_outputs(
    project_root: Path,
    *,
    before_replace: Callable[[], None] | None = None,
) -> CurriculumOutputResult:
    project_root = project_root.resolve(strict=True)
    source_paths = _source_paths(project_root)
    initial_snapshot = _snapshot(source_paths)
    corpus, report = _load_and_validate(project_root)
    rendered = _render_outputs(corpus, report)
    generated_dir = project_root / "curriculum/level-0/generated"
    generated_dir.mkdir(parents=True, exist_ok=True)
    temporary_paths: list[tuple[Path, Path]] = []
    try:
        for filename, payload in rendered:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=generated_dir,
                prefix=f".{filename}.",
                delete=False,
            ) as handle:
                handle.write(payload)
                handle.flush()
                os.fsync(handle.fileno())
                temporary_paths.append((Path(handle.name), generated_dir / filename))
        if before_replace is not None:
            before_replace()
        if _snapshot(source_paths) != initial_snapshot:
            raise CurriculumSourceChangedError(
                "Curriculum sources changed after validation; generated files were not replaced"
            )
        for temporary_path, destination in temporary_paths:
            temporary_path.replace(destination)
        return CurriculumOutputResult(
            paths=tuple(destination for _temporary, destination in temporary_paths),
            current=True,
            report=report,
        )
    finally:
        for temporary_path, _destination in temporary_paths:
            if temporary_path.exists():
                temporary_path.unlink()


def check_curriculum_outputs(project_root: Path) -> CurriculumOutputResult:
    project_root = project_root.resolve(strict=True)
    source_paths = _source_paths(project_root)
    initial_snapshot = _snapshot(source_paths)
    corpus, report = _load_and_validate(project_root)
    rendered = _render_outputs(corpus, report)
    generated_dir = project_root / "curriculum/level-0/generated"
    paths = tuple(generated_dir / filename for filename, _payload in rendered)
    current = all(
        path.is_file() and path.read_text(encoding="utf-8") == payload
        for path, (_filename, payload) in zip(paths, rendered, strict=True)
    )
    if _snapshot(source_paths) != initial_snapshot:
        raise CurriculumSourceChangedError("Curriculum sources changed during drift check")
    return CurriculumOutputResult(paths=paths, current=current, report=report)
