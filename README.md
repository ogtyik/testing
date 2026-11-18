# us-vcp-cup-handle-scan-github-template

這是可直接上 GitHub 的 **美股 VCP + 杯柄（Cup with Handle）全市場掃描模板**，現已改成：

- 掃描前 **優先讀取每月更新的流動性股票池**
- 每月 updater 改成 **prepare → matrix shard → aggregate**
- 本地直接跑月更時，預設也會像掃描任務一樣 **4 路並行**
- 先排除不需要的股票，再進入正式掃描

## 這個模板現在內建了什麼

- **VCP + 杯柄** 共用全市場掃描架構
- 正式掃描前優先讀取 `data/universe/us_symbols.csv`
- 每月自動更新 **流動性股票池**
- 月更時自動排除：
  - **過去 30 天平均成交額 < 1500 萬美元** 的股票
  - Yahoo 報錯 / 可能已退市 / 可能未上市 / 空 bars 的股票
- 內建 **18 分片 + 6 並發** 的正式掃描預設
- Discord / 手機端友好的 Markdown 簡報
- 可選自動發送到 Discord webhook

## 掃描前預篩設計

正式掃描前，`scripts/run_us_vcp_scan.sh` 會優先讀取：

- `data/universe/us_symbols.csv`：月更後保留下來的掃描股票池
- `data/universe/monthly_excluded_symbols.json`：月更時判定需排除的股票
- `config/exclude_symbols.txt`：你手動指定不要掃的股票

流程是：

1. 先讀月更股票池 `us_symbols.csv`
2. 再用 `monthly_excluded_symbols.json` 做安全二次排除
3. 再套用 `config/exclude_symbols.txt`
4. 最後才切 shard、做 stage1 / stage2 掃描

也就是說，以後掃描前會先把：
- 月更判定流動性不足的股票
- 可能已退市 / 未上市 / Yahoo 對不到的股票
- 你手動想排除的股票

先剔掉，再做正式掃描。

## 形態邏輯

- **VCP**：偏向多次回撤遞減、波幅收窄、量能乾淨、貼近或突破 pivot 的收縮整理
- **杯柄（Cup with Handle）**：偏向較長時間圓弧杯身，右側回到前高附近後形成上半部短柄，最後貼近或突破 pivot
- 同一標的會同時檢查 **VCP** 與 **杯柄**
- 若同時符合，保留分數較高者為主輸出，並在 JSON 保留 `matched_patterns`

## 目前掃描本身的流動性條件

掃描器本身仍保留原本的 stage1 / 形態流動性邏輯：

- **stage1**：過去 20 個交易日平均成交額 ≥ 2000 萬美元
- VCP / 杯柄偵測中，也會要求近 20 日成交額達標

所以現在是 **兩層篩法**：

1. **月更股票池**：30 日平均成交額 < 1500 萬美元者先剔掉
2. **正式掃描**：再用原本 20 日 / 2000 萬美元邏輯做進一步流動性過濾

## 目錄結構

- `us_vcp_scan.py`：VCP + 杯柄掃描主程式
- `us_pattern_scan.py`：共用下載 / 流動性 / 股票池工具
- `jlaw_enrich.py`：J.Law 融合富化（大盤環境提醒 + RS + 止損/風回比/倉位）
- `excel_export.py`：候選信號 / 摘要 Excel 匯出與 7 天滾動清理
- `scripts/run_us_vcp_scan.sh`：本地與 GitHub Actions 共用掃描入口
- `scripts/update_symbol_universe.py`：每月更新流動性股票池與排除池
- `scripts/post_to_discord.py`：可選 Discord webhook 發送
- `.github/workflows/us-vcp-scan.yml`：工作日掃描 workflow
- `.github/workflows/update-universe-cache.yml`：每月 matrix 股票池 updater
- `data/universe/`：股票池與月更排除池快取
- `config/exclude_symbols.txt`：手動排除清單

## 本地使用

### 1) 安裝依賴

```bash
python -m pip install -r requirements.txt
```

### 2) 先更新一次每月流動性股票池

```bash
python scripts/update_symbol_universe.py
```

這會自動執行：

- `prepare`
- `4 個 shard（本地最多同時 4 路）`
- `aggregate`

如需手動指定本地並行數：

```bash
python scripts/update_symbol_universe.py --shard-count 4 --max-parallel 4
```

並產生：

- `data/universe/us_symbols.csv`
- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`
- `data/universe/manifest.json`

### 3) Smoke test（只掃 200 個）

```bash
bash scripts/run_us_vcp_scan.sh --max-symbols 200
```

### 4) 全量掃描

```bash
bash scripts/run_us_vcp_scan.sh
```

## 本地 matrix 月更 updater（可分段手動跑）

```bash
# 1) prepare
python scripts/update_symbol_universe.py --mode prepare --workspace-dir .tmp/universe_update --shard-count 4

# 2) shard（也可手動平行跑）
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 1
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 2
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 3
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 4

# 3) aggregate
python scripts/update_symbol_universe.py --mode aggregate --workspace-dir .tmp/universe_update
```

也支援 freshness guard：

```bash
python scripts/update_symbol_universe.py --skip-if-fresh-days 25
```

如果 `manifest.json` 和所需 cache 檔都存在，而且距離上次更新未超過 25 天，就會直接跳過。

如需強制重跑：

```bash
python scripts/update_symbol_universe.py --force-refresh
```

## GitHub Actions

### 1) 工作日掃描

workflow：`.github/workflows/us-vcp-scan.yml`

預設定時：

```yaml
schedule:
  - cron: '20 22 * * 1-5'
```

掃描 workflow 會先檢查本地是否已有：

- `data/universe/us_symbols.csv`
- `data/universe/monthly_excluded_symbols.json`
- `data/universe/manifest.json`

若缺少，就會先自動跑一次 `scripts/update_symbol_universe.py` 再掃描。

### 2) 每月更新流動性股票池

workflow：`.github/workflows/update-universe-cache.yml`

預設定時：

```yaml
schedule:
  - cron: '0 2 1 * *'
```

即：**每月 1 號 UTC 02:00** 自動更新一次月更流動性股票池。

現在已改成三段式：

1. **prepare**
   - 下載 Nasdaq Trader 名單
   - 整理 regular securities
   - 切成 matrix shards
2. **update-shards**
   - 每個 shard 平行下載近 2 個月 Yahoo bars
   - 判斷 30 日平均成交額是否 < 1500 萬美元
   - 收集可能已退市 / 未上市 / 對不到的代號
3. **aggregate**
   - 匯總所有 shard 結果
   - 生成最終 `us_symbols.csv` 與月更排除池
   - commit + push 回 repo

### workflow_dispatch 可調參數

手動跑月更 updater 時可調：

- `force_refresh`
- `shard_count`
- `max_parallel`

預設：

- `shard_count = 4`
- `max_parallel = 4`

本地 `python scripts/update_symbol_universe.py` 的 `full` 模式現在也會沿用這組預設：

- `shard_count = 4`
- `max_parallel = 4`

## 手動排除股票

你可以編輯：

```text
config/exclude_symbols.txt
```

一行一個代碼，例如：

```text
AAPL
TSLA
BRK.B
```

正式掃描前會自動套用。

## Discord webhook（可選）

如在 GitHub repository secrets 設定：

- `DISCORD_WEBHOOK_URL`

workflow 跑完後，會把最新 Markdown 發到該 webhook 對應頻道。

## Excel 歷史存檔（比較與回測）

每次掃描完成後，會自動把抓到的候選信號與掃描摘要保存為 Excel，方便事後跨日比較與回測。預設輸出到：

```text
output/excel/
├── vcp_signals_YYYYMMDD_HHMMSS.xlsx   # 當日快照（每次一份）
└── vcp_signals_history.xlsx           # 滾動歷史工作簿（候選信號歷史 + 掃描摘要歷史）
```

- **當日快照**：`候選信號`、`掃描摘要` 兩個 sheet，記錄本次完整結果。
- **滾動歷史**：同一工作簿累積最近多次掃描，便於對比同一標的跨日表現；同日同代碼同形態重複掃描會以最新結果覆蓋。
- **滾動清理**：預設只保留最近 **7 天** 的記錄與快照檔，超過天數的舊記錄與舊快照自動清除。
- **僅最終結果落盤**：多 worker 分片進程只產出中間結果，不寫 Excel；完整候選由聚合段統一匯出，避免分片殘缺快照與多進程並發寫入損壞歷史檔。
- 匯出採用「先寫臨時檔再原子替換」，避免中途異常留下半截損壞的 xlsx；匯出失敗只會記錄警告，**不中斷主掃描流程**。

可透過環境變量調整：

| 環境變量 | 說明 | 預設 |
|----------|------|------|
| `HERMES_VCP_EXCEL_DIR` | Excel 輸出目錄 | `output/excel` |
| `HERMES_VCP_EXCEL_RETAIN_DAYS` | 歷史保留天數 | `7` |

> 依賴：需安裝 `openpyxl`（已寫入 `requirements.txt`）。

## J.Law 融合富化（環境提醒 + RS + 風控倉位）

掃描出候選後，`jlaw_enrich.py` 會為每筆信號補一組**參考欄位**，與原有形態打分並列顯示：

- **大盤環境提醒（MRA-Market）**：以下載的基準指數（預設 SPY）日線判斷 MA50/MA200 多空與斜率，輸出「適合做多 / 觀望 / 不適合做多」文字提醒。**這只是文字提醒，不參與硬過濾、不會關閉或刪除任何信號。**
- **RS 相對強度**：個股相對大盤 60 日漲跌幅差值，給出 RS 評級與解讀（極強勢 / 很強勢 / 偏強 / 偏弱 / 很弱）。
- **止損 / 目標價 / 風回比**：止損 = 進場價 − ATR(14)×2.5；目標價 = 進場價 + 風險距離 × 2.0 風回比；風回比需 ≥2:1 才算合格。
- **建議倉位**：按賬戶總資金 10 萬、單筆風險 1% 反推建議股數與倉位佔比，僅作風控參考，不下單。
- **形態提示**：距樞紐低於 -5% 時標註「距樞紐偏遠」（僅提示，不收緊突破門檻）。

新增候選欄位：`RS評級 / RS差值(%) / RS解讀 / 止損價 / 目標價 / 每股風險 / 風回比 / 風回比合格 / 建議股數 / 倉位佔比 / 形態提示`；摘要表另記 `大盤環境 / 環境備註`。

可在 `config/vcp_params.yaml` 的 `jlaw_enrich:` 段調整，或用環境變量覆蓋：

| 環境變量 | 說明 | 預設 |
|----------|------|------|
| `HERMES_VCP_MARKET_INDEX` | 大盤基準指數 | `SPY` |
| `HERMES_VCP_RS_PERIOD` | RS 計算週期（交易日） | `60` |
| `HERMES_VCP_ATR_PERIOD` | ATR 週期 | `14` |
| `HERMES_VCP_ATR_MULT` | 止損 ATR 倍數 | `2.5` |
| `HERMES_VCP_TARGET_RR` | 目標風回比 | `2.0` |
| `HERMES_VCP_ACCOUNT_CAPITAL` | 賬戶總資金 | `100000` |
| `HERMES_VCP_RISK_PCT` | 單筆風險百分比 | `1.0` |
| `HERMES_VCP_FAR_PIVOT_PCT` | 偏遠提示閾值（%） | `-5.0` |

> 所有富化步驟失敗只留空欄位並記日誌，不中斷掃描、不影響原有信號。

## 歷史評估入口（回測用）

檢測器除了在最新 K 線末端出信號，也支持在**任意歷史 K 線**處評估形態，供離線回測逐時點重跑：

- `detect_best_pattern(symbol, df, stderr_path=None, as_of_idx=None)`
  - `as_of_idx=None`（默認）：以傳入 `df` 的末端為評估日，行為與舊版完全一致（向後兼容）。
  - 給定索引：只取第 `0..as_of_idx` 根 K 線切片評估，各形態窗口相對該評估日截取；返回行附 `as_of_date`（評估日日期）。支持負索引。
- `detect_patterns_as_of(symbol, df, as_of_idx, stderr_path=None)`：顯式歷史評估包裝，內部即調用上面的入口。

暖機門檻以**評估日之前**的歷史計：VCP 需 ≥180 根、杯柄需 ≥200 根；歷史不足時返回 `None`。

```python
from us_vcp_scan import detect_patterns_as_of

# 在第 179 根 K 線處評估（不含之後的未來數據）
row = detect_patterns_as_of("AAPL", df, as_of_idx=179)
if row:
    print(row["as_of_date"], row["pattern"], row["pivot"], row["price"])
```

> 事件研究式回測腳本（歷史切片重跑形態 + 事後盈虧判定 + 分層勝率）位於項目根目錄 `backtest_jlaw.py`，不在本掃描器包內；可作為接入歷史評估入口的範例。

## 每次掃描輸出

在最新 `output/<timestamp>/` 目錄可看到：

- `all_symbols.txt`
- `prefilter_summary.json`
- `final_output.json`
- `us_vcp_scan_stderr.log`
- `shard_*.json` 或 `worker_*`
- `us_vcp_scan.md`（GitHub Actions 內會另外複製）

其中：

- `all_symbols.txt` = 預篩後真正進入掃描的股票列表
- `prefilter_summary.json` = 本次掃描前套用了多少股票池 / 月更排除 / 手動排除

## 推薦上線順序

1. 本地先跑 `python scripts/update_symbol_universe.py`
2. 本地再跑 `bash scripts/run_us_vcp_scan.sh --max-symbols 200`
3. GitHub Actions 手動跑 `update-universe-cache`
4. GitHub Actions 手動跑 `us-vcp-cup-handle-scan` 的 `smoke_200`
5. 檢查 Markdown / artifact / 月更 commit 是否正常
6. 再啟用全量定時掃描
