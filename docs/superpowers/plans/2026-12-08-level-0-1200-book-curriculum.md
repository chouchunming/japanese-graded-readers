# Level 0 1,200-Book Curriculum Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use
> checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a validated, deterministic Level 0 curriculum containing 1,200 concise book
outlines and production-ready plans for books `0021`–`0120`.

**Architecture:** Add focused immutable Pydantic curriculum models, a corpus loader/validator, and
an atomic deterministic renderer behind a new `jgr curriculum` CLI group. Twelve canonical master
YAML files and ten detailed-batch YAML files remain the only maintained curriculum source;
Markdown, CSV, coverage, and JSON schemas are derived and drift-checked.

**Tech Stack:** Python 3.12, Pydantic 2, PyYAML, Typer, pytest, Ruff, mypy.

## Global Constraints

- Master IDs are the strings `0001`–`1200`, divided into `0A`/`0B`/`0C`/`0D` at 300-book
  boundaries and 120 exact ten-book batches.
- Every batch has type mix `4/2/2/1/1` and pattern-role mix `6/3/1`; its tenth book is the
  cumulative story.
- Every master row has one to three grammar IDs and four to six vocabulary-focus items.
- Exactly books `0021`–`0120` have detailed 8–12-scene planning records.
- Existing books `0001`–`0020` must reconcile with canonical `book.yaml` and catalog state.
- YAML is canonical; generated Markdown, CSV, reports, and JSON schemas must be deterministic.
- Generated-file replacement must detect source changes between validation and replacement.
- Do not script books, generate media, upload, publish, commit, or push in this implementation.
- Run every test, schema export/check, lint, type check, and generation command as a direct child
  of `caffeinate -i -m`.

---

### Task 1: Immutable curriculum models and committed schemas

**Files:**
- Create: `src/jgr/curriculum_models.py`
- Modify: `src/jgr/io.py`
- Create: `tests/test_curriculum_models.py`
- Create: `schemas/curriculum-master.schema.json`
- Create: `schemas/curriculum-batch.schema.json`

**Interfaces:**
- Produces: `MasterBookPlan`, `MasterSegment`, `DetailedBookPlan`, `DetailedBatch`,
  `PlanningState`, `InternalLevel`, `ContentType`, and `PatternRole`.
- Extends: `jgr.io.SCHEMA_MODELS` with both curriculum schema filenames.

- [ ] **Step 1: Write failing model tests**

  Create fixtures in `tests/test_curriculum_models.py` and assert:

  ```python
  def test_master_book_rejects_removed_schema_book_version_or_state_fields() -> None:
      valid = make_master_book()
      for field in ("id", "source_version", "planning_state"):
          damaged = dict(valid)
          damaged.pop(field)
          with pytest.raises(ValidationError):
              MasterBookPlan.model_validate(damaged)

  def test_revision_reason_is_required_after_version_one() -> None:
      damaged = make_master_book(source_version=2, revision_reason=None)
      with pytest.raises(ValidationError, match="revision_reason"):
          MasterBookPlan.model_validate(damaged)

  def test_detailed_plan_requires_scene_anchors_and_vocabulary_bounds() -> None:
      damaged = make_detailed_book(scene_beats=make_scene_beats(7), vocabulary_review=("本",))
      with pytest.raises(ValidationError):
          DetailedBookPlan.model_validate(damaged)
  ```

- [ ] **Step 2: Run the focused tests and confirm they fail**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum_models.py -q
  ```

  Expected: collection fails because `jgr.curriculum_models` does not exist.

- [ ] **Step 3: Implement the immutable model layer**

  Define frozen, extra-forbidden models. Use exact enum values from the design and these public
  field shapes:

  ```python
  class MasterBookPlan(FrozenModel):
      id: str = Field(pattern=r"^\d{4}$")
      internal_level: InternalLevel
      batch: str = Field(pattern=r"^\d{4}$")
      title_ja_provisional: str
      title_zh_gloss: str
      situation_learning_focus: str
      primary_sentence_pattern: str
      grammar_ids: tuple[str, ...] = Field(min_length=1, max_length=3)
      new_grammar_ids: tuple[str, ...] = Field(max_length=1)
      pattern_role: PatternRole
      vocabulary_focus: tuple[str, ...] = Field(min_length=4, max_length=6)
      content_type: ContentType
      topic_tags: tuple[str, ...] = Field(min_length=1)
      planned_characters: tuple[str, ...] = Field(min_length=1)
      planned_locations: tuple[str, ...] = Field(min_length=1)
      series_relation: str | None = None
      planning_state: PlanningState
      source_version: int = Field(ge=1)
      revision_reason: str | None = None

  class MasterSegment(FrozenModel):
      schema_version: Literal[1] = 1
      range_start: str = Field(pattern=r"^\d{4}$")
      range_end: str = Field(pattern=r"^\d{4}$")
      books: tuple[MasterBookPlan, ...] = Field(min_length=100, max_length=100)

  class SceneBeat(FrozenModel):
      scene_id: str = Field(pattern=r"^s(?:0[1-9]|1[0-2])$")
      beat_zh_tw: str
      visual_anchor: str

  class DetailedBookPlan(FrozenModel):
      id: str = Field(pattern=r"^\d{4}$")
      summary_zh_tw: str
      scene_beats: tuple[SceneBeat, ...] = Field(min_length=8, max_length=12)
      primary_communicative_function: str
      vocabulary_review: tuple[str, ...] = Field(min_length=4, max_length=6)
      known_words: tuple[str, ...] = Field(min_length=1)
      lexical_exceptions: tuple[PlannedLexicalException, ...] = ()
      new_grammar_ids: tuple[str, ...] = Field(max_length=1)
      reviewed_grammar_ids: tuple[str, ...] = Field(min_length=1, max_length=3)
      planned_characters: tuple[str, ...] = Field(min_length=1)
      planned_locations: tuple[str, ...] = Field(min_length=1)
      expected_character_min: int = Field(ge=200, le=400)
      expected_character_max: int = Field(ge=200, le=400)
      nearby_book_relation: str
      risks: PlanningRisks
      originality_note: str

  class DetailedBatch(FrozenModel):
      schema_version: Literal[1] = 1
      batch: str = Field(pattern=r"^\d{4}$")
      range_start: str = Field(pattern=r"^\d{4}$")
      range_end: str = Field(pattern=r"^\d{4}$")
      books: tuple[DetailedBookPlan, ...] = Field(min_length=10, max_length=10)
  ```

  Add validators for blank strings, unique list values, role/new-grammar consistency, scene IDs,
  lexical-exception scene references, and min/max ordering.

- [ ] **Step 4: Register and export the schemas**

  Extend `SCHEMA_MODELS` with:

  ```python
  ("curriculum-master.schema.json", MasterSegment),
  ("curriculum-batch.schema.json", DetailedBatch),
  ```

  Then run:

  ```bash
  caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
  caffeinate -i -m uv run pytest tests/test_curriculum_models.py tests/test_models.py -q
  ```

  Expected: both commands pass and both new schemas exist.

### Task 2: Corpus loading, invariants, and catalog reconciliation

**Files:**
- Create: `src/jgr/curriculum.py`
- Create: `tests/test_curriculum.py`
- Create: `tests/fixtures/curriculum-valid/` with one synthetic complete corpus generated inside
  pytest fixtures rather than committed 1,200-row fixture data.

**Interfaces:**
- Produces: `CurriculumCorpus`, `CurriculumIssue`, `CurriculumReport`,
  `load_level_zero_curriculum(root: Path) -> CurriculumCorpus`, and
  `validate_level_zero_curriculum(corpus, *, project_root: Path) -> CurriculumReport`.
- Consumes: Task 1 models and the existing `Catalog`/`BookSpec` models.

- [ ] **Step 1: Write failing invariant tests**

  Build a valid 1,200-row corpus with pytest factories, then parameterize mutations for:

  ```python
  @pytest.mark.parametrize(
      ("mutation", "code"),
      [
          (drop_book("0731"), "master_id_set_mismatch"),
          (change_level("0301", "0A"), "internal_level_mismatch"),
          (change_batch("0111", "0010"), "batch_mismatch"),
          (drop_schema_version("0001-0100.yaml"), "master_file_invalid"),
          (change_source_version("0021", 0), "master_file_invalid"),
          (change_state("0001", "planned"), "catalog_state_mismatch"),
          (duplicate_title("0042", "0043"), "duplicate_title"),
          (break_type_quota("0007"), "content_type_quota"),
          (break_pattern_quota("0008"), "pattern_role_quota"),
          (drop_detail("0099"), "detail_id_set_mismatch"),
      ],
  )
  def test_corpus_mutations_fail(mutation: Mutation, code: str, corpus_root: Path) -> None:
      mutation(corpus_root)
      report = validate_level_zero_curriculum(
          load_level_zero_curriculum(corpus_root), project_root=corpus_root.parent
      )
      assert code in {issue.code for issue in report.errors}
  ```

  Add a positive test that warnings do not make `report.valid` false and that exact errors do.

- [ ] **Step 2: Run the focused tests and confirm they fail**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum.py -q
  ```

  Expected: import failure for `jgr.curriculum`.

- [ ] **Step 3: Implement exact discovery and deterministic loading**

  `load_level_zero_curriculum` must require the twelve exact master filenames and the ten exact
  detail filenames from the design. Parse with `yaml.safe_load`, validate through Pydantic, retain
  sorted source paths, and return structured load errors rather than skipping malformed files.

- [ ] **Step 4: Implement corpus-wide validation**

  Validate all numeric ranges, exact ID sets, per-batch quotas, tenth-book cumulative story,
  grammar/vocabulary bounds, exact normalized title/focus duplicates, detail/master agreement,
  scene anchors, series stand-alone notes, and the active detailed window. Use `difflib.SequenceMatcher`
  only to create similarity warnings at a documented threshold of `0.92`; exact duplicates remain
  errors.

- [ ] **Step 5: Implement existing-book reconciliation**

  Load `catalog/books.yaml`, validate it as `Catalog`, require rows `0001`–`0020` to match canonical
  book IDs and titles, and map catalog states exactly:

  ```python
  CATALOG_TO_PLANNING_STATE = {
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
  ```

  Require the tracked `book_dir/book.yaml` to exist and parse, and reject missing schema, book ID,
  source version, or final-state evidence. This behavior is covered by destructive mutation tests so
  later deletion of a gate fails CI.

- [ ] **Step 6: Run focused validation tests**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum.py tests/test_curriculum_models.py -q
  ```

  Expected: all tests pass.

### Task 3: Deterministic rendering and TOCTOU-safe replacement

**Files:**
- Create: `src/jgr/curriculum_render.py`
- Create: `tests/test_curriculum_render.py`

**Interfaces:**
- Produces: `render_master_markdown`, `render_master_csv`, `render_coverage_report`,
  `build_curriculum_outputs`, and `check_curriculum_outputs`.
- Consumes: a valid `CurriculumCorpus` and `CurriculumReport` from Task 2.

- [ ] **Step 1: Write failing rendering and race tests**

  Assert that Markdown contains all 1,200 IDs and the exact requested headers, CSV keeps IDs as
  four-character text, the report contains all 120 batches, and a second build is byte-identical.
  Add an injectable `before_replace` callback test:

  ```python
  def test_build_rejects_source_change_after_validation(valid_project: Path) -> None:
      def mutate_source() -> None:
          path = valid_project / "curriculum/level-0/master/0001-0100.yaml"
          path.write_text(path.read_text(encoding="utf-8") + "\n", encoding="utf-8")

      with pytest.raises(CurriculumSourceChangedError):
          build_curriculum_outputs(valid_project, before_replace=mutate_source)

      assert not (valid_project / "curriculum/level-0/generated/level-0-master.md").exists()
  ```

- [ ] **Step 2: Run tests and confirm they fail**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum_render.py -q
  ```

  Expected: import failure for `jgr.curriculum_render`.

- [ ] **Step 3: Implement pure renderers**

  Render the four-column Markdown table plus compact level/type/state columns, a complete quoted
  UTF-8 CSV, and the coverage report counters/warnings. Sort solely by numeric ID and serialize
  list fields with `|` in CSV.

- [ ] **Step 4: Implement snapshot and atomic replacement**

  Hash every canonical YAML file plus `catalog/books.yaml` and the 20 tracked `book.yaml` files
  before validation. Render all three outputs to sibling temporary files, fsync them, recompute the
  source snapshot immediately before replacement, and abort with no replacements if the snapshot
  differs. Replace only after every temporary output is complete. `--check` compares bytes and
  never writes.

- [ ] **Step 5: Run renderer tests**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum_render.py -q
  ```

  Expected: all tests pass.

### Task 4: Curriculum CLI

**Files:**
- Modify: `src/jgr/cli.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Produces: `jgr curriculum validate` and `jgr curriculum generate [--check]`.
- Consumes: Tasks 2 and 3 public interfaces.

- [ ] **Step 1: Write failing CLI tests**

  Assert JSON success and failure payloads for validation, successful generation, clean check, and
  drift exit code `1`. The success payload is:

  ```json
  {
    "valid": true,
    "master_books": 1200,
    "detailed_books": 100,
    "errors": [],
    "warnings": []
  }
  ```

- [ ] **Step 2: Run the CLI tests and confirm they fail**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_cli.py -k curriculum -q
  ```

  Expected: Typer reports no such command `curriculum`.

- [ ] **Step 3: Add the command group and stable payloads**

  Register `curriculum_app`, resolve `--project-root`, emit all validation issues in stable order,
  return exit code `1` for invalid or drifted data, and leave human output concise.

- [ ] **Step 4: Run focused CLI tests**

  Run:

  ```bash
  caffeinate -i -m uv run pytest tests/test_cli.py -k curriculum -q
  ```

  Expected: all selected tests pass.

### Task 5: Author the canonical 1,200-book master and next-100 detail window

**Files:**
- Create: `curriculum/level-0/master/0001-0100.yaml` through `1101-1200.yaml`
- Create: `curriculum/level-0/batches/batch-0003-0021-0030.yaml` through
  `batch-0012-0111-0120.yaml`

**Interfaces:**
- Consumes: Tasks 1–4 schemas and CLI.
- Produces: the only maintained Level 0 curriculum source.

- [ ] **Step 1: Reconcile books `0001`–`0020`**

  Populate their master rows from canonical titles, pattern maps, catalog states, and `book.yaml`
  evidence. Preserve their actual state mapping: currently published, media-QC-passed, or
  assets-ready as determined by the catalog at execution time.

- [ ] **Step 2: Author IDs `0021`–`1200` in 120 deliberate ten-book sets**

  Use controlled but varied situation matrices across home, food, shopping, transport, services,
  relationships, nature, culture, procedures, and information. Every row must carry a concrete
  Japanese title, Traditional Chinese gloss, situation/learning focus, primary sentence pattern,
  grammar plan, vocabulary focus, cast, setting, and originality metadata. Do not keep a seed
  generator as a competing source; any temporary bulk-authoring helper is removed after emitting
  the explicit YAML rows.

- [ ] **Step 3: Author detailed books `0021`–`0120`**

  Give each record 8–12 concrete scene beats with a visible anchor, communication goal, known and
  review vocabulary, new/review grammar, cast, setting, 200–400-character target, nearby-book
  relation, four risk notes, and an originality note. Set their source planning state to
  `curriculum-validated` only after the validator passes.

- [ ] **Step 4: Validate after each ten-book file**

  Run after each detailed batch and after each 100-book master segment:

  ```bash
  caffeinate -i -m uv run jgr curriculum validate --project-root . --json
  ```

  Expected while incomplete: only exact missing-range diagnostics. Expected after the final file:
  `valid: true`, `master_books: 1200`, and `detailed_books: 100`.

- [ ] **Step 5: Review similarity warnings**

  For each warning, compare the complete situation, learning focus, sentence pattern, and planned
  visual sequence. Rewrite noun-only remixes or overly close outlines; retain justified recurring
  patterns only when the context and learning purpose differ.

### Task 6: Generate and lock derived planning views

**Files:**
- Create: `curriculum/level-0/generated/level-0-master.md`
- Create: `curriculum/level-0/generated/level-0-master.csv`
- Create: `curriculum/level-0/generated/level-0-coverage-report.md`
- Modify: `tests/test_curriculum.py`

**Interfaces:**
- Consumes: the accepted canonical corpus.
- Produces: reviewable owner-facing artifacts and drift regression coverage.

- [ ] **Step 1: Generate all derived outputs**

  Run:

  ```bash
  caffeinate -i -m uv run jgr curriculum generate --project-root . --json
  ```

  Expected: three paths and `current: true` in the JSON payload.

- [ ] **Step 2: Add repository-data regression tests**

  Add tests that load the real repository corpus and assert exact counts, schema versions, source
  versions, catalog mapping for `0001`–`0020`, terminal-state protection, and generated-file
  freshness. These tests deliberately fail if a future edit removes schema, book, version, or
  final-state enforcement.

- [ ] **Step 3: Prove deterministic no-drift regeneration**

  Run twice:

  ```bash
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  ```

  Expected: both report `current: true` and create no Git diff.

### Task 7: Full verification and clean handoff

**Files:**
- Verify all files above; do not create release or upload artifacts.

**Interfaces:**
- Produces: a verified uncommitted implementation ready for owner review.

- [ ] **Step 1: Run schema and generated drift gates**

  ```bash
  caffeinate -i -m uv run jgr schema check --project-root . --json
  caffeinate -i -m uv run jgr curriculum validate --project-root . --json
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  ```

  Expected: schemas current, curriculum valid, generated files current.

- [ ] **Step 2: Run static checks and full tests**

  ```bash
  caffeinate -i -m uv run ruff check .
  caffeinate -i -m uv run mypy src
  caffeinate -i -m uv run pytest
  ```

  Expected: all commands pass.

- [ ] **Step 3: Run repository hygiene checks**

  ```bash
  caffeinate -i -m git diff --check
  git status --short
  ```

  Expected: no whitespace errors; only intended source, schema, test, curriculum, spec, plan, and
  generated-view changes appear. No MP4, WAV, credential, token, image, receipt, or OAuth file is
  present.

- [ ] **Step 4: Hand off without external side effects**

  Report the exact artifact paths, verification results, warning count, and Git status. Do not
  commit, push, merge, upload, or publish without a new explicit owner instruction.
