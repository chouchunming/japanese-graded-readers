"""Validate the retained evidence for a deliberately removed, uploaded movie."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from jgr.youtube_upload import DEFAULT_CHANNEL_ID, UploadReceipt


@dataclass(frozen=True)
class RetiredVideo:
    sha256: str
    size: int
    video_id: str


def retirement_path(video: Path) -> Path:
    return video.with_name('video-retirement.json')


def checked_retirement(video: Path, expected_sha256: str,
                       receipt: UploadReceipt | None) -> RetiredVideo:
    """Require a matching successful YouTube receipt when the local movie is absent."""
    marker = retirement_path(video)
    if marker.is_symlink() or not marker.is_file() or receipt is None:
        raise ValueError(f'No validated retirement record for {video}')
    record = json.loads(marker.read_bytes())
    size = record.get('size')
    if (record.get('schema_version') != 1
            or record.get('video_filename') != video.name
            or record.get('sha256') != expected_sha256
            or type(size) is not int or size <= 0
            or not receipt.video_id or record.get('video_id') != receipt.video_id
            or record.get('channel_id') != DEFAULT_CHANNEL_ID
            or receipt.expected_channel_id != DEFAULT_CHANNEL_ID
            or record.get('bundle_fingerprint') != receipt.bundle_fingerprint
            or record.get('youtube_upload_status') != 'processed'):
        raise ValueError(f'Invalid retirement record for {video}')
    return RetiredVideo(expected_sha256, size, receipt.video_id)
