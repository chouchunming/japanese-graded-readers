# Book 0003 v8 audio and video review

- Book: `0003` — `えきで`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated and original-resolution visual QA passed; no professional language review is claimed
- Publication: owner review and YouTube publication remain pending

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Current artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| Manifest SHA-256 | `4393a51b0d8c0d4e5109b8af262c793e2cefdacb4da6f8edc64a23384b40f641` |
| Immutable predecessor | `manifest.json` — `d108cd79c8b473c3bd99c788bc0679f3469785f29c79fcaddb38befb3c235149` |
| Input inventory | 35 source and artifact hashes, all independently rehashed |
| Manifest inventory | 204 outputs; unique logical names and URIs; no mixed-version namespace |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image | `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-nemo-0003-v8`; ID `2bd9dce5c698efc13f6d34499215c647d0732d68f1ea4d04ad14b35cc1efb639` (removed after build) |
| Narrator | 女声4, speaker UUID `3f98f123-fa9a-4ad0-96ba-2a1bae922433`, style `10003` |
| Mina | 女声1, speaker UUID `abccafa5-174f-44d8-b70c-c41eebb3061c`, style `10005` |
| Yuki | 女声3, speaker UUID `be15f40d-a95a-4fb3-b298-a59fdd727af1`, style `10004` |
| Ken | 男声2, speaker UUID `7ecc7a17-1465-4b22-a3b5-842a110ff55e`, style `10000` |

The container's image ID, repository digest, and configured image were checked against the pinned
digest before synthesis. The live engine reported version `0.26.0` and exposed all four required
style IDs. The v8 manifest records the exact immutable source predecessor and the complete input
snapshot, including both alignment implementation modules.

Pre-build and post-reuse protected inventories were byte-identical:

| Protected scope | Files | Bytes | Root SHA-256 |
| --- | ---: | ---: | --- |
| Accepted book `0001`–`0002` media | 420 | 255,557,077 | `b7f4f480ac933e35d68c5e291fba1b75b76da274dce7d28f8d09c7db0b069406` |
| Book `0003` tracked predecessor/source set | 7 | 40,444 | `32b5be9405728d430c5f996596bb1eb30aa528faa04de90853c48b27dbf8f52c` |
| Book `0003` source illustrations (8 WebP + 10 PNG) | 18 | 33,069,071 | `ea848aab7f36bc7a9aef8d000e2b63352a41b69cdce7f8842358d67a1cbeca35` |

The build therefore changed neither accepted book `0001`–`0002` media, the immutable book `0003`
predecessor, nor any source illustration. Books `0004`–`0010` were not rendered.

## v8 retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Preview | `video/0003/0003-preview-v8.mp4` | `6bd7486eac85d849c2094aa14c54f3993f2e70cc819aafa440b1d6088ec4f296` |
| Final | `video/0003/0003-final-v8.mp4` | `9a72e411cdce2efbe6227ac8f078f03a8077b044db5570e5838e3cd4a4715ae0` |
| Thumbnail | `thumbnails/0003-v8.jpg` | `2315bca3d498a890b744ef354085bff30f2f8d66e223487e4842330e0478b0ac` |
| Japanese subtitles | `books/level-0a/batch-0001/0003-eki-de/subtitles/v8/ja.srt` | `16107375387b54dbb5d7ddb0f040793830e8bff5d40b424d1544a34b6d42a053` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0003-eki-de/subtitles/v8/zh-TW.srt` | `39be176764446e4313c1c91fc9da4f349d99eaa59c0696e5ab094de2611a3118` |
| Machine QA report | `reports/batch-0001/0003-v8-media-qa.json` | `0deb425249bee3fed4909f37347b68623a191239761481be94c6a7513d9e1e90` |

No generated binary media is stored in Git.

## Automated media and inventory QA

| Check | Result |
| --- | --- |
| Manifest input rehash | 35/35 paths existed and matched exact SHA-256 |
| Manifest output rehash | 204/204 paths existed and matched exact size and SHA-256 |
| QA output inventory | 203 entries matched the manifest; the 204th manifest output is the QA report itself |
| Audio inventory | 38 processed WAV, 38 processed query JSON, 38 source WAV, 38 source query JSON |
| Voice/query provenance | all 38 source queries matched the exact role style ID and pinned engine digest; 22 used `speedScale: 0.88`, 16 used `0.96` |
| Frame inventory | exact 46/46 canonical semantic frames |
| Container streams | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present (`moov` before `mdat`) |
| Audio | 48 kHz stereo; `-16.15` LUFS; `-4.17` dBTP; LRA `6.4` LU |
| Duration | final `197.600` seconds; canonical source timeline `197608` ms |
| Full decode and black-frame scan | passed; no errors and no forbidden black intervals |
| Subtitles | 43 Japanese cues and 37 Traditional Chinese cues in exact semantic order |
| Thumbnail | JPEG, 1280×720, 293,348 bytes (under 2 MB) |
| Overall machine QA | `passed: true`; `errors: []` |

## Original-resolution visual review

The retained contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v8-book-0003-evidence/0003-v8-alignment-contact-sheet-full-resolution.png`.
It is 3920×15808, has SHA-256
`adf1624ce314e8e7b7531e09e55e0c6428c5cb065f49eb65fc9c0cc6dc1bcf98`, and contains all 16
guided-story frames plus all ten vocabulary prompt/reveal frames without downscaling the original
1920×1080 evidence inputs. The machine-readable measurements are retained beside it as
`0003-v8-visual-qa.json` with SHA-256
`900747d1863fd3d92c1b29ee209edf1071c71271ca5de3557f862ae70cccf4e6`.

| Case | Evidence | Result |
| --- | --- | --- |
| Listening pass | all 16 listening frames were pixel-identical to their canonical illustration-only renders | pass |
| Shortest line | `s01-l02`, rendered text width 359 px | pass |
| Longest line | `s08-l01`, rendered text width 1507 px | pass |
| Wrapped production lines | none of the 16 guided-story frames wrapped | pass |
| Row alignment | Japanese, furigana, and romaji centres; maximum measured centre error 0.0 px | pass |
| Bounds and safe area | no overlap or clipping; measured text extent x 120–1627 px and y 668–872 px | pass |
| Active/inactive colours | both exact palette colours present in every guided frame | pass |
| Five vocabulary prompt/reveal pairs | shared upper blocks pixel-identical; prompt answer regions exactly background; reveal changed only the Chinese answer region | pass |
| Hidden Chinese | absent from every prompt and present only in the corresponding reveal | pass |

Manual inspection at original resolution found stable appearances and clothing for Ken, Mina, and
Yuki; natural hands; and exactly one ticket in scenes `s02`, `s03`, `s05`, and `s06`. Platform 2
remains consistent through `s03`–`s05`; `s06` clearly shows the stairs and left arrow toward
platform 1; `s07`–`s08` consistently show platform 1. The train is stopped for safe boarding in
`s08`. Station geography and afternoon lighting remain continuous, key content stays clear of the
lower text/subtitle area, and there is no unintended branding or readable signage beyond the
required platform numerals and directional arrows. All vocabulary prompt/reveal pairs are centred,
readable, and confine Traditional Chinese to the reveal state.

## Offline immutable reuse

Before reuse, the complete authorized v8 inventory contained 301 files and 294,594,543 bytes with
root SHA-256 `07a4413a255bfd6833cbe9150e6d0e36921f12230bf615caea2f40820f2509fc`.
This consists of the manifest plus its 204 outputs and 96 allowed preview/final build
intermediates. The separate two-file visual-evidence inventory contained 28,306,281 bytes with root
SHA-256 `9fe85110308a5ba682f2e586fbb02e504d01e32233836e929ad601f536d98363`.

After the successful live build, the task-scoped Nemo container was stopped and auto-removed and
the endpoint was confirmed unavailable. Repeating the identical v8 command succeeded by verified
reuse without an engine and returned the same manifest, final, preview, thumbnail, and subtitle
hashes. All 301 v8 files, both visual-evidence files, and all protected inventories remained
byte-identical. No task-scoped container remained after verification.

## Publication decision

Automated and original-resolution visual QA passed. This is not professional Japanese-language review. Owner review and YouTube publication remain pending.

The catalog may record `final_qc_passed` as a technical media acceptance. No YouTube mutation was
performed. Before publication, the owner must review the final video and upload package. The
description must disclose that this is a Japanese self-study project, errors may exist, and viewers
are invited to report specific issues for verification and correction.

Books `0004`–`0010` remain schema 3 source-only books with no generated media.
