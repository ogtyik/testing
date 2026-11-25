The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11-module structure strictly, using only the data provided, and output in Traditional Chinese with Markdown formatting. Let me analyze the data and write each module.

First, note the timing: collected at 2026-11-25 14:10 UTC (22:10 HKT), hk_phase is "post_close", target_date is 2026-11-26 (next trading day). US market is in pre-market (us_phase: "us_pre", us_et_now: "2026-11-25 09:10 ET"). The US after-hours data shows pre-market quotes (window: "pre_market").

Key data points:
- US indices: DJI +0.85%, SPX -0.50%, IXIC -1.48% (regular close Nov 24)
- US futures: ES -2.04%, NQ -3.21%, YM -1.32%, VIX futures +10.15%, A50 -0.56%
- US sectors: Tech (XLK) -3.26% regular, -3.78% pre-market; Financials (XLF) +0.83% regular, -0.67% pre-market; Energy (XLE) +0.97% regular, -0.35% pre-market; Healthcare (XLV) +2.95% regular, -0.16% pre-market
- Megacaps: NVDA -5.86% regular, -5.71% pre-market; AAPL +1.43% regular, -0.58% pre-market; MSFT +0.74% regular, -2.93% pre-market; GOOGL -1.08% regular, -5.36% pre-market; AMZN -1.21% regular, -3.72% pre-market; META -1.30% regular, -1.97% pre-market; TSLA -0.20% regular, -3.74% pre-market
- ADRs: Tencent (OTC) regular discount +1.38%; Alibaba regular discount +2.39%, pre-market discount -1.09%; Meituan (OTC) regular discount +5.74%; JD regular discount +0.53%, pre-market discount -0.52%; BIDU regular discount +2.51%, pre-market discount -0.54%; NTES regular discount -0.30%, pre-market discount -0.97%; PDD no HK reference
- Rates: 10Y 4.904%, 5Y 4.712%, 3M 4.168%, 10Y-3M spread +73.6bp (positive, not inverted), 2Y missing
- Commodities: WTI +0.55%, Gold -2.27%
- VIX: 26.36 (as of Nov 24), VIX futures 26.415
- DXY: 103.81 (as of Nov 24)
- HSI futures: 21816.02, HSI cash 21966.01, basis -149.99 (futures discount)
- Southbound: Nov 25 net inflow +64.34bn RMB (SH +40.1, SZ +24.24), 2-day inflow streak
- Asia indices: Nikkei -2.78%, KOSPI -6.16%, Taiwan -4.8% (all closed Nov 25)
- A-shares: SH -2.03%, SZ -3.24%, ChiNext -4.19%
- HK stocks: Tencent -1.23%, Alibaba -1.22%, Meituan -4.28%, JD +3.35%, BIDU -2.72%, Xiaomi +0.23%, HSBC -1.53%, banks mixed
- HSI history: Nov 25 close 21966.01, turnover 2299.76亿港元
- Systems data: Three systems (量價, 動量, 纏論) with plans and stats
- Intraday: 30m execution plans, auxiliary lines (gap stats, CBBC attack direction)
- Derived: open_bias shows implied_gap_pts null (not pre-open), box: 21760-22172, oscillation_score 0, reversal_risk_score 4 with multiple clues

Now I'll write each module. Remember: no tables, just interpretation with field references in parentheses. Use ## for module headers. No fabricated numbers. Mark missing data as "本期數據暫缺". Use Traditional Chinese.

Let's start.