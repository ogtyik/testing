# 每日港股盤前簡報（2026-10-27）

> 數據時點：2026-10-26 收盤 / 隔夜美股及夜期
> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b

**數據可用性提示：**

- 南向資金當日數據：數據暫缺（東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺）

---

# 港股盤前市場簡報｜2026-10-27

## 開盤總判斷
**基準情景下，恒指預計於 23,000–23,150 區間開盤（較昨日收市 23,072 點基本持平），多空力量均衡。** 隔夜美股三大指數集體上揚、科技板塊領漲（XLK +1.69%）提供正向外圍支撐；但 ADR 整體折溢價貼近平水（騰訊/阿里微溢價、美團/京東微折價）、夜期最新價（23,072）與現貨收市價（23,072）幾乎零基差、滬深兩市早段下跌（上證 -0.4%、創業板 -1.37%），以及匯豐控股（0005）昨日重挫 4.5% 形成權重拖累，抵銷外圍利好。短線關鍵在 23,000 整數關口及牛證密集支持帶（22,500–22,700）能否企穩。

---

## 1. 隔夜美股盤後分析
**結論：三大指數全線收高，科技/半導體領漲，但巨頭分化明顯（晶片/雲端強、廣告/平台弱），對港股科網傳導偏正但具選擇性。**

- **指數表現**（us_market.indices）：
  - 道瓊斯（DJI）+0.28%（52,361.58）
  - 標普500（SPX）+0.70%（7,676.77）
  - 納指（IXIC）+0.82%（26,169.38）
- **板塊領漲**（us_market.sectors）：科技（XLK +1.69%）、工業（XLI +1.42%）、可選消費（XLY +1.03%）；必需消費（XLP -0.34%）微跌。
- **權重股分化**（us_market.megacap）：
  - 英偉達（NVDA +2.39%）、特斯拉（TSLA +5.21%）、微軟（MSFT +1.54%）領漲；
  - 蘋果（AAPL -1.10%）、Meta（META -1.88%）、谷歌（GOOGL -1.06%）下跌。
- **傳導判斷**：美股半導體/雲端算力鏈強勢利好港股硬科技與 AI 概念；但互聯網廣告/平台巨頭走弱，暗示港股騰訊/美團/阿里短線上行動力受限，需關注南向資金接貨意願。

---

## 2. 宏觀與資產
**結論：美債收益率高位（10Y 逼近 5%）、美元指數偏強（102.08）、VIX 低位（18.39），「高利率、強美元、低恐慌」組合對港股估值構成壓制，但黃金創新高（4,019）顯示避險資金潛在需求。**

- **美債收益率**（rates_assets.yields，日期 2026-10-27）：10Y 4.986%（y10）、5Y 4.824%（y5）、3M 4.025%（y3m）；**2Y 數據暫缺**（note: FRED 逾時，yfinance 無 2Y 符號）。10Y-3M 利差約 96bp，曲線陡峭化。
- **美元指數 DXY**（rates_assets.dxy）：102.078（last），+0.12%（pct），as_of 2026-10-27。
- **大宗商品**（rates_assets.commodities）：
  - WTI 原油 100.665（last），較前收 101.76 回落約 1.1%；
  - COMEX 黃金 4,019.28（last），創歷史新高區間，較前收 4,038.4 微跌 0.47%。
- **VIX**（rates_assets.vix）：18.39（last），-5.45%（pct），as_of 2026-10-26，處年內低位區間，風險偏好修復。
- **VHSI**：本期數據暫缺，無法直接對沖港股波動率預期。

---

## 3. ADR 盤前折價
**結論：核心權重 ADR 整體貼近平水（騰訊/阿里/網易微溢價 0.07%–0.4%，美團/京東/百度微折價 0.08%–0.4%），指向恒指、恒生科技高開低走或窄幅震蕩，缺乏明顯缺口指向。**

| 股份 | ADR 收市 | 折算港幣 | 港股昨收 | 折溢價 | 關鍵字段 |
|------|----------|----------|----------|--------|----------|
| 騰訊（0700） | 49.29 | 386.66 | 386.40 | **+0.07%**（溢價） | adr.rows[0].implied_hkd / hk_prev_close / discount_pct |
| 阿里（9988） | 100.25 | 98.30 | 97.95 | **+0.36%**（溢價） | adr.rows[1].implied_hkd / hk_prev_close / discount_pct |
| 美團（3690） | 18.84 | 73.90 | 74.05 | **-0.21%**（折價） | adr.rows[2].implied_hkd / hk_prev_close / discount_pct |
| 京東（9618） | 25.24 | 99.00 | 99.40 | **-0.40%**（折價） | adr.rows[3].implied_hkd / hk_prev_close / discount_pct |
| 百度（9888） | 77.85 | 76.34 | 76.40 | **-0.08%**（折價） | adr.rows[4].implied_hkd / hk_prev_close / discount_pct |
| 網易（9999） | 118.32 | 185.63 | 184.90 | **+0.40%**（溢價） | adr.rows[5].implied_hkd / hk_prev_close / discount_pct |

*註：折算價已含 USD/HKD 7.8445（adr.usdhkd.last）。拼多多無港股對應數據。*

---

## 4. 夜期與期指
**結論：恒指期貨最新價 23,072 與現貨收市 23,072 基差 +0.18 點（futures.basis），但該數據標記 suspect（futures.basis_suspect: true），時間戳 13:21:21 疑為日盤收盤價，夜盤實時價格暫缺；OI 數據暫缺（futures.oi_note）。綜合 ADR 微溢價，預測開盤貼近 23,070–23,100。**

- 期貨最新：23,072.12（futures.futures.last），前收 23,231.0，日內曾高見 23,306。
- 現貨收市（2026-10-26）：23,071.94（hsi_cash.last），跌 0.6%。
- **風險提示**：基差數據異常，僅供參考；缺乏夜盤即時數據及 OI 變化，無法判斷多空換倉力度。

---

## 5. 南向資金
**結論：本期數據暫缺（southbound.status: missing，note: 東財接口返回佔位值，休市未刷新）。歷史序列（southbound.history）為空，無法判斷連續趨勢。**

- **風險提示**：南向資金為港股增量資金核心風向標，缺失將導致開盤流向判斷盲區。建議開盤後密切留意港股通每日報額使用率及實時淨流入數據，若連續流出將加劇權重股下行壓力。

---

## 6. 權重板塊速覽
**結論：科網受美股半導體帶動有撐，但個股分化；金融受匯豐拖累；能源跟隨油價偏弱；內房/消費缺乏催化劑。**

| 板塊 | 隔夜美股對應 | 港股昨日表現（hk_stocks） | 今日預期與觀察重點 |
|------|--------------|---------------------------|---------------------|
| **科網** | XLK +1.69%，NVDA +2.39% | 騰訊 +0.1%，阿里 -0.46%，美團 -2.84%，京東 -0.7%，小米 -4.09% | **關注騰訊/阿里能否跟隨美股半導體反彈**；美團/小米技術面破位，留意止損盤湧出風險。 |
| **金融** | XLF +0.21% | 匯豐 -4.50%（重挫），建行 +0.76%，工行 +1.88%，中行 +0.83%，友邦 +1.98% | **匯豐權重佔比高，單日跌幅創近期新低**，需觀察是否有機構回補；內銀股相對抗跌。 |
| **能源** | XLE +0.45%，WTI -1.1% | 中海油 +0.59% | 油價回落限制上行，防守屬性為主。 |
| **內房/消費** | XLY +1.03% | 安踏 -2.05%，快手 -1.45% | 內需復甦預期未變，但缺乏具體政策催化，短線隨大市波動。 |

---

## 7. 港股今日焦點
**結論：亞太市場強弱分化（日韓大漲、台股微漲、A 股下跌），港股夾於中間。焦點鎖定：匯豐能否企穩、美團/小米技術修復、南向資金實時向背。**

- **亞太市場**（global.asia，as_of 2026-10-27）：
  - 日經 225 +1.92%（63,384）、**KOSPI +3.84%**（5,679）顯著走強；
  - 台股加權 +0.24%（46,151）。
- **A 股**（global.a_share）：上證 -0.40%、深證 -0.97%、創業板 -1.37%，成交量萎縮，避險情緒升溫。
- **推測焦點**：
  1. **匯豐控股（0005）**：昨日 -4.5% 為近期最大單日跌幅，若今日無法收復 138 港元（約 5 日線），或引發指數殺良性估值股連鎖反應。
  2. **美團（3690）/ 小米（1810）**：均跌破短期均線，ADR 微折價，若南向不進場承接，易再探 70/25 關口。
  3. **半導體/硬科技**：受 NVDA/TSM 美股強勢帶動，中芯國際（0981，未列數據但屬核心）、華虹半導體（1347）或成資金避風港。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**結論：僅有 2026-10-26 單日快照（ccass.date），缺乏前一日數據對比，**無法計算增減倉變化**，僅列示核心權重前三大參與者供參考。**

| 股份 | 第一大參與者 | 持股佔比 | 第二大參與者 | 持股佔比 | 第三大參與者 | 持股佔比 |
|------|--------------|----------|--------------|----------|--------------|----------|
| 騰訊（0700） | HSBC (C00019) | 32.22% | 中央結算 (A00003) | 6.82% | 花旗 (C00010) | 6.47% |
| 阿里（9988） | HSBC (C00019) | 32.66% | 花旗 (C00010) | 13.49% | 中央結算 (A00004) | 4.95% |
| 美團（3690） | HSBC (C00019) | 33.83% | 中央結算 (A00004) | 11.27% | 花旗 (C00010) | 7.72% |
| 匯豐（0005） | HSBC (C00019) | 9.62% | 中央結算 (A00003) | 8.36% | 恒生銀行 (C00018) | 2.94% |
| 建行（0939） | HSBC (C00019) | 14.05% | 中央結算 (A00003) | 12.93% | 花旗 (C00010) | 3.42% |
| 工行（1398） | 中央結算 (A00003) | 33.57% | HSBC (C00019) | 28.25% | 中央結算 (A00004) | 7.34% |
| 中移動（0941） | 中央結算 (A00003) | 9.25% | 中央結算 (A00004) | 3.93% | HSBC (C00019) | 3.51% |
| 平安（2318） | HSBC (C00019) | 40.77% | 中央結算 (A00003) | 9.59% | 花旗 (C00010) | 8.57% |

*數據來源：ccass.data[代碼].top[0-2]；中央結算 (A00003/A00004) 代表滬/深港股通北向持倉。*

---

## 9. 牛熊證街貨分布分析
**結論：牛熊比 46:54（cbbc_street.ratio），熊證佔優；牛證支持帶集中 22,500–22,700，熊證壓力帶集中 23,800–24,000，當前指數 23,072 處「多空均衡區」，向下空間至 22,500 較大，向上需突破 23,600 密集熊證區。**

- **街貨比例**（cbbc_street.ratio，數據日期 2026-10-26 收市後）：牛證 46.0% : 熊證 54.0%。
- **牛證重倉支持帶**（cbbc_street.bull，單位：相對期指張數）：
  - 22,500（1,028.9）、**22,600（997.2）**、**22,700（817.7）**、22,400（806.2） → **核心支持帶 22,500–22,700**。
- **熊證重倉阻力帶**（cbbc_street.bear）：
  - **23,800（724.0）**、**24,000（778.5）**、23,600（535.0）、24,500（222.2） → **核心阻力帶 23,800–24,000**。
- **風險位**：
  - **殺牛風險**：跌破 22,400（牛證密集區下緣）將觸發大量止損，加速下探 22,000。
  - **殺熊風險**：突破 24,100（熊證稀疏區）可引發回補，目標 24,500。

---

## 10. 關鍵支持/阻力位
**結論：技術面與牛熊街貨共振，恒指關鍵區間 22,500–23,800；恒生科技關鍵區間 3,800–3,900。**

### 恒生指數 (HSI)
| 位置 | 價位 | 依據 |
|------|------|------|
| **第一阻力** | 23,211 | 10/26 收市價（hsi_history.HSI[-2].close） |
| **第二阻力** | 23,313 | 10/26 日內高點（hsi_cash.high） |
| **強阻力帶** | 23,800–24,000 | 熊證重倉區（cbbc_street.bear）+ 10/15-16 高點區 |
| **第一支持** | 23,000 | 整數關口 + 期貨/現貨當前價位 |
| **第二支持** | 22,934 | 10/22 低點（hsi_history.HSI[-4].close） |
| **強支持帶** | 22,500–22,700 | 牛證極度密集區（cbbc_street.bull）+ 10/23 低點附近 |

### 恒生科技指數 (HSTECH)
| 位置 | 價位 | 依據 |
|------|------|------|
| **第一阻力** | 3,872 | 10/23 收市價（hsi_history.HSTECH[-3].close） |
| **強阻力** | 3,995 | 10/21 收市價（hsi_history.HSTECH[-4].close） |
| **第一支持** | 3,800 | 整數關口 + 10/27 收市價 3,818 附近（hsi_history.HSTECH[-1].close） |
| **強支持** | 3,794 | 10/22 低點（hsi_history.HSTECH[-5].close） |

*交叉驗證：HSI 22,500–22,700 牛證支持帶與 10/22 低點 22,934 有一定距離，若跌破 22,900 需警惕加速下行；HSTECH 3,800 獲雙重支持（技術+心理）。*

---

## 11. 開盤預測總結

### 基準情景 —— **概率傾向 55%**
- **開盤區間**：23,000 – 23,150（較昨日收市 23,072 點 ±0.3%）。
- **大概率方向**：早段震蕩整理，午市跟隨 A 股/南向資金方向選擇向上或向下突破。
- **核心邏輯**：美股科技正向 + ADR 微溢價 + 期貨零基差 = 開盤持平；但 10Y 收益率 5% 關口、匯豐重挫、A 股弱勢 = 上行受阻。
- **應對觀察點**：
  1. 開盤首 30 分鐘成交量能否超 200 億（流動性確認）。
  2. 匯豐（0005）能否收復 138 港元（5 日線）。
  3. 南向資金實時淨流入轉正與否。

### 樂觀情景 —— **概率傾向 20%**
- **觸發條件**：
  1. 南向資金開盤 1 小時淨流入 > 30 億；
  2. 匯豐高開 > 139 並帶動金融板塊轉紅；
  3. 恒指期貨日盤突破 23,200 並站穩（對應模組 10 第一阻力）。
- **目標位**：衝擊 23,313（10/26 高點）→ 23,500。
- **應對**：輕倉追蹤科網/內銀雙輪驅動，嚴設 23,150 止損。

### 悲觀情景 —— **概率傾向 25%**
- **觸發條件**：
  1. A 股早盤跌幅擴大至 -1.5% 以下；
  2. 夜期/期貨跌破 23,000 整數關口（模組 10 第一支持）；
  3. 美股期貨（開盤前）轉跌 > 0.3%。
- **目標位**：回測 22,934（10/22 低點）→ 22,700（牛證密集帶）。
- **應對**：減倉高 Beta 科網（美團、小米），防守轉向高股息內銀/電信（中移動、建行），關注 22,500 牛證支持帶能否承接。

---

## 今日重點觀察清單（3-5 條）
1. **匯豐控股（0005）價量行為**：能否在 135–138 區間企穩，決定金融權重對指數拖累程度。
2. **南向資金實時淨流向**：開盤首小時方向將定調全天資金面風向（數據源待交易時段刷新）。
3. **10 年期美債收益率 5% 關口攻防**：若站上 5%，港股估值壓力顯著加大；若回落至 4.95% 下方，利好高息股。
4. **恒指 23,000 整數關口及 22,934 缺口支撐**：失守將引發技術性止損，指向牛證密集帶 22,500–22,700。
5. **美團（3690）/ 小米（1810）技術修復**：兩股昨日領跌且 ADR 微折價，若無資金回補，或成今日弱勢標桿。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key constraints:
1. Conclusion first in each module.
2. Use only provided data, cite field names in brackets.
3. Mark suspect data or missing data clearly.
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's parse the data first.

**Date:** 2026-10-27 (Briefing date), Last trade date: 2026-10-26.

**Module 1: Overnight US Market**
- Indices: DJI +0.28% (52361.58), SPX +0.70% (7676.77), IXIC +0.82% (26169.38). All up.
- Sectors: Tech (XLK) +1.69% leading. Industrial +1.42%, Cons Disc +1.03%. Energy +0.45%, Financials +0.21%. Staples -0.34%, Utilities -0.02%, Healthcare 0.0%, Materials +0.14%.
- Megacaps: NVDA +2.39%, TSLA +5.21%, MSFT +1.54%. AAPL -1.10%, GOOGL -1.06%, META -1.88%. Mixed but tech hardware/semi strong.
- Transmission: Positive for Asia tech, but megacap split (software/hardware up, ads/platforms down).

**Module 2: Macro & Assets**
- Yields: 10Y 4.986% (yields.y10), 5Y 4.824%, 3M 4.025%. 2Y missing (note says FRED timeout, yfinance used, 2Y missing). Curve: 10Y-3M ~96bps positive (steep). 10Y-5Y ~16bps.
- DXY: 102.078 (dxy.last), +0.12% (dxy.pct), as_of 2026-10-27.
- WTI: 100.665 (commodities.WTI原油.last), -1.08% vs prev 101.76.
- Gold: 4019.28 (commodities.COMEX黃金.last), -0.47% vs prev 4038.4.
- VIX: 18.39 (vix.last), -5.45% (vix.pct), as_of 2026-10-26. Low fear.
- VHSI: Not provided.

**Module 3: ADR Prem/Disc**
- Tencent (0700): ADR last 49.29, implied HKD 386.66 (adr.rows[0].implied_hkd), HK prev close 386.4 (adr.rows[0].hk_prev_close). Discount +0.07% (adr.rows[0].discount_pct). Slight premium.
- Alibaba (9988): ADR last 100.25, implied HKD 98.30, HK prev close 97.95. Premium +0.36% (adr.rows[1].discount_pct).
- Meituan (3690): ADR last 18.84, implied HKD 73.90, HK prev close 74.05. Discount -0.21% (adr.rows[2].discount_pct). Slight discount.
- JD (9618): ADR last 25.24, implied HKD 99.00, HK prev close 99.40. Discount -0.40% (adr.rows[3].discount_pct).
- Baidu (9888): ADR last 77.85, implied HKD 76.34, HK prev close 76.40. Discount -0.08% (adr.rows[4].discount_pct).
- NetEase (9999): ADR last 118.32, implied HKD 185.63, HK prev close 184.90. Premium +0.40% (adr.rows[5].discount_pct).
- PDD: No HK data.
- Overall: Mixed, mostly flat to slight premium for big caps (Tencent, Alibaba, NetEase), slight discount for Meituan, JD, Baidu. Net positive for HSI open.

**Module 4: Night Session & Futures**
- HSI Futures (Oct contract? code 842): Last 23072.12 (futures.futures.last), Prev 23231.0. High 23306, Low 23085. Time 13:21:21 (looks like day session close time, note says "suspected day session close").
- HSI Cash (Last trade 2026-10-26): Last 23071.94 (hsi_cash.last), Prev Close 23211.81. Change -0.6%.
- Basis: +0.18 (futures.basis), but `basis_suspect: true`. Note: "Futures timestamp 13:21:21 suspected day session close, basis for reference only".
- OI: Missing (futures.oi_note).
- Direction: Futures last (23072) vs Cash last (23071.94) roughly flat. But vs Cash Prev Close (23211.81), both down ~140 pts. Futures night session not clearly captured (timestamp looks like previous day close). Assuming the "last" 23072 is the latest available (maybe night session close or previous day close). The cash market closed at 23071.94 on 2026-10-26. Futures "prev" is 23231. Futures "last" 23072. Futures dropped ~159 pts from its prev close. Cash dropped ~140 pts from its prev close. Futures slightly weaker.
- Open implication: Flat to slightly lower open vs last cash close (23072 vs 23071). But ADR suggests slight premium. Conflict.

**Module 5: Southbound Flow**
- Status: Missing (southbound.status: "missing"). Note: "Eastmoney interface returns placeholder (market closed, quota not refreshed), data unavailable this period".
- History: Empty.
- Action: State unavailable, risk warning.

**Module 6: Sector Outlook**
- Tech: US Tech +1.69%, NVDA +2.39%. ADR Tencent flat, Alibaba +0.36% prem, Meituan -0.21% disc, JD -0.4% disc. HK Tech stocks yesterday (2026-10-26): Tencent +0.1%, Alibaba -0.46%, Meituan -2.84%, JD -0.7%, Xiaomi -4.09%. Weakness in Meituan/Xiaomi. Today: US strength supportive, but ADR mixed. Watch Meituan/Xiaomi rebound or further drop.
- Financials: US Fin +0.21%. HK Banks yesterday: HSBC -4.5% (huge drop), CCB +0.76%, ICBC +1.88%, BoC +0.83%. HSBC drag significant. Ping An +0.54%, AIA +1.98%. Mixed. HSBC weight high.
- Energy: US Energy +0.45%, WTI -1%. CNOOC +0.58% yesterday. Stable.
- Property: No direct US proxy. HK data not detailed in sector list but major developers not in top list. Skip specific.
- Consumption: US Cons Disc +1.03%. HK: Anta -2.05%, Kuaishou -1.45%. Weak.

**Module 7: HK Today Focus / Asia & A-share**
- Asia: Nikkei +1.92% (63384), KOSPI +3.84% (5679), TWSE +0.24% (46150). Strong Asia open.
- A-share: SHCOMP -0.40% (3682.7), SZCOMP -0.97%, ChiNext -1.37%. A-share weak.
- Divergence: Asia strong (Japan/Korea), A-share weak. HK caught in middle.
- Focus: HSBC drop (-4.5%) major drag. Meituan/Xiaomi weakness. Tech ADR support vs HK weakness yesterday. A-share weakness may weigh on sentiment.

**Module 8: CCASS Core Holdings (2026-10-26 data)**
- Data available for 0700, 9988, 3690, 0005, 0939, 1398, 0941, 2318.
- Need to compare with previous day to see changes? Data only shows top holders snapshot for 2026-10-26. No previous day data provided in JSON to calculate change. The prompt says "list obvious increase/decrease participants". Since only one day snapshot, I cannot calculate change. I must state "Data is single-day snapshot, no prior period comparison available, unable to determine changes". Or just list top holders as "current major holders". Prompt says "if available, list only key weights' obvious increase/decrease participants; if not, say unavailable". Since no delta, I will state unavailable for changes, list top holders for reference.

**Module 9: CBBC Street Distribution (2026-10-26 close)**
- Ratio: Bull 46% : Bear 54% (cbbc_street.ratio). Bearish bias.
- Bull supports (Call warrants): Heavy at 22500 (1028.9), 22600 (997.2), 22400 (806.2), 22700 (817.7). Cluster 22400-22700.
- Bear resistances (Put warrants): Heavy at 24000 (778.5), 23800 (724.0), 23600 (535.0), 24500 (222.2). Cluster 23600-24000.
- Current HSI ~23072.
- Immediate support: 22800 (444), 22700 (817), 22600 (997), 22500 (1028). Strong support zone 22500-22700.
- Immediate resistance: 23600 (535), 23700 (32), 23800 (724), 23900 (84), 24000 (778). Strong resistance zone 23800-24000.
- Kill levels: Bull certs kill below 22000-21900 (low volume there). Bear certs kill above 24500.

**Module 10: Key Support/Resistance**
- HSI History: 23211 (10/26), 23093 (10/23), 22934 (10/22), 23651 (10/21), 23867 (10/20), 24186 (10/16), 24062 (10/15).
- Recent range: 22934 - 23211 (last 3 days). 23072 current.
- Support 1: 23000 (psychological), 22934 (10/22 low), 22800 (CBBC heavy).
- Support 2: 22500 (CBBC heavy).
- Resistance 1: 23211 (10/26 close), 23313 (10/26 high).
- Resistance 2: 23600 (CBBC), 23800 (CBBC), 24000 (CBBC/Psych).
- HSTECH History: 3857 (10/26), 3871 (10/23), 3793 (10/22), 3994 (10/21), 4045 (10/20), 4108 (10/16).
- Current ~3817 (10/27 close? wait hsi_history HSTECH 2026-10-27 close 3817.93). Briefing date 2026-10-27. This is today's close? No, briefing is pre-market for 2026-10-27. The history includes 2026-10-27 close 3817.93. That's weird. Maybe data includes today's early close or predicted? Or the "last_trade_date" is 2026-10-26. The history has 2026-10-27 entry. I will treat 2026-10-26 as last close (3857.53). 2026-10-27 data might be indicative or error. I'll use 3857.53 as ref.
- HSTECH Support: 3800, 3793 (10/22 low). Resistance: 3871 (10/23), 3900, 3994 (10/21).

**Module 11: Opening Prediction Scenarios**
- Base: Futures ~23072, Cash close 23071. ADR slight premium (Tencent, BABA). Asia strong (Nikkei/Kospi), A-share weak. HSBC heavy drag. VIX low. Yields high (10Y ~5%).
- Base Scenario: Open flat to slightly lower (-50 to +50 pts), range 23000-23150. Probability 55%.
- Bull Scenario: Southbound inflow (if data turns positive), HSBC stabilizes, Tech follows US semi rally (NVDA), break 23211 (prev close). Trigger: HSI Futures > 23200 + Southbound net buy.
- Bear Scenario: A-share weakness spills over, HSBC continues drop, yields spike, break 23000 -> 22934. Trigger: Futures < 23000 + A-share < -1%.

**Watchlist:**
1. HSBC (0005) stabilization after -4.5% drop.
2. Meituan (3690) / Xiaomi (1810) rebound after heavy sell-off.
3. Southbound Flow direction (data pending).
4. 10Y US Yield holding below 5% / DXY 102.
5. CBBC 23000 magnet / 22800 support.

Now drafting the response in Markdown.
```

</details>
