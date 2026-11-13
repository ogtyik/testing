# 抓 XAU 黃金 30 分鐘數據套件 · 說明

## 呢個 kit 做咗乜
一次過試 **7 條路**，搵邊個源可以畀 **XAU 黃金 30 分鐘、過去兩年**（順手抓 90 分鐘同
日線做備援／大級別對照），全部寫成 CSV，時間戳**統一成 UTC**，再出一份
`manifest.csv`（邊個源畀到幾多行、有冇成交量）同 `quality_report.md`（源同源重疊欄位嘅
收市價互relative覆核，差過 2% 會標「差好遠」）。

點解要繞 GitHub：本機實測 Yahoo 直抓 403／限流，新浪、東方財富 DNS 時好時壞（本機仲行住
Cloudflare WARP＋v2rayN，出網更亂）。GitHub Actions（美國 IP）出網正常，所以照用返
`US-pullback-scanner` 嗰套 fetch-history 玩法。

## 第一輪（artifact `gold-43446295681`）覆盤 → 呢一份改咗乜

**到手嘅嘢**：`yahoo_GC=F`／`yahoo_MGC=F` 30 分鐘各 ~2266 欄（2026-09-04 → 2026-11-13，即係最近
10 週）、兩個期貨日線 5 年、新浪外盤金日線 20 年。**「過去兩年 30 分鐘」仲未到手。**

**缺嘅嘢**：`manifest.csv`／`manifest.json`／`quality_report.md` 完全冇；stooq、東方財富、新浪分鐘線、
騰訊、Binance 全部冇產出。證據好明確：腳本喺**未寫 manifest 之前**就崩咗（最後寫出嘅檔係新浪日線，
之後嘅源全部消失）＝單一來源內部嘅例外拖死成次抓取。

**呢份已改（離線測試全部 PASS）**：
1. 每個來源包喺 `run_block` 內：源內部炸咗會喺 manifest 寫一條 `CRASH <類型>: <訊息>`，其餘源照樣跑；
2. `manifest.csv` / `manifest.json` / `quality_report.md` 改成「每個源跑完即刻覆寫一次」，就算後面
   timeout／崩潰，帳目都已經喺度（上一輪最慘就係成次無帳）；
3. 新浪／東方財富／騰訊／Binance 解析加類型防護（返嘅 JSON 格式唔預期時跳過，而唔係 throw）；
4. Yahoo 加咗 **60 分鐘 ladder**（`730d → 365d → 180d`，再試 `1h`）：Yahoo 60m 官方可以回看 730 日，
   呢個先係「兩年」最可靠嘅主軸；呢啲大級別檔喺 manifest 標 `kind=aux`，30 分鐘先係 `kind=primary`。

**第二輪照舊：`only` 留空（七條路全部試），一次過跑。** 跑完喺 Summary 最下面睇兩行就知夠唔夠：
`最深 30 分鐘：…` 同 `最深大級別：…（60 分鐘）`。如果 30 分鐘得返 10 週而 60 分鐘有兩年，我會用
**GC=F 60 分鐘 × 兩年做主軸 ＋ 30 分鐘最近 10 週做課堂級別細看 ＋ PAXG 30 分鐘 × 兩年交叉對照**，
唔使你再跑多次。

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
| `yahoo_*_60m`（`kind=aux`） | 大級別主軸／兩年備援 | 有 | UTC | **60m 官方上限 730 日＝兩年**；60m 攞唔到先試 90m(6mo) |
| `yahoo_*_daily`（`kind=aux`） | 日線大級別支持阻力 | 有 | UTC | 5 年 |

兩句要留意：
- **期貨主連（GC=F／滬金主力）換月会有跳空**，拼接後嘅 Support/Resistance 我会同現貨對照再落註。
- **PAXG 係 24/7 交易**，週末／假日會有一堆「平盤欄」，分析前我会先刪（呢個係金代幣，只係深度後備，
  唔係你要嘅期貨口徑）。

## Yahoo 30 分鐘得 60 日，點解？
Yahoo 規定 30m 最多回看 60 日，所以腳本會依次試 `730d → 180d → 90d → 60d`，攞到幾多算幾多，
並順手抓 `60m(730d)`（兩年主軸）同 `1d(5y)`。要真正兩年 30 分鐘，靠嘅係 stooq／東方財富／新浪／騰訊／Binance
呢幾條路；跑完 `SUMMARY` 最下面會印「**最深 30 分鐘：<源>（起 → 止）**」同「**最深大級別：…**」，
睇一眼就知夠唔夠。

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
python tests/test_fetch_gold_parsers.py              # 20/20 PASS（端到端：解析→CSV→manifest→覆核→崩潰隔離）
```
端到端測試會模擬「一個源內部炸咗」，確認其餘源照樣出數、manifest 同 quality_report 照寫。
