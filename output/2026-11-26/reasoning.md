The user wants a Hong Kong pre-market briefing based on the provided market data. I need to follow the strict 11-module structure, use Traditional Chinese, and adhere to all the formatting and content rules specified in the system prompt.

Let me analyze the data first:

1. **Timing**: 
   - collected_at_utc: "2026-11-25 17:08 UTC" (which is 2026-11-26 01:08 HKT)
   - timing.is_pre_open: true
   - timing.target_date: "2026-11-26" (today's trading day)
   - timing.us_phase: "us_regular" (US market is in regular session)
   - timing.us_et_now: "2026-11-25 12:08 ET"
   - timing.ah_status: "pre_session" (US after-hours not started yet)
   - timing.us_phase_note: "美股**正在盤中**（12:08 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市"

2. **US Market**: 
   - Indices: DJI -0.73%, SPX -1.88%, IXIC -2.88% (all down significantly)
   - Sectors: Tech -3.88%, Financial -0.22%, Energy +0.26%, Cons Disc -1.22%, Industrial -0.84%, Cons Staples +0.78%, Utilities +0.30%, Healthcare -0.76%, Materials +0.66%
   - Megacaps: NVDA -7.55%, AAPL -1.19%, MSFT -2.23%, GOOGL -4.01%, AMZN -4.00%, META +0.30%, TSLA -4.48%
   - US Futures: ES -1.97%, NQ -3.25%, YM -0.62%, VIX +12.61%, A50 -0.36%
   - After-hours: Mostly stale data from Nov 24 (not current), some stocks have after-hours but dated Nov 24 18:55 ET

3. **Rates/Assets**:
   - 10Y yield: 4.904%, 5Y: 4.712%, 3M: 4.168% (no 2Y)
   - WTI: 83.358 (+1.59%), Gold: 3507.62 (-2.32%)
   - VIX: 26.36 (as of 2026-11-24, suspect), DXY: 103.81 (as of 2026-11-24)

4. **ADR**:
   - Tencent (0700): Regular discount -3.49% (OTC, no AH)
   - Alibaba (9988): Regular +1.30%, AH +2.06% (AH as of Nov 24 18:45 ET)
   - Meituan (3690): Regular -0.59% (OTC, no AH)
   - JD (9618): Regular +0.95%
   - BIDU (9888): Regular -0.65%
   - NTES (9999): Regular +0.88%
   - PDD: No HK ref, -0.25%

5. **Futures**:
   - HSI Futures: 21929.48 (+0.03%), HSI Cash: 21966.01 (-1.14%)
   - Basis: -36.53 (futures discount to cash)
   - OI: 95,850 (+74% roll suspect)

6. **Southbound**: 
   - Latest (2026-11-25): Total +64.34bn RMB (SH +40.1, SZ +24.24)
   - 2-day streak of inflows

7. **Global Asia**:
   - Nikkei: -2.78% (closed)
   - KOSPI: -6.16% (closed)
   - Taiwan: +8.99% (suspect, closed)
   - A-shares: SH -2.03%, SZ -3.24%, ChiNext -4.19%

8. **HK Stocks**: Key weights all down on 2026-11-25

9. **CCASS Diff**: Status ok, moved data for 00700, 09988, 00941, 00005, 02800

10. **CBBC Street**: Status ok, bull/bear bands, history, ratios

11. **Options Pos**: Status ok, IV analysis, participant data

12. **Derived**: 
    - open_bias: implied_gap_pts -36.5 (night session futures vs prev cash close)
    - reversal_risk_score: 5 (high)
    - oscillation_score: 1
    - box: 21760-22172
    - structure: bear heavy at 22800-22899 (1052.5), bull heavy at 21800-21899 (690.9)
    - flow: southbound 2-day inflow streak
    - technicals: HSI -5.7% 5d, spot vs MA5 -1.78%
    - retail_proxies: neutral (cbbc bearish, southbound bullish)
    - rates_curve: 10Y-3M +73.6bp (positive, not inverted)
    - ladder: resistances at 22172, 22364, 22550, 22849; supports at 21916, 21850, 21849, 21760

Now I need to write the briefing following all the rules. Let me start with the opening judgment and then each module.

Key points to remember:
- Use ## N. 模組名稱 format for headers
- Don't repeat table data, reference fields in parentheses
- Mark suspect data
- For US market, since us_phase is "us_regular", must say "隔夜收盤＋今日盤中進行" and reference timing.us_et_now
- ADR: compare regular vs after_hours discount_pct where available
- CCASS: use ccass_diff.moved, not static data
- Module 11: five paths with probabilities summing to ~100%, use derived data
- No field paths in Chinese text, use Chinese descriptors
- VIX: use futures since spot is suspect
- Time references: since is_pre_open=true, use "今日開盤" etc.
- CCASS: China Securities Depository = 南向 (not 北向)
- CBBC bands: use program's wording for direction
- Probabilities must be additive consistent
- Only one gap estimate: derived.open_bias.implied_gap_pts
- Basis not opening direction when is_pre_open=false (but here is_pre_open=true)
- Module 10: must include four specific items, cite backtest conclusions
- No three-system technical analysis
- No made-up price levels

Let me write this now.