from __future__ import annotations

import importlib
import importlib.util
import io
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


def test_synthesize_book_keeps_line_order_applies_pass_parameters_and_reuses_cache(
    tmp_path: Path,
) -> None:
    audio = importlib.import_module("jgr.audio")
    synthesize_book = getattr(audio, "synthesize_book", None)
    assert synthesize_book is not None, "book synthesis has not been implemented"
    book = load_book(PROJECT_ROOT / "books/level-0a/batch-0001/0001-asa-desu/book.yaml")
    book = book.model_copy(update={"scenes": (book.scenes[0],)})
    cast = load_voice_cast(PROJECT_ROOT / "config/voice-cast.yaml")
    client = RecordingNemoClient()

    first = synthesize_book(
        book,
        pass_name="preview",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    second = synthesize_book(
        book,
        pass_name="preview",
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
    assert [line.reused for line in second.lines] == [True, True]
    assert len(client.audio_query_calls) == 2
    assert len(client.synthesis_calls) == 2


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

    original = audio.synthesize_book(
        book,
        pass_name="preview",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    overridden = audio.synthesize_book(
        book,
        pass_name="preview",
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

    build = audio.synthesize_book(
        book,
        pass_name="preview",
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
        audio.synthesize_book(
            book,
            pass_name="preview",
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
    first = audio.synthesize_book(
        book,
        pass_name="preview",
        cast=cast,
        artifact_root=tmp_path,
        client=client,
        pronunciation_dictionary=None,
    )
    first.lines[0].path.write_bytes(pcm16_wav_bytes([2000, -2000] * 240))

    with pytest.raises(ValueError, match="different SHA-256"):
        audio.synthesize_book(
            book,
            pass_name="preview",
            cast=cast,
            artifact_root=tmp_path,
            client=client,
            pronunciation_dictionary=None,
        )
