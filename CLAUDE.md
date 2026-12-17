# 會淋到雨嗎（Will I Get Wet）交接

在 Google 地圖路線上看沿途各時段的降雨機率。原名 RouteRain（browser-tools/route-rain），2026-12-17 搬來。歷史在 docs/開發紀錄.md，不要累積在這裡。

## 目前狀態
- main 與 dev：v1.17.0（2026-12-17 轉正），雲端真 Google 地圖與使用者的 Chrome 都驗過。等使用者裝好、刪掉多裝的那份、確認。
- 除錯外殼：使用者已裝（4.0.0.1），目前關閉待命。
- 新排程（cwa_fetch.yml）2026-12-17 手動跑過：22/22 縣市成功，授權碼正常；自動排程還沒看到第一次觸發。
- 使用者的 Chrome 上同時跑著兩份新版（2026-12-17 實測），要請他在 Tampermonkey 只留一份；另一個瀏覽器（看起來是 Firefox）還裝著舊的 Route Rain（畫面標題「旅途中的雨」），17 級以上一定畫成小圈。資料還讀舊 repo，舊排程先不能停。
- 機制：Google 地圖在主執行緒用 WebGL 畫（document-start 刪 OffscreenCanvas／transferControlToOffscreen），改寫它的線條 shader 換路線色；認路線看樣式貼圖的本體色（深藍紫、亮度 < 45、a ≥ 128）。細節見 docs/開發紀錄.md 與知識庫 12 號第 ⑥ 節。

## 下一步（使用者 2026-12-17 已授權整套直接做完）
1. （已完成）建 dev 與除錯外殼、讓位程式。
2. （已完成，v1.16.0）三個問題，根因與修法：
   - 小圈圈：矩陣後的 uniform1f 取最大的那個。
   - 離開面板擦不掉：地圖靜止時重跑 Google 的 rAF 回呼不會畫。改成叫它的鏡頭物件 moveTo 同一個位置、不跑動畫（`nudgeGoogle`，H＝2），雲端約 70 ms 就畫一幀，網址不變。`glShownLatest()` 記畫面上是不是最新內容，不是就補請。位置完全相同時 Google 只貼快取底圖，所以關閉面板時移 1e-9 度，讓路線變回藍色。
   - 急轉彎毛刺：`routeRedraw(gl, true)` 用 Google 的線段畫光暈、外框、填色三趟；光暈由內往外分 5 圈；級數交界的漸變由 `segmentLevels()` 算。靜止時 Google 的 VAO 裡屬性是關掉的，要用自己的 VAO，不然畫出空的、也沒有錯誤。
3. （已完成，v1.16.1～1.16.3）使用者 Chrome 實測抓到的四個問題：
   - 飛行後閃出一小圈路線：等不到 Google 重畫時用 SVG 頂著，SVG 照網址的級數畫，網址比地圖慢約 0.6 秒。現在能請 Google 重畫就一律不用 SVG，要用也先確認網址跟上（`urlMatchesMap`）。
   - 飛行途中畫粗色帶、還打斷飛行停在 16 級：整頁卡住時「300 毫秒沒動」的計時器照樣到期。現在自己發動的飛行要等 Google 回報飛完、而且真的畫到目的地那一幀（`withFlight`、`endFlight`、`drawnAt`），計時器遲到就重等（`armSettle`）。
   - 動起來的第一幀仍畫粗色帶：看相機（`noteCamera`）要排在決定畫什麼之前。移動中標記點也不畫。
   - 偶爾整頁不換色：地圖畫布剛載入時寬度是 0，被記死成看不見。現在看不見的隔 250 毫秒再看。
   - v1.17.0：v1.16.x 的「叫鏡頭 moveTo 原地」會把帶小數的級數拉回整數、還多畫二十幾幀。改叫 Google 自己的「請重畫」（`findFrameAsker`，認形狀不認名字）。上面第 2 點的 `nudgeGoogle` 已拿掉。
   - v1.17.0：同頁兩份會每幀互改按鈕文字，拖曳從約 50 幀掉到 12～14 幀 → 後到的退出並提示。
4. 待使用者決定：拖曳要跟沒裝腳本一樣順，得改成在 Google 的背景執行緒裡換色（大工程）。現在是擋掉背景執行緒、逼它在主執行緒畫：雲端實測，光是擋掉、不跑腳本就一樣慢；腳本的掛勾每秒只佔約 15 毫秒。備案見知識庫 12 第 ⑥ 節。
5. 使用者確認正式版後：停掉並刪除 browser-tools 的 route_rain_cwa_fetch.yml 與 route-rain/，README 與 CLAUDE.md 改成指向這裡；提醒他刪舊腳本、換 RSS 訂閱網址（cwa_status.xml）。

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
- tests/lab/check_flight.py（飛行中卡頓、網址晚更新、同級跳轉）、check_open.py（開面板時畫布晚排版、不用 WebGL）：也是真 Google 地圖。同一欄再點是取消固定、不會飛，測試要換欄點。
- tests/lab/check_twice.py：同頁兩份。
- tests/lab/repro.py：在雲端開真的 Google 地圖（偽裝顯示卡），重現小圈圈，並印出每次注入的模式與倍率。
- 遠端會自動 commit 氣象快取，推送前先 fetch 再 rebase。

## 待驗／待辦（從舊 repo 帶來）
- Firefox 全部沒驗。舊拖曳退路（原生鏡頭失敗才走到）會來回修正。只有經緯度的途經點，網址解析只算到 4 個控制點，沒查影響。
