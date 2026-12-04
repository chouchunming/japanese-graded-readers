# Book 0001 v5 audio and video review

- Book: `0001` — `あさです`
- Checked: 2026-12-04 (Asia/Taipei)
- Status: automated and visual QA passed; user hearing approval pending
- Publication: not uploaded to YouTube

## Immutable earlier revisions

| Artifact | SHA-256 | Result |
| --- | --- | --- |
| Legacy manifest | `93883bf8372d6573eb1742aa0820370157971f35ebb0bf639c7f8fcb8f01b464` | unchanged |
| v4 manifest | `fcf36a131ee697a833ff7b5e46098b973d018f3bb8e3ab8ef70f21dd4275aa7f` | unchanged |
| v4 preview | `b43499d66daa23862294c669454fd6f7fbe924616d902b2b3a7d085cf91b83a1` | unchanged |
| v4 final | `d1548612e148cb2ecff2e52acb095c78f9bf2839c66f1dada3b1e4c7f25539c1` | unchanged |

The v5 build used a separate immutable namespace and did not replace legacy or v4 bytes.

## v5 pilot artifacts

| Artifact | Relative path | SHA-256 |
| --- | --- | --- |
| Preview | `video/0001/0001-preview-v5.mp4` | `b43499d66daa23862294c669454fd6f7fbe924616d902b2b3a7d085cf91b83a1` |
| Final | `video/0001/0001-final-v5.mp4` | `d1548612e148cb2ecff2e52acb095c78f9bf2839c66f1dada3b1e4c7f25539c1` |
| Thumbnail | `thumbnails/0001-v5.jpg` | `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face` |
| Japanese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v5/ja.srt` | `e24cdfe2aa097d268b02a9ac8d0e70e06bb06f2a828341679acb49111102379e` |
| Traditional Chinese subtitles | `books/level-0a/batch-0001/0001-asa-desu/subtitles/v5/zh-TW.srt` | `675f26f6aa20da2ea0d8f9fa35e50467a099638e4c62fa14858bfd1a6e2a5c54` |
| v5 manifest | `books/level-0a/batch-0001/0001-asa-desu/manifest-v5.json` | `c44a05c197853a54eae80f953b03698229139c842cfc8d607e2ad6377b7cba1f` |

- Duration: `193.000` seconds
- Engine: VOICEVOX Nemo `0.26.0`, pinned image digest
  `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`
- Manifest state: `final_qc_passed`
- Machine QA report: `reports/batch-0001/0001-v5-media-qa.json`

The v5 preview, final video, thumbnail, and subtitles are byte-identical to their v4 counterparts.
The revision changes the retained provenance chain and immutable-retry verification, not the approved
visual or audible program.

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

The machine QA report contains 203 output records; the immutable manifest contains those records
plus the QA report itself, for exactly 204 outputs.

## Complete audio provenance

All 38 clips retain four independently hashed artifacts:

| Evidence class | Count | Purpose |
| --- | ---: | --- |
| `audio-source:*` | 38 | immutable Nemo synthesis WAV |
| `audio-source-query:*` | 38 | schema-1 synthesis request and query audit |
| `audio:*` | 38 | normalized production WAV |
| `audio-query:*` | 38 | schema-2 source-to-normalized provenance audit |

Each schema-2 audit binds the synthesis query, source WAV, and normalized WAV by relative URI and
SHA-256. Automated QA verified all 38 chains and the manifest cross-links before rendering. The
manifest also records all 46 canonical frames, primary media, subtitles, thumbnail, and QA report.

## Visual review and immutable retry

The v5 video hashes are identical to the original-resolution v4 files whose cover, guided text,
image-only listening pass, vocabulary prompt/reveal states, and exact credit text were visually
reviewed. The v5 build additionally re-rendered and compared all 46 canonical cue frames.

After the first successful build, the Nemo container was stopped and removed. The exact documented
v5 command was repeated with the engine offline. It returned the verified existing result without a
Nemo request; the manifest SHA-256 and modification time remained unchanged.

## Hearing hand-off

Human hearing approval has not been claimed. The listener should check the preview or final file for
voice identity, pronunciation, pacing, pauses, guided/listening contrast, vocabulary clarity, and
overall comfort. Do not render books `0002`–`0010` or upload to YouTube until the owner approves this
pilot or requests changes.
