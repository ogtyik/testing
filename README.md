# 美股板塊輪動簡報｜GitHub 自動執行模板

這是一個可直接上傳到 GitHub 的最小可運行模板，用於：

- 在 GitHub Actions 自動生成手機版美股板塊輪動簡報
- 支援手動執行（`workflow_dispatch`）
- 支援定時執行（`schedule`）
- 生成固定寬度對齊的文字版簡報
- 可選擇把結果發送到 Discord Webhook

## 目錄

- `.github/workflows/run-brief.yml`：GitHub Actions 工作流
- `scripts/render_brief.py`：根據 JSON 資料生成簡報
- `scripts/ai_analysis.py`：可選的 AI 獨立分析（Nemotron-3-Ultra，基於原始數據，失敗自動降級）
- `scripts/post_to_discord.py`：可選的 Discord webhook 發送器
- `data/sample_input.json`：示例輸入資料（非實時行情）
- `output/`：輸出目錄（執行時生成）
- `docs/status-glossary.md`：狀態詞庫規格
- `docs/template.md`：最終固定模板

## GitHub 上傳後怎麼用

1. 新建一個 GitHub repo
2. 把本 zip 內容解壓後全部上傳到 repo 根目錄
3. 到 GitHub Repo → `Settings` → `Secrets and variables` → `Actions`
4. 如需自動發 Discord，新增 secret：
   - `DISCORD_WEBHOOK_URL`
5. （可選）如需 AI 獨立分析（第二意見），新增 secret：
   - `NVIDIA_API_KEY`（NVIDIA NIM / build.nvidia.com 的 API 金鑰）
   - 不設定此 secret 也能正常運行：AI 分析會被略過，照常推送原簡報
6. 到 `Actions` 頁面手動執行 `Run sector brief`
7. 或等待定時任務自動執行

## AI 獨立分析（可選功能）

工作流在渲染完簡報後，會呼叫 NVIDIA `nemotron-3-ultra-550b-a55b` 模型
（OpenAI 相容介面，streaming，啟用 thinking），**基於原始抓取數據
（`live_input.json`）獨立分析**，與規則引擎結論並列作為「第二意見」：

- 輸入是純數據：大類資產 / 核心板塊 / 主題板塊 / 連續性 / 量價信號的原始行情
- **刻意剝離**規則引擎產生的結論字段（`headline`、`macro_headline`、`interpretation`），
  AI 不參考既有分析，結論允許與規則引擎不同
- 分析涵蓋：市場定性、資金態度、強弱結構、關鍵觀察位、風險提示
- 結果以「🤖 AI 獨立分析（第二意見）」段落插入簡報「大類資產」區塊之前

**降級機制（保證簡報永遠照常送出）**：以下任一情況發生時，AI 分析會被略過，
輸出的仍是原本設定的簡報，Discord 照常推送，工作流不會中斷：

- 未設定 `NVIDIA_API_KEY`（secret 缺失）
- 未安裝 `openai` 套件
- API 連線失敗 / 逾時
- 金鑰無效（HTTP 401）
- 餘額不足（HTTP 402）
- 限流（HTTP 429）、模型錯誤，或數據檔讀取失敗

本地測試 AI 獨立分析：

```bash
NVIDIA_API_KEY=你的key python3 scripts/ai_analysis.py \
  --data data/live_input.json \
  --brief output/brief.txt \
  --output output/brief.txt
```

沒有金鑰時執行上述指令，輸出會與 `--brief` 輸入完全一致（即降級為原簡報）。

## 目前這個模板做了什麼

目前模板使用 `data/sample_input.json` 當作輸入資料，所以它屬於：

- **可運行版本**：上傳到 GitHub 就能跑
- **模板版本**：之後你只需要把 `sample_input.json` 改成你的真實掃描結果，或把 `render_brief.py` 前面接上你的 scanner
- **已內建版面**：包含大環境觀察、大類資產觀察、核心板塊、主題板塊、連續性提示與交易解讀
- **已預留主題**：可直接覆蓋太空概念、太陽能、存儲概念、光通信、核電等主題欄位
- **可選 AI 獨立分析**：設定 `NVIDIA_API_KEY` 後，自動基於原始數據生成 Nemotron-3-Ultra 獨立分析（第二意見）；連不上或餘額不足時自動降級，只出原簡報

## 工作流觸發

- 手動：GitHub Actions 頁面點 `Run workflow`
- 定時：預設工作日 UTC `01:10` 執行（你可再改）

## 本地測試

```bash
python3 scripts/render_brief.py --input data/sample_input.json --output output/brief.txt
```

## Discord 發送說明

如果 workflow 內檢測到 `DISCORD_WEBHOOK_URL`，就會把 `output/brief.txt` 發到 Discord。

## 之後你可以怎樣改

### 方案 A：只換資料
保留模板與格式，只把 `data/sample_input.json` 替換成你每日生成的 JSON。

### 方案 B：接你的 scanner
新增一個腳本先算出 JSON，再交給 `render_brief.py` 生文字簡報。

## 風險提示固定文案

本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。
