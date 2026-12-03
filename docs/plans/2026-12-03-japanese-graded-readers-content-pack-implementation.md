# Level 0A Batch 0001 Content and Illustration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 製作十本原創 Level 0A 日文讀本及 80–120 張一致、可由圖理解的溫暖日系生活插畫，讓整批達到 `assets_ready`。

**Architecture:** 每本 `book.yaml` 是文字、分鏡、翻譯與圖片提示的唯一人工來源；衍生稿由 `jgr export` 生成。插畫透過 `imagegen` 依固定角色／場景 bible 製作，原始檔放在耐久素材庫，repository 只保存 prompt、雜湊、manifest、QA 與小型參考圖。

**Tech Stack:** `jgr` CLI、YAML、VOICEVOX-independent speaker IDs、imagegen skill、view_image、ffmpeg/ffprobe（只做尺寸與格式驗證）、Git/GitHub。

## Global Constraints

- 前置條件：foundation plan 全部通過，工作目錄是 durable `work/batch-0001` worktree，private remote 與 CI 正常。
- 每本 200–400 個日文字元、8–12 scenes、每 scene 最多 3 行，主要詞彙在 project-owned 0A 350-lemma lexicon 內。
- 生詞例外每本最多 8 個，必須在 `lexical_exceptions` 記錄理由和支持 scene IDs。
- 日文稿不得含中文；繁中翻譯不逐字硬譯，只存在 canonical translation 欄與衍生檔。
- 所有故事、人物、場景與構圖為原創；不得重述或視覺模仿既有分級讀本。
- 插畫固定 16:9，最終 scene master 至少 1920×1080；關鍵物件不可落在下方 20% 字幕安全區。
- 視覺語言固定為柔和自然色、紙張質感、成熟簡潔人物比例；不得指定或模仿在世藝術家。
- 每次新建或編輯影像都使用 `imagegen`；每個生成結果都以 `view_image` 實際檢查，不能只檢查檔案存在。
- 角色圖作為後續 scene 的 reference image；不用一般 VOICEVOX 角色形象，不讓 Nemo 聲音與特定外觀混淆。
- 原始圖放在 `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/images/`；不同雜湊不得覆寫同一路徑。
- macOS 上的 validation、圖片尺寸檢查、contact sheet、test 和 lint 都以 `caffeinate -i -m` 直接包住。
- 每本是一個獨立 review/commit 單位；通過後推送 `work/batch-0001` checkpoint。

---

## Shared File Map

- `config/characters.yaml` — Mina、Ken、Yuki、Mugi 的固定外觀與 image reference hashes。
- `config/locations.yaml` — 公寓、咖啡店、車站、超市、公園、商店街的穩定設計。
- `docs/visual/style-bible.md` — 配色、構圖、材質、負面提示、安全區和一致性規則。
- `docs/content/batch-0001-pattern-map.md` — 十本句型、詞彙和題材覆蓋矩陣。
- `books/level-0a/batch-0001/<id>-<slug>/book.yaml` — canonical book source。
- `books/.../script.ja.md`, `narration.ja.txt`, `translation.zh-TW.md`, `storyboard.yaml` — generated exports。
- `books/.../manifest.json` — external image hashes and `assets_ready` evidence。
- `reports/batch-0001/<id>-content-review.md` — 單本內容與視覺人工檢查。
- `reports/batch-0001/content-and-illustration-qa.json` — 整批 machine-readable QA。

## Canonical Scene Prompt Contract

Every scene in `book.yaml` must include:

```yaml
- id: s01
  image: images/0001/s01.webp
  visual_zh_tw: 清晨七點，鬧鐘在床邊，米娜剛醒來。
  image_prompt_en: >-
    Original warm Japanese lifestyle editorial illustration, soft natural palette,
    subtle paper grain, mature simplified adult proportions, clear readable action,
    16:9 composition, key subject above the lower subtitle-safe area.
  continuity:
    characters: [mina]
    location: mina_apartment_bedroom
    time: early_morning
  lines: []
```

The scene-specific prompt continues after the fixed style sentence and must state the exact action, visible comprehension cues, camera distance, forbidden text/logos, and which approved reference images to use.

---

### Task 1: Establish the visual and narrative bible

**Files:**
- Create shared config/docs listed above
- Create external masters: `images/references/{mina,ken,yuki,mugi,locations}.png`
- Create tracked review derivatives: `docs/visual/references/*.webp` under 500 KB each

**Interfaces:**
- Produces character IDs `mina`, `ken`, `yuki`, `mugi`; location IDs consumed verbatim by all ten books

- [ ] **Step 1: Write the exact cast and location records**

Use these fixed designs:

- `mina`: 29-year-old Japanese woman, shoulder-length dark-brown hair with side part, mustard cardigan, ivory top, navy straight-leg trousers, brown shoulder bag; calm and curious.
- `ken`: 31-year-old Japanese man, short black hair, moss-green overshirt, beige T-shirt, charcoal trousers, compact black camera; gentle and observant.
- `yuki`: 30-year-old Japanese woman, short dark bob, blue-gray coat or pale-blue blouse indoors, cream tote; friendly and composed.
- `mugi`: adult orange-and-white cat, orange patch over the left ear, white front paws, green collar with a round brass tag.

Locations must fix palette, layout, recurring props, and daylight direction for Mina's apartment, the quiet wood-and-cream café, a small urban station, neighborhood supermarket, riverside park, and covered shopping street.

- [ ] **Step 2: Generate and inspect reference sheets**

Invoke `imagegen` for one cast sheet and one location sheet. Require front/three-quarter/side views, neutral expression plus two emotions, flat uncluttered background, and no written labels in the artwork. Inspect both with `view_image`; reject childlike proportions, inconsistent clothing, extra limbs, unreadable hands when hands carry story objects, and any copied brand/logo.

- [ ] **Step 3: Register immutable references**

Record each original file's SHA-256, pixel dimensions, generation date, prompt ID, and approved character/location IDs in YAML. Produce small WebP review copies without modifying original masters; run an exact dimension/size checker. Same logical path plus different hash is a hard failure.

- [ ] **Step 4: Add the ten-book learning map**

Map each book to one primary communicative function and no more than three new grammar IDs. Require intentional repetition across the batch but prohibit identical three-line sequences between books. The map must reserve introduction order for existence/location, simple requests, past tense, questions, `～たい`, and time expressions.

- [ ] **Step 5: Validate and checkpoint**

Run schema/CLI tests plus image reference checks under `caffeinate -i -m`; inspect Git diff for licensed or generated binaries accidentally staged. Commit `feat: establish batch 0001 story world` and push.

### Task 2: Book 0001 — `あさです`

**Files:**
- Create: `books/level-0a/batch-0001/0001-asa-desu/`
- Create external: `images/0001/s01.webp` through `s08.webp`
- Create: `reports/batch-0001/0001-content-review.md`

**Interfaces:**
- Primary patterns: polite present verbs, time, simple sequencing
- Visual anchors: clock, window/weather, wash basin, bread/coffee, work bag, apartment door

- [ ] **Step 1: Draft the canonical eight-scene story**

Use this exact event order: 07:00 clock and morning statement; Mina wakes; opens curtain/window and sees good weather; washes face and gets dressed; eats bread and drinks coffee; checks wallet/phone in her bag; leaves with `いってきます`; walks into the bright street and the day begins. Target 240–300 Japanese characters and at least two natural repetitions of `～ます` without turning the story into a list.

- [ ] **Step 2: Validate, revise, and export**

Run `jgr validate` expecting errors until the first complete draft is fixed, then `jgr export`. Manually check particles, natural sequencing, adult tone, visual support, and that the Chinese file is natural Traditional Chinese. Advance to `content_validated`; after every scene prompt, continuity record and image path is reviewed, advance to `storyboard_ready`.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina and apartment reference masters in every relevant `imagegen` call. Keep the same clothing until departure, show 07:00 consistently, avoid text on the phone/clock except clear numerals, and keep left/right room geography stable. Inspect all eight images with `view_image`; regenerate any continuity or semantic failure.

- [ ] **Step 4: Register assets and review**

Verify 16:9 dimensions, hashes, safe area, and image-to-line meaning. Write the review record with one row per scene and advance the manifest to `assets_ready` only when all eight pass.

- [ ] **Step 5: Verify and checkpoint**

Run single-book validation, batch validation, export drift check, tests and lint. Commit `content: add level 0a book 0001` and push.

### Task 3: Book 0002 — `あおい かさ`

**Files:**
- Create: `books/level-0a/batch-0001/0002-aoi-kasa/`
- Create external: `images/0002/s01.webp` through `s08.webp`
- Create: `reports/batch-0001/0002-content-review.md`

**Interfaces:**
- Primary patterns: possession, color, questions, simple past
- Visual anchors: rain, two similar blue umbrellas, name tag, umbrella stand

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: rain begins after work; Mina finds a blue umbrella in the stand; outside she notices a small `ケン` name tag; Ken waits under the awning without an umbrella; Mina asks whether it is his; Ken confirms and thanks her; Mina returns and finds her own blue umbrella behind a large black one; the two walk in the rain with two blue umbrellas. Target 250–320 characters; the misunderstanding must be clear from pictures before translation.

- [ ] **Step 2: Validate, revise, and export**

Run validation/export, then manually check referents for `これ／それ／わたしの／ケンさんの`, past/present transitions, and that no scene depends on reading the tiny name tag alone. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, Ken, office entrance and blue umbrella references. The two blue umbrellas must be visibly similar but distinguishable by handle charm; maintain rain direction and wet clothing continuity. Do not render company logos or long Japanese text.

- [ ] **Step 4: Register assets and review**

Inspect each scene, validate dimensions/hashes/safe area, document the visible clue that explains each line, and advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run the complete per-book gate and batch regression. Commit `content: add level 0a book 0002` and push.

### Task 4: Book 0003 — `えきで`

**Files:**
- Create: `books/level-0a/batch-0001/0003-eki-de/`
- Create external: `images/0003/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: location, numbers/platforms, direction questions
- Visual anchors: ticket, platform 1/2 icons, opposite-direction arrows, train

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Ken arrives at a small station; buys one ticket; waits at platform 2; notices the train arrow points the wrong way; asks station staff `～は どこですか`; crosses to platform 1; meets Mina there; both board the correct train. Target 240–310 characters. Use only simple platform numerals and directional visual cues; no real railway brand or timetable.

- [ ] **Step 2: Validate, revise, and export**

Check number/counter readings, particle `で／に`, question-answer adjacency, and whether all navigation is understandable visually. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Ken, Mina and station reference masters. Keep platform icons large and generic, maintain track orientation, and show the wrong/right direction through arrows and body position without dense signage.

- [ ] **Step 4: Register assets and review**

Inspect, hash, dimension-check and document scene continuity. Advance only after the boarding scene clearly matches platform 1.

- [ ] **Step 5: Verify and checkpoint**

Run all book/batch gates. Commit `content: add level 0a book 0003` and push.

### Task 5: Book 0004 — `コーヒーを ください`

**Files:**
- Create: `books/level-0a/batch-0001/0004-coffee-o-kudasai/`
- Create external: `images/0004/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: polite request, choices, counters
- Visual anchors: café entrance, compact menu pictures, coffee, two cake choices, receipt

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Mina enters the café; Ken greets her from the counter; Mina looks at picture menu; asks for one hot coffee; Ken offers cheesecake or chocolate cake; Mina chooses cheesecake; receives the tray and thanks him; sits by the window and enjoys it. Target 240–320 characters, with natural service dialogue and no price-heavy arithmetic.

- [ ] **Step 2: Validate, revise, and export**

Check `～を ください`, `どちら／これ`, counters, speaker turns and register. Advance through `content_validated` to `storyboard_ready` after prompt review, with distinct narrator and character lines.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, Ken and café references. Ken may wear a plain neutral apron only in café scenes. Menu pictures may show items but no brand or dense text. Preserve cup/cake choice and seating continuity.

- [ ] **Step 4: Register assets and review**

Confirm each request/choice has a visible referent, inspect all outputs, and advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0004` and push.

### Task 6: Book 0005 — `ねこは どこ？`

**Files:**
- Create: `books/level-0a/batch-0001/0005-neko-wa-doko/`
- Create external: `images/0005/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: `います／いません`, place words, questions
- Visual anchors: chair, bed, box, curtain, shoulder bag, Mugi's green collar

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Mina returns home and calls Mugi; checks under the chair; checks on the bed; checks inside an open box; hears a small sound near the curtain; sees her shoulder bag move; opens the bag and finds Mugi curled inside; laughs and gently lifts the cat out. Target 240–310 characters. Every location word must be visually unambiguous.

- [ ] **Step 2: Validate, revise, and export**

Check `上／下／中／後ろ`, animate existence verbs, question-answer repetition and the bag's safe, plausible size. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, Mugi and apartment references. Maintain the orange left-ear patch and green collar in every appearance; do not show Mugi in a searched location before the reveal. Preserve furniture layout.

- [ ] **Step 4: Register assets and review**

Inspect the hide-and-seek logic and animal anatomy, verify files, and advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0005` and push.

### Task 7: Book 0006 — `スーパーで`

**Files:**
- Create: `books/level-0a/batch-0001/0006-super-de/`
- Create external: `images/0006/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: item existence, quantities, checklist sequencing
- Visual anchors: handwritten icon list, basket, carrot, eggs, rice, curry pack, reusable bag

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Ken checks a four-item shopping list; takes a basket; finds carrots; finds eggs; finds rice; looks for curry and asks where it is; checks all four items at checkout; packs them into his reusable bag and goes home. Target 250–330 characters. Use generic packaging and picture-based list cues.

- [ ] **Step 2: Validate, revise, and export**

Check food counters/readings, `あります`, store location question, and that the list order supports comprehension. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Ken and supermarket references. Keep basket contents cumulative and correct; avoid real product labels, distorted package text and brand colors that imitate a known product.

- [ ] **Step 4: Register assets and review**

Inspect item continuity, hashes, dimensions and safe areas. Advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0006` and push.

### Task 8: Book 0007 — `きょうは やすみ`

**Files:**
- Create: `books/level-0a/batch-0001/0007-kyou-wa-yasumi/`
- Create external: `images/0007/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: `～たい`, weather-driven choice, present/past
- Visual anchors: day-off calendar, rain, book, café window, clearing sky, park path

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Mina has a day off; wants to walk in the park; rain starts; she considers staying home with a book; decides to read at the café; drinks tea and reads by the window; rain stops; she walks through the park under a bright sky. Target 250–330 characters. The choice should feel adult and pleasant, not like a lesson prompt.

- [ ] **Step 2: Validate, revise, and export**

Check `行きたい／読みたい`, weather/time transition and choice causality. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, apartment, café and park references. Maintain the same book, cardigan and umbrella; visually transition from rain to clearing without abrupt time inconsistency.

- [ ] **Step 4: Register assets and review**

Inspect visual causality, image integrity and readability. Advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0007` and push.

### Task 9: Book 0008 — `しゃしんを とります`

**Files:**
- Create: `books/level-0a/batch-0001/0008-shashin-o-torimasu/`
- Create external: `images/0008/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: transitive verbs, demonstratives, simple requests
- Visual anchors: Ken's compact camera, postbox, bicycle, bakery, Mugi, final photo grid

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Ken walks through the shopping street with his camera; photographs a red postbox; photographs a blue bicycle; photographs warm bread in a bakery window; sees Mugi near Mina; Mina asks for a photo with the cat; Ken takes it; later reviews the day's four photos. Target 250–330 characters. All photographed subjects must reappear correctly in the final review scene.

- [ ] **Step 2: Validate, revise, and export**

Check `これ／この`, `写真を とります`, request register, and final reference resolution. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Ken, Mina, Mugi and shopping-street references. Camera remains the same model; do not show trademarked camera branding. The final photo grid must contain exactly the prior four subjects without unreadable interface text.

- [ ] **Step 4: Register assets and review**

Inspect photo-within-image consistency, dimensions and hashes. Advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0008` and push.

### Task 10: Book 0009 — `ともだちが きます`

**Files:**
- Create: `books/level-0a/batch-0001/0009-tomodachi-ga-kimasu/`
- Create external: `images/0009/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: future arrangement in present form, time, preparation verbs
- Visual anchors: 15:00 clock, clean table, cups, cake, doorbell, flowers

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Yuki will visit Mina at 15:00; Mina tidies the table; prepares two cups; sets out a small cake; the doorbell rings at three; Yuki arrives with flowers; they pour coffee and talk; both enjoy cake together. Target 240–320 characters. Show two of each item consistently.

- [ ] **Step 2: Validate, revise, and export**

Check time reading, `来ます`, object counts, speaker identity and preparation sequence. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, Yuki and apartment references. Maintain flower bouquet, cups, cake portions and 15:00 timing; no text-heavy greeting cards.

- [ ] **Step 4: Register assets and review**

Inspect count continuity, visual warmth and adult tone; verify files and advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0009` and push.

### Task 11: Book 0010 — `ちいさい プレゼント`

**Files:**
- Create: `books/level-0a/batch-0001/0010-chiisai-present/`
- Create external: `images/0010/s01.webp` through `s08.webp`
- Create review record

**Interfaces:**
- Primary patterns: giving/receiving in simple form, past tense, gratitude
- Visual anchors: small wrapped package, blue bookmark, book, short thank-you note, café meeting

- [ ] **Step 1: Draft the canonical eight-scene story**

Event order: Mina finishes a long day; finds a small package from Yuki; opens it; sees a blue bookmark and a short `ありがとう` note; smiles and places it in her book; reads that evening; calls Yuki to thank her; next day the friends meet for coffee and Mina brings one small flower. Target 260–340 characters. Keep the reciprocal flower as gratitude, not a second elaborate gift plot.

- [ ] **Step 2: Validate, revise, and export**

Check past tense, source/recipient clarity, `ありがとう`, and that all giving language remains within the approved 0A grammar profile or is explicitly supported. Advance through `content_validated` to `storyboard_ready` after prompt review.

- [ ] **Step 3: Generate eight scene illustrations**

Use Mina, Yuki, apartment and café references. Keep package paper, blue bookmark, note and book consistent; written note may contain only the short approved word.

- [ ] **Step 4: Register assets and review**

Inspect emotional continuity, object identity, dimensions/hashes and safe area. Advance to `assets_ready`.

- [ ] **Step 5: Verify and checkpoint**

Run all gates. Commit `content: add level 0a book 0010` and push.

### Task 12: Run the batch content and illustration release gate

**Files:**
- Modify: `catalog/books.yaml`
- Create: `reports/batch-0001/content-and-illustration-qa.json`
- Create: `reports/batch-0001/cross-book-review.md`

**Interfaces:**
- Produces: ten `assets_ready` manifests and a catalog ready for audio/video production

- [ ] **Step 1: Validate all ten books and derived files**

Run:

```bash
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --check
```

Expected: 10 discovered, 10 valid, zero export drift; all character counts and scene counts in bounds.

- [ ] **Step 2: Run cross-book duplication and progression review**

Generate normalized sentence n-grams and flag any identical three-line sequence or story pair above the configured similarity threshold. Manually confirm the pattern map progresses without forcing strict serial reading and each title has a distinct narrative purpose.

- [ ] **Step 3: Audit all external illustrations**

Verify every manifest path, SHA-256, 16:9 dimension and reference ID; generate contact sheets for review only. Inspect contact sheets and selected full-resolution images for character drift, hidden text, malformed anatomy, incorrect object counts and lower-safe-area violations.

- [ ] **Step 4: Update catalog and manifests atomically**

Add all ten entries in order with `level: 0A`, `batch: batch-0001`, `state: assets_ready`, canonical directory and manifest hash. Do not add YouTube fields yet. Re-run validation after the write.

- [ ] **Step 5: Final content checkpoint**

Run full tests, Ruff, mypy, schema check, batch validation, export drift and `git diff --check` under `caffeinate -i -m`. Commit `content: complete level 0a batch 0001 assets`, push, verify private CI, and record the observation checkpoint.
