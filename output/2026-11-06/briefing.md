# 每日港股盤前簡報（2026-11-06）

> 數據時點：港股 2026-11-05 收盤 ｜ 美股收市 Nov 5 04:34PM EST ｜ 採集 2026-11-06 00:31 UTC
> 採集時窗：盤前窗（2026-11-06 08:31（北京/港時間））｜ 美股盤後口徑：live ｜ 本期預測對應交易日：2026-11-06
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 標準盤前窗：預測對應今日開盤（注意：2026-11-05 的盤後時段仍在進行（ET 16:00–20:00），數值為進行中快照，非最終收市價；美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照）

**數據可用性提示：**

- 時窗/口徑：美股盤后可能仍在進行：本輪 AH 數值為進行中快照
- 時窗/口徑：美股時窗：美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照

---


> ⚠️ 本期校驗未完全通過：數據異常：美股盤后可能仍在進行：本輪 AH 數值為進行中快照；數據異常：美股時窗：美股盤後時段進行中（19:31 ET）：盤後數值為進行中快照
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 51,523.06 | -1,833.06 | -3.44% | 指數無盤後報價 | — | Nov 5 04:35PM EST |
| 標普500 | 7,353.73 | -334.89 | -4.36% | 指數無盤後報價 | — | Nov 5 04:34PM EST |
| 納斯達克 | 24,315.00 | -1,421.52 | -5.52% | 指數無盤後報價 | — | Nov 05 05:16PM EST |
| NVDA | 181.60 | -18.53 | -9.26% | 184.20 | +1.43% | Nov 05 07:29PM EST |
| AAPL | 344.17 | -5.34 | -1.53% | 343.55 | -0.18% | Nov 05 07:29PM EST |
| MSFT | 535.93 | -19.87 | -3.58% | 530.68 | -0.98% | Nov 05 07:29PM EST |
| GOOGL | 282.57 | -6.36 | -2.20% | 282.60 | +0.01% | Nov 05 07:29PM EST |
| AMZN | 260.21 | -5.82 | -2.19% | 257.74 | -0.95% | Nov 05 07:29PM EST |
| META | 605.08 | -24.92 | -3.96% | 604.81 | -0.05% | Nov 05 07:29PM EST |
| TSLA | 343.69 | -41.50 | -10.77% | 345.65 | +0.57% | Nov 05 07:29PM EST |
| 板塊:科技 | 162.38 | -14.12 | -8.00% | 163.98 | +0.99% | Nov 05 07:29PM EST |
| 板塊:金融 | 57.50 | -1.70 | -2.87% | 57.51 | +0.02% | Nov 05 07:18PM EST |
| 板塊:能源 | 61.63 | -1.89 | -2.98% | 61.89 | +0.42% | Nov 05 07:28PM EST |
| 板塊:可選消費 | 117.64 | -4.69 | -3.83% | 117.43 | -0.18% | Nov 05 07:27PM EST |
| 板塊:工業 | 162.47 | -6.99 | -4.12% | 162.60 | +0.08% | Nov 05 07:25PM EST |
| 板塊:必需消費 | 91.25 | -0.69 | -0.75% | 90.81 | -0.48% | Nov 05 07:28PM EST |
| 板塊:公用事業 | 43.30 | -0.31 | -0.71% | 43.35 | +0.12% | Nov 05 07:19PM EST |
| 板塊:醫療保健 | 184.91 | -4.75 | -2.50% | 184.05 | -0.47% | Nov 05 07:28PM EST |
| 板塊:材料 | 52.33 | -1.57 | -2.91% | 52.20 | -0.25% | Nov 05 07:27PM EST |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,385.77 | 2.77 | +0.04% | 不適用（本身就是連續價） | — | 2026-11-06 08:30:00（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 26,864.97 | 112.97 | +0.42% | 不適用（本身就是連續價） | — | 2026-11-06 08:30:00（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 51,477.22 | -137.78 | -0.27% | 不適用（本身就是連續價） | — | 2026-11-06 08:30:00（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 24.23 | -0.31 | -1.27% | 不適用（本身就是連續價） | — | 2026-11-06 08:29:57（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,792.12 | -241.88 | -1.86% | 不適用（本身就是連續價） | — | 2026-11-06 05:14:59（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> AH 列時間戳分布：after_hours=25；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：美股常規盤大幅下挫，科技權重股領跌；盤後（截至 19:31 ET 進行中快照）科技、能源、工業略有回稳，但納指期貨（+0.42%）與 A50 期貨（-1.86%）分歧明顯，傳導港股偏向低開。**

- 三大指數常規盤收盤：道瓊斯 -3.44%、標普500 -4.36%、納斯達克 -5.52%，均創近期大幅回調。
- 板塊面：科技（XLK -8.0%）、可選消費（XLY -3.83%）、工業（XLI -4.12%）跌幅居前；公用事業（XLU -0.71%）、必需消費（XLP -0.75%）相對抗跌。
- 權重股常規盤：輝達 -9.26%、特斯拉 -10.77%、微軟 -3.58%、Meta -3.96% 領跌；蘋果 -1.53% 相對強。
- **盤後（ 含 after_hours 25 檔，ah_status=live，截至 19:31 ET 進行中快照）**：科技 ETF XLK +0.99%、輝達 +1.43%、特斯拉 +0.57% 反彈；微軟 -0.98%、亞馬遜 -0.95% 續跌；金融、能源、工業微漲；必需消費、醫療微跌。方向混雜，科技回稳佔優。
- 期指（08:30 ET）：ES +0.04%、NQ +0.42%、YM -0.27%、VIX 期貨 -1.27%、A50 -1.86%。納指期貨修復與 A50 大跌背離，後者更貼近港股開盤指向。
- **傳導判斷**：美股常規盤重挫確立風險釋放基調，盤後科技反彈力度有限且 A50 期貨顯著走弱，綜合指向港股今日**低開**，隱含跳空約 -300 點。

## 2. 宏觀與資產
**結論：長端利率維持高位，利差正斜率未倒掛；美元指數橫盤，原油微漲，黃金持穩；VIX 現貨數據異常，以期貨 -1.27% 判讀風險情緒緩和。**

- 美債收益率（日期 2026-11-06）：10Y 4.837%、5Y 4.608%、3M 3.987%。10Y−3M = +85bp，**正斜率，無倒掛**；2Y 缺失 2s10s 無法判斷。
- 美元指數 DXY 101.57（as_of 2026-11-05），+0.06% 基本持平。
- WTI 原油 91.03（+0.56%）；COMEX 黃金 4111.83（-0.04%）。
- VIX 現貨 28.18（，單日 +69.66% 異常，**僅供參考**）；VIX 期貨 24.23（-1.27%），口徑為期貨，顯示恐慌情緒略微回落。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR常規收盤(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 54.26 | 1:1 | 425.32 | -1.18% | 54.19 | 424.78 | -1.31% | 430.40（tencent_daily_k[2026-11-05]） |
| 阿里巴巴-W | 108.07 | 1:8 | 105.89 | -2.94% | 107.80 | 105.62 | -3.19% | 109.10（tencent_daily_k[2026-11-05]） |
| 美團-W | 20.35 | 1:2 | 79.76 | -0.68% | 20.36 | 79.80 | -0.63% | 80.30（tencent_daily_k[2026-11-05]） |
| 京東集團-SW | 28.64 | 1:2 | 112.25 | -1.45% | 28.44 | 111.46 | -2.14% | 113.90（tencent_daily_k[2026-11-05]） |
| 百度集團-SW | 79.48 | 1:8 | 77.88 | -3.44% | 79.45 | 77.85 | -3.48% | 80.65（tencent_daily_k[2026-11-05]） |
| 網易-S | 126.56 | 1:5 | 198.41 | -0.60% | 125.28 | 196.40 | -1.60% | 199.60（tencent_daily_k[2026-11-05]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8385（08:29:55，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**結論：六檔同口徑 ADR 延展時段折價均值 -2.06%（adr_discount_ah_mean），較常規盤 -1.72%（adr_discount_mean）擴大 0.34pp（adr_common_delta），顯示離岸定價進一步轉弱；騰訊、阿里、京東、百度、網易折價擴大，僅美團微幅收窄。**

- 逐隻對比（常規盤 vs 盤後）：
- 騰訊：常規 -1.18% → 盤後 -1.31%（discount_pct_ah），擴大 0.13pp。
- 阿里：常規 -2.94% → 盤後 -3.19%，擴大 0.25pp。
- 美團：常規 -0.68% → 盤後 -0.63%，收窄 0.05pp（OTC 無正式盤後，數據僅供參考）。
- 京東：常規 -1.45% → 盤後 -2.14%，擴大 0.69pp。
- 百度：常規 -3.44% → 盤後 -3.48%，擴大 0.04pp。
- 網易：常規 -0.60% → 盤後 -1.60%，擴大 1.00pp。
- 拼多多：無港股對標，不計入折溢價均值。
- KWEB 盤後 -0.20%、FXI 盤後 -0.12%，均偏弱。
- **整體判斷**：ADR 延展時段折價普遍擴大，與夜期貼水、A50 下跌共振，強化港股低開預期。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 24,492.52（-387.48 / -1.56%） |
| 期貨數據時點 | 2026-11-06 02:58:09 |
| 恒指現貨收盤 | 24,796.98（+3.67%，as_of 2026-11-05） |
| 期現基差 | -304.46 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**結論：恒指期貨夜盤 24,492.52，較現貨收盤 24,796.98貼水 304.46 點，隱含低開約 300 點；OI 暫缺。**

- 期貨最新時間 2026-11-06 02:58，現貨基準 2026-11-05 收盤。基差 -304.46 點屬較大貼水，反映離岸風險溢價顯著。
- **開盤指向**：夜期貼水幅度對應 -304.5 點，預期今日開盤將在 24,500 關口下方嘗試。

## 5. 南向資金

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |
|---|---|---|---|---|
| 2026-10-23 | -25.99 | 9.29 | -16.70 | +0.69% |
| 2026-10-26 | -7.32 | -13.44 | -20.75 | +0.51% |
| 2026-10-27 | -9.00 | -3.38 | -12.38 | -0.73% |
| 2026-10-28 | 0.56 | -8.60 | -8.04 | +0.23% |
| 2026-10-29 | 7.82 | -41.40 | -33.59 | -0.59% |
| 2026-10-30 | -22.61 | -12.98 | -35.60 | +1.46% |
| 2026-11-02 | -28.37 | -16.32 | -44.69 | +0.42% |
| 2026-11-03 | 149.14 | 85.06 | 234.20 | +0.57% |
| 2026-11-04 | -31.63 | -1.15 | -32.77 | +1.67% |
| 2026-11-05 | -133.39 | -79.87 | -213.26 | +3.67% |

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）（幣種未逐一核實，見 README 已知限制）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY；本表與下方南向圖**同一窗口**（近 10 個交易日）。
<!-- PROGRAM-BLOCK-END -->

**結論：單日淨流出 213.26 億元，連續 2 日流出（方向流出），規模顯著擴大，顯示內資避險情緒升溫。**

- 11-05：滬股通 -133.39 億、深股通 -79.87 億，合計 -213.26 億（ / sz2hk / total），成交 1,411.91 億。
- 近 5 日累計 -92.12 億 11-03 單日大幅流入 +234.2 億後連續轉為流出。
- **風險提示**：南向連續流出且規模放大，對港股權重股構成邊際壓制，若今日延續流出將強化低開低走路徑。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 小米集團-W(01810) | 31.300 | +8.83% | 151.4 | 490,522,111 |
| 阿里巴巴-W(09988) | 109.100 | +8.45% | 171.9 | 159,805,732 |
| 騰訊控股(00700) | 430.400 | +7.17% | 241.7 | 56,903,938 |
| 京東集團-SW(09618) | 113.900 | +6.95% | 16.7 | 14,784,649 |
| 美團-W(03690) | 80.300 | +6.78% | 72.7 | 90,039,092 |
| 百度集團-SW(09888) | 80.650 | +5.36% | 14.5 | 18,110,226 |
| 快手-W(01024) | 29.400 | +5.00% | 18.2 | 62,296,745 |
| 滙豐控股(00005) | 141.100 | +4.04% | 30.4 | 21,507,947 |
| 創科實業(00669) | 142.700 | +3.41% | 18.3 | 12,710,469 |
| 中國平安(02318) | 53.450 | +2.89% | 35.5 | 66,936,892 |
| 香港交易所(00388) | 394.600 | +2.76% | 38.3 | 9,707,131 |
| 中國銀行(03988) | 6.090 | +2.52% | 18.1 | 298,597,530 |
| 友邦保險(01299) | 78.850 | +2.47% | 26.7 | 33,842,206 |
| 安踏體育(02020) | 79.250 | +2.26% | 7.6 | 9,565,986 |
| 建設銀行(00939) | 10.480 | +2.24% | 39.5 | 379,793,156 |
| 工商銀行(01398) | 7.935 | +1.47% | 24.4 | 310,723,005 |
| 中國移動(00941) | 81.300 | +0.99% | 22.5 | 27,825,829 |
| 中國海洋石油(00883) | 23.280 | -2.10% | 34.9 | 151,862,021 |

> 恒指整市成交額：2026-11-05 為 3,567 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**結論：科網板塊昨日大漲（騰訊 +7.2%、阿里 +8.4%、美團 +6.8%、小米 +8.8%）但面臨 ADR 折價擴大、夜期貼水、南向流出三重壓制，今日預期低開整固；金融板塊昨日領漲（滙控 +4.0%、三大行 +1.5~2.5%），但美股金融盤後平盤、南向無明顯增倉，今日或跟隨大市回調；能源（中海油 -2.1%）受原油微漲支撐但美股能源盤後僅 +0.42%，彈性有限；內房、消費缺乏明確催化，隨指數震盪。**

- 科網：關注 24,592 箱體下沿支撐，若失守向 MA5 23,786延伸。
- 金融：滙控、建行、工行、中行昨日成交額佔比高（ 30~39 億），若南向持續流出將承壓。
- 能源：WTI 91 美元區間震盪，中海油關注 23.0 關口。

## 7. 港股今日焦點
**結論：亞太市場普遍大幅下挫（日經 -6.07%、韓國 -8.55%，均為今日盤中未收盤數據），A 股三大指數逆勢微漲（上證 +0.1%、深證 +1.19%、創業板 +0.87%，盤中），港股今日將在「離岸弱、在岸強」夾擊中低開尋找平衡。**

- 亞太指數（session_state=盤中未收盤）：
- 日經 225：57,373.23，-6.07%（as_of 2026-11-06 00:29 UTC，**今日盤中**）。
- 韓國 KOSPI：4,923.47，-8.55%（as_of 2026-11-06 00:03 UTC，**今日盤中**）。
- 台灣加權：42,948.91，-0.83%（as_of 2026-11-04，**已收盤**）。
- A 股（盤中）：上證 3,689.91（+0.1%）、深證 11,471.09（+1.19%）、創業板 2,566.80（+0.87%），顯示內地資金風險偏好優於離岸。
- **焦點推演（推測）**：
1. 恒指開盤缺口能否在 24,500 企穩，決定短線技術面是否轉弱。
2. 南向資金實時流向：若繼續大幅流出，權重股將難有反彈持續性。
3. 牛熊證熊方重貨帶 25,000-25,099距現貨僅 253 點，任何反彈將面臨殺熊壓力。
4. 夜期貼水 304 點是否在開盤後被回補（高開低走風險）或確認（低開低走）。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 參與者（ID） | 持股(股) | 增減(股) | 增減% | 佔比 |
|---|---|---|---|---|---|
| 00700 騰訊控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,922,918,794 | +6,528,891 | +0.22% | 32.14% |
| 00700 騰訊控股 | MORGAN STANLEY HONG KONG SECURITIES LTD（B01274）｜摩根士丹利 | 321,962,732 | +6,180,383 | +1.96% | 3.54% |
| 00700 騰訊控股 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 318,685,705 | -3,415,292 | -1.06% | 3.50% |
| 00700 騰訊控股 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 601,677,101 | +1,864,160 | +0.31% | 6.61% |
| 09988 阿里巴巴-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 6,540,815,410 | +22,097,548 | +0.34% | 32.86% |
| 09988 阿里巴巴-W | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 591,098,002 | +3,476,934 | +0.59% | 2.97% |
| 09988 阿里巴巴-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 968,528,741 | -3,101,500 | -0.32% | 4.86% |
| 09988 阿里巴巴-W | BNP PARIBAS（C00093） | 189,518,376 | -3,043,072 | -1.58% | 0.95% |
| 03690 美團-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,038,293,256 | +7,262,517 | +0.36% | 33.00% |
| 03690 美團-W | CITIBANK N.A.（C00010）｜花旗（代客通道） | 531,456,158 | +3,753,029 | +0.71% | 8.60% |
| 03690 美團-W | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 127,418,745 | -1,659,414 | -1.29% | 2.06% |
| 03690 美團-W | BANK OF CHINA (HONG KONG) LTD（C00033） | 116,828,578 | +1,000,314 | +0.86% | 1.89% |
| 00005 滙豐控股 | BNP PARIBAS（C00093） | 119,560,785 | +23,424,292 | +24.37% | 0.69% |
| 00005 滙豐控股 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 353,454,245 | -21,327,521 | -5.69% | 2.06% |
| 00005 滙豐控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 1,657,817,727 | +7,702,108 | +0.47% | 9.67% |
| 00005 滙豐控股 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 203,918,126 | -2,862,858 | -1.38% | 1.19% |
| 00939 建設銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 34,179,300,696 | +120,754,504 | +0.35% | 14.21% |
| 00939 建設銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 31,123,758,013 | +14,102,149 | +0.04% | 12.94% |
| 00939 建設銀行 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 8,204,371,050 | -8,984,738 | -0.11% | 3.41% |
| 00939 建設銀行 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 2,718,380,113 | -7,651,192 | -0.28% | 1.13% |
| 01398 工商銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 24,756,267,757 | +74,253,478 | +0.30% | 28.52% |
| 01398 工商銀行 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 6,239,218,761 | -39,394,954 | -0.63% | 7.18% |
| 01398 工商銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 29,086,169,577 | +13,060,000 | +0.04% | 33.51% |
| 01398 工商銀行 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 1,770,385,692 | -7,628,600 | -0.43% | 2.03% |
| 00941 中國移動 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 765,167,410 | +7,530,536 | +0.99% | 3.52% |
| 00941 中國移動 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 222,488,325 | +1,680,500 | +0.76% | 1.02% |
| 00941 中國移動 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 181,976,640 | -1,557,629 | -0.85% | 0.83% |
| 00941 中國移動 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 124,614,169 | -803,039 | -0.64% | 0.57% |
| 02318 中國平安 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 632,278,243 | +8,012,450 | +1.28% | 8.48% |
| 02318 中國平安 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,994,812,121 | -7,416,663 | -0.25% | 40.21% |
| 02318 中國平安 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 284,665,878 | +3,120,086 | +1.11% | 3.82% |
| 02318 中國平安 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 733,401,492 | +2,328,500 | +0.32% | 9.84% |

> 差分區間：2026-11-04 → 2026-11-05；此表由程式按兩日快照差分產生，是模塊 8 的信號來源。
> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。正文引用增减持时必须带 ID，避免与同名行混淆。
<!-- PROGRAM-BLOCK-END -->

**結論：本期差分顯示外資託管行（滙豐、花旗、瑞銀）增減倉互現，中國結算（港股通）變動極微，無明確方向性信號。**

- 騰訊（00700）：滙豐 +652.9 萬股（+0.22%）、摩根士丹利 +618.0 萬（+1.96%）、瑞銀 -341.5 萬（-1.06%）；中國結算 A00003/A00004 未現增減（ 無該 ID 記錄）。
- 阿里（09988）：滙豐 +2,209.8 萬（+0.34%）、瑞銀 +347.7 萬（+0.59%）、中國結算 A00004 -310.2 萬（-0.32%）、法巴 -304.3 萬（-1.58%）、高盛 -294.9 萬（-2.10%）。
- 美團（03690）：滙豐 +726.3 萬（+0.36%）、花旗 +375.3 萬（+0.71%）、中國結算 A00004 +41.2 萬（+0.06%）、A00003 -27.6 萬（-0.06%）。
- 滙控（00005）：法巴 +2,342.4 萬（+24.37%）、花旗 -2,132.8 萬（-5.69%）、滙豐 +770.2 萬（+0.47%）、中國結算 A00004 +19.6 萬（+0.21%）。
- 建行（00939）：滙豐 +1.21 億（+0.36%）、中國結算 A00003 +1,410.2 萬（+0.045%）、A00004 -596.7 萬（-0.118%）。
- 工行（01398）：滙豐 +7,425.3 萬（+0.30%）、中國結算 A00003 +1,306.0 萬（+0.045%）、瑞銀 +760.0 萬（+0.81%）。
- 平保（02318）：花旗 +801.2 萬（+1.28%）、中國結算 A00004 +312.0 萬（+1.11%）、A00003 +232.9 萬（+0.32%）、滙豐 -741.7 萬（-0.25%）。
- **綜合**：中國結算（A00003/A00004）多檔股票增減倉抵消，淨變化極小，說明港股通近兩日流出未顯著改變托管結構；外資主動管理賬戶分歧較大，不構成一致性信號。

## 9. 牛熊證街貨分布分析
**結論：熊證佔比 54.7%佔優，熊方重貨帶 25,000-25,099（1,109.2 張）距現貨 24,797 僅 253 點，構成近期上行阻力；牛方重貨帶 22,800-22,899（876.6 張）距現貨 1,947 點，短期支撐力度一般。六日趨勢：牛證街貨大致持平（+0.7%），熊證整體減少（-3.1%，中間有反彈）。**

- 街貨比例：牛 45.3% : 熊 54.7%（數據日期 2026-11-05 收市後）。
- 重貨帶位置：牛證下方 22,800-22,899（回落至此可殺牛）；熊證上方 25,000-25,099（上破可殺熊）。
- 六日序列（舊→新）：牛證 7,469→7,709→8,007→8,233→8,656→7,523；熊證 9,378→10,148→9,710→9,965→8,807→9,091。最新一日牛證顯著減少（-1,133），熊證微增（+284）。
- 總街貨（bands 求和口徑）：牛 4,199.5 vs 熊 4,881.2（ / bear_total_oi），熊方佔優。
- **風險位**：上行 25,000 熊證密集區；下行關注 24,592 箱體下沿失守後向 23,786 MA5 尋找支撐，牛證重貨帶過遠不構成有效短線防線。

## 10. 關鍵支持/阻力位
**結論：以 為準，阻力依次為 24,872（近 5 日高）、25,002（開盤箱體上沿）、25,050（熊證重貨帶）；支持依次為 24,592（開盤箱體下沿）、23,786（MA5）、23,433（MA10）、22,948（近 5 日低）。**

- 阻力：
1. 24,871.92（近 5 日最高，+74.9 點，+0.30%）
2. 25,002.00（開盤箱體上沿，+205.0 點，+0.83%）
3. 25,049.50（熊證重貨帶 25,000-25,099 中位，+252.5 點，+1.02%）
- 支持：
1. 24,592.00（開盤箱體下沿，-205.0 點，-0.83%）
2. 23,786.04（MA5，-1,010.9 點，-4.08%）
3. 23,433.02（MA10，-1,364.0 點，-5.50%）
4. 22,947.96（近 5 日最低，-1,849.0 點，-7.46%）
- 現貨參考：24,796.98。

## 11. 開盤預測總結

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | -4.78 |
| 七巨頭盤後漲跌幅均值 % | -0.02 |
| ADR 正式盤折溢價均值 % | -1.72 |
| ADR 盤後折溢價均值 %（覆蓋 6/有盤後之 ADR） | -2.06 |
| 　同口径比較（6 只同時有兩段報價）：常規盤 vs 盤後 | -1.72% vs -2.06%（-0.34pp） |
| KWEB 盤後 % | -0.20 |
| FXI 盤後 % | -0.12 |
| 標普期貨 % | +0.04 |
| 納指期貨 % | +0.42 |
| A50 期貨 % | -1.86 |
| VIX 期貨 % | -1.27 |
| 恒指参考收盤（上一交易日） | 24,796.98 |
| 隱含跳空指向（夜期−參考收盤，點） | -304.5 |
| 指向口徑 | 夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向 |
| 夜期基差（點） | -304.5 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.87 |
| 上一交易日自身路徑（2026-11-05） | 高開高走 |
| 　其開盤跳空 / 收盤較開盤（點） | +397 / +480 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +1948 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | +252 |
| 牛證六日街貨趨勢 | 大致持平 |
| 熊證六日街貨趨勢 | 整體減少（中間有反彈，-3.1%） |
| 美債 10Y−3M（bp） | +85.0 |
| 美債 5Y−10Y（bp） | -22.9 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +85.0bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 阻力階梯（由近到遠） | 24,872（近5日最高，+75 點）、25,002（開盤箱体上沿，+205 點）、25,050（熊證重貨帶(25000-25099)，+252 點） |
| 支持階梯（由近到遠） | 24,592（開盤箱体下沿，-205 點）、23,786（MA5，-1011 點）、23,433（MA10，-1364 點）、22,948（近5日最低，-1849 點） |
| 南向 5 日合計（億） | -92.12 |
| 南向連續天數/方向 | 2 日流出 |
| 恒指 5 日漲跌幅 % | +8.01 |
| 現價 vs MA5 % | +4.25 |
| 近5日平均振幅（點） | 410 |
| 昨日振幅（點）/ 較均值 % | 590 / +43.9 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 3,567 / 2,498 |
| 量能比（昨日/近5日均） | 1.43 |
| 隱含跳空 ÷ 近5日平均振幅 | 0.74 |
| 開盤方向票（多/空，差值） | 2/4，差 2 |
| 反轉共振計分（0-4） | 2 |
| 震盪共振計分（0-4） | 0 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 24,592–25,002 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏空（正式票 3 票 = {'偏空': 3}，最大同向 3 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏多（反指：做多/避低开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=units_chg_pct；多方均值 0.0 vs 空方均值 1.256（1 只多 / 2 只空）；计入正式票 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 45.3% vs 熊 54.7% → 散户偏空（附 bands 求和口径：牛 4,199.5 vs 熊 4,881.2；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 -213.26 億、連續 2 日流出 → 散户方向偏空（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF **份額變化**：多方工具 +0.00% vs 空方工具 +1.26%（1 多 / 2 空）→ 散户偏空（正式票）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（6 只同時有常規盤與延展報價）：常規盤均值 -1.72% vs 延展均值 -2.06% → 同口径下延展較常規盤擴大 0.34pp；（全樣本 7 只的常規盤均值 -1.72% 口径不同，不可直接對比）
- 美股常規盤與盤後同向 → 开盘方向延续性较强
- 納指期貨 +0.42% 與 ADR 盤後均值折溢價 -2.06% 方向相反 → 大市与中概/科网权重背离，指数容易被权重股带偏
- 恒指上一交易日收在當日區間上沿（位置 0.87）但夜期貼水 -304 點 → 高開低走（獲利回吐）概率上升
- 上一交易日為「高開高走」单边（跳空 +397 點、收盤較開盤 +480 點）→ 趋势延续中，反轉需要新的催化
- 利率曲線：10Y-3M +85.0bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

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
| 高開高走 | 多頭開盤票 2：納指期貨 +0.42、標普期貨 +0.04 | 上行日內票 0：無支持證據 | __ |
| **高開低走（反轉）** | 多頭開盤票 2：納指期貨 +0.42、標普期貨 +0.04 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **低開高走（反轉）** | 空頭開盤票 5：夜期隱含跳空 -304.50、A50期貨 -1.86、ADR 盤後均值折溢價 -2.06、KWEB 盤後 -0.20、FXI 盤後 -0.12 | 上行日內票 0：無支持證據 | __ |
| 低開低走 | 空頭開盤票 5：夜期隱含跳空 -304.50、A50期貨 -1.86、ADR 盤後均值折溢價 -2.06、KWEB 盤後 -0.20、FXI 盤後 -0.12 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 410 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 0 vs 下行票 1） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 252 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 1948 點（距離較遠，**不計入走向票**） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 2/4；震盪共振計分 0/4（開盤票差 2、昨日振幅/近5日均值 43.9%、量能/近5日 1.43 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**預測對象：2026-11-06（周五）開盤。**

### 五條路徑概率與條件
| 路徑 | 概率 | 觸發條件 | 確認信號（開盤 30 分鐘） | 失效條件 |
|------|------|----------|--------------------------|----------|
| **低開低走（趨勢向下）** | **50%** | 夜期貼水維持、A50 期貨走弱、南向持續流出、ADR 延展折價擴大、跌破箱體下沿 24,592 | 開盤 < 24,500，首 30 分鐘成交額 > 近 5 日均量 1.2 倍，NQ 期貨轉負 | 開盤 > 24,600 且 NQ 期貨 > +0.8% |
| **低開高走（逢低吸納／反轉）** | **25%** | 開盤超跌（< 24,450）引發技術性回補、散戶反指（牛熊/南向/槓桿 ETF 三偏空）、NQ 期貨 +0.42% 傳導 | 開盤 > 24,450，快速收復 24,600，回落量能萎縮 | 開盤即破 24,400 且量能放大 |
| **區間震盪（箱體拉鋸）** | **15%** | 開盤落在 24,480-24,550 窄幅，多空力量均衡、隱含跳空小於近 5 日平均振幅 0.5 倍 | 開盤 30 分鐘振幅 < 100 點，成交額低於近 5 日均量 | 突破 24,600 或跌破 24,400 且持續 |
| **高開低走（利好出盡）** | **5%** | 夜期意外回升轉升水、美股盤後大幅反彈帶動高開、但上一交易日收盤位置 0.87 獲利盤沉重 | 高開 > 24,900 但首 15 分鐘回吐超過跳空幅度 50% | 維持升水且成交額放大 |
| **高開高走（趨勢延續）** | **5%** | 夜期轉升水、南向大幅流入、A50 期貨轉強、ADR 折價收窄 | 高開並持續放量上攻，站上 25,000 熊證帶 | 任何回落跌破開盤價 |

- **反轉概率**：30%（reversal_prob = 高開低走 5% + 低開高走 25% = 0.30）， 支持反轉風險上升。
- **震盪概率**：15%（osc_prob = 區間震盪 15% = 0.15），箱體條件較弱。
- **基準情景**：低開低走（取 intraday 基準路徑低開低走 50% + 低開高走 25% 之低開總傾向 ≈ 0.55）。
- **全日區間預估**：,350，,950（參考近 5 日平均振幅 410 點 × VIX 升波係數 ≈ ±300 點，不同於開盤箱體 24,592-25,002）。
- **關鍵驅動信號**：night_futures（恒指夜期貼水 -304 點為核心錨點）。

### 今日重點觀察清單
1. **恒指開盤價與 24,592 箱體下沿關係**——失守將打開向 MA5 23,786 下行空間。
2. **納指期貨（NQ）09:30-10:00 走勢**——若轉負將強化低開低走；若擴大升幅至 +1% 以上則增加低開高走機率。
3. **南向資金實時流向**——連續第 3 日大幅流出將鎖定權重股上行。
4. **25,000 熊證重貨帶壓力測試**——任何反彈觸及 25,000 將面臨殺熊阻力，觀察成交量配合度。
5. **A50 期貨日內修復力度**——若收復 13,000 關口將緩解離岸弱勢邏輯。

【預測】direction=低開; ~-250; intraday=低開低走; path_probs=高開高走:0.05,高開低走:0.05,低開高走:0.25,低開低走:0.50,區間震盪:0.15; ; ; ; ; ; key_signal=night_futures

---

## 附錄：開盤預測回填（程式自動統計，非模型推演）

**累計統計（n=4）**：方向命中率 75.0%（3/4）；路徑命中率 0.0%（0/4）；跳空區間命中率 50.0%（2/4）；全日區間命中率 50.0%（2/4）；跳空預測平均絕對誤差 53.7 點；實際出現反轉（高開低走/低開高走）的比例 25.0%；反轉概率 Brier 0.2019（判定正確 3/4）；實際出現區間震盪的比例 0.0%；震盪概率 Brier 0.0881（判定正確 4/4）

| 預測日 | 預測方向 | 預測跳空(點) | 實際跳空(點) | 預測路徑 | 實際路徑 | 路徑 | 反轉概率 | 實際反轉 | 反轉Brier | 震盪概率 | 實際震盪 | 震盪Brier |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | 高開 | -20~+80 | +7 | 區間震盪 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.30 | 否 | 0.090 |
| 2026-11-03 | 高開 | +100~+180 | +76 | 區間震盪 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.40 | 否 | 0.160 |
| 2026-11-04 | 低開 | -150~-50 | -74 | 低開低走 | 低開高走 | ✗ | 0.40 | 是 | 0.360 | 0.20 | 否 | 0.040 |
| 2026-11-05 | 高開 | +450~+550 | +397 | 高開低走 | 高開高走 | ✗ | 0.45 | 否 | 0.203 | 0.25 | 否 | 0.062 |

> 口徑：實際跳空 = 預測日恒指開盤 − 上一交易日收盤（點）。平開判定 |gap|≤30 點，區間震盪判定 |gap|≤120 點。路徑判定：先按跳空定「高開/低開/平開」，再按「收盤 vs 開盤」定「高走/低走」，兩者組合為四條路徑；|收盤−開盤|≤30 點記為區間震盪。反轉 = 高開低走 或 低開高走；Brier 為反轉概率的均方误差（0 完美，越小越好）。

## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **4 條**散户单边拥挤信号（另有 1 條待评估、0 條因方向分歧记为中性不下注）：**与散户反向**胜率 4/4 = 100.0%；顺散户方向胜率 0/4 = 0.0%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏空：反指命中 4/4（100.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | 2026-11-02 | 偏空（2 票同向） {'cbbc': '偏空', 'south': '偏空'} | 偏多（反指做多/回避杀跌） | 6290.7 | 5069.2 | 1.241 | -35.6 | +0.42 | ✓ |
| 2026-11-03 | 2026-11-03 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏空', 'li_etf': '中性'} | 偏多（反指做多/回避杀跌） | 5973.0 | 4699.9 | 1.271 | -44.69 | +0.57 | ✓ |
| 2026-11-04 | 2026-11-04 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏多', 'li_etf': '偏空'} | 偏多（反指做多/回避杀跌） | 5973.0 | 4699.9 | 1.271 | 234.2 | +1.67 | ✓ |
| 2026-11-05 | 2026-11-05 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏空', 'li_etf': '中性'} | 偏多（反指做多/回避杀跌） | 5879.6 | 4245.8 | 1.385 | -32.77 | +3.67 | ✓ |
| 2026-11-06 | 2026-11-06 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏空', 'li_etf': '偏空'}｜街貨數據日 2026-11-05 | 偏多（反指做多/回避杀跌） | 4199.5 | 4881.2 | 0.86 | -213.26 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "pre_open" (Hong Kong pre-market)
- `timing.target_date`: "2026-11-06" (prediction for today's open)
- `timing.us_phase`: "us_afterhours" (US after-hours in progress at 19:31 ET)
- `timing.ah_status`: "live" (US after-hours still ongoing, snapshot)
- `timing.is_pre_open`: true

**Key Data Points:**

1. **US Market (Overnight):**
   - Indices: DJI -3.44%, SPX -4.36%, IXIC -5.52% (regular close Nov 5)
   - Sectors: Tech (XLK) -8.0% regular, +0.99% after-hours; Financial (XLF) -2.87% regular, +0.02% AH; Energy (XLE) -2.98% regular, +0.42% AH; Cons Disc (XLY) -3.83% regular, -0.18% AH; Industrial (XLI) -4.12% regular, +0.08% AH; Cons Staples (XLP) -0.75% regular, -0.48% AH; Utilities (XLU) -0.71% regular, +0.12% AH; Healthcare (XLV) -2.5% regular, -0.47% AH; Materials (XLB) -2.91% regular, -0.25% AH.
   - Megacaps: NVDA -9.26% reg, +1.43% AH; AAPL -1.53% reg, -0.18% AH; MSFT -3.58% reg, -0.98% AH; GOOGL -2.2% reg, +0.01% AH; AMZN -2.19% reg, -0.95% AH; META -3.96% reg, -0.05% AH; TSLA -10.77% reg, +0.57% AH.
   - Futures (08:30 ET Nov 6): ES +0.04%, NQ +0.42%, YM -0.27%, VIX Fut -1.27%, A50 -1.86%.

2. **Macro/Assets:**
   - Yields: 10Y 4.837%, 5Y 4.608%, 3M 3.987%. 10Y-3M = +85bp (positive, not inverted). 2Y missing.
   - DXY: 101.57 (+0.06%) as of Nov 5.
   - WTI: 91.03 (+0.56%).
   - Gold: 4111.83 (-0.04%).
   - VIX: 28.18 (suspect, +69.66% single day). VIX Futures: 24.23 (-1.27%).

3. **ADR:**
   - Tencent (0700): Regular discount -1.18%, AH discount -1.31% (widened).
   - Alibaba (9988): Regular -2.94%, AH -3.19% (widened).
   - Meituan (3690): Regular -0.68%, AH -0.63% (narrowed slightly).
   - JD (9618): Regular -1.45%, AH -2.14% (widened).
   - Baidu (9888): Regular -3.44%, AH -3.48% (widened slightly).
   - NetEase (9999): Regular -0.60%, AH -1.60% (widened).
   - PDD: No HK ref, only ADR +2.19% reg, -0.91% AH.
   - Mean regular discount (6 stocks): -1.715%. Mean AH discount (6 stocks): -2.058%. Delta: -0.343pp (wider discount in AH).
   - KWEB AH: -0.20%. FXI AH: -0.12% (suspect).

4. **Futures (HK):**
   - HSI Futures (Nov 6 02:58): 24,492.52 (-1.56% vs prev 24,880).
   - HSI Cash (Nov 5 close): 24,796.98 (+3.67%).
   - Basis: -304.46 (futures discount to cash). Futures as of Nov 6 early morning, cash as of Nov 5 close.

5. **Southbound:**
   - Latest (Nov 5): Total net outflow -213.26bn RMB (SH -133.39, SZ -79.87). 2 consecutive days outflow (Nov 4: -32.77, Nov 5: -213.26).
   - History shows Nov 3 large inflow +234.2, then outflows.

6. **HK Stocks (Nov 5 close):**
   - Tencent +7.17%, Alibaba +8.45%, Meituan +6.78%, JD +6.95%, Baidu +5.36%, Xiaomi +8.83%, HSBC +4.05%, Banks up, CNOOC -2.10%.

7. **Global Asia (Nov 6 early morning):**
   - Nikkei 225: -6.07% (intraday, as of 00:29 UTC).
   - Kospi: -8.55% (intraday, as of 00:03 UTC).
   - Taiwan: -0.83% (closed Nov 4).
   - A-shares: SH +0.1%, SZ +1.19%, ChiNext +0.87% (intraday).

8. **CCASS Diff (Nov 4 -> Nov 5):**
   - 0700: HSBC +0.22%, MS +1.96%, UBS -1.06%, Citi +0.31%, StanChart -0.11%, BoCHK -0.30%. CSDC (A00003/A00004) not in moved list for 0700? Wait, 0700 moved list doesn't show CSDC. But 09988 shows A00004 -0.32%, A00003 not in moved? Actually 09988 moved shows A00004 -3.1M shares (-0.32%). 03690 shows A00004 +0.06%, A00003 -0.06%. 00005 shows A00004 +0.21%, A00003 not in moved. 00939 shows A00003 +0.045%, A00004 -0.118%. 01398 shows A00003 +0.045%, A00004 not in moved. 00941 shows A00003 +0.034%. 02318 shows A00004 +1.11%, A00003 +0.32%.
   - Overall: Mixed. CSDC (Southbound) shows small changes mostly.

9. **CBBC Street (Nov 5):**
   - Ratio: Bull 45.3% : Bear 54.7%.
   - Bull heavy band: 22800-22899 (876.6). Bear heavy band: 25000-25099 (1109.2).
   - Spot (HSI close): 24,796.98.
   - Dist to bull heavy: ~1947 pts below. Dist to bear heavy: ~252 pts above.
   - 6-day trend: Bull ~flat (+0.7%), Bear decreasing (-3.1%).
   - History (old->new): Bull: 7469, 7709, 8007, 8233, 8656, 7523. Bear: 9378, 10148, 9710, 9965, 8807, 9091.

10. **Technicals (HSI):**
    - Close 24,796.98. MA5 23,786. MA10 23,433.
    - 5-day change +8.01%. Recent high 24,871.92. Recent low 22,803.77.
    - Spot vs MA5 +4.25%.
    - Last day (Nov 5): High open high walk (gap +397, close-open +480). Close position in day range: 0.87 (near high).
    - 5-day avg range: 410 pts. Last range: 590 pts (expanded).
    - 5-day avg turnover: 2498 yi. Last turnover: 3567 yi (expanded 1.43x).
    - Box: 24,592 - 25,002 (ref close ± 0.5*avg_range).
    - Oscillation score: 0.

11. **Derived Signals:**
    - Open bias: US megacap close mean -4.78%, AH mean -0.02%. ES +0.04%, NQ +0.42%, A50 -1.86%. ADR discount mean reg -1.715%, AH -2.058%. Implied gap: -304.5 pts (night futures vs prev cash close).
    - Reversal risk score: 2. Clues: ADR discount widened (common 6 stocks), US reg & AH same direction (continuity), NQ +0.42% vs ADR AH discount -2.06% divergence, HSI close at 0.87 day range high but night futures discount -304 pts (high open low walk risk), prev day high open high walk, rates curve normal.
    - Retail proxies: All 3 votes bearish (CBBC, Southbound, LI ETF). Crowd bearish, contrarian bullish.
    - Ladder: Resistances: 24,871.92 (5d high, +75), 25,002 (box top, +205), 25,049.5 (bear heavy, +253). Supports: 24,592 (box bottom, -205), 23,786 (MA5, -1011), 23,433 (MA10, -1364), 22,948 (5d low, -1849).
    - Base low/high (full day range est): Not explicitly in derived but box is 24592-25002. Prediction review shows previous gap ranges.

**Prediction Construction (Module 11):**
- Target date: 2026-11-06.
- `derived.open_bias.implied_gap_pts`: -304.5 (night futures 24492 vs cash 24797). This suggests a **low open** (gap down ~300 pts).
- `derived.box`: oscillation_score 0. Box 24592-25002.
- `derived.reversal_risk_score`: 2 (elevated reversal risk).
- `derived.structure`: Bear heavy at 25000-25099 (close above), Bull heavy far below at 22800.
- `derived.flow`: Southbound 2 days outflow.
- `derived.retail_proxies`: Crowd bearish (contrarian bullish).
- `derived.technicals`: HSI near 5d high, extended above MA5.
- `derived.last_day_path`: High open high walk (trend continuation).
- `derived.last_day_close_position`: 0.87 (near high).

**Path Probabilities:**
- **Low Open Low Walk (Trend Down)**: Night futures discount -304, A50 -1.86%, ADR AH discount widened, Southbound outflow, US tech heavy selloff. But US futures slightly up (NQ +0.42%), VIX fut down. Contrarian signal (crowd bearish). HSI already up 8% 5 days.
- **Low Open High Walk (Reversal Up)**: Contrarian bullish, night futures discount may be overdone, US futures recovering, bear heavy above (25000) could cap but also attract short covering? Actually bear heavy above means resistance. Bull heavy far below (support).
- **High Open High Walk**: Unlikely given night futures -304 vs cash.
- **High Open Low Walk**: Unlikely given night futures discount.
- **Range Bound**: Oscillation score 0, range expanded, volume expanded. Not typical range bound.

Wait, `derived.open_bias.implied_gap_pts` is -304.5. `futures.futures.last` is 24492.52 (Nov 6 02:58). `futures.hsi_cash.last` is 24796.98 (Nov 5 close). So futures imply open ~24493, gap down ~304 pts. This is a **Low Open** scenario.

`derived.box.box_low` 24592, `box_high` 25002. Implied open 24493 is **below box bottom** (24592). So open below box.

`derived.reversal_risk_score` 2. Clues include "高開低走概率上升" but that was for high open. Here we have low open. The clue "恒指上一交易日收在當日區間上沿（位置 0.87）但夜期貼水 -304 點 → 高開低走（獲利回吐）概率上升" seems contradictory (night futures discount suggests low open, not high open). Actually "高開低走" requires high open. If night futures discount, it's low open. So the clue might be misphrased or refers to if it opens high (unlikely). The clue "納指期貨 +0.42% 與 ADR 盤後均值折溢價 -2.06% 方向相反" suggests divergence.

Let's assess 5 paths for **Low Open** (since implied gap -304):
1. **Low Open Low Walk (Trend Down)**: Continue selloff. Conditions: A50 weak, Southbound outflow, ADR discount wide, US futures fade, break box bottom 24592. Prob: High.
2. **Low Open High Walk (Reversal Up)**: Oversold bounce, contrarian, short covering at bear heavy 25000? But bear heavy is resistance. Bull heavy far away. NQ futures up. Prob: Medium.
3. **Range Bound (Low Open then chop)**: Open near 24493, trade 24400-24600. Oscillation score 0, volume high. Prob: Low.
4. **High Open paths**: Near zero prob given -304 futures discount.

Wait, `derived.open_bias.ext_window_mix` shows "after_hours": 25. `timing.ah_status` "live". US afterhours still going. But HK futures (A50, HSI night) are from early morning (02:58, 05:14). They reflect the US afterhours move partially. NQ futures now +0.42% (08:30). HSI futures last 24492 at 02:58. Might have recovered slightly? But we must use data as is.

`derived.open_bias.implied_gap_note`: "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向". Value -304.5.

So **Direction: 低開 (Low Open)**. Gap range: -350 ~ -250 (around -304).

**Intraday Path:**
- **低開低走 (Low Open Low Walk)**: Most probable. Trend down continuation. HSI at 5d high, overbought, night futures discount, A50 -1.86%, Southbound outflow, ADR AH discount widened. Reversal risk score 2 but clues mixed. Contrarian bullish but trend strong.
- **低開高走 (Low Open High Walk)**: Reversal. Needs NQ futures strength (+0.42%) to transmit, short covering, contrarian signal. But bear heavy at 25000 caps upside.
- **區間震盪**: Low open then sideways. Oscillation score 0, volume high, range expanded. Unlikely.

I'll assign:
- 低開低走: 50%
- 低開高走: 25%
- 區間震盪: 15%
- 高開低走: 5%
- 高開高走: 5%
Sum 100%.

Reversal_prob = 高開低走 + 低開高走 = 5% + 25% = 30% (0.30).
Osc_prob = 區間震盪 = 15% (0.15).

`derived.reversal_risk_score` is 2. `derived.oscillation_score` is 0.
My reversal_prob 0.30, osc_prob 0.15.

`path_probs` must match these.
`prob` = baseline scenario probability. Baseline is 低開低走 (50% = 0.50).
`key_signal`: Must be from allowed list. Since `timing.is_pre_open=true`, can use `night_futures`, `a50_futures`, `adr_ext`, `nq_futures`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`, `us_megacap`, `kweb`. I'll use `night_futures` (HSI futures discount) as primary.

`gap_range`: -350~-250 (approx -304).
`base_low`, `base_high`: Full day range estimate. `derived.box` is open box. `derived.ladder` supports/resistances. 5d avg range 410. VIX fut 24.23. Maybe base_low 24300, base_high 24900? Or use `derived.box` expanded? The instruction says `base_low/base_high` is **full day range**. `derived.box` is **open box**. I need to estimate full day range. 5d avg range 410 pts. Current spot 24797. Open ~24493. Range from open: 410 pts -> 24083 to 24903. Or from prev close: 24797 +/- 205 = 24592-25002 (box). But full day range usually wider. I'll set base_low 24300, base_high 24900 (approx 600 pts range). Or calculate: prev close 24797. 5d avg range 410. VIX elevated. Maybe +/- 300? 24497 - 25097. But open low. Let's say base_low 24300, base_high 24900.

Wait, `prediction_review` shows previous `base_low`/`base_high` around 22850/23100 for 23000 level. Now HSI 24797. 5d avg range 410. So base_low ~24400, base_high ~24800? But that's tight. Let's use 24350 - 24950 (600 pts).

Let's check `derived.technicals.recent_high` 24871, `recent_low` 22803. That's 2000 pts 5d range. Avg daily range 410.
I'll set `base_low=24350`, `base_high=24950`.

Now write the report.

**Module 1: Overnight US**
- Indices: DJI -3.44%, SPX -4.36%, NDX -5.52% (regular close).
- Sectors: Tech -8.0% (XLK), Cons Disc -3.83%, Industrial -4.12%, Financial -2.87%, Energy -2.98%. Defensive: Utilities -0.71%, Staples -0.75%, Healthcare -2.5%.
- Megacaps: NVDA -9.26%, TSLA -10.77%, MSFT -3.58%, META -3.96%, AAPL -1.53%, GOOGL -2.2%, AMZN -2.19%.
- After-hours (live, 19:31 ET): Tech XLK +0.99%, NVDA +1.43%, TSLA +0.57% recovering. Financials flat. Energy +0.42%. Staples -0.48%. Healthcare -0.47%. Most megacaps mixed/slightly lower (MSFT -0.98%, AMZN -0.95%).
- Futures (08:30 ET): ES +0.04%, NQ +0.42%, YM -0.27%, VIX Fut -1.27%, A50 -1.86%.
- Transmission: US regular session heavy selloff led by tech. After-hours stabilizing but mixed. NQ futures up +0.42% suggests some recovery impulse for Asia open, but A50 -1.86% signals China offshore weakness. VIX futures down -1.27% indicates fear receding slightly. Net: Negative bias for HK open, but low open may find support if NQ strength holds.

**Module 2: Macro**
- Yields: 10Y 4.837%, 5Y 4.608%, 3M 3.987%. 10Y-3M +85bp (steep, not inverted). 2Y missing.
- DXY 101.57 (+0.06%) flat.
- WTI 91.03 (+0.56%), Gold 4111.83 (-0.04%).
- VIX spot 28.18 (suspect, ignore). VIX Fut 24.23 (-1.27%) - use this. Risk appetite improving slightly.

**Module 3: ADR**
- 6 stocks with both sessions: Tencent (-1.18% -> -1.31%), Alibaba (-2.94% -> -3.19%), Meituan (-0.68% -> -0.63%), JD (-1.45% -> -2.14%), Baidu (-3.44% -> -3.48%), NetEase (-0.60% -> -1.60%).
- Mean regular discount -1.715%, AH discount -2.058%. Delta -0.343pp (wider discount in AH).
- Tencent & Meituan OTC, no formal AH but data shows AH quotes (sina_gb). Tencent AH discount widened, Meituan narrowed slightly.
- KWEB AH -0.20%, FXI AH -0.12% (suspect). Both slightly negative.
- Implication: ADR discount widening in AH suggests HK may open weaker relative to US close, consistent with HSI futures discount.

**Module 4: Night Futures**
- HSI Futures (Nov 6 02:58): 24,492.52 (-1.56% vs prev settle 24,880).
- HSI Cash (Nov 5 close): 24,796.98 (+3.67%).
- Basis: -304.46 (futures discount). OI unavailable.
- Direction: Futures imply gap down ~300 pts at open (24,493 vs 24,797). Significant discount.

**Module 5: Southbound**
- Nov 5: Net outflow -213.26bn RMB (SH -133.39, SZ -79.87). Turnover 1412bn.
- 2 consecutive days outflow (Nov 4: -32.77, Nov 5: -213.26). Nov 3 was large inflow +234.2.
- Trend: Sharp reversal to heavy selling. Negative for HK liquidity.

**Module 6: Sector Outlook**
- Tech/Internet: US tech -8%, ADR discount widening, A50 -1.86%. HK tech (Tencent, Alibaba, Meituan, Xiaomi) rallied +6-9% yesterday. Today: Low open likely, watch for stabilization at box bottom 24592 / bull heavy 22800 (far). Resistance at 24872 (5d high), 25000 (bear heavy).
- Financials: Banks up 1-4% yesterday. HSBC +4%. US financials -2.87% reg, flat AH. Southbound outflow includes banks (CCASS shows CSDC small changes). Neutral to slightly negative bias.
- Energy: CNOOC -2.1% yesterday. WTI +0.56%. US Energy -2.98% reg, +0.42% AH. Mixed.
- Property: Not in top list. Generally weak.
- Consumption: Xiaomi +8.8%, Anta +2.3%. US Cons Disc -3.83% reg, -0.18% AH. HK outperformed. May consolidate.

**Module 7: Asia Focus**
- Nikkei -6.07% (intraday 00:29 UTC), Kospi -8.55% (intraday 00:03 UTC). Sharp risk-off.
- Taiwan -0.83% (closed Nov 4).
- A-shares: SH +0.1%, SZ +1.19%, ChiNext +0.87% (intraday). Resilient vs offshore.
- Focus: Global risk-off dominates. HK caught between A-share resilience and ADR/offshore weakness. Key level: 24,592 (box low), 24,872 (5d high).

**Module 8: CCASS Diff**
- 0700 (Tencent): HSBC +6.5M (+0.22%), MS +6.2M (+1.96%), UBS -3.4M (-1.06%). CSDC (A00003/4) not in moved list (no change or below threshold).
- 9988 (Alibaba): HSBC +22.1M (+0.34%), UBS +3.5M (+0.59%), CSDC A00004 -3.1M (-0.32%), BNP -3.0M (-1.58%), GS -2.9M (-2.10%).
- 3690 (Meituan): HSBC +7.3M (+0.36%), Citi +3.8M (+0.71%), CSDC A00004 +0.4M (+0.06%), A00003 -0.3M (-0.06%).
- 0005 (HSBC): BNP +23.4M (+24.4%), Citi -21.3M (-5.69%), HSBC +7.7M (+0.47%), CSDC A00004 +0.2M (+0.21%).
- 0939 (CCB): HSBC +120.8M (+0.36%), CSDC A00003 +14.1M (+0.045%), CSDC A00004 -6.0M (-0.12%).
- 1398 (ICBC): HSBC +74.3M (+0.30%), CSDC A00003 +13.1M (+0.045%), UBS +7.6M (+0.81%).
- 2318 (Ping An): Citi +8.0M (+1.28%), CSDC A00004 +3.1M (+1.11%), CSDC A00003 +2.3M (+0.32%), HSBC -7.4M (-0.25%).
- Summary: CSDC (Southbound) mostly small net changes (mixed slight +/-). Foreign custodians (HSBC, Citi, UBS) mixed. No clear directional signal from CCASS diff alone.

**Module 9: CBBC Street**
- Ratio: Bull 45.3% : Bear 54.7% (Bear heavy).
- Bull heavy band: 22,800-22,899 (876.6). Dist from spot (24,797): -1,947 pts (far support).
- Bear heavy band: 25,000-25,099 (1,109.2). Dist: +253 pts (near resistance).
- 6-day trend: Bull street goods flat (+0.7%), Bear decreasing (-3.1%).
- Total OI (bands sum): Bull 4,199.5 vs Bear 4,881.2 (Bear heavier).
- Implication: Resistance at 25,000 heavy. Support at 22,800 distant. Near-term upside capped, downside risk to MA5 (23,786) or lower.

**Module 10: Key Levels**
- Resistances: 24,872 (5d high, +75), 25,002 (box top, +205), 25,050 (bear heavy, +253).
- Supports: 24,592 (box bottom, -205), 23,786 (MA5, -1,011), 23,433 (MA10, -1,364), 22,948 (5d low, -1,849).
- Spot ref: 24,797 (prev close).

**Module 11: Prediction**
- Date: 2026-11-06.
- Direction: 低開 (Low Open). Gap range: -350 ~ -250 (implied -304).
- Intraday Path Probabilities:
  1. 低開低走 (Low Open Low Walk): 50%. Conditions: Night futures discount holds, A50 weak, Southbound outflow continues, ADR discount wide, break box bottom 24592 -> target MA5 23786. Confirm: Open < 24500, first 30min volume > avg, NQ futures turn negative. Invalidate: Open > 24600, NQ futures surge >1%.
  2. 低開高走 (Low Open High Walk): 25%. Conditions: Oversold bounce, contrarian signal (crowd bearish), NQ futures +0.42% leads, short covering at bear heavy 25000. Confirm: Open > 24450, quick reclaim 24600, volume dry up on dips. Invalidate: Break 24400 with volume.
  3. 區間震盪 (Range Bound): 15%. Conditions: Open near 24500, chop 24400-24650. Oscillation score 0, but low open outside box. Confirm: Open 24480-24550, narrow range first hour. Invalidate: Trend move >100 pts from open.
  4. 高開低走: 5%. (Unlikely)
  5. 高開高走: 5%. (Unlikely)
- Reversal Prob: 30% (0.30). Osc Prob: 15% (0.15).
- Base Range: 24,350 - 24,950 (full day).
- Key Signal: night_futures (HSI futures discount -304 pts).
- Watchlist: 1) HSI open level vs 24,592 box low; 2) NQ futures direction 09:30-10:00; 3) Southbound flow real-time; 4) 25,000 bear heavy resistance test; 5) A50 futures intraday recovery.

Now format output. Ensure ## N. headings. No tables. Reference fields in parentheses. Traditional Chinese. Final line structured prediction.
```

</details>
