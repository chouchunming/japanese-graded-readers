from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from PIL import ImageDraw, ImageFont

from jgr.alignment import AlignmentUnit

Bounds = tuple[float, float, float, float]


@dataclass(frozen=True)
class AlignmentFonts:
    reading: ImageFont.FreeTypeFont
    japanese: ImageFont.FreeTypeFont
    romaji: ImageFont.FreeTypeFont


@dataclass(frozen=True)
class LaidOutAlignmentUnit:
    span: AlignmentUnit
    line_index: int
    column_x: float
    column_width: float
    reading_x: float | None
    reading_y: float | None
    reading_width: float | None
    japanese_x: float
    japanese_y: float
    japanese_width: float
    romaji_x: float
    romaji_y: float
    romaji_width: float


@dataclass(frozen=True)
class _MeasuredUnit:
    span: AlignmentUnit
    column_width: float
    reading_width: float | None
    japanese_width: float
    romaji_width: float


@dataclass(frozen=True)
class _WordGroup:
    units: tuple[_MeasuredUnit, ...]
    width: float


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> float:
    return float(font.getlength(text))


def _text_height(font: ImageFont.FreeTypeFont, sample: str) -> float:
    _, top, _, bottom = font.getbbox(sample, anchor="lt")
    return float(bottom - top)


def _measure_unit(span: AlignmentUnit, fonts: AlignmentFonts) -> _MeasuredUnit:
    reading_width = (
        _text_width(fonts.reading, span.reading) if span.reading is not None else None
    )
    japanese_width = _text_width(fonts.japanese, span.text)
    romaji_width = _text_width(fonts.romaji, span.romaji or "")
    return _MeasuredUnit(
        span=span,
        column_width=max(reading_width or 0.0, japanese_width, romaji_width),
        reading_width=reading_width,
        japanese_width=japanese_width,
        romaji_width=romaji_width,
    )


def _word_groups(
    spans: Sequence[AlignmentUnit],
    fonts: AlignmentFonts,
    unit_gap: float,
) -> tuple[_WordGroup, ...]:
    groups: list[_WordGroup] = []
    current: list[_MeasuredUnit] = []
    for span in spans:
        current.append(_measure_unit(span, fonts))
        if span.space_after:
            width = sum(unit.column_width for unit in current)
            width += unit_gap * (len(current) - 1)
            groups.append(_WordGroup(tuple(current), width))
            current = []
    if current:
        width = sum(unit.column_width for unit in current)
        width += unit_gap * (len(current) - 1)
        groups.append(_WordGroup(tuple(current), width))
    return tuple(groups)


def fit_alignment_fonts(
    spans: Sequence[AlignmentUnit],
    *,
    fonts: AlignmentFonts,
    max_width: float,
    unit_gap: float,
) -> AlignmentFonts:
    """Reduce all three font sizes together when a word cannot fit the panel."""
    if max_width <= 0:
        raise ValueError("max_width must be positive")
    while True:
        widest = max((group.width for group in _word_groups(spans, fonts, unit_gap)), default=0)
        if widest <= max_width:
            return fonts
        size = fonts.japanese.size
        if size <= 1:
            raise ValueError("Alignment word group exceeds the available width")
        scale = min(max_width / widest, (size - 1) / size)
        fonts = AlignmentFonts(
            reading=fonts.reading.font_variant(size=max(1, int(fonts.reading.size * scale))),
            japanese=fonts.japanese.font_variant(size=max(1, int(size * scale))),
            romaji=fonts.romaji.font_variant(size=max(1, int(fonts.romaji.size * scale))),
        )


def _wrap_groups(
    groups: Sequence[_WordGroup],
    *,
    max_width: float,
    word_gap: float,
) -> tuple[tuple[tuple[_WordGroup, ...], float], ...]:
    lines: list[tuple[tuple[_WordGroup, ...], float]] = []
    current: list[_WordGroup] = []
    current_width = 0.0
    for group in groups:
        if group.width > max_width:
            raise ValueError("Alignment word group exceeds the available width")
        next_width = group.width if not current else current_width + word_gap + group.width
        if current and next_width > max_width:
            lines.append((tuple(current), current_width))
            current = [group]
            current_width = group.width
        else:
            current.append(group)
            current_width = next_width
    if current:
        lines.append((tuple(current), current_width))
    return tuple(lines)


def layout_alignment_spans(
    spans: Sequence[AlignmentUnit],
    *,
    fonts: AlignmentFonts,
    start_x: float,
    start_y: float,
    max_width: float,
    unit_gap: float,
    word_gap: float,
    reading_gap: float,
    romaji_gap: float,
    line_gap: float,
    center_lines: bool = False,
) -> tuple[LaidOutAlignmentUnit, ...]:
    if max_width <= 0:
        raise ValueError("max_width must be positive")

    reading_height = _text_height(fonts.reading, "あ")
    japanese_height = _text_height(fonts.japanese, "朝です。")
    romaji_height = _text_height(fonts.romaji, "Ag")
    japanese_y_offset = reading_height + reading_gap
    romaji_y_offset = japanese_y_offset + japanese_height + romaji_gap
    line_height = romaji_y_offset + romaji_height + line_gap
    lines = _wrap_groups(
        _word_groups(spans, fonts, unit_gap),
        max_width=max_width,
        word_gap=word_gap,
    )

    layout: list[LaidOutAlignmentUnit] = []
    for line_index, (groups, line_width) in enumerate(lines):
        line_offset = (max_width - line_width) / 2 if center_lines else 0.0
        cursor_x = start_x + line_offset
        row_y = start_y + line_index * line_height
        for group_index, group in enumerate(groups):
            if group_index:
                cursor_x += word_gap
            for unit_index, unit in enumerate(group.units):
                if unit_index:
                    cursor_x += unit_gap
                reading_x = (
                    cursor_x + (unit.column_width - unit.reading_width) / 2
                    if unit.reading_width is not None
                    else None
                )
                layout.append(
                    LaidOutAlignmentUnit(
                        span=unit.span,
                        line_index=line_index,
                        column_x=cursor_x,
                        column_width=unit.column_width,
                        reading_x=reading_x,
                        reading_y=row_y if reading_x is not None else None,
                        reading_width=unit.reading_width,
                        japanese_x=cursor_x + (unit.column_width - unit.japanese_width) / 2,
                        japanese_y=row_y + japanese_y_offset,
                        japanese_width=unit.japanese_width,
                        romaji_x=cursor_x + (unit.column_width - unit.romaji_width) / 2,
                        romaji_y=row_y + romaji_y_offset,
                        romaji_width=unit.romaji_width,
                    )
                )
                cursor_x += unit.column_width
    return tuple(layout)


def _merge_bounds(current: Bounds | None, added: Bounds) -> Bounds:
    if current is None:
        return added
    return (
        min(current[0], added[0]),
        min(current[1], added[1]),
        max(current[2], added[2]),
        max(current[3], added[3]),
    )


def _draw_text(
    draw: ImageDraw.ImageDraw,
    position: tuple[float, float],
    text: str,
    *,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> Bounds:
    draw.text(position, text, font=font, fill=fill, anchor="lt")
    left, top, right, bottom = draw.textbbox(position, text, font=font, anchor="lt")
    return float(left), float(top), float(right), float(bottom)


def draw_alignment_spans(
    draw: ImageDraw.ImageDraw,
    layout: Sequence[LaidOutAlignmentUnit],
    *,
    fonts: AlignmentFonts,
    reading_fill: str,
    japanese_fill: str,
    romaji_fill: str,
) -> Bounds:
    bounds: Bounds | None = None
    for unit in layout:
        if (
            unit.span.reading is not None
            and unit.reading_x is not None
            and unit.reading_y is not None
        ):
            bounds = _merge_bounds(
                bounds,
                _draw_text(
                    draw,
                    (unit.reading_x, unit.reading_y),
                    unit.span.reading,
                    font=fonts.reading,
                    fill=reading_fill,
                ),
            )
        bounds = _merge_bounds(
            bounds,
            _draw_text(
                draw,
                (unit.japanese_x, unit.japanese_y),
                unit.span.text,
                font=fonts.japanese,
                fill=japanese_fill,
            ),
        )
        if unit.span.romaji is not None:
            bounds = _merge_bounds(
                bounds,
                _draw_text(
                    draw,
                    (unit.romaji_x, unit.romaji_y),
                    unit.span.romaji,
                    font=fonts.romaji,
                    fill=romaji_fill,
                ),
            )
    if bounds is None:
        raise ValueError("Cannot draw an empty alignment layout")
    return bounds
