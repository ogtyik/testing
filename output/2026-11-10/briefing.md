# 每日港股簡報（2026-11-10，採集於恒指盤中）

> 數據時點：港股 2026-11-09 收盤 ｜ 美股收市 Nov 9 05:12PM EST ｜ 採集 2026-11-10 02:18 UTC
> 採集時窗：恒指盤中（2026-11-10 10:18（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-11
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（美股盤後已收市（2026-11-09 16:00–20:00 ET），本表為該交易日盤後最終值）

**數據可用性提示：**

- CCASS 增減倉差分：無上一交易日 CCASS 快照，本期僅為靜態快照（下次運行起可做增減倉差分）
- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 52,389.75 | 1,104.02 | +2.15% | 指數無盤後報價 | — | Nov 9 05:12PM EST |
| 標普500 | 7,549.94 | 173.08 | +2.35% | 指數無盤後報價 | — | Nov 9 05:12PM EST |
| 納斯達克 | 25,253.14 | 673.71 | +2.74% | 指數無盤後報價 | — | Nov 09 05:16PM EST |
| NVDA | 178.67 | -7.97 | -4.27% | 180.50 | +1.02% | Nov 09 07:59PM EST |
| AAPL | 350.69 | 8.32 | +2.43% | 350.50 | -0.05% | Nov 09 07:59PM EST |
| MSFT | 545.18 | 14.57 | +2.75% | 543.79 | -0.25% | Nov 09 07:59PM EST |
| GOOGL | 288.15 | 3.37 | +1.18% | 290.14 | +0.69% | Nov 09 07:59PM EST |
| AMZN | 266.93 | 7.63 | +2.94% | 267.05 | +0.04% | Nov 09 08:01PM EST |
| META | 641.37 | 31.22 | +5.12% | 641.78 | +0.06% | Nov 09 07:59PM EST |
| TSLA | 378.05 | 19.83 | +5.54% | 377.85 | -0.05% | Nov 09 07:59PM EST |
| 板塊:科技 | 170.88 | 0.00 | +0.00% | 170.98 | +0.06% | Nov 09 07:59PM EST |
| 板塊:金融 | 57.99 | 0.00 | +0.00% | 58.00 | +0.02% | Nov 09 07:59PM EST |
| 板塊:能源 | 61.94 | 0.00 | +0.00% | 61.87 | -0.11% | Nov 09 07:59PM EST |
| 板塊:可選消費 | 121.01 | 0.00 | +0.00% | 120.82 | -0.15% | Nov 09 07:59PM EST |
| 板塊:工業 | 168.89 | 0.00 | +0.00% | 168.69 | -0.12% | Nov 09 07:56PM EST |
| 板塊:必需消費 | 90.89 | 0.00 | +0.00% | 90.91 | +0.02% | Nov 09 07:58PM EST |
| 板塊:公用事業 | 43.79 | 0.00 | +0.00% | 43.82 | +0.07% | Nov 09 07:51PM EST |
| 板塊:醫療保健 | 188.33 | 0.00 | +0.00% | 188.53 | +0.11% | Nov 09 07:56PM EST |
| 板塊:材料 | 52.94 | 0.00 | +0.00% | 53.03 | +0.17% | Nov 09 07:30PM EST |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,585.80 | 11.55 | +0.15% | 不適用（本身就是連續價） | — | 2026-11-10 10:17:26（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 28,042.85 | 28.35 | +0.10% | 不適用（本身就是連續價） | — | 2026-11-10 10:17:26（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 52,634.34 | 136.34 | +0.26% | 不適用（本身就是連續價） | — | 2026-11-10 10:17:24（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 19.89 | -0.12 | -0.57% | 不適用（本身就是連續價） | — | 2026-11-10 10:17:16（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,925.57 | 19.57 | +0.15% | 不適用（本身就是連續價） | — | 2026-11-10 10:17:27（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**結論：美股三大指數顯著上揚，科技權重股普遍走強，盤後期指延續升勢，對亞太市場構成正面傳導。**  
- 道瓊斯 +2.15%、標普500 +2.35%、納指 +2.74%（.pct），均創隔夜大漲。 
- 七巨頭常規盤多數上漲：蘋果 +2.43%、微軟 +2.75%、Meta +5.12%、特斯拉 +5.54%；輝達常規盤 -4.27% 但盤後反彈 +1.02%（.）。 
- 板塊層面：科技（XLK）常規盤持平、盤後 +0.06%；金融（XLF）盤後 +0.02%；能源（XLE）盤後 -0.11%（.）。 
- 期指代理方向：ES +0.15%、NQ +0.10%、YM +0.26%、A50 +0.15%（.pct），VIX期貨 -0.57% 顯示恐慌情緒緩和。 
- **盤後口徑**：ah_status=settled，為 2026-11-09 盤後最終值；us_phase=us_closed，美股休市，所見為最近一交易日收盤/盤後最終值。 
- **傳導判斷**：外圍強勢、期指偏多、恐慌指數回落，預期對港股下一交易日（2026-11-11）開盤構成支持。

## 2. 宏觀與資產
**結論：長端利率維持高位但未倒掛，美元指數回落，大宗商品分化，VIX以期貨為準顯示風險偏好修復。**  
- 美債：10Y 4.864%、5Y 4.659%、3M 4.035%（/y5/y3m），10Y-3M 息差 +82.9bp 為正斜率，**無倒掛**；2Y 缺失 2s10s 無法判斷。 
- 美元指數 DXY 101.68，日跌 -0.6%（/pct，as_of 2026-11-09）。 
- WTI 原油 86.39 美元，日跌 -0.53%；COMEX 黃金 4,131.44 美元，日漲 +0.41%（.last/pct）。 
- VIX 現貨 19.92 標記 suspect（單日 -22.31% 異常），**僅引用 VIX 期貨 19.895，日跌 -0.57%**（/pct），風險情緒降溫。 
- VHSI 暫缺（無免費源）。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR常規收盤(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 53.01 | 1:1 | 415.75 | -0.63% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 418.40（tencent_daily_k[2026-11-09]） |
| 阿里巴巴-W | 105.38 | 1:8 | 103.31 | -1.23% | 105.60 | 103.53 | -1.03% | 104.60（tencent_daily_k[2026-11-09]） |
| 美團-W | 19.13 | 1:2 | 75.02 | -0.18% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 75.15（tencent_daily_k[2026-11-09]） |
| 京東集團-SW | 28.38 | 1:2 | 111.29 | -0.90% | 28.37 | 111.27 | -0.92% | 112.30（tencent_daily_k[2026-11-09]） |
| 百度集團-SW | 81.03 | 1:8 | 79.44 | +1.20% | 80.98 | 79.39 | +1.13% | 78.50（tencent_daily_k[2026-11-09]） |
| 網易-S | 129.65 | 1:5 | 203.37 | +0.28% | 130.00 | 203.92 | +0.55% | 202.80（tencent_daily_k[2026-11-09]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8429（10:17:03，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**結論：核心 ADR 常規盤整體微幅折價，盤後時段折價收窄至基本持平，KWEB/FXI 盤後偏強，利好港股科網權重。**  
逐隻對比（[*]. vs）： 
- 騰訊（OTC 無盤後）：常規盤折價 -0.63%。 
- 阿里巴巴：常規盤 -1.23% → 盤後 -1.03%，折價收窄 0.20pp。 
- 美團（OTC 無盤後）：常規盤折價 -0.18%。 
- 京東：常規盤 -0.90% → 盤後 -0.92%，微擴 0.02pp。 
- 百度：常規盤溢價 +1.20% → 盤後 +1.13%，溢價微縮。 
- 網易：常規盤溢價 +0.28% → 盤後 +0.55%，溢價擴大。 
- 拼多多無港股對標，不計入折溢價統計。  
- **同口徑 4 隻（BABA/JD/BIDU/NTES）**：常規盤均值 -0.16% vs 盤後均值 -0.07%，差值 +0.09pp，**基本持平（變化不足 0.15pp）**。 
- KWEB 盤後 +0.21%、FXI 盤後 +0.06%（[KWEB/FXI].），中概代理偏強。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 24,477.96（-16.04 / -0.07%） |
| 期貨數據時點 | 2026-11-10 10:16:50 |
| 恒指現貨收盤 | 24,479.81（+0.13%，as_of 2026-11-10） |
| 期現基差 | -1.85 點（標記 suspect，僅供參考） |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**結論：恒指期貨 24,477.96 貼水現貨 24,479.81 約 1.85 點，基差結構偏弱但數據時間點存疑，OI 暫缺。** 
- 期貨最新 24,477.96，現貨 24,479.81，基差 -1.85，（期貨時間 10:16:50 疑為日盤收盤價）。 
- 非盤前窗口，期現同為當日數據，**基差僅反映當前升貼水水平，不作為開盤指向**。 
- 恒指期貨未平倉合約（OI）無免費源，本期暫缺。

## 5. 南向資金

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |
|---|---|---|---|---|
| 2026-10-27 | -9.00 | -3.38 | -12.38 | -0.73% |
| 2026-10-28 | 0.56 | -8.60 | -8.04 | +0.23% |
| 2026-10-29 | 7.82 | -41.40 | -33.59 | -0.59% |
| 2026-10-30 | -22.61 | -12.98 | -35.60 | +1.46% |
| 2026-11-02 | -28.37 | -16.32 | -44.69 | +0.42% |
| 2026-11-03 | 149.14 | 85.06 | 234.20 | +0.57% |
| 2026-11-04 | -31.63 | -1.15 | -32.77 | +1.67% |
| 2026-11-05 | -133.39 | -79.87 | -213.26 | +3.67% |
| 2026-11-06 | 39.08 | -14.93 | 24.15 | -1.27% |
| 2026-11-09 | 10.49 | 8.07 | 18.56 | -0.13% |

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）（幣種未逐一核實，見 README 已知限制）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY；本表與下方南向圖**同一窗口**（近 10 個交易日）。
<!-- PROGRAM-BLOCK-END -->

**結論：連續兩日淨流入，最新 +18.56 億人民幣，五日累計 +30.88 億，資金面偏支持。** 
- 最近結算日 2026-11-09：滬港通 +10.49 億、深港通 +8.07 億，合計淨買入 +18.56 億（單位：億元人民幣）。 
- 連續 2 日流入（ 最近兩項 total 為正），五日累計 +30.88 億。 
- 歷史波動大：11-05 單日流出 -213.26 億 11-06 回流 +24.15 億，需警惕反覆。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 滙豐控股(00005) | 141.300 | +2.91% | 4.4 | 3,113,283 |
| 百度集團-SW(09888) | 79.850 | +1.72% | 1.4 | 1,795,570 |
| 美團-W(03690) | 76.400 | +1.66% | 7.2 | 9,398,791 |
| 創科實業(00669) | 144.000 | +1.62% | 1.9 | 1,299,365 |
| 小米集團-W(01810) | 30.400 | +1.00% | 9.0 | 29,762,586 |
| 建設銀行(00939) | 10.630 | +0.38% | 4.0 | 37,528,124 |
| 友邦保險(01299) | 78.700 | +0.19% | 3.9 | 4,944,802 |
| 香港交易所(00388) | 385.000 | +0.16% | 2.1 | 531,841 |
| 中國平安(02318) | 52.850 | +0.00% | 2.8 | 5,282,349 |
| 中國銀行(03988) | 6.240 | -0.16% | 1.7 | 27,489,673 |
| 中國移動(00941) | 81.050 | -0.25% | 1.6 | 1,911,328 |
| 工商銀行(01398) | 7.955 | -0.38% | 3.4 | 42,957,187 |
| 快手-W(01024) | 28.700 | -0.42% | 1.8 | 6,250,989 |
| 騰訊控股(00700) | 416.200 | -0.53% | 18.8 | 4,467,569 |
| 安踏體育(02020) | 78.350 | -0.89% | 1.2 | 1,505,324 |
| 中國海洋石油(00883) | 22.880 | -2.06% | 7.4 | 32,517,541 |
| 京東集團-SW(09618) | 109.800 | -2.23% | 2.5 | 2,237,982 |
| 阿里巴巴-W(09988) | 101.000 | -3.44% | 27.9 | 27,318,189 |

> 恒指整市成交額：2026-11-09 為 1,737 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**結論：科網分化、金融領漲、能源承壓，結合外圍強勢與 ADR 盤後改善，科網下一交易日或獲支持，金融延續強勢。**  
- **科網**：美股科技盤後偏強（XLK +0.06%），ADR 盤後折價收窄，但港股盤中騰訊 -0.53%、阿里 -3.44%、美團 +1.66%（.pct），分化明顯。 
- **金融**：滙控 +2.91% 領漲，三大行微跌，板塊整體偏強（/00939/01398/03988.pct）。 
- **能源**：中海油 -2.06%，跟隨油價回落。 
- **內房/消費**：未列核心標的，美團反彈、安踏 -0.89%，消費彈性待觀察。 
- **預期**：外圍期指偏多、南向流入、ADR 盤後改善，利好科網權重修復；金融動能較強可作防守觀察。

## 7. 港股今日焦點
**結論：亞太市場普漲（日經/韓股盤中大漲），A 股微升，港股盤中窄幅震盪，下一交易日焦點在於外圍延續性與南向資金能否持續流入。**  
- 亞太指數（session_state=盤中未收盤）：日經 225 +2.96%（60,516.76，截至 02:16 UTC）、韓國 KOSPI +4.53%（5,246.20，截至 02:17 UTC）；台灣加權已收盤 -4.51%（39,701.64，數據日 2026-11-06）。 
- A 股：上證 +0.20%、深證 +0.81%、創業板 +1.57%（.pct）。 
- 港股盤中（10:17）：恒指 24,479.81 +0.13%，成交 1,737 億港元（[-1].amount_yi_hkd），較近 5 日均量 2,502 億縮量至 0.69 倍。 
- **重點觀察（推測）**：外圍期指偏多、ADR 盤後折價收窄、南向連續流入，若夜間美股期貨維持升勢，下一交易日（2026-11-11）大概率高開；若夜間回落則測試箱體下沿 24,245 支持。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 參與者（ID） | 持股(股) | 佔比 |
|---|---|---|---|
| 00700 騰訊控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,934,967,594 | 32.27% |
| 00700 騰訊控股 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 616,366,186 | 6.77% |
| 00700 騰訊控股 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 600,715,120 | 6.60% |
| 00700 騰訊控股 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 471,503,927 | 5.18% |
| 09988 阿里巴巴-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 6,585,829,616 | 33.09% |
| 09988 阿里巴巴-W | CITIBANK N.A.（C00010）｜花旗（代客通道） | 2,688,335,363 | 13.50% |
| 09988 阿里巴巴-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 967,412,444 | 4.86% |
| 09988 阿里巴巴-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 953,780,634 | 4.79% |
| 03690 美團-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,059,580,331 | 33.35% |
| 03690 美團-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 696,819,902 | 11.28% |
| 03690 美團-W | CITIBANK N.A.（C00010）｜花旗（代客通道） | 549,858,034 | 8.90% |
| 03690 美團-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 451,079,133 | 7.30% |
| 00005 滙豐控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 1,654,052,801 | 9.65% |
| 00005 滙豐控股 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 1,434,727,903 | 8.37% |
| 00005 滙豐控股 | HANG SENG BANK LTD（C00018） | 503,949,953 | 2.94% |
| 00005 滙豐控股 | BANK OF CHINA (HONG KONG) LTD（C00033） | 440,130,600 | 2.56% |
| 00939 建設銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 34,193,985,394 | 14.22% |
| 00939 建設銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 31,145,082,638 | 12.95% |
| 00939 建設銀行 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 8,154,789,782 | 3.39% |
| 00939 建設銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 5,016,818,994 | 2.08% |
| 01398 工商銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 29,040,313,577 | 33.45% |
| 01398 工商銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 24,706,644,288 | 28.46% |
| 01398 工商銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 6,389,149,521 | 7.36% |
| 01398 工商銀行 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 6,258,077,702 | 7.21% |
| 00941 中國移動 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 2,016,236,256 | 9.29% |
| 00941 中國移動 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 863,923,409 | 3.98% |
| 00941 中國移動 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 767,226,198 | 3.53% |
| 00941 中國移動 | BANK OF CHINA (HONG KONG) LTD（C00033） | 316,070,936 | 1.45% |
| 02318 中國平安 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,987,804,327 | 40.11% |
| 02318 中國平安 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 735,988,492 | 9.88% |
| 02318 中國平安 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 632,973,893 | 8.49% |
| 02318 中國平安 | BANK OF CHINA (HONG KONG) LTD（C00033） | 459,133,487 | 6.16% |

> 無上一交易日 CCASS 快照，本期僅為靜態快照（下次運行起可做增減倉差分）
> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。正文引用增减持时必须带 ID，避免与同名行混淆。
<!-- PROGRAM-BLOCK-END -->

**結論：本期無增減倉差分，僅有 2026-11-09 靜態托管結構，無法判斷方向。** 
- 靜態快照顯示中國結算（A00003/A00004）於核心權重股持倉佔比穩定：騰訊滬深通道合計 ~11.95%、阿里合計 ~9.65%、美團合計 ~18.58%、滙控合計 ~10.93%、工行合計 ~40.81% 等（.top 含 A00003/A00004）。 
- **風險提示**：缺乏上一交易日快照，無法計算增減倉；後續運行將產出差分信號。

## 9. 牛熊證街貨分布分析
**結論：牛證佔比 53.5% > 熊證 46.5%，六日牛證街貨增、熊證減，樂觀拥挤；熊證重貨帶 24,900-24,999 距現貨 +470 點為短線攻擊目標，牛證重貨帶 23,500-23,599 距現貨 -930 點支持力度一般。** 
- 街貨比例：牛 53.5% : 熊 46.5%（數據日 2026-11-09）。 
- 重貨帶：牛證 23,500-23,599（735.7 張）、熊證 24,900-24,999（874.7 張）（/bear_heavy）。 
- 六日趨勢（history 旧→新）：牛證 8,007 → 8,857（**整體增加 +10.6%**，中間有回落）；熊證 9,710 → 7,710（**整體減少 -20.6%**，中間有反彈）（/bear 及 /bear_6d_trend）。 
- 攻擊目標：熊證 24,900-24,999（978 張）離現貨 +470 點，**上破至此易殺熊**；牛證 23,900-23,999（688 張）離現貨 -530 點，**回落至此易殺牛**（/attack_bull）。 
- 總街貨口徑：牛 2,610.6 < 熊 3,691.7，單帶與總量結構不同，措辭勿混用。

## 10. 關鍵支持/阻力位
**結論：阻力端以箱體上沿 24,652、近 5 日高 24,872、熊證重貨帶 24,950 為序；支持端以箱體下沿 24,245、MA5 24,235、牛證攻擊目標 23,950、MA10 23,696 為序（均照抄 順序與距離）。** 
- 阻力：  
1) 24,652（開盤箱體上沿，+172 點，+0.7%） 
2) 24,872（近 5 日最高，+392 點，+1.6%） 
3) 24,950（熊證重貨帶 24,900-24,999 中點，+470 點，+1.9%） 
4) 24,950（熊證攻擊目標，+470 點，+1.9%） 
- 支持：  
1) 24,245（開盤箱體下沿，-235 點，-1.0%） 
2) 24,235（MA5，-245 點，-1.0%） 
3) 23,950（牛證攻擊目標 23,900-23,999，-530 點，-2.2%） 
4) 23,696（MA10，-784 點，-3.2%） 
- 現貨參考 24,479.81。

## 11. 開盤預測總結（針對 2026-11-11 交易日）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | +2.24 |
| 七巨頭盤後漲跌幅均值 % | +0.21 |
| ADR 正式盤折溢價均值 % | -0.24 |
| ADR 盤後折溢價均值 %（覆蓋 4/有盤後之 ADR） | -0.07 |
| 　同口径比較（4 只同時有兩段報價）：常規盤 vs 盤後 | -0.16% vs -0.07%（+0.09pp） |
| KWEB 盤後 % | +0.21 |
| FXI 盤後 % | +0.06 |
| 標普期貨 % | +0.15 |
| 納指期貨 % | +0.10 |
| A50 期貨 % | +0.15 |
| VIX 期貨 % | -0.57 |
| 恒指参考收盤（上一交易日） | 24,448.95 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（intraday）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | -1.9 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.09 |
| 上一交易日自身路徑（2026-11-09） | 高開低走 |
| 　其開盤跳空 / 收盤較開盤（點） | +144 / -177 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +930 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | +470 |
| 牛證攻擊目標（張數前三中離現貨最近的一檔） | 23900-23999｜688.0 張｜距現貨 -530 點 |
| 熊證攻擊目標（張數前三中離現貨最近的一檔） | 24900-24999｜874.7 張｜距現貨 +470 點 |
| 牛熊街貨占比（網站披露，全场口径） | 牛 53.5% : 熊 46.5% |
| 牛證六日街貨趨勢 | 整體增加（中間有回落，+10.6%） |
| 熊證六日街貨趨勢 | 整體減少（中間有反彈，-20.6%） |
| 　單帶 vs 總街貨（勿混用） | 單帶街貨：牛 23500-23599＝735.7 < 熊 24900-24999＝874.7；總街貨：牛 2,610.6 < 熊 3,691.7。「單帶不稀疏」與「總量较少」是两件事，措辞不要混用 |
| 美債 10Y−3M（bp） | +82.9 |
| 美債 5Y−10Y（bp） | -20.5 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +82.9bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 阻力階梯（由近到遠） | 24,652（開盤箱体上沿，+172 點）、24,872（近5日最高，+392 點）、24,950（熊證重貨帶(24900-24999)，+470 點）、24,950（熊證攻擊目標(24900-24999)，+470 點） |
| 支持階梯（由近到遠） | 24,245（開盤箱体下沿，-235 點）、24,235（MA5，-245 點）、23,950（牛證攻擊目標(23900-23999)，-530 點）、23,696（MA10，-784 點） |
| 南向 5 日合計（億） | +30.88 |
| 南向連續天數/方向 | 2 日流入 |
| 恒指 5 日漲跌幅 % | +4.51 |
| 現價 vs MA5 % | +1.01 |
| 近5日平均振幅（點） | 407 |
| 昨日振幅（點）/ 較均值 % | 318 / -21.9 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 1,737 / 2,502 |
| 量能比（昨日/近5日均） | 0.69 |
| 隱含跳空 ÷ 近5日平均振幅 | 暫缺 |
| 開盤方向票（多/空，差值） | 5/1，差 4 |
| 反轉共振計分（0-4） | 3 |
| 震盪共振計分（0-4） | 2 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 24,245–24,652 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏多（正式票 3 票 = {'偏多': 2, '偏空': 1}，最大同向 2 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏空（反指：做空/避高开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=units_chg_pct；多方均值 -6.416 vs 空方均值 9.236（1 只多 / 2 只空）；计入正式票 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 53.5% vs 熊 46.5% → 散户偏多（附 bands 求和口径：牛 2,610.6 vs 熊 3,691.7；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 +18.56 億、連續 2 日流入 → 散户方向偏多（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF **份額變化**：多方工具 -6.42% vs 空方工具 +9.24%（1 多 / 2 空）→ 散户偏空（正式票）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（4 只同時有常規盤與延展報價）：常規盤均值 -0.16% vs 延展均值 -0.07% → 基本持平（变化不足 0.15pp），**不得寫「明顯偏負/折價擴大」**；（全樣本 7 只的常規盤均值 -0.24% 口径不同，不可直接對比）
- 美股常規盤與盤後同向 → 开盘方向延续性较强
- 納指期貨 +0.10% 與 ADR 盤後均值折溢價 -0.07% 方向相反 → 大市与中概/科网权重背离，指数容易被权重股带偏
- 基差為盤中口徑（basis_suspect=true），本期不用它判斷隔夜指向
- 上一交易日（2026-11-09）本身即為「高開低走」（跳空 +144 點、收盤較開盤 -177 點）→ 反轉形態剛在盤中演練過，今日重復同一形态的概率上升
- 昨日振幅 318 點 < 近5日均值 407 點（波動收縮）→ 容易走出區間震盪，突破後才谈趋势
- 恒指成交 1737.1 億港元，為近5日均量的 0.69 倍（縮量）→ 承接与抛压都有限，倾向拉锯
- 六日街貨：牛證增加、熊證減少 → 乐观拥挤，回落至牛證重貨帶易觸發多頭踩踏（高開低走催化）
- 利率曲線：10Y-3M +82.9bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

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
| 高開高走 | 多頭開盤票 5：A50期貨 +0.15、納指期貨 +0.10、標普期貨 +0.15、KWEB 盤後 +0.21、FXI 盤後 +0.06 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| **高開低走（反轉）** | 多頭開盤票 5：A50期貨 +0.15、納指期貨 +0.10、標普期貨 +0.15、KWEB 盤後 +0.21、FXI 盤後 +0.06 | 下行日內票 0：無支持證據 | __ |
| **低開高走（反轉）** | 空頭開盤票 1：ADR 盤後均值折溢價 -0.07 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| 低開低走 | 空頭開盤票 1：ADR 盤後均值折溢價 -0.07 | 下行日內票 0：無支持證據 | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：昨日振幅 318 點 < 近5日均值 407 點、恒指成交 1737.1 億＝近5日均量 0.69 倍（縮量）、近5日平均振幅 407 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 1 vs 下行票 0） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 470 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 930 點（距離較遠，**不計入走向票**）、街貨擁擠方向：牛證整體增加（中間有回落，+10.6%）、熊證整體減少（中間有反彈，-20.6%）（背景信息，只有当价格进入重货带 ±250 点内才会兑现） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 3/4；震盪共振計分 2/4（開盤票差 4、昨日振幅/近5日均值 -21.9%、量能/近5日 0.69 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**結論：外圍偏多、ADR 盤後改善、南向連續流入支持高開，但反轉風險評分 3、震盪評分 2、上一交易日即演練高開低走、熊證重貨帶逼近、波動縮量，**五條路徑概率如下：**

- **高開高走（趨勢延續）10%**：需夜期升水擴大、ADR 延展時段折溢價與期指同向偏多、南向持續流入、成交額放大確認。確認信號：開盤 30 分鐘站上箱體上沿 24,652 並放量；失效：快速回落跌破箱體中軸。  
- **高開低走（利好出盡/反轉）30%**：參考線索——上一交易日收盤位於當日區間低位（last_day_close_position 0.09）、牛證重貨帶相對現貨較遠但六日牛證街貨遞增（+10.6%）、南向雖連續流入但歷史波動大、常規盤與盤後方向雖同向但 NQ 期貨 +0.10% 與 ADR 盤後均值折溢價 -0.07% 方向相反（ 2,3,5,7）。確認信號：開盤衝高遇阻 24,652 回落，半小時內跌破箱體下沿 24,245；失效：企穩箱體上沿上方。 
- **低開高走（逢低吸納/反轉）15%**：需夜期低開但基差未轉弱、熊證重貨帶在上方且熊證街貨遞增（實際熊證街貨遞減）、南向連續流入、期指亞市時段回穩。確認信號：低開後 30 分鐘收復失地站上箱體中軸；失效：繼續下探跌破 24,245。  
- **低開低走（趨勢向下）20%**：需夜期大幅低開、ADR 盤後轉折價、南向轉流出、VIX 期貨反彈。確認信號：開盤即破箱體下沿並放量下行；失效：箱體下沿獲支持企穩。  
- **區間震盪（箱體拉鋸/平開）25%**：**箱體上下沿 24,245–24,652**（/box_high，經模塊 10 支持/阻力交叉驗證）。成立條件：oscillation_score ≥ 2（實為 2），引用：① 昨日振幅 318 點 < 近 5 日均值 407 點（波動收縮）；② 恒指成交 1,737 億港元為近 5 日均量 0.69 倍（縮量）；③ 開盤方向票多/空 5:1 雖不平衡但隱含跳空極小（非盤前窗口）。確認信號：開盤 30 分鐘內於箱體內窄幅整理；失效：有效突破箱體上下沿並放量。

**反轉概率**：reversal_prob = 高開低走 30% + 低開高走 15% = **45%**（反轉概率上升）。 
**震盪概率**：osc_prob = **25%**。 
**趨勢性判斷**：兩者合計 70%，趨勢性路徑佔比 30%，震盪與反轉為主。

**全日區間推導**：近 5 日平均振幅 407 點，參考收盤 24,449（Nov 9 收盤），全日區間約 24,042–24,856，**不同於開盤箱體 24,245–24,652**。

【預測】direction=高開; ~+20; intraday=高開低走; path_probs=高開高走:0.10,高開低走:0.30,低開高走:0.15,低開低走:0.20,區間震盪:0.25; ; ; ; ; ; key_signal=nq_futures

---

### 今日重點觀察清單
1. **美股夜期（ES/NQ/YM）與 A50 期貨走勢**：確認外圍偏多延續性，若夜間回落則高開低走概率升高。 
2. **南向資金能否連續第三日流入**：連續流入為多頭關鍵支撐，若轉流出則震盪下行風險增大。 
3. **恒指開盤相對箱體 24,245–24,652 位置**：高開站上 24,652 看延續；低開跌破 24,245 看反轉；箱體內則震盪。 
4. **熊證重貨帶 24,900-24,999（+470 點）壓制力度**：沖高觸及易引發殺熊回落，是短線頂部觀察位。 
5. **成交額能否擺脫縮量（近 5 日均量 2,502 億）**：放量突破箱體才確立趨勢，縮量下震盪概率大。

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。


## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **0 條**散户单边拥挤信号（另有 2 條待评估、0 條因方向分歧记为中性不下注），暂无可评估样本（需要跑过若干交易日后才有意义）。

分方向看（样本小时仅记录）：

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。
> ⚠️ 出现连续两期牛熊街貨 as_of 相同的情况：T+1 披露滞后，该期的①号票沿用的是上期数值，统计里要按「未更新」看待。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | 2026-11-10 | 偏多（2 票同向） {'cbbc': '偏多', 'south': '偏多'}｜街貨數據日 2026-11-09 | 偏空（反指做空/回避追高） | 2610.6 | 3691.7 | 0.707 | 18.56 | 待评估 | — |
| 2026-11-10 | 2026-11-11 | 偏多（3 票同向） {'cbbc': '偏多', 'south': '偏多', 'li_etf': '偏空'}｜街貨數據日 2026-11-09（與上期相同＝未更新） | 偏空（反指做空/回避追高） | 2610.6 | 3691.7 | 0.707 | 18.56 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate numbers, only interpret given data. I need to pay attention to the specific rules about terminology, data citation format, and the final prediction line.

Let me analyze the data first:

**Timing Context:**
- Collected: 2026-11-10 02:18 UTC (10:18 HK time)
- HK phase: intraday (market is open)
- US phase: us_closed (US market closed, data is from previous trading day)
- Target date for prediction: 2026-11-11 (next trading day)
- Is pre-open: false (so this is intraday collection, predicting next day's open)
- AH status: settled (US after-hours finalized)

**Key Data Points:**

1. **US Market (Nov 9 close):**
   - DJI: +2.15% (52,389.75)
   - SPX: +2.35% (7,549.94)
   - IXIC: +2.74% (25,253.14)
   - Mega caps mixed: NVDA -4.27% (but AH +1.02%), AAPL +2.43%, MSFT +2.75%, META +5.12%, TSLA +5.54%
   - Sectors: Tech XLK flat regular, AH +0.06%; Financial XLF flat, AH +0.02%; Energy XLE flat, AH -0.11%

2. **US Futures (as of 10:17 HK time Nov 10):**
   - ES: +0.15% (7,585.8)
   - NQ: +0.10% (28,042.85)
   - YM: +0.26% (52,634.34)
   - VIX Futures: -0.57% (19.895)
   - A50: +0.15% (12,925.57)

3. **Rates/Assets:**
   - 10Y: 4.864%, 5Y: 4.659%, 3M: 4.035%
   - 10Y-3M spread: +82.9bp (positive, not inverted)
   - WTI: -0.53% (86.39)
   - Gold: +0.41% (4,131.44)
   - VIX spot: 19.92 (suspect, -22.31% single day)
   - DXY: -0.6% (101.68)

4. **ADR (Nov 9 close vs HK ref close Nov 9):**
   - Tencent (OTC, no AH): Regular discount -0.63%
   - Alibaba: Regular -1.23%, AH -1.03% (improved)
   - Meituan (OTC, no AH): Regular -0.18%
   - JD: Regular -0.90%, AH -0.92% (slightly worse)
   - Baidu: Regular +1.20%, AH +1.13% (slightly worse)
   - NetEase: Regular +0.28%, AH +0.55% (improved)
   - PDD: No HK counterpart
   - Common 4 (BABA, JD, BIDU, NTES): Regular avg -0.16%, AH avg -0.07% → delta +0.094pp (basically flat)

5. **HK Futures (Nov 10 10:16:50 - likely day session close):**
   - HSI Futures: 24,477.96 (-0.07%)
   - HSI Cash: 24,479.81 (+0.13%)
   - Basis: -1.85 (suspect, futures < cash)
   - OI: unavailable

6. **Southbound (Nov 9):**
   - Net buy: +18.56bn RMB (Shanghai +10.49, Shenzhen +8.07)
   - 2-day inflow streak
   - History shows volatile flows, recent large outflow Nov 5 (-213bn), then inflow Nov 6 (+24bn), Nov 9 (+18.56bn)

7. **Global Asia (Nov 10 02:16-02:17 UTC - INTRADAY):**
   - Nikkei: +2.96% (60,516.76) - INTRADAY
   - KOSPI: +4.53% (5,246.20) - INTRADAY
   - Taiwan: -4.51% (39,701.64) - CLOSED (Nov 6 data)
   - A-shares: SH +0.2%, SZ +0.81%, ChiNext +1.57%

8. **HK Stocks (Nov 10 intraday):**
   - Tencent: -0.53% (416.2)
   - Alibaba: -3.44% (101.0)
   - Meituan: +1.66% (76.4)
   - JD: -2.23% (109.8)
   - Baidu: +1.72% (79.85)
   - Xiaomi: +1.00% (30.4)
   - HSBC: +2.91% (141.3)
   - Banks mixed

9. **CBBC Street (Nov 9 close):**
   - Bull 53.5% : Bear 46.5%
   - Bull heavy: 23500-23599 (735.7)
   - Bear heavy: 24900-24999 (874.7)
   - 6-day trend: Bull increasing (+10.6%), Bear decreasing (-20.6%)
   - Attack bear: 24900-24999 (470 pts above spot)
   - Attack bull: 23900-23999 (530 pts below spot)

10. **CCASS:** No diff (missing), only static snapshot Nov 9

11. **Derived Signals:**
    - Open bias: US megacap close +2.24%, AH +0.21%; ES +0.15%, NQ +0.10%, A50 +0.15%
    - ADR common delta: +0.094pp (flat)
    - Last day (Nov 9): High open low walk (gap +144, close -177 vs open)
    - Box: oscillation_score 2 (range shrinking, volume shrinking)
    - Box range: 24,245 - 24,652 (open box, not full day)
    - Structure: Bear heavy closer (470 pts) than bull heavy (930 pts)
    - Flow: Southbound 2-day inflow, 5d sum +30.88bn
    - Technicals: HSI +4.51% 5d, spot 1.01% above MA5
    - Retail proxies: CBBC bullish, South bullish, LI ETF bearish → Crowd bullish, Contrarian bearish
    - Reversal risk score: 3 (high)
    - Reversal clues: ADR flat, US regular/AH same direction, NQ vs ADR AH divergence, basis suspect, prior day high-open-low-walk, range/volume contraction, bull street increasing/bear decreasing, rates curve normal
    - Ladder: Resistances: Box top 24,652, 5d high 24,872, Bear heavy 24,950; Supports: Box bottom 24,245, MA5 24,235, Bull attack 23,950, MA10 23,696
    - Rates curve: 10Y-3M +82.9bp (not inverted), 2Y missing

Now I need to write the 11 modules. Since `is_pre_open=false` and `hk_phase=intraday`, the prediction target is **next trading day (2026-11-11)**. I must phrase everything as "next trading day" not "today".

Let me structure each module:

## 1. 隔夜美股盤後分析
- US closed, data is Nov 9 final. AH settled.
- Indices all up strongly.
- Mega caps: NVDA down big but AH up; others up.
- Futures (ES/NQ/YM) slightly up in Asian session (Nov 10 10:17 HK time).
- VIX futures down.
- Transmission: Positive for Asia open.

## 2. 宏觀與資產
- Yields: 10Y 4.86%, 5Y 4.66%, 3M 4.03%. 10Y-3M +82.9bp (steep, not inverted). 2Y missing.
- DXY down 0.6% (101.68).
- WTI down 0.53%, Gold up 0.41%.
- VIX spot suspect, use VIX futures 19.895 (-0.57%).
- VHSI unavailable.

## 3. ADR 盤前折價
- List each: Tencent (OTC, no AH) -0.63%; Alibaba reg -1.23% → AH -1.03% (improved); Meituan (OTC) -0.18%; JD reg -0.90% → AH -0.92%; Baidu reg +1.20% → AH +1.13%; NetEase reg +0.28% → AH +0.55%.
- Common 4 avg: reg -0.16% vs AH -0.07% → delta +0.09pp (flat).
- KWEB AH +0.21%, FXI AH +0.06%.
- Overall: ADR discount narrowed slightly in AH, supportive.

## 4. 夜期與期指
- HSI futures 24,477.96 vs cash 24,479.81 → basis -1.85 (backwardation, but suspect as futures timestamp 10:16 likely day close).
- OI unavailable.
- Since intraday, basis is just current basis, not overnight gap indicator.

## 5. 南向資金
- Nov 9: Net inflow +18.56bn RMB (2nd consecutive day).
- 5-day sum +30.88bn.
- Volatile history but recent trend positive.

## 6. 權重板塊速覽
- Tech: US tech up, ADR mixed (BABA down, Tencent flat, Meituan up). HK intraday: Tencent -0.5%, BABA -3.4%, Meituan +1.7%.
- Financials: HSBC +2.9%, banks mixed.
- Energy: CNOOC -2.1%.
- Property: Not in list but likely weak.
- Consumption: Meituan up, Anta down.

## 7. 港股今日焦點
- Asia: Nikkei +2.96% (intraday), KOSPI +4.53% (intraday), Taiwan closed (Nov 6 data -4.51%).
- A-shares: SH +0.2%, SZ +0.81%, ChiNext +1.57%.
- HK intraday: HSI +0.13% (24,479.81), tech heavyweights mixed.
- Focus: Next day open (Nov 11) direction given US futures slightly up, ADR AH improved, southbound inflow.

## 8. CCASS 核心權重持倉變動
- Status missing, no diff. Only static Nov 9 snapshot.
- Cannot determine flow direction.

## 9. 牛熊證街貨分布分析
- Nov 9: Bull 53.5% vs Bear 46.5%.
- Bull heavy 23500-23599 (735.7), Bear heavy 24900-24999 (874.7).
- 6-day: Bull +10.6%, Bear -20.6% → bullish crowding.
- Attack bear: 24900-24999 (470 pts above), Attack bull: 23900-23999 (530 pts below).
- Total OI: Bull 2,610.6 < Bear 3,691.7.

## 10. 關鍵支持/阻力位
- From derived.ladder:
  - Resistances: Box top 24,652 (+172), 5d high 24,872 (+392), Bear heavy/attack 24,950 (+470)
  - Supports: Box bottom 24,245 (-235), MA5 24,235 (-245), Bull attack 23,950 (-530), MA10 23,696 (-784)

## 11. 開盤預測總結 (for 2026-11-11)
- Five paths with probabilities.
- Derived: open_bias slightly positive (futures up, ADR AH improved), but reversal_risk_score=3, oscillation_score=2.
- Last day was high-open-low-walk.
- Box range 24,245-24,652.
- Gap range: derived says implied_gap_pts null (not pre-open), but we have futures up ~0.1-0.15%. Using beta 0.4-0.6 → ~10-15 pts? But derived.box implies box around 24,449 ±204. Since not pre-open, gap_range should be based on futures vs cash? But cash is intraday. The prediction is for NEXT day open. The futures now (10:17 HK) are for current day? Actually futures data timestamp 10:17 Nov 10, which is HK morning. For next day open, we need overnight futures movement. But we only have current futures. The derived.open_bias has es_pct 0.15, nq_pct 0.1, a50_pct 0.15. These are current futures vs prev close? The futures.prev: ES 7574.25, last 7585.8 (+0.15%). This is likely Nov 10 day session vs Nov 9 close. For Nov 11 open, we need night session. But data doesn't have night session yet. The derived.implied_gap_note says "非盤前窗口...不能當作開盤指向". So gap_range should be derived from box? The instruction says "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". And "其他模块要提外盘折算幅度时，必须写成「NQ/ES 涨跌 X%，按恒指对纳指隔夜 beta≈0.4–0.6 粗算，仅作方向参考，最终以 gap_range 为准」". Since not pre-open, I should estimate gap_range based on current futures bias? But the prediction is for next trading day. The derived.box gives box_low 24245, box_high 24652. The gap_range might be relative to today's close (24448.95)? But today isn't closed yet (intraday). The reference close is 24448.95 (Nov 9 close). The target date is Nov 11. So gap_range for Nov 11 open vs Nov 10 close? But Nov 10 close unknown. The derived.hk_reference_close is 24448.95 (Nov 9). This is confusing.

Looking at derived.open_bias.implied_gap_pts: null. And note says not pre-open window. The prediction_review shows previous prediction for Nov 10 (target_date Nov 10) with gap_range? Not shown. The derived.box is for "開盤箱体" reference close 24448.95. But that's Nov 9 close. For Nov 11 open, the reference should be Nov 10 close. However, the program sets target_date = 2026-11-11 and hk_reference_close = 24448.95 (Nov 9). This suggests the model uses last known close (Nov 9) as reference for next day (Nov 11) open, skipping Nov 10 because it's intraday? Actually timing: collected Nov 10 intraday, target_date Nov 11. The last_trade_date is Nov 9. So Nov 10 is current trading day (intraday), Nov 11 is next. The prediction is for Nov 11 open. The reference close should be Nov 10 close, but it's not known yet. The program uses Nov 9 close as proxy? The derived.box.ref_close = 24448.95 (Nov 9). The box is centered on that. But for Nov 11 open, the gap is vs Nov 10 close. However, the program might be designed to predict next day open based on last settled close when collected intraday. I'll follow derived.box for box range, and for gap_range, since not pre-open, I'll use the futures bias to estimate a small gap. But the instruction says only one gap_range in prediction line. I'll set gap_range based on ES/NQ/A50 current bias: ES +0.15%, NQ +0.10%, A50 +0.15%. HSI beta ~0.5 to NQ → ~0.05% → ~12 pts. So gap_range maybe -20 to +40? But derived.box implies box 24245-24652 around 24449. That's ±204. That's not gap, that's expected intraday range. The gap_range in prediction line is for opening gap. Since we don't have night futures, I'll assume small gap. The derived.open_bias.implied_gap_pts is null. I'll set gap_range = -50~+50 as neutral small gap. But need to be consistent with path_probs.

Let me calculate path_probs based on derived:
- Reversal risk score 3 → high reversal probability (high-open-low-walk + low-open-high-walk)
- Oscillation score 2 → oscillation probability significant
- Open votes: up 5, down 1 → bias to high open
- But last day was high-open-low-walk
- Structure: bear heavy closer (470 pts) than bull heavy (930 pts) → upside resistance
- Flow: southbound inflow (positive)
- Retail: contrarian bearish

Probabilities:
- High-open-high-walk: low, because reversal risk high, bear heavy above
- High-open-low-walk: high, because last day same pattern, reversal clues, bear heavy close
- Low-open-high-walk: moderate, if gap down then bounce to bear heavy? But bear heavy is resistance.
- Low-open-low-walk: moderate
- Oscillation: significant (score 2)

Let me assign:
- High-open-high-walk: 10%
- High-open-low-walk: 30%
- Low-open-high-walk: 20%
- Low-open-low-walk: 20%
- Oscillation: 20%
Sum = 100%
Reversal_prob = 30%+20% = 50%
Osc_prob = 20%

But derived.reversal_risk_score=3 (max 4), oscillation_score=2. So reversal_prob should be higher. Maybe:
- High-open-low-walk: 35%
- Low-open-high-walk: 15%
- High-open-high-walk: 10%
- Low-open-low-walk: 20%
- Oscillation: 20%
Reversal = 50%, Osc = 20%.

Direction: Since open_votes up 5 vs down 1, likely high open. So direction = 高開. Intraday = 高開低走 (highest single path). But oscillation also 20%. The prediction line requires direction=高開|低開|平開|區間震盪. Since open_votes strongly up, direction=高開. Intraday=高開低走 (most probable single path). prob = path_probs[intraday] = 0.30? But instruction says prob = baseline scenario that path's probability. And key_signal from allowed list. Since not pre-open, key_signal cannot be night_futures. Allowed: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. I'll use nq_futures.

Base_low/base_high: derived.box.box_low/box_high? No, base_low/base_high is full day range. Derived has base_low/base_high? Not in derived. But prediction line requires base_low, base_high. The instruction says "base_low/base_high 必须注明推导（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". Derived has avg_range_5d_pts 407.1. VIX futures 19.895. Maybe base_low = ref_close - 0.5*avg_range? But ref_close for next day unknown. Using Nov 9 close 24449 ± 204 = 24245-24653. That's the box. For full day range, maybe ±avg_range = ±407 → 24042-24856. But derived.box.box_low=24245, box_high=24652. I'll set base_low=24050, base_high=24850 approx. But need to derive from data. The derived.technicals.recent_high_5d=24871.92, recent_low_5d=23347.03. That's 5d range. Not helpful. I'll use avg_range_5d 407 pts from ref_close 24449 → 24042 to 24856. Round to 24050, 24850.

But the prediction line must match the program's expected format. The example: base_low=22850; base_high=23100. Those are tight. Maybe base_low/base_high are the box? But instruction says "base_low/base_high 是預計全日區間" and "不同於箱体上下沿". And derived.box.box_low/box_high are given. In derived, box_low=24245, box_high=24652. The example base_low=22850, base_high=23100 while box was 23152-23437. So base is wider. I'll calculate: ref_close 24449, avg_range_5d 407. Full day expected range ≈ 407 pts. So base_low = 24449 - 407/2? No, full range 407, so ±203 from close? But close unknown. Use Nov 9 close 24449. Base_low = 24449 - 203 = 24246, base_high = 24449 + 203 = 24652. That's exactly the box! But instruction says they are different. In example, box 23152-23437 (width 285), base 22850-23100 (width 250). Actually base narrower? 23100-22850=250. Box 23437-23152=285. Hmm. Maybe base is from previous close? I'll follow derived: avg_range_5d_pts=407.1. So full day range ~407 pts. Center on Nov 9 close 24449 → 24245 to 24652. That's the box. But derived.box.box_low=24245, box_high=24652. And box_note says "開盤箱体＝参考收盤 24,449 ± 0.5×近5日平均振幅（204 點）＝24,245–24,652（不是全日区間）". So box is half avg range. Full day range would be ±avg_range = ±407 → 24042 to 24856. So base_low=24042, base_high=24856. I'll use 24040, 24860.

Now gap_range: Since not pre-open, but predicting next day open vs Nov 10 close (unknown). The program might expect gap_range relative to last known close (Nov 9 24449)? But that's two days gap. The derived.implied_gap_pts null. I'll set gap_range = -100~+100 as wide uncertainty. But the example has -120~-40. I'll estimate from futures: ES +0.15%, NQ +0.10%, A50 +0.15%. HSI typically follows. So slight positive gap. Say -50 to +50. But gap_range is a range. I'll put -50~+50.

Wait, the prediction line says "gap_range=-120~-40" in example. That's a specific range. I need to output one. I'll use -80~+20 (slightly positive bias but uncertain).

Now key_signal: allowed list. Since not pre-open, cannot use night_futures. Use nq_futures (NQ futures). Or adr_ext. I'll use nq_futures.

Now write the report.

Important: Module titles must be exactly "## 1. 隔夜美股盤後分析" etc. No extra spaces.

I'll write each module with conclusion first, then data support.

For module 11, must end with the structured prediction line.

Let's start.
```

</details>
