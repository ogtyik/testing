# 市場寬度 · 港股／美股／A股（Market Breadth）

自動抓取港股、美股、A 股全市場報價，計算市場寬度，產出一頁式報告並發佈到另一個倉庫的 GitHub Pages。
**港股用 MA250、美股用 MA200、A 股用 MA250**，三個市場各自成頁、不共用時間軸（交易日不同，硬湊一張圖只會失真）。

視覺沿用 `us sector rotation` 那套深色終端風：深底、琥珀主色、SVG 陰陽燭 + 藍色均線 + 成交量，
四套主題（黑夜／暗金／霓虹／白日）可用同一個下拉切換。

### 跨站主題同步（與入口主頁 hub 聯動）

主題不必只靠右上角下拉，三種入口都認，優先序由高到低：

1. **網址參數** `?theme=neon`（`dark` / `gold` / `neon` / `light`）——hub 開 iframe 時會自動帶上，所以第一幀就是對的顏色，不會先閃黑夜；
2. **`localStorage['sr-theme']`**——與 hub 及另外五個子站共用的 key，同一網域下換頁會記住；
3. **`localStorage['mb-theme']`**——本站自己的記錄，前兩者都沒有時才用。

hub 已開著的 iframe 靠 `postMessage({type:'sr-theme', theme})` 即時換色；本站只認這個 `type`，其他訊息不理。選單手動切換時會回寫 `sr-theme`，同一網域的其他分頁也會跟著換。

---

## 這個倉庫做什麼

```
外部 cronjob ──POST──▶ GitHub Actions（本倉庫）
                          │
                          ├─ 港股：HKEX 清單 + 新浪批次報價
                          ├─ 美股：Nasdaq screener（全市場＋行業）
                          ├─ A 股：新浪節點行情（hs_a 分頁，按成交額）
                          ├─ 對樣本池抓日線（Yahoo / 騰訊），算寬度指標
                          ├─ 產出 out/reports/latest.html + data/latest.json
                          ├─ clone Pages 倉庫 → 覆蓋首頁 → 只留最新 N 天 ──▶ GitHub Pages
                          └─ 發一則純文字到 Discord
```

本倉庫**不設 `schedule:`**，只保留 `workflow_dispatch`，排程完全交給外部 cron。

---

## 快速開始

### 1. 建立 Pages 倉庫

另開一個公開倉庫（例如 `market-breadth-pages`），Settings → Pages → Source 選 **Deploy from a branch**，
分支 `main`、目錄 `/ (root)`。第一次推送後才有內容，網址通常是
`https://<owner>.github.io/market-breadth-pages/`。

> 想用自訂域名：在本倉庫根目錄放 `CNAME`（例如 `breadth.example.com`），
> workflow 會把它一起複製進 Pages 倉庫；推送是「clone 後覆蓋」，舊檔案不會被清掉。

推送策略：**clone 既有 Pages 倉庫 → 覆蓋 `index.html`／`latest.html`／`data/` → 只刪過期的 dated 報告 → commit → push**。
`breadth-<日期>.html` 預設保留最新 **30 份**（每天一份，等於約一個半月），用 Variable `KEEP_DAYS` 調整，
設 `0` 表示全部保留。網站根目錄的 `data/history/*.json` 也會一起更新，之後算寬度百分位要用。
這樣舊的 dated 連結在保留期內永久有效，也不會因為 `push -f` 每天清空倉庫。

### 2. 產生部署憑證

GitHub → Settings → Developer settings → **Fine-grained personal access tokens** → 新建：

- Repository access：只選 `market-breadth-pages`
- Permissions：**Contents → Read and write**
- 有效期建議 90 天，到期前輪換

### 3. 設定本倉庫的 Secrets / Variables

| 類型 | 名稱 | 內容 |
|---|---|---|
| Secret | `PAGES_DEPLOY_PAT` | 上一步的 PAT |
| Secret | `DISCORD_WEBHOOK_URL` | 頻道 webhook（Channel → Integrations → Webhooks） |
| Variable | `PAGES_REPO` | `owner/market-breadth-pages` |
| Variable | `SITE_BASE` | `https://breadth.example.com`（或 Pages 預設網址，結尾不加斜線） |
| Variable | `NAV_SECTOR_URL` | 選填，報告頁左上「板塊輪動」連到哪 |
| Variable | `KEEP_DAYS` | 選填，Pages 保留幾份 dated 報告，預設 `30`；`0` = 全留 |

沒設定 `PAGES_REPO` / `PAGES_DEPLOY_PAT` 時，workflow 只留 artifact、不會失敗；
沒設定 `DISCORD_WEBHOOK_URL` 時，通知步驟寫一行「跳過推送」就結束。

### 4. 外部 cron 觸發

```bash
curl -X POST \
  -H "Authorization: Bearer $GH_PAT" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/<owner>/<repo>/actions/workflows/breadth.yml/dispatches" \
  -d '{"ref":"main","inputs":{"markets":"hk,us,cn"}}'
```

`GH_PAT` 需要對本倉庫有 **Actions: write**。`inputs` 可省略，預設跑 `hk,us,cn`；
只想補跑某一邊就傳 `{"markets":"cn"}`。

補跑不會把網站變成單市場頁：workflow 會先從 Pages 倉庫取回既有的 `data/latest.json`，
`run_all.py --merge-from` 把沒重跑的市場接回來，頁面仍是三市場，並在「本次抓取提示」標一行
「沿用上一輪資料：港股(2026-12-11)」。Health check 也會要求三個市場齊全，接不回來就直接失敗、不推站。

建議時間（UTC，GitHub cron 只認 UTC）：

| 市場 | 建議 | 說明 |
|---|---|---|
| 港股 | `0 9 * * 1-5` | 香港 17:00，收盤一小時後 |
| 美股 | `30 21 * * 1-5` | 夏令時收盤後 1.5 小時、冬令時 0.5 小時，一條 cron 覆蓋全年 |
| A 股 | `0 8 * * 1-5` | 北京 16:00，收盤一小時後 |

三個市場要一起出圖，就在美股收盤後觸發 `hk,us,cn`；港股與 A 股那兩半會用到當日較新的資料。

---

## 本地執行

```bash
python scripts/run_all.py                 # 三個市場，需連網
python scripts/run_all.py --markets cn --cap-cn 40
python scripts/run_all.py --mock           # 不連網，合成資料驗版面
```

打開 `out/reports/latest.html` 即可預覽。

Windows 的 GBK 主控台會讓 log 裡的 emoji 拋 `UnicodeEncodeError`（前面抓的資料全白費）。
`run_all.py` 與 `post_to_discord.py` 開頭已經把 stdout／stderr 改成 UTF-8 容錯；
如果你自己包 selftest 或別的腳本，記得 `python -X utf8` 或同樣做一次 `reconfigure`。

本機連 Yahoo 常被 403（GitHub runner 通常正常）。抓不到時按 `settings.json` 裡每個指數的 `fallbacks` 逐級退：

| 指數 | 主來源 | 備援鏈 |
|---|---|---|
| 恒生指數／國企／恒生科技 | Yahoo `^HSI` 等 | 騰訊 `hkHSI` / `hkHSCEI` / `hkHSTECH` |
| S&P 500 | Yahoo `^GSPC` | `SPY` ETF（Nasdaq，卡片會標「ETF 代理」） |
| Nasdaq 100 | Yahoo `^NDX` | Nasdaq 指數 API `NDX` → `QQQ` ETF |
| Russell 2000 | Yahoo `^RUT` | `IWM` ETF |
| 上證指數／深證成指／創業板指 | Yahoo `000001.SS` / `399001.SZ` / `399006.SZ` | 騰訊 `tx:sh000001` / `tx:sz399001` / `tx:sz399006` |

港股與 A 股個股日線備援都是騰訊前復權接口，欄位順序是 date, open, close, high, low, volume，程式已按此解析。
**港股即時報價的騰訊備援要注意欄位**：`qt.gtimg.cn/q=hk00700` 回 78 個欄位，成交額在 `f[37]`（單位是港元，
不是萬元），`f[38]` 是 0。早期版本讀 `f[38]` 又按閾值猜單位，結果備援路徑每檔成交額都是 0、
被 `min_amount` 全數剔掉，只剩 core 保底名單；現在固定取 `f[37]` 不換算，並在「有報價但成交額全 0」時 warn。
**A 股個股與 ETF 的日線以 Yahoo 為主、騰訊備援**：`sh600519` 會轉成 `600519.SS`、`sz000001` 轉 `000001.SZ` 去問 Yahoo，
抓不到（或不足 120 根）才退到騰訊 `fqkline`。這不只是備援鏈的問題——騰訊對同一 IP 的 K 線請求限流很兇，
2026-12-13 那次 500 檔全走騰訊，從第 200 檔起開始大量回空，最後 229 檔失敗、30 檔 ETF 只成 3 檔，
整條 job 在 45 分鐘上限被砍掉。分散到 Yahoo 之後 500 檔大約 3–5 分鐘跑完。
騰訊那邊另外加了全域節流與斷路：預設每 0.35 秒最多一發，連續 8 次抓不到就暫停 45 秒再繼續；
連續兩輪降溫都沒成功，就直接判這個 IP 被限流、本輪停用騰訊，不再把時間燒在重試上。

**Yahoo 只探一次**：A 股開跑前先拿 `600519.SS` 與 `000001.SZ` 各問一次，任一支拿得到 120 根以上才認為
這台機器能走 Yahoo；拿不到（本機／國內雲主機常是 403）就整批直接走騰訊，不會每檔白等一次 403。
所以同一份程式在本機跑 A 股會比在 GitHub runner 慢，這是預期行為。

**單一市場失敗不拖死整條流水線**：每個市場獨立 try，某個市場樣本成功率太低（<50%）就跳過它、
在頁面「本次抓取提示」與 Discord 文案標一行 `⚠️ A股：…`，另外兩個市場照樣出報告與推送；
三個市場全軍覆沒才讓 job 失敗。

**騰訊兩個端點不能混用**：港股走 `hkfqkline`，A 股走 `fqkline`；用錯端點會回空節點，程式按代碼前綴（`hk` / `sh` / `sz`）自動選。
備援鏈的寫法：`hk:<騰訊代碼>`、`tx:<騰訊代碼>`、`idx:<Nasdaq 指數代碼>`、`etf:<代號>`，直接改 `settings.json` 即可增減。
報告頁不再有「方法」分頁，各來源檔數與失敗數改印在 `meta.sources`／`meta.warnings`（頁面總覽下方的抓取提示）。真的全部抓不到時，用 `--mock` 先看版面。

耗時參考（本機實測，5 併發）：港股 137 檔 + 美股 150 檔約 200 秒；A 股清單要翻約 52 頁新浪節點（約 1 分鐘），
40 檔樣本池加 30 檔明細 K 線約 40 秒。預設 400 + 800 + 500 全量約 8–12 分鐘（A 股走 Yahoo 後比之前快很多），
workflow 的 `timeout-minutes: 60` 留了餘量。
想快一點，把 `CAP_HK` / `CAP_US` / `CAP_CN` 調低比調高 `WORKERS` 有效。

環境變數：

| 變數 | 預設 | 說明 |
|---|---|---|
| `MARKETS` | `hk,us,cn` | 跑哪些市場 |
| `CAP_HK` / `CAP_US` / `CAP_CN` | 400 / 800 / 500 | 樣本池上限 |
| `WORKERS` | 5 | 併發抓取數，超過 8 容易 429 |
| `SITE_BASE` | 空 | 寫進 `publish.json` 的對外網址 |
| `NAV_SECTOR_URL` | 空 | 報告頁的跨頁連結 |
| `BREADTH_CACHE` | `1` | 設 `0` 關掉當日快取 |
| `BREADTH_INSECURE_SSL` | 空 | 企業代理／自簽環境才設 `1` |
| `TX_MIN_INTERVAL` | `0.35` | 兩次騰訊請求的最小間隔（秒），限流時可調大 |
| `TX_BREAK_AFTER` | `8` | 騰訊連續失敗幾次就暫停降溫 |
| `TX_BREAK_SLEEP` | `45` | 降溫秒數 |

---

## 頁面結構

頁面只有四個分頁：**總覽 / 港股 / 美股 / A 股**。方法、指標定義與已知限制**只寫在這份 README**，不在頁面上顯示；
頁首與頁尾的時間一律是**香港時間（UTC+8）**，`meta.generated` 也以 `HKT` 標示。

- **總覽**：三個市場各一張卡（指數、站上長均線比例、20 日變化、52 週新高低、McClellan、一句結論 + 迷你走勢），點「查看明細」進該市場分頁。
- **港股／美股／A 股**三個分頁，每頁由上而下：
  1. **寬度解讀**卡：一段結論 + 最多 5 條依據（位置、當日廣度、動能、極值、分化），完全由 payload 數字生成，可覆核。
  2. 指數位置：二至三張陰陽燭卡，含長均線與距離。
  3. **信用面板（僅美股）**：VIX 恐慌指數走左軸、S&P 500 走右軸、CCC 信用利差（OAS）走獨立右軸，三條線各自獨立縮放（量級差異大，共用軸會把利差壓在底部）；預設 10 年全覽，下拉可切 1／3／10 年，下方勾選框可獨立顯示／隱藏各條線。
  4. 關鍵讀數、站上長均線比例（含 MA50 對照）、每日上漲家數佔比（上漲 ÷（上漲＋下跌），0–100%，50% 為中軸，80%／20% 為強弱分界）、A/D Line、McClellan、樣本池分布。
  5. **行業強度（A 股）**：30 檔行業／主題 ETF 的復權收盤，以距 MA250 的正負偏離畫條，右側固定「距 MA／當日／20 日」三欄，由強到弱排序。美股這一塊仍是真正的行業寬度（各行業站上均線比例）。
  6. 個股距離均線：距長均線最遠 15 檔、最接近（跌破最多）15 檔。
- **個股 K 線彈窗**：點表格任一行，彈出該檔 120 根日 K（陰陽燭 + 長均線 + 成交量），滑鼠移過看 OHLC／量／均線，`Esc` 或點背景關閉。
  也可以用深連結直接開：`.../latest.html?k=cn:sh600519`、`?k=hk:00700`、`?k=us:AAPL`。

---

## 指標

| 指標 | 定義 | 怎麼讀 |
|---|---|---|
| 站上長均線比例 | 收盤 > SMA(N)，港股 250、美股 200、A 股 250 | 最核心的寬度指標；60% 以上普漲、40% 以下普跌 |
| 站上 MA50 | 同上，N=50 | 中短線參與度，和長均線交叉看轉折 |
| 漲跌家數 | 收盤對比自己上一根 K 線 | 全市場用批次報價算，樣本池用日線算 |
| 上漲家數佔比 | 上漲家數 ÷（上漲＋下跌）× 100% | 0–100% 直觀百分比，50% ＝ 漲跌家數持平；≥80% 普遍上漲、≤20% 普遍下跌（圖上以彩色虛線標出） |
| A/D Line | 累計（上漲 − 下跌） | 看斜率；指數新高但 A/D 走平 = 參與度收窄 |
| A/D 淨漲跌（20 日） | 近 20 日 A/D 變化 ÷（樣本數 × 20）× 100% | 每日平均有多少比例的樣本「跌多於漲」；負值＝賣壓，且與市場規模無關 |
| McClellan | (adv−dec)/(adv+dec)×1000，EMA19 − EMA39 | 零軸上方動能偏多 |
| 52 週新高／低 | 收盤創近 250 根新高／新低 | 新高家數萎縮通常領先於指數轉弱 |

均線一律用**復權收盤**（Yahoo `adjclose`、騰訊 `qfq`），除息日不會造成假跌破；
Nasdaq 與 ETF 代理只有原始收盤，報告會標示來源分佈與「ETF 代理」標籤。

**精確定義（原本在頁面的「方法」分頁，現在只寫在這裡）**

- **站上長均線比例**：收盤 > SMA(N)，港股 N=250、美股 N=200、A 股 N=250；分母是**當日已有均線值**的樣本（未滿 N 根的不計）。
- **漲跌家數**：收盤對比自己上一根 K 線，只統計當日有報價的樣本；全市場漲跌用批次快照算，樣本池用日線算。
- **A/D Line**：累計（上漲家數 − 下跌家數），窗口第一天設為 0，看斜率比看絕對值有用。
- **A/D 淨漲跌（20 日）**：`(A/D Line 今日 − 20 日前) ÷ (樣本數 × 20) × 100%`，即近 20 個交易日「每日平均淨漲跌」佔樣本的比例。
  原本直接印 A/D 點數（如 −5,728）跟市場規模掛鉤、跨市場不可比，改成百分比後港股／美股／A 股可以直接對照。
  頁面卡片仍保留「20 日累計」原始點數作輔助；A/D Line 圖表本身仍是累計值，看的是形狀與斜率。
- **McClellan**：(adv−dec)/(adv+dec)×1000，取 EMA19 − EMA39；正值代表短線動能偏多，零軸以虛線標出。
- **上漲家數佔比**：上漲 ÷（上漲＋下跌）× 100%，固定 0–100% 刻度、50% 為中軸，80%／20% 為強弱分界（圖上彩色虛線）。棒型圖每根從 0% 基線往上長。
- **52 週新高／低**：收盤創近 250 根新高或新低。**統計範圍是樣本池，不是全部掛牌股**；分母＝樣本池中已滿 250 根日線的檔數，上市或抓取不足 250 根的不計。
- **寬度解讀**：以 40%／50%／60% 分檔，加上 20 日變化、當日廣度、新高新低與行業離散度，規則式生成，可逐條對照 payload 數字覆核。
- **行業強度（A 股）**：A 股無穩定行業欄，改用 30 檔行業／主題 ETF 的復權收盤當代理，每條給「距 MA250」「當日」「20 日」；這是行業指數的位置，不是該行業內部個股站上均線的比例。
- **信用面板（美股）**：VIX＝Yahoo `^VIX`；S&P 500＝Yahoo `^GSPC`。信用利差為三層備援：① FRED API `BAMLH0A3HYC`（ICE BofA US CCC & Below High Yield OAS，單位 %，日頻，走 `api.stlouisfed.org`，需 key）；② 免 key 的 FRED CSV `fredgraph.csv` 同序列；③ DollarLiquidity 鏡像 `hy-spread`（上游 FRED `BAMLH0A0HYM2`，整體高收益債 OAS，原始為基點、÷100 轉 %，授權 CC BY 4.0，來源標註 dollarliquidity.com）。**①②同為 CCC 序列、③為 HY 整體**；FRED 兩端同口徑可增量合併，切到鏡像時整包取代舊快取、不混疊，圖例名稱隨實際來源改寫。長序列存在 `data/cache/credit_panel.json`，每輪增量合併——Yahoo 取 10 年日線，FRED 從上次最後日期往前 7 天要新觀測值，按日期覆蓋合併。三條按日期聯集對齊、缺值留空；任一序列失敗沿用快取舊值，三條都沒有才整塊隱藏。面板失敗不進 health check，不拖死主流程。
- **FRED API key**：key 讀環境變數 `FRED_API_KEY`（CI 設為 GitHub Secret），亦可填 `config/settings.json` 的 `spread.fred.api_key`（僅本機方便用，勿隨公開包外洩）。未設 key 時自動跳過 API 層、退回免 key CSV。GitHub Actions 需在 repo 設定 Secrets → `FRED_API_KEY`，工作流「Fetch and compute breadth」步驟已注入該變數。
- **信用利差歷史深度**：FRED 自 2026-04 起對該系列僅保留約 3 年觀測值，DollarLiquidity 鏡像同樣約 3 年日頻；10 年視窗下利差線在更早日期會留空（斷點），屬數據源限制而非抓取故障。
- **抓取統計**：Yahoo／Nasdaq／騰訊／當日快取／失敗檔數寫在 `meta.sources`，失敗過多會出現在頁面「本次抓取提示」。成交量只用於圖表，不參與任何計算。

---

## 樣本池怎麼選

全市場漲跌家數很便宜（一次批次報價），所以覆蓋全部掛牌股本證券。
但均線寬度要逐檔抓 200／250 根日線，成本高，因此只取：

- **港股**：HKEX 證券清單 → 當日成交額排序，取前 400 檔（低於 500 萬港元剔除）＋ `config/hk_core.json` 保底名單
- **美股**：Nasdaq screener → 市值排序，取前 800 檔（股價低於 3 美元剔除）＋ `config/us_core.json` 保底名單
- **A 股**：新浪 `hs_a` 節點 → 成交額排序，取前 500 檔（成交額低於 5,000 萬人民幣剔除，ST／退市剔除）

要改規模就調 `config/settings.json` 的 `universe_cap` / `min_amount` / `min_mcap`。

---

## 產物

```
out/reports/breadth-YYYY-MM-DD.html   當期報告（含全部資料，可直接寄或存檔）
out/reports/latest.html               固定檔名，永遠指向最新一期
out/data/latest.json                  同一份資料的 JSON，供外部工具取用
out/publish.json                      as_of + 絕對網址（site 為站台根，Discord 文案用它）
out/discord-note.txt                  推送用的純文字
data/history/hk.json, us.json, cn.json 每日寬度摘要（append，留 750 筆）
data/cache/credit_panel.json           信用面板長序列增量快取（CI 自動 commit）
```

明細 K 線只給表格前後各 15 名（三個市場合計約 90 檔），每檔多抓 `ma_long + 130` 根算均線、
只輸出最後 120 根，單檔約 3 KB，全頁 HTML 約 1 MB 上下。

Pages 倉庫收到的檔案：

```
index.html            latest.html
breadth-YYYY-MM-DD.html（只留最新 KEEP_DAYS 份）
data/latest.json
data/history/*.json
.nojekyll
CNAME（若本倉庫根目錄有）
```

---

## 已知限制

- **行業寬度只有美股是真的按行業聚合**。港股清單沒有行業欄；A 股改用 30 檔行業／主題 ETF 代理（`config/settings.json` 的 `cn.sector_etfs`），
  給的是「行業指數相對 MA250 的位置」與當日／20 日動能，**不是該行業內部個股站上均線的比例**。想換代理就改那張清單，抓不到或歷史不足 250 根的自動跳過。
- 免費行情源會延遲、會改版。失敗檔數過多時，寬度比例會偏向仍有報價的個股。`Health check` 會擋三件事：
  任一市場樣本不足 30 檔、寬度或全市場漲跌為 0（通常代表行情源欄位改名）、資料截止日距執行日超過 3 個工作日（節日或源頭延遲造成的舊資料）。
  任何一項不過就讓 workflow 失敗，不會把半成品或昨天的數字推上 Pages。
- **倖存者偏差**：頁面上的歷史序列，是用「今天的樣本池」回算過去的，期間退市或被剔出的個股不在歷史裡；
  真正乾淨的序列是逐日累積的 `data/history/*.json`，要拿來做回測或百分位請用那一份。
- **`.bars_cache.gz` 只在同一台機器連續執行時有效**。GitHub runner 每次都是新的，CI 上等於沒有快取；
  本機想加速可以留著，CI 不用管它。
- 本頁只描述市場結構，不構成投資建議。
- Yahoo 對同一 IP 有速率限制，`WORKERS` 開太大反而更慢。
- 新浪 A 股清單是**當日快照**，只能拿來做當日漲跌與流動性排序，歷史寬度仍要靠逐檔 K 線。
- 樣本池按流動性篩選，天然偏大型股；中小型股的寬度要另外建池。
- **信用利差沒有 Yahoo 序列**。Yahoo 只提供指數／ETF 行情，沒有美國高收益 OAS；利差走 FRED API（key）→ FRED 免 key CSV → DollarLiquidity 鏡像三層備援。FRED API 主機 `api.stlouisfed.org` 與被留置的 CSV 主機不同通道；本機網路若連不上屬本地網路限制，CI 上不影響（與現有指數同源問題）。MacroMicro 自建的 CCC 指數與 BAML OAS 口徑略有差異，走勢一致、絕對值小別，不當同一序列對價。三層都失敗時利差線沿用快取舊值、快取也無則整條隱藏，其餘兩條不受影響。
- 本頁只描述市場結構，不構成投資建議。

---

## 檔案結構

```
market-breadth/
├── .github/workflows/breadth.yml   只有 workflow_dispatch，外部 cron 觸發
├── config/
│   ├── settings.json               樣本池上限、均線週期、指數清單（hk / us / cn）
│   ├── hk_core.json                港股保底名單
│   └── us_core.json                美股保底名單
├── scripts/
│   ├── common.py                   HTTP／xlsx／JSON／日誌
│   ├── sources.py                  各資料源與併發抓取（新浪／騰訊／Yahoo／Nasdaq）
│   ├── breadth.py                  寬度指標計算 + 寬度解讀
│   ├── style.py                    CSS + SVG 圖表 JS + K 線彈窗
│   ├── build_report.py             HTML 組裝
│   ├── post_to_discord.py          Discord 推送
│   ├── mock_data.py                合成資料（--mock）
│   └── run_all.py                  總控
├── data/history/                   每日摘要歸檔（CI 自動 commit）
└── requirements.txt                空的：全標準庫，無第三方依賴
```

---

## 之後要加什麼

- 港股／A 股行業寬度：港股要 `config/hk_sectors.json` 維護「代碼 → 行業」；A 股若拿到行業欄，可把 `sector_etfs` 換成真正的行業成分股聚合，`breadth.py` 已經支援傳入 `sectors`
- 中小型股寬度：複製一組 settings，把 `universe_cap` 換成按市值升序取
- 寬度百分位：`data/history/*.json` 累積三個月後，就能算「今天的寬度在過去一年的位置」
- 200 日均線版的 A 股對照：`settings.json` 的 `cn.ma_long` 改 200 即可，解讀文字會跟著換