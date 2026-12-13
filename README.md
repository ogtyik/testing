# Sector Rotation L1/L2/L4/L5

美股板塊輪動的資料層與報告層。把原本「只比相對價格」的排名，升級成可歸因、可驗證的四層體系（另加一層個股動能），一次執行同時產出日報與週報。

純標準庫，沒有第三方依賴，不需要 `pip install`。

---

## 相較前一版（etf-flow-action）改了什麼

| 項目 | 舊版 | 本版 |
|---|---|---|
| 層次 | 只有 L2 資金流 | L2 資金流 + L1 貢獻分解 + L4 延續性 + L5 個股動能 |
| 產物 | JSON / CSV | JSON / CSV + 日報 HTML + 週報 HTML（含三張內嵌 SVG 圖與動能表） |
| 價格源 | 無 | Nasdaq 優先，Yahoo 備援（帶 adjclose） |
| 權重歸一化 | — | 只用有價成分歸一化（修掉缺價稀釋超額的 bug） |
| 成分股代碼過濾 | — | 只接受純字母（排除 `IXCZ6` 這類內部代碼） |
| 快照命名 | `data/YYYY-MM-DD/`（執行日） | `data/asof-YYYY-MM-DD/`（資料日） |
| 重跑噪音 | `generated_at` 每次變，多一個 commit | 快照去時間戳，同資料重跑不產生 commit |
| 權重歷史 | 無 | 每日寫入 `data/weights/<as_of>/`，逐步累積 PIT 權重 |

---

## 四層在做什麼

**L1 歸因**　把板塊強弱拆成個股貢獻。

```
板塊超額(bp) = Σ wᵢ (rᵢ − r_SPY) × 10000      wᵢ 只在有價成分內歸一化
等權價差(bp) = (r_RSP − r_XL) × 10000          同窗口
```

同時算 5 / 20 / 60 日三個窗口。超額回答「比大盤強多少」，價差回答「是龍頭帶動還是一整片」。
沒有價差時，XLC（META 佔 21%）與 XLU（最大 12.9%）看起來一樣，但內涵完全不同。

**L2 資金流**　份額變動＝錢是不是真的進去。

```
flow_t = (shares_t − shares_{t−1}) × NAV_t
z20    = 近 20 日累計 flow_pct 在過去 252 日同長窗口中的標準分
```

**L4 延續性**　判斷這波輪動是「正在形成」還是「已經走完」。三個證據：

1. 5/20/60 日超額是否同向（三窗口全正＝結構性；只有 5 日正＝短線噪音）
2. 20 日超額排名相對 5 個交易日前是升是降
3. 價格 × 資金四象限：漲＋流入（資金追價）／漲＋流出（獲利了結）／跌＋流入（越跌越買）／跌＋流出（撤離）

刻意不合成 0–100 的「延續分」。權重怎麼定都主觀，還會讓人誤以為那是機率。

**L5 個股動能**　板塊對了，買哪一檔。只做排名與觀察，不產生買賣訊號。

```
總 Rank = 0.2×20R + 0.4×60R + 0.4×120R                       百分位加權，不看名次
Watchlist 四條件（符合 ≥3 項入列）
  C1 距 200 日線 0–15%      還在均線附近，沒追高
  C2 200 日均線 20 日斜率為正 結構已翻多
  C3 波動收縮 ≤0.8          近 10 日波動 ÷ 前 20 日
  C4 20 日相對超額比 10 日前改善 相對強度拐點
```

候選池是 11 個板塊持股去重後的約 500 檔，所以天生就偏大型權值股，中小型不在視野內。

---

## 資料源策略

**價格**：Nasdaq historical API 先試，失敗或不受理（如 `BF.B`）才退回 Yahoo chart API。

- Nasdaq：穩定、無 cookie、單檔 0.3–0.5 秒，但只有未調整收盤
- Yahoo：有 `adjclose`，可消除除息偏差；部分網路環境會 403（本機實測連 SPY 都 403，GitHub runner 實測可用）

報告的「來源與方法」頁會列出本次各來源的檔數分佈。

**權重**：SSGA `holdings-daily`（每日，含 Weight）。
**份額與 NAV**：SSGA `navhist`（T+1）。

---

## 執行

本 repo **不設 GitHub 內建排程**（`schedule:` 已移除），避免和外部 cron 重複觸發、同日報告互相覆蓋。CI 只保留 `workflow_dispatch` 一個入口，由外部 cronjob 呼叫 API 觸發：

```bash
curl -X POST \
  -H "Authorization: Bearer $GH_PAT" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/ogtyik/testing/actions/workflows/sector-rotation.yml/dispatches" \
  -d '{"ref":"main","inputs":{"tickers":"","windows":""}}'
```

也可以在 Actions 頁手動 Run workflow（可填 `tickers`／`windows` 覆寫）。觸發後約 2–6 分鐘出報告；同日重跑會蓋掉同一天檔案，不會多一份。

**Discord 推送（跑完自動發連結）**：報告推上 Pages 之後，`Notify Discord` 用 `scripts/post_to_discord.py --text` 發一則 ≤2000 字元的純文字訊息，內容是 `as_of`＋日報／週報連結＋最強最弱板塊＋20 日資金流頭尾。用 `--text` 而不是 embed，因為 Discord 只對訊息 content 保證 linkify，embed title 在手機端點不開。

一次設定：

1. repo → Settings → Secrets and variables → Actions → New repository secret，名稱 `DISCORD_WEBHOOK_URL`，值為頻道 webhook URL（Channel → Integrations → Webhooks）。
2. 沒設 secret 時兩個通知步驟都只寫一行「跳過推送」到 Step Summary，workflow 不會失敗。

失敗通知：`notify-failure` job 用 `if: failure()` 掛在 `pipeline` 後面，任何一步掛掉就發一則紅字 embed「本輪沒有新的日報／週報」。它有 `actions/checkout`，因為要拿到腳本本體。

連結也可給外部工具直接用：跑完會寫 `out/publish.json`（日報／週報絕對網址、`as_of`）：

```json
{"as_of":"2026-12-11","site":"https://ussector.geminix.ccwu.cc/",
 "daily":"https://ussector.geminix.ccwu.cc/daily-2026-12-11.html",
 "weekly":"https://ussector.geminix.ccwu.cc/weekly-2026-12-11.html",
 "daily_latest":"https://ussector.geminix.ccwu.cc/latest-daily.html",
 "weekly_latest":"https://ussector.geminix.ccwu.cc/latest-weekly.html"}
```

不想抓 artifact 也可以直接拼固定路徑：`https://ussector.geminix.ccwu.cc/latest-daily.html`、`/latest-weekly.html` 永遠指向最新一期。要改域名就在 workflow 設 `SITE_BASE`。

`post_to_discord.py` 另外支援（手動除錯用）：`--mode embed|plain|file`、`--file <txt>`、`--dry-run`（只驗 payload 不發）、`--thread-id`、`--webhook` 直接給 URL。發送失敗會依序退回 plain → 附件，4xx 直接把 Discord 回傳的錯誤原文打到 log。

本地跑：

```bash
python scripts/run_all.py
```

或分層跑：

```bash
python scripts/l2_flow.py
python scripts/l1_attribution.py
python scripts/l4_persistence.py
python scripts/l5_momentum.py
python scripts/build_reports.py
```

環境變數：

| 變數 | 預設 | 說明 |
|---|---|---|
| `OUT_DIR` | `out` | 輸出目錄 |
| `TICKERS` | 空 | 只跑指定板塊，如 `XLK,XLE` |
| `WINDOWS` | `5,20,60` | 覆寫 L1 窗口 |
| `WORKERS` | `8` | 價格抓取併發數；超過 12 容易出現 URLError |
| `PRICE_PREF` | `nasdaq` | 設 `yahoo` 則優先抓 Yahoo（有 adjclose，可消掉除息偏差），失敗才退回 Nasdaq |
| `SR_INSECURE_SSL` | 空 | 設 `1` 才關閉 TLS 憑證驗證（企業代理／自簽環境）；預設驗證開啟 |
| `KEEP_SNAPSHOTS` | `60` | `Commit snapshots` 只保留最近 N 個交易日的 `data/weights` 與 `data/asof-*` |

首次執行需抓約 530 檔價格（兩年區間，200 日均線要用），本機約 6–8 分鐘；同日重跑走 `out/.price_cache.json`，約 1 分鐘。

價格基準：Nasdaq 只有未調整收盤，Yahoo 有 adjclose。混用時高息板塊（XLE／XLU／XLP／XLRE）除息日落在窗口內會被低估，報告「來源與方法」會列出本次各基準檔數並標示是否混用；`attribution.json` 的 `meta.price_basis` 有同樣資訊。

資金流：`window_sum` 資料不足時回 `None` 而不是 0，報告顯示 `n/a`，不會跟「真的零流入」混在一起。

價格起抓日由 `PRICE_START` 控制，預設 `2024-11-01`（約 500 個交易日）。200 日均線要吃到完整窗口，至少需要 1 年半以上的歷史，否則 K 線圖上的 MA200 只會出現在右半段；改這個值會讓快取失效並重新抓取。

## 產物

```
out/
├── etf_flow.json / .csv          L2
├── attribution.json              L1（5/20/60 窗口 + 等權價差 + 近 10 日滾動超額 + 60 日相對強弱路徑）
├── persistence.json              L4
├── momentum.json                 L5（動能排名 + Watchlist）
├── reports/
│   ├── daily-<as_of>.html        日報，自包含、不依賴 CDN
│   └── weekly-<as_of>.html       週報
├── weights/<as_of>/<ticker>.json PIT 權重快照
└── snapshot/<as_of>/             去時間戳快照（供 repo commit）
```

日報：概覽 → 大類資產 → 板塊相對強弱（20 日超額橫條 + 60 日相對強弱走勢）→ 20 日超額與歸因 → 誰在貢獻 → 5 日短線位置 → 資金流（表 + 四象限）→ 延續性 → 強勢股動量排名 → 突破前 Watchlist → 來源與方法。
週報：概覽 → 大類資產 → 60 日結構位置 → 一週排名變遷（含廣度變化）→ 一週資金流 → 20 日對照 + 四象限 → 延續性與背離 → 動能排名 → 方法。

### 報告介面

- **主題**：右上工具列一顆**下拉選單**（`<select id="theme-sel">`）直接選「黑夜／暗金／霓虹／白日」，不用再逐個循環點。選擇存在 `localStorage` 的 `sr-theme`，下次開同一份檔案會沿用。預設黑夜。選單寬度固定 118px，箭頭是 CSS 畫的（不依賴系統控件），四個主題各自有自己的邊框與圓角。
  - **黑夜**：原版終端配色（`#0D1117` 底、`#161B22` 卡、`#E3B341` 琥珀強調、漲琥珀／跌灰藍），維持不動。
  - **暗金**：以原版琥珀為主色的升級版——底色壓到 `#090B0F`，卡片改「玻璃卡」（`linear-gradient(180deg,rgba(227,179,65,.055),transparent 46%)` 疊在 `#101319` 上）、圓角 12px、邊框降到 `rgba(227,179,65,.13)`，右上角一團琥珀光、左下角一團冷藍補色；漲 `#E9BE55` 帶微光、跌 `#7C86A8` 灰藍。陰陽燭琥珀 `#E3B341`／灰藍 `#7C86A8`，彈窗說明「陽燭琥珀／陰燭灰藍」。圖例「琥珀金為正、灰藍為負」。
  - **霓虹**（青春炫酷）：白底＋雙色柔光暈，電光青 `#00D1C1`／螢光紫 `#7C3AED`；卡片走「粗黑邊＋實心硬陰影」（`border:2px solid #12141A`、`box-shadow:5px 5px 0 #12141A`）、圓角 14px，印章是螢光黃 `#E6FF3D` 貼紙、H1 右側跟一枚青紫漸層色塊、選中列整條螢光黃底。漲 `#0FA958` 綠／跌 `#F0355A` 紅，陰陽燭同白日（陽燭橘黃 `#F2A93B`／陰燭黑 `#1C1C1A`），MA200 用螢光紫 `#6D3BE8`。圖例「綠色為正、紅色為負」。
  - **白日**：用早期那套「清新紙感」UI 設計配置——`#F6F6F3` 紙底、白色卡片配 `#E4E4DE` 細邊、`#EB6834` 橙色強調、漲 `#1BAF7A` 綠／跌 `#E34948` 紅（A 股習慣）、藍 `#2A78D6`，KPI 卡白底浮在紙面上，表格 hover `#FBFBF8`。所有圖表顏色都走 CSS 變數，切主題時橫條、晶片、數字一起換。
  - **陰陽燭**：用獨立變數 `--candle-up` / `--candle-down`，不跟漲跌數字共用。黑夜＝陽燭琥珀 `#E3B341`／陰燭淺灰 `#9AA4B2`（原樣不變）；暗金＝琥珀／灰藍 `#7C86A8`；霓虹與白日＝陽燭橘黃 `#F2A93B`／陰燭黑 `#1C1C1A`。K 線彈窗標題的說明文字也跟著主題切換。
  - **橫條圖（棒型圖）**：用 `--bar-pos` / `--bar-neg`。黑夜＝正 `#E3B341` 琥珀／負 `#9AA4B2` 淺灰（原樣）；暗金＝琥珀 `#E3B341`／灰藍 `#7C86A8`；霓虹＝正 `#0FA958` 綠／負 `#F0355A` 紅；白日＝正 `#1BAF7A` 綠／負 `#E34948` 紅。三張橫條（20 日核心、主題、60 日核心）共用同一組色，圖下說明文字由 `data-legend-cols` 依主題改寫。
  - **散點圖（資金流 × 超額）**：點色與「漲＋流入／跌＋流出」兩個角標同樣吃 `--bar-pos` / `--bar-neg`；「漲＋流出」角標用 `--txt-3` 灰、「跌＋流入」用 `--blue` 藍。
- **滾動窗口**：所有長表都放在固定高度容器（`.rank-scroll` 432px、`.chart-scroll` 440px），表頭 sticky，版面不會被單一長表撐爆。
- **與入口主頁聯動**：`https://hub.geminix.ccwu.cc`（或 `ogtyik.github.io/hub-site`）是 iframe 入口，跨來源無法共用 `localStorage`，所以報告另外吃兩種訊號——① 網址 `?theme=neon`（主頁開 iframe、或 Discord 連結直接帶）；② `postMessage({type:'sr-theme', theme:'neon'})`，只放行 `HUB_ORIGINS` 內的來源（hub 與 `ogtyik.github.io`、同源）。收到後會即時換色並寫回 `localStorage`。同源分頁之間則靠 `storage` 事件即時同步。
- **走勢圖**：表格任一列、板塊 chip、動能表的代碼、**三張橫條圖（20 日核心／60 日核心／主題）的任一條**都可點，開 K 線彈窗（蠟燭＋MA200＋成交量，3M／6M／1Y 切換，hover 讀 OHLC）。資料來自報告內嵌 payload，不需要外網。
- **深連結**：`report.html#sym=BIIB` 直接開該檔走勢圖。
- **單位**：全部顯示成百分比。內部仍以 bp 計算（100bp = 1%），輸出時除以 100，畫面與文字都不再出現 bp 或 pp。
- **60 日走勢折線圖已移除**，改成 60 日超額橫條（可點開走勢），日報與週報都有。
- **大類資產**：前三欄是絕對報酬，最後一欄才是相對 SPY 的差額；QQQ（大型科技）與 IBIT（比特幣現貨 ETF）已加入。
- **摘要的內部換手**：拿 20 日與 60 日排名比對，同一大類（防禦／週期／成長／利率敏感）內若領先者換人或成員位移 ≥3 名，就寫成一句，例如「防禦內部換手：醫療由 60 日第 2 退到 20 日第 6，改由必需消費帶頭」。

### 主題板塊（與核心板塊並列）

- 核心 11 個 SPDR 板塊之外，另有 25 個**主題板塊**（BOTZ 人工智能、SOXX 半導體、SMH 半導體設備、IGV 軟件、SKYY 雲計算、CIBR 網絡安全、QTUM 量子計算、ROBO / ARKQ、XBI / ARKG、FINX、KWEB 中概互聯網、ICLN、TAN、LIT、NLR、REMX、SRVR 數據中心、ARKX 太空、ITA 宇航國防、METV、PHO 水資源；LITE 光通信與 MU 存儲概念為單股代表），清單在 `config/themes.json`。
- 每個主題取 stockanalysis.com 前 10 大持倉（`data/theme_holdings.json` 快取 25 天，可 commit 進 repo，CI 就不必每次抓）。同一支股票可能屬於多個主題，取**權重最高**的主題當標籤——所以動能表的「板塊」欄實際是主題名。
- 報告新增：主題板塊 20 日超額橫條圖、「主題板塊明細」表（單日／5 日／20 日相對、短期狀態、動作），以及動能表的**主題篩選**下拉（26 個主題名 + 其餘核心板塊標籤）。

### 動能表四個類別

- 分頁：類別1 底部反轉（20R、60R 都在 75–89 且 120R < 80）、類別2 底部反轉（20R、60R ≥ 90 且 120R < 80）、類別3 超強勢（總 Rank ≥ 90）、類別4 貼近 200 日線（站上 SMA200、距離 ≤ 20%、且 SMA200 斜率為正）、完整排名。
- 百分位口徑：20R／60R／120R 各為對 SPY 超額報酬在當日池子內的百分位（1–99）；`總 Rank = 0.2×20R + 0.4×60R + 0.4×120R`，與原版一致。
- **相對轉強（C4）怎麼算**：`rs_delta = 20 日相對超額 − 10 日前那一段 20 日窗口的相對超額`，兩者都換成 %（內部 bp ÷ 100）再相減，單位是百分點，顯示成 %。例：INTC 現窗口 −3.85%（−10.70% − SPY −6.85%）、舊窗口 −32.33%（−37.66% − SPY −5.33%），差值 +28.48，就是「比 10 天前少輸 28 個百分點」。正值入 C4。
- 分頁與篩選在瀏覽器端做，資料在 `out/momentum.json` 的 `cats` / `counts`，可離線重算。

payload 內嵌 250 根日 K × 90+ 檔（top30、四個類別前段、Watchlist），單份報告約 1.8 MB；K 線由原生 SVG 繪製，與原版 ECharts 版視覺一致但不依賴 CDN。

所有圖表（20 日核心橫條、60 日核心橫條、主題橫條、資金流×超額散點、K 線彈窗）都是內嵌 SVG，離線可看；用無頭瀏覽器截圖核驗時，頁面高度超過 6000px 要分段裁切，SVG 在隱藏頁籤裡會以 0 寬渲染——本報告沒有頁籤，但有時會遇到截圖時機太早而空白，加 `--virtual-time-budget` 即可。

---

## 已知偏差（報告內也有一節）

1. **權重漂移**：權重是當日快照套用整個窗口。急漲急跌的成分股權重會變，20 日窗口誤差多在 ±35bp，少數板塊（如科技）可達 150bp 以上；60 日窗口偏差更大，僅供方向參考。追蹤差超過 45bp 的板塊會標「追蹤差大」。要完全消除需要 PIT 權重，靠 `data/weights/` 逐日累積。
2. **未調整股息**：Nasdaq 價格不含股息，高股息板塊（XLU / XLP / XLRE）與 SPY 本身會小幅低估。
3. **RSPC / RSPR 規模過小**：通訊服務的等權對照 RSPC 約 5,500 萬美元、23 檔持股，房地產 RSPR 約 2 億；兩者的價差訊號不可靠。
4. **比特幣用 IBIT 代理**：Nasdaq 不提供加密貨幣行情，`IBIT` 是現貨 ETF，與 BTC 現貨的差異來自管理費、一二級市場溢價與交易時段，短窗口可視為同向，長窗口累積偏差約 1% 上下。
5. **資金流是 T+1**：`as_of` 通常比價格截止日早 1–2 個交易日，屬正常，不是抓取失敗。

---

## 部署到 GitHub Pages（自訂域名 ussector.geminix.ccwu.cc）

- 本 repo **不開 Pages**。workflow 生成 HTML 後，把成品複製到 `site/`，再 force-push 到另一個 public 倉（`vars.PAGES_REPO`），Pages 開在那邊。
- 為什麼 repo 根要放 `CNAME`：Pages 倉每次都是整棵樹被覆蓋，CNAME 只寫在 Pages 倉會被沖走。源碼倉根的 `CNAME` 是唯一來源，`Prepare Pages site` 會 `cp CNAME site/CNAME`，跟著推送內容一起走，域名永久保留。
- 內容結構：`site/index.html`（就是當日報，根路徑直接開報告）、`site/daily-<as_of>.html`、`site/weekly-<as_of>.html`、`site/latest-daily.html`、`site/latest-weekly.html`，另有一份存檔在 `site/reports/`（同名 `daily-<as_of>.html`、`weekly-<as_of>.html`、`latest-*.html`）；另加 `.nojekyll` 避免 Jekyll 處理。
- 日報／週報怎麼互跳：報告 header 有 `日報` / `週報` 兩個膠囊按鈕，href 用**同層檔名** `daily-<as_of>.html`、`weekly-<as_of>.html`。因此 dated 檔在 `site/` 根與 `site/reports/` 各放一份：根 `index.html`（＝日報）點「週報」命中 `/weekly-<as_of>.html`，`/reports/` 內的兩份互跳則命中同目錄檔案，本機直接開 `out/reports/*.html` 也一樣可用。舊的 `mode-badge` 標籤已由這組按鈕取代，當前頁以琥珀色高亮。
- 需要兩個設定：`vars.PAGES_REPO`（例 `ogtyik/us-sector-pages`）、`secrets.PAGES_DEPLOY_PAT`（對該倉有 contents:write）。沒設定時這一步只寫警告、跳過推送，artifact 照樣產出。
- `requirements.txt` 目前只有註解（整條流水線用標準庫），CI 仍會跑 `pip install -r requirements.txt`：只有註解的檔案 pip 會回報 nothing to install 而不是報錯，所以 workflow 不必為「今天裝不裝套件」改版。

## 上 CI 後先看這三件事

1. `Health check` 步驟的 `as_of` 與 `gap`。gap > 5 天代表來源延遲。
2. 價格來源分佈。若 Yahoo 佔比過半，代表 Nasdaq 在 runner 上被限流，會自動降級但仍應留意速度。
3. `追蹤差大` 的板塊清單。若異常集中在同一板塊且長期出現，通常代表該板塊持股檔結構改變（例如新增非股票列），而不是行情問題。

---

## 授權與免責

資料來自公開端點，僅供研究與教育用途，不構成投資建議。端點格式可能隨時變更；若某日 `Health check` 報錯，優先檢查 `scripts/common.py` 的 URL 模板與 header。