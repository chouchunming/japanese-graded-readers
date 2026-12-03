from __future__ import annotations

import argparse
import struct
from pathlib import Path
from typing import Any

import yaml

from jgr.manifest import sha256_file

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_REVIEW_BYTES = 500_000


def png_dimensions(path: Path) -> tuple[int, int]:
    header = path.read_bytes()[:24]
    if len(header) < 24 or header[:8] != PNG_SIGNATURE or header[12:16] != b"IHDR":
        raise ValueError(f"Not a supported PNG reference: {path}")
    return struct.unpack(">II", header[16:24])


def _load_mapping(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a YAML mapping in {path}")  # noqa: TRY004
    return value


def _records(project_root: Path) -> list[tuple[str, dict[str, Any]]]:
    characters = _load_mapping(project_root / "config" / "characters.yaml").get("characters", {})
    locations = _load_mapping(project_root / "config" / "locations.yaml")
    records: list[tuple[str, dict[str, Any]]] = []
    if isinstance(characters, dict):
        records.extend(
            (str(name), value) for name, value in characters.items() if isinstance(value, dict)
        )
    if "master_uri" in locations:
        records.append(("locations", locations))
    return records


def verify_reference_assets(project_root: Path, artifact_root: Path) -> tuple[str, ...]:
    errors: list[str] = []
    registered_paths: dict[str, str] = {}
    for name, record in _records(project_root):
        master_uri = record.get("master_uri")
        review_uri = record.get("review_uri")
        expected_sha = record.get("sha256")
        dimensions = record.get("dimensions")
        if not all(isinstance(value, str) for value in (master_uri, review_uri, expected_sha)):
            errors.append(f"{name}: incomplete reference record")
            continue
        assert isinstance(master_uri, str)
        assert isinstance(review_uri, str)
        assert isinstance(expected_sha, str)
        previous_sha = registered_paths.get(master_uri)
        if previous_sha is not None and previous_sha != expected_sha:
            errors.append(f"{name}: conflicting hashes registered for {master_uri}")
            continue
        registered_paths[master_uri] = expected_sha

        master_path = artifact_root / master_uri
        review_path = project_root / review_uri
        if not master_path.is_file():
            errors.append(f"{name}: missing master {master_uri}")
            continue
        if sha256_file(master_path) != expected_sha:
            errors.append(f"{name}: sha256 mismatch for {master_uri}")
        if isinstance(dimensions, dict):
            expected_dimensions = (dimensions.get("width"), dimensions.get("height"))
            if png_dimensions(master_path) != expected_dimensions:
                errors.append(f"{name}: dimension mismatch for {master_uri}")
        else:
            errors.append(f"{name}: missing dimensions for {master_uri}")
        if not review_path.is_file():
            errors.append(f"{name}: missing review copy {review_uri}")
        elif review_path.stat().st_size >= MAX_REVIEW_BYTES:
            errors.append(f"{name}: review copy exceeds {MAX_REVIEW_BYTES} bytes")
    return tuple(sorted(errors))


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify immutable image reference masters")
    parser.add_argument("--project-root", required=True, type=Path)
    parser.add_argument("--artifact-root", required=True, type=Path)
    arguments = parser.parse_args()
    errors = verify_reference_assets(arguments.project_root, arguments.artifact_root)
    for error in errors:
        print(error)
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
