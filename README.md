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
curl -s -X POST \
  https://api.github.com/repos/<OWNER>/us-all-scanner/actions/workflows/scan.yml/dispatches \
  -H "Authorization: Bearer <PAT（repo scope 即可）>" \
  -H "Accept: application/vnd.github+json" \
  -d '{"ref":"main","inputs":{"run_mode":"full"}}'
```

Actions 页手动 Run 也可以，inputs：`run_mode`（full / smoke_200）、分片數（默認 18）、併發（6）、日線深度（2y）。

## 看盤

`https://<OWNER>.github.io/us-all-scanner/`

- 左側勾選要看哪幾種形態（大類＋子形態）、方向、流動性分帶、近 N 日、最低分數、代碼搜索。
- 中間排行榜（表頭可排序），點一行 → 右側日線圖。
- 圖上標記：假突破壓力/支撐線與雙頂（雙底）連線、0.618 線、雙底/頭肩形態圈選與頸線、回調買賣點、VCP 每次收縮的日期區間與深度%、pivot 線、chip/flat 區、止損與目標參考線、MA200、成交量。可切換 3/6/12/24 個月窗口、開關標記。
- 同一股被多個引擎命中時，圖上方 tab 切換。

## 口徑（與原四倉的差異，重要）

- **抓數只做一次**：每檔抓 2 年日線，各引擎按原深度切片（FB/HS 8mo、VCP 10mo、pullback 2y），不再 stage1/stage2 兩段抓。
- **統一預設前復權**（修復原 FB/VCP/HS 不復權把除權當波動的問題）。要回到原口徑：`config/scan_config.yaml` 改 `adjust: raw` 或對單一引擎覆蓋。
- 榜單規則沿用各引擎原門檻（pullback score≥80/conf≥2/SMA200回抽≤2；VCP 分階段最低分；FB/HS 無門檻），去重鍵修正為 `(engine, symbol, direction, pattern, 信號日)`，同股多空兩條不再互吃。
- head-shoulder 原倉 bug 已修（`config` 可關）：主路徑雙頂間隔≥60 根時 `score += LONG_SPAN_BONUS` 引用未定義常數拋 NameError，該股被原流水線靜默丟棄；新流程預設在該處 +0 分並**保留該股**（不臆測獎金數值）。原 11-27 run 榜單全是 fallback 路徑與此缺陷有關。
- head-shoulder 的 30 分鐘確認訊號目前只在詳情顯示歷史欄位，未於 CI 抓 30m（原 enrich 函數保留在模組內，需要的話可接回）。
- nvidia 視覺 LLM 重打分、shelf/line 實驗掃描、Discord 圖卡未遷移。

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
