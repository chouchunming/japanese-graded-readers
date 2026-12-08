from __future__ import annotations

import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
PLAN_PATH = PROJECT_ROOT / "docs/content/level-1-2000-book-plan.md"

EXPECTED_SUBLEVELS = {
    "1A": ("1201", "1700", 500, "0121", "0170", "400–650"),
    "1B": ("1701", "2200", 500, "0171", "0220", "550–850"),
    "1C": ("2201", "2700", 500, "0221", "0270", "750–1,100"),
    "1D": ("2701", "3200", 500, "0271", "0320", "1,000–1,500"),
}


def test_level_1_plan_exists_and_locks_the_approved_scale() -> None:
    text = PLAN_PATH.read_text(encoding="utf-8")

    assert sum(contract[2] for contract in EXPECTED_SUBLEVELS.values()) == 2_000
    assert "Level 1 共 2,000 本" in text
    assert "0–1 級初級總館藏為 3,200 本" in text
    assert "1,600–2,300 本" in text

    for sublevel, (start, end, count, batch_start, batch_end, characters) in (
        EXPECTED_SUBLEVELS.items()
    ):
        expected_row = (
            f"| `{sublevel}` | `{start}`–`{end}` | {count} | "
            f"`{batch_start}`–`{batch_end}` | {characters} 字 |"
        )
        assert expected_row in text


def test_level_1_plan_covers_progression_and_bridge_handoff() -> None:
    text = PLAN_PATH.read_text(encoding="utf-8")
    required_headings = (
        "## 數量決策與閱讀量",
        "## 四個內部分級",
        "## 20 個百本階段",
        "## 每十本的固定生產單位",
        "## 語言與識字進程",
        "## 有聲書與畫面支援",
        "## 進入橋樑書的驗收標準",
        "## 滾動規劃與生產節奏",
    )
    assert all(heading in text for heading in required_headings)
    assert "假名／漢字" in text
    assert "羅馬字" in text
    assert "繁體中文字幕" in text
    assert "3,000–10,000 字" in text
    assert "每 1,000 字不超過 5 次" in text

    hundred_book_ranges = re.findall(r"`(1[2-9]01|2[0-9]01|3[01]01)–([0-9]{4})`", text)
    assert len(set(hundred_book_ranges)) == 20


def test_level_1_plan_keeps_ten_book_batches_and_rolling_detail_window() -> None:
    text = PLAN_PATH.read_text(encoding="utf-8")
    assert "200 個十本批次" in text
    assert "完整 2,000 本主表" in text
    assert "前方 200 本詳細規劃窗" in text
    assert "一次只製作 10 本" in text
    assert "不是 2,000 本都必讀" in text
