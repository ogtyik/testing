The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and adhere to all the formatting and content rules specified in the prompt.

Key constraints:
1.  **Conclusion first** in each module.
2.  **Only use input data**, no fabrication.
3.  **Mark "data missing"** if fields are empty/null.
4.  **Markdown output**, level 2 headers for modules (## 1. ...).
5.  **Traditional Chinese**.
6.  **Reference numbers with field names in brackets** (e.g., `southbound.latest.total`).
7.  **Do not repeat tables** - they are injected by the program.
8.  **Specific rules for each module** (e.g., US market phase handling, CCASS status handling, Options/Position module requirements, Prediction summary with 5 paths).
9.  **Terminology consistency** (e.g., CCASS A00003/A00004 = Southbound, not Northbound).
10. **No field paths in narrative**, use Chinese descriptors.
11. **Prediction target date** is `timing.target_date` (2026-11-27).
12. **Five paths** in prediction: High-open-high, High-open-low, Low-open-high, Low-open-low, Range-bound.
13. **Derived data** is the source for prediction logic.

Let's analyze the data first.

**Timing:**
- `timing.collected_utc`: 2026-11-26 07:52 UTC
- `timing.hk_phase`: intraday (Hong Kong market is currently trading)
- `timing.us_phase`: us_closed (US market closed, data is from previous session)
- `timing.target_date`: 2026-11-27 (Next trading day, Friday)
- `timing.is_pre_open`: false (We are in intraday, so prediction is for *next* day open)
- `timing.ah_status`: settled (US after-hours settled for 2026-11-25)

**Module 1: Overnight US Market**
- Indices: DJI +0.33%, SPX -0.25%, IXIC -0.62% (Regular close Nov 25).
- Sectors: Tech (XLK) -0.83% reg, +0.73% AH; Financial (XLF) +0.71% reg, +0.42% AH; Energy (XLE) +0.74% reg, -0.08% AH.
- Megacaps: NVDA -3.91% reg, +1.29% AH; AAPL +0.43% reg, -0.12% AH; MSFT -1.25% reg, +0.41% AH; GOOGL -2.13% reg, +0.69% AH; AMZN -3.12% reg, +0.95% AH; META +3.40% reg, +0.41% AH; TSLA -1.18% reg, +0.81% AH.
- US Futures (as of 2026-11-26 15:51 ET? Wait, `us_futures.futures` time is "15:51:31", date "2026-11-26". Since US is closed, this is likely the Asian session / overnight futures trading. ES +0.45%, NQ +0.65%, YM +0.23%, VIX Fut -1.47%, A50 +0.56%.
- `us_afterhours.window_mix`: after_hours 23. All have after_hours data.
- `timing.us_phase_note`: "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值".
- Transmission: US futures up, A50 up, VIX futures down -> Positive for Asia open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.848%, 5Y 4.660%, 3M 4.155%. 2Y missing. 10Y-3M = +69.3bp (Positive slope, not inverted). 5Y-10Y = -18.8bp.
- DXY: 103.67 (-0.13%), as of 2026-11-25.
- WTI: 83.86 (+0.22%).
- Gold: 3592.06 (+0.77%).
- VIX Spot: 28.29 (+7.32%), as of 2026-11-25. VIX Futures: 24.66 (-1.47%).
- VHSI: Missing (write "暫缺").

**Module 3: ADR Prem/Disc**
- Tencent (OTC, no AH): Reg Disc +1.08% (ADR 43.51 -> Implied 341.06 vs HK Ref 337.4).
- Alibaba: Reg Disc +4.09%, AH Disc +4.62% (widened).
- Meituan (OTC, no AH): Reg Disc +1.86%.
- JD: Reg Disc +3.08%, AH Disc +3.75% (widened).
- Baidu: Reg Disc +2.49%, AH Disc +3.21% (widened).
- NetEase: Reg Disc +3.52%, AH Disc +3.51% (stable).
- PDD: No HK ref.
- `derived.adr_common_delta`: +0.478pp (AH wider discount vs Reg for 4 comparable names).
- `derived.adr_discount_mean_common`: Reg 3.295%, AH 3.773%.
- HK Ref dates are 2026-11-25.

**Module 4: Night Futures & Futures**
- HSI Futures (Main): 22321.6 (as of 2026-11-26 15:51:39). HSI Cash: 22277.289 (as of 2026-11-26 15:51:39).
- Basis: +44.31 (Futures premium). `basis_suspect`: true (timestamp suggests day session close).
- OI (Settled 2026-11-25): 55,183 lots. +101% single day -> Roll suspect (contract rollover). Live OI (2026-11-26 session): 107,669 (preliminary).
- OI 5d/20d change: +37,436 / +38,700. Percentile 22.4%.
- Quadrant 5d: "跌市增倉" (Price down, OI up).
- Verdict: OI changes no predictive edge (|IC|<=0.035).

**Module 5: Southbound Funds**
- Latest (2026-11-25): Net Buy 64.34bn RMB (SH 40.1 + SZ 24.24). Turnover 867.11bn.
- History: 2 consecutive days inflow (24th: 62.03, 25th: 64.34). Prior 23rd was large outflow -96.27.
- Trend: Recent inflow streak (2 days).

**Module 6: Sector Outlook**
- Tech: US Tech reg down, AH up. ADR discounts widened (Alibaba, JD, Baidu). HK Tech names (700, 9988, 3690, 9618, 9888, 1810, 1024) mostly up today (intraday). HSTECH index history shows downtrend.
- Financials: US Fin up. HK Banks (00005, 00939, 01398, 03988) up today.
- Energy: US Energy flat. HK 00883 up 3.2%.
- Property: Not explicitly in hk_stocks but general sentiment weak.
- Consumption: 02020 up 1.6%.

**Module 7: Asia Focus**
- Nikkei 225: +0.86% (Closed 06:30 UTC).
- Kospi: +0.29% (Closed 06:29 UTC).
- Taiwan: +2.5% (Closed).
- A-shares: SH +0.01%, SZ -0.02%, ChiNext +0.29% (Intraday/Closed? `session_state` not explicitly in a_share but global.asia shows "已收盘" for others. A-share data looks like daily close).
- Focus: China A50 futures +0.56%. Regional markets positive.

**Module 8: CCASS Core Holdings**
- Status: `same_date` (Data date 2026-11-25 for both snapshots).
- Action: Report static structure for 5 stocks (00700, 09988, 00941, 00005, 02800). No diff.
- Top holders: HSBC (C00019) dominant in 700, 9988, 00005, 02800. CSDC (A00003/A00004) significant in 700, 9988, 00941, 00005.
- Must merge A00003/A00004 as "China Clear (Southbound)".

**Module 9: CBBC Street Distribution**
- Date: 2026-11-25.
- Ratio: Bull 35.8% : Bear 64.2% (Bear heavy).
- Bull Heavy Band: 21800-21899 (690.9 rel lots).
- Bear Heavy Band: 22800-22899 (1052.5 rel lots).
- Spot (derived): 22277.
- Dist to Bull Heavy: -428 pts. Dist to Bear Heavy: +572 pts.
- 6-day Trend (History Asc): Bull OI falling sharply (-49.6% net), Bear OI rising (+4.8% net).
- Attack Bear: 22500-22599 (527.1 lots, 273 pts away) -> Upside target.
- Attack Bull: 21800-21899 (690.9 lots, 427 pts away) -> Downside target.
- Note: Single band Bear > Bull (1052 vs 690), Total Bull > Bear (3298 vs 2743).

**Module 10: Options & Large Positions (HKEX)**
- **IV/Pricing:**
    - HSI (PHS): ATM IV 24.88%, Rank 87.9% (Expensive), Med 19.66%. 4w Chg +6.8%. Skew 3.73. RV20 21.24%. IV-RV +3.64% (Premium).
    - MHI: ATM IV 24.88%, Rank 87.9%. RV20 21.24%. IV-RV +3.64%.
    - TCH: ATM IV 45.27%, Rank 97.7% (Very Expensive), Med 28.37%. 4w Chg +13.92%. No RV.
    - ALB: ATM IV 56.15%, Rank 94.8%. 4w Chg +11.2%. Skew -0.16. No RV.
- **IV vs Realized:** HSI/PHS/MHI IV > RV (Premium). TCH/ALB no RV.
- **Large Positions (Week Nov 16-20 vs Nov 9-13):**
    - Market OI: 170,646 (consistent).
    - Long Top10: 154,264 (90.4% mkt) vs 129,739 (89.5%). +18.9%.
    - Short Top10: 151,448 (88.8%) vs 127,646 (88.1%). +18.6%.
    - Net Long: 2,816 vs 2,093. Increase.
    - Spot: 22,410 -> 23,637? Wait `spot_prev` 23637.6 (Nov 13), `spot_last` 22410.8 (Nov 20). Spot -5.19%.
    - Quadrant: "跌市增倉" (Price down, OI up).
    - Participant 1 (Long): 20.65% -> 26.98% (+6.33pp). Short: 24.97% -> 29.38% (+4.41pp). Both sides expanding.
- **Futures OI:** Main contract OI 55,183 (settled 11-25). +101% daily (Roll suspect). 5d/20d change large. Percentile 22.4%. Roll suspect flagged.
- **Verdicts:** Must cite: 1) OI changes no edge (1398 days, |IC|<=0.035). 2) IV/Skew no edge (80 tests, 0 significant).

**Module 11: Opening Prediction Summary (Target: 2026-11-27)**
- `derived.open_bias.implied_gap_pts`: null (Not pre-open window). `implied_gap_note`: "非盤前窗口...不能當作開盤指向".
- `derived.box`: Oscillation Score 0. Box Low 21760, Box High 22172 (Ref Close 21966 +/- 0.5*AvgRange5d 206).
- `derived.reversal_risk_score`: 3. Clues: ADR common delta +0.48pp (AH wider disc), Megacap Reg vs AH direction opposite, Basis suspect, Prev day was High-Open-Low, 6d Bear OI up/Bull OI down, Curve not inverted.
- `derived.structure`: Bear heavy band 22800-22899 (572 pts above), Bull heavy 21800-21899 (428 pts below). Attack Bear 22550 (273 pts), Attack Bull 21850 (427 pts).
- `derived.flow`: Southbound 2-day inflow streak (+187.8bn 5d sum).
- `derived.technicals`: HSI -5.7% 5d. MA5 22364, MA10 23002. Spot 22277 vs MA5 -0.39%.
- `derived.ladder`: Resistances: MA5 22364 (87pts), Attack Bear 22550 (273pts), Bear Heavy 22850 (572pts), MA10 23002 (725pts). Supports: Box High 21760 (-105pts), 5d Low 21916 (-361pts), Attack Bull 21850 (-427pts), Bull Heavy 21850 (-428pts).
- `derived.retail_proxies`: Neutral (CBBC Bearish, Southbound Bullish -> 1 vs 1).

**Prediction Logic for 5 Paths:**
- **High-Open-High (Trend Continuation):** Needs futures strength (ES/NQ/A50 up), ADR AH discount narrowing (but it widened +0.48pp), Southbound inflow continuation. *Probability Low.*
- **High-Open-Low (Reversal):** Prev day was High-Open-Low (path). Megacap Reg vs AH divergence. ADR AH discount widened. Reversal Risk Score 3. *Probability Elevated.*
- **Low-Open-High (Reversal):** Bear heavy band above (short squeeze fuel). Southbound inflow. Oversold (-5.7% 5d). *Probability Moderate.*
- **Low-Open-Low (Trend Down):** Momentum down, MA5/MA10 bearish alignment. *Probability Moderate.*
- **Range-Bound (Box):** Oscillation Score 0 (not triggered). Box 21760-22172. But Spot (22277) already above Box High. *Probability Low.* Wait, `derived.box.ref_close` is 21966 (prev close). Current spot 22277 is intraday *today* (2026-11-26). Prediction is for *tomorrow* (2026-11-27) open. The box is based on *prev close* 21966. So box 21760-22172 is relevant for tomorrow's open.

**Probabilities (Sum ~100%):**
- High-Open-High: 15%
- High-Open-Low: 25% (Reversal risk high)
- Low-Open-High: 20%
- Low-Open-Low: 25%
- Range-Bound: 15%
(Sum 100). Reversal total (High-Low + Low-High) = 45%. Range = 15%. Trend (High-High + Low-Low) = 40%.

**Key Observations List:**
1. US Futures / A50 direction (Positive).
2. ADR AH discount widening (Negative for HK open).
3. Southbound 2-day inflow (Supportive).
4. CBBC Bear heavy band at 22800 / Attack Bear 22550 (Upside resistance/target).
5. HSI Technicals: Below MA5/MA10, 5d -5.7%, Oversold bounce risk.

Now I will write the report following the structure.