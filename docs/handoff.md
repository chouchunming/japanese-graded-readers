# Build your own graded readers with an AI agent

This guide takes an agent from a fresh clone to one reviewed reader. Use the Japanese
library as a working example, then write an original series for your learners. The
curriculum, scene, timing, and release workflow can carry over to other languages.
The current validator, narration engine and some video renderers are Japanese-specific.

## Give this to your agent

Copy this prompt into a new agent session after forking or cloning your own copy.
Fill in the target language and learner profile before sending it.

```text
Read docs/handoff.md and AGENTS.md in this repository. Help me create one original
graded reader in [target language and locale] for [learner age and starting level].
Use [support language, or none] and the everyday situation [situation].
I want [a reading pack only, a narrated preview, or a full video].

First run the Japanese baseline checks in the handoff. Then show me the fields,
validation rules, and media components my target language needs. Choose one
high-frequency expression and draft a book that repeats it in different, visibly
meaningful scenes. Use the repository's source, export, and QA pattern. If needed,
implement only the language support needed to validate and export this pilot.
Keep the existing Japanese baseline passing.

Deliver the editable source, generated reading script, narration text, vocabulary,
translation if requested, storyboard, and a report with the checks you ran.
If I requested media, also deliver the preview, subtitle files, thumbnail, and
artifact checksums. Record anything that needs fluent review before release.
Keep all work local until I explicitly authorize publication and name the
destination. Use my own channel and publishing credentials.
```

## Run the Japanese example

You need Python 3.12 and [uv](https://docs.astral.sh/uv/). From the repository root,
run these commands in a POSIX shell. They require no API key, images, or voice engine.
On macOS the helper keeps the machine awake only for the command it runs.

```sh
run() {
  if [ "$(uname -s)" = Darwin ]; then
    caffeinate -i -m "$@"
  else
    "$@"
  fi
}

run uv sync --frozen --dev
run uv run jgr schema check --json
run uv run jgr validate books/level-start/batch-s0001/S0001-ohayo-gozaimasu --json
run uv run jgr batch export books/level-start/batch-s0001 --check --json
```

Open the example's [source YAML](../books/level-start/batch-s0001/S0001-ohayo-gozaimasu/book.yaml)
beside its [reading script](../books/level-start/batch-s0001/S0001-ohayo-gozaimasu/script.ja.md)
and [storyboard](../books/level-start/batch-s0001/S0001-ohayo-gozaimasu/storyboard.yaml).
Compare how a scene's spoken text, visible text, translation and image brief become
separate deliverables. See the [library layout](content/library-layout.md) for batch
paths and the [Start plan](content/level-start-reader-plan.md) for why the same
phrase recurs across different pictures.

In the Japanese series, Level Start and Levels 0–1 display reviewed Modified Hepburn
romaji below the Japanese units during the guided pass and vocabulary review.
The Start layout preserves the entire illustration above the text. Verify the
pronunciation aids in prepared and decoded frames before accepting a new compilation.
Before encoding, compare each speech engine query with the reviewed phonetic
reading in both story passes and vocabulary. In Japanese, explicitly verify
particle readings (は, へ, を), lexical は and counters. Correct mismatches and
retain the corrected query and audio checksums. Use the [narration audit script](../scripts/audit_narration_moras.py)
with the prepared compilation-inputs directory and the inclusive book range. Adapt these checks to the
target language when reusing the workflow.
In the Japanese production profile, the `ことば` / `kotoba` vocabulary introduction
lasts two seconds. Verify the cue duration when assembling a compilation.

After a compilation's YouTube video, both caption tracks and thumbnail are verified and its current
book sources, compilation records and full-size illustration archives are confirmed on GitHub,
Vincent's local workflow runs [retire_completed_media.py](../scripts/retire_completed_media.py)
with `--apply`. It deletes the completed package's local video, per-book image and audio files,
rendered panels and eligible staging ZIP copies. The default mode reports candidates without
removing files. Retain canonical Git content, subtitles, thumbnails, chapters and checksum records.
If a later correction needs an illustration, retrieve the exact full-size WebP master from the
archive URL and SHA-256 in the book's `images/illustrations.json`; regenerate narration from the
reviewed source and retained speech-query records.

## Write and review one pilot

1. **Define the first level.** Record the target locale, learner age and prior
   knowledge, the translation locale if any, and which words or grammar the
   learner may already know. Give the agent a short word list and one familiar
   interaction, such as greeting someone, choosing food, or asking a price.
2. **Plan the scenes before writing.** Pick one useful phrase and repeat it as
   the situation changes. For example, Spanish learners can use *¿Cuánto
   cuesta?* with different items at a stall. Show the item and the seller's
   response so the learner can infer what the question does. End with a scene
   that lets the learner recognize when to use the phrase again.
3. **Write the canonical book.** Give the book, scenes, speakers and lines
   stable IDs. Store the spoken form, displayed form, optional pronunciation
   cues, scene image references, translations and vocabulary in the book's
   sole editable source. Keep character details and visual cues alongside scene
   briefs. Use the original [book schema](../schemas/book.schema.json) to see
   the relationships and constraints. This repository delegates each first
   draft to a subagent and has the coordinating agent review it before it
   becomes canonical.
4. **Review before generating media.** Have a fluent reviewer check naturalness,
   register, pronunciation, translation and whether the picture supports the
   spoken line. Mark unfamiliar words that the scene intentionally teaches.
   Repetition should give the learner several chances to understand the same
   expression. A short sentence alone is a poor measure of difficulty.
5. **Generate the reading pack.** Validate the source, then export the script,
   speech input, vocabulary, storyboard and translation from it. For the
   Japanese CLI, use `jgr validate <book-directory>` and
   `jgr export <book-directory>`. Re-run the export with the batch drift
   check after editing the source. For another language, implement and test
   the equivalent validation and export path first.

## Adapt the parts that depend on language

| Area | Starting point in this repo | What the agent adapts |
| --- | --- | --- |
| Curriculum and progression | [Level profiles](../config/levels/), [lexicon](../config/lexicon/), [grammar](../config/grammar/) | Define expectations and counting units for the new learners. Use suitable word frequency, segmentation, and grammar resources. Keep a small allowed set for the first book. |
| Source and exports | [models.py](../src/jgr/models.py), [alignment.py](../src/jgr/alignment.py), [export.py](../src/jgr/export.py) | Replace Japanese and Traditional Chinese field and filename assumptions with explicit locale choices in the new workflow. Preserve source IDs and the relationship between spoken and displayed text. Existing schema-v3 Japanese books require the current alignment fields. |
| Validation | [validation.py](../src/jgr/validation.py), [levels.py](../src/jgr/levels.py) | Replace Sudachi tokenization, Japanese character counts and romaji checks with language-appropriate rules. Test punctuation, inflection and out-of-level words in a small fixture. |
| Narration | [nemo.py](../src/jgr/nemo.py), [voice cast](../config/voice-cast.yaml), [media_pipeline.py](../src/jgr/media_pipeline.py) | Choose a voice with the right accent and distribution rights. Use a speech provider for the target locale and keep speaker roles, auditable per-line audio and actual durations. The media build here expects VOICEVOX Nemo. |
| Text and captions | [text_render.py](../src/jgr/text_render.py), [timeline.py](../src/jgr/timeline.py), [subtitles.py](../src/jgr/subtitles.py) | Choose a licensed font and test glyph coverage, line wrapping, shaping and reading direction. Use locale-specific track labels. Reuse timed cues and SRT checks. Add reading aids only when they help the learners. |
| Publishing | [manifest.py](../src/jgr/manifest.py), [media QA](../src/jgr/media_qa.py), [YouTube uploader](../src/jgr/youtube_upload.py) | Keep checksummed manifests and verified receipts. Replace the fixed channel configuration and production credits with yours before any remote upload. |

Keep the first port small. An agent should get one non-Japanese book through
validation and export, add a regression test for it, and re-run the Japanese
baseline. Then it can adapt sound and rendering, test one scene, and build the
first complete preview. The project does not currently switch languages through
a CLI flag.

## Build, verify and release

- Put image and audio inputs in a durable media folder. Keep their relative
  paths, origins and hashes in the manifest. The clone includes compact
  per-scene illustrations under each available book's `images/` directory.
  The per-book `images/illustrations.json` links checksummed archives containing the
  original-size registered WebP masters. Audio and video are supplied separately.
  To reuse or publish the illustration layout, follow the
  [library layout](content/library-layout.md#合輯課程與媒體) and
  [illustration preparation script](../scripts/publish_book_illustrations.py).
- Time the preview from the actual spoken audio. A useful beginner format is
  a guided reading pass, a second listening pass with illustrations, and a
  short vocabulary review. Rendering a Japanese example requires FFmpeg,
  VOICEVOX Nemo and the checked scene images. See the
  [media build walkthrough](../README.md#operator-commands) for flags.
- Open the preview, listen to the full audio, check that the illustrations
  match the dialogue, and inspect caption and chapter timings. Confirm script
  consistency, legibility, clip boundaries and media rights. Keep a new
  version when an approved input or artifact changes.
- Apply the [living illustration review checklist](visual/illustration-review-checklist.md)
  to each full-resolution illustration and its rendered frames. Check anatomy, body placement,
  occlusion, object placement and function, and visual continuity. When a new type of defect
  is discovered, add its acceptance criteria and an example to the checklist during that
  review and recheck the relevant scenes.
- For a series, make the first few readers before expanding the curriculum.
  Track repeated phrases and known vocabulary across books. If you make
  compilations, group books by theme and measured duration. This project
  targets 15–25 minutes per compilation.
- Publish only after the owner approves the exact assets, visibility and
  destination. Verify the remote upload, subtitle tracks and thumbnail, and
  keep the receipt so a retry does not create a duplicate.

The handoff for your first book is complete when another person can find
its source, reproduce the exports, inspect the media if requested, and see
which checks passed or still need human review. Keep this repository's
[MIT notice](../LICENSE) with reused material and check the
[third-party notices](../THIRD_PARTY_NOTICES.md) for separately licensed inputs.
