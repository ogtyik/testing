# 每日港股盤前簡報（2026-12-11）

> 數據時點：港股 2026-12-10 收盤 ｜ 美股收市 Dec 10 04:26PM EST ｜ 採集 2026-12-11 00:48 UTC
> 採集時窗：盤前窗（2026-12-11 08:48（北京/港時間））｜ 美股盤後口徑：live ｜ 本期預測對應交易日：2026-12-11
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 標準盤前窗：預測對應今日開盤（注意：2026-12-10 的盤後時段仍在進行（ET 16:00–20:00），數值為進行中快照，非最終收市價；美股盤後時段進行中（19:48 ET）：盤後數值為進行中快照）

**數據可用性提示：**

- 時窗/口徑：美股盤后可能仍在進行：本輪 AH 數值為進行中快照
- 時窗/口徑：美股時窗：美股盤後時段進行中（19:48 ET）：盤後數值為進行中快照

---


> ⚠️ 本期校驗未完全通過：數據異常：美股盤后可能仍在進行：本輪 AH 數值為進行中快照；數據異常：美股時窗：美股盤後時段進行中（19:48 ET）：盤後數值為進行中快照
## 1. 隔夜美股盤後分析
**總判斷**：美股常規盤大幅下挫，科技股領跌；盤後時段跌幅收窄但整體偏軟，期指延續下行，對港股開盤構成明顯利空傳導。  
**關鍵點**：
- 三大指數常規盤收低：道指 -3.13%、標普 -2.91%、納指 -3.03%（us_market.indices.*.regular_close/pct），科技板塊（XLK）跌 4.15% 領跌（us_market.sectors.科技.pct）。
- 七巨頭全線下挫：英偉達 -5.46%、微軟 -3.56%、谷歌 -3.74% 領跌（us_market.megacap.*.regular_close/pct）。
- 盤後快照（截至 19:48 ET，ah_status=live）顯示多數權重股跌幅收窄，但納指期貨 (NQ) 仍跌 0.59%、標普期貨 (ES) 跌 0.22%、A50 跌 0.81%（us_futures.futures.*.pct），方向延續性偏空。
- 富時中概 ETF (KWEB) 盤後 -0.3%、富時中股 (FXI) -0.11%（us_afterhours.rows[?].after_hours.pct），離岸中概股相對抗跌。

## 2. 宏觀與資產
**總結**：利率曲線維持正斜率（10Y-3M +68.9bp，未倒掛），美元指數走強，大宗商品回落，VIX 期貨微升但現貨數據異常僅供參考。  
**關鍵數據**：
- 美債收益率：10Y 4.929%、5Y 4.775%、3M 4.240%，10Y-3M 息差 +68.9bp（derived.rates_curve.spread_10y3m_bp），曲線狀態為正斜率（derived.rates_curve.curve_state）。
- 美元指數 (DXY) 105.70，日漲 1.0%（rates_assets.dxy.pct/last）。
- WTI 原油 80.92 美元（-1.21%），COMEX 黃金 3,682.97 美元（-1.68%）（rates_assets.commodities.*.pct）。
- VIX 現貨 26.23（+26.53%，suspect=true，僅供參考），VIX 期貨 +0.16%（rates_assets.vix.suspect/last/pct；us_futures.futures.VIX期貨.pct）。
- VHSI 暫缺（無免費源）。

## 3. 夜期與期指
**總結**：恒指夜期收 22,128.7，較現貨收盤貼水 295.7 點（basis=-295.73），隱含低開約 296 點（derived.open_bias.implied_gap_pts）；持倉量處高位分位（83.1%），但回測顯示無方向邊際。  
**關鍵數據**：
- 夜期最新 22,128.7（-1.21%），基差 -295.73（futures.futures.last/change/pct/basis），現貨參考收盤 22,424.43（futures.hsi_cash.last）。
- 隱含缺口 -295.7 點為盤前窗口唯一開盤缺口估計（derived.open_bias.implied_gap_pts/implied_gap_note）。
- 主連持倉 139,085 張（已結算 2026-12-10），1/5/20 日增倉 +2,706/+4,839/+121,924 張，歷史分位 83.1%（futures.oi.oi/d1/d5/d20/oi_pct_rank），象限「跌市增倉」（futures.oi.quadrant_5d）。
- 回測結論：ΔOI 對前瞻收益 IC 全部 |IC|≤0.035，無可用邊際（futures.oi.verdict）。
- 外盤參考：NQ 跌 0.59%、ES 跌 0.22%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考。

## 4. 南向資金
**總結**：最近結算日（2026-12-10）南向淨流出 76.36 億人民幣（southbound.latest.total），連續 1 日流出（derived.flow.south_streak_dir/ south_streak_days），但近 5 日合計微流入 0.33 億（derived.flow.south_5d_sum），趨勢方向尚未形成單邊。  
**關鍵數據**：
- 滬港通 -23.31 億、深港通 -53.05 億（southbound.latest.sh2hk/sz2hk），成交額 797.85 億（southbound.latest.deal）。
- 歷史顯示流向波動較大，近期曾出現單日 ±200 億級別變化（southbound.history_full）。

## 5. 港股今日焦點
**總結**：亞太盤中日經 225 跌 2.87%（截至 00:46 UTC，global.asia.日經225.session_state/pct），韓股、台股已收盤分別跌 1.27%、0.88%（global.asia.韓國KOSPI/台灣加權.pct/as_of）；A 股三大指數集體上漲（上證 +0.49%、深證 +1.20%、創業板 +1.52%）（global.a_share.*.pct）。港股權重股呈現分化：騰訊 +0.52%、美團 +0.82%、京東 +1.64%、百度 +1.54% 上漲，但阿里 -0.58%、小米 -1.54% 下跌（hk_stocks.stocks.*.pct），反映資金在外圍利空下防守性配置內需與平台經濟，屬推測。  
**關鍵數據**：
- 恒指現貨收 22,424.43（-0.08%），成交 1,816.68 億港元（hsi_history.HSI[-1].close/amount_yi_hkd）。
- 權重股成交額：騰訊 52.11 億、阿里 39.10 億、美團 16.53 億（hk_stocks.stocks.*.turnover_yi_hkd）。

## 6. CCASS 核心權重持倉變動
**總結**：五隻核心股（00700/09988/00941/00005/02800）在 2026-12-09→10 區間呈現分化增減倉，中國結算滬深兩條通道（A00003/A00004）合併計算後，02800 獲滬股通大幅增持 1.38 億股（+135.6%），00700/09988/00941/00005 變動幅度均在 ±1% 以內。  
**關鍵變動**（ccass_diff.moved.*）：
- 00700：花旗 (C00010) +380 萬股（+0.64%）、滙豐 (C00019) +181 萬（+0.06%），摩根士丹利 (B01274) -168 萬（-0.53%）、高盛 (B01451) -136 萬（-0.37%），中國結算深圳 (A00004) +110 萬（+0.23%）。
- 09988：花旗 (C00010) -409 萬（-0.10%），中國結算深圳 (A00004) +357 萬（+0.39%），法巴 (C00093) -182 萬（-0.94%），中國結算上海 (A00003) +134 萬（+0.13%）。
- 00941：花旗 (C00010) +234 萬（+1.33%），中國結算深圳/上海 (A00004/A00003) 合增 154 萬，UBS (B01161) -70 萬（-0.51%）。
- 00005：滙豐 (C00019) +115 萬（+0.07%），花旗 (C00010) +57 萬（+0.16%），法巴 (C00093) -55 萬（-0.60%）。
- 02800：中國結算上海 (A00003) 巨增 1.38 億股（+135.62%），法巴 (C00093) -1,182 萬（-4.05%），其餘參與者微增。

## 7. 牛熊證街貨分布分析
**總結**：街貨比例熊佔 54.8%、牛 45.2%（cbbc_street.ratio），熊證重貨帶 22,700-22,799（776.9 張）距現貨 326 點，牛證重貨帶 21,800-21,899（861.6 張）距現貨 575 點；六日趨勢熊增牛減（bear_6d_up=true, +5.8% / bull_6d_up=false, -5.8%）（derived.structure.bear_6d_up/bull_6d_up/bear_6d_net_pct/bull_6d_net_pct），悲觀佔優，上破 22,700 易觸發殺熊軋空，回落 21,800 易殺牛。  
**關鍵數據**：
- 數據日期 2026-12-10 收市後（cbbc_street.date/cadence），非即時。
- 牛證總街貨 5,625.0、熊證 3,354.6（相對期指張數口徑，derived.structure.bull_total_oi/bear_total_oi）。
- 攻擊目標：熊證 22,750（326 點）、牛證 22,150（-274 點）（derived.structure.attack_bear/bull.mid/dist_pts）。
- 30 日趨勢圖（相對期指張數）與一年合成圖（份數口徑，HKEX 月度包）見圖表區，兩圖口徑不同不可混算。

## 8. 期權與大戶持倉
**總結**：恒指期權 ATM IV 16.16%（歷史分位 11.4%，偏廉），4 週下降 1.82%，IV 略低於已實現波動 16.5%（iv_minus_rv=-0.34%）；大戶長短倉同步擴張（長倉 +18.9%、短倉 +18.6%），淨多倉微增 723 張，屬倉位規模擴大而非方向性睇多；Skew 2.99%（put IV 高於 call），4 週微升 0.29%。回測證據：持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035；IV/Skew 80 項檢定 0 個顯著——均為狀態描述，非方向訊號。  
**關鍵數據**（options_pos.analysis.*）：
- HSI：ATM IV 16.159%（atm_rank 11.4%）、atm_chg_4w -1.82%、skew 2.99%、skew_chg_4w +0.29%、rv20 16.5%、iv_minus_rv -0.34%。
- 參與者持倉（截至 2026-11-20 週）：長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%）、市場 OI 170,646 張、淨多 2,816 張（+723），象限「跌市增倉」（options_pos.analysis.participant.long_last/short_last/mkt_oi/quadrant）。
- 硬限制：參與者匿名、每週更新、僅恒指期貨；HKEX 免費檔無 per-strike OI，不可用 IV/成交量冒充持倉。
- 產品中文名：HSI=恒指期貨、PHS=恒指期貨期權、MHI=小恒指期權、TCH=騰訊期權、ALB=阿里期權。
- 換月跳變標記：單日 |ΔOI|>25% 時必須標記，不可當真加倉。

## 9. 開盤預測總結
**總結**：開盤傾向低開，隱含缺口約 296 點（derived.open_bias.implied_gap_pts），基準情景為低開震盪於箱體 22,284–22,565（derived.box.box_low/box_high）；反轉風險評分 2（derived.reversal_risk_score≥2）顯示低開高走概率上升，線索包括：上一交易日已演練低開高走、波動收縮、六日街貨熊增牛減、美股常規盤與盤後同向下行、ADR 同口徑盤後跌幅擴大、利率曲線正斜率無倒掛（derived.reversal_clues）。低開總概率（含低開高走）較高，若開盤跌破箱體下沿 22,284 並企穩，可關注殺熊軋空向 22,700 重貨帶反彈；若直接向下擊穿 22,150 牛證重貨帶，則延續下行。  
**重點觀察**：
1. 熊證重貨帶 22,700-22,799（326 點）能否在午前被觸發，引發短線軋空。
2. 南向資金連續流出是否反轉，以及散戶反指勝率 73.9%（偏空時反指勝率 70.0%）（prediction_review.retail_stats.contrarian_rate/by_crowd.偏空.rate）提供反向支撐。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **23 條**散户单边拥挤信号（另有 1 條待评估、6 條因方向分歧记为中性不下注）：**与散户反向**胜率 17/23 = 73.9%；顺散户方向胜率 6/23 = 26.1%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 10/13（76.9%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing in Traditional Chinese based on the provided JSON data. I need to follow the strict structure of 9 modules (since ADR and sector weight modules are cancelled). Each module should have a conclusion first, then key data support. I must not fabricate numbers, only use provided data. I must reference field names in parentheses when citing numbers. I must handle suspect data appropriately. I must output in Markdown with ## N. Module Name headings.

Let me analyze the data and write each module.

First, check timing: timing.is_pre_open = true, target_date = 2026-12-11. So we are predicting today's open (2026-12-11). The briefing date is 2026-12-11.

Module 1: Overnight US Stocks Analysis
- US indices: DJI -3.13%, SPX -2.91%, IXIC -3.03% (regular close). After-hours: mostly slightly negative or mixed. Timing: us_phase = "us_afterhours", ah_status = "live". So we must phrase as "截至 19:48 ET 的盤後進行中快照".
- Sectors: Technology (XLK) -4.15% regular, -0.71% after-hours. Financials -2.72% regular, +0.16% after-hours. Energy -1.64% regular, +0.06% after-hours. etc.
- Megacaps: NVDA -5.46% regular, -0.47% after-hours; AAPL -3.08% regular, -0.13% after-hours; MSFT -3.56% regular, -0.54% after-hours; GOOGL -3.74% regular, -0.91% after-hours; AMZN -2.97% regular, -0.36% after-hours; META -0.28% regular, -1.28% after-hours; TSLA -0.33% regular, -0.57% after-hours.
- Futures: ES -0.22%, NQ -0.59%, YM -0.09%, VIX futures +0.16%, A50 -0.81%.
- Conclusion: US stocks sold off sharply in regular session, tech leading. After-hours slightly mixed but mostly lower. Futures point to further downside. Negative for HK open.

Module 2: Macro & Assets
- Rates: 10Y 4.929%, 5Y 4.775%, 3M 4.240%. Spread 10Y-3M = +68.9bp (positive slope, not inverted). derived.rates_curve.spread_10y3m_bp = 68.9 >0, so cannot write "倒掛".
- DXY: 105.70, +1.0%.
- WTI: 80.92, -1.21%. Gold: 3682.97, -1.68%.
- VIX spot: 26.23, +26.53% but suspect=true. So only cite VIX futures +0.16%.
- VHSI: not available, write "暫缺".

Module 3: Night Futures & Futures
- HSI futures: last 22128.7, change -271.3 (-1.21%), basis -295.73 (futures discount). Futures as of 2026-12-11 02:59:58, cash as of 2026-12-10. timing.is_pre_open=true, so we can talk about gap. derived.open_bias.implied_gap_pts = -295.7. Only one gap estimate allowed. OI: 139,085 (settled 2026-12-10), live 123,120 (ongoing session). OI change +2,706 1-day, +4,839 5-day, +121,924 20-day. Quadrant: "跌市增倉". But verdict says no predictive edge.
- Must not write "回補基差/低開壓力" because timing.is_pre_open=false? Actually timing.is_pre_open=true, so we are in pre-open. The rule says: "timing.is_pre_open=false 時（夜期與現貨同為當日數據，差值只是基差）唔好寫「回補基差/低開壓力」". Since is_pre_open=true, we can mention gap. But we must use derived.open_bias.implied_gap_pts as the only gap estimate. Also mention NQ/ES change and beta 0.4-0.6 for directional reference.

Module 4: Southbound Funds
- Latest: 2026-12-10, total net outflow -76.36 billion RMB (southbound.latest.total). Shenzhen -53.05, Shanghai -23.31. Streak: 1 day outflow (south_streak_dir = "流出", south_streak_days = 1). 5-day sum +0.33 (slight net inflow over 5 days). History shows volatility.

Module 5: HK Today Focus
- Asia indices: Nikkei 225 -2.87% (session_state = "盘中未收盘", as_of 2026-12-11 00:46 UTC). Must write "今日盤中（截至 00:46 UTC）". Kospi and TWII are previous close (2026-12-09) because dropped_partial. A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52% (as of 2026-12-10? Actually global.a_share data seems latest). 
- HK focus: based on weight stocks and sector strength. Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, but Alibaba -0.58%, Xiaomi -1.54%. Banks mixed. Tech heavyweights up, but US tech down sharply. Divergence.

Module 6: CCASS Core Weight Changes
- Status ok, date 2026-12-10, prev_date 2026-12-09. Changes for 5 stocks: 00700, 09988, 00941, 00005, 02800.
- Need to summarize net changes by participant with ID. For each stock, highlight largest delta. Merge A00003 and A00004 as ChinaClear via Shanghai/Shenzhen Connect (not "northbound").
- Example: 00700: Citibank (C00010) +3.80M shares (+0.64%), HSBC (C00019) +1.81M (+0.06%), Morgan Stanley (B01274) -1.68M (-0.53%), Goldman (B01451) -1.36M (-0.37%), ChinaClear Shenzhen (A00004) +1.10M (+0.23%), Standard Chartered (C00039) -0.96M (-0.27%).
- 09988: Citibank -4.09M (-0.10%), ChinaClear Shenzhen +3.57M (+0.39%), BNP Paribas -1.82M (-0.94%), ChinaClear Shanghai +1.34M (+0.13%), BOC HK +0.49M (+0.13%), UBS +0.40M (+0.07%).
- 00941: Citibank +2.34M (+1.33%), ChinaClear Shenzhen +0.84M (+0.10%), ChinaClear Shanghai +0.70M (+0.04%), UBS -0.70M (-0.51%), BOC HK +0.52M (+0.16%), HSBC +0.23M (+0.03%).
- 00005: HSBC +1.15M (+0.07%), Citibank +0.57M (+0.16%), BNP Paribas -0.55M (-0.60%), Standard Chartered +0.51M (+0.21%), ChinaClear Shanghai -0.35M (-0.02%), Hang Seng Bank -0.22M (-0.04%).
- 02800: ChinaClear Shanghai +138.10M (+135.62% huge), BNP Paribas -11.82M (-4.05%), HSBC +1.46M (+0.10%), Standard Chartered +0.77M (+0.27%), Bank Consortium Trust +0.42M (+0.20%), BOC HK +0.26M (+0.07%).
- Note: ChinaClear Shanghai (A00003) and Shenzhen (A00004) are separate channels.

Module 7: CBBC Street Distribution
- Status ok, date 2026-12-10. Ratio: Bull 45.2% : Bear 54.8% (cbbc_street.ratio). Bull heavy band 21800-21899 (861.6), Bear heavy band 22700-22799 (776.9). Spot 22424.43. Distance to bear heavy: 325.6 pts (derived.structure.attack_bear.dist_pts). Distance to bull heavy: -274.4 pts (attack_bull.dist_pts). 6-day trend: Bull decreasing -5.8%, Bear increasing +5.8% (bull_6d_trend, bear_6d_trend). 
- Interpretation: Bear certificates above current level (22700-22799) -> if market rises above, bear certs get killed (short squeeze). Bull certificates below (21800-21899) -> if market falls to there, bull certs get killed. Since bear heavy is closer (325 pts vs 575 pts), upside break more likely to trigger squeeze. But bear heavy >1000 pts? No, 325 pts < 1000, so it's a key level. Bull heavy 575 pts also <1000. Both are key.
- 30-day trend (relative futures contracts) and 1-year history (units) are in charts.

Module 8: Options & Large Position
- HKEX options: IV skew (put IV - call IV) for HSI: 2.99% (2026-12-10), down from 3.54% (2026-12-08). ATM IV 16.159%, historical percentile 11.4% (low). 4-week change -1.82%. IV - RV20 = -0.34% (IV slightly below realized vol). 
- Participant data: weeks Nov 9-13 and Nov 16-20 (latest two weeks). Long OI total increased from 129,739 to 154,264 (+18.9%), Short OI from 127,646 to 151,448 (+18.6%). Net long increased from 2,093 to 2,816 (+723). Both long and short expanded -> position size expansion, not directional. Quadrant: "跌市增倉" (falling market with increasing OI). 
- Verdicts: 1) Futures OI changes backtest: 1,398 days, all |IC| ≤ 0.035, no edge. 2) IV/Skew backtest: 151 samples, 80 tests, 0 significant. Must cite these.
- Restrictions: participants anonymous, weekly, only HSI futures. No per-strike OI. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.
- No entry/exit/stop loss.

Module 9: Open Prediction Summary
- derived.open_bias.implied_gap_pts = -295.7 (gap down). derived.box.box_low = 22284, box_high = 22565. reversal_risk_score = 2 (>=2, so mention reversal/oscillation probability up). reversal_clues list 6 items. oscillation_score = 1 (<2). 
- Direction bias: gap down ~296 pts, but with reversal risk (previous day was low open high close, volatility compression, bear certs crowded). Probability: base scenario (gap down) maybe 60%? But need to phrase as "基准情景" probability for a specific path. The user says: "給「基准情景」概率時要講明佢係哪一條路徑嘅概率；要表達「低开总概率」就另寫相加". So we can say: "低開基準情景（缺口向下約 296 點）概率約 60%，若加上低開高走反轉路徑，低開總概率約 70%。" But we must not invent numbers not in data. The data doesn't give probabilities. We can only say "傾向低開" and mention reversal risk score 2. We'll say "開盤傾向低開，隱含缺口約 296 點（derived.open_bias.implied_gap_pts），基準情景為低開震盪；反轉風險評分 2（derived.reversal_risk_score）顯示低開高走概率上升。"
- Box range: 22284-22565.
- Key observations: 1) Bear cert heavy at 22700-22799 (325 pts away) could trigger short squeeze if breached. 2) Southbound outflow continuing, but retail contrarian signal bullish (73.9% win rate). 3) US tech after-hours weakness may weigh.

Now, write each module with conclusion first, then key data. Use field references in parentheses. No tables. Keep concise.

Let's start.
```

</details>
