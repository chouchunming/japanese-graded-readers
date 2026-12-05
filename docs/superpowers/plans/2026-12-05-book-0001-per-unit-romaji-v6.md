# Book 0001 Per-Unit Romaji v6 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Correct book `0001` so every guided-story and vocabulary-card romaji unit is horizontally centred under the Japanese character or inseparable mora unit it teaches, then build and QA a new immutable `v6` pilot without changing books `0002`–`0010` or any v4/v5 artifact.

**Architecture:** Schema 3 stores reviewed alignment units in canonical `book.yaml`: each unit owns Japanese text, optional furigana, romaji, and an explicit word-boundary flag. Pure composition helpers enforce exact Japanese, reading, spoken, and romaji reconstruction. One shared Pillow layout primitive measures three-row columns, groups units into unbreakable words, and is consumed by both the guided-story and vocabulary renderers. The media pipeline accepts schema 3 only for `v6`, keeps schema-2/v4/v5 compatibility, and writes a manifest that supersedes the immutable v5 manifest.

**Tech Stack:** Python 3.12, Pydantic 2, Typer, Pillow, PyYAML, VOICEVOX Nemo 0.26.0, ffmpeg/ffprobe 8.x, pytest, Ruff, mypy.

## Global Constraints

- Work in `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001` on branch `work/batch-0001`.
- The approved design is `docs/superpowers/specs/2026-12-05-per-unit-romaji-alignment-design.md`; implementation must not weaken it.
- The parent workflow observation is `obs-20261205-064051-65f748`. Reuse it; do not start a child observation.
- On macOS, every test, lint, schema export, validation, build, render, media inspection, Docker computation, commit, and push is a direct child of `caffeinate -i -m`. Keep one explicitly tracked `caffeinate -i` assertion alive across the implementation/build orchestration and stop it before hand-off or abandonment.
- Use TDD for every code task: run the named focused test and observe the intended failure, implement the smallest change, rerun it green, then run the listed regression set.
- Migrate and render only `books/level-0a/batch-0001/0001-asa-desu`. Books `0002`–`0010` and their derived files must remain byte-identical to commit `f864c11485ded2c219933bffe73dc7acc9bc4545`.
- Preserve the existing Japanese copy, Traditional Chinese translations, illustrations, cast, spoken Japanese, `0.88`/`0.96` pass speeds, subtitles, timing, and exact credits.
- Do not add romaji to the cover, intermission, listening-only pass, or credits.
- Existing legacy, v4, and v5 manifests and media are immutable. All corrected generated media uses the `v6` namespace.
- The durable artifact root is `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001`.
- Do not commit MP4, WAV, OAuth tokens, secrets, engine binaries, generated contact sheets, or uncompressed images.
- Do not render `0002`–`0010`, publish to YouTube, or change any external publication state.
- Do not claim human hearing approval. The plan ends after handing the v6 preview/final video to the owner for listening.

## File and Interface Map

- `src/jgr/models.py` — backward-compatible schema-3 alignment fields and exact cross-field composition rules.
- `src/jgr/alignment.py` — pure alignment-unit composition helpers shared by validation and rendering.
- `src/jgr/alignment_render.py` — shared three-row measurement, word grouping, wrapping, centring, and drawing primitive.
- `src/jgr/validation.py` — Level 0A acceptance of schema 2 or 3 plus schema-3 unit format errors with canonical paths.
- `src/jgr/export.py` — schema-3 deterministic export guard; public export formats remain unchanged.
- `src/jgr/text_render.py` — guided story uses aligned units; schema-2 legacy path, listening frame, and credits remain intact.
- `src/jgr/vocabulary_render.py` — prompt/reveal reuse the shared aligned block; Chinese reveal timing remains intact.
- `src/jgr/audio.py`, `src/jgr/timeline.py` — admit the `v6` artifact/schema-3 combination without changing audio/timeline semantics.
- `src/jgr/media_pipeline.py`, `src/jgr/cli.py` — v6 gating, v5 predecessor binding, immutable paths, fast reuse, and CLI acceptance.
- `books/level-0a/batch-0001/0001-asa-desu/book.yaml` — the only canonical book migrated to schema 3.
- `books/level-0a/batch-0001/0001-asa-desu/{script.ja.md,narration.ja.txt,translation.zh-TW.md,storyboard.yaml,vocabulary.md}` — deterministic exports of the migrated source.
- `books/level-0a/batch-0001/0001-asa-desu/manifest-v6.json` — final tracked manifest, created last after all v6 QA passes.
- `schemas/book.schema.json` — generated Pydantic schema; never hand-edit.
- `catalog/books.yaml`, `README.md`, `docs/design.md` — final v6 status and operator documentation only after a successful build.
- `reports/batch-0001/0001-v6-audio-video-review.md` — automated/visual review evidence and explicit pending hearing gate.
- `tests/test_models.py`, `tests/test_validation.py`, `tests/test_export.py` — schema/composition/export contracts.
- `tests/test_alignment_render.py`, `tests/test_text_render.py`, `tests/test_vocabulary_render.py` — geometry, wrapping, colour, and renderer integration.
- `tests/test_timeline.py`, `tests/test_audio.py`, `tests/test_media_pipeline.py`, `tests/test_cli.py`, `tests/test_manifest.py`, `tests/test_media_qa.py` — version compatibility, immutable namespace, fast-reuse, and QA regression gates.

---

### Task 1: Add schema-3 alignment contracts and composition helpers

**Files:**
- Create: `src/jgr/alignment.py`
- Modify: `src/jgr/models.py`
- Modify: `src/jgr/validation.py`
- Modify: `src/jgr/export.py`
- Modify: `tests/test_models.py`
- Modify: `tests/test_validation.py`
- Modify: `tests/test_export.py`
- Generated: `schemas/book.schema.json`

**Public shapes:**

```python
class RubySpan(FrozenModel):
    text: str
    reading: str | None = None
    romaji: str | None = None
    space_after: bool = False

class VocabularySpec(FrozenModel):
    surface: str
    reading: str
    romaji: str | None = None
    spans: tuple[RubySpan, ...] = ()
    lemma: str
    translation_zh_tw: str
    scene_id: str

class BookSpec(FrozenModel):
    schema_version: Literal[1, 2, 3] = 1
```

`src/jgr/alignment.py` defines an `AlignmentUnit` structural protocol with `text`, `reading`,
`romaji`, and `space_after` attributes, then exposes `compose_display_text`,
`compose_spoken_text`, `compose_reading`, `compose_romaji`, and `word_groups`. The helper module
must not import `jgr.models`; `RubySpan` satisfies the protocol structurally, which lets model
validators call the helpers without a circular import.

`compose_romaji` concatenates unit romaji and inserts exactly one ASCII space only after a unit with `space_after=True`. `word_groups` terminates a group only at `space_after` or the final unit. `compose_spoken_text` substitutes explicit readings but retains punctuation/self-reading kana; `compose_reading` additionally removes Japanese/ASCII punctuation for vocabulary comparison.

- [ ] **Step 1: Write failing model/composition tests**

Add tests named `test_schema_three_requires_alignment_romaji_on_every_story_and_vocabulary_unit`,
`test_schema_three_rejects_space_after_on_final_unit`,
`test_schema_three_rejects_line_romaji_drift`, `test_schema_three_rejects_line_spoken_drift`,
`test_schema_three_rejects_vocabulary_surface_reading_and_romaji_drift`, and
`test_schema_two_books_and_schema_two_manifests_remain_readable`. Add this complete irregular-unit
test:

```python
def test_irregular_compound_is_one_valid_alignment_unit() -> None:
    span = RubySpan(text="今日", reading="きょう", romaji="kyō")
    assert compose_spoken_text((span,)) == "きょう"
    assert compose_romaji((span,)) == "kyō"
```

Use a schema-3 fixture containing `朝/あさ/asa | で/de · す。/su.` and vocabulary `時計` split as `時/と/to · 計/けい/kei`. Assert `compose_romaji(line.spans) == "asa desu."` and `word_groups(line.spans)` returns two groups.

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_models.py tests/test_validation.py -q
```

Expected: failures because schema 3, `romaji`, `space_after`, vocabulary `spans`, and composition helpers do not exist.

- [ ] **Step 2: Implement pure helpers and schema-3 model validation**

Implement the public shapes and exact rules:

- schema 1 forbids vocabulary as before;
- schema 2 requires four to six vocabulary entries and permits legacy spans without unit romaji;
- schema 3 requires four to six vocabulary entries;
- every schema-3 story and vocabulary span has a nonblank, whitespace-free `romaji` value;
- final units cannot set `space_after`;
- each schema-3 line's `spoken` and `romaji` exactly equal their reconstructions;
- each schema-3 vocabulary item's joined text, derived reading, and reconstructed romaji exactly equal `surface`, `reading`, and `romaji`;
- irregular multi-character units such as `今日/きょう/kyō` are valid;
- Pydantic models remain `extra="forbid"` and frozen.

Do not automatically transliterate, split, or repair reviewed content.

- [ ] **Step 3: Extend level validation without invalidating books 0002–0010**

Change the Level 0A schema check from “exactly 2” to “2 or 3”. Retain all existing romaji/kanji checks. For schema 3, add stable validation codes and exact paths for missing/invalid unit romaji, illegal final boundaries, and reconstruction drift; Pydantic normally prevents these, but `validate_book` must still report them for constructed/model-copy inputs.

Run GREEN:

```bash
caffeinate -i -m uv run pytest tests/test_models.py tests/test_validation.py -q
```

Expected: all focused tests pass, including existing schema-2 tests.

- [ ] **Step 4: Guard schema-3 deterministic exports and regenerate JSON schema**

Update `export_book` so beginner schema versions 2 and 3 retain canonical whole-line/vocabulary romaji checks, and schema 3 additionally checks unit composition before writing. Keep the five public export formats byte-format compatible; do not expose internal alignment metadata in narration or translation output.

Add export tests for schema 3 and for unchanged schema-2 output. Then run:

```bash
caffeinate -i -m uv run pytest tests/test_export.py -q
caffeinate -i -m uv run python -c 'from pathlib import Path; from jgr.io import export_schemas; export_schemas(Path("schemas"))'
caffeinate -i -m uv run jgr schema check --json
```

Expected: export tests pass and JSON is `{"schemas_current": true}`.

- [ ] **Step 5: Run Task 1 regression and commit**

```bash
caffeinate -i -m uv run pytest tests/test_models.py tests/test_validation.py tests/test_export.py -q
caffeinate -i -m uv run ruff check src/jgr/alignment.py src/jgr/models.py src/jgr/validation.py src/jgr/export.py tests/test_models.py tests/test_validation.py tests/test_export.py
caffeinate -i -m uv run mypy src/jgr/alignment.py src/jgr/models.py src/jgr/validation.py src/jgr/export.py
caffeinate -i -m git diff --check
caffeinate -i -m git add src/jgr/alignment.py src/jgr/models.py src/jgr/validation.py src/jgr/export.py tests/test_models.py tests/test_validation.py tests/test_export.py schemas/book.schema.json
caffeinate -i -m git commit -m "feat: add schema three alignment units"
```

Expected: all checks pass and one focused commit is created.

---

### Task 2: Migrate only book 0001 to reviewed alignment units

**Files:**
- Modify: `books/level-0a/batch-0001/0001-asa-desu/book.yaml`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/script.ja.md`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/narration.ja.txt`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/translation.zh-TW.md`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/storyboard.yaml`
- Modify: `books/level-0a/batch-0001/0001-asa-desu/vocabulary.md`
- Modify: `tests/test_models.py`
- Modify: `tests/test_export.py`

**Reviewed notation:** In the following complete migration map, `text{reading}/romaji` is one alignment unit, `{reading}` is omitted for self-reading kana, `·` means `space_after: false`, and `|` means `space_after: true`. The final unit always has `space_after: false`.

| Line | Exact alignment units |
|---|---|
| `s01-l01` | `朝{あさ}/asa \| で/de · す。/su. \| 今{いま}/ima \| は/wa \| 七{しち}/shichi · 時{じ}/ji \| で/de · す。/su. \| 時{と}/to · 計{けい}/kei \| を/o \| 見{み}/mi · て、/te, \| ミ/Mi · ナ/na \| は/wa \| 目{め}/me \| を/o \| 開{あ}/a · け/ke · ま/ma · す。/su.` |
| `s01-l02` | `お/o · は/ha · よう。/yō. \| 今日{きょう}/kyō \| も/mo \| い/i · い/i \| 朝{あさ}/asa \| で/de · す。/su.` |
| `s02-l01` | `ミ/Mi · ナ/na \| は/wa \| ベ/be · ッド/ddo \| か/ka · ら/ra \| 起{お}/o · き/ki · ま/ma · す。/su. \| 今日{きょう}/kyō \| も/mo \| 仕{し}/shi · 事{ごと}/goto \| が/ga \| あ/a · り/ri · ま/ma · す。/su.` |
| `s02-l02` | `水{みず}/mizu \| も/mo \| 飲{の}/no · み/mi · ま/ma · す。/su. \| 今日{きょう}/kyō \| も/mo \| 早{はや}/haya · く/ku \| 起{お}/o · き/ki · ま/ma · し/shi · た。/ta.` |
| `s03-l01` | `カー/kā · テ/te · ン/n \| と/to \| 窓{まど}/mado \| を/o \| 開{あ}/a · け/ke · ま/ma · す。/su. \| 空{そら}/sora \| は/wa \| 青{あお}/ao · い/i \| で/de · す。/su. \| い/i · い/i \| 天{てん}/ten · 気{き}/ki \| で/de · す。/su.` |
| `s03-l02` | `青{あお}/ao · い/i \| 空{そら}/sora \| が/ga \| 好{す}/su · き/ki \| で/de · す。/su.` |
| `s04-l01` | `顔{かお}/kao \| を/o \| 洗{あら}/ara · い/i · ま/ma · す。/su. \| 白{しろ}/shiro · い/i \| シャ/sha · ツ/tsu \| を/o \| 着{き}/ki · ま/ma · す。/su.` |
| `s04-l02` | `ミ/Mi · ナ/na \| は/wa \| 元{げん}/gen · 気{き}/ki \| で/de · す。/su.` |
| `s05-l01` | `台{だい}/dai · 所{どころ}/dokoro \| で/de \| パ/pa · ン/n \| を/o \| 食{た}/ta · べ/be · ま/ma · す。/su. \| あ/a · た/ta · た/ta · か/ka · い/i \| コー/kō · ヒー/hī \| も/mo \| 飲{の}/no · み/mi · ま/ma · す。/su.` |
| `s05-l02` | `お/o · い/i · し/shi · い/i \| で/de · す。/su.` |
| `s06-l01` | `お/o · 金{かね}/kane \| と/to \| 電{でん}/den · 話{わ}/wa \| と/to \| 鍵{かぎ}/kagi \| を/o \| 持{も}/mo · ち/chi · ま/ma · す。/su.` |
| `s06-l02` | `あ/a · り/ri · ま/ma · す。/su. \| 大{だい}/dai · 丈{じょう}/jō · 夫{ぶ}/bu \| で/de · す。/su. \| 鞄{かばん}/kaban \| を/o \| 持{も}/mo · ち/chi · ま/ma · す。/su.` |
| `s07-l01` | `ミ/Mi · ナ/na \| は/wa \| 玄{げん}/gen · 関{かん}/kan \| で/de \| 靴{くつ}/kutsu \| を/o \| 履{は}/ha · き/ki · ま/ma · す。/su. \| ド/do · ア/a \| を/o \| 閉{し}/shi · め/me · ま/ma · す。/su.` |
| `s07-l02` | `い/i · って/tte · き/ki · ま/ma · す。/su. \| 今日{きょう}/kyō \| も/mo \| 行{い}/i · き/ki · ま/ma · す。/su.` |
| `s08-l01` | `明{あか}/aka · る/ru · い/i \| 道{みち}/michi \| を/o \| ゆ/yu · っく/kku · り/ri \| 歩{ある}/aru · き/ki · ま/ma · す。/su. \| 新{あたら}/atara · し/shi · い/i \| 日{ひ}/hi \| が/ga \| 始{はじ}/haji · ま/ma · り/ri · ま/ma · す。/su.` |
| `s08-l02` | `今日{きょう}/kyō \| も/mo \| 元{げん}/gen · 気{き}/ki \| に/ni \| 行{い}/i · き/ki · ま/ma · す。/su.` |

Vocabulary units have no word boundary because each entry is one word:

| Vocabulary | Exact alignment units |
|---|---|
| `時計` | `時{と}/to · 計{けい}/kei` |
| `起きます` | `起{お}/o · き/ki · ま/ma · す/su` |
| `空` | `空{そら}/sora` |
| `飲みます` | `飲{の}/no · み/mi · ま/ma · す/su` |
| `鍵` | `鍵{かぎ}/kagi` |

- [ ] **Step 1: Add a failing canonical-content regression**

Load book `0001` and assert schema 3, all 16 exact reconstructed romaji strings, all 5 vocabulary compositions, `今日` as one unit wherever present, and `word_groups` never splitting a word. Add an export test that writes to a temporary directory and compares all five files to the checked-in derived exports.

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_models.py tests/test_export.py -q
```

Expected: the canonical book is still schema 2 and lacks unit romaji.

- [ ] **Step 2: Apply the exact migration map**

Set only book `0001` to `schema_version: 3`, expand its story spans and vocabulary spans exactly as reviewed above, and leave all existing whole-line fields and non-alignment content unchanged.

- [ ] **Step 3: Regenerate and review deterministic exports**

```bash
caffeinate -i -m uv run jgr export books/level-0a/batch-0001/0001-asa-desu --project-root . --json
caffeinate -i -m uv run pytest tests/test_models.py tests/test_export.py -q
caffeinate -i -m uv run jgr validate books/level-0a/batch-0001/0001-asa-desu --project-root . --json
```

Expected: schema/content/export tests pass and validation reports valid content. Narration, translation, storyboard semantics, and visible script/vocabulary text remain unchanged.

- [ ] **Step 4: Prove the remaining nine books are byte-identical**

```bash
caffeinate -i -m git diff --exit-code f864c11485ded2c219933bffe73dc7acc9bc4545 -- books/level-0a/batch-0001/0002-ame-no-hi books/level-0a/batch-0001/0003-neko-ga-imasu books/level-0a/batch-0001/0004-konbini-de books/level-0a/batch-0001/0005-basutei-de books/level-0a/batch-0001/0006-bento-o-tsukurimasu books/level-0a/batch-0001/0007-kouen-no-sanpo books/level-0a/batch-0001/0008-toshokan-de books/level-0a/batch-0001/0009-yasai-o-kaimasu books/level-0a/batch-0001/0010-yoru-no-denwa
```

Expected: no output and exit 0.

- [ ] **Step 5: Commit the isolated content migration**

```bash
caffeinate -i -m git diff --check
caffeinate -i -m git add books/level-0a/batch-0001/0001-asa-desu tests/test_models.py tests/test_export.py
caffeinate -i -m git commit -m "content: align romaji units for book 0001"
```

Expected: only 0001 content/exports and focused tests are committed.

---

### Task 3: Build the shared three-row alignment layout primitive

**Files:**
- Create: `src/jgr/alignment_render.py`
- Create: `tests/test_alignment_render.py`

**Interface:** `AlignmentFonts` holds the reading, Japanese, and romaji FreeType fonts.
`LaidOutAlignmentUnit` holds the source span, line index, column x/width, and x/y/width values for
each of the three rows. `layout_alignment_spans` accepts spans, fonts, start x/y, maximum width,
unit/word/reading/romaji/line gaps, and `center_lines`, and returns an immutable tuple of laid-out
units. `draw_alignment_spans` accepts a Pillow draw object, that layout, fonts, and three row fills,
and returns the merged floating-point text bounds.

- [ ] **Step 1: Write failing geometry tests**

Cover exact tests named `test_each_populated_row_shares_unit_center_within_one_pixel`,
`test_word_group_wraps_only_after_space_after_boundary`,
`test_inseparable_today_unit_never_splits`,
`test_overwide_word_group_fails_instead_of_clipping`,
`test_center_lines_centres_each_wrapped_row_inside_available_width`, and
`test_draw_returns_bounds_covering_all_three_rows`.

The centre assertion is applied per unit:

```python
center = unit.column_x + unit.column_width / 2
assert unit.japanese_x + unit.japanese_width / 2 == pytest.approx(center, abs=1.0)
assert unit.romaji_x + unit.romaji_width / 2 == pytest.approx(center, abs=1.0)
if unit.reading_width is not None and unit.reading_x is not None:
    assert unit.reading_x + unit.reading_width / 2 == pytest.approx(center, abs=1.0)
```

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_alignment_render.py -q
```

Expected: import/module failure.

- [ ] **Step 2: Implement measurement, grouping, wrapping, and drawing**

Measure each column as `max(reading_width, japanese_width, romaji_width)`. Reserve the reading-row height even when reading is absent. Compute complete word-group widths before placing any unit. Wrap only before a word group; if one group exceeds `max_width`, raise `ValueError("Alignment word group exceeds the available width")`. Use `unit_gap` inside words and `word_gap` after `space_after`. When `center_lines=True`, offset each finished visual row as a whole; never alter per-unit centres.

Run GREEN and static checks:

```bash
caffeinate -i -m uv run pytest tests/test_alignment_render.py -q
caffeinate -i -m uv run ruff check src/jgr/alignment_render.py tests/test_alignment_render.py
caffeinate -i -m uv run mypy src/jgr/alignment_render.py
```

Expected: all geometry tests and checks pass.

- [ ] **Step 3: Commit the shared primitive**

```bash
caffeinate -i -m git diff --check
caffeinate -i -m git add src/jgr/alignment_render.py tests/test_alignment_render.py
caffeinate -i -m git commit -m "feat: add three row alignment layout"
```

---

### Task 4: Integrate aligned story and vocabulary rendering

**Files:**
- Modify: `src/jgr/text_render.py`
- Modify: `src/jgr/vocabulary_render.py`
- Modify: `tests/test_text_render.py`
- Modify: `tests/test_vocabulary_render.py`
- Modify: `tests/test_media_qa.py`

- [ ] **Step 1: Replace the weak story test with failing per-unit acceptance tests**

Keep vertical/safe-area assertions, and add tests named
`test_guided_schema_three_frame_centres_romaji_under_every_unit`,
`test_guided_active_and_inactive_colours_apply_to_all_three_rows`,
`test_guided_long_line_wraps_only_at_reviewed_word_boundaries`,
`test_schema_two_guided_frame_retains_legacy_rendering_path`, and
`test_listening_frame_contains_no_alignment_text`.

Derive expected boxes from `layout_alignment_spans`; inspect the rendered PNG at original resolution and require Japanese/romaji/furigana centres within one pixel. Sample non-background pixels inside each row's bounding boxes to prove active/inactive palette use, not merely `visible_text` metadata.

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_text_render.py -q
```

Expected: the current renderer still draws one sentence-level romaji string from the left edge.

- [ ] **Step 2: Integrate schema-3 units into guided-story rendering**

For a line whose units have reviewed romaji, call the shared layout/draw primitive once per logical line and remove the sentence-level romaji draw. Use existing active/inactive colours for all three rows, preserve `visible_text`, safe-panel validation, deterministic output, and the existing schema-2 ruby/full-line-romaji fallback. Do not change cover, transition, listening-only, or credit renderers.

Run GREEN:

```bash
caffeinate -i -m uv run pytest tests/test_text_render.py -q
```

- [ ] **Step 3: Add failing vocabulary alignment tests**

Add tests named `test_schema_three_vocabulary_prompt_centres_three_rows_per_unit`,
`test_schema_three_vocabulary_reveal_reuses_identical_alignment_block`,
`test_vocabulary_prompt_still_hides_chinese`, and
`test_schema_two_vocabulary_card_retains_legacy_centered_strings`.

Assert prompt and reveal pixels are identical above the Chinese reveal region, the reading/Japanese/romaji centres differ by at most one pixel, and no Chinese pixels appear before reveal.

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_vocabulary_render.py -q
```

- [ ] **Step 4: Integrate the shared block into prompt and reveal cards**

Use `center_lines=True` within the existing right panel and preserve label, illustration split, translation reveal region/timing, palette, visible text, and safe bounds. Schema-2 vocabulary without `spans` retains the legacy whole-string path.

Run GREEN and renderer regression:

```bash
caffeinate -i -m uv run pytest tests/test_vocabulary_render.py tests/test_text_render.py tests/test_media_qa.py -q
caffeinate -i -m uv run ruff check src/jgr/text_render.py src/jgr/vocabulary_render.py tests/test_text_render.py tests/test_vocabulary_render.py tests/test_media_qa.py
caffeinate -i -m uv run mypy src/jgr/text_render.py src/jgr/vocabulary_render.py
```

Expected: all render/QA tests pass.

- [ ] **Step 5: Commit renderer integration**

```bash
caffeinate -i -m git diff --check
caffeinate -i -m git add src/jgr/text_render.py src/jgr/vocabulary_render.py tests/test_text_render.py tests/test_vocabulary_render.py tests/test_media_qa.py
caffeinate -i -m git commit -m "fix: align story and vocabulary romaji"
```

---

### Task 5: Add immutable v6 pipeline and CLI support

**Files:**
- Modify: `src/jgr/audio.py`
- Modify: `src/jgr/timeline.py`
- Modify: `src/jgr/media_pipeline.py`
- Modify: `src/jgr/cli.py`
- Modify: `tests/test_audio.py`
- Modify: `tests/test_timeline.py`
- Modify: `tests/test_media_pipeline.py`
- Modify: `tests/test_cli.py`
- Modify: `tests/test_manifest.py`

**Version contract:**

```python
MediaArtifactVersion = Literal["v4", "v5", "v6"]

def required_book_schema(artifact_version: MediaArtifactVersion) -> Literal[2, 3]:
    return 3 if artifact_version == "v6" else 2

def predecessor_manifest(book_dir: Path, artifact_version: MediaArtifactVersion) -> Path:
    return book_dir / "manifest-v5.json" if artifact_version == "v6" else book_dir / "manifest.json"
```

v4/v5 behaviour remains byte-compatible. A v6 manifest's `supersedes_manifest_sha256` equals the SHA-256 of tracked `manifest-v5.json`; the predecessor is included in the reproducibility input snapshot. Manifest schema remains version 2 because this is the manifest format version, not the book schema version.

- [ ] **Step 1: Write failing version/gating tests**

Add tests named `test_cli_accepts_v6_and_passes_it_to_pipeline`,
`test_v6_requires_schema_three_before_engine_calls`,
`test_v4_and_v5_still_require_schema_two`,
`test_v6_uses_only_v6_audio_video_thumbnail_subtitle_frame_and_qa_paths`,
`test_v6_manifest_supersedes_exact_v5_manifest_hash`,
`test_v6_fast_reuse_rejects_redirected_or_mixed_version_outputs`,
`test_v6_collision_cannot_change_existing_v4_or_v5_bytes`, and
`test_schema_three_timeline_preserves_existing_cue_order_and_timing`.

Snapshot v4/v5 fixture bytes before the attempted v6 build and compare their SHA-256 afterward. The schema-gate test uses a client that raises if any Nemo method is called.

Run RED:

```bash
caffeinate -i -m uv run pytest tests/test_timeline.py tests/test_media_pipeline.py tests/test_cli.py tests/test_manifest.py -q
```

Expected: v6 is rejected and schema 3 cannot enter the timeline/pipeline.

- [ ] **Step 2: Admit v6 without changing media semantics**

Extend `MediaArtifactVersion`, CLI validation/help, diagnostics, audio paths, and timeline schema acceptance. Keep the timeline cue order and voice purposes unchanged. Enforce `required_book_schema` before any engine call.

- [ ] **Step 3: Bind v6 to v5 and harden immutable reuse**

For v6 only, require a valid `manifest-v5.json`, hash it into `supersedes_manifest_sha256`, and add it to inputs. Retain the exact output-inventory, namespace, path traversal, hash, size, metadata, history, QA, reinspection, and canonical-frame checks already used by fast reuse. No fallback to a v4/v5 path is allowed.

Run GREEN and regressions:

```bash
caffeinate -i -m uv run pytest tests/test_audio.py tests/test_timeline.py tests/test_media_pipeline.py tests/test_cli.py tests/test_manifest.py tests/test_media_qa.py -q
caffeinate -i -m uv run ruff check src/jgr/audio.py src/jgr/timeline.py src/jgr/media_pipeline.py src/jgr/cli.py tests/test_audio.py tests/test_timeline.py tests/test_media_pipeline.py tests/test_cli.py tests/test_manifest.py
caffeinate -i -m uv run mypy src/jgr/audio.py src/jgr/timeline.py src/jgr/media_pipeline.py src/jgr/cli.py
```

Expected: v6 tests and every v4/v5 regression pass.

- [ ] **Step 4: Commit v6 support**

```bash
caffeinate -i -m git diff --check
caffeinate -i -m git add src/jgr/audio.py src/jgr/timeline.py src/jgr/media_pipeline.py src/jgr/cli.py tests/test_audio.py tests/test_timeline.py tests/test_media_pipeline.py tests/test_cli.py tests/test_manifest.py
caffeinate -i -m git commit -m "feat: add immutable v6 media builds"
```

---

### Task 6: Run the complete source gate before live rendering

**Files:** No intended modifications.

- [ ] **Step 1: Run formatting, type, schema, and full unit gates**

```bash
caffeinate -i -m uv sync --locked
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run pytest -q
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m git diff --check
```

Expected: all commands exit 0; schema is current.

- [ ] **Step 2: Validate all ten books and export drift**

```bash
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --project-root . --json
caffeinate -i -m uv run jgr batch export books/level-0a/batch-0001 --check --project-root . --json
```

Expected: all ten validate and all five derived files per book match deterministic export. The scoped temporary directories are removed by the command.

- [ ] **Step 3: Re-prove scope and clean state**

```bash
caffeinate -i -m git diff --exit-code f864c11485ded2c219933bffe73dc7acc9bc4545 -- books/level-0a/batch-0001/0002-ame-no-hi books/level-0a/batch-0001/0003-neko-ga-imasu books/level-0a/batch-0001/0004-konbini-de books/level-0a/batch-0001/0005-basutei-de books/level-0a/batch-0001/0006-bento-o-tsukurimasu books/level-0a/batch-0001/0007-kouen-no-sanpo books/level-0a/batch-0001/0008-toshokan-de books/level-0a/batch-0001/0009-yasai-o-kaimasu books/level-0a/batch-0001/0010-yoru-no-denwa
caffeinate -i -m git status --short
```

Expected: no diff for books 0002–0010 and no uncommitted source changes before the live build.

---

### Task 7: Build and independently QA book 0001 v6

**Files:**
- Create: `books/level-0a/batch-0001/0001-asa-desu/manifest-v6.json` only after QA passes
- Create: `reports/batch-0001/0001-v6-audio-video-review.md`
- Modify: `catalog/books.yaml`
- Modify: `README.md`
- Modify: `docs/design.md`
- External generated: `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/**/v6/**`

- [ ] **Step 1: Record immutable pre-build hashes**

Write a durable temporary evidence file outside Git under the artifact root containing SHA-256 values for tracked `manifest.json`, `manifest-v4.json`, `manifest-v5.json` and every existing external path containing `/v4/`, `/v5/`, `-v4.`, or `-v5.`. Do not follow symlinks:

```bash
caffeinate -i -m zsh -lc 'jgr_artifact_root="/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001"; jgr_book_dir="books/level-0a/batch-0001/0001-asa-desu"; { shasum -a 256 "$jgr_book_dir/manifest.json" "$jgr_book_dir/manifest-v4.json" "$jgr_book_dir/manifest-v5.json"; find "$jgr_artifact_root" -type f \( -path "*/v4/*" -o -path "*/v5/*" -o -name "*-v4.*" -o -name "*-v5.*" \) -print0 | sort -z | xargs -0 shasum -a 256; } | LC_ALL=C sort > "$jgr_artifact_root/.v6-old-artifacts-before.sha256"'
```

Expected: a nonempty baseline with the v5 manifest hash `c44a05c197853a54eae80f953b03698229139c842cfc8d607e2ad6377b7cba1f` unless a deliberate earlier task changed the tracked manifest, which is prohibited.

- [ ] **Step 2: Start the pinned Nemo engine and verify its identity**

Use exactly:

```text
voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262
```

Run Docker start/inspect and `/version`/speaker checks under `caffeinate -i -m`. Confirm the locked narrator/Mina style UUIDs and IDs from `config/voice-cast.yaml` before synthesis. Stop and remove only the task-scoped container after build/QA.

- [ ] **Step 3: Build only book 0001 v6**

```bash
caffeinate -i -m uv run jgr media build books/level-0a/batch-0001/0001-asa-desu --artifact-root '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001' --artifact-version v6 --base-url http://127.0.0.1:50121 --project-root . --json
```

Expected: one schema-2 manifest-format file at `manifest-v6.json`, `state: final_qc_passed`, `artifact_version: v6`, predecessor hash equal to the exact v5 manifest, and only v6 output URIs. No manifest for 0002–0010 is created.

- [ ] **Step 4: Run explicit media and manifest QA**

```bash
caffeinate -i -m uv run pytest tests/test_media_pipeline.py tests/test_media_qa.py tests/test_manifest.py -q
```

Then independently enumerate every manifest output and verify file existence, exact size, and SHA-256. Verify final video is 1920×1080, 30 fps, H.264/yuv420p, AAC 48 kHz stereo, faststart, target loudness, no forbidden black intervals, and subtitle/frame inventories exactly match the semantic timeline.

Expected: QA `passed: true`, exact inventory, no mixed namespaces.

- [ ] **Step 5: Create and inspect an original-resolution contact sheet**

Generate a temporary contact sheet outside Git from every guided-story cue and all vocabulary prompt/reveal frames. Include labels but do not resize individual evidence below a readable crop. Inspect at original resolution, covering:

- shortest and longest lines;
- every wrapped line;
- kana-only, kanji, particle, punctuation, long-vowel, sokuon, and name cases;
- inseparable `今日/きょう/kyō` and `大丈夫/だいじょうぶ/daijōbu`;
- all five vocabulary prompt/reveal pairs;
- Japanese/furigana/romaji centres, overlap, clipping, safe margins, active/inactive colour, and hidden Chinese.

Record pass/fail per case in `reports/batch-0001/0001-v6-audio-video-review.md`. The report must say that automated/visual QA passed while owner hearing approval remains pending.

- [ ] **Step 6: Verify old artifacts and offline fast reuse**

Recompute the exact v4/v5 baseline into `.v6-old-artifacts-after.sha256` using the Step 1 command with only the destination filename changed, then run:

```bash
caffeinate -i -m diff -u '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v6-old-artifacts-before.sha256' '/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/.v6-old-artifacts-after.sha256'
```

Expected: no output. Stop Nemo, rerun the identical v6 build command against the completed manifest, and require fast reuse to succeed without an engine. Recompute v6 hashes and require no changes.

- [ ] **Step 7: Update status documentation only after evidence passes**

Point book 0001's catalog entry to `manifest-v6.json` and its exact SHA-256 while leaving books 0002–0010 untouched. Update README/design documentation to state:

- 0001 uses schema 3 and v6 per-unit alignment;
- 0002–0010 remain schema 2 and are not rendered in this correction;
- v4/v5 remain immutable historical pilots;
- owner hearing approval is pending;
- no YouTube upload has occurred.

Run catalog/schema checks and commit:

```bash
caffeinate -i -m uv run pytest -q
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m git diff --check
caffeinate -i -m git add books/level-0a/batch-0001/0001-asa-desu/manifest-v6.json catalog/books.yaml README.md docs/design.md reports/batch-0001/0001-v6-audio-video-review.md
caffeinate -i -m git commit -m "media: complete book 0001 v6 pilot"
```

Expected: final source/media metadata commit contains no generated binary media.

---

### Task 8: Final review, durable checkpoint, and owner hand-off

- [ ] **Step 1: Run the final acceptance gate at the committed SHA**

```bash
caffeinate -i -m uv sync --locked
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run mypy src
caffeinate -i -m uv run pytest -q
caffeinate -i -m uv run jgr schema check --json
caffeinate -i -m uv run jgr batch validate books/level-0a/batch-0001 --project-root . --json
caffeinate -i -m git diff --check
caffeinate -i -m git status --short --branch
```

Expected: all checks pass and the worktree is clean.

- [ ] **Step 2: Perform the specification-coverage review**

Read the approved design and this plan against the diff. Confirm every requirement has executable evidence: story and vocabulary alignment, one-pixel centres, word-only wrapping, irregular groups, schema-2 compatibility, v6-only paths, v5 predecessor hash, old byte preservation, no other books, no YouTube, and pending hearing approval. Search for unfinished text:

```bash
caffeinate -i -m rg -n 'TBD|TODO|FIXME|XXX|NotImplementedError' src tests books/level-0a/batch-0001/0001-asa-desu reports/batch-0001 README.md docs/design.md
```

Expected: no task-introduced unfinished marker or implementation.

- [ ] **Step 3: Push the reviewed checkpoint and verify remote reachability**

The user already authorized creation and maintenance of the private GitHub project. Push the WIP branch as the durable checkpoint:

```bash
caffeinate -i -m git push origin work/batch-0001
caffeinate -i -m git rev-parse HEAD
caffeinate -i -m git ls-remote origin refs/heads/work/batch-0001
```

Expected: local and remote SHAs are identical. If push is unavailable, create a verified Git bundle on durable non-temporary storage and report its path instead of claiming remote durability.

- [ ] **Step 4: Finish the workflow observation and release sleep protection**

Finish parent observation `obs-20261205-064051-65f748` exactly once using the central wiki CLI, with `outcome=success` only if every included scope item above is complete. Stop the tracked orchestration-scoped `caffeinate -i` assertion and verify it exited.

- [ ] **Step 5: Hand off for human hearing approval**

Provide clickable local paths to the v6 preview, final video, manifest, QA JSON, and review report. State the tested commit SHA, remote checkpoint status, and that automated/visual checks passed. Ask the owner only for the remaining decision: approve the voice/audio experience or request a specific correction. Do not render another book or upload to YouTube during this hand-off.
