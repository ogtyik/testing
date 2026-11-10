The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate numbers, only interpret given data. I need to pay attention to the specific rules about terminology, data citation format, and the final prediction line.

Let me analyze the data first:

**Timing Context:**
- Collected: 2026-11-10 02:18 UTC (10:18 HK time)
- HK phase: intraday (market is open)
- US phase: us_closed (US market closed, data is from previous trading day)
- Target date for prediction: 2026-11-11 (next trading day)
- Is pre-open: false (so this is intraday collection, predicting next day's open)
- AH status: settled (US after-hours finalized)

**Key Data Points:**

1. **US Market (Nov 9 close):**
   - DJI: +2.15% (52,389.75)
   - SPX: +2.35% (7,549.94)
   - IXIC: +2.74% (25,253.14)
   - Mega caps mixed: NVDA -4.27% (but AH +1.02%), AAPL +2.43%, MSFT +2.75%, META +5.12%, TSLA +5.54%
   - Sectors: Tech XLK flat regular, AH +0.06%; Financial XLF flat, AH +0.02%; Energy XLE flat, AH -0.11%

2. **US Futures (as of 10:17 HK time Nov 10):**
   - ES: +0.15% (7,585.8)
   - NQ: +0.10% (28,042.85)
   - YM: +0.26% (52,634.34)
   - VIX Futures: -0.57% (19.895)
   - A50: +0.15% (12,925.57)

3. **Rates/Assets:**
   - 10Y: 4.864%, 5Y: 4.659%, 3M: 4.035%
   - 10Y-3M spread: +82.9bp (positive, not inverted)
   - WTI: -0.53% (86.39)
   - Gold: +0.41% (4,131.44)
   - VIX spot: 19.92 (suspect, -22.31% single day)
   - DXY: -0.6% (101.68)

4. **ADR (Nov 9 close vs HK ref close Nov 9):**
   - Tencent (OTC, no AH): Regular discount -0.63%
   - Alibaba: Regular -1.23%, AH -1.03% (improved)
   - Meituan (OTC, no AH): Regular -0.18%
   - JD: Regular -0.90%, AH -0.92% (slightly worse)
   - Baidu: Regular +1.20%, AH +1.13% (slightly worse)
   - NetEase: Regular +0.28%, AH +0.55% (improved)
   - PDD: No HK counterpart
   - Common 4 (BABA, JD, BIDU, NTES): Regular avg -0.16%, AH avg -0.07% → delta +0.094pp (basically flat)

5. **HK Futures (Nov 10 10:16:50 - likely day session close):**
   - HSI Futures: 24,477.96 (-0.07%)
   - HSI Cash: 24,479.81 (+0.13%)
   - Basis: -1.85 (suspect, futures < cash)
   - OI: unavailable

6. **Southbound (Nov 9):**
   - Net buy: +18.56bn RMB (Shanghai +10.49, Shenzhen +8.07)
   - 2-day inflow streak
   - History shows volatile flows, recent large outflow Nov 5 (-213bn), then inflow Nov 6 (+24bn), Nov 9 (+18.56bn)

7. **Global Asia (Nov 10 02:16-02:17 UTC - INTRADAY):**
   - Nikkei: +2.96% (60,516.76) - INTRADAY
   - KOSPI: +4.53% (5,246.20) - INTRADAY
   - Taiwan: -4.51% (39,701.64) - CLOSED (Nov 6 data)
   - A-shares: SH +0.2%, SZ +0.81%, ChiNext +1.57%

8. **HK Stocks (Nov 10 intraday):**
   - Tencent: -0.53% (416.2)
   - Alibaba: -3.44% (101.0)
   - Meituan: +1.66% (76.4)
   - JD: -2.23% (109.8)
   - Baidu: +1.72% (79.85)
   - Xiaomi: +1.00% (30.4)
   - HSBC: +2.91% (141.3)
   - Banks mixed

9. **CBBC Street (Nov 9 close):**
   - Bull 53.5% : Bear 46.5%
   - Bull heavy: 23500-23599 (735.7)
   - Bear heavy: 24900-24999 (874.7)
   - 6-day trend: Bull increasing (+10.6%), Bear decreasing (-20.6%)
   - Attack bear: 24900-24999 (470 pts above spot)
   - Attack bull: 23900-23999 (530 pts below spot)

10. **CCASS:** No diff (missing), only static snapshot Nov 9

11. **Derived Signals:**
    - Open bias: US megacap close +2.24%, AH +0.21%; ES +0.15%, NQ +0.10%, A50 +0.15%
    - ADR common delta: +0.094pp (flat)
    - Last day (Nov 9): High open low walk (gap +144, close -177 vs open)
    - Box: oscillation_score 2 (range shrinking, volume shrinking)
    - Box range: 24,245 - 24,652 (open box, not full day)
    - Structure: Bear heavy closer (470 pts) than bull heavy (930 pts)
    - Flow: Southbound 2-day inflow, 5d sum +30.88bn
    - Technicals: HSI +4.51% 5d, spot 1.01% above MA5
    - Retail proxies: CBBC bullish, South bullish, LI ETF bearish → Crowd bullish, Contrarian bearish
    - Reversal risk score: 3 (high)
    - Reversal clues: ADR flat, US regular/AH same direction, NQ vs ADR AH divergence, basis suspect, prior day high-open-low-walk, range/volume contraction, bull street increasing/bear decreasing, rates curve normal
    - Ladder: Resistances: Box top 24,652, 5d high 24,872, Bear heavy 24,950; Supports: Box bottom 24,245, MA5 24,235, Bull attack 23,950, MA10 23,696
    - Rates curve: 10Y-3M +82.9bp (not inverted), 2Y missing

Now I need to write the 11 modules. Since `is_pre_open=false` and `hk_phase=intraday`, the prediction target is **next trading day (2026-11-11)**. I must phrase everything as "next trading day" not "today".

Let me structure each module:

## 1. 隔夜美股盤後分析
- US closed, data is Nov 9 final. AH settled.
- Indices all up strongly.
- Mega caps: NVDA down big but AH up; others up.
- Futures (ES/NQ/YM) slightly up in Asian session (Nov 10 10:17 HK time).
- VIX futures down.
- Transmission: Positive for Asia open.

## 2. 宏觀與資產
- Yields: 10Y 4.86%, 5Y 4.66%, 3M 4.03%. 10Y-3M +82.9bp (steep, not inverted). 2Y missing.
- DXY down 0.6% (101.68).
- WTI down 0.53%, Gold up 0.41%.
- VIX spot suspect, use VIX futures 19.895 (-0.57%).
- VHSI unavailable.

## 3. ADR 盤前折價
- List each: Tencent (OTC, no AH) -0.63%; Alibaba reg -1.23% → AH -1.03% (improved); Meituan (OTC) -0.18%; JD reg -0.90% → AH -0.92%; Baidu reg +1.20% → AH +1.13%; NetEase reg +0.28% → AH +0.55%.
- Common 4 avg: reg -0.16% vs AH -0.07% → delta +0.09pp (flat).
- KWEB AH +0.21%, FXI AH +0.06%.
- Overall: ADR discount narrowed slightly in AH, supportive.

## 4. 夜期與期指
- HSI futures 24,477.96 vs cash 24,479.81 → basis -1.85 (backwardation, but suspect as futures timestamp 10:16 likely day close).
- OI unavailable.
- Since intraday, basis is just current basis, not overnight gap indicator.

## 5. 南向資金
- Nov 9: Net inflow +18.56bn RMB (2nd consecutive day).
- 5-day sum +30.88bn.
- Volatile history but recent trend positive.

## 6. 權重板塊速覽
- Tech: US tech up, ADR mixed (BABA down, Tencent flat, Meituan up). HK intraday: Tencent -0.5%, BABA -3.4%, Meituan +1.7%.
- Financials: HSBC +2.9%, banks mixed.
- Energy: CNOOC -2.1%.
- Property: Not in list but likely weak.
- Consumption: Meituan up, Anta down.

## 7. 港股今日焦點
- Asia: Nikkei +2.96% (intraday), KOSPI +4.53% (intraday), Taiwan closed (Nov 6 data -4.51%).
- A-shares: SH +0.2%, SZ +0.81%, ChiNext +1.57%.
- HK intraday: HSI +0.13% (24,479.81), tech heavyweights mixed.
- Focus: Next day open (Nov 11) direction given US futures slightly up, ADR AH improved, southbound inflow.

## 8. CCASS 核心權重持倉變動
- Status missing, no diff. Only static Nov 9 snapshot.
- Cannot determine flow direction.

## 9. 牛熊證街貨分布分析
- Nov 9: Bull 53.5% vs Bear 46.5%.
- Bull heavy 23500-23599 (735.7), Bear heavy 24900-24999 (874.7).
- 6-day: Bull +10.6%, Bear -20.6% → bullish crowding.
- Attack bear: 24900-24999 (470 pts above), Attack bull: 23900-23999 (530 pts below).
- Total OI: Bull 2,610.6 < Bear 3,691.7.

## 10. 關鍵支持/阻力位
- From derived.ladder:
  - Resistances: Box top 24,652 (+172), 5d high 24,872 (+392), Bear heavy/attack 24,950 (+470)
  - Supports: Box bottom 24,245 (-235), MA5 24,235 (-245), Bull attack 23,950 (-530), MA10 23,696 (-784)

## 11. 開盤預測總結 (for 2026-11-11)
- Five paths with probabilities.
- Derived: open_bias slightly positive (futures up, ADR AH improved), but reversal_risk_score=3, oscillation_score=2.
- Last day was high-open-low-walk.
- Box range 24,245-24,652.
- Gap range: derived says implied_gap_pts null (not pre-open), but we have futures up ~0.1-0.15%. Using beta 0.4-0.6 → ~10-15 pts? But derived.box implies box around 24,449 ±204. Since not pre-open, gap_range should be based on futures vs cash? But cash is intraday. The prediction is for NEXT day open. The futures now (10:17 HK) are for current day? Actually futures data timestamp 10:17 Nov 10, which is HK morning. For next day open, we need overnight futures movement. But we only have current futures. The derived.open_bias has es_pct 0.15, nq_pct 0.1, a50_pct 0.15. These are current futures vs prev close? The futures.prev: ES 7574.25, last 7585.8 (+0.15%). This is likely Nov 10 day session vs Nov 9 close. For Nov 11 open, we need night session. But data doesn't have night session yet. The derived.implied_gap_note says "非盤前窗口...不能當作開盤指向". So gap_range should be derived from box? The instruction says "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". And "其他模块要提外盘折算幅度时，必须写成「NQ/ES 涨跌 X%，按恒指对纳指隔夜 beta≈0.4–0.6 粗算，仅作方向参考，最终以 gap_range 为准」". Since not pre-open, I should estimate gap_range based on current futures bias? But the prediction is for next trading day. The derived.box gives box_low 24245, box_high 24652. The gap_range might be relative to today's close (24448.95)? But today isn't closed yet (intraday). The reference close is 24448.95 (Nov 9 close). The target date is Nov 11. So gap_range for Nov 11 open vs Nov 10 close? But Nov 10 close unknown. The derived.hk_reference_close is 24448.95 (Nov 9). This is confusing.

Looking at derived.open_bias.implied_gap_pts: null. And note says not pre-open window. The prediction_review shows previous prediction for Nov 10 (target_date Nov 10) with gap_range? Not shown. The derived.box is for "開盤箱体" reference close 24448.95. But that's Nov 9 close. For Nov 11 open, the reference should be Nov 10 close. However, the program sets target_date = 2026-11-11 and hk_reference_close = 24448.95 (Nov 9). This suggests the model uses last known close (Nov 9) as reference for next day (Nov 11) open, skipping Nov 10 because it's intraday? Actually timing: collected Nov 10 intraday, target_date Nov 11. The last_trade_date is Nov 9. So Nov 10 is current trading day (intraday), Nov 11 is next. The prediction is for Nov 11 open. The reference close should be Nov 10 close, but it's not known yet. The program uses Nov 9 close as proxy? The derived.box.ref_close = 24448.95 (Nov 9). The box is centered on that. But for Nov 11 open, the gap is vs Nov 10 close. However, the program might be designed to predict next day open based on last settled close when collected intraday. I'll follow derived.box for box range, and for gap_range, since not pre-open, I'll use the futures bias to estimate a small gap. But the instruction says only one gap_range in prediction line. I'll set gap_range based on ES/NQ/A50 current bias: ES +0.15%, NQ +0.10%, A50 +0.15%. HSI beta ~0.5 to NQ → ~0.05% → ~12 pts. So gap_range maybe -20 to +40? But derived.box implies box 24245-24652 around 24449. That's ±204. That's not gap, that's expected intraday range. The gap_range in prediction line is for opening gap. Since we don't have night futures, I'll assume small gap. The derived.open_bias.implied_gap_pts is null. I'll set gap_range = -50~+50 as neutral small gap. But need to be consistent with path_probs.

Let me calculate path_probs based on derived:
- Reversal risk score 3 → high reversal probability (high-open-low-walk + low-open-high-walk)
- Oscillation score 2 → oscillation probability significant
- Open votes: up 5, down 1 → bias to high open
- But last day was high-open-low-walk
- Structure: bear heavy closer (470 pts) than bull heavy (930 pts) → upside resistance
- Flow: southbound inflow (positive)
- Retail: contrarian bearish

Probabilities:
- High-open-high-walk: low, because reversal risk high, bear heavy above
- High-open-low-walk: high, because last day same pattern, reversal clues, bear heavy close
- Low-open-high-walk: moderate, if gap down then bounce to bear heavy? But bear heavy is resistance.
- Low-open-low-walk: moderate
- Oscillation: significant (score 2)

Let me assign:
- High-open-high-walk: 10%
- High-open-low-walk: 30%
- Low-open-high-walk: 20%
- Low-open-low-walk: 20%
- Oscillation: 20%
Sum = 100%
Reversal_prob = 30%+20% = 50%
Osc_prob = 20%

But derived.reversal_risk_score=3 (max 4), oscillation_score=2. So reversal_prob should be higher. Maybe:
- High-open-low-walk: 35%
- Low-open-high-walk: 15%
- High-open-high-walk: 10%
- Low-open-low-walk: 20%
- Oscillation: 20%
Reversal = 50%, Osc = 20%.

Direction: Since open_votes up 5 vs down 1, likely high open. So direction = 高開. Intraday = 高開低走 (highest single path). But oscillation also 20%. The prediction line requires direction=高開|低開|平開|區間震盪. Since open_votes strongly up, direction=高開. Intraday=高開低走 (most probable single path). prob = path_probs[intraday] = 0.30? But instruction says prob = baseline scenario that path's probability. And key_signal from allowed list. Since not pre-open, key_signal cannot be night_futures. Allowed: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. I'll use nq_futures.

Base_low/base_high: derived.box.box_low/box_high? No, base_low/base_high is full day range. Derived has base_low/base_high? Not in derived. But prediction line requires base_low, base_high. The instruction says "base_low/base_high 必须注明推导（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". Derived has avg_range_5d_pts 407.1. VIX futures 19.895. Maybe base_low = ref_close - 0.5*avg_range? But ref_close for next day unknown. Using Nov 9 close 24449 ± 204 = 24245-24653. That's the box. For full day range, maybe ±avg_range = ±407 → 24042-24856. But derived.box.box_low=24245, box_high=24652. I'll set base_low=24050, base_high=24850 approx. But need to derive from data. The derived.technicals.recent_high_5d=24871.92, recent_low_5d=23347.03. That's 5d range. Not helpful. I'll use avg_range_5d 407 pts from ref_close 24449 → 24042 to 24856. Round to 24050, 24850.

But the prediction line must match the program's expected format. The example: base_low=22850; base_high=23100. Those are tight. Maybe base_low/base_high are the box? But instruction says "base_low/base_high 是預計全日區間" and "不同於箱体上下沿". And derived.box.box_low/box_high are given. In derived, box_low=24245, box_high=24652. The example base_low=22850, base_high=23100 while box was 23152-23437. So base is wider. I'll calculate: ref_close 24449, avg_range_5d 407. Full day expected range ≈ 407 pts. So base_low = 24449 - 407/2? No, full range 407, so ±203 from close? But close unknown. Use Nov 9 close 24449. Base_low = 24449 - 203 = 24246, base_high = 24449 + 203 = 24652. That's exactly the box! But instruction says they are different. In example, box 23152-23437 (width 285), base 22850-23100 (width 250). Actually base narrower? 23100-22850=250. Box 23437-23152=285. Hmm. Maybe base is from previous close? I'll follow derived: avg_range_5d_pts=407.1. So full day range ~407 pts. Center on Nov 9 close 24449 → 24245 to 24652. That's the box. But derived.box.box_low=24245, box_high=24652. And box_note says "開盤箱体＝参考收盤 24,449 ± 0.5×近5日平均振幅（204 點）＝24,245–24,652（不是全日区間）". So box is half avg range. Full day range would be ±avg_range = ±407 → 24042 to 24856. So base_low=24042, base_high=24856. I'll use 24040, 24860.

Now gap_range: Since not pre-open, but predicting next day open vs Nov 10 close (unknown). The program might expect gap_range relative to last known close (Nov 9 24449)? But that's two days gap. The derived.implied_gap_pts null. I'll set gap_range = -100~+100 as wide uncertainty. But the example has -120~-40. I'll estimate from futures: ES +0.15%, NQ +0.10%, A50 +0.15%. HSI typically follows. So slight positive gap. Say -50 to +50. But gap_range is a range. I'll put -50~+50.

Wait, the prediction line says "gap_range=-120~-40" in example. That's a specific range. I need to output one. I'll use -80~+20 (slightly positive bias but uncertain).

Now key_signal: allowed list. Since not pre-open, cannot use night_futures. Use nq_futures (NQ futures). Or adr_ext. I'll use nq_futures.

Now write the report.

Important: Module titles must be exactly "## 1. 隔夜美股盤後分析" etc. No extra spaces.

I'll write each module with conclusion first, then data support.

For module 11, must end with the structured prediction line.

Let's start.