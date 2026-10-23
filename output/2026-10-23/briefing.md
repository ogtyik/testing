# 每日港股盤前簡報（2026-10-23）

> 數據時點：2026-10-22 收盤 / 隔夜美股及夜期
> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b

**數據可用性提示：**

- 南向資金當日數據：數據暫缺（東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺）

---

# 港股盤前市場簡報｜2026-10-23

## 開盤總判斷
**核心判斷：科網權重受隔夜美股科技大幅回調與 ADR 擴大折價拖累，預期低開；金融、消費或因防禦屬性與 A 股創業板走強而相對抗跌。恒指關鍵支撐 22,800（牛證密集區/近期低位），阻力 23,100（夜期/現貨收盤）與 23,650（5 日線）。南向資金數據缺失，須留意開盤後實際流向確認多空力度。**

---

## 1. 隔夜美股盤後分析
**結論：三大指數普跌，納指領跌近 2.6%，科技七巨頭除蘋果外全線下挫，資金明顯輪動至必需消費、公用事業、醫療等防禦板塊，風險偏好顯著降溫，對港股科網構成直接利空傳導。**

**關鍵數據支撐：**
- 三大指數：道指微漲 0.02%（`us_market.indices.dji.pct`）、標普跌 1.21%（`us_market.indices.spx.pct`）、納指重挫 2.60%（`us_market.indices.ixic.pct`）。
- 板塊輪動：科技 XLK -3.29%（`us_market.sectors.科技.pct`）、金融 XLF +1.09%、必需消費 XLP +3.31%、公用事業 XLU +2.07%、醫療 XLV +1.32%。
- 權重股：輝達 -4.40%、Meta -6.98%、亞馬遜 -4.57%、谷歌 -3.15%、微軟 -2.23%、特斯拉 -3.08%；蘋果逆勢漲 1.23%（`us_market.megacap` 各項 `pct`）。
- 傳導判斷：美股科技賣壓沉重，ADR 階段性定價權轉移至美盤，港股今日開盤將面臨「補跌」壓力，特別是高 Beta 科網股。

---

## 2. 宏觀與資產
**結論：長端美債收益率高企（10Y 近 4.95%），美元指數企穩 101.7，VIX 飆升 14% 至 19 區間，黃金回落、原油震盪；整體環境屬「高利率+避險」組合，不利高估值成長股估值修復。**

**關鍵數據支撐：**
- 美債：10Y 4.953%（`rates_assets.yields.y10`）、5Y 4.768%、3M 4.022%；**2Y 數據暫缺**（`rates_assets.yields.note`），長短利差維持正斜度。
- 美元指數：101.71（`rates_assets.dxy.last`），微漲 0.07%。
- 大宗：WTI 100.30 美元（`rates_assets.commodities.WTI原油.last`）、COMEX 金 4031.33 美元（`rates_assets.commodities.COMEX黃金.last`），較前收回落。
- 情緒：VIX 19.03（`rates_assets.vix.last`），單日暴漲 14.09%（`rates_assets.vix.pct`），恐慌情緒升溫。
- VHSI：**本期數據暫缺**，無法直接對標港股波動率預期。

---

## 3. ADR 盤前折價
**結論：核心權重 ADR 普遍呈現折價，且阿里、京東、網易折價超 2%，顯著大於騰訊、美團（約 1.5%）；預示科網權重開盤面臨補跌壓力，恒指、恒科開盤或以折價幅度加權回落為主。**

**關鍵數據支撐（折價%=`adr.rows[i].discount_pct`）：**
| 股票 | ADR 收盤/變動 | 折算港幣 | 港股昨收 | 折價/溢價 | 判斷 |
|------|---------------|----------|----------|-----------|------|
| 騰訊 | 49.53 (0.00%) | 388.37 | 383.60 | **+1.56%**（溢價） | ADR 持平，港股昨收偏強，溢價縮窄風險 |
| 阿里 | 101.82 (-2.48%) | 99.80 | 97.50 | **-2.51%**（折價） | ADR 大跌，折價擴大，開盤補跌壓力最大 |
| 美團 | 18.47 (0.00%) | 72.41 | 71.85 | **+1.56%**（溢價） | ADR 持平，港股偏強，溢價可持續性存疑 |
| 京東 | 25.68 (-0.43%) | 100.68 | 100.20 | **-2.42%**（折價） | 折價擴大，開盤向下修正概率大 |
| 百度 | 77.98 (-1.07%) | 76.43 | 75.30 | **-1.77%**（折價） | 折價中等，關注 75 關口支撐 |
| 網易 | 118.67 (-3.50%) | 186.10 | 183.60 | **-2.37%**（折價） | ADR 領跌，折價明顯，開盤壓力大 |
| 拼多多 | 79.17 (+0.57%) | — | 無港股 | — | 僅供參考 |

- 匯率：USD/HKD 7.8411（`adr.usdhkd.last`），貼近 7.85 強方兌換保證，資金套利流出壓力潛在存在。

---

## 4. 夜期與期指
**結論：恒指期貨夜盤收 23,105.9，較現貨收盤（23,103.99）微升 1.94 點（`futures.basis`），基差偏正但數據時間標記為日盤收盤價（`futures.note`），**該數據異常，僅供參考**；未平倉合約（OI）數據暫缺（`futures.oi_note`），無法判斷多空換手意圖。**

**關鍵數據支撐：**
- 期貨最新：23,105.93（`futures.futures.last`，時間 13:09:27 疑為日盤收盤）。
- 現貨收盤：23,103.99（`futures.hsi_cash.last`，實為 10/22 收盤價）。
- 基差：+1.94 點（`futures.basis`），**標記為 suspect**。
- 開盤指向：期現貼水/升水微乎其微，技術上中性偏多，但受制於 ADR 折價與外圍利空，實際開盤大機會低於期貨收盤價。

---

## 5. 南向資金
**結論：前一交易日（10/22）南向資金淨流入/流出數據**本期數據暫缺**（`southbound.status` = "missing", `southbound.today` = {}），歷史序列僅有 10/20 佔位值 840 億（`southbound.history[0].total`，單位：億元人民幣，疑為額度而非實際流入），無法判斷連續趨勢。**

**風險提示：** 南向資金為港股增量資金核心觀察指標，缺失將導致盤中資金面判斷盲區，建議開盤後密切關注滬深港通實時成交額與淨流向數據發布。

---

## 6. 權重板塊速覽
**結論：科網承壓、金融分化、消費/醫藥或成避風港、內房/能源偏弱震盪。**

| 板塊 | 核心邏輯 | 重點觀察方向 |
|------|----------|--------------|
| **科網/半導體** | 美股科技 -3.3%，ADR 普遍折價 1.5%-2.5%，高 Beta 特徵放大下行 | 騰訊能否守住 380、阿里 95 關口、小米（昨漲 4.34%）能否脫離美股半導體弱勢 |
| **金融/大銀行** | 美股金融 +1.09%，港銀股息率高、估值低，但滙豐 -0.63% 拖累 | 關注建行 +0.87%、工行 -1.09% 分化，滙豐能否企穩 142 支撐 |
| **消費/醫藥** | 美股必需消費 +3.31%、醫療 +1.32%，安踏 +3.63%、快手 +1.94% 昨領漲 | 防禦屬性獲青睞，關注內需刺激政策落地邊際改善 |
| **能源/原材料** | 油價 100 美元高位，但中海油 -1.03%，美股能源 -0.87% | 原油價格支撐 vs 環球衰退預期博弈，偏區間震盪 |
| **內房/地產** | 無直接數據，A 股上證 -0.31%，創業板 +1.71% 分化 | 關注政策邊際放鬆傳聞，但基本面未見扭轉，謹慎追高 |

---

## 7. 港股今日焦點
**結論：亞太股市全線下跌（日經 -1.09%、韓國 -0.79%、台股 -1.43%），A 股呈現「大盤弱、小盤強」分化（上證 -0.31%、創業板 +1.71%）；港股今日焦點將聚焦於**科網權重能否在 ADR 折價壓力下企穩**，以及**南向資金實際流向**確認。**

**關鍵數據支撐：**
- 亞太：`global.asia.日經225.pct` -1.09%、`global.asia.韓國KOSPI.pct` -0.79%、`global.asia.台灣加權.pct` -1.43%。
- A 股：`global.a_share.上證指數.pct` -0.31%、`global.a_share.深證成指.pct` +0.82%、`global.a_share.創業板指.pct` +1.71%。
- **推測**：A 股資金抱團小盤成長（創業板），若南向資金流入，或帶動港股中小創/生物醫藥（恒生生物科技指數相關）活躍；但大盤藍籌受制於外圍，反彈高度受限。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**結論：CCASS 數據日期為 10/22（`ccass.date`），僅提供前十大持倉人快照，**無增減倉變動數據，本期數據暫缺**，無法識別主動買賣方向。**

**現有快照觀察（僅供參考結構性特徵）：**
- 高度集中於中央結算（`A00003`/`A00004`，代表南向資金）、滙豐託管（`C00019`）、花旗（`C00010`）等代理人賬戶。
- 核心權重（騰訊、阿里、美團、滙豐、建行、工行、中移動、平安）前三大持倉人佔比普遍超 40%-50%，屬典型「代理人持倉」結構，難以直接解讀為機構主動增減倉信號。

---

## 9. 牛熊證街貨分布分析
**結論：數據日期 10/22（`cbbc_street.date`），牛證佔比 58.4% > 熊證 41.6%（`cbbc_street.ratio`），多頭佔優但未極端；街貨分布顯示**下方 22,800-22,500 為密集牛證支持/觸發帶**，**上方 24,000-24,600 為密集熊證阻力/觸發帶**。**

**關鍵數據支撐（單位：相對期指張數，`cbbc_street.bull` / `bear`）：**
- **牛證重倉支持帶（下方觸發風險區）：**
  - 22,800：1,274 萬張（最大單一檔位）
  - 22,700：1,138 萬張
  - 22,500：1,139 萬張
  - 22,400：916 萬張
  - *風險：若跌破 22,800，將引發大規模牛證收回/對沖賣盤，加速下探 22,500。*
- **熊證重倉阻力帶（上方觸發風險區）：**
  - 24,000：241 萬張
  - 24,500：217 萬張
  - 24,600：281 萬張
  - 24,900：227 萬張
  - *機會：若衝破 24,000，熊證收回引發短覆回補，助推上行。*
- **貼價動向：** 現貨 23,104 處於牛熊密集區中間，短期波動或在 22,800-23,600 區間內消化街貨。

---

## 10. 關鍵支持/阻力位
**結論：綜合近期收盤序列（`hsi_history`）、期貨基差、CBBC 街貨交叉驗證，恒指短期關鍵區間鎖定於 **22,800 - 23,650**；恒生科技關注 **3,790 - 3,990** 箱體。**

**恒生指數 (HSI)：**
- **第一支持：22,800** —— 10/22 日內低點 22,803（`futures.hsi_cash.low`）與 CBBC 牛證最大單一檔位 22,800（1,274 萬張）高度重合，**失守將打開 22,500 空間**。
- **第二支持：22,500** —— CBBC 牛證第二大密集區（1,139 萬張），心理關口。
- **第一阻力：23,105** —— 夜期收盤/現貨收盤價（`futures.futures.last` / `futures.hsi_cash.last`），短期均價壓制。
- **第二阻力：23,650** —— 10/21 收盤價（`hsi_history.HSI[5].close`）及 5 日線壓制位。
- **強阻力：24,000** —— CBBC 熊證密集區起始位（241 萬張），整數關口。

**恒生科技指數 (HSTECH)：**
- **支持：3,790** —— 10/22 收盤（`hsi_history.HSTECH[6].close`），近期箱體底。
- **阻力：3,854 / 3,995** —— 10/23 數據顯示收盤 3,854（`hsi_history.HSTECH[7].close`，疑為最新收盤），10/21 收盤 3,995（`hsi_history.HSTECH[5].close`）為關鍵回補缺口位。

---

## 11. 開盤預測總結

### 基準情景 —— **機率 60%**
- **開盤區間**：恒指 22,900 - 23,050（低開 50-200 點）。
- **大概率方向**：早段沖高回落或單邊下探測試 22,800 支撐，科網權重補跌 ADR 折價，金融/消費相對抗跌，成交額縮量。
- **觸發條件**：美股期貨平穩、南向資金中性偏流出、美元指數維持 101.7 上方。
- **觀察點**：騰訊開盤價 vs 388.37（ADR 折算）、阿里能否守 95、成交額是否超 1,200 億。

### 樂觀情景 —— **機率 20%**
- **開盤區間**：恒指 23,100 - 23,200（高開或平開）。
- **觸發條件**：
  1. 南向資金開盤即顯著淨流入（> 20 億）；
  2. 騰訊、美團開盤收復 ADR 折算價（> 388 / > 72.4）；
  3. 恒指期貨迅速站上 23,150 並帶動現貨突破 23,105 第一阻力。
- **應對觀察**：關注 23,200 以上熊證 24,000 檔位是否被動買盤推高，若放量突破可博短線反彈至 23,650。

### 悲觀情景 —— **機率 20%**
- **開盤區間**：恒指 22,700 - 22,850（大幅低開）。
- **觸發條件**：
  1. 夜期/美股期貨盤前轉跌（納指期貨跌超 1%）；
  2. 美元指數衝破 7.85 強方兌換保證觸發套息交易平倉；
  3. 恒指期貨跌破 **22,800**（模組 10 第一支持 / CBBC 牛證最大密集區）。
- **應對觀察**：若跌破 22,800 且成交放大至 1,500 億以上，留意 22,500 第二支持防守戰，風險控制優先，避免接飛刀。

---

## 今日重點觀察清單
1. **騰訊/美團開盤價 vs ADR 折算價（388.37 / 72.41）**：驗證核心權重溢價是否可持續，決定科網帶動指數方向。
2. **阿里/京東/網易補跌幅度**：ADR 折價 2.4%-2.5%，開盤若跌幅超 3% 需警惕恐慌性拋售蔓延。
3. **恒指 22,800 關口攻防**：結合 CBBC 牛證最大密集區（1,274 萬張）與 10/22 低點，失守將觸發結構性調整。
4. **南向資金實時流向（9:30-10:00）**：本期數據暫缺，開盤首半小時淨流入/出將定調全日資金面基調。
5. **美元/港元 7.85 強方兌換保證壓力**：匯率逼近上限將引發套息資金流出，加劇港股流動性收緊預期。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use data from JSON only, cite field names in brackets.
3. Mark suspect data (like basis_suspect: true) and missing data (southbound missing).
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's parse the data first.

**Date:** 2026-10-23 (Briefing date), Last trade date: 2026-10-22.

**Module 1: Overnight US Market**
- Indices: DJI +0.02% (52867.98), SPX -1.21% (7663.43), IXIC -2.6% (26008.86). Nasdaq led decline.
- Sectors: Tech (XLK) -3.29%, Financials (XLF) +1.09%, Energy (XLE) -0.87%, Cons Staples (XLP) +3.31%, Utilities (XLU) +2.07%, Healthcare (XLV) +1.32%. Rotation out of Tech into Defensives/Financials.
- Megacaps: NVDA -4.4%, META -6.98%, AMZN -4.57%, GOOGL -3.15%, MSFT -2.23%, TSLA -3.08%. AAPL +1.23% (outlier).
- Transmission: Negative for HK tech/ADRs. Risk-off sentiment.

**Module 2: Macro & Assets**
- Yields: 10Y 4.953% (yields.y10), 5Y 4.768%, 3M 4.022%. 2Y missing (note says FRED timeout, yfinance used, 2Y missing). Curve steepening? 10Y-3M ~93bps positive.
- DXY: 101.71 (+0.07%) (dxy.last).
- WTI: 100.30 (commodities.WTI原油.last).
- Gold: 4031.33 (commodities.COMEX黃金.last) - slight dip from prev 4060.
- VIX: 19.03 (+14.09%) (vix.last, vix.pct). Spike indicates fear.
- VHSI: Not in data -> "本期數據暫缺".

**Module 3: ADR Premia/Discount**
- Tencent: ADR last 49.53, Implied HKD 388.37, HK Last 383.6. Discount 1.56% (adr.rows[0].discount_pct). ADR flat (0.0%), HK +0.31%.
- Alibaba: ADR 101.82 (-2.48%), Implied 99.80, HK Last 97.5. Discount 2.51% (adr.rows[1].discount_pct). ADR down more than HK up.
- Meituan: ADR 18.47 (0.0%), Implied 72.41, HK Last 71.85. Discount 1.56% (adr.rows[2].discount_pct).
- JD: ADR 25.68 (-0.43%), Implied 100.68, HK Last 100.2. Discount 2.42% (adr.rows[3].discount_pct).
- Baidu: ADR 77.98 (-1.07%), Implied 76.43, HK Last 75.3. Discount 1.77% (adr.rows[4].discount_pct).
- NetEase: ADR 118.67 (-3.5%), Implied 186.10, HK Last 183.6. Discount 2.37% (adr.rows[5].discount_pct).
- PDD: ADR 79.17 (+0.57%), HK null.
- USDHKD: 7.8411 (adr.usdhkd.last).
- Direction: Wider discounts on Alibaba, JD, NetEase suggest negative opening pressure for these heavyweights. Tencent/Meituan discounts moderate.

**Module 4: Night Session & Futures**
- HSI Futures (Night/Last): 23105.93 (futures.futures.last). Time 13:09:27 (suspect: "期貨時點 13:09:27 疑為日盤收盤價").
- HSI Cash Close (Prev): 22934.68 (futures.hsi_cash.prev_close). Wait, hsi_cash.last is 23103.99 (looks like today's intraday? No, briefing_date is 2026-10-23, last_trade_date 2026-10-22. hsi_cash.last 23103.99 with change +169.31 (+0.74%). This looks like the *previous day's* (2026-10-22) close data updated in the feed, or maybe the morning auction? The note says "期貨時點 13:09:27 疑為日盤收盤價". The hsi_cash data shows last 23103.99, prev_close 22934.68. This implies HSI closed at 23103.99 on 2026-10-22 (up 0.74%).
- Basis: Futures (23105.93) - Cash (23103.99) = ~1.94 (futures.basis). Marked suspect (futures.basis_suspect: true).
- OI: Missing (futures.oi_note).
- Direction: Futures slightly above cash close (small premium), but data timestamp suspect. Generally neutral/slightly positive carry into open.

**Module 5: Southbound Funds**
- Today: Empty object (southbound.today).
- History: Only 2026-10-20 shows 8.40 billion (southbound.history[0].total). Unit: 100 million RMB? "unit": "億元人民幣". So 840 * 100m = 84 billion? Wait, 840 "億元" = 84 billion RMB. That seems high for a single day. Usually ~10-20bn. But data says 840. Let's check sh2hk/sz2hk: 4,200,000 each? That looks like placeholder data (4.2m shares? or 4.2bn?). The note says: "東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺" (Placeholder, market closed not updated, net inflow = daily quota).
- Status: Missing.
- Conclusion: Data missing for 2026-10-22. Cannot assess trend.

**Module 6: Sector Outlook**
- Tech/Internet: Negative lead from US (NVDA -4.4%, META -7%, XLK -3.3%). ADR discounts widening. HK Tech names (Tencent, Alibaba, Meituan, Xiaomi) likely pressure. Xiaomi HK +4.34% yesterday (hk_stocks.01810.pct) - divergence?
- Financials: US Financials +1.09%. HK Banks mixed (HSBC -0.63%, CCB +0.87%, ICBC -1.09%). Ping An +1.28%. Neutral to slightly positive.
- Energy: Oil ~$100. CNOOC -1.03% yesterday. Neutral.
- Property: No direct data, but China stimulus hopes vs rate pressure. A-share CSI 300 / SSE -0.31%, ChiNext +1.71%. Mixed.
- Consumption: US Cons Staples +3.3%. HK Consumption (Anta +3.63%, Kuaishou +1.94%) strong yesterday. May hold up.

**Module 7: HK Today Focus**
- Asia: Nikkei -1.09%, Kospi -0.79%, Taiwan -1.43% (global.asia). Broad decline.
- A-Share: SSE -0.31%, SZSE +0.82%, ChiNext +1.71% (global.a_share). Divergence: Small caps/Tech (ChiNext) up, Large caps (SSE) down.
- HK Focus: Follow-through on US Tech selloff. ADR discounts imply gap down for Alibaba, JD, NetEase. Tencent/Meituan smaller discount. Watch if HK buyers absorb ADR selling. Xiaomi strength (+4.3% yesterday) vs US semiconductor weakness. *Speculation*.

**Module 8: CCASS Changes (Simplified)**
- Data date: 2026-10-22 (ccass.date).
- Only top holders listed, no *change* data (delta) provided in JSON. The prompt asks for "明顯增倉/減倉參與者" (notable increase/decrease participants). Since only snapshot top holders are given, I cannot calculate changes. Must state "本期數據暫缺" regarding *changes*, but can mention top holder concentration.
- Top holders mostly custodians (HKSCC, HSBC, Citi, SCB, UBS, MS, GS). No clear "smart money" directional signal from static snapshot.

**Module 9: CBBC Street Distribution**
- Date: 2026-10-22 (cbbc_street.date).
- Ratio: Bull 58.4% : Bear 41.6% (cbbc_street.ratio). Bullish skew.
- Bull Concentration: 22800 (1274k), 22700 (1138k), 22500 (1139k), 22400 (916k). Strong support cluster 22400-22800.
- Bear Concentration: 24000 (241k), 24500 (217k), 24600 (281k), 24900 (227k). Resistance cluster 24000-24900.
- Current HSI ~23104. Price is above main bull support (22800), below bear resistance (24000).
- Kill levels: Bull certs knocked out below ~22000-22200 (low open interest there). Bear certs knocked out above 24000-24100 (low OI at 24100 only 5.2k, then 24000 241k). *Correction*: Bear certs are knocked out if price goes *up* past call price. Bull certs knocked out if price goes *down* past call price.
- Bull certs (Long) have call prices *below* current price. If market falls to those levels, they get knocked out. High OI at 22800, 22700, 22500 -> Support/Trigger zones.
- Bear certs (Short) have call prices *above* current price. If market rises to those levels, they get knocked out. High OI at 24000, 24500, 24600, 24900 -> Resistance/Trigger zones.
- Risk: Gap down towards 22800 triggers bull knock-outs (selling pressure). Gap up towards 24000 triggers bear knock-outs (short covering rally).

**Module 10: Key Support/Resistance**
- HSI History: 22934 (10/22 close), 23651 (10/21), 23867 (10/20), 24062 (10/15), 24314 (10/14), 24345 (10/13). Downtrend.
- Recent Low: 22934 (10/22 close). Intraday low 10/22: 22803 (futures.hsi_cash.low).
- Futures Night: 23105.
- CBBC Bull Support: 22800, 22700, 22500.
- CBBC Bear Resistance: 24000, 24500, 24600.
- HSTECH History: 3793 (10/22), 3994 (10/21), 4045 (10/20). Downtrend.
- Key Levels:
  - HSI Support: 22800 (CBBC cluster / 10/22 low), 22500 (CBBC cluster / psychological).
  - HSI Resistance: 23105 (Futures/Current), 23650 (10/21 close), 24000 (CBBC Bear cluster / Psychological).
  - HSTECH Support: 3793 (10/22 close), 3700 (Psych).
  - HSTECH Resistance: 3854 (10/23 close? wait hsi_history HSTECH 2026-10-23 close 3854.04. This is today's date? Briefing date is 2026-10-23. HSI history shows 2026-10-23 close 23103.64. This implies the "history" data includes the *current* day's close (maybe preliminary) or the briefing is written post-close? Prompt says "盤前簡報" (Pre-market). The data shows "briefing_date": "2026-10-23", "last_trade_date": "2026-10-22". But hsi_history has entry for 2026-10-23. This is confusing. I will treat 2026-10-22 as last trade date. HSI Close 22934.68 (hsi_cash.prev_close) or 23103.99 (hsi_cash.last). The hsi_cash.last 23103.99 with pct 0.74% matches the move from 22934 to 23103. So 23103.99 is the close of 10/22. The hsi_history entry for 2026-10-23 close 23103.64 matches this. So the history file labels the close date as the *next* calendar day? Or it's just the latest record. I will use 23104 as reference close for 10/22.

**Module 11: Opening Prediction Scenarios**
- Base: US Tech selloff + ADR discounts (esp BABA, JD, NTES) -> Gap down open. HSI Futures 23105 vs Cash 23104 (flat). But ADRs imply lower open for heavyweights. Base: Open 22900-23000. Drift lower intraday. Prob 60%.
- Bull: Southbound buying (if data turns positive), A-share ChiNext strength (+1.71%) spills over, Short covering from Bear CBBC knock-outs above 23200/23500. Condition: Futures hold 23100 + Tencent/Meituan hold ADR implied levels.
- Bear: Nasdaq futures drop further (not in data, but risk), ADR discounts widen further, Break 22800 (CBBC Bull KO cluster) -> Accelerate to 22500. Condition: Futures break 22800 + USDHKD strong side (7.85) triggering conversion selling.

**Watchlist:**
1. Tencent/Meituan open vs ADR implied (388/72.4).
2. Alibaba/JD/NetEase gap down magnitude vs ADR discount.
3. HSI 22800 support (CBBC Bull KO / 10/22 Low).
4. Southbound Flow (Data missing, watch for release).
5. USDHKD 7.85 strong side convertibility arbitrage.

Now drafting the response in Markdown.
```

</details>
