# Book 0001 v6 audio and video review

- Book: `0001` — `あさです`
- Checked: 2026-12-05 (Asia/Taipei)
- Status: automated and visual QA passed; owner hearing approval pending
- Publication: no YouTube upload occurred

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Artifact revision | `v6` |
| Manifest state | `final_qc_passed` |
| Manifest SHA-256 | `42db4dd48c39bfe82bd821e20c566e7769b5d3d6a1a1daea88c2c803bbaac2bf` |
| Superseded v5 manifest | `c44a05c197853a54eae80f953b03698229139c842cfc8d607e2ad6377b7cba1f` |
| Manifest inventory | 204 outputs; unique logical names and URIs; no mixed version namespace |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image digest | `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Narrator | 女声4, speaker UUID `3f98f123-fa9a-4ad0-96ba-2a1bae922433`, style `10003` |
| Mina | 女声1, speaker UUID `abccafa5-174f-44d8-b70c-c41eebb3061c`, style `10005` |

The pre-build and post-build v4/v5 baselines each contained 618 files. Their sorted SHA-256
inventories were identical, including the exact v5 manifest hash above. The v6 build therefore did
not mutate the legacy, v4, or v5 pilots.

## v6 retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Preview | `video/0001/0001-preview-v6.mp4` | `a26dbe6b9ae29ceb9cd82ef4332a6f2f9cf5638cc6356febc064bb98349769cf` |
| Final | `video/0001/0001-final-v6.mp4` | `8cdcaf5ca53837b98b79385ac5200c21bb3feab1c62098b1068ab981c59661c6` |
| Thumbnail | `thumbnails/0001-v6.jpg` | `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face` |
| Japanese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v6/ja.srt` | `e24cdfe2aa097d268b02a9ac8d0e70e06bb06f2a828341679acb49111102379e` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v6/zh-TW.srt` | `675f26f6aa20da2ea0d8f9fa35e50467a099638e4c62fa14858bfd1a6e2a5c54` |
| Machine QA report | `reports/batch-0001/0001-v6-media-qa.json` | `8cee371df8aca16993241ca027ae351b6e8c230beaea957e8ea88b9a629bb6e8` |

The task file list omitted the two generated SRT files and machine QA JSON from its commit command.
They are retained as reproducible text outputs because the v6 manifest inventories them and this
matches the committed v5 convention. No generated binary media is stored in Git.

## Automated media and inventory QA

| Check | Result |
| --- | --- |
| Focused media/manifest suite | 75 cases passed |
| Manifest rehash | 204/204 paths existed and matched exact size and SHA-256 |
| QA output inventory | 203 entries matched the manifest; the 204th manifest output is the QA report itself |
| Container streams | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present |
| Audio | 48 kHz stereo; `-16.07` LUFS; `-4.48` dBTP; LRA `6.5` LU |
| Duration | exact `193.000` seconds |
| Full decode and black-frame scan | passed; no errors and no forbidden black intervals |
| Canonical frames | exact 46/46 semantic frame inventory |
| Subtitles | 43 Japanese cues and 37 Traditional Chinese cues in exact semantic order |
| Overall machine QA | `passed: true`; `errors: []` |

## Original-resolution visual review

The retained contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v6-contact-sheet/0001-v6-alignment-contact-sheet-full-resolution.png`.
It is 3920×15808 and contains all 16 guided-story frames plus all ten vocabulary prompt/reveal
frames without shrinking the original evidence inputs.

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
| Bounds and safe area | no overlap or clipping; actual x extent stayed within 120–1800 px safe bounds (maximum x 1466 px) | pass |
| Active/inactive colours | both exact palette colours present in 16/16 guided frames; at least 55 exact pixels each | pass |
| Five vocabulary prompt/reveal pairs | shared upper blocks pixel-identical; prompt answer regions exactly background; reveal regions changed to show Chinese | pass |
| Hidden Chinese | absent from every prompt and present only in the corresponding reveal | pass |

## Offline immutable reuse

After the successful build, the task-scoped Nemo container was stopped and removed and the engine
endpoint was confirmed unavailable. Repeating the identical v6 command succeeded by verified reuse
in about 15 seconds without an engine. A sorted 301-file v6 SHA-256 inventory was identical before
and after this retry, including the manifest and all external v6 outputs.

## Hearing hand-off

Automated and original-resolution visual QA passed. Human hearing approval has not been claimed.
The owner should check voice identity, pronunciation, pacing, pauses, guided/listening contrast,
vocabulary clarity, and overall comfort. Books `0002`–`0010` were not rendered in this correction,
and no YouTube upload occurred.
