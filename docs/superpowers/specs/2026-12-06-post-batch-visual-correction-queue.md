# Post-batch visual correction queue

Status: all three requested corrections are `local-corrected` in immutable v9 editions and have
passed whole-correction local acceptance. At this checkpoint they remain `not-uploaded`: no v9
execute receipt or corrected remote-video identity exists, and the catalog still points to each
published or accepted predecessor. The owner has authorized the next sequential public-upload
phase; publication truth will be recorded one book at a time only after complete remote read-back.

## Correction status

| Book | Corrected scene(s) | Local state | YouTube state | Accepted correction |
| --- | --- | --- | --- | --- |
| `0001` | `s02` | `local-corrected` (`v9`) | `not-uploaded` | Bed moved to the established rear-right sleeping alcove with a clear left walkway. |
| `0011` | `s05`, `s06` | `local-corrected` (`v9`) | `not-uploaded` | Both postbox scenes show Mina's complete legs, both shoes, and pavement below the soles while preserving the one-letter action. |
| `0013` | `s08` | `local-corrected` (`v9`) | `not-uploaded` | Boarding uses a coherent curbside three-quarter view with a pavement-facing door, natural first-step pose, handrail support, and Yuki waiting behind. |

## Local acceptance

- The exact corrected canonical and deterministic-storyboard URI scope is limited to
  `0001:s02`, `0011:s05/s06`, and `0013:s08`.
- Story text, alignment spans, translations, speakers, voice styles, speed settings, the four
  learning-text exports for each book, and all unrelated scene URIs remain equal to the
  pre-correction baseline.
- The three v9 manifests, media namespaces, visual-evidence sets, and exact eight-file upload
  bundles passed hash, decode, schema, batch, export-drift, and protected-history gates.
- The bundle fingerprints are distinct. No v9 upload receipt exists for any of the three books.
- Full evidence is in `reports/v9-visual-corrections-acceptance.md` and the three book-specific
  v9 prepublication reports.

## Publication constraints

- Publish v9 as a new video because YouTube cannot replace media on an existing video. Preserve
  the current `0001`, `0011`, and `0013` videos without deletion, unlisting, renaming, or other
  mutation.
- Upload sequentially to channel `UCXFj9stQjZbQk-qlcUQBvUw` as public with subscriber
  notifications disabled, the exact v9 thumbnail, and the exact `ja` and `zh-TW` captions.
- Advance a catalog entry to v9 only after the matching upload receipt and complete authenticated
  remote read-back prove the fixed channel, title, description, category, privacy, made-for-kids
  setting, processing state, thumbnail, and both serving captions.
- On quota exhaustion or uncertain insertion, stop before the next book and resume only through
  the same owner-only receipt. Never issue a duplicate insert for the same fingerprint.
- These books were produced by a Japanese self-learner with automated structural checks and
  visual review, not professional native-language editorial review. Keep the learner-authored
  error-disclosure and comment-for-correction wording in the accepted descriptions.
