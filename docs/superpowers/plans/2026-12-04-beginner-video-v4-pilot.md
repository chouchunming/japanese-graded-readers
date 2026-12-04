# Beginner Video v4 Pilot Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a reproducible, QA-bound `v4` learning video for book `0001` with guided text and romaji first, image-only listening second, delayed-answer vocabulary cards, exact production credits, and immutable `v3` evidence.

**Architecture:** Canonical `book.yaml` schema 2 carries reviewed romaji and vocabulary data. Named audio purposes feed one semantic timeline, which drives frames, subtitles, video assembly, and final QA; QA re-renders canonical frames so the evidence cannot bless a text-bearing listening pass or an early Chinese answer. A new versioned manifest and versioned artifact paths preserve all existing `v3` bytes.

**Tech Stack:** Python 3.12, Pydantic 2, Typer, Pillow, VOICEVOX Nemo 0.26.0, ffmpeg/ffprobe 8.x, PyYAML, pytest, Ruff, mypy.

## Global Constraints

- Work in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on branch `work/batch-0001`.
- On macOS, every test, lint, schema export, build, render, media inspection, Docker computation, and push is a direct child of `caffeinate -i -m`; keep one tracked `caffeinate -i` assertion alive across each long orchestration and stop it at the hand-off.
- The durable artifact root is `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001`.
- Existing `0001-preview-v3.mp4`, `0001-final-v3.mp4`, `manifest.json`, and their recorded hashes are immutable. New files use `v4` in their logical names and paths.
- Do not commit MP4, WAV, OAuth tokens, secrets, engine binaries, or uncompressed source images.
- GitHub remains private. This pilot plan performs no YouTube mutation; batch rendering and unlisted YouTube publication begin only after the user accepts `0001 v4`.
- Video remains 1920×1080, 30 fps, H.264, `yuv420p`, AAC 48 kHz stereo, `-16` LUFS target, `-1.5` dBTP ceiling, and faststart.
- Story order is exactly: 3-second cover → guided story at `0.88` → 2-second `もういちど　ききましょう` transition → image-only listening story at `0.96` → 7-second vocabulary intro → five 7-second vocabulary cards → 5-second credit.
- Vocabulary prompt begins with illustration, Japanese, ruby, romaji, and narrator audio. Traditional Chinese appears only after the first word audio ends plus at least 2 seconds; the same word audio then plays a second time.
- Exact credit text is `企画・制作：Vincent Chou／Japanese Graded Readers\n音声：VOICEVOX Nemo`.
- Level 0A–1D requires reviewed Modified Hepburn romaji. This plan migrates all ten current Level 0A books to schema 2, but renders only book `0001`.
- Use TDD for each code task. Run the named failing test before implementation, then the named passing test, then the relevant broader suite.

## Scope Boundary and Follow-on

This plan deliberately ends at the user hearing gate for `0001-final-v4.mp4`. After that explicit acceptance, write a second plan that renders `0002`–`0010`, collects ten individual QA reports, and executes the secure unlisted publishing workflow in `docs/plans/2026-12-03-japanese-graded-readers-publishing-implementation.md` with `v4` paths and the new two-pass description. Do not upload the pilot or render the remaining nine books during this plan.

## File and Responsibility Map

- `src/jgr/models.py` — schema-2 romaji and vocabulary types; versioned manifest metadata.
- `src/jgr/levels.py`, `src/jgr/validation.py`, `config/levels/0a.yaml` — level-specific romaji, ruby, and vocabulary policy.
- `src/jgr/export.py` — deterministic script, narration, translation, storyboard, and vocabulary exports.
- `src/jgr/manifest.py` — collision-safe creation of a new revision manifest without editing legacy evidence.
- `src/jgr/media_config.py`, `config/video.yaml`, `config/voice-cast.yaml` — exact durations and named guided/listening/vocabulary voice purposes.
- `src/jgr/audio.py` — story and vocabulary synthesis plus normalization while retaining query provenance.
- `src/jgr/timeline.py` — sole owner of semantic cue order and millisecond timing.
- `src/jgr/subtitles.py` — Japanese and Traditional Chinese SRT derived from the semantic timeline.
- `src/jgr/text_render.py` — guided story, cover, transition, credit, and raw illustration frames.
- `src/jgr/vocabulary_render.py` — isolated 58/42 vocabulary intro, prompt, and reveal cards.
- `src/jgr/video.py` — cue-keyed segment assembly for every semantic cue.
- `src/jgr/media_qa.py` — canonical source/frame/audio/subtitle/video binding and no-text/delayed-answer checks.
- `src/jgr/media_pipeline.py`, `src/jgr/cli.py` — one reproducible `jgr media build` operator workflow.
- `books/level-0a/batch-0001/*/book.yaml` and derived exports — canonical schema-2 batch content.
- `schemas/book.schema.json`, `schemas/manifest.schema.json` — generated schemas; never hand-edit.
- `tests/test_models.py`, `tests/test_validation.py`, `tests/test_export.py`, `tests/test_manifest.py`, `tests/test_voice_config.py`, `tests/test_audio.py`, `tests/test_timeline.py`, `tests/test_subtitles.py`, `tests/test_text_render.py`, `tests/test_vocabulary_render.py`, `tests/test_video.py`, `tests/test_media_qa.py`, `tests/test_media_pipeline.py`, `tests/test_cli.py` — focused regression and integration gates.

---

### Task 1: Add schema-2 romaji and vocabulary contracts

**Files:**
- Modify: `src/jgr/models.py`
- Modify: `src/jgr/levels.py`
- Modify: `src/jgr/validation.py`
- Modify: `config/levels/0a.yaml`
- Modify: `tests/test_models.py`
- Modify: `tests/test_validation.py`
- Modify: `tests/fixtures/minimal-book/book.yaml`
- Generated: `schemas/book.schema.json`

**Interfaces:**
- Consumes: existing `RubySpan`, `LineSpec`, `BookSpec`, `LevelProfile`, and `validate_book`.
- Produces: `VocabularySpec`, optional canonical `LineSpec.romaji`, `BookSpec.vocabulary`, `LevelProfile.require_romaji`, `LevelProfile.require_kanji_readings`, and validation codes used by content and media tasks.

- [ ] **Step 1: Write failing model tests for schema 2**

Add a complete schema-2 fixture to `tests/test_models.py` and assert the new fields and cross-references:

```python
VALID_V2_BOOK = deepcopy(VALID_BOOK)
VALID_V2_BOOK.update(
    schema_version=2,
    vocabulary=[
        {
            "surface": "時計",
            "reading": "とけい",
            "romaji": "tokei",
            "lemma": "時計",
            "translation_zh_tw": "時鐘",
            "scene_id": "s01",
        },
        {
            "surface": "朝",
            "reading": "あさ",
            "romaji": "asa",
            "lemma": "朝",
            "translation_zh_tw": "早晨",
            "scene_id": "s01",
        },
        {
            "surface": "見ます",
            "reading": "みます",
            "romaji": "mimasu",
            "lemma": "見る",
            "translation_zh_tw": "看",
            "scene_id": "s01",
        },
        {
            "surface": "目",
            "reading": "め",
            "romaji": "me",
            "lemma": "目",
            "translation_zh_tw": "眼睛",
            "scene_id": "s01",
        },
    ],
)
VALID_V2_BOOK["scenes"][0]["lines"][0]["romaji"] = "asa desu."

def test_schema_two_book_exposes_reviewed_romaji_and_vocabulary() -> None:
    book = BookSpec.model_validate(VALID_V2_BOOK)
    assert book.scenes[0].lines[0].romaji == "asa desu."
    assert book.vocabulary[0].lemma == "時計"
    assert book.vocabulary[0].scene_id == "s01"

@pytest.mark.parametrize("count", [0, 3, 7])
def test_schema_two_requires_four_to_six_vocabulary_items(count: int) -> None:
    value = deepcopy(VALID_V2_BOOK)
    value["vocabulary"] = (value["vocabulary"] * 2)[:count]
    with pytest.raises(ValidationError, match="four to six vocabulary items"):
        BookSpec.model_validate(value)

def test_vocabulary_lemma_and_scene_reference_must_be_valid() -> None:
    duplicate = deepcopy(VALID_V2_BOOK)
    duplicate["vocabulary"][1]["lemma"] = "時計"
    with pytest.raises(ValidationError, match="duplicate vocabulary lemma"):
        BookSpec.model_validate(duplicate)
    unknown = deepcopy(VALID_V2_BOOK)
    unknown["vocabulary"][0]["scene_id"] = "s99"
    with pytest.raises(ValidationError, match="unknown vocabulary scene"):
        BookSpec.model_validate(unknown)
```

- [ ] **Step 2: Run the model tests and confirm the expected failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_models.py -q
```

Expected: FAIL because `VocabularySpec`, `LineSpec.romaji`, and `BookSpec.vocabulary` do not exist.

- [ ] **Step 3: Add the schema-2 Pydantic types**

Implement these exact public shapes in `src/jgr/models.py`; retain schema 1 parsing only long enough to load historical manifests and pre-migration fixtures, while schema 2 enforces the new content:

```python
class LineSpec(FrozenModel):
    id: str
    speaker: str
    spans: tuple[RubySpan, ...] = Field(min_length=1)
    spoken: str
    romaji: str | None = None
    translation_zh_tw: str

class VocabularySpec(FrozenModel):
    surface: str
    reading: str
    romaji: str | None = None
    lemma: str
    translation_zh_tw: str
    scene_id: str

class BookSpec(FrozenModel):
    schema_version: Literal[1, 2] = 1
    id: str
    batch: str
    level: str
    slug: str
    title: str
    summary_zh_tw: str
    speakers: tuple[str, ...] = Field(min_length=1)
    lexical_exceptions: tuple[LexicalException, ...] = ()
    vocabulary: tuple[VocabularySpec, ...] = ()
    scenes: tuple[SceneSpec, ...] = Field(min_length=1)
```

The `LineSpec` validator rejects blank non-`None` romaji. `VocabularySpec` rejects blank strings. `BookSpec.cross_references_must_be_valid` enforces four to six vocabulary items for schema 2, no vocabulary on schema 1, unique lemmas, and valid `scene_id` references.

- [ ] **Step 4: Write failing level-policy tests**

Add these cases to `tests/test_validation.py`:

```python
def test_level_zero_requires_schema_two_romaji_and_kanji_readings() -> None:
    raw = make_book().model_dump(mode="json")
    raw["schema_version"] = 2
    raw["vocabulary"] = [
        {"surface": "猫", "reading": "ねこ", "romaji": "neko", "lemma": "猫", "translation_zh_tw": "貓", "scene_id": f"s{i:02d}"}
        for i in range(1, 5)
    ]
    for scene in raw["scenes"]:
        for line in scene["lines"]:
            line["romaji"] = "neko."
    raw["scenes"][0]["lines"][0]["romaji"] = None
    raw["scenes"][1]["lines"][0]["spans"] = [{"text": "猫。"}]
    report = validate_book(BookSpec.model_validate(raw), load_level_profile("0A"))
    assert {issue.code for issue in report.errors} >= {"romaji_required", "kanji_reading_required"}

@pytest.mark.parametrize("romaji", ["とうきょう", "Tokyo / 東京", "tokei_"])
def test_level_zero_rejects_noncanonical_romaji_characters(romaji: str) -> None:
    book = make_schema_two_book()
    line = book.scenes[0].lines[0].model_copy(update={"romaji": romaji})
    scene = book.scenes[0].model_copy(update={"lines": (line,)})
    report = validate_book(book.model_copy(update={"scenes": (scene, *book.scenes[1:])}), load_level_profile("0A"))
    assert "romaji_format_invalid" in {issue.code for issue in report.errors}
```

Create this helper beside `make_book()` so every synthetic line has romaji and the first four scenes supply unique vocabulary lemmas:

```python
def make_schema_two_book(*, character_count: int = 200, scene_count: int = 8) -> BookSpec:
    raw = make_book(character_count=character_count, scene_count=scene_count).model_dump(mode="json")
    raw["schema_version"] = 2
    for scene in raw["scenes"]:
        for line in scene["lines"]:
            line["romaji"] = "neko."
    raw["vocabulary"] = [
        {
            "surface": "猫",
            "reading": "ねこ",
            "romaji": "neko",
            "lemma": f"猫-{index}",
            "translation_zh_tw": f"貓-{index}",
            "scene_id": raw["scenes"][index - 1]["id"],
        }
        for index in range(1, 5)
    ]
    return BookSpec.model_validate(raw)
```

- [ ] **Step 5: Run the validation tests and confirm the expected failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_validation.py -q
```

Expected: FAIL because the profile and validator do not yet carry romaji or kanji-reading policy.

- [ ] **Step 6: Add exact level policy and validation codes**

Add these fields to `LevelProfile` and `config/levels/0a.yaml`:

```yaml
require_romaji: true
require_kanji_readings: true
romanization_system: modified_hepburn
vocabulary_count:
  min: 4
  max: 6
```

Use a compiled allowed-character pattern in `validation.py`:

```python
ROMAJI_PATTERN = re.compile(r"[A-Za-zĀĪŪĒŌāīūēō'.,!? -]+")

def _contains_kanji(value: str) -> bool:
    return any(0x3400 <= ord(character) <= 0x9FFF for character in value)
```

Emit `book_schema_version_required`, `romaji_required`, `romaji_format_invalid`, `kanji_reading_required`, and `vocabulary_count_invalid` errors with exact `scenes[i].lines[j]` or `vocabulary` paths. This lint checks format only; it never generates or silently changes canonical romaji.

- [ ] **Step 7: Upgrade the minimal fixture and regenerate the schema**

Change `tests/fixtures/minimal-book/book.yaml` to schema 2, add `romaji` to every line, and add four unique vocabulary entries tied to existing scenes. Then run:

```bash
caffeinate -i -m uv run python -c 'from pathlib import Path; from jgr.io import export_schemas; export_schemas(Path("schemas"))'
caffeinate -i -m uv run jgr schema check --json
```

Expected: JSON reports `"schemas_current": true` and `book.schema.json` includes `romaji` and `VocabularySpec`.

- [ ] **Step 8: Run focused tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_models.py tests/test_validation.py -q
caffeinate -i -m uv run ruff check src/jgr/models.py src/jgr/levels.py src/jgr/validation.py tests/test_models.py tests/test_validation.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/models.py src/jgr/levels.py src/jgr/validation.py config/levels/0a.yaml tests/test_models.py tests/test_validation.py tests/fixtures/minimal-book/book.yaml schemas/book.schema.json
caffeinate -i -m git commit -m "feat: add schema two learning annotations"
```

Expected: all commands pass and the commit contains no book production data yet.

---

### Task 2: Migrate all ten canonical books and deterministic exports

**Files:**
- Modify: `books/level-0a/batch-0001/*/book.yaml`
- Modify: `books/level-0a/batch-0001/*/script.ja.md`
- Modify: `books/level-0a/batch-0001/*/narration.ja.txt`
- Modify: `books/level-0a/batch-0001/*/translation.zh-TW.md`
- Modify: `books/level-0a/batch-0001/*/storyboard.yaml`
- Create: `books/level-0a/batch-0001/*/vocabulary.md`
- Modify: `src/jgr/export.py`
- Modify: `tests/test_export.py`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_models.py`
- Modify: `catalog/books.yaml`
- Create: `reports/batch-0001/schema2-content-review.md`

**Interfaces:**
- Consumes: schema-2 `BookSpec`, `VocabularySpec`, and level validation from Task 1.
- Produces: ten validated schema-2 sources, deterministic human-review exports, and a catalog truthfully invalidated to `draft` until each v4 manifest is built.

- [ ] **Step 1: Write failing export tests**

Add assertions that `export_book()` returns `vocabulary.md`, places each romaji line directly below its Japanese line in `script.ja.md`, and renders vocabulary in canonical order:

```python
def test_export_includes_reviewable_romaji_and_vocabulary(tmp_path: Path) -> None:
    book = BookSpec.model_validate(VALID_V2_BOOK)
    generated = export_book(book, tmp_path)
    assert [path.name for path in generated] == [
        "narration.ja.txt",
        "script.ja.md",
        "storyboard.yaml",
        "translation.zh-TW.md",
        "vocabulary.md",
    ]
    assert "朝（あさ）です\n\n*asa desu.*" in (tmp_path / "script.ja.md").read_text(encoding="utf-8")
    assert "1. 時計（とけい） — *tokei* — 時鐘 — `s01`" in (tmp_path / "vocabulary.md").read_text(encoding="utf-8")
```

- [ ] **Step 2: Run the export test and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_export.py -q
```

Expected: FAIL because `vocabulary.md` and romaji script lines do not exist.

- [ ] **Step 3: Extend deterministic exports**

Add `_render_vocabulary(book: BookSpec) -> str` and include it in `export_book()`:

```python
def _render_vocabulary(book: BookSpec) -> str:
    lines = [f"# {book.title} — ことば"]
    lines.extend(
        f"{index}. {item.surface}（{item.reading}） — *{item.romaji}* — "
        f"{item.translation_zh_tw} — `{item.scene_id}`"
        for index, item in enumerate(book.vocabulary, start=1)
    )
    return "\n\n".join(lines) + "\n"
```

Update `_render_script` so every Japanese display line is followed by its canonical italic romaji. Keep `narration.ja.txt` Japanese-only because it is the TTS audit source.

- [ ] **Step 4: Add the exact `0001` romaji and vocabulary data**

Set `schema_version: 2` and add these exact line values:

```yaml
s01-l01: "asa desu. ima wa shichiji desu. tokei o mite, Mina wa me o akemasu."
s01-l02: "ohayō. kyō mo ii asa desu."
s02-l01: "Mina wa beddo kara okimasu. kyō mo shigoto ga arimasu."
s02-l02: "mizu mo nomimasu. kyō mo hayaku okimashita."
s03-l01: "kāten to mado o akemasu. sora wa aoi desu. ii tenki desu."
s03-l02: "aoi sora ga suki desu."
s04-l01: "kao o araimasu. shiroi shatsu o kimasu."
s04-l02: "Mina wa genki desu."
s05-l01: "daidokoro de pan o tabemasu. atatakai kōhī mo nomimasu."
s05-l02: "oishii desu."
s06-l01: "okane to denwa to kagi o mochimasu."
s06-l02: "arimasu. daijōbu desu. kaban o mochimasu."
s07-l01: "Mina wa genkan de kutsu o hakimasu. doa o shimemasu."
s07-l02: "ittekimasu. kyō mo ikimasu."
s08-l01: "akarui michi o yukkuri arukimasu. atarashii hi ga hajimarimasu."
s08-l02: "kyō mo genki ni ikimasu."
```

Add this exact vocabulary list:

```yaml
vocabulary:
  - {surface: 時計, reading: とけい, romaji: tokei, lemma: 時計, translation_zh_tw: 時鐘, scene_id: s01}
  - {surface: 起きます, reading: おきます, romaji: okimasu, lemma: 起きる, translation_zh_tw: 起床, scene_id: s02}
  - {surface: 空, reading: そら, romaji: sora, lemma: 空, translation_zh_tw: 天空, scene_id: s03}
  - {surface: 飲みます, reading: のみます, romaji: nomimasu, lemma: 飲む, translation_zh_tw: 喝, scene_id: s05}
  - {surface: 鍵, reading: かぎ, romaji: kagi, lemma: 鍵, translation_zh_tw: 鑰匙, scene_id: s06}
```

- [ ] **Step 5: Migrate books `0002`–`0010` using the approved vocabulary matrix**

Set every source to schema 2, add reviewed Modified Hepburn romaji to every story line, and add exactly these five items per book:

| Book | Surface / reading / romaji / lemma / Traditional Chinese / scene |
|---|---|
| 0002 | `かさ / かさ / kasa / かさ / 雨傘 / s01`; `雨 / あめ / ame / 雨 / 雨 / s01`; `持ち手 / もちて / mochite / 持ち手 / 傘柄 / s03`; `名札 / なふだ / nafuda / 名札 / 姓名牌 / s03`; `笑います / わらいます / waraimasu / 笑う / 笑 / s06` |
| 0003 | `駅 / えき / eki / 駅 / 車站 / s01`; `切符 / きっぷ / kippu / 切符 / 車票 / s02`; `電車 / でんしゃ / densha / 電車 / 電車 / s04`; `ホーム / ほーむ / hōmu / ホーム / 月台 / s03`; `階段 / かいだん / kaidan / 階段 / 樓梯 / s06` |
| 0004 | `カフェ / かふぇ / kafe / カフェ / 咖啡店 / s01`; `メニュー / めにゅー / menyū / メニュー / 菜單 / s02`; `コーヒー / こーひー / kōhī / コーヒー / 咖啡 / s03`; `ケーキ / けーき / kēki / ケーキ / 蛋糕 / s04`; `座ります / すわります / suwarimasu / 座る / 坐下 / s08` |
| 0005 | `椅子 / いす / isu / 椅子 / 椅子 / s02`; `ベッド / べっど / beddo / ベッド / 床 / s03`; `箱 / はこ / hako / 箱 / 箱子 / s04`; `後ろ / うしろ / ushiro / 後ろ / 後面 / s05`; `抱きます / だきます / dakimasu / 抱く / 抱 / s08` |
| 0006 | `店 / みせ / mise / 店 / 商店 / s01`; `かご / かご / kago / かご / 購物籃 / s02`; `人参 / にんじん / ninjin / 人参 / 胡蘿蔔 / s03`; `卵 / たまご / tamago / 卵 / 雞蛋 / s04`; `袋 / ふくろ / fukuro / 袋 / 袋子 / s08` |
| 0007 | `休み / やすみ / yasumi / 休み / 假日 / s01`; `公園 / こうえん / kōen / 公園 / 公園 / s01`; `本 / ほん / hon / 本 / 書 / s02`; `雨 / あめ / ame / 雨 / 雨 / s03`; `お茶 / おちゃ / ocha / お茶 / 茶 / s06` |
| 0008 | `カメラ / かめら / kamera / カメラ / 相機 / s01`; `写真 / しゃしん / shashin / 写真 / 照片 / s01`; `ポスト / ぽすと / posuto / ポスト / 郵筒 / s02`; `自転車 / じてんしゃ / jitensha / 自転車 / 自行車 / s03`; `撮ります / とります / torimasu / 撮る / 拍攝 / s02` |
| 0009 | `時計 / とけい / tokei / 時計 / 時鐘 / s01`; `机 / つくえ / tsukue / 机 / 桌子 / s01`; `片付けます / かたづけます / katazukemasu / 片付ける / 整理 / s01`; `カップ / かっぷ / kappu / カップ / 杯子 / s03`; `花 / はな / hana / 花 / 花 / s06` |
| 0010 | `箱 / はこ / hako / 箱 / 箱子 / s02`; `しおり / しおり / shiori / しおり / 書籤 / s03`; `紙 / かみ / kami / 紙 / 紙 / s03`; `花 / はな / hana / 花 / 花 / s02`; `読みます / よみます / yomimasu / 読む / 閱讀 / s06` |

For every line, romanize the existing `spoken` reading rather than the kanji spelling; use `wa/e/o` for particles, macrons for long vowels, initial capitals only for `Mina`, `Ken`, `Yuki`, and `Mugi`, and preserve sentence punctuation. Do not use an automatic runtime transliterator.

- [ ] **Step 6: Invalidate stale catalog claims without touching legacy manifests**

Set all ten entries in `catalog/books.yaml` to `state: draft` and remove `book_dir`, `manifest`, and `manifest_sha256`. Do not edit or delete any existing `manifest.json`. Replace the state-specific catalog test with a general invariant:

```python
def test_committed_catalog_entries_have_truthful_revision_tracking() -> None:
    project_root = Path(__file__).resolve().parents[1]
    catalog = Catalog.model_validate(yaml.safe_load((project_root / "catalog/books.yaml").read_text()))
    assert [entry.id for entry in catalog.books] == [f"{index:04}" for index in range(1, 11)]
    for entry in catalog.books:
        if entry.manifest is None:
            assert entry.state is BuildState.DRAFT
            assert entry.book_dir is None
            assert entry.manifest_sha256 is None
            continue
        manifest_path = project_root / entry.manifest
        assert manifest_path.is_file()
        assert sha256_file(manifest_path) == entry.manifest_sha256
        assert BuildManifest.model_validate_json(manifest_path.read_text()).state is entry.state
```

Record the ten-book romaji/vocabulary review method and outcome in `reports/batch-0001/schema2-content-review.md`. The report must explicitly say legacy manifests are historical evidence and no longer describe the changed canonical inputs.

- [ ] **Step 7: Regenerate and review all deterministic exports**

Run:

```bash
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --check --json
```

Expected: ten exported books, `"valid": true`, and `"current": true`. Review all ten `script.ja.md` files side-by-side with `narration.ja.txt`; fix any missing macron, particle spelling, name capitalization, or sentence boundary before continuing.

- [ ] **Step 8: Run focused tests and commit the content migration**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_export.py tests/test_cli.py tests/test_models.py tests/test_validation.py -q
caffeinate -i -m uv run ruff check src/jgr/export.py tests/test_export.py tests/test_cli.py
caffeinate -i -m git diff --check
git add src/jgr/export.py tests/test_export.py tests/test_cli.py tests/test_models.py books/level-0a/batch-0001 catalog/books.yaml reports/batch-0001/schema2-content-review.md
caffeinate -i -m git commit -m "content: add romaji and vocabulary to batch 0001"
```

Expected: the commit includes canonical YAML and small text exports only; no media files or manifest rewrites.

---

### Task 3: Create revision-safe v4 manifests

**Files:**
- Modify: `src/jgr/models.py`
- Modify: `src/jgr/manifest.py`
- Modify: `src/jgr/io.py`
- Modify: `tests/test_manifest.py`
- Modify: `tests/test_models.py`
- Generated: `schemas/manifest.schema.json`

**Interfaces:**
- Consumes: immutable legacy `manifest.json` and existing `sha256_file`/`advance_manifest`.
- Produces: `BuildManifest.artifact_version`, `BuildManifest.supersedes_manifest_sha256`, and `install_new_manifest(candidate, destination)` for the media pipeline.

- [ ] **Step 1: Write the immutability regression test**

```python
def test_new_revision_manifest_never_mutates_or_replaces_legacy_bytes(tmp_path: Path) -> None:
    legacy = tmp_path / "manifest.json"
    legacy.write_text('{"book_id":"0001","state":"final_qc_passed"}\n', encoding="utf-8")
    legacy_before = legacy.read_bytes()
    revision = BuildManifest(
        schema_version=2,
        book_id="0001",
        artifact_version="v4",
        supersedes_manifest_sha256=sha256_file(legacy),
    )
    destination = tmp_path / "manifest-v4.json"
    install_new_manifest(revision, destination)
    assert legacy.read_bytes() == legacy_before
    assert BuildManifest.model_validate_json(destination.read_text()).artifact_version == "v4"
    different = revision.model_copy(update={"metadata": {"changed": True}})
    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        install_new_manifest(different, destination)
```

- [ ] **Step 2: Run the manifest test and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_manifest.py::test_new_revision_manifest_never_mutates_or_replaces_legacy_bytes -q
```

Expected: FAIL because the version fields and installer do not exist.

- [ ] **Step 3: Add typed revision metadata and exclusive installation**

Extend `BuildManifest`:

```python
class BuildManifest(FrozenModel):
    schema_version: Literal[1, 2] = 1
    book_id: str
    artifact_version: str = "legacy"
    supersedes_manifest_sha256: str | None = Field(default=None, pattern=r"^[0-9a-f]{64}$")
    state: BuildState = BuildState.DRAFT
    input_sha256: dict[str, str] = Field(default_factory=dict)
    outputs: tuple[AssetRef, ...] = ()
    qa_report: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    history: tuple[StateTransition, ...] = ()
```

Implement `install_new_manifest` with stable JSON bytes, a candidate file in the destination directory, `os.link` for no-replace installation, same-hash reuse, and `ArtifactCollisionError` on a different existing hash. Do not call `os.replace` for this operation.

- [ ] **Step 4: Regenerate manifest schema and run tests**

Run:

```bash
caffeinate -i -m uv run python -c 'from pathlib import Path; from jgr.io import export_schemas; export_schemas(Path("schemas"))'
caffeinate -i -m uv run pytest tests/test_manifest.py tests/test_models.py -q
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m git diff --check
```

Expected: all tests pass; old committed manifests still parse as schema 1 with `artifact_version == "legacy"`.

- [ ] **Step 5: Commit**

```bash
git add src/jgr/models.py src/jgr/manifest.py src/jgr/io.py tests/test_manifest.py tests/test_models.py schemas/manifest.schema.json
caffeinate -i -m git commit -m "feat: preserve versioned media manifests"
```

---

### Task 4: Name audio purposes and synthesize vocabulary audio

**Files:**
- Modify: `src/jgr/media_config.py`
- Modify: `src/jgr/audio.py`
- Modify: `src/jgr/audition.py`
- Modify: `config/video.yaml`
- Modify: `config/voice-cast.yaml`
- Modify: `tests/test_voice_config.py`
- Modify: `tests/test_audio.py`
- Modify: `tests/test_audition.py`

**Interfaces:**
- Consumes: schema-2 `BookSpec.vocabulary`, pinned Nemo engine, and existing WAV audit/cache functions.
- Produces: `StoryPassName`, `synthesize_story`, `VocabularyAudioBuild`, `synthesize_vocabulary`, and normalized 48 kHz audio builds.

- [ ] **Step 1: Write failing config and audio tests**

Assert exact named purposes and narrator reuse:

```python
def test_voice_cast_uses_semantic_story_and_vocabulary_purposes() -> None:
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    assert cast.passes.guided_story.speed_scale == 0.88
    assert cast.passes.listening_story.speed_scale == 0.96
    assert cast.passes.vocabulary.speed_scale == 0.88

def test_vocabulary_audio_uses_narrator_and_canonical_readings(tmp_path: Path) -> None:
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    client = RecordingNemoClient()
    build = synthesize_vocabulary(
        book,
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    assert build.intro.item_id == "intro"
    assert [item.item_id for item in build.items] == ["v01", "v02", "v03", "v04", "v05"]
    assert client.audio_query_calls[0] == ("ことば", 10003)
    assert [call[0] for call in client.audio_query_calls[1:]] == ["とけい", "おきます", "そら", "のみます", "かぎ"]
    assert {call[0]["speedScale"] for call in client.synthesis_calls} == {0.88}
```

- [ ] **Step 2: Run the tests and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_voice_config.py tests/test_audio.py tests/test_audition.py -q
```

Expected: FAIL because the current config exposes `preview`/`readalong` and has no vocabulary build.

- [ ] **Step 3: Update exact media and voice configuration**

Change the approved video profile to include:

```yaml
credit_seconds: 5.0
vocabulary_intro_seconds: 7.0
vocabulary_card_seconds: 7.0
vocabulary_answer_delay_seconds: 2.0
vocabulary_audio_lead_seconds: 0.25
```

Change `config/voice-cast.yaml` to schema 2:

```yaml
passes:
  guided_story:
    speedScale: 0.88
    pitchScale: 0.0
    intonationScale: 1.0
    volumeScale: 1.0
    prePhonemeLength: 0.1
    postPhonemeLength: 0.1
  listening_story:
    speedScale: 0.96
    pitchScale: 0.0
    intonationScale: 1.0
    volumeScale: 1.0
    prePhonemeLength: 0.1
    postPhonemeLength: 0.1
  vocabulary:
    speedScale: 0.88
    pitchScale: 0.0
    intonationScale: 1.0
    volumeScale: 1.0
    prePhonemeLength: 0.1
    postPhonemeLength: 0.1
```

Rename audition labels to `guided-story` and `listening-story` without deleting historical audition WAVs.

- [ ] **Step 4: Refactor synthesis around one private clip primitive**

Expose these exact types and signatures from `audio.py`:

```python
StoryPassName = Literal["guided_story", "listening_story"]

@dataclass(frozen=True)
class VocabularyAudioArtifact:
    item_id: str
    source_text: str
    spoken_text: str
    style_id: int
    cache_key: str
    path: Path
    query_path: Path
    sha256: str
    duration_seconds: float
    reused: bool

@dataclass(frozen=True)
class VocabularyAudioBuild:
    book_id: str
    intro: VocabularyAudioArtifact
    items: tuple[VocabularyAudioArtifact, ...]
    warnings: tuple[str, ...] = ()

def synthesize_story(
    book: BookSpec,
    *,
    pass_name: StoryPassName,
    cast: VoiceCast,
    artifact_root: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
) -> AudioBuild: ...

def synthesize_vocabulary(
    book: BookSpec,
    *,
    cast: VoiceCast,
    artifact_root: Path,
    client: NemoSynthesisClient,
    pronunciation_dictionary: PronunciationDictionary | None,
) -> VocabularyAudioBuild: ...
```

Use a single private `_synthesize_clip` for cache key, query audit, collision, silence, and clipping logic. Store story audio under `audio/{book.id}/v4/{pass_name}` and vocabulary under `audio/{book.id}/v4/vocabulary`. The vocabulary item text is `VocabularySpec.reading`, not a runtime reading of `surface`.

- [ ] **Step 5: Add normalization helpers without losing provenance**

Add `normalize_story_build(build, artifact_root, profile) -> AudioBuild` and `normalize_vocabulary_build(build, artifact_root, profile) -> VocabularyAudioBuild`. Each artifact gets a path under a sibling `-normalized` directory, 48 kHz mono PCM, a recalculated SHA-256 and duration, while retaining the original query path and cache key.

- [ ] **Step 6: Run focused tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_voice_config.py tests/test_audio.py tests/test_audition.py tests/test_text_render.py::test_committed_video_profile_matches_approved_output_contract -q
caffeinate -i -m uv run ruff check src/jgr/media_config.py src/jgr/audio.py src/jgr/audition.py tests/test_voice_config.py tests/test_audio.py tests/test_audition.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/media_config.py src/jgr/audio.py src/jgr/audition.py config/video.yaml config/voice-cast.yaml tests/test_voice_config.py tests/test_audio.py tests/test_audition.py tests/test_text_render.py
caffeinate -i -m git commit -m "feat: add semantic story and vocabulary audio"
```

---

### Task 5: Build the semantic v4 timeline and delayed subtitles

**Files:**
- Modify: `src/jgr/timeline.py`
- Modify: `src/jgr/subtitles.py`
- Modify: `tests/test_timeline.py`
- Modify: `tests/test_subtitles.py`

**Interfaces:**
- Consumes: normalized guided/listening `AudioBuild`, normalized `VocabularyAudioBuild`, schema-2 `BookSpec`, and `VideoProfile`.
- Produces: `build_timeline(book, story_audio, vocabulary_audio, profile) -> Timeline`, `Timeline.audio_cues`, `Timeline.story_cues`, and language-filtered SRT.

- [ ] **Step 1: Replace the old timeline test with an exact semantic fixture**

Use a schema-2 two-scene book with four vocabulary items. Give every story WAV and vocabulary WAV a 1.0-second duration. Assert cue kinds in this exact order:

```python
assert [cue.kind for cue in timeline.cues] == [
    "cover",
    "guided_story_line", "guided_story_line",
    "listening_transition",
    "listening_story_line", "listening_story_line",
    "vocabulary_intro",
    "vocabulary_prompt", "vocabulary_reveal",
    "vocabulary_prompt", "vocabulary_reveal",
    "vocabulary_prompt", "vocabulary_reveal",
    "vocabulary_prompt", "vocabulary_reveal",
    "credit",
]
assert timeline.duration_ms == 57_000
assert timeline.cues[1].start_ms == 3_000
assert timeline.cues[3].start_ms == 9_000
assert timeline.cues[4].start_ms == 11_000
assert timeline.cues[6].start_ms == 17_000
assert timeline.cues[7].start_ms == 24_000
assert timeline.cues[7].audio_start_ms == 24_250
assert timeline.cues[7].audio_end_ms == 25_250
assert timeline.cues[7].end_ms == 27_250
assert timeline.cues[8].start_ms == 27_250
assert timeline.cues[8].audio_start_ms == 27_500
assert timeline.cues[8].end_ms == 31_000
assert timeline.cues[-1].start_ms == 52_000
assert timeline.cues[-1].end_ms == 57_000
```

- [ ] **Step 2: Run the timeline test and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_timeline.py -q
```

Expected: FAIL because the current timeline only knows cover, line, intermission, and credit.

- [ ] **Step 3: Implement semantic cue types and timing**

Define:

```python
CueKind = Literal[
    "cover",
    "guided_story_line",
    "listening_transition",
    "listening_story_line",
    "vocabulary_intro",
    "vocabulary_prompt",
    "vocabulary_reveal",
    "credit",
]
```

Extend `TimelineCue` with `romaji`, `reading`, `vocabulary_index`, and `lemma`. Guided and listening cues both carry subtitle text, but only guided cues carry `active_line_id`. Vocabulary prompt cues carry no Traditional Chinese; reveal cues carry it. Reject a card when first audio + two-second delay + second audio + configured leads cannot fit inside seven seconds.

- [ ] **Step 4: Write failing subtitle tests for prompt/reveal behavior**

```python
def test_vocabulary_translation_starts_at_reveal_not_prompt() -> None:
    timeline = sample_v4_timeline()
    ja = parse_srt(render_srt(timeline, "ja"))
    zh = parse_srt(render_srt(timeline, "zh-TW"))
    assert any(cue.text == "時計" and cue.start_ms == 24_000 for cue in ja)
    assert not any(cue.text == "時鐘" and cue.start_ms < 27_250 for cue in zh)
    assert any(cue.text == "時鐘" and cue.start_ms == 27_250 for cue in zh)
    assert all("asa" not in cue.text for cue in ja)
```

- [ ] **Step 5: Derive subtitles from language-specific cue selection**

Add `Timeline.subtitle_cues(language)` or an equivalent private selector. Japanese includes both story passes, vocabulary intro, prompt, and reveal Japanese text. Traditional Chinese includes both story passes and vocabulary reveal only. It excludes vocabulary intro and prompt rather than emitting blank SRT blocks.

- [ ] **Step 6: Run focused tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_timeline.py tests/test_subtitles.py -q
caffeinate -i -m uv run ruff check src/jgr/timeline.py src/jgr/subtitles.py tests/test_timeline.py tests/test_subtitles.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/timeline.py src/jgr/subtitles.py tests/test_timeline.py tests/test_subtitles.py
caffeinate -i -m git commit -m "feat: add guided listening and vocabulary timeline"
```

---

### Task 6: Render romaji, vocabulary cards, transition, and exact credits

**Files:**
- Modify: `src/jgr/text_render.py`
- Create: `src/jgr/vocabulary_render.py`
- Modify: `tests/test_text_render.py`
- Create: `tests/test_vocabulary_render.py`

**Interfaces:**
- Consumes: schema-2 story lines and vocabulary items, approved illustration paths, `FontBundle`, and `VideoProfile`.
- Produces: canonical story and card PNGs plus exact visible-text metadata for QA.

- [ ] **Step 1: Write failing story-frame and card tests**

Add tests that compare prompt/reveal pixels and safe bounds:

```python
def test_guided_frame_renders_romaji_below_japanese(tmp_path: Path) -> None:
    rendered = render_scene_frame(
        book.scenes[0],
        active_line_id="s01-l01",
        illustration_path=source,
        output_path=tmp_path / "guided.png",
        font_bundle=bundle,
        profile=profile,
    )
    assert rendered.visible_text == (
        "朝です。今は七時です。時計を見て、ミナは目を開けます。",
        "asa desu. ima wa shichiji desu. tokei o mite, Mina wa me o akemasu.",
        "おはよう。今日もいい朝です。",
        "ohayō. kyō mo ii asa desu.",
    )
    assert rendered.text_bounds[3] <= profile.text_panel_bottom

def test_vocabulary_prompt_hides_chinese_and_reveal_adds_it(tmp_path: Path) -> None:
    prompt = render_vocabulary_card(item, state="prompt", index=1, total=5, illustration_path=source, output_path=tmp_path / "prompt.png", font_bundle=bundle, profile=profile)
    reveal = render_vocabulary_card(item, state="reveal", index=1, total=5, illustration_path=source, output_path=tmp_path / "reveal.png", font_bundle=bundle, profile=profile)
    assert prompt.visible_text == ("ことば 1 / 5", "時計", "とけい", "tokei")
    assert reveal.visible_text == (*prompt.visible_text, "時鐘")
    assert prompt.sha256 != reveal.sha256
```

- [ ] **Step 2: Run renderer tests and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_text_render.py tests/test_vocabulary_render.py -q
```

Expected: FAIL because story romaji, card renderer, visible text metadata, new transition copy, and two-line credit do not exist.

- [ ] **Step 3: Add visible text metadata and guided story layout**

Extend `RenderedImage` with `visible_text: tuple[str, ...] = ()`. Keep ruby above the Japanese base line and render canonical romaji below it. Use the existing panel safe margins; choose base/ruby/romaji sizes from `(48, 22, 20)`, `(40, 18, 18)`, or `(34, 15, 16)` according to lines per scene, and fail if any rendered bound exceeds `text_panel_bottom`. Active Japanese, ruby, and romaji use the same accent color; inactive lines use the same dark neutral color.

- [ ] **Step 4: Create the isolated 58/42 vocabulary renderer**

Expose these exact functions in `src/jgr/vocabulary_render.py`:

```python
CardState = Literal["prompt", "reveal"]

def render_vocabulary_intro(
    *, output_path: Path, font_bundle: FontBundle, profile: VideoProfile
) -> RenderedImage: ...

def render_vocabulary_card(
    item: VocabularySpec,
    *,
    state: CardState,
    index: int,
    total: int,
    illustration_path: Path,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> RenderedImage: ...
```

The left crop is exactly 58% of 1920 pixels and the right panel is the remainder. The intro displays `ことば` and `kotoba`. Prompt never draws `translation_zh_tw`; reveal draws it in a separate fixed region. Reject indices outside `1..total`, totals outside `4..6`, and text outside the safe panel.

- [ ] **Step 5: Replace transition and credit copy exactly**

`render_intermission` draws only `もういちど　ききましょう`. `render_credit` draws these centered lines and returns their newline-joined exact value:

```python
PRODUCTION_CREDIT = "企画・制作：Vincent Chou／Japanese Graded Readers"
VOICE_CREDIT = "音声：VOICEVOX Nemo"
EXACT_CREDIT_TEXT = f"{PRODUCTION_CREDIT}\n{VOICE_CREDIT}"
```

Remove `オリジナル制作` and `文字といっしょに` from canonical renderers and tests.

- [ ] **Step 6: Run tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_text_render.py tests/test_vocabulary_render.py -q
caffeinate -i -m uv run ruff check src/jgr/text_render.py src/jgr/vocabulary_render.py tests/test_text_render.py tests/test_vocabulary_render.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/text_render.py src/jgr/vocabulary_render.py tests/test_text_render.py tests/test_vocabulary_render.py
caffeinate -i -m git commit -m "feat: render romaji vocabulary and production credits"
```

---

### Task 7: Bind v4 video assembly and final QA to canonical states

**Files:**
- Modify: `src/jgr/video.py`
- Modify: `src/jgr/media_qa.py`
- Modify: `tests/test_video.py`
- Modify: `tests/test_media_qa.py`

**Interfaces:**
- Consumes: semantic `Timeline`, canonical frame maps, normalized audio maps, `BookSpec`, and approved source illustrations.
- Produces: `VideoBuild`, provenance hashes, `FinalQaEvidence`, and fail-closed `QaReport` for all story/vocabulary/credit states.

- [ ] **Step 1: Write failing cue-key and assembly tests**

Assert these stable keys:

```python
assert cue_key(guided) == "guided-story:s01-l01"
assert cue_key(listening) == "listening-story:s01-l01"
assert cue_key(intro) == "vocabulary:intro"
assert cue_key(prompt) == "vocabulary:01:prompt"
assert cue_key(reveal) == "vocabulary:01:reveal"
assert cue_key(credit) == "credit"
```

Update the staged-render fixture so every cue with `audio_path` receives audio, including vocabulary intro, prompt, and reveal; cover, transition, and credit receive generated silence.

- [ ] **Step 2: Run video tests and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_video.py -q
```

Expected: FAIL because `cue_key` and audio selection only understand the old line cue.

- [ ] **Step 3: Make video assembly semantic-cue agnostic**

Use `cue.audio_path is not None` rather than `cue.kind == "line"` to decide whether a segment needs narration. Require a unique frame key for every cue. Preserve global 30 fps frame quantization, collision-safe installation, source/staged/output hashes, loudness normalization, and faststart.

- [ ] **Step 4: Write failing final-evidence tests**

Extend `FinalQaEvidence` test construction with `book` and `illustration_paths`. Add failures for:

```python
assert "listening frame is not image-only" in validate_final_evidence(text_bearing_listening, profile)
assert "vocabulary prompt contains translation" in validate_final_evidence(chinese_prompt, profile)
assert "credit text is not exact" in validate_final_evidence(wrong_credit, profile)
assert "Traditional Chinese subtitles reveal vocabulary too early" in validate_final_evidence(early_zh_srt, profile)
```

- [ ] **Step 5: Re-render canonical states during QA**

Change `FinalQaEvidence` to include:

```python
@dataclass(frozen=True)
class FinalQaEvidence:
    book: BookSpec
    timeline: Timeline
    font_bundle: FontBundle
    illustration_paths: Mapping[str, Path]
    frame_paths: Mapping[str, Path]
    audio_paths: Mapping[str, Path]
    ja_subtitle_path: Path
    zh_tw_subtitle_path: Path
    thumbnail_path: Path
    credit_text: str
```

In a temporary directory, reproduce guided, raw listening, vocabulary intro/prompt/reveal, transition, and credit frames from `book` plus source illustrations, then compare SHA-256 to the evidence frame map. This makes a text-bearing listening image or translation-bearing prompt fail even if it was also used as the renderer input. Use `timeline.audio_cues` for expected audio and verify vocabulary prompt/reveal can reference the same source WAV hash.

- [ ] **Step 6: Keep rendered-video checks for every new cue**

Retain midpoint extraction, local tile comparison, credit glyph mask, narration RMS/fingerprint, full decode, black-frame detection, duration, codec, loudness, subtitle, thumbnail, and provenance checks. Update the exact credit comparison to `EXACT_CREDIT_TEXT`.

- [ ] **Step 7: Run media tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_video.py tests/test_media_qa.py -q
caffeinate -i -m uv run ruff check src/jgr/video.py src/jgr/media_qa.py tests/test_video.py tests/test_media_qa.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/video.py src/jgr/media_qa.py tests/test_video.py tests/test_media_qa.py
caffeinate -i -m git commit -m "feat: verify semantic v4 media evidence"
```

---

### Task 8: Add one reproducible media build command

**Files:**
- Create: `src/jgr/media_pipeline.py`
- Modify: `src/jgr/cli.py`
- Create: `tests/test_media_pipeline.py`
- Modify: `tests/test_cli.py`

**Interfaces:**
- Consumes: all Tasks 1–7 plus `NemoClient`, project root, book directory, and durable artifact root.
- Produces: `build_book_media` returning `MediaPipelineResult` and `jgr media build` JSON output with exact paths/hashes.

- [ ] **Step 1: Write the failing orchestration test with fakes**

Use a one-scene schema-2 book, `RecordingNemoClient`, tiny generated WAVs, a fake video encoder that writes deterministic bytes, and real frame/subtitle functions. Assert ordered calls and versioned paths:

```python
result = build_book_media(
    book_dir=book_dir,
    project_root=PROJECT_ROOT,
    artifact_root=tmp_path / "artifacts",
    artifact_version="v4",
    nemo_client=RecordingNemoClient(),
    render_video=fake_render_video,
    validate_rendered_video=fake_validate_video,
)
assert result.preview_path.name == "0001-preview-v4.mp4"
assert result.final_path.name == "0001-final-v4.mp4"
assert result.ja_subtitle_path.as_posix().endswith("subtitles/v4/ja.srt")
assert result.zh_tw_subtitle_path.as_posix().endswith("subtitles/v4/zh-TW.srt")
assert result.manifest.book_id == "0001"
assert result.manifest.artifact_version == "v4"
assert result.manifest.state is BuildState.FINAL_QC_PASSED
assert legacy_manifest.read_bytes() == legacy_before
```

- [ ] **Step 2: Run the pipeline test and confirm failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_media_pipeline.py -q
```

Expected: FAIL because `media_pipeline` does not exist.

- [ ] **Step 3: Define pipeline result and path policy**

```python
@dataclass(frozen=True)
class MediaPipelineResult:
    book_id: str
    artifact_version: str
    preview_path: Path
    final_path: Path
    thumbnail_path: Path
    ja_subtitle_path: Path
    zh_tw_subtitle_path: Path
    qa_report: QaReport
    manifest: BuildManifest

class MediaNemoClient(NemoSynthesisClient, Protocol):
    def engine_version(self) -> str: ...
    def speakers(self) -> tuple[NemoSpeaker, ...]: ...

def build_book_media(
    *,
    book_dir: Path,
    project_root: Path,
    artifact_root: Path,
    artifact_version: Literal["v4"],
    nemo_client: MediaNemoClient,
    render_video: Callable[..., VideoBuild] = render_book_video,
    validate_rendered_video: Callable[..., QaReport] = validate_video,
) -> MediaPipelineResult: ...
```

Reject non-`v4`, unresolved paths, missing book images, non-schema-2 content, invalid level reports, engine/cast mismatch, and any pre-existing different-hash output. Use:

- guided audio: `audio/0001/v4/guided_story/{line-id}-{cache-key}.wav`
- listening audio: `audio/0001/v4/listening_story/{line-id}-{cache-key}.wav`
- vocabulary audio: `audio/0001/v4/vocabulary/{item-id}-{cache-key}.wav`
- frames: `video/0001/v4/frames/{cue-key}.png`
- intermediate segments: `video/0001/v4/build-preview/` and `video/0001/v4/build-final/`
- preview: `video/0001/0001-preview-v4.mp4`
- final: `video/0001/0001-final-v4.mp4`
- thumbnail: `thumbnails/0001-v4.jpg`
- tracked subtitles: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/ja.srt` and `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/zh-TW.srt`
- tracked automated QA: `reports/batch-0001/0001-v4-media-qa.json`
- tracked manifest: `books/level-0a/batch-0001/0001-asa-desu/manifest-v4.json`

- [ ] **Step 4: Orchestrate the full data flow in one function**

The function performs, in order: load/validate book → validate font/config/cast → synthesize and normalize guided/listening/vocabulary audio → build timeline → render every canonical frame → write and parse both versioned SRTs → render preview and final MP4 → run final evidence/video QA → write `0001-v4-media-qa.json` → construct sequential manifest transitions through `final_qc_passed` → exclusively install `manifest-v4.json`. On any failure, retain the book-specific `video/0001/v4/build-preview` and `build-final` diagnostics, install no final manifest, and leave all legacy bytes unchanged.

- [ ] **Step 5: Add the Typer command**

Register `media_app` and expose:

```text
jgr media build BOOK_DIR \
  --artifact-root /Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001 \
  --artifact-version v4 \
  --base-url http://127.0.0.1:50121 \
  --project-root /Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001 \
  --json
```

The JSON contains book ID, version, preview/final/subtitle/thumbnail relative paths, all SHA-256 values, duration, QA pass flag, and manifest path. It contains no absolute path, credentials, speaker UUID beyond the committed config, or YouTube operation.

- [ ] **Step 6: Run focused tests and commit**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_media_pipeline.py tests/test_cli.py -q
caffeinate -i -m uv run ruff check src/jgr/media_pipeline.py src/jgr/cli.py tests/test_media_pipeline.py tests/test_cli.py
caffeinate -i -m uv run mypy src
caffeinate -i -m git diff --check
git add src/jgr/media_pipeline.py src/jgr/cli.py tests/test_media_pipeline.py tests/test_cli.py
caffeinate -i -m git commit -m "feat: add reproducible v4 media build"
```

---

### Task 9: Synchronize project documentation and run the release-quality gate

**Files:**
- Modify: `README.md`
- Modify: `docs/design.md`
- Modify: `docs/plans/2026-12-03-japanese-graded-readers-audio-video-implementation.md`
- Modify: `docs/content/batch-0001-pattern-map.md` only if vocabulary choices affect its duplicate-pattern findings

**Interfaces:**
- Consumes: implemented v4 behavior and operator command.
- Produces: one non-contradictory project contract and a green repository gate before live media generation.

- [ ] **Step 1: Replace every active old-order statement**

Document the exact new order, Level 0A–1D romaji scope, delayed vocabulary reveal, 58/42 card, exact credits, v4 immutability, and `jgr media build`. Mark the 2026-12-03 audio/video plan's old pass-order sections as superseded by the approved design and this plan; do not rewrite its historical completed evidence.

- [ ] **Step 2: Search for contradictions**

Run:

```bash
rg -n "第一遍.*無字|第一遍.*只有插畫|第二遍.*文字|文字といっしょに|オリジナル制作|credit_seconds: 4|preview.*readalong" README.md docs config src tests
```

Expected: no active requirement preserves the old display order or obsolete copy. Historical report text about `v3` may remain when explicitly labeled historical.

- [ ] **Step 3: Run the full repository gate**

Run each command separately:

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

Expected: all commands pass, all ten books validate as schema 2, and exports report current.

- [ ] **Step 4: Commit and push the implementation checkpoint**

```bash
git add README.md docs/design.md docs/plans/2026-12-03-japanese-graded-readers-audio-video-implementation.md docs/content/batch-0001-pattern-map.md
caffeinate -i -m git commit -m "docs: align project with v4 learning flow"
caffeinate -i -m git push origin work/batch-0001
```

Verify the remote branch SHA with:

```bash
caffeinate -i -m git ls-remote --heads origin work/batch-0001
```

---

### Task 10: Produce and hand off the `0001 v4` pilot

**Files:**
- Create: `books/level-0a/batch-0001/0001-asa-desu/manifest-v4.json`
- Create: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/ja.srt`
- Create: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/zh-TW.srt`
- Create: `reports/batch-0001/0001-v4-media-qa.json`
- Create: `reports/batch-0001/0001-v4-audio-video-review.md`
- Modify: `catalog/books.yaml`
- Preserve unchanged: `books/level-0a/batch-0001/0001-asa-desu/manifest.json`
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-preview-v4.mp4`
- External create: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-final-v4.mp4`

**Interfaces:**
- Consumes: green Task 9 repository, pinned Nemo image, and approved book `0001` images.
- Produces: one final-QA-passed local pilot and a user hearing hand-off; no remaining-book render and no YouTube upload.

- [ ] **Step 1: Record immutable v3 baselines**

Run and save the hashes in the new review report before generating v4:

```bash
caffeinate -i -m shasum -a 256 \
  '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-preview-v3.mp4' \
  '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-final-v3.mp4' \
  books/level-0a/batch-0001/0001-asa-desu/manifest.json
```

Expected MP4 hashes remain `471e87ec14eed5486931947346e26f4958461886b16ee8ff98c347e9eb08868a` and `1cef185dc031661a613976fa20021ef113062fe0d985ca53d511aa77a67069bb`.

- [ ] **Step 2: Start the pinned Nemo engine under scoped power protection**

Start one explicitly tracked orchestration assertion in the same terminal, then the pinned container:

```bash
caffeinate -i &
JGR_CAFFEINATE_PID=$!
caffeinate -i -m docker run --rm -d \
  --name jgr-nemo-v4 \
  -p 127.0.0.1:50121:50021 \
  voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262
caffeinate -i -m uv run jgr nemo inspect --base-url http://127.0.0.1:50121 --json
```

Expected: engine `0.26.0`; all locked speaker UUID/style IDs validate before synthesis.

- [ ] **Step 3: Run the live v4 build**

```bash
caffeinate -i -m uv run jgr media build \
  books/level-0a/batch-0001/0001-asa-desu \
  --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' \
  --artifact-version v4 \
  --base-url http://127.0.0.1:50121 \
  --project-root /Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001 \
  --json
```

Expected: `qa_passed: true`, `manifest-v4.json`, two versioned SRTs, unique preview/final v4 hashes, and no different-hash collision.

- [ ] **Step 4: Stop the engine immediately after synthesis/build**

```bash
caffeinate -i -m docker stop jgr-nemo-v4
```

Confirm the named container no longer exists, then release the tracked orchestration assertion with `kill "$JGR_CAFFEINATE_PID"` followed by `wait "$JGR_CAFFEINATE_PID" 2>/dev/null || true`.

- [ ] **Step 5: Perform visual and automated audio evidence review**

Inspect at original resolution: cover, longest guided line, multi-ruby line, transition, one listening frame from every scene, vocabulary intro, all five prompt/reveal pairs, and credit. Confirm every listening frame equals its image-only canonical render and every prompt lacks Chinese. Review every retained VOICEVOX kana/accent query, normalized WAV report, cue fingerprint, style ID, and speed value. Record these checks in `reports/batch-0001/0001-v4-audio-video-review.md` with status `automated and visual QA passed; user hearing approval pending`; do not claim human hearing approval in this step.

- [ ] **Step 6: Re-run final media and repository gates**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_media_pipeline.py tests/test_media_qa.py tests/test_video.py -q
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --check --json
caffeinate -i -m git diff --check
```

Repeat the Step 1 SHA command and require all three legacy hashes to be unchanged.

- [ ] **Step 7: Update tracked revision evidence and catalog**

The v4 manifest must contain `artifact_version: v4`, the SHA-256 of legacy `manifest.json` in `supersedes_manifest_sha256`, v4 input/config/code hashes, preview/final/SRT/thumbnail asset references, `reports/batch-0001/0001-v4-media-qa.json` as its machine QA report, and sequential evidence ending at `final_qc_passed`. Update only the `0001` catalog entry to `final_qc_passed` with `manifest-v4.json`; books `0002`–`0010` remain truthfully `draft` with no active manifest reference until the post-pilot batch plan revalidates their content and assets.

- [ ] **Step 8: Commit and push the pilot evidence**

```bash
git add \
  books/level-0a/batch-0001/0001-asa-desu/manifest-v4.json \
  books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/ja.srt \
  books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/zh-TW.srt \
  reports/batch-0001/0001-v4-media-qa.json \
  reports/batch-0001/0001-v4-audio-video-review.md \
  catalog/books.yaml
caffeinate -i -m git commit -m "media: record book 0001 v4 pilot"
caffeinate -i -m git push origin work/batch-0001
caffeinate -i -m git ls-remote --heads origin work/batch-0001
```

Expected: remote SHA matches local HEAD; `git status --short --branch` is clean; `git ls-files` contains no WAV or MP4.

- [ ] **Step 9: Hand the pilot to the user and stop**

Provide the exact local preview/final paths, SHA-256 values, duration, and concise listening checklist. Ask the user to approve or request changes. Do not render `0002`–`0010`, create a playlist, or call YouTube until the user explicitly accepts this v4 pilot.
