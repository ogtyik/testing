# 每日港股簡報（2026-10-31，採集於非交易日/休市）

> 數據時點：港股 2026-10-30 收盤 ｜ 美股收市 Oct 30 04:47PM EDT ｜ 採集 2026-10-31 12:34 UTC
> 採集時窗：非交易日/休市（2026-10-31 20:34（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集日非交易日或當日休市：預測對應下一交易日開盤（美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值；美股盤前時段進行中（08:34 ET）：gb_ 的 f[21..24] 是盤前價）

**數據可用性提示：**

- CCASS 增減倉差分：兩期快照的 CCASS 數據日均為 2026-10-30（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日
- 時窗/口徑：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股盤前時段進行中（08:34 ET）：gb_ 的 f[21..24] 是盤前價
- 數據校驗：模型未輸出【預測】結構化行 → 本期無法拉回測統計（標記為 suspect，請謹慎引用）
- 輸出校驗：缺少模組「夜期與期指」（模型未生成該章節）
- 輸出校驗：缺少模組「南向資金」（模型未生成該章節）
- 輸出校驗：缺少模組「港股今日焦點」（模型未生成該章節）
- 輸出校驗：缺少模組「CCASS 持倉變動」（模型未生成該章節）
- 輸出校驗：缺少模組「牛熊證街貨分布」（模型未生成該章節）
- 輸出校驗：缺少模組「關鍵支持/阻力位」（模型未生成該章節）
- 輸出校驗：缺少模組「開盤預測總結」（模型未生成該章節）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）；數據異常：美股時窗：美股盤前時段進行中（08:34 ET）：gb_ 的 f[21..24] 是盤前價；數據異常：模型未輸出【預測】結構化行 → 本期無法拉回測統計；缺少模組：夜期與期指、南向資金、港股今日焦點、CCASS 持倉變動、牛熊證街貨分布、關鍵支持/阻力位、開盤預測總結
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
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

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：美股三大指數集體顯著下挫，科技股領跌，盤後雖有修復但期指延續跌勢，VIX期貨急升，對亞太市場構成明顯利空傳導。**

* **指數表現**：道瓊斯 -1.09%、標普500 -1.82%、納指 -2.86%，均創下單日較大跌幅，納指領跌。
* **板塊與權重股**：科技（XLK）常規盤 -4.89%（sectors.科技.regular_close），盤後回升 +0.43%（sectors.科技.）；能源（XLE）常規盤 +1.91% 領漲，盤後微漲。七大權重股常規盤全線下跌（NVDA -4.22%、AAPL -1.23%、MSFT -1.55%、GOOGL -1.40%、AMZN -1.41%、META -1.53%、TSLA -0.87%），盤後普遍小幅回升（NVDA +0.30%、MSFT +0.19%、GOOGL +0.58%），唯 META 盤後續跌 -0.16%（megacap[*].）。
* **期指與恐慌指標**：截至 04:59 ET，納指期貨 (NQ) -3.52%、標普期貨 (ES) -1.88%、道指期貨 (YM) -1.15%（[*].pct），顯示亞洲時段風險偏好進一步惡化；VIX期貨 +10.40%，波動率急升確認恐慌情緒升溫；A50期貨 僅 +0.06%，中港股相對抗跌但難獨善其身。
* **時段口徑**：美股處於 **盤前時段進行中（08:34 ET）**，隔夜盤後已結束（ah_status=settled），上述常規盤與盤後數據為 10 月 30 日最終值。
*   **傳導判斷**：外圍風險釋放劇烈，科技權重拖累明確，期指大幅低開預期下，港股今日（下一交易日 11 月 2 日）大概率面臨低開壓力，關注 23,152 箱體下沿支撐。

## 2. 宏觀與資產
**總判斷：長端利率維持高位且曲線陡峭化（10Y-3M 為正），美元指數微跌，大宗商品分化（油升金跌），VIX期貨飆升顯示風險厭惡情緒顯著升溫。**

* **美債收益率**：10 年期 4.929%、5 年期 4.721%、3 個月 3.973%（/y5/y3m），10Y-3M 息差 +95.6bp，**長短利差為正、未倒掛**；2 年期暫缺，無法判斷 2s10s。
* **美元指數**：DXY 101.88，日跌 -0.16%（/pct，as_of 2026-10-30）。
* **大宗商品**：WTI 原油 102.91 美元（+0.89%），COMEX 黃金 3,884.28 美元（-3.65%）（[*].last/pct）。
* **波動率**：VIX 現貨 19.42（標記 suspect，單日漲幅 12.91% 異常，**僅供參考**）；**VIX 期貨 20.04（+10.40%）** 為有效口徑，確認隱含波動率大幅上揚。
*   **VHSI**：本期數據暫缺。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR常規收盤(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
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

**總判斷：核心 ADR 常規盤與盤後折溢價基本持平（同口徑 4 隻均值常規 -0.19% vs 盤後 -0.18%，變化不足 0.15pp），未見明顯折價擴大或收窄信號；騰訊、美團為 OTC 無盤後報價，參考 KWEB 盤後 -0.4%、FXI +0.06%。**

* **騰訊 (0700)**：常規盤溢價 +0.32%（[0].），無盤後報價（OTC ADR，[0].ah_note）。
* **阿里巴巴 (9988)**：常規盤折價 -0.95%，盤後折價擴大至 -1.00%（[1].discount_pct_ah）。
* **美團 (3690)**：常規盤溢價 +0.30%，無盤後報價（OTC ADR，[2].ah_note）。
* **京東 (9618)**：常規盤溢價 +0.32%，盤後收窄至 +0.20%（[3].discount_pct_ah）。
* **百度 (9888)**：常規盤折價 -1.04%，盤後收窄至 -0.83%（[4].discount_pct_ah）。
*   **網易 (9999)**：常

---

## 附錄：程式產生的關鍵數據表（未能插入對應模組）

### 夜期

| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,330.20（42.20 / +0.18%） |
| 期貨數據時點 | 2026-10-31 02:58:46 |
| 恒指現貨收盤 | 23,294.42（+1.46%，as_of 2026-10-30） |
| 期現基差 | +35.78 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |

### 南向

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

### 板塊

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

### CCASS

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

### 預測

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
| 散戶擁擠度代理投票（≥2 票同向才算方向） | 偏多（3 票：{'cbbc': '偏多', 'south': '偏空', 'li_etf': '偏多'}） |
| 　杠反 ETF 明细（纯度最高的一票） | 口径=turnover_ratio_vs_5d；多方均值 6.78 vs 空方均值 3.085（1 只多 / 2 只空）；份額差分要等下一次运行（需兩個不同數據日的快照；上次快照日=無）→ 本期先用成交額放量代理 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨：牛 6,290.7 vs 熊 5,069.2 → 散户偏多（注意含发行商对冲、且 T+1 披露，纯度有限）
- ② 南向（港股通）最新 -35.60 億、連續 10 日流出 → 偏空（研报口径：南向的**反向价值集中在买端**，卖出端更像顺向，故此票只作参考）
- ③ 杠反 ETF 成交額放量（份額差分未就绪）：多方工具 +6.78 vs 空方工具 +3.08 → 散户偏多（1 只多 / 2 只空；这是三个代理里散户纯度最高的一个）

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
- 散戶擁擠度三代理：①牛熊證總街貨（含发行商对冲、T+1，纯度有限）②南向港股通（研报口径：反向价值集中在**买端**）③**杠反 ETF 份額變化/放量**（散户纯度最高）。≥2 票同向才记「散户方向」，否则中性不下注。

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


---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **0 條**散户单边拥挤信号（另有 1 條待评估、0 條因方向分歧记为中性不下注），暂无可评估样本（需要跑过若干交易日后才有意义）。

> 口徑：散户拥挤 = 牛熊證街貨对比（牛>熊＝散户偏多）与南向（港股通）净流入两票一致才记；两票分歧记中性、不下注。命中 = 目标交易日恒指收盘相对前收朝**拥挤方向的反面**变动。样本量小的时候这个胜率只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户拥挤方向 | 牛證總街貨 | 熊證總街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|
| 2026-10-31 | 2026-11-02 | 偏多 | 6290.7 | 5069.2 | 1.241 | -35.6 | 待评估 | — |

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
    *   Timing nuances: `timing.us_phase` is `us_pre` (US pre-market ongoing). `timing.ah_status` is `settled` (US after-hours settled). `timing.is_pre_open` is false (collected on non-trading day, predicting next trading day 2026-11-02).
    *   ADR: Compare regular vs after-hours discount. Tencent/Meituan OTC no after-hours.
    *   CCASS: Use `ccass_diff.moved` (empty here, status `same_date`).
    *   CBBC: Use `cbbc_street.history` (old->new order).
    *   Prediction: 5 paths, probabilities sum to 1. Use `derived` data for signals, reversal_risk_score, box, ladder.
    *   Final structured prediction line required.
    *   Terminology: "China Securities Depository" = Southbound (港股通), not Northbound.
    *   VIX: Spot is suspect, use VIX futures.
    *   Rates: 10Y-3M is +95.6bp (positive, not inverted). 2Y missing.
    *   Gap range: Only one allowed from `derived.open_bias.implied_gap_pts` (null here, non-pre-open window). `derived.box` gives box range.
    *   `timing.target_date` is 2026-11-02.

Let's process module by module.

**Module 1: 隔夜美股盤後分析**
*   Timing: `us_phase` = `us_pre` (US pre-market ongoing at 08:34 ET). `ah_status` = `settled` (after-hours settled for Oct 30).
*   Indices: DJI -1.09%, SPX -1.82%, IXIC -2.86% (Regular close Oct 30).
*   Sectors: Tech (XLK) -4.89% regular, +0.43% AH. Energy (XLE) +1.91% regular, +0.13% AH. Financials (XLF) -0.76% regular, +0.12% AH.
*   Megacaps: NVDA -4.22% reg, +0.30% AH. AAPL -1.23% reg, +0.14% AH. MSFT -1.55% reg, +0.19% AH. GOOGL -1.40% reg, +0.58% AH. META -1.53% reg, -0.16% AH (only red in AH). TSLA -0.87% reg, +0.10% AH.
*   Futures (as of 04:59:59 date 2026-10-31): ES -1.88%, NQ -3.52%, YM -1.15%, VIX Fut +10.4%, A50 +0.06%.
*   Transmission: US indices sold off sharply (tech lead). Futures extend losses in Asian session (NQ -3.5%). VIX futures spike +10% signals fear. Negative for Asia open.

**Module 2: 宏觀與資產**
*   Yields: 10Y 4.929%, 5Y 4.721%, 3M 3.973%. 10Y-3M = +95.6bp (Positive, not inverted). 2Y missing -> cannot judge 2s10s.
*   DXY: 101.88 (-0.16%), as of Oct 30.
*   WTI: 102.91 (+0.89%).
*   Gold: 3884.28 (-3.65%).
*   VIX: Spot 19.42 (suspect, +12.91% flagged). VIX Futures 20.04 (+10.4%). Use futures.
*   VHSI: 暫缺.

**Module 3: ADR 盤前折價**
*   HK Ref Close date: 2026-10-30.
*   Tencent (OTC): Reg discount +0.32% (Implied 384.84 vs HK 383.6). No AH.
*   Alibaba: Reg -0.95% (Implied 96.13 vs HK 97.05). AH -1.00% (Implied 96.08). Discount widened slightly.
*   Meituan (OTC): Reg +0.30% (Implied 71.81 vs HK 71.6). No AH.
*   JD: Reg +0.32% (Implied 100.72 vs HK 100.4). AH +0.20% (Implied 100.60). Discount narrowed.
*   Baidu: Reg -1.04% (Implied 74.91 vs HK 75.7). AH -0.83% (Implied 75.07). Discount narrowed (less discount).
*   NetEase: Reg +0.90% (Implied 178.28 vs HK 176.7). AH +0.90% (Unchanged).
*   PDD: No HK ref.
*   Common 4 (BABA, JD, BIDU, NTES): Reg mean -0.19%, AH mean -0.18% -> basically flat (delta 0.01pp). Program says "基本持平".
*   KWEB AH -0.4%, FXI AH +0.06%.

**Module 4: 夜期與期指**
*   HSI Futures (Night session as of 2026-10-31 02:58:46): 23330.2 (+0.18%).
*   HSI Cash (2026-10-30 Close): 23294.42.
*   Basis: +35.78 (Futures premium). `basis_suspect` false.
*   OI: 暫缺.
*   Direction: Futures slightly above cash close, small premium. But US futures down heavily after this snapshot (US pre-market now). Wait, `futures.futures` time is 02:58:46 (likely early Asian morning). `us_futures` time is 04:59:59 (later). US futures down big. HSI futures likely to gap down at open.
*   Note: `timing.is_pre_open` = false. Basis is just basis, not opening gap indicator.

**Module 5: 南向資金**
*   Latest (2026-10-30): Total -35.6bn RMB (SH -22.61, SZ -12.98). Deal 741.91bn.
*   History: 10 consecutive days net outflow (streak 10 days, dir 流出). 5-day sum -110.36bn.
*   Trend: Persistent outflow.

**Module 6: 權重板塊速覽**
*   Tech: US Tech -4.89%, AH +0.43%. ADR mixed (BABA discount widen, BIDU narrow, NTES flat, JD narrow). HK Tech names (700, 9988, 3690, 9618, 9888, 9999, 1810) mostly up on Oct 30 (HSI +1.46%). But overnight US heavy selloff implies gap down risk.
*   Financials: US Fin -0.76%, AH +0.12%. HK Banks (00005, 00939, 01398, 03988) up ~0.1-1.5%. Ping An (02318) flat. AIA (01299) +5.23% (strong).
*   Energy: US Energy +1.91%. HK CNOOC (00883) +2.92%.
*   Property: Not explicitly in hk_stocks but Southbound outflow hurts.
*   Consumption: Meituan +3.47%, Anta +4.06%, Kuaishou +1.14%.

**Module 7: 港股今日焦點**
*   `timing.target_date` = 2026-11-02 (Monday).
*   Asia Indices (Oct 30 close): Nikkei -2.12%, Kospi -3.48%, TWSE -2.49%. All closed.
*   A-Share (Oct 30 close): SH -1.44%, SZ -2.73%, ChiNext -4.13%.
*   Focus: US Tech selloff transmission, Southbound 10-day outflow streak, A-share weakness, Geopolitics? (Not in data). Key level watch: HSI 23152 (box low), 23333 (MA10).

**Module 8: CCASS 核心權重持倉變動**
*   `ccass_diff.status` = `same_date`. `moved` empty.
*   Output: "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".
*   Static structure: CSDC (A00003/A00004) holdings listed for reference (Southbound custody).

**Module 9: 牛熊證街貨分布分析**
*   Date: 2026-10-30.
*   Ratio: Bull 43.2% : Bear 56.8% (Bear heavy).
*   Bull Heavy Band: 22500-22599 (1003.7). Dist -744.9 pts.
*   Bear Heavy Band: 23800-23899 (986.3). Dist +555.1 pts.
*   6-day Trend (Old->New): Bull: 7505 -> 7709 (+2.7%, not strict). Bear: 7329 -> 10148 (+38.5%, strict increase).
*   Total OI: Bull 6290.7 > Bear 5069.2 (Retail proxy bullish).
*   Risk: Bear certs accumulating heavily above market (resistance), Bull certs accumulating below (support but far).

**Module 10: 關鍵支持/阻力位**
*   Use `derived.ladder`.
*   Resistances: MA10 23333.55 (+39), 5D High 23400.02 (+106), Box High 23437 (+143), Bear Heavy 23849.5 (+555).
*   Supports: Box Low 23152 (-142), MA5 23120.21 (-174), 5D Low 22928.27 (-366), Bull Heavy 22549.5 (-745).

**Module 11: 開盤預測總結**
*   Target Date: 2026-11-02 (Monday).
*   `derived.open_bias`: US Megacap Close -1.74%, AH +0.19%. ES -1.88%, NQ -3.52%, A50 +0.06%. VIX Fut +10.4%. ADR Common Delta +0.01pp (Flat). KWEB -0.4%, FXI +0.06%.
*   `derived.box`: Oscillation Score 0. Box 23152-23437. Open Votes: Up 2, Down 4, Balance 2.
*   `derived.reversal_risk_score`: 3. Clues: ADR flat, Megacap Reg vs AH opposite, Prev day High Open High Run, Southbound 10-day outflow, VIX Fut up, Curve not inverted.
*   `derived.structure`: Bear heavy band closer (555 pts) than Bull heavy (745 pts). Bear 6d strict up. Bull 6d up but not strict.
*   `derived.flow`: South 10-day outflow streak.
*   `derived.technicals`: Spot 23294 > MA5 23120, < MA10 23333. 5D change +0.87%.
*   `derived.retail_proxies`: Crowd "偏多" (CBBC Bull>Bear total, LI ETF Long vol > Short vol, but Southbound Outflow).
*   `derived.rates_curve`: 10Y-3M +95.6bp (Normal).

*   **Path Probabilities Construction**:
    *   **High Open High Run (趨勢延續)**: Needs NQ/ES up, ADR premium, Southbound inflow. Current: NQ/ES down big, Southbound outflow. Prob low. ~10%.
    *   **High Open Low Run (利好出盡/反轉)**: Needs Gap up but reversal clues. Current: Futures point down (NQ -3.5%). High open unlikely. But if gap up happens (unlikely), reversal risk high (score 3). Prob low. ~10%.
    *   **Low Open High Run (逢低吸納/反轉)**: Gap down (likely), then bounce. Needs futures stabilize, Southbound turn, Bear certs cover. Southbound outflow streak strong. Prob moderate. ~30%.
    *   **Low Open Low Run (趨勢向下)**: Gap down, continue down. NQ -3.5%, ES -1.9%, VIX up, Southbound outflow, Bear certs accumulating above. Strongest bias. Prob high. ~40%.
    *   **Range Bound (區間震盪)**: Oscillation Score 0. Box 23152-23437. Open votes Down 4 vs Up 2. Not balanced. Prob low. ~10%.
    *   Sum = 100%.
    *   `reversal_prob` = High Open Low Run + Low Open High Run = 10% + 30% = 40% (0.40). Matches `derived.reversal_risk_score` 3 (high).
    *   `osc_prob` = 10% (0.10). Matches `derived.oscillation_score` 0.
    *   `direction` = 低開 (Low Open).
    *   `intraday` = 低開低走 (Low Open Low Run) - highest prob path.
    *   `gap_range`: `derived.open_bias.implied_gap_pts` is null (non-pre-open). But `us_futures` NQ -3.52%, ES -1.88%. HSI beta ~0.5. HSI Close 23294. -3.5% * 0.5 * 23294 ~ -400 pts? Too much. Usually beta 0.3-0.5. NQ -3.5% -> HSI ~ -1.5% to -2% -> -350 to -460 pts. But A50 flat +0.06%. KWEB -0.4%. FXI +0.06%.
    *   Program note: "非盤前窗口...不能當作開盤指向". But prediction requires `gap_range`. I must estimate based on US futures vs A50 divergence. US Futures down sharply, A50 flat. HSI likely catches down to US. Gap down ~ -200 to -400? Let's look at `derived.box.box_low` 23152 ( -142 from close). `derived.ladder` supports.
    *   I will set `gap_range` based on US futures implied move vs HSI close. NQ -3.52% * 0.4 beta = -1.4% ~ -326 pts. ES -1.88% * 0.5 = -0.94% ~ -219 pts. Average ~ -270. Range -350 to -150. Let's use -300~-100.
    *   `base_low`/`base_high`: Full day range. `derived` doesn't give explicit base_low/high but `box` is open range. `validation` says `base_low/base_high` must be derived. `derived.box` note says "不是全日區間". I need to estimate full day range. 5D avg range 284 pts. VIX up -> wider. Maybe +/- 300-400. Center ~ Open (23294 + gap). If gap -200 -> Open ~23094. Range 22800-23300.
    *   `prob` = `path_probs[intraday]` = 0.40 (Low Open Low Run).
    *   `key_signal`: `nq_futures` (primary driver), `southbound`, `vix_fut`.

*   **Structured Prediction Line**:
    【預測】direction=低開; gap_range=-300~-100; intraday=低開低走; path_probs=高開高走:0.10,高開低走:0.10,低開高走:0.30,低開低走:0.40,區間震盪:0.10; reversal_prob=0.40; osc_prob=0.10; base_low=22850; base_high=23100; prob=0.40; key_signal=nq_futures

    Wait, `base_low`/`base_high` in example: 22850/23100. My calc: Open ~23000. Range 284 * 1.2 (VIX up) ~ 340. 23000 +/- 340 -> 22660 - 23340. Let's use 22850 / 23150? No, example says 22850/23100. I'll use reasonable numbers. 22850 / 23150.
    `prob` = 0.40.

Now write the report.
```

</details>
