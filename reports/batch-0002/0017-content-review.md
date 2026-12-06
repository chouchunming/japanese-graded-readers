# 0017《あたらしい くつ》內容審查

- Title: あたらしい くつ
- Communicative purpose: Try and choose a pair of shoes
- Level / schema: 0A / 3
- Scenes / lines / Japanese characters: 8 / 18 / 210
- Automated source validation: pass（0 errors, 0 warnings；human review notes: naturalness, image_semantics）

## Language and alignment review

- Japanese naturalness self-review: 藍黑兩雙鞋、先後試穿、尺寸判斷、店內走動、選擇與購買保持明確物件對應。
- Span / reading / romaji: every line and vocabulary item composes exactly from non-empty schema-3 spans; kanji units carry readings, unit romaji is whitespace-free, and explicit word boundaries reproduce the canonical modified-Hepburn line romaji.
- Traditional Chinese translation: each line has a complete Taiwan Traditional Chinese rendering that follows the visible action and preserves actor, object, direction, quantity, and completion state.
- Visual support: every scene has a concrete Traditional Chinese visual brief, English generation prompt, registered character list, location, and time. The prompts preserve the required object/action sequence and subtitle-safe composition.

## Five vocabulary checks

| # | Anchor | Scene-backed check | Result |
| --- | --- | --- | --- |
| 1 | 靴 | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 2 | 新しい | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 3 | 履きます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 4 | 歩きます | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |
| 5 | 買います | exact approved anchor; unique lemma; scene ID resolves; source prompt makes the referent/action visible | pass |

## Limitation

This is automated validation plus author self-review, not professional Japanese-language review. The Japanese, readings, romaji, and translations should receive native-speaker editorial review before publication. Visual-support review covers source briefs and prompts only: no illustration or media was created or inspected in this checkpoint, so actual image semantics, anatomy, text artifacts, and continuity remain pending the illustration task.
