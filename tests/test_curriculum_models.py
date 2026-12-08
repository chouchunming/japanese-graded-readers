from __future__ import annotations

from typing import Any

import pytest
from pydantic import ValidationError

from jgr.curriculum_models import DetailedBookPlan, MasterBookPlan
from jgr.io import SCHEMA_MODELS


def make_master_book(**overrides: Any) -> dict[str, Any]:
    book: dict[str, Any] = {
        "id": "0021",
        "internal_level": "0A",
        "batch": "0003",
        "title_ja_provisional": "あさの みず",
        "title_zh_gloss": "早晨的水",
        "situation_learning_focus": "起床後倒水，練習描述日常動作。",
        "primary_sentence_pattern": "みずを のみます。",
        "grammar_ids": ["masu-present"],
        "new_grammar_ids": ["masu-present"],
        "pattern_role": "new-pattern",
        "vocabulary_focus": ["朝", "水", "コップ", "飲みます"],
        "content_type": "practical-daily",
        "topic_tags": ["home", "morning"],
        "planned_characters": ["Mina"],
        "planned_locations": ["台所"],
        "series_relation": "Mina 的早晨",
        "planning_state": "curriculum-validated",
        "source_version": 1,
        "revision_reason": None,
    }
    book.update(overrides)
    return book


def make_scene_beats(count: int = 8) -> list[dict[str, str]]:
    return [
        {
            "scene_id": f"s{number:02d}",
            "beat_zh_tw": f"第 {number} 幕的具體行動。",
            "visual_anchor": f"畫面清楚顯示第 {number} 個物件。",
        }
        for number in range(1, count + 1)
    ]


def make_detailed_book(**overrides: Any) -> dict[str, Any]:
    book: dict[str, Any] = {
        "id": "0021",
        "summary_zh_tw": "Mina 起床後在台所倒水並喝水。",
        "scene_beats": make_scene_beats(),
        "primary_communicative_function": "描述早晨依序完成的動作。",
        "vocabulary_review": ["朝", "水", "コップ", "飲みます"],
        "known_words": ["朝", "水", "飲みます"],
        "lexical_exceptions": [],
        "new_grammar_ids": ["masu-present"],
        "reviewed_grammar_ids": ["desu-copula"],
        "planned_characters": ["Mina"],
        "planned_locations": ["台所"],
        "expected_character_min": 220,
        "expected_character_max": 280,
        "nearby_book_relation": "承接 0020 的飲品詞彙，但改為早晨獨處情境。",
        "risks": {
            "language": "區分 みず 與 おちゃ。",
            "pronunciation": "確認 みず 的高低音不作教學標記。",
            "image": "每幕固定同一只透明水杯。",
            "culture": "不把單一早餐習慣描述為所有日本家庭的習慣。",
        },
        "originality_note": "以起床後口渴為動機，不重複既有飲茶邀請故事。",
    }
    book.update(overrides)
    return book


@pytest.mark.parametrize("field", ["id", "source_version", "planning_state"])
def test_master_book_rejects_removed_schema_book_version_or_state_fields(field: str) -> None:
    damaged = make_master_book()
    damaged.pop(field)

    with pytest.raises(ValidationError):
        MasterBookPlan.model_validate(damaged)


def test_revision_reason_is_required_after_version_one() -> None:
    with pytest.raises(ValidationError, match="revision_reason"):
        MasterBookPlan.model_validate(
            make_master_book(source_version=2, revision_reason=None)
        )


@pytest.mark.parametrize(
    ("role", "new_grammar_ids"),
    [
        ("reinforcement", ["masu-present"]),
        ("cumulative", ["masu-present"]),
        ("new-pattern", []),
    ],
)
def test_pattern_role_and_new_grammar_must_agree(
    role: str,
    new_grammar_ids: list[str],
) -> None:
    with pytest.raises(ValidationError, match="new_grammar_ids"):
        MasterBookPlan.model_validate(
            make_master_book(pattern_role=role, new_grammar_ids=new_grammar_ids)
        )


def test_detailed_plan_requires_eight_scene_anchors() -> None:
    with pytest.raises(ValidationError):
        DetailedBookPlan.model_validate(make_detailed_book(scene_beats=make_scene_beats(7)))


def test_detailed_plan_requires_four_vocabulary_review_items() -> None:
    with pytest.raises(ValidationError):
        DetailedBookPlan.model_validate(make_detailed_book(vocabulary_review=["水"]))


def test_detailed_plan_rejects_unknown_exception_scene() -> None:
    with pytest.raises(ValidationError, match="supporting scene"):
        DetailedBookPlan.model_validate(
            make_detailed_book(
                lexical_exceptions=[
                    {
                        "lemma": "蛇口",
                        "reason": "台所動作需要",
                        "supporting_scene_ids": ["s09"],
                    }
                ]
            )
        )


def test_detailed_plan_rejects_reversed_character_range() -> None:
    with pytest.raises(ValidationError, match="character range"):
        DetailedBookPlan.model_validate(
            make_detailed_book(expected_character_min=300, expected_character_max=250)
        )


def test_curriculum_schemas_are_registered_for_drift_checks() -> None:
    schema_names = {name for name, _model in SCHEMA_MODELS}

    assert "curriculum-master.schema.json" in schema_names
    assert "curriculum-batch.schema.json" in schema_names
