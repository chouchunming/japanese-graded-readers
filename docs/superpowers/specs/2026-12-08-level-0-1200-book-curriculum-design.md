# Level 0 1,200-Book Curriculum Design

## Status and authority

The owner approved a long-term Level 0 curriculum with 1,200 original graded readers. The full
catalog receives a concise master outline, while books `0021`–`0120` receive production-ready
planning. Books remain grouped into ten-book production units, and only one ten-book unit enters
formal book production at a time.

This design covers curriculum data, validation, generated planning views, and the handoff into the
existing book pipeline. It does not authorize book scripting, illustration generation, audio or
video production, Git commits or pushes, or any YouTube action. Those remain separately gated.

## Learning outcome and reading volume

Level 0 prepares a learner to begin Level 1 and then move toward short bridge books or short
fiction. Its 1,200-book scale supplies enough choice and repeated exposure for extensive reading;
it is a library, not a mandatory linear course. The recommended learner path is roughly 600
self-selected books, approximately 150 from each internal sublevel, with more reading whenever
comprehension is not yet comfortable.

The curriculum uses the Tadoku Level 0 concept as an external reference, especially its small core
vocabulary and picture-supported reading. This project keeps its already accepted, conservative
source contract of **200–400 Japanese characters per book**, rather than interpreting the
reference's approximate length as a new word-count rule. Every Level 0 book contains 8–12 scenes
and remains understandable without a dictionary.

## Level architecture

| Internal level | IDs | Books | Reading demand |
| --- | ---: | ---: | --- |
| `0A` | `0001`–`0300` | 300 | One visible event and one main communicative function; pictures supply nearly all context. |
| `0B` | `0301`–`0600` | 300 | Two or three linked actions, short question-and-answer exchanges, and clear chronological order. |
| `0C` | `0601`–`0900` | 300 | A simple problem, choice, and result with a small story turn. |
| `0D` | `0901`–`1200` | 300 | Multi-scene mini-stories, simple information texts, and limited cross-page inference. |

Each sublevel has 30 ten-book batches; Level 0 therefore has 120 batches. Existing books
`0001`–`0020` remain in `0A`, and new detailed planning begins with `0021`.

All sublevels retain:

- furigana;
- modified-Hepburn romaji aligned under the corresponding Japanese unit;
- Traditional Chinese external captions in the eventual video package;
- an approximate 350-item Level 0 core lexicon;
- visually supported, source-local lexical exceptions when a story genuinely needs them.

Difficulty rises mainly through discourse structure, sentence combination, controlled reduction of
image dependence, and repeated language in new contexts. It must not rise through sudden
vocabulary loading. Level 1 may then expand to the project's planned 400–1,500-character range.

## Ten-book batch composition

Every batch contains exactly this mix:

| Type | Count | Typical scope |
| --- | ---: | --- |
| `practical-daily` | 4 | Home, food, shopping, transport, or a public service. |
| `interpersonal` | 2 | Invitation, request, thanks, care, or a shared decision. |
| `story` | 2 | A warm event, misunderstanding, gentle humor, or light suspense. |
| `procedural` | 1 | Cooking, organizing, using a facility, or a simple craft. |
| `informational` | 1 | Animals, plants, weather, local culture, or everyday knowledge. |

The type quota is not a fixed book order. Varying the order prevents batches from feeling like a
repeated template.

Within every batch:

- six books only reuse or recombine previously introduced patterns;
- three books may introduce at most one new pattern or use each;
- the tenth book is a natural cumulative story, not a quiz;
- each book has one primary communicative goal and no more than three grammar IDs;
- each book identifies four to six vocabulary review candidates;
- known words recur naturally in story contexts;
- the set covers location, action, question-and-answer, time, request or invitation,
  positive-negative contrast, and feeling or choice;
- at least three books use registered recurring characters, while the others may vary roles, ages,
  and backgrounds without creating a continuity dependency;
- no pair of books may share an identical normalized continuous three-line sequence;
- a new outline may not be a near-copy created only by replacing nouns.

Sublevel-specific composition is:

- `0A`: normally one sentence or meaning at a time, high repetition, and direct picture support;
- `0B`: combinations of two known patterns and more short dialogue;
- `0C`: simple problem-choice-result sequences;
- `0D`: a small turn, a cross-page clue, and more information texts while remaining dictionary-free.

## Canonical data layout

Curriculum YAML is the only hand-maintained source. Markdown and CSV are deterministic derived
views and must never be edited independently.

```text
curriculum/level-0/
├── master/
│   ├── 0001-0100.yaml
│   ├── 0101-0200.yaml
│   └── ... ten more 100-book segments through 1101-1200.yaml
├── batches/
│   ├── batch-0003-0021-0030.yaml
│   └── ... nine more detailed batches through batch-0012-0111-0120.yaml
└── generated/
    ├── level-0-master.md
    ├── level-0-master.csv
    └── level-0-coverage-report.md
```

Zero-padded IDs are strings. Published IDs never change. A provisional title may change before
writing, but every change after curriculum validation records a reason and a version event.

### Master row contract

All 1,200 master rows contain:

| Field | Contract |
| --- | --- |
| `id` | Unique string from `0001` through `1200`. |
| `internal_level` | `0A`, `0B`, `0C`, or `0D`, matching the fixed ID ranges. |
| `batch` | `0001` through `0120`, derived from the ID. |
| `title_ja_provisional` | Original provisional Japanese title. |
| `title_zh_gloss` | Short Traditional Chinese gloss for planning. |
| `situation_learning_focus` | Concrete situation plus the skill or meaning the learner practices. |
| `primary_sentence_pattern` | Human-readable principal Japanese pattern. |
| `grammar_ids` | One to three controlled identifiers. |
| `new_grammar_ids` | Zero or one identifier; empty for reinforcement and cumulative books. |
| `pattern_role` | `reinforcement`, `new-pattern`, or `cumulative`, enforcing the `6/3/1` batch mix. |
| `vocabulary_focus` | Four to six concrete review or introduction candidates. |
| `content_type` | One of the five batch types. |
| `topic_tags` | Controlled topical tags used for coverage reports. |
| `planned_characters` | Compact cast labels used for variety and recurrence coverage. |
| `planned_locations` | One or more concrete settings used for coverage and visual planning. |
| `series_relation` | Optional recurring cast or thematic series; the book must still stand alone. |
| `planning_state` | One value from the handoff state machine below. |
| `source_version` | Positive integer for curriculum revision lineage. |
| `revision_reason` | Required whenever `source_version` is greater than one. |

The generated Markdown master must visibly include at least the four owner-requested columns:

`編號 | 暫定書名 | 情境與學習重點 | 主要句型`

It may add compact level, type, or state columns only when readability remains acceptable. The CSV
contains the complete flattened master contract.

### Detailed row contract for `0021`–`0120`

Each of these 100 books has a matching master row plus:

- a one-sentence summary;
- 8–12 ordered scene beats;
- one primary communicative function;
- four to six vocabulary review candidates;
- known words and any lexical exception with its visual support;
- new and reviewed grammar separated explicitly;
- planned characters and locations;
- a visual comprehension anchor for every scene;
- an expected Japanese-character range within 200–400;
- its relationship to nearby books;
- language, pronunciation, image, and culture risks;
- an originality and near-duplicate note.

The ten detailed files are batches `0003` through `0012`, covering `0021`–`0120` without gaps.
These are planning records, not canonical `book.yaml` files and not narration scripts.

### Existing books `0001`–`0020`

The first 20 master rows are imported or reconciled from canonical `book.yaml`, the catalog, and
accepted batch pattern maps. Their state reflects actual repository evidence; the curriculum must
not assume all 20 are already published. If repository states do not map cleanly to the curriculum
state machine, generation fails with an actionable diagnostic instead of inventing a state.

## Curriculum state machine

The only planning and production states are:

```text
planned
  → expanded
  → curriculum-validated
  → approved-for-writing
  → content-validated
  → assets-ready
  → media-qc-passed
  → publication-ready
  → published
```

A state may advance only when the evidence for that gate exists. Automated curriculum checks may
advance generated validation evidence but never imply professional Japanese review. Upload or
publication still requires separate owner authorization plus authenticated remote read-back.

One failed book blocks only that book. The other nine do not repeat passed work. A batch is complete
only when all ten books pass their individual required gates.

## Vocabulary and grammar spiral

Every intentionally introduced item follows this planning target:

1. first appearance with direct visual support;
2. two further encounters within the next ten books;
3. another encounter in a different context within the next 30 books;
4. a 100-book coverage review for missing, underused, or over-concentrated language.

Repetition is a feature when context and meaning remain natural. The validators reject exact
normalized three-line reuse and flag semantic near-duplicates for human review; they do not claim
that similarity alone proves copying.

## Validation contract

Automated validation must check:

- exactly 1,200 unique consecutive IDs with correct sublevel, batch, and segment boundaries;
- exactly ten books per batch and the exact `4/2/2/1/1` content-type mix;
- all required fields and controlled enum values;
- one to three grammar IDs per master row;
- exactly six reinforcement books, three new-pattern books, and one cumulative tenth book per
  batch;
- zero or one `new_grammar_ids` item consistent with each book's pattern role;
- four to six vocabulary-focus items per master row;
- normalized titles and situations are not exact duplicates;
- high title, situation, or learning-focus similarity is reported for review;
- every detailed book has 8–12 scenes and a visual anchor for each scene;
- every detailed book has four to six vocabulary review candidates;
- lexical exceptions name their scene-backed visual support;
- series entries remain independently comprehensible;
- `0021`–`0120` have exactly one detailed record each and no other ID is silently treated as
  production-ready;
- published ID, canonical title source, version lineage, and final state are never silently
  overwritten.

Generation runs in check mode before replacing derived files. A failed master or detail validation
preserves the last accepted generated files and reports the affected row or batch. There is no
automatic renumbering of an existing ID.

## Coverage report

`level-0-coverage-report.md` is deterministic and reports, by sublevel and 100-book segment:

- totals by content type, topic, grammar ID, vocabulary focus, character, and location;
- first appearance and planned review windows for grammar and vocabulary;
- missing or late review encounters;
- over-concentrated topics, settings, titles, or recurring characters;
- exact duplicates and semantic-similarity review candidates;
- batch composition and reinforcement/new-pattern quota failures;
- detailed-plan completeness for the active 100-book window.

Similarity findings are review queues, not automatic rejection, unless they are exact normalized
duplicates or prohibited three-line reuse.

## Rolling planning and production handoff

The project always keeps:

- a complete 1,200-row master outline;
- a production-ready 100-book planning window;
- one active ten-book production batch.

When one ten-book production unit is completed, the next ten books are expanded so the detailed
window stays 100 books ahead when possible. Entering formal production freezes the learning goal;
later changes require a reason and version increment.

Published corrections create a new source and artifact version. They never overwrite an earlier
manifest, video, receipt, or acceptance record. Viewer corrections may update the affected book
through that versioned flow and should also adjust future curriculum plans when the same issue
could recur.

## Error handling and acceptance

- Invalid YAML, schema failures, boundary errors, or duplicate IDs stop generation before output
  replacement.
- A detailed-record failure identifies the exact book and field; it does not discard valid source
  data in other batches.
- Generated Markdown and CSV are accepted only when a clean re-run is byte-identical.
- Existing published identifiers and version history are immutable inputs to curriculum
  reconciliation.
- No generated report may promote a book's state merely because required text fields are present.
- The self-study, possible-error, correction-invitation, and non-professional-review disclosures
  remain part of eventual public content.
- Completion of this curriculum task means validated planning artifacts exist; it does not mean
  1,200 books, media assets, or YouTube videos have been produced.

## Acceptance criteria

The curriculum implementation is accepted when:

1. twelve canonical master YAML files contain exactly 1,200 valid and original outline rows;
2. ten detailed batch YAML files contain exactly 100 valid plans for `0021`–`0120`;
3. the generated Markdown visibly includes the requested four-column overview for every book;
4. the generated CSV represents every master field without lossy ID conversion;
5. the coverage report demonstrates all 120 batch mixes and the active-window constraints;
6. exact re-generation produces no diff;
7. tests prove schema, book, version, state, boundary, quota, duplicate, and final-state checks
   cannot be removed without failure;
8. existing books `0001`–`0020` are reconciled from repository evidence without falsely advancing
   their state;
9. repository lint, type checks, tests, schema drift checks, and `git diff --check` pass for the
   implemented change;
10. no script, illustration, audio, video, upload, commit, push, or publication occurs merely from
    accepting this design.
