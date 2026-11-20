# 每日港股盤前簡報（2026-10-26）

> 數據時點：2026-10-23 收盤 / 隔夜美股及夜期
> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b

**數據可用性提示：**

- 南向資金當日數據：數據暫缺（東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺）

---

# 港股盤前市場簡報｜2026-10-26

## 開盤總判斷
**結論：預期高開低走震盪，恒指開盤參考 23,200–23,250 區間（較現貨昨收 +0.5%～+0.7%），但缺乏持續向上動能。**  
- **關鍵支撐**：隔夜美股科技相對抗跌（XLK +0.49%）、騰訊/網易 ADR 升水、恒指期貨升水約 10 點（`futures.basis`）提供開盤墊高基礎。  
- **核心壓制**：道指大跌 1.23%（`us_market.indices.dji.pct`）、亞太股普跌（日經 -0.26%、韓股 -0.75%）、南向資金數據缺失、美債 10 年期逼近 5%（`rates_assets.yields.y10`）限制估值擴張。  
- **操作建議**：開盤追高謹慎，關注 23,250 期貨高位（`futures.futures.high`）能否有效突破，若回落測試 23,000 整數關口（`futures.futures.low`）可留意支撐力度。

---

## 1. 隔夜美股盤後分析
**結論：三大指數全線下跌，道指領跌，科技板塊逆勢微漲，市場風格切換至防守型，對港股科網權重構成「結構性利好、整體利空」的混合訊號。**  
- **指數表現**：道指 -1.23%（`us_market.indices.dji.pct`）、標普 -0.52%（`us_market.indices.spx.pct`）、納指 -0.21%（`us_market.indices.ixic.pct`），成交量均較前日萎縮。  
- **板塊領漲跌**：能源（XLE +2.60%，`us_market.sectors.能源.pct`）、科技（XLK +0.49%，`us_market.sectors.科技.pct`）領漲；必需消費（-1.92%）、可選消費（-1.66%）、金融（-1.32%）領跌。  
- **權重股**：微軟（MSFT +0.66%，`us_market.megacap.MSFT.pct`）獨漲，英偉達（-0.59%）、蘋果（-0.14%）、Meta（-0.96%）均跌，顯示大型科技股缺乏一致性上攻動能。  
- **傳導判斷**：美股科技相對強勢利好港股科網（騰訊、美團、網易），但金融、消費、工業全線走弱，拖累恒指大盤權重股（滙豐、銀行股、內房）承壓。

---

## 2. 宏觀與資產
**結論：高利率、強美元環境持續，黃金創新高對沖風險，油價回落利空能源股，VIX 微升顯示風險偏好邊際下降。**  
- **美債收益率**：10 年期 4.988%（`rates_assets.yields.y10`）、5 年期 4.805%（`rates_assets.yields.y5`）、3 個月 4.032%（`rates_assets.yields.y3m`），長短利差維持正向，2 年期數據暫缺（`rates_assets.yields.note`），高利率環境對高估值成長股構成壓制。  
- **美元指數**：DXY 101.65（`rates_assets.dxy.last`），日跌 -0.16%（`rates_assets.dxy.pct`，as_of 2026-10-26），美元微弱回軟對港股資金流入略具支持。  
- **大宗商品**：WTI 原油 100.98（`rates_assets.commodities.WTI原油.last`），日跌逾 2%（vs prev 103.27），短線利空中海油（00883）等能源權重；COMEX 黃金 4,029.39（`rates_assets.commodities.COMEX黃金.last`）創階段新高，避險情緒升溫。  
- **波動率**：VIX 19.45（`rates_assets.vix.last`），漲 2.21%（`rates_assets.vix.pct`，as_of 2026-10-23），處於中性偏高區間，未見恐慌但風險偏好未全面修復。  
- **VHSI**：本期數據暫缺。

---

## 3. ADR 盤前折價
**結論：核心權重 ADR 整體呈現微幅折價，騰訊、網易例外升水，綜合指向恒指科技開盤參考昨收持平至微跌，大盤受騰訊權重影響或微升開盤。**  
| 股票 | ADR 收盤 | 折算港幣 | 港股昨收 | 折溢價 | 數據來源 |
|------|----------|----------|----------|--------|----------|
| 騰訊 (0700) | 49.44 | 387.8 | 386.0 | **+0.47%**（升水） | `adr.rows[0].discount_pct` |
| 阿里 (9988) | 99.64 | 97.69 | 97.8 | **-0.11%**（折價） | `adr.rows[1].discount_pct` |
| 美團 (3690) | 18.15 | 71.18 | 71.65 | **-0.65%**（折價） | `adr.rows[2].discount_pct` |
| 京東 (9618) | 25.36 | 99.46 | 100.0 | **-0.54%**（折價） | `adr.rows[3].discount_pct` |
| 百度 (9888) | 77.20 | 75.69 | 75.95 | **-0.34%**（折價） | `adr.rows[4].discount_pct` |
| 網易 (9999) | 118.61 | 186.07 | 183.0 | **+1.68%**（升水） | `adr.rows[5].discount_pct` |
| 拼多多 | 79.04 | — | — | 無港股對照 | `adr.rows[6].hk_prev_close` 為 null |

- **指向匯總**：騰訊升水抵消美團、阿里折價，恒生科技指數開盤預期貼近昨收（3,871.66，`hsi_history.HSTECH[-2].close`）。

---

## 4. 夜期與期指
**結論：恒指期貨（12 月合約）報 23,246，較現貨昨收 23,093 升水 153 點（基差 +9.79），暗示高開約 0.66%，但基差數據標記異常，時間戳疑為日盤收盤價，參考價值打折。**  
- **期貨價格**：23,246.44（`futures.futures.last`），高低 23,250 / 23,000（`futures.futures.high` / `futures.futures.low`）。  
- **現貨昨收**：23,093.37（`futures.hsi_cash.prev_close`）。  
- **基差**：+9.79（`futures.basis`），**該數據異常，僅供參考**（`futures.basis_suspect` = true，`futures.note`）。  
- **未平倉合約**：本期數據暫缺（`futures.oi_note`）。  
- **開盤指向**：期貨升水支持高開，但真實夜盤價格未知，開盤後回補基差風險較大。

---

## 5. 南向資金
**結論：本期數據暫缺（`southbound.status` = "missing"，`southbound.note`），無法判斷內資流向對盤面的即時支持力度。**  
- **風險提示**：近期南向資金為港股重要增量資金來源，缺失導致無法驗證開盤高開後的接貨意願，需留意開盤首小時成交額變化作為替代指標。

---

## 6. 權重板塊速覽
**結論：科網分化、金融承壓、能源受油價拖累、內房缺乏催化劑、消費股待基本面驗證。**  
| 板塊 | 隔夜美股對應 | 港股昨收表現 | 今日預期 | 重點觀察 |
|------|--------------|--------------|----------|----------|
| **科網** | XLK +0.49% | 美團 +4.33%、騰訊 +0.88%、網易 +2.13% | **震盪整理**，ADR 混合訊號，關注美團能否守住 75 關口 | 美團動能延續性、騰訊 390 阻力 |
| **金融** | XLF -1.32% | 滙豐 -0.63%、三大行 +0.5%~+1.8% | **偏弱**，美銀股大跌傳導，滙豐權重大拖累指數 | 滙豐 140 支撐、銀行股成交量 |
| **能源** | XLE +2.60% | 中海油 +2.34% | **謹慎**，WTI 回落逾 2% 抵消美股能源強勢 | 油價盤中走勢、中海油 23.5 支撐 |
| **內房/地產** | 缺數據 | 無明顯權重股數據 | **觀望**，高利率環境下缺乏正向催化劑 | 政策消息面、美元指數走勢 |
| **消費** | XLY -1.66%、XLP -1.92% | 安踏 -1.46%、快手 +0.22% | **分化**，高端消費承壓，平台經濟（美團/快手）相對抗跌 | 內需數據、雙十一預售數據 |

---

## 7. 港股今日焦點
**結論：外圍亞太股普跌、A 股縮量橫盤，港股缺乏明確外圍指引，焦點落於「期貨升水兌現度」與「科網權重分化」。**  
- **亞太市場**：日經 -0.26%（`global.asia.日經225.pct`，as_of 2026-10-26）、韓股 -0.75%（`global.asia.韓國KOSPI.pct`，as_of 2026-10-26）、台股 -1.81%（`global.asia.台灣加權.pct`，as_of 2026-10-22，**數據滯後**）。  
- **A 股**：上證 +0.07%（`global.a_share.上證指數.pct`）、深證 -0.54%、創業板 -0.89%，成交量縮量，風險偏好偏弱。  
- **推測焦點**：  
  1. **恒指 23,250 期貨高位**能否轉化為現貨突破（推測）。  
  2. **騰訊/美團雙核帶動**恒生科技指數挑戰 3,900 整數關（推測）。  
  3. **滙豐控股**能否企穩 140，決定大盤權重拖累幅度（推測）。  
  4. **南向資金實時流向**（開盤後首 30 分鐘）將決定午市走勢（推測）。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**結論：本期數據暫缺（僅有 2026-10-23 快照，無增減倉變動數據），無法識別主力資金動向。**  
- **快照提示**：騰訊（0700）、阿里（9988）、美團（3690）前三大參與者均為 HSBC Custody（`ccass.data.00700.top[0].participant` 等）、中登（A00003/A00004）及花旗（C00010），屬長線托管結構，短線變動意義有限。建議關注後續披露的「每日成交活躍參與者」變化。

---

## 9. 牛熊證街貨分布分析
**結論：牛熊比例均衡（50.6%:49.4%，`cbbc_street.ratio`），街貨分佈呈「下方牛證密集、上方熊證分散」格局，指數處於 22,700–23,800 寬幅震盪區間。**  
- **牛證支持帶**：22,600（1,120 萬張）、22,700（921 萬張）、22,500（1,100 萬張）形成強力支撐帶（`cbbc_street.bull` 前三大檔位）。  
- **熊證阻力帶**：24,000（700 萬張）、23,800（549 萬張）、24,600（272 萬張）、24,500（238 萬張）構成分層阻力（`cbbc_street.bear`）。  
- **風險位**：  
  - **殺牛風險**：跌破 22,500 將觸發大量牛證收回，加速下行。  
  - **殺熊風險**：突破 24,000 將引發熊證回補買盤，但街貨密度遠低於下方牛證，向上阻力較大。  
- **當前位置**：期貨 23,246 處於「無人區」，雙向波動空間均較大。

---

## 10. 關鍵支持/阻力位
**結論：恒指上阻 23,250/23,800，下撐 23,000/22,700；恒生科技上阻 3,900/3,995，下撐 3,870/3,794。**  

| 指數 | 關鍵阻力 | 來源/驗證 | 關鍵支持 | 來源/驗證 |
|------|----------|-----------|----------|-----------|
| **恒指 (HSI)** | **23,250** | 期貨高點（`futures.futures.high`） | **23,000** | 期貨低點/整數關（`futures.futures.low`） |
| | **23,800** | 熊證重倉（`cbbc_street.bear` 23800: 549.4） | **22,700** | 牛證重倉（`cbbc_street.bull` 22700: 920.9） |
| | **24,000** | 熊證最密集（`cbbc_street.bear` 24000: 700.3） | **22,600** | 牛證最密集（`cbbc_street.bull` 22600: 1120.0） |
| **恒生科技 (HSTECH)** | **3,900** | 整數關/近期高點（`hsi_history.HSTECH[-3].close` 3994.77） | **3,870** | 近兩日收盤位（`hsi_history.HSTECH[-2].close` 3871.66） |
| | **3,995** | 10/21 高點（`hsi_history.HSTECH[-4].close` 3994.77） | **3,794** | 10/22 低點（`hsi_history.HSTECH[-5].close` 3793.93） |

- **交叉驗證**：恒指 23,000–23,250 為期貨與牛熊街貨共振區間，突破方向將決定日內趨勢。

---

## 11. 開盤預測總結

### 基準情景 —— **高開震盪，區間 23,150–23,300（機率 60%）**
- **觸發條件**：期貨升水兌現、ADR 混合訊號抵消、南向資金平衡、美股期貨企穩。  
- **觀察點**：開盤首 15 分鐘成交額是否超 150 億、騰訊能否站上 390、滙豐是否跌破 140。

### 樂觀情景 —— **突破 23,250 挑戰 23,500（機率 20%）**
- **觸發條件**：  
  1. 南向資金開盤顯著淨流入（> 30 億）；  
  2. 騰訊、美團雙雙收復 ADR 折價並放量上攻；  
  3. 美元指數跌破 101.5、美債 10 年期回落至 4.9% 下方。  
- **應對**：輕倉追蹤科網動能股，止損設 23,200 下方。

### 悲觀情景 —— **回落測試 23,000 甚至 22,800（機率 20%）**
- **觸發條件**：  
  1. 夜盤美股期貨轉跌超 0.5%；  
  2. 期貨跌破 23,000 整數關（`futures.futures.low`）；  
  3. 亞太盤中加速下跌（日經/韓股跌幅擴大至 1% 以上）。  
- **應對**：減倉高估值科網，防守轉向高股息銀行/電信（中移動、工行），關注 22,700 牛證支持帶得失。

---

### 今日重點觀察清單（3-5 條）
1. **恒指 23,250 關口**：期貨高位兼首個整數阻力，突破與否定日內趨勢。  
2. **騰訊（0700）390 得失**：權重股最大，ADR 升水能否轉化為現貨持續買盤。  
3. **南向資金實時流向**：開盤 9:30–10:00 淨流入/出方向，驗證內資接貨意願。  
4. **美元指數/美債收益率盤中波動**：DXY 101.5、US10Y 4.95% 為關鍵閾值，影響估值錨。  
5. **美團（3690）75 關口支撐**：ADR 折價 -0.65%，若跌破 71.65 昨收將打擊科網信心。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use only provided data, cite field names in brackets.
3. Handle missing data ("數據暫缺") explicitly.
4. Markdown output, Traditional Chinese.
5. Professional, concise tone.
6. Final "Key Watchlist" (3-5 items).

Let's parse the data first.

**Data Overview:**
- **Date:** 2026-10-26 (Briefing date), Last trade date: 2026-10-23.
- **US Market (2026-10-24 close):**
    - DJI: -1.23% (52215.16)
    - SPX: -0.52% (7623.68)
    - IXIC: -0.21% (25955.34)
    - Sectors: Tech +0.49% (XLK), Energy +2.6% (XLE), Financials -1.32% (XLF), Cons Disc -1.66% (XLY), Industrials -1.27%, Cons Staples -1.92%, Health Care -1.11%, Materials -0.74%, Utilities -0.72%.
    - Mega caps: NVDA -0.59%, AAPL -0.14%, MSFT +0.66%, GOOGL -1.24%, AMZN -0.95%, META -0.96%, TSLA -0.63%.
- **Macro/Assets:**
    - Yields (2026-10-26): 10Y 4.988%, 5Y 4.805%, 3M 4.032%. 2Y missing.
    - Commodities (2026-10-26): WTI 100.975 (-2.2% vs prev 103.27), Gold 4029.39 (+0.5% vs prev 4007.9).
    - VIX: 19.45 (+2.21%, as_of 2026-10-23).
    - DXY: 101.65 (-0.16%, as_of 2026-10-26).
- **ADR (vs HK Prev Close 2026-10-23):**
    - Tencent (0700): ADR 49.44 -> Implied HKD 387.8, HK Prev 386.0, **Premium +0.47%**.
    - Alibaba (9988): ADR 99.64 -> Implied HKD 97.69, HK Prev 97.8, **Discount -0.11%**.
    - Meituan (3690): ADR 18.15 -> Implied HKD 71.18, HK Prev 71.65, **Discount -0.65%**.
    - JD (9618): ADR 25.36 -> Implied HKD 99.46, HK Prev 100.0, **Discount -0.54%**.
    - Baidu (9888): ADR 77.2 -> Implied HKD 75.69, HK Prev 75.95, **Discount -0.34%**.
    - NetEase (9999): ADR 118.61 -> Implied HKD 186.07, HK Prev 183.0, **Premium +1.68%**.
    - PDD: No HK data.
    - USDHKD: 7.8438.
- **Futures (2026-10-26 13:09:31 - Note: suspect timestamp, likely day session close):**
    - HSI Futures (Dec? "1207" usually Dec contract): Last 23246.44.
    - HSI Cash (Last trade 2026-10-23): Prev Close 23093.37, Last 23236.65 (+0.62%).
    - Basis: +9.79 (Futures > Cash). **Suspect: true**. Note says timestamp suspicious, basis for reference only.
    - OI: Missing.
- **Southbound:** Missing (Market holiday/not updated).
- **Global Markets (Asia):**
    - Nikkei 225: -0.26% (as_of 2026-10-26).
    - KOSPI: -0.75% (as_of 2026-10-26).
    - TWSE: -1.81% (as_of 2026-10-22 - stale).
    - A-Share (Shanghai): +0.07%, Shenzhen: -0.54%, ChiNext: -0.89%.
- **HK Stocks (Last trade 2026-10-23):**
    - Tencent 389.4 (+0.88%), Alibaba 98.2 (+0.41%), Meituan 74.75 (+4.33%), JD 99.7 (-0.3%), Baidu 75.85 (-0.13%), Xiaomi 26.84 (+0.15%).
    - HSBC 141.6 (-0.63%), CCB 9.845 (+0.82%), ICBC 7.37 (+1.80%), BoC 5.985 (+0.50%).
    - China Mobile 77.4 (+0.39%), Ping An 48.46 (-1.14%), CNOOC 23.66 (+2.34%), AIA 71.15 (+0.14%), HKEX 372.0 (+0.32%), Techtronic 131.5 (+1.86%), Kuaishou 27.96 (+0.22%), Anta 74.2 (-1.46%).
- **HSI History:** Downtrend from 24314 (Oct 14) to 22934 (Oct 22), slight bounce to 23237 (Oct 26 - wait, data shows 2026-10-26 close 23237.13? But last_trade_date is 2026-10-23. The history includes 2026-10-26 close. This might be the *current* day's data if the briefing is generated *after* close? No, briefing_date is 2026-10-26, last_trade_date 2026-10-23. The history entry for 2026-10-26 might be a placeholder or error in source. I should treat 2026-10-23 as last actual close: 23093.37. The history shows 23237.13 for 2026-10-26. I will assume the 2026-10-23 close (23093.37) is the reference for "yesterday". The futures price 23246 is higher.
- **HSTECH History:** 3871.66 (Oct 23) -> 3872.15 (Oct 26).
- **CBBC Street (Date 2026-10-23):**
    - Ratio: Bull 50.6% : Bear 49.4%.
    - Bull concentrations: 22600 (1120), 22700 (920), 22500 (1099).
    - Bear concentrations: 24000 (700), 23800 (549), 24700 (92), 24600 (272), 24500 (238), 24200 (254).
- **CCASS (Date 2026-10-23):** Top holders listed for 0700, 9988, 3690, 0005, 0939, 1398, 0941, 2318. No *change* data provided, only snapshots. Prompt asks for "明顯增倉/減倉參與者" (notable increase/decrease participants). Since only snapshot is available, I must state "數據暫缺" for changes.

**Structure Plan:**

**開盤總判斷 (Opening Judgement):**
- US markets mixed/weak (Dow -1.2%, Tech flat/slightly up).
- ADRs mostly slight discount (Meituan, JD, BABA, Baidu) except Tencent (+0.47%) and NetEase (+1.68%).
- Futures (suspect) at 23246 vs Cash 23093 (prev close), implying gap up ~150 pts (+0.65%).
- Asia markets down (Nikkei -0.26%, KOSPI -0.75%).
- A-share flat/mixed.
- Southbound missing.
- **Verdict:** Slightly positive open likely tracking futures premium, but US weakness and Asia weakness cap upside. Range-bound.

**Module 1: 隔夜美股盤後分析**
- Indices performance.
- Sectors: Tech (XLK) +0.49% outperformed, Energy +2.6%. Financials, Cons Disc, Staples weak.
- Mega caps: MSFT only gainer (+0.66%), rest down.
- Transmission: US Tech resilience supports HK Tech (Tencent, Meituan), but broad risk-off (Dow -1.2%) weighs on Financials/Property.

**Module 2: 宏觀與資產**
- Yields: 10Y ~4.99% (High), 2Y missing. Curve steepening? (10Y-3M ~95bps). High yields pressure valuations.
- DXY: 101.65 (-0.16%, as_of 2026-10-26). Slight USD weakness supportive for risk assets.
- WTI: 100.98 (-2.2%), Gold: 4029 (+0.5%). Oil down on demand concerns? Gold up on safe haven/geopolitics?
- VIX: 19.45 (+2.21%, as_of 2026-10-23). Elevated but not panic.

**Module 3: ADR 盤前折價**
- List each with discount_pct.
- Tencent +0.47% (Premium), Alibaba -0.11%, Meituan -0.65%, JD -0.54%, Baidu -0.34%, NetEase +1.68%.
- Net average slight discount for heavyweights (Tencent premium offset by Meituan/Alibaba discount). NetEase strong premium.
- Implication: Slightly negative for HSI Tech open vs HK close, but Tencent premium supports index.

**Module 4: 夜期與期指**
- Futures 23246 vs Cash Prev Close 23093. Basis +9.79 (Suspect).
- Futures imply ~150 pts gap up.
- OI missing.
- Direction: Positive open signal from futures, but data quality suspect.

**Module 5: 南向資金**
- Data missing (Eastmoney placeholder). State "本期數據暫缺".
- Risk: Cannot gauge mainland liquidity flow.

**Module 6: 權重板塊速覽**
- Tech: US Tech +0.49%, ADR mixed (Tencent/NetEase premium, Meituan/Alibaba discount). HK Tech closed strong Friday (Meituan +4.3%, Tencent +0.9%). Expect consolidation/range.
- Financials: US Financials -1.32%. HSBC -0.63%, Banks (CCB, ICBC, BoC) up 0.5-1.8% Friday. Divergence. Watch HSBC weight.
- Energy: US Energy +2.6%, WTI -2.2% (today). CNOOC +2.3% Friday. Mixed signals.
- Property: No direct data. US Real Estate not in sectors. High yields negative.
- Consumption: US Cons Disc -1.66%, Staples -1.92%. HK names (Anta -1.46%, Meituan +4.3%). Divergence.

**Module 7: 港股今日焦點**
- Asia down (Nikkei, KOSPI). TWSE stale (-1.8%).
- A-share flat (SH +0.07%, SZ -0.54%).
- Focus: HSI Futures premium realization, Tencent/Meituan follow-through, Bank strength sustainability, Oil price impact on CNOOC.
- *Speculation tagged.*

**Module 8: CCASS 核心權重持倉變動**
- Data is snapshot (2026-10-23), no delta. State "本期數據暫缺（僅有快照無變動數據）".
- Note top holders (HKSCC, HSBC, Citi dominant).

**Module 9: 牛熊證街貨分布分析**
- Data available (2026-10-23).
- Ratio ~50/50 balanced.
- Bull support: 22600-22700 heavy (1120+920k). 22500 (1099k).
- Bear resistance: 24000 (700k), 23800 (549k), 24600 (272k), 24500 (238k), 24200 (254k).
- Immediate resistance 23800-24000. Support 22600-22700.
- Current HSI ~23093 (prev close) / 23246 (futures). In "no man's land" between major clusters.

**Module 10: 關鍵支持/阻力位**
- HSI:
    - Resistance: 23250 (Futures High), 23800 (Bear certs), 24000 (Bear certs heavy).
    - Support: 23000 (Futures Low / Psych), 22700 (Bull certs heavy), 22600 (Bull certs peak).
- HSTECH: History shows 3872 (Oct 23/26). Resistance ~3900-3995 (Oct 21 high). Support ~3793 (Oct 22 low).

**Module 11: 開盤預測總結**
- Base: Open ~23200-23250 (tracking futures), choppy. Prob 60%.
- Bull: Southbound inflow (if data later shows) + Break 23250 futures high + Tech strength. Target 23500.
- Bear: US Futures drop / Asia weakness deepens / Break 23000 support. Target 22800.
- Watchlist.

Now drafting the response in Traditional Chinese.
```

</details>
