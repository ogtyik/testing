# 每日港股簡報（2026-12-10，採集於恒指收市後）

> 數據時點：港股 2026-12-10 收盤 ｜ 美股收市 Dec 9 04:52PM EST ｜ 採集 2026-12-10 20:46 HKT
> 採集時窗：恒指收市後（2026-12-10 20:46（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-12-11
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-12-10 的盤後時段（所見為正式盤收盤值）；美股盤前時段進行中（07:46 ET）：gb_ 的 f[21..24] 是盤前價）

**數據可用性提示：**

- CCASS 持倉：數據暫缺（本期源取不到（2026-12-10），用上一份快照（數據日 2026-12-07））
- 數據校驗：ADR 所屬美股交易日 ['2026-12-09'] 與本期基準日 2026-12-10 不一致（可能美股休市或行情陈旧，請複核隔夜口徑）（標記為 suspect，請謹慎引用）
- 時窗/口徑：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股盤前時段進行中（07:46 ET）：gb_ 的 f[21..24] 是盤前價

---


> ⚠️ 本期校驗未完全通過：數據異常：ADR 所屬美股交易日 ['2026-12-09'] 與本期基準日 2026-12-10 不一致（可能美股休市或行情陈旧，請複核隔夜口徑）；數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）；數據異常：美股時窗：美股盤前時段進行中（07:46 ET）：gb_ 的 f[21..24] 是盤前價
## 1. 隔夜美股盤後分析
**總判斷**：美股常規盤（12 月 9 日）三大指數走勢分化，道指微跌、標普持平、納指小漲；美股盤前（12 月 10 日 04:00–09:30 ET）期指普遍下行，科技板塊盤前回落，對港股開盤構成向下傳導。  
**關鍵點**：  
1. 納指常規盤相對強勢（+0.16%），但盤前 NQ 期指跌 0.93%，暗示科技權重股開盤承壓。  
2. 七巨頭常規盤多數下跌（MSFT -3.98%、TSLA -4.30%），盤前僅 META、TSLA 微升，整體動能偏弱。  
3. 科技 ETF（XLK）盤前跌 0.93%，金融、能源等板塊盤前變化微小，市場風險偏好在盤前降溫。

## 2. 宏觀與資產
**總結**：美債收益率曲線正斜率（10Y-3M +69.4bp，derived.rates_curve.spread_10y3m_bp），無倒掛；美元指數 104.65 微跌，WTI 油價 82.44 美元（+0.52%），COMEX 黃金 3801 美元持平；VIX 現貨 20.73（-5.04%），VIX 期貨 20.72（+0.82%），波動率中樞下移但期貨微升，風險情緒偏緩和。

## 3. 夜期與期指
**總結**：恒指夜期收 22,447.62，較現貨收市 22,424.43 升水 23.19 點（futures.basis），期現基差為正；夜期漲 0.21%（futures.futures.pct），但 OI 本期暫缺（futures.oi_note）。非盤前採集窗口（timing.is_pre_open=false），期現差值僅反映基差結構，不作開盤缺口推演。外圍參考：NQ/ES 盤前跌 0.93%/0.63%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅供方向參考。

## 4. 南向資金
**總結**：最近結算日（12 月 10 日）南向淨流出 76.36 億（southbound.latest.total），滬股通 -23.31 億、深股通 -53.05 億，結束前一日淨流入 36.91 億的短暫回流，連續 1 日流出（southbound.history[-1].total），短期資金方向轉為流出。

## 5. 港股下一交易日焦點
**總結**：亞太主要指數已收盤，日經 +0.77%、韓國 +1.71%、台灣 +0.64%（global.asia.session_state=已收盤）；A 股三大指數全線上漲，滬指 +0.49%、深成指 +1.20%、創業板 +1.52%（global.a_share）。港股今日（12 月 10 日）收市恒指 -0.08%、科指 +0.74%（hsi_history.HSI[-1].pct, HSTECH[-1].pct），權重股分化：騰訊 +0.52%、美團 +0.82%、京東 +1.64%、百度 +1.54%，但小米 -1.54%、友邦 -3.57%、港交所 -1.30%（hk_stocks.stocks）。南向資金轉流出，短線觀察能否延續昨日「低開高走」走勢（derived.last_day_path.path）。

## 6. CCASS 核心權重持倉變動
本期核心權重持倉無顯著變動

## 7. 牛熊證街貨分布分析
**總結**：街貨比例熊佔 55.1%、牛佔 44.9%（cbbc_street.ratio），偏空結構未變。牛證重貨帶 21,800–21,899（798.2 張，cbbc_street.bull_heavy），距現貨 575 點；熊證重貨帶 22,700–22,799（735.9 張，cbbc_street.bear_heavy），距現貨 325 點，較接近現價，上破此帶易觸發殺熊。近 6 日牛熊街貨雙雙減少（牛 -18.0%、熊 -6.7%，cbbc_structure.bull_6d_trend/bear_6d_trend），籌碼整體消化中。攻擊目標以「相對期指張數」計：熊證攻擊位 22,750（距現貨 +325 點），牛證攻擊位 22,150（距現貨 -274 點）。

## 8. 期權與大戶持倉
**總結**：恒指期權 ATM IV 16.16%（options_pos.analysis.iv.HSI.atm），歷史分位 11.4%（偏廉），4 週下降 1.82 百分點；Put/Call IV skew 2.99（put 貴於 call），IV 減已實現波動 -0.34%（略平）。大戶持倉（11 月 13 日至 11 月 20 日週期）長短倉同步擴大約 19%（長倉 +18.9%、短倉 +18.6%，options_pos.analysis.participant.long_chg_pct/short_chg_pct），淨多倉增加 723 張，屬「跌市增倉」象限（quadrant），僅反映倉位規模擴大，非方向性看多。  
**回測證據**：恒指期貨持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035；期權 IV/Skew 80 項檢定 0 個顯著——均為狀態描述，非方向訊號。  
**硬限制**：參與者匿名、週頻、僅恒指期貨；HKEX 免費檔無 per-strike OI，不得用 IV 或成交量冒充持倉。產品中文名：HSI=恒指期貨、PHS=恒指期貨期權、MHI=小恒指期權、TCH=騰訊期權、ALB=阿里期權。

## 9. 開盤預測總結
**總結**：下一交易日（2026-12-11）傾向低開，概率參考外圍期指跌幅（NQ -0.93%、ES -0.63%）；開盤箱體 22,284–22,565（derived.box.box_low/box_high，參考收盤 ±0.5×近 5 日平均振幅）。反轉風險評分 1、震盪評分 1，均未達閾值（≥2），不提示反轉/震盪概率上升。  
**關鍵觀察**：  
1. 美股盤前期指明確下行，且 ADR 盤前折價較常規盤略擴（derived.open_bias.adr_common_delta -0.102pp），外圍向下動能較強。  
2. 散戶反指統計：歷史 22 樣本反指勝率 72.7%（prediction_review.retail_stats.contrarian_rate），當前代理投票一致偏空（derived.retail_proxies.crowd），反指提示偏多傾向，可作為低開後做多/避免追低的輔助參考。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **22 條**散户单边拥挤信号（另有 1 條待评估、5 條因方向分歧记为中性不下注）：**与散户反向**胜率 16/22 = 72.7%；顺散户方向胜率 6/22 = 27.3%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 9/12（75.0%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (but ADR and sector weight modules are cancelled), conclusion-first, no fabricated numbers, reference field names in parentheses, traditional Chinese, markdown output.

Key gates:
- ccass_sig=false → Module 6 only one line "本期核心權重持倉無顯著變動"
- night_sig=true → Module 3 writes normally
- retail_sig=true → retail appendix included (but user says not to write retail appendix? Actually gates.retail_sig=true means program will inject, but user says "唔寫散戶反指附錄（程式都唔會注入）" when false. Since it's true, I should include? Wait, the instruction says: "gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）". Since it's true, the program DID inject (there is prediction_review). But the user also says "正文唔准復述程式表/圖表已有嘅數字". The prediction_review is in the data. However, the module list only has 9 modules, and the retail appendix is separate. The instruction says "最後給出「今日重點觀察清單」（3-5 條）". The retail appendix is not a module. I think I should not write a separate retail appendix unless it's part of module 9? Actually the prediction_review is in the data, but the modules are fixed. The user says "散戶反指附錄同理：只寫統計總結（反指勝率＋當前擁擠方向），唔好羅列逐日記錄。" This suggests to include a summary in module 9 or as a separate appendix? The module 9 description says "散戶反指附錄同理：只寫統計總結...". So I should include a brief summary in module 9 or after? The instruction says "本模組到這裡結束：不要輸出任何 `【預測】direction=…` 之類...". So module 9 ends there. The retail appendix might be separate. But the user says "正文唔准復述程式表/圖表已有嘅數字". The prediction_review is a table. I'll include a brief summary in module 9 as part of "1–2 條最關鍵觀察" or as a separate line? Actually the module 9 says "1–2 條最關鍵觀察。散戶反指附錄同理：只寫統計總結...". So I'll include a sentence about retail contrarian stats in module 9.

Now, timing: collected at 2026-12-10 12:46 UTC, hk_phase=post_close, is_pre_open=false, target_date=2026-12-11. So we are writing for next trading day (2026-12-11) open. Must not say "今日開盤" but "下一交易日（2026-12-11）開盤".

US market: us_phase=us_pre (pre-market), ah_status=pre_session (not yet into after-hours). The us_afterhours rows show window=pre_market. So we must refer to "美股盤前" not "盤後". The indices are from regular close (Dec 9). The futures are as of 20:43 (HK time) which is 07:43 ET (pre-market). So we use futures for direction.

Let's go module by module.

## 1. 隔夜美股盤後分析
But note: ah_status=pre_session, us_phase=us_pre. The data shows indices regular_close for Dec 9. The after-hours are actually pre-market for Dec 10. The timing.note says "採集時今日已收市：預測與回填對應下一交易日開盤". The us_afterhours.note says "本期有 23 條時間戳落在 ET 04:00–09:30，屬**美股盤前**報價而非盤後，引用時必須寫「盤前」，不可當隔夜盤後". So we must describe US regular session (Dec 9) and then pre-market (Dec 10) moves.

Total judgment: US indices mixed on Dec 9 (DJI -0.01%, SPX +0.01%, IXIC +0.16%). Pre-market (Dec 10) futures down (ES -0.63%, NQ -0.93%, YM -0.79%). Megacaps mostly down in regular, mixed in pre-market. Key points: 1) Nasdaq outperformed; 2) Pre-market futures signal lower open; 3) Tech sector (XLK) down in pre-market.

## 2. 宏觀與資產
Rates: 10Y 4.937%, 3M 4.243%, spread +69.4bp (positive slope, not inverted). DXY 104.65 (-0.09%), WTI 82.44 (+0.52%), Gold 3801 (-0.02%), VIX 20.73 (-5.04%). VIX spot suspect? It's from yfinance_batch, not suspect. But VIX futures 20.719 (+0.82%). Summary: rates curve normal, USD stable, oil up, gold flat, vol down.

## 3. 夜期與期指
Night session: HSI futures last 22447.62, cash 22424.43, basis +23.19 (futures premium). Futures up 0.21% in night session (but note: futures data is as of 20:43 HK time, which is during HK post-close? Actually futures trade in night session. The data shows futures last 22447.62, prev 22400, change +47.62 (+0.21%). Cash close 22424.43. Basis 23.19. OI missing. Since timing.is_pre_open=false (post_close), we must not write "回補基差/低開壓力". Just state level and structure. Derived.open_bias.implied_gap_pts is null, note says not pre-open window. So no gap estimate. Only mention NQ/ES down ~0.9%/0.6%, beta 0.4-0.6 for direction reference.

## 4. 南向資金
Latest (2026-12-10): total net outflow -76.36亿 (southbound.latest.total). Shenzhen -53.05, Shanghai -23.31. Previous day (Dec 9) net inflow +36.91. So trend reversed to outflow. 1-day streak outflow. Chart shows 20-day MA? Not needed. Just summary.

## 5. 港股今日焦點
Asia indices: Nikkei +0.77%, Kospi +1.71%, Taiwan +0.64% (all closed). A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52%. HK stocks today (Dec 10) closed: HSI -0.08%, HSTECH +0.74% (from hsi_history last two entries). Key focus: Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, but Xiaomi -1.54%, AIA -3.57%, HKEX -1.30%. Southbound outflow. Derived: last day path "低開高走". So today's focus: whether follow-through after low open high close.

## 6. CCASS 核心權重持倉變動
ccass_sig=false → only one line: "本期核心權重持倉無顯著變動"

## 7. 牛熊證街貨分布分析
Status ok, data date 2026-12-10. Bull 44.9%, Bear 55.1%. Bull heavy band 21800-21899 (798.2), bear heavy 22700-22799 (735.9). Spot 22424.43. Distance to bear heavy 325 pts, bull heavy 575 pts. 6-day trend: both decreasing (bull -18%, bear -6.7%). Attack targets: bear band 22750 (325 pts away) - if break up, kill bears; bull band 22150 (274 pts down) - if fall, kill bulls. Since bear heavy closer, upside risk. Note: bands beyond 1000 pts not key.

## 8. 期權與大戶持倉
Options: HSI ATM IV 16.159 (rank 11.4%, low), 4w change -1.82, skew 2.99 (put IV > call), IV-RV -0.34 (IV slightly below realized). PHS similar. MHI similar. TCH ATM 28.34 (rank 46.4%), skew 0.19. ALB ATM 38.82 (rank 47.5%), skew 0.12. Participant: long and short OI both increased ~18.9% and 18.6% over week (Nov 13 to Nov 20), net long increased 723 contracts. Quadrant: "跌市增倉" (falling market with increasing OI). Verdicts: OI changes no predictive edge (|IC|<=0.035), IV/Skew no edge (0 significant). Must cite these. Hard limits: anonymous, weekly, only HSI futures. No per-strike OI. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.

## 9. 開盤預測總結
Derived: open_bias.implied_gap_pts null (not pre-open). But we have futures down, ADR discount, etc. Box: 22284-22565. Reversal risk score 1 (low). Oscillation score 1. Clues: ADR pre-market vs regular similar, previous day low-open high-close, volatility contraction, rates curve normal. Southbound outflow 1 day. Retail contrarian: 72.7% win rate, currently crowd bearish (contrarian bullish). Key observations: 1) US pre-market futures down ~0.9% NQ, implying lower open; 2) Bear certs heavy at 22700-22799 (325 pts away) could be magnet if gap up; 3) Retail contrarian signals bullish bias (crowd bearish). Probability: base scenario? Derived.open_bias has no implied gap. But we can say "低開機率較高" based on futures. However, must not invent probability numbers. Use derived.box for range. Reversal risk score 1 (<2) so no reversal probability increase. Oscillation score 1 (<2) no oscillation probability increase. Provide 1-2 key observations.

Now write in markdown with ## N. 模块名 headings.

Let's craft each module concisely.
```

</details>
