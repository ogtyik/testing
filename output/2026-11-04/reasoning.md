The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-04 00:31 UTC (08:31 HKT)
- hk_phase: pre_open (predicting today's open, target_date: 2026-11-04)
- us_phase: us_afterhours (US after-hours in progress at 19:31 ET)
- ah_status: live (after-hours snapshot, not final)
- is_pre_open: true

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI -0.38%, SPX +0.36%, IXIC +0.83% (regular close)
   - Sectors: Tech +1.31% (XLK), Financial -0.64%, Energy -0.85%, Cons Disc -0.7%, Industrial +0.95%, Cons Staples -2.07%, Utilities -0.57%, Healthcare -0.31%, Materials -2.01%
   - Megacaps: NVDA +2.29%, AAPL -1.9%, MSFT +2.74%, GOOGL +0.37%, AMZN +2.06%, META +2.36%, TSLA -1.32%
   - After-hours (live snapshot at ~19:31 ET): Most megacaps down (NVDA -0.45%, AAPL -0.69%, MSFT -1.08%, GOOGL -0.72%, AMZN -0.95%, META -0.61%, TSLA -1.45%). XLK -0.18%, XLF -0.02%, XLE +0.3%, XLY 0%, XLI -0.16%, XLP -0.07%, XLU -0.07%, XLV -0.01%, XLB -0.15%. KWEB +0.13%, FXI +0.36%. BABA +0.22%, JD +0.71%, BIDU -0.02%, NTES 0% (suspect), PDD +0.04%. TCEHY/MPNGY no AH (OTC).
   - Futures (24h continuous): ES -0.27%, NQ -0.55%, YM -0.30%, VIX Fut +2.06%, A50 +0.28%.

2. **Macro/Assets:**
   - Yields: 10Y 4.952%, 5Y 4.743%, 3M 4.025%. 10Y-3M = +92.7bp (positive, not inverted). 2Y missing.
   - Commodities: WTI 96.45 (+0.38%), Gold 3938.62 (-0.05%).
   - VIX: 20.83 (-1.51%, as of 2026-11-03). VIX Fut 20.31 (+2.06%).
   - DXY: 101.89 (+0.14%, as of 2026-11-03).

3. **ADR:**
   - Tencent (OTC): Regular discount -0.13% (implied 396.69 vs HK 397.2). No AH.
   - Alibaba: Regular -1.13%, AH -0.91% (implied 98.64 vs HK 99.55). AH improved.
   - Meituan (OTC): Regular -0.59%. No AH.
   - JD: Regular -1.61%, AH -0.92% (implied 106.31 vs HK 107.3). AH improved.
   - Baidu: Regular +1.06% (premium), AH +1.03%. Slight narrowing.
   - NetEase: Regular -0.23%, AH -0.62% (widened discount).
   - PDD: No HK ref.
   - Common 4 (BABA, JD, BIDU, NTES): Regular avg -0.48%, AH avg -0.35%, delta +0.123pp (basically flat per derived).

4. **Night Futures:**
   - HSI Futures: 23379.69 (-0.51%, -119.31 pts) as of 2026-11-04 02:50.
   - HSI Cash (2026-11-03 close): 23525.97.
   - Basis: -146.28 (futures discount). OI missing.

5. **Southbound:**
   - Latest (2026-11-03): Total +234.2B RMB (Shenzhen +85.06, Shanghai +149.14). Large inflow.
   - History: Previous 9 days mostly outflows. Streak: 1 day inflow.

6. **Sector View (HK Stocks 2026-11-03):**
   - Tech: Tencent +1.28%, Alibaba +0.10%, Meituan +1.78%, JD +5.61%, NetEase +2.99%, Xiaomi +1.78%, Kuaishou +0.29%.
   - Financials: HSBC +0.30%, CCB -0.30%, ICBC -0.45%, BoC -0.17%, Ping An +2.68%, AIA +0.46%, HKEX +1.23%.
   - Energy: CNOOC -1.96%.
   - Consumption: Anta +3.65%.

7. **Global Asia (as of 2026-11-04 00:29 UTC, session_state: "盘中未收盘"):**
   - Nikkei 225: -1.02% (intraday)
   - Kospi: +1.64% (intraday)
   - Taiwan Weighted: -0.65% (as of 2026-11-02, closed)
   - A-shares: SH -0.82%, SZ -1.21%, ChiNext -2.73% (intraday)

8. **CCASS Diff (2026-11-02 -> 2026-11-03):**
   - 00700: CSDC A00003 -549k (-0.088%), A00004 not in top diff? Wait, diff shows A00003 -549k. GS +6.29M, SCB -1.36M, HSBC -1.17M, MS +0.9M, UBS +0.58M.
   - 09988: CSDC A00003 -4.92M (-0.511%), A00004 -1.78M (-0.182%). UBS +6.38M, HSBC -5.12M, BNP +2.36M, Citi +0.98M.
   - 03690: CSDC A00003 -3.11M (-0.666%), A00004 -0.85M (-0.123%). Citi +46.8M, UBS +2.14M, SCB +1.90M, HSBC -1.57M.
   - 00005: CSDC A00003 +1.54M (+0.107%), A00004 +0.52M (+0.534%). Citi -17.6M, BNP +0.35M, UBS -0.27M.
   - 00939: CSDC A00003 +9.41M (+0.03%), A00004 -10.5M (-0.208%). Citi +26.7M, UBS +25.2M, BoC -9.28M, HSBC +7.59M.
   - 01398: CSDC A00003 +1.09M (+0.004%), A00004 not in top diff. HSBC +39.7M, UBS +21.0M, Citi -16.2M, BoC -7.78M, GS +0.66M.
   - 00941: CSDC A00003 +5.14M (+0.255%), A00004 +2.25M (+0.263%). BoC -1.27M, HSBC -0.69M, SCB -0.25M.
   - 02318: CSDC A00003 +3.37M (+0.466%), A00004 +3.74M (+1.362%). Citi -17.5M, HSBC +12.2M, BNP -5.7M, MS +1.45M.

9. **CBBC Street (2026-11-02):**
   - Ratio: Bull 45.2% : Bear 54.8% (Bear heavy).
   - Bull heavy band: 22400-22499 (933.5). Bear heavy band: 23800-23899 (1142.9).
   - Spot (HSI close 23525.97): Dist to bull heavy 1076.5 pts below, dist to bear heavy 323.5 pts above.
   - 6-day trend: Bull +13.8% (7035 -> 8007), Bear +17.8% (8244 -> 9710). Both increasing.
   - Total OI (sum bands): Bull 5973, Bear 4699.9 (Bull > Bear in this metric, but ratio uses different calc).

10. **Key Levels (Derived Ladder):**
    - Resistances: 23549.31 (5d high, +23), 23658 (Box high, +132), 23849.5 (Bear heavy, +323).
    - Supports: 23394 (Box low, -132), 23253.44 (MA5, -272), 23220.02 (MA10, -306), 22928.27 (5d low, -598).

11. **Derived Prediction Inputs:**
    - open_bias: US megacap close +0.94%, AH -0.83%. ES -0.27%, NQ -0.55%, A50 +0.28%. ADR regular avg -0.44%, AH avg -0.355%. Implied gap -146 pts. HK ref close 23525.97.
    - last_day_close_position: 0.88 (high in range).
    - last_day_path: High open high walk (+76 gap, +56 close-open).
    - box: oscillation_score 2. Box 23394-23658. Clues: open votes balanced 3/3, yesterday range 202 < 5d avg 263 (vol contraction).
    - structure: Bear heavy 23800-23899 (323 pts above), Bull heavy 22400-22499 (1076 pts below). Bull 6d up, Bear 6d up.
    - flow: Southbound 5d sum +112.28, streak 1 day inflow.
    - technicals: HSI 5d +2.1%, MA5 23253, MA10 23220, Spot vs MA5 +1.17%.
    - retail_proxies: CBBC bearish, South bullish, LI ETF bearish -> Crowd bearish (2 vs 1). Contrarian bullish.
    - rates_curve: 10Y-3M +92.7bp (positive, not inverted).
    - reversal_risk_score: 2. Clues: ADR common flat, US megacap reg vs AH opposite, HSI close high in range but night futures discount -146, prev day high open high walk, open votes balanced, range contraction, rates not inverted.
    - implied_gap_pts: -146.3 (night futures vs prev cash close).

**Prediction Logic (Module 11):**
- Target date: 2026-11-04 (today).
- Gap range: derived.implied_gap_pts -146.3. But need to consider A50 +0.28%, NQ -0.55%. Beta 0.4-0.6. NQ -0.55% * 0.5 ~ -0.275% on HSI (23526 * -0.00275 = -65 pts). ES similar. A50 +0.28% supports. Night futures already at -146 discount. The gap_range in prediction_review for previous days were like -20~+80, +100~+180. Current night futures at 23379 vs cash 23526 = -147. So gap likely negative. Let's say -150 to -50.
- Direction: Low open (gap down).
- Intraday paths:
  - Low open high walk (reversal): Night futures discount but basis not weakening? Basis is -146. Bear heavy above (323 pts). Bull heavy far below. Southbound inflow. A50 up. VIX fut up. Reversal risk score 2. Oscillation score 2.
  - Low open low walk: Trend down.
  - Range bound: Box 23394-23658. Oscillation score 2 (>=2). Open votes balanced. Range contraction. Implied gap vs avg range 0.56 (<0.5? No, 0.56 > 0.5). Wait derived says implied_gap_vs_avg_range 0.56. Rule: "隱含跳空小於近5日平均振幅的 0.5 倍" -> 0.56 > 0.5, so not strictly met. But oscillation_score is 2 based on votes balance and range contraction.
  - High open paths unlikely given -146 futures discount.

Probabilities:
- Low open high walk (reversal): 30% (Southbound inflow, A50 up, bear heavy above but not too close, bull heavy far, reversal clues exist but not overwhelming).
- Low open low walk: 35% (Night futures discount large, US AH weak, VIX up, US megacap AH down).
- Range bound: 20% (Oscillation score 2, votes balanced, range contraction).
- High open low walk: 10% (Unlikely but possible if futures reverse sharply).
- High open high walk: 5%.

Reversal_prob = High open low walk + Low open high walk = 10% + 30% = 40%.
Osc_prob = Range bound = 20%.
Sum = 100%.

Base low/high: Derived base_low 22850, base_high 23100? Wait derived doesn't have base_low/base_high in the JSON provided in the prompt? The prompt says "程序已在本节注入「派生指標 + 反轉線索 + 五條路徑證據骨架」表（derived.*）". In the JSON, derived has box, ladder, etc. But base_low/base_high are mentioned in the output format requirement: "base_low=22850; base_high=23100". I need to estimate or use the prediction_review? The prediction_review shows previous predictions. The derived JSON in the prompt doesn't explicitly have base_low/base_high. However, the output format example shows them. I will calculate based on implied gap and avg range. Implied gap -146. Avg range 263. So expected range maybe 23526 -146 +/- 130? 23380 +/- 130 -> 23250 to 23510. But the example output in the prompt instructions shows base_low=22850; base_high=23100. I should probably derive from the data. Let's look at derived.box.box_low 23394, box_high 23658. That's the opening box. Full day range base_low/base_high might be wider. The prompt says: "base_low/base_high 是預計全日區間... 近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點". Avg range 5d 263. VIX fut up 2%. So maybe +/- 270. Center around open ~23380. So 23110 to 23650. I'll use 23100 and 23650 approx. But the example in the instruction says 22850/23100. I'll stick to my calculation: base_low 23100, base_high 23650. Wait, the instruction says "最後必須單獨一行輸出結構化預測... base_low=22850; base_high=23100". That's an example. I must output my own.

Key_signal: Must be from allowed list: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since pre-open, night_futures/basis not allowed. I'll use nq_futures (NQ -0.55%) and a50_futures (+0.28%) and southbound (inflow). The key_signal field takes one string. I'll pick "nq_futures" as primary driver for gap.

Now I will write the report module by module.

**Module 1: Overnight US Analysis**
- Conclusion: US indices mixed at regular close (DJI -0.38%, SPX +0.36%, NQ +0.83%). Tech led (XLK +1.31%), Materials/Cons Staples lagged. Megacaps mostly up regular but **all down in after-hours (live snapshot at 19:31 ET)**. Futures (ES -0.27%, NQ -0.55%) point lower. VIX fut +2.06%. A50 +0.28% resilient. Transmission: Negative for HK open, but A50 offset partially.

**Module 2: Macro/Assets**
- Yields: 10Y 4.95%, 3M 4.03%, spread +92.7bp (steep, not inverted). 2Y missing.
- DXY 101.89 (+0.14%). WTI 96.45 (+0.38%). Gold 3938.62 (-0.05%).
- VIX 20.83 (spot, as of Nov 3), VIX Fut 20.31 (+2.06%). Risk off tilt.

**Module 3: ADR Prem/Disc**
- Tencent (OTC): -0.13% disc, no AH.
- Alibaba: Reg -1.13% -> AH -0.91% (improved).
- Meituan (OTC): -0.59% disc, no AH.
- JD: Reg -1.61% -> AH -0.92% (improved).
- Baidu: Reg +1.06% prem -> AH +1.03% (narrowed).
- NetEase: Reg -0.23% -> AH -0.62% (widened).
- Common 4 avg: Reg -0.48% vs AH -0.35%, delta +0.12pp (flat per derived). Overall slightly negative but AH improvement for heavy weights BABA/JD.

**Module 4: Night Futures**
- HSI Fut 23379.69 (-0.51%) vs Cash 23525.97. Basis -146.28 (discount). OI missing. Implies gap down ~146 pts at open.

**Module 5: Southbound**
- Nov 3: +234.2B RMB (Shenzhen +85.1, Shanghai +149.1). Sharp reversal from 9-day outflow streak. 1-day inflow streak. Unit: 100M RMB.

**Module 6: Sector Outlook**
- Tech: ADR AH improvement for BABA/JD supportive, but US tech AH weak. NetEase AH widened. Tencent no AH. Mixed.
- Financials: Ping An strong +2.68%. Banks weak. HSBC flat.
- Consumption: Anta +3.65% strong.
- Energy: CNOOC -1.96% weak.
- Property: Not in top list but generally weak.

**Module 7: HK Today Focus**
- Asia: Nikkei -1.02% (intraday), Kospi +1.64% (intraday), Taiwan -0.65% (closed Nov 2). A-shares: SH -0.82%, SZ -1.21%, ChiNext -2.73% (intraday). Risk-off in China/Japan, Korea strong.
- Focus: HK likely lower open tracking NQ futures. Southbound inflow supportive for intraday bounce. Watch 23394 (box low) and 23253 (MA5).

**Module 8: CCASS Diff**
- Status ok. Key moves:
  - 00700: CSDC A00003 -549k (-0.09%), GS +6.29M.
  - 09988: CSDC A00003 -4.92M (-0.51%), A00004 -1.78M (-0.18%). UBS +6.38M.
  - 03690: CSDC A00003 -3.11M (-0.67%), A00004 -0.85M (-0.12%). Citi +46.8M (large).
  - 00005: CSDC A00003 +1.54M (+0.11%), A00004 +0.52M (+0.53%). Citi -17.6M.
  - 00939: CSDC A00003 +9.41M, A00004 -10.5M. UBS +25.2M, Citi +26.7M.
  - 01398: CSDC A00003 +1.09M. HSBC +39.7M, UBS +21.0M.
  - 00941: CSDC A00003 +5.14M, A00004 +2.25M.
  - 02318: CSDC A00003 +3.37M, A00004 +3.74M. HSBC +12.2M, Citi -17.5M.
- Net: CSDC (Southbound) mixed: Tencent, Alibaba, Meituan reduced; HSBC, Ping An, China Mobile, ICBC increased.

**Module 9: CBBC Street**
- Date Nov 2. Bull 45.2% vs Bear 54.8% (Bear heavy).
- Bull heavy 22400-22499 (1076 pts below). Bear heavy 23800-23899 (323 pts above).
- 6-day trend: Bull +13.8%, Bear +17.8% (both rising).
- Total OI sum bands: Bull 5973 > Bear 4699.9 (but ratio uses different calc).
- Risk: Bear heavy at 23850 is resistance. Bull heavy far below support.

**Module 10: Key Levels**
- Resistances: 23549 (5d high, 23pts), 23658 (Box high, 132pts), 23850 (Bear heavy, 323pts).
- Supports: 23394 (Box low, -132pts), 23253 (MA5, -272pts), 23220 (MA10, -306pts), 22928 (5d low, -598pts).

**Module 11: Prediction Summary**
- Date: 2026-11-04.
- Gap range: -150 to -50 (Night futures -146, NQ -0.55%).
- Path probs:
  - High open high walk: 5%
  - High open low walk: 10%
  - Low open high walk: 30%
  - Low open low walk: 35%
  - Range bound: 20%
- Reversal_prob = 0.40 (10+30). Osc_prob = 0.20.
- Base low: 23100, Base high: 23650 (Open ~23380 +/- 270).
- Prob (intraday baseline low open low walk?): The `prob` field is "基准情景那条路径的概率，必须等于 path_probs[intraday]". Baseline intraday is low open low walk (35%)? Or low open high walk? Usually baseline is trend continuation. Low open low walk 35%. So prob=0.35.
- Key_signal: nq_futures.

Let's write the report.