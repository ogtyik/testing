# 美股板塊輪動簡報｜GitHub Actions 版

每日由外部 cronjob 觸發 `workflow_dispatch`，在 GitHub Actions 抓行情、算相對強弱與量價信號、
生文字版簡報，並推送到 Discord。排程刻意**不在** workflow 裡（`on:` 只有 `workflow_dispatch`），
因為每日觸發由外部 cronjob 負責。

## 流程

```
build-data        抓 OHLCV（Yahoo → Nasdaq → Stooq 降級鏈）
                  → data/live_input.json（含 data_quality）
render-publish    render_brief.py → brief.txt
                  ai_analysis.py  → brief-final.txt（AI 第二意見，失敗自動降級）
                  post_to_discord.py → Discord
notify-failure    前面任一 job 失敗 → 發一條「本輪沒有簡報」的提醒
```

## 快速開始

```bash
# 本機跑一次（.cache 会把抓到的日線存 60 天，重複渲染不再打網路）
python3 scripts/build_market_data.py --output data/live_input.json --cache-dir .cache
python3 scripts/render_brief.py --input data/live_input.json --output output/brief.txt
python3 scripts/ai_analysis.py --data data/live_input.json \
        --brief output/brief.txt --output output/brief-final.txt   # 沒金鑰會原樣輸出
pip install -r requirements-dev.txt && python -m pytest -q          # 24 個測試，不打網路
```

需要的 Secrets：

| Secret | 用途 | 沒設定的結果 |
|---|---|---|
| `DISCORD_WEBHOOK_URL` | 推送簡報 | 不推送，但在行動頁摘要標明「未推送」 |
| `NVIDIA_API_KEY` | AI 第二意見 | 自動降級，只出規則引擎簡報 |

## 目錄

```
config/assets.yaml       大類資產群、symbol → assetclass 對映
config/sectors.yaml      核心/主題板塊定義、category、dedup_group（相關性去重保底分組）
config/thresholds.yaml   所有門檻、來源鏈與時間預算、資金流向判定門檻
scripts/providers.py     來源降級鏈 + 併發抓取 + 熔斷 + 時間預算 + 快取
scripts/volume_analyzer.py  量價/OBV 計算（純計算，不做網路）
scripts/build_market_data.py  抓取 → 相對強弱 → 資料品質 → live_input.json
scripts/generate_narrative.py 規則引擎文案（headline / macro_headline / interpretation）
scripts/render_brief.py  Jinja2 渲染文字版簡報
scripts/ai_analysis.py   NVIDIA NIM 獨立第二意見（任何失敗都降級）
scripts/post_to_discord.py  Discord webhook（embed / plain / file）
templates/brief.j2       版面
tests/                   24 個離線測試，守著修過的 bug 不回來
```

## 欄位口徑（重要）

| 欄位 | 意義 |
|---|---|
| 漲幅 | **相對 SPY** 的單日超額報酬 |
| 絕對 | 該標的本身的單日漲跌 |
| 5日 / 20日 | 相對 SPY 的 5 日／20 日超額報酬（**數字**） |
| 短期 / 中期 | 狀態詞（見 `docs/status-glossary.md`） |
| 連續性 | 連續**跑贏 SPY** 的天數，不是連續上漲 |

廣度（幾升幾跌）一律用「絕對」計數；結構（誰領漲）用「相對」。舊版把兩者混用，
所以出現過「防禦避險」標題旁邊印「核心板塊擴散（9升/2跌）」的自相矛盾。

## 資料來源與降級

`config/thresholds.yaml → sources`：

- `order: [yahoo, nasdaq, stooq]`。本機實測：Nasdaq 單檔常要 8–11 秒且偶發 read timeout，
  Yahoo 帶瀏覽器 UA 約 1 秒。
- **Yahoo 需要瀏覽器 `User-Agent`**：用預設 UA 打 `query1.finance.yahoo.com/v8/finance/chart/SPY`
  會回 **404**，帶 UA 回 200 與 64 根日線。「Yahoo 連不好」很多时候是表頭問題，不是斷線。
- **HTTP 200 但沒有這個標的**（Nasdaq 對 `IBIT`/`HDRO`/`FIVG` 就是 `rows=0`）視為「來源缺檔」，
  立刻換下一個來源，**不重試**；只有連線類錯誤才重試。
- 某來源連續 `circuit_breaker_errors` 次連線失敗 → 熔斷，後續標的直接用備援來源。
- 全域 `global_budget_seconds`（預設 360s）：超過就用已抓到的資料出報，缺的寫進 `data_quality`。
  舊版 30s timeout × 3 次重試 × 47 檔的最壞情況會把整個 job 拖爆。
- 跨來源時最後交易日可能不同（例如 Nasdaq 的 SPY 停在 11-25、Yahoo 的 IBIT 到 11-27）：
  較新的來源會被截到基準日；落後基準超過 `cross_source_max_date_gap_days` 的標的會被排除。

目前已知三個來源都拿不到的標的：`HDRO`（氫能）、`FIVG`（5G）、部分時段 `BOTZ`。
它們會出現在簡報的「本次資料狀況」區塊，不會靜默消失。要嘛換標的，要嘛把它們從
`config/assets.yaml` 移除。

## 資料品質看得見

`live_input.json` 的 `data_quality` 區塊 + 簡報開頭的「🧾 本次資料狀況」+ 行動頁的
「📦 資料品質」摘要，會列出：缺檔、日期對齊排除、相關性去重移除、大類群缺少、
預算跳過、抓取耗時、各來源使用了幾檔。

`report_date` 距今超過 `report.max_report_age_days`（預設 4 天）時，build 会以退出碼 3 中止，
避免休市日照樣生一份「看起來像今天」的簡報。真的要在休市日出報就加 `--allow-stale`。

## AI 第二意見

`ai_analysis.py` 把純數據（不含規則引擎結論、不含 `_` 開頭內部欄位）送給 NVIDIA NIM
（OpenAI 相容介面、streaming、thinking）。三層防護：

1. prompt 明確列出「數據裡沒有的東西」（均線、大盤點位、美債殖利率、VIX 現值、新聞事件），
   並禁止引用；
2. 輸出後做離線檢查，引用了未提供指標的行會被過濾掉並在 log 記錄（舊版只靠 prompt 一句
   「不得編造」，結果還是寫出「SPY 5/20 日均線」「殖利率下行」這種無法驗證的內容）；
3. 太短或全被濾掉 → 整個 AI 段落不插入，保留原簡報。

未設 `NVIDIA_API_KEY` / 沒裝 openai / 連線失敗 / 401/402/403/404 / 限流 → 一律降級，
退出碼 0，工作流不會紅燈；行動頁會標明「AI 第二意見本次未啟用」。

## Discord

`post_to_discord.py`，預設 `--mode embed`：

- 舊版 `MAX_EMBEDS=10` 會**靜默丟掉**排不進去的區塊（11-25 那份簡報切出 17 個 section，
  太空/國防、元宇宙、水資源、連續性、交易解讀、風險提示全部不見）。
  現在超過 10 個 embed 會自動分成多則訊息，永不靜默截斷。
- 表格段落保留 ```text 圍欄，在 Discord 裡是等寬字體，才不會歪掉。
- webhook 從環境變數 `DISCORD_WEBHOOK_URL` 讀取，不放在命令列（避免 secret 進程序參數）。
- 另有 `--mode file`（上傳完整文字檔）與 `--fail-note`（失敗提醒）。

## 排程（外部 cronjob）

workflow 本身不加 `on.schedule`。外部排程呼叫的方式（用 GitHub App/ PAT 皆可）：

```bash
curl -X POST \
  -H "Authorization: Bearer $GITHUB_TOKEN" \
  -H "Accept: application/vnd.github+json" \
  https://api.github.com/repos/<owner>/<repo>/actions/workflows/run-brief.yml/dispatches \
  -d '{"ref":"main"}'
```

建議在美股收盘後、隔日亞洲盤前觸發（UTC 01:00–01:30，即台北 09:00–09:30 左右），
避開來源當日資料尚未收盤的時段。GitHub 自己的 schedule 在高峰時段會延遲甚至跳過，
用外部 cron 打 dispatch 反而比較可控 —— 這也正是現在的做法。

## 已知限制

- 漲幅類數字全部是「相對 SPY」，不是絕對報酬；大盤整體漲跌要看「絕對」欄與廣度。
- `VIXY` 是期貨 ETN，有展期損耗，只用它的變動方向，別用它的水準。
- 相關性去重會移除高度共線的主題（例如 SOXX/SMH 相關性 0.99，留 20 日動能較強的一檔）；
  `sectors.yaml` 的 `dedup_group` 保證同一子題材不會被全部移除。
- 簡報與所有解讀僅反映相對表現與量價跡象，不構成投資建議。
