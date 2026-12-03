from __future__ import annotations

from pathlib import Path

import pytest

from jgr.manifest import (
    ArtifactCollisionError,
    InvalidStateTransitionError,
    advance_manifest,
    invalidate_from,
    register_artifact,
    sha256_file,
)
from jgr.models import BuildManifest, BuildState, TransitionEvidence


def evidence(*inputs: str) -> TransitionEvidence:
    return TransitionEvidence(
        tool_version="jgr 0.1.0",
        input_sha256={name: "a" * 64 for name in inputs},
        outputs=(),
        qa_report="qa/report.json",
    )


def test_sha256_file_uses_file_bytes(tmp_path: Path) -> None:
    path = tmp_path / "asset.bin"
    path.write_bytes(b"abc")

    assert sha256_file(path) == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


def test_manifest_accepts_only_the_next_state() -> None:
    manifest = BuildManifest(book_id="0001")

    advanced = advance_manifest(manifest, BuildState.CONTENT_VALIDATED, evidence("book.yaml"))

    assert advanced.state is BuildState.CONTENT_VALIDATED
    assert advanced.history[0].from_state is BuildState.DRAFT
    assert advanced.history[0].to_state is BuildState.CONTENT_VALIDATED
    assert advanced.history[0].timestamp_utc.utcoffset() is not None

    with pytest.raises(InvalidStateTransitionError, match="next state"):
        advance_manifest(manifest, BuildState.ASSETS_READY, evidence("book.yaml"))
    with pytest.raises(InvalidStateTransitionError, match="next state"):
        advance_manifest(advanced, BuildState.DRAFT, evidence("book.yaml"))


def test_changed_canonical_input_invalidates_all_downstream_evidence() -> None:
    manifest = BuildManifest(book_id="0001")
    manifest = advance_manifest(manifest, BuildState.CONTENT_VALIDATED, evidence("book.yaml"))
    manifest = advance_manifest(
        manifest,
        BuildState.STORYBOARD_READY,
        evidence("book.yaml", "script.ja.md"),
    )

    invalidated = invalidate_from(manifest, {"book.yaml"})

    assert invalidated.state is BuildState.DRAFT
    assert invalidated.history == ()


def test_same_hash_artifact_reuses_registration(tmp_path: Path) -> None:
    path = tmp_path / "scene.webp"
    path.write_bytes(b"same")

    assets = register_artifact(
        (), logical_name="s01-image", external_relative_uri="images/s01.webp", path=path
    )
    reused = register_artifact(
        assets, logical_name="s01-image", external_relative_uri="images/s01.webp", path=path
    )

    assert reused == assets


def test_different_hash_artifact_never_overwrites_registration(tmp_path: Path) -> None:
    first = tmp_path / "first.webp"
    second = tmp_path / "second.webp"
    first.write_bytes(b"first")
    second.write_bytes(b"second")
    assets = register_artifact(
        (), logical_name="s01-image", external_relative_uri="images/s01.webp", path=first
    )

    with pytest.raises(ArtifactCollisionError, match="different SHA-256"):
        register_artifact(
            assets,
            logical_name="s01-image",
            external_relative_uri="images/s01.webp",
            path=second,
        )
