# Batch 0001 text-render review

- Checked: 2026-12-04 (Asia/Taipei)
- Font: bundled Noto Sans CJK JP variable OTF
- Output contract: 1920×1080 scene/cards; 1280×720 thumbnails
- Samples: books 0001, 0005 and 0010 under external `video/render-samples/`

## Automated checks

- Ruby is centered over its base span; a wider reading reserves the larger run width.
- Wrapping occurs only between configured spans, never inside a kanji/ruby pair.
- Text bounds remain inside the 120 px horizontal safe margins and above y=1010.
- Repeated rendering of the same input has an identical SHA-256.
- Every inspected scene/card is 1920×1080; every thumbnail is 1280×720 and below 2 MB.
- Credit text is exactly `音声：VOICEVOX Nemo`.

## Visual inspection

The cover, longest line, multiple-ruby line, available question line, thumbnail and credit samples were
inspected at contact-sheet and original resolution. The three books retain an adult editorial look,
the active sentence uses a muted warm accent, inactive sentences remain readable, ruby does not collide
with base text, and no sampled text is clipped or crowded. The warm-ivory panel preserves contrast while
leaving the illustration visible.

Representative scene hashes:

- 0001 longest/ruby: `c6c1ceb6c9ffe74fefaa37c6cc1b5deabb2dc418822da7c96a314ee9c2d46ffa`
- 0005 longest: `adaabed089ab790401a68822c3d27b3383fcf6389395a53f8c734a086e5fda55`
- 0005 question: `8e1ad08072b008eb422f0e6a185a59a02b2fa3d2adb80729d9594af764455823`
- 0010 longest/ruby: `66b725407ec8381f598e467f62b3d601cf4e6c8b9fee6ef0162adae7c274480e`

Representative card hashes:

- 0001 cover: `18e17fddfd5e038e22db70988bfe02ab553dd27bb73ac5ab3ff227140974e9a2`
- 0005 cover: `e932d5e514a3fb32a9c6787a7aeba22982d0b5a6865f8681feeda7ea3b71b184`
- 0010 cover: `d72742ab849e36be6f1680547e3edbee41c635377fbb25035b6180c02b1fe257`
- Credit: `cd938b98629814e2997ae41ee0486f2b5062aab68ec47a93d79abc437a1fa5aa`
