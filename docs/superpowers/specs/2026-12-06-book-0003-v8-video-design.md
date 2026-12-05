# Book 0003 v8 Video and YouTube Bundle Design

Date: 2026-12-06

Status: Approved in conversation; awaiting review of this written specification

## 1. Goal and scope

Produce book `0003`, `えきで`, as a complete immutable v8 graded-reader
video using the accepted book `0002` production format. Deliver a centralized
local YouTube upload bundle for owner review before any manual publication.

The work is limited to book `0003`. It does not change the approved story,
Traditional Chinese translation, schema-3 alignment, vocabulary, storyboard,
or illustrations; generate media for books `0004`–`0010`; upload or modify a
YouTube video; or replace any existing artifact.

## 2. Selected approach and alternatives

The selected approach is a complete v8 production build: synthesize the locked
VOICEVOX cast, render both learning passes and vocabulary review, run technical
and original-resolution visual QA, prove immutable reuse with the voice engine
unavailable, and assemble the complete upload bundle.

The alternatives considered were:

1. create only a low-cost preview and defer final media, which reduces initial
   rendering work but adds an extra approval and build cycle;
2. render only the final MP4 and defer subtitles, thumbnail, metadata, and the
   upload bundle, which produces an incomplete hand-off and weakens the proven
   release workflow.

The complete build is selected because book `0002` already proves the v8
pipeline and book `0003` has accepted schema-3 content, storyboard, images, and
an `assets_ready` baseline manifest.

## 3. Source and immutability contract

`books/level-0a/batch-0001/0003-eki-de/book.yaml` remains the canonical content
source. The tracked derived exports must remain byte-consistent with it. The
existing `manifest.json` and all eight registered illustrations are immutable
inputs whose bytes and SHA-256 values must be preserved.

The first media build creates `manifest-v8.json` from the exact book-`0003`
`assets_ready` predecessor. V8 requires schema 3, the same book identity, and a
valid initial-rollout lineage. All audio, frames, preview and final video,
thumbnail, subtitles, QA evidence, and manifest destinations are versioned.

If a destination already exists, identical complete output may be reused only
after source, lineage, inventory, hashes, and fresh technical QA pass. A
different byte at any immutable destination is a hard collision: the build
stops and does not overwrite or partially install a replacement.

## 4. Video and audio experience

The 1920×1080, 30 fps timeline follows the accepted v8 learning format:

1. three-second cover with `0A`, `#0003`, `えきで`, and the main illustration;
2. guided complete story with illustration and aligned Japanese, furigana, and
   romaji, highlighting the current spoken units;
3. two-second `もういちど　ききましょう` transition;
4. complete image-only listening pass with no embedded Japanese, furigana,
   romaji, or Traditional Chinese;
5. `ことば` introduction and five prompt/reveal vocabulary cards for `駅`,
   `切符`, `電車`, `ホーム`, and `階段`;
6. five-second credit frame.

Each vocabulary prompt shows progress, Japanese, reading, and romaji and plays
the word once. Traditional Chinese appears only after that audio ends plus at
least two seconds, then the same word plays again.

The locked VOICEVOX Nemo 0.26.0 cast is:

- narrator: audition card 10, style ID `10003`;
- Ken: audition card 23, style ID `10000`;
- Yuki: audition card 7, style ID `10004`;
- Mina: audition card 1, style ID `10005`.

The guided story and vocabulary use `speedScale: 0.88`; the listening story
uses `speedScale: 0.96`. The credit text is exactly:

```text
企画・制作：Vincent Chou／Japanese Graded Readers
音声：VOICEVOX Nemo
```

## 5. YouTube metadata and centralized bundle

Tracked metadata lives under:

```text
books/level-0a/batch-0001/0003-eki-de/youtube/v8/
```

The title is exactly:

```text
日文分級讀本 0A #0003｜えきで｜附羅馬字・繁中字幕
```

The description follows the accepted public template and prominently states
that the creator is a Japanese self-learner, the material may contain errors,
and viewers are welcome to report specific corrections. It also describes the
learning sequence, caption languages, VOICEVOX credit, production credit, a
short English disclosure, and hashtags without internal diagnostics.

The complete local bundle is installed atomically at:

```text
output/youtube/batch-0001/0003-eki-de/v8/
```

It contains exactly:

```text
0003-final-v8.mp4
0003-thumbnail-v8.jpg
0003-ja-v8.srt
0003-zh-TW-v8.srt
title.txt
description.txt
upload-checklist.md
checksums.sha256
```

`checksums.sha256` covers the other seven files in stable lexical order. The
bundle is ignored by Git, copies rather than moves canonical artifacts, reuses
an existing byte-identical bundle, and rejects any mismatched destination.

The upload checklist specifies public visibility, Education category, not made
for kids, both subtitle tracks, the supplied thumbnail, and post-upload remote
read-back. The workflow itself performs no YouTube mutation.

## 6. Verification and visual review

Repository acceptance requires the locked install state, Ruff, mypy, pytest,
schema drift, ten-book validation, ten-book export drift, repository diff
checks, and exact protected-input inventories to pass.

Live media acceptance requires:

- exact v8 predecessor lineage and book/schema/version identity;
- the locked speaker style IDs and speed scales for every utterance;
- valid normalized audio with no missing, empty, clipped, or unintended silent
  segment;
- one H.264/yuv420p video stream and one AAC 48 kHz stereo stream;
- 1920×1080 at 30 fps, faststart, target loudness, and successful full decode;
- exact semantic frame inventory and no forbidden black intervals;
- canonical Japanese and Traditional Chinese subtitle timing and content;
- a 1280×720 JPEG thumbnail no larger than 2 MB.

Original-resolution review samples every guided-story line, the listening
pass, and all five vocabulary prompt/reveal pairs. It verifies Japanese,
furigana, and romaji centres; current-unit highlighting; no clipping or text
overlap; hidden Chinese on prompt cards; hidden embedded text in the listening
pass; readable platform direction and character continuity; and safe use of
the accepted station illustrations.

After acceptance, the voice engine is stopped and the identical build command
is repeated. Reuse must succeed without synthesis and without changing any v8
byte. The final bundle is then assembled and independently rehashed.

## 7. Failure handling and hand-off

Any validation, synthesis, rendering, lineage, inventory, checksum, technical
QA, or visual-review failure leaves the final v8 manifest and upload bundle
uninstalled. Recovery creates no replacement in an existing immutable v8
namespace; a corrected source would require an explicit new design and version.

The owner receives the final and preview videos, thumbnail, Japanese and
Traditional Chinese subtitles, v8 manifest, machine QA, original-resolution
visual evidence, review report, metadata, checksums, and centralized upload
bundle. The hand-off records the exact tested commit and remote branch and
states that automated checks do not constitute professional Japanese-language
review. Owner review remains required before manual publication.
