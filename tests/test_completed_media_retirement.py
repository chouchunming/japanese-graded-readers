from __future__ import annotations

import json
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from jgr.retired_video import checked_retirement
from jgr.youtube_upload import DEFAULT_CHANNEL_ID, UploadBundle, UploadReceipt, write_receipt

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import retire_completed_media
from retire_completed_media import (
    Candidate,
    completed_receipt,
    confirmed_video,
    digest,
    marker_matches,
    retire_group,
    verified_compilation,
)


def put(path: Path, value: bytes) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(value)
    return path


def make_fixture(tmp_path: Path):
    repo = tmp_path / 'repo'
    assets = tmp_path / 'assets'
    book = repo / 'books/level-1/batch-0170/1700-story'
    source = put(book / 'book.yaml', b'book source')
    master = put(assets / 'batch-0170/images/1700/s01.webp', b'full scene')
    preview = put(book / 'images/s01.webp', b'preview')
    manifest = put(book / 'images/illustrations.json', json.dumps({
        'book_id': '1700', 'book_sha256': digest(source),
        'master_archive': {'file': 'level-1-batch-0170-test.zip', 'sha256': 'master'},
        'scenes': [{'status': 'available', 'file': 's01.webp', 'sha256': digest(preview),
                    'source_uri': 'batch-0170/images/1700/s01.webp', 'source_sha256': digest(master)}],
    }).encode())
    folder = assets / 'compilations/1696-1700/1700-1700'
    video = put(folder / 'movie.mp4', b'verified movie')
    thumb = put(folder / 'thumbnail.jpg', b'thumbnail')
    subtitle = put(folder / 'ja.srt', b'caption')
    check = put(repo / 'compilations/1696-1700/1700-1700/verification.json', json.dumps({
        'book_ids': ['1700'], 'inputs': {'1700': digest(source)},
        'files': {'movie.mp4': digest(video)},
    }).encode())
    metadata = json.loads(check.read_bytes())
    audio = put(assets / 'batch-0170/audio/1700/v8/line.wav', b'narrated sound')
    query = put(audio.with_suffix('.query.json'), b'query evidence')
    artwork = put(repo / 'output/level-1a-1601-1700/artwork/1700/s01.png', b'generated scene')
    panel = put(repo / 'output/level-1a-1601-1700/compilation-inputs/1700/panels/cover.png', b'panel')
    pending = put(assets / 'batch-0170/audio/1699/v8/line.wav', b'pending upload')
    receipt_path = tmp_path / 'receipts/1700-1700.json'
    receipt = UploadReceipt('fingerprint', DEFAULT_CHANNEL_ID, 'unlisted', 'video-id', True,
                            {'ja': 'caption-ja', 'zh-TW': 'caption-zh'}, True)
    write_receipt(receipt_path, receipt)
    plan = UploadBundle('1700-1700', 'v1', folder, video, thumb, (), 'title', 'description', 'fingerprint')
    candidate = Candidate(check, metadata, plan, receipt, receipt_path, digest(check))
    backed = {'1700': {'remote_main': 'head', 'book_sha256': digest(source),
                       'manifest_sha256': digest(manifest), 'master_archive': {'sha256': 'master'}}}
    return repo, assets, candidate, backed, {'1700': manifest}, (video, master, audio, artwork, panel), (thumb, subtitle, source, preview, query, pending)


def test_cleanup_requires_both_confirmations_and_keeps_metadata(tmp_path: Path) -> None:
    repo, assets, candidate, backed, manifests, removable, retained = make_fixture(tmp_path)
    journal = tmp_path / 'retirement.jsonl'
    assert completed_receipt(candidate.receipt)
    assert not completed_receipt(replace(candidate.receipt, complete=False))
    assert not completed_receipt(replace(candidate.receipt, captions={'ja': 'only-ja'}))
    assert not confirmed_video(candidate, {})
    remote = {'video-id': {'snippet': {'channelId': DEFAULT_CHANNEL_ID},
                           'status': {'uploadStatus': 'processed'},
                           'contentDetails': {'hasCustomThumbnail': True}}}
    assert confirmed_video(candidate, remote)
    tracked = {candidate.check.relative_to(repo).as_posix()}
    assert not verified_compilation(repo, 'head', candidate, tracked, set(), {})
    assert not verified_compilation(repo, 'head', candidate, tracked, tracked, backed)
    assert verified_compilation(repo, 'head', candidate, tracked, set(), backed)
    count, _ = retire_group(repo, assets, candidate, backed, manifests, journal, apply=False)
    assert count == len(removable) and all(path.exists() for path in removable)
    assert not journal.exists()
    count, _ = retire_group(repo, assets, candidate, backed, manifests, journal, apply=True)
    assert count == len(removable) and all(not path.exists() for path in removable)
    assert all(path.exists() for path in retained)
    assert marker_matches(candidate)
    assert checked_retirement(candidate.plan.video_path, candidate.metadata['files']['movie.mp4'], candidate.receipt).video_id == 'video-id'
    assert retire_group(repo, assets, candidate, backed, manifests, journal, apply=True) == (0, 0)


def test_review_hold_and_changed_master_prevent_deletion(tmp_path: Path) -> None:
    repo, assets, candidate, backed, manifests, removable, _ = make_fixture(tmp_path)
    journal = tmp_path / 'retirement.jsonl'
    hold = put(repo / 'reports/level-1/visual-review-test.json', json.dumps({'groups': {'1700-1700': {'upload_hold': True}}}).encode())
    with pytest.raises(ValueError, match='review hold'):
        retire_group(repo, assets, candidate, backed, manifests, journal, apply=True)
    assert all(path.exists() for path in removable)
    hold.unlink()
    removable[1].write_bytes(b'changed master')
    with pytest.raises(ValueError, match='master differs'):
        retire_group(repo, assets, candidate, backed, manifests, journal, apply=True)
    assert all(path.exists() for path in removable) and not journal.exists()


def test_retirement_removes_only_exact_unshared_generated_originals(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    repo, assets, candidate, backed, manifests, removable, retained = make_fixture(tmp_path)
    generated = tmp_path / 'generated_images'
    monkeypatch.setattr(retire_completed_media, 'GENERATED_IMAGES_ROOT', generated)
    staged = removable[3]
    original = put(generated / 'run/exec-first.png', staged.read_bytes())
    put(staged.with_suffix('.source.txt'), f'{staged.name}\t{digest(staged)}\t{original}\n'.encode())

    shared_copy = put(staged.with_name('s02.png'), b'shared image')
    shared = put(generated / 'run/exec-shared.png', shared_copy.read_bytes())
    put(shared_copy.with_suffix('.source.txt'),
        f'{shared_copy.name}\t{digest(shared_copy)}\t{shared}\n'.encode())
    other = put(staged.parent.parent / '1699/s02.png', shared_copy.read_bytes())
    put(other.with_suffix('.source.txt'), f'{other.name}\t{digest(other)}\t{shared}\n'.encode())

    changed_copy = put(staged.with_name('s03.png'), b'scene before revision')
    changed = put(generated / 'run/exec-changed.png', b'a different image now')
    put(changed_copy.with_suffix('.source.txt'),
        f'{changed_copy.name}\t{digest(changed_copy)}\t{changed}\n'.encode())

    external_copy = put(staged.with_name('s04.png'), b'outside the generation cache')
    external = put(tmp_path / 'other.png', external_copy.read_bytes())
    put(external_copy.with_suffix('.source.txt'),
        f'{external_copy.name}\t{digest(external_copy)}\t{external}\n'.encode())

    journal = tmp_path / 'retirement.jsonl'
    count, _ = retire_group(repo, assets, candidate, backed, manifests, journal, apply=False)
    assert count == len(removable) + 4 and original.exists()
    applied, _ = retire_group(repo, assets, candidate, backed, manifests, journal, apply=True)
    assert applied == count and not original.exists()
    assert shared.exists() and other.exists() and changed.exists() and external.exists()
    assert all(path.exists() for path in retained)
