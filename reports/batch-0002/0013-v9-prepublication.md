# Book 0013 v9 prepublication report

## Outcome

Book `0013` (`バスは まだ？`) completed its corrected immutable v9 local production cycle: the
s08 curbside-boarding illustration correction, live build, independent media and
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
  `84cc1314cb25afd10f9efad9a9125d414f4f479421f01b63c71a69c4182b3129`
- v9 manifest SHA-256:
  `afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5`
- Final MP4 SHA-256:
  `6cbab21e005b606861eb49707e0c66aa51e4d57abfec9c4711b72ed806e7efbb`
- Bundle fingerprint:
  `b9df72ab2f4896bfd7a57268babd8dab7394193dc0461cf2ffecae41a7c578a4`

## Corrected illustration

- The accepted ImageGen source is `.imagegen-originals/0013/v9/s08-candidate-v1.png`, SHA-256
  `b3c4a6bfdab8381d5d4e76c33c3b1abe683e41fb07e317ec18483ce3d4b44d85`.
- The normalized 1920×1080 production WebP is `images/0013/v9/s08.webp`, SHA-256
  `94b3828049e2ca7c51a088bcb8984def8ad4c8ff613cfe93bf5eae0fb769b5b7`.
- Original-resolution review confirmed one coherent curbside three-quarter perspective: the blue
  bus is parallel and close to the curb with its open door and steps facing the pavement; Mina
  boards with one foot on the first step, one foot on the pavement, and her right hand on the
  rail; Yuki waits behind on the pavement. Both bodies are complete, and the identities, clothes,
  bags, stop, bench, clock, and autumn palette remain continuous. No road boarding, curb crossing,
  impossible door geometry, extra limb/character, readable route text, logo, or watermark appears.
- `book.yaml` and its deterministic `storyboard.yaml` projection changed only the s08 image URI.
  The four derived learning exports remained byte-identical and both batch export checks reported
  no drift. The v9 title and description byte-match their accepted v8 sources.
- The authorized image-URI change expected-RED the frozen whole-book semantic digest. Only the
  0013 contract value changed, from
  `1018c17e1b6ac80b7f7656123061924dc763d7e8a9c8fb14bb2411c6fe3cc5bd` to independently
  calculated `ced4b4bb583befaa897ce95fcf0eb47744929dccf0396a0747ec17f772a4804d`;
  all other contract values remain unchanged.

## Build and media evidence

- The pinned engine was
  `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`;
  engine version `0.26.0` and styles `10003`, `10004`, and `10005` were verified before the live
  build.
- Counts derived from 17 story lines and five vocabulary items: 40 source queries, 48 canonical
  frames, 214 manifest outputs, 213 QA outputs, and 100 permitted build intermediates.
- All 35 manifest inputs and all 214 outputs matched exact size and SHA-256. The Japanese and
  Traditional Chinese subtitles contain 45 and 39 semantic cues respectively.
- Final media is 168.4 seconds, H.264 1920×1080 at 30 fps in `yuv420p`, AAC 48 kHz stereo,
  faststart enabled, -16.21 LUFS, -4.47 dBTP, and 6.0 LU LRA.
- Fresh full decode of final and preview, black-frame scans, subtitle semantics, role/style/speed,
  thumbnail, frame inventory, prompt/reveal, source namespace, and stray-file gates passed. No
  black interval was found across either 5,052-frame stream.
- Original-resolution evidence covered 27 guided/vocabulary and 17 image-only listening frames.
  Automated layout checks found zero center error, no wraps, and bounds L120/R926/T668/B949
  without clipping or overlap. Direct inspection of all 44 frames, including all four guided and
  listening s08 frames, confirmed the curbside boarding correction and whole-video continuity;
  guided overlays do not obscure the boarding action.
- Guided/vocabulary contact sheet: 3920×17024, SHA-256
  `9c3bfd87e443da909e4fe8d18e4ec537a2c760e2a7113ca8c0674884ec309e2f`
- Listening contact sheet: 3920×10944, SHA-256
  `f4a87f6a0e21e9c5086092f60aada669ed71cd3efa66469549d6daa20fe4a08d`
- Visual-metrics SHA-256:
  `4f9fbdbf3279021fa22be3f5c3233a82d1a175f114b2128b5ab5cfa8374915ca`
- Visual-QA record SHA-256:
  `8e1e048bc62bf3166167138f0c6a7dab11b8594267f93ac743ffd7710007cc30`

## Immutable reuse, bundle, and remote boundary

- After the task container was stopped and removed and `127.0.0.1:50121` was unavailable, the
  exact build command exited zero by immutable reuse.
- All 319 v9 records, including media, metadata, and illustration source/production files,
  retained identical mode, inode, nanosecond mtime, size, and SHA-256; inventory root
  `6142b089131c12e40624b8443e4decec89335ad611faddc69c4aca1dc6656740`.
- All four visual-evidence records retained the same identity; inventory root
  `cc4ad1ba1a85a1248eef5b15131390f411648ac605edc0d8cfba6339589c1318`.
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
- exact focused audio/media/CLI/bundle suite: 214 passed
- schema-contract suite after the expected-RED: 49 passed
- asset checks: 2 passed
- full pytest with coverage: 549 passed in 133.65 seconds; 87% total coverage
- Ruff, strict mypy over 25 source files, and generated-schema drift checks
- batch validation for both batches: all 20 books valid, zero errors/warnings
- batch export drift checks for both batches: current, no drifted books
- independent 35-input/214-output acceptance, immutable reuse inventory, exact bundle inventory,
  and protected-history/catalog gates

The pre-change protected inventory remained exact for 3,574 historical/existing external records
and 265 protected repository/catalog/bundle records. The two excluded records were the authorized
`book.yaml` and `storyboard.yaml` projections, whose bytes reconstructed exactly to the baseline
after reversing their one URI substitution. `catalog/books.yaml` remained byte-, metadata-, and
inode-identical.

## Tracked scope and continuation

This checkpoint is limited to the canonical s08 URI plus its deterministic storyboard projection,
the one authorized 0013 semantic-digest contract value, v9 metadata, manifest, subtitles, media QA,
and this report. Generated media, visual evidence, bundle, credentials, OAuth tokens, and receipts
remain ignored and untracked.

Do not perform a book-specific upload from this checkpoint. A fresh dry run is allowed, but the
parent workflow may begin coordinated publication only after all three corrected v9 books pass
final acceptance and the owner explicitly resumes uploads after confirming the quota reset. It
must then require a complete execute receipt plus authenticated and anonymous read-back before
claiming publication or changing catalog state.
