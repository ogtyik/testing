The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 7 modules, each with a level-2 heading (## N. Module Name), conclusion-first, no fabricated numbers, reference data by field names in parentheses, traditional Chinese, concise professional tone. Also need to respect gates: ccass_sig=true, night_sig=false, retail_sig=true.

Let me parse the data and write each module.

First, note timing: collected 2026-12-15 04:55 UTC, hk_phase intraday, us_phase us_closed, ah_status settled. target_date 2026-12-16. is_pre_open false. So we are in intraday, not pre-open. The briefing is for next trading day (2026-12-16). Must not say "今日開盤" but "下一交易日（2026-12-16）".

Module 1: 隔夜美股盤後分析. Need total judgement 1-2 sentences + up to 3 key points. Use timing.ah_status = settled (美股盤後已收市，本表為該交易日盤後最終值). US indices: DJI -1.01%, SPX -1.15%, IXIC -1.18%. Sectors: Tech -1.85%, Financial -1.2%, Energy -0.92%, Cons Disc +0.14%, Industrial -0.84%, Cons Staples -0.26%, Utilities +0.81%, Healthcare -0.59%, Materials -1.52%. Megacaps mostly down except AMZN +0.35%, TSLA +3.84%. After-hours: mostly up slightly (NVDA +0.27%, AAPL +0.26%, MSFT +0.64%, etc). US futures: ES +0.66%, NQ +0.44%, YM +0.66%, VIX futures -1.8%, A50 -0.52%. So overnight US equities down, but futures up, after-hours slightly up. Transmission to HK: negative US close but positive futures may support.

Module 2: 宏觀與資產. Rates: 10Y 4.859%, 5Y 4.705%, 3M 4.263%, spread 10Y-3M +59.6bp (positive slope, not inverted). DXY 105.96 (+0.43%), WTI 77.77 (+0.32%), Gold 3719.56 (+0.81%), VIX 24.61 (+5.85%). VHSI 暫缺.

Module 3: 夜期與期指. gates.night_sig=false, so only one line: "基差無顯著變化". But also need to mention night session? The instruction: gates.night_sig=false → 模組 3 標題下只留一行「基差無顯著變化」（結論由程式嘅期貨/夜期影響塊承擔）. So just that line.

Module 4: 南向資金. Latest date 2026-12-14: total net inflow 50.69億人民幣 (sh2hk 29.71 + sz2hk 20.97). 2-day streak inflow. Trend: recent days mixed but latest positive.

Module 5: CCASS 核心權重持倉變動. ccass_sig=true. Need 1-2 sentences: which side (northbound/retail/institutional) leading and magnitude. Data shows changes for 00700, 09988, 00941, 00005, 02800, 07300. Key moves: 02800 ABN AMRO huge increase +241.5% (delta 184.5M shares), A00003 -47.2% (-113M). 00700: Morgan Stanley +1.76%, Citi -0.87%, A00003 +0.2%, etc. 09988: Morgan Stanley -7.54%, Merrill -22.6%, BNP +3.16%, A00003 -0.33%, HSBC +0.05%, Citi +0.08%. 00941: IB -8.48%, SCB -1.39%, UBS -2.27%, A00004 +0.29%, A00003 +0.09%, Futu +2.8%. 00005: HSBC +0.2%, BNP +2.5%, Citi -0.58%, A00003 -0.13%, UBS -0.63%, A00004 -1.16%. 07300 small changes. Need to summarize: northbound (A00003/A00004) mixed, institutional (custodians) mixed, brokerages (Morgan Stanley, UBS) reducing in some, increasing in others. Overall maybe slight reduction in northbound for 09988, 00005; increase for 00700. But must not list per participant. Just say "北向資金（A00003/A00004）於核心權重股呈現分化，滬股通（A00003）於騰訊(00700)微增、阿里(09988)及中移動(00941)微減、匯控(00005)微減；深股通（A00004）於中移動微增、其餘微減。託管商及券商席位整體淨減倉，摩根士丹利於騰訊增倉、於阿里大幅減倉；瑞銀、花旗多股減倉。" But need to be concise.

Module 6: 牛熊證街貨分布分析. Status ok, date 2026-12-14. Bull 40%, Bear 60%. Bull heavy band 21800-21899 (1376.9), Bear heavy band 22700-22799 (815.5). Spot 22056.41. Dist to bull heavy 207 pts, bear heavy 693 pts. 6-day trend both decreasing. Need to write: street bull/bear ratio, heavy bands distance, trend.

Module 7: 期權與大戶持倉. IV skew: HSI ATM IV 16.26% (rank 12.4%), skew 3.11 (put-call IV diff). Participant data: long OI increased 18.9%, short OI increased 18.6%, net long +723 contracts. Quadrant: 跌市增倉. Verdicts: OI changes no predictive edge; IV/Skew no edge. Must mention hard constraints: anonymous, weekly, only HSI futures; no per-strike OI; roll suspect.

Now produce final answer with markdown headings. Ensure each module starts with ## N. Module Name. No extra commentary. Use traditional Chinese. No field paths in parentheses? The instruction: "需要引用數字時，直接寫數值並括號標注字段名即可". So I can write like "恒指期貨基差 4.59 點（derived.open_basis）" but better use Chinese field names: "基差 4.59 點（futures.basis）". However they said "正文唔准出現字段路徑英文串（括號入面 derived.xxx／southbound.latest.total 之類）——要講就用中文口徑". So I should not put English field paths. Instead, just say "基差 4.59 點" without parentheses? But they said "直接寫數值並括號標注字段名即可". The field name in Chinese? Probably they want the Chinese label like "基差" or "南向淨流入". I'll use Chinese descriptors in parentheses.

Let's craft each module.

Module 1: 
Total judgement: 美股三大指數全線收跌，科技股領跌，但盤後及期指普遍反彈，對港股開盤構成正面支撐。
Key points: 1) 道指、標普、納指收跌 1.0%-1.2%，科技板塊跌 1.85%，七巨頭除特斯拉、亞馬遜外普跌。2) 盤後交易顯示科技股普遍小幅回升（輝達 +0.27%、微軟 +0.64%），標普期貨 +0.66%、納指期貨 +0.44% 暗示隔夜風險偏好修復。3) 中概股 ETF（KWEB）盤後 +0.41%、富時中股（FXI）盤後 +0.45%，ADR 折價收窄，利好港股權重股。

Module 2:
Total: 10年期美債收益率 4.86%，3個月 4.26%，利差 +59.6 基點（正斜率，無倒掛）；美元指數 105.96 微升，黃金創新高，VIX 升至 24.6 反映風險厭惡稍增。VHSI 暫缺。

Module 3: just "基差無顯著變化"

Module 4:
Total: 最新結算日（12月14日）南向資金淨流入 50.69 億人民幣（滬股通 29.71 億、深股通 20.97 億），連續 2 日淨流入，短期資金面偏支持。

Module 5:
Total: CCASS 核心權重股持倉變動顯示北向通道（A00003/A00004）分化，滬股通於騰訊微增、阿里及中移動微減；深股通於中移動微增、其餘微減。託管商及券商席位整體淨減倉，摩根士丹利於騰訊增倉、於阿里大幅減倉；瑞銀、花旗多股減倉。02800 現 ABN AMRO 巨額增持（+241.5%），但 A00003 大幅減持（-47.2%），屬換倉性質。

Module 6:
Total: 牛熊證街貨（12月14日數據）牛證佔 40%、熊證 60%，熊證佔優。牛證最重倉帶 21800-21899（1376.9 張），距現貨 22056 僅 207 點，回落至此易觸發殺牛；熊證重倉帶 22700-22799（815.5 張），距現貨 693 點。近 6 日牛熊街貨總量雙雙下降（牛 -18.4%、熊 -5.9%），顯示投機熱情降溫。

Module 7:
Total: 恒指期權 ATM 隱波 16.26%（歷史 12.4 分位），Put-Call IV Skew 3.11 個百分點，隱波溢價 0.24%。大戶持倉（截至 11月20日週）長短倉雙增約 19%，淨多倉 +723 張，處於跌市增倉象限。回測顯示持倉增減倉與 IV/Skew 均無預測邊際（IC 全部 |IC|≤0.035），僅供狀態參考。注意：數據匿名、週頻、僅恒指期貨，無逐行權持倉，換月跳變已標記。

Now produce final markdown.