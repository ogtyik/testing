The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, referencing fields correctly, and outputting in Traditional Chinese with Markdown.

Key constraints:
1. Conclusion first in each module.
2. Only use input data, no fabrication.
3. Mark missing data as "本期數據暫缺".
4. Use Markdown, professional tone.
5. Final "今日重點觀察清單" (3-5 items).
6. Do not reproduce tables, reference numbers with field names in parentheses.
7. Module 11 must have a specific structured prediction line at the end.

Let's analyze the data first.

**Timing Context:**
- `timing.collected_utc`: "2026-10-30 14:43 UTC" (22:43 HKT)
- `timing.hk_phase`: "post_close" (HK market closed)
- `timing.us_phase`: "us_regular" (US market **in session** at 10:43 ET)
- `timing.us_phase_note`: "美股**正在盤中**（10:43 ET）：本表「常規盤收盤」實為盤中最新價..."
- `timing.ah_status`: "pre_session" (US after-hours not started yet)
- `timing.target_date`: "2026-11-02" (Next trading day is Nov 2, likely Monday)
- `timing.is_pre_open`: false (Collection happened after HK close)

**Module 1: Overnight US Market Analysis**
- US Indices (DJI, SPX, IXIC) show "regular_close" but `timing.us_phase` is `us_regular`, meaning these are **intraday latest prices**, not final closes. The session_end_et is "Oct 30 10:42AM EDT".
- Sectors: Tech (XLK) -3.76%, Energy (XLE) +1.41%, Staples (XLP) +1.22%, Healthcare (XLV) +0.74%.
- Megacaps: NVDA -2.92%, AAPL -0.22%, MSFT -1.14%, GOOGL -1.09%, AMZN -1.80%, META -0.23%, TSLA -0.43%.
- US Futures (ES, NQ, YM, VIX, A50): ES -1.33%, NQ -2.63%, YM -0.58%, VIX Fut +8.42%, A50 +0.17%. These are 24h continuous.
- US After-hours: `ah_status` is `pre_session`, so no after-hours data yet. `us_afterhours.rows` show `after_hours` data but `as_of_et` is "2026-10-29 19:55:00-04:00" (previous day's after-hours). `window_mix` is "unknown". Since US is in regular session, after-hours hasn't started.
- Transmission to Asia: US futures down (ES, NQ), VIX up, A50 slightly up.

**Module 2: Macro & Assets**
- Yields: 10Y 4.989%, 5Y 4.801%, 3M 3.998%. 2Y missing. Date 2026-10-30.
- Commodities: WTI 104.305 (+2.26%), Gold 3920.556 (-2.75%). Date 2026-10-30.
- VIX: 17.20 (+1.71%), as_of 2026-10-29 (previous close).
- DXY: 102.04 (-0.15%), as_of 2026-10-29 (previous close).
- VHSI: Not available (write "暫缺").

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (0700/TCEHY): Regular discount +0.01% (implied 383.63 vs hk_ref 383.6). OTC, no AH.
- Alibaba (9988/BABA): Regular discount -0.03% (implied 97.02 vs hk_ref 97.05). AH discount -1.08% (implied 96.0 vs hk_ref 97.05, as_of 2026-10-29 19:55 ET).
- Meituan (3690/MPNGY): Regular discount -0.02% (implied 71.59 vs hk_ref 71.6). OTC, no AH.
- JD (9618/JD): Regular premium +0.49% (implied 100.89 vs hk_ref 100.4). No AH data.
- Baidu (9888/BIDU): Regular premium +0.16% (implied 75.82 vs hk_ref 75.7). No AH data.
- NetEase (9999/NTES): Regular premium +0.96% (implied 178.4 vs hk_ref 176.7). No AH data.
- PDD: No HK ref.
- USDHKD: 7.8451.
- Mean regular discount: 0.262% (derived.open_bias.adr_discount_mean). Mean AH discount: -1.08% (derived.open_bias.adr_discount_ah_mean, only 1 coverage BABA).

**Module 4: Night Futures & Futures**
- HSI Futures (Oct 30 22:42): 23400.11, +0.48% (change +112.11). Prev 23288.
- HSI Cash (Oct 30 16:08): 23294.42, +1.46%.
- Basis: +105.69 (Futures premium). Not suspect.
- OI: Missing.
- Direction: Futures higher than cash close, premium widened.

**Module 5: Southbound Funds**
- Latest (2026-10-30): Total net outflow -35.6bn RMB (SH -22.61, SZ -12.98). Turnover 741.91bn.
- History: 10 consecutive days of net outflow (streak 10 days, capped). 5-day sum -110.36bn (derived.flow.south_5d_sum).
- Trend: Persistent outflow.

**Module 6: Sector Outlook**
- Tech: US Tech down heavily (-3.76%), NVDA -2.92%. ADR regular discounts small/positive (Tencent +0.01%, BABA -0.03%, Meituan -0.02%, JD +0.49%, BIDU +0.16%, NTES +0.96%). HK Tech stocks today (Oct 30) closed up (Tencent +1.59%, BABA +0.99%, Meituan +3.47%, JD +1.88%, NTES +2.49%, Xiaomi +3.12%). HSTECH closed +0.29% (3754.9 vs 3744.14).
- Financials: US Financials -0.47%. HK Banks up (HSBC +0.15%, CCB +1.28%, ICBC +1.48%, BoC +0.16%). Ping An +0.24%.
- Energy: US Energy +1.41%, WTI +2.26%. HK CNOOC +2.92%.
- Property: No specific HK property data in hk_stocks, but general sentiment.
- Consumption: US Staples +1.22%, Discretionary -0.61%. HK Anta +4.06%, Kuaishou +1.14%.

**Module 7: HK Today Focus (Global Asia & A-share)**
- Asia indices (session_state "已收盘" - Oct 30): Nikkei -2.12%, KOSPI -3.48%, TWSE -2.49%.
- A-share (Oct 30): SH -1.44%, SZ -2.73%, ChiNext -4.13%.
- HK Market (Oct 30): HSI +1.46% (23294.42), HSTECH +0.29% (3754.9). Turnover 2143.18bn HKD (high).
- Focus: Divergence between HK strength (HSI +1.46%) and US/Asia weakness. Southbound outflow continues. A-share sharp drop.

**Module 8: CCASS**
- Status: missing. "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

**Module 9: CBBC Street Distribution**
- Status: ok. Date 2026-10-30.
- Ratio: Bull 43.2% : Bear 56.8%.
- Bull Heavy: 22500-22599 (1003.7).
- Bear Heavy: 23800-23899 (986.3).
- Spot (Futures?): 23294.42 (derived.structure.spot).
- Dist to Bull Heavy: 744.9 pts. Dist to Bear Heavy: 555.1 pts.
- 6-day History (Old->New): Bull: 7504.8 -> 7708.7 (Increasing). Bear: 7329.1 -> 10147.9 (Increasing sharply).
- Interpretation: Bear street goods increasing significantly, pressure above. Bull goods increasing but further away.

**Module 10: Key Support/Resistance**
- HSI History: Recent high 24524.63 (Oct 14), Recent low 22803.77 (Oct 23).
- MA5: 23120.21, MA10: 23333.55. Spot 23294.42 (above MA5, below MA10).
- Futures Basis: +105.69.
- CBBC: Bear heavy 23800-23899 (Resistance), Bull heavy 22500-22599 (Support).
- Derived Box: avg_range_5d 284.3, last_range 452.1 (expanding). Turnover ratio 1.14 (expanding). Oscillation score 0.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived inputs:
  - `open_bias`: US megacap close mean -1.12%, AH mean -0.62%, ES -1.33%, NQ -2.63%, A50 +0.17%, VIX Fut +8.42%, ADR regular mean +0.26%, ADR AH mean -1.08% (1 coverage), KWEB AH -0.53%.
  - `implied_gap_pts`: null (not pre-open window).
  - `last_day_close_position`: 0.77 (Close near high of day).
  - `last_day_path`: "高開高走" (Gap +53, Close-Open +283).
  - `box`: avg_range_5d 284.3, last_range 452.1 (expanding), turnover ratio 1.14 (expanding). Open votes: Up 1, Down 4, Balance 3. Oscillation score 0.
  - `structure`: Bull heavy 22500-22599 (dist 745), Bear heavy 23800-23899 (dist 555). Bull 6d trend "递增", Bear 6d trend "递增".
  - `flow`: South 5d sum -110.36, Streak 10 days outflow.
  - `technicals`: HSI 5d chg +0.87%, Spot vs MA5 +0.75%, MA5 23120, MA10 23333.
  - `reversal_risk_score`: 2.
  - `reversal_clues`: 
    1. US regular & AH same direction -> open direction continuity strong.
    2. Last day "高開高走" -> trend continuing, reversal needs new catalyst.
    3. Southbound continuous >=10 days outflow -> weak support, rebound limited (high open low go prob up).
    4. VIX Fut +8.42% -> vol expansion, intraday reversal/selloff easier.

- Prediction Logic for Nov 2 (Monday):
  - US Market (Friday Oct 30) closed weak (indices down 0.5% to 2%). Futures (ES/NQ) down significantly (-1.33%/-2.63%) during US session (data as of 22:42 HKT / 10:42 ET). Since US was still in session, the "close" prices are intraday. The futures reflect the continuation.
  - A50 futures slightly up (+0.17%).
  - ADR regular discounts mostly flat/slight premium. BABA AH discount -1.08% (stale, from prev day AH).
  - Southbound: 10 days outflow.
  - HSI Friday closed +1.46% at 23294, near day high (position 0.77). "高開高走".
  - Night Futures (HSI Fut) at 22:42 HKT: 23400 (+105 pts premium vs cash close 23294).
  - For Monday open: US Friday close (final) unknown yet (data is 10:43 ET). But futures point down. A50 flat. HK outperformed Friday.
  - Derived `open_bias` votes: Down 4, Up 1, Balance 3. Suggests **Low Open** bias.
  - `reversal_risk_score` 2: Reversal prob up. Clues point to "High Open Low Go" risk if opens high, but bias is Low Open. So "Low Open High Go" (reversal up) or "Low Open Low Go" (trend down).
  - `oscillation_score` 0: Low oscillation prob.
  - Structure: Bear heavy at 23800-23899 (above), Bull heavy at 22500-22599 (below). Spot 23294.
  - Flow: Southbound outflow 10 days.

- Five Paths:
  1. **高開高走**: Unlikely given US futures down, open_bias down votes 4.
  2. **高開低走**: Possible if A50/China sentiment diverges strongly positive at open, but US futures drag later. Reversal clues: Southbound outflow, VIX up, Last day trend up.
  3. **低開高走**: Possible if US futures rebound overnight, Southbound stems outflow, Bear heavy absorbed. Reversal clues: VIX up (vol helps bounce), Bull street goods increasing.
  4. **低開低走**: Most aligned with US futures down, Southbound outflow, Bear heavy above, Open bias down.
  5. **區間震盪**: Oscillation score 0, range expanding, volume expanding. Unlikely.

- Probabilities:
  - Low Open Low Go (Trend Down): High, say 45%.
  - Low Open High Go (Reversal Up): Moderate, say 25% (Reversal risk score 2).
  - High Open Low Go (Reversal Down): Low-Moderate, say 15% (If opens high on A50/China news).
  - High Open High Go: Low, say 5%.
  - Range Bound: Low, say 10% (Oscillation score 0).

- Reversal Prob (High Open Low Go + Low Open High Go): 15% + 25% = 40% (derived.reversal_risk_score 2 supports elevated).
- Osc Prob: 10% (derived.oscillation_score 0).
- Base Range: Avg 5d range 284 pts. Last range 452. Box center ~23294. Low ~23150, High ~23450? Or wider given vol expansion. Derived box avg_range_5d 284. Last range 452. Let's use 23000 - 23500 (500 pts) or 23100 - 23400 (300 pts). `base_low`/`base_high` should be compatible with avg_range_5d (284). Let's say 23100 - 23400 (300 pts).
- Key Signal: `us_futures` (ES/NQ down) / `southbound` (outflow).

- Structured Prediction Line:
  `direction=低開` (Gap negative), `gap_range=-200~-50` (guessing based on ES -1.33% ~ -100 pts, NQ -2.6% ~ -200 pts on HSI beta), `intraday=低開低走`, `reversal_prob=0.40`, `osc_prob=0.10`, `base_low=23100`, `base_high=23400`, `prob=0.45`, `key_signal=us_futures`.

Wait, `direction` options: 高開|低開|平開|區間震盪. `intraday` options: 高開低走|高開高走|低開高走|低開低走|區間震盪.
If `direction=低開`, `intraday` can be `低開高走` or `低開低走`.
I will set `direction=低開`, `intraday=低開低走` as base case.
`reversal_prob` = Prob(高開低走 or 低開高走).
`osc_prob` = Prob(區間震盪).

Let's draft the report.

**Formatting Checklist:**
- Module titles exactly as specified (## 1. 隔夜美股盤後分析 etc.)
- Reference format: `(field.name)`.
- No tables.
- Traditional Chinese.
- Final prediction line exactly as format.

**Module 1 Specifics:**
- Must state "隔夜收盤＋今日盤中進行" because `us_phase` = `us_regular`.
- Must reference `timing.us_et_now` (10:43 ET).
- Indices: DJI -0.53%, SPX -1.26%, IXIC -2.06% (intraday).
- Sectors: Tech lead decline, Energy/Staples/Healthcare up.
- Megacaps: NVDA -2.92%, others mixed.
- Futures: ES -1.33%, NQ -2.63%, YM -0.58%, VIX Fut +8.42%, A50 +0.17%.
- After-hours: `ah_status` = `pre_session`, so "尚未進入盤後時段". `us_afterhours` data is stale (Oct 29).
- Transmission: US futures point lower, VIX up, A50 resilient. Negative bias for Asia open.

**Module 3 Specifics:**
- Compare Regular vs AH discount.
- Tencent/Meituan OTC no AH (normal).
- BABA Regular -0.03%, AH -1.08% (wider discount in AH).
- Mean Regular +0.26%, Mean AH -1.08% (only BABA).
- AH discount wider suggests potential downside pressure if tracked.

**Module 11 Prediction Construction:**
- Target Date: 2026-11-02 (Monday).
- Title: "## 11. 開盤預測總結（2026-11-02）"
- Five paths with probabilities, conditions, confirmation, invalidation.
- Structured line at end.

Let's write.