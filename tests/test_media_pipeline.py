from __future__ import annotations

import importlib
import io
import json
import shutil
import struct
import wave
from pathlib import Path
from typing import Any

import pytest
import yaml
from PIL import Image

from jgr.audio import WavReport, inspect_wav
from jgr.manifest import sha256_file
from jgr.media_qa import LoudnessReport, MediaReport, QaReport
from jgr.models import BuildState
from jgr.nemo import NemoSpeaker
from jgr.validation import ValidationReport
from jgr.video import VideoBuild, timeline_sha256

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def _wav_bytes() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(48_000)
        samples = [1200, -1200] * 2400
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return output.getvalue()


def _speaker_inventory() -> tuple[NemoSpeaker, ...]:
    cast = yaml.safe_load((PROJECT_ROOT / "config/voice-cast.yaml").read_text(encoding="utf-8"))
    assignments = [
        *cast["roles"].values(),
        *cast["fallback_voices"]["female"],
        *cast["fallback_voices"]["male"],
    ]
    return tuple(
        NemoSpeaker.model_validate(
            {
                "name": assignment["display_name"],
                "speaker_uuid": assignment["speaker_uuid"],
                "styles": [{"name": "locked", "id": assignment["style_id"]}],
            }
        )
        for assignment in assignments
    )


class RecordingNemoClient:
    def __init__(self, events: list[str]) -> None:
        self.events = events

    def engine_version(self) -> str:
        self.events.append("engine-version")
        return "0.26.0"

    def speakers(self) -> tuple[NemoSpeaker, ...]:
        self.events.append("speakers")
        return _speaker_inventory()

    def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
        self.events.append(f"query:{text}:{style_id}")
        return {"text": text}

    def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
        self.events.append(f"synthesize:{query['text']}:{style_id}")
        return _wav_bytes()


def _write_one_scene_book(project_root: Path) -> Path:
    book_dir = project_root / "books/level-0a/batch-0001/0001-asa-desu"
    book_dir.mkdir(parents=True)
    book = {
        "schema_version": 2,
        "id": "0001",
        "batch": "batch-0001",
        "level": "0A",
        "slug": "asa-desu",
        "title": "あさです",
        "summary_zh_tw": "早晨測試",
        "speakers": ["narrator"],
        "vocabulary": [
            {
                "surface": surface,
                "reading": reading,
                "romaji": romaji,
                "lemma": surface,
                "translation_zh_tw": translation,
                "scene_id": "s01",
            }
            for surface, reading, romaji, translation in (
                ("朝", "あさ", "asa", "早上"),
                ("空", "そら", "sora", "天空"),
                ("水", "みず", "mizu", "水"),
                ("本", "ほん", "hon", "書"),
            )
        ],
        "scenes": [
            {
                "id": "s01",
                "image": "images/0001/s01.webp",
                "visual_zh_tw": "房間裡看向窗外。",
                "lines": [
                    {
                        "id": "s01-l01",
                        "speaker": "narrator",
                        "spans": [{"text": "朝", "reading": "あさ"}, {"text": "です。"}],
                        "spoken": "あさです。",
                        "romaji": "asa desu.",
                        "translation_zh_tw": "早上了。",
                    }
                ],
            }
        ],
    }
    (book_dir / "book.yaml").write_text(
        yaml.safe_dump(book, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    (book_dir / "manifest.json").write_text(
        '{"book_id":"0001","state":"final_qc_passed"}\n',
        encoding="utf-8",
    )
    return book_dir


def test_build_book_media_orchestrates_v4_without_mutating_legacy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    build_book_media = media_pipeline.build_book_media
    project_root = tmp_path / "project"
    shutil.copytree(PROJECT_ROOT / "config", project_root / "config")
    shutil.copytree(PROJECT_ROOT / "assets/fonts", project_root / "assets/fonts")
    shutil.copytree(PROJECT_ROOT / "src", project_root / "src")
    book_dir = _write_one_scene_book(project_root)
    artifact_root = tmp_path / "artifacts"
    image_path = artifact_root / "images/0001/s01.webp"
    image_path.parent.mkdir(parents=True)
    Image.new("RGB", (1920, 1080), "#89A9C2").save(image_path, format="WEBP")
    legacy_manifest = book_dir / "manifest.json"
    legacy_before = legacy_manifest.read_bytes()
    events: list[str] = []

    monkeypatch.setattr(
        media_pipeline,
        "validate_book",
        lambda *_: ValidationReport(errors=(), warnings=(), tokens=()),
    )

    def fake_normalize(source: Path, destination: Path, _profile: object) -> WavReport:
        events.append(f"normalize:{destination.parent.name}")
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, destination)
        return inspect_wav(destination)

    monkeypatch.setattr(media_pipeline, "normalize_audio", fake_normalize)

    def fake_render_video(
        timeline: object,
        *,
        frame_paths: dict[str, Path],
        audio_paths: dict[str, Path],
        output_path: Path,
        build_dir: Path,
        profile: object,
        preview: bool,
    ) -> VideoBuild:
        _ = profile
        label = "preview" if preview else "final"
        events.append(f"render:{label}")
        assert frame_paths
        assert audio_paths
        build_dir.mkdir(parents=True, exist_ok=True)
        segment = build_dir / "000-cover.mkv"
        segment.write_bytes(f"segment-{label}".encode())
        staged = build_dir / "staged.mkv"
        staged.write_bytes(f"staged-{label}".encode())
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_bytes(f"video-{label}".encode())
        duration = timeline.duration_ms / 1000
        return VideoBuild(
            book_id="0001",
            output_path=output_path,
            staged_path=staged,
            segment_paths=(segment,),
            expected_duration_seconds=duration,
            preview=preview,
            timeline_sha256=timeline_sha256(timeline),
            frame_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in frame_paths.items())
            ),
            audio_sha256=tuple(
                sorted((key, sha256_file(path)) for key, path in audio_paths.items())
            ),
            segment_sha256=((segment.name, sha256_file(segment)),),
            staged_sha256=sha256_file(staged),
            output_sha256=sha256_file(output_path),
        )

    def fake_validate_video(
        build: VideoBuild,
        _profile: object,
        *,
        evidence: object | None = None,
    ) -> QaReport:
        label = "preview" if build.preview else "final"
        events.append(f"validate:{label}")
        assert (evidence is None) is build.preview
        return QaReport(
            media=MediaReport(
                path=build.output_path,
                duration_seconds=build.expected_duration_seconds,
                video_streams=1,
                audio_streams=1,
                video_codec="h264",
                pixel_format="yuv420p",
                width=1920,
                height=1080,
                fps=30.0,
                audio_codec="aac",
                sample_rate=48_000,
                audio_channels=2,
                faststart=True,
            ),
            loudness=LoudnessReport(
                integrated_lufs=-16.0,
                true_peak_dbtp=-1.5,
                loudness_range_lu=1.0,
                threshold_lufs=-26.0,
            ),
            black_intervals=(),
            errors=(),
        )

    result = build_book_media(
        book_dir=book_dir,
        project_root=project_root,
        artifact_root=artifact_root,
        artifact_version="v4",
        nemo_client=RecordingNemoClient(events),
        render_video=fake_render_video,
        validate_rendered_video=fake_validate_video,
    )

    assert events == [
        "engine-version",
        "speakers",
        "query:あさです。:10003",
        "synthesize:あさです。:10003",
        "query:あさです。:10003",
        "synthesize:あさです。:10003",
        "query:ことば:10003",
        "synthesize:ことば:10003",
        "query:あさ:10003",
        "synthesize:あさ:10003",
        "query:そら:10003",
        "synthesize:そら:10003",
        "query:みず:10003",
        "synthesize:みず:10003",
        "query:ほん:10003",
        "synthesize:ほん:10003",
        "normalize:guided_story",
        "normalize:listening_story",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "normalize:vocabulary",
        "render:preview",
        "validate:preview",
        "render:final",
        "validate:final",
    ]
    assert result.preview_path.name == "0001-preview-v4.mp4"
    assert result.final_path.name == "0001-final-v4.mp4"
    assert result.thumbnail_path == artifact_root / "thumbnails/0001-v4.jpg"
    assert result.ja_subtitle_path.as_posix().endswith("subtitles/v4/ja.srt")
    assert result.zh_tw_subtitle_path.as_posix().endswith("subtitles/v4/zh-TW.srt")
    assert result.manifest.book_id == "0001"
    assert result.manifest.artifact_version == "v4"
    assert result.manifest.state is BuildState.FINAL_QC_PASSED
    assert [transition.to_state for transition in result.manifest.history] == [
        BuildState.CONTENT_VALIDATED,
        BuildState.STORYBOARD_READY,
        BuildState.ASSETS_READY,
        BuildState.AUDIO_QC_PASSED,
        BuildState.PREVIEW_RENDERED,
        BuildState.FINAL_QC_PASSED,
    ]
    assert legacy_manifest.read_bytes() == legacy_before
    assert len(list((artifact_root / "audio/0001/v4/guided_story").glob("s01-l01-*.wav"))) == 1
    assert len(list((artifact_root / "audio/0001/v4/listening_story").glob("s01-l01-*.wav"))) == 1
    assert len(list((artifact_root / "audio/0001/v4/vocabulary").glob("*.wav"))) == 5
    assert {
        path.name
        for path in (artifact_root / "video/0001/v4/frames").glob("*.png")
    } == {
        "cover.png",
        "guided-story:s01-l01.png",
        "listening-transition.png",
        "listening-story:s01-l01.png",
        "vocabulary:intro.png",
        "vocabulary:01:prompt.png",
        "vocabulary:01:reveal.png",
        "vocabulary:02:prompt.png",
        "vocabulary:02:reveal.png",
        "vocabulary:03:prompt.png",
        "vocabulary:03:reveal.png",
        "vocabulary:04:prompt.png",
        "vocabulary:04:reveal.png",
        "credit.png",
    }
    assert (book_dir / "manifest-v4.json").is_file()
    assert (project_root / "reports/batch-0001/0001-v4-media-qa.json").is_file()
    qa_payload = json.loads(
        (project_root / "reports/batch-0001/0001-v4-media-qa.json").read_text(encoding="utf-8")
    )
    assert qa_payload["passed"] is True
    assert str(project_root) not in json.dumps(qa_payload)
    assert str(artifact_root) not in json.dumps(qa_payload)


def test_schema_failure_retains_diagnostic_directories_and_legacy_bytes(
    tmp_path: Path,
) -> None:
    media_pipeline = importlib.import_module("jgr.media_pipeline")
    project_root = tmp_path / "project"
    book_dir = project_root / "books/level-0a/batch-0001/0001-legacy"
    book_dir.mkdir(parents=True)
    (book_dir / "book.yaml").write_text(
        yaml.safe_dump(
            {
                "id": "0001",
                "batch": "batch-0001",
                "level": "0A",
                "slug": "legacy",
                "title": "旧",
                "summary_zh_tw": "舊格式",
                "speakers": ["narrator"],
                "scenes": [
                    {
                        "id": "s01",
                        "image": "images/0001/s01.webp",
                        "visual_zh_tw": "房間裡。",
                        "lines": [
                            {
                                "id": "s01-l01",
                                "speaker": "narrator",
                                "spans": [{"text": "朝", "reading": "あさ"}],
                                "spoken": "あさ",
                                "romaji": "asa",
                                "translation_zh_tw": "早上",
                            }
                        ],
                    }
                ],
            },
            allow_unicode=True,
            sort_keys=False,
        ),
        encoding="utf-8",
    )
    legacy_manifest = book_dir / "manifest.json"
    legacy_manifest.write_bytes(b"legacy-manifest\n")
    legacy_before = legacy_manifest.read_bytes()
    artifact_root = tmp_path / "artifacts"

    class UnusedNemoClient:
        def engine_version(self) -> str:
            raise AssertionError("engine must not be called for schema-1 content")

        def speakers(self) -> tuple[NemoSpeaker, ...]:
            raise AssertionError("engine must not be called for schema-1 content")

        def audio_query(self, text: str, style_id: int) -> dict[str, Any]:
            raise AssertionError((text, style_id))

        def synthesize(self, query: dict[str, Any], style_id: int) -> bytes:
            raise AssertionError((query, style_id))

    with pytest.raises(ValueError, match="schema-2"):
        media_pipeline.build_book_media(
            book_dir=book_dir,
            project_root=project_root,
            artifact_root=artifact_root,
            artifact_version="v4",
            nemo_client=UnusedNemoClient(),
        )

    assert (artifact_root / "video/0001/v4/build-preview").is_dir()
    assert (artifact_root / "video/0001/v4/build-final").is_dir()
    assert not (book_dir / "manifest-v4.json").exists()
    assert legacy_manifest.read_bytes() == legacy_before
