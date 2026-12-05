# Book 0002 v8 Video and Centralized YouTube Bundle Implementation Plan

> **Execution note (2026-12-05):** Tasks 1–4 are complete. Tasks 5–8 are
> superseded by `2026-12-05-books-0002-0010-schema3-rollout-and-book-0002-v8.md`
> after the owner expanded schema-3 migration to books `0002`–`0010`.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build book `0002` as an immutable, reviewed v8 graded-reader video and assemble complete local YouTube upload bundles for books `0001` and `0002` under one `output/youtube/` tree.

**Architecture:** Extend the existing versioned media pipeline with a schema-3 v8 initial-rollout lineage that binds the exact `assets_ready` baseline manifest. Add a separate deterministic YouTube bundler that verifies accepted manifest outputs, copy-ready tracked metadata, and collision-safe output installation without modifying canonical artifacts.

**Tech Stack:** Python 3.12, Pydantic 2, Typer, PyYAML, Pillow, ffmpeg/ffprobe, pytest, Ruff, mypy, Docker, VOICEVOX Nemo 0.26.0.

## Global Constraints

- Work only in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on `work/batch-0001`.
- Observation is managed by parent run `obs-20261205-194721-ec89b1`; no worker starts a child observation.
- Run every test, lint, type check, schema check, build, QA, commit, and push as a direct child of `caffeinate -i -m`.
- Maintain one tracked orchestration-scoped `caffeinate -i` assertion during multi-step execution and release it before every pause or final hand-off.
- Preserve every book `0001` legacy/v4/v5/v6/v7 byte and book `0002` baseline `manifest.json` byte.
- Build media only for book `0002`; do not generate media for books `0003`–`0010`.
- Use exactly `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`.
- Keep narrator card 10/style `10003`, Mina card 01/style `10005`, and Ken card 23/style `10000`; guided/vocabulary speed is `0.88`, listening speed is `0.96`.
- Do not commit MP4, WAV, rendered frames, contact sheets, Docker data, credentials, tokens, or `output/`.
- Do not upload or mutate YouTube. The owner reviews the final video before manual public publication.
- Commit each independently reviewable unit after its scoped verification and push the authorized WIP branch at interruption checkpoints.

---

### Task 1: Add v8 initial-rollout lineage and public publication state

**Files:**
- Modify: `src/jgr/audio.py`
- Modify: `src/jgr/cli.py`
- Modify: `src/jgr/media_pipeline.py`
- Modify: `src/jgr/manifest.py`
- Modify: `src/jgr/models.py`
- Modify: `schemas/catalog.schema.json`
- Modify: `schemas/manifest.schema.json`
- Test: `tests/test_audio.py`
- Test: `tests/test_cli.py`
- Test: `tests/test_manifest.py`
- Test: `tests/test_media_pipeline.py`
- Test: `tests/test_models.py`

**Interfaces:**
- Consumes: schema-3 `BookSpec`, schema-1 legacy `BuildManifest` in `assets_ready`, existing v4–v7 immutable media behavior.
- Produces: `MediaArtifactVersion` including `v8`; `required_book_schema("v8") == 3`; `predecessor_manifest(book_dir, "v8") == book_dir / "manifest.json"`; alternative terminal publication state `BuildState.YOUTUBE_PUBLIC`.

- [ ] **Step 1: Write failing v8 and public-state tests**

Add exact focused assertions:

```python
def test_v8_requires_schema_three() -> None:
    assert required_book_schema("v8") == 3


def test_v8_predecessor_is_assets_ready_baseline(tmp_path: Path) -> None:
    book_dir = tmp_path / "0002-aoi-kasa"
    assert predecessor_manifest(book_dir, "v8") == book_dir / "manifest.json"


def test_public_is_an_alternative_remote_terminal_state() -> None:
    manifest = BuildManifest(book_id="0002", state=BuildState.GITHUB_RECORDED)
    public = advance_manifest(manifest, BuildState.YOUTUBE_PUBLIC, evidence("remote"))
    assert public.state is BuildState.YOUTUBE_PUBLIC
```

In `tests/test_media_pipeline.py`, add v8 cases proving that schema 2, missing
baseline, baseline book mismatch, baseline state other than `assets_ready`,
baseline artifact version other than `legacy`, and mutation after validation
all fail before any Nemo call or versioned output installation. Snapshot the
baseline bytes plus all existing book `0001` versioned fixture bytes and assert
they remain unchanged after every failure.

- [ ] **Step 2: Run the focused tests and confirm RED**

Run:

```bash
caffeinate -i -m uv run pytest \
  tests/test_audio.py::test_v8_requires_schema_three \
  tests/test_media_pipeline.py -k 'v8 or public' \
  tests/test_manifest.py -k public \
  tests/test_cli.py -k v8 -q
```

Expected: v8 is rejected by the type/CLI/version gates and
`BuildState.YOUTUBE_PUBLIC` does not exist.

- [ ] **Step 3: Implement the minimal v8 and publication-state behavior**

Extend the media type and schema gate exactly as follows:

```python
MediaArtifactVersion = Literal["v4", "v5", "v6", "v7", "v8"]


def required_book_schema(artifact_version: MediaArtifactVersion) -> Literal[2, 3]:
    return 3 if artifact_version in {"v6", "v7", "v8"} else 2
```

Add `BuildState.YOUTUBE_PUBLIC = "youtube_public"` and replace the linear
publication tail with explicit next-state choices:

```python
VALID_NEXT_STATES = {
    BuildState.DRAFT: {BuildState.CONTENT_VALIDATED},
    BuildState.CONTENT_VALIDATED: {BuildState.STORYBOARD_READY},
    BuildState.STORYBOARD_READY: {BuildState.ASSETS_READY},
    BuildState.ASSETS_READY: {BuildState.AUDIO_QC_PASSED},
    BuildState.AUDIO_QC_PASSED: {BuildState.PREVIEW_RENDERED},
    BuildState.PREVIEW_RENDERED: {BuildState.FINAL_QC_PASSED},
    BuildState.FINAL_QC_PASSED: {BuildState.GITHUB_RECORDED},
    BuildState.GITHUB_RECORDED: {
        BuildState.YOUTUBE_UNLISTED,
        BuildState.YOUTUBE_PUBLIC,
    },
    BuildState.YOUTUBE_UNLISTED: set(),
    BuildState.YOUTUBE_PUBLIC: set(),
}
```

Keep media-manifest history ending at `final_qc_passed`. Add public to the
catalog's tracked states.

For v8, `predecessor_manifest` returns `manifest.json`. Generalize the one-read
predecessor validator with these exact expectations:

```python
expected = {
    "v6": (2, "v5", BuildState.FINAL_QC_PASSED),
    "v7": (2, "v6", BuildState.FINAL_QC_PASSED),
    "v8": (1, "legacy", BuildState.ASSETS_READY),
}[artifact_version]
```

Validate schema, book ID, artifact version, and state from one byte buffer, and
hash that same buffer. Treat v8 as a trusted predecessor everywhere v6/v7
currently receive same-buffer and final mutation checks. Extend the CLI help,
BadParameter message, diagnostics, and accepted version set to include v8.

- [ ] **Step 4: Export schemas and verify GREEN**

Run:

```bash
caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
caffeinate -i -m uv run pytest tests/test_audio.py tests/test_manifest.py \
  tests/test_models.py tests/test_cli.py tests/test_media_pipeline.py -q
caffeinate -i -m uv run ruff check src/jgr tests
caffeinate -i -m uv run mypy src/jgr
caffeinate -i -m uv run jgr schema check --project-root .
caffeinate -i -m git diff --check
```

Expected: all focused and regression checks pass; v4–v7 behavior is unchanged.

- [ ] **Step 5: Commit the version/state unit**

```bash
caffeinate -i -m git add src/jgr/audio.py src/jgr/cli.py src/jgr/media_pipeline.py \
  src/jgr/manifest.py src/jgr/models.py schemas/catalog.schema.json \
  schemas/manifest.schema.json tests/test_audio.py tests/test_cli.py \
  tests/test_manifest.py tests/test_media_pipeline.py tests/test_models.py
caffeinate -i -m git commit -m "feat: add v8 initial media rollout"
```

---

### Task 2: Promote book 0002 to reviewed schema-3 alignment

**Files:**
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/book.yaml`
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/narration.ja.txt`
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/script.ja.md`
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/storyboard.yaml`
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/translation.zh-TW.md`
- Modify: `books/level-0a/batch-0001/0002-aoi-kasa/vocabulary.md`
- Modify: `reports/batch-0001/0002-content-review.md`
- Test: `tests/test_models.py`
- Test: `tests/test_export.py`
- Test: `tests/test_validation.py`

**Interfaces:**
- Consumes: existing 17 story lines, five vocabulary entries, approved white-mark and office-entrance corrections.
- Produces: schema-3 book whose `compose_spoken_text(spans)` and `compose_romaji(spans)` exactly equal every canonical line and whose vocabulary spans compose surface, reading, and romaji.

- [ ] **Step 1: Add failing canonical book-0002 assertions**

Add a repository-backed test:

```python
def test_book_0002_uses_reviewed_schema_three_alignment() -> None:
    book = load_book(
        PROJECT_ROOT / "books/level-0a/batch-0001/0002-aoi-kasa/book.yaml"
    )
    assert book.schema_version == 3
    assert "白色記號" in book.summary_zh_tw
    assert "黃色記號" not in book.summary_zh_tw
    assert all(
        compose_spoken_text(line.spans) == line.spoken
        and compose_romaji(line.spans) == line.romaji
        for scene in book.scenes
        for line in scene.lines
    )
    s04_l01 = next(
        line for scene in book.scenes for line in scene.lines if line.id == "s04-l01"
    )
    assert s04_l01.display_text == "ケンは入口で雨を見ています。かさはありません。"
    assert s04_l01.spoken == "ケンはいりぐちであめをみています。かさはありません。"
    assert s04_l01.romaji == "Ken wa iriguchi de ame o mite imasu. kasa wa arimasen."
    assert s04_l01.translation_zh_tw == "健在入口處望著雨。他沒有傘。"
```

Add export and validation cases that reject a removed unit romaji, a final
`space_after: true`, and any drift between the canonical full-line romaji and
the joined unit romaji.

- [ ] **Step 2: Run the canonical tests and confirm RED**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_models.py -k book_0002 \
  tests/test_export.py -k schema_three tests/test_validation.py -k alignment -q
```

Expected: book `0002` is still schema 2 and the approved corrections are absent.

- [ ] **Step 3: Convert every line and vocabulary item**

Set `schema_version: 3`. For all 17 lines, assign whitespace-free `romaji` to
every span and use `space_after: true` only at the existing full-line romaji
word boundaries. Preserve each current `spoken` and `romaji` value except
`s04-l01`, which becomes:

```yaml
- id: s04-l01
  speaker: narrator
  spans:
    - {text: ケン, romaji: Ken, space_after: true}
    - {text: は, romaji: wa, space_after: true}
    - {text: 入口, reading: いりぐち, romaji: iriguchi, space_after: true}
    - {text: で, romaji: de, space_after: true}
    - {text: 雨, reading: あめ, romaji: ame, space_after: true}
    - {text: を, romaji: o, space_after: true}
    - {text: 見, reading: み, romaji: mi}
    - {text: て, romaji: te, space_after: true}
    - {text: い, romaji: i}
    - {text: ま, romaji: ma}
    - {text: す。, romaji: su., space_after: true}
    - {text: かさ, romaji: kasa, space_after: true}
    - {text: は, romaji: wa, space_after: true}
    - {text: あ, romaji: a}
    - {text: り, romaji: ri}
    - {text: ま, romaji: ma}
    - {text: せん。, romaji: sen.}
  spoken: ケンはいりぐちであめをみています。かさはありません。
  romaji: Ken wa iriguchi de ame o mite imasu. kasa wa arimasen.
  translation_zh_tw: 健在入口處望著雨。他沒有傘。
```

Add schema-3 `spans` to all five vocabulary records so they compose exactly:

```yaml
- {surface: かさ, reading: かさ, romaji: kasa, spans: [{text: かさ, romaji: kasa}]}
- {surface: 雨, reading: あめ, romaji: ame, spans: [{text: 雨, reading: あめ, romaji: ame}]}
- {surface: 持ち手, reading: もちて, romaji: mochite, spans: [{text: 持, reading: も, romaji: mo}, {text: ち, romaji: chi}, {text: 手, reading: て, romaji: te}]}
- {surface: 名札, reading: なふだ, romaji: nafuda, spans: [{text: 名, reading: な, romaji: na}, {text: 札, reading: ふだ, romaji: fuda}]}
- {surface: 笑います, reading: わらいます, romaji: waraimasu, spans: [{text: 笑, reading: わら, romaji: wara}, {text: い, romaji: i}, {text: ま, romaji: ma}, {text: す, romaji: su}]}
```

Retain each record's lemma, translation, and scene ID. Apply the approved
`白色記號` summary correction and update the content review with the schema-3
alignment and consistency-review evidence.

- [ ] **Step 4: Regenerate exports and verify content**

Run:

```bash
caffeinate -i -m uv run jgr validate \
  books/level-0a/batch-0001/0002-aoi-kasa --project-root . --json
caffeinate -i -m uv run jgr export \
  books/level-0a/batch-0001/0002-aoi-kasa --project-root . --json
caffeinate -i -m uv run jgr batch export \
  books/level-0a/batch-0001 --check --project-root . --json
caffeinate -i -m uv run pytest tests/test_models.py tests/test_export.py \
  tests/test_validation.py tests/test_alignment_render.py -q
caffeinate -i -m git diff --check
```

Expected: book `0002` is valid; all ten derived exports are current; all tests pass.

- [ ] **Step 5: Commit canonical content and exports**

```bash
caffeinate -i -m git add books/level-0a/batch-0001/0002-aoi-kasa \
  reports/batch-0001/0002-content-review.md tests/test_models.py \
  tests/test_export.py tests/test_validation.py
caffeinate -i -m git commit -m "content: align book 0002 for v8 media"
```

---

### Task 3: Build a deterministic centralized YouTube bundler

**Files:**
- Create: `src/jgr/youtube_bundle.py`
- Modify: `src/jgr/cli.py`
- Modify: `.gitignore`
- Test: `tests/test_youtube_bundle.py`
- Test: `tests/test_cli.py`

**Interfaces:**
- Consumes: final versioned `BuildManifest`, project root, external artifact root, tracked `youtube/<version>/title.txt`, and tracked `youtube/<version>/description.txt`.
- Produces: keyword-only `build_youtube_bundle` returning `YouTubeBundleResult` and CLI `jgr youtube bundle`.

- [ ] **Step 1: Write failing bundle tests**

Define the public interface in tests:

```python
result = build_youtube_bundle(
    book_dir=book_dir,
    project_root=project_root,
    artifact_root=artifact_root,
    output_root=project_root / "output/youtube",
    artifact_version="v8",
    visibility="public",
)
assert result.bundle_dir == (
    project_root / "output/youtube/batch-0001/0002-aoi-kasa/v8"
)
assert {path.name for path in result.files} == {
    "0002-final-v8.mp4",
    "0002-thumbnail-v8.jpg",
    "0002-ja-v8.srt",
    "0002-zh-TW-v8.srt",
    "title.txt",
    "description.txt",
    "upload-checklist.md",
    "checksums.sha256",
}
```

Add cases for missing/duplicate required manifest outputs, wrong book/version,
non-final state, source size/hash drift, path traversal, symlinked sources,
blank or multiline title, internal markers in the public description,
identical bundle reuse, different-byte collision, extra-file collision,
stable checksum ordering, and no partially installed directory after failure.

- [ ] **Step 2: Run bundle tests and confirm RED**

```bash
caffeinate -i -m uv run pytest tests/test_youtube_bundle.py tests/test_cli.py -k youtube -q
```

Expected: import/CLI failures because the bundler does not exist.

- [ ] **Step 3: Implement the focused bundle module**

Create these types and signature:

```python
YouTubeVisibility = Literal["public", "unlisted"]


@dataclass(frozen=True)
class YouTubeBundleResult:
    book_id: str
    artifact_version: str
    visibility: YouTubeVisibility
    bundle_dir: Path
    files: tuple[Path, ...]
```

The exact callable signature is
`build_youtube_bundle(*, book_dir: Path, project_root: Path, artifact_root: Path, output_root: Path, artifact_version: str, visibility: YouTubeVisibility) -> YouTubeBundleResult`.

Load `book.yaml` and `manifest-<version>.json`; require matching book ID,
artifact version, and `final_qc_passed`. Resolve exactly one each of `final`,
`thumbnail`, `subtitle-ja`, and `subtitle-zh-TW`; external media resolves under
`artifact_root`, subtitles under `project_root`. Reject absolute/traversing or
symlinked paths and verify manifest size/SHA-256 before copying.

Read title and description from `book_dir / "youtube" / artifact_version`.
Require a single nonblank title line ending in one newline and a nonblank
description ending in one newline. Reject the same internal markers used by
`tests/test_youtube_description.py`.

Write the seven payload files in a private staging directory, generate
`checksums.sha256` over those seven files in filename order, fsync files and
the staging directory, then rename the complete directory into:

```python
output_root / book.batch / f"{book.id}-{book.slug}" / artifact_version
```

If the final directory exists, require the exact eight-name inventory and
byte-for-byte equality with the staged bundle; return it unchanged when equal,
otherwise raise `ArtifactCollisionError`. Add `/output/` to `.gitignore`.

- [ ] **Step 4: Add the CLI and verify GREEN**

Add
`youtube_app = typer.Typer(help="Assemble verified YouTube upload bundles.")`,
attach it as `youtube`, and implement:

```text
jgr youtube bundle BOOK_DIR \
  --artifact-root PATH \
  --output-root PATH \
  --artifact-version v7|v8 \
  --visibility public|unlisted \
  --project-root PATH \
  --json
```

Resolve all roots, call `build_youtube_bundle`, and emit the bundle directory,
visibility, eight relative filenames, and their SHA-256 values.

Run:

```bash
caffeinate -i -m uv run pytest tests/test_youtube_bundle.py tests/test_cli.py -q
caffeinate -i -m uv run ruff check src/jgr/youtube_bundle.py src/jgr/cli.py \
  tests/test_youtube_bundle.py tests/test_cli.py
caffeinate -i -m uv run mypy src/jgr
caffeinate -i -m git diff --check
```

- [ ] **Step 5: Commit the bundler**

```bash
caffeinate -i -m git add .gitignore src/jgr/youtube_bundle.py src/jgr/cli.py \
  tests/test_youtube_bundle.py tests/test_cli.py
caffeinate -i -m git commit -m "feat: assemble youtube upload bundles"
```

---

### Task 4: Add copy-ready metadata and public-publication documentation

**Files:**
- Create: `books/level-0a/batch-0001/0001-asa-desu/youtube/v7/title.txt`
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/youtube/v8/title.txt`
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/youtube/v8/description.txt`
- Create: `reports/batch-0001/0002-v8-youtube-metadata.md`
- Modify: `reports/batch-0001/0001-v7-youtube-metadata.md`
- Modify: `README.md`
- Modify: `docs/design.md`
- Modify: `tests/test_youtube_description.py`

**Interfaces:**
- Consumes: approved public-copy template and centralized bundle filenames.
- Produces: exact tracked title/description sources for both bundle versions; truthful public state documentation.

- [ ] **Step 1: Expand exact-copy tests and confirm RED**

Assert the title files are exactly:

```text
日文分級讀本 0A #0001｜あさです｜附羅馬字・繁中字幕
```

and:

```text
日文分級讀本 0A #0002｜あおい かさ｜附羅馬字・繁中字幕
```

Assert book `0002` description is exactly:

```text
我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《あおい かさ》是 Level 0A 的第 2 本日文分級讀本，適合剛開始學習日文的人。

建議學習方式：
① 跟著日文與羅馬字進行慢速引導閱讀
② 隱藏文字後再聽一次，練習理解
③ 最後複習本篇的重要單字

字幕：日文／繁體中文
配音：VOICEVOX Nemo
企劃・製作：Vincent Chou／Japanese Graded Readers

I am learning Japanese myself. This reader has not been professionally proofread, so it may contain errors. Please leave a comment with the timestamp if you notice anything that should be corrected.

#日文學習 #日本語 #分級讀本 #JapaneseGradedReader #VOICEVOX
```

Require one trailing newline and forbid internal metadata markers in both public
descriptions. Run the focused file and expect missing-file failures.

- [ ] **Step 2: Add metadata files and update publication documentation**

Create the exact title/description files. Record book `0002` visibility as
planned `public`, category `Education`, not made for kids, upload source paths,
caption paths, thumbnail path, and `not uploaded; owner review pending`.

Update book `0001` metadata with the verified public title, owner-confirmed v7
thumbnail, `ja` and `zh-TW` captions, public visibility, and the remaining
two-leading-space description warning. Do not claim byte-exact remote
description acceptance.

Update README and `docs/design.md` so build states branch after
`github_recorded` to either `youtube_unlisted` or `youtube_public`, v8 is the
initial rollout for books `0002`–`0010`, output bundles are local/ignored, and
manual owner review precedes public upload.

- [ ] **Step 3: Verify and commit metadata/documentation**

```bash
caffeinate -i -m uv run pytest tests/test_youtube_description.py \
  tests/test_youtube_bundle.py -q
caffeinate -i -m uv run ruff check tests/test_youtube_description.py
caffeinate -i -m git diff --check
caffeinate -i -m git add books/level-0a/batch-0001/0001-asa-desu/youtube/v7/title.txt \
  books/level-0a/batch-0001/0002-aoi-kasa/youtube/v8 \
  reports/batch-0001/0001-v7-youtube-metadata.md \
  reports/batch-0001/0002-v8-youtube-metadata.md README.md docs/design.md \
  tests/test_youtube_description.py
caffeinate -i -m git commit -m "docs: prepare public youtube metadata"
```

---

### Task 5: Run the source-only acceptance gate

**Files:**
- Create ignored evidence: `.superpowers/sdd/0002-v8-source-gate.md`
- No tracked changes expected unless verification exposes a defect.

**Interfaces:**
- Consumes: Tasks 1–4 commits.
- Produces: reviewed source state safe for a live Nemo/media build.

- [ ] **Step 1: Run the complete repository gate**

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

Expected: every command exits 0; all ten books validate and have current exports.

- [ ] **Step 2: Prove scope and immutable predecessors**

Compare book `0001`, books `0003`–`0010`, and book `0002/manifest.json`
against commit `1fc5269`. For book `0001`, require all 22 tracked paths present
at that baseline to remain byte-identical and allow exactly one new path:
`youtube/v7/title.txt`. Require that file to contain exactly the 73-byte UTF-8
line `日文分級讀本 0A #0001｜あさです｜附羅馬字・繁中字幕\n` with SHA-256
`27561fa78dccee9cbe92b876fb794cf3b8290eb48862151de56a831c16d612e1`;
no other new or changed book-`0001` path is allowed. Require non-vacuous zero
diffs for books `0003`–`0010` and book `0002/manifest.json`. Hash the actual
external book `0001` artifact inventory and the book `0002` illustration
inventory for the live-build baseline.

- [ ] **Step 3: Review the source gate**

Review the complete `1fc5269..HEAD` diff for exact v8 lineage, alternative
publication transitions, schema-3 alignment, output path safety, collision
handling, copy-ready metadata, no tracked binary, and protected-path evidence.
Resolve every Critical or Important finding before the live build.

---

### Task 6: Build and independently QA book 0002 v8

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
- Consumes: exact pinned Nemo image, accepted source gate, immutable `0002/manifest.json`, existing eight WebP illustrations.
- Produces: final-QC-passed v8 manifest/media with complete hashes, QA, subtitles, thumbnail, preview, final MP4, and original-resolution review evidence.

- [ ] **Step 1: Record pre-build protected inventories**

Under the durable artifact root, record sorted path/type/size/SHA-256 evidence
for every book `0001` artifact, book `0002/manifest.json`, book `0002` images,
and every tracked/external book `0002` non-v8 file. Require all inventories to
be nonempty before starting Nemo.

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
output URIs, and the exact baseline-manifest SHA in both lineage and inputs.

- [ ] **Step 4: Validate complete media and inventory**

Rehash every manifest output and require exact size/SHA-256. Run the focused
media/manifest/subtitle suites. Probe and fully decode the final video; require
1920×1080 H.264/yuv420p at 30 fps, AAC 48 kHz stereo, faststart, target
loudness, canonical duration, no forbidden black intervals, exact frame/audio
inventory, exact Japanese/Traditional Chinese SRTs, and 1280×720 thumbnail no
larger than 2 MB.

- [ ] **Step 5: Inspect original-resolution visual evidence**

Create durable evidence outside Git containing every guided-story cue and all
five vocabulary prompt/reveal pairs without downscaling the source frames.
Measure Japanese/furigana/romaji centres, bounds, wrapping, safe margins,
active/inactive colours, and hidden/revealed Chinese. Visually inspect umbrella
counts, green/white ownership marks, character continuity, the office entrance,
natural hands, and subtitle-safe areas. Record results and hashes in
`0002-v8-audio-video-review.md`.

- [ ] **Step 6: Prove immutability and engine-off reuse**

Recompute every Step 1 inventory and require zero changes outside new v8
namespaces and listed tracked outputs. Stop/remove `jgr-nemo-0002-v8`, verify
the endpoint is unavailable, rerun the identical media command, and require
verified reuse without an engine and without changing any v8 byte.

- [ ] **Step 7: Update catalog/docs and commit accepted tracked evidence**

Set only catalog book `0002` to `final_qc_passed` with its exact
`manifest-v8.json` path and SHA-256. Record that owner hearing review and
YouTube upload remain pending. Run focused tests plus full schema, lint, type,
and diff checks, then commit only tracked text/JSON/SRT files:

```bash
caffeinate -i -m git add books/level-0a/batch-0001/0002-aoi-kasa/manifest-v8.json \
  books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8 \
  reports/batch-0001/0002-v8-media-qa.json \
  reports/batch-0001/0002-v8-audio-video-review.md catalog/books.yaml \
  README.md docs/design.md
caffeinate -i -m git commit -m "media: complete book 0002 v8"
```

---

### Task 7: Assemble and verify both centralized upload bundles

**Files:**
- Local ignored: `output/youtube/batch-0001/0001-asa-desu/v7/**`
- Local ignored: `output/youtube/batch-0001/0002-aoi-kasa/v8/**`
- Modify: `reports/batch-0001/0002-v8-youtube-metadata.md`

**Interfaces:**
- Consumes: accepted book `0001` v7 and book `0002` v8 manifests/artifacts plus tracked metadata.
- Produces: two verified eight-file upload bundles; book `0002` review-before-publication hand-off.

- [ ] **Step 1: Build book 0001 and 0002 bundles**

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
all seven checksum lines, compare copied payload bytes to their canonical
sources, and confirm the checklist says public/Education/not-made-for-kids.
Run both commands a second time and require identical inode/size/hash inventory.
Confirm `git status --short --ignored` shows only ignored `output/` artifacts.

- [ ] **Step 3: Record the book 0002 bundle and commit metadata**

Add the final local bundle path, eight filenames, checksums, and owner-review
pending status to `0002-v8-youtube-metadata.md`. Do not record a video ID or
publication state.

```bash
caffeinate -i -m git add reports/batch-0001/0002-v8-youtube-metadata.md
caffeinate -i -m git commit -m "docs: record book 0002 upload bundle"
```

---

### Task 8: Run final acceptance, push, and hand off for owner review

**Files:**
- Update ignored ledger: `.superpowers/sdd/progress.md`
- No tracked changes unless review finds a defect.

**Interfaces:**
- Consumes: all reviewed source/media/bundle commits and live evidence.
- Produces: verified private remote branch and clickable book `0002` trial-view hand-off.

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

Also rehash all versioned book `0001` artifacts, book `0002` baseline/v8
artifacts, and both output bundles. Require a clean tracked worktree and no
running task-scoped Nemo container.

- [ ] **Step 2: Review the whole feature range**

Review `1fc5269..HEAD` for approved content changes only, complete schema-3
alignment, v8 same-buffer lineage, v4–v7 regressions, public state branching,
bundle path safety and atomicity, exact metadata, actual media QA, immutable
reuse, ignored binaries, and truthful pending-publication status. Fix every
Critical or Important finding and rerun all affected gates.

- [ ] **Step 3: Push and verify the authorized WIP branch**

```bash
caffeinate -i -m git push origin work/batch-0001:work/batch-0001
caffeinate -i -m git ls-remote origin refs/heads/work/batch-0001
```

Require remote SHA to equal local `HEAD`. Finish observation
`obs-20261205-194721-ec89b1` exactly once with aggregated evidence, then release
the tracked orchestration `caffeinate` assertion.

- [ ] **Step 4: Hand off for hearing and visual approval**

Provide clickable local paths to the book `0002` final MP4, preview, thumbnail,
Japanese and Traditional Chinese subtitles, v8 manifest, machine QA, full-size
visual evidence, human review, and centralized upload bundle. State the tested
commit/remote SHA, verification counts, that book `0001` and all baseline bytes
were preserved, that no YouTube mutation occurred, and that the owner should
approve or identify a timestamped correction before public upload.
