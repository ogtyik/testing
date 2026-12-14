# us-all-scanner 整合契約（所有模組都必須遵守）

> 2026-12-14 更新：引擎由四增到**六**（加入 momentum、bottom_base），引擎清單改由
> `core/registry.py` 單一真源；新增共振／衝突、`score_pct`、`dedup_key`、`meta.scanner_order`、
> 信號台账（`scripts/ledger.py`）、出樣本回測（`tools/walkforward.py`）、覆蓋率閘
> （`scripts/coverage_check.py`）。舊產物仍可讀（前端有 fallback），但新產物必須遵守本文件。

## 0. 目標
原本四個獨立倉（fake-breakout / pullback / VCP / head-shoulder）整合成一個倉庫，
再加兩個自建引擎：日線動量回調買點（momentum）、底部橫盤／歷史低點 base（bottom_base）。
一份共用抓數層 → 六個偵測器模組 → combine 正規化成統一結果 + K線檔案 → web 看板（GitHub Pages）。
另有一條不進看板的側線：信號台账（前瞻戰績）與出樣本回測。

## 1. repo 結構
```
us-all-scanner/
├── .github/workflows/scan.yml      # 唯一 workflow（workflow_dispatch，用戶自己用 API 觸發）
├── core/
│   ├── hermes_core.py              # 共用抓數/股票池/流動性/切片/復權層（勿改動函數簽名）
│   ├── registry.py                 # 六引擎唯一登記表（name/module/label/period/pool）
│   └── momentum_lib.py             # 動量/波段/相對強度共用函式
├── scanners/                       # 六個偵測器模組
│   ├── fake_breakout.py            # ← us-fake-breakout-scanner 的 us_pattern_scan.py
│   ├── pullback.py                 # ← US-pullback-scanner 的 retest_scan.py(+shelf/line 工具库)
│   ├── vcp.py                      # ← VCP-Scanner 的 us_vcp_scan.py
│   ├── head_shoulder.py            # ← head-shoulder 的 us_pattern_scan.py
│   ├── momentum.py                 # 自建（2026-12-02）
│   └── bottom_base.py              # 自建（2026-12-05）
├── config/
│   ├── scan_config.yaml            # 開關/週期/復權口徑/流動性/共振/覆蓋率/黑名單/台账
│   ├── vcp_params.yaml             # 原 VCP 參數檔
│   └── exclude_symbols.txt
├── data/universe_a/                # ← ogtyik/data-share 的股票池（唯一真源，六引擎共用）
├── data/universe_b/                # 【已停用】原 cybergpxsee/data-share 池，2026-12-14 起不再拉取/使用
├── data/ledger/                    # 台账（signals.jsonl / outcomes.json / klines / report.md）
├── scanner_worker.py               # 單 shard worker 入口
├── combine.py                      # 合併+榜單+圖標記校驗+K線輸出
├── scripts/
│   ├── run_all.sh                  # CI 入口：N 片 × 併發 worker（timeout + rc）+ combine + 覆蓋率 + 台账
│   ├── make_shards.py              # 分片（--max-symbols 為全域截斷）
│   ├── list_scanners.py            # 印出 config 啟用的引擎
│   ├── coverage_check.py           # 覆蓋率硬閘
│   ├── auto_blacklist.py           # 退市黑名單（兩輪確認＋比例熔斷）
│   ├── ledger.py                   # 信號台账 update/report
│   └── post_to_discord.py
├── tools/walkforward.py            # 出樣本回測
├── web/
│   ├── index.html                  # 看板（單檔、vanilla JS；引擎順序讀 meta）
│   └── assets/echarts.min.js       # 本地 vendored（不用 CDN）
├── site/                           # combine 產出（Pages 發佈目錄）= web/* + site/data/*
└── requirements.txt
```

## 2. 資料層口徑（已定案）
- **抓數一律 `auto_adjust=False` 一次抓 `max(各引擎 period)` 的日線**（目前是 bottom_base 的 5y），
  core 內用 `AdjClose/Close` 倍率本地換算前復權序列（等價 yfinance auto_adjust=True 的算法）。
- **下載深度 ≠ 輸出深度**：各引擎在自己的 period 切片上跑（fb 8mo／hs 8mo／vcp 1y／pullback 24mo／
  momentum 2y／bottom_base 5y）；寫給前端的 `data/klines/*` 只保留 `config.kline_period`（預設 `2y`）。
- 流動性門檻沿用原邏輯：`trailing_avg_dollar_volume(20d) >= 20,000,000`（core 統一算）。
- 股票池：**單一真源** `data/universe_a`（上游 `ogtyik/data-share`），六引擎共用；worker 仍支援
  `universe_a` / `universe_a+universe_b` 寫法（相容舊 config），但 `universe_b` 自 2026-12-14 起不再更新。
  CI 落池後會斷言 `us_symbols.csv` 行數在 300–3000，且 `manifest.json` 必須存在，否則 `::error::` 退出
  （防上游目錄變更導致靜默用回舊快照）。
- **不使用 `signal.SIGALRM`**（Windows 本機也要能跑）；抓數超時靠 yfinance timeout + 重試，
  CI 端每片另有 `timeout`。
- 抓數失敗的分類：單檔明確 `Missing` → `empty`；**整批（>1 檔）全空 → 記 `error`**（限流特徵）。
  `error` 不得進黑名單。

## 3. 偵測器模組契約
每個模組必須暴露：

```python
SCANNER = "fake_breakout" | "pullback" | "vcp" | "head_shoulder" | "momentum" | "bottom_base"
DEFAULT_PERIOD = "8mo" | "24mo" | "1y" | "8mo" | "2y" | "5y"

def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict) -> list[Hit]:
    """df = 已按該掃描器 period 切片、已按口徑復權的 OHLCV(DataFrame, 索引為交易日 DatetimeIndex,
    欄 Open High Low Close Volume[AdjClose 可能也在，偵測器不得使用 AdjClose]）。
    回傳該股全部命中（做多/做空都要，不得互相去重吃掉）。"""

def get_list_filters() -> dict:
    """榜單準入門檻（沿用原倉），無則回 {}。combine 會套用。"""
```

- 前四個引擎的判定邏輯必須忠實移植原倉（含常數與打分），只準改：import 來源、去重鍵、標記輸出。
- 後兩個引擎（momentum／bottom_base）的參數一律放 `config/scan_config.yaml`，不得寫死在碼內。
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
  "trigger_date": "2026-11-27",    # 回踩/觸發日
  "pullback_date": "2026-11-27",   # 回踩日；bottom_base 這裡放 base 起點
  "dedup_key": "bb:2025-03-14:2026-11-27",  # 可選；同引擎同股多條時的穩定去重鍵
  "price": 113.33,                 # 最新參考價（close）
  "levels": { ... },
  "marks": [...],                  # 見 §4，圖上標記，必要
  "band": "50m_plus" | "20m_to_50m",
  "avg_20d_dollar_volume": 500809185.14,
  "detail": { ... }                # 原掃描器全部欄位原樣保留
}
```

- **`dedup_key` 規則**：引擎自己給（momentum＝`mom:{波段序}:{回調低點日}`、
  bottom_base＝`bb:{base起點}:{信號日}`）；沒給的引擎由 combine 落回
  `dedup_key or pullback_date or event_date`。同一 `(scanner, symbol, direction, pattern, 去重鍵)` 只留分數最高那條。
- `detail` 裡**不要**重複放 `h.momentum`（combine 已提升到頂層），避免 results.json 雙倍膨脹。

## 4. 標記 marks 規格（web 繪圖協定）
每個 mark 是 dict，公共欄位：`type`、可選 `label`、`color` ∈
`support | resist | fib | stop | target | structure | trigger | note`（**只有這八個**，其他值會落回預設色）。
日期一律 `"YYYY-MM-DD"` 字串；價格一律 float；`d2` 省略 = 畫到今天。

```jsonc
{"type":"hline","p":113.63,"d1":"2026-10-12","d2":null,"label":"原阻力下沿","color":"resist","dash":false}
{"type":"rect","d1":"2026-05-19","d2":"2026-10-13","p1":11.97,"p2":12.29,"label":"雙底區","color":"structure"}
{"type":"point","d":"2026-10-12","p":116.2,"label":"假突破","color":"trigger","shape":"x"}      // shape: x|dot|buy|sell
{"type":"path","pts":[["2026-08-06",216.1],["2026-09-14",184.0],["2026-11-03",215.8]],"label":"頸線","color":"structure"}
{"type":"vline","d":"2026-11-25","label":"回調日","color":"note"}
```

各掃描器起碼要輸出的標記：
- **fake_breakout**：雙頂(或雙底)兩腳 `point` + 連線 `path`、突破區間 `rect`、收復/跌回水準 `hline`、`fib618` hline、確認日 vline。
- **pullback**：兩腳+價位、破底日/翻回日/破線日 vline、`zone_low/zone_high` hline、fib618、chip 三線、flat 箱體 rect、stage_top、stop/target hline、trigger point。
- **vcp**：每次收縮 `rect`（起訖日 + 高/低價 + 深度% label）、pivot hline + pivot 日 vline、突破日 vline、tight range rect。
- **head_shoulder**：兩頂/兩底+中間谷(峰) 三點 `path`（頸線）+ 三點 `point`、破底翻日、回調日、fib50/fib618、chip 區 rect、stop_price/target_1/target_2。
- **momentum**：上漲腿 `path`、回調 `rect`、fib618 hline、`trigger_level` hline（用回調高點，不是 `max(pb_high,price)`）、stop/target hline、回調低點 point。
- **bottom_base**：base 區間 `rect`、中軸／上下緣 hline、破底翻日 vline、止損 `stop`。

## 5. combine.py 職責
讀 `output/<STAMP>/shards/worker_*.json` →

1. 併攏、套 `get_list_filters()`、去重鍵 `(scanner, symbol, direction, pattern, dedup_key or pullback_date or event_date)`；
2. 加 `id`、`rank`（每引擎內按 `(signal_date, score)` 倒序）、`score_pct`（同引擎榜內百分位）、`days_since`；
3. **as-of**：取所有 worker `last_dates` 的眾數（`meta.as_of_basis="mode"`，缺 `last_dates` 時落回
   `kline_max`／`today_fallback`），並算 `meta.stale_days`；
4. **共振／衝突**：`annotate_confluence()` 逐筆寫 `confluence_count`（含自己，最小 1）、
   `confluence_engines`、`detail.confluence`；反向同窗則寫 `conflict`、`conflict_engines`、`detail.conflict`；
5. 寫 `site/data/results.json`（meta + hits）與 `site/data/klines/<SYM>.json`（只收命中股票、
   長度 = `kline_period`、前復權 OHLCV+MA200+量能，緊湊陣列）；
6. 產生 `reports/*.md` 精簡榜單（含「共振」欄）與 `site/data/summary.json`。

`results.json` 的 `meta` 必含：`generated_at_utc`、`as_of_trade_date`、`as_of_basis`、`stale_days`、
`period`（下載深度）、`kline_period`、`downloaded_symbols`、`expected_symbols`、`coverage`、
`scanner_order`（六個名字，固定順序）、`scanner_labels`、`counts`（每引擎 raw/ranked）、
`confluence_hits`、`conflict_hits`、`confluence_window_days`。
**前端只信任 `meta.scanner_order`／`meta.scanner_labels`**；缺 meta 的舊產物用內建 fallback。

## 6. 台账與回測（不進看板）

- `scripts/ledger.py update --site site --ledger data/ledger`：把新信號 append 進
  `data/ledger/signals.jsonl`，重算 `outcomes.json`（基準＝信號日收盤、方向調整、r5/r10/r20、MFE/MAE、
  逐根止損/目標先觸、`open|matured`），並把 K 線快取累積到 `data/ledger/klines/`。
  `report.md` 必須含 `by_confluence`（1／2／3+）與 `by_score_pct`（<50／50–75／75–90／90–100）兩張表，
  否則無法回答「高分／多共振是否真的比較準」。
- `tools/walkforward.py`：逐 as-of 重跑 production `scan_symbol`，只收 `signal_date == asof`；
  進場＝次日開盤、出場＝horizon 後收盤、扣 `--cost-bps`；`--holdout-from` 切 in/out-of-sample；
  報表首行必須印倖存者偏差／復權／停牌 caveat。

## 7. 驗證方式（本機無 Yahoo 權）
- 前四引擎的 legacy fidelity 用原 artifact 的 pkl（`tests/verify_fake_breakout.py` 等四個），
  逐欄比對 port 前後命中與數值。
- 新邏輯必須有離線自測，且**進 CI**：
  `tests/verify_momentum.py`、`tests/verify_bottom_base.py`、`tests/verify_ledger.py`、
  `tests/verify_walkforward.py`、`tests/verify_combine.py`、`tools/check_workflow.py`。
- 看板回歸：`python tests/make_fake_site.py` → `python -m http.server 8765 --directory site` →
  `cd tests/harness && node smoke.js`（假數據）／`node smoke2.js`（真數據）。
- 端到端（不碰網路）：合成 pkl → `scanner_worker.py --offline-pkl` → `combine.py` → `ledger.py update`。

## 8. requirements（CI 釘版）
yfinance==0.2.65 / pandas>=2.2,<3.0 / numpy>=1.26,<2.3 / pyyaml>=6.0 / openpyxl>=3.1,<4.0
（openai/mplfinance/matplotlib 不再需要：nvidia 視覺分析與 shelf 圖表不進新流程）
