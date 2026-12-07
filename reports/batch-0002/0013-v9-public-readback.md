# Book 0013 v9 public read-back

- Checked: `2026-12-07T23:12:13+08:00` (Asia/Taipei)
- Video ID: `m_lhVQ5OiPw`
- Public URL: `https://www.youtube.com/watch?v=m_lhVQ5OiPw`
- Result: authenticated remote state passed; anonymous public endpoints passed

## Immutable upload identity

The canonical complete receipt was loaded from the ignored owner-only path
`output/youtube/receipts/batch-0002/0013-v9.json`. It retained mode `0600`, matched the exact
eight-file bundle fingerprint
`b9df72ab2f4896bfd7a57268babd8dab7394193dc0461cf2ffecae41a7c578a4`, and bound the upload to
channel `UCXFj9stQjZbQk-qlcUQBvUw`, public privacy, video `m_lhVQ5OiPw`, the custom-thumbnail marker,
and both caption IDs. The bundle remained checksum-valid and the catalog now records the exact
v9 manifest SHA-256
`afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5`.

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
| Japanese caption | receipt-bound ID; language `ja`; name `JGR ja b9df72ab2f48`; not draft; `serving` |
| Traditional Chinese caption | receipt-bound ID; language `zh-TW`; name `JGR zh-TW b9df72ab2f48`; not draft; `serving` |

The normalized title SHA-256 is
`1c9d5d883b47c78d565a2af4481b841245f06353e54fd25e28e57a8e4e0eb282`; the complete normalized
description SHA-256 is
`d78d55832b37a85209e21b0ed9cf67b39ac42019f26cd842e4f67d4379cb8663`.

## Anonymous public endpoints

YouTube's anonymous oEmbed endpoint returned video type, the exact title, channel author
`目標日文橋樑書的初學分級讀本`, and public embed/thumbnail data. The unsigned watch page returned
`playabilityStatus: OK`, the exact video ID, and exposed both uploaded caption languages, `ja` and
`zh-TW`. These checks independently establish public playability metadata and both public caption
tracks. Authenticated serving state remains the authoritative caption-state evidence.

## Preserved predecessor

The existing public video `9TgzemxEJQY` was read before and after the corrected upload. Its video
ID, channel, exact title and description hashes, category `27`, public privacy, not-made-for-kids
flag, processed status, custom-thumbnail marker, and complete caption-language multiset (two `ja`
tracks and one `zh-TW` track) were unchanged. It was neither edited, hidden, nor deleted.

## Language-review limitation

This reader is produced by a Japanese self-learner rather than a professional Japanese-language
reviewer. The public description invites viewers to report possible language errors so they can be
checked and corrected; this publication read-back verifies media and remote delivery state, not
professional linguistic correctness.
