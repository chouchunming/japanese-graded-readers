# YouTube Description Template Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Provide one plain-text, copy-ready YouTube description for book 0001 while keeping internal publication metadata and remote diagnostics in a separate report.

**Architecture:** The public copy lives beside the versioned book sources as a `.txt` artifact with no Markdown wrapper or internal metadata. The existing report keeps channel, asset, and read-back evidence and points to the public-copy file. A focused regression test locks the approved public text and rejects internal-only markers.

**Tech Stack:** UTF-8 plain text, Markdown internal report, Python 3.12, pytest, Git.

## Global Constraints

- Traditional Chinese is the primary language; English is limited to one short correction notice.
- The self-study and possible-error disclosure must be the first paragraph.
- Preserve the approved three-step guided-reading, no-text replay, and vocabulary-review flow.
- Preserve `VOICEVOX Nemo` and `Vincent Chou／Japanese Graded Readers` credits.
- The public file must not contain paths, SHA-256 values, channel preflight data, publication gates, read-back diagnostics, Markdown headings, or fenced-code markers.
- Internal metadata must not be pasted into the public description.
- Do not mark the catalog `youtube_unlisted` until privacy and the remaining remote checks pass.
- On macOS, run every test, lint, and commit command as a direct child of `caffeinate -i -m`.

---

### Task 1: Separate copy-ready public text from internal metadata

**Files:**
- Create: `tests/test_youtube_description.py`
- Create: `books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt`
- Modify: `reports/batch-0001/0001-v7-youtube-metadata.md`

**Interfaces:**
- Consumes: the approved public block in `docs/superpowers/specs/2026-12-05-youtube-description-template-design.md`.
- Produces: a UTF-8 plain-text file that can be copied in full into YouTube Studio, plus an internal report that references but does not duplicate that public block.

- [ ] **Step 1: Add a failing regression test for the public copy boundary**

Create `tests/test_youtube_description.py` with this exact content:

```python
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DESCRIPTION_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt"
)
METADATA_PATH = ROOT / "reports/batch-0001/0001-v7-youtube-metadata.md"

EXPECTED_DESCRIPTION = """我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《あさです》是 Level 0A 的第 1 本日文分級讀本，適合剛開始學習日文的人。

建議學習方式：
① 跟著日文與羅馬字進行慢速引導閱讀
② 隱藏文字後再聽一次，練習理解
③ 最後複習本篇的重要單字

字幕：日文／繁體中文
配音：VOICEVOX Nemo
企劃・製作：Vincent Chou／Japanese Graded Readers

I am learning Japanese myself. This reader has not been professionally proofread, so it may contain errors. Please leave a comment with the timestamp if you notice anything that should be corrected.

#日文學習 #日本語 #分級讀本 #JapaneseGradedReader #VOICEVOX
"""

FORBIDDEN_PUBLIC_MARKERS = (
    "SHA-256",
    "Upload source",
    "Publication state",
    "Post-upload",
    "studio.youtube.com",
    "manifest",
    "```",
)


def test_book_0001_youtube_description_is_copy_ready() -> None:
    description = DESCRIPTION_PATH.read_text(encoding="utf-8")

    assert description == EXPECTED_DESCRIPTION
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0001_internal_metadata_references_public_copy() -> None:
    metadata = METADATA_PATH.read_text(encoding="utf-8")

    assert DESCRIPTION_PATH.relative_to(ROOT).as_posix() in metadata
    assert EXPECTED_DESCRIPTION not in metadata
```

- [ ] **Step 2: Run the focused test and verify the missing-file failure**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_youtube_description.py -q
```

Expected: FAIL because `books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt` does not exist.

- [ ] **Step 3: Create the exact copy-ready description**

Create `books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt` with this exact content and one trailing newline:

```text
我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《あさです》是 Level 0A 的第 1 本日文分級讀本，適合剛開始學習日文的人。

建議學習方式：
① 跟著日文與羅馬字進行慢速引導閱讀
② 隱藏文字後再聽一次，練習理解
③ 最後複習本篇的重要單字

字幕：日文／繁體中文
配音：VOICEVOX Nemo
企劃・製作：Vincent Chou／Japanese Graded Readers

I am learning Japanese myself. This reader has not been professionally proofread, so it may contain errors. Please leave a comment with the timestamp if you notice anything that should be corrected.

#日文學習 #日本語 #分級讀本 #JapaneseGradedReader #VOICEVOX
```

- [ ] **Step 4: Convert the internal report to a reference and update current read-back facts**

In `reports/batch-0001/0001-v7-youtube-metadata.md`:

1. Replace the fenced public description block with:

```markdown
## Public description source

Copy the complete contents of
`books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt` into YouTube Studio.
Do not copy this internal metadata report.
```

2. Keep the approved title unchanged.
3. Update the latest remote read-back to state that `ja` and `zh-TW` caption tracks are present.
4. State that the current remote description contains the internal metadata report and therefore does not match the approved public description.
5. Preserve the failed acceptance state while `isUnlisted` remains false and the description remains mismatched.

- [ ] **Step 5: Run focused verification**

Run:

```bash
caffeinate -i -m uv run pytest tests/test_youtube_description.py -q
caffeinate -i -m uv run ruff check tests/test_youtube_description.py
git diff --check
```

Expected: 2 tests pass, Ruff reports `All checks passed!`, and `git diff --check` prints nothing.

- [ ] **Step 6: Run the full regression suite**

Run:

```bash
caffeinate -i -m uv run pytest
```

Expected: all existing tests plus the two new YouTube-description tests pass.

- [ ] **Step 7: Commit the reviewable unit**

Run:

```bash
git add tests/test_youtube_description.py \
  books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt \
  reports/batch-0001/0001-v7-youtube-metadata.md
caffeinate -i -m git commit -m "docs: separate public youtube description"
```

Expected: one commit containing only the regression test, plain-text public copy, and internal metadata update.

- [ ] **Step 8: Push and verify the durable checkpoint**

Run:

```bash
caffeinate -i -m git push origin work/batch-0001:work/batch-0001
caffeinate -i -m git ls-remote origin refs/heads/work/batch-0001
git status --short
```

Expected: the remote SHA matches local `HEAD`, and `git status --short` prints nothing.

---

After the local and GitHub checks pass, the owner copies only `description.txt` into YouTube Studio.
Remote acceptance remains pending until a new read-back confirms the exact description and
`isUnlisted: true`.
