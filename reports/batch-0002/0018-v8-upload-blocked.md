# Book 0018 v8 upload continuation

- Attempted: `2026-12-08T12:05:00+08:00` (Asia/Taipei)
- Video ID: `Daw6sHGw-Rk`
- Public URL pending verification: `https://www.youtube.com/watch?v=Daw6sHGw-Rk`
- Result: `thumbnail-and-readback-blocked-quota`

The upload obtained a video ID and the canonical mode-`0600` receipt binds it to exact bundle
fingerprint `9dc90e52171b95330c82cb60c4d12c86fab6b5025963f434e7bff897f248a563`, fixed channel
`UCXFj9stQjZbQk-qlcUQBvUw`, and requested public privacy. The YouTube Data API then returned
`quotaExceeded` while setting the custom thumbnail, before caption creation and final authenticated
read-back. Do not create another upload. After quota reset, rerun the identical uploader command so it
resumes from this receipt, sets the thumbnail and both captions, and verifies the final public state.

The catalog remains `final_qc_passed` until authenticated remote read-back completes. No later bundle
was sent during this exhausted quota window.

## Resolution

On `2026-12-08T19:48:31+08:00`, the identical uploader command resumed video `Daw6sHGw-Rk`, set the
thumbnail, created both captions, and passed authenticated public read-back. The final state is recorded
in `reports/batch-0002/0018-v8-public-readback.md`; no duplicate video was created.
