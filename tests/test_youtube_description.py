from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BOOK_0001_METADATA_PATH = ROOT / "reports/batch-0001/0001-v7-youtube-metadata.md"

BOOK_METADATA = {
    "0001": ("batch-0001", "0001-asa-desu", "v7", "あさです"),
    "0002": ("batch-0001", "0002-aoi-kasa", "v8", "あおい かさ"),
    "0003": ("batch-0001", "0003-eki-de", "v8", "えきで"),
    "0004": ("batch-0001", "0004-coffee-o-kudasai", "v8", "コーヒーを ください"),
    "0005": ("batch-0001", "0005-neko-wa-doko", "v8", "ねこは どこ？"),
    "0006": ("batch-0001", "0006-super-de", "v8", "スーパーで"),
    "0007": ("batch-0001", "0007-kyou-wa-yasumi", "v8", "きょうは やすみ"),
    "0008": ("batch-0001", "0008-shashin-o-torimasu", "v8", "しゃしんを とります"),
    "0009": ("batch-0001", "0009-sanji-ni-kimasu", "v8", "さんじに きます"),
    "0010": ("batch-0001", "0010-aoi-shiori", "v8", "あおい しおり"),
    "0011": ("batch-0002", "0011-akai-post", "v8", "あかい ポスト"),
    "0012": ("batch-0002", "0012-pan-o-tsukurimasu", "v8", "パンを つくります"),
    "0013": ("batch-0002", "0013-bus-wa-mada", "v8", "バスは まだ？"),
    "0014": ("batch-0002", "0014-shizukana-toshokan", "v8", "しずかな としょかん"),
    "0015": ("batch-0002", "0015-atsui-hi", "v8", "あつい ひ"),
    "0016": (
        "batch-0002",
        "0016-migi-desu-ka-hidari-desu-ka",
        "v8",
        "みぎですか、ひだりですか",
    ),
    "0017": ("batch-0002", "0017-atarashii-kutsu", "v8", "あたらしい くつ"),
    "0018": ("batch-0002", "0018-omoi-kaban", "v8", "おもい かばん"),
    "0019": ("batch-0002", "0019-yoru-no-sanpo", "v8", "よるの さんぽ"),
    "0020": ("batch-0002", "0020-ocha-o-nomimashou", "v8", "おちゃを のみましょう"),
    "0021": ("batch-0003", "0021-koppu-ga-arimasu", "v8", "コップが あります"),
    "0022": ("batch-0003", "0022-ringo-mo-arimasu", "v8", "りんごも あります"),
    "0023": ("batch-0003", "0023-supuun-wa-doko", "v8", "スプーンは どこ？"),
    "0024": ("batch-0003", "0024-yasai-o-araimasu", "v8", "やさいを あらいます"),
    "0025": ("batch-0003", "0025-pan-o-erabimasu", "v8", "パンを えらびます"),
    "0026": ("batch-0003", "0026-kotori-no-asa", "v8", "ことりの あさ"),
    "0027": ("batch-0003", "0027-kouen-e-ikimashou", "v8", "こうえんへ いきましょう"),
    "0028": ("batch-0003", "0028-basutei-e-ikimashou", "v8", "バスていへ いきましょう"),
    "0029": ("batch-0003", "0029-kaban-o-mochimashou", "v8", "かばんを もちましょう"),
    "0030": ("batch-0003", "0030-ame-no-okurimono", "v8", "あめの おくりもの"),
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
    batch, directory, version, _ = BOOK_METADATA[book_id]
    return ROOT / "books/level-0a" / batch / directory / "youtube" / version / filename


def expected_title(book_id: str) -> str:
    _, _, _, title = BOOK_METADATA[book_id]
    return f"日文分級讀本 0A #{book_id}｜{title}｜附羅馬字・繁中字幕\n"


def expected_description(book_id: str) -> str:
    batch, _, _, title = BOOK_METADATA[book_id]
    ordinal = int(book_id)
    hashtags = (
        "#日文學習 #日本語 #分級讀本 #JapaneseGradedReader #VOICEVOX"
        if batch == "batch-0001"
        else "#日文學習 #日文分級讀本 #多讀"
    )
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

{hashtags}
"""


@pytest.mark.parametrize("book_id", BOOK_METADATA)
def test_youtube_title_is_copy_ready(book_id: str) -> None:
    title = metadata_path(book_id, "title.txt").read_text(encoding="utf-8")

    assert title == expected_title(book_id)
    assert len(title.rstrip("\n")) <= 100
    assert len(title) - len(title.rstrip("\n")) == 1


@pytest.mark.parametrize("book_id", BOOK_METADATA)
def test_youtube_description_is_copy_ready(book_id: str) -> None:
    description = metadata_path(book_id, "description.txt").read_text(encoding="utf-8")

    assert description == expected_description(book_id)
    assert len(description) <= 5000
    assert len(description) - len(description.rstrip("\n")) == 1
    assert not any(marker in description for marker in FORBIDDEN_PUBLIC_MARKERS)


def test_book_0001_internal_metadata_references_public_copy() -> None:
    description_path = metadata_path("0001", "description.txt")
    metadata = BOOK_0001_METADATA_PATH.read_text(encoding="utf-8")

    assert description_path.relative_to(ROOT).as_posix() in metadata
    assert expected_description("0001") not in metadata
