# Book 0017 v8 prepublication report

## Outcome

Book `0017` (`あたらしい くつ`) completed the immutable v8 local production cycle: live build,
independent media and original-resolution visual QA, engine-off immutable reuse, exact bundle
idempotence, and uploader validation-only dry run all passed. The owner paused all YouTube uploads
until the channel quota resets, so no upload, remote mutation, execute receipt, public read-back,
or catalog final-state change was made.

- Publication state: not uploaded or published
- Catalog state: unchanged at `assets_ready`
- Remote video ID: none
- Canonical execute receipt: not created
- v8 manifest SHA-256: `2bdb63fe8869033bb378a32d51c8e46e8b60ac97f6baf76e11d9aaa2ca09eb53`
- Final MP4 SHA-256: `3966c5335e7b398e516c601b9f4b8ea1751391d01043962870e34364b78453c4`
- Bundle fingerprint: `baec381616acdf6d5d56ac52942745f8d6d092758ab7aee8f737ce3c1c5fd4c2`

## Build and media evidence

- The pinned VOICEVOX Nemo image digest, engine version `0.26.0`, and required styles were
  verified before the live build. The task container was `jgr-batch0002-task12-voicevox`, ID
  prefix `99584b454dec`, and was removed afterward.
- Book-specific counts were derived from 18 story lines and five vocabulary items: 42 source
  queries, 50 canonical frames, 224 manifest outputs, and 104 permitted build intermediates.
- All 35 manifest inputs and all 224 outputs matched exact SHA-256 and size.
- Final media: 173.933333 s, H.264 1920×1080 30 fps `yuv420p`, AAC 48 kHz stereo, faststart,
  -16.10 LUFS, -4.47 dBTP, and 5.1 LU LRA.
- Fresh independent full decode, black-frame detection, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, and prompt/reveal gates passed. Black intervals and stray temporary
  files were empty.
- Original-resolution review covered 28 guided/vocabulary frames and 18 listening-equivalent
  frames. The 3920×17024 contact sheet and metrics passed with zero alignment center error, no
  wrapping, and no observed clipping or overlap.
- The 329-file v8 inventory root was
  `514009360dea9f403ff7ec8010dd830a58941d9b93802da6feadbb528dc0ffd8`; the two-file visual
  evidence inventory root was
  `1a7a3b067a5552162a0c85f64f124118255d20dcd37680f0555a9bb0ca48d6fb`.
- With the task engine removed and `127.0.0.1:50121` unavailable, the exact build exited zero by
  immutable reuse. All 331 v8/evidence records retained identical inode, size, mtime, and SHA-256.

## Bundle and upload pause

- Both bundle commands exited zero. Exactly eight regular nonsymlink files and seven checksum
  entries retained identical inode, size, mtime, and SHA-256. Video, thumbnail, subtitles, title,
  and description byte-matched their canonical sources.
- The validation-only uploader invocation reported `mode: dry-run` and
  `remote_mutations: false`, validated the fixed channel, exact title, `ja`/`zh-TW` captions,
  OAuth client directory, and bundle fingerprint, and created no receipt.
- The execute path was not invoked. No OAuth authorization, YouTube query, upload, mutation,
  reconciliation, or public read-back was performed.
- Continuation is allowed only after the owner explicitly reports that the upload quota has reset.
  It must begin with a fresh dry run and require a complete receipt plus authenticated and
  anonymous read-back before public acceptance.

## Verification

Every build, test, evaluation, validation, inventory, Git commit, and push command ran as a direct
child of `caffeinate -i -m`. Completed zero-exit gates:

- locked dependency sync
- focused media/model/schema/bundle/upload checks: 413 tests, exit 0
- full pytest with coverage: 531 passed in 100.61 s, 87% total coverage
- Ruff, mypy (25 source files), and schema drift checks
- batch validation for batch 0001 and batch 0002: 10/10 valid each, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- artifact-aware 0017 validation: valid, zero errors/warnings
- 0017 acceptance, protected inventories, immutable v8 inventory, and upload-bundle inventory
- exact five-file tracked-scope gate, ignored-output gate, credential/receipt gate, and staged diff
  check

## Tracked scope

This checkpoint contains exactly:

- `books/level-0a/batch-0002/0017-atarashii-kutsu/manifest-v8.json`
- `books/level-0a/batch-0002/0017-atarashii-kutsu/subtitles/v8/ja.srt`
- `books/level-0a/batch-0002/0017-atarashii-kutsu/subtitles/v8/zh-TW.srt`
- `reports/batch-0002/0017-v8-media-qa.json`
- `reports/batch-0002/0017-v8-prepublication.md`

Catalog state remains `assets_ready` and still points to the predecessor `manifest.json`.
Generated media, visual evidence, bundle, credentials, OAuth tokens, and receipts remain ignored
and untracked. Batch 0001, books 0011–0016 and 0018–0020, and every protected external namespace
retained exact inventory equality.
