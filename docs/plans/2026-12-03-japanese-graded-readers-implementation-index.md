# 日文分級讀本有聲書庫：首批十本實作索引

日期：2026-12-03；2026-12-04 以 v4 pilot 關卡更新

現行依據：[專案設計](../design.md)、[v4 初級學習體驗設計](../superpowers/specs/2026-12-04-beginner-video-learning-design.md)與 [v4 pilot 實作計畫](../superpowers/plans/2026-12-04-beginner-video-v4-pilot.md)。

現行執行順序是：

1. [基礎專案與內容驗證](2026-12-03-japanese-graded-readers-foundation-implementation.md)與 [首批十本內容與插畫](2026-12-03-japanese-graded-readers-content-pack-implementation.md) 作為已完成基礎與歷史證據。
2. 執行 [v4 初級學習影片 pilot](../superpowers/plans/2026-12-04-beginner-video-v4-pilot.md)，只產生書籍 `0001` 的 v4 pilot 並停在使用者視聽驗收關卡。
3. 只有在使用者明確接受 `0001 v4` 後，才撰寫並執行獨立的 `0002`–`0010` v4 rollout 計畫，並為每本建立個別 QA 證據。
4. 只有在 v4 rollout 完成且再次取得使用者發布授權後，才撰寫可執行的 v4 不公開發布計畫；未到該關卡不得進行 OAuth、YouTube 上傳或播放清單 mutation。

[原 Audio/Video 計畫](2026-12-03-japanese-graded-readers-audio-video-implementation.md) 與 [原 Publishing 計畫](2026-12-03-japanese-graded-readers-publishing-implementation.md) 現均為保留實作證據與安全設計的歷史參考，不可直接執行。後續計畫可重用其仍有效的安全關卡，但必須以 v4 路徑、當時遠端狀態與新的使用者授權重新驗證。

## 階段交付

| 階段 | 可獨立驗收的結果 | 外部狀態 |
|---|---|---|
| 1 | 私人 GitHub repository、資料模型、0A 驗證器、manifest 與 CI | 建立 private repo；不碰 YouTube |
| 2 | 十本通過 0A 驗證的原稿、分鏡、角色／場景 bible 與完整插畫 | 推送工作分支；不生成音訊 |
| 3 | 書籍 `0001` 的 v4 pilot：鎖定 Nemo 聲線、v4 日／中字幕、1080p preview/final、自動與視覺 QA，以及使用者聽檢交付 | 素材只留在耐久本機庫；不碰 YouTube；`0002`–`0010` 等待使用者接受 pilot 與新 rollout 計畫 |
| 4 | 待規劃：`0002`–`0010` v4 rollout 與逐本 QA | 只在使用者接受 `0001 v4` 後開始；未授權前不產生其餘媒體 |
| 5 | 待規劃：v4 不公開影片、播放清單、遠端讀回與 catalog 回寫 | 依賴 rollout 完成與新的使用者授權；原 Publishing 計畫不可執行 |

每個階段完成後都要有可推送的 checkpoint commit。若下一階段被帳號、授權或人工選擇阻擋，先前成果仍是完整可恢復的交付，不把未發布誤報為已發布。

## 規格覆蓋

| 正式規格要求 | 實作位置 |
|---|---|
| 0A 長度、詞彙、文法、成人語氣 | Foundation Tasks 2–5；Content Tasks 2–12 |
| 十個原創題材與溫暖日系插畫 | Content Tasks 1–12 |
| 固定旁白／男女角色 Nemo 聲線 | `config/voice-cast.yaml`；v4 Pilot Task 4 依語意用途驗證與使用鎖定聲線 |
| v4 引導故事第一遍（日文＋ruby＋Level 0A–1D 羅馬字）、image-only 重聽第二遍、延後顯示繁中的單字複習 | v4 Pilot Tasks 4–9；原 Audio/Video Tasks 5–8 已 superseded |
| 語意時間軸、日文字幕與可開關繁中字幕 | v4 Pilot Task 5（timeline 與 delayed subtitles）、Task 8（版本化字幕產物）與 Task 10（`0001` pilot 交付） |
| 1080p、發音、音畫、延後答案、image-only 與授權 QA | v4 Pilot Task 7（final evidence QA）、Task 8（可重建 build gate）與 Task 10（pilot 自動／視覺／使用者聽檢關卡） |
| 私人 GitHub、耐久素材與可恢復 manifest | Foundation Tasks 1–5；v4 Pilot Tasks 3、8 與 10 |
| YouTube 不公開、播放清單與回寫 | 待 `0001 v4` 使用者接受、`0002`–`0010` rollout 完成及新 v4 publishing plan 核准；目前無可執行 task |
| 單本失敗不重做整批 | Foundation Task 4；v4 Pilot Tasks 3、7–8 的 immutability 與 fail-closed gate |
| 公開前另加日語母語校對 | 本批只做私人不公開試讀，不越過該邊界 |
