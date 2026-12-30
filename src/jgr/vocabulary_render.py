from __future__ import annotations

import math
import os
import tempfile
from pathlib import Path
from typing import Literal

from PIL import Image, ImageDraw, ImageFont, ImageOps

from jgr.alignment_render import (
    AlignmentFonts,
    draw_alignment_spans,
    fit_alignment_fonts,
    layout_alignment_spans,
)
from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, VideoProfile
from jgr.models import VocabularySpec
from jgr.text_render import RenderedImage

CardState = Literal["prompt", "reveal"]
Bounds = tuple[float, float, float, float]

_BACKGROUND = "#F6F0E3"
_DARK = "#2D3336"
_MUTED = "#5B6468"
_ACCENT = "#9A4E2E"
_ALIGNMENT_TOP = 250.0
_ALIGNMENT_UNIT_GAP = 8.0
_ALIGNMENT_WORD_GAP = 24.0
_ALIGNMENT_READING_GAP = 12.0
_ALIGNMENT_ROMAJI_GAP = 14.0
_ALIGNMENT_LINE_GAP = 24.0


def _merge_bounds(current: Bounds | None, added: Bounds) -> Bounds:
    if current is None:
        return added
    return (
        min(current[0], added[0]),
        min(current[1], added[1]),
        max(current[2], added[2]),
        max(current[3], added[3]),
    )


def _integer_bounds(bounds: Bounds) -> tuple[int, int, int, int]:
    return (
        math.floor(bounds[0]),
        math.floor(bounds[1]),
        math.ceil(bounds[2]),
        math.ceil(bounds[3]),
    )


def _save_png(image: Image.Image, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.stem}.",
        suffix=".png",
        dir=output_path.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        image.convert("RGB").save(temporary, format="PNG", optimize=False, compress_level=9)
        os.replace(temporary, output_path)
    finally:
        temporary.unlink(missing_ok=True)


def _draw_centered_text(
    draw: ImageDraw.ImageDraw,
    *,
    center: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: str,
) -> Bounds:
    draw.text(center, text, font=font, fill=fill, anchor="mm")
    return draw.textbbox(center, text, font=font, anchor="mm")


def _validate_safe_bounds(
    bounds: Bounds,
    *,
    profile: VideoProfile,
    left_limit: int,
) -> tuple[int, int, int, int]:
    right_limit = profile.width - profile.text_safe_margin
    if (
        bounds[0] < left_limit
        or bounds[1] < 0
        or bounds[2] > right_limit
        or bounds[3] > profile.text_panel_bottom
    ):
        raise ValueError("Vocabulary text exceeds the approved safe panel")
    return _integer_bounds(bounds)


def _left_panel_width(profile: VideoProfile) -> int:
    return round(profile.width * 0.58)


def render_vocabulary_intro(
    *,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> RenderedImage:
    canvas = Image.new("RGB", (profile.width, profile.height), _BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    japanese_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=112)
    romaji_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=42)
    bounds = _draw_centered_text(
        draw,
        center=(profile.width / 2, 450),
        text="ことば",
        font=japanese_font,
        fill=_DARK,
    )
    bounds = _merge_bounds(
        bounds,
        _draw_centered_text(
            draw,
            center=(profile.width / 2, 600),
            text="kotoba",
            font=romaji_font,
            fill=_ACCENT,
        ),
    )
    text_bounds = _validate_safe_bounds(
        bounds,
        profile=profile,
        left_limit=profile.text_safe_margin,
    )
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=text_bounds,
        visible_text=("ことば", "kotoba"),
    )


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
    contain_illustration: bool = False,
    level: str = "0A",
) -> RenderedImage:
    minimum, maximum = (5, 8) if level.casefold() in {"1a", "1b", "1c", "1d"} else (4, 6)
    if not minimum <= total <= maximum or not 1 <= index <= total:
        raise ValueError("Invalid vocabulary card position")
    if state not in ("prompt", "reveal"):
        raise ValueError(f"Unknown vocabulary card state: {state}")

    left_width = _left_panel_width(profile)
    with Image.open(illustration_path) as source:
        if contain_illustration:
            illustration = ImageOps.contain(
                source.convert("RGB"), (left_width, profile.height), Image.Resampling.LANCZOS
            )
        else:
            illustration = ImageOps.fit(
                source.convert("RGB"),
                (left_width, profile.height),
                method=Image.Resampling.LANCZOS,
                centering=(0.5, 0.5),
            )
    canvas = Image.new("RGB", (profile.width, profile.height), _BACKGROUND)
    canvas.paste(
        illustration,
        ((left_width - illustration.width) // 2, (profile.height - illustration.height) // 2),
    )
    draw = ImageDraw.Draw(canvas)
    panel_center_x = (left_width + profile.width) / 2
    label_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=34)
    surface_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=92)
    reading_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=48)
    romaji_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=36)
    translation_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=54)

    label = f"ことば {index} / {total}"
    bounds: Bounds | None = _draw_centered_text(
        draw,
        center=(panel_center_x, 120),
        text=label,
        font=label_font,
        fill=_MUTED,
    )
    visible_text = [label, item.surface, item.reading]
    if item.spans:
        alignment_start_x = left_width + 64
        alignment_max_width = profile.width - profile.text_safe_margin - alignment_start_x
        alignment_fonts = fit_alignment_fonts(
            item.spans,
            fonts=AlignmentFonts(
                reading=reading_font,
                japanese=surface_font,
                romaji=romaji_font,
            ),
            max_width=alignment_max_width,
            unit_gap=_ALIGNMENT_UNIT_GAP,
        )
        alignment_layout = layout_alignment_spans(
            item.spans,
            fonts=alignment_fonts,
            start_x=alignment_start_x,
            start_y=_ALIGNMENT_TOP,
            max_width=alignment_max_width,
            unit_gap=_ALIGNMENT_UNIT_GAP,
            word_gap=_ALIGNMENT_WORD_GAP,
            reading_gap=_ALIGNMENT_READING_GAP,
            romaji_gap=_ALIGNMENT_ROMAJI_GAP,
            line_gap=_ALIGNMENT_LINE_GAP,
            center_lines=True,
        )
        bounds = _merge_bounds(
            bounds,
            draw_alignment_spans(
                draw,
                alignment_layout,
                fonts=alignment_fonts,
                reading_fill=_DARK,
                japanese_fill=_DARK,
                romaji_fill=_ACCENT,
            ),
        )
    else:
        bounds = _merge_bounds(
            bounds,
            _draw_centered_text(
                draw,
                center=(panel_center_x, 330),
                text=item.surface,
                font=surface_font,
                fill=_DARK,
            ),
        )
        bounds = _merge_bounds(
            bounds,
            _draw_centered_text(
                draw,
                center=(panel_center_x, 485),
                text=item.reading,
                font=reading_font,
                fill=_DARK,
            ),
        )
        if item.romaji is not None:
            bounds = _merge_bounds(
                bounds,
                _draw_centered_text(
                    draw,
                    center=(panel_center_x, 590),
                    text=item.romaji,
                    font=romaji_font,
                    fill=_ACCENT,
                ),
            )
    if item.romaji is not None:
        visible_text.append(item.romaji)

    if state == "reveal":
        reveal_region = (left_width + 64, 735, profile.width - 121, 924)
        draw.rounded_rectangle(reveal_region, radius=28, fill="#E9D8C5")
        bounds = _merge_bounds(
            bounds,
            _draw_centered_text(
                draw,
                center=(panel_center_x, 830),
                text=item.translation_zh_tw,
                font=translation_font,
                fill=_ACCENT,
            ),
        )
        visible_text.append(item.translation_zh_tw)

    if bounds is None:
        raise ValueError("Vocabulary card has no renderable text")
    text_bounds = _validate_safe_bounds(
        bounds,
        profile=profile,
        left_limit=left_width + 64,
    )
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=text_bounds,
        visible_text=tuple(visible_text),
    )
