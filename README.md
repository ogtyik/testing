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

`post_discord` 預設 **on**。有三種結果，依序自動選擇：有 Pages 連結 → 只發連結；沒連結但有單檔 → 發附件；兩者都沒有 → 只發榜單文字，並提示去 run 的 artifact 下載。

1. `site/board-standalone.html` — **單檔版，雙擊就能看**（需 `build_standalone=on`；資料以 zlib+base64 內嵌、前端 `DecompressionStream` 解壓，不需要任何伺服器）。
2. `site/start_board.bat` — 雙擊起本地伺服器並開瀏覽器（`combine.py` 每次都會產生）。
3. `site/index.html` — 需要外部 `data/`，**直接雙擊會是空白頁**（瀏覽器在 `file://` 擋 `fetch()`），要搭配 `python -m http.server 8765 --directory site`。

注意：Pages 是公開的，`data/results.json`、`data/klines/*` 裡就是榜單與 K 線，任何拿到連結的人都讀得到。要只有自己能看，就得用附件路線或付費方案的訪問控制。

- 左側勾選要看哪幾種形態（大類＋子形態）、方向、流動性分帶、近 N 日、最低分數、代碼搜索。
- 圖表上方「**圖層**」可單獨開關：0.618／支撐壓力線／形態框與雙頂雙底連線／回調買賣點／止損目標／突破觸發／日期註記；另有 MA200、20 日均量線、箱體量能著色三個開關。
- 圖上只顯示短標籤，完整標記清單與數值列在詳情卡（含每個箱體的「區間高/低、跨 N 根、寬 x.x%」）。
- **成交量區間**：20 日均量線＋與箱體/整理段對齊的虛線框；詳情卡列出每個箱體的「區間均量 / 前 20 根均量 / 倍數 / 量縮或量增」判讀（<0.8× 記量縮、>1.2× 記量增）。
- 同一股被多個引擎命中時，圖上方 tab 切換。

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
