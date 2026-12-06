# Book 0013 v8 audio and video review

- Book: `0013` — `バスは まだ？`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated, original-resolution visual, immutable-reuse, and publication gates passed
- Language-review scope: no professional Japanese-language review is claimed

## Build identity and lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| v8 manifest SHA-256 | `84cc1314cb25afd10f9efad9a9125d414f4f479421f01b63c71a69c4182b3129` |
| Immutable predecessor | `manifest.json` — `25104bf6e22a49c937f234a07c2f57bf06dc2c9f2515b56a3fa685e113f40424` |
| Input/output inventory | 35 inputs rehashed; 214 outputs matched exact size and SHA-256 |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image | `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-batch0002-task8-voicevox`; ID prefix `369b91c86a00` (stopped and removed after the live build) |
| Narrator | 女声4, style `10003`, speed `0.88` / `0.96` by segment |
| Mina | 女声1, style `10005` |
| Yuki | 女声3, style `10004` |

The image digest, live engine version, `127.0.0.1:50121` mapping, and all required style IDs were
checked before synthesis. The book has 17 story lines and five vocabulary items, so the exact
source-query count is `2 × 17 + 1 + 5 = 40`; the four audio families contain 160 outputs, and the
timeline contains `2 × 17 + 2 × 5 + 4 = 48` canonical frames. Adding the six fixed final outputs
gives exactly 214 manifest outputs. All 40 source queries passed: narrator style `10003` appears 32
times, Yuki `10004` four times, and Mina `10005` four times; 23 queries use speed `0.88` and 17 use
`0.96`.

## Retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Final video | `video/0013/0013-final-v8.mp4` | `72ad3a9028dc9b42a4bba5833a7eaaf774595c25ed5365ea55cd49215f8604fb` |
| Preview | `video/0013/0013-preview-v8.mp4` | `dfba74df8cc797693daea4f1fad461c76f9bc8a15f85c36d60e64c1da3ded138` |
| Thumbnail | `thumbnails/0013-v8.jpg` | `c00d29062f0ed58587e8d0e75c1a30cd59c148b9c39bd2db3f928e757c3e128b` |
| Japanese subtitles | `books/level-0a/batch-0002/0013-bus-wa-mada/subtitles/v8/ja.srt` | `34a08f1a03bc75f6febcbc98506faebcf437058ad1b6af22a346b2f2ae67487e` |
| Traditional Chinese subtitles | `books/level-0a/batch-0002/0013-bus-wa-mada/subtitles/v8/zh-TW.srt` | `7c60f83aacdc5b942756a0e1c252e444cf70b195cf20f984ebbe95ae2f09c735` |
| Machine QA report | `reports/batch-0002/0013-v8-media-qa.json` | `27434f086d4a7af598321ef328db661afb78a0412b9abde73f0b404fba200486` |

Generated binary media remains outside Git.

## Automated media QA

| Check | Result |
| --- | --- |
| Complete v8 namespace | exactly 315 files: manifest, 214 outputs, and 100 allowed preview/final intermediates; no stray temporary files |
| Stream structure | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present |
| Audio | 48 kHz stereo; `-16.21` LUFS; `-4.47` dBTP; LRA `6.0` LU |
| Duration | `168.400` seconds |
| Decode / black scan | complete decode passed; production `blackdetect=d=0.25:pix_th=0.02` found no interval |
| Subtitles | 45 Japanese cues and 39 Traditional Chinese cues, exact canonical semantics and within duration |
| Frames | exact 48-frame canonical inventory |
| Thumbnail | JPEG, 1280×720, 306,522 bytes, below 2 MB |
| Artifact-aware validation | valid; zero errors and zero warnings |

## Original-resolution visual review

The retained 3920×17024 contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/.v8-book-0013-evidence/0013-v8-alignment-contact-sheet-full-resolution.png`
with SHA-256 `31896a45f32e5a314fabbd2e20593a21e9e3c6a8633bfde3a5b5646850c1b617`.
Its machine-readable measurements are retained beside it as `0013-v8-visual-qa.json` with SHA-256
`44f9934e50128ad05061aefe241a98f85219c84000e8e03c011b5f43fc496df8`.

All 17 guided frames, all 17 listening frames, all five vocabulary prompt/reveal pairs, the cover,
listening transition, vocabulary introduction, and credit frame were reviewed. Guided text is
unwrapped and unclipped; Japanese, furigana, and romaji have maximum measured centre error 0.0 px.
The measured text extent stays inside x 120–926 px and y 668–949 px. The shortest rendered line is
374 px and the longest is 806 px. Every listening frame is pixel-identical to its canonical
illustration-only render. Vocabulary prompts contain no Traditional Chinese answer; each reveal
changes only the answer region.

Manual visual review found a coherent waiting sequence: Mina reaches the bus stop, checks the
clock and empty road, meets Yuki, waits again, sees the blue bus approach, confirms it, and boards.
The same stop sign, bench, clock, road, characters, and bus remain visually continuous. Images
support the associated lines and vocabulary with no clipping, accidental dense text, logo, or
text-area collision.

## Immutable reuse and protected scopes

Before reuse, the complete v8 inventory contained 315 files and 300,233,040 bytes with root
SHA-256 `591f9513c5121b520e0130f6d6478e38fdbc8b204794da47c668ee53baf421ac`.
The separate two-file visual-evidence inventory contained 52,122,885 bytes with root SHA-256
`25d27923e3fd91dba4f1bc3366b2f7b8e8f781e329d47884d94da188361dfd4e`.

After the live build, the task container was stopped and the endpoint was confirmed unavailable.
Repeating the exact build command succeeded by immutable reuse with captured exit code zero. Every
v8 and visual-evidence file retained identical inode, size, modification time, and SHA-256.

The following pre-build and post-reuse protected inventories were identical:

| Protected scope | Files | Bytes | Root SHA-256 |
| --- | ---: | ---: | --- |
| Batch 0001 external media | 4,669 | 4,434,947,367 | `41833ed542a35ccb198c0d8de21240be8ae1229d48646d40cf4e66ef189634e8` |
| Batch 0001 tracked files | 186 | 5,442,837 | `dbe9a7af3e6c83750e788d0e6c1f44d794551be110ba0dc516ff36f71c3fcec0` |
| Other batch 0002 external files | 779 | 768,831,728 | `264f57882fa13c174df4ffa9fbd0c6dcaaa164ce2969e2df2cae4ac1459507c6` |
| Book 0013 tracked predecessor/source set | 9 | 39,066 | `f9f98fbb40f2e12a302dac2773cf08e7c33fa567a334340a3a14a482de2e60d5` |
| Other batch 0002 tracked files | 87 | 989,326 | `7f2fa3a76bce39fe0fce1a243ebbc7a71eace06ede5f27e115010f83b01f265e` |

## Publication decision

Technical media, visual, immutable-reuse, upload, and remote read-back gates passed. The public
video is `https://www.youtube.com/watch?v=9TgzemxEJQY`. The catalog may record `youtube_public`.
The public description discloses that this is a self-study project that has not received
professional proofreading and invites timestamped corrections.
