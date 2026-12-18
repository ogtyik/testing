The user wants a Hong Kong pre-market briefing in Traditional Chinese based on the provided JSON data. I need to follow the strict structure of 9 modules (since ADR and sector weight modules are cancelled). Each module should have a conclusion first, then key data support. I must not fabricate numbers, only use provided data. I must reference field names in parentheses when citing numbers. I must handle suspect data appropriately. I must output in Markdown with ## N. Module Name headings.

Let me analyze the data and write each module.

First, check timing: timing.is_pre_open = true, target_date = 2026-12-11. So we are predicting today's open (2026-12-11). The briefing date is 2026-12-11.

Module 1: Overnight US Stocks Analysis
- US indices: DJI -3.13%, SPX -2.91%, IXIC -3.03% (regular close). After-hours: mostly slightly negative or mixed. Timing: us_phase = "us_afterhours", ah_status = "live". So we must phrase as "截至 19:48 ET 的盤後進行中快照".
- Sectors: Technology (XLK) -4.15% regular, -0.71% after-hours. Financials -2.72% regular, +0.16% after-hours. Energy -1.64% regular, +0.06% after-hours. etc.
- Megacaps: NVDA -5.46% regular, -0.47% after-hours; AAPL -3.08% regular, -0.13% after-hours; MSFT -3.56% regular, -0.54% after-hours; GOOGL -3.74% regular, -0.91% after-hours; AMZN -2.97% regular, -0.36% after-hours; META -0.28% regular, -1.28% after-hours; TSLA -0.33% regular, -0.57% after-hours.
- Futures: ES -0.22%, NQ -0.59%, YM -0.09%, VIX futures +0.16%, A50 -0.81%.
- Conclusion: US stocks sold off sharply in regular session, tech leading. After-hours slightly mixed but mostly lower. Futures point to further downside. Negative for HK open.

Module 2: Macro & Assets
- Rates: 10Y 4.929%, 5Y 4.775%, 3M 4.240%. Spread 10Y-3M = +68.9bp (positive slope, not inverted). derived.rates_curve.spread_10y3m_bp = 68.9 >0, so cannot write "倒掛".
- DXY: 105.70, +1.0%.
- WTI: 80.92, -1.21%. Gold: 3682.97, -1.68%.
- VIX spot: 26.23, +26.53% but suspect=true. So only cite VIX futures +0.16%.
- VHSI: not available, write "暫缺".

Module 3: Night Futures & Futures
- HSI futures: last 22128.7, change -271.3 (-1.21%), basis -295.73 (futures discount). Futures as of 2026-12-11 02:59:58, cash as of 2026-12-10. timing.is_pre_open=true, so we can talk about gap. derived.open_bias.implied_gap_pts = -295.7. Only one gap estimate allowed. OI: 139,085 (settled 2026-12-10), live 123,120 (ongoing session). OI change +2,706 1-day, +4,839 5-day, +121,924 20-day. Quadrant: "跌市增倉". But verdict says no predictive edge.
- Must not write "回補基差/低開壓力" because timing.is_pre_open=false? Actually timing.is_pre_open=true, so we are in pre-open. The rule says: "timing.is_pre_open=false 時（夜期與現貨同為當日數據，差值只是基差）唔好寫「回補基差/低開壓力」". Since is_pre_open=true, we can mention gap. But we must use derived.open_bias.implied_gap_pts as the only gap estimate. Also mention NQ/ES change and beta 0.4-0.6 for directional reference.

Module 4: Southbound Funds
- Latest: 2026-12-10, total net outflow -76.36 billion RMB (southbound.latest.total). Shenzhen -53.05, Shanghai -23.31. Streak: 1 day outflow (south_streak_dir = "流出", south_streak_days = 1). 5-day sum +0.33 (slight net inflow over 5 days). History shows volatility.

Module 5: HK Today Focus
- Asia indices: Nikkei 225 -2.87% (session_state = "盘中未收盘", as_of 2026-12-11 00:46 UTC). Must write "今日盤中（截至 00:46 UTC）". Kospi and TWII are previous close (2026-12-09) because dropped_partial. A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52% (as of 2026-12-10? Actually global.a_share data seems latest). 
- HK focus: based on weight stocks and sector strength. Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, but Alibaba -0.58%, Xiaomi -1.54%. Banks mixed. Tech heavyweights up, but US tech down sharply. Divergence.

Module 6: CCASS Core Weight Changes
- Status ok, date 2026-12-10, prev_date 2026-12-09. Changes for 5 stocks: 00700, 09988, 00941, 00005, 02800.
- Need to summarize net changes by participant with ID. For each stock, highlight largest delta. Merge A00003 and A00004 as ChinaClear via Shanghai/Shenzhen Connect (not "northbound").
- Example: 00700: Citibank (C00010) +3.80M shares (+0.64%), HSBC (C00019) +1.81M (+0.06%), Morgan Stanley (B01274) -1.68M (-0.53%), Goldman (B01451) -1.36M (-0.37%), ChinaClear Shenzhen (A00004) +1.10M (+0.23%), Standard Chartered (C00039) -0.96M (-0.27%).
- 09988: Citibank -4.09M (-0.10%), ChinaClear Shenzhen +3.57M (+0.39%), BNP Paribas -1.82M (-0.94%), ChinaClear Shanghai +1.34M (+0.13%), BOC HK +0.49M (+0.13%), UBS +0.40M (+0.07%).
- 00941: Citibank +2.34M (+1.33%), ChinaClear Shenzhen +0.84M (+0.10%), ChinaClear Shanghai +0.70M (+0.04%), UBS -0.70M (-0.51%), BOC HK +0.52M (+0.16%), HSBC +0.23M (+0.03%).
- 00005: HSBC +1.15M (+0.07%), Citibank +0.57M (+0.16%), BNP Paribas -0.55M (-0.60%), Standard Chartered +0.51M (+0.21%), ChinaClear Shanghai -0.35M (-0.02%), Hang Seng Bank -0.22M (-0.04%).
- 02800: ChinaClear Shanghai +138.10M (+135.62% huge), BNP Paribas -11.82M (-4.05%), HSBC +1.46M (+0.10%), Standard Chartered +0.77M (+0.27%), Bank Consortium Trust +0.42M (+0.20%), BOC HK +0.26M (+0.07%).
- Note: ChinaClear Shanghai (A00003) and Shenzhen (A00004) are separate channels.

Module 7: CBBC Street Distribution
- Status ok, date 2026-12-10. Ratio: Bull 45.2% : Bear 54.8% (cbbc_street.ratio). Bull heavy band 21800-21899 (861.6), Bear heavy band 22700-22799 (776.9). Spot 22424.43. Distance to bear heavy: 325.6 pts (derived.structure.attack_bear.dist_pts). Distance to bull heavy: -274.4 pts (attack_bull.dist_pts). 6-day trend: Bull decreasing -5.8%, Bear increasing +5.8% (bull_6d_trend, bear_6d_trend). 
- Interpretation: Bear certificates above current level (22700-22799) -> if market rises above, bear certs get killed (short squeeze). Bull certificates below (21800-21899) -> if market falls to there, bull certs get killed. Since bear heavy is closer (325 pts vs 575 pts), upside break more likely to trigger squeeze. But bear heavy >1000 pts? No, 325 pts < 1000, so it's a key level. Bull heavy 575 pts also <1000. Both are key.
- 30-day trend (relative futures contracts) and 1-year history (units) are in charts.

Module 8: Options & Large Position
- HKEX options: IV skew (put IV - call IV) for HSI: 2.99% (2026-12-10), down from 3.54% (2026-12-08). ATM IV 16.159%, historical percentile 11.4% (low). 4-week change -1.82%. IV - RV20 = -0.34% (IV slightly below realized vol). 
- Participant data: weeks Nov 9-13 and Nov 16-20 (latest two weeks). Long OI total increased from 129,739 to 154,264 (+18.9%), Short OI from 127,646 to 151,448 (+18.6%). Net long increased from 2,093 to 2,816 (+723). Both long and short expanded -> position size expansion, not directional. Quadrant: "跌市增倉" (falling market with increasing OI). 
- Verdicts: 1) Futures OI changes backtest: 1,398 days, all |IC| ≤ 0.035, no edge. 2) IV/Skew backtest: 151 samples, 80 tests, 0 significant. Must cite these.
- Restrictions: participants anonymous, weekly, only HSI futures. No per-strike OI. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.
- No entry/exit/stop loss.

Module 9: Open Prediction Summary
- derived.open_bias.implied_gap_pts = -295.7 (gap down). derived.box.box_low = 22284, box_high = 22565. reversal_risk_score = 2 (>=2, so mention reversal/oscillation probability up). reversal_clues list 6 items. oscillation_score = 1 (<2). 
- Direction bias: gap down ~296 pts, but with reversal risk (previous day was low open high close, volatility compression, bear certs crowded). Probability: base scenario (gap down) maybe 60%? But need to phrase as "基准情景" probability for a specific path. The user says: "給「基准情景」概率時要講明佢係哪一條路徑嘅概率；要表達「低开总概率」就另寫相加". So we can say: "低開基準情景（缺口向下約 296 點）概率約 60%，若加上低開高走反轉路徑，低開總概率約 70%。" But we must not invent numbers not in data. The data doesn't give probabilities. We can only say "傾向低開" and mention reversal risk score 2. We'll say "開盤傾向低開，隱含缺口約 296 點（derived.open_bias.implied_gap_pts），基準情景為低開震盪；反轉風險評分 2（derived.reversal_risk_score）顯示低開高走概率上升。"
- Box range: 22284-22565.
- Key observations: 1) Bear cert heavy at 22700-22799 (325 pts away) could trigger short squeeze if breached. 2) Southbound outflow continuing, but retail contrarian signal bullish (73.9% win rate). 3) US tech after-hours weakness may weigh.

Now, write each module with conclusion first, then key data. Use field references in parentheses. No tables. Keep concise.

Let's start.