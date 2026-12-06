# Book 0011 v8 audio and video review

- Book: `0011` — `あかい ポスト`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated, original-resolution visual, immutable-reuse, and publication gates passed
- Language-review scope: no professional Japanese-language review is claimed

## Build identity and lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| v8 manifest SHA-256 | `1af6946b301514af34a5696960b2a7f984030bb2bbc8e7f3a88d2d9bcdbcc0de` |
| Immutable predecessor | `manifest.json` — `36b5188f1ff931a34913a0d277071f82f2956cb0f0f65b2f4ab7f24884b56e1a` |
| Input/output inventory | 35 inputs rehashed; 204 outputs matched exact size and SHA-256 |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image | `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-nemo-0011-v8`; ID `8b4c3c1397bfc4ebb8669f035e081a433876e3297fdb73c21af906232498f682` (stopped and removed after the live build) |
| Narrator | 女声4, style `10003`, speed `0.88` / `0.96` by segment |
| Mina | 女声1, style `10005` |
| Yuki | 女声3, style `10004` |

The container image ID, repository digest, configured image, live engine version, and required style
IDs were checked before synthesis. All 38 source query records were independently audited: narrator
style `10003` appears 34 times, Yuki `10004` twice, and Mina `10005` twice; 22 queries use speed
`0.88` and 16 use `0.96`.

The original live-build command's process handle detached before its numeric exit status and JSON
stdout could be retained. It was not accepted on that basis. Acceptance required the atomically
installed final manifest, all 35 input hashes, all 204 output size/hash records, the independent
media checks below, and a later identical engine-off reuse run with a captured exit code of zero.

## Retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Final video | `video/0011/0011-final-v8.mp4` | `f4759561ca57362f5391bb79c6b847d47ab1a530aaa50709a1017f90f5dc3239` |
| Preview | `video/0011/0011-preview-v8.mp4` | `894ad9c12fb85ed9c6c791319736c8579f2b7ce03316f6a3ff6daa2ccb6ed067` |
| Thumbnail | `thumbnails/0011-v8.jpg` | `9ea60861d06980fce770c31e16ba3dd70f1a1a4dbaf2502fe1e75f0823f92ce1` |
| Japanese subtitles | `books/level-0a/batch-0002/0011-akai-post/subtitles/v8/ja.srt` | `0539fa4a9be3651b84558dfe4f623449e9587952eb200ef7889aa12aaa5f63cc` |
| Traditional Chinese subtitles | `books/level-0a/batch-0002/0011-akai-post/subtitles/v8/zh-TW.srt` | `12054596ecf817edcc5d694c9e12403dbe0de660148bd698d9dff8250928791f` |
| Machine QA report | `reports/batch-0002/0011-v8-media-qa.json` | `5991683df2f29adab3f1cfe6adde20c99583936a71b47651d9ba2effb72812ca` |

Generated binary media remains outside Git.

## Automated media QA

| Check | Result |
| --- | --- |
| Complete v8 namespace | exactly 301 files: manifest, 204 outputs, and 96 allowed preview/final intermediates; no stray temporary files |
| Stream structure | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present |
| Audio | 48 kHz stereo; `-16.06` LUFS; `-4.47` dBTP; LRA `7.0` LU |
| Duration | `176.467` seconds |
| Decode / black scan | complete decode passed; no forbidden black interval |
| Subtitles | 43 Japanese cues and 37 Traditional Chinese cues, monotonic and within duration |
| Frames | exact 46-frame canonical inventory |
| Thumbnail | JPEG, 1280×720, 192,008 bytes, below 2 MB |
| Artifact-aware validation | valid; zero errors and zero warnings |

## Original-resolution visual review

The retained 3920×15808 contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0002/.v8-book-0011-evidence/0011-v8-alignment-contact-sheet-full-resolution.png`
with SHA-256 `4b801ee620fe4c06a9ee073bacad1a878598924d6290f9dd8163aa0827a4b9e8`.
Its machine-readable measurements are retained beside it as `0011-v8-visual-qa.json` with SHA-256
`7792e7b0d5d62347061618cb08309c5e4dc212efe1b39882b92f7a2ad361a380`.

All 16 guided frames, all 16 listening frames, all five vocabulary prompt/reveal pairs, the cover,
listening transition, vocabulary introduction, and credit frame were reviewed. Guided text is
unwrapped and unclipped; Japanese, furigana, and romaji have maximum measured centre error 0.0 px.
The measured text extent stays inside x 120–1104 px and y 668–872 px. The shortest rendered line is
450 px and the longest is 984 px. Every listening frame is pixel-identical to its canonical
illustration-only render. Vocabulary prompts contain no Traditional Chinese answer; each reveal
changes only the answer region.

Manual review found stable Mina/Yuki appearance, clothing, bags, post-office geography, red postbox,
letter state, and return-walk continuity. Images support the associated lines and vocabulary, with
no clipping, accidental dense text, or text-area collision.

## Immutable reuse and protected scopes

Before reuse, the complete v8 inventory contained 301 files and 239,725,034 bytes with root
SHA-256 `6ed2f322fdc6266757da221a6ec37df8c824f3d83cb5027c544bd3048e577d35`.
The separate two-file visual-evidence inventory contained 23,289,376 bytes with root SHA-256
`760fd1dd6e669c6a7977b0c09860884220378f3a29ae26dd5c78807d0eaae47a`.

After the live build, the task container was stopped and the endpoint was confirmed unavailable.
Repeating the exact build command succeeded by immutable reuse with captured exit code 0. Every
v8 and visual-evidence file retained identical inode, size, modification time, and SHA-256.

The following pre-build and post-reuse protected inventories were also identical:

| Protected scope | Files | Bytes | Root SHA-256 |
| --- | ---: | ---: | --- |
| Batch 0001 external media | 4,669 | 4,434,947,367 | `41833ed542a35ccb198c0d8de21240be8ae1229d48646d40cf4e66ef189634e8` |
| Batch 0001 tracked files | 186 | 5,442,837 | `dbe9a7af3e6c83750e788d0e6c1f44d794551be110ba0dc516ff36f71c3fcec0` |
| Other batch 0002 external files | 181 | 285,869,522 | `bb0a074632a2472e865db4973769268dc149d488ce9e15cca2d8d0f2e991e708` |
| Book 0011 tracked predecessor/source set | 9 | 32,806 | `50989323abfa9590129712cb8275a0e26ef1c29d25cdf2fe2365ed3cdc809558` |
| Other batch 0002 tracked files | 81 | 364,009 | `874625f7d0a4defe60470162f7ad096f6f3ee6ead501ff504f8999fe566866eb` |

## Publication decision

Technical media, visual, immutable-reuse, upload, and remote read-back gates passed. The public
video is `https://www.youtube.com/watch?v=ck31PNcM7bM`. The catalog may record
`youtube_public`. The public description discloses that this is a self-study project that has not
received professional proofreading and invites timestamped corrections.
