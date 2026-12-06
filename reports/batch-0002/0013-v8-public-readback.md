# Book 0013 v8 public read-back

- Checked: 2026-12-06 (Asia/Taipei)
- Video ID: `9TgzemxEJQY`
- Public URL: `https://www.youtube.com/watch?v=9TgzemxEJQY`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Authenticated YouTube API read-back

The canonical complete receipt was loaded and cryptographically matched to the exact eight-file
bundle. A fresh authenticated read-back returned:

| Field | Verified value |
| --- | --- |
| Channel | `UCXFj9stQjZbQk-qlcUQBvUw` |
| Title | exact match to bundled `title.txt` |
| Description | exact match to bundled `description.txt` after bundle normalization |
| Category | `27` (Education) |
| Privacy | `public` |
| Made for kids | `false` |
| Upload status | `processed` |
| Custom thumbnail | present |
| Japanese caption | receipt-bound ID; language `ja`; name `JGR ja 623218c5888a`; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; name `JGR zh-TW 623218c5888a`; not draft; `serving` |

The authenticated account independently resolved to the expected channel. The normalized title
SHA-256 is `1c9d5d883b47c78d565a2af4481b841245f06353e54fd25e28e57a8e4e0eb282`; the complete normalized
description SHA-256 is `d78d55832b37a85209e21b0ed9cf67b39ac42019f26cd842e4f67d4379cb8663`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK`, the exact video ID, and both uploaded caption languages:

- `ja` — `日文 - JGR ja 623218c5888a`
- `zh-TW` — `中文（台灣） - JGR zh-TW 623218c5888a`

These checks independently establish public playability metadata and both public uploaded caption
tracks. No interactive browser backend was available, so the visible YouTube caption-selector UI
was not clicked and is not claimed as separately verified; authenticated serving-state and
anonymous watch-page caption evidence are the acceptance evidence.
