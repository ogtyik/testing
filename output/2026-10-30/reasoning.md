The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules structure strictly, using Traditional Chinese, Markdown format, and specific citation rules. I must not fabricate data, only interpret what's given. I need to pay attention to the "suspect" flags and missing data notes.

Let me analyze the data first.

**Module 1: Overnight US Market Analysis**
- Indices: DJI -0.25%, SPX -0.30%, IXIC -1.38% (regular close).
- Sectors: Tech (XLK) -1.18% regular, -1.93% AH. Financials (XLF) +1.44% regular, +0.46% AH. Energy (XLE) +0.38% regular, +0.61% AH. Cons Disc (XLY) +0.75% regular, -1.72% AH. Healthcare (XLV) +2.40% regular, +0.89% AH.
- Megacaps: NVDA -0.8% reg, -1.67% AH. AAPL +1.48% reg, +0.9% AH. MSFT -0.16% reg, -0.13% AH. GOOGL -12.64% reg, -1.11% AH. AMZN -4.25% reg, -7.3% AH. META +1.96% reg, -0.59% AH. TSLA -0.23% reg, -1.56% AH.
- Futures (us_futures): ES -0.93%, NQ -2.07%, YM +0.05%, VIX Futures +5.39%, A50 -0.69%.
- Transmission: US tech heavy selloff (GOOGL, AMZN, NVDA AH), Nasdaq futures down 2%, A50 futures down 0.7%. Negative for HK tech.

**Module 2: Macro & Assets**
- Yields: 10Y 4.989%, 5Y 4.801%, 3M 3.998%. 2Y missing. Curve steepening? 10Y-3M ~100bps.
- Commodities: WTI +1.55% (103.58), Gold -0.94% (3993).
- VIX: 17.20 (spot, as of 2026-10-29), +1.71%. VIX Futures 19.13 (as of 2026-10-30 15:38), +5.39%. Note: VIX spot is previous close, futures are current.
- DXY: 102.04 (as of 2026-10-29), -0.15%.
- VHSI: N/A (write "暫缺").

**Module 3: ADR Pre-market Discount**
- Tencent (OTC, no AH): Regular discount +0.98% (ADR implied 381.29 vs HK ref 377.6). HK last 384.2 (intraday today? Wait, hk.as_of_date is 2026-10-30 15:41. This looks like *today's* intraday data for HK? But briefing_date is 2026-10-30. The hk_ref_close is 377.6 (2026-10-29). The hk.last 384.2 is today's price? The prompt says "港股收盤基準已由程式確定（adr.rows[i].hk_ref_close）". So HK ref close is yesterday's close. The hk.last in adr.rows is likely today's intraday latest (since as_of_date is 2026-10-30). But for pre-market briefing, we compare ADR regular close vs HK ref close (yesterday).
- Alibaba: Regular discount +1.58% (implied 97.62 vs HK ref 96.1). AH discount -0.1% (implied 96.0 vs HK ref 96.1). AH shows slight premium.
- Meituan (OTC, no AH): Regular discount +1.07% (implied 69.94 vs HK ref 69.2).
- JD: Regular discount +2.02% (implied 100.54 vs HK ref 98.55). AH discount +1.26% (implied 99.79 vs HK ref 98.55). Discount narrowing in AH.
- Baidu: Regular discount +2.09% (implied 77.13 vs HK ref 75.55). AH discount +1.13% (implied 76.4 vs HK ref 75.55). Discount narrowing.
- NetEase: Regular discount +2.03% (implied 175.9 vs HK ref 172.4). AH discount +1.66% (implied 175.27 vs HK ref 172.4). Discount narrowing.
- PDD: No HK data.

**Module 4: Night Session & Futures**
- HSI Futures (futures.futures): Last 23312.11, Change +283.11 (+1.23%), High 23402, Low 22952. Time 15:41:01 (looks like day session close? Note says "期貨時點 15:41:01 疑為日盤收盤價").
- HSI Cash (futures.hsi_cash): Last 23312.93, Prev Close 22958.65, Change +354.28 (+1.54%). As of 2026-10-30 15:41:13. This is *today's* closing data? Wait, briefing_date is 2026-10-30. The data shows "as_of_date": "2026-10-30". This implies the data collection happened *after* HK market close today? But the briefing is "盤前" (pre-market). The prompt says "briefing_date": "2026-10-30", "last_trade_date": "2026-10-29". The futures data shows date 2026-10-30. The HSI cash shows as_of_date 2026-10-30. This is confusing. Usually pre-market briefing uses previous day close and night session. The note says "期貨時點 15:41:01 疑為日盤收盤價". The HSI cash last 23312.93 vs prev_close 22958.65. This looks like today's *intraday* data (maybe the market just closed or is closing). However, the instruction says "盤前簡報". I must treat the data as given. The "last_trade_date" is 2026-10-29. The HSI cash prev_close is 22958.65 (matches hsi_history last entry 2026-10-29 close 22958.65). The HSI cash last 23312.93 is today's intraday latest. The futures last 23312.11 is also today's latest.
- Basis: -0.82 (Futures - Cash), suspect=true. Futures slightly below cash.
- OI: Missing.
- Direction: Futures up 1.23% from prev close (23029). Cash up 1.54% from prev close. Positive session today (so far). For *tomorrow's* pre-market? No, briefing date is today. I will interpret the night session (if any) or the current futures level relative to yesterday's close. Since futures date is 2026-10-30 and time 15:41, it's the day session. Night session data not explicitly separated. I will note the futures closed higher than yesterday.

**Module 5: Southbound Funds**
- Latest (2026-10-29): Total Net -33.59 billion RMB (Shenzhen -41.4, Shanghai +7.82). 10 consecutive days of net outflow? History shows negative totals for most recent days. 2026-10-23 was -16.7. 2026-10-22 -92.18. Trend: Persistent outflow.

**Module 6: Sector Outlook**
- Tech: US Tech down heavily (GOOGL, AMZN, NVDA AH). ADR discounts narrowing in AH for BABA, JD, BIDU, NTES (positive), but Tencent/Meituan OTC no AH. KWEB AH -0.48%, FXI AH -0.83%. Nasdaq futures -2%. Negative bias.
- Financials: US Financials up. HSI banks/insurance up today (intraday data shows gains). Positive.
- Energy: Oil up. CNOOC up today. Positive.
- Property: No direct data, but China policy support sentiment. A-share down.
- Consumption: Mixed. US Cons Disc AH down. HK names (ANTA, Meituan) up today.

**Module 7: HK Today Focus (Asia Markets)**
- Global Asia: Nikkei -2.12% (Closed), Kospi -3.48% (Closed), TWII -1.42% (Closed, as of 2026-10-29). All down significantly.
- A-Share: SH -1.44%, SZ -2.73%, ChiNext -4.13%. Heavy selloff.
- HK Intraday (hk_stocks): Shows gains for most heavyweights (Tencent +1.7%, Meituan +3.1%, Xiaomi +3.2%, Banks up). This data is *today's* intraday (as_of_date 2026-10-30). Since this is a pre-market briefing for 2026-10-30, but the data shows today's closing prices? The prompt says "briefing_date": "2026-10-30". The hk_stocks as_of_date is 2026-10-30. The global.asia session_state is "已收盤" for 2026-10-30 (Nikkei, Kospi) or 2026-10-29 (Taiwan). A-share data looks like today's close (2026-10-30).
- Wait, if briefing_date is 2026-10-30, and hk_stocks shows 2026-10-30 data, this briefing is being generated *after* the HK market close? Or the data snapshot is from the day session. The prompt says "港股盤前簡報". But the data includes today's HK close. I must follow the data. The global.asia session_state for Nikkei/Kospi is "已收盤" as of 2026-10-30. Taiwan is "已收盤" as of 2026-10-29. A-share is likely 2026-10-30 close.
- Instruction for Module 7: "session_state=盤中未收盤 時，必須寫成「今日盤中（截至 xx:xx UTC）」，不得表述為昨日收盤表現；session_state=已收盤 才可當作上一交易日收盤引用".
- Nikkei/Kospi: Session state "已收盤", as_of 2026-10-30. So they are *today's* close (Oct 30). I must write "今日收盤" (Today's close).
- Taiwan: Session state "已收盤", as_of 2026-10-29. So it's *yesterday's* close (Oct 29).
- A-share: No session_state, but data looks like daily bars (open, high, low, last). Likely today's close (Oct 30).
- HK Stocks: as_of_date 2026-10-30. Today's close.
- This is weird for a "pre-market" briefing. But I must report what the data says. "今日重點觀察" based on today's close? The prompt says "給出港股今日可能的焦點". Since market is closed (data shows close), maybe it's a review? But the module title is "港股今日焦點". I will treat it as "Today's Market Performance Summary" based on the data provided, noting the Asia/A-share weakness vs HK resilience.

**Module 8: CCASS**
- Status: "missing" for ccass_diff. "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".
- Static data (ccass.data) shows top holders for 00700, 09988, 03690, 00005, 00939, 01398, 00941, 02318. Mostly custodians (HSBC, CCASS, Citibank). No change data.

**Module 9: CBBC Street Distribution**
- Date: 2026-10-29.
- Ratio: Bull 44.3% : Bear 55.7% (Bear heavy).
- Bull Heavy: 22500-22599 (1101.1).
- Bear Heavy: 23200-23299 (744.4).
- History (6 days): Bull decreasing (8679 -> 7468), Bear decreasing (6188 -> 9377? Wait, history bear: 6188, 7329, 8244, 8337, 8711, 9377. Latest is 9377 (2026-10-29). Bull latest 7468. Bear increasing recently, Bull decreasing.
- Support/Resistance: Bull support 22500-22600. Bear resistance 23200-23300.
- Current HSI ~23313 (Cash last). Above bear heavy zone (23200-23299). Risk of "殺熊" (bear squeeze) if breaks 23300? Or resistance at 23300-23400.

**Module 10: Key Support/Resistance**
- HSI History: Recent range 22928 - 23400 (Oct 29). Prev close 22958. Today's close 23313.
- Futures: High 23402, Low 22952.
- CBBC: Bull heavy 22500-22600 (Support). Bear heavy 23200-23299 (Resistance - already breached today).
- Key Levels: Resistance 23400 (Recent high / Futures high). Support 23000 (Psychological / Futures low), 22930 (Oct 22 low), 22500 (CBBC Bull heavy).

**Module 11: Prediction Summary**
- Base: Range bound / Slightly higher open? But data shows market already closed higher. The prediction is for *next* trading day (2026-11-02? or 2026-10-30 next session?). The prompt says "開盤預測總結" for "今日" (briefing_date 2026-10-30). Since the data shows the day session already happened (HK close 23313), the "pre-market" briefing is technically for the *next* session (night session or next day). However, the instruction says "今日開盤總判斷" at start. And "預測" at end for "開盤".
- I will assume the prediction is for the *next* trading session (Night session Oct 30 or Day session Nov 2). Given US futures down (NQ -2%), A50 down -0.7%, Asia down, A-share down. The HK market today closed strong (+1.5%) diverging from region. Tonight/Next day likely gap down.
- Base: Low open / Gap down.
- Gap range: Negative. HSI Cash Close 23313. Futures last 23312 (day session). Night session not shown. US Futures NQ -2%, ES -0.9%. A50 -0.7%.
- Estimated gap: -150 to -300 points?
- Base Low/High: 22900 - 23200.
- Prob: 0.6 for gap down.
- Key Signal: us_futures (NQ/ES) / A50 futures.

Now I will write the report. I need to be careful with citations. Use field names in brackets. No tables. No calculations.

Structure:
# 港股盤前市場簡報 2026-10-30

## 開盤總判斷
...

## 1. 隔夜美股盤後分析
...

## 2. 宏觀與資產
...

## 3. ADR 盤前折價
...

## 4. 夜期與期指
...

## 5. 南向資金
...

## 6. 權重板塊速覽
...

## 7. 港股今日焦點
...

## 8. CCASS 核心權重持倉變動（精簡版）
...

## 9. 牛熊證街貨分布分析
...

## 10. 關鍵支持/阻力位
...

## 11. 開盤預測總結
...
【預測】...

Let's draft.