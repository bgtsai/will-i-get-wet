# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main 與 dev：v1.17.2，**使用者確認 Firefox 換色與粗色帶都正常**（2026-12-17）。舊的 Route Rain 已刪；Chrome 多裝的那份新版刪了沒，還沒回答。
- 順暢度：使用者覺得比原版稍差、還能接受。原因是地圖被逼回主執行緒畫。新做法（背景執行緒畫粗色帶）在分支 bg-worker 已做成，見下面「實驗」，等量速度。
- 氣象資料：改由 Dispatcher V3（Google Apps Script，watchingeye2K/RSS_workflows 的 dispatcher/targets/will_i_get_wet.json）每小時 30 分觸發，GitHub 排程與間隔檢查已拿掉。16:46 手動執行 `tick` 觸發成功，token 沒問題。
- **Dispatcher V3 的自動觸發停擺中**：最後一次自動執行 2026-12-17 15:52，到 17:09 沒恢復，原因查不到（知識庫 25 第 ⑪ 節）。使用者不要直接重建觸發器。
- 除錯外殼：使用者已裝（4.0.0.1），目前關閉待命。
- 正式版機制：document-start 刪 OffscreenCanvas／transferControlToOffscreen，逼 Google 在主執行緒用 WebGL 畫，再改寫線條 shader 換路線色。細節見知識庫 12 第 ⑥ 節。

## 下一步
### 1. 看 Dispatcher 恢復了沒（只看，不改）
- `gh run list -R bgtsai/will-i-get-wet -L 3` 看 17:30 以後有沒有新執行；或在使用者 Chrome 開 https://script.google.com/u/1/home/executions 看「時間驅動」的紀錄。
- 沒恢復：手動執行一次 `tick` 頂著（使用者已知道、會接受），再跟他討論。執行 installTrigger 重建**做之前先問**。

### 2. 在使用者 Chrome 量四種情況的速度（使用者已同意，直接做）
- 四種：沒裝腳本（raw）、現在的做法（script）、常態粗色帶（bgRibbon='always'）、只有細色帶（'auto'、滑鼠不在面板上）。使用者要知道「常態粗色帶」會慢多少；換色已經不需要。
- 用 tests/lab/bg_probe.js 的 robots.txt 法，B 指到 bg-worker 的 commit。要先補：①新模式，把 localStorage 的 `rrdev:bgRibbon` 設好再載腳本；②背景執行緒畫到螢幕的時間點（目前 `__rrBg.state.stat` 只有累計的 frames、cost，要多回傳每幀時間）。面板要先打開、色帶有畫出來才開始量（`__rrBg.state.scene` 為 true、stat.drawn 有增加）。
- 量拖曳、縮放（rrRun）與一直拖到新地方（rrFresh），看 over50 與幀數。分頁要在最前面，量完關掉。
- 量完回報建議。要不要轉正、常態粗色帶還是滑鼠在面板上才粗（會改掉下面「使用者定案」第一條），**由使用者決定**。

### 3. 轉正之前要補（使用者同意轉正後）
Firefox、旋轉與傾斜、標記點、面板收合與關閉、Google 改版時的自我檢查與退回、設定介面、完整的六項檢查與全部測試。依知識庫 33 第 ⑪ 節走除錯外殼流程。

### 4. 清舊檔（做之前先問）
停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡。條件：自動觸發恢復且穩定（舊的 Route Rain 已刪）。再提醒他換 RSS 訂閱網址（cwa_status.xml）。

## 實驗：背景執行緒畫色帶（分支 bg-worker，2026-12-17）
- 設定鍵 `bgRibbon`：`'always'`＝常態粗色帶（光暈＋掃描線）、`'auto'`＝滑鼠在面板上才粗、false（預設）＝舊做法。還沒有介面開關，正式版不受影響。
- 做法：包住名叫 mc0 的 Worker，在裡面「線都畫完、第一個地名之前」畫自己的三角形（`bgWorkerMain`）；網格在主執行緒算好整包交過去（`bgPush`）。Google 的藍線完全被蓋住，**不需要換色**。
- 鏡頭：Google 每幀上傳 2048 bytes 的 FrameUniforms（Filament）。第 128 個數字起是 clipFromWorld；第 220 個起是「世界 → 地球座標」（x 向東、y 高度、z 向南，經度 0／赤道為原點，一圈 2^30）。世界座標的原點是鏡頭本身，不是地面。平移量是 32 位元小數，只準到約 1 公尺，用圖磚原點（512 的倍數）校正回來（`origin`）。
- 雲端驗過（tests/lab/check_bg.py）：11、16.5、17.8 級都貼在路上、在地名底下；點格子飛過去正常；每幀約 0.14 毫秒（CPU）。
- 還沒做：使用者 Chrome 量速度（原樣／現在的做法／常態粗色帶／細色帶）、Firefox、旋轉與傾斜、標記點與面板收合、Google 改版時的自我檢查與退回、設定介面。

## 交接（2026-12-17）
- 用量：舊串開場約 26.8 萬（第一個標記）、交接時約 48 萬。使用者那時說週額度剩約 9%，能做多少算多少。
- 雲端測試的 console 不要整個印出來（按鈕狀態每半秒一行，很吃上下文）。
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
