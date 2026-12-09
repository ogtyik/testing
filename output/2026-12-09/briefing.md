# 每日港股簡報（2026-12-09，採集於恒指盤中）

> 數據時點：港股 2026-12-08 收盤 ｜ 美股收市 Dec 8 04:27PM EST ｜ 採集 2026-12-09 07:38 UTC
> 採集時窗：恒指盤中（2026-12-09 15:38（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-12-10
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（尚未進入 2026-12-09 的盤後時段（所見為正式盤收盤值））

**數據可用性提示：**

- CCASS 增減倉差分：兩期快照的 CCASS 數據日均為 2026-12-08（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日
- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析
美股三大指數收高（道指 +0.63%、標普 +0.48%、納指 +0.84%），科技領漲（XLK +1.48%），材料領跌（XLB -1.14%）；美股已收盤（us_phase=us_closed，us_phase_note 為「美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值」），指數無盤後報價。期指在亞洲時段回落（ES -0.45%、NQ -0.79%、YM -0.32%，us_futures.futures），VIX 期貨 +2.22% 顯示風險偏好下降。七巨頭盤後多數下跌（NVDA、GOOGL、TSLA、BABA、JD、BIDU、NTES 標記 suspect，僅供參考），方向與正盤相反，隔夜動能對港股開盤構成向下傳導。

## 2. 宏觀與資產
美債 10Y-3M 息差 +75.7bp（derived.rates_curve.spread_10y3m_bp），曲線正斜率，無倒掛；美元指數 +0.1%（rates_assets.dxy.pct），WTI +0.39%，COMEX 金 -0.18%，VIX 期貨 +2.22%（rates_assets.commodities.VIX期貨.pct）反映避險情緒升溫。VHSI 暫缺。

## 3. 夜期與期指
恒指期貨 22,462.72，現貨 22,424.89，升水 37.83 點（futures.basis，basis_suspect=true，屬盤中同期口徑，非隔夜基差）。已結算持倉 137,318 張（futures.oi.oi，日期 2026-12-08），1 日 -5,139、5 日 +692、20 日 +120,343，歷史分位 80.9%。當前非盤前窗口（timing.is_pre_open=false），期現差僅為基差，不作開盤缺口訊號；NQ -0.79%、ES -0.45%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考，偏向低開。

## 4. 南向資金
最近結算日（2026-12-08）淨流入 98.31 億人民幣（southbound.latest.total），連續 1 日流入；近 5 日累計流入 126.92 億（derived.flow.south_5d_sum），資金持續進場。

## 5. 港股下一交易日焦點
亞太指數已收盤：日經 -1.1%、韓國 -1.27%、台灣 +0.23%（global.asia.台灣加權.as_of 2026-12-08，已剔除 partial bar）；A 股三大指數普跌（上證 -0.12%、深證 -0.94%、創業板 -1.35%）。下一交易日（2026-12-10）關注港股科技權重能否脫離美股盤後弱勢（推測），並留意內地政策邊際變化。

## 6. CCASS 核心權重持倉變動
CCASS 快照已取到（數據日 ccass.date=2026-12-08），但與上期同一日 → 本期無增減倉差分（ccass_diff.status=same_date）。靜態結構顯示 00700 前三大參與者為 C00019 (32.31%)、A00003 (6.91%)、A00004 (5.31%)；09988 為 C00019 (33.08%)、C00010 (20.69%)、A00003 (5.17%)。

## 7. 牛熊證街貨分布分析
街貨數據日 2026-12-08 收市後（cbbc_street.date）：牛證 47.3% vs 熊證 52.7%（cbbc_street.ratio），偏空。牛證重貨帶 21800-21899 (903.5 張)，距現貨 22,424.89 約 575 點；熊證重貨帶 22700-22799 (614.1 張)，距現貨約 325 點（derived.structure.dist_to_bear_heavy_pts、dist_to_bull_heavy_pts）。熊證帶較近，上破 22,700 易觸發殺熊；牛證帶在下方，回落至 21,800 易殺牛。近 6 日牛熊街貨雙雙增加（牛 +4.8%、熊 +6.4%，derived.structure.bull_6d_trend、bear_6d_trend）。

## 8. 期權與大戶持倉
恒指期貨期權（PHS）ATM IV 19.62%（歷史分位 38.3%，options_pos.analysis.iv.PHS.atm_rank），4 週 +1.09%，IV−RV +2.72%（偏貴）；恒指期貨（HSI）ATM IV 17.53%（分位 20.8%），4 週 -0.45%，IV−RV +0.63%；小恒指（MHI）同 HSI。大戶持倉（至 2026-11-20 週）：長倉 +18.9%、短倉 +18.6%（options_pos.analysis.participant.long_chg_pct、short_chg_pct），倉位規模擴大，非方向性；淨多增 723 張，象限「跌市增倉」。回測鐵律：① 持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035，無邊際；② IV/Skew 80 個檢定 0 顯著，無邊際——僅作狀態描述。參與者匿名、週頻、僅恒指期貨；免費檔無 per-strike OI，不得用 IV/成交量冒充持倉。

## 9. 開盤預測總結
下一交易日（2026-12-10）開盤傾向低開（期指與 ADR 盤後背離、NQ/ES 下行），基準情景機率約 60%（源自 derived.open_bias 綜合判斷）。開盤箱體 22,399–22,706（derived.box.box_low、box_high）。震盪評分 2（波動收縮、縮量）、反轉評分 2（多空背離、單邊延續），震盪與反轉概率均上升。關鍵觀察：① 22,700 熊證重貨帶能否被上破（殺熊觸發向上動能）；② 22,399 箱體下沿支撐力度（跌破則打開下行空間）。散戶反指統計：22 樣本反向勝率 72.7%（偏多樣本 75%、偏空 70%），當前代理投票中性，無明確反向訊號。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **22 條**散户单边拥挤信号（另有 0 條待评估、6 條因方向分歧记为中性不下注）：**与散户反向**胜率 16/22 = 72.7%；顺散户方向胜率 6/22 = 27.3%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 9/12（75.0%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）
> ⚠️ 出现连续两期牛熊街貨 as_of 相同的情况：T+1 披露滞后，该期的①号票沿用的是上期数值，统计里要按「未更新」看待。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (## 1. to ## 9.), conclusion-first, minimal text, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output.

Key constraints from the prompt:
- Module 1: Overnight US analysis. Use timing.ah_status and timing.us_phase. ah_status is "pre_session", us_phase is "us_closed". So US market is closed, we have regular close data. Futures (ES/NQ/YM) are down.
- Module 2: Macro & Assets. Rates curve: spread_10y3m_bp = 75.7 > 0, so NOT inverted. DXY up slightly, WTI up, Gold down slightly, VIX spot suspect? VIX spot source is yfinance_batch, not marked suspect in rates_assets.vix, but VIX futures up 2.22%. Use VIX futures for risk sentiment.
- Module 3: Night Futures & Futures. HSI futures last 22462.72 vs cash 22424.889 (basis 37.83, suspect). Timing.is_pre_open = false, so cash and futures same day. Do not say "fill gap". OI data available (status ok). Only one gap estimate allowed: derived.open_bias.implied_gap_pts is null (non pre-open window). So mention NQ/ES down, beta 0.4-0.6 for direction only.
- Module 4: Southbound. Latest total +98.31 billion RMB (southbound.latest.total). History shows inflow. 1 day streak inflow.
- Module 5: HK Today Focus. Asia indices: Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% (but note dropped partial, as_of 2026-12-08). A-shares down. Session_state for Asia: "已收盘". Since timing.is_pre_open=false, we are in intraday for HK (collected 15:38 HKT), but prediction target is next trading day (2026-12-10). So "今日焦點" refers to next trading day? The prompt says: "timing.is_pre_open=false 或非交易日採集時，全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date）」。" So I must use "下一交易日（2026-12-10）" instead of "今日".
- Module 6: CCASS. Status "same_date". Data date 2026-12-08. No diff. Must write that CCASS snapshot obtained but same date as previous, so no diff.
- Module 7: CBBC Street. Status "ok". Data date 2026-12-08. Bull 47.3%, Bear 52.7%. Bull heavy 21800-21899 (903.5), Bear heavy 22700-22799 (614.1). Spot 22424.889. Dist to bear heavy 324.6 pts, bull heavy 575.4 pts. Bear heavy is closer. 6d trend both up.
- Module 8: Options & Large Holders. HKEX options status ok. IV analysis: HSI ATM IV 17.53, rank 20.8% (low), 4w change -0.45, IV-RV 0.63. PHS ATM 19.62, rank 38.3%, 4w +1.09, IV-RV 2.72. MHI similar to HSI. Participant: long and short both increased ~18.9% and 18.6% (position size expansion, not directional). Net long increased 723 contracts. Quadrant: "跌市增倉" (falling market, increasing OI). Verdicts: OI changes no edge (|IC|<=0.035), IV/Skew no edge (0 significant). Must cite these two verdicts. Roll suspect? Not mentioned for options. Product names: HSI=恒指期貨, PHS=恒指期貨期權, MHI=小恒指期權, TCH=騰訊期權, ALB=阿里期權.
- Module 9: Opening Prediction Summary. Derived: open_bias.implied_gap_pts null. Box: 22399-22706. Oscillation_score 2 (>=2, so mention oscillation probability up). Reversal_risk_score 2 (>=2, mention reversal probability up). Clues listed. Southbound inflow. Structure: bear heavy closer. Target date 2026-12-10.

Now, compose each module with 1-2 sentences summary + key points. No tables. Reference fields in parentheses.

Let's draft.

Module 1: US indices closed higher (DJI +0.63%, SPX +0.48%, IXIC +0.84%). Tech led (XLK +1.48%), Materials lagged (XLB -1.14%). Futures (ES -0.45%, NQ -0.79%, YM -0.32%) down in Asian session, VIX futures +2.22%. Since ah_status=pre_session, no after-hours for indices; megacaps after-hours mostly down (suspect flags on NVDA, GOOGL, TSLA, BABA, JD, BIDU, NTES). Transmission: futures weakness suggests lower open bias for HK.

Module 2: US 10Y-3M spread +75.7bp (positive slope, no inversion). DXY +0.1%, WTI +0.39%, Gold -0.18%. VIX futures +2.22% (spot 21.83, -6.15% but use futures for risk). VHSI unavailable.

Module 3: HSI futures 22462.72, cash 22424.89, basis +37.83 (suspect, intraday snapshot). OI 137,318 (2026-12-08), 1-day -5,139, 5-day +692, 20-day +120,343, percentile 80.9%. Since is_pre_open=false, basis is just intraday diff, not gap signal. NQ -0.79%, ES -0.45%; using beta 0.4-0.6 implies directional downside bias for HK open.

Module 4: Southbound latest (2026-12-08) net inflow +98.31 billion RMB (southbound.latest.total), 1-day inflow streak. 5-day sum +126.92 billion. Consistent buying pressure.

Module 5: Asia indices closed (Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% as of 2026-12-08). A-shares mixed (SH -0.12%, SZ -0.94%, ChiNext -1.35%). For next trading day (2026-12-10), focus on whether HK tech follows US megacap after-hours weakness and China policy cues (speculative).

Module 6: CCASS snapshot date 2026-12-08 obtained, but same as previous period (ccass_diff.status=same_date) → no net change data this period. Static top holders shown (e.g., 00700: C00019 32.31%, A00003 6.91%, A00004 5.31%).

Module 7: CBBC street (2026-12-08 close): Bull 47.3% vs Bear 52.7% (relative futures contracts). Bull heavy 21800-21899 (903.5), Bear heavy 22700-22799 (614.1). Spot 22424.89. Bear heavy band 325 pts above (closer), bull heavy 575 pts below. 6-day trend: both rising (bull +4.8%, bear +6.4%). Bear heavy band is key resistance (kill bear if breached); bull heavy band support (kill bull if tested).

Module 8: Options (RP006, 2026-12-08): HSI ATM IV 17.53% (hist rank 20.8%, cheap), 4w -0.45%, IV-RV +0.63%. PHS ATM 19.62% (rank 38.3%), 4w +1.09%, IV-RV +2.72%. MHI similar to HSI. Large holders (week to 2026-11-20): long OI +18.9%, short OI +18.6% → position expansion, not directional; net long +723. Quadrant: falling market rising OI. Verdicts: 1) HSI futures ΔOI 1/5/20-day vs forward returns 1,398 days: all |IC|≤0.035, no edge. 2) IV/Skew 80 tests: 0 significant, no edge. Constraints: anonymous, weekly, HSI futures only; no per-strike OI in free files.

Module 9: Next trading day (2026-12-10) open bias: futures down, ADR after-hours discount narrowing (regular -0.64% vs AH +0.42% on 4 names), but NQ/ES down vs AH up divergence. Box range 22399-22706 (derived.box). Oscillation score 2 (vol compression, volume shrink) → range-bound bias. Reversal score 2 (divergences, prior trend extension) → reversal risk elevated. Key watch: 22700 bear heavy band breach (upside), 22399 box low (downside). Southbound inflow supportive.

Now write in Traditional Chinese, Markdown, with module headers. Ensure field references in parentheses. No bold/italic unless needed. Keep concise.
```

</details>
