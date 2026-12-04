# Book 0001 Per-Unit Romaji Alignment Design

Date: 2026-12-05  
Status: approved design; implementation pending  
Scope: book `0001` only

## Problem

The v5 guided-story renderer lays out Japanese as ruby-aware spans, then draws the complete
sentence-level romaji string from the left edge on a separate line. The romaji is below the
Japanese, but its words do not share horizontal centers with the Japanese characters they explain.
The existing test proves only vertical ordering and colour; it does not prove horizontal alignment.

The vocabulary renderer also treats Japanese and romaji as independent centred strings. That works
for a whole-word card, but it cannot express the approved per-character or per-mora teaching layout.

## Approved learning contract

- Apply the new alignment to the guided story and vocabulary cards.
- Do not add romaji to the cover, intermission, listening-only pass, or credits.
- Use one visual column per reviewed character or mora unit.
- Keep punctuation with the preceding unit.
- Keep an inseparable or irregular reading in one unit. For example, `今日／きょう／kyō` is one
  unit rather than a false reading split across `今` and `日`.
- Preserve the existing Japanese copy, Traditional Chinese translations, illustrations, cast,
  spoken audio text, pass speeds, subtitles, and credit text.
- Render only book `0001`. Do not change or render books `0002`–`0010`, and do not upload to
  YouTube.

## Canonical data model

Book `0001` moves to schema version 3. Schema versions 1 and 2 remain readable as historical and
unmigrated content; the other nine books stay on schema version 2.

Extend each ruby span into a reviewed alignment unit with these fields:

```yaml
- text: 朝
  reading: あさ
  romaji: asa
  space_after: true
- text: で
  romaji: de
- text: す。
  romaji: su.
```

`text` remains the displayed Japanese. `reading` is required when the unit contains kanji and is
omitted for self-reading kana or punctuation. `romaji` is required on every schema-3 unit.
`space_after` records a real word boundary after a non-final unit; it is false by default and must
be false on the final unit. Adjacent mora units without it compose one conventional Modified
Hepburn word. Reconstruction concatenates each unit's romaji and inserts one ASCII space only
where `space_after` is true. Thus `de` plus `su.` composes `desu.`, while `asa` with
`space_after: true` composes `asa desu.`. Punctuation is already part of the final unit's `text`
and `romaji`.

For story lines, the existing whole-line `romaji` remains a review/export field. Validation must
reconstruct it from the unit romaji plus `space_after` and require an exact match. The displayed
Japanese must still equal the concatenated unit text, and the spoken form must remain consistent
with the unit text/readings under the existing Japanese-reading rules.

Story lines continue storing these units in their existing `spans` field. Vocabulary entries add a
`spans` field containing the same unit type. For reading comparison, each unit contributes its
explicit `reading` when present; otherwise it contributes self-reading kana from `text` after
punctuation is removed. Validation must require the joined unit text, derived reading, and
reconstructed romaji to match the entry's existing `surface`, `reading`, and `romaji`. This retains
the current public vocabulary fields while preventing duplicated data from drifting.

## Layout

Each unit is a three-row column:

1. furigana, or a reserved blank row for self-reading kana;
2. Japanese text;
3. romaji.

The column width is the maximum measured width of those three values. All populated rows share the
same horizontal centre. Adjacent mora units use a narrow gap; `space_after` adds a larger word gap.
Units belonging to one word are collected into an unbreakable word group. Wrapping occurs only
between word groups, never inside a Japanese/romaji column or within a word. An inseparable
multi-character unit such as `今日` remains one column.

Every row uses the existing active/inactive line colour. The renderer continues enforcing the
approved text-safe margins and lower-panel boundary. If reviewed units cannot fit, rendering fails
instead of silently shrinking, clipping, or detaching romaji from Japanese.

Vocabulary prompt and reveal cards use the same alignment primitive. The Traditional Chinese
answer remains hidden until the existing reveal time. Only the Japanese-reading block changes.

## Rendering and immutable artifacts

The corrected pilot is artifact version `v6`. Existing legacy, v4, and v5 files and manifests are
immutable and must retain their current SHA-256 values. The v6 manifest supersedes v5 and records
the schema-3 input, renderer code, configuration, voice query/source/normalised audio provenance,
frames, subtitles, thumbnail, preview, final video, and QA report.

The pinned VOICEVOX Nemo engine, speaker identities, Japanese spoken strings, and speed scales
remain unchanged. A v6 build may synthesise audio again, but its queries and configuration must
match the approved voice contract. No cross-version asset is accepted without its complete
versioned provenance and namespace checks.

## Validation and tests

Implementation follows red-green-refactor. Before production changes, failing tests must prove:

- schema 3 requires romaji on every story and vocabulary alignment unit;
- composed unit text/reading/romaji cannot drift from the canonical line or vocabulary entry;
- irregular compounds can remain one unit;
- word groups wrap only between `space_after` boundaries;
- furigana, Japanese, and romaji centres differ by no more than one pixel per populated unit;
- guided active/inactive colours apply to all three rows;
- vocabulary prompt and reveal both use the aligned block without exposing Chinese early;
- schema-2 books and historical manifests remain readable;
- v6 is a separate immutable namespace and cannot alter v4 or v5.

After the focused tests pass, run the full pytest suite, Ruff, mypy, schema drift, all-ten-book
validation, deterministic export drift, and Git diff checks. Build only book `0001` v6, run full
media QA, and compare every referenced file against the manifest size and SHA-256.

## Visual and human acceptance

Create an original-resolution contact sheet covering all guided-story lines plus vocabulary prompt
and reveal states. Review the shortest, longest, wrapped, kana-only, kanji, particle, punctuation,
and irregular-compound cases. The acceptance criterion is visible per-unit vertical alignment with
no overlap, clipping, misleading split, or safe-area violation.

Automated and visual QA do not claim human hearing approval. Hand off the v6 preview and final
video to the owner. Do not render books `0002`–`0010` or upload any video until the owner approves
the corrected pilot or requests another change.

## Non-goals

- No automatic Japanese morphological analysis.
- No proportional approximation that distributes a sentence-level romaji string by pixel width.
- No content, image, voice, subtitle-translation, or timing redesign unrelated to alignment.
- No migration of books `0002`–`0010` during this correction.
- No YouTube publication.
