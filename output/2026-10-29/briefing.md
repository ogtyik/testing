# 每日港股盤前簡報（2026-10-29）

> 數據時點：2026-10-28 收盤 / 隔夜美股及夜期
> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b

**數據可用性提示：**

- 南向資金當日數據：數據暫缺（東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺）

---

# 港股盤前簡報｜2026-10-29

## 開盤總判斷
**預期低開震盪，多空爭奪 23,000 關口。** 隔夜美股三大指數微漲但科技權重股普遍走弱，ADR 核心股多呈折價，恒指夜期較現貨貼水（基差數據存疑），A 股昨日大幅回調（創業板 -3.7%），南向資金數據暫缺失去觀察錨點。短線技術面上，恒指站上 23,000 仍屬多頭防線，下方牛證重倉 22,900/22,800 提供緩衝，上方熊證 23,200/23,400 壓力沉重。

---

## 1. 隔夜美股盤後分析
**結論：三大指數收漲但內部結構分化，科技 ETF 領漲而七巨頭多數下跌，傳導至港股偏中性偏謹慎。**

- **指數表現**：道指 +0.19%（`us_market.indices.dji.pct`）、標普 +0.28%（`us_market.indices.spx.pct`）、納指 +0.27%（`us_market.indices.ixic.pct`），均創階段新高附近震盪。
- **板塊領漲跌**：科技 XLK +0.8%（`us_market.sectors.科技.pct`）領漲，公用事業 -0.84%（`us_market.sectors.公用事業.pct`）、必需消費 -0.36% 領跌；金融 +0.45%、能源 +0.35% 緊隨。
- **權重股分化**：谷歌 +1.34%、亞馬遜 +0.59% 領漲；英偉達 -1.17%、Meta -1.24%、蘋果 -0.94%、特斯拉 -0.8% 領跌，微軟近平盤（`us_market.megacap` 各項 `pct`）。
- **傳導判斷**：美股科技 ETF 雖漲但核心權重股走弱，且中概股 ADR 表現分化（見模組 3），對港股科網開盤構成壓制；金融板塊美港同步偏強，或支撐恒指大市權重。

---

## 2. 宏觀與資產
**結論：高利率、強美元、低波動環境維持，黃金原油回落，風險偏好修復但利率敏感資產承壓。**

- **美債收益率**：10 年期 5.045%（`rates_assets.yields.y10`）、5 年期 4.871%（`rates_assets.yields.y5`），長端高位震盪，**2 年期數據暫缺**（`rates_assets.yields.note`），利差隱含曲線平坦化，對高估值成長股估值壓制持續。
- **美元指數**：DXY 102.246（`rates_assets.dxy.last`），+0.05%（`rates_assets.dxy.pct`），**數據日期 2026-10-29**（`rates_assets.dxy.as_of`），強美元限制港股資金流入彈性。
- **大宗商品**：WTI 原油 101.335（`rates_assets.commodities.WTI原油.last`），較前收跌 1.4%；COMEX 黃金 4,036.86（`rates_assets.commodities.COMEX黃金.last`），較前收跌 0.36%，避險溢價退燒。
- **波動率**：VIX 16.91（`rates_assets.vix.last`），-3.48%（`rates_assets.vix.pct`），**數據日期 2026-10-28**（`rates_assets.vix.as_of`），處年內低位區間，市場恐慌情緒極低；VHSI 本期數據暫缺，參考 VIX 低位推測港股隱波同步偏低。

---

## 3. ADR 盤前折價
**結論：核心權重 ADR 普遍輕微折價，騰訊、美團、京東折價 0.3%-1%，阿里、百度、網易微溢價，綜合指向恒指/恒科低開 0.3%-0.5%。**

| 股票 | ADR 收盤 | 折算港幣 | 港股昨收 | 折溢價 | 關鍵字段 |
|------|----------|----------|----------|--------|----------|
| 騰訊 | 49.24 | 386.3 | 387.6 | **-0.33%**（折價） | `adr.rows[0].implied_hkd` / `adr.rows[0].hk_prev_close` / `adr.rows[0].discount_pct` |
| 阿里 | 100.96 | 99.01 | 98.9 | **+0.11%**（溢價） | `adr.rows[1].implied_hkd` / `adr.rows[1].hk_prev_close` / `adr.rows[1].discount_pct` |
| 美團 | 17.96 | 70.45 | 71.2 | **-1.05%**（折價） | `adr.rows[2].implied_hkd` / `adr.rows[2].hk_prev_close` / `adr.rows[2].discount_pct` |
| 京東 | 25.45 | 99.83 | 100.1 | **-0.27%**（折價） | `adr.rows[3].implied_hkd` / `adr.rows[3].hk_prev_close` / `adr.rows[3].discount_pct` |
| 百度 | 79.5 | 77.96 | 77.15 | **+1.05%**（溢價） | `adr.rows[4].implied_hkd` / `adr.rows[4].hk_prev_close` / `adr.rows[4].discount_pct` |
| 網易 | 112.45 | 176.44 | 176.1 | **+0.19%**（溢價） | `adr.rows[5].implied_hkd` / `adr.rows[5].hk_prev_close` / `adr.rows[5].discount_pct` |

- **指向性**：權重股加權平均偏折價，恒生科技指數成分股折價幅度略大，預期恒科開盤較恒指相對弱勢。

---

## 4. 夜期與期指
**結論：恒指期貨夜盤收 23,015，較現貨昨收 23,095 貼水 80 點，但基差數據標記異常，僅供參考；OI 數據暫缺。**

- **期貨價格**：最新 23,015.43（`futures.futures.last`），高 23,179 / 低 22,938，前收 23,050（`futures.futures.prev`）。
- **現貨參考**：恒指現貨昨收 23,094.83（`futures.hsi_cash.prev_close`）。
- **基差**：-15.9 點（`futures.basis`），**該數據異常，僅供參考**（`futures.basis_suspect: true`），備註期貨時間點 14:14:28 疑為日盤收盤價（`futures.note`）。
- **未平倉合約**：**本期數據暫缺**（`futures.oi_note`），無法判斷多空換倉力度。
- **開盤指向**：期貨隱含開盤較現貨昨收低開約 80-100 點，對應 22,995-23,015 區間。

---

## 5. 南向資金
**結論：本期數據暫缺，無法判斷資金流向趨勢，需關注開盤後實時數據補齊。**

- **狀態**：東財接口返回佔位值，休市未刷新（`southbound.status: "missing"` / `southbound.note`）。
- **風險提示**：南向資金近期為港股重要增量資金來源，缺乏前一日淨流入/流出數據（`southbound.today` 為空、`southbound.history` 為空），無法評估外資對 A 股回調的對沖力度，開盤後須密切監控實時成交額與淨流向。

---

## 6. 權重板塊速覽
**結論：金融/電信/消費內需板塊偏強，科網/互聯網/消費電子偏弱，能源中性。**

| 板塊 | 美股對應板塊表現 | 港股昨日表現（`hk_stocks.stocks`） | 今日預期 |
|------|------------------|-----------------------------------|----------|
| **科網/互聯網** | XLK +0.8% 但巨頭多跌 | 騰訊 -1.96%、阿里 -2.53%、美團 -1.33%、京東 -0.85%、快手 -1.85% | **偏弱**：ADR 折價+美股巨頭走弱+A 股科技大跌，反彈需待南向資金確認 |
| **金融/銀行** | XLF +0.45% | 滙豐 +0.22%、建行 +2.12%、工行 +2.43%、中行 +1.74%、友邦 +1.76%、平安 +3.10% | **偏強**：估值低位、息差預期穩、南向配置防禦屬性，可關注能否領漲大市 |
| **電信/運營商** | 無直接對標 | 中移動 +0.96% | **偏強**：高股息防禦屬性受追捧，關注 79 關口支撐 |
| **能源/油氣** | XLE +0.35%、WTI -1.4% | 中海油 -0.17% | **中性**：油價回落抵消板塊動能，關注原油期貨夜盤向上修復情況 |
| **內房/地產** | 無直接對標 | 數據未覆蓋核心標的 | **觀望**：高利率環境下融資端壓力未解，政策端無新催化劑前維持震盪 |
| **消費/製造** | XLY -0.1%、XLP -0.36% | 小米 +1.02%、安踏 -0.42%、創科 -1.43% | **分化**：小米受 AI/汽車題材支撐，耐用消費品受宏觀預期拖累 |

---

## 7. 港股今日焦點
**結論：A 股暴跌為核心利空，日經獨強難扭弱勢，港股焦點在「23,000 保衛戰」與「金融股能否對沖科網下行」。**

- **亞太市場**：日經 +0.97%（`global.asia.日經225.pct`，**數據日期 2026-10-29**），韓國 -1.26%（`global.asia.韓國KOSPI.pct`），台灣 -1.42%（`global.asia.台灣加權.pct`），**半導體產業鏈聯動下行拖累台韓**。
- **A 股表現**：上證 -0.79%、深證 -2.53%、創業板 -3.70%（`global.a_share` 各項 `pct`），**全天單邊下行，成交額縮量（推測）**，對港股情緒構成直接打擊。
- **焦點推演（標注為推測）**：
  1. **A 股獨立下行 vs 港股跟隨回調**：若南向資金開盤轉淨流入，港股或展現「強於 A 股」韌性；若南向同步流出，恒指恐測試 22,900 牛證密集區。
  2. **平安/銀行股能否扛指數**：平安昨日 +3.1% 放量，若今日續強可對沖科網權重下跌，維持指數在 23,000 上方。
  3. **美團/京東財報前預期**：美團 ADR 折價 1%，京東微折價，市場靜待財報季啟動，短線缺乏催化劑。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**結論：僅有 2026-10-28 單日快照，無前一日數據對比，無法判斷增減倉方向；僅觀察到核心股票高度集中於中央結算（滬/深港股通）及大型託管行。**

- **騰訊 (00700)**：中央結算 (A00003/A00004) 合計 ~12%，滙豐託管 32.09%（`ccass.data.00700.top[0].pct`），前八大佔比超 60%。
- **阿里 (09988)**：滙豐 32.65%、花旗 13.62%、中央結算合計 ~9.8%（`ccass.data.09988.top`）。
- **美團 (03690)**：滙豐 33.86%、中央結算 (A00004) 11.24%、花旗 7.77%（`ccass.data.03690.top`）。
- **四大行/中移動/平安**：同樣以中央結算（南向資金代持）及滙豐/花旗/渣打為主，結構穩定。
- **提示**：**本期無歷史對比數據，無法識別「明顯增倉/減倉參與者」**，後續需引入逐日差分數據方可產出信號。

---

## 9. 牛熊證街貨分布分析
**結論：熊證佔比 52.7% > 牛證 47.3%，多空雙方在 23,000-23,500 形成密集對峙，下方 22,800-22,500 牛證重倉提供階梯式支持。**

- **整體比例**：牛證 47.3% : 熊證 52.7%（`cbbc_street.ratio`，**數據日期 2026-10-28 收市後**），市場略偏謹慎。
- **牛證支持帶（下方重倉）**：
  - 22,500：1,184.8 萬張（**最強支持**）
  - 22,600：763.7 萬張
  - 22,700：883.1 萬張
  - 22,800：550.8 萬張
  - 22,900：347.9 萬張
  - 23,000：80.5 萬張（`cbbc_street.bull` 陣列）
- **熊證阻力帶（上方重倉）**：
  - 24,000：589.5 萬張（**最強阻力**）
  - 23,800：505.3 萬張
  - 23,600：489.9 萬張
  - 23,500：332.9 萬張
  - 23,400：430.4 萬張
  - 23,300：155.3 萬張
  - 23,200：80.4 萬張（`cbbc_street.bear` 陣列）
- **風險位**：
  - **殺牛風險**：跌破 22,500 將觸發大規模牛證到期/收回，加速下行。
  - **殺熊風險**：衝破 24,000 觸發熊證止損回補，但距離較遠，短線概率低。
  - **短線磁場**：23,000-23,200 為雙方兵力薄弱區，易形成雙向波動。

---

## 10. 關鍵支持/阻力位
**結論：恒指 23,000 為多空分水嶺，下看 22,935/22,800，上看 23,100/23,200；恒科 3,800 關鍵支撐。**

### 恒生指數 (HSI)
| 位置 | 價位 | 依據 | 牛熊驗證 |
|------|------|------|----------|
| **第一阻力** | **23,100** | 現貨昨收 23,095（`futures.hsi_cash.prev_close`）、期貨夜盤高點 23,179（`futures.futures.high`） | 熊證 23,200 (80.4萬張) 為實質壓力，23,100 為心理關口 |
| **第二阻力** | **23,200** | 10/26 高點 23,212（`hsi_history.HSI[4].close`） | 熊證 23,200/23,300/23,400 形成密集阻力帶 |
| **第一支持** | **23,000** | 整數關口、期貨夜盤收盤 23,015（`futures.futures.last`） | 牛證 23,000 (80.5萬張) 為第一道防線 |
| **第二支持** | **22,935** | 10/22 低點 22,935（`hsi_history.HSI[2].close`） | 牛證 22,900 (347.9萬張) 為強力支撐帶 |
| **關鍵防線** | **22,800** | 牛證極重倉 550.8 萬張（`cbbc_street.bull[3]`） | 失守則打開至 22,500 空間 |

### 恒生科技指數 (HSTECH)
| 位置 | 價位 | 依據 |
|------|------|------|
| **第一阻力** | **3,870** | 10/23 收盤 3,872（`hsi_history.HSTECH[3].close`） |
| **第二阻力** | **3,995** | 10/21 收盤 3,995（`hsi_history.HSTECH[1].close`） |
| **第一支持** | **3,800** | 10/27 收盤 3,800（`hsi_history.HSTECH[5].close`）、整數關口 |
| **第二支持** | **3,794** | 10/22 低點 3,794（`hsi_history.HSTECH[2].close`） |
| **關注** | **3,767** | 歷史數據顯示 10/29 收盤 3,767（`hsi_history.HSTECH[7].close`），若屬實則已跌破 3,800，**需開盤核實實時價格** |

---

## 11. 開盤預測總結

### 基準情景 —— **低開震盪，23,000 爭奪（機率 60%）**
- **開盤區間**：22,980 – 23,040
- **核心邏輯**：期貨貼水 80 點 + ADR 加權折價 + A 股大跌拖累情緒，但金融股韌性 + 牛證 23,000/22,900 支撐限制跌幅。
- **觀察點**：開盤首半小時成交額是否超 200 億、南向資金實時淨流向、滙豐/平安是否續強。

### 樂觀情景 —— **收復 23,100，金融領漲反彈（機率 20%）**
- **觸發條件**：
  1. 南向資金開盤大額淨流入（> 30 億）；
  2. A 股早盤快速企穩翻紅（創業板跌幅收窄至 1% 以內）；
  3. 恒指期貨快速拉回 23,100 上方（突破模組 10 第一阻力）。
- **應對**：關注科網權重股（騰訊/阿里/美團）能否跟隨金融股反彈，若量能配合可博短線反抽至 23,200。

### 悲觀情景 —— **破位 22,900，加速下探 22,800/22,500（機率 20%）**
- **觸發條件**：
  1. 夜期/美股期貨轉跌，恒指期貨跌破 22,900（失守模組 10 第二支持）；
  2. 南向資金持續淨流出（> 50 億）；
  3. 美元指數突破 102.5 / 10 年期美債衝高 5.1%。
- **應對**：減倉高 Beta 科網股，防守轉向高股息/低估值銀行股，設定 22,850 為短線止損參考。

---

### 今日重點觀察清單（3-5 條）
1. **A 股開盤方向與成交額**：創業板能否止跌企穩，決定港股風險偏好基調。
2. **南向資金實時淨流向（9:30-10:00）**：是繼續流出邊際改善，還是大幅流出確認趨勢反轉。
3. **恒指 23,000 整數關口攻防**：首小時能否站穩，決定日內多空情緒傾向。
4. **金融權重（滙豐/平安/四大行）能否持續領漲**：若金融板塊回落，大市失去最後支撐。
5. **美團/京東/小米盤中波動率**：ADR 折價股開盤表現將驗證套利資金活躍度與流動性溢價。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use data from JSON only, cite field names in brackets.
3. Mark suspect data or missing data clearly.
4. Traditional Chinese.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's analyze the data first.

**Data Date:** 2026-10-29 (Briefing date), Last trade date: 2026-10-28.

**Module 1: Overnight US Market**
- Indices: DJI +0.19%, SPX +0.28%, IXIC +0.27%. All up slightly.
- Sectors: Tech (XLK) +0.8% leading. Financials +0.45%, Energy +0.35%. Cons Disc -0.1%, Cons Staples -0.36%, Utilities -0.84% lagging.
- Mega caps: Mixed. NVDA -1.17%, AAPL -0.94%, META -1.24%, TSLA -0.8%, MSFT -0.06%. GOOGL +1.34%, AMZN +0.59%.
- Transmission: US market slightly positive, tech sector up but mega cap tech mixed/weak. Slightly positive for Asia open but China tech ADRs mixed.

**Module 2: Macro & Assets**
- Yields: 10Y 5.045% (yields.y10), 5Y 4.871% (yields.y5). 2Y missing (yields.note). Curve flattening/inverting? 10Y-5Y ~17bps. High yields pressure valuations.
- DXY: 102.246 (dxy.last), +0.05% (dxy.pct), as_of 2026-10-29.
- WTI: 101.335 (commodities.WTI原油.last), down from prev 102.78.
- Gold: 4036.858 (commodities.COMEX黃金.last), down from prev 4051.6.
- VIX: 16.91 (vix.last), -3.48% (vix.pct), as_of 2026-10-28. Low volatility, risk-on.
- VHSI: Missing.

**Module 3: ADR Premia/Discount**
- Tencent: ADR last 49.24, implied HKD 386.3 (adr.rows[0].implied_hkd), HK prev close 387.6 (adr.rows[0].hk_prev_close), Discount -0.33% (adr.rows[0].discount_pct). Slight discount.
- Alibaba: ADR last 100.96, implied HKD 99.01, HK prev close 98.9, Premium +0.11% (adr.rows[1].discount_pct). Slight premium.
- Meituan: ADR last 17.96, implied HKD 70.45, HK prev close 71.2, Discount -1.05% (adr.rows[2].discount_pct).
- JD: ADR last 25.45, implied HKD 99.83, HK prev close 100.1, Discount -0.27% (adr.rows[3].discount_pct).
- Baidu: ADR last 79.5, implied HKD 77.96, HK prev close 77.15, Premium +1.05% (adr.rows[4].discount_pct).
- NetEase: ADR last 112.45, implied HKD 176.44, HK prev close 176.1, Premium +0.19% (adr.rows[5].discount_pct).
- PDD: No HK data.
- Overall: Mixed, mostly slight discounts for big caps (Tencent, Meituan, JD), slight premiums for Alibaba, Baidu, NetEase. Net slightly negative for HSI/HSTECH open.

**Module 4: Night Session & Futures**
- HSI Futures (Oct? code 276): Last 23015.43 (futures.futures.last), Prev 23050. High 23179, Low 22938.
- HSI Cash (Last trade 2026-10-28): Prev Close 23094.83 (hsi_cash.prev_close), Last 23031.33.
- Basis: -15.9 (futures.basis), but marked `basis_suspect: true`. Note says futures timestamp 14:14:28 likely day session close, basis for reference only.
- OI: Missing (futures.oi_note).
- Direction: Futures (23015) < Cash Prev Close (23095), suggesting lower open. But data suspect.

**Module 5: Southbound Funds**
- Status: Missing (southbound.status: "missing"). Note: Eastmoney API placeholder, market holiday not updated.
- Action: State data missing, risk prompt.

**Module 6: Sector Outlook**
- Tech/Internet: US Tech +0.8%, but mega caps mixed (NVDA, AAPL, META down). ADRs mixed discounts. HK Tech stocks (700, 9988, 3690) all down yesterday (-1.9% to -2.5%). Expect cautious/weak open.
- Financials: US Fin +0.45%. HK Banks (00005, 00939, 01398, 03988) all up yesterday (+0.2% to +2.4%). China Mobile +0.96%, Ping An +3.1%. Strong relative strength. Expect outperformance.
- Energy: US Energy +0.35%, WTI down ~1.4%. CNOOC (00883) flat -0.17%. Neutral.
- Property: No direct US proxy. HK data not in list but usually sensitive to rates. 10Y yield high (5.045%) negative.
- Consumption: US Cons Disc -0.1%, Cons Staples -0.36%. HK: Xiaomi (01810) +1%, Anta (02020) -0.4%, Kuaishou (1024) -1.8%. Mixed.

**Module 7: HK Today Focus / Asia & A-share**
- Asia: Nikkei +0.97% (global.asia.日經225.pct), Kospi -1.26% (global.asia.韓國KOSPI.pct), Taiwan -1.42% (global.asia.台灣加權.pct). Mixed, China/Taiwan/Korea weak, Japan strong.
- A-share: SH -0.79% (global.a_share.上證指數.pct), SZ -2.53% (global.a_share.深證成指.pct), ChiNext -3.7% (global.a_share.創業板指.pct). Significant selloff.
- Focus: A-share sharp drop weighs on sentiment. Southbound missing (usually support). HK likely to open lower tracking A-share and futures discount. Ping An strength notable.

**Module 8: CCASS Core Holdings (2026-10-28 data)**
- Data available for 00700, 09988, 03690, 00005, 00939, 01398, 00941, 02318.
- Need to compare with previous day to see changes? Only current day snapshot provided. Cannot calculate change without history. Prompt says "list obvious increase/decrease participants". Since only one day data, I can only list top holders. I will note that without previous day data, flow changes cannot be determined, only concentration.
- Top holders mostly custodians (HKSCC, HSBC, Citi, SCB, UBS, MS, GS). Standard.

**Module 9: CBBC Street Distribution (2026-10-28 data)**
- Ratio: Bull 47.3% : Bear 52.7% (cbbc_street.ratio). Bearish bias.
- Bull clusters (Support): 22500 (1184.8), 22600 (763.7), 22700 (883.1), 22800 (550.8). Heavy below current level (23031).
- Bear clusters (Resistance): 23500 (332.9), 23600 (489.9), 23800 (505.3), 24000 (589.5). Heavy above.
- Immediate Resistance: 23200 (80.4), 23300 (155.3), 23400 (430.4), 23500 (332.9).
- Immediate Support: 23000 (80.5), 22900 (347.9).
- Kill levels: Bull certs expire below ~22000-22500. Bear certs expire above ~24000-24100.

**Module 10: Key Support/Resistance**
- HSI History: Recent range 22934 - 23211. 20/50/200 MA not calculated but can infer from history.
  - 2026-10-22 Low: 22934.68
  - 2026-10-26 High: 23211.81
  - Current (28th Close): 23094.83
  - Futures: 23015
- Support 1: 23000 (Psychological + Bull cert cluster 80.5 + Futures level).
- Support 2: 22935 (Oct 22 Low + Bull cluster 22900 347.9).
- Resistance 1: 23100 (Prev Close 23095 + Futures High 23179).
- Resistance 2: 23200 (Bear cluster 80.4 + Oct 26 High 23211).
- HSTECH History: 3767 (29th close? wait, hsi_history HSTECH 2026-10-29 close 3767.39. But briefing date is 29th. This looks like today's close data leaked? Or maybe it's the previous day? Briefing date 29th, last trade date 28th. HSTECH 28th close 3853.72. 29th close 3767.39 appears in history. This is confusing. I will use 28th close 3853.72 as reference.)
  - HSTECH 28th Close: 3853.72.
  - Support: 3800 (Oct 27 close), 3794 (Oct 22 low).
  - Resistance: 3871 (Oct 23), 3995 (Oct 21).

**Module 11: Opening Prediction Scenarios**
- Base: Lower open. Futures discount (-15 pts suspect but directionally lower), A-share heavy selloff, ADR mixed/slight discount, US mega cap tech weak. Range: 22950 - 23050. Prob 60%.
- Bull: Southbound inflow (if data turns positive), A-share stabilizes, HSI reclaims 23100. Trigger: Futures bounce >23050 + Southbound net buy.
- Bear: A-share accelerates down, Futures break 22900 (Bull cert cluster), 10Y yield spikes. Trigger: Futures <22900 + DXY >102.5.

**Watchlist:**
1. A-share open direction (SH/SZ/ChiNext).
2. Southbound flow (real-time).
3. Tencent/Alibaba/Meituan open vs ADR implied.
4. HSI 23000 support / 23100 resistance.
5. Ping An / Banks strength sustainability.

Now drafting the response in Traditional Chinese, Markdown, citing field names.
```

</details>
