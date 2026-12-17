# 港股板塊輪動簡報｜GitHub 自動執行模板

這是一個可直接上傳到 GitHub 的最小可運行模板，用於：

- 在 GitHub Actions 自動生成手機版港股板塊輪動簡報
- 在 GitHub Actions 生成**單頁互動 HTML 報告**（美股板塊輪動簡報同一套格式風格），
  並推送到另一個開了 GitHub Pages 的倉庫（自訂域名 `hksector.geminix.ccwu.cc`）
- 支援手動執行（`workflow_dispatch`；如需自動排程見下文「內建 GitHub Actions 行為」）
- 生成固定寬度對齊的文字版簡報
- 可上網抓取 Yahoo Finance + akshare（東方財富南向資金）+ HKEX / 東方財富南向持股資料後自動分析
- 可選擇把結果發送到 Discord Webhook
- 自動保存 `brief.txt` / `live_input.json` / HTML 報告為 GitHub Actions artifact

## 目錄

- `.github/workflows/run-brief.yml`：文字版簡報工作流
- `.github/workflows/run-rotation-html.yml`：HTML 報告工作流（生成＋推 Pages 倉）
- `scripts/build_market_data.py`：抓取港股數據並生成 JSON
- `scripts/render_brief.py`：根據 JSON 資料生成簡報
- `scripts/post_to_discord.py`：可選的 Discord webhook 發送器（embed／純文字／檔案／失敗提醒）
- `scripts/hk_kline.py`：港股日K抓取降級鏈（共享模塊，掃描器用；yfinance→Yahoo→騰訊→東財）
- `scripts/build_etf_universe.py`：ETF 股票池構建器（月更，港股通ETF前10大持股去重）
- `scripts/momentum_scanner.py`：動量排名掃描器（股票池→排名＋個股K線）
- `config/etf_universe.json`：各板塊代表 ETF 配置（12 隻 A股港股通＋可選 HK 靜態條目）
- `data/universe/`：股票池產物（已 commit，CI 構建失敗時做後備）
- `rotation-html/build_report.py`：HTML 報告產生器（讀 live_input.json＋補抓日K）
- `rotation-html/template.html`：HTML 報告模板（深色終端風，與美股版同一套視覺）
- `CNAME`：Pages 自訂域名（`hksector.geminix.ccwu.cc`），推送時連同 site/ 一起帶過去
- `data/sample_input.json`：示例輸入資料
- `output/`：輸出目錄（執行時生成）
- `docs/status-glossary.md`：狀態詞庫規格
- `docs/template.md`：最終固定模板
- `docs/etf-universe.md`：港股通 ETF 股票池研究筆記（查證結果＋缺口分析）

## 港股板塊輪動 HTML（run-rotation-html.yml）

`rotation-html/build_report.py` ＋ `template.html` 生成單頁 HTML（深色終端風，與美股版一致；
圖表經 jsdelivr CDN 載入 ECharts，離線打開時表格與文字仍完全可讀，唯圖表缺席）：

- **總結區**：規則式市場定性（核心板塊廣度→擴散/收斂/分化＋北水方向→進攻/防守/輪動/中性印）
  ＋一句話總結＋交易解讀＋關鍵數據卡（核心升跌、北水當日/3日/20日、最長連跑贏）
- **輪動區**：核心/主題板塊 20 日相對強弱對比圖，點任何一行展開**該板塊 4 股籃子 vs 2800.HK（盈富）走勢**
  （1 年 K 線窗，可切 3 個月；籃子＝等權、各股獨立歸一後平均，停牌日沿用最後收市價）
- **北水區**：每日淨買額長條圖（近 20 個交易日）＋區間匯總表
- **南向持股區**：1日/5日持股市值變化前五（持股佔比% ≥ 10% 門檻，按增持比排序）
- **連續性**：板塊籃子連續跑贏盈富天數表

數據口徑全部沿用原掃描器（`scripts/build_market_data.py` 的 `live_input.json`）：
漲幅＝相對 2800.HK 超額；HTML 報告另外補抓日K歷史給圖表用。
長假期導致最後交易日距今超過 5 日時，只在頁脚標示「數據可能過舊」，不會令 workflow 報紅。

### K 線來源降級鏈（補抓圖表數據用）

1. **yfinance**（主源，與掃描器同源；前復權 auto_adjust）
2. **Yahoo v8 chart API**（帶瀏覽器 UA）
3. **騰訊 hkfqkline**（qfq 前復權，`gu.qq.com` referer）
4. **東方財富 push2his**（備用源，`fqt=1` 前復權，港股 secid=116.XXXXX）

任何一環連不上都自動降級；全部連不上時 HTML 照常生成（表格＋北水摘要仍在，唯圖表/K區缺席），
不會令 workflow 報紅。K線抓唔到不影響文字簡報。

### build_market_data 降級：yfinance 被 rate-limit 不再報紅

`fetch_histories()` 以前係「一隻抓唔到就 `RuntimeError`」，GitHub 上 yfinance 偶爾會成批回空
（YFRateLimitError），一掛就令成個 run 紅。現在改成三層：

1. `yf.download` 批量成功 → 直接用
2. 批量失敗／個別標的缺 → 逐檔行 `hk_kline.fetch_all` 降級鏈補抓
3. 仍然缺 → 由板塊名單層面剔除（`_drop_missing`），該組板塊整條跳過並印 WARNING

只有**基準股 2800.HK 所有來源都攞唔到**才會擲例外（冇咗佢相對強弱無從計起）。
代價：缺成員嘅籃子會用剩低成員計，籃子成分日與日之間可能唔完全一致，log 會有記錄。

### 基準日口徑：report_date 跟價格，不跟北水

原本 `report_date` 取南向持股日期（T+1 才出）。若價格已到今日、北水仍停昨日，簡報文字會標錯日
（實例：2026-12-14 跑，板塊數字係 12-14，`report_date` 卻寫 12-11）。現在：

- `report_date` = 基準股最後一根 K 線日期（價格基準日）
- 新增 `southbound_date` = 南向持股日期，HTML 北水區塊與文字簡報分開標示

### 推送 GitHub Pages 倉

- 本 repo **唔開** GitHub Pages：生成後把 `site/` force-push 到另一個 public 倉，喺嗰邊開 Pages
- 需要嘅 vars / secrets（Repo → Settings → Secrets and variables → Actions）：
  - `vars.PAGES_REPO`：Pages 倉，格式 `owner/repo`
  - `secrets.PAGES_DEPLOY_PAT`：對該 Pages 倉有 push 權限的 PAT（classic 需 `repo` scope）
  - `secrets.DISCORD_WEBHOOK_URL`（可選）：推送總結 embed＋Pages 根地址純文字鏈接
- `site/index.html` 直接就是最新報告；`site/rotation/` 保留當日存檔
- **CNAME 跟推送樹行走**：源倉根的 `CNAME`（`hksector.geminix.ccwu.cc`）每次推送都會複製進
  `site/`，Pages 倉被 force-push 覆蓋都唔會沖走自訂域名； Pages 倉本身唔需要再設定域名
- Pages 倉設定：Settings → Pages → Source 揀「Deploy from a branch」→ Branch 揀 `main` /`(root)`；
  網域 DNS 把 CNAME 指向 `<owner>.github.io`

### 本地測試

```bash
python -m pip install -r requirements.txt
python scripts/build_market_data.py --output data/live_input.json   # 需能連外網數據源
python rotation-html/build_report.py --input data/live_input.json --summary-out output/rotation-summary.txt
# 本地連唔上行情源都唔緊要：HTML 照出（只用 live_input.json 的表格數據）
# 除錯可加 --no-candles 跳過 K 線抓取
```

## 進階功能（2026-12 新增）

### 南向持股前五：點擊看圖

「南向持股市值變化前五」兩張表的每一行都可以點擊，上方展開該股的 **K 線圖**
（陰陽燭＋成交量＋SMA250，1年／3個月可切）。K 線抓取與板塊圖同一條降級鏈。

### ETF 股票池＋動量排名（月更）

港股本身嘅行業 ETF 冇美股咁全面，所以股票池改用 **A股上市嘅港股通 ETF**：
各板塊揀一隻最具代表性的（12 隻，見 `config/etf_universe.json` 同 `docs/etf-universe.md`
嘅研究筆記），`scripts/build_etf_universe.py` 月更抽取每隻 ETF 前 10 大持股、
去重（約 78 檔）→ `scripts/momentum_scanner.py` 掃 K 線計動量排名 →
HTML 新增「強勢股動量排名」區（超強勢／貼近250日線／完整排名三個 tab＋板塊篩選），
點擊任何一行同樣展開該股 K 線。

- 池檔案 `data/universe/` 已 commit 入 repo：CI 構建失敗時自動降級用 committed 池
- 排名口徑：20R/60R/120R＝相對 2800.HK 超額報酬嘅池內百分位；總Rank = 0.5×20R+0.3×60R+0.2×120R
- workflow 加咗 `skip_momentum` 開關（除錯用）；掃描失敗只係冇動量區，不報紅
- 港股本地 ETF（3117 遊戲等）持股無法程序化核實，config 留咗靜態條目位置，想加就填 `static_holdings`

### 板塊主表（ETF 板塊＋股票籃子補全）＋ETF 陰陽燭

「板塊輪動」區合併成一張主表：**12 個港股通 ETF 板塊在前**（去重），**ETF 冇覆蓋嘅
板塊用龍頭股籃子補在後**（地產／內房／公用／電訊／能源／保險／券商／內銀／航運／物管／
光伏／黃金／遊戲／機器人／光學／中概電商／AI／晶片／CXO 等，共約 33 行）。
去重口徑：籃子板塊名同 ETF 板塊名相同＝視為已覆蓋（科技／消費／汽車／創新藥）；
概念級重疊（醫藥≈醫療健康）不自動合併，避免誤刪。

點擊行嘅圖表：

- **ETF 板塊**：展開該 ETF **自身嘅陰陽燭**（A股代碼，東方財富→Yahoo .SS/.SZ 前復權；
  陰陽燭＋成交量＋SMA250），並有「**疊加 2800 對比線**」勾選項——勾選後右軸叠
  2800.HK 指數化折線（窗口起點=100），直接睇板塊同大盤嘅相對走勢
- **股票籃子板塊**：保留 basket vs 盈富折線圖（同一個勾選項控制盈富線有冇顯示）
- ETF 陰陽燭抓唔到時（來源降級）自動退回 basket 折線，保持可點擊
數據源＝`data/universe/etf_holdings.json`（月更）。

### 延續性 · 三窗一致性（L4）

主表加了「60日相對」一欄，並新增獨立區塊，把 **5／20／60 日三個窗口**的相對 2800 超額
並列，判定七種狀態：

| 判讀 | 條件 | 含意 |
| --- | --- | --- |
| 三窗同向強 | 5/20/60 全正 | 結構性資金流入，回踩可加 |
| 強勢回踩 | 20、60 正、5 負 | 中期仍強，短線歇腳 |
| 中期修復 | 5、20 正、60 負 | 60 日仍負，等確認 |
| 短線反彈 | 只 5 日正 | 未確認，勿追高 |
| 強勢鈍化 | 20 正、5 與 60 負 | 兩個窗口已轉弱 |
| 三窗同向弱 | 全負 | 結構性流出 |
| 方向混雜 | 其餘 | 等窗口收斂 |

為何以三窗取代單一 20 日：實測 2026-12-11 港股，11 個核心板塊有 6 個 5 日與 20 日方向相反
（醫藥 20 日 +7.1% 但 5 日 −1.6%；汽車 20 日 −1.4% 但 5 日 +7.1%），單窗口排名有逾半需交叉驗證。
60 日數值唔靠 live_input，直接由 2 年日K（`RANGE_DAYS=730`）現場重算，零額外網絡成本。

### 誰在貢獻 · 20 日超額歸因（L1）

每個板塊把 20 日超額拆回成員：**板塊超額 = Σ 成員 (rᵢ − r_2800)/n**（等權籃子，n=有數據成員數）。
表內附「廣度」（籃子內跑贏 2800 的成員數／總數）、「最大貢獻／最大拖累」成員、「集中度」
（最大貢獻成員佔全部絕對貢獻比例，越高越靠一兩隻在撐），以及每行一條成員貢獻條
（右＝拉動、左＝拖累，中間為 0 軸）。全部成員貢獻相加＝該行「20日超額」，可自行核對。

### 北水板塊化（L2）：南向持股 × 20 日超額四象限

把東財南向持股全表（每日約 668 檔）按籃子聚合，計 1／5／20 日淨買估算與北水持股佔比：

- 端點：`datacenter-web.eastmoney.com/web/api/data/v1/get`，
  `RPT_MUTUAL_STOCK_HOLDRANKS`（每頁上限 500，兩頁取全）＋ `RPT_MUTUAL_TRADEDATE`（取交易日）
- 淨買估算＝**Σ(南向持股數變動 × 現價)**，用股數變動避開股價波動污染；1 日直接用東財
  `ADD_MARKET_CAP`（當日增持市值）
- 持股佔比＝北水持股市值加權的「佔已發行股份 %」（`HOLD_SHARES_RATIO`）
- 逐交易日快取在 `rotation-html/_cache/sb_hold_YYYY-MM-DD.json`，同一交易日只抓一次
- 每行帶覆蓋率（命中籃子成員／籃子總數），避免「BE 太少仍當全市場」
- 圖＝四象限散點（橫軸 20 日超額、縱軸 20 日北水淨買），右上＝流入且強、右下＝強但資金走、
  左上＝流入未反映、左下＝雙弱；點擊圓點展開該板塊 K 線
- 抓唔到就整區隱藏（向後兼容舊 `live_input.json`）；`--no-southbound` 可跳過

### 突破前 Watchlist（C1–C4）

候選池＝完整排名前 60 ＋ 超強勢 ＋ 貼近 250 日線（約 77 檔），命中 3 項以上入列，最多 20 檔：

- C1 距 250 日線 0–15%（未追高）
- C2 250 日線斜率為正
- C3 排名較 5 個交易日前改善（`RankDelta > 0`）
- C4 量比 ≤ 1.5（未爆量追高）。**注意**：`VolRatio` 是「當日量 ÷ 前 20 日均量」的量比，
  不是波動收縮，所以 C4 定義為「未爆量」而非美股版的「波動收縮」

### K 線來源：新增騰訊源（本地實測必要）

原本鏈是 yfinance → Yahoo → 東財。本地實測 Yahoo 對港股回 403、東財 `push2his` 約 6 次先
成功一次（`RemoteDisconnected`），一旦 2800.HK 抓唔到，整份報告就冇圖。故加入
**騰訊 hkfqkline（qfq 前復權）** 排在東財之前：實測一次成功、730 根齊全。
`rotation-html/build_report.py` 與 `scripts/hk_kline.py` 兩處都加了，鏈變為
`yfinance → Yahoo → 騰訊 → 東財`。另外熔斷閾值由 12 提到 20 次連續失敗，
避免一次網絡抖動就整條源被跳過。

### 工具列行為修正

開報告自動展開首個 ETF 板塊時**不再捲動頁面**（原本會自動向下滾約 380px，令 H1 與總結卡
上半被切走）；只有用戶真正點擊表格行／圖表條才滾到圖表區。

### 今日總結：深化解讀四行（L1＋L2＋Watchlist 回寫）

總結卡原有的「藍本式三段」之下，多了一組 `#sum-deep`：把新算出的深化數據壓成四行短句，
左側色條表示語氣（紅＝風險／琥珀＝資金面／綠＝結構正面）。四行固定順序：

| 行 | 內容 | 資料來源 |
| --- | --- | --- |
| 結構還是短線 | 三窗同向強／強勢回踩／只靠 5 日反彈／已轉弱 各列板塊名 | `persistence` |
| 誰在撐 | 20 日超額第一的板塊＋廣度＋最大貢獻成員；集中度高時附「靠一兩隻」警語 | `contrib` |
| 北水背離 | 有資金但超額為負（錢先到價未到）／有超額但淨賣（價先到錢未到）各一例 | `sb_sector` |
| 突破前 x/y | Watchlist 命中 4 項全中的檔數與前幾隻代碼 | `watchlist` |

只在對應區塊有資料時才出該行，缺資料不會顯示空行或 `None`。文字全部由規則生成，不含預測。

### 四象限散點：四角方向解讀

「北水板塊化」散點的四個角落各有一個固定標籤，直接寫明該象限的意思（顏色跟主題走）：

- 右上 · **流入且強**（淨買為正、超額為正：錢與價同時到）
- 左上 · **流入未反映（錢先到）**（有淨買但超額為負：留意滯後補漲或接了貨）
- 右下 · **強但資金走（價先到）**（有超額但淨賣：靠存量資金拉，後續要看能否補量）
- 左下 · **雙弱**（淨賣＋超額為負：冇故事）

象限歸屬由 Python 端 `_quadrant()` 一次判定寫入 `sb_sector.rows[].quad`，template 只讀不算，
避免前後兩處口徑走樣。

### 動量表排版修正

「強勢股動量排名」的代碼欄改成兩行（`02423.HK` 一行、`貝康-W` 縮小一行），
長股票名（如 `中國生物製藥`）不會再壓到旁邊的「板塊」欄。

### 週報模式

workflow `mode` input：`auto`（週六/日→both）/ `daily` / `weekly` / `both`。
`both` 模式單檔含「簡報／週報」tab：週報 view 有本週總結（5 日滾動文字）＋
5 日相對報酬圖＋強弱排名變化對照表（5 日前→而家，可點擊看 K 線）。

### 數據品質防護

- **北水 sanity check**：筆數過少或單日淨買額峰值偏離常態（>500億）時頁脚標註提示
- **日曆感知 stale 判斷**：threshold 8 個日曆日（覆蓋港股最長自然休市約 5-6 日），
  超過先標「數據可能過舊（或非尋常休市）」，绝不令 run 報紅
- **離線單元測試**：`python tests/test_all.py`（17 個，唔打網絡），守住符號格式、
  fundf10 解析、排名計算、basket 正規化等曾出過嘅 regression

### Pages 倉：append-only archive

推送改為先 clone 現有 Pages 倉再 commit（保留歷史日期 HTML 同 `southbound_top5/`
快照 archive），clone 失敗（空倉）先退化做 force-push。`site/index.html` 永遠係最新報告。

注意：repo 內附連的 `data/live_input.json` / `data/sample_input.json` 是舊格式示例
（沒有 `_day_rel/_rel5/_rel20` 數值欄位與 `southbound_flow_rows`），直接拿去跑 HTML 報告時
強弱圖與北水日圖會降級缺席（表格照常）；在 GitHub 上跑過 `build_market_data.py` 後生成的
`live_input.json` 就齊欄位。

## GitHub 上傳後怎麼用

1. 新建一個 GitHub repo
2. 把本 zip 內容解壓後全部上傳到 repo 根目錄
3. 到 GitHub Repo → `Settings` → `Secrets and variables` → `Actions`
4. 如需自動發 Discord，新增 secret：
   - `DISCORD_WEBHOOK_URL`
5. 如需推送到 Pages 倉，新增 `vars.PAGES_REPO` ＋ `secrets.PAGES_DEPLOY_PAT`（見上文）
6. 到 `Actions` 頁面手動執行 `Run HK Brief`（文字版）或 `Run HK Rotation HTML`（HTML 版）

## 內建 GitHub Actions 行為

- 事件：兩條 workflow 都只有 `workflow_dispatch`（手動執行）
- 執行流程（Run HK Brief）：
  1. 安裝 `requirements.txt`
  2. 從網上抓取 Yahoo Finance + akshare（東方財富南向資金）+ HKEX / 東方財富南向持股資料
  3. 生成 `data/live_input.json`
  4. 生成 `output/brief.txt`
  5. 上傳 `hk-brief` artifact
  6. 如有 `DISCORD_WEBHOOK_URL`，自動發送到 Discord

> 如需自動排程：在 workflow 的 `on:` 加 `schedule: - cron: "10 7 * * 1-5"`（UTC 07:10 ＝ 港股 15:10，
> 平日收市後），或用外部 cronjob 打 `workflow_dispatch` API（美股版做法）。GitHub 自己的 schedule
> 喺高峰時段會延遲甚至跳過，外部 cron 反而比較可控。

## 目前這個模板做了什麼

目前模板會直接用 `scripts/build_market_data.py` 拉取 **Yahoo Finance Chart API + akshare（東方財富南向資金）+ HKEX 南向持股主源 / 東方財富 fallback 排行**，然後輸出：

- **核心板塊**：每個板塊用「1隻龍頭 + 3隻同板塊股票」做平均，再相對 `2800.HK`（盈富基金）計算單日 / 5日 / 20日強弱
- **主題板塊**：每個主題同樣用 4 股籃子平均，再相對 `2800.HK` 計算單日 / 5日 / 20日強弱
- **北水資金流向**：顯示南向資金成交淨買額的 **當日 / 3日累計 / 20日累計 + 連續淨流入天數**
- **南向持股市值變化前五**：先抓取南向持股市值變化為正、且 **持股佔比% ≥ 10%** 的股票，再按 **1日 / 5日 增持比%** 由高到低排序，顯示前五名；表內只保留 **持股佔比%** 與 **增持比%**
- **核心板塊擴散 / 收斂 / 分化**：只用核心板塊漲跌家數判斷，並寫入一句話總結
- **手機版 code block**：只有表格內容使用 code block，保留短欄位方便手機閱讀

## 當前覆蓋範圍

### 核心板塊（11個；每個為4股籃子）
- 科技 `0700 / 9988 / 3690 / 9618`
- 保險 `2318 / 1299 / 2628 / 0966`
- 券商 `6030 / 6886 / 6066 / 2611`
- 內銀 `0939 / 1398 / 3988 / 1288`
- 地產 `0016 / 1113 / 0688 / 0012`
- 公用 `0002 / 0006 / 0836 / 2638`
- 電訊 `0941 / 0728 / 0762 / 0682`
- 能源 `0883 / 0857 / 0386 / 1898`
- 醫藥 `1093 / 1177 / 2269 / 2359`
- 消費 `2319 / 2313 / 0322 / 0151`
- 汽車 `1211 / 0175 / 9868 / 2333`

### 主題板塊（14個；每個為4股籃子）
- 平台互聯網 `9988 / 3690 / 0700 / 9618`
- AI概念 `9888 / 0700 / 1810 / 9999`
- 晶片 `0981 / 1347 / 1385 / 0522`
- 光學 `2382 / 2018 / 1478 / 0285`
- CXO `2359 / 2269 / 3759 / 3347`
- 光伏 `0968 / 3800 / 1108 / 3868`
- 黃金 `2899 / 1818 / 1787 / 3933`
- 航運 `1919 / 0316 / 1308 / 1138`
- 物管 `1209 / 6098 / 6626 / 1995`
- 中概電商 `9618 / 9988 / 1024 / 9878`
- 博彩 `1928 / 1128 / 0027 / 0880`
- 機器人 `1810 / 2015 / 1211 / 0700`
- 創新藥 `2269 / 1801 / 9688 / 9995`
- 內房 `0688 / 1109 / 0960 / 2007`

### 北水資金流向
- 使用 `akshare.stock_hsgt_hist_em(symbol="南向资金")`
- 底層口徑來自 **東方財富南向資金歷史淨買額**
- 輸出四行：`當日 / 3日累計 / 20日累計 / 連續淨流入`
- 金額單位按模板顯示為 `億`
- 方向只顯示：`淨流入 / 淨流出 / 持平 / 連續 / 中斷`

### 南向持股市值變化前五
- **主源：HKEX** `https://www.hkexnews.hk/sdw/search/mutualmarket.aspx?t=hk`
- 用 HKEX 南向頁確認最新可用持股日期 / 主源快照是否正常
- **fallback：東方財富 web/api** `RPT_MUTUAL_TRADEDATE` + `RPT_MUTUAL_STOCK_HOLDRANKS`
- 以 `RPT_MUTUAL_TRADEDATE (MUTUAL_TYPE="S")` 取得最新南向日期
- 以 `RPT_MUTUAL_STOCK_HOLDRANKS` 讀取全市場港股 **持股市值 / 1日市值變化 / 5日市值變化 / 持股佔比**
- 先抓較大範圍樣本（東財排序欄位仍用 `HOLD_MARKETCAP_CHG1` / `HOLD_MARKETCAP_CHG5`），再在本地過濾 **持股佔比% < 10%**，並按 **1日增持比% / 5日增持比%** 由高到低重排，取前五名
- 注意：5日榜不是把 `INTERVAL_TYPE` 改成 `5`，而是固定 `INTERVAL_TYPE="1"` 再改排序欄位
- 輸出：
  - **1日** 持股市值變化前五（按 **1日增持比%** 排序）
  - **5日** 持股市值變化前五（按 **5日增持比%** 排序）
- 額外附上：
  - 最新 **持股佔比%**（東方財富欄位 `HOLD_SHARES_RATIO`）
  - **1日增持比% / 5日增持比%**，以「區間持股市值變化 ÷ 區間前持股市值」近似計算
- 上榜門檻：**持股佔比% 必須 ≥ 10%**
- 即：
  - `1日增持比% = HOLD_MARKETCAP_CHG1 / (HOLD_MARKET_CAP - HOLD_MARKETCAP_CHG1)`
  - `5日增持比% = HOLD_MARKETCAP_CHG5 / (HOLD_MARKET_CAP - HOLD_MARKETCAP_CHG5)`
- 注意：此部分是 **全市場南向持股統計口徑**，不是「活躍股買入/賣出流入比」；HKEX 主要負責主源校驗與快照，排行榜欄位由東方財富 fallback 補齊

## 本地測試

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/build_market_data.py --output data/live_input.json
python scripts/render_brief.py --input data/live_input.json --output output/brief.txt
```

## Discord 發送說明

如果 workflow 內檢測到 `DISCORD_WEBHOOK_URL`，就會把 `output/brief.txt` 發到 Discord。

## 風險提示固定文案

本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。
