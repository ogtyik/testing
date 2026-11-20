The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-03 00:31 UTC (08:31 HKT)
- hk_phase: pre_open (predicting today's open, 2026-11-03)
- us_phase: us_afterhours (US after-hours in progress at 19:31 ET)
- ah_status: live (after-hours snapshot, not final)
- target_date: 2026-11-03
- is_pre_open: true

**Module 1: Overnight US Analysis**
- Indices: DJI +0.41%, SPX -0.51%, IXIC -1.07% (regular close)
- Sectors: Tech (XLK) -2.95% regular, +0.26% AH; Financial (XLF) +1.86% regular, +0.01% AH; Energy (XLE) -3.96% regular, +0.49% AH; Cons Disc (XLY) +2.41% regular, +0.32% AH
- Megacaps: NVDA -1.26% reg, +1.04% AH; AAPL -1.83% reg, -2.54% AH; MSFT -2.83% reg, +0.49% AH; GOOGL -0.30% reg, +0.56% AH; AMZN +2.20% reg, +0.56% AH; META -1.34% reg, +0.42% AH; TSLA +1.00% reg, +0.02% AH
- Futures (08:30 HKT): ES +0.20%, NQ +0.40%, YM +0.08%, VIX futures -0.64%, A50 -0.40%
- Transmission: US regular session mixed (Dow up, Nasdaq down). After-hours mostly positive for tech (except AAPL). Futures point slightly higher. A50 down -0.4%. Mixed signals for Asia open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.894%, 5Y 4.693%, 3M 3.982%. 10Y-3M = +91.2bp (positive, not inverted). 2Y missing.
- DXY: 101.745 (-0.13%) as of 2026-11-02
- WTI: 96.263 (-0.20%)
- Gold: 3968.34 (-0.03%)
- VIX: 21.15 (+8.91%) as of 2026-11-02 (spot, suspect? not marked suspect but note says VIX futures used). VIX futures 20.25 (-0.64%).
- VHSI: N/A (write 暫缺)

**Module 3: ADR Premarket Discount**
- Tencent (TCEHY): Regular discount +0.79%, AH discount +0.55% (narrowed). HK ref 392.2.
- Alibaba (BABA): Regular +0.10%, AH +0.49% (widened). HK ref 99.45.
- Meituan (MPNGY): Regular +0.70%, AH +1.07% (widened). HK ref 73.05.
- JD: Regular +1.55%, AH +1.49% (narrowed). HK ref 101.6.
- Baidu: Regular -0.30% (premium), AH -0.08% (premium narrowed). HK ref 75.65.
- NetEase: Regular +2.10%, AH +1.82% (narrowed). HK ref 177.5.
- PDD: No HK ref, ignore for discount avg.
- Common 6 stocks (excl PDD): Regular mean +0.823%, AH mean +0.89%, delta +0.067pp (basically flat per derived).
- KWEB AH 0.0%, FXI AH +0.12%.

**Module 4: Night Futures**
- HSI Futures (02:59 HKT): 23537.48, +0.78% (vs prev 23355)
- HSI Cash (11/2 close): 23393.32
- Basis: +144.16 (futures premium)
- OI: 暫缺
- Direction: Futures up ~144 pts vs cash close, implying gap up ~144 pts (matches derived.implied_gap_pts 144.2).

**Module 5: Southbound Funds**
- Latest (11/2): Total net outflow -44.69bn RMB (SH -28.37, SZ -16.32). Deal 751.18bn.
- History: 10 consecutive days of net outflow (since 10/20). 5-day sum -134.3bn.
- Streak: 10 days outflow (capped).

**Module 6: Sector Outlook**
- Tech: US tech down regular, up AH. ADR discounts mixed. HK tech (700, 9988, 3690, 1810) all up yesterday. Xiaomi (1810) +6.1%.
- Financials: US financials up. HK banks (5, 939, 1398, 3988) mostly down yesterday. Ping An (2318) +1.1%.
- Energy: US energy down. HK CNOOC (883) -0.7%.
- Property: Not directly in data but HK property likely weak.
- Consumption: Meituan +2.0%, Anta +1.4%.

**Module 7: Asia Focus**
- Nikkei 225: -0.33% (closed, 11/2)
- KOSPI: -3.00% (intraday as of 11/3 00:29 UTC) -> Must write "今日盤中（截至 00:29 UTC）"
- Taiwan: -2.49% (closed, 10/30 - stale)
- A-shares: SH +1.08%, SZ +1.63%, ChiNext +1.87% (intraday? data shows open/high/low, likely today 11/3 session). Wait, global.a_share doesn't have session_state. But timing says hk_phase pre_open, so A-share likely opening now or pre-open. The data shows open/high/low for 11/3? The date isn't explicit but "last" implies current. I'll treat as today's session (11/3) intraday.

**Module 8: CCASS Changes**
- ccass_diff.status ok. Moved data available (10/30 -> 11/02).
- Key moves:
  - 00700: CSDC A00003 +571k (+0.56%), A00004 not in moved list? Wait, 00700 moved shows CITI -2.9M, HSBC +1.8M, MS -1.1M, GS -0.95M, BOCI -0.8M, BOCHK +0.57M. CSDC A00003/4 not in moved list for 00700? Actually they are in static top but not in moved. Means no change or not top mover.
  - 09988: CSDC A00004 -4.08M (-0.42%), A00003 -4.0M (-0.41%). CITI +4.73M. HSBC -4.15M. UBS +3.67M. GS -1.81M.
  - 03690: HSBC -54.6M (-2.61%). SCB -5.0M. CITI +3.22M. BOCHK +2.0M. GS +1.6M. CSDC A00003 +1.5M.
  - 00005: HSBC -1.78M. UBS +0.86M. CSDC A00003 +0.65M. A00004 -0.58M. BNP -0.55M. CITI +0.52M.
  - 00939: HSBC +90.6M. CSDC A00004 -34.2M. CITI -31.5M. UBS +22.7M. CSDC A00003 -20.2M. SCB +16.7M.
  - 01398: CSDC A00004 +25.0M. BOCHK -22.9M. CSDC A00003 -22.0M. HSBC +16.6M. CITI -11.5M. GS +7.4M.
  - 00941: CITI -2.65M. CSDC A00004 +1.76M. CSDC A00003 +0.69M. BOCHK +0.47M. UBS -0.38M. HSBC -0.05M.
  - 02318: HSBC -17.3M. CITI +6.9M. CSDC A00004 +5.69M. MS +4.96M. BOCHK +2.83M. SCB +2.55M.

**Module 9: CBBC Street Distribution**
- Date: 2026-11-02.
- Ratio: Bull 45.2% : Bear 54.8% (Bear heavy).
- Bull heavy band: 22400-22499 (933.5). Dist to spot (23393) = 943.8 pts below.
- Bear heavy band: 23800-23899 (1142.9). Dist to spot = 456.2 pts above.
- 6-day trend (old->new): Bull 7035 -> 8007 (+13.8%). Bear 8244 -> 9710 (+17.8%). Both increasing.
- Total OI (sum bands): Bull 5973.0, Bear 4699.9 (Note: structure says bull_total_oi 5973, bear_total_oi 4699.9. But ratio says bear 54.8%. Different methodology. Must use program wording: "牛證單帶 1,003.7 ≥ 熊證單帶 986.3" wait data shows bull_heavy count 933.5, bear_heavy 1142.9. structure.bull_heavy_oi null. structure.bull_total_oi 5973.0. I will use derived.structure numbers for distances and trends.

**Module 10: Key Support/Resistance**
- Derived ladder:
  - Resistances: 23538 (Box top, +144.7), 23543.3 (5D High, +150), 23849.5 (Bear heavy band, +456.2)
  - Supports: 23254.2 (MA10, -139.1), 23249 (Box bottom, -144.3), 23156.51 (MA5, -236.8), 22928.27 (5D Low, -465)

**Module 11: Prediction Summary**
- Target date: 2026-11-03 (today).
- Derived inputs:
  - open_bias: implied_gap_pts 144.2 (gap up). open_votes up 4 vs down 1.
  - box: oscillation_score 1 (<2). box_low 23249, box_high 23538. avg_range_5d 288.8. last_range 272 (shrinking). turnover ratio 1.06 (not shrinking). implied_gap_vs_avg_range 0.5.
  - structure: dist to bull heavy 943.8, bear heavy 456.2. bull 6d up, bear 6d up.
  - flow: south 10 days outflow, 5d sum -134.3.
  - reversal_risk_score: 2 (>=2). Clues: ADR flat, US megacap reg vs AH opposite, volatility contraction, southbound outflow streak, rates curve normal.
  - retail_proxies: crowd 偏空 (CBBC偏空, South偏空, LI_ETF中性). contrarian 偏多.
  - rates_curve: 10Y-3M +91.2bp (not inverted).
  - last_day_close_position: 0.45 (mid-range).
  - base_low/base_high: need to calculate? derived doesn't give base_low/base_high explicitly in the prediction_review but derived.box has box_low/box_high. The instruction says base_low/base_high is full day range estimate. I need to derive or check if provided. Not in derived. I will estimate based on avg_range_5d 288.8 * VIX factor? Instruction says "近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點". Here avg_range_5d 288.8. VIX futures 20.25. Spot VIX 21.15. Roughly base range ~23393 +/- 144? No, that's box. Full day range usually wider. I'll use avg_range_5d ~289 pts. So base_low ~23104, base_high ~23682. But prediction_review shows previous prediction base_low 22850, base_high 23100? No, that was for 11/2. For 11/3, I need to compute. The instruction says "全日區間要有推導". I'll use avg_range_5d 288.8 as expected range. Center 23393. So base_low 23393 - 144 = 23249? No, that's half range. Full range 289 -> half 144.5. That matches box exactly (box is 0.5 * avg_range). So base_low/base_high might be 1.0 * avg_range? i.e. 23393 +/- 289 -> 23104 to 23682. I'll use that.

- Path Probs (5 paths): Need to assign probabilities summing to 1.
  - Gap up ~144 pts (implied_gap_pts). This is >30 (not flat), >120? 144 > 120. So "高開" likely.
  - oscillation_score 1 (<2) -> low oscillation prob.
  - reversal_risk_score 2 (>=2) -> reversal prob elevated.
  - open_votes up 4 vs down 1 -> bias up.
  - southbound 10 days outflow -> pressure on rally (high open low walk risk).
  - ADR flat, US megacap reg vs AH opposite -> uncertainty.
  - Bear heavy band at 23850 (456 pts away). Bull heavy far below.
  - VIX futures down (-0.64%), A50 down (-0.4%).
  
  Scenario assessment:
  - 高開高走: Gap up holds, momentum continues. Needs southbound turn, futures hold. Prob moderate. Say 20%.
  - 高開低走: Gap up but fade. Southbound outflow streak, reversal clues (vol contraction, megacap divergence), bear heavy band above as resistance. Prob high. Say 30%.
  - 低開高走: Unlikely given futures up 144 pts. Prob low. 5%.
  - 低開低走: Unlikely. 5%.
  - 區間震盪: Gap up but within box? Gap 144 pts. Box high 23538 (144 above close). Gap implies open ~23537 (futures last). That's exactly box top. Oscillation score 1 (<2). But volatility contraction suggests range-bound after breakout? "昨日振幅 272 < 近5日均值 289 → 容易走出區間震盪，突破後才談趨勢". Open at box top -> immediate resistance. Could chop. Prob 40%.
  
  Wait, sum: 20+30+5+5+40 = 100.
  Reversal prob = 高開低走 + 低開高走 = 30+5 = 35% (0.35).
  Osc prob = 區間震盪 = 40% (0.40).
  Direction: 高開 (since gap up). Intraday: most probable path is 區間震盪 (40%) or 高開低走 (30%). The `intraday` field in prediction line expects one label. Usually the highest prob path. Here 區間震盪 40%.
  `prob` = baseline scenario probability? Instruction: "prob ＝ 基准情景那条路径的概率，必须等于 path_probs[intraday]". So if intraday=區間震盪, prob=0.40.
  `reversal_prob` = 0.35. `osc_prob` = 0.40.
  `gap_range`: implied gap 144 pts. But futures 23537 vs cash 23393 = 144. Range -120~-40? No, that's old. Should be around +100 to +180? Let's say 100~180. But format requires negative for gap down? "gap_range=-120~-40" example. For gap up, positive? "gap_range=100~180". I'll use 100~180.
  `base_low`/`base_high`: 23104 / 23682 (approx).
  `key_signal`: night_futures (since pre_open).

Let's refine probabilities.
Derived.open_votes: up 4, down 1. Strong open bias up.
Derived.box.oscillation_score: 1. Clues: "昨日振幅收縮".
Derived.reversal_risk_score: 2. Clues: "南向連續流出", "美股常規盤與盤後方向相反", "波動收縮".
Retail: Crowd bearish (contrarian bullish).
Structure: Bear heavy band 456 pts above (resistance). Bull heavy far below (support far).
Flow: Southbound 10 days outflow (negative for follow-through).

High open (gap ~144) -> Open near 23537 (Box top 23538).
Immediate resistance at Box top / 5D High (23543).
Bear heavy band at 23850 (far).
Support at MA10 23254 / Box bottom 23249.

If open at 23537:
- High open high walk: Break 23543, target 23850. Needs volume, southbound inflow. Unlikely given outflow streak. 15%.
- High open low walk: Fail at 23543, retreat to 23250-23300. Fits reversal clues (vol contraction, southbound outflow, megacap divergence). 35%.
- Low open high walk: Gap down? Futures say no. 5%.
- Low open low walk: 5%.
- Range bound: Open 23537, chop 23400-23550. Fits "突破後才談趨勢" (breakout then trend), but here open AT breakout level. Might chop immediately. Oscillation score low (1) but clue says "容易走出區間震盪". 40%.

Sum 100.
Reversal = 35+5=40% (0.40).
Osc = 40% (0.40).
Direction = 高開.
Intraday = 區間震盪 (highest 40%).
Prob = 0.40.
Gap_range = 100~180 (points).
Base_low = 23104 (23393 - 289). Base_high = 23682 (23393 + 289).
Key_signal = night_futures.

Wait, `base_low`/`base_high` in prediction_review example: 22850/23100 for 11/2. HSI close 11/2 was 23393. 22850 is ~540 below. 23100 is ~290 below. That doesn't match avg_range. Maybe they use different calc. I'll stick to derived logic: "近5日平均振幅 289 點". Full day range ~289. Center yesterday close 23393. So 23393 +/- 144 = Box. Full range +/- 289 = 23104 / 23682. I'll use these.

Now write the report. Must use ## N. titles. No field paths in text. Use Chinese terms. Reference data with (field_name). No tables. Final line structured.

Check constraints:
- CCASS: Use CHINA SECURITIES DEPOSITORY AND CLEARING A00003/A00004 = 南向 (港股通). Not 北向.
- CBBC bands: Bull heavy BELOW spot -> support/kill bull. Bear heavy ABOVE spot -> resistance/kill bear. Derived says dist_to_bull_heavy_pts 943.8 (below), dist_to_bear_heavy_pts 456.2 (above). Correct.
- ADR: PDD no HK ref, ignore.
- Rates: 10Y-3M +91.2bp -> NOT inverted. Must not write inverted.
- VIX: Spot 21.15 (as_of 11/2). Futures 20.25. Use futures for forward view.
- Timing: us_phase us_afterhours, ah_status live. Write "盤後進行中快照 (截至 19:31 ET)".
- Prediction line format: 【預測】direction=...; gap_range=...; intraday=...; path_probs=...; reversal_prob=...; osc_prob=...; base_low=...; base_high=...; prob=...; key_signal=...

Let's draft.