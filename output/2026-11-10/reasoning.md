The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first, reference data fields in parentheses, no fabricated numbers, handle missing data appropriately, and end with a structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "pre_open" (Hong Kong pre-market)
- `timing.target_date`: "2026-11-10" (Today's trading day)
- `timing.us_phase`: "us_afterhours" (US after-hours in progress)
- `timing.ah_status`: "live" (US after-hours still ongoing, snapshot)
- `timing.is_pre_open`: true
- `timing.us_et_now`: "2026-11-09 19:31 ET"
- `timing.us_phase_note`: "美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照"

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI +2.15%, SPX +2.35%, IXIC +2.74% (regular close Nov 9)
   - Sectors: Tech (XLK) +3.73% regular, +0.35% AH; Financial (XLF) +1.45% reg, +0.06% AH; Energy (XLE) +0.52% reg, -0.10% AH; Cons Disc (XLY) +2.92% reg, +0.21% AH; Industrial (XLI) +3.82% reg, +0.06% AH; Cons Staples (XLP) +0.90% reg, -0.11% AH; Utilities (XLU) +1.53% reg, +0.28% AH; Healthcare (XLV) +1.91% reg, +0.05% AH; Materials (XLB) +1.91% reg, +0.17% AH.
   - Megacaps: NVDA -4.27% reg, +1.34% AH; AAPL +2.43% reg, -0.08% AH; MSFT +2.75% reg, -0.07% AH; GOOGL +1.18% reg, +0.96% AH; AMZN +2.94% reg, +0.39% AH; META +5.12% reg, +0.25% AH; TSLA +5.54% reg, +0.20% AH.
   - US Futures (08:30 ET Nov 10): ES +0.06%, NQ +0.14%, YM +0.07%, VIX Fut -0.32%, A50 +1.08%.
   - US After-hours (live snapshot): Mostly positive for tech, mixed for others. KWEB +0.21%, FXI flat.

2. **Macro/Assets:**
   - Yields: 10Y 4.864%, 5Y 4.659%, 3M 4.035%. 10Y-3M = +82.9bp (positive, not inverted). 2Y missing.
   - Commodities: WTI -0.42% ($86.48), Gold +0.58% ($4138).
   - VIX: 19.92 (suspect, -22.31% single day). VIX Futures: 19.945 (-0.32%).
   - DXY: 101.68 (-0.61%).

3. **ADR Prem/Disc (vs HK Ref Close Nov 9):**
   - Tencent (OTC, no AH): Reg -0.64% disc.
   - Alibaba: Reg -1.24% disc, AH -0.99% disc (narrowed).
   - Meituan (OTC, no AH): Reg -0.18% disc.
   - JD: Reg -0.91% disc, AH -0.86% disc (narrowed).
   - Baidu: Reg +1.19% prem, AH +1.50% prem (widened).
   - NetEase: Reg +0.27% prem, AH +0.20% prem (narrowed).
   - PDD: No HK ref.
   - Mean (7 stocks reg): -0.25% (adr_discount_mean). Common 4 stocks (BABA, JD, BIDU, NTES) reg mean -0.17%, AH mean -0.04%, delta +0.13pp (basically flat per derived).

4. **Futures (HK):**
   - HSI Futures (Night): 24,500.96 (as of 02:37 Nov 10), +0.03%.
   - HSI Cash (Nov 9 Close): 24,448.95.
   - Basis: +52.01 pts (futures premium).
   - OI: N/A.

5. **Southbound (Nov 9):**
   - Total Net Buy: +18.56bn RMB (SH +10.49, SZ +8.07).
   - History: Volatile, recent +18.56bn after -213bn on Nov 5. 2-day inflow streak.

6. **Sector Outlook:** Derived from above.

7. **Global Asia:**
   - Nikkei 225: 60,351 (+2.68%) *intraday* (as of 00:29 UTC Nov 10).
   - KOSPI: 5,059 (-6.02%) *closed* (as of Nov 6).
   - TWSE: 39,701 (-4.51%) *closed* (as of Nov 6).
   - A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27% (intraday? data shows open/high/low).

8. **CCASS Diff (Nov 6 -> Nov 9):**
   - 00700: CSDC A00003 -4.47M (-0.72%), A00004 -1.53M (-0.32%); HSBC +9.85M (+0.34%).
   - 9988: CSDC A00003 -10.7M (-1.11%), A00004 not in top moved? Wait, 9988 moved shows A00003 -10.7M, A00004 not listed in moved for 9988? Actually 9988 moved list has A00003, C00019, C00039, C00093, C00010, B01161. A00004 not in top 6 moved.
   - 3690: CSDC A00003 -13.3M (-2.86%), A00004 +3.32M (+0.48%); HSBC +14.6M (+0.72%).
   - 00005: CSDC A00003 +1.26M (+0.09%), A00004 +1.87M (+1.98%).
   - 00939: CSDC A00003 not in top moved? List shows C00019, B01161, C00010, C00033, A00004, C00039. A00003 missing.
   - 01398: CSDC A00003 -12.0M (-0.04%), A00004 -7.84M (-0.12%).
   - 00941: CSDC A00003 -3.82M (-0.19%), A00004 +2.19M (+0.25%).
   - 02318: CSDC A00004 +2.95M (+1.03%), A00003 not in top moved.

9. **CBBC Street (Nov 9):**
   - Ratio: Bull 53.5% : Bear 46.5%.
   - Bull Heavy: 23500-23599 (735.7).
   - Bear Heavy: 24900-24999 (874.7).
   - Spot (HSI Cash): 24,448.95.
   - Dist to Bull Heavy: ~899 pts below. Dist to Bear Heavy: ~500 pts above.
   - 6-day Trend (Old->New): Bull: 8007 -> 8857 (+10.6%). Bear: 9710 -> 7709 (-20.6%).
   - Total OI (sum bands): Bull 2610.6, Bear 3691.7 (Note: structure says bull_total_oi 2610.6, bear_total_oi 3691.7).

10. **Key Levels (Derived Ladder):**
    - Resistances: Box High 24,652 (203 pts), 5-day High 24,872 (423 pts), Bear Heavy 24,949.5 (500 pts).
    - Supports: Box Low 24,245 (204 pts), MA5 24,235 (214 pts), MA10 23,696 (753 pts), Bull Heavy 23,549.5 (899 pts).

11. **Derived Prediction Inputs:**
    - `open_bias`: US Megacap reg +2.24%, AH +0.41%; ES +0.06%, NQ +0.14%, A50 +1.08%; VIX Fut -0.32%; ADR disc mean -0.25%, AH mean -0.04%; Implied Gap +52 pts (Night futures vs Cash close). HK Ref Close 24,448.95.
    - `last_day_path`: Nov 9 was "高開低走" (Gap +144, Close-Open -177).
    - `box`: Oscillation Score 3 (>=2). Box Low 24,245, Box High 24,652. Clues: Implied gap 0.13x avg range, Last range < avg range (vol contraction), Turnover 0.69x avg (volume contraction). Open Votes: Up 4, Down 1.
    - `structure`: Bull heavy 23500-23599 (899 pts below), Bear heavy 24900-24999 (500 pts above). Bull 6d up, Bear 6d down.
    - `flow`: South 5d sum +30.88bn, Streak 2 days inflow.
    - `technicals`: HSI 5d +4.51%, Spot vs MA5 +0.88%.
    - `retail_proxies`: Crowd "偏多" (Bullish), Contrarian "偏空". Votes: CBBC 偏多, South 偏多, LI ETF 中性.
    - `reversal_risk_score`: 4 (High).
    - `reversal_clues`: Listed 9 clues including ADR flat, US reg/AH same direction, NQ vs ADR AH divergence, Last day low close position + night futures premium, Previous day was high-open-low-walk, Box clues (gap small, vol contraction, turnover contraction), CBBC bull increase/bear decrease, Rates curve normal.
    - `rates_curve`: 10Y-3M +82.9bp (Positive, NOT inverted).
    - `ladder`: As above.

**Prediction Logic (Module 11):**
- Target Date: 2026-11-10.
- `is_pre_open`: true.
- `open_bias.implied_gap_pts`: +52 (Night futures 24501 vs Cash 24449). Positive gap -> High Open bias.
- `box.oscillation_score`: 3 -> High chance of range-bound.
- `reversal_risk_score`: 4 -> High reversal risk (High open low walk).
- `structure`: Bear heavy closer (500 pts) than Bull heavy (900 pts). Bull street increasing, Bear decreasing (optimism crowded).
- `flow`: Southbound inflow streak (bullish).
- `retail`: Crowd bullish -> Contrarian bearish.
- `last_day_path`: High open low walk yesterday.

**Path Probabilities:**
- High Open High Walk (Trend): Needs strong follow-through. US futures flat, A50 up. But reversal risk high, oscillation score high. Low prob. ~10%.
- High Open Low Walk (Reversal): High open (gap +52), but reversal clues strong (prev day HOLW, CBBC bull crowded, bear heavy overhead, oscillation signals). High prob. ~35%.
- Low Open High Walk: Gap is positive +52, night futures premium. Low open unlikely unless futures tank pre-open. Low prob. ~10%.
- Low Open Low Walk: Same as above. Low prob. ~10%.
- Range-bound (Oscillation): Oscillation score 3, gap small (0.13x avg range), vol contraction, turnover contraction, open votes balanced (4 up 1 down but gap small). High prob. ~35%.

Wait, `open_bias.open_votes`: Up 4, Down 1. `implied_gap_pts` +52.
`box.oscillation_clues` say gap small, range shrinking, turnover shrinking.
`reversal_clues` say prev day HOLW, CBBC bull up/bear down -> high open low walk catalyst.

Let's assign:
- 高開高走: 10%
- 高開低走: 35% (Reversal)
- 低開高走: 10%
- 低開低走: 10%
- 區間震盪: 35% (Oscillation)

Sum = 100%.
Reversal Prob = 高開低走 + 低開高走 = 45% (0.45).
Osc Prob = 區間震盪 = 35% (0.35).
Direction: High Open (Gap +52). `direction` = "高開".
Intraday: Most probable single path? 高開低走 (35%) or 區間震盪 (35%). Tie. But `open_bias` votes Up 4 Down 1. `box.open_votes` balance 3. `reversal_risk_score` 4. I'll pick 高開低走 as `intraday` (the highest single path prob, though tied with oscillation). Or maybe the prediction expects `intraday` to be the *most likely* path. Let's say 高開低走.
`gap_range`: Implied gap +52. Avg range 407. 0.13x. Maybe -50 to +150? Derived says `implied_gap_pts` 52. `box` says box 24245-24652. Cash close 24449. Gap +52 -> Open ~24501. That's inside box. Range -120 to +120? Let's use -50 to +150.
`base_low`/`base_high`: Full day range. Derived `base_low`/`base_high` not explicitly in derived but `ladder` has resistances/supports. `box.box_low` 24245, `box.box_high` 24652. `ladder` supports 24245, 24235. Resistances 24652, 24872. 5-day avg range 407. VIX fut down. Maybe base_low 24200, base_high 24700? Or use derived `box` note: "開盤箱体＝参考收盤 24,449 ± 0.5×近5日平均振幅（204 點）＝24,245–24,652". Full day range usually wider. `hsi_history` last 5 days avg range 407. So +/- 200 from open? Open ~24500. Range 24300-24700. Let's set base_low=24250, base_high=24750.
`prob`: Baseline scenario probability. If direction is 高開, prob = P(High Open) = P(High Open High Walk) + P(High Open Low Walk) + P(High Open Oscillation? No oscillation is separate). Usually `prob` is for `direction`. P(High Open) = 10+35 = 45%? But `open_votes` 4 vs 1. `implied_gap` +52. Let's say 0.65.
`key_signal`: `night_futures` (since is_pre_open=true). Or `adr_ext`? `night_futures` is allowed.

**Structured Prediction Line:**
【預測】direction=高開; gap_range=-50~150; intraday=高開低走; path_probs=高開高走:0.10,高開低走:0.35,低開高走:0.10,低開低走:0.10,區間震盪:0.35; reversal_prob=0.45; osc_prob=0.35; base_low=24250; base_high=24750; prob=0.65; key_signal=night_futures

Check constraints:
- `reversal_prob` = 0.35 + 0.10 = 0.45. OK.
- `osc_prob` = 0.35. OK.
- `path_probs` sum = 1.0. OK.
- `direction` matches gap_range (positive). OK.
- `intraday` is one of the paths. OK.
- `key_signal` valid for pre_open. `night_futures` is valid.

Now write the report. Module by module.

**Module 1: 隔夜美股盤後分析**
- US Phase: us_afterhours (live). Must say "截至 19:31 ET 的盤後進行中快照".
- Indices: DJI +2.15%, SPX +2.35%, NDX +2.74% (Regular Close Nov 9).
- Sectors: Tech +3.73%, Industrial +3.82%, Cons Disc +2.92% leading. Energy +0.52%, Cons Staples +0.90% lagging.
- Megacaps: NVDA -4.27% reg but +1.34% AH (divergence). META +5.12%, TSLA +5.54% strong. AAPL/MSFT/GOOGL/AMZN up reg, flat/slightly down AH.
- Futures (08:30 ET): ES +0.06%, NQ +0.14%, YM +0.07%, VIX Fut -0.32%, A50 +1.08%.
- Transmission: US futures flat/slightly up, A50 +1.08% strong. Supports HK open.

**Module 2: 宏觀與資產**
- Yields: 10Y 4.864%, 5Y 4.659%, 3M 4.035%. 10Y-3M +82.9bp (Positive, not inverted). 2Y missing.
- DXY: 101.68 (-0.61%, as of Nov 9).
- WTI: 86.48 (-0.42%). Gold: 4138 (+0.58%).
- VIX: Spot 19.92 (Suspect, -22.31%). VIX Fut: 19.945 (-0.32%). Use Futures.

**Module 3: ADR 盤前折價**
- Tencent (OTC): Reg -0.64% disc. No AH.
- Alibaba: Reg -1.24% -> AH -0.99% (Narrowed).
- Meituan (OTC): Reg -0.18% disc. No AH.
- JD: Reg -0.91% -> AH -0.86% (Narrowed).
- Baidu: Reg +1.19% prem -> AH +1.50% (Widened).
- NetEase: Reg +0.27% prem -> AH +0.20% (Narrowed).
- PDD: No HK ref.
- Common 4 (BABA, JD, BIDU, NTES): Reg avg -0.17%, AH avg -0.04%, Delta +0.13pp (Basically flat). Derived says "不得寫明顯偏負".
- KWEB AH +0.21%, FXI flat. Proxy for Tencent/Meituan.

**Module 4: 夜期與期指**
- HSI Futures (Night): 24,500.96 (02:37). Cash Close (Nov 9): 24,448.95.
- Basis: +52.01 pts (Premium). OI: N/A.
- Implied Gap: +52 pts (High Open bias).

**Module 5: 南向資金**
- Nov 9: Net Buy +18.56bn RMB (SH +10.49, SZ +8.07). 2-day inflow streak. 5-day sum +30.88bn.
- Direction: Inflow continuing.

**Module 6: 權重板塊速覽**
- Tech/Internet: US Tech strong reg, flat AH. ADR mixed (BABA/JD disc narrowing, BIDU prem widening). A50 +1.08%. Positive bias.
- Financials: US Fin +1.45% reg. HSBC/CCB/ICBC/BOCHK mixed. China Mobile +0.18%. Neutral.
- Energy: US Energy flat. CNOOC -0.51%. Weak.
- Property: Not directly in data, but China risk sentiment.
- Consumption: Meituan -6.53% (HK), JD -0.88%. Weak. Anta -0.75%. Li Auto? Not in list.

**Module 7: 港股今日焦點**
- Asia: Nikkei +2.68% (Intraday, 00:29 UTC). KOSPI -6.02% (Closed Nov 6). TWSE -4.51% (Closed Nov 6).
- A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27% (Intraday).
- Focus: Nikkei strength, A-shares mixed. HK Tech to follow US Tech/ADR. Meituan collapse (-6.5%) focus.

**Module 8: CCASS 核心權重持倉變動**
- Use `ccass_diff.moved`.
- 00700: CSDC A00003 -4.47M (-0.72%), A00004 -1.53M (-0.32%). HSBC +9.85M.
- 9988: CSDC A00003 -10.7M (-1.11%). Citi -42.4M. HSBC +34.9M.
- 3690: CSDC A00003 -13.3M (-2.86%), A00004 +3.32M. HSBC +14.6M.
- 00005: CSDC A00003 +1.26M, A00004 +1.87M.
- 01398: CSDC A00003 -12.0M, A00004 -7.84M.
- 00941: CSDC A00003 -3.82M, A00004 +2.19M.
- 02318: CSDC A00004 +2.95M. Morgan Stanley +5.21M.
- Overall: Southbound (CSDC) mixed/reducing in major tech (700, 9988, 3690), increasing in banks (00005, 01398 mixed, 00941 mixed).

**Module 9: 牛熊證街貨分布**
- Ratio: Bull 53.5% : Bear 46.5% (Bullish crowd).
- Bull Heavy: 23500-23599 (735.7) - 899 pts below spot (Support).
- Bear Heavy: 24900-24999 (874.7) - 500 pts above spot (Resistance).
- 6-day Trend (Old->New): Bull +10.6% (8007->8857), Bear -20.6% (9710->7709). Bull increasing, Bear decreasing.
- Total OI (Sum bands): Bull 2610.6, Bear 3691.7 (Bear heavier total OI).
- Risk: Bull crowded, pullback to 23500 triggers kill-bull. Bear heavy at 24900 caps upside.

**Module 10: 關鍵支持/阻力位**
- Resistances: Box High 24,652 (203 pts), 5-day High 24,872 (423 pts), Bear Heavy 24,949.5 (500 pts).
- Supports: Box Low 24,245 (204 pts), MA5 24,235 (214 pts), MA10 23,696 (753 pts), Bull Heavy 23,549.5 (899 pts).

**Module 11: 開盤預測總結**
- Target: 2026-11-10.
- Five paths with probs, conditions, signals, invalidation.
- Structured line at end.

Now write the Markdown. Ensure no field paths in text, use Chinese descriptors. Cite data with (field) format.