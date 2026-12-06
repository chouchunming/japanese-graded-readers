# 0017《あたらしい くつ》內容審查

- Title: あたらしい くつ
- Communicative purpose: Try and choose a pair of shoes
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 18 / 209
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查藍黑兩雙鞋、先後試穿、尺寸判斷、店內走動與購買；s06 以「楽に歩きます」表達穿鞋後走路輕鬆。此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared the repaired comfort statement with the visible walking action; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: source briefs and prompts distinguish the blue and black pairs through trial, walking, choice, and purchase. No generated image was inspected, so actual visibility and continuity remain unverified.

## Five vocabulary checks

The rows below assess canonical anchors and source prompt text only; `pass` does not certify a generated image.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | 靴 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 2 | 新しい | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 3 | 履きます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 4 | 歩きます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 5 | 買います | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Visual-support review covers source briefs and prompts only: no illustration or media was created or inspected in this checkpoint, so actual image semantics, anatomy, text artifacts, and continuity remain pending the illustration task.
