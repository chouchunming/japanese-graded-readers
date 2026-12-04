from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Literal

from jgr.audio import AudioBuild
from jgr.media_config import VideoProfile
from jgr.models import BookSpec

PassName = Literal["preview", "readalong"]
CueKind = Literal["cover", "line", "intermission", "credit"]


@dataclass(frozen=True)
class TimelineCue:
    kind: CueKind
    start_ms: int
    end_ms: int
    pass_name: PassName | None = None
    scene_id: str | None = None
    line_id: str | None = None
    image: str | None = None
    display_text: str | None = None
    translation_zh_tw: str | None = None
    audio_path: str | None = None
    audio_start_ms: int | None = None
    audio_end_ms: int | None = None
    active_line_id: str | None = None


@dataclass(frozen=True)
class Timeline:
    book_id: str
    cues: tuple[TimelineCue, ...]
    duration_ms: int

    @property
    def line_cues(self) -> tuple[TimelineCue, ...]:
        return tuple(cue for cue in self.cues if cue.kind == "line")


def _milliseconds(seconds: float) -> int:
    return round(seconds * 1000)


def _append_pass(
    cues: list[TimelineCue],
    *,
    start_ms: int,
    book: BookSpec,
    audio: AudioBuild,
    pass_name: PassName,
    profile: VideoProfile,
) -> int:
    if audio.book_id != book.id or audio.pass_name != pass_name:
        raise ValueError(f"Audio build does not match {book.id} {pass_name}")
    expected_lines = [line for scene in book.scenes for line in scene.lines]
    expected_ids = [line.id for line in expected_lines]
    actual_ids = [line.line_id for line in audio.lines]
    if actual_ids != expected_ids:
        raise ValueError(f"Audio line order mismatch for {pass_name}")
    audio_by_id = {line.line_id: line for line in audio.lines}
    lead_ms = _milliseconds(profile.line_lead_seconds)
    tail_ms = _milliseconds(profile.line_tail_seconds)
    scene_min_ms = _milliseconds(profile.scene_min_seconds)
    cursor = start_ms

    for scene in book.scenes:
        scene_start = cursor
        scene_cues: list[TimelineCue] = []
        for line in scene.lines:
            audio_line = audio_by_id[line.id]
            audio_duration_ms = _milliseconds(audio_line.duration_seconds)
            audio_start = cursor + lead_ms
            audio_end = audio_start + audio_duration_ms
            end = audio_end + tail_ms
            scene_cues.append(
                TimelineCue(
                    kind="line",
                    pass_name=pass_name,
                    scene_id=scene.id,
                    line_id=line.id,
                    image=scene.image,
                    display_text=line.display_text,
                    translation_zh_tw=line.translation_zh_tw,
                    audio_path=str(audio_line.path),
                    start_ms=cursor,
                    audio_start_ms=audio_start,
                    audio_end_ms=audio_end,
                    end_ms=end,
                    active_line_id=line.id if pass_name == "readalong" else None,
                )
            )
            cursor = end
        scene_duration = cursor - scene_start
        if scene_duration < scene_min_ms:
            extension = scene_min_ms - scene_duration
            last = scene_cues[-1]
            scene_cues[-1] = TimelineCue(**{**last.__dict__, "end_ms": last.end_ms + extension})
            cursor += extension
        cues.extend(scene_cues)
    return cursor


def build_timeline(
    book: BookSpec,
    audio_builds: Mapping[str, AudioBuild],
    profile: VideoProfile,
) -> Timeline:
    if set(audio_builds) != {"preview", "readalong"}:
        raise ValueError("Timeline requires preview and readalong audio builds")
    cover_end = _milliseconds(profile.cover_seconds)
    cues = [TimelineCue(kind="cover", start_ms=0, end_ms=cover_end)]
    cursor = _append_pass(
        cues,
        start_ms=cover_end,
        book=book,
        audio=audio_builds["preview"],
        pass_name="preview",
        profile=profile,
    )
    intermission_end = cursor + _milliseconds(profile.intermission_seconds)
    cues.append(TimelineCue(kind="intermission", start_ms=cursor, end_ms=intermission_end))
    cursor = _append_pass(
        cues,
        start_ms=intermission_end,
        book=book,
        audio=audio_builds["readalong"],
        pass_name="readalong",
        profile=profile,
    )
    credit_end = cursor + _milliseconds(profile.credit_seconds)
    cues.append(TimelineCue(kind="credit", start_ms=cursor, end_ms=credit_end))
    return Timeline(book_id=book.id, cues=tuple(cues), duration_ms=credit_end)
