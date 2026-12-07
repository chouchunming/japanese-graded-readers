# Book 0020 v8 prepublication report

## Outcome

Book `0020` (`おちゃを のみましょう`) completed the immutable v8 local production cycle: live
build, independent media and original-resolution visual QA, engine-off immutable reuse, exact
bundle idempotence, and uploader validation-only dry run all passed. The owner paused all YouTube
operations until an explicit quota-reset notice, so no OAuth credential was read and no
authorization, query, upload, mutation, reconciliation, receipt, remote read-back, or catalog
final-state change occurred.

- Publication state: not uploaded or published
- Catalog state: unchanged at `assets_ready`
- Remote video ID: none
- Canonical execute receipt: not created
- v8 manifest SHA-256: `c488e4a141a2b7913bdb15c5ac238859a259cbb75e702329949c1a5ca2e3769d`
- Predecessor SHA-256: `3647d3fd688beae5305551cc239a5bc45b7048a88cf1ad2730c8d7ddda2c0c8d`
- Final MP4 SHA-256: `547acac9b790a1098d130b5680081a4699f26eb3c2cb5d7d055c2a40217a59bd`
- Preview SHA-256: `ceddfb0ec3bff3daa8074174f3e8e5071494e012f362b6c456af1c6709a1e8c9`
- Thumbnail SHA-256: `7210de0cd19294f1b8b3152bded62717221a309e7e4c134bd277bc54674cad03`
- Japanese subtitle SHA-256: `a3ebab1e94085bb161867a19d860805670eb17b32738c4b36f0b6453935a3f79`
- Traditional Chinese subtitle SHA-256: `c40f01d7746a34e8955bdf4165f8a760be70dc6cd160d7eb971d5c0b28a9dd4d`
- Bundle fingerprint: `3906ab49bb8f085228ee019b854649d40fbcd22b2318f63918914f64fc6c2327`

## Build and media evidence

- The exact image was
  `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`.
  Task container `jgr-batch0002-task15-voicevox`, ID prefix `9f74f26cd9c6`, bound only
  `127.0.0.1:50121` to container port `50121`. Live version `0.26.0` and required styles narrator
  `10003`, Mina `10005`, Yuki `10004`, and Ken `10000` passed readiness. Only this named container
  was stopped and removed afterward.
- Book-specific counts were derived from 16 story lines and five vocabulary items: 38 source
  queries, 46 canonical frames, 204 manifest outputs, and 96 permitted build intermediates.
- All 35 manifest inputs and all 204 outputs matched exact SHA-256 and size. QA covered 203 outputs
  because the QA report itself is the remaining manifest output.
- Final media: 166.267 s, H.264 1920×1080 30 fps `yuv420p`, AAC 48 kHz stereo, faststart,
  -16.35 LUFS, -4.49 dBTP, and 6.8 LU LRA. A separate EBU R128 pass measured -16.3 LUFS,
  -4.5 dBFS peak, and 6.2 LU LRA.
- Fresh independent preview and final full decodes, black-frame detection, subtitle semantics,
  role/style/speed, thumbnail, frame inventory, and prompt/reveal gates passed. Black intervals and
  stray temporary files were empty.
- Source query evidence contained speeds 0.88 × 22 and 0.96 × 16; style counts were narrator
  `10003` × 24, Mina `10005` × 6, Yuki `10004` × 6, and Ken `10000` × 2. Subtitle
  evidence contained 43 Japanese and 37 Traditional Chinese cues.
- Original-resolution review covered 26 guided/vocabulary frames and 16 listening-equivalent
  frames. The 3920×15808 guided/vocabulary contact sheet and metrics passed with zero alignment
  center error, no wrapping, and no observed clipping or overlap. All listening frames byte-matched
  fresh image-only renders and passed separate review in a 4000×9592 contact sheet.
- Guided/vocabulary contact-sheet SHA-256:
  `b79768d991f7a2f276ebfac8779c49a7cfd4aeb94584ca694081216df11f7fe9`.
- Visual-metrics SHA-256:
  `82406280c00c23ba0a9552eb6d1432e365938948621ff01ae4618db060b5870d`.
- Listening-review contact-sheet SHA-256:
  `505e1e9349218e39a58883151229bcfb38b9197f35210f32b4d6af8e40597b20`.
- The 301-file v8 inventory root was
  `51a69d53f3846660056e8812e335c75600308a06dfa82cb8c93457e626a6734f`; the two-file visual
  evidence inventory root was
  `76b3e96187c46a6299606c00ace40d15f7010467c3bc92e6d435af0cd8b2b192`.
- With the task engine removed and `127.0.0.1:50121` unavailable, the identical build exited zero
  by immutable reuse. All 303 v8/evidence records retained identical inode, size, mtime, and
  SHA-256.

## Bundle and upload pause

- Both bundle commands exited zero. Exactly eight regular nonsymlink files and seven checksum
  entries retained identical inode, size, mtime, and SHA-256. Video, thumbnail, and both subtitles
  byte-matched their canonical sources.
- The credential-isolated uploader validation used a nonexistent sentinel for credential
  resolution and fail-closed authorization and remote-execution stubs. It reported `mode: dry-run`,
  `remote_mutations: false`, fixed channel `UCXFj9stQjZbQk-qlcUQBvUw`, exact title,
  `ja`/`zh-TW` captions, canonical receipt path, and the bundle fingerprint. No receipt was created.
- The execute path was not invoked. No OAuth credential was read, and no authorization, YouTube
  query, upload, mutation, reconciliation, or public read-back was performed.
- Continuation is allowed only after the owner explicitly reports that the quota has reset. It must
  begin with a fresh dry run and require a complete receipt plus authenticated and anonymous
  read-back before publication acceptance.

## Verification

Every build, test, evaluation, validation, inventory, Git commit, and push command ran as a direct
child of `caffeinate -i -m`. Completed zero-exit gates:

- locked dependency sync
- focused media/model/schema/bundle/upload checks: 411 passed in 75.71 s
- asset checks: 2 passed in 1.16 s
- full pytest with coverage: 531 passed in 146.13 s, 87% total coverage
- Ruff, mypy (25 source files), and schema drift checks
- batch validation for batch 0001 and batch 0002: 10/10 valid each, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- artifact-aware 0020 validation: valid, zero errors/warnings
- 0020 acceptance, immutable v8 inventory, and exact upload-bundle inventory
- protected inventory equality, exact five-file scope, no-receipt/no-credential/no-binary gates, and
  staged diff checks

## Tracked scope

This checkpoint contains exactly:

- `books/level-0a/batch-0002/0020-ocha-o-nomimashou/manifest-v8.json`
- `books/level-0a/batch-0002/0020-ocha-o-nomimashou/subtitles/v8/ja.srt`
- `books/level-0a/batch-0002/0020-ocha-o-nomimashou/subtitles/v8/zh-TW.srt`
- `reports/batch-0002/0020-v8-media-qa.json`
- `reports/batch-0002/0020-v8-prepublication.md`

Catalog state remains `assets_ready` and still points to predecessor `manifest.json`. Generated
media, visual evidence, bundle, credentials, OAuth tokens, and receipts remain ignored and
untracked. Batch 0001, books 0011–0019, and every protected external namespace are required to
retain exact inventory equality at checkpoint.
