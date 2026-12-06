# Batch 0002 learning and narrative map

Each book stands alone, uses the approved Level 0A grammar set, and gives every vocabulary anchor a
visible scene. Non-core story language is declared in the corresponding `book.yaml` with the
existing scene-backed `lexical_exceptions` mechanism; this batch does not widen the global lexicon.

| ID | Slug | Public title | Communicative purpose | Grammar IDs | Vocabulary anchors |
| --- | --- | --- | --- | --- | --- |
| `0011` | `akai-post` | あかい ポスト | Find a postbox and mail a letter | `location`, `existence`, `masu-present` | 手紙・郵便局・道・右・入れます |
| `0012` | `pan-o-tsukurimasu` | パンを つくります | Follow a short bread-making sequence | `masu-present`, `invitation`, `polite-adjective-predicate` | パン・作ります・塩・水・食べます |
| `0013` | `bus-wa-mada` | バスは まだ？ | Wait for and ask about a bus | `question`, `masu-negative`, `masu-present` | バス・待ちます・時計・来ます・乗ります |
| `0014` | `shizukana-toshokan` | しずかな としょかん | Find, choose, and borrow a book | `location`, `polite-adjective-predicate`, `masu-present` | 図書館・本・静か・選びます・借ります |
| `0015` | `atsui-hi` | あつい ひ | Respond to a hot day with visible choices | `polite-adjective-predicate`, `desire`, `masu-negative` | 暑い・水・帽子・木・休みます |
| `0016` | `migi-desu-ka-hidari-desu-ka` | みぎですか、ひだりですか | Ask for and follow simple walking directions | `question`, `location`, `masu-present` | 右・左・道・曲がります・着きます |
| `0017` | `atarashii-kutsu` | あたらしい くつ | Try and choose a pair of shoes | `question`, `polite-adjective-predicate`, `masu-present` | 靴・新しい・履きます・歩きます・買います |
| `0018` | `omoi-kaban` | おもい かばん | Notice that a bag is heavy and repack it | `polite-adjective-predicate`, `question`, `masu-present` | 鞄・重い・本・出します・軽い |
| `0019` | `yoru-no-sanpo` | よるの さんぽ | Observe visible features on an evening walk | `existence`, `polite-adjective-predicate`, `masu-present` | 夜・月・星・川・歩きます |
| `0020` | `ocha-o-nomimashou` | おちゃを のみましょう | Invite friends to tea and close the batch warmly | `invitation`, `masu-present`, `masu-past` | お茶・飲みます・一緒・温かい・話しました |

## Deliberate reuse and exceptions

- Shared high-frequency anchors such as `道`, `水`, `本`, and `歩きます` recur in different visible
  tasks so learners meet familiar language without repeated three-line sequences.
- Non-core anchors and connective language are allowed only when their source book records a
  concrete reason and one or more supporting scene IDs. Typical examples are the postbox slot,
  bread-making steps, shade and hat choices, shoe fitting, and evening riverside details.
- The twenty-book release gate normalizes Japanese lines and rejects any identical continuous
  three-line window across books `0001`–`0020`.

The following approved vocabulary anchors use a source-local, scene-backed exception because the
validator does not classify the lemma as Level 0A core in that context. All other anchors validate
as core language. `お茶` already exists conceptually in the level lexicon, but its segmented token
form still requires a local phrase exception; the global lexicon remains unchanged.

| ID | Scene-backed exception anchors |
| --- | --- |
| `0011` | `入れる` |
| `0012` | none |
| `0013` | none |
| `0014` | none |
| `0015` | `帽子`, `木` |
| `0016` | `曲がる`, `着く` |
| `0017` | `靴`, `履く` |
| `0018` | `出す` |
| `0019` | `夜`, `月`, `星`, `川` |
| `0020` | `お茶` (tokenization-bound phrase exception) |
