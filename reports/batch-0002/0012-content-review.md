# 0012《パンを つくります》內容審查

- Title: パンを つくります
- Communicative purpose: Follow a short bread-making sequence
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 16 / 209
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查加鹽後「もう一度」混合、麵團整形為兩個小麵包、烤箱成品與分享順序。此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared source and translation line by line after the repeat-action and shaping repairs; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: the `パン` anchor now points to s06, whose source brief and prompt show two baked golden loaves. No generated image was inspected, so actual visibility and continuity remain unverified.

## Five vocabulary checks

The rows below assess canonical anchors and source prompt text only; `pass` does not certify a generated image.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | パン | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 2 | 作ります | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 3 | 塩 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 4 | 水 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 5 | 食べます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Visual-support review covers source briefs and prompts only: no illustration or media was created or inspected in this checkpoint, so actual image semantics, anatomy, text artifacts, and continuity remain pending the illustration task.
