from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageChops, ImageFont
from pydantic import ValidationError

from jgr.io import load_book
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import RubySpan

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_committed_video_profile_matches_approved_output_contract() -> None:
    profile = load_video_profile(PROJECT_ROOT / "config" / "video.yaml")

    assert profile.width == 1920
    assert profile.height == 1080
    assert profile.fps == 30
    assert profile.cover_seconds == 3.0
    assert profile.intermission_seconds == 2.0
    assert profile.credit_seconds == 5.0
    assert profile.vocabulary_intro_seconds == 7.0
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


def test_guided_frame_renders_romaji_below_japanese(tmp_path: Path) -> None:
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
