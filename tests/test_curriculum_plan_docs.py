from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONTENT_ROOT = PROJECT_ROOT / "docs/content"
IMPLEMENTATION_PLAN_PATH = (
    PROJECT_ROOT
    / "docs/superpowers/plans/2026-12-08-level-0-to-4-curriculum-recalibration.md"
)

FRAMEWORK_PATH = CONTENT_ROOT / "level-0-to-4-curriculum-framework.md"
PLAN_PATHS = {
    0: CONTENT_ROOT / "level-0-1200-book-plan.md",
    1: CONTENT_ROOT / "level-1-2000-book-plan.md",
    2: CONTENT_ROOT / "level-2-1600-book-plan.md",
    3: CONTENT_ROOT / "level-3-1000-book-plan.md",
    4: CONTENT_ROOT / "level-4-600-book-plan.md",
}

LEVEL_CONTRACTS = {
    0: (1_200, "0001", "1200", "200–400", "約 350"),
    1: (2_000, "1201", "3200", "400–1,500", "約 350"),
    2: (1_600, "3201", "4800", "1,500–3,000", "約 500"),
    3: (1_000, "4801", "5800", "2,500–6,000", "約 800"),
    4: (600, "5801", "6400", "5,000–15,000", "約 1,300"),
}

SUBLEVEL_ROWS = {
    0: (
        "| `0A` | `0001`–`0300` | 300 | 200–340 字 |",
        "| `0B` | `0301`–`0600` | 300 | 240–360 字 |",
        "| `0C` | `0601`–`0900` | 300 | 280–380 字 |",
        "| `0D` | `0901`–`1200` | 300 | 320–400 字 |",
    ),
    1: (
        "| `1A` | `1201`–`1700` | 500 | 400–650 字 |",
        "| `1B` | `1701`–`2200` | 500 | 550–850 字 |",
        "| `1C` | `2201`–`2700` | 500 | 750–1,100 字 |",
        "| `1D` | `2701`–`3200` | 500 | 1,000–1,500 字 |",
    ),
    2: (
        "| `2A` | `3201`–`3600` | 400 | 1,500–1,900 字 |",
        "| `2B` | `3601`–`4000` | 400 | 1,800–2,300 字 |",
        "| `2C` | `4001`–`4400` | 400 | 2,200–2,700 字 |",
        "| `2D` | `4401`–`4800` | 400 | 2,600–3,000 字 |",
    ),
    3: (
        "| `3A` | `4801`–`5050` | 250 | 2,500–3,400 字 |",
        "| `3B` | `5051`–`5300` | 250 | 3,300–4,300 字 |",
        "| `3C` | `5301`–`5550` | 250 | 4,200–5,200 字 |",
        "| `3D` | `5551`–`5800` | 250 | 5,000–6,000 字 |",
    ),
    4: (
        "| `4A` | `5801`–`5950` | 150 | 5,000–7,000 字 |",
        "| `4B` | `5951`–`6100` | 150 | 6,500–9,000 字 |",
        "| `4C` | `6101`–`6250` | 150 | 8,500–12,000 字 |",
        "| `4D` | `6251`–`6400` | 150 | 11,000–15,000 字 |",
    ),
}

BATCH_CONTRACTS = {
    0: ("0001", "0120", 120, "10 本"),
    1: ("0121", "0320", 200, "10 本"),
    2: ("0321", "0480", 160, "10 本"),
    3: ("0481", "0580", 100, "5 本"),
    4: ("0581", "0640", 60, "2–3 本"),
}


def parse_sublevels(text: str) -> list[tuple[str, int, int, int]]:
    rows = re.findall(
        r"\| `([0-4][A-D])` \| `(\d{4})`–`(\d{4})` \| ([\d,]+) \|",
        text,
    )
    return [
        (name, int(start), int(end), int(count.replace(",", "")))
        for name, start, end, count in rows
    ]


def parse_fifty_book_stages(text: str) -> list[tuple[int, int]]:
    ranges = [
        (int(start), int(end))
        for start, end in re.findall(r"\| `(\d{4})–(\d{4})` \|", text)
    ]
    return [(start, end) for start, end in ranges if end - start + 1 == 50]


def parse_hundred_book_stages(text: str) -> list[tuple[int, int]]:
    ranges = [
        (int(start), int(end))
        for start, end in re.findall(r"\| `(\d{4})–(\d{4})` \|", text)
    ]
    return [(start, end) for start, end in ranges if end - start + 1 == 100]


def section(text: str, heading: str) -> str:
    remainder = text.split(heading, 1)[1]
    return remainder.split("\n## ", 1)[0]


def test_framework_locks_the_approved_core_and_optional_expansion() -> None:
    text = FRAMEWORK_PATH.read_text(encoding="utf-8")

    assert "6,400 本核心館藏" in text
    assert "2,650–4,050 本" in text
    assert "10,000 本" in text
    assert "Lv0：+600" in text
    assert "Lv1：+1,000" in text
    assert "Lv2：+1,000" in text
    assert "Lv3：+600" in text
    assert "Lv4：+400" in text
    assert "橋樑書或短篇小說" in text
    assert "Level 4" in text


def test_handoff_plan_is_linked_and_keeps_production_paused() -> None:
    framework = FRAMEWORK_PATH.read_text(encoding="utf-8")
    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    implementation = IMPLEMENTATION_PLAN_PATH.read_text(encoding="utf-8")

    assert IMPLEMENTATION_PLAN_PATH.is_file()
    assert "2026-12-08-level-0-to-4-curriculum-recalibration.md" in framework
    assert "2026-12-08-level-0-to-4-curriculum-recalibration.md" in readme
    assert "Preserve accepted IDs" in implementation
    assert "Do not restore this before Task 7" in implementation
    assert "stash commit: 2a38f9b215a618da4cc6e4c94417f9a9a9577f46" in implementation
    assert "`production_ready` is a corpus gate, not authorization" in implementation
    assert "book_source_sha256" in implementation
    assert "content-review check-history" in implementation
    assert "tail truncation" in implementation
    assert "working-tree evidence paths and bytes with `HEAD`" in implementation
    assert "re-read the canonical book" in implementation
    assert "master-row SHA-256" in implementation
    assert "content-review validate" in implementation
    assert "`curriculum/level-0/master/1101-1200.yaml` (`1171`–`1200` only)" in implementation
    assert "five-digit ID" in implementation


def test_handoff_activates_terminal_policy_with_its_source_migration() -> None:
    implementation = IMPLEMENTATION_PLAN_PATH.read_text(encoding="utf-8")
    readiness_task, later_tasks = implementation.split("### Task 4:", 1)[1].split(
        "### Task 5:", 1
    )
    terminal_task = later_tasks.split("### Task 6:", 1)[1].split("### Task 7:", 1)[0]
    policy = PLAN_PATHS[0].read_text(encoding="utf-8")

    assert "structurally_valid: true" in readiness_task
    assert "Task 6 installs the terminal rule and migrates" in readiness_task
    assert "Terminal rule and source migration" in terminal_task
    assert "9/0/1" in terminal_task
    assert "9/0/1" in policy


def test_handoff_verifies_committed_review_records_before_production() -> None:
    implementation = IMPLEMENTATION_PLAN_PATH.read_text(encoding="utf-8")
    review_task = implementation.split("### Task 3:", 1)[1].split("### Task 4:", 1)[0]
    restore_task = implementation.split("### Task 7:", 1)[1].split("### Task 8:", 1)[0]

    assert "before each remote write" in review_task
    assert restore_task.index("Commit the reviewed batch locally") < restore_task.index(
        "content-review validate --project-root"
    )
    assert restore_task.index("content-review check-history --project-root") < restore_task.index(
        "content-review validate --project-root"
    )


def test_each_level_plan_locks_count_range_length_and_vocabulary() -> None:
    for level, path in PLAN_PATHS.items():
        text = path.read_text(encoding="utf-8")
        count, start, end, length, vocabulary = LEVEL_CONTRACTS[level]

        assert f"{count:,} 本" in text
        assert f"`{start}`–`{end}`" in text
        assert length in text
        assert vocabulary in text
        assert "## 畢業門檻" in text
        for expected_row in SUBLEVEL_ROWS[level]:
            assert expected_row in text


def test_sublevel_ranges_are_contiguous_and_sum_to_6400() -> None:
    previous_end = 0
    total = 0

    for level, path in PLAN_PATHS.items():
        rows = parse_sublevels(path.read_text(encoding="utf-8"))
        assert len(rows) == 4
        assert [name for name, *_rest in rows] == [f"{level}{suffix}" for suffix in "ABCD"]

        expected_count = LEVEL_CONTRACTS[level][0]
        assert sum(count for _name, _start, _end, count in rows) == expected_count
        for _name, start, end, count in rows:
            assert start == previous_end + 1
            assert end - start + 1 == count
            previous_end = end
            total += count

    assert previous_end == 6400
    assert total == 6400


def test_framework_reading_ranges_and_expansion_arithmetic_are_consistent() -> None:
    text = FRAMEWORK_PATH.read_text(encoding="utf-8")
    reading_ranges = re.findall(
        r"\| Level [0-4] \| [\d,]+ \| `\d{4}`–`\d{4}` \| [^|]+ \| [^|]+ \| ([\d,]+)–([\d,]+) \|",
        text,
    )
    assert len(reading_ranges) == 5
    minimum = sum(int(low.replace(",", "")) for low, _high in reading_ranges)
    maximum = sum(int(high.replace(",", "")) for _low, high in reading_ranges)
    assert (minimum, maximum) == (2650, 4050)

    increments = [
        int(value.replace(",", ""))
        for value in re.findall(r"- Lv[0-4]：\+([\d,]+)", text)
    ]
    assert increments == [600, 1000, 1000, 600, 400]
    assert sum(increments) == 3600
    assert "目前四位數 ID schema 無法表示第 10,000 本" in text


def test_framework_defines_cumulative_vocabulary_and_a_common_exit_rubric() -> None:
    text = FRAMEWORK_PATH.read_text(encoding="utf-8")

    assert "包含所有前級核心詞" in text
    assert "正規化 lemma" in text
    assert "功能詞" in text
    assert "專有名詞" in text
    assert "擬聲詞" in text
    assert "三篇未讀" in text
    assert "跨類型" in text
    assert "首次閱讀不查字典" in text
    assert "至少 80%" in text


def test_support_and_production_units_fade_by_level() -> None:
    level_zero = PLAN_PATHS[0].read_text(encoding="utf-8")
    level_one = PLAN_PATHS[1].read_text(encoding="utf-8")
    level_two = PLAN_PATHS[2].read_text(encoding="utf-8")
    level_three = PLAN_PATHS[3].read_text(encoding="utf-8")
    level_four = PLAN_PATHS[4].read_text(encoding="utf-8")

    assert "羅馬字" in level_zero
    assert "羅馬字" in level_one
    assert "預設不顯示羅馬字" in level_two
    assert "一次製作與驗收 10 本" in level_two
    assert "一次製作與驗收 5 本" in level_three
    assert "一次製作與驗收 2–3 本" in level_four
    assert "兩個固定 production lot，每 lot 5 本" in level_three
    assert "3／3／2／2" in level_four
    assert "不再完整播放兩遍" in level_four


def test_batch_ranges_and_units_are_explicit() -> None:
    for level, (start, end, count, production_unit) in BATCH_CONTRACTS.items():
        text = PLAN_PATHS[level].read_text(encoding="utf-8")
        assert f"`{start}`–`{end}`" in text
        assert f"{count} 個十本" in text
        assert production_unit in text


def test_level_one_is_beginner_not_the_bridge_book_exit() -> None:
    text = PLAN_PATHS[1].read_text(encoding="utf-8")

    assert "初級階段的終點" in text
    assert "橋樑書畢業點設在 Level 4" in text
    assert "3,000–10,000 字的橋樑書" not in text
    assert "能試讀 Level 2 樣本並理解主線" in text
    for stale_scope in (
        "Vてもいいです",
        "Vてはいけません",
        "Vながら",
        "かもしれません",
        "Vてしまいます",
        "橋樑書準備",
    ):
        assert stale_scope not in text


def test_level_zero_reports_planning_truth_and_blocks_unreviewed_outlines() -> None:
    text = PLAN_PATHS[0].read_text(encoding="utf-8")

    assert "規劃中的 1,200 本館藏" in text
    assert "generated-outline" in text
    assert "editorially-reviewed" in text
    assert "legacy-released-pending-audit" in text
    assert "professional-reviewed" in text
    assert "production-approved-with-disclosure" in text
    assert "book_source_sha256" in text
    assert "append-only 發布基線" in text
    assert "`行きます` 與 `行きました`" in text
    assert "`箸|はし` 與 `橋|はし`" in text
    assert "現有 `planning_state`" in text
    assert "回收缺口" in text
    assert "不得進入製作" in text
    assert "`1171`–`1200` 不得新增核心 lemma ID 或文法 ID" in text
    assert "content_exception_lemma_ids" in text
    assert "content_exception_rationale" in text
    assert "不滿足核心引入或回收" in text
    assert "Level 1 跨級驗證" in text
    assert "結構有效" in text
    assert "製作就緒" in text
    assert "3–5 個核心詞表外內容詞" in text
    assert "目前 validator" in text
    assert "資料與驗證器遷移" in text


def test_higher_level_stage_tables_align_with_sublevel_boundaries() -> None:
    level_three = PLAN_PATHS[3].read_text(encoding="utf-8")
    level_four = PLAN_PATHS[4].read_text(encoding="utf-8")

    assert "## 20 個五十本階段" in level_three
    assert "## 12 個五十本階段" in level_four
    level_three_stages = parse_fifty_book_stages(level_three)
    level_four_stages = parse_fifty_book_stages(level_four)
    assert len(level_three_stages) == 20
    assert len(level_four_stages) == 12
    assert level_three_stages == [
        (start, start + 49) for start in range(4801, 5801, 50)
    ]
    assert level_four_stages == [
        (start, start + 49) for start in range(5801, 6401, 50)
    ]


def test_level_one_and_two_hundred_book_stages_are_contiguous() -> None:
    level_one = PLAN_PATHS[1].read_text(encoding="utf-8")
    level_two = PLAN_PATHS[2].read_text(encoding="utf-8")

    assert parse_hundred_book_stages(level_one) == [
        (start, start + 99) for start in range(1201, 3201, 100)
    ]
    assert parse_hundred_book_stages(level_two) == [
        (start, start + 99) for start in range(3201, 4801, 100)
    ]


def test_content_mix_arithmetic_is_complete() -> None:
    level_zero = section(
        PLAN_PATHS[0].read_text(encoding="utf-8"),
        "## 每十本的內容配置",
    )
    level_one = section(
        PLAN_PATHS[1].read_text(encoding="utf-8"),
        "## 每十本的內容配置",
    )
    level_two = section(PLAN_PATHS[2].read_text(encoding="utf-8"), "## 內容配置")
    level_three = section(PLAN_PATHS[3].read_text(encoding="utf-8"), "## 內容配置")
    level_four = section(PLAN_PATHS[4].read_text(encoding="utf-8"), "## 內容配置")

    expected_zero = {
        "0A": [4, 2, 2, 1, 1, 6, 3, 1],
        "0B": [3, 2, 3, 1, 1, 6, 3, 1],
        "0C": [2, 2, 4, 1, 1, 7, 2, 1],
        "0D": [1, 1, 5, 1, 2, 7, 2, 1],
    }
    for band, expected in expected_zero.items():
        row = re.search(rf"\| `{band}` \| ([^|]+) \| ([^|]+) \|", level_zero)
        assert row is not None
        values = [int(value) for value in re.findall(r"\d+", " ".join(row.groups()))]
        assert values == expected
        assert sum(values[:5]) == 10
        assert sum(values[5:]) == 10

    expected_one = {
        "1A": [3, 2, 3, 1, 1],
        "1B": [2, 2, 4, 1, 1],
        "1C": [1, 1, 5, 1, 2],
        "1D": [1, 1, 6, 2],
    }
    for band, expected in expected_one.items():
        row = re.search(rf"\| `{band}` \| ([^|]+) \|", level_one)
        assert row is not None
        values = [int(value) for value in re.findall(r"\d+", row.group(1))]
        assert values == expected
        assert sum(values) == 10

    assert [int(value) for value in re.findall(r"(\d+) 本", level_two)[:5]] == [
        5,
        2,
        1,
        1,
        1,
    ]
    assert sum(int(value) for value in re.findall(r"(\d+)%", level_three)[:3]) == 100
    assert sum(int(value) for value in re.findall(r"(\d+)%", level_four)[:3]) == 100


def test_higher_level_mix_and_bridge_wording_are_unambiguous() -> None:
    level_three = PLAN_PATHS[3].read_text(encoding="utf-8")
    level_four = PLAN_PATHS[4].read_text(encoding="utf-8")

    assert "65% 故事" in level_three
    assert "20% 科普" in level_three
    assert "15% 日記" in level_three
    assert "60–65%" not in level_three
    assert "橋樑書型分級讀本" in level_four
    assert "分章橋樑書" not in level_four
    assert "每 1,000 字不超過 5 次必要查詢" in level_four


def test_character_metric_and_source_authority_are_unambiguous() -> None:
    framework = FRAMEWORK_PATH.read_text(encoding="utf-8")
    level_zero = PLAN_PATHS[0].read_text(encoding="utf-8")

    assert "count_japanese_characters" in framework
    assert "display_text" in framework
    assert "忽略空白與標點" in framework
    assert "政策文件" in level_zero
    assert "主表 YAML" in level_zero
    assert "book.yaml" in level_zero
    assert "衍生輸出" in level_zero


def test_readme_links_the_framework_and_all_five_plans() -> None:
    text = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")

    assert "docs/content/level-0-to-4-curriculum-framework.md" in text
    for path in PLAN_PATHS.values():
        assert path.relative_to(PROJECT_ROOT).as_posix() in text
    assert "The current library contains Level 0A and 0B books" in text
    assert "The Level 1–4 documents describe planned content" in text
    assert "docs/content/library-layout.md" in text
