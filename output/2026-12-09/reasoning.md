The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (but ADR and sector weight modules are cancelled), each with a level-2 heading matching exactly the specified titles. Each module should have a 1-2 sentence conclusion first, then key data support. No fabricated numbers, only use provided data. Use Markdown. Traditional Chinese. No tables in text (charts are inserted by program). Reference fields in parentheses. Handle missing data appropriately. Final "今日重點觀察清單" with 3-5 items.

Let me parse the data and timing.

Timing: collected 2026-12-09 08:15 UTC (16:15 HKT). hk_phase: post_close. us_phase: us_closed. is_pre_open: false. target_date: 2026-12-10 (next trading day). ah_status: pre_session (not yet entered after-hours for 2026-12-09). So we are writing for next trading day (2026-12-10) open prediction.

Module 1: 隔夜美股盤後分析. US market closed (us_phase_note: "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"). ah_status: pre_session. So we have regular close values for Dec 8 (as_of_et_date). After-hours data exists for some stocks (window_mix: other). But indices have no after-hours. Use futures for direction. US indices: DJI +0.63%, SPX +0.48%, IXIC +0.84% (regular close). Sectors: Tech +1.48%, Financial +0.21%, Energy +0.27%, Cons Disc -0.12%, Industrial -0.08%, Cons Staples -0.51%, Utilities -1.0%, Healthcare -0.13%, Materials -1.14%. Megacaps: NVDA -0.77%, AAPL +1.31%, MSFT +3.99%, GOOGL -1.11%, AMZN +1.63%, META +1.54%, TSLA -0.93%. After-hours: mostly negative for tech (NVDA -0.86%, AAPL -0.38%, MSFT -1.24%, GOOGL -0.78%, AMZN -0.8%, META -0.77%, TSLA -1.78%). Some suspect flags. Futures: ES -0.51%, NQ -0.94%, YM -0.4%, VIX +3.2%, A50 -0.04%. So overnight bias negative.

Module 2: 宏觀與資產. Rates: 10Y 5.004%, 5Y 4.848%, 3M 4.247%. Spread 10Y-3M = +75.7bp (positive slope, not inverted). DXY 104.74 (+0.1%). WTI 82.72 (+0.52%). Gold 3781.43 (-0.41%). VIX spot 21.83 (-6.15%) but suspect? VIX futures 21.568 (+3.2%). VHSI not available.

Module 3: 夜期與期指. HSI futures last 22476.6, change -81.4 (-0.36%). HSI cash last 22443.29. Basis 33.31 (suspect). OI 136379. OI change -939 (1 day), +1768 (5 day), +119182 (20 day). Quadrant 5d: 跌市增倉. Derived open_bias implied_gap_pts null (non-pre-open). Box: box_low 22299, box_high 22587. Oscillation_score 2. Reversal_risk_score 2.

Module 4: 南向資金. Latest date 2026-12-08: total net inflow 98.31 billion RMB (sh2hk 71.63, sz2hk 26.69). Streak: 1 day inflow. History shows volatile.

Module 5: 港股今日焦點. Asia indices: Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% (as of 2026-12-08). A-shares: SH -0.12%, SZ -0.94%, ChiNext -1.35%. HK stocks today (2026-12-09) data: HSI -0.49%, HSTECH -0.72% (close 3523.02). Key stocks: Tencent -0.515%, Alibaba 0%, Meituan -0.885%, JD +1.369%, Baidu -0.161%, Xiaomi -1.202%, HSBC -1.163%, etc. Since timing.is_pre_open=false, we must refer to "下一交易日（2026-12-10）" not "今日開盤". The session_state for Asia indices: Nikkei and Kospi "已收盘" as of 2026-12-09 06:30 UTC. Taiwan "已收盘" as of 2026-12-08. So we can cite them as latest closed.

Module 6: CCASS 核心權重持倉變動. Status missing. Note: "CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺". So write "本期 CCASS 未取到（原因：CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺）".

Module 7: 牛熊證街貨分布分析. Status ok. Data date 2026-12-08 (T+1). Bull 47.3%, Bear 52.7%. Bull heavy band 21800-21899 (903.5). Bear heavy band 22700-22799 (614.1). Spot 22443.29. Dist to bull heavy 593.8 pts, bear heavy 306.2 pts. 6-day trend: bull +4.8%, bear +6.4%. Attack bear target 22750 (307 pts away), attack bull target 22150 (293 pts away). Since status ok, we can cite numbers.

Module 8: 期權與大戶持倉. Status ok. IV analysis: HSI ATM IV 17.53% (rank 20.8%), 4w change -0.45%, skew 3.54 (4w change +0.84), IV-RV 0.75. PHS ATM 19.62% (rank 38.3%), 4w change +1.09%, skew 3.29 (+0.41), IV-RV 2.84. MHI ATM 17.53% (rank 20.9%), 4w change -0.45%, skew 4.24 (+1.42), IV-RV 0.75. Participant: long OI 154264 (+18.9%), short OI 151448 (+18.6%), net +723. Both long and short increased => position size expansion, not directional. Quadrant: 跌市增倉. Verdicts: OI changes no edge (|IC|<=0.035). IV/Skew no edge (0 significant). Must cite these.

Module 9: 開盤預測總結. Derived: open_bias implied_gap_pts null (non-pre-open). Box: 22299-22587. Oscillation_score 2, reversal_risk_score 2. Reversal clues list. Southbound inflow streak 1 day. Structure: bear heavy band closer. Retail proxies: crowd 偏多, contrarian 偏空. Need to give bias direction, probability, box range, reversal/oscillation mention, 1-2 key observations.

Now write each module with 1-2 sentence conclusion then key points. Use field references in parentheses.

Let's start.