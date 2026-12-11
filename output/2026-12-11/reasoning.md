The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (some cancelled), conclusion-first, no fabricated numbers, reference fields in parentheses, traditional Chinese, markdown, and specific gate logic.

Let me analyze the data and gates first.

Gates:
- ccass_sig: false → Module 6 only one line "本期核心權重持倉無顯著變動"
- night_sig: true → Module 3 stands alone
- retail_sig: true → retail appendix included (but user says not to write retail appendix? Actually gates.retail_sig=true means program will inject, but user says "唔寫散戶反指附錄（程式都唔會注入）" for false. Since it's true, I should include? Wait, the instruction says: "gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since it's true, the program DID inject (there's prediction_review with retail_stats). But the user also says "散戶反指附錄同理：只寫統計總結...唔好羅列逐日記錄". However, the module list only has 9 modules, and retail appendix is not a numbered module. The prediction_review is in the data. I think I should include a brief summary in Module 9 or separate? The instruction says "本模組到這裡結束：不要輸出任何 `【預測】direction=…` 之類...也不要寫「base_low=」「gap_range=」這類字段名". And "散戶反指附錄同理：只寫統計總結...". But there's no module 10. The user says "最後給出「今日重點觀察清單」（3-5 條）". I'll include retail contrarian summary in Module 9 or as a separate line? The prediction_review is in data. I'll include a brief in Module 9 or after? The instruction says "最後給出「今日重點觀察清單」". I'll put retail contrarian summary there or in Module 9. Let's see.

Modules:
1. 隔夜美股盤後分析
2. 宏觀與資產
3. 夜期與期指
4. 南向資金
5. 港股今日焦點
6. CCASS 核心權重持倉變動 (gate false -> one line)
7. 牛熊證街貨分布分析
8. 期權與大戶持倉
9. 開盤預測總結

Also need "今日重點觀察清單" at end.

Now, timing: collected at 2026-12-11 06:37 UTC (14:37 HKT). hk_phase: intraday. is_pre_open: false. target_date: 2026-12-14 (next trading day). us_phase: us_closed. ah_status: pre_session (not yet entered post-market for 2026-12-11). So we are in Hong Kong intraday (Dec 11), but predicting for Dec 14 (Monday). The data is as of Dec 11 intraday. The briefing is for "下一交易日（2026-12-14）" opening.

Important: Since is_pre_open=false and non-trading day collection? Actually it's intraday on Dec 11 (Friday). Next trading day is Dec 14 (Monday). So we must refer to "下一交易日（2026-12-14）" not "今日開盤".

Now, let's go module by module.

Module 1: 隔夜美股盤後分析
- US indices: DJI -3.13%, SPX -2.91%, IXIC -3.03% (regular close). After-hours: mostly slightly negative or flat. Timing: us_phase=us_closed, us_phase_note="美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值". ah_status=pre_session (not yet entered post-market for Dec 11). So the "overnight" is actually the previous close (Dec 10) and after-hours of Dec 10 (early Dec 11 ET). The data shows after-hours for Dec 11 01:35 AM ET (which is Dec 11 14:35 HKT). That's the after-hours of Dec 10 session. So we can describe that.
- Key points: Three indices down ~3%. Tech sector (XLK) -4.15% regular, -0.91% after-hours. Megacaps mostly down: NVDA -5.46% regular, -1.11% AH; AAPL -3.08% regular, +0.1% AH; MSFT -3.56% regular, -0.9% AH; GOOGL -3.74% regular, -1.34% AH; AMZN -2.97% regular, -0.47% AH; META -0.28% regular, -1.49% AH; TSLA -0.33% regular, -0.98% AH.
- Futures: ES -0.47%, NQ -0.88%, YM -0.36%, VIX futures +1.52%, A50 +0.12%.
- Transmission to HK: US futures down, A50 slightly up. Negative bias.

Module 2: 宏觀與資產
- Rates: 10Y 4.929%, 5Y 4.775%, 3M 4.240%. Spread 10Y-3M = +68.9bp (positive, not inverted). 5Y-10Y = -15.4bp (inverted? Actually 5Y > 10Y? 4.775 vs 4.929, so 5Y lower than 10Y, spread negative means 5Y-10Y = -15.4bp, so curve normal? Wait: spread_5y10y_bp = -15.4 means 5Y yield - 10Y yield = -15.4bp, so 10Y higher than 5Y by 15.4bp. That's normal upward sloping. But 10Y-3M positive 68.9bp, so not inverted.
- DXY: 105.67, +0.97%.
- WTI: 79.25, -3.25%. Gold: 3676.38, -1.85%.
- VIX spot: 26.23, +26.53% (suspect). VIX futures: 25.17, +1.52%. Use futures.
- VHSI: not available.

Module 3: 夜期與期指
- Night session: HSI futures last 22270.5, change -129.5 (-0.58%). HSI cash last 22222.27 (intraday). Basis 48.23 (suspect). Since is_pre_open=false, both are same day (Dec 11). The note: "timing.is_pre_open=false 時（夜期與現貨同為當日數據，差值只是基差）唔好寫「回補基差/低開壓力」". So we just state level and basis.
- OI: 139,085 (settled Dec 10), live 143,665 (Dec 11 session ongoing). OI increased.
- Implied gap: derived.open_bias.implied_gap_pts is null, note says not pre-open window. So no gap estimate.
- Direction: NQ -0.88%, ES -0.47%. Beta 0.4-0.6 => rough direction down.

Module 4: 南向資金
- Latest (Dec 10): total net outflow -76.36 billion RMB (sh2hk -23.31, sz2hk -53.05). Deal 797.85bn.
- Trend: previous day Dec 9 net inflow +36.91. So switched to outflow. 5-day sum? derived.flow.south_5d_sum = 0.33 (small net inflow over 5 days?). But latest day large outflow. Streak: 1 day outflow.
- Chart: synthetic chart with HSI candles, daily net flow, 20-day MA.

Module 5: 港股今日焦點
- Asia indices: Nikkei -3.76% (intraday, as of 06:30 UTC), Kospi -5.36% (intraday), Taiwan +0.64% (closed Dec 10). A-shares: SH -0.67%, SZ -0.79%, ChiNext -0.54% (all Dec 11 intraday? Actually data shows as_of 2026-12-11 for Nikkei/Kospi, Taiwan dropped partial bar Dec 11 so uses Dec 10 close). Must phrase: "今日盤中（截至 06:30 UTC）" for Nikkei/Kospi.
- HK stocks today (Dec 11 intraday): HSI -0.9% (22222). Key movers: Meituan +5.68%, JD +0.85%, Xiaomi -0.82%, Tencent -0.86%, Alibaba -1.7%, HSBC -3.36%, banks mixed. Turnover 181.7bn HKD (Dec 10). Today's turnover not yet final.
- Focus: Meituan strong, tech weak, banks under pressure. (Speculative based on weight stocks).

Module 6: CCASS 核心權重持倉變動
- Gate ccass_sig=false → only one line: "本期核心權重持倉無顯著變動"

Module 7: 牛熊證街貨分布分析
- Status ok, data date Dec 10 (T+1). Bull 45.2%, Bear 54.8%. Bull heavy band 21800-21899 (861.6), Bear heavy band 22700-22799 (776.9). Spot 22222.27. Distance to bull heavy: 372.8 pts (below), to bear heavy: 527.2 pts (above). 6-day trend: bull decreasing -5.8%, bear increasing +5.8%. Attack targets: bull attack at 22150 (72 pts below), bear attack at 22750 (528 pts above). Bull certs below spot -> pullback to there may kill bulls. Bear certs above spot -> break above may kill bears.
- Must mention data date: "數據日期 2026-12-10 收市後".

Module 8: 期權與大戶持倉
- IV: HSI ATM IV 16.159% (rank 11.4%, low), 4-week change -1.82%, IV-RV = -0.34 (cheap). PHS ATM 18.52% (rank 23.2%), 4wk -0.01%, IV-RV +2.02 (expensive). MHI similar to HSI. TCH ATM 28.34% (rank 46.4%), 4wk -9.41%. ALB ATM 38.82% (rank 47.5%), 4wk -18.38%.
- Skew: HSI 2.99 (put IV > call IV), 4wk change +0.29.
- Participant OI: Long OI increased 18.9%, Short OI increased 18.6% (both expanded). Net long increased 723 contracts. Quadrant: 跌市增倉 (price down, OI up). Market OI 170,646.
- Verdicts: Must cite backtest: ΔOI IC all ≤0.035, no edge. IV/Skew backtest 0 significant out of 80 tests. Hard limits: anonymous, weekly, only HSI futures. No per-strike OI. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.
- No trading advice.

Module 9: 開盤預測總結
- Derived: open_bias.implied_gap_pts null. Box: 22284-22565. Oscillation_score=2, reversal_risk_score=2. Reversal clues: ADR regular vs AH convergence, US regular and AH same direction, previous day was low-open-high-walk, oscillation clues (balanced votes, volatility contraction), 6-day street bearish, rates curve normal.
- Direction: US futures down, A50 slightly up, night session down. Bias slightly negative. Probability: base scenario? Need to assign. "基准情景" probability for a path. Since oscillation_score>=2, mention "震盪概率上升". Reversal_risk_score>=2, mention "反轉概率上升".
- Key observations: 1) US tech weakness vs A50 resilience. 2) Southbound outflow reversal. 3) CBBC bearish skew. 4) Options IV low, skew rising.

Now, "今日重點觀察清單" 3-5 items.

Let's write.

Important: Do not repeat table numbers. Reference fields in parentheses. Use traditional Chinese. No markdown tables. Use ## for modules.

Also, user said: "每個模組只寫簡易總結、唔好羅列——數字看圖（圖表區），文字講結論". So each module: 1-2 sentences conclusion, then key points.

Module 3: night_sig=true, so standalone.

Module 6: one line.

Module 9: simple summary, max 4 sentences.

Now, produce final answer.