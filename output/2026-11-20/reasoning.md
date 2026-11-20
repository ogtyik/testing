The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate data, only interpret what's given. I need to pay attention to the specific rules for each module, especially regarding data citation format (field names in parentheses), handling of missing data, and the final structured prediction line.

Let me analyze the data first:

**Timing**: 
- collected_utc: 2026-11-20 01:14 UTC (09:14 HKT)
- hk_phase: pre_open
- us_phase: us_closed (US market closed, data is from last trading day)
- ah_status: settled (US after-hours settled)
- target_date: 2026-11-20 (today's trading day)
- is_pre_open: true

**US Market (Nov 19 close)**:
- DJI: -2.19% (49097.06)
- SPX: -2.02% (7175.83)
- IXIC: -2.25% (23879.20)
- All sectors down, Tech -1.9%, Financial -1.49%, Energy -0.65%, Cons Disc -2.79%
- Megacaps mostly down: NVDA -3.3%, AAPL -0.92%, MSFT -1.78%, GOOGL -3.46%, AMZN -3.87%, META -3.27%, TSLA -2.43%
- After-hours: Mostly slightly negative or mixed. NVDA -0.88%, AAPL +0.67%, MSFT -0.68%, GOOGL +0.24%, AMZN -0.35%, META -1.29%, TSLA -1.11%
- KWEB after-hours: +0.02%, FXI: -0.19%

**Futures (as of 09:12 HKT Nov 20)**:
- ES: -0.14% (7187.19)
- NQ: -0.35% (26507.04)
- YM: -0.03% (49163.29)
- VIX Futures: -0.29% (24.47)
- A50: -1.45% (12511.14)

**Rates/Assets**:
- 10Y: 5.052%, 5Y: 4.866%, 3M: 4.147% -> 10Y-3M = +90.5bp (positive, not inverted)
- 2Y missing
- WTI: +0.28% (82.67)
- Gold: -2.17% (3605.38)
- VIX spot: 28.44 (suspect, +15.8% single day)
- DXY: 103.87 (flat)

**ADR**:
- Tencent (OTC): regular discount -0.4%, no AH
- Alibaba: regular +1.39%, AH +1.05% (discount narrowed)
- Meituan (OTC): regular -0.39%, no AH
- JD: regular +1.96%, AH +1.45% (discount narrowed)
- Baidu: regular -2.52%, AH -2.75% (discount widened)
- NetEase: regular -11.94%, AH -11.37% (discount narrowed)
- PDD: no HK ref, +11.04% regular, AH -0.62%
- ADR common mean (4 stocks with both): regular -2.78%, AH -2.90% -> basically flat (delta -0.128pp)

**HK Futures**:
- HSI Futures: 22743.64 (night session 02:59)
- HSI Cash (prev close): 22841.62
- Basis: -97.98 (futures discount)
- OI: unavailable

**Southbound**:
- Latest (Nov 19): Net inflow 39.59bn RMB (SH 19.73 + SZ 19.86)
- 3-day streak of inflows (Nov 17-19), 5-day sum +70.2bn

**Global Asia**:
- Nikkei: -3.73% (intraday, as of 01:12 UTC)
- Kospi: +1.99% (closed Nov 18)
- Taiwan: +0.26% (closed Nov 18)
- A-shares: SH -0.02%, SZ/ChiNext data missing (shows 0.0/-100%)

**CCASS Diff** (Nov 18 -> Nov 19):
- 00700: CSDC A00003 +3.57M, A00004 +0.64M, HSBC +1.20M
- 9988: CSDC A00003 -12.24M, A00004 -5.89M, HSBC -15.53M, Citi +13.16M
- 03690: CSDC A00003 +3.14M, A00004 +1.74M
- 00005: CSDC A00003 +1.53M, A00004 small
- 00939: CSDC A00003 +51.74M
- 01398: CSDC A00003 -22.08M, HSBC +22.13M
- 00941: CSDC A00003 +2.11M, A00004 +2.54M
- 02318: HSBC +28.16M, CSDC A00003 +1.14M, StanChart -20.84M

**CBBC Street** (Nov 19):
- Bull/Bear ratio: 52.8% / 47.2%
- Bull heavy: 22500-22599 (1134.9)
- Bear heavy: 23600-23699 (583.9)
- 6-day trend: Both decreasing (bull -18.2%, bear -16.3%)
- Attack bear: 23600-23699 (808 pts above spot)
- Attack bull: 22700-22799 (92 pts below spot)

**Technical Systems (as of Nov 19 for Nov 20)**:
- 量價系統: Long, entry 22803.77, stop 22427.07, target 23413.28, RR 1.62
- 雙均線系統: Neutral (排列混亂)
- VCP系統: Neutral (形態未成立)
- 動量系統: Short, entry 22841.62, stop 23314.36, target 21896.14, RR 2.0
- 纏論系統: Short, entry 22908.66, stop 25147.93, target 18430.12, RR 2.0 (wide stop)
- 五系統綜合: Neutral (票數不足: Long 1, Short 2, Neutral 2)

**Derived**:
- open_bias: implied_gap_pts -98 (night futures vs prev cash close)
- box: oscillation_score 1, box_low 22707, box_high 22976
- reversal_risk_score: 1
- reversal_clues: ADR common delta small, US regular/AH same direction, prev day low-open-low, implied gap <0.5x avg range, southbound 3-day inflow, rates curve not inverted
- ladder: resistances 22976 (box top), 23407 (MA5), 23650 (bear attack), supports 22772 (5d low), 22750 (bull attack), 22707 (box bottom), 22550 (bull heavy)
- rates_curve: 10Y-3M +90.5bp (positive)
- retail_proxies: crowd 偏多, contrarian 偏空

**Prediction Review**: Historical stats provided.

Now I need to write the 11 modules. I'll structure each with a conclusion first, then data support. Use field names in parentheses for citations. Final prediction line must match format.

Let's start writing.