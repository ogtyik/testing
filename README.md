# 美股盤前綜合簡報（GitHub Actions 版）

本專案零第三方依賴（僅 Python 標準庫），於美股開盤前（香港時間 **週一至五 20:30**，即 UTC 12:30）自動生成繁體中文綜合市場簡報，並推送到 **Discord**。

由豆包「美股盤前綜合簡報」定時任務移植而來：六大部分（美股盤前、港股盤後、黃金/美元/歐元、比特幣、美債收益率、大宗商品）＋ TL;DR 核心總結 ＋ 行情速覽表 ＋ 風險提示 ＋ 明日財報 & 經濟日曆，完整保留原任務的格式與要求。

---

## 功能一覽

| 項目 | 說明 |
|---|---|
| 觸發時間 | 香港時間週一至五 20:30（= UTC 12:30；美東夏令時 08:30 / 冬令時 07:30，均為盤前） |
| 語言 | 繁體中文 |
| 內容 | TL;DR、行情速覽表、六大分析章節、風險提示、明日財報 & 經濟日曆 |
| AI 分析 | NVIDIA **nemotron-3-ultra-550b-a55b**（OpenAI 相容 API，啟用 thinking；模型不支援時自動退回非 thinking） |
| 推送 | Discord Webhook（**Embed 美化摘要** ＋ 完整 Markdown 報告附件） |
| 數據源 | Yahoo Finance（主）＋ 東方財富（港股指數/南向資金）＋ CoinGecko（BTC）＋ open.er-api（匯率）＋ FRED（美債）＋ FMP（日曆，選配） |
| 依賴 | 零（純 Python 標準庫，Python 3.9+） |

## 目錄結構

```
us-premarket-briefing/
├── .github/workflows/premarket-briefing.yml   # GitHub Actions 定時任務
├── src/premarket_briefing.py                  # 主程式（抓數據 → AI 生成 → 推 Discord）
├── output/                                    # 產出：market_data.json / prompt.txt / 簡報 .md
├── .env.example                               # 環境變數範本
└── README.md
```

## 部署步驟（約 5 分鐘）

### 1. 建立 Discord Webhook
1. 開啟你的 Discord 伺服器 → 進入目標頻道（文字頻道）
2. 頻道「設定」→「整合」→「Webhook」→「新增 Webhook」
3. 取名（如 `盤前簡報`）→ 複製 **Webhook URL**（形如 `https://discord.com/api/webhooks/...`）

### 2. 取得 NVIDIA API Key
1. 前往 https://build.nvidia.com ，登入後搜尋模型 `nemotron-3-ultra-550b-a55b`
2. 點「Get API Key」建立金鑰，複製 **API Key**

### 3. Fork 並設定 Secrets
1. 將本專案 Push 到你的 GitHub 帳號（或直接 Fork）
2. 進入 Repo → **Settings → Secrets and variables → Actions → New repository secret**，新增：
   - `NVIDIA_API_KEY` ← 第 2 步的金鑰
   - `DISCORD_WEBHOOK_URL` ← 第 1 步的 Webhook URL
   - `FMP_API_KEY`（選填）← 若要「明日財報 & 經濟日曆」，註冊免費 FMP Key（https://site.financialmodelingprep.com/developer）
3. 進入 **Actions** 頁籤，若顯示「workflows 已停用」請手動啟用
4. 點 `美股盤前綜合簡報` → **Run workflow**（手動測試一次，確認 Discord 收到訊息）

之後即自動於香港時間週一至五 20:30 執行。

> 時區提醒：GitHub Actions 的 `schedule` 一律以 **UTC** 計。本專案固定 `30 12 * * 1-5`（UTC 12:30 = 香港 20:30）。如需調整，改 `.github/workflows/premarket-briefing.yml` 中的 cron 即可。

## 本機執行

```bash
# 僅測試數據抓取（不呼叫 AI、不推 Discord；產出 output/market_data.json 與 prompt.txt）
python src/premarket_briefing.py --dry-run

# 診斷單一標的（逐來源打印 HTTP 狀態/失敗原因，可多個空格分隔）
python src/premarket_briefing.py --dry-run --debug US10Y BTC

# 正常執行（需先設定環境變數）
export NVIDIA_API_KEY=xxx
export DISCORD_WEBHOOK_URL=xxx
python src/premarket_briefing.py

# 生成簡報但不推 Discord
python src/premarket_briefing.py --no-discord
```

Windows PowerShell：
```powershell
$env:NVIDIA_API_KEY = "xxx"
$env:DISCORD_WEBHOOK_URL = "xxx"
python src\premarket_briefing.py
```

## 數據源與回退機制

所有行情數據皆為「主源 → 備源」多源回退，全部免費、無需 API Key：

| 資產 | 主源 | 備源 |
|---|---|---|
| 美股期貨 | Yahoo Finance | — |
| 美股指數 / VIX / 費半（SOX） | Yahoo Finance | — |
| 港股三大指數 | Yahoo Finance | 新浪財經 |
| 日經 225（N225） | Yahoo Finance | — |
| 黃金 / 美元指數 / EUR·USD·JPY | Yahoo Finance | open.er-api（EUR/USD） |
| BTC/USD | Yahoo Finance | Coinbase → CoinGecko |
| 美債 10Y / 2Y / 5Y / 30Y 收益率 | Yahoo Finance | FRED（聖路易聯儲） |
| 大宗商品（WTI / 布倫特 / 銅 / 天然氣） | Yahoo Finance | — |
| 南向資金（滬/深港股通） | 東方財富 | — |
| 財報 / 經濟日曆 | FMP（選配） | 內建 FOMC 2026 會議日期 |

- 任一數據取不到時，簡報對應欄位會明確標註 **【數據暫未獲取】**，不會留白或編造。
- 抓取採**並行 3 執行緒＋按 host 分片節流**（同一資料源間隔 ≥0.5 秒、不同資料源可同時發送，QPS ≤ 2/host），25 標的通常在 1 分鐘內完成。

## 休市判斷

- **美股**：依 NYSE 標準假日規則**逐年自動推算**（新年、馬丁路德金紀念日、總統日、耶穌受難日〔復活節算法〕、陣亡將士紀念日、六月節、獨立日、勞動節、感恩節、聖誕節，含週六/週日順延規則），2027 及之後年份自動有效，無需維護。
- **港股**：固定假日（元旦/勞動節/特區成立日/國慶及翌日/聖誕節）規則化；農曆假日（春節、清明、端午、佛誕、中秋等）無法以規則推算，需每年依官方公佈補入 `src/premarket_briefing.py` 的 `HK_LUNAR_HOLIDAYS` 表（含週末補假）。
- 休市市場僅發簡短提示並引用最近交易日數據。

## 運行摘要（run_summary.json）

每次運行會在 `output/` 產生 `run_summary.json`：各標的抓取來源/耗時/成功與否、AI 生成耗時與字元數、Discord HTTP 狀態。排查「今天為何某標的 MISSING」時直接看這個檔案。

## Discord 推送格式（Embed）

推送訊息以 **Discord Embed** 裝飾排版，並附上完整報告 Markdown 檔案。依設計，**Discord 文字僅顯示「美股盤前簡報」與「核心總結（TL;DR）」兩塊內容**，其餘章節（行情速覽、港股、比特幣、美債、大宗商品、風險提示、明日日曆）請查看附件 `.md`：

- **content（文字）**：一行標題（≤ 2,000 字元限制）
- **Embed 卡片**：標題＋**TL;DR 核心總結**（description）＋**美股盤前簡報**章節欄位＋來源註腳
- **附件**：完整簡報 `.md` 檔案，隨訊息一同上傳（8 MB 上限）

長度控制（腳本自動截斷保護，永不超限）：

| 項目 | Discord 限制 |
|---|---|
| 單條訊息 content | 2,000 字元 |
| Embed 標題 title | 256 字元 |
| Embed 描述 description | 4,096 字元 |
| 單個欄位 name / value | 256 / 1,024 字元 |
| 欄位數量 | 最多 25 個 |
| Embed 合計 | 6,000 字元 |

腳本僅推送簡報摘要與附件，**不會把建置日誌或任何冗長輸出發送到 Discord**；執行過程的日誌只出現在 GitHub Actions 的日誌頁面。

## 數據計算口徑

- **單日漲跌**：一律以「最新報價 ÷ 上一交易日收盤 − 1」計算，上一交易日收盤取自歷史日線（Yahoo chart API 的 `chartPreviousClose` 字段對部分標的不可靠，不使用）。
- **5日漲跌**：以「上一交易日收盤」位置再往前第 5 根完整日線收盤為基準。
- **50日區間**：取最近 50 根日線的**最高/最低價**（high/low），而非僅收盤價；**新浪備源只有 52 週高低、無 50 日數據**，表格會如實標註「52週 X~Y」，不會誤標為 50 日。
- **盤前無新報價**：現貨指數與美債收益率在美東盤前時段報價=上一交易日收盤、單日≈0%，prompt 會自動標註「（上一交易日收盤，盤前尚無新報價）」，防止 AI 誤讀；**僅在當日變動為真實 0 或接近 0 時標註**，數據缺失（None）不標註。
- **行情速覽表由本地生成**（`render_table`，數字 100% 取自數據快照），AI 只撰寫六段分析敘述，杜絕 AI 表格幻覺；若 AI 誤輸出表格，腳本會自動移除後以本地版取代。
- **AI 輸出數字校驗**：`validate_numbers` 會把 AI 敘述中出現的數值（帶 `%` 的數、帶 `bp` 後綴的利差、帶「萬」後綴的簡寫，或**帶小數／千分位整數的價格**如 7,724.25 / 7,724；「標普500」的 500 因純整數且緊鄰中文而不抓）與快照做 ±0.5% 容差比對，找不到來源的數值打 WARN 日誌（只記錄、不自動篡改）。誤報防護：百分比集合收錄正負雙向（AI 以「下跌 0.33%」語境承載符號）、百分比容差 10bp 容許一位小數四捨五入（4.99→4.9）、`bp`/「萬」先做單位歸一（18.5bp→0.185%、8.2 萬→82,000）、南向資金（滬/深/合計，億元）納入價格集合。百分比比對集合已擴展至收益率（US10Y/US2Y/US5Y/US30Y）與期限利差，避免外部利率誤報；AI 自行推導的關口/目標位（如「80,000 整數關口」）無對照源，仍會記錄但不影響簡報。
- **數據 sanity check**：價格非正、單日漲跌幅超出 ±20%（比特幣、天然氣 ±40%）、50日高<低，一律視為異常丟棄並嘗試備源。
- **美債2年收益率（US2Y）**：主源即 FRED（DGS2）；Yahoo 無可靠 2Y 代號。
- **南向資金**：原始 sh2hk/sz2hk 欄位會列印到日誌；合計超 2,000 億元視為欄位/單位異常而丟棄。
- **期限利差（10Y-2Y / 10Y-5Y / 5Y-2Y）**：由腳本本地計算並寫入 prompt（標註「系統計算，請直接引用」），AI 不得自行相減，杜絕算錯。

## 數據抓取與 AI 調用

- Yahoo 每標的僅查雙主機各 1 次；403 視為硬性拒絕不重試，僅 429/5xx 退避。
- NVIDIA 調用 3 次退避重試、timeout 300 秒、temperature 0.3（減少自由發揮）；**thinking 模式若不被模型支援（400）或回傳空內容，自動退回非 thinking 模式重試**，避免單點故障。
- 執行日誌帶香港時間戳（`log()`，含日期），Actions 日誌可讀性更好；`--debug KEY` 時對該標的逐來源打印失敗原因與期間 HTTP 狀態/響應長度（按線程隔離，避免並行干擾）。
- Discord 附件上傳時使用 ASCII 檔名 `premarket-briefing-<日期>.md`（本機輸出檔名仍為中文），避免中文檔名亂碼。
- **異常路徑也有證據**：AI 生成/推送失敗時，`run_summary.json` 仍會寫入 fetch 階段的數據（缺 `ai`/`discord` key 即代表該階段未完成）。

## 簡報範本（節錄）

```markdown
# 【市場簡報】2026-10-21｜美股盤前綜合簡報

## TL;DR（核心總結）
- …

## 行情速覽表（本地生成，AI 不參與）
| 資產 | 最新水平 | 單日變動 | 5日變動 | 50日區間（低/高） |
|---|---|---|---|---|
| 標普500期貨 | 7,724.25 | -0.86% | … | … |

## 1. 美股盤前簡報
…（結論前置）

## 風險提示
- …
```

## 常見問題

**Q：Actions 跑失敗，日誌說「缺少 NVIDIA_API_KEY」？**
A：確認已在 Repo Secrets 正確設定 `NVIDIA_API_KEY`，且為「Repository secrets」而非 Environments 專用。

**Q：Discord 沒收到訊息？**
A：確認 Webhook URL 正確、Bot 有權限發送到該頻道；可先在 Discord 直接測試 Webhook。

**Q：為什麼簡報沒有「明日財報」？**
A：未設定 `FMP_API_KEY` 時，財報日曆無法取得，會標註【數據暫未獲取】；設定免費 FMP Key 後即啟用（經濟日曆＋財報日曆）。

**Q：能改成其他時間或加更多資產嗎？**
A：修改 workflow 的 cron 與 `src/premarket_briefing.py` 頂部的 `QUOTES` 清單即可。

---

## 免責聲明

本簡報僅供資訊參考，不構成任何投資建議。市場有風險，決策需自負。
