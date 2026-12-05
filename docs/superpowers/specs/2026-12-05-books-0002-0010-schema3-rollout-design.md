# Books 0002–0010 Schema-3 Rollout Design

Date: 2026-12-05

Status: Approved in conversation and in written review

Supersedes the remaining, not-yet-executed source-gate and hand-off scope in
`2026-12-05-book-0002-v8-youtube-bundle-design.md`. The completed v8 lineage,
book `0002` alignment, YouTube bundler, and metadata work remain accepted.

## 1. Goal and scope

Promote every Level 0A batch-0001 book from `0002` through `0010` to schema 3,
so every visible Japanese unit owns romaji and, where needed, a reading
displayed directly below it. Book `0002` is already migrated and remains the
first v8 media build.
Books `0003`–`0010` receive canonical schema-3 content and verification now but
no audio, video, thumbnail, subtitle, or upload bundle in this rollout.

The eight remaining books contain 141 story lines and 40 vocabulary entries.
They are migrated in two independently reviewable units:

1. books `0003`–`0006`;
2. books `0007`–`0010`.

After both units pass, the existing book-`0002` live-build, upload-bundle, and
owner-review work resumes.

## 2. Decisions and considered approaches

The selected approach is two bounded migration batches. It limits review size,
allows exact semantic comparisons per unit, and leaves a durable checkpoint if
the later batch exposes an alignment problem.

The rejected alternatives are:

1. migrating all eight books in one commit, which is quicker to start but makes
   141 lines of alignment harder to inspect and recover;
2. migrating one book only when its media is built, which minimizes immediate
   changes but leaves the batch on mixed schemas and does not satisfy the
   approved all-books rollout.

No new schema version, renderer, transliteration system, or media artifact
version is introduced. Existing schema-3 model, validator, export, renderer,
and v8 behavior are reused.

## 3. Canonical-content preservation contract

For books `0003`–`0010`, migration may change only:

- `schema_version`, from `2` to `3`;
- each story line's `spans`, by splitting or regrouping visible Japanese units
  and adding unit `romaji` and `space_after` values;
- each vocabulary entry, by adding schema-3 `spans`.

Every other canonical value must be preserved exactly, including book identity,
title, Chinese summary, speakers, lexical exceptions, scene order, visual
description, image prompt, continuity, line IDs, speakers, spoken Japanese,
full-line romaji, Traditional Chinese translation, vocabulary surface, reading,
romaji, lemma, translation, and scene reference.

The already approved book-`0002` white-mark and office-entrance corrections
remain unchanged. No new language or story correction is authorized by this
rollout. A discovered contradiction is recorded as a blocker for a separate
owner decision rather than silently edited.

Existing `manifest.json` files, illustrations, historical media, and artifact
namespaces for books `0002`–`0010` are immutable. No media manifest is created
for books `0003`–`0010`.

## 4. Alignment contract

Each story line must satisfy all existing schema-3 rules:

- concatenated visible unit text reconstructs the displayed Japanese exactly;
- `compose_spoken_text(spans)` equals the existing `spoken` value exactly;
- `compose_romaji(spans)` equals the existing full-line `romaji` exactly;
- every unit has whitespace-free romaji;
- every unit containing kanji has a nonblank reading;
- `space_after: true` appears only at an existing full-line romaji word
  boundary and never on the final unit;
- capitalization, punctuation, apostrophes, hyphens, and macrons are preserved;
- a word that must remain visually unbroken is represented as one word group.

Every vocabulary entry receives spans whose visible text, composed reading, and
composed romaji equal its existing surface, reading, and romaji exactly. The
alignment may split kana or kanji where needed to keep readings and romaji under
the correct visible unit, but it may not alter what learners hear or read.

Alignment is reviewed book by book. Automated validation proves reconstruction
and format invariants; an independent review checks unit boundaries, particles,
kanji readings, punctuation, and word spacing. An ambiguous mapping fails the
batch instead of being accepted by approximation.

## 5. Migration architecture and durable guards

Before editing each batch, create a canonical semantic projection for each book
that excludes only `schema_version`, story `spans`, and vocabulary `spans`.
Before removing story spans, preserve their composed `display_text` in the
projection so visible Japanese remains protected. Serialize the result
deterministically and record its SHA-256. After migration, require the
projection hash to remain identical.

Add a repository-backed batch contract test that:

- requires books `0002`–`0010` to use schema 3;
- checks the exact expected scene, story-line, and vocabulary counts;
- checks story and vocabulary composition for every item;
- checks stable per-book semantic-projection hashes;
- rejects missing schema, books, lines, versions, or final composition checks
  through explicit negative test cases where applicable.

The hashes are an accidental-change guard, not a substitute for review. An
intentional later content correction must update both the source and its
reviewed expected hash in the same change.

The migration uses the existing export command after each batch. Because the
public fields are frozen, narration, script, storyboard, translation, and
vocabulary exports should remain byte-identical. Any derived-file change beyond
format metadata explicitly required by the current exporter is a stop condition
and must be explained before acceptance.

## 6. Source acceptance and documentation

The old source gate that required books `0003`–`0010` to have a zero directory
diff is replaced with these checks:

- only the approved canonical alignment fields differ;
- semantic-projection hashes are identical before and after migration;
- all baseline `manifest.json` and image inventories are byte-identical;
- all ten books validate and all exports pass drift checks;
- book `0001` retains its 22 baseline tracked files plus only the previously
  approved exact v7 title file;
- book `0002` retains its accepted schema-3 content and baseline manifest;
- no binary media or generated `output/` file is tracked.

`README.md`, `docs/design.md`, and current batch status records will say that
books `0002`–`0010` use schema 3. Historical reports remain historical and are
not rewritten merely because they truthfully describe an earlier schema-2
state. Current documentation must distinguish content readiness from media
readiness: only book `0001` has accepted v7 media and book `0002` is the v8
media target; books `0003`–`0010` remain unrendered.

## 7. Testing, review, and failure handling

Each batch follows test-first execution:

1. add failing repository-backed expectations for its schema-3 books;
2. migrate canonical spans and vocabulary spans;
3. validate every book and run export drift checks;
4. run alignment, model, validation, export, and rendering regressions;
5. prove semantic hashes and protected bytes;
6. obtain an independent content-and-contract review;
7. resolve every Critical or Important finding before committing.

After both batches, run the complete locked repository gate: pytest, Ruff,
mypy, schema drift, ten-book validation, ten-book export drift, diff checks,
protected-path inventories, and a whole-range review.

If any line cannot reconstruct its existing Japanese, spoken value, or romaji,
the batch remains uncommitted. If a protected manifest, image, historical
artifact, or unrelated book changes, acceptance fails. Recovery never replaces
or deletes an existing artifact.

## 8. Media continuation and deliverables

Once source acceptance passes, resume the existing book-`0002` v8 workflow:
build with the pinned VOICEVOX Nemo engine, run complete technical and
original-resolution visual QA, prove immutable reuse with the engine stopped,
update truthful catalog/docs state, and assemble centralized upload bundles for
books `0001` and `0002`.

The owner receives book `0002` final and preview videos, thumbnail, Japanese and
Traditional Chinese subtitles, v8 manifest, QA evidence, human review, and the
complete local YouTube bundle. Direct YouTube mutation remains excluded. The
self-study and possible-error disclosure remains mandatory because the content
is not represented as professionally reviewed Japanese.

The final hand-off also reports:

- all nine books `0002`–`0010` validated as schema 3;
- semantic and immutable-artifact preservation evidence;
- exact tested and pushed commit;
- books `0003`–`0010` still media-pending;
- book `0002` still awaiting owner review before public upload.
