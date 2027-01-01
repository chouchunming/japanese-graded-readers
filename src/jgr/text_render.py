from __future__ import annotations

import math
import os
import tempfile
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from jgr.alignment_render import AlignmentFonts, draw_alignment_spans, layout_alignment_spans
from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, VideoProfile
from jgr.models import BookSpec, RubySpan, SceneSpec

Bounds = tuple[float, float, float, float]

PRODUCTION_CREDIT = "企画・制作：Vincent Chou／Japanese Graded Readers"
VOICE_CREDIT = "音声：VOICEVOX Nemo"
EXACT_CREDIT_TEXT = f"{PRODUCTION_CREDIT}\n{VOICE_CREDIT}"
_ALIGNMENT_UNIT_GAP = 3.0
_ALIGNMENT_WORD_GAP = 18.0
_ALIGNMENT_READING_GAP = 8.0
_ALIGNMENT_ROMAJI_GAP = 8.0
_ALIGNMENT_LINE_GAP = 18.0


@dataclass(frozen=True)
class LaidOutSpan:
    text: str
    reading: str | None
    line_index: int
    run_x: float
    run_width: float
    base_x: float
    base_y: float
    base_width: float
    ruby_x: float | None
    ruby_y: float | None
    ruby_width: float | None


@dataclass(frozen=True)
class RenderedImage:
    path: Path
    sha256: str
    text_bounds: tuple[int, int, int, int]
    credit_text: str | None = None
    visible_text: tuple[str, ...] = ()
    picture_bounds: tuple[int, int, int, int] | None = None


def _text_width(font: ImageFont.FreeTypeFont, text: str) -> float:
    return float(math.ceil(font.getlength(text)))


def _text_height(font: ImageFont.FreeTypeFont, sample: str) -> int:
    left, top, right, bottom = font.getbbox(sample)
    _ = (left, right)
    return math.ceil(bottom - top)


def layout_ruby_spans(
    spans: tuple[RubySpan, ...],
    *,
    base_font: ImageFont.FreeTypeFont,
    ruby_font: ImageFont.FreeTypeFont,
    start_x: float,
    start_y: float,
    max_width: float,
    ruby_gap: int = 8,
    line_gap: int = 24,
) -> tuple[LaidOutSpan, ...]:
    if max_width <= 0:
        raise ValueError("max_width must be positive")
    ruby_height = _text_height(ruby_font, "あ")
    base_height = _text_height(base_font, "朝です。")
    row_height = ruby_height + ruby_gap + base_height + line_gap
    line_index = 0
    cursor = 0.0
    placed: list[LaidOutSpan] = []

    for span in spans:
        base_width = _text_width(base_font, span.text)
        ruby_width = _text_width(ruby_font, span.reading) if span.reading is not None else None
        run_width = max(base_width, ruby_width or 0.0)
        if run_width > max_width:
            raise ValueError(f"Span is wider than the available line: {span.text}")
        if cursor > 0 and cursor + run_width > max_width:
            line_index += 1
            cursor = 0.0
        run_x = start_x + cursor
        row_y = start_y + line_index * row_height
        base_x = run_x + (run_width - base_width) / 2
        ruby_x = run_x + (run_width - ruby_width) / 2 if ruby_width is not None else None
        placed.append(
            LaidOutSpan(
                text=span.text,
                reading=span.reading,
                line_index=line_index,
                run_x=run_x,
                run_width=run_width,
                base_x=base_x,
                base_y=row_y + ruby_height + ruby_gap,
                base_width=base_width,
                ruby_x=ruby_x,
                ruby_y=row_y if ruby_width is not None else None,
                ruby_width=ruby_width,
            )
        )
        cursor += run_width
    return tuple(placed)


def _fit_canvas(path: Path, size: tuple[int, int]) -> Image.Image:
    with Image.open(path) as source:
        return ImageOps.fit(
            source.convert("RGB"),
            size,
            method=Image.Resampling.LANCZOS,
            centering=(0.5, 0.5),
        ).convert("RGBA")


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


def _save_jpeg(image: Image.Image, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{output_path.stem}.",
        suffix=".jpg",
        dir=output_path.parent,
    )
    os.close(descriptor)
    temporary = Path(temporary_name)
    try:
        image.convert("RGB").save(
            temporary,
            format="JPEG",
            quality=92,
            subsampling=0,
            optimize=True,
        )
        os.replace(temporary, output_path)
    finally:
        temporary.unlink(missing_ok=True)


def _merged_bounds(
    current: Bounds | None,
    added: Bounds,
) -> Bounds:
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


def render_scene_frame(
    scene: SceneSpec,
    *,
    active_line_id: str,
    illustration_path: Path,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
    show_romaji: bool = True,
    picture_first: bool = False,
    preserve_picture_aspect: bool = False,
) -> RenderedImage:
    if active_line_id not in {line.id for line in scene.lines}:
        raise ValueError(f"Unknown active line for {scene.id}: {active_line_id}")
    contain_picture = picture_first or not show_romaji
    if contain_picture:
        panel_top = 630 if show_romaji else 2 * profile.height // 3
        canvas = Image.new("RGBA", (profile.width, profile.height), "#FAF6EB")
    else:
        canvas = _fit_canvas(illustration_path, (profile.width, profile.height))
        overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        panel_top = 640
        ImageDraw.Draw(overlay).rectangle(
            (0, panel_top, profile.width, profile.height),
            fill=(250, 246, 235, 238),
        )
        canvas = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(canvas)
    if len(scene.lines) == 1:
        base_size, ruby_size, romaji_size = (48, 22, 20)
    elif len(scene.lines) == 2:
        base_size, ruby_size, romaji_size = (40, 18, 18)
    else:
        base_size, ruby_size, romaji_size = (34, 15, 16)
    if not show_romaji:
        base_size += 12
    base_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=base_size)
    ruby_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=ruby_size)
    romaji_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=romaji_size)
    alignment_fonts = AlignmentFonts(
        reading=ruby_font,
        japanese=base_font,
        romaji=romaji_font,
    )
    start_x = profile.text_safe_margin
    max_width = profile.width - 2 * profile.text_safe_margin
    cursor_y: float = 28 if contain_picture else panel_top + 28
    bounds: Bounds | None = None
    visible_text: list[str] = []

    for line in scene.lines:
        color = "#9A4E2E" if line.id == active_line_id else "#34383A"
        visible_text.append(line.display_text)
        if show_romaji and line.romaji is not None and all(span.romaji is not None for span in line.spans):
            alignment_layout = layout_alignment_spans(
                line.spans,
                fonts=alignment_fonts,
                start_x=start_x,
                start_y=cursor_y,
                max_width=max_width,
                unit_gap=_ALIGNMENT_UNIT_GAP,
                word_gap=_ALIGNMENT_WORD_GAP,
                reading_gap=_ALIGNMENT_READING_GAP,
                romaji_gap=_ALIGNMENT_ROMAJI_GAP,
                line_gap=_ALIGNMENT_LINE_GAP,
            )
            line_bounds = draw_alignment_spans(
                draw,
                alignment_layout,
                fonts=alignment_fonts,
                reading_fill=color,
                japanese_fill=color,
                romaji_fill=color,
            )
            bounds = _merged_bounds(bounds, line_bounds)
            visible_text.append(line.romaji)
            cursor_y = line_bounds[3] + 24
            continue
        placed = layout_ruby_spans(
            line.spans,
            base_font=base_font,
            ruby_font=ruby_font,
            start_x=start_x,
            start_y=cursor_y,
            max_width=max_width,
            ruby_gap=8,
            line_gap=18,
        )
        for span in placed:
            draw.text((span.base_x, span.base_y), span.text, font=base_font, fill=color, anchor="lt")
            base_box = draw.textbbox(
                (span.base_x, span.base_y),
                span.text,
                font=base_font,
                anchor="lt",
            )
            bounds = _merged_bounds(bounds, base_box)
            if span.reading is not None and span.ruby_x is not None and span.ruby_y is not None:
                draw.text(
                    (span.ruby_x, span.ruby_y),
                    span.reading,
                    font=ruby_font,
                    fill=color,
                    anchor="lt",
                )
                ruby_box = draw.textbbox(
                    (span.ruby_x, span.ruby_y),
                    span.reading,
                    font=ruby_font,
                    anchor="lt",
                )
                bounds = _merged_bounds(bounds, ruby_box)
        line_bottom = max(
            draw.textbbox(
                (span.base_x, span.base_y),
                span.text,
                font=base_font,
                anchor="lt",
            )[3]
            for span in placed
        )
        if show_romaji and line.romaji is not None:
            romaji_y = line_bottom + 8
            draw.text(
                (start_x, romaji_y),
                line.romaji,
                font=romaji_font,
                fill=color,
                anchor="lt",
            )
            romaji_box = draw.textbbox(
                (start_x, romaji_y),
                line.romaji,
                font=romaji_font,
                anchor="lt",
            )
            bounds = _merged_bounds(bounds, romaji_box)
            visible_text.append(line.romaji)
            cursor_y = romaji_box[3] + 24
        else:
            cursor_y = line_bottom + 24

    if bounds is None:
        raise ValueError(f"Scene has no renderable text: {scene.id}")
    picture_bounds = None
    if contain_picture:
        # Measure the complete text before assigning its own panel below the picture.
        panel_top = min(panel_top, profile.text_panel_bottom - math.ceil(bounds[3]))
        if panel_top <= 0:
            raise ValueError(f"Scene leaves no space for the illustration: {scene.id}")
        if preserve_picture_aspect:
            with Image.open(illustration_path) as source:
                picture = ImageOps.contain(
                    source.convert("RGB"),
                    (profile.width, panel_top),
                    method=Image.Resampling.LANCZOS,
                ).convert("RGBA")
            picture_x = (profile.width - picture.width) // 2
            picture_y = (panel_top - picture.height) // 2
        else:
            picture_width = profile.width * panel_top // profile.height
            picture = _fit_canvas(illustration_path, (picture_width, panel_top))
            picture_x = (profile.width - picture_width) // 2
            picture_y = 0
        picture_bounds = (
            picture_x, picture_y, picture_x + picture.width, picture_y + picture.height
        )
        combined = Image.new("RGBA", (profile.width, profile.height), "#FAF6EB")
        combined.alpha_composite(picture, (picture_x, picture_y))
        combined.alpha_composite(
            canvas.crop((0, 0, profile.width, profile.height - panel_top)), (0, panel_top)
        )
        canvas = combined
        bounds = (bounds[0], bounds[1] + panel_top, bounds[2], bounds[3] + panel_top)
    if (
        bounds[0] < profile.text_safe_margin
        or bounds[2] > profile.width - profile.text_safe_margin
        or bounds[3] > profile.text_panel_bottom
    ):
        raise ValueError(f"Scene text exceeds the approved safe area: {scene.id}")
    integer_bounds = _integer_bounds(bounds)
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=integer_bounds,
        visible_text=tuple(visible_text),
        picture_bounds=picture_bounds,
    )


def render_illustration_frame(
    *,
    illustration_path: Path,
    output_path: Path,
    profile: VideoProfile,
) -> RenderedImage:
    canvas = _fit_canvas(illustration_path, (profile.width, profile.height))
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=(0, 0, 0, 0),
    )


def render_cover(
    book: BookSpec,
    *,
    illustration_path: Path,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> RenderedImage:
    if book.level.casefold() in {"1a", "1b", "1c", "1d"}:
        canvas = Image.new("RGBA", (profile.width, profile.height), "#FAF6EB")
        picture_height = round(profile.height * 0.70)
        picture_width = profile.width * picture_height // profile.height
        picture = _fit_canvas(illustration_path, (picture_width, picture_height))
        canvas.alpha_composite(picture, ((profile.width - picture_width) // 2, 0))
        draw = ImageDraw.Draw(canvas)
        label = f"LEVEL {book.level}  •  BOOK {book.id}"
        label_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=36)
        title_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=90)
        available_width = profile.width - 2 * profile.text_safe_margin
        title_width = _text_width(title_font, book.title)
        if title_width > available_width:
            title_font = title_font.font_variant(
                size=max(1, math.floor(90 * available_width / title_width))
            )
        label_origin = (profile.width / 2, picture_height + 40)
        title_origin = (profile.width / 2, picture_height + 135)
        draw.text(label_origin, label, font=label_font, fill="#5B6468", anchor="mt")
        draw.text(title_origin, book.title, font=title_font, fill="#2D3336", anchor="mt")
        bounds = _merged_bounds(
            draw.textbbox(label_origin, label, font=label_font, anchor="mt"),
            draw.textbbox(title_origin, book.title, font=title_font, anchor="mt"),
        )
        _save_png(canvas, output_path)
        return RenderedImage(
            path=output_path,
            sha256=sha256_file(output_path),
            text_bounds=_integer_bounds(bounds),
        )
    canvas = _fit_canvas(illustration_path, (profile.width, profile.height))
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 76))
    canvas = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(canvas)
    card = (profile.text_safe_margin, 145, 1180, 805)
    title_origin = (190, 365)
    draw.rounded_rectangle(card, radius=42, fill=(250, 246, 235, 238))
    label_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=42)
    title_size = 112
    title_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=title_size)
    side_padding = title_origin[0] - card[0]
    available_width = card[2] - title_origin[0] - side_padding
    title_width = _text_width(title_font, book.title)
    if title_width > available_width:
        fitted_size = max(1, math.floor(title_size * available_width / title_width))
        title_font = title_font.font_variant(size=fitted_size)
    series_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=36)
    label = f"LEVEL {book.level}  •  BOOK {book.id}"
    draw.text((190, 230), label, font=label_font, fill="#5B6468", anchor="lt")
    draw.text(title_origin, book.title, font=title_font, fill="#2D3336", anchor="lt")
    draw.text(
        (190, 670),
        "Japanese Graded Readers",
        font=series_font,
        fill="#9A4E2E",
        anchor="lt",
    )
    bounds = _merged_bounds(
        draw.textbbox((190, 230), label, font=label_font, anchor="lt"),
        draw.textbbox(title_origin, book.title, font=title_font, anchor="lt"),
    )
    bounds = _merged_bounds(
        bounds,
        draw.textbbox(
            (190, 670),
            "Japanese Graded Readers",
            font=series_font,
            anchor="lt",
        ),
    )
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=_integer_bounds(bounds),
    )


def render_credit(
    *,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> RenderedImage:
    canvas = Image.new("RGB", (profile.width, profile.height), "#F6F0E3")
    draw = ImageDraw.Draw(canvas)
    production_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=48)
    voice_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=42)
    draw.text(
        (profile.width / 2, 455),
        PRODUCTION_CREDIT,
        font=production_font,
        fill="#2D3336",
        anchor="mm",
    )
    draw.text(
        (profile.width / 2, 585),
        VOICE_CREDIT,
        font=voice_font,
        fill="#9A4E2E",
        anchor="mm",
    )
    bounds = _merged_bounds(
        draw.textbbox(
            (profile.width / 2, 455),
            PRODUCTION_CREDIT,
            font=production_font,
            anchor="mm",
        ),
        draw.textbbox(
            (profile.width / 2, 585),
            VOICE_CREDIT,
            font=voice_font,
            anchor="mm",
        ),
    )
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=_integer_bounds(bounds),
        credit_text=EXACT_CREDIT_TEXT,
        visible_text=(PRODUCTION_CREDIT, VOICE_CREDIT),
    )


def render_intermission(
    *,
    output_path: Path,
    font_bundle: FontBundle,
    profile: VideoProfile,
) -> RenderedImage:
    canvas = Image.new("RGB", (profile.width, profile.height), "#F6F0E3")
    draw = ImageDraw.Draw(canvas)
    title_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=72)
    title = "もういちど　ききましょう"
    draw.text(
        (profile.width / 2, profile.height / 2),
        title,
        font=title_font,
        fill="#2D3336",
        anchor="mm",
    )
    bounds = draw.textbbox(
        (profile.width / 2, profile.height / 2),
        title,
        font=title_font,
        anchor="mm",
    )
    _save_png(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=_integer_bounds(bounds),
        visible_text=(title,),
    )


def render_thumbnail(
    book: BookSpec,
    *,
    illustration_path: Path,
    output_path: Path,
    font_bundle: FontBundle,
) -> RenderedImage:
    width, height = 1280, 720
    canvas = _fit_canvas(illustration_path, (width, height))
    overlay = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    overlay_draw.rounded_rectangle(
        (55, 65, 830, 645),
        radius=34,
        fill=(35, 42, 45, 218),
    )
    canvas = Image.alpha_composite(canvas, overlay)
    draw = ImageDraw.Draw(canvas)
    label_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=34)
    title_font = ImageFont.truetype(str(font_bundle.sans_jp_path), size=88)
    label = f"LEVEL {book.level}  •  {book.id}"
    draw.text((105, 155), label, font=label_font, fill="#F3DDC4", anchor="lt")
    draw.text((105, 285), book.title, font=title_font, fill="#FFF9ED", anchor="lt")
    bounds = _merged_bounds(
        draw.textbbox((105, 155), label, font=label_font, anchor="lt"),
        draw.textbbox((105, 285), book.title, font=title_font, anchor="lt"),
    )
    _save_jpeg(canvas, output_path)
    return RenderedImage(
        path=output_path,
        sha256=sha256_file(output_path),
        text_bounds=_integer_bounds(bounds),
    )
