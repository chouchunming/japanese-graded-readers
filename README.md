# Japanese Graded Readers

This private pilot builds an original, reproducible Japanese graded-reader audiobook library.
The first production unit is `batch-0001`: ten adult-friendly Level 0A books designed for complete
beginners. The longer program is designed to grow toward thousands of original graded readers and
eventually bridge books and short novels.

Current status: all ten `batch-0001` books use canonical schema 2 content, and the reproducible v4
media builder is implemented. Live v4 media has not yet been generated or published; generated media
remains external and unpublished until its content, audio, video, privacy, and remote read-back gates
pass.

## v4 beginner learning flow

The active Level 0A–1D learning contract uses reviewed Modified Hepburn romaji in the guided story
and vocabulary cards. Level 2 and above omit romaji by default. Every v4 video follows this order:

1. 3-second cover with level, book number, Japanese title, and the main illustration.
2. Guided full story at `speedScale: 0.88`, with illustration, Japanese, ruby, romaji, and
   sentence-level highlighting.
3. 2-second `もういちど　ききましょう` transition.
4. Image-only full-story listening pass at `speedScale: 0.96`; no embedded Japanese, ruby, romaji,
   or Traditional Chinese appears on these frames.
5. A 7-second `ことば` / `kotoba` introduction followed by four to six 7-second vocabulary
   cards (five by default). Each card uses approximately 58% illustration and 42% text panel. The
   prompt shows progress, Japanese, reading, and romaji and plays the word once; Traditional Chinese
   appears only after that audio ends plus at least 2 seconds, then the same word plays again.
6. 5-second credit with exactly:

   ```text
   企画・制作：Vincent Chou／Japanese Graded Readers
   音声：VOICEVOX Nemo
   ```

Japanese and Traditional Chinese SRT files remain optional external subtitle tracks for both story
passes. The listening pass is “image-only” only with respect to embedded video text.

## Canonical and generated files

Each book's `book.yaml` is the only hand-edited source for displayed Japanese, spoken Japanese,
reviewed romaji, vocabulary, Traditional Chinese translation, scene briefs, and image prompts.
These files are deterministic exports and must not be edited independently:

- `script.ja.md`
- `narration.ja.txt`
- `translation.zh-TW.md`
- `storyboard.yaml`
- `vocabulary.md`

JSON schemas, the Level 0A profile, the project-owned 350-lemma lexicon, and grammar guidance are
tracked in Git. Generated images, WAV audio, and MP4 video live in the external durable artifact
store and are referenced by logical name, relative URI, and SHA-256. Credentials, tokens, engine
binaries, and large media must never be committed.

## Local setup and quality gates

Python 3.12 and [uv](https://docs.astral.sh/uv/) are required. On macOS, keep every computation as
a direct child of `caffeinate`:

```bash
caffeinate -i -m uv sync --frozen --dev
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run pytest --cov=jgr --cov-report=term-missing
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --check --json
caffeinate -i -m git diff --check
```

## Operator commands

All commands accept explicit repository or artifact boundaries where relevant and support stable
JSON output for automation.

```bash
uv run jgr validate books/level-0a/batch-0001/0001-example --json
uv run jgr export books/level-0a/batch-0001/0001-example --json
uv run jgr batch validate books/level-0a/batch-0001 --json
uv run jgr batch export books/level-0a/batch-0001 --check --json
uv run jgr schema check --json
uv run jgr manifest show path/to/build-manifest.json --json
```

With the pinned Nemo engine available, build one canonical v4 book and emit stable JSON with:

```bash
caffeinate -i -m uv run jgr media build \
  books/level-0a/batch-0001/0001-asa-desu \
  --artifact-root /absolute/path/to/batch-0001-artifacts \
  --artifact-version v4 \
  --base-url http://127.0.0.1:50121 \
  --project-root /absolute/path/to/japanese-graded-readers \
  --json
```

The media command accepts only `v4`. It writes versioned audio, frames, subtitles, thumbnail,
preview, final video, QA report, and `manifest-v4.json`; it never replaces the legacy `manifest.json`
or existing v3 media. An existing destination with identical bytes is reused, while a different
SHA-256 is a hard collision and the v4 manifest is withheld.

## Build states

| State | Meaning |
| --- | --- |
| `draft` | Canonical content is still being written. |
| `content_validated` | Automated content checks passed; human naturalness review is recorded. |
| `storyboard_ready` | Every scene brief, prompt, image path, and continuity note is reviewed. |
| `assets_ready` | Required external images and related hashes are registered. |
| `audio_qc_passed` | VOICEVOX output passed pronunciation, pacing, and role checks. |
| `preview_rendered` | A complete preview video exists for review. |
| `final_qc_passed` | Final audio/video/subtitle and rights checks passed. |
| `github_recorded` | The private GitHub checkpoint and metadata were read back successfully. |
| `youtube_unlisted` | YouTube confirmed the uploaded item is unlisted by remote read-back. |

State transitions are sequential and evidence-backed. A changed canonical input invalidates every
dependent downstream state. GitHub must remain private, and YouTube must remain unlisted unless the
owner explicitly authorizes a visibility change. If either setting cannot be confirmed from the
remote service, publication fails closed.
