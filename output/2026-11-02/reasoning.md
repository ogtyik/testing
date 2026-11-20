The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate numbers, only interpret given data. I need to pay attention to the specific rules about terminology, data citation format, and the final structured prediction line.

Let me analyze the data first:

**Timing Context:**
- Collected: 2026-11-02 00:31 UTC (08:31 HKT)
- HK Phase: pre_open (predicting today's open, target_date: 2026-11-02)
- US Phase: us_afterhours (US after-hours in progress at 19:31 ET)
- AH Status: settled (US after-hours final values for Oct 30)
- Reference Date: 2026-10-30 (last HK trading day)
- Target Date: 2026-11-02 (Monday, predicting this day's open)

**Key Data Points:**

1. **US Market (Oct 30 close):**
   - DJI: -1.09% (51,770.31)
   - SPX: -1.82% (7,580.07)
   - IXIC: -2.86% (25,437.00)
   - Sectors: Tech (XLK) -4.89%, Energy (XLE) +1.91%, Staples (XLP) +1.41%, Utilities (XLU) +0.67%, Healthcare (XLV) +0.45%
   - Megacaps: All down in regular session (NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.40%, AMZN -1.41%, META -1.53%, TSLA -0.87%)
   - After-hours: Mostly positive (NVDA +0.30%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, AMZN +0.19%, META -0.16%, TSLA +0.10%)
   - KWEB after-hours: -0.40%, FXI after-hours: +0.06%

2. **US Futures (Nov 2, 08:29 ET):**
   - ES: +0.39% (7,643.7)
   - NQ: +0.58% (28,700.61)
   - YM: +0.35% (52,098.48)
   - VIX Futures: -2.84% (19.782)
   - A50: +0.06% (12,816.72)

3. **Rates/Assets:**
   - 10Y: 4.929%, 5Y: 4.721%, 3M: 3.973% (2Y missing)
   - 10Y-3M: +95.6bp (positive slope, not inverted)
   - DXY: 101.94 (+0.06%, as of Nov 1)
   - WTI: 102.53 (-1.53%)
   - Gold: 3,906.40 (+0.19%)
   - VIX Spot: 19.42 (suspect, +12.91% single day) - use VIX Futures instead

4. **ADR (Oct 30 HK close vs ADR):**
   - Tencent (OTC, no AH): Regular discount +0.32% (implied 384.83 vs HK 383.6)
   - Alibaba: Regular -0.95%, AH -1.00% (discount widened slightly)
   - Meituan (OTC, no AH): Regular +0.30% (implied 71.81 vs HK 71.6)
   - JD: Regular +0.32%, AH +0.20% (discount narrowed)
   - Baidu: Regular -1.04%, AH -0.83% (discount narrowed)
   - NetEase: Regular +0.89%, AH +0.89% (unchanged)
   - PDD: No HK counterpart, -0.85% regular, -0.03% AH
   - Common 4 (BABA, JD, BIDU, NTES): Regular avg -0.20%, AH avg -0.18% (delta +0.01pp, basically flat)

5. **HK Futures (Oct 31 02:58):**
   - HSI Futures: 23,330.2 (+0.18%, +42.2 pts)
   - HSI Cash (Oct 30 close): 23,294.42
   - Basis: +35.78 (futures premium)
   - OI: unavailable

6. **Southbound (Oct 30):**
   - Total: -35.6bn RMB (Shanghai -22.61, Shenzhen -12.98)
   - 10 consecutive days of net outflow (5-day sum: -110.36bn)
   - Deal volume: 741.91bn

7. **HK Stocks (Oct 30):**
   - Tencent: +1.59% (383.6), turnover 85.41bn HKD
   - Alibaba: +0.99% (97.05), turnover 58.69bn
   - Meituan: +3.47% (71.6), turnover 26.12bn
   - JD: +1.88% (100.4), turnover 8.08bn
   - Baidu: +0.20% (75.7), turnover 9.35bn
   - Xiaomi: +3.12% (26.48), turnover 55.55bn
   - Banks: HSBC +0.15%, CCB +1.28%, ICBC +1.48%, BoC +0.16%
   - China Mobile: +1.91% (80.0)
   - Ping An: +0.24% (49.74)
   - CNOOC: +2.92% (24.7)
   - AIA: +5.23% (75.4)
   - HKEX: +0.99% (367.4)
   - Techtronic: +1.76% (133.3)
   - Kuaishou: +1.14% (26.52)
   - Anta: +4.06% (74.35)

8. **Global Asia (Oct 30 close):**
   - Nikkei: -2.12% (63,290)
   - KOSPI: -3.48% (5,731)
   - TWSE: -2.49% (45,212)
   - A-shares: SH -1.44% (3,599), SZ -2.73% (10,834), ChiNext -4.13% (2,414)

9. **CBBC Street (Oct 30):**
   - Bull/Bear ratio: 43.2% / 56.8%
   - Bull heavy band: 22500-22599 (1,003.7)
   - Bear heavy band: 23800-23899 (986.3)
   - 6-day trend: Bull +2.7% (not strict), Bear +38.5% (strict increase)
   - Distance to bull heavy: 744.9 pts below spot
   - Distance to bear heavy: 555.1 pts above spot

10. **CCASS:** Only static snapshot (Oct 30), no diff (status: missing)

11. **Derived Indicators:**
    - Open bias: US megacap regular -1.74%, AH +0.19%; ES +0.39%, NQ +0.58%, A50 +0.06%, VIX Fut -2.84%
    - ADR common delta: +0.01pp (flat)
    - Implied gap: +35.8 pts (night futures vs last cash close)
    - Last day (Oct 30): High open high walk (gap +52.6, close-open +283.1)
    - Box: oscillation_score 1, box range 23,152-23,437 (ref 23,294 ± 142)
    - Structure: Bear heavy at 23,850 (555 pts above), Bull heavy at 22,550 (745 pts below)
    - Flow: Southbound 10-day outflow streak, 5-day sum -110.36bn
    - Technicals: HSI 5d +0.87%, MA5 23,120, MA10 23,334, Spot vs MA5 +0.75%
    - Retail proxies: Crowd bearish (CBBC bearish, South bearish), Contrarian bullish
    - Reversal risk score: 3 (high)
    - Reversal clues: ADR flat, US megacap regular vs AH opposite, NQ vs ADR AH opposite, prev day high-open-high-walk, implied gap small (0.13x avg range), southbound persistent outflow, yield curve not inverted
    - Ladder: Resistances: MA10 23,334 (39pts), 5d high 23,400 (106pts), Box top 23,437 (143pts), Bear heavy 23,850 (555pts). Supports: Box bottom 23,152 (142pts), MA5 23,120 (174pts), 5d low 22,928 (366pts), Bull heavy 22,550 (745pts)
    - Rates curve: 10Y-3M +95.6bp (positive, not inverted), 2Y missing

Now I need to write the 11 modules. Let me structure each.

**Module 1: Overnight US Post-Market Analysis**
- Indices: DJI -1.09%, SPX -1.82%, IXIC -2.86% (Oct 30 close)
- Sectors: Tech led decline (-4.89%), Energy +1.91%, Staples +1.41%
- Megacaps: All down regular, mostly up after-hours (NVDA +0.30%, GOOGL +0.58%, META -0.16%)
- Futures (Nov 2 08:29 ET): ES +0.39%, NQ +0.58%, YM +0.35%, VIX Fut -2.84%, A50 +0.06%
- AH Status: settled (final values for Oct 30)
- Transmission: US futures positive, VIX futures down, A50 flat → mildly positive for Asia open

**Module 2: Macro & Assets**
- Yields: 10Y 4.929%, 5Y 4.721%, 3M 3.973%, 2Y missing. 10Y-3M +95.6bp (steepener, not inverted)
- DXY: 101.94 (+0.06%, as of Nov 1)
- WTI: 102.53 (-1.53%), Gold: 3,906.40 (+0.19%)
- VIX: Spot suspect (19.42, +12.91%), use Futures 19.78 (-2.84%) → risk-off easing

**Module 3: ADR Pre-market Discount**
- Tencent (OTC): Regular +0.32% premium, no AH
- Alibaba: Regular -0.95% → AH -1.00% (widened 5bps)
- Meituan (OTC): Regular +0.30% premium, no AH
- JD: Regular +0.32% → AH +0.20% (narrowed 12bps)
- Baidu: Regular -1.04% → AH -0.83% (narrowed 21bps)
- NetEase: Regular +0.89% → AH +0.89% (unchanged)
- PDD: No HK ref, -0.85% regular, -0.03% AH
- Common 4 avg: Regular -0.20% → AH -0.18% (delta +0.01pp, basically flat)
- KWEB AH -0.40%, FXI AH +0.06%
- Overall: ADR discount broadly stable, slight improvement in AH for Chinese names

**Module 4: Night Futures & Futures**
- HSI Futures (Oct 31 02:58): 23,330.2 vs Cash 23,294.42 → Premium 35.78 pts (+0.15%)
- Basis positive, futures lead cash higher
- OI: unavailable
- Direction: Mildly bullish for open

**Module 5: Southbound Funds**
- Oct 30: Net outflow 35.6bn RMB (10th consecutive day)
- 5-day sum: -110.36bn
- Trend: Persistent selling pressure, weak support for rally

**Module 6: Sector Outlook**
- Tech: US tech -4.89% regular, +0.43% AH; ADR mixed; HK tech (Tencent +1.59%, Meituan +3.47%, Xiaomi +3.12%) outperformed yesterday → watch for mean reversion
- Financials: Banks strong yesterday (CCB +1.28%, ICBC +1.48%); US financials -0.76% regular, +0.12% AH
- Energy: CNOOC +2.92%; US energy +1.91% regular, +0.13% AH; Oil -1.53% → mixed
- Property: Not directly in data, but China Mobile +1.91%, Ping An +0.24%
- Consumption: Anta +4.06%, AIA +5.23%; US discretionary -0.71% regular, +0.10% AH

**Module 7: HK Today Focus**
- Asia indices (Oct 30 close): Nikkei -2.12%, KOSPI -3.48%, TWSE -2.49%
- A-shares (Oct 30): SH -1.44%, SZ -2.73%, ChiNext -4.13%
- HK outperformed regionally yesterday (HSI +1.46%)
- Focus: Whether HK can sustain outperformance amid regional weakness; southbound outflow persistence; ADR stability; futures premium

**Module 8: CCASS Core Holdings**
- Status: missing (no diff)
- Only static snapshot available (Oct 30)
- Cannot determine direction changes
- Notable: CSDC (A00003/A00004) holdings in major names (Tencent 6.84%+5.18%, Alibaba 4.85%+4.91%, etc.)

**Module 9: CBBC Street Distribution**
- Ratio: Bull 43.2% : Bear 56.8% (bearish skew)
- Bull heavy: 22500-22599 (1,003.7) - 745 pts below spot (support)
- Bear heavy: 23800-23899 (986.3) - 555 pts above spot (resistance)
- 6-day trend: Bull +2.7% (volatile), Bear +38.5% (steady increase)
- Bear street growing faster → upside resistance building
- Kill bull risk at 22,550; kill bear risk at 23,850

**Module 10: Key Support/Resistance**
- From derived.ladder:
  - Resistances: MA10 23,334 (39pts), 5d high 23,400 (106pts), Box top 23,437 (143pts), Bear heavy 23,850 (555pts)
  - Supports: Box bottom 23,152 (142pts), MA5 23,120 (174pts), 5d low 22,928 (366pts), Bull heavy 22,550 (745pts)

**Module 11: Open Prediction Summary**
- Target date: 2026-11-02 (Monday)
- Derived inputs:
  - open_bias: implied_gap +35.8 pts (mildly positive)
  - box: oscillation_score 1, box 23,152-23,437
  - structure: bear heavy 555pts above, bull heavy 745pts below
  - flow: southbound 10-day outflow
  - reversal_risk_score: 3 (high)
  - reversal_clues: multiple (ADR flat, megacap regular vs AH opposite, NQ vs ADR AH opposite, prev day trend, small gap, southbound outflow)
  - ladder: as above
  - retail: crowd bearish, contrarian bullish

Five paths:
1. High open high walk: Need futures hold gains, ADR AH align, southbound turn inflow. Prob low given reversal risk.
2. High open low walk: High reversal risk (score 3), prev day high-open-high-walk, southbound outflow, megacap divergence. Prob moderate.
3. Low open high walk: Need futures fade but support hold, bear heavy absorb, southbound stabilize. Prob low.
4. Low open low walk: Futures reverse, southbound accelerate outflow, break box bottom. Prob moderate.
5. Range-bound: Box 23,152-23,437, oscillation_score 1 (below 2 threshold), but gap small (0.13x avg range), volume not shrinking (turnover ratio 1.14). Prob moderate-high.

Given reversal_risk_score 3, reversal prob elevated. Box score 1 (<2) so range-bound less favored but gap small supports chop.

Let me assign probabilities:
- High open high walk: 15%
- High open low walk: 25% (reversal risk)
- Low open high walk: 10%
- Low open low walk: 20%
- Range-bound: 30%

Reversal prob = 25% + 10% = 35% (close to derived 0.40? Wait derived doesn't give reversal_prob directly but reversal_risk_score 3 suggests elevated)
Osc prob = 30%

Direction: Slightly positive gap (+35.8 pts) → "高開" (high open) but small.
Intraday: Given reversal risk, "高開低走" or "區間震盪". I'll lean "區間震盪" as intraday with high open.

Wait, the prediction format requires:
direction=高開|低開|平開|區間震盪
intraday=高開高走|高開低走|低開高走|低開低走|區間震盪

Since implied gap +35.8 pts (positive), direction = 高開.
Intraday: Given reversal clues, likely 高開低走 or 區間震盪. I'll set intraday = 區間震盪 (since box score 1 but gap small, and reversal risk high but not decisive).

But path_probs must sum to ~1.0.

Let me set:
- 高開高走: 0.15
- 高開低走: 0.25
- 低開高走: 0.10
- 低開低走: 0.20
- 區間震盪: 0.30

reversal_prob = 0.25 + 0.10 = 0.35
osc_prob = 0.30

base_low/base_high: derived.box.box_low/box_high? No, base_low/base_high is full day range. Derived has box_low/box_high for opening box. The prediction_review shows base_low=22850, base_high=23100 in example but that's example. I need to compute from derived: avg_range_5d 284.3, VIX fut down. But derived doesn't give base_low/base_high directly. The instruction says "base_low/base_high 是預計全日區間" and "必須注明推導". I'll use near 5d avg range 284 pts around ref close 23294 → ~23150-23440? But box is 23152-23437. The note says base_low/base_high different from box. I'll estimate base_low = 23294 - 284 = 23010, base_high = 23294 + 284 = 23578. But VIX fut down -2.84% suggests lower vol. Maybe ±250. I'll use 23050-23550.

prob = path_probs[intraday] = 0.30 (for 區間震盪)
key_signal: from derived, allowed signals: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since pre-open, night_futures allowed? timing.is_pre_open=true, so night_futures allowed. But derived has implied_gap from night_futures. I'll use night_futures.

gap_range: implied_gap 35.8 pts → say -20 to +80? But must be single range. The example shows -120~-40. I'll use -20~+80.

Now write the report. Must use ## N. format for each module. No field paths in text. Cite values with (field) format.

Let me start writing.