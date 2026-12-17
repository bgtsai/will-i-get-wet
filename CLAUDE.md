# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main 與 dev：v1.17.2，**使用者確認 Firefox 換色與粗色帶都正常**（2026-12-17）。舊的 Route Rain 已刪；Chrome 多裝的那份新版刪了沒，還沒回答。
- **v1.18.1 在分支 bg-worker（修毛刺、拉近時加寬），等使用者確認**，還沒進 dev／main。預設改成背景執行緒畫粗色帶、一直顯示；設定裡「地圖色帶」可換回舊做法或疊在地圖上。
- 氣象資料：改由 Dispatcher V3（Google Apps Script，watchingeye2K/RSS_workflows 的 dispatcher/targets/will_i_get_wet.json）每小時 30 分觸發，GitHub 排程與間隔檢查已拿掉。16:46 手動執行 `tick` 觸發成功，token 沒問題。
- Dispatcher V3 今天停擺約 2 小時 20 分（15:52～18:12），18:12、18:24 已自己恢復，沒有重建觸發器，原因不明（知識庫 25 第 ⑪ 節）。
- 除錯外殼：使用者已裝（4.0.0.1），目前關閉待命。
- 正式版機制：document-start 刪 OffscreenCanvas／transferControlToOffscreen，逼 Google 在主執行緒用 WebGL 畫，再改寫線條 shader 換路線色。細節見知識庫 12 第 ⑥ 節。

## 下一步
### 1. v1.18.1 實機確認
- Firefox：雲端開不了真的 Google 地圖（代理憑證不受信任；改憑證的指令被自動模式擋下，沒有再試），只在 Firefox 引擎＋模擬地圖驗過。由使用者從 bg-worker 裝：路線有沒有粗色帶、拖曳縮放順不順、ⓘ 有沒有變紅。
- Chrome：看順暢度與網格重算（程式裡 `__rrBg.state.build`＝[頂點數, 毫秒]）。

### 2. 轉正（確認之後）
放進 dev 再到 main，照知識庫 33 第 ⑪ 節用 dev.js。clone userscript-dev-shell 跟改憑證寫在同一個指令裡被擋，不知道擋的是哪一個；先問使用者能不能執行 dev.js。

### 3. 清舊檔（做之前先問）
條件之一：氣象每小時自動更新要穩定。停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡。條件：自動觸發恢復且穩定（舊的 Route Rain 已刪）。再提醒他換 RSS 訂閱網址（cwa_status.xml）。

## 背景執行緒粗色帶怎麼運作（v1.18.0）
- 設定鍵 `bgRibbon`：`'always'`（預設）／false＝舊做法；`glRibbon` false＝疊在地圖上；`bgRibbonFail`＝失敗紀錄 {ver, at, why}。
- 包住名叫 mc0 的 Worker，在裡面「線都畫完、第一個地名之前」畫自己的三角形（`bgWorkerMain`）；每段各自加粗、圓頭，跟 v1.17.2 加粗 Google 線段同一套（`thick`、BG_SEG_VS／FS，不要改回自己拉帶子），寬度看 BG_GOOGLE_W；線段在主執行緒算好交過去（`bgPush`），標記點另外送、不重算網格。Google 的藍線完全被蓋住，不需要換色。
- 鏡頭（`origin`、`draw`）：Google 每幀上傳 2048 bytes 的 FrameUniforms，第 128 個數字起是 clipFromWorld、第 220 個起是「世界 → 地球座標」；平移量只準到約 1 公尺，用圖磚原點校正。Worker 每 80 毫秒最多回報一次鏡頭（級數、中心、傾斜）。
- 自我檢查（`bgWatch`、`bgFail`）：20 秒沒看到背景執行緒畫地圖、鏡頭跟網址連 3 次對不上、Worker 裡出錯 → 這一頁疊在地圖上、ⓘ 變紅，下次開頁面用舊做法；7 天後或腳本換版再試。Google 的背景程式載入失敗（地圖會空白）→ 記下來後自動重新整理一次。
- 使用者 Chrome 實測（2026-12-17，實驗版）：連續縮放 10 秒 53 幀／卡頓 25（沒裝腳本 48／23）；一直拖到新地方 8 秒卡頓 0（舊做法 22、沒裝腳本 2）。v1.18.0 還沒量。
- Google 一般地圖與衛星檢視在雲端都轉不動、傾斜不了，旋轉與傾斜只在模擬地圖驗過。

## 交接（2026-12-17）
- 用量：舊串開場約 26.8 萬（沿用上一串的第一個標記）、交接時約 47 萬。使用者下午說週額度剩約 9%。
- 雲端測試的 console 不要整個印出來（按鈕狀態每半秒一行，很吃上下文）。
- 這是公開 repo：使用者給的路線網址含住家座標，不要放進來；測試用 tests/lab/url.txt（起終點已換成台北車站）。舊 repo 的 docs 與測試資料裡還有，清舊檔時一起刪（git 歷史仍會留著，怎麼處理先問他）。

## 實驗：背景執行緒畫色帶（分支 bg-worker，2026-12-17）
- 設定鍵 `bgRibbon`：`'always'`＝常態粗色帶（光暈＋掃描線）、`'auto'`＝滑鼠在面板上才粗、false（預設）＝舊做法。還沒有介面開關，正式版不受影響。
- 做法：包住名叫 mc0 的 Worker，在裡面「線都畫完、第一個地名之前」畫自己的三角形（`bgWorkerMain`）；網格在主執行緒算好整包交過去（`bgPush`）。Google 的藍線完全被蓋住，**不需要換色**。
- 鏡頭：Google 每幀上傳 2048 bytes 的 FrameUniforms（Filament）。第 128 個數字起是 clipFromWorld；第 220 個起是「世界 → 地球座標」（x 向東、y 高度、z 向南，經度 0／赤道為原點，一圈 2^30）。世界座標的原點是鏡頭本身，不是地面。平移量是 32 位元小數，只準到約 1 公尺，用圖磚原點（512 的倍數）校正回來（`origin`）。
- 雲端驗過（tests/lab/check_bg.py）：11、16.5、17.8 級都貼在路上、在地名底下；點格子飛過去正常；每幀約 0.14 毫秒（CPU）。
- 還沒做：使用者 Chrome 量速度（原樣／現在的做法／常態粗色帶／細色帶）、Firefox、旋轉與傾斜、標記點與面板收合、Google 改版時的自我檢查與退回、設定介面。

## 使用者定案
- 粗色帶一直顯示，用背景執行緒畫（2026-12-17 改定；推翻先前「只在滑鼠在面板上、地圖沒在動時畫」）。v1.18.0 做好、等確認；正式版 v1.17.2 還是舊做法。
- 這次不做：深色主題（Google 網頁版沒有）、天氣更新頻率（排程每小時，實際一天 2～3 次）。

## 怎麼測
- tests/：test_panel、test_ribbon、test_focus、test_modes（可加 `--shots 目錄`）、test_route_pick、test_gl（Python＋Playwright，`--engines chromium`）；test_route_mask.js（要 acorn，用 NODE_PATH 指過去）、test_segment_levels.js、test_style_recheck.js（`--mutants`）、test_short_title.js。看完沒有 FAIL 才 commit。
- test_bg.py：背景執行緒粗色帶，Chromium＋Firefox（用 xvfb，指令在檔頭），約 3 分鐘。其他測試固定驗舊做法（把 bgRibbon 設成 false）。
- tests/lab/（雲端開真的 Google 地圖，偽裝顯示卡）：
  - check_bg.py：真地圖驗背景執行緒粗色帶（約 2 分鐘）。
  - check_ribbon.py：v1.17.2 與 v1.18.0 目前都有同樣兩項光暈 FAIL（0.042），不是程式改壞；可能是當天那一欄雨勢低、光暈淡，沒查。
  - check_ribbon.py：看截圖像素驗色帶（約 45 秒，改到色帶一定要跑）。
  - check_flight.py（飛行卡頓、網址晚更新、同級跳轉）、check_open.py（畫布晚排版、不用 WebGL）、check_twice.py（同頁兩份）。同一欄再點是取消固定、不會飛，測試要換欄點。
  - check_firefox.py：Firefox 真地圖（要 xvfb 與軟體 GL，用法在檔頭；改到 WebGL 攔截一定要跑）。
  - perf_drag.py：拖曳三組對照（沒腳本／只擋背景執行緒／腳本），量的是主執行緒。
  - sweep_zoom.py：每一格滾輪掃過各縮放級（約 5 分鐘）。
  - bg_probe.js：在使用者 Chrome 用 robots.txt 法量四種情況（新版在分支 bg-worker，用 rrAll()，用法在檔頭；要同時記 document.hidden）。雲端沒有顯示卡，不能用來判斷順不順；順暢度一律在使用者 Chrome 量，要用「路線在畫面裡、連續縮放」這個動作。
  - repro.py：印出每次注入的模式與倍率。
- 使用者電腦上的「沒裝腳本」對照組：google.com.tw/maps 不符合 @match。
- 除錯外殼：bgtsai/userscript-dev-shell 的 `node dev.js start|push|status|finish`。
- 遠端會自動 commit 氣象快取，推送前先 fetch 再 rebase。

## 待驗／待辦（從舊 repo 帶來）
- 舊拖曳退路（原生鏡頭失敗才走到）會來回修正。只有經緯度的途經點，網址解析只算到 4 個控制點，沒查影響。
