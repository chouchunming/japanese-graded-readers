from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BOOK_ROOT = ROOT / "books/level-0a/batch-0001"
BOOK_0001_METADATA_PATH = ROOT / "reports/batch-0001/0001-v7-youtube-metadata.md"

BOOK_METADATA = {
    "0001": ("0001-asa-desu", "v7", "あさです"),
    "0002": ("0002-aoi-kasa", "v8", "あおい かさ"),
    "0003": ("0003-eki-de", "v8", "えきで"),
    "0004": ("0004-coffee-o-kudasai", "v8", "コーヒーを ください"),
    "0005": ("0005-neko-wa-doko", "v8", "ねこは どこ？"),
    "0006": ("0006-super-de", "v8", "スーパーで"),
    "0007": ("0007-kyou-wa-yasumi", "v8", "きょうは やすみ"),
    "0008": ("0008-shashin-o-torimasu", "v8", "しゃしんを とります"),
    "0009": ("0009-sanji-ni-kimasu", "v8", "さんじに きます"),
    "0010": ("0010-aoi-shiori", "v8", "あおい しおり"),
}

FORBIDDEN_PUBLIC_MARKERS = (
    "SHA-256",
    "Upload source",
    "Publication state",
    "Post-upload",
    "studio.youtube.com",
    "manifest",
    "```",
)


def metadata_path(book_id: str, filename: str) -> Path:
    directory, version, _ = BOOK_METADATA[book_id]
    return BOOK_ROOT / directory / "youtube" / version / filename


def expected_title(book_id: str) -> str:
    _, _, title = BOOK_METADATA[book_id]
    return f"日文分級讀本 0A #{book_id}｜{title}｜附羅馬字・繁中字幕\n"


def expected_description(book_id: str) -> str:
    _, _, title = BOOK_METADATA[book_id]
    ordinal = int(book_id)
    return f"""我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《{title}》是 Level 0A 的第 {ordinal} 本日文分級讀本，適合剛開始學習日文的人。

建議學習方式：
① 跟著日文與羅馬字進行慢速引導閱讀
② 隱藏文字後再聽一次，練習理解
③ 最後複習本篇的重要單字

字幕：日文／繁體中文
配音：VOICEVOX Nemo
企劃・製作：Vincent Chou／Japanese Graded Readers

I am learning Japanese myself. This reader has not been professionally proofread, so it may contain errors. Please leave a comment with the timestamp if you notice anything that should be corrected.

#日文學習 #日本語 #分級讀本 #JapaneseGradedReader #VOICEVOX
"""


@pytest.mark.parametrize("book_id", BOOK_METADATA)
def test_youtube_title_is_copy_ready(book_id: str) -> None:
    title = metadata_path(book_id, "title.txt").read_text(encoding="utf-8")

    assert title == expected_title(book_id)


@pytest.mark.parametrize("book_id", BOOK_METADATA)
def test_youtube_description_is_copy_ready(book_id: str) -> None:
    description = metadata_path(book_id, "description.txt").read_text(encoding="utf-8")

    assert description == expected_description(book_id)
    assert len(description) - len(description.rstrip("\n")) == 1
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0001_internal_metadata_references_public_copy() -> None:
    description_path = metadata_path("0001", "description.txt")
    metadata = BOOK_0001_METADATA_PATH.read_text(encoding="utf-8")

    assert description_path.relative_to(ROOT).as_posix() in metadata
    assert expected_description("0001") not in metadata
