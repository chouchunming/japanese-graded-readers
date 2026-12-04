# Batch 0001 schema-2 content review

## Scope and method

Reviewed all ten Level 0A canonical `book.yaml` sources after migration to schema 2. For every
story line, the romaji was derived manually from the existing `spoken` value and checked against
the generated `script.ja.md` beside the Japanese-only `narration.ja.txt` audit source. The review
checked Modified Hepburn spelling, macrons, `wa`/`e`/`o` particle spelling, capitalization limited
to Mina, Ken, Yuki, and Mugi, punctuation and sentence boundaries, and the absence of generated or
runtime transliteration.

Each book's five vocabulary entries were checked in canonical order against the approved matrix.
Surface form, reading, romaji, lemma, Traditional Chinese translation, and supporting scene were
reviewed against the canonical story and generated `vocabulary.md`.

## Outcome

| Book | Romaji review | Vocabulary review | Result |
|---|---|---|---|
| 0001 — あさです | 16/16 lines checked | 5/5 items; scenes s01, s02, s03, s05, s06 | Pass |
| 0002 — あおい かさ | 17/17 lines checked | 5/5 items; scenes s01, s01, s03, s03, s06 | Pass |
| 0003 — えきで | 16/16 lines checked | 5/5 items; scenes s01, s02, s04, s03, s06 | Pass |
| 0004 — コーヒーを ください | 16/16 lines checked | 5/5 items; scenes s01, s02, s03, s04, s08 | Pass |
| 0005 — ねこは どこ？ | 17/17 lines checked | 5/5 items; scenes s02, s03, s04, s05, s08 | Pass |
| 0006 — スーパーで | 17/17 lines checked | 5/5 items; scenes s01, s02, s03, s04, s08 | Pass |
| 0007 — きょうは やすみ | 17/17 lines checked | 5/5 items; scenes s01, s01, s02, s03, s06 | Pass |
| 0008 — しゃしんを とります | 19/19 lines checked | 5/5 items; scenes s01, s01, s02, s03, s02 | Pass |
| 0009 — さんじに きます | 20/20 lines checked | 5/5 items; scenes s01, s01, s01, s03, s06 | Pass |
| 0010 — あおい しおり | 19/19 lines checked | 5/5 items; scenes s02, s03, s03, s02, s06 | Pass |

All 174 story lines and all 50 vocabulary entries passed the manual content review. Generated
scripts retain one canonical italic romaji paragraph directly below each Japanese display line;
generated narration remains Japanese-only.

## Catalog and historical manifests

All ten catalog entries are `draft` and omit `book_dir`, `manifest`, and `manifest_sha256` because
the schema-2 canonical inputs have changed and no new manifest has been built. The legacy
`manifest.json` files are historical evidence and no longer describe the changed canonical inputs.
They remain byte-for-byte unchanged and are not current catalog claims.
