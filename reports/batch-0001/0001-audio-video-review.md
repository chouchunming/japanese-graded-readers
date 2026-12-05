# Book 0001 audio and video review

- Book: `0001` — `あさです`
- Checked: 2026-12-04 (Asia/Taipei)
- Status: automated and visual QC passed; user hearing approval pending
- Publication: not uploaded to YouTube

## Locked cast

| Role | Audition card | VOICEVOX Nemo style | Pass speeds |
| --- | ---: | ---: | --- |
| Narrator | 10 | 10003 | 0.88 / 0.96 |
| Mina | 01 | 10005 | 0.88 / 0.96 |

The batch fallback cast remains cards 07, 13 and 16 for female roles and cards 23 and 26 for male
roles. The end card credit is exactly `音声：VOICEVOX Nemo`.

## Audio and pronunciation

- Generated and inspected 16 unique lines in both passes (32 normalized WAV files).
- Every normalized source is 48 kHz mono PCM and passed non-silence, clipping and truncation checks.
- Every VOICEVOX kana/accent query was retained beside its source WAV and reviewed.
- The initial query for `ミナは目を` incorrectly joined the topic particle and following noun. The
  deterministic pronunciation rule `ミナはめを` → `ミナは、めを` was added, both affected pass
  files were regenerated, and the corrected query now separates `ミナは` and `目を`.
- The first pass uses the requested slower 0.88 speed; the read-along pass uses 0.96.

## Timeline, subtitles and text

- Canonical semantic timeline: 150.004 seconds; globally quantized 30 fps render: exactly 150.000
  seconds (4,500 frames).
- Structure: 3-second cover, 16 first-pass lines, 2-second transition, 16 read-along lines and
  4-second credit.
- Japanese and Traditional Chinese SRT files each contain 32 monotonic, non-overlapping cues and
  round-trip through the project parser.
- Ruby, active-line highlighting and safe-area constraints passed automated checks. Representative
  cover, first pass, transition, read-along and credit frames were inspected at original resolution.

## Final MP4 quality gate

| Check | Result |
| --- | --- |
| Container duration | 150.000000 s; exactly 4,500 frames |
| Video | H.264, 1920×1080, 30 fps, `yuv420p` |
| Audio | AAC, 48 kHz, stereo |
| Integrated loudness | -16.07 LUFS (target -16 LUFS) |
| True peak | -4.48 dBTP (limit -1.5 dBTP) |
| Streaming layout | faststart present |
| Decode | full-file decode completed without errors |
| Black detection | no unexpected black interval detected |
| Cue-boundary drift | maximum 0.000333 s across all 35 staged cues |
| Source binding | Timeline, 35 cue frames, 32 WAV files, 35 rendered segments, staged video and final MP4 matched their recorded SHA-256 values |
| Rendered-content binding | All 35 cue midpoint frames matched globally and in 120×120 local tiles; the credit glyph mask matched the rendered `音声：VOICEVOX Nemo` text; all 32 narration windows matched their designated WAV fingerprints |
| Completeness gate | Both canonical SRTs, thumbnail and canonical rendered credit verified |
| Thumbnail | 1280×720, 163,652 bytes, below YouTube's 2 MB limit |

## Deliverables

| Artifact | SHA-256 |
| --- | --- |
| Final MP4 (`0001-final-v3.mp4`) | `1cef185dc031661a613976fa20021ef113062fe0d985ca53d511aa77a67069bb` |
| Preview MP4 (`0001-preview-v3.mp4`) | `471e87ec14eed5486931947346e26f4958461886b16ee8ff98c347e9eb08868a` |
| Thumbnail | `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face` |
| Japanese SRT | `52f9fda198a80d6f351ed6c07ae1ce5c648357dce97963f38684368af00db56f` |
| Traditional Chinese SRT | `3b533f59105b720193bdbf594c42b39648f861f20ccba6604f06cf6a9412b968` |

User hearing approval is the remaining pilot gate before rendering books 0002–0010 or uploading any
video. The hearing review should focus on the card-10 narrator, narrator/Mina separation, line pauses,
and the corrected `ミナは目を` phrase near the beginning.

The first render is retained as superseded evidence. It independently rounded every segment and
accumulated 126 ms of timing drift before the credit. The `v2`/`v3` renderer plans every boundary on
one global 30 fps clock and writes explicit concat durations. `v3` was rebuilt with the strengthened
QA implementation; its final and preview MP4 bytes are identical to `v2`, while its newly generated
intermediate containers have fresh provenance. The final gate rejects wrong-frame, missing-credit,
silent-narration and non-silent wrong-audio fixtures. Generated artifacts use an atomic no-replace
operation so a concurrent different-hash file cannot be overwritten. The final gate also rejects a
rendered MP4 whose credit line has been erased, even when the rest of the frame remains unchanged.
