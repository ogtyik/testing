# hk-all-scanner — 港股形態掃描五合一 + 互動 HTML 看板

把原本分開跑的 **港股** 掃描器（`hk-fake-break-out-scanner`、`hk-pullback-buy`）
整合成一支流水線，做成跟 **美股版 `us-all-scanner` 一樣的產品形態**：
一次抓數 → 五個形態引擎 → 統一 JSON → 可在瀏覽器開啟的互動看板（含日線 K 線 + 形態標記）。

美股版有的 **VCP／杯柄** 與 **動量回調買點** 兩個引擎，港版一併補上；
美股版有的 **雙頂雙底回調**（head_shoulder）也一併納入。
假突破與回調（pullback）則直接採用美股版到 2026-12-04 為止的 production 規則，
也就是把美股版这几年調出來的「精華」吸收進港版，而不是照抄港股舊倉的寬口徑。

| 引擎 | 來源 | 形態 | 港版狀態 |
|---|---|---|---|
| `scanners/fake_breakout.py` | 美股版（2026-12-04 production） | 假突破確認（做空）／破底翻確認（做多） | 取代港版舊倉 |
| `scanners/pullback.py` | 美股版 | 破底翻回踩提醒（做多）／假突破回抽提醒（做空） | 取代港版舊倉 |
| `scanners/vcp.py` | 美股版 | VCP 波動收縮／杯柄（含收縮次數、每段深度、盤整區、口袋樞紐） | **港版新增** |
| `scanners/head_shoulder.py` | 美股版 | 雙頂→右側回調買點／雙底→右肩回調賣點（含 0.618 直出信號） | **港版新增** |
| `scanners/momentum.py` | 美股版（2026-12-02 併入） | 動量回調買點（站上長天期線、≤第2波段、回撤 0.236–0.618、縮量） | **港版新增（改成 SMA250 + 盈富 2800 基準）** |

---

## 0. 2026-12-26：K 線快取新鮮度改「交易日口徑」＋發布前硬閘（修「看板日期卡住」）

美股版 2026-12-25 那輪出過一次事故：CI 跑完了、頁面也發了，但 `as_of_trade_date` 停在
**12-21**（落後市場 3 個交易日），18 片 worker 日誌全是「命中 80／過期 0」——零請求。
根因是快取新鮮度只看「最後一根 bar 距今幾個**日曆天**」（`freshness_days: 4`，原意容週末＋假日）：
12-25 聖誕休市，12-21 距 12-25 剛好 4 天 → 判新鮮 → 12-22/23/24 三個真實交易日的缺口全被忽略。

**港版是同一份邏輯**：`core/hermes_core.py::_cache_is_fresh()` 也是 `(today − last).days <= 4`，
`config` 也是 `kline_cache.freshness_days: 4`，CI 也用 `actions/cache` 的 `hk-klines-*` 帶快取。
所以港股一樣會踩，只是港版只有 ~560 檔、觸發頻率低，還沒炸給你看。

改法（三層，全部以基準 2800.HK 的最後一根為市場真值）：

1. **新鮮度用交易日數**：`_cache_is_fresh(..., ref_dates=..., max_missing_sessions=...)`，
   有基準時數「基準有、這檔沒有」的根數，超標就整檔重抓（港版是重抓 count 根，不是增量）；
   拿不到基準才退回日曆天，再退回 mtime（本機調參）。
2. **worker 餵入基準並把狀態印出來**：`scanner_worker.py` 用 `bench.index` 生成 `ref_dates`，
   日誌多一行 `[cache] 命中 0｜重抓 540｜備援 3｜退回舊快取 0｜無資料 19｜基準 2026-12-24 容忍缺 0 根`，
   再印 `[data] 全池最後一根 2026-12-24×540` 與 `[data] 仍落後基準 N/M 檔（例：…）`。
3. **as_of 改多數票 + 發布閘**：舊版 `combine` 只在**命中股**的 `klines` 裡取 max，**0 命中時直接填今天**
   ——那等於聲稱資料是今天的。現在 worker 輸出全池 `last_dates` 直方圖，`combine` 取多數票
   （`as_of_basis=mode`）；落後基準 > `freshness.max_sessions_behind`（預設 1，容資料源慢一格）
   就 `::error::` + **exit 2 不發布**（`HERMES_ALLOW_STALE=1` 可降級為警告強制發）。
   順手修掉 `combine.py` 底部 `main()` 把返回值丟掉、exit 恆為 0 的隱藏 bug。

設定（`config/scan_config.yaml`）：

```yaml
kline_cache:
  max_missing_sessions: 0   # 主口徑：交易日缺口上限
  freshness_days: 4         # 只剩「抓不到基準」時的回退
freshness:
  max_sessions_behind: 1    # combine 發布閘容許落後幾個交易日
```

`meta` 新增 `as_of_basis` / `benchmark_last_date` / `sessions_behind_benchmark` / `last_dates`，
事後查一輪有沒有偷懶不必翻日誌。測試：`tests/verify_freshness.py`（18 項，直接 `python` 跑），
已接進 CI 的 Fast offline checks。

### 0.1 併記：`fake_breakout` 的 MA 壓制項「沒有空轉」——一次誤判與回退

同日我先判過一次「做空的 `ma` 權重（0.30）從上線起就空轉」，理由是 `_ma_pressure()` 要
`i ≥ ma_period + ma_slope_bars`（250+20=270 根）才算，而 `fake_breakout.period` 是 `8mo`（≈168 根）。
**這個判斷是錯的**，而且一度把 `period` 抬到 `14mo`：

- 位置分不吃 `period` 這個窗口。`scanners/fake_breakout.py::btdt_long_period()` 會回
  `position.long_period`（`2y`≈480 根），`scanner_worker.py` 據此多切一份長 frame **只餵 position 區塊**，
  命中判定仍在 8mo 短切片。`_ma_pressure` 拿到的就是這份 2y frame，根數從來都夠。
- 誤判成因：`ma_period` 在 `scanners.fake_breakout.position` 子塊、不在頂層，
  用頂層 `sc.get('ma_period')` 讀到 `None`，於是用預設 200 去算需求根數（220），又拿 8mo 去比 → 看起來像不夠。
- 實測（30 檔流動性港股、同日快取）：`8mo` 與 `14mo` 的命中清單、分數、`pos_f_ma` **完全相同**
  （4 筆命中，`pos_f_ma` 4/4 有值），證明窗口不是瓶頸 → `period` 已回退 `8mo`。

保留的實質改動：`position.ma_period: 200 → 250`（與 `ma_long`／看板 MA250 文案對齊，做空那條均線
本來就是 200 日、文案卻寫 MA250，這才是真正的口徑不一致）；worker 加一條
`[warn] fake_breakout 做空 N/M 筆缺 MA 壓制分`（新股／長期停牌根數不足時才會響）。
`tests/verify_fake_breakout_ma.py`（11 項）改成守真正的鏈路：鍵在 `position` 子塊、
`btdt_long_period` 回的窗口 ≥ 需要根數、長 frame 上 `_ma_pressure` 確有值。

---

## 1. 港版跟美股版的五處結構性差異（不是翻譯，是口徑）

### ① 計價單位＝港幣，而且用「真實成交額」
- 流動性門檻：**20 個交易日平均成交額 ≥ 2000 萬港元**（沿用港版舊倉 Stage1 口徑）。
- 分帶：`≥5000 萬港元` / `2000–5000 萬港元`（內部鍵名仍叫 `50m_plus`/`20m_to_50m`，
  只是數值是港幣；看板顯示已是「萬／億港元」）。
- 美股版用「收盤 × 成交量」估算成交額；**港版直接用來源回傳的當日港幣成交額 `Amount`**。
  理由：股價是前復權價，匯豐（0005）这类高股息標的的除息會讓「復權價×量」偏離真實成交額數個百分點。
  - **已知例外（老實列）**：`scanners/vcp.py` 內部那道「20 日均額 ≥ 2000 萬」與杯柄同款門檻，
    仍是美股版原樣的 `收盤×量` 估算（vcp.py:1222／:1797），只有 stage1 與動量縮量改成 `Amount`。
    實務上幾乎不 binding（stage1 已用真實 Amount 把過同一道 2000 萬），但除息剛好落在最後 20 根內的高息股
    可能被這條二次過濾誤擋；要徹底對齊就把該行改成讀 `Amount`（其他引擎已有現成寫法）。
- 動量引擎的「回調期縮量」也改用 `Amount`（`scanners/momentum.py::_amt_mean`）。

### ② 長天期均線＝250 日線（不是 200）
- `config/scan_config.yaml`：`ma_long: 250`、`scanners.momentum.trend_sma: 250`。
- `config/vcp_params.yaml`：`trend_filter.report_ma_period: 250`（detail／圖上標記的距離基準）。
- K 線輸出欄位是 **`ma250`**，看板圖層顯示 **MA250**（前端對舊欄位 `ma200` 仍保留容錯讀取）。
- 相對應地把 `stage2_period` 從 2y 拉長到 **30mo**、動量 `MIN_BARS` 220→**280**，
  否則 250 日線會因預熱根數不足而出現 NaN。

### ③ 動量基準＝盈富基金 2800.HK（恆生指數 ETF），不是 SPY
- `benchmark.symbol: 2800.HK`；REL20/60/120＝個股區間報酬 − **2800** 同期報酬。
- 20R/60R/120R 與 Rank 的百分位是**在港版自己的流動性池內**排名（實測 520 檔），
  不是恒指全部成份股，所以數字不會跟外面報的「恒指排名」一致。

### ④ 資料源＝騰訊港股日線（不是 Yahoo）
- 本機 yfinance 實測被 `YFRateLimitError` 擋；港股舊倉自己在 Yahoo 上也對不到 2326／3033 個代號。
- 港版改走 `https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?param=hk<5碼>,day,,,<根數>,qfq`
  （免 key、qfq＝前復權，錨在序列最後一根，等同美股版 `auto_adjust=True` 口徑）。
- 三台同源主機輪流（`web.ifzq`／`ifzq`／`proxy.finance.qq`），**每條執行緒重用同一條 TLS 連線**：
  實測每次重新握手要 4.9–5.9 秒／檔，重用連線後 0.06–0.13 秒／檔。
- 備援：東方財富 `push2his`（本機容易被遠端斷線，只做第二顺位）→ yfinance 直抓。
- 股票池：預設吃共享倉 **`ogtyik/hk-data-share`** 的月度可掃池（`data/universe/hk_symbols.csv`，
  已過「30 日均成交額 ≥ 1500 萬 HKD」、預設剔 ETF；2026-12 那輪 3,068 檔 → 559 檔），
  由 `scripts/stage_universe.py` 搬進來並校驗（表頭／行數／as_of ≤ 45 天／manifest.tradeable 對賬），
  校驗不過自動回落倉內自帶池（HKEX 全名單），掃描不會因此整輪失敗。`--universe-source local`
  或 `universe.pool_source: local` 可強制用倉內池。
  **倉內池仍可重跑**：`python scripts/rebuild_universe.py --xlsx <ListOfSecurities.xlsx>`
  （它同時產 `short_eligible.json` 可賣空旗標，共享池不含這份）。
  stage1 之後每月重算「30 日均成交額 < 1500 萬港元」的排除池，並用 **2000 萬 / 20 日** 做掃描層二篩
  （等同美股版的「池倉 1500 萬 + 掃描器 2000 萬」兩層結構）。

### ⑤ 做空要有 HKEX「可賣空名單」旗標，下單單位是「手」
- 美股版預設什麼都能借券做空；**港股只有 HKEX 指定的「可賣空股票」（Shortsell Eligible）能賣空**，
  名單外的標的形態再標準也下不出空單。港版從同一張 `hkex_ListOfSecurities.xlsx` 讀 `Shortsell Eligible`
  與 `Board Lot`，寫成 `data/universe/short_eligible.json`（`python scripts/build_short_flags.py`，
  rebuild_universe 也會順手產），combine 再掛到每一筆命中上：
  `hit.short_eligible = true / false / null（名單查無：新股、ETP、已除牌）`，`hit.board_lot = 每手股數`。
- 看板的「方向」欄會直接標 **可賣空／不可賣空／名單查無**，左側「做空僅限 HKEX 可賣空名單」可勾選過濾，
  明細面板顯示每手股數。**三態要分開看**：`false` 是「明確不可做」，`null` 是「資料不足」，不能當成可以做。
- 現行名單實測：旗標表 **3067 檔（HKEX 全名單，含 ETP／REIT）裡 1064 檔可賣空**；
  旗標表是獨立產物，不隨共享池縮小，命中不在旗標表就標「名單查無」。
  本輪做空命中 55 筆**全部在可賣空名單內**（流動性池以大市值為主），
  但這條門不是裝飾：流動性門檻一降（例如 2000 萬→800 萬港元），榜上就會出現借不到券的空單。
  每輪拆分由 `combine.py` 寫進 `results.json → meta.short_sell` 與榜單 MD 首段。

---

## 2. 跑法（Windows 本機）

最省事：雙擊根目錄的 `run_all.bat`（跑全量 → 自動跑 `check_board.js`）。手動版本：

```powershell
cd "D:\AI working place\Strata working place\hk all scanner\hk-all-scanner"
python -m pip install -r requirements.txt          # pandas / numpy / pyyaml / openpyxl（+ zhconv 可選，簡繁正規化）

# （可選，月更）重建股票池 + 可賣空名單：先抓 HKEX 名單，再建池
python -c "import urllib.request as u;u.urlretrieve('https://www.hkex.com.hk/eng/services/trading/securities/securitieslists/ListOfSecurities.xlsx','data/universe/hkex_ListOfSecurities_latest.xlsx')"
python scripts/rebuild_universe.py --xlsx data/universe/hkex_ListOfSecurities_latest.xlsx

# 全量：stage1 流動性預篩 → 5 個引擎 → site/（含單檔版看板）
python run_local.py --shards 10 --workers 5 --fetch-workers 4 --standalone on
#（run_local 開頭會先跑 scripts/stage_universe.py 裝共享池；本機沒 clone 共享倉時自動留用倉內池）

# 只用倉內 HKEX 全名單（不裝共享池）
python run_local.py --universe-source local

# 換池後補中文名（只抓流動性池，走 kline 主機，穩定）
python scripts/update_cn_names.py --only-liquid --resume
# 只重建看板／榜單（用既有 worker 產出，不打網路）
python combine.py --shards-dir output/<STAMP>/shards --out-dir site --web-dir web --stamp <STAMP> --standalone on

# 只跑部分引擎／限定檔數（調參用；K 線有本地快取，重跑不再抓網路）
python run_local.py --scanners vcp,momentum --limit 200
python run_local.py --refresh-cache                # 忽略快取重抓
```

看版：
- **雙擊 `site/board-standalone.html`** ← 單檔版，資料以 zlib+base64 內嵌，不需要伺服器。
- 或雙擊 `site/start_board.bat`（起本地 http 伺服器再開 `site/index.html`，
  因為分離版要用 `fetch()` 讀 `data/`，`file://` 會被瀏覽器擋）。
- 完整性檢查：`node tools/check_board.js site`（檢查五個引擎都在榜、方向欄只能是 做多／做空、
  每筆都有 5 位代碼與公司名稱、K 線帶 `ma250`、做空列都帶可賣空旗標、
  內聯 JS 逐段編譯過、單檔版 pack 解得出來）。
- 口徑紅線回歸：`python -m pytest tests -q`（15 項：代號正規化、250 日線／2800 基準／港幣門檻、
  方向欄必須是 做多|做空、K 線欄位是 `ma250`（讀舊 `ma200` 要相容）、繁體化只改顯示不改鍵名、
  進場＝信號日次日且裂口要標、可賣空旗標三態、看板不得殘留 MA200／SPY／美元；
  另 5 項是 `scripts/stage_universe.py` 的共享池裝載：接受合法池＋備份／還原、備份冪等、
  過期 as_of 回落、缺 manifest／半截池／tradeable 對不上回落、換池時作廢舊排除池）。

校準工具（都讀本地快取，不打網路）：
```powershell
python tools/tune_vcp_hk.py          # VCP 逐條規則消融
python tools/tune_fb_pullback_hk.py  # 假突破／回踩 逐條規則消融
python tools/tune_hk.py              # 動量漏斗（第一道失敗規則統計）+ 動量變體
```

名冊／旗標工具（會打網路）：
```powershell
python scripts/rebuild_universe.py --xlsx <ListOfSecurities.xlsx>   # 重建池 + 可賣空旗標 + manifest
python scripts/build_short_flags.py                                 # 只重算可賣空／每手股數
python scripts/update_cn_names.py --only-liquid --resume            # 補中文簡稱（走 kline 主機）
```

---

## 3. 港版參數：改了什麼、為什麼

`config/scan_config.yaml` 裡標 `【港調】` 的就是相對美股版 production 改過數值的參數：

| 參數 | 美股版 | 港版 | 理由 |
|---|---|---|---|
| `stage2_period` | 2y | **30mo** | SMA250 預熱 + 24mo 回調窗口 |
| `ma_long` / `momentum.trend_sma` | 200 | **250** | 港股慣用 250 日線（使用者指定） |
| `momentum.MIN_BARS` | 220 | **280** | 250 根均線 + 20 根斜率 |
| `momentum.period` | 2y | **30mo** | 同上 |
| `momentum.pullback_depth_max` | 25% | **28%** | 回撤容許度隨波動放寬 |
| `pullback.feet_max_level_diff_pct` | 3.0 | **3.5** | 港股中細價股兩腳價差天生較大；仍受 `feet_max_atr_multiple 0.5` 控尺度 |
| `pullback.box_max_height_pct / box_core_max_pct` | 10 / 4 | **12 / 5** | 箱體高度按港股日均波幅（ATR/價）同比例放寬；「是不是橫的」的斜率門檻不動 |
| `head_shoulder.box_max_height_pct / box_core_max_pct` | 12 / 6 | **14 / 7** | 籌碼密集帶本来就比箱體寬，港股再寬一档 |
| `gap_above.lookback_bars` | 250 | 250 | 口徑剛好＝港股一整年（250 根） |
| `benchmark.symbol` | SPY | **2800.HK** | 恆生指數 ETF |
| `liquidity.min_avg20d` | 20,000,000 USD | **20,000,000 HKD** | 港幣口徑（＝港版舊倉 Stage1 原值） |

第二輪針對性消融（520 檔池，實測命中數）：

| 试过的放寬 | fake_breakout | pullback |
|---|---|---|
| 現行 | 36 | 87（引擎層；榜單再過 score≥80／共振≥2／250 日線回抽≤2 三道門 → 47） |
| `zone_hold_deep_pct` 3%→4% | 37 | 88 |
| `zone_hold_deep_pct` 3%→5% | 38 | 88 |
| `break_invalid_streak` 2→3 | 36 | 91 |
| 兩者一起放寬 | 38 | 92 |
| 再加上兩腳 ATR 上限 0.5→1.0 | 51 | 85 |
| **整條 `zone_hold` 關掉**（第一輪） | **64** | **116** |

→ 結論：**「單一根深擊穿」的門檻在港股完全不 Binding（放寬只多 1–2 筆）**，真正咬人的是
「連續 2 根越過 2%」這一支；所以港版**不改 `zone_hold`**，保持美股版口徑。
VCP 也做了 period 掃描（10mo／12mo／14mo 都是 2 筆），換窗口沒用，
瓶頸是「每段收縮前必須先有一條合格上漲腿」這條結構規則本身（關掉變 9 筆）——
那正是 VCP 的定義，不關。
唯一依實據放寬的是動量的縮量門檻：`vol_shrink_max` 0.95→**1.00**（2 筆→4 筆）。
理由：港股成交額是塊狀的（機構大單、單一買賣盤佔比高），「回調期要比上漲期再縮 5%」
在 20 日尺度上隨機性偏高；港版改成「回調期不得放量」（均額不超過上漲期），
而且港版用的是真實港幣成交額，不是被除息扭曲的復權價×量。

**沒有改**的（刻意保持與美股版一致，因為這些是 ATR／倍數口徑，尺度自適應）：
兩腳間隔 15–80 根、頸線曾被完成突破就失效（`keep_reclaimed_neck: false`）、
水準帶被收盤擊穿作廢（`zone_hold`）、先決支撐 `prior_level_touches: 2`、
超過第二個波段不做（`max_advance_waves: 2`，`wave_atr_mult: 1.5`）、
VCP 的七條結構規則（深度嚴格遞減、低點/高點遞升、0.618 不得跌破 3 天、盤整區、形態年齡 25–75 根、
前期上漲段 ≥20%、形態不得跌破前段低點）、動量回撤帶 0.236–0.618、`rr_min: 1.0`。

---

## 4. 與港版舊倉的對照（同一天附近跑的實測）

舊倉產物：`hk-fake-breakout-full-market-47074334500`（2026-12-03）、`pullback-scan-hk-47074661494`（2026-12-03）
新版：本目錄 `site/data/results.json`（2026-12-04，**539 檔入圍**，HKEX 名單 as-of 2026-12-04）

| | 舊港版（2026-12-03） | 新版（2026-12-04） |
|---|---|---|
| 入圍 | 522 檔 | 539 檔 |
| 假突破／破底翻 | 127 組（代碼,方向）：假突破確認 69、破底翻確認 58 | **36 筆**：假突破確認 24（做空）、破底翻確認 12（做多）；與舊版交集 30 組 |
| 回踩／回抽（pullback） | 15 筆（破底翻回調 8、假突破回抽 7） | **47 筆**：破底翻回踩提醒 28、假突破回抽提醒（做空）19 |
| VCP／杯柄 | 無 | 2 筆（01766 中國中車、01919 中遠海控，皆「近突破點」） |
| 雙頂雙底回調 | 無 | 29 筆（雙頂→右側回調買點 17、雙底→右肩回調賣點 12） |
| 動量回調買點 | 無 | **4 筆**（02588 中銀航空租賃、09688 再鼎醫藥、01579 頤海國際、00322 康師傅控股） |
| 做空可執行性 | 無此概念 | 55 筆做空全部在 HKEX 可賣空名單內（池內另有 56 檔不可賣空） |

> 上面 §3 的消融表（36／47／87／2 那些）是在**換池前**的 520 檔池跑的；換成 3067 檔新名單、539 檔入圍後，
> 五個引擎的命中數不變（36／47／2／29／4），結論（哪幾條規則在港股 binding）也不變。
> 要重算：`python tools/tune_vcp_hk.py`、`tools/tune_fb_pullback_hk.py`、`tools/tune_hk.py`（讀本地快取，不打網路）。

怎麼讀這張表：
- **假突破變少不是壞事**：舊倉只要「近似雙頂被上破後跌回」就上榜；新版多了
  兩腳配對品質（價差 ≤3% **且** ≤0.5×ATR14、間隔 15–80 根）、
  頸線曾被完成突破就整個形態作廢、水準帶被收盤擊穿作廢、
  插穿位必須是先決支撐（之前至少 2 次觸及且守住）、
  以及超過第二個波段不做。美股版那幾輪就是靠這几条把榜單從 827 壓到 702，
  再把兩腳配對收緊後又殺掉一批；港股这边命中率下降幅度更大，是因為舊倉原本就沒有這些條件。
  逐條淘汰量見 `tools/tune_fb_pullback_hk.py` 的輸出（`_scratch/tune_fbpb_*.md`）。
- **回踩/回抽變多**也是同一個原因的反面：新版多了「回調達 0.618 附近＋籌碼密集區/趨勢線支撐就立即出信號」
  （美股版規則 9，`fib_direct_signal`），不必等 1–5 日轉強；另外新版會同時產出做空鏡像。
- **VCP／動量在港股本來就稀有**：美股版同一天（2026-12-01 那個 as-of）在 911 檔流動性池也只有
  VCP 數筆、動量 7 筆。港版的漏斗實測（換池後 540 檔，tools/tune_hk.py，2026-12-04）：
  **336 檔收盤在 SMA250 之下**、102 檔根數不足（新股）、22 檔已在第 3 個以上波段、
  21 檔「正在創高、根本沒回調」、19 檔 SMA250 斜率 ≤0、14 檔距 120 日高點太遠、
  13 檔回撤比不在 0.236–0.618 帶、3 檔沒縮量、4 檔深度不合格、2 檔風報不足 →
  動量 4 筆是市場廣度問題，不是引擎壞掉。

---

## 5. 兩份交付包（同一份程式碼）

| 包 | 內容 | 用途 |
|---|---|---|
| `hk-all-scanner-clean-20261204.zip`（1.6 MB） | 純淨檔：程式碼＋`config/`＋`web/`＋`tests/`＋股票池與可賣空名單（`data/universe/`，HKEX 名單 as-of 2026-12-04） | 要重新跑、要接進 CI／排程、要给别人自己跑。**不含**任何快取與掃描產物 |
| `hk-all-scanner_20261204.zip`（4.5 MB） | 完整結果版：上面全部 ＋ `site/`（含 2.3 MB 單檔看板與 117 檔 K 線）＋ `reports/combined_top.md` | 只想打開今天這一份榜單看，不必重跑 |

兩包都不含：`data/cache/`（62 MB K 線快取）、`output/`（worker 原始產出）、`_scratch/`、`__pycache__`。
純淨包解壓後 `python -m pytest tests -q` → 8 項通過；`run_all.bat` 或 `python run_local.py ...` 會重建
`data/cache/`、`site/`、`reports/`（已用 12 檔 smoke 跑過，`node tools/check_board.js site` 全綠）。
`.gitignore` 已把生成物排掉，之後直接壓包也不會夾帶快取。

## 6. 發佈到 GitHub Pages（`ogtyik/hk-all-scanner-site`）

Pages 倉庫與源碼倉是分開的（跟美股版同一個做法）：源碼留在本機／私有倉，
**Pages 倉只放成品**，用 `push -f` 的 orphan 提交換掉整份 `main`。

```powershell
cd "D:\AI working place\Strata working place\hk all scanner\hk-all-scanner"
# 先試演（會连遠端 CNAME 會不會被保留都印出來，不推任何东西）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\deploy_pages.ps1 -DryRun
# 真的推（會提示貼 token）
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\deploy_pages.ps1
```

已實測的前提與注意点：
1. Pages 已經開好：`hk-all-scanner-site` 有 `CNAME → hkscanner.geminix.ccwu.cc`，
   `https://hkscanner.geminix.ccwu.cc/` 現在回的是 Jekyll 版的 README（代表 Pages 上線中、只是還沒內容）。
2. **`CNAME` 一定要留住**：orphan 推送会把 `main` 整個換掉，若沒帶 `CNAME` 自訂網域就斷。
   `deploy_pages.ps1` 會先 `git fetch` 遠端、把 `CNAME` 與 `README.md` 一起放進提交（已驗證會印 `[keep]`）。
3. 帶了 **`.nojekyll`**：不關的話 GitHub 會用 Jekyll 重建，`data/klines/` 那 117 個 `.json` 會被它處理，
   除了變慢还可能漏檔。
4. 推送內容＝`site/` 全部（`index.html`＋`data/results|ranks|summary.json`＋`data/klines/*.json`＋`assets/echarts.min.js`
   ＋單檔版 `board-standalone.html`），共 126 檔／7.24 MB；最大檔 2.19 MB（Pages 單檔上限約 10 MB，沒問題）。
   不想傳單檔版加 `-NoStandalone`。`start_board.bat` 與 `_shot*.png` 會被腳本排掉。
5. Token 用 **fine-grained PAT**：只給 `ogtyik/hk-all-scanner-site` 這一個倉、權限 `Contents: Read and write`，
   其它 Not permitted。token 只出現在推送階段的 remote URL，stage 目錄隨後刪除，不落任何檔。
6. 推完 1–2 分鐘進線；仍是舊榜就回 `Settings → Pages` 確認 Source = `main` /(root)。
   看板是純靜態檔（`index.html` 用 `fetch('./data/...')`），Pages 同源可直接讀，不需要 `start_board.bat`。

要自動化的話，看下面 §6.5 的 Actions 版本（`.github/workflows/scan.yml` ＋ `scripts/deploy_pages.sh` 已在倉內）。

### 6.5 Actions 版（掃描也在 CI 跑，跑完自動發佈）

```
.github/workflows/scan.yml     # workflow_dispatch；輸入 run_mode / shards / publish_pages ...
scripts/deploy_pages.sh        # bash 版推送，語意同 deploy_pages.ps1（保留 CNAME、放 .nojekyll）
```
需要的倉庫設定（名稱跟美股版同一套，所以兩邊 secrets 可共用）：
- **Variables** → `PAGES_REPO = ogtyik/hk-all-scanner-site`（`PAGES_BRANCH` 選填，預設 main）
- **Secrets** → `PAGES_DEPLOY_PAT`（fine-grained，只給那個 Pages 倉 Contents: Read and write）
- 選填 `DISCORD_WEBHOOK_URL`（`post_discord=on` 時用）

跟美股版 workflow 的三處不同（港版不需要那些依賴）：
1. **股票池吃共享倉 `ogtyik/hk-data-share`**（跟美股側吃 `ogtyik/data-share` 同一個結構）：
   workflow 先 checkout 那個倉的 `data/universe`，再用 `scripts/stage_universe.py` 校驗並搬到
   `data/universe/hk_symbols.csv`；`universe_source=local` 或共享池過期／缺 manifest 時自動回落
   倉內 HKEX 全名單。**cybergpxsee/data-share 那兩個舊倉跟港版無關，不需要。**
2. **不跑 `auto_blacklist.py`**（那是 Yahoo「有回應但無報價＝退市」的特徵，騰訊源不適用）；
   港版改用 `scripts/rebuild_universe.py` 月更名冊，除牌的代號直接離池。
3. 抓數是**騰訊 `ifzq.gtimg.cn`**，CI 能不能跑取決於 GitHub runner（美國）到那台主機通不通：
   **第一次先選 `run_mode=smoke_200`**（只掃前 200 檔，兩分鐘內），通了再跑 `full`。
   若 CI 抓不到騰訊，就退回 §6 的本機跑＋本機推（那條路已驗證可用）。

離線驗過的部分（用一個本地暫存倉當遠端跑 `DRY_RUN=1`）：
```
[keep] 由遠端保留 CNAME
[keep] 由遠端保留 README.md
[stage] 126 檔 / 8 MB
[msg ] site 2026-12-04｜命中 118｜55筆做空/不可賣空0/名單2026-12-04｜...
```
`fetch` 遠端失敗（拼錯倉名、網路斷）會**中止而不是照推**，因為 orphan `push -f` 會把 `CNAME` 抹掉、
自訂網域跟著斷；真的要推一個全新空倉才加 `ALLOW_EMPTY_REMOTE=1`。

### 6.6 股票池來源：共享倉優先，可切回倉內池

```
ogtyik/hk-data-share（每月 1 號 01:00 UTC 月更）
      └─ data/universe/hk_symbols.csv（可掃池）＋ manifest.json（as_of / counts / sha256）
                │  workflow checkout → .tmp/hk_universe_shared/data/universe
                ▼
scripts/stage_universe.py --source shared
      ├─ 校驗：表頭六列 / 行數 [200,2000] / 全是 .HK / manifest as_of ≤ 45 天 / tradeable 對得上行數
      ├─ 通過 → 覆寫 data/universe/hk_symbols.csv，並把倉內原池備份成 hk_symbols_local.csv
      └─ 不通過 → 留用倉內池（HKEX 全名單），原因寫進 data/universe/pool_source.json 與日誌
```

- 來源切換時（shared ↔ local）會把上一輪 stage1 的 `monthly_excluded_symbols.json` 改名作廢
  —— 那份是對「另一套池」算的，直接套上去會誤刪。倉內池從備份還原，**位元級一致**（sha256 對得上）。
- 決策留痕：`data/universe/pool_source.json` 記 source / as_of / rows / sha256 / manifest_counts，
  CI 的 Stage 步驟會整份印出來，`::error` 只在真正該失敗的地方出。
- 想強制倉內池：workflow 選 `universe_source=local`，或本機 `run_local.py --universe-source local`，
  或 `config/scan_config.yaml` 的 `universe.pool_source: local`。
- 共享池帶的是「已過 1500 萬 HKD / 30 日」的名單，stage1 的 2000 萬 / 20 日仍在跑（掃描層二篩），
  兩層門檻都寫在 config，改一處即可。

## 7. 已知限制（老實寫）

1. **做空信號不等於能做空**：港股賣空只能做 HKEX 指定證券（可賣空名單），且要有借貨安排。
   港版已經把名單掛到每一筆命中上（`hit.short_eligible`，看板方向欄標 可賣空／不可賣空／名單查無，
   左側可勾「做空僅限 HKEX 可賣空名單」過濾），但名單是 HKEX 那張 xlsx 的快照（as-of 見 `meta.short_sell.flags_as_of`），
   **實際下單前仍要跟經紀商確認當時可用券源與借貸費**。另外港股以「手」下單（`hit.board_lot`），不能買零股。
2. **K 線是前復權**：股息以價格扣減的方式反映（qfq），所以「現金股息收益」不在信號與報酬統計裡；
   除權日當根的高低點是復權後的口徑。
3. **股票池是當下快照回看 30 個月**，不是 point-in-time 池 → 用過去信號做勝率統計會有倖存者偏差。
4. **新股**（上市不足 250 根）不會有 MA250，也就不會進動量/VCP 榜；看板上該檔的 MA 線是空的。
5. GEM 板、ETP（含盈富本身）、REIT 都在池內但會在代碼旁標 `GEM`/`ETP`/`REIT`，自己決定要不要看。
6. 沒有盤前盤後（港股沒有這個交易時段概念）、沒有期權/窩輪輪證信號；窩輪與認股證已被股票池排除。

## 8. 變更記錄

- **2026-12-14｜修 CI 第二段 combine 認錯 stamp**：workflow 原本用 `ls -1 output | tail -1` 猜本輪
  stamp，倉裡若躺著歷史遺留的 `output/rotation-summary.txt`（名字 r 開頭，排序在 `2026…Z` 之後），
  就會把 `output/rotation-summary.txt` 當成目錄去 combine，報 `no worker json` 並讓整個 run 紅掉。
  現在 `run_local.py` 落檔 `output/.last_stamp`，workflow 先讀它、再退回「符合 stamp 格式的目錄名」，
  兩者都失敗就 `::error::` 並列出 `output/` 內容；另外本次沒補中文名時不再重跑第二次 combine。
- **2026-12-14｜修字母代號吃掉真港股**：`normalize_stock_code` 舊版抽掉所有非數字再補零，
  手動黑名單裡一行 `URL8.B`（從美股倉誤抄的）會被抽成 `0008` → 把 `0008.HK`（電訊盈科）踢出池，
  池子因此少一檔（559→558）。現在只認純數字（可帶 `.HK`），字母代號一律忽略；該行已從
  `config/exclude_symbols.txt` 刪掉，離線測試加到 15 項。
- **2026-12-14｜股票池接共享倉**：新增 `scripts/stage_universe.py`（校驗＋裝載＋可逆切換）、
  workflow 加 `universe_source` 開關與「Pull shared HK universe」/「Stage universe」兩步、
  `run_local.py` 開頭自動 stage、config 增 `universe.pool_source / shared_universe_dir /
  max_pool_age_days / min_pool_rows / max_pool_rows / require_manifest / fallback_to_local`、
  離線測試從 8 項加到 15 項。stage1 的 1500 萬（月更排除）／2000 萬（掃描層）兩道門檻不變。
