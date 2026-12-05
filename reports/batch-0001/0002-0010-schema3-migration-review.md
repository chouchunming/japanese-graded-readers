# Books 0002–0010 schema 3 migration review

Review date: 2026-12-05
Source baseline: `2f3102538dc2ff9484da11be46fff4458396b9cf`
Accepted migration commits: `c34a231..a141145`

## Outcome

Books `0002`–`0010` now use schema 3 with complete per-unit Japanese, reading,
romaji, and spacing alignment for every story line and vocabulary item. The
migration preserves each book's semantic projection and immutable baseline
manifest. Book `0001` retains its accepted v7 media. Book `0002` is the only
current v8 media target and remains unbuilt and unpublished at this checkpoint;
books `0003`–`0010` have no generated media.

Historical reports that truthfully record the earlier schema-2 state remain
unchanged as historical evidence.

## Exact migration contract

| Book | Story lines | Vocabulary | Semantic SHA-256 | Baseline `manifest.json` SHA-256 |
| --- | ---: | ---: | --- | --- |
| `0002-aoi-kasa` | 17 | 5 | `7482de599737a24561c31fc9ee3aef9d5c64baeb184c03be9000a44405f47113` | `a51d79ba6226ad9ea258cdec7db2b8a2d28ad1d7f9d85bcc475f4a04fa9601a8` |
| `0003-eki-de` | 16 | 5 | `971f2dd56c1c32e00c3b236a09024db96f544ee44db752ab6babeaf795e220f1` | `d108cd79c8b473c3bd99c788bc0679f3469785f29c79fcaddb38befb3c235149` |
| `0004-coffee-o-kudasai` | 16 | 5 | `e7e2870da7dda75cba6eb6bdff79157447ed4ebb13e71d7cd6fe95befec3af7f` | `48a6441e5a4e032ff507fc53ff5d2282591f1babef102ba01722468913bac892` |
| `0005-neko-wa-doko` | 17 | 5 | `eef9df728765bd605b5523ed4ff3c73cd61c82349d3fd2226b05c794c8356280` | `0713cac30d1f5ae3f2becf7d568e4330462d50fcb770d381047bfc6c5c832a58` |
| `0006-super-de` | 17 | 5 | `a450230cf21b0192c1c6f7acf8b315749cbdd17b9390de20a21a5d5439f2fadd` | `406b0876a4e200f89c53fa0a1a0c8174fb74a293c60e9bf2958c86306ffc1bee` |
| `0007-kyou-wa-yasumi` | 17 | 5 | `4d51e83972bc26c7f2b292347e0d41ba7c88b35c24b08162c4a6c79b3675d6c5` | `e6d33070a13b84f3d86c465894d4cbb8bfa3b66be3cf3b276568c540dcafc6b8` |
| `0008-shashin-o-torimasu` | 19 | 5 | `72ec7d96e0410d290c59ff3fb796251df8d52f6339e05d7db912be8a572a4a2b` | `27c4e63dc217b5f8862e4d65ab7a266d263019133f7991a2c7867e506435a796` |
| `0009-sanji-ni-kimasu` | 20 | 5 | `fd911ac352e264ec2abd08f60c8c5ab2860b07a5e09d451d06c3d83af8d52596` | `40bb9d3f2fe38cd6f1b8b8b8ffc54c7e61727730ba83be5bfb669ccdbc6d42c8` |
| `0010-aoi-shiori` | 19 | 5 | `803a0247551d36fab3cb8e76c699bcb6e75f62ee153ebcbbdf6f37463a1cf44d` | `36e6ce0e8536ce728f3e4e4ff7cece4c019849c95e045f788dca4c36affdbc02` |
| **Total** | **158** | **45** | — | — |

The contract also requires exactly eight scenes per book, exact reconstruction
of every canonical display/spoken/reading/romaji field, nonblank whitespace-free
unit romaji, and no terminal `space_after` marker. All nine books passed.

## Preservation and export evidence

- Books `0003`–`0010` differ from `2f31025` in exactly their eight
  `book.yaml` files. The semantic hashes above match the independently parsed
  schema-2 baseline and the current schema-3 sources.
- All nine baseline manifests remain byte-identical at the exact hashes above.
- Every pre-existing visible/ruby boundary and reading segment was retained;
  new splits only provide unit romaji and word-spacing boundaries.
- Batch validation accepted all ten books with zero errors and zero warnings.
- Batch export checking returned `current: true` and `drifted_books: []`:
  migration export drift is zero.

## Independent engineering/content-alignment reviews

- Task 2 (`c34a231..f87d011`) — **Task quality: Approved**. Critical: none;
  Important: none; Minor: none; verification gaps: none. The reviewer
  independently parsed baseline and current content, checked all 66 story
  lines and 20 vocabulary entries, confirmed every original ruby boundary and
  segment reading, exact semantic and manifest hashes, 129 focused tests,
  ten-book validation, zero export drift, and clean Ruff, mypy, and diff gates.
- Task 3 (`f87d011..a141145`) — **Task quality: Approved**. Critical: none;
  Important: none; Minor: none. The reviewer independently checked all 75
  story lines and 20 vocabulary entries, exact semantic and manifest
  preservation, every historical visible/ruby boundary, the quotation
  reconstruction in `0010` line `s04-l01`, exact `0002`–`0010` discovery, 162
  focused tests, ten-book validation, zero export drift, protected manifests,
  and clean Ruff, mypy, and diff gates.

These were independent engineering and content-alignment reviews. They are not
professional Japanese-language review and do not establish linguistic
naturalness or pronunciation correctness. This remains a Japanese self-study
project that may contain errors; viewers are invited to report specific issues
for verification and correction.
