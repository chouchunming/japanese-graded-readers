# Japanese Graded Readers Foundation Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立可持續量產的私人 GitHub 專案、0A 讀本資料模型、分級驗證器、產物狀態機與命令列工具。

**Architecture:** 以 YAML `BookSpec` 作為單本內容唯一人工編輯來源，Python/Pydantic 負責 schema、驗證、衍生文字稿和 manifest；Typer 提供一致 CLI，pytest 驗證所有純函式邊界。大型素材留在 repository 外的耐久素材庫，只在 Git 追蹤雜湊、相對 URI 與製作狀態。

**Tech Stack:** Python 3.12、uv、Pydantic 2、Typer、PyYAML、SudachiPy／sudachidict-core、pytest、Ruff、mypy、Git、GitHub CLI／Actions。

## Global Constraints

- Canonical clone 固定為 `/Users/vincent/Developer/japanese-graded-readers`；Git object database 不得放在 `/tmp` 或其他暫存位置。
- 實作 worktree 固定建立在 `/Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001`，分支為 `work/batch-0001`。
- 遠端固定為 private `chouchunming/japanese-graded-readers`；不得先建立 public repository 再改 private。
- 每十本為一批；第一批 ID 固定為 `batch-0001`，書籍 ID 為 `0001`–`0010`，level 固定為 `0A`。
- 每本 200–400 日文字元、8–12 scenes；繁中只作獨立翻譯／字幕，不進日文主畫面。
- `book.yaml` 是人工編輯的 canonical source；`script.ja.md`、`narration.ja.txt` 與字幕皆由 CLI 生成，禁止雙向手改造成 drift。
- Repository 不保存 MP4、WAV、OAuth token、client secret、VOICEVOX binary 或未壓縮大型原圖。
- 第一批大型素材根目錄固定為 `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001`；建立前先確認容量與無衝突，不覆寫不同雜湊檔案。
- 所有測試、lint、schema export、lock、build 與驗證命令在 macOS 上都必須是 `caffeinate -i -m <command>` 的直接子程序；整段執行另維持一個有追蹤的 `caffeinate -i` assertion，完成或中止即釋放。
- 實作開始前使用 `observing-workflows` 建立一個 parent observation；新 repository 建立後，工作隔離依 `using-git-worktrees` 執行。
- 以 TDD 實作；每個 task 驗證後 commit，並把 `work/batch-0001` checkpoint 推至已授權的 private remote。
- 不使用 Tadoku、Oxford、Raz、myON 或其他出版社的故事、插畫或具辨識性的編排；0A 詞表是本專案自行策展的 350 lemma 清單，只把 Tadoku 當難度基準。

---

## File Map

**Repository root and policy**

- `README.md` — 專案目標、批次狀態與本機快速開始。
- `AGENTS.md` — repository-local sleep protection、artifact、privacy、validation、commit/push 和 YouTube fail-closed 規則。
- `LICENSE.md` — 私人專案與原創內容的 all-rights-reserved 聲明；第三方授權另列。
- `.gitignore` — 排除 credentials、WAV、MP4、engine binary、cache 與本機 artifact link。
- `THIRD_PARTY_NOTICES.md` — Tadoku 參考連結、VOICEVOX Nemo、字型與工具授權記錄。
- `docs/design.md` — 已批准設計規格的 repository 內副本。
- `docs/plans/*.md` — 四份已批准實作計畫。

**Python package**

- `.python-version`, `pyproject.toml`, `uv.lock` — 固定 Python 3.12、runtime/dev dependencies 與 lock。
- `src/jgr/models.py` — `BookSpec`, `SceneSpec`, `LineSpec`, `RubySpan`, `SceneContinuity`, `LexicalException`, `Catalog`, `AssetRef`, `BuildManifest`。
- `src/jgr/io.py` — YAML load/dump、stable JSON 與 atomic manifest write。
- `src/jgr/levels.py` — `LevelProfile` 與 lexicon 載入。
- `src/jgr/validation.py` — schema、長度、詞彙、角色、scene 與跨欄位驗證。
- `src/jgr/export.py` — 從 `BookSpec` 生成日文稿、朗讀稿與繁中稿。
- `src/jgr/manifest.py` — artifact hash、狀態轉移和 invalidation。
- `src/jgr/cli.py` — `jgr schema`, `validate`, `export`, `manifest` commands。

**Configuration and content roots**

- `schemas/book.schema.json`, `schemas/catalog.schema.json`, `schemas/manifest.schema.json` — 從 Pydantic 匯出的穩定 schema。
- `config/levels/0a.yaml` — 0A 限制和允許句型 ID。
- `config/lexicon/0a.yaml` — 350 個 project-owned lemma entries。
- `config/grammar/0a.yaml` — 允許結構、例句和檢查提示，不複製第三方教材長段內容。
- `catalog/books.yaml` — 全書庫索引與發布欄位。
- `books/level-0a/batch-0001/` — 十本 canonical content 位置。

**Tests and automation**

- `tests/fixtures/minimal-book/book.yaml` — 最小合法 0A fixture。
- `tests/test_models.py`, `tests/test_validation.py`, `tests/test_export.py`, `tests/test_manifest.py`, `tests/test_cli.py` — 單元與 CLI 測試。
- `.github/workflows/ci.yml` — Ubuntu 上的 locked install、lint、typecheck、pytest 與 schema drift check。

---

### Task 1: Bootstrap the durable private project

**Files:**
- Create all root policy files, `pyproject.toml`, `src/jgr/__init__.py`, `tests/test_smoke.py`
- Copy approved design and plan documents into `docs/`

**Interfaces:**
- Consumes: approved design and four planning documents in `/Users/vincent/llmwiki/docs/superpowers/`
- Produces: private remote, durable canonical clone, isolated `work/batch-0001` worktree, importable `jgr` package

- [ ] **Step 1: Start protected execution and re-run collision preflight**

Use `observing-workflows`, start one tracked orchestration `caffeinate -i`, then run:

```bash
test ! -e /Users/vincent/Developer/japanese-graded-readers
test ! -e /Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001
gh repo view chouchunming/japanese-graded-readers --json name,visibility,url
```

Expected: both local paths absent; `gh repo view` reports repository not found; `gh auth status` identifies the already approved active account without printing a token. If any target exists, stop and inspect; never delete or overwrite it.

- [ ] **Step 2: Initialize the canonical repository and package skeleton**

Create `/Users/vincent/Developer/japanese-graded-readers`, initialize Git with branch `main`, then use `apply_patch` to add:

```toml
# pyproject.toml
[project]
name = "japanese-graded-readers"
version = "0.1.0"
description = "Original Japanese graded-reader audiobook production pipeline"
requires-python = ">=3.12,<3.13"
dependencies = [
  "httpx>=0.28,<1",
  "pydantic>=2.10,<3",
  "pyyaml>=6.0,<7",
  "sudachidict-core>=20241021",
  "sudachipy>=0.6.10,<1",
  "typer>=0.15,<1",
]

[project.scripts]
jgr = "jgr.cli:app"

[dependency-groups]
dev = [
  "mypy>=1.14,<2",
  "pytest>=8.3,<10",
  "pytest-cov>=6,<8",
  "ruff>=0.9,<1",
]

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.pytest.ini_options]
addopts = "-q --strict-markers"
testpaths = ["tests"]

[tool.ruff]
line-length = 100
target-version = "py312"

[tool.mypy]
python_version = "3.12"
strict = true
packages = ["jgr"]
```

```gitignore
# .gitignore
.DS_Store
.env
.venv/
.pytest_cache/
.ruff_cache/
.mypy_cache/
__pycache__/
*.pyc
artifacts
*.wav
*.mp4
*.mov
*.m4a
client_secret*.json
token*.json
voicevox*_engine*
```

`README.md` must state `private pilot`, `batch-0001`, `Level 0A`, and that generated media is external. `AGENTS.md` must carry the macOS `caffeinate` direct-child rule, durable Git checkpoint rule, no-large-media/no-credential rule, private/unlisted fail-closed boundary, required `jgr` release gates, and the requirement to preserve unrelated user changes. `LICENSE.md` must say the repository and original content are all rights reserved until the owner chooses another license. `THIRD_PARTY_NOTICES.md` must link the official Tadoku reference pages and VOICEVOX Nemo terms without copying their contents.

Add `.python-version` with the single line `3.12` so uv does not accidentally use the system Python 3.14 interpreter.

- [ ] **Step 3: Add a failing smoke test, then the minimal package**

Add:

```python
# tests/test_smoke.py
from jgr import __version__


def test_package_version() -> None:
    assert __version__ == "0.1.0"
```

Run:

```bash
caffeinate -i -m uv run pytest tests/test_smoke.py -v
```

Expected: FAIL because `jgr` or `__version__` is missing. Add:

```python
# src/jgr/__init__.py
__version__ = "0.1.0"
```

Run the same command. Expected: PASS.

- [ ] **Step 4: Lock, lint, commit, and create the private remote**

Copy the approved design to `docs/design.md` and all four plan files plus the index to `docs/plans/`; verify with `cmp`. Then run:

```bash
caffeinate -i -m uv lock
caffeinate -i -m uv run ruff check .
caffeinate -i -m uv run pytest
git diff --check
git add .
git commit -m "chore: bootstrap graded reader project"
gh repo create chouchunming/japanese-graded-readers --private --source=. --remote=origin --push
gh repo view chouchunming/japanese-graded-readers --json visibility,url
```

Expected: tests and lint pass; the last response reports `PRIVATE`; `main` is pushed. If repository creation succeeds but push fails, preserve the local commit and repair the remote without recreating the repo.

- [ ] **Step 5: Create the durable feature worktree**

Invoke the `using-git-worktrees` skill, then from the canonical clone run:

```bash
git worktree add -b work/batch-0001 /Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001 main
git -C /Users/vincent/Developer/japanese-graded-readers-worktrees/batch-0001 status --short --branch
```

Expected: clean `work/batch-0001` worktree linked to the durable canonical clone. All remaining tasks run from this worktree.

### Task 2: Define the canonical book model and schemas

**Files:**
- Create: `src/jgr/models.py`, `src/jgr/io.py`, `tests/test_models.py`
- Generate: `schemas/book.schema.json`, `schemas/catalog.schema.json`, `schemas/manifest.schema.json`

**Interfaces:**
- Produces: `load_book(path: Path) -> BookSpec`, `dump_stable_json(value: Any) -> str`, Pydantic models shared by every later plan
- `BookSpec.scenes[*].lines[*]` is the only canonical source for displayed, spoken, and translated text

- [ ] **Step 1: Write model parsing failures first**

Create tests that instantiate this valid shape and reject duplicate scene IDs, unknown speaker IDs, blank translations, and a ruby span whose `reading` is blank:

```python
VALID_BOOK = {
    "schema_version": 1,
    "id": "0001",
    "batch": "batch-0001",
    "level": "0A",
    "slug": "asa-desu",
    "title": "あさです",
    "summary_zh_tw": "早晨的日常。",
    "speakers": ["narrator", "mina"],
    "scenes": [
        {
            "id": "s01",
            "image": "assets/scenes/s01.webp",
            "visual_zh_tw": "清晨房間裡的鬧鐘。",
            "lines": [
                {
                    "id": "s01-l01",
                    "speaker": "narrator",
                    "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です"}],
                    "spoken": "あさです。",
                    "translation_zh_tw": "早上了。",
                }
            ],
        }
    ],
}
```

Run `caffeinate -i -m uv run pytest tests/test_models.py -v`. Expected: FAIL because models do not exist.

- [ ] **Step 2: Implement focused Pydantic models**

Implement immutable `RubySpan`, `LineSpec`, `SceneContinuity`, `SceneSpec`, `LexicalException`, `BookSpec`, `CatalogEntry`, `Catalog`, `AssetRef`, `BuildManifest`, and `BuildState`. `SceneSpec` includes `image`, `visual_zh_tw`, `image_prompt_en`, `continuity`, and `lines`; `BookSpec` includes `speakers`, `lexical_exceptions`, and `scenes`. Required invariants:

```python
class BuildState(StrEnum):
    DRAFT = "draft"
    CONTENT_VALIDATED = "content_validated"
    STORYBOARD_READY = "storyboard_ready"
    ASSETS_READY = "assets_ready"
    AUDIO_QC_PASSED = "audio_qc_passed"
    PREVIEW_RENDERED = "preview_rendered"
    FINAL_QC_PASSED = "final_qc_passed"
    GITHUB_RECORDED = "github_recorded"
    YOUTUBE_UNLISTED = "youtube_unlisted"
```

`LineSpec.display_text` joins span text, `SceneSpec` checks unique line IDs, and `BookSpec` checks unique scene IDs plus speaker membership. `LexicalException` requires `lemma`, `reason`, and at least one existing supporting scene ID. `CatalogEntry` uses the same `BuildState` enum as manifests. No renderer or network behavior belongs in this file.

- [ ] **Step 3: Add YAML I/O and stable JSON**

Implement:

```python
def load_book(path: Path) -> BookSpec:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return BookSpec.model_validate(data)


def dump_stable_json(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
```

Reject non-mapping YAML with a clear `ValueError`. Use atomic replace for manifest writes: write beside the target, `fsync`, then `Path.replace`; never partially overwrite a valid manifest.

- [ ] **Step 4: Export and verify schemas**

Add a small schema export entry point that writes `BookSpec.model_json_schema()`, `Catalog.model_json_schema()`, and `BuildManifest.model_json_schema()` through `dump_stable_json`. Run:

```bash
caffeinate -i -m uv run pytest tests/test_models.py -v
caffeinate -i -m uv run python -m jgr.io --export-schemas schemas
caffeinate -i -m uv run python -m jgr.io --check-schemas schemas
```

Expected: tests pass; check mode exits 0 with no diff.

- [ ] **Step 5: Verify and checkpoint**

Run full Ruff, mypy, pytest, and `git diff --check` under `caffeinate -i -m`. Commit and push:

```bash
git add src/jgr tests schemas
git commit -m "feat: define graded reader content model"
git push -u origin work/batch-0001
```

### Task 3: Implement Level 0A lexicon and content validation

**Files:**
- Create: `src/jgr/levels.py`, `src/jgr/validation.py`
- Create: `config/levels/0a.yaml`, `config/lexicon/0a.yaml`, `config/grammar/0a.yaml`
- Create: `tests/test_validation.py`, `tests/fixtures/minimal-book/book.yaml`

**Interfaces:**
- Consumes: `BookSpec`
- Produces: `load_level_profile(level: str) -> LevelProfile`, `validate_book(book: BookSpec, profile: LevelProfile) -> ValidationReport`

- [ ] **Step 1: Write failing boundary tests**

Tests must cover exactly 199/200/400/401 Japanese characters, 7/8/12/13 scenes, one undeclared speaker, one out-of-lexicon content lemma, blank visual support, duplicate line IDs, and a valid fixture. Expected error codes are stable strings:

```python
assert {issue.code for issue in report.errors} == {"character_count_below_minimum"}
assert report.errors[0].path == "scenes"
```

Run `caffeinate -i -m uv run pytest tests/test_validation.py -v`. Expected: FAIL because validation interfaces are absent.

- [ ] **Step 2: Add the exact 0A profile**

`config/levels/0a.yaml` must encode:

```yaml
id: 0A
character_count:
  min: 200
  max: 400
scene_count:
  min: 8
  max: 12
max_lines_per_scene: 3
max_content_exceptions: 8
require_translation: true
require_visual_support: true
allowed_speakers:
  - narrator
  - mina
  - ken
  - yuki
  - mugi
```

Create an original 350-entry lexicon where each row has `lemma`, `reading`, `part_of_speech`, and `source_note`; include particles, auxiliaries, greetings, counters and onomatopoeia in explicit exempt categories. Add grammar IDs for polite noun/adjective predicates, `ます` present/past/negative, questions, existence, location, `～たい`, and `～ましょう`.

- [ ] **Step 3: Implement deterministic validation**

Count Japanese characters from `display_text` after removing whitespace and punctuation. Tokenize with Sudachi mode C, normalize to dictionary form, and classify tokens as `core`, `functional_exempt`, `proper_name`, `onomatopoeia`, or `exception`. Every exception must be declared in the book with `lemma`, `reason`, and supporting scene IDs. Return all issues in stable path/code order; do not fail fast.

- [ ] **Step 4: Add human-review warnings**

Warnings, not automated passes, must cover: more than four named characters, pronoun ambiguity, a scene with no visible action/location cue, three consecutive scenes beginning with the same sentence, and translation identical to Japanese. The report must state that naturalness and image semantics remain human review gates.

- [ ] **Step 5: Verify and checkpoint**

Run targeted tests, full test suite, Ruff, mypy, schema drift check, and `git diff --check` under `caffeinate -i -m`. Commit `feat: add level 0a content validation` and push `work/batch-0001`.

### Task 4: Add derived-text exports and an artifact state machine

**Files:**
- Create: `src/jgr/export.py`, `src/jgr/manifest.py`
- Create: `tests/test_export.py`, `tests/test_manifest.py`

**Interfaces:**
- Produces: `export_book(book, output_dir) -> list[Path]`, `sha256_file(path) -> str`, `advance_manifest(manifest, target, evidence) -> BuildManifest`, `invalidate_from(manifest, changed_inputs) -> BuildManifest`

- [ ] **Step 1: Write export and transition tests first**

Assert exact UTF-8 output for a two-scene fixture, stable trailing newline, no Chinese in `script.ja.md`, and one spoken line per line in `narration.ja.txt`. State tests must reject skipping from `draft` to `assets_ready`, reject backward transition, and invalidate every state downstream of a changed canonical input.

Run targeted tests. Expected: FAIL because modules do not exist.

- [ ] **Step 2: Implement pure derived exports**

Generate:

```text
script.ja.md              # title, scene headings, display text with ruby as 朝（あさ）
narration.ja.txt          # line ID, speaker, spoken text
translation.zh-TW.md      # scene and line IDs with natural Traditional Chinese
storyboard.yaml           # scene ID, image path, visual brief, speaker/line IDs
```

Write to a temporary sibling directory, compare bytes, and atomically replace only changed files. Return paths in lexical order.

- [ ] **Step 3: Implement hashes and state evidence**

Every manifest transition records UTC timestamp, tool version, input SHA-256 map, output `AssetRef` list, and QA report path. `advance_manifest` accepts only the next enum state. `invalidate_from` returns the earliest valid prior state and removes downstream evidence without deleting files.

- [ ] **Step 4: Add collision-safe artifact registration**

Register artifacts by repository-relative logical name plus external relative URI. If an existing path has a different SHA-256, raise `ArtifactCollisionError`; never overwrite. Tests must prove same-hash reuse succeeds and different-hash reuse fails.

- [ ] **Step 5: Verify and checkpoint**

Run targeted and full quality commands under `caffeinate -i -m`. Commit `feat: add deterministic exports and manifests` and push the checkpoint.

### Task 5: Expose the CLI and continuous verification

**Files:**
- Create: `src/jgr/cli.py`, `tests/test_cli.py`
- Create: `.github/workflows/ci.yml`
- Modify: `README.md`, `catalog/books.yaml`

**Interfaces:**
- Produces stable commands used by all later plans: `jgr schema check`, `jgr validate`, `jgr export`, `jgr manifest show`, `jgr batch validate`, `jgr batch export`

- [ ] **Step 1: Write CLI contract tests**

Using `typer.testing.CliRunner`, require:

```text
jgr validate BOOK_DIR       exit 0 and JSON report with valid=true
jgr validate BAD_BOOK_DIR   exit 1 and JSON report with stable issue codes
jgr export BOOK_DIR         exit 0 and list generated relative paths
jgr schema check            exit 0 when committed schemas match models
jgr batch validate DIR      exit 1 if any discovered book fails
jgr batch export DIR --check exit 1 if any generated file differs from canonical content
```

Run `caffeinate -i -m uv run pytest tests/test_cli.py -v`. Expected: FAIL before CLI implementation.

- [ ] **Step 2: Implement commands with machine-readable output**

Default output is concise human text; `--json` emits stable JSON to stdout and sends diagnostics to stderr. Commands accept `--project-root` and `--artifact-root`; no function reads credentials or assumes the current directory.

- [ ] **Step 3: Add CI with locked dependencies**

The workflow must use Ubuntu, Python 3.12, `uv sync --frozen --dev`, then:

```yaml
- run: uv run ruff check .
- run: uv run mypy src
- run: uv run pytest --cov=jgr --cov-report=term-missing
- run: uv run jgr schema check
```

No CI job generates audio, video, images, or uploads external data.

- [ ] **Step 4: Add the empty catalog contract and operator documentation**

`catalog/books.yaml` starts with `schema_version: 1`, `batch: batch-0001`, and an empty `books: []`. README documents exact local commands, external asset boundary, state meanings, and the rule that `youtube_unlisted` requires remote read-back.

- [ ] **Step 5: Run the foundation release gate**

Run under `caffeinate -i -m`:

```bash
uv sync --frozen --dev
uv run ruff check .
uv run mypy src
uv run pytest --cov=jgr --cov-report=term-missing
uv run jgr schema check
git diff --check
```

Expected: all pass. Commit `feat: complete graded reader foundation`, push, and confirm the private GitHub Actions run passes. Mark the observation checkpoint but keep the parent run active if immediately continuing to the content plan.
