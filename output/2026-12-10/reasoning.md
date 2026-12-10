The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (but ADR and sector weight modules are cancelled), conclusion-first, no fabricated numbers, reference field names in parentheses, traditional Chinese, markdown output.

Key gates:
- ccass_sig=false → Module 6 only one line "本期核心權重持倉無顯著變動"
- night_sig=true → Module 3 writes normally
- retail_sig=true → retail appendix included (but user says not to write retail appendix? Actually gates.retail_sig=true means program will inject, but user says "唔寫散戶反指附錄（程式都唔會注入）" when false. Since it's true, I should include? Wait, the instruction says: "gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since it's true, the program DID inject (there is prediction_review). But the user also says "正文唔准復述程式表/圖表已有嘅數字". The prediction_review is in the data. However, the module list only has 9 modules, and the retail appendix is separate. The instruction says "最後給出「今日重點觀察清單」（3-5 條）". The retail appendix is not a module. I think I should not write a separate retail appendix unless it's part of module 9? Actually the prediction_review is in the data, but the modules are fixed. The user says "散戶反指附錄同理：只寫統計總結（反指勝率＋當前擁擠方向），唔好羅列逐日記錄。" This suggests to include a summary in module 9 or as a separate appendix? The module 9 description says "散戶反指附錄同理：只寫統計總結...". So I should include a brief summary in module 9 or after? The instruction says "本模組到這裡結束：不要輸出任何 `【預測】direction=…` 之類...". So module 9 ends there. The retail appendix might be separate. But the user says "正文唔准復述程式表/圖表已有嘅數字". The prediction_review is a table. I'll include a brief summary in module 9 as part of "1–2 條最關鍵觀察" or as a separate line? Actually the module 9 says "1–2 條最關鍵觀察。散戶反指附錄同理：只寫統計總結...". So I'll include a sentence about retail contrarian stats in module 9.

Now, timing: collected at 2026-12-10 12:46 UTC, hk_phase=post_close, is_pre_open=false, target_date=2026-12-11. So we are writing for next trading day (2026-12-11) open. Must not say "今日開盤" but "下一交易日（2026-12-11）開盤".

US market: us_phase=us_pre (pre-market), ah_status=pre_session (not yet into after-hours). The us_afterhours rows show window=pre_market. So we must refer to "美股盤前" not "盤後". The indices are from regular close (Dec 9). The futures are as of 20:43 (HK time) which is 07:43 ET (pre-market). So we use futures for direction.

Let's go module by module.

## 1. 隔夜美股盤後分析
But note: ah_status=pre_session, us_phase=us_pre. The data shows indices regular_close for Dec 9. The after-hours are actually pre-market for Dec 10. The timing.note says "採集時今日已收市：預測與回填對應下一交易日開盤". The us_afterhours.note says "本期有 23 條時間戳落在 ET 04:00–09:30，屬**美股盤前**報價而非盤後，引用時必須寫「盤前」，不可當隔夜盤後". So we must describe US regular session (Dec 9) and then pre-market (Dec 10) moves.

Total judgment: US indices mixed on Dec 9 (DJI -0.01%, SPX +0.01%, IXIC +0.16%). Pre-market (Dec 10) futures down (ES -0.63%, NQ -0.93%, YM -0.79%). Megacaps mostly down in regular, mixed in pre-market. Key points: 1) Nasdaq outperformed; 2) Pre-market futures signal lower open; 3) Tech sector (XLK) down in pre-market.

## 2. 宏觀與資產
Rates: 10Y 4.937%, 3M 4.243%, spread +69.4bp (positive slope, not inverted). DXY 104.65 (-0.09%), WTI 82.44 (+0.52%), Gold 3801 (-0.02%), VIX 20.73 (-5.04%). VIX spot suspect? It's from yfinance_batch, not suspect. But VIX futures 20.719 (+0.82%). Summary: rates curve normal, USD stable, oil up, gold flat, vol down.

## 3. 夜期與期指
Night session: HSI futures last 22447.62, cash 22424.43, basis +23.19 (futures premium). Futures up 0.21% in night session (but note: futures data is as of 20:43 HK time, which is during HK post-close? Actually futures trade in night session. The data shows futures last 22447.62, prev 22400, change +47.62 (+0.21%). Cash close 22424.43. Basis 23.19. OI missing. Since timing.is_pre_open=false (post_close), we must not write "回補基差/低開壓力". Just state level and structure. Derived.open_bias.implied_gap_pts is null, note says not pre-open window. So no gap estimate. Only mention NQ/ES down ~0.9%/0.6%, beta 0.4-0.6 for direction reference.

## 4. 南向資金
Latest (2026-12-10): total net outflow -76.36亿 (southbound.latest.total). Shenzhen -53.05, Shanghai -23.31. Previous day (Dec 9) net inflow +36.91. So trend reversed to outflow. 1-day streak outflow. Chart shows 20-day MA? Not needed. Just summary.

## 5. 港股今日焦點
Asia indices: Nikkei +0.77%, Kospi +1.71%, Taiwan +0.64% (all closed). A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52%. HK stocks today (Dec 10) closed: HSI -0.08%, HSTECH +0.74% (from hsi_history last two entries). Key focus: Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, but Xiaomi -1.54%, AIA -3.57%, HKEX -1.30%. Southbound outflow. Derived: last day path "低開高走". So today's focus: whether follow-through after low open high close.

## 6. CCASS 核心權重持倉變動
ccass_sig=false → only one line: "本期核心權重持倉無顯著變動"

## 7. 牛熊證街貨分布分析
Status ok, data date 2026-12-10. Bull 44.9%, Bear 55.1%. Bull heavy band 21800-21899 (798.2), bear heavy 22700-22799 (735.9). Spot 22424.43. Distance to bear heavy 325 pts, bull heavy 575 pts. 6-day trend: both decreasing (bull -18%, bear -6.7%). Attack targets: bear band 22750 (325 pts away) - if break up, kill bears; bull band 22150 (274 pts down) - if fall, kill bulls. Since bear heavy closer, upside risk. Note: bands beyond 1000 pts not key.

## 8. 期權與大戶持倉
Options: HSI ATM IV 16.159 (rank 11.4%, low), 4w change -1.82, skew 2.99 (put IV > call), IV-RV -0.34 (IV slightly below realized). PHS similar. MHI similar. TCH ATM 28.34 (rank 46.4%), skew 0.19. ALB ATM 38.82 (rank 47.5%), skew 0.12. Participant: long and short OI both increased ~18.9% and 18.6% over week (Nov 13 to Nov 20), net long increased 723 contracts. Quadrant: "跌市增倉" (falling market with increasing OI). Verdicts: OI changes no predictive edge (|IC|<=0.035), IV/Skew no edge (0 significant). Must cite these. Hard limits: anonymous, weekly, only HSI futures. No per-strike OI. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.

## 9. 開盤預測總結
Derived: open_bias.implied_gap_pts null (not pre-open). But we have futures down, ADR discount, etc. Box: 22284-22565. Reversal risk score 1 (low). Oscillation score 1. Clues: ADR pre-market vs regular similar, previous day low-open high-close, volatility contraction, rates curve normal. Southbound outflow 1 day. Retail contrarian: 72.7% win rate, currently crowd bearish (contrarian bullish). Key observations: 1) US pre-market futures down ~0.9% NQ, implying lower open; 2) Bear certs heavy at 22700-22799 (325 pts away) could be magnet if gap up; 3) Retail contrarian signals bullish bias (crowd bearish). Probability: base scenario? Derived.open_bias has no implied gap. But we can say "低開機率較高" based on futures. However, must not invent probability numbers. Use derived.box for range. Reversal risk score 1 (<2) so no reversal probability increase. Oscillation score 1 (<2) no oscillation probability increase. Provide 1-2 key observations.

Now write in markdown with ## N. 模块名 headings.

Let's craft each module concisely.