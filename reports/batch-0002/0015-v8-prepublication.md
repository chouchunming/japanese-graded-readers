# Book 0015 v8 prepublication readiness

## State

Book `0015` (`あつい ひ`) has a completed immutable v8 local media build, Japanese and
Traditional Chinese subtitles, technical QA, original-resolution visual evidence, and an
idempotent eight-file upload bundle. It is **not uploaded or published** and remains
`assets_ready` in the catalog by owner instruction while YouTube uploads are paused.

- v8 manifest SHA-256:
  `b1f9b493b6410ccb0b6e46aa849c6e452c4e0b4d34390a4faea5a4561f36bf20`
- Final MP4 SHA-256:
  `e773aed3b0480ec3750744ff12f237ae4b9535c8a32b312accda89a72c6af1ca`
- Bundle fingerprint:
  `b1543f1f14fabac4935a43d29a28c3d0868facf382c04779383717a683ffa817`
- Remote video ID: none
- Canonical execute receipt: not created

No publication report, remote read-back report, or catalog final-state change is claimed.

## Local acceptance evidence

- The pinned VOICEVOX Nemo engine digest and version `0.26.0` were verified before the live
  build, together with the required styles `10000`, `10003`, `10004`, `10005`, and `10008`.
- Counts were derived from this book's 16 story lines and five vocabulary items: 38 source
  queries, 46 canonical frames, 204 manifest outputs, and 96 permitted build intermediates.
- All 35 manifest inputs and all 204 outputs matched their recorded size and SHA-256.
- The 171.100-second final MP4 is H.264/AAC, 1920×1080, 30 fps, `yuv420p`, 48 kHz stereo,
  faststart enabled, -16.08 LUFS, and -4.50 dBTP.
- Independent full decode, production black-frame detection, subtitle semantics,
  role/style/speed, thumbnail, frame inventory, and prompt/reveal gates passed. No black interval
  or stray temporary artifact was found.
- Original-resolution checks covered 26 guided/vocabulary frames and 16 image-only listening
  frames. The 3920×15808 contact sheet and measured alignment passed with zero pixel center
  error, no wrapping, and no clipping or overlap found during visual inspection.
- With the engine stopped and `127.0.0.1:50121` unavailable, the exact build command exited zero
  by immutable reuse. All 301 v8 files and both visual-evidence files retained identical inode,
  size, mtime, and SHA-256.
- Two bundle runs retained exactly eight regular nonsymlink files, seven checksum entries, and
  identical inode, size, mtime, and SHA-256 values.
- The uploader validation-only run reported `mode: dry-run` and `remote_mutations: false` for
  channel `UCXFj9stQjZbQk-qlcUQBvUw`, exact bundle fingerprint, and `ja`/`zh-TW` captions. It
  created no receipt and made no YouTube mutation.

Automated and owner media checks are not professional Japanese-language review. The prepared
description retains the self-study disclosure, possible-error notice, and correction invitation.

## Safe continuation

Do not upload while the owner pause remains active. Continue only after the owner explicitly
reports that the YouTube upload quota has reset:

1. Re-run the dry run and require this exact immutable bundle fingerprint, fixed channel, title,
   and caption languages.
2. Make one execute attempt without subscriber notifications.
3. Require a complete canonical receipt, authenticated remote read-back, and anonymous public
   evidence before advancing the catalog to `youtube_public` or creating publication/read-back
   reports.
