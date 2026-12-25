# Japanese Graded Readers

This project builds an original, reproducible Japanese graded-reader audiobook library. It started
with ten Level 0A books for adult beginners in `batch-0001`. The library also includes Level Start
and Level 0B books, plus travel and skiing specials.

To build your own series, give your AI agent the [graded-reader handoff](docs/handoff.md). It covers
the first book, the review and production process, and what to adapt for another language.

## Library

- [讀本總目錄](books/README.md) links to the Japanese text, Traditional Chinese translation,
  vocabulary, and original YAML for every book.
- [插圖備份狀態](books/illustrations-status.md) records the illustration coverage and links to
  the original-size WebP archive collection. Each book's `images/` directory contains the
  available browsing-size illustrations and their checksum records.
- [插圖審查 Checklist](docs/visual/illustration-review-checklist.md) and
  [影片修正待辦](reports/visual-corrections/README.md) record the visual review requirements and
  outstanding video revisions.
- [合輯總目錄](compilations/README.md) links to subtitles, chapter times, and verification records.
- [各級資料路徑](docs/content/library-layout.md) describes the layout and planned book ranges for Levels 0–4.

The production catalog records the accepted media states for books `0001`–`0030`. Accepted
manifests record media provenance, and local YouTube bundles use `output/youtube/`. The disclosure
policy identifies the work as a Japanese self-study project and invites viewers to report errors.

## Curriculum plans

The current library contains Level 0A and 0B books. The Level 1–4 documents describe planned content.

- [Level Start 讀本規劃（100 種場景）](docs/content/level-start-reader-plan.md)
- [仙台旅遊與藏王滑雪日文特輯](docs/content/sendai-zao-specials-plan.md)
- [Level 0–4 curriculum framework: 6,400 core books](docs/content/level-0-to-4-curriculum-framework.md)
- [Level 0 long-term plan: 1,200 books](docs/content/level-0-1200-book-plan.md)
- [Level 0 master catalog: books 0001–1200](curriculum/level-0/generated/level-0-master.md)
- [Level 0 detailed batches: books 0021–0120](curriculum/level-0/batches/)
- [Level 1 long-term plan: 2,000 books](docs/content/level-1-2000-book-plan.md)
- [Level 2 long-term plan: 1,600 books](docs/content/level-2-1600-book-plan.md)
- [Level 3 long-term plan: 1,000 books](docs/content/level-3-1000-book-plan.md)
- [Level 4 long-term plan: 600 books](docs/content/level-4-600-book-plan.md)
- [Curriculum recalibration implementation plan](docs/superpowers/plans/2026-12-08-level-0-to-4-curriculum-recalibration.md)

## Beginner learning flow

The beginner contract includes Level Start and Levels 0–1. Use reviewed Modified Hepburn romaji
in the guided story and vocabulary cards. Level Start guided frames retain the full illustration
above the aligned text. Level 2 and above omit romaji by default. Each book segment follows this order:

1. 3-second cover with level, book number, Japanese title, and the main illustration.
2. Guided full story at `speedScale: 0.88`, with illustration and aligned units whose Japanese,
   furigana, and romaji occupy three centred rows; the current spoken units are highlighted.
3. 2-second `もういちど　ききましょう` transition.
4. Image-only full-story listening pass at `speedScale: 0.96`; no embedded Japanese, ruby, romaji,
   or Traditional Chinese appears on these frames.
5. A 2-second `ことば` / `kotoba` introduction followed by four to six 7-second vocabulary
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
tracked in Git. Original-size images, WAV audio, and MP4 video live in the external durable
artifact store and are referenced by logical name, relative URI, and SHA-256. Published browsing
images and checksum records are tracked beside each reader, and the original-size WebP files
are backed up in GitHub Releases. Credentials, tokens, engine binaries, and large media must
never be committed.

Upload-ready copies are assembled under `output/youtube/` from accepted manifests and tracked
`title.txt` and `description.txt` sources. These bundles are local deliverables ignored by Git.
The owner must review the final video and bundle before a public upload.

## YouTube upload automation

Install the optional official Google client libraries once:

```bash
caffeinate -i -m uv sync --frozen --dev --extra youtube
```

Always run a local validation first. Dry-run is the default and performs no OAuth login or remote
mutation:

```bash
caffeinate -i -m uv run python scripts/upload_youtube.py \
  output/youtube/batch-0001/0004-coffee-o-kudasai/v8 \
  --client-secrets /path/to/oauth-client-directory
```

After reviewing the printed plan, explicitly choose the visibility to upload or resume the same
bundle. This example reflects the owner-authorized public visibility and leaves subscriber
notifications disabled:

```bash
caffeinate -i -m uv run --extra youtube python scripts/upload_youtube.py \
  output/youtube/batch-0001/0004-coffee-o-kudasai/v8 \
  --client-secrets /path/to/oauth-client-directory \
  --execute \
  --privacy-status public
```

The first execution opens Google's Desktop OAuth consent flow. Its refresh token is stored outside
the repository with owner-only permissions. A bundle-specific, ignored receipt records the video,
thumbnail, and caption IDs so an interrupted command resumes instead of routinely creating a
second video. Every run checks the bundle checksums and authenticated channel before mutation; a
completed run also reads back the title, description, visibility, channel, category, audience
setting, thumbnail presence, and `ja` plus `zh-TW` caption tracks. Never commit the OAuth JSON,
token, receipts, or generated upload bundles.

The destination channel is fixed in code and cannot be overridden from the command line. A
per-bundle owner-only lock serializes concurrent invocations. Before creating a video, the command
writes a durable in-progress claim; if the process loses the remote response before it can record a
video ID, later runs stop and require checking YouTube Studio before that claim is removed. This
fail-closed case avoids silently creating a duplicate when the prior remote result is uncertain.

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
caffeinate -i -m uv run jgr batch export books --check
caffeinate -i -m uv run python scripts/update_book_index.py --check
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

With the pinned Nemo engine available, build book `0003` in its immutable v8 namespace from the
repository root and emit stable JSON with the following command. Repeating it against the completed
v8 artifact set performs a verified idempotent reuse and does not create a new revision.

```bash
caffeinate -i -m uv run jgr media build \
  books/level-0a/batch-0001/0003-eki-de \
  --artifact-root /absolute/path/to/batch-0001-artifacts \
  --artifact-version v8 \
  --base-url http://127.0.0.1:50121 \
  --project-root . \
  --json
```

The media command accepts immutable `v4` through `v9` revisions. Book `0001` uses accepted v7
media and books `0002`–`0010` use accepted v8 media. A v9 correction supersedes an accepted v8
manifest when present and otherwise falls back to an accepted v7 manifest. It
writes versioned source and normalized audio with linked query provenance, frames, subtitles,
thumbnail, preview, final video, QA report, and `manifest-<version>.json`; it never replaces
`manifest.json` or an earlier revision. An identical completed build reuses its verified manifest
and outputs without calling Nemo. Any different SHA-256 at an immutable destination is a hard
collision and the new manifest is withheld. YouTube bundle assembly accepts final-QC-passed v7
through v9 media. Local correction builds and bundle assembly do not advance catalog or YouTube
state.

## Build states

| State | Meaning |
| --- | --- |
| `draft` | Canonical content is still being written. |
| `content_validated` | Automated content and format checks passed; outstanding human-review requirements are recorded. |
| `storyboard_ready` | Every scene brief, prompt, image path, and continuity note is reviewed. |
| `assets_ready` | Required external images and related hashes are registered. |
| `audio_qc_passed` | VOICEVOX technical audio, pacing, role, and provenance checks passed; pronunciation correctness is not implied. |
| `preview_rendered` | A complete preview video exists for review. |
| `final_qc_passed` | Final audio/video/subtitle and rights checks passed. |
| `github_recorded` | The GitHub checkpoint and metadata were read back successfully. |
| `youtube_unlisted` | YouTube confirmed the uploaded item is unlisted by remote read-back. |
| `youtube_public` | YouTube confirmed the uploaded item is public by remote read-back. |

State transitions are sequential and evidence-backed through `github_recorded`, then branch to
either `youtube_unlisted` or `youtube_public` according to the owner-authorized visibility. A
changed canonical input invalidates every dependent downstream state. Verify the authorized GitHub
repository and the selected YouTube state by remote read-back before recording publication.

## License

The repository's original code and materials are available under the [MIT License](LICENSE),
copyright 2026 Vincent Chou. Bundled third-party materials and external tools follow the terms
listed in [Third-party notices](THIRD_PARTY_NOTICES.md).
