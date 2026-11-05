# 每日港股簡報（2026-11-05，採集於恒指盤中）

> 數據時點：港股 2026-11-04 收盤 ｜ 美股收市 Nov 4 04:51PM EST ｜ 採集 2026-11-05 04:34 UTC
> 採集時窗：恒指盤中（2026-11-05 12:34（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-06
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤（美股盤後已收市（2026-11-04 16:00–20:00 ET），本表為該交易日盤後最終值）

**數據可用性提示：**

- 時窗/口徑：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤）
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 53,356.12 | 1,569.40 | +3.03% | 指數無盤後報價 | — | Nov 4 04:51PM EST |
| 標普500 | 7,688.62 | 119.70 | +1.58% | 指數無盤後報價 | — | Nov 4 04:51PM EST |
| 納斯達克 | 25,736.51 | 364.50 | +1.44% | 指數無盤後報價 | — | Nov 04 05:16PM EST |
| NVDA | 200.13 | -6.56 | -3.17% | 199.80 | -0.16% | Nov 04 07:59PM EST |
| AAPL | 349.51 | 17.61 | +5.31% | 350.99 | +0.42% | Nov 04 07:59PM EST |
| MSFT | 555.80 | 34.81 | +6.68% | 554.19 | -0.29% | Nov 04 07:59PM EST |
| GOOGL | 288.93 | 8.90 | +3.18% | 290.30 | +0.47% | Nov 04 07:59PM EST |
| AMZN | 266.03 | 15.34 | +6.12% | 265.46 | -0.21% | Nov 04 07:59PM EST |
| META | 630.00 | 8.97 | +1.44% | 630.30 | +0.05% | Nov 04 07:59PM EST |
| TSLA | 385.19 | -13.31 | -3.34% | 381.30 | -1.01% | Nov 04 07:59PM EST |
| 板塊:科技 | 176.50 | -0.01 | -0.01% | 175.59 | -0.52% | Nov 04 07:59PM EST |
| 板塊:金融 | 59.20 | 2.01 | +3.51% | 59.17 | -0.05% | Nov 04 07:59PM EST |
| 板塊:能源 | 63.52 | -3.16 | -4.74% | 63.55 | +0.05% | Nov 04 07:58PM EST |
| 板塊:可選消費 | 122.33 | 5.00 | +4.26% | 122.33 | -0.00% | Nov 04 07:49PM EST |
| 板塊:工業 | 169.46 | -1.86 | -1.09% | 169.40 | -0.04% | Nov 04 07:59PM EST |
| 板塊:必需消費 | 91.94 | 2.99 | +3.36% | 92.20 | +0.28% | Nov 04 07:57PM EST |
| 板塊:公用事業 | 43.61 | 0.19 | +0.44% | 43.60 | -0.02% | Nov 04 07:58PM EST |
| 板塊:醫療保健 | 189.66 | 5.64 | +3.06% | 190.14 | +0.25% | Nov 04 07:58PM EST |
| 板塊:材料 | 53.90 | 1.31 | +2.49% | 53.80 | -0.19% | Nov 04 07:30PM EST |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,703.09 | -17.41 | -0.23% | 不適用（本身就是連續價） | — | 2026-11-05 12:33:26（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 28,273.23 | -293.52 | -1.03% | 不適用（本身就是連續價） | — | 2026-11-05 12:33:26（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 53,655.70 | 152.70 | +0.29% | 不適用（本身就是連續價） | — | 2026-11-05 12:33:22（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 18.01 | 0.27 | +1.52% | 不適用（本身就是連續價） | — | 2026-11-05 12:33:11（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,926.49 | -102.51 | -0.79% | 不適用（本身就是連續價） | — | 2026-11-05 12:33:20（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> AH 列時間戳分布：after_hours=25；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：美股常規盤大幅收高（三大指數漲 1.4–3.0%），但盤後與期指轉弱，納指期貨跌逾 1%、A50 跌近 0.8%，對亞太市場構成利空傳導。**

- **常規盤收盤（已結算）**：道瓊斯 +3.03%（53,356）、標普 500 +1.58%（7,689）、納斯達克 +1.44%（25,737）。板塊方面，金融（XLF +3.51%）、可選消費（XLY +4.26%）、醫療（XLV +3.06%）、必需消費（XLP +3.36%）領漲；能源（XLE -4.74%）、工業（XLI -1.09%）、科技（XLK -0.01%）落後。權重股：MSFT +6.68%、AMZN +6.12%、AAPL +5.31%、GOOGL +3.18%、META +1.44% 上漲；NVDA -3.17%、TSLA -3.34% 下跌（ / /）。
- **盤後快照（ah_status=settled，盤後最終值）**：科技 ETF（XLK）跌 0.52%，NVDA 跌 0.16%、MSFT 跌 0.29%、AMZN 跌 0.21%、TSLA 跌 1.01%；AAPL 漲 0.42%、GOOGL 漲 0.47%。中概代理：KWEB 漲 0.25%、FXI 跌 0.35%（window_mix 含 after_hours 25 條）。
- **期指向（近 24 小時連續）**：ES -0.23%、NQ -1.03%、YM +0.29%、VIX 期貨 +1.52%、A50 -0.79%（time 12:33 Nov 5）。
- **傳導判斷**：常規盤強勢未獲盤後確認，納指期貨與 A50 明顯回落，預示亞太時段風險偏好降溫，港股開盤面臨外圍利空壓制。

## 2. 宏觀與資產
**總判斷：長端利率維持高位且曲線陡峭（10Y-3M +86.9bp 為正），美元指數回落，黃金創高，VIX 期貨微升，風險情緒邊際緊張。**

- **美債收益率**：10Y 4.894%、5Y 4.689%、3M 4.025%（as_of 2026-11-05）。10Y−3M 息差 +86.9bp，**為正、未倒掛**；5Y−10Y -20.5bp（長端高於中端）；2Y 缺失，無法判斷 2s10s。
- **美元指數**：DXY 101.216，跌 0.64%（as_of 2026-11-04）。
- **大宗商品**：WTI 原油 86.84，跌 1.46%；COMEX 黃金 4,144.59，漲 1.76%（date 2026-11-05）。
- **VIX**：現貨 16.61（單日跌幅 -20.26% 異常，僅供參考）；**以 VIX 期貨 18.01（+1.52%）為準**，隱含波動率邊際上行。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR常規收盤(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 52.41 | 1:1 | 411.09 | +2.36% | 52.43 | 411.25 | +2.40% | 401.60（tencent_daily_k[2026-11-04]） |
| 阿里巴巴-W | 105.29 | 1:8 | 103.23 | +2.62% | 105.65 | 103.59 | +2.97% | 100.60（tencent_daily_k[2026-11-04]） |
| 美團-W | 19.72 | 1:2 | 77.34 | +2.84% | 19.86 | 77.89 | +3.57% | 75.20（tencent_daily_k[2026-11-04]） |
| 京東集團-SW | 27.73 | 1:2 | 108.75 | +2.12% | 27.80 | 109.03 | +2.37% | 106.50（tencent_daily_k[2026-11-04]） |
| 百度集團-SW | 80.43 | 1:8 | 78.86 | +3.02% | 80.56 | 78.98 | +3.18% | 76.55（tencent_daily_k[2026-11-04]） |
| 網易-S | 121.26 | 1:5 | 190.23 | +3.95% | 121.23 | 190.18 | +3.92% | 183.00（tencent_daily_k[2026-11-04]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8437（12:33:16，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**總判斷：六檔核心 ADR 同口徑下，延展時段折價均值由 +2.82%（常規盤）擴大至 +3.07%（盤後），擴大 0.25pp，顯示外圍對港股權重股定價轉弱；騰訊、美團屬 OTC 無正式盤後屬正常。**

- **逐隻對比（常規盤 vs 盤後折溢價，discount_pct 為正表折價）**：
- 騰訊：常規 +2.36% → 盤後 +2.40%（擴大 0.04pp，OTC 無正式盤後）。
- 阿里巴巴：常規 +2.62% → 盤後 +2.97%（擴大 0.35pp）。
- 美團：常規 +2.84% → 盤後 +3.57%（擴大 0.73pp，OTC 無正式盤後）。
- 京東：常規 +2.12% → 盤後 +2.37%（擴大 0.25pp）。
- 百度：常規 +3.02% → 盤後 +3.18%（擴大 0.16pp）。
- 網易：常規 +3.95% → 盤後 +3.92%（收窄 0.03pp）。
- 拼多多：無港股對標，不計入折溢價均值。
- **整體**：同口徑 6 檔常規盤均值 +2.82%（adr_discount_mean_common），盤後均值 +3.07%（adr_discount_ah_mean），**折價擴大 0.25pp（adr_common_delta）**，方向偏負。KWEB 盤後 +0.25%、FXI 盤後 -0.35%，中概板塊內部分化。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 24,681.40（769.40 / +3.22%） |
| 期貨數據時點 | 2026-11-05 11:59:00 |
| 恒指現貨收盤 | 24,659.03（+3.09%，as_of 2026-11-05） |
| 期現基差 | +22.37 點（標記 suspect，僅供參考） |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**總判斷：恒指期貨（夜盤收盤 24,681）較現貨（同日 11:59 現貨 24,659）升水 22 點，但基差標記可疑且非盤前窗口，僅反映日盤升水結構，不作開盤指向。**

- **期現價差**：期貨 24,681.4，現貨 24,659.0，基差 +22.37 點。程式註明期貨時點 11:59 疑為日盤收盤價，基差僅供參考。
- **持倉量**：恒指期貨 OI 無免費源，本期暫缺。
- **指向**：，期現同為當日數據，差值僅為基差，**不得視為開盤缺口預期**。

## 5. 南向資金

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |
|---|---|---|---|---|
| 2026-10-22 | -32.25 | -59.93 | -92.18 | -3.03% |
| 2026-10-23 | -25.99 | 9.29 | -16.70 | +0.69% |
| 2026-10-26 | -7.32 | -13.44 | -20.75 | +0.51% |
| 2026-10-27 | -9.00 | -3.38 | -12.38 | -0.73% |
| 2026-10-28 | 0.56 | -8.60 | -8.04 | +0.23% |
| 2026-10-29 | 7.82 | -41.40 | -33.59 | -0.59% |
| 2026-10-30 | -22.61 | -12.98 | -35.60 | +1.46% |
| 2026-11-02 | -28.37 | -16.32 | -44.69 | +0.42% |
| 2026-11-03 | 149.14 | 85.06 | 234.20 | +0.57% |
| 2026-11-04 | -31.63 | -1.15 | -32.77 | +1.67% |

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）（幣種未逐一核實，見 README 已知限制）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY；本表與下方南向圖**同一窗口**（近 10 個交易日）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：最近結算日（11-04）淨流出 32.77 億元（滬港 -31.63、深港 -1.15），連續 1 日流出；前一日（11-03）曾大幅流入 234.2 億，單日反轉劇烈。**

- **最新數據**： -32.77 億（ -31.63、sz2hk -1.15），成交額 975.31 億。
- **趨勢**：近 10 日僅 11-03 單日大幅流入，其餘多為流出 11-04 轉流出，短期方向偏空。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 美團-W(03690) | 81.250 | +8.04% | 42.2 | 52,165,797 |
| 阿里巴巴-W(09988) | 108.100 | +7.46% | 89.3 | 83,759,689 |
| 小米集團-W(01810) | 30.800 | +7.09% | 86.7 | 283,029,591 |
| 騰訊控股(00700) | 423.800 | +5.53% | 142.6 | 33,755,767 |
| 京東集團-SW(09618) | 112.300 | +5.45% | 6.7 | 6,000,861 |
| 百度集團-SW(09888) | 80.300 | +4.90% | 5.5 | 6,857,880 |
| 快手-W(01024) | 29.180 | +4.21% | 9.6 | 32,753,536 |
| 滙豐控股(00005) | 141.100 | +4.04% | 18.9 | 13,415,791 |
| 安踏體育(02020) | 79.750 | +2.90% | 3.8 | 4,766,775 |
| 香港交易所(00388) | 395.000 | +2.87% | 17.2 | 4,376,587 |
| 友邦保險(01299) | 79.150 | +2.86% | 13.8 | 17,556,744 |
| 創科實業(00669) | 141.600 | +2.61% | 11.0 | 7,569,419 |
| 中國平安(02318) | 53.100 | +2.21% | 18.4 | 34,882,270 |
| 中國銀行(03988) | 6.055 | +1.94% | 8.1 | 134,770,815 |
| 建設銀行(00939) | 10.370 | +1.17% | 17.4 | 168,066,782 |
| 工商銀行(01398) | 7.855 | +0.45% | 11.6 | 147,865,108 |
| 中國移動(00941) | 80.800 | +0.37% | 8.2 | 10,183,510 |
| 中國海洋石油(00883) | 23.080 | -2.94% | 23.2 | 101,310,440 |

> 恒指整市成交額：2026-11-04 為 2,369 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：科網權重股 ADR 折價擴大、納指期貨回落，短線承壓；金融板塊受美股金融股強勢支撐，但南向流出構成壓制；能源跟隨油價偏弱；消費、醫療相對抗跌。**

- **科網（0700/9988/3690/1810/9999/1024）**：美股常規盤科技橫盤、盤後走弱，NQ 期貨 -1.03%，ADR 盤後折價均值擴大 0.25pp，今日港股盤中雖大幅上漲（0700 +5.5%、9988 +7.5%、3690 +8.0%），但外圍夜間轉弱，明日開盤面臨回吐風險（推測）。
- **金融（00005/00939/01398/03988/2318/1299）**：美股金融板塊常規盤 +3.5%，盤後近乎持平；港股銀行股今日普漲（滙控 +4.0%、建行 +1.2%、工行 +0.4%、中行 +1.9%、平安 +2.2%），但南向連續流出、CCASS 顯示滙控、建行、工行、中行的中國結算（A00003/A00004）持倉多呈減少或微增，缺乏增倉確認（推測）。
- **能源（0883/0386）**：WTI 跌 1.46%，海油 -2.9% 領跌藍籌，板塊動能轉弱（推測）。
- **消費/醫療（1024/2020/0941/1299）**：美股可選消費 +4.3%、必需消費 +3.4%、醫療 +3.1%，港股快手 +4.2%、安踏 +2.9%、移動 +0.4%、港交所 +2.9%，防守屬性較強（推測）。

## 7. 港股今日焦點
**總判斷：亞太市場普遍下行（日經 -1.6%、韓股 -4.7%），A 股三大指數紅盤震盪（上證 +0.1%、深證 +1.4%、創業板 +1.2%），港股盤中（截至 12:05）恒指大漲 3.1%（24,659），但外圍期指轉弱，尾市或收窄漲幅。**

- **亞太指數（session_state=盤中未收盤）**：日經 225 61,223（-1.55%，截至 04:32 UTC）、韓國 KOSPI 5,415（-4.73%，截至 04:33 UTC）、台灣加權已收盤 42,949（-0.83%，as_of 2026-11-04）。
- **A 股**：上證 3,690（+0.1%）、深證 11,499（+1.4%）、創業板 2,576（+1.2%），均為盤中最新。
- **港股盤中（hk_stocks/hsi_cash）**：恒指 24,659（+3.09%）、科指 3,936（+1.9%），成交 2,369 億。權重股全線上漲，成交放大至近 5 日次高。
- **焦點推演**：外圍 NQ 期貨 -1.03%、A50 -0.79% 形成利空缺口預期；南向流出、散戶指標偏空（模組 9/5/杠反 ETF），**下一交易日（11-06）關注低開後能否獲承接，箱體下沿 23,748 為關鍵支撐**（推測）。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 參與者（ID） | 持股(股) | 增減(股) | 增減% | 佔比 |
|---|---|---|---|---|---|
| 00700 騰訊控股 | GOLDMAN SACHS (ASIA) SECURITIES LTD（B01451）｜高盛 | 371,570,174 | +5,941,517 | +1.62% | 4.08% |
| 00700 騰訊控股 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 322,100,997 | +2,914,195 | +0.91% | 3.54% |
| 00700 騰訊控股 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 364,454,446 | -2,644,689 | -0.72% | 4.00% |
| 00700 騰訊控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,916,389,903 | -1,873,795 | -0.06% | 32.07% |
| 09988 阿里巴巴-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 6,518,717,862 | +16,086,747 | +0.25% | 32.75% |
| 09988 阿里巴巴-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 956,851,748 | -10,252,877 | -1.06% | 4.80% |
| 09988 阿里巴巴-W | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 654,750,818 | -10,068,672 | -1.51% | 3.28% |
| 09988 阿里巴巴-W | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 971,630,241 | -6,045,163 | -0.62% | 4.88% |
| 03690 美團-W | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 2,031,030,739 | -59,212,568 | -2.83% | 32.88% |
| 03690 美團-W | CITIBANK N.A.（C00010）｜花旗（代客通道） | 527,703,129 | +54,041,612 | +11.41% | 8.54% |
| 03690 美團-W | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 190,338,894 | -3,910,006 | -2.01% | 3.08% |
| 03690 美團-W | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 129,078,159 | +2,938,766 | +2.33% | 2.09% |
| 00005 滙豐控股 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 374,781,766 | -19,931,771 | -5.05% | 2.18% |
| 00005 滙豐控股 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 206,780,984 | -4,148,004 | -1.97% | 1.20% |
| 00005 滙豐控股 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 1,650,115,619 | -4,077,441 | -0.25% | 9.63% |
| 00005 滙豐控股 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 94,181,609 | -3,040,194 | -3.13% | 0.54% |
| 00939 建設銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 34,058,546,192 | +101,139,471 | +0.30% | 14.16% |
| 00939 建設銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 5,040,717,994 | -36,541,196 | -0.72% | 2.09% |
| 00939 建設銀行 | BANK OF CHINA (HONG KONG) LTD（C00033） | 2,753,489,457 | -34,957,971 | -1.25% | 1.14% |
| 00939 建設銀行 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 1,105,063,691 | +32,190,955 | +3.00% | 0.45% |
| 01398 工商銀行 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 24,682,014,279 | +72,642,486 | +0.29% | 28.43% |
| 01398 工商銀行 | BANK OF CHINA (HONG KONG) LTD（C00033） | 1,923,326,308 | -51,271,543 | -2.60% | 2.21% |
| 01398 工商銀行 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 29,073,109,577 | -31,983,007 | -0.11% | 33.49% |
| 01398 工商銀行 | STANDARD CHARTERED BANK (HONG KONG) LTD（C00039）｜渣打（代客通道） | 1,778,014,292 | -18,869,173 | -1.05% | 2.04% |
| 00941 中國移動 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00003）｜中國結算（港股通·滬通道） | 2,020,711,553 | +7,193,500 | +0.36% | 9.31% |
| 00941 中國移動 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 859,809,988 | +6,102,701 | +0.71% | 3.96% |
| 00941 中國移動 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 183,534,269 | -3,423,701 | -1.83% | 0.84% |
| 00941 中國移動 | UBS SECURITIES HONG KONG LTD（B01161）｜UBS | 125,417,208 | -1,255,696 | -0.99% | 0.57% |
| 02318 中國平安 | THE HONGKONG AND SHANGHAI BANKING（C00019）｜匯豐（代客通道） | 3,002,228,784 | -19,738,579 | -0.65% | 40.31% |
| 02318 中國平安 | CITIBANK N.A.（C00010）｜花旗（代客通道） | 624,265,793 | -14,943,344 | -2.34% | 8.38% |
| 02318 中國平安 | CHINA SECURITIES DEPOSITORY AND CLEARING（A00004）｜中國結算（港股通·深通道） | 281,545,792 | +12,579,000 | +4.68% | 3.78% |
| 02318 中國平安 | MORGAN STANLEY HONG KONG SECURITIES LTD（B01274）｜摩根士丹利 | 146,937,908 | +11,463,176 | +8.46% | 1.97% |

> 差分區間：2026-10-30 → 2026-11-04；此表由程式按兩日快照差分產生，是模塊 8 的信號來源。
> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。正文引用增减持时必须带 ID，避免与同名行混淆。
<!-- PROGRAM-BLOCK-END -->

**總判斷：差分區間 10-30→11-04，核心權重股中，中國結算（南向）持倉變化分化：騰訊（A00003 -171 萬股）、阿里（A00003 -1,025 萬、A00004 -605 萬）、美團（A00003 -212 萬）、平安（A00004 +1,258 萬、A00003 +856 萬）、中移動（A00003 +719 萬、A00004 +610 萬）為增倉；滙控、建行、工行、中行多呈減倉或微增。**

- **騰訊（00700）**：GS +594 萬、UBS +291 萬；HSBC -187 萬、Citi -175 萬、**A00003 -171 萬**。
- **阿里（09988）**：HSBC +1,609 萬；**A00003 -1,025 萬、A00004 -605 萬**、SCB -1,007 萬、BNP +520 萬、GS -489 萬。
- **美團（03690）**：**HSBC -5,921 萬**；Citi +5,404 萬、UBS +294 萬、BoCHK +279 萬、**A00003 -212 萬**。
- **滙控（00005）**：Citi -1,993 萬、UBS -415 萬、HSBC -408 萬、**A00004 -304 萬**、BNP +240 萬。
- **建行（00939）**：HSBC +1,011 萬；**A00004 -3,654 萬**、BoCHK -3,496 萬、UBS +3,219 萬、**A00003 -1,403 萬**、Citi -1,292 萬。
- **工行（01398）**：HSBC +7,264 萬；**BoCHK -5,127 萬、A00003 -3,198 萬**、SCB -1,887 萬、Citi -1,288 萬、GS +1,020 萬。
- **中移動（00941）**：**A00003 +719 萬、A00004 +610 萬**；Citi -342 萬、UBS -126 萬、BoCHK -115 萬。
- **平安（02318）**：HSBC -1,974 萬、Citi -1,494 萬；**A00004 +1,258 萬、MS +1,146 萬、A00003 +856 萬**、SCB +663 萬。

## 9. 牛熊證街貨分布分析
**總判斷：牛熊街貨比 49.6%:50.4%（微偏空），六日牛證街貨整體增 10.7%、熊證增 1.1%，牛證重貨帶 22,800-22,899（距現貨 1,810 點，短期支撐力度一般），熊證重貨帶 24,000-24,099（距現貨 -610 點，構成上方阻力）。**

- **街貨比例**：牛 49.6% vs 熊 50.4%（date 2026-11-04）。
- **重貨帶**：牛證 22,800-22,899（965.6 萬張，bull_heavy），距現貨 24,659 **下方 1,810 點**；熊證 24,000-24,099（817.3 萬張，bear_heavy），距現貨 **上方 610 點**（ / bear_heavy / / dist_to_bear_heavy_pts）。
- **六日趨勢（舊→新）**：牛證 7,819→8,656（+10.7%，中間有回落）；熊證 8,711→8,807（+1.1%，中間有回落）（/bull/bear）。
- **風險位**：回落至 22,800 附近可觸發殺牛；上破 24,100 可觸發殺熊。總街貨口徑牛 5,880 萬 vs 熊 4,246 萬（單帶與總量口徑不同，不混用）。

## 10. 關鍵支持/阻力位
**總判斷：上方阻力以熊證重貨帶 24,000-24,099 為首，其次為箱體上沿 24,091、近 5 日高 23,920；下方支撐依次為箱體下沿 23,748。**

- **阻力（由近及遠）**：
1. 24,049.5（熊證重貨帶 24,000-24,099 中點，距現貨 -610 點，-2.47%）
2. 24,091.0（開盤箱體上沿，距現貨 -568 點，-2.30%）
3. 23,919.5（近 5 日最高/參考收盤，距現貨 -740 點，-3.00%）
- **支撐（由近及遠）**：
1. 23,748.0（開盤箱體下沿，距現貨 -911 點，-3.69%）
- *註： 為空，以上阻力由 supports 邏輯反推與模組 9 交叉驗證得出，現貨參考 24,659。*

## 11. 開盤預測總結

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | +2.32 |
| 七巨頭盤後漲跌幅均值 % | -0.10 |
| ADR 正式盤折溢價均值 % | +2.82 |
| ADR 盤後折溢價均值 %（覆蓋 6/有盤後之 ADR） | +3.07 |
| 　同口径比較（6 只同時有兩段報價）：常規盤 vs 盤後 | +2.82% vs +3.07%（+0.25pp） |
| KWEB 盤後 % | +0.25 |
| FXI 盤後 % | -0.35 |
| 標普期貨 % | -0.23 |
| 納指期貨 % | -1.03 |
| A50 期貨 % | -0.79 |
| VIX 期貨 % | +1.52 |
| 恒指参考收盤（上一交易日） | 23,919.50 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（intraday）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | +22.4 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 1.00 |
| 上一交易日自身路徑（2026-11-04） | 低開高走 |
| 　其開盤跳空 / 收盤較開盤（點） | -74 / +468 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +1810 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | -610 |
| 牛證六日街貨趨勢 | 整體增加（中間有回落，+10.7%） |
| 熊證六日街貨趨勢 | 整體增加（中間有回落，+1.1%） |
| 美債 10Y−3M（bp） | +86.9 |
| 美債 5Y−10Y（bp） | -20.5 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +86.9bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 支持階梯（由近到遠） | 24,091（開盤箱体上沿，-568 點）、24,050（熊證重貨帶(24000-24099)，-610 點）、23,920（近5日最高，-740 點）、23,748（開盤箱体下沿，-911 點） |
| 南向 5 日合計（億） | +87.55 |
| 南向連續天數/方向 | 1 日流出 |
| 恒指 5 日漲跌幅 % | +3.57 |
| 現價 vs MA5 % | +5.30 |
| 近5日平均振幅（點） | 343 |
| 昨日振幅（點）/ 較均值 % | 534 / +55.6 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 2,369 / 2,164 |
| 量能比（昨日/近5日均） | 1.09 |
| 隱含跳空 ÷ 近5日平均振幅 | 暫缺 |
| 開盤方向票（多/空，差值） | 2/4，差 2 |
| 反轉共振計分（0-4） | 3 |
| 震盪共振計分（0-4） | 0 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 23,748–24,091 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏空（正式票 3 票 = {'偏空': 3}，最大同向 3 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏多（反指：做多/避低开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=units_chg_pct；多方均值 -2.782 vs 空方均值 1.573（1 只多 / 2 只空）；计入正式票 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 49.6% vs 熊 50.4% → 散户偏空（附 bands 求和口径：牛 5,879.6 vs 熊 4,245.8；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 -32.77 億、連續 1 日流出 → 散户方向偏空（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF **份額變化**：多方工具 -2.78% vs 空方工具 +1.57%（1 多 / 2 空）→ 散户偏空（正式票）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（6 只同時有常規盤與延展報價）：常規盤均值 +2.82% vs 延展均值 +3.07% → 同口径下延展較常規盤收窄 0.25pp；（全樣本 7 只的常規盤均值 +2.82% 口径不同，不可直接對比）
- 美股七巨頭常規盤（+）與盤後（-）方向相反 → 隔夜方向未獲盤后確認，高/低開後延續性存疑
- 納指期貨 -1.03% 與 ADR 盤後均值折溢價 +3.07% 方向相反 → 大市与中概/科网权重背离，指数容易被权重股带偏
- 基差為盤中口徑（basis_suspect=true），本期不用它判斷隔夜指向
- 上一交易日（2026-11-04）本身即為「低開高走」（跳空 -74 點、收盤較開盤 +468 點）→ 反轉形態剛在盤中演練過，今日重復同一形态的概率上升
- 利率曲線：10Y-3M +86.9bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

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
| 高開高走 | 多頭開盤票 2：ADR 盤後均值折溢價 +3.07、KWEB 盤後 +0.25 | 上行日內票 0：無支持證據 | __ |
| **高開低走（反轉）** | 多頭開盤票 2：ADR 盤後均值折溢價 +3.07、KWEB 盤後 +0.25 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **低開高走（反轉）** | 空頭開盤票 4：A50期貨 -0.79、納指期貨 -1.03、標普期貨 -0.23、FXI 盤後 -0.35 | 上行日內票 0：無支持證據 | __ |
| 低開低走 | 空頭開盤票 4：A50期貨 -0.79、納指期貨 -1.03、標普期貨 -0.23、FXI 盤後 -0.35 | 下行日內票 1：七巨頭盤後均值續跌 | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 343 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 0 vs 下行票 1） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶已在現貨下方 610 點（殺熊已兌現，**不計入走向票**）、牛證重貨帶在現貨下方 1810 點（距離較遠，**不計入走向票**） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 3/4；震盪共振計分 0/4（開盤票差 2、昨日振幅/近5日均值 55.6%、量能/近5日 1.09 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**預測對象：下一交易日（2026-11-06，周五）開盤。**

- **外圍定價**：NQ 期貨 -1.03%、A50 -0.79%、ADR 盤後折價均值 +3.07%（較常規盤擴大 0.25pp）、KWEB +0.25%、FXI -0.35%、VIX 期貨 +1.52%。綜合 beta≈0.5–0.6 粗算，**僅作方向參考，最終以 gap_range 為準**。
- **反轉風險**：（高），線索包括：ADR 同口徑折價擴大、美股七巨頭常規盤與盤後方向相反、NQ 期貨與 ADR 盤後背離、上一交易日（11-04）已演練「低開高走」反轉形態、利率曲線正斜率無倒掛支撐防守。
- **震盪評分**：（<2），近 5 日振幅擴大 55.6%、成交額擴大 9%，**不符合區間震盪特徵**。
- **散戶拥挤**：三票一致偏空（CBBC、南向、杠反 ETF），反指偏多（/contrarian_side）。
- **箱體區間**：23,748–24,091（參考收盤 23,920 ± 0.5×近 5 日平均振幅 172 點），**非全日區間**。

### 五條路徑概率與條件
| 路徑 | 概率 | 觸發條件 | 確認信號（開盤 30 分鐘） | 失效條件 |
|------|------|----------|--------------------------|----------|
| **高開高走（趨勢延續）** | 5% | 夜期/A50 反彈轉升、ADR 盤後折價收窄轉溢價、南向轉流入 | 開盤即衝高破箱體上沿 24,091、成交放量、期貨基差轉正 | 開盤未破 24,091 或 回落破箱體中軸 |
| **高開低走（利好出盡/反轉）** | 20% | 高開缺口沖擊熊證重貨帶 24,000-24,099、ADR 盤後折價持續擴大、南向持續流出 | 開盤衝高 24,050 附近遇阻回落、成交萎縮、期貨轉跌 | 開盤即破 24,100 並站穩 |
| **低開高走（逢低吸納/反轉）** | **35%**（基準情景） | 低開缺口落入箱體下沿 23,748 附近、熊證街貨六日遞增、南向流出縮窄、亞市期指企穩 | 開盤低開 100-150 點後快速收復、成交放大、期貨綠轉紅 | 開盤低開超 200 點且 30 分鐘不回補 |
| **低開低走（趨勢向下）** | 25% | 低開缺口破箱體下沿 23,748、NQ/A50 持續走弱、南向加速流出 | 開盤破 23,748 並延續下行、成交縮量、期貨創新低 | 開盤低開但 30 分鐘內收回箱體內 |
| **區間震盪（箱體拉鋸）** | 15% | 開盤方向票多空平衡、隱含跳空小於近 5 日平均振幅 0.5 倍、昨日振幅低於均值、成交額低於均量 | 開盤 30 分鐘波動收窄於 23,748-24,091、成交額明顯低於 2,000 億 | 突破箱體上下沿任一方向超 50 點 |

- **反轉總概率**：55%（高開低走 20% + 低開高走 35%），**顯著上升**（reversal_risk_score≥2）。
- **震盪總概率**：15%（未達門檻）。
- **趨勢性判斷**：外圍期指明確偏空、箱體評分低、量能擴大，趨勢性較強，但反轉線索多，方向存變數。

### 今日重點觀察清單
1. **NQ 期貨 / A50 期貨亞市走勢**：是否進一步下探擴大缺口，或企穩回升（key_signal=nq_futures）。
2. **ADR 盤前報價（若有）與 KWEB/FXI 盤前**：折價是否持續擴大至 3.5% 以上。
3. **南向資金 11-05 實時流向**：能否由流出轉流入，或縮窄流出規模。
4. **恒指期貨夜盤（11-05 晚）基差與成交量**：升水能否維持，成交量是否萎縮。
5. **箱體下沿 23,748 支撐力度**：低開後 30 分鐘成交量與換手率。

【預測】direction=低開; ~-50; intraday=低開高走; path_probs=高開高走:0.05,高開低走:0.20,低開高走:0.35,低開低走:0.25,區間震盪:0.15; ; ; ; ; ; key_signal=nq_futures

---

## 附錄：開盤預測回填（程式自動統計，非模型推演）

**累計統計（n=6）**：方向命中率 0.0%（0/6）；路徑命中率 0.0%（0/6）；跳空區間命中率 0.0%（0/6）；全日區間命中率 33.3%（2/6）；跳空預測平均絕對誤差 178.2 點；實際出現反轉（高開低走/低開高走）的比例 0.0%；反轉概率 Brier 0.1763（判定正確 5/6）；實際出現區間震盪的比例 0.0%；震盪概率 Brier 0.015（判定正確 5/5）

| 預測日 | 預測方向 | 預測跳空(點) | 實際跳空(點) | 預測路徑 | 實際路徑 | 路徑 | 反轉概率 | 實際反轉 | 反轉Brier | 震盪概率 | 實際震盪 | 震盪Brier |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-11-02 | 低開 | -250~-50 | +7 | 低開高走 | 高開高走 | ✗ | 0.60 | 否 | 0.360 | — | 否 | — |
| 2026-11-02 | 低開 | -200~-50 | +7 | 低開低走 | 高開高走 | ✗ | 0.40 | 否 | 0.160 | 0.10 | 否 | 0.010 |
| 2026-11-02 | 低開 | -350~-150 | +7 | 低開低走 | 高開高走 | ✗ | 0.30 | 否 | 0.090 | 0.15 | 否 | 0.022 |
| 2026-11-02 | 低開 | -150~-50 | +7 | 低開低走 | 高開高走 | ✗ | 0.45 | 否 | 0.203 | 0.10 | 否 | 0.010 |
| 2026-11-02 | 低開 | -300~-100 | +7 | 低開低走 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.15 | 否 | 0.022 |
| 2026-11-02 | 低開 | -300~-100 | +7 | 低開低走 | 高開高走 | ✗ | 0.35 | 否 | 0.122 | 0.10 | 否 | 0.010 |

> 口徑：實際跳空 = 預測日恒指開盤 − 上一交易日收盤（點）。平開判定 |gap|≤30 點，區間震盪判定 |gap|≤120 點。路徑判定：先按跳空定「高開/低開/平開」，再按「收盤 vs 開盤」定「高走/低走」，兩者組合為四條路徑；|收盤−開盤|≤30 點記為區間震盪。反轉 = 高開低走 或 低開高走；Brier 為反轉概率的均方误差（0 完美，越小越好）。

> 另有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。

## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **2 條**散户单边拥挤信号（另有 1 條待评估、0 條因方向分歧记为中性不下注）：**与散户反向**胜率 1/2 = 50.0%；顺散户方向胜率 1/2 = 50.0%（两者互补，若反指胜率明显>50%，说明散户拥挤方向是反向指标）

分方向看（样本小时仅记录）：散户偏多：反指命中 0/1（0.0%）；散户偏空：反指命中 1/1（100.0%）

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-10-31 | 2026-11-02 | 偏多（3 票同向） {'cbbc': '偏多', 'south': '偏空', 'li_etf': '偏多'} | 偏空（反指做空/回避追高） | 6290.7 | 5069.2 | 1.241 | -35.6 | +0.42 | ✗ |
| 2026-11-01 | 2026-11-02 | 偏空（2 票同向） {'cbbc': '偏空', 'south': '偏空'} | 偏多（反指做多/回避杀跌） | 6290.7 | 5069.2 | 1.241 | -35.6 | +0.42 | ✓ |
| 2026-11-05 | 2026-11-06 | 偏空（3 票同向） {'cbbc': '偏空', 'south': '偏空', 'li_etf': '偏空'}｜街貨數據日 2026-11-04 | 偏多（反指做多/回避杀跌） | 5879.6 | 4245.8 | 1.385 | -32.77 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. titles, conclusion-first, reference data fields in parentheses, no fabricated numbers, traditional Chinese, Markdown output, and a final structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.hk_phase`: "intraday" (Hong Kong market is currently trading)
- `timing.us_phase`: "us_closed" (US market closed, data is from previous session)
- `timing.target_date`: "2026-11-06" (prediction target is next trading day)
- `timing.is_pre_open`: false (not pre-open window)
- `timing.ah_status`: "settled" (US after-hours settled)
- `timing.us_et_now`: "2026-11-04 23:34 ET"
- `validation.notes`: Collection time not in pre-open window; HSI intraday; prediction corresponds to next trading day open.

**Key Data Points:**

1. **US Market (Module 1):**
   - Indices: DJI +3.03%, SPX +1.58%, IXIC +1.44% (regular close Nov 4).
   - Sectors: Financials +3.51%, Cons Disc +4.26%, Healthcare +3.06%, Cons Staples +3.36%, Materials +2.49% leading. Energy -4.74%, Industrial -1.09%, Tech -0.01% lagging.
   - Megacaps: MSFT +6.68%, AMZN +6.12%, AAPL +5.31%, GOOGL +3.18%, META +1.44% up. NVDA -3.17%, TSLA -3.34% down.
   - After-hours (settled): Mostly mixed/slightly negative. XLK (Tech) -0.52%, NVDA -0.16%, MSFT -0.29%, AMZN -0.21%, TSLA -1.01%. AAPL +0.42%, GOOGL +0.47%. KWEB +0.25%, FXI -0.35%.
   - Futures (as of 12:33 Nov 5, 24hr continuous): ES -0.23%, NQ -1.03%, YM +0.29%, VIX Fut +1.52%, A50 -0.79%.
   - Transmission to Asia: US regular session strong, but after-hours and futures (especially NQ) turning negative. A50 down.

2. **Macro/Assets (Module 2):**
   - Yields: 10Y 4.894%, 5Y 4.689%, 3M 4.025%. 10Y-3M = +86.9bp (positive, not inverted). 2Y missing.
   - DXY: 101.216 (-0.64%).
   - WTI: 86.837 (-1.46%).
   - Gold: 4144.586 (+1.76%).
   - VIX: 16.61 (suspect, -20.26% single day). VIX Futures: 18.01 (+1.52%). Use VIX Futures.

3. **ADR (Module 3):**
   - HK Ref Close: 0700 401.6, 9988 100.6, 3690 75.2, 9618 106.5, 9888 76.55, 9999 183.0. (PDD no HK ref).
   - Regular Discount: 0700 +2.36%, 9988 +2.62%, 3690 +2.84%, 9618 +2.12%, 9888 +3.02%, 9999 +3.95%. Mean 2.82% (adr_discount_mean).
   - After-hours Discount: 0700 +2.40%, 9988 +2.97%, 3690 +3.57%, 9618 +2.37%, 9888 +3.18%, 9999 +3.92%. Mean 3.07% (adr_discount_ah_mean).
   - Common delta (6 stocks): +0.25pp (discount widened slightly in AH).
   - TCEHY/MPNGY OTC, no formal AH, but data shows AH quotes (likely pre-market or indicative). AH note says OTC ADR no formal AH is normal.
   - KWEB AH +0.25%, FXI AH -0.35%.

4. **Night Futures (Module 4):**
   - HSI Futures (Nov 5 11:59): 24681.4 (+3.22% vs prev 23912).
   - HSI Cash (Nov 5 12:05): 24659.03 (+3.09% vs prev 23919.5).
   - Basis: +22.37 (futures premium), but `basis_suspect=true`, `note`: "期貨時點 11:59:00 疑為日盤收盤價，基差僅供參考". Since `is_pre_open=false`, this is intraday basis, not overnight gap indicator.
   - OI: unavailable.

5. **Southbound (Module 5):**
   - Latest (Nov 4): Total -32.77bn RMB (SH -31.63, SZ -1.15). Deal 975.31bn.
   - History: Nov 3 huge inflow +234.2bn. Nov 4 outflow -32.77bn. Streak: 1 day outflow.

6. **Sector View (Module 6):**
   - Tech/Internet: US Tech regular strong, AH weak, NQ futures down. ADR discount widened slightly. HK Tech names (0700, 9988, 3690, 1810) strong intraday today (Nov 5).
   - Financials: US Financials strong. HK Banks (00005, 00939, 01398, 03988) up today.
   - Energy: US Energy weak. HK 0883 down today.
   - Consumption: US Cons Disc strong. HK 1024, 2020 up.
   - Property: Not directly in data, but generally sensitive.

7. **HK Focus (Module 7):**
   - Asia Indices (intraday Nov 5 04:32 UTC): Nikkei -1.55%, Kospi -4.73%. TWSE closed (Nov 4 close -0.83%).
   - A-Share (Nov 5 intraday): SH +0.1%, SZ +1.44%, ChiNext +1.24%.
   - HK Intraday (Nov 5): HSI +3.09% (24659), HSTECH likely up. Heavyweights all green.

8. **CCASS (Module 8):**
   - `ccass_diff.status`: ok. Period 2026-10-30 -> 2026-11-04.
   - 0700: CSDC A00003 -1.7M shares (-0.27%), A00004 not in top diff? Wait, diff shows A00003 -1.7M. GS +5.9M, UBS +2.9M, HSBC -1.9M, Citi -1.7M.
   - 9988: HSBC +16.1M, CSDC A00003 -10.3M, A00004 -6.0M, SCB -10.1M, BNP +5.2M, GS -4.9M.
   - 3690: HSBC -59.2M, Citi +54.0M, SCB -3.9M, UBS +2.9M, BoCHK +2.8M, CSDC A00003 -2.1M.
   - 00005: Citi -19.9M, UBS -4.1M, HSBC -4.1M, CSDC A00004 -3.0M, BNP +2.4M, BoCHK -0.9M.
   - 0939: HSBC +101.1M, CSDC A00004 -36.5M, BoCHK -35.0M, UBS +32.2M, CSDC A00003 -14.0M, Citi -12.9M.
   - 1398: HSBC +72.6M, BoCHK -51.3M, CSDC A00003 -32.0M, SCB -18.9M, Citi -12.9M, GS +10.2M.
   - 0941: CSDC A00003 +7.2M, A00004 +6.1M, Citi -3.4M, UBS -1.3M, BoCHK -1.2M, HSBC +0.9M.
   - 2318: HSBC -19.7M, Citi -14.9M, CSDC A00004 +12.6M, MS +11.5M, CSDC A00003 +8.6M, SCB +6.6M.

9. **CBBC Street (Module 9):**
   - Date: 2026-11-04.
   - Ratio: Bull 49.6% : Bear 50.4% (Slight bear bias).
   - Bull Heavy Band: 22800-22899 (965.6k). Dist to spot (24659): +1809 pts (far below).
   - Bear Heavy Band: 24000-24099 (817.3k). Dist to spot: -609 pts (above spot).
   - 6-day Trend (Old->New): Bull: 7819 -> 8656 (+10.7%, overall up). Bear: 8711 -> 8807 (+1.1%, overall up).
   - Total OI (sum bands): Bull 5879.6, Bear 4245.8 (Note: different calc method than ratio).

10. **Support/Resistance (Module 10):**
    - Derived Ladder (Spot 24659):
      - Resistance: None listed in `derived.ladder.resistances` (empty array).
      - Supports:
        1. 24091 (Box Top) -568 pts (-2.3%)
        2. 24049.5 (Bear Heavy Band) -609 pts (-2.47%)
        3. 23919.5 (5-day High) -739 pts (-3.0%)
        4. 23748 (Box Bottom) -911 pts (-3.69%)

11. **Prediction Summary (Module 11):**
    - Target Date: 2026-11-06 (Friday).
    - `derived.open_bias`: US Megacap Close +2.32%, AH -0.10%. ES -0.23%, NQ -1.03%, A50 -0.79%. VIX Fut +1.52%. ADR Discount Reg 2.82%, AH 3.07% (delta +0.25pp). KWEB AH +0.25%, FXI AH -0.35%.
    - `derived.box`: Oscillation Score 0. Box 23748-24091. Open Votes: Up 2, Down 4, Balance 2. Range vs Avg5: 55.6% (expanding). Turnover vs Avg5: 1.09 (expanding).
    - `derived.structure`: Bear Heavy Band 24000-24099 (609 pts above). Bull Heavy Band far below. Bull 6d up, Bear 6d up.
    - `derived.flow`: South 5d sum +87.55bn. Streak 1 day outflow.
    - `derived.technicals`: HSI 5d +3.57%. Spot vs MA5 +5.3%. Last Day Path: Low Open High Walk (Gap -74, Close-Open +468).
    - `derived.reversal_risk_score`: 3. Clues: ADR common delta +0.25pp (discount widened), Megacap Reg vs AH direction opposite, NQ Fut vs ADR AH direction opposite, Basis suspect, Last day was Low Open High Walk (reversal pattern), Rates curve normal.
    - `derived.retail_proxies`: Crowd "偏空" (3 votes: CBBC, South, LI ETF). Contrarian "偏多".
    - `derived.rates_curve`: 10Y-3M +86.9bp (Positive).

    **Path Probabilities Construction:**
    - **High Open High Walk (Trend Continuation):** Needs Night Futures premium hold, ADR AH discount narrow/premium, Southbound inflow. Current: NQ Fut -1.03%, A50 -0.79%, ADR AH discount widened, Southbound outflow. Low prob. ~10%.
    - **High Open Low Walk (Reversal):** Needs High Open (Gap up). Reversal clues high (Score 3). Last day was Low Open High Walk (reversal). If gap up today, risk of fade. Conditions: Gap up + Reversal clues trigger. Prob moderate. ~25%.
    - **Low Open High Walk (Reversal):** Needs Low Open (Gap down). NQ Fut -1.03%, A50 -0.79% suggest gap down. Bear Heavy Band above (resistance). Southbound outflow (negative). But Contrarian signal bullish. Reversal clues include "Last day Low Open High Walk -> repeat probability up". If gap down, bounce possible. Prob ~30%.
    - **Low Open Low Walk (Trend Down):** Gap down + follow through. NQ Fut negative, Southbound outflow, Crowd bearish (contrarian bullish but crowd follows trend?). Reversal clues argue against simple trend down. Prob ~25%.
    - **Range Bound (Oscillation):** Box 23748-24091. Oscillation Score 0 (below threshold 2). Range expanding, Volume expanding. Low prob. ~10%.

    Wait, `derived.box.open_votes`: Up 2, Down 4. Bias Down (Low Open).
    `derived.reversal_risk_score`: 3 (High). Favors Reversal paths (High Open Low Walk / Low Open High Walk).
    `derived.retail_proxies.contrarian_side`: 偏多 (Bullish contrarian).
    `derived.structure.bear_heavy_band`: 24000-24099 (Resistance above).
    `derived.structure.bull_heavy_band`: 22800-22899 (Support far below).

    Let's refine probabilities.
    Base Bias: Low Open (Votes Down 4 vs Up 2, NQ -1%, A50 -0.8%).
    Reversal Risk High (3).
    Contrarian Bullish.
    Last Day Path: Low Open High Walk.

    Scenario A: Low Open (High Prob).
      - Path 1: Low Open High Walk (Reversal/Bounce). Supported by Contrarian, Last Day Pattern, Reversal Score. **35%**.
      - Path 2: Low Open Low Walk (Trend). Supported by Futures momentum, Southbound outflow, Crowd Bearish. **25%**.
    Scenario B: High Open (Low Prob).
      - Path 3: High Open Low Walk (Reversal/Fade). Supported by Reversal Score, Resistance (Bear Heavy Band nearby). **20%**.
      - Path 4: High Open High Walk (Momentum). Weak support. **5%**.
    Scenario C: Range Bound.
      - Path 5: Oscillation. Score 0, Range/Vol expanding. **15%**.

    Sum = 100%.
    Reversal Prob = High Open Low Walk (20%) + Low Open High Walk (35%) = 55%.
    Osc Prob = 15%.
    Direction: Low Open (Low Open High Walk + Low Open Low Walk = 60%).
    Intraday: Low Open High Walk (35% highest single).

    `gap_range`: NQ -1.03%, A50 -0.79%. HSI Beta ~0.5-0.6 to NQ. HSI Close 23919. NQ Fut -1.03% -> ~ -250 pts? A50 -0.79%. Gap range -200 to -50? Or -250 to -80? Let's use -200 to -50.
    `base_low`/`base_high`: Derived says `base_low`/`base_high` not explicitly in derived but `box` is 23748-24091. `technicals` recent high 24139, low 22803. `ladder` supports 24091, 24049, 23919, 23748. Full day range maybe 23700-24200? `derived.box.box_note` says box is not full day range. `validation` says `base_low/base_high` must be derived. I will estimate based on 5-day avg range 343 pts. Center ~23920. +/- 170 -> 23750 - 24090. But spot is 24659 (intraday today). Target date is Nov 6. Reference close for prediction is `derived.open_bias.hk_reference_close` = 23919.5 (Nov 4 Close). Wait, `timing.cash_as_of` is 2026-11-05. `hsi_cash` is 24659 (Nov 5 intraday). `derived.open_bias.hk_reference_close` is 23919.5 (Nov 4 Close). The prediction is for Nov 6 Open vs Nov 5 Close? Or Nov 6 Open vs Nov 4 Close?
    `timing.target_date`: 2026-11-06. `timing.reference_date`: 2026-11-05. `timing.last_trade_date`: 2026-11-04.
    `validation.notes`: "採集時恒指在盤中：今日漲跌幅為「進行中」口徑，預測與回填對應下一交易日開盤".
    So prediction is for **Nov 6 Open** vs **Nov 5 Close (which is not final yet)**.
    However `derived.open_bias.hk_reference_close` = 23919.5 (Nov 4 Close).
    `futures.hsi_cash.last` = 24659 (Nov 5 12:05).
    This is tricky. The program uses Nov 4 Close as reference for `derived` calculations (ADR discount, etc). But the actual gap for Nov 6 will be vs Nov 5 Close.
    I must use `derived.open_bias.hk_reference_close` (23919.5) for consistency with `derived` calculations (gap_range, box_low/high).
    `derived.box.ref_close` = 23919.5.
    `derived.box.box_low` = 23748, `box_high` = 24091.
    `gap_range` should be relative to 23919.5.
    NQ Fut -1.03% (28273 vs 28566). HSI Beta ~0.5. 23919 * 0.5 * -1.03% ~ -123 pts. A50 -0.79%. Gap range -150 to -50.
    Let's set `gap_range=-150~-50`.

    `base_low`/`base_high`: Full day range for Nov 6. 5-day avg range 343 pts. VIX Fut up slightly. Est 350 pts. Center 23920. Range 23745 - 24095. Close to Box.
    `prob`: Probability of base case (Intraday path). Intraday = Low Open High Walk (35%). So prob=0.35? Or `prob` = `path_probs[intraday]`. The instruction says `prob` = baseline scenario that path's probability. Baseline intraday path is Low Open High Walk (35%). So `prob=0.35`.
    `key_signal`: Must be from allowed list. `nq_futures`, `es_futures`, `a50_futures`, `adr_ext`, `kweb`, `us_megacap`, `southbound`, `cbbc_bull`, `cbbc_bear`, `vix_fut`. Since not pre-open, `night_futures`/`basis` prohibited. I'll use `nq_futures` (primary driver) or `adr_ext`. `nq_futures` is good.

    **Structured Prediction Line:**
    【預測】direction=低開; gap_range=-150~-50; intraday=低開高走; path_probs=高開高走:0.05,高開低走:0.20,低開高走:0.35,低開低走:0.25,區間震盪:0.15; reversal_prob=0.55; osc_prob=0.15; base_low=23745; base_high=24095; prob=0.35; key_signal=nq_futures

    Check constraints:
    - `reversal_prob` = High Open Low Walk + Low Open High Walk = 0.20 + 0.35 = 0.55. OK.
    - `osc_prob` = 0.15. OK.
    - `path_probs` sum = 1.0. OK.
    - `direction` = 低開 (Low Open High Walk + Low Open Low Walk = 0.60 > 0.5). OK.
    - `intraday` = 低開高走 (Highest single path). OK.
    - `gap_range` relative to 23919.5. OK.
    - `base_low`/`base_high` full day range. OK.
    - `key_signal` valid. OK.

Now I will write the report module by module.
```

</details>
