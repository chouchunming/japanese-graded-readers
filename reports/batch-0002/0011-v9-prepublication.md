# Book 0011 v9 prepublication report

## Outcome

Book `0011` (`あかい ポスト`) completed its corrected immutable v9 local production cycle: the
s05/s06 full-body illustration corrections, live build, independent media and
original-resolution visual QA, engine-off immutable reuse, exact bundle idempotence, and
credential-isolated uploader dry run all passed. This task made no OAuth or YouTube operation.
Real publication remains gated on all three corrected v9 books passing final acceptance and a
later owner-authorized resume after the upload quota reset, so this book remains local and
unpublished for the parent workflow to coordinate.

- Publication state: not uploaded or published
- Catalog state: unchanged
- Remote video ID: none
- Canonical execute receipt: not created by this task
- Predecessor manifest SHA-256:
  `1af6946b301514af34a5696960b2a7f984030bb2bbc8e7f3a88d2d9bcdbcc0de`
- v9 manifest SHA-256:
  `77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b`
- Final MP4 SHA-256:
  `387648d323c9924eae8caeaa48a65273c8b9640af4fc8f800552f78e0ec8062e`
- Bundle fingerprint:
  `2888de5ced5bdf9f69fdacf66016ae5ee2f9695d0665aa7706d19902a5271958`

## Corrected illustrations

- The accepted ImageGen sources are `.imagegen-originals/0011/v9/s05-candidate-v1.png`, SHA-256
  `07ddf1a6abfcc604ef2dee4ebf9f32f6e2ff6e659b0f4b6b88f9e441ee2561d0`, and
  `.imagegen-originals/0011/v9/s06-candidate-v1.png`, SHA-256
  `d25993b6393e5a4a4208407b2c7e5cf37301d4d268d1b724a28eb51822bd0286`.
- The normalized 1920×1080 production WebPs are `images/0011/v9/s05.webp`, SHA-256
  `5d524db925dfdc259f55c25413521e8c2cb03c65b078165676f468429d92d882`, and
  `images/0011/v9/s06.webp`, SHA-256
  `972ebdfc978582923f11bd0217fe9fb9197728461a7282f4bc24d521dd9fd777`.
- Original-resolution side-by-side review confirmed complete legs and both shoes, visible pavement
  below both soles above the lower safe band, matching Mina identity/clothing/bag/postbox/street
  continuity, and one natural letter action. In s06 the same single letter is halfway through one
  postbox slot; no extra letter, limb, slot, postbox, crop, logo, or readable sign is present.
- `book.yaml` and its deterministic `storyboard.yaml` projection changed only the s05 and s06
  image URIs. The four derived learning exports remained byte-identical and both batch export
  checks reported no drift. The v9 title and description byte-match their accepted v8 sources.
- The authorized image-URI changes expected-RED the frozen whole-book semantic digest. Only the
  0011 contract value changed, from
  `1a1bdf82b39ea3b504df58ff153034d42e006a85f254b4227f97d4cd8aa5e927` to independently
  calculated `55b49dd336528aee7b1770496f1c6917ca7d3379046fb0e391a1639c51268da4`;
  all other contract values remain unchanged.

## Build and media evidence

- The pinned engine was
  `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`;
  engine version `0.26.0` and styles `10003`, `10004`, and `10005` were verified before the live
  build.
- Counts derived from 16 story lines and five vocabulary items: 38 source queries, 46 canonical
  frames, 204 manifest outputs, 203 QA outputs, and 96 permitted build intermediates.
- All 35 manifest inputs and all 204 outputs matched exact size and SHA-256. The Japanese and
  Traditional Chinese subtitles contain 43 and 37 semantic cues respectively.
- Final media is 176.467 seconds, H.264 1920×1080 at 30 fps in `yuv420p`, AAC 48 kHz stereo,
  faststart enabled, -16.06 LUFS, -4.47 dBTP, and 7.0 LU LRA.
- Fresh full decode of final and preview, black-frame scans, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, prompt/reveal, source namespace, and stray-file gates passed. No
  black interval was found.
- Original-resolution evidence covered 26 guided/vocabulary and 16 image-only listening frames.
  Automated layout checks found zero center error, no wraps, and bounds L120/R1104/T668/B872
  without clipping or overlap. Direct inspection confirmed s05/s06 correction and whole-video
  continuity.
- Guided/vocabulary contact-sheet SHA-256:
  `582be0cf644c279b96b939cb96b958ad46564cf3bd19fdcacdd53edff1096b58`
- Listening contact-sheet SHA-256:
  `586afb8b0c748fb15a746a52bd073ec8414a10571af2ab9b249bb916b7a13b68`
- Visual-metrics SHA-256:
  `ba3349bae38db0de0df77aa2ed2ed9bdd0cb7d2c063739ad9b8f787d82c855a8`
- Visual-QA record SHA-256:
  `9d14aefd1d0537ffd41bc28ee6e1c624115e372aeb890dfea65ef93509d6eaf3`

## Immutable reuse, bundle, and remote boundary

- After the task container was stopped and `127.0.0.1:50121` was unavailable, the exact build
  command exited zero by immutable reuse.
- All 307 v9 records, including media, metadata, and illustration source/production files,
  retained identical mode, inode, nanosecond mtime, size, and SHA-256; inventory root
  `01b6cf3be6dd907c075031ce7c1f3496ba2dce571290ca83282d4915b3116469`.
- All four visual-evidence records retained the same identity; inventory root
  `0814c9ef00a004a3fa50bc5c9c38df7ec256ab11a1eacbeaf3aa6a7ee4b9460b`.
- Two bundle runs retained exactly eight regular nonsymlink files, seven checksum entries in
  canonical order, and identical mode/inode/mtime/size/SHA values. Final video, thumbnail, both
  subtitles, title, and description byte-match canonical sources.
- The uploader dry run used a nonexistent credential sentinel with fail-closed authorization and
  remote-execution stubs and no `--execute`. It reported `remote_mutations: false`, fixed channel
  `UCXFj9stQjZbQk-qlcUQBvUw`, exact title, `ja`/`zh-TW` captions, fingerprint, and canonical receipt
  path. No credential was read and no OAuth/YouTube query, mutation, or receipt write occurred.

## Verification

Completed zero-exit gates:

- locked dependency sync
- focused v9/media/QA/bundle/upload/schema-contract checks: 301 passed
- asset checks: 2 passed
- full pytest with coverage: 549 passed in 108.85 seconds; 87% total coverage
- Ruff, strict mypy over 25 source files, and generated-schema drift checks
- batch validation for both batches: all 20 books valid, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- independent 35-input/204-output acceptance, immutable reuse inventory, exact bundle inventory,
  and protected-history/catalog gates

The pre-change protected inventory remained exact for 3,269 historical/existing external records
and 249 protected repository/catalog/bundle records. The two excluded records were the authorized
`book.yaml` and `storyboard.yaml` projections, whose bytes reconstructed exactly to the baseline
after reversing their two URI substitutions. `catalog/books.yaml` remained byte-, metadata-, and
inode-identical.

## Tracked scope and continuation

This checkpoint is limited to the canonical s05/s06 URIs plus their deterministic storyboard
projections, the one authorized 0011 semantic-digest contract value, v9 metadata, manifest,
subtitles, media QA, and this report. Generated media, visual evidence, bundle, credentials, OAuth
tokens, and receipts remain ignored and untracked.

Do not perform a book-specific upload from this checkpoint. A fresh dry run is allowed, but the
parent workflow may begin coordinated publication only after all three corrected v9 books pass
final acceptance and the owner explicitly resumes uploads after confirming the quota reset. It
must then require a complete execute receipt plus authenticated and anonymous read-back before
claiming publication or changing catalog state.
