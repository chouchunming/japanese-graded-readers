from __future__ import annotations

import importlib
import importlib.util
from pathlib import Path

from jgr.audio import AudioBuild, AudioLineArtifact
from jgr.media_config import load_video_profile
from jgr.models import BookSpec

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def two_scene_book() -> BookSpec:
    return BookSpec.model_validate(
        {
            "id": "0001",
            "batch": "batch-0001",
            "level": "0A",
            "slug": "timing",
            "title": "時間",
            "summary_zh_tw": "時間測試",
            "speakers": ["narrator"],
            "scenes": [
                {
                    "id": "s01",
                    "image": "images/s01.webp",
                    "visual_zh_tw": "第一景",
                    "lines": [
                        {
                            "id": "s01-l01",
                            "speaker": "narrator",
                            "spans": [{"text": "朝です。"}],
                            "spoken": "あさです。",
                            "translation_zh_tw": "早上了。",
                        }
                    ],
                },
                {
                    "id": "s02",
                    "image": "images/s02.webp",
                    "visual_zh_tw": "第二景",
                    "lines": [
                        {
                            "id": "s02-l01",
                            "speaker": "narrator",
                            "spans": [{"text": "駅です。"}],
                            "spoken": "えきです。",
                            "translation_zh_tw": "是車站。",
                        }
                    ],
                },
            ],
        }
    )


def audio_build(pass_name: str) -> AudioBuild:
    def line(line_id: str, duration: float) -> AudioLineArtifact:
        path = Path(f"{line_id}.wav")
        return AudioLineArtifact(
            scene_id=line_id.split("-")[0],
            line_id=line_id,
            speaker="narrator",
            style_id=10003,
            source_text="test",
            spoken_text="test",
            cache_key="a" * 64,
            path=path,
            query_path=path.with_suffix(".query.json"),
            sha256="b" * 64,
            duration_seconds=duration,
            reused=False,
        )

    return AudioBuild(
        book_id="0001",
        pass_name=pass_name,
        lines=(line("s01-l01", 1.0), line("s02-l01", 1.5)),
    )


def test_two_pass_timeline_is_millisecond_exact_and_monotonic() -> None:
    assert importlib.util.find_spec("jgr.timeline") is not None, "timeline module is missing"
    timeline_module = importlib.import_module("jgr.timeline")
    build_timeline = getattr(timeline_module, "build_timeline", None)
    assert build_timeline is not None, "timeline builder has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")

    timeline = build_timeline(
        two_scene_book(),
        {"preview": audio_build("preview"), "readalong": audio_build("readalong")},
        profile,
    )

    assert [
        (
            cue.kind,
            cue.pass_name,
            cue.line_id,
            cue.start_ms,
            cue.audio_start_ms,
            cue.audio_end_ms,
            cue.end_ms,
            cue.active_line_id,
        )
        for cue in timeline.cues
    ] == [
        ("cover", None, None, 0, None, None, 3000, None),
        ("line", "preview", "s01-l01", 3000, 3350, 4350, 6000, None),
        ("line", "preview", "s02-l01", 6000, 6350, 7850, 9000, None),
        ("intermission", None, None, 9000, None, None, 11000, None),
        ("line", "readalong", "s01-l01", 11000, 11350, 12350, 14000, "s01-l01"),
        ("line", "readalong", "s02-l01", 14000, 14350, 15850, 17000, "s02-l01"),
        ("credit", None, None, 17000, None, None, 22000, None),
    ]
    assert timeline.duration_ms == 22_000
    assert all(left.end_ms <= right.start_ms for left, right in zip(timeline.cues, timeline.cues[1:]))
