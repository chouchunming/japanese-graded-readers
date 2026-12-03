from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from PIL import ImageFont
from pydantic import ValidationError

from jgr.media_config import FontBundle, load_video_profile

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_committed_video_profile_matches_approved_output_contract() -> None:
    profile = load_video_profile(PROJECT_ROOT / "config" / "video.yaml")

    assert profile.width == 1920
    assert profile.height == 1080
    assert profile.fps == 30
    assert profile.cover_seconds == 3.0
    assert profile.intermission_seconds == 2.0
    assert profile.credit_seconds == 4.0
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
