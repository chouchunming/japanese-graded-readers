# Book 0002 v8 audio and video review

- Book: `0002` — `あおい かさ`
- Checked: 2026-12-05 (Asia/Taipei)
- Status: automated and original-resolution visual QA passed; no professional language review is claimed
- Publication: owner review and YouTube publication remain pending

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Current artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| Manifest SHA-256 | `5bde97ebdc319da80f226759d65971e564388ceaaf1ca4f0fb70c2f5cae99736` |
| Immutable predecessor | `manifest.json` — `a51d79ba6226ad9ea258cdec7db2b8a2d28ad1d7f9d85bcc475f4a04fa9601a8` |
| Input inventory | 35 source and artifact hashes, all independently rehashed |
| Manifest inventory | 214 outputs; unique logical names and URIs; no mixed-version namespace |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image | `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-nemo-0002-v8`; ID `016305aab26e0c147cb13b9afcb357f237992a231a8c594bcbce2bcbc762056c` (removed after build) |
| Narrator | 女声4, speaker UUID `3f98f123-fa9a-4ad0-96ba-2a1bae922433`, style `10003` |
| Mina | 女声1, speaker UUID `abccafa5-174f-44d8-b70c-c41eebb3061c`, style `10005` |
| Ken | 男声2, speaker UUID `7ecc7a17-1465-4b22-a3b5-842a110ff55e`, style `10000` |

The container's image ID, repository digest, and configured image were checked against the pinned
digest before synthesis. The live engine reported version `0.26.0` and exposed all three required
style IDs. The v8 manifest records the exact immutable source predecessor and the complete input
snapshot, including both alignment implementation modules.

Pre-build and post-reuse protected inventories were byte-identical:

| Protected scope | Files | Bytes | Root SHA-256 |
| --- | ---: | ---: | --- |
| Book `0001` external artifacts | 1,488 | 1,356,998,913 | `2bada7768090be62836fe81af732f2f16eb034716d9f9dc467b236dc4a535626` |
| Book `0002` tracked predecessor/source set | 9 | 43,089 | `44f6aed3828323c8af49ba4f7d0caaa2dfde15cf285cf12a8f913c7fa72fe5db` |
| Book `0002` source illustrations (8 WebP + 8 PNG) | 16 | 24,992,355 | `a919c40f06e2c86bc880185648f5781097f8081acc41ebfd860d4cf5f0121f48` |

The build therefore changed neither book `0001`, the immutable book `0002` predecessor, nor any
source illustration. Books `0003`–`0010` were not rendered.

## v8 retained artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Preview | `video/0002/0002-preview-v8.mp4` | `e57c90e118dd4896ff6bb6892f02df7d2db1b2e86dd135641e826d5aee057403` |
| Final | `video/0002/0002-final-v8.mp4` | `098cf76806ddef5117f39ad2c404f514c5603f28d07095a881e3de4d0c884af3` |
| Thumbnail | `thumbnails/0002-v8.jpg` | `9eadf97186e86ca238a9fa50ec809cbcc49c9ba45a1f95f35639587a82379b0e` |
| Japanese subtitles | `books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8/ja.srt` | `205c49c560f172d659e3dcf29a12cf608ef40b5af5f1928806f4465e9d5ee3b9` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0002-aoi-kasa/subtitles/v8/zh-TW.srt` | `c881d7dcbb2ef688221ee4e059171d70c85c6f30dc724454670ecc6a95a13726` |
| Machine QA report | `reports/batch-0001/0002-v8-media-qa.json` | `705a3234580168f1716b871aaab85acf04b4b64ce11808b6751945b79e30abb2` |

No generated binary media is stored in Git.

## Automated media and inventory QA

| Check | Result |
| --- | --- |
| Manifest input rehash | 35/35 paths existed and matched exact SHA-256 |
| Manifest output rehash | 214/214 paths existed and matched exact size and SHA-256 |
| QA output inventory | 213 entries matched the manifest; the 214th manifest output is the QA report itself |
| Audio inventory | 40 processed WAV, 40 processed query JSON, 40 source WAV, 40 source query JSON |
| Frame inventory | exact 48/48 canonical semantic frames |
| Container streams | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present (`moov` before `mdat`) |
| Audio | 48 kHz stereo; `-16.17` LUFS; `-4.45` dBTP; LRA `6.5` LU |
| Duration | final `215.600` seconds; canonical source timeline `215613` ms |
| Full decode and black-frame scan | passed; no errors and no forbidden black intervals |
| Subtitles | 45 Japanese cues and 39 Traditional Chinese cues in exact semantic order |
| Thumbnail | JPEG, 1280×720, 240,259 bytes (under 2 MB) |
| Overall machine QA | `passed: true`; `errors: []` |

## Original-resolution visual review

The retained contact sheet is
`/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v8-task-5-evidence/0002-v8-alignment-contact-sheet-full-resolution.png`.
It is 3920×17024, has SHA-256
`a8a43fadaff7c2cc62229b63ce940b106975f393824722d253cfd04ed17a0024`, and contains all 17
guided-story frames plus all ten vocabulary prompt/reveal frames without downscaling the original
1920×1080 evidence inputs. The machine-readable measurements are retained beside it as
`0002-v8-visual-qa.json` with SHA-256
`0aa602def6713b412ff9b1ebf94959751d87a35d34c678568494fdea5877e456`.

| Case | Evidence | Result |
| --- | --- | --- |
| Shortest line | `s08-l02`, rendered text width 467 px | pass |
| Longest line | `s07-l01`, rendered text width 1612 px | pass |
| Wrapped production lines | none of the 17 guided-story frames wrapped | pass |
| Row alignment | Japanese, furigana, and romaji centres; maximum measured centre error 0.0 px | pass |
| Bounds and safe area | no overlap or clipping; measured text extent x 120–1732 px and y 668–946 px | pass |
| Active/inactive colours | both exact palette colours present in every guided frame | pass |
| Five vocabulary prompt/reveal pairs | shared upper blocks pixel-identical; prompt answer regions exactly background; reveal changed only the Chinese answer region | pass |
| Hidden Chinese | absent from every prompt and present only in the corresponding reveal | pass |

Manual inspection at original resolution found the required office entrance, awning, umbrella and
name-tag story clues; consistent Mina and Ken clothing; plausible hands and umbrella handoff; and
the specified white/green umbrella marks. Scene `s02` contains exactly one blue umbrella, `s07`
contains exactly two umbrellas (black and blue), and `s08` contains exactly two blue umbrellas in
use. Faces, clothing, rain, entrance, awning, key objects, and marks remain continuous and clear of
the lower story-text/subtitle panel. All vocabulary prompt/reveal pairs are readable and
unambiguous.

## Offline immutable reuse

Before reuse, the complete authorized v8 inventory contained 315 files and 296,497,746 bytes with
root SHA-256 `9f2201851b954a40dfa7b337dabb9d1fff2953d1e38a44fcaf03578acb34d159`.
This consists of the manifest plus its 214 outputs and 100 allowed preview/final build
intermediates. The separate two-file visual-evidence inventory contained 32,993,816 bytes with root
SHA-256 `3edf31791b96f4a4af7767e6dfba5f1fbf20fd5f062d7ca1637fc262e3a39a3a`.

After the successful live build, the task-scoped Nemo container was stopped and auto-removed and
the endpoint was confirmed unavailable. Repeating the identical v8 command succeeded by verified
reuse without an engine and returned the same manifest, final, preview, thumbnail, and subtitle
hashes. All 315 v8 files, both visual-evidence files, and all protected inventories remained
byte-identical. No task-scoped container remained after verification.

## Publication decision

Automated and original-resolution visual QA passed, so the catalog may record
`final_qc_passed`. This is a technical media acceptance only. The owner has not yet reviewed the
final video or upload bundle, no YouTube mutation was performed, and no professional Japanese
language review is claimed. Before publication, the owner must review the final video and upload
package. The description must disclose that this is a Japanese self-study project, errors may
exist, and viewers are invited to report specific issues for verification and correction.

Books `0003`–`0010` remain schema 3 source-only books with no generated media.
