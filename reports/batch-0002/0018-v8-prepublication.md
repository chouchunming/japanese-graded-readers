# Book 0018 v8 prepublication report

## Outcome

Book `0018` (`おもい かばん`) completed the immutable v8 local production cycle: live build,
independent media and original-resolution visual QA, engine-off immutable reuse, exact bundle
idempotence, and uploader validation-only dry run all passed. The owner paused all YouTube uploads
until the channel quota resets, so no upload, remote mutation, execute receipt, public read-back,
or catalog final-state change was made.

- Publication state: not uploaded or published
- Catalog state: unchanged at `assets_ready`
- Remote video ID: none
- Canonical execute receipt: not created
- v8 manifest SHA-256: `0e4ba887272c5e514fee4bf728f7db72b6dc5387dc7545b55616fc7142d28c50`
- Final MP4 SHA-256: `cb9b9040b60263912e6a268f63bf47d791290a36fcc0058f1e128ae04c6a5bf7`
- Bundle fingerprint: `9dc90e52171b95330c82cb60c4d12c86fab6b5025963f434e7bff897f248a563`

## Build and media evidence

- The pinned VOICEVOX Nemo image digest, engine version `0.26.0`, and required styles were
  verified before the live build. The task container was `jgr-batch0002-task13-voicevox`, ID
  prefix `0586c01df908`, and was removed afterward.
- Book-specific counts were derived from 16 story lines and five vocabulary items: 38 source
  queries, 46 canonical frames, 204 manifest outputs, and 96 permitted build intermediates.
- All 35 manifest inputs and all 204 outputs matched exact SHA-256 and size.
- Final media: 171.867 s, H.264 1920×1080 30 fps `yuv420p`, AAC 48 kHz stereo, faststart,
  -15.89 LUFS, -4.50 dBTP, and 6.1 LU LRA.
- Fresh independent full decode, black-frame detection, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, and prompt/reveal gates passed. Black intervals and stray temporary
  files were empty.
- Original-resolution review covered 26 guided/vocabulary frames and 16 listening-equivalent
  frames. The 3920×15808 contact sheet and metrics passed with zero alignment center error, no
  wrapping, and no observed clipping or overlap.
- The 301-file v8 inventory root was
  `552e96759b1b1d88a0daca4a62ca0e1b3373f92dd3fdd330c8386b2a4a957072`; the two-file visual
  evidence inventory root was
  `6e2977ca21e5d17975a773279b31482690b7b119ab987c98f19a61d5d32a32b8`.
- With the task engine removed and `127.0.0.1:50121` unavailable, the exact build exited zero by
  immutable reuse. All 303 v8/evidence records retained identical inode, size, mtime, and SHA-256.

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
- full pytest with coverage: 531 passed in 125.55 s, 87% total coverage
- Ruff, mypy (25 source files), and schema drift checks
- batch validation for batch 0001 and batch 0002: 10/10 valid each, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- artifact-aware 0018 validation: valid, zero errors/warnings
- 0018 acceptance, protected inventories, immutable v8 inventory, and upload-bundle inventory
- exact five-file tracked-scope gate, ignored-output gate, credential/receipt gate, and staged diff
  check

## Tracked scope

This checkpoint contains exactly:

- `books/level-0a/batch-0002/0018-omoi-kaban/manifest-v8.json`
- `books/level-0a/batch-0002/0018-omoi-kaban/subtitles/v8/ja.srt`
- `books/level-0a/batch-0002/0018-omoi-kaban/subtitles/v8/zh-TW.srt`
- `reports/batch-0002/0018-v8-media-qa.json`
- `reports/batch-0002/0018-v8-prepublication.md`

Catalog state remains `assets_ready` and still points to the predecessor `manifest.json`.
Generated media, visual evidence, bundle, credentials, OAuth tokens, and receipts remain ignored
and untracked. Batch 0001, books 0011–0017 and 0019–0020, and every protected external namespace
retained exact inventory equality.
