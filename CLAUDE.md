# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main 與 dev：v1.17.2（2026-12-17）。使用者確認拖曳順了（v1.17.1）。v1.17.2 修 Firefox 換色停擺、路線資料跟地圖不同條；**等使用者在 Firefox 確認**。
- 剩下的差距：一直拖到新地方時，偶爾停 50～130 毫秒（10 秒約 18 次，原樣 1～4 次），來自地圖改在主執行緒畫。要不要處理看使用者手感。
- 除錯外殼：使用者已裝（4.0.0.1），目前關閉待命。
- 氣象資料：新版腳本讀**這個 repo** 的 cwa_cache.json（2026-12-17 查腳本確認；先前寫「還讀舊 repo」是錯的），舊 repo 的排程只剩舊的 Route Rain 在用。新排程 cwa_fetch.yml（每小時 30 分）手動跑過，但到 2026-12-17 16:18 為止**自動一次都沒觸發**，資料停在 10:32。GitHub 排程本來就常漏（舊 repo 實際一天 2～3 次）。開工先 `gh run list -R bgtsai/will-i-get-wet` 看有沒有 schedule 觸發的；沒有就查原因，必要時先手動跑一次。
- 使用者 Chrome 裝過兩份新版，另一個瀏覽器（推測 Firefox，藍色配色）也裝了新版；舊的 Route Rain 與多的那份刪了沒，還沒確認。
- 機制：document-start 刪 OffscreenCanvas／transferControlToOffscreen，逼 Google 在主執行緒用 WebGL 畫，再改寫它的線條 shader 換路線色。細節見知識庫 12 第 ⑥ 節。

## 下一步
### 1. 問使用者 v1.17.2 的結果（2026-12-17 發佈，還沒回覆）
- 在截圖那個瀏覽器（推測 Firefox）更新後：路線有沒有整條換色、粗色帶有沒有貼著 Google 的線？如果不是 Firefox，是哪個瀏覽器？
- 還是不對 → 請他截圖並按 ⓘ 看「地圖色帶」那行；雲端用 tests/lab/check_firefox.py 重現。
- 「拖到新地方偶爾頓一下」他在不在意？在意才談備案（背景執行緒換色，可行性見 docs/開發紀錄.md v1.17.1、知識庫 12 第 ⑥ 節），等於重寫，**做之前先問**。

### 2. 使用者確認正式版之後（做之前先問）
停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡。順序：先確認這個 repo 的自動排程有自己跑起來，而且使用者已刪掉舊的 Route Rain，才停舊的。再提醒他刪舊腳本、換 RSS 訂閱網址（cwa_status.xml）。

## 交接（2026-12-17）
- 用量：舊串開場約 25.5 萬、交接時約 59 萬（中間壓縮過一次）。
- 這是公開 repo：使用者給的路線網址含住家座標，不要放進來；測試用 tests/lab/url.txt（起終點已換成台北車站）。舊 repo 的 docs 與測試資料裡還有，清舊檔時一起刪（git 歷史仍會留著，怎麼處理先問他）。

## 使用者定案
- 粗色帶只在滑鼠在面板上、地圖沒在動時畫；其他時候只把 Google 的路線換色。
- 這次不做：深色主題（Google 網頁版沒有）、天氣更新頻率（排程每小時，實際一天 2～3 次）。

## 怎麼測
- tests/：test_panel、test_ribbon、test_focus、test_modes（可加 `--shots 目錄`）、test_route_pick、test_gl（Python＋Playwright，`--engines chromium`）；test_route_mask.js（要 acorn，用 NODE_PATH 指過去）、test_segment_levels.js、test_style_recheck.js（`--mutants`）、test_short_title.js。看完沒有 FAIL 才 commit。
- tests/lab/（雲端開真的 Google 地圖，偽裝顯示卡）：
  - check_ribbon.py：看截圖像素驗色帶（約 45 秒，改到色帶一定要跑）。
  - check_flight.py（飛行卡頓、網址晚更新、同級跳轉）、check_open.py（畫布晚排版、不用 WebGL）、check_twice.py（同頁兩份）。同一欄再點是取消固定、不會飛，測試要換欄點。
  - check_firefox.py：Firefox 真地圖（要 xvfb 與軟體 GL，用法在檔頭；改到 WebGL 攔截一定要跑）。
  - perf_drag.py：拖曳三組對照（沒腳本／只擋背景執行緒／腳本），量的是主執行緒。
  - sweep_zoom.py：每一格滾輪掃過各縮放級（約 5 分鐘）。
  - bg_probe.js：在使用者 Chrome 用 robots.txt 法量四種情況（用法在檔頭）。雲端沒有顯示卡，不能用來判斷順不順；順暢度一律在使用者 Chrome 量，要用「路線在畫面裡、連續縮放」這個動作。
  - repro.py：印出每次注入的模式與倍率。
- 使用者電腦上的「沒裝腳本」對照組：google.com.tw/maps 不符合 @match。
- 除錯外殼：bgtsai/userscript-dev-shell 的 `node dev.js start|push|status|finish`。
- 遠端會自動 commit 氣象快取，推送前先 fetch 再 rebase。

## 待驗／待辦（從舊 repo 帶來）
- 舊拖曳退路（原生鏡頭失敗才走到）會來回修正。只有經緯度的途經點，網址解析只算到 4 個控制點，沒查影響。
