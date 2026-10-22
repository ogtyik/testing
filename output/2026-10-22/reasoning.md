The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use data from JSON only, cite field names in brackets.
3. Mark suspect data (like basis_suspect: true) and missing data (southbound missing).
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final watchlist of 3-5 items.

Let's parse the data first.

**Date:** 2026-10-22 (Briefing date), Last trade date: 2026-10-21.

**Module 1: Overnight US Market**
- Indices: DJI +0.69% (52856), SPX +0.58% (7757), IXIC +1.05% (26702). All up.
- Sectors: Tech (XLK) +1.67% leading. Financials +0.57%, Industrial +0.91%. Staples -0.73%, Healthcare -0.49% lagging.
- Megacaps: NVDA +2.54%, TSLA +3.41%, AAPL +1.32%. GOOGL -1.62%, AMZN -0.1%.
- Transmission: US tech strength positive for HK tech/ADRs, but HK market fell sharply yesterday (-3.16%). Divergence.

**Module 2: Macro & Assets**
- Yields: 10Y 5.146%, 5Y 4.972%, 3M 4.063%. 2Y missing (FRED timeout, yfinance no 2Y). Curve: 10Y-3M ~108bps positive (steep). 10Y-5Y ~17bps.
- DXY: 101.48 (-0.12%). Slightly weaker USD.
- WTI: 99.44 (+2.35% from prev 97.15). Oil up.
- Gold: 4105.98 (-1.06% from prev 4150). Gold down.
- VIX: 16.68 (-3.64%). Complacency/low fear.
- VHSI: Not in data -> "Data unavailable".

**Module 3: ADR Prem/Disc**
- Tencent (0700): ADR last 50.35 (flat), HK last 381.0 (-3.25%). Implied HKD 394.9. Discount +0.28% (Premium actually, since positive discount_pct means ADR implied > HK close? Wait. `discount_pct`: 0.28. `implied_hkd`: 394.9. HK prev_close: 393.8. Implied > Prev Close -> Premium. But HK *last* (intraday?) was 381. ADR time 04:05 (pre-market?). HK time null. ADR implies 394.9 vs HK last 381 -> Premium ~3.6%. But field `discount_pct` is 0.28% (vs prev_close 393.8). So ADR implies slight premium vs yesterday's close.
- Alibaba (9988): ADR -3.87%. HK -6.51%. Implied 102.36 vs HK last 96.95. Discount -1.29% (vs prev_close 103.7). ADR implies discount vs yesterday close, but premium vs today's HK last.
- Meituan (3690): ADR flat. HK -4.69%. Implied 74.67 vs HK last 71.2. Discount -0.05% (vs prev_close 74.7).
- JD (9618): ADR -3.62%. HK -4.82%. Implied 101.14 vs HK last 97.75. Discount -1.52%.
- BIDU (9888): ADR -2.09%. HK -3.67%. Implied 77.27 vs HK last 74.85. Discount -0.55%.
- NTES (9999): ADR -1.7%. HK -6.74%. Implied 192.91 vs HK last 181.4. Discount -0.82%.
- PDD: ADR -3.56%. No HK data.
- General: Most ADRs show discount vs HK prev_close (negative discount_pct), but HK stocks fell more yesterday. ADRs relatively resilient overnight (mostly flat to down less than HK yesterday). Implies positive open for HK tech relative to yesterday's close? Wait. HK *last* in data is 2026-10-22 data? No, `hk_stocks` shows last/pct for 2026-10-22? The `hsi_history` shows 2026-10-22 close 22904. `hk_stocks` shows last prices matching that drop. So the HK data *is* today's (2026-10-22) day session data? But briefing date is 2026-10-22. Usually pre-market briefing is before HK open.
- Check timestamps: `us_market` indices time "2026-10-22 04:37:04" (US close). `adr` ADR times "2026-10-22 04:05:02" (US close/after hours). `hk` data in ADR section: `raw_time`: null. `hk_stocks` source `sina_rt_hk` status ok. `hsi_cash` last 22904, time null. `futures` time "14:34:19" (HK afternoon).
- **Crucial**: The data provided seems to be *end-of-day* data for 2026-10-22 (HK time), but the briefing date is 2026-10-22. The user asks for "盤前簡報" (pre-market briefing) for 2026-10-22.
- However, the data shows HK market *already closed* on 2026-10-22 (HSI close 22904, futures 14:34).
- Wait, `briefing_date`: "2026-10-22". `last_trade_date`: "2026-10-21".
- But `hsi_history` has entry for "2026-10-22" close 22904.
- `hk_stocks` shows prices consistent with 22904 close.
- `futures` time "14:34:19" date "2026-10-22".
- This implies the data snapshot is *after* HK close on 2026-10-22.
- But the prompt asks to write a "港股盤前市場簡報" (HK pre-market briefing) for 2026-10-22 based on this data.
- Contradiction: Data is post-market for 2026-10-22.
- Instruction: "請僅使用這些數據撰寫簡報" (Only use this data to write briefing).
- I must write as if it is pre-market for 2026-10-22, using "overnight" US data (which is 2026-10-21 US close / 2026-10-22 early morning) and "previous close" HK data (2026-10-21).
- However, the HK data in JSON (`hk_stocks`, `hsi_cash`, `hsi_history` for 2026-10-22) represents the *current* session (which looks like it just finished).
- `last_trade_date` is 2026-10-21.
- `hsi_history` shows 2026-10-21 close 23651.87, 2026-10-22 close 22904.08.
- `futures` prev 23657, last 22919.
- `adr` hk section shows `prev_close` 393.8 (Tencent), `last` 381.0.
- `hk_stocks` shows `prev_close` 393.8, `last` 381.0.
- Okay, the "HK data" in the JSON *is* the data for the session of 2026-10-22 (which just happened).
- But the briefing is *for* 2026-10-22 pre-market.
- I will treat the "HK data" (hsi_cash, hk_stocks) as **"昨日收盤/最新可得數據"** (Yesterday's close / Latest available) relative to the briefing time, but the dates are confusing.
- Actually, looking at `briefing_date`: "2026-10-22". `last_trade_date`: "2026-10-21".
- The `hsi_history` includes 2026-10-22. This is likely a data collection artifact where the collector ran after HK close on 2026-10-22.
- **Strategy**: I will write the briefing *as of the morning of 2026-10-22 (HK time)*, using US close (night before) and HK previous close (2026-10-21). I will treat the 2026-10-22 HK data in JSON as "intraday/latest" but since it's a pre-market briefing, I should primarily reference `prev_close` (2026-10-21) for HK stocks and `last_trade_date` 2026-10-21.
- However, the ADR section compares ADR (US 2026-10-21 close) vs HK `prev_close` (2026-10-21). This is correct for pre-market.
- The `hk_stocks` and `hsi_cash` showing 2026-10-22 prices are "suspect" for a pre-market briefing. I will note the discrepancy or use `prev_close` fields.
- The `futures` data shows `prev` 23657 (matches HSI 2026-10-21 close 23651) and `last` 22919 (matches HSI 2026-10-22 close). The note says "期貨時點 14:34:19 疑為日盤收盤價" (Futures timestamp 14:34 suspected day session close).
- **Decision**: I will assume the briefing is written **before HK open on 2026-10-22**. The "HK Market Data" (hsi_cash, hk_stocks) with `last` prices reflecting 22900 are **not available yet**. I must use `prev_close` (23651) and `futures.prev` (23657). The `hsi_history` for 2026-10-22 should be ignored for pre-market context, or treated as "target". But the prompt says "使用這些數據". I will explicitly state: "數據快照顯示港股 10/22 日盤已結束，但本簡報模擬 10/22 盤前視角，以 10/21 收盤數據為基準" (Data snapshot shows HK 10/22 day session ended, but this briefing simulates 10/22 pre-market perspective, based on 10/21 close).
- Actually, better to just follow the data fields: `last_trade_date` is 2026-10-21. `hsi_cash.prev_close` is 23651.87. `futures.prev` is 23657. ADR `hk.prev_close` matches. I will use these as "Last Close". The `last` fields in hk_stocks/hsi_cash are intraday/today's close (which is future relative to briefing). I will **ignore** the `last` fields for HK stocks/HSI in the main analysis (treat as unrealized) but maybe mention in futures/night session context? No, futures `last` is day session.
- **Correction**: The `futures` object has `last`: 22919, `prev`: 23657. `time`: "14:34:19". This is definitely the day session close of 10/22.
- The `adr` data: `adr.time` "04:05" (US time), `hk.prev_close` (10/21 close).
- **Conclusion**: The dataset is mixed. It contains the *actual result* of 10/22. I must write a briefing *for* 10/22 morning. I will base analysis on **10/21 Close (Prev Close)** and **Overnight US/ADR/Futures (Night Session)**.
- The `futures` "night session" isn't explicitly separated. `last` is day close. `prev` is previous day close. There is no night session price explicitly given other than `last` being the final price.
- Wait, `futures.note`: "期貨時點 14:34:19 疑為日盤收盤價，基差僅供參考".
- There is no night session futures price in the data.
- I will have to state: Night session futures data unavailable, using previous close and ADR implication.

**Module 4: Night Futures**
- Futures `last` 22919 (Day close 10/22). `prev` 23657 (Close 10/21).
- Basis 15.53 (suspect: true). HSI Cash `prev_close` 23651. Futures `prev` 23657. Basis ~5.5 pts (Premium). But reported basis 15.53 (suspect).
- OI: Missing.
- Direction: Since we are simulating pre-market 10/22, we don't have night session. We have ADR implication. ADRs mostly discount vs HK prev_close (negative discount_pct), but HK fell sharply yesterday (10/21? No, 10/21 close 23651, 10/20 close 23867. Down ~0.9%). Wait, 10/21 close 23651. 10/22 close 22904 (in data). Big drop on 10/22.
- Okay, I will write the briefing assuming **today is 2026-10-22 morning**. Yesterday (10/21) HSI closed 23651. US markets closed positive overnight. ADRs show mixed discounts. Futures night session data missing.

**Module 5: Southbound**
- Status: missing. "東財南向接口返回佔位值... 本期數據暫缺".
- History: 2026-10-20 Total 840m (placeholder? 4.2m+4.2m=8.4m? Unit 100m RMB? "unit": "億元人民幣". 840 = 84bn? No, 4200000 + 4200000 = 8.4m. 840 units = 84bn. Placeholder values).
- Conclusion: Data unavailable.

**Module 6: Sector Outlook**
- Tech: US Tech +1.67%. NVDA +2.5%. Positive for HK Tech. But ADRs show discounts (Alibaba -3.87%, JD -3.62%). HK Tech heavyweights fell sharply yesterday (10/21? No, 10/21 close 23651 vs 10/20 23867, mild drop. The big drop is 10/22 in data). Wait, `hk_stocks` shows Tencent -3.25%, Alibaba -6.6%, Meituan -4.7% *today* (10/22). Yesterday (10/21) they were at `prev_close`.
- For pre-market 10/22: Yesterday (10/21) close levels: Tencent 393.8, Alibaba 103.7, Meituan 74.7.
- Overnight US: Tech up. ADRs: Tencent flat (implied slight premium), Alibaba -3.87%, Meituan flat.
- Outlook: US strength supportive, but ADR weakness in Alibaba/JD/PDD suggests cautious open for HK Tech.
- Financials: US Fin +0.57%. HK Banks (HSBC, CCB, ICBC) relatively resilient yesterday (-0.6% to -1.5%). High yield support.
- Energy: Oil +2.35%. CNOOC support.
- Property: No direct data. China stimulus hopes vs reality.
- Consumption: US Staples -0.73%, Discretionary flat. HK names (Anta, Kuaishou) down yesterday.

**Module 7: HK Today Focus**
- Asia markets: Nikkei -2.29%, KOSPI -2.95%, TWSE -1.43%. **All down sharply**.
- A-shares: SH -1.37%, SZ -2.55%, ChiNext -3.65%. **Sharp selloff**.
- Context: Regional risk-off. HK likely to gap down at open following regional peers, despite US strength.
- Focus: Whether HK can decouple from A-shares/Asia given US tech strength. Key level: HSI 23000 (psychological), 22888 (intraday low 10/22 in data - but that's future). 10/21 low? Not in history. 10/21 close 23651. 10/20 close 23867. Support 23500/23000.

**Module 8: CCASS**
- Data available for 2026-10-21.
- Tencent (0700): Top holders stable (HSBC 32%, CSD 6.8%+5.1%, Citi 6.5%). No daily change data, only snapshot. "明顯增倉/減倉參與者" requires comparison. Only single date provided. -> State "單日快照，無變動數據，僅供參考持倉結構".
- Alibaba (9988): HSBC 32.6%, Citi 13.4%.
- Meituan (3690): HSBC 33.8%, CSD 11.3%+7.5%.
- HSBC (0005): HSBC 9.6%, CSD 8.4%.
- CCB (0939): HSBC 14%, CSD 13%.
- ICBC (1398): CSD 33.8%, HSBC 28.2%.
- CMobile (0941): CSD 9.3%+4.0%.
- PingAn (2318): HSBC 41.1%, CSD 9.6%, Citi 8.4%.
- Note: High concentration in custodians (HSBC, Citi, CSD) for Southbound/ETF flows.

**Module 9: CBBC Street**
- Date: 2026-10-21 (Post close).
- Ratio: Bull 47.8% : Bear 52.2%. Slight bear bias.
- Bull distribution: Heavy at 23500 (1149), 23400 (704), 23300 (761), 23200 (506), 23100 (488), 23000 (459), 22900 (289). **Support cluster 23000-23500**.
- Bear distribution: Heavy at 24200 (702), 24300 (434), 24400 (389), 24500 (409), 24600 (639), 24700 (266), 24800 (308), 24900 (386), 25000 (230), 25100 (91). **Resistance cluster 24200-24600, 25000**.
- Current HSI (10/21 close): 23651. Between clusters.
- Kill levels: Bull certs knock-out below 22900-23000? Data shows bull certs *at* strikes. Usually street goods are calls (bull) with strike *below* market? No, CBBC: Bull = Call (strike below market), Bear = Put (strike above market).
- Bull strikes listed: 22700 to 23600. Current 23651. So 23600, 23500 are ITM/near. 23000-23500 heavy.
- Bear strikes: 24200 to 25100. Current 23651. OTM. Heavy at 24200-24600, 25000.
- Implication: Resistance 24200-24600 (Bear heavy). Support 23000-23500 (Bull heavy).
- Gap down risk: If open < 23000, bull certs knock out (kill bull), accelerating decline.

**Module 10: Key Levels**
- HSI:
  - Resistance: 23657 (Prev Close/Futures Prev), 23867 (10/20 Close), 24000, 24200-24600 (Bear CBBC).
  - Support: 23500 (Bull CBBC heavy), 23000 (Psych/Bull CBBC), 22888 (Intraday low 10/22 - hindsight), 22518 (52w low).
  - Pivot: 23651 (10/21 Close).
- HSTECH:
  - History: 10/21 Close 3994. 10/22 Close 3784 (data).
  - Resistance: 4000, 4045 (10/20), 4108 (10/16).
  - Support: 3900, 3784 (10/22 low), 3700.
- Cross-verify with CBBC: HSI 23000/23500 support, 24200/24600 resistance aligns.

**Module 11: Scenarios**
- Base: Gap down tracking Asia/A-shares (-1.5% to -2.5%). Open ~23100-23300. Probability 60%.
- Bull: US futures hold gains, Southbound buying appears (data missing), A-shares stabilize. Reclaim 23500 (Bull CBBC cluster). Prob 20%.
- Bear: A-shares accelerate decline, US futures turn lower, break 23000 (Bull CBBC kill zone). Target 22800-22500. Prob 20%.
- Watchlist: 1. A-share open direction. 2. HSI 23000 support / Bull CBBC kill. 3. Tencent/Alibaba ADR vs HK open alignment. 4. Southbound flow (if data releases). 5. Oil/Gold for resource/defensive rotation.

Now drafting the response in Traditional Chinese, Markdown, strict module structure.