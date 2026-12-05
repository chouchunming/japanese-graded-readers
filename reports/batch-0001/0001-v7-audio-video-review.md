# Book 0001 v7 audio and video review

- Book: `0001` — `あさです`
- Checked: 2026-12-05 (Asia/Taipei)
- Status: automated and original-resolution visual QA passed; no professional language review is claimed
- Publication: owner authorized an unlisted pilot with the required self-study/error-correction disclosure; upload has not yet occurred

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Current artifact revision | `v7` |
| Manifest state | `final_qc_passed` |
| Manifest SHA-256 | `674a10c2745a73e86f4b8f0e819c124503c0ae86e931bd6d150ba12a22a49f99` |
| Immutable v6 predecessor | `42db4dd48c39bfe82bd821e20c566e7769b5d3d6a1a1daea88c2c803bbaac2bf` |
| Alignment input | `src/jgr/alignment.py` — `06956cef296a833d73e17b69282e4475931d7cb71ab743ea7554dc9067ff4679` |
| Alignment renderer input | `src/jgr/alignment_render.py` — `1094007a1042878ebe5a54d3953157e7f5e445c074c03687f67294ca1a905be8` |
| Manifest inventory | 204 outputs; unique logical names and URIs; no mixed-version namespace |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image digest | `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Narrator | 女声4, speaker UUID `3f98f123-fa9a-4ad0-96ba-2a1bae922433`, style `10003` |
| Mina | 女声1, speaker UUID `abccafa5-174f-44d8-b70c-c41eebb3061c`, style `10005` |

The v6 candidate remains immutable but is superseded because its source snapshot did not include
the alignment implementation modules. The v7 manifest records the exact v6 predecessor and both
alignment-module hashes, making v7 the current reproducible per-unit alignment pilot.

The pre-build and final legacy/v4/v5/v6 inventories each contained 1,200 records, including the
exact v6 manifest hash above. Their sorted path, type, size, and SHA-256 records were identical.
The separate books `0002`–`0010` scope contained 257 records before and after the build and was also
identical. The v7 work therefore changed neither historical revisions nor the other nine books.

## v7 retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Preview | `video/0001/0001-preview-v7.mp4` | `a26dbe6b9ae29ceb9cd82ef4332a6f2f9cf5638cc6356febc064bb98349769cf` |
| Final | `video/0001/0001-final-v7.mp4` | `8cdcaf5ca53837b98b79385ac5200c21bb3feab1c62098b1068ab981c59661c6` |
| Thumbnail | `thumbnails/0001-v7.jpg` | `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face` |
| Japanese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/ja.srt` | `e24cdfe2aa097d268b02a9ac8d0e70e06bb06f2a828341679acb49111102379e` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/zh-TW.srt` | `675f26f6aa20da2ea0d8f9fa35e50467a099638e4c62fa14858bfd1a6e2a5c54` |
| Machine QA report | `reports/batch-0001/0001-v7-media-qa.json` | `eaa551a812cde76c6348e39543cbe0b797da73fd0d9223e566c09e66ac44c7bc` |

No generated binary media is stored in Git.

## Automated media and inventory QA

| Check | Result |
| --- | --- |
| Focused media/manifest suite | 118 cases passed |
| Manifest rehash | 204/204 paths existed and matched exact size and SHA-256 |
| QA output inventory | 203 entries matched the manifest; the 204th manifest output is the QA report itself |
| Container streams | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present (`moov` before `mdat`) |
| Audio | 48 kHz stereo; `-16.07` LUFS; `-4.48` dBTP; LRA `6.5` LU |
| Duration | exact `193.000` seconds; canonical source timeline `193004` ms |
| Full decode and black-frame scan | passed; no errors and no forbidden black intervals |
| Canonical frames | exact 46/46 semantic frame inventory |
| Subtitles | 43 Japanese cues and 37 Traditional Chinese cues in exact semantic order |
| Overall machine QA | `passed: true`; `errors: []` |

## Original-resolution visual review

The retained contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v7-task-3-evidence/0001-v7-alignment-contact-sheet-full-resolution.png`.
It is 3920×15808, has SHA-256
`c8d33da735ff25c337ddd45ae28b7a6f8e5693f68caa0259da43f2aa7a5dd4ab`, and contains all 16
guided-story frames plus all ten vocabulary prompt/reveal frames without downscaling the original
evidence inputs. The machine-readable measurements are retained beside it as
`0001-v7-visual-qa.json` with SHA-256
`525de5c164c942972f36d230d678ef5cf8f2a5e27788f10895ad2013fad459c1`.

| Case | Evidence | Result |
| --- | --- | --- |
| Shortest line | `s05-l02`, rendered text width 310 px | pass |
| Longest line | `s01-l01`, rendered text width 1346 px | pass |
| Wrapped production lines | none of the 16 production story lines wrapped; word-only wrapping remains covered by focused tests | not applicable; tests pass |
| Kana-only, particles, punctuation | representative story frames and exact unit centres | pass |
| Kanji and ruby | representative story frames, including multi-unit words | pass |
| Long vowel and sokuon | `おはよう`/`yō` and `ベッド`/`ddo` cases | pass |
| Name | `ミナ`/`Mina` units | pass |
| Inseparable `今日/きょう/kyō` | retained as one unit for layout and wrapping | pass |
| `大丈夫/だいじょうぶ/daijōbu` grouping | approved per-unit `大`/`丈`/`夫`; the word remains inseparable for wrapping | pass |
| Row alignment | Japanese, furigana, and romaji centres; maximum measured centre error 0.0 px | pass |
| Bounds and safe area | no overlap or clipping; measured story-text extent was x 120–1466 px and y 668–872 px, within the production safe area | pass |
| Active/inactive colours | both exact palette colours present in every guided frame with sufficient exact pixels | pass |
| Five vocabulary prompt/reveal pairs | shared upper blocks pixel-identical; prompt answer regions exactly background; reveal regions changed to show Chinese | pass |
| Hidden Chinese | absent from every prompt and present only in the corresponding reveal | pass |

Human inspection of the full contact sheet and representative original-resolution story and
vocabulary frames found no clipping, overlap, missing annotation, early Chinese answer, or visual
regression.

## Offline immutable reuse

After the successful live build, the task-scoped Nemo container was stopped and removed and the
engine endpoint was confirmed unavailable. Repeating the identical v7 command succeeded by verified
reuse without an engine and returned the same manifest and deliverable hashes. The complete sorted
205-record v7 inventory was identical before and after the retry, with records SHA-256
`4401b4126640c5dafb6669878a26324e20a2450d6653feb342362c6c563715cf`.

## Publication decision

Automated and original-resolution visual QA passed. The owner cannot independently audit Japanese
correctness and does not claim that the material was reviewed by a Japanese teacher or native
speaker. The owner explicitly authorized an unlisted pilot upload only with a prominent disclosure
that this is a Japanese self-study project, errors may exist, and viewers are invited to identify
specific issues for verification and correction. The exact approved upload copy is recorded in
`0001-v7-youtube-metadata.md`.

Books `0002`–`0010` remain schema 2 and were not rendered. At the time of this review update, no
YouTube upload had occurred.
