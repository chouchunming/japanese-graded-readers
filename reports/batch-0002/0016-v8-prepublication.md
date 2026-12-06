# Book 0016 v8 prepublication readiness

## State

Book `0016` (`みぎですか、ひだりですか`) has a completed immutable v8 local media build,
Japanese and Traditional Chinese subtitles, technical QA, original-resolution visual evidence,
and an idempotent eight-file upload bundle. It is **not uploaded or published** and remains
`assets_ready` in the catalog by owner instruction while YouTube uploads are paused.

- v8 manifest SHA-256:
  `698aa3657784a6332547a1935fed3c4c657894e0cac73d0543b9f569ee170ae7`
- Final MP4 SHA-256:
  `8d01cd81b20f5b0c726ba3f28c06ae5534c70ca3bad60d014db7b92f0c615834`
- Bundle fingerprint:
  `a43b3bbc9c5699dea01ff4d949bb013a44de9faa9edb17b2616fd336fd6d21cf`
- Remote video ID: none
- Canonical execute receipt: not created

No publication report, remote read-back report, or catalog final-state change is claimed.

## Local acceptance evidence

- The pinned VOICEVOX Nemo engine digest and version `0.26.0` were verified before the live
  build, together with the required styles `10000`, `10003`, `10004`, `10005`, and `10008`.
- Counts were derived from this book's 17 story lines and five vocabulary items: 40 source
  queries, 48 canonical frames, 214 manifest outputs, and 100 permitted build intermediates.
- All 35 manifest inputs and all 214 outputs matched their recorded size and SHA-256.
- The 177.233-second final MP4 is H.264/AAC, 1920×1080, 30 fps, `yuv420p`, 48 kHz stereo,
  faststart enabled, -16.15 LUFS, and -4.50 dBTP.
- Independent full decode, production black-frame detection, subtitle semantics,
  role/style/speed, thumbnail, frame inventory, and prompt/reveal gates passed. No black interval
  or stray temporary artifact was found.
- Original-resolution checks covered 27 guided/vocabulary frames and 17 image-only listening
  frames. The 3920×17024 contact sheet and measured alignment passed with zero pixel center
  error, no wrapping, and no clipping or overlap found during visual inspection.
- With the engine stopped and `127.0.0.1:50121` unavailable, the exact build command exited zero
  by immutable reuse. All 315 v8 files and both visual-evidence files retained identical inode,
  size, mtime, and SHA-256.
- Two bundle runs retained exactly eight regular nonsymlink files, seven checksum entries, and
  identical inode, size, mtime, and SHA-256 values. Every copied payload byte-matched its
  canonical source.
- The uploader validation-only run reported `mode: dry-run` and `remote_mutations: false` for
  channel `UCXFj9stQjZbQk-qlcUQBvUw`, the exact bundle fingerprint, and `ja`/`zh-TW` captions. It
  created no receipt, did not authorize OAuth, and made no YouTube query or mutation.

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
