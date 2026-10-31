The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules strictly, using the data provided, referencing fields in parentheses, and outputting in Traditional Chinese with Markdown formatting. The final output must include a structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.target_date`: "2026-11-02" (Monday). The briefing is for the open of Nov 2.
- `timing.us_phase`: "us_closed" (US market closed, data is from last trading day Oct 30).
- `timing.ah_status`: "settled" (US after-hours settled for Oct 30).
- `timing.hk_phase`: "non_session" (HK market closed, weekend).
- `timing.collected_local`: "2026-10-31 13:45" (Saturday afternoon HK time).

**Module 1: Overnight US Market Analysis**
- Indices (Oct 30 close): DJI -1.09%, SPX -1.82%, IXIC -2.86%. Broad sell-off, tech heavy.
- Sectors: Tech (XLK) -4.89% regular, +0.43% AH. Energy (XLE) +1.91% regular, +0.13% AH. Financials (XLF) -0.76% regular, +0.12% AH.
- Megacaps: All down in regular (NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%). AH mostly slightly up (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, AMZN +0.19%, META -0.16%, TSLA +0.1%).
- Futures (as of 04:59 ET Oct 31): ES -1.88%, NQ -3.52%, YM -1.15%, VIX Fut +10.4%, A50 +0.06%.
- Transmission: US closed, futures point lower (ES/NQ down), VIX up sharply. A50 flat. Negative bias for Asia open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.929%, 5Y 4.721%, 3M 3.973%. (2Y missing). Curve steepening? 10Y-3M ~95bps.
- DXY: 101.88 (-0.16% as of Oct 30).
- WTI: 102.91 (+0.89%).
- Gold: 3884.28 (-3.65%).
- VIX: 19.42 (+12.91% as of Oct 30, **suspect** data flag). VIX Futures 20.04 (+10.4%).
- VHSI: N/A (write "暫缺").

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (0700/TCEHY): Regular discount +0.32% (implied 384.84 vs HK 383.6). OTC, no AH.
- Alibaba (9988/BABA): Regular discount -0.95% (implied 96.13 vs HK 97.05). AH discount -1.0% (implied 96.08). ADR weaker than HK close.
- Meituan (3690/MPNGY): Regular premium +0.3% (implied 71.81 vs HK 71.6). OTC, no AH.
- JD (9618/JD): Regular premium +0.32% (implied 100.72 vs HK 100.4). AH premium +0.2% (implied 100.6).
- Baidu (9888/BIDU): Regular discount -1.04% (implied 74.91 vs HK 75.7). AH discount -0.83% (implied 75.07). Narrowed discount in AH.
- NetEase (9999/NTES): Regular premium +0.9% (implied 178.28 vs HK 176.7). AH same.
- PDD: HK ref missing.
- KWEB AH -0.4%, FXI AH +0.06%.

**Module 4: Night Session & Futures**
- HSI Futures (Oct 31 02:58): 23330.2 (+0.18%, +42.2 pts). HSI Cash (Oct 30 close): 23294.42.
- Basis: +35.78 pts (Futures premium). Futures up slightly in night session while cash closed higher previous day.
- OI: 暫缺.

**Module 5: Southbound Funds**
- Latest (Oct 30): Total net outflow -35.6bn RMB (SH -22.61, SZ -12.98). 10 consecutive days of net outflow (streak 10 days, capped). 5-day sum -110.36bn.
- History shows persistent outflows recently.

**Module 6: Sector Outlook**
- Tech: US tech slammed (-4.89%), AH slight bounce (+0.43%). ADRs mixed (BABA discount widens, Tencent slight premium, Meituan premium). HK tech names (0700, 9988, 3690, 1810) rose Oct 30. Today: Pressure from US tech selloff, but HK outperformed yesterday. Watch ADR discounts.
- Financials: US financials -0.76%, AH flat. HK banks (00005, 00939, 01398, 03988) up ~0.15-1.5%. Ping An (02318) flat. AIA (01299) +5.23% (strong). Supportive.
- Energy: US Energy +1.91%. HK CNOOC (00883) +2.9%. Supportive.
- Property: No direct US proxy. HK property likely weak given sentiment.
- Consumption: US Staples +1.41%, Discretionary -0.71%. HK Anta (02020) +4.06%, Meituan +3.47%. Resilient.

**Module 7: HK Today Focus / Asia Market**
- Asia indices (Oct 30 close): Nikkei -2.12%, Kospi -3.48%, Taiwan -2.49%. All down sharply.
- A-shares (Oct 30 close): SH -1.44%, SZ -2.73%, ChiNext -4.13%. Sharp selloff.
- Focus: Negative overseas lead (US tech, Asia indices), Southbound outflow streak, A-share weakness. HK held up relatively well Oct 30 (+1.46%) but futures only +0.18% overnight. Gap down risk at open.

**Module 8: CCASS Core Holdings Changes**
- Status OK. Moved data available (Oct 29 -> Oct 30).
- 0700: Citi +486k, GS -408k, MS +268k, CSDCC (A00003) +231k, CSDCC (A00004) -226k, UBS +175k. Mixed.
- 9988: UBS -4.94M, Citi +3.24M, GS +2.99M, CSDCC (A00003) -591k, BNP +248k, HSBC -198k. Notable UBS reduction, GS increase.
- 3690: Citi -3.96M, CSDCC (A00003) +3.44M, CSDCC (A00004) -940k, UBS -654k, StanChart +190k, GS -106k. Citi big seller, Northbound (A00003) buyer.
- 00005 (HSBC): StanChart -1.17M, CSDCC (A00004) +1.17M, HSBC -1.05M, CSDCC (A00003) +473k, BoCHK +391k, BNP +356k. Northbound (A00004) buying.
- 00939 (CCB): UBS +20.4M, StanChart -15.4M, HSBC +13.3M, CSDCC (A00003) +4.1M, ICBC -3.0M, Citi +2.9M. UBS big buyer.
- 01398 (ICBC): HSBC +16.7M, UBS +10.5M, CSDCC (A00003) -9.5M, Citi -9.2M, CSDCC (A00004) +7.9M, StanChart +7.4M. HSBC/UBS buyers, Northbound (A00003) seller.
- 00941 (China Mobile): UBS -3.6M, CSDCC (A00003) +3.2M, HSBC -1.3M, BoCHK -804k, Citi +616k, CSDCC (A00004) -514k.
- 02318 (Ping An): HSBC -5.75M, StanChart +2.1M, CSDCC (A00003) +1.37M, Citi -1.29M, BNP +867k, CSDCC (A00004) -666k.

**Module 9: CBBC Street Distribution**
- Status OK. Date Oct 30.
- Ratio: Bull 43.2% : Bear 56.8% (Bear heavy).
- Bull Heavy Band: 22500-22599 (1003.7). Spot 23294. Distance ~745 pts below.
- Bear Heavy Band: 23800-23899 (986.3). Spot 23294. Distance ~555 pts above.
- 6-day History (Old->New): Bull: 7505 -> 7709 (Increasing). Bear: 7329 -> 10148 (Increasing sharply).
- Bear street goods increasing significantly, bull also increasing but slower. Bear/bull ratio rising. Resistance at 23800-23900 heavy. Support at 22500-22600.

**Module 10: Key Support/Resistance**
- HSI Cash Close Oct 30: 23294.
- Futures: 23330.
- Bull Heavy: 22500-22600 (Strong support).
- Bear Heavy: 23800-23900 (Strong resistance).
- Recent Range: Oct 22 low 22879, Oct 30 high 23400.
- MA5: 23120, MA10: 23333. Spot above MA5, below MA10.
- Derived box: avg_range_5d 284 pts. Last range 452 pts (expanding). Turnover rising.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived inputs:
  - `open_bias`: US megacap close -1.74%, AH +0.19%. ES -1.88%, NQ -3.52%, A50 +0.06%. ADR regular discount mean -0.025%, AH -0.182%. KWEB AH -0.4%, FXI AH +0.06%. `implied_gap_pts`: null (non-session).
  - `last_day_close_position`: 0.77 (Close near high of day Oct 30).
  - `last_day_path`: "高開高走" (Gap up +53, close-open +283).
  - `box`: avg_range_5d 284.3, last_range 452.1 (expanding), turnover rising. open_votes: up 2, down 4, balance 2. oscillation_score 0.
  - `structure`: Bull heavy 22500-22599 (dist 745), Bear heavy 23800-23899 (dist 555). Bull 6d trend "递增" (7505->7709), Bear 6d trend "递增" (7329->10148).
  - `flow`: South 5d sum -110.36, streak 10 days outflow.
  - `technicals`: HSI 5d chg +0.87%, spot vs MA5 +0.75%, MA5 23120, MA10 23333.
  - `reversal_risk_score`: 3.
  - `reversal_clues`: 
    1. US megacap regular (-) vs AH (+) opposite direction.
    2. Last day "高開高走" trend continuation, reversal needs catalyst.
    3. Southbound continuous >=10 days outflow (-110bn 5d) -> weak support, upside limited (high open low walk prob up).
    4. VIX Fut +10.4% -> vol expansion.

**Prediction Logic:**
- **Direction**: US futures down sharply (ES -1.88%, NQ -3.52%). A50 flat. ADR AH discounts mostly negative/wider (BABA -1.0%, BIDU -0.83%, KWEB -0.4%). Southbound outflow streak. Asia markets down Oct 30. Strong bias for **Low Open (低開)**.
- **Gap Range**: Futures imply ~-1.5% to -2% on HSI? HSI 23294 * -1.5% = -350 pts. NQ -3.5% is huge. But A50 flat. ADR discounts average -0.18% AH. Let's estimate gap -200 to -400 pts. `derived.open_bias.implied_gap_pts` is null. I'll use `gap_range=-350~-150`.
- **Intraday Path**: 
  - Reversal risk score 3 (high). Clues point to "High Open Low Walk" risk but we are predicting Low Open. So "Low Open High Walk" (逢低吸納) or "Low Open Low Walk" (趨勢向下).
  - Southbound outflow 10 days -> weak buying support -> favors Low Open Low Walk.
  - Bear street goods surging (10148 vs 7329 6 days ago) -> heavy resistance above, sellers active.
  - VIX up -> volatility.
  - Structure: Bear heavy band 23800-23900 is 555 pts away. Bull heavy 22500 is 745 pts below. Room to fall to support.
  - However, last day was "High Open High Walk" (strong close near high). Short term momentum up.
  - US tech AH bounce (+0.4% XLK) + A50 flat + FXI AH flat/slightly up -> some stabilization attempt.
  - **Probabilities**:
    - Low Open Low Walk (Trend Down): 40% (Strong overseas lead, southbound outflow, bear CBBC surge).
    - Low Open High Walk (Dip Buy): 25% (Oversold bounce, AH US tech bounce, A50 flat, HK outperformed Oct 30).
    - High Open Low Walk (Reversal): 10% (Unlikely given futures).
    - High Open High Walk: 5% (Very unlikely).
    - Range Bound (Oscillation): 20% (Oscillation score 0, but balance votes 2 vs 4 down. Range expanding though).
  - Wait, `derived.box.oscillation_score` is 0. `derived.box.open_votes` down 4 vs up 2.
  - `reversal_risk_score` 3 suggests reversal probability elevated. Since bias is low open, reversal would be "Low Open High Walk".
  - I will set:
    - Low Open Low Walk: 40%
    - Low Open High Walk: 30% (Reversal prob = 0.30? derived.reversal_risk_score 3 -> "反轉概率上升". Reversal paths are High Open Low Walk OR Low Open High Walk. Since open bias is Low, reversal = Low Open High Walk).
    - Range Bound: 15%
    - High Open Low Walk: 10%
    - High Open High Walk: 5%
  - `reversal_prob` = 0.30 (Low Open High Walk). `osc_prob` = 0.15.
  - `base_low` / `base_high`: Avg range 284. If open ~23000 (gap -300), range 23000 +/- 150 -> 22850 - 23150. Or wider given last range 452. Let's say 22800 - 23200.
  - `key_signal`: `us_futures.futures.納斯達克期貨.pct` (NQ futures) or `southbound.latest.total`. NQ is -3.52% huge. Southbound streak 10 days. I'll use `us_futures.futures.納斯達克期貨.pct`.

**Structured Prediction Line:**
【預測】direction=低開; gap_range=-350~-150; intraday=低開低走; reversal_prob=0.30; osc_prob=0.15; base_low=22800; base_high=23200; prob=0.40; key_signal=us_futures.futures.納斯達克期貨.pct

Wait, `intraday` must be one of the 5 paths. My base case (highest prob) is Low Open Low Walk (40%). So `intraday=低開低走`. `prob=0.40` (base scenario prob). `reversal_prob=0.30` (Low Open High Walk). `osc_prob=0.15`.

Let's write the report.

**Formatting Checklist:**
- Traditional Chinese.
- Markdown headers (##).
- Conclusion first in each module.
- Reference fields in parentheses.
- No fabricated numbers.
- "本期數據暫缺" where appropriate.
- Final prediction line exactly as specified.

**Module 1 Specifics:**
- `timing.us_phase` = "us_closed". `timing.us_phase_note` = "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值".
- `timing.ah_status` = "settled". "美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值".
- Indices: DJI, SPX, IXIC regular close values.
- Sectors: XLK, XLE, XLF etc regular vs AH.
- Megacaps: Regular vs AH.
- Futures: ES, NQ, YM, VIX Fut, A50 (from `us_futures.futures`).
- Transmission judgment.

**Module 2:**
- Yields: 10Y, 5Y, 3M (from `rates_assets.yields`). 2Y missing.
- DXY, WTI, Gold (from `rates_assets.commodities`, `rates_assets.dxy`).
- VIX spot (suspect), VIX Futures.
- VHSI: 暫缺.

**Module 3:**
- List each ADR: Regular discount, AH discount (if available), comparison.
- Tencent/Meituan OTC no AH (note `ah_note`).
- KWEB/FXI AH as proxy.

**Module 4:**
- Futures last, cash last, basis. OI 暫缺.

**Module 5:**
- Latest total, streak, 5d sum. History trend.

**Module 6:**
- Sectors outlook based on above.

**Module 7:**
- Asia indices (session_state "已收盘" -> last trading day performance).
- A-shares.
- Focus points.

**Module 8:**
- `ccass_diff.moved` interpretation. Highlight significant deltas.

**Module 9:**
- Ratio, bands, distances, 6-day trends (using `cbbc_street.history` order Old->New).

**Module 10:**
- Technical levels: MA5, MA10, Bull/Bear bands, recent high/low.

**Module 11:**
- Five paths with probabilities, conditions, confirmation, invalidation.
- Structured line.

Let's draft.