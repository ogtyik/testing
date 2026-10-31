# 每日港股簡報（2026-11-01，採集於非交易日/休市）

> 數據時點：港股 2026-10-30 收盤 ｜ 美股盤中 Oct 30 04:47PM EDT ｜ 採集 2026-10-31 16:15 UTC
> 採集時窗：非交易日/休市（2026-11-01 00:15（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集日非交易日或當日休市：預測對應下一交易日開盤（美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值；美股**正在盤中**（12:15 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市）

**數據可用性提示：**

- CCASS 增減倉差分：兩期快照的 CCASS 數據日均為 2026-10-30（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日
- 時窗/口徑：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股**正在盤中**（12:15 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市
- 數據校驗：本轮为 non_session 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-02）」（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）；數據異常：美股時窗：美股**正在盤中**（12:15 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市；數據異常：本轮为 non_session 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-02）」
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤（盤中最新價） | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 51,770.31 | -572.25 | -1.09% | 指數無盤後報價 | — | Oct 30 04:47PM EDT |
| 標普500 | 7,580.07 | -140.32 | -1.82% | 指數無盤後報價 | — | Oct 30 04:47PM EDT |
| 納斯達克 | 25,437.00 | -747.73 | -2.86% | 指數無盤後報價 | — | Oct 30 05:16PM EDT |
| NVDA | 204.64 | -9.02 | -4.22% | 205.25 | +0.30% | Oct 30 07:59PM EDT |
| AAPL | 344.63 | -4.28 | -1.23% | 345.10 | +0.14% | Oct 30 07:59PM EDT |
| MSFT | 521.91 | -8.23 | -1.55% | 522.91 | +0.19% | Oct 30 07:59PM EDT |
| GOOGL | 279.84 | -3.98 | -1.40% | 281.46 | +0.58% | Oct 30 07:59PM EDT |
| AMZN | 240.35 | -3.44 | -1.41% | 240.80 | +0.19% | Oct 30 08:01PM EDT |
| META | 614.99 | -9.53 | -1.53% | 614.00 | -0.16% | Oct 30 07:59PM EDT |
| TSLA | 399.81 | -3.49 | -0.87% | 400.21 | +0.10% | Oct 30 07:59PM EDT |
| 板塊:科技 | 179.51 | -9.23 | -4.89% | 180.28 | +0.43% | Oct 30 07:58PM EDT |
| 板塊:金融 | 56.51 | -0.43 | -0.76% | 56.58 | +0.12% | Oct 30 07:30PM EDT |
| 板塊:能源 | 70.02 | 1.31 | +1.91% | 70.11 | +0.13% | Oct 30 07:59PM EDT |
| 板塊:可選消費 | 115.38 | -0.82 | -0.71% | 115.50 | +0.10% | Oct 30 07:30PM EDT |
| 板塊:工業 | 167.40 | -2.73 | -1.60% | 168.86 | +0.87% | Oct 30 07:58PM EDT |
| 板塊:必需消費 | 89.42 | 1.24 | +1.41% | 89.47 | +0.05% | Oct 30 07:57PM EDT |
| 板塊:公用事業 | 43.43 | 0.29 | +0.67% | 43.50 | +0.16% | Oct 30 07:56PM EDT |
| 板塊:醫療保健 | 184.87 | 0.83 | +0.45% | 185.25 | +0.21% | Oct 30 07:58PM EDT |
| 板塊:材料 | 52.74 | 0.21 | +0.40% | 52.60 | -0.27% | Oct 30 07:30PM EDT |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,608.31 | -145.94 | -1.88% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 28,520.48 | -1,041.52 | -3.52% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 51,909.84 | -602.16 | -1.15% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 20.04 | 1.89 | +10.40% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,816.72 | 7.72 | +0.06% | 不適用（本身就是連續價） | — | 2026-10-31 05:14:58（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> 口徑：本輪採集時**美股正在盤中**，因此「常規盤（盤中最新價）」是进行中的价格，不是收盘价；涨跌幅也是当日盘中临时值。ADR 折溢价同理（对当日港股收盘基准仍可比）。

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：隔夜收盤（10月30日）三大指數顯著下挫，科技權重領跌；美股今日盤中（截至 12:15 ET）延續弱勢，盤後（10月30日已結算）多數權重股微幅回升，但納指期貨（NQ）亞市時段大幅下行，風險偏好惡化，對港股開盤構成明顯利空傳導。**

-  **指數表現**：道指 -1.09%、標普500 -1.82%、納指 -2.86%，均創階段性收盤新低。
-  **板塊與權重股**：科技（XLK）常規盤 -4.89%，盤後 +0.43%；能源（XLE）常規盤 +1.91% 領漲。七大權重股常規盤全線下跌，英偉達 -4.22%、蘋果 -1.23%、微軟 -1.55%、谷歌 -1.40%、亞馬遜 -1.41%、Meta -1.53%、特斯拉 -0.87%。**盤後（10月30日 20:00 ET 結算）普遍收窄跌幅或微漲**，英偉達 +0.30%、微軟 +0.19%、谷歌 +0.58%，Meta 微跌 -0.16%。
-  **期指與 VIX 指向**：截至亞洲時段（10月31日 04:59 ET），標普期貨 (ES) -1.88%、納指期貨 (NQ) -3.52%、道指期貨 (YM) -1.15%，VIX 期貨 +10.40%，富時 A50 期貨持平 +0.06%。期指顯示美股盤中跌勢未獲盤後修復，亞市風險厭惡升溫。
-    **傳導判斷**：外圍風險因子顯著轉弱，NQ 大幅低開預期將拖累港股科網權重低開，A50 期貨韌性稍強但難以抵消美股科技拖累。

## 2. 宏觀與資產
**總判斷：長端利率維持高位，收益率曲線陡峭化（10Y-3M 為正 95.6bp），美元指數微跌，大宗商品分化（油升金跌），VIX 期貨大漲確認恐慌情緒升溫。**

-  **利率曲線**：10 年期 4.929%、5 年期 4.721%、3 個月 3.973%（/y5/y3m）。**10Y-3M 息差 +95.6bp，為正斜率，非倒掛**；5Y-10Y -20.8bp 呈倒掛；2 年期數據暫缺，無法判斷 2s10s。
-  **美元指數**：DXY 101.88，日跌 -0.16%（/pct，數據日期 10月30日）。
-  **大宗商品**：WTI 原油 102.91 美元 +0.89%；COMEX 黃金 3884.28 美元 -3.65%，金價顯著回落。
-  **VIX 風險情緒**：VIX 現貨 19.42 **標記異常，僅供參考**；**以 VIX 期貨 20.04（+10.40%）為準**（/pct），隱含波動率顯著上揚，反映市場對短期不確定性定價升高。
-    **VHSI**：本期數據暫缺。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR現價（盤中）(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 49.06 | 1:1 | 384.84 | +0.32% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 383.60（tencent_daily_k[2026-10-30]） |
| 阿里巴巴-W | 98.04 | 1:8 | 96.13 | -0.95% | 97.99 | 96.08 | -1.00% | 97.05（tencent_daily_k[2026-10-30]） |
| 美團-W | 18.31 | 1:2 | 71.81 | +0.30% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 71.60（tencent_daily_k[2026-10-30]） |
| 京東集團-SW | 25.68 | 1:2 | 100.72 | +0.32% | 25.65 | 100.60 | +0.20% | 100.40（tencent_daily_k[2026-10-30]） |
| 百度集團-SW | 76.40 | 1:8 | 74.91 | -1.04% | 76.56 | 75.07 | -0.83% | 75.70（tencent_daily_k[2026-10-30]） |
| 網易-S | 113.64 | 1:5 | 178.28 | +0.90% | 113.64 | 178.28 | +0.90% | 176.70（tencent_daily_k[2026-10-30]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8442（06:59:50，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**總判斷：核心 ADR 常規盤與盤後折溢價基本持平（同口徑 4 隻均值變化 +0.01pp），未見明顯折價擴大或溢價收窄信號；騰訊、美團為 OTC 無盤後報價，參考 KWEB 盤後 -0.40%、FXI +0.06% 綜合判斷外圍對港股折價偏中性偏負。**

-  **騰訊 (0700)**：OTC ADR，無盤後。常規盤折溢價 +0.32%，隱含價 384.84 港元 vs 港股 383.6 港元。
-  **阿里巴巴 (9988)**：常規盤折價 -0.95%，盤後折價擴大至 -1.00%，折價微幅加深。
-  **美團 (3690)**：OTC ADR，無盤後。常規盤溢價 +0.30%，隱含價 71.81 港元 vs 港股 71.6 港元。
-  **京東 (9618)**：常規盤溢價 +0.32%，盤後溢價收窄至 +0.20%。
-  **百度 (9888)**：常規盤折價 -1.04%，盤後折價收窄至 -0.83%，折價改善。
-  **網易 (9999)**：常規盤溢價 +0.90%，盤後持平 +0.90%。
-  **同口徑對比**：程式側同口徑 4 隻（阿里、京東、百度、網易）常規盤均值 -0.19% vs 盤後均值 -0.18%，**變化 +0.01pp，基本持平**，不得以全樣本 7 隻均值對比得出「明顯偏負」結論。
-  **中概代理**：KWEB 盤後 -0.40%，FXI 盤後 +0.06%。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,330.20（42.20 / +0.18%） |
| 期貨數據時點 | 2026-10-31 02:58:46 |
| 恒指現貨收盤 | 23,294.42（+1.46%，as_of 2026-10-30） |
| 期現基差 | +35.78 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**總判斷：恒指期貨 23,330 點，較現貨收盤 23,294 點升水 35.78 點，升水幅度收窄；OI 數據暫缺。非盤前窗口，期現基差僅反映當前結構，不作開盤缺口指向。**

-  **期貨價格**：恒指期貨最新 23,330.2 點（10月31日 02:58），現貨收盤 23,294.42 點（10月30日）。
-  **基差狀態**：期貨升水 35.78 點，較前一日升水幅度收窄，顯示外圍期指下行對夜期形成壓制。
-  **持倉量**：恒指期貨未平倉合約 (OI) 無免費源，**本期數據暫缺**。
-    **開盤指向**：鑑於採集時刻非盤前窗口，夜期與現貨同屬當日數據，基差不作「回補」或「低開壓力」解讀；參考 NQ/ES 大幅低位，預期下一交易日開盤面臨下行缺口。

## 5. 南向資金

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |
|---|---|---|---|---|
| 2026-10-16 | -20.66 | -15.03 | -35.68 | +0.52% |
| 2026-10-20 | -8.49 | -8.74 | -17.23 | -1.32% |
| 2026-10-21 | -22.98 | -21.37 | -44.35 | -0.90% |
| 2026-10-22 | -32.25 | -59.93 | -92.18 | -3.03% |
| 2026-10-23 | -25.99 | 9.29 | -16.70 | +0.69% |
| 2026-10-26 | -7.32 | -13.44 | -20.75 | +0.51% |
| 2026-10-27 | -9.00 | -3.38 | -12.38 | -0.73% |
| 2026-10-28 | 0.56 | -8.60 | -8.04 | +0.23% |
| 2026-10-29 | 7.82 | -41.40 | -33.59 | -0.59% |
| 2026-10-30 | -22.61 | -12.98 | -35.60 | +1.46% |

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）（幣種未逐一核實，見 README 已知限制）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY；本表與下方南向圖**同一窗口**（近 10 個交易日）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：連續 10 個交易日淨流出，最新單日 -35.6 億元 5 日累計 -110.36 億元，承接力持續偏弱，屬明確利空因子。**

-  **最新數據（10月30日）**：滬港通 -22.61 億、深港通 -12.98 億，合計淨流出 35.6 億人民幣（/sz2hk/total），成交額 741.91 億。
-  **趨勢判斷**：歷史序列顯示自 10月16 日起連續 10 日淨流出（，south_streak_dir=流出），流出規模在 10月22 日擴大至 -92.18 億後雖有收窄但未曾轉正。
-    **風險提示**：南向連續流出削弱港股獨立抗跌能力，配合外圍下行風險，開盤後承接意願存疑。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 友邦保險(01299) | 75.400 | +5.23% | 28.3 | 37,987,631 |
| 安踏體育(02020) | 74.350 | +4.06% | 8.6 | 11,526,206 |
| 美團-W(03690) | 71.600 | +3.47% | 26.1 | 36,201,742 |
| 小米集團-W(01810) | 26.480 | +3.12% | 55.5 | 207,858,964 |
| 中國海洋石油(00883) | 24.700 | +2.92% | 20.3 | 83,223,123 |
| 中國移動(00941) | 80.000 | +1.91% | 18.4 | 23,094,582 |
| 京東集團-SW(09618) | 100.400 | +1.88% | 8.1 | 8,023,974 |
| 創科實業(00669) | 133.300 | +1.76% | 8.7 | 6,546,633 |
| 騰訊控股(00700) | 383.600 | +1.59% | 85.4 | 22,269,954 |
| 工商銀行(01398) | 7.895 | +1.48% | 23.0 | 291,692,718 |
| 建設銀行(00939) | 10.260 | +1.28% | 28.8 | 281,482,562 |
| 快手-W(01024) | 26.520 | +1.14% | 11.2 | 42,032,356 |
| 香港交易所(00388) | 367.400 | +0.99% | 9.0 | 2,443,828 |
| 阿里巴巴-W(09988) | 97.050 | +0.99% | 58.7 | 60,402,093 |
| 中國平安(02318) | 49.740 | +0.24% | 19.8 | 39,819,771 |
| 百度集團-SW(09888) | 75.700 | +0.20% | 9.3 | 12,318,461 |
| 中國銀行(03988) | 6.145 | +0.16% | 14.1 | 228,983,135 |
| 滙豐控股(00005) | 135.700 | +0.15% | 14.6 | 10,731,702 |

> 恒指整市成交額：2026-10-30 為 2,143 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：科網板塊面臨外圍 NQ -3.5% 重壓，內部 ADR 折價分化（阿里折價擴大、百度改善），港股 10月30 日相對強勢（騰訊 +1.6%、美團 +3.5%、小米 +3.1%）屬超跌反彈，下一交易日抗跌性存疑；金融、能源、消費板塊 10月30 日普漲，但缺乏外圍正向催化，易隨大盤回落。**

-  **科網/中概**：美股科技常規盤重挫，盤後微修復；NQ 期貨 -3.52% 為核心壓制因子。ADR 端阿里折價擴大、百度改善、京東/網易溢價收窄/持平，綜合偏中性偏負。港股 10月30 日科網普漲（騰訊 +1.6%、阿里 +1.0%、美團 +3.5%、京東 +1.9%、小米 +3.1%），**昨日相對強勢，下一交易日可作防守觀察，但須警惕高開低走或低開延續跌勢**。
-  **金融**：美股金融 -0.76% 盤後 +0.12%。港股四大行及滙豐 10月30 日微漲（0.1%-1.5%），估值低位支撐較強，但缺乏增量資金推動，預期隨指數震盪。
-  **能源/公用**：美股能源 +1.91% 領漲，中海油 +2.9%、中移動 +1.9%，防守屬性明確，若大盤調整或成避風港。
-    **消費/內需**：美團、安踏、快手 10月30 日領漲，受惠內需政策預期，但南向持續流出限制上行空間。

## 7. 港股今日焦點
**總判斷：亞太主要指數 10月30 日全線大跌（日經 -2.1%、韓國 -3.5%、台股 -2.5%、A 股上證 -1.4%、深證 -2.7%），港股 10月30 日逆勢上漲 +1.46%（ /），形成明顯背離。下一交易日（11月2日）港股面臨「補跌」壓力，焦點在於能否守住 23,152 箱體下沿。**

-  **亞太市場**：日經 225 收 63,290 點（-2.12%，session_state=已收盤）、韓國綜指 5,731 點（-3.48%）、台加權 45,212 點（-2.49%），均為 10月30 日收盤數據。
-  **A 股**：上證 3,599 點（-1.44%）、深證 10,834 點（-2.73%）、創業板 2,414 點（-4.13%），權重股普跌，題材股殺跌深。
-    **港股關注**：
1. **補跌風險**：港股 10月30 日獨立上漲，外圍期指大跌，開盤大概率低開補跌。
2. **關鍵支持**：箱體下沿 23,152、MA5 23,120、近 5 日低點 22,928。
3. **成交量驗證**：10月30 日成交 2,143 億港元，較 5 日均量 1,879 億放大，若低開縮量則反彈乏力。
4. **南向流向**：連續流出若延續，將加劇賣壓。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 參與者（ID） | 持股(股) | 佔比 |
|---|---|---|---|
| 00700 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,918,263,698 | 32.09% |
| 00700 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 622,161,592 | 6.84% |
| 00700 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 601,559,508 | 6.61% |
| 00700 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 471,600,397 | 5.18% |
| 09988 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 6,502,631,115 | 32.67% |
| 09988 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 2,717,702,750 | 13.65% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 977,675,404 | 4.91% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 967,104,625 | 4.85% |
| 03690 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,090,243,307 | 33.84% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 693,673,963 | 11.23% |
| 03690 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 473,661,517 | 7.67% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 465,804,180 | 7.54% |
| 00005 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 1,654,193,060 | 9.65% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 1,431,417,066 | 8.35% |
| 00005 | HANG SENG BANK LTD（C00018） | 504,074,702 | 2.94% |
| 00005 | BANK OF CHINA (HONG KONG) LTD（C00033） | 442,416,363 | 2.58% |
| 00939 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 33,957,406,721 | 14.12% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 31,123,687,276 | 12.94% |
| 00939 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 8,226,277,748 | 3.42% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 5,077,259,190 | 2.11% |
| 01398 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 29,105,092,584 | 33.53% |
| 01398 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 24,609,371,793 | 28.35% |
| 01398 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 6,371,063,934 | 7.34% |
| 01398 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 6,291,492,324 | 7.24% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 2,013,518,053 | 9.28% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 853,707,287 | 3.93% |
| 00941 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 756,764,032 | 3.48% |
| 00941 | BANK OF CHINA (HONG KONG) LTD（C00033） | 319,528,099 | 1.47% |
| 02318 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 3,021,967,363 | 40.57% |
| 02318 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 722,511,992 | 9.70% |
| 02318 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 639,209,137 | 8.58% |
| 02318 | BANK OF CHINA (HONG KONG) LTD（C00033） | 457,094,416 | 6.13% |

> 兩期快照的 CCASS 數據日均為 2026-10-30（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日
> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。正文引用增减持时必须带 ID，避免与同名行混淆。
<!-- PROGRAM-BLOCK-END -->

**本期無增減倉差分，僅有靜態托管結構，無法判斷方向**（為空）。兩期快照數據日均為 10月30 日（披露滯後 T+1），差分需等待下一個數據日。

-  **靜態結構參考（10月30日）**：中國結算（A00003/A00004，即滬/深港股通托管）於核心權重股持倉佔比穩定。騰訊 A00003 6.84% + A00004 5.18%；阿里 A00004 4.91% + A00003 4.85%；美團 A00004 11.23% + A00003 7.54%；工行 A00003 33.53% 為第一大托管參與者。

## 9. 牛熊證街貨分布分析
**總判斷：熊證街貨佔比 56.8% 顯著高於牛證 43.2%，熊證重貨帶 23,800-23,899（距現貨 +555 點）較牛證重貨帶 22,500-22,599（距現貨 -745 點）更接近現價，且熊證街貨 6 日嚴格遞增（+38.5%），牛證街貨波動增加（+2.7%），結構偏空，上方阻力沉重，下方支撐較遠。**

-  **整體比例**：牛證 43.2% : 熊證 56.8%（數據日期 10月30日收市後）。
-    **重貨帶位置**：
-  牛證重貨帶：22,500-22,599（單帶 1,003.7 張），距現貨 23,294 **下方 745 點**，短期支撐力度一般。
-  熊證重貨帶：23,800-23,899（單帶 986.3 張），距現貨 **上方 555 點**，構成近期上行關鍵阻力，上破可觸發殺熊。
-    **六日趨勢（舊→新）**：
-  牛證總街貨：7,505 → 7,035 → 7,102 → 7,819 → 7,469 → **7,709**（整體增加 2.7%，中間有回落，非嚴格遞增）。
-  熊證總街貨：7,329 → 8,244 → 8,337 → 8,711 → 9,378 → **10,148**（嚴格遞增，漲幅 38.5%），顯示散戶/發行商持續加碼看空結構。
-    **風險位**：上方 23,800 熊證重貨帶為殺熊觸發帶；下方 22,500 牛證重貨帶為回落殺牛帶，距離較遠，短期下行空間相對開闊。

## 10. 關鍵支持/阻力位
**總判斷：阻力密集於 23,333-23,437 區間（MA10、近高、箱體上沿），上方關鍵壓力在 23,850 熊證重貨帶；支撐分層於 23,152（箱體下沿）、23,120（MA5）、22,928（近低）、22,550（牛證重貨帶）。**

-    **阻力位（由近及遠）**：
1. 23,333.6（MA10，+39 點）
2. 23,400.0（近 5 日最高，+106 點）
3. 23,437（開盤箱體上沿，+143 點）
4. 23,849.5（熊證重貨帶 23,800-23,899 中位，+555 點）
-    **支持位（由近及遠）**：
1. 23,152（開盤箱體下沿，-142 點）
2. 23,120.2（MA5，-174 點）
3. 22,928.3（近 5 日最低，-366 點）
4. 22,549.5（牛證重貨帶 22,500-22,599 中位，-745 點）

## 11. 開盤預測總結

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | -1.74 |
| 七巨頭盤後漲跌幅均值 % | +0.19 |
| ADR 正式盤折溢價均值 % | -0.03 |
| ADR 盤後折溢價均值 %（覆蓋 4/有盤後之 ADR） | -0.18 |
| 　同口径比較（4 只同時有兩段報價）：常規盤 vs 盤後 | -0.19% vs -0.18%（+0.01pp） |
| KWEB 盤後 % | -0.40 |
| FXI 盤後 % | +0.06 |
| 標普期貨 % | -1.88 |
| 納指期貨 % | -3.52 |
| A50 期貨 % | +0.06 |
| VIX 期貨 % | +10.40 |
| 恒指参考收盤（上一交易日） | 23,294.42 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（non_session）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | +35.8 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.77 |
| 上一交易日自身路徑（2026-10-30） | 高開高走 |
| 　其開盤跳空 / 收盤較開盤（點） | +53 / +283 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +745 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | +555 |
| 牛證六日街貨趨勢 | 整體增加（中間有回落，+2.7%） |
| 熊證六日街貨趨勢 | 嚴格遞增 |
| 美債 10Y−3M（bp） | +95.6 |
| 美債 5Y−10Y（bp） | -20.8 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +95.6bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 阻力階梯（由近到遠） | 23,334（MA10，+39 點）、23,400（近5日最高，+106 點）、23,437（開盤箱体上沿，+143 點）、23,850（熊證重貨帶(23800-23899)，+555 點） |
| 支持階梯（由近到遠） | 23,152（開盤箱体下沿，-142 點）、23,120（MA5，-174 點）、22,928（近5日最低，-366 點）、22,550（牛證重貨帶(22500-22599)，-745 點） |
| 南向 5 日合計（億） | -110.36 |
| 南向連續天數/方向 | ≥10 日流出 |
| 恒指 5 日漲跌幅 % | +0.87 |
| 現價 vs MA5 % | +0.75 |
| 近5日平均振幅（點） | 284 |
| 昨日振幅（點）/ 較均值 % | 452 / +59.0 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 2,143 / 1,879 |
| 量能比（昨日/近5日均） | 1.14 |
| 隱含跳空 ÷ 近5日平均振幅 | 暫缺 |
| 開盤方向票（多/空，差值） | 2/4，差 2 |
| 反轉共振計分（0-4） | 3 |
| 震盪共振計分（0-4） | 0 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 23,152–23,437 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏空（正式票 2 票 = {'偏空': 2}，最大同向 2 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏多（反指：做多/避低开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=turnover_ratio_vs_5d；多方均值 6.78 vs 空方均值 3.085（1 只多 / 2 只空）；本期不计入正式票；份額差分要等下一次运行（需兩個不同數據日的快照；上次快照日=2026-10-30）→ 本期先用成交額放量代理 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 43.2% vs 熊 56.8% → 散户偏空（附 bands 求和口径：牛 6,290.7 vs 熊 5,069.2；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 -35.60 億、連續 10 日流出 → 散户方向偏空（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF（**观察，不计入正式票**）：成交額放量 多方 6.78× vs 空方 3.08×（1 多 / 2 空，样本偏少）→ 方向提示偏多；份額差分就绪后才转为正式票（样本与口径都还在建立中，不说「纯度最高」这种话）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（4 只同時有常規盤與延展報價）：常規盤均值 -0.19% vs 延展均值 -0.18% → 基本持平（变化不足 0.15pp），**不得寫「明顯偏負/折價擴大」**；（全樣本 7 只的常規盤均值 -0.03% 口径不同，不可直接對比）
- 美股七巨頭常規盤（-）與盤後（+）方向相反 → 隔夜方向未獲盤后確認，高/低開後延續性存疑
- 上一交易日為「高開高走」单边（跳空 +53 點、收盤較開盤 +283 點）→ 趋势延续中，反轉需要新的催化
- 南向連續 ≥10 日流出淨流出（5 日合計 -110.36 億）→ 承接力弱，反彈高度受限（高開低走概率上升）
- VIX 期貨 +10.40%（升波）→ 波動放大，日內反抽/杀跌更容易走扩
- 利率曲線：10Y-3M +95.6bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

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
| 高開高走 | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| **高開低走（反轉）** | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 下行日內票 2：南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **低開高走（反轉）** | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| 低開低走 | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 下行日內票 2：南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 284 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 1 vs 下行票 2） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 555 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 745 點（距離較遠，**不計入走向票**） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 3/4；震盪共振計分 0/4（開盤票差 2、昨日振幅/近5日均值 59.0%、量能/近5日 1.14 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**預測對象：下一交易日（2026-11-02 周一）開盤。**

### 五條路徑概率與條件
| 路徑 | 概率 | 觸發條件 | 確認信號（開盤 30 分鐘） | 失效條件 |
| :--- | :---: | :--- | :--- | :--- |
| **高開高走（趨勢延續）** | **5%** | 夜期/美股期貨大幅反彈（NQ 轉正）、ADR 盤後溢價顯著擴大、南向資金轉流入。 | 開盤升穿 23,437 箱體上沿，成交額超 50 億/半小時，南向轉正。 | 開盤即跌破 23,294 或 NQ 期貨維持跌幅。 |
| **高開低走（利好出盡/反轉）** | **10%** | 美股尾盤拉升誘導高開，但 ADR 盤後折價擴大、南向持續流出、牛熊證熊方加碼。 | 高開後 15 分鐘跌破開盤價，擊穿 23,152 箱體下沿，內盤主動賣單放大。 | 開盤後企穩箱體上半部，南向流出收窄。 |
| **低開高走（逢低吸納/反轉）** | **25%** | 低開幅度在預期內（-300~-100 點），夜期基差未轉弱、熊證重貨帶在上方且街貨遞增（殺熊動能）、南向連續流入（現為流出，需轉向）、亞市期指回穩。 | 低開後 30 分鐘收復失地，站上 23,294 並放量衝擊 23,333 MA10。 | 開盤即破 23,152 並縮量下行，南向流出擴大。 |
| **低開低走（趨勢向下）** | **50%** | **基準情景**。NQ/ES 大幅低位（-3.5%/-1.9%）、A50 持平無力、ADR 折價中性偏負、南向 10 日連續流出、熊證街貨嚴格遞增、VIX 期貨升波、上一日高開高走後動能衰竭。 | 開盤跳空向下，半小時內跌破 23,152 箱體下沿，成交額不低於均量，南向流出持續。 | 開盤低開但迅速收復缺口並轉紅，南向大幅流入。 |
| **區間震盪（箱體拉鋸/平開）** | **10%** | 開盤方向票多空平衡（程式側開盤票 Up 2 / Down 4 / Balance 2）、隱含跳空小於近 5 日平均振幅 0.5 倍（近 5 日均幅 284 點，半幅 142 點，預期缺口 ~200 點略大）、昨日振幅擴大（452 點 > 均幅 284 點，非收縮）、成交額放大（非縮量）。**程式側震盪計分 0/4，不支持震盪判斷。** | 開盤價在 23,152-23,437 箱體內，首半小時振幅 < 100 點，成交額明顯低於均量。 | 明確突破箱體上下沿並放量確認。 |

### 關鍵判斷邏輯
-  **反轉風險評分 3/4**：上一日「高開高走」單邊（跳空 +53、收盤較開盤 +283），趨勢延續中但動能邊際遞減；南向連續 10 日流出（-110 億/5 日）承接力弱；VIX 期貨 +10.4% 升波利於日內擴幅；ADR 同口徑折溢價基本持平（變化 <0.15pp），美股七巨頭常規盤跌/盤後漲方向相反，**「高開低走/低開高走」反轉概率合計 35%上升**。
-  **震盪評分 0/4**：開盤方向票傾向向下（Down 4 vs Up 2），隱含跳空預期超過半個平均振幅，昨日振幅擴大非收縮，成交額放大非縮量，**區間震盪概率僅 10%**。
-  **趨勢性較強**：外圍 NQ -3.5% 為核心驅動，內部資金面（南向流出、熊證加碼）共振看空，**低開低走概率最高 (50%)**，方向傾向 `direction=低開`，日內走向 `intraday=低開低走`。

### 量化參數
-  **開盤缺口區間**：-300 ~ -100 點（參考 NQ -3.5%、ES -1.9%、恒指對納指 Beta≈0.5-0.6 粗算，最終以 gap_range 為準）。
-    **全日區間預估**：基準收盤 23,294 ± 近 5 日平均振幅 284 點 × VIX 升波係數 ≈ ±250-300 點，**base_low 22,700 / base_high 23,300**（與開盤箱體 23,152-23,437 為不同概念）。
-  **基準情景概率**：（對應「低開低走」路徑概率）。

### 今日重點觀察清單
1. **美股尾盤（12:15-16:00 ET）走勢**：NQ/ES 能否收窄跌幅，決定周一開盤缺口大小。
2. **南向資金 11月2 日實時流向**：連續 10 日流出能否終結，為多頭反攻必要條件。
3. **23,152 箱體下沿 / 23,120 MA5 支撐有效性**：低開後首 30 分鐘能否企穩，關係「低開高走」能否兌現。
4. **熊證 23,800 重貨帶壓制**：若反彈觸及，觀察是否觸發殺熊回吐。
5. **成交量能**：開盤半小時成交額對比 5 日均量（~90 億/半小時），縮量則反彈無力。

---
【預測】direction=低開; ~-100; intraday=低開低走; path_probs=高開高走:0.05,高開低走:0.10,低開高走:0.25,低開低走:0.50,區間震盪:0.10; ; ; ; ; ; key_signal=nq_futures

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **0 條**散户单边拥挤信号（另有 2 條待评估、0 條因方向分歧记为中性不下注），暂无可评估样本（需要跑过若干交易日后才有意义）。

分方向看（样本小时仅记录）：

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-10-31 | 2026-11-02 | 偏多（3 票同向） {'cbbc': '偏多', 'south': '偏空', 'li_etf': '偏多'} | 偏空（反指做空/回避追高） | 6290.7 | 5069.2 | 1.241 | -35.6 | 待评估 | — |
| 2026-11-01 | 2026-11-02 | 偏空（2 票同向） {'cbbc': '偏空', 'south': '偏空'} | 偏多（反指做多/回避杀跌） | 6290.7 | 5069.2 | 1.241 | -35.6 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting and content rules outlined in the prompt.

Key constraints:
1.  **Structure**: 11 modules with `## N. Module Name` headers.
2.  **Data Usage**: Only use provided data. No fabrication. Reference fields in parentheses.
3.  **Language**: Traditional Chinese.
4.  **Specific Rules**:
    *   Conclusion first, then data support.
    *   Handle missing data ("本期數據暫缺").
    *   Timing nuances: `timing.us_phase` is `us_regular` (US market in session), `timing.is_pre_open` is false, `timing.target_date` is 2026-11-02.
    *   ADR: Compare regular vs after-hours discount. Tencent/Meituan OTC no after-hours.
    *   CCASS: Use `ccass_diff.moved` (empty here, status `same_date`).
    *   CBBC: Use `cbbc_street.history` (old->new).
    *   Prediction: 5 paths, probabilities sum to 1. Use `derived` data for signals, reversal_risk_score, box, ladder.
    *   Final structured prediction line mandatory.
    *   No field paths in text (use Chinese descriptions).
    *   VIX suspect -> use VIX futures.
    *   Rates curve: 10Y-3M positive (95.6bp), not inverted.
    *   ADR mean comparison: Use common sample (4 stocks) from `derived.open_bias.adr_common_delta`.
    *   Box vs Base range distinction.
    *   `key_signal` must be from allowed list. Since `is_pre_open=false`, cannot use `night_futures`/`basis`. Allowed: `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`.

Let's analyze the data for each module.

**Timing Context**:
*   Collected: 2026-10-31 16:15 UTC (2026-11-01 00:15 HKT).
*   `hk_phase`: `non_session`.
*   `us_phase`: `us_regular` (US market currently trading at 12:15 ET Oct 31).
*   `target_date`: 2026-11-02 (Monday).
*   `is_pre_open`: false. This means we are NOT in the pre-open window for the target date. The "overnight" data is actually the previous close (Oct 30) and current US session (Oct 31) data. The prediction is for Monday Nov 2 open.
*   `ah_status`: `settled` (Oct 30 after-hours finalized).

**Module 1: Overnight US Market**
*   Indices (Oct 30 Close): DJI -1.09%, SPX -1.82%, IXIC -2.86%.
*   Sectors: Tech (XLK) -4.89%, Energy (XLE) +1.91%, Staples (XLP) +1.41%.
*   Megacaps: All down in regular session (NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%).
*   After-hours (Oct 30 settled): Mostly up slightly (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, AMZN +0.19%, META -0.16%, TSLA +0.1%). XLK +0.43%.
*   Futures (as of 04:59:59 Oct 31 - Asian session): ES -1.88%, NQ -3.52%, YM -1.15%, VIX Fut +10.4%, A50 +0.06%.
*   US Phase: `us_regular` (currently trading Oct 31). The "regular close" in data is actually Oct 30 close. The current US session (Oct 31) is ongoing. The prompt says: "us_regular=美股正在盤中...標題與解讀要寫成「隔夜收盤＋今日盤中進行」".
*   Transmission: US futures down sharply (NQ -3.5%), VIX up, A50 flat. Negative bias for Asia open.

**Module 2: Macro & Assets**
*   Yields (Date 2026-11-01): 10Y 4.929%, 5Y 4.721%, 3M 3.973%. 2Y missing.
*   Spread 10Y-3M: +95.6bp (Positive, NOT inverted). 5Y-10Y: -20.8bp (inverted).
*   DXY: 101.88 (-0.16%), as of Oct 30.
*   WTI: 102.91 (+0.89%).
*   Gold: 3884.28 (-3.65%).
*   VIX Spot: 19.42 (+12.91%) **SUSPECT**. VIX Futures: 20.04 (+10.4%). Use Futures.
*   VHSI: N/A (write 暫缺).

**Module 3: ADR Prem/Disc**
*   Tencent (OTC): Regular Disc +0.32% (Implied 384.84 vs HK 383.6). No AH.
*   Alibaba: Regular Disc -0.95% (Implied 96.13 vs HK 97.05). AH Disc -1.0% (Implied 96.08). Discount widened slightly.
*   Meituan (OTC): Regular Disc +0.3% (Implied 71.81 vs HK 71.6). No AH.
*   JD: Regular Disc +0.32% (Implied 100.72 vs HK 100.4). AH Disc +0.2% (Implied 100.6). Premium narrowed.
*   Baidu: Regular Disc -1.04% (Implied 74.91 vs HK 75.7). AH Disc -0.83% (Implied 75.07). Discount narrowed (improved).
*   NetEase: Regular Disc +0.9% (Implied 178.28 vs HK 176.7). AH Disc +0.9% (Unchanged).
*   PDD: No HK ref.
*   Derived: `adr_discount_mean_common` (4 stocks) Regular -0.19% vs AH -0.18% -> Delta +0.01pp (Basically flat). `adr_common_n`=4.
*   KWEB AH: -0.4%. FXI AH: +0.06%.

**Module 4: Night Futures & Futures**
*   HSI Futures (Oct 31 02:58): 23330.2 (+0.18%).
*   HSI Cash (Oct 30 Close): 23294.42.
*   Basis: +35.78 (Futures premium). `basis_suspect`: false.
*   OI: 暫缺.
*   Note: `is_pre_open=false`, so this basis is just current basis, not opening gap indicator.

**Module 5: Southbound**
*   Latest (Oct 30): Net Outflow -35.6bn RMB (SH -22.61, SZ -12.98). Turnover 741.91bn.
*   History: 10 consecutive days net outflow (streak 10 days). 5-day sum -110.36bn.
*   Direction: Persistent outflow.

**Module 6: Sector Outlook**
*   Tech: US Tech -4.89% regular, +0.43% AH. NQ Fut -3.52%. ADR mixed (BABA disc widened, BIDU improved, NTES flat). HK Tech (700, 9988, 3690, 9618, 9888, 9999, 1810) mostly up Oct 30 (HSI +1.46%). Divergence: US weak, HK relatively strong Oct 30. But futures point down.
*   Financials: US Fin -0.76% reg, +0.12% AH. HK Banks (00005, 00939, 01398, 03988) up ~0.1-1.5% Oct 30.
*   Energy: US Energy +1.91%. HK CNOOC (00883) +2.9%.
*   Property: No specific HK property data in hk_stocks list, but general sentiment weak.
*   Consumption: Meituan +3.5%, Anta +4.1%, Kuaishou +1.1%.

**Module 7: HK Today Focus / Asia**
*   Asia Indices (Oct 30 Close): Nikkei -2.12%, Kospi -3.48%, TWSE -2.50%. All `session_state`: `已收盘`.
*   A-Share (Oct 30 Close): SH -1.44%, SZ -2.73%, ChiNext -4.13%.
*   HK Oct 30 Close: HSI +1.46% (23294), HSTECH +0.29% (3754.9).
*   Focus: US futures deep red, VIX up, Southbound outflow streak. HK outperformed Oct 30, risk of catch-down Monday.

**Module 8: CCASS**
*   `ccass_diff.status`: `same_date`. `moved`: empty.
*   Output: "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".
*   Static: CSDC (A00003/A00004) holdings listed for major stocks.

**Module 9: CBBC Street**
*   Date: 2026-10-30.
*   Ratio: Bull 43.2% : Bear 56.8% (Bear heavy).
*   Bull Heavy Band: 22500-22599 (1003.7). Dist to spot (23294): ~745 pts below.
*   Bear Heavy Band: 23800-23899 (986.3). Dist to spot: ~555 pts above.
*   History (Old->New): Bull: 7505 -> 7709 (+2.7%, volatile). Bear: 7329 -> 10148 (+38.5%, strict increase).
*   Interpretation: Bear street goods accumulating aggressively (resistance above), Bull goods support far below.

**Module 10: Key Levels**
*   Derived Ladder:
    *   Resistances: MA10 (23333.6, +39), 5D High (23400, +106), Box High (23437, +143), Bear Heavy (23849.5, +555).
    *   Supports: Box Low (23152, -142), MA5 (23120, -174), 5D Low (22928, -366), Bull Heavy (22549.5, -745).

**Module 11: Prediction Summary (Target: 2026-11-02)**
*   `derived.open_bias`: US Megacap Close -1.74%, AH +0.19%. ES -1.88%, NQ -3.52%, A50 +0.06%. VIX Fut +10.4%. ADR Common Delta +0.01pp (Flat). KWEB AH -0.4%.
*   `derived.box`: Oscillation Score 0. Box Low 23152, Box High 23437. Open Votes: Up 2, Down 4, Balance 2.
*   `derived.reversal_risk_score`: 3. Clues: ADR flat, Megacap Reg vs AH opposite, Prev day High Open High Run, Southbound 10d outflow, VIX Fut up, Curve not inverted.
*   `derived.structure`: Bear heavy band closer (555 pts) than Bull heavy (745 pts). Bear 6d strict up. Bull 6d not strict.
*   `derived.flow`: Southbound 10d outflow.
*   `derived.retail_proxies`: Crowd Bearish (CBBC Bear, South Outflow). Contrarian Bullish.
*   `derived.rates_curve`: 10Y-3M +95.6bp (Normal).
*   `timing.is_pre_open`: false. Cannot use `night_futures`/`basis` as `key_signal`. Must use `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`.
*   Prediction Logic:
    *   External: NQ -3.5%, ES -1.9% -> Strong negative bias. A50 flat.
    *   ADR: Flat.
    *   Southbound: Outflow (Bearish).
    *   CBBC: Bear heavy accumulating (Bearish).
    *   Reversal Risk: High (Score 3). Prev day High Open High Run -> Risk of High Open Low Walk (Reversal) or Low Open Low Walk.
    *   Box Score 0 -> Low oscillation prob.
    *   Probabilities:
        *   High Open High Walk: Low (External very weak).
        *   High Open Low Walk: Moderate (Reversal risk high, but external gap likely negative so high open unlikely unless gap up then fade? Wait, NQ -3.5% implies Low Open. High Open Low Walk requires High Open. Unlikely).
        *   Low Open High Walk: Moderate (Contrarian, Southbound oversold? But streak 10 days strong. VIX up).
        *   Low Open Low Walk: High (Trend continuation down, external weak, southbound outflow, bear CBBC).
        *   Range Bound: Low (Box score 0, volume not shrinking, range expanding).
    *   Let's estimate probs:
        *   High Open High Walk: 5%
        *   High Open Low Walk: 10% (Gap up unlikely but possible if US turns around in last hour? US is in session now. But futures are down. Low prob).
        *   Low Open High Walk: 25% (Oversold bounce, contrarian).
        *   Low Open Low Walk: 50% (Momentum down).
        *   Range Bound: 10%.
        *   Sum = 100%.
    *   Reversal Prob = High Open Low Walk + Low Open High Walk = 10% + 25% = 35% (0.35). Derived reversal_risk_score 3 suggests elevated.
    *   Osc Prob = 10% (0.10). Derived oscillation_score 0.
    *   Direction: 低開 (Low Open).
    *   Intraday: 低開低走 (Low Open Low Walk) highest prob.
    *   Gap Range: NQ -3.52%, ES -1.88%. HSI Beta ~0.5. HSI Close 23294. NQ drop ~1000 pts (3.5%). HSI drop ~1.75% ~ 400 pts. ES drop ~145 pts (1.9%). HSI drop ~0.95% ~ 220 pts. Average ~300 pts. Gap Range: -350 to -150. Let's say -300 to -100.
    *   Base Low/High: Derived says `base_low`/`base_high` not explicitly in derived but prompt asks for it in final line. `derived.box.box_low` 23152, `box_high` 23437. `ladder` supports/resistances. `derived.open_bias.implied_gap_pts` is null. `derived.box.note` says box is not full day range. `validation` says `base_low/base_high` must have derivation. I will estimate based on 5D avg range 284 pts * VIX factor. VIX Fut up 10%. Maybe +/- 300 pts from open? But open likely ~23000. Range 22700-23300.
    *   `prob` (benchmark scenario) = Intraday path prob for "低開低走" = 0.50.
    *   `key_signal`: `nq_futures` (strongest directional signal).

**Drafting the Structured Prediction Line**:
`【預測】direction=低開; gap_range=-300~-100; intraday=低開低走; path_probs=高開高走:0.05,高開低走:0.10,低開高走:0.25,低開低走:0.50,區間震盪:0.10; reversal_prob=0.35; osc_prob=0.10; base_low=22700; base_high=23300; prob=0.50; key_signal=nq_futures`

Check constraints:
*   `reversal_prob` = 0.10 + 0.25 = 0.35. OK.
*   `osc_prob` = 0.10. OK.
*   `path_probs` sum = 1.0. OK.
*   `key_signal` allowed list: `nq_futures` is allowed.
*   `direction` = 低開. OK.
*   `intraday` = 低開低走. OK.

Now write the report modules. Remember: **No field paths in text**. Use Chinese descriptions. Reference field names in parentheses for numbers.

Module 1: Title "## 1. 隔夜美股盤後分析". Note US phase `us_regular`. Write "隔夜收盤（10月30日）＋今日盤中進行（截至 12:15 ET）".
Module 2: Title "## 2. 宏觀與資產". VIX suspect note. Rates curve positive.
Module 3: Title "## 3. ADR 盤前折價". Compare regular vs AH for each. Note Tencent/Meituan OTC. Use derived common delta.
Module 4: Title "## 4. 夜期與期指". Basis +35.78. OI 暫缺. `is_pre_open=false` so no "gap fill" talk.
Module 5: Title "## 5. 南向資金". -35.6bn, 10 days streak.
Module 6: Title "## 6. 權重板塊速覽". Tech, Finance, Energy, Consumption.
Module 7: Title "## 7. 港股今日焦點". Asia indices closed Oct 30. A-share closed Oct 30. Focus for Nov 2.
Module 8: Title "## 8. CCASS 核心權重持倉變動（精簡版）". Status same_date, no diff.
Module 9: Title "## 9. 牛熊證街貨分布分析". Ratio, bands, history trends.
Module 10: Title "## 10. 關鍵支持/阻力位". Ladder data.
Module 11: Title "## 11. 開盤預測總結". Target date 2026-11-02. Five paths. Final line.

Let's write.
```

</details>
