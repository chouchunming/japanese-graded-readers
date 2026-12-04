# Book 0001 v4 audio and video review

- Book: `0001` — `あさです`
- Checked: 2026-12-04 (Asia/Taipei)
- Status: automated and visual QA passed; user hearing approval pending
- Publication: not uploaded to YouTube

## Immutable v3 baseline recorded before the v4 build

| Artifact | SHA-256 | Expected | Result |
| --- | --- | --- | --- |
| `video/0001/0001-preview-v3.mp4` | `471e87ec14eed5486931947346e26f4958461886b16ee8ff98c347e9eb08868a` | `471e87ec14eed5486931947346e26f4958461886b16ee8ff98c347e9eb08868a` | match |
| `video/0001/0001-final-v3.mp4` | `1cef185dc031661a613976fa20021ef113062fe0d985ca53d511aa77a67069bb` | `1cef185dc031661a613976fa20021ef113062fe0d985ca53d511aa77a67069bb` | match |
| `books/level-0a/batch-0001/0001-asa-desu/manifest.json` | `93883bf8372d6573eb1742aa0820370157971f35ebb0bf639c7f8fcb8f01b464` | recorded pre-build baseline | recorded |

The hashes were captured before any v4 generation. The legacy manifest and v3 MP4 bytes are
immutable evidence and must remain identical after the v4 build.

The same command was repeated after the final v4 build. All three hashes remained identical.

## v4 pilot artifacts

| Artifact | Path | SHA-256 |
| --- | --- | --- |
| Preview | `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-preview-v4.mp4` | `b43499d66daa23862294c669454fd6f7fbe924616d902b2b3a7d085cf91b83a1` |
| Final | `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/video/0001/0001-final-v4.mp4` | `d1548612e148cb2ecff2e52acb095c78f9bf2839c66f1dada3b1e4c7f25539c1` |
| Thumbnail | `/Users/vincent/Dropbox/應用程式/japanese-graded-readers-assets/batch-0001/thumbnails/0001-v4.jpg` | `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face` |
| Japanese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/ja.srt` | `e24cdfe2aa097d268b02a9ac8d0e70e06bb06f2a828341679acb49111102379e` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v4/zh-TW.srt` | `675f26f6aa20da2ea0d8f9fa35e50467a099638e4c62fa14858bfd1a6e2a5c54` |
| v4 manifest | `books/level-0a/batch-0001/0001-asa-desu/manifest-v4.json` | `fcf36a131ee697a833ff7b5e46098b973d018f3bb8e3ab8ef70f21dd4275aa7f` |

- Duration: `193.000` seconds
- Engine: VOICEVOX Nemo `0.26.0`, pinned image digest
  `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`
- Manifest state: `final_qc_passed`
- Machine QA report: `reports/batch-0001/0001-v4-media-qa.json`

## Automated media QA

| Check | Result |
| --- | --- |
| Container streams | one H.264 video stream and one AAC audio stream |
| Video | 1920×1080, 30 fps, `yuv420p`, faststart present |
| Audio | 48 kHz stereo, integrated loudness `-16.07` LUFS, true peak `-4.48` dBTP |
| Duration | exact `193.000` seconds |
| Black-frame scan | no black intervals |
| Canonical frame comparison | all 46 cue frames matched |
| Narration fingerprints | all 43 rendered audio cues passed the `0.9` minimum score |
| Overall | `passed: true`; no errors |

The deterministic preview and final render stages produced 47 matching Matroska hashes each
(46 cue segments plus the staged program), and the already approved preview/final MP4 hashes
remained unchanged.

## Exhaustive retained audio review

All 38 normalized WAV/query pairs were reviewed, not sampled:

| Pass | Clips | Locked style IDs | Speed |
| --- | ---: | --- | ---: |
| Guided story | 16 (`s01-l01` through `s08-l02`) | narrator `10003`; Mina `10005` | `0.88` |
| Listening story | 16 (`s01-l01` through `s08-l02`) | narrator `10003`; Mina `10005` | `0.96` |
| Vocabulary | 6 (`intro`, `v01`–`v05`) | narrator `10003` | `0.88` |

For every pair, the audit filename and WAV filename share the exact 64-character cache key.
The cache key was recomputed from the pinned engine digest, style, spoken text, pronunciation
override, pass parameters, and recorded query SHA-256. Every recorded query SHA-256 matched a
stable hash of its query object. Source/spoken text, speaker UUID, pronunciation-rule list,
style ID, and all pass overrides matched the book and locked configuration.

Every query contained non-empty kana and accent phrases; every phrase contained moras and a
valid accent position. Every normalized WAV was 48 kHz, mono, 16-bit PCM, non-silent,
non-clipped, and had positive duration and peak amplitude. The complete 38-file query-audit
inventory hash was `62310052f531c3af84f55263fc338442c69ff0f55f9e4304dbcf94134a676b99`
both before and after the final rerun.

The QA report and manifest each contain all 38 `audio-query:*` records with relative URIs and
file SHA-256 values. The `audio_qc_passed` transition contains exactly 76 audio evidence items:
38 normalized WAVs and their 38 query audits.

## Original-resolution visual review

| Evidence inspected | Result |
| --- | --- |
| Cover | clean composition and readable title |
| Longest/multi-ruby guided frame (`s01-l01`) | Japanese, ruby, romaji, and Chinese layout clean |
| Listening transition | exact `もういちど　ききましょう` text |
| Listening frames (`s01`–`s08`, one from every scene) | image-only canonical renders; no study text |
| Vocabulary intro | exact `ことば` and `kotoba` text |
| All five prompt/reveal pairs | prompts contain no Chinese; reveals add the matching Chinese meaning |
| Credit | exact `企画・制作：Vincent Chou／Japanese Graded Readers` and `音声：VOICEVOX Nemo` lines |

## Hearing hand-off

Human hearing approval has not been claimed. The listener should check the preview or final file
for voice identity, pronunciation, pacing, pauses, guided/listening contrast, vocabulary clarity,
and overall comfort, then approve the pilot or request changes before any remaining book is
rendered or uploaded.
