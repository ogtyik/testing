The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules with specific titles, conclusion-first structure, referencing data fields in parentheses, no fabricated numbers, traditional Chinese, markdown output.

Let me analyze the data and structure the response module by module.

First, check timing: timing.is_pre_open = false, timing.target_date = "2026-12-10". So we're in intraday (hk_phase = "intraday"), predicting for next trading day (2026-12-10). Must use "下一交易日（2026-12-10）" not "今日開盤".

Module 1: 隔夜美股盤後分析
- US market session_state = "已收盘", us_phase = "us_closed", us_phase_note = "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"
- ah_status = "pre_session" (尚未進入 2026-12-09 的盤後時段)
- Indices: DJI +0.63%, SPX +0.48%, IXIC +0.84% (regular_close values)
- Sectors: Tech (XLK) +1.48% regular, but after_hours -1.27%; Financial (XLF) +0.21% regular, after_hours -0.43%; Energy (XLE) +0.27% regular, after_hours -0.11%
- Megacaps: Mixed regular session, but after_hours mostly negative (NVDA -1.02%, AAPL -0.46%, MSFT -1.38%, GOOGL -0.78%, AMZN -1.05%, META -1.29%, TSLA -1.63%)
- Futures: ES -0.61%, NQ -1.07%, YM -0.47%, VIX +3.64%, A50 +0.09%
- Since ah_status = pre_session, we only have regular close, no after-hours for indices. Futures show overnight direction.

Module 2: 宏觀與資產
- Rates: 10Y 5.004%, 3M 4.247%, spread +75.7bp (positive slope, not inverted)
- DXY 104.74 (+0.1%)
- WTI 82.36 (+0.08%), Gold 3790.28 (-0.18%)
- VIX spot 21.83 (-6.15%), but VIX futures +3.64% (suspect? vix source yfinance_batch, not marked suspect)
- VHSI: write "暫缺"

Module 3: 夜期與期指
- HSI futures last 22403.44, change -154.56 (-0.69%), basis 13.26 (suspect=true)
- HSI cash last 22390.18 (as of 2026-12-09 13:42:52)
- timing.is_pre_open = false, so futures and cash same day, basis just basis not gap
- OI: 137,318 (2026-12-08), 1-day -5,139, 5-day +692, 20-day +120,343, percentile 80.9%
- derived.open_bias.implied_gap_pts = null (non-pre-open window)
- Only one gap estimate allowed: derived.open_bias.implied_gap_pts (null here)
- For NQ/ES move: NQ -1.07%, ES -0.61%, beta 0.4-0.6 for direction only

Module 4: 南向資金
- Latest 2026-12-08: total +98.31亿 (sh2hk +71.63, sz2hk +26.69)
- 5-day sum: +126.92亿 (derived.flow.south_5d_sum)
- Streak: 1 day inflow (south_streak_days=1, dir=流入)
- History shows volatile flows

Module 5: 港股今日焦點
- Asia indices: Nikkei -1.17% (session_state 盤中未收盤, as_of 2026-12-09 05:41 UTC), KOSPI -1.35% (盤中未收盤), Taiwan +0.23% (已收盤, as_of 2026-12-08)
- A-shares: SH -0.1%, SZ -0.74%, ChiNext -1.12%
- HK stocks intraday (as_of 2026-12-09 13:42): Tencent 349.4 (0%), Alibaba 85.75 (-0.058%), Meituan 67.3 (-0.737%), JD 102.7 (+0.391%), Baidu 62.15 (+0.323%), Xiaomi 24.9 (-0.24%), HSBC 126.7 (-1.783%), banks weak
- Since hk_phase = intraday, must write "今日盤中（截至 13:42 HKT）" not yesterday close

Module 6: CCASS 核心權重持倉變動
- ccass_diff.status = ok, date 2026-12-08 vs prev 2026-12-07
- 00700: CITIBANK (C00010) -624万股 (-1.04%), A00003 +143万股 (+0.23%), UBS +61万股, A00004 +36万股, SCB -33万股, HSBC +31万股
- 09988: CITIBANK -736万股 (-0.18%), UBS +639万股 (+1.14%), BNP -532万股 (-2.67%), ICBC +475万股 (+1.53%), SCB -308万股 (-0.48%), HSBC +205万股
- 00941: A00003 -370万股 (-0.19%), SCB -351万股 (-1.53%), HSBC -318万股 (-0.42%), A00004 -116万股, BOC +93万股, HSS +59万股
- 00005: CITIBANK -1298万股 (-3.45%), HSBC +861万股 (+0.51%), BNP -314万股 (-3.26%), A00003 +90万股, BOC +18万股, UBS -4.3万股
- 02800: A00003 +5312万股 (+34.65%), CITIBANK -3558万股 (-3.94%), SCB -3097万股 (-9.66%), BNP -1488万股 (-5.28%), HSBC -287万股, BOC +141万股
- Note: A00003/A00004 are ChinaClear via Shanghai/Shenzhen Connect (not "northbound")

Module 7: 牛熊證街貨分布分析
- cbbc_street.status = ok, date 2026-12-08 (T+1 settlement)
- Ratio: 牛證 47.3% : 熊證 52.7%
- Bull heavy band: 21800-21899 (903.5), Bear heavy: 22700-22799 (614.1)
- Spot 22390.18
- Attack bear: 22700-22799 mid 22750, dist 359.8 pts (上破易殺熊)
- Attack bull: 22100-22199 mid 22150, dist -240.2 pts (回落易殺牛)
- 6-day trend: bull +4.8%, bear +6.4% (both up but not strict)
- Dist to bull heavy 540.7 pts, bear heavy 359.3 pts
- Bear heavy band >1000 pts? No, 359 pts < 1000, so it's a key level. Bull heavy 540 pts < 1000 also key.

Module 8: 期權與大戶持倉
- options_pos.status = ok
- IV analysis: HSI ATM 17.53, rank 20.8% (low), 4w change -0.45, skew 3.54, 4w change +0.84, IV-RV 0.63
- PHS ATM 19.62, rank 38.3%, 4w +1.09, skew 3.29, IV-RV 2.72
- MHI ATM 17.53, rank 20.9%, 4w -0.45, skew 4.24, IV-RV 0.63
- Participant: long OI 154,264 (+18.9%), short OI 151,448 (+18.6%), net +723, market OI 170,646
- Quadrant: 跌市增倉 (spot -5.19%, OI up)
- Verdicts: 1) OI changes no edge (|IC|≤0.035), 2) IV/Skew no edge (0/80 significant)
- Must mention: participants anonymous, weekly, only HSI futures; no per-strike OI in free files
- Roll suspect: single day |ΔOI|>25% flagged (not in this period? OI 1-day -5,139 on 137k = -3.7%, not >25%)
- Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權

Module 9: 開盤預測總結
- derived.open_bias.implied_gap_pts = null (non-pre-open)
- derived.box: box_low 22399, box_high 22706 (ref close 22552.78 ± 0.5*avg_range_5d 154)
- oscillation_score = 2 (≥2 => "震盪概率上升"), clues: range shrinking, turnover shrinking
- reversal_risk_score = 2 (≥2 => "反轉概率上升"), clues: multiple (ADR divergence, megacap regular vs after-hours divergence, NQ vs ADR divergence, basis suspect, prior day high-open-high-walk, vol compression, volume shrinkage, curve not inverted)
- open_bias: US megacap regular +0.81%, after-hours -1.09%, ES -0.61%, NQ -1.07%, A50 +0.09%, VIX fut +3.64%, ADR discount regular -0.55%, AH +0.12%
- Direction: mixed signals. Futures down, ADR AH slightly positive, but regular ADR discount negative. NQ -1.07% suggests downside.
- Probability: base scenario? Need to assign. Since derived.open_bias.implied_gap_pts null, no gap estimate. But futures suggest lower open.
- Key observations: 1) NQ/ES downside vs ADR AH resilience divergence, 2) oscillation/reversal scores elevated, 3) southbound inflow streak, 4) CBBC bear heavy band at 22700 (360 pts away) as upside target, bull heavy at 21800 (540 pts) as downside target.

Now write the briefing following format. Use ## N. 模块名 as headers. No tables, just text with data references in parentheses.

Let's draft.