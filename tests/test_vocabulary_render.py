from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image, ImageChops, ImageDraw, ImageFont

from jgr.alignment_render import (
    AlignmentFonts,
    LaidOutAlignmentUnit,
    layout_alignment_spans,
)
from jgr.io import load_book
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import VocabularySpec

PROJECT_ROOT = Path(__file__).resolve().parents[1]
_VOCABULARY_ALIGNMENT_TOP = 250.0
_VOCABULARY_UNIT_GAP = 8.0
_VOCABULARY_WORD_GAP = 24.0
_VOCABULARY_READING_GAP = 12.0
_VOCABULARY_ROMAJI_GAP = 14.0
_VOCABULARY_LINE_GAP = 24.0


def _vocabulary_alignment(
    item: VocabularySpec,
    *,
    bundle: FontBundle,
    profile_width: int,
    text_safe_margin: int,
) -> tuple[AlignmentFonts, tuple[LaidOutAlignmentUnit, ...]]:
    fonts = AlignmentFonts(
        reading=ImageFont.truetype(str(bundle.sans_jp_path), size=48),
        japanese=ImageFont.truetype(str(bundle.sans_jp_path), size=92),
        romaji=ImageFont.truetype(str(bundle.sans_jp_path), size=36),
    )
    left_width = round(profile_width * 0.58)
    start_x = left_width + 64
    return fonts, layout_alignment_spans(
        item.spans,
        fonts=fonts,
        start_x=start_x,
        start_y=_VOCABULARY_ALIGNMENT_TOP,
        max_width=profile_width - text_safe_margin - start_x,
        unit_gap=_VOCABULARY_UNIT_GAP,
        word_gap=_VOCABULARY_WORD_GAP,
        reading_gap=_VOCABULARY_READING_GAP,
        romaji_gap=_VOCABULARY_ROMAJI_GAP,
        line_gap=_VOCABULARY_LINE_GAP,
        center_lines=True,
    )


def _alignment_row_boxes(
    unit: LaidOutAlignmentUnit,
    *,
    fonts: AlignmentFonts,
    measurement: ImageDraw.ImageDraw,
) -> tuple[tuple[float, float, float, float], ...]:
    boxes: list[tuple[float, float, float, float]] = []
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


def _assert_box_has_ink(
    image: Image.Image,
    bounds: tuple[float, float, float, float],
) -> None:
    background = image.getpixel((image.width - 1, round((bounds[1] + bounds[3]) / 2)))
    assert any(pixel != background for pixel in image.crop(bounds).get_flattened_data())


def _renderer_module() -> ModuleType:
    assert importlib.util.find_spec("jgr.vocabulary_render") is not None, (
        "vocabulary renderer is missing"
    )
    return importlib.import_module("jgr.vocabulary_render")


def test_vocabulary_intro_displays_japanese_and_romaji_within_safe_bounds(tmp_path: Path) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_intro", None)
    assert renderer is not None, "vocabulary intro renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)

    rendered = renderer(
        output_path=tmp_path / "intro.png",
        font_bundle=bundle,
        profile=profile,
    )

    with Image.open(rendered.path) as image:
        assert image.size == (profile.width, profile.height)
    assert rendered.visible_text == ("ことば", "kotoba")
    left, top, right, bottom = rendered.text_bounds
    assert left >= profile.text_safe_margin
    assert top >= 0
    assert right <= profile.width - profile.text_safe_margin
    assert bottom <= profile.text_panel_bottom


def test_schema_three_vocabulary_prompt_centres_three_rows_per_unit(
    tmp_path: Path,
) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    item = book.vocabulary[0]
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    prompt = renderer(
        item,
        state="prompt",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "prompt.png",
        font_bundle=bundle,
        profile=profile,
    )
    fonts, layout = _vocabulary_alignment(
        item,
        bundle=bundle,
        profile_width=profile.width,
        text_safe_margin=profile.text_safe_margin,
    )
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))

    with Image.open(prompt.path).convert("RGB") as image:
        assert image.size == (1920, 1080)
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
            assert unit.reading_x is not None
            assert unit.reading_width is not None
            assert unit.reading_x + unit.reading_width / 2 == pytest.approx(
                center,
                abs=1.0,
            )
            for box in _alignment_row_boxes(
                unit,
                fonts=fonts,
                measurement=measurement,
            ):
                _assert_box_has_ink(image, box)
    assert prompt.text_bounds[3] <= profile.text_panel_bottom


def test_long_single_alignment_word_fits_vocabulary_safe_panel(tmp_path: Path) -> None:
    renderer = _renderer_module().render_vocabulary_card
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    item = VocabularySpec.model_validate(
        {
            "surface": "持って行きます",
            "reading": "もっていきます",
            "romaji": "motteikimasu",
            "spans": [
                {"text": "持って行きます", "reading": "もっていきます", "romaji": "motteikimasu"}
            ],
            "lemma": "持って行く",
            "translation_zh_tw": "帶去",
            "scene_id": "s05",
        }
    )
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    prompt, reveal = [
        renderer(
            item,
            state=state,
            index=5,
            total=5,
            illustration_path=source,
            output_path=tmp_path / f"{state}.png",
            font_bundle=bundle,
            profile=profile,
            level="1A",
        )
        for state in ("prompt", "reveal")
    ]
    assert {item.surface, item.reading, item.romaji} <= set(prompt.visible_text)
    assert item.translation_zh_tw in reveal.visible_text
    for card in (prompt, reveal):
        left, top, right, bottom = card.text_bounds
        assert left >= round(profile.width * 0.58)
        assert top >= 0
        assert right <= profile.width - profile.text_safe_margin
        assert bottom <= profile.text_panel_bottom

    with Image.open(prompt.path) as prompt_image, Image.open(reveal.path) as reveal_image:
        region = (0, 0, profile.width, 735)
        difference = ImageChops.difference(prompt_image.crop(region), reveal_image.crop(region))
        assert difference.getbbox() is None


def test_schema_three_vocabulary_reveal_reuses_identical_alignment_block(
    tmp_path: Path,
) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    item = book.vocabulary[0]
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    prompt = renderer(
        item,
        state="prompt",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "prompt.png",
        font_bundle=bundle,
        profile=profile,
    )
    reveal = renderer(
        item,
        state="reveal",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "reveal.png",
        font_bundle=bundle,
        profile=profile,
    )

    with Image.open(prompt.path).convert("RGB") as prompt_image, Image.open(
        reveal.path
    ).convert("RGB") as reveal_image:
        alignment_difference = ImageChops.difference(
            prompt_image.crop((0, 0, profile.width, 735)),
            reveal_image.crop((0, 0, profile.width, 735)),
        )
        assert alignment_difference.getbbox() is None
        full_difference = ImageChops.difference(prompt_image, reveal_image)
        difference_bounds = full_difference.getbbox()
    assert difference_bounds is not None
    split_x = round(profile.width * 0.58)
    reveal_region = (split_x + 64, 735, profile.width - 120, 925)
    assert difference_bounds[0] >= reveal_region[0]
    assert difference_bounds[1] >= reveal_region[1]
    assert difference_bounds[2] <= reveal_region[2]
    assert difference_bounds[3] <= reveal_region[3]
    assert reveal.visible_text == (*prompt.visible_text, item.translation_zh_tw)


def test_vocabulary_prompt_still_hides_chinese(tmp_path: Path) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    item = book.vocabulary[0]
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    prompt = renderer(
        item,
        state="prompt",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "prompt.png",
        font_bundle=bundle,
        profile=profile,
    )
    alternate_prompt = renderer(
        item.model_copy(update={"translation_zh_tw": "不同翻譯"}),
        state="prompt",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "alternate-prompt.png",
        font_bundle=bundle,
        profile=profile,
    )

    assert prompt.visible_text == ("ことば 1 / 5", "時計", "とけい", "tokei")
    assert alternate_prompt.sha256 == prompt.sha256
    assert item.translation_zh_tw not in prompt.visible_text
    with Image.open(prompt.path).convert("RGB") as prompt_image, Image.open(
        alternate_prompt.path
    ).convert("RGB") as alternate_image:
        assert ImageChops.difference(prompt_image, alternate_image).getbbox() is None


def test_schema_two_vocabulary_card_retains_legacy_centered_strings(
    tmp_path: Path,
) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    item = book.vocabulary[0].model_copy(update={"spans": ()})
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    prompt = renderer(
        item,
        state="prompt",
        index=1,
        total=5,
        illustration_path=source,
        output_path=tmp_path / "legacy-prompt.png",
        font_bundle=bundle,
        profile=profile,
    )

    split_x = round(profile.width * 0.58)
    panel_center_x = (split_x + profile.width) / 2
    measurement = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    expected_rows = (
        (
            item.surface,
            ImageFont.truetype(str(bundle.sans_jp_path), size=92),
            330,
        ),
        (
            item.reading,
            ImageFont.truetype(str(bundle.sans_jp_path), size=48),
            485,
        ),
        (
            item.romaji,
            ImageFont.truetype(str(bundle.sans_jp_path), size=36),
            590,
        ),
    )
    with Image.open(prompt.path).convert("RGB") as prompt_image:
        assert prompt_image.getpixel((split_x - 1, 10)) == (137, 169, 194)
        assert prompt_image.getpixel((split_x, 10)) == (246, 240, 227)
        for text, font, center_y in expected_rows:
            assert text is not None
            box = measurement.textbbox(
                (panel_center_x, center_y),
                text,
                font=font,
                anchor="mm",
            )
            assert (box[0] + box[2]) / 2 == pytest.approx(panel_center_x, abs=1.0)
            _assert_box_has_ink(prompt_image, box)
    assert prompt.visible_text == ("ことば 1 / 5", "時計", "とけい", "tokei")
    assert prompt.text_bounds[3] <= profile.text_panel_bottom


@pytest.mark.parametrize(
    ("index", "total"),
    ((0, 5), (6, 5), (1, 3), (1, 7)),
)
def test_vocabulary_card_rejects_invalid_position(
    tmp_path: Path,
    index: int,
    total: int,
) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)

    with pytest.raises(ValueError, match="vocabulary card position"):
        renderer(
            book.vocabulary[0],
            state="prompt",
            index=index,
            total=total,
            illustration_path=source,
            output_path=tmp_path / f"invalid-{index}-{total}.png",
            font_bundle=bundle,
            profile=profile,
        )


def test_vocabulary_card_rejects_text_outside_safe_panel(tmp_path: Path) -> None:
    renderer = getattr(_renderer_module(), "render_vocabulary_card", None)
    assert renderer is not None, "vocabulary card renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    bundle = FontBundle.from_project_root(PROJECT_ROOT)
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source)
    item = VocabularySpec(
        surface="時計" * 30,
        reading="とけい",
        romaji="tokei",
        lemma="時計",
        translation_zh_tw="時鐘",
        scene_id="s01",
    )

    with pytest.raises(ValueError, match="safe panel"):
        renderer(
            item,
            state="prompt",
            index=1,
            total=5,
            illustration_path=source,
            output_path=tmp_path / "overflow.png",
            font_bundle=bundle,
            profile=profile,
        )
