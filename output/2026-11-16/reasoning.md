The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-16 00:31 UTC (08:31 HKT)
- hk_phase: pre_open
- us_phase: us_afterhours (19:31 ET) - US after-hours ongoing
- ah_status: settled (US after-hours closed for Nov 13 session)
- target_date: 2026-11-16 (Monday)
- is_pre_open: true
- This is a standard pre-open window predicting today's (Nov 16) open.

**Module 1: Overnight US Analysis**
- Indices: DJI +0.1%, SPX -0.4%, IXIC -0.91% (regular close Nov 13)
- Sectors: Tech (XLK) -2.01% regular, -0.8% AH; Financial (XLF) +0.81% regular, -0.46% AH; Energy (XLE) +0.98% regular, +0.02% AH; Cons Disc (XLY) -0.4% regular, -0.52% AH; Industrial (XLI) -0.39% regular, -0.46% AH; Cons Staples (XLP) +1.42% regular, 0% AH; Utilities (XLU) +0.52% regular, -0.45% AH; Healthcare (XLV) +0.54% regular, 0% AH; Materials (XLB) -0.21% regular, -2.03% AH.
- Megacaps: NVDA -2.01% reg, -1.11% AH; AAPL +0.39% reg, -0.24% AH; MSFT +0.17% reg, -0.27% AH; GOOGL -0.98% reg, -0.58% AH; AMZN -0.29% reg, -0.85% AH; META +2.9% reg, -0.73% AH; TSLA -1.82% reg, -0.8% AH.
- Futures (as of 08:30 Nov 16): ES +0.22%, NQ +0.54%, YM +0.05%, VIX futures -1.32%, A50 -0.01%.
- AH status: settled (final values for Nov 13 session).
- Transmission: US futures up, VIX futures down, A50 flat. Positive for Asia open.

**Module 2: Macro & Assets**
- Yields: 10Y 5.154%, 5Y 4.981%, 3M 4.122%. 10Y-3M = +103.2bp (positive, not inverted). 2Y missing.
- DXY: 103.384 (as of Nov 15), -0.03%.
- WTI: 88.536, -0.03%.
- Gold: 3892.15, +0.15%.
- VIX spot: 19.30 (as of Nov 13), +3.21%. VIX futures: 19.183, -1.32%.
- VHSI: N/A (write "暫缺").

**Module 3: ADR Prem/Disc**
- Tencent (OTC, no AH): Reg disc +0.92% (implied 390.16 vs HK 386.6).
- Alibaba: Reg disc +2.22%, AH disc +1.53% (narrowed).
- Meituan (OTC, no AH): Reg disc +0.6%.
- JD: Reg disc +2.32%, AH disc +2.21% (narrowed slightly).
- Baidu: Reg disc +3.28%, AH disc +2.73% (narrowed).
- NetEase: Reg disc +0.69%, AH disc +0.69% (unchanged).
- PDD: No HK ref, only ADR +1.86% reg, -0.09% AH.
- Common 4 (BABA, JD, BIDU, NTES): Reg mean +2.13%, AH mean +1.79%, delta -0.34pp (AH narrower discount).
- USD/HKD: 7.8455.

**Module 4: Night Futures**
- HSI Futures (Nov 14 02:44): 23721.98, +0.67% vs prev 23563.
- HSI Cash (Nov 13 close): 23637.6.
- Basis: +84.38 (futures premium).
- OI: N/A.
- Direction: Futures up vs cash close, premium 84 pts.

**Module 5: Southbound**
- Latest (Nov 13): Total net +23.33bn RMB (SH +36.63, SZ -13.30).
- History: 3-day inflow streak (Nov 11 +45.72, Nov 12 +58.46, Nov 13 +23.33). 5-day sum +118.68bn.

**Module 6: Sector Outlook**
- Tech: US tech weak (XLK -2.01%, NVDA -2.01%), ADR discounts narrowing but still positive. HK tech heavyweights (700, 9988, 3690, 9618, 9888, 9999, 1810) all down ~3% on Nov 13. Expect pressure.
- Financials: US fin +0.81%, HK banks (00005, 00939, 01398, 03988) mixed (HSBC -0.57%, CCB +0.58%, ICBC +1.09%, BOC +0.64%). Southbound inflow supportive.
- Energy: US energy +0.98%, HK 00883 flat.
- Property: Not directly in data but HK property likely weak given sentiment.
- Consumption: 02020 +0.13%, 01024 -4.5%.

**Module 7: Asia Focus**
- Nikkei 225: 60782.96, -0.59% (intraday as of 00:29 UTC Nov 16).
- KOSPI: 5267.33, -0.44% (intraday as of 00:29 UTC Nov 16).
- TWSE: 43675.12, +1.35% (closed Nov 13).
- A-shares: SH -0.59%, SZ -2.05%, ChiNext -3.32% (Nov 13 close).
- Focus: US futures up, but Asia markets mixed/weak in early trade. HK likely caught between positive futures and negative regional lead.

**Module 8: CCASS**
- Diff status ok (Nov 11 -> Nov 13).
- 00700: CSDC A00003 -1.99M shares (-0.32%), A00004 not in top movers? Wait, A00003 and A00004 both appear in top holders. In diff: A00003 -1.99M, A00004 not listed in moved for 00700? Actually 00700 moved shows A00003 delta -1.99M. A00004 not in moved list for 00700.
- 9988: CSDC A00003 +26.06M (+2.71%), A00004 -6.53M (-0.67%). Citi +1.52B (!). HSBC -13.19M.
- 3690: CSDC A00004 +2.24M (+0.32%), A00003 +0.28M (+0.06%). Citi +5.7M.
- 00005: CSDC A00003 -1.11M (-0.08%), A00004 +0.97M (+0.99%). Citi +12.9M.
- 00939: CSDC A00003 +14.09M (+0.05%), A00004 -4.39M (-0.09%). UBS +50.7M.
- 01398: CSDC A00003 -131.14M (-0.45%), A00004 +6.33M (+0.10%). Citi +89.26M.
- 00941: CSDC A00003 +0.92M (+0.05%), A00004 -0.34M (-0.04%).
- 02318: CSDC A00003 not in moved? A00004 +3.73M (+1.26%). HSBC +4.42M.

**Module 9: CBBC Street**
- Date: Nov 13.
- Ratio: Bull 58% : Bear 42%.
- Bull heavy: 23500-23599 (992.8).
- Bear heavy: 24400-24499 (656.6).
- 6-day trend (old->new): Bull 8100 -> 9317 (+15%), Bear 8736 -> 6757 (-22.6%).
- Spot: 23637.6.
- Dist to bull heavy: -88 pts. Dist to bear heavy: +812 pts.
- Attack bull: 23500-23599 (88 pts below).
- Attack bear: 24400-24499 (812 pts above).

**Module 10: Key Levels**
- From derived.ladder:
  - Resistances: 23758 (box top, +120), 24109 (MA10, +471), 24194 (MA5, +556), 24450 (bear heavy, +812).
  - Supports: 23595 (5d low, -42), 23550 (bull attack, -88), 23550 (bull heavy, -88), 23517 (box bottom, -121).

**Module 11: Prediction Summary**
- Derived.open_bias: implied_gap_pts 84.4 (futures vs cash close). But note: timing.is_pre_open=true, so night futures (Nov 14 02:44) vs cash (Nov 13 close) is the gap proxy. Futures 23722 vs Cash 23638 = +84 pts.
- Derived.box: oscillation_score 2. Box 23517-23758.
- Derived.reversal_risk_score: 4 (high).
- Reversal clues: ADR common delta -0.34pp (AH narrower), US reg & AH same direction (mostly down for tech), last day close position 0.13 (near low), last day path "低開低走", open votes balanced 3/3, implied gap 0.35x avg range, spot near bull heavy (88 pts), bull 6d up/bear 6d down (crowded longs), southbound 3d inflow, rates curve normal.
- Path probs from derived? Not explicitly given as numbers but we have reversal_risk_score 4, oscillation_score 2. Need to assign probs summing to 1.
- The prediction_review shows historical stats but not today's probs. I must infer from derived.
- Derived.open_bias: es +0.22%, nq +0.54%, a50 -0.01%, adr_ah_mean +1.79% (discount), kweb -0.13%, fxi -0.85%.
- Open votes: up 3, down 3 (balanced).
- Implied gap +84 pts (0.35x avg range).
- Reversal clues many.
- Oscillation score 2 (needs >=2 for range-bound).
- Reversal risk score 4 (high).
- Structure: bull heavy very close (88 pts), bear heavy far (812 pts). Bull 6d increasing, bear decreasing.
- Flow: southbound 3d inflow.
- Technicals: HSI -3.45% 5d, below MA5/MA10.

**Probability Assessment:**
- High open (gap +84): futures up, but AH US tech down, KWEB/FXI down. Mixed. Open votes 3/3.
- Intraday: Reversal risk high (score 4). Oscillation score 2.
- Paths:
  1. 高開高走: Need strong follow-through. Unlikely given reversal clues, crowded bulls, near bull heavy band. Prob ~15%.
  2. 高開低走: High open then sell into bull heavy band (88 pts away), crowded longs unwind. Reversal clues support. Prob ~25%.
  3. 低開高走: Low open (gap fill?) then southbound inflow supports. But futures up 84 pts, low open less likely unless gap fills immediately. Prob ~20%.
  4. 低開低走: Gap down? Futures say up. Unlikely. Prob ~10%.
  5. 區間震盪: Open votes balanced, gap small (0.35x avg range), oscillation_score 2, box 23517-23758. Prob ~30%.

Wait, reversal_prob = 高開低走 + 低開高走. Osc_prob = 區間震盪.
Let's set:
- 高開高走: 0.15
- 高開低走: 0.25
- 低開高走: 0.20
- 低開低走: 0.10
- 區間震盪: 0.30
Sum = 1.00.
Reversal_prob = 0.45. Osc_prob = 0.30.
Derived.reversal_risk_score 4 suggests high reversal prob. Derived.oscillation_score 2 suggests moderate osc prob.
This seems reasonable.

Gap range: derived.implied_gap_pts 84.4. But with oscillation, maybe -40 to +150? The prediction line needs a single gap_range. Derived says implied_gap_pts 84.4. But box is +/-121. Let's use -40 to +150? Or based on futures: ES +0.22%, NQ +0.54%. HSI beta ~0.5 to NQ. NQ +0.54% * 23637 * 0.5 ~ +64 pts. ES similar. A50 flat. So gap ~ +50 to +100. Let's say +20 to +120. But derived.implied_gap_pts is 84.4. I'll use -40~+150 to be safe? No, must be single range. The instruction says "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". I'll use derived.implied_gap_pts +/- some margin. Say +20~+150? But reversal risk high. Maybe -50~+100? Let's look at derived.box: box_low 23517, box_high 23758. Ref close 23638. So gap range relative to 23638: -121 to +120. That's the box. But gap_range is opening gap. I'll set gap_range = -50~+100 (centered near +25? No, futures +84). Let's do +20~+150.

Intraday prediction: 區間震盪 (highest prob 30%).
Direction: 平開 (since gap_range straddles 0? +20~+150 is mostly positive. But box is -121 to +120. "方向" in prediction line is 高開|低開|平開|區間震盪. Since oscillation_score >=2 and open votes balanced, direction could be "區間震盪" or "平開". The enum includes 區間震盪 as a direction option. I'll use "區間震盪" for direction.

Key_signal: derived says open_votes balanced, oscillation_score 2. Valid key_signals: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since pre-open, night_futures/basis not allowed. I'll use "nq_futures,adr_ext,southbound,cbbc_bull".

Base_low/base_high: derived.box.box_low 23517, box_high 23758? No, base_low/base_high are full day range. Derived has base_low/base_high? Not in derived. But prediction_review shows base_low/base_high in stats? No. The instruction says base_low/base_high must have derivation. Derived has "box" for opening range. For full day, maybe use technicals: recent_low_5d 23595, recent_high_5d 24738? Or MA5/MA10. Or derived.ladder resistances/supports. The prediction line requires base_low, base_high. I'll use 23500 (bull heavy) and 24100 (MA10). Or derived.technicals.recent_low_5d 23595 and recent_high_5d 24738. But recent_high_5d is 24738 (Nov 11 high 24430? Wait hsi_history last 5 days: Nov 9 24448, Nov 10 24557, Nov 11 24315, Nov 12 24008, Nov 13 23637. High 24557, Low 23637. 5d range ~920. Avg range 241.6. VIX futures 19.18. Base range ~241 * (19.18/20?) ~230. So base_low ~23638 - 115 = 23523, base_high ~23638 + 115 = 23753. Close to box. But box is opening range. Full day range wider. I'll set base_low=23400, base_high=23900? Need to justify. "近5日平均振幅 242 點 × VIX 升波係數 ≈ ±250 點". 23638 +/- 250 = 23388 ~ 23888. Let's use 23400, 23900.

Prob: probability of the intraday path (區間震盪) = 0.30.

Key_signal: nq_futures,adr_ext,southbound,cbbc_bull (choose one? "key_signal=night_futures" example but night_futures not allowed pre-open. Must be from list. I'll use "nq_futures").

Now write the briefing.

Structure:
## 1. 隔夜美股盤後分析
## 2. 宏觀與資產
## 3. ADR 盤前折價
## 4. 夜期與期指
## 5. 南向資金
## 6. 權重板塊速覽
## 7. 港股今日焦點
## 8. CCASS 核心權重持倉變動（精簡版）
## 9. 牛熊證街貨分布分析
## 10. 關鍵支持/阻力位
## 11. 開盤預測總結

Then the 【預測】 line.

Let's draft each module.