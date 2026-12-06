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
- Visual support: all eight generated illustrations were inspected at original resolution and in sequence. One teapot remains coherent through tray staging and hot-water pouring, and s05 visibly serves three cups; identity, anatomy, crop safety, and accidental text/logo checks pass.

## Five vocabulary checks

The rows below assess canonical anchors against both source prompts and the generated illustrations.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | お茶 | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 2 | 飲みます | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 3 | 一緒 | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 4 | 温かい | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 5 | 話しました | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language or art review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Illustration review confirms the visible evidence at this checkpoint but cannot guarantee professional editorial or art-directing quality.
