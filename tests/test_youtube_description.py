from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BOOK_0001_TITLE_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0001-asa-desu/youtube/v7/title.txt"
)
BOOK_0001_DESCRIPTION_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt"
)
BOOK_0002_TITLE_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0002-aoi-kasa/youtube/v8/title.txt"
)
BOOK_0002_DESCRIPTION_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0002-aoi-kasa/youtube/v8/description.txt"
)
BOOK_0003_TITLE_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0003-eki-de/youtube/v8/title.txt"
)
BOOK_0003_DESCRIPTION_PATH = (
    ROOT
    / "books/level-0a/batch-0001/0003-eki-de/youtube/v8/description.txt"
)
BOOK_0001_METADATA_PATH = ROOT / "reports/batch-0001/0001-v7-youtube-metadata.md"

EXPECTED_BOOK_0001_TITLE = "日文分級讀本 0A #0001｜あさです｜附羅馬字・繁中字幕\n"
EXPECTED_BOOK_0002_TITLE = "日文分級讀本 0A #0002｜あおい かさ｜附羅馬字・繁中字幕\n"
EXPECTED_BOOK_0003_TITLE = "日文分級讀本 0A #0003｜えきで｜附羅馬字・繁中字幕\n"

EXPECTED_BOOK_0001_DESCRIPTION = """我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《あさです》是 Level 0A 的第 1 本日文分級讀本，適合剛開始學習日文的人。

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

EXPECTED_BOOK_0002_DESCRIPTION = """我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《あおい かさ》是 Level 0A 的第 2 本日文分級讀本，適合剛開始學習日文的人。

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

EXPECTED_BOOK_0003_DESCRIPTION = """我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

《えきで》是 Level 0A 的第 3 本日文分級讀本，適合剛開始學習日文的人。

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

FORBIDDEN_PUBLIC_MARKERS = (
    "SHA-256",
    "Upload source",
    "Publication state",
    "Post-upload",
    "studio.youtube.com",
    "manifest",
    "```",
)


def test_book_0001_youtube_title_is_copy_ready() -> None:
    title = BOOK_0001_TITLE_PATH.read_text(encoding="utf-8")

    assert title == EXPECTED_BOOK_0001_TITLE


def test_book_0002_youtube_title_is_copy_ready() -> None:
    title = BOOK_0002_TITLE_PATH.read_text(encoding="utf-8")

    assert title == EXPECTED_BOOK_0002_TITLE


def test_book_0003_youtube_title_is_copy_ready() -> None:
    title = BOOK_0003_TITLE_PATH.read_text(encoding="utf-8")

    assert title == EXPECTED_BOOK_0003_TITLE


def test_book_0001_youtube_description_is_copy_ready() -> None:
    description = BOOK_0001_DESCRIPTION_PATH.read_text(encoding="utf-8")

    assert description == EXPECTED_BOOK_0001_DESCRIPTION
    assert len(description) - len(description.rstrip("\n")) == 1
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0002_youtube_description_is_copy_ready() -> None:
    description = BOOK_0002_DESCRIPTION_PATH.read_text(encoding="utf-8")

    assert description == EXPECTED_BOOK_0002_DESCRIPTION
    assert len(description) - len(description.rstrip("\n")) == 1
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0003_youtube_description_is_copy_ready() -> None:
    description = BOOK_0003_DESCRIPTION_PATH.read_text(encoding="utf-8")

    assert description == EXPECTED_BOOK_0003_DESCRIPTION
    assert len(description) - len(description.rstrip("\n")) == 1
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0001_internal_metadata_references_public_copy() -> None:
    metadata = BOOK_0001_METADATA_PATH.read_text(encoding="utf-8")

    assert BOOK_0001_DESCRIPTION_PATH.relative_to(ROOT).as_posix() in metadata
    assert EXPECTED_BOOK_0001_DESCRIPTION not in metadata
