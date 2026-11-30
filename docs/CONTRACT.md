# us-all-scanner 整合契約（所有模組都必須遵守）

## 0. 目標
四個獨立倉（fake-breakout / pullback / VCP / head-shoulder）整合成一個倉庫：
一份共用抓數層 → 四個偵測器模組 → combine 正規化成統一結果 + K線檔案 → web 看板（GitHub Pages）。

## 1. repo 結構
```
us-all-scanner/
├── .github/workflows/scan.yml      # 唯一 workflow（workflow_dispatch，用戶自己用 API 觸發）
├── core/
│   ├── hermes_core.py              # 共用抓數/股票池/流動性/切片/復權層（已寫好，勿改動函數簽名）
│   └── __init__.py
├── scanners/                       # 四個偵測器模組（port 各自倉的判定邏輯）
│   ├── fake_breakout.py            # ← us-fake-breakout-scanner 的 us_pattern_scan.py
│   ├── pullback.py                 # ← US-pullback-scanner 的 retest_scan.py(+shelf/line 工具库)
│   ├── vcp.py                      # ← VCP-Scanner 的 us_vcp_scan.py
│   └── head_shoulder.py            # ← head-shoulder 的 us_pattern_scan.py
├── config/
│   ├── scan_config.yaml            # 各掃描器開關/週期/復權口徑/流動性門檻
│   ├── vcp_params.yaml             # 原 VCP 參數檔（照抄）
│   └── exclude_symbols.txt
├── data/universe_a/                # ← ogtyik/data-share 的股票池（FB、VCP 用）
├── data/universe_b/                # ← cybergpxsee/data-share 的股票池（pullback、HS 用）
├── scanner_worker.py               # 單 shard worker 入口（已寫好）
├── combine.py                      # 合併+榜單+圖標記校驗+K線輸出（已寫好）
├── scripts/run_all.sh              # CI 入口：18 片 × 6 併發 bash worker + combine
├── web/
│   ├── index.html                  # 看板（單檔、vanilla JS）
│   └── assets/echarts.min.js       # 本地 vendored（不用 CDN）
├── site/                           # combine 產出（Pages 發佈目錄）= web/* + site/data/*
│   └── data/results.json, site/data/klines/<SYM>.json
└── requirements.txt
```

## 2. 資料層口徑（已定案）
- **抓數一律 `auto_adjust=False` 一次抓 `2y` 日線**，core 內用 `AdjClose/Close` 倍率本地換算前復權序列（等價 yfinance auto_adjust=True 的算法）。
- **統一預設前復權**（修復原 FB/VCP/HS 不復權的缺陷）；`config/scan_config.yaml` 的 `adjust:` 可設 `raw` 或按掃描器覆蓋，便於回退對照。
- 各掃描器在自己的 period 切片上跑：fb/hs=8mo、vcp=10mo、pullback=24mo（沿用原深度）。
- 流動性門檻沿用原邏輯：`trailing_avg_dollar_volume(20d) >= 20,000,000`（core 統一算，取代 stage1 二次抓數；stage1 period 差異不再需要）。
- 股票池：worker 依 `scan_config.yaml` 給每個掃描器選自己的池（universe_a 或 universe_b）+ 月更排除 + `exclude_symbols.txt`。
- **不使用 `signal.SIGALRM`**（Windows 本機也要能跑）；抓數超時靠 yfinance timeout + 重試。

## 3. 偵測器模組契約（scanners/*.py 由 port 代理實作）
每個模組必須暴露：

```python
SCANNER = "fake_breakout" | "pullback" | "vcp" | "head_shoulder"
DEFAULT_PERIOD = "8mo" | "24mo" | "10mo" | "8mo"

def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict) -> list[Hit]:
    """df = 已按該掃描器 period 切片、已按口徑復權的 OHLCV(DataFrame, 索引為交易日 DatetimeIndex,
    欄 Open High Low Close Volume[AdjClose 可能也在，偵測器不得使用 AdjClose]）。
    回傳該股全部命中（做多/做空都要，不得互相去重吃掉）。"""

def get_list_filters() -> dict:
    """榜單準入門檻（沿用原倉），無則回 {}。combine 會套用。"""
```

- 判定邏輯必須逐行忠實移植原倉（含全部常數與打分），**只準改**：import 來源、去重鍵修復、新增標記輸出。
- 原 FB/HS 的「按 symbol 單鍵去重」缺陷必須修掉：去重鍵 = `(symbol, direction, pattern)`（同股多空兩條都要留）。
- 每條 Hit 的結構：

```python
{
  "symbol": "EBAY",
  "scanner": "fake_breakout",
  "pattern": "假突破确认",          # 沿用原 pattern 字串
  "direction": "做空",             # 一律 '做多'/'做空'（VCP 全設 '做多'）
  "score": 93.5,
  "event_date": "2026-10-12",      # 可 null
  "confirm_date": "2026-11-27",
  "trigger_date": "2026-11-27",    # 回踩/觸發日（VCP 用 breakout_date 或 last_pullback_date）
  "pullback_date": "2026-11-27",
  "price": 113.33,                 # 最新參考價（close）
  "levels": {                      # 數值水平（供表格與快速線）
    "zone_low": ..., "zone_high": ..., "fib618": ...,
    "stop": ..., "targets": [{"price": ..., "label": "目標1"}],
    "support": [{"price": ..., "label": "籌碼中軸"}], "resistance": [...]
  },
  "marks": [...],                  # 見 §4，圖上標記，必要
  "band": "50m_plus" | "20m_to_50m",
  "avg_20d_dollar_volume": 500809185.14,
  "detail": { ... }                # 原掃描器全部欄位原樣保留（含 logic、risk_flags、recent_windows 等）
}
```

## 4. 標記 marks 規格（web 繪圖協定）
每個 mark 是 dict，公共欄位：`type`、可選 `label`、`color` ∈
`support | resist | fib | stop | target | structure | trigger | note`（web 端映射顏色）。
日期一律 `"YYYY-MM-DD"` 字串；價格一律 float；`d2` 省略 = 畫到今天。

```jsonc
{"type":"hline","p":113.63,"d1":"2026-10-12","d2":null,"label":"原阻力下沿","color":"resist","dash":false}
{"type":"rect","d1":"2026-05-19","d2":"2026-10-13","p1":11.97,"p2":12.29,"label":"雙底區","color":"structure"}
{"type":"point","d":"2026-10-12","p":116.2,"label":"假突破","color":"trigger","shape":"x"}      // shape: x|dot|buy|sell
{"type":"path","pts":[["2026-08-06",216.1],["2026-09-14",184.0],["2026-11-03",215.8]],"label":"頸線","color":"structure"}
{"type":"vline","d":"2026-11-25","label":"回調日","color":"note"}
```

各掃描器起碼要輸出的標記（缺的資料要從偵測器內部 idx/date 補出來）：
- **fake_breakout**：雙頂(或雙底)兩腳 `point` + 連線 `path`、突破區間 `rect`、收復/跌回水準 `hline`、`fib618` hline、確認日 vline。
- **pullback**：`bottom_left/bottom_right` 兩腳+價位、破底日/翻回日/破線日 vline、`zone_low/zone_high` hline、fib618、chip 三線、flat 箱體 rect、stage_top、stop/target hline、trigger point。
- **vcp**：每次收縮 `rect`（起訖日 + 高/低價 + 深度% label）、pivot 水準 hline + pivot 日 vline、突破日 vline、tight range 區間 rect。杯柄：左右杯沿、杯底、柄起訖+柄低點。
- **head_shoulder**：兩頂/兩底+中間谷(峰) 三點 `path`（頸線）+ 三點 `point`、破底翻日、回調日、fib50/fib618、chip 區 rect、**stop_price/target_1/target_2 必須補進 JSON 與 marks**（原代碼已算但未輸出）。

## 5. combine.py 職責（已寫好，port 代理不用動）
讀 `output/<STAMP>/shards/worker_*.json` →
1. 併攏、套 `get_list_filters()`、去重鍵 `(scanner,symbol,direction,pattern,pullback_date)`；
2. 加 `id`、名次 `rank`（每個 scanner 內按 (signal_date, score) 倒序）、`days_since`；
3. 寫 `site/data/results.json`（meta + hits）與 `site/data/klines/<SYM>.json`（收中命中股票的 2y 前復權 OHLCV+MA200+量能，緊湊陣列）；
4. 產生 `reports/*.md` 精簡榜單（Discord 用）與 `site/data/summary.json`。

## 6. 驗證方式（port 代理必做，本機無 Yahoo 權）
用原 artifact 的 pkl 當測試資料（與原 run 完全相同的 frame）：
- pullback：`..\extracted\pullback-scan-46071260779\20261127T213542Z\artifacts\worker_01\shard_01_data.pkl`（前復權 2y）對照同目錄 `shard_01.json` 的 results。
- vcp：`..\extracted\us-vcp-cup-handle-scan-46072410834\worker_01\shard_01_data.pkl`（不復權 10mo）對照同目錄 `result.json`/`final_output.json`。
- fb/hs（無 pkl）：用 VCP 的 pkl frame（不復權，210+ 根）分別 import **原倉的偵測函數** 與 port 後函數，同一 frame 跑，斷言命中列表逐欄一致（price/date/score），並標記 marks 內部自洽（點座標落 frame 高低區間內）。
- 驗證腳本寫到 `tests/verify_<scanner>.py`，可重跑。

## 7. requirements（CI 釘版）
yfinance==0.2.65 / pandas>=2.2,<3.0 / numpy>=1.26,<2.3 / pyyaml>=6.0 / openpyxl>=3.1,<4.0
（openai/mplfinance/matplotlib 不再需要：nvidia 視覺分析與 shelf 圖表不進新流程）
