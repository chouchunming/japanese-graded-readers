# Third-party notices

This project creates original content. External resources are used only as references or tools
under their own terms.

- [Tadoku Japanese graded readers](https://tadoku.org/japanese/en/graded-readers-en/) — difficulty
  reference only; no stories, illustrations, or distinctive layouts are copied.
- [Tadoku levels](https://tadoku.org/japanese/en/what-is-tadoku-en/) — broad extensive-reading
  guidance used as one input to the project's independently defined levels.

## VOICEVOX Nemo

- Official product: <https://voicevox.hiroshiba.jp/nemo/>
- Voice-library terms: <https://voicevox.hiroshiba.jp/nemo/term/>
- Engine source and API overview: <https://github.com/VOICEVOX/voicevox_nemo_engine>
- Engine release: <https://github.com/VOICEVOX/voicevox_nemo_engine/releases/tag/0.26.0>
- Engine terms source:
  <https://github.com/VOICEVOX/voicevox_resource/blob/main/voicevox_nemo/engine/engine_manifest_assets/terms_of_service.md>
- Terms checked: 2026-12-04 (Asia/Taipei)
- Required audio credit: `VOICEVOX Nemo`
- Pinned container: `voicevox/voicevox_nemo_engine:cpu-ubuntu24.04-0.26.0`
- Pulled Linux arm64 digest:
  `voicevox/voicevox_nemo_engine@sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`
- Live engine version: `0.26.0`; the checked image listens on container port `50121`.

The engine is a build tool and is not copied into this repository. Generated audio remains subject to
the current Nemo voice-library terms, including the credit requirement and prohibited uses.

## Bundled font

- **Noto Sans CJK JP Variable OTF 2.004** — copyright 2014–2021 Adobe, Google and the
  Noto project authors; distributed under the SIL Open Font License 1.1.
- Official release: <https://github.com/notofonts/noto-cjk/releases/tag/Sans2.004>
- Pinned source commit: `523d033d6cb47f4a80c58a35753646f5c3608a78`
- Font source: `Sans/Variable/OTF/NotoSansCJKjp-VF.otf`
- Font SHA-256: `ab2728702f90d2ae900309f299dc3c2b075010888a1a8a67fbd5b4c6aff713a0`
- License source: `LICENSE` at the same commit
- License SHA-256: `6a73f9541c2de74158c0e7cf6b0a58ef774f5a780bf191f2d7ec9cc53efe2bf2`
- The unmodified license text is stored at `assets/fonts/OFL.txt`.
