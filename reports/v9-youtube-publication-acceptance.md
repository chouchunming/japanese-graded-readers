# V9 YouTube publication acceptance

- Checked: `2026-12-07T23:28:37+08:00` (Asia/Taipei)
- Channel: `UCXFj9stQjZbQk-qlcUQBvUw`
- Result: all three corrected v9 publications passed authenticated and anonymous public read-back

## Accepted publications

| Book | Corrected public URL | Bundle fingerprint | Accepted manifest SHA-256 | Remote state |
| --- | --- | --- | --- | --- |
| `0001` | `https://www.youtube.com/watch?v=h9VZIt6MG64` | `c18a09f30684eeb6a5866f6b55b3df814f663f14719f222c19ac24b8af3a3426` | `7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9` | Public, processed, category `27`, not made for kids, custom thumbnail, receipt-bound `ja`/`zh-TW` captions serving. |
| `0011` | `https://www.youtube.com/watch?v=JYVXVQRzEbk` | `2888de5ced5bdf9f69fdacf66016ae5ee2f9695d0665aa7706d19902a5271958` | `77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b` | Public, processed, category `27`, not made for kids, custom thumbnail, receipt-bound `ja`/`zh-TW` captions serving. |
| `0013` | `https://www.youtube.com/watch?v=m_lhVQ5OiPw` | `b9df72ab2f4896bfd7a57268babd8dab7394193dc0461cf2ffecae41a7c578a4` | `afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5` | Public, processed, category `27`, not made for kids, custom thumbnail, receipt-bound `ja`/`zh-TW` captions serving. |

The three video IDs, bundle fingerprints, and complete upload receipts are distinct. Each receipt
remains ignored and owner-only mode `0600`; no credential, token, caption ID, or receipt content is
tracked in Git. Anonymous oEmbed and watch-page checks returned each exact public identity,
`playabilityStatus: OK`, and both public caption languages.

## Preserved predecessor videos

The existing public videos remained present and unmodified after all corrected publications:

| Book | Preserved public URL | Verified unchanged identity |
| --- | --- | --- |
| `0001` | `https://www.youtube.com/watch?v=aCEqpUclQ5k` | Channel, title, description hash, category `22`, public privacy, audience setting, processed state, custom thumbnail, and `ja`/`zh-TW` caption set. |
| `0011` | `https://www.youtube.com/watch?v=ck31PNcM7bM` | Channel, title and description hashes, category `27`, public privacy, audience setting, processed state, custom thumbnail, and complete caption-language multiset. |
| `0013` | `https://www.youtube.com/watch?v=9TgzemxEJQY` | Channel, title and description hashes, category `27`, public privacy, audience setting, processed state, custom thumbnail, and complete caption-language multiset. |

No predecessor was deleted, hidden, renamed, or otherwise edited. The corrected uploads are new
video identities because YouTube does not support replacing an existing video's media bytes.

## Catalog and immutable media evidence

`catalog/books.yaml` records all three books as `youtube_public` on the exact accepted v9 manifest
hashes above. Rehashing passed for all protected v4-v8 history, all three v9 manifest inputs and
outputs, all machine-QA outputs, the complete v9 media/evidence namespaces, and all three exact
eight-file bundles. All six final/preview MP4s decoded completely; ffprobe confirmed H.264
1920×1080 `yuv420p` at 30 fps with AAC stereo at 48 kHz and paired durations of 193.000, 176.467,
and 168.400 seconds.

The final frozen gate also passed locked dependency sync, 549 tests with 87% coverage, Ruff,
strict mypy, generated-schema drift, both ten-book batch validations and export checks, credential
and large-file scans, whitespace checks, fresh complete-range review, clean tracked status, and
private-remote equality.

## Learner-authored language disclaimer

These graded readers are produced by a Japanese self-learner, not by a professional Japanese
language reviewer. The automated and visual checks establish structural, media, subtitle, and
publication consistency; they do not guarantee native-level linguistic or pedagogical
correctness. The public descriptions invite viewers to leave a comment if they find a possible
error so it can be checked and corrected.

Detailed per-book evidence is in:

- `reports/batch-0001/0001-v9-public-readback.md`
- `reports/batch-0002/0011-v9-public-readback.md`
- `reports/batch-0002/0013-v9-public-readback.md`
