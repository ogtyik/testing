The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting and content rules outlined in the prompt. Let me analyze the data and structure the response according to the 11 modules.

Key constraints:
1. Use Traditional Chinese.
2. Conclusion first in each module, then data support.
3. Reference data fields in parentheses (e.g., `southbound.latest.total`).
4. Do not fabricate numbers; use only provided data.
5. Markdown output with ## N. Module Title headers.
6. Final structured prediction line at the end.
7. Specific terminology rules (CCASS, CBBC, ADR, etc.).
8. Derived data usage for Module 11.

Let me go through each module.

**Timing Context:**
- `timing.hk_phase`: "pre_open" (Hong Kong pre-market)
- `timing.target_date`: "2026-11-05" (Prediction target is today's open)
- `timing.us_phase`: "us_afterhours" (US after-hours in progress)
- `timing.ah_status`: "live" (US after-hours ongoing snapshot)
- `timing.us_et_now`: "2026-11-04 19:31 ET"
- `timing.is_pre_open`: true

**Module 1: Overnight US Market Analysis**
- Indices: DJI +3.03%, SPX +1.58%, IXIC +1.44% (regular close).
- Sectors: Financials (+3.51%), Cons Disc (+4.26%), Healthcare (+3.06%), Staples (+3.36%), Materials (+2.49%) leading. Energy -4.74%, Tech flat (-0.01%), Industrial -1.09% lagging.
- Megacaps: MSFT +6.68%, AMZN +6.12%, AAPL +5.31%, GOOGL +3.18%, META +1.44% up. NVDA -3.17%, TSLA -3.34% down.
- After-hours (live snapshot as of ~19:31 ET): Mostly mixed/slight pullback. NVDA +0.28%, AAPL +0.41%, GOOGL +0.96%, META +0.22%. MSFT -0.36%, AMZN -0.13%, TSLA -0.76%. XLK (Tech) -0.26%, XLF (Fin) -0.11%, XLY (Cons Disc) -0.52%.
- Futures (24h continuous): ES +0.05%, NQ -0.14%, YM +0.14%, VIX Fut +0.65%, A50 +0.56%.
- Transmission: US equity strength overnight, but after-hours/futures show consolidation/mixed signals. A50 up 0.56% supportive for HK open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.894%, 5Y 4.689%, 3M 4.025%. 10Y-3M spread +86.9bp (positive, not inverted). 2Y missing.
- DXY: 101.49 (-0.37%).
- WTI: 87.95 (-0.2%).
- Gold: 4095.95 (+0.56%).
- VIX Spot: 16.61 (suspect, -20.26% single day). VIX Futures: 17.855 (+0.65%). Use futures.

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (OTC): Reg +2.38% prem -> AH +2.42% prem (widened slightly).
- Alibaba: Reg +2.64% prem -> AH +2.99% prem (widened).
- Meituan (OTC): Reg +2.86% prem -> AH +3.59% prem (widened).
- JD: Reg +2.13% prem -> AH +2.10% prem (narrowed slightly).
- Baidu: Reg +3.03% prem -> AH +2.93% prem (narrowed).
- NetEase: Reg +3.97% prem -> AH +4.42% prem (widened).
- PDD: No HK ref, only ADR +2.47% reg, +1.28% AH.
- Common 6 stocks (ex PDD): Reg avg +2.835%, AH avg +3.075%. Delta +0.24pp (derived.adr_common_delta). AH premium widened vs regular.
- KWEB AH +0.25%, FXI AH flat.

**Module 4: Night Futures & Futures**
- HSI Futures (Night): 24,417.46 (+2.11% vs prev close 23,912). Cash HSI (Nov 4 close): 23,919.5.
- Basis: +497.96 pts (Futures premium). `futures.basis_suspect`: false.
- OI: Unavailable.
- Implication: Futures significantly higher than cash close, implying gap up open (~498 pts implied gap per derived).

**Module 5: Southbound Funds**
- Latest (Nov 4): Net outflow -32.77bn RMB (SH -31.63, SZ -1.15). Turnover 975.31bn.
- History: Nov 3 large inflow +234.2bn. Nov 4 reverted to outflow. 5-day sum +87.55bn (derived.flow.south_5d_sum). Streak: 1 day outflow (derived.flow.south_streak_dir).

**Module 6: Sector Outlook**
- Tech/Internet: ADR premiums widened in AH (Tencent, Alibaba, Meituan, NetEase). KWEB AH +0.25%. US Tech XLK AH -0.26%. Mixed. A50 +0.56% supportive.
- Financials: HSBC +1.7%, Banks up. US Financials XLF AH -0.11%. Strong overnight.
- Energy: CNOOC -1.08%. US Energy XLE AH +0.09%. Oil -0.2%.
- Property: Not explicitly in hk_stocks but generally sensitive to rates/sentiment.
- Consumption: Meituan +1.14%, Anta -0.83%. US Cons Disc XLY AH -0.52%.

**Module 7: HK Today Focus / Asia Market**
- Asia indices (Global.asia): All "已收盤" (closed). Nikkei -0.33% (Nov 2), Kospi -3.59% (Nov 3), TWSE -3.59% (Nov 3). Data stale (dropped partial Nov 5).
- A-shares (Nov 4): Strong rally. SH +2.16%, SZ +4.22%, ChiNext +6.4%.
- Focus: A-share strength vs regional weakness. Southbound outflow. HSI futures premium.

**Module 8: CCASS Core Holdings Change**
- Status ok. `ccass_diff.moved` available.
- Tencent (00700): CSDC A00003 -1.11M shares (-0.18%), A00004 +1.04M (+0.22%). HSBC custodian -2.5M.
- Alibaba (9988): CSDC A00003 not in top diff? Wait, diff shows A00004 not listed in diff for 9988? Check data: 9988 diff has HSBC +25.3M, UBS -13.6M, SCB -8.7M, GS -2.7M, BNP +1.9M, Citi -1.5M. CSDC A00003/A00004 not in moved list for 9988 (maybe no change or not top).
- Meituan (3690): Citi +4.0M, HSBC -3.0M, GS -1.2M, CSDC A00004 +0.84M, SCB -0.79M, BOCHK +0.67M.
- HSBC (00005): UBS -4.7M, CSDC A00004 -3.0M, Citi -2.8M, BNP +2.6M, HSBC custodian -2.5M, BOCHK -1.6M.
- CCB (00939): SCB -25.3M, BOCHK -16.8M, UBS -15.7M, CSDC A00004 +8.2M, Citi -8.2M, CSDC A00003 -3.2M.
- ICBC (01398): BOCHK -20.5M, CSDC A00004 -17.7M, UBS -17.0M, HSBC custodian +16.3M, SCB -16.0M, Citi +14.8M.
- China Mobile (00941): CSDC A00004 +2.1M, HSBC custodian +1.6M, CSDC A00003 +1.4M, UBS -1.1M, Citi -0.6M, BOCHK -0.35M.
- Ping An (02318): HSBC custodian -14.6M, SCB +5.5M, MS +5.1M, Citi -4.4M, CSDC A00003 +3.9M, CSDC A00004 +3.1M.

**Module 9: CBBC Street Distribution**
- Date: Nov 4.
- Ratio: Bull 49.6% : Bear 50.4% (Slight bear bias).
- Bull Heavy Band: 22800-22899 (965.6k units). Dist to spot (23919.5): 1070 pts below.
- Bear Heavy Band: 24000-24099 (817.3k units). Dist to spot: 130 pts above.
- 6-day Trend (Old->New): Bull: 7819 -> 8656 (+10.7%, overall up but not strict). Bear: 8711 -> 8807 (+1.1%, overall up but not strict).
- Total OI (sum bands): Bull 5879.6, Bear 4245.8 (Note: different calc method than ratio).

**Module 10: Key Support/Resistance**
- Derived Ladder:
  - Resistances: 23919.5 (Recent High/Spot), 24049.5 (Bear Heavy Band), 24091 (Box High).
  - Supports: 23748 (Box Low), 23418 (MA5), 23247 (MA10), 22928 (Recent Low).

**Module 11: Opening Prediction Summary**
- Target Date: 2026-11-05.
- Derived Inputs:
  - `open_bias.implied_gap_pts`: 498 (Gap Up).
  - `box.oscillation_score`: 0.
  - `reversal_risk_score`: 3 (High).
  - `reversal_clues`: ADR premium widened (common delta +0.24pp), US Reg vs AH same direction (continuity), NQ Fut -0.14% vs ADR AH prem +3.08% (divergence), Prev day was Low Open High Walk (reversal pattern repeated), Spot near Bear Heavy Band (130 pts), Curve not inverted.
  - `structure`: Spot 23919.5. Bear Heavy 24000-24099 (130 pts away). Bull Heavy far below.
  - `flow`: Southbound 1 day outflow.
  - `box`: Box 23748 - 24091. Implied gap 498 > Box High (24091). Gap up likely above box.
  - `ladder`: Resistances at 23919, 24049, 24091. Supports at 23748, 23418, 23247.
  - `retail_proxies`: Crowd "偏空" (Bearish), Contrarian "偏多" (Bullish).
  - `technicals`: Spot vs MA5 +2.14%. 5d change +3.57%.

Prediction Logic:
- Gap Up ~498 pts -> Open ~24418 (Futures last). This is above Box High (24091) and Bear Heavy Band (24099).
- Direction: High Open (高開).
- Intraday: Reversal risk high (score 3). Clues: Prev day Low Open High Walk (reversal), Spot near Bear Heavy (break triggers short covering), ADR premium widened (supportive), but NQ futures down vs ADR up (divergence), Southbound outflow.
- High Open High Walk (Trend continuation): Requires momentum through Bear Heavy band, southbound reversal, A50 strength.
- High Open Low Walk (Reversal): Gap up into Bear Heavy band (24000-24099), profit taking, southbound outflow continues, NQ weakness drags.
- Given Reversal Risk Score 3 and proximity to Bear Heavy, High Open Low Walk (Reversal) probability elevated.
- Low Open scenarios unlikely given futures premium.
- Oscillation Score 0 -> Low probability for Range-bound.

Path Probs Estimation:
- High Open High Walk: 25% (Momentum breaks bear band)
- High Open Low Walk: 40% (Reversal at resistance/bear band)
- Low Open High Walk: 5% (Unlikely)
- Low Open Low Walk: 5% (Unlikely)
- Range-bound: 25% (Consolidation below bear band)
- Sum ~100%.
- Reversal Prob = High Open Low Walk + Low Open High Walk = 45%.
- Osc Prob = 25%.
- Direction: 高開.
- Gap Range: Futures 24417 vs Cash 23919 = +498. Derived implied_gap_pts 498. Range +450 to +550.
- Intraday: 高開低走 (High Open Low Walk) as base case due to reversal clues.
- Base Low/High: Derived base_low 22850, base_high 23100? Wait, derived has `base_low`/`base_high` in prediction_review? No, derived has `box.box_low` 23748, `box.box_high` 24091. The prediction template asks for `base_low`/`base_high` (full day range). Derived doesn't explicitly give `base_low`/`base_high` in the main object, but `prediction_review` stats show previous predictions had them. I need to estimate or use `derived.box` logic? The prompt says: "base_low/base_high 必须注明推导（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". Derived has `box.avg_range_5d_pts`: 343.3. VIX Fut 17.85. Spot 23919.5. Est range ~343 * (17.85/20?) ~300 pts. So base_low ~23600, base_high ~24200. But futures imply open 24418. So high likely higher. I will use derived `box` for box, and estimate full day range based on 5d avg range 343 pts around open? Or around prev close? Usually around prev close. Prev close 23919. +/- 343 -> 23576 - 24262. But gap up changes center. I'll set base_low 23600, base_high 24300 approx. Wait, the structured prediction line requires `base_low` and `base_high`. I must provide numbers. I'll calculate: Prev Close 23919.5. 5d Avg Range 343.3. Implied Open 24417. High likely Open + 0.5*Range ~ 24417 + 170 = 24587. Low likely Open - 0.5*Range ~ 24417 - 170 = 24247? But support at 23748 (Box Low). If reversal, could test Box Low. So Base Low 23700, Base High 24500. Let's check derived `ladder` resistances up to 24091. Futures 24417 is above all. So high could be 24417 + intraday range. Let's set `base_low=23700`, `base_high=24500`.
- `prob`: Base case probability (High Open Low Walk) = 0.40.
- `key_signal`: `night_futures` (since is_pre_open=true).

Now I will write the report.