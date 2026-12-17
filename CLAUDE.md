# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main：v1.15.0，只改名、換網址，功能等於 RouteRain v1.14.3。還沒給使用者裝。
- dev：v1.16.0，三個問題都修好、加了讓位程式，雲端真 Google 地圖看像素驗過；使用者 Chrome 還沒驗，外殼安裝連結已給。
- 新排程（cwa_fetch.yml）2026-12-17 手動跑過：22/22 縣市成功，授權碼正常；自動排程還沒看到第一次觸發。
- 使用者電腦上裝的還是舊的「Route Rain — 路線降雨預報」v1.14.3（browser-tools），資料也還讀舊 repo，所以舊排程先不能停。
- 機制：Google 地圖在主執行緒用 WebGL 畫（document-start 刪 OffscreenCanvas／transferControlToOffscreen），改寫它的線條 shader 換路線色；認路線看樣式貼圖的本體色（深藍紫、亮度 < 45、a ≥ 128）。細節見 docs/開發紀錄.md 與知識庫 12 號第 ⑥ 節。

## 下一步（使用者 2026-12-17 已授權整套直接做完）
1. （已完成）建 dev 與除錯外殼、讓位程式。
2. （已完成，v1.16.0）三個問題，根因與修法：
   - 小圈圈：矩陣後的 uniform1f 取最大的那個。
   - 離開面板擦不掉：地圖靜止時重跑 Google 的 rAF 回呼不會畫。改成叫它的鏡頭物件 moveTo 同一個位置、不跑動畫（`nudgeGoogle`，H＝2），雲端約 70 ms 就畫一幀，網址不變。`glShownLatest()` 記畫面上是不是最新內容，不是就補請。位置完全相同時 Google 只貼快取底圖，所以關閉面板時移 1e-9 度，讓路線變回藍色。
   - 急轉彎毛刺：`routeRedraw(gl, true)` 用 Google 的線段畫光暈、外框、填色三趟；光暈由內往外分 5 圈；級數交界的漸變由 `segmentLevels()` 算。靜止時 Google 的 VAO 裡屬性是關掉的，要用自己的 VAO，不然畫出空的、也沒有錯誤。
3. 給使用者外殼安裝連結（裝一次，並關掉舊的 Route Rain），在他的 Chrome 上實測：民生西路→石門洞繞圈機車路線。
4. `dev.js finish` → 給正式版連結 → 使用者確認後：停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡；提醒他刪舊腳本、換 RSS 訂閱網址（cwa_status.xml）。

## 交接（2026-12-17）
- 第 1 步「搬家、改名」做完了，從上面「下一步」的 1 開始。用量：舊串開場約 25.5 萬、交接時約 50 萬（估）。
- 使用者要裝的只有兩次：外殼一次、正式版一次。舊版（Route Rain）沒有讓位程式，裝外殼時要請他關掉舊的。
- 這是公開 repo：使用者給的路線網址含住家座標，不要放進來；測試用 tests/lab/url.txt（起終點已換成台北車站）。舊 repo 的 docs 與測試資料裡還有，清舊檔時一起刪（git 歷史仍會留著，怎麼處理先問他）。

## 使用者定案
- 粗色帶只在滑鼠在面板上、地圖沒在動時畫；其他時候只把 Google 的路線換色。
- 這次不做：深色主題（Google 網頁版沒有）、天氣更新頻率（排程每小時，實際一天 2～3 次）。

## 怎麼測
- tests/：test_panel、test_ribbon、test_focus、test_modes（可加 `--shots 目錄`）、test_route_pick、test_gl（Python＋Playwright，`--engines chromium`）；test_route_mask.js（要 acorn，用 NODE_PATH 指過去）、test_short_title.js。看完沒有 FAIL 才 commit。
- tests/test_segment_levels.js（`--mutants`）。
- tests/lab/check_ribbon.py：在雲端開真的 Google 地圖，看截圖像素驗三個修正（約 45 秒，改到色帶一定要跑）。
- tests/lab/repro.py：在雲端開真的 Google 地圖（偽裝顯示卡），重現小圈圈，並印出每次注入的模式與倍率。
- 遠端會自動 commit 氣象快取，推送前先 fetch 再 rebase。

## 待驗／待辦（從舊 repo 帶來）
- Firefox 全部沒驗。舊拖曳退路（原生鏡頭失敗才走到）會來回修正。只有經緯度的途經點，網址解析只算到 4 個控制點，沒查影響。
