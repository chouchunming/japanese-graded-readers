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

from jgr.io import load_book
from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, load_video_profile
from jgr.media_pipeline import _render_frame
from jgr.media_qa import FinalQaEvidence, _validate_canonical_frames
from jgr.models import BuildManifest, BuildState, TransitionEvidence
from jgr.subtitles import render_srt
from jgr.text_render import (
    EXACT_CREDIT_TEXT,
    render_cover,
    render_credit,
    render_illustration_frame,
    render_intermission,
    render_scene_frame,
)
from jgr.timeline import Timeline, TimelineCue
from jgr.video import render_book_video
from jgr.vocabulary_render import render_vocabulary_card, render_vocabulary_intro

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_level_start_guided_frame_includes_romaji_and_preserves_the_picture(
    tmp_path: Path,
) -> None:
    book = load_book(PROJECT_ROOT / "books/level-start/batch-s0001/S0001-ohayo-gozaimasu/book.yaml")
    scene = book.scenes[0]
    line = scene.lines[0]
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    fonts = FontBundle.from_project_root(PROJECT_ROOT)
    source = tmp_path / "source.png"
    picture = Image.new("RGB", (1920, 1080), "#89A9C2")
    ImageDraw.Draw(picture).rectangle((0, 900, 1920, 1080), fill="#A04050")
    picture.save(source)
    shared = {
        "active_line_id": line.id,
        "illustration_path": source,
        "font_bundle": fonts,
        "profile": profile,
    }
    expected = render_scene_frame(
        scene, output_path=tmp_path / "expected.png", picture_first=True, **shared,
    )
    assert expected.visible_text == tuple(
        text for item in scene.lines for text in (item.display_text, item.romaji)
    )
    with Image.open(expected.path).convert("RGB") as frame:
        assert frame.getpixel((960, 600)) == (160, 64, 80)

    cue = TimelineCue(
        kind="guided_story_line", pass_name="guided_story",
        scene_id=scene.id, line_id=line.id, active_line_id=line.id,
        start_ms=0, end_ms=1000,
    )
    output = tmp_path / "guided.png"
    _render_frame(
        book=book, cue=cue, illustration_paths={scene.image: source},
        output_path=output, font_bundle=fonts, profile=profile,
    )
    assert sha256_file(output) == expected.sha256

    evidence = FinalQaEvidence(
        book=book, timeline=Timeline(book.id, (cue,), 1000), font_bundle=fonts,
        illustration_paths={scene.image: source}, frame_paths={f"guided-story:{line.id}": output},
        audio_paths={}, ja_subtitle_path=tmp_path / "ja.srt",
        zh_tw_subtitle_path=tmp_path / "zh-TW.srt",
        thumbnail_path=tmp_path / "thumbnail.jpg", credit_text=EXACT_CREDIT_TEXT,
    )
    assert _validate_canonical_frames(evidence, profile) == ()
    old_frame = render_scene_frame(
        scene, output_path=tmp_path / "old.png", show_romaji=False, **shared,
    )
    legacy_evidence = replace(evidence, frame_paths={f"guided-story:{line.id}": old_frame.path})
    assert _validate_canonical_frames(legacy_evidence, profile) == (
        f"frame does not match the canonical renderer: guided-story:{line.id}",
    )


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


@pytest.mark.parametrize(
    ("failure_case", "expected_error"),
    [
        ("dimensions", "frame size is 1x1"),
        ("codec", "video codec is vp9"),
        ("faststart", "faststart atom is missing"),
        ("loudness", "integrated loudness is 999.00 LUFS"),
        ("peak", "true peak is 999.00 dBTP"),
        ("black", "unexpected black intervals"),
        ("decode", "decode failed"),
        ("nonfinite", "duration is not finite"),
    ],
)
def test_technical_media_validation_rejects_fresh_contract_failures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_case: str,
    expected_error: str,
) -> None:
    media_qa = importlib.import_module("jgr.media_qa")
    validate_technical_media = getattr(media_qa, "validate_technical_media", None)
    assert validate_technical_media is not None
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    media = media_qa.MediaReport(
        path=tmp_path / "final.mp4",
        duration_seconds=10.0,
        video_streams=1,
        audio_streams=1,
        video_codec="h264",
        pixel_format="yuv420p",
        width=1920,
        height=1080,
        fps=30.0,
        audio_codec="aac",
        sample_rate=48_000,
        audio_channels=2,
        faststart=True,
    )
    loudness = media_qa.LoudnessReport(
        integrated_lufs=-16.0,
        true_peak_dbtp=-1.5,
        loudness_range_lu=1.0,
        threshold_lufs=-26.0,
    )
    black_intervals: tuple[tuple[float, float], ...] = ()
    decode_error: str | None = None
    if failure_case == "dimensions":
        media = replace(media, width=1, height=1)
    elif failure_case == "codec":
        media = replace(media, video_codec="vp9")
    elif failure_case == "faststart":
        media = replace(media, faststart=False)
    elif failure_case == "loudness":
        loudness = replace(loudness, integrated_lufs=999.0)
    elif failure_case == "peak":
        loudness = replace(loudness, true_peak_dbtp=999.0)
    elif failure_case == "black":
        black_intervals = ((0.0, 1.0),)
    elif failure_case == "decode":
        decode_error = "decode failed"
    else:
        media = replace(media, duration_seconds=math.nan)
    monkeypatch.setattr(media_qa, "probe_media", lambda _: media)
    monkeypatch.setattr(media_qa, "measure_loudness", lambda _: loudness)
    monkeypatch.setattr(media_qa, "_decode_error", lambda _: decode_error)
    monkeypatch.setattr(media_qa, "_detect_black_intervals", lambda _: black_intervals)

    report = validate_technical_media(
        media.path,
        profile,
        expected_duration_seconds=10.0,
    )

    assert not report.passed
    assert any(expected_error in error for error in report.errors)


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


def test_final_evidence_rejects_noncanonical_semantic_states(tmp_path: Path) -> None:
    media_qa = importlib.import_module("jgr.media_qa")
    evidence_type = getattr(media_qa, "FinalQaEvidence", None)
    validate_final_evidence = getattr(media_qa, "validate_final_evidence", None)
    assert evidence_type is not None and validate_final_evidence is not None
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    font_bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(
        PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml"
    )
    scene = book.scenes[0]
    line = scene.lines[0]
    vocabulary = book.vocabulary[0]
    source = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#7395AD").save(source)
    timeline = Timeline(
        book_id=book.id,
        duration_ms=13_000,
        cues=(
            TimelineCue(kind="cover", start_ms=0, end_ms=1000),
            TimelineCue(
                kind="guided_story_line",
                pass_name="guided_story",
                scene_id=scene.id,
                line_id=line.id,
                image=scene.image,
                display_text=line.display_text,
                translation_zh_tw=line.translation_zh_tw,
                romaji=line.romaji,
                audio_path="guided.wav",
                audio_start_ms=1000,
                audio_end_ms=2000,
                active_line_id=line.id,
                start_ms=1000,
                end_ms=3000,
            ),
            TimelineCue(kind="listening_transition", start_ms=3000, end_ms=4000),
            TimelineCue(
                kind="listening_story_line",
                pass_name="listening_story",
                scene_id=scene.id,
                line_id=line.id,
                image=scene.image,
                display_text=line.display_text,
                translation_zh_tw=line.translation_zh_tw,
                romaji=line.romaji,
                audio_path="listening.wav",
                audio_start_ms=4000,
                audio_end_ms=5000,
                start_ms=4000,
                end_ms=6000,
            ),
            TimelineCue(
                kind="vocabulary_intro",
                display_text="ことば",
                romaji="kotoba",
                audio_path="intro.wav",
                audio_start_ms=6000,
                audio_end_ms=7000,
                start_ms=6000,
                end_ms=8000,
            ),
            TimelineCue(
                kind="vocabulary_prompt",
                scene_id=vocabulary.scene_id,
                image=scene.image,
                display_text=vocabulary.surface,
                romaji=vocabulary.romaji,
                reading=vocabulary.reading,
                vocabulary_index=1,
                lemma=vocabulary.lemma,
                audio_path="v01.wav",
                audio_start_ms=8000,
                audio_end_ms=9000,
                start_ms=8000,
                end_ms=10_000,
            ),
            TimelineCue(
                kind="vocabulary_reveal",
                scene_id=vocabulary.scene_id,
                image=scene.image,
                display_text=vocabulary.surface,
                translation_zh_tw=vocabulary.translation_zh_tw,
                romaji=vocabulary.romaji,
                reading=vocabulary.reading,
                vocabulary_index=1,
                lemma=vocabulary.lemma,
                audio_path="v01.wav",
                audio_start_ms=10_000,
                audio_end_ms=11_000,
                start_ms=10_000,
                end_ms=12_000,
            ),
            TimelineCue(kind="credit", start_ms=12_000, end_ms=13_000),
        ),
    )
    frame_paths = {
        "cover": render_cover(
            book,
            illustration_path=source,
            output_path=tmp_path / "cover.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "guided-story:s01-l01": render_scene_frame(
            scene,
            active_line_id=line.id,
            illustration_path=source,
            output_path=tmp_path / "guided.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "listening-transition": render_intermission(
            output_path=tmp_path / "transition.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "listening-story:s01-l01": render_illustration_frame(
            illustration_path=source,
            output_path=tmp_path / "listening.png",
            profile=profile,
        ).path,
        "vocabulary:intro": render_vocabulary_intro(
            output_path=tmp_path / "vocabulary-intro.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "vocabulary:01:prompt": render_vocabulary_card(
            vocabulary,
            state="prompt",
            index=1,
            total=len(book.vocabulary),
            illustration_path=source,
            output_path=tmp_path / "vocabulary-prompt.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "vocabulary:01:reveal": render_vocabulary_card(
            vocabulary,
            state="reveal",
            index=1,
            total=len(book.vocabulary),
            illustration_path=source,
            output_path=tmp_path / "vocabulary-reveal.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
        "credit": render_credit(
            output_path=tmp_path / "credit.png",
            font_bundle=font_bundle,
            profile=profile,
        ).path,
    }
    audio = tmp_path / "shared.wav"
    _write_sine_wav(audio)
    audio_paths = {
        "guided-story:s01-l01": audio,
        "listening-story:s01-l01": audio,
        "vocabulary:intro": audio,
        "vocabulary:01:prompt": audio,
        "vocabulary:01:reveal": audio,
    }
    ja_srt = tmp_path / "semantic-ja.srt"
    ja_srt.write_text(render_srt(timeline, "ja"), encoding="utf-8")
    zh_srt = tmp_path / "semantic-zh-TW.srt"
    zh_srt.write_text(render_srt(timeline, "zh-TW"), encoding="utf-8")
    thumbnail = tmp_path / "semantic-thumbnail.jpg"
    Image.new("RGB", (1280, 720), "#7395AD").save(thumbnail, quality=90)
    evidence = evidence_type(
        book=book,
        timeline=timeline,
        font_bundle=font_bundle,
        illustration_paths={scene.image: source},
        frame_paths=frame_paths,
        audio_paths=audio_paths,
        ja_subtitle_path=ja_srt,
        zh_tw_subtitle_path=zh_srt,
        thumbnail_path=thumbnail,
        credit_text=EXACT_CREDIT_TEXT,
    )
    assert audio_paths["vocabulary:01:prompt"] == audio_paths["vocabulary:01:reveal"]
    assert validate_final_evidence(evidence, profile) == ()

    old_intro = replace(
        timeline,
        cues=tuple(
            replace(cue, end_ms=cue.start_ms + 7000) if cue.kind == "vocabulary_intro" else cue
            for cue in timeline.cues
        ),
    )
    assert "vocabulary introduction duration does not match the video profile" in (
        validate_final_evidence(replace(evidence, timeline=old_intro), profile)
    )

    text_bearing_listening = replace(
        evidence,
        frame_paths={
            **frame_paths,
            "listening-story:s01-l01": frame_paths["guided-story:s01-l01"],
        },
    )
    assert "listening frame is not image-only" in validate_final_evidence(
        text_bearing_listening, profile
    )
    chinese_prompt = replace(
        evidence,
        frame_paths={
            **frame_paths,
            "vocabulary:01:prompt": frame_paths["vocabulary:01:reveal"],
        },
    )
    assert "vocabulary prompt contains translation" in validate_final_evidence(
        chinese_prompt, profile
    )
    wrong_credit = replace(evidence, credit_text="VOICEVOX")
    assert "credit text is not exact" in validate_final_evidence(wrong_credit, profile)
    early_zh_path = tmp_path / "early-zh-TW.srt"
    early_zh_path.write_text(
        "1\n00:00:01,000 --> 00:00:03,000\n"
        f"{line.translation_zh_tw}\n\n"
        "2\n00:00:04,000 --> 00:00:06,000\n"
        f"{line.translation_zh_tw}\n\n"
        "3\n00:00:08,000 --> 00:00:10,000\n"
        f"{vocabulary.translation_zh_tw}\n\n"
        "4\n00:00:10,000 --> 00:00:12,000\n"
        f"{vocabulary.translation_zh_tw}\n",
        encoding="utf-8",
    )
    early_zh_srt = replace(evidence, zh_tw_subtitle_path=early_zh_path)
    assert "Traditional Chinese subtitles reveal vocabulary too early" in (
        validate_final_evidence(early_zh_srt, profile)
    )
    overlong_intro = replace(timeline.cues[4], audio_end_ms=8_500)
    overlong_timeline = replace(
        timeline,
        cues=(*timeline.cues[:4], overlong_intro, *timeline.cues[5:]),
    )
    boundary_errors = validate_final_evidence(
        replace(evidence, timeline=overlong_timeline),
        profile,
    )
    assert "audio interval exceeds cue boundary: vocabulary:intro" in boundary_errors


def test_final_qa_binds_sources_and_rendered_content(tmp_path: Path) -> None:
    media_qa = importlib.import_module("jgr.media_qa")
    validate_video = getattr(media_qa, "validate_video", None)
    assert validate_video is not None, "video contract validation has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    font_bundle = FontBundle.from_project_root(PROJECT_ROOT)
    book = load_book(
        PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml"
    ).model_copy(update={"id": "fixture"})
    scene = book.scenes[0]
    line = scene.lines[0]
    timeline = Timeline(
        book_id="fixture",
        duration_ms=2000,
        cues=(
            TimelineCue(
                kind="line",
                pass_name="preview",
                scene_id=scene.id,
                line_id=line.id,
                start_ms=0,
                audio_start_ms=0,
                audio_end_ms=1000,
                end_ms=1000,
                display_text=line.display_text,
                translation_zh_tw=line.translation_zh_tw,
                active_line_id=line.id,
                audio_path="line.wav",
            ),
            TimelineCue(kind="credit", start_ms=1000, end_ms=2000),
        ),
    )
    source_illustration = tmp_path / "source.png"
    Image.new("RGB", (1920, 1080), "#315A75").save(source_illustration)
    line_frame = tmp_path / "line.png"
    render_scene_frame(
        scene,
        active_line_id=line.id,
        illustration_path=source_illustration,
        output_path=line_frame,
        font_bundle=font_bundle,
        profile=profile,
    )
    credit_frame = render_credit(
        output_path=tmp_path / "credit.png",
        font_bundle=font_bundle,
        profile=profile,
    ).path
    audio = tmp_path / "line.wav"
    _write_sine_wav(audio)
    build = render_book_video(
        timeline,
        frame_paths={"preview:s01-l01": line_frame, "credit": credit_frame},
        audio_paths={"preview:s01-l01": audio},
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
        book=book,
        timeline=timeline,
        font_bundle=font_bundle,
        illustration_paths={scene.image: source_illustration},
        frame_paths={"preview:s01-l01": line_frame, "credit": credit_frame},
        audio_paths={"preview:s01-l01": audio},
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
            frame_paths={"preview:s01-l01": line_frame, "credit": blank_credit},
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
        frame_paths={"preview:s01-l01": line_frame, "credit": erased_credit_frame},
        audio_paths={"preview:s01-l01": audio},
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
