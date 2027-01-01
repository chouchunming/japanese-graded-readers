#!/usr/bin/env python3
"""Retire local video, illustration and audio files after both backups are verified."""
from __future__ import annotations

import argparse
import importlib
import json
import os
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from retire_backed_panel_cache import backed_books, backup_inventory, command, digest, read_json

from jgr.retired_video import checked_retirement, retirement_path
from jgr.youtube_upload import (
    DEFAULT_CHANNEL_ID,
    UploadBundle,
    UploadReceipt,
    _atomic_owner_only_text,
    _execute_with_backoff,
    _receipt_lock,
    authorize_youtube,
    read_receipt,
    resolve_client_secrets,
)

MEDIA_SUFFIXES = {'.mp4', '.mov', '.mkv', '.webm', '.png', '.jpg', '.jpeg', '.webp',
                  '.wav', '.mp3', '.m4a', '.aac', '.flac', '.ogg', '.opus', '.aiff'}
GENERATED_IMAGES_ROOT = Path.home() / '.codex/generated_images'


@dataclass(frozen=True)
class Candidate:
    check: Path
    metadata: dict[str, Any]
    plan: UploadBundle
    receipt: UploadReceipt
    receipt_path: Path
    check_sha: str

    @property
    def marker(self) -> Path:
        return self.plan.video_path.with_name('media-retirement.json')


def held_ranges(repo: Path) -> set[str]:
    holds = {name for path in (repo/'reports').glob('level-*/visual-review-*.json')
             for name, group in read_json(path)['groups'].items() if group['upload_hold']}
    for path in (repo/'reports/visual-corrections').glob('*.json'):
        video = read_json(path)['video']
        if video['status'] == 'pending':
            holds.add(video['compilation'])
    return holds


def completed_receipt(receipt: UploadReceipt | None) -> bool:
    return bool(receipt and receipt.complete and receipt.video_id and receipt.thumbnail_set
                and receipt.expected_channel_id == DEFAULT_CHANNEL_ID
                and set(receipt.captions) == {'ja', 'zh-TW'}
                and all(receipt.captions.values()))


def marker_matches(candidate: Candidate) -> bool:
    if candidate.marker.is_symlink():
        raise ValueError(f'Cleanup marker cannot be a symlink: {candidate.marker}')
    if not candidate.marker.is_file():
        return False
    record = read_json(candidate.marker)
    return (record.get('state') == 'complete' and record.get('verification_sha256') == candidate.check_sha
            and record.get('video_id') == candidate.receipt.video_id
            and record.get('bundle_fingerprint') == candidate.receipt.bundle_fingerprint)


def select_candidates(publisher: Any, ranges: set[str], books: set[str]) -> list[Candidate]:
    """Bind only completed, current upload packages to their exact receipts."""
    result = []
    holds = held_ranges(publisher.REPO)
    for check in publisher.release_checks():
        if check.parent.name in holds or (ranges and check.parent.name not in ranges):
            continue
        metadata = read_json(check)
        if books and not (books & set(metadata['book_ids'])):
            continue
        filename, = (name for name in metadata['files'] if name.endswith('.mp4'))
        relative = Path(metadata.get('media_path', str(check.parent.relative_to(publisher.REPO)/filename)))
        if relative.is_absolute() or '..' in relative.parts or relative.parts[0] != 'compilations':
            continue
        receipt_path = publisher.RECEIPTS/f'{relative.parent.name}.json'
        receipt = read_receipt(receipt_path)
        if not completed_receipt(receipt) or receipt is None:
            continue
        try:
            plan, _ = publisher.plan_for(check, cover=False)
            candidate = Candidate(check, metadata, plan, receipt, receipt_path, digest(check))
            if not plan.thumbnail_path.is_file() or plan.thumbnail_path.is_symlink():
                continue
            if plan.video_path.is_file():
                if plan.fingerprint != receipt.bundle_fingerprint:
                    continue
            else:
                checked_retirement(plan.video_path, metadata['files'][filename], receipt)
            if not marker_matches(candidate):
                result.append(candidate)
        except (AssertionError, OSError, ValueError) as error:
            print(f'{check.parent.name}: cleanup deferred ({error})', flush=True)
    return result


def remote_status(candidates: list[Candidate], token: Path) -> dict[str, Any]:
    """Read current owner-side processing and thumbnail state in batches of 50."""
    if not token.is_file() or token.is_symlink():
        raise ValueError('Current owner YouTube authorization is required for cleanup')
    credentials_module = importlib.import_module('google.oauth2.credentials')
    credentials = credentials_module.Credentials.from_authorized_user_file(str(token))
    if not credentials.valid and not credentials.refresh_token:
        raise ValueError('YouTube authorization needs renewal before cleanup')
    gateway = authorize_youtube(resolve_client_secrets(Path.home()/'Developer/oathor'), token)
    if gateway.authenticated_channel_id() != DEFAULT_CHANNEL_ID:
        raise ValueError('Wrong authenticated YouTube channel')
    ids = sorted({candidate.receipt.video_id for candidate in candidates})
    videos: dict[str, Any] = {}
    for begin in range(0, len(ids), 50):
        response = _execute_with_backoff(gateway._service.videos().list(
            part='snippet,status,contentDetails', id=','.join(ids[begin:begin+50]),
            fields='items(id,snippet(channelId),status(uploadStatus,privacyStatus),contentDetails(hasCustomThumbnail))',
        ))
        videos.update({item['id']: item for item in response.get('items', [])})
    return videos


def confirmed_video(candidate: Candidate, videos: dict[str, Any]) -> bool:
    item = videos.get(candidate.receipt.video_id, {})
    return (item.get('snippet', {}).get('channelId') == DEFAULT_CHANNEL_ID
            and item.get('status', {}).get('uploadStatus') == 'processed'
            and item.get('contentDetails', {}).get('hasCustomThumbnail') is True)


def verified_compilation(repo: Path, head: str, candidate: Candidate, tracked: set[str],
                         changed: set[str], backed: dict[str, Any]) -> bool:
    """The current compilation and every book must be present in remote main."""
    for path in candidate.check.parent.iterdir():
        if path.is_file() and path.suffix in {'.json', '.srt', '.txt', '.sha256'}:
            relative = path.relative_to(repo).as_posix()
            if relative not in tracked or relative in changed or path.is_symlink():
                return False
    ids = candidate.metadata['book_ids']
    if not all(ident in backed and backed[ident]['remote_main'] == head for ident in ids):
        return False
    inputs = candidate.metadata.get('inputs', {})
    return all(not inputs or inputs.get(ident) == backed[ident]['book_sha256'] for ident in ids)


def safe_file(path: Path, roots: tuple[Path, ...]) -> bool:
    return (path.is_file() and not path.is_symlink() and path.resolve() == path
            and any(path.is_relative_to(root) for root in roots))


def media_files(directory: Path, roots: tuple[Path, ...]) -> list[Path]:
    if (not directory.is_dir() or directory.is_symlink() or directory.resolve() != directory
            or not any(directory.is_relative_to(root) for root in roots)):
        return []
    return [path for path in directory.rglob('*')
            if path.suffix.lower() in MEDIA_SUFFIXES and path.name != 'thumbnail.jpg'
            and safe_file(path, roots)]


def generated_scene_sources(repo: Path, identifiers: set[str]) -> set[Path]:
    """Bind generated originals to exact book-specific copy receipts before retirement."""
    output = repo / 'output'
    by_original: dict[Path, set[str]] = {}
    copies: dict[Path, list[tuple[Path, str]]] = {}
    for receipt in output.glob('*/artwork/*/*.source.txt'):
        if not safe_file(receipt, (output,)):
            continue
        try:
            fields = receipt.read_text(encoding='utf-8').strip().split('\t')
        except (OSError, UnicodeError):
            continue
        if len(fields) != 3:
            continue
        filename, checksum, original_name = fields
        original = Path(original_name)
        if (Path(filename).name != filename or Path(filename).suffix != '.png'
                or Path(filename).with_suffix('.source.txt').name != receipt.name
                or original.suffix != '.png' or not original.is_relative_to(GENERATED_IMAGES_ROOT)):
            continue
        owner = receipt.parent.name
        by_original.setdefault(original, set()).add(owner)
        if owner in identifiers:
            copies.setdefault(original, []).append((receipt.with_name(filename), checksum))

    result = set()
    for original, candidates in copies.items():
        if not by_original[original] <= identifiers or not safe_file(original, (GENERATED_IMAGES_ROOT,)):
            continue
        original_hash = digest(original)
        if any(checksum == original_hash and safe_file(copy, (output,)) and digest(copy) == checksum
               for copy, checksum in candidates):
            result.add(original)
    return result


def collect_book_files(repo: Path, assets: Path, manuscript: Path) -> set[Path]:
    """Only book-specific asset and staging paths, never tracked library previews."""
    record = read_json(manuscript)
    book = manuscript.parent.parent
    ident = record['book_id']
    batch = assets/book.parent.name
    output = repo/'output'
    roots = (assets, output)
    paths: set[Path] = set()
    # Exact WebP masters have remote byte-identical backups. A changed master
    # indicates a possible pending revision and blocks the whole compilation.
    for scene in record['scenes']:
        source = assets/scene['source_uri']
        if source.exists():
            if not safe_file(source, roots) or digest(source) != scene['source_sha256']:
                raise ValueError(f'Local master differs from its GitHub backup: {source}')
            paths.add(source)
    for kind in ('audio', 'video', '.approved-scene-inputs'):
        paths.update(media_files(batch/kind/ident, roots))
    for stage in output.iterdir():
        if not stage.is_dir() or stage.is_symlink():
            continue
        for kind in ('compilation-inputs', 'artwork', 'editorial-revisions'):
            paths.update(media_files(stage/kind/ident, roots))
    stage = output/'illustration-publication'/f'{book.parent.parent.name}-{book.parent.name}'/book.name
    paths.update(media_files(stage/'images', roots))
    # Manuscript assets may have been generated in an authoring workspace.
    # Match the exact canonical book folder name, never a range directory.
    for folder in (output/'authoring').glob(f'*/*/{book.name}'):
        paths.update(media_files(folder, roots))
    for folder in (output/'authoring').glob(f'*/{book.name}'):
        paths.update(media_files(folder, roots))
    return paths


def collect_group_files(repo: Path, assets: Path, candidate: Candidate,
                        manifests: dict[str, Path]) -> set[Path]:
    paths: set[Path] = set()
    video = candidate.plan.video_path
    roots = (assets, repo/'output')
    if video.exists():
        if not safe_file(video, roots) or digest(video) != candidate.metadata['files'][video.name]:
            raise ValueError(f'Movie differs from the verified upload: {video}')
        paths.add(video)
    for ident in candidate.metadata['book_ids']:
        paths.update(collect_book_files(repo, assets, manifests[ident]))
    paths.update(generated_scene_sources(repo, set(candidate.metadata['book_ids'])))
    # Superseded renders from this exact compilation are also local caches.
    revisions = video.parent.parent/'_revisions'
    for folder in revisions.glob(f'{candidate.check.parent.name}-*'):
        paths.update(media_files(folder, roots))
    paths.update(media_files(revisions/'vocabulary-fit-v1'/candidate.check.parent.name, roots))
    return paths


def entry(path: Path) -> dict[str, Any]:
    info = path.stat()
    return {'path': str(path), 'sha256': digest(path), 'bytes': info.st_size,
            'allocated_bytes': info.st_blocks*512, 'device': info.st_dev,
            'inode': info.st_ino, 'mtime_ns': info.st_mtime_ns}


def retire_group(repo: Path, assets: Path, candidate: Candidate, backed: dict[str, Any],
                 manifests: dict[str, Path], journal: Path, *, apply: bool) -> tuple[int, int]:
    """Journal a complete preflight before removing files; retry after interruptions."""
    with _receipt_lock(candidate.receipt_path):
        video = candidate.plan.video_path
        if video.resolve() != video or not video.is_relative_to(assets/'compilations'):
            raise ValueError(f'Unsafe compilation path: {video}')
        if not completed_receipt(candidate.receipt):
            raise ValueError('Upload is not fully verified')
        if read_receipt(candidate.receipt_path) != candidate.receipt or digest(candidate.check) != candidate.check_sha:
            raise ValueError('Compilation or receipt changed after backup verification')
        if candidate.check.parent.name in held_ranges(repo):
            raise ValueError('Compilation was put on review hold')
        if marker_matches(candidate):
            return 0, 0
        expected = {candidate.plan.video_path: candidate.metadata['files'][candidate.plan.video_path.name]}
        review_path = candidate.check.with_name('visual-verification.json')
        reviews = read_json(review_path).get('book_reviews', {}) if review_path.is_file() else {}
        for ident in candidate.metadata['book_ids']:
            manifest = manifests[ident]
            source = manifest.parent.parent/'book.yaml'
            if (digest(source) != backed[ident]['book_sha256']
                    or digest(manifest) != backed[ident]['manifest_sha256']):
                raise ValueError(f'Canonical source or illustration manifest changed: {ident}')
            data = read_json(manifest)
            for scene in data['scenes']:
                expected[assets/scene['source_uri']] = scene['source_sha256']
            for scene in reviews.get(ident, {}).get('scenes', []):
                batch = assets/source.parent.parent.name
                expected[batch/'.approved-scene-inputs'/ident/(scene['scene_id']+'.png')] = scene['sha256']
        files = collect_group_files(repo, assets, candidate, manifests)
        records = [entry(path) for path in sorted(files)]
        for item in records:
            path = Path(item['path'])
            if path in expected and item['sha256'] != expected[path]:
                raise ValueError(f'Local media differs from its verified source: {path}')
        allocated = sum({(item['device'], item['inode']): item['allocated_bytes'] for item in records}.values())
        if not apply:
            return len(records), allocated
        video = candidate.plan.video_path
        evidence = {'schema_version': 1, 'state': 'planned', 'verified_at': datetime.now(UTC).isoformat(),
                    'compilation': candidate.check.parent.name, 'verification_sha256': candidate.check_sha,
                    'video_id': candidate.receipt.video_id, 'bundle_fingerprint': candidate.receipt.bundle_fingerprint,
                    'github': {ident: backed[ident] for ident in candidate.metadata['book_ids']},
                    'files': records}
        flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, 'O_NOFOLLOW', 0)
        descriptor = os.open(journal, flags, 0o600)
        with os.fdopen(descriptor, 'a', encoding='utf-8') as log:
            os.fchmod(log.fileno(), 0o600)
            log.write(json.dumps(evidence, ensure_ascii=False)+'\n')
            log.flush()
            os.fsync(log.fileno())
            if video.is_file():
                remote_marker = retirement_path(video)
                if not remote_marker.exists():
                    _atomic_owner_only_text(remote_marker, json.dumps({
                        'schema_version': 1, 'video_filename': video.name,
                        'sha256': candidate.metadata['files'][video.name], 'size': video.stat().st_size,
                        'video_id': candidate.receipt.video_id, 'channel_id': DEFAULT_CHANNEL_ID,
                        'bundle_fingerprint': candidate.receipt.bundle_fingerprint,
                        'youtube_upload_status': 'processed', 'verified_at': evidence['verified_at'],
                        'compilation': candidate.check.parent.name, 'collection': candidate.check.parent.parent.name,
                    }, ensure_ascii=False, indent=2)+'\n')
                checked_retirement(video, candidate.metadata['files'][video.name], candidate.receipt)
            for item in records:
                path = Path(item['path'])
                if not safe_file(path, (assets, repo/'output', GENERATED_IMAGES_ROOT)):
                    raise ValueError(f'Local file changed after preflight: {path}')
                info = path.stat()
                if (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns) != (
                        item['device'], item['inode'], item['bytes'], item['mtime_ns']):
                    raise ValueError(f'Local file changed after preflight: {path}')
                path.unlink()
            result = {**evidence, 'state': 'complete', 'removed_count': len(records), 'allocated_bytes': allocated}
            _atomic_owner_only_text(candidate.marker, json.dumps(result, ensure_ascii=False, indent=2)+'\n')
            log.write(json.dumps({'compilation': candidate.check.parent.name, 'state': 'complete',
                                  'removed_count': len(records), 'allocated_bytes': allocated})+'\n')
            log.flush()
            os.fsync(log.fileno())
        return len(records), allocated



def retire_archive_copies(repo: Path, publisher: Any, manifests: dict[str, Path],
                          release_assets: dict[str, Any], journal: Path, *, apply: bool) -> int:
    """Evict a local master ZIP only after every book it covers has retired."""
    retired = set()
    holds = held_ranges(repo)
    for check in publisher.release_checks():
        if check.parent.name in holds:
            continue
        data = read_json(check)
        try:
            filename, = (name for name in data['files'] if name.endswith('.mp4'))
            relative = Path(data.get('media_path', str(check.parent.relative_to(repo)/filename)))
            if relative.is_absolute() or '..' in relative.parts or relative.parts[0] != 'compilations':
                continue
            video = publisher.ASSETS/relative
            marker = video.with_name('media-retirement.json')
            if not marker.is_file() or marker.is_symlink():
                continue
            receipt = read_receipt(publisher.RECEIPTS/f'{video.parent.name}.json')
            proof = read_json(marker)
            if (completed_receipt(receipt) and receipt is not None and proof.get('state') == 'complete'
                    and proof.get('verification_sha256') == digest(check)
                    and proof.get('video_id') == receipt.video_id
                    and proof.get('bundle_fingerprint') == receipt.bundle_fingerprint):
                for ident in data['book_ids']:
                    manifest = manifests.get(ident)
                    recorded = proof.get('github', {}).get(ident, {})
                    if (manifest and manifest.is_file() and digest(manifest) == recorded.get('manifest_sha256')
                            and digest(manifest.parent.parent/'book.yaml') == recorded.get('book_sha256')):
                        retired.add(ident)
        except (OSError, ValueError):
            continue
    required: dict[str, set[str]] = {}
    checksums = {}
    for ident, manifest in manifests.items():
        master = read_json(manifest)['master_archive']
        if master['file']:
            required.setdefault(master['file'], set()).add(ident)
            checksums[master['file']] = master['sha256']
    archives = repo/'output/illustration-publication/archives'
    removed = 0
    for name, ids in required.items():
        path = archives/name
        remote = release_assets.get(name)
        if (not ids or not ids <= retired or not path.is_file() or path.is_symlink()
                or path.resolve().parent != archives or not remote or remote['state'] != 'uploaded'
                or remote['digest'] != f'sha256:{checksums[name]}' or digest(path) != checksums[name]):
            continue
        if apply:
            record = {'archive': name, 'sha256': checksums[name], 'bytes': path.stat().st_size,
                      'remote_asset_id': remote['id'], 'book_ids': sorted(ids), 'state': 'archive-planned'}
            flags = os.O_WRONLY | os.O_CREAT | os.O_APPEND | getattr(os, 'O_NOFOLLOW', 0)
            with os.fdopen(os.open(journal, flags, 0o600), 'a', encoding='utf-8') as log:
                log.write(json.dumps(record, ensure_ascii=False)+'\n')
                log.flush()
                os.fsync(log.fileno())
                if digest(path) != checksums[name]:
                    raise ValueError(f'Local archive changed: {path}')
                path.unlink()
                log.write(json.dumps({'archive': name, 'state': 'archive-complete'})+'\n')
                log.flush()
                os.fsync(log.fileno())
        removed += 1
    return removed


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--apply', action='store_true', help='Delete eligible media after live remote read-back')
    parser.add_argument('--range', action='append', default=[])
    parser.add_argument('--book', action='append', default=[])
    parser.add_argument('--token', type=Path)
    args = parser.parse_args()
    repo = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(repo/'output/level-start-next'))
    publisher = importlib.import_module('publish_compilations')
    journal = publisher.RECEIPTS/'media-retirement.jsonl'
    with _receipt_lock(journal):
        run_cleanup(repo, publisher, args, journal)


def run_cleanup(repo: Path, publisher: Any, args: argparse.Namespace, journal: Path) -> None:
    candidates = select_candidates(publisher, set(args.range), set(args.book))
    if not candidates and not any((repo/'output/illustration-publication/archives').glob('*.zip')):
        print('No newly completed media packages to retire.', flush=True)
        return
    head, release_assets = backup_inventory(repo)
    tracked = set(command(repo, 'git', 'ls-tree', '-r', '-z', '--name-only', head).split('\0'))
    changed = set(command(repo, 'git', 'diff', '-z', '--name-only', head).split('\0'))
    by_book = {ident: {'compilation': candidate.check.parent.name, 'video_id': candidate.receipt.video_id}
               for candidate in candidates for ident in candidate.metadata['book_ids']}
    backed = backed_books(repo, head, release_assets, by_book)
    manifests = {read_json(path)['book_id']: path for path in (repo/'books').glob('level-*/batch-*/*/images/illustrations.json')}
    for ident, record in backed.items():
        record['manifest_sha256'] = digest(manifests[ident])
    eligible = [c for c in candidates if verified_compilation(repo, head, c, tracked, changed, backed)]
    if args.apply and eligible:
        videos = remote_status(eligible, args.token or publisher.APP/'youtube-token-20261213.json')
    elif eligible:
        inventory = read_json(publisher.PUBLICATION_STATE/'inventory.json')
        videos = {item['id']: item for item in inventory['videos']}
    else:
        videos = {}
    counts: Counter[str] = Counter()
    size = 0
    for candidate in eligible:
        if not confirmed_video(candidate, videos):
            counts['remote_pending'] += 1
            continue
        try:
            count, allocated = retire_group(repo, publisher.ASSETS.resolve(), candidate, backed,
                                            manifests, journal, apply=args.apply)
            counts['groups'] += 1
            counts['files'] += count
            size += allocated
            print(f'{candidate.check.parent.name}: {count} media files, {allocated/2**30:.3f} GiB', flush=True)
        except (OSError, ValueError) as error:
            counts['deferred'] += 1
            print(f'{candidate.check.parent.name}: cleanup deferred ({error})', flush=True)
    counts['archive_copies'] = retire_archive_copies(repo, publisher, manifests, release_assets, journal, apply=args.apply)
    print(json.dumps({'counts': dict(counts), 'allocated_gib': round(size/2**30, 3),
                      'applied': args.apply, 'journal': str(journal)}, ensure_ascii=False), flush=True)
    if args.apply and (counts['deferred'] or counts['remote_pending']):
        raise SystemExit(2)


if __name__ == '__main__':
    main()
