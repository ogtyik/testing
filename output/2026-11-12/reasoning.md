The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-12 00:31 UTC (08:31 HKT)
- hk_phase: pre_open
- us_phase: us_afterhours (19:31 ET)
- ah_status: live (after-hours still in progress)
- target_date: 2026-11-12 (today's opening)
- is_pre_open: true

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI +0.49%, SPX +1.31%, IXIC +1.60% (regular close)
   - Sectors: Tech (XLK) +3.23% regular, -1.15% after-hours; Financial +0.58%/+0.20%; Energy +1.86%/+0.22%
   - Megacaps: NVDA +2.87% regular, -7.97% AH (huge divergence); AAPL +2.04%/+0.18%; MSFT -2.26%/-0.22%; GOOGL +2.11%/+0.32%; AMZN -1.74%/+0.42%; META -1.97%/-0.68%; TSLA +2.91%/-0.88%
   - Futures (08:30 HKT): ES -0.41%, NQ -0.81%, YM +0.02%, VIX Fut +2.05%, A50 +0.09%
   - us_afterhours.window_mix: after_hours 23 (no pre_market)

2. **Macro/Assets:**
   - Yields: 10Y 4.998%, 5Y 4.827%, 3M 4.115% (2Y missing). 10Y-3M = +88.3bp (positive, not inverted)
   - DXY: 102.84 (+0.6%, as_of 2026-11-11)
   - WTI: 86.11 (-0.49%)
   - Gold: 3989.28 (-0.28%)
   - VIX: 17.49 (-10.12%, as_of 2026-11-11) - spot, not future. VIX Futures 18.78 (+2.05%)

3. **ADR:**
   - Tencent (OTC): regular discount -1.51%, no AH
   - Alibaba: regular -1.04%, AH -1.31% (widened)
   - Meituan (OTC): regular -1.30%, no AH
   - JD: regular -1.67%, AH -1.81% (widened)
   - Baidu: regular -0.49%, AH -0.84% (widened)
   - NetEase: regular -2.68%, AH -2.68% (flat)
   - PDD: no HK ref, -0.49% regular, -0.61% AH
   - Common 4 (BABA, JD, BIDU, NTES): regular mean -1.47%, AH mean -1.66%, delta -0.19pp (wider discount in AH)
   - USD/HKD: 7.8451

4. **Night Futures (HSI Futures):**
   - Last: 24098.08 (02:55 HKT), HSI Cash: 24315.92 (16:09 prev day)
   - Basis: -217.84 (futures discount)
   - OI: unavailable

5. **Southbound:**
   - Latest (2026-11-11): Total +45.72bn RMB (SH +23.78, SZ +21.95)
   - History: volatile, recent +45.72 after -27.39, -213.26, etc. 5-day sum -152.22bn. Streak: 1 day inflow.

6. **HK Stocks (Key weights 2026-11-11 close):**
   - Tencent -1.96%, Alibaba -0.98%, Meituan -3.51%, JD -0.89%, Baidu -1.38%, Xiaomi -1.63%, HSBC -1.19%, Banks down ~1.3%, CNOOC -0.18%, Ping An -0.47%, AIA -0.57%, HKEX -0.73%

7. **Global Asia (as of 00:29-00:30 UTC 2026-11-12):**
   - Nikkei 225: 61448.76 (+0.33%, session_state: 盤中未收盤)
   - KOSPI: 5395.81 (+0.38%, 盤中未收盤)
   - TWII: 42711.92 (+2.52%, 已收盤, as_of 2026-11-10)
   - A-shares: SH +0.46%, SZ +1.32%, ChiNext +3.11%

8. **CCASS Diff (2026-11-10 -> 2026-11-11):**
   - 00700: CSDC A00003 -1.14M shares (-0.18%), A00004 +0.36M (+0.08%)
   - 09988: CSDC A00003 +1.53M (+0.16%), A00004 not in top diff? (only A00003 shown)
   - 03690: CSDC A00003 +8.39M (+1.84%), A00004 -0.60M (-0.09%)
   - 00005: CSDC A00003 +0.38M (+0.03%), A00004 +0.34M (+0.35%)
   - 00939: CSDC A00003 +20.0M (+0.06%), A00004 not shown
   - 01398: CSDC A00003 -51.0M (-0.18%), A00004 +3.95M (+0.06%)
   - 00941: CSDC A00004 +2.98M (+0.34%), A00003 -0.60M (-0.03%)
   - 02318: CSDC A00004 +3.06M (+1.05%), A00003 not shown

9. **CBBC Street (2026-11-11):**
   - Ratio: Bull 51.5% : Bear 48.5%
   - Bull heavy: 23900-23999 (728.2)
   - Bear heavy: 24900-24999 (844.2)
   - 6-day trend (old->new): Bull: 8656->7523->8100->8857->9028->8689 (flat +0.4%); Bear: 8807->9091->8736->7710->8303->8181 (down -7.1%)
   - Attack bear: 24800-24899 (433.0, mid 24850, dist +534)
   - Attack bull: 23900-23999 (728.2, mid 23950, dist -366)

10. **Key Levels (derived.ladder):**
    - Resistances: 24482 (box top, +166), 24520 (MA5, +204), 24850 (bear attack, +534), 24872 (5d high, +556)
    - Supports: 24269 (5d low, -47), 24149 (box bottom, -167), 23969 (MA10, -347), 23950 (bull attack, -366)

11. **Derived Predictions:**
    - open_bias: implied_gap_pts -217.8 (gap down ~218 pts)
    - box: oscillation_score 2, box_low 24149, box_high 24482
    - reversal_risk_score: 1
    - structure: bull_heavy 23900-23999, bear_heavy 24900-24999
    - flow: south_5d_sum -152.22, streak 1 day inflow
    - technicals: hsi_5d_change +1.66%, spot vs MA5 -0.83%
    - retail_proxies: crowd 偏多 (cbbc偏多, south偏多, li_etf中性), contrarian 偏空
    - rates_curve: 10Y-3M +88.3bp (positive, not inverted)

Now I need to write the 11 modules.

**Module 1: 隔夜美股盤後分析**
- US indices regular close: DJI +0.49%, SPX +1.31%, IXIC +1.60%
- Sectors: Tech led (XLK +3.23%), Energy +1.86%, Industrial +1.33%
- Megacaps: NVDA huge divergence (+2.87% reg, -7.97% AH). Others mostly small AH moves.
- Futures (08:30 HKT): ES -0.41%, NQ -0.81%, YM +0.02%, VIX Fut +2.05%, A50 +0.09%
- ah_status: live (19:31 ET, after-hours in progress)
- Transmission: US futures point lower, NQ -0.81% suggests gap down for HK tech.

**Module 2: 宏觀與資產**
- Yields: 10Y 4.998%, 5Y 4.827%, 3M 4.115%. 10Y-3M +88.3bp (steep, not inverted). 2Y missing.
- DXY 102.84 (+0.6%, as_of 11-11)
- WTI 86.11 (-0.49%), Gold 3989 (-0.28%)
- VIX spot 17.49 (-10.12%, as_of 11-11), VIX Fut 18.78 (+2.05%)

**Module 3: ADR 盤前折價**
- Tencent (OTC): -1.51% (no AH)
- Alibaba: reg -1.04% -> AH -1.31% (widened 0.27pp)
- Meituan (OTC): -1.30% (no AH)
- JD: reg -1.67% -> AH -1.81% (widened 0.14pp)
- Baidu: reg -0.49% -> AH -0.84% (widened 0.35pp)
- NetEase: reg -2.68% -> AH -2.68% (flat)
- PDD: no HK ref
- Common 4 mean: reg -1.47% -> AH -1.66% (delta -0.19pp, wider discount)
- KWEB AH -0.34%, FXI AH +0.24%

**Module 4: 夜期與期指**
- HSI Futures 24098 (02:55), Cash 24316 (prev close)
- Basis -218 (futures discount)
- OI unavailable
- Implied gap -218 pts (derived.implied_gap_pts)

**Module 5: 南向資金**
- Latest (11-11): +45.72bn RMB (SH +23.78, SZ +21.95)
- 5-day sum: -152.22bn
- Streak: 1 day inflow (after 1 day outflow)
- History shows volatility

**Module 6: 權重板塊速覽**
- Tech: US tech strong reg but AH weak (XLK -1.15%, NVDA -7.97%). ADR discounts widened. HK tech closed weak (Tencent -1.96%, Meituan -3.51%). Expect pressure.
- Financials: US fin +0.58%/+0.20%. HK banks -1.2% to -1.3%. HSBC -1.19%.
- Energy: US XLE +1.86%/+0.22%. CNOOC -0.18%.
- Property: No direct US proxy. HK property not in top list.
- Consumption: US XLY -0.05%/+0.17%. Meituan -3.51%, Anta -0.19%.

**Module 7: 港股今日焦點**
- Asia: Nikkei +0.33% (intraday 00:29 UTC), KOSPI +0.38% (intraday 00:30 UTC), TWII +2.52% (closed 11-10)
- A-shares: SH +0.46%, SZ +1.32%, ChiNext +3.11%
- Focus: US futures down, ADR discounts widened, night futures discount 218 pts. Likely gap down open.

**Module 8: CCASS 核心權重持倉變動**
- Use ccass_diff.moved
- 00700: CSDC A00003 -1.14M (-0.18%), A00004 +0.36M (+0.08%)
- 09988: CSDC A00003 +1.53M (+0.16%)
- 03690: CSDC A00003 +8.39M (+1.84%), A00004 -0.60M (-0.09%)
- 00005: CSDC A00003 +0.38M (+0.03%), A00004 +0.34M (+0.35%)
- 00939: CSDC A00003 +20.0M (+0.06%)
- 01398: CSDC A00003 -51.0M (-0.18%), A00004 +3.95M (+0.06%)
- 00941: CSDC A00004 +2.98M (+0.34%), A00003 -0.60M (-0.03%)
- 02318: CSDC A00004 +3.06M (+1.05%)

**Module 9: 牛熊證街貨分布分析**
- Ratio: Bull 51.5% : Bear 48.5% (11-11)
- Bull heavy: 23900-23999 (728.2)
- Bear heavy: 24900-24999 (844.2)
- 6-day trend (old->new): Bull 8656->7523->8100->8857->9028->8689 (flat +0.4%). Bear 8807->9091->8736->7710->8303->8181 (down -7.1%).
- Attack bull: 23900-23999 (mid 23950, dist -366 pts)
- Attack bear: 24800-24899 (mid 24850, dist +534 pts)
- Band OI note: single band bull 728 < bear 844; total bull 2503 < bear 3607.

**Module 10: 關鍵支持/阻力位**
- From derived.ladder:
- Resistances: 24482 (box top, +166), 24520 (MA5, +204), 24850 (bear attack, +534), 24872 (5d high, +556)
- Supports: 24269 (5d low, -47), 24149 (box bottom, -167), 23969 (MA10, -347), 23950 (bull attack, -366)

**Module 11: 開盤預測總結**
- target_date: 2026-11-12
- derived.open_bias.implied_gap_pts: -217.8 (gap down ~218)
- derived.box: oscillation_score 2, box 24149-24482
- derived.reversal_risk_score: 1
- derived.structure: bull heavy 23900-23999 (-366), bear heavy 24900-24999 (+634)
- derived.flow: south 5d sum -152, streak 1 day inflow
- derived.retail_proxies: crowd 偏多, contrarian 偏空
- derived.rates_curve: 10Y-3M +88bp (not inverted)

Five paths:
1. 高開高走: Need futures reversal, ADR AH improvement, southbound strong inflow. Prob low given current bias.
2. 高開低走: Gap up but fade. Unlikely given negative futures.
3. 低開高走: Gap down then recover. Need night futures stabilize, bear heavy not too close, southbound inflow continue. Possible.
4. 低開低走: Gap down continue. Futures down, ADR discount widen, southbound 5d outflow. Likely.
5. 區間震盪: oscillation_score 2, gap within 0.5*avg_range (166), gap -218 > 166? Actually implied_gap_vs_avg_range 0.65. Box 24149-24482. Gap down 218 from 24316 -> 24098, which is below box bottom 24149. So gap down below box.

Wait, derived.box.box_low 24149, box_high 24482. Spot 24316. Implied gap -218 -> open ~24098. That's below box_low.

But derived.open_bias.implied_gap_note says "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向". Night futures last 24098 vs cash 24316 = -218.

However, timing.is_pre_open=true, so night futures is pre-open indicator.

Let me calculate probabilities.
- Gap down likely (futures -0.7%, NQ -0.81%, ADR AH wider discount)
- Intraday: reversal_risk_score 1 (low), oscillation_score 2 (moderate)
- Southbound: 5d outflow but 1 day inflow
- CBBC: bear total > bull total, bear heavy closer? Bear heavy 24900-24999 (dist +634), bull heavy 23900-23999 (dist -366). Bull heavy closer.
- Retail contrarian: 偏空 (fade bull crowd)

Path probabilities (must sum ~1.0):
- 高開高走: 0.05 (very unlikely, futures down)
- 高開低走: 0.05 (unlikely)
- 低開高走: 0.25 (gap down then bounce to box)
- 低開低走: 0.45 (trend continuation down)
- 區間震盪: 0.20 (oscillation_score 2, but gap may break box)

reversal_prob = 高開低走 + 低開高走 = 0.05 + 0.25 = 0.30
osc_prob = 區間震盪 = 0.20

But derived.reversal_risk_score 1 (low), oscillation_score 2.

Let me adjust:
- 低開低走: 0.50
- 低開高走: 0.20
- 區間震盪: 0.20
- 高開低走: 0.05
- 高開高走: 0.05
Sum = 1.00
reversal_prob = 0.25
osc_prob = 0.20

base_low/base_high: derived.box.box_low 24149, box_high 24482? No, base_low/base_high are full day range. The instruction says base_low/base_high must be noted as full day range derived from 5d avg range * VIX factor. But derived doesn't give base_low/base_high explicitly. It gives box_low/box_high. The prediction line requires base_low and base_high. I need to estimate or use derived values. The derived has "box_low": 24149, "box_high": 24482. But the instruction says base_low/base_high are different (full day range). However, the prediction line format requires them. I'll use the box values for box, but for base_low/base_high I need to provide something. The derived doesn't have base_low/base_high. Wait, the prediction line example has base_low=22850, base_high=23100. I need to compute or infer. The instruction: "base_low/base_high 是預計全日區間". derived has avg_range_5d_pts 332.9. Spot 24316. So full day range ~24316 ± 166 = 24150-24482? That's the box. But full day range should be wider. avg_range_5d 333 pts. So base_low = 24316 - 333 = 23983, base_high = 24316 + 333 = 24649. But VIX factor? VIX fut 18.78, not too high. I'll use approx 24000-24650.

But the instruction says: "全日區間要有推導：base_low/base_high 必須注明推導（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". So I need to state the derivation in the text, and put numbers in the prediction line.

Let me set base_low = 23980, base_high = 24650 (approx 333 pts range).

prob = path_probs[intraday] where intraday is the predicted path. If I predict 低開低走 as highest prob (0.50), then prob=0.50. But the example has prob=0.55. The instruction: "prob ＝ 基准情景那条路径的概率，必须等于 path_probs[intraday]". So if intraday=低開低走, prob=0.50.

key_signal: must be from allowed list: nq_futures/es_futures/a50_futures/adr_ext/kweb/us_megacap/southbound/cbbc_bull/cbbc_bear/vix_fut. Since pre-open, night_futures not allowed. I'll use nq_futures (NQ -0.81% leading).

Now write the report.

Important: Use ## N. headings exactly. No ### for module titles.

Reference fields in parentheses like (us_market.indices.spx.pct), (us_futures.futures.納斯達克期貨.pct), etc.

Don't repeat table numbers, just reference.

Let's draft.