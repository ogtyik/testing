# 市場寬度 · 港股／美股（Market Breadth）

自動抓取港股與美股全市場報價，計算市場寬度，產出一頁式報告並發佈到另一個倉庫的 GitHub Pages。
**港股用 MA250、美股用 MA200**，兩邊各自成頁、不共用時間軸。

視覺沿用 `us sector rotation` 那套深色終端風：深底、琥珀主色、SVG 陰陽燭 + 藍色均線 + 成交量，
四套主題（黑夜／暗金／霓虹／白日）可用同一個下拉切換。

---

## 這個倉庫做什麼

```
外部 cronjob ──POST──▶ GitHub Actions（本倉庫）
                          │
                          ├─ 抓 HKEX 清單 + 新浪批次報價（港股全市場）
                          ├─ 抓 Nasdaq screener（美股全市場＋行業）
                          ├─ 對樣本池抓 Yahoo 日線，算寬度指標
                          ├─ 產出 out/reports/latest.html + data/latest.json
                          ├─ force-push 到 Pages 倉庫 ──▶ GitHub Pages
                          └─ 發一則純文字到 Discord
```

本倉庫**不設 `schedule:`**，只保留 `workflow_dispatch`，排程完全交給外部 cron。

---

## 快速開始

### 1. 建立 Pages 倉庫

另開一個公開倉庫（例如 `market-breadth-pages`），Settings → Pages → Source 選 **Deploy from a branch**，
分支 `main`、目錄 `/ (root)`。第一次推送後才有內容，網址通常是
`https://<owner>.github.io/market-breadth-pages/`。

> 想用自訂域名：在本倉庫根目錄放 `CNAME`（例如 `breadth.example.com`），
> workflow 會把它一起複製進 Pages 倉庫，不會被 force-push 沖掉。

### 2. 產生部署憑證

GitHub → Settings → Developer settings → **Fine-grained personal access tokens** → 新建：

- Repository access：只選 `market-breadth-pages`
- Permissions：**Contents → Read and write**
- 有效期建議 90 天，到期前輪換

### 3. 設定本倉庫的 Secrets / Variables

| 類型 | 名稱 | 內容 |
|---|---|---|
| Secret | `PAGES_DEPLOY_PAT` | 上一步的 PAT |
| Secret | `DISCORD_WEBHOOK_URL` | 頻道 webhook（Channel → Integrations → Webhooks） |
| Variable | `PAGES_REPO` | `owner/market-breadth-pages` |
| Variable | `SITE_BASE` | `https://breadth.example.com`（或 Pages 預設網址，結尾不加斜線） |
| Variable | `NAV_SECTOR_URL` | 選填，報告頁左上「板塊輪動」連到哪 |

沒設定 `PAGES_REPO` / `PAGES_DEPLOY_PAT` 時，workflow 只留 artifact、不會失敗；
沒設定 `DISCORD_WEBHOOK_URL` 時，通知步驟寫一行「跳過推送」就結束。

### 4. 外部 cron 觸發

```bash
curl -X POST \
  -H "Authorization: Bearer $GH_PAT" \
  -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/<owner>/<repo>/actions/workflows/breadth.yml/dispatches" \
  -d '{"ref":"main","inputs":{"markets":"hk,us"}}'
```

`GH_PAT` 需要對本倉庫有 **Actions: write**。`inputs` 可省略，預設跑 `hk,us`。

建議時間（UTC，GitHub cron 只認 UTC）：

| 市場 | 建議 | 說明 |
|---|---|---|
| 港股 | `0 9 * * 1-5` | 香港 17:00，收盤一小時後 |
| 美股 | `30 21 * * 1-5` | 夏令時收盤後 1.5 小時、冬令時 0.5 小時，一條 cron 覆蓋全年 |

想一次跑完兩個市場，就在美股收盤後觸發 `hk,us`，港股那半會用到當日較新的資料。

---

## 本地執行

```bash
python scripts/run_all.py            # 兩個市場，需連網
python scripts/run_all.py --markets hk
python scripts/run_all.py --mock     # 不連網，合成資料驗版面
```

打開 `out/reports/latest.html` 即可預覽。

本機連 Yahoo 常被 403（GitHub runner 通常正常）。抓不到時按 `settings.json` 裡每個指數的 `fallbacks` 逐級退：

| 指數 | 主來源 | 備援鏈 |
|---|---|---|
| 恒生指數／國企／恒生科技 | Yahoo `^HSI` 等 | 騰訊 `hkHSI` / `hkHSCEI` / `hkHSTECH` |
| S&P 500 | Yahoo `^GSPC` | `SPY` ETF（Nasdaq，卡片會標「ETF 代理」） |
| Nasdaq 100 | Yahoo `^NDX` | Nasdaq 指數 API `NDX` → `QQQ` ETF |
| Russell 2000 | Yahoo `^RUT` | `IWM` ETF |

港股個股日線備援是騰訊前復權接口（`hkfqkline`），欄位順序是 date, open, close, high, low, volume，程式已按此解析。
備援鏈的寫法：`hk:<騰訊代碼>`、`idx:<Nasdaq 指數代碼>`、`etf:<代號>`，直接改 `settings.json` 即可增減。
報告的「方法」頁會列出各來源檔數與失敗數。真的全部抓不到時，用 `--mock` 先看版面。

耗時參考（本機實測，5 併發）：港股 137 檔 + 美股 150 檔約 200 秒；預設 400 + 800 全量約 10–14 分鐘，
workflow 的 `timeout-minutes: 45` 留了充足餘量。若想快一點，把 `CAP_HK` / `CAP_US` 調低比調高 `WORKERS` 有效。

環境變數：

| 變數 | 預設 | 說明 |
|---|---|---|
| `MARKETS` | `hk,us` | 跑哪些市場 |
| `CAP_HK` / `CAP_US` | 400 / 800 | 樣本池上限 |
| `WORKERS` | 5 | 併發抓取數，超過 8 容易 429 |
| `SITE_BASE` | 空 | 寫進 `publish.json` 的對外網址 |
| `NAV_SECTOR_URL` | 空 | 報告頁的跨頁連結 |
| `BREADTH_CACHE` | `1` | 設 `0` 關掉當日快取 |
| `BREADTH_INSECURE_SSL` | 空 | 企業代理／自簽環境才設 `1` |

---

## 指標

| 指標 | 定義 | 怎麼讀 |
|---|---|---|
| 站上長均線比例 | 收盤 > SMA(N)，港股 250、美股 200 | 最核心的寬度指標；60% 以上普漲、40% 以下普跌 |
| 站上 MA50 | 同上，N=50 | 中短線參與度，和長均線交叉看轉折 |
| 漲跌家數 | 收盤對比自己上一根 K 線 | 全市場用批次報價算，樣本池用日線算 |
| A/D Line | 累計（上漲 − 下跌） | 看斜率；指數新高但 A/D 走平 = 參與度收窄 |
| McClellan | (adv−dec)/(adv+dec)×1000，EMA19 − EMA39 | 零軸上方動能偏多 |
| 52 週新高／低 | 收盤創近 250 根新高／新低 | 新高家數萎縮通常領先於指數轉弱 |

均線一律用**復權收盤**（Yahoo `adjclose`、騰訊 `qfq`），除息日不會造成假跌破；
Nasdaq 與 ETF 代理只有原始收盤，報告會標示來源分佈與「ETF 代理」標籤。

---

## 樣本池怎麼選

全市場漲跌家數很便宜（一次批次報價），所以覆蓋全部掛牌股本證券。
但均線寬度要逐檔抓 200／250 根日線，成本高，因此只取：

- **港股**：HKEX 證券清單 → 當日成交額排序，取前 400 檔（低於 500 萬港元剔除）＋ `config/hk_core.json` 保底名單
- **美股**：Nasdaq screener → 市值排序，取前 800 檔（股價低於 3 美元剔除）＋ `config/us_core.json` 保底名單

要改規模就調 `config/settings.json` 的 `universe_cap` / `min_amount` / `min_mcap`。

---

## 產物

```
out/reports/breadth-YYYY-MM-DD.html   當期報告（含全部資料，可直接寄或存檔）
out/reports/latest.html               固定檔名，永遠指向最新一期
out/data/latest.json                  同一份資料的 JSON，供外部工具取用
out/publish.json                      as_of + 絕對網址
out/discord-note.txt                  推送用的純文字
data/history/hk.json, us.json         每日寬度摘要（append，留 750 筆）
```

Pages 倉庫收到的檔案：

```
index.html            latest.html
breadth-YYYY-MM-DD.html
data/latest.json
.nojekyll
CNAME（若本倉庫根目錄有）
```

---

## 已知限制

- **港股沒有行業拆分**。HKEX 證券清單沒有行業欄，硬要做得自己維護一份對照表；目前只做指數與全市場寬度。
- 免費行情源會延遲、會改版。失敗檔數過多時，寬度比例會偏向仍有報價的個股，`Health check` 會在樣本不足 30 檔時直接讓 workflow 失敗，不會把半成品推上 Pages。
- Yahoo 對同一 IP 有速率限制，`WORKERS` 開太大反而更慢。
- 樣本池按流動性篩選，天然偏大型股；中小型股的寬度要另外建池。
- 本頁只描述市場結構，不構成投資建議。

---

## 檔案結構

```
market-breadth/
├── .github/workflows/breadth.yml   只有 workflow_dispatch，外部 cron 觸發
├── config/
│   ├── settings.json               樣本池上限、均線週期、指數清單
│   ├── hk_core.json                港股保底名單
│   └── us_core.json                美股保底名單
├── scripts/
│   ├── common.py                   HTTP／xlsx／JSON／日誌
│   ├── sources.py                  各資料源與併發抓取
│   ├── breadth.py                  寬度指標計算
│   ├── style.py                    CSS + SVG 圖表 JS
│   ├── build_report.py             HTML 組裝
│   ├── post_to_discord.py          Discord 推送
│   ├── mock_data.py                合成資料（--mock）
│   └── run_all.py                  總控
├── data/history/                   每日摘要歸檔（CI 自動 commit）
└── requirements.txt                空的：全標準庫，無第三方依賴
```

---

## 之後要加什麼

- 港股行業寬度：`config/hk_sectors.json` 維護「代碼 → 行業」，`breadth.py` 已經支援傳入 `sectors`
- 中小型股寬度：複製一組 settings，把 `universe_cap` 換成按市值升序取
- 寬度百分位：`data/history/*.json` 累積三個月後，就能算「今天的寬度在過去一年的位置」
- 更多指數：往 `settings.json` 的 `indices` 加，Yahoo 有對應代碼即可；再加 `fallbacks` 保證本機也能跑