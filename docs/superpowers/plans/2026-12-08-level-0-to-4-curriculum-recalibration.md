# Level 0 Active-Window Curriculum Recalibration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Enforce Level 0 release integrity, outline review, normalized recurrence, and active-window readiness; then reconcile and review the exact paused `0031`–`0040` authored content before declaring it eligible for a later media run.

**Scope boundary:** This does not enforce the whole Level 0–4 framework. Level 1–4 remain document-only designs, and general Level 0 sub-band length/core-vocabulary validators are deferred. A green result covers the current Level 0 `0001`–`0120` curriculum window and exact batch-`0004` content only.

**Architecture:** Keep policy in curriculum documents, outline evidence in versioned master rows, authored Japanese in canonical `book.yaml`, released identity in an append-only registry, and production authorization in immutable hash-bound review records. Structural validity, corpus readiness, and per-book authorization are independent gates. Media and YouTube entry points fail closed when exact current bytes lack matching approval.

**Tech stack:** Python 3.12, Pydantic 2, PyYAML, Typer, pytest, Ruff, mypy, deterministic Markdown/CSV generation, GitHub Actions.

## Non-negotiable constraints

- Use the owner's authorized `main` workflow; create no feature branch unless the owner changes that instruction.
- Preserve accepted IDs, canonical content, manifests, media, receipts, and any existing publication identity for `0001`–`0030`. A discovered error needs a separate versioned correction. Keep final-QC and published states distinct.
- Policy docs define policy; master YAML defines outline planning; `book.yaml` defines authored content; manifests define media evidence; Markdown/CSV/reports/schemas are derived.
- Never claim professional Japanese review without named evidence. Keep the self-study/error-correction disclosure.
- `production_ready` is a corpus gate, not authorization. Only a non-blocked review record matching the exact current book and master row authorizes production.
- Do no Level 1–4 catalog, schema, book, media, upload, or publication work here.
- Run every test, migration, schema operation, generator, lint, typecheck, or other computation under `caffeinate -i -m`.
- Commit each reviewed unit after scoped verification and push the private `main` checkpoint. If push fails, create and verify a durable bundle.
- Any substantive title, situation, pattern, grammar, vocabulary, type, role, or evidence change increments row `source_version` and records `revision_reason`; a schema-only migration may preserve them.

## Paused checkpoint identity

Do not restore this before Task 7:

```text
stash commit: 2a38f9b215a618da4cc6e4c94417f9a9a9577f46
message: checkpoint: batch 0004 authoring paused for curriculum review
verified bundle: /Users/vincent/Developer/japanese-graded-readers-checkpoints/2026-12-08-batch-0004-authoring-paused.bundle
contents: ten untracked schema-3 book.yaml files for 0031–0040 plus scripts/_author_batch0004.py
```

Refer to commit and message, not only mutable `stash@{0}`. Apply, verify, and retain the stash until restored content is committed, pushed, and read back.

---

### Task 1: Protect released identities with an append-only baseline

**Files:**
- Create: `catalog/released-books.yaml`
- Modify: `src/jgr/models.py`, `src/jgr/io.py`, `src/jgr/cli.py`, `src/jgr/curriculum.py`
- Create: `src/jgr/release_registry.py`
- Modify: `.github/workflows/ci.yml`
- Create: `tests/test_release_registry.py`
- Modify: `tests/test_curriculum.py`, `tests/test_cli.py`
- Regenerate: `schemas/release-registry.schema.json`

The registry initially contains exactly `0001`–`0030`. Each row stores `id`, `canonical_book_dir`, and `minimum_catalog_state` copied from its accepted catalog entry when appended. Existing rows are immutable. Git history records when each row was introduced.

- [ ] **Write failing tests first.** Cover catalog/book/final-manifest deletion while the registry row remains, a downgrade below the recorded state, removal or rebinding versus a base registry, missing current registry when base had one, and a valid append. Accept a versioned manifest correction that preserves the recorded floor. Delete `0030` in the reconciliation test so the old hard-coded `0001`–`0020` loop fails.

- [ ] **Confirm RED.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_release_registry.py tests/test_curriculum.py tests/test_cli.py -q
  ```

- [ ] **Implement models and pure history comparison.** Iterate the registry rows and verify sorted unique IDs, catalog identity and path, canonical book identity, current manifest hash and identity, and the recorded state floor. A versioned correction may advance the current manifest path if its evidence still satisfies that floor.

- [ ] **Add CLI and CI history gates.** Add `jgr release-registry validate --project-root .` and `check-history --base <sha>`. Fetch enough history; compare PRs with base SHA and pushes with `github.event.before`. A missing pre-baseline file may initialize once; a later missing file fails. Keep the check required in CI.

- [ ] **Create and verify the baseline.** Populate from current catalog truth; do not infer editorial/language status.

  ```bash
  caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
  caffeinate -i -m uv run pytest tests/test_release_registry.py tests/test_curriculum.py tests/test_cli.py -q
  caffeinate -i -m uv run python -m jgr.io --check-schemas schemas
  caffeinate -i -m uv run jgr release-registry validate --project-root .
  ```

- [ ] **Review, commit, push, and read back CI.**

  ```bash
  git add catalog/released-books.yaml .github/workflows/ci.yml src tests schemas
  git commit -m "feat: protect released book identities"
  git push origin main
  ```

---

### Task 2: Migrate curriculum sources to schema 2, outline evidence, and lemma IDs

**Files:**
- Modify: `src/jgr/curriculum_models.py`, `src/jgr/curriculum.py`, `src/jgr/curriculum_render.py`
- Modify: `tests/test_curriculum_models.py`, `tests/test_curriculum.py`, `tests/test_curriculum_render.py`
- Modify: all 12 `curriculum/level-0/master/*.yaml` and all 10 `curriculum/level-0/batches/*.yaml`
- Regenerate: both curriculum schemas and `curriculum/level-0/generated/*`

Bump `MasterSegment.schema_version` and `DetailedBatch.schema_version` from 1 to 2. Do not add required fields while claiming schema 1.

New master fields:

```text
outline_editorial_state: generated-outline | editorially-reviewed | legacy-released-pending-audit
vocabulary_lemma_ids: one stable ID per vocabulary_focus item
content_exception_lemma_ids: subset of vocabulary_lemma_ids excluded from the cumulative core
content_exception_rationale: nonblank rationale keyed by every content_exception_lemma_id
```

New detailed fields:

```text
vocabulary_review_lemma_ids: one stable ID per vocabulary_review item
known_word_lemma_ids: one stable ID per known_words item
```

Use persisted IDs `lemma|reading` with dictionary forms. Thus `行きます`/`行きました` map to `行く|いく`, while `箸|はし` and `橋|はし` remain distinct. Stop for manual resolution when ambiguous; never guess. A lemma's first non-exception occurrence is its core introduction. An exception never satisfies core introduction/recurrence and requires a row-local rationale; this makes the terminal no-new-core rule machine-checkable even before detailed rows exist.

- [ ] **Write failing tests.** Require schema 2 and all fields; equal surface/ID lengths; unique nonblank IDs; inflection/homograph cases; exception subset/key/rationale validation; exceptions excluded from core introduction/recurrence; master/detail agreement; exact new `MASTER_CSV_FIELDS` headers and values; generated output must not drop evidence.

- [ ] **Confirm RED.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum_models.py tests/test_curriculum.py tests/test_curriculum_render.py -q
  ```

- [ ] **Implement schema 2 and renderer changes.** Add `OutlineEditorialState`; preserve `PlanningState`. Persist resolved IDs so future validation does not silently change with tokenizer behavior. Update `MASTER_CSV_FIELDS`, list serialization, JSON schema, loaders, and reconciliation.

- [ ] **Migrate sources without inventing evidence.** Map `0001`–`0030` to `legacy-released-pending-audit`; map `0031`–`1200` to `generated-outline`. Catalog/final-QC/YouTube presence is not new-rubric editorial proof. Preserve row version/reason for this mechanical migration. Resolve every lemma ID explicitly. Initialize exception fields empty; do not retroactively label a first appearance as an exception without row-specific content evidence.

- [ ] **Regenerate twice and prove determinism.**

  ```bash
  caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
  caffeinate -i -m uv run jgr curriculum generate --project-root .
  caffeinate -i -m uv run jgr curriculum generate --project-root .
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  caffeinate -i -m uv run pytest tests/test_curriculum_models.py tests/test_curriculum.py tests/test_curriculum_render.py -q
  caffeinate -i -m uv run python -m jgr.io --check-schemas schemas
  ```

  Expected: structurally valid, generated output current, corpus not ready because audits are pending.

- [ ] **Review, commit, push, and read back CI.**

  ```bash
  git add src/jgr/curriculum_models.py src/jgr/curriculum.py src/jgr/curriculum_render.py tests curriculum/level-0 schemas
  git commit -m "feat: version level 0 outline evidence"
  git push origin main
  ```

---

### Task 3: Add exact-content review records and fail-closed production preflight

**Files:**
- Create: `src/jgr/content_review.py`, `tests/test_content_review.py`, `evidence/content-reviews/.gitkeep`
- Modify: `.github/workflows/ci.yml`
- Modify: `src/jgr/models.py`, `src/jgr/io.py`, `src/jgr/cli.py`
- Modify: `src/jgr/media_pipeline.py`, `src/jgr/youtube_bundle.py`, `src/jgr/youtube_upload.py`
- Modify: `scripts/upload_youtube.py`
- Modify: `tests/test_media_pipeline.py`, `tests/test_youtube_bundle.py`, `tests/test_youtube_upload.py`, `tests/test_cli.py`
- Regenerate: `schemas/content-review.schema.json`

Store an append-only review chain per exact source under `evidence/content-reviews/<book-id>/<book-sha256>/`. Name each record `<sequence>-<record-sha256>.yaml`; never overwrite it. A later review or revocation appends a record whose `previous_review_sha256` points to the prior head. Reject missing links, forks, duplicate sequences, chain truncation, and filename/content-hash mismatch. Required fields:

```text
schema_version, sequence, previous_review_sha256
book_id, book_path, book_schema_version, book_source_sha256
master_source_version, master_row_sha256, reviewed_at_utc, review_evidence
language_review: unreviewed | self-reviewed | professional-reviewed
production_decision: blocked | production-approved-with-disclosure | production-approved
disclosure_evidence
```

`book_source_sha256` hashes raw `book.yaml` bytes. Define `master_row_sha256` once as SHA-256 of the validated row's stable JSON serialization (all fields, JSON mode, sorted keys) and use that same helper in record creation and preflight; never hash ad hoc YAML formatting.

Enforce append-only history in Git and validate the chain links. Add `jgr content-review check-history --project-root . --base <revision>` to compare the committed base tree with `HEAD`. Run it in CI with sufficient Git history and the actual PR base SHA (using the PR merge checkout) or main-push `github.event.before`. An unavailable or non-ancestor base fails. Every review-record path present at the base must still exist with identical bytes. An existing exact-source directory can add a contiguous suffix extending its prior head. A new `<book-id>/<book-sha256>/` directory starts at sequence 1 with a null previous hash. Deletion, replacement, fork, or tail truncation fails even if an older approval would otherwise parse as a valid head. Production preflight compares the working-tree evidence paths and bytes with `HEAD` and refuses uncommitted approval evidence or a tracked deletion or modification. Production use requires an up-to-date private `main` checkout whose history check passed. Task 7 validates its newly committed batch locally before push, then verifies remote CI.

Full `production-approved` requires `professional-reviewed`. `production-approved-with-disclosure` may truthfully remain `unreviewed`/`self-reviewed` only with outline review, automated checks, and disclosure evidence.

- [ ] **Write failing tests.** Missing/blocked current head, broken/forked chain, book/schema/master mismatch, generated/legacy outline, unsupported full approval, missing disclosure, wrong record filename/hash, uncommitted evidence, tracked evidence deletion/modification, and overwrite must reject. An exact approved-with-disclosure/unreviewed committed head must pass. History tests must reject record deletion, byte replacement, fork, and tail truncation against a base tree while allowing a sequence-1 new exact-source chain or one valid extension. Add TOCTOU tests that independently mutate `book.yaml`, the master row, or the chain by appending a revocation after preflight; no state/artifact may advance. Add bundle/upload tests proving missing, stale, revoked, or mismatched authorization provenance rejects before any remote call.

- [ ] **Confirm RED.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_content_review.py tests/test_media_pipeline.py \
    tests/test_youtube_bundle.py tests/test_youtube_upload.py tests/test_cli.py -q
  ```

- [ ] **Implement one shared preflight and lease.** Resolve current book bytes, validated master-row hash, and current chain-head hash; return immutable verified evidence plus those three lease values or a typed error. Include all three in the media manifest input snapshot. Existing final/public evidence remains readable, but every new/resumed image/audio/video/upload mutation requires preflight.

- [ ] **Integrate all mutation entry points with compare-before-install.** New or resumed image generation, audio, preview/final render, and bundle export call the same preflight and stage output from snapshotted inputs. Before installing artifacts or advancing state, re-read the canonical book, recompute the validated master row, and resolve the current review-chain head. A mismatch discards staged output and leaves the previous committed state intact. Supported input writers and installation code must share the per-book lock during revalidation and installation. Bind the final manifest, `book.yaml` SHA-256, master-row SHA-256, and review-head SHA-256 into the YouTube bundle's checksummed inventory and fingerprint.

- [ ] **Revalidate upload authorization before each remote write.** `upload_bundle` requires fresh verification from `--project-root` in `scripts/upload_youtube.py`. Compare all three values before creating the receipt claim and before each remote write, including video insertion, thumbnail, captions, and any retried writes. Test a revocation after insertion and before the next write. Keep an accurate receipt for operations already accepted remotely, stop subsequent writes, and leave completion unset on failure. Read-only inspection may report missing approval.

- [ ] **Add history and read-only validation commands.** `jgr content-review validate --project-root . --range 0031-0040 --require-authorized` validates persisted current heads against canonical book/master hashes without mutation. Missing or stale evidence returns a nonzero exit with the book ID and reason. CI checks history from Task 3 onward. The actual `0031`–`0040` range is first required after the content checkpoint in Task 7.

- [ ] **Export and verify.**

  ```bash
  caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
  caffeinate -i -m uv run pytest tests/test_content_review.py tests/test_media_pipeline.py \
    tests/test_youtube_bundle.py tests/test_youtube_upload.py tests/test_cli.py -q
  caffeinate -i -m uv run python -m jgr.io --check-schemas schemas
  ```

- [ ] **Review, commit, push, and read back CI.** Run the committed-tree history check before push. Do not fabricate retrospective approvals for `0001`–`0030` merely to pass tests.

  ```bash
  git add .github/workflows/ci.yml src tests scripts/upload_youtube.py \
    evidence/content-reviews/.gitkeep schemas/content-review.schema.json
  git commit -m "feat: bind production approval to book content"
  caffeinate -i -m uv run jgr content-review check-history --project-root . --base HEAD^
  git push origin main
  ```

---

### Task 4: Separate structural validity from active-window readiness

**Files:**
- Modify: `src/jgr/curriculum.py`, `src/jgr/curriculum_render.py`, `src/jgr/cli.py`
- Modify: `tests/test_curriculum.py`, `tests/test_curriculum_render.py`, `tests/test_cli.py`
- Regenerate: `curriculum/level-0/generated/level-0-coverage-report.md`

The active horizon is explicitly `0001`–`0120`: it starts with released/canonical books and ends at the greatest detailed-plan ID. It is not merely the detailed-ID set `0021`–`0120`. A failed complete window ending by `0120` blocks even when introduced before `0021`.

Task 6 installs the terminal rule and migrates `1171`–`1200` together. Here, report incomplete corpus-end windows as deferred and preserve the generator's refusal to write on structural failure.

- [ ] **Write failing tests.** Cover structural error; active mature gap; a `0001` introduction; complete next-10 failure plus incomplete later window; failure ending after `0120` as warning; incomplete corpus-end window as deferred; generated/legacy active row as blocker; reviewed active row with no content approval not affecting corpus readiness.

- [ ] **Confirm RED.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum.py tests/test_curriculum_render.py tests/test_cli.py -q
  ```

- [ ] **Move typed recurrence findings into validation.** Emit one finding per failed/unmeasurable window with kind, introduced ID, persisted item ID, window (`next-10` or `books-11-to-30`), required/actual count, status (`failed` or `deferred`), and message. Never compare vocabulary surface strings.

- [ ] **Extend `CurriculumReport`.** Add `blocking_review_issues`, `deferred_review_issues`, `structurally_valid`, compatibility alias `valid`, and `production_ready = structurally_valid and no blockers`. Complete failed windows ending in the active horizon block regardless of introduction ID; later failures warn; incomplete windows defer. Any active row not `editorially-reviewed` blocks.

- [ ] **Make CLI/report output truthful.** Separately report structural validity, corpus readiness, errors, title similarity, blocking grammar/vocabulary gaps, future warnings, deferred windows, and outline-review blockers. Remove the misleading single `Review warnings` summary.

- [ ] **Regenerate twice and verify.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum.py tests/test_curriculum_render.py tests/test_cli.py -q
  caffeinate -i -m uv run jgr curriculum generate --project-root .
  caffeinate -i -m uv run jgr curriculum generate --project-root .
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  ```

  Expected: exit 0 with `current: true`, `structurally_valid: true` and `production_ready: false`. Record the typed blockers and deferred windows for Task 6.

- [ ] **Review, commit, push, and read back CI.**

  ```bash
  git add src/jgr/curriculum.py src/jgr/curriculum_render.py src/jgr/cli.py tests curriculum/level-0/generated
  git commit -m "feat: report active curriculum readiness"
  git push origin main
  ```

---

### Task 5: Migrate Level 0 band quotas without relabeling templates

**Files:**
- Modify: `src/jgr/curriculum.py`, `tests/test_curriculum.py`
- Modify: the nine 100-book master segments covering `0301`–`1200`
- Regenerate: `curriculum/level-0/generated/*`

Accepted per-ten targets:

```text
0A: 4 practical / 2 interpersonal / 2 story / 1 procedural / 1 informational; roles 6/3/1
0B: 3 practical / 2 interpersonal / 3 story / 1 procedural / 1 informational; roles 6/3/1
0C: 2 practical / 2 interpersonal / 4 story / 1 procedural / 1 informational; roles 7/2/1
0D: 1 practical / 1 interpersonal / 5 story / 1 procedural / 2 informational; roles 7/2/1
```

- [ ] **Write failing tests** for all bands; assert every mix sums to ten and former universal quotas fail for `0D`.

- [ ] **Confirm RED.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum.py -q
  ```

- [ ] **Implement band-keyed counters** while preserving stable issue codes and the tenth-book cumulative-story rule. Enable each new band rule in the same commit as that entire band's YAML migration. Keep the current rules for bands awaiting migration.

- [ ] **Editorially migrate these one-based positions:**

  ```text
  0B batches 0031–0060: position 9 practical -> story
  0C batches 0061–0090: positions 8/9 practical -> story; position 7 new -> reinforcement
  0D batches 0091–0120: position 5 practical -> story; position 7 interpersonal/new -> story/reinforcement;
                          position 8 practical -> informational; position 9 practical -> story
  ```

  Clear `new_grammar_ids` where a new role becomes reinforcement. Rewrite title/gloss/situation/pattern/tags/series relation whenever needed so type is true; never mechanically relabel an unchanged template. Increment source version/reason. Keep outline state `generated-outline` pending Task 6.

- [ ] **Review one 100-book segment at a time and commit by band.** Reject duplicate normalized title/situation, impossible pairing, inaccurate content types, or accidental grammar introduction. Before each of the 0B, 0C, and 0D commits, run focused tests and deterministic generation across the corpus with the matching validator. Push and read back each checkpoint.

---

### Task 6: Audit and repair the active `0001`–`0120` outline window

**Files:**
- Modify evidence/version only: master rows `0001`–`0030`
- Preserve semantic detail fields: `batch-0003-0021-0030.yaml`
- Modify as required: master/detail rows `0031`–`0120`
- Modify terminal policy rows as required: `curriculum/level-0/master/1101-1200.yaml` (`1171`–`1200` only)
- Modify: `src/jgr/curriculum.py`
- Modify: `tests/test_curriculum.py`, `tests/test_curriculum_render.py`
- Regenerate: `curriculum/level-0/generated/*`

For `0001`–`0030`, semantic planning fields are read-only. Evidence state/version may advance after audit, but recurrence repair occurs only in later unpublished rows. If a required window is wholly frozen and fails, leave it blocking and propose a separate versioned correction or explicit waiver; do not falsify history.

- [ ] **Record normalized baseline and desired acceptance test.** Assert structural validity, `production_ready`, and empty blockers, then run it RED and preserve the actual typed inventory. Do not hard-code old exact-string counts (`35`/`340`) after lemma migration.

- [ ] **Audit `0001`–`0030` read-only.** Compare canonical book, catalog, master, and detail where present. Check title/event truth, pattern fit, vocabulary support, type, neighbor difference, and cumulative arc. A passing row changes legacy state to reviewed with source-version/reason evidence; a failure remains legacy and blocks. Never infer from final media.

- [ ] **Audit `0031`–`0120` outlines.** Check title/event truth; plausible particles/object–verb pairing; content type; natural primary pattern; supportable vocabulary/lemma IDs; real nearby-book difference; independent cumulative arc. Update master/detail together, increment version/reason, and mark reviewed only after all checks. This is not professional review or exact-book approval.

- [ ] **Repair active recurrence only where editable.** Preserve first accepted occurrences; schedule two natural next-10 encounters and one different-context books-11-to-30 encounter; update surface and lemma-ID fields together; keep supported external content words; never copy event skeletons. Re-run after each ten-book unit and inspect typed blockers.

- [ ] **Terminal rule and source migration.** Add fixtures that reject a first core lemma or grammar ID in `1171`–`1200` and accept a documented content exception. Check actual first appearances (including `grammar_ids`), regardless of the role label. Change the three terminal batches `0118`–`0120` to the `9/0/1` role mix (nine reinforcement, zero new patterns, one cumulative story) while preserving the 0D type mix and tenth-book rule. Rewrite their existing new-pattern rows to reuse earlier grammar and clear `new_grammar_ids`. Remove avoidable vocabulary first appearances or persist only necessary, directly supported content lemmas in `content_exception_lemma_ids` with a row-specific rationale. Exceptions count neither toward the core ceiling nor toward core recurrence. Increment each changed row's source version and record its revision reason. Land the validator, source updates, and regenerated outputs together after structural verification. Keep the terminal rule and regression tests until cross-level Level 1 validation is available.

- [ ] **Run the gate honestly.**

  ```bash
  caffeinate -i -m uv run jgr curriculum generate --project-root .
  caffeinate -i -m uv run pytest tests/test_curriculum.py tests/test_curriculum_render.py -q
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  ```

  If immutable legacy gaps/audits remain, stop with `production_ready: false`; never weaken validation. If green, obtain spec/content reviews, commit ten-book audit checkpoints, push `main`, and verify remote CI before touching the stash.

---

### Task 7: Restore, reconcile, and authorize exact `0031`–`0040` content

**Precondition:** Task 6 is durably pushed, private remote/CI are verified, and corpus `production_ready` is true. Otherwise do not restore.

**Files restored/created:**
- `books/level-0a/batch-0004/0031-*/book.yaml` through `0040-*/book.yaml`
- `scripts/_author_batch0004.py`
- Immutable records under `evidence/content-reviews/0031/` through `0040/`

- [ ] **Verify recovery sources.** Confirm stash commit/message/third-parent file list and hashes; run `git bundle verify` on the durable bundle; ensure no overlapping user changes.

- [ ] **Apply by commit, never mutable ordinal, and do not drop.**

  ```bash
  git stash apply 2a38f9b215a618da4cc6e4c94417f9a9a9577f46
  ```

  Verify exactly ten expected books plus the authoring script match checkpoint hashes before editing.

- [ ] **Reconcile each authored book.** Check ID/batch/level/title/event/pattern/grammar role/vocabulary lemma IDs/characters/locations/schema-3 alignment/exceptions/0A length against current master/detail. The restored book inherits no old approval. Update canonical source as required, validate, and export deterministically.

- [ ] **Audit exact Japanese and story content.** Review every line for speaker fit, reference clarity, particle and object–verb plausibility, event progression, image support, translation alignment, and neighbor independence. Keep language status `unreviewed` unless genuine evidence supports more; preserve disclosure.

- [ ] **Write review evidence after final bytes.** Compute book and master hashes after all edits. Record `production-approved-with-disclosure` only for accepted exact bytes with complete evidence. Failed books stay blocked and keep the batch on hold.

- [ ] **Commit the reviewed batch locally.** Run the book/content-review tests, Ruff for the script, secret/media scans, and `git diff --check`. Commit the ten canonical sources, their review records, the reproducible authoring script if retained, and allowed derived text. Keep the stash and verified recovery bundle.

- [ ] **Check committed history and validate the persisted range directly.** Run both read-only checks before pushing. If either fails, keep production paused and fix the finding while the recovery sources remain available.

  ```bash
  caffeinate -i -m uv run jgr content-review check-history --project-root . --base HEAD^
  caffeinate -i -m uv run jgr content-review validate --project-root . \
    --range 0031-0040 --require-authorized
  ```

- [ ] **Push and read back.** Confirm private `main` contains the reviewed commit and CI history validation passes. Retain the stash and bundle until both checks pass. Do not generate media or mutate YouTube in this task.

---

### Task 8: Run final acceptance and issue the production handoff

- [ ] **Run focused contracts.**

  ```bash
  caffeinate -i -m uv run pytest tests/test_curriculum_plan_docs.py tests/test_release_registry.py \
    tests/test_content_review.py tests/test_curriculum_models.py tests/test_curriculum.py \
    tests/test_curriculum_render.py tests/test_cli.py -q
  caffeinate -i -m uv run python -m jgr.io --check-schemas schemas
  caffeinate -i -m uv run jgr release-registry validate --project-root .
  caffeinate -i -m uv run jgr content-review validate --project-root . \
    --range 0031-0040 --require-authorized
  caffeinate -i -m uv run jgr curriculum generate --project-root . --check --json
  ```

- [ ] **Run repository-wide gates.**

  ```bash
  caffeinate -i -m uv sync --frozen --dev
  caffeinate -i -m uv run ruff check .
  caffeinate -i -m uv run mypy src
  caffeinate -i -m uv run pytest
  caffeinate -i -m git diff --check
  ```

- [ ] **Audit scope/privacy/recovery.** Only intended code, tests, policy/source YAML, review evidence, schemas, and generated text are tracked. No MP4, WAV, OAuth material, client secret, engine binary, or uncompressed source image is added. Recovery remains available until remote authored-content readback.

- [ ] **Obtain two independent reviews.** First review spec compliance; then review code quality, migration safety, release history, recurrence truth, exact hash binding, and generated drift. Fix all Critical/Important findings and rerun affected gates.

- [ ] **Push/read back final `main`.** Verify local/remote SHA, private visibility, and CI. If push fails, create/verify a durable non-temporary bundle.

- [ ] **Issue precise decision.** Batch `0004` is eligible for a separate media run only if: release history passes; structural and corpus gates pass; every `0031`–`0040` outline is reviewed; each current book/master hash has a non-blocked matching review record; review status and disclosure are truthful; private main/CI are verified; and the owner still wants production resumed. Otherwise keep paused and name the exact book/gate. This plan creates no media or upload.

## Deferred follow-on work

- Automate general Level 0 sub-band character targets and cumulative vocabulary ceilings beyond the active batch acceptance check.
- Replace the temporary final-30 no-new-core rule only after reviewed Level 1 cross-level recurrence exists.
- Build Level 1, then Levels 2–4 schemas/catalogs/validators/content in separate plans; do not generate 5,200 placeholder rows.
- Validate long-form production economics and chapter audio policy with reader data before scaling Levels 3–4.
- Start optional expansion only after core usage evidence and a reviewed five-digit ID, append-only numbering migration.
