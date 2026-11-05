The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "intraday" (Hong Kong market is currently trading)
- `timing.us_phase`: "us_closed" (US market closed, data is from previous session)
- `timing.target_date`: "2026-11-06" (prediction target is next trading day)
- `timing.is_pre_open`: false (not pre-open window)
- `timing.ah_status`: "settled" (US after-hours settled)
- `timing.us_et_now`: "2026-11-04 23:34 ET"
- `validation.notes`: Collection time not in pre-open window; HSI intraday; prediction corresponds to next trading day open.

**Key Data Points:**

1. **US Market (Module 1):**
   - Indices: DJI +3.03%, SPX +1.58%, IXIC +1.44% (regular close Nov 4).
   - Sectors: Financials +3.51%, Cons Disc +4.26%, Healthcare +3.06%, Cons Staples +3.36%, Materials +2.49% leading. Energy -4.74%, Industrial -1.09%, Tech -0.01% lagging.
   - Megacaps: MSFT +6.68%, AMZN +6.12%, AAPL +5.31%, GOOGL +3.18%, META +1.44% up. NVDA -3.17%, TSLA -3.34% down.
   - After-hours (settled): Mostly mixed/slightly negative. XLK (Tech) -0.52%, NVDA -0.16%, MSFT -0.29%, AMZN -0.21%, TSLA -1.01%. AAPL +0.42%, GOOGL +0.47%. KWEB +0.25%, FXI -0.35%.
   - Futures (as of 12:33 Nov 5, 24hr continuous): ES -0.23%, NQ -1.03%, YM +0.29%, VIX Fut +1.52%, A50 -0.79%.
   - Transmission to Asia: US regular session strong, but after-hours and futures (especially NQ) turning negative. A50 down.

2. **Macro/Assets (Module 2):**
   - Yields: 10Y 4.894%, 5Y 4.689%, 3M 4.025%. 10Y-3M = +86.9bp (positive, not inverted). 2Y missing.
   - DXY: 101.216 (-0.64%).
   - WTI: 86.837 (-1.46%).
   - Gold: 4144.586 (+1.76%).
   - VIX: 16.61 (suspect, -20.26% single day). VIX Futures: 18.01 (+1.52%). Use VIX Futures.

3. **ADR (Module 3):**
   - HK Ref Close: 0700 401.6, 9988 100.6, 3690 75.2, 9618 106.5, 9888 76.55, 9999 183.0. (PDD no HK ref).
   - Regular Discount: 0700 +2.36%, 9988 +2.62%, 3690 +2.84%, 9618 +2.12%, 9888 +3.02%, 9999 +3.95%. Mean 2.82% (adr_discount_mean).
   - After-hours Discount: 0700 +2.40%, 9988 +2.97%, 3690 +3.57%, 9618 +2.37%, 9888 +3.18%, 9999 +3.92%. Mean 3.07% (adr_discount_ah_mean).
   - Common delta (6 stocks): +0.25pp (discount widened slightly in AH).
   - TCEHY/MPNGY OTC, no formal AH, but data shows AH quotes (likely pre-market or indicative). AH note says OTC ADR no formal AH is normal.
   - KWEB AH +0.25%, FXI AH -0.35%.

4. **Night Futures (Module 4):**
   - HSI Futures (Nov 5 11:59): 24681.4 (+3.22% vs prev 23912).
   - HSI Cash (Nov 5 12:05): 24659.03 (+3.09% vs prev 23919.5).
   - Basis: +22.37 (futures premium), but `basis_suspect=true`, `note`: "期貨時點 11:59:00 疑為日盤收盤價，基差僅供參考". Since `is_pre_open=false`, this is intraday basis, not overnight gap indicator.
   - OI: unavailable.

5. **Southbound (Module 5):**
   - Latest (Nov 4): Total -32.77bn RMB (SH -31.63, SZ -1.15). Deal 975.31bn.
   - History: Nov 3 huge inflow +234.2bn. Nov 4 outflow -32.77bn. Streak: 1 day outflow.

6. **Sector View (Module 6):**
   - Tech/Internet: US Tech regular strong, AH weak, NQ futures down. ADR discount widened slightly. HK Tech names (0700, 9988, 3690, 1810) strong intraday today (Nov 5).
   - Financials: US Financials strong. HK Banks (00005, 00939, 01398, 03988) up today.
   - Energy: US Energy weak. HK 0883 down today.
   - Consumption: US Cons Disc strong. HK 1024, 2020 up.
   - Property: Not directly in data, but generally sensitive.

7. **HK Focus (Module 7):**
   - Asia Indices (intraday Nov 5 04:32 UTC): Nikkei -1.55%, Kospi -4.73%. TWSE closed (Nov 4 close -0.83%).
   - A-Share (Nov 5 intraday): SH +0.1%, SZ +1.44%, ChiNext +1.24%.
   - HK Intraday (Nov 5): HSI +3.09% (24659), HSTECH likely up. Heavyweights all green.

8. **CCASS (Module 8):**
   - `ccass_diff.status`: ok. Period 2026-10-30 -> 2026-11-04.
   - 0700: CSDC A00003 -1.7M shares (-0.27%), A00004 not in top diff? Wait, diff shows A00003 -1.7M. GS +5.9M, UBS +2.9M, HSBC -1.9M, Citi -1.7M.
   - 9988: HSBC +16.1M, CSDC A00003 -10.3M, A00004 -6.0M, SCB -10.1M, BNP +5.2M, GS -4.9M.
   - 3690: HSBC -59.2M, Citi +54.0M, SCB -3.9M, UBS +2.9M, BoCHK +2.8M, CSDC A00003 -2.1M.
   - 00005: Citi -19.9M, UBS -4.1M, HSBC -4.1M, CSDC A00004 -3.0M, BNP +2.4M, BoCHK -0.9M.
   - 0939: HSBC +101.1M, CSDC A00004 -36.5M, BoCHK -35.0M, UBS +32.2M, CSDC A00003 -14.0M, Citi -12.9M.
   - 1398: HSBC +72.6M, BoCHK -51.3M, CSDC A00003 -32.0M, SCB -18.9M, Citi -12.9M, GS +10.2M.
   - 0941: CSDC A00003 +7.2M, A00004 +6.1M, Citi -3.4M, UBS -1.3M, BoCHK -1.2M, HSBC +0.9M.
   - 2318: HSBC -19.7M, Citi -14.9M, CSDC A00004 +12.6M, MS +11.5M, CSDC A00003 +8.6M, SCB +6.6M.

9. **CBBC Street (Module 9):**
   - Date: 2026-11-04.
   - Ratio: Bull 49.6% : Bear 50.4% (Slight bear bias).
   - Bull Heavy Band: 22800-22899 (965.6k). Dist to spot (24659): +1809 pts (far below).
   - Bear Heavy Band: 24000-24099 (817.3k). Dist to spot: -609 pts (above spot).
   - 6-day Trend (Old->New): Bull: 7819 -> 8656 (+10.7%, overall up). Bear: 8711 -> 8807 (+1.1%, overall up).
   - Total OI (sum bands): Bull 5879.6, Bear 4245.8 (Note: different calc method than ratio).

10. **Support/Resistance (Module 10):**
    - Derived Ladder (Spot 24659):
      - Resistance: None listed in `derived.ladder.resistances` (empty array).
      - Supports:
        1. 24091 (Box Top) -568 pts (-2.3%)
        2. 24049.5 (Bear Heavy Band) -609 pts (-2.47%)
        3. 23919.5 (5-day High) -739 pts (-3.0%)
        4. 23748 (Box Bottom) -911 pts (-3.69%)

11. **Prediction Summary (Module 11):**
    - Target Date: 2026-11-06 (Friday).
    - `derived.open_bias`: US Megacap Close +2.32%, AH -0.10%. ES -0.23%, NQ -1.03%, A50 -0.79%. VIX Fut +1.52%. ADR Discount Reg 2.82%, AH 3.07% (delta +0.25pp). KWEB AH +0.25%, FXI AH -0.35%.
    - `derived.box`: Oscillation Score 0. Box 23748-24091. Open Votes: Up 2, Down 4, Balance 2. Range vs Avg5: 55.6% (expanding). Turnover vs Avg5: 1.09 (expanding).
    - `derived.structure`: Bear Heavy Band 24000-24099 (609 pts above). Bull Heavy Band far below. Bull 6d up, Bear 6d up.
    - `derived.flow`: South 5d sum +87.55bn. Streak 1 day outflow.
    - `derived.technicals`: HSI 5d +3.57%. Spot vs MA5 +5.3%. Last Day Path: Low Open High Walk (Gap -74, Close-Open +468).
    - `derived.reversal_risk_score`: 3. Clues: ADR common delta +0.25pp (discount widened), Megacap Reg vs AH direction opposite, NQ Fut vs ADR AH direction opposite, Basis suspect, Last day was Low Open High Walk (reversal pattern), Rates curve normal.
    - `derived.retail_proxies`: Crowd "偏空" (3 votes: CBBC, South, LI ETF). Contrarian "偏多".
    - `derived.rates_curve`: 10Y-3M +86.9bp (Positive).

    **Path Probabilities Construction:**
    - **High Open High Walk (Trend Continuation):** Needs Night Futures premium hold, ADR AH discount narrow/premium, Southbound inflow. Current: NQ Fut -1.03%, A50 -0.79%, ADR AH discount widened, Southbound outflow. Low prob. ~10%.
    - **High Open Low Walk (Reversal):** Needs High Open (Gap up). Reversal clues high (Score 3). Last day was Low Open High Walk (reversal). If gap up today, risk of fade. Conditions: Gap up + Reversal clues trigger. Prob moderate. ~25%.
    - **Low Open High Walk (Reversal):** Needs Low Open (Gap down). NQ Fut -1.03%, A50 -0.79% suggest gap down. Bear Heavy Band above (resistance). Southbound outflow (negative). But Contrarian signal bullish. Reversal clues include "Last day Low Open High Walk -> repeat probability up". If gap down, bounce possible. Prob ~30%.
    - **Low Open Low Walk (Trend Down):** Gap down + follow through. NQ Fut negative, Southbound outflow, Crowd bearish (contrarian bullish but crowd follows trend?). Reversal clues argue against simple trend down. Prob ~25%.
    - **Range Bound (Oscillation):** Box 23748-24091. Oscillation Score 0 (below threshold 2). Range expanding, Volume expanding. Low prob. ~10%.

    Wait, `derived.box.open_votes`: Up 2, Down 4. Bias Down (Low Open).
    `derived.reversal_risk_score`: 3 (High). Favors Reversal paths (High Open Low Walk / Low Open High Walk).
    `derived.retail_proxies.contrarian_side`: 偏多 (Bullish contrarian).
    `derived.structure.bear_heavy_band`: 24000-24099 (Resistance above).
    `derived.structure.bull_heavy_band`: 22800-22899 (Support far below).

    Let's refine probabilities.
    Base Bias: Low Open (Votes Down 4 vs Up 2, NQ -1%, A50 -0.8%).
    Reversal Risk High (3).
    Contrarian Bullish.
    Last Day Path: Low Open High Walk.

    Scenario A: Low Open (High Prob).
      - Path 1: Low Open High Walk (Reversal/Bounce). Supported by Contrarian, Last Day Pattern, Reversal Score. **35%**.
      - Path 2: Low Open Low Walk (Trend). Supported by Futures momentum, Southbound outflow, Crowd Bearish. **25%**.
    Scenario B: High Open (Low Prob).
      - Path 3: High Open Low Walk (Reversal/Fade). Supported by Reversal Score, Resistance (Bear Heavy Band nearby). **20%**.
      - Path 4: High Open High Walk (Momentum). Weak support. **5%**.
    Scenario C: Range Bound.
      - Path 5: Oscillation. Score 0, Range/Vol expanding. **15%**.

    Sum = 100%.
    Reversal Prob = High Open Low Walk (20%) + Low Open High Walk (35%) = 55%.
    Osc Prob = 15%.
    Direction: Low Open (Low Open High Walk + Low Open Low Walk = 60%).
    Intraday: Low Open High Walk (35% highest single).

    `gap_range`: NQ -1.03%, A50 -0.79%. HSI Beta ~0.5-0.6 to NQ. HSI Close 23919. NQ Fut -1.03% -> ~ -250 pts? A50 -0.79%. Gap range -200 to -50? Or -250 to -80? Let's use -200 to -50.
    `base_low`/`base_high`: Derived says `base_low`/`base_high` not explicitly in derived but `box` is 23748-24091. `technicals` recent high 24139, low 22803. `ladder` supports 24091, 24049, 23919, 23748. Full day range maybe 23700-24200? `derived.box.box_note` says box is not full day range. `validation` says `base_low/base_high` must be derived. I will estimate based on 5-day avg range 343 pts. Center ~23920. +/- 170 -> 23750 - 24090. But spot is 24659 (intraday today). Target date is Nov 6. Reference close for prediction is `derived.open_bias.hk_reference_close` = 23919.5 (Nov 4 Close). Wait, `timing.cash_as_of` is 2026-11-05. `hsi_cash` is 24659 (Nov 5 intraday). `derived.open_bias.hk_reference_close` is 23919.5 (Nov 4 Close). The prediction is for Nov 6 Open vs Nov 5 Close? Or Nov 6 Open vs Nov 4 Close?
    `timing.target_date`: 2026-11-06. `timing.reference_date`: 2026-11-05. `timing.last_trade_date`: 2026-11-04.
    `validation.notes`: "採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤".
    So prediction is for **Nov 6 Open** vs **Nov 5 Close (which is not final yet)**.
    However `derived.open_bias.hk_reference_close` = 23919.5 (Nov 4 Close).
    `futures.hsi_cash.last` = 24659 (Nov 5 12:05).
    This is tricky. The program uses Nov 4 Close as reference for `derived` calculations (ADR discount, etc). But the actual gap for Nov 6 will be vs Nov 5 Close.
    I must use `derived.open_bias.hk_reference_close` (23919.5) for consistency with `derived` calculations (gap_range, box_low/high).
    `derived.box.ref_close` = 23919.5.
    `derived.box.box_low` = 23748, `box_high` = 24091.
    `gap_range` should be relative to 23919.5.
    NQ Fut -1.03% (28273 vs 28566). HSI Beta ~0.5. 23919 * 0.5 * -1.03% ~ -123 pts. A50 -0.79%. Gap range -150 to -50.
    Let's set `gap_range=-150~-50`.

    `base_low`/`base_high`: Full day range for Nov 6. 5-day avg range 343 pts. VIX Fut up slightly. Est 350 pts. Center 23920. Range 23745 - 24095. Close to Box.
    `prob`: Probability of base case (Intraday path). Intraday = Low Open High Walk (35%). So prob=0.35? Or `prob` = `path_probs[intraday]`. The instruction says `prob` = baseline scenario that path's probability. Baseline intraday path is Low Open High Walk (35%). So `prob=0.35`.
    `key_signal`: Must be from allowed list. `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`. Since not pre-open, `night_futures`/`basis` prohibited. I'll use `nq_futures` (primary driver) or `adr_ext`. `nq_futures` is good.

    **Structured Prediction Line:**
    【預測】direction=低開; gap_range=-150~-50; intraday=低開高走; path_probs=高開高走:0.05,高開低走:0.20,低開高走:0.35,低開低走:0.25,區間震盪:0.15; reversal_prob=0.55; osc_prob=0.15; base_low=23745; base_high=24095; prob=0.35; key_signal=nq_futures

    Check constraints:
    - `reversal_prob` = High Open Low Walk + Low Open High Walk = 0.20 + 0.35 = 0.55. OK.
    - `osc_prob` = 0.15. OK.
    - `path_probs` sum = 1.0. OK.
    - `direction` = 低開 (Low Open High Walk + Low Open Low Walk = 0.60 > 0.5). OK.
    - `intraday` = 低開高走 (Highest single path). OK.
    - `gap_range` relative to 23919.5. OK.
    - `base_low`/`base_high` full day range. OK.
    - `key_signal` valid. OK.

Now I will write the report module by module.