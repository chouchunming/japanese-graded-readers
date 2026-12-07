from __future__ import annotations

import hashlib
import importlib
import importlib.util
import io
import json
import math
import struct
import wave
from pathlib import Path

import pytest

from jgr.io import load_book
from jgr.media_config import load_video_profile, load_voice_cast

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def pcm16_wav_bytes(samples: list[int], *, sample_rate: int = 24_000) -> bytes:
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))
    return buffer.getvalue()


def write_pcm16_wav(path: Path, samples: list[int], *, sample_rate: int = 1000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(struct.pack(f"<{len(samples)}h", *samples))


def test_v7_requires_schema_three() -> None:
    audio = importlib.import_module("jgr.audio")

    assert audio.required_book_schema("v7") == 3


def test_v8_requires_schema_three() -> None:
    audio = importlib.import_module("jgr.audio")

    assert audio.required_book_schema("v8") == 3


def test_v9_requires_schema_three() -> None:
    audio = importlib.import_module("jgr.audio")

    assert audio.required_book_schema("v9") == 3


def test_inspect_wav_reports_pcm_duration_silence_peak_and_clipping(tmp_path: Path) -> None:
    assert importlib.util.find_spec("jgr.audio") is not None, "audio module has not been implemented"
    audio = importlib.import_module("jgr.audio")
    inspector = getattr(audio, "inspect_wav", None)
    assert inspector is not None, "WAV inspection has not been implemented"
    path = tmp_path / "sample.wav"
    write_pcm16_wav(path, [0] * 90 + [16_384] * 9 + [32_767])

    report = inspector(path)

    assert report.channels == 1
    assert report.sample_width_bytes == 2
    assert report.sample_rate == 1000
    assert report.frame_count == 100
    assert report.duration_seconds == 0.1
    assert report.silence_ratio == 0.9
    assert report.peak_ratio == 1.0
    assert report.clipped is True


class RecordingNemoClient:
    def __init__(self) -> None:
        self.audio_query_calls: list[tuple[str, int]] = []
        self.synthesis_calls: list[tuple[dict[str, object], int]] = []

    def audio_query(self, text: str, style_id: int) -> dict[str, object]:
        self.audio_query_calls.append((text, style_id))
        return {
            "speedScale": 1.0,
            "pitchScale": 0.0,
            "intonationScale": 1.0,
            "volumeScale": 1.0,
            "prePhonemeLength": 0.1,
            "postPhonemeLength": 0.1,
            "outputSamplingRate": 24_000,
            "outputStereo": False,
            "kana": "テスト'",
        }

    def synthesize(self, query: dict[str, object], style_id: int) -> bytes:
        self.synthesis_calls.append((query.copy(), style_id))
        return pcm16_wav_bytes([1000, -1000] * 240)


class ClippedNemoClient(RecordingNemoClient):
    def synthesize(self, query: dict[str, object], style_id: int) -> bytes:
        self.synthesis_calls.append((query.copy(), style_id))
        return pcm16_wav_bytes([32_767, -32_768] * 240)


def one_line_book():
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source_scene = book.scenes[0].model_copy(update={"lines": (book.scenes[0].lines[0],)})
    return book.model_copy(update={"scenes": (source_scene,)})


def stable_json_sha256(value: object) -> str:
    payload = json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def tamper_audit_field(audit: dict[str, object], field: str) -> None:
    replacements: dict[str, object] = {
        "schema_version": 2,
        "engine_digest": "sha256:" + "0" * 64,
        "speaker_uuid": "tampered-speaker",
        "style_id": 99999,
        "source_text": "たむぱー",
        "spoken_text": "たむぱー",
        "applied_pronunciation_rules": ["tampered-rule"],
    }
    if field == "query":
        query = audit[field]
        assert isinstance(query, dict)
        query["kana"] = "タムパー'"
        return
    audit[field] = replacements[field]


def test_synthesize_story_keeps_line_order_applies_pass_parameters_and_reuses_cache(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    synthesize_story = getattr(audio, "synthesize_story", None)
    assert synthesize_story is not None, "semantic story synthesis has not been implemented"
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    book = book.model_copy(update={"scenes": (book.scenes[0],)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    client = RecordingNemoClient()

    first = synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    second = synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )

    assert [line.line_id for line in first.lines] == ["s01-l01", "s01-l02"]
    assert [line.style_id for line in first.lines] == [10003, 10005]
    assert [call[1] for call in client.audio_query_calls] == [10003, 10005]
    assert [call[1] for call in client.synthesis_calls] == [10003, 10005]
    assert [call[0]["speedScale"] for call in client.synthesis_calls] == [0.88, 0.88]
    assert [call[0]["outputSamplingRate"] for call in client.synthesis_calls] == [24_000, 24_000]
    assert all(line.path.is_file() and line.query_path.is_file() for line in first.lines)
    assert [line.path for line in first.lines] == [line.path for line in second.lines]
    assert all(
        line.path.parent == tmp_path / "audio" / book.id / "v4" / "guided_story"
        for line in first.lines
    )
    assert [line.reused for line in second.lines] == [True, True]
    assert len(client.audio_query_calls) == 2
    assert len(client.synthesis_calls) == 2


def test_synthesis_anchors_the_full_cache_identity_in_both_filenames(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    build = audio.synthesize_story(
        one_line_book(),
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )
    line = build.lines[0]

    assert len(line.cache_key) == 64
    assert line.path.name == f"{line.line_id}-{line.cache_key}.wav"
    assert line.query_path.name == f"{line.line_id}-{line.cache_key}.query.json"


def test_synthesis_rejects_a_path_traversing_line_id_before_engine_calls(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    book = one_line_book()
    line = book.scenes[0].lines[0].model_copy(update={"id": "../../../../escaped"})
    scene = book.scenes[0].model_copy(update={"lines": (line,)})
    unsafe = book.model_copy(update={"scenes": (scene,)})
    client = RecordingNemoClient()

    with pytest.raises(ValueError, match="escapes synthesis output directory"):
        audio.synthesize_story(
            unsafe,
            pass_name="guided_story",
            cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
            artifact_root=tmp_path / "artifacts",
            client=client,
            pronunciation_dictionary=None,
        )

    assert client.audio_query_calls == []
    assert client.synthesis_calls == []
    assert not (tmp_path / "escaped").exists()


@pytest.mark.parametrize("missing", ["wav", "query"])
def test_synthesis_rejects_an_incomplete_cached_pair(tmp_path: Path, missing: str) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = build.lines[0]
    (line.path if missing == "wav" else line.query_path).unlink()

    with pytest.raises(ValueError, match="Incomplete or ambiguous cached audio artifact pair"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


def test_synthesis_rejects_multiple_cached_pairs_for_one_request(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = build.lines[0]
    replacement = "0" if line.cache_key[-1] != "0" else "1"
    extra_stem = f"{line.line_id}-{line.cache_key[:-1]}{replacement}"
    (line.path.parent / f"{extra_stem}.wav").write_bytes(line.path.read_bytes())
    (line.path.parent / f"{extra_stem}.query.json").write_bytes(line.query_path.read_bytes())

    with pytest.raises(ValueError, match="Incomplete or ambiguous cached audio artifact pair"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


def test_synthesis_rejects_mismatched_cached_pair_stems(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = build.lines[0]
    mismatched = line.query_path.with_name(f"{line.path.stem}-mismatch.query.json")
    line.query_path.rename(mismatched)

    with pytest.raises(ValueError, match="Incomplete or ambiguous cached audio artifact pair"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


def test_atomic_write_never_replaces_an_existing_cache_path(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    destination = tmp_path / "existing.cache"
    destination.write_bytes(b"original")
    original_inode = destination.stat().st_ino

    with pytest.raises(ValueError, match="Cached audio path already exists"):
        audio._atomic_write(destination, b"replacement")

    assert destination.read_bytes() == b"original"
    assert destination.stat().st_ino == original_inode


def test_synthesize_story_rejects_an_unknown_runtime_pass(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()

    with pytest.raises(
        ValueError,
        match="story pass.*guided_story.*listening_story",
    ):
        audio.synthesize_story(
            one_line_book(),
            pass_name="preview",
            cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert client.audio_query_calls == []
    assert client.synthesis_calls == []


def test_pronunciation_dictionary_applies_longest_exact_match_first() -> None:
    audio = importlib.import_module("jgr.audio")
    dictionary_type = getattr(audio, "PronunciationDictionary", None)
    assert dictionary_type is not None, "pronunciation dictionary has not been implemented"
    dictionary = dictionary_type.model_validate(
        {
            "schema_version": 1,
            "entries": [
                {
                    "source": "七時",
                    "replacement_spoken": "しちじ",
                    "reason": "counter reading",
                    "reviewer": "editor",
                    "checked_on": "2026-12-04",
                },
                {
                    "source": "七時です",
                    "replacement_spoken": "しちじです",
                    "reason": "longest phrase wins",
                    "reviewer": "editor",
                    "checked_on": "2026-12-04",
                },
            ],
        }
    )

    result = dictionary.apply("今は七時です。")

    assert result.spoken_text == "今はしちじです。"
    assert result.applied_sources == ("七時です",)


def test_committed_dictionary_disambiguates_mina_particle_before_eye() -> None:
    audio = importlib.import_module("jgr.audio")
    dictionary = audio.load_pronunciation_dictionary(
        PROJECT_ROOT / "config/pronunciation-dictionary.yaml"
    )

    result = dictionary.apply("とけいをみて、ミナはめをあけます。")

    assert result.spoken_text == "とけいをみて、ミナは、めをあけます。"
    assert result.applied_sources == ("ミナはめを",)


def test_synthesis_applies_pronunciation_override_and_versions_the_cache_path(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source_line = book.scenes[0].lines[0].model_copy(update={"spoken": "七時です。"})
    source_scene = book.scenes[0].model_copy(update={"lines": (source_line,)})
    book = book.model_copy(update={"scenes": (source_scene,)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    dictionary = audio.PronunciationDictionary.model_validate(
        {
            "schema_version": 1,
            "entries": [
                {
                    "source": "七時",
                    "replacement_spoken": "しちじ",
                    "reason": "counter reading",
                    "reviewer": "editor",
                    "checked_on": "2026-12-04",
                }
            ],
        }
    )
    client = RecordingNemoClient()

    original = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    overridden = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=dictionary,
    )

    assert client.audio_query_calls == [("七時です。", 10003), ("しちじです。", 10003)]
    assert original.lines[0].path != overridden.lines[0].path
    assert overridden.lines[0].source_text == "七時です。"
    assert overridden.lines[0].spoken_text == "しちじです。"
    assert overridden.warnings == ("s01-l01: pronunciation override applied: 七時",)


def test_normalize_audio_rejects_clipped_source_before_ffmpeg(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    normalize = getattr(audio, "normalize_audio", None)
    assert normalize is not None, "audio normalization has not been implemented"
    source = tmp_path / "clipped.wav"
    output = tmp_path / "normalized.wav"
    write_pcm16_wav(source, [32_767, -32_768] * 100, sample_rate=24_000)
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")

    with pytest.raises(ValueError, match="clipped source WAV"):
        normalize(source, output, profile)

    assert not output.exists()


def test_normalize_audio_rejects_silent_source_before_ffmpeg(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    source = tmp_path / "silent.wav"
    output = tmp_path / "normalized.wav"
    write_pcm16_wav(source, [0] * 2400, sample_rate=24_000)
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")

    with pytest.raises(ValueError, match="silent source WAV"):
        audio.normalize_audio(source, output, profile)

    assert not output.exists()


def test_normalize_audio_writes_48khz_mono_pcm(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    source = tmp_path / "tone.wav"
    output = tmp_path / "normalized.wav"
    samples = [
        round(6000 * math.sin(2 * math.pi * 440 * index / 24_000))
        for index in range(24_000)
    ]
    write_pcm16_wav(source, samples, sample_rate=24_000)
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")

    report = audio.normalize_audio(source, output, profile)

    assert output.is_file()
    assert report.path == output
    assert report.channels == 1
    assert report.sample_width_bytes == 2
    assert report.sample_rate == 48_000
    assert report.duration_seconds == pytest.approx(1.0, abs=0.01)
    assert report.clipped is False


def test_pronunciation_review_flags_numbers_names_and_mixed_script() -> None:
    audio = importlib.import_module("jgr.audio")
    review = getattr(audio, "pronunciation_review_warnings", None)
    assert review is not None, "pronunciation review warnings have not been implemented"

    assert review("ミナは3時にA駅へ。") == (
        "numeric or counter token: 3時",
        "mixed-script token: A駅",
        "katakana or proper-name token: ミナ",
    )


def test_synthesis_carries_pronunciation_review_warnings_into_the_audit(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source_line = book.scenes[0].lines[0].model_copy(update={"spoken": "ミナです。"})
    source_scene = book.scenes[0].model_copy(update={"lines": (source_line,)})
    book = book.model_copy(update={"scenes": (source_scene,)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")

    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )

    assert build.warnings == (
        "s01-l01: pronunciation review required: katakana or proper-name token: ミナ",
    )


def test_synthesis_rejects_clipped_engine_output(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source_scene = book.scenes[0].model_copy(update={"lines": (book.scenes[0].lines[0],)})
    book = book.model_copy(update={"scenes": (source_scene,)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")

    with pytest.raises(ValueError, match="clipped source WAV"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=ClippedNemoClient(),
            pronunciation_dictionary=None,
        )


def test_synthesis_rejects_a_different_hash_at_the_same_cache_path(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    source_scene = book.scenes[0].model_copy(update={"lines": (book.scenes[0].lines[0],)})
    book = book.model_copy(update={"scenes": (source_scene,)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    client = RecordingNemoClient()
    first = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    first.lines[0].path.write_bytes(pcm16_wav_bytes([2000, -2000] * 240))

    with pytest.raises(ValueError, match="different SHA-256"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )


def test_synthesis_audit_binds_the_full_query(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    build = audio.synthesize_story(
        one_line_book(),
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )

    audit = json.loads(build.lines[0].query_path.read_text(encoding="utf-8"))

    assert audit.get("query_sha256") == stable_json_sha256(audit["query"])


def test_synthesis_rejects_query_and_digest_tampering_with_original_cache_identity(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = build.lines[0]
    audit = json.loads(line.query_path.read_text(encoding="utf-8"))
    recorded_cache_key = audit["cache_key"]
    recorded_wav_sha256 = audit["wav_sha256"]
    audit["query"]["kana"] = "タムパー'"
    audit["query_sha256"] = stable_json_sha256(audit["query"])
    assert audit["cache_key"] == recorded_cache_key
    assert audit["wav_sha256"] == recorded_wav_sha256
    line.query_path.write_text(
        json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Cache key collision"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


def test_synthesis_rejects_self_consistent_audit_tampering_without_path_rename(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = build.lines[0]
    original_path = line.path
    original_wav = line.path.read_bytes()
    original_entries = {path.name for path in line.path.parent.iterdir()}
    audit = json.loads(line.query_path.read_text(encoding="utf-8"))
    original_cache_key = audit["cache_key"]
    original_wav_sha256 = audit["wav_sha256"]
    audit["query"]["kana"] = "タムパー'"
    audit["query_sha256"] = stable_json_sha256(audit["query"])
    request_cache_key = audio._cache_key(
        engine_digest=cast.engine.image_digest,
        style_id=line.style_id,
        spoken_text=line.spoken_text,
        pronunciation_override=None,
        query_overrides=cast.passes.guided_story.query_overrides(),
    )
    audit["cache_key"] = audio._query_bound_cache_key(
        request_cache_key=request_cache_key,
        query_sha256=audit["query_sha256"],
    )
    assert audit["cache_key"] != original_cache_key
    assert audit["wav_sha256"] == original_wav_sha256
    line.query_path.write_text(
        json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="path identity"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert line.path == original_path
    assert line.path.read_bytes() == original_wav
    assert {path.name for path in line.path.parent.iterdir()} == original_entries
    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


@pytest.mark.parametrize(
    "field",
    [
        "schema_version",
        "engine_digest",
        "speaker_uuid",
        "style_id",
        "source_text",
        "spoken_text",
        "applied_pronunciation_rules",
        "query",
    ],
)
@pytest.mark.parametrize("mutation", ["tamper", "omit"])
def test_synthesis_rejects_incomplete_or_tampered_cached_audit_provenance(
    tmp_path: Path,
    field: str,
    mutation: str,
) -> None:
    audio = importlib.import_module("jgr.audio")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    book = one_line_book()
    first = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    line = first.lines[0]
    audit = json.loads(line.query_path.read_text(encoding="utf-8"))
    recorded_cache_key = audit["cache_key"]
    recorded_wav_sha256 = audit["wav_sha256"]
    if mutation == "omit":
        audit.pop(field)
    else:
        tamper_audit_field(audit, field)
    assert audit["cache_key"] == recorded_cache_key
    assert audit["wav_sha256"] == recorded_wav_sha256
    assert audio.sha256_file(line.path) == recorded_wav_sha256
    line.query_path.write_text(
        json.dumps(audit, ensure_ascii=False, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match=rf"Cached audio audit.*{field}"):
        audio.synthesize_story(
            book,
            pass_name="guided_story",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )

    assert len(client.audio_query_calls) == 1
    assert len(client.synthesis_calls) == 1


def test_vocabulary_audio_uses_narrator_and_canonical_readings(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    synthesize_vocabulary = getattr(audio, "synthesize_vocabulary", None)
    assert synthesize_vocabulary is not None, "vocabulary synthesis has not been implemented"
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    client = RecordingNemoClient()
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")

    build = synthesize_vocabulary(
        book,
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    reused = synthesize_vocabulary(
        book,
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )

    assert build.intro.item_id == "intro"
    assert [item.item_id for item in build.items] == ["v01", "v02", "v03", "v04", "v05"]
    assert client.audio_query_calls[0] == ("ことば", 10003)
    assert [call[0] for call in client.audio_query_calls[1:]] == [
        "とけい",
        "おきます",
        "そら",
        "のみます",
        "かぎ",
    ]
    assert {call[0]["speedScale"] for call in client.synthesis_calls} == {0.88}
    assert {call[1] for call in client.synthesis_calls} == {cast.roles["narrator"].style_id}
    assert all(
        item.path.parent == tmp_path / "audio" / book.id / "v4" / "vocabulary"
        for item in (build.intro, *build.items)
    )
    assert all(item.reused for item in (reused.intro, *reused.items))
    assert len(client.audio_query_calls) == 6
    audit = json.loads(build.items[0].query_path.read_text(encoding="utf-8"))
    assert audit["source_text"] == "とけい"
    assert audit["spoken_text"] == "とけい"
    assert audit["speaker_uuid"] == cast.roles["narrator"].speaker_uuid


def test_normalize_story_build_preserves_query_and_cache_provenance(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    normalize_story_build = getattr(audio, "normalize_story_build", None)
    assert normalize_story_build is not None, "story build normalization has not been implemented"
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    book = book.model_copy(update={"scenes": (book.scenes[0],)})
    build = audio.synthesize_story(
        book,
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )

    normalized = normalize_story_build(
        build,
        tmp_path,
        load_video_profile(PROJECT_ROOT / "config/video.yaml"),
    )

    assert normalized.book_id == build.book_id
    assert normalized.pass_name == build.pass_name
    assert normalized.warnings == build.warnings
    for source, result in zip(build.lines, normalized.lines, strict=True):
        report = audio.inspect_wav(result.path)
        assert result.path.parent.name == "guided_story-normalized"
        assert result.query_path == source.query_path
        assert result.cache_key == source.cache_key
        assert result.sha256 == report.sha256
        assert result.duration_seconds == report.duration_seconds
        assert report.sample_rate == 48_000
        assert report.channels == 1


def test_normalize_story_build_rejects_a_mutated_recorded_source(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    build = audio.synthesize_story(
        one_line_book(),
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )
    source = build.lines[0]
    source.path.write_bytes(pcm16_wav_bytes([2000, -2000] * 240))

    with pytest.raises(ValueError, match="Source audio has a different SHA-256"):
        audio.normalize_story_build(
            build,
            tmp_path,
            load_video_profile(PROJECT_ROOT / "config/video.yaml"),
        )

    assert not (source.path.parent.with_name("guided_story-normalized") / source.path.name).exists()


def test_normalize_story_build_never_replaces_a_different_destination(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    build = audio.synthesize_story(
        one_line_book(),
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )
    source = build.lines[0]
    destination = source.path.parent.with_name("guided_story-normalized") / source.path.name
    write_pcm16_wav(destination, [2000, -2000] * 480, sample_rate=48_000)
    original_bytes = destination.read_bytes()
    original_sha256 = audio.sha256_file(destination)

    with pytest.raises(ValueError, match="Normalized audio destination has a different SHA-256"):
        audio.normalize_story_build(
            build,
            tmp_path,
            load_video_profile(PROJECT_ROOT / "config/video.yaml"),
        )

    assert destination.read_bytes() == original_bytes
    assert audio.sha256_file(destination) == original_sha256


def test_normalize_story_build_reuses_an_identical_destination(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    build = audio.synthesize_story(
        one_line_book(),
        pass_name="guided_story",
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )
    profile = load_video_profile(PROJECT_ROOT / "config/video.yaml")
    first = audio.normalize_story_build(build, tmp_path, profile)
    destination = first.lines[0].path
    first_inode = destination.stat().st_ino
    first_bytes = destination.read_bytes()

    second = audio.normalize_story_build(build, tmp_path, profile)

    assert second.lines[0].sha256 == first.lines[0].sha256
    assert destination.stat().st_ino == first_inode
    assert destination.read_bytes() == first_bytes


def test_normalize_vocabulary_build_preserves_query_and_cache_provenance(tmp_path: Path) -> None:
    audio = importlib.import_module("jgr.audio")
    normalize_vocabulary_build = getattr(audio, "normalize_vocabulary_build", None)
    assert normalize_vocabulary_build is not None, (
        "vocabulary build normalization has not been implemented"
    )
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    build = audio.synthesize_vocabulary(
        book,
        cast=load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml"),
        artifact_root=tmp_path,
        client=RecordingNemoClient(),
        pronunciation_dictionary=None,
    )

    normalized = normalize_vocabulary_build(
        build,
        tmp_path,
        load_video_profile(PROJECT_ROOT / "config/video.yaml"),
    )

    assert normalized.book_id == build.book_id
    assert normalized.warnings == build.warnings
    source_artifacts = (build.intro, *build.items)
    normalized_artifacts = (normalized.intro, *normalized.items)
    for source, result in zip(source_artifacts, normalized_artifacts, strict=True):
        report = audio.inspect_wav(result.path)
        assert result.path.parent.name == "vocabulary-normalized"
        assert result.query_path == source.query_path
        assert result.cache_key == source.cache_key
        assert result.sha256 == report.sha256
        assert result.duration_seconds == report.duration_seconds
        assert report.sample_rate == 48_000
        assert report.channels == 1
