# VOICEVOX Nemo Audio and Two-Pass Video Implementation Plan (superseded historical plan)

> **Superseded on 2026-12-04.** This file preserves the original v3 implementation plan and its
> completed evidence as historical context. Do not execute its old display order, pass names,
> four-second credit, or former card copy as active requirements. The approved contract is
> `docs/superpowers/specs/2026-12-04-beginner-video-learning-design.md`, implemented by
> `docs/superpowers/plans/2026-12-04-beginner-video-v4-pilot.md`.
>
> The active v4 order is: 3-second cover → guided story with Japanese, ruby, and Level 0A–1D
> romaji at `0.88` → 2-second `もういちど　ききましょう` transition → image-only
> listening story at `0.96` → 7-second vocabulary intro → four to six 7-second 58/42
> vocabulary cards, whose Traditional Chinese answer appears only after the first audio plus at
> least two seconds → 5-second exact credit
> `企画・制作：Vincent Chou／Japanese Graded Readers\n音声：VOICEVOX Nemo`. The v4 builder is
> `jgr media build`; it preserves all v3 bytes and refuses different-hash v4 collisions.
>
> **Superseded sections:** the Architecture paragraph and Global Constraints bullets describing
> the old display pass order are historical; Task 1's `credit_seconds: 4.0`, Tasks 3–5's
> `preview`/`readalong` meanings, and Tasks 5–8's old timeline, frame, subtitle, render, and QA
> instructions are likewise historical. Keep their evidence unchanged; use the v4 plan for all
> current work.

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 將十本 `assets_ready` 讀本製作成固定 Nemo 聲線、日／繁中字幕與通過 QA 的 1080p 雙遍 MP4。

**Architecture:** 本機以 pinned VOICEVOX Nemo Docker image 暴露 HTTP API；`NemoClient` 生成逐行 WAV，audio pipeline 正規化並建立精確時間軸。Pillow 以 OFL 日文字型產生封面、片尾和附振假名的第二遍文字層，ffmpeg 依 manifest 合成兩遍影片，所有產物以 SHA-256 和 `ffprobe` 證據追蹤。

**Tech Stack:** VOICEVOX Nemo Engine 0.26.0、Docker、HTTPX、Pillow、Noto Sans CJK JP（SIL OFL 1.1）、ffmpeg/ffprobe 8.x、Python wave、pytest。

## Global Constraints

- 前置條件：十本 canonical content、插畫及 manifests 都是 `assets_ready`，foundation/content CI 通過。
- VOICEVOX Nemo Docker image 固定使用 `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0`，host port `50121` 對 container port `50021`；禁止使用 floating `latest`。
- 執行時記錄實際 multi-arch image digest、engine version、speaker UUID/style ID；不得只記 display name。
- 音聲 credit 固定為 `VOICEVOX Nemo`，片尾和 metadata 都必須出現。
- 旁白、主要女角、主要男角在產生正式音訊前必須由試音結果固定；未經使用者選定不得自行猜測 speaker ID。
- 第一遍速度較慢，第二遍自然偏慢；具體 `speedScale` 由試音選定後寫入 `config/voice-cast.yaml`，不能對完成 WAV 用粗糙 time-stretch 取代重新合成。
- 每本兩遍使用相同句子與角色分配；只允許速度、句間停頓與畫面文字顯示不同。
- 語音播放時不加背景音樂；第一批不加入環境音，避免遮蔽辨音並遵守 YAGNI。
- 最終 MP4 固定 1920×1080、30 fps、H.264 `yuv420p`、AAC 48 kHz stereo；整體目標 loudness `-16 LUFS`、true peak 不高於 `-1.5 dBTP`。
- 影片順序固定：3 秒封面 → 第一遍圖像＋慢速語音 → 2 秒轉場 → 第二遍圖像＋日文文字＋自然偏慢語音 → 4 秒 credit。
- 第二遍只做句級 highlighting；不做逐字卡拉 OK。漢字以 ruby 小字顯示讀音；0A 保留適度詞間空格。
- 繁中 `zh-TW.srt` 覆蓋兩遍；`ja.srt` 保存於 repository 但第一批 YouTube 不必上傳，因第二遍已內嵌日文。
- 字型使用 repository 內的官方 Noto Sans CJK JP，連同 SIL OFL 授權；不依賴只能在單一 Mac 上存在的系統字型。
- WAV、render frames、MP4 和縮圖保存於耐久素材庫，不進一般 Git；repository 只保存程式、設定、字幕、manifest、QA 和授權檔。
- 所有下載、音訊生成、渲染、測試、lint 與 QA 在 macOS 上以 `caffeinate -i -m` 直接包住；長期 render 同時維持 orchestration assertion。
- 每個 task 驗證後 commit 並推送 private `work/batch-0001` checkpoint。

## File Map

- `src/jgr/media_config.py` — typed `VideoProfile` and `FontBundle` configuration.
- `src/jgr/nemo.py` — Nemo HTTP client, engine/speaker discovery and synthesis query mutation.
- `src/jgr/audio.py` — per-line generation, WAV checks, normalization and concatenation.
- `src/jgr/timeline.py` — deterministic cover/pass/intermission/credit cue construction.
- `src/jgr/subtitles.py` — UTF-8 SRT generation for `ja` and `zh-TW`.
- `src/jgr/text_render.py` — ruby-aware line layout, highlighting, title/credit cards.
- `src/jgr/video.py` — frame staging, ffmpeg concat/filter commands and final encode.
- `src/jgr/media_qa.py` — ffprobe parsing, loudness, duration, stream and completeness gates.
- `config/voice-cast.yaml` — chosen speaker UUID/style ID and two pass parameter sets.
- `config/pronunciation-dictionary.yaml` — explicit spoken overrides and checked accent notes.
- `config/video.yaml` — dimensions, fps, timing, safe area, colors, codecs and loudness.
- `assets/fonts/NotoSansCJKjp-VF.otf`, `assets/fonts/OFL.txt` — pinned font and license.
- `tests/test_nemo.py`, `test_audio.py`, `test_timeline.py`, `test_subtitles.py`, `test_text_render.py`, `test_video.py`, `test_media_qa.py` — unit/integration tests.
- `reports/batch-0001/voice-audition.md` — candidate IDs, parameters and user selection.
- `reports/batch-0001/<id>-audio-video-review.md` — per-book listen/watch checklist.
- External `audio/<book>/<pass>/<line>.wav`, `video/<book>.mp4`, `thumbnails/<book>.jpg` — generated media.

---

### Task 1: Add licensed font and deterministic media configuration

**Files:**
- Modify: `pyproject.toml`, `uv.lock`, `THIRD_PARTY_NOTICES.md`
- Create: `assets/fonts/`, `config/video.yaml`, `tests/test_text_render.py`

**Interfaces:**
- Produces: `VideoProfile`, `FontBundle`, fixed render constants consumed by every frame

- [ ] **Step 1: Write configuration and glyph coverage tests**

Tests must require 1920×1080, 30 fps, `-16` LUFS, `-1.5` dBTP, cover/intermission/credit durations, a readable font path, and glyph coverage for `朝駅傘猫珈琲あいうえおアイウエオ１２３`. Run targeted tests; expected FAIL.

- [ ] **Step 2: Add Pillow and the official OFL font**

Add `pillow>=11,<13` to project dependencies. Download the Japanese Noto Sans CJK variable OTF from the official `notofonts/noto-cjk` repository at a pinned commit/release, record URL and SHA-256, and store the unmodified OFL text beside it. Add the font notice to `THIRD_PARTY_NOTICES.md`.

- [ ] **Step 3: Add exact video configuration**

Create:

```yaml
width: 1920
height: 1080
fps: 30
cover_seconds: 3.0
intermission_seconds: 2.0
credit_seconds: 4.0
line_lead_seconds: 0.35
line_tail_seconds: 0.65
scene_min_seconds: 3.0
text_safe_margin: 120
text_panel_bottom: 1010
audio_sample_rate: 48000
loudness_lufs: -16.0
true_peak_dbtp: -1.5
video_codec: libx264
pixel_format: yuv420p
audio_codec: aac
```

Implement typed `VideoProfile` and `FontBundle` in `src/jgr/media_config.py`; reject any configuration that does not match the approved output contract.

- [ ] **Step 4: Verify and checkpoint**

Run lock, font tests, full tests/lint/typecheck/schema drift under `caffeinate -i -m`. Commit `build: add deterministic video profile and font` and push.

### Task 2: Implement and verify the VOICEVOX Nemo client

**Files:**
- Create: `src/jgr/nemo.py`, `tests/test_nemo.py`
- Modify: `src/jgr/cli.py`, `THIRD_PARTY_NOTICES.md`

**Interfaces:**
- Produces: `NemoClient.health()`, `engine_version()`, `speakers()`, `audio_query(text, style_id)`, `synthesize(query, style_id) -> bytes`

- [ ] **Step 1: Write HTTP contract tests with MockTransport**

Mock `/version`, `/speakers`, `/audio_query`, and `/synthesis`. Require `50121` as default host port, timeouts, typed error messages, no retry for 4xx, and bounded retry for connection reset/502. Assert synthesis rejects non-RIFF bytes.

- [ ] **Step 2: Implement the minimal client**

Use one injected `httpx.Client`. `audio_query` POSTs UTF-8 text and `speaker`; `synthesize` POSTs the modified JSON query and returns WAV bytes. Speaker selection is by recorded UUID plus style ID, never by list position.

- [ ] **Step 3: Start the pinned engine and perform live read-only discovery**

Run:

```bash
caffeinate -i -m docker pull voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0
docker image inspect voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0 --format '{{json .RepoDigests}}'
caffeinate -i -m docker run --rm --name jgr-nemo-0-26-0 -p 127.0.0.1:50121:50121 voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0
```

The container runs in a tracked terminal/session and is stopped on task completion or interruption. The
pinned 0.26.0 image was live-verified to listen on container port `50121`, even though older Docker
examples use `50021`. In another protected command call `jgr nemo inspect --json`; expected: engine
`0.26.0` and nine Nemo voice entries. Record the full digest and returned IDs without changing them.

- [ ] **Step 4: Add official source and terms records**

Record links to the official Nemo engine repository/API and Nemo usage terms, the check date, image digest, and required credit. Do not copy the engine into Git.

- [ ] **Step 5: Verify and checkpoint**

Run mocked tests and one live `health/version/speakers` integration check. Stop the tracked container, commit `feat: add voicevox nemo client`, and push.

### Task 3: Generate a neutral audition and lock the fixed cast

**Files:**
- Create: `config/voice-cast.yaml`, `reports/batch-0001/voice-audition.md`
- Create external: `audio/audition/*.wav`, `video/audition-nemo-cast.mp4`

**Interfaces:**
- Produces fixed role mapping for `narrator`, `mina`, `yuki`, `ken`; `mugi` has no spoken lines in batch 0001

- [ ] **Step 1: Add a role-neutral audition script**

Use the same short script for every voice, containing declarative, question, warm reaction and place/number examples:

```text
朝です。今日は、いい天気です。
青いかさは、どこですか。
コーヒーを一つ、ください。
三時に、駅で会いましょう。
ありがとうございます。
```

Generate every returned Nemo voice at default parameters plus two speed variants (`0.88`, `0.96`). Do not label voices by guessed gender in code; use the engine display name and immutable IDs.

- [ ] **Step 2: Build the audition video and QA the files**

Create a simple local audition video with a visible engine display name/style ID and waveform-free neutral card. Verify each WAV is RIFF PCM, non-silent, unclipped and complete. The video is not for YouTube and does not enter the book catalog.

- [ ] **Step 3: Pause for the user's fixed-cast choice**

Provide the audition file and ask the user to select one narrator, one primary female-character voice and one primary male-character voice; Yuki may share the selected female-character family with a documented parameter variant only if it remains clearly distinguishable. Do not synthesize formal book audio before this explicit choice.

- [ ] **Step 4: Lock role parameters**

Write selected engine version, image digest, speaker UUID/style ID, `preview.speedScale`, `readalong.speedScale`, pitch, intonation, volume, pre/post phoneme lengths and decision date. Validate that every speaker ID still exists in live `/speakers` before each batch.

- [ ] **Step 5: Verify and checkpoint**

Run config tests, record the human decision in the audition report, commit `config: lock batch 0001 nemo cast`, and push.

### Task 4: Build per-line synthesis, pronunciation and audio QA

**Files:**
- Create: `src/jgr/audio.py`, `tests/test_audio.py`
- Create: `config/pronunciation-dictionary.yaml`
- Modify: `src/jgr/cli.py`

**Interfaces:**
- Produces: `synthesize_book(book, pass_name, cast, artifact_root) -> AudioBuild`, `inspect_wav(path) -> WavReport`, `normalize_audio(input, output, profile)`

- [ ] **Step 1: Write failing audio pipeline tests**

Use tiny generated PCM fixtures to test RIFF detection, sample width, duration, silence ratio, clipping, SHA reuse, different-hash collision, line ordering and pass-specific query parameters. Mock the Nemo client; no unit test starts Docker.

- [ ] **Step 2: Implement query mutation and synthesis caching**

For each line, obtain `/audio_query`, then override only fields listed in the selected cast config. Cache key is SHA-256 of engine digest, style ID, spoken text, pronunciation override and all query overrides. Write WAV atomically; same key reuses, different key produces a versioned path.

- [ ] **Step 3: Implement pronunciation overrides and audit output**

Dictionary entries contain exact source string, replacement spoken text or kana/accent phrase, reason, reviewer and checked date. Apply longest exact match first and log every applied rule. Unknown numbers, counters, proper names and mixed-script tokens produce a review warning.

- [ ] **Step 4: Normalize without obscuring defects**

Reject clipped/truncated/silent source before ffmpeg normalization. Normalize to 48 kHz mono working WAV with target loudness, then re-inspect. Do not hide a wrong reading with edits; revise the query/dictionary and regenerate.

- [ ] **Step 5: Verify and checkpoint**

Run targeted/full tests and a two-line live Nemo integration sample. Stop Nemo, commit `feat: add deterministic nemo audio pipeline`, and push.

### Task 5: Build deterministic timing and subtitles

**Files:**
- Create: `src/jgr/timeline.py`, `src/jgr/subtitles.py`
- Create: `tests/test_timeline.py`, `tests/test_subtitles.py`

**Interfaces:**
- Produces: `build_timeline(book, audio_builds, profile) -> Timeline`, `render_srt(timeline, language) -> str`

- [ ] **Step 1: Write exact timeline tests**

With fixed 1.0/1.5-second WAV durations, assert millisecond-exact start/end times for cover, every first-pass line/scene, 2-second intermission, every second-pass line/scene and 4-second credit. Assert monotonic non-overlap and final duration equality.

- [ ] **Step 2: Implement the two-pass timeline**

Each line receives lead/audio/tail; each scene is at least 3 seconds. First pass hides Japanese text; second pass exposes current line ID for highlighting. A scene with multiple lines keeps the same illustration while highlight and audio advance.

- [ ] **Step 3: Generate Japanese and Traditional Chinese SRT**

`ja.srt` uses plain display text without ruby markup; `zh-TW.srt` uses canonical translation. Both contain cues for both passes, valid `HH:MM:SS,mmm` timestamps, UTF-8 and sequential indexes. Reject overlapping or blank cues.

- [ ] **Step 4: Verify and checkpoint**

Run round-trip SRT parsing tests, full quality gate, commit `feat: add two-pass timelines and subtitles`, and push.

### Task 6: Render ruby-aware frames and thumbnails

**Files:**
- Create: `src/jgr/text_render.py`, extend `tests/test_text_render.py`
- Modify: `src/jgr/cli.py`

**Interfaces:**
- Produces: `render_cover`, `render_scene_frame`, `render_credit`, `render_thumbnail`; all return written path plus SHA-256

- [ ] **Step 1: Write pixel-bound and ruby layout tests**

Use a synthetic 1920×1080 image and spans `[{text: 朝, reading: あさ}, {text: です}]`. Assert output dimensions, non-empty text pixels, ruby centered over base glyph, line wrap above lower safe bound, and current sentence accent color. Add a golden image with a documented tolerance hash or perceptual comparison.

- [ ] **Step 2: Implement a small deterministic layout engine**

Measure base glyph runs with Noto Sans CJK JP. Ruby font is 45% of base size with 8 px gap; ruby never changes base run width unless its width exceeds the base, in which case the run reserves the larger width. Break only between spans or configured spaces, never inside a kanji/ruby pair.

- [ ] **Step 3: Render approved cards**

Cover shows level/book number/title and one illustration crop; second-pass frame uses a translucent warm-ivory lower panel with dark text and one muted accent for the active sentence; credit states original production and `音声：VOICEVOX Nemo`. Thumbnail uses title and one clear visual only, no Chinese.

- [ ] **Step 4: Inspect representative real frames**

Render cover, longest line, multiple-ruby line, question line and credit for books 0001, 0005 and 0010. Inspect every sample with `view_image`; revise layout if clipped, childlike, low-contrast or visually crowded.

- [ ] **Step 5: Verify and checkpoint**

Run tests, image dimension checks and full quality gate. Commit `feat: render graded reader frames and thumbnails` and push.

### Task 7: Assemble and inspect one pilot video

**Files:**
- Create: `src/jgr/video.py`, `src/jgr/media_qa.py`
- Create: `tests/test_video.py`, `tests/test_media_qa.py`
- Create external: book 0001 audio, frames, subtitles, thumbnail, preview and final MP4
- Create: `reports/batch-0001/0001-audio-video-review.md`

**Interfaces:**
- Produces: `render_book_video(...) -> VideoBuild`, `probe_media(path) -> MediaReport`, `validate_video(build, profile) -> QaReport`

- [ ] **Step 1: Write ffmpeg command and probe tests**

Test command construction without invoking ffmpeg, then create a 2-second synthetic integration fixture. Assert H.264, yuv420p, 1920×1080, 30 fps, AAC stereo 48 kHz, one video/one audio stream, expected duration tolerance and faststart metadata.

- [ ] **Step 2: Implement staged rendering**

Build each line/scene segment independently from a still frame plus normalized WAV, concatenate in timeline order, then perform one final encode with loudness verification. Use explicit argument arrays, never shell-interpolate paths. Temporary frames live under a book-specific build directory and are retained on failure.

- [ ] **Step 3: Generate book 0001 preview first**

Start pinned Nemo, synthesize both passes, run per-line WAV and pronunciation review, then advance book 0001 from `assets_ready` to `audio_qc_passed`. Build subtitles/frames, render a lower-bitrate preview, advance to `preview_rendered`, and inspect the whole preview. Correct readings, pauses, visual timing and highlighting before final encode. Stop Nemo when not actively generating.

- [ ] **Step 4: Render final book 0001 and run full QA**

Require stream properties, duration match within one frame, no black/blank unexpected frames, no missing audio lines, loudness/true-peak bounds, valid subtitles, thumbnail under YouTube size limits, and exact VOICEVOX credit. Inspect the generated kana/accent query for every line. Watch representative start, pass transition and end; the user performs the pilot hearing check before publishing expands.

- [ ] **Step 5: Verify and checkpoint**

Advance only book 0001 to `final_qc_passed`; run tests/lint/typecheck. Commit `feat: render level 0a pilot video` and push.

### Task 8: Render and validate books 0002–0010

**Files:**
- Create external media for books 0002–0010
- Create: `reports/batch-0001/0002-audio-video-review.md` through `0010-audio-video-review.md`
- Modify: ten manifests and `catalog/books.yaml`

**Interfaces:**
- Produces: ten `final_qc_passed` entries ready for publishing

- [ ] **Step 1: Generate all remaining audio with one pinned engine session**

Before generation, verify engine digest and speaker IDs against `voice-cast.yaml`. Generate both passes book by book; after each book, run WAV QA and pronunciation review, then advance that book to `audio_qc_passed`. Stop on the first mispronunciation rather than multiplying it across the batch.

- [ ] **Step 2: Render previews and perform per-book review**

Render books 0002–0010 at preview bitrate and advance each successfully rendered book to `preview_rendered`. For each, inspect cover, every scene at least once, pass transition, longest text line and final credit; verify every line's generated kana/accent query and automated WAV report. Record pass/fail and corrections in the book review file, and provide the previews for the user's hearing spot-check before final batch acceptance.

- [ ] **Step 3: Render final videos only after preview approval**

Render full-quality MP4s and thumbnails for approved books. A failed book remains `preview_rendered`; other books may continue, but the batch cannot enter publishing until all ten pass.

- [ ] **Step 4: Run aggregate media QA**

Generate a machine-readable table for all ten containing duration, video/audio codecs, dimensions, fps, sample rate, LUFS, true peak, subtitle cue counts, scene/line counts, credit match and SHA-256. Require ten unique video hashes and ten valid thumbnails.

- [ ] **Step 5: Final media checkpoint**

Update catalog/manifests atomically to `final_qc_passed`, run full tests/lint/typecheck/schema/export/batch/media gates under `caffeinate -i -m`, commit `media: complete level 0a batch 0001`, push, verify private CI, stop Nemo and release the active power assertion if pausing before publishing.
