from __future__ import annotations

import importlib
import importlib.util
import math
import struct
import wave
from itertools import pairwise
from pathlib import Path

import pytest
from PIL import Image

from jgr.manifest import ArtifactCollisionError
from jgr.media_config import load_video_profile
from jgr.media_qa import probe_media
from jgr.timeline import Timeline, TimelineCue

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_semantic_cues_have_stable_frame_and_audio_keys() -> None:
    video = importlib.import_module("jgr.video")
    cue_key = getattr(video, "cue_key", None)
    assert cue_key is not None, "semantic cue keys have not been implemented"
    guided = TimelineCue(
        kind="guided_story_line",
        pass_name="guided_story",
        line_id="s01-l01",
        start_ms=0,
        end_ms=1000,
    )
    listening = TimelineCue(
        kind="listening_story_line",
        pass_name="listening_story",
        line_id="s01-l01",
        start_ms=0,
        end_ms=1000,
    )
    intro = TimelineCue(kind="vocabulary_intro", start_ms=0, end_ms=1000)
    prompt = TimelineCue(
        kind="vocabulary_prompt",
        vocabulary_index=1,
        start_ms=0,
        end_ms=1000,
    )
    reveal = TimelineCue(
        kind="vocabulary_reveal",
        vocabulary_index=1,
        start_ms=0,
        end_ms=1000,
    )
    credit = TimelineCue(kind="credit", start_ms=0, end_ms=1000)

    assert cue_key(guided) == "guided-story:s01-l01"
    assert cue_key(listening) == "listening-story:s01-l01"
    assert cue_key(intro) == "vocabulary:intro"
    assert cue_key(prompt) == "vocabulary:01:prompt"
    assert cue_key(reveal) == "vocabulary:01:reveal"
    assert cue_key(credit) == "credit"


def test_staged_renderer_requires_a_unique_frame_key_per_cue(tmp_path: Path) -> None:
    video = importlib.import_module("jgr.video")
    timeline = Timeline(
        book_id="duplicate",
        duration_ms=2000,
        cues=(
            TimelineCue(kind="credit", start_ms=0, end_ms=1000),
            TimelineCue(kind="credit", start_ms=1000, end_ms=2000),
        ),
    )

    with pytest.raises(ValueError, match="Duplicate cue frame key: credit"):
        video.render_book_video(
            timeline,
            frame_paths={},
            audio_paths={},
            output_path=tmp_path / "fixture.mp4",
            build_dir=tmp_path / "build",
            profile=load_video_profile(PROJECT_ROOT / "config/video.yaml"),
            preview=True,
        )


def test_ffmpeg_segment_and_final_commands_lock_the_output_contract(tmp_path: Path) -> None:
    assert importlib.util.find_spec("jgr.video") is not None, "video module is missing"
    video = importlib.import_module("jgr.video")
    build_segment_command = getattr(video, "build_segment_command", None)
    build_final_encode_command = getattr(video, "build_final_encode_command", None)
    assert build_segment_command is not None and build_final_encode_command is not None
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    cue = TimelineCue(
        kind="line",
        pass_name="preview",
        scene_id="s01",
        line_id="s01-l01",
        start_ms=3000,
        audio_start_ms=3350,
        audio_end_ms=5350,
        end_ms=6000,
        audio_path="line.wav",
    )

    segment = build_segment_command(
        cue,
        frame_count=90,
        frame_path=tmp_path / "frame.png",
        audio_path=tmp_path / "line.wav",
        output_path=tmp_path / "segment.mkv",
        profile=profile,
    )
    final = build_final_encode_command(
        staged_path=tmp_path / "staged.mkv",
        output_path=tmp_path / "final.mp4",
        profile=profile,
        preview=False,
        expected_duration_seconds=3.0,
    )

    assert segment[0] == "ffmpeg"
    assert "adelay=350" in " ".join(segment)
    assert "atrim=duration=3.000" in " ".join(segment)
    assert segment[segment.index("-frames:v") + 1] == "90"
    assert [segment[index + 1] for index, value in enumerate(segment[:-1]) if value == "-r"] == ["30"]
    assert "libx264" in final
    assert "yuv420p" in final
    assert "aac" in final
    assert "48000" in final
    assert "loudnorm=I=-16.0:TP=-1.5:LRA=11" in final
    assert "+faststart" in final
    assert final[final.index("-t") + 1] == "3.000"


def test_frame_plan_quantizes_absolute_boundaries_without_cumulative_drift() -> None:
    video = importlib.import_module("jgr.video")
    plan_frame_spans = getattr(video, "plan_frame_spans", None)
    assert plan_frame_spans is not None, "global frame planning has not been implemented"
    cues: list[TimelineCue] = []
    cursor = 0
    for index in range(35):
        end = cursor + 1001 + index % 7
        cues.append(TimelineCue(kind="credit", start_ms=cursor, end_ms=end))
        cursor = end
    timeline = Timeline(book_id="drift", cues=tuple(cues), duration_ms=cursor)

    spans = plan_frame_spans(timeline, fps=30)

    assert spans[0].start_frame == 0
    assert all(left.end_frame == right.start_frame for left, right in pairwise(spans))
    assert spans[-1].end_frame == round(timeline.duration_ms * 30 / 1000)
    for cue, span in zip(timeline.cues, spans):
        assert abs(span.start_frame / 30 - cue.start_ms / 1000) <= 1 / 60
        assert abs(span.end_frame / 30 - cue.end_ms / 1000) <= 1 / 60


def test_rendered_artifact_install_never_overwrites_different_bytes(tmp_path: Path) -> None:
    video = importlib.import_module("jgr.video")
    install_rendered_artifact = getattr(video, "install_rendered_artifact", None)
    assert install_rendered_artifact is not None, "collision-safe artifact install is missing"
    destination = tmp_path / "final.mp4"
    destination.write_bytes(b"approved")
    identical = tmp_path / "identical.mp4"
    identical.write_bytes(b"approved")

    install_rendered_artifact(identical, destination)

    assert destination.read_bytes() == b"approved"
    assert not identical.exists()
    different = tmp_path / "different.mp4"
    different.write_bytes(b"changed")
    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        install_rendered_artifact(different, destination)
    assert destination.read_bytes() == b"approved"
    assert different.exists()


def test_rendered_artifact_install_handles_a_concurrent_destination(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    video = importlib.import_module("jgr.video")
    candidate = tmp_path / "candidate.mp4"
    candidate.write_bytes(b"candidate")
    destination = tmp_path / "final.mp4"

    def racing_link(_candidate: Path, raced_destination: Path) -> None:
        raced_destination.write_bytes(b"concurrent")
        raise FileExistsError

    monkeypatch.setattr(video.os, "link", racing_link)
    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        video.install_rendered_artifact(candidate, destination)

    assert destination.read_bytes() == b"concurrent"
    assert candidate.read_bytes() == b"candidate"


def test_staged_renderer_builds_a_semantic_v4_fixture(tmp_path: Path) -> None:
    video = importlib.import_module("jgr.video")
    renderer = getattr(video, "render_book_video", None)
    assert renderer is not None, "staged book renderer has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    frame = tmp_path / "frame.png"
    Image.new("RGB", (1920, 1080), "#315A75").save(frame)
    audio = tmp_path / "line.wav"
    samples = [
        round(6000 * math.sin(2 * math.pi * 440 * index / 48_000))
        for index in range(48_000)
    ]
    with wave.open(str(audio), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(48_000)
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    timeline = Timeline(
        book_id="fixture",
        duration_ms=1600,
        cues=(
            TimelineCue(kind="cover", start_ms=0, end_ms=200),
            TimelineCue(
                kind="guided_story_line",
                pass_name="guided_story",
                scene_id="s01",
                line_id="s01-l01",
                start_ms=200,
                audio_start_ms=200,
                audio_end_ms=300,
                end_ms=400,
                audio_path="guided.wav",
            ),
            TimelineCue(kind="listening_transition", start_ms=400, end_ms=600),
            TimelineCue(
                kind="listening_story_line",
                pass_name="listening_story",
                scene_id="s01",
                line_id="s01-l01",
                start_ms=600,
                audio_start_ms=600,
                audio_end_ms=700,
                end_ms=800,
                audio_path="listening.wav",
            ),
            TimelineCue(
                kind="vocabulary_intro",
                start_ms=800,
                audio_start_ms=800,
                audio_end_ms=900,
                end_ms=1000,
                audio_path="intro.wav",
            ),
            TimelineCue(
                kind="vocabulary_prompt",
                vocabulary_index=1,
                start_ms=1000,
                audio_start_ms=1000,
                audio_end_ms=1100,
                end_ms=1200,
                audio_path="v01.wav",
            ),
            TimelineCue(
                kind="vocabulary_reveal",
                vocabulary_index=1,
                start_ms=1200,
                audio_start_ms=1200,
                audio_end_ms=1300,
                end_ms=1400,
                audio_path="v01.wav",
            ),
            TimelineCue(kind="credit", start_ms=1400, end_ms=1600),
        ),
    )
    frame_keys = {
        "cover",
        "guided-story:s01-l01",
        "listening-transition",
        "listening-story:s01-l01",
        "vocabulary:intro",
        "vocabulary:01:prompt",
        "vocabulary:01:reveal",
        "credit",
    }
    audio_keys = {
        "guided-story:s01-l01",
        "listening-story:s01-l01",
        "vocabulary:intro",
        "vocabulary:01:prompt",
        "vocabulary:01:reveal",
    }

    build = renderer(
        timeline,
        frame_paths={key: frame for key in frame_keys},
        audio_paths={key: audio for key in audio_keys},
        output_path=tmp_path / "fixture.mp4",
        build_dir=tmp_path / "build",
        profile=profile,
        preview=True,
    )
    report = probe_media(build.output_path)
    staged_report = probe_media(build.staged_path)

    assert len(build.segment_paths) == 8
    assert build.expected_duration_seconds == 1.6
    assert staged_report.duration_seconds == pytest.approx(1.6, abs=0.001)
    assert report.duration_seconds == pytest.approx(1.6, abs=1 / 30)
    assert report.video_codec == "h264"
    assert report.audio_codec == "aac"
    assert report.faststart is True
    assert build.timeline_sha256
    assert set(dict(build.frame_sha256)) == frame_keys
    assert set(dict(build.audio_sha256)) == audio_keys
    assert len(build.segment_sha256) == 8
    assert build.staged_sha256
    assert build.output_sha256
    concat = (tmp_path / "build" / "segments.ffconcat").read_text(encoding="utf-8")
    assert concat.count("duration 0.200000000") == 8


def test_staged_renderer_builds_byte_deterministic_matroska_intermediates(
    tmp_path: Path,
) -> None:
    video = importlib.import_module("jgr.video")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    frame = tmp_path / "frame.png"
    Image.new("RGB", (64, 64), "#315A75").save(frame)
    audio = tmp_path / "line.wav"
    samples = [
        round(6000 * math.sin(2 * math.pi * 440 * index / 48_000))
        for index in range(48_000)
    ]
    with wave.open(str(audio), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(48_000)
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    timeline = Timeline(
        book_id="deterministic",
        duration_ms=1000,
        cues=(
            TimelineCue(
                kind="guided_story_line",
                pass_name="guided_story",
                scene_id="s01",
                line_id="s01-l01",
                start_ms=0,
                audio_start_ms=0,
                audio_end_ms=1000,
                end_ms=1000,
                audio_path="guided.wav",
            ),
        ),
    )

    first = video.render_book_video(
        timeline,
        frame_paths={"guided-story:s01-l01": frame},
        audio_paths={"guided-story:s01-l01": audio},
        output_path=tmp_path / "first.mp4",
        build_dir=tmp_path / "build-first",
        profile=profile,
        preview=True,
    )
    second = video.render_book_video(
        timeline,
        frame_paths={"guided-story:s01-l01": frame},
        audio_paths={"guided-story:s01-l01": audio},
        output_path=tmp_path / "second.mp4",
        build_dir=tmp_path / "build-second",
        profile=profile,
        preview=True,
    )

    assert first.segment_sha256 == second.segment_sha256
    assert first.staged_sha256 == second.staged_sha256
