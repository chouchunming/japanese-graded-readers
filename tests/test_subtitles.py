from __future__ import annotations

import importlib
import importlib.util
from dataclasses import replace

import pytest

from jgr.timeline import Timeline, TimelineCue


def sample_timeline() -> Timeline:
    return Timeline(
        book_id="0001",
        duration_ms=21_000,
        cues=(
            TimelineCue(kind="cover", start_ms=0, end_ms=3000),
            TimelineCue(
                kind="line",
                pass_name="preview",
                scene_id="s01",
                line_id="s01-l01",
                display_text="朝です。",
                translation_zh_tw="早上了。",
                start_ms=3000,
                audio_start_ms=3350,
                audio_end_ms=4350,
                end_ms=6000,
            ),
            TimelineCue(
                kind="line",
                pass_name="readalong",
                scene_id="s01",
                line_id="s01-l01",
                display_text="朝です。",
                translation_zh_tw="早上了。",
                start_ms=11_000,
                audio_start_ms=11_350,
                audio_end_ms=12_350,
                end_ms=14_000,
                active_line_id="s01-l01",
            ),
            TimelineCue(kind="credit", start_ms=17_000, end_ms=21_000),
        ),
    )


def test_rendered_japanese_and_traditional_chinese_srt_round_trip() -> None:
    assert importlib.util.find_spec("jgr.subtitles") is not None, "subtitles module is missing"
    subtitles = importlib.import_module("jgr.subtitles")
    renderer = getattr(subtitles, "render_srt", None)
    parser = getattr(subtitles, "parse_srt", None)
    assert renderer is not None and parser is not None, "SRT render and parse are required"

    japanese = renderer(sample_timeline(), "ja")
    traditional_chinese = renderer(sample_timeline(), "zh-TW")

    assert japanese == (
        "1\n00:00:03,000 --> 00:00:06,000\n朝です。\n\n"
        "2\n00:00:11,000 --> 00:00:14,000\n朝です。\n"
    )
    assert [cue.text for cue in parser(japanese)] == ["朝です。", "朝です。"]
    assert [cue.text for cue in parser(traditional_chinese)] == ["早上了。", "早上了。"]
    assert [cue.index for cue in parser(traditional_chinese)] == [1, 2]


def test_srt_rejects_overlapping_and_blank_cues() -> None:
    subtitles = importlib.import_module("jgr.subtitles")
    overlapping = (
        "1\n00:00:03,000 --> 00:00:06,000\n朝です。\n\n"
        "2\n00:00:05,000 --> 00:00:07,000\n駅です。\n"
    )
    with pytest.raises(ValueError, match="Overlapping"):
        subtitles.parse_srt(overlapping)

    timeline = sample_timeline()
    cues = list(timeline.cues)
    cues[1] = replace(cues[1], display_text=" ")
    with pytest.raises(ValueError, match="Blank ja subtitle"):
        subtitles.render_srt(replace(timeline, cues=tuple(cues)), "ja")
