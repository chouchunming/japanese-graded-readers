# Book 0001 v9 public read-back

- Checked: `2026-12-07T22:39:44+08:00` (Asia/Taipei)
- Video ID: `h9VZIt6MG64`
- Public URL: `https://www.youtube.com/watch?v=h9VZIt6MG64`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Immutable upload identity

The canonical complete receipt was loaded from the ignored owner-only path
`output/youtube/receipts/batch-0001/0001-v9.json`. It retained mode `0600`, matched the exact
eight-file bundle fingerprint
`c18a09f30684eeb6a5866f6b55b3df814f663f14719f222c19ac24b8af3a3426`, and bound the upload to
channel `UCXFj9stQjZbQk-qlcUQBvUw`, public privacy, video `h9VZIt6MG64`, the custom-thumbnail marker,
and both caption IDs. The bundle remained checksum-valid and the catalog now records the exact
v9 manifest SHA-256
`7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9`.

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
| Japanese caption | receipt-bound ID; language `ja`; name `JGR ja c18a09f30684`; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; name `JGR zh-TW c18a09f30684`; not draft; `serving` |

The normalized title SHA-256 is
`6524b85d6e5fe0c8408e9561aa2d07df573a250f3bcc60b017d149ddecca1019`; the complete normalized
description SHA-256 is
`6fb785912ced5075906ca5f7c40551a4f3d15468ea3efe543a922191288e6371`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK`, the exact video ID, and exposed both uploaded caption languages, `ja` and
`zh-TW`. These checks independently establish public playability metadata and both public caption
tracks. Authenticated serving state remains the authoritative caption-state evidence.

## Preserved predecessor

The existing public video `aCEqpUclQ5k` was read before and after the corrected upload. Its video
ID, channel, exact title, description SHA-256, category `22`, public privacy, not-made-for-kids
flag, processed status, custom-thumbnail marker, and `ja`/`zh-TW` caption-language set were
unchanged. It was neither edited, hidden, nor deleted.

## Language-review limitation

This reader is produced by a Japanese self-learner rather than a professional Japanese-language
reviewer. The public description invites viewers to report possible language errors so they can be
checked and corrected; this publication read-back verifies media and remote delivery state, not
professional linguistic correctness.
