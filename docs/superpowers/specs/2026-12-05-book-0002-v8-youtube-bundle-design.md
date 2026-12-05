# Book 0002 v8 Video and Centralized YouTube Bundle Design

Date: 2026-12-05

Status: Approved in conversation; awaiting review of this written specification

## 1. Goal and scope

Produce book `0002`, `あおい かさ`, as a complete immutable v8 graded-reader
video that matches the approved learning experience of book `0001`. Deliver the
video for owner review before publication and create one centralized YouTube
upload bundle containing every file needed for a manual public upload.

The work also backfills a centralized upload bundle for the existing immutable
book `0001` v7 artifacts. It does not re-render or alter book `0001`, upload or
mutate any YouTube video, or generate media for books `0003`–`0010`.

## 2. Decisions

- Book `0002` uses the approved two-pass learning flow, five-word review, fixed
  credits, VOICEVOX Nemo cast, and 1920×1080 media profile from book `0001`.
- Book `0002` moves from schema 2 to schema 3 so each visible Japanese unit has
  its own reading, romaji, and spacing data. Romaji must sit directly below its
  matching Japanese unit.
- A new immutable `v8` artifact format is the rollout format for books
  `0002`–`0010`. Book `0002` is the first build; the remaining books are outside
  this task.
- The owner reviews the final video before manually uploading it as public.
- Upload-ready copies live under `output/youtube/`. Generated binary bundles are
  local deliverables and are ignored by Git.
- The publication state machine gains `youtube_public`; public publication is
  not represented as `youtube_unlisted`.

## 3. Considered approaches

1. **Use a new v8 rollout format — selected.** This preserves book `0001` v7,
   gives book `0002` current per-unit alignment, and establishes one format for
   the rest of the batch.
2. **Build book 0002 with the older v4 path.** This is faster but preserves the
   older alignment limitations that prompted the book `0001` corrections.
3. **Redesign all artifact versioning before book 0002.** Separating per-book
   revision numbers from renderer revisions is attractive for a very large
   library, but it would delay the next video and expands this task beyond the
   proven batch workflow.

## 4. Canonical content changes

The story remains eight scenes with the same plot, speakers, vocabulary, and
illustrations. Only these content changes are allowed:

1. Convert every line to schema-3 alignment spans. Preserve the existing
   spoken Japanese, full-line Hepburn romaji, and Traditional Chinese unless an
   approved consistency correction below requires a change.
2. Change the Chinese summary from a yellow ownership mark to a white mark,
   matching scenes `s07` and `s08` and the existing illustrations.
3. Change scene `s04` from `ケンは店の前で雨を見ています。` to
   `ケンは入口で雨を見ています。`, because every visual and continuity
   record places Ken at the office entrance. Change the corresponding Chinese
   translation to `健在入口處望著雨。他沒有傘。`.

No other story or vocabulary rewrite is authorized by this design. The
self-study/error-correction disclosure remains mandatory because this work is
not represented as professional Japanese-language review.

## 5. Video and audio experience

The timeline is:

1. Three-second cover with level, book number, Japanese title, and illustration.
2. Guided complete story with Japanese, furigana, and per-unit romaji at speed
   `0.88`.
3. Two-second `もういちど　ききましょう` intermission.
4. Complete listening pass with no embedded story text at speed `0.96`.
5. `ことば` introduction and five seven-second prompt/reveal vocabulary cards.
6. Five-second credit frame.

The locked VOICEVOX Nemo assignments are narrator audition card 10, Mina card
01, and Ken card 23. Vocabulary uses the narrator at speed `0.88`. The pinned
engine remains Nemo 0.26.0 at the digest recorded in `config/voice-cast.yaml`.

The final credit text remains:

```text
企画・制作：Vincent Chou／Japanese Graded Readers
音声：VOICEVOX Nemo
```

## 6. Immutable v8 lineage

Book `0002` currently has an `assets_ready` baseline `manifest.json`. Its first
media build creates `manifest-v8.json` and binds the exact baseline manifest
bytes and SHA-256 as its predecessor. V8 requires schema 3 and is admitted only
for an initial media rollout whose baseline manifest belongs to the same book
and is in `assets_ready` state. This prevents accidentally applying the initial
rollout path to book `0001`, whose media already has versioned lineage.

All v8 paths are versioned, including audio, preview and final video, frames,
subtitles, thumbnail, QA evidence, and the manifest. If a complete v8 manifest
already exists, reuse is allowed only when lineage, source inputs, complete
inventory, output hashes, and fresh technical QA match. Any mismatch fails
closed without overwriting the existing version.

Historical book `0001` artifacts and the book `0002` baseline manifest are
hashed before and after the build. V8 is installed only after every media and
visual gate passes.

## 7. Centralized YouTube bundle

Add a deterministic bundling command that reads an accepted versioned manifest,
verifies every selected source size and SHA-256, and assembles the bundle in a
staging directory before an atomic final install. An existing identical bundle
is reused; an existing bundle with any different byte fails closed.

The two bundle roots for this task are:

```text
output/youtube/batch-0001/0001-asa-desu/v7/
output/youtube/batch-0001/0002-aoi-kasa/v8/
```

Book `0002` contains exactly:

```text
0002-final-v8.mp4
0002-thumbnail-v8.jpg
0002-ja-v8.srt
0002-zh-TW-v8.srt
title.txt
description.txt
upload-checklist.md
checksums.sha256
```

Book `0001` uses the same naming rule with `0001` and `v7`. The bundle copies
existing accepted artifacts; it never moves or modifies canonical sources.
`checksums.sha256` covers the other seven files in stable lexical order and
does not hash itself.

`title.txt` for book `0002` is exactly:

```text
日文分級讀本 0A #0002｜あおい かさ｜附羅馬字・繁中字幕
```

`description.txt` follows the approved public template: prominent self-study
and possible-error disclosure, book identity, three-step learning method,
caption languages, VOICEVOX credit, production credit, short English disclosure,
and hashtags. It contains no internal diagnostics or publication-state notes.

`upload-checklist.md` specifies public visibility, Education category, not made
for kids, both subtitle tracks, the supplied thumbnail, and post-upload
read-back of channel, title, description, caption languages, thumbnail, and
visibility.

## 8. Publication states and book 0001

Documentation and catalog rules support two remotely verified publication
states: `youtube_unlisted` and `youtube_public`. The selected state must match
remote read-back; it is not inferred from the intended upload setting.

Book `0001` is currently publicly accessible with the approved title, supplied
thumbnail as confirmed by the owner, and Japanese plus Traditional Chinese
caption tracks. Its remote description still has two leading spaces on each
non-empty line after the first paragraph. Record that as an unresolved
read-back warning and do not claim byte-for-byte description acceptance until
the remote copy is corrected. Backfilling its local upload bundle does not
change the remote video.

## 9. Verification and failure handling

Source tests must cover:

- v8 schema-3 admission and exact baseline-manifest lineage;
- rejection of a wrong book, wrong baseline state, missing predecessor, source
  mutation, existing-manifest collision, and incomplete inventory;
- book `0002` per-unit Japanese, reading, romaji, and spacing completeness;
- exact approved consistency corrections and no unintended story changes;
- bundle inventory, canonical filenames, source hash verification, stable
  checksum ordering, atomic install, identical reuse, and mismatch rejection;
- clean public title and description files with no internal metadata leakage;
- book `0001` v7 and all older version behavior remaining unchanged.

Live media acceptance requires one H.264/yuv420p video stream, one AAC 48 kHz
stereo stream, 1920×1080 at 30 fps, faststart, target loudness, full decode, no
forbidden black intervals, exact semantic frame inventory, canonical Japanese
and Traditional Chinese subtitles, and a 1280×720 thumbnail no larger than
2 MB.

Original-resolution review covers every guided-story line and all five
vocabulary prompt/reveal pairs. Japanese, furigana, and romaji centres must
match; text must not overlap or clip; Chinese must stay hidden on prompt cards;
and illustrations must preserve umbrella colours, ownership marks, character
continuity, and the subtitle-safe area.

Any validation, synthesis, rendering, inventory, checksum, or review failure
leaves the final v8 manifest and final output bundle uninstalled. No historical
artifact or versioned destination may be overwritten during recovery.

## 10. Deliverables and hand-off

The owner receives clickable paths to the book `0002` final video, preview,
thumbnail, both subtitles, manifest, machine QA, visual evidence, human review,
and centralized upload bundle. The hand-off states the verified commit and
remote branch, test and media results, and any language-review limitation.

The owner watches the final video before publication. Direct YouTube upload,
title or description mutation, and visibility changes are outside this task.
