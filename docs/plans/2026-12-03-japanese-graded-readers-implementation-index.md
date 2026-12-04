# 日文分級讀本有聲書庫：首批十本實作索引

日期：2026-12-03  
依據：[正式設計規格](../specs/2026-12-03-japanese-graded-readers-audiobook-library-design.md)

首批十本跨越四個可獨立驗收的子系統，因此拆成四份計畫，必須依序執行：

1. [基礎專案與內容驗證](2026-12-03-japanese-graded-readers-foundation-implementation.md)
2. [首批十本內容與插畫](2026-12-03-japanese-graded-readers-content-pack-implementation.md)
3. [v4 初級學習影片 pilot](../superpowers/plans/2026-12-04-beginner-video-v4-pilot.md)
4. [GitHub 收尾與 YouTube 不公開發布](2026-12-03-japanese-graded-readers-publishing-implementation.md)

[原 Audio/Video 計畫](2026-12-03-japanese-graded-readers-audio-video-implementation.md) 現為保留實作證據的歷史文件；其學習順序與媒體產製要求已由 v4 plan 取代。

## 階段交付

| 階段 | 可獨立驗收的結果 | 外部狀態 |
|---|---|---|
| 1 | 私人 GitHub repository、資料模型、0A 驗證器、manifest 與 CI | 建立 private repo；不碰 YouTube |
| 2 | 十本通過 0A 驗證的原稿、分鏡、角色／場景 bible 與完整插畫 | 推送工作分支；不生成音訊 |
| 3 | 固定 Nemo 聲線、日／中字幕、十支 QA 通過的 1080p MP4 | 素材只留在耐久本機庫；不碰 YouTube |
| 4 | 十支不公開影片、Level 0A 不公開播放清單、回寫 catalog | 需要使用者完成一次 Google OAuth 頻道授權 |

每個階段完成後都要有可推送的 checkpoint commit。若下一階段被帳號、授權或人工選擇阻擋，先前成果仍是完整可恢復的交付，不把未發布誤報為已發布。

## 規格覆蓋

| 正式規格要求 | 實作位置 |
|---|---|
| 0A 長度、詞彙、文法、成人語氣 | Foundation Tasks 2–5；Content Tasks 2–12 |
| 十個原創題材與溫暖日系插畫 | Content Tasks 1–12 |
| 固定旁白／男女角色 Nemo 聲線 | Audio/Video Tasks 2–4 |
| v4 引導故事第一遍（日文＋ruby＋Level 0A–1D 羅馬字）、image-only 重聽第二遍、延後顯示繁中的單字複習 | v4 Pilot Tasks 4–9；原 Audio/Video Tasks 5–8 已 superseded |
| 日文時間軸與可開關繁中字幕 | Audio/Video Task 5 |
| 1080p、發音、音畫與授權 QA | Audio/Video Tasks 6–8 |
| 私人 GitHub、耐久素材與可恢復 manifest | Foundation Tasks 1–5；Publishing Task 1 |
| YouTube 不公開、播放清單與回寫 | Publishing Tasks 2–7 |
| 單本失敗不重做整批 | Foundation Task 4；各階段 manifest gate |
| 公開前另加日語母語校對 | 本批只做私人不公開試讀，不越過該邊界 |
