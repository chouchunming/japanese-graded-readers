"""Stage browseable book illustrations and exact WebP master archives."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import zipfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

import yaml
from PIL import Image

from jgr.io import write_stable_json
from jgr.manifest import sha256_file
from jgr.models import BookSpec, BuildManifest, BuildState

ROOT = Path(__file__).resolve().parents[1]
RELEASE_TAG = "illustration-masters-v1"
RELEASE_URL = (
    "https://github.com/chouchunming/japanese-graded-readers/releases/download/"
    f"{RELEASE_TAG}/"
)
MAX_SIDE = 1280
WEBP_QUALITY = 78


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def archive_checksums() -> dict[str, set[str]]:
    known: dict[str, set[str]] = defaultdict(set)
    for record in (ROOT / "compilations").rglob("illustrations.sha256"):
        for line in record.read_text(encoding="utf-8").splitlines():
            checksum, uri = line.split(maxsplit=1)
            known[uri.strip()].add(checksum)
    return known


def book_checksums(directory: Path, batch: str) -> dict[str, set[str]]:
    known: dict[str, set[str]] = defaultdict(set)
    for path in directory.glob("manifest*.json"):
        record = json.loads(path.read_bytes())
        for item in record.get("outputs", []):
            uri = item.get("uri", "")
            checksum = item.get("sha256", "")
            if uri.startswith("images/") and len(checksum) == 64:
                known[f"{batch}/{uri}"].add(checksum)
    return known


def registered_checksums(review_root: Path) -> dict[str, set[str]]:
    """Read source-bound, approved illustration manifests from a production workspace."""
    known: dict[str, set[str]] = defaultdict(set)
    for path in sorted(review_root.glob("books/level-*/batch-*/*/manifest.json")):
        source = ROOT / path.relative_to(review_root).parent / "book.yaml"
        book = read_book(source)
        record = BuildManifest.model_validate_json(path.read_bytes())
        if (
            record.state != BuildState.ASSETS_READY
            or record.input_sha256.get("book.yaml") != sha256_file(source)
            or record.book_id != book.id
            or [output.uri for output in record.outputs] != [scene.image for scene in book.scenes]
        ):
            raise ValueError(f"Registered artwork is not bound to the canonical book: {path}")
        for output in record.outputs:
            known[f"{book.batch}/{output.uri}"].add(output.sha256)
    return known


def preview(source: bytes) -> tuple[bytes, tuple[int, int], tuple[int, int]]:
    with Image.open(BytesIO(source)) as image:
        if image.format != "WEBP":
            raise ValueError("Expected an existing WebP illustration.")
        image.load()
        original_size = image.size
        if max(original_size) <= MAX_SIDE and len(source) <= 150 * 1024:
            return source, original_size, original_size
        image = image.convert("RGB")
        image.thumbnail((MAX_SIDE, MAX_SIDE), Image.Resampling.LANCZOS)
        output = BytesIO()
        image.save(output, format="WEBP", quality=WEBP_QUALITY, method=3)
        return output.getvalue(), original_size, image.size


def zip_member(archive: zipfile.ZipFile, uri: str, content: bytes) -> None:
    member = zipfile.ZipInfo(uri)
    member.compress_type = zipfile.ZIP_STORED
    member.external_attr = 0o644 << 16
    archive.writestr(member, content)


def read_book(source: Path) -> BookSpec:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return BookSpec.model_validate(yaml.load(source.read_bytes(), Loader=loader))


def prepare_batch(
    batch: Path,
    asset_root: Path,
    work: Path,
    known: dict[str, set[str]],
    require_recorded_review: bool,
) -> Path:
    relative = batch.relative_to(ROOT / "books")
    if len(relative.parts) != 2 or not relative.parts[0].startswith("level-"):
        raise ValueError(f"Expected a canonical book batch: {batch}")
    label = "-".join(relative.parts)
    folder = work / label
    folder.mkdir(parents=True, exist_ok=True)
    books: list[dict[str, Any]] = []
    members: dict[str, str] = {}
    master_bytes = published_bytes = 0

    with TemporaryDirectory(dir=folder, prefix=".stage-") as temporary:
        stage = Path(temporary)
        candidate = stage / "masters.zip"
        with zipfile.ZipFile(candidate, "w", allowZip64=True) as archive:
            for source in sorted(batch.glob("*/book.yaml")):
                book = read_book(source)
                if book.batch != batch.name or source.parent.name != f"{book.id}-{book.slug}":
                    raise ValueError(f"Unexpected canonical book path: {source}")
                old_hashes = book_checksums(source.parent, book.batch)
                staged_images = stage / source.parent.name / "images"
                staged_images.mkdir(parents=True)
                scenes = []
                for scene in book.scenes:
                    uri = f"{book.batch}/{scene.image}"
                    master = (asset_root / uri).resolve()
                    if not master.is_relative_to(asset_root) or master.suffix != ".webp":
                        raise ValueError(f"Unexpected image URI: {uri}")
                    item: dict[str, Any] = {"scene": scene.id, "source_uri": uri}
                    if not master.is_file():
                        item["status"] = "missing"
                        scenes.append(item)
                        continue
                    source_data = master.read_bytes()
                    source_hash = digest(source_data)
                    expected = known.get(uri, set()) | old_hashes.get(uri, set())
                    if expected and source_hash not in expected:
                        item.update(status="checksum_mismatch", source_sha256=source_hash)
                        scenes.append(item)
                        continue
                    if require_recorded_review and source_hash not in known.get(uri, set()):
                        item["status"] = "awaiting_recorded_review"
                        scenes.append(item)
                        continue
                    content, original_size, published_size = preview(source_data)
                    filename = f"{scene.id}.webp"
                    existing = source.parent / "images" / filename
                    if existing.is_file() and sha256_file(existing) != digest(content):
                        filename = f"{scene.id}-{source_hash[:12]}.webp"
                    (staged_images / filename).write_bytes(content)
                    item.update(
                        status="available",
                        source_sha256=source_hash,
                        source_dimensions=list(original_size),
                        source_bytes=len(source_data),
                        evidence="recorded_checksum" if expected else "canonical_asset_uri",
                        file=filename,
                        sha256=digest(content),
                        dimensions=list(published_size),
                        bytes=len(content),
                    )
                    if uri not in members:
                        zip_member(archive, uri, source_data)
                        members[uri] = source_hash
                        master_bytes += len(source_data)
                    elif members[uri] != source_hash:
                        raise ValueError(f"Source changed during archive creation: {uri}")
                    published_bytes += len(content)
                    scenes.append(item)
                books.append(
                    {
                        "book_id": book.id,
                        "book_path": source.parent.relative_to(ROOT).as_posix(),
                        "book_sha256": sha256_file(source),
                        "scenes": scenes,
                    }
                )
            sums = "".join(f"{checksum}  {uri}\n" for uri, checksum in sorted(members.items()))
            zip_member(archive, "SHA256SUMS.txt", sums.encode())

        archive_name = None
        archive_sha = None
        if members:
            archive_name = f"{label}-{digest(sums.encode())[:12]}.zip"
            archive_path = work / "archives" / archive_name
            archive_path.parent.mkdir(parents=True, exist_ok=True)
            with zipfile.ZipFile(candidate) as archive:
                if archive.testzip() is not None or set(archive.namelist()) != {
                    *members, "SHA256SUMS.txt"
                }:
                    raise ValueError(f"Invalid master archive: {candidate}")
            archive_sha = sha256_file(candidate)
            if archive_path.exists():
                if sha256_file(archive_path) != archive_sha:
                    raise FileExistsError(archive_path)
            else:
                candidate.replace(archive_path)

        for book in books:
            staged_images = stage / Path(book["book_path"]).name / "images"
            record = {
                "schema_version": 1,
                **book,
                "master_archive": {
                    "file": archive_name,
                    "sha256": archive_sha,
                    "url": RELEASE_URL + archive_name if archive_name else None,
                },
            }
            write_stable_json(staged_images / "manifest.json", record)
            target = folder / Path(book["book_path"]).name
            if target.exists():
                # The staging tree is reproducible. Keep earlier staged publications available.
                for file in staged_images.iterdir():
                    destination = target / "images" / file.name
                    if not destination.exists() or file.name == "manifest.json":
                        shutil.copyfile(file, destination)
                    elif sha256_file(destination) != sha256_file(file):
                        raise FileExistsError(destination)
            else:
                staged_images.parent.rename(target)

    report = {
        "batch": batch.relative_to(ROOT).as_posix(),
        "archive": archive_name,
        "archive_sha256": archive_sha,
        "master_bytes": master_bytes,
        "published_bytes": published_bytes,
        "books": books,
    }
    report_path = folder / "report.json"
    write_stable_json(report_path, report)
    available = sum(scene["status"] == "available" for b in books for scene in b["scenes"])
    total = sum(len(b["scenes"]) for b in books)
    print(f"{label}: {len(books)} books, {available}/{total} illustrations", flush=True)
    return report_path


def install(report_path: Path) -> None:
    report = json.loads(report_path.read_bytes())
    for book in report["books"]:
        destination = (ROOT / book["book_path"]).resolve()
        if not destination.is_relative_to(ROOT / "books"):
            raise ValueError(f"Unexpected canonical destination: {destination}")
        if sha256_file(destination / "book.yaml") != book["book_sha256"]:
            raise ValueError(f"Canonical manuscript changed: {destination}")
        staged = report_path.parent / destination.name / "images"
        records = json.loads((staged / "manifest.json").read_bytes())
        if records["master_archive"]["sha256"] != report["archive_sha256"]:
            raise ValueError(f"Archive reference mismatch: {staged}")
        images = destination / "images"
        images.mkdir(exist_ok=True)
        for scene in book["scenes"]:
            if scene["status"] != "available":
                continue
            source = staged / scene["file"]
            target = images / scene["file"]
            if sha256_file(source) != scene["sha256"]:
                raise ValueError(f"Staged illustration checksum mismatch: {source}")
            if target.exists():
                if sha256_file(target) != scene["sha256"]:
                    raise FileExistsError(target)
            else:
                with TemporaryDirectory(dir=images, prefix=".install-") as temporary:
                    candidate = Path(temporary) / target.name
                    shutil.copyfile(source, candidate)
                    candidate.rename(target)
        write_stable_json(images / "illustrations.json", records)
    print(report["batch"], flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subcommands = parser.add_subparsers(dest="mode", required=True)
    prepare = subcommands.add_parser("prepare")
    prepare.add_argument("--asset-root", type=Path, required=True)
    prepare.add_argument("--work", type=Path, required=True)
    evidence = prepare.add_mutually_exclusive_group()
    evidence.add_argument("--require-compilation", action="store_true")
    evidence.add_argument("--registered-review-root", type=Path)
    prepare.add_argument("--workers", type=int, default=2)
    prepare.add_argument("batches", nargs="+", type=Path)
    install_parser = subcommands.add_parser("install")
    install_parser.add_argument("reports", nargs="+", type=Path)
    args = parser.parse_args()
    if args.mode == "install":
        for path in args.reports:
            install(path.resolve())
        return
    asset_root = args.asset_root.resolve(strict=True)
    work = args.work.resolve()
    known = archive_checksums()
    if args.registered_review_root:
        for uri, hashes in registered_checksums(
            args.registered_review_root.resolve(strict=True)
        ).items():
            known[uri].update(hashes)
    require_recorded_review = bool(args.require_compilation or args.registered_review_root)
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        futures = [
            executor.submit(
                prepare_batch, batch.resolve(), asset_root, work, known,
                require_recorded_review,
            )
            for batch in args.batches
        ]
        for future in futures:
            future.result()


if __name__ == "__main__":
    main()
