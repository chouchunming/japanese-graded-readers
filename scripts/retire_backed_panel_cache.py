#!/usr/bin/env python3
"""Remove derived PNG panels for verified retired, backed-up compilations."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, cast

from jgr.retired_video import checked_retirement
from jgr.youtube_upload import DEFAULT_CHANNEL_ID, read_receipt

RELEASE = 'chouchunming/japanese-graded-readers'
RELEASE_ID = '496061567'


def read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_bytes())
    if not isinstance(value, dict):
        raise TypeError(f'Expected JSON object: {path}')
    return cast(dict[str, Any], value)


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def command(repo: Path, *args: str) -> str:
    return subprocess.run(args, cwd=repo, check=True, capture_output=True, text=True).stdout


def backup_inventory(repo: Path) -> tuple[str, dict[str, dict[str, Any]]]:
    head = command(repo, 'git', 'ls-remote', 'origin', 'refs/heads/main').split()[0]
    if head != command(repo, 'git', 'rev-parse', 'HEAD').strip():
        raise ValueError('Local HEAD and GitHub main differ')
    raw = command(repo, 'gh', 'api', '--paginate',
                  f'repos/{RELEASE}/releases/{RELEASE_ID}/assets?per_page=100',
                  '--jq', '.[] | {name,size,digest,state,id,browser_download_url}')
    assets = {item['name']: item for line in raw.splitlines() if line and (item := json.loads(line))}
    return head, assets


def retired_books(repo: Path, assets: Path, app: Path) -> dict[str, dict[str, Any]]:
    inventory = read_json(app/'publication-20261221/inventory.json')
    if inventory['channel_id'] != DEFAULT_CHANNEL_ID:
        raise ValueError('Unexpected YouTube channel')
    videos = {item['id']: item for item in inventory['videos']}
    result: dict[str, dict[str, Any]] = {}
    for check in sorted((repo/'compilations').glob('*/*/verification.json')):
        record = read_json(check)
        filename, = (name for name in record['files'] if name.endswith('.mp4'))
        video = assets/record.get('media_path', str(check.parent.relative_to(repo)/filename))
        marker = video.with_name('video-retirement.json')
        if video.exists() or not marker.is_file():
            continue
        receipt = read_receipt(app/'compilation-uploads'/f'{video.parent.name}.json')
        retirement = checked_retirement(video, record['files'][filename], receipt)
        remote = videos.get(retirement.video_id)
        if (not remote or remote['snippet']['channelId'] != DEFAULT_CHANNEL_ID
                or remote['status']['uploadStatus'] != 'processed'):
            continue
        for ident in record['book_ids']:
            if ident in result:
                raise ValueError(f'Repeated retired book: {ident}')
            result[ident] = {'compilation': check.parent.name, 'video_id': retirement.video_id,
                             'video_sha256': retirement.sha256, 'retirement': str(marker)}
    return result


def backed_books(repo: Path, head: str, assets: dict[str, dict[str, Any]],
                 retired: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    changed = set(command(repo, 'git', 'diff', '-z', '--name-only', head, '--', 'books').split('\0'))
    tracked = set(command(repo, 'git', 'ls-tree', '-r', '-z', '--name-only', head, 'books').split('\0'))
    books: dict[str, dict[str, Any]] = {}
    for path in sorted((repo/'books').glob('level-*/batch-*/*/images/illustrations.json')):
        record = read_json(path)
        ident = record['book_id']
        if ident not in retired:
            continue
        master = record['master_archive']
        remote = assets.get(master['file'])
        if not remote or remote['state'] != 'uploaded' or remote['digest'] != f"sha256:{master['sha256']}":
            continue
        source = path.parent.parent/'book.yaml'
        files = [path, source, *(path.parent/item['file'] for item in record['scenes'] if item['status']=='available')]
        if (not record['scenes'] or any(item['status'] != 'available' for item in record['scenes'])
                or any(f.relative_to(repo).as_posix() not in tracked or f.relative_to(repo).as_posix() in changed
                       or not f.is_file() or f.is_symlink() for f in files)
                or digest(source) != record['book_sha256']
                or any(digest(path.parent/item['file']) != item['sha256'] for item in record['scenes'])):
            continue
        books[ident] = {**retired[ident], 'book_sha256': record['book_sha256'], 'master_archive': master,
                        'remote_asset_id': remote['id'], 'remote_main': head}
    return books


def panel_references(book: Path, output: Path) -> dict[Path, set[str]]:
    references: dict[Path, set[str]] = {}
    for card in sorted(book.rglob('prepared*.json')):
        if card.is_symlink() or not card.is_file() or not card.resolve().is_relative_to(book):
            continue
        for panel in read_json(card).get('panels', {}).values():
            path = Path(panel['path'])
            if (path.is_absolute() and path.is_relative_to(book) and path.is_relative_to(output)
                    and path.parent.name.startswith('panels') and path.suffix == '.png'):
                references.setdefault(path, set()).add(panel['sha256'])
    return references


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--asset-root', type=Path,
                        default=Path.home()/'Dropbox/應用程式/japanese-graded-readers-assets')
    parser.add_argument('--app-root', type=Path,
                        default=Path.home()/'Library/Application Support/JapaneseGradedReaders')
    parser.add_argument('--apply', action='store_true', help='Remove verified referenced panel PNGs')
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    output = (repo/'output').resolve(strict=True)
    head, remote_assets = backup_inventory(repo)
    retired = retired_books(repo, args.asset_root.resolve(strict=True), args.app_root)
    backed = backed_books(repo, head, remote_assets, retired)
    print(f'{len(retired)} retired reader IDs; {len(backed)} confirmed complete source and image backups.', flush=True)
    counts: Counter[str] = Counter()
    total = 0
    allocated = 0
    seen: set[tuple[int, int]] = set()
    journal = output/f'backed-panel-retirement-{datetime.now(UTC):%Y%m%dT%H%M%S}.jsonl'
    if args.apply:
        log = journal.open('x', encoding='utf-8')
    else:
        log = None
    try:
        for source in sorted(output.glob('*/compilation-inputs')):
            if source.is_symlink() or source.parent.name in {'level-0d-1101-1200', 'level-1a-1601-1700'}:
                continue
            for book in sorted(source.iterdir()):
                if book.is_symlink() or not book.is_dir() or book.name not in retired:
                    continue
                refs = panel_references(book, output)
                entries = []
                for directory in sorted(book.rglob('panels*')):
                    if directory.is_symlink() or not directory.is_dir() or not directory.resolve().is_relative_to(book):
                        continue
                    for panel in sorted(directory.glob('*.png')):
                        if panel.is_symlink() or not panel.is_file() or not panel.resolve().is_relative_to(book):
                            counts['unsafe_path'] += 1
                            continue
                        if book.name not in backed:
                            counts['no_complete_backup'] += 1
                            continue
                        expected = refs.get(panel, set())
                        if len(expected) != 1:
                            counts['unreferenced_or_conflicting'] += 1
                            continue
                        sha, = expected
                        info = panel.stat()
                        if args.apply and digest(panel) != sha:
                            counts['checksum_mismatch'] += 1
                            continue
                        inode = (info.st_dev, info.st_ino)
                        if inode not in seen:
                            allocated += info.st_blocks*512
                            seen.add(inode)
                        total += info.st_size
                        entries.append({'path': str(panel.relative_to(repo)), 'sha256': sha,
                                        'bytes': info.st_size, 'allocated_bytes': info.st_blocks*512,
                                        'inode': info.st_ino, 'device': info.st_dev})
                if not entries:
                    continue
                if log is not None:
                    record = {'checked_at': datetime.now(UTC).isoformat(), 'book_id': book.name,
                              'evidence': backed[book.name], 'panels': entries}
                    log.write(json.dumps(record, ensure_ascii=False)+'\n')
                    log.flush()
                    os.fsync(log.fileno())
                    for entry in entries:
                        panel = repo/entry['path']
                        info = panel.stat()
                        if (panel.is_symlink() or info.st_size != entry['bytes']
                                or info.st_ino != entry['inode'] or info.st_dev != entry['device']):
                            raise ValueError(f'Panel changed after verification: {panel}')
                        panel.unlink()
                        counts['removed'] += 1
                else:
                    counts['eligible'] += len(entries)
                counts['books'] += 1
                if counts['books'] % 25 == 0:
                    print(f'{counts["books"]} book caches, {allocated/2**30:.2f} GiB', flush=True)
    finally:
        if log is not None:
            log.close()
    print(json.dumps({'counts': dict(counts), 'logical_bytes': total, 'allocated_bytes': allocated,
                      'allocated_gib': round(allocated/2**30, 3), 'applied': args.apply,
                      'journal': str(journal) if args.apply else None}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
