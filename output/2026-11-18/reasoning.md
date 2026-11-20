The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first:

**Timing**: 
- collected_utc: 2026-11-18 00:32 UTC (08:32 HKT)
- hk_phase: pre_open
- us_phase: us_afterhours (19:32 ET, after-hours in progress)
- ah_status: live (after-hours still ongoing)
- target_date: 2026-11-18 (today's opening)
- is_pre_open: true

**US Market (Nov 17 close)**:
- DJI: -1.64% (50759.42)
- SPX: -1.03% (7340.53)
- IXIC: -0.74% (24328.38)
- Sectors: All down in regular session, but after-hours mostly up (XLK +2.01%, XLF +0.19%, etc.)
- Megacaps: Mixed regular, mostly up in after-hours (NVDA +4.0%, MSFT +0.62%, GOOGL +1.04%, AMZN +0.74%, META +0.6%, TSLA +0.8%, AAPL -0.48%)

**US Futures (as of 08:30 HKT Nov 18)**:
- ES: +0.66% (7407.345)
- NQ: +1.28% (27422.495)
- YM: +0.24% (50936.9)
- VIX Futures: -4.23% (21.73)
- A50: -0.06% (12654.51)

**Rates/Assets**:
- 10Y: 5.103%, 5Y: 4.900%, 3M: 4.138%
- 10Y-3M: +96.5bp (positive, not inverted)
- DXY: 103.598 (+0.05%)
- WTI: 84.365 (-0.34%)
- Gold: 3832.39 (-0.82%)
- VIX (spot): 25.46 (+11.13%, as of Nov 17)

**ADR (Nov 17 HK ref close)**:
- Tencent (OTC, no AH): regular discount -1.36%
- Alibaba: regular -0.54%, AH +0.94% (discount narrowed to premium)
- Meituan (OTC, no AH): regular -0.89%
- JD: regular -5.17%, AH -4.35% (discount narrowed)
- BIDU: regular -1.58%, AH -0.45% (discount narrowed)
- NTES: regular -1.10%, AH -0.78% (discount narrowed)
- PDD: no HK ref, -0.92% regular, +0.78% AH
- Common 4 (BABA, JD, BIDU, NTES): regular avg -2.10%, AH avg -1.16%, delta +0.94pp

**Futures (HK)**:
- HSI Futures (Nov 18 02:55): 23392.72 (-0.35%)
- HSI Cash (Nov 17 close): 23508.17 (-1.03%)
- Basis: -115.45 (futures discount)
- OI: unavailable

**Southbound (Nov 17)**:
- Total: +22.04bn RMB (SH +26.86, SZ -4.83)
- 5-day history: mostly positive recently

**Global Asia (as of Nov 18 00:30 UTC)**:
- Nikkei: +0.76% (intraday)
- KOSPI: +2.50% (intraday)
- Taiwan: -6.03% (closed Nov 16)
- A-shares: SH -0.5%, SZ -0.49%, ChiNext -1.2%

**HK Stocks (Nov 17 close)**:
- Tencent: -3.69%, 118.93bn HKD turnover
- Alibaba: -5.21%, 149.4bn
- Meituan: -1.47%, 20.91bn
- JD: -2.68%, 11.63bn
- BIDU: -5.78%, 14.71bn
- Xiaomi: +2.13%, 49.63bn
- HSBC: -1.42%, 10.34bn
- Banks mostly down slightly

**CBBC Street (Nov 17)**:
- Bull/Bear ratio: 52%/48%
- Bull heavy: 22700-22799 (703.6)
- Bear heavy: 24000-24099 (735.4)
- 6-day trend: both decreasing (bull -6.7%, bear -6.5%)
- Attack bear: 24000-24099 (541.8 pts above spot)
- Attack bull: 22800-22899 (658.2 pts below spot)

**CCASS Diff (Nov 16→17)**:
- 00700: CSDC A00003 +833k, A00004 +920k (southbound inflow)
- 09988: CSDC A00003 -11.66M, A00004 -9.16M (southbound outflow)
- 03690: CSDC A00003 +4.42M, A00004 +2.81M (southbound inflow)
- Others mixed

**Derived**:
- open_bias: implied_gap_pts -115.4 (low open)
- box: oscillation_score 1, box_low 23389, box_high 23627
- reversal_risk_score: 2
- reversal_clues: 5 items including ADR convergence, megacap regular vs AH divergence, NQ vs ADR AH divergence, small implied gap vs avg range, rates curve not inverted
- ladder: resistances 23627 (box top), 23845 (MA5), 24050 (bear attack), 24049.5 (bear heavy); supports 23389 (box bottom), 23369 (5d low), 22850 (bull attack), 22749.5 (bull heavy)
- retail_proxies: crowd "偏多" (3 votes: cbbc, south, li_etf all bullish), contrarian "偏空"
- rates_curve: 10Y-3M +96.5bp positive, not inverted

Now I need to write the 11 modules with conclusion-first approach.

Module 1: Overnight US Analysis
- Conclusion: US indices closed lower but after-hours and futures point to rebound
- Key data: indices performance, sector after-hours, megacap after-hours, futures direction
- Transmission: positive for Asia open

Module 2: Macro & Assets
- Conclusion: Rates curve steep (10Y-3M +96.5bp), VIX futures down, DXY flat, commodities mixed
- No VHSI data

Module 3: ADR Premarket Discount
- Conclusion: ADR discounts narrowed in after-hours for 4 comparable names (common delta +0.94pp), Alibaba flipped to premium
- Tencent/Meituan OTC no AH - normal
- KWEB/FXI AH up ~0.9%/0.7% support positive bias

Module 4: Night Futures
- Conclusion: HSI futures at 23392 (-115 pts discount to cash), implying low open ~115 pts
- OI unavailable

Module 5: Southbound
- Conclusion: Net inflow +22.04bn RMB (11/17), 1-day streak, 5-day sum +107.28bn
- Direction: inflow

Module 6: Sector Outlook
- Tech: ADR AH recovery + NQ futures +1.28% → positive
- Financials: Banks weak yesterday, XLF AH flat
- Energy: Oil -0.34%, XLE AH flat
- Property: No direct data
- Consumption: Mixed

Module 7: HK Focus Today
- Asia: Nikkei/KOSPI up intraday, Taiwan down (stale), A-shares down
- HK focus: Tech rebound watch, southbound inflow continuation, ADR convergence

Module 8: CCASS Core Holdings
- Conclusion: Mixed signals - Tencent/Meituan southbound inflow, Alibaba outflow
- Must use ccass_diff.moved only

Module 9: CBBC Street
- Conclusion: Bull 52% vs Bear 48%, both 6-day declining, bear heavy closer (541 pts) than bull heavy (759 pts)
- Attack levels: bear 24000-24099 (542 pts), bull 22800-22899 (658 pts)

Module 10: Key Levels
- From derived.ladder: resistances 23627, 23845, 24050; supports 23389, 23369, 22850, 22750

Module 11: Opening Prediction Summary
- Target date: 2026-11-18
- Five paths with probabilities from derived/path_probs? Wait, derived doesn't have path_probs explicitly. I need to infer from derived data.
- derived.open_bias.implied_gap_pts: -115.4 (low open)
- derived.box.oscillation_score: 1 (<2)
- derived.reversal_risk_score: 2 (≥2)
- derived.retail_proxies.crowd: 偏多 (contrarian 偏空)
- Need to assign probabilities to 5 paths summing to ~1.0
- reversal_prob = 高開低走 + 低開高走
- osc_prob = 區間震盪
- base_low/base_high from derived? derived has box_low/box_high but those are box not full day. base_low/base_high not explicitly given. I'll use derived.ladder supports/resistances or estimate.
- The prediction line must be at the end.

Let me structure the probabilities:
- Low open bias (-115 pts) + reversal risk score 2 + retail contrarian bearish
- Paths:
  1. 高開高走: low prob (open bias negative)
  2. 高開低走: low prob (open bias negative)
  3. 低開高走: moderate (reversal risk, ADR convergence, southbound inflow)
  4. 低開低走: high (trend down, low open bias)
  5. 區間震盪: low (osc_score 1 <2, but implied gap 0.49x avg range)

Wait, derived.box.oscillation_clues says implied gap 0.49x avg range (<0.5) → not enough for single direction. But oscillation_score is 1.

Let me assign:
- 低開低走: 0.40 (trend + open bias)
- 低開高走: 0.25 (reversal clues + southbound + ADR)
- 高開低走: 0.10 (unlikely given futures)
- 高開高走: 0.10 (unlikely)
- 區間震盪: 0.15 (small gap relative to range)

Sum = 1.00
reversal_prob = 0.10 + 0.25 = 0.35
osc_prob = 0.15

But derived.reversal_risk_score = 2 suggests reversal prob elevated. And retail contrarian is bearish (crowd bullish).

Also need base_low/base_high. Not in derived explicitly. Could use recent range: 5d avg range 237.5 pts. Spot 23508. So base_low ~23508 - 237.5 = 23270, base_high ~23508 + 237.5 = 23745. Or use ladder extremes: support 22750, resistance 24050. But those are far. Let me use derived.box.box_low/box_high for oscillation range but base_low/base_high for full day. The instruction says base_low/base_high is predicted full day range. I'll estimate from 5d avg range 237.5 * VIX factor? VIX futures 21.73 vs spot 25.46. Maybe ±250 pts. So base_low 23250, base_high 23750.

key_signal: from derived, allowed signals: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since pre-open, night_futures allowed? timing.is_pre_open=true, so night_futures is allowed. But instruction says "非盘前窗时禁止 night_futures/basis/夜期". Since is_pre_open=true, we can use night_futures. But key_signal must be one of the listed field names. I'll use "nq_futures" as primary driver.

Now write the report.

Important: Must use ## N. headings exactly. No ### for module headers. Use ### for sub-headers within modules.

Must reference data fields in parentheses like (us_market.indices.dji.pct), not raw numbers.

Must not repeat table data.

Must output final prediction line exactly as specified.

Let me start writing.