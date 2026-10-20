# 🇺🇸 美股盤前簡報（GitHub Actions）

每日 **北京時間 20:30**（= UTC 12:30，全年固定；美東當地時間隨夏令時/冬令時自動為 08:30 / 07:30，均為美股盤前）自動生成繁體中文美股盤前簡報，並推送至 Discord。

## 功能

- **專業盤前簡報**：指數期貨、重點股盤前報價與異動、隔夜亞洲收盤/歐洲盤中、今日關注與風險
- **跨資產全景分析**（皆為實時/最新值）：
  - **VIX** 恐慌指數（含近30日趨勢圖）
  - **美債息**：2年/10年/30年收益率 + 10年-2年利差（FRED 主源，yfinance 備用）
  - **比特幣**（CME 期貨實時）
  - **黃金 / 白銀**（COMEX 期貨實時）
  - **歐元 / 日圓 / 英鎊** 兌美元（即期實時）+ 美元指數 DXY
  - **原油（WTI）/ 天然氣 / 銅**（期貨實時）
  - **油金比**：現價比 + 近30日趨勢圖與變化幅度
- **繁體中文**：正文（NVIDIA 模型生成）、圖表、頁面文案全部繁體（正體）
- **六張圖表**：重點股盤前漲跌、資產全景漲跌、美債收益率、油金比趨勢、亞洲/歐洲市場、VIX 趨勢
- **Discord 推送**：僅發送 `briefing.html`（單文件）

## 部署步驟

1. **新建 GitHub 倉庫**（如 `us-stock-pre-market-briefing`），並把本目錄全部檔案上傳到主分支。
2. **配置 Secrets**（Settings → Secrets and variables → Actions → New repository secret）：
   - `NVIDIA_API_KEY`：NVIDIA NIM API Key（`https://integrate.api.nvidia.com/v1`）
   - `DISCORD_WEBHOOK_URL`：Discord 頻道 Webhook（與港股簡報可共用同一 Webhook）
3. **啟用 Actions**：倉庫 Actions 頁面允許 workflow 執行；排程每天北京時間 20:30（週一至五）自動觸發。
4. **手動測試**：Actions 頁面選 `US Pre-Market Briefing (繁體)` → **Run workflow** → Run，幾分鐘後應在 Discord 收到簡報，產物在 Artifacts 或 `output/<日期>/`。

## 時區說明

- cron `30 12 * * 1-5`（UTC）= 北京 20:30（北京無夏令時，全年不變）。
- 美東當地時間：夏令時（3月-11月）為 08:30，冬令時為 07:30——皆為盤前窗口，能抓到真實盤前報價。
- 美股節假日（如感恩節、聖誕節）若落在週一至五，任務仍會觸發：各數據源返回最近交易日數據（如 FRED 返回最近工作日收益率、新浪返回最近收盤/盤前價），簡報會以「上一交易日」時點呈現，請留意日期欄。

## 數據源

| 模組 | 來源 | 說明 |
|---|---|---|
| 重點股盤前/收盤 | 新浪 `gb_`（美股） | 盤前時段返回實時盤前價，非盤前返回最近收盤 |
| 美股指數 | 新浪 `gb_$`（道指/標普/納斯達克） | 上一交易日收盤 |
| 美股期貨 | 新浪 `hf_`（ES/NQ/YM） | 盤前實時；昨收以 yfinance 交叉驗證 |
| 大宗商品/加密貨幣 | 新浪 `hf_`（金/銀/銅/油/氣/比特幣） | 實時 |
| 外匯 | 新浪 `fx_s`（歐元/日圓/英鎊） | 即期實時 |
| VIX / DXY / 日經 / 韓股 / 歐股 | yfinance | VIX、DXY、日經、韓國已收盤；歐股盤中 |
| 美債收益率 | FRED DGS2/DGS10/DGS30 | 失敗自動切 yfinance（13週/5年/10年/30年） |
| 油金比 | 新浪現價 + yfinance 30日序列 | 現價比與趨勢 |
| 財報日曆 | yfinance（未來7天） | 僅重點股 |

## 本地測試

```bash
pip install -r requirements.txt
cp .env.example .env   # 填入 NVIDIA_API_KEY、DISCORD_WEBHOOK_URL
python main.py         # 真實調用模型
# 或 MOCK_LLM=1 python main.py   # 用固定文本測試全流程（不調模型）
```

## 產物

- `output/<日期>/briefing.md`：簡報正文（Markdown）
- `output/<日期>/briefing.html`：圖文簡報（ECharts 六圖，推送 Discord 用）
- `output/<日期>/reasoning.md`：模型思考鏈

## 免責聲明

本簡報由 AI 自動生成，僅供參考，不構成任何投資建議。
