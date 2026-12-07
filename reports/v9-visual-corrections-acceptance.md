# V9 visual corrections — publication acceptance

## Outcome

Books `0001`, `0011`, and `0013` are accepted as immutable v9 correction editions and as verified
public YouTube publications. Each corrected publication has a distinct complete owner-only
receipt, bundle fingerprint, and video ID. Authenticated remote identity and anonymous public
playability passed for all three, while each predecessor video remained present and unmodified.

Current catalog lineage points to the exact accepted v9 manifests:

- `0001`: `youtube_public` on `manifest-v9.json`
  (`7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9`)
- `0011`: `youtube_public` on `manifest-v9.json`
  (`77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b`)
- `0013`: `youtube_public` on `manifest-v9.json`
  (`afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5`)

## Exact correction scope

The current `book.yaml` and deterministic `storyboard.yaml` files reconstruct byte-for-byte to
baseline `510b061` after reversing only these URI substitutions:

- `0001:s02`: `images/0001/s02.webp` → `images/0001/v9/s02.webp`
- `0011:s05`: `images/0011/s05.webp` → `images/0011/v9/s05.webp`
- `0011:s06`: `images/0011/s06.webp` → `images/0011/v9/s06.webp`
- `0013:s08`: `images/0013/s08.webp` → `images/0013/v9/s08.webp`

For every book, all story text, spans and readings, translations, speaker assignments, voice and
speed settings, vocabulary, and unrelated image URIs remain baseline-equal. `script.ja.md`,
`narration.ja.txt`, `translation.zh-TW.md`, and `vocabulary.md` are byte-identical to baseline. The
v9 title and description byte-match the accepted predecessor metadata. The only frozen semantic
contract changes are the already reviewed 0011 and 0013 whole-book digests caused by their
authorized image-URI updates.

## Accepted corrected illustrations

| Book/scene | Generated source SHA-256 | Production WebP SHA-256 | Visual acceptance |
| --- | --- | --- | --- |
| `0001:s02` | `23d18f453f13c9b5d2af4209e9aa092d97248c7b65eb19fdf467d82c7e945218` | `241154bab7a1dcf4e3a8776ab61a0b1d0c878bc9e294fa38534d275b3941b247` | One rear-right bed, clear left walkway, stable apartment/Mina continuity, natural glass and hands, subtitle-safe composition. |
| `0011:s05` | `07ddf1a6abfcc604ef2dee4ebf9f32f6e2ff6e659b0f4b6b88f9e441ee2561d0` | `5d524db925dfdc259f55c25413521e8c2cb03c65b078165676f468429d92d882` | Complete legs and shoes with pavement below, matching Mina/postbox/street continuity, one letter. |
| `0011:s06` | `d25993b6393e5a4a4208407b2c7e5cf37301d4d268d1b724a28eb51822bd0286` | `972ebdfc978582923f11bd0217fe9fb9197728461a7282f4bc24d521dd9fd777` | Complete legs and shoes with pavement below; the same single letter enters the same slot naturally. |
| `0013:s08` | `b3c4a6bfdab8381d5d4e76c33c3b1abe683e41fb07e317ec18483ce3d4b44d85` | `94b3828049e2ca7c51a088bcb8984def8ad4c8ff613cfe93bf5eae0fb769b5b7` | Bus parallel and curb-close, door and steps facing pavement, natural balanced boarding with handrail, Yuki waiting behind, complete bodies. |

Original-resolution guided/vocabulary and listening evidence was inspected for every book. Layout
metrics reported zero centre error and no text clipping, wrapping, or overlap. Book-specific
details and contact-sheet hashes are recorded in:

- `reports/batch-0001/0001-v9-prepublication.md`
- `reports/batch-0002/0011-v9-prepublication.md`
- `reports/batch-0002/0013-v9-prepublication.md`

## Manifest, media, and bundle acceptance

| Book | v9 manifest SHA-256 | Inputs / outputs / QA outputs | Final MP4 SHA-256 | v9 namespace / evidence records | Bundle fingerprint |
| --- | --- | --- | --- | --- | --- |
| `0001` | `7c089b1669d7808355e73351ba96e2755e504c289bc89e3b898de75f9b78b6b9` | 35 / 204 / 203 | `ad37be1ee3210b3eade23ab706e3be4849e44168f5af77c6a4ed9ba32dff2247` | 305 / 4 | `c18a09f30684eeb6a5866f6b55b3df814f663f14719f222c19ac24b8af3a3426` |
| `0011` | `77d597dc5644b03b0322ed861550a7ea68629bf403daf14c7f449dfc0f6e447b` | 35 / 204 / 203 | `387648d323c9924eae8caeaa48a65273c8b9640af4fc8f800552f78e0ec8062e` | 307 / 4 | `2888de5ced5bdf9f69fdacf66016ae5ee2f9695d0665aa7706d19902a5271958` |
| `0013` | `afc6289fb76203022582cc19268dad030846afb86968f5e886498659f49842d5` | 35 / 214 / 213 | `6cbab21e005b606861eb49707e0c66aa51e4d57abfec9c4711b72ed806e7efbb` | 319 / 4 | `b9df72ab2f4896bfd7a57268babd8dab7394193dc0461cf2ffecae41a7c578a4` |

Every manifest input, output, and QA output was independently rehashed. Every current v9 namespace
and visual-evidence record retained the exact mode, inode, nanosecond mtime, size, and SHA-256 from
its post-build immutable-reuse snapshot. Each bundle contains exactly eight regular nonsymlink
files, seven checksum rows in canonical order, and byte-identical canonical video, thumbnail,
captions, title, and description. The three fingerprints are distinct. The matching complete
receipts exist only at these ignored owner-only mode-`0600` paths:

- `output/youtube/receipts/batch-0001/0001-v9.json`
- `output/youtube/receipts/batch-0002/0011-v9.json`
- `output/youtube/receipts/batch-0002/0013-v9.json`

Fresh full decodes of all three final and all three preview MP4s passed. `ffprobe` confirmed H.264
1920×1080 `yuv420p` at 30 fps plus AAC stereo at 48 kHz, with matching final/preview durations of
193.000, 176.467, and 168.400 seconds. Machine QA remains passed with no errors or black intervals;
integrated loudness is -16.07, -16.06, and -16.21 LUFS respectively.

## Protected history

- Book 0001's protected snapshot revalidated 1,488 historical external records and 42 protected
  repository/catalog/bundle records; only the authorized storyboard URI projection is excluded
  and reconstructs exactly to baseline.
- The authoritative batch-0002 snapshot, created after 0011 acceptance and before the 0013 edit,
  revalidated 3,574 external records and 265 repository/catalog/bundle records with zero symlink
  or special-file entries. It therefore protects all v4-v8 history and the accepted 0011 v9
  checkpoint while allowing only the two reviewed 0013 URI projections.
- The sole tracked file over 2 MB is the pre-existing, baseline-identical
  `assets/fonts/NotoSansCJKjp-VF.otf`
  (`ab2728702f90d2ae900309f299dc3c2b075010888a1a8a67fbd5b4c6aff713a0`). No new or modified
  tracked file exceeds 2 MB, and credential filename/content scans found no tracked secret.

## Frozen verification gate

All commands exited zero:

- locked dependency sync
- 303-test v9-focused media, bundle, uploader, QA, asset, and schema-contract suite
- full test suite: 549 passed in 107.85 seconds with 87% total coverage
- Ruff and strict mypy over 25 source files
- generated-schema drift check
- batch validation: 10/10 valid books in each batch, with no errors or warnings
- batch export checks: both batches current, with no drifted books
- complete manifest/hash/inventory/bundle acceptance and all six full MP4 decodes
- fresh authenticated and anonymous read-back for all three corrected videos, including exact
  remote identity, custom thumbnails, and receipt-bound `ja`/`zh-TW` captions in serving state
- unchanged fixed identity projections for all three predecessor videos
- `git diff --check`, credential/large-file scans, clean tracked status, and private remote
  equality at the Task 8 checkpoint

## Language-review limitation and publication state

The frozen gates prove structural consistency, deterministic learning exports, configured voice
roles and speeds, subtitle/media integrity, and the reviewed visual corrections. They do not
constitute professional native-speaker review of Japanese naturalness or pedagogy. The owner has
identified the channel as a self-learning project; accepted descriptions disclose that status and
invite viewers to report possible errors for correction.

Each exact accepted bundle was published sequentially as a new video. The existing videos were
preserved, and each catalog lineage advanced only after a complete owner-only receipt and fresh
authenticated remote read-back. Exact URLs and final remote evidence are recorded in
`reports/v9-youtube-publication-acceptance.md` and the three book-specific public-readback reports.
