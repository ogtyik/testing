The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "pre_open" (Hong Kong pre-market)
- `timing.target_date`: "2026-11-06" (prediction for today's open)
- `timing.us_phase`: "us_afterhours" (US after-hours in progress at 19:31 ET)
- `timing.ah_status`: "live" (US after-hours still ongoing, snapshot)
- `timing.is_pre_open`: true

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI -3.44%, SPX -4.36%, IXIC -5.52% (regular close Nov 5)
   - Sectors: Tech (XLK) -8.0% regular, +0.99% after-hours; Financial (XLF) -2.87% regular, +0.02% AH; Energy (XLE) -2.98% regular, +0.42% AH; Cons Disc (XLY) -3.83% regular, -0.18% AH; Industrial (XLI) -4.12% regular, +0.08% AH; Cons Staples (XLP) -0.75% regular, -0.48% AH; Utilities (XLU) -0.71% regular, +0.12% AH; Healthcare (XLV) -2.5% regular, -0.47% AH; Materials (XLB) -2.91% regular, -0.25% AH.
   - Megacaps: NVDA -9.26% reg, +1.43% AH; AAPL -1.53% reg, -0.18% AH; MSFT -3.58% reg, -0.98% AH; GOOGL -2.2% reg, +0.01% AH; AMZN -2.19% reg, -0.95% AH; META -3.96% reg, -0.05% AH; TSLA -10.77% reg, +0.57% AH.
   - Futures (08:30 ET Nov 6): ES +0.04%, NQ +0.42%, YM -0.27%, VIX Fut -1.27%, A50 -1.86%.

2. **Macro/Assets:**
   - Yields: 10Y 4.837%, 5Y 4.608%, 3M 3.987%. 10Y-3M = +85bp (positive, not inverted). 2Y missing.
   - DXY: 101.57 (+0.06%) as of Nov 5.
   - WTI: 91.03 (+0.56%).
   - Gold: 4111.83 (-0.04%).
   - VIX: 28.18 (suspect, +69.66% single day). VIX Futures: 24.23 (-1.27%).

3. **ADR:**
   - Tencent (0700): Regular discount -1.18%, AH discount -1.31% (widened).
   - Alibaba (9988): Regular -2.94%, AH -3.19% (widened).
   - Meituan (3690): Regular -0.68%, AH -0.63% (narrowed slightly).
   - JD (9618): Regular -1.45%, AH -2.14% (widened).
   - Baidu (9888): Regular -3.44%, AH -3.48% (widened slightly).
   - NetEase (9999): Regular -0.60%, AH -1.60% (widened).
   - PDD: No HK ref, only ADR +2.19% reg, -0.91% AH.
   - Mean regular discount (6 stocks): -1.715%. Mean AH discount (6 stocks): -2.058%. Delta: -0.343pp (wider discount in AH).
   - KWEB AH: -0.20%. FXI AH: -0.12% (suspect).

4. **Futures (HK):**
   - HSI Futures (Nov 6 02:58): 24,492.52 (-1.56% vs prev 24,880).
   - HSI Cash (Nov 5 close): 24,796.98 (+3.67%).
   - Basis: -304.46 (futures discount to cash). Futures as of Nov 6 early morning, cash as of Nov 5 close.

5. **Southbound:**
   - Latest (Nov 5): Total net outflow -213.26bn RMB (SH -133.39, SZ -79.87). 2 consecutive days outflow (Nov 4: -32.77, Nov 5: -213.26).
   - History shows Nov 3 large inflow +234.2, then outflows.

6. **HK Stocks (Nov 5 close):**
   - Tencent +7.17%, Alibaba +8.45%, Meituan +6.78%, JD +6.95%, Baidu +5.36%, Xiaomi +8.83%, HSBC +4.05%, Banks up, CNOOC -2.10%.

7. **Global Asia (Nov 6 early morning):**
   - Nikkei 225: -6.07% (intraday, as of 00:29 UTC).
   - Kospi: -8.55% (intraday, as of 00:03 UTC).
   - Taiwan: -0.83% (closed Nov 4).
   - A-shares: SH +0.1%, SZ +1.19%, ChiNext +0.87% (intraday).

8. **CCASS Diff (Nov 4 -> Nov 5):**
   - 0700: HSBC +0.22%, MS +1.96%, UBS -1.06%, Citi +0.31%, StanChart -0.11%, BoCHK -0.30%. CSDC (A00003/A00004) not in moved list for 0700? Wait, 0700 moved list doesn't show CSDC. But 09988 shows A00004 -0.32%, A00003 not in moved? Actually 09988 moved shows A00004 -3.1M shares (-0.32%). 03690 shows A00004 +0.06%, A00003 -0.06%. 00005 shows A00004 +0.21%, A00003 not in moved. 00939 shows A00003 +0.045%, A00004 -0.118%. 01398 shows A00003 +0.045%, A00004 not in moved. 00941 shows A00003 +0.034%. 02318 shows A00004 +1.11%, A00003 +0.32%.
   - Overall: Mixed. CSDC (Southbound) shows small changes mostly.

9. **CBBC Street (Nov 5):**
   - Ratio: Bull 45.3% : Bear 54.7%.
   - Bull heavy band: 22800-22899 (876.6). Bear heavy band: 25000-25099 (1109.2).
   - Spot (HSI close): 24,796.98.
   - Dist to bull heavy: ~1947 pts below. Dist to bear heavy: ~252 pts above.
   - 6-day trend: Bull ~flat (+0.7%), Bear decreasing (-3.1%).
   - History (old->new): Bull: 7469, 7709, 8007, 8233, 8656, 7523. Bear: 9378, 10148, 9710, 9965, 8807, 9091.

10. **Technicals (HSI):**
    - Close 24,796.98. MA5 23,786. MA10 23,433.
    - 5-day change +8.01%. Recent high 24,871.92. Recent low 22,803.77.
    - Spot vs MA5 +4.25%.
    - Last day (Nov 5): High open high walk (gap +397, close-open +480). Close position in day range: 0.87 (near high).
    - 5-day avg range: 410 pts. Last range: 590 pts (expanded).
    - 5-day avg turnover: 2498 yi. Last turnover: 3567 yi (expanded 1.43x).
    - Box: 24,592 - 25,002 (ref close ± 0.5*avg_range).
    - Oscillation score: 0.

11. **Derived Signals:**
    - Open bias: US megacap close mean -4.78%, AH mean -0.02%. ES +0.04%, NQ +0.42%, A50 -1.86%. ADR discount mean reg -1.715%, AH -2.058%. Implied gap: -304.5 pts (night futures vs prev cash close).
    - Reversal risk score: 2. Clues: ADR discount widened (common 6 stocks), US reg & AH same direction (continuity), NQ +0.42% vs ADR AH discount -2.06% divergence, HSI close at 0.87 day range high but night futures discount -304 pts (high open low walk risk), prev day high open high walk, rates curve normal.
    - Retail proxies: All 3 votes bearish (CBBC, Southbound, LI ETF). Crowd bearish, contrarian bullish.
    - Ladder: Resistances: 24,871.92 (5d high, +75), 25,002 (box top, +205), 25,049.5 (bear heavy, +253). Supports: 24,592 (box bottom, -205), 23,786 (MA5, -1011), 23,433 (MA10, -1364), 22,948 (5d low, -1849).
    - Base low/high (full day range est): Not explicitly in derived but box is 24592-25002. Prediction review shows previous gap ranges.

**Prediction Construction (Module 11):**
- Target date: 2026-11-06.
- `derived.open_bias.implied_gap_pts`: -304.5 (night futures 24492 vs cash 24797). This suggests a **low open** (gap down ~300 pts).
- `derived.box`: oscillation_score 0. Box 24592-25002.
- `derived.reversal_risk_score`: 2 (elevated reversal risk).
- `derived.structure`: Bear heavy at 25000-25099 (close above), Bull heavy far below at 22800.
- `derived.flow`: Southbound 2 days outflow.
- `derived.retail_proxies`: Crowd bearish (contrarian bullish).
- `derived.technicals`: HSI near 5d high, extended above MA5.
- `derived.last_day_path`: High open high walk (trend continuation).
- `derived.last_day_close_position`: 0.87 (near high).

**Path Probabilities:**
- **Low Open Low Walk (Trend Down)**: Night futures discount -304, A50 -1.86%, ADR AH discount widened, Southbound outflow, US tech heavy selloff. But US futures slightly up (NQ +0.42%), VIX fut down. Contrarian signal (crowd bearish). HSI already up 8% 5 days.
- **Low Open High Walk (Reversal Up)**: Contrarian bullish, night futures discount may be overdone, US futures recovering, bear heavy above (25000) could cap but also attract short covering? Actually bear heavy above means resistance. Bull heavy far below (support).
- **High Open High Walk**: Unlikely given night futures -304 vs cash.
- **High Open Low Walk**: Unlikely given night futures discount.
- **Range Bound**: Oscillation score 0, range expanded, volume expanded. Not typical range bound.

Wait, `derived.open_bias.implied_gap_pts` is -304.5. `futures.futures.last` is 24492.52 (Nov 6 02:58). `futures.hsi_cash.last` is 24796.98 (Nov 5 close). So futures imply open ~24493, gap down ~304 pts. This is a **Low Open** scenario.

`derived.box.box_low` 24592, `box_high` 25002. Implied open 24493 is **below box bottom** (24592). So open below box.

`derived.reversal_risk_score` 2. Clues include "高開低走概率上升" but that was for high open. Here we have low open. The clue "恒指上一交易日收在當日區間上沿（位置 0.87）但夜期貼水 -304 點 → 高開低走（獲利回吐）概率上升" seems contradictory (night futures discount suggests low open, not high open). Actually "高開低走" requires high open. If night futures discount, it's low open. So the clue might be misphrased or refers to if it opens high (unlikely). The clue "納指期貨 +0.42% 與 ADR 盤後均值折溢價 -2.06% 方向相反" suggests divergence.

Let's assess 5 paths for **Low Open** (since implied gap -304):
1. **Low Open Low Walk (Trend Down)**: Continue selloff. Conditions: A50 weak, Southbound outflow, ADR discount wide, US futures fade, break box bottom 24592. Prob: High.
2. **Low Open High Walk (Reversal Up)**: Oversold bounce, contrarian, short covering at bear heavy 25000? But bear heavy is resistance. Bull heavy far away. NQ futures up. Prob: Medium.
3. **Range Bound (Low Open then chop)**: Open near 24493, trade 24400-24600. Oscillation score 0, volume high. Prob: Low.
4. **High Open paths**: Near zero prob given -304 futures discount.

Wait, `derived.open_bias.ext_window_mix` shows "after_hours": 25. `timing.ah_status` "live". US afterhours still going. But HK futures (A50, HSI night) are from early morning (02:58, 05:14). They reflect the US afterhours move partially. NQ futures now +0.42% (08:30). HSI futures last 24492 at 02:58. Might have recovered slightly? But we must use data as is.

`derived.open_bias.implied_gap_note`: "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向". Value -304.5.

So **Direction: 低開 (Low Open)**. Gap range: -350 ~ -250 (around -304).

**Intraday Path:**
- **低開低走 (Low Open Low Walk)**: Most probable. Trend down continuation. HSI at 5d high, overbought, night futures discount, A50 -1.86%, Southbound outflow, ADR AH discount widened. Reversal risk score 2 but clues mixed. Contrarian bullish but trend strong.
- **低開高走 (Low Open High Walk)**: Reversal. Needs NQ futures strength (+0.42%) to transmit, short covering, contrarian signal. But bear heavy at 25000 caps upside.
- **區間震盪**: Low open then sideways. Oscillation score 0, volume high, range expanded. Unlikely.

I'll assign:
- 低開低走: 50%
- 低開高走: 25%
- 區間震盪: 15%
- 高開低走: 5%
- 高開高走: 5%
Sum 100%.

Reversal_prob = 高開低走 + 低開高走 = 5% + 25% = 30% (0.30).
Osc_prob = 區間震盪 = 15% (0.15).

`derived.reversal_risk_score` is 2. `derived.oscillation_score` is 0.
My reversal_prob 0.30, osc_prob 0.15.

`path_probs` must match these.
`prob` = baseline scenario probability. Baseline is 低開低走 (50% = 0.50).
`key_signal`: Must be from allowed list. Since `timing.is_pre_open=true`, can use `night_futures`, `a50_futures`, `adr_ext`, `nq_futures`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`, `us_megacap`, `kweb`. I'll use `night_futures` (HSI futures discount) as primary.

`gap_range`: -350~-250 (approx -304).
`base_low`, `base_high`: Full day range estimate. `derived.box` is open box. `derived.ladder` supports/resistances. 5d avg range 410. VIX fut 24.23. Maybe base_low 24300, base_high 24900? Or use `derived.box` expanded? The instruction says `base_low/base_high` is **full day range**. `derived.box` is **open box**. I need to estimate full day range. 5d avg range 410 pts. Current spot 24797. Open ~24493. Range from open: 410 pts -> 24083 to 24903. Or from prev close: 24797 +/- 205 = 24592-25002 (box). But full day range usually wider. I'll set base_low 24300, base_high 24900 (approx 600 pts range). Or calculate: prev close 24797. 5d avg range 410. VIX elevated. Maybe +/- 300? 24497 - 25097. But open low. Let's say base_low 24300, base_high 24900.

Wait, `prediction_review` shows previous `base_low`/`base_high` around 22850/23100 for 23000 level. Now HSI 24797. 5d avg range 410. So base_low ~24400, base_high ~24800? But that's tight. Let's use 24350 - 24950 (600 pts).

Let's check `derived.technicals.recent_high` 24871, `recent_low` 22803. That's 2000 pts 5d range. Avg daily range 410.
I'll set `base_low=24350`, `base_high=24950`.

Now write the report.

**Module 1: Overnight US**
- Indices: DJI -3.44%, SPX -4.36%, NDX -5.52% (regular close).
- Sectors: Tech -8.0% (XLK), Cons Disc -3.83%, Industrial -4.12%, Financial -2.87%, Energy -2.98%. Defensive: Utilities -0.71%, Staples -0.75%, Healthcare -2.5%.
- Megacaps: NVDA -9.26%, TSLA -10.77%, MSFT -3.58%, META -3.96%, AAPL -1.53%, GOOGL -2.2%, AMZN -2.19%.
- After-hours (live, 19:31 ET): Tech XLK +0.99%, NVDA +1.43%, TSLA +0.57% recovering. Financials flat. Energy +0.42%. Staples -0.48%. Healthcare -0.47%. Most megacaps mixed/slightly lower (MSFT -0.98%, AMZN -0.95%).
- Futures (08:30 ET): ES +0.04%, NQ +0.42%, YM -0.27%, VIX Fut -1.27%, A50 -1.86%.
- Transmission: US regular session heavy selloff led by tech. After-hours stabilizing but mixed. NQ futures up +0.42% suggests some recovery impulse for Asia open, but A50 -1.86% signals China offshore weakness. VIX futures down -1.27% indicates fear receding slightly. Net: Negative bias for HK open, but low open may find support if NQ strength holds.

**Module 2: Macro**
- Yields: 10Y 4.837%, 5Y 4.608%, 3M 3.987%. 10Y-3M +85bp (steep, not inverted). 2Y missing.
- DXY 101.57 (+0.06%) flat.
- WTI 91.03 (+0.56%), Gold 4111.83 (-0.04%).
- VIX spot 28.18 (suspect, ignore). VIX Fut 24.23 (-1.27%) - use this. Risk appetite improving slightly.

**Module 3: ADR**
- 6 stocks with both sessions: Tencent (-1.18% -> -1.31%), Alibaba (-2.94% -> -3.19%), Meituan (-0.68% -> -0.63%), JD (-1.45% -> -2.14%), Baidu (-3.44% -> -3.48%), NetEase (-0.60% -> -1.60%).
- Mean regular discount -1.715%, AH discount -2.058%. Delta -0.343pp (wider discount in AH).
- Tencent & Meituan OTC, no formal AH but data shows AH quotes (sina_gb). Tencent AH discount widened, Meituan narrowed slightly.
- KWEB AH -0.20%, FXI AH -0.12% (suspect). Both slightly negative.
- Implication: ADR discount widening in AH suggests HK may open weaker relative to US close, consistent with HSI futures discount.

**Module 4: Night Futures**
- HSI Futures (Nov 6 02:58): 24,492.52 (-1.56% vs prev settle 24,880).
- HSI Cash (Nov 5 close): 24,796.98 (+3.67%).
- Basis: -304.46 (futures discount). OI unavailable.
- Direction: Futures imply gap down ~300 pts at open (24,493 vs 24,797). Significant discount.

**Module 5: Southbound**
- Nov 5: Net outflow -213.26bn RMB (SH -133.39, SZ -79.87). Turnover 1412bn.
- 2 consecutive days outflow (Nov 4: -32.77, Nov 5: -213.26). Nov 3 was large inflow +234.2.
- Trend: Sharp reversal to heavy selling. Negative for HK liquidity.

**Module 6: Sector Outlook**
- Tech/Internet: US tech -8%, ADR discount widening, A50 -1.86%. HK tech (Tencent, Alibaba, Meituan, Xiaomi) rallied +6-9% yesterday. Today: Low open likely, watch for stabilization at box bottom 24592 / bull heavy 22800 (far). Resistance at 24872 (5d high), 25000 (bear heavy).
- Financials: Banks up 1-4% yesterday. HSBC +4%. US financials -2.87% reg, flat AH. Southbound outflow includes banks (CCASS shows CSDC small changes). Neutral to slightly negative bias.
- Energy: CNOOC -2.1% yesterday. WTI +0.56%. US Energy -2.98% reg, +0.42% AH. Mixed.
- Property: Not in top list. Generally weak.
- Consumption: Xiaomi +8.8%, Anta +2.3%. US Cons Disc -3.83% reg, -0.18% AH. HK outperformed. May consolidate.

**Module 7: Asia Focus**
- Nikkei -6.07% (intraday 00:29 UTC), Kospi -8.55% (intraday 00:03 UTC). Sharp risk-off.
- Taiwan -0.83% (closed Nov 4).
- A-shares: SH +0.1%, SZ +1.19%, ChiNext +0.87% (intraday). Resilient vs offshore.
- Focus: Global risk-off dominates. HK caught between A-share resilience and ADR/offshore weakness. Key level: 24,592 (box low), 24,872 (5d high).

**Module 8: CCASS Diff**
- 0700 (Tencent): HSBC +6.5M (+0.22%), MS +6.2M (+1.96%), UBS -3.4M (-1.06%). CSDC (A00003/4) not in moved list (no change or below threshold).
- 9988 (Alibaba): HSBC +22.1M (+0.34%), UBS +3.5M (+0.59%), CSDC A00004 -3.1M (-0.32%), BNP -3.0M (-1.58%), GS -2.9M (-2.10%).
- 3690 (Meituan): HSBC +7.3M (+0.36%), Citi +3.8M (+0.71%), CSDC A00004 +0.4M (+0.06%), A00003 -0.3M (-0.06%).
- 0005 (HSBC): BNP +23.4M (+24.4%), Citi -21.3M (-5.69%), HSBC +7.7M (+0.47%), CSDC A00004 +0.2M (+0.21%).
- 0939 (CCB): HSBC +120.8M (+0.36%), CSDC A00003 +14.1M (+0.045%), CSDC A00004 -6.0M (-0.12%).
- 1398 (ICBC): HSBC +74.3M (+0.30%), CSDC A00003 +13.1M (+0.045%), UBS +7.6M (+0.81%).
- 2318 (Ping An): Citi +8.0M (+1.28%), CSDC A00004 +3.1M (+1.11%), CSDC A00003 +2.3M (+0.32%), HSBC -7.4M (-0.25%).
- Summary: CSDC (Southbound) mostly small net changes (mixed slight +/-). Foreign custodians (HSBC, Citi, UBS) mixed. No clear directional signal from CCASS diff alone.

**Module 9: CBBC Street**
- Ratio: Bull 45.3% : Bear 54.7% (Bear heavy).
- Bull heavy band: 22,800-22,899 (876.6). Dist from spot (24,797): -1,947 pts (far support).
- Bear heavy band: 25,000-25,099 (1,109.2). Dist: +253 pts (near resistance).
- 6-day trend: Bull street goods flat (+0.7%), Bear decreasing (-3.1%).
- Total OI (bands sum): Bull 4,199.5 vs Bear 4,881.2 (Bear heavier).
- Implication: Resistance at 25,000 heavy. Support at 22,800 distant. Near-term upside capped, downside risk to MA5 (23,786) or lower.

**Module 10: Key Levels**
- Resistances: 24,872 (5d high, +75), 25,002 (box top, +205), 25,050 (bear heavy, +253).
- Supports: 24,592 (box bottom, -205), 23,786 (MA5, -1,011), 23,433 (MA10, -1,364), 22,948 (5d low, -1,849).
- Spot ref: 24,797 (prev close).

**Module 11: Prediction**
- Date: 2026-11-06.
- Direction: 低開 (Low Open). Gap range: -350 ~ -250 (implied -304).
- Intraday Path Probabilities:
  1. 低開低走 (Low Open Low Walk): 50%. Conditions: Night futures discount holds, A50 weak, Southbound outflow continues, ADR discount wide, break box bottom 24592 -> target MA5 23786. Confirm: Open < 24500, first 30min volume > avg, NQ futures turn negative. Invalidate: Open > 24600, NQ futures surge >1%.
  2. 低開高走 (Low Open High Walk): 25%. Conditions: Oversold bounce, contrarian signal (crowd bearish), NQ futures +0.42% leads, short covering at bear heavy 25000. Confirm: Open > 24450, quick reclaim 24600, volume dry up on dips. Invalidate: Break 24400 with volume.
  3. 區間震盪 (Range Bound): 15%. Conditions: Open near 24500, chop 24400-24650. Oscillation score 0, but low open outside box. Confirm: Open 24480-24550, narrow range first hour. Invalidate: Trend move >100 pts from open.
  4. 高開低走: 5%. (Unlikely)
  5. 高開高走: 5%. (Unlikely)
- Reversal Prob: 30% (0.30). Osc Prob: 15% (0.15).
- Base Range: 24,350 - 24,950 (full day).
- Key Signal: night_futures (HSI futures discount -304 pts).
- Watchlist: 1) HSI open level vs 24,592 box low; 2) NQ futures direction 09:30-10:00; 3) Southbound flow real-time; 4) 25,000 bear heavy resistance test; 5) A50 futures intraday recovery.

Now format output. Ensure ## N. headings. No tables. Reference fields in parentheses. Traditional Chinese. Final line structured prediction.