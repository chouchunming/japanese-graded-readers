from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from jgr import media_config
from jgr.nemo import NemoSpeaker, NemoStyle

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_committed_voice_cast_locks_the_user_selected_cards() -> None:
    loader = getattr(media_config, "load_voice_cast", None)
    assert loader is not None, "voice cast loader has not been implemented"

    cast = loader(PROJECT_ROOT / "config" / "voice-cast.yaml")

    assert cast.selection_status == "locked"
    assert cast.engine.version == "0.26.0"
    assert cast.engine.image_digest == media_config.PINNED_NEMO_IMAGE_DIGEST
    assert {
        role: (assignment.audition_card, assignment.display_name, assignment.style_id)
        for role, assignment in cast.roles.items()
    } == {
        "narrator": (10, "女声4", 10003),
        "mina": (1, "女声1", 10005),
        "yuki": (7, "女声3", 10004),
        "ken": (23, "男声2", 10000),
        "mugi": (13, "女声5", 10008),
    }
    assert [voice.audition_card for voice in cast.fallback_voices.female] == [13, 16]
    assert [voice.audition_card for voice in cast.fallback_voices.male] == [26]
    assignment_cards = [voice.audition_card for voice in cast.all_assignments()]
    assert assignment_cards == [10, 1, 7, 23, 13, 16, 26]
    assert len(assignment_cards) == len(set(assignment_cards))


def test_voice_cast_uses_semantic_story_and_vocabulary_purposes() -> None:
    cast = media_config.load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")

    assert cast.passes.guided_story.speed_scale == 0.88
    assert cast.passes.listening_story.speed_scale == 0.96
    assert cast.passes.vocabulary.speed_scale == 0.88


def test_additional_voice_role_must_reuse_an_approved_fallback() -> None:
    raw = yaml.safe_load((PROJECT_ROOT / "config" / "voice-cast.yaml").read_text())
    raw["roles"]["mugi"] = {
        "audition_card": 99,
        "display_name": "未承認",
        "speaker_uuid": "unapproved-speaker",
        "style_id": 10999,
    }

    with pytest.raises(ValueError, match="must reuse an approved fallback voice"):
        media_config.VoiceCast.model_validate(raw)


def test_voice_cast_rejects_conflicting_assignment_for_the_same_card() -> None:
    raw = yaml.safe_load((PROJECT_ROOT / "config" / "voice-cast.yaml").read_text())
    raw["roles"]["ken"]["audition_card"] = 10

    with pytest.raises(ValueError, match="audition cards must not conflict"):
        media_config.VoiceCast.model_validate(raw)


def test_voice_cast_validation_rejects_a_missing_live_style() -> None:
    validate = getattr(media_config, "validate_voice_cast_against_engine", None)
    assert validate is not None, "live voice cast validation has not been implemented"
    cast = media_config.load_voice_cast(PROJECT_ROOT / "config" / "voice-cast.yaml")
    speakers = tuple(
        NemoSpeaker(
            name=assignment.display_name,
            speaker_uuid=assignment.speaker_uuid,
            styles=(NemoStyle(name="ノーマル", id=assignment.style_id),),
        )
        for assignment in cast.all_assignments()
    )
    missing_style = speakers[0].model_copy(update={"styles": ()})

    with pytest.raises(ValueError, match=f"Missing Nemo style {cast.roles['narrator'].style_id}"):
        validate(
            cast,
            engine_version=cast.engine.version,
            speakers=(missing_style, *speakers[1:]),
        )
