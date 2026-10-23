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