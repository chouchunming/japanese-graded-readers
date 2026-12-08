# Book 0017 v8 upload continuation

- Attempted: `2026-12-08T08:32:08+08:00` (Asia/Taipei)
- Video ID: `mQpscpzClf0`
- Public URL pending verification: `https://www.youtube.com/watch?v=mQpscpzClf0`
- Result: `remote-readback-blocked-quota`

The upload obtained a video ID, set the custom thumbnail, and created receipt-bound `ja` and
`zh-TW` caption tracks. The YouTube Data API then returned `quotaExceeded` during final authenticated
read-back. The canonical receipt remains incomplete and binds the exact bundle fingerprint
`baec381616acdf6d5d56ac52942745f8d6d092758ab7aee8f737ce3c1c5fd4c2` to the fixed channel and
public privacy. Do not create another upload. After quota reset, rerun the identical uploader command
so it resumes from this receipt and verifies processed, thumbnail, and caption state.

The catalog remains `final_qc_passed` until authenticated remote read-back completes.

## Resolution

Authenticated read-back completed on `2026-12-08T12:04:00+08:00`; see
`reports/batch-0002/0017-v8-public-readback.md`. The catalog now records `youtube_public`.
