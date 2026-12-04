from __future__ import annotations

import importlib
import importlib.util
from dataclasses import replace

import pytest

from jgr.subtitles import parse_srt, render_srt
from jgr.timeline import Timeline, TimelineCue


def sample_v4_timeline() -> Timeline:
    return Timeline(
        book_id="0001",
        duration_ms=36_000,
        cues=(
            TimelineCue(kind="cover", start_ms=0, end_ms=3000),
            TimelineCue(
                kind="guided_story_line",
                pass_name="guided_story",
                scene_id="s01",
                line_id="s01-l01",
                display_text="朝です。",
                translation_zh_tw="早上了。",
                romaji="asa desu.",
                start_ms=3000,
                audio_start_ms=3350,
                audio_end_ms=4350,
                end_ms=6000,
                active_line_id="s01-l01",
            ),
            TimelineCue(kind="listening_transition", start_ms=9000, end_ms=11_000),
            TimelineCue(
                kind="listening_story_line",
                pass_name="listening_story",
                scene_id="s01",
                line_id="s01-l01",
                display_text="朝です。",
                translation_zh_tw="早上了。",
                romaji="asa desu.",
                start_ms=11_000,
                audio_start_ms=11_350,
                audio_end_ms=12_350,
                end_ms=14_000,
            ),
            TimelineCue(
                kind="vocabulary_intro",
                display_text="ことば",
                romaji="kotoba",
                start_ms=17_000,
                audio_start_ms=17_250,
                audio_end_ms=18_250,
                end_ms=24_000,
            ),
            TimelineCue(
                kind="vocabulary_prompt",
                display_text="時計",
                reading="とけい",
                romaji="tokei",
                vocabulary_index=1,
                lemma="時計",
                start_ms=24_000,
                audio_start_ms=24_250,
                audio_end_ms=25_250,
                end_ms=27_250,
            ),
            TimelineCue(
                kind="vocabulary_reveal",
                display_text="時計",
                translation_zh_tw="時鐘",
                reading="とけい",
                romaji="tokei",
                vocabulary_index=1,
                lemma="時計",
                start_ms=27_250,
                audio_start_ms=27_500,
                audio_end_ms=28_500,
                end_ms=31_000,
            ),
            TimelineCue(kind="credit", start_ms=31_000, end_ms=36_000),
        ),
    )


def test_rendered_japanese_and_traditional_chinese_srt_round_trip() -> None:
    assert importlib.util.find_spec("jgr.subtitles") is not None, "subtitles module is missing"
    subtitles = importlib.import_module("jgr.subtitles")
    renderer = getattr(subtitles, "render_srt", None)
    parser = getattr(subtitles, "parse_srt", None)
    assert renderer is not None and parser is not None, "SRT render and parse are required"

    japanese = parser(renderer(sample_v4_timeline(), "ja"))
    traditional_chinese = parser(renderer(sample_v4_timeline(), "zh-TW"))

    assert [cue.text for cue in japanese] == [
        "朝です。",
        "朝です。",
        "ことば",
        "時計",
        "時計",
    ]
    assert [cue.text for cue in traditional_chinese] == ["早上了。", "早上了。", "時鐘"]
    assert [cue.index for cue in traditional_chinese] == [1, 2, 3]


def test_vocabulary_translation_starts_at_reveal_not_prompt() -> None:
    timeline = sample_v4_timeline()
    ja = parse_srt(render_srt(timeline, "ja"))
    zh = parse_srt(render_srt(timeline, "zh-TW"))
    assert any(cue.text == "時計" and cue.start_ms == 24_000 for cue in ja)
    assert not any(cue.text == "時鐘" and cue.start_ms < 27_250 for cue in zh)
    assert any(cue.text == "時鐘" and cue.start_ms == 27_250 for cue in zh)
    assert all("asa" not in cue.text for cue in ja)


def test_srt_rejects_overlapping_and_blank_cues() -> None:
    subtitles = importlib.import_module("jgr.subtitles")
    overlapping = (
        "1\n00:00:03,000 --> 00:00:06,000\n朝です。\n\n"
        "2\n00:00:05,000 --> 00:00:07,000\n駅です。\n"
    )
    with pytest.raises(ValueError, match="Overlapping"):
        subtitles.parse_srt(overlapping)

    timeline = sample_v4_timeline()
    cues = list(timeline.cues)
    cues[1] = replace(cues[1], display_text=" ")
    with pytest.raises(ValueError, match="Blank ja subtitle"):
        subtitles.render_srt(replace(timeline, cues=tuple(cues)), "ja")
