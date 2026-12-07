# Books 0001, 0011, and 0013 v9 Visual Corrections Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Produce independently verified, immutable v9 editions of books `0001`, `0011`, and `0013` with four corrected illustrations, then publish the three corrected videos to the fixed YouTube channel with their thumbnails and `ja`/`zh-TW` captions.

**Architecture:** First add test-driven v9 support to the media pipeline and bundle builder, with v9 selecting an accepted v8 predecessor when present and otherwise the accepted v7 predecessor. Then correct and build one book at a time so each image set, media namespace, bundle, and protected-inventory result receives a fresh review before the next book starts. After all three local v9 editions pass whole-correction acceptance, publish each exact bundle sequentially through the resumable uploader, verify the fixed channel and complete remote state, and advance only that book's catalog lineage. Existing v7/v8 bytes and existing YouTube videos remain immutable.

**Tech Stack:** Python 3.12, uv, Pydantic 2, PyYAML, Pillow/ImageMagick, Typer, pytest, Ruff, mypy, ffmpeg/ffprobe, Docker, VOICEVOX Nemo 0.26.0, built-in image generation/editing.

## Global Constraints

- Work only in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on `work/batch-0002`; do not merge to `main`.
- Use parent observation `obs-20261206-144643-e24852`; every worker prompt must say `Observation managed by parent run obs-20261206-144643-e24852; do not start a child observation.`
- Protect every test, evaluation, build, render, schema check, lint, typecheck, ffmpeg, Docker, commit, and push as a direct child of `caffeinate -i -m`; keep one explicitly tracked orchestration-scoped `caffeinate -i` assertion and release it on pause or completion.
- Use artifact roots `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001` for book `0001` and `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002` for books `0011` and `0013`.
- Never overwrite or delete an existing source image, manifest, subtitle, report, bundle, MP4, WAV, thumbnail, frame, or protected inventory. New raster and media outputs use only v9 paths.
- Never commit PNG, WebP, JPEG, MP4, WAV, contact sheets, credentials, OAuth tokens, receipts, or anything under `output/`; generated raster assets remain durable and external.
- Use pinned image `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` with host `127.0.0.1:50121` mapped to container `50121`.
- Keep narrator style `10003`, Mina style `10005`, Yuki style `10004`, guided/vocabulary speed `0.88`, and listening speed `0.96`; do not change story text, alignment, translations, voices, or pacing.
- Use 1920×1080, 16:9, 30 fps H.264/AAC and the accepted cover → guided → transition → listening → vocabulary → credit sequence.
- Book `0001` v9 must supersede its accepted `manifest-v7.json`; books `0011` and `0013` v9 must supersede their accepted `manifest-v8.json` files.
- During Tasks 1-5 local prepublication must not change catalog tracking: `0001` stays `final_qc_passed` on v7, while `0011` and `0013` stay `youtube_public` on v8.
- During Tasks 1-4 do not access `/Users/vincent/Developer/oathor`, the YouTube API, YouTube Studio, upload receipts, or remote video state. Uploader verification is limited to a credential-isolated dry run using a guaranteed-nonexistent sentinel and must report `remote_mutations: false`.
- The owner's `上傳到 youtube` instruction authorizes Tasks 6-8 to use `/Users/vincent/Developer/oathor` and the existing resumable uploader only after Task 5 passes. Upload to channel `UCXFj9stQjZbQk-qlcUQBvUw` as `public`, disable subscriber notifications, attach the exact v9 thumbnail and both captions, and require a complete authenticated read-back before advancing catalog state.
- YouTube cannot replace an existing video's media. Publish each v9 correction as a new video; never delete, unlist, rename, or otherwise mutate the existing `0001`, `0011`, or `0013` videos.
- Upload sequentially. On quota exhaustion or any uncertain insertion, stop before starting the next book, preserve the owner-only receipt/claim, report the exact partial state, and resume through the same receipt rather than creating a duplicate video.
- Finish each task with a checkpoint commit, private-remote equality, a clean tracked worktree, and a fresh reviewer verdict before starting the next task.

## File and Responsibility Map

- `src/jgr/audio.py`: `MediaArtifactVersion` and schema-3 requirement for v9.
- `src/jgr/media_pipeline.py`: v9 allowlists, v7/v8 predecessor selection, structural predecessor validation, TOCTOU/input snapshots, and immutable v9 outputs.
- `src/jgr/cli.py`: media-build and YouTube-bundle v9 command acceptance and help text.
- `src/jgr/youtube_bundle.py`: v9 bundle acceptance while preserving descriptor-anchored copy and collision safety.
- `tests/test_audio.py`: v9 schema contract.
- `tests/test_media_pipeline.py`: v9 lineage, deletion guards, no-engine/no-output failure, output namespace, mutation, and reuse tests.
- `tests/test_cli.py`: v9 CLI acceptance and unsupported-version rejection.
- `tests/test_youtube_bundle.py`: parameterized v8/v9 exact bundle behavior and immutable-source checks.
- `README.md`: supported immutable versions and v9 correction build example.
- `books/level-0a/batch-0001/0001-asa-desu/book.yaml`: only s02 image URI changes to v9.
- `books/level-0a/batch-0002/0011-akai-post/book.yaml`: only s05 and s06 image URIs change to v9.
- `books/level-0a/batch-0002/0013-bus-wa-mada/book.yaml`: only s08 image URI changes to v9.
- Each corrected book's `youtube/v9/{title.txt,description.txt}`: exact accepted metadata copied from v7 or v8.
- Each corrected book's `manifest-v9.json` and `subtitles/v9/{ja,zh-TW}.srt`: tracked immutable v9 lineage and captions.
- `reports/batch-0001/0001-v9-{media-qa.json,prepublication.md}` and `reports/batch-0002/{0011,0013}-v9-{media-qa.json,prepublication.md}`: machine and human acceptance evidence.
- External `.imagegen-originals/<book-id>/v9/`: durable generated candidate bytes.
- External `images/<book-id>/v9/<scene-id>.webp`: accepted production illustrations.
- External `.v9-book-<book-id>-evidence/`: full-resolution visual contact sheets and inventories.
- Ignored `output/youtube/<batch>/<id>-<slug>/v9/`: exact eight-file upload bundle.
- Ignored `output/youtube/receipts/<batch>/<id>-v9.json`: owner-only resumable upload receipt.

---

### Task 1: Add deletion-resistant immutable v9 support

**Files:**
- Modify: `src/jgr/audio.py`
- Modify: `src/jgr/media_pipeline.py`
- Modify: `src/jgr/cli.py`
- Modify: `src/jgr/youtube_bundle.py`
- Modify: `tests/test_audio.py`
- Modify: `tests/test_media_pipeline.py`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_youtube_bundle.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: schema-3 `BookSpec`, schema-2 `BuildManifest`, accepted v7/v8 `final_qc_passed` manifests, and existing immutable installer/snapshot helpers.
- Produces: `MediaArtifactVersion = Literal["v4", "v5", "v6", "v7", "v8", "v9"]`; `predecessor_manifest(book_dir, "v9")` returning v8 when present and otherwise v7; media and bundle CLI support for v9.

- [ ] **Step 1: Add the RED schema and predecessor-selection tests.** Add this schema assertion to `tests/test_audio.py`:

```python
def test_v9_requires_schema_three() -> None:
    audio = importlib.import_module("jgr.audio")
    assert audio.required_book_schema("v9") == 3
```

Add a v9 selection test to `tests/test_media_pipeline.py` that creates `manifest-v7.json`, verifies fallback to it, then creates `manifest-v8.json` and verifies that v8 is preferred:

```python
def test_v9_prefers_v8_predecessor_and_falls_back_to_v7(tmp_path: Path) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    book_dir = tmp_path / "book"
    book_dir.mkdir()
    v7 = book_dir / "manifest-v7.json"
    v7.write_text("{}\n", encoding="utf-8")
    assert media_pipeline.predecessor_manifest(book_dir, "v9") == v7
    v8 = book_dir / "manifest-v8.json"
    v8.write_text("{}\n", encoding="utf-8")
    assert media_pipeline.predecessor_manifest(book_dir, "v9") == v8
```

- [ ] **Step 2: Add the RED structural-deletion matrix.** Parameterize predecessor version over `("v7", "v8")` and invalid field over `("schema_version", "book_id", "artifact_version", "state")`. Write a schema-2, same-book, exact-version, `final_qc_passed` predecessor, mutate exactly one field, and assert `build_book_media(... artifact_version="v9", nemo_client=_ForbiddenNemoClient())` raises `Invalid v9 predecessor manifest` before creating `manifest-v9.json`, `subtitles/v9`, QA, or any v9 artifact. This is the permanent guard against deleting any one predicate.

- [ ] **Step 3: Add RED missing-predecessor and TOCTOU tests.** Require a missing v7/v8 predecessor to raise `Missing v9 predecessor` before an engine call. Monkeypatch the predecessor hash snapshot so bytes change after structural validation and require `Input changed during media build: .*manifest-v[78].json`; assert predecessor bytes and all historical artifacts are restored and no v9 output exists.

- [ ] **Step 4: Add RED namespace and bundle tests.** Extend the versioned media output test to require only `audio/<id>/v9`, `video/<id>/v9`, `*-v9.mp4`, `*-v9.jpg`, `subtitles/v9`, `*-v9-media-qa.json`, and `manifest-v9.json`. Parameterize `BundleFixture` with `artifact_version: str = "v8"`, derive every fixture path/name from it, then require a v9 fixture to produce exactly:

```python
{
    "0002-final-v9.mp4",
    "0002-thumbnail-v9.jpg",
    "0002-ja-v9.srt",
    "0002-zh-TW-v9.srt",
    "title.txt",
    "description.txt",
    "upload-checklist.md",
    "checksums.sha256",
}
```

Also add CLI tests proving `media build --artifact-version v9` and `youtube bundle --artifact-version v9` reach their injected implementations, while v10 and v6 bundle requests remain rejected.

- [ ] **Step 5: Confirm RED.** Run:

```bash
caffeinate -i -m uv run pytest \
  tests/test_audio.py \
  tests/test_media_pipeline.py \
  tests/test_cli.py \
  tests/test_youtube_bundle.py -q
```

Expected: only the new v9 assertions fail because v9 is absent from the type/allowlists and predecessor table.

- [ ] **Step 6: Implement minimal v9 support.** In `src/jgr/audio.py`, add v9 to `MediaArtifactVersion` and to the schema-3 set. In `src/jgr/media_pipeline.py`, implement this selection:

```python
def predecessor_manifest(book_dir: Path, artifact_version: MediaArtifactVersion) -> Path:
    if artifact_version == "v9":
        v8 = book_dir / "manifest-v8.json"
        return v8 if v8.is_file() else book_dir / "manifest-v7.json"
    if artifact_version == "v7":
        return book_dir / "manifest-v6.json"
    if artifact_version == "v6":
        return book_dir / "manifest-v5.json"
    return book_dir / "manifest.json"
```

For v9 validation, derive the expected predecessor version from the selected filename, require it to be exactly v7 or v8, and compare the tuple `(2, predecessor_version, BuildState.FINAL_QC_PASSED)` plus exact `book_id`. Add v9 to every media supported/versioned allowlist, diagnostic namespace, trusted snapshot set, and predecessor-change label. Do not relax v8's legacy `assets_ready` predecessor rule.

- [ ] **Step 7: Enable v9 bundles and CLI.** Add v9 to the two media CLI allowlists, the two bundle allowlists, and help/error text. Keep visibility limited to `public` or `unlisted`; do not add an uploader operation or remote behavior.

- [ ] **Step 8: Update truthful documentation.** State that media accepts v4-v9, bundles accept v7-v9, v9 supersedes accepted v8 or falls back to accepted v7, and local correction builds do not advance catalog or YouTube state.

- [ ] **Step 9: Verify GREEN.** Run the focused command from Step 5, then:

```bash
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run pytest --cov=jgr --cov-report=term-missing
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --project-root . --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0002 --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --project-root . --check --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0002 --project-root . --check --json
caffeinate -i -m git diff --check
```

Expected: every command exits 0; mutation/deletion guards fail if any schema/book/version/state check is manually removed.

- [ ] **Step 10: Commit, push, and review.** Commit as `media: add immutable v9 correction support`, push `work/batch-0002`, require private-remote SHA equality, and obtain a fresh spec/quality review before Task 2.

### Task 2: Correct and build book 0001 v9

**Files:**
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.imagegen-originals/0001/v9/s02-candidate-v1.png`
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/images/0001/v9/s02.webp`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/book.yaml`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/storyboard.yaml` (deterministic image-URI projection only)
- Create: `books/level-0a/batch-0001/0001-asa-desu/youtube/v9/{title.txt,description.txt}`
- Create: `books/level-0a/batch-0001/0001-asa-desu/manifest-v9.json`
- Create: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v9/{ja,zh-TW}.srt`
- Create: `reports/batch-0001/0001-v9-{media-qa.json,prepublication.md}`
- External create: v9 audio/video/thumbnail/evidence namespaces for `0001`
- Ignored create: `output/youtube/batch-0001/0001-asa-desu/v9/`

**Interfaces:**
- Consumes: accepted s02 edit target, s03/s05/s07 layout references, `manifest-v7.json`, v7 metadata, Task 1 v9 pipeline, and batch-0001 artifact root.
- Produces: corrected `images/0001/v9/s02.webp`, immutable 0001 v9 media, and an exact eight-file local bundle.

- [ ] **Step 1: Freeze pre-change evidence.** Record mode, inode, size, nanosecond mtime, and SHA-256 for every existing file under book `0001`'s v4-v7 media, source images, manifests, subtitles, reports, and bundle. Record exact catalog bytes and require no symlinks or special files.

- [ ] **Step 2: Edit s02 with built-in image editing.** Load the current s02 edit target and s03/s05/s07 layout references with `view_image`, then use this prompt:

```text
Use case: precise-object-edit
Asset type: Japanese graded-reader story illustration, scene 0001-s02, 16:9
Primary request: Correct only the apartment spatial continuity. Move the bed into the established rear-right sleeping alcove used in the reference scenes, with the headboard against the same wall and a clear walkway on the left.
Input images: current s02 is the edit target; s03, s05, and s07 are continuity references for the apartment layout and Mina.
Constraints: preserve Mina's identity, white sleepwear, seated drinking action, natural glass and hands, morning sunlight, kitchen, blue curtains, yellow cardigan, brown bag, warm palette, and all story meaning; keep important content above the subtitle-safe lower band.
Avoid: second bed, duplicate furniture, new door or window, changed clothing, extra character, readable text, logo, watermark, cropped body, malformed hands.
```

Inspect at original resolution. If one targeted retry is needed, change only the failed criterion. Save the accepted generated bytes to `.imagegen-originals/0001/v9/`, normalize without cropping or aspect distortion to 1920×1080 WebP at `images/0001/v9/s02.webp`, and record both hashes.

- [ ] **Step 3: Change only the canonical s02 image URI and copy metadata.** Set s02 to `images/0001/v9/s02.webp`. Regenerate the five deterministic exports: require `script.ja.md`, `narration.ja.txt`, `translation.zh-TW.md`, and `vocabulary.md` to remain byte-identical, and require the only `storyboard.yaml` delta to be the s02 image URI. Copy accepted v7 title/description bytes into new v9 metadata files and assert byte equality. Run batch export `--check` and require exit 0; no derived learning text may drift. Do not modify `catalog/books.yaml`.

- [ ] **Step 4: Start and verify the pinned engine.** Start a task-scoped container named `jgr-v9-0001-nemo` on `127.0.0.1:50121:50121`; require engine `0.26.0`, exact digest, and required styles `10003` and `10005` before build.

- [ ] **Step 5: Build immutable v9 media.** Run:

```bash
caffeinate -i -m uv run jgr media build \
  books/level-0a/batch-0001/0001-asa-desu \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --artifact-version v9 \
  --base-url http://127.0.0.1:50121 \
  --project-root . --json
```

Require schema 3, predecessor `manifest-v7.json`, `qa_passed: true`, v9-only destinations, and no catalog mutation.

- [ ] **Step 6: Perform independent media and visual QA.** Rehash every manifest input/output and QA output; run full final/preview decode, H.264/yuv420p/1920×1080/30 fps, AAC 48 kHz stereo, faststart, loudness, black-frame, subtitle, role/style/speed, duration, thumbnail, and frame-inventory checks. Build full-resolution guided/vocabulary and listening evidence. Inspect every frame, with special comparison of s02 against s03/s05/s07 for one coherent bedroom layout, natural hands/glass, no duplicate bed, and clear subtitle-safe space.

- [ ] **Step 7: Prove engine-off immutable reuse.** Inventory every v9 file plus visual evidence, remove the task container, prove port 50121 unavailable, repeat the exact build, and require identical inode, size, nanosecond mtime, and SHA-256 for all records.

- [ ] **Step 8: Build and dry-run the bundle.** Build twice with `jgr youtube bundle ... --artifact-version v9 --visibility public`; require exactly eight regular nonsymlink files, seven ordered checksum lines, canonical payload byte equality, and unchanged second-run inventory. Run the uploader only with a nonexistent client-secret sentinel and no `--execute`; require `remote_mutations: false`, correct fixed channel/title/captions/fingerprint/receipt path, and no receipt.

- [ ] **Step 9: Verify protected history and checkpoint.** Rehash the Step 1 inventory, run focused tests plus Ruff, mypy, schema, both batch validations/exports, full pytest, and `git diff --check`. Require tracked scope to contain only the book URI, its deterministic storyboard image-URI projection, v9 metadata, manifest, subtitles, and reports. Commit as `media: checkpoint book 0001 v9 correction`, push, verify private-remote equality, and obtain a fresh review.

### Task 3: Correct and build book 0011 v9

**Files:**
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/.imagegen-originals/0011/v9/{s05,s06}-candidate-v1.png`
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/images/0011/v9/{s05,s06}.webp`
- Modify: `books/level-0a/batch-0002/0011-akai-post/book.yaml`
- Modify: `books/level-0a/batch-0002/0011-akai-post/storyboard.yaml` (deterministic image-URI projection only)
- Modify: `tests/test_batch_schema3_contract.py` (0011 semantic digest only)
- Create: `books/level-0a/batch-0002/0011-akai-post/youtube/v9/{title.txt,description.txt}`
- Create: `books/level-0a/batch-0002/0011-akai-post/manifest-v9.json`
- Create: `books/level-0a/batch-0002/0011-akai-post/subtitles/v9/{ja,zh-TW}.srt`
- Create: `reports/batch-0002/0011-v9-{media-qa.json,prepublication.md}`
- External/ignored create: 0011 v9 media, evidence, and bundle paths

**Interfaces:**
- Consumes: accepted s05/s06 edit targets, adjacent s04/s07 continuity references, `manifest-v8.json`, v8 metadata, and Task 1 v9 pipeline.
- Produces: two full-body postbox illustrations, immutable 0011 v9 media, and exact local bundle.

- [ ] **Step 1: Freeze all protected 0011 v8 and batch inventories.** Capture exact identities and hashes before any image edit; include catalog bytes and all existing batch-0002 protected scopes.

- [ ] **Step 2: Edit s05 first.** Load s05 as edit target and s04/s07 as references, then use:

```text
Use case: precise-object-edit
Asset type: Japanese graded-reader story illustration, scene 0011-s05, 16:9
Primary request: Reframe wider to show Mina's complete full body, both naturally posed legs, and both shoes, with visible pavement below the soles and generous subtitle-safe space. She has just taken the one letter from her brown shoulder bag and is checking the single slot near the top of the same red postbox.
Constraints: preserve Mina's face, hair, mustard cardigan, white top, dark trousers, brown bag, one letter, red postbox, covered shopping street, daylight, warm editorial style, natural hands, and existing story action.
Avoid: cropped feet, extra mail, extra limbs, second postbox, changed clothing, readable signs, logos, watermark, action below subtitle-safe band.
```

Accept only if both shoes and pavement below them are visible above the lower safe band.

- [ ] **Step 3: Edit s06 using the accepted corrected s05 as continuity reference.** Use the original s06 as edit target and corrected s05 as supporting reference:

```text
Use case: precise-object-edit
Asset type: Japanese graded-reader story illustration, scene 0011-s06, 16:9
Primary request: Match the corrected s05 wide full-body composition. Show Mina's complete legs and both shoes with pavement below them while she inserts the same single letter halfway through the same postbox slot.
Constraints: preserve the corrected Mina, clothing, bag, postbox, street, light, scale, and perspective; keep the hand-letter-slot interaction physically natural and above the subtitle-safe band.
Avoid: cropped feet, extra letter, duplicated fingers or arms, second slot or postbox, changed identity, readable signs, logo, watermark.
```

Inspect s05 and s06 side by side at original resolution; reject identity, prop, slot, or perspective drift. Save accepted original bytes and normalized 1920×1080 WebP files in their v9 paths.

- [ ] **Step 4: Update exactly two scene URIs and copy metadata.** Point s05/s06 at their v9 images, regenerate deterministic exports, require exactly the two corresponding storyboard image-URI deltas while the four learning-text exports remain byte-identical, copy v8 title/description bytes to v9, require export drift zero, and leave catalog unchanged. Expected-RED the frozen 0011 whole-book semantic digest, then update only that exact digest to the corrected book value; all other book contracts remain byte-identical.

- [ ] **Step 5: Build and accept 0011 v9.** Run the exact Task 2 engine, build, manifest/hash, decode, audio, subtitle, visual-evidence, engine-off reuse, bundle-twice, and credential-isolated dry-run gates with book directory `0011-akai-post`, batch-0002 artifact root, v8 predecessor, and container `jgr-v9-0011-nemo`. Special visual acceptance requires complete shoes and lower pavement in both s05/s06, matching identity/props, and a natural one-letter action.

- [ ] **Step 6: Checkpoint and review.** Rehash all protected inventories; run focused/full gates; require only the two book URIs, their deterministic storyboard image-URI projections, the one 0011 semantic-digest test value, plus 0011 v9 metadata/manifest/subtitles/reports in tracked scope. Commit as `media: checkpoint book 0011 v9 correction`, push with private-remote equality, and obtain a fresh review before Task 4.

### Task 4: Correct and build book 0013 v9

**Files:**
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/.imagegen-originals/0013/v9/s08-candidate-v1.png`
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/images/0013/v9/s08.webp`
- Modify: `books/level-0a/batch-0002/0013-bus-wa-mada/book.yaml`
- Modify: `books/level-0a/batch-0002/0013-bus-wa-mada/storyboard.yaml` (deterministic image-URI projection only)
- Modify: `tests/test_batch_schema3_contract.py` (0013 semantic digest only)
- Create: `books/level-0a/batch-0002/0013-bus-wa-mada/youtube/v9/{title.txt,description.txt}`
- Create: `books/level-0a/batch-0002/0013-bus-wa-mada/manifest-v9.json`
- Create: `books/level-0a/batch-0002/0013-bus-wa-mada/subtitles/v9/{ja,zh-TW}.srt`
- Create: `reports/batch-0002/0013-v9-{media-qa.json,prepublication.md}`
- External/ignored create: 0013 v9 media, evidence, and bundle paths

**Interfaces:**
- Consumes: current s08 edit target, s01/s06/s07 stop/bus references, `manifest-v8.json`, v8 metadata, and Task 1 v9 pipeline.
- Produces: natural curbside boarding illustration, immutable 0013 v9 media, and exact local bundle.

- [ ] **Step 1: Freeze all protected 0013 v8 and batch inventories.** Capture exact identities/hashes and catalog bytes before editing; reject symlinks or unexpected existing v9 paths.

- [ ] **Step 2: Edit s08 with a natural curbside perspective.** Load s08 as target and s01/s06/s07 as location, bus, stop, character, and palette references, then use:

```text
Use case: precise-object-edit
Asset type: Japanese graded-reader story illustration, scene 0013-s08, 16:9
Primary request: Replace the frontal skewed boarding angle with a coherent curbside three-quarter view. The same blue bus is stopped parallel and close to the curb with its open passenger door facing the pavement. Mina boards from the pavement with one foot naturally on the first step and one hand supporting her on the handrail; Yuki waits behind on the pavement.
Constraints: preserve Mina and Yuki's identities, clothing and bags, the blue bus, blue stop sign and bench, clock, autumn afternoon palette, complete unclipped bodies, natural hands and feet, and clear action above the subtitle-safe band.
Avoid: boarding from the road, bus crossing the curb, impossible step or door geometry, twisted pose, extra limbs, duplicate character, readable route text, logos, watermark.
```

Inspect at original resolution. Require one coherent perspective/scale across bus, curb, door, steps, handrail, Mina, and Yuki. Save accepted original bytes and normalized 1920×1080 WebP to v9 paths.

- [ ] **Step 3: Update only s08 and copy metadata.** Point s08 at the v9 image, regenerate deterministic exports, require exactly the corresponding storyboard image-URI delta while the four learning-text exports remain byte-identical, copy v8 title/description byte-for-byte into v9, require export drift zero, and leave catalog unchanged. Expected-RED the frozen 0013 whole-book semantic digest, then update only that exact digest to the corrected book value; all other book contracts remain byte-identical.

- [ ] **Step 4: Build and accept 0013 v9.** Run the exact Task 2 engine, build, manifest/hash, decode, audio, subtitle, visual-evidence, engine-off reuse, bundle-twice, and credential-isolated dry-run gates with book directory `0013-bus-wa-mada`, batch-0002 artifact root, v8 predecessor, and container `jgr-v9-0013-nemo`. Special visual acceptance requires curbside boarding, natural balance and handrail use, complete bodies, and matching bus-stop continuity.

- [ ] **Step 5: Checkpoint and review.** Rehash all protected inventories; run focused/full gates; require only the s08 URI, its deterministic storyboard image-URI projection, the one 0013 semantic-digest test value, plus 0013 v9 metadata/manifest/subtitles/reports in tracked scope. Commit as `media: checkpoint book 0013 v9 correction`, push with private-remote equality, and obtain a fresh review.

### Task 5: Run whole-correction local acceptance

**Files:**
- Modify: `docs/superpowers/specs/2026-12-06-post-batch-visual-correction-queue.md`
- Create: `reports/v9-visual-corrections-acceptance.md`
- Modify: `.superpowers/sdd/progress.md` (ignored workflow ledger only)

**Interfaces:**
- Consumes: Tasks 1-4 commits, three v9 manifests, four corrected source images, three evidence sets, three exact bundles, and all protected inventories.
- Produces: a clean, privately pushed prepublication checkpoint with three locally accepted correction editions and no remote-video mutation.

- [ ] **Step 1: Reconcile exact corrected scope.** Require canonical and deterministic-storyboard image URI changes only for `0001:s02`, `0011:s05/s06`, and `0013:s08`; require all story text, spans, translations, voice assignments, speed settings, four learning-text exports per book, and every unrelated scene URI to equal the pre-correction baseline.

- [ ] **Step 2: Rehash all historical and new artifacts.** Prove every pre-existing v4-v8 protected record is unchanged. Rehash every v9 manifest input/output/QA record, complete media/evidence namespace, and eight-file bundle. Require three distinct bundle fingerprints and no receipt.

- [ ] **Step 3: Run the frozen final gate.** Run locked sync, full pytest with coverage, Ruff, mypy, schema, both batch validations and export checks, v9 focused tests, full decode/ffprobe/manifest checks for all three books, `git diff --check`, credential/large-file scan, clean status, and private remote equality. Every command must exit 0.

- [ ] **Step 4: Record truthful local acceptance.** Mark the three local v9 editions accepted for the already owner-authorized upload phase; record exact paths, SHA-256/fingerprints, visual corrections, and language-review limitation. Update the correction queue to distinguish `local-corrected` from `not-uploaded`; do not yet claim YouTube publication or remote verification.

- [ ] **Step 5: Obtain final independent review.** Review the complete diff from Task 1's base through Task 4's head. Resolve every Critical, Important, or Minor finding and rerun affected gates.

- [ ] **Step 6: Commit and push the prepublication checkpoint.** Commit as `docs: accept local v9 visual corrections`, push `work/batch-0002`, and require private-remote SHA equality plus a clean tracked worktree. Keep the parent observation and orchestration caffeine assertion active for Tasks 6-9.

### Task 6: Publish and verify book 0001 v9

**Files:**
- Modify: `catalog/books.yaml`
- Modify: `tests/test_models.py`
- Create: `reports/batch-0001/0001-v9-public-readback.md`
- External/ignored create: `output/youtube/receipts/batch-0001/0001-v9.json`

**Interfaces:**
- Consumes: locally accepted 0001 v9 bundle, `/Users/vincent/Developer/oathor`, fixed channel identity, and the resumable uploader.
- Produces: one new public corrected video, a complete owner-only receipt, authenticated remote evidence, and catalog lineage advanced to `manifest-v9.json`.

- [ ] **Step 1: Revalidate before mutation.** Require Task 5 accepted state, exact bundle fingerprint/checksums, no pre-existing 0001-v9 receipt or an exact matching resumable receipt, correct OAuth file safety, and authenticated channel `UCXFj9stQjZbQk-qlcUQBvUw`. Record the existing 0001 video identity and do not mutate it.
- [ ] **Step 2: Execute exactly one resumable public upload.** Run `scripts/upload_youtube.py` on the exact 0001 v9 bundle with `--execute --privacy-status public`, the authorized client-secrets directory, the standard owner-only token path, and subscriber notifications disabled. Preserve a fail-closed claim on uncertain insertion; never issue a second insert for the same fingerprint.
- [ ] **Step 3: Require complete remote read-back.** Verify the new video is on the fixed channel with exact title/description, category 27, public privacy, not made for kids, processed state, custom thumbnail, and receipt-bound `ja`/`zh-TW` captions in serving state. Record the new video ID/URL, receipt fingerprint, and check time without exposing credentials or tokens.
- [ ] **Step 4: Advance only 0001 catalog lineage.** Expected-RED the frozen catalog projection, then set 0001 to `youtube_public` and point it to the exact v9 manifest hash. Update only the corresponding frozen model projection; keep 0011/0013 on v8 until their own verified uploads.
- [ ] **Step 5: Verify, review, and checkpoint.** Run focused/full gates, both-batch validation/export checks, credential/large-file scans, exact protected-history checks, and a fresh review. Commit as `media: publish book 0001 v9 correction`, push with private-remote equality, and leave the complete receipt ignored and owner-only.

### Task 7: Publish and verify book 0011 v9

**Files:**
- Modify: `catalog/books.yaml`
- Modify: `tests/test_models.py`
- Modify: `tests/test_batch_schema3_contract.py`
- Create: `reports/batch-0002/0011-v9-public-readback.md`
- External/ignored create: `output/youtube/receipts/batch-0002/0011-v9.json`

- [ ] Repeat Task 6's preflight, exact one-upload, complete authenticated read-back, expected-RED catalog advance, full verification, fresh review, and private checkpoint for 0011. Require only 0011 to advance from its accepted v8 publication lineage to the exact v9 manifest hash. Commit as `media: publish book 0011 v9 correction`. Preserve the prior 0011 public video unchanged.

### Task 8: Publish and verify book 0013 v9

**Files:**
- Modify: `catalog/books.yaml`
- Modify: `tests/test_models.py`
- Modify: `tests/test_batch_schema3_contract.py`
- Create: `reports/batch-0002/0013-v9-public-readback.md`
- External/ignored create: `output/youtube/receipts/batch-0002/0013-v9.json`

- [ ] Repeat Task 6's preflight, exact one-upload, complete authenticated read-back, expected-RED catalog advance, full verification, fresh review, and private checkpoint for 0013. Require only 0013 to advance from its accepted v8 publication lineage to the exact v9 manifest hash. Commit as `media: publish book 0013 v9 correction`. Preserve the prior 0013 public video unchanged.

### Task 9: Run final three-publication acceptance

**Files:**
- Modify: `docs/superpowers/specs/2026-12-06-post-batch-visual-correction-queue.md`
- Modify: `reports/v9-visual-corrections-acceptance.md`
- Create: `reports/v9-youtube-publication-acceptance.md`
- Modify: `.superpowers/sdd/progress.md` (ignored workflow ledger only)

- [ ] **Step 1: Reconcile publication truth.** Require three distinct complete receipts/fingerprints/video IDs; exact public remote identity for all corrected uploads; old video identities still present and unmodified; and catalog entries pointing to the exact accepted v9 manifests.
- [ ] **Step 2: Run the final frozen gate and review.** Rehash all protected history and v9 artifacts, run locked sync, full pytest/coverage, Ruff, mypy, schema, both batch validations/exports, full decode/ffprobe/manifest/bundle checks, credential/large-file scans, `git diff --check`, and a fresh complete-range review. Resolve every finding and rerun affected gates.
- [ ] **Step 3: Record and checkpoint the final outcome.** Record the three new URLs and verified thumbnail/caption state plus the learner-authored language disclaimer, without claiming professional Japanese review. Mark the correction queue `youtube-public`, commit as `docs: accept v9 correction publications`, push with private-remote equality, finish the parent observation, stop all scoped caffeine assertions, and require a clean tracked worktree.
