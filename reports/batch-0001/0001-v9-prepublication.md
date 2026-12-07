# Book 0001 v9 prepublication report

## Outcome

Book `0001` (`あさです`) completed its corrected immutable v9 local production cycle: the s02
apartment-continuity edit, live build, independent media and original-resolution visual QA,
engine-off immutable reuse, exact bundle idempotence, and credential-isolated uploader dry run all
passed. This task made no OAuth or YouTube operation. Real publication remains gated on all three
corrected v9 books passing final acceptance and a later owner-authorized resume after the upload
quota reset, so this book remains local and unpublished for the parent workflow to coordinate.

- Publication state: not uploaded or published
- Catalog state: unchanged
- Remote video ID: none
- Canonical execute receipt: not created
- Predecessor manifest SHA-256:
  `674a10c2745a73e86f4b8f0e819c124503c0ae86e931bd6d150ba12a22a49f99`
- v9 manifest SHA-256:
  `7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9`
- Final MP4 SHA-256:
  `ad37be1ee3210b3eade23ab706e3be4849e44168f5af77c6a4ed9ba32dff2247`
- Bundle fingerprint:
  `c18a09f30684eeb6a5866f6b55b3df814f663f14719f222c19ac24b8af3a3426`

## Corrected illustration

- The accepted ImageGen source is
  `.imagegen-originals/0001/v9/s02-candidate-v1.png`, SHA-256
  `23d18f453f13c9b5d2af4209e9aa092d97248c7b65eb19fdf467d82c7e945218`.
- The normalized 1920×1080 production WebP is `images/0001/v9/s02.webp`, SHA-256
  `241154bab7a1dcf4e3a8776ab61a0b1d0c878bc9e294fa38534d275b3941b247`.
- Original-resolution review confirmed one bed in the established rear-right sleeping alcove,
  headboard against the camera-right wall, a clear left walkway, natural glass and hands, retained
  Mina identity/clothing/apartment continuity, no duplicate furniture or body parts, and clear
  lower subtitle-safe composition.
- `book.yaml` and its deterministic `storyboard.yaml` projection changed only the s02 image URI.
  The four derived learning exports remained byte-identical and both batch export checks reported
  no drift. The v9 title and description byte-match their accepted v7 sources.

## Build and media evidence

- The pinned engine was
  `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`;
  engine version `0.26.0` and styles `10003` and `10005` were verified before the live build.
- Counts derived from 16 story lines and five vocabulary items: 38 source queries, 46 canonical
  frames, 204 manifest outputs, 203 QA outputs, and 96 permitted build intermediates.
- All 35 manifest inputs and all 204 outputs matched exact size and SHA-256. The Japanese and
  Traditional Chinese subtitles contain 43 and 37 semantic cues respectively.
- Final media is 193.0 seconds, H.264 1920×1080 at 30 fps in `yuv420p`, AAC 48 kHz stereo,
  faststart enabled, -16.07 LUFS, -4.48 dBTP, and 6.5 LU LRA.
- Fresh full decode of final and preview, black-frame scans, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, prompt/reveal, and stray-file gates passed. No black interval was
  found.
- Original-resolution evidence covered 26 guided/vocabulary and 16 image-only listening frames.
  Listening frames pixel-matched fresh canonical image-only renders; alignment had zero center
  error, no wraps, and bounds L120/R1466/B872 without clipping or overlap.
- Guided/vocabulary contact-sheet SHA-256:
  `9fa935a5476ab887dc187610b7d4e9373093203c8c71be2d9e35dde2ec400f23`
- Listening contact-sheet SHA-256:
  `6e5d2ac8f910413901afc6d6fd8de042869f4c98edd41bbc80565a23f2272bba`
- Visual-metrics SHA-256:
  `a7c7ed10b2f82f9a435330171fb00231d1f1b1145abb33fb8698c25c4a2849dc`

## Immutable reuse, bundle, and remote boundary

- After the task container was removed and `127.0.0.1:50121` was unavailable, the exact build
  command exited zero by immutable reuse.
- All 305 v9 records, including media, metadata, and illustration source/production files,
  retained identical mode, inode, nanosecond mtime, size, and SHA-256; inventory root
  `9adf55957a2abb98b5e464e0e6de3b8f58cbad2605d68baec01acecf3cfa44fc`.
- All four visual-evidence records retained the same identity; inventory root
  `fb5f79945b501a659b3e0d0a37f7aabeb0f3fa4e23be597607e88b1ba26402ca`.
- Two bundle runs retained exactly eight regular nonsymlink files, seven checksum entries in
  canonical order, and identical mode/inode/mtime/size/SHA values. Final video, thumbnail, both
  subtitles, title, and description byte-match canonical sources.
- The uploader dry run used a nonexistent credential sentinel with fail-closed authorization and
  remote-execution stubs and no `--execute`. It reported `remote_mutations: false`, fixed channel
  `UCXFj9stQjZbQk-qlcUQBvUw`, exact title, `ja`/`zh-TW` captions, fingerprint, and canonical receipt
  path. No credential was read, no OAuth/YouTube query or mutation occurred, and no receipt exists.

## Verification

Completed zero-exit gates:

- locked dependency sync
- focused v9/media/QA/bundle/upload/schema-contract checks: 301 passed in 80.07 seconds
- asset checks: 2 passed in 1.37 seconds
- full pytest with coverage: 549 passed in 112.78 seconds; 87% total coverage
- Ruff, strict mypy over 25 source files, and generated-schema drift checks
- batch validation for both batches: all 20 books valid, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- independent 35-input/204-output acceptance, immutable reuse inventory, exact bundle inventory,
  and protected-history/catalog gates

The pre-change protected inventory remained exact for 1,488 historical/existing external records
and 42 protected repository/catalog/bundle records. The sole excluded record was the authorized
`storyboard.yaml` projection, whose bytes reconstructed exactly to the baseline after reversing
the one s02 URI substitution. `catalog/books.yaml` remained byte/mode/inode/mtime-identical.

## Tracked scope and continuation

This checkpoint is limited to the canonical s02 URI plus its deterministic storyboard projection,
v9 metadata, manifest, subtitles, media QA, and this report. Generated media, visual evidence,
bundle, credentials, OAuth tokens, and receipts remain ignored and untracked.

Do not perform a book-specific upload from this checkpoint. A fresh dry run is allowed, but the
parent workflow may begin coordinated publication only after all three corrected v9 books pass
final acceptance and the owner explicitly resumes uploads after confirming the quota reset. It
must then require a complete execute receipt plus authenticated and anonymous read-back before
claiming publication or changing catalog state.
