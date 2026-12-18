# 每日港股簡報（2026-12-18，採集於恒指盤中）

> 數據時點：港股 2026-12-17 收盤 ｜ 美股收市 Dec 17 05:04PM EST ｜ 採集 2026-12-18 10:46 HKT
> 採集時窗：恒指盤中（2026-12-18 10:46（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-12-21
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（美股盤後已收市（2026-12-17 16:00–20:00 ET），本表為該交易日盤後最終值）

**數據可用性提示：**

- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析  
**總判斷**：美股三大指數常規盤顯著上揚（道指 +2.2%、標普 +3.2%、納指 +4.1%），科技板塊領漲（XLK +5.7%），但盤後普遍回吐（NVDA -3.2%、GOOGL -1.5%、MSFT -0.2%），期指（ES -0.6%、NQ -1.1%）延續回落，對港股開盤構成向下壓力。  
**關鍵點**：  
1. 七巨頭常規盤集體大漲（NVDA +11.8%、GOOGL +5.2%），盤後卻同向回落，顯示獲利了結壓力。  
2. 期指夜盤轉跌（NQ -1.1%），按恒指對納指隔夜 beta≈0.4–0.6 粗算，僅作方向參考。  
3. 中概股 ETF（KWEB）盤後微跌 -0.13%，FXI 盤後 +0.98%，離岸流向分歧。

## 2. 宏觀與資產  
**總結**：美債收益率曲線正斜率（10Y-3M +69.1bp，**未倒掛**），美元指數回落 -0.62% 至 105.96，WTI 微跌 -0.36%，COMEX 金 -1.0%，VIX 期貨 +3.98% 顯示風險情緒略升；VHSI 暫缺。

## 3. 夜期與期指  

### 期貨/夜期影響（可能性最高嘅結論）

- 四象限：**價升OI增（新多）**——近零 edge（5日超額 -0.05%）；OI 增加本身無方向信息
- 殺倉事件：今日冇（殺倉/吸收信号只喺殺倉日有意義）
- 週內：週一收漲 → 週三至週五歷史上偏弱（−0.76%、勝率 31%、p=0.014）
- 槓桿情緒：恒指期貨總 OI 153,672 張（日 +1,745 張）
- 沽空情緒：全市場沽空比率 18.35% vs 20日中位 20.38%（中性帶）

> 口徑：四象限/假買盤/殺倉見用戶實測報告；結論係概率標籤、唔係方向預測。
**總結**：恒指期貨 22,088 點，升水現貨 30 點（基差可疑），夜盤與現貨同屬當日數據，基差僅反映期現結構，**不作開盤缺口推演**；OI 150,252 張（進行中 session），近 5 日增倉 7,200 張，歷史分位 91.1%，顯示多空雙方在下行趨勢中加碼。  
**方向指向**：期指夜盤較現貨微升，但美股期指轉跌、A50 期貨 +0.6%，綜合外圍偏軟，開盤或承壓。

## 4. 南向資金  
**總結**：最近結算日（12/17）淨流入 22.35 億元人民幣，連續 5 日流入，5 日累計 +329.07 億，顯示內地資金持續承接。

## 5. CCASS 核心權重持倉變動  
**總結**：北向通道（A00003/A00004）於 00700、09988、00941 微增，但 02800（A00003）單日暴增 +126%（+1.6 億股），疑似 ETF 申購/換倉；託管券商（滙豐、花旗、渣打）多方向微調；投行席位（美林、摩根士丹利）於 00700、09988 明顯增持，屬對沖倉非方向性；散戶券商（富途）於 00700 增持 +6.8%、07300 減持 -1.8%。

## 6. 牛熊證街貨分布分析  

### 牛熊證街貨結構（累計掃蕩表）

現貨 22,059（2026-12-17 收市）｜全邊：牛 5,896 張（41.5%）／熊 8,295 張（58.5%）｜口徑：精確收回價

| 幅度 | 約點數 | 向下掃到 | 向上掃到 | 累計掃牛證     | 累計掃熊證     |
|------|--------|----------|----------|----------------|----------------|
| 0.5% | 110 點 |   21,948 |   22,169 |      0（0.0%） |      0（0.0%） |
| 1.0% | 221 點 |   21,838 |   22,279 |      0（0.0%） |    604（7.3%） |
| 1.5% | 331 點 |   21,728 |   22,389 |      0（0.0%） |   826（10.0%） |
| 2.0% | 441 點 |   21,617 |   22,500 |   855（14.5%） | 1,636（19.7%） |
| 3.0% | 662 點 |   21,397 |   22,720 | 3,023（51.3%） | 2,211（26.7%） |

- 近場 0–1.5%：上方 826 張（10.0%）／下方 0 張（0.0%），最近一道係 22,191（距 0.60%，該檔 510 張） → 日內先受考驗的是上方。
- 第二圈 1.5–2%：下方 +855 張（累計 855，14.5%）／上方 +809 張（累計 1,636，19.7%） → 再走一段才掃到厚料，下方反超。
- 全邊存量：牛 5,896 張（41.5%）／熊 8,295 張（58.5%）；3% 內可用彈藥 下 3,023／上 2,211。

> 日內吸收：今日收盤位置 0.68（收 21,873／高 21,928／低 21,757）；今日冇殺倉事件——吸收檢驗只喺殺倉日有意義
牛證重倉帶 21,500-21,599（1,100.7 張）距現貨 22,059 點下方 509 點；熊證重倉帶 22,400-22,499（809.3 張）距現貨上方 391 點。近 6 日牛熊街貨雙雙減少（牛 -19%、熊 -5.8%）。上方首個攻擊帶 22,100-22,199（510 張，距現貨 91 點），上破易觸發殺熊；下方攻擊帶 21,600-21,699（695 張，距現貨 409 點），回落易殺牛。

## 7. 期權與大戶持倉  

> 倉位規模：大戶長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%），長短同增→倉位規模擴大，非方向性；長短淨差 +2,816 張（描述非預測）。
**總結**：HSI ATM IV 13.89%（歷史 2.7% 分位，4 週 -5.8%），Skew 3.41（4 週 -0.99），IV 低於已實現波動 14.7%，隱含波動率處於極低水平。大戶持倉（至 11/20 週）：長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%），淨多 2,816 張，屬「跌市增倉」象限。**回測證據**：持倉量增減倉 1,398 日 IC 全部 |IC|≤0.035；IV/Skew 80 項檢定 0 顯著——**僅作狀態描述，非方向訊號**。硬限制：參與者匿名、每週更新、僅恒指期貨；免費檔無逐行權未平倉量，不可用 IV/成交量代替。

---

### 下一交易日重點觀察清單
  
2. **南向資金連續 5 日流入**：+329 億/5 日，若今日轉流出則短線承接力減弱。  
3. **牛熊證上方殺熊帶 22,100-22,199**：距現貨僅 91 點，早盤上衝觸及易引發短線回吐。  
4. **期權 IV 歷史極低（2.7% 分位）**：波動率壓縮後易發生突破，留意成交量能否配合。  
5. **CCASS 02800 北向異常增倉**：A00003 單日 +126%，需觀察是否為 ETF 機械調倉，後續持倉變化或揭示機構意圖。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **25 條**散户单边拥挤信号（另有 1 條待评估、7 條因方向分歧记为中性不下注）：**与散户反向**胜率 17/25 = 68.0%；顺散户方向胜率 8/25 = 32.0%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 10/13（76.9%）；散户偏空：反指命中 7/12（58.3%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 7 modules, each with a level-2 heading (## N. Module Name), conclusion-first, no fabricated numbers, reference data by field names in parentheses, traditional Chinese, concise professional tone. Also need to respect gates: ccass_sig=true, night_sig=true, retail_sig=true so all modules are active. Must not repeat table numbers, just interpret. Must include "今日重點觀察清單" at end (3-5 items). Let's parse key data.

First, timing: collected 2026-12-18 02:46 UTC (10:46 HKT). hk_phase=intraday, is_pre_open=false, target_date=2026-12-21 (next trading day). So we are writing for next trading day (Monday 2026-12-21). The briefing date is 2026-12-18, last trade date 2026-12-17. Since is_pre_open=false, we must not say "今日開盤" but "下一交易日（2026-12-21）".

Module 1: Overnight US analysis. US market status: session_state="已收盘", ah_status="settled". Indices: DJI +2.21%, SPX +3.19%, IXIC +4.14% (regular close). Sectors: Tech +5.71%, Energy +2.62%, Financials +2.03%, etc. Megacaps: NVDA +11.75%, GOOGL +5.23%, MSFT +4.0%, META +3.82%, AMZN +3.65%, TSLA +3.43%, AAPL +0.66%. After-hours: mostly negative for tech (NVDA -3.18%, GOOGL -1.47%, MSFT -0.18%, etc). US futures (as of 10:43 HKT 2026-12-18): ES -0.57%, NQ -1.05%, YM -0.21%, VIX futures +3.98%, A50 +0.6%. Note: US futures are 24h continuous, reflecting overnight direction. Since US market closed, after-hours settled. The timing.us_phase="us_closed", us_phase_note="美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值". So we describe US regular session gains, but after-hours pullback, and futures pointing lower.

Module 2: Macro & Assets. Rates: 10Y 4.971%, 5Y 4.805%, 3M 4.280%, spread 10Y-3M = +69.1bp (positive slope, not inverted). DXY -0.62% to 105.96. WTI -0.36% to 80.62. Gold -1.0% to 3697. VIX spot -14.26% (suspect), VIX futures +3.98%. VHSI not available.

Module 3: Night futures & basis. HSI futures last 22088.41, cash 22058.57, basis +29.84 (suspect). Futures up 0.68% vs prev close 21940. Night session (since is_pre_open=false, both same day). Basis suspect true. OI 150,252 (live, not settled). Derived open_bias implied_gap_pts null (non-pre-open). Need to mention basis level and structure implication. Since night_sig=true, we write normal.

Module 4: Southbound flows. Latest 2026-12-17: total net inflow +22.35bn RMB (sh2hk +32.44, sz2hk -10.09). 5-day streak of inflows (5 days). 5-day sum +329.07bn. So consistent inflow.

Module 5: CCASS core holdings changes. ccass_diff status ok, date 2026-12-17 vs prev 2026-12-14. Key moves: For 02800 (Tracker Fund), A00003 (China Securities Depository Shanghai) huge increase +126.248% (delta +160M shares). ABN AMRO clearing bank large decrease -52.9%. For 00700: HSBC -0.235%, Futu +6.77%, A00004 +0.945%, Merrill Lynch +34.36%, Citibank -0.629%, A00003 +0.389%. For 09988: Citibank -0.368%, HSBC +0.184%, A00004 +0.93%, Phillip Securities -11.9%, Merrill Lynch +16.5%, BNP Paribas -1.8%. For 00941: A00003 +0.334%, A00004 +0.635%, BNP -3.93%, UBS -1.99%, HSBC Broking -4.7%, Citibank -0.84%. For 00005: UBS -3.59%, Citibank +1.8%, A00003 -0.27%, HSBC -0.058%, Morgan Stanley -2.0%, ICBC +0.78%. For 07300: Futu -1.78%, HSBC +1.96%, Bright Smart -3.09%, Dah Sing -5.52%, ABN Amro +0.17%, IB -1.62%. Need to summarize main direction: Northbound (A00003/A00004) mixed, but notable large increase in 02800 via A00003. Also retail (Futu) increased in 00700, decreased in 07300. Institutional custodians (HSBC, Citibank, UBS) mixed. Investment banks (Merrill, Morgan Stanley) some increases. Overall, northbound channels (A00003/A00004) show net increase in 00700, 09988, 00941, but large in 02800. Since ccass_sig=true, write 1-2 sentences.

Module 6: CBBC street distribution. Status ok, date 2026-12-17. Bull 41.5%, Bear 58.5%. Bull heavy band 21500-21599 (1100.7), Bear heavy band 22400-22499 (809.3). Spot 22058.57. Distance to bull heavy: 509 pts below; to bear heavy: 391 pts above. 6-day trend: both decreasing (bull -19%, bear -5.8%). Attack bear band 22100-22199 (510.0) at 91 pts above; attack bull band 21600-21699 (695.4) at 409 pts below. Need to summarize.

Module 7: Options & large positions. HKEX options status ok. IV skew: HSI ATM IV 13.89% (rank 2.7%, 4w change -5.8%), skew 3.41 (4w change -0.99). PHS ATM 14.78% (rank 1.1%, 4w -10.86%), skew 3.24 (4w -0.65). MHI ATM 13.89% (rank 2.7%, 4w -5.8%), skew 4.37 (4w -0.73). TCH ATM 25.83% (rank 31.7%, 4w -15.34%), skew 1.76 (4w +1.97). ALB ATM 34.14% (rank 27.4%, 4w -34.86%), skew 2.12 (4w +2.42). Participant data: latest week 2026-11-20 (note: data is weekly, as of 2026-11-25). Long OI total 154,264 (90.4% of market), short OI 151,448 (88.75%). Net long 2,816 contracts. Long increased 18.9%, short 18.6% vs previous week. Spot fell -5.19% that week. Quadrant: falling market with rising OI (跌市增倉). Verdicts: OI changes no predictive edge (|IC|<=0.035). IV/Skew no edge (0 significant). Must mention hard limits: anonymous, weekly, only HSI futures; no per-strike OI. Also note roll_suspect for OI.

Now produce briefing with 7 modules, each with ## N. Title. Then final "今日重點觀察清單" with 3-5 bullets.

Let's write.
```

</details>
