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