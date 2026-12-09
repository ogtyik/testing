# 每日港股簡報（2026-12-09，採集於恒指收市後）

> 數據時點：港股 2026-12-09 收盤 ｜ 美股收市 Dec 8 04:27PM EST ｜ 採集 2026-12-09 08:15 UTC
> 採集時窗：恒指收市後（2026-12-09 16:15（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-12-10
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-12-09 的盤後時段（所見為正式盤收盤值））

**數據可用性提示：**

- CCASS 持倉：數據暫缺（CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺）
- 數據校驗：ADR 所屬美股交易日 ['2026-12-08'] 與本期基準日 2026-12-09 不一致（可能美股休市或行情陈旧，請複核隔夜口徑）（標記為 suspect，請謹慎引用）
- 時窗/口徑：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：ADR 所屬美股交易日 ['2026-12-08'] 與本期基準日 2026-12-09 不一致（可能美股休市或行情陈旧，請複核隔夜口徑）；數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析
美股三大指數於 12 月 8 日收高（道指 +0.63%、標普 +0.48%、納指 +0.84%），但盤後科技權重股普遍回落（NVDA -0.86%、MSFT -1.24%、TSLA -1.78%），期指同步走弱（ES -0.51%、NQ -0.94%），對港股開盤構成偏空傳導（us_market.indices.*.regular_close、us_futures.futures.*.pct、us_afterhours.rows[*].after_hours.pct）。

- 正式盤收盤：科技、可選消費領漲；公用事業、材料領跌（us_market.sectors.*.pct）。
- 盤後快照（截至 12 月 9 日 03:13 ET）：七巨頭全線下跌，科技 ETF（XLK）跌 1.12%，中概 ETF（KWEB）跌 0.27%（us_afterhours.rows[*].after_hours.pct、window_mix.other=22）。
- 期指方向：NQ 跌 0.94%、ES 跌 0.51%，VIX 期貨升 3.2%，A50 基本持平，反映離岸風險偏好降溫（us_futures.futures.*.pct）。

## 2. 宏觀與資產
美債收益率曲線維持正斜率（10Y-3M +75.7bp，未倒掛），美元指數微升 0.1%，油金分歧（WTI +0.52%、COMEX 金 -0.41%），VIX 現貨回落但期貨上揚，風險情緒偏謹慎（rates_assets.yields.*, rates_assets.dxy.*, rates_assets.commodities.*, rates_assets.vix.*, derived.rates_curve.spread_10y3m_bp=75.7）。

- 利率：10 年期 5.004%、3 個月 4.247%，長短利差為正，無「倒掛」說法（derived.rates_curve.curve_state）。
- VHSI 暫缺，以 VIX 期貨 21.57（+3.2%）觀察波動定價（us_futures.futures.VIX期貨.pct）。

## 3. 夜期與期指
恒指夜期收 22,476.6，較現貨升水 33 點（基差僅供參考，basis_suspect=true），持倉量 13.6 萬張（近 5 日增 1,768 張），屬「跌市增倉」格局；derived.open_bias.implied_gap_pts 為空（非盤前窗口），不作開盤缺口估算（futures.futures.*, futures.basis, futures.oi.*, derived.open_bias.implied_gap_note）。

- 開盤箱體：22,299–22,587（derived.box.box_low/box_high），振幅收縮（昨日 158 點 < 5 日均 288 點）且成交額縮至 5 日均量 0.81 倍，震盪評分 2（derived.box.oscillation_score=2、derived.box.range_shrinking、derived.box.turnover_shrinking）。
- 反轉風險評分 2，線索包括：ADR 同口徑盤後較常規盤收窄、美股盤後與正式盤方向相反、昨日已現「低開高走」形態（derived.reversal_risk_score=2、derived.reversal_clues）。

## 4. 南向資金
最近已結算日（12 月 8 日）淨流入 98.3 億人民幣（southbound.latest.total），連續 1 日流入，但近 5 日累計僅 126.9 億，趨勢延續性有待觀察（southbound.latest.*, southbound.history[-5:], derived.flow.south_5d_sum=126.92, derived.flow.south_streak_days=1）。

## 5. 港股下一交易日焦點
亞太指數普跌：日經 -1.1%、韓股 -1.27%（均 12 月 9 日盤中已收盤），台股 +0.23%（12 月 8 日收盤）；A 股三大指數同步下行（上證 -0.12%、深證 -0.94%、創業板 -1.35%）（global.asia.*.pct、global.asia.*.session_state、global.a_share.*.pct）。

- 港股 12 月 9 日全日：恒指 -0.49%、恒科 -0.72%，權重股分化（騰訊 -0.5%、美團 -0.9%、京東 +1.4%、小米 -1.2%、滙控 -1.2%），成交 1,560.7 億港元（hk_stocks.stocks.*.pct、hsi_history.HSI[-1].amount_yi_hkd=1560.7）。
- 下一交易日（12 月 10 日）焦點：外圍期指偏空、南向單日流入、牛熊街貨熊佔優、波動收縮下的箱體震盪（推測）。

## 6. CCASS 核心權重持倉變動
本期 CCASS 未取到（原因：CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺），無增減倉差分可供分析（ccass.status=missing、ccass.note、ccass_diff.status=missing）。

## 7. 牛熊證街貨分布分析
街貨比例熊佔優（牛 47.3%：熊 52.7%，數據日 12 月 8 日收市後），牛證重貨帶 21,800-21,899（903.5 張，距現貨 594 點），熊證重貨帶 22,700-22,799（614.1 張，距現貨 307 點），上破 22,750 易觸發殺熊，回落 22,150 易觸發殺牛；近 6 日牛熊街貨雙雙增加（牛 +4.8%、熊 +6.4%）（cbbc_street.ratio、cbbc_street.bull_heavy、cbbc_street.bear_heavy、cbbc_street.bull_6d_trend、cbbc_street.bear_6d_trend、derived.structure.attack_bull/attack_bear）。

## 8. 期權與大戶持倉
HSI ATM IV 17.53%（歷史 20.8 分位，偏平），4 週下跌 0.45%，IV-RV +0.75%；PHS ATM IV 19.62%（38.3 分位），4 週上升 1.09%，IV-RV +2.84%；大戶長短倉同步擴大（長倉 +18.9%、短倉 +18.6%，淨增 723 張），屬倉位規模擴大而非方向性押注；回測證據：持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035，IV/Skew 80 項檢定 0 顯著，僅作狀態描述（options_pos.analysis.iv.HSI.*, options_pos.analysis.iv.PHS.*, options_pos.analysis.participant.*, options_pos.analysis.verdicts[0], options_pos.analysis.verdicts[1]）。

- 硬限制：參與者匿名、週頻、僅恒指期貨；HKEX 免費檔無逐行權未平倉，不可用 IV 或成交量冒充持倉。

## 9. 開盤預測總結
基準情景：低開機率略高（NQ/ES 跌 0.9%/0.5%，按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考），開盤箱體 22,299–22,587；反轉風險評分 2、震盪評分 2，昨日已驗證「低開高走」，今日重複同形態概率上升；關鍵觀察：① 22,700 熊證重貨帶上破後的殺熊動能；② 南向資金能否延續流入對沖外圍偏空（derived.open_bias.implied_gap_pts=null、derived.box.*, derived.reversal_risk_score=2、derived.oscillation_score=2、derived.reversal_clues、derived.flow.south_streak_dir、derived.structure.attack_bear）。

---

### 下一交易日重點觀察清單
1. **外圍期指延續性**：NQ/ES 亞洲時段能否企穩，否則港股低開壓力加大。  
2. **22,700 熊證重貨帶**：上破 307 點觸發殺熊，若早段衝高回落則為假突破。  
3. **南向資金連續性**：單日流入 98 億能否轉為趨勢性流入，關鍵看滬深兩市開盤表現。  
4. **波動收縮後的方向選擇**：振幅縮至 5 日均值 55%、成交額縮至 81%，突破箱體上沿 22,587 或下沿 22,299 才啟動趨勢。  
5. **反轉形態重複風險**：昨日已現「低開高走」（跳空 -144、收盤較開盤 +35），今日同向操作勝率參考 derived.reversal_clues。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **22 條**散户单边拥挤信号（另有 1 條待评估、5 條因方向分歧记为中性不下注）：**与散户反向**胜率 16/22 = 72.7%；顺散户方向胜率 6/22 = 27.3%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 9/12（75.0%）；散户偏空：反指命中 7/10（70.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 9 modules (but ADR and sector weight modules are cancelled), each with a level-2 heading matching exactly the specified titles. Each module should have a 1-2 sentence conclusion first, then key data support. No fabricated numbers, only use provided data. Use Markdown. Traditional Chinese. No tables in text (charts are inserted by program). Reference fields in parentheses. Handle missing data appropriately. Final "今日重點觀察清單" with 3-5 items.

Let me parse the data and timing.

Timing: collected 2026-12-09 08:15 UTC (16:15 HKT). hk_phase: post_close. us_phase: us_closed. is_pre_open: false. target_date: 2026-12-10 (next trading day). ah_status: pre_session (not yet entered after-hours for 2026-12-09). So we are writing for next trading day (2026-12-10) open prediction.

Module 1: 隔夜美股盤後分析. US market closed (us_phase_note: "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"). ah_status: pre_session. So we have regular close values for Dec 8 (as_of_et_date). After-hours data exists for some stocks (window_mix: other). But indices have no after-hours. Use futures for direction. US indices: DJI +0.63%, SPX +0.48%, IXIC +0.84% (regular close). Sectors: Tech +1.48%, Financial +0.21%, Energy +0.27%, Cons Disc -0.12%, Industrial -0.08%, Cons Staples -0.51%, Utilities -1.0%, Healthcare -0.13%, Materials -1.14%. Megacaps: NVDA -0.77%, AAPL +1.31%, MSFT +3.99%, GOOGL -1.11%, AMZN +1.63%, META +1.54%, TSLA -0.93%. After-hours: mostly negative for tech (NVDA -0.86%, AAPL -0.38%, MSFT -1.24%, GOOGL -0.78%, AMZN -0.8%, META -0.77%, TSLA -1.78%). Some suspect flags. Futures: ES -0.51%, NQ -0.94%, YM -0.4%, VIX +3.2%, A50 -0.04%. So overnight bias negative.

Module 2: 宏觀與資產. Rates: 10Y 5.004%, 5Y 4.848%, 3M 4.247%. Spread 10Y-3M = +75.7bp (positive slope, not inverted). DXY 104.74 (+0.1%). WTI 82.72 (+0.52%). Gold 3781.43 (-0.41%). VIX spot 21.83 (-6.15%) but suspect? VIX futures 21.568 (+3.2%). VHSI not available.

Module 3: 夜期與期指. HSI futures last 22476.6, change -81.4 (-0.36%). HSI cash last 22443.29. Basis 33.31 (suspect). OI 136379. OI change -939 (1 day), +1768 (5 day), +119182 (20 day). Quadrant 5d: 跌市增倉. Derived open_bias implied_gap_pts null (non-pre-open). Box: box_low 22299, box_high 22587. Oscillation_score 2. Reversal_risk_score 2.

Module 4: 南向資金. Latest date 2026-12-08: total net inflow 98.31 billion RMB (sh2hk 71.63, sz2hk 26.69). Streak: 1 day inflow. History shows volatile.

Module 5: 港股今日焦點. Asia indices: Nikkei -1.1%, Kospi -1.27%, Taiwan +0.23% (as of 2026-12-08). A-shares: SH -0.12%, SZ -0.94%, ChiNext -1.35%. HK stocks today (2026-12-09) data: HSI -0.49%, HSTECH -0.72% (close 3523.02). Key stocks: Tencent -0.515%, Alibaba 0%, Meituan -0.885%, JD +1.369%, Baidu -0.161%, Xiaomi -1.202%, HSBC -1.163%, etc. Since timing.is_pre_open=false, we must refer to "下一交易日（2026-12-10）" not "今日開盤". The session_state for Asia indices: Nikkei and Kospi "已收盘" as of 2026-12-09 06:30 UTC. Taiwan "已收盘" as of 2026-12-08. So we can cite them as latest closed.

Module 6: CCASS 核心權重持倉變動. Status missing. Note: "CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺". So write "本期 CCASS 未取到（原因：CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺）".

Module 7: 牛熊證街貨分布分析. Status ok. Data date 2026-12-08 (T+1). Bull 47.3%, Bear 52.7%. Bull heavy band 21800-21899 (903.5). Bear heavy band 22700-22799 (614.1). Spot 22443.29. Dist to bull heavy 593.8 pts, bear heavy 306.2 pts. 6-day trend: bull +4.8%, bear +6.4%. Attack bear target 22750 (307 pts away), attack bull target 22150 (293 pts away). Since status ok, we can cite numbers.

Module 8: 期權與大戶持倉. Status ok. IV analysis: HSI ATM IV 17.53% (rank 20.8%), 4w change -0.45%, skew 3.54 (4w change +0.84), IV-RV 0.75. PHS ATM 19.62% (rank 38.3%), 4w change +1.09%, skew 3.29 (+0.41), IV-RV 2.84. MHI ATM 17.53% (rank 20.9%), 4w change -0.45%, skew 4.24 (+1.42), IV-RV 0.75. Participant: long OI 154264 (+18.9%), short OI 151448 (+18.6%), net +723. Both long and short increased => position size expansion, not directional. Quadrant: 跌市增倉. Verdicts: OI changes no edge (|IC|<=0.035). IV/Skew no edge (0 significant). Must cite these.

Module 9: 開盤預測總結. Derived: open_bias implied_gap_pts null (non-pre-open). Box: 22299-22587. Oscillation_score 2, reversal_risk_score 2. Reversal clues list. Southbound inflow streak 1 day. Structure: bear heavy band closer. Retail proxies: crowd 偏多, contrarian 偏空. Need to give bias direction, probability, box range, reversal/oscillation mention, 1-2 key observations.

Now write each module with 1-2 sentence conclusion then key points. Use field references in parentheses.

Let's start.
```

</details>
