# 會淋到雨嗎（Will I Get Wet）

在 Google 地圖規劃好路線後，告訴你幾點出發、騎到哪裡會遇到雨。Tampermonkey 使用者腳本，資料來自中央氣象署鄉鎮預報（僅台灣）。

**[安裝](https://raw.githubusercontent.com/bgtsai/will-i-get-wet/main/will-i-get-wet.user.js)**（需要先裝 [Tampermonkey](https://www.tampermonkey.net/)）

> 原名 Route Rain／旅途中的雨，從 [bgtsai/browser-tools](https://github.com/bgtsai/browser-tools) 搬出來。裝過舊版的人請先停用或刪除舊的那支。

## （選填）使用者需要自行提供的 Token

腳本本身**不內建任何憑證**。**預設情況下完全不需要任何 token**——直接讀取這個 repo 裡自動更新的快取即可正常運作。

只有在下列情況，才需要使用者透過 Tampermonkey 選單自行輸入、存在瀏覽器本機：

- **中央氣象署開放資料授權碼**：GitHub 快取來源失敗時的 fallback，或使用者想跳過快取、即時查詢最新資料時才會用到

**為什麼不能寫死在腳本裡**：自動更新需要 `@downloadURL` 指向公開網址，代表腳本原始碼本身必然是公開的——token 若寫進原始碼，就等於把它公開貼在 GitHub 上，任何人都看得到。

> 註：早期版本另外需要 Google Maps API token（Routes API），後來腳本改成直接讀取 Google Maps 頁面上已經算好的路線資料，不再另外呼叫 Routes API，這組 token 已經不需要了。

## 檔案

| 檔案 | 用途 |
|---|---|
| `will-i-get-wet.user.js` | Tampermonkey 使用者腳本本體，安裝進瀏覽器的就是這支 |
| `cwa_cache.json` | 全台 22 縣市 368 個鄉鎮的降雨預報快取，由下方的 GitHub Actions 自動維護，每小時更新一次 |
| `cwa_status.xml` | 上述快取更新流程的執行狀態 RSS，供監控用（見下方訂閱網址） |
| `tw_town_boundaries_moi1140318.json` | 台灣鄉鎮界線資料，供腳本判斷路線經過哪個鄉鎮用，跟氣象快取是各自獨立的資料 |
| `tests/` | 介面的無頭瀏覽器測試：`python3 tests/test_panel.py will-i-get-wet.user.js`（底部面板）、`python3 tests/test_ribbon.py will-i-get-wet.user.js`（地圖色帶、移進可見區；`harness.html` 內建一個只從網址讀視野的假地圖）、`python3 tests/test_modes.py will-i-get-wet.user.js`（自動隱藏、暫停膠囊、讓位、點地點自動收合）。Chromium＋Firefox |
| `scripts/fetch_cwa.sh` | 產生 `cwa_cache.json` 與 `cwa_status.xml` 的抓取腳本，由 GitHub Actions 執行 |

## 氣象快取怎麼運作

流程在 `.github/workflows/cwa_fetch.yml`，由外部的 Google Apps Script 觸發器每小時 30 分啟動（最多約晚 10 分鐘）；不用 GitHub 自己的排程，因為它常整段不跑：

1. 循序打中央氣象署 22 縣市 API，取得未來 96 小時降雨機率與天氣現象
2. 精簡成 `縣市/鄉鎮` 為 key 的格式（見下方資料格式），跟現有快取合併（單次抓取失敗的鄉鎮會沿用上次成功的資料）
3. 寫回 `cwa_cache.json`、`cwa_status.xml`，`git commit` 推回本 repo

也可以在 GitHub 網頁的 Actions 分頁手動觸發（`workflow_dispatch`），不用等下一次觸發。

## 監控：訂閱執行狀態 RSS

```
https://raw.githubusercontent.com/bgtsai/will-i-get-wet/main/cwa_status.xml
```

用一般 RSS 閱讀器訂閱上面這個網址即可（**不要用 `api.github.com/repos/.../contents/...` 這種網址，那個回傳的是包了一層 JSON 的格式，RSS 閱讀器解析不了**）。每次執行會產生一則新項目：

- 🟢 一切正常
- 🟡 有重試但最終成功
- 🔴 有縣市資料缺漏，或推送失敗

內容包含具體診斷（哪個縣市失敗、失敗原因、中央氣象署原始回應片段等），保留最近 20 筆紀錄。

## cwa_cache.json 格式

```json
{
  "_meta": {
    "fetched_at_utc": "2026-08-19T02:55:13Z",
    "fetched_at_tw": "2026-08-19 10:55:13 +08:00",
    "stale_this_run": []
  },
  "towns": {
    "臺北市/松山區": [
      ["2026-08-19T12:00:00+08:00", "20", "多雲"],
      ...
    ]
  }
}
```

- `towns` 的 key 是 `縣市/鄉鎮` 複合字串（不是單純鄉鎮名，避免跨縣市同名鄉鎮互相覆蓋，例如「中正區」臺北市、基隆市都有）
- 每筆值是 `[時間, 降雨機率, 天氣現象]`，涵蓋未來 96 小時（32 個 3 小時區間）
- `stale_this_run`：這次執行中，哪些鄉鎮沒抓到新資料、沿用了上次的舊值

## 介面（v1.0.0 起）

- 按路線面板「選項」旁的「會淋到雨嗎」打開：Google 左側面板自動收起，地圖底部出現時間軸面板，關閉時展開回去。
- 橫軸是出發時間（每 15 分一欄、96 欄），縱軸是路線上的取樣點（起點在上）；最上面一條「沿路最濕」是那個出發時間沿路最濕的一格。
- 雨勢四級：0～20%／30～40%／50～60%／70% 以上，由淺到深；有雷陣雨、大雨、豪雨時提高一級。兩套配色（K2 紫、M 藍）在〔設定〕的「色帶配色」切換（v1.5.0 起，預設 K2 紫）。查不到預報的格子是灰色加斜線。
- 地圖色帶每段外框跟著該級顏色，兩級交界漸變；下面墊一層光暈（雨勢越高越強）、色帶上有橫向細掃描線（v1.5.0 起）。一直顯示、跟著地圖一起動。〔設定〕的「地圖色帶」有四種：原生路線著色＋常駐粗色帶（v2.0.0 起預設）、相容模式（在 Google 背景執行緒畫，地圖空白或卡頓時改用）、平常細線、只顯示表格。
- 地圖上的路線依「目前那一欄的出發時間」騎到各點時的雨勢上色；拖動、縮放地圖時先淡出，地圖停下後重畫。打開時會把整條路線移到面板上方。
- 進街景等看不到路線的畫面時，面板與色帶自動藏起來，左下角留一顆「會淋到雨嗎・暫停」，點它叫回；回到路線地圖自動恢復。自己打開 Google 左側面板時，底部面板讓到它右邊；點地圖上的地點時自動收合成標題列。
- 第一次打開時整條路線縮放到可見區約 94%（v2.0.0 起）。
- 途中休息（v2.0.0 起）：點標題列的「＋ 安排休息」或左側地名，選休息幾分鐘；後面各站的抵達時間與雨勢跟著往後延。只存在這一頁，重新整理就清掉，不改 Google 的導航。
- 表頭與時間軸固定，站點多時用上下翻頁鍵整列翻（v2.0.0 起）。
- 滑鼠指到一欄＝看那個出發時間，指到某格時地圖上標出那個點；點一下釘住、再點一下取消。頂邊的把手拖拉調整高度，〔收合〕只留標題列，ⓘ 是圖例與資料來源。

## 目前狀態

- ✅ GitHub Actions 抓取管線：正式運作中
- ✅ `will-i-get-wet.user.js`：已整合，**預設使用這份 GitHub 快取**（`forecastSourceMode` 預設值 `github`），GitHub 來源失敗時自動退回直連中央氣象署 API，並在畫面上標示目前實際使用的來源
