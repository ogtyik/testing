The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (but ADR and sector weight modules are cancelled, so 7 modules), conclusion-first, no fabricated numbers, reference field names in parentheses, traditional Chinese, Markdown, and specific gate conditions.

Let me analyze the gates first:
- gates.ccass_sig = false → Module 6: only write "本期核心權重持倉無顯著變動"
- gates.night_sig = true → Module 3: write normally (night session significant)
- gates.retail_sig = true → retail appendix will be written (but user says not to write retail appendix? Actually the instruction says "gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since retail_sig=true, the appendix might be injected, but the user says "正文唔准復述程式表/圖表已有嘅數字". I'll include the retail summary in Module 9 as per derived.retail_proxies.

Now, timing: timing.is_pre_open = false, timing.target_date = "2026-12-14". So we are post-close on 2026-12-11, predicting for next trading day 2026-12-14. Must not say "今日開盤" but "下一交易日（2026-12-14）開盤".

Let me go through each module.

Module 1: 隔夜美股盤後分析
- US indices: DJI -3.13%, SPX -2.91%, IXIC -3.03% (regular close). After-hours: mostly pre-market prices (window=pre_market). timing.ah_status = "pre_session", timing.us_phase = "us_pre", us_phase_note = "美股盤前時段進行中（05:47 ET）：gb_ 的 f[21..24] 是盤前價". So we must describe as "美股盤前快照" not "盤後". The indices are settled (regular close). The after-hours data shows pre-market prices for sectors and megacaps. Need to summarize: three indices down ~3%, tech sector -4.15%, NVDA -5.46%. Pre-market shows slight bounce for some (NVDA +0.82%, AAPL +0.07%). Futures: ES -0.02%, NQ +0.08%, YM -0.02%, VIX futures -0.62%, A50 +0.26%. Transmission to HK: negative bias but futures mixed.

Module 2: 宏觀與資產
- Rates: 10Y 4.93%, 3M 4.24%, spread +68.9bp (positive slope, not inverted). DXY +0.97% at 105.67. WTI -5.75% at 77.20. Gold +0.2% at 3753. VIX spot 26.23 (suspect, up 26.53% flagged). Use VIX futures -0.62% instead. VHSI not available.

Module 3: 夜期與期指
- Night session: HSI futures last 22285.18, cash close 22227.41, basis +57.77 (futures premium). OI 143,665 (+4,580 1d). Since timing.is_pre_open=false, night session and cash are same day, difference is just basis. No "gap fill" language. Derived.open_bias.implied_gap_pts = null, note says not pre-open window. So just state basis level and structure. OI data available.

Module 4: 南向資金
- Latest (2026-12-11): total net inflow 88.19 billion RMB (sh2hk 64.98 + sz2hk 23.2). Streak: 1 day inflow. 5-day sum +50.71. Trend: recent inflows after outflows.

Module 5: 港股今日焦點
- Asia indices: Nikkei -3.76%, Kospi -5.36%, Taiwan -5.31% (all closed). A-shares: SH -0.65%, SZ -1.03%, ChiNext -0.96%. HK stocks today (2026-12-11) closed: HSI -0.88%, HSTECH +0.31% (close 3560.25 vs prev 3549.1). Key movers: Meituan +6.13%, Kuaishou +1.72%, JD +1.04%; Tech weak: Xiaomi -0.74%, Tencent -0.63%, Alibaba -1.06%. Banks mixed. Since session_state for Asia is "已收盘", we can reference as previous close. For HK, it's today's close (post_close). Focus: Meituan strong, tech heavyweights weak, banks under pressure.

Module 6: CCASS 核心權重持倉變動
- gates.ccass_sig = false → only write "本期核心權重持倉無顯著變動"

Module 7: 牛熊證街貨分布分析
- Status ok, data date 2026-12-10 (T+1). Bull 45.2%, Bear 54.8%. Bull heavy band 21800-21899 (861.6), Bear heavy band 22700-22799 (776.9). Spot 22227.41. Distance to bull heavy: 377.9 pts below; to bear heavy: 522.1 pts above. 6-day trend: bull -5.8%, bear +5.8%. Attack targets: bear band 22700-22799 (523 pts away), bull band 22100-22199 (77 pts away). Since bear heavy is top 3 and closest, upside break triggers bear kill. Bull heavy is closest downside.

Module 8: 期權與大戶持倉
- IV: HSI ATM 16.16% (rank 11.4%, low), 4w change -1.82%, IV-RV +0.13%. PHS ATM 18.52% (rank 23.2%), 4w change -0.01%, IV-RV +2.49%. MHI similar to HSI. Skew: HSI 2.99 (down from 3.54), PHS 2.9, MHI 3.53. Participant: long OI 154,264 (+18.9%), short OI 151,448 (+18.6%), net long +723. Both long and short expanded → position size increase, not directional. Quadrant: 跌市增倉 (price down, OI up). Verdicts: OI changes no edge (|IC|≤0.035), IV/Skew no edge (0 significant). Must cite these.

Module 9: 開盤預測總結
- Derived: open_bias.implied_gap_pts null, but we have futures: NQ +0.08%, ES -0.02%, A50 +0.26%. Beta 0.4-0.6 → slight positive bias. Box: 22085-22369. Reversal risk score 3 (≥2) → reversal probability up. Clues: ADR pre-market vs regular narrowing, NQ vs ADR divergence, previous day low-open-high-walk, 6-day street bearish, rates curve normal. Southbound inflow streak 1 day. Oscillation score 0. Baseline scenario: slight low open? Actually derived.open_bias.implied_gap_pts null, but derived.ext_is_pre_market true? Wait derived.ext_is_pre_market = true? In derived.open_bias.ext_is_pre_market = true. But timing.is_pre_open = false. The note says "非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向". So no gap estimate. Use futures direction: NQ +0.08%, ES -0.02%, A50 +0.26% → mixed but slightly positive. Probability: maybe 55% high open? But reversal risk high. Key observations: 1) Bear street heavy at 22700-22799 (523 pts) – upside break triggers short squeeze. 2) Reversal risk score 3 with multiple clues.

Now write each module with conclusion first, then key points. No tables, just text. Reference field names in parentheses.

Let's draft.