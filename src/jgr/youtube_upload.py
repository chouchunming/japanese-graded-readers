from __future__ import annotations

import hashlib
import importlib
import json
import os
import random
import re
import tempfile
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from typing import Any, Literal, Protocol, cast

DEFAULT_CHANNEL_ID = "UCXFj9stQjZbQk-qlcUQBvUw"
YOUTUBE_SCOPE = "https://www.googleapis.com/auth/youtube.force-ssl"
TRANSIENT_HTTP_STATUSES = frozenset({500, 502, 503, 504})
PrivacyStatus = Literal["private", "unlisted", "public"]


@dataclass(frozen=True)
class CaptionUpload:
    language: str
    display_name: str
    path: Path


@dataclass(frozen=True)
class UploadBundle:
    book_id: str
    artifact_version: str
    bundle_dir: Path
    video_path: Path
    thumbnail_path: Path
    captions: tuple[CaptionUpload, ...]
    title: str
    description: str
    fingerprint: str


@dataclass(frozen=True)
class RemoteVideo:
    video_id: str
    channel_id: str
    title: str
    description: str
    category_id: str
    privacy_status: str
    self_declared_made_for_kids: bool
    has_custom_thumbnail: bool
    caption_languages: tuple[str, ...]


@dataclass(frozen=True)
class UploadReceipt:
    bundle_fingerprint: str
    expected_channel_id: str
    privacy_status: str
    video_id: str
    thumbnail_set: bool
    captions: dict[str, str]
    complete: bool
    schema_version: int = 1


class YouTubeGateway(Protocol):
    def authenticated_channel_id(self) -> str: ...

    def insert_video(
        self,
        plan: UploadBundle,
        *,
        privacy_status: str,
        notify_subscribers: bool,
    ) -> str: ...

    def set_thumbnail(self, video_id: str, path: Path) -> None: ...

    def ensure_caption(
        self,
        video_id: str,
        caption: CaptionUpload,
        fingerprint: str,
    ) -> str: ...

    def read_back(self, video_id: str) -> RemoteVideo: ...


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _require_regular_nonsymlink(path: Path) -> None:
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"Expected a regular nonsymlink file: {path}")


def load_upload_bundle(bundle_dir: Path) -> UploadBundle:
    """Load and cryptographically verify one exact eight-file upload bundle."""

    bundle_dir = bundle_dir.expanduser()
    if bundle_dir.is_symlink() or not bundle_dir.is_dir():
        raise ValueError(f"Expected a regular nonsymlink directory: {bundle_dir}")

    children = list(bundle_dir.iterdir())
    if len(children) != 8:
        raise ValueError(f"Upload bundle must contain exactly 8 files; found {len(children)}")
    for child in children:
        _require_regular_nonsymlink(child)

    video_candidates = [path for path in children if re.fullmatch(r"\d{4}-final-v\d+\.mp4", path.name)]
    if len(video_candidates) != 1:
        raise ValueError("Upload bundle must contain exactly one versioned final MP4")
    video_match = re.fullmatch(r"(?P<book>\d{4})-final-(?P<version>v\d+)\.mp4", video_candidates[0].name)
    assert video_match is not None
    book_id = video_match.group("book")
    artifact_version = video_match.group("version")

    expected_names = {
        f"{book_id}-final-{artifact_version}.mp4",
        f"{book_id}-ja-{artifact_version}.srt",
        f"{book_id}-thumbnail-{artifact_version}.jpg",
        f"{book_id}-zh-TW-{artifact_version}.srt",
        "checksums.sha256",
        "description.txt",
        "title.txt",
        "upload-checklist.md",
    }
    actual_names = {path.name for path in children}
    if actual_names != expected_names:
        missing = sorted(expected_names - actual_names)
        extra = sorted(actual_names - expected_names)
        raise ValueError(f"Upload bundle inventory mismatch; missing={missing}, extra={extra}")

    checksum_path = bundle_dir / "checksums.sha256"
    checksum_entries: dict[str, str] = {}
    for line in checksum_path.read_text(encoding="utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64})  ([^/]+)", line)
        if match is None:
            raise ValueError(f"Invalid checksum line: {line!r}")
        digest, filename = match.groups()
        if filename in checksum_entries:
            raise ValueError(f"Duplicate checksum entry: {filename}")
        checksum_entries[filename] = digest

    protected_names = expected_names - {"checksums.sha256"}
    if set(checksum_entries) != protected_names:
        raise ValueError("Checksum inventory does not exactly cover the seven payload files")
    for filename, expected_digest in checksum_entries.items():
        if _sha256(bundle_dir / filename) != expected_digest:
            raise ValueError(f"Upload bundle checksum mismatch: {filename}")

    title = (bundle_dir / "title.txt").read_text(encoding="utf-8").rstrip("\n")
    if not title or "\n" in title or "\r" in title:
        raise ValueError("title.txt must contain exactly one non-empty line")
    description = (bundle_dir / "description.txt").read_text(encoding="utf-8").rstrip("\n")
    if not description:
        raise ValueError("description.txt must not be empty")

    return UploadBundle(
        book_id=book_id,
        artifact_version=artifact_version,
        bundle_dir=bundle_dir.resolve(),
        video_path=(bundle_dir / f"{book_id}-final-{artifact_version}.mp4").resolve(),
        thumbnail_path=(bundle_dir / f"{book_id}-thumbnail-{artifact_version}.jpg").resolve(),
        captions=(
            CaptionUpload(
                language="ja",
                display_name="日本語",
                path=(bundle_dir / f"{book_id}-ja-{artifact_version}.srt").resolve(),
            ),
            CaptionUpload(
                language="zh-TW",
                display_name="繁體中文",
                path=(bundle_dir / f"{book_id}-zh-TW-{artifact_version}.srt").resolve(),
            ),
        ),
        title=title,
        description=description,
        fingerprint=_sha256(checksum_path),
    )


def resolve_client_secrets(path: Path) -> Path:
    """Resolve and validate one OAuth Desktop app client-secrets JSON file."""

    candidate = path.expanduser()
    if candidate.is_symlink():
        raise ValueError(f"OAuth client path must not be a symlink: {candidate}")
    if candidate.is_dir():
        matches = sorted(item for item in candidate.glob("*.json") if item.is_file() and not item.is_symlink())
        if len(matches) != 1:
            raise ValueError(
                f"OAuth client directory must contain exactly one regular JSON file; found {len(matches)}"
            )
        candidate = matches[0]
    _require_regular_nonsymlink(candidate)

    try:
        document = json.loads(candidate.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"OAuth client secrets file is not valid JSON: {candidate}") from error
    installed = document.get("installed") if isinstance(document, dict) else None
    required = {"client_id", "client_secret", "auth_uri", "token_uri", "redirect_uris"}
    if not isinstance(installed, dict) or not required.issubset(installed):
        raise ValueError("OAuth Client ID must be configured as a Desktop app")
    return candidate.resolve()


def build_video_body(plan: UploadBundle, *, privacy_status: PrivacyStatus) -> dict[str, Any]:
    return {
        "snippet": {
            "title": plan.title,
            "description": plan.description,
            "categoryId": "27",
        },
        "status": {
            "privacyStatus": privacy_status,
            "selfDeclaredMadeForKids": False,
        },
    }


def _http_status(error: BaseException) -> int | None:
    response = getattr(error, "resp", None)
    status = getattr(response, "status", None)
    return status if isinstance(status, int) else None


def _is_transient(error: BaseException) -> bool:
    return isinstance(error, OSError) or _http_status(error) in TRANSIENT_HTTP_STATUSES


def resumable_upload(
    request: Any,
    *,
    max_retries: int = 10,
    sleep: Callable[[float], None] = time.sleep,
    random_value: Callable[[], float] = random.random,
) -> dict[str, Any]:
    """Complete a resumable Google upload with bounded exponential backoff."""

    retries = 0
    while True:
        try:
            _, response = request.next_chunk(num_retries=0)
        except BaseException as error:
            if not _is_transient(error) or retries >= max_retries:
                raise
            retries += 1
            sleep(random_value() * (2**retries))
            continue
        if response is not None:
            if not isinstance(response, dict):
                raise ValueError("YouTube upload returned an unexpected response")
            return cast(dict[str, Any], response)


def _receipt_from_json(data: object) -> UploadReceipt:
    if not isinstance(data, dict):
        raise TypeError("Upload receipt must be a JSON object")
    try:
        receipt = UploadReceipt(
            bundle_fingerprint=str(data["bundle_fingerprint"]),
            expected_channel_id=str(data["expected_channel_id"]),
            privacy_status=str(data["privacy_status"]),
            video_id=str(data["video_id"]),
            thumbnail_set=bool(data["thumbnail_set"]),
            captions={str(key): str(value) for key, value in dict(data["captions"]).items()},
            complete=bool(data["complete"]),
            schema_version=int(data.get("schema_version", 1)),
        )
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError("Upload receipt has an invalid schema") from error
    if receipt.schema_version != 1:
        raise ValueError(f"Unsupported upload receipt schema: {receipt.schema_version}")
    return receipt


def read_receipt(path: Path) -> UploadReceipt | None:
    if not path.exists() and not path.is_symlink():
        return None
    if path.is_symlink():
        raise ValueError(f"Upload receipt must not be a symlink: {path}")
    _require_regular_nonsymlink(path)
    try:
        return _receipt_from_json(json.loads(path.read_text(encoding="utf-8")))
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"Upload receipt is not valid JSON: {path}") from error


def _atomic_owner_only_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_symlink():
        raise ValueError(f"Refusing to replace symlink: {path}")
    if path.exists() and not path.is_file():
        raise ValueError(f"Expected a regular receipt/token file: {path}")
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        os.fchmod(descriptor, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
        os.chmod(path, 0o600)
    except BaseException:
        try:
            os.close(descriptor)
        except OSError:
            pass
        temporary.unlink(missing_ok=True)
        raise


def write_receipt(path: Path, receipt: UploadReceipt) -> None:
    serialized = json.dumps(asdict(receipt), ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    _atomic_owner_only_text(path, serialized)


def _validate_receipt(
    receipt: UploadReceipt,
    *,
    plan: UploadBundle,
    expected_channel_id: str,
    privacy_status: str,
) -> None:
    if receipt.bundle_fingerprint != plan.fingerprint:
        raise ValueError("Upload receipt fingerprint does not match this bundle")
    if receipt.expected_channel_id != expected_channel_id:
        raise ValueError("Upload receipt channel does not match the expected channel")
    if receipt.privacy_status != privacy_status:
        raise ValueError("Upload receipt privacy status does not match this run")


def _validate_remote(
    remote: RemoteVideo,
    *,
    plan: UploadBundle,
    expected_channel_id: str,
    privacy_status: str,
) -> None:
    mismatches: list[str] = []
    if remote.channel_id != expected_channel_id:
        mismatches.append("channel")
    if remote.title != plan.title:
        mismatches.append("title")
    if remote.description != plan.description:
        mismatches.append("description")
    if remote.category_id != "27":
        mismatches.append("category")
    if remote.privacy_status != privacy_status:
        mismatches.append("privacy")
    if remote.self_declared_made_for_kids:
        mismatches.append("made-for-kids")
    if not remote.has_custom_thumbnail:
        mismatches.append("thumbnail")
    missing_captions = {caption.language for caption in plan.captions} - set(remote.caption_languages)
    if missing_captions:
        mismatches.append(f"captions {sorted(missing_captions)}")
    if mismatches:
        raise ValueError(f"YouTube remote read-back mismatch: {', '.join(mismatches)}")


def upload_bundle(
    plan: UploadBundle,
    *,
    gateway: YouTubeGateway,
    receipt_path: Path,
    expected_channel_id: str,
    privacy_status: PrivacyStatus,
    notify_subscribers: bool,
) -> UploadReceipt:
    """Upload or resume one bundle and confirm the resulting remote state."""

    authenticated_channel = gateway.authenticated_channel_id()
    if authenticated_channel != expected_channel_id:
        raise ValueError(
            "Authenticated YouTube channel does not match the expected channel: "
            f"expected {expected_channel_id}, got {authenticated_channel}"
        )

    receipt = read_receipt(receipt_path)
    if receipt is not None:
        _validate_receipt(
            receipt,
            plan=plan,
            expected_channel_id=expected_channel_id,
            privacy_status=privacy_status,
        )
    else:
        video_id = gateway.insert_video(
            plan,
            privacy_status=privacy_status,
            notify_subscribers=notify_subscribers,
        )
        receipt = UploadReceipt(
            bundle_fingerprint=plan.fingerprint,
            expected_channel_id=expected_channel_id,
            privacy_status=privacy_status,
            video_id=video_id,
            thumbnail_set=False,
            captions={},
            complete=False,
        )
        write_receipt(receipt_path, receipt)

    if not receipt.thumbnail_set:
        gateway.set_thumbnail(receipt.video_id, plan.thumbnail_path)
        receipt = replace(receipt, thumbnail_set=True, complete=False)
        write_receipt(receipt_path, receipt)

    for caption in plan.captions:
        if caption.language in receipt.captions:
            continue
        caption_id = gateway.ensure_caption(receipt.video_id, caption, plan.fingerprint)
        captions = {**receipt.captions, caption.language: caption_id}
        receipt = replace(receipt, captions=captions, complete=False)
        write_receipt(receipt_path, receipt)

    remote = gateway.read_back(receipt.video_id)
    _validate_remote(
        remote,
        plan=plan,
        expected_channel_id=expected_channel_id,
        privacy_status=privacy_status,
    )
    receipt = replace(receipt, complete=True)
    write_receipt(receipt_path, receipt)
    return receipt


def _execute_with_backoff(request: Any, *, max_retries: int = 10) -> dict[str, Any]:
    retries = 0
    while True:
        try:
            response = request.execute(num_retries=0)
        except BaseException as error:
            if not _is_transient(error) or retries >= max_retries:
                raise
            retries += 1
            time.sleep(random.random() * (2**retries))
            continue
        if not isinstance(response, dict):
            raise TypeError("YouTube API returned an unexpected response")
        return cast(dict[str, Any], response)


class GoogleYouTubeGateway:
    """Thin adapter around the official Google API client."""

    def __init__(self, service: Any) -> None:
        self._service = service

    def authenticated_channel_id(self) -> str:
        response = _execute_with_backoff(self._service.channels().list(part="id", mine=True))
        items = response.get("items", [])
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise ValueError("OAuth account must own exactly one accessible YouTube channel")
        channel_id = items[0].get("id")
        if not isinstance(channel_id, str) or not channel_id:
            raise ValueError("YouTube channel lookup did not return a channel ID")
        return channel_id

    def insert_video(
        self,
        plan: UploadBundle,
        *,
        privacy_status: str,
        notify_subscribers: bool,
    ) -> str:
        media_class = importlib.import_module("googleapiclient.http").MediaFileUpload
        media = media_class(
            str(plan.video_path),
            mimetype="video/mp4",
            chunksize=8 * 1024 * 1024,
            resumable=True,
        )
        body = build_video_body(plan, privacy_status=cast(PrivacyStatus, privacy_status))
        request = self._service.videos().insert(
            part="snippet,status",
            body=body,
            media_body=media,
            notifySubscribers=notify_subscribers,
        )
        response = resumable_upload(request)
        video_id = response.get("id")
        if not isinstance(video_id, str) or not video_id:
            raise ValueError("YouTube video upload did not return a video ID")
        return video_id

    def set_thumbnail(self, video_id: str, path: Path) -> None:
        media_class = importlib.import_module("googleapiclient.http").MediaFileUpload
        media = media_class(str(path), mimetype="image/jpeg", resumable=False)
        _execute_with_backoff(self._service.thumbnails().set(videoId=video_id, media_body=media))

    def ensure_caption(
        self,
        video_id: str,
        caption: CaptionUpload,
        fingerprint: str,
    ) -> str:
        deterministic_name = f"JGR {caption.language} {fingerprint[:12]}"
        existing = _execute_with_backoff(
            self._service.captions().list(part="id,snippet", videoId=video_id)
        )
        for item in existing.get("items", []):
            if not isinstance(item, dict):
                continue
            snippet = item.get("snippet", {})
            if (
                isinstance(snippet, dict)
                and snippet.get("language") == caption.language
                and snippet.get("name") == deterministic_name
                and isinstance(item.get("id"), str)
            ):
                return cast(str, item["id"])

        media_class = importlib.import_module("googleapiclient.http").MediaFileUpload
        media = media_class(
            str(caption.path),
            mimetype="application/octet-stream",
            resumable=True,
        )
        request = self._service.captions().insert(
            part="snippet",
            body={
                "snippet": {
                    "videoId": video_id,
                    "language": caption.language,
                    "name": deterministic_name,
                    "isDraft": False,
                }
            },
            media_body=media,
        )
        response = resumable_upload(request)
        caption_id = response.get("id")
        if not isinstance(caption_id, str) or not caption_id:
            raise ValueError(f"YouTube caption upload did not return an ID for {caption.language}")
        return caption_id

    def read_back(self, video_id: str) -> RemoteVideo:
        response = _execute_with_backoff(
            self._service.videos().list(part="snippet,status", id=video_id)
        )
        items = response.get("items", [])
        if not isinstance(items, list) or len(items) != 1 or not isinstance(items[0], dict):
            raise ValueError(f"YouTube remote read-back could not find video {video_id}")
        item = items[0]
        snippet = item.get("snippet", {})
        status = item.get("status", {})
        if not isinstance(snippet, dict) or not isinstance(status, dict):
            raise TypeError("YouTube remote video has an invalid response shape")
        captions = _execute_with_backoff(
            self._service.captions().list(part="snippet", videoId=video_id)
        )
        languages = sorted(
            {
                caption_snippet["language"]
                for caption in captions.get("items", [])
                if isinstance(caption, dict)
                and isinstance((caption_snippet := caption.get("snippet")), dict)
                and isinstance(caption_snippet.get("language"), str)
            }
        )
        thumbnails = snippet.get("thumbnails", {})
        return RemoteVideo(
            video_id=video_id,
            channel_id=str(snippet.get("channelId", "")),
            title=str(snippet.get("title", "")),
            description=str(snippet.get("description", "")),
            category_id=str(snippet.get("categoryId", "")),
            privacy_status=str(status.get("privacyStatus", "")),
            self_declared_made_for_kids=bool(status.get("selfDeclaredMadeForKids", False)),
            has_custom_thumbnail=isinstance(thumbnails, dict) and bool(thumbnails),
            caption_languages=tuple(languages),
        )


def authorize_youtube(client_secrets: Path, token_path: Path) -> GoogleYouTubeGateway:
    """Authorize a Desktop OAuth client and return an authenticated API gateway."""

    credentials_module = importlib.import_module("google.oauth2.credentials")
    requests_module = importlib.import_module("google.auth.transport.requests")
    flow_module = importlib.import_module("google_auth_oauthlib.flow")
    discovery_module = importlib.import_module("googleapiclient.discovery")

    credentials: Any | None = None
    if token_path.exists() or token_path.is_symlink():
        if token_path.is_symlink():
            raise ValueError(f"OAuth token file must not be a symlink: {token_path}")
        _require_regular_nonsymlink(token_path)
        credentials = credentials_module.Credentials.from_authorized_user_file(
            str(token_path), [YOUTUBE_SCOPE]
        )
    if credentials is not None and credentials.expired and credentials.refresh_token:
        credentials.refresh(requests_module.Request())
    if credentials is None or not credentials.valid:
        flow = flow_module.InstalledAppFlow.from_client_secrets_file(
            str(client_secrets), [YOUTUBE_SCOPE]
        )
        credentials = flow.run_local_server(host="localhost", port=0, open_browser=True)
    _atomic_owner_only_text(token_path, credentials.to_json() + "\n")
    service = discovery_module.build("youtube", "v3", credentials=credentials, cache_discovery=False)
    return GoogleYouTubeGateway(service)
