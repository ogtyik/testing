The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 7 modules, each with a level-2 heading (## N. Module Name), conclusion-first, no fabricated numbers, reference data by field names in parentheses, traditional Chinese, concise professional tone. Also need to respect gates: ccass_sig=true, night_sig=true, retail_sig=true so all modules 3,5,6 are active. No "今日開盤/今日焦點" because timing.is_pre_open=true? Actually timing.is_pre_open=true, so we are pre-open for target_date 2026-12-14. The instruction says: "時間指代：timing.is_pre_open=false 或非交易日採集時，全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date）」。" Since is_pre_open=true, we CAN use "今日開盤" etc. But the user also said "港股今日焦點、開盤預測總結（v5.29 用戶取消） 已退出，唔好再寫。" So we should not write "今日焦點" or "開盤預測總結". We'll just write the 7 modules.

We must not repeat numbers from tables; just give judgment and key data points in parentheses with field names.

Let's parse data for each module.

Module 1: 隔夜美股盤後分析
- timing.ah_status = "settled" (美股盤後已收市，最終值)
- timing.us_phase = "us_afterhours", us_phase_note = "美股盤後時段進行中（19:49 ET）：盤後數值為進行中快照" but ah_status settled means final values.
- Indices: DJI -0.31%, SPX +0.28%, IXIC +1.09% (regular close). After hours: sectors mostly up slightly. Megacaps: NVDA +1.56% regular, AH +0.59%; AAPL -0.81% regular, AH +0.24%; MSFT -0.38% regular, AH +0.38%; GOOGL -1.15% regular, AH +0.5%; AMZN +1.0% regular, AH +0.32%; META +5.85% regular, AH +0.32%; TSLA +0.37% regular, AH +0.64%.
- Sectors: Tech +1.21%, Financial -0.66%, Energy -4.81%, Consumer Discretionary +0.8%, Industrial +0.66%, Consumer Staples -0.7%, Utilities -2.5%, Healthcare -0.1%, Materials +0.22%.
- US futures (as of 2026-12-14 08:46): ES +0.6%, NQ +0.46%, YM +0.59%, VIX futures -1.42%, A50 +0.42%.
- Conclusion: US markets mixed but tech strength, futures up, positive for HK open.

Module 2: 宏觀與資產
- Rates: 10Y 4.883%, 5Y 4.734%, 3M 4.245%, spread 10Y-3M = +63.8bp (positive slope, not inverted). 2Y missing.
- DXY 105.46 (-0.04%), VIX 23.25 (-11.36%), WTI 77.59 (+0.51%), Gold 3758 (+0.38%).
- VHSI 暫缺.
- Conclusion: Rates curve normal, USD stable, risk off (VIX down), commodities up.

Module 3: 夜期與期指
- futures: HSI futures last 22396.52, prev 22210, change +186.52 (+0.84%). HSI cash last 22227.41 (2026-12-11). Basis = 169.11 (futures premium). basis_suspect false.
- OI: 143,665 contracts (2026-12-11), +4,580 1-day, +3,933 5-day, +126,471 20-day, pct rank 88.8%.
- derived.open_bias.implied_gap_pts = 169.1 (same as basis). Note: "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向".
- timing.is_pre_open=true, so we can mention implied gap.
- Conclusion: Night session futures up ~0.84%, premium 169 pts, implying gap up open. OI rising with price up (long building).

Module 4: 南向資金
- southbound.latest: 2026-12-11 total net buy 88.19億人民幣 (sh2hk 64.98, sz2hk 23.2). Deal 979.7.
- History: recent days fluctuating, but 5-day sum = 50.71 (derived.flow.south_5d_sum). Streak: 1 day inflow.
- Conclusion: Net inflow 88.19bn, continuing inflow trend.

Module 5: CCASS 核心權重持倉變動
- ccass_diff.status = ok, cur_date 2026-12-11, prev_date 2026-12-10.
- Moved for 5 stocks: 00700, 09988, 00941, 00005, 02800.
- Key changes: 
  - 00700: CITIBANK -5.74M shares (-0.96%), MORGAN STANLEY +4.75M (+1.5%), HSBC +3.24M (+0.11%).
  - 09988: HSBC +10.75M (+0.16%), CITIBANK +10.25M (+0.25%), STAN CHART -4.92M (-0.76%).
  - 00941: A00003 +2.28M (+0.11%), A00004 +1.34M (+0.15%), UBS -1.64M (-1.21%).
  - 00005: HSBC +4.73M (+0.28%), UBS -2.43M (-1.15%), A00003 -1.06M (-0.07%).
  - 02800: A00003 +13.24M (+5.52%), BNP PARIBAS +9.76M (+3.49%), UBS +4.97M (+4.88%).
- ccass_max_pct = 5.517 (largest single participant pct change).
- Conclusion: Northbound (A00003/A00004) mixed, custodian banks (HSBC, CITI, SC) net buying, investment banks (Morgan Stanley, UBS) mixed. Overall institutional accumulation.

Module 6: 牛熊證街貨分布分析
- cbbc_street.status = ok, date 2026-12-11.
- Ratio: 牛證 38.6% : 熊證 61.4% (bear heavy).
- Bull heavy band: 21800-21899 (1145.8), Bear heavy band: 22700-22799 (708.2).
- Spot 22227.41. Dist to bull heavy: -377.9 pts, to bear heavy: +522.1 pts.
- 6-day trend: Bull total OI down -18.5%, Bear flat -0.7%.
- Attack bear band: 22600-22699 (466.2) at 22650, dist 422.6 pts. Attack bull band: 21800-21899 (1145.8) at 21850, dist -377.4 pts.
- Conclusion: Bear certs dominate, heavy bear band above spot, heavy bull band below. Downside risk to bull band, upside resistance at bear band.

Module 7: 期權與大戶持倉
- options_pos.analysis: IV for HSI atm 16.22% (rank 11.8%, 4w chg -1.75%), skew 2.95 (4w chg +0.25). PHS atm 17.60% (rank 14%, 4w chg -0.93%), skew 2.81 (4w chg -0.07). MHI atm 16.22% (rank 11.9%, 4w chg -1.75%), skew 3.58 (4w chg +0.76). TCH atm 27.57% (rank 39.7%, 4w chg -10.17%), skew 1.87 (4w chg +1.70). ALB atm 36.32% (rank 36.4%, 4w chg -20.88%), skew 2.41 (4w chg +2.43).
- Participant: Long OI total 154,264 (90.4% of market), Short OI 151,448 (88.75%), Net long 2,816 (+723 vs prev week). Quadrant: 跌市增倉 (price down, OI up).
- Verdicts: 1) Futures OI changes no predictive edge (|IC|≤0.035). 2) IV/Skew backtest 0 significant out of 80 tests.
- Hard limits: participants anonymous, weekly, only HSI futures; no per-strike OI.
- Conclusion: IV low historically, skew modestly positive; large specs net long increasing in falling market (short covering?); no actionable signals from OI or IV.

Now produce the briefing with 7 modules, each with ## N. 模块名. Include "今日重點觀察清單" at end (3-5 items). Use traditional Chinese.

Must not repeat numbers from tables; just reference field names in parentheses. Eg: "美股三大指數收盤呈現科技領漲、能源領跌格局（dji.pct -0.31%、spx.pct +0.28%、ixic.pct +1.09%）". But we cannot list each stock. Just summary.

Also note: "正文唔准出現字段路徑英文串（括號入面 derived.xxx／southbound.latest.total 之類）——要講就用中文口徑". So in parentheses we should use Chinese field names? The instruction says: "需要引用數字時，直接寫數值並括號標注字段名即可". But also "正文唔准出現字段路徑英文串（括號入面 derived.xxx／southbound.latest.total 之類）——要講就用中文口徑". So we should use Chinese labels like "恒指期貨升水" etc. But we can use the field names as they appear in data? The example says "括號標注字段名". Probably we can use the JSON keys but in Chinese? Safer to use Chinese descriptors: e.g., "（夜期升水 169 點）". But the rule says "括號標注字段名". I'll use the field names as they appear in the data (like "implied_gap_pts") but that's English. The instruction says not to use English field paths. So maybe we should just write the number and in parentheses write the Chinese name of the metric, e.g., "（隱含缺口 169 點）". I'll do that.

Also "每個模組只寫簡易總結、唔好羅列——數字看圖（圖表區），文字講結論". So each module just 1-2 sentences.

Let's craft.

Module 1: 隔夜美股盤後分析
- Conclusion: 美股正式盤科技股領漲、能源顯著回落，盤後普遍微升，期指全線高開，對港股開盤構成正面支撐。
- Key points: 三大指數收盤道指 -0.31%、標普 +0.28%、納指 +1.09%（us_market.indices）；科技板塊 +1.21%、能源 -4.81%（us_market.sectors）；七巨頭盤後多上揚（us_afterhours.rows）；期指 ES +0.6%、NQ +0.46%、A50 +0.42%（us_futures.futures）。

Module 2: 宏觀與資產
- Conclusion: 美債收益率曲線維持正斜率（10Y-3M +63.8bp），美元指數企穩，VIX 回落顯示風險偏好修復，油金雙升。
- Key points: 10 年期 4.88%、3 個月 4.24%（rates_assets.yields）；美元指數 105.46（rates_assets.dxy）；VIX 23.25（rates_assets.vix）；WTI 77.59、黃金 3758（rates_assets.commodities）；VHSI 暫缺。

Module 3: 夜期與期指
- Conclusion: 恒指夜期收報 22396 點，升水 169 點（futures.basis），隱含高開 169 點（derived.open_bias.implied_gap_pts），持倉量創近期高位（futures.oi.oi 143,665 張，歷史分位 88.8%），多頭增倉意圖明確。
- Key points: 夜期漲幅 +0.84%（futures.futures.pct）；基差 169 點（futures.basis）；未平倉合約單日 +4,580 張（futures.oi.d1）。

Module 4: 南向資金
- Conclusion: 最新結算日南向淨買入 88.19 億人民幣（southbound.latest.total），連續單日流入，五日累計淨流入 50.71 億（derived.flow.south_5d_sum），資金面偏多。
- Key points: 滬港通 +64.98 億、深港通 +23.20 億（southbound.latest.sh2hk、sz2hk）；成交額 979.7 億（southbound.latest.deal）。

Module 5: CCASS 核心權重持倉變動
- Conclusion: 核心權重股近期 CCASS 差分顯示託管銀行（滙豐、花旗、渣打）整體增持，北向通道（A00003/A00004）分歧，投行席位（摩根士丹利、瑞銀）方向不一，整體機構倉位微增。
- Key points: 02800 獲 A00003 大幅增持 +5.52%（ccass_diff.moved.02800[0].delta_pct）；00700 花旗減持 -0.96%、摩根士丹利增持 +1.50%（ccass_diff.moved.00700）；09988 滙豐、花旗雙雙增持約 +0.16%、+0.25%（ccass_diff.moved.09988）；最大單一參與者變動幅度 5.52%（gates.ccass_max_pct）。

Module 6: 牛熊證街貨分布分析
- Conclusion: 街貨以熊證佔優（牛熊比 38.6%:61.4%，cbbc_street.ratio），重貨帶分佈於現貨上下兩側：牛證重倉 21800-21899（距現貨 -378 點），熊證重倉 22700-22799（距現貨 +522 點），六日牛證總量顯著減少 -18.5%（derived.structure.bull_6d_net_pct），熊證大致持平，下行殺牛風險較大，上行阻力在 22600-22699 檔位（derived.structure.attack_bear.band）。
- Key points: 牛證最重倉帶 21800-21899（1145.8 張，cbbc_street.bull_heavy）；熊證最重倉帶 22700-22799（708.2 張，cbbc_street.bear_heavy）；攻擊目標：上破 22650 易殺熊、回落 21850 易殺牛（derived.structure.attack_bear、attack_bull）。

Module 7: 期權與大戶持倉
- Conclusion: 恒指期權隱波處於歷史低位（ATM IV 16.2%，分位 11.8%，options_pos.analysis.iv.HSI.atm_rank），Put/Call 偏度溫和正向（skew 2.95），大戶持倉淨多頭增加至 2,816 張（options_pos.analysis.participant.net_last），但回測顯示持倉變化與 IV/偏度均無預測邊際（options_pos.analysis.verdicts），僅供狀態參考。
- Key points: 三大底層 IV 均低於四週前（HSI -1.75%、PHS -0.93%、MHI -1.75%，options_pos.analysis.iv.*.atm_chg_4w）；參與者長短倉雙增、淨多頭擴大（participant.long_chg_pct +18.9%、short_chg_pct +18.6%）；四象限「跌市增倉」（participant.quadrant）；硬性限制：參與者匿名、週頻、僅恒指期貨、無逐行權未平倉量。

Now the 重點觀察清單 (3-5 items):
1. 夜期升水 169 點指向高開，開盤後能否守住 22300 關口。
2. 南向資金連續流入能否延續，關注 900 億人民幣關口。
3. 牛熊證街貨熊佔優，下行殺牛帶 21800-21899 距現貨僅 378 點，回調風險。
4. 期權隱波歷史低位，波動率壓縮或預示突破臨近。
5. CCASS 託管銀行增持核心權重，機構資金流向偏多。

Now produce final markdown.