# Sector ETF Flow — 產業 ETF 淨申贖抓取

把「板塊輪動」從**相對價格**升級成**實際資金流**：價格告訴你誰在漲，份額（shares outstanding）告訴你錢是不是真的進去。兩者背離時（例如漲但持續贖回）通常比單純漲跌更有信息量。

## 這個包裡有什麼

```
.github/workflows/etf-flow.yml   排程抓取（UTC 00:40，週二至週六）
scripts/etf_flow.py              抓取 + 計算 + 輸出（純標準庫，無 pip 依賴）
out/etf_flow.json                執行後產出（未附，跑完才有）
```

不需要 `requirements.txt`，腳本只用 Python 標準庫（含自寫的 xlsx 解析）。

## 放進 repo

把 `.github/` 和 `scripts/` 兩層直接複製到你的 repo 根目錄即可：

```
your-repo/
├─ .github/workflows/etf-flow.yml
└─ scripts/etf_flow.py
```

推上去後到 Actions 頁面手動 **Run workflow** 先跑一次，確認綠燈再交給 cron。

## 本地跑

```bash
python scripts/etf_flow.py            # 全部 11 個板塊
TICKERS=XLK,XLE python scripts/etf_flow.py   # 只跑兩個
```

Windows PowerShell：

```powershell
$env:TICKERS="XLK,XLE"; python scripts/etf_flow.py
```

## 資料源

`https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/navhist-us-en-{ticker}.xlsx`

表頭是 `Date | NAV | Shares Outstanding | Total Net Assets`。

- **深度**：多數 XL* 回溯到 2003-12（約 5,169 個交易日）；XLC 自 2018-06、XLRE 自 2015-10。歷史是現成的，不用自己攢。
- **更新**：T+1。收盤後的隔一個工作日早上才有當日值，所以週六早上跑會拿到週四的數字，屬正常。
- **速度**：單檔約 2.4 秒、約 270 KB，11 檔約 30 秒。

## 計算方式

```
flow_t   = (shares_t − shares_{t−1}) × NAV_t
flow_pct = flow_t / AUM_{t−1}
z20      = 近 20 日累計 flow_pct，在過去 252 個交易日所有同長窗口中的標準分
 
```

`integrity_err` 是 `|shares×NAV − AUM| / AUM`，正常應為 0 或 1e-8；一旦變大代表解析錯位，該筆應剔除。

## 首次跑會看到什麼（2026-12-10 實測）

| 板塊 | 20 日淨申贖 | 佔 AUM | z20 |
|---|---:|---:|---:|
| 科技 XLK | +3.10B | +2.93% | +1.54 |
| 必需消費 XLP | +1.06B | +6.73% | +1.92 |
| 醫療 XLV | −1.91B | −4.14% | −2.27 |
| 能源 XLE | −1.15B | −2.92% | −0.91 |

XLP 一個月被灌進自身規模的 6.7%、XLV 流出 4.1%，這是價格面看不到的東西——這兩組數字和「防禦相對佔優」的判斷方向一致，但來源完全獨立。

## 已知限制

- **只涵蓋 ETF 的錢**。指數共同基金（Vanguard、Fidelity 那些）的申贖不在裡面，所以這是「戰術資金」的口徑，不能當成全市場資金遷徙。
- **會被對沖行為污染**。期權做市商、槓桿/反向產品的配對交易都會造成份額變動，與產業看法無關。所以要看的是**多週累計與 z 分數**，不是單日。
- **RSP 系列（等權重）抓不到**。Invesco 的資料在 `dng-api.invesco.com`，部分網路環境無法解析（本機實測 DNS 失敗）。等權重只需要價格做價差，用 yfinance 即可，不需要流量。
- **T+1 延遲**。要「當日」只能等隔天，這是發行商的節奏，不是程式問題。

## 接進現有報告

`out/etf_flow.json` 的結構是 `{as_of, rows:[{ticker, name, flow_1d, flow_5d, flow_20d, flow_20d_pct_aum, flow_20d_z, ...}], errors:[]}`。在 `build_report.py` 讀這個檔，就能在同一張板塊表上多一欄「20 日淨申贖 / z20」，把「誰在漲」和「誰在被買」並排。缺檔時該欄顯示 `n/a`，不要用 0 代替。