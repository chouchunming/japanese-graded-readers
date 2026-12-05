from __future__ import annotations

import hashlib
import os
import stat
import tempfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal

from jgr.io import load_book
from jgr.manifest import ArtifactCollisionError, sha256_file
from jgr.models import AssetRef, BuildManifest, BuildState

YouTubeVisibility = Literal["public", "unlisted"]

REQUIRED_OUTPUTS = ("final", "thumbnail", "subtitle-ja", "subtitle-zh-TW")
FORBIDDEN_PUBLIC_MARKERS = (
    "SHA-256",
    "Upload source",
    "Publication state",
    "Post-upload",
    "studio.youtube.com",
    "manifest",
    "```",
)


@dataclass(frozen=True)
class YouTubeBundleResult:
    book_id: str
    artifact_version: str
    visibility: YouTubeVisibility
    bundle_dir: Path
    files: tuple[Path, ...]


def _absolute_without_resolving(path: Path) -> Path:
    return Path(os.path.abspath(path))


def _reject_symlink_components(path: Path) -> None:
    absolute = _absolute_without_resolving(path)
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current /= part
        try:
            mode = current.lstat().st_mode
        except FileNotFoundError:
            break
        if stat.S_ISLNK(mode):
            raise ValueError(f"Symlinked paths are not accepted: {current}")


def _resolve_directory(path: Path, *, label: str) -> Path:
    _reject_symlink_components(path)
    resolved = path.resolve(strict=True)
    if not resolved.is_dir():
        raise ValueError(f"{label} must be a directory: {path}")
    return resolved


def _require_contained(path: Path, *, root: Path, label: str) -> None:
    try:
        path.relative_to(root)
    except ValueError as error:
        raise ValueError(f"{label} must resolve under {root}") from error


def _resolve_regular_file(path: Path, *, root: Path, label: str) -> Path:
    _reject_symlink_components(path)
    try:
        resolved = path.resolve(strict=True)
    except FileNotFoundError as error:
        raise ValueError(f"Missing {label}: {path}") from error
    _require_contained(resolved, root=root, label=label)
    if not resolved.is_file() or not stat.S_ISREG(resolved.stat().st_mode):
        raise ValueError(f"{label} must be a regular file: {path}")
    return resolved


def _resolve_manifest_uri(*, root: Path, asset: AssetRef) -> Path:
    uri = asset.uri
    uri_path = PurePosixPath(uri)
    if not uri or "\\" in uri or uri_path.is_absolute() or ".." in uri_path.parts:
        raise ValueError(
            f"Artifact path for {asset.logical_name} must be relative and cannot traverse"
        )
    candidate = root.joinpath(*uri_path.parts)
    return _resolve_regular_file(
        candidate,
        root=root,
        label=f"manifest output {asset.logical_name}",
    )


def _require_safe_component(value: str, *, label: str) -> None:
    if not value or value in {".", ".."} or "/" in value or "\\" in value:
        raise ValueError(f"{label} must be a single path component")


def _load_required_outputs(manifest: BuildManifest) -> dict[str, AssetRef]:
    selected: dict[str, AssetRef] = {}
    for logical_name in REQUIRED_OUTPUTS:
        matches = [
            output for output in manifest.outputs if output.logical_name == logical_name
        ]
        if len(matches) != 1:
            raise ValueError(
                f"Manifest must contain exactly one {logical_name} output; found {len(matches)}"
            )
        selected[logical_name] = matches[0]
    return selected


def _verify_source(asset: AssetRef, path: Path) -> None:
    actual_size = path.stat().st_size
    if actual_size != asset.size_bytes:
        raise ValueError(
            f"Manifest output {asset.logical_name} size drift: "
            f"expected {asset.size_bytes}, received {actual_size}"
        )
    actual_sha256 = sha256_file(path)
    if actual_sha256 != asset.sha256:
        raise ValueError(f"Manifest output {asset.logical_name} SHA-256 drift")


def _read_utf8(path: Path, *, label: str) -> tuple[bytes, str]:
    payload = path.read_bytes()
    try:
        return payload, payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{label} must be valid UTF-8") from error


def _load_metadata(metadata_dir: Path, *, book_dir: Path) -> tuple[bytes, bytes]:
    title_path = _resolve_regular_file(
        metadata_dir / "title.txt",
        root=book_dir,
        label="YouTube title",
    )
    description_path = _resolve_regular_file(
        metadata_dir / "description.txt",
        root=book_dir,
        label="YouTube description",
    )
    title_bytes, title = _read_utf8(title_path, label="YouTube title")
    description_bytes, description = _read_utf8(
        description_path,
        label="YouTube description",
    )
    if (
        not title_bytes.endswith(b"\n")
        or title_bytes.endswith(b"\n\n")
        or b"\r" in title_bytes
        or title.count("\n") != 1
        or not title.removesuffix("\n").strip()
    ):
        raise ValueError("YouTube title must be one nonblank line ending in one newline")
    if (
        not description_bytes.endswith(b"\n")
        or description_bytes.endswith(b"\n\n")
        or b"\r" in description_bytes
        or not description.strip()
    ):
        raise ValueError("YouTube description must be nonblank and end in one newline")
    forbidden = next(
        (marker for marker in FORBIDDEN_PUBLIC_MARKERS if marker in description),
        None,
    )
    if forbidden is not None:
        raise ValueError(f"YouTube description contains internal marker: {forbidden}")
    return title_bytes, description_bytes


def _checklist_bytes(
    *,
    book_id: str,
    artifact_version: str,
    visibility: YouTubeVisibility,
) -> bytes:
    content = f"""# YouTube upload checklist

## Upload settings

- [ ] Visibility: {visibility}
- [ ] Category: Education
- [ ] Audience: Not made for kids
- [ ] Thumbnail: {book_id}-thumbnail-{artifact_version}.jpg
- [ ] Japanese captions: {book_id}-ja-{artifact_version}.srt
- [ ] Traditional Chinese captions: {book_id}-zh-TW-{artifact_version}.srt

## Post-upload read-back

- [ ] Verify channel
- [ ] Verify title
- [ ] Verify description
- [ ] Verify caption languages
- [ ] Verify thumbnail
- [ ] Verify visibility
"""
    return content.encode("utf-8")


def _write_synced(path: Path, payload: bytes) -> None:
    with path.open("xb") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())


def _copy_verified_source(source: Path, destination: Path, asset: AssetRef) -> None:
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    source_fd = os.open(source, flags)
    digest = hashlib.sha256()
    copied = 0
    try:
        source_stat = os.fstat(source_fd)
        if not stat.S_ISREG(source_stat.st_mode):
            raise ValueError(f"Manifest output {asset.logical_name} is not a regular file")
        with (
            os.fdopen(source_fd, "rb", closefd=False) as source_handle,
            destination.open("xb") as destination_handle,
        ):
            for chunk in iter(lambda: source_handle.read(1024 * 1024), b""):
                destination_handle.write(chunk)
                digest.update(chunk)
                copied += len(chunk)
            destination_handle.flush()
            os.fsync(destination_handle.fileno())
        final_stat = os.fstat(source_fd)
    finally:
        os.close(source_fd)
    if (
        source_stat.st_dev != final_stat.st_dev
        or source_stat.st_ino != final_stat.st_ino
        or source_stat.st_size != final_stat.st_size
        or copied != asset.size_bytes
    ):
        raise ValueError(f"Manifest output {asset.logical_name} size drift during copy")
    if digest.hexdigest() != asset.sha256:
        raise ValueError(f"Manifest output {asset.logical_name} SHA-256 drift during copy")


def _fsync_directory(path: Path) -> None:
    descriptor = os.open(path, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _files_equal(left: Path, right: Path) -> bool:
    if left.stat().st_size != right.stat().st_size:
        return False
    with left.open("rb") as left_handle, right.open("rb") as right_handle:
        while True:
            left_chunk = left_handle.read(1024 * 1024)
            right_chunk = right_handle.read(1024 * 1024)
            if left_chunk != right_chunk:
                return False
            if not left_chunk:
                return True


def _require_identical_bundle(staged: Path, installed: Path) -> None:
    if installed.is_symlink() or not installed.is_dir():
        raise ArtifactCollisionError(f"YouTube bundle collision at {installed}")
    expected_names = {path.name for path in staged.iterdir()}
    installed_names = {path.name for path in installed.iterdir()}
    if installed_names != expected_names:
        raise ArtifactCollisionError(
            f"YouTube bundle inventory collision at {installed}"
        )
    for name in sorted(expected_names):
        staged_path = staged / name
        installed_path = installed / name
        if installed_path.is_symlink() or not installed_path.is_file():
            raise ArtifactCollisionError(f"YouTube bundle collision at {installed_path}")
        if not _files_equal(staged_path, installed_path):
            raise ArtifactCollisionError(f"YouTube bundle byte collision at {installed_path}")


def _prepare_output_parent(output_root: Path, relative_parent: Path) -> Path:
    _reject_symlink_components(output_root)
    resolved_output_root = output_root.resolve(strict=False)
    resolved_output_root.mkdir(parents=True, exist_ok=True)
    _reject_symlink_components(resolved_output_root)
    parent = resolved_output_root / relative_parent
    parent.mkdir(parents=True, exist_ok=True)
    _reject_symlink_components(parent)
    resolved_parent = parent.resolve(strict=True)
    _require_contained(
        resolved_parent,
        root=resolved_output_root,
        label="YouTube bundle destination",
    )
    return resolved_parent


def build_youtube_bundle(
    *,
    book_dir: Path,
    project_root: Path,
    artifact_root: Path,
    output_root: Path,
    artifact_version: str,
    visibility: YouTubeVisibility,
) -> YouTubeBundleResult:
    if artifact_version not in {"v7", "v8"}:
        raise ValueError("YouTube bundles support only artifact versions v7 and v8")
    if visibility not in {"public", "unlisted"}:
        raise ValueError("YouTube visibility must be public or unlisted")
    _require_safe_component(artifact_version, label="artifact version")

    project_root = _resolve_directory(project_root, label="project root")
    artifact_root = _resolve_directory(artifact_root, label="artifact root")
    if not book_dir.is_absolute():
        book_dir = project_root / book_dir
    book_dir = _resolve_directory(book_dir, label="book directory")
    _require_contained(book_dir, root=project_root, label="book directory")

    book_path = _resolve_regular_file(
        book_dir / "book.yaml",
        root=book_dir,
        label="book specification",
    )
    manifest_path = _resolve_regular_file(
        book_dir / f"manifest-{artifact_version}.json",
        root=book_dir,
        label="build manifest",
    )
    book = load_book(book_path)
    manifest = BuildManifest.model_validate_json(manifest_path.read_text(encoding="utf-8"))
    if manifest.book_id != book.id:
        raise ValueError(
            f"Manifest book ID {manifest.book_id} does not match book ID {book.id}"
        )
    if manifest.artifact_version != artifact_version:
        raise ValueError(
            f"Manifest artifact version {manifest.artifact_version} does not match "
            f"requested version {artifact_version}"
        )
    if manifest.state is not BuildState.FINAL_QC_PASSED:
        raise ValueError("Manifest state must be final_qc_passed")

    for value, label in (
        (book.batch, "book batch"),
        (book.id, "book ID"),
        (book.slug, "book slug"),
    ):
        _require_safe_component(value, label=label)

    selected = _load_required_outputs(manifest)
    source_roots = {
        "final": artifact_root,
        "thumbnail": artifact_root,
        "subtitle-ja": project_root,
        "subtitle-zh-TW": project_root,
    }
    sources = {
        logical_name: _resolve_manifest_uri(
            root=source_roots[logical_name],
            asset=selected[logical_name],
        )
        for logical_name in REQUIRED_OUTPUTS
    }
    for logical_name in REQUIRED_OUTPUTS:
        _verify_source(selected[logical_name], sources[logical_name])

    title_bytes, description_bytes = _load_metadata(
        book_dir / "youtube" / artifact_version,
        book_dir=book_dir,
    )
    destination_names = {
        "final": f"{book.id}-final-{artifact_version}.mp4",
        "thumbnail": f"{book.id}-thumbnail-{artifact_version}.jpg",
        "subtitle-ja": f"{book.id}-ja-{artifact_version}.srt",
        "subtitle-zh-TW": f"{book.id}-zh-TW-{artifact_version}.srt",
    }
    relative_parent = Path(book.batch) / f"{book.id}-{book.slug}"
    output_parent = _prepare_output_parent(output_root, relative_parent)
    bundle_dir = output_parent / artifact_version

    staging_path = Path(tempfile.mkdtemp(prefix=f".{artifact_version}.", dir=output_parent))
    installed = False
    try:
        for logical_name in REQUIRED_OUTPUTS:
            _copy_verified_source(
                sources[logical_name],
                staging_path / destination_names[logical_name],
                selected[logical_name],
            )
        _write_synced(staging_path / "title.txt", title_bytes)
        _write_synced(staging_path / "description.txt", description_bytes)
        _write_synced(
            staging_path / "upload-checklist.md",
            _checklist_bytes(
                book_id=book.id,
                artifact_version=artifact_version,
                visibility=visibility,
            ),
        )
        payload_names = sorted(path.name for path in staging_path.iterdir())
        checksums = "".join(
            f"{sha256_file(staging_path / name)}  {name}\n" for name in payload_names
        ).encode("ascii")
        _write_synced(staging_path / "checksums.sha256", checksums)
        _fsync_directory(staging_path)

        if os.path.lexists(bundle_dir):
            _require_identical_bundle(staging_path, bundle_dir)
        else:
            try:
                staging_path.rename(bundle_dir)
                installed = True
                _fsync_directory(output_parent)
            except FileExistsError:
                _require_identical_bundle(staging_path, bundle_dir)
    finally:
        if not installed and staging_path.exists():
            for path in staging_path.iterdir():
                path.unlink()
            staging_path.rmdir()

    files = tuple(sorted(bundle_dir.iterdir(), key=lambda path: path.name))
    return YouTubeBundleResult(
        book_id=book.id,
        artifact_version=artifact_version,
        visibility=visibility,
        bundle_dir=bundle_dir,
        files=files,
    )
