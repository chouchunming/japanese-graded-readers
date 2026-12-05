from __future__ import annotations

import hashlib
import json
from typing import Any, cast

from jgr.models import BookSpec


def book_semantic_projection(book: BookSpec) -> dict[str, Any]:
    projection = book.model_dump(mode="json")
    projection.pop("schema_version")
    vocabulary = cast(list[dict[str, Any]], projection["vocabulary"])
    for item in vocabulary:
        item.pop("spans")
    scenes = cast(list[dict[str, Any]], projection["scenes"])
    for scene_value, scene in zip(scenes, book.scenes, strict=True):
        lines = cast(list[dict[str, Any]], scene_value["lines"])
        for line_value, line in zip(lines, scene.lines, strict=True):
            line_value["display_text"] = line.display_text
            line_value.pop("spans")
    return projection


def book_semantic_sha256(book: BookSpec) -> str:
    payload = json.dumps(
        book_semantic_projection(book),
        ensure_ascii=False,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()
