The user wants a pre-market briefing for Hong Kong stocks based on the provided market data. I need to follow the strict structure of 11 modules (though module 8 is retired), with conclusions first, then data support. I must use only the provided data, reference fields in parentheses, and not fabricate numbers. The output must be in Traditional Chinese, professional, concise, with Markdown formatting.

Let me analyze the data and structure the response.

First, note the timing: collected at 2026-11-25 10:35 UTC (18:35 HKT), hk_phase is post_close, target_date is 2026-11-26 (next trading day). US market is in pre-market (us_phase: us_pre). The briefing is for the next trading day (2026-11-26) open.

I'll go through each module.

## 1. 隔夜美股盤後分析
US indices: DJI +0.85%, SPX -0.50%, IXIC -1.48% (regular close). Sectors: Tech (XLK) -3.26% regular, -3.88% pre-market; Financial (XLF) +0.83% regular, -0.21% pre-market; Energy (XLE) +0.97% regular, -0.36% pre-market; Healthcare (XLV) +2.95% regular, +0.27% pre-market. Megacaps: NVDA -5.86% regular, -5.12% pre-market; AAPL +1.43% regular, -0.76% pre-market; MSFT +0.74% regular, -1.88% pre-market; GOOGL -1.08% regular, -3.06% pre-market; AMZN -1.21% regular, -3.25% pre-market; META -1.30% regular, -1.98% pre-market; TSLA -0.20% regular, -2.75% pre-market.
US futures: ES -1.52%, NQ -2.52%, YM -0.79%, VIX futures +7.0%, A50 -0.24%.
Timing: us_phase = us_pre (美股盤前進行中), ah_status = pre_session (尚未進入盤後). So we are in US pre-market. The "after_hours" data for stocks are actually pre-market quotes (window: pre_market). Must describe as "盤前" not "盤後".
Transmission to Asia: US futures point lower (ES -1.52%, NQ -2.52%), VIX futures up 7% indicating risk-off. A50 down -0.24%. Negative for Asia open.

## 2. 宏觀與資產
Yields: 10Y 4.904%, 5Y 4.712%, 3M 4.168%. 10Y-3M spread +73.6bp (positive, not inverted). 2Y missing. DXY 103.81 (-0.49%), WTI 81.49 (-0.68%), Gold 3557.28 (-0.94%). VIX 26.36 (as of 2026-11-24, suspect? note says dropped partial bar 2026-11-25, took previous close). VIX futures 25.658 (+7.0%). VHSI 暫缺.

## 3. ADR 盤前折價
ADR rows: Tencent (OTC, no AH) regular discount +1.36%; Alibaba regular +2.38%, AH (pre-market) -0.41%; Meituan (OTC) regular +5.72%; JD regular +0.52%, AH -0.38%; BIDU regular +2.50%, AH -0.13%; NTES regular -0.31%, AH -1.73%; PDD no HK ref.
Regular vs AH: Alibaba discount narrowed from +2.38% to -0.41% (AH), JD from +0.52% to -0.38%, BIDU from +2.50% to -0.13%, NTES from -0.31% to -1.73%. Tencent and Meituan no AH. Overall ADR discount widened in pre-market (AH mean -0.662% vs regular +2.028% for 4 common names). Use KWEB/FXI for direction: KWEB pre-market -2.51%, FXI -2.22%.

## 4. 夜期與期指
HSI futures 21902, cash 21966.01, basis -64.01 (futures discount). Futures volume 55183. OI 暫缺. Futures down -0.1% vs prev 21923. Cash down -1.14%. Basis negative (discount) suggests futures pricing lower open.

## 5. 南向資金
Latest (2026-11-25): total net inflow +64.34億 (SH +40.1, SZ +24.24). History shows 2-day inflow streak (+62.03 on 24th, +64.34 on 25th). Positive.

## 6. 權重板塊速覽
Tech: ADR discount widening, US tech down, KWEB/FXI down → weak.
Financials: Banks mixed, HSBC -1.53%, CCB -0.39%, ICBC -0.33%. Southbound inflow supportive.
Energy: CNOOC -1.06%, oil down -0.68% → weak.
Property: Not in data but likely weak.
Consumption: Meituan -4.28% (ADR discount +5.72% regular but HK -4.28%), Anta +0.62%. Mixed.

## 7. 港股今日焦點
Asia indices: Nikkei -2.78%, KOSPI -6.16%, TWSE -4.80% (all closed 2026-11-25). A-shares: SH -2.03%, SZ -3.24%, ChiNext -4.19%. All down sharply. HK stocks: Tencent -1.23%, Alibaba -1.22%, Meituan -4.28%, JD +3.35%, BIDU -2.72%, Xiaomi +0.23%, HSBC -1.53%, banks mixed. Focus: tech weakness, Meituan sharp drop, southbound inflow supportive but may not offset global risk-off.

## 9. 牛熊證街貨分布分析
cbbc_street: bull heavy 21900-21999 (1244.6), bear heavy 23200-23299 (758.3). Spot 21966. Bull total 4865.9, bear total 2193.2. Bull 6-day trend down -25.3%, bear down -7.7%. Attack bear target 22800-22899 (646.4, 884 pts above), attack bull target 21800-21899 (1204.9, 116 pts below). Bull heavy band close (16.5 pts below), bear heavy far (1283.5 pts above). Immediate support at bull heavy band, resistance at bear attack target.

## 10. 期權與大戶持倉
HKEX options: IV data for HSI, PHS, MHI, TCH, ALB across 3 dates (20,23,24 Nov). ATM IV around 21-25%, skew 3-4%. Participant data: 2 weeks (Nov 9-13, Nov 16-20). Long/short OI changes: Participant 1 long +6.33pp, short +4.41pp (market maker/hedge). Spread changes. Anonymous, weekly, only HSI futures. IV is risk pricing not directional.

## 11. 開盤預測總結
Target date: 2026-11-26 (Thursday). Derived: open_bias implied_gap_pts null (not pre-open), box 21760-22172, oscillation_score 0, reversal_risk_score 3 (high). Reversal clues: ADR discount widened 1.94pp same-caliper, prior day high-open-low-close pattern, spot near bull heavy band (17 pts), VIX futures up 7%, rates curve normal. Five paths:
- High-open-high: low prob (futures down, ADR AH negative)
- High-open-low: moderate (reversal risk high, prior day pattern, bull heavy nearby)
- Low-open-high: moderate (southbound inflow, bear heavy far, futures may stabilize)
- Low-open-low: high (futures down, global risk-off, A-shares crashed)
- Range-bound: low (oscillation_score 0, but box narrow 412 pts vs 5-day avg range 412 pts, volume near avg).

Probabilities: need to sum to 100%. Given reversal_risk_score 3, high-open-low and low-open-high elevated. Let's assign: High-open-low 25%, Low-open-high 20%, Low-open-low 35%, High-open-high 10%, Range-bound 10%. But must add to 100. Let's do: High-open-low 25%, Low-open-high 20%, Low-open-low 30%, High-open-high 15%, Range-bound 10% = 100%.

Key levels: box 21760-22172, ladder resistances 22172 (box top), 22364 (MA5), 22850 (bear attack), 23002 (MA10); supports 21950 (bull heavy), 21916 (5d low), 21850 (bull attack), 21760 (box bottom).

Now produce the briefing with proper formatting.