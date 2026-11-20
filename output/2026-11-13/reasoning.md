The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first:

**Timing**: 
- collected_utc: 2026-11-13 00:31 UTC (08:31 HKT)
- hk_phase: pre_open
- us_phase: us_afterhours (美股盤後時段進行中 19:31 ET)
- ah_status: live (盤後進行中快照)
- target_date: 2026-11-13 (today's opening)
- is_pre_open: true

**US Market (Overnight)**:
- Indices: DJI -0.36%, SPX -0.35%, IXIC -0.39% (regular close)
- Sectors: Energy +1.51% only gainer; Materials -1.28%, Industrial -0.89%, Financial -0.72% laggards
- Megacap: NVDA -4.34% (AH +1.03%), AAPL -0.14% (AH -0.03%), MSFT +0.36% (AH -0.28%), GOOGL +1.79% (AH +0.6%), AMZN +0.48% (AH +0.25%), META -0.82% (AH +0.38%), TSLA +1.69% (AH +0.47%)
- Futures: ES +0.31%, NQ +0.49%, YM +0.20%, VIX futures -1.13%, A50 +0.06%
- AH status: live (進行中快照)

**Macro/Assets**:
- Yields: 10Y 5.103%, 5Y 4.945%, 3M 4.128% → 10Y-3M +97.5bp (正斜率，未倒掛), 2Y missing
- DXY: 103.17 (+0.25%, as_of 2026-11-12)
- WTI: 88.38 (-0.41%)
- Gold: 3887.56 (+0.06%)
- VIX: 18.70 (+6.92%, as_of 2026-11-12) - spot VIX
- VIX futures: 18.745 (-1.13%)

**ADR**:
- Tencent (OTC): regular discount -1.57%, no AH
- Alibaba: regular -1.36%, AH -0.72% (narrowed)
- Meituan (OTC): regular -1.92%, no AH
- JD: regular +0.11%, AH +0.15% (slight premium)
- Baidu: regular -0.89%, AH -0.41% (narrowed)
- NetEase: regular -1.08%, AH -1.08% (unchanged)
- PDD: no HK ref
- Common 4 (BABA, JD, BIDU, NTES): regular avg -0.805%, AH avg -0.515% → delta +0.29pp (narrowing)
- USDHKD: 7.8444

**Futures (HK)**:
- HSI futures: 23901 (night session 02:39), cash close 24008.55 → basis -107.55 (discount)
- OI: unavailable

**Southbound**:
- Latest (2026-11-12): total +58.46bn RMB (SH +57.8, SZ +0.67)
- History: 2-day inflow streak (+45.72 on 11-11, +58.46 on 11-12)
- 5-day sum: +119.5bn

**Global Asia**:
- Nikkei: 61567.86 (+1.23%, 盤中未收盤 as_of 2026-11-13 00:29 UTC)
- KOSPI: 5456.22 (+2.12%, 盤中未收盤)
- TWSE: 44257.15 (+3.62%, 已收盤 as_of 2026-11-11)
- A-shares: SH -0.67%, SZ -1.68%, ChiNext -2.44% (yesterday close)

**CCASS**: missing (timeout)

**CBBC Street**:
- Ratio: Bull 53.4% : Bear 46.6% (2026-11-12)
- Bull heavy: 23500-23599 (590.3)
- Bear heavy: 24400-24499 (665.0)
- 6-day trend: Bull +19.2% (7523→8967), Bear -13.9% (9091→7830)
- Attack bear: 24400-24499 (665, dist +441pts)
- Attack bull: 23800-23899 (361, dist -159pts)

**Derived**:
- open_bias: implied_gap_pts -107.5 (night futures vs cash close)
- box: oscillation_score 2, box_low 23882, box_high 24135
- reversal_risk_score: 3
- reversal_clues: 8 items including ADR narrowing, megacap regular vs AH divergence, NQ vs ADR divergence, prior day low-open-low-walk, gap <0.5x avg range, range contraction, bull street increase/bear decrease, yield curve normal
- ladder: resistances 24074(MA10), 24135(box high), 24362(MA5), 24450(bear heavy); supports 23943(5d low), 23882(box low), 23850(bull attack), 23550(bull heavy)
- retail_proxies: crowd 偏多 (3 votes: cbbc, south, li_etf all 偏多), contrarian 偏空
- rates_curve: 10Y-3M +97.5bp 正斜率

**Prediction Review**: direction hit rate 88.9%, path hit rate 33.3%

Now I need to write the 11 modules with ## N. titles, conclusion-first, reference fields in parentheses.

Let me structure each module:

## 1. 隔夜美股盤後分析
Conclusion: 美股三大指數常規盤收跌，盤後期指普遍回升，科技權重股盤後多數反彈，對港股開盤構成正面支撐。
Details: indices, sectors, megacap regular vs AH, futures, transmission judgment.

## 2. 宏觀與資產
Conclusion: 長端美債收益率維持高位，10Y-3M 正斜率非倒掛；美元指數偏強，黃金持穩，VIX期貨回落顯示風險偏好修復。
Details: yields, DXY, commodities, VIX (spot vs futures).

## 3. ADR 盤前折價
Conclusion: 核心ADR常規盤普遍折價，盤後折溢價收窄，同口徑四檔均值由-0.81%收窄至-0.52%，顯示中概股盤後修復，利好港股科網開盤。
Details: each ADR regular vs AH, common 4 comparison, OTC notes.

## 4. 夜期與期指
Conclusion: 恒指夜期收23901，較現貨收盤貼水108點，基差偏負反映開盤低開預期，但升水幅度收窄對應外圍期指回升。
Details: futures price, basis, OI missing, directional implication.

## 5. 南向資金
Conclusion: 南向資金連續兩日淨流入，最新單日+58.5億人民幣，五日累計+119.5億，資金面偏暖支持港股企穩。
Details: latest, history, streak.

## 6. 權重板塊速覽
Conclusion: 科網板塊受ADR盤後修復與納指期指回升支撐，金融板塊受美銀股盤後企穩帶動，內房消費關注A股表現，能源板塊跟隨油價偏軟。
Details: sector mapping.

## 7. 港股今日焦點
Conclusion: 亞太市場日韓盤中顯著上漲，A股三大指數昨日收跌，港股開盤將關注外圍正面情緒傳導與內資流向博弈。
Details: global.asia session_state handling, A-share.

## 8. CCASS 核心權重持倉變動（精簡版）
Conclusion: 本期CCASS抓取失敗，無增減倉差分數據，無法判斷主力資金動向。
Details: status missing.

## 9. 牛熊證街貨分布分析
Conclusion: 牛證佔比53.4%偏多，六日牛證街貨增19.2%、熊證減13.9%，樂觀拥挤；熊證重貨帶24400-24499距現貨+441點為上破殺熊靶子，牛證重貨帶23500-23599距現貨-459點為回落殺牛支撐。
Details: ratio, heavy bands, 6-day trend, attack targets.

## 10. 關鍵支持/阻力位
Conclusion: 短線阻力看MA10 24074、箱體上沿24135、MA5 24362、熊證重貨帶24450；支撐看近5日低點23943、箱體下沿23882、牛證攻擊目標23850、牛證重貨帶23550。
Details: ladder resistances/supports.

## 11. 開盤預測總結
Need to give 5 paths with probabilities summing to ~1.0, reversal_prob, osc_prob, base_low/high, prob, key_signal.

From derived:
- open_bias: implied_gap -107.5 (low open bias)
- box: oscillation_score 2, box 23882-24135
- reversal_risk_score: 3
- reversal_clues: 8 items
- ladder: resistances/supports
- retail: crowd 偏多, contrarian 偏空
- flow: south 2-day inflow
- structure: bull heavy 23500-23599, bear heavy 24400-24499, bull 6d up, bear 6d down
- technicals: hsi_5d_change -3.18%, spot vs MA5 -1.45%

Prediction logic:
- Gap range: derived.implied_gap_pts -107.5, but with futures up, maybe -120 to -40? The prediction_review shows previous gap ranges like -250~-180 for 11-12 (actual -195). For today, NQ +0.49%, ES +0.31%, A50 +0.06%, ADR AH narrowing. But implied_gap is -107.5. I'll use -120~-40 as gap_range.
- Direction: low open (gap negative)
- Intraday: need to assess 5 paths.

Given:
- Low open bias (implied gap -107.5)
- Reversal risk score 3 (high)
- Oscillation score 2 (box range)
- Southbound inflow (positive)
- ADR AH narrowing (positive)
- Megacap regular vs AH divergence (negative for continuation)
- NQ vs ADR divergence (negative)
- Prior day low-open-low-walk (trend continuation)
- Gap <0.5x avg range (oscillation clue)
- Range contraction (oscillation clue)
- Bull street up, bear down (crowded long, reversal catalyst for high-open-low-walk but we have low open)
- Yield curve normal

For low open scenarios:
- 低開低走: trend continuation (prior day was low-open-low-walk), gap negative, but southbound inflow and ADR AH narrowing argue against
- 低開高走: reversal, supported by southbound inflow, ADR AH narrowing, gap small relative to range, oscillation score 2
- 區間震盪: oscillation_score 2, gap <0.5x avg range, range contraction, open votes up 5 vs down 1 (but that's for open direction, not intraday)

Derived.open_votes: up 5, down 1, balance 4 → suggests high open bias? But implied_gap is -107.5. Wait, open_votes might be for open direction. But implied_gap_pts is -107.5 (night futures vs cash close). Night futures 23901 vs cash 24008.55 = -107.55. But US futures are up (ES +0.31%, NQ +0.49%). There's a discrepancy. The derived.implied_gap_note says "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向". So night futures suggest low open ~108 points. But US futures suggest positive. The derived.open_bias has es_pct 0.31, nq_pct 0.49, a50_pct 0.06, but implied_gap_pts -107.5. This is because HK night session closed at 02:39 (23901) while US futures continued to rise. Since it's pre-open now (08:31 HKT), the night session is over, but US futures are up. The gap_range should reflect the current implied gap considering US futures. However, the derived.implied_gap_pts is -107.5 based on night futures. The prediction_review shows previous predictions used gap ranges like -250~-180 for 11-12 (actual -195). For today, I'll use -120~-40 as a reasonable range considering US futures up but night session down.

Let me set probabilities:
- 低開高走 (reversal): 35% - southbound inflow, ADR AH narrowing, gap small, oscillation clues
- 低開低走 (trend): 25% - prior day trend, night futures down, megacap divergence
- 區間震盪: 20% - oscillation_score 2, gap <0.5x avg range, range contraction
- 高開低走: 10% - unlikely given night futures down
- 高開高走: 10% - unlikely

Sum = 100%. reversal_prob = 高開低走 + 低開高走 = 10% + 35% = 45%. osc_prob = 20%.

But derived.reversal_risk_score 3 suggests reversal prob elevated. derived.oscillation_score 2 suggests oscillation prob elevated.

Let me adjust:
- 低開高走: 30%
- 低開低走: 25%
- 區間震盪: 25%
- 高開低走: 10%
- 高開高走: 10%
Sum=100%. reversal_prob=40%, osc_prob=25%.

But path_probs must sum to 1.0. I'll use decimals.

base_low/base_high: derived.box.box_low 23882, box_high 24135? No, base_low/base_high are full day range. derived.box.box_low/box_high are opening box. The prediction line needs base_low and base_high as full day range. From derived: avg_range_5d_pts 252.8, last_range_pts 189.5. Could estimate base_low = ref_close - 0.5*avg_range? But derived has base_low/base_high not directly given. The prediction_review shows base_low/base_high in the table? Not in the JSON. The derived has box_low/box_high for opening box. The instruction says base_low/base_high are "預計全日區間". I need to derive from avg_range_5d_pts 252.8. ref_close 24008.55. So base_low ≈ 24008 - 126 = 23882, base_high ≈ 24008 + 126 = 24135? But that's the box. Actually box is ±0.5×avg_range. Full day range might be ±1×avg_range? The instruction says "base_low/base_high 是預計全日區間". In prediction_review, for 2026-11-12, base_low/base_high not shown. I'll use box_low/box_high as base_low/base_high? No, instruction says they're different. "base_low/base_high 是預計全日區間；若要給「開盤箱體/窄幅整理區間」，直接引用程序給的 derived.box.box_low / box_high". So base_low/base_high are full day range. I'll estimate: ref_close 24008.55, avg_range_5d 252.8 → base_low = 24008 - 253 = 23755, base_high = 24008 + 253 = 24261. But let's see derived.ladder: resistances up to 24450, supports down to 23550. That's wider. I'll use 23750 and 24250 as round numbers.

prob: this is "基準情景那條路徑的概率，必須等於 path_probs[intraday]". The baseline scenario is the most probable path. If 低開高走 30% is highest, then prob=0.30. But instruction says "prob ＝ 基準情景那條路徑的概率，必須等於 path_probs[intraday]". So prob = max(path_probs). I'll set 低開高走 as baseline at 30%.

key_signal: must be from allowed list: nq_futures/es_futures/a50_futures/adr_ext/kweb/us_megacap/southbound/cbbc_bull/cbbc_bear/vix_fut. Since pre-open, can use night_futures? Instruction: "非盤前窗時禁止 night_futures/basis/夜期". But timing.is_pre_open=true, so we ARE in pre-open window. So night_futures allowed? The list doesn't include night_futures. It includes nq_futures, es_futures, a50_futures. I'll use nq_futures as key_signal.

Now write the prediction line:
【預測】direction=低開; gap_range=-120~-40; intraday=低開高走; path_probs=高開高走:0.10,高開低走:0.10,低開高走:0.30,低開低走:0.25,區間震盪:0.25; reversal_prob=0.40; osc_prob=0.25; base_low=23750; base_high=24250; prob=0.30; key_signal=nq_futures

Check reversal_prob = 高開低走 + 低開高走 = 0.10 + 0.30 = 0.40 ✓
osc_prob = 區間震盪 = 0.25 ✓
path_probs sum = 1.0 ✓

Now write the full briefing.