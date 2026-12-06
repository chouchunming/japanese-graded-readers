# 0013《バスは まだ？》內容審查

- Title: バスは まだ？
- Communicative purpose: Wait for and ask about a bus
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 17 / 205
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 作者逐句檢查「もうすぐ来ますか」的近未來語意與「もう一度」看鐘的重複語意，並移除結尾懸空站立動作。此結論仍待母語編輯審閱。
- Span / reading / romaji: automated composition checks pass for every line and vocabulary item; they establish internal schema alignment, not linguistic naturalness or pronunciation quality.
- Traditional Chinese translation: the author compared the repaired timing and repeated-action lines with their translations; automated validation checks presence and alignment, not idiomatic translation quality.
- Visual support: all eight generated illustrations were inspected at original resolution and in sequence. The s06 `バス` anchor shows the arriving blue bus and the waiting/arrival sequence is coherent; identity, anatomy, crop safety, and accidental text/logo checks pass.

## Five vocabulary checks

The rows below assess canonical anchors against both source prompts and the generated illustrations.

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | バス | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 2 | 待ちます | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 3 | 時計 | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 4 | 来ます | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |
| 5 | 乗ります | exact approved anchor; unique lemma; scene ID resolves; source prompt and generated illustration make the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language or art review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Illustration review confirms the visible evidence at this checkpoint but cannot guarantee professional editorial or art-directing quality.
