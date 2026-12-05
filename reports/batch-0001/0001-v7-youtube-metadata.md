# Book 0001 v7 YouTube metadata

- Visibility: `unlisted`
- Category: `Education`
- Audience: not made for kids
- Target channel ID: `UCXFj9stQjZbQk-qlcUQBvUw`
- Target channel Studio URL: `https://studio.youtube.com/channel/UCXFj9stQjZbQk-qlcUQBvUw`
- Channel confirmation: owner confirmed this channel is dedicated to the graded-reader project
- Upload source: `video/0001/0001-final-v7.mp4`
- Upload-source SHA-256: `8cdcaf5ca53837b98b79385ac5200c21bb3feab1c62098b1068ab981c59661c6`
- Thumbnail source: `thumbnails/0001-v7.jpg`
- Thumbnail SHA-256: `98665916123c978346899bce8abaf64f02fe82c545f94327b0de0a114582face`
- Japanese subtitle source: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/ja.srt`
- Japanese subtitle SHA-256: `e24cdfe2aa097d268b02a9ac8d0e70e06bb06f2a828341679acb49111102379e`
- Traditional Chinese subtitle source: `books/level-0a/batch-0001/0001-asa-desu/subtitles/v7/zh-TW.srt`
- Traditional Chinese subtitle SHA-256: `675f26f6aa20da2ea0d8f9fa35e50467a099638e4c62fa14858bfd1a6e2a5c54`
- Publication state: uploaded but remote acceptance failed; do not mark `youtube_unlisted`

## Title

```text
日文分級讀本 0A #0001｜あさです｜附羅馬字・繁中字幕
```

## Public description source

Copy the complete contents of
`books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt` into YouTube Studio.
Do not copy this internal metadata report.

## Post-upload read-back

- Checked: `2026-12-05T19:30:29+08:00`
- Video ID: `aCEqpUclQ5k`
- Canonical URL: `https://www.youtube.com/watch?v=aCEqpUclQ5k`
- Channel ID: `UCXFj9stQjZbQk-qlcUQBvUw` — matches the owner-confirmed target
- Remote title: `0001 早安` — does not match the approved title
- Remote description: contains the approved public content, but every non-empty line after the first paragraph begins with two extra spaces; it is not a byte-for-byte match for `books/level-0a/batch-0001/0001-asa-desu/youtube/v7/description.txt`
- Remote visibility: `isUnlisted: false`; the watch page is accessible without authentication — fails the required `unlisted` gate
- Remote captions: `ja` and `zh-TW` caption tracks are present
- Remote thumbnail: a YouTube thumbnail is present; the approved custom-thumbnail match could not be established from public metadata
- Acceptance: failed; `isUnlisted` remains `false` and the remote description has the two-space-per-line mismatch described above; keep the catalog below `youtube_unlisted`

Re-run remote read-back after correcting visibility, title, description, and thumbnail. Do not mark
the catalog as `youtube_unlisted` until every check passes.
