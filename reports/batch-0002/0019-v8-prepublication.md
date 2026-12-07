# Book 0019 v8 prepublication report

## Outcome

Book `0019` (`よるの さんぽ`) completed the immutable v8 local production cycle: live build,
independent media and original-resolution visual QA, engine-off immutable reuse, exact bundle
idempotence, and uploader validation-only dry run all passed. The owner paused all YouTube uploads
until the channel quota resets, so no upload, remote mutation, execute receipt, public read-back,
or catalog final-state change was made.

- Publication state: not uploaded or published
- Catalog state: unchanged at `assets_ready`
- Remote video ID: none
- Canonical execute receipt: not created
- v8 manifest SHA-256: `94363570990765a733eccffaae95b5b81d15c88e9bd966b3e40f358d4728a3bb`
- Final MP4 SHA-256: `c99cb868c8645a5242ee3c28d4f04db7da1b94ff11309d272efb7750eaa1035c`
- Bundle fingerprint: `5005b7f051034896ed70b4f15c0fbf1977a577a292045e4d61b90f2a096ea97a`

## Build and media evidence

- Initial readiness detected a host-to-container port mismatch before any media was built. Logs
  showed Nemo listening on `50121`; the task-only container was removed and restarted with the
  proven `50121:50121` mapping. The pinned image digest, engine version `0.26.0`, and required
  styles then passed readiness. The corrected container was `jgr-batch0002-task14-voicevox`, ID
  prefix `8c8b857a155c`, and was removed afterward.
- Book-specific counts were derived from 18 story lines and five vocabulary items: 42 source
  queries, 50 canonical frames, 224 manifest outputs, and 104 permitted build intermediates.
- All 35 manifest inputs and all 224 outputs matched exact SHA-256 and size.
- Final media: 172.533 s, H.264 1920×1080 30 fps `yuv420p`, AAC 48 kHz stereo, faststart,
  -16.12 LUFS, -4.48 dBTP, and 7.7 LU LRA.
- Fresh independent full decode, black-frame detection, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, and prompt/reveal gates passed. Black intervals and stray temporary
  files were empty.
- Original-resolution review covered 28 guided/vocabulary frames and 18 listening-equivalent
  frames. The 3920×17024 guided/vocabulary contact sheet and metrics passed with zero alignment
  center error, no wrapping, and no observed clipping or overlap; all listening frames
  byte-matched fresh image-only renders and were also visually inspected at original resolution.
- The 329-file v8 inventory root was
  `d963f32178a6169702eee41a6db108973c58ad4b33a2e02892238674af66411c`; the two-file visual
  evidence inventory root was
  `d67b8fddc9558df51a943324b9b734b881cae85871617fb7a8c4e2f9f7ef3175`.
- With the task engine removed and `127.0.0.1:50121` unavailable, the exact build exited zero by
  immutable reuse. All 331 v8/evidence records retained identical inode, size, mtime, and SHA-256.

## Bundle and upload pause

- Both bundle commands exited zero. Exactly eight regular nonsymlink files and seven checksum
  entries retained identical inode, size, mtime, and SHA-256. Video, thumbnail, subtitles, title,
  and description byte-matched their canonical sources.
- The credential-isolated uploader validation reported `mode: dry-run` and
  `remote_mutations: false`, validated the fixed channel, exact title, `ja`/`zh-TW` captions,
  receipt path, and bundle fingerprint, and created no receipt.
- The execute path was not invoked. No OAuth credential was read, and no authorization, YouTube
  query, upload, mutation, reconciliation, or public read-back was performed.
- Continuation is allowed only after the owner explicitly reports that the upload quota has reset.
  It must begin with a fresh dry run and require a complete receipt plus authenticated and
  anonymous read-back before public acceptance.

## Verification

Every build, test, evaluation, validation, inventory, Git commit, and push command ran as a direct
child of `caffeinate -i -m`. Completed zero-exit gates:

- locked dependency sync
- focused media/model/schema/bundle/upload checks: 411 tests plus two asset tests, exit 0
- full pytest with coverage: 531 passed in 159.67 s, 87% total coverage
- Ruff, mypy (25 source files), and schema drift checks
- batch validation for batch 0001 and batch 0002: 10/10 valid each, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- artifact-aware 0019 validation: valid, zero errors/warnings
- 0019 acceptance, protected inventories, immutable v8 inventory, and upload-bundle inventory
- exact five-file tracked-scope gate, ignored-output gate, credential/receipt gate, and staged diff
  check

## Tracked scope

This checkpoint contains exactly:

- `books/level-0a/batch-0002/0019-yoru-no-sanpo/manifest-v8.json`
- `books/level-0a/batch-0002/0019-yoru-no-sanpo/subtitles/v8/ja.srt`
- `books/level-0a/batch-0002/0019-yoru-no-sanpo/subtitles/v8/zh-TW.srt`
- `reports/batch-0002/0019-v8-media-qa.json`
- `reports/batch-0002/0019-v8-prepublication.md`

Catalog state remains `assets_ready` and still points to the predecessor `manifest.json`.
Generated media, visual evidence, bundle, credentials, OAuth tokens, and receipts remain ignored
and untracked. Batch 0001, books 0011–0018 and 0020, and every protected external namespace
retained exact inventory equality.
