#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections.abc import Sequence
from pathlib import Path

from jgr.youtube_upload import (
    DEFAULT_CHANNEL_ID,
    authorize_youtube,
    load_upload_bundle,
    resolve_client_secrets,
    upload_bundle,
)


def _default_token_path() -> Path:
    return Path.home() / "Library/Application Support/JapaneseGradedReaders/youtube-token.json"


def _default_receipt_path(bundle_dir: Path, book_id: str, artifact_version: str) -> Path:
    resolved = bundle_dir.resolve()
    if len(resolved.parents) < 3:
        raise ValueError("Bundle path is too shallow to derive the receipt location")
    youtube_root = resolved.parents[2]
    batch_id = resolved.parent.parent.name
    return youtube_root / "receipts" / batch_id / f"{book_id}-{artifact_version}.json"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Validate, upload, or resume one verified Japanese graded-reader YouTube bundle."
    )
    parser.add_argument("bundle_dir", type=Path, help="Exact eight-file YouTube bundle directory")
    parser.add_argument(
        "--client-secrets",
        type=Path,
        required=True,
        help="Desktop OAuth Client ID JSON file or a directory containing exactly one JSON file",
    )
    parser.add_argument("--execute", action="store_true", help="Perform remote YouTube mutations")
    parser.add_argument(
        "--privacy-status",
        choices=("private", "unlisted", "public"),
        help="Required with --execute; never inferred from a checklist",
    )
    parser.add_argument("--expected-channel-id", default=DEFAULT_CHANNEL_ID)
    parser.add_argument("--token-file", type=Path, default=_default_token_path())
    parser.add_argument("--receipt-file", type=Path)
    parser.add_argument(
        "--notify-subscribers",
        action="store_true",
        help="Notify subscribers when YouTube permits it (default: disabled)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    plan = load_upload_bundle(args.bundle_dir)
    client_secrets = resolve_client_secrets(args.client_secrets)
    receipt_path = args.receipt_file or _default_receipt_path(
        args.bundle_dir, plan.book_id, plan.artifact_version
    )

    if not args.execute:
        print(
            json.dumps(
                {
                    "mode": "dry-run",
                    "book_id": plan.book_id,
                    "artifact_version": plan.artifact_version,
                    "bundle_dir": str(plan.bundle_dir),
                    "bundle_fingerprint": plan.fingerprint,
                    "title": plan.title,
                    "captions": [caption.language for caption in plan.captions],
                    "expected_channel_id": args.expected_channel_id,
                    "client_secrets_validated": str(client_secrets.parent),
                    "receipt_file": str(receipt_path),
                    "remote_mutations": False,
                },
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.privacy_status is None:
        parser.error("--privacy-status is required with --execute")
    gateway = authorize_youtube(client_secrets, args.token_file)
    receipt = upload_bundle(
        plan,
        gateway=gateway,
        receipt_path=receipt_path,
        expected_channel_id=args.expected_channel_id,
        privacy_status=args.privacy_status,
        notify_subscribers=args.notify_subscribers,
    )
    print(
        json.dumps(
            {
                "mode": "executed",
                "video_id": receipt.video_id,
                "complete": receipt.complete,
                "receipt_file": str(receipt_path),
            },
            indent=2,
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
