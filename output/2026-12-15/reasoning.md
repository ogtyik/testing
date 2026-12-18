The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict v5.8 module structure and rules.

Let me analyze the data and gates first:

Gates:
- ccass_sig: true → Module 5 writes normally
- night_sig: true → Module 3 writes normally  
- retail_sig: true → Retail appendix included (but user said it's cancelled in v5.29, so I won't write it)

Key data points:
- Timing: pre_open, target_date 2026-12-15, collected 2026-12-15 00:50 UTC (08:50 HKT)
- US market: indices down ~1% (DJI -1.01%, SPX -1.15%, IXIC -1.18%), but after-hours showing recovery (megacaps mostly positive in AH)
- US futures: ES +0.34%, NQ +0.38%, YM +0.16%, VIX futures -1.17%, A50 -0.55%
- Rates: 10Y 4.859%, 3M 4.263%, spread +59.6bp (normal slope, not inverted)
- DXY: 105.93 (+0.4%), VIX spot 24.61 (+5.85%), WTI 77.35 (-0.23%), Gold 3697.9 (+0.23%)
- HSI futures: 22151.72 (-0.64%), basis -180.65 (futures discount), night basis change -349.76
- Southbound: 2026-12-14 net inflow +50.69bn RMB, 2-day streak inflow
- CCASS: diff status ok, data date 2026-12-14 vs prev 2026-12-11, significant moves in 02800 (ABN AMRO +341%)
- CBBC street: status ok, data date 2026-12-14, bull 40% / bear 60%, bull heavy 21800-21899 (1376.9), bear heavy 22700-22799 (815.5)
- Options: IV skew HSI 3.11, PHS 2.96, MHI 3.72; participant data shows long/short OI increase, net long +723, quadrant "跌市增倉"
- Derived: implied_gap_pts -180.6 (night session vs prior cash close), reversal_risk_score 3, box 22208-22456, oscillation_score 1

Now I'll write each module following the rules:
1. Conclusion first, then key data support
2. No fabricated numbers, only from input
3. Markdown with ## N. Module Name headers
4. Traditional Chinese
5. No field paths in English
6. No repeating table numbers
7. Reference derived.open_bias.implied_gap_pts for gap estimate only once

Let me draft each module: