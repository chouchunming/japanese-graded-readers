# 0016《みぎですか、ひだりですか》內容審查

- Title: みぎですか、ひだりですか
- Communicative purpose: Ask for and follow simple walking directions
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 17 / 205
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查兩次詢問、左右轉與抵達路線；s07 現將「這裡是圖書館」與可見書本圖示分為兩個敘述，不再宣稱兩者等同。此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared the repaired library-cue lines with their translations; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: source continuity now keeps Yuki with Mina through the route and the source prompt treats the book icon as a cue only. No generated image was inspected, so actual visibility and continuity remain unverified.

## Five vocabulary checks

The rows below assess canonical anchors and source prompt text only; `pass` does not certify a generated image.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | 右 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 2 | 左 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 3 | 道 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 4 | 曲がります | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 5 | 着きます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Visual-support review covers source briefs and prompts only: no illustration or media was created or inspected in this checkpoint, so actual image semantics, anatomy, text artifacts, and continuity remain pending the illustration task.
