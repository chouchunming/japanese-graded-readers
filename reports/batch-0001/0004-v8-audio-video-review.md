# Book 0004 v8 audio and video review

- Book: `0004` — `コーヒーを ください`
- Checked: 2026-12-06 (Asia/Taipei)
- Status: automated and original-resolution visual QA passed; no professional language review is claimed
- Publication: owner review and YouTube publication remain pending

## Build identity and immutable lineage

| Item | Result |
| --- | --- |
| Canonical content | schema 3, per-unit Japanese/furigana/romaji alignment |
| Artifact revision | `v8` |
| Manifest state | `final_qc_passed` |
| Manifest SHA-256 | `61464224aa50eb3f519b91e2351070708ee234106dd3e45a08461b9d72d55fd0` |
| Immutable predecessor | `manifest.json` — `48a6441e5a4e032ff507fc53ff5d2282591f1babef102ba01722468913bac892` |
| Manifest inventory | 35 inputs and 204 outputs, all independently rehashed |
| Engine | VOICEVOX Nemo `0.26.0` |
| Pinned image digest | `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262` |
| Build container | `jgr-nemo-batch-0004-0010-v8`; ID `fbeec9bd3bf057119fa749ab825466162ea4986f6c14f40e1cc1ccb697f5002a` |
| Voices | narrator `10003`, Mina `10005`, Ken `10000`; guided/vocabulary `0.88`, listening `0.96` |

Pre-build and post-build protected inventories were byte-identical: 625 accepted book `0001`–`0003`
manifest/output files, 7 tracked book-`0004` predecessor/source files, and all 16 source illustration
files. The build changed no accepted earlier-book media, canonical source, predecessor manifest, or
illustration.

## Retained artifacts

| Artifact | SHA-256 |
| --- | --- |
| Preview `video/0004/0004-preview-v8.mp4` | `ced042fec8a44188fa8e1116c9e093633737a78480787458b2fcc0ff698f16ea` |
| Final `video/0004/0004-final-v8.mp4` | `2937876a1cdabe7436d88324e9de11378cb7cd49496dcd93fe718ca913a21fe0` |
| Thumbnail `thumbnails/0004-v8.jpg` | `3a1331863ea18b75d650a1e1fc21a26b25fbfeddf0a92c0e7792e5336272a235` |
| Japanese subtitles | `dbbe32d48292736c15e5962cfbda68fb3c99c26c787df88b5fb1fe538641b87f` |
| Traditional Chinese subtitles | `602cddc6b6463b4412c8283a8ec9373f64cfe671a4fe24b618607d26d3e9750a` |
| Machine QA report | `1092764efaa030985d5f53312c04a3fb4781c53fda577e752d82b2ad838a848a` |

## Technical and visual QA

- Final duration: `181.333333` seconds; 1920×1080, 30 fps, H.264/yuv420p; one AAC 48 kHz stereo stream; faststart present.
- Loudness: `-16.26` LUFS integrated, `-4.33` dBTP true peak, `7.1` LU range.
- Full decode, black-frame scan, exact 152-file audio inventory, 46-frame semantic inventory, Japanese/Traditional Chinese subtitle reconstruction, and 1280×720 thumbnail checks passed.
- Full-resolution contact sheet: `3920×15808`, SHA-256 `2e1001ac4fe1e9b2719f81b818ec62cfeed72b0da1e9ade42677e7680f60a580`.
- Visual metrics: SHA-256 `51f476dc1106cbdb64b8f9494611604abaa38b4bcbcddf1bf37e442ac9c94eee`; maximum alignment centre error `0.0` px; one approved wrapped line (`s02-l01`); no clipping or overlap.
- Original-resolution inspection confirmed stable Mina/Ken appearance, natural hands, one picture menu with the intended coffee and two cake choices, consistent warm cafe geography and afternoon light, coherent counter-to-window seating continuity, and no unintended readable branding. Vocabulary prompts hide Chinese and reveals confine it to the answer region.

## Publication decision

Automated and original-resolution visual QA passed. This is not professional Japanese-language review. Owner review and YouTube publication remain pending.

