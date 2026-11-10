The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate numbers, only interpret given data. I need to pay attention to the timing fields: timing.us_phase is "us_regular" (US market in session), timing.is_pre_open is false, timing.target_date is "2026-11-10". The briefing is for the next trading day (2026-11-10) because collection happened after HK close (post_close). The derived data provides open_bias, structure, flow, technicals, reversal_risk_score, reversal_clues, box, ladder, etc. I must use these for module 11 prediction.

I need to write each module with a level-2 heading "## N. Module Name". The program will inject tables under each heading, so I must not create tables myself. I must reference data fields by their names in parentheses.

Let's go through each module.

Module 1: Overnight US Market Analysis.
- US indices: DJI +1.04%, SPX +0.86%, IXIC +0.96% (regular_close). But note: us_phase is "us_regular", meaning US market is currently in session (09:33 ET). The "regular_close" fields are actually intraday latest prices. The session_end_et shows "Nov 9 09:32AM EST". So it's early in the US trading day. The data shows indices up around 1% at 09:32 ET. The sectors: Tech +0.61%, Financial +0.79%, Energy -0.97%, Consumer Discretionary +2.31%, Industrial +1.55%, etc.
- Megacaps: NVDA -7.32% (big drop), AAPL +1.69%, MSFT +2.69%, GOOGL +3.23%, AMZN +5.05%, META +4.32%, TSLA +1.43%.
- After-hours data: us_afterhours.rows shows after_hours data for some stocks but as_of_et is "2026-11-06 18:55:00-05:00" (stale, from Nov 6). The window_mix is unknown. The note says "盤後價取自新浪 gb_ f[21..24]...指數無盤後報價 → 指數層面用 hf_ES/hf_NQ/hf_YM 期指". Since us_phase is us_regular, the after-hours session hasn't started (ah_status: pre_session). So we should rely on futures for direction.
- Futures: ES +0.87%, NQ +1.09%, YM +1.10%, VIX futures -6.12%, A50 +0.27%.
- VIX spot is 25.64 (as_of 2026-11-06, suspect? dropped_partial 2026-11-09). VIX futures 22.239.
- Transmission to Asia: US market up in early trade, futures up, A50 up slightly. Positive for Asia open.

Module 2: Macro & Assets.
- Yields: 10Y 4.859%, 5Y 4.648%, 3M 4.0%. Spread 10Y-3M = +85.9bp (positive, not inverted). 2Y missing.
- DXY: 102.30 (as_of 2026-11-06), +0.74%.
- WTI: 86.955, -4.27%.
- Gold: 4133.49, +1.44%.
- VIX: spot 25.64 (as_of 2026-11-06, note dropped partial for 2026-11-09), futures 22.239 (-6.12%). Since VIX spot is suspect (dropped partial), we should reference VIX futures.

Module 3: ADR Pre-market Discount/Premium.
- ADR rows: Tencent (OTC, no AH), Alibaba (regular discount -0.08%, AH discount 2.39%), Meituan (OTC, regular premium 8.05%), JD (regular discount -0.46%), Baidu (regular discount -0.01%), NetEase (regular premium 0.04%), PDD (no HK ref).
- Compare regular vs AH: Only Alibaba has both. Regular -0.08% vs AH +2.39% (discount_pct_ah 2.39). That's a widening of premium (or reduction of discount) by 2.47pp (derived.adr_common_delta 2.47). Tencent and Meituan OTC no AH.
- Overall ADR discount mean regular 1.32% (but includes Meituan's 8.05% premium). Derived says adr_discount_mean_common (same coverage) -0.08% vs AH 2.39% for 1 stock (Alibaba). So AH shows premium vs regular slight discount.
- KWEB AH +0.16%, FXI AH missing.

Module 4: Night Futures & Futures.
- HSI futures last 24462.5, HSI cash 24448.95, basis +13.55 (futures premium). Futures as_of 2026-11-09 22:31:02, cash as_of 2026-11-09. Since is_pre_open false, this basis is just current basis, not indicative of next day open gap. OI missing.

Module 5: Southbound Funds.
- Latest (2026-11-09): total net inflow +18.56 billion RMB (sh2hk +10.49, sz2hk +8.07). History shows volatile flows: big outflow -213.26 on Nov 5, then +24.15 on Nov 6, now +18.56. Two consecutive days inflow (Nov 6, Nov 9). Streak 2 days inflow.

Module 6: Sector Outlook.
- Tech: US tech up but NVDA down heavily. ADR: Tencent flat, Alibaba AH premium, Meituan big premium (but OTC), JD discount, Baidu flat, NetEase premium. HK tech stocks: Tencent -0.33%, Alibaba -0.29%, Meituan -6.53%, JD -0.88%, Baidu +0.38%, NetEase +1.20%, Xiaomi -0.92%, Kuaishou -0.35%.
- Financials: US financials +0.79%. HK banks: HSBC -0.15%, CCB +0.57%, ICBC +0.44%, BoC +2.12%, Ping An -0.56%.
- Energy: US energy -0.97%. HK: CNOOC -0.51%.
- Property: Not directly in data but can infer from HK stocks.
- Consumption: US consumer discretionary +2.31%. HK: Anta -0.75%, Li Ning not listed.

Module 7: HK Today Focus.
- Asia indices: Nikkei +2.33% (closed), Kospi -0.81% (closed), Taiwan +4.94% (closed). All as_of 2026-11-09 UTC, session_state closed.
- A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27%.
- Since HK is post_close, today's focus is for next trading day (2026-11-10). Key focus: US market momentum, ADR premium, southbound inflow, tech earnings (NVDA drop), China stimulus expectations.

Module 8: CCASS.
- Status missing, no diff. Write "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

Module 9: CBBC Street Distribution.
- Data available: bull/bear ratio 53.5%:46.5% (bullish). Bull heavy band 23500-23599 (735.7), bear heavy band 24900-24999 (874.7). History (old->new): bull increasing overall (+10.6%), bear decreasing (-20.6%). Attack bear: 24900-24999 (874.7) dist +501 pts. Attack bull: 23900-23999 (688.0) dist -499 pts. Bull total OI 2610.6 < bear total 3691.7. But single band bull heavy 735.7 < bear heavy 874.7. Six-day trend: bull up, bear down.

Module 10: Key Support/Resistance.
- Derived ladder: resistances: box high 24652 (203 pts), 5d high 24871.92 (423 pts), bear heavy band mid 24949.5 (500.5 pts), bear attack target 24950 (501 pts). Supports: box low 24245 (-204 pts), MA5 24234.65 (-214.3 pts), bull attack target 23950 (-499 pts), MA10 23695.58 (-753.4 pts). Spot 24448.95.

Module 11: Opening Prediction Summary.
- Target date: 2026-11-10 (Monday). Derived open_bias: us_megacap_close_pct_mean 1.584%, es_pct 0.87%, nq_pct 1.09%, a50_pct 0.27%, vix_fut_pct -6.12%, adr_discount_mean 1.32%, adr_discount_ah_mean 2.39% (only 1 stock), kweb_ah_pct 0.16%. Open votes: up 5, down 0, balance 5. Oscillation_score 2. Reversal_risk_score 3. Reversal clues list.
- Box: box_low 24245, box_high 24652. Oscillation clues: range shrinking, turnover shrinking.
- Structure: bull heavy band 23500-23599 (dist -899.5), bear heavy band 24900-24999 (dist +500.5). Bull 6d trend up, bear down.
- Flow: south 5d sum +30.88, streak 2 days inflow.
- Technicals: HSI 5d change +4.51%, spot vs MA5 +0.88%.
- Retail proxies: crowd 偏多, contrarian 偏空.
- Rates curve: 10Y-3M +85.9bp positive.
- Need to produce five paths with probabilities summing to ~1.0.
- Derived.implied_gap_pts null, note says not pre-open window, so gap_range must be derived from other factors? The prediction_review shows a placeholder prediction with gap_range -120~-40, but that's from previous run? Actually the prediction_review is empty. The derived does not give implied_gap_pts. However, the instruction says "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". I need to estimate gap_range based on futures and ADR. Since is_pre_open false, the note says "期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向". But for next day open, we can look at US futures now (ES +0.87%, NQ +1.09%) and A50 +0.27%. Historically HSI beta to NQ ~0.4-0.6. NQ +1.09% => HSI ~+0.5% => ~122 points. But also ADR premium suggests positive. However, the derived.open_bias.implied_gap_pts is null. The prediction_review shows a previous prediction (maybe from earlier run) with gap_range -120~-40. But that seems contradictory to positive futures. Wait, the prediction_review is for 2026-11-10 target date? It says "目前尚無可回填的歷史預測". The markdown shows a table with signal date 2026-11-09 target 2026-11-10. That's the current prediction? Actually the prediction_review includes a markdown with a table that seems to be the current prediction? It shows "散户方向（票源） 偏多（2 票同向）" and "反向操作方向 偏空". But the prediction_review is separate from the derived prediction. The derived does not have a prediction object. The instruction says "本模組最後必須單獨一行輸出結構化預測". I must produce the prediction line based on my analysis.

Given the data: US market up, futures up, A50 up, southbound inflow, ADR premium widening (Alibaba), but NVDA crash, VIX futures down (risk-off), oscillation score 2 (range-bound), reversal risk 3 (high open low walk risk). The previous day (Nov 9) was high open low walk (gap +144, close -177 vs open). Reversal clues include "上一交易日（2026-11-09）本身即為「高開低走」→ 反轉形態剛在盤中演練過，今日重復同一形态的概率上升". Also "恒指上一交易日收在當日區間下沿（位置 0.09）但夜期升水 +14 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升". Since futures are up, likely high open. But high open low walk risk high. Also oscillation score 2 suggests range-bound.

I need to assign probabilities to five paths:
1. 高開高走
2. 高開低走
3. 低開高走
4. 低開低走
5. 區間震盪

Given open_votes up 5 down 0, bias to high open. But reversal risk high. Oscillation score 2. I'd say:
- 高開低走: 30% (high open but fade)
- 區間震盪: 25% (range bound)
- 高開高走: 20% (momentum continues)
- 低開高走: 15% (unlikely but possible if futures reverse)
- 低開低走: 10%

Sum = 100%. reversal_prob = 高開低走 + 低開高走 = 40%. osc_prob = 25%. base_low/base_high from derived? derived.box.box_low 24245, box_high 24652. But base_low/base_high are full day range? The instruction says base_low/base_high are predicted full day range. derived has box_low/box_high for opening box. The ladder has resistances/supports. I'll use derived.box.box_low/box_high for oscillation range, but for base_low/base_high maybe use recent range? The derived doesn't have base_low/base_high. The prediction_review shows base_low=22850, base_high=23100 but that seems old. I need to compute? The instruction says "base_low/base_high 必须注明推导（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". I can compute: 5d avg range 407 pts (derived.box.avg_range_5d_pts). VIX futures 22.24, spot 25.64. Maybe use 407 * (VIX/20)? Not sure. I'll approximate: recent close 24449, 5d avg range 407, so base_low ~24449 - 407/2 = 24245, base_high ~24449 + 407/2 = 24652. That matches box_low/box_high. But box is opening box ±0.5*avg_range. Actually box_low = ref_close - 0.5*avg_range = 24449 - 203.5 = 24245. box_high = 24449 + 203.5 = 24652. So base_low/base_high could be wider: maybe ±1*avg_range? 24449 ± 407 = 24042 to 24856. But the instruction says base_low/base_high is predicted full day range. I'll use 24050-24850 approx. But the prediction line requires base_low and base_high. I'll set base_low=24050, base_high=24850. However, the derived.ladder shows resistances up to 24950, supports down to 23695. I'll set base_low=24000, base_high=24900.

gap_range: Since not pre-open, but we can estimate from futures. NQ +1.09%, beta 0.5 => +0.55% => +134 points. But ADR premium suggests more. However, the previous day high open low walk with gap +144. Might see similar gap. I'll set gap_range=+80~+150 (high open). But the prediction_review example had negative gap_range. That was for a different date. I'll go with positive gap.

key_signal: allowed signals: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since not pre-open, night_futures not allowed. I'll use nq_futures.

Now produce the structured prediction line.

Let's write each module.

Note: Must use Traditional Chinese. Use field references in parentheses.

Module 1: Need to mention US market in session (us_regular). Indices up ~1% at 09:32 ET. Sectors: consumer discretionary leading, energy lagging. Megacaps: NVDA -7.32% (big drop), others up. After-hours data stale (from Nov 6). Futures: ES +0.87%, NQ +1.09%, YM +1.10%, VIX futures -6.12%, A50 +0.27%. Transmission: positive for Asia.

Module 2: Yields: 10Y 4.859%, 5Y 4.648%, 3M 4.0%, spread 10Y-3M +85.9bp (positive). DXY 102.30 (+0.74%). WTI -4.27% to 86.96. Gold +1.44% to 4133.49. VIX spot 25.64 (as_of Nov 6, suspect), VIX futures 22.24 (-6.12%). Risk appetite improving.

Module 3: ADR: Tencent (OTC) regular premium 0.38%. Alibaba regular discount -0.08%, AH premium 2.39% (discount_pct_ah 2.39). Meituan (OTC) regular premium 8.05%. JD regular discount -0.46%. Baidu regular discount -0.01%. NetEase regular premium 0.04%. PDD no HK ref. Comparison: only Alibaba has both regular and AH; AH shows premium widening by 2.47pp (derived.adr_common_delta). KWEB AH +0.16%. Overall ADR discount mean regular 1.32% (incl Meituan), AH mean 2.39% (only Alibaba). Suggests positive bias for HK open.

Module 4: HSI futures 24462.5, cash 24448.95, basis +13.55 (futures premium). OI missing. Since is_pre_open false, basis is current not predictive.

Module 5: Southbound latest Nov 9: net inflow +18.56bn RMB (sh +10.49, sz +8.07). Two consecutive days inflow (Nov 6 +24.15, Nov 9 +18.56). 5d sum +30.88bn. Trend: inflow continuing.

Module 6: Sector outlook: Tech: US tech mixed (NVDA down, others up). ADR premium for Alibaba, Meituan. HK tech: Meituan -6.53% (big drop), Tencent -0.33%, Alibaba -0.29%, NetEase +1.20%. Financials: US fin +0.79%, HK banks mixed (BoC +2.12%, others flat). Energy: US -0.97%, CNOOC -0.51%. Consumption: US disc +2.31%, HK Anta -0.75%. Property: not in data.

Module 7: Asia indices: Nikkei +2.33%, Kospi -0.81%, Taiwan +4.94% (all closed). A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27%. Focus for next trading day: US momentum, NVDA earnings impact, southbound inflow, China policy expectations.

Module 8: CCASS missing, no diff.

Module 9: CBBC: bull/bear 53.5%/46.5%. Bull heavy 23500-23599 (735.7), bear heavy 24900-24999 (874.7). 6-day trend: bull +10.6%, bear -20.6%. Attack bear 24900-24999 (dist +501), attack bull 23900-23999 (dist -499). Total OI bear > bull. Single band bear heavy > bull heavy.

Module 10: Support/Resistance: per ladder. Resistances: 24652 (box high), 24872 (5d high), 24950 (bear heavy/attack). Supports: 24245 (box low), 24235 (MA5), 23950 (bull attack), 23696 (MA10).

Module 11: Prediction for 2026-11-10. Five paths with probabilities. Use derived data. Provide structured prediction line.

Now write the briefing.