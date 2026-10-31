The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting and content rules outlined in the prompt.

Key constraints:
1.  **Structure**: 11 modules with `## N. Module Name` headers.
2.  **Data Usage**: Only use provided data. No fabrication. Reference fields in parentheses.
3.  **Language**: Traditional Chinese.
4.  **Specific Rules**:
    *   Conclusion first, then data support.
    *   Handle missing data ("本期數據暫缺").
    *   Timing nuances: `timing.us_phase` is `us_regular` (US market in session), `timing.is_pre_open` is false, `timing.target_date` is 2026-11-02.
    *   ADR: Compare regular vs after-hours discount. Tencent/Meituan OTC no after-hours.
    *   CCASS: Use `ccass_diff.moved` (empty here, status `same_date`).
    *   CBBC: Use `cbbc_street.history` (old->new).
    *   Prediction: 5 paths, probabilities sum to 1. Use `derived` data for signals, reversal_risk_score, box, ladder.
    *   Final structured prediction line mandatory.
    *   No field paths in text (use Chinese descriptions).
    *   VIX suspect -> use VIX futures.
    *   Rates curve: 10Y-3M positive (95.6bp), not inverted.
    *   ADR mean comparison: Use common sample (4 stocks) from `derived.open_bias.adr_common_delta`.
    *   Box vs Base range distinction.
    *   `key_signal` must be from allowed list. Since `is_pre_open=false`, cannot use `night_futures`/`basis`. Allowed: `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`.

Let's analyze the data for each module.

**Timing Context**:
*   Collected: 2026-10-31 16:15 UTC (2026-11-01 00:15 HKT).
*   `hk_phase`: `non_session`.
*   `us_phase`: `us_regular` (US market currently trading at 12:15 ET Oct 31).
*   `target_date`: 2026-11-02 (Monday).
*   `is_pre_open`: false. This means we are NOT in the pre-open window for the target date. The "overnight" data is actually the previous close (Oct 30) and current US session (Oct 31) data. The prediction is for Monday Nov 2 open.
*   `ah_status`: `settled` (Oct 30 after-hours finalized).

**Module 1: Overnight US Market**
*   Indices (Oct 30 Close): DJI -1.09%, SPX -1.82%, IXIC -2.86%.
*   Sectors: Tech (XLK) -4.89%, Energy (XLE) +1.91%, Staples (XLP) +1.41%.
*   Megacaps: All down in regular session (NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%).
*   After-hours (Oct 30 settled): Mostly up slightly (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, AMZN +0.19%, META -0.16%, TSLA +0.1%). XLK +0.43%.
*   Futures (as of 04:59:59 Oct 31 - Asian session): ES -1.88%, NQ -3.52%, YM -1.15%, VIX Fut +10.4%, A50 +0.06%.
*   US Phase: `us_regular` (currently trading Oct 31). The "regular close" in data is actually Oct 30 close. The current US session (Oct 31) is ongoing. The prompt says: "us_regular=美股正在盤中...標題與解讀要寫成「隔夜收盤＋今日盤中進行」".
*   Transmission: US futures down sharply (NQ -3.5%), VIX up, A50 flat. Negative bias for Asia open.

**Module 2: Macro & Assets**
*   Yields (Date 2026-11-01): 10Y 4.929%, 5Y 4.721%, 3M 3.973%. 2Y missing.
*   Spread 10Y-3M: +95.6bp (Positive, NOT inverted). 5Y-10Y: -20.8bp (inverted).
*   DXY: 101.88 (-0.16%), as of Oct 30.
*   WTI: 102.91 (+0.89%).
*   Gold: 3884.28 (-3.65%).
*   VIX Spot: 19.42 (+12.91%) **SUSPECT**. VIX Futures: 20.04 (+10.4%). Use Futures.
*   VHSI: N/A (write 暫缺).

**Module 3: ADR Prem/Disc**
*   Tencent (OTC): Regular Disc +0.32% (Implied 384.84 vs HK 383.6). No AH.
*   Alibaba: Regular Disc -0.95% (Implied 96.13 vs HK 97.05). AH Disc -1.0% (Implied 96.08). Discount widened slightly.
*   Meituan (OTC): Regular Disc +0.3% (Implied 71.81 vs HK 71.6). No AH.
*   JD: Regular Disc +0.32% (Implied 100.72 vs HK 100.4). AH Disc +0.2% (Implied 100.6). Premium narrowed.
*   Baidu: Regular Disc -1.04% (Implied 74.91 vs HK 75.7). AH Disc -0.83% (Implied 75.07). Discount narrowed (improved).
*   NetEase: Regular Disc +0.9% (Implied 178.28 vs HK 176.7). AH Disc +0.9% (Unchanged).
*   PDD: No HK ref.
*   Derived: `adr_discount_mean_common` (4 stocks) Regular -0.19% vs AH -0.18% -> Delta +0.01pp (Basically flat). `adr_common_n`=4.
*   KWEB AH: -0.4%. FXI AH: +0.06%.

**Module 4: Night Futures & Futures**
*   HSI Futures (Oct 31 02:58): 23330.2 (+0.18%).
*   HSI Cash (Oct 30 Close): 23294.42.
*   Basis: +35.78 (Futures premium). `basis_suspect`: false.
*   OI: 暫缺.
*   Note: `is_pre_open=false`, so this basis is just current basis, not opening gap indicator.

**Module 5: Southbound**
*   Latest (Oct 30): Net Outflow -35.6bn RMB (SH -22.61, SZ -12.98). Turnover 741.91bn.
*   History: 10 consecutive days net outflow (streak 10 days). 5-day sum -110.36bn.
*   Direction: Persistent outflow.

**Module 6: Sector Outlook**
*   Tech: US Tech -4.89% regular, +0.43% AH. NQ Fut -3.52%. ADR mixed (BABA disc widened, BIDU improved, NTES flat). HK Tech (700, 9988, 3690, 9618, 9888, 9999, 1810) mostly up Oct 30 (HSI +1.46%). Divergence: US weak, HK relatively strong Oct 30. But futures point down.
*   Financials: US Fin -0.76% reg, +0.12% AH. HK Banks (00005, 00939, 01398, 03988) up ~0.1-1.5% Oct 30.
*   Energy: US Energy +1.91%. HK CNOOC (00883) +2.9%.
*   Property: No specific HK property data in hk_stocks list, but general sentiment weak.
*   Consumption: Meituan +3.5%, Anta +4.1%, Kuaishou +1.1%.

**Module 7: HK Today Focus / Asia**
*   Asia Indices (Oct 30 Close): Nikkei -2.12%, Kospi -3.48%, TWSE -2.50%. All `session_state`: `已收盘`.
*   A-Share (Oct 30 Close): SH -1.44%, SZ -2.73%, ChiNext -4.13%.
*   HK Oct 30 Close: HSI +1.46% (23294), HSTECH +0.29% (3754.9).
*   Focus: US futures deep red, VIX up, Southbound outflow streak. HK outperformed Oct 30, risk of catch-down Monday.

**Module 8: CCASS**
*   `ccass_diff.status`: `same_date`. `moved`: empty.
*   Output: "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".
*   Static: CSDC (A00003/A00004) holdings listed for major stocks.

**Module 9: CBBC Street**
*   Date: 2026-10-30.
*   Ratio: Bull 43.2% : Bear 56.8% (Bear heavy).
*   Bull Heavy Band: 22500-22599 (1003.7). Dist to spot (23294): ~745 pts below.
*   Bear Heavy Band: 23800-23899 (986.3). Dist to spot: ~555 pts above.
*   History (Old->New): Bull: 7505 -> 7709 (+2.7%, volatile). Bear: 7329 -> 10148 (+38.5%, strict increase).
*   Interpretation: Bear street goods accumulating aggressively (resistance above), Bull goods support far below.

**Module 10: Key Levels**
*   Derived Ladder:
    *   Resistances: MA10 (23333.6, +39), 5D High (23400, +106), Box High (23437, +143), Bear Heavy (23849.5, +555).
    *   Supports: Box Low (23152, -142), MA5 (23120, -174), 5D Low (22928, -366), Bull Heavy (22549.5, -745).

**Module 11: Prediction Summary (Target: 2026-11-02)**
*   `derived.open_bias`: US Megacap Close -1.74%, AH +0.19%. ES -1.88%, NQ -3.52%, A50 +0.06%. VIX Fut +10.4%. ADR Common Delta +0.01pp (Flat). KWEB AH -0.4%.
*   `derived.box`: Oscillation Score 0. Box Low 23152, Box High 23437. Open Votes: Up 2, Down 4, Balance 2.
*   `derived.reversal_risk_score`: 3. Clues: ADR flat, Megacap Reg vs AH opposite, Prev day High Open High Run, Southbound 10d outflow, VIX Fut up, Curve not inverted.
*   `derived.structure`: Bear heavy band closer (555 pts) than Bull heavy (745 pts). Bear 6d strict up. Bull 6d not strict.
*   `derived.flow`: Southbound 10d outflow.
*   `derived.retail_proxies`: Crowd Bearish (CBBC Bear, South Outflow). Contrarian Bullish.
*   `derived.rates_curve`: 10Y-3M +95.6bp (Normal).
*   `timing.is_pre_open`: false. Cannot use `night_futures`/`basis` as `key_signal`. Must use `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`.
*   Prediction Logic:
    *   External: NQ -3.5%, ES -1.9% -> Strong negative bias. A50 flat.
    *   ADR: Flat.
    *   Southbound: Outflow (Bearish).
    *   CBBC: Bear heavy accumulating (Bearish).
    *   Reversal Risk: High (Score 3). Prev day High Open High Run -> Risk of High Open Low Walk (Reversal) or Low Open Low Walk.
    *   Box Score 0 -> Low oscillation prob.
    *   Probabilities:
        *   High Open High Walk: Low (External very weak).
        *   High Open Low Walk: Moderate (Reversal risk high, but external gap likely negative so high open unlikely unless gap up then fade? Wait, NQ -3.5% implies Low Open. High Open Low Walk requires High Open. Unlikely).
        *   Low Open High Walk: Moderate (Contrarian, Southbound oversold? But streak 10 days strong. VIX up).
        *   Low Open Low Walk: High (Trend continuation down, external weak, southbound outflow, bear CBBC).
        *   Range Bound: Low (Box score 0, volume not shrinking, range expanding).
    *   Let's estimate probs:
        *   High Open High Walk: 5%
        *   High Open Low Walk: 10% (Gap up unlikely but possible if US turns around in last hour? US is in session now. But futures are down. Low prob).
        *   Low Open High Walk: 25% (Oversold bounce, contrarian).
        *   Low Open Low Walk: 50% (Momentum down).
        *   Range Bound: 10%.
        *   Sum = 100%.
    *   Reversal Prob = High Open Low Walk + Low Open High Walk = 10% + 25% = 35% (0.35). Derived reversal_risk_score 3 suggests elevated.
    *   Osc Prob = 10% (0.10). Derived oscillation_score 0.
    *   Direction: 低開 (Low Open).
    *   Intraday: 低開低走 (Low Open Low Walk) highest prob.
    *   Gap Range: NQ -3.52%, ES -1.88%. HSI Beta ~0.5. HSI Close 23294. NQ drop ~1000 pts (3.5%). HSI drop ~1.75% ~ 400 pts. ES drop ~145 pts (1.9%). HSI drop ~0.95% ~ 220 pts. Average ~300 pts. Gap Range: -350 to -150. Let's say -300 to -100.
    *   Base Low/High: Derived says `base_low`/`base_high` not explicitly in derived but prompt asks for it in final line. `derived.box.box_low` 23152, `box_high` 23437. `ladder` supports/resistances. `derived.open_bias.implied_gap_pts` is null. `derived.box.note` says box is not full day range. `validation` says `base_low/base_high` must have derivation. I will estimate based on 5D avg range 284 pts * VIX factor. VIX Fut up 10%. Maybe +/- 300 pts from open? But open likely ~23000. Range 22700-23300.
    *   `prob` (benchmark scenario) = Intraday path prob for "低開低走" = 0.50.
    *   `key_signal`: `nq_futures` (strongest directional signal).

**Drafting the Structured Prediction Line**:
`【預測】direction=低開; gap_range=-300~-100; intraday=低開低走; path_probs=高開高走:0.05,高開低走:0.10,低開高走:0.25,低開低走:0.50,區間震盪:0.10; reversal_prob=0.35; osc_prob=0.10; base_low=22700; base_high=23300; prob=0.50; key_signal=nq_futures`

Check constraints:
*   `reversal_prob` = 0.10 + 0.25 = 0.35. OK.
*   `osc_prob` = 0.10. OK.
*   `path_probs` sum = 1.0. OK.
*   `key_signal` allowed list: `nq_futures` is allowed.
*   `direction` = 低開. OK.
*   `intraday` = 低開低走. OK.

Now write the report modules. Remember: **No field paths in text**. Use Chinese descriptions. Reference field names in parentheses for numbers.

Module 1: Title "## 1. 隔夜美股盤後分析". Note US phase `us_regular`. Write "隔夜收盤（10月30日）＋今日盤中進行（截至 12:15 ET）".
Module 2: Title "## 2. 宏觀與資產". VIX suspect note. Rates curve positive.
Module 3: Title "## 3. ADR 盤前折價". Compare regular vs AH for each. Note Tencent/Meituan OTC. Use derived common delta.
Module 4: Title "## 4. 夜期與期指". Basis +35.78. OI 暫缺. `is_pre_open=false` so no "gap fill" talk.
Module 5: Title "## 5. 南向資金". -35.6bn, 10 days streak.
Module 6: Title "## 6. 權重板塊速覽". Tech, Finance, Energy, Consumption.
Module 7: Title "## 7. 港股今日焦點". Asia indices closed Oct 30. A-share closed Oct 30. Focus for Nov 2.
Module 8: Title "## 8. CCASS 核心權重持倉變動（精簡版）". Status same_date, no diff.
Module 9: Title "## 9. 牛熊證街貨分布分析". Ratio, bands, history trends.
Module 10: Title "## 10. 關鍵支持/阻力位". Ladder data.
Module 11: Title "## 11. 開盤預測總結". Target date 2026-11-02. Five paths. Final line.

Let's write.