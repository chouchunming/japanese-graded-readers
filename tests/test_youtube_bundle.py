from __future__ import annotations

import os
import shutil
import threading
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import pytest
import yaml

from jgr.io import write_stable_json
from jgr.manifest import ArtifactCollisionError, sha256_file
from jgr.models import AssetRef, BuildManifest, BuildState
from jgr.youtube_bundle import YouTubeBundleResult, build_youtube_bundle

FIXTURE = Path(__file__).parent / "fixtures" / "minimal-book"
REQUIRED_LOGICAL_NAMES = ("final", "thumbnail", "subtitle-ja", "subtitle-zh-TW")
FORBIDDEN_PUBLIC_MARKERS = (
    "SHA-256",
    "Upload source",
    "Publication state",
    "Post-upload",
    "studio.youtube.com",
    "manifest",
    "```",
)


@dataclass
class BundleFixture:
    project_root: Path
    book_dir: Path
    artifact_root: Path
    output_root: Path
    manifest: BuildManifest
    artifact_version: str = "v8"

    @property
    def bundle_dir(self) -> Path:
        return self.output_root / f"batch-0001/0002-aoi-kasa/{self.artifact_version}"

    def write_manifest(self, manifest: BuildManifest | None = None) -> None:
        write_stable_json(
            self.book_dir / f"manifest-{self.artifact_version}.json",
            manifest or self.manifest,
        )

    def build(self) -> object:
        return build_youtube_bundle(
            book_dir=self.book_dir,
            project_root=self.project_root,
            artifact_root=self.artifact_root,
            output_root=self.output_root,
            artifact_version=self.artifact_version,
            visibility="public",
        )


def _asset(*, logical_name: str, uri: str, path: Path) -> AssetRef:
    return AssetRef(
        logical_name=logical_name,
        uri=uri,
        sha256=sha256_file(path),
        size_bytes=path.stat().st_size,
    )


def _make_fixture(tmp_path: Path, *, artifact_version: str = "v8") -> BundleFixture:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0002-aoi-kasa"
    book_dir.parent.mkdir(parents=True)
    shutil.copytree(FIXTURE, book_dir)
    book_data = yaml.safe_load((book_dir / "book.yaml").read_text(encoding="utf-8"))
    book_data.update({"id": "0002", "batch": "batch-0001", "slug": "aoi-kasa"})
    (book_dir / "book.yaml").write_text(
        yaml.safe_dump(book_data, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )

    artifact_root = tmp_path / "artifacts"
    source_payloads = {
        artifact_root
        / f"video/0002/0002-final-{artifact_version}.mp4": (
            f"final-video-{artifact_version}".encode()
        ),
        artifact_root / f"thumbnails/0002-{artifact_version}.jpg": (
            f"thumbnail-{artifact_version}".encode()
        ),
        book_dir / f"subtitles/{artifact_version}/ja.srt": (
            f"japanese-subtitles-{artifact_version}".encode()
        ),
        book_dir / f"subtitles/{artifact_version}/zh-TW.srt": (
            f"traditional-chinese-subtitles-{artifact_version}".encode()
        ),
    }
    for path, payload in source_payloads.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    metadata_dir = book_dir / "youtube" / artifact_version
    metadata_dir.mkdir(parents=True)
    (metadata_dir / "title.txt").write_text("日文分級讀本 0A #0002｜あおい かさ\n", encoding="utf-8")
    (metadata_dir / "description.txt").write_text(
        "這是可直接上傳的公開說明。\n\nPublic description.\n",
        encoding="utf-8",
    )

    outputs = (
        _asset(
            logical_name="final",
            uri=f"video/0002/0002-final-{artifact_version}.mp4",
            path=artifact_root / f"video/0002/0002-final-{artifact_version}.mp4",
        ),
        _asset(
            logical_name="thumbnail",
            uri=f"thumbnails/0002-{artifact_version}.jpg",
            path=artifact_root / f"thumbnails/0002-{artifact_version}.jpg",
        ),
        _asset(
            logical_name="subtitle-ja",
            uri=(
                "books/level-0a/batch-0001/0002-aoi-kasa/subtitles/"
                f"{artifact_version}/ja.srt"
            ),
            path=book_dir / f"subtitles/{artifact_version}/ja.srt",
        ),
        _asset(
            logical_name="subtitle-zh-TW",
            uri=(
                "books/level-0a/batch-0001/0002-aoi-kasa/subtitles/"
                f"{artifact_version}/zh-TW.srt"
            ),
            path=book_dir / f"subtitles/{artifact_version}/zh-TW.srt",
        ),
    )
    manifest = BuildManifest(
        schema_version=2,
        book_id="0002",
        artifact_version=artifact_version,
        state=BuildState.FINAL_QC_PASSED,
        outputs=outputs,
    )
    fixture = BundleFixture(
        project_root=project_root,
        book_dir=book_dir,
        artifact_root=artifact_root,
        output_root=project_root / "output/youtube",
        manifest=manifest,
        artifact_version=artifact_version,
    )
    fixture.write_manifest()
    return fixture


def test_build_youtube_bundle_creates_complete_centralized_inventory(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)

    result = fixture.build()

    assert result.book_id == "0002"
    assert result.artifact_version == "v8"
    assert result.visibility == "public"
    assert result.bundle_dir == fixture.bundle_dir
    assert {path.name for path in result.files} == {
        "0002-final-v8.mp4",
        "0002-thumbnail-v8.jpg",
        "0002-ja-v8.srt",
        "0002-zh-TW-v8.srt",
        "title.txt",
        "description.txt",
        "upload-checklist.md",
        "checksums.sha256",
    }
    checklist = (fixture.bundle_dir / "upload-checklist.md").read_text(encoding="utf-8")
    assert "Visibility: public" in checklist
    assert "Category: Education" in checklist
    assert "Not made for kids" in checklist
    assert "0002-thumbnail-v8.jpg" in checklist
    assert "0002-ja-v8.srt" in checklist
    assert "0002-zh-TW-v8.srt" in checklist
    for field in ("channel", "title", "description", "caption languages", "thumbnail", "visibility"):
        assert field in checklist


def test_build_youtube_bundle_creates_v9_inventory(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path, artifact_version="v9")

    result = fixture.build()

    assert result.artifact_version == "v9"
    assert result.bundle_dir == fixture.bundle_dir
    assert {path.name for path in result.files} == {
        "0002-final-v9.mp4",
        "0002-thumbnail-v9.jpg",
        "0002-ja-v9.srt",
        "0002-zh-TW-v9.srt",
        "title.txt",
        "description.txt",
        "upload-checklist.md",
        "checksums.sha256",
    }


@pytest.mark.parametrize("logical_name", REQUIRED_LOGICAL_NAMES)
def test_build_rejects_missing_required_manifest_output(
    tmp_path: Path,
    logical_name: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.write_manifest(
        fixture.manifest.model_copy(
            update={
                "outputs": tuple(
                    output
                    for output in fixture.manifest.outputs
                    if output.logical_name != logical_name
                )
            }
        )
    )

    with pytest.raises(ValueError, match=logical_name):
        fixture.build()

    assert not fixture.bundle_dir.exists()


@pytest.mark.parametrize("logical_name", REQUIRED_LOGICAL_NAMES)
def test_build_rejects_duplicate_required_manifest_output(
    tmp_path: Path,
    logical_name: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    duplicate = next(
        output for output in fixture.manifest.outputs if output.logical_name == logical_name
    )
    fixture.write_manifest(
        fixture.manifest.model_copy(update={"outputs": (*fixture.manifest.outputs, duplicate)})
    )

    with pytest.raises(ValueError, match=logical_name):
        fixture.build()

    assert not fixture.bundle_dir.exists()


def test_build_rejects_manifest_for_wrong_book(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.write_manifest(fixture.manifest.model_copy(update={"book_id": "9999"}))

    with pytest.raises(ValueError, match="book"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


def test_build_rejects_manifest_for_wrong_artifact_version(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.write_manifest(fixture.manifest.model_copy(update={"artifact_version": "v7"}))

    with pytest.raises(ValueError, match="version"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


def test_build_rejects_manifest_that_has_not_passed_final_qc(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.write_manifest(fixture.manifest.model_copy(update={"state": BuildState.PREVIEW_RENDERED}))

    with pytest.raises(ValueError, match="final_qc_passed"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


@pytest.mark.parametrize("drift", ["size", "hash"])
def test_build_rejects_manifest_source_drift(tmp_path: Path, drift: str) -> None:
    fixture = _make_fixture(tmp_path)
    final_path = fixture.artifact_root / "video/0002/0002-final-v8.mp4"
    if drift == "size":
        final_path.write_bytes(b"changed-size")
    else:
        final_path.write_bytes(b"other-video-v8")
        assert final_path.stat().st_size == next(
            output.size_bytes
            for output in fixture.manifest.outputs
            if output.logical_name == "final"
        )

    with pytest.raises(ValueError, match="(size|SHA-256)"):
        fixture.build()

    assert not fixture.bundle_dir.exists()
    assert not fixture.output_root.exists()


@pytest.mark.parametrize("uri", ["../escape.mp4", "/absolute/escape.mp4"])
def test_build_rejects_traversing_or_absolute_manifest_paths(tmp_path: Path, uri: str) -> None:
    fixture = _make_fixture(tmp_path)
    final = next(
        output for output in fixture.manifest.outputs if output.logical_name == "final"
    )
    changed = final.model_copy(update={"uri": uri})
    fixture.write_manifest(
        fixture.manifest.model_copy(
            update={
                "outputs": tuple(
                    changed if output.logical_name == "final" else output
                    for output in fixture.manifest.outputs
                )
            }
        )
    )

    with pytest.raises(ValueError, match="(relative|travers)"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


def test_build_rejects_symlinked_manifest_source(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    final_path = fixture.artifact_root / "video/0002/0002-final-v8.mp4"
    target_path = fixture.artifact_root / "actual-final.mp4"
    target_path.write_bytes(final_path.read_bytes())
    final_path.unlink()
    final_path.symlink_to(target_path)

    with pytest.raises(ValueError, match="symlink"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


@pytest.mark.parametrize(
    "title",
    [
        "\n",
        "first line\nsecond line\n",
        "no newline",
        "two\n\n",
        "first\u2028second\n",
        "first\x85second\n",
        "first\x0bsecond\n",
        "first\x0csecond\n",
        "first\r\n",
    ],
)
def test_build_rejects_blank_multiline_or_malformed_title(tmp_path: Path, title: str) -> None:
    fixture = _make_fixture(tmp_path)
    (fixture.book_dir / "youtube/v8/title.txt").write_text(title, encoding="utf-8")

    with pytest.raises(ValueError, match="title"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


@pytest.mark.parametrize("marker", FORBIDDEN_PUBLIC_MARKERS)
def test_build_rejects_internal_markers_in_public_description(
    tmp_path: Path,
    marker: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    (fixture.book_dir / "youtube/v8/description.txt").write_text(
        f"Public copy with internal marker: {marker}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="description"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


@pytest.mark.parametrize("description", ["\n", "missing final newline"])
def test_build_rejects_blank_or_unterminated_description(
    tmp_path: Path,
    description: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    (fixture.book_dir / "youtube/v8/description.txt").write_text(
        description,
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="description"):
        fixture.build()

    assert not fixture.bundle_dir.exists()


def test_build_reuses_an_identical_bundle_without_replacing_files(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    first = fixture.build()
    identities = {
        path.name: (path.stat().st_ino, path.stat().st_mtime_ns) for path in first.files
    }

    second = fixture.build()

    assert second == first
    assert {
        path.name: (path.stat().st_ino, path.stat().st_mtime_ns) for path in second.files
    } == identities


def test_build_rejects_existing_bundle_with_different_bytes(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    (fixture.bundle_dir / "title.txt").write_text("different\n", encoding="utf-8")

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    assert (fixture.bundle_dir / "title.txt").read_text(encoding="utf-8") == "different\n"
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_build_rejects_existing_bundle_with_extra_file(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    (fixture.bundle_dir / "extra.txt").write_text("unexpected\n", encoding="utf-8")

    with pytest.raises(ArtifactCollisionError, match="inventory"):
        fixture.build()

    assert (fixture.bundle_dir / "extra.txt").read_text(encoding="utf-8") == "unexpected\n"
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_parent_fsync_failure_after_rename_preserves_complete_bundle_for_retry(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    original_fsync = os.fsync
    failed = False

    def fail_parent_fsync_after_install(descriptor: int) -> None:
        nonlocal failed
        descriptor_stat = os.fstat(descriptor)
        if not failed and fixture.bundle_dir.is_dir():
            parent_stat = fixture.bundle_dir.parent.stat()
            if (
                descriptor_stat.st_dev == parent_stat.st_dev
                and descriptor_stat.st_ino == parent_stat.st_ino
            ):
                failed = True
                raise OSError("injected post-rename parent fsync failure")
        original_fsync(descriptor)

    monkeypatch.setattr(os, "fsync", fail_parent_fsync_after_install)

    with pytest.raises(OSError, match="injected post-rename parent fsync failure"):
        fixture.build()

    expected_names = {
        "0002-final-v8.mp4",
        "0002-thumbnail-v8.jpg",
        "0002-ja-v8.srt",
        "0002-zh-TW-v8.srt",
        "title.txt",
        "description.txt",
        "upload-checklist.md",
        "checksums.sha256",
    }
    assert failed
    assert fixture.bundle_dir.is_dir()
    assert {path.name for path in fixture.bundle_dir.iterdir()} == expected_names
    installed_bytes = {
        path.name: path.read_bytes() for path in fixture.bundle_dir.iterdir()
    }

    result = fixture.build()

    assert result.bundle_dir == fixture.bundle_dir
    assert {path.name: path.read_bytes() for path in fixture.bundle_dir.iterdir()} == installed_bytes
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


@pytest.mark.parametrize("destination_kind", ["symlink", "file"])
def test_build_rejects_invalid_existing_bundle_entry_as_collision(
    tmp_path: Path,
    destination_kind: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.bundle_dir.parent.mkdir(parents=True)
    outside = tmp_path / "outside-bundle"
    outside.mkdir()
    outside_marker = outside / "marker.txt"
    outside_marker.write_text("outside\n", encoding="utf-8")
    if destination_kind == "symlink":
        fixture.bundle_dir.symlink_to(outside, target_is_directory=True)
    else:
        fixture.bundle_dir.write_text("not a directory\n", encoding="utf-8")

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    if destination_kind == "symlink":
        assert fixture.bundle_dir.is_symlink()
        assert outside_marker.read_text(encoding="utf-8") == "outside\n"
    else:
        assert fixture.bundle_dir.read_text(encoding="utf-8") == "not a directory\n"
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


@pytest.mark.parametrize("payload_kind", ["symlink", "directory"])
def test_build_rejects_invalid_existing_payload_as_collision(
    tmp_path: Path,
    payload_kind: str,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    payload = fixture.bundle_dir / "title.txt"
    payload.unlink()
    outside = tmp_path / "outside-title.txt"
    outside.write_text("outside\n", encoding="utf-8")
    if payload_kind == "symlink":
        payload.symlink_to(outside)
    else:
        payload.mkdir()

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    if payload_kind == "symlink":
        assert payload.is_symlink()
        assert outside.read_text(encoding="utf-8") == "outside\n"
    else:
        assert payload.is_dir()
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_build_rejects_existing_fifo_payload_promptly_as_collision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    payload = fixture.bundle_dir / "title.txt"
    payload.unlink()
    os.mkfifo(payload)
    installed_inode = fixture.bundle_dir.stat().st_ino
    original_open = os.open

    def require_nonblocking_installed_open(
        path: object,
        flags: int,
        *args: object,
        **kwargs: object,
    ) -> int:
        dir_fd = kwargs.get("dir_fd")
        if (
            path == "title.txt"
            and isinstance(dir_fd, int)
            and os.fstat(dir_fd).st_ino == installed_inode
        ):
            assert flags & os.O_NONBLOCK, "installed FIFO open must be nonblocking"
        return original_open(path, flags, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "open", require_nonblocking_installed_open)

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    assert payload.is_fifo()
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_build_rejects_payload_swapped_to_fifo_before_open_as_collision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    payload = fixture.bundle_dir / "title.txt"
    installed_inode = fixture.bundle_dir.stat().st_ino
    original_open = os.open
    swapped = False

    def swap_payload_to_fifo_before_open(
        path: object,
        flags: int,
        *args: object,
        **kwargs: object,
    ) -> int:
        nonlocal swapped
        dir_fd = kwargs.get("dir_fd")
        if (
            not swapped
            and path == "title.txt"
            and isinstance(dir_fd, int)
            and os.fstat(dir_fd).st_ino == installed_inode
        ):
            payload.unlink()
            os.mkfifo(payload)
            swapped = True
            assert flags & os.O_NONBLOCK, "raced FIFO open must be nonblocking"
        return original_open(path, flags, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "open", swap_payload_to_fifo_before_open)

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    assert swapped
    assert payload.is_fifo()
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_build_converts_installed_payload_missing_race_to_collision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    fixture.build()
    payload = fixture.bundle_dir / "title.txt"
    installed_inode = fixture.bundle_dir.stat().st_ino
    original_open = os.open
    removed = False

    def remove_installed_payload_before_open(
        path: object,
        flags: int,
        *args: object,
        **kwargs: object,
    ) -> int:
        nonlocal removed
        dir_fd = kwargs.get("dir_fd")
        if (
            not removed
            and path == "title.txt"
            and isinstance(dir_fd, int)
            and os.fstat(dir_fd).st_ino == installed_inode
        ):
            payload.unlink()
            removed = True
        return original_open(path, flags, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "open", remove_installed_payload_before_open)

    with pytest.raises(ArtifactCollisionError, match="collision"):
        fixture.build()

    assert removed
    assert not payload.exists()
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_concurrent_different_bundles_preserve_winner_and_report_collision(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    from jgr import youtube_bundle

    install_barrier = threading.Barrier(2)
    original_install = youtube_bundle._install_or_reuse

    def synchronized_install(*args: object, **kwargs: object) -> bool:
        install_barrier.wait(timeout=5)
        return original_install(*args, **kwargs)

    monkeypatch.setattr(youtube_bundle, "_install_or_reuse", synchronized_install)

    def build(visibility: str) -> YouTubeBundleResult | BaseException:
        try:
            return build_youtube_bundle(
                book_dir=fixture.book_dir,
                project_root=fixture.project_root,
                artifact_root=fixture.artifact_root,
                output_root=fixture.output_root,
                artifact_version="v8",
                visibility=visibility,  # type: ignore[arg-type]
            )
        except BaseException as error:  # noqa: BLE001
            return error

    with ThreadPoolExecutor(max_workers=2) as executor:
        outcomes = list(executor.map(build, ("public", "unlisted")))

    successes = [outcome for outcome in outcomes if isinstance(outcome, YouTubeBundleResult)]
    collisions = [outcome for outcome in outcomes if isinstance(outcome, ArtifactCollisionError)]
    assert len(successes) == 1
    assert len(collisions) == 1, outcomes
    winner = successes[0]
    checklist = (fixture.bundle_dir / "upload-checklist.md").read_text(encoding="utf-8")
    assert f"Visibility: {winner.visibility}" in checklist
    assert not any(path.name.startswith(".v8.") for path in fixture.bundle_dir.parent.iterdir())


def test_artifact_parent_swap_before_open_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    source_parent = fixture.artifact_root / "video/0002"
    source_path = source_parent / "0002-final-v8.mp4"
    parked_parent = fixture.artifact_root / "video/0002-original"
    outside_parent = tmp_path / "outside-video"
    outside_parent.mkdir()
    outside_path = outside_parent / source_path.name
    outside_path.write_bytes(source_path.read_bytes())
    outside_before = outside_path.read_bytes()
    original_open = os.open
    swapped = False

    def racing_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        nonlocal swapped
        dir_fd = kwargs.get("dir_fd")
        if not swapped and (Path(path) == source_path or (path == "0002" and dir_fd is not None)):
            source_parent.rename(parked_parent)
            source_parent.symlink_to(outside_parent, target_is_directory=True)
            swapped = True
        return original_open(path, flags, *args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(os, "open", racing_open)

    with pytest.raises(ValueError, match="(symlink|changed)"):
        fixture.build()

    assert swapped
    assert not fixture.bundle_dir.exists()
    assert outside_path.read_bytes() == outside_before


def test_metadata_parent_swap_before_read_fails_closed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    metadata_parent = fixture.book_dir / "youtube"
    parked_parent = fixture.book_dir / "youtube-original"
    outside_parent = tmp_path / "outside-youtube"
    shutil.copytree(metadata_parent, outside_parent)
    outside_before = {
        path.relative_to(outside_parent): path.read_bytes()
        for path in outside_parent.rglob("*")
        if path.is_file()
    }
    original_open = os.open
    original_read_bytes = Path.read_bytes
    swapped = False

    def swap_parent() -> None:
        nonlocal swapped
        metadata_parent.rename(parked_parent)
        metadata_parent.symlink_to(outside_parent, target_is_directory=True)
        swapped = True

    def racing_open(path: object, flags: int, *args: object, **kwargs: object) -> int:
        if not swapped and path == "youtube" and kwargs.get("dir_fd") is not None:
            swap_parent()
        return original_open(path, flags, *args, **kwargs)  # type: ignore[arg-type]

    def racing_read_bytes(path: Path) -> bytes:
        if not swapped and path == metadata_parent / "v8/title.txt":
            swap_parent()
        return original_read_bytes(path)

    monkeypatch.setattr(os, "open", racing_open)
    monkeypatch.setattr(Path, "read_bytes", racing_read_bytes)

    with pytest.raises(ValueError, match="(symlink|changed)"):
        fixture.build()

    assert swapped
    assert not fixture.bundle_dir.exists()
    assert {
        path.relative_to(outside_parent): path.read_bytes()
        for path in outside_parent.rglob("*")
        if path.is_file()
    } == outside_before


def test_checksums_cover_payloads_in_stable_filename_order(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)

    result = fixture.build()

    checksum_path = fixture.bundle_dir / "checksums.sha256"
    lines = checksum_path.read_text(encoding="utf-8").splitlines()
    names = [line.split("  ", maxsplit=1)[1] for line in lines]
    assert names == sorted(path.name for path in result.files if path != checksum_path)
    assert len(lines) == 7
    for line in lines:
        digest, name = line.split("  ", maxsplit=1)
        assert digest == sha256_file(fixture.bundle_dir / name)


def test_failed_build_leaves_no_partial_bundle_or_staging_directory(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    final_path = fixture.artifact_root / "video/0002/0002-final-v8.mp4"
    final_path.write_bytes(b"source drift")

    with pytest.raises(ValueError, match="(size|SHA-256)"):
        fixture.build()

    assert not fixture.bundle_dir.exists()
    if fixture.bundle_dir.parent.exists():
        assert list(fixture.bundle_dir.parent.iterdir()) == []


def test_mid_staging_failure_removes_partial_payload_and_staging_directory(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _make_fixture(tmp_path)
    from jgr import youtube_bundle

    original_copy = youtube_bundle._copy_verified_source
    copied = 0

    def fail_after_first_copy(*args: object, **kwargs: object) -> None:
        nonlocal copied
        original_copy(*args, **kwargs)
        copied += 1
        if copied == 1:
            raise OSError("injected mid-staging failure")

    monkeypatch.setattr(youtube_bundle, "_copy_verified_source", fail_after_first_copy)

    with pytest.raises(OSError, match="injected mid-staging failure"):
        fixture.build()

    assert copied == 1
    assert not fixture.bundle_dir.exists()
    assert fixture.bundle_dir.parent.is_dir()
    assert list(fixture.bundle_dir.parent.iterdir()) == []


def test_build_never_mutates_canonical_source_bytes(tmp_path: Path) -> None:
    fixture = _make_fixture(tmp_path)
    source_paths = [
        fixture.book_dir / "book.yaml",
        fixture.book_dir / "manifest-v8.json",
        fixture.book_dir / "youtube/v8/title.txt",
        fixture.book_dir / "youtube/v8/description.txt",
        fixture.artifact_root / "video/0002/0002-final-v8.mp4",
        fixture.artifact_root / "thumbnails/0002-v8.jpg",
        fixture.book_dir / "subtitles/v8/ja.srt",
        fixture.book_dir / "subtitles/v8/zh-TW.srt",
    ]
    before = {path: path.read_bytes() for path in source_paths}

    fixture.build()

    assert {path: path.read_bytes() for path in source_paths} == before
    assert all(not os.path.samefile(source, destination) for source, destination in (
        (
            fixture.artifact_root / "video/0002/0002-final-v8.mp4",
            fixture.bundle_dir / "0002-final-v8.mp4",
        ),
        (
            fixture.artifact_root / "thumbnails/0002-v8.jpg",
            fixture.bundle_dir / "0002-thumbnail-v8.jpg",
        ),
    ))
