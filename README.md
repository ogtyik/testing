# Market Momentum Dashboard

全市場動量觀察表的 Python 實作（取代 Google Sheets `GOOGLEFINANCE()` 方案），
產出 JSON / Markdown 週報 / Parquet，並推送到 Discord。

> 本檔已與程式實態同步。舊版 README 描述的排程、輸出章節、Secrets 與實際行為不符，
> 那些錯誤已在 2026-11 的重構中一併修正（見下方「這版改掉了什麼」）。

## 快速開始

```bash
pip install -r requirements.txt

# 離線自測（不抓網路）
python scripts/momentum_dashboard.py --output-dir out --fetcher mock

# 正式執行（Yahoo）
python scripts/momentum_dashboard.py --output-dir out --history-dir history --min-coverage 0.6

# 迴歸測試
python -m unittest discover -s tests -v
```

## 觸發方式

**刻意沒有 `on: schedule`**：排程由外部 cronjob 觸發。兩種都支援：

- `workflow_dispatch`：Actions 頁面按 Run，或 `gh workflow run momentum-dashboard.yml -f fetcher=yahoo`
- `repository_dispatch`：
  `curl -X POST -H "Authorization: token <PAT>" https://api.github.com/repos/<owner>/<repo>/dispatches -d '{"event_type":"run-weekly-report"}'`

`.github/workflows/momentum-dashboard.yml` 有 `concurrency` 保護，cron 重複觸發會排隊而不是互砍。

## Secrets

| 名稱 | 必要 | 用途 |
|---|---|---|
| `DISCORD_WEBHOOK_URL` | 選 | 推送週報（走環境變數，不出現在命令列） |
| `POLYGON_API_KEY` | 選 | `--fetcher polygon/auto` 時使用。注意免費版 5 req/min，跑完整 universe 會超過 job timeout |

舊版設定的 `ALPHA_VANTAGE_KEY` 沒有任何程式碼讀它，已移除。

## 資料口徑（最重要的一節）

1. **共同日曆**：所有標的的收盤序列一律 `reindex` 到基準（SPY）的交易日曆，再計算報酬。
   跨市場假日（EIDO、JHMU 這類）不再造成「20 日窗口覆蓋不同日期區間」的錯誤比較。
2. **兩個名詞不能混**：
   - `ret_20d` = 自身**絕對**報酬
   - `rel_20d` = 同一日期區間內**相對 SPY** 的差距
   報告表格與文字都會標明是哪一種。
3. **排名母體**：分位數在**同資產類別**（equity / bond / commodity / crypto）的池內計算，
   並記錄池大小。同一檔標的在所有章節只有一份 Rank（舊版 XLV 同時出現 Rank 96 與 91）。
4. **資料不足是 NaN，不是 0%**：新上市或抓取失敗的標的不會被當成「報酬 0%」混進排名。
5. **數據日期 = 基準最後一個已收盤交易日**（不是執行當天的牆鐘日期）；盤中 bar 會被丟棄。
6. **槓桿/反向 ETF 排除**（SOXL/SOXS/FTXL…）：它們會霸佔動量榜與廣度統計。
7. **YTD** 以「last bar 年份 1/1 之前最後一個收盤」為基準；抓取跨度已改成交易日換算
   （舊版 `days+30` 日曆天 ≈ 190 根 bar，11 月跑的「YTD」其實是近 9 個月報酬）。

## 輸出章節

```
# 📊 全市場每周簡報
## 🎯 核心信號速覽        （數據日期／數據源／排名母體／大盤自身報酬／廣度／Top3）
## 🧭 一句話總結
## 🌍 大類資產概覽        （絕對 + vs SPY 雙欄，code block 手機可讀）
## 🧱 市場結構分析        （廣度／主結構／風格／成長，標題由數據決定，不寫死）
## 🎯 重點板塊（本週強弱兩端）
## 🏆 真強勢（池內 Rank ≥ 90，去重）
## 🔄 本週變化追蹤（vs 上期）   ← 需要 history
## 🔄 板塊輪動訊號
## 📊 量價配合信號 (OBV + 成交量)
## ✅ 閱讀重點
## 👀 下周優先順序
## ⚠️ 短期風險預警
## 🔎 資料品質與口徑      ← 缺檔／跨日曆／落後／資料不足／抓取統計
```

## 歷史與週對週（WoW）

輸出的 JSON 會推到 orphan 分支 `dashboard-history`（保留最近 26 期）。
下次執行 `--history-dir history` 會自動取上一期，輸出：新進／退出強勢池、Rank 大幅變動、
強勢占比變化。Actions 的 artifacts 被清理也不影響這條路徑。

首次使用要先建立分支：

```bash
git checkout --orphan dashboard-history
git rm -rf --cached . || true
mkdir -p history && echo "# 週報歷史 JSON" > history/README.md
git add history/README.md && git commit -m "init history" && git push origin dashboard-history
git checkout main
```

## 品質閘門（讓故障會報警，而不是發一份空報告）

- `--min-coverage`（預設 0.6）：有資料的標的少於此比例 → 直接非零退出，Discord 不會收到殘缺週報
- 抓不到任何資料／抓不到 SPY → 立即中止（基準缺席時所有 `rel_*` 都無意義）
- Actions 端另有 `Sanity Check Output` 步驟，檢查 Markdown 存在且含資料品質章節、標的數 ≥ 80
- `FETCH_BUDGET_SECONDS`（預設 1800）：腳本自己在預算用盡時降級並回報缺失，
  job 的 `timeout-minutes: 45` 必須明顯大於它

## 資料源的兩條路徑

Yahoo 有兩個端點，管線會自動切換：

1. `yfinance` 批次下載（省請求）
2. Yahoo **v8 chart 端點**（單檔，行為穩定；同時順帶取得標的名稱，不必再打 200+ 次 `Ticker.info`）

yfinance 被限流時**不會丟例外**，只會印錯誤並回傳空表 —— 舊版因此把整個時間預算燒在重試上。
現在會檢查 yfinance 的錯誤簿、或連續 3 批失敗就整體改用 chart 端點（實測 236 檔約 95 秒完成）。

相關環境變數：`YAHOO_REQUEST_INTERVAL`、`YAHOO_CHART_INTERVAL`、`YAHOO_BATCH_RETRIES`、
`YAHOO_PROBE_BATCHES`、`FETCH_BUDGET_SECONDS`、`POLYGON_MIN_INTERVAL`。

## 參數

```
--output-dir DIR        輸出目錄
--fetcher {yahoo,polygon,auto,mock,akshare}
--max-workers N         併發數（chart 端點兜底與 info 抓取）
--lookback-days N       回溯交易日數（預設 252）
--history-dir DIR       放上一期 JSON 的目錄（啟動 WoW）
--prev-json PATH        明確指定上期 JSON
--min-coverage F        覆蓋率門檻（預設 0.6）
--limit-tickers N       除錯用：只跑前 N 檔（會縮小排名母體，不可當正式週報）
--fetch-info            額外抓完整標的名稱（多 200+ 請求，容易被限流）
```

## 推送 Discord

```bash
DISCORD_WEBHOOK_URL=... python scripts/post_discord.py --file out/momentum_dashboard_latest.md --mode adaptive
```

`adaptive` = 摘要 embed（手機先讀）＋ 完整 Markdown 附件。其他模式：`digest`、`full`、
`file-only`、`embed`、`plain`。分段會保持章節順序、不會把 code block 切斷；
`#` 標題會被轉成粗體（Discord 不渲染 markdown 標題與表格）。

## 這版改掉了什麼（對應實測到的缺陷）

- 排名改成去重＋分池：同一檔不會有多個 Rank；債券不再和主題 ETF 比較分位
- 榜單／廣度／風險預警全部去重（舊版 256 列只有 228 檔，榜上 XLV、IBIT 重複）
- 段落 ④（IVW/IWO 查錯 category）不再空白；`_classify_action` 的詞彙錯位修正
- 「已跌破關鍵均線」「價格創新高」等敘事改由實際計算的 MA／創高欄位支撐
- OBV 趨勢改成相對換手強度，跨標的可比（舊版除以 OBV 自身均值，數字無意義）
- 寫死的板塊敘事（thresholds 的 note、② 標題）改為數據驅動或移除
- 大類資產表同時給絕對與 vs SPY 兩欄，SPY 那列不再自相矛盾
- thresholds.yaml 成為閾值與排除名單的單一來源（輪動閾值不再寫死在程式裡）
- Discord 推送不再亂序、不再破圖、失敗會回非零 exit code
- 清理工作流不再刪除所有倉庫 7 天前的 runs（那會連同週報歷史一起銷毀）
- 依賴精簡並鎖範圍（移除 fpdf2/lxml/bs4/tqdm/dotenv/schedule/tenacity 等未使用項目）

## 免責

本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。
