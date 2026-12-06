# Book 0012 v8 public read-back

- Checked: 2026-12-06 (Asia/Taipei)
- Video ID: `XjwfzAMPSaQ`
- Public URL: `https://www.youtube.com/watch?v=XjwfzAMPSaQ`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Authenticated YouTube API read-back

The canonical complete receipt was loaded and cryptographically matched to the exact eight-file
bundle. A fresh authenticated read-back then returned:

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
| Japanese caption | receipt-bound ID; language `ja`; deterministic bundle name; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; deterministic bundle name; not draft; `serving` |

The authenticated account independently resolved to the expected channel. The normalized title
SHA-256 is `b74abb5292585cc7cf6d9e4368d7a5a6fd2ed43cc91d4a1b92c39bbe37d45951`; the complete normalized
description SHA-256 is `427c2ef1ebb0f99a2409350b89b3da8b67b83686db3f1ae24efb4c7900f4bb2d`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK`, the exact video ID and title, and both uploaded caption languages:

- `ja` — `日文 - JGR ja 8b2d6b39fc79`
- `zh-TW` — `中文（台灣） - JGR zh-TW 8b2d6b39fc79`

The watch response also exposed a separate YouTube-generated Japanese automatic-caption track;
that track is distinct from the receipt-bound uploaded `ja` track above. These checks independently
establish public playability metadata and both public uploaded caption tracks. The visible YouTube
caption-selector UI was not clicked and is not claimed as separately verified; authenticated
serving-state and anonymous watch-page caption evidence are the acceptance evidence.
