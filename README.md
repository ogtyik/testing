# hk-fake-breakout-full-market-github-template

這是你目前的 **港股假突破 / 破底翻** 掃描模板 GitHub Actions 版，現在已改成更像 **US pullback buy** 的單 job 多 worker 架構：

- **每月自動更新股票池**
- **每月自動更新小流動性排除池**
  - 規則：**過去 30 個交易日平均成交額 < 1500 萬港元**
- **自動把 Yahoo 對不到 / 疑似已下市代號** 加入排除池
- **掃描前先排除**
  - `config/exclude_symbols.txt`
  - `data/universe/monthly_excluded_symbols.json`
- GitHub Actions 已開 **`cache: 'pip'`** 提速
- GitHub Actions 主掃描已改成 **單 job + 本地 multi-worker 並行**
- 預設改成 **4 shards / 4 workers / 每 worker 1 個 stage2 shard**
- 每個 worker 會 **自己從頭做到尾**：
  - 自己那份股票池
  - 自己做 Stage1 流動性預篩
  - 自己做 Stage2 深掃
  - 自己輸出 shard JSON / stderr / worker 結果
- 最後由**同一個 job 本地合併**成最終簡報
- 簡報維持 **圖標美化 + 固定寬度對齊** 版本

---

## 目前的流動性規則

### 1) 每月自動排除池
掃描前先排除：

- **過去 30 個交易日平均成交額 < 1500 萬港元**
- **Yahoo Finance 對不到 / 疑似已下市 / 空資料**

### 2) 正式掃描 Stage1 入圍門檻
目前已改為：

- **過去 20 個交易日平均成交額 ≥ 2000 萬港元**

這是 Stage1 預篩門檻，用來決定哪些股票值得進入後續深度掃描。

### 3) 簡報分組顯示
最終簡報改為按 **收復日過去 20 日平均成交額** 分兩組展示：

- `5000萬港元以上`
- `2000萬 - 5000萬港元`

也就是說：
- **Stage1 入圍門檻** 用 20 日 / 2000 萬
- **最終簡報分組** 也改成 20 日 / 2000萬-5000萬 / 5000萬+

---

## 簡報格式

- 全文輸出為 **繁體中文**
- 開頭固定列出：
  - `數據來源`
  - `數據日期`
- `收復日` 顯示為 **MM-DD**
- 使用 emoji / 圖標區分段落
- 表格改為 **固定寬度對齊**，並包在 ```text``` 區塊內，方便 Discord / 手機查看
- 最終合併簡報統一只保留 1 個主標題：`港股假突破和破底翻每日簡報`
- 報告分成兩段：
  1. `破底翻做多前10名`（綠色）
  2. `假突破做空前10名`（紅色）
- 雙底／雙頂母結構有效性：兩腳之間**至少相隔 20 個交易日**；若兩腳之間**相隔 60 個交易日或以上**，分數會額外加分
- 雙底額外限制：兩個底點之間**不能再出現更低的谷底**，否則該雙底視為失效
- 雙頂額外限制：兩個頂點之間**不能再出現更高的峰頂**，否則該雙頂視為失效
- 末尾固定帶：
  - `⚠️ 風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險`

---

## 股票池與排除池

模板優先使用本地快取：

- `data/universe/hk_symbols.csv`
- `data/universe/hkex_ListOfSecurities.xlsx`
- `data/universe/manifest.json`
- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`

### 掃描前排除規則

主掃描在載入股票池後，會先套用兩層排除：

1. `config/exclude_symbols.txt`
   - 手動黑名單
   - 可寫 `0001` 或 `0001.HK`

2. `data/universe/monthly_excluded_symbols.json`
   - 每月自動更新的小流動性 / 失效代號排除池

### 每月自動排除池規則

每月更新時，會把以下代號加入排除池：

- **過去 30 個交易日平均成交額 < 1500 萬港元**
- **Yahoo Finance 對不到、疑似已下市、或資料為空**

### 本地手動更新一次股票池與排除池

```bash
python scripts/update_symbol_universe.py
```

---

## 目錄結構

- `hk_pattern_scan.py`：主掃描程序（支援 `stage1 / stage2 / full`）
- `hk_pattern_subset_report.py`：從基底掃描結果派生假突破 / 破底翻子報表
- `scripts/aggregate_pattern_reports.py`：把 worker 產物合併成最終報表
- `scripts/run_hk_patterns_combined.sh`：本地 / GitHub Actions 共用的 multi-worker 一鍵腳本
- `scripts/update_symbol_universe.py`：每月更新股票池與排除池
- `scripts/render_report.py`：本地 full 模式輸出的 Markdown 渲染器
- `scripts/post_to_discord.py`：把最終 Markdown 發到 Discord webhook
- `config/exclude_symbols.txt`：手動黑名單
- `.github/workflows/hk-fake-breakout-full-market.yml`：主掃描 workflow
- `.github/workflows/update-universe-cache.yml`：每月更新股票池與排除池 workflow
- `data/universe/`：股票池與每月排除池快取
- `output/`：本地執行時的輸出目錄

---

## 本地運行

安裝依賴：

```bash
python -m pip install -r requirements.txt
```

### Smoke test

```bash
HERMES_SCAN_MAX_SYMBOLS=200 bash scripts/run_hk_patterns_combined.sh
```

### 全量運行

```bash
bash scripts/run_hk_patterns_combined.sh
```

### 本地 multi-worker 預設參數

```bash
HERMES_SCAN_UNIVERSE_SHARDS=4
HERMES_SCAN_WORKER_CONCURRENCY=4
HERMES_SCAN_STAGE2_SHARDS_PER_WORKER=1
HERMES_SCAN_STAGE1_PERIOD=1mo
HERMES_SCAN_STAGE1_BATCH=120
HERMES_SCAN_STAGE2_BATCH=100
HERMES_SCAN_WORKER_STAGGER=0.5
```

說明：
- `HERMES_SCAN_STAGE1_PERIOD=1mo`：配合 **20 日平均成交額** 的 Stage1 預篩
- `HERMES_SCAN_UNIVERSE_SHARDS=4`：先把股票池切成 4 份
- `HERMES_SCAN_WORKER_CONCURRENCY=4`：同時開 4 個 worker
- `HERMES_SCAN_STAGE2_SHARDS_PER_WORKER=1`：每個 worker 完成自己的 Stage1 後，再做 1 份 Stage2 深掃
- `HERMES_SCAN_WORKER_STAGGER=0.5`：每個 worker 啟動錯開 0.5 秒，降低同時打 Yahoo 的尖峰

---

## GitHub Actions 用法

### 主掃描 workflow

打開：

- `Actions` → **`hk-fake-breakout-full-market`**

可手動填入：

- `run_mode`
- `max_symbols`
- `stage1_period`
- `stage1_batch`
- `stage2_batch`
- `universe_shards`
- `worker_concurrency`
- `stage2_shards_per_worker`
- `worker_stagger`

預設值：

- `stage1_period`: `1mo`
- `stage1_batch`: `120`
- `stage2_batch`: `100`
- `universe_shards`: `4`
- `worker_concurrency`: `4`
- `stage2_shards_per_worker`: `1`
- `worker_stagger`: `0.5`

### GitHub Actions 主掃描結構

現在主掃描 workflow 已改為：

1. **單一 `scan` job 啟動**
   - 解析 `run_mode / max_symbols / worker` 參數
2. **本地切 shard**
   - 先把全港股股票池切成 `universe_shards` 份
3. **4 個 worker 各自從頭做到尾**
   - 各自做自己那份股票池的 Stage1 流動性預篩
   - 再各自做 Stage2 深掃
   - 各自產出 worker JSON / stderr / shard JSON
4. **同一個 job 本地合併**
   - 生成：
     - `hk_false_breakout.md`
     - `hk_breakdown_reclaim.md`
     - `hk_patterns_combined.md`

這個版本的重點不是把工作拆給多台 GitHub runner，
而是像 **US pullback buy** 那樣，改成：

- **1 台 runner**
- **裡面開 4 個本地 worker 並行**

因此會比多 job / 多 runner / artifact 串接版本更直接，也更不容易卡在：

- hosted runner 排隊
- aggregate 另開 job 再排隊
- artifact 下載 / 合併路徑錯配

如果之後你想再追速度，可手動調高：

- `universe_shards`: `6` 或 `8`
- `worker_concurrency`: `4` 或 `6`
- `stage2_shards_per_worker`: `1` 或 `2`

但 GitHub 免費 hosted runner 下，建議先用現在這組 `4 / 4 / 1`。

### 每月更新股票池與排除池 workflow

要跑這個 workflow：

- **`update-universe-cache-hk`**

它會：

- 更新港股股票池
- 自動篩出 **過去 30 日平均成交額 < 1500 萬港元** 的小流動性股票
- 把 **Yahoo 對不到 / 疑似已下市** 的代號加入排除池
- 更新 `data/universe/` 內容

預設排程：

```yaml
schedule:
  - cron: '0 2 1 * *'
```

即：**每月 1 號 UTC 02:00** 自動更新一次。

### 排除池檔案在哪裡看

更新完成後可直接看：

- `data/universe/monthly_excluded_symbols.json`
- `data/universe/monthly_excluded_symbols.csv`
- `data/universe/monthly_excluded_symbols.txt`

其中：
- `.json`：最完整，含原因與數值
- `.csv`：最方便表格查看
- `.txt`：純代號名單

---

## 產物

每次單 job multi-worker 掃描完成後，會得到：

- `hk_pattern_scan.json`
- `hk_false_breakout.json`
- `hk_false_breakout.md`
- `hk_breakdown_reclaim.json`
- `hk_breakdown_reclaim.md`
- `hk_patterns_combined.md`
- `artifacts/`：各 worker 的 stage1 / shard / stderr / result 複本
- `combined_inputs/`：本地合併後的 stage1 與 shard 輸入

GitHub Actions 會把整個 `output/` 上傳成 artifact。

---

## 自動發送到 Discord 頻道

如果你在 GitHub repo 的 Actions Secrets 裡設定：

- `DISCORD_WEBHOOK_URL`

scan job 完成後，workflow 會自動把：

- `output/.../final/hk_patterns_combined.md`

發到對應的 Discord 頻道。

注意：
- Discord webhook 只能發到 **頻道**，不能發私信
- 單條訊息上限 2000 字，模板已做截斷保護

---

## 推薦上線順序

1. 先手動跑一次 `smoke_200`
2. 確認 4 個 worker 都有正常產出
3. 看 artifact 裡是否有：
   - `hk_patterns_combined.md`
   - `hk_false_breakout.md`
   - `hk_breakdown_reclaim.md`
   - `artifacts/worker_01` 至 `worker_04`
4. 再切到全量執行
