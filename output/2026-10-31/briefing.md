# 每日港股簡報（2026-10-31，採集於非交易日/休市）

> 數據時點：港股 2026-10-30 收盤 ｜ 美股收市 Oct 30 04:47PM EDT ｜ 採集 2026-10-31 05:45 UTC
> 採集時窗：非交易日/休市（2026-10-31 13:45（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集日非交易日或當日休市：預測對應下一交易日開盤（美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值）

**數據可用性提示：**

- 數據校驗：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）；數字溯源可疑：9988（上下文：…- **阿里巴巴 (9988/BABA)…）；數字溯源可疑：9618（上下文：…- **京東 (9618/JD)**…）；數字溯源可疑：9888（上下文：…- **百度 (9888/BIDU)…）；數字溯源可疑：9999（上下文：…- **網易 (9999/NTES)…）；數字溯源可疑：1398（上下文：…005 +0.15%、00939 +1.28%、01398 +1.48…）；數字溯源可疑：1299（上下文：…1.48%、03988 +0.16%），友邦 (01299) 大漲 5…）；數字溯源可疑：883（上下文：…能源**：美股能源 +1.91%，港股中海油 (00883) +2.9…）；數字溯源可疑：2020（上下文：…*內房/消費**：無直接美股對標，美團、安踏 (02020 +4.06…）
## 1. 隔夜美股盤後分析

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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
| **標普500期貨**（連續報價，覆蓋盤后與亞洲時段） | 7,608.31 | -145.94 | -1.88% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **納斯達克期貨**（連續報價，覆蓋盤后與亞洲時段） | 28,520.48 | -1,041.52 | -3.52% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **道瓊斯期貨**（連續報價，覆蓋盤后與亞洲時段） | 51,909.84 | -602.16 | -1.15% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **VIX期貨**（連續報價，覆蓋盤后與亞洲時段） | 20.04 | 1.89 | +10.40% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **富時A50期貨**（連續報價，覆蓋盤后與亞洲時段） | 12,816.72 | 7.72 | +0.06% | 不適用（本身就是連續價） | — | 2026-10-31 05:14:58（北京時間） |

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。

**結論：美股三大指數集體大幅收跌，科技權重股領跌；盤後普遍窄幅反彈，但納指期貨（NQ）延續跌勢，VIX期貨大漲，風險厭惡情緒升溫，對亞太市場構成明顯利空傳導。**

**關鍵數據支撐：**
- 三大指數收盤（`us_market.indices`）：道瓊斯 -1.09%（`dji.pct`）、標普500 -1.82%（`spx.pct`）、納指 -2.86%（`ixic.pct`），成交量放大（納指量 77.1 億股）。
- 板塊表現（`us_market.sectors`）：科技（XLK）常規盤 -4.89%，盤後 +0.43%（`after_hours.pct`）；能源（XLE）常規盤 +1.91%，盤後 +0.13%；金融（XLF）常規盤 -0.76%，盤後 +0.12%。科技盤後微幅收復，但幅度有限。
- 七巨頭（`us_market.megacap`）：常規盤全線下跌（NVDA -4.22%、AAPL -1.23%、MSFT -1.55%、GOOGL -1.40%、AMZN -1.41%、META -1.53%、TSLA -0.87%）；盤後多數小幅反彈（NVDA +0.30%、MSFT +0.19%、GOOGL +0.58%），META 盤後續跌 -0.16%。
- 期指方向（`us_futures.futures`，近 24 小時連續）：ES -1.88%、NQ -3.52%、YM -1.15%，顯示亞洲時段風險偏好進一步惡化；VIX期貨 +10.40%（`VIX期貨.pct`），恐慌情緒顯著升溫；A50期貨 +0.06%（`富時A50期貨.pct`），相對抗跌。
- **盤後口徑**：`timing.ah_status`=settled，`timing.us_phase`=us_closed，`timing.us_phase_note`="美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值"。美股盤後已於 2026-10-30 20:00 ET 結束，數據為最終值。

**傳導判斷：** 隔夜美股深幅回調，期指延續跌勢且波動率飆升，預期對港股開盤構成**明顯下行壓力**，科網板塊承接力將受考驗。

---

## 2. 宏觀與資產
**結論：長端美債收益率維持高位，美元指數微跌，大宗商品分化（油升金跌），VIX期貨大漲確認風險厭惡，VIX現貨數據異常僅供參考。**

**關鍵數據支撐：**
- 美債收益率（`rates_assets.yields`，日期 2026-10-31）：10Y 4.929%（`y10`）、5Y 4.721%（`y5`）、3M 3.973%（`y3m`）；2Y 數據暫缺。長端利率高企，對高估值科技股估值構成壓制。
- 美元指數（`rates_assets.dxy`）：101.88（`last`），-0.16%（`pct`），as_of 2026-10-30。
- WTI原油（`rates_assets.commodities.WTI原油`）：102.91（`last`），+0.89%（`pct`）。
- COMEX黃金（`rates_assets.commodities.COMEX黃金`）：3884.28（`last`），-3.65%（`pct`），大幅回落。
- VIX：現貨 19.42（`rates_assets.vix.last`），+12.91%（`pct`），**該數據異常，僅供參考**（`suspect`=true，單日漲幅超閾值）；期貨 20.04（`us_futures.futures.VIX期貨.last`），+10.40%（`pct`），以期貨為準確認波動率急升。
- VHSI：本期數據暫缺。

---

## 3. ADR 盤前折價

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | ADR常規收盤 | 折算港幣 | 折溢價(常規盤) | ADR盤後 | 盤後折算 | 盤後折溢價 | 港股參考收(來源) |
|---|---|---|---|---|---|---|---|
| 騰訊控股 | 49.06 | 384.84 | +0.32% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 383.60（tencent_daily_k[2026-10-30]） |
| 阿里巴巴-W | 98.04 | 96.13 | -0.95% | 97.99 | 96.08 | -1.00% | 97.05（tencent_daily_k[2026-10-30]） |
| 美團-W | 18.31 | 71.81 | +0.30% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 71.60（tencent_daily_k[2026-10-30]） |
| 京東集團-SW | 25.68 | 100.72 | +0.32% | 25.65 | 100.60 | +0.20% | 100.40（tencent_daily_k[2026-10-30]） |
| 百度集團-SW | 76.40 | 74.91 | -1.04% | 76.56 | 75.07 | -0.83% | 75.70（tencent_daily_k[2026-10-30]） |
| 網易-S | 113.64 | 178.28 | +0.90% | 113.64 | 178.28 | +0.90% | 176.70（tencent_daily_k[2026-10-30]） |
| 拼多多 | 暫缺 | 暫缺 | 暫缺 | — | — | — | 暫缺（—） |

> USDHKD = 7.8442（06:59:50，中間價口徑）

**結論：核心權重 ADR 盤後折溢價普遍轉弱或折價擴大，阿里巴巴、百度折價明顯，騰訊、美團因 OTC 無盤後價格，參考 KWEB 盤後 -0.4%、FXI +0.06%，綜合指向港股權重股開盤承壓。**

**關鍵數據支撐（逐隻對比常規盤與盤後折溢價）：**
- **騰訊 (0700/TCEHY)**：常規盤溢價 +0.32%（`adr.rows[0].regular.discount_pct`），OTC 無盤後（`ah_note`="OTC ADR，無正式盤後時段"），參考 KWEB/FXI。
- **阿里巴巴 (9988/BABA)**：常規盤折價 -0.95%（`regular.discount_pct`），盤後折價擴大至 -1.00%（`after_hours.discount_pct`，`discount_pct_ah`），ADR 相對港股弱勢延續。
- **美團 (3690/MPNGY)**：常規盤溢價 +0.30%（`regular.discount_pct`），OTC 無盤後（`ah_note`="OTC ADR，無正式盤後時段"）。
- **京東 (9618/JD)**：常規盤溢價 +0.32%，盤後溢價收窄至 +0.20%（`discount_pct_ah`）。
- **百度 (9888/BIDU)**：常規盤折價 -1.04%，盤後折價收窄至 -0.83%（`discount_pct_ah`），但仍處折價區間。
- **網易 (9999/NTES)**：常規盤溢價 +0.90%，盤後持平。
- **中概指數代理**：KWEB 盤後 -0.40%（`us_afterhours.rows[8].after_hours.pct`），FXI 盤後 +0.06%（`us_afterhours.rows[9].after_hours.pct`）。

**判斷：** 除京東、百度盤後折價收窄外，阿里巴巴折價擴大、KWEB 走弱，權重股 ADR 盤後整體偏弱，**更貼近港股今日開盤參考**。

---

## 4. 夜期與期指

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,330.20（42.20 / +0.18%） |
| 期貨數據時點 | 2026-10-31 02:58:46 |
| 恒指現貨收盤 | 23,294.42（+1.46%，as_of 2026-10-30） |
| 期現基差 | +35.78 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |

**結論：恒指夜期收 23330，較現貨收盤 (23294) 升水 36 點（`futures.basis`），夜盤微漲 0.18%（`futures.futures.pct`），但升水幅度收窄，且美股期指大跌，預期今日開盤將面臨回補基差或低開壓力。**

**關鍵數據支撐：**
- 恒指期貨最新 23330.2（`futures.futures.last`，時間 2026-10-31 02:58:46），恒指現貨收盤 23294.42（`futures.hsi_cash.last`，日期 2026-10-30）。
- 基差 +35.78 點（`futures.basis`），期貨升水，但較前一日收盤基差有隱含收窄跡象（現貨昨日大漲 336 點，期貨夜盤僅漲 42 點）。
- 成交量 16899 張（`futures.futures.volume`），持倉量（OI）本期數據暫缺（`futures.oi_note`）。
- **開盤指向：** 夜期雖收於現貨上方，但美股期指（NQ -3.52%）大幅走低，預期現貨開盤將向期貨回補或低開，基差修復壓力在下方。

---

## 5. 南向資金

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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

> 口徑：億元人民幣（東財 datacenter 淨買入口徑，百萬元÷100）；源：eastmoney_datacenter_RPT_MUTUAL_DEAL_HISTORY

**結論：南向資金連續 10 個交易日淨流出（`southbound.flow.south_streak_days`），最新單日淨流出 35.6 億元（`southbound.latest.total`），5 日累計流出 110.36 億（`southbound.flow.south_5d_sum`），承接力持續走弱。**

**關鍵數據支撐：**
- 最新結算日（2026-10-30，`southbound.latest.date`）：滬港 -22.61 億、深港 -12.98 億，合計 -35.6 億（`total`），成交額 741.91 億（`deal`）。
- 歷史序列（`southbound.history`）：自 10 月 16 日起連續 10 日淨流出（`southbound.flow.south_streak_dir`="流出"，`south_streak_capped`=true），單日流出規模擴大（10/22 達 -92.18 億）。
- **趨勢判斷：** 連續雙位數交易日流出，且近期無轉正跡象，短期內對港股構成持續邊際利空。

---

## 6. 權重板塊速覽

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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

**結論：科網面臨美股技術性賣壓與 ADR 折價雙重打擊；金融、能源、消費相對抗跌；內房缺乏催化劑，整體偏防守。**

**重點觀察方向：**
- **科網（權重最大）**：美股科技常規盤 -4.89%（`us_market.sectors.科技.pct`），盤後僅回補 +0.43%；阿里巴巴 ADR 盤後折價 -1.00%、騰訊無盤後但 KWEB -0.40%。港股昨日逆勢上漲（0700 +1.59%、9988 +0.99%、3690 +3.47%、1810 +3.12%），今日面臨**追高回吐與美股跟跌**雙重壓力。
- **金融**：美股金融 -0.76% 盤後企稳；港股銀行股普漲（00005 +0.15%、00939 +1.28%、01398 +1.48%、03988 +0.16%），友邦 (01299) 大漲 5.23%，板塊具防守屬性，關注匯率與息差預期。
- **能源**：美股能源 +1.91%，港股中海油 (00883) +2.92%，油價支撐下相對強勢。
- **內房/消費**：無直接美股對標，美團、安踏 (02020 +4.06%) 昨日領漲，今日需驗證成交量能否配合，否則易成「高開低走」誘多陷阱。
- **推測：** 科網開盤低開機率高，金融、能源或成資金避風港，全天波動率預期放大（VIX期貨 +10.4%）。

---

## 7. 港股今日焦點
**結論：亞太主要指數昨日全線大跌，A 股跌幅深，港股昨日獨立走強但夜期未延續漲勢，今日焦點在於「能否守住 23000 關口」及「南向資金是否止血」。**

**關鍵數據支撐：**
- 亞太指數（`global.asia`，均為 `session_state`="已收盘"，即 10/30 收盤）：日經 -2.12%（`日經225.pct`）、韓國 -3.48%（`韓國KOSPI.pct`）、台灣 -2.49%（`台灣加權.pct`），泛亞風險釋放劇烈。
- A 股（`global.a_share`，10/30 收盤）：上證 -1.44%、深證 -2.73%、創業板 -4.13%，滬深 300 權重股明顯殺跌，對港股情緒構成拖累。
- 港股昨日（10/30）表現：恒指 +1.46%（`hsi_history.HSI[11].pct` 近似，實際收盤 23294.42），成交 2143 億港元（`amount_yi_hkd`），量能較前 4 日放大（`hsi_history` 序列）。
- **今日焦點（推測）：**
  1. **開盤缺口**：美股期指隱含缺口約 -300 至 -400 點，港股能否低開企穩 23000 上方。
  2. **南向資金**：連 10 日流出能否出現單日轉正信號（需關注盤中實時數據）。
  3. **科網 ADR 兌現**：阿里、百度折價能否收窄，騰訊、美團能否跟隨 KWEB/FXI 企穩。
  4. **波動率交易**：VIX 期貨飆升，牛熊證街貨重倉帶（見模組 9）將主導日內波動節奏。

---

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | 參與者 | 持股(股) | 增減 | 增減% | 佔比 |
|---|---|---|---|---|---|
| 00700 | CITIBANK N.A. | 601,559,508 | +486,301 | +0.08% | 6.61% |
| 00700 | GOLDMAN SACHS (ASIA) SECURITIES LTD | 365,628,657 | -408,583 | -0.11% | 4.02% |
| 00700 | MORGAN STANLEY HONG KONG SECURITIES LTD | 315,895,611 | +268,242 | +0.09% | 3.47% |
| 00700 | CHINA SECURITIES DEPOSITORY AND CLEARING | 622,161,592 | +231,764 | +0.04% | 6.84% |
| 09988 | UBS SECURITIES HONG KONG LTD | 591,150,928 | -4,937,540 | -0.83% | 2.97% |
| 09988 | CITIBANK N.A. | 2,717,702,750 | +3,240,504 | +0.12% | 13.65% |
| 09988 | GOLDMAN SACHS (ASIA) SECURITIES LTD | 145,052,756 | +2,985,164 | +2.10% | 0.72% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING | 967,104,625 | -591,041 | -0.06% | 4.85% |
| 03690 | CITIBANK N.A. | 473,661,517 | -3,957,886 | -0.83% | 7.67% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING | 465,804,180 | +3,442,730 | +0.74% | 7.54% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING | 693,673,963 | -939,730 | -0.14% | 11.23% |
| 03690 | UBS SECURITIES HONG KONG LTD | 126,139,393 | -654,437 | -0.52% | 2.04% |
| 00005 | STANDARD CHARTERED BANK (HONG KONG) LTD | 238,374,110 | -1,172,260 | -0.49% | 1.39% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING | 97,221,803 | +1,166,800 | +1.22% | 0.56% |
| 00005 | THE HONGKONG AND SHANGHAI BANKING | 1,654,193,060 | -1,050,439 | -0.06% | 9.65% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING | 1,431,417,066 | +472,800 | +0.03% | 8.35% |
| 00939 | UBS SECURITIES HONG KONG LTD | 1,072,872,736 | +20,371,296 | +1.94% | 0.44% |
| 00939 | STANDARD CHARTERED BANK (HONG KONG) LTD | 2,729,367,455 | -15,376,061 | -0.56% | 1.13% |
| 00939 | THE HONGKONG AND SHANGHAI BANKING | 33,957,406,721 | +13,250,457 | +0.04% | 14.12% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING | 31,123,687,276 | +4,137,000 | +0.01% | 12.94% |
| 01398 | THE HONGKONG AND SHANGHAI BANKING | 24,609,371,793 | +16,696,820 | +0.07% | 28.35% |
| 01398 | UBS SECURITIES HONG KONG LTD | 939,222,806 | +10,521,961 | +1.13% | 1.08% |
| 01398 | CHINA SECURITIES DEPOSITORY AND CLEARING | 29,105,092,584 | -9,471,000 | -0.03% | 33.53% |
| 01398 | CITIBANK N.A. | 6,291,492,324 | -9,153,514 | -0.14% | 7.24% |
| 00941 | UBS SECURITIES HONG KONG LTD | 126,672,904 | -3,639,356 | -2.79% | 0.58% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING | 2,013,518,053 | +3,171,791 | +0.16% | 9.28% |
| 00941 | THE HONGKONG AND SHANGHAI BANKING | 756,764,032 | -1,306,985 | -0.17% | 3.48% |
| 00941 | BANK OF CHINA (HONG KONG) LTD | 319,528,099 | -803,530 | -0.25% | 1.47% |
| 02318 | THE HONGKONG AND SHANGHAI BANKING | 3,021,967,363 | -5,751,420 | -0.19% | 40.57% |
| 02318 | STANDARD CHARTERED BANK (HONG KONG) LTD | 221,474,986 | +2,106,416 | +0.96% | 2.97% |
| 02318 | CHINA SECURITIES DEPOSITORY AND CLEARING | 722,511,992 | +1,371,500 | +0.19% | 9.70% |
| 02318 | CITIBANK N.A. | 639,209,137 | -1,290,020 | -0.20% | 8.58% |

> 差分區間：2026-10-29 → 2026-10-30；此表由程式按兩日快照差分產生，是模塊 8 的信號來源。

**結論：10/29→10/30 差分顯示北向（中登）對騰訊、阿里、美團、工行呈現分歧操作，外資券商（UBS、Citi、GS）活躍度高，方向不一，整體無明確一致增減倉信號。**

**關鍵數據支撐（`ccass_diff.moved`，單位：股）：**
- **騰訊 (00700)**：中登 (A00003) +23.2 萬、Citi +48.6 萬、MS +26.8 萬、UBS +17.5 萬；中登 (A00004) -22.7 萬、GS -40.9 萬。北向與外資分歧。
- **阿里 (9988)**：UBS 大幅減持 -493.8 萬（佔比 -0.83%）、Citi +324.1 萬、GS +298.5 萬。UBS 減倉顯著。
- **美團 (3690)**：Citi -395.8 萬、中登 (A00003) +344.3 萬、中登 (A00004) -94.0 萬、UBS -65.4 萬。Citi 大賣、北向 (A00003) 大買對沖。
- **滙豐 (00005)**：中登 (A00004) +116.7 萬（+1.22%）、渣打 -117.2 萬、滙豐自營 -105.0 萬。北向 (A00004) 明確加倉。
- **建行 (00939)**：UBS +2037.1 萬（+1.94%）、渣打 -1537.6 萬、滙豐 +1325.0 萬。外資銀行間博弈激烈。
- **工行 (01398)**：滙豐 +1669.7 萬、UBS +1052.2 萬、中登 (A00003) -947.1 萬、Citi -915.4 萬。北向 (A00003) 減持，滙豐/UBS 增持。
- **平安 (02318)**：滙豐 -575.1 萬、渣打 +210.6 萬、中登 (A00003) +137.2 萬、Citi -129.0 萬。

**提示：** 僅解讀 `ccass_diff.moved` 差分，靜態托管結構（`ccass.data`）不代表增減倉方向。

---

## 9. 牛熊證街貨分布分析
**結論：熊證佔比 56.8% 顯著高於牛證 43.2%（`cbbc_street.ratio`），熊證街貨六日連續遞增（7329→10148，`cbbc_street.history.bear`），牛證街貨雖增但增速較慢（7505→7709，`history.bull`），上方阻力沉重（23800-23899），下方支撐較遠（22500-22599），短期傾向震盪下行。**

**關鍵數據支撐：**
- **街貨比例**：牛 43.2% : 熊 56.8%（數據日期 2026-10-30 收市後）。
- **重貨帶**：牛證下方重貨 22500-22599（`bull_heavy.band`，1003.7 張），距現貨 23294 約 **745 點**（`structure.dist_to_bull_heavy_pts`）；熊證上方重貨 23800-23899（`bear_heavy.band`，986.3 張），距現貨約 **555 點**（`structure.dist_to_bear_heavy_pts`）。
- **六日趨勢（`cbbc_street.history`，舊→新）**：
  - 牛證：7505 → 7035 → 7102 → 7819 → 7469 → **7709**（`bull_6d_trend`="递增"，`bull_6d_from_to`）。
  - 熊證：7329 → 8244 → 8337 → 8711 → 9378 → **10148**（`bear_6d_trend`="递增"，`bear_6d_from_to`）。
- **風險位**：上方 23800-23900 熊證密集區為短線強阻力，殺熊觸發點；下方 22500-22600 牛證支撐，距離較遠，殺牛風險相對較低但一旦觸及加速下行。

---

## 10. 關鍵支持/阻力位
**結論：綜合期貨基差、牛熊街貨帶、均線與近期價格結構，關鍵位如下：**

- **阻力位**：
  1. **23800-23899**：熊證最重倉帶（986.3 張），結合 10/22 高點 23513 及 MA10 23333（`technicals.ma10`）上方壓力帶。
  2. **23400-23450**：昨日日內高點（`hsi_history.HSI[11].high`=23400）及夜期高點（`futures.futures.high`=23428）雙頂區域。
- **支持位**：
  1. **23120**：MA5（`technicals.ma5`），短線多頭生命線。
  2. **22950-23000**：昨日收盤位 (23294) 回落 300 點整數關口，亦為 10/29 收盤 (22958) 附近。
  3. **22800-22880**：10/22 低點 (22879) 及 10/23 低點 (22804) 形成的雙底區域，近期箱體底部。
  4. **22500-22600**：牛證重貨強支撐（`structure.bull_heavy_band`），距現貨 745 點，屬中線關鍵防線。

---

## 11. 開盤預測總結（目標交易日：2026-11-02）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | -1.74 |
| 七巨頭盤後漲跌幅均值 % | +0.19 |
| ADR 正式盤折溢價均值 % | -0.03 |
| ADR 盤後折溢價均值 %（覆蓋 4/有盤後之 ADR） | -0.18 |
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
| 牛證六日街貨趨勢 | 递增 |
| 熊證六日街貨趨勢 | 递增 |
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

**反轉/延續線索（程式按閾值生成）：**

- 美股七巨頭常規盤（-）與盤後（+）方向相反 → 隔夜方向未獲盤后確認，高/低開後延續性存疑
- 上一交易日為「高開高走」单边（跳空 +53 點、收盤較開盤 +283 點）→ 趋势延续中，反轉需要新的催化
- 南向連續 ≥10 日流出淨流出（5 日合計 -110.36 億）→ 承接力弱，反彈高度受限（高開低走概率上升）
- VIX 期貨 +10.40%（升波）→ 波動放大，日內反抽/杀跌更容易走扩

**四條開盤路徑的證據骨架（程序側，概率由模型填）：**

| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |
|---|---|---|---|
| 高開高走 | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 上行日內票 3：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 555 點（殺熊已部分兑现）、七巨頭盤後均值轉漲 | __ |
| **高開低走（反轉）** | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 下行日內票 4：牛證街貨六日遞增（回落重貨帶可觸發殺牛）、牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **低開高走（反轉）** | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 上行日內票 3：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 555 點（殺熊已部分兑现）、七巨頭盤後均值轉漲 | __ |
| 低開低走 | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 下行日內票 4：牛證街貨六日遞增（回落重貨帶可觸發殺牛）、牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 284 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 3 vs 下行票 4） | __ |

> 反轉共振計分 3/4；震盪共振計分 0/4（開盤票差 2、昨日振幅/近5日均值 59.0%、量能/近5日 1.14 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。

**本節預測對象為 2026-11-02（周一）開盤。程式已注入派生指標與五條路徑證據骨架（`derived`），以下按五條路徑給出概率、條件與信號。**

### 五條路徑概率分佈
| 路徑 | 概率 | 核心邏輯（引用 `derived` 線索） |
|------|------|--------------------------------|
| **低開低走（趨勢向下）** | **40%**（基準情景） | 1. `open_bias`：NQ -3.52%、ES -1.88%、ADR AH 平均折價 -0.18%、KWEB -0.4% → 開盤方向票「下」4票 vs「上」2票（`box.open_votes`）。<br>2. `flow`：南向連續 10 日流出、5日累計 -110 億（`south_5d_sum`），承接力極弱。<br>3. `structure`：熊證街貨 6 日暴增 38%（7329→10148），上方阻力 23800 沉重；牛證支撐 22500 遠在下方。<br>4. `reversal_clues`：VIX期貨 +10.4% 波動擴張，利空展延。 |
| **低開高走（逢低吸納/反轉）** | **30%**（反轉路徑） | 1. `reversal_risk_score`=3，**反轉概率上升**（`derived.reversal_risk_score`≥2）。<br>2. `last_day_path`="高開高走"（跳空 +53、收盤較開盤 +283），短線動能強，超跌反彈意願存。<br>3. `open_bias`：A50 期貨 +0.06%、FXI AH +0.06%、XLK AH +0.43%，邊際企穩信號。<br>4. `structure`：牛證街貨 6 日同步遞增（7505→7709），散戶逢低吸籌意願未絕。 |
| **區間震盪（箱體拉鋸）** | **15%** | 1. `box.oscillation_score`=0，**未達 ≥2 門檻**，但 `open_votes.balance`=2 顯示多空分歧。<br>2. 隱含跳空（參考 NQ -3.5% 折算約 -350 點）大於近 5 日平均振幅 284 點（`box.avg_range_5d_pts`）的 0.5 倍，**不符合**震盪「隱含跳空小」條件。<br>3. 昨日振幅 452 點（`box.last_range_pts`）大於 5 日均值 284 點（`range_vs_avg5_pct`=59%），**波動擴張非收縮**，成交額 2143 億大於 5 日均值 1879 億（`turnover_ratio_vs_5d`=1.14），**非縮量**。故震盪概率較低。 |
| **高開低走（利好出盡）** | **10%** | 需美股期指轉升、ADR 盤後大幅轉溢價、南向單日大幅流入，**目前均無跡象**。 |
| **高開高走（趨勢延續）** | **5%** | 需夜期大幅升水、南向轉流入、VIX 回落，**條件全不具備**。 |

### 各路徑觸發條件、確認信號與失效條件
1. **低開低走（40%）**  
   - **觸發**：開盤缺口 ≤ -200 點（參考 `gap_range`），開盤 30 分鐘內恒指跌破 MA5 (23120) 且成交額 ≥ 50 億/半小時。  
   - **確認**：南向資金實時流出延續、熊證街貨盤中續增、NQ 期貨亞市時段再創新低。  
   - **失效**：開盤 30 分鐘收回缺口站上 23200、南向轉正流入超 10 億。

2. **低開高走（30%）**  
   - **觸發**：低開 150-300 點，開盤 15 分鐘出現長下影線、成交額放大（> 80 億/15min）。  
   - **確認**：南向資金實時由流出轉流入、科網權重股（0700/9988/3690/1810）逐級企穩、NQ 期貨回升轉綠。  
   - **失效**：開盤後繼續創新低、跌破 22950 關口、南向流出加速。

3. **區間震盪（15%）**  
   - **觸發**：平開或微低開（|缺口|≤30 點），開盤 30 分鐘振幅 < 100 點。  
   - **確認**：價格在 23100-23300 窄幅整理、成交額萎縮至 5 日均值以下、牛熊證街貨無明顯變化。  
   - **失效**：單邊突破 23350 或 23050 並放量。

4. **高開低走（10%）** / **高開高走（5%）**：概率極低，僅作極端情景備案，條件同上文相反。

### 關鍵風險提示
- `derived.reversal_risk_score`=3，**必須明確指出「反轉（低開高走）概率上升至 30%」**，引用線索：美股常規盤/盤後方向相反、南向連續 10 日流出、VIX 期貨升波、昨日單邊高開高走後繼乏力。
- `derived.box.oscillation_score`=0，**區間震盪概率僅 15%**，因波動擴張、量能放大、開盤方向票傾空。

### 今日重點觀察清單（3-5 條）
1. **恒指開盤缺口大小與 MA5 (23120) 爭奪**：缺口 > 300 點且跌破 MA5 → 低開低走確認；缺口 < 200 點且企穩 MA5 → 低開高走機會增大。
2. **南向資金實時流向（10:00、10:30、11:00 節點）**：連 10 日流出能否出現單日轉正，是反轉關鍵鑰匙。
3. **科網四巨頭（0700/9988/3690/1810）成交量價配合**：若低開後量縮價穩，為吸籌；若量增價跌，為派發。
4. **NQ 期貨亞市時段（09:00-12:00 HKT）走勢**：NQ 若回升轉正，港股科網聯動反彈概率大增。
5. **牛熊證街貨即時變化**：留意 23800 熊證重倉帶是否被衝擊（殺熊），或 22500 牛證支撐是否被試探（殺牛）。

---

【預測】direction=低開; gap_range=-350~-150; intraday=低開低走; reversal_prob=0.30; osc_prob=0.15; base_low=22800; base_high=23200; prob=0.40; key_signal=us_futures.futures.納斯達克期貨.pct

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules strictly, using the data provided, referencing fields in parentheses, and outputting in Traditional Chinese with Markdown formatting. The final output must include a structured prediction line.

Let me analyze the data first.

**Timing Context:**
- `timing.target_date`: "2026-11-02" (Monday). The briefing is for the open of Nov 2.
- `timing.us_phase`: "us_closed" (US market closed, data is from last trading day Oct 30).
- `timing.ah_status`: "settled" (US after-hours settled for Oct 30).
- `timing.hk_phase`: "non_session" (HK market closed, weekend).
- `timing.collected_local`: "2026-10-31 13:45" (Saturday afternoon HK time).

**Module 1: Overnight US Market Analysis**
- Indices (Oct 30 close): DJI -1.09%, SPX -1.82%, IXIC -2.86%. Broad sell-off, tech heavy.
- Sectors: Tech (XLK) -4.89% regular, +0.43% AH. Energy (XLE) +1.91% regular, +0.13% AH. Financials (XLF) -0.76% regular, +0.12% AH.
- Megacaps: All down in regular (NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%). AH mostly slightly up (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, AMZN +0.19%, META -0.16%, TSLA +0.1%).
- Futures (as of 04:59 ET Oct 31): ES -1.88%, NQ -3.52%, YM -1.15%, VIX Fut +10.4%, A50 +0.06%.
- Transmission: US closed, futures point lower (ES/NQ down), VIX up sharply. A50 flat. Negative bias for Asia open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.929%, 5Y 4.721%, 3M 3.973%. (2Y missing). Curve steepening? 10Y-3M ~95bps.
- DXY: 101.88 (-0.16% as of Oct 30).
- WTI: 102.91 (+0.89%).
- Gold: 3884.28 (-3.65%).
- VIX: 19.42 (+12.91% as of Oct 30, **suspect** data flag). VIX Futures 20.04 (+10.4%).
- VHSI: N/A (write "暫缺").

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (0700/TCEHY): Regular discount +0.32% (implied 384.84 vs HK 383.6). OTC, no AH.
- Alibaba (9988/BABA): Regular discount -0.95% (implied 96.13 vs HK 97.05). AH discount -1.0% (implied 96.08). ADR weaker than HK close.
- Meituan (3690/MPNGY): Regular premium +0.3% (implied 71.81 vs HK 71.6). OTC, no AH.
- JD (9618/JD): Regular premium +0.32% (implied 100.72 vs HK 100.4). AH premium +0.2% (implied 100.6).
- Baidu (9888/BIDU): Regular discount -1.04% (implied 74.91 vs HK 75.7). AH discount -0.83% (implied 75.07). Narrowed discount in AH.
- NetEase (9999/NTES): Regular premium +0.9% (implied 178.28 vs HK 176.7). AH same.
- PDD: HK ref missing.
- KWEB AH -0.4%, FXI AH +0.06%.

**Module 4: Night Session & Futures**
- HSI Futures (Oct 31 02:58): 23330.2 (+0.18%, +42.2 pts). HSI Cash (Oct 30 close): 23294.42.
- Basis: +35.78 pts (Futures premium). Futures up slightly in night session while cash closed higher previous day.
- OI: 暫缺.

**Module 5: Southbound Funds**
- Latest (Oct 30): Total net outflow -35.6bn RMB (SH -22.61, SZ -12.98). 10 consecutive days of net outflow (streak 10 days, capped). 5-day sum -110.36bn.
- History shows persistent outflows recently.

**Module 6: Sector Outlook**
- Tech: US tech slammed (-4.89%), AH slight bounce (+0.43%). ADRs mixed (BABA discount widens, Tencent slight premium, Meituan premium). HK tech names (0700, 9988, 3690, 1810) rose Oct 30. Today: Pressure from US tech selloff, but HK outperformed yesterday. Watch ADR discounts.
- Financials: US financials -0.76%, AH flat. HK banks (00005, 00939, 01398, 03988) up ~0.15-1.5%. Ping An (02318) flat. AIA (01299) +5.23% (strong). Supportive.
- Energy: US Energy +1.91%. HK CNOOC (00883) +2.9%. Supportive.
- Property: No direct US proxy. HK property likely weak given sentiment.
- Consumption: US Staples +1.41%, Discretionary -0.71%. HK Anta (02020) +4.06%, Meituan +3.47%. Resilient.

**Module 7: HK Today Focus / Asia Market**
- Asia indices (Oct 30 close): Nikkei -2.12%, Kospi -3.48%, Taiwan -2.49%. All down sharply.
- A-shares (Oct 30 close): SH -1.44%, SZ -2.73%, ChiNext -4.13%. Sharp selloff.
- Focus: Negative overseas lead (US tech, Asia indices), Southbound outflow streak, A-share weakness. HK held up relatively well Oct 30 (+1.46%) but futures only +0.18% overnight. Gap down risk at open.

**Module 8: CCASS Core Holdings Changes**
- Status OK. Moved data available (Oct 29 -> Oct 30).
- 0700: Citi +486k, GS -408k, MS +268k, CSDCC (A00003) +231k, CSDCC (A00004) -226k, UBS +175k. Mixed.
- 9988: UBS -4.94M, Citi +3.24M, GS +2.99M, CSDCC (A00003) -591k, BNP +248k, HSBC -198k. Notable UBS reduction, GS increase.
- 3690: Citi -3.96M, CSDCC (A00003) +3.44M, CSDCC (A00004) -940k, UBS -654k, StanChart +190k, GS -106k. Citi big seller, Northbound (A00003) buyer.
- 00005 (HSBC): StanChart -1.17M, CSDCC (A00004) +1.17M, HSBC -1.05M, CSDCC (A00003) +473k, BoCHK +391k, BNP +356k. Northbound (A00004) buying.
- 00939 (CCB): UBS +20.4M, StanChart -15.4M, HSBC +13.3M, CSDCC (A00003) +4.1M, ICBC -3.0M, Citi +2.9M. UBS big buyer.
- 01398 (ICBC): HSBC +16.7M, UBS +10.5M, CSDCC (A00003) -9.5M, Citi -9.2M, CSDCC (A00004) +7.9M, StanChart +7.4M. HSBC/UBS buyers, Northbound (A00003) seller.
- 00941 (China Mobile): UBS -3.6M, CSDCC (A00003) +3.2M, HSBC -1.3M, BoCHK -804k, Citi +616k, CSDCC (A00004) -514k.
- 02318 (Ping An): HSBC -5.75M, StanChart +2.1M, CSDCC (A00003) +1.37M, Citi -1.29M, BNP +867k, CSDCC (A00004) -666k.

**Module 9: CBBC Street Distribution**
- Status OK. Date Oct 30.
- Ratio: Bull 43.2% : Bear 56.8% (Bear heavy).
- Bull Heavy Band: 22500-22599 (1003.7). Spot 23294. Distance ~745 pts below.
- Bear Heavy Band: 23800-23899 (986.3). Spot 23294. Distance ~555 pts above.
- 6-day History (Old->New): Bull: 7505 -> 7709 (Increasing). Bear: 7329 -> 10148 (Increasing sharply).
- Bear street goods increasing significantly, bull also increasing but slower. Bear/bull ratio rising. Resistance at 23800-23900 heavy. Support at 22500-22600.

**Module 10: Key Support/Resistance**
- HSI Cash Close Oct 30: 23294.
- Futures: 23330.
- Bull Heavy: 22500-22600 (Strong support).
- Bear Heavy: 23800-23900 (Strong resistance).
- Recent Range: Oct 22 low 22879, Oct 30 high 23400.
- MA5: 23120, MA10: 23333. Spot above MA5, below MA10.
- Derived box: avg_range_5d 284 pts. Last range 452 pts (expanding). Turnover rising.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived inputs:
  - `open_bias`: US megacap close -1.74%, AH +0.19%. ES -1.88%, NQ -3.52%, A50 +0.06%. ADR regular discount mean -0.025%, AH -0.182%. KWEB AH -0.4%, FXI AH +0.06%. `implied_gap_pts`: null (non-session).
  - `last_day_close_position`: 0.77 (Close near high of day Oct 30).
  - `last_day_path`: "高開高走" (Gap up +53, close-open +283).
  - `box`: avg_range_5d 284.3, last_range 452.1 (expanding), turnover rising. open_votes: up 2, down 4, balance 2. oscillation_score 0.
  - `structure`: Bull heavy 22500-22599 (dist 745), Bear heavy 23800-23899 (dist 555). Bull 6d trend "递增" (7505->7709), Bear 6d trend "递增" (7329->10148).
  - `flow`: South 5d sum -110.36, streak 10 days outflow.
  - `technicals`: HSI 5d chg +0.87%, spot vs MA5 +0.75%, MA5 23120, MA10 23333.
  - `reversal_risk_score`: 3.
  - `reversal_clues`: 
    1. US megacap regular (-) vs AH (+) opposite direction.
    2. Last day "高開高走" trend continuation, reversal needs catalyst.
    3. Southbound continuous >=10 days outflow (-110bn 5d) -> weak support, upside limited (high open low walk prob up).
    4. VIX Fut +10.4% -> vol expansion.

**Prediction Logic:**
- **Direction**: US futures down sharply (ES -1.88%, NQ -3.52%). A50 flat. ADR AH discounts mostly negative/wider (BABA -1.0%, BIDU -0.83%, KWEB -0.4%). Southbound outflow streak. Asia markets down Oct 30. Strong bias for **Low Open (低開)**.
- **Gap Range**: Futures imply ~-1.5% to -2% on HSI? HSI 23294 * -1.5% = -350 pts. NQ -3.5% is huge. But A50 flat. ADR discounts average -0.18% AH. Let's estimate gap -200 to -400 pts. `derived.open_bias.implied_gap_pts` is null. I'll use `gap_range=-350~-150`.
- **Intraday Path**: 
  - Reversal risk score 3 (high). Clues point to "High Open Low Walk" risk but we are predicting Low Open. So "Low Open High Walk" (逢低吸納) or "Low Open Low Walk" (趨勢向下).
  - Southbound outflow 10 days -> weak buying support -> favors Low Open Low Walk.
  - Bear street goods surging (10148 vs 7329 6 days ago) -> heavy resistance above, sellers active.
  - VIX up -> volatility.
  - Structure: Bear heavy band 23800-23900 is 555 pts away. Bull heavy 22500 is 745 pts below. Room to fall to support.
  - However, last day was "High Open High Walk" (strong close near high). Short term momentum up.
  - US tech AH bounce (+0.4% XLK) + A50 flat + FXI AH flat/slightly up -> some stabilization attempt.
  - **Probabilities**:
    - Low Open Low Walk (Trend Down): 40% (Strong overseas lead, southbound outflow, bear CBBC surge).
    - Low Open High Walk (Dip Buy): 25% (Oversold bounce, AH US tech bounce, A50 flat, HK outperformed Oct 30).
    - High Open Low Walk (Reversal): 10% (Unlikely given futures).
    - High Open High Walk: 5% (Very unlikely).
    - Range Bound (Oscillation): 20% (Oscillation score 0, but balance votes 2 vs 4 down. Range expanding though).
  - Wait, `derived.box.oscillation_score` is 0. `derived.box.open_votes` down 4 vs up 2.
  - `reversal_risk_score` 3 suggests reversal probability elevated. Since bias is low open, reversal would be "Low Open High Walk".
  - I will set:
    - Low Open Low Walk: 40%
    - Low Open High Walk: 30% (Reversal prob = 0.30? derived.reversal_risk_score 3 -> "反轉概率上升". Reversal paths are High Open Low Walk OR Low Open High Walk. Since open bias is Low, reversal = Low Open High Walk).
    - Range Bound: 15%
    - High Open Low Walk: 10%
    - High Open High Walk: 5%
  - `reversal_prob` = 0.30 (Low Open High Walk). `osc_prob` = 0.15.
  - `base_low` / `base_high`: Avg range 284. If open ~23000 (gap -300), range 23000 +/- 150 -> 22850 - 23150. Or wider given last range 452. Let's say 22800 - 23200.
  - `key_signal`: `us_futures.futures.納斯達克期貨.pct` (NQ futures) or `southbound.latest.total`. NQ is -3.52% huge. Southbound streak 10 days. I'll use `us_futures.futures.納斯達克期貨.pct`.

**Structured Prediction Line:**
【預測】direction=低開; gap_range=-350~-150; intraday=低開低走; reversal_prob=0.30; osc_prob=0.15; base_low=22800; base_high=23200; prob=0.40; key_signal=us_futures.futures.納斯達克期貨.pct

Wait, `intraday` must be one of the 5 paths. My base case (highest prob) is Low Open Low Walk (40%). So `intraday=低開低走`. `prob=0.40` (base scenario prob). `reversal_prob=0.30` (Low Open High Walk). `osc_prob=0.15`.

Let's write the report.

**Formatting Checklist:**
- Traditional Chinese.
- Markdown headers (##).
- Conclusion first in each module.
- Reference fields in parentheses.
- No fabricated numbers.
- "本期數據暫缺" where appropriate.
- Final prediction line exactly as specified.

**Module 1 Specifics:**
- `timing.us_phase` = "us_closed". `timing.us_phase_note` = "美股休市（非交易時段）：所見為最近一交易日的收盤/盤後最終值".
- `timing.ah_status` = "settled". "美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值".
- Indices: DJI, SPX, IXIC regular close values.
- Sectors: XLK, XLE, XLF etc regular vs AH.
- Megacaps: Regular vs AH.
- Futures: ES, NQ, YM, VIX Fut, A50 (from `us_futures.futures`).
- Transmission judgment.

**Module 2:**
- Yields: 10Y, 5Y, 3M (from `rates_assets.yields`). 2Y missing.
- DXY, WTI, Gold (from `rates_assets.commodities`, `rates_assets.dxy`).
- VIX spot (suspect), VIX Futures.
- VHSI: 暫缺.

**Module 3:**
- List each ADR: Regular discount, AH discount (if available), comparison.
- Tencent/Meituan OTC no AH (note `ah_note`).
- KWEB/FXI AH as proxy.

**Module 4:**
- Futures last, cash last, basis. OI 暫缺.

**Module 5:**
- Latest total, streak, 5d sum. History trend.

**Module 6:**
- Sectors outlook based on above.

**Module 7:**
- Asia indices (session_state "已收盘" -> last trading day performance).
- A-shares.
- Focus points.

**Module 8:**
- `ccass_diff.moved` interpretation. Highlight significant deltas.

**Module 9:**
- Ratio, bands, distances, 6-day trends (using `cbbc_street.history` order Old->New).

**Module 10:**
- Technical levels: MA5, MA10, Bull/Bear bands, recent high/low.

**Module 11:**
- Five paths with probabilities, conditions, confirmation, invalidation.
- Structured line.

Let's draft.
```

</details>
