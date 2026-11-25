The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict structure of 11 modules, each as a level-2 heading (## N. Title). I must interpret the data, not fabricate numbers, and reference fields by name in parentheses. I need to write in Traditional Chinese, professional and concise.

Let me analyze the data first.

**Timing**: 
- collected_at_utc: 2026-11-25 05:14 UTC
- briefing_date: 2026-11-25
- last_trade_date: 2026-11-24
- timing.target_date: 2026-11-26 (next trading day)
- timing.is_pre_open: false (since hk_phase is intraday)
- timing.us_phase: us_closed (US market closed)
- timing.ah_status: settled (US after-hours settled)
- timing.us_phase_note: "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"

So this is an intraday collection (Hong Kong market is open), predicting for next trading day (2026-11-26). The briefing date is 2026-11-25.

**Module 1: Overnight US Market Analysis**
- US indices: DJI +0.85%, SPX -0.50%, IXIC -1.48% (regular close)
- Sectors: Tech (XLK) -3.26% regular, -0.65% after-hours; Financial (XLF) +0.83% regular, -0.20% after-hours; Energy (XLE) +0.97% regular, 0.00% after-hours; Healthcare (XLV) +2.95% regular, -0.02% after-hours; Consumer Staples (XLP) +1.66% regular, -0.06% after-hours.
- Megacaps: NVDA -5.86% regular, -2.21% after-hours; AAPL +1.43% regular, -0.05% after-hours; MSFT +0.74% regular, -0.17% after-hours; GOOGL -1.08% regular, -0.06% after-hours; AMZN -1.21% regular, -0.31% after-hours; META -1.30% regular, -0.48% after-hours; TSLA -0.20% regular, -0.30% after-hours.
- US Futures (as of 2026-11-25 13:12 ET): ES -0.80%, NQ -1.32%, YM -0.49%, VIX futures +3.05%, A50 -1.33%.
- US after-hours window_mix: after_hours 23 (all after-hours, no pre-market).
- Timing: us_phase = us_closed, ah_status = settled. So US market is closed, data is from last trading day (2026-11-24) final values.

**Module 2: Macro & Assets**
- Yields: 10Y 4.904%, 5Y 4.712%, 3M 4.168% (as of 2026-11-25). 2Y missing. Spread 10Y-3M = +73.6bp (positive, not inverted).
- Commodities: WTI -1.60%, Gold -0.55% (as of 2026-11-25 13:12).
- VIX: 26.36 (as of 2026-11-24, suspect? no suspect flag in vix, but note says VIX spot may be suspect; VIX futures 24.712).
- DXY: 103.81 (as of 2026-11-24, dropped partial 2026-11-25).
- VHSI: not available.

**Module 3: ADR Pre-market Discount/Premium**
- ADR rows: 8 stocks (0700, 9988, 3690, 9618, 9888, 9999, PDD, plus TCEHY/MPNGY OTC).
- HK ref close from 2026-11-24.
- Regular discount_pct: TCEHY +0.17%, BABA +1.18%, MPNGY +1.25%, JD +3.94%, BIDU -0.25%, NTES +0.96%, PDD no HK ref.
- After-hours discount_pct_ah: BABA 0.47%, JD 3.06%, BIDU -0.73%, NTES 0.28%. TCEHY/MPNGY no after-hours (OTC).
- USD/HKD: 7.8408.
- Note: PDD has no HK counterpart, exclude from average.

**Module 4: Night Session & Futures**
- HSI Futures: last 22167.97 (as of 2026-11-25 13:12:46), HSI Cash: last 22180.91 (as of 2026-11-25 13:12:44). Basis -12.94 (suspect=true, note says futures timestamp likely day close, basis for reference only). OI not available.

**Module 5: Southbound Funds**
- Latest (2026-11-24): Total net buy 62.03 billion RMB (SH 35.05 + SZ 26.99). History shows volatile flows, recent 2026-11-24 inflow after 2026-11-23 outflow.

**Module 6: Key Sector Outlook**
- Tech: US tech down, ADR mixed, HK tech stocks (0700, 9988, 3690, 9618, 9888, 9999, 1810) show mixed performance today (0700 -0.12%, 9988 +0.37%, 3690 -2.88%, 9618 +4.59%, 9888 -1.20%, 9999 +1.03%, 1810 +3.17%).
- Financial: Banks (00005, 00939, 01398, 03988) slightly down; Insurance (02318, 1299) flat.
- Energy: 0883 +0.10%.
- Property: Not directly in hk_stocks but ADR for property names not present.
- Consumption: 0941 +0.13%, 2020 +1.12%, 1024 +1.67%.

**Module 7: HK Today Focus**
- Asia indices: Nikkei 225 -2.84% (intraday, as of 2026-11-25 05:12 UTC, session_state=盘中未收盘), KOSPI +6.32% (closed, as of 2026-11-24), TWII +8.99% (closed, suspect).
- A-shares: SH -1.31%, SZ -1.72%, ChiNext -2.33% (all as of 2026-11-25).
- HK stocks intraday: as above.

**Module 8: CCASS Core Holdings Change**
- ccass_diff.status = ok, moved data available for 6 stocks (00700, 09988, 03690, 00005, 00939, 01398, 00941, 02318). Show changes in shares and delta_pct. Need to interpret.

**Module 9: CBBC Street Distribution**
- cbbc_street.status = ok. Bull heavy band 21900-21999 (1244.6), Bear heavy band 23200-23299 (758.3). Ratio Bull 46.7% : Bear 53.3%. History (6 days) shows both declining. Attack bear target 22800-22899 (646.4, +669 pts), Attack bull target 21900-21999 (1244.6, -231 pts). Unit: relative futures contracts.

**Module 10: Three Systems Technical Judgment**
- Systems data provided in systems.plans and systems.stats. Need to interpret each system's side, entry, stop, target, rr, setup, why, gates, score, rules. Also stats (backtest) and track (live). Then intraday (30m) plans and aux stats.
- Systems: 量價系統, 動量系統, 纏論系統. 三系統綜合.
- All three show "觀望" for today (2026-11-26? Actually as_of 2026-11-24, target_date 2026-11-26). 
- 量價系統: side 觀望, why: resonance score 2/5 <3.
- 動量系統: side 觀望, why: no momentum conditions.
- 纏論系統: side 觀望, why: no third buy/sell.
- Composite: 0 long, 0 short, 3 observe -> 觀望.
- Intraday: 30m data available (status ok). Today's plan for 獵人A順做 (量價系統) side 做空, entry 22386.4, stop 22443.3, target 22244.29, rr 2.5. Others no plan.
- Aux: gap stats, cbbc stats.

**Module 11: Opening Prediction Summary**
- Target date: 2026-11-26 (Thursday).
- Derived data: open_bias, structure, flow, technicals, box, reversal_risk_score=3, reversal_clues list.
- Box: oscillation_score=0, box_low=22050, box_high=22389.
- Ladder resistances/supports.
- Five paths: 高開高走, 高開低走, 低開高走, 低開低走, 區間震盪.
- Need to assign probabilities summing to 100%.

Now I'll write the briefing following the structure. I must use ## N. Title for each module. I'll reference fields in parentheses. I'll not repeat table numbers. I'll write in Traditional Chinese.

Let's start.