The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (## 1. to ## 9.), conclusion-first, minimal text, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output.

Key constraints from the prompt:
- Module 1: Overnight US analysis. Use timing.ah_status and timing.us_phase. ah_status is "pre_session", us_phase is "us_closed". So US market is closed, we have regular close data. Futures (ES/NQ/YM) are down.
- Module 2: Macro & Assets. Rates curve: spread_10y3m_bp = 75.7 > 0, so NOT inverted. DXY up slightly, WTI up, Gold down slightly, VIX spot suspect? VIX spot source is yfinance_batch, not marked suspect in rates_assets.vix, but VIX futures up 2.22%. Use VIX futures for risk sentiment.
- Module 3: Night Futures & Futures. HSI futures last 22462.72 vs cash 22424.889 (basis 37.83, suspect). Timing.is_pre_open = false, so cash and futures same day. Do not say "fill gap". OI data available (status ok). Only one gap estimate allowed: derived.open_bias.implied_gap_pts is null (non pre-open window). So mention NQ/ES down, beta 0.4-0.6 for direction only.
- Module 4: Southbound. Latest total +98.31 billion RMB (southbound.latest.total). History shows inflow. 1 day streak inflow.
- Module 5: HK Today Focus. Asia indices: Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% (but note dropped partial, as_of 2026-12-08). A-shares down. Session_state for Asia: "已收盘". Since timing.is_pre_open=false, we are in intraday for HK (collected 15:38 HKT), but prediction target is next trading day (2026-12-10). So "今日焦點" refers to next trading day? The prompt says: "timing.is_pre_open=false 或非交易日採集時，全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date）」。" So I must use "下一交易日（2026-12-10）" instead of "今日".
- Module 6: CCASS. Status "same_date". Data date 2026-12-08. No diff. Must write that CCASS snapshot obtained but same date as previous, so no diff.
- Module 7: CBBC Street. Status "ok". Data date 2026-12-08. Bull 47.3%, Bear 52.7%. Bull heavy 21800-21899 (903.5), Bear heavy 22700-22799 (614.1). Spot 22424.889. Dist to bear heavy 324.6 pts, bull heavy 575.4 pts. Bear heavy is closer. 6d trend both up.
- Module 8: Options & Large Holders. HKEX options status ok. IV analysis: HSI ATM IV 17.53, rank 20.8% (low), 4w change -0.45, IV-RV 0.63. PHS ATM 19.62, rank 38.3%, 4w +1.09, IV-RV 2.72. MHI similar to HSI. Participant: long and short both increased ~18.9% and 18.6% (position size expansion, not directional). Net long increased 723 contracts. Quadrant: "跌市增倉" (falling market, increasing OI). Verdicts: OI changes no edge (|IC|<=0.035), IV/Skew no edge (0 significant). Must cite these two verdicts. Roll suspect? Not mentioned for options. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.
- Module 9: Opening Prediction Summary. Derived: open_bias.implied_gap_pts null. Box: 22399-22706. Oscillation_score 2 (>=2, so mention oscillation probability up). Reversal_risk_score 2 (>=2, mention reversal probability up). Clues listed. Southbound inflow. Structure: bear heavy closer. Target date 2026-12-10.

Now, compose each module with 1-2 sentences summary + key points. No tables. Reference fields in parentheses.

Let's draft.

Module 1: US indices closed higher (DJI +0.63%, SPX +0.48%, IXIC +0.84%). Tech led (XLK +1.48%), Materials lagged (XLB -1.14%). Futures (ES -0.45%, NQ -0.79%, YM -0.32%) down in Asian session, VIX futures +2.22%. Since ah_status=pre_session, no after-hours for indices; megacaps after-hours mostly down (suspect flags on NVDA, GOOGL, TSLA, BABA, JD, BIDU, NTES). Transmission: futures weakness suggests lower open bias for HK.

Module 2: US 10Y-3M spread +75.7bp (positive slope, no inversion). DXY +0.1%, WTI +0.39%, Gold -0.18%. VIX futures +2.22% (spot 21.83, -6.15% but use futures for risk). VHSI unavailable.

Module 3: HSI futures 22462.72, cash 22424.89, basis +37.83 (suspect, intraday snapshot). OI 137,318 (2026-12-08), 1-day -5,139, 5-day +692, 20-day +120,343, percentile 80.9%. Since is_pre_open=false, basis is just intraday diff, not gap signal. NQ -0.79%, ES -0.45%; using beta 0.4-0.6 implies directional downside bias for HK open.

Module 4: Southbound latest (2026-12-08) net inflow +98.31 billion RMB (southbound.latest.total), 1-day inflow streak. 5-day sum +126.92 billion. Consistent buying pressure.

Module 5: Asia indices closed (Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% as of 2026-12-08). A-shares mixed (SH -0.12%, SZ -0.94%, ChiNext -1.35%). For next trading day (2026-12-10), focus on whether HK tech follows US megacap after-hours weakness and China policy cues (speculative).

Module 6: CCASS snapshot date 2026-12-08 obtained, but same as previous period (ccass_diff.status=same_date) → no net change data this period. Static top holders shown (e.g., 00700: C00019 32.31%, A00003 6.91%, A00004 5.31%).

Module 7: CBBC street (2026-12-08 close): Bull 47.3% vs Bear 52.7% (relative futures contracts). Bull heavy 21800-21899 (903.5), Bear heavy 22700-22799 (614.1). Spot 22424.89. Bear heavy band 325 pts above (closer), bull heavy 575 pts below. 6-day trend: both rising (bull +4.8%, bear +6.4%). Bear heavy band is key resistance (kill bear if breached); bull heavy band support (kill bull if tested).

Module 8: Options (RP006, 2026-12-08): HSI ATM IV 17.53% (hist rank 20.8%, cheap), 4w -0.45%, IV-RV +0.63%. PHS ATM 19.62% (rank 38.3%), 4w +1.09%, IV-RV +2.72%. MHI similar to HSI. Large holders (week to 2026-11-20): long OI +18.9%, short OI +18.6% → position expansion, not directional; net long +723. Quadrant: falling market rising OI. Verdicts: 1) HSI futures ΔOI 1/5/20-day vs forward returns 1,398 days: all |IC|≤0.035, no edge. 2) IV/Skew 80 tests: 0 significant, no edge. Constraints: anonymous, weekly, HSI futures only; no per-strike OI in free files.

Module 9: Next trading day (2026-12-10) open bias: futures down, ADR after-hours discount narrowing (regular -0.64% vs AH +0.42% on 4 names), but NQ/ES down vs AH up divergence. Box range 22399-22706 (derived.box). Oscillation score 2 (vol compression, volume shrink) → range-bound bias. Reversal score 2 (divergences, prior trend extension) → reversal risk elevated. Key watch: 22700 bear heavy band breach (upside), 22399 box low (downside). Southbound inflow supportive.

Now write in Traditional Chinese, Markdown, with module headers. Ensure field references in parentheses. No bold/italic unless needed. Keep concise.