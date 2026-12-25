# 日文分級讀本資料路徑

[讀本總目錄](../../books/README.md)可依書號查閱日文、繁中翻譯、單字和 YAML 原稿。[合輯目錄](../../compilations/README.md)可依書號查閱字幕、章節和校驗紀錄。

## 各級讀本

Level Start 使用 `S` 加四位數的書號，排在原本的四位數書號前。Level 0A–4 共用四位數書號。每十個書號為一個目錄批次，批次號也延續全系列編號。例如 `1201` 是 `batch-0121` 的第一本。規劃範圍沿用 [Level Start 規劃](level-start-reader-plan.md)、[Level 0–4 課程框架](level-0-to-4-curriculum-framework.md)及 [Level 0 子級規劃](level-0-1200-book-plan.md)。

| 級別 | 規劃書號 | 批次 | 路徑 |
| --- | --- | --- | --- |
| Start | S0001 起 | s0001 起 | `books/level-start/` |
| 0A | 0001–0300 | 0001–0030 | `books/level-0a/` |
| 0B | 0301–0600 | 0031–0060 | `books/level-0b/` |
| 0C | 0601–0900 | 0061–0090 | `books/level-0c/` |
| 0D | 0901–1200 | 0091–0120 | `books/level-0d/` |
| 1 | 1201–3200 | 0121–0320 | `books/level-1/` |
| 2 | 3201–4800 | 0321–0480 | `books/level-2/` |
| 3 | 4801–5800 | 0481–0580 | `books/level-3/` |
| 4 | 5801–6400 | 0581–0640 | `books/level-4/` |
| 0A 特輯 | 6401–6414 | 0641–0642 | `books/level-0a/` |

主題特輯沿用四位數書號，從 6401 接續主課程的規劃範圍，並依實際難度存入各級目錄。6401–6407 是藏王滑雪特輯的 Level 0A，6408–6414 是仙台旅遊特輯的 Level 0A。

每冊使用 `books/level-*/batch-####/####-<slug>/`。例如 [第 0031 本](../../books/level-0a/batch-0004/0031-shiroi-shatsu-desu-ka)在 `books/level-0a/batch-0004/0031-shiroi-shatsu-desu-ka/`，第 1201 本則使用 `books/level-1/batch-0121/1201-<slug>/`。Level 3 可分五本製作，Level 4 可分兩到三本製作，仍沿用表中的批次資料夾。

| 單冊檔案 | 用途 |
| --- | --- |
| `book.yaml` | 讀本唯一原稿。原文、讀音、翻譯、詞彙和分鏡資料在此維護。 |
| `script.ja.md` | 日文閱讀版，顯示該級別使用的假名及羅馬字。 |
| `translation.zh-TW.md`、`vocabulary.md` | 繁中閱讀版和單字表。 |
| `narration.ja.txt`、`storyboard.yaml` | 配音文字和分鏡匯出。 |
| `manifest*.json` | 已取得核准的單冊媒體紀錄與檔案校驗值。 |
| `images/sNN.webp`、`images/illustrations.json` | 每幕可直接瀏覽的 WebP 插圖，及其原尺寸素材、校驗值與下載位置。 |

## 合輯、課程與媒體

| 路徑 | 內容 |
| --- | --- |
| `compilations/<集合起號>-<集合迄號>/<合輯起號>-<合輯迄號>/` | 每部合輯的日文 SRT、繁中 SRT、章節及校驗紀錄。合輯收錄幾冊依實測片長決定。 |
| `curriculum/level-N/` | 各級課程計畫、書號安排和文法詞彙規劃。 |
| `catalog/books.yaml` | 有正式狀態紀錄的單冊媒體資料。全館查書入口為 `books/README.md`。 |
| `reports/` | 製作與審查證據。 |
| `output/authoring/`、`output/` | 待審原稿與本機製作過程檔案。 |
| 外部素材庫 `batch-####/`、`compilations/` | 原尺寸圖片、WAV 和 MP4，按原有批次與合輯路徑管理。 |
| [GitHub 插圖素材庫](https://github.com/chouchunming/japanese-graded-readers/releases/tag/illustration-masters-v1) | 按級別及批次下載原尺寸 WebP ZIP，壓縮包保留原有素材相對路徑與 SHA-256 清單。 |

每冊的 `images/` 目錄提供最長邊 1280 像素的閱讀用 WebP。原尺寸核准素材可透過
`images/illustrations.json` 中的下載連結取得。清單記錄各幕的原始 URI、原始及閱讀版
SHA-256、尺寸和可用性。下載 ZIP 後，將內容解壓到外部素材庫的根目錄，即可依
`book.yaml` 的相對路徑讀取原尺寸素材。尚缺圖片的幕會保留狀態紀錄。

使用 `scripts/publish_book_illustrations.py prepare` 從外部素材庫準備指定批次的
閱讀版與原尺寸 ZIP。將 ZIP 上傳至上述 Release 並核對 SHA-256，再用
`install` 安裝已驗證的批次清單及閱讀版圖片。完成後將單冊圖片和清單推送到
`main`。以 `--registered-review-root` 指定已完成插圖審查與註冊的製作目錄，即可先
備份經讀本原稿和註冊清單綁定的圖片；新合輯完成時也可用
`--require-compilation` 只納入已通過成片審查的圖片。

圖片修正時，將原尺寸素材註冊到新的版本化 URI，更新當前 `book.yaml`、分鏡、
閱讀版及 `images/illustrations.json`。GitHub Releases 新增含修正版及同冊素材的校驗 ZIP。
既有原尺寸素材及已產製影片的校驗紀錄保留為歷史證據，閱讀版沿用單幕的穩定瀏覽路徑。
若影片稍後才修正，在 [插圖與影片修正待辦](../../reports/visual-corrections/README.md)
註明原影片與新插圖的校驗值及待處理狀態。

原稿審核通過後移入其單冊目錄。用 `jgr batch export` 產生同目錄的閱讀與製作檔，再用 `uv run python scripts/update_book_index.py` 更新查書入口。
