from __future__ import annotations

import hashlib
import struct
from pathlib import Path

import yaml

from jgr.assets import png_dimensions, verify_reference_assets


def write_minimal_png(path: Path, width: int, height: int) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + struct.pack(">II", width, height)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def test_reference_asset_check_verifies_hash_dimensions_and_review_size(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    artifact_root = tmp_path / "artifacts"
    master = artifact_root / "images/references/mina.png"
    digest = write_minimal_png(master, 1536, 256)
    review = project_root / "docs/visual/references/mina.webp"
    review.parent.mkdir(parents=True)
    review.write_bytes(b"small review")
    config_dir = project_root / "config"
    config_dir.mkdir()
    (config_dir / "characters.yaml").write_text(
        yaml.safe_dump(
            {
                "characters": {
                    "mina": {
                        "master_uri": "images/references/mina.png",
                        "review_uri": "docs/visual/references/mina.webp",
                        "sha256": digest,
                        "dimensions": {"width": 1536, "height": 256},
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    (config_dir / "locations.yaml").write_text("locations: {}\n", encoding="utf-8")

    assert png_dimensions(master) == (1536, 256)
    assert verify_reference_assets(project_root, artifact_root) == ()


def test_reference_asset_check_reports_changed_hash(tmp_path: Path) -> None:
    project_root = tmp_path / "project"
    artifact_root = tmp_path / "artifacts"
    master = artifact_root / "images/references/locations.png"
    write_minimal_png(master, 100, 50)
    review = project_root / "docs/visual/references/locations.webp"
    review.parent.mkdir(parents=True)
    review.write_bytes(b"review")
    config_dir = project_root / "config"
    config_dir.mkdir()
    (config_dir / "characters.yaml").write_text("characters: {}\n", encoding="utf-8")
    (config_dir / "locations.yaml").write_text(
        yaml.safe_dump(
            {
                "master_uri": "images/references/locations.png",
                "review_uri": "docs/visual/references/locations.webp",
                "sha256": "0" * 64,
                "dimensions": {"width": 100, "height": 50},
                "locations": {},
            }
        ),
        encoding="utf-8",
    )

    assert verify_reference_assets(project_root, artifact_root) == (
        "locations: sha256 mismatch for images/references/locations.png",
    )
