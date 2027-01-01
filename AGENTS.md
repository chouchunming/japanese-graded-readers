# Repository working agreement

Use the [graded-reader handoff](docs/handoff.md) when starting a new series or adapting the workflow
to another language.

## Power protection on macOS

- Run every test, evaluation, build, schema export, lock, lint, typecheck, render, or other task
  computation that idle sleep could interrupt as a direct child of
  `caffeinate -i -m <command> ...`.
- Keep one explicitly tracked `caffeinate -i` assertion alive for a long orchestration and stop it
  immediately when that orchestration completes, pauses, or is abandoned.
- Never change persistent sleep settings with `pmset`.

## Durable Git checkpoints

- Keep the canonical clone and Git object database on durable, non-temporary storage.
- Commit independently reviewable units only after their scoped verification.
- Work directly on `main` and push authorized updates directly to `origin/main`. Do not create
  task branches or backup branches for this repository.
- At interruption boundaries, push verified commits to `origin/main` when authorized. If a push is
  unavailable or unauthorized, create and verify a Git bundle on durable storage before handing off.
- Before removing a worktree, confirm its commit is reachable from the durable clone and either
  `origin/main` or a verified durable bundle.

## Privacy and artifacts

- Never commit MP4, WAV, OAuth tokens, client secrets, engine binaries, or uncompressed source
  imagery. Record external assets by stable logical name, relative URI, and SHA-256.
- Publish each book's checked illustrations alongside its manuscript in `images/` as compact
  WebP files. Preserve the exact full-size registered WebP masters in the
  `illustration-masters-v1` GitHub release, with per-book `images/illustrations.json` linking the archive and
  recording both checksums. Follow the [library layout](docs/content/library-layout.md).
- The public GitHub repository is licensed under MIT. Verify the repository and its visibility
  before pushing owner-authorized changes, and get explicit authorization before changing visibility.
- YouTube uploads use unlisted visibility unless the owner explicitly authorizes another setting.
  Verify the target channel and the authorized visibility by remote read-back.
- The owner authorizes immediate public release of the first 20 compilations (approximately 100 books)
  of each newly launched difficulty. Record the exact launch groups and include the videos in the
  difficulty's public playlist. Subsequent compilations follow the Taiwan publication calendar.
- When the YouTube daily quota stops the requested uploads, keep the remaining videos, captions,
  and thumbnails on the upload schedule and begin the next requested production batch immediately.
- After a compilation's YouTube video, both caption tracks and thumbnail have been verified, and
  its current books, compilation records and full-size illustration archives are confirmed on GitHub
  `main`, automatically retire its local MP4, book-specific source and rendered images, audio files
  and superseded media caches. Run `scripts/retire_completed_media.py --apply` after each upload run
  and after a GitHub backup completes for an already uploaded group. Preserve tracked book previews,
  subtitles, thumbnails, chapter files, source and query records, and retirement receipts. Defer
  any unverified, changed, or review-held package. Do not wait for the scheduled public release.
- Preserve unrelated user changes. Never overwrite a different-hash artifact or use destructive
  Git commands to clear work that is not yours.

## Book authoring

- Delegate the first full draft of every new book to a subagent, including every book in a batch.
- The coordinating agent assigns the book and reviews the subagent's draft against the curriculum
  and book validator before promoting it to canonical content.
- Keep working drafts in `output/authoring/`. Store each reviewed manuscript and its exports under
  `books/level-*/batch-####/####-<slug>/` using the global IDs in the [library layout](docs/content/library-layout.md).
- Level Start uses `books/level-start/batch-s####/S####-<slug>/` and the visual repetition pattern
  in the [Level Start plan](docs/content/level-start-reader-plan.md).
- Level Start and Levels 0A–1D require reviewed Modified Hepburn romaji in the guided story
  and vocabulary cards. Keep the entire picture visible in Level Start guided frames, with
  romaji aligned below Japanese. Check the actual prepared and decoded frames before accepting
  any new Level Start compilation, including resumed production. Reuse only guided frames
  that satisfy this requirement.
- Compare repeated target words in story spans with their vocabulary readings and romaji in context.
  Keep the same reading for the same meaning and review genuine alternate readings separately.
- After adding or updating books, export the affected batch and regenerate `books/README.md` and
  the numbered indexes with `uv run python scripts/update_book_index.py`.

## Release gates

- Canonical content lives in `book.yaml`; derived scripts, narration, subtitles, and manifests are
  generated by `jgr` commands and must pass drift checks.
- Apply the [living illustration review checklist](docs/visual/illustration-review-checklist.md)
  to every full-resolution scene in all levels before approving images for rendering, then check
  every form of the illustration used in rendered frames. Check limb counts, body placement and
  occlusion, and the physical placement and function of objects such as parking wheel stops.
  During each review, add any newly encountered defect category and acceptance criteria to the
  checklist, then recheck relevant scenes in the current batch. Give delegated reviewers the
  checklist explicitly, collect their per-scene check results, and communicate additions to all
  reviewers still working on the batch. Correct failures before approval.
- Before encoding a compilation, compare the actual VOICEVOX Nemo query moras for every guided,
  listening, and vocabulary clip with the reviewed reading and romaji. Check grammatical は (wa),
  へ (e), and を (o), lexical は (ha), and counters such as 冊 (satsu). Review normalization of
  long vowels and equivalent kana pronunciations, correct actual mismatches, and retain the revised
  query and WAV checksums. Recheck corrected clips before rendering.
- Keep compilation captions, chapter files, and verification records under
  `compilations/<collection-start>-<collection-end>/<episode-start>-<episode-end>/`.
- The `ことば` / `kotoba` vocabulary introduction must last exactly two seconds per book,
  as specified in `config/video.yaml`. Check the new compilation's cue durations and replan
  older prepared timelines in a fresh production workspace before using them in future videos.
- Before a code checkpoint, run locked install where relevant, Ruff, mypy, pytest, schema drift
  checks, and `git diff --check`, each under the macOS power-protection rule above.
- Audio, video, GitHub, and YouTube state advances require the evidence required by the manifest;
  a missing quality gate is a stop condition, not an implied pass.
