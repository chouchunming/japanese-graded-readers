from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from difflib import SequenceMatcher
from itertools import pairwise
from pathlib import Path
from typing import Any

import yaml
from pydantic import ValidationError

from jgr.curriculum_models import (
    ContentType,
    DetailedBatch,
    DetailedBookPlan,
    InternalLevel,
    MasterBookPlan,
    MasterSegment,
    PatternRole,
    PlanningState,
)
from jgr.io import load_book
from jgr.models import BuildManifest, BuildState, Catalog

MASTER_SEGMENT_RANGES: tuple[tuple[int, int], ...] = tuple(
    (start, start + 99) for start in range(1, 1201, 100)
)
DETAIL_BATCH_RANGES: tuple[tuple[int, int, int], ...] = tuple(
    ((start - 1) // 10 + 1, start, start + 9) for start in range(21, 121, 10)
)
EXPECTED_MASTER_IDS = frozenset(f"{number:04d}" for number in range(1, 1201))
EXPECTED_DETAIL_IDS = frozenset(f"{number:04d}" for number in range(21, 121))
CONTENT_TYPE_QUOTA = Counter(
    {
        ContentType.PRACTICAL_DAILY: 4,
        ContentType.INTERPERSONAL: 2,
        ContentType.STORY: 2,
        ContentType.PROCEDURAL: 1,
        ContentType.INFORMATIONAL: 1,
    }
)
PATTERN_ROLE_QUOTA = Counter(
    {
        PatternRole.REINFORCEMENT: 6,
        PatternRole.NEW_PATTERN: 3,
        PatternRole.CUMULATIVE: 1,
    }
)
CATALOG_TO_PLANNING_STATE: dict[BuildState, PlanningState] = {
    BuildState.DRAFT: PlanningState.APPROVED_FOR_WRITING,
    BuildState.CONTENT_VALIDATED: PlanningState.CONTENT_VALIDATED,
    BuildState.STORYBOARD_READY: PlanningState.CONTENT_VALIDATED,
    BuildState.ASSETS_READY: PlanningState.ASSETS_READY,
    BuildState.AUDIO_QC_PASSED: PlanningState.ASSETS_READY,
    BuildState.PREVIEW_RENDERED: PlanningState.ASSETS_READY,
    BuildState.FINAL_QC_PASSED: PlanningState.MEDIA_QC_PASSED,
    BuildState.GITHUB_RECORDED: PlanningState.PUBLICATION_READY,
    BuildState.YOUTUBE_UNLISTED: PlanningState.PUBLICATION_READY,
    BuildState.YOUTUBE_PUBLIC: PlanningState.PUBLISHED,
}
DETAILED_ACCEPTED_PLANNING_STATES = {
    PlanningState.CURRICULUM_VALIDATED,
    PlanningState.APPROVED_FOR_WRITING,
    PlanningState.CONTENT_VALIDATED,
    PlanningState.ASSETS_READY,
    PlanningState.MEDIA_QC_PASSED,
    PlanningState.PUBLICATION_READY,
    PlanningState.PUBLISHED,
}
MANIFEST_STATE_RANK: dict[BuildState, int] = {
    BuildState.DRAFT: 0,
    BuildState.CONTENT_VALIDATED: 1,
    BuildState.STORYBOARD_READY: 2,
    BuildState.ASSETS_READY: 3,
    BuildState.AUDIO_QC_PASSED: 4,
    BuildState.PREVIEW_RENDERED: 5,
    BuildState.FINAL_QC_PASSED: 6,
    BuildState.GITHUB_RECORDED: 7,
    BuildState.YOUTUBE_UNLISTED: 8,
    BuildState.YOUTUBE_PUBLIC: 9,
}


@dataclass(frozen=True)
class CurriculumIssue:
    code: str
    message: str
    book_ids: tuple[str, ...] = ()
    source: str | None = None


@dataclass(frozen=True)
class CurriculumCorpus:
    master_segments: tuple[MasterSegment, ...]
    detailed_batches: tuple[DetailedBatch, ...]
    source_paths: tuple[Path, ...] = ()
    load_issues: tuple[CurriculumIssue, ...] = ()

    @property
    def master_books(self) -> tuple[MasterBookPlan, ...]:
        return tuple(book for segment in self.master_segments for book in segment.books)

    @property
    def detailed_books(self) -> tuple[DetailedBookPlan, ...]:
        return tuple(book for batch in self.detailed_batches for book in batch.books)


@dataclass(frozen=True)
class CurriculumReport:
    errors: tuple[CurriculumIssue, ...]
    warnings: tuple[CurriculumIssue, ...]
    master_book_count: int
    detailed_book_count: int

    @property
    def valid(self) -> bool:
        return not self.errors


def _master_filename(start: int, end: int) -> str:
    return f"{start:04d}-{end:04d}.yaml"


def _detail_filename(batch: int, start: int, end: int) -> str:
    return f"batch-{batch:04d}-{start:04d}-{end:04d}.yaml"


def _read_yaml_mapping(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise TypeError("expected a YAML mapping")
    return data


def load_level_zero_curriculum(level_root: Path) -> CurriculumCorpus:
    master_segments: list[MasterSegment] = []
    detailed_batches: list[DetailedBatch] = []
    source_paths: list[Path] = []
    load_issues: list[CurriculumIssue] = []

    for start, end in MASTER_SEGMENT_RANGES:
        path = level_root / "master" / _master_filename(start, end)
        if not path.is_file():
            load_issues.append(
                CurriculumIssue(
                    code="master_file_missing",
                    message=f"Missing master segment {path.name}",
                    source=path.as_posix(),
                )
            )
            continue
        source_paths.append(path)
        try:
            master_segments.append(MasterSegment.model_validate(_read_yaml_mapping(path)))
        except (OSError, TypeError, ValueError, ValidationError) as exc:
            load_issues.append(
                CurriculumIssue(
                    code="master_file_invalid",
                    message=f"Invalid master segment {path.name}: {exc}",
                    source=path.as_posix(),
                )
            )

    for batch, start, end in DETAIL_BATCH_RANGES:
        path = level_root / "batches" / _detail_filename(batch, start, end)
        if not path.is_file():
            load_issues.append(
                CurriculumIssue(
                    code="detail_file_missing",
                    message=f"Missing detailed batch {path.name}",
                    source=path.as_posix(),
                )
            )
            continue
        source_paths.append(path)
        try:
            detailed_batches.append(DetailedBatch.model_validate(_read_yaml_mapping(path)))
        except (OSError, TypeError, ValueError, ValidationError) as exc:
            load_issues.append(
                CurriculumIssue(
                    code="detail_file_invalid",
                    message=f"Invalid detailed batch {path.name}: {exc}",
                    source=path.as_posix(),
                )
            )

    return CurriculumCorpus(
        master_segments=tuple(master_segments),
        detailed_batches=tuple(detailed_batches),
        source_paths=tuple(source_paths),
        load_issues=tuple(load_issues),
    )


def _expected_internal_level(number: int) -> InternalLevel:
    if number <= 300:
        return InternalLevel.ZERO_A
    if number <= 600:
        return InternalLevel.ZERO_B
    if number <= 900:
        return InternalLevel.ZERO_C
    return InternalLevel.ZERO_D


def _normalize_text(value: str) -> str:
    return re.sub(r"[^0-9a-z\u3040-\u30ff\u3400-\u9fff]+", "", value.casefold())


def _append_exact_duplicate_issues(
    books: tuple[MasterBookPlan, ...],
    *,
    field: str,
    code: str,
    errors: list[CurriculumIssue],
) -> None:
    grouped: dict[str, list[str]] = defaultdict(list)
    for book in books:
        grouped[_normalize_text(str(getattr(book, field)))].append(book.id)
    for normalized, ids in sorted(grouped.items()):
        if normalized and len(ids) > 1:
            errors.append(
                CurriculumIssue(
                    code=code,
                    message=f"Duplicate normalized {field}: {', '.join(ids)}",
                    book_ids=tuple(ids),
                )
            )


def _similarity_warnings(books: tuple[MasterBookPlan, ...]) -> list[CurriculumIssue]:
    warnings: list[CurriculumIssue] = []
    candidates = sorted(
        ((_normalize_text(book.title_ja_provisional), book.id) for book in books),
        key=lambda item: item[0],
    )
    for left, right in pairwise(candidates):
        left_text, left_id = left
        right_text, right_id = right
        if left_text == right_text or min(len(left_text), len(right_text)) < 4:
            continue
        ratio = SequenceMatcher(None, left_text, right_text).ratio()
        if ratio >= 0.92:
            warnings.append(
                CurriculumIssue(
                    code="similar_title_review",
                    message=f"Similar titles require review ({ratio:.2f}): {left_id}, {right_id}",
                    book_ids=(left_id, right_id),
                )
            )
    return warnings


def _validate_segment_metadata(
    corpus: CurriculumCorpus,
    errors: list[CurriculumIssue],
) -> None:
    actual_master = {
        (segment.range_start, segment.range_end) for segment in corpus.master_segments
    }
    expected_master = {
        (f"{start:04d}", f"{end:04d}") for start, end in MASTER_SEGMENT_RANGES
    }
    if actual_master != expected_master:
        errors.append(
            CurriculumIssue(
                code="master_segment_boundary_mismatch",
                message="Master segment boundaries do not match the twelve required ranges",
            )
        )

    actual_details = {
        (batch.batch, batch.range_start, batch.range_end) for batch in corpus.detailed_batches
    }
    expected_details = {
        (f"{batch:04d}", f"{start:04d}", f"{end:04d}")
        for batch, start, end in DETAIL_BATCH_RANGES
    }
    if actual_details != expected_details:
        errors.append(
            CurriculumIssue(
                code="detail_batch_boundary_mismatch",
                message="Detailed batch boundaries do not match batches 0003 through 0012",
            )
        )


def _validate_master_structure(
    books: tuple[MasterBookPlan, ...],
    errors: list[CurriculumIssue],
) -> None:
    ids = [book.id for book in books]
    if len(ids) != len(set(ids)) or set(ids) != EXPECTED_MASTER_IDS:
        errors.append(
            CurriculumIssue(
                code="master_id_set_mismatch",
                message="Master IDs must contain each value from 0001 through 1200 exactly once",
            )
        )

    books_by_batch: dict[str, list[MasterBookPlan]] = defaultdict(list)
    for book in books:
        number = int(book.id)
        expected_level = _expected_internal_level(number)
        if book.internal_level != expected_level:
            errors.append(
                CurriculumIssue(
                    code="internal_level_mismatch",
                    message=f"{book.id} must use internal level {expected_level.value}",
                    book_ids=(book.id,),
                )
            )
        expected_batch = f"{(number - 1) // 10 + 1:04d}"
        if book.batch != expected_batch:
            errors.append(
                CurriculumIssue(
                    code="batch_mismatch",
                    message=f"{book.id} must use batch {expected_batch}",
                    book_ids=(book.id,),
                )
            )
        books_by_batch[expected_batch].append(book)

    for batch in (f"{number:04d}" for number in range(1, 121)):
        batch_books = sorted(books_by_batch.get(batch, []), key=lambda book: book.id)
        if Counter(book.content_type for book in batch_books) != CONTENT_TYPE_QUOTA:
            errors.append(
                CurriculumIssue(
                    code="content_type_quota",
                    message=f"Batch {batch} does not have the required 4/2/2/1/1 type mix",
                    book_ids=tuple(book.id for book in batch_books),
                )
            )
        if Counter(book.pattern_role for book in batch_books) != PATTERN_ROLE_QUOTA:
            errors.append(
                CurriculumIssue(
                    code="pattern_role_quota",
                    message=f"Batch {batch} does not have the required 6/3/1 pattern mix",
                    book_ids=tuple(book.id for book in batch_books),
                )
            )
        if batch_books:
            last = batch_books[-1]
            if (
                last.pattern_role != PatternRole.CUMULATIVE
                or last.content_type != ContentType.STORY
            ):
                errors.append(
                    CurriculumIssue(
                        code="cumulative_story_position",
                        message=f"Batch {batch} must end with a cumulative story",
                        book_ids=(last.id,),
                    )
                )

    _append_exact_duplicate_issues(
        books,
        field="title_ja_provisional",
        code="duplicate_title",
        errors=errors,
    )
    _append_exact_duplicate_issues(
        books,
        field="situation_learning_focus",
        code="duplicate_situation_learning_focus",
        errors=errors,
    )


def _validate_detailed_window(
    corpus: CurriculumCorpus,
    master_by_id: dict[str, MasterBookPlan],
    errors: list[CurriculumIssue],
) -> None:
    details = corpus.detailed_books
    ids = [book.id for book in details]
    if len(ids) != len(set(ids)) or set(ids) != EXPECTED_DETAIL_IDS:
        errors.append(
            CurriculumIssue(
                code="detail_id_set_mismatch",
                message="Detailed IDs must contain each value from 0021 through 0120 exactly once",
            )
        )
    for detail in details:
        master = master_by_id.get(detail.id)
        if master is None:
            continue
        if tuple(detail.vocabulary_review) != tuple(master.vocabulary_focus):
            errors.append(
                CurriculumIssue(
                    code="detail_vocabulary_mismatch",
                    message=f"{detail.id} detailed vocabulary must match its master row",
                    book_ids=(detail.id,),
                )
            )
        if tuple(detail.new_grammar_ids) != tuple(master.new_grammar_ids):
            errors.append(
                CurriculumIssue(
                    code="detail_new_grammar_mismatch",
                    message=f"{detail.id} detailed new grammar must match its master row",
                    book_ids=(detail.id,),
                )
            )
        if not set(master.grammar_ids).issubset(detail.reviewed_grammar_ids):
            errors.append(
                CurriculumIssue(
                    code="detail_reviewed_grammar_mismatch",
                    message=f"{detail.id} omits a master grammar ID from reviewed grammar",
                    book_ids=(detail.id,),
                )
            )
        if detail.planned_characters != master.planned_characters:
            errors.append(
                CurriculumIssue(
                    code="detail_character_mismatch",
                    message=f"{detail.id} detailed characters differ from its master row",
                    book_ids=(detail.id,),
                )
            )
        if detail.planned_locations != master.planned_locations:
            errors.append(
                CurriculumIssue(
                    code="detail_location_mismatch",
                    message=f"{detail.id} detailed locations differ from its master row",
                    book_ids=(detail.id,),
                )
            )
        if master.planning_state not in DETAILED_ACCEPTED_PLANNING_STATES:
            errors.append(
                CurriculumIssue(
                    code="detail_planning_state_mismatch",
                    message=f"{detail.id} must be curriculum-validated after detailed acceptance",
                    book_ids=(detail.id,),
                )
            )


def _reconcile_existing_books(
    books_by_id: dict[str, MasterBookPlan],
    project_root: Path,
    errors: list[CurriculumIssue],
) -> None:
    catalog_path = project_root / "catalog/books.yaml"
    try:
        catalog_data = _read_yaml_mapping(catalog_path)
        catalog = Catalog.model_validate(catalog_data)
    except (OSError, TypeError, ValueError, ValidationError) as exc:
        errors.append(
            CurriculumIssue(
                code="catalog_invalid",
                message=f"Cannot validate catalog/books.yaml: {exc}",
                source=catalog_path.as_posix(),
            )
        )
        return

    entries = {entry.id: entry for entry in catalog.books}
    for number in range(1, 21):
        book_id = f"{number:04d}"
        master = books_by_id.get(book_id)
        entry = entries.get(book_id)
        if master is None or entry is None:
            errors.append(
                CurriculumIssue(
                    code="catalog_book_missing",
                    message=f"Existing book {book_id} is absent from curriculum or catalog",
                    book_ids=(book_id,),
                )
            )
            continue
        expected_state = CATALOG_TO_PLANNING_STATE[entry.state]
        if master.planning_state != expected_state:
            errors.append(
                CurriculumIssue(
                    code="catalog_state_mismatch",
                    message=(
                        f"{book_id} curriculum state {master.planning_state.value} does not match "
                        f"catalog state {entry.state.value}"
                    ),
                    book_ids=(book_id,),
                )
            )
        if master.title_ja_provisional != entry.title:
            errors.append(
                CurriculumIssue(
                    code="catalog_title_mismatch",
                    message=f"{book_id} curriculum title does not match the catalog",
                    book_ids=(book_id,),
                )
            )
        if entry.book_dir is None:
            errors.append(
                CurriculumIssue(
                    code="catalog_book_path_missing",
                    message=f"{book_id} catalog entry has no canonical book path",
                    book_ids=(book_id,),
                )
            )
            continue
        book_path = project_root / entry.book_dir / "book.yaml"
        try:
            canonical_book = load_book(book_path)
        except (OSError, ValueError, ValidationError) as exc:
            errors.append(
                CurriculumIssue(
                    code="canonical_book_invalid",
                    message=f"Cannot validate {book_id} canonical book: {exc}",
                    book_ids=(book_id,),
                    source=book_path.as_posix(),
                )
            )
            continue
        if canonical_book.id != book_id or canonical_book.title != entry.title:
            errors.append(
                CurriculumIssue(
                    code="canonical_book_identity_mismatch",
                    message=f"{book_id} canonical book identity differs from the catalog",
                    book_ids=(book_id,),
                )
            )

        if entry.manifest is None:
            errors.append(
                CurriculumIssue(
                    code="catalog_manifest_missing",
                    message=f"{book_id} catalog entry has no final-state manifest",
                    book_ids=(book_id,),
                )
            )
            continue
        manifest_path = project_root / entry.manifest
        try:
            manifest = BuildManifest.model_validate(
                json.loads(manifest_path.read_text(encoding="utf-8"))
            )
        except (OSError, ValueError, ValidationError) as exc:
            errors.append(
                CurriculumIssue(
                    code="catalog_manifest_invalid",
                    message=f"Cannot validate {book_id} final-state manifest: {exc}",
                    book_ids=(book_id,),
                    source=manifest_path.as_posix(),
                )
            )
            continue
        minimum_manifest_state = (
            BuildState.FINAL_QC_PASSED
            if entry.state
            in {
                BuildState.GITHUB_RECORDED,
                BuildState.YOUTUBE_UNLISTED,
                BuildState.YOUTUBE_PUBLIC,
            }
            else entry.state
        )
        if (
            manifest.book_id != book_id
            or MANIFEST_STATE_RANK[manifest.state]
            < MANIFEST_STATE_RANK[minimum_manifest_state]
        ):
            errors.append(
                CurriculumIssue(
                    code="manifest_final_state_mismatch",
                    message=(
                        f"{book_id} manifest identity or media gate is below the catalog's "
                        "required final-state evidence"
                    ),
                    book_ids=(book_id,),
                )
            )


def validate_level_zero_curriculum(
    corpus: CurriculumCorpus,
    *,
    project_root: Path | None = None,
) -> CurriculumReport:
    errors = list(corpus.load_issues)
    warnings: list[CurriculumIssue] = []
    books = corpus.master_books
    master_by_id = {book.id: book for book in books}

    _validate_segment_metadata(corpus, errors)
    _validate_master_structure(books, errors)
    _validate_detailed_window(corpus, master_by_id, errors)
    warnings.extend(_similarity_warnings(books))
    if project_root is not None:
        _reconcile_existing_books(master_by_id, project_root, errors)

    return CurriculumReport(
        errors=tuple(errors),
        warnings=tuple(warnings),
        master_book_count=len(books),
        detailed_book_count=len(corpus.detailed_books),
    )
