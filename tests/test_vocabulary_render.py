from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path
from types import ModuleType

import pytest
from PIL import Image, ImageChops

from jgr.io import load_book
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import VocabularySpec

PROJECT_ROOT = Path(__file__).resolve().parents[1]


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


def test_vocabulary_prompt_hides_chinese_and_reveal_adds_it(tmp_path: Path) -> None:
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
    assert reveal.visible_text == (*prompt.visible_text, "時鐘")
    assert alternate_prompt.sha256 == prompt.sha256
    assert prompt.sha256 != reveal.sha256
    assert prompt.text_bounds[3] <= profile.text_panel_bottom
    assert reveal.text_bounds[3] <= profile.text_panel_bottom
    split_x = round(profile.width * 0.58)
    with Image.open(prompt.path) as prompt_image, Image.open(reveal.path) as reveal_image:
        assert prompt_image.getpixel((split_x - 1, 10)) == (137, 169, 194)
        assert prompt_image.getpixel((split_x, 10)) == (246, 240, 227)
        difference = ImageChops.difference(
            prompt_image.convert("RGB"),
            reveal_image.convert("RGB"),
        )
        difference_bounds = difference.getbbox()
    assert difference_bounds is not None
    reveal_region = (split_x + 64, 735, profile.width - 120, 925)
    assert difference_bounds[0] >= reveal_region[0]
    assert difference_bounds[1] >= reveal_region[1]
    assert difference_bounds[2] <= reveal_region[2]
    assert difference_bounds[3] <= reveal_region[3]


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
