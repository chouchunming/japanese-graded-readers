from __future__ import annotations

import importlib
import importlib.util
import math
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image

from jgr.media_config import load_video_profile
from jgr.models import BuildManifest, BuildState, TransitionEvidence
from jgr.subtitles import render_srt
from jgr.timeline import Timeline, TimelineCue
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
    timeline = Timeline(
        book_id="fixture",
        duration_ms=2000,
        cues=(
            TimelineCue(
                kind="line",
                pass_name="preview",
                line_id="l01",
                start_ms=0,
                end_ms=1000,
                display_text="朝です。",
                translation_zh_tw="早上了。",
            ),
            TimelineCue(kind="credit", start_ms=1000, end_ms=2000),
        ),
    )
    ja_srt = tmp_path / "ja.srt"
    ja_srt.write_text(render_srt(timeline, "ja"), encoding="utf-8")
    zh_srt = tmp_path / "zh-TW.srt"
    zh_srt.write_text(render_srt(timeline, "zh-TW"), encoding="utf-8")
    thumbnail = tmp_path / "thumbnail.jpg"
    Image.new("RGB", (1280, 720), "#315A75").save(thumbnail, quality=90)
    evidence_type = getattr(media_qa, "FinalQaEvidence", None)
    validate_final_evidence = getattr(media_qa, "validate_final_evidence", None)
    assert evidence_type is not None and validate_final_evidence is not None
    evidence = evidence_type(
        timeline=timeline,
        audio_paths={"preview:l01": fixture},
        ja_subtitle_path=ja_srt,
        zh_tw_subtitle_path=zh_srt,
        thumbnail_path=thumbnail,
        credit_text="音声：VOICEVOX Nemo",
    )
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    assert validate_final_evidence(evidence, profile) == ()

    qa = validate_video(build, profile, evidence=evidence)
    assert qa.passed, qa.errors
    assert qa.black_intervals == ()
    advance_after_final_qa = getattr(media_qa, "advance_after_final_qa", None)
    assert advance_after_final_qa is not None, "final state gate has not been implemented"
    manifest = BuildManifest(book_id="fixture", state=BuildState.PREVIEW_RENDERED)
    transition_evidence = TransitionEvidence(
        tool_version="jgr 0.1.0",
        input_sha256={"video": "a" * 64},
        outputs=(),
        qa_report="reports/fixture.md",
    )
    advanced = advance_after_final_qa(manifest, transition_evidence, qa)
    assert advanced.state is BuildState.FINAL_QC_PASSED
    with pytest.raises(ValueError, match="final QA did not pass"):
        advance_after_final_qa(
            manifest,
            transition_evidence,
            replace(qa, errors=("broken",)),
        )

    without_evidence = validate_video(build, profile)
    assert not without_evidence.passed
    assert "final QA evidence is required" in without_evidence.errors

    missing_audio = validate_final_evidence(replace(evidence, audio_paths={}), profile)
    assert any("missing audio lines" in error for error in missing_audio)
    wrong_credit = validate_final_evidence(replace(evidence, credit_text="VOICEVOX"), profile)
    assert "credit text is not exact" in wrong_credit

    ja_srt.write_text("invalid\n", encoding="utf-8")
    invalid_subtitles = validate_final_evidence(evidence, profile)
    assert any("Japanese subtitles" in error for error in invalid_subtitles)

    oversized_thumbnail = tmp_path / "oversized.jpg"
    Image.new("RGB", (1280, 720), "#315A75").save(oversized_thumbnail, quality=90)
    with oversized_thumbnail.open("ab") as handle:
        handle.write(b"0" * (2 * 1024 * 1024))
    bad_thumbnail = validate_final_evidence(
        replace(evidence, thumbnail_path=oversized_thumbnail), profile
    )
    assert "thumbnail exceeds 2 MB" in bad_thumbnail


def test_decode_and_black_frame_checks_reject_bad_media(tmp_path: Path) -> None:
    media_qa = importlib.import_module("jgr.media_qa")
    decode_error = media_qa._decode_error
    detect_black_intervals = media_qa._detect_black_intervals
    corrupt = tmp_path / "corrupt.mp4"
    corrupt.write_bytes(b"not a media file")
    assert decode_error(corrupt).startswith("full decode failed")

    black = tmp_path / "black.mp4"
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
        "color=c=black:s=1920x1080:r=30:d=1",
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        str(black),
    ]
    command = ["caffeinate", "-i", "-m", *ffmpeg] if sys.platform == "darwin" else ffmpeg
    subprocess.run(command, check=True, capture_output=True)
    intervals = detect_black_intervals(black)
    assert len(intervals) == 1
    assert intervals[0][0] == 0
    assert intervals[0][1] == pytest.approx(1.0, abs=1 / 30)
