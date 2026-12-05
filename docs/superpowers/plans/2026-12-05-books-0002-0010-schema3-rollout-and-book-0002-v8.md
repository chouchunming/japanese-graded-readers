# Books 0002–0010 Schema-3 Rollout and Book 0002 v8 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Migrate books `0002`–`0010` to durable schema-3 per-unit alignment, then complete and hand off book `0002` as an immutable reviewed v8 video with centralized local YouTube upload bundles for books `0001` and `0002`.

**Architecture:** Add one small semantic-projection module and repository contract tests so alignment-only migrations cannot silently alter story meaning. Migrate books `0003`–`0006` and `0007`–`0010` as two independently reviewed content units, replace the obsolete zero-diff source gate with semantic and immutable-artifact gates, then resume the already implemented v8 media and YouTube-bundle workflow for book `0002`.

**Tech Stack:** Python 3.12, Pydantic 2, PyYAML, Typer, Pillow, ffmpeg/ffprobe, pytest, Ruff, mypy, Docker, VOICEVOX Nemo 0.26.0.

## Global Constraints

- Work only in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on `work/batch-0001`.
- Observation is managed by parent run `obs-20261205-220423-4522a5`; no worker starts a child observation.
- Run every test, lint, type check, schema check, export, build, QA, commit, and push as a direct child of `caffeinate -i -m`.
- Maintain one tracked orchestration-scoped `caffeinate -i` assertion during multi-step execution and release it before every pause or final hand-off.
- Commits `956f00b`, `c0b441a`, `744eea0`, and `0445a4a` are accepted completed units; do not rewrite them.
- Preserve every book `0001` legacy/v4/v5/v6/v7 byte and allow only the approved exact new `youtube/v7/title.txt` tracked path.
- Preserve every baseline `manifest.json`, illustration, historical artifact, and external-media byte for books `0002`–`0010`.
- For books `0003`–`0010`, change only `schema_version`, story `spans`, and new vocabulary `spans`; preserve every other canonical value exactly.
- Build media only for book `0002`; do not generate media for books `0003`–`0010`.
- Use exactly `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`.
- Keep narrator card 10/style `10003`, Mina card 01/style `10005`, and Ken card 23/style `10000`; guided/vocabulary speed is `0.88`, listening speed is `0.96`.
- Keep generated media under `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001` and upload-ready copies under ignored `output/youtube/`.
- Do not commit MP4, WAV, rendered frames, contact sheets, Docker data, credentials, tokens, or `output/`.
- Do not upload or mutate YouTube. The owner reviews the final book `0002` video before manual public publication.
- Commit each independently reviewable unit after scoped verification and independent review; push the authorized WIP branch at interruption checkpoints.

## Inputs already complete

- `956f00b`: v8 initial-rollout lineage and `youtube_public` state.
- `c0b441a`: reviewed book `0002` schema-3 alignment and approved white-mark/entrance corrections.
- `744eea0`: hardened deterministic centralized YouTube bundler.
- `0445a4a`: copy-ready public titles, descriptions, checklists, and truthful remote-state documentation.
- `2f31025`: approved expanded schema-3 rollout design.

---

### Task 1: Add a stable semantic-projection guard

**Files:**
- Create: `src/jgr/content_contract.py`
- Create: `tests/test_content_contract.py`

**Interfaces:**
- Consumes: validated `BookSpec` values from schema 2 or 3.
- Produces: `book_semantic_projection(book: BookSpec) -> dict[str, Any]` and `book_semantic_sha256(book: BookSpec) -> str`; both exclude only `schema_version`, story spans, and vocabulary spans.

- [ ] **Step 1: Write failing projection tests**

Create `tests/test_content_contract.py` with the accepted book `0002` as the real fixture. Assert the exact baseline hash and prove that only the approved migration fields are excluded:

```python
from __future__ import annotations

from pathlib import Path

from jgr.content_contract import book_semantic_projection, book_semantic_sha256
from jgr.io import load_book

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BOOK_PATH = PROJECT_ROOT / "books/level-0a/batch-0001/0002-aoi-kasa/book.yaml"
EXPECTED_SHA256 = "7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113"


def test_book_semantic_projection_has_stable_book_0002_hash() -> None:
    book = load_book(BOOK_PATH)
    assert book_semantic_sha256(book) == EXPECTED_SHA256


def test_projection_excludes_only_schema_and_alignment_fields() -> None:
    book = load_book(BOOK_PATH)
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    changed_first_span = first_line.spans[0].model_copy(update={"romaji": "ignored"})
    changed_line = first_line.model_copy(
        update={"spans": (changed_first_span, *first_line.spans[1:])}
    )
    changed_scene = first_scene.model_copy(
        update={"lines": (changed_line, *first_scene.lines[1:])}
    )
    first_word = book.vocabulary[0]
    changed_word_span = first_word.spans[0].model_copy(update={"romaji": "ignored"})
    changed_word = first_word.model_copy(
        update={"spans": (changed_word_span, *first_word.spans[1:])}
    )
    alignment_only = book.model_copy(
        update={
            "schema_version": 2,
            "scenes": (changed_scene, *book.scenes[1:]),
            "vocabulary": (changed_word, *book.vocabulary[1:]),
        }
    )
    assert book_semantic_projection(alignment_only) == book_semantic_projection(book)


def test_projection_preserves_composed_display_text() -> None:
    book = load_book(BOOK_PATH)
    first_scene = book.scenes[0]
    first_line = first_scene.lines[0]
    changed_first_span = first_line.spans[0].model_copy(update={"text": "誤"})
    changed_line = first_line.model_copy(
        update={"spans": (changed_first_span, *first_line.spans[1:])}
    )
    changed_scene = first_scene.model_copy(
        update={"lines": (changed_line, *first_scene.lines[1:])}
    )
    changed_book = book.model_copy(
        update={"scenes": (changed_scene, *book.scenes[1:])}
    )
    assert book_semantic_sha256(changed_book) != EXPECTED_SHA256


def test_projection_covers_last_story_line_and_last_vocabulary_item() -> None:
    book = load_book(BOOK_PATH)
    last_scene = book.scenes[-1]
    last_line = last_scene.lines[-1]
    changed_line = last_line.model_copy(update={"translation_zh_tw": "不可接受的變更"})
    changed_scene = last_scene.model_copy(
        update={"lines": (*last_scene.lines[:-1], changed_line)}
    )
    changed_story = book.model_copy(
        update={"scenes": (*book.scenes[:-1], changed_scene)}
    )
    last_word = book.vocabulary[-1]
    changed_word = last_word.model_copy(update={"translation_zh_tw": "不可接受的變更"})
    changed_vocabulary = book.model_copy(
        update={"vocabulary": (*book.vocabulary[:-1], changed_word)}
    )
    assert book_semantic_sha256(changed_story) != EXPECTED_SHA256
    assert book_semantic_sha256(changed_vocabulary) != EXPECTED_SHA256
```

- [ ] **Step 2: Run the focused test and confirm RED**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_content_contract.py -q
```

Expected: collection fails because `jgr.content_contract` does not exist.

- [ ] **Step 3: Implement the projection and digest**

Create `src/jgr/content_contract.py`:

```python
from __future__ import annotations

import hashlib
import json
from typing import Any, cast

from jgr.models import BookSpec


def book_semantic_projection(book: BookSpec) -> dict[str, Any]:
    projection = book.model_dump(mode="json")
    projection.pop("schema_version")
    vocabulary = cast(list[dict[str, Any]], projection["vocabulary"])
    for item in vocabulary:
        item.pop("spans")
    scenes = cast(list[dict[str, Any]], projection["scenes"])
    for scene_value, scene in zip(scenes, book.scenes, strict=True):
        lines = cast(list[dict[str, Any]], scene_value["lines"])
        for line_value, line in zip(lines, scene.lines, strict=True):
            line_value["display_text"] = line.display_text
            line_value.pop("spans")
    return projection


def book_semantic_sha256(book: BookSpec) -> str:
    payload = json.dumps(
        book_semantic_projection(book),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
```

- [ ] **Step 4: Run GREEN and static checks**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_content_contract.py tests/test_models.py -q
caffeinate -i -m uv run ruff check src/jgr/content_contract.py tests/test_content_contract.py
caffeinate -i -m uv run mypy src/jgr
caffeinate -i -m git diff --check
```

Expected: all commands exit 0 and the accepted hash is exact.

- [ ] **Step 5: Commit the guard after independent review**

```bash
caffeinate -i -m git add src/jgr/content_contract.py tests/test_content_contract.py
caffeinate -i -m git commit -m "test: guard batch book semantics"
```

---

### Task 2: Migrate books 0003–0006 to schema 3

**Files:**
- Create: `tests/test_batch_schema3_contract.py`
- Modify: `books/level-0a/batch-0001/0003-eki-de/book.yaml`
- Modify: `books/level-0a/batch-0001/0004-coffee-o-kudasai/book.yaml`
- Modify: `books/level-0a/batch-0001/0005-neko-wa-doko/book.yaml`
- Modify: `books/level-0a/batch-0001/0006-super-de/book.yaml`

**Interfaces:**
- Consumes: `book_semantic_sha256`, existing schema-3 `BookSpec` validation, and the exact schema-2 canonical values at commit `2f31025`.
- Produces: five contracted schema-3 books (`0002`–`0006`) with exact semantic and baseline-manifest hashes.

- [ ] **Step 1: Add the first repository-backed batch contracts**

Create `tests/test_batch_schema3_contract.py` with this complete first-batch
contract:

```python
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from jgr.alignment import (
    compose_display_text,
    compose_reading,
    compose_romaji,
    compose_spoken_text,
)
from jgr.content_contract import book_semantic_sha256
from jgr.io import load_book

BATCH_ROOT = Path(__file__).resolve().parents[1] / "books/level-0a/batch-0001"

BOOK_CONTRACTS = {
    "0002-aoi-kasa": (17, 5, "7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113", "a51d79ba6226ad9ea258cdec7db2b8a2d28ad1d7f9d85bcc475f4a04fa9601a8"),
    "0003-eki-de": (16, 5, "971f2dd56c1c32e00c3b236a09024db96f544ee44db752ab6babeaf795e220f1", "d108cd79c8b473c3bd99c788bc0679f3469785f29c79fcaddb38befb3c235149"),
    "0004-coffee-o-kudasai": (16, 5, "e7e2870da7dda75cba6eb6bdff79157447ed4ebb13e71d7cd6fe95befec3af7f", "48a6441e5a4e032ff507fc53ff5d2282591f1babef102ba01722468913bac892"),
    "0005-neko-wa-doko": (17, 5, "eef9df728765bd605b5523ed4ff3c73cd61c82349d3fd2226b05c794c8356280", "0713cac30d1f5ae3f2becf7d568e4330462d50fcb770d381047bfc6c5c832a58"),
    "0006-super-de": (17, 5, "a450230cf21b0192c1c6f7acf8b315749cbdd17b9390de20a21a5d5439f2fadd", "406b0876a4e200f89c53fa0a1a0c8174fb74a293c60e9bf2958c86306ffc1bee"),
}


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
```

`load_book` invokes model validation, so a kanji unit without a reading fails
before these assertions.

- [ ] **Step 2: Run the contracts and confirm RED**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_batch_schema3_contract.py -q
```

Expected: book `0002` passes; books `0003`–`0006` fail because they remain schema 2 and lack unit romaji/vocabulary spans.

- [ ] **Step 3: Convert the four canonical books**

For each of the four listed `book.yaml` files:

1. set `schema_version: 3`;
2. retain every non-alignment value byte-for-byte at the parsed-value level;
3. split existing visible spans only where a full-line romaji word boundary or reading boundary requires it;
4. add whitespace-free `romaji` to every unit;
5. set `space_after: true` only where joining unit romaji must insert an existing full-line space, never on the final unit;
6. retain kanji readings and add a reading to every newly split kanji unit;
7. add vocabulary spans that compose exactly to the existing surface, reading, and romaji.

After each individual book edit, run its validation before continuing:

```bash
for book_dir in \
  books/level-0a/batch-0001/0003-eki-de \
  books/level-0a/batch-0001/0004-coffee-o-kudasai \
  books/level-0a/batch-0001/0005-neko-wa-doko \
  books/level-0a/batch-0001/0006-super-de; do
  caffeinate -i -m uv run jgr validate "$book_dir" --project-root . --json || exit 1
done
```

Any line that cannot reconstruct the existing spoken Japanese and full-line
romaji is a stop condition; do not alter those canonical values to make the
test pass.

- [ ] **Step 4: Verify batch 1 content and unchanged exports**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_batch_schema3_contract.py \
  tests/test_content_contract.py tests/test_models.py tests/test_validation.py \
  tests/test_export.py tests/test_alignment_render.py -q
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 \
  --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 \
  --check --project-root . --json
caffeinate -i -m git diff --exit-code 2f31025 -- \
  books/level-0a/batch-0001/0003-eki-de/manifest.json \
  books/level-0a/batch-0001/0004-coffee-o-kudasai/manifest.json \
  books/level-0a/batch-0001/0005-neko-wa-doko/manifest.json \
  books/level-0a/batch-0001/0006-super-de/manifest.json
caffeinate -i -m git diff --check
```

Expected: contracts, validation, and export drift pass; only the four `book.yaml` alignment sources plus the new contract test are changed.

- [ ] **Step 5: Independently review and commit batch 1**

Review every unit boundary, particle, kanji reading, punctuation mark, romaji token, and word-space flag against the unchanged full-line fields. Resolve all Critical or Important findings, rerun Step 4, then commit:

```bash
caffeinate -i -m git add tests/test_batch_schema3_contract.py \
  books/level-0a/batch-0001/0003-eki-de/book.yaml \
  books/level-0a/batch-0001/0004-coffee-o-kudasai/book.yaml \
  books/level-0a/batch-0001/0005-neko-wa-doko/book.yaml \
  books/level-0a/batch-0001/0006-super-de/book.yaml
caffeinate -i -m git commit -m "content: align books 0003-0006 to schema 3"
```

---

### Task 3: Migrate books 0007–0010 to schema 3

**Files:**
- Modify: `tests/test_batch_schema3_contract.py`
- Modify: `books/level-0a/batch-0001/0007-kyou-wa-yasumi/book.yaml`
- Modify: `books/level-0a/batch-0001/0008-shashin-o-torimasu/book.yaml`
- Modify: `books/level-0a/batch-0001/0009-sanji-ni-kimasu/book.yaml`
- Modify: `books/level-0a/batch-0001/0010-aoi-shiori/book.yaml`

**Interfaces:**
- Consumes: the Task 2 contract test and the exact schema-2 canonical values at `2f31025`.
- Produces: a complete exact contract for all nine schema-3 books from `0002` through `0010`.

- [ ] **Step 1: Extend contracts and require complete rollout coverage**

Add these entries to `BOOK_CONTRACTS`:

```python
"0007-kyou-wa-yasumi": (17, 5, "4d51e83972bc26c7f2b292347e0d41ba7c88b35c24b08162c4a6c79b3675d6c5", "e6d33070a13b84f3d86c465894d4cbb8bfa3b66be3cf3b276568c540dcafc6b8"),
"0008-shashin-o-torimasu": (19, 5, "72ec7d96e0410d290c59ff3fb796251df8d52f6339e05d7db912be8a572a4a2b", "27c4e63dc217b5f8862e4d65ab7a266d263019133f7991a2c7867e506435a796"),
"0009-sanji-ni-kimasu": (20, 5, "fd911ac352e264ec2abd08f60c8c5ab2860b07a5e09d451d06c3d83af8d52596", "40bb9d3f2fe38cd6f1b8b8b8ffc54c7e61727730ba83be5bfb669ccdbc6d42c8"),
"0010-aoi-shiori": (19, 5, "803a0247551d36fab3cb8e76c699bcb6e75f62ee153ebcbbdf6f37463a1cf44d", "36e6ce0e8536ce728f3e4e4ff7cece4c019849c95e045f788dca4c36affdbc02"),
```

Add an exact discovery assertion so deleting or omitting any rollout book fails:

```python
def test_schema_three_rollout_covers_books_0002_through_0010() -> None:
    discovered = {
        path.parent.name
        for path in BATCH_ROOT.glob("*/book.yaml")
        if "0002" <= path.parent.name[:4] <= "0010"
    }
    assert discovered == set(BOOK_CONTRACTS)
```

- [ ] **Step 2: Run the extended contracts and confirm RED**

```bash
caffeinate -i -m uv run pytest tests/test_batch_schema3_contract.py -q
```

Expected: books `0002`–`0006` pass; books `0007`–`0010` fail on schema/alignment.

- [ ] **Step 3: Convert the four canonical books**

For each listed `book.yaml`, set schema 3, preserve every non-alignment value,
split visible spans only at required romaji/reading boundaries, add
whitespace-free unit romaji, set `space_after` only at existing full-line word
spaces, retain or add readings for all kanji units, and add vocabulary spans
that reconstruct the existing surface, reading, and romaji. Preserve all 75
existing story-line full values and 20 vocabulary records; only the approved
schema/alignment fields may differ from `2f31025`.

Validate all four exact directories immediately after editing:

```bash
for book_dir in \
  books/level-0a/batch-0001/0007-kyou-wa-yasumi \
  books/level-0a/batch-0001/0008-shashin-o-torimasu \
  books/level-0a/batch-0001/0009-sanji-ni-kimasu \
  books/level-0a/batch-0001/0010-aoi-shiori; do
  caffeinate -i -m uv run jgr validate "$book_dir" --project-root . --json || exit 1
done
```

- [ ] **Step 4: Verify the complete nine-book rollout**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_batch_schema3_contract.py \
  tests/test_content_contract.py tests/test_models.py tests/test_validation.py \
  tests/test_export.py tests/test_alignment_render.py tests/test_text_render.py \
  tests/test_vocabulary_render.py -q
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 \
  --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 \
  --check --project-root . --json
caffeinate -i -m git diff --exit-code 2f31025 -- \
  'books/level-0a/batch-0001/000[7-9]-*/manifest.json' \
  books/level-0a/batch-0001/0010-aoi-shiori/manifest.json
caffeinate -i -m git diff --check
```

Expected: all nine contracted books use schema 3; all ten batch books validate; all exports are current; every protected manifest is unchanged.

- [ ] **Step 5: Independently review and commit batch 2**

Review every unit boundary, particle, kanji reading, punctuation mark, romaji
token, and word-space flag against the unchanged full-line fields. Resolve all
Critical or Important findings, rerun Step 4, then commit:

```bash
caffeinate -i -m git add tests/test_batch_schema3_contract.py \
  books/level-0a/batch-0001/0007-kyou-wa-yasumi/book.yaml \
  books/level-0a/batch-0001/0008-shashin-o-torimasu/book.yaml \
  books/level-0a/batch-0001/0009-sanji-ni-kimasu/book.yaml \
  books/level-0a/batch-0001/0010-aoi-shiori/book.yaml
caffeinate -i -m git commit -m "content: align books 0007-0010 to schema 3"
```

---

### Task 4: Reconcile current documentation and run the source-only gate

**Files:**
- Modify: `README.md`
- Modify: `docs/design.md`
- Create: `reports/batch-0001/0002-0010-schema3-migration-review.md`
- Create ignored evidence: `.superpowers/sdd/0002-0010-schema3-source-gate.md`

**Interfaces:**
- Consumes: Tasks 1–3, completed original Tasks 1–4, baseline commit `2f31025`, and historical book/media evidence.
- Produces: truthful current documentation and reviewed source state safe for the live book-`0002` build.

- [ ] **Step 1: Update only current-state documentation**

Change `README.md` and `docs/design.md` to say:

- books `0002`–`0010` are schema 3 with per-unit romaji alignment;
- book `0001` has accepted v7 media;
- book `0002` is the v8 media target and remains media/publication pending until Task 5;
- books `0003`–`0010` have no generated media;
- the self-study/error-correction disclaimer remains required.

Do not rewrite historical reports that accurately describe an earlier schema-2 state. Create the migration review with the exact nine semantic hashes, nine baseline-manifest hashes, line/vocabulary counts, two independent review outcomes, export-drift result, and the statement that no professional Japanese review is claimed.

- [ ] **Step 2: Run the complete repository gate**

```bash
caffeinate -i -m uv sync --locked
caffeinate -i -m uv run pytest
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src/jgr
caffeinate -i -m uv run jgr schema check --project-root .
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 \
  --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 \
  --check --project-root . --json
caffeinate -i -m git diff --check
```

Expected: every command exits 0; all ten books validate; all nine rollout books satisfy exact schema-3 contracts; all exports are current.

- [ ] **Step 3: Prove protected paths and approved scope**

Require all 22 book-`0001` paths tracked at `1fc5269` to remain byte-identical.
Allow exactly one new book-`0001` path,
`youtube/v7/title.txt`, containing the 73-byte UTF-8 line
`日文分級讀本 0A #0001｜あさです｜附羅馬字・繁中字幕\n` with SHA-256
`27561fa78dccee9cbe92b876fb794cf3b8290eb48862151de56a831c16d612e1`.

For books `0003`–`0010`, require the diff from `2f31025` to contain exactly the
eight `book.yaml` files and prove through `book_semantic_sha256` that only
schema/alignment fields changed. Require all nine baseline manifests to match
the hashes in `tests/test_batch_schema3_contract.py`. Require zero tracked diff
for every illustration path and no tracked MP4, WAV, rendered frame, contact
sheet, credential, token, or `output/` path.

Hash the actual external book `0001` artifact inventory and book `0002`
illustration inventory for the live-build baseline. Store commands, counts,
sizes, root digests, and results in the ignored source-gate evidence file.

- [ ] **Step 4: Review the complete source range**

Review `1fc5269..HEAD` for exact v8 lineage, schema-3 semantic preservation,
alternative publication transitions, bundle path safety, collision handling,
copy-ready metadata, truthful documentation, protected-path evidence, and no
tracked binary. Resolve every Critical or Important finding and rerun all
affected commands.

- [ ] **Step 5: Commit the accepted current-state documentation**

```bash
caffeinate -i -m git add README.md docs/design.md \
  reports/batch-0001/0002-0010-schema3-migration-review.md
caffeinate -i -m git commit -m "docs: record books 0002-0010 schema 3 rollout"
```

---

### Task 5: Build and independently QA book 0002 v8

**Files:**
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/manifest-v8.json`
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8/ja.srt`
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8/zh-TW.srt`
- Create: `reports/batch-0001/0002-v8-media-qa.json`
- Create: `reports/batch-0001/0002-v8-audio-video-review.md`
- Modify: `catalog/books.yaml`
- Modify: `README.md`
- Modify: `docs/design.md`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/audio/0002/v8/**`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0002/v8/**`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0002/0002-preview-v8.mp4`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0002/0002-final-v8.mp4`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/thumbnails/0002-v8.jpg`

**Interfaces:**
- Consumes: accepted Task 4 source gate, exact pinned Nemo image, immutable `0002/manifest.json`, and eight existing WebP illustrations.
- Produces: final-QC-passed v8 manifest/media with complete hashes, QA, subtitles, thumbnail, preview, final MP4, and original-resolution review evidence.

- [ ] **Step 1: Record pre-build protected inventories**

Record sorted path/type/size/SHA-256 evidence for every book `0001` external artifact, book `0002/manifest.json`, book `0002` image, and every tracked/external book `0002` non-v8 file. Require every expected inventory to be nonempty before starting Nemo.

- [ ] **Step 2: Start and identify the pinned Nemo engine**

```bash
caffeinate -i -m docker run --rm -d \
  --name jgr-nemo-0002-v8 \
  -p 127.0.0.1:50121:50121 \
  voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262
caffeinate -i -m uv run jgr nemo inspect \
  --base-url http://127.0.0.1:50121 --json
```

Require engine version `0.26.0`, the exact image digest, and style IDs `10003`,
`10005`, and `10000` before synthesis.

- [ ] **Step 3: Build only book 0002 v8**

```bash
caffeinate -i -m uv run jgr media build \
  books/level-0a/batch-0001/0002-aoi-kasa \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --artifact-version v8 \
  --base-url http://127.0.0.1:50121 \
  --project-root . \
  --json
```

Require `book_id: 0002`, `artifact_version: v8`, `qa_passed: true`, only v8
output URIs, and the exact baseline-manifest SHA in lineage and inputs.

- [ ] **Step 4: Validate complete media and inventory**

Rehash every manifest output and require exact size/SHA-256. Run focused
media/manifest/subtitle tests. Probe and fully decode the final video; require
1920×1080 H.264/yuv420p at 30 fps, AAC 48 kHz stereo, faststart, target
loudness, canonical duration, no forbidden black intervals, exact frame/audio
inventory, exact Japanese/Traditional Chinese SRTs, and a 1280×720 thumbnail no
larger than 2 MB.

- [ ] **Step 5: Inspect original-resolution visual evidence**

Create durable evidence outside Git for every guided-story cue and all five
vocabulary prompt/reveal pairs without downscaling. Measure
Japanese/furigana/romaji centers, bounds, wrapping, safe margins,
active/inactive colors, and hidden/revealed Chinese. Visually inspect umbrella
counts, green/white ownership marks, character continuity, office entrance,
natural hands, and subtitle-safe areas. Record exact evidence hashes and results
in `0002-v8-audio-video-review.md`.

- [ ] **Step 6: Prove immutability and engine-off reuse**

Recompute every Step 1 inventory and require zero changes outside new v8
namespaces and listed tracked outputs. Stop/remove `jgr-nemo-0002-v8`, verify
the endpoint is unavailable, rerun the identical media command, and require
verified reuse without the engine and without changing any v8 byte.

- [ ] **Step 7: Update current state and commit accepted text evidence**

Set only catalog book `0002` to `final_qc_passed` with the exact
`manifest-v8.json` path and SHA-256. Record that owner review and YouTube upload
remain pending and books `0003`–`0010` remain unrendered. Run focused tests plus
full schema, Ruff, mypy, and diff checks, then commit only tracked text/JSON/SRT:

```bash
caffeinate -i -m git add books/level-0a/batch-0001/0002-aoi-kasa/manifest-v8.json \
  books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8 \
  reports/batch-0001/0002-v8-media-qa.json \
  reports/batch-0001/0002-v8-audio-video-review.md catalog/books.yaml \
  README.md docs/design.md
caffeinate -i -m git commit -m "media: complete book 0002 v8"
```

---

### Task 6: Assemble and verify centralized upload bundles

**Files:**
- Local ignored: `output/youtube/batch-0001/0001-asa-desu/v7/**`
- Local ignored: `output/youtube/batch-0001/0002-aoi-kasa/v8/**`
- Modify: `reports/batch-0001/0002-v8-youtube-metadata.md`

**Interfaces:**
- Consumes: accepted book `0001` v7 and book `0002` v8 manifests/artifacts plus tracked metadata.
- Produces: two verified eight-file upload bundles and a book-`0002` review-before-publication hand-off.

- [ ] **Step 1: Build both bundles**

```bash
caffeinate -i -m uv run jgr youtube bundle \
  books/level-0a/batch-0001/0001-asa-desu \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --output-root "$PWD/output/youtube" --artifact-version v7 \
  --visibility public --project-root . --json
caffeinate -i -m uv run jgr youtube bundle \
  books/level-0a/batch-0001/0002-aoi-kasa \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --output-root "$PWD/output/youtube" --artifact-version v8 \
  --visibility public --project-root . --json
```

- [ ] **Step 2: Verify inventory, checksums, and idempotence**

For each directory, require exactly eight regular nonsymlink files, validate
all seven checksum lines, compare copied payload bytes to canonical sources,
and confirm the checklist says public/Education/not-made-for-kids. Run both
commands a second time and require identical inode/size/hash inventories.
Confirm `git status --short --ignored` shows only ignored `output/` artifacts.

- [ ] **Step 3: Record and commit the book 0002 bundle**

Add the final local bundle path, eight filenames, checksums, and owner-review
pending status to `0002-v8-youtube-metadata.md`. Do not record a video ID or
publication state.

```bash
caffeinate -i -m git add reports/batch-0001/0002-v8-youtube-metadata.md
caffeinate -i -m git commit -m "docs: record book 0002 upload bundle"
```

---

### Task 7: Run final acceptance, push, and hand off for owner review

**Files:**
- Update ignored ledger: `.superpowers/sdd/progress.md`
- No tracked changes unless review finds a defect.

**Interfaces:**
- Consumes: all reviewed content, source-gate, media, and bundle commits plus live evidence.
- Produces: verified private remote WIP branch and clickable book-`0002` trial-view hand-off.

- [ ] **Step 1: Run fresh final gates**

```bash
caffeinate -i -m uv run pytest
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src/jgr
caffeinate -i -m uv run jgr schema check --project-root .
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 \
  --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 \
  --check --project-root . --json
caffeinate -i -m git diff --check
```

Rehash all versioned book `0001` artifacts, book `0002` baseline/v8 artifacts,
books `0003`–`0010` baseline manifests and images, and both output bundles.
Require a clean tracked worktree and no running task-scoped Nemo container.

- [ ] **Step 2: Review the whole feature range**

Review `1fc5269..HEAD` for approved content changes only, all nine schema-3
contracts, semantic hashes, v8 same-buffer lineage, v4–v7 regressions, public
state branching, bundle path safety and atomicity, exact metadata, actual media
QA, immutable reuse, ignored binaries, and truthful pending-publication state.
Resolve every Critical or Important finding and rerun all affected gates.

- [ ] **Step 3: Push and verify the authorized WIP branch**

```bash
caffeinate -i -m git push origin work/batch-0001:work/batch-0001
caffeinate -i -m git ls-remote origin refs/heads/work/batch-0001
```

Require remote SHA to equal local `HEAD`. Finish observation
`obs-20261205-220423-4522a5` exactly once with aggregated evidence, then release
the tracked orchestration `caffeinate` assertion.

- [ ] **Step 4: Hand off for hearing and visual approval**

Provide clickable local paths to the book `0002` final MP4, preview, thumbnail,
Japanese and Traditional Chinese subtitles, v8 manifest, machine QA, full-size
visual evidence, human review, and centralized upload bundle. State the tested
commit/remote SHA, verification counts, that books `0002`–`0010` are schema 3,
that historical/baseline bytes were preserved, that books `0003`–`0010` remain
unrendered, that no YouTube mutation occurred, and that the owner should approve
or identify a timestamped correction before public upload.
