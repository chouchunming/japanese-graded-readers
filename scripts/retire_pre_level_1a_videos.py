#!/usr/bin/env python3
"""Retire local pre-Level 1A compilation MP4s after verified YouTube processing."""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any, cast

from jgr.retired_video import checked_retirement, retirement_path
from jgr.youtube_upload import DEFAULT_CHANNEL_ID, read_receipt


def read_json(path: Path) -> dict[str, Any]:
    result = json.loads(path.read_bytes())
    if not isinstance(result, dict):
        raise TypeError(f"Expected a JSON object: {path}")
    return cast(dict[str, Any], result)


def digest(path: Path) -> str:
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def pre_level_1a(identifiers: list[str]) -> bool:
    def earlier(identifier: str) -> bool:
        return (identifier.startswith('S') or identifier.isdigit()
                and (1 <= int(identifier) <= 1200 or 6401 <= int(identifier) <= 6414))
    return bool(identifiers) and all(earlier(identifier) for identifier in identifiers)


def write_marker(path: Path, record: dict[str, Any]) -> None:
    if path.exists():
        raise FileExistsError(path)
    with TemporaryDirectory(dir=path.parent) as scratch:
        candidate = Path(scratch) / path.name
        candidate.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n')
        candidate.replace(path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument('--asset-root', type=Path,
                        default=Path.home() / 'Dropbox/應用程式/japanese-graded-readers-assets')
    parser.add_argument('--app-root', type=Path,
                        default=Path.home() / 'Library/Application Support/JapaneseGradedReaders')
    parser.add_argument('--inventory', type=Path, help='Current YouTube channel inventory JSON')
    parser.add_argument('--apply', action='store_true', help='Remove exact verified MP4 files')
    args = parser.parse_args()
    repo = args.repo.resolve(strict=True)
    assets = (args.asset_root / 'compilations').resolve(strict=True)
    app = args.app_root
    inventory = read_json(args.inventory or app / 'publication-20261221/inventory.json')
    if inventory['channel_id'] != DEFAULT_CHANNEL_ID:
        raise ValueError('Wrong YouTube inventory channel')
    videos = {item['id']: item for item in inventory['videos']}
    holds: set[str] = set()
    for path in (repo / 'reports').glob('level-*/visual-review-*.json'):
        holds.update(name for name, group in read_json(path)['groups'].items() if group['upload_hold'])
    counts: Counter[str] = Counter()
    removed_bytes = 0
    for check in sorted((repo / 'compilations').glob('*/*/verification.json')):
        data = read_json(check)
        if not pre_level_1a(data['book_ids']):
            continue
        name = check.parent.name
        if name in holds:
            counts['visual_hold'] += 1
            print(f'{name} skipped (visual_hold)', flush=True)
            continue
        filename, = (key for key in data['files'] if key.endswith('.mp4'))
        relative = Path(data.get('media_path', str(check.parent.relative_to(repo) / filename)))
        if relative.is_absolute() or not relative.parts or relative.parts[0] != 'compilations':
            raise ValueError(f'Invalid media path: {relative}')
        video = args.asset_root / relative
        if video.is_symlink() or not video.resolve().is_relative_to(assets) or video.name != filename:
            raise ValueError(f'Unexpected movie location: {video}')
        receipt = read_receipt(app / 'compilation-uploads' / f'{video.parent.name}.json')
        remote = videos.get(receipt.video_id) if receipt and receipt.video_id else None
        if (receipt is None or remote is None or receipt.expected_channel_id != DEFAULT_CHANNEL_ID
                or remote['snippet']['channelId'] != DEFAULT_CHANNEL_ID
                or remote['status']['uploadStatus'] != 'processed' or not receipt.thumbnail_set):
            counts['not_verified'] += 1
            print(f'{name} skipped (not_verified)', flush=True)
            continue
        expected_sha = data['files'][filename]
        marker = retirement_path(video)
        if not video.is_file():
            if marker.is_file():
                checked_retirement(video, expected_sha, receipt)
                counts['already_retired'] += 1
            else:
                counts['missing_without_receipt'] += 1
                print(f'{name} skipped (missing_without_receipt)', flush=True)
            continue
        if not video.stat().st_size or digest(video) != expected_sha:
            counts['checksum_mismatch'] += 1
            print(f'{name} skipped (checksum_mismatch)', flush=True)
            continue
        # Keep the exact captions, chapters and thumbnail used by the existing uploader.
        for metadata in ('ja.srt', 'zh-TW.srt', 'chapters.txt'):
            if not (video.parent / metadata).is_file() or digest(video.parent / metadata) != data['files'][metadata]:
                raise ValueError(f'Missing retained metadata: {video.parent / metadata}')
        cover = app / 'compilation-uploads/compilation-thumbnails' / f'{video.parent.name}-{expected_sha[:12]}.jpg'
        if not cover.is_file():
            counts['thumbnail_cache_missing'] += 1
            print(f'{name} skipped (thumbnail_cache_missing)', flush=True)
            continue
        size = video.stat().st_size
        record = {'schema_version': 1, 'video_filename': filename, 'sha256': expected_sha,
                  'size': size, 'video_id': receipt.video_id, 'channel_id': DEFAULT_CHANNEL_ID,
                  'bundle_fingerprint': receipt.bundle_fingerprint, 'youtube_upload_status': 'processed',
                  'inventory_checked_at': inventory['checked_at'],
                  'verified_at': datetime.now(UTC).isoformat(),
                  'compilation': name, 'collection': check.parent.parent.name}
        if args.apply:
            if marker.exists():
                prior = checked_retirement(video, expected_sha, receipt)
                if prior.size != size:
                    raise ValueError(f'Previously recorded size changed: {video}')
            else:
                write_marker(marker, record)
                checked_retirement(video, expected_sha, receipt)
            if video.stat().st_size != size or digest(video) != expected_sha:
                raise ValueError(f'Movie changed after validation: {video}')
            video.unlink()
            counts['removed'] += 1
        else:
            counts['eligible'] += 1
        removed_bytes += size
        print(f'{name} {"removed" if args.apply else "eligible"} ({size / 2**20:.1f} MiB)', flush=True)
    print(json.dumps({'counts': dict(counts), 'bytes': removed_bytes,
                      'gib': round(removed_bytes / 2**30, 3), 'applied': args.apply}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
