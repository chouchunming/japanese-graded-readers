from __future__ import annotations

import json
import shutil
import struct
import wave
from pathlib import Path
from types import SimpleNamespace, TracebackType
from typing import Self

import pytest
import yaml
from PIL import Image
from rich.text import Text
from test_curriculum_render import write_valid_project
from typer.testing import CliRunner

from jgr.cli import app
from jgr.io import load_book
from jgr.manifest import sha256_file
from jgr.media_config import FontBundle, load_video_profile
from jgr.models import BuildManifest, BuildState
from jgr.nemo import NemoSpeaker
from jgr.text_render import render_scene_frame
from jgr.youtube_bundle import YouTubeBundleResult

runner = CliRunner()
PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE = Path(__file__).parent / "fixtures" / "minimal-book"


def copy_fixture(destination: Path) -> Path:
    shutil.copytree(FIXTURE, destination)
    return destination


def make_semantically_invalid(book_dir: Path) -> None:
    path = book_dir / "book.yaml"
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["scenes"] = data["scenes"][:7]
    path.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8")


def test_curriculum_validate_emits_complete_success_payload(tmp_path: Path) -> None:
    project_root = write_valid_project(tmp_path)

    result = runner.invoke(
        app,
        ["curriculum", "validate", "--project-root", str(project_root), "--json"],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["valid"] is True
    assert payload["master_books"] == 1200
    assert payload["detailed_books"] == 100
    assert payload["errors"] == []


def test_curriculum_validate_returns_one_for_missing_batch(tmp_path: Path) -> None:
    project_root = write_valid_project(tmp_path)
    (project_root / "curriculum/level-0/batches/batch-0003-0021-0030.yaml").unlink()

    result = runner.invoke(
        app,
        ["curriculum", "validate", "--project-root", str(project_root), "--json"],
    )

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["valid"] is False
    assert "detail_file_missing" in {issue["code"] for issue in payload["errors"]}


def test_curriculum_generate_and_check_report_drift(tmp_path: Path) -> None:
    project_root = write_valid_project(tmp_path)
    generated = runner.invoke(
        app,
        ["curriculum", "generate", "--project-root", str(project_root), "--json"],
    )
    assert generated.exit_code == 0, generated.output
    assert json.loads(generated.stdout)["current"] is True

    master_path = project_root / "curriculum/level-0/generated/level-0-master.md"
    master_path.write_text("drift\n", encoding="utf-8")
    checked = runner.invoke(
        app,
        [
            "curriculum",
            "generate",
            "--project-root",
            str(project_root),
            "--check",
            "--json",
        ],
    )

    assert checked.exit_code == 1
    payload = json.loads(checked.stdout)
    assert payload["current"] is False
    assert payload["paths"] == [
        "curriculum/level-0/generated/level-0-master.md",
        "curriculum/level-0/generated/level-0-master.csv",
        "curriculum/level-0/generated/level-0-coverage-report.md",
    ]


def test_validate_emits_machine_readable_success(tmp_path: Path) -> None:
    book_dir = copy_fixture(tmp_path / "good")

    result = runner.invoke(app, ["validate", str(book_dir), "--json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["valid"] is True
    assert payload["errors"] == []


def test_validate_returns_one_for_invalid_book(tmp_path: Path) -> None:
    book_dir = copy_fixture(tmp_path / "bad")
    make_semantically_invalid(book_dir)

    result = runner.invoke(app, ["validate", str(book_dir), "--json"])

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["valid"] is False
    assert {issue["code"] for issue in payload["errors"]} == {
        "character_count_below_minimum",
        "scene_count_below_minimum",
    }


def test_export_lists_generated_relative_paths(tmp_path: Path) -> None:
    book_dir = copy_fixture(tmp_path / "book")

    result = runner.invoke(app, ["export", str(book_dir), "--json"])

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "book_id": "0001",
        "generated": [
            "narration.ja.txt",
            "script.ja.md",
            "storyboard.yaml",
            "translation.zh-TW.md",
            "vocabulary.md",
        ],
    }
    assert (book_dir / "script.ja.md").is_file()
    assert (book_dir / "vocabulary.md").is_file()


def test_schema_check_uses_explicit_project_root() -> None:
    result = runner.invoke(
        app,
        ["schema", "check", "--project-root", str(PROJECT_ROOT), "--json"],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {"schemas_current": True}


def test_batch_validate_fails_if_any_discovered_book_is_invalid(tmp_path: Path) -> None:
    batch_dir = tmp_path / "batch"
    copy_fixture(batch_dir / "0001-good")
    bad_dir = copy_fixture(batch_dir / "0002-bad")
    make_semantically_invalid(bad_dir)

    result = runner.invoke(app, ["batch", "validate", str(batch_dir), "--json"])

    assert result.exit_code == 1
    payload = json.loads(result.stdout)
    assert payload["valid"] is False
    assert [book["book_dir"] for book in payload["books"]] == ["0001-good", "0002-bad"]


def test_batch_export_check_detects_derived_file_drift(tmp_path: Path) -> None:
    batch_dir = tmp_path / "batch"
    book_dir = copy_fixture(batch_dir / "0001-good")
    first = runner.invoke(app, ["batch", "export", str(batch_dir), "--json"])
    assert first.exit_code == 0, first.output
    (book_dir / "script.ja.md").write_text("drift\n", encoding="utf-8")

    checked = runner.invoke(app, ["batch", "export", str(batch_dir), "--check", "--json"])

    assert checked.exit_code == 1
    assert json.loads(checked.stdout) == {
        "current": False,
        "drifted_books": ["0001-good"],
    }


def test_nemo_inspect_emits_immutable_speaker_ids(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc_value: BaseException | None,
            traceback: TracebackType | None,
        ) -> None:
            _ = (exc_type, exc_value, traceback)

        def engine_version(self) -> str:
            return "0.26.0"

        def speakers(self) -> tuple[NemoSpeaker, ...]:
            return (
                NemoSpeaker.model_validate(
                    {
                        "name": "女性1",
                        "speaker_uuid": "speaker-uuid-1",
                        "styles": [{"name": "ノーマル", "id": 101}],
                    }
                ),
            )

    def fake_create(base_url: str) -> FakeNemoClient:
        assert base_url == "http://127.0.0.1:50121"
        return FakeNemoClient()

    monkeypatch.setattr("jgr.cli.NemoClient.create", staticmethod(fake_create))

    result = runner.invoke(app, ["nemo", "inspect", "--json"])

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "base_url": "http://127.0.0.1:50121",
        "engine_version": "0.26.0",
        "speakers": [
            {
                "name": "女性1",
                "speaker_uuid": "speaker-uuid-1",
                "styles": [{"id": 101, "name": "ノーマル", "type": None}],
            }
        ],
    }


def test_audio_inspect_emits_machine_readable_wav_qa(tmp_path: Path) -> None:
    wav_path = tmp_path / "line.wav"
    with wave.open(str(wav_path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(24_000)
        writer.writeframes(struct.pack("<480h", *([1000, -1000] * 240)))

    result = runner.invoke(app, ["audio", "inspect", str(wav_path), "--json"])

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["path"] == str(wav_path)
    assert payload["channels"] == 1
    assert payload["sample_width_bytes"] == 2
    assert payload["sample_rate"] == 24_000
    assert payload["clipped"] is False


def test_render_scene_command_writes_a_ruby_frame(tmp_path: Path) -> None:
    book_dir = PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu"
    source = tmp_path / "images/0001/s01.webp"
    source.parent.mkdir(parents=True)
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source, format="WEBP")

    result = runner.invoke(
        app,
        [
            "render",
            "scene",
            str(book_dir),
            "s01",
            "s01-l01",
            "--artifact-root",
            str(tmp_path),
            "--project-root",
            str(PROJECT_ROOT),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["book_id"] == "0001"
    assert payload["line_id"] == "s01-l01"
    output = tmp_path / payload["path"]
    with Image.open(output) as rendered:
        assert rendered.size == (1920, 1080)


def test_render_scene_command_includes_level_start_romaji(tmp_path: Path) -> None:
    book_dir = PROJECT_ROOT / "books/level-start/batch-s0001/S0001-ohayo-gozaimasu"
    book = load_book(book_dir / "book.yaml")
    scene = book.scenes[0]
    source = tmp_path / scene.image
    source.parent.mkdir(parents=True)
    Image.new("RGB", (1920, 1080), "#89A9C2").save(source, format="WEBP")
    expected = render_scene_frame(
        scene, active_line_id=scene.lines[0].id, illustration_path=source,
        output_path=tmp_path / "expected.png",
        font_bundle=FontBundle.from_project_root(PROJECT_ROOT),
        profile=load_video_profile(PROJECT_ROOT / "config/video.yaml"),
        picture_first=True,
    )
    result = runner.invoke(
        app, ["render", "scene", str(book_dir), scene.id, scene.lines[0].id,
              "--artifact-root", str(tmp_path), "--project-root", str(PROJECT_ROOT), "--json"],
    )
    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout)["sha256"] == expected.sha256


def test_media_build_emits_private_relative_json(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    book_dir.mkdir(parents=True)
    artifact_root = tmp_path / "artifacts"
    preview_path = artifact_root / "video/0001/0001-preview-v4.mp4"
    final_path = artifact_root / "video/0001/0001-final-v4.mp4"
    thumbnail_path = artifact_root / "thumbnails/0001-v4.jpg"
    ja_subtitle_path = book_dir / "subtitles/v4/ja.srt"
    zh_tw_subtitle_path = book_dir / "subtitles/v4/zh-TW.srt"
    manifest_path = book_dir / "manifest-v4.json"
    for path, payload in (
        (preview_path, b"preview"),
        (final_path, b"final"),
        (thumbnail_path, b"thumbnail"),
        (ja_subtitle_path, b"ja"),
        (zh_tw_subtitle_path, b"zh-TW"),
        (manifest_path, b"manifest"),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(payload)

    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(
            self,
            exc_type: type[BaseException] | None,
            exc_value: BaseException | None,
            traceback: TracebackType | None,
        ) -> None:
            _ = (exc_type, exc_value, traceback)

    client = FakeNemoClient()

    def fake_create(base_url: str) -> FakeNemoClient:
        assert base_url == "http://127.0.0.1:50121"
        return client

    def fake_build_book_media(**kwargs: object) -> SimpleNamespace:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "artifact_version": "v4",
            "nemo_client": client,
        }
        return SimpleNamespace(
            book_id="0001",
            artifact_version="v4",
            preview_path=preview_path,
            final_path=final_path,
            thumbnail_path=thumbnail_path,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            qa_report=SimpleNamespace(
                passed=True,
                media=SimpleNamespace(duration_seconds=42.5),
            ),
            manifest=BuildManifest(
                schema_version=2,
                book_id="0001",
                artifact_version="v4",
                state=BuildState.FINAL_QC_PASSED,
            ),
        )

    monkeypatch.setattr("jgr.cli.NemoClient.create", staticmethod(fake_create))
    monkeypatch.setattr("jgr.cli.build_book_media", fake_build_book_media, raising=False)

    result = runner.invoke(
        app,
        [
            "media",
            "build",
            str(book_dir),
            "--artifact-root",
            str(artifact_root),
            "--artifact-version",
            "v4",
            "--base-url",
            "http://127.0.0.1:50121",
            "--project-root",
            str(project_root),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload == {
        "artifact_version": "v4",
        "book_id": "0001",
        "duration_seconds": 42.5,
        "final_path": "video/0001/0001-final-v4.mp4",
        "ja_subtitle_path": (
            "books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/ja.srt"
        ),
        "manifest_path": "books/level-0a/batch-0001/0001-asa-desu/manifest-v4.json",
        "preview_path": "video/0001/0001-preview-v4.mp4",
        "qa_passed": True,
        "sha256": {
            "final": sha256_file(final_path),
            "ja_subtitle": sha256_file(ja_subtitle_path),
            "manifest": sha256_file(manifest_path),
            "preview": sha256_file(preview_path),
            "thumbnail": sha256_file(thumbnail_path),
            "zh_tw_subtitle": sha256_file(zh_tw_subtitle_path),
        },
        "thumbnail_path": "thumbnails/0001-v4.jpg",
        "zh_tw_subtitle_path": (
            "books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/zh-TW.srt"
        ),
    }
    serialized = json.dumps(payload)
    assert str(project_root) not in serialized
    assert str(artifact_root) not in serialized
    assert "speaker_uuid" not in serialized


def test_documented_repo_relative_v5_media_invocation_resolves_from_project_root(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_root = tmp_path / "project"
    book_relative = Path("books/level-0a/batch-0001/0001-asa-desu")
    book_dir = project_root / book_relative
    book_dir.mkdir(parents=True)
    artifact_root = tmp_path / "artifacts"
    preview_path = artifact_root / "video/0001/0001-preview-v5.mp4"
    final_path = artifact_root / "video/0001/0001-final-v5.mp4"
    thumbnail_path = artifact_root / "thumbnails/0001-v5.jpg"
    ja_subtitle_path = book_dir / "subtitles/v5/ja.srt"
    zh_tw_subtitle_path = book_dir / "subtitles/v5/zh-TW.srt"
    manifest_path = book_dir / "manifest-v5.json"
    for path in (
        preview_path,
        final_path,
        thumbnail_path,
        ja_subtitle_path,
        zh_tw_subtitle_path,
        manifest_path,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(path.name.encode())

    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    client = FakeNemoClient()
    monkeypatch.setattr(
        "jgr.cli.NemoClient.create",
        staticmethod(lambda _base_url: client),
    )

    def fake_build_book_media(**kwargs: object) -> SimpleNamespace:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "artifact_version": "v5",
            "nemo_client": client,
        }
        return SimpleNamespace(
            book_id="0001",
            artifact_version="v5",
            preview_path=preview_path,
            final_path=final_path,
            thumbnail_path=thumbnail_path,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            qa_report=SimpleNamespace(
                passed=True,
                media=SimpleNamespace(duration_seconds=42.5),
            ),
        )

    monkeypatch.setattr("jgr.cli.build_book_media", fake_build_book_media)
    monkeypatch.chdir(project_root)

    result = runner.invoke(
        app,
        [
            "media",
            "build",
            book_relative.as_posix(),
            "--artifact-root",
            str(artifact_root),
            "--artifact-version",
            "v5",
            "--base-url",
            "http://127.0.0.1:50121",
            "--project-root",
            ".",
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["artifact_version"] == "v5"
    assert payload["manifest_path"] == f"{book_relative.as_posix()}/manifest-v5.json"


def test_cli_accepts_v6_and_passes_it_to_pipeline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    book_dir.mkdir(parents=True)
    artifact_root = tmp_path / "artifacts"
    preview_path = artifact_root / "video/0001/0001-preview-v6.mp4"
    final_path = artifact_root / "video/0001/0001-final-v6.mp4"
    thumbnail_path = artifact_root / "thumbnails/0001-v6.jpg"
    ja_subtitle_path = book_dir / "subtitles/v6/ja.srt"
    zh_tw_subtitle_path = book_dir / "subtitles/v6/zh-TW.srt"
    manifest_path = book_dir / "manifest-v6.json"
    for path in (
        preview_path,
        final_path,
        thumbnail_path,
        ja_subtitle_path,
        zh_tw_subtitle_path,
        manifest_path,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(path.name.encode())

    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    client = FakeNemoClient()
    monkeypatch.setattr(
        "jgr.cli.NemoClient.create",
        staticmethod(lambda _base_url: client),
    )

    def fake_build_book_media(**kwargs: object) -> SimpleNamespace:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "artifact_version": "v6",
            "nemo_client": client,
        }
        return SimpleNamespace(
            book_id="0001",
            artifact_version="v6",
            preview_path=preview_path,
            final_path=final_path,
            thumbnail_path=thumbnail_path,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            qa_report=SimpleNamespace(
                passed=True,
                media=SimpleNamespace(duration_seconds=42.5),
            ),
        )

    monkeypatch.setattr("jgr.cli.build_book_media", fake_build_book_media)

    result = runner.invoke(
        app,
        [
            "media",
            "build",
            str(book_dir),
            "--artifact-root",
            str(artifact_root),
            "--artifact-version",
            "v6",
            "--project-root",
            str(project_root),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["artifact_version"] == "v6"
    assert payload["manifest_path"].endswith("/manifest-v6.json")


def test_cli_accepts_v7_and_passes_it_to_pipeline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    book_dir.mkdir(parents=True)
    artifact_root = tmp_path / "artifacts"
    preview_path = artifact_root / "video/0001/0001-preview-v7.mp4"
    final_path = artifact_root / "video/0001/0001-final-v7.mp4"
    thumbnail_path = artifact_root / "thumbnails/0001-v7.jpg"
    ja_subtitle_path = book_dir / "subtitles/v7/ja.srt"
    zh_tw_subtitle_path = book_dir / "subtitles/v7/zh-TW.srt"
    manifest_path = book_dir / "manifest-v7.json"
    for path in (
        preview_path,
        final_path,
        thumbnail_path,
        ja_subtitle_path,
        zh_tw_subtitle_path,
        manifest_path,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(path.name.encode())

    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    client = FakeNemoClient()
    monkeypatch.setattr(
        "jgr.cli.NemoClient.create",
        staticmethod(lambda _base_url: client),
    )

    def fake_build_book_media(**kwargs: object) -> SimpleNamespace:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "artifact_version": "v7",
            "nemo_client": client,
        }
        return SimpleNamespace(
            book_id="0001",
            artifact_version="v7",
            preview_path=preview_path,
            final_path=final_path,
            thumbnail_path=thumbnail_path,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            qa_report=SimpleNamespace(
                passed=True,
                media=SimpleNamespace(duration_seconds=42.5),
            ),
        )

    monkeypatch.setattr("jgr.cli.build_book_media", fake_build_book_media)

    result = runner.invoke(
        app,
        [
            "media",
            "build",
            str(book_dir),
            "--artifact-root",
            str(artifact_root),
            "--artifact-version",
            "v7",
            "--project-root",
            str(project_root),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["artifact_version"] == "v7"
    assert payload["manifest_path"].endswith("/manifest-v7.json")


@pytest.mark.parametrize("artifact_version", ["v8", "v9"])
def test_cli_accepts_v8_and_v9_and_passes_them_to_pipeline(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    artifact_version: str,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0002-aoi-kasa"
    book_dir.mkdir(parents=True)
    artifact_root = tmp_path / "artifacts"
    preview_path = artifact_root / f"video/0002/0002-preview-{artifact_version}.mp4"
    final_path = artifact_root / f"video/0002/0002-final-{artifact_version}.mp4"
    thumbnail_path = artifact_root / f"thumbnails/0002-{artifact_version}.jpg"
    ja_subtitle_path = book_dir / f"subtitles/{artifact_version}/ja.srt"
    zh_tw_subtitle_path = book_dir / f"subtitles/{artifact_version}/zh-TW.srt"
    manifest_path = book_dir / f"manifest-{artifact_version}.json"
    for path in (
        preview_path,
        final_path,
        thumbnail_path,
        ja_subtitle_path,
        zh_tw_subtitle_path,
        manifest_path,
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(path.name.encode())

    class FakeNemoClient:
        def __enter__(self) -> Self:
            return self

        def __exit__(self, *_: object) -> None:
            return None

    client = FakeNemoClient()
    monkeypatch.setattr(
        "jgr.cli.NemoClient.create",
        staticmethod(lambda _base_url: client),
    )

    def fake_build_book_media(**kwargs: object) -> SimpleNamespace:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "artifact_version": artifact_version,
            "nemo_client": client,
        }
        return SimpleNamespace(
            book_id="0002",
            artifact_version=artifact_version,
            preview_path=preview_path,
            final_path=final_path,
            thumbnail_path=thumbnail_path,
            ja_subtitle_path=ja_subtitle_path,
            zh_tw_subtitle_path=zh_tw_subtitle_path,
            qa_report=SimpleNamespace(
                passed=True,
                media=SimpleNamespace(duration_seconds=42.5),
            ),
        )

    monkeypatch.setattr("jgr.cli.build_book_media", fake_build_book_media)

    result = runner.invoke(
        app,
        [
            "media",
            "build",
            str(book_dir),
            "--artifact-root",
            str(artifact_root),
            "--artifact-version",
            artifact_version,
            "--project-root",
            str(project_root),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    payload = json.loads(result.stdout)
    assert payload["artifact_version"] == artifact_version
    assert payload["manifest_path"].endswith(f"/manifest-{artifact_version}.json")


@pytest.mark.parametrize("artifact_version", ["v8", "v9"])
def test_youtube_bundle_emits_relative_file_hashes(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    artifact_version: str,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0002-aoi-kasa"
    artifact_root = tmp_path / "artifacts"
    output_root = tmp_path / "upload-output"
    bundle_dir = output_root / f"batch-0001/0002-aoi-kasa/{artifact_version}"
    for directory in (book_dir, artifact_root, bundle_dir):
        directory.mkdir(parents=True)
    filenames = (
        f"0002-final-{artifact_version}.mp4",
        f"0002-ja-{artifact_version}.srt",
        f"0002-thumbnail-{artifact_version}.jpg",
        f"0002-zh-TW-{artifact_version}.srt",
        "checksums.sha256",
        "description.txt",
        "title.txt",
        "upload-checklist.md",
    )
    files = tuple(bundle_dir / filename for filename in filenames)
    for path in files:
        path.write_bytes(path.name.encode("utf-8"))

    def fake_build_youtube_bundle(**kwargs: object) -> YouTubeBundleResult:
        assert kwargs == {
            "book_dir": book_dir,
            "project_root": project_root,
            "artifact_root": artifact_root,
            "output_root": output_root,
            "artifact_version": artifact_version,
            "visibility": "public",
        }
        return YouTubeBundleResult(
            book_id="0002",
            artifact_version=artifact_version,
            visibility="public",
            bundle_dir=bundle_dir,
            files=files,
        )

    monkeypatch.setattr("jgr.cli.build_youtube_bundle", fake_build_youtube_bundle)

    result = runner.invoke(
        app,
        [
            "youtube",
            "bundle",
            str(book_dir),
            "--artifact-root",
            str(artifact_root),
            "--output-root",
            str(output_root),
            "--artifact-version",
            artifact_version,
            "--visibility",
            "public",
            "--project-root",
            str(project_root),
            "--json",
        ],
    )

    assert result.exit_code == 0, result.output
    assert json.loads(result.stdout) == {
        "artifact_version": artifact_version,
        "book_id": "0002",
        "bundle_dir": str(bundle_dir),
        "files": [
            {"name": path.name, "sha256": sha256_file(path)}
            for path in files
        ],
        "visibility": "public",
    }


@pytest.mark.parametrize(
    ("option", "value"),
    [
        pytest.param("--artifact-version", "v6", id="bundle-v6"),
        pytest.param("--artifact-version", "v10", id="bundle-v10"),
        pytest.param("--visibility", "private", id="private-visibility"),
    ],
)
def test_youtube_bundle_rejects_unsupported_options(
    tmp_path: Path,
    option: str,
    value: str,
) -> None:
    project_root = tmp_path / "project"
    book_dir = project_root / "book"
    artifact_root = tmp_path / "artifacts"
    output_root = tmp_path / "output"
    for directory in (book_dir, artifact_root):
        directory.mkdir(parents=True)
    arguments = [
        "youtube",
        "bundle",
        str(book_dir),
        "--artifact-root",
        str(artifact_root),
        "--output-root",
        str(output_root),
        "--artifact-version",
        "v8",
        "--visibility",
        "public",
        "--project-root",
        str(project_root),
        "--json",
    ]
    arguments[arguments.index(option) + 1] = value

    result = runner.invoke(app, arguments)

    assert result.exit_code == 2
    assert option in Text.from_ansi(result.output).plain
