# Book 0001 Immutable v7 Correction Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce a fully reproducible immutable v7 revision of book `0001` whose manifest tracks both alignment source files, while preserving every legacy, v4, v5, and v6 byte and leaving books `0002`–`0010` untouched.

**Architecture:** Extend the existing version-generic media pipeline to admit v7, require schema 3, and bind v7 to the exact tracked v6 manifest. Keep all media semantics unchanged. Build into a new v7 namespace, independently verify the complete artifact inventory and original-resolution frames, then point the catalog to v7 only after every gate passes.

**Tech Stack:** Python 3.12, Pydantic, Typer, Pillow, ffmpeg/ffprobe, pytest, Ruff, mypy, Docker, Voicevox Nemo 0.26.0.

## Global Constraints

- Work only in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on `work/batch-0001`.
- Every test, build, QA, lint, type check, schema check, commit, and push must be a direct child of `caffeinate -i -m`.
- Observation is managed by parent run `obs-20261205-064051-65f748`; no worker starts a child observation.
- Existing legacy, v4, v5, and v6 tracked or external artifacts are immutable. Never delete, replace, or rewrite them.
- V7 supersedes the exact tracked `manifest-v6.json`; manifest format remains schema 2, while the book remains schema 3.
- V7 must track `src/jgr/alignment.py` and `src/jgr/alignment_render.py` in `input_sha256`.
- Build only book `0001`. Books `0002`–`0010` remain byte-identical and unrendered.
- Use exactly `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`.
- Do not change content, voices, speeds, cue order, layout, subtitles, media targets, or duration semantics.
- Do not upload to YouTube and do not claim owner hearing approval.
- Do not commit generated binary media. Commit the v7 manifest, SRT files, machine QA JSON, human review report, catalog, and documentation only after live QA passes.

---

### Task 1: Add immutable v7 pipeline and CLI support

**Files:**
- Modify: `src/jgr/audio.py`
- Modify: `src/jgr/cli.py`
- Modify: `src/jgr/media_pipeline.py`
- Modify: `tests/test_audio.py`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_media_pipeline.py`

**Interfaces:**
- Consumes: schema-3 book `0001`, immutable `manifest-v6.json`, complete `_manifest_input_paths` from commit `c32193a`.
- Produces: `MediaArtifactVersion` accepting v7; `required_book_schema("v7") == 3`; `predecessor_manifest(..., "v7") == manifest-v6.json`; validated exact predecessor hash; v7-only namespace behavior.

- [ ] **Step 1: Write failing v7 tests**

Add focused tests that assert:

```python
assert required_book_schema("v7") == 3
assert predecessor_manifest(book_dir, "v7") == book_dir / "manifest-v6.json"
```

Add CLI and pipeline cases proving v7 is accepted, schema 2 is rejected before
any engine call, the exact validated v6 bytes supply both lineage and the input
hash, and every generated URI contains the v7 namespace. Add a same-buffer
mutation regression equivalent to the v6 predecessor TOCTOU test. Add a fast
reuse regression proving mutation of either alignment source rejects v7 before
Nemo. Snapshot fixture v4/v5/v6 bytes and assert failed v7 builds cannot change
them.

- [ ] **Step 2: Verify RED**

Run the new focused tests under `caffeinate -i -m`. Expected: v7 is rejected by
the current Literal, CLI, and pipeline version gates, and predecessor behavior
does not yet point to v6.

- [ ] **Step 3: Implement the minimal v7 behavior**

Use these relationships:

```python
MediaArtifactVersion = Literal["v4", "v5", "v6", "v7"]

def required_book_schema(artifact_version: MediaArtifactVersion) -> Literal[2, 3]:
    return 3 if artifact_version in {"v6", "v7"} else 2

def predecessor_manifest(book_dir: Path, artifact_version: MediaArtifactVersion) -> Path:
    if artifact_version == "v7":
        return book_dir / "manifest-v6.json"
    if artifact_version == "v6":
        return book_dir / "manifest-v5.json"
    return book_dir / "manifest.json"
```

Generalize predecessor validation without weakening v6: v6 expects an exact
final v5 manifest; v7 expects an exact final v6 manifest. Validate and hash one
bytes buffer. Extend CLI help, diagnostics, version guards, audio/timeline
admission, and test helpers only as required. Do not change manifest schema or
media semantics.

- [ ] **Step 4: Verify GREEN and regressions**

Run the focused v7 cases, all audio/CLI/media-pipeline tests, Ruff, mypy, schema
drift, and `git diff --check`. Expected: v7 cases pass; every v4/v5/v6 case
remains green.

- [ ] **Step 5: Commit**

Commit only source and test changes:

```bash
caffeinate -i -m git commit -m "feat: add immutable v7 media builds"
```

---

### Task 2: Run the source-only v7 acceptance gate

**Files:**
- No tracked file changes expected.
- Create ignored evidence: `.superpowers/sdd/v7-task-2-report.md`

**Interfaces:**
- Consumes: Task 1 commit.
- Produces: a reviewed source state safe for the live build.

- [ ] **Step 1: Run the complete source gate**

Run locked dependency sync, full pytest, Ruff, mypy, schema drift, and
`git diff --check`. Validate all ten books and compare all five derived exports
per book to checked-in bytes.

- [ ] **Step 2: Prove untouched-book scope**

Diff the actual directories `0002-aoi-kasa`, `0003-eki-de`,
`0004-coffee-o-kudasai`, `0005-neko-wa-doko`, `0006-super-de`,
`0007-kyou-wa-yasumi`, `0008-shashin-o-torimasu`,
`0009-sanji-ni-kimasu`, and `0010-aoi-shiori` against
`f864c11485ded2c219933bffe73dc7acc9bc4545`. Require a non-vacuous zero diff.

- [ ] **Step 3: Independently review the evidence**

The reviewer checks commands, exit codes, exact paths, clean status, and
non-vacuous scope evidence. Do not proceed to a live build with any Critical or
Important finding.

---

### Task 3: Build and independently QA book 0001 v7

**Files:**
- Create: `books/level-0a/batch-0001/0001-asa-desu/manifest-v7.json`
- Create: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/ja.srt`
- Create: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/zh-TW.srt`
- Create: `reports/batch-0001/0001-v7-media-qa.json`
- Create: `reports/batch-0001/0001-v7-audio-video-review.md`
- Modify: `catalog/books.yaml`
- Modify: `README.md`
- Modify: `docs/design.md`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/**/v7/**`

**Interfaces:**
- Consumes: exact pinned Nemo image, Task 2 accepted source, immutable v6 manifest with SHA-256 `42db4dd48c39bfe82bd821e20c566e7769b5d3d6a1a1daea88c2c803bbaac2bf`.
- Produces: final-QC-passed v7 manifest and media, complete QA evidence, catalog entry pointing to the exact v7 manifest hash.

- [ ] **Step 1: Record immutable pre-build hashes**

Create durable evidence outside Git under the artifact root for every tracked
legacy/v4/v5/v6 manifest and every external file in legacy/v4/v5/v6
namespaces. Do not follow symlinks. Require the baseline to be nonempty and to
contain the exact v6 manifest hash above.

- [ ] **Step 2: Start and identify pinned Nemo**

Start one task-scoped container from the exact digest in Global Constraints.
Verify `/version`, image digest, narrator and Mina UUID/style IDs, and voice
speeds from `config/voice-cast.yaml` before synthesis.

- [ ] **Step 3: Build only book 0001 v7**

```bash
caffeinate -i -m uv run jgr media build books/level-0a/batch-0001/0001-asa-desu \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --artifact-version v7 --base-url http://127.0.0.1:50121 --project-root . --json
```

Require `state: final_qc_passed`, `artifact_version: v7`, only v7 output URIs,
the exact v6 predecessor hash, and input hashes for both alignment modules. No
manifest or media for books `0002`–`0010` may be created.

- [ ] **Step 4: Independently validate media and inventory**

Run the focused media/manifest suite, then enumerate every manifest output and
verify existence, exact size, and SHA-256. Re-probe the final video for
1920×1080, 30 fps, H.264/yuv420p, AAC 48 kHz stereo, faststart, 193-second
timeline, target loudness, full decode, and no forbidden black intervals.
Verify semantic frame and JA/zh-TW subtitle inventories against the canonical
timeline.

- [ ] **Step 5: Inspect original-resolution visual evidence**

Generate a labeled contact sheet without downscaling any evidence frame. Cover
all 16 guided-story cues and all five vocabulary prompt/reveal pairs. Record
centres, overlap, clipping, safe margins, active/inactive palette, hidden
Chinese, shortest/longest lines, kana, kanji, particles, punctuation, long
vowels, sokuon, names, inseparable `今日/きょう/kyō`, and the separate
`大/丈/夫` units. Record every result in the v7 human review report.

- [ ] **Step 6: Prove immutability and offline reuse**

Recompute the legacy/v4/v5/v6 baseline and require an empty diff. Stop and
remove Nemo. Run the identical v7 build command and require fast reuse without
an engine. Recompute all v7 hashes and require zero changes.

- [ ] **Step 7: Update tracked status only after all gates pass**

Point only book `0001` to `manifest-v7.json` and its exact hash. State that v6
is an immutable historical candidate superseded because its source snapshot
was incomplete; v7 is the current reproducible per-unit alignment pilot;
books `0002`–`0010` remain schema 2 and unrendered; hearing approval is
pending; YouTube is unpublished.

Run full pytest, Ruff, mypy, schema drift, and `git diff --check`, then commit
only the listed tracked text/JSON files:

```bash
caffeinate -i -m git commit -m "media: complete book 0001 v7 pilot"
```

- [ ] **Step 8: Independently review source and live artifacts**

The reviewer checks the complete task diff and actual external artifacts,
including every output hash, predecessor/input provenance, old-version
immutability, original-resolution frames, offline reuse, Git scope, clean
container/worktree state, no YouTube publication, and pending hearing approval.
Fix every Critical or Important finding and repeat the full review.

---

### Task 4: Run final acceptance and hand off the v7 pilot

**Files:**
- Update ignored ledger: `.superpowers/sdd/progress.md`
- No tracked changes unless final review requires fixes.

**Interfaces:**
- Consumes: reviewed Tasks 1–3 and all live evidence.
- Produces: verified remote branch and owner hearing-review handoff.

- [ ] **Step 1: Run fresh final gates**

Run full pytest, Ruff, mypy, schema drift, ten-book validation, ten-book export
drift, non-vacuous books `0002`–`0010` baseline diff, `git diff --check`, and
clean-status checks.

- [ ] **Step 2: Run a broad whole-branch review**

Review the entire branch from `f864c11485ded2c219933bffe73dc7acc9bc4545`
through HEAD. Confirm schema-3 content, per-unit layout, v6/v7 lineage,
complete input provenance, immutable artifacts, media QA, documentation,
scope, and publication state. Fix all Critical and Important findings in one
review wave and re-review.

- [ ] **Step 3: Push and verify the authorized WIP branch**

Push `work/batch-0001` to `origin` under `caffeinate -i -m`, then verify the
remote head equals local HEAD. Finish observation
`obs-20261205-064051-65f748` exactly once with aggregated evidence.

- [ ] **Step 4: Hand off for hearing approval**

Provide clickable local paths to the v7 preview, final video, manifest, machine
QA JSON, original-resolution contact sheet, and human review report. State the
tested commit and remote SHA, that automated and visual gates passed, that old
artifacts and other books were preserved, and that no YouTube upload occurred.
Ask only whether the owner approves the voice/audio experience or wants a
specific correction.

