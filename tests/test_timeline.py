from __future__ import annotations

import importlib
import importlib.util
from dataclasses import replace
from pathlib import Path

import pytest

from jgr.audio import (
    AudioBuild,
    AudioLineArtifact,
    VocabularyAudioArtifact,
    VocabularyAudioBuild,
)
from jgr.media_config import load_video_profile
from jgr.models import BookSpec

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def two_scene_book() -> BookSpec:
    return BookSpec.model_validate(
        {
            "schema_version": 2,
            "id": "0001",
            "batch": "batch-0001",
            "level": "0A",
            "slug": "timing",
            "title": "時間",
            "summary_zh_tw": "時間測試",
            "speakers": ["narrator"],
            "vocabulary": [
                {
                    "surface": "時計",
                    "reading": "とけい",
                    "romaji": "tokei",
                    "lemma": "時計",
                    "translation_zh_tw": "時鐘",
                    "scene_id": "s01",
                },
                {
                    "surface": "朝",
                    "reading": "あさ",
                    "romaji": "asa",
                    "lemma": "朝",
                    "translation_zh_tw": "早上",
                    "scene_id": "s01",
                },
                {
                    "surface": "駅",
                    "reading": "えき",
                    "romaji": "eki",
                    "lemma": "駅",
                    "translation_zh_tw": "車站",
                    "scene_id": "s02",
                },
                {
                    "surface": "電車",
                    "reading": "でんしゃ",
                    "romaji": "densha",
                    "lemma": "電車",
                    "translation_zh_tw": "電車",
                    "scene_id": "s02",
                },
            ],
            "scenes": [
                {
                    "id": "s01",
                    "image": "images/s01.webp",
                    "visual_zh_tw": "第一景",
                    "lines": [
                        {
                            "id": "s01-l01",
                            "speaker": "narrator",
                            "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です。"}],
                            "spoken": "あさです。",
                            "romaji": "asa desu.",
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
                            "spans": [{"text": "駅", "reading": "えき"}, {"text": "です。"}],
                            "spoken": "えきです。",
                            "romaji": "eki desu.",
                            "translation_zh_tw": "是車站。",
                        }
                    ],
                },
            ],
        }
    )


def schema_three_book() -> BookSpec:
    value = two_scene_book().model_dump(mode="json")
    value["schema_version"] = 3
    for scene in value["scenes"]:
        for line in scene["lines"]:
            romaji_units = line["romaji"].split()
            for index, (span, romaji) in enumerate(
                zip(line["spans"], romaji_units, strict=True)
            ):
                span["romaji"] = romaji
                span["space_after"] = index < len(line["spans"]) - 1
    for vocabulary in value["vocabulary"]:
        vocabulary["spans"] = [
            {
                "text": vocabulary["surface"],
                "reading": vocabulary["reading"],
                "romaji": vocabulary["romaji"],
            }
        ]
    return BookSpec.model_validate(value)


def story_audio_build(pass_name: str) -> AudioBuild:
    def line(line_id: str) -> AudioLineArtifact:
        path = Path(f"{pass_name}-{line_id}.wav")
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
            duration_seconds=1.0,
            reused=False,
        )

    return AudioBuild(
        book_id="0001",
        pass_name=pass_name,
        lines=(line("s01-l01"), line("s02-l01")),
    )


def vocabulary_audio_build() -> VocabularyAudioBuild:
    def artifact(item_id: str) -> VocabularyAudioArtifact:
        path = Path(f"{item_id}.wav")
        return VocabularyAudioArtifact(
            item_id=item_id,
            source_text="test",
            spoken_text="test",
            style_id=10003,
            cache_key="c" * 64,
            path=path,
            query_path=path.with_suffix(".query.json"),
            sha256="d" * 64,
            duration_seconds=1.0,
            reused=False,
        )

    return VocabularyAudioBuild(
        book_id="0001",
        intro=artifact("intro"),
        items=tuple(artifact(f"v{index:02}") for index in range(1, 5)),
    )


def test_semantic_v4_timeline_is_millisecond_exact_and_monotonic() -> None:
    assert importlib.util.find_spec("jgr.timeline") is not None, "timeline module is missing"
    timeline_module = importlib.import_module("jgr.timeline")
    build_timeline = getattr(timeline_module, "build_timeline", None)
    assert build_timeline is not None, "timeline builder has not been implemented"
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")

    timeline = build_timeline(
        two_scene_book(),
        {
            "guided_story": story_audio_build("guided_story"),
            "listening_story": story_audio_build("listening_story"),
        },
        vocabulary_audio_build(),
        profile,
    )

    assert [cue.kind for cue in timeline.cues] == [
        "cover",
        "guided_story_line",
        "guided_story_line",
        "listening_transition",
        "listening_story_line",
        "listening_story_line",
        "vocabulary_intro",
        "vocabulary_prompt",
        "vocabulary_reveal",
        "vocabulary_prompt",
        "vocabulary_reveal",
        "vocabulary_prompt",
        "vocabulary_reveal",
        "vocabulary_prompt",
        "vocabulary_reveal",
        "credit",
    ]
    assert timeline.duration_ms == 52_000
    assert timeline.cues[1].start_ms == 3_000
    assert timeline.cues[3].start_ms == 9_000
    assert timeline.cues[4].start_ms == 11_000
    assert timeline.cues[6].start_ms == 17_000
    assert timeline.cues[6].end_ms == 19_000
    assert timeline.cues[7].start_ms == 19_000
    assert timeline.cues[7].audio_start_ms == 19_250
    assert timeline.cues[7].audio_end_ms == 20_250
    assert timeline.cues[7].end_ms == 22_250
    assert timeline.cues[8].start_ms == 22_250
    assert timeline.cues[8].audio_start_ms == 22_500
    assert timeline.cues[8].end_ms == 26_000
    assert timeline.cues[-1].start_ms == 47_000
    assert timeline.cues[-1].end_ms == 52_000
    assert timeline.story_cues == (
        timeline.cues[1],
        timeline.cues[2],
        timeline.cues[4],
        timeline.cues[5],
    )
    assert timeline.audio_cues == tuple(
        cue for cue in timeline.cues if cue.kind not in {"cover", "listening_transition", "credit"}
    )
    assert timeline.cues[1].active_line_id == "s01-l01"
    assert timeline.cues[1].romaji == "asa desu."
    assert timeline.cues[4].active_line_id is None
    assert timeline.cues[7].translation_zh_tw is None
    assert timeline.cues[7].reading == "とけい"
    assert timeline.cues[7].vocabulary_index == 1
    assert timeline.cues[7].lemma == "時計"
    assert timeline.cues[8].translation_zh_tw == "時鐘"
    assert all(
        left.end_ms <= right.start_ms for left, right in zip(timeline.cues, timeline.cues[1:])
    )


def test_vocabulary_card_rejects_audio_that_cannot_fit_before_card_end() -> None:
    timeline_module = importlib.import_module("jgr.timeline")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    vocabulary_audio = vocabulary_audio_build()
    too_long = replace(vocabulary_audio.items[0], duration_seconds=2.5)

    with pytest.raises(ValueError, match="cannot fit inside vocabulary card"):
        timeline_module.build_timeline(
            two_scene_book(),
            {
                "guided_story": story_audio_build("guided_story"),
                "listening_story": story_audio_build("listening_story"),
            },
            replace(vocabulary_audio, items=(too_long, *vocabulary_audio.items[1:])),
            profile,
        )


def test_vocabulary_intro_rejects_audio_that_crosses_the_intro_card_boundary() -> None:
    timeline_module = importlib.import_module("jgr.timeline")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    vocabulary_audio = vocabulary_audio_build()
    overlong_intro = replace(vocabulary_audio.intro, duration_seconds=1.751)

    with pytest.raises(ValueError, match="intro audio cannot fit inside vocabulary intro card"):
        timeline_module.build_timeline(
            two_scene_book(),
            {
                "guided_story": story_audio_build("guided_story"),
                "listening_story": story_audio_build("listening_story"),
            },
            replace(vocabulary_audio, intro=overlong_intro),
            profile,
        )


def test_schema_three_timeline_preserves_existing_cue_order_and_timing() -> None:
    timeline_module = importlib.import_module("jgr.timeline")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    story_audio = {
        "guided_story": story_audio_build("guided_story"),
        "listening_story": story_audio_build("listening_story"),
    }
    vocabulary_audio = vocabulary_audio_build()
    existing = timeline_module.build_timeline(
        two_scene_book(),
        story_audio,
        vocabulary_audio,
        profile,
    )

    schema_three = timeline_module.build_timeline(
        schema_three_book(),
        story_audio,
        vocabulary_audio,
        profile,
        artifact_version="v6",
    )

    assert schema_three == existing
    assert [cue.pass_name for cue in schema_three.cues] == [
        cue.pass_name for cue in existing.cues
    ]


def test_level_start_keeps_a_picture_preview_in_each_story_scene() -> None:
    timeline_module = importlib.import_module("jgr.timeline")
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    book = schema_three_book().model_copy(update={"level": "Start"})
    timeline = timeline_module.build_timeline(
        book,
        {
            "guided_story": story_audio_build("guided_story"),
            "listening_story": story_audio_build("listening_story"),
        },
        vocabulary_audio_build(),
        profile,
        artifact_version="v8",
    )
    for pass_name in ("guided_story", "listening_story"):
        for scene in book.scenes:
            cues = [
                cue for cue in timeline.story_cues
                if cue.pass_name == pass_name and cue.scene_id == scene.id
            ]
            assert cues[0].audio_start_ms - cues[0].start_ms == 1500
            assert cues[-1].end_ms - cues[0].start_ms >= 7200
