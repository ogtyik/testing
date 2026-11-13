# 抓 XAU 黃金 30 分鐘數據套件 · 說明

## 呢個 kit 做咗乜
一次過試 **7 條路**，搵邊個源可以畀 **XAU 黃金 30 分鐘、過去兩年**（順手抓 90 分鐘同
日線做備援／大級別對照），全部寫成 CSV，時間戳**統一成 UTC**，再出一份
`manifest.csv`（邊個源畀到幾多行、有冇成交量）同 `quality_report.md`（源同源重疊欄位嘅
收市價互relative覆核，差過 2% 會標「差好遠」）。

點解要繞 GitHub：本機實測 Yahoo 直抓 403／限流，新浪、東方財富 DNS 時好時壞（本機仲行住
Cloudflare WARP＋v2rayN，出網更亂）。GitHub Actions（美國 IP）出網正常，所以照用返
`US-pullback-scanner` 嗰套 fetch-history 玩法。

---

## 你要做嘅 3 步

### 1) 擂檔案上 GitHub（放喺倉庫**根目錄**，同 fetch-history 同一個 repo 就得）
```
scripts/fetch_gold.py                  ← 主腳本（只用 Python 標準庫，唔使 pip install）
.github/workflows/fetch-gold.yml       ← 工作流（檔案名同 fetch-history.yml 唔撞）
tests/test_fetch_gold_parsers.py       ← 可選，離線自檢
```
網頁上傳 `.github/` 有時失敗，失敗就用 **Create new file** 貼路徑 ` .github/workflows/fetch-gold.yml`
再貼內容。

### 2) 行工作流
倉庫 → **Actions** → 左邊揀 **fetch-gold** → **Run workflow**，輸入框照咁：

| 欄位 | 建議值 | 解釋 |
|---|---|---|
| `start` | `2024-11-13` | 兩年窗口起 |
| `end` | `2026-11-14` | 到琴日（含） |
| `interval` | `30` | 30 / 15 / 60 分鐘 |
| `only` | 留空 | 留空=七條路全部試；得返某個源就填 `yahoo,stooq,eastmoney` 呢類 |
| `out_dir` | `data/gold` | 唔使改 |

→ **Create workflow**。跑完喺 Summary 最下面 **Artifacts** 落 `gold-<run_id>` 個 zip。

### 3) 解壓返本機
解壓出嘅 `data/gold/` 成個 folder 擺去：
```
D:\AI working place\Doubao\易思維\交易系統教學\gold_data\
```
之後同我講一聲，我即刻用嗰啲 CSV 畫標圖＋出 Excel＋統計勝率／盈虧比。

---

## 邊個源係乜口徑（分析時我會標明）

| 源 | 標的 | 有冇成交量 | 時區（CSV 已轉 UTC） | 深度（預期） |
|---|---|---|---|---|
| `yahoo_GC=F` | COMEX 黃金期貨主連 | **有**（可做量能規則） | UTC | 30m 只有最近 **60 日**（Yahoo 硬上限） |
| `yahoo_MGC=F` | 微型黃金期貨 | 有 | UTC | 同上 |
| `yahoo_XAUUSD=X` | 現貨金（紙金） | 通常 0 | UTC | 同上 |
| `stooq_xauusd` | 現貨金 | 通常冇 | 佢標 UTC | 待跑知深淺 |
| `em_113_AU0` 等 | 滬金主力（上海期貨） | **有** | 北京時間→UTC | 主力換月会有跳空 |
| `sina_XAU/GC/AU0` | 外盤金／滬金 | XAU/GC 常為 0 | 北京時間→UTC | 分鐘線服務名會逐個試 |
| `qq_hfxau` | 騰訊外盤金 | 有 | 北京時間→UTC | 最多 ~800 欄 |
| `binance_PAXGUSDT` | 黃金代幣（現價貼現貨金） | 有 | UTC | **通常一次過畀到兩年** |
| `yahoo_*_90m` / `yahoo_*_daily` | 大級別備援 | — | UTC | 90m 上限 6 個月、日線 5 年 |

兩句要留意：
- **期貨主連（GC=F／滬金主力）換月会有跳空**，拼接後嘅 Support/Resistance 我会同現貨對照再落註。
- **PAXG 係 24/7 交易**，週末／假日會有一堆「平盤欄」，分析前我会先刪（呢個係金代幣，只係深度後備，
  唔係你要嘅期貨口徑）。

## Yahoo 30 分鐘得 60 日，點解？
Yahoo 規定 30m 最多回看 60 日，所以腳本會依次試 `730d → 180d → 90d → 60d`，攞到幾多算幾多，
並順手抓 `90m(6mo)` 同 `1d(5y)`。要真正兩年 30 分鐘，靠嘅係 stooq／東方財富／新浪／騰訊／Binance
呢幾條路；跑完 `SUMMARY` 最下面會印「**最深 30 分鐘：<源>（起 → 止）**」，睇一眼就知夠唔夠。

## 全部 FAILED 點辦
- Summary 嘅 `manifest.csv` 每條路都有 `status` / `error`（例如 `HTTP 403`、`data=null`、
  `service not found`、`no data`）。
- 想單獨重試某條路：`only` 填 `eastmoney` 之類；東方財富會自動試 `113.AU0 / 113.AU2602 / 101.GC00Y /
  119.XAUUSD …` 一串 secid，邊個返數就用邊個（note 欄会寫 name）。
- 有 API key 可以加倉庫 Secrets：`POLYGON_KEY`、`TWELVEDATA_KEY`、`ALPHAVANTAGE_KEY`（冇就自動跳過）。

## 本地自檢（唔連網，已經 PASS）
```
cd gold-fetch-kit
python scripts/fetch_gold.py --selftest              # 6/6 PASS（解析器）
python tests/test_fetch_gold_parsers.py              # 12/12 PASS（五個源＋Binance 分頁 端到端）
```
