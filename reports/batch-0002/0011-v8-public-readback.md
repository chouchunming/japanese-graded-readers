# Book 0011 v8 public read-back

- Checked: 2026-12-06 (Asia/Taipei)
- Video ID: `ck31PNcM7bM`
- Public URL: `https://www.youtube.com/watch?v=ck31PNcM7bM`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Authenticated YouTube API read-back

The canonical complete receipt was loaded and cryptographically matched to the exact eight-file
bundle. A fresh authenticated read-back then returned:

| Field | Verified value |
| --- | --- |
| Channel | `UCXFj9stQjZbQk-qlcUQBvUw` |
| Title | exact match to bundled `title.txt` |
| Description | exact match to bundled `description.txt` |
| Category | `27` (Education) |
| Privacy | `public` |
| Made for kids | `false` |
| Upload status | `processed` |
| Custom thumbnail | present |
| Japanese caption | receipt-bound ID; language `ja`; deterministic bundle name; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; deterministic bundle name; not draft; `serving` |

The authenticated account independently resolved to the expected channel. The title SHA-256 is
`fd797107dfe532534c5112849ad4a80cfd3147fb0e77abe6423234a73b25188c`; the complete description
SHA-256 is `136480e38647cb94e84d79ec673cbf295a9837c28ca311694de1a3025f7e3cd9`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK` and exposed both caption languages:

- `ja` — `Japanese - JGR ja cd480e997e5b`
- `zh-TW` — `Chinese (Taiwan) - JGR zh-TW cd480e997e5b`

These checks independently establish public playability metadata and both public caption tracks.
The work environment reported no available interactive browser binding (`browsers.list() = []`),
so the visible caption-selector UI was not directly clicked and is not claimed as separately
verified. This limitation does not replace or weaken the authenticated serving-state and anonymous
watch-page caption evidence above.
