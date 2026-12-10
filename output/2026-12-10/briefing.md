# 每日港股簡報（2026-12-10，採集於恒指收市後）

> 數據時點：港股 2026-12-10 收盤 ｜ 美股盤中 Dec 10 09:38AM EST ｜ 採集 2026-12-10 22:45 HKT
> 採集時窗：恒指收市後（2026-12-10 22:45（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-12-11
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-12-10 的盤後時段（所見為正式盤收盤值）；美股**正在盤中**（09:45 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市）

**數據可用性提示：**

- 時窗/口徑：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股**正在盤中**（09:45 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）；數據異常：美股時窗：美股**正在盤中**（09:45 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市
## 1. 隔夜美股盤後分析
**總判斷**：美股正在盤中（09:45 ET），三大指數常規盤收盤呈現道指跌 0.77%、標普跌 0.14%、納指漲 0.22%（us_market.indices.*.regular_close）；盤後期指顯示 ES 微跌 0.05%、NQ 升 0.22%、A50 升 0.18%、VIX 期貨跌 2.03%（us_futures.futures.*），外圍風險情緒緩和，對港股開盤構成輕微正面傳導。  
**關鍵點**：  
1. 板塊分化：科技（XLK）漲 0.28%、工業（XLI）跌 1.33%、材料（XLB）跌 1.35%（us_market.sectors.*）。  
2. 七巨頭盤後擴散：NVDA 盤後漲 3.02%、TSLA 漲 1.23%、BABA 漲 0.46%、AAPL 跌 0.72%（us_afterhours.rows[*].after_hours.pct），但 ah_status=pre_session，數據屬前一日盤後快照。  
3. 期指為方向代理：NQ 升 0.22%、A50 升 0.18%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考。

## 2. 宏觀與資產
**總結**：美債收益率曲線正斜率（10Y-3M +69.4bp，未倒掛）（derived.rates_curve.spread_10y3m_bp），美元指數 104.65 微跌 0.09%（rates_assets.dxy），WTI 升 1.22% 至 83.01、COMEX 金跌 0.17% 至 3795，VIX 現貨 20.73 跌 5.04%（rates_assets.vix），VHSI 暫缺。

## 3. 夜期與期指
**結論**：恒指期貨 22440.65，升水現貨 16.22 點（futures.basis），基差結構偏正常，OI 139,085 張（日增 2,706 張）（futures.oi.oi），夜期與現貨同屬當日數據，差值僅反映期現基差，不構成回補壓力。  
**開盤指向**：非盤前窗口（post_close），implied_gap_pts 為 null（derived.open_bias.implied_gap_note）；外圍 NQ 升 0.22%、ES 跌 0.05%，按 beta≈0.4–0.6 粗算僅供方向參考。

## 4. 南向資金
**結論**：最新結算日（2026-12-10）南向淨流出 76.36 億人民幣（southbound.latest.total），滬股通流出 23.31 億、深股通流出 53.05 億（southbound.latest.sh2hk/sz2hk），連續 1 日流出，近 5 日淨流入合計僅 0.33 億（derived.flow.south_5d_sum），趨勢轉弱。

## 5. 港股下一交易日焦點
**亞太指數**：日經 225 收漲 0.77%、韓國 KOSPI 漲 1.71%、台灣加權漲 0.64%（global.asia.*，session_state=已收盤），A 股三大指數盤中上漲（上證 +0.49%、深證 +1.20%、創業板 +1.52%）（global.a_share.*，session_state=盤中）。  
**港股焦點**（推測）：權重股騰訊 +0.52%、美團 +0.82%、京東 +1.64%、百度 +1.54% 領漲，小米 -1.54% 拖累；銀行股滙控 +0.31%、建行 +0.20% 企穩，科技與內需消費板塊相對強勢（hk_stocks.stocks.*）。

## 6. CCASS 核心權重持倉變動

| 股票 | 席位 | 類別 | Δ股數 | Δ佔總持股 | 注記 |
|---|---|---|---|---|---|
| 02800 | A00003 CHINA SECURITIES DEPOSITORY AND CLEARING | 北水 | -51,488,500 | -0.943% | Δ≈-0.943% 總持股；新入場（2026-12-04 起） |
| 02800 | C00010 CITIBANK N.A. | 外資託管 | -41,070,510 | -0.753% | Δ≈-0.753% 總持股 |
| 02800 | C00039 STANDARD CHARTERED BANK (HONG KONG) LTD | 外資託管 | -30,572,700 | -0.560% | Δ≈-0.560% 總持股 |
| 00005 | C00010 CITIBANK N.A. | 外資託管 | -12,538,415 | -0.197% | Δ≈-0.197% 總持股 |
| 00005 | C00019 THE HONGKONG AND SHANGHAI BANKING | 混合最大戶 | +11,705,668 | +0.184% | Δ≈+0.184% 總持股；連續 5 日吸籌 |
| 02800 | C00093 BNP PARIBAS | 外資託管 | +9,934,730 | +0.182% | Δ≈+0.182% 總持股；連續 3 日減倉 |
| 09988 | C00010 CITIBANK N.A. | 外資託管 | -19,160,285 | -0.116% | Δ≈-0.116% 總持股 |
| 00941 | C00039 STANDARD CHARTERED BANK (HONG KONG) LTD | 外資託管 | -5,478,824 | -0.097% | Δ≈-0.097% 總持股 |
| 00005 | C00093 BNP PARIBAS | 外資託管 | -4,754,419 | -0.075% | Δ≈-0.075% 總持股 |
| 02800 | C00019 THE HONGKONG AND SHANGHAI BANKING | 混合最大戶 | -3,878,182 | -0.071% | Δ≈-0.071% 總持股；連續 3 日減倉 |

> 散戶 vs 機構背離（top-seat 口徑、T+1）：散戶券商合計 +595,000 股 vs 託管銀行合計 -108,798,190 股（差額 +109,393,190；北水 -50,174,348）。散戶券商合計 vs 託管銀行合計嘅差分（top-seat 口徑、T+1 披露；散戶流入＋機構流出＝派發背離信号）

> 類別席位合計 Δ（股）：外資託管 -116,866,158、混合最大戶 +15,645,360、北水 -50,174,348、投行(對沖) +9,844,517、本地銀行 +8,067,968、散戶券商 +595,000。⚠ 投行席位多為對沖倉、唔係方向性看法；分類係概率標籤、唔係身份證。
**結論**：差分區間 2026-12-07→2026-12-10（ccass_diff.cur_date/prev_date）。  
**關鍵變動**：  
- 02800（Tracker Fund）：A00003（中國結算）減持 5,149 萬股（-33.58%，佔總股本 -0.94%）、C00010（花旗）減 4,107 萬股（-4.54%）、C00039（渣打）減 3,057 萬股（-9.53%）；C00093（法巴）增 993 萬股（+3.52%）。  
- 00700：C00010 減 492 萬股（-0.82%）、C00019（滙豐）增 187 萬股（+0.06%）、A00003 增 165 萬股（+0.26%）。  
- 09988：C00010 減 1,916 萬股（-0.46%）、C00019 增 902 萬股（+0.14%）、B01161（UBS）增 724 萬股（+1.29%）、C00040（工銀）增 690 萬股（+2.22%）。  
- 00005：C00010 減 1,254 萬股（-3.33%）、C00019 增 1,171 萬股（+0.70%）、C00093 減 475 萬股（-4.93%）。  
**異常席位**：02800 A00003 新入場大幅減倉（Δ≈-0.94% 總股本）；  
**背離**：散戶券商淨流入 59.5 萬股、託管銀行淨流出 1.09 億股，派發背離 1.09 億股（ccass_analysis.divergence.diff）。

## 7. 牛熊證街貨分布分析
**結論**：數據日 2026-12-10 收市後（cbbc_street.date），牛證佔 45.2%、熊證 54.8%（cbbc_street.ratio），六日趨勢牛證減 5.8%、熊證增 5.8%（derived.structure.bull_6d_net_pct/bear_6d_net_pct）。  
**重貨帶**：牛證最重 21800-21899（861.6 張），距現貨 22424 下方 274 點→回落至此易殺牛；熊證最重 22700-22799（776.9 張），距現貨上方 326 點→上破易殺熊（derived.structure.attack_bull/bear）。超過 1,000 點外圍帶不列關鍵位。

## 8. 期權與大戶持倉
**結論**：HSI ATM IV 16.16%（歷史 11.4 分位，偏廉）、4 週下降 1.82%、IV-RV -0.34（保險金平）；PHS ATM IV 18.52%（23.2 分位）、IV-RV +2.02（偏貴）（options_pos.analysis.iv.HSI/PHS）。大戶長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%），長短同增→倉位規模擴大，非方向性；長短淨差 +2,816 張（描述非預測）（options_pos.analysis.participant.long_last/short_last/net_last）。  
**回測證據**：持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035；IV/Skew 80 檢定 0 個顯著（options_pos.analysis.verdicts[0]/[1]）。  
**硬限制**：參與者匿名、週頻、僅恒指期貨；HKEX 免費檔無 per-strike OI，不得用 IV 冒充持倉。

## 9. 開盤預測總結
**基準情景（箱體震盪，概率偏高）**：參考收盤 22,424，開盤箱體 22,284–22,565（derived.box.box_low/box_high，非全日區間）。震盪評分 2、反轉評分 2（derived.oscillation_score/reversal_risk_score），均 ≥2 提示區間整理與反轉概率上升。  
**方向傾向**：外圍 NQ +0.22%、A50 +0.18% 偏正，按 beta≈0.4–0.6 粗算約 +40 至 +130 點方向參考；ADR 同口徑常規盤 +0.72% vs 延展 +0.96%，差距收窄 0.24pp（derived.open_bias.adr_common_delta）；  
**關鍵觀察**：  
  


---

### 下一交易日重點觀察清單
1. **恒指開盤是否落入 22,284–22,565 箱體**，突破上沿 22,565 或下沿 22,284 才確立方向。  
  
  
  


---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **22 條**散户单边拥挤信号（另有 1 條待评估、5 條因方向分歧记为中性不下注）：**与散户反向**胜率 16/22 = 72.7%；顺散户方向胜率 6/22 = 27.3%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 9/12（75.0%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）
> ⚠️ 出现连续两期牛熊街貨 as_of 相同的情况：T+1 披露滞后，该期的①号票沿用的是上期数值，统计里要按「未更新」看待。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (some cancelled), conclusion-first, no fabricated numbers, reference field names in parentheses, traditional Chinese, markdown with ## headings, and a final watchlist.

Key constraints from the prompt:
- Modules 1-9 as specified (ADR and sector weight modules cancelled).
- Gates: ccass_sig=true (write module 6), night_sig=true (write module 3), retail_sig=true (write retail appendix).
- Do not repeat table numbers; only interpret.
- Use field names in parentheses for citations.
- No intra-day layer content.
- No three-system technical analysis.
- Final watchlist 3-5 items.

Let me parse the data and write each module.

First, overall assessment: timing.is_pre_open=false, target_date=2026-12-11. So "下一交易日（2026-12-11）" for open prediction.

Module 1: Overnight US analysis.
- US indices: DJI -0.77%, SPX -0.14%, IXIC +0.22% (regular close). us_phase=us_regular (market still in session at collection time 09:45 ET). So must phrase as "美股正在盤中（09:45 ET），上述為盤中最新價" per timing.us_phase_note.
- Sectors: Tech +0.28%, Financial -0.29%, Industrial -1.33%, Materials -1.35%.
- Megacap: META +2.49%, TSLA +1.12%, MSFT +0.74%, others slightly down.
- After-hours: NVDA +3.02%, TSLA +1.23%, BABA +0.46%, AAPL -0.72%. But ah_status=pre_session (not yet in after-hours). So after-hours data is from previous day (Dec 9 18:55 ET). Note: window_mix unknown.
- Futures: ES -0.05%, NQ +0.22%, YM -0.84%, VIX futures -2.03%, A50 +0.18%.
- Transmission to HK: US futures mixed, A50 slightly up, VIX futures down suggesting risk-off easing.

Module 2: Macro & Assets.
- Rates: 10Y 4.937%, 3M 4.243%, spread +69.4bp (positive slope, not inverted). derived.rates_curve.curve_state says normal.
- DXY 104.65 (-0.09%), VIX 20.73 (-5.04%), WTI 83.01 (+1.22%), Gold 3795.38 (-0.17%).
- VHSI: write "暫缺".

Module 3: Night Futures & Futures.
- HSI futures last 22440.65, cash 22424.43, basis +16.22 (futures premium). night_sig=true so write full.
- OI: 139,085 (settled), live 123,120 (next session). OI increased +2,706 1-day.
- Basis structure: futures premium 16 pts, small. Since is_pre_open=false, both same day, difference is just basis, not gap fill pressure.
- Open bias: derived.open_bias.implied_gap_pts=null, note says not pre-open window, so no gap estimate. Use NQ/ES beta 0.4-0.6 for directional reference only.

Module 4: Southbound Funds.
- Latest (2026-12-10): total net outflow -76.36亿 RMB (sh2hk -23.31, sz2hk -53.05). Deal 797.85亿.
- Trend: previous day +36.91 inflow, today outflow. 5-day sum +0.33 (near zero). Streak: 1 day outflow.
- Chart-driven: mention synthetic chart (HSI candle + daily net flow + 20MA).

Module 5: HK Today Focus.
- Asia indices: Nikkei +0.77%, KOSPI +1.71%, Taiwan +0.64% (all closed). A-shares: SH +0.49%, SZ +1.20%, ChiNext +1.52% (intraday as of 2026-12-10). Must phrase as "今日盤中（截至 xx:xx UTC）" for Asia indices since session_state=已收盤? Actually global.asia shows session_state=已收盤 for Nikkei/KOSPI, Taiwan also closed. So can treat as previous close. But timing.is_pre_open=false, so "下一交易日" for HK open. For Asia indices, they are already closed for Dec 10, so it's "上一交易日收盤表現". However instruction: "session_state=盤中未收盤時必須寫「今日盤中（截至 xx:xx UTC）」，不得表述為昨日收盤表現；已收盤才可當作上一交易日收盤引用". They are closed, so can reference as previous close.
- HK stocks: Tencent +0.52%, Meituan +0.82%, JD +1.64%, Baidu +1.54%, Xiaomi -1.54%, HSBC +0.31%, banks mixed. Focus: tech rebound, property? No property data. Weighted sectors: tech up, financials flat.

Module 6: CCASS Core Weight Changes.
- ccass_sig=true, status=ok. Diff from 2026-12-07 to 2026-12-10.
- Key moves:
  - 02800 (Tracker Fund): A00003 (China Clear) -51.49M shares (-33.58% of its holding, -0.94% total issued), C00010 (Citibank) -41.07M (-4.54%), C00039 (StanChart) -30.57M (-9.53%). C00093 (BNP) +9.93M (+3.52%).
  - 00700: C00010 -4.92M (-0.82%), C00019 +1.87M (+0.06%), A00003 +1.65M (+0.26%).
  - 09988: C00010 -19.16M (-0.46%), C00019 +9.02M (+0.14%), B01161 (UBS) +7.24M (+1.29%), C00040 (ICBC) +6.90M (+2.22%), C00093 -5.49M (-2.76%).
  - 00005: C00010 -12.54M (-3.33%), C00019 +11.71M (+0.70%), C00093 -4.75M (-4.93%).
  - 00941: C00039 -5.48M (-2.38%), C00019 -3.07M (-0.40%), A00003 -1.28M (-0.06%).
- Anomalies: 02800 A00003 large reduction (new entry since Dec 4). 00005 C00019 continuous 5-day accumulation. 09988 C00019 continuous 5-day accumulation. Divergence: retail +595k vs custodian -108.8M (distributive divergence).
- Categories: foreign custodian -116.9M, mixed max holder +15.6M, northbound -50.2M, IB hedge +9.8M, local bank +8.1M, retail broker +0.6M.

Module 7: CBBC Street Distribution.
- Status ok, date 2026-12-10 (T+1 settled). Ratio: Bull 45.2% : Bear 54.8%.
- Bull heavy band: 21800-21899 (861.6). Bear heavy band: 22700-22799 (776.9).
- Spot 22424.43. Distance to bull heavy: -274.4 pts (below). Distance to bear heavy: +325.1 pts (above).
- Attack targets: Bear certs at 22700-22799 (326 pts away) - break above triggers bear kill. Bull certs at 22100-22199 (274 pts away) - pullback triggers bull kill.
- 6-day trend: Bull OI decreased -5.8%, Bear OI increased +5.8%.
- Note: bands beyond 1000 pts not key.

Module 8: Options & Large Position.
- HKEX options: IV skew data for HSI, PHS, MHI, TCH, ALB.
- HSI ATM IV 16.159% (11.4%ile historic), 4w change -1.82%, skew 2.99 (+0.29 4w). IV-RV = -0.34 (cheap).
- PHS ATM IV 18.52% (23.2%ile), 4w change -0.01%, skew 2.9. IV-RV = +2.02 (expensive).
- MHI similar to HSI.
- TCH ATM IV 28.34% (46.4%ile), 4w change -9.41%.
- ALB ATM IV 38.82% (47.5%ile), 4w change -18.38%.
- Participant OI: Long total 154,264 (+18.9%), Short total 151,448 (+18.6%), Net +2,816 (increase 723). Both long/short expanded -> position size increase, not directional. Net long-short = +2,816 (descriptive not predictive).
- Quadrant: falling market rising OI (跌市增倉).
- Verdicts: OI changes no edge (|IC|<=0.035). IV/Skew no edge (0 significant). Must cite.
- Hard limits: anonymous, weekly, only HSI futures. No per-strike OI.

Module 9: Open Prediction Summary.
- Derived: open_bias.implied_gap_pts=null (not pre-open). Box: 22284-22565 (ref close 22424 ± 0.5*avg 5d range 140).
- Oscillation score 2 (>=2) -> range-bound probability up. Reversal risk score 2 (>=2) -> reversal probability up.
- Clues: ADR same-calibre comparison (regular +0.72% vs extended +0.96%, narrowing 0.24pp). US regular & after-hours same direction. Previous day was low-open high-walk (-95 gap, +76 close vs open). Open votes 3 up / 2 down balanced. Volatility contraction. 6-day street: bear up, bear down -> pessimistic crowded, break above bear heavy could trigger short-cover rally. Rate curve normal.
- Directional bias: NQ +0.22%, ES -0.05%, A50 +0.18% -> slightly positive external. Beta 0.4-0.6 -> ~+40 to +130 pts directional reference.
- Probability: Base scenario (range-bound) high. Low open total prob? Not specified. Use derived.box.
- Key observations: 1) Bear cert heavy at 22700-22799 (326 pts) as upside catalyst. 2) Southbound outflow -76.36bn continues, but 5d sum near zero.

Retail Appendix: Contrarian win rate 72.7% (16/22). Crowd bearish (2 votes bear). Contrarian side: long/avoid low open.

Now write each module with conclusion first, then key data points. Use field names in parentheses. No tables. Keep concise.

Let's draft.
```

</details>
