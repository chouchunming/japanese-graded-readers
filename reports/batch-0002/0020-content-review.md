# 0020《おちゃを のみましょう》內容審查

- Title: おちゃを のみましょう
- Communicative purpose: Invite friends to tea and close the batch warmly
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 16 / 207
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查托盤備茶、邀請、排杯、注水、上茶、共飲與道謝順序；s01 將茶葉、急須與熱水放上托盤，s04 把熱水注入同一急須。此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared the repaired tray-staging and hot-water/teapot lines with their translations; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: s01 and s04 source briefs/prompts keep one teapot through tray staging and hot-water pouring; s05 shows service into three cups without naming the pouring vessel. No generated image was inspected, so actual object identity and continuity remain unverified.

## Five vocabulary checks

The rows below assess canonical anchors and source prompt text only; `pass` does not certify a generated image.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | お茶 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 2 | 飲みます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 3 | 一緒 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 4 | 温かい | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 5 | 話しました | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Visual-support review covers source briefs and prompts only: no illustration or media was created or inspected in this checkpoint, so actual image semantics, anatomy, text artifacts, and continuity remain pending the illustration task.
