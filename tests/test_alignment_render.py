from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image, ImageDraw, ImageFont

from jgr.alignment_render import (
    AlignmentFonts,
    LaidOutAlignmentUnit,
    draw_alignment_spans,
    layout_alignment_spans,
)
from jgr.media_config import FontBundle
from jgr.models import RubySpan

PROJECT_ROOT = Path(__file__).resolve().parents[1]
UNIT_GAP = 5.0
WORD_GAP = 18.0


@pytest.fixture(scope="module")
def fonts() -> AlignmentFonts:
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    return AlignmentFonts(
        reading=ImageFont.truetype(str(bundle.sans_jp_path), size=28),
        japanese=ImageFont.truetype(str(bundle.sans_jp_path), size=64),
        romaji=ImageFont.truetype(str(bundle.sans_jp_path), size=24),
    )


def _column_width(fonts: AlignmentFonts, span: RubySpan) -> float:
    return max(
        fonts.reading.getlength(span.reading or ""),
        fonts.japanese.getlength(span.text),
        fonts.romaji.getlength(span.romaji or ""),
    )


def _layout(
    spans: tuple[RubySpan, ...],
    fonts: AlignmentFonts,
    *,
    max_width: float,
    center_lines: bool = False,
) -> tuple[LaidOutAlignmentUnit, ...]:
    return layout_alignment_spans(
        spans,
        fonts=fonts,
        start_x=120.0,
        start_y=80.0,
        max_width=max_width,
        unit_gap=UNIT_GAP,
        word_gap=WORD_GAP,
        reading_gap=7.0,
        romaji_gap=9.0,
        line_gap=22.0,
        center_lines=center_lines,
    )


def test_each_populated_row_shares_unit_center_within_one_pixel(
    fonts: AlignmentFonts,
) -> None:
    spans = (
        RubySpan(text="朝", reading="あさ", romaji="asa"),
        RubySpan(text="で", romaji="de"),
        RubySpan(text="す", romaji="su"),
    )

    layout = _layout(spans, fonts, max_width=500.0)

    assert len(layout) == len(spans)
    assert layout[1].reading_x is None
    assert layout[1].reading_width is None
    assert {unit.japanese_y for unit in layout} == {layout[0].japanese_y}
    for unit in layout:
        center = unit.column_x + unit.column_width / 2
        assert unit.japanese_x + unit.japanese_width / 2 == pytest.approx(center, abs=1.0)
        assert unit.romaji_x + unit.romaji_width / 2 == pytest.approx(center, abs=1.0)
        if unit.reading_width is not None and unit.reading_x is not None:
            assert unit.reading_x + unit.reading_width / 2 == pytest.approx(center, abs=1.0)


def test_word_group_wraps_only_after_space_after_boundary(fonts: AlignmentFonts) -> None:
    first_word = RubySpan(text="朝", reading="あさ", romaji="asa", space_after=True)
    second_word = (
        RubySpan(text="今", reading="きょ", romaji="kyo"),
        RubySpan(text="日", reading="う", romaji="u"),
    )
    second_word_width = sum(_column_width(fonts, span) for span in second_word) + UNIT_GAP
    max_width = max(_column_width(fonts, first_word), second_word_width) + 0.5

    layout = _layout((first_word, *second_word), fonts, max_width=max_width)

    assert [unit.line_index for unit in layout] == [0, 1, 1]
    assert layout[2].column_x > layout[1].column_x


def test_inseparable_today_unit_never_splits(fonts: AlignmentFonts) -> None:
    first_word = RubySpan(text="朝", reading="あさ", romaji="asa", space_after=True)
    today = RubySpan(text="今日", reading="きょう", romaji="kyō")
    max_width = max(_column_width(fonts, first_word), _column_width(fonts, today)) + 0.5

    layout = _layout((first_word, today), fonts, max_width=max_width)

    assert len(layout) == 2
    assert layout[1].span is today
    assert layout[1].span.text == "今日"
    assert [unit.line_index for unit in layout] == [0, 1]


def test_overwide_word_group_fails_instead_of_clipping(fonts: AlignmentFonts) -> None:
    word = (
        RubySpan(text="今", reading="きょ", romaji="kyo"),
        RubySpan(text="日", reading="う", romaji="u"),
    )
    max_width = max(_column_width(fonts, span) for span in word) + 0.5

    with pytest.raises(
        ValueError,
        match="^Alignment word group exceeds the available width$",
    ):
        _layout(word, fonts, max_width=max_width)


def test_center_lines_centres_each_wrapped_row_inside_available_width(
    fonts: AlignmentFonts,
) -> None:
    first_word = (
        RubySpan(text="今", reading="きょ", romaji="kyo"),
        RubySpan(text="日", reading="う", romaji="u", space_after=True),
    )
    second_word = RubySpan(text="猫", reading="ねこ", romaji="neko")
    first_word_width = sum(_column_width(fonts, span) for span in first_word) + UNIT_GAP
    max_width = first_word_width + 10.0

    layout = _layout(
        (*first_word, second_word),
        fonts,
        max_width=max_width,
        center_lines=True,
    )

    assert {unit.line_index for unit in layout} == {0, 1}
    available_center = 120.0 + max_width / 2
    for line_index in (0, 1):
        line = [unit for unit in layout if unit.line_index == line_index]
        line_left = min(unit.column_x for unit in line)
        line_right = max(unit.column_x + unit.column_width for unit in line)
        assert (line_left + line_right) / 2 == pytest.approx(available_center)


def test_draw_returns_bounds_covering_all_three_rows(fonts: AlignmentFonts) -> None:
    span = RubySpan(text="朝", reading="あさ", romaji="asa")
    layout = _layout((span,), fonts, max_width=400.0)
    image = Image.new("RGB", (640, 320), "white")
    draw = ImageDraw.Draw(image)

    bounds = draw_alignment_spans(
        draw,
        layout,
        fonts=fonts,
        reading_fill="#4A5568",
        japanese_fill="#1A202C",
        romaji_fill="#2D3748",
    )

    unit = layout[0]
    assert unit.reading_x is not None
    assert unit.reading_y is not None
    boxes = (
        draw.textbbox(
            (unit.reading_x, unit.reading_y),
            span.reading,
            font=fonts.reading,
            anchor="lt",
        ),
        draw.textbbox(
            (unit.japanese_x, unit.japanese_y),
            span.text,
            font=fonts.japanese,
            anchor="lt",
        ),
        draw.textbbox(
            (unit.romaji_x, unit.romaji_y),
            span.romaji,
            font=fonts.romaji,
            anchor="lt",
        ),
    )
    expected = (
        float(min(box[0] for box in boxes)),
        float(min(box[1] for box in boxes)),
        float(max(box[2] for box in boxes)),
        float(max(box[3] for box in boxes)),
    )
    assert bounds == pytest.approx(expected)
