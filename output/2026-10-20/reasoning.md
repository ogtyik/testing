The user wants a Hong Kong pre-market briefing based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Language: Simplified Chinese.
Format: Markdown with level 2 headings (##).
Style: Professional, concise, conclusion-first.
Handling missing data: Explicitly state "本期数据暂缺" and give risk hints.
No fabrication of numbers.
Probabilistic forecast in the final module.
Key watchlist (3-5 items) at the end.

Let's analyze the data first.

**Date:** 2026-10-20 (Briefing date), Last trade date: 2026-10-19.

**1. US Market (Overnight):**
- DJI: -0.07% (51966)
- SPX: +0.41% (7690)
- IXIC: +1.11% (26430)
- Sectors: Tech +1.36%, Cons Disc +1.78% (AMZN +4.98%, TSLA +3.76%), Financials -0.83%, Energy -0.64%, Utilities -2.01%.
- Megacaps: NVDA +1.38%, MSFT +0.84%, GOOGL +1.05%, AMZN +4.98%, TSLA +3.76%. AAPL -0.15%, META -0.55%.
- Transmission: Tech strength positive for HK tech. Financials weakness negative for HK banks.

**2. Macro & Assets:**
- Yields: Empty ({}). "本期数据暂缺".
- Commodities: WTI 100.15 (+1.6% approx from prev 98.54). Gold 4140.85 (-0.46% from prev 4160).
- VIX: 18.53 (+0.54%). Low fear.
- DXY: 101.77 (-0.04%). Slightly weaker USD.
- VHSI: Not in data, assume missing.

**3. ADR Prem/Disc:**
- USDHKD: 7.8483.
- Need HK previous close prices (from hk_stocks prev_close) to calculate implied price.
- Tencent: ADR 52.29 * 7.8483 = 410.35. HK Prev Close 417.8. Discount ~ -1.78%.
- Alibaba: ADR 108.57 * 7.8483 = 852.1? Wait. Alibaba ADR ratio is 1:8 usually? No, HK 9988 is 1 share = 1 ADR? Actually BABA US listing is 1 ADR = 8 HK shares. HK 9988 is 1:1 with BABA? No, 9988 is primary listing equivalent. BABA ADR represents 8 ordinary shares. 9988.HK is 1 share. So conversion: BABA price / 8 * USDHKD? Or 9988 HKD vs BABA USD.
- Let's check standard conversion. Usually 1 BABA ADR = 8 HK shares. So HK fair value = BABA_last / 8 * USDHKD.
- Tencent: 1 ADR = 1 share (0700). TCEHY US is 1:1? Actually TCEHY is 1 ADR = 1 Ord Share. So TCEHY * USDHKD = HK Fair.
- Meituan: 3690 HK. MPNGY ADR ratio? Usually 1 ADR = 1 share? Or 1/2? Let's assume 1:1 for simplicity if not specified, but standard is often 1 ADR = 1 Share for HK listed cos with ADRs. Wait, Meituan ADR (MPNGF) is 1:1? Or 1:2? Data says "美团" last 19.0. HK prev 75.7. 19 * 7.85 = 149. That's way off. So Meituan ADR ratio is likely 1 ADR = 2 shares or 1:4? 75.7 / 7.85 = 9.6 USD. ADR last 19.0. So 1 ADR ~ 2 shares? 19/2 = 9.5. Yes, likely 1 ADR = 2 Shares.
- JD: 9618. JD US ADR 1:2? JD last 26.78. HK prev 106.1. 26.78 * 7.85 = 210. 210 / 2 = 105. Close. So 1 ADR = 2 Shares.
- BIDU: 9888. BIDU US 1 ADR = 8 shares? 79.78 * 7.85 = 626. / 8 = 78.25. HK prev 79.45. Close. So 1:8.
- NTES: 9999. NTES US 1 ADR = 5 shares? 125.25 * 7.85 = 983. / 5 = 196. HK prev not in list? Wait hk_stocks has 09999? No. 9999 not in hk_stocks list provided. Skip.
- PDD: Pinduoduo US only? HK code "Pinduoduo" not HK listed? Actually PDD is US only. No HK listing. Skip.

Let's calculate for available HK stocks:
- Tencent (0700): ADR 52.29 * 7.8483 = 410.36. HK Prev 417.8. Discount = (410.36-417.8)/417.8 = -1.78%.
- Alibaba (9988): ADR (BABA) 108.57. Ratio 1:8. Implied HK = 108.57 / 8 * 7.8483 = 106.58. HK Prev 108.8. Discount = -2.04%.
- Meituan (3690): ADR 19.00. Ratio 1:2 (assumed). Implied HK = 19.00 / 2 * 7.8483 = 74.56. HK Prev 75.7. Discount = -1.5%.
- JD (9618): ADR 26.78. Ratio 1:2. Implied HK = 26.78 / 2 * 7.8483 = 105.10. HK Prev 106.1. Discount = -0.94%.
- BIDU (9888): ADR 79.78. Ratio 1:8. Implied HK = 79.78 / 8 * 7.8483 = 78.29. HK Prev 79.45. Discount = -1.46%.
- NTES (9999): HK prev not in data. Skip.
- PDD: No HK listing.

Conclusion: Broad discounts across major tech ADRs vs HK close. Points to lower open for HK tech.

**4. Futures:**
- HSI Futures (Night): Last 23877. High 24273, Low 23855. Prev Settle 24159.
- HSI Cash (Prev Close): 24186.83 (Wait, data says hsi_cash last 23867.74, prev_close 24186.83. Change -1.32%. This looks like the *previous day's* trading session data (2026-10-19). The futures "prev" 24159 matches closely.
- Futures Last 23877 vs Cash Prev Close 24186. Basis = Futures - Cash? Data says "basis": 9.34. Usually Basis = Futures - Spot. 23877 - 23867 (last cash?) = 10. Or vs Prev Close 24186? No.
- Futures (23877) < Cash Prev Close (24186). Gap down ~309 points (~1.28%).
- OI: Missing.

**5. Southbound:**
- Today (2026-10-20) data: Sh->HK 4.2M, Sz->HK 4.2M, Total 8.4M (Net Buy? Usually positive = Buy). Units? Likely millions HKD? Or shares? "4200000.0". Assuming HKD million? 8.4bn HKD net buy.
- History: Empty array. Cannot judge trend. "本期数据暂缺" for trend.

**6. Sector Outlook:**
- Tech: US Tech +1.36%, Nasdaq +1.1%. ADR discounts suggest profit taking / gap down open but fundamental bid supportive.
- Financials: US Financials -0.83%. HK Banks (HSBC -3.34%, ICBC -1.3%, CCB -0.86%) weak yesterday. Pressure continues.
- Energy: Oil +1.6%. CNOOC +1.08% yesterday. Supportive.
- Property: No direct US proxy. HK data shows? Not in list. General sentiment weak.
- Consumption: US Cons Disc +1.78%. HK Cons (Anta -2.4%, Kuaishou -2%) weak yesterday. Mixed.

**7. HK Today Focus:**
- Asia: Nikkei -1.34%, Kospi -3.73% (!), TWSE -0.93%. Broad risk-off in Asia.
- A-share: Data corrupted (last 0.0, pct huge numbers). "本期数据暂缺" for reliable A-share levels. Prev close SH 3735.
- Focus: Kospi crash drag, Tech ADR discount, HSI Futures gap down.

**8. CCASS:** Missing.

**9. CBBC Street:** Missing.

**10. Key Levels:**
- HSI Prev Close: 24186.83 (Cash), 23867.74 (Last traded? Wait, hsi_cash "last": 23867.74, "prev_close": 24186.83. This implies the *last trade* on 10-19 was 23867, but *previous close* (10-18) was 24186. The "change" -319 matches 23867 vs 24186. So 10-19 Close = 23867.74.
- Futures Night Close: 23877. Close to 10-19 Cash Close.
- Support: 23855 (Futures Low), 23800, 23500 (52w low 22518).
- Resistance: 24000, 24186 (Prev Prev Close), 24273 (Futures High).
- HSTECH: Not directly given. Need proxy. HSI Tech weight ~40%.

**11. Prediction:**
- Gap down likely (Futures 23877 vs Cash Close 23867? Actually Futures 23877 > Cash Last 23867. But Cash Prev Close 24186. Futures Prev Settle 24159. Futures dropped 282 pts overnight. Cash dropped 319 pts yesterday. Futures now slightly above Cash Last.)
- Wait: Futures "prev": 24159 (Settle 10-19). Futures "last": 23877 (Night session 10-20 early).
- Cash "prev_close": 24186 (Close 10-18). Cash "last": 23867 (Close 10-19).
- So Cash closed 10-19 at 23867. Futures Night session (start 10-20) last 23877.
- Futures are +10 pts vs Cash Close. Basis +9.34 matches.
- However, ADRs show discount vs HK Close (23867 level).
- Asia markets down heavily (Kospi -3.7%).
- Verdict: Low open / Lower open probability high. Say 70% Low open, 20% Flat, 10% High.

Now draft the report.