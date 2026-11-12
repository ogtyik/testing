The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "intraday" (Hong Kong market is currently trading)
- `timing.us_phase`: "us_closed" (US market closed, data is from last trading day)
- `timing.target_date`: "2026-11-13" (prediction target is next trading day)
- `timing.is_pre_open`: false (not pre-open window)
- `timing.ah_status`: "settled" (US after-hours settled)
- `validation.notes`: Collection time not in pre-open window; HK intraday; prediction corresponds to next trading day open.

**Key Data Points:**

1. **US Market (Module 1):**
   - Indices: DJI +0.49%, SPX +1.31%, IXIC +1.60% (regular close Nov 11).
   - Sectors: Tech (XLK) +3.23% regular, but after-hours -1.47%. Financials +0.58% reg, +0.24% AH. Energy +1.86% reg, +0.21% AH.
   - Megacaps: NVDA +2.87% reg, -8.61% AH (huge divergence). AAPL +2.04% reg, +0.14% AH. MSFT -2.26% reg, -0.12% AH. GOOGL +2.11% reg, +0.29% AH. AMZN -1.74% reg, +0.42% AH. META -1.97% reg, -0.62% AH. TSLA +2.91% reg, -0.97% AH.
   - Futures (as of 11:18 ET Nov 12): ES -0.27%, NQ -0.63%, YM +0.16%, VIX Fut +1.81%, A50 +0.63%.
   - US phase: closed (data is settled from Nov 11). AH status settled.
   - Transmission to Asia: Futures point lower (ES/NQ down), but A50 up. NVDA AH plunge significant.

2. **Macro/Assets (Module 2):**
   - Yields: 10Y 4.998%, 5Y 4.827%, 3M 4.115%. 10Y-3M = +88.3bp (positive, not inverted). 2Y missing.
   - DXY: 103.02 (+0.77%).
   - WTI: 85.54 (-1.15%).
   - Gold: 3983.6 (-0.42%).
   - VIX: 17.49 (-10.12%, as of Nov 11). VIX Fut: 18.73 (+1.81%).
   - VHSI: N/A (write "暫缺").

3. **ADR (Module 3):**
   - Tencent (OTC, no AH): Regular discount -1.53% (implied 403.32 vs HK ref 409.6).
   - Alibaba: Regular -1.06%, AH -1.34% (widened).
   - Meituan (OTC, no AH): Regular -1.32%.
   - JD: Regular -1.69%, AH -1.80% (widened).
   - Baidu: Regular -0.51%, AH -0.83% (widened).
   - NetEase: Regular -2.70%, AH -2.70% (flat).
   - PDD: No HK ref.
   - Common 4 (BABA, JD, BIDU, NTES): Regular mean -1.49%, AH mean -1.67%, delta -0.18pp (wider discount in AH).
   - USD/HKD: 7.8436.

4. **Night Futures (Module 4):**
   - HSI Futures: 24048.8 (as of 11:12 Nov 12), HSI Cash: 24070.3 (as of 11:18 Nov 12).
   - Basis: -21.5 (futures discount), but `basis_suspect`: true, note says futures timestamp likely day close, basis for reference only.
   - OI: N/A.
   - Direction: Futures lower than previous close (24268), cash also lower (24315.92 prev close). Current intraday cash 24070.

5. **Southbound (Module 5):**
   - Latest (Nov 11): Total net buy +45.72bn RMB (SH +23.78, SZ +21.95). Turnover 782.49bn.
   - History: Volatile. Nov 5 large outflow -213bn. Nov 3 large inflow +234bn. Recent: Nov 11 inflow +45.72bn (1 day streak inflow).
   - 5-day sum: -152.22bn (net outflow over 5 days).

6. **Sector View (Module 6):**
   - Tech: US tech strong regular but AH weak (XLK -1.47%, NVDA -8.6%). ADR discounts widening. HK tech stocks down intraday (Tencent -1.6%, Alibaba -4.7%, Meituan -1.6%, JD -3.7%).
   - Financials: Banks down (HSBC -0.5%, CCB -1.2%, ICBC -1.1%, BoC -0.5%). Ping An -0.7%.
   - Energy: CNOOC +0.35%.
   - Property: Not directly in hk_stocks but ADR not covering.
   - Consumption: Xiaomi +0.4%, Anta -0.4%, Kuaishou -3.1%.

7. **HK Focus (Module 7):**
   - Asia indices (intraday): Nikkei +0.76% (02:30 UTC), Kospi +0.96% (03:17 UTC). TWSE closed (Nov 11 data +3.62%).
   - A-shares: SH +0.18%, SZ +0.06%, ChiNext +0.09% (intraday).
   - HK intraday: HSI -1.01% (24070), HSTECH likely down. Heavyweights mostly red.

8. **CCASS (Module 8):**
   - Diff status OK (Nov 9 -> Nov 11).
   - Key moves:
     - 0700: CSDC A00004 +920k (+0.2%), A00003 flat. HSBC nom +4M.
     - 9988: CSDC A00003 +7.1M (+0.75%), A00004 flat. Citi -28.5M.
     - 3690: CSDC A00003 +13.1M (+2.9%), A00004 +2.7M. HSBC nom -12.6M.
     - 0005: CSDC A00003 +0.45M, A00004 +0.94M.
     - 0939: CSDC A00003 +47.2M, A00004 flat. Citi +62.8M.
     - 1398: CSDC A00003 -49.9M, A00004 +8.7M.
     - 2318: CSDC A00004 +4.8M, A00003 flat.

9. **CBBC Street (Module 9):**
   - Ratio: Bull 51.5% : Bear 48.5% (Nov 11).
   - Bull heavy: 23900-23999 (728.2). Bear heavy: 24900-24999 (844.2).
   - 6-day trend (old->new): Bull: 8656 -> 7523 -> 8100 -> 8857 -> 9028 -> 8689 (flat/slight up net +0.4%). Bear: 8807 -> 9091 -> 8736 -> 7710 -> 8303 -> 8181 (down -7.1%).
   - Attack targets: Bear attack 24800-24899 (433.0, dist +780pts). Bull attack 23900-23999 (728.2, dist -120pts).
   - Structure note: Single band bull < bear (728 vs 844). Total bull < bear (2503 vs 3607).

10. **Technical (Module 10):**
    - Ladder (Supports/Resistances) provided in `derived.ladder`.
    - Spot: 24070.3 (intraday Nov 12).
    - Resistances: 24149 (box low, +79), 24269 (5d low, +199), 24317 (swing, +246), 24354 (swing, +284), 24482 (box high, +412), 24520 (MA5, +450).
    - Supports: 23969 (MA10, -101), 23950 (bull attack, -120), 23950 (bull heavy, -121), 23786 (swing, -284), 23758 (MA20, -313), 23314 (swing, -756).
    - Technicals TA: MA5 24520, MA10 23969, MA20 23758, MA60 24553, MA120 24659, MA250 25416. Trend: Entangled. MA20 dead cross MA10 1 bar ago. MACD DIF +35 (above zero), hist positive but declining. RSI 54.5 (neutral). KDJ 77/74/84 (neutral). Boll mid 23758, up 24947, low 22568, pctB 0.63. Vol 1807 vs 5d avg 2273 (0.8x). 52w high 28056 (-14.2%), low 22518 (+6.9%). Gaps: unfilled up gap 23919-24281 (Nov 5), down gap 24430-24471 (Nov 11). Weekly: above MA5w/MA10w. Trend score +3 (mixed).
    - VHSI: N/A.

11. **Prediction (Module 11):**
    - Target date: 2026-11-13 (next trading day).
    - Derived signals:
      - `open_bias`: US megacap reg +0.57%, AH -1.35%. ES -0.27%, NQ -0.63%, A50 +0.63%. ADR discount reg -1.47%, AH -1.67% (common 4: -1.49% -> -1.67%, delta -0.18pp). KWEB AH -0.21%, FXI AH +0.24%. `implied_gap_pts`: null (not pre-open window). `hk_reference_close`: 24315.92.
      - `box`: oscillation_score 2. Box low 24149, high 24482. Clues: range shrinking (162 vs 333 avg), volume shrinking (1807 vs 2273 avg). Open votes: up 2, down 4, balance 2.
      - `structure`: Bull heavy 23900-23999 (dist -121), Bear heavy 24900-24999 (dist +879). Bull 6d flat, Bear 6d down. Attack bear 24850 (+780), attack bull 23950 (-120).
      - `flow`: South 5d sum -152bn, streak 1 day inflow.
      - `reversal_risk_score`: 2. Clues: ADR common discount widened 0.18pp; US megacap reg vs AH direction opposite; basis suspect; last day path "低開低走"; range/vol shrinking; spot near bull heavy band; rates curve normal.
      - `technicals_ta`: Mixed, trend score 3.
      - `retail_proxies`: Crowd "偏多" (3 votes: CBBC, South, LI ETF). Contrarian "偏空".
      - `rates_curve`: 10Y-3M +88bp (not inverted).

    - Prediction Logic:
      - Not pre-open (`is_pre_open=false`). Current HK intraday. Predicting next day (Nov 13) open.
      - US futures (ES/NQ) down, A50 up. Mixed.
      - ADR AH discounts widened (negative for HK open).
      - Southbound 1 day inflow but 5d net outflow.
      - CBBC: Bull heavy very close (-121 pts), Bear heavy far. Bull 6d flat, Bear 6d down. Retail crowd bullish (contrarian bearish).
      - Technical: Price near box low (24149), below MA5, above MA10. Gap down unfilled below (23919).
      - Reversal risk 2 (moderate). Oscillation score 2 (moderate).
      - Last day (Nov 11) was "低開低走" (gap -203, close -38 vs open).
      - Open votes: Down 4, Up 2 -> bias down.
      - Box range 24149-24482.

    - Five Paths Probabilities:
      - High Open High Run: Low prob. Needs futures up, ADR positive, south strong inflow. Futures down, ADR negative. ~10%.
      - High Open Low Run (Reversal): Needs gap up but reversal clues. Gap up unlikely given futures/ADR. But if gap up, reversal risk exists (ADR divergence, bull heavy near). ~15%.
      - Low Open High Run (Reversal): Gap down but bounce. Bull heavy at 23950 (120 pts below spot 24070, but spot is intraday Nov 12. Reference close 24316. Gap down from 24316 towards box low 24149 or lower). If gap down to near bull heavy (23950), could trigger short covering. South inflow streak. ~25%.
      - Low Open Low Run (Trend): Gap down continues. Futures down, ADR discount widening, open votes down 4-2, last day trend down. ~35%.
      - Range Bound (Oscillation): Box 24149-24482. Oscillation score 2. Range/vol shrinking. Open votes balanced-ish (2 up 4 down). ~15%.

    - Wait, `derived.box.open_votes`: up 2, down 4, balance 2. Bias down.
    - `reversal_prob` = HighOpenLowRun + LowOpenHighRun.
    - `osc_prob` = RangeBound.
    - Need sum ~1.0.

    Let's estimate:
    - HighOpenHighRun: 0.10
    - HighOpenLowRun: 0.15
    - LowOpenHighRun: 0.25
    - LowOpenLowRun: 0.35
    - RangeBound: 0.15
    Sum = 1.00.
    Reversal = 0.15+0.25 = 0.40.
    Osc = 0.15.
    Direction: Low Open (LowOpenHighRun + LowOpenLowRun = 0.60). Or "低開".
    Gap range: Reference close 24316. Box low 24149 (-167), Box high 24482 (+166). Futures ES -0.27% ~ -65 pts on HSI? Beta 0.4-0.6. NQ -0.63% ~ -150 pts? A50 +0.63% supportive. ADR AH discount -1.67% vs reg -1.47% => extra -0.2% ~ -50 pts. Net bias negative. Gap range -120 to -40 seems reasonable (derived.prediction_review last line had -120~-40 for 2026-11-11 prediction which hit low open low run). I'll use similar.
    Intraday path: Low Open Low Run (highest prob 0.35).
    Base low/high: Full day range. `derived.box` says box is not full day. `derived` doesn't give base_low/base_high explicitly but `technicals` has recent high/low 5d. Average 5d range 333 pts. VIX low. Maybe ±200 around open? But need to follow `derived` if provided. `derived` has `box_low`/`box_high` for opening box. `base_low`/`base_high` for full day. I'll estimate based on 5d avg range 333 * 0.8 (vol shrinking) ~ 260 pts. Centered around open? If open ~24200, range 24070-24330. But let's look at `derived.ladder` resistances/supports. Resistance 24482, Support 23969. Range ~500 pts. But that's wide. I'll set base_low 23950, base_high 24450.
    Prob (for direction): Low open total 0.60.
    Key signal: `adr_ext` (ADR after-hours), `nq_futures`, `southbound`, `cbbc_bull`.

    Structured Prediction Line:
    【預測】direction=低開; gap_range=-120~-40; intraday=低開低走; path_probs=高開高走:0.10,高開低走:0.15,低開高走:0.25,低開低走:0.35,區間震盪:0.15; reversal_prob=0.40; osc_prob=0.15; base_low=23950; base_high=24450; prob=0.60; key_signal=adr_ext

    Now write the report module by module.