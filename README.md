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
| AI 分析 | NVIDIA **nemotron-3-ultra-550b-a55b**（OpenAI 相容 API，啟用 thinking） |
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
| 美股期貨/指數/VIX | Yahoo Finance | — |
| 港股三大指數 | Yahoo Finance | 新浪財經 |
| 黃金/原油/銅 | Yahoo Finance | — |
| EUR/USD | Yahoo Finance | open.er-api |
| BTC/USD | Yahoo Finance | Coinbase → CoinGecko |
| 美債 10Y / 2Y 收益率 | Yahoo Finance | FRED（聖路易聯儲） |
| 南向資金（滬/深港股通） | 東方財富 | — |
| 財報 / 經濟日曆 | FMP（選配） | 內建 FOMC 2026 會議日期 |

- 任一數據取不到時，簡報對應欄位會明確標註 **【數據暫未獲取】**，不會留白或編造。
- 每日僅執行一次、請求間隔 1.2 秒以上，符合各來源合理使用規範。

## 休市判斷

依 2026 年官方交易日曆（美股與港股內建假日表＋週末）判斷；休市市場僅發簡短提示並引用最近交易日數據。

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
- **50日高低**：取最近 50 根日線的最高/最低收盤。

## 簡報範本（節錄）

```markdown
# 【市場簡報】2026-10-21｜美股盤前綜合簡報

## TL;DR（核心總結）
- …

## 行情速覽表
| 資產 | 最新水平 | 單日變動 | 5日變動 | 關鍵支撐/壓力位 |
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
