from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, replace
from typing import Literal

from jgr.audio import (
    AudioBuild,
    MediaArtifactVersion,
    StoryPassName,
    VocabularyAudioBuild,
    required_book_schema,
)
from jgr.media_config import VideoProfile
from jgr.models import BookSpec

CueKind = Literal[
    "cover",
    "guided_story_line",
    "listening_transition",
    "listening_story_line",
    "vocabulary_intro",
    "vocabulary_prompt",
    "vocabulary_reveal",
    "credit",
]
LegacyCueKind = Literal["line"]


@dataclass(frozen=True)
class TimelineCue:
    kind: CueKind | LegacyCueKind
    start_ms: int
    end_ms: int
    pass_name: StoryPassName | None = None
    scene_id: str | None = None
    line_id: str | None = None
    image: str | None = None
    display_text: str | None = None
    translation_zh_tw: str | None = None
    romaji: str | None = None
    reading: str | None = None
    vocabulary_index: int | None = None
    lemma: str | None = None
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
    def story_cues(self) -> tuple[TimelineCue, ...]:
        return tuple(
            cue
            for cue in self.cues
            if cue.kind in {"guided_story_line", "listening_story_line"}
        )

    @property
    def audio_cues(self) -> tuple[TimelineCue, ...]:
        return tuple(cue for cue in self.cues if cue.audio_path is not None)

    @property
    def line_cues(self) -> tuple[TimelineCue, ...]:
        return tuple(
            cue
            for cue in self.cues
            if cue.kind in {"line", "guided_story_line", "listening_story_line"}
        )

    def subtitle_cues(self, language: Literal["ja", "zh-TW"]) -> tuple[TimelineCue, ...]:
        if language == "ja":
            included = {
                "line",
                "guided_story_line",
                "listening_story_line",
                "vocabulary_intro",
                "vocabulary_prompt",
                "vocabulary_reveal",
            }
        elif language == "zh-TW":
            included = {
                "line",
                "guided_story_line",
                "listening_story_line",
                "vocabulary_reveal",
            }
        else:
            raise ValueError(f"Unsupported subtitle language: {language}")
        return tuple(cue for cue in self.cues if cue.kind in included)


def _milliseconds(seconds: float) -> int:
    return round(seconds * 1000)


def _append_story_pass(
    cues: list[TimelineCue],
    *,
    start_ms: int,
    book: BookSpec,
    audio: AudioBuild,
    pass_name: StoryPassName,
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
    picture_first = book.level.casefold() == "start"
    if picture_first:
        scene_min_ms = 7200
    kind: CueKind = (
        "guided_story_line" if pass_name == "guided_story" else "listening_story_line"
    )
    cursor = start_ms

    for scene in book.scenes:
        scene_start = cursor
        scene_cues: list[TimelineCue] = []
        for line_index, line in enumerate(scene.lines):
            audio_line = audio_by_id[line.id]
            audio_duration_ms = _milliseconds(audio_line.duration_seconds)
            audio_start = cursor + (1500 if picture_first and line_index == 0 else lead_ms)
            audio_end = audio_start + audio_duration_ms
            end = audio_end + tail_ms
            scene_cues.append(
                TimelineCue(
                    kind=kind,
                    pass_name=pass_name,
                    scene_id=scene.id,
                    line_id=line.id,
                    image=scene.image,
                    display_text=line.display_text,
                    translation_zh_tw=line.translation_zh_tw,
                    romaji=line.romaji,
                    audio_path=str(audio_line.path),
                    start_ms=cursor,
                    audio_start_ms=audio_start,
                    audio_end_ms=audio_end,
                    end_ms=end,
                    active_line_id=line.id if pass_name == "guided_story" else None,
                )
            )
            cursor = end
        scene_duration = cursor - scene_start
        if scene_duration < scene_min_ms:
            extension = scene_min_ms - scene_duration
            scene_cues[-1] = replace(scene_cues[-1], end_ms=scene_cues[-1].end_ms + extension)
            cursor += extension
        cues.extend(scene_cues)
    return cursor


def _append_vocabulary(
    cues: list[TimelineCue],
    *,
    start_ms: int,
    book: BookSpec,
    audio: VocabularyAudioBuild,
    profile: VideoProfile,
) -> int:
    if audio.book_id != book.id:
        raise ValueError(f"Vocabulary audio build does not match {book.id}")
    expected_item_ids = [f"v{index:02}" for index in range(1, len(book.vocabulary) + 1)]
    actual_item_ids = [item.item_id for item in audio.items]
    if audio.intro.item_id != "intro" or actual_item_ids != expected_item_ids:
        raise ValueError("Vocabulary audio order mismatch")

    lead_ms = _milliseconds(profile.vocabulary_audio_lead_seconds)
    intro_end = start_ms + _milliseconds(profile.vocabulary_intro_seconds)
    intro_audio_start = start_ms + lead_ms
    intro_audio_end = intro_audio_start + _milliseconds(audio.intro.duration_seconds)
    if intro_audio_end > intro_end:
        raise ValueError("Vocabulary intro audio cannot fit inside vocabulary intro card")
    cues.append(
        TimelineCue(
            kind="vocabulary_intro",
            start_ms=start_ms,
            end_ms=intro_end,
            display_text="ことば",
            romaji="kotoba",
            audio_path=str(audio.intro.path),
            audio_start_ms=intro_audio_start,
            audio_end_ms=intro_audio_end,
        )
    )
    cursor = intro_end
    card_duration_ms = _milliseconds(profile.vocabulary_card_seconds)
    answer_delay_ms = _milliseconds(profile.vocabulary_answer_delay_seconds)
    scenes_by_id = {scene.id: scene for scene in book.scenes}

    for index, (vocabulary, vocabulary_audio) in enumerate(
        zip(book.vocabulary, audio.items, strict=True), start=1
    ):
        card_end = cursor + card_duration_ms
        prompt_audio_start = cursor + lead_ms
        prompt_audio_end = prompt_audio_start + _milliseconds(vocabulary_audio.duration_seconds)
        reveal_start = prompt_audio_end + answer_delay_ms
        reveal_audio_start = reveal_start + lead_ms
        reveal_audio_end = reveal_audio_start + _milliseconds(vocabulary_audio.duration_seconds)
        if reveal_audio_end > card_end:
            raise ValueError(f"Vocabulary audio {vocabulary_audio.item_id} cannot fit inside vocabulary card")
        cues.append(
            TimelineCue(
                kind="vocabulary_prompt",
                start_ms=cursor,
                end_ms=reveal_start,
                scene_id=vocabulary.scene_id,
                image=scenes_by_id[vocabulary.scene_id].image,
                display_text=vocabulary.surface,
                romaji=vocabulary.romaji,
                reading=vocabulary.reading,
                vocabulary_index=index,
                lemma=vocabulary.lemma,
                audio_path=str(vocabulary_audio.path),
                audio_start_ms=prompt_audio_start,
                audio_end_ms=prompt_audio_end,
            )
        )
        cues.append(
            TimelineCue(
                kind="vocabulary_reveal",
                start_ms=reveal_start,
                end_ms=card_end,
                scene_id=vocabulary.scene_id,
                image=scenes_by_id[vocabulary.scene_id].image,
                display_text=vocabulary.surface,
                translation_zh_tw=vocabulary.translation_zh_tw,
                romaji=vocabulary.romaji,
                reading=vocabulary.reading,
                vocabulary_index=index,
                lemma=vocabulary.lemma,
                audio_path=str(vocabulary_audio.path),
                audio_start_ms=reveal_audio_start,
                audio_end_ms=reveal_audio_end,
            )
        )
        cursor = card_end
    return cursor


def build_timeline(
    book: BookSpec,
    story_audio: Mapping[str, AudioBuild],
    vocabulary_audio: VocabularyAudioBuild,
    profile: VideoProfile,
    *,
    artifact_version: MediaArtifactVersion = "v4",
) -> Timeline:
    required_schema = required_book_schema(artifact_version)
    if book.schema_version != required_schema:
        raise ValueError(
            f"Semantic {artifact_version} timeline requires a schema-{required_schema} book"
        )
    if set(story_audio) != {"guided_story", "listening_story"}:
        raise ValueError("Timeline requires guided_story and listening_story audio builds")

    cover_end = _milliseconds(profile.cover_seconds)
    cues = [TimelineCue(kind="cover", start_ms=0, end_ms=cover_end)]
    cursor = _append_story_pass(
        cues,
        start_ms=cover_end,
        book=book,
        audio=story_audio["guided_story"],
        pass_name="guided_story",
        profile=profile,
    )
    transition_end = cursor + _milliseconds(profile.intermission_seconds)
    cues.append(TimelineCue(kind="listening_transition", start_ms=cursor, end_ms=transition_end))
    cursor = _append_story_pass(
        cues,
        start_ms=transition_end,
        book=book,
        audio=story_audio["listening_story"],
        pass_name="listening_story",
        profile=profile,
    )
    cursor = _append_vocabulary(
        cues,
        start_ms=cursor,
        book=book,
        audio=vocabulary_audio,
        profile=profile,
    )
    credit_end = cursor + _milliseconds(profile.credit_seconds)
    cues.append(TimelineCue(kind="credit", start_ms=cursor, end_ms=credit_end))
    return Timeline(book_id=book.id, cues=tuple(cues), duration_ms=credit_end)
