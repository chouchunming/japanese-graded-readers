# Book 0026 v8 upload continuation

- Attempted: `2026-12-08T19:48:31+08:00` (Asia/Taipei)
- Video ID: `kmiBZcSyc7o`
- Public URL pending complete verification: `https://www.youtube.com/watch?v=kmiBZcSyc7o`
- Result: `caption-and-readback-blocked-quota`

The upload obtained a video ID and custom thumbnail. Its canonical mode-`0600` receipt binds the
video to exact bundle fingerprint
`830659b1ecb11d01a0a63f56072f011f3d2c11ed6607ac6260ab59e0e51fedd4`, fixed channel
`UCXFj9stQjZbQk-qlcUQBvUw`, and requested public privacy. The YouTube Data API then returned
`quotaExceeded` while creating the first caption, before either caption was recorded and before final
authenticated read-back.

Do not create another upload. After quota reset, rerun the identical uploader command so it resumes
from this receipt, creates the Japanese and Traditional Chinese captions, and verifies the final public
state. The catalog remains `final_qc_passed`; no later bundle was sent during this quota window.
