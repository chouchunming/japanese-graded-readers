from __future__ import annotations

import hashlib
import os
import tempfile
from datetime import UTC, datetime
from pathlib import Path, PurePosixPath

from jgr.io import dump_stable_json_bytes
from jgr.models import (
    AssetRef,
    BuildManifest,
    BuildState,
    StateTransition,
    TransitionEvidence,
)

VALID_NEXT_STATES = {
    BuildState.DRAFT: {BuildState.CONTENT_VALIDATED},
    BuildState.CONTENT_VALIDATED: {BuildState.STORYBOARD_READY},
    BuildState.STORYBOARD_READY: {BuildState.ASSETS_READY},
    BuildState.ASSETS_READY: {BuildState.AUDIO_QC_PASSED},
    BuildState.AUDIO_QC_PASSED: {BuildState.PREVIEW_RENDERED},
    BuildState.PREVIEW_RENDERED: {BuildState.FINAL_QC_PASSED},
    BuildState.FINAL_QC_PASSED: {BuildState.GITHUB_RECORDED},
    BuildState.GITHUB_RECORDED: {
        BuildState.YOUTUBE_UNLISTED,
        BuildState.YOUTUBE_PUBLIC,
    },
    BuildState.YOUTUBE_UNLISTED: set(),
    BuildState.YOUTUBE_PUBLIC: set(),
}


class InvalidStateTransitionError(ValueError):
    pass


class ArtifactCollisionError(ValueError):
    pass


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def install_new_manifest(candidate: BuildManifest, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    rendered = dump_stable_json_bytes(candidate)
    candidate_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            prefix=f".{destination.name}.",
            delete=False,
        ) as handle:
            candidate_path = Path(handle.name)
            handle.write(rendered)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(candidate_path, destination)
        except FileExistsError as error:
            if sha256_file(candidate_path) != sha256_file(destination):
                raise ArtifactCollisionError(
                    f"Manifest at {destination} has a different SHA-256"
                ) from error
    finally:
        if candidate_path is not None:
            candidate_path.unlink(missing_ok=True)


def advance_manifest(
    manifest: BuildManifest,
    target: BuildState,
    evidence: TransitionEvidence,
) -> BuildManifest:
    if target not in VALID_NEXT_STATES[manifest.state]:
        raise InvalidStateTransitionError(
            f"Target must be the next state after {manifest.state.value}: {target.value}"
        )
    transition = StateTransition(
        from_state=manifest.state,
        to_state=target,
        timestamp_utc=datetime.now(UTC),
        evidence=evidence,
    )
    return manifest.model_copy(
        update={
            "state": target,
            "input_sha256": dict(evidence.input_sha256),
            "outputs": evidence.outputs,
            "qa_report": evidence.qa_report,
            "history": (*manifest.history, transition),
        }
    )


def invalidate_from(manifest: BuildManifest, changed_inputs: set[str]) -> BuildManifest:
    invalidation_index = next(
        (
            index
            for index, transition in enumerate(manifest.history)
            if changed_inputs.intersection(transition.evidence.input_sha256)
        ),
        None,
    )
    if invalidation_index is None:
        return manifest

    invalidated_transition = manifest.history[invalidation_index]
    retained = manifest.history[:invalidation_index]
    if retained:
        current_evidence = retained[-1].evidence
        inputs = dict(current_evidence.input_sha256)
        outputs = current_evidence.outputs
        qa_report: str | None = current_evidence.qa_report
    else:
        inputs = {}
        outputs = ()
        qa_report = None
    return manifest.model_copy(
        update={
            "state": invalidated_transition.from_state,
            "input_sha256": inputs,
            "outputs": outputs,
            "qa_report": qa_report,
            "history": retained,
        }
    )


def register_artifact(
    assets: tuple[AssetRef, ...],
    *,
    logical_name: str,
    external_relative_uri: str,
    path: Path,
) -> tuple[AssetRef, ...]:
    uri_path = PurePosixPath(external_relative_uri)
    if uri_path.is_absolute() or ".." in uri_path.parts:
        raise ValueError("Artifact URI must be relative and cannot traverse parent directories")
    digest = sha256_file(path)
    for asset in assets:
        if asset.logical_name == logical_name and asset.uri == external_relative_uri:
            if asset.sha256 != digest:
                raise ArtifactCollisionError(
                    f"Artifact {logical_name} at {external_relative_uri} has a different SHA-256"
                )
            return assets
    registered = AssetRef(
        logical_name=logical_name,
        uri=external_relative_uri,
        sha256=digest,
        size_bytes=path.stat().st_size,
    )
    return (*assets, registered)
