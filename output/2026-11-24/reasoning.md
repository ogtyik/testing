The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output.

Let me analyze the data first.

Key data points:
- Timing: collected 2026-11-24 13:54 UTC (21:54 HK), hk_phase=post_close, us_phase=us_pre (US pre-market at 08:54 ET), target_date=2026-11-25 (next trading day), is_pre_open=false.
- US Market: indices show huge gains (DJI +3.01%, SPX +4.73%, IXIC +6.51%) but these are from 2026-11-23 regular close. After-hours/pre-market shows pullback: NVDA -4.79%, AAPL -0.51%, MSFT -0.61%, etc. US futures: ES -1.21%, NQ -2.08%, YM -0.59%, VIX futures +5.78%, A50 -0.45%.
- Rates/Assets: 10Y yield 4.918%, 5Y 4.728%, 3M 4.147%. Spread 10Y-3M = +77.1bp (positive, not inverted). DXY 104.32 (+0.49%). WTI 80.76 (+0.74%). Gold 3648.31 (-0.91%). VIX spot 26.62 (suspect, -25.83% single day). VIX futures 25.47.
- ADR: Tencent (OTC, no AH) regular discount +1.72%. Alibaba regular +2.60%, AH -0.12% (pre-market). Meituan (OTC) regular +3.95%. JD regular +2.25%, AH -0.41%. BIDU regular +2.62%, AH -0.55%. NTES regular +3.75%, AH +0.03%. PDD no HK ref.
- Futures: HSI futures 22176, cash 22219.65, basis -43.65 (discount). Night session futures lower.
- Southbound: 2026-11-24 net inflow +62.03bn RMB (Shenzhen +26.99, Shanghai +35.05). History shows volatility.
- Global Asia: Nikkei +3.91%, Kospi +6.32%, Taiwan +8.99% (suspect). A-shares: SH +0.27%, SZ -0.29%, ChiNext -0.05%.
- HK Stocks: Tencent -0.70%, Alibaba -1.02%, Meituan -3.31%, Xiaomi -3.71%, HSBC +0.77%, banks mixed.
- Systems: Three systems (量價, 動量, 纏論) all show "觀望" for today. Composite also 觀望. Intraday: 獵人A順做 shows 做空 with entry 22386.4, stop 22864.6, target 21191.0, RR 2.5. 30m stats limited (60 days).
- Derived: open_bias: US megacap close +8.98%, AH -1.50%; ES -1.21%, NQ -2.08%, A50 -0.45%; ADR regular mean +2.81%, AH mean -0.26% (4 stocks common); KWEB -2.99%, FXI -1.56%. Implied gap null (not pre-open). Last day close position 0.08 (near low). Box: range 22050-22389, oscillation_score 0. Reversal risk score 2 (clues: ADR divergence, prior day high-open-low-close pattern, VIX up, rates curve normal). Retail proxies: CBBC偏空, Southbound偏多, LI ETF偏多 -> crowd 偏多, contrarian 偏空.

Now I need to write the briefing following the 11 modules.

Module 1: 隔夜美股盤後分析
- US indices regular close huge gains but that's 2026-11-23. Pre-market now (08:54 ET) showing pullback. Futures down. VIX futures up. Transmission to Asia: negative bias.

Module 2: 宏觀與資產
- Yields: 10Y 4.918%, 5Y 4.728%, 3M 4.147%. Spread 10Y-3M +77bp (steepener). DXY 104.32. WTI 80.76. Gold 3648. VIX spot suspect, use futures 25.47.

Module 3: ADR盤前折價
- List each: Tencent +1.72% (OTC no AH). Alibaba reg +2.60% vs AH -0.12%. Meituan +3.95% (OTC). JD reg +2.25% vs AH -0.41%. BIDU reg +2.62% vs AH -0.55%. NTES reg +3.75% vs AH +0.03%. PDD no HK ref. Overall ADR discount widened in pre-market (regular mean +2.81% vs AH mean -0.26%).

Module 4: 夜期與期指
- HSI futures 22176 vs cash 22219.65, basis -43.65 (discount). Night session lower. Direction: gap down expected.

Module 5: 南向資金
- Latest 2026-11-24 net inflow +62.03bn RMB. History shows +118bn on 20th, -96bn on 23rd. Trend: volatile but recent inflow.

Module 6: 權重板塊速覽
- Tech: ADR discount widening, US pre-market down, HSI tech futures down -> weak.
- Financials: HSBC +0.77%, banks mixed, China property? Not in data.
- Energy: CNOOC -1.97%, oil +0.74% -> mixed.
- Property: Not directly covered.
- Consumption: Meituan -3.31%, Xiaomi -3.71% -> weak.

Module 7: 港股今日焦點
- Asia indices: Nikkei +3.91% (closed), Kospi +6.32% (closed), Taiwan +8.99% (suspect). A-shares slight mixed. Focus: ADR pre-market weakness, futures discount, southbound inflow but volatile.

Module 8: CCASS
- Status missing, no diff. Write "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

Module 9: 牛熊證街貨分布分析
- Bull heavy 21900-21999 (1244.6), Bear heavy 23200-23299 (758.3). Ratio bull 46.7% bear 53.3%. 6-day trend: both declining (bull -25.3%, bear -7.7%). Attack bear target 22800-22899 (630 pts above), attack bull target 21900-21999 (270 pts below). Street gear supports downside.

Module 10: 三系統技術判斷
- All three systems: 觀望. Need to write six items each: side, entry/stop/target/RR, win rates, invalidation reason.
- 量價: 觀望, resonance score 2/5 <3. Entry null. Stats: 26% win, -6760 pts.
- 動量: 觀望, no momentum conditions. Stats: 42.3% win, +513 pts.
- 纏論: 觀望, no third buy/sell. Stats: 50% win (only 4 trades).
- Composite: 觀望, votes 0/0/3. Threshold >=2 not met.
- Intraday: 獵人A順做 shows 做空 with 30m plan. 30m stats only 60 days.

Module 11: 開盤預測總結
- Target date 2026-11-25.
- Five paths with probabilities summing to 100%.
- Derived: reversal_risk_score 2, oscillation_score 0. Box range 22050-22389.
- Paths:
  1. 高開高走: low prob, need futures premium, ADR aligned, southbound inflow.
  2. 高開低走: higher prob given reversal clues (prior day high-open-low-close, ADR divergence, VIX up). Prob ~35%.
  3. 低開高走: possible if futures discount but bear bands far, southbound inflow. Prob ~25%.
  4. 低開低走: trend down, futures down, bear heavy above. Prob ~25%.
  5. 區間震盪: box range 22050-22389, oscillation_score 0 but range narrow. Prob ~15%.
- Must ensure probabilities sum to 100.

Now write the briefing. Use proper field references in parentheses. No markdown tables (program will inject). Use ## N. headings.

Let's start.