from __future__ import annotations

import errno
import fcntl
import hashlib
import os
import secrets
import stat
from contextlib import ExitStack
from dataclasses import dataclass
from pathlib import Path, PurePosixPath
from typing import Literal, NoReturn

import yaml

from jgr.manifest import ArtifactCollisionError
from jgr.models import AssetRef, BookSpec, BuildManifest, BuildState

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


@dataclass(frozen=True)
class _VerifiedSource:
    asset: AssetRef
    descriptor: int


@dataclass
class _StagingOwnership:
    transferred: bool = False


def _absolute_without_resolving(path: Path) -> Path:
    return Path(os.path.abspath(path))


def _directory_flags() -> int:
    return (
        os.O_RDONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_DIRECTORY", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )


def _regular_read_flags() -> int:
    return os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)


def _raise_anchored_path_error(error: OSError, *, label: str) -> None:
    if error.errno in {errno.ELOOP, errno.ENOTDIR}:
        raise ValueError(f"{label} is symlinked or changed during access") from error
    if error.errno == errno.ENOENT:
        raise ValueError(f"Missing {label}") from error
    raise error


def _open_directory_at(parent_descriptor: int, name: str, *, label: str) -> int:
    try:
        descriptor = os.open(
            name,
            _directory_flags(),
            dir_fd=parent_descriptor,
        )
    except OSError as error:
        _raise_anchored_path_error(error, label=label)
        raise AssertionError("unreachable")
    if not stat.S_ISDIR(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        raise ValueError(f"{label} must be a directory")
    return descriptor


def _open_absolute_directory(path: Path, *, label: str) -> tuple[Path, int]:
    absolute = _absolute_without_resolving(path)
    try:
        descriptor = os.open(absolute.anchor, _directory_flags())
    except OSError as error:
        _raise_anchored_path_error(error, label=label)
        raise AssertionError("unreachable")
    try:
        for index, part in enumerate(absolute.parts[1:], start=1):
            next_descriptor = _open_directory_at(
                descriptor,
                part,
                label=f"{label} component {'/'.join(absolute.parts[1 : index + 1])}",
            )
            os.close(descriptor)
            descriptor = next_descriptor
    except BaseException:
        os.close(descriptor)
        raise
    return absolute, descriptor


def _open_relative_directory(
    root_descriptor: int,
    parts: tuple[str, ...],
    *,
    label: str,
) -> int:
    descriptor = os.dup(root_descriptor)
    try:
        for index, part in enumerate(parts, start=1):
            next_descriptor = _open_directory_at(
                descriptor,
                part,
                label=f"{label} component {'/'.join(parts[:index])}",
            )
            os.close(descriptor)
            descriptor = next_descriptor
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _open_or_create_directory_at(
    parent_descriptor: int,
    name: str,
    *,
    label: str,
    mode: int = 0o755,
) -> int:
    try:
        return _open_directory_at(parent_descriptor, name, label=label)
    except ValueError as error:
        if not str(error).startswith("Missing "):
            raise
    try:
        os.mkdir(name, mode=mode, dir_fd=parent_descriptor)
    except FileExistsError:
        pass
    return _open_directory_at(parent_descriptor, name, label=label)


def _open_or_create_absolute_directory(path: Path, *, label: str) -> tuple[Path, int]:
    absolute = _absolute_without_resolving(path)
    descriptor = os.open(absolute.anchor, _directory_flags())
    try:
        for index, part in enumerate(absolute.parts[1:], start=1):
            next_descriptor = _open_or_create_directory_at(
                descriptor,
                part,
                label=f"{label} component {'/'.join(absolute.parts[1 : index + 1])}",
            )
            os.close(descriptor)
            descriptor = next_descriptor
    except BaseException:
        os.close(descriptor)
        raise
    return absolute, descriptor


def _open_or_create_relative_directory(
    root_descriptor: int,
    parts: tuple[str, ...],
    *,
    label: str,
) -> int:
    descriptor = os.dup(root_descriptor)
    try:
        for index, part in enumerate(parts, start=1):
            next_descriptor = _open_or_create_directory_at(
                descriptor,
                part,
                label=f"{label} component {'/'.join(parts[:index])}",
            )
            os.close(descriptor)
            descriptor = next_descriptor
    except BaseException:
        os.close(descriptor)
        raise
    return descriptor


def _open_relative_regular_file(
    root_descriptor: int,
    parts: tuple[str, ...],
    *,
    label: str,
) -> int:
    if not parts:
        raise ValueError(f"Missing {label}")
    parent_descriptor = _open_relative_directory(
        root_descriptor,
        parts[:-1],
        label=label,
    )
    try:
        try:
            descriptor = os.open(
                parts[-1],
                _regular_read_flags(),
                dir_fd=parent_descriptor,
            )
        except OSError as error:
            _raise_anchored_path_error(error, label=label)
            raise AssertionError("unreachable")
    finally:
        os.close(parent_descriptor)
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        raise ValueError(f"{label} must be a regular file")
    return descriptor


def _read_descriptor(descriptor: int) -> bytes:
    os.lseek(descriptor, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while chunk := os.read(descriptor, 1024 * 1024):
        chunks.append(chunk)
    os.lseek(descriptor, 0, os.SEEK_SET)
    return b"".join(chunks)


def _read_relative_file(
    root_descriptor: int,
    parts: tuple[str, ...],
    *,
    label: str,
) -> bytes:
    descriptor = _open_relative_regular_file(root_descriptor, parts, label=label)
    try:
        return _read_descriptor(descriptor)
    finally:
        os.close(descriptor)


def _decode_utf8(payload: bytes, *, label: str) -> str:
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{label} must be valid UTF-8") from error


def _load_book(payload: bytes) -> BookSpec:
    data = yaml.safe_load(_decode_utf8(payload, label="book specification"))
    if not isinstance(data, dict):
        raise ValueError("Expected a YAML mapping in book specification")  # noqa: TRY004
    return BookSpec.model_validate(data)


def _require_safe_component(value: str, *, label: str) -> None:
    if not value or value in {".", ".."} or "/" in value or "\\" in value:
        raise ValueError(f"{label} must be a single path component")


def _relative_uri_parts(asset: AssetRef) -> tuple[str, ...]:
    uri = asset.uri
    uri_path = PurePosixPath(uri)
    if not uri or "\\" in uri or uri_path.is_absolute() or ".." in uri_path.parts:
        raise ValueError(
            f"Artifact path for {asset.logical_name} must be relative and cannot traverse"
        )
    return uri_path.parts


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


def _sha256_descriptor(descriptor: int) -> str:
    digest = hashlib.sha256()
    os.lseek(descriptor, 0, os.SEEK_SET)
    while chunk := os.read(descriptor, 1024 * 1024):
        digest.update(chunk)
    os.lseek(descriptor, 0, os.SEEK_SET)
    return digest.hexdigest()


def _verify_source(asset: AssetRef, descriptor: int) -> None:
    actual_size = os.fstat(descriptor).st_size
    if actual_size != asset.size_bytes:
        raise ValueError(
            f"Manifest output {asset.logical_name} size drift: "
            f"expected {asset.size_bytes}, received {actual_size}"
        )
    if _sha256_descriptor(descriptor) != asset.sha256:
        raise ValueError(f"Manifest output {asset.logical_name} SHA-256 drift")


def _load_metadata(book_descriptor: int, *, artifact_version: str) -> tuple[bytes, bytes]:
    metadata_parts = ("youtube", artifact_version)
    title_bytes = _read_relative_file(
        book_descriptor,
        (*metadata_parts, "title.txt"),
        label="YouTube title",
    )
    description_bytes = _read_relative_file(
        book_descriptor,
        (*metadata_parts, "description.txt"),
        label="YouTube description",
    )
    title = _decode_utf8(title_bytes, label="YouTube title")
    description = _decode_utf8(description_bytes, label="YouTube description")
    if (
        not title_bytes.endswith(b"\n")
        or title_bytes.endswith(b"\n\n")
        or b"\r" in title_bytes
        or len(title.splitlines()) != 1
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


def _open_new_file(directory_descriptor: int, name: str) -> int:
    return os.open(
        name,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0),
        0o600,
        dir_fd=directory_descriptor,
    )


def _write_synced(directory_descriptor: int, name: str, payload: bytes) -> None:
    descriptor = _open_new_file(directory_descriptor, name)
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _copy_verified_source(
    source: _VerifiedSource,
    destination_descriptor: int,
    destination_name: str,
) -> None:
    source_stat = os.fstat(source.descriptor)
    destination = _open_new_file(destination_descriptor, destination_name)
    digest = hashlib.sha256()
    copied = 0
    try:
        os.lseek(source.descriptor, 0, os.SEEK_SET)
        while chunk := os.read(source.descriptor, 1024 * 1024):
            view = memoryview(chunk)
            while view:
                written = os.write(destination, view)
                view = view[written:]
            digest.update(chunk)
            copied += len(chunk)
        os.fsync(destination)
        final_stat = os.fstat(source.descriptor)
        os.lseek(source.descriptor, 0, os.SEEK_SET)
    finally:
        os.close(destination)
    if (
        source_stat.st_dev != final_stat.st_dev
        or source_stat.st_ino != final_stat.st_ino
        or source_stat.st_size != final_stat.st_size
        or copied != source.asset.size_bytes
    ):
        raise ValueError(f"Manifest output {source.asset.logical_name} size drift during copy")
    if digest.hexdigest() != source.asset.sha256:
        raise ValueError(f"Manifest output {source.asset.logical_name} SHA-256 drift during copy")


def _sha256_relative_file(directory_descriptor: int, name: str) -> str:
    descriptor = _open_relative_regular_file(
        directory_descriptor,
        (name,),
        label=f"staged payload {name}",
    )
    try:
        return _sha256_descriptor(descriptor)
    finally:
        os.close(descriptor)


def _files_equal(left_descriptor: int, right_descriptor: int) -> bool:
    if os.fstat(left_descriptor).st_size != os.fstat(right_descriptor).st_size:
        return False
    os.lseek(left_descriptor, 0, os.SEEK_SET)
    os.lseek(right_descriptor, 0, os.SEEK_SET)
    while True:
        left_chunk = os.read(left_descriptor, 1024 * 1024)
        right_chunk = os.read(right_descriptor, 1024 * 1024)
        if left_chunk != right_chunk:
            return False
        if not left_chunk:
            return True


def _raise_installed_collision(
    path: Path,
    detail: str,
    *,
    error: BaseException | None = None,
) -> NoReturn:
    collision = ArtifactCollisionError(f"YouTube bundle collision at {path}: {detail}")
    if error is not None:
        raise collision from error
    raise collision


def _same_entry(left: os.stat_result, right: os.stat_result) -> bool:
    return left.st_dev == right.st_dev and left.st_ino == right.st_ino


def _open_installed_bundle(
    parent_descriptor: int,
    name: str,
    *,
    installed_path: Path,
) -> int:
    try:
        entry_stat = os.stat(name, dir_fd=parent_descriptor, follow_symlinks=False)
    except OSError as error:
        _raise_installed_collision(installed_path, "destination changed", error=error)
    if not stat.S_ISDIR(entry_stat.st_mode):
        _raise_installed_collision(installed_path, "destination is not a directory")
    try:
        descriptor = os.open(name, _directory_flags(), dir_fd=parent_descriptor)
    except OSError as error:
        _raise_installed_collision(installed_path, "destination cannot be opened", error=error)
    try:
        opened_stat = os.fstat(descriptor)
    except OSError as error:
        os.close(descriptor)
        _raise_installed_collision(installed_path, "destination changed", error=error)
    if not stat.S_ISDIR(opened_stat.st_mode) or not _same_entry(entry_stat, opened_stat):
        os.close(descriptor)
        _raise_installed_collision(installed_path, "destination changed during access")
    return descriptor


def _open_installed_payload(
    installed_descriptor: int,
    name: str,
    *,
    installed_path: Path,
) -> int:
    payload_path = installed_path / name
    try:
        entry_stat = os.stat(name, dir_fd=installed_descriptor, follow_symlinks=False)
    except OSError as error:
        _raise_installed_collision(payload_path, "payload changed", error=error)
    if not stat.S_ISREG(entry_stat.st_mode):
        _raise_installed_collision(payload_path, "payload is not a regular file")
    flags = _regular_read_flags() | getattr(os, "O_NONBLOCK", 0)
    try:
        descriptor = os.open(name, flags, dir_fd=installed_descriptor)
    except OSError as error:
        _raise_installed_collision(payload_path, "payload cannot be opened", error=error)
    try:
        opened_stat = os.fstat(descriptor)
    except OSError as error:
        os.close(descriptor)
        _raise_installed_collision(payload_path, "payload changed", error=error)
    if not stat.S_ISREG(opened_stat.st_mode) or not _same_entry(entry_stat, opened_stat):
        os.close(descriptor)
        _raise_installed_collision(payload_path, "payload changed during access")
    return descriptor


def _require_identical_bundle(
    staged_descriptor: int,
    installed_descriptor: int,
    *,
    installed_path: Path,
    expected_names: tuple[str, ...],
) -> None:
    try:
        installed_names = set(os.listdir(installed_descriptor))
    except OSError as error:
        _raise_installed_collision(installed_path, "inventory cannot be read", error=error)
    if installed_names != set(expected_names):
        raise ArtifactCollisionError(
            f"YouTube bundle inventory collision at {installed_path}"
        )
    for name in expected_names:
        staged_file = _open_relative_regular_file(
            staged_descriptor,
            (name,),
            label=f"staged payload {name}",
        )
        try:
            installed_file = _open_installed_payload(
                installed_descriptor,
                name,
                installed_path=installed_path,
            )
            try:
                try:
                    identical = _files_equal(staged_file, installed_file)
                except OSError as error:
                    _raise_installed_collision(
                        installed_path / name,
                        "payload changed during comparison",
                        error=error,
                    )
                if not identical:
                    raise ArtifactCollisionError(
                        f"YouTube bundle byte collision at {installed_path / name}"
                    )
            finally:
                os.close(installed_file)
        finally:
            os.close(staged_file)


def _create_staging_directory(
    parent_descriptor: int,
    *,
    artifact_version: str,
) -> tuple[str, int]:
    for _ in range(100):
        name = f".{artifact_version}.{secrets.token_hex(8)}"
        try:
            os.mkdir(name, mode=0o700, dir_fd=parent_descriptor)
        except FileExistsError:
            continue
        return name, _open_directory_at(
            parent_descriptor,
            name,
            label="YouTube staging directory",
        )
    raise FileExistsError("Unable to allocate a private YouTube staging directory")


def _cleanup_staging(
    parent_descriptor: int,
    staging_descriptor: int,
    staging_name: str,
) -> None:
    for name in os.listdir(staging_descriptor):
        os.unlink(name, dir_fd=staging_descriptor)
    os.rmdir(staging_name, dir_fd=parent_descriptor)


def _entry_exists(directory_descriptor: int, name: str) -> bool:
    try:
        os.stat(name, dir_fd=directory_descriptor, follow_symlinks=False)
    except FileNotFoundError:
        return False
    return True


def _open_destination_lock(parent_descriptor: int, *, artifact_version: str) -> int:
    lock_name = f".youtube-bundle-{artifact_version}.lock"
    existing_flags = (
        os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    )
    create_flags = existing_flags | os.O_CREAT | os.O_EXCL
    while True:
        try:
            descriptor = os.open(
                lock_name,
                existing_flags,
                dir_fd=parent_descriptor,
            )
        except FileNotFoundError:
            try:
                descriptor = os.open(
                    lock_name,
                    create_flags,
                    0o600,
                    dir_fd=parent_descriptor,
                )
            except (FileExistsError, FileNotFoundError):
                continue
        break
    if not stat.S_ISREG(os.fstat(descriptor).st_mode):
        os.close(descriptor)
        raise ValueError("YouTube bundle destination lock must be a regular file")
    fcntl.flock(descriptor, fcntl.LOCK_EX)
    return descriptor


def _install_or_reuse(
    *,
    parent_descriptor: int,
    staging_descriptor: int,
    staging_name: str,
    destination_name: str,
    destination_path: Path,
    expected_names: tuple[str, ...],
    artifact_version: str,
    ownership: _StagingOwnership,
) -> bool:
    lock_descriptor = _open_destination_lock(
        parent_descriptor,
        artifact_version=artifact_version,
    )
    try:
        if _entry_exists(parent_descriptor, destination_name):
            installed_descriptor = _open_installed_bundle(
                parent_descriptor,
                destination_name,
                installed_path=destination_path,
            )
            try:
                _require_identical_bundle(
                    staging_descriptor,
                    installed_descriptor,
                    installed_path=destination_path,
                    expected_names=expected_names,
                )
            finally:
                os.close(installed_descriptor)
            return False
        try:
            os.rename(
                staging_name,
                destination_name,
                src_dir_fd=parent_descriptor,
                dst_dir_fd=parent_descriptor,
            )
            ownership.transferred = True
        except OSError:
            if not _entry_exists(parent_descriptor, destination_name):
                raise
            installed_descriptor = _open_installed_bundle(
                parent_descriptor,
                destination_name,
                installed_path=destination_path,
            )
            try:
                _require_identical_bundle(
                    staging_descriptor,
                    installed_descriptor,
                    installed_path=destination_path,
                    expected_names=expected_names,
                )
            finally:
                os.close(installed_descriptor)
            return False
        os.fsync(parent_descriptor)
        return True
    finally:
        fcntl.flock(lock_descriptor, fcntl.LOCK_UN)
        os.close(lock_descriptor)


def _book_relative_parts(book_dir: Path, project_root: Path) -> tuple[str, ...]:
    absolute_book = _absolute_without_resolving(
        project_root / book_dir if not book_dir.is_absolute() else book_dir
    )
    try:
        relative = absolute_book.relative_to(project_root)
    except ValueError as error:
        raise ValueError(f"book directory must resolve under {project_root}") from error
    if not relative.parts:
        raise ValueError("book directory must be below project root")
    return relative.parts


def build_youtube_bundle(
    *,
    book_dir: Path,
    project_root: Path,
    artifact_root: Path,
    output_root: Path,
    artifact_version: str,
    visibility: YouTubeVisibility,
) -> YouTubeBundleResult:
    if artifact_version not in {"v7", "v8", "v9"}:
        raise ValueError("YouTube bundles support only artifact versions v7, v8, and v9")
    if visibility not in {"public", "unlisted"}:
        raise ValueError("YouTube visibility must be public or unlisted")
    _require_safe_component(artifact_version, label="artifact version")

    with ExitStack() as stack:
        project_path, project_descriptor = _open_absolute_directory(
            project_root,
            label="project root",
        )
        stack.callback(os.close, project_descriptor)
        _, artifact_descriptor = _open_absolute_directory(
            artifact_root,
            label="artifact root",
        )
        stack.callback(os.close, artifact_descriptor)
        book_parts = _book_relative_parts(book_dir, project_path)
        book_descriptor = _open_relative_directory(
            project_descriptor,
            book_parts,
            label="book directory",
        )
        stack.callback(os.close, book_descriptor)

        book = _load_book(
            _read_relative_file(
                book_descriptor,
                ("book.yaml",),
                label="book specification",
            )
        )
        manifest = BuildManifest.model_validate_json(
            _read_relative_file(
                book_descriptor,
                (f"manifest-{artifact_version}.json",),
                label="build manifest",
            )
        )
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
        source_descriptors = {
            "final": artifact_descriptor,
            "thumbnail": artifact_descriptor,
            "subtitle-ja": project_descriptor,
            "subtitle-zh-TW": project_descriptor,
        }
        sources: dict[str, _VerifiedSource] = {}
        for logical_name in REQUIRED_OUTPUTS:
            asset = selected[logical_name]
            descriptor = _open_relative_regular_file(
                source_descriptors[logical_name],
                _relative_uri_parts(asset),
                label=f"manifest output {logical_name}",
            )
            stack.callback(os.close, descriptor)
            _verify_source(asset, descriptor)
            sources[logical_name] = _VerifiedSource(asset=asset, descriptor=descriptor)

        title_bytes, description_bytes = _load_metadata(
            book_descriptor,
            artifact_version=artifact_version,
        )
        destination_names = {
            "final": f"{book.id}-final-{artifact_version}.mp4",
            "thumbnail": f"{book.id}-thumbnail-{artifact_version}.jpg",
            "subtitle-ja": f"{book.id}-ja-{artifact_version}.srt",
            "subtitle-zh-TW": f"{book.id}-zh-TW-{artifact_version}.srt",
        }

        output_path, output_descriptor = _open_or_create_absolute_directory(
            output_root,
            label="output root",
        )
        stack.callback(os.close, output_descriptor)
        relative_parent = (book.batch, f"{book.id}-{book.slug}")
        output_parent_path = output_path.joinpath(*relative_parent)
        output_parent_descriptor = _open_or_create_relative_directory(
            output_descriptor,
            relative_parent,
            label="YouTube bundle destination",
        )
        stack.callback(os.close, output_parent_descriptor)
        bundle_dir = output_parent_path / artifact_version

        staging_name, staging_descriptor = _create_staging_directory(
            output_parent_descriptor,
            artifact_version=artifact_version,
        )
        ownership = _StagingOwnership()
        try:
            for logical_name in REQUIRED_OUTPUTS:
                _copy_verified_source(
                    sources[logical_name],
                    staging_descriptor,
                    destination_names[logical_name],
                )
            _write_synced(staging_descriptor, "title.txt", title_bytes)
            _write_synced(staging_descriptor, "description.txt", description_bytes)
            _write_synced(
                staging_descriptor,
                "upload-checklist.md",
                _checklist_bytes(
                    book_id=book.id,
                    artifact_version=artifact_version,
                    visibility=visibility,
                ),
            )
            payload_names = tuple(
                sorted((*destination_names.values(), "title.txt", "description.txt", "upload-checklist.md"))
            )
            checksums = "".join(
                f"{_sha256_relative_file(staging_descriptor, name)}  {name}\n"
                for name in payload_names
            ).encode("ascii")
            _write_synced(staging_descriptor, "checksums.sha256", checksums)
            expected_names = tuple(sorted((*payload_names, "checksums.sha256")))
            os.fsync(staging_descriptor)
            _install_or_reuse(
                parent_descriptor=output_parent_descriptor,
                staging_descriptor=staging_descriptor,
                staging_name=staging_name,
                destination_name=artifact_version,
                destination_path=bundle_dir,
                expected_names=expected_names,
                artifact_version=artifact_version,
                ownership=ownership,
            )
        finally:
            if not ownership.transferred:
                _cleanup_staging(
                    output_parent_descriptor,
                    staging_descriptor,
                    staging_name,
                )
            os.close(staging_descriptor)

    files = tuple(bundle_dir / name for name in expected_names)
    return YouTubeBundleResult(
        book_id=book.id,
        artifact_version=artifact_version,
        visibility=visibility,
        bundle_dir=bundle_dir,
        files=files,
    )
