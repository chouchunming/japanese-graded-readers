from __future__ import annotations

import importlib
import importlib.util
from itertools import pairwise
from math import sqrt
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps
from pydantic import ValidationError

from jgr.alignment_render import (
    AlignmentFonts,
    LaidOutAlignmentUnit,
    layout_alignment_spans,
)
from jgr.io import load_book
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import LineSpec, RubySpan, SceneSpec

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_ACTIVE = (154, 78, 46)
_INACTIVE = (52, 56, 58)
_STORY_UNIT_GAP = 3.0
_STORY_WORD_GAP = 18.0
_STORY_READING_GAP = 8.0
_STORY_ROMAJI_GAP = 8.0
_STORY_LINE_GAP = 18.0
_PALETTE_MAX_BLEND_DISTANCE = 2.0
_PALETTE_MIN_ALPHA = 0.55
_PALETTE_MAX_ENDPOINT_DISTANCE = 120.0


def _story_fonts(bundle: FontBundle, line_count: int) -> AlignmentFonts:
    if line_count == 1:
        japanese_size, reading_size, romaji_size = (48, 22, 20)
    elif line_count == 2:
        japanese_size, reading_size, romaji_size = (40, 18, 18)
    else:
        japanese_size, reading_size, romaji_size = (34, 15, 16)
    return AlignmentFonts(
        reading=ImageFont.truetype(str(bundle.sans_jp_path), size=reading_size),
        japanese=ImageFont.truetype(str(bundle.sans_jp_path), size=japanese_size),
        romaji=ImageFont.truetype(str(bundle.sans_jp_path), size=romaji_size),
    )


def _alignment_row_boxes(
    unit: LaidOutAlignmentUnit,
    *,
    fonts: AlignmentFonts,
    measurement: ImageDraw.ImageDraw,
) -> tuple[tuple[int, int, int, int], ...]:
    boxes: list[tuple[int, int, int, int]] = []
    if (
        unit.span.reading is not None
        and unit.reading_x is not None
        and unit.reading_y is not None
    ):
        boxes.append(
            measurement.textbbox(
                (unit.reading_x, unit.reading_y),
                unit.span.reading,
                font=fonts.reading,
                anchor="lt",
            )
        )
    boxes.append(
        measurement.textbbox(
            (unit.japanese_x, unit.japanese_y),
            unit.span.text,
            font=fonts.japanese,
            anchor="lt",
        )
    )
    assert unit.span.romaji is not None
    boxes.append(
        measurement.textbbox(
            (unit.romaji_x, unit.romaji_y),
            unit.span.romaji,
            font=fonts.romaji,
            anchor="lt",
        )
    )
    return tuple(boxes)


def _story_alignment_layouts(
    scene: SceneSpec,
    *,
    bundle: FontBundle,
    profile_width: int,
    text_safe_margin: int,
) -> tuple[AlignmentFonts, tuple[tuple[LaidOutAlignmentUnit, ...], ...]]:
    fonts = _story_fonts(bundle, len(scene.lines))
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    cursor_y = 668.0
    layouts: list[tuple[LaidOutAlignmentUnit, ...]] = []
    for line in scene.lines:
        layout = layout_alignment_spans(
            line.spans,
            fonts=fonts,
            start_x=text_safe_margin,
            start_y=cursor_y,
            max_width=profile_width - 2 * text_safe_margin,
            unit_gap=_STORY_UNIT_GAP,
            word_gap=_STORY_WORD_GAP,
            reading_gap=_STORY_READING_GAP,
            romaji_gap=_STORY_ROMAJI_GAP,
            line_gap=_STORY_LINE_GAP,
        )
        layouts.append(layout)
        cursor_y = max(
            box[3]
            for unit in layout
            for box in _alignment_row_boxes(unit, fonts=fonts, measurement=measurement)
        ) + 24
    return fonts, tuple(layouts)


def _assert_box_uses_palette(
    image: Image.Image,
    bounds: tuple[float, float, float, float],
    *,
    expected: tuple[int, int, int],
    rejected: tuple[int, int, int],
) -> None:
    background = image.getpixel((image.width - 1, round((bounds[1] + bounds[3]) / 2)))
    pixels = [pixel for pixel in image.crop(bounds).get_flattened_data() if pixel != background]
    assert pixels

    def blend_metrics(
        pixel: tuple[int, ...],
        foreground: tuple[int, int, int],
    ) -> tuple[float, float, float]:
        direction = tuple(
            foreground_channel - background_channel
            for foreground_channel, background_channel in zip(foreground, background)
        )
        magnitude = sum(channel * channel for channel in direction)
        alpha = sum(
            (pixel_channel - background_channel) * direction_channel
            for pixel_channel, background_channel, direction_channel in zip(
                pixel,
                background,
                direction,
            )
        ) / magnitude
        alpha = min(1.0, max(0.0, alpha))
        blend_distance = sqrt(
            sum(
                (
                    pixel_channel
                    - (background_channel + alpha * direction_channel)
                )
                ** 2
                for pixel_channel, background_channel, direction_channel in zip(
                    pixel,
                    background,
                    direction,
                )
            )
        )
        endpoint_distance = sqrt(
            sum(
                (pixel_channel - foreground_channel) ** 2
                for pixel_channel, foreground_channel in zip(pixel, foreground)
            )
        )
        return blend_distance, alpha, endpoint_distance

    sample = max(
        pixels,
        key=lambda pixel: sum(
            (pixel_channel - background_channel) ** 2
            for pixel_channel, background_channel in zip(pixel, background)
        ),
    )
    expected_distance, expected_alpha, endpoint_distance = blend_metrics(sample, expected)
    rejected_distance, _, _ = blend_metrics(sample, rejected)
    # Across all 77 approved story row boxes, bundled-font rendering measured
    # residual <= 0.704, alpha >= 0.595, and endpoint distance <= 106.20.
    assert expected_distance <= _PALETTE_MAX_BLEND_DISTANCE
    assert expected_alpha >= _PALETTE_MIN_ALPHA
    assert endpoint_distance <= _PALETTE_MAX_ENDPOINT_DISTANCE
    assert expected_distance < rejected_distance


@pytest.mark.parametrize(
    ("wrong_colour", "expected", "rejected"),
    (
        ((255, 0, 0), _ACTIVE, _INACTIVE),
        ((255, 128, 0), _ACTIVE, _INACTIVE),
        ((0, 0, 0), _INACTIVE, _ACTIVE),
        ((0, 0, 64), _INACTIVE, _ACTIVE),
    ),
    ids=("pure-red", "orange", "black", "navy"),
)
def test_story_palette_probe_rejects_wrong_colours(
    wrong_colour: tuple[int, int, int],
    expected: tuple[int, int, int],
    rejected: tuple[int, int, int],
) -> None:
    image = Image.new("RGB", (24, 24), (250, 246, 235))
    bounds = (4.0, 4.0, 16.0, 16.0)
    ImageDraw.Draw(image).rectangle(bounds, fill=wrong_colour)

    with pytest.raises(AssertionError):
        _assert_box_uses_palette(
            image,
            bounds,
            expected=expected,
            rejected=rejected,
        )


@pytest.mark.parametrize(
    ("expected", "rejected", "opacity"),
    ((_ACTIVE, _INACTIVE, 0.60), (_INACTIVE, _ACTIVE, 0.71)),
    ids=("active", "inactive"),
)
def test_story_palette_probe_accepts_antialiased_approved_colours(
    expected: tuple[int, int, int],
    rejected: tuple[int, int, int],
    opacity: float,
) -> None:
    background = (250, 246, 235)
    antialiased = tuple(
        round(
            background_channel
            + opacity * (expected_channel - background_channel)
        )
        for background_channel, expected_channel in zip(background, expected)
    )
    image = Image.new("RGB", (24, 24), background)
    bounds = (4.0, 4.0, 16.0, 16.0)
    ImageDraw.Draw(image).rectangle(bounds, fill=antialiased)

    _assert_box_uses_palette(
        image,
        bounds,
        expected=expected,
        rejected=rejected,
    )


def test_committed_video_profile_matches_approved_output_contract() -> None:
    profile = load_video_profile(PROJECT_ROOT / "config" / "video.yaml")

    assert profile.width == 1920
    assert profile.height == 1080
    assert profile.fps == 30
    assert profile.cover_seconds == 3.0
    assert profile.intermission_seconds == 2.0
    assert profile.credit_seconds == 5.0
    assert profile.vocabulary_intro_seconds == 2.0
    assert profile.vocabulary_card_seconds == 7.0
    assert profile.vocabulary_answer_delay_seconds == 2.0
    assert profile.vocabulary_audio_lead_seconds == 0.25
    assert profile.loudness_lufs == -16.0
    assert profile.true_peak_dbtp == -1.5
    assert profile.video_codec == "libx264"
    assert profile.pixel_format == "yuv420p"
    assert profile.audio_codec == "aac"


def test_video_profile_rejects_contract_drift(tmp_path: Path) -> None:
    value = yaml.safe_load((PROJECT_ROOT / "config" / "video.yaml").read_text(encoding="utf-8"))
    value["width"] = 1280
    path = tmp_path / "video.yaml"
    path.write_text(yaml.safe_dump(value), encoding="utf-8")

    with pytest.raises(ValidationError, match="approved output contract"):
        load_video_profile(path)


def test_font_bundle_is_readable_and_covers_level_zero_glyphs() -> None:
    bundle = FontBundle.from_project_root(PROJECT_ROOT)

    assert bundle.sans_jp_path.is_file()
    assert bundle.license_path.is_file()
    assert "SIL OPEN FONT LICENSE Version 1.1" in bundle.license_path.read_text(encoding="utf-8")

    font = ImageFont.truetype(str(bundle.sans_jp_path), size=48)
    required = "朝駅傘猫珈琲あいうえおアイウエオ１２３"
    missing = [character for character in required if font.getmask(character).getbbox() is None]
    assert missing == []


def test_ruby_layout_centers_reading_and_wraps_only_between_spans() -> None:
    assert importlib.util.find_spec("jgr.text_render") is not None, "text renderer is missing"
    text_render = importlib.import_module("jgr.text_render")
    layout = getattr(text_render, "layout_ruby_spans", None)
    assert layout is not None, "ruby layout has not been implemented"
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    base_font = ImageFont.truetype(str(bundle.sans_jp_path), size=64)
    ruby_font = ImageFont.truetype(str(bundle.sans_jp_path), size=29)
    spans = (
        RubySpan(text="朝", reading="あさひ"),
        RubySpan(text="です。"),
        RubySpan(text="駅", reading="えき"),
    )

    placed = layout(
        spans,
        base_font=base_font,
        ruby_font=ruby_font,
        start_x=120,
        start_y=100,
        max_width=300,
        ruby_gap=8,
        line_gap=24,
    )

    first = placed[0]
    assert first.ruby_x is not None
    assert first.ruby_width is not None
    assert first.ruby_y is not None
    assert first.ruby_x + first.ruby_width / 2 == pytest.approx(
        first.base_x + first.base_width / 2,
        abs=1.0,
    )
    assert first.run_width >= max(first.base_width, first.ruby_width)
    assert placed[0].line_index == placed[1].line_index
    assert placed[2].line_index == placed[1].line_index + 1


def test_scene_frame_is_safe_deterministic_and_visibly_renders_ruby_text(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    renderer = getattr(text_render, "render_scene_frame", None)
    assert renderer is not None, "scene frame renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    first = renderer(
        book.scenes[0],
        active_line_id="s01-l01",
        illustration_path=source,
        output_path=tmp_path / "frame-1.png",
        font_bundle=bundle,
        profile=profile,
    )
    second = renderer(
        book.scenes[0],
        active_line_id="s01-l01",
        illustration_path=source,
        output_path=tmp_path / "frame-2.png",
        font_bundle=bundle,
        profile=profile,
    )

    with Image.open(first.path) as rendered:
        assert rendered.size == (1920, 1080)
        assert ImageChops.difference(rendered.convert("RGB"), Image.open(source)).getbbox() is not None
    assert first.sha256 == second.sha256
    left, top, right, bottom = first.text_bounds
    assert left >= profile.text_safe_margin
    assert right <= profile.width - profile.text_safe_margin
    assert top >= 0
    assert bottom <= profile.text_panel_bottom


def test_guided_schema_three_frame_centres_romaji_under_every_unit(
    tmp_path: Path,
) -> None:
    text_render = importlib.import_module("jgr.text_render")
    renderer = getattr(text_render, "render_scene_frame", None)
    assert renderer is not None, "scene frame renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    rendered = renderer(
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
    fonts, layouts = _story_alignment_layouts(
        book.scenes[0],
        bundle=bundle,
        profile_width=profile.width,
        text_safe_margin=profile.text_safe_margin,
    )
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))

    with Image.open(rendered.path).convert("RGB") as image:
        assert image.size == (1920, 1080)
        for layout in layouts:
            for unit in layout:
                center = unit.column_x + unit.column_width / 2
                assert unit.japanese_x + unit.japanese_width / 2 == pytest.approx(
                    center,
                    abs=1.0,
                )
                assert unit.romaji_x + unit.romaji_width / 2 == pytest.approx(
                    center,
                    abs=1.0,
                )
                if unit.reading_x is not None and unit.reading_width is not None:
                    assert unit.reading_x + unit.reading_width / 2 == pytest.approx(
                        center,
                        abs=1.0,
                    )
                for box in _alignment_row_boxes(
                    unit,
                    fonts=fonts,
                    measurement=measurement,
                ):
                    _assert_box_uses_palette(
                        image,
                        box,
                        expected=_ACTIVE if unit in layouts[0] else _INACTIVE,
                        rejected=_INACTIVE if unit in layouts[0] else _ACTIVE,
                    )


def test_picture_first_guided_panel_keeps_the_full_illustration(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    scene = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml").scenes[0]
    source = tmp_path / "picture.png"
    picture = Image.new("RGB", (1920, 1080), "#89A9C2")
    ImageDraw.Draw(picture).rectangle((0, 900, 1920, 1080), fill="#A04050")
    picture.save(source)
    rendered = text_render.render_scene_frame(
        scene,
        active_line_id=scene.lines[0].id,
        illustration_path=source,
        output_path=tmp_path / "guided.png",
        font_bundle=bundle,
        profile=profile,
        show_romaji=False,
    )
    assert rendered.visible_text == tuple(line.display_text for line in scene.lines)
    with Image.open(rendered.path).convert("RGB") as image:
        assert image.getpixel((960, 690)) == (160, 64, 80)


def test_picture_first_guided_panel_adapts_to_two_long_lines(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    spans = tuple(
        RubySpan(text="時計", reading="とけい", romaji="tokei", space_after=i < 27)
        for i in range(28)
    )
    lines = tuple(
        LineSpec(
            id=f"long-l{i:02}", speaker="narrator", spans=spans,
            spoken="とけい" * 28, romaji=" ".join(["tokei"] * 28),
            translation_zh_tw="時鐘",
        )
        for i in (1, 2)
    )
    scene = SceneSpec(id="long", image="long.png", visual_zh_tw="時鐘", lines=lines)
    source = tmp_path / "picture.png"
    picture = Image.new("RGB", (1920, 1080), "#89A9C2")
    ImageDraw.Draw(picture).rectangle((0, 1050, 1919, 1079), fill="#A04050")
    picture.save(source)

    results = [
        text_render.render_scene_frame(
            scene, active_line_id=line.id, illustration_path=source,
            output_path=tmp_path / f"{line.id}.png", font_bundle=bundle,
            profile=profile, picture_first=True, preserve_picture_aspect=True,
        )
        for line in lines
    ]
    assert results[0].picture_bounds == results[1].picture_bounds
    for result in results:
        assert result.picture_bounds is not None
        x, y, right, bottom = result.picture_bounds
        assert bottom < result.text_bounds[1] <= result.text_bounds[3] <= profile.text_panel_bottom
        assert result.visible_text == tuple(text for line in lines for text in (line.display_text, line.romaji))
        expected = ImageOps.contain(picture, (right - x, bottom - y), Image.Resampling.LANCZOS)
        with Image.open(result.path) as rendered:
            actual = rendered.convert("RGB").crop(result.picture_bounds)
        assert ImageChops.difference(actual, expected).getbbox() is None


def test_guided_active_and_inactive_colours_apply_to_all_three_rows(
    tmp_path: Path,
) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    rendered = text_render.render_scene_frame(
        book.scenes[0],
        active_line_id="s01-l01",
        illustration_path=source,
        output_path=tmp_path / "guided.png",
        font_bundle=bundle,
        profile=profile,
    )
    fonts, layouts = _story_alignment_layouts(
        book.scenes[0],
        bundle=bundle,
        profile_width=profile.width,
        text_safe_margin=profile.text_safe_margin,
    )
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))

    with Image.open(rendered.path).convert("RGB") as image:
        for line_index, layout in enumerate(layouts):
            expected, rejected = (
                (_ACTIVE, _INACTIVE) if line_index == 0 else (_INACTIVE, _ACTIVE)
            )
            for unit in layout:
                for box in _alignment_row_boxes(
                    unit,
                    fonts=fonts,
                    measurement=measurement,
                ):
                    _assert_box_uses_palette(
                        image,
                        box,
                        expected=expected,
                        rejected=rejected,
                    )


def test_guided_long_line_wraps_only_at_reviewed_word_boundaries(
    tmp_path: Path,
) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    spans = tuple(
        span
        for word_index in range(15)
        for span in (
            RubySpan(text="時", reading="と", romaji="to"),
            RubySpan(
                text="計",
                reading="けい",
                romaji="kei",
                space_after=word_index < 14,
            ),
        )
    )
    line = LineSpec(
        id="long-l01",
        speaker="narrator",
        spans=spans,
        spoken="とけい" * 15,
        romaji=" ".join("tokei" for _ in range(15)),
        translation_zh_tw="時鐘",
    )
    scene = SceneSpec(
        id="long",
        image="long.png",
        visual_zh_tw="長行換行測試",
        lines=(line,),
    )
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    fonts, (layout,) = _story_alignment_layouts(
        scene,
        bundle=bundle,
        profile_width=profile.width,
        text_safe_margin=profile.text_safe_margin,
    )
    assert {unit.line_index for unit in layout} == {0, 1}
    for previous, current in pairwise(layout):
        if previous.line_index != current.line_index:
            assert previous.span.space_after
    for index in range(0, len(layout), 2):
        assert layout[index].line_index == layout[index + 1].line_index

    rendered = text_render.render_scene_frame(
        scene,
        active_line_id=line.id,
        illustration_path=source,
        output_path=tmp_path / "wrapped.png",
        font_bundle=bundle,
        profile=profile,
    )
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    with Image.open(rendered.path).convert("RGB") as image:
        for unit in layout:
            for box in _alignment_row_boxes(
                unit,
                fonts=fonts,
                measurement=measurement,
            ):
                _assert_box_uses_palette(
                    image,
                    box,
                    expected=_ACTIVE,
                    rejected=_INACTIVE,
                )
    assert rendered.text_bounds[3] <= profile.text_panel_bottom


def test_schema_two_guided_frame_retains_legacy_rendering_path(
    tmp_path: Path,
) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    original = book.scenes[0].lines[1]
    legacy_line = original.model_copy(
        update={
            "spans": tuple(
                RubySpan(text=span.text, reading=span.reading) for span in original.spans
            )
        }
    )
    legacy_scene = book.scenes[0].model_copy(update={"lines": (legacy_line,)})
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    rendered = text_render.render_scene_frame(
        legacy_scene,
        active_line_id=legacy_line.id,
        illustration_path=source,
        output_path=tmp_path / "legacy.png",
        font_bundle=bundle,
        profile=profile,
    )

    base_font = ImageFont.truetype(str(bundle.sans_jp_path), size=48)
    ruby_font = ImageFont.truetype(str(bundle.sans_jp_path), size=22)
    romaji_font = ImageFont.truetype(str(bundle.sans_jp_path), size=20)
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    placed = text_render.layout_ruby_spans(
        legacy_line.spans,
        base_font=base_font,
        ruby_font=ruby_font,
        start_x=profile.text_safe_margin,
        start_y=668,
        max_width=profile.width - 2 * profile.text_safe_margin,
        ruby_gap=8,
        line_gap=18,
    )
    japanese_bottom = max(
        measurement.textbbox(
            (span.base_x, span.base_y),
            span.text,
            font=base_font,
            anchor="lt",
        )[3]
        for span in placed
    )
    assert legacy_line.romaji is not None
    romaji_box = measurement.textbbox(
        (profile.text_safe_margin, japanese_bottom + 8),
        legacy_line.romaji,
        font=romaji_font,
        anchor="lt",
    )
    with Image.open(rendered.path).convert("RGB") as image:
        _assert_box_uses_palette(
            image,
            romaji_box,
            expected=_ACTIVE,
            rejected=_INACTIVE,
        )
    assert rendered.visible_text == (legacy_line.display_text, legacy_line.romaji)
    assert rendered.text_bounds[3] <= profile.text_panel_bottom


def test_listening_frame_contains_no_alignment_text(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#7395AD").save(source)
    rendered = text_render.render_illustration_frame(
        illustration_path=source,
        output_path=tmp_path / "listening.png",
        profile=profile,
    )

    with Image.open(rendered.path).convert("RGB") as image, Image.open(source).convert(
        "RGB"
    ) as expected:
        assert image.size == (1920, 1080)
        assert ImageChops.difference(image, expected).getbbox() is None
    assert rendered.text_bounds == (0, 0, 0, 0)
    assert rendered.visible_text == ()


def test_first_pass_illustration_frame_is_cropped_to_the_video_contract(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    renderer = getattr(text_render, "render_illustration_frame", None)
    assert renderer is not None, "first-pass frame renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1500, 1000), "#7395AD").save(source)

    rendered = renderer(
        illustration_path=source,
        output_path=tmp_path / "frame.png",
        profile=profile,
    )

    with Image.open(rendered.path) as image:
        assert image.size == (1920, 1080)
    assert rendered.text_bounds == (0, 0, 0, 0)


def test_cover_transition_credit_and_thumbnail_use_exact_canonical_copy(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    render_cover = getattr(text_render, "render_cover", None)
    render_credit = getattr(text_render, "render_credit", None)
    render_intermission = getattr(text_render, "render_intermission", None)
    render_thumbnail = getattr(text_render, "render_thumbnail", None)
    assert all(
        (render_cover, render_credit, render_intermission, render_thumbnail)
    ), "approved card renderers are missing"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#7395AD").save(source)

    cover = render_cover(
        book,
        illustration_path=source,
        output_path=tmp_path / "cover.png",
        font_bundle=bundle,
        profile=profile,
    )
    credit = render_credit(
        output_path=tmp_path / "credit.png",
        font_bundle=bundle,
        profile=profile,
    )
    intermission = render_intermission(
        output_path=tmp_path / "intermission.png",
        font_bundle=bundle,
        profile=profile,
    )
    thumbnail = render_thumbnail(
        book,
        illustration_path=source,
        output_path=tmp_path / "thumbnail.jpg",
        font_bundle=bundle,
    )

    with Image.open(cover.path) as image:
        assert image.size == (1920, 1080)
    with Image.open(credit.path) as image:
        assert image.size == (1920, 1080)
    with Image.open(intermission.path) as image:
        assert image.size == (1920, 1080)
    with Image.open(thumbnail.path) as image:
        assert image.size == (1280, 720)
    assert thumbnail.path.stat().st_size < 2_000_000
    assert intermission.visible_text == ("もういちど　ききましょう",)
    assert credit.visible_text == (
        "企画・制作：Vincent Chou／Japanese Graded Readers",
        "音声：VOICEVOX Nemo",
    )
    assert credit.credit_text == (
        "企画・制作：Vincent Chou／Japanese Graded Readers\n音声：VOICEVOX Nemo"
    )


def test_cover_contains_a_long_japanese_title_inside_the_card(tmp_path: Path) -> None:
    text_render = importlib.import_module("jgr.text_render")
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    book = book.model_copy(update={"title": "小さな 橋を 出します"})
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#7395AD").save(source)
    cover = text_render.render_cover(
        book,
        illustration_path=source,
        output_path=tmp_path / "cover.png",
        font_bundle=FontBundle.from_project_root(PROJECT_ROOT),
        profile=load_video_profile(PROJECT_ROOT / "config/video.yaml"),
    )
    assert cover.text_bounds[2] <= 1110
