from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Literal

from jgr.timeline import Timeline

SubtitleLanguage = Literal["ja", "zh-TW"]
TIMING_PATTERN = re.compile(
    r"^(?P<start>\d{2}:\d{2}:\d{2},\d{3}) --> (?P<end>\d{2}:\d{2}:\d{2},\d{3})$"
)


@dataclass(frozen=True)
class SrtCue:
    index: int
    start_ms: int
    end_ms: int
    text: str


def _format_timestamp(milliseconds: int) -> str:
    if milliseconds < 0:
        raise ValueError("SRT timestamp cannot be negative")
    hours, remainder = divmod(milliseconds, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    seconds, millis = divmod(remainder, 1000)
    return f"{hours:02}:{minutes:02}:{seconds:02},{millis:03}"


def _parse_timestamp(value: str) -> int:
    hours = int(value[0:2])
    minutes = int(value[3:5])
    seconds = int(value[6:8])
    milliseconds = int(value[9:12])
    if minutes >= 60 or seconds >= 60:
        raise ValueError(f"Invalid SRT timestamp: {value}")
    return ((hours * 60 + minutes) * 60 + seconds) * 1000 + milliseconds


def render_srt(timeline: Timeline, language: SubtitleLanguage) -> str:
    if language not in {"ja", "zh-TW"}:
        raise ValueError(f"Unsupported subtitle language: {language}")
    blocks: list[str] = []
    previous_end = 0
    for index, cue in enumerate(timeline.subtitle_cues(language), start=1):
        text = cue.display_text if language == "ja" else cue.translation_zh_tw
        cue_id = cue.line_id or cue.lemma or cue.kind
        if text is None or not text.strip():
            raise ValueError(f"Blank {language} subtitle for {cue_id}")
        if cue.start_ms < previous_end or cue.end_ms <= cue.start_ms:
            raise ValueError(f"Overlapping or invalid subtitle cue: {cue_id}")
        blocks.append(
            f"{index}\n{_format_timestamp(cue.start_ms)} --> "
            f"{_format_timestamp(cue.end_ms)}\n{text}"
        )
        previous_end = cue.end_ms
    if not blocks:
        raise ValueError("Timeline has no subtitle cues")
    return "\n\n".join(blocks) + "\n"


def parse_srt(value: str) -> tuple[SrtCue, ...]:
    blocks = value.strip().split("\n\n") if value.strip() else []
    cues: list[SrtCue] = []
    previous_end = 0
    for expected_index, block in enumerate(blocks, start=1):
        lines = block.splitlines()
        if len(lines) < 3:
            raise ValueError(f"Malformed SRT block {expected_index}")
        try:
            index = int(lines[0])
        except ValueError as error:
            raise ValueError(f"Invalid SRT index: {lines[0]}") from error
        if index != expected_index:
            raise ValueError(f"Non-sequential SRT index: {index}")
        timing = TIMING_PATTERN.fullmatch(lines[1])
        if timing is None:
            raise ValueError(f"Invalid SRT timing: {lines[1]}")
        start_ms = _parse_timestamp(timing.group("start"))
        end_ms = _parse_timestamp(timing.group("end"))
        text = "\n".join(lines[2:])
        if not text.strip():
            raise ValueError(f"Blank SRT cue: {index}")
        if start_ms < previous_end or end_ms <= start_ms:
            raise ValueError(f"Overlapping or invalid SRT cue: {index}")
        cues.append(SrtCue(index=index, start_ms=start_ms, end_ms=end_ms, text=text))
        previous_end = end_ms
    if not cues:
        raise ValueError("SRT is empty")
    return tuple(cues)
