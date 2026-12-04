from __future__ import annotations

import importlib
import importlib.util
import math
import struct
import subprocess
import sys
import wave
from dataclasses import replace
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import BuildManifest, BuildState, TransitionEvidence
from jgr.subtitles import render_srt
from jgr.text_render import EXACT_CREDIT_TEXT, render_credit
from jgr.timeline import Timeline, TimelineCue
from jgr.video import render_book_video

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


def _write_sine_wav(path: Path, *, seconds: float = 1.0) -> None:
    sample_count = round(48_000 * seconds)
    phase = 0.0
    samples: list[int] = []
    for index in range(sample_count):
        time = index / 48_000
        frequency = 260 + 90 * math.sin(2 * math.pi * 2.3 * time)
        amplitude = 2200 + 3800 * (0.5 + 0.5 * math.sin(2 * math.pi * 3.7 * time))
        phase += 2 * math.pi * frequency / 48_000
        samples.append(round(amplitude * math.sin(phase)))
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(48_000)
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def test_final_qa_binds_sources_and_rendered_content(tmp_path: Path) -> None:
    media_qa = importlib.import_module("jgr.media_qa")
    validate_video = getattr(media_qa, "validate_video", None)
    assert validate_video is not None, "video contract validation has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    font_bundle = FontBundle.from_project_root(PROJECT_ROOT)
    timeline = Timeline(
        book_id="fixture",
        duration_ms=2000,
        cues=(
            TimelineCue(
                kind="line",
                pass_name="preview",
                line_id="l01",
                start_ms=0,
                audio_start_ms=0,
                audio_end_ms=1000,
                end_ms=1000,
                display_text="朝です。",
                translation_zh_tw="早上了。",
            ),
            TimelineCue(kind="credit", start_ms=1000, end_ms=2000),
        ),
    )
    line_frame = tmp_path / "line.png"
    Image.new("RGB", (1920, 1080), "#315A75").save(line_frame)
    credit_frame = render_credit(
        output_path=tmp_path / "credit.png",
        font_bundle=font_bundle,
        profile=profile,
    ).path
    audio = tmp_path / "line.wav"
    _write_sine_wav(audio)
    build = render_book_video(
        timeline,
        frame_paths={"preview:l01": line_frame, "credit": credit_frame},
        audio_paths={"preview:l01": audio},
        output_path=tmp_path / "fixture.mp4",
        build_dir=tmp_path / "build",
        profile=profile,
        preview=False,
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
        font_bundle=font_bundle,
        frame_paths={"preview:l01": line_frame, "credit": credit_frame},
        audio_paths={"preview:l01": audio},
        ja_subtitle_path=ja_srt,
        zh_tw_subtitle_path=zh_srt,
        thumbnail_path=thumbnail,
        credit_text=EXACT_CREDIT_TEXT,
    )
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
    blank_credit = tmp_path / "blank-credit.png"
    Image.new("RGB", (1920, 1080), "#F6F0E3").save(blank_credit)
    missing_visible_credit = validate_final_evidence(
        replace(
            evidence,
            frame_paths={"preview:l01": line_frame, "credit": blank_credit},
        ),
        profile,
    )
    assert "credit frame does not match the canonical renderer" in missing_visible_credit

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

    wrong_video = tmp_path / "wrong-frame.mp4"
    wrong_frame_command = [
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
        str(wrong_video),
    ]
    wrong_frame_command = (
        ["caffeinate", "-i", "-m", *wrong_frame_command]
        if sys.platform == "darwin"
        else wrong_frame_command
    )
    subprocess.run(wrong_frame_command, check=True, capture_output=True)
    wrong_frame_qa = validate_video(
        replace(build, output_path=wrong_video, output_sha256=sha256_file(wrong_video)),
        profile,
        evidence=evidence,
    )
    assert any("rendered frame mismatch" in error for error in wrong_frame_qa.errors)

    erased_credit_frame = tmp_path / "erased-credit.png"
    with Image.open(credit_frame).convert("RGB") as image:
        ImageDraw.Draw(image).rectangle((500, 520, 1420, 650), fill="#F6F0E3")
        image.save(erased_credit_frame)
    erased_credit_build = render_book_video(
        timeline,
        frame_paths={"preview:l01": line_frame, "credit": erased_credit_frame},
        audio_paths={"preview:l01": audio},
        output_path=tmp_path / "erased-credit.mp4",
        build_dir=tmp_path / "build-erased-credit",
        profile=profile,
        preview=False,
    )
    erased_credit_qa = validate_video(
        replace(erased_credit_build, frame_sha256=build.frame_sha256),
        profile,
        evidence=evidence,
    )
    assert any(
        "rendered credit text mismatch" in error for error in erased_credit_qa.errors
    )

    silent_video = tmp_path / "silent-narration.mp4"
    silent_command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(build.output_path),
        "-f",
        "lavfi",
        "-i",
        "anullsrc=channel_layout=stereo:sample_rate=48000",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-t",
        "2",
        "-movflags",
        "+faststart",
        str(silent_video),
    ]
    silent_command = (
        ["caffeinate", "-i", "-m", *silent_command]
        if sys.platform == "darwin"
        else silent_command
    )
    subprocess.run(silent_command, check=True, capture_output=True)
    silent_qa = validate_video(
        replace(build, output_path=silent_video, output_sha256=sha256_file(silent_video)),
        profile,
        evidence=evidence,
    )
    assert any("silent narration interval" in error for error in silent_qa.errors)

    wrong_tone_video = tmp_path / "wrong-tone.mp4"
    wrong_tone_command = [
        "ffmpeg",
        "-nostdin",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-i",
        str(build.output_path),
        "-f",
        "lavfi",
        "-i",
        "sine=frequency=880:sample_rate=48000:duration=2",
        "-map",
        "0:v:0",
        "-map",
        "1:a:0",
        "-c:v",
        "copy",
        "-c:a",
        "aac",
        "-filter:a",
        "loudnorm=I=-16:TP=-1.5:LRA=11",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-t",
        "2",
        "-movflags",
        "+faststart",
        str(wrong_tone_video),
    ]
    wrong_tone_command = (
        ["caffeinate", "-i", "-m", *wrong_tone_command]
        if sys.platform == "darwin"
        else wrong_tone_command
    )
    subprocess.run(wrong_tone_command, check=True, capture_output=True)
    wrong_tone_qa = validate_video(
        replace(
            build,
            output_path=wrong_tone_video,
            output_sha256=sha256_file(wrong_tone_video),
        ),
        profile,
        evidence=evidence,
    )
    assert any("narration content mismatch" in error for error in wrong_tone_qa.errors)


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
