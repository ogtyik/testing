# us-all-scanner — 美股形態掃描四合一 + Pages 看板

把原本四個獨立倉的掃描器合併成一個倉庫、一次抓數、四個形態引擎，結果統一輸出到
GitHub Pages 的互動看板（勾選形態、排行榜、日線 K 線帶形態標記）。

| 引擎 | 原倉 | 形態 |
|---|---|---|
| `scanners/fake_breakout.py` | us-fake-breakout-scanner | 假突破確認（做空）／破底翻確認（做多） |
| `scanners/pullback.py` | US-pullback-scanner (retest_scan) | 破底翻回踩提醒（做多）／破頂翻回抽（做空鏡像） |
| `scanners/vcp.py` | VCP-Scanner | VCP 波動收縮／杯柄（含收縮次數與每次深度） |
| `scanners/head_shoulder.py` | head-shoulder | 雙頂→破底翻→回調買點（+fallback）／雙底→假突破→回調賣點（+fallback） |

## 一次部署

1. GitHub 新建空倉（例：`us-all-scanner`），把本目錄 push 上去（`git init && git add . && git commit && git remote add ... && git push -u origin main`）。
2. 倉庫 **Settings → Pages → Build source 選 `GitHub Actions`**（workflow 已含 deploy 步驟，無需其他設定）。
3. 股票池沿用兩份共享倉（public）：`ogtyik/data-share`（fake_breakout、VCP）與 `cybergpxsee/data-share`（pullback、head-shoulder），workflow 執行時自動 checkout 注入；倉庫內 `data/universe_a|b` 是原倉的離線備援。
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
- **顯示用語**（榜單／看板／Discord 附件；只套 production，`legacy` 逐欄對照原倉的路徑不改，所以 fidelity 不變）：
  | 舊 | 新 |
  |---|---|
  | `破顶翻回抽提醒（做空镜像）` | **假突破回抽提醒（做空）**（破頂翻的叫法改成假突破） |
  | `打钱位` | **獵殺流動性** |
  | `獵人 2B 口徑` | `2B 口徑`（顯示文字不再出現課程／系統來源字樣） |
  | 共振次數的單位「線」 | 「**種**」 |
  `tests/harness/smoke2.js` 有回歸斷言：榜單與看板文字（pattern／logic／zone／marks label／levels.targets label）殘留 `破顶翻|破頂翻|打钱位|打錢位|獵人|猎人|JLAW|hunter` 必須為 0，做空回抽提醒全部是 `假突破回抽…`，且「獵殺流動性」標籤確實出現；`tools/check_neck_assert.py` 已認得改名後的形態名。


## 2026-12-02 下午這一版（第六輪：VCP 的上漲腿要接得上、收縮後的位置要抬高；回調信號日要落在第一次到位；杯柄真的能跑）

### VCP 兩條新規則（你點名 PPLI／CASY／SEIC／EXPE／CVE）
- **規則 3b `require_upleg_from_prev_contraction: true`**：第 n 段收縮的「上漲腿」必須是**前一段收縮之後重新長出來的腿**——腿低那根不得早於前一段收縮低點那根（同一根可以，前一段低點常常就是這條腿的起點），且腿低價格不得低於前一段收縮的低點。
  - PPLI：C2 之前用的是 10-30 的 34.79，比 C1 低點 38.07 **還低**（腿從前一段下面長出來）→ 擋。
  - CASY：C2 之前用 9-23 的 574.55，跨過 C1 整段、沿用更早更低的腿；修正後會選 11-02(652.99)→11-16(722.96) 這條當下腿 → 原來的錯腿擋掉。
- **規則 8 `require_rising_contraction_highs: true`**：收縮「之後到的位置」（該段 swing high）要逐段抬高。SEIC 110.00 < 112.15、EXPE 301.21 < 340.83、CVE 33.79 < 34.10 → 全部擋。每段記 `contractions_dated[i].high_rise_pct`。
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

→ 預設暫設 `handle_max_fib_retracement: 0.5` ＋ `handle_max_depth_frac_of_cup: 0.50`，因為淺杯（杯深 10% 上下）的 0.618 線只剩 3–4 個百分點空間，正常柄必定跌破；要回到你原口徑就把這兩個值改成 `0.618` / `0.382`（代價：這個快照 0 筆）。  - 套用上面全部修正後（含「杯底距兩沿各 ≥12 根」搬到配對階段檢查）實測：752 檔 liquid 樣本 → **杯柄 1 筆 = MWA**：左沿 2026-08-25、杯底 2026-10-01（20.83）、右沿 2026-11-05、杯深 18.4%、柄 11-06→11-25 深 7.8%（= 杯深的 0.42）、柄 14 天、分數 94.5、stage 近突破點、距 pivot −6.25%。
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

看板回歸（需 `cd tests/harness && npm i` 装 jsdom）：

```bash
python tests/make_fake_site.py                      # 產假數據到 site/
python -m http.server 8765 --directory site         # 另開一個視窗
cd tests/harness && node smoke.js                   # 假數據 13 項

python -m http.server 8765 --directory site         # 真數據跑完掃描後
cd tests/harness && node smoke2.js                  # 真數據 13 項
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
