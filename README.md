# Japanese Graded Readers

This private pilot builds an original, reproducible Japanese graded-reader audiobook library.
The first production unit is `batch-0001`: ten adult-friendly Level 0A books designed for complete
beginners. The longer program is designed to grow toward thousands of original graded readers and
eventually bridge books and short novels.

Current status: the production foundation for `batch-0001` is being built. Generated media remains
external and unpublished until its content, audio, video, privacy, and remote read-back gates pass.

## Canonical and generated files

Each book's `book.yaml` is the only hand-edited source for displayed Japanese, spoken Japanese,
Traditional Chinese translation, scene briefs, and image prompts. These files are deterministic
exports and must not be edited independently:

- `script.ja.md`
- `narration.ja.txt`
- `translation.zh-TW.md`
- `storyboard.yaml`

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
caffeinate -i -m uv run jgr schema check
git diff --check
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
