The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 7 modules with specific titles, conclusion-first approach, no fabricated numbers, reference data fields by Chinese names in parentheses, respect gates (ccass_sig=false, night_sig=true, retail_sig=true), and output in Traditional Chinese.

Let me analyze the data and structure the response.

First, check gates:
- ccass_sig: false → Module 5 only one line "本期核心權重持倉無顯著變動"
- night_sig: true → Module 3 normal
- retail_sig: true → retail appendix included (but user says not to write retail appendix if retail_sig=false, but it's true, so include? Actually the instruction says "gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since retail_sig=true, the appendix is injected, but the user says "正文唔准復述程式表/圖表已有嘅數字". The prediction_review shows retail_stats with n=0. I'll include a brief note in Module 6 or 7? Actually the retail appendix is separate. The instruction says "程式會机械剔除但唔好靠佢。" I'll just follow the module structure.

Now, timing: is_pre_open=false, target_date=2026-12-14 (next trading day). So all references to "today" should be "下一交易日（2026-12-14）".

Data highlights:
- US indices: DJI -3.13%, SPX -2.91%, IXIC -3.03% (regular close Dec 10). After-hours/pre-market: mostly slightly up (pre-market Dec 11). us_phase="us_pre", us_phase_note="美股盤前時段進行中（09:00 ET）：gb_ 的 f[21..24] 是盤前價". ah_status="pre_session". So we must describe as "截至 09:00 ET 的盤前進行中快照".
- US futures: ES -0.01%, NQ +0.2%, YM -0.08%, VIX futures -1.0%, A50 +0.24%.
- Rates: 10Y 4.93%, 5Y 4.78%, 3M 4.24%, spread 10Y-3M +68.9bp (positive slope, not inverted). DXY +0.97%, WTI -5.03%, Gold -0.04%, VIX spot suspect (26.53% change).
- HSI futures: last 22281.48, basis 54.07 (futures premium), OI 143,665 (+4,580 1D). Night session: futures up 0.32%.
- Southbound: latest Dec 11 net inflow 88.19bn RMB (sh2hk 64.98, sz2hk 23.2). 1 day inflow streak.
- CCASS: status ok but ccass_diff missing (no previous snapshot). So Module 5: "本期核心權重持倉無顯著變動".
- CBBC street: bull 37.3%, bear 62.7% (data date 2026-12-11). Bull heavy band 21800-21899 (956.7), bear heavy 22700-22799 (608.6). Spot 22227.41. Dist to bull heavy 377.9 pts, bear heavy 522.1 pts. 6-day trend: both decreasing.
- Options: HSI ATM IV 16.22 (rank 11.9%), skew 2.95. Participant long OI 154,264 (+18.9%), short OI 151,448 (+18.6%), net long 2,816. Quadrant: 跌市增倉. Verdicts: OI changes no edge (|IC|<=0.035), IV/Skew no edge (0 significant).
- Derived: open_bias implied_gap_pts null (non-pre-open window). Box: 22085-22369. Reversal risk score 1. Clues: ADR regular vs pre-market convergence (regular -2.02% vs pre +0.71%, gap narrowed 2.73pp), previous day was low-open-high-walk (-380 gap, +183 close vs open), rates curve normal.

Now write modules.

Module 1: 隔夜美股盤後分析
- Conclusion: US stocks fell sharply in regular session (DJI -3.1%, SPX -2.9%, NDX -3.0%), but pre-market shows slight rebound. Transmission to HK: negative overnight lead but pre-market resilience may cushion open.
- Key points: 1) Three indices down 3%+ led by tech (NVDA -5.5%, MSFT -3.6%). 2) Pre-market (09:00 ET) shows marginal gains in most mega-caps (META +1.5%, AMZN +0.3%). 3) US futures mixed (NQ +0.2%, ES flat), A50 +0.24% supportive.

Module 2: 宏觀與資產
- Conclusion: Rates curve positively sloped (10Y-3M +68.9bp), USD stronger, oil down sharply, gold flat, VIX spot suspect.
- Key points: 1) 10Y yield 4.93%, 3M 4.24%, spread +68.9bp (no inversion). 2) DXY +0.97% to 105.67. 3) WTI -5.0% to 77.8, Gold ~3744. 4) VIX spot data suspect, use futures (-1.0%).

Module 3: 夜期與期指
- Conclusion: HSI futures at 22281 (+0.32%), premium 54 pts, OI rising (+4,580), suggesting short-term bullish bias but basis is same-day (not pre-open gap).
- Key points: 1) Night session futures up 71 pts (0.32%), premium 54 pts vs cash. 2) OI 143,665 (+4,580 1D, +3,933 5D), 88.8%ile. 3) A50 futures +0.24% supportive. 4) Since is_pre_open=false, basis is same-day, not opening gap indicator.

Module 4: 南向資金
- Conclusion: Latest net inflow 88.19bn RMB (Dec 11), first inflow day after prior outflow, trend turning positive.
- Key points: 1) Dec 11 net buy 88.19bn (Shanghai 64.98, Shenzhen 23.20). 2) 1-day inflow streak. 3) 20-day average flow positive.

Module 5: CCASS 核心權重持倉變動
- Since ccass_sig=false: "本期核心權重持倉無顯著變動"

Module 6: 牛熊證街貨分布分析
- Conclusion: Bear certs dominate (62.7% vs 37.3%), heavy bear band at 22700-22799 (608.6), heavy bull at 21800-21899 (956.7). Spot 22227, closer to bull heavy (378 pts) than bear heavy (522 pts). Both sides decreasing over 6 days.
- Key points: 1) Bear share 62.7%, bull 37.3% (data date 2026-12-11). 2) Bull heavy 21800-21899 (956.7), bear heavy 22700-22799 (608.6). 3) Spot 378 pts above bull heavy, 522 pts below bear heavy. 4) 6-day trend: bull -29.3%, bear -9.0% (both decreasing).

Module 7: 期權與大戶持倉
- Conclusion: HSI ATM IV 16.22% (low 11.9%ile), skew 2.95. Large participants net long 2,816 contracts (+723), both long/short up ~19%. Quadrant: falling market with rising OI. Backtests show no predictive edge for OI changes or IV/skew.
- Key points: 1) HSI IV 16.22% (rank 11.9%), skew 2.95. 2) Participant long 154,264 (+18.9%), short 151,448 (+18.6%), net long 2,816. 3) Quadrant: 跌市增倉. 4) Backtests: OI changes IC|≤0.035, IV/Skew 0 significant.

Finally, 今日重點觀察清單 (3-5 items):
1. 美股盤前反彈能否延續（NQ +0.2%、A50 +0.24%）
2. 恒指期貨升水 54 點、OI 增倉 4,580 張，短線多頭意願
3. 南向資金單日流入 88 億、連續 1 日轉正
4. 牛熊證熊佔 62.7%、重貨帶 22700 上方 522 點、牛重貨 21800 下方 378 點
5. 隱波極低（HSI ATM IV 16.2%、11.9%ile）、Skew 2.95、大戶雙增倉但回測無邊際

Now write in Markdown with ## N. 模块名 headings. Ensure no English field paths, use Chinese descriptors. No tables. No numbers from tables unless referencing with (字段名). But instruction says "需要引用數字時，直接寫數值並括號標注字段名即可". So I can write numbers and put field name in parentheses. But also "正文唔准復述程式表/圖表已有嘅數字". So I should not repeat numbers that are in the tables. However, the tables are inserted by program later. The text should just give judgment and key data points. I'll include key numbers with field names in parentheses.

Let's draft.