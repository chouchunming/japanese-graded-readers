from __future__ import annotations

import hashlib
import json
import stat
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest

from jgr.youtube_upload import (
    DEFAULT_CHANNEL_ID,
    RemoteVideo,
    UploadReceipt,
    build_video_body,
    load_upload_bundle,
    read_receipt,
    resolve_client_secrets,
    resumable_upload,
    upload_bundle,
    write_receipt,
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _make_bundle(tmp_path: Path) -> Path:
    bundle = tmp_path / "output/youtube/batch-0001/0004-coffee-o-kudasai/v8"
    bundle.mkdir(parents=True)
    payloads = {
        "0004-final-v8.mp4": b"final-video",
        "0004-ja-v8.srt": b"1\n00:00:00,000 --> 00:00:01,000\nJapanese\n",
        "0004-thumbnail-v8.jpg": b"jpeg-thumbnail",
        "0004-zh-TW-v8.srt": b"1\n00:00:00,000 --> 00:00:01,000\nTraditional Chinese\n",
        "description.txt": b"Public description.\n",
        "title.txt": b"Japanese Graded Reader 0004\n",
        "upload-checklist.md": b"Visibility: public\n",
    }
    for name, payload in payloads.items():
        (bundle / name).write_bytes(payload)
    checksum_lines = [
        f"{_sha256(bundle / name)}  {name}" for name in sorted(payloads)
    ]
    (bundle / "checksums.sha256").write_text(
        "\n".join(checksum_lines) + "\n",
        encoding="utf-8",
    )
    return bundle


def _client_secrets(path: Path) -> None:
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "test.apps.googleusercontent.com",
                    "client_secret": "test-secret",
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token",
                    "redirect_uris": ["http://localhost"],
                }
            }
        ),
        encoding="utf-8",
    )


def test_load_upload_bundle_verifies_complete_inventory(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)

    plan = load_upload_bundle(bundle)

    assert plan.book_id == "0004"
    assert plan.artifact_version == "v8"
    assert plan.title == "Japanese Graded Reader 0004"
    assert plan.description == "Public description."
    assert plan.video_path.name == "0004-final-v8.mp4"
    assert plan.thumbnail_path.name == "0004-thumbnail-v8.jpg"
    assert [(caption.language, caption.path.name) for caption in plan.captions] == [
        ("ja", "0004-ja-v8.srt"),
        ("zh-TW", "0004-zh-TW-v8.srt"),
    ]
    assert plan.fingerprint == _sha256(bundle / "checksums.sha256")


def test_load_upload_bundle_rejects_checksum_drift(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    (bundle / "description.txt").write_text("changed\n", encoding="utf-8")

    with pytest.raises(ValueError, match="checksum"):
        load_upload_bundle(bundle)


def test_load_upload_bundle_rejects_symlink(tmp_path: Path) -> None:
    bundle = _make_bundle(tmp_path)
    title = bundle / "title.txt"
    title.unlink()
    title.symlink_to(bundle / "description.txt")

    with pytest.raises(ValueError, match="regular nonsymlink"):
        load_upload_bundle(bundle)


def test_resolve_client_secrets_accepts_directory_with_one_installed_client(
    tmp_path: Path,
) -> None:
    credential_dir = tmp_path / "oauth"
    credential_dir.mkdir()
    expected = credential_dir / "client.json"
    _client_secrets(expected)

    assert resolve_client_secrets(credential_dir) == expected.resolve()


def test_resolve_client_secrets_rejects_ambiguous_directory(tmp_path: Path) -> None:
    credential_dir = tmp_path / "oauth"
    credential_dir.mkdir()
    _client_secrets(credential_dir / "one.json")
    _client_secrets(credential_dir / "two.json")

    with pytest.raises(ValueError, match="exactly one"):
        resolve_client_secrets(credential_dir)


def test_resolve_client_secrets_rejects_web_client(tmp_path: Path) -> None:
    credential = tmp_path / "client.json"
    credential.write_text(json.dumps({"web": {"client_id": "wrong"}}), encoding="utf-8")

    with pytest.raises(ValueError, match="Desktop app"):
        resolve_client_secrets(credential)


def test_build_video_body_sets_explicit_safety_metadata(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))

    body = build_video_body(plan, privacy_status="public")

    assert body == {
        "snippet": {
            "title": "Japanese Graded Reader 0004",
            "description": "Public description.",
            "categoryId": "27",
        },
        "status": {
            "privacyStatus": "public",
            "selfDeclaredMadeForKids": False,
        },
    }


class _Response:
    def __init__(self, status: int) -> None:
        self.status = status


class _TransientError(Exception):
    def __init__(self, status: int) -> None:
        self.resp = _Response(status)


class _ResumableRequest:
    def __init__(self, outcomes: list[object]) -> None:
        self.outcomes = outcomes
        self.calls = 0

    def next_chunk(self, *, num_retries: int = 0) -> tuple[None, object | None]:
        assert num_retries == 0
        outcome = self.outcomes[self.calls]
        self.calls += 1
        if isinstance(outcome, BaseException):
            raise outcome
        return None, outcome


def test_resumable_upload_retries_transient_errors() -> None:
    request = _ResumableRequest([_TransientError(503), None, {"id": "video-123"}])
    delays: list[float] = []

    response = resumable_upload(
        request,
        max_retries=3,
        sleep=delays.append,
        random_value=lambda: 0.5,
    )

    assert response == {"id": "video-123"}
    assert request.calls == 3
    assert delays == [1.0]


def test_resumable_upload_does_not_retry_permanent_error() -> None:
    request = _ResumableRequest([_TransientError(400)])

    with pytest.raises(_TransientError):
        resumable_upload(request, sleep=lambda _: None, random_value=lambda: 0.0)


def test_receipt_round_trip_is_owner_only_and_rejects_symlink(tmp_path: Path) -> None:
    path = tmp_path / "receipts/0004-v8.json"
    receipt = UploadReceipt(
        bundle_fingerprint="abc",
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        video_id="video-123",
        thumbnail_set=True,
        captions={"ja": "caption-ja", "zh-TW": "caption-zh"},
        complete=True,
    )

    write_receipt(path, receipt)

    assert read_receipt(path) == receipt
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
    path.unlink()
    path.symlink_to(tmp_path / "elsewhere.json")
    with pytest.raises(ValueError, match="symlink"):
        write_receipt(path, receipt)


class _FakeGateway:
    def __init__(self, plan: Any, *, channel_id: str = DEFAULT_CHANNEL_ID) -> None:
        self.plan = plan
        self.channel_id = channel_id
        self.insert_calls = 0
        self.thumbnail_calls = 0
        self.caption_calls: list[str] = []

    def authenticated_channel_id(self) -> str:
        return self.channel_id

    def insert_video(self, plan: Any, *, privacy_status: str, notify_subscribers: bool) -> str:
        assert plan == self.plan
        assert privacy_status == "public"
        assert notify_subscribers is False
        self.insert_calls += 1
        return "video-123"

    def set_thumbnail(self, video_id: str, path: Path) -> None:
        assert video_id == "video-123"
        assert path == self.plan.thumbnail_path
        self.thumbnail_calls += 1

    def ensure_caption(self, video_id: str, caption: Any, fingerprint: str) -> str:
        assert video_id == "video-123"
        assert fingerprint == self.plan.fingerprint
        self.caption_calls.append(caption.language)
        return f"caption-{caption.language}"

    def read_back(self, video_id: str) -> RemoteVideo:
        assert video_id == "video-123"
        return RemoteVideo(
            video_id=video_id,
            channel_id=self.channel_id,
            title=self.plan.title,
            description=self.plan.description,
            category_id="27",
            privacy_status="public",
            self_declared_made_for_kids=False,
            has_custom_thumbnail=True,
            caption_languages=("ja", "zh-TW"),
        )


def test_upload_bundle_writes_receipt_and_reuses_video_id(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    receipt_path = tmp_path / "receipts/0004-v8.json"
    gateway = _FakeGateway(plan)

    first = upload_bundle(
        plan,
        gateway=gateway,
        receipt_path=receipt_path,
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        notify_subscribers=False,
    )
    second = upload_bundle(
        plan,
        gateway=gateway,
        receipt_path=receipt_path,
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        notify_subscribers=False,
    )

    assert first == second
    assert first.video_id == "video-123"
    assert first.complete is True
    assert gateway.insert_calls == 1
    assert gateway.thumbnail_calls == 1
    assert gateway.caption_calls == ["ja", "zh-TW"]


def test_upload_bundle_resumes_partial_receipt_without_new_video(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    receipt_path = tmp_path / "receipts/0004-v8.json"
    write_receipt(
        receipt_path,
        UploadReceipt(
            bundle_fingerprint=plan.fingerprint,
            expected_channel_id=DEFAULT_CHANNEL_ID,
            privacy_status="public",
            video_id="video-123",
            thumbnail_set=False,
            captions={},
            complete=False,
        ),
    )
    gateway = _FakeGateway(plan)

    result = upload_bundle(
        plan,
        gateway=gateway,
        receipt_path=receipt_path,
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        notify_subscribers=False,
    )

    assert result.complete is True
    assert gateway.insert_calls == 0
    assert gateway.thumbnail_calls == 1
    assert gateway.caption_calls == ["ja", "zh-TW"]


def test_upload_bundle_fails_before_insert_for_wrong_channel(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    gateway = _FakeGateway(plan, channel_id="wrong-channel")

    with pytest.raises(ValueError, match="channel"):
        upload_bundle(
            plan,
            gateway=gateway,
            receipt_path=tmp_path / "receipt.json",
            expected_channel_id=DEFAULT_CHANNEL_ID,
            privacy_status="public",
            notify_subscribers=False,
        )

    assert gateway.insert_calls == 0


def test_upload_bundle_rejects_receipt_for_different_bundle(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    receipt_path = tmp_path / "receipt.json"
    receipt = UploadReceipt(
        bundle_fingerprint="different",
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        video_id="video-123",
        thumbnail_set=False,
        captions={},
        complete=False,
    )
    write_receipt(receipt_path, receipt)

    with pytest.raises(ValueError, match="fingerprint"):
        upload_bundle(
            plan,
            gateway=_FakeGateway(plan),
            receipt_path=receipt_path,
            expected_channel_id=DEFAULT_CHANNEL_ID,
            privacy_status="public",
            notify_subscribers=False,
        )


def test_upload_bundle_rejects_receipt_visibility_change(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    receipt_path = tmp_path / "receipt.json"
    receipt = UploadReceipt(
        bundle_fingerprint=plan.fingerprint,
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="unlisted",
        video_id="video-123",
        thumbnail_set=False,
        captions={},
        complete=False,
    )
    write_receipt(receipt_path, receipt)

    with pytest.raises(ValueError, match="privacy"):
        upload_bundle(
            plan,
            gateway=_FakeGateway(plan),
            receipt_path=receipt_path,
            expected_channel_id=DEFAULT_CHANNEL_ID,
            privacy_status="public",
            notify_subscribers=False,
        )


def test_completed_receipt_still_requires_matching_remote_readback(tmp_path: Path) -> None:
    plan = load_upload_bundle(_make_bundle(tmp_path))
    receipt_path = tmp_path / "receipt.json"
    gateway = _FakeGateway(plan)
    result = upload_bundle(
        plan,
        gateway=gateway,
        receipt_path=receipt_path,
        expected_channel_id=DEFAULT_CHANNEL_ID,
        privacy_status="public",
        notify_subscribers=False,
    )
    write_receipt(receipt_path, replace(result, complete=True))
    gateway.channel_id = "wrong-channel"

    with pytest.raises(ValueError, match="channel"):
        upload_bundle(
            plan,
            gateway=gateway,
            receipt_path=receipt_path,
            expected_channel_id=DEFAULT_CHANNEL_ID,
            privacy_status="public",
            notify_subscribers=False,
        )
