The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting and content rules outlined in the prompt.

Key constraints:
1.  **Structure**: 11 modules with `## N. Module Name` headers.
2.  **Data Usage**: Only use provided data. No fabrication. Reference fields in parentheses.
3.  **Language**: Traditional Chinese, professional, concise.
4.  **Specific Rules**:
    *   Conclusion first, then data support.
    *   Handle missing data explicitly ("本期數據暫缺").
    *   ADR: Compare regular vs after-hours discount. Tencent/Meituan OTC no after-hours is normal.
    *   CCASS: Only use `ccass_diff.moved`. Status is missing.
    *   CBBC: Use `cbbc_street.history` (old->new). Reference `bull_heavy`, `bear_heavy`, `attack_bear`, `attack_bull` from derived.
    *   Prediction: 5 paths, probabilities sum to 1. Structured prediction line at end.
    *   Timing: `timing.is_pre_open=false`, `target_date=2026-11-11`. This is a post-close collection predicting *next* trading day (Monday 11/11). Must phrase as "下一交易日（2026-11-11）".
    *   US Market Phase: `us_phase=us_closed`, `ah_status=settled`. US market closed, data is from previous session (Nov 9).
    *   VIX: `suspect=true`, use VIX futures.
    *   Rates Curve: `spread_10y3m_bp=82.9` (positive, not inverted). 2Y missing.
    *   ADR Mean: Use `derived.open_bias.adr_common_delta` (0.097, <0.15pp -> "基本持平"). Don't compare 7-stock regular vs 4-stock AH.
    *   Box: `derived.box.oscillation_score=2`. Box range 24353-24761. Base range different.
    *   Reversal Risk: `derived.reversal_risk_score=2`.
    *   Ladder: Use `derived.ladder` exactly.
    *   Southbound: Latest 2026-11-09 net inflow 18.56bn. Streak 2 days inflow.
    *   Futures: Night session data is same day as cash (basis suspect). Not a pre-open gap indicator.
    *   Global Asia: All "已收盤" (Nov 10 data).
    *   CCASS: Missing.
    *   LI ETF: Observation only.

Let's draft module by module.

**Module 1: 隔夜美股盤後分析**
*   Timing: `us_phase=us_closed`, `ah_status=settled`. US market closed. Data is from Nov 9 session (regular + after-hours settled).
*   Indices: DJI +2.15%, SPX +2.35%, IXIC +2.74% (regular close).
*   Sectors: Tech (XLK) flat regular, +0.06% AH. Financial (XLF) flat regular, +0.02% AH. Energy (XLE) flat regular, -0.11% AH. Cons Disc (XLY) flat regular, -0.15% AH.
*   Megacaps: NVDA -4.27% regular, +1.02% AH. AAPL +2.43% reg, -0.05% AH. MSFT +2.75% reg, -0.25% AH. GOOGL +1.18% reg, +0.69% AH. AMZN +2.94% reg, +0.04% AH. META +5.12% reg, +0.06% AH. TSLA +5.54% reg, -0.05% AH.
*   Futures (Nov 10 Asian session): ES +0.24%, NQ +0.07%, YM +0.50%, VIX Fut -0.43%, A50 +0.02%.
*   Transmission: US equities strong close, futures slightly higher in Asian hours, VIX futures down. Positive for Asia open.

**Module 2: 宏觀與資產**
*   Yields: 10Y 4.864%, 5Y 4.659%, 3M 4.035%. 10Y-3M = +82.9bp (steep, not inverted). 2Y missing.
*   DXY: 101.65 (-0.64%, as of Nov 9).
*   WTI: 85.07 (-2.05%). Gold: 4125.57 (+0.27%).
*   VIX: Spot 19.92 (suspect, -22% single day). VIX Futures 19.92 (-0.43%). Use futures.

**Module 3: ADR 盤前折價**
*   Tencent (OTC): Regular -0.48%. No AH.
*   Alibaba: Regular +1.70%, AH +1.91% (widened premium).
*   Meituan (OTC): Regular -0.63%. No AH.
*   JD: Regular -0.71%, AH -0.73% (slightly wider discount).
*   Baidu: Regular -0.31%, AH -0.38% (slightly wider discount).
*   NetEase: Regular -0.20%, AH +0.07% (flipped to premium).
*   PDD: No HK ref.
*   Derived: Common 4 stocks (BABA, JD, BIDU, NTES) regular mean +0.12% vs AH mean +0.22%, delta +0.097pp (<0.15pp) -> "基本持平". Overall 7-stock regular mean -0.105% (different sample).
*   KWEB AH +0.21%, FXI AH +0.06%.

**Module 4: 夜期與期指**
*   HSI Futures (Nov 10 16:09): 24584. Cash (Nov 10 close): 24557. Basis +27 (suspect, same day data).
*   OI: Missing.
*   Implication: Futures premium 27 pts. Since `is_pre_open=false`, this is intraday basis, not overnight gap signal.

**Module 5: 南向資金**
*   Latest (Nov 9): Net inflow 18.56bn (SH 10.49 + SZ 8.07). Turnover 648.83bn.
*   History: 2 consecutive days inflow (Nov 6 +24.15, Nov 9 +18.56). Prior Nov 5 large outflow -213.26.
*   Trend: Recent shift to inflow.

**Module 6: 權重板塊速覽**
*   Tech: US Tech strong, ADR mixed (BABA premium widen, NTES flip premium, JD/BIDU discount widen). KWEB/FXI AH up. HK Tech (700, 9988, 3690, 1810) mixed yesterday (700 -0.14%, 9988 -2.87%, 3690 +0.47%, 1810 +1.66%).
*   Financials: US Fin flat. HK Banks strong (0005 +4.37%, 0939 +0.47%, 1398 +0.06%, 3988 +0.08%).
*   Energy: US Energy -0.11% AH. HK 0883 -2.57%.
*   Property: Not directly in data, but HK stocks list has none major except maybe via index.
*   Consumption: US Cons Disc -0.15% AH. HK 2020 +0.44%, 1024 +0.56%.

**Module 7: 港股今日焦點**
*   `is_pre_open=false`, target 2026-11-11. Phrase: "下一交易日（2026-11-11）".
*   Asia Indices (Nov 10 close): Nikkei +2.87%, Kospi +4.39%, TWSE +2.52%. All closed.
*   A-Share (Nov 10 close): SH +0.08%, SZ +0.86%, ChiNext +1.46%.
*   Focus: Strong regional close, A-share resilience. HK likely supported at open. Watch US futures tonight (Sunday night) for Monday direction.

**Module 8: CCASS**
*   Status missing. "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

**Module 9: 牛熊證街貨分布分析**
*   Date Nov 9. Ratio Bull 53.5% : Bear 46.5%.
*   Bull Heavy: 23500-23599 (735.7). Bear Heavy: 24900-24999 (874.7).
*   6-day Trend (Old->New): Bull 8007 -> 8857 (+10.6%). Bear 9710 -> 7709 (-20.6%).
*   Attack Targets (from derived): Bear Attack 24900-24999 (874.7, dist +393pts). Bull Attack 23900-23999 (688.0, dist -607pts).
*   Structure Note: Single band Bear > Bull (874.7 vs 735.7). Total OI Bear > Bull (3691.7 vs 2610.6).

**Module 10: 關鍵支持/阻力位**
*   Use `derived.ladder`.
*   Resistances: Box High 24761 (+204), 5D High 24872 (+315), Bear Heavy 24949 (+393), Bear Attack 24950 (+393).
*   Supports: MA5 24441 (-116), Box Low 24353 (-204), Bull Attack 23950 (-607), MA10 23847 (-710).

**Module 11: 開盤預測總結**
*   Target: 2026-11-11.
*   Derived Inputs:
    *   Open Bias: US Megacap +2.24%, AH +0.21%. ES +0.24%, NQ +0.07%, A50 +0.02%. ADR Common Delta +0.097pp (flat). KWEB +0.21%, FXI +0.06%. VIX Fut -0.43%. Open Votes Up 6, Down 0.
    *   Box: Oscillation Score 2. Box 24353-24761. Range shrinking, Volume shrinking.
    *   Reversal Risk: 2. Clues: Prior day was High Open Low Walk (+172 gap, -64 close vs open). Vol contraction. Bull street rising, Bear falling.
    *   Structure: Bear Heavy closer (+393) than Bull Heavy (-1007). Bear Attack +393. Bull Attack -607.
    *   Flow: Southbound 2 days inflow.
    *   Technicals: Spot 24557 > MA5 24441. 5D Chg +4.38%.
*   Path Probabilities:
    *   High Open High Walk: Low prob. Needs strong follow-through. Futures mildly positive, but prior day reversal pattern warns.
    *   High Open Low Walk (Reversal): High prob. Prior day same pattern. Bull street crowded. Bear attack nearby. Reversal score 2.
    *   Low Open High Walk: Low prob. Futures not pointing down.
    *   Low Open Low Walk: Low prob.
    *   Range Bound (Oscillation): Significant prob. Oscillation score 2. Box 24353-24761. Votes balanced? No, votes Up 6 Down 0. But range/vol contraction suggests chop. Gap range derived null (not pre-open). But for prediction, we need a gap range. Since not pre-open, `implied_gap_pts` is null. However, prediction requires `gap_range`. I must estimate based on futures? Rule: "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". Since `is_pre_open=false`, the gap is unknown. But the prediction template requires it. I will use a placeholder based on current futures vs cash? Cash 24557. Futures 24584 (but that's 16:09 same day). US Futures ES 7592 vs SPX 7549 (+0.57%). NQ 28033 vs IXIC 25253 (wait, NQ is Nasdaq 100 futures, IXIC is composite. Different scaling). HSI Futures 24584 vs Cash 24557. For Monday, we look at Sunday night futures. Data is Nov 10 16:14 HKT (Nov 10 03:14 ET). US Closed. Globex reopens Sunday 18:00 ET (Mon 06:00 HKT). So gap range is truly unknown. I will set a wide neutral range or based on typical volatility. `derived.box` avg range 407. Half is ~200. I'll use -100 to +100 as neutral placeholder? But the instruction says "程序已在本节注入「派生指標 + 反轉線索 + 五條路徑證據骨架」表（derived.*）... 它是判定的输入". The `derived.open_bias.implied_gap_pts` is null. `implied_gap_note` says "非盤前窗口... 不能當作開盤指向".
    *   However, the output format *requires* `gap_range`. I must provide one. I will state "因非盤前窗口，缺口區間參考近5日平均振幅一半 ±200 點" and set range -200~+200? Or maybe -150~+150. Let's look at `derived.box.box_low/high` 24353-24761 (center 24557). That's +/- 204. That matches 0.5 * avg_range_5d (407/2=203). So gap range relative to prev close (24557) is roughly -204 to +204. I'll use -200~+200.
*   Probabilities:
    *   High Open High Walk: 10%
    *   High Open Low Walk: 30% (Reversal risk high)
    *   Low Open High Walk: 10%
    *   Low Open Low Walk: 10%
    *   Range Bound: 40% (Oscillation score 2, vol contraction, box defined)
    *   Sum = 100%.
    *   Reversal Prob = 30+10 = 40% (matches derived.reversal_risk_score 2 -> "上升").
    *   Osc Prob = 40% (matches osc_score 2).
    *   Direction: "區間震盪" (Highest single prob? 40% vs 30%). Or "高開" (High open votes 6-0). But `intraday` path is "區間震盪". `direction` in prediction line is "高開|低開|平開|區間震盪". Since open votes strongly up, direction "高開". Intraday "區間震盪".
    *   `prob` = baseline scenario prob? "prob ＝ 基准情景那条路径的概率，必须等于 path_probs[intraday]". Intraday is "區間震盪" (40% -> 0.40).
    *   `key_signal`: Must be from allowed list. `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`. Since not pre-open, `night_futures`/`basis` prohibited. I'll use `es_futures` (directional proxy) or `adr_ext`. Let's use `es_futures`.

Let's write the response.