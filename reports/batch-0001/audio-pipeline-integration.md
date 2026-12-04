# Batch 0001 audio pipeline integration

- Checked: 2026-12-04 (Asia/Taipei)
- Engine: VOICEVOX Nemo 0.26.0
- Image digest: `sha256:1d84571a9d2e13c7f9281ae12e0f40f88546a1d9ced8465c8e0ba512bf88e262`
- Cast validation: pass against live `/version` and `/speakers`
- Scope: book 0001 scene 01, preview pass (`speedScale=0.88`)

| Line | Role / style | Source WAV | Duration | Normalized WAV | Kana audit |
| --- | --- | --- | ---: | --- | --- |
| `s01-l01` | narrator / 10003 | `audio/0001/preview/s01-l01-8224505597e3.wav` | 6.517 s | `audio/0001/preview-normalized/s01-l01-8224505597e3.wav` | `ア'サデ_ス、イ'マワ/_シチジデ'_ス、トケイオ'/ミ'テ、ミナ'ハメオ/アケマ'_ス` |
| `s01-l02` | mina / 10005 | `audio/0001/preview/s01-l02-165c19f45029.wav` | 2.219 s | `audio/0001/preview-normalized/s01-l02-165c19f45029.wav` | `オハヨオ'、キョ'オモ/イ'イアサデ_ス` |

## QA evidence

- `s01-l01` source SHA-256: `b7fd57930d01087437cc3c186fa2035078b7ab01c96e606ba5c832c40121ab9d`
- `s01-l01` normalized SHA-256: `94a52b2773072ebbcd472ac3b972e0f79b2246028143edfc015e16a274c97923`
- `s01-l02` source SHA-256: `fdb4be3dd5feb2bd6e30b035735d5a07a884d7c49c40e1a2cf817aef8564ec04`
- `s01-l02` normalized SHA-256: `4eaf0765e18fabfc4ccde80cfc0f6229db62477b0bce05d5282547f07bdc4cf9`
- Both source files are 24 kHz mono, 16-bit RIFF/WAVE, non-silent and unclipped.
- Both normalized files are 48 kHz mono, 16-bit RIFF/WAVE, non-silent and unclipped.
- The engine query audit and cache metadata are stored beside each external source WAV.
- Pronunciation review warning: `ミナ` remains a manual proper-name hearing check for the pilot.
- The Nemo container was stopped after generation.
