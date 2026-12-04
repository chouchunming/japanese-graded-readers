from __future__ import annotations

import importlib
import importlib.util
import math
import subprocess
import sys
from pathlib import Path

import pytest

from jgr.media_config import load_video_profile
from jgr.video import VideoBuild

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_probe_media_reports_the_approved_synthetic_fixture(tmp_path: Path) -> None:
    assert importlib.util.find_spec("jgr.media_qa") is not None, "media QA module is missing"
    media_qa = importlib.import_module("jgr.media_qa")
    probe_media = getattr(media_qa, "probe_media", None)
    measure_loudness = getattr(media_qa, "measure_loudness", None)
    assert probe_media is not None, "media probing has not been implemented"
    assert measure_loudness is not None, "loudness measurement has not been implemented"
    fixture = tmp_path / "fixture.mp4"
    ffmpeg = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        "color=c=#315A75:s=1920x1080:r=30:d=2",
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=440:sample_rate=48000:duration=2",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-r",
        "30",
        "-c:a",
        "aac",
        "-filter:a",
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-movflags",
        "+faststart",
        "-shortest",
        str(fixture),
    ]
    command = ["caffeinate", "-i", "-m", *ffmpeg] if sys.platform == "darwin" else ffmpeg
    subprocess.run(command, check=True, capture_output=True)

    report = probe_media(fixture)

    assert report.video_codec == "h264"
    assert report.pixel_format == "yuv420p"
    assert report.width == 1920
    assert report.height == 1080
    assert report.fps == pytest.approx(30.0)
    assert report.audio_codec == "aac"
    assert report.sample_rate == 48_000
    assert report.audio_channels == 2
    assert report.video_streams == 1
    assert report.audio_streams == 1
    assert report.duration_seconds == pytest.approx(2.0, abs=1 / 30)
    assert report.faststart is True
    loudness = measure_loudness(fixture)
    assert math.isfinite(loudness.integrated_lufs)
    assert math.isfinite(loudness.true_peak_dbtp)
    assert loudness.true_peak_dbtp <= 0

    validate_video = getattr(media_qa, "validate_video", None)
    assert validate_video is not None, "video contract validation has not been implemented"
    build = VideoBuild(
        book_id="fixture",
        output_path=fixture,
        staged_path=tmp_path / "staged.mkv",
        segment_paths=(),
        expected_duration_seconds=2.0,
        preview=False,
    )
    qa = validate_video(build, load_video_profile(PROJECT_ROOT / "config/video.yaml"))
    assert qa.passed, qa.errors
