# 每日港股盤前簡報（2026-11-04）

> 數據時點：港股 2026-11-03 收盤 ｜ 美股收市 Nov 3 04:30PM EST ｜ 採集 2026-11-04 00:31 UTC
> 採集時窗：盤前窗（2026-11-04 08:31（北京/港時間））｜ 美股盤後口徑：live ｜ 本期預測對應交易日：2026-11-04
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 標準盤前窗：預測對應今日開盤（注意：2026-11-03 的盤後時段仍在進行（ET 16:00–20:00），數值為進行中快照，非最終收市價；美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照）

**數據可用性提示：**

- 時窗/口徑：美股盤后可能仍在進行：本輪 AH 數值為進行中快照
- 時窗/口徑：美股時窗：美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照

---


> ⚠️ 本期校驗未完全通過：數據異常：美股盤后可能仍在進行：本輪 AH 數值為進行中快照；數據異常：美股時窗：美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 51,786.72 | -197.26 | -0.38% | 指數無盤後報價 | — | Nov 3 04:34PM EST |
| 標普500 | 7,568.92 | 27.52 | +0.36% | 指數無盤後報價 | — | Nov 3 04:30PM EST |
| 納斯達克 | 25,372.01 | 207.65 | +0.83% | 指數無盤後報價 | — | Nov 03 05:16PM EST |
| NVDA | 206.69 | 4.63 | +2.29% | 205.80 | -0.43% | Nov 03 07:29PM EST |
| AAPL | 331.90 | -6.42 | -1.90% | 329.65 | -0.68% | Nov 03 07:29PM EST |
| MSFT | 520.99 | 13.87 | +2.74% | 515.74 | -1.01% | Nov 03 07:29PM EST |
| GOOGL | 280.03 | 1.04 | +0.37% | 278.15 | -0.67% | Nov 03 07:29PM EST |
| AMZN | 250.69 | 5.06 | +2.06% | 248.41 | -0.91% | Nov 03 07:29PM EST |
| META | 621.03 | 14.30 | +2.36% | 616.99 | -0.65% | Nov 03 07:29PM EST |
| TSLA | 398.50 | -5.32 | -1.32% | 392.70 | -1.46% | Nov 03 07:29PM EST |
| 板塊:科技 | 176.51 | 2.29 | +1.31% | 176.20 | -0.18% | Nov 03 07:24PM EST |
| 板塊:金融 | 57.19 | -0.37 | -0.64% | 57.18 | -0.02% | Nov 03 07:17PM EST |
| 板塊:能源 | 66.68 | -0.57 | -0.85% | 66.88 | +0.30% | Nov 03 07:28PM EST |
| 板塊:可選消費 | 117.33 | -0.83 | -0.70% | 117.33 | +0.00% | Nov 03 07:05PM EST |
| 板塊:工業 | 171.32 | 1.61 | +0.95% | 171.04 | -0.16% | Nov 03 07:24PM EST |
| 板塊:必需消費 | 88.95 | -1.88 | -2.07% | 88.89 | -0.07% | Nov 03 07:26PM EST |
| 板塊:公用事業 | 43.42 | -0.25 | -0.57% | 43.39 | -0.07% | Nov 03 07:24PM EST |
| 板塊:醫療保健 | 184.02 | -0.58 | -0.31% | 184.00 | -0.01% | Nov 03 07:26PM EST |
| 板塊:材料 | 52.59 | -1.08 | -2.01% | 52.51 | -0.15% | Nov 03 07:11PM EST |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,576.08 | -20.67 | -0.27% | 不適用（本身就是連續價） | — | 2026-11-04 08:29:56（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 28,149.92 | -155.83 | -0.55% | 不適用（本身就是連續價） | — | 2026-11-04 08:29:56（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 51,741.40 | -153.60 | -0.30% | 不適用（本身就是連續價） | — | 2026-11-04 08:29:55（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 20.31 | 0.41 | +2.06% | 不適用（本身就是連續價） | — | 2026-11-04 08:29:55（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,813.20 | 35.20 | +0.28% | 不適用（本身就是連續價） | — | 2026-11-04 05:14:58（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**結論：三大指數常規盤收盤分化（道指 -0.38%、標普 +0.36%、納指 +0.83%），科技領漲（XLK +1.31%），物料/必需消費領跌；但盤後快照（19:31 ET）顯示七巨頭全線回落、期指轉跌，對港股開盤構成利空傳導，僅 A50 期貨 +0.28% 緩衝。**

- **常規盤收盤**：道瓊斯 51786.72（-0.38%）、標普 7568.92（+0.36%）、納指 25372.01（+0.83%）。板塊方面，科技（XLK +1.31%）、工業（XLI +0.95%）領漲；物料（XLB -2.01%）、必需消費（XLP -2.07%）領跌。權重股：NVDA +2.29%、MSFT +2.74%、META +2.36%、AMZN +2.06% 領漲；AAPL -1.90%、TSLA -1.32% 承壓。
- **盤後快照（live，19:31 ET）**：七巨頭盤後全線下行，NVDA -0.45%、MSFT -1.08%、AAPL -0.69%、GOOGL -0.72%、AMZN -0.95%、META -0.61%、TSLA -1.45%。板塊 ETF 盤後多數微跌，僅能源（XLE +0.30%）轉紅。中概代理 KWEB +0.13%、FXI +0.36% 顯示港股相關資產盤後企穩。
- **期指方向（24h 連續）**：ES -0.27%、NQ -0.55%、YM -0.30%，均低於常規盤收盤價；VIX 期貨 +2.06% 至 20.31，風險厭惡升溫。富時 A50 期貨 +0.28% 至 12813，為亞太時段提供支撐。
- **傳導判斷**：美股常規盤科技強勢未獲盤後確認，期指回落暗示亞太開盤承壓；但 A50 期貨偏強、KWEB/FXI 盤後轉紅，或限制港股低開幅度。

## 2. 宏觀與資產
**結論：長端利率維持高位 10Y-3M 利差 +92.7bp 為正斜率（非倒掛），2Y 缺失無法判斷 2s10s；美元指數 101.89 微升，WTI 96.45 反彈，黃金 3938.62 持穩；VIX 現貨 20.83（11-03），VIX 期貨 20.31（+2.06%），恐慌情緒邊際上升。**

- **美債收益率**：10Y 4.952%、5Y 4.743%、3M 4.025%。10Y-3M 擴大至 +92.7bp，長端利率維持高位，**不存在「長短利差倒掛」**。2Y 數據暫缺 2s10s 無法判斷。
- **美元/大宗**：DXY 101.89（+0.14%，as_of 11-03）；WTI 96.45（+0.38%）；COMEX 黃金 3938.62（-0.05%）。
- **波動率**：VIX 現貨 20.83（-1.51%，as_of 11-03）；**VIX 期貨 20.31（+2.06%）**，盤後恐慌指標上行，風險偏好邊際走弱。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR常規收盤(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 50.56 | 1:1 | 396.69 | -0.13% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 397.20（tencent_daily_k[2026-11-03]） |
| 阿里巴巴-W | 100.36 | 1:8 | 98.43 | -1.13% | 100.58 | 98.64 | -0.91% | 99.55（tencent_daily_k[2026-11-03]） |
| 美團-W | 18.84 | 1:2 | 73.91 | -0.59% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 74.35（tencent_daily_k[2026-11-03]） |
| 京東集團-SW | 26.91 | 1:2 | 105.57 | -1.61% | 27.10 | 106.31 | -0.92% | 107.30（tencent_daily_k[2026-11-03]） |
| 百度集團-SW | 76.97 | 1:8 | 75.49 | +1.06% | 76.95 | 75.47 | +1.03% | 74.70（tencent_daily_k[2026-11-03]） |
| 網易-S | 116.23 | 1:5 | 182.39 | -0.23% | 115.77 | 181.67 | -0.62% | 182.80（tencent_daily_k[2026-11-03]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8460（08:30:24，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**結論：核心權重 ADR 常規盤整體折價 -0.44%（adr_discount_mean），盤後折價收窄至 -0.36%（adr_discount_ah_mean），同口徑 4 隻（BABA/JD/BIDU/NTES）常規盤均值 -0.48% vs 盤後 -0.35%，變化 +0.12pp 屬基本持平（不足 0.15pp）。騰訊/美團為 OTC 無盤後報價屬正常，參考 KWEB/FXI 盤後轉正作為補充指向。**

- **騰訊 (TCEHY)**：常規盤折價 -0.13%（implied 396.69 vs 港股 397.2），OTC 無盤後時段。
- **阿里巴巴 (BABA)**：常規盤 -1.13% → 盤後 -0.91%（implied 98.64 vs 99.55），折價收窄 0.22pp。
- **美團 (MPNGY)**：常規盤 -0.59%（implied 73.91 vs 74.35），OTC 無盤後時段。
- **京東 (JD)**：常規盤 -1.61% → 盤後 -0.92%（implied 106.31 vs 107.3），折價收窄 0.69pp。
- **百度 (BIDU)**：常規盤溢價 +1.06% → 盤後 +1.03%，溢價微幅收窄。
- **網易 (NTES)**：常規盤 -0.23% → 盤後 -0.62%，折價擴大 0.39pp（盤後數據標記 suspect，僅供參考）。
- **拼多多 (PDD)**：無港股對標，不計入折溢價統計。
- **整體判斷**：同口徑比較顯示折價基本持平（ +0.123pp），重倉股 BABA/JD 盤後折價明顯收窄，對開盤構成邊際支撐。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,379.69（-119.31 / -0.51%） |
| 期貨數據時點 | 2026-11-04 02:50:22 |
| 恒指現貨收盤 | 23,525.97（+0.57%，as_of 2026-11-03） |
| 期現基差 | -146.28 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**結論：恒指夜期 23379.69（-0.51%），較現貨收盤 23525.97 貼水 146.28 點，隱含低開約 146 點；OI 數據暫缺。夜期貼水幅度較大，指向今日低開。**

- 夜期最新 23379.69（02:50），現貨參考 23525.97（11-03 收盤）。
- 基差 -146.28 點，夜期顯著貼水，對應 -146.3。
- 恒指期貨 OI 無免費源，本期暫缺。

## 5. 南向資金

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |
|---|---|---|---|---|
| 2026-10-21 | -22.98 | -21.37 | -44.35 | -0.90% |
| 2026-10-22 | -32.25 | -59.93 | -92.18 | -3.03% |
| 2026-10-23 | -25.99 | 9.29 | -16.70 | +0.69% |
| 2026-10-26 | -7.32 | -13.44 | -20.75 | +0.51% |
| 2026-10-27 | -9.00 | -3.38 | -12.38 | -0.73% |
| 2026-10-28 | 0.56 | -8.60 | -8.04 | +0.23% |
| 2026-10-29 | 7.82 | -41.40 | -33.59 | -0.59% |
| 2026-10-30 | -22.61 | -12.98 | -35.60 | +1.46% |
| 2026-11-02 | -28.37 | -16.32 | -44.69 | +0.42% |
| 2026-11-03 | 149.14 | 85.06 | 234.20 | +0.57% |

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）（幣種未逐一核實，見 README 已知限制）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY；本表與下方南向圖**同一窗口**（近 10 個交易日）。
<!-- PROGRAM-BLOCK-END -->

**結論：11-03 單日淨流入 234.2 億人民幣，滬股通 +149.14、深股通 +85.06，結束前 9 個交易日連續淨流出格局，形成 1 日流入 streak，短期資金面轉暖。**

- 近 10 日累計流入 112.28 億，但前 9 日多為流出，單日 234.2 億為近期最大單邊流入。
- 成交額 954.47 億，活躍度提升。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 京東集團-SW(09618) | 107.300 | +5.61% | 18.3 | 17,206,391 |
| 安踏體育(02020) | 78.150 | +3.65% | 8.8 | 11,346,975 |
| 中國平安(02318) | 51.650 | +2.68% | 26.0 | 50,592,383 |
| 創科實業(00669) | 135.300 | +2.19% | 7.8 | 5,833,645 |
| 美團-W(03690) | 74.350 | +1.78% | 17.8 | 23,940,420 |
| 小米集團-W(01810) | 28.600 | +1.78% | 57.9 | 202,982,521 |
| 騰訊控股(00700) | 397.200 | +1.27% | 80.1 | 20,140,184 |
| 香港交易所(00388) | 377.400 | +1.23% | 12.0 | 3,190,380 |
| 友邦保險(01299) | 75.750 | +0.46% | 12.8 | 16,814,228 |
| 中國移動(00941) | 80.600 | +0.44% | 14.0 | 17,419,387 |
| 滙豐控股(00005) | 134.100 | +0.30% | 15.3 | 11,370,667 |
| 快手-W(01024) | 27.520 | +0.29% | 8.9 | 31,974,883 |
| 阿里巴巴-W(09988) | 99.550 | +0.10% | 56.5 | 56,486,186 |
| 中國銀行(03988) | 5.850 | -0.17% | 14.0 | 240,306,484 |
| 建設銀行(00939) | 10.110 | -0.30% | 33.0 | 327,948,225 |
| 工商銀行(01398) | 7.740 | -0.45% | 19.1 | 247,871,640 |
| 百度集團-SW(09888) | 74.700 | -1.26% | 10.2 | 13,633,038 |
| 中國海洋石油(00883) | 24.040 | -1.96% | 24.8 | 104,834,100 |

> 恒指整市成交額：2026-11-03 為 2,364 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**結論：科網板塊 ADR 盤後折價收窄（BABA/JD）與美股科技盤後回落博弈，港股 11-03 表現強勢（騰訊 +1.28%、京東 +5.61%、美團 +1.78%），今日開盤承壓下關注能否企穩；金融股滙豐/平安偏強，銀行股普遍偏弱；消費股安踏 +3.65% 領漲；能源股中海油 -1.96% 承壓。**

- **科網**：ADR 盤後改善 + 南向大幅流入 為支撐；美股科技盤後 -0.9% 至 -1.5%、NQ 期指 -0.55% 為壓制。關注 23394（箱體下沿）得失。
- **金融**：平安 +2.68% 顯著強於大市，滙豐 +0.30% 企穩，三大行微跌。南向流入利好大金融權重。
- **消費/醫藥**：安踏 +3.65%、創科 +2.19% 相對強勢（推測：昨日相對強勢，下一交易日可作防守觀察）。
- **能源/地產**：中海油 -1.96% 跟隨油價震盪；內房板塊無核心數據，維持觀望。

## 7. 港股今日焦點
**結論：亞太時段日經 -1.02%、韓國 +1.64%（均為盤中未收盤，截至 00:29 UTC），A 股三大指數盤中下跌（上證 -0.82%、深證 -1.21%、創業板 -2.73%），外圍風險偏好轉弱。港股今日焦點：① 夜期貼水 146 點能否於開盤回補；② 南向 234 億流入能否支撐盤中反彈；③ 23394 箱體下沿與 23253 MA5 雙重支撐測試。**

- **亞太指數**：日經 225 62435（-1.02%，盤中未收盤），韓國 KOSPI 5741（+1.64%，盤中未收盤），台灣加權 44920（-0.65%，已收盤 11-02）。
- **A 股**：上證 3608（-0.82%）、深證 10877（-1.21%）、創業板 2392（-2.73%），均為盤中未收盤數據，反映內地風險偏好降溫。
- **焦點推演（推測）**：外圍疲軟 + 夜期貼水 → 低開概率大；南向資金強勢入場 + ADR 盤後折價收窄 → 低開後有反彈動能，關注箱體下沿 23394 是否有效支撐。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 參與者（ID） | 持股(股) | 增減(股) | 增減% | 佔比 |
|---|---|---|---|---|---|
| 00700 | GOLDMAN SACHS (ASIA) SECURITIES LTD（B01451）｜高盛 | 370,966,816 | +6,290,450 | +1.73% | 4.07% |
| 00700 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 366,281,170 | -1,364,658 | -0.37% | 4.02% |
| 00700 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,918,888,859 | -1,173,660 | -0.04% | 32.10% |
| 00700 | MORGAN STANLEY HONG KONG SECURITIES LTD（B01274）｜摩根士丹利 | 315,695,545 | +902,875 | +0.29% | 3.47% |
| 09988 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 601,202,390 | +6,376,755 | +1.07% | 3.02% |
| 09988 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 6,493,361,560 | -5,119,274 | -0.08% | 32.62% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 958,186,835 | -4,920,600 | -0.51% | 4.81% |
| 09988 | BNP PARIBAS（C00093） | 190,659,240 | +2,359,646 | +1.25% | 0.95% |
| 03690 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 523,687,889 | +46,802,744 | +9.81% | 8.48% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 464,190,870 | -3,112,770 | -0.67% | 7.51% |
| 03690 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 128,645,124 | +2,142,227 | +1.69% | 2.08% |
| 03690 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 191,131,362 | +1,897,536 | +1.00% | 3.09% |
| 00005 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 377,606,966 | -17,628,957 | -4.46% | 2.20% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 1,433,603,544 | +1,539,453 | +0.11% | 8.36% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 97,158,603 | +516,000 | +0.53% | 0.56% |
| 00005 | BANK OF CHINA (HONG KONG) LTD（C00033） | 443,166,900 | +391,695 | +0.09% | 2.58% |
| 00939 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 8,221,542,283 | +26,733,486 | +0.33% | 3.41% |
| 00939 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 1,120,763,058 | +25,188,216 | +2.30% | 0.46% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 5,032,498,994 | -10,512,196 | -0.21% | 2.09% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 31,112,867,276 | +9,407,000 | +0.03% | 12.94% |
| 01398 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 24,665,693,120 | +39,717,246 | +0.16% | 28.41% |
| 01398 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 953,837,490 | +21,032,487 | +2.25% | 1.09% |
| 01398 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 6,263,771,151 | -16,218,851 | -0.26% | 7.21% |
| 01398 | BANK OF CHINA (HONG KONG) LTD（C00033） | 1,943,874,520 | -7,779,935 | -0.40% | 2.23% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 2,019,348,553 | +5,143,000 | +0.26% | 9.30% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 857,718,000 | +2,251,213 | +0.26% | 3.95% |
| 00941 | BANK OF CHINA (HONG KONG) LTD（C00033） | 318,726,780 | -1,273,720 | -0.40% | 1.46% |
| 00941 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 756,022,667 | -687,489 | -0.09% | 3.48% |
| 02318 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 628,653,894 | -17,454,308 | -2.70% | 8.44% |
| 02318 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 3,016,818,352 | +12,191,991 | +0.41% | 40.50% |
| 02318 | BNP PARIBAS（C00093） | 247,946,002 | -5,704,156 | -2.25% | 3.32% |
| 02318 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 278,400,292 | +3,740,500 | +1.36% | 3.73% |

> 差分區間：2026-11-02 → 2026-11-03；此表由程式按兩日快照差分產生，是模塊 8 的信號來源。
> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。正文引用增减持时必须带 ID，避免与同名行混淆。
<!-- PROGRAM-BLOCK-END -->

**結論：本期差分數據正常，區間 11-02→11-03。核心觀察：中國結算（南向）在騰訊(A00003 -54.9萬)、阿里(A00003 -492萬/A00004 -178萬)、美團(A00003 -311萬/A00004 -85萬)均呈減持；在滙豐(A00003 +154萬)、平安(A00003 +337萬/A00004 +374萬)、中移動(A00003 +514萬/A00004 +225萬)、工行(A00003 +109萬)增持。外資券商動向分化：花旗大幅增持美團(+4680萬)、建行(+2673萬)，減持滙豐(-1763萬)、平安(-1.75億)；高盛增持騰訊(+629萬)、工行(+66萬)。**

- **00700 騰訊**：中國結算 A00003 -54.9萬股（-0.088%）；高盛 +629萬（+1.73%）；渣打 -136萬；滙豐 -117萬。
- **09988 阿里**：中國結算 A00003 -492萬（-0.511%）、A00004 -178萬（-0.182%）；UBS +638萬；花旗 +98萬；滙豐 -512萬。
- **03690 美團**：中國結算 A00003 -311萬（-0.666%）、A00004 -85萬（-0.123%）；**花旗 +4680萬（+9.81%）** 為最大單一增倉；UBS +214萬；渣打 +190萬。
- **00005 滙豐**：中國結算 A00003 +154萬（+0.107%）、A00004 +52萬（+0.534%）；花旗 -1763萬（-4.46%）。
- **00939 建行**：中國結算 A00003 +941萬、A00004 -1.05億；UBS +2519萬；花旗 +2673萬。
- **01398 工行**：中國結算 A00003 +109萬；滙豐 +3.97億；UBS +2.10億；花旗 -1.62億。
- **00941 中移動**：中國結算 A00003 +514萬、A00004 +225萬。
- **02318 平安**：中國結算 A00003 +337萬、A00004 +374萬；滙豐 +1.22億；花旗 -1.75億；法巴 -570萬。

## 9. 牛熊證街貨分布分析
**結論：數據日期 11-02，牛證佔 45.2%、熊證 54.8%，街貨偏空。牛證重貨帶 22400-22499（距現貨 -1076 點），熊證重貨帶 23800-23899（距現貨 +323 點）。六日趨勢：牛證街貨 +13.8%（7035→8007）、熊證 +17.8%（8244→9710），雙雙遞增，顯示雙向加碼。短期阻力關注 23850 熊證重貨帶，支撐關注箱體下沿 23394，牛證重貨帶距離較遠支撐力度一般。**

- **街貨比例**：牛 45.2% : 熊 54.8%，散戶持倉偏空。
- **重貨帶**：牛證 22400-22499（bull_heavy，933.5 張），距現貨 23526 下方 1076 點；熊證 23800-23899（bear_heavy，1142.9 張），距現貨上方 323 點。
- **六日趨勢（history，舊→新）**：牛證 7035→7102→7819→7469→7709→8007（+13.8%）；熊證 8244→8337→8711→9378→10148→9710（+17.8%），雙雙整體增加，中間有回落。
- **風險位**：上破 23850 觸發殺熊；回落至 22450 附近觸發殺牛（但距離較遠，短期機率低）。

## 10. 關鍵支持/阻力位
**結論：綜合技術位、箱體與牛熊重貨帶交叉驗證，阻力依次為 23549（近 5 日高）、23658（箱體上沿）、23850（熊證重貨帶）；支撐依次為 23394（箱體下沿）、23253（MA5）、23220（MA10）、22928（近 5 日低）。**

- **阻力**：
1. 23549.31（近 5 日最高），距現貨 +23 點。
2. 23658.00（開盤箱體上沿），距現貨 +132 點。
3. 23849.50（熊證重貨帶中位），距現貨 +323 點。
- **支撐**：
1. 23394.00（開盤箱體下沿），距現貨 -132 點。
2. 23253.44（MA5），距現貨 -272 點。
3. 23220.02（MA10），距現貨 -306 點。
4. 22928.27（近 5 日最低），距現貨 -598 點。

## 11. 開盤預測總結

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | +0.94 |
| 七巨頭盤後漲跌幅均值 % | -0.83 |
| ADR 正式盤折溢價均值 % | -0.44 |
| ADR 盤後折溢價均值 %（覆蓋 4/有盤後之 ADR） | -0.35 |
| 　同口径比較（4 只同時有兩段報價）：常規盤 vs 盤後 | -0.48% vs -0.35%（+0.12pp） |
| KWEB 盤後 % | +0.13 |
| FXI 盤後 % | +0.36 |
| 標普期貨 % | -0.27 |
| 納指期貨 % | -0.55 |
| A50 期貨 % | +0.28 |
| VIX 期貨 % | +2.06 |
| 恒指参考收盤（上一交易日） | 23,525.97 |
| 隱含跳空指向（夜期−參考收盤，點） | -146.3 |
| 指向口徑 | 夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向 |
| 夜期基差（點） | -146.3 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.88 |
| 上一交易日自身路徑（2026-11-03） | 高開高走 |
| 　其開盤跳空 / 收盤較開盤（點） | +76 / +56 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +1076 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | +324 |
| 牛證六日街貨趨勢 | 整體增加（中間有回落，+13.8%） |
| 熊證六日街貨趨勢 | 整體增加（中間有回落，+17.8%） |
| 美債 10Y−3M（bp） | +92.7 |
| 美債 5Y−10Y（bp） | -20.9 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +92.7bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 阻力階梯（由近到遠） | 23,549（近5日最高，+23 點）、23,658（開盤箱体上沿，+132 點）、23,850（熊證重貨帶(23800-23899)，+324 點） |
| 支持階梯（由近到遠） | 23,394（開盤箱体下沿，-132 點）、23,253（MA5，-272 點）、23,220（MA10，-306 點）、22,928（近5日最低，-598 點） |
| 南向 5 日合計（億） | +112.28 |
| 南向連續天數/方向 | 1 日流入 |
| 恒指 5 日漲跌幅 % | +2.10 |
| 現價 vs MA5 % | +1.17 |
| 近5日平均振幅（點） | 263 |
| 昨日振幅（點）/ 較均值 % | 202 / -23.2 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 2,364 / 2,053 |
| 量能比（昨日/近5日均） | 1.15 |
| 隱含跳空 ÷ 近5日平均振幅 | 0.56 |
| 開盤方向票（多/空，差值） | 3/3，差 0 |
| 反轉共振計分（0-4） | 2 |
| 震盪共振計分（0-4） | 2 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 23,394–23,658 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏空（正式票 3 票 = {'偏空': 2, '偏多': 1}，最大同向 2 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏多（反指：做多/避低开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=units_chg_pct；多方均值 -2.782 vs 空方均值 0.315（1 只多 / 2 只空）；计入正式票 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 45.2% vs 熊 54.8% → 散户偏空（附 bands 求和口径：牛 5,973.0 vs 熊 4,699.9；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 +234.20 億、連續 1 日流入 → 散户方向偏多（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF **份額變化**：多方工具 -2.78% vs 空方工具 +0.31%（1 多 / 2 空）→ 散户偏空（正式票）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（4 只同時有常規盤與延展報價）：常規盤均值 -0.48% vs 延展均值 -0.35% → 基本持平（变化不足 0.15pp），**不得寫「明顯偏負/折價擴大」**；（全樣本 7 只的常規盤均值 -0.44% 口径不同，不可直接對比）
- 美股七巨頭常規盤（+）與盤後（-）方向相反 → 隔夜方向未獲盤后確認，高/低開後延續性存疑
- 恒指上一交易日收在當日區間上沿（位置 0.88）但夜期貼水 -146 點 → 高開低走（獲利回吐）概率上升
- 上一交易日為「高開高走」单边（跳空 +76 點、收盤較開盤 +56 點）→ 趋势延续中，反轉需要新的催化
- 開盤方向票多3/空3，接近平衡 → 平開或箱體整理的概率上升
- 昨日振幅 202 點 < 近5日均值 263 點（波動收縮）→ 容易走出區間震盪，突破後才谈趋势
- 利率曲線：10Y-3M +92.7bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

**口徑與閾值（可复核）**
- `開盤方向票`：A50 / ES / NQ / ADR延展时段均值 / KWEB / FXI 六个指标各自按符号投票；`差值`＝|多票−空票|，差值 ≤1 记 1 分（震荡计分）。
- `隱含跳空`：仅在 `timing.is_pre_open=true` 时计算（夜期−港股参考收盤）；否则一律「暫缺」——非盘前窗时期货与现货同为当日数据，其差只是**期现基差**，不是开盘指向。
- `隱含跳空 ÷ 近5日平均振幅` < 0.5 记 1 分（跳空不足以形成单边）。
- `昨日振幅 < 近5日均值`（波动收缩）记 1 分；`恒指成交額 < 0.9×近5日均量`（缩量）记 1 分。两者构成震荡计分的其余两票。
- `反轉共振計分`：①七巨头常规盘与延展时段方向相反 ②上一交易日收在区间极端位置（≤0.15 或 ≥0.85）③**牛/熊证重货带落在现货 ±250 点内**（这是「可触发距离」的明确阈值；超出 250 点只作背景、不计分也不计走向票）④南向连续 ≥3 日净流出或流入。每条 1 分。
- `prob` 的口径：＝`path_probs[intraday]`，即**基准情景那条路径**的概率；要表达「低开/高开的总概率」请另外把两条相加写出来（例：低開高走 0.25 + 低開低走 0.40 = 0.65）。
- 利率曲线只有**当期水平**（没有前值序列）→ 不得写「陡峭化/平坦化」这类变化判断，只能写正斜率/倒挂与利差水平；2Y 缺失时 2s10s 不判。
- 非 `pre_open` 时窗：**任何路径的触发/失效条件都不得引用夜期基差**（那时夜期与现货同为当日数据，差值只是基差）；引用为「暫缺」的指标（如隱含跳空）也不得写进触发条件。
- 震盪計分 0 ＝ 缺乏箱体拉锯证据（日内容易走单边），**不等于趋势一定延续**；反轉分高时提示方向可能反覆（例如低開後低開高走）。
- 路径判定口径（回填也用同一口径）：`|開盤−前收| ≤30 點`＝平開/區間震盪；`|收盤−開盤| ≤30 點`＝日內無方向（區間震盪）；`>120 點` 才记明显单边。
- 散戶方向代理投票（≥2 张**正式票**同向才算方向，否则中性不下注）：①牛熊證街貨**占比**（与模块 9 同口径；注意它与「重货带 bands 求和」是两个不同口径，数字不同不是结论翻转）②南向港股通（纯度中等，研报称反向价值集中在买端）③杠反 ETF（**份额差分就绪前只观察、不计入正式票**）。表内「反向操作方向」列才是反指要做的那一边，别把方向票当操作信号。

**五條開盤路徑 + 中性背景的證據骨架（程序側，概率由模型填）：**

| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |
|---|---|---|---|
| 高開高走 | 多頭開盤票 3：A50期貨 +0.28、KWEB 盤後 +0.13、FXI 盤後 +0.36 | 上行日內票 0：無支持證據 | __ |
| **高開低走（反轉）** | 多頭開盤票 3：A50期貨 +0.28、KWEB 盤後 +0.13、FXI 盤後 +0.36 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **低開高走（反轉）** | 空頭開盤票 4：夜期隱含跳空 -146.30、納指期貨 -0.55、標普期貨 -0.27、ADR 盤後均值折溢價 -0.35 | 上行日內票 0：無支持證據 | __ |
| 低開低走 | 空頭開盤票 4：夜期隱含跳空 -146.30、納指期貨 -0.55、標普期貨 -0.27、ADR 盤後均值折溢價 -0.35 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：開盤方向票多3/空3，接近平衡、昨日振幅 202 點 < 近5日均值 263 點、近5日平均振幅 263 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 0 vs 下行票 1） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 324 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 1076 點（距離較遠，**不計入走向票**） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 2/4；震盪共振計分 2/4（開盤票差 0、昨日振幅/近5日均值 -23.2%、量能/近5日 1.15 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**結論：預測 2026-11-04 低開（gap_range -150~-50），五條路徑機率分佈：低開低走 35%、低開高走 30%、區間震盪 20%、高開低走 10%、高開高走 5%。反轉概率 40%（高開低走+低開高走），震盪概率 20%。關鍵確認信號：NQ 期指、A50 期貨、南向資金。**

- **高開高走（趨勢延續，5%）**：需夜期轉升水、ADR 盤後溢價擴大、南向持續流入、NQ 期指轉正。確認：開盤 30 分鐘收復 23526 並站上 23658。失效：開盤即跌破 23394。
- **高開低走（利好出盡/反轉 10%）**：需高開後遇阻回落，參考 ：上日收盤位置 0.88（區間高位）、夜期貼水 -146、常規盤與盤後方向相反、開盤方向票多空平衡。確認：開盤 30 分鐘跌破 23394。失效：站穩 23549。
- **低開高走（逢低吸納/反轉 30%）**：低開幅度收斂於 -100 以內、夜期基差未進一步擴大、熊證重貨帶在上方且熊證街貨遞增（+17.8%）、南向連續流入（1 日）、A50 期貨偏強（+0.28%）。確認：開盤 30 分鐘收復 23450 並向 23549 發起衝擊。失效：跌破 23394 並放量。
- **低開低走（趨勢向下 35%）**：夜期貼水 -146 持續、NQ 期指 -0.55% 領跌、美股七巨頭盤後全線下行、VIX 期貨 +2.06%、上日振幅收縮（202 < 263）但方向向下突破。確認：開盤 30 分鐘跌破 23394 並向 23253（MA5）延伸。失效：企穩 23394 並反彈超 50 點。
- **區間震盪（箱體拉鋸 20%）**：**程式側震盪計分 2/4**，引用線索：① 開盤方向票多 3/空 3 接近平衡；② 昨日振幅 202 點 < 近 5 日均值 263 點（波動收縮）。**箱體上下沿 23394–23658（/box_high，非全日區間）**。成立條件：隱含跳空 146 點約等於近 5 日平均振幅 0.56 倍（略高於 0.5 閾值）、成交額 2364 億 > 近 5 日均值 2053 億（未縮量）。確認：開盤 30 分鐘在 23394-23658 窄幅整理。失效：有效突破任一沿並放量。

- **基準情景**：低開低走（35%），。
- **全日區間**：基於近 5 日平均振幅 263 點 × VIX 升波係數 ≈ ±270 點，以預估開盤 23380 為中心 → , （與箱體 23394-23658 不同，為全日潛在波動區間）。
- **關鍵觀察信號**：`nq_futures`（納指期貨方向）、`a50_futures`（A50 期貨支撐）、`southbound`（南向資金延續性）。

### 今日重點觀察清單
1. **開盤缺口與箱體下沿 23394 攻防**：夜期貼水 146 點能否於開盤即時回補，跌破 23394 將測試 MA5 23253。
2. **南向資金能否延續流入**：單日 234 億為近期極值，若盤中轉流出將加劇下行壓力。
3. **NQ 期貨亞洲時段走勢**：NQ -0.55% 為核心外圍指向，若跌幅擴大至 -1% 以上，港股難以獨善其身。
4. **熊證重貨帶 23850 壓制力度**：若反彈觸及 23700 附近，留意殺熊觸發帶來的拋壓。
5. **科網權重股（騰訊/阿里/美團/京東）分時走勢**：ADR 盤後折價收窄能否轉化為盤中相對強勢，決定指數反彈高度。

【預測】direction=低開; ~-50; intraday=低開低走; path_probs=高開高走:0.05,高開低走:0.10,低開高走:0.30,低開低走:0.35,區間震盪:0.20; ; ; ; ; ; key_signal=nq_futures

---

## 附錄：開盤預測回填（程式自動統計，非模型推演）

**累計統計（n=2）**：方向命中率 50.0%（1/2）；路徑命中率 0.0%（0/2）；跳空區間命中率 50.0%（1/2）；全日區間命中率 100.0%（2/2）；跳空預測平均絕對誤差 43.2 點；實際出現反轉（高開低走/低開高走）的比例 0.0%；反轉概率 Brier 0.1225（判定正確 2/2）；實際出現區間震盪的比例 0.0%；震盪概率 Brier 0.125（判定正確 2/2）

| 預測日 | 預測方向 | 預測跳空(點) | 實際跳空(點) | 預測路徑 | 實際路徑 | 路徑 | 反轉概率 | 實際反轉 | 反轉Brier | 震盪概率 | 實際震盪 | 震盪Brier |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | 高開 | -20~+80 | +7 | 區間震盪 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.30 | 否 | 0.090 |
| 2026-11-03 | 高開 | +100~+180 | +76 | 區間震盪 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.40 | 否 | 0.160 |

> 口徑：實際跳空 = 預測日恒指開盤 − 上一交易日收盤（點）。平開判定 |gap|≤30 點，區間震盪判定 |gap|≤120 點。路徑判定：先按跳空定「高開/低開/平開」，再按「收盤 vs 開盤」定「高走/低走」，兩者組合為四條路徑；|收盤−開盤|≤30 點記為區間震盪。反轉 = 高開低走 或 低開高走；Brier 為反轉概率的均方误差（0 完美，越小越好）。

## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **2 條**散户单边拥挤信号（另有 1 條待评估、0 條因方向分歧记为中性不下注）：**与散户反向**胜率 2/2 = 100.0%；顺散户方向胜率 0/2 = 0.0%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏空：反指命中 2/2（100.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | 2026-11-02 | 偏空（2 票同向） {'cbbc': '偏空', 'south': '偏空'} | 偏多（反指做多/回避杀跌） | 6290.7 | 5069.2 | 1.241 | -35.6 | +0.42 | ✓ |
| 2026-11-03 | 2026-11-03 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏空', 'li_etf': '中性'} | 偏多（反指做多/回避杀跌） | 5973.0 | 4699.9 | 1.271 | -44.69 | +0.57 | ✓ |
| 2026-11-04 | 2026-11-04 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏多', 'li_etf': '偏空'} | 偏多（反指做多/回避杀跌） | 5973.0 | 4699.9 | 1.271 | 234.2 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- collected_utc: 2026-11-04 00:31 UTC (08:31 HKT)
- hk_phase: pre_open (predicting today's open, target_date: 2026-11-04)
- us_phase: us_afterhours (US after-hours in progress at 19:31 ET)
- ah_status: live (after-hours snapshot, not final)
- is_pre_open: true

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI -0.38%, SPX +0.36%, IXIC +0.83% (regular close)
   - Sectors: Tech +1.31% (XLK), Financial -0.64%, Energy -0.85%, Cons Disc -0.7%, Industrial +0.95%, Cons Staples -2.07%, Utilities -0.57%, Healthcare -0.31%, Materials -2.01%
   - Megacaps: NVDA +2.29%, AAPL -1.9%, MSFT +2.74%, GOOGL +0.37%, AMZN +2.06%, META +2.36%, TSLA -1.32%
   - After-hours (live snapshot at ~19:31 ET): Most megacaps down (NVDA -0.45%, AAPL -0.69%, MSFT -1.08%, GOOGL -0.72%, AMZN -0.95%, META -0.61%, TSLA -1.45%). XLK -0.18%, XLF -0.02%, XLE +0.3%, XLY 0%, XLI -0.16%, XLP -0.07%, XLU -0.07%, XLV -0.01%, XLB -0.15%. KWEB +0.13%, FXI +0.36%. BABA +0.22%, JD +0.71%, BIDU -0.02%, NTES 0% (suspect), PDD +0.04%. TCEHY/MPNGY no AH (OTC).
   - Futures (24h continuous): ES -0.27%, NQ -0.55%, YM -0.30%, VIX Fut +2.06%, A50 +0.28%.

2. **Macro/Assets:**
   - Yields: 10Y 4.952%, 5Y 4.743%, 3M 4.025%. 10Y-3M = +92.7bp (positive, not inverted). 2Y missing.
   - Commodities: WTI 96.45 (+0.38%), Gold 3938.62 (-0.05%).
   - VIX: 20.83 (-1.51%, as of 2026-11-03). VIX Fut 20.31 (+2.06%).
   - DXY: 101.89 (+0.14%, as of 2026-11-03).

3. **ADR:**
   - Tencent (OTC): Regular discount -0.13% (implied 396.69 vs HK 397.2). No AH.
   - Alibaba: Regular -1.13%, AH -0.91% (implied 98.64 vs HK 99.55). AH improved.
   - Meituan (OTC): Regular -0.59%. No AH.
   - JD: Regular -1.61%, AH -0.92% (implied 106.31 vs HK 107.3). AH improved.
   - Baidu: Regular +1.06% (premium), AH +1.03%. Slight narrowing.
   - NetEase: Regular -0.23%, AH -0.62% (widened discount).
   - PDD: No HK ref.
   - Common 4 (BABA, JD, BIDU, NTES): Regular avg -0.48%, AH avg -0.35%, delta +0.123pp (basically flat per derived).

4. **Night Futures:**
   - HSI Futures: 23379.69 (-0.51%, -119.31 pts) as of 2026-11-04 02:50.
   - HSI Cash (2026-11-03 close): 23525.97.
   - Basis: -146.28 (futures discount). OI missing.

5. **Southbound:**
   - Latest (2026-11-03): Total +234.2B RMB (Shenzhen +85.06, Shanghai +149.14). Large inflow.
   - History: Previous 9 days mostly outflows. Streak: 1 day inflow.

6. **Sector View (HK Stocks 2026-11-03):**
   - Tech: Tencent +1.28%, Alibaba +0.10%, Meituan +1.78%, JD +5.61%, NetEase +2.99%, Xiaomi +1.78%, Kuaishou +0.29%.
   - Financials: HSBC +0.30%, CCB -0.30%, ICBC -0.45%, BoC -0.17%, Ping An +2.68%, AIA +0.46%, HKEX +1.23%.
   - Energy: CNOOC -1.96%.
   - Consumption: Anta +3.65%.

7. **Global Asia (as of 2026-11-04 00:29 UTC, session_state: "盘中未收盘"):**
   - Nikkei 225: -1.02% (intraday)
   - Kospi: +1.64% (intraday)
   - Taiwan Weighted: -0.65% (as of 2026-11-02, closed)
   - A-shares: SH -0.82%, SZ -1.21%, ChiNext -2.73% (intraday)

8. **CCASS Diff (2026-11-02 -> 2026-11-03):**
   - 00700: CSDC A00003 -549k (-0.088%), A00004 not in top diff? Wait, diff shows A00003 -549k. GS +6.29M, SCB -1.36M, HSBC -1.17M, MS +0.9M, UBS +0.58M.
   - 09988: CSDC A00003 -4.92M (-0.511%), A00004 -1.78M (-0.182%). UBS +6.38M, HSBC -5.12M, BNP +2.36M, Citi +0.98M.
   - 03690: CSDC A00003 -3.11M (-0.666%), A00004 -0.85M (-0.123%). Citi +46.8M, UBS +2.14M, SCB +1.90M, HSBC -1.57M.
   - 00005: CSDC A00003 +1.54M (+0.107%), A00004 +0.52M (+0.534%). Citi -17.6M, BNP +0.35M, UBS -0.27M.
   - 00939: CSDC A00003 +9.41M (+0.03%), A00004 -10.5M (-0.208%). Citi +26.7M, UBS +25.2M, BoC -9.28M, HSBC +7.59M.
   - 01398: CSDC A00003 +1.09M (+0.004%), A00004 not in top diff. HSBC +39.7M, UBS +21.0M, Citi -16.2M, BoC -7.78M, GS +0.66M.
   - 00941: CSDC A00003 +5.14M (+0.255%), A00004 +2.25M (+0.263%). BoC -1.27M, HSBC -0.69M, SCB -0.25M.
   - 02318: CSDC A00003 +3.37M (+0.466%), A00004 +3.74M (+1.362%). Citi -17.5M, HSBC +12.2M, BNP -5.7M, MS +1.45M.

9. **CBBC Street (2026-11-02):**
   - Ratio: Bull 45.2% : Bear 54.8% (Bear heavy).
   - Bull heavy band: 22400-22499 (933.5). Bear heavy band: 23800-23899 (1142.9).
   - Spot (HSI close 23525.97): Dist to bull heavy 1076.5 pts below, dist to bear heavy 323.5 pts above.
   - 6-day trend: Bull +13.8% (7035 -> 8007), Bear +17.8% (8244 -> 9710). Both increasing.
   - Total OI (sum bands): Bull 5973, Bear 4699.9 (Bull > Bear in this metric, but ratio uses different calc).

10. **Key Levels (Derived Ladder):**
    - Resistances: 23549.31 (5d high, +23), 23658 (Box high, +132), 23849.5 (Bear heavy, +323).
    - Supports: 23394 (Box low, -132), 23253.44 (MA5, -272), 23220.02 (MA10, -306), 22928.27 (5d low, -598).

11. **Derived Prediction Inputs:**
    - open_bias: US megacap close +0.94%, AH -0.83%. ES -0.27%, NQ -0.55%, A50 +0.28%. ADR regular avg -0.44%, AH avg -0.355%. Implied gap -146 pts. HK ref close 23525.97.
    - last_day_close_position: 0.88 (high in range).
    - last_day_path: High open high walk (+76 gap, +56 close-open).
    - box: oscillation_score 2. Box 23394-23658. Clues: open votes balanced 3/3, yesterday range 202 < 5d avg 263 (vol contraction).
    - structure: Bear heavy 23800-23899 (323 pts above), Bull heavy 22400-22499 (1076 pts below). Bull 6d up, Bear 6d up.
    - flow: Southbound 5d sum +112.28, streak 1 day inflow.
    - technicals: HSI 5d +2.1%, MA5 23253, MA10 23220, Spot vs MA5 +1.17%.
    - retail_proxies: CBBC bearish, South bullish, LI ETF bearish -> Crowd bearish (2 vs 1). Contrarian bullish.
    - rates_curve: 10Y-3M +92.7bp (positive, not inverted).
    - reversal_risk_score: 2. Clues: ADR common flat, US megacap reg vs AH opposite, HSI close high in range but night futures discount -146, prev day high open high walk, open votes balanced, range contraction, rates not inverted.
    - implied_gap_pts: -146.3 (night futures vs prev cash close).

**Prediction Logic (Module 11):**
- Target date: 2026-11-04 (today).
- Gap range: derived.implied_gap_pts -146.3. But need to consider A50 +0.28%, NQ -0.55%. Beta 0.4-0.6. NQ -0.55% * 0.5 ~ -0.275% on HSI (23526 * -0.00275 = -65 pts). ES similar. A50 +0.28% supports. Night futures already at -146 discount. The gap_range in prediction_review for previous days were like -20~+80, +100~+180. Current night futures at 23379 vs cash 23526 = -147. So gap likely negative. Let's say -150 to -50.
- Direction: Low open (gap down).
- Intraday paths:
  - Low open high walk (reversal): Night futures discount but basis not weakening? Basis is -146. Bear heavy above (323 pts). Bull heavy far below. Southbound inflow. A50 up. VIX fut up. Reversal risk score 2. Oscillation score 2.
  - Low open low walk: Trend down.
  - Range bound: Box 23394-23658. Oscillation score 2 (>=2). Open votes balanced. Range contraction. Implied gap vs avg range 0.56 (<0.5? No, 0.56 > 0.5). Wait derived says implied_gap_vs_avg_range 0.56. Rule: "隱含跳空小於近5日平均振幅的 0.5 倍" -> 0.56 > 0.5, so not strictly met. But oscillation_score is 2 based on votes balance and range contraction.
  - High open paths unlikely given -146 futures discount.

Probabilities:
- Low open high walk (reversal): 30% (Southbound inflow, A50 up, bear heavy above but not too close, bull heavy far, reversal clues exist but not overwhelming).
- Low open low walk: 35% (Night futures discount large, US AH weak, VIX up, US megacap AH down).
- Range bound: 20% (Oscillation score 2, votes balanced, range contraction).
- High open low walk: 10% (Unlikely but possible if futures reverse sharply).
- High open high walk: 5%.

Reversal_prob = High open low walk + Low open high walk = 10% + 30% = 40%.
Osc_prob = Range bound = 20%.
Sum = 100%.

Base low/high: Derived base_low 22850, base_high 23100? Wait derived doesn't have base_low/base_high in the JSON provided in the prompt? The prompt says "程序已在本节注入「派生指標 + 反轉線索 + 五條路徑證據骨架」表（derived.*）". In the JSON, derived has box, ladder, etc. But base_low/base_high are mentioned in the output format requirement: "base_low=22850; base_high=23100". I need to estimate or use the prediction_review? The prediction_review shows previous predictions. The derived JSON in the prompt doesn't explicitly have base_low/base_high. However, the output format example shows them. I will calculate based on implied gap and avg range. Implied gap -146. Avg range 263. So expected range maybe 23526 -146 +/- 130? 23380 +/- 130 -> 23250 to 23510. But the example output in the prompt instructions shows base_low=22850; base_high=23100. I should probably derive from the data. Let's look at derived.box.box_low 23394, box_high 23658. That's the opening box. Full day range base_low/base_high might be wider. The prompt says: "base_low/base_high 是預計全日區間... 近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點". Avg range 5d 263. VIX fut up 2%. So maybe +/- 270. Center around open ~23380. So 23110 to 23650. I'll use 23100 and 23650 approx. But the example in the instruction says 22850/23100. I'll stick to my calculation: base_low 23100, base_high 23650. Wait, the instruction says "最後必須單獨一行輸出結構化預測... base_low=22850; base_high=23100". That's an example. I must output my own.

Key_signal: Must be from allowed list: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since pre-open, night_futures/basis not allowed. I'll use nq_futures (NQ -0.55%) and a50_futures (+0.28%) and southbound (inflow). The key_signal field takes one string. I'll pick "nq_futures" as primary driver for gap.

Now I will write the report module by module.

**Module 1: Overnight US Analysis**
- Conclusion: US indices mixed at regular close (DJI -0.38%, SPX +0.36%, NQ +0.83%). Tech led (XLK +1.31%), Materials/Cons Staples lagged. Megacaps mostly up regular but **all down in after-hours (live snapshot at 19:31 ET)**. Futures (ES -0.27%, NQ -0.55%) point lower. VIX fut +2.06%. A50 +0.28% resilient. Transmission: Negative for HK open, but A50 offset partially.

**Module 2: Macro/Assets**
- Yields: 10Y 4.95%, 3M 4.03%, spread +92.7bp (steep, not inverted). 2Y missing.
- DXY 101.89 (+0.14%). WTI 96.45 (+0.38%). Gold 3938.62 (-0.05%).
- VIX 20.83 (spot, as of Nov 3), VIX Fut 20.31 (+2.06%). Risk off tilt.

**Module 3: ADR Prem/Disc**
- Tencent (OTC): -0.13% disc, no AH.
- Alibaba: Reg -1.13% -> AH -0.91% (improved).
- Meituan (OTC): -0.59% disc, no AH.
- JD: Reg -1.61% -> AH -0.92% (improved).
- Baidu: Reg +1.06% prem -> AH +1.03% (narrowed).
- NetEase: Reg -0.23% -> AH -0.62% (widened).
- Common 4 avg: Reg -0.48% vs AH -0.35%, delta +0.12pp (flat per derived). Overall slightly negative but AH improvement for heavy weights BABA/JD.

**Module 4: Night Futures**
- HSI Fut 23379.69 (-0.51%) vs Cash 23525.97. Basis -146.28 (discount). OI missing. Implies gap down ~146 pts at open.

**Module 5: Southbound**
- Nov 3: +234.2B RMB (Shenzhen +85.1, Shanghai +149.1). Sharp reversal from 9-day outflow streak. 1-day inflow streak. Unit: 100M RMB.

**Module 6: Sector Outlook**
- Tech: ADR AH improvement for BABA/JD supportive, but US tech AH weak. NetEase AH widened. Tencent no AH. Mixed.
- Financials: Ping An strong +2.68%. Banks weak. HSBC flat.
- Consumption: Anta +3.65% strong.
- Energy: CNOOC -1.96% weak.
- Property: Not in top list but generally weak.

**Module 7: HK Today Focus**
- Asia: Nikkei -1.02% (intraday), Kospi +1.64% (intraday), Taiwan -0.65% (closed Nov 2). A-shares: SH -0.82%, SZ -1.21%, ChiNext -2.73% (intraday). Risk-off in China/Japan, Korea strong.
- Focus: HK likely lower open tracking NQ futures. Southbound inflow supportive for intraday bounce. Watch 23394 (box low) and 23253 (MA5).

**Module 8: CCASS Diff**
- Status ok. Key moves:
  - 00700: CSDC A00003 -549k (-0.09%), GS +6.29M.
  - 09988: CSDC A00003 -4.92M (-0.51%), A00004 -1.78M (-0.18%). UBS +6.38M.
  - 03690: CSDC A00003 -3.11M (-0.67%), A00004 -0.85M (-0.12%). Citi +46.8M (large).
  - 00005: CSDC A00003 +1.54M (+0.11%), A00004 +0.52M (+0.53%). Citi -17.6M.
  - 00939: CSDC A00003 +9.41M, A00004 -10.5M. UBS +25.2M, Citi +26.7M.
  - 01398: CSDC A00003 +1.09M. HSBC +39.7M, UBS +21.0M.
  - 00941: CSDC A00003 +5.14M, A00004 +2.25M.
  - 02318: CSDC A00003 +3.37M, A00004 +3.74M. HSBC +12.2M, Citi -17.5M.
- Net: CSDC (Southbound) mixed: Tencent, Alibaba, Meituan reduced; HSBC, Ping An, China Mobile, ICBC increased.

**Module 9: CBBC Street**
- Date Nov 2. Bull 45.2% vs Bear 54.8% (Bear heavy).
- Bull heavy 22400-22499 (1076 pts below). Bear heavy 23800-23899 (323 pts above).
- 6-day trend: Bull +13.8%, Bear +17.8% (both rising).
- Total OI sum bands: Bull 5973 > Bear 4699.9 (but ratio uses different calc).
- Risk: Bear heavy at 23850 is resistance. Bull heavy far below support.

**Module 10: Key Levels**
- Resistances: 23549 (5d high, 23pts), 23658 (Box high, 132pts), 23850 (Bear heavy, 323pts).
- Supports: 23394 (Box low, -132pts), 23253 (MA5, -272pts), 23220 (MA10, -306pts), 22928 (5d low, -598pts).

**Module 11: Prediction Summary**
- Date: 2026-11-04.
- Gap range: -150 to -50 (Night futures -146, NQ -0.55%).
- Path probs:
  - High open high walk: 5%
  - High open low walk: 10%
  - Low open high walk: 30%
  - Low open low walk: 35%
  - Range bound: 20%
- Reversal_prob = 0.40 (10+30). Osc_prob = 0.20.
- Base low: 23100, Base high: 23650 (Open ~23380 +/- 270).
- Prob (intraday baseline low open low walk?): The `prob` field is "基准情景那条路径的概率，必须等于 path_probs[intraday]". Baseline intraday is low open low walk (35%)? Or low open high walk? Usually baseline is trend continuation. Low open low walk 35%. So prob=0.35.
- Key_signal: nq_futures.

Let's write the report.
```

</details>
