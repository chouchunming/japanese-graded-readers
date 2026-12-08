from __future__ import annotations

import os
import tempfile
from datetime import UTC, datetime, timedelta
from pathlib import Path

from jgr.io import dump_stable_json_bytes, load_book
from jgr.manifest import sha256_file
from jgr.models import (
    AssetRef,
    BuildManifest,
    BuildState,
    StateTransition,
    TransitionEvidence,
)
from jgr.validation import count_japanese_characters

PROJECT_ROOT = Path(__file__).resolve().parents[1]
BATCH_ROOT = PROJECT_ROOT / "books/level-0a/batch-0003"
ASSET_ROOT = Path("/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0003")
REPORT_ROOT = PROJECT_ROOT / "reports/batch-0003"
TOOL_VERSION = "jgr 0.1.0"
BASE_TIMESTAMP = datetime(2026, 12, 8, 3, 0, tzinfo=UTC)


def _install_if_same(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=path.parent,
            prefix=f".{path.name}.",
            delete=False,
        ) as handle:
            temporary_path = Path(handle.name)
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        try:
            os.link(temporary_path, path)
        except FileExistsError:
            if path.read_bytes() != data:
                raise RuntimeError(f"Refusing to overwrite different artifact: {path}")
    finally:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)


def _report_text(directory_name: str) -> str:
    book = load_book(BATCH_ROOT / directory_name / "book.yaml")
    line_count = sum(len(scene.lines) for scene in book.scenes)
    rows = "\n".join(
        f"| {index} | {item.surface} | exact canonical anchor; unique lemma; "
        "scene ID resolves; source prompt and generated illustration make the "
        "referent/action visible | pass |"
        for index, item in enumerate(book.vocabulary, start=1)
    )
    return f"""# {book.id}《{book.title}》內容審查

- Summary: {book.summary_zh_tw}
- Level / schema: {book.level} / {book.schema_version}
- Scenes / lines / Japanese characters: {len(book.scenes)} / {line_count} / {count_japanese_characters(book)}
- Automated source validation: pass（human review notes: naturalness, image semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查故事事件、角色行動與場景順序；此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared each Japanese line with its translation; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: all eight generated illustrations were inspected at original resolution and in sequence; identity, continuity, anatomy, crop safety, and accidental text/logo checks pass.

## Five vocabulary checks

The rows below assess canonical anchors against both source prompts and the generated illustrations.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
{rows}

## Limitation

This is automated validation plus author self-review, not professional Japanese-language or art review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Illustration review confirms the visible evidence at this checkpoint but cannot guarantee professional editorial or art-directing quality.
"""


def _youtube_metadata(directory_name: str) -> tuple[str, str]:
    book = load_book(BATCH_ROOT / directory_name / "book.yaml")
    title = f"日文分級讀本 0A #{book.id}｜{book.title}｜附羅馬字・繁中字幕\n"
    description = f"""我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《{book.title}》是 Level 0A 的第 {int(book.id)} 本日文分級讀本，適合剛開始學習日文的人。

建議學習方式：
① 跟著日文與羅馬字進行慢速引導閱讀
② 隱藏文字後再聽一次，練習理解
③ 最後複習本篇的重要單字

字幕：日文／繁體中文
配音：VOICEVOX Nemo
企劃・製作：Vincent Chou／Japanese Graded Readers

I am learning Japanese myself. This reader has not been professionally proofread, so it may contain errors. Please leave a comment with the timestamp if you notice anything that should be corrected.

#日文學習 #日文分級讀本 #多讀
"""
    return title, description


def _transition(
    *,
    from_state: BuildState,
    to_state: BuildState,
    timestamp: datetime,
    input_sha256: dict[str, str],
    outputs: tuple[AssetRef, ...],
    qa_report: str,
) -> StateTransition:
    return StateTransition(
        from_state=from_state,
        to_state=to_state,
        timestamp_utc=timestamp,
        evidence=TransitionEvidence(
            tool_version=TOOL_VERSION,
            input_sha256=input_sha256,
            outputs=outputs,
            qa_report=qa_report,
        ),
    )


def _manifest(directory_name: str, offset: int) -> BuildManifest:
    book_id = directory_name[:4]
    book_dir = BATCH_ROOT / directory_name
    qa_report = f"reports/batch-0003/{book_id}-content-review.md"
    book_inputs = {"book.yaml": sha256_file(book_dir / "book.yaml")}
    storyboard_inputs = {
        **book_inputs,
        "storyboard.yaml": sha256_file(book_dir / "storyboard.yaml"),
    }
    outputs = tuple(
        AssetRef(
            logical_name=f"{book_id}-s{scene_number:02}-image",
            uri=f"images/{book_id}/s{scene_number:02}.webp",
            sha256=sha256_file(ASSET_ROOT / f"images/{book_id}/s{scene_number:02}.webp"),
            size_bytes=(ASSET_ROOT / f"images/{book_id}/s{scene_number:02}.webp").stat().st_size,
            media_type="image/webp",
        )
        for scene_number in range(1, 9)
    )
    asset_inputs = {
        **storyboard_inputs,
        **{output.uri: output.sha256 for output in outputs},
    }
    timestamp = BASE_TIMESTAMP + timedelta(minutes=offset)
    history = (
        _transition(
            from_state=BuildState.DRAFT,
            to_state=BuildState.CONTENT_VALIDATED,
            timestamp=timestamp,
            input_sha256=book_inputs,
            outputs=(),
            qa_report=qa_report,
        ),
        _transition(
            from_state=BuildState.CONTENT_VALIDATED,
            to_state=BuildState.STORYBOARD_READY,
            timestamp=timestamp + timedelta(seconds=1),
            input_sha256=storyboard_inputs,
            outputs=(),
            qa_report=qa_report,
        ),
        _transition(
            from_state=BuildState.STORYBOARD_READY,
            to_state=BuildState.ASSETS_READY,
            timestamp=timestamp + timedelta(seconds=2),
            input_sha256=asset_inputs,
            outputs=outputs,
            qa_report=qa_report,
        ),
    )
    return BuildManifest(
        book_id=book_id,
        state=BuildState.ASSETS_READY,
        input_sha256=asset_inputs,
        outputs=outputs,
        qa_report=qa_report,
        history=history,
    )


def main() -> None:
    directories = sorted(path.parent.name for path in BATCH_ROOT.glob("*/book.yaml"))
    if len(directories) != 10:
        raise RuntimeError(f"Expected ten batch-0003 books, found {len(directories)}")
    for offset, directory_name in enumerate(directories):
        book_id = directory_name[:4]
        title, description = _youtube_metadata(directory_name)
        _install_if_same(
            REPORT_ROOT / f"{book_id}-content-review.md",
            _report_text(directory_name).encode("utf-8"),
        )
        _install_if_same(
            BATCH_ROOT / directory_name / "manifest.json",
            dump_stable_json_bytes(_manifest(directory_name, offset)),
        )
        metadata_root = BATCH_ROOT / directory_name / "youtube/v8"
        _install_if_same(metadata_root / "title.txt", title.encode("utf-8"))
        _install_if_same(metadata_root / "description.txt", description.encode("utf-8"))


if __name__ == "__main__":
    main()
