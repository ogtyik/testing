# Market Momentum Dashboard

全市場動量觀察表的原生 Python 實現，替代 Google Sheets `GOOGLEFINANCE()` 方案。

## 特點

- **數據源自動選擇**：有 `POLYGON_API_KEY` 用 Polygon.io（專業級），無則自動用 Yahoo Finance（免費）
- **輸出格式**：JSON / Markdown（週報風格，含一句話總結、大環境、市場結構、重點板塊、下周優先順序、交易解讀）/ Parquet（供下游分析）
- **三大分頁**：Assets（大類資產）、Structure（市場結構）、Thematic（行業/主題）
- **指標邏輯**：20R/60R/120R 排名百分位、綜合排名 (0.2/0.4/0.4)、vs SPY 相對強弱 (5/20/60/120D/YTD)、Sparkline 60日收盤價

## 專案結構

```
momentum-dashboard/
├── .github/workflows/
│   └── momentum-dashboard.yml   # GitHub Actions：每周一五 12:30 UTC + 手動觸發
├── scripts/
│   ├── momentum_dashboard.py    # 核心模組（含 Yahoo/Polygon/Mock 三種 Fetcher）
│   ├── post_discord.py          # Discord Webhook 推送
│   └── requirements.txt         # scripts 專用依賴
├── requirements.txt             # 根依賴
└── README.md
```

## 本地測試

```bash
cd momentum-dashboard
pip install -r requirements.txt -r scripts/requirements.txt
python scripts/momentum_dashboard.py --output-dir output --max-workers 4 --fetcher mock
# 輸出：output/momentum_dashboard_latest.{json,md,parquet}
```

## GitHub Actions 部署

1. Repo Settings → Secrets → Actions 新增：
   - `POLYGON_API_KEY`（可選，有則用 Polygon，無則自動降級 Yahoo）
   - `DISCORD_WEBHOOK_URL`（可選，用於推送週報到 Discord）
2. Actions → Market Momentum Dashboard → Run workflow

### 排程
- **自動**：每周一至五 UTC 12:30（美股開盤前）
- **手動**：Actions 頁面點擊 Run workflow

## 輸出範例

Markdown 週報結構：
```
# 📊 全市場每周簡報
## 🧭 一句話總結
## 🌍 大環境
## 🧱 市場結構
## 🎯 重點板塊
  ① 短線轉弱但中線仍強｜半導體
  ② 短中期同步偏強｜網安
  ③ 短線轉強中線改善｜醫療/生技
  ④ 中線弱短線轉強｜金融
  ⑤ 明顯弱勢暫不主攻｜材料/礦業
## ✅ 閱讀重點
## 👀 下周優先順序 (code block)
## 📝 交易解讀
```

## 依賴

- `pandas`, `numpy`, `pyarrow` (Parquet)
- `yfinance` (Yahoo Finance)
- `requests` (Polygon API / Discord)
- `pyyaml` (YAML 解析)