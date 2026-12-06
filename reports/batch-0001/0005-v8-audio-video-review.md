# Book 0005 v8 audio and video review

- Book: `0005` — `ねこは どこ？`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated and original-resolution visual QA passed; no professional language review is claimed
- Publication: owner review and YouTube publication remain pending

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Artifact revision | `v8`; schema-3 aligned canonical source |
| Manifest SHA-256 | `9c4c15dee6cddab5fafd612e026310cd2de0e926ac6258880caf2c515b5151f2` |
| Immutable predecessor | `0713cac30d1f5ae3f2becf7d568e4330462d50fcb770d381047bfc6c5c832a58` |
| Manifest inventory | 35 inputs and 214 outputs, independently rehashed |
| Engine | VOICEVOX Nemo `0.26.0`, pinned digest `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Voices | narrator `10003`, Mina `10005`, Mugi/card 13 `10008`; guided/vocabulary `0.88`, listening `0.96` |

Protected inventories were identical before and after the build: 830 accepted earlier-book
manifest/output files, 7 tracked predecessor/source files, and all 16 source illustrations. The
independent query audit found exactly two style-`10008` source queries, corresponding to Mugi's one
utterance in the guided and listening passes; narrator and Mina retained their locked styles.

## Retained artifacts

| Artifact | SHA-256 |
| --- | --- |
| Preview | `a54289c9c3121665c7374913c33cb59f3043ba3ff7e7356479eb3da46045c9fa` |
| Final | `f7f744beb50817bef38b4e4e61e260123571aa3f38e05e0ae99b45a031727f2a` |
| Thumbnail | `d6c1b2557becf36dce4e24ff9533349bce94063e710e1f7b8d4c202b6c6100c9` |
| Japanese subtitles | `2e484a8328df9f9703ac8d04e295809ff7751938a07b4db5bbc9f7e4df9dedd8` |
| Traditional Chinese subtitles | `8212c6cfdb0f43308ca65643c4609e5d0284302eed009f5cb0b1b871b2e30c36` |
| Machine QA | `7636badea84daa1d754559c89e77925df26103e24f9595f4e895d0bce02be473` |

## Technical and visual QA

- Final duration `192.667` seconds; one H.264/yuv420p 1920×1080 30 fps stream and one AAC 48 kHz stereo stream; faststart and full decode passed.
- Loudness `-16.24` LUFS, `-4.46` dBTP, `7.0` LU range; black-frame scan passed.
- Exact inventories: 160 audio/query/source files, 48 semantic frames, 45 Japanese subtitle cues, 39 Traditional Chinese cues, and a 1280×720 thumbnail.
- Contact sheet `3920×17024`, SHA-256 `d9e3d07e0877324322e977e97c1e87f69caf57ae7bc757a364074e023cfbad70`; metrics SHA-256 `63a8a00d9eae73334ad934a5bdb5c18b210f7e1ab4678901f47789cbb1e9b05a`; centre error `0.0` px; no wrapping, clipping, or overlap.
- Original-resolution inspection confirmed stable Mina and Mugi appearance, coherent apartment geography and sunset lighting, a consistent brown bag/box/curtain search sequence, natural hands and cat anatomy, hidden listening text, and correct prompt/reveal confinement. The four-character Mugi line retained visible active highlighting under the short-line threshold.

## Publication decision

Automated and original-resolution visual QA passed. This is not professional Japanese-language review. Owner review and YouTube publication remain pending.

