from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Self

import yaml
from pydantic import BaseModel, ConfigDict, model_validator

from jgr.manifest import sha256_file

APPROVED_VIDEO_PROFILE: dict[str, int | float | str] = {
    "width": 1920,
    "height": 1080,
    "fps": 30,
    "cover_seconds": 3.0,
    "intermission_seconds": 2.0,
    "credit_seconds": 4.0,
    "line_lead_seconds": 0.35,
    "line_tail_seconds": 0.65,
    "scene_min_seconds": 3.0,
    "text_safe_margin": 120,
    "text_panel_bottom": 1010,
    "audio_sample_rate": 48000,
    "loudness_lufs": -16.0,
    "true_peak_dbtp": -1.5,
    "video_codec": "libx264",
    "pixel_format": "yuv420p",
    "audio_codec": "aac",
}

NOTO_SANS_CJK_JP_SHA256 = "ab2728702f90d2ae900309f299dc3c2b075010888a1a8a67fbd5b4c6aff713a0"
NOTO_OFL_SHA256 = "6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2"


class VideoProfile(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    width: int
    height: int
    fps: int
    cover_seconds: float
    intermission_seconds: float
    credit_seconds: float
    line_lead_seconds: float
    line_tail_seconds: float
    scene_min_seconds: float
    text_safe_margin: int
    text_panel_bottom: int
    audio_sample_rate: int
    loudness_lufs: float
    true_peak_dbtp: float
    video_codec: str
    pixel_format: str
    audio_codec: str

    @model_validator(mode="after")
    def must_match_approved_output_contract(self) -> Self:
        actual = self.model_dump()
        if actual != APPROVED_VIDEO_PROFILE:
            changed = sorted(
                key for key, expected in APPROVED_VIDEO_PROFILE.items() if actual.get(key) != expected
            )
            raise ValueError(f"approved output contract differs at: {', '.join(changed)}")
        return self


@dataclass(frozen=True)
class FontBundle:
    sans_jp_path: Path
    license_path: Path

    @classmethod
    def from_project_root(cls, project_root: Path) -> FontBundle:
        bundle = cls(
            sans_jp_path=project_root / "assets" / "fonts" / "NotoSansCJKjp-VF.otf",
            license_path=project_root / "assets" / "fonts" / "OFL.txt",
        )
        missing = [path for path in (bundle.sans_jp_path, bundle.license_path) if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"Missing font bundle file: {missing[0]}")
        if sha256_file(bundle.sans_jp_path) != NOTO_SANS_CJK_JP_SHA256:
            raise ValueError("Noto Sans CJK JP font SHA-256 does not match the pinned release")
        if sha256_file(bundle.license_path) != NOTO_OFL_SHA256:
            raise ValueError("Noto Sans CJK JP license SHA-256 does not match the pinned release")
        return bundle


def load_video_profile(path: Path) -> VideoProfile:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return VideoProfile.model_validate(value)
