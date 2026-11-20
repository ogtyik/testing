The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use data from JSON only, cite field names in brackets.
3. Mark suspect data (like basis_suspect: true) and missing data (southbound missing).
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's parse the data first.

**Data Summary:**
- **Date:** 2026-10-23 (Briefing date), Last trade date 2026-10-22.
- **US Market (Overnight):**
    - DJI: +0.02% (52867.98)
    - SPX: -1.21% (7663.43)
    - IXIC: -2.60% (26008.86)
    - Sectors: Tech -3.29% (XLK), Financials +1.09% (XLF), Energy -0.87%, Cons Staples +3.31%, Utilities +2.07%, Healthcare +1.32%. Clear rotation out of Tech/Growth into Defensives/Value.
    - Megacaps: NVDA -4.4%, AAPL +1.23%, MSFT -2.23%, GOOGL -3.15%, AMZN -4.57%, META -6.98%, TSLA -3.08%. Heavy tech selloff.
- **Macro/Assets:**
    - Yields: 10Y 4.953%, 5Y 4.768%, 3M 4.022%. (2Y missing). Curve steepening? 10Y-3M ~93bps.
    - WTI: 100.32 (+0.85% vs prev 99.47).
    - Gold: 4029.86 (-0.75% vs prev 4060.4).
    - VIX: 19.03 (+14.09% jump from 16.68). Fear rising.
    - DXY: 101.716 (+0.07%). Flat.
- **ADR:**
    - Tencent: ADR 49.53 (flat), HK 382.8. Implied HKD 388.36. Premium +1.56% (discount_pct positive means ADR implied > HK close? Wait, discount_pct: 1.56. Usually discount_pct = (Implied - HK)/HK. If positive, ADR premium. Data says "discount_pct": 1.56. Implied 388.36 vs HK Last 382.8. Yes, premium).
    - Alibaba: ADR 101.82 (-2.48%), HK 97.5. Implied 99.8. Premium +2.51%.
    - Meituan: ADR 18.47 (flat), HK 71.85. Implied 72.41. Premium +1.56%.
    - JD: ADR 25.68 (-0.43%), HK 100.4. Implied 100.68. Premium +2.42%.
    - Baidu: ADR 77.98 (-1.07%), HK 75.3. Implied 76.43. Premium +1.77%.
    - NetEase: ADR 118.67 (-3.5%), HK 183.7. Implied 186.1. Premium +2.36%.
    - PDD: ADR 79.17 (+0.57%), HK null.
    - USDHKD: 7.841.
    - **Conclusion:** Major ADRs trading at premiums (1.5%-2.5%) vs HK close. Suggests positive open for HK tech, but note US tech sold off heavily *after* ADR close? ADR times: Tencent 04:09, Meituan 04:09 (early), Alibaba 09:40, JD 09:36, Baidu 09:46, NetEase 09:38. US market closed 04:00 ET (04:00 NY = 16:00 HK? No, 04:00 NY = 16:00 HK next day? Wait. NY 4pm close = HK 4am next day. Data times: "2026-10-23 04:09:09" for Tencent ADR. That is 4:09 AM ET? Or 4:09 HK time? Source sina_gb usually gives US time. If US time, 4:09 AM is pre-market. But "time": "2026-10-23 09:40:37" for Alibaba. 9:40 AM ET is during market hours. 04:09 for Tencent/Meituan looks like early print or previous close? "pct": 0.0 for both. Likely previous close or stale. Alibaba/JD/Baidu/NetEase show drops (-2.48% to -3.5%) at ~09:30-09:40 ET. This aligns with US tech selloff. HK close was 22 Oct. ADR prices reflect 23 Oct US session. HK opens 23 Oct 9:30 AM. So ADR moves during US day 23 Oct guide HK open 23 Oct.
    - **Crucial:** ADR data shows *premiums* vs HK *previous close* (22 Oct). But ADRs *dropped* during US session (23 Oct) for BABA, JD, BIDU, NTES. Tencent/Meituan ADR data seems stale (0% change, early timestamp). If Tencent/Meituan ADRs follow Nasdaq -2.6%, they should be down ~3-4%. The premium might evaporate or turn to discount.
- **Futures:**
    - HSI Futures (Night/Last): 23105.93 (High 23176, Low 22838). Prev 22954. Open 22925.
    - HSI Cash (Last trade 22 Oct): 23099.49 (Close 22 Oct).
    - Basis: +6.44 (Futures > Cash). **Suspect: true**. Note: "期貨時點 13:09:27 疑為日盤收盤價，基差僅供參考". Futures time 13:09 HK time (23 Oct) is day session close? Or 13:09 US time? 13:09 HK time is lunch break. Likely day session data for 23 Oct. But briefing is pre-market 23 Oct. This is confusing. "date": "2026-10-23". "prev": 22954.0 (Night session close 22 Oct?). "open": 22925. "last": 23105.93. This looks like 23 Oct day session data (up to 13:09). But we are writing pre-market for 23 Oct. The "prev" 22954 is likely the night session close (22 Oct night). The "last" 23105 is current day session (23 Oct) price? But market hasn't opened for cash yet (9:30). Futures trade 9:15-12:00, 13:00-16:00 (T+1 session). Wait, HKFE hours: Day 9:15-12:00, 13:00-16:15. Night 17:15-03:00 (next day).
    - Current time context: Briefing date 2026-10-23. Pre-market ~9:00 AM.
    - Futures "last" 23105 at "13:09:27" implies data is *from the future* relative to pre-market 9:00 AM, or it's the previous day's day session close? No, date is 2026-10-23. Previous day close (22 Oct) cash was 22934. Futures night session close (22 Oct night) "prev" 22954.
    - **Interpretation:** The futures data provided seems to be *intraday* data for 23 Oct (up to 13:09). Since I am writing a *pre-market* briefing (before 9:30), I should rely on "prev" (night session close 22954) and "open" (22925) for the day session opening indication. The "last" 23105 is already day session trading (if 13:09 is HK time). However, the prompt says "夜期與期指" (Night session & Futures). I will use night session close (prev 22954) vs Cash close (22934). Basis = 22954 - 22934 = +20 points (Futures premium). The JSON "basis": 6.44 uses "last" (23105) - "hsi_cash.last" (23099). That's intraday basis. I must flag suspect and use night session for pre-market guide.
    - Night session close (prev): 22954. Cash close (22 Oct): 22934.68. Night session premium ~20 points. Futures Open (Day session 23 Oct): 22925 (Gap down from night close).
- **Southbound:** Missing. "status": "missing". "note": "東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺".
- **Global/Asia:**
    - Nikkei: -0.98% (62520)
    - KOSPI: -0.76% (5489)
    - TWSE: -1.43% (46041)
    - A-Share: SH -0.40%, SZ +0.67%, ChiNext +1.50%. Mixed, ChiNext strong.
- **HK Stocks (22 Oct Close):**
    - Tencent 382.4 -> 383.2 (Last in hk_stocks shows 383.2? Wait, hk_stocks shows "last": 383.2, "prev_close": 382.4. This looks like 23 Oct pre-market indicative or 22 Oct actual? "source": "sina_rt_hk". Usually real-time. If briefing date 23 Oct, this might be pre-open indicative. But ADR hk data shows "last": 382.8 for 22 Oct. hk_stocks shows 383.2. Close enough.)
    - Xiaomi +4.4% (26.94 vs 25.8). Strong.
    - HSBC -0.83%.
    - Banks mixed. CCB +0.93%, ICBC -1.09%.
    - Ping An +1.24%.
    - CNOOC -0.94%.
    - HKEX +0.71%.
    - Tech strong (Xiaomi, JD, Meituan, Kuaishou, Anta).
- **CCASS (22 Oct):**
    - Top holders listed. No *change* data (daily flow), only snapshot. Prompt asks for "明顯增倉/減倉參與者" (notable increase/decrease participants). Since only snapshot (top holders) provided without previous day comparison, I cannot calculate changes. I will state data is snapshot only, changes unavailable.
- **CBBC Street (22 Oct Close):**
    - Ratio: Bull 58.4% : Bear 41.6%. Bull heavy.
    - Bull concentration: 22800 (1274), 22700 (1138), 22500 (1139), 22400 (916). Support zones 22500-22800.
    - Bear concentration: 24900 (227), 24600 (281), 24500 (217), 24000 (241). Resistance zones 24000-24900.
    - Current HSI ~23100 (Cash close 22 Oct 22934, Futures night 22954, Day open 22925). Price is between major bull support (22800) and bear resistance (24000).
- **HSI History:** Downtrend from 24345 (13 Oct) to 22934 (22 Oct). 23 Oct close 23100 (intraday?).
- **HSTECH History:** Downtrend 4136 -> 3793 (22 Oct). 23 Oct 3853.

**Structure Plan:**

1.  **隔夜美股盤後分析**: Tech rout, rotation to defensives. Nasdaq -2.6%. Megacaps hit. Negative for HK Tech open.
2.  **宏觀與資產**: 10Y yield high 4.95%. VIX spike +14% to 19. Gold down, Oil up. DXY flat. Risk-off.
3.  **ADR 盤前折價**: Major names show premiums vs HK close (1.5-2.5%) *but* ADRs for BABA/JD/BIDU/NTES fell 1-3.5% in US session. Tencent/Meituan ADR stale. **Net implication: Premiums likely erased, HK Tech may open lower tracking US session drop.** Need to highlight the timestamp discrepancy.
4.  **夜期與期指**: Night session closed 22954 (+20 pts vs cash 22934). Day session open 22925 (gap down). Basis suspect. Guide: Slightly lower open.
5.  **南向資金**: Data missing.
6.  **權重板塊速覽**: Tech (Negative, track Nasdaq), Financials (Positive, track XLF +1%, yields high), Energy (Oil up, CNOOC down), Property (A-share strength?), Consumption (XLF up, XLY down).
7.  **港股今日焦點**: Asia down (Nikkei -1%, TW -1.4%). A-share mixed (ChiNext +1.5%). Focus on Tech selloff transmission, Xiaomi strength, Bank yield play.
8.  **CCASS**: Snapshot only, no flow data.
9.  **牛熊證**: Bull heavy (58.4%). Support 22500-22800. Resistance 24000-24600. Current ~22950-23100. Risk of "Kill Bull" if breaks 22500.
10. **關鍵支持/阻力位**: Tech levels from history/cbbc. HSI Support 22800/22500, Resistance 23200/23500/24000. HSTECH Support 3790/3750, Resistance 3850/3900.
11. **開盤預測總結**: Base: Low open -0.5% to -1% (22800-22900). Bull: US futures rebound + Southbound inflow (if data later). Bear: Break 22800 support + VIX spike.

**Drafting content with citations.**

*Self-Correction on ADR:* The `adr.rows[i].discount_pct` is positive. `implied_hkd` > `hk.last` (HK close 22 Oct). This means ADR *was* at premium at ADR timestamp. For Tencent/Meituan, timestamp 04:09 (likely 4:09 AM ET 23 Oct, pre-market). For others, 09:30-09:40 ET (market hours). US Tech crashed during market hours. So for BABA/JD/BIDU/NTES, the ADR *drop* is captured. For 0700/3690, the ADR quote is stale (pre-market flat). **Inference:** 0700/3690 ADRs likely gapped down at US open (09:30 ET) following Nasdaq. The premium shown is misleading for open prediction. I must explain this.

*Self-Correction on Futures:* The `futures.futures.last` (23105) at `13:09:27` on `2026-10-23` is intraday day-session data. Pre-market briefing is before 09:15. The relevant figure is `futures.futures.prev` (22954) - Night Session Close (22 Oct night). And `futures.futures.open` (22925) - Day Session Open (23 Oct morning). The basis calculated in JSON (6.44) uses intraday last vs cash last (intraday). I will calculate Night Basis: 22954 - 22934.68 = +19.32. Day Open Basis: 22925 - 22934.68 = -9.68 (Discount). This suggests a lower open.

*Southbound:* Explicitly missing.

*CCASS:* Only top holders list. No delta. State clearly.

*CBBC:* Data date 2026-10-22. Valid.

*Validation:* No notes.

Now write the report.