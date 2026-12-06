# Book 0012 v8 audio and video review

- Book: `0012` — `パンを つくります`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated, original-resolution visual, immutable-reuse, and publication gates passed
- Language-review scope: no professional Japanese-language review is claimed

## Build identity and lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| v8 manifest SHA-256 | `8df9456647f46e767924575f6939649a4d4632293c08b3c2e3f48609241f276d` |
| Immutable predecessor | `manifest.json` — `4deb335710f3b179bf607a6808c4210c5dd1cc48417fc607a5b5208af439f981` |
| Input/output inventory | 35 inputs rehashed; 204 outputs matched exact size and SHA-256 |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image | `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-nemo-0012-v8`; ID prefix `b113470dd845` (stopped and removed after the live build) |
| Narrator | 女声4, style `10003`, speed `0.88` / `0.96` by segment |
| Mina | 女声1, style `10005` |
| Yuki | 女声3, style `10004` |

The container image ID, repository digest, configured image, live engine version, and required style
IDs were checked before synthesis. All 38 source query records were independently audited: narrator
style `10003` appears 32 times, Yuki `10004` four times, and Mina `10005` twice; 22 queries use
speed `0.88` and 16 use `0.96`.

The live-build command completed with captured exit code zero and installed the final manifest
atomically. Acceptance additionally required all 35 input hashes, all 204 output size/hash records,
the independent media checks below, and a later identical engine-off reuse run with captured exit
code zero.

## Retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Final video | `video/0012/0012-final-v8.mp4` | `10545b50dd10308a721346947bf5ca3b2be928a8fd3b5194265a7ecc44cd1b30` |
| Preview | `video/0012/0012-preview-v8.mp4` | `d82e9e590db65b0a26544b9877ba626bf07c500b15c5ef42a2e8495744796da9` |
| Thumbnail | `thumbnails/0012-v8.jpg` | `548c4e8cb4d0ec10d599319f25ca3f2385e3d6b367d72ffc17ca99fd223c077e` |
| Japanese subtitles | `books/level-0a/batch-0002/0012-pan-o-tsukurimasu/subtitles/v8/ja.srt` | `853486f8a15ccbd3a69d08f42232f70285aa5f7e5d3e05e96fe4be70db583a02` |
| Traditional Chinese subtitles | `books/level-0a/batch-0002/0012-pan-o-tsukurimasu/subtitles/v8/zh-TW.srt` | `9ecc476aa175eb229f8d7037672aabcf0defb8880bb907f4a25b1516f76cd565` |
| Machine QA report | `reports/batch-0002/0012-v8-media-qa.json` | `8751c5dbc077155f619e7208bb835499814959282de400fa1392b6aa9944ed55` |

Generated binary media remains outside Git.

## Automated media QA

| Check | Result |
| --- | --- |
| Complete v8 namespace | exactly 301 files: manifest, 204 outputs, and 96 allowed preview/final intermediates; no stray temporary files |
| Stream structure | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present |
| Audio | 48 kHz stereo; `-16.19` LUFS; `-4.49` dBTP; LRA `5.9` LU |
| Duration | `167.633` seconds |
| Decode / black scan | complete decode passed; no forbidden black interval |
| Subtitles | 43 Japanese cues and 37 Traditional Chinese cues, monotonic and within duration |
| Frames | exact 46-frame canonical inventory |
| Thumbnail | JPEG, 1280×720, 191,960 bytes, below 2 MB |
| Artifact-aware validation | valid; zero errors and zero warnings |

## Original-resolution visual review

The retained 3920×15808 contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/.v8-book-0012-evidence/0012-v8-alignment-contact-sheet-full-resolution.png`
with SHA-256 `cac64bd8185a2492238a5b59b6395be1fd26000d922a174973c2573231b29446`.
Its machine-readable measurements are retained beside it as `0012-v8-visual-qa.json` with SHA-256
`fb499500c7bf866edda6e49565e83209f6819acbe61d1623fe2619e144f181f8`.

All 16 guided frames, all 16 listening frames, all five vocabulary prompt/reveal pairs, the cover,
listening transition, vocabulary introduction, and credit frame were reviewed. Guided text is
unwrapped and unclipped; Japanese, furigana, and romaji have maximum measured centre error 0.0 px.
The measured text extent stays inside x 120–1064 px and y 668–872 px. The shortest rendered line is
414 px and the longest is 944 px. Every listening frame is pixel-identical to its canonical
illustration-only render. Vocabulary prompts contain no Traditional Chinese answer; each reveal
changes only the answer region.

Manual review found a coherent bread-making sequence: Mina and Yuki gather flour, water, and salt;
mix and rest the dough; bake two loaves; then share and eat the warm bread. Character appearance,
kitchen geography, ingredients, dough, and finished loaves remain continuous. Images support the
associated lines and vocabulary, with no clipping, accidental dense text, or text-area collision.

## Immutable reuse and protected scopes

Before reuse, the complete v8 inventory contained 301 files and 202,377,886 bytes with root
SHA-256 `6360826058a6ccbae6374c1a1d7d095e964a5a65358c89e64a7fe0df684a8775`.
The separate two-file visual-evidence inventory contained 18,301,323 bytes with root SHA-256
`fd175434a18fe70bf84d37208c81cf10126cecb8ec8e3ac39fcf67173bb2045b`.

After the live build, the task container was stopped and the endpoint was confirmed unavailable.
Repeating the exact build command succeeded by immutable reuse with captured exit code zero. Every
v8 and visual-evidence file retained identical inode, size, modification time, and SHA-256.

The following pre-build and post-reuse protected inventories were also identical:

| Protected scope | Files | Bytes | Root SHA-256 |
| --- | ---: | ---: | --- |
| Batch 0001 external media | 4,669 | 4,434,947,367 | `41833ed542a35ccb198c0d8de21240be8ae1229d48646d40cf4e66ef189634e8` |
| Batch 0001 tracked files | 186 | 5,442,837 | `dbe9a7af3e6c83750e788d0e6c1f44d794551be110ba0dc516ff36f71c3fcec0` |
| Other batch 0002 external files | 480 | 548,518,220 | `885353e5c575d42d6cf92622973e0e75be2ea23db108814cbb2d4e8d2be8fcf6` |
| Book 0012 tracked predecessor/source set | 9 | 39,076 | `c74f96a14ee65973a373d61936e9909b1266fef7e1d5c36300fbae41098e2148` |
| Other batch 0002 tracked files | 84 | 673,544 | `3938e4bb612eb8adbe036c008861c99d263f884089fbb2acdb6be0c2fb4a51cf` |

## Publication decision

Technical media, visual, immutable-reuse, upload, and remote read-back gates passed. The public
video is `https://www.youtube.com/watch?v=XjwfzAMPSaQ`. The catalog may record
`youtube_public`. The public description discloses that this is a self-study project that has not
received professional proofreading and invites timestamped corrections.
