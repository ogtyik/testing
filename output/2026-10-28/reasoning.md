The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use only provided data, cite field names in brackets.
3. Mark suspect data or missing data clearly.
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's analyze the data first.

**Data Date:** 2026-10-28 (Briefing date), Last trade date: 2026-10-27.

**Module 1: Overnight US Market**
- Indices: DJI +0.03%, SPX +0.60%, IXIC +1.18%. Tech led (Nasdaq outperformed).
- Sectors: Tech (XLK) +1.7%, Cons Disc (XLY) +1.04%, Materials +0.78%, Utilities +0.71%, Industrials +0.57%. Energy -2.05%, Staples -0.92%, Financials -0.25%, Health -0.06%.
- Mega caps: NVDA +0.9%, AAPL +0.93%, MSFT -0.24%, GOOGL +1.19%, AMZN +1.61%, META -1.64%, TSLA +4.04%.
- Transmission: Positive for HK tech/ADRs, negative for energy/financials.

**Module 2: Macro & Assets**
- Yields: 10Y 4.993% (yields.y10), 5Y 4.84% (yields.y5), 3M 4.04% (yields.y3m). 2Y missing (yields.note). Curve steepening? 10Y-3M ~95bps.
- DXY: 102.426 (dxy.last), +0.1% (dxy.pct), as_of 2026-10-28.
- WTI: 101.496 (commodities.WTI原油.last), +1.6% vs prev 99.9.
- Gold: 4043.119 (commodities.COMEX黃金.last), -0.77% vs prev 4074.6.
- VIX: 17.52 (vix.last), -4.73% (vix.pct), as_of 2026-10-27. Low fear.
- VHSI: Missing.

**Module 3: ADR Prem/Disc**
- Tencent: ADR last 49.55 (adr.rows[0].adr.last), HK prev close 385.2 (adr.rows[0].hk_prev_close), Implied HKD 388.7 (adr.rows[0].implied_hkd), Discount +0.91% (adr.rows[0].discount_pct). *Wait, positive discount_pct means premium? Usually discount_pct = (Implied - HK)/HK. 388.7 vs 385.2 -> +0.91% Premium.*
- Alibaba: ADR 100.24, HK prev 97.0, Implied 98.29, Discount +1.33% (Premium).
- Meituan: ADR 18.41, HK prev 71.85, Implied 72.21, Discount +0.5% (Premium).
- JD: ADR 25.57, HK prev 99.05, Implied 100.29, Discount +1.26% (Premium).
- Baidu: ADR 78.27, HK prev 75.25, Implied 76.75, Discount +1.99% (Premium).
- NetEase: ADR 114.09, HK prev 178.5, Implied 179.0, Discount +0.28% (Premium).
- PDD: No HK data.
- USDHKD: 7.8446 (usdhkd.last).
- Direction: Broad premium suggests positive open for HSI/HS Tech.

**Module 4: Night Session & Futures**
- HSI Futures (Night/Last): 23075.92 (futures.futures.last), High 23140, Low 22978. Time 13:55:13 (likely day session close previous day? Note says "疑為日盤收盤價").
- HSI Cash Prev Close: 23041.32 (futures.hsi_cash.prev_close).
- Basis: -10.79 (futures.basis), suspect=true (futures.basis_suspect). Futures < Cash (Backwardation/Discount).
- OI: Missing (futures.oi_note).
- Direction: Futures slightly above prev close (23075 vs 23041), but discount to cash close (23086). Slightly positive bias vs prev close, but basis suspect.

**Module 5: Southbound Funds**
- Status: Missing (southbound.status). Note: "東財南向接口返回佔位值...本期數據暫缺".
- Action: State missing, risk alert.

**Module 6: Sector Outlook**
- Tech/Internet: Positive (US Tech +1.7%, ADR Premiums, Nasdaq +1.18%). Focus Tencent, Alibaba, Meituan, JD, Baidu.
- Financials: Mixed. US Financials -0.25%. HSBC +2.23% (hk_stocks.00005.pct), Banks mixed (CCB -0.25%, ICBC +0.66%, BoC -0.17%). Ping An -0.70%.
- Energy: Negative. US Energy -2.05%, WTI up but CNOOC -1.07% (hk_stocks.00883.pct).
- Property: No direct data, but China A-share up (SH +0.68%, ChiNext +2.65%) supportive.
- Consumption: US Cons Disc +1.04%. HK: Anta -0.07%, Kuaishou +0.29%, Xiaomi -0.70%.
- Industrials: Tech Hardware (Techtronic +1.53%).

**Module 7: HK Today Focus**
- Asia: Nikkei +1.31%, Kospi +6.62% (Huge jump, check data: 6011 vs 5638), TWSE +2.04%.
- A-Share: SH +0.68%, SZ +1.60%, ChiNext +2.65%.
- Focus: Strong regional tailwind. Tech/China growth names in focus. Watch if HK follows A-share/Asia momentum.

**Module 8: CCASS Core Holdings**
- Date: 2026-10-27 (ccass.date).
- Data available for all 8 requested names.
- Need to spot *changes*? Data only shows top holders snapshot, not daily change. The prompt asks for "明顯增倉/減倉參與者" (obvious increase/decrease participants). Since only snapshot provided, I cannot calculate change. I must state "本期僅提供持倉快照，無變動數據可供比較" or similar. I will list top holders for reference but note lack of delta.

**Module 9: CBBC Street Distribution**
- Date: 2026-10-27 (cbbc_street.date).
- Ratio: Bull 46% : Bear 54% (cbbc_street.ratio).
- Bull concentrations: 22500 (1060.7), 22600 (863.3), 22400 (806.3). Support zone 22400-22600.
- Bear concentrations: 24000 (657.0), 23800 (555.2), 23600 (481.9). Resistance zone 23600-24000.
- Current HSI ~23086. Between support and resistance. Bear side heavier.

**Module 10: Key Support/Resistance**
- HSI History: Recent range 22934 - 23211. Prev close 23086.
- Futures: 23075.
- CBBC: Support 22400-22600 (thick bull), Resistance 23600-24000 (thick bear).
- Immediate: 23000 (psychological), 23157 (recent high), 23211 (10/26 close).
- Downside: 23023 (recent low), 22934 (10/22 low), 22500 (CBBC heavy bull).

**Module 11: Opening Prediction Scenarios**
- Base: Flat to slightly higher. ADR premiums + Asia strength vs Futures discount/suspect + Bearish CBBC skew. Range 23000-23150. Prob ~55%.
- Bull: Southbound inflow (if data later shows), Break 23157 (recent high) + 23211. Trigger: Tech rally continuation.
- Bear: Break 23000 / 22934. Trigger: US Futures turn down, Profit taking on ADR premium fade.

**Watchlist:**
1. HSI 23000/23150 pivot.
2. Tencent/Alibaba/Meituan open vs ADR implied.
3. Southbound flow (when released).
4. A-share momentum sustain.
5. CBBC 22500 support / 23600 resistance test.

Now drafting the response in Traditional Chinese, Markdown, following the 11 modules.