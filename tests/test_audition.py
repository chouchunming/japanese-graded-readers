from __future__ import annotations

import io
import math
import struct
import wave
from pathlib import Path
from typing import Any

from PIL import Image

from jgr.audition import (
    AUDITION_SPEEDS,
    AUDITION_TEXT,
    apply_audition_speed,
    audition_ffmpeg_command,
    build_audition_plan,
    combine_audition_wavs,
    generate_audition_audio,
    inspect_wav_bytes,
    render_audition_card,
)
from jgr.media_config import FontBundle
from jgr.nemo import NemoSpeaker

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def pcm_wav(*, amplitude: int = 8000, seconds: float = 1.2, sample_rate: int = 24000) -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(sample_rate)
        frames = [
            int(amplitude * math.sin(2 * math.pi * 220 * index / sample_rate))
            for index in range(round(seconds * sample_rate))
        ]
        handle.writeframes(b"".join(struct.pack("<h", frame) for frame in frames))
    return output.getvalue()


def test_audition_plan_uses_the_same_script_and_three_speeds_for_every_style() -> None:
    speakers = (
        NemoSpeaker.model_validate(
            {
                "name": "Voice A",
                "speaker_uuid": "speaker-a",
                "styles": [{"name": "Normal", "id": 101}],
            }
        ),
        NemoSpeaker.model_validate(
            {
                "name": "Voice B",
                "speaker_uuid": "speaker-b",
                "styles": [{"name": "Normal", "id": 202}],
            }
        ),
    )

    plan = build_audition_plan(speakers)

    assert len(plan) == 6
    assert [variant.speed_scale for variant in plan[:3]] == [1.0, 0.88, 0.96]
    assert [variant.speed_name for variant in plan[:3]] == [
        "default",
        "guided-story",
        "listening-story",
    ]
    assert plan[0].filename == "01-style-101-default-1.00.wav"
    assert plan[-1].filename == "06-style-202-listening-story-0.96.wav"
    assert AUDITION_SPEEDS == (
        ("default", 1.0),
        ("guided-story", 0.88),
        ("listening-story", 0.96),
    )
    assert AUDITION_TEXT.splitlines() == [
        "朝です。今日は、いい天気です。",
        "青いかさは、どこですか。",
        "コーヒーを一つ、ください。",
        "三時に、駅で会いましょう。",
        "ありがとうございます。",
    ]


def test_speed_override_does_not_mutate_the_engine_query() -> None:
    query = {"speedScale": 1.0, "pitchScale": 0.0, "accentPhrases": [{"pauseMora": None}]}

    changed = apply_audition_speed(query, 0.88)

    assert changed["speedScale"] == 0.88
    assert query["speedScale"] == 1.0
    assert changed["accentPhrases"] is not query["accentPhrases"]


def test_wav_inspection_detects_non_silent_unclipped_pcm() -> None:
    report = inspect_wav_bytes(pcm_wav())

    assert report.channels == 1
    assert report.sample_width_bytes == 2
    assert report.sample_rate == 24000
    assert report.duration_seconds == 1.2
    assert report.silent is False
    assert report.clipped is False
    assert 0.2 < report.peak_ratio < 0.3


def test_wav_inspection_flags_full_scale_clipping() -> None:
    report = inspect_wav_bytes(pcm_wav(amplitude=32767))

    assert report.clipped is True


def test_generation_uses_one_base_query_and_three_syntheses_per_style(tmp_path: Path) -> None:
    class FakeClient:
        def __init__(self) -> None:
            self.query_calls: list[tuple[str, int]] = []
            self.synthesis_speeds: list[float] = []

        def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
            self.query_calls.append((text, style_id))
            return {"speedScale": 1.0, "kana": "テスト'"}

        def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
            assert style_id == 101
            self.synthesis_speeds.append(query["speedScale"])
            return pcm_wav(seconds=6.0)

    speakers = (
        NemoSpeaker.model_validate(
            {
                "name": "Voice A",
                "speaker_uuid": "speaker-a",
                "styles": [{"name": "Normal", "id": 101}],
            }
        ),
    )
    client = FakeClient()

    artifacts = generate_audition_audio(client, speakers, tmp_path)

    assert client.query_calls == [(AUDITION_TEXT, 101)]
    assert client.synthesis_speeds == [1.0, 0.88, 0.96]
    assert len(artifacts) == 3
    assert all((tmp_path / artifact.variant.filename).is_file() for artifact in artifacts)
    assert all(artifact.wav_report.duration_seconds == 6.0 for artifact in artifacts)


def test_cards_and_combined_wav_match_audition_artifacts(tmp_path: Path) -> None:
    class FakeClient:
        def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
            return {"speedScale": 1.0, "kana": "テスト'"}

        def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
            return pcm_wav(seconds=6.0)

    speakers = (
        NemoSpeaker.model_validate(
            {
                "name": "Voice A",
                "speaker_uuid": "speaker-a",
                "styles": [{"name": "Normal", "id": 101}],
            }
        ),
    )
    audio_dir = tmp_path / "audio"
    artifacts = generate_audition_audio(FakeClient(), speakers, audio_dir)
    card = render_audition_card(
        artifacts[0].variant,
        tmp_path / "card.png",
        FontBundle.from_project_root(PROJECT_ROOT),
        total_variants=len(artifacts),
    )

    with Image.open(card) as image:
        assert image.size == (1920, 1080)

    combined = tmp_path / "combined.wav"
    durations = combine_audition_wavs(artifacts, audio_dir, combined, gap_seconds=0.5)
    combined_report = inspect_wav_bytes(combined.read_bytes())
    assert durations == (6.5, 6.5, 6.5)
    assert combined_report.duration_seconds == 19.5


def test_audition_video_command_uses_approved_stream_contract(tmp_path: Path) -> None:
    command = audition_ffmpeg_command(
        tmp_path / "cards.ffconcat",
        tmp_path / "combined.wav",
        tmp_path / "audition.mp4",
        duration_seconds=19.5,
    )

    assert command[:2] == ["ffmpeg", "-y"]
    assert ["-f", "concat", "-safe", "0"] == command[2:6]
    assert "libx264" in command
    assert "yuv420p" in command
    assert "aac" in command
    assert "48000" in command
    assert command[command.index("-t") + 1] == "19.500000"
    assert command[-1] == str(tmp_path / "audition.mp4")
