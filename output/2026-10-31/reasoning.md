The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, and a final structured prediction line.

Let me analyze the data first:

**Timing context:**
- Collected: 2026-10-31 09:13 UTC (17:13 HKT)
- HK phase: non_session (non-trading day)
- US phase: us_pre (US pre-market at 05:13 ET)
- Target date: 2026-11-02 (next trading day, Monday)
- is_pre_open: false (not in pre-open window)
- ah_status: settled (US after-hours finalized for Oct 30)

**Key derived data:**
- open_bias: US megacap close -1.74%, AH +0.19%; ES -1.88%, NQ -3.52%, A50 +0.06%, VIX fut +10.4%
- ADR: regular mean -0.025%, AH mean -0.182% (4 stocks with both)
- Box: oscillation_score 0, box_low 23152, box_high 23437
- Structure: bull heavy 22500-22599 (744.9 pts below), bear heavy 23800-23899 (555.1 pts above)
- Flow: southbound 10-day streak outflow, 5d sum -110.36B
- Reversal risk score: 3, multiple clues
- Ladder: resistances at MA10 23333.55, recent high 23400, box top 23437, bear band 23849.5; supports at box bottom 23152, MA5 23120, recent low 22928, bull band 22549.5
- Rates curve: 10Y-3M +95.6bp (positive, not inverted), 2Y missing

**US Market (Oct 30 close):**
- DJI -1.09%, SPX -1.82%, IXIC -2.86%
- Sectors: Tech -4.89% (XLK), Energy +1.91%, Staples +1.41%, Utilities +0.67%, Healthcare +0.45%
- Megacaps: NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%
- After-hours: mostly positive (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, etc.) except META -0.16%

**Futures (as of 04:59 ET Oct 31):**
- ES -1.88%, NQ -3.52%, YM -1.15%, VIX +10.4%, A50 +0.06%

**ADR (Oct 30 HK close vs US regular/AH):**
- Tencent (OTC): regular +0.32% premium, no AH
- Alibaba: regular -0.95% discount, AH -1.0% discount
- Meituan (OTC): regular +0.3% premium, no AH
- JD: regular +0.32% premium, AH +0.2% premium
- Baidu: regular -1.04% discount, AH -0.83% discount
- NetEase: regular +0.9% premium, AH +0.9% premium
- PDD: no HK counterpart

**Night Futures (HSI):**
- Futures 23330.2 vs Cash 23294.42, basis +35.78 (premium)
- Futures as of 02:58 Oct 31, Cash as of Oct 30 close

**Southbound (Oct 30):**
- Total net outflow -35.6B RMB (SH -22.61, SZ -12.98)
- 10 consecutive days outflow, 5d sum -110.36B

**Global Asia (Oct 30 close):**
- Nikkei -2.12%, KOSPI -3.48%, Taiwan -2.49%
- A-shares: SH -1.44%, SZ -2.73%, ChiNext -4.13%

**CCASS:** same_date, no diff data

**CBBC Street (Oct 30):**
- Bull/bear ratio 43.2%/56.8%
- Bull heavy 22500-22599 (1003.7), Bear heavy 23800-23899 (986.3)
- 6-day trend: bull +2.7% (not strict), bear +38.5% (strict)

Now I need to write the 11 modules. Let me structure each.

**Module 1: 隔夜美股盤後分析**
- US indices closed lower (DJI -1.09%, SPX -1.82%, NDX -2.86%)
- Tech led declines (XLK -4.89%), Energy/Staples/Utilities/Healthcare up
- Megacaps all down in regular, but AH mostly positive (NVDA +0.3%, etc.)
- Futures (ES -1.88%, NQ -3.52%) extend losses in Asian session
- VIX futures +10.4% signals rising fear
- Transmission to Asia: negative bias, but AH rebound may cushion gap

**Module 2: 宏觀與資產**
- Yields: 10Y 4.93%, 5Y 4.72%, 3M 3.97% → 10Y-3M +95.6bp (steep, not inverted), 2Y missing
- DXY 101.88 (-0.16%)
- WTI 102.91 (+0.89%), Gold 3884.28 (-3.65%)
- VIX spot 19.42 (suspect, +12.91% flagged), VIX futures 20.04 (+10.4%) - use futures

**Module 3: ADR 盤前折價**
- Tencent: regular +0.32% premium, no AH (OTC)
- Alibaba: regular -0.95% → AH -1.0% (discount widened)
- Meituan: regular +0.3% premium, no AH (OTC)
- JD: regular +0.32% → AH +0.2% (premium narrowed)
- Baidu: regular -1.04% → AH -0.83% (discount narrowed)
- NetEase: regular +0.9% → AH +0.9% (unchanged)
- PDD: no HK ref
- Common 4 stocks (BABA, JD, BIDU, NTES): regular mean -0.19%, AH mean -0.18% → basically flat (delta 0.01pp)
- KWEB AH -0.4%, FXI AH +0.06%

**Module 4: 夜期與期指**
- HSI futures 23330.2 vs cash 23294.42, basis +35.78 (premium)
- Futures timestamp 02:58 Oct 31, cash Oct 30 close
- OI data unavailable
- Implication: slight premium but not actionable as gap indicator (is_pre_open=false)

**Module 5: 南向資金**
- Oct 30: net outflow -35.6B RMB (SH -22.61, SZ -12.98)
- 10 consecutive days outflow, 5d sum -110.36B
- Sustained selling pressure

**Module 6: 權重板塊速覽**
- Tech: US tech -4.89%, ADR mixed (BABA discount, Tencent premium, Meituan premium) → cautious
- Financials: US financials -0.76%, HK banks up (HSBC +0.15%, CCB +1.28%, ICBC +1.48%) → relative strength
- Energy: US energy +1.91%, CNOOC +2.92% → supportive
- Property: no direct data, but China policy watch
- Consumption: US staples +1.41%, HK names mixed (ANTA +4.06%, Kuaishou +1.14%)

**Module 7: 港股今日焦點**
- Asia indices all closed lower Oct 30 (Nikkei -2.12%, KOSPI -3.48%, Taiwan -2.49%)
- A-shares down (SH -1.44%, SZ -2.73%, ChiNext -4.13%)
- HK outperformed Oct 30 (+1.46%) but faces negative external cues
- Focus: whether HK can decouple from regional weakness, southbound flow, tech ADR discounts

**Module 8: CCASS**
- Status same_date, no diff data
- Only static snapshot available
- Notable: CSDC (A00003/A00004) holdings in major names (Tencent 6.84%+5.18%, Alibaba 4.85%+4.91%, etc.)

**Module 9: 牛熊證街貨分布**
- Ratio 43.2% bull / 56.8% bear (Oct 30)
- Bull heavy 22500-22599 (1003.7), 744.9 pts below spot
- Bear heavy 23800-23899 (986.3), 555.1 pts above spot
- 6-day trend: bull +2.7% (non-strict), bear +38.5% (strict increasing)
- Bear street goods accumulation suggests upside resistance

**Module 10: 關鍵支持/阻力位**
- From ladder: Resistances: MA10 23333.55 (39pts), Recent high 23400.02 (106pts), Box top 23437 (143pts), Bear band 23849.5 (555pts)
- Supports: Box bottom 23152 (142pts), MA5 23120.21 (174pts), Recent low 22928.27 (366pts), Bull band 22549.5 (745pts)

**Module 11: 開盤預測總結**
- Target date: 2026-11-02 (Monday)
- Derived: open_bias down (NQ -3.52%, ES -1.88%, ADR AH -0.18%), but A50 flat +0.06%
- Reversal risk score 3, oscillation_score 0
- Box: 23152-23437
- Path probabilities need to sum to ~1.0
- Given negative external bias, sustained southbound outflow, bear street goods rising, but HK outperformed last session and futures slight premium
- Likely: 低開低走 highest, then 低開高走, then 區間震盪, then 高開低走, 高開高走 lowest
- But need to check derived clues: "上一交易日為「高開高走」单边...趋势延续中，反轉需要新的催化" + "南向連續 ≥10 日流出...高開低走概率上升" + "VIX 期貨 +10.40%...波動放大"
- However open_bias suggests gap down (NQ -3.52% → HSI beta 0.4-0.6 → ~-1.4% to -2.1% ≈ -320 to -480 pts). But derived.implied_gap_pts null and note says not pre-open window.
- Since is_pre_open=false, the futures vs cash diff is just basis, not gap predictor. But US futures now (pre-market) show ES -1.88%, NQ -3.52% which are fresh.
- The prediction must use derived.path_probs? Actually derived doesn't have path_probs, I need to assign.
- Let me think: 
  - High open unlikely given US futures deep red
  - Low open likely
  - Intraday: with southbound outflow 10 days, bear street goods rising, VIX up, but HK showed resilience last day (high open high walk). Could see low open then stabilize (低開高走) or continue down (低開低走).
  - Reversal clues suggest 高開低走 probability up, but that requires high open first.
  - Given US futures deeply negative, low open is base case.
  - Between 低開高走 and 低開低走: southbound outflow streak favors 低開低走; but bull street goods at 22500 (745pts below) could provide support if gap not too large.
  - Box oscillation_score 0, so range-bound low probability.
  - I'll assign: 低開低走 40%, 低開高走 25%, 區間震盪 15%, 高開低走 10%, 高開高走 10% → sum 100%
  - reversal_prob = 高開低走 + 低開高走 = 10%+25% = 35% (0.35)
  - osc_prob = 15% (0.15)
  - direction: 低開
  - gap_range: need to estimate. NQ -3.52%, HSI beta ~0.5 → -1.76% of 23294 ≈ -410 pts. But A50 only +0.06%. Maybe -200 to -400? But derived says not pre-open. However US pre-market futures are fresh. I'll use -300 to -100 as gap_range.
  - intraday: 低開低走 (highest prob)
  - base_low/base_high: derived doesn't give, but from technicals recent low 22803, recent high 24524. 5d avg range 284pts. VIX up. Maybe base_low 22850, base_high 23100?
  - prob: intraday prob for 低開低走 = 0.40
  - key_signal: nq_futures (since US pre-market)

Wait, the structured prediction line must match exactly. Let me prepare.

But first, let me write all modules properly.

Important: Must use ## N. headings exactly. No tables. Reference fields in parentheses.

Let me start writing.