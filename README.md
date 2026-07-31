# us-fake-breakout-full-market-github-template

這是按你目前 **港股假突破／破底翻模板的邏輯條件**，再套用到 **美股全市場（股票＋ETF）**，並且使用最新 **VCP-style multi-worker 加速方法** 整理成可直接放到 **GitHub Actions** 跑的模板。

它對應你現在正式任務的新結構：

- **先切 universe**（美股股票＋ETF）
- 開多個 **worker 並發**
- 每個 worker 各自做：
  - **Stage 1 流動性篩選**
  - **Stage 2 深度掃描**
- 最後再 **aggregate 合併輸出**：
  - **美股假突破每日簡報**
  - **美股破底翻每日簡報**
  - `us_patterns_combined.md`

---

## 目前內建的任務特性

- 簡報全文輸出為 **繁體中文**
- 開頭固定列出：
  - `數據來源`
  - `數據日期`
- `確認日` 格式固定為 **MM-DD**，**不顯示年份**
- 流動性門檻：**過去20天平均成交額 ≥ 2000萬美元**
- 每檔標的只保留最近一個有效確認日
- 簡報按 **確認日過去 20 個交易日平均成交額** 分成兩組：
  - `過去20日平均成交額：5000萬美元以上`
  - `過去20日平均成交額：2000萬-5000萬美元`
- 輸出分成兩段：
  1. **假突破做空前10名**
  2. **破底翻做多前10名**
- 破底翻定義：**向下突破後，只拉回到跌破日前一天的陰陽燭區間確認**；**不包含**突破趨勢線後再找回調的延伸條件
- 假突破定義：**向上假突破後，重新跌回原阻力區下方確認**；**不包含**跌破趨勢線後再等回抽的延伸條件
- 雙底／雙頂母結構有效性：兩腳之間**至少相隔 20 個交易日**；若兩腳之間**相隔 60 個交易日或以上**，分數會額外加分
- 雙底額外限制：兩個底點之間**不能再出現更低的谷底**，否則該雙底視為失效
- 雙頂額外限制：兩個頂點之間**不能再出現更高的峰頂**，否則該雙頂視為失效
- 簡報改為 **圖標美化 + 固定寬度 `text` code block 對齊**
- 表格固定只顯示：
  - `股票代碼 | 做空或做多 | 確認日`
- 末尾固定追加：
  - `風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險`

---

## 目錄結構

- `us_pattern_scan.py`：主掃描程序（含 stage1 / stage2 / full）
- `us_pattern_subset_report.py`：從基底掃描結果派生假突破 / 破底翻子報表
- `scripts/run_us_patterns_combined.sh`：本地一鍵跑完整合併簡報
- `scripts/aggregate_pattern_reports.py`：GitHub Actions aggregate 階段使用；把 stage1/stage2 產物聚合並生成最終報表
- `scripts/update_symbol_universe.py`：每月更新股票池快取與預先排除清單
- `scripts/post_to_discord.py`：把最終 Markdown 發到 Discord webhook
- `.github/workflows/us-fake-breakout-full-market.yml`：主掃描 workflow
- `.github/workflows/update-universe-cache.yml`：每月自動更新股票池 workflow
- `data/universe/`：本地股票池快取（`nasdaqlisted.txt`、`otherlisted.txt`、`us_symbols.csv`、`manifest.json`、`monthly_excluded_symbols.json/csv/txt`、`yahoo_bad_symbols.txt`）
- `output/`：每次執行的產物目錄（本地運行時生成）

---

## 本地運行

安裝依賴：

```bash
python -m pip install -r requirements.txt
```

### Smoke test（只掃 200 個）

```bash
HERMES_SCAN_MAX_SYMBOLS=200 bash scripts/run_us_patterns_combined.sh
```

### 全量運行

```bash
bash scripts/run_us_patterns_combined.sh
```

### 可調參數（新 multi-worker 架構）

```bash
HERMES_SCAN_UNIVERSE_SHARDS=18
HERMES_SCAN_WORKER_CONCURRENCY=6
HERMES_SCAN_STAGE2_SHARDS_PER_WORKER=1
HERMES_SCAN_STAGE1_PERIOD=20d
HERMES_SCAN_STAGE1_BATCH=120
HERMES_SCAN_STAGE2_BATCH=100
HERMES_SCAN_WORKER_STAGGER=0.5
```

含義：
- `UNIVERSE_SHARDS`：先把全市場切成多少份
- `WORKER_CONCURRENCY`：同時開多少個 worker
- `STAGE2_SHARDS_PER_WORKER`：每個 worker 內部再切多少個 stage2 shard
- `WORKER_STAGGER`：每個 worker 啟動之間相隔幾秒，避免瞬間打爆 Yahoo

---

## 股票池（月更）設計

模板會**優先使用本地股票池快取**：

- `data/universe/nasdaqlisted.txt`
- `data/universe/otherlisted.txt`
- `data/universe/us_symbols.csv`
- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`
- `data/universe/manifest.json`
- `data/universe/yahoo_bad_symbols.txt`
- `config/exclude_symbols.txt`

主掃描會先讀取 `us_symbols.csv`，再於**掃描前**先排除：
- 手動黑名單 `config/exclude_symbols.txt`
- 月更生成排除池 `monthly_excluded_symbols.*`

只有當本地快取或月更排除池缺失時，才會臨時回退到線上抓取 Nasdaq Trader 並重建。 

好處：
- 平時掃描更穩定
- 少一次股票池網路請求
- 結果更容易重現
- 可以把股票池更新與主掃描解耦，降低超時風險

### 每月預先排除池（掃描前先過濾）

月更腳本會預先把以下標的放進排除池，之後主掃描會**先剔除再掃描**：

- **過去 30 天平均成交額 < 1500 萬美元**
- **Yahoo 對不到 / 可能已退市 / 未上市 / 空 bars** 的代號

這些結果會寫入：

- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`

### Yahoo-friendly universe filter（更嚴格）

主掃描在載入本地股票池後，會再做一層更嚴格的 Yahoo-friendly 過濾，進一步排除：

- warrant / warrants
- right / rights
- unit / units
- preferred / preferred stock / trust preferred
- depositary / depository
- ETN / NextShares / notes / bonds
- `-V`、`-WI`、`-WS`、`-WD`、`-U`、`-R`、`-RT`、`-P` 等 Yahoo 常見高風險特殊後綴
- 少量已知常 timeout / 無數據 / quote not found 的 bad symbols

目的不是追求「股票池最大化」，而是優先提高：
- Yahoo 可下載成功率
- stage1 穩定性
- 定時任務總耗時的一致性

### 本地手動更新一次股票池

```bash
python scripts/update_symbol_universe.py
```

也支援分階段 matrix 版：

```bash
# 1) prepare
python scripts/update_symbol_universe.py --mode prepare --workspace-dir .tmp/universe_update --shard-count 4

# 2) 跑各 shard（可平行）
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 1
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 2
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 3
python scripts/update_symbol_universe.py --mode shard --workspace-dir .tmp/universe_update --shard-index 4

# 3) aggregate
python scripts/update_symbol_universe.py --mode aggregate --workspace-dir .tmp/universe_update
```

如只想在快取太舊時才重跑，可用：

```bash
python scripts/update_symbol_universe.py --skip-if-fresh-days 25
```

執行後會更新：
- `data/universe/nasdaqlisted.txt`
- `data/universe/otherlisted.txt`
- `data/universe/us_symbols.csv`
- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`
- `data/universe/manifest.json`

`data/universe/yahoo_bad_symbols.txt` 供你手動維護，不會被月更腳本覆蓋。
`config/exclude_symbols.txt` 供你手動加入永久不想掃的代號，也不會被月更腳本覆蓋。

---

## GitHub Actions 用法

### 1) 手動試跑
1. 把整個模板 push 到 GitHub 倉庫
2. 打開倉庫 `Actions`
3. 選擇 `us-fake-breakout-full-market`
4. 點 `Run workflow`
5. `run_mode=full` = 全量掃描
6. `run_mode=smoke_200` = 只掃 200 檔做 smoke test
7. 如需精確覆蓋，可手動填 `max_symbols`
8. workflow 會拆成：
   - `resolve`
   - `scan`（先切 universe、再開多 worker 並發；每個 worker 自己做 stage1+stage2；最後同 job 內 aggregate）

workflow 日誌會直接打印最終生效參數，例如：

```text
Resolved run_mode=full max_symbols=all stage1_period=20d stage1_batch=120 stage2_batch=100 universe_shards=18 worker_concurrency=6 stage2_shards_per_worker=1 worker_stagger=0.5
```

### 2) 定時執行
主掃描 workflow 預設排程：

```yaml
schedule:
  - cron: '0 0 * * 2-6'
```

即：**UTC 00:00，週二到週六**，對應 **香港時間（UTC+8）週二到週六早上 8:00**。

如要修改時間，改 `.github/workflows/us-fake-breakout-full-market.yml` 裡的 cron 即可。

---

## 每月自動更新股票池

模板已內建獨立 workflow：

- `.github/workflows/update-universe-cache.yml`

workflow 已改成三段式：

1. `prepare`
   - 抓 Nasdaq Trader 名單
   - 生成 `us_symbols.csv`
   - 切成 shard matrix
2. `update-shards`
   - 每個 shard 平行下載 / 計算月更排除池
3. `aggregate`
   - 合併 shard 結果
   - 寫回 `data/universe/`
   - commit + push

預設排程：

```yaml
schedule:
  - cron: '0 2 1 * *'
```

即：**每月 1 號 UTC 02:00** 自動更新一次股票池快取與預先排除池，並把 `data/universe/` 與 `config/` 的變更自動 commit 回倉庫。

手動執行 `Run workflow` 時可調：

- `force_refresh`：忽略 fresh cache，強制完整重跑
- `shard_count`：matrix shard 數量（預設 4）
- `max_parallel`：最大平行數（預設 4）

如果 `manifest.json` 與必要 cache 檔都存在，且距離上次月更少於 25 天，`prepare` 會直接輸出 `skipped_fresh_cache` 並跳過後續 shard/aggregate，避免每次手動重跑都再花一輪全市場月更時間。

這就是你要求的：
- **有每月自動更新的股票池**
- **先把 30 日平均成交額少於 1500 萬美元、以及 Yahoo 對不到 / 疑似退市未上市的股票排除掉**
- **之後主掃描優先讀取本地股票池，再先剔除排除池後才進入掃描**
- **月更 updater 也拆成平行 batch / matrix shard，降低單 job 超時風險**
- 與主掃描任務分開

---

## 產物

每次 aggregate 完成後，會得到：

- `pullback_scan.json`：基底掃描總結果
- `us_false_breakout.json`
- `us_false_breakout.md`
- `us_breakdown_reclaim.json`
- `us_breakdown_reclaim.md`
- `us_patterns_combined.md`：最終合併簡報
- `artifacts/`：stage1 / shard JSON 複本

GitHub Actions 會把 `output/final/` 上傳成 artifact。

---

## 自動發送到 Discord 頻道

如果你在 GitHub repo 的 Actions Secrets 裡設定：

- `DISCORD_WEBHOOK_URL`

那 aggregate 階段完成後，workflow 會自動把：

- `output/final/us_patterns_combined.md`

發到對應的 Discord 頻道。

注意：
- Discord webhook 只能發到**頻道**，不能發私信
- 單條訊息上限 2000 字，模板已做截斷保護

---

## 推薦上線順序

1. 先手動跑一次 `smoke_200`
2. 看 artifact 裡是否有：
   - `us_patterns_combined.md`
   - `us_false_breakout.md`
   - `us_breakdown_reclaim.md`
3. 看輸出格式是否符合你的實際簡報需求
4. 確認 `data/universe/` 已有快取
5. 再切到全量定時跑
