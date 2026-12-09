# 每日港股簡報（2026-12-09，採集於恒指盤中）

> 數據時點：港股 2026-12-08 收盤 ｜ 美股收市 Dec 8 04:27PM EST ｜ 採集 2026-12-09 05:43 UTC
> 採集時窗：恒指盤中（2026-12-09 13:43（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-12-10
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（尚未進入 2026-12-09 的盤後時段（所見為正式盤收盤值））

**數據可用性提示：**

- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析
美股三大指數正式盤收高（道指 +0.63%、標普 +0.48%、納指 +0.84%），但盤後期指全線回落（ES -0.61%、NQ -1.07%、YM -0.47%），科技七巨頭盤後普遍下挫（NVDA -1.02%、MSFT -1.38%、META -1.29% 等），顯示隔夜風險偏好轉弱；VIX 期貨 +3.64% 反映短期波動預期升溫。由於 ah_status=pre_session（尚未進入 2026-12-09 盤後時段），指數層面以期指為方向代理，對下一交易日（2026-12-10）港股開盤構成向下壓力。

## 2. 宏觀與資產
10Y-3M 息差 +75.7bp（derived.rates_curve.spread_10y3m_bp），曲線維持正斜率（未倒掛）；美元指數 104.74（+0.1%），WTI 82.36（+0.08%），COMEX 金 3790（-0.18%）；VIX 現貨 21.83（-6.15%），但 VIX 期貨 +3.64% 顯示前瞻恐慌上升；VHSI 暫缺。

## 3. 夜期與期指
恒指期貨主連 22,403（-0.69%），現貨 22,390（futures.hsi_cash.last），基差 +13 點（basis_suspect=true 僅供參考）；timing.is_pre_open=false，期現同屬當日數據，基差非開盤缺口。持倉 137,318 張（2026-12-08），1 日 -5,139、5 日 +692、20 日 +120,343，歷史分位 80.9%（futures.oi）。NQ -1.07%、ES -0.61%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考。

## 4. 南向資金
最近結算日（2026-12-08）淨流入 98.31 億（southbound.latest.total），連續 1 日流入（derived.flow.south_streak_days=1，方向流入）；近 5 日累計流入 126.92 億（derived.flow.south_5d_sum），資金面偏支持。

## 5. 港股下一交易日焦點
亞太盤中：日經 -1.17%、韓國 -1.35%（均 session_state=盤中未收盤，截至 05:41/05:42 UTC），台灣 +0.23%（已收盤）；A 股三指數均跌（上證 -0.1%、深證 -0.74%、創業板 -1.12%）。港股今日盤中（截至 13:42 HKT）：騰訊 349.4（0%）、阿里 85.75（-0.06%）、美團 67.3（-0.74%）、滙控 126.7（-1.78%）、三大行跌逾 1%，權重股普遍偏軟（推測）。

## 6. CCASS 核心權重持倉變動
CCASS 快照已取到（數據日 2026-12-08），差分區間 2026-12-07→2026-12-08。騰訊：中信銀行（C00010）減 624 萬股（-1.04%）、中國結算 A00003 增 143 萬股（+0.23%）、UBS 增 61 萬股；阿里：中信銀行減 736 萬股、UBS 增 639 萬股（+1.14%）、法巴減 532 萬股（-2.67%）；中移動：A00003 減 370 萬股、渣打減 351 萬股（-1.53%）；滙控：中信銀行減 1,298 萬股（-3.45%）、滙豐自身增 861 萬股；盈富基金：A00003 激增 5,312 萬股（+34.65%）、中信銀行減 3,558 萬股、渣打減 3,097 萬股（-9.66%）。A00003/A00004 為中國結算經港股通滬/深兩條通道。

## 7. 牛熊證街貨分布分析
數據日期 2026-12-08 收市後（cbbc_street.date），牛證 47.3%：熊證 52.7%（cbbc_street.ratio）。牛證重貨帶 21800-21899（903.5 張，距現貨 541 點），熊證重貨帶 22700-22799（614.1 張，距現貨 360 點）。攻擊目標：上破 22750 易殺熊（attack_bear.dist_pts=359.8），回落 22150 易殺牛（attack_bull.dist_pts=-240.2）。近 6 日牛熊街貨雙雙增加（牛 +4.8%、熊 +6.4%，cbbc_street.history），但單帶均未超 1,000 點，均屬關鍵位。

## 8. 期權與大戶持倉
HSI ATM IV 17.53%（歷史分位 20.8%，偏廉）、4 週 -0.45%、IV-RV +0.63%；PHS ATM 19.62%（分位 38.3%）、4 週 +1.09%、IV-RV +2.72%；MHI ATM 17.53%（分位 20.9%）、4 週 -0.45%、Skew 4.24%（4 週 +1.42%）。大戶持倉（截至 2026-11-20 週）：長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%），長短同增→倉位規模擴大，淨長 +2,816 張（長-短），方向性僅作描述。回測證據：持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035；IV/Skew 80 個檢定 0 個顯著——均為狀態描述非方向訊號。三大限制：參與者匿名、每週、僅恒指期貨；HKEX 免費檔無 per-strike OI，不得用 IV/成交量冒充持倉。產品中文名：HSI=恒指期貨、PHS=恒指期貨期權、MHI=小恒指期權、TCH=騰訊期權、ALB=阿里期權。

## 9. 開盤預測總結
下一交易日（2026-12-10）開盤傾向低開（NQ -1.07%、ES -0.61%、七巨頭盤後普跌），但 ADR 盤後折溢價均值 +0.12%（adr_discount_ah_mean）與期指方向背離，延續性存疑。開盤箱體 22,399–22,706（derived.box.box_low/box_high，參考收盤 22,553 ± 0.5×近 5 日均幅 154 點）。反轉風險評分 2、震盪評分 2（derived.reversal_risk_score/oscillation_score 均 ≥2），雙雙觸發「反轉/震盪概率上升」，線索包括：波動收縮、縮量、ADR/期指背離、前日高開高走單邊延續。重點觀察：① 22,700 熊證重貨帶（360 點）上破殺熊力度；② 南向連續流入能否抵消外圍做空動能。

---

### 下一交易日重點觀察清單
1. 納指期貨跌幅與 ADR 盤後韌性的背離能否修復，決定開盤缺口大小。  
2. 恒指能否守住開盤箱體下沿 22,399，失守則測試牛證攻擊帶 22,150。  
3. 反轉/震盪雙高分下，成交量能否放大確認方向，否則維持區間拉鋸。  
4. 熊證重貨帶 22,700-22,799（360 點）為上行關鍵阻力，突破引發殺熊加速。  
5. 南向資金連續流入趨勢能否延續，為權重股提供下方支撐。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **22 條**散户单边拥挤信号（另有 1 條待评估、5 條因方向分歧记为中性不下注）：**与散户反向**胜率 16/22 = 72.7%；顺散户方向胜率 6/22 = 27.3%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 9/12（75.0%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules with specific titles, conclusion-first structure, referencing data fields in parentheses, no fabricated numbers, traditional Chinese, markdown output.

Let me analyze the data and structure the response module by module.

First, check timing: timing.is_pre_open = false, timing.target_date = "2026-12-10". So we're in intraday (hk_phase = "intraday"), predicting for next trading day (2026-12-10). Must use "下一交易日（2026-12-10）" not "今日開盤".

Module 1: 隔夜美股盤後分析
- US market session_state = "已收盘", us_phase = "us_closed", us_phase_note = "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"
- ah_status = "pre_session" (尚未進入 2026-12-09 的盤後時段)
- Indices: DJI +0.63%, SPX +0.48%, IXIC +0.84% (regular_close values)
- Sectors: Tech (XLK) +1.48% regular, but after_hours -1.27%; Financial (XLF) +0.21% regular, after_hours -0.43%; Energy (XLE) +0.27% regular, after_hours -0.11%
- Megacaps: Mixed regular session, but after_hours mostly negative (NVDA -1.02%, AAPL -0.46%, MSFT -1.38%, GOOGL -0.78%, AMZN -1.05%, META -1.29%, TSLA -1.63%)
- Futures: ES -0.61%, NQ -1.07%, YM -0.47%, VIX +3.64%, A50 +0.09%
- Since ah_status = pre_session, we only have regular close, no after-hours for indices. Futures show overnight direction.

Module 2: 宏觀與資產
- Rates: 10Y 5.004%, 3M 4.247%, spread +75.7bp (positive slope, not inverted)
- DXY 104.74 (+0.1%)
- WTI 82.36 (+0.08%), Gold 3790.28 (-0.18%)
- VIX spot 21.83 (-6.15%), but VIX futures +3.64% (suspect? vix source yfinance_batch, not marked suspect)
- VHSI: write "暫缺"

Module 3: 夜期與期指
- HSI futures last 22403.44, change -154.56 (-0.69%), basis 13.26 (suspect=true)
- HSI cash last 22390.18 (as of 2026-12-09 13:42:52)
- timing.is_pre_open = false, so futures and cash same day, basis just basis not gap
- OI: 137,318 (2026-12-08), 1-day -5,139, 5-day +692, 20-day +120,343, percentile 80.9%
- derived.open_bias.implied_gap_pts = null (non-pre-open window)
- Only one gap estimate allowed: derived.open_bias.implied_gap_pts (null here)
- For NQ/ES move: NQ -1.07%, ES -0.61%, beta 0.4-0.6 for direction only

Module 4: 南向資金
- Latest 2026-12-08: total +98.31亿 (sh2hk +71.63, sz2hk +26.69)
- 5-day sum: +126.92亿 (derived.flow.south_5d_sum)
- Streak: 1 day inflow (south_streak_days=1, dir=流入)
- History shows volatile flows

Module 5: 港股今日焦點
- Asia indices: Nikkei -1.17% (session_state 盤中未收盤, as_of 2026-12-09 05:41 UTC), KOSPI -1.35% (盤中未收盤), Taiwan +0.23% (已收盤, as_of 2026-12-08)
- A-shares: SH -0.1%, SZ -0.74%, ChiNext -1.12%
- HK stocks intraday (as_of 2026-12-09 13:42): Tencent 349.4 (0%), Alibaba 85.75 (-0.058%), Meituan 67.3 (-0.737%), JD 102.7 (+0.391%), Baidu 62.15 (+0.323%), Xiaomi 24.9 (-0.24%), HSBC 126.7 (-1.783%), banks weak
- Since hk_phase = intraday, must write "今日盤中（截至 13:42 HKT）" not yesterday close

Module 6: CCASS 核心權重持倉變動
- ccass_diff.status = ok, date 2026-12-08 vs prev 2026-12-07
- 00700: CITIBANK (C00010) -624万股 (-1.04%), A00003 +143万股 (+0.23%), UBS +61万股, A00004 +36万股, SCB -33万股, HSBC +31万股
- 09988: CITIBANK -736万股 (-0.18%), UBS +639万股 (+1.14%), BNP -532万股 (-2.67%), ICBC +475万股 (+1.53%), SCB -308万股 (-0.48%), HSBC +205万股
- 00941: A00003 -370万股 (-0.19%), SCB -351万股 (-1.53%), HSBC -318万股 (-0.42%), A00004 -116万股, BOC +93万股, HSS +59万股
- 00005: CITIBANK -1298万股 (-3.45%), HSBC +861万股 (+0.51%), BNP -314万股 (-3.26%), A00003 +90万股, BOC +18万股, UBS -4.3万股
- 02800: A00003 +5312万股 (+34.65%), CITIBANK -3558万股 (-3.94%), SCB -3097万股 (-9.66%), BNP -1488万股 (-5.28%), HSBC -287万股, BOC +141万股
- Note: A00003/A00004 are ChinaClear via Shanghai/Shenzhen Connect (not "northbound")

Module 7: 牛熊證街貨分布分析
- cbbc_street.status = ok, date 2026-12-08 (T+1 settlement)
- Ratio: 牛證 47.3% : 熊證 52.7%
- Bull heavy band: 21800-21899 (903.5), Bear heavy: 22700-22799 (614.1)
- Spot 22390.18
- Attack bear: 22700-22799 mid 22750, dist 359.8 pts (上破易殺熊)
- Attack bull: 22100-22199 mid 22150, dist -240.2 pts (回落易殺牛)
- 6-day trend: bull +4.8%, bear +6.4% (both up but not strict)
- Dist to bull heavy 540.7 pts, bear heavy 359.3 pts
- Bear heavy band >1000 pts? No, 359 pts < 1000, so it's a key level. Bull heavy 540 pts < 1000 also key.

Module 8: 期權與大戶持倉
- options_pos.status = ok
- IV analysis: HSI ATM 17.53, rank 20.8% (low), 4w change -0.45, skew 3.54, 4w change +0.84, IV-RV 0.63
- PHS ATM 19.62, rank 38.3%, 4w +1.09, skew 3.29, IV-RV 2.72
- MHI ATM 17.53, rank 20.9%, 4w -0.45, skew 4.24, IV-RV 0.63
- Participant: long OI 154,264 (+18.9%), short OI 151,448 (+18.6%), net +723, market OI 170,646
- Quadrant: 跌市增倉 (spot -5.19%, OI up)
- Verdicts: 1) OI changes no edge (|IC|≤0.035), 2) IV/Skew no edge (0/80 significant)
- Must mention: participants anonymous, weekly, only HSI futures; no per-strike OI in free files
- Roll suspect: single day |ΔOI|>25% flagged (not in this period? OI 1-day -5,139 on 137k = -3.7%, not >25%)
- Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權

Module 9: 開盤預測總結
- derived.open_bias.implied_gap_pts = null (non-pre-open)
- derived.box: box_low 22399, box_high 22706 (ref close 22552.78 ± 0.5*avg_range_5d 154)
- oscillation_score = 2 (≥2 => "震盪概率上升"), clues: range shrinking, turnover shrinking
- reversal_risk_score = 2 (≥2 => "反轉概率上升"), clues: multiple (ADR divergence, megacap regular vs after-hours divergence, NQ vs ADR divergence, basis suspect, prior day high-open-high-walk, vol compression, volume shrinkage, curve not inverted)
- open_bias: US megacap regular +0.81%, after-hours -1.09%, ES -0.61%, NQ -1.07%, A50 +0.09%, VIX fut +3.64%, ADR discount regular -0.55%, AH +0.12%
- Direction: mixed signals. Futures down, ADR AH slightly positive, but regular ADR discount negative. NQ -1.07% suggests downside.
- Probability: base scenario? Need to assign. Since derived.open_bias.implied_gap_pts null, no gap estimate. But futures suggest lower open.
- Key observations: 1) NQ/ES downside vs ADR AH resilience divergence, 2) oscillation/reversal scores elevated, 3) southbound inflow streak, 4) CBBC bear heavy band at 22700 (360 pts away) as upside target, bull heavy at 21800 (540 pts) as downside target.

Now write the briefing following format. Use ## N. 模块名 as headers. No tables, just text with data references in parentheses.

Let's draft.
```

</details>
