# Private GitHub and Unlisted YouTube Publishing Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 將十本 QA 通過的來源可靠推送到私人 GitHub，並把十支影片、繁中字幕、縮圖和播放清單以 YouTube 不公開狀態發布後回寫 catalog。

**Architecture:** GitHub 是文字來源、程式、設定與 manifest 的權威版本庫；YouTube Publisher 以 Desktop OAuth、resumable uploads 和 write-ahead intent journal 執行外部發布。每次 mutation 後以 YouTube Data API 讀回 privacy、影片 ID、字幕、縮圖與 playlist membership，只有讀回成功才進入 `youtube_unlisted`。

**Tech Stack:** Git/GitHub CLI、GitHub Actions、YouTube Data API v3、Google OAuth 2.0 Desktop flow、google-api-python-client、google-auth-oauthlib、pytest mocks。

## Global Constraints

- 前置條件：十本 manifest 都是 `final_qc_passed`，十支 MP4、十張縮圖和十個 `zh-TW.srt` 通過 aggregate QA。
- GitHub repository 必須保持 `PRIVATE`；Git history 不得出現 OAuth client secret、refresh token、Google project credential、本機絕對素材路徑或大型媒體。
- YouTube 影片和播放清單 privacy 固定 `unlisted`；CLI 不提供 `public` 值，publisher 遇到非 `unlisted` 設定直接拒絕。
- 先上傳書 0001 並讀回、由使用者確認觀看體驗，再上傳其餘九本；不得一次發出十個未驗證 mutation。
- OAuth 使用 `https://www.googleapis.com/auth/youtube.force-ssl`，因上傳字幕、縮圖與 playlist mutation 需要超過 upload-only scope；授權前向使用者顯示此範圍。
- OAuth client file 固定為 `/Users/vincent/Library/Application Support/japanese-graded-readers/client_secret.json`，token 固定為同目錄 `youtube-token.json`，權限 `0600`；兩者永不複製進 repository 或日誌。
- 授權後先讀回 channel ID、channel title 和 uploads playlist，向使用者確認是正確頻道；未確認不得上傳。
- 每支影片 description 包含唯一 `JGR-ID: batch-0001/<book-id>`；在未知上傳結果時，先由 uploads playlist reconciliation 找回，不盲目重傳。
- 第一批只上傳繁中字幕；日文 SRT 保留在 GitHub。這把 caption insert 控制在 10 次，為失敗重試保留 quota 餘裕。
- 影片 category 固定 `27`（Education），made-for-kids 固定 false；內容適合一般學習者不等於兒童導向。
- 不開營利、不投放廣告、不改頻道整體設定、不公開影片、不刪除既有影片或播放清單。
- 所有 OAuth 檢查、API 測試、upload、字幕／縮圖／playlist mutation、GitHub validation 在 macOS 上以 `caffeinate -i -m` 直接包住；upload 期間另維持 tracked orchestration assertion。
- 每個可審查單位完成後 commit 並 push private remote；最後用 `verification-before-completion` 技能執行完成關卡。

## File Map

- `src/jgr/youtube_auth.py` — credential path checks, Desktop OAuth, token refresh and channel identity.
- `src/jgr/youtube.py` — typed adapter for videos, thumbnails, captions, playlists and read-back.
- `src/jgr/publishing.py` — metadata construction, intent journal, reconciliation and state transitions.
- `tests/test_youtube_auth.py`, `tests/test_youtube.py`, `tests/test_publishing.py` — no-network unit tests.
- `config/youtube.yaml` — fixed privacy/category/title/description/playlist template; no channel ID or credentials.
- `reports/batch-0001/publish-preflight.json` — non-secret account/quota/readiness results.
- `reports/batch-0001/youtube-publish.json` — video IDs, URLs, caption IDs, playlist ID, privacy and read-back timestamps.
- External `publish-intents/<book-id>.json` — write-ahead upload journal, stored with media artifacts, not Git.
- `catalog/books.yaml`, ten `manifest.json` files — final IDs and `youtube_unlisted` state.

Official implementation references:

- [YouTube Python upload guide](https://developers.google.com/youtube/data/guides/uploading_a_video)
- [Current quota calculator](https://developers.google.com/youtube/data/determine_quota_cost)
- [Caption insert](https://developers.google.com/youtube/data/reference/rest/v3/captions/insert)
- [Playlist item insert](https://developers.google.com/youtube/data/reference/rest/v3/playlistItems/insert)

---

### Task 1: Freeze and record the GitHub release candidate

**Files:**
- Modify: ten manifests, `catalog/books.yaml`, `README.md`
- Create: `reports/batch-0001/github-release-candidate.json`

**Interfaces:**
- Produces: immutable source commit SHA for every YouTube description and manifest

- [ ] **Step 1: Re-run the complete local release gate**

Run all locked tests, Ruff, mypy, schema drift, batch validation, export drift and aggregate media QA under `caffeinate -i -m`. Confirm exactly 10 `final_qc_passed` manifests and no unstaged generated media or credentials. Expected: zero failures/warnings requiring correction.

- [ ] **Step 2: Verify private remote and clean secret history**

Run:

```bash
gh repo view chouchunming/japanese-graded-readers --json visibility,url,defaultBranchRef
git status --short
git ls-files | rg '(^|/)(client_secret.*\.json|youtube-token\.json|token\.json)$'
git grep -n -E 'gho_[A-Za-z0-9]{20,}|ya29\.[A-Za-z0-9._-]{20,}' -- . ':!uv.lock'
```

Expected: `PRIVATE`, expected remote URL, only intended source changes, no tracked credential filenames, and no token-pattern matches. Do not print credential file contents.

- [ ] **Step 3: Record source and media hashes**

Create a release-candidate report containing Git commit SHA, config hashes, ten manifest hashes, ten MP4 hashes, ten thumbnail hashes, ten zh-TW SRT hashes, VOICEVOX image digest and terms check date. No absolute path or credential data.

- [ ] **Step 4: Advance to `github_recorded` and push**

Advance all ten manifests only after the report exists, commit `release: record level 0a batch 0001 candidate`, and push `work/batch-0001`. Verify private CI at that SHA. Merge or fast-forward into `main` only after using the `finishing-a-development-branch` skill and selecting a non-destructive integration route; push `main` and record the final source SHA.

### Task 2: Implement OAuth and YouTube adapters with no-network tests

**Files:**
- Modify: `pyproject.toml`, `uv.lock`
- Create: `src/jgr/youtube_auth.py`, `src/jgr/youtube.py`
- Create: `tests/test_youtube_auth.py`, `tests/test_youtube.py`

**Interfaces:**
- Produces: `authorize_youtube(client_file, token_file) -> Credentials`, `channel_identity(service) -> ChannelIdentity`, `YouTubeClient` typed operations

- [ ] **Step 1: Add dependencies and write failing auth tests**

Add `google-api-python-client`, `google-auth-oauthlib`, and `google-auth-httplib2`. Tests must reject missing file, group/world-readable credential files, OAuth client type other than `installed`, missing refresh token after flow, and token scope not equal to the approved `youtube.force-ssl` scope. Mock browser/OAuth calls.

- [ ] **Step 2: Implement secure Desktop OAuth storage**

Require exact application-support paths and `0600` mode. First run uses `InstalledAppFlow.run_local_server(host="127.0.0.1", port=0, open_browser=True)`; refresh valid tokens without repeating consent. Serialize token atomically with mode `0600`; log only expiry and scopes, never token values.

- [ ] **Step 3: Write and implement YouTube adapter tests**

Mock the generated service and cover:

```python
upload_video(media_path, metadata, resumable=True) -> VideoRecord
set_thumbnail(video_id, jpg_path) -> None
insert_caption(video_id, language="zh-TW", srt_path=...) -> CaptionRecord
create_playlist(title, privacy="unlisted") -> PlaylistRecord
add_to_playlist(playlist_id, video_id, position) -> PlaylistItemRecord
get_video(video_id) -> VideoRecord
list_uploads(channel_uploads_playlist) -> list[VideoRecord]
```

Retry only network errors and 500/502/503/504 with bounded exponential backoff plus jitter. Treat 4xx as terminal except resumable-session continuation. Never call delete.

- [ ] **Step 4: Implement channel identity preflight**

Read `channels.list(mine=True, part="id,snippet,contentDetails")`; require exactly one active channel identity and uploads playlist. Return ID/title for user confirmation but never persist account email.

- [ ] **Step 5: Verify and checkpoint**

Run all no-network tests and full quality gate. Commit `feat: add secure youtube publishing client` and push private remote.

### Task 3: Implement fail-closed metadata, intents and reconciliation

**Files:**
- Create: `src/jgr/publishing.py`, `tests/test_publishing.py`, `config/youtube.yaml`
- Modify: `src/jgr/cli.py`

**Interfaces:**
- Produces: `build_metadata(book, source_sha)`, `write_intent`, `reconcile_intent`, `publish_book`, `verify_remote_book`

- [ ] **Step 1: Write privacy and metadata tests first**

Tests must prove every payload uses `privacyStatus=unlisted`, `categoryId=27`, `selfDeclaredMadeForKids=false`, exact book ID marker, VOICEVOX credit, source SHA and no local path. Any config containing `public` or `private` fails validation rather than silently changing it.

- [ ] **Step 2: Add exact publishing templates**

Create:

```yaml
privacy_status: unlisted
category_id: "27"
made_for_kids: false
playlist:
  title: "日文分級讀本 Level 0A｜Japanese Graded Readers"
  description: "零基礎成人日文大量閱讀試作系列。"
  privacy_status: unlisted
video_title: "[日文分級讀本 0A-{number:02d}] {title}｜Japanese Graded Reader"
```

Description must explain the two passes, say Traditional Chinese subtitles are optional, identify the work as original, include `音声：VOICEVOX Nemo`, `JGR-ID`, short source commit SHA, and the unlisted pilot status. Do not expose a private repository URL. Tags remain concise and do not imply Tadoku affiliation.

- [ ] **Step 3: Implement write-ahead intents**

Before `videos.insert`, atomically write an external intent with book ID, MP4 hash, metadata hash, start time and status `started`. On response, add video ID and status `video_created`; after thumbnail/caption/read-back, status `verified`. Never store OAuth data.

- [ ] **Step 4: Implement ambiguous-result reconciliation**

If an intent is `started` without video ID, list recent items from the authenticated channel's uploads playlist, fetch descriptions and find exact `JGR-ID` plus source/media hash marker. Exactly one match resumes; zero matches permits a new upload only after the resumable session is proven invalid; multiple matches stop for human review. Tests cover all three outcomes.

- [ ] **Step 5: Add dry-run CLI and checkpoint**

`jgr youtube plan --batch batch-0001 --json` outputs ten planned titles, privacy, media hashes, caption paths and playlist position without OAuth or mutation. Run it and inspect all entries. Commit `feat: add idempotent youtube publish planning` and push.

### Task 4: Authorize and confirm the exact YouTube channel

**Files:**
- Create: `reports/batch-0001/publish-preflight.json`
- External secure files only: OAuth client and token paths

**Interfaces:**
- Produces: user-confirmed `ChannelIdentity` and verified API readiness; no video mutation

- [ ] **Step 1: Check for a valid Desktop OAuth client without reading secrets aloud**

Verify the exact client file exists, is regular, mode `0600`, parses as an `installed` OAuth client, and references Google's official auth/token endpoints. If absent, stop and ask the user to create a Google Cloud project, enable YouTube Data API v3, create a Desktop app OAuth client, download it to the exact path and set mode `0600`. Do not invent credentials or upload before this gate.

- [ ] **Step 2: Explain and obtain OAuth consent**

Tell the user the app will receive `youtube.force-ssl` because it must upload videos, captions, thumbnails and manage one playlist; it will not delete content or alter channel settings. Run the local browser OAuth flow only after confirmation.

- [ ] **Step 3: Read and present channel identity**

Call the channel preflight and show channel title plus public channel URL/ID. Ask the user to confirm this exact channel. If the user declines or multiple brand channels make identity unclear, stop without upload and remove no credentials automatically.

- [ ] **Step 4: Check current quota and remote collisions**

Confirm the Google Cloud project has capacity for 10 `videos.insert` calls and at least 7,000 general units, leaving headroom above the planned 4,000 caption + 500 thumbnail + 550 playlist writes, read-backs and bounded retries. Search the uploads playlist for all ten `JGR-ID` markers and the playlist title; record zero/existing matches without changing them.

- [ ] **Step 5: Save a non-secret preflight and checkpoint**

Record check time, channel ID/title, scopes, planned call counts, collision results and `ready=true`; do not record email, client ID/secret or token. Commit `ops: record youtube publish preflight` and push.

### Task 5: Upload and verify the single pilot video

**Files:**
- Modify: book 0001 manifest, `catalog/books.yaml`
- Create/update: `reports/batch-0001/youtube-publish.json`
- External: `publish-intents/0001.json`

**Interfaces:**
- Produces: one user-accepted unlisted video before batch expansion

- [ ] **Step 1: Reconfirm pilot payload and local hashes**

Run `jgr youtube plan --book 0001`; compare MP4/thumbnail/SRT hashes to the release candidate, confirm `unlisted`, category 27, made-for-kids false, exact title/description and no collision. Any changed hash invalidates the release candidate and returns to the relevant QA plan.

- [ ] **Step 2: Upload with resumable session**

Under tracked `caffeinate`, run `jgr youtube publish --book 0001 --confirm-channel <confirmed-id>`. The command writes the intent first, uploads MP4, stores video ID, sets thumbnail, uploads timed `zh-TW` SRT, then reads back the video.

- [ ] **Step 3: Enforce the remote read-back gate**

Require exact video ID, `privacyStatus=unlisted`, title, category, made-for-kids false, caption language `zh-TW`, accessible thumbnail and description markers. If any field differs, stop; do not upload book 0002. Correct only this pilot through approved update calls.

- [ ] **Step 4: Obtain viewing acceptance**

Provide the unlisted URL. Ask the user to verify opening, first/second pass sequence, audio, Japanese text, optional Chinese captions, thumbnail and privacy indicator. Without explicit acceptance, leave state below `youtube_unlisted` and do not expand.

- [ ] **Step 5: Record and checkpoint**

After API read-back and user acceptance, advance 0001 to `youtube_unlisted`, record video/caption IDs and URL, commit `publish: record unlisted pilot 0001`, and push.

### Task 6: Publish the remaining nine videos and unlisted playlist

**Files:**
- Modify: manifests 0002–0010, `catalog/books.yaml`
- Modify: `reports/batch-0001/youtube-publish.json`
- External: intents 0002–0010

**Interfaces:**
- Produces: ten verified unlisted videos and one ordered unlisted playlist

- [ ] **Step 1: Create or reconcile the one playlist**

List owned playlists and exact-match the title. Zero matches creates one `unlisted` playlist; one match reuses it after privacy/title read-back; multiple matches stop. Record playlist ID only after verification.

- [ ] **Step 2: Upload books 0002–0010 sequentially**

For each book: revalidate local hashes, reconcile any existing intent, write a new intent if safe, upload resumably, set thumbnail, upload timed zh-TW caption, read back video, add once at positions 1–9, then verify playlist membership. A failure stops the loop at that book; previously verified uploads remain recorded.

- [ ] **Step 3: Verify aggregate remote state**

Require ten unique video IDs, all `unlisted`, exact titles/book markers/source SHA, ten zh-TW tracks, ten thumbnail updates, one `unlisted` playlist and positions 0–9 matching book order. Store URLs and timestamps; do not infer success from local intent alone.

- [ ] **Step 4: Advance catalog and manifests atomically**

Update books 0002–0010 to `youtube_unlisted`; add playlist ID/URL to batch catalog; ensure book 0001 remains unchanged. Run catalog schema and no-local-path checks.

- [ ] **Step 5: Publish-state checkpoint**

Commit `publish: record level 0a batch 0001 youtube release`, push private `main`, and verify CI at the exact commit. Do not create a public GitHub Release containing large media.

### Task 7: Run final verification and close the protected workflow

**Files:**
- Final verification only; update reports if evidence fields were missing

**Interfaces:**
- Produces: completed batch handoff with durable Git/GitHub recovery and remote URLs

- [ ] **Step 1: Invoke `verification-before-completion`**

Run the complete local gate at the final source SHA and preserve command results: locked sync, Ruff, mypy, pytest, schemas, exports, batch/content/media checks, catalog validation, credential scan and `git diff --check`.

- [ ] **Step 2: Re-read external state once more**

Read GitHub visibility/default branch/CI, all ten YouTube privacy statuses, caption languages and playlist order. Record the check time and distinguish API read-back from user viewing acceptance.

- [ ] **Step 3: Verify durable Git reachability**

Confirm every implementation commit is reachable from the durable canonical clone and private remote `main`; verify the worktree is clean. Do not remove the worktree until reachability and remote push are proven.

- [ ] **Step 4: Close observation and power assertions**

Finish the one parent observation with actual completed/remaining states, stop the Nemo container if present, terminate the tracked orchestration `caffeinate`, and confirm no detached unbounded assertion remains.

- [ ] **Step 5: Hand off outcome**

Report the private GitHub URL, unlisted playlist URL, ten-video count, batch/level, QA outcome and any known limitations. Do not claim public release, native-speaker review or future 6,000-book completion.
