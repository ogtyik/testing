# 每日港股簡報（2026-12-15，採集於恒指盤中）

> 數據時點：港股 2026-12-14 收盤 ｜ 美股收市 Dec 14 04:53PM EST ｜ 採集 2026-12-15 12:55 HKT
> 採集時窗：恒指盤中（2026-12-15 12:55（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-12-16
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ nvidia · nvidia/nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（美股盤後已收市（2026-12-14 16:00–20:00 ET），本表為該交易日盤後最終值）

**數據可用性提示：**

- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析
美股三大指數全線收跌，科技股領跌，但盤後及期指普遍反彈，對港股開盤構成正面支撐。  
- 道指、標普、納指收跌 1.0%–1.2%，科技板塊跌 1.85%，七巨頭除特斯拉、亞馬遜外普跌。  
- 盤後交易顯示科技股普遍小幅回升（輝達 +0.27%、微軟 +0.64%），標普期貨 +0.66%、納指期貨 +0.44% 暗示隔夜風險偏好修復。  
- 中概股 ETF（KWEB）盤後 +0.41%、富時中股（FXI）盤後 +0.45%，ADR 折價收窄，利好港股權重股。

## 2. 宏觀與資產
10年期美債收益率 4.86%，3個月 4.26%，利差 +59.6 基點（正斜率，無倒掛）；美元指數 105.96 微升，黃金創新高，VIX 升至 24.6 反映風險厭惡稍增。VHSI 暫缺。

## 3. 夜期與期指

### 期貨/夜期影響（可能性最高嘅結論）

- 四象限：**價跌OI減（多頭平倉）**——5日技術反彈（勝率60%）、20日無效——只做短線、唔當左側抄底
- 殺倉事件：今日冇（殺倉/吸收信号只喺殺倉日有意義）
- 槓桿情緒：恒指期貨總 OI 141,857 張（日 -4,232 張）
- 沽空情緒：全市場沽空比率 21.38% vs 20日中位 20.38%（中性帶）

> 口徑：四象限/假買盤/殺倉見用戶實測報告；結論係概率標籤、唔係方向預測。
基差無顯著變化

## 4. 南向資金
最新結算日（12月14日）南向資金淨流入 50.69 億人民幣（滬股通 29.71 億、深股通 20.97 億），連續 2 日淨流入，短期資金面偏支持。

## 5. CCASS 核心權重持倉變動
CCASS 核心權重股持倉變動顯示北向通道（A00003/A00004）分化，滬股通於騰訊微增、阿里及中移動微減；深股通於中移動微增、其餘微減。託管商及券商席位整體淨減倉，摩根士丹利於騰訊增倉、於阿里大幅減倉；瑞銀、花旗多股減倉。02800 現 ABN AMRO 巨額增持（+241.5%），但 A00003 大幅減持（-47.2%），屬換倉性質。

## 6. 牛熊證街貨分布分析

### 牛熊證街貨結構（累計掃蕩表）

現貨 22,056（2026-12-14 收市）｜全邊：牛 5,773 張（40.0%）／熊 8,659 張（60.0%）｜口徑：精確收回價

| 幅度 | 約點數 | 向下掃到 | 向上掃到 | 累計掃牛證     | 累計掃熊證     |
|------|--------|----------|----------|----------------|----------------|
| 0.5% | 110 點 |   21,946 |   22,167 |    104（1.8%） |      0（0.0%） |
| 1.0% | 221 點 |   21,836 |   22,277 |   804（13.9%） |      0（0.0%） |
| 1.5% | 331 點 |   21,726 |   22,387 | 1,879（32.5%） |      0（0.0%） |
| 2.0% | 441 點 |   21,615 |   22,498 | 2,500（43.3%） |     98（1.1%） |
| 3.0% | 662 點 |   21,395 |   22,718 | 3,872（67.1%） | 1,129（13.0%） |

- 近場 0–1.5%：下方 1,879 張（32.5%）／上方 0 張（0.0%），最近一道係 22,050（距 0.03%，該檔 13 張） → 日內先受考驗的是下方。
- 第二圈 1.5–2%：下方 +622 張（累計 2,500，43.3%）／上方 +98 張（累計 98，1.1%） → 再走一段才掃到厚料，下方反超。
- 全邊存量：牛 5,773 張（40.0%）／熊 8,659 張（60.0%）；3% 內可用彈藥 下 3,872／上 1,129。

> 日內吸收：今日收盤位置 0.63（收 22,332／高 22,391／低 22,232）；今日冇殺倉事件——吸收檢驗只喺殺倉日有意義
牛熊證街貨（12月14日數據）牛證佔 40%、熊證 60%，熊證佔優。牛證最重倉帶 21800-21899（1376.9 張），距現貨 22056 僅 207 點，回落至此易觸發殺牛；

## 7. 期權與大戶持倉

> 倉位規模：大戶長倉 154,264 張（+18.9%）、短倉 151,448 張（+18.6%），長短同增→倉位規模擴大，非方向性；長短淨差 +2,816 張（描述非預測）。
恒指期權 ATM 隱波 16.26%（歷史 12.4 分位），Put-Call IV Skew 3.11 個百分點，隱波溢價 0.24%。大戶持倉（截至 11月20日週）長短倉雙增約 19%，淨多倉 +723 張，處於跌市增倉象限。回測顯示持倉增減倉與 IV/Skew 均無預測邊際（IC 全部 |IC|≤0.035），僅供狀態參考。注意：數據匿名、週頻、僅恒指期貨，無逐行權持倉，換月跳變已標記。

### 下一交易日重點觀察清單
  
  
  
4. 恒指期權隱波處於歷史低分位，Skew 微升，留意波動率擴張機會。  
5. CCASS 顯示北向資金於核心權重股分化，摩根士丹利大幅減持阿里，關注機構調倉方向。

---



## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **0 條**散户单边拥挤信号（另有 1 條待评估、2 條因方向分歧记为中性不下注），暂无可评估样本（需要跑过若干交易日后才有意义）。

分方向看（样本小时仅记录）：

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 7 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。（用戶要求只作總結：逐日記錄表已移除，記錄仍留在 state 入面。）
> ⚠️ 出现连续两期牛熊街貨 as_of 相同的情况：T+1 披露滞后，该期的①号票沿用的是上期数值，统计里要按「未更新」看待。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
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
```

</details>
