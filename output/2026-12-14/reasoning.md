The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 7 modules, each with a level-2 heading (## N. Module Name), conclusion-first, no fabricated numbers, reference data by field names in parentheses, traditional Chinese, concise professional tone. Also need to respect gates: ccass_sig=false => Module 5 only one line "本期核心權重持倉無顯著變動"; night_sig=true => Module 3 normal; retail_sig=true => include retail contrarian appendix (but user says not to write retail contrarian appendix? Actually gates.retail_sig=true means we should write it, but the instruction says "散戶反指附錄（程式都唔會注入）" when false. Since it's true, we should include? However the user says "v5.8 模組 gate... gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since retail_sig=true, we should write it? But the user also says "正文唔准復述程式表/圖表已有嘅數字" and "正文唔准出現字段路徑英文串". The retail contrarian appendix is in prediction_review.markdown. I need to include a summary in Module 6? Actually Module 6 is "牛熊證街貨分布分析". The retail contrarian is separate appendix. The instruction says "最後給出「今日重點觀察清單」（3-5 條）". Also "ADR 盤前折價、權重板塊速覽、**港股今日焦點、開盤預測總結（v5.29 用戶取消）** 已退出，唔好再寫。" So we have 7 modules as listed.

Let's parse data and write each module.

First, overall judgment: The data is collected at 2026-12-14 04:26 UTC (12:26 HKT). HK phase is intraday (market open). US phase is us_closed (market closed). ah_status settled (after-hours final). target_date is 2026-12-15 (next trading day). So this briefing is for next trading day (2026-12-15) pre-market? Actually timing.is_pre_open=false, so we are in intraday. The briefing should refer to "下一交易日（2026-12-15）" for opening predictions.

Now module by module.

## 1. 隔夜美股盤後分析
- US indices: DJI -0.31%, SPX +0.28%, IXIC +1.09% (regular close). After-hours: mostly slight gains (tech +0.19%, financial +0.48%, energy +0.75%, etc). Megacaps: NVDA +1.56% regular, AH +0.25%; AAPL -0.81% regular, AH +0.39%; MSFT -0.38% regular, AH +0.2%; GOOGL -1.15% regular, AH +0.68%; AMZN +1.0% regular, AH +0.49%; META +5.85% regular, AH +0.79%; TSLA +0.37% regular, AH +1.37%.
- Sectors: Tech +1.21%, Energy -4.81%, Utilities -2.5%, Financials -0.66%.
- US futures (ES +0.59%, NQ +0.28%, YM +0.58%, VIX -1.03%, A50 +0.04%).
- ah_status settled, so final after-hours values.
- Transmission to HK: US tech strength, futures up, A50 flat. Positive bias.

Conclusion: 美股三大指數收盤分化，納指領漲逾1%，科技板塊領漲；盤後普遍小幅上揚，期指（ES/NQ/YM）同步走高，富時A50期貨持平。對港股開盤構成正面支撐。

Key points: 1) 納指大漲1.09%，科技股領漲；2) 盤後期指全線上揚，風險情緒緩和（VIX期貨跌1%）；3) 中概股ETF（KWEB）盤後微升，富時中股（FXI）微跌。

## 2. 宏觀與資產
- Rates: 10Y 4.883%, 5Y 4.734%, 3M 4.245%. Spread 10Y-3M = +63.8bp (positive slope, not inverted). 2Y missing.
- DXY 105.50 (-0.01%).
- WTI 77.9 (+0.91%), Gold 3722.76 (-0.56%).
- VIX spot 23.25 (-11.36%), but VIX futures -1.03%.
- VHSI 暫缺.

Conclusion: 美債收益率曲線維持正斜率（10Y-3M +63.8bp），美元指數企穩，油價微升，金價回落，VIX現貨大跌但期貨僅微跌，風險情緒略有緩和。

## 3. 夜期與期指
- HK futures: HSI futures last 22277.05, cash HSI 22265.56 (as of 12:05). Basis 11.49 (suspect). Night session? The futures data is as of 2026-12-14 11:59:59 (day session close). The note says "期貨時點 11:59:59 疑為日盤收盤價，基差僅供參考". Since timing.is_pre_open=false, we should not talk about "回補基差/低開壓力". The derived.open_bias.implied_gap_pts is null, note says non-pre-open window.
- US futures up (ES +0.59%, NQ +0.28%). Beta 0.4-0.6.
- OI data: status ok, but OI note says main contract OI 143,665 (as of 2026-12-11). Live OI 142,863 (ongoing session). OI change +4,580 1-day.
- night_sig=true, so we write normal.

Conclusion: 恒指期貨夜盤（實為日盤收盤）報22277點，較現貨升水約11點（基差存疑），美股期指夜間上揚（ES +0.59%、NQ +0.28%），按恒指對納指隔夜beta≈0.4–0.6粗算，僅作方向參考。持倉量續增，顯示多空雙方加碼。

## 4. 南向資金
- Latest (2026-12-11): total net inflow +88.19億人民幣 (sh2hk +64.98, sz2hk +23.2). Deal 979.7億.
- History: previous day -76.36, before that +36.91, +98.31, -96.34, etc. 5-day sum +50.71 (derived.flow.south_5d_sum). Streak: 1 day inflow.
- Chart is synthetic.

Conclusion: 最新結算日（12月11日）南向資金淨流入88.19億元，連續1日流入，近5日累計流入50.71億元，資金面偏支持。

## 5. CCASS 核心權重持倉變動
- gates.ccass_sig=false => only one line: "本期核心權重持倉無顯著變動". The ccass_diff.status is "same_date", note says both snapshots data date 2026-12-11 (T+1 lag). So we output that line.

## 6. 牛熊證街貨分布分析
- cbbc_street.status ok, date 2026-12-11 (T+1). Ratio: 牛證 38.6% : 熊證 61.4%.
- Bull heavy band 21800-21899 (1145.8), bear heavy band 22700-22799 (708.2).
- Spot 22265.56. Distance to bull heavy: -416 pts (below), to bear heavy: +484 pts (above).
- Bull 6d trend: overall decrease -18.5%; Bear 6d trend: flat -0.7%.
- Structure: bull bands below spot, bear bands above spot. Attack bear at 22600-22699 (466.2, dist 384 pts). Attack bull at 21800-21899 (1145.8, dist 416 pts).
- Note: data date 2026-12-11 (after market close). Not real-time.

Conclusion: 牛熊證街貨（12月11日收市後）熊佔61.4%佔優，牛證重倉帶在21800-21899（距現貨416點下方），熊證重倉帶在22700-22799（距現貨484點上方）；近6日牛證總量顯著減少18.5%，熊證大致持平。回落至21800一帶可觸發殺牛，上破22600一帶可觸發殺熊。

## 7. 期權與大戶持倉
- options_pos.analysis: IV skew for HSI 2.95 (put IV - call IV), ATM IV 16.22% (rank 11.9%, 4-week change -1.75%). Skew 4-week change +0.25%. IV minus RV20 (16.03%) = +0.19%.
- Participant: long OI 154,264 (90.4% of market), short OI 151,448 (88.75%), net long 2,816 (increase 723). Long chg +18.9%, short chg +18.6%. Quadrant: 跌市增倉 (price down, OI up).
- Verdicts: OI changes no predictive edge (|IC|≤0.035). IV/Skew backtest 0 significant.
- Hard limits: participants anonymous, weekly, only HSI futures; no per-strike OI.
- Roll suspect: OI daily shows roll suspect flagged.

Conclusion: 恒指期權隱波偏低（ATM IV 16.2%，歷史11.9%分位），Put/Call IV差（skew）2.95點微升，大戶持倉雙向增倉（長倉+18.9%、短倉+18.6%），淨多倉擴大至2,816張，屬「跌市增倉」格局。回測顯示持倉增減倉與IV/Skew均無顯著預測邊際，僅作狀態描述。

Now the "今日重點觀察清單" (3-5 items):
1. 美股科技股領漲帶動港股科技權重，關注騰訊、美團、小米等開盤表現。
2. 南向資金連續流入，若持續將提供下行支撐。
3. 牛熊證街貨熊佔優，上方22600-22700熊證密集，突破易觸發殺熊；下方21800-21900牛證密集，回落易觸發殺牛。
4. 恒指期貨升水微小，美股期指正向，開盤參考正向缺口但幅度有限。
5. 期權隱波處於低位分位，波動率交易關注反彈機會。

Now produce markdown with ## headings. Ensure no English field paths. Use Chinese terms. No tables. No repeated numbers from charts. Use parentheses with field names like (derived.open_bias.es_pct) etc. But instruction: "需要引用數字時，直接寫數值並括號標注字段名即可". So I can write "ES期貨 +0.59%（derived.open_bias.es_pct）". But also "正文唔准出現字段路徑英文串（括號入面 derived.xxx／southbound.latest.total 之類）——要講就用中文口徑". So I should not put derived.open_bias.es_pct in parentheses. Instead, I should just say "ES期貨升0.59%". But they said "直接寫數值並括號標注字段名即可". There's a conflict. The later rule says not to show field paths. I'll follow the later rule: use Chinese description, no field paths. But they also said "需要引用數字時，直接寫數值並括號標注字段名即可". I think they want something like "ES期貨升0.59%（ES期貨漲幅）". But to be safe, I'll just write numbers without field references, as the charts will show numbers. The instruction: "正文唔准復述程式表/圖表已有嘅數字（收盤、漲跌幅、流量、OI 等）——文字只講判斷同行動含義。" So I should not repeat numbers that are in charts. But I need to give some numbers for context. I'll give minimal numbers.

Let's write each module concisely.

Note: Module 5 only one line.

Now produce final answer.