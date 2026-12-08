# Batch 0003 publication summary

## Local production state

| ID | Title | Duration | Final video SHA-256 | Bundle state | YouTube state |
| --- | --- | ---: | --- | --- | --- |
| 0021 | コップが あります | 188.567 s | `d44a2db74d07fb2d8cf27e70d39193691be01e720b04839927e06d36be0e976f` | exact 8 files | [public](https://www.youtube.com/watch?v=lLvjDnMsP-8) |
| 0022 | りんごも あります | 193.567 s | `437a3c0a88aa16e6e4e4a0883997e40dcd8b6402021f3944829836dd68d0798b` | exact 8 files | [public](https://www.youtube.com/watch?v=cSegkTuxAMA) |
| 0023 | スプーンは どこ？ | 182.833 s | `92d65d90d6120d933e4d96fd196e6ff61f5e6a09f40f6aa1f3ca19f6658ce61c` | exact 8 files | [public](https://www.youtube.com/watch?v=6Xb8fHMtsNQ) |
| 0024 | やさいを あらいます | 191.633 s | `36a551b28c2e69547e1f7ff403c3483d8c515a41ae264fd7e9494ee7cf6f0f30` | exact 8 files | [public](https://www.youtube.com/watch?v=ChgNaV6FOSc) |
| 0025 | パンを えらびます | 190.233 s | `14b49563b111da7d5710b4f759030130e1fd8bc5e1b2df3950f10718c79e0b64` | exact 8 files | [public](https://www.youtube.com/watch?v=ZXrCOYr7P90) |
| 0026 | ことりの あさ | 195.700 s | `46ab02057aac7b9d82e06ef82b35ed325ae60d5bbbeea640902dbb5e598ccb3b` | exact 8 files | resumable `kmiBZcSyc7o`; captions blocked by quota |
| 0027 | こうえんへ いきましょう | 189.300 s | `280f1f73480f100a07fe27a3961a8ec9462c1d3af422b610ee3841362bde9ed1` | exact 8 files | waiting for quota |
| 0028 | バスていへ いきましょう | 186.033 s | `81dd23a9d7ce1e235989b9d6dead95a077f4c5453f7704c01af51302c5544eb4` | exact 8 files | waiting for quota |
| 0029 | かばんを もちましょう | 194.867 s | `40493e7a73a72b8fdf970fc67605f8df79c5dc44493709a99381b23ea6355e1f` | exact 8 files | waiting for quota |
| 0030 | あめの おくりもの | 190.833 s | `b2c1251b97185e40293d9a5c975767712f51bc7770085ace5ee15608da7f2d6a` | exact 8 files | waiting for quota |

Catalog entries `0021`–`0025` are `youtube_public` after authenticated public read-back. Entries
`0026`–`0030` remain `final_qc_passed` until their complete authenticated read-back passes. The bundles
are under `output/youtube/batch-0003/<id>-<slug>/v8/` and contain the final MP4, Japanese and Traditional
Chinese SRT files, thumbnail, title, description, checksum file, and upload checklist.

## Upload queue

Books `0018`–`0025` completed public read-back in order. Book `0026` has resumable video ID
`kmiBZcSyc7o`; its thumbnail is set, but quota expired during the first caption creation. The safe next
order after quota reset is `0026`, then `0027`–`0030`. The identical uploader command must resume
`0026` from its receipt; it must not create a second upload.
