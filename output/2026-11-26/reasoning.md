The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and adhering to all the formatting and content rules specified in the prompt.

Key constraints:
1.  **Conclusion first** in each module.
2.  **Only use input data**, no fabrication.
3.  **Mark "本期數據暫缺"** if data missing.
4.  **Markdown output**, Traditional Chinese.
5.  **Reference fields in parentheses** (e.g., `southbound.latest.total`).
6.  **Do not repeat tables** injected by the program.
7.  **Specific rules for each module** (e.g., CCASS diff vs static, ADR regular vs after-hours, VIX spot vs futures, etc.).
8.  **Module 11 (Prediction)** must use `derived` data, 5 paths, probabilities sum to 100%, specific terminology rules.
9.  **Timing context**: `timing.is_pre_open=false`, `timing.hk_phase=intraday`, `timing.target_date=2026-11-27`. This means the briefing is written *during* the HK trading day (Nov 26) predicting the *next* trading day (Nov 27) open. The prompt says "盤前簡報" but data shows `is_pre_open: false` and `hk_phase: intraday`. The instruction says: "若 timing.is_pre_open=false ... 全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date，如 11-02 周一）」". I must adhere to this.
10. **US Market Phase**: `timing.us_phase = us_closed`, `ah_status = settled`. US market is closed (Thanksgiving week? Nov 25 was the last trade date). US futures are trading (Nov 26 Asian session).
11. **ADR**: Tencent (TCEHY) and Meituan (MPNGY) are OTC, no after-hours. Use KWEB/FXI for direction.
12. **CCASS**: `ccass_diff.status = same_date`, no moved data. Must state "本期 CCASS 未取到（原因照抄 ccass.note），因此無增減倉差分".
13. **Options**: Must interpret `options_pos.analysis` tables (IV percentile, 4w change, IV-RV, participant OI). Must cite the two verdicts (backtest results).
14. **CBBC Street**: Data available. Use `cbbc_street.history` (old->new) for 6-day trend.
15. **Futures**: `futures.basis_suspect=true`, `futures.oi.roll_suspect` (rollover). Must mention.
16. **Derived**: `reversal_risk_score=3`, `oscillation_score=0`. `open_bias.implied_gap_pts=null` (not pre-open). `box.oscillation_score=0`.
17. **Module 11**: Since `is_pre_open=false`, predict for `target_date` (2026-11-27). Use 5 paths. Probabilities sum to 100%. `reversal_risk_score >= 2` -> highlight reversal probability. `oscillation_score < 2` -> no range-bound path emphasis (but must still list it as a path with low prob).

Let's structure the response module by module.

**Module 1: Overnight US Analysis**
- US Indices: DJI +0.33%, SPX -0.25%, IXIC -0.62% (regular close Nov 25).
- Sectors: Tech (XLK) -0.83% reg, +0.73% AH; Financial (XLF) +0.71% reg, +0.42% AH; Energy (XLE) +0.74% reg, -0.08% AH.
- Megacap: NVDA -3.91% reg, +1.29% AH; AAPL +0.43% reg, -0.12% AH; MSFT -1.25% reg, +0.41% AH; GOOGL -2.13% reg, +0.69% AH; AMZN -3.12% reg, +0.95% AH; META +3.40% reg, +0.41% AH; TSLA -1.18% reg, +0.81% AH.
- US Futures (Nov 26 Asian session): ES +0.77%, NQ +1.17%, YM +0.43%, VIX Fut -2.35%, A50 +0.62%.
- Timing: `us_phase=us_closed`, `ah_status=settled`. US market closed (Thanksgiving holiday week? Nov 25 was Friday? No, Nov 25 2026 is Wednesday. Nov 26 Thursday is Thanksgiving? Wait, 2026-11-26 is Thursday. US Market closed Thanksgiving. `us_phase_note`: "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值". `us_et_now`: "2026-11-25 23:53 ET". So data is from Nov 25 close + settled AH. Futures are trading Nov 26 Asian hours.
- Transmission: US futures up, A50 up, VIX futures down -> positive for Asia open (next trading day Nov 27).

**Module 2: Macro & Assets**
- Yields: 10Y 4.848%, 5Y 4.660%, 3M 4.155%. 10Y-3M = +69.3bp (positive, not inverted). 2Y missing. 5Y-10Y = -18.8bp (inverted).
- DXY: 103.79 (as of Nov 25), flat.
- WTI: 84.43 (+0.9%), Gold: 3622.60 (+1.63%).
- VIX Spot: 28.29 (as of Nov 25, +7.32%). VIX Futures: 24.44 (-2.35%). Note VIX spot suspect? Not marked suspect in data, but `rates_assets.vix` exists. `us_futures.futures.VIX期貨` exists. Prompt says if VIX spot suspect, use futures. Here spot not marked suspect, but futures are the proxy for overnight. I will cite both with dates.

**Module 3: ADR Prem/Disc**
- Tencent (OTC): Reg disc +1.08% (ADR 43.51 vs HK 337.4). No AH.
- Alibaba: Reg disc +4.09%, AH disc +4.62% (widened).
- Meituan (OTC): Reg disc +1.85%. No AH.
- JD: Reg disc +3.08%, AH disc +3.74% (widened).
- Baidu: Reg disc +2.48%, AH disc +3.21% (widened).
- NetEase: Reg disc +3.51%, AH disc +3.50% (flat).
- PDD: No HK ref.
- Common 4 (BABA, JD, BIDU, NTES): Reg avg +3.29%, AH avg +3.77%, delta +0.48pp (derived.adr_common_delta).
- KWEB AH +0.71%, FXI AH +1.25%.
- Conclusion: ADR discount widened in AH for major names, suggesting positive overnight sentiment for HK open next day.

**Module 4: Night Session & Futures**
- HSI Futures (Nov 26 11:59:59): 22,388.29 (+2.12%). HSI Cash (Nov 26 12:52): 22,373.81 (+1.86%).
- Basis: +14.48 pts (futures premium), but `basis_suspect=true` (cash intraday vs futures day close?).
- OI: 107,669 (+95% day-over-day, `roll_suspect` true -> rollover artifact). 5-day OI change +89,581, 20-day +90,911. Percentile 33.3%. Quadrant "跌市增倉" (falling market rising OI).
- Verdict: OI changes no predictive edge (IC <= 0.035).
- Direction: Futures up strongly in day session (Nov 26), premium to cash. Positive for next open.

**Module 5: Southbound**
- Latest (Nov 25): Net Buy 64.34bn RMB (SH 40.1 + SZ 24.24). Turnover 867.11bn.
- History: Nov 24 +62.03, Nov 25 +64.34 -> 2 consecutive days inflow. 5-day sum +187.8bn (derived.flow.south_5d_sum).
- Streak: 2 days inflow (derived.flow.south_streak_days=2, dir=流入).
- Conclusion: Sustained inflow, supportive.

**Module 6: Sector Outlook**
- Tech: US Tech reg -0.83%, AH +0.73%. ADR disc widened (BABA, JD, BIDU, NTES). KWEB/FXI AH up. HK Tech names (700, 9988, 3690, 9618, 9888, 9999, 1810, 1024) all up in HK intraday Nov 26 (data shows `hk_stocks` as of Nov 26 11:59). Positive setup for Nov 27.
- Financials: US Fin +0.71% reg, +0.42% AH. HK Banks (00005, 00939, 01398, 03988) up 0.15%-2.1%. HSBC (00005) flat. Supportive.
- Energy: US Energy +0.74% reg, -0.08% AH. HK CNOOC (00883) +3.88%. Strong.
- Property: Not directly in hk_stocks list but general sentiment.
- Consumption: Meituan (3690) +4.31%, Anta (2020) +2.04%. Strong.

**Module 7: HK Today Focus (Actually Next Trading Day Focus)**
- `timing.is_pre_open=false`, `hk_phase=intraday`. Data `global.asia` shows Nov 25 closes (Nikkei -2.78%, Kospi -6.16%, TWSE -4.80%). `session_state=已收盘`.
- A-share (Nov 26 intraday? `global.a_share` shows last/pct: SH -0.03%, SZ +0.15%, ChiNext +0.06%. `as_of` not explicit but likely Nov 26 intraday).
- HK Intraday (Nov 26): HSI +1.86% (22,373), HSTECH likely up. Turnover 2,299.8亿 (vs 5d avg 2,391.1亿).
- Focus for Nov 27: Follow-through on Nov 26 bounce? US Futures up, A50 up. Southbound inflow. ADR AH discount widened (positive). Reversal risk score 3 (high) -> watch for reversal patterns (high open low walk / low open high walk). But oscillation score 0.

**Module 8: CCASS**
- `ccass_diff.status = same_date`. Note: "兩期快照的 CCASS 數據日均為 2026-11-25（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日".
- Must write: "本期 CCASS 未取到（原因：兩期快照的 CCASS 數據日均為 2026-11-25（披露滞后 T+1，尚未出新數据）），因此無增減倉差分".
- Static data (Nov 25) shows top holders. No change analysis possible.

**Module 9: CBBC Street**
- Date: Nov 25 (T+1 settlement).
- Ratio: Bull 35.8% : Bear 64.2% (Bear heavy).
- Bull Heavy Band: 21800-21899 (690.9). Bear Heavy Band: 22800-22899 (1052.5).
- Spot (Nov 25 close? `structure.spot` 22373.811 - wait, `cbbc_street.date` is 2026-11-25. `structure.spot` in derived is 22373.811 (Nov 26 intraday?). `cbbc_street` data is as of Nov 25 close. HSI close Nov 25 was 21966. `structure.spot` 22373 is Nov 26 intraday. The bands are fixed.
- Distance: Bull heavy 21850 vs Spot 22373 -> -524 pts (support). Bear heavy 22850 vs Spot 22373 -> +476 pts (resistance).
- Attack Targets: Bear attack 22500-22599 (527.1, mid 22550, dist +176 pts). Bull attack 21800-21899 (690.9, mid 21850, dist -524 pts).
- 6-day Trend (Old->New): Bull: 8908 -> 7331 -> 5806 -> 6201 -> 6287 -> 4487 (Down -49.6%). Bear: 7681 -> 6554 -> 6328 -> 6123 -> 7166 -> 8046 (Up +4.8%).
- Conclusion: Bear street goods increasing, bull decreasing. Bear heavy band at 22800-22899 (1052.5) > Bull heavy 21800-21899 (690.9). Resistance at 22550 (attack target) close.

**Module 10: Options & Large OI**
- IV Analysis (HSI): ATM IV 24.88% (Nov 25). Hist Percentile 88.0% (High). Hist Median 19.66%. 4w change +6.8% (Up). RV20 21.24%. IV-RV +3.64% (Premium).
- PHS (Mini HSI): ATM 23.11%, Pct 73.7%, 4w +4.95%, IV-RV +1.87%.
- MHI (Micro HSI): ATM 24.88%, Pct 88.0%, 4w +6.8%, IV-RV +3.64%.
- TCH (Tencent): ATM 45.27%, Pct 97.7% (Very High), 4w +13.92%. No RV.
- ALB (Alibaba): ATM 56.15%, Pct 94.8%, 4w +11.2%. No RV.
- Participant OI (Week Nov 16-20 vs Nov 9-13): Market OI 170,646. Long Total 154,264 (90.4%), Short Total 151,448 (88.75%). Both up ~18.9%/18.6% (Cross-market expansion, "跌市增倉" - spot fell -4.86% Nov 13 to Nov 20). Net Long 2,816 (up from 2,093).
- Top 10 Long moves: P1 +6.33pp, P10 -2.31pp. Short: P1 +4.41pp, P2 -2.44pp.
- Futures OI: 107,669 (Nov 26), +95% (Roll suspect). 1/5/20d changes large due to roll. Percentile 33.3%. Quadrant "跌市增倉".
- Verdicts: 1) Futures OI changes no edge (IC<=0.035). 2) IV/Skew 80 tests, 0 significant (max |IC|=0.52 but CI crosses 0). No edge.
- Constraints: Anonymous, Weekly, HSI Futures only, No per-strike OI.

**Module 11: Opening Prediction Summary (for 2026-11-27)**
- Target Date: 2026-11-27 (Friday).
- `derived.open_bias.implied_gap_pts = null` (not pre-open). `implied_gap_note`: "非盤前窗口...不能當作開盤指向".
- `derived.box`: Box Low 21,760, Box High 22,172 (based on Nov 25 close 21,966 +/- 0.5*411.6). Oscillation Score 0.
- `derived.reversal_risk_score = 3` (High). Clues: 1) ADR common delta +0.48pp (AH wider disc), 2) US Megacap Reg vs AH direction opposite, 3) Basis suspect, 4) Prev day (Nov 25) was High Open Low Walk (+33 gap, -287 close vs open), 5) 6-day Bear street goods up, Bull down, 6) Curve 10Y-3M positive.
- `derived.structure`: Bear attack target 22,550 (+176 pts), Bull attack target 21,850 (-524 pts). Bear heavy 22,850 (+476), Bull heavy 21,850 (-524).
- `derived.flow`: Southbound 2-day inflow, 5d sum +187.8bn.
- `derived.technicals`: HSI 5d -5.7%. MA5 22,364, MA10 23,002. Spot (Nov 26 intraday 22,373) near MA5.
- `derived.ladder`: Resistances: 22,550 (Bear Attack), 22,850 (Bear Heavy), 23,002 (MA10), 23,050 (5d High). Supports: 22,364 (MA5), 22,172 (Box High), 21,916 (5d Low), 21,850 (Bull Attack).
- `derived.retail_proxies`: Crowd "偏多" (South +, Li ETF +), Contrarian "偏空". CBBC "偏空".
- Probabilities (5 paths sum 100%):
    - Reversal Risk High (3), Oscillation Low (0). Trend signals mixed (Futures up, ADR AH disc wider (positive for HK), but Prev day HOLW, Bear street goods rising).
    - Path 1: High Open High Walk (Trend Continuation): Futures up, A50 up, Southbound inflow, ADR AH discount widened (implies HK re-rate up). Prob ~30%.
    - Path 2: High Open Low Walk (Reversal): Prev day HOLW pattern, Reversal score 3, Bear street goods rising (overhead supply), Regular vs AH divergence. Prob ~25%.
    - Path 3: Low Open High Walk (Reversal): Bear heavy band at 22850 far, but Bear attack at 22550 close. If gap down to box low 21760, bear trap? Southbound inflow supports. Prob ~15%.
    - Path 4: Low Open Low Walk (Trend Down): Unlikely given futures up, but if US futures reverse overnight. Prob ~10%.
    - Path 5: Range-bound (Box 21760-22172): Oscillation score 0, Range not shrinking (43.8% > avg), Turnover not shrinking. Low prob. ~20%.
    - Check sum: 30+25+15+10+20 = 100.
    - Reversal Total (Path 2+3) = 40%. Trend (Path 1+4) = 40%. Range = 20%.
- Key Observations List (3-5 items).

Now I will write the response in Traditional Chinese, following the format.