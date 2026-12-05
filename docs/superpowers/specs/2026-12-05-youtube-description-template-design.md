# YouTube Description Template Design

## Goal

Create a concise, learner-facing YouTube description for the Japanese graded-reader series. The
description must clearly disclose the self-study and correction policy without exposing internal
paths, hashes, publication gates, or QA records.

## Audience and language

- Primary audience: Traditional Chinese readers beginning Japanese study.
- Primary language: Traditional Chinese.
- English: one short correction notice for non-Chinese viewers.
- Japanese appears only where it is part of the book title or production credit.

## Public description structure

Every description uses this order:

1. A prominent Traditional Chinese self-study and possible-error disclosure.
2. Book title, level, sequence number, and a one-sentence learner-facing introduction.
3. A three-step viewing flow: guided reading, no-text listening replay, and vocabulary review.
4. Subtitle, voice, and production credits.
5. A short English self-study and correction notice.
6. Three to five relevant hashtags.

## Approved template for book 0001

```text
我是日文自學者。這套分級讀本未經日文教師或母語者專業校對，發音、用字、文法、羅馬字或字幕可能有錯誤。如果你發現問題，歡迎留言附上時間點與建議；我會查證並在後續版本修正。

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
```

## Series reuse

For later Level 0A books, change only the Japanese title, book number, and learner-facing
introduction unless the learning flow, subtitle languages, voice engine, or production credit
actually changes. The disclosure and correction policy remain fixed.

## Excluded content

Never paste these into the public description:

- local or repository paths;
- SHA-256 values or manifest details;
- channel preflight or publication-state records;
- remote read-back diagnostics;
- catalog gates, internal review status, or implementation notes;
- Markdown headings or fenced-code markers from the internal metadata document.

## Acceptance

The public description passes when its text exactly matches the approved public block, contains the
required disclosure and credits, and contains none of the excluded internal material. Publication
status and technical read-back remain in the internal metadata report only.
