# Post-batch visual correction queue

Status: all three requested corrections are `youtube-public` in immutable v9 editions. Each exact
bundle has a distinct complete owner-only receipt and a distinct corrected public video, and each
catalog entry points to the accepted v9 manifest. Authenticated and anonymous read-back passed for
all three corrected publications; the predecessor videos remain public and unmodified.

## Correction status

| Book | Corrected scene(s) | Local state | YouTube state | Accepted correction |
| --- | --- | --- | --- | --- |
| `0001` | `s02` | `local-corrected` (`v9`) | `youtube-public` | Bed moved to the established rear-right sleeping alcove with a clear left walkway. |
| `0011` | `s05`, `s06` | `local-corrected` (`v9`) | `youtube-public` | Both postbox scenes show Mina's complete legs, both shoes, and pavement below the soles while preserving the one-letter action. |
| `0013` | `s08` | `local-corrected` (`v9`) | `youtube-public` | Boarding uses a coherent curbside three-quarter view with a pavement-facing door, natural first-step pose, handrail support, and Yuki waiting behind. |

## Local acceptance

- The exact corrected canonical and deterministic-storyboard URI scope is limited to
  `0001:s02`, `0011:s05/s06`, and `0013:s08`.
- Story text, alignment spans, translations, speakers, voice styles, speed settings, the four
  learning-text exports for each book, and all unrelated scene URIs remain equal to the
  pre-correction baseline.
- The three v9 manifests, media namespaces, visual-evidence sets, and exact eight-file upload
  bundles passed hash, decode, schema, batch, export-drift, and protected-history gates.
- The bundle fingerprints, complete receipts, and corrected video IDs are distinct. All receipts
  remain ignored, owner-only mode `0600`, and bound to the exact accepted bundles.
- Full local and publication evidence is in `reports/v9-visual-corrections-acceptance.md`,
  `reports/v9-youtube-publication-acceptance.md`, and the book-specific prepublication and public
  read-back reports.

## Publication result and safeguards

- The v9 corrections were published as new videos because YouTube cannot replace media on an
  existing video. The predecessor videos were preserved without deletion, unlisting, renaming, or
  other mutation.
- All three corrected videos are public on channel `UCXFj9stQjZbQk-qlcUQBvUw`, use the exact v9
  title and description, category `27`, not-made-for-kids setting, processed state, custom
  thumbnail, and receipt-bound `ja` and `zh-TW` captions in serving state.
- Catalog lineage advanced only after the matching complete receipt and authenticated remote
  read-back passed. No duplicate insert was issued for any fingerprint.
- These books were produced by a Japanese self-learner with automated structural checks and
  visual review, not professional native-language editorial review. Keep the learner-authored
  error-disclosure and comment-for-correction wording in the accepted descriptions.
