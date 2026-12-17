# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main 與 dev：v1.17.0。小圈圈、離開面板擦不掉、急轉彎毛刺、捲滾輪後級數被拉走，雲端真 Google 地圖都驗過；使用者還沒明確說這幾項都好了。
- **沒解決（使用者 2026-12-17 明講）：面板收合、只剩路線換色時，拖曳與縮放仍比沒開腳本差非常多。**
- 除錯外殼：使用者已裝（4.0.0.1），目前關閉待命。
- 新排程 cwa_fetch.yml 手動跑過（22/22 縣市成功），自動排程還沒看到第一次觸發。資料還讀舊 repo，舊排程先不能停。
- 使用者 Chrome 上裝了兩份新版（v1.17.0 起後到的會退出並提示），另一個瀏覽器（看起來是 Firefox）還有舊的 Route Rain；要請他刪掉多的。
- 機制：document-start 刪 OffscreenCanvas／transferControlToOffscreen，逼 Google 在主執行緒用 WebGL 畫，再改寫它的線條 shader 換路線色。細節見知識庫 12 第 ⑥ 節。

## 下一步
### 1. 讓拖曳、縮放跟沒裝腳本一樣順（首要）
原因已量到：擋掉背景執行緒本身就慢，不跑腳本也一樣慢；腳本掛勾每秒只佔約 15 毫秒，再省掛勾沒用。
方向（提給使用者的，他要求交到新串進行）：讓 Google 照常在背景執行緒（Worker）畫，把換色程式放進 Worker。**先做可行性驗證，過了才搬程式。**在雲端依序驗，任何一項不行就停下來回報：
1. 不刪 API，攔 Worker 建構子，記下 Google 開了哪些 Worker、網址、type（classic／module）、地圖畫布交給哪一個。
2. 用 blob Worker 先跑自己的一小段，再 importScripts 原本的同源腳本（`…/m=wtd,b,mc`，以前查到 CSP 只有 report-only）。看地圖是否正常、相對網址（self.location）與 Trusted Types 有沒有擋。
3. Worker 裡包 WebGL 原型，確認抓得到線條 shader（頂點／片段長度 3092/964）與 bufferSubData，再把路線塗成一個固定色，截圖看像素。
4. **量地圖真正的順暢度**：在 Worker 裡數畫到螢幕的幀，比「原樣」與「注入後」。主執行緒的幀數看不出背景執行緒順不順，不能拿來下結論。
5. 在使用者 Chrome 用除錯外殼確認一次，請他拿「沒開腳本」比手感。

過了之後要搬：armGlHook、armRouteHook、routeDraw、routeRedraw、glInject、shader 改寫、樣式貼圖讀取、線段級數。要留意：
- Worker 沒有 DOM：canvas.clientWidth、unsafeWindow、GM 都不能用。
- 主執行緒 → Worker 傳路線、配色、滑鼠是否在面板；Worker → 主執行緒回相機與已換色狀態。
- findFrameAsker（請 Google 重畫）靠主執行緒的鏡頭物件找，背景模式找不找得到還不知道。
- 注入失敗要自動退回現在的做法，不能讓地圖開不起來。

### 2. 使用者確認正式版之後
停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡；提醒他刪舊腳本、換 RSS 訂閱網址（cwa_status.xml）。

## 交接（2026-12-17）
- 用量：舊串開場約 25.5 萬、交接時約 58 萬。
- 舊串授權（開 dev、測、給正式版直接做完）是針對當時那三個問題；背景執行緒換色的可行性驗證可以直接做，**要把整套搬進 Worker 之前先問使用者**（附驗證結果與量到的差距）。
- 這是公開 repo：使用者給的路線網址含住家座標，不要放進來；測試用 tests/lab/url.txt（起終點已換成台北車站）。舊 repo 的 docs 與測試資料裡還有，清舊檔時一起刪（git 歷史仍會留著，怎麼處理先問他）。

## 使用者定案
- 粗色帶只在滑鼠在面板上、地圖沒在動時畫；其他時候只把 Google 的路線換色。
- 這次不做：深色主題（Google 網頁版沒有）、天氣更新頻率（排程每小時，實際一天 2～3 次）。

## 怎麼測
- tests/：test_panel、test_ribbon、test_focus、test_modes（可加 `--shots 目錄`）、test_route_pick、test_gl（Python＋Playwright，`--engines chromium`）；test_route_mask.js（要 acorn，用 NODE_PATH 指過去）、test_segment_levels.js（`--mutants`）、test_short_title.js。看完沒有 FAIL 才 commit。
- tests/lab/（雲端開真的 Google 地圖，偽裝顯示卡）：
  - check_ribbon.py：看截圖像素驗色帶（約 45 秒，改到色帶一定要跑）。
  - check_flight.py（飛行卡頓、網址晚更新、同級跳轉）、check_open.py（畫布晚排版、不用 WebGL）、check_twice.py（同頁兩份）。同一欄再點是取消固定、不會飛，測試要換欄點。
  - perf_drag.py：拖曳三組對照（沒腳本／只擋背景執行緒／腳本），量的是主執行緒。
  - sweep_zoom.py：每一格滾輪掃過各縮放級（約 5 分鐘）。
  - repro.py：印出每次注入的模式與倍率。
- 使用者電腦上的「沒裝腳本」對照組：google.com.tw/maps 不符合 @match。
- 除錯外殼：bgtsai/userscript-dev-shell 的 `node dev.js start|push|status|finish`。
- 遠端會自動 commit 氣象快取，推送前先 fetch 再 rebase。

## 待驗／待辦（從舊 repo 帶來）
- Firefox 真地圖沒驗。舊拖曳退路（原生鏡頭失敗才走到）會來回修正。只有經緯度的途經點，網址解析只算到 4 個控制點，沒查影響。
