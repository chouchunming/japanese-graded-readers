from __future__ import annotations

import argparse
import json
import os
import tempfile
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from jgr.curriculum_models import DetailedBatch, MasterSegment
from jgr.models import BookSpec, BuildManifest, Catalog

SCHEMA_MODELS: tuple[tuple[str, type[BaseModel]], ...] = (
    ("book.schema.json", BookSpec),
    ("catalog.schema.json", Catalog),
    ("curriculum-batch.schema.json", DetailedBatch),
    ("curriculum-master.schema.json", MasterSegment),
    ("manifest.schema.json", BuildManifest),
)


def load_book(path: Path) -> BookSpec:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    data = yaml.load(path.read_text(encoding="utf-8"), Loader=loader)
    if not isinstance(data, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return BookSpec.model_validate(data)


def dump_stable_json(value: Any) -> str:
    if isinstance(value, BaseModel):
        value = value.model_dump(mode="json")
    return json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def dump_stable_json_bytes(value: Any) -> bytes:
    return dump_stable_json(value).encode("utf-8")


def write_stable_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rendered = dump_stable_json_bytes(value)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        temporary_path.replace(path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def _render_schema(model: type[BaseModel]) -> str:
    return dump_stable_json(model.model_json_schema())


def export_schemas(directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for filename, model in SCHEMA_MODELS:
        path = directory / filename
        write_stable_json(path, model.model_json_schema())
        written.append(path)
    return written


def check_schemas(directory: Path) -> bool:
    return all(
        (directory / filename).is_file()
        and (directory / filename).read_text(encoding="utf-8") == _render_schema(model)
        for filename, model in SCHEMA_MODELS
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Export or check the committed JSON schemas")
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--export-schemas", type=Path, metavar="DIRECTORY")
    action.add_argument("--check-schemas", type=Path, metavar="DIRECTORY")
    arguments = parser.parse_args()

    if arguments.export_schemas is not None:
        export_schemas(arguments.export_schemas)
        return 0
    return 0 if check_schemas(arguments.check_schemas) else 1


if __name__ == "__main__":
    raise SystemExit(main())
