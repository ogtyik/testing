The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules strictly, using the data provided, referencing fields correctly, and outputting in Traditional Chinese with Markdown.

Key constraints:
1. Conclusion first in each module.
2. Only use input data, no fabrication.
3. Mark missing data as "本期數據暫缺".
4. Markdown format, professional tone.
5. Final "今日重點觀察清單" (3-5 items).
6. Do not reproduce tables, reference numbers with field names in parentheses.
7. Module 11 requires a specific structured prediction line at the end.

Let's analyze the data first.

**Timing Context:**
- `timing.collected_utc`: "2026-10-30 11:37 UTC" (Hong Kong time 19:37)
- `timing.hk_phase`: "post_close" (Hong Kong market closed for the day 2026-10-30)
- `timing.target_date`: "2026-11-02" (Next trading day is Monday Nov 2, since Oct 30 is Friday? Wait, Oct 30 2026 is a Friday. Next trading day is Nov 2 Monday.)
- `timing.ah_status`: "pre_session" (US after-hours not started yet for Oct 30? Actually `us_afterhours.window_mix` shows "pre_market": 23. The note says "gb_ f[21..24] in US pre-market hours (ET 04:00-09:30) will be occupied by pre-market quotes". `us_afterhours.note` confirms: "本期有 23 條時間戳落在 ET 04:00–09:30，屬**美股盤前**報價而非盤後". So the "after_hours" data in `us_afterhours` and `us_market.megacap[*].after_hours` are actually **pre-market** quotes for Oct 30 (US time), which corresponds to Hong Kong evening Oct 30. Since HK is post-close, this US pre-market data is the latest directional proxy for the next HK trading day (Nov 2).)
- `derived.open_bias.ext_is_pre_market`: true.

**Module 1: Overnight US Market Analysis**
- Indices (Regular Close Oct 29): DJI -0.25%, SPX -0.30%, IXIC -1.38%.
- Sectors: Tech (XLK) -1.18%, Financials (XLF) +1.44%, Energy (XLE) +0.38%, Cons Disc (XLY) +0.75%, Industrials (XLI) +0.97%, Cons Staples (XLP) +1.54%, Utilities (XLU) +1.53%, Healthcare (XLV) +2.40%, Materials (XLB) +1.29%. Rotation out of Tech into Financials/Healthcare/Defensives.
- Megacaps (Regular Close): NVDA -0.8%, AAPL +1.48%, MSFT -0.16%, GOOGL -12.64% (huge drop), AMZN -4.25%, META +1.96%, TSLA -0.23%.
- **Pre-market (labeled as after_hours in data, window=pre_market, as_of Oct 30 07:36 AM ET)**: NVDA -2.98%, AMZN -6.81%, META -1.63%, TSLA -2.22%, GOOGL -0.84%. AAPL, MSFT flat. XLK flat. XLF +0.05%. KWEB -0.18%, FXI +0.58%.
- Futures (24hr continuous, as of 19:36 HK time Oct 30): ES -1.05%, NQ -2.49%, YM +0.12%, VIX Futures +5.63%, A50 +0.02%.
- Transmission: US Tech heavy selloff (GOOGL earnings miss?), Nasdaq futures down sharply. A50 flat. VIX up. Negative for HK tech/open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.989% (date 2026-10-30), 5Y 4.801%, 3M 3.998%. 2Y missing. Curve steepening? (10Y-3M ~100bps).
- DXY: 102.04 (as_of 2026-10-29), -0.15%.
- WTI: 104.16 (+2.12%), Gold: 3985.5 (-1.14%).
- VIX: 17.20 (as_of 2026-10-29, spot), +1.71%. VIX Futures: 19.17 (+5.63%). Note: VIX spot is previous close, Futures are current.
- VHSI: "暫缺".

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (OTC, no AH): Regular discount +0.97% (ADR implied 381.26 vs HK ref 377.6). HK closed 383.6 (+1.59%) on Oct 30.
- Alibaba: Regular discount +1.57% (implied 97.61 vs HK ref 96.1). **Pre-market (AH) discount +0.76%** (implied 96.83). HK closed 97.05 (+0.99%).
- Meituan (OTC, no AH): Regular discount +1.06% (implied 69.94 vs HK ref 69.2). HK closed 71.6 (+3.47%).
- JD: Regular discount +2.01% (implied 100.53 vs HK ref 98.55). **Pre-market (AH) discount +1.61%** (implied 100.13). HK closed 100.4 (+1.88%).
- Baidu: Regular discount +2.08% (implied 77.12 vs HK ref 75.55). **Pre-market (AH) discount +0.08%** (implied 75.61). HK closed 75.7 (+0.20%).
- NetEase: Regular discount +2.02% (implied 175.88 vs HK ref 172.4). **Pre-market (AH) discount +2.11%** (implied 176.04). HK closed 176.7 (+2.49%).
- PDD: No HK ref data.
- Mean Regular Discount: ~1.62% (derived.open_bias.adr_discount_mean). Mean AH Discount: ~1.14% (derived.open_bias.adr_discount_ah_mean, coverage 4).
- Comparison: AH discounts narrowed vs Regular for BABA, JD, BIDU (positive for HK open), widened for NTES. TCEHY/MPNGY no AH.
- KWEB pre-market -0.18%, FXI +0.58%.

**Module 4: Night Futures & Futures**
- HSI Futures (Night session last 19:22 HK time Oct 30): 23,300.47.
- HSI Cash Close (Oct 30): 23,294.42.
- Basis: +6.05 points (Futures premium). Small contango.
- OI: "暫缺".
- Direction: Futures slightly above cash close, but US futures (ES/NQ) down significantly after HK close (US pre-market). A50 flat. Implies lower open for Nov 2.

**Module 5: Southbound Funds**
- Latest (2026-10-30): Total Net Outflow -35.6 billion RMB (SH -22.61, SZ -12.98). Turnover 741.91.
- History: 10 consecutive days of net outflow (streak 10 days, dir 流出). 5-day sum -110.36 billion.
- Significant selling pressure.

**Module 6: Sector Outlook**
- Tech/Internet: Negative. US Tech down, NQ futures -2.5%, NVDA/AMZN/META pre-market down. ADR discounts narrowing slightly but heavy weights weak.
- Financials: Positive. US Financials +1.44%, HK Banks (HSBC, CCB, ICBC, BOC) up ~0.1-1.5% today. AIA +5.2%.
- Energy: Mixed. Oil up +2%, CNOOC +2.9% today.
- Property: No specific data, but general sentiment weak.
- Consumption: Meituan +3.5%, Anta +4.1%, Kuaishou +1.1%. Resilient.

**Module 7: HK Today Focus (Asia Markets)**
- Nikkei 225: -2.12% (Closed, as_of 2026-10-30 06:30 UTC).
- Kospi: -3.48% (Closed).
- Taiwan Weighted: -2.49% (Closed).
- A-shares: SH -1.44%, SZ -2.73%, ChiNext -4.13%. Heavy selloff.
- Focus: Regional risk-off. A-share sharp drop drags sentiment. HK outperformed today (+1.46%) but futures/US pre-market suggest gap down Monday.

**Module 8: CCASS Core Holdings Change**
- `ccass_diff.status`: "missing". "兩日快照無可對齊的持股變動".
- Must state: "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

**Module 9: CBBC Street Distribution**
- Date: 2026-10-29.
- Ratio: Bull 44.3% : Bear 55.7% (Bear heavy).
- Bull Heavy Band: 22500-22599 (1101.1).
- Bear Heavy Band: 23200-23299 (744.4). Spot 23294.42 -> Just above bear heavy band.
- 6-day Trend (Old->New): Bull decreasing (8679 -> 7469), Bear increasing (6188 -> 9378). "熊證增加、牛證減少 → 悲观拥挤".
- Dist to Bull Heavy: 744.9 pts. Dist to Bear Heavy: -44.9 pts (inside/above band).
- Risk: Break above 23300 triggers bear covering (short squeeze). Break below 22500 triggers bull kill.

**Module 10: Key Support/Resistance**
- Resistance: 23300 (Bear heavy band top, Futures level), 23400 (Recent high Oct 30), 23500.
- Support: 23200 (Bear heavy band low), 23000 (Psychological), 22958 (Prev Close), 22800 (Recent low Oct 23), 22500 (Bull heavy band).
- HSTECH: Recent high 3834, low 3737. Close 3744.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived signals:
  - `open_bias`: US Megacap Close -2.09%, AH (Pre-market) -2.08%. ES -1.05%, NQ -2.49%, A50 +0.02%. VIX Fut +5.63%. ADR Discount Mean 1.62%, AH Mean 1.14%. KWEB -0.18%, FXI +0.58%. `implied_gap_pts`: null (not pre-open window).
  - `last_day_close_position`: 0.12 (Close near low of day Oct 29).
  - `last_day_path`: "平開低走" (Flat open, down day).
  - `structure`: Spot 23294. Bear Heavy 23200-23299 (Spot inside/above). Bull Heavy 22500-22599. Bull 6d trend: Decreasing. Bear 6d trend: Increasing.
  - `flow`: South 5d sum -110.36. Streak 10 days Outflow.
  - `technicals`: HSI 5d change +0.1%. MA5 23080. Spot vs MA5 +0.93%. Recent High 24139, Low 22803.
  - `reversal_risk_score`: 4 (High).
  - `reversal_clues`: 
    1. US Pre-market quotes (not AH), use ES/NQ/A50. NQ -2.49% vs ADR AH Discount +1.14% divergence.
    2. NQ -2.49% vs ADR AH +1.14% opposite directions.
    3. HSI Close at low (0.12) but Night Futures +6 premium -> Risk of high open then fade (高開低走) or low open bounce (低開高走).
    4. 6-day Street: Bear up, Bull down -> Sadness crowded, break bear band triggers squeeze (低開高走 catalyst).
    5. Southbound 10 days outflow -> Weak support, limits rebound (高開低走 prob up).
    6. VIX Fut +5.63% -> Vol expansion.

- Four Paths Analysis:
  1. **高開高走**: Needs Night futures strong premium hold, ADR AH/Futures aligned bullish, Southbound inflow. *Unlikely given NQ -2.5%, Southbound outflow.*
  2. **高開低走**: High open (night futures premium +6, ADR AH discount narrowing) but US pre-market tech selloff (NQ -2.5%) hits after open, Southbound outflow continues, VIX up. *High Probability.* Derived clues 2, 3, 5 support.
  3. **低開高走**: Low open (NQ -2.5% gap), but Bear heavy band at 23200-23299 triggers short squeeze, Bull heavy at 22500 far below, Southbound outflow exhausts? *Possible but Southbound outflow streak strong.*
  4. **低開低走**: Gap down following NQ, break 23000/22800, no support. *Possible if US futures slide further overnight.*

- `reversal_risk_score` = 4 >= 2. Must state "反轉概率上升".
- Prediction: Direction: 低開 (Low Open) or 高開? Night futures +6 vs Cash close. But US Pre-market (now) shows NQ -2.5%. Since HK opens Monday 9:30, US Sunday night futures (Monday morning Asia) will matter. Current US Pre-market (Friday 7:30 AM ET) is proxy for Friday US session, but Monday HK open correlates with Friday US Close + Sunday Futures. Wait, `timing.target_date` is 2026-11-02 (Monday). `us_futures` data is "2026-10-30 19:36" (Friday night HK time). This *is* the Sunday night/Mon morning Asia session for futures? No, Oct 30 Fri 19:36 HK is Fri 06:36 ET. US Pre-market. Futures trade 24h. The `us_futures` snapshot is Friday 19:36 HK (Friday 06:36 ET). The next session for HK is Monday. There is a whole weekend. However, the `derived` and `timing` treat this data as the input for predicting Monday open. The `us_futures` note says "期指為近 24 小時連續報價（含美股盤後與亞洲時段），常規盤收盤後的方向延續以它為準". The snapshot is Friday 19:36 HK. This captures Friday US Pre-market. Monday HK open will react to Friday US Close + Weekend news + Sunday Futures open (Sunday 18:00 ET / Monday 06:00 HK). Since we don't have Sunday data, we use latest Friday night (pre-market) as proxy.
- `derived.open_bias.implied_gap_note`: "非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向".
- However, `us_futures` (ES -1.05%, NQ -2.49%) are *lower* than US Cash Close (SPX -0.3%, NDX -1.38%). Futures dropped further in pre-market.
- HSI Futures (23300) > HSI Cash (22958). But HSI Futures snapshot is 19:22 HK (same time as US Pre-market). HSI Futures haven't reacted to US Pre-market drop fully? Or A50 flat (+0.02%) supporting.
- `derived.open_bias.implied_gap_pts`: null.
- Judgement: High risk of **Low Open** on Monday tracking NQ -2.5% (approx -600 pts HSI equivalent? NQ 28826 vs Cash 26184? No, NQ is futures. HSI correlation ~0.5-0.7. NQ -2.5% -> HSI -1.5% ~ -350 pts). But HSI Futures currently +6 vs Cash. Divergence.
- `reversal_clues` say: "納指期貨 -2.49% 與 ADR 盤後均值折溢價 +1.14% 方向相反". "恒指上一交易日收在當日區間下沿（位置 0.12）但夜期升水 +6 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升".
- This suggests **Low Open** (tracking NQ) is base case, but **High Open** (tracking Night Futures premium) is a risk scenario that leads to **High Open Low Walk**.
- Given `reversal_risk_score=4`, reversal paths (High Open Low Walk / Low Open High Walk) have high probability.
- Southbound 10 days outflow -> Weak buying power -> Favors **Low Open Low Walk** or **High Open Low Walk**.
- Bear heavy band at 23200-23299. Spot 23294. If Low Open -> Gap below 23200 -> Trigger Bear cover? (Low Open High Walk). If High Open -> Above 23300 -> Trigger Bear cover then fade? (High Open Low Walk).
- `structure.dist_to_bear_heavy_pts`: -44.9 (Spot 44 pts *above* bear heavy band top 23299? Wait. Bear heavy band 23200-23299. Spot 23294. Spot is *inside* the band. `dist_to_bear_heavy_pts`: -44.9. Negative means spot is above the band top? Band top 23299. Spot 23294. Spot < Top. Dist = Spot - Band_Top? 23294 - 23299 = -5. Or Spot - Band_Center? Data says -44.9. Band center ~23250. 23294 - 23250 = +44. Maybe Dist = Band_Low - Spot? 23200 - 23294 = -94. Let's check `bull_heavy_band`: 22500-22599. Spot 23294. Dist 744.9. Spot - Band_High = 23294 - 22599 = 695. Close to 744. Maybe different calc. Anyway, Spot is near Bear Heavy Band.)
- If Low Open (e.g. 22900), it breaks below Bear Heavy Band (23200) -> Bear profit taking / Bull trigger? Usually break below support -> Bearish. But CBBC logic: Bear certs are bets on fall. If market falls, Bear holders profit. If market rises, Bear holders lose (squeeze). Bear Heavy Band = Resistance (Supply). If price drops *away* from Bear Heavy Band, pressure releases. If price rises *to* Bear Heavy Band, pressure increases.
- Bull Heavy Band = Support (Demand). 22500-22599.
- Current Spot 23294 (Inside Bear Band).
- **Low Open Scenario**: Gap down to 22900 (below Bear Band). Bears in profit. Bulls underwater. Risk of further downside to Bull Band 22500. **Low Open Low Walk**.
- **High Open Scenario**: Gap up to 23400 (above Bear Band). Bears trapped (losses). Short squeeze risk -> **High Open High Walk** initially, but `reversal_clues` say "若高开則高開低走風險上升" due to US divergence and Southbound outflow.
- **Most Probable**: **Low Open** (following NQ -2.5%, A50 flat, US Tech wreck). Then **Low Open High Walk** (Squeeze) vs **Low Open Low Walk** (Momentum).
- `reversal_clues`: "六日街貨：熊證增加、牛證減少 → 悲观拥挤，上破熊證重貨帶易觸發軋空式反彈（低開高走催化）". This implies if market *rises* to bear band, squeeze. If market *opens low* (below bear band), the squeeze trigger is removed. But "悲观拥挤" means oversold bounce risk.
- `flow`: Southbound outflow 10 days -> Limits rebound.
- `technicals`: Spot vs MA5 +0.93% (Above MA5 23080). 5d change flat.
- `last_day_close_position`: 0.12 (Weak close).
- **Decision**: Base case **Low Open** (Gap down ~200-300 pts). Intraday: **Low Open High Walk** (Oversold bounce / Bear squeeze attempt) but **capped** by Southbound outflow / US futures resistance. Or **Low Open Low Walk** if US futures drop Sunday night.
- `derived.reversal_risk_score=4` -> High reversal prob.
- I will predict **Low Open** (Direction=低開). Intraday: **低開高走** (Reversal attempt) but with low probability of sustain -> **區間震盪** or **低開高走**. Given clues explicitly mention "低開高走催化". I'll go with **低開高走** as the *intraday path* (reversal path) but note high failure risk. Wait, `intraday` field expects one of the four paths. "低開高走" is a reversal path.
- `reversal_prob`: High, say 0.6.
- `gap_range`: -300 to -100 (vs HK Ref Close 22958.65? Or vs HSI Cash Close 23294? `hk_reference_close` in derived is 22958.65 (Oct 29 Close). HSI Cash Close Oct 30 is 23294. Target date Nov 2. Reference for gap usually previous close (Oct 30 Cash 23294). But `derived.open_bias.hk_reference_close` is 22958.65 (Oct 29). Confusing. `timing.cash_as_of` is 2026-10-30. `timing.reference_date` 2026-10-30. `derived.open_bias.hk_reference_close` 22958.65 (Oct 29). The prediction is for Nov 2. The reference close should be Oct 30 Close (23294). But derived uses Oct 29. I will use Oct 30 Close (23294) as reference for gap calculation in my head, but the structured output `gap_range` is just a number range. I'll estimate -250 to -50 points vs 23294.
- `base_low`/`base_high`: 22800 - 23200.
- `key_signal`: "nq_futures" or "us_futures.nasdaq".

Let's write the report.

Structure:
## 1. 隔夜美股盤後分析
## 2. 宏觀與資產
## 3. ADR 盤前折價
## 4. 夜期與期指
## 5. 南向資金
## 6. 權重板塊速覽
## 7. 港股今日焦點
## 8. CCASS 核心權重持倉變動（精簡版）
## 9. 牛熊證街貨分布分析
## 10. 關鍵支持/阻力位
## 11. 開盤預測總結 (Target: 2026-11-02)

Final line: 【預測】direction=低開; gap_range=-250~-50; intraday=低開高走; reversal_prob=0.60; base_low=22800; base_high=23200; prob=0.45; key_signal=us_futures.nasdaq

Wait, `prob` is "基準情景概率". Base scenario Low Open High Walk? Or Low Open Low Walk? I'll set base scenario as Low Open High Walk (reversal) prob 0.45. Reversal_prob 0.60 (High Open Low Walk + Low Open High Walk).

Let's draft.