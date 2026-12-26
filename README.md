# us-all-scanner — 美股形態掃描七合一 + Pages 看板

把原本四個獨立倉的掃描器合併成一個倉庫、一次抓數，再加上日線級的動量回調買點引擎（第 5 個）、
底部橫盤／歷史低點 base 引擎（第 6 個）與纏論結構引擎（第 7 個），結果統一輸出到 GitHub Pages 的互動看板
（勾選形態、排行榜、日線 K 線帶形態標記、多引擎共振標記）。

引擎清單的唯一真源是 `core/registry.py`（名字／模組／標籤／預設週期／股票池都在那），
worker、combine、`scripts/list_scanners.py` 與前端（讀 `results.json` 的 `meta`）都從它來。

| 引擎 | 原倉 | 形態 |
|---|---|---|
| `scanners/fake_breakout.py` | us-fake-breakout-scanner | 假突破確認（做空）／破底翻確認（做多） |
| `scanners/pullback.py` | US-pullback-scanner (retest_scan) | 破底翻回踩提醒（做多）／破頂翻回抽（做空鏡像） |
| `scanners/vcp.py` | VCP-Scanner | VCP 波動收縮／杯柄（含收縮次數與每次深度） |
| `scanners/head_shoulder.py` | head-shoulder | 雙頂→破底翻→回調買點（+fallback）／雙底→假突破→回調賣點（+fallback） |
| `scanners/momentum.py` | momentum-scanner（Rank 掃描器，2026-12-02 新併入） | 動量回調買點（SMA200 上、≤第2波段、回調 0.382–0.618、縮量） |
| `scanners/bottom_base.py` | 自建（2026-12-05） | 底部橫盤（距 5y 高點跌 ≥70% 後的低檔 base：破底翻／站中軸／突破／貼壓力觀望） |
| `scanners/chanlun.py` | 自建（2026-12-18，移植 `chanlun-diagnosis` 技能） | 纏論：三買三賣（中樞回抽）／背馳一買一賣（線段層）／筆／線段／中樞圖層 |

## 2026-12-26：K 線快取新鮮度改「交易日口徑」（修看板日期卡在 12-21）

現象：2026-12-25 那輪 CI 跑完了、看板也發布了，但 `summary.json` 的 `as_of_trade_date` 還是
**2026-12-21**，`stale_days=4`；18 片 worker 的日誌全是
`[cache] 命中 80｜過期 0｜無快取 0`——零請求。同一份結果裡基準 `benchmark.last_date` 已到
**2026-12-24**（`bench_spy.json` 每天新抓一份，不吃這條規則）。

根因在 `core/kline_cache.py` 的 `is_fresh()`：它只看「最後一根 bar 距今天幾個**日曆天**」
（`freshness_days: 4`，原意是容週末＋一個假日）。12-25 是聖誕休市，12-21 距 12-25 剛好 4 天，
於是 12-22、12-23、12-24 這三個真實交易日的缺口被完全忽略——整批信號其實長在 3 個交易日前的
價格上，而頁面把它當「剛跑完的最新掃描」發布（`as_of` 與 `stale_days=4` 藏在 meta 裡）。

（附帶澄清一件事：REL 本身**沒有**窗口錯位。`rel_to_benchmark()` 用日期對齊，並且第 49 行
`b = b[b.index <= own.index[-1]]` 會把基準截到個股最後一根，所以 12-25 那輪算出來的 REL 是
「12-21 為止的 20/60/120 根」——算術自洽，只是整體比市場晚 3 個交易日。）

改法（三層，全部以基準最後一根為市場真值）：

1. **新鮮度用交易日數**：`is_fresh(df, freshness_days, ref_index=..., max_missing_sessions=...)`
   在有基準索引時改數「基準有、這檔沒有」的根數，`> max_missing_sessions` 就判過期、只抓增量；
   拿不到基準才退回日曆天。`partition()` 同步支援 `ref_index` / `max_missing_sessions` / `today`。
2. **worker 把基準索引餵進去**：`scanner_worker.py` 用已載入的 `bench.index` 當 `ref_index`，
   容忍根數讀 `kline_cache.max_missing_sessions`（預設 0＝一根都不許缺）。日誌改成
   `[cache] 命中 0｜過期 80｜無快取 0｜...｜基準 2026-12-24 容忍缺 0 根`，之後一眼能看出問題；
   補完再印 `[cache] 補完仍落後基準 N／M 檔（例：A、B…）`（Yahoo 慢、停牌、退市）。
3. **發布前硬閘**：`combine.py` 用 `benchmark.last_date` 對 `as_of` 做閘門，
   落後根數 > `freshness.max_sessions_behind`（預設 1，容 Yahoo 當天個股慢一根）就
   `::error::` + exit 2，**不發布**。舊行為只是在 `report.md` 印一行「數據落後 N 天」照發，
   等於把上一輪的榜單當新榜推出去。要臨時強制發布：`HERMES_ALLOW_STALE=1`（降級為 warning）。

新增設定（`config/scan_config.yaml`）：

```yaml
kline_cache:
  max_missing_sessions: 0   # 主口徑：交易日缺口上限
  freshness_days: 4         # 只剩「抓不到基準」時的回退
freshness:
  max_sessions_behind: 1    # combine 發布閘容許落後幾個交易日
```

測試：`tests/verify_freshness.py`（21 項，可直接 `python tests/verify_freshness.py`）+
`tests/test_kline_cache.py` 新增 4 條（缺 3 根判 stale、同日判 fresh、`partition` 帶 ref、
`sessions_behind` 邊界），其中一條明確斷言「日曆天口徑會誤判成新鮮」以釘住舊 bug。

## 2026-12-18：第 7 引擎 `scanners/chanlun.py`（纏論結構）

使用者原話：「按照本地已有的纏論技能，新增一個引擎，加到這個掃描器裡，做到類似這個圖片裡的效果」
（參考圖是 TradingView 的纏論指標：筆的頂底標籤、線段徽章、黃色中樞矩形、買賣點標記）。

**為什麼自己寫一份，而不是 import 技能**：本機 `D:\AI working place\Strata working place\chanlun\skill\chanlun-diagnosis`
的引擎吃 `czsc 1.0.2`（Rust 核心），GitHub Actions 的 runner 裝不了也用不穩；所以把「筆／線段／中樞／背馳」
按同一套口徑重寫成純 `pandas + numpy`（`core/chan_lib.py`），技能目錄只當口徑對照與真資料來源。

`core/chan_lib.py` 的分層（每層都能單獨驗，見 `tests/verify_chanlun.py`）：

| 層 | 函式 | 口徑 |
|---|---|---|
| 包含處理 | `merge_bars` | 向上取 max(H)/max(L)、向下取 min(H)/min(L)，`hi_i/lo_i` 指回原始K |
| 筆 | `build_bi` | 嚴格分型（左右都低/高）＋`min_bi_len` 根原始K（含兩端）＋同向更極端就延伸 last（**不是**新增一筆） |
| 線段 | `build_segments` | 特徵序列（反向筆）→ 先做包含合併 → 三元素分型；`min_seg_bi` 筆起算 |
| 中樞 | `find_centers` / `_expand` | 三單元區間重疊（ZG=min(高)、ZD=max(低)），連續重疊單元吸收成一個；擴展合併升一級 |
| 力度 | `powers` / `beichi` | 按單元 `[r0,r1]` 算 MACD 柱面積／DIF 峰值／斜率力度（幅度÷根數），三項比值 |
| 買賣點 | `third_points` / `divergence_points` | 三買＝穿越筆越過 ZG 且回抽筆低點 > ZG（三賣鏡像）；背馳＝最後一段與前一同向段比，且必須創新極值 |

**四個 pattern**（`scanners/chanlun.py`）：
`三買·中樞回抽不破ZG`／`三賣·中樞反抽不上ZD`／`背馳一買·線段層`／`背馳一賣·線段層`。
方向：三買／一買＝做多，三賣／一賣＝做空。每筆 hit 都帶 `params`（完整參數快照）與 `caveat`（口徑提醒），
`stage` 會標「（預備）」表示最後一筆是未完成的筆。

**看板圖層**（`web/index.html`）：新增 `bi`（筆，藍 `#5b9bd5` 折線＋頂底標籤）、`seg`（線段，深藍 `#2f7fd0` 粗折線＋
`B9/S2` 式徽章）、`center`（中樞，黃 `#d9a531` 矩形＋`中樞L1 697-715` 標籤），三個圖層都有獨立複選框與圖例；
筆的標籤是「頂/底 + 分數」，與參考圖一致。2 年週期切到 1 年窗口時，完全落在窗口外的筆點／中樞矩形會被丟棄，
不會堆在左邊界（實測修過這個 bug）。

**門檻校準**（本機，2026-12-18；全部離線，沒有動線上掃描）：
- 真資料 3 檔（600519 / 00700 / SPY，末 504 根）在預設參數下 **0 筆**——三買要求「信號在最後 5 根內＋現價貼 ZG 2% 內」，
  這三檔都不是剛離開中樞的位置；樣本也只有 3 檔，不足以定門檻。
- 改用 **塊狀拔靴**（用 SPY 日報酬重抽，保住厚尾與波動聚集）造 150 檔 × 505 根來估命中密度：
  預設 `div_min_amp_pct=4.0 / div_bounce_min_pct=2.0` → **6.7 筆/100 檔**（≈2000 檔池 130 筆）；
  放寬到 2.0 / 0.5 → 10 筆/100；`level_min=2` → 2 筆/100（但三買幾乎全滅，所以不用）。
  兩個隨機種子下同名檔位估到 7–20 筆/100，抽樣誤差大，只能當量級參考。
- **未驗證**：yfinance 在本機被限流（`YFRateLimitError`），沒做全池真實前向收益回測；
  `config/scan_config.yaml` 的 `chanlun:` 段每個參數都有【課】/【未】標註，要放寬就改那一段（總榜筆數過少就降 `div_min_amp_pct`）。

## 2026-12-16（晚上）：pullback「回調買上漲」加三條硬條件

使用者原話：「破底翻翻回來同時需要打破左邊的一個小箱體才算，否則不入選，箱體的按照我們剛研究出來的要求；
打破之後，回調 0.618 同時，左邊有箱體或支撐；日線級別只有前兩次觸碰才出訊號，第三次或之後都不再出；回調賣同理。」

三條全部落在 `scanners/pullback.py`，只作用於 production（`cfg['legacy']=True` 的逐欄對照路徑完全不動）：

1. **① 左箱體（`left_box_rule`）**——破底翻必須「繞著左邊一個真箱體」完成，缺一不算：
   箱體合格（見下）→ 箱體之後**有收盤跌破箱底**（破箱）→ 翻回日（含往後 `left_box_break_window` 根）
   **收盤收回箱底之上**。破箱離箱體結尾超過 `left_box_end_gap` 根就不算這塊平台。
   箱體口徑＝雙頂 ④ 中間箱體同一套：兩條邊取「第 k 高的高點／第 k 低的低點」（影線尖頂不算邊）、
   影線容許 1.5%、上下沿各被觸及 ≥2 次、交錯 ≥3 次、漂移 ≤0.55、
   **形狀准縮窄不准擴張**（右段 ≤ 左段×1.10、左右差 ≤40%）；尺寸用「小箱體」5–40 根、高度 ≤6%。
2. **② 0.618 回調（`fib_support_rule`）**——回撤深度必須落在 **0.50–0.70**（`fib_low_min_retr`／`fib_low_max_retr`），
   且 **0.618 價位 2.5% 內要有箱體／籌碼帶／上升支撐線／前高水平**（`fib_support_tol_pct`）；
   只有 fib 線自己撐著不算。
3. **③ 觸碰次數（`fib_touch_max: 2`）**——日線級別，從波段頂往後數「跌進 0.618 帶（Low ≤ 0.618×1.02）」的次數，
   **只有第 1、2 次觸碰才出訊號**，第 3 次（含）以後一律不出。連續多根在同一個低位區震盪只算一次。

做空側（`scan_retest_short`）走同一支程式：整段在上下翻轉的 K 線上跑，箱體與 fib 判定自動鏡像
（`plateau_boxes` 的高度／觸及／破箱全部用 `abs()` 計容差，負價格幀不會反向）。
`row` 多出 `left_box_from/to/hi/lo/bars/height_pct`、`pull_retr`、`fib_touch_ord`
（`_unmirror_row` 會把 `left_box_lo/hi` 取負並對調），看板會把左箱體畫成 rect（做多 support 色、做空 resist 色）。

實測（**只跑本機 41 檔抽樣，未跑線上全池**——使用者 2026-12-16：不要測試線上掃描）：
只開 ① 時 10 筆（6 多／4 空）；三條全開 1 筆（做多）。落榜原因分布（同一抽樣）：
`no_box` 209、`no_reclaim` 213、`no_down_break` 53、`box_stale` 23、`retr` 20、`touch_ord` 13、`fib_support` 12。
回歸防呆：`tests/verify_pullback_rules.py`（合成資料，A 左箱體／B 0.618 深度／C 觸碰口徑／D 參數契約）。

### 2026-12-16（深夜，口徑修正版）：箱體要「連著右腳往左數」＋新增「階段性頂部」替補

使用者修正原話：「破底翻返回來需要升穿的箱體是需要連著右腳往左數的，且在兩腳之間才算；另外補充一個條件，
除了箱體之外，如果是價格在兩腳之間曾經跌到右腳反彈一個階段性頂部（不能太高，不能超過雙腳之間最高點到雙腳的
回撤 0.382），而破底翻時有升穿這個頂部，那也算成立，所以如果之後回調踩到箱體，或者這個前高，同時是 0.618
回撤附近，那就是買點。」

- **①-a 箱體位置（`left_box_from_left_foot`、`left_box_right_foot_slack`）**：箱體起點 `a ≥ 左腳`，
  終點 `b ≥ 右腳 − slack`（預設 slack=1），搜尋窗右端直接收到右腳。也就是箱體必須**夾在兩腳之間、
  且連著右腳**，中間不許空一段，也不許拿很久以前的舊平台。
- **①-b 階段性頂部（新，`minor_top_max_retr: 0.382`）**：兩腳之間沒有合格箱體時，允許用「被升穿的小反彈頂」
  交差——該頂高度不得高於 `兩腳之間最高點 − 0.382×(最高點 − 雙腳低位)`，且頂之後必須真的回落跌到右腳，
  翻回日（含後 `left_box_break_window` 根）收盤要升穿該頂。
- **② 支撐清單多一格 `pre_peak`**：走 ①-b 的時候，那個前高會被放進 0.618 的支撐判據裡
  （`hit_levels` 會出現 `pre_peak`），所以「回調踩到箱體**或**這個前高 + 剛好在 0.618 附近」都算買點。
- `row` 新增 `pre_peak_hi/date/cap`、`foot_l_date`、`foot_r_date`；看板會畫前高 hline＋點、左箱體 rect。
  `pre_peak_hi/cap` 已加入 `MIRROR_PRICE_KEYS`（做空側自動取負）。

本機比對（180 檔真 K 線，`D:\new\us-all-scanner-49608525406\site\data\klines`，只跑 pullback，離線）：

| 口徑 | 命中 |
|---|---|
| 只鎖左腳（箱體起點 ≥ 左腳） | 7 |
| 再加「連著右腳、夾在兩腳之間」 | 3 |

留下的 3 檔幾何（都符合「箱體/前高在兩腳之間」）：

| 代號 | 左腳 | 右腳 | 平台 | 破底 | 翻回 | 0.618 支撐 |
|---|---|---|---|---|---|---|
| EGP | 06-17 | 09-15 | 箱體 08-26..09-15（14 根，199.46/194.05） | 10-07 | 10-08 | fib618+asc+chip_mid |
| EQIX | 07-29 | 10-14 | 箱體 09-24..10-13（14 根，1043.88/990.17） | 10-15 | 10-27 | fib618+chip_mid |
| SOLV | 08-07 | 10-28 | 前高 87.87（10-22，上限 89.22） | 10-30 | 11-02 | fib618+chip_mid+**pre_peak**+asc |

被砍的 4 檔（NDSN／NSIT／OKE／TJX）箱體終點離右腳太遠（中間空了一段），符合「連著右腳」的新要求。
- 測試：`verify_pullback_rules.py` 新增 A9（右腳連著）、A10（中間空一段→不算）、E1–E4（階段頂：升穿成立／
  取低平台頂不取大反彈／高度上限／太高不成立），全 PASS。

**看板勾選項（同日）**：`web/index.html` 的形態勾選框原本只列「本次有命中的形態」，所以雙頂的「待突破小箱體／
突破小箱體」在 0 筆時整個勾選框都不出現（使用者反饋「沒看到進貼雙頂待突破的勾選項」）。已加 `DT_PATTERNS`
固定清單（0.618 回踩／待突破小箱體／突破小箱體），與 `bottom_base` 的 `BB_PATTERNS` 同口徑，0 筆照樣給勾選框。

## 一次部署

1. GitHub 新建空倉（例：`us-all-scanner`），把本目錄 push 上去（`git init && git add . && git commit && git remote add ... && git push -u origin main`）。
2. 倉庫 **Settings → Pages → Build source 選 `GitHub Actions`**（workflow 已含 deploy 步驟，無需其他設定）。
3. 股票池只有**一個真源**：`ogtyik/data-share`（public）。workflow 每次執行時 checkout 它、
   把 `data/universe/*` 覆蓋到本倉 `data/universe_a/`（六個引擎共用），行數不在 300–3000 直接 `::error` 退出。
   `cybergpxsee/data-share` 自 2026-12-14 起不再使用，`data/universe_b/` 已刪除。
   本機離線跑仍讀 `data/universe_a/` 的舊快照，**不會自動更新**（要新口徑就自己把上游 clone 過來）。
4. （選用）Secret `DISCORD_WEBHOOK_URL` 存在時會發精簡總榜。

## 觸發掃描（你要的 cronjob 方式）

沒有排程，手動或外部 cron 觸發 `workflow_dispatch`：

```bash
# 最抗快取的寫法：不帶 inputs，全用 workflow 裡的預設值（full + Discord on + Pages=repo + 單檔 off）
curl -s -X POST \
  https://api.github.com/repos/<OWNER>/us-all-scanner/actions/workflows/scan.yml/dispatches \
  -H "Authorization: Bearer <PAT（repo scope 即可）>" \
  -H "Accept: application/vnd.github+json" \
  -d '{"ref":"main"}'

# 要指定參數時，值必須是「字串」，且要跟 GitHub 已解析的 options 清單一致
#   -d '{"ref":"main","inputs":{"run_mode":"smoke_200","universe_shards":"4","publish_pages":"repo"}}'
```

⚠️ **改過 workflow 的 inputs 定義後，GitHub 要幾分鐘才會重新解析**；其間 dispatch 會回 `422 Provided value '…' for input '…' not in the list of allowed values`（UI 只会顯示「Workflow could not be run」）。所以：**input 名稱與選項值盡量別改**；改完要觸發就先等幾分鐘，或直接用上面不帶 inputs 的那條。

Actions 页手动 Run 也可以，inputs：`run_mode`（full / smoke_200）、分片數（默認 18）、併發（6）、日線深度（2y）。

## 看盤

**首選：私倉跑掃描 ＋ public 倉開免費 Pages ＋ Discord 發連結。**

三個倉庫角色分开的做法（源碼不外洩，訪客只看得到成品）：

1. **私倉**：放這份源碼與 workflow（`ogtyik/us-all-scanner` 之類）。免費方案私倉 Actions 每月 2000 分鐘，一次全量掃描約 10 分鐘，夠用。
2. **public 倉**：只放成品網站，例如 `ogtyik/us-all-scanner-site`。建好後 Settings → Pages → Build and deployment → Source 選 **GitHub Actions**？不用——這個倉不跑 workflow，我們直接把 `site/` 推到它的 `main`，Pages 用「Deploy from a branch / main / (root)」即可；或者在本倉 workflow 用 `publish_pages=repo` 推過去，然後 public 倉的 Pages Source 設為 `main` 分支根目錄。
3. 在**私倉**設定兩項：
   - Secrets：`PAGES_DEPLOY_PAT` = 一個 fine-grained PAT，只授權那個 public 倉、權限只有 `Contents: Read and write`（建議 7 天到期）。
   - Variables：`PAGES_REPO = ogtyik/us-all-scanner-site`（可選 `PAGES_BRANCH`，預設 `main`）。

跑 workflow 時 `publish_pages` 選 `repo`：`scripts/deploy_pages.sh` 會把 `site/`（`index.html`、`board-standalone.html`、`start_board.bat`、`data/`、`assets/`）以 orphan 提交強制推到 public 倉的 `main`，public 倉裡**不會有任何 .py／workflow／股票池腳本**，並把網址寫進 `$GITHUB_OUTPUT` 給 Discord 步驟發連結。網址：`https://<OWNER>.github.io/<PAGES_REPO>/`。

另一種做法（同一個倉搞定）：`publish_pages=self` ＋ 該倉 public ＋ Settings→Pages 選 `GitHub Actions`；用官方 `configure-pages`/`upload-pages-artifact`/`deploy-pages` 三步。私倉要用這條得 Pro。

`publish_pages=off` 時不發布，只能從 artifact 看，Discord 改傳單檔附件。單檔版預設**不產**（7–8 MB 太大），要時把 workflow input `build_standalone` 選 `on`（或本機 `python combine.py --standalone on` / 環境變數 `HERMES_BUILD_STANDALONE=on`）；代碼留在 `combine.py: build_standalone()`。

`post_discord` 預設 **on**。榜單**不再貼成長文字**（會被 Discord 截斷）：訊息只有「看板連結 + 一句提醒（建議電腦開啟）+ 一行命中摘要」，完整榜單以 `combined_top.md` **附件**送出。有四種結果，依序自動選擇：有 Pages 連結 → 連結＋提醒＋摘要，附件 `combined_top.md`；沒連結但有單檔 → 單檔也一起附；兩者都沒 → 連結段落留空、仍附件；webhook 未設 → 步驟直接 skip。要回到舊的純文字模式：把 `--report-as-file` 拿掉即可。

1. `site/board-standalone.html` — **單檔版，雙擊就能看**（需 `build_standalone=on`；資料以 zlib+base64 內嵌、前端 `DecompressionStream` 解壓，不需要任何伺服器）。
2. `site/start_board.bat` — 雙擊起本地伺服器並開瀏覽器（`combine.py` 每次都會產生）。
3. `site/index.html` — 需要外部 `data/`，**直接雙擊會是空白頁**（瀏覽器在 `file://` 擋 `fetch()`），要搭配 `python -m http.server 8765 --directory site`。

注意：Pages 是公開的，`data/results.json`、`data/klines/*` 裡就是榜單與 K 線，任何拿到連結的人都讀得到。要只有自己能看，就得用附件路線或付費方案的訪問控制。

- 左側勾選要看哪幾種形態（大類＋子形態）、方向、流動性分帶、近 N 日、最低分數、代碼搜索。
- **VCP 最少收縮次數**（不限/≥2/≥3/≥4）與**回調買／賣點最少共振次數**（≥2…≥5）兩個數字篩選，只對有該欄位的引擎生效；套用後面板會顯示「已套用：…（剩 N 筆）」。
- 圖表上方「**圖層**」可單獨開關，預設只勾三項：**形態框／整理區**、**雙頂雙底連線與腳頂點**、**回調買賣點**；0.618、支撐／壓力線、止損／目標線、突破／觸發、日期註記預設**關**。另有 MA200、20 日均量線、箱體量能著色三個開關。
- 圖層分派依標記的 `role` 欄位（`box`/`base`/`tight_range`/`contraction` → 形態框；`feet_line`/`tops_line`/`neckline`/`foot_point`/`top_point`/`shoulder` → 雙頂雙底；`fib`/`support`/`resist`/`stop`/`target`/`trigger`/`note` 各自對應）。舊產物沒有 `role` 時退回以顏色推斷，不會整個消失。
- 圖上只顯示短標籤，完整標記清單與數值列在詳情卡（含每個箱體的「區間高/低、跨 N 根、寬 x.x%」）。
- **成交量區間**：20 日均量線＋與箱體/整理段對齊的虛線框；詳情卡列出每個箱體的「區間均量 / 前 20 根均量 / 倍數 / 量縮或量增」判讀（<0.8× 記量縮、>1.2× 記量增）。
- 同一股被多個引擎命中時，圖上方 tab 切換。

## 形態規則口徑（2026-12-01 這一版收緊了什麼）

三個引擎（假突破／回踩／雙頂雙底）新增兩條硬規則，參數在 `config/scan_config.yaml`：

- **兩腳要配得準**：`feet_min_bars: 15`、`feet_max_bars: 80`、`feet_max_level_diff_pct: 3.0`，選腳時偏好「價差最小」的組合；超過容許範圍就不宣稱形態（不進榜、不畫線）。畫法改成只標**左腳/右腳（或左頂/右頂）**加一條**接近水平的連線**（`role=feet_line`/`tops_line`）與頸線，**不再畫前箱/後箱**。
- **曾被突破過就失效（嚴格，三引擎一致）**：雙頂／雙底的頸線，只要在**形態自身存續期間**（起點＝左腳／左頂那一根，終點＝信號根）收盤越過頸線 `break_invalid_pct: 2.0`%（或連續 `break_invalid_streak: 2` 根收在另一側），整個形態作廢——**沒有**「突破後又收回所以留榜」的例外（使用者指令：所有雙頂或雙底只要曾被突破過就失效，就不能算了）。
  - 三個開關（`config/scan_config.yaml`，fb／pullback／head_shoulder 三段同名，預設值如下）：

    | 開關 | 預設 | 作用 | 環境覆蓋 |
    |---|---|---|---|
    | `keep_reclaimed_neck` | `false` | 曾被完成突破後又收回，是否仍准留榜（`true`＝舊寬口徑，會記 `detail.neck_reclaimed` 並在 label 標「曾被突破後已收回」） | `HERMES_KEEP_RECLAIMED_NECK=1/0` |
    | `break_invalid_lookback_bars` | `0` | **只**是「額外再往前多看 N 根」的對照欄；主要窗口已是形態自身存續期間 | — |
    | `break_check_all_necklines` | `false` | 兩腳/兩頂之間**每一條**擺動頸線都要過規則 3（搭配 `neck_candidate_mode: extreme/first/all`） | `HERMES_BREAK_CHECK_ALL_NECKLINES=1/0` |
    | `break_check_prev_structure` | `false` | 形態起點**之前**那段結構的頸線也不能被穿越（抓跨結構配對） | `HERMES_BREAK_CHECK_PREV_STRUCTURE=1/0` |
    | `neck_max_depth_pct` / `neck_max_depth_atr_multiple` | `0`（關） | 頸線相對兩腳均價的深度上限（%、×ATR14 任一超過即不宣稱形態） | — |

  - 673 檔快取重放（raw 命中，combine 去重前）：基線 202/480/145＝827 → 嚴格＋窗口修正 **186/371/145＝702（殺 15.1%）**。兩個對照開關單獨開啟的代價：全頸線候補 44/127/35＝206（殺 75.1%）、防線三 51/253/17＝321（殺 61.2%），兩個都開 9/90/7＝106（殺 87%）→ 所以預設關，只留作對照。
  - 深度上限（`neck_max_depth_*`）為何預設關：B 口徑下 809 條命中的頸線深度 p50 16.3%／p75 22.0%／p90 29.8%（fb p50 15.6／pullback 14.3／head_shoulder 22.3），ATR 口徑 p50 4.84×／p90 7.71×；門檻 10%/15%/20% 會各殺掉 85.9%/55.9%/32.3%。**ALSN 那三條的深度只有 18.95%/19.50%/20.36%（5.0–5.8×ATR），落在分布正中**，深度口徑分不出來 → 這屬「配對口徑」問題不是「失效規則」問題。若要開，建議 `20.0` + `6.0`（≈殺 30% 以內）。
  - **已知漏網（ALSN 2026-11-27，預設 B 之下仍在榜）**：pullback 破底翻回踩提醒／做多（深度 18.95%）、pullback 破顶翻回抽提醒（做空鏡像）／做空（19.50%）、head_shoulder 雙頂→右側回調買點／做多（20.36%）。三條的頸線在形態自身窗口內都**沒有**被完成跌破/收復，所以嚴格版留牠們；要擋掉必須開上面兩個對照開關（代价 61–75%）。PINS 2026-11-27 的三條在窗口修正後已被規則 3 自行擋掉（只剩 pullback 做多一條）。
  - 回歸防呆：`tests/verify_fake_breakout.py`、`tests/verify_pullback.py`、`tests/verify_head_shoulder.py` 會逐條複算窗口並斷言 production 不得出現 `neck_reclaimed=true` 或含「曾被突破」的 label；`tools/check_neck_assert.py` 檢查回調買點不低于頸線／回調賣點不高于頸線。
- 所有 marks 都帶 `role`；原倉逐欄比對改走 `legacy` 路徑（`config/scan_config.yaml` 的 `legacy: true` 或 `RULES_LEGACY`），production 走新規則。

VCP（`config/vcp_params.yaml`）三條結構規則＋JLAW 明文數字：

- **每段收縮前必須先有上漲段**：局部低點 → 該段 swing high 的腿，間隔 5–90 根、中間無更高高點、漲幅 ≥15% 或 ≥2×ATR14（`require_upleg_before_contraction`）。
- **深度必須嚴格遞減**：d1>d2>d3>d4，連 1 位小數口徑都要遞減；**不遞減整筆不進榜**（不再修剪段數）。
- **收縮後要有盤整區**：最後一段之後存在高度 ≤10%、5–60 根的窄幅區間（`require_final_base`），畫成 `role=base` 的框，label 寫區間/根數/高度%。
- 依來源收緊：`min_drawdown 0.05`、`max_drawdown 0.25`、`contraction_decrease_factor 0.80`、`contraction_min_decrease_pp 2.0`、`low_price_tolerance 0.995`（碼內是倍數口徑，0.995＝允許下探 0.5%）、`tight_range_max_pct 10`、`near_pivot.window_min_pct -15`、`breakout_vol_multiplier 1.3`（只對「剛突破」生效）、`min_price_to_year_high_pct 0.75`。
- **回撤下限改成「依段序分級」**：`vcp.min_drawdown_by_index: [0.05, 0.05, 0.03, 0.03]` = 第 1/2/3/4 段收縮各自的最低回撤（列表第 n-1 個，超出長度沿用最後一個，設 `null` 該段退回 `min_drawdown`，整條 `[]` = 關掉分級）。【課】JLAW 03-patterns.md:31-33（第1次 10–25%、第2次 5–12%、**第3次 3–8%**）→ 第 3、4 段放行到 3%；第 1、2 段仍維持 0.05（【未】工程判斷，不為湊段數放寬前兩段）。`min_drawdown: 0.05` 退成「沒有分級設定時」的統一下限，`max_drawdown 0.25` 不分級。段序口徑：**該段在收縮序列中的第幾段**（候補生成層先用「候選依時間先後的排序位置」預篩，序列層再按真正的段序嚴格複驗，所以時間上排第 3 但深度 4% 的候選拿去當第 1 段照樣被擋）。深度帶 `contraction_depth_pct_bands` 仍是**軟性扣分**，沒有變成硬條件。覆蓋：`HERMES_VCP_MIN_DRAWDOWN_BY_INDEX="0.05,0.05,0.03,0.03"`（空字串＝關掉）／`HERMES_VCP_MIN_DRAWDOWN_3RD=0.03`（只改單一段）。673 檔快取重放實測：命中 11（不減）、段數分布 **{2:11} → {2:10, 3:1}**，AHR 的 4.1% 第三段被收下（分數 141.6→151.6）；`tests/verify_vcp.py` 的 legacy 路徑仍由 `RULES_LEGACY` 釘回原倉單一下限 0.03，逐欄 fidelity 76/76 不變。
- 另兩道 JLAW 明文硬門：`require_prior_advance`（形態前須有 ≥20% 上漲段，回看 120 根；畫成 `role=prior_advance` 的斜線）與 `require_pattern_age`（基底 25–75 根＝5–15 週，起點用 `pattern_start_anchor: first_high`，只量基底、不重複計價上腿）。
- 軟性（只加扣分與欄位，不剔）：分段深度帶 10–25／5–12／3–8%（`depth_band_ok`）、末 10 根縮量 `dry_threshold 0.85`、**口袋樞紐點**（量>前 50 根均量＋收高＋仍在 pivot 上方 2% 內＋樞紐運行 ≥3 根 → +8 分、`stage_label` 標「口袋樞紐」）。
- **榜面大小主要由兩個開關決定**（663 檔樣本實測）：放寬版 222 → 結構規則 74 → 全部收緊 5；`pattern_start_anchor: first_high`（現預設）得 **13 檔**，`upleg_peak_max_above_pct` 設 1～2 得 15／21 檔。**不建議**把 `upleg_require_leg_peak` 關成 false：那會把「下跌中途反彈的較低高點」當收縮起點（ALL／RTX／FDS 就是這類）。

## 2026-12-02 這一版（第五輪：VCP 收縮的重心與 0.618、回調直接出信號、顯示用語）

- **VCP 收縮要一層比一層高**（`require_rising_contraction_lows: true`）：第 n 段收縮的低點必須**嚴格高於**第 n−1 段低點。深度遞減只保證「回撤變淺」，不保證「重心往上移」——一段比一段低的淺回撤仍是上下震盪，不是上升趨勢裡的健康回調。開著時 `low_price_tolerance: 0.995` 那 0.5% 的容忍不再生效（改採 `cur_low > prev_low`）。每段多記 `contractions_dated[i].low_rise_pct`（相對前段低點的抬升%）。
- **每段收縮不得把該上升腿的 0.618 跌破三天以上**（`require_upleg_fib618_held: true`、`upleg_fib618_level: 0.618`、`upleg_fib618_max_days_below: 3`、`upleg_fib618_below_mode: streak|total`）：水位 = 腿高 − 0.618×(腿高 − 腿低)，腿就是規則 3 找出的那條上升段；數的是該段 swing high→swing low 之間**收盤**在水位之下的根數（收盤口徑，單日長下影不把形態判死）。每段記 `contractions_dated[i].fib618 = {level, streak_below, total_below, days_below, max_days_below, mode, held}`。
  - 664 檔快取重放（只跑 VCP）：命中 **13 → 6**。被殺 8 檔（ABG、AHR、ALLY、AMH、DOC、NSC、SBRA、SMG）、另有 1 檔（CVE）因剔除不合格段反而湊出合法序列 → 淨 13→6；段數分布 **{2:12, 3:1} → {2:6}**。例子 AHR：第 2 段 54.77→49.38（深度 9.83%），該段上升腿 49.25→54.77 的 0.618 水位 = 51.34，收盤在其下連 4 根，而且 49.38 只比前一段低點 49.25 高 0.26%（等於把整條腿 retraced 回去）→ 兩條新規則的直覺都指向同一件事。**低點遞升**這條在此快取另外殺 0 檔（舊的 0.995 容忍已幾乎不允許跌破前低），所以用單元斷言證明它會咬人：`tests/verify_vcp.py::check_round5_rules` 把相鄰兩段設成 89.5→89.2（略低，舊容忍內）與 89.5→89.5（等高）→ `rising_lows` 開著必須回 `low_not_rising`、關掉必須放行；0.618 那條則用人造三段幀（C2 98→90 跌破 92.74 達 4 根）驗 **3 段→2 段**，把上限放到 5 根又回到 3 段。
  - 兩條都在 `config/vcp_params.yaml`，環境覆蓋 `HERMES_VCP_UPLEG_FIB618_LEVEL` / `HERMES_VCP_UPLEG_FIB618_MAX_DAYS_BELOW`；`RULES_LEGACY` 一律 False，原倉逐欄對照路徑不受影響（fidelity 不變）。
- **雙頂／雙底回調直接出信號**（head_shoulder `fib_direct_signal: true`）：回踩低點在 0.618 回撤位 ±`fib_direct_touch_pct: 2.0`% 之內，且「左邊有籌碼密集區」∨「左下方有籌碼密集區（密集帶整體在低點之下，差距 ≤`fib_direct_chip_below_max_pct: 8.0`%）」∨「到達上升趨勢線支撐」任一條成立 → **立刻算信號**，不要求 1–5 根內收復前一根高點，也不要求「跌穿 0.618 後 5 根內收回」。雙底回抽做鏡像（右邊／右上方密集區、下降趨勢線阻力）。觸發時 `detail.support_flags.fib_direct_signal=true`、`chip_below_left`/`chip_above_right`，zone 文字寫「回調達 0.618 附近＋籌碼/支撐即出信號（不要求 1–5 日轉強）」。
  - **為什麼要補在 fallback**：主路徑（破底翻→收回→趨勢線突破→回升 ≥6%）在 664 檔快取裡走到 fib 門檻的次數是 **0**（包一層計數器實測），144 筆命中全來自 fallback 的「雙頂→右側回調買點／雙底→右肩回調賣點」→ 只改主路徑等於沒改。兩條路徑現在吃同一組參數。154 檔 artifact 樣本上 head_shoulder 的 production 命中 **29 → 34**（多出来的 5 條就是「回調到 0.618 附近＋籌碼/支撐」直接出的信號，不必等轉強）。
- **子形態（使用者手繪圖反推；2026-12-15～16 三輪重寫）：雙頂底／雙頂回調買賣／待突破**（`scanners.head_shoulder` 的 `double_top`，`enabled: true`）：這條**只看結構、不算分數**——全部條件 pass/fail，命中即出，`score: 0.0`＋`detail.score_mode='structural'`，不吃裂口加分、不參與品質排序。舊的 `box_top_dt`／`box_under_tops` 兩條分支（常數、函式、YAML 區塊）已**整段刪除**；head_shoulder 原本的「雙頂→右側回調買點」「雙頂→破底翻→回調買點」與鏡像的「雙底→右肩回調賣點」「雙底→假突破→回調賣點」也**停止輸出**（`scan_symbol` 只在 `rules['legacy']`＝原倉逐欄比對時才走舊路徑），所以 head_shoulder 現在只出下面這一族：
  1. **兩頂要夠遠、中間與之後都不能有更高的頂**：右頂−左頂 ≥ `gap_min: 61` 根（>60 個交易日），上限 `gap_max: 260`；兩頂價差 ≤ `top_diff_pct: 2.0`%。兩個「高點」禁令：(a) **兩頂之間**任何一根 High 都不得高過兩頂中較高者（`between_top_tol_pct: 0.0`，MAA 型）；(b) **右頂之後**任何一根 High 都不得再站上雙頂（`after_top2_max_above_pct: 0.0`）——ROLY／TROW／FCNCA／FE／URBN 就是「右頂後面被站上去、出現更高的頂」。
  2. **回調要「夠深、但不破谷」**：fib 錨點 0＝兩頂之間谷的最低點 `valley`、1＝右頂最高點；`retr = (右頂 − 回調低點)/(右頂 − valley)`，最深那一根要落在 `retr_min: 0.50` ～ `retr_max: 0.70`（至少摸過 50–65%，允許到 70%），且回調低點不得低於 `valley`。
  3. **谷要先升穿左邊那個箱體（破底翻）**：箱體取在 `[左頂, 谷]` 之間，長度 `mid_box_min_bars: 20`～`mid_box_max_bars: 60`（**兩週的停頓不算箱體**：LAMR／PNW 那種 13 根窗是下跌中繼，被使用者判為「連續下跌沒有明顯箱體」）、高度 ≤ `mid_box_max_pct: 8.0`%、淨漂移 ≤ `mid_box_max_drift: 0.55`。三條讓「真箱體」被看全的判據：
     * **箱體的兩條邊＝「第 3 高的高點／第 3 低的低點」**（`mid_box_touches_each: 3`），影線尖頂不算邊；再加 `mid_box_wick_tol_pct: 2.0`% 的影線容許——真實箱體中間常插一根衝出去又回來的影線（HLI 131–140 中間插到 145.48），用絕對極值當邊會把整段判成「不夠橫」而漏掉。
     * 上沿、下沿各自要被**反覆打到** ≥3 根（容忍 `mid_box_touch_tol_pct: 0.4`%）。
     * 觸及序列至少**交錯 5 次**（`mid_box_min_alt: 5`，上→下→上→下→上→下）——單邊下滑只會「先打上沿、最後打下沿」＝交錯 1 次，CRH／CP／LAMR 型直接出局。
     * **形狀：准縮窄、不准擴張**（`_dt_band_taper_ok`）。左右各取 `length//4` 根（至少 3 根）量這一段自己走出來的高度：右段高度 > 左段 ×(1+`box_expand_tol_pct: 10.0`%) → **擴張三角形**（越走越寬＝趨勢加速段）不成立；`|左−右| / 左 > box_max_taper: 0.40` → 兩端高度差太大（收窄成尖、或斜帶）也不成立。收窄（右 < 左）在 40% 內一律放行。這條擋的正是「連續上漲／連續下跌的斜帶被當成箱體」。實測三段比值：HLI 10.85/10.15＝1.07（勉強在 10% 內，所以放寬到 10 而不是 0）、OTIS 0.65、NVS 0.84、NWSA 0.93。⑥小箱體共用同一組參數。
     谷要**跌破**它（`mid_box_break_down_min_pct: 0.3`%）再在谷之後**收盤升穿**它（`mid_box_break_min_pct: 0.3`%）。
  4. **買點一＝0.618 回踩**（`DT_BUY1_PATTERN='雙頂回調買點（0.618 回踩）'`）：最近 `buy1_max_age: 8` 根內曾回踩到 0.618 帶（`fib_zone_tol_pct: 2.0`%），現價仍站在 `max(0.618−2%, 0.70 水位)` 之上——**回撤 >0.5、在 0.618 左右、但不低於 0.70**；0.618 要**落在左邊那個箱體上**（以箱高為單位 `fib_box_tol_pct: 25.0`%，上下各 1/4 箱高）；回調低點之後要反彈 ≥ `rally_min_bars: 3` 根。（OTIS 收在 69.11＝略低於 0.618＝70.08、仍在 0.70＝68.46 之上，就是靠「0.70 硬底」才不會被 1% 硬容忍擋掉。）
  5. **買點二＝雙頂下方貼上沿的小箱體（待突破／剛突破）**（`DT_PENDING_PATTERN`／`DT_BREAK_PATTERN`）：箱體 `box_min_bars: 5`～`box_max_bars: 20` 根、波幅 ≤ `box_max_pct: 3.0`%（要緊緻）、淨漂移 ≤ `box_max_drift: 0.50`、箱頂距雙頂 ≤ `hug_pct: 3.0`% 且**不得高過雙頂**；箱頂要被 ≥ `box_top_touches: 2` 根高點反覆觸及（±`box_touch_tol_pct: 0.3`%）。**（待突破）**收盤仍在箱內、`levels.trigger`＝箱頂；**（剛突破）**收盤站上箱頂 ≥ `breakout_min_pct: 0.5`%（貼線 +0.05% 不算）、突破日在最近 `breakout_max_age: 5` 根內、之後收盤沒跌回箱頂之下（`breakout_hold: true`／`hold_tol_pct: 0.5`）。
  - **共同防線**：`fresh_bars: 130`（右頂必須在最近 130 根內）、`pb_max_age: 60`（回調低點必須在最近 60 根內）、**回調低點之後的收盤不准站上雙頂**（站上＝形態已兌現，HOMB 就是這樣剔掉的）；三階段共用同一組 ①–⑤，只是收尾條件不同。`max_hits: 3` 每檔上限。
  - **自帶 2y 切片**：`double_top.period: "2y"`。形態自然跨度 4–18 個月，head_shoulder 全域 `period: 8mo`／171 根會把左頂和谷切掉 → worker／replay 透過 `btdt_long_period(cfg)` **多切一份長 frame**，只有這條分支吃 `long_df`。
  - **看板呈現**：雙頂壓力 `hline`、左右頂 `dot`、回調低點 `dot`、谷底→頸線 `path`、中間箱體 `rect`（`role:box`，標籤「中間箱體 lo–hi（n 根·升穿 x%）」）、0.618 水位 `hline`＋0.70「不得再深」虛線、小箱體 `rect`（`role:tight_range`）、箱頂／觸發與箱底 `hline`、突破日 `vline`、進場三角、止損與兩個目標 `hline`。籌碼密集區沿用 `find_chip_dense_zone()`（volume profile），錨在「谷」與「回調低點」各往前 `chip_box_bars: 30` 根，畫成 amber `rect`（`role:base`），互相重疊 >50% 只留一條、與小箱體重疊 >50% 跳過。
  - **實測（403 檔真實 K 線、505 根、資料止於 2026-12-15，`D:\new\us-all-scanner-49572453536`）**：**4 條，全部是 0.618 回踩**——HLI 129.71（兩頂 158.82 04-29／156.34 11-05、谷 111.66 07-30、回撤 63.7%、箱體 132.15–143.00 29 根）、OTIS 69.11（兩頂 81.18／80.72、谷 63.21、回撤 67.2%、箱體 69.54–74.41 59 根）、NVS 149.12（回撤 59.9%、箱體 149.09–160.34 52 根）、NWSA 25.92（回撤 69.4%、箱體 25.61–26.42 21 根）。ROLY／TROW／FCNCA／FE／URBN（右頂後被站上）、IDA／IT／FDXF（箱體範圍不够）、CRH／CP／LAMR（連續下跌沒有箱體）全部不命中。全池掃描 10.8 秒。
  - 已知取捨：這版把「中間箱體」定在 20 根以上，PNW 那種 13 根窄箱因此掉出榜（使用者未驗收過它，按「兩週不算箱體」一併捨棄）；`between_top_tol_pct`／`after_top2_max_above_pct` 都是 0.0 的全嚴格實作；規則④的「支撐」目前只實作「落在中間箱體上」，均線／前低等其他支撐來源還沒接；`tests/verify_double_top.py` 用合成幀守 A 買點一／B 待突破／C 突破／D 十七個反例（含①-b 右頂後被站上、④箱體只有 12 根、④影線尖頂不算邊、④擴張三角與左右高度差）／E `scan_symbol` 接線／F 參數契約（YAML 44 key＝程式預設、`btdt_long_period=2y`）。
- **顯示用語**（榜單／看板／Discord 附件；只套 production，`legacy` 逐欄對照原倉的路徑不改，所以 fidelity 不變）：
  | 舊 | 新 |
  |---|---|
  | `破顶翻回抽提醒（做空镜像）` | **假突破回抽提醒（做空）**（破頂翻的叫法改成假突破） |
  | `打钱位` | **獵殺流動性** |
  | `獵人 2B 口徑` | `2B 口徑`（顯示文字不再出現課程／系統來源字樣） |
  | 共振次數的單位「線」 | 「**種**」 |
  `tests/harness/smoke2.js` 有回歸斷言：榜單與看板文字（pattern／logic／zone／marks label／levels.targets label）殘留 `破顶翻|破頂翻|打钱位|打錢位|獵人|猎人|JLAW|hunter` 必須為 0，做空回抽提醒全部是 `假突破回抽…`，且「獵殺流動性」標籤確實出現；`tools/check_neck_assert.py` 已認得改名後的形態名。


## 2026-12-02 晚上這一版（第八輪：把動量掃描納進來，三步一起做）

你問「能不能把 momentum 掃描加進來、要額外抓什麼數據、能不能用日內技術在日線層標買點（找回調、超過第二個波段不做）」——三條都做了。

### 步驟 1：`超過第二個波段不做`（已套在現有引擎上）
- 實現在 `core/momentum_lib.py`：`zigzag_pivots()`（翻轉幅度 ≥ `wave_atr_mult`×ATR14 才算一個 pivot）＋ `wave_position()`（**從信號端往前回溯**：同向極值一路創新高、反向極值一路抬高，鏈長＝第幾個波段）。
- **方向必須分開數**：做多數「上漲波段」、做空數「下跌波段」。第一版我只數上漲波段，結果 pullback 被殺 55%（329→148）——因為下跌趨勢里的空頭信號剛好處在第 5 個反彈波段裡，纯属誤殺。方向分開後：
  - pullback：329 筆 → **298 筆**（−9%，16 檔整檔出局）
  - head_shoulder：152 筆 → **113 筆**（−26%，38 檔出局）
  - 120 根窗戶内上漲波段序分布（415 檔）：1 段 94 檔、2 段 87 檔、3 段 59 檔、4 段 49 檔、5 段 55 檔、6＋ 63 檔
- 參數在各引擎段：`max_advance_waves: 2`、`wave_atr_mult: 1.5`、`wave_lookback_bars: 120`；每筆 hit 的 `detail.wave_gate` 會記 `wave_no/max/chain`，看得到「這是第幾段」。legacy 逐欄對照路徑不開這條（`RULES_LEGACY['wave_limit']=False`），四个原倉 fidelity 測試仍全綠。

### 步驟 2：動量排名（SPY 基準 ＋ 全池百分位）
- **要額外抓的資料只有一個：SPY 日線**。`core/momentum_lib.fetch_benchmark()` 依序试：當日快取（`data/cache/benchmark/SPY_YYYY-MM-DD.json`）→ yfinance（跟我們同一個資料源）→ Nasdaq 公開 JSON（免 key 備援，本機 yfinance 被限流時用這條）。抓不到不會拖垮掃描，REL 欄留 None。
- 原掃描器的標的池是 Nasdaq Trader 的 `nasdaqlisted.txt`/`otherlisted.txt`（免 key）；我們**沿用自己的 universe_a/universe_b**，流動性門檻剛好同口徑（20 日均額 ≥ 20M，原檔第 40 行也是這個數字）。float、sector、盤前盤中、期權數據都不需要。
- 排名**必须在 combine 算**：worker 一檔一檔跑，看不到全池；在 worker 裡算百分位會變成「只看 shard 内樣本」的錯排名。所以 worker 每檔輸出 `mom_pool`（REL20/60/120、SMA200、斜率、High120、VWAP120、DistToSMA200），combine 彙整成 `20R/60R/120R` 百分位與 `Rank = 0.2·20R + 0.4·60R + 0.4·120R`（原檔第 529-530 行的權重），並寫 `site/data/ranks.json`。
- 每一筆 hit（四個引擎都算）都會帶 `momentum`；看板新增「動量」欄（`Rank·cat`）與「動量排名 ≥60/75/90」篩選，可按該欄排序。
- 類別歸屬照原檔第 552-585 行：cat1（20R&60R 75–89 且 120R<80）、cat2（20R&60R≥90 且 120R<80）、cat3（Rank≥90）、cat4（在 SMA200 上且斜率>0）。

### 步驟 3：第 5 引擎 `scanners/momentum.py`（日線級的「回調買點」）
把日內那套技術退化成日線代理，規則與出處：

| 條件 | 日線代理／口徑 | 預設 |
|---|---|---|
| 趨勢 | 收盤 > SMA200 且 SMA200 斜率 > 0（polyfit 最近 20 根，同原檔 472-482 行） | `trend_sma: 200`、`slope_min: 0` |
| 位置 | 收盤距 120 日高點 ≤20%（VWAP/開盤區間這種日內概念在日線只能退化成「離高點不遠」） | `near_high_max_pct: 20` |
| 波段 | 120 根内最多第 2 個上漲波段（步驟 1 同一支函式） | `max_advance_waves: 2` |
| 回調 | 高點之後 3–40 根、深度 3–25%、回撤落在 **0.236–0.618**（±2%）、**不破波段起點** | `pullback_depth_min/max`、`fib_lo/hi`、`hold_wave_low` |
| 量能 | 回調期均額 ≤ 上漲期均額 ×0.95（縮量回調） | `vol_shrink_max: 0.95` |
| 交易計劃 | 觸發＝回調高點、止損＝回調低 −0.5×ATR14、目標＝波段高 +0.618×波段高、RR≥1.0 | `stop_atr_mult`、`target_fib_ext`、`rr_min` |

門檻敏感度（415 檔 × 18 個 as-of，每 5 天當一次「今天」）：

| 設定 | 信號數 |
|---|---|
| 距高點 12%／縮量 0.85／RR 1.5 | **0 筆** |
| 距高點 20%／縮量 0.95／RR 1.2 | **14 筆**（13 檔；第 2 波段 11、第 1 波段 3） |
| 距高點 20%／縮量 0.95／RR 1.0（**採這組**） | **39 筆**（34 檔；第 2 波段 24、第 1 波段 15） |
| 同上但回撤帶放到 0.236–0.618 | 72 筆（50 檔）← 當時（415 檔樣本）判為「太鬆」；**2026-12-03 用 950 檔×2 年、742 筆去重事件樣本覆核，改採這組**（見下方「2026-12-03」節：放寬帶與現行帶等質、筆數約 4 倍） |

今天（2026-12-01 這個 as-of）這 415 檔裡**動量引擎 0 筆**，漏斗是這樣分掉的（415 檔→第一道失敗規則）：
168 檔收盤在 SMA200 之下、82 檔「剛創高、根本沒回調」（波段高點離最後一根不到 3 根）、72 檔距 120 日高點超過 20%、
48 檔 SMA200 斜率≤0、17 檔已是第 3 個以上波段、其餘卡在回撤帶（0.19–0.33 太淺或 0.66–0.92 太深）、縮量與風報各 6/1 檔。
所以動量單本來就是「有回調才有」的稀有品：把上面 18 個 as-of 攤開看是每 5 天 1–7 筆（90 個交易日共 39 筆），
全池（CI 的 universe_b）會比這個抽樣多，但某天空榜是正常的，不是壞掉。

排名注意：20R/60R/120R 是**在我們自己的 universe 池內**的百分位（原掃描器是 Nasdaq Trader 的 745 檔池），
所以數字不會跟它那份報告完全一樣；`detail.momentum` 與 `site/data/ranks.json` 都帶 `rel20/60/120`（對 SPY 的超額報酬）
方便你自己換算。

marks 用現成圖層：`wave_leg`（path，第 N 波段）、`pullback`（rect，回調框）、`fib`/`trigger`/`stop`/`target`（hline）、`pullback_low`（point）、`note`（vline 標第幾波段＋縮量＋RR）。自測 `tests/verify_momentum.py`：人造幀逐條破壞一條規則就要被那一條擋（第三波段、跌破波段起點、回撤太淺/太深、沒縮量、距高點太遠全數驗證），加上真資料不變式（wave_no≤2、回撤在帶内、stop<trigger<target、mark 日期都在 K 線裡）與排名純函式（百分位邊界、Rank 加權、cat1–cat4）。

CI：`scripts/run_all.sh` 的 `SCANNERS` 預設已含 `momentum`（可用 `HERMES_SCAN_LIST` 覆蓋）；`tools/final_check.py` 已把 `verify_momentum.py` 列進自測。注意在 2026-11-30 這個 as-of、420 檔樣本上今日是 0 筆——那份樣本是「上一輪已上榜的股」，多數在 SMA200 之下或正在創新高；全池掃描才會出現動量單，且排名欄要靠 SPY 抓成功。

### 2026-12-02 深夜修正：看板上看不到第五個掃描器

现象：Pages 看板只有四個形態勾選組、頂部 badge 只有四個，`combined_top.md` 也只有四段——動量引擎看起來「不存在」。

- **真因（前端）**：`web/index.html` 的 `SC_ORDER` 少列 `momentum`。它同時餵三處：badge（`#mBadges`）、左側形態勾選組（`buildFilters`）、以及 `render()` 的 `f.scs[h.scanner]` 過濾——**只要某引擎不在 `SC_ORDER`，它的列一律被 `if(!g||!g.on)return false` 挡掉**。所以動量就算有命中也不會上榜（過去幾次 run 恰好都是 0 筆，`smoke2.js` 的「表格渲染全數 N 筆」因此沒有擋住這個 bug）。已改成五個，`smoke.js`/`smoke2.js` 各加了回歸斷言（五個勾選組、badge 含動量、假資料的動量列要在榜上且能單獨關掉）。
- **榜單附件（`combine.py`）**：空榜的引擎以前整段跳過，現在會寫 `## 動量回調買點 / 本次 0 筆（引擎已跑：流動性池 N 檔、根數不足 M 檔）`，一眼能分「引擎沒跑」跟「今天真的沒有」。
- **真因二（引擎欄位口徑）**：`scanners/momentum.py` 的 hit 原本寫 `"direction": "long"`，而**其他四個引擎一律寫「做多／做空」**；看板 `render()` 的方向過濾是 `if(h.direction && !f.dirs.has(h.direction))return false`，勾選框只有 做多/做空 → **動量列就算在榜上也會被整列濾掉**。已改成「做多」，並在 `combine.py` 加 `normalize_direction()`（`long/short/buy/sell/1/-1` → 做多／做空）兜住舊產物與舊 worker JSON。實測對照（同一份 results.json、只換 index.html）：舊板 508 列／動量 0 列，新板 509 列／動量 1 列。
- **回歸斷言**：`smoke.js` 用假資料釘住「五個勾選組、badge 含動量、MOMX 列在榜、可單獨關掉動量」；`smoke2.js`（真資料）釘住「五個過濾組、badge 五個都在、`direction` 只能是 做多/做空、動量資料 N 筆 → 榜上 N 列」。改動前 `smoke2.js` 的「表格渲染全數 N 筆」在動量 0 筆時是**假綠**，所以這個 bug 潛伏了一整輪。
- **空榜也要出現在篩選面板**：`buildFilters` 改用 `SC_ORDER ∩ DATA.summary`，0 筆的引擎仍顯示 checkbox 與「本次 0 筆（引擎已跑）」。
- **0 筆是不是壞掉**：2026-12-02 那次全量 run（`us-all-scanner-46906725332`）`summary.momentum.raw_hits=0`，但 `pool_in_shard 794 / liquid 775` 都有跑，SPY 基準也抓到（`ranks.json` 基準 SPY 549 根、`pool_size 949`）。用該 run 的 380 檔快取 K 線復算漏斗：140 檔收盤<SMA200、52 檔斜率≤0、86 檔「波段高點離最後一根 0–2 根＝正在創高沒回調」、其于卡在回撤帶（0.15–1.18 不離 0.382–0.618）、縮量、風報。同一批樣本把 as-of 往回 10 根就有 6 筆（ABNB、DAL、DOC、FLS、PAYX、RHI）→ 引擎是活的，只是当天的窗口没配上。
- **池的細節**：`config/scan_config.yaml` 的 `scanners.momentum.pool` 原本是 `universe_b`（CI 池 794 檔），也就是**信号只掃 universe_b**；而 `ranks.json` 的百分位是全池 949——兩者不同源。2026-12-03 已改成 `universe_a+universe_b`（見下一節）。
- 另：動量列的關鍵位（觸發/止損/目標/0.618）在圖上是 `fib`/`stop`/`target`/`trigger` 圖層，預設**關**；wave_leg 與回調框屬 struct/box 預設開。要看動量交易計劃得在「圖層」裡勾開那四條。

## 2026-12-03：動量回撤帶 0.382→0.236、信號池改 a∪b（只動 `scanners.momentum` 段，尚未 push）

使用者判斷「超強勢的一般不跌破 0.382」→ 要數據。完整報告在 `_scratch/momentum_fib_ab_20261203.md`。

**口徑**：池＝CI 当期共用池（data-share，2026-12-01）universe_a 894 ∪ universe_b 794 = 950（重疊 738、A-only 156）；資料＝Nasdaq 公開 historical JSON 日線**不復權**（本機 yfinance 被 `YFRateLimitError` 擋，且與 `adjust: null` 同口径）；2024-11-01→2026-12-02 逐根當 as-of（步長 3）；信號收盤形成 → **次日開盤**進場；60 根内先碰目標/先碰止損（同根同時碰保守算止損）；同檔觀察窗不重疊去重 → 1,645 筆候選壓到 742 筆。資料核對：936 檔無未排序/重複日/OHLC 違規；與 CI 產物 klines 重疊 374 檔、502 個共同交易日只有最後一根不同；7 檔命中股收盤與東方財富（不复權）逐檔一致。

1. **分布**：9,805 個「正在回調」快照（只過趨勢三道門＋波段 1–2＋回調 3–40 根＋未破波段起點）回撤比中位 **0.471**（P25 0.304、P75 0.688）；**<0.382 佔 37.0%**、<0.236 佔 14.3%、**>0.618 佔 32.0%**。→ 「不跌破 0.382」是 37% 對 63%：不是主流，但現行下限丟了 1/3。
2. **放寬不等於變差**（去重）：放寬帶 0.15–0.382 → n 567、先到目標 49.4%、20日均 **+1.99%**、RR均 1.57；現行帶 0.382–0.638 → n 131、45.8%、**−0.22%**、RR均 1.18。只比兩池共有標的：先到目標 132/257 vs 30/58（z=−0.05）、20日均 +2.07% vs +1.47%（t=+0.29）→ **無統計差別，筆數約 4 倍**。排除 39 檔「單日 ≥40% 跳變（疑似拆股未復權）」後方向不變（49.8%/+0.93% vs 46.3%/−0.30%）。
3. **順帶查出 `fib_hi: 0.618` 名存實亡**：回撤越深止損越遠 → RR 越低。0.50–0.618 帶 RR均 1.15，**79% 被 `rr_min: 1.0` 擋掉**，該帶也是所有口徑最弱（先到目標 40.0%、20日均 −2.08%）。所以現行「要 0.618 附近」的意圖被自己的風報門檻否決了。`fib_hi` 暫不動，留 `fib_lo: 0.236`。
4. **覆蓋度**：`pool: universe_a+universe_b`（`scanner_worker.py`／`scripts/make_shards.py` 已支援 `+` 聯集寫法）。`make_shards` 在 live 池上：momentum **794→950**，其他四引擎不變（shard 切分本來就是各池聯集，之前只是被動量自己的池過濾掉）。歷史品質 A-only 偏弱：131 筆、先到目標 41.0% vs A∩B 50.4%（z=1.50、p≈0.13，**不顯著**）→ 並集要的是覆蓋度，不是品質加成。
5. **驗證（走 production 程式碼，不是複製品）**：`_scratch/ci_like/`（config＋live data-share 池）跑 `scanner_worker.py --offline-pkl --scanners momentum` → `pool_in_shard 929 / liquid 911 / too_few_bars 0 / hits 7`：**ACGL** 0.307 RR1.54、**CDW** 0.354、**GPN** 0.274、**PECO** 0.343、**PFGC** 0.336、**RDN** 0.272、**VVV** 0.298（VVV 只在 A 池，舊配置掃不到）；benchmark SPY 走 Nasdaq 備援抓到 549 根、`mom_pool` 929 檔。`tests/verify_momentum.py` PASS（真資料樣本 0 筆→1 筆）。同一 as-of 用旧 `fib_lo 0.382` 是 0 筆。
6. **限制**：股票池是 2026-12-01 快照回看 2 年 → **倖存者偏差**（非 point-in-time 池）；不復權（拆股用穩健性排除處理、配息未計）；未計手續費滑價；「先碰目標/止損」是路徑先觸、**不是可實現盈虧比**；現行帶樣本只有 126–131 筆，差異估計很粗。
7. **仍未修**：CI run 時間戳 `20261202T144750Z` = 美股 09:47 ET → as-of 那根 K 是**盤中半根**（374 檔只有最後一根與收盤不同）。動量用最右一根判 SMA200/波段高點/回撤，半根 K 會讓邊界案例翻轉。建議排程移到收盤後（UTC 21:00 之後）或在產物標記該根未完成。

## 2026-12-02 傍晚這一版（第七輪：上腿取「最近那條」、回調不得跌破上腿低點、形態不得跌破前期上漲段底部）

你點名的 PPLI／CASY 是同一類錯誤：**上漲段標錯＋回調算錯起點**。四條新規則（全部只套 production，legacy 逐欄對照路徑不動）：

| 規則 | 參數 | 做什麼 | 擋掉的實例 |
|---|---|---|---|
| 3c | `require_contraction_holds_upleg_low: true` | 每一段收縮（回調）不得跌破**它所屬那條上漲腿的低點**。回調是從腿的局部高點往下算，連腿的起點都跌破就不是回調，原結構已破壞 | PPLI C2 之前用 10-30 的 34.79 當腿低（比 C1 低點 38.07 還低） |
| 3d | `upleg_prefer_nearest: true` | 上漲腿取「離該段收縮最近的合格腿」（腿低那根最晚），不再取漲幅最大的那條 | CASY C2 之前標成 9-23→11-16（跨過 C1 整段）；現在是 C1:10-14→10-26、C2:11-02→11-16 |
| 新鮮度 | `prior_advance_fresh_bars: 60`、`prior_advance_max_above_pct: 10`、`prior_advance_nearest: true` | 「前期上漲段」必須是接在形態之前的那段：高點距形態起點 ≤60 根，且不得比形態 swing high 高出 10%（高出太多＝那是早就破壞掉的陳年大段） | CASY 之前標成 6-01→6-11 的 737.92→926.27（高點比現在高 28%）；現在標成 9-23(574.55)→10-26(718.24) 25.0%，正是你講的那段 |
| 3e | `require_pattern_above_prior_advance: true`、`pattern_prior_advance_tol_pct: 0.0` | 整個形態（從上腿低點到最後一根）的最低 Low 不得跌破前期上漲段的低點 | PPLI 前期上漲段低點 39.42，形態裡出現 34.79／38.07 都在下面 → 第一次收縮已在上漲段之下，整筆出局 |

**實測（你那次 CI run 的 424 檔 klines、只跑 VCP）**：結構規則全關 14 → 第六輪 11 → 加 3c/3d/新鮮度 4 → 加 3e **3 筆**（CASY、GIB、PCTY）。你點名的 PPLI／SEIC／EXPE／CVE **全部離榜**；CASY 留在榜上但標法已修正（上面的腿與前期上漲段就是你的定義）。

**逐條淘汰量（同一樣本，單一開關 ablation）**：預設 3｜關 3b 4｜關 3c 6｜關 3d 7｜關 3e 4｜關「上漲段新鮮度」2｜關規則 8 高點抬升 3。也就是收得最緊的是 **3d（取最近腿）與 3c（不破腿低點）**；把腿的最小漲幅 12%→6%、3e 容差放到 2–3%，都不會多出新筆（仍 3 筆）——要放寬就動 3c/3d，別動漲幅門檻。

## 2026-12-02 下午這一版（第六輪：VCP 的上漲腿要接得上、收縮後的位置要抬高；回調信號日要落在第一次到位；杯柄真的能跑）

### VCP 兩條新規則（你點名 PPLI／CASY／SEIC／EXPE／CVE）
- **規則 3b `require_upleg_from_prev_contraction: true`**：第 n 段收縮的「上漲腿」必須是**前一段收縮之後重新長出來的腿**——腿低那根不得早於前一段收縮低點那根（同一根可以，前一段低點常常就是這條腿的起點），且腿低價格不得低於前一段收縮的低點。
  - PPLI：C2 之前用的是 10-30 的 34.79，比 C1 低點 38.07 **還低**（腿從前一段下面長出來）→ 擋。
  - CASY：C2 之前用 9-23 的 574.55，跨過 C1 整段、沿用更早更低的腿；修正後會選 11-02(652.99)→11-16(722.96) 這條當下腿 → 原來的錯腿擋掉。
- **規則 8 `require_low_floor: true`**（2026-12-06 使用者調整）：每次收縮的**底部不得低於前一次收縮的底部**（等高可）。舊版 `require_rising_contraction_highs`（swing high 逐段抬高，SEIC/EXPE/CVE 那類 high 走低一律擋）與 `highs_converging` 收斂加分（+8）互斥——production 開著時加分恆不觸發（魔搭複核 M2）。改後 high 可自由收斂下降（經典 VCP tightening：高點下降＋低點抬高），底部不得創新低；規則 6（`require_rising_contraction_lows`，嚴格高於）比本規則強，關掉規則 6 時本規則仍是安全網。每段仍記 `contractions_dated[i].high_rise_pct`（資訊欄）。
- 影響（664 檔快取、只跑 VCP）：新規則全關 13 → 第五輪 6 → **這一輪 3**（剩 ADPT／DSGX／PCTY）；你點名的五檔 **全部離榜**。

### 回調信號日：第一次到位就要出信號（你問的 CRUS）
CRUS 11-20 已經踩到 0.618 區（低 110.01、籌碼密集區 111.62–114.06），但榜上給的是 11-25／進場 11-27。三個原因疊起來，都已修：
1. 「0.618 附近」原本是 **±2% 對稱帶**：11-20 比 0.618(112.57) 再深 **2.27%**，差 0.27 個百分點被排除 → 新增 `fib_direct_deep_ratio: 0.786`（回調方向上 0.618→0.786 都算到位）。
2. 候選選取偏好**分數最高**的那根，晚到的 11-25 分數略高就搶走 → 新增 `fib_direct_early_slack: 20.0`：更晚的那根要分數高出 20 分才准搶，否則一律用**第一次到位**的那根。
3. 主路徑原本還會把信號日**改指向最近的一段窗口**（`recent_windows[-1]`）→ 規則 9 開著時不再改指向。
修正後實測：CRUS 回調日 **2026-11-20**、進場/確認 **2026-11-23**（原本 11-25／11-27）。ALSN 仍是 11-25（它那一段 11-20 之前先跌到 104，属于既有的「跨結構配對」漏網，跟信號日語意無關）。

### 杯柄（cup & handle）：榜上只有 VCP 的真正原因
`detect_cup_handle()` 一直存在但**全 universe 0 筆**，三個結構性缺陷：
1. **互斥的兩條柄門檻**：柄低點要 ≥ `cup_low + 0.618×杯深`，同時柄高點要 ≤ `cup_mid + 0.20×杯深 = cup_low + 0.70×杯深` → 可用帶只剩 `0.082×杯深`（20% 深的杯只有約 1.6 個百分點）。改成只要求**柄不衝過右杯沿**（`handle_rim_tol_pct: 0.005`）。
2. **杯沿用錯找法**：左杯沿＝窗口前半的絕對最高點、右杯沿＝後半的絕對最高點，所以任何「正在形成柄」或「已突破創高」的走勢都配不上 → 改成**局部高點成對搜尋**（兩沿價差在 `rim_alignment` 內、相距 `cup_min_bars..cup_max_bars` 根、右沿必須夠新：後面有 3–25 根柄且離最後一根 K ≤ `cup_rim_recent_bars: 45` 根）。
3. **圓底形同虛設**：原本只在 `[杯底−3, 杯底+3]` 這個 ≤7 根窗口裡數 3 根 → 新增真正的圓底度量：`cup_round_near_pct 0.05`／`cup_round_min_frac 0.18`（貼底根數/杯寬）／`cup_round_min_span 7`（貼底最長連續）／`cup_round_max_bar_move_pct 8`（杯身內單根最大變動，排掉 V 尖底）／`cup_symmetry 0.45–2.2`（左右半杯根數比）。

實測（752 檔 liquid、10mo 切片、2026-11-30 snapshot）「柄深 ≤ 杯深×?」的敏感度：

| 柄的上限口徑 | 杯柄命中 |
|---|---|
| 你原話的 0.618（柄不得低於杯身 0.618 回撤位，即 ≤ 杯深×0.382） | **0 筆** |
| 0.5（柄 ≤ 杯深×0.5） | **1 筆**：MWA（杯深 18.4%、柄深 7.8%＝杯深的 0.42、柄 14 天、分 94.5、近突破點） |
| 不限制柄深 | 3 筆：ENB（杯深 10.8%／柄 7.7%）、EPD（9.8%／8.3%）、MWA |

→ **預設採你的原口徑**：`handle_max_fib_retracement: 0.618` ＋ `handle_max_depth_frac_of_cup: 0.382`（同一件事的兩種寫法：柄低點不得低於「杯底→杯沿」這段高度的 0.618 回撤位，也就是柄的回撤 ≤ 杯深的 38.2%）。
  - 但「空間挺大」這個直覺在浅杯上不成立：杯深 10% 時 0.618 線只留 3.8 個百分點給柄，正常柄一定跌破；MWA 那筆杯深 18.4%、0.618 線留 7.0 個百分點，它的柄 7.8% 就差 0.8 個百分點（杯深的 4%）被擋。
  - 真正的瓶頸不在 0.618：同一批 752 檔樣本裡，能走到「檢查柄」這一步的只有約 36 檔（其餘死在杯沿配對、杯底距兩沿 ≥12 根、圓底貼底根數、左右半杯對稱、柄必須在右沿之下這幾道），其中 17 檔是柄跌破 0.618、19 檔是柄窗口裡已經出現超過右沿的高點。所以要把杯柄變多，該調的是前面那幾道（尤其 `cup_rim_recent_bars`、`rim_alignment_min`、`cup_round_min_frac`），不是 0.618。要暫時多幾筆就把上面兩條改成 `0.5` / `0.50`。
  - 兩個踩過的坑：①杯沿配對的偏好必須是「右杯沿先要真是高點，再看新不新」，否則會把柄裡面某個小高點當右沿（CUPTEST 就这样被誤判，柄深只剩 0.99%）；②`杯底距兩沿 ≥12 根` 要在配對階段就檢查，留在後面會讓偏好挑到「右沿離杯底只有 4 根」的假配對（EPD 這樣被誤殺）。人造杯 `CUPTEST` 現在也必須是**圓底**（貼底 30 根、最低點在杯身中央）才過 `cup_round_*` / `cup_symmetry`。
（註：雲端 NVIDIA NIM 代理試過兩次都在啟動階段失敗，杯柄這塊是本地自己做的。）


## 口徑（與原四倉的差異，重要）

- **抓數只做一次**：每檔抓 2 年日線，各引擎按原深度切片（FB/HS 8mo、VCP 10mo、pullback 2y），不再 stage1/stage2 兩段抓。
- **統一預設前復權**（修復原 FB/VCP/HS 不復權把除權當波動的問題）。要回到原口徑：`config/scan_config.yaml` 改 `adjust: raw` 或對單一引擎覆蓋。
- 榜單規則沿用各引擎原門檻（pullback score≥80/conf≥2/SMA200回抽≤2；VCP 分階段最低分；FB/HS 無門檻），去重鍵修正為 `(engine, symbol, direction, pattern, 信號日)`，同股多空兩條不再互吃。
- head-shoulder 原倉 bug 已修（`config` 可關）：主路徑雙頂間隔≥60 根時 `score += LONG_SPAN_BONUS` 引用未定義常數拋 NameError，該股被原流水線靜默丟棄；新流程預設在該處 +0 分並**保留該股**（不臆測獎金數值）。原 11-27 run 榜單全是 fallback 路徑與此缺陷有關。
- head-shoulder 的 30 分鐘確認訊號目前只在詳情顯示歷史欄位，未於 CI 抓 30m（原 enrich 函數保留在模組內，需要的話可接回）。
- nvidia 視覺 LLM 重打分、shelf/line 實驗掃描、Discord 圖卡未遷移。
- **VCP 結構規則（偏離原倉，可關）**：`require_disjoint_contractions`（每段收縮必須從前一段低點之後的高點開始，同一個 swing high 後的多個低點先合併成一段只留最深）與 `require_decreasing_contractions`（第 n 段深度 `d_n ≤ min(d_(n-1)×contraction_decrease_factor, d_(n-1)−contraction_min_decrease_pp)`，預設 factor 0.98、min_pp 0.2，確保連 1 位小數顯示都嚴格遞減）。參數在 `config/vcp_params.yaml`，環境變數 `HERMES_VCP_CONTRACTION_DECREASE_FACTOR` / `HERMES_VCP_CONTRACTION_MIN_DECREASE_PP`（見 vcp.py 常數）可覆蓋；關掉即退回原倉語意。同一批 CI K 線複現：234 → 207 筆命中（重疊擋 17、遞減擋 9、兩條同開才擋 1），另 29 筆留榜但收縮序列被修正。
- **箱體畫框規則**：`fake_breakout`/`pullback` 的箱體取「突破(破底)前整理段」的實際 High/Low 包絡，日期跨度上限 `box_max_bars`（預設 60 根，超出保留靠近信號日那段）；帶寬 `< box_min_width_pct`（預設 0.5%）時不画細長條，降級成 hline 窄帶對。`pullback` 的雙箱体兩腳超過 60 根時拆「前箱/後箱」。`head_shoulder` 的籌碼密集區框錨定真正推導窗（`chip_box_bars` 預設 30 根，從前是錯掛的 80 根窗）。全部可在 `config/scan_config.yaml` 的 `scanners.<name>` 覆蓋；命中判定與分數未動。
- Windows 保留名（`CON`/`PRN`/`AUX`/`NUL`/`COM1-9`/`LPT1-9`）的 K 線檔寫成 `<sym>~.json`，前端自動 fallback（CI 在 Linux 不會出問題，但本機解壓會壞）。

## 本機跑（可視化驗證用）

```bash
pip install -r requirements.txt
python scanner_worker.py --symbols AAPL,EBAY,TSLA --out output/local/worker_99.json
python combine.py --shards-dir output/local --out-dir site --web-dir web
python -m http.server 8765 --directory site    # 開 http://127.0.0.1:8765
```

注意：Yahoo 對資料中心 IP 友好、對部分家寬 IP 會 429；本機被限流時用離線 pkl 驗證：
`python scanner_worker.py --offline-pkl <shard_01_data.pkl> --symbols ... --out ...`

## 測試

四引擎移植驗證（離線，用原倉 Actions artifact 的 `shard_01_data.pkl`，與原 run 同一份數據，逐檔比對 port 前後命中與數值）：

```bash
python tests/verify_fake_breakout.py    # 154 檔 / 49 命中
python tests/verify_pullback.py         # 241 檔 / 141 命中
python tests/verify_vcp.py              # 309 檔 / 76 命中
python tests/verify_head_shoulder.py    # 154 檔 / 32 命中
```

腳本預設原倉 artifact 解壓在本倉同層的 `..\extracted\<run-id>\`（路徑寫死在腳本頂部，可自行改）；這四個腳本不在 CI 跑，原倉數據也不進本倉。

自建引擎的規則自測（離線，純合成K線＋可選真資料重放，**在 CI 跑**）：

```bash
python tests/verify_momentum.py                       # 動量回調：逐條規則破壞 → 只有那條擋得下來
python tests/verify_chanlun.py                        # 纏論：包含/筆/線段/中樞/背馳 + 三買三賣正反例 + 30 檔隨機結構
python tests/verify_chanlun.py --site ../_scratch/<run>/site   # 另用真 K 線重放全部 hit，驗 marks 契約
```

看板回歸（需 `cd tests/harness && npm i` 装 jsdom）：

```bash
python tests/make_fake_site.py                      # 產假數據到 site/
python -m http.server 8765 --directory site         # 另開一個視窗
cd tests/harness && node smoke.js                   # 假數據 21 項（含第五引擎渲染）

python -m http.server 8765 --directory site         # 真數據跑完掃描後
cd tests/harness && node smoke2.js                  # 真數據（含「五個過濾組／方向欄只能是 做多·做空／動量資料 N 筆→榜上 N 列」）
```

`smoke.js` 只對 `make_fake_site.py` 的假數據有效（會覆蓋 `site/data`，跑完請重新 `combine.py`）；`smoke2.js` 對真實掃描產物有效。

單檔版與画框品質（改掃描器/前端後必跑）：

```bash
node smoke3.js site/board-standalone.html        # 單檔版：內嵌解壓、圖層開關、量能標線 16 項
python tools/check_marks_quality.py site/data/results.json   # 細長條/過寬框/VCP 框重疊與非遞減 需全 0
python tools/replay_from_site.py --site <舊site> --out output/replay --shards 6   # 用快取 K 線重跑四引擎（不抓網路）
python combine.py --shards-dir output/replay/shards --out-dir site_new --web-dir web --stamp replay
python tools/render_marks.py --site site_new --symbols RXO,OLLI,OSIS --out _scratch/chk  # matplotlib 畫出 marks 核對
```

`replay_from_site.py` 是開發/預覽路徑（股票池與流動性改由快取 K 線自己算），命中數只作 marks 比對參考，別拿來解讀榜單。

Workflow 離線校驗（改完 yml 必跑，避免推上去後 dispatch 直接被拒）：

```bash
python tools/check_workflow.py          # YAML 結構 / 表達式 / step id 交叉檢查
```

## 疑難排解

- Actions 頁點 Run workflow 出現「Workflow dispatch failed — Workflow could not be run」：這句是套殼訊息，真正原因只有 REST API 會回。跑 `python tools/gh_diag.py --owner <OWNER> --repo <REPO> --dispatch`（先 `$env:GH_PAT=...`）會打出倉庫可見性、分支、該分支上 scan.yml 的實際內容、Actions 權限、workflow 註冊狀態與 dispatch 的原始錯誤；失敗 run 用 `python tools/gh_run_log.py --owner … --repo … --run <號>` 看每个 step 的結論。
- **真元凶（本專案踩過）**：`workflow_dispatch` 的選項鍵是 **`options`**，不是 `choices`。寫成 `choices` 時 GitHub 不報語法錯、workflow 狀態照常 active，只是把那個 input 的允許值清單留空 → 任何值都被拒 `422 Provided value '…' for input 'run_mode' not in the list of allowed values`，UI 只顯示上面那句套殼訊息。`tools/check_workflow.py` 現在會擋：`type: choice` 缺 `options`、`default` 不在 `options`、出現 `choices` 等未知鍵。
- 另兩個小坑：表達式點取不能帶連字號（`${{ steps.x.outputs.page-url }}` 會被當減號 → `Unrecognized named-value: 'url'`；`actions/deploy-pages` 的輸出是底線 `page_url`）；用 API 打 dispatch 時 inputs 的值必須是**字串**（`"18"`，不是 `18`）。
- Pages 步驟紅但掃描已成功：`Setup Pages` 失敗代表倉庫 Settings → Pages → Build and deployment 要選 `GitHub Actions`；不想發 Pages 就把 input `publish_pages` 關掉（預設 off），看板改從 run 的 artifact `us-all-scanner-<run_id>`（含 `site/`）下載，解壓後 `python -m http.server 8765 --directory site`。
- `workflow_dispatch` 只認「下拉選的那個分支上存在的 workflow」。本倉本地分支是 `master`，推之前先 `git branch -M main`，或在下拉選 `master`。

## 2026-12-14 這一版（審計修復 + 台账 + 出樣本回測 + 多引擎共振）

對整倉做了一次逐檔審計（README/CONTRACT/workflow/run_all/make_shards/worker/hermes_core/
momentum_lib/combine/六個 scanner/web/post_to_discord/auto_blacklist/deploy_pages/tests）。
下面只列「結果會變」的那些，順序＝嚴重度。

### A. 會直接影響信號正確性的（已修）

1. **黑名單曾把限流當退市，一整批 120 檔會被永久拉黑**（`scripts/auto_blacklist.py` 重寫）。
   yfinance 被限流時不拋例外、只回空 DataFrame，舊 `_kind` 一律記 `empty`，於是「這輪抓不到」＝「退市」。
   現在：`download_daily` 會在「整批 >1 檔全空」時把缺失檔記成 **`error`**（單檔明確 `Missing` 才記 `empty`）；
   auto_blacklist 只在 `empty` 時計數、要**連續 `blacklist.confirm_runs`（預設 2）輪**才真的寫進
   `config/exclude_symbols.txt`、單輪最多 `max_new_per_run`（5）、單輪候選比例 > `max_ratio_per_run`（5%）
   直接判定「限流風暴」只警告不計數。中間態 `data/blacklist_pending.json` 隨 repo 提交，可人工審；
   已恢復報價的會自動移出。`--dry-run` 可先看會加誰。
2. **`smoke_200` 其實是「每片 200 檔」**，18 片時等於全量跑（`scripts/make_shards.py`）。
   改成全域截斷：`--max-symbols` 在 make_shards 就把 union 砍到 N 檔，`shard_meta.json` 記
   `union_before_trunc`／`max_symbols`／`shard_sizes`。smoke 現在真的是 200 檔。
3. **沒有任何數據新鮮度／覆蓋率校驗**（[`combine.py`]、`scripts/coverage_check.py` 新增）。
   - `asof` 不再取「所有 K 線的最大日期」，改成 `last_dates` 的**眾數**（`meta.as_of_basis = mode`），
     並算 `meta.stale_days`；看板標題在 `stale_days ≥ 3` 時顯紅字「數據落後 N 天」。
   - `meta.coverage = downloaded_symbols / expected_symbols`，`expected` 由 shard 清單算，不再由命中數猜。
   - `scripts/coverage_check.py` 是硬閘：讀 `shard_meta.json` + 每個 worker JSON，總覆蓋率 < `coverage.min_total`
     （0.80）或任一片 < `coverage.min_shard`（0.50）或 worker 檔數不符 → `::error::` 且 exit 1；
     `run_all.sh` 接住（`HERMES_COVERAGE_STRICT=0` 降級成只在 log 警告）。
   - **worker 半途失敗不再無聲出榜**：`run_all.sh` 每片 `timeout worker.timeout_seconds`（1500s）並寫 `worker_XX.rc`，
     124/非 0 直接 exit 1，後面覆蓋率閘是第二道。
4. **K 線深度被其中一個引擎綁死**（`scanner_worker.py`）。
   下載深度仍取各引擎最大值（bottom_base 要 5y，否則 2 年前的頂看不到），但**各引擎切片的深度獨立**：
   `config.kline_period`（預設 `2y`）只決定寫給前端的 `data/klines/*` 與 `last_dates`，
   不再因為 bottom_base 要 5y 就把全站 K 線都推到 5y（那是 3 倍流量與 3 倍前端體積）。
   worker 輸出多了 `kline_period` 與 `last_dates`（取 top 8 個交易日與檔數）。

### B. 口徑與一致性（已修）

- **`config.enabled` 現在真的有效**：`core/registry.py` 是引擎唯一真源，`scripts/list_scanners.py` 印出
  config 啟用的引擎，`run_all.sh` 用它組 `--scanners`，worker 的預設值也走同一個函式。以前 CI 是寫死清單，
  yaml 關掉等於沒關。
- **前端不再硬編碼引擎順序／標籤**：`web/index.html` 從 `meta.scanner_order` / `meta.scanner_labels` 覆蓋
  `SC_ORDER`／`SC_LABEL`（舊產物沒有 meta 時仍用內建 fallback，不會白板）。2026-12-02 那種「新引擎在看板消失」
  不會再發生。
- **跨引擎分數不可比**：新增 `score_pct`＝同引擎榜內百分位（0–100），前端詳情卡顯示，台账用它分桶。
  原始 `score` 不動（各引擎門檻仍是原口徑）。
- **`rel_to_benchmark` 對不上基準日時退化成絕對收益**（`core/momentum_lib.py`）：以前基準缺當天就走絕對報酬，
  等於把兩種尺規混進同一個排名。現在對不上就 `None`（前端/榜單顯示 `—`），且基準先截到個股最後一根之前，防未來值。
- **同股多空衝突以前沒有標記**：combine 新增 `conflict` / `conflict_engines`（同代號、反方向、信號日相差
  ≤ `confluence.window_days`），看板 pattern 欄會出「衝突」徽章。
- **去重鍵借用 `pullback_date`**：momentum 與 bottom_base 現在都自己寫 `dedup_key`
  （`mom:{波段序}:{回調低點日}`、`bb:{base起點}:{信號日}`），combine 落回 `dedup_key or pullback_date or event_date`。
- **momentum 的死代碼與恆真判斷**：刪掉未使用的 `pb_low_pos`；`trigger` 以前是 `max(pb_high, price)`
  導致「已觸發」恆為真（price 永遠 ≥ 自己）→ 拆成 `trigger_level = pb_high`（判斷用）與 `trigger`（算 RR 用），
  `triggered = price ≥ trigger_level × 0.999`，detail/levels 都多了 `trigger_level`。
- **bottom_base 用了不在色彩枚舉裡的 `"risk"`**（前端只認 support/resist/fib/stop/target/structure/trigger/note）
  → 止損標記改 `stop`，不再落回預設色。
- **combine 重複序列化 `detail.momentum`**：`h.momentum` 已有一份，detail 裡那份整段刪掉（results.json 直接瘦一圈）。

### C. 多引擎共振（新）

同一代號、同方向、信號日相差 ≤ `confluence.window_days`（預設 3 個日曆日）的**不同引擎數**：

- 每筆 hit 多了 `confluence_count`（含自己，最小 1）、`confluence_engines`、`detail.confluence`，
  以及反向的 `conflict` / `conflict_engines` / `detail.conflict`。
- `meta.confluence_hits` / `meta.conflict_hits` 給 Discord 摘要與台账用。
- 看板：榜單 pattern 欄出「共振×n」徽章（tooltip 列引擎名），hero 的 `lv` 與詳情卡也顯示；
  `combined_top.md` 多一欄「共振」。
- 純函式 `combine.annotate_confluence()` 有單測（`tests/verify_combine.py`，17 項）。

### D. 信號台账 + 自動戰績（只寫 repo，不上看板）

`scripts/ledger.py`（`update` / `report`）：

- `data/ledger/signals.jsonl`：每輪把新信號append進去，內容不可變，按 `(signal_date, id)` 排序重寫；
  `data/ledger/outcomes.json`：每輪重算／續算每筆的前瞻表現。
- `data/ledger/klines/<SYM>.json`：跨輪累積的 K 線快取（上限 750 根）；重疊末日收盤漂移 >0.5% 就整檔替換
  （復權調整後會漂），否則只追加新根。
- 口徑：基準＝**信號日收盤**，報酬按方向調整（做空取負），`r5/r10/r20`、MFE/MAE、逐根檢查止損/目標誰先到
  （同一根算止損，保守）；`status = open | matured`，未到期不計入勝率。
- `report.md` 分組：總覽、按引擎、**按共振數（1／2／3+）**、**按 `score_pct` 桶（<50／50–75／75–90／90–100）**、
  按 `rank_pct` 桶、按流動性分帶、按方向、按信號日（最近 40 天）；每格給勝率＋平均/中位報酬＋Wilson 95% CI，
  `n < 10` 標「⚠ 低樣本」。
  這正好回答「分數高、共振多的成功率與報酬是不是真的比較高」——看 `by_score_pct` 與 `by_confluence` 兩張表。
- `run_all.sh` 在 combine 之後自動 `ledger.py update`（`HERMES_LEDGER=0` 可關）；workflow 有一步
  `Commit signal ledger` 把 `data/ledger` 變更 commit 回 repo。看板完全不讀它。

### E. 出樣本回測（`tools/walkforward.py`）

目的：把「看著歷史調參」的影子去掉。做法是把 production 的 `scan_symbol` 按 as-of 逐日重跑，只收
`signal_date == asof` 的信號，再往後看 `--horizon` 根算報酬：

```bash
python tools/walkforward.py --source site --step 5 --horizon 20 --holdout-from 2026-06-01 \
       --cost-bps 20 --out output/walkforward
```

- 進場＝次日開盤（不是信號日收盤，避免用當根資訊），出場＝horizon 後收盤，來回各扣 `--cost-bps`；
  同時給 MFE/MAE 與止損/目標先觸；未到期記 None 不進統計。
- `--holdout-from` 切成 `in_sample` / `out_of_sample` 兩段分開統計——**參數只能在 in_sample 上看**，
  報表首行印 caveat（倖存者偏差、復權、停牌）。
- 輸出 `events.csv` / `summary.json` / `report.md`。
- 已知限制：`--source site` 只有 `kline_period`（2y）的 K 線，bottom_base 的 5y 視窗在回測裡只有 2y；
  要嚴謹評估它得用 5y 快取（台账的 `data/ledger/klines` 會逐輪累積）。報表已寫明。

### F. 工程加固

- **每一片都 timeout**：`worker.timeout_seconds`（1500）＋ `worker_XX.rc`，超時 exit 1，不再讓一片卡死整輪。
- **覆蓋率斷言**：見 A-3。
- **結構瘦身**：`core/registry.py` 單一真源；`detail.momentum` 去重；`build_kline` 從 `iterrows` 改 numpy 向量化
  （2 年 × 每檔一次，18 片累積下來是分鐘級差異）。
- **測試進 CI**：workflow 新增 `Fast offline checks`，跑 `check_workflow.py`、`verify_momentum.py`、
  `verify_bottom_base.py`、`verify_ledger.py`、`verify_walkforward.py`、`verify_combine.py`。
- 新增 `config/scan_config.yaml` 段：`kline_period`、`confluence.window_days`、`coverage.min_total|min_shard`、
  `worker.timeout_seconds`、`blacklist.confirm_runs|max_new_per_run|max_ratio_per_run`、`ledger.horizons|outcome_window`。

### G. 這一版明確沒做（記錄在案，別再重複問）

- **盤中半根 K 線**：盤中跑會把當日未收盤的 bar 當完成 bar 判定形態。這需要一個「現在是不是收盤後」的閘
  （時區＋交易日曆＋`--allow-intraday` 覆蓋），會改變現有排程語意，先不動。
- **失敗發 Discord 告警**：目前失敗就紅在 Actions 頁，沒有主動通知。
- **股票池月度自動刷新**（`update_symbol_universe`）：`data/universe_a` 的本地快照停在 2026-07-09，
  CI 靠 checkout `ogtyik/data-share` 覆蓋，所以線上不受影響；本地快照只當離線備援，
  離線跑之前建議先手動同步（行數/口徑與線上不同源）。

## 2026-12-14（二）單一真源池：只留 ogtyik/data-share

### 為什麼改

US 池原本從**兩個**上游倉取：`ogtyik/data-share`（A）與 `cybergpxsee/data-share`（B），
兩者跑同一套 updater、同一份 manifest rules，僅時間差 26 分鐘。2026-12-01 那一輪：

| | A | B |
|---|---|---|
| 池子 | 912 | 807 |
| 交集 | 750 | |
| A 獨有 / B 獨有 | 162 / 57 | |
| 並集 | 969 | |

A 獨有的含 `XOM`、`TMO`、`WFC`、`VZ`、`UBER`、`SPGI`、`UNP`、`SYK`、`TJX`；B 獨有的含 `GOOGL`、`GILD`。
兩邊的獨有名單在字母序上都是**連續 50 檔一段**——正是上游 `filter_by_market_cap_and_price_shard()`
裡 `batch_size=50` 整批取數失敗被靜默吞掉的形狀。也就是說：**兩個倉的差異不是口徑差異，是隨機丟檔**。

掃描器再對兩池取並集，等於用「另一邊的隨機缺失」去補「這一邊的隨機缺失」，看起來更全，但每月缺哪 162 檔完全不可復現。

### 這一版改了什麼

- `.github/workflows/scan.yml`：只 checkout `ogtyik/data-share`；原本的
  `cp ... || true` 靜默降級改成硬閘——目錄不存在、`manifest.json` 缺失、或落池後
  `us_symbols.csv` 行數不在 300–3000，一律 `::error::` 退出。
- `config/scan_config.yaml`：六個引擎的 `pool` 全部改成 `universe_a`（原本 pullback / head_shoulder
  用 `universe_b`，momentum / bottom_base 用 `universe_a+universe_b` 聯集）。
- `core/registry.py`：預設 pool 全部 `universe_a`。
- `data/universe_b/` **已刪除**（2026-12-14 清理；`scanner_worker.py` 仍認得 `universe_b` 這個鍵，
  屬相容路徑，真要用得自己放檔案，但沒有理由再用）。
- `docs/CONTRACT.md`：股票池一節改成單一真源 + 落池斷言。

### 影響

- CI 池規模不變（約 900 檔），但成分從「A∪B 隨機並集」變成「A 單池」，可復現。
- 本機/離線仍讀 `data/universe_a` 的 **2026-07-09 快照**（舊口徑、可用 3,126 檔），與線上不同源；
  要跑真實口徑請把上游 clone 到本地再用 `--universe-dir` 指過去。
- 上游側的口徑與記帳修復（ETF 開關、門檻進 `config/universe.yaml`、取數三分類、漏斗斷言、兩輪確認）
  在 data-share 倉 2026-12-14 那一版，與本倉解耦。
