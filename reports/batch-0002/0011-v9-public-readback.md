# Book 0011 v9 public read-back

- Checked: `2026-12-07T22:56:55+08:00` (Asia/Taipei)
- Video ID: `JYVXVQRzEbk`
- Public URL: `https://www.youtube.com/watch?v=JYVXVQRzEbk`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Immutable upload identity

The canonical complete receipt was loaded from the ignored owner-only path
`output/youtube/receipts/batch-0002/0011-v9.json`. It retained mode `0600`, matched the exact
eight-file bundle fingerprint
`2888de5ced5bdf9f69fdacf66016ae5ee2f9695d0665aa7706d19902a5271958`, and bound the upload to
channel `UCXFj9stQjZbQk-qlcUQBvUw`, public privacy, video `JYVXVQRzEbk`, the custom-thumbnail marker,
and both caption IDs. The bundle remained checksum-valid and the catalog now records the exact
v9 manifest SHA-256
`77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b`.

The OAuth directory and its single Desktop client JSON were regular nonsymlink paths with modes
`0700` and `0600`; the standard token remained a regular nonsymlink mode-`0600` file. No credential,
token value, caption ID, or receipt content is tracked or reproduced in this report.

## Authenticated YouTube API read-back

A fresh read-back through the authorized owner account returned:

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
| Japanese caption | receipt-bound ID; language `ja`; name `JGR ja 2888de5ced5b`; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; name `JGR zh-TW 2888de5ced5b`; not draft; `serving` |

The normalized title SHA-256 is
`fd797107dfe532534c5112849ad4a80cfd3147fb0e77abe6423234a73b25188c`; the complete normalized
description SHA-256 is
`136480e38647cb94e84d79ec673cbf295a9837c28ca311694de1a3025f7e3cd9`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK`, the exact video ID, and exposed both uploaded caption languages, `ja` and
`zh-TW`. These checks independently establish public playability metadata and both public caption
tracks. Authenticated serving state remains the authoritative caption-state evidence.

## Preserved predecessor

The existing public video `ck31PNcM7bM` was read before and after the corrected upload. Its video
ID, channel, exact title and description hashes, category `27`, public privacy, not-made-for-kids
flag, processed status, custom-thumbnail marker, and complete caption-language multiset (two `ja`
tracks and one `zh-TW` track) were unchanged. It was neither edited, hidden, nor deleted.

## Language-review limitation

This reader is produced by a Japanese self-learner rather than a professional Japanese-language
reviewer. The public description invites viewers to report possible language errors so they can be
checked and corrected; this publication read-back verifies media and remote delivery state, not
professional linguistic correctness.
