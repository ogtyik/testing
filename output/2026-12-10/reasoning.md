The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (some cancelled), conclusion-first, no fabricated numbers, reference field names in parentheses, traditional Chinese, markdown with ## headings, and a final watchlist.

Key constraints from the prompt:
- Modules 1-9 as specified (ADR and sector weight modules cancelled).
- Gates: ccass_sig=true (write module 6), night_sig=true (write module 3), retail_sig=true (write retail appendix).
- Do not repeat table numbers; only interpret.
- Use field names in parentheses for citations.
- No intra-day layer content.
- No three-system technical analysis.
- Final watchlist 3-5 items.

Let me parse the data and write each module.

First, overall assessment: timing.is_pre_open=false, target_date=2026-12-11. So "下一交易日（2026-12-11）" for open prediction.

Module 1: Overnight US analysis.
- US indices: DJI -0.77%, SPX -0.14%, IXIC +0.22% (regular close). us_phase=us_regular (market still in session at collection time 09:45 ET). So must phrase as "美股正在盤中（09:45 ET），上述為盤中最新價" per timing.us_phase_note.
- Sectors: Tech +0.28%, Financial -0.29%, Industrial -1.33%, Materials -1.35%.
- Megacap: META +2.49%, TSLA +1.12%, MSFT +0.74%, others slightly down.
- After-hours: NVDA +3.02%, TSLA +1.23%, BABA +0.46%, AAPL -0.72%. But ah_status=pre_session (not yet in after-hours). So after-hours data is from previous day (Dec 9 18:55 ET). Note: window_mix unknown.
- Futures: ES -0.05%, NQ +0.22%, YM -0.84%, VIX futures -2.03%, A50 +0.18%.
- Transmission to HK: US futures mixed, A50 slightly up, VIX futures down suggesting risk-off easing.

Module 2: Macro & Assets.
- Rates: 10Y 4.937%, 3M 4.243%, spread +69.4bp (positive slope, not inverted). derived.rates_curve.curve_state says normal.
- DXY 104.65 (-0.09%), VIX 20.73 (-5.04%), WTI 83.01 (+1.22%), Gold 3795.38 (-0.17%).
- VHSI: write "暫缺".

Module 3: Night Futures & Futures.
- HSI futures last 22440.65, cash 22424.43, basis +16.22 (futures premium). night_sig=true so write full.
- OI: 139,085 (settled), live 123,120 (next session). OI increased +2,706 1-day.
- Basis structure: futures premium 16 pts, small. Since is_pre_open=false, both same day, difference is just basis, not gap fill pressure.
- Open bias: derived.open_bias.implied_gap_pts=null, note says not pre-open window, so no gap estimate. Use NQ/ES beta 0.4-0.6 for directional reference only.

Module 4: Southbound Funds.
- Latest (2026-12-10): total net outflow -76.36亿 RMB (sh2hk -23.31, sz2hk -53.05). Deal 797.85亿.
- Trend: previous day +36.91 inflow, today outflow. 5-day sum +0.33 (near zero). Streak: 1 day outflow.
- Chart-driven: mention synthetic chart (HSI candle + daily net flow + 20MA).

Module 5: HK Today Focus.
- Asia indices: Nikkei +0.77%, KOSPI +1.71%, Taiwan +0.64% (all closed). A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52% (intraday as of 2026-12-10). Must phrase as "今日盤中（截至 xx:xx UTC）" for Asia indices since session_state=已收盤? Actually global.asia shows session_state=已收盤 for Nikkei/KOSPI, Taiwan also closed. So can treat as previous close. But timing.is_pre_open=false, so "下一交易日" for HK open. For Asia indices, they are already closed for Dec 10, so it's "上一交易日收盤表現". However instruction: "session_state=盤中未收盤時必須寫「今日盤中（截至 xx:xx UTC）」，不得表述為昨日收盤表現；已收盤才可當作上一交易日收盤引用". They are closed, so can reference as previous close.
- HK stocks: Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, Xiaomi -1.54%, HSBC +0.31%, banks mixed. Focus: tech rebound, property? No property data. Weighted sectors: tech up, financials flat.

Module 6: CCASS Core Weight Changes.
- ccass_sig=true, status=ok. Diff from 2026-12-07 to 2026-12-10.
- Key moves:
  - 02800 (Tracker Fund): A00003 (China Clear) -51.49M shares (-33.58% of its holding, -0.94% total issued), C00010 (Citibank) -41.07M (-4.54%), C00039 (StanChart) -30.57M (-9.53%). C00093 (BNP) +9.93M (+3.52%).
  - 00700: C00010 -4.92M (-0.82%), C00019 +1.87M (+0.06%), A00003 +1.65M (+0.26%).
  - 09988: C00010 -19.16M (-0.46%), C00019 +9.02M (+0.14%), B01161 (UBS) +7.24M (+1.29%), C00040 (ICBC) +6.90M (+2.22%), C00093 -5.49M (-2.76%).
  - 00005: C00010 -12.54M (-3.33%), C00019 +11.71M (+0.70%), C00093 -4.75M (-4.93%).
  - 00941: C00039 -5.48M (-2.38%), C00019 -3.07M (-0.40%), A00003 -1.28M (-0.06%).
- Anomalies: 02800 A00003 large reduction (new entry since Dec 4). 00005 C00019 continuous 5-day accumulation. 09988 C00019 continuous 5-day accumulation. Divergence: retail +595k vs custodian -108.8M (distributive divergence).
- Categories: foreign custodian -116.9M, mixed max holder +15.6M, northbound -50.2M, IB hedge +9.8M, local bank +8.1M, retail broker +0.6M.

Module 7: CBBC Street Distribution.
- Status ok, date 2026-12-10 (T+1 settled). Ratio: Bull 45.2% : Bear 54.8%.
- Bull heavy band: 21800-21899 (861.6). Bear heavy band: 22700-22799 (776.9).
- Spot 22424.43. Distance to bull heavy: -274.4 pts (below). Distance to bear heavy: +325.1 pts (above).
- Attack targets: Bear certs at 22700-22799 (326 pts away) - break above triggers bear kill. Bull certs at 22100-22199 (274 pts away) - pullback triggers bull kill.
- 6-day trend: Bull OI decreased -5.8%, Bear OI increased +5.8%.
- Note: bands beyond 1000 pts not key.

Module 8: Options & Large Position.
- HKEX options: IV skew data for HSI, PHS, MHI, TCH, ALB.
- HSI ATM IV 16.159% (11.4%ile historic), 4w change -1.82%, skew 2.99 (+0.29 4w). IV-RV = -0.34 (cheap).
- PHS ATM IV 18.52% (23.2%ile), 4w change -0.01%, skew 2.9. IV-RV = +2.02 (expensive).
- MHI similar to HSI.
- TCH ATM IV 28.34% (46.4%ile), 4w change -9.41%.
- ALB ATM IV 38.82% (47.5%ile), 4w change -18.38%.
- Participant OI: Long total 154,264 (+18.9%), Short total 151,448 (+18.6%), Net +2,816 (increase 723). Both long/short expanded -> position size increase, not directional. Net long-short = +2,816 (descriptive not predictive).
- Quadrant: falling market rising OI (跌市增倉).
- Verdicts: OI changes no edge (|IC|<=0.035). IV/Skew no edge (0 significant). Must cite.
- Hard limits: anonymous, weekly, only HSI futures. No per-strike OI.

Module 9: Open Prediction Summary.
- Derived: open_bias.implied_gap_pts=null (not pre-open). Box: 22284-22565 (ref close 22424 ± 0.5*avg 5d range 140).
- Oscillation score 2 (>=2) -> range-bound probability up. Reversal risk score 2 (>=2) -> reversal probability up.
- Clues: ADR same-calibre comparison (regular +0.72% vs extended +0.96%, narrowing 0.24pp). US regular & after-hours same direction. Previous day was low-open high-walk (-95 gap, +76 close vs open). Open votes 3 up / 2 down balanced. Volatility contraction. 6-day street: bear up, bear down -> pessimistic crowded, break above bear heavy could trigger short-cover rally. Rate curve normal.
- Directional bias: NQ +0.22%, ES -0.05%, A50 +0.18% -> slightly positive external. Beta 0.4-0.6 -> ~+40 to +130 pts directional reference.
- Probability: Base scenario (range-bound) high. Low open total prob? Not specified. Use derived.box.
- Key observations: 1) Bear cert heavy at 22700-22799 (326 pts) as upside catalyst. 2) Southbound outflow -76.36bn continues, but 5d sum near zero.

Retail Appendix: Contrarian win rate 72.7% (16/22). Crowd bearish (2 votes bear). Contrarian side: long/avoid low open.

Now write each module with conclusion first, then key data points. Use field names in parentheses. No tables. Keep concise.

Let's draft.