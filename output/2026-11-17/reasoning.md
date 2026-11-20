The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-17 00:31 UTC (08:31 HKT)
- hk_phase: pre_open
- us_phase: us_afterhours (19:31 ET)
- ah_status: live (US after-hours still in progress)
- target_date: 2026-11-17 (today's HK open)
- is_pre_open: true

**Key Market Data:**
- US indices: DJI -1.41%, SPX -1.92%, IXIC -2.49% (regular close Nov 16)
- US futures (08:30 HKT Nov 17): ES +0.05%, NQ +0.10%, YM -0.06%, VIX futures -1.52%, A50 -0.29%
- US after-hours (live snapshot 19:31 ET): Most megacaps slightly up (AAPL +0.13%, MSFT +0.05%, GOOGL +0.16%, AMZN +0.29%), NVDA -0.12%, META -0.34%, TSLA -0.06%. KWEB +0.23%, FXI +0.12%.
- ADR discounts (regular): Tencent -0.51%, BABA -1.41%, Meituan -0.92%, JD -0.05%, BIDU -3.63%, NTES -1.21%. PDD no HK ref.
- ADR after-hours discounts: BABA -1.0% (improved), JD -0.27% (widened), BIDU -3.65% (widened), NTES -1.21% (flat).
- HSI futures (02:57 HKT Nov 17): 23656.4 vs HSI cash 23753.84 (basis -97.44, discount)
- Southbound (Nov 16): Net outflow -42.27B RMB (SH -13.34, SZ -28.93), 1 day outflow streak.
- Asia markets (live): Nikkei -1.0%, KOSPI -1.64% (both intraday), TWII +1.35% (closed Nov 13).
- A-shares: SH -0.87%, SZ -2.53%, ChiNext -4.37%.
- CBBC street (Nov 16): Bull 52.2% vs Bear 47.8%. Bull heavy 23400-23499 (696), Bear heavy 24400-24499 (1109). 6-day trend: bull flat, bear up 4.6%.
- CCASS diff (Nov 13 -> Nov 16): Notable China Clearing (A00003) +22.13M shares in BABA (+2.24%), -82.15M in ICBC (-0.28%). HSBC (C00019) +69.28M in ICBC (+0.28%).
- Derived signals:
  - open_bias: implied_gap_pts -97.4 (night futures vs prior cash close)
  - box: oscillation_score 1, box_low 23640, box_high 23867
  - structure: bull_heavy 23400-23499 (304 pts below spot), bear_heavy 24400-24499 (696 pts above). Attack bear 24300-24399 (596 pts), attack bull 23500-23599 (204 pts).
  - reversal_risk_score: 3 (high)
  - reversal_clues: ADR common delta +0.043pp (flat), US megacap regular vs AH opposite, NQ +0.1% vs ADR AH -1.53% divergence, prior day high-open-high-walk, implied gap 0.43x avg range (<0.5), bear street up/bull down, rates curve normal.
  - ladder: resistances 23867 (box top), 24055 (MA5), 24145 (MA10), 24350 (bear attack). Supports 23640 (box bot), 23595 (5d low), 23550 (bull attack), 23450 (bull heavy).
  - retail_proxies: crowd "偏多" (cbbc bull, south bear, li_etf bull -> 2 bull 1 bear). Contrarian "偏空".

**Prediction Construction:**
- Direction: implied gap -97 pts -> 低開 (low open). But box oscillation_score 1 (<2), reversal_risk 3 (>=2). 
- Path probs: Need 5 paths summing to 1.0.
  - Low open likely (gap -97). 
  - Reversal risk high (score 3) -> 低開高走 (low open high walk) and 高開低走 (high open low walk) probabilities elevated.
  - But open_bias votes: up 4, down 2 (from derived.open_bias.open_votes). Wait, derived.open_bias.open_votes shows up:4, down:2, balance:2. But implied_gap_pts is -97.4. The votes might be from different signals (ES, NQ, A50, ADR, KWEB, FXI). ES +0.05, NQ +0.1, A50 -0.29, ADR discount mean -1.288, ADR AH -1.532, KWEB +0.23, FXI +0.12. Mixed.
  - However, night futures (HSI futures) at 23656 vs cash 23753 = -97 pts discount. A50 -0.29%. This suggests low open.
  - Let's check derived.open_bias.implied_gap_pts: -97.4. Note says "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向". So low open expected.
  - Reversal clues: 6 items. Score 3.
  - Box oscillation_score 1 (not >=2).
  - So trend bias: low open. Reversal risk high -> 低開高走 probability significant. 低開低走 also possible. 高開低走 less likely but possible if gap fills. 高開高走 unlikely. 區間震盪 possible but score low.
  - Let's assign probs:
    - 低開高走: 35% (reversal up)
    - 低開低走: 30% (trend continuation down)
    - 高開低走: 15% (gap up then reverse - less likely given futures)
    - 高開高走: 5% (unlikely)
    - 區間震盪: 15% (box score 1, but gap -97 is 0.43x avg range, could chop)
    Sum = 100%.
  - reversal_prob = 高開低走 + 低開高走 = 15+35 = 50% (0.50).
  - osc_prob = 區間震盪 = 15% (0.15).
  - base_low/base_high: derived.box.box_low 23640, box_high 23867? No, base_low/base_high are full day range estimates. The instruction says base_low/base_high must be derived from 5d avg range * VIX factor. But derived doesn't give base_low/base_high directly. It gives box_low/box_high. The prediction line requires base_low and base_high. I need to estimate or use derived.ladder? The instruction: "base_low/base_high 是預計全日區間... 必須注明推導". I'll calculate: 5d avg range 227 pts. VIX futures 20.79 (elevated). Maybe +/- 250 pts from open? Open ~23656 (futures) or 23753 (cash)? Target date open predicted ~23656. Range 23400-23900? Let's use 23400 and 23900 approx. But must be consistent with derived.ladder extremes? Ladder resist 24350, support 23450. That's wide. I'll set base_low 23400, base_high 23950.
  - prob: baseline scenario probability. Which is baseline? Usually intraday direction. If intraday = 低開高走 (35%), prob=0.35? Or direction probability? The schema says `prob` = baseline scenario that path's probability. `intraday` field is the path name. So `prob` = path_probs[intraday]. If intraday=低開高走, prob=0.35.
  - key_signal: must be from allowed list. Since is_pre_open=true, can use night_futures, basis, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut, nq_futures, es_futures, a50_futures. I'll use night_futures (HSI futures discount) as primary.

**Structured Prediction Line:**
【預測】direction=低開; gap_range=-120~-40; intraday=低開高走; path_probs=高開高走:0.05,高開低走:0.15,低開高走:0.35,低開低走:0.30,區間震盪:0.15; reversal_prob=0.50; osc_prob=0.15; base_low=23400; base_high=23950; prob=0.35; key_signal=night_futures

Wait, gap_range: implied gap -97.4. Range -120 to -40 seems reasonable.
Direction: 低開 (since gap negative).
Intraday: 低開高走 (highest single prob).
Reversal_prob = 0.15+0.35 = 0.50.
Osc_prob = 0.15.
Base_low/base_high: estimated.
Prob = 0.35 (prob of intraday path).
Key_signal = night_futures.

Now write the 11 modules.

**Module 1: 隔夜美股盤後分析**
- US indices regular close: DJI -1.41%, SPX -1.92%, IXIC -2.49% (Nov 16).
- Sectors: Tech -3.24%, Energy -1.96%, Financials -0.85%, Cons Staples +0.27%, Utilities +0.18%.
- Megacaps: NVDA -4.12%, GOOGL -4.07%, BABA -3.98%, AMZN -3.34%, META -2.38%, TSLA -2.69%, MSFT -1.12%, AAPL -0.98%.
- After-hours (live at 19:31 ET): Most up slightly. NVDA -0.12%, AAPL +0.13%, MSFT +0.05%, GOOGL +0.16%, AMZN +0.29%, META -0.34%, TSLA -0.06%. KWEB +0.23%, FXI +0.12%.
- Futures (08:30 HKT): ES +0.05%, NQ +0.10%, YM -0.06%, VIX futures -1.52%, A50 -0.29%.
- Transmission: US regular session weak, but after-hours stabilizing. Futures mixed (ES/NQ slightly up, A50 down). VIX futures down. Suggests cautious start for Asia.

**Module 2: 宏觀與資產**
- Yields: 10Y 5.121%, 5Y 4.935%, 3M 4.125%. 10Y-3M +99.6bp (positive, not inverted). 2Y missing.
- DXY: 103.586 (+0.17%, as of Nov 16).
- WTI: 85.29 (-0.5%). Gold: 3857.79 (+0.12%).
- VIX spot: 22.91 (+18.7%, suspect). VIX futures: 20.79 (-1.52%). Use futures.
- VHSI: 暫缺.

**Module 3: ADR 盤前折價**
- Regular discounts: Tencent -0.51%, BABA -1.41%, Meituan -0.92%, JD -0.05%, BIDU -3.63%, NTES -1.21%. Mean -1.29% (7 stocks). Common 4 (BABA, JD, BIDU, NTES) mean -1.575%.
- After-hours: BABA -1.0% (improved +0.41pp), JD -0.27% (widened -0.22pp), BIDU -3.65% (widened -0.02pp), NTES -1.21% (flat). Common 4 AH mean -1.532%. Delta +0.043pp (basically flat).
- Tencent/Meituan OTC no AH.
- KWEB AH +0.23%, FXI AH +0.12%.
- Conclusion: Discounts largely stable, BABA improved notably.

**Module 4: 夜期與期指**
- HSI futures 23656.4 (02:57 HKT Nov 17) vs HSI cash 23753.84 (Nov 16 close). Basis -97.44 (discount).
- OI: 暫缺.
- Implied gap -97 pts -> low open bias.

**Module 5: 南向資金**
- Nov 16: Net outflow -42.27B RMB (SH -13.34, SZ -28.93). 1 day streak outflow.
- History: volatile, recent Nov 12 +58.46, Nov 13 +23.33, Nov 16 -42.27.

**Module 6: 權重板塊速覽**
- Tech/Internet: US tech -3.24%, ADR discounts stable/wider, KWEB AH +0.23%. Expect weak open, watch for bounce.
- Financials: US fin -0.85%, HSBC +0.43%, banks strong yesterday (CCB +1.71%, ICBC +2.15%, BoC +1.51%). Resilient.
- Energy: US energy -1.96%, CNOOC +1.23%. Mixed.
- Property: No direct data, but China policy support backdrop.
- Consumption: Meituan +2.51%, Anta +1.96%. Relative strength.

**Module 7: 港股今日焦點**
- Asia: Nikkei -1.0% (intraday 00:29 UTC), KOSPI -1.64% (intraday 00:30 UTC), TWII +1.35% (closed Nov 13).
- A-shares: SH -0.87%, SZ -2.53%, ChiNext -4.37% (weak).
- Focus: US tech selloff spillover, A-share weakness, southbound outflow, HSI futures discount.

**Module 8: CCASS 核心權重持倉變動**
- Diff Nov 13 -> Nov 16.
- 0700: HSBC +3.45M, Citibank -2.21M, GS +1.59M, SCB -1.31M, MS -1.19M, UBS +0.34M.
- 9988: Citibank -22.98M, China Clearing A00003 +22.13M (+2.24%), A00004 -10.43M, UBS -6.18M, SCB -5.41M.
- 3690: Citibank -12.59M, UBS +7.54M, China Clearing A00003 +6.90M, SCB +1.99M, GS +1.76M, HSBC -1.63M.
- 00005: BNP +2.42M, HSBC +0.48M, SCB +0.25M, A00004 -0.17M, A00003 +0.15M, Citibank -0.09M.
- 0939: Citibank -26.02M, A00003 +14.94M, SCB -14.10M, BoCHK -4.58M, A00004 +4.00M, HSBC -2.58M.
- 1398: A00003 -82.15M (-0.28%), HSBC +69.28M (+0.28%), SCB +13.17M, UBS +11.54M, Citibank +9.40M, A00004 +4.69M.
- 0941: BNP +2.00M, SCB +1.27M, A00003 +1.04M, BoCHK -0.88M, UBS -0.58M, HSBC +0.42M.
- 2318: Citibank +8.58M, HSBC -6.23M, A00004 +1.55M, UBS -0.91M, BNP +0.53M, SCB +0.31M.
- Key: China Clearing (Southbound) net buying in BABA (+22M), ICBC (-82M), CCB (+15M). HSBC custody net buying in ICBC (+69M).

**Module 9: 牛熊證街貨分布分析**
- Nov 16: Bull 52.2% vs Bear 47.8%.
- Bull heavy: 23400-23499 (696). Bear heavy: 24400-24499 (1109).
- 6-day trend (old->new): Bull 8857 -> 8792 (-0.7%, flat). Bear 7710 -> 8066 (+4.6%, up).
- Attack bull: 23500-23599 (629.6, 204 pts below spot). Attack bear: 24300-24399 (602.8, 596 pts above).
- Dist to bull heavy: 304 pts. Dist to bear heavy: 696 pts.
- Risk: Bear street rising, bull heavy below spot (support), bear heavy above (resistance).

**Module 10: 關鍵支持/阻力位**
- From derived.ladder:
  - Resist: 23867 (box top, +113), 24055 (MA5, +301), 24145 (MA10, +391), 24350 (bear attack, +596).
  - Support: 23640 (box bot, -114), 23595 (5d low, -159), 23550 (bull attack, -204), 23450 (bull heavy, -304).

**Module 11: 開盤預測總結**
- Target date: 2026-11-17.
- Five paths with probs, conditions, signals, invalidation.
- Final prediction line.

Now write the response in Traditional Chinese, Markdown, with ## N. headers. Ensure no field paths in text, use Chinese descriptors. Reference data with (field) notation.

Let's draft.