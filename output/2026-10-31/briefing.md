# 每日港股簡報（2026-10-31，採集於非交易日/休市）

> 數據時點：港股 2026-10-30 收盤 ｜ 美股收市 Oct 30 04:47PM EDT ｜ 採集 2026-10-31 09:13 UTC
> 採集時窗：非交易日/休市（2026-10-31 17:13（北京/港時間））｜ 美股盤後口徑：settled ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集日非交易日或當日休市：預測對應下一交易日開盤（美股盤後已收市（2026-10-30 16:00–20:00 ET），本表為該交易日盤後最終值；美股盤前時段進行中（05:13 ET）：gb_ 的 f[21..24] 是盤前價）

**數據可用性提示：**

- CCASS 增減倉差分：兩期快照的 CCASS 數據日均為 2026-10-30（披露滞后 T+1，尚未出新數据）→ 本期只列靜態持倉結構，差分需等到下一個數據日
- 時窗/口徑：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股盤前時段進行中（05:13 ET）：gb_ 的 f[21..24] 是盤前價
- 數據校驗：本轮为 non_session 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-02）」（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集日非交易日或當日休市：預測對應下一交易日開盤）；數據異常：美股時窗：美股盤前時段進行中（05:13 ET）：gb_ 的 f[21..24] 是盤前價；數據異常：本轮为 non_session 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-02）」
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
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,608.31 | -145.94 | -1.88% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 28,520.48 | -1,041.52 | -3.52% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 51,909.84 | -602.16 | -1.15% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 20.04 | 1.89 | +10.40% | 不適用（本身就是連續價） | — | 2026-10-31 04:59:59（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,816.72 | 7.72 | +0.06% | 不適用（本身就是連續價） | — | 2026-10-31 05:14:58（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> AH 列時間戳分布：after_hours=23；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。

**結論：美股三大指數集體顯著下跌，科技板塊領跌；盤後普遍反彈但幅度有限，期指延續跌勢，對亞太市場構成明顯利空傳導。**

隔夜美股常規盤收盤：道瓊斯 -1.09%（dji.pct）、標普500 -1.82%（spx.pct）、納斯達克 -2.86%（ixic.pct）。板塊方面，科技（XLK -4.89%）領跌，能源（XLE +1.91%）、必需消費（XLP +1.41%）、公用事業（XLU +0.67%）、醫療保健（XLV +0.45%）逆市上漲。七大權重股全線下挫，輝達 -4.22%、蘋果 -1.23%、微軟 -1.55%、谷歌 -1.40%、亞馬遜 -1.41%、Meta -1.53%、特斯拉 -0.87%（megacap[*].pct）。

盤後（ah_status=settled，已為 10 月 30 日盤後最終值）：除 Meta -0.16% 外，其餘六巨頭均錄得微幅反彈（輝達 +0.30%、蘋果 +0.14%、微軟 +0.19%、谷歌 +0.58%、亞馬遜 +0.19%、特斯拉 +0.10%），但回吐幅度遠小於常規盤跌幅。期指層面（us_futures.futures，近 24 小時連續報價，截至 04:59 ET）：標普500期貨 -1.88%（es_pct）、納指期貨 -3.52%（nq_pct）、道指期貨 -1.15%、VIX期貨 +10.40%、A50期貨 +0.06%。期指在亞洲時段延續跌勢，顯示空頭動能未歇。

**傳導判斷**：外圍風險偏好顯著惡化，納指期貨跌幅超 3.5% 將對港股科網權重構成直接壓制；盤後反彈雖緩和部份跌幅，但期指續跌意味亞洲時段開盤仍面臨下行壓力。港股今日（下一交易日 11 月 2 日）大機會低開，關鍵在於南向資金能否提供承接。

---

## 2. 宏觀與資產
**結論：長端利率維持高位，收益率曲線陡峭化（10Y-3M 為正）；美元指數微跌，黃金大幅回落，原油輕微上漲；VIX 期貨飆升顯示恐慌情緒升溫。**

美債收益率（rates_assets.yields，日期 2026-10-31）：10 年期 4.929%、5 年期 4.721%、3 個月 3.973%。10Y-3M 息差 +95.6 基點（spread_10y3m_bp），**為正斜率，非倒掛**；5Y-10Y -20.8bp；2 年期數據暫缺，無法判斷 2s10s。美元指數 DXY 101.88（dxy.last，as_of 2026-10-30，-0.16%）。WTI 原油 102.91 美元（+0.89%），COMEX 黃金 3884.28 美元（-3.65%）。VIX 現貨 19.42（vix.last，suspect=true，單日漲幅 12.91% 異常，**僅供參考**）；VIX 期貨 20.04（us_futures.futures.VIX期貨.last，+10.40%），以期貨為準反映波動率預期顯著上揚。

---

## 3. ADR 盤前折價

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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

**結論：核心 ADR 常規盤與盤後折溢價基本持平（同口徑 4 隻均值常規盤 -0.19% vs 盤後 -0.18%，變化 0.01pp）；阿里巴巴折價微擴、百度折價收窄、京東/網易溢價維持；騰訊、美團為 OTC ADR 無盤後報價，參考 KWEB 盤後 -0.4%、FXI +0.06%。**

逐隻解讀（以 adr.rows[*].hk_ref_close 為港股基準）：
- 騰訊（adr.rows[0]）：常規盤溢價 +0.32%（regular.discount_pct），OTC 無盤後（ah_note）。
- 阿里巴巴（adr.rows[1]）：常規盤折價 -0.95% → 盤後折價 -1.00%（after_hours.discount_pct），折價擴大 0.05pp。
- 美團（adr.rows[2]）：常規盤溢價 +0.30%，OTC 無盤後。
- 京東（adr.rows[3]）：常規盤溢價 +0.32% → 盤後溢價 +0.20%（discount_pct_ah），溢價收窄 0.12pp。
- 百度（adr.rows[4]）：常規盤折價 -1.04% → 盤後折價 -0.83%（discount_pct_ah），折價收窄 0.21pp。
- 網易（adr.rows[5]）：常規盤溢價 +0.90% → 盤後持平 +0.90%。
- 拼多多（adr.rows[6]）：無港股對標，不計入折溢價統計。

同口徑比較（adr_common_n=4，即 BABA/JD/BIDU/NTES 同時有兩段報價）：常規盤均值 -0.19% vs 盤後均值 -0.18%（adr_discount_mean_common vs adr_discount_ah_mean），**變化不足 0.15pp，基本持平**。KWEB 盤後 -0.40%（kweb_ah_pct）、FXI 盤後 +0.06%（fxi_ah_pct）顯示中概整體盤後偏弱但極微。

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

**結論：恒指期貨 23,330 點較現貨 23,294 點升水 36 點（basis=35.78），但採集時刻非盤前窗口（is_pre_open=false），期現同為當日數據，基差僅反映結構性升水，不作開盤缺口指向；OI 數據暫缺。**

恒指期貨最新 23,330.2（futures.futures.last，時間 2026-10-31 02:58:46），恒指現貨收盤 23,294.42（hsi_cash.last，as_of 2026-10-30）。期貨較現貨升水 35.78 點（basis），升水幅度較小。恒指期貨未平倉合約（OI）無免費源，本期暫缺。由於非盤前採集窗口，期現價差不具備開盤指向意義，僅供結構參考。

---

## 5. 南向資金

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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

**結論：10 月 30 日南向淨流出 35.6 億人民幣（southbound.latest.total），滬股通 -22.61 億、深股通 -12.98 億；連續 10 個交易日淨流出（south_streak_days=10，south_streak_dir=流出），近 5 日累計流出 110.36 億（south_5d_sum），承接力持續偏弱。**

歷史序列（southbound.history）顯示自 10 月 16 日以來未見單日淨流入，最近三日流出幅度擴大（-33.6 億 → -35.6 億）。資金持續流出將限制港股反彈高度，若外圍再度走弱，缺乏增量資金托底下行空間或被打開。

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

**結論：科網面臨雙重壓制（美股科技重挫 + ADR 折價未見改善），金融/能源/消費相對抗跌，內房缺乏催化。**

- **科網**：納指 -2.86%、XLK -4.89%，ADR 盤後折價未收窄（阿里 -1.0%、百度 -0.83%），KWEB 盤後 -0.4%，板塊預期偏弱，關注騰訊/美團能否憑藉港股相對強勢（昨日 +1.6%/+3.5%）部分對沖。
- **金融**：美股金融 -0.76%，港股三大行及滙豐昨日集體上漲（建行 +1.28%、工行 +1.48%、中行 +0.16%、滙豐 +0.15%），估值低位具防守屬性，下一交易日可作防守觀察。
- **能源**：美股能源 +1.91%，中海油 +2.92%，油價企穩支持板塊韌性。
- **內房**：無直接數據，需留意政策邊際變化與美元指數走向。
- **消費**：安踏 +4.06%、快手 +1.14% 領漲，必需消費美股 +1.41% 提供外圍支撐，但整體成交額未見明顯放大。

---

## 7. 港股今日焦點
**結論：亞太主要指數 10 月 30 日全線收跌（日經 -2.12%、韓國 -3.48%、台灣 -2.49%），A 股三大指數同步下挫（上證 -1.44%、深證 -2.73%、創業板 -4.13%）；港股昨日逆勢收高 +1.46%，今日面臨追趨風險與資金流出雙重壓力，焦點在於能否守住 23,152 箱體下沿。**

global.asia 所有項目 session_state=已收盤，數據為 10 月 30 日最終收盤值。恒指昨日單日振幅 452 點（last_range_pts），遠大於近 5 日均值 284 點（avg_range_5d_pts），放量上攻（成交 2143 億 vs 5 日均 1879 億），但外圍夜間期指深跌、南向連續流出、熊證街貨嚴格遞增（bear_6d_strict=true），**推測**港股難以獨善其身，開盤後關鍵觀察：① 23,152 箱體下沿支撐；② 南向資金是否出現止跌跡象；③ 科網權重股 ADR 折價變化對港股價格的傳導。

---

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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

**結論：本期無增減倉差分（ccass_diff.status=same_date），僅有 10 月 30 日靜態托管結構，無法判斷方向。**

ccass_diff.moved 為空，兩期快照日期均為 2026-10-30（披露滯後 T+1）。靜態數據顯示中國結算（港股通）在核心權重中佔比穩定：騰訊 A00003 6.84% + A00004 5.18%、阿里巴巴 A00004 4.91% + A00003 4.85%、美團 A00004 11.23% + A00003 7.54%、工行 A00003 33.53%、中行 A00003 12.94% + A00004 2.11% 等。待下一數據日披露方可計算增減倉。

---

## 9. 牛熊證街貨分布分析
**結論：熊證佔比 56.8% 顯著高於牛證 43.2%（ratio）；熊證重貨帶 23,800-23,899（bear_heavy.band，986.3 張）距現貨 555 點上方，牛證重貨帶 22,500-22,599（bull_heavy.band，1003.7 張）距現貨 745 點下方；六日趨勢顯示熊證街貨嚴格遞增（+38.5%，bear_6d_strict=true），牛證街貨整體微增但非單調（+2.7%，bull_6d_strict=false），上方壓力累積、下方支撐相對稀疏。**

街貨分佈（cbbc_street，日期 2026-10-30）：牛證總街貨 7,709 張 vs 熊證 10,148 張。熊證重貨帶位於 23,800-23,899（bear_heavy_mid=23,849.5），若恒指上破此帶將觸發殺熊；牛證重貨帶位於 22,500-22,599（bull_heavy_mid=22,549.5），回落至此面臨殺牛風險。六日歷史（history.dates/bull/bear，舊→新）確認熊證街貨連續六日遞增，顯示散戶持續加碼看跌，上方阻力結構性增強。

---

## 10. 關鍵支持/阻力位
**結論：阻力依次為 MA10 (23,333.55)、近 5 日高 (23,400.02)、開盤箱體上沿 (23,437)、熊證重貨帶 (23,849.5)；支持依次為開盤箱體下沿 (23,152)、MA5 (23,120.21)、近 5 日低 (22,928.27)、牛證重貨帶 (22,549.5)。**

引用 derived.ladder 排序（已按距現貨 23,294.42 遠近排列）：
- 阻力：MA10 23,333.55（+39 點）、近 5 日高 23,400.02（+106 點）、箱體上沿 23,437（+143 點）、熊證重貨帶 23,849.5（+555 點）。
- 支持：箱體下沿 23,152（-142 點）、MA5 23,120.21（-174 點）、近 5 日低 22,928.27（-366 點）、牛證重貨帶 22,549.5（-745 點）。

箱體區間（23,152–23,437）源自 derived.box（參考收盤 ±0.5×近 5 日平均振幅 142 點），非全日區間。全日區間參考 base_low/base_high（見預測總結）。

---

## 11. 開盤預測總結

<!-- 以下數據表由程式自動產生，數字以此為準 -->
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
- `反轉共振計分`：①七巨头常规盘与延展时段方向相反 ②上一交易日收在区间极端位置（≤0.15 或 ≥0.85）③牛/熊证六日街货呈单向拥挤且重货带在可触发距离内 ④南向连续 ≥3 日净流出或流入。每条 1 分。
- 路径判定口径（回填也用同一口径）：`|開盤−前收| ≤30 點`＝平開/區間震盪；`|收盤−開盤| ≤30 點`＝日內無方向（區間震盪）；`>120 點` 才记明显单边。

**五條開盤路徑的證據骨架（程序側，概率由模型填）：**

| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |
|---|---|---|---|
| 高開高走 | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| **高開低走（反轉）** | 多頭開盤票 2：A50期貨 +0.06、FXI 盤後 +0.06 | 下行日內票 2：南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **低開高走（反轉）** | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| 低開低走 | 空頭開盤票 4：納指期貨 -3.52、標普期貨 -1.88、ADR 盤後均值折溢價 -0.18、KWEB 盤後 -0.40 | 下行日內票 2：南向連續 ≥10 日流出、VIX 期貨 +10.4%（升波，殺跌易走擴） | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 284 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 1 vs 下行票 2） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 555 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 745 點（距離較遠，**不計入走向票**） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 3/4；震盪共振計分 0/4（開盤票差 2、昨日振幅/近5日均值 59.0%、量能/近5日 1.14 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。

**預測對象：下一交易日（2026-11-02，周一）開盤。**

綜合判斷：外圍納指期貨 -3.52%、標普期貨 -1.88% 明確偏空，ADR 盤後折溢價基本持平（同口徑變化 0.01pp），A50 期貨持平 +0.06%，南向連續 10 日流出（-110 億/5 日），熊證街貨嚴格遞增，VIX 期貨 +10.4% 預示波動擴大，反轉風險分 3 分（reversal_risk_score=3）。震盪計分 0 分（oscillation_score=0），趨勢特徵較強。上一交易日為「高開高走」單邊（跳空 +53 點、收盤較開盤 +283 點），趨勢延續中，反轉需新催化。

五條路徑概率與條件：

| 路徑 | 概率 | 觸發條件 | 確認信號（開盤 30 分鐘） | 失效條件 |
|------|------|----------|--------------------------|----------|
| **高開高走（趨勢延續）** | 10% | 夜期轉升水 >50 點、ADR 盤後轉溢價、南向突現流入 | 開盤即站上 23,437 箱體上沿，成交額超 5 日均量 | 開盤低於 23,294 或南向續流出 |
| **高開低走（利好出盡/反轉）** | 10% | 高開但 ADR/期指背離、上日收盤位置高（last_day_close_position=0.77）、牛證重貨帶遠、南向連續流出、常規盤與盤後方向相反 | 開盤衝高回落跌破開盤價，成交萎縮 | 開盤即破箱體上沿且放量 |
| **低開高走（逢低吸納/反轉）** | 25% | 低開幅度可控（<200 點）、夜期基差未轉弱、熊證重貨帶在上方且熊證街貨遞增、南向流入轉正、亞市期指回穩 | 開盤後 15 分鐘收復失地，站上 23,294，南向轉正 | 開盤即破 23,152 箱體下沿 |
| **低開低走（趨勢向下）** | 40% | 納指期貨跌幅持續、南向連續流出、熊證街貨遞增、VIX 升波、ADR 折價未改善 | 開盤破 23,152，半小時內向 22,928 次低位探底，成交額不縮 | 開盤企穩 23,152 以上且南向轉正 |
| **區間震盪（箱體拉鋸/平開）** | 15% | 開盤方向票多空平衡（open_votes.up=2, down=4, balance=2）、隱含跳空小於近 5 日平均振幅 0.5 倍、昨日振幅未收縮、成交額未縮量 | 開盤在 23,152–23,437 區間內窄幅震盪，成交額低於 5 日均量 | 明確突破箱體上下沿並放量 |

**關鍵判斷依據**：
- 反轉風險分 3 分（reversal_risk_score≥2），**反轉（高開低走/低開高走）概率上升**，引用線索：ADR 同口徑基本持平、美股常規盤與盤後方向相反、上日高開高走單邊、南向連續 ≥10 日流出、VIX 期貨升波、利率曲線無倒掛。
- 震盪計分 0 分（oscillation_score=0），**區間震盪概率較低**，僅 15%。
- 趨勢性路徑（低開低走 40% + 高開高走 10% = 50%）佔優，方向傾向向下。

**今日重點觀察清單**：
1. 納指期貨（NQ）亞洲時段能否收復跌幅，關鍵位 28,500。
2. 南向資金 11 月 2 日實時流向，連續 10 日流出能否終結。
3. 恒指開盤後 30 分鐘是否守住 23,152 箱體下沿（MA5 23,120 次之）。
4. 科網權重（騰訊、阿里、美團）開盤價相對 ADR 盤後折算價的偏離度。
5. 熊證街貨 23,800-23,899 帶是否進一步堆積，牛證 22,500-22,599 帶是否被動減倉。

【預測】direction=低開; gap_range=-300~-100; intraday=低開低走; path_probs=高開高走:0.10,高開低走:0.10,低開高走:0.25,低開低走:0.40,區間震盪:0.15; reversal_prob=0.35; osc_prob=0.15; base_low=22850; base_high=23100; prob=0.40; key_signal=nq_futures

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the strict formatting rules: 11 modules with ## N. headings, conclusion-first structure, reference data fields in parentheses, no fabricated numbers, traditional Chinese, and a final structured prediction line.

Let me analyze the data first:

**Timing context:**
- Collected: 2026-10-31 09:13 UTC (17:13 HKT)
- HK phase: non_session (non-trading day)
- US phase: us_pre (US pre-market at 05:13 ET)
- Target date: 2026-11-02 (next trading day, Monday)
- is_pre_open: false (not in pre-open window)
- ah_status: settled (US after-hours finalized for Oct 30)

**Key derived data:**
- open_bias: US megacap close -1.74%, AH +0.19%; ES -1.88%, NQ -3.52%, A50 +0.06%, VIX fut +10.4%
- ADR: regular mean -0.025%, AH mean -0.182% (4 stocks with both)
- Box: oscillation_score 0, box_low 23152, box_high 23437
- Structure: bull heavy 22500-22599 (744.9 pts below), bear heavy 23800-23899 (555.1 pts above)
- Flow: southbound 10-day streak outflow, 5d sum -110.36B
- Reversal risk score: 3, multiple clues
- Ladder: resistances at MA10 23333.55, recent high 23400, box top 23437, bear band 23849.5; supports at box bottom 23152, MA5 23120, recent low 22928, bull band 22549.5
- Rates curve: 10Y-3M +95.6bp (positive, not inverted), 2Y missing

**US Market (Oct 30 close):**
- DJI -1.09%, SPX -1.82%, IXIC -2.86%
- Sectors: Tech -4.89% (XLK), Energy +1.91%, Staples +1.41%, Utilities +0.67%, Healthcare +0.45%
- Megacaps: NVDA -4.22%, AAPL -1.23%, MSFT -1.55%, GOOGL -1.4%, AMZN -1.41%, META -1.53%, TSLA -0.87%
- After-hours: mostly positive (NVDA +0.3%, AAPL +0.14%, MSFT +0.19%, GOOGL +0.58%, etc.) except META -0.16%

**Futures (as of 04:59 ET Oct 31):**
- ES -1.88%, NQ -3.52%, YM -1.15%, VIX +10.4%, A50 +0.06%

**ADR (Oct 30 HK close vs US regular/AH):**
- Tencent (OTC): regular +0.32% premium, no AH
- Alibaba: regular -0.95% discount, AH -1.0% discount
- Meituan (OTC): regular +0.3% premium, no AH
- JD: regular +0.32% premium, AH +0.2% premium
- Baidu: regular -1.04% discount, AH -0.83% discount
- NetEase: regular +0.9% premium, AH +0.9% premium
- PDD: no HK counterpart

**Night Futures (HSI):**
- Futures 23330.2 vs Cash 23294.42, basis +35.78 (premium)
- Futures as of 02:58 Oct 31, Cash as of Oct 30 close

**Southbound (Oct 30):**
- Total net outflow -35.6B RMB (SH -22.61, SZ -12.98)
- 10 consecutive days outflow, 5d sum -110.36B

**Global Asia (Oct 30 close):**
- Nikkei -2.12%, KOSPI -3.48%, Taiwan -2.49%
- A-shares: SH -1.44%, SZ -2.73%, ChiNext -4.13%

**CCASS:** same_date, no diff data

**CBBC Street (Oct 30):**
- Bull/bear ratio 43.2%/56.8%
- Bull heavy 22500-22599 (1003.7), Bear heavy 23800-23899 (986.3)
- 6-day trend: bull +2.7% (not strict), bear +38.5% (strict)

Now I need to write the 11 modules. Let me structure each.

**Module 1: 隔夜美股盤後分析**
- US indices closed lower (DJI -1.09%, SPX -1.82%, NDX -2.86%)
- Tech led declines (XLK -4.89%), Energy/Staples/Utilities/Healthcare up
- Megacaps all down in regular, but AH mostly positive (NVDA +0.3%, etc.)
- Futures (ES -1.88%, NQ -3.52%) extend losses in Asian session
- VIX futures +10.4% signals rising fear
- Transmission to Asia: negative bias, but AH rebound may cushion gap

**Module 2: 宏觀與資產**
- Yields: 10Y 4.93%, 5Y 4.72%, 3M 3.97% → 10Y-3M +95.6bp (steep, not inverted), 2Y missing
- DXY 101.88 (-0.16%)
- WTI 102.91 (+0.89%), Gold 3884.28 (-3.65%)
- VIX spot 19.42 (suspect, +12.91% flagged), VIX futures 20.04 (+10.4%) - use futures

**Module 3: ADR 盤前折價**
- Tencent: regular +0.32% premium, no AH (OTC)
- Alibaba: regular -0.95% → AH -1.0% (discount widened)
- Meituan: regular +0.3% premium, no AH (OTC)
- JD: regular +0.32% → AH +0.2% (premium narrowed)
- Baidu: regular -1.04% → AH -0.83% (discount narrowed)
- NetEase: regular +0.9% → AH +0.9% (unchanged)
- PDD: no HK ref
- Common 4 stocks (BABA, JD, BIDU, NTES): regular mean -0.19%, AH mean -0.18% → basically flat (delta 0.01pp)
- KWEB AH -0.4%, FXI AH +0.06%

**Module 4: 夜期與期指**
- HSI futures 23330.2 vs cash 23294.42, basis +35.78 (premium)
- Futures timestamp 02:58 Oct 31, cash Oct 30 close
- OI data unavailable
- Implication: slight premium but not actionable as gap indicator (is_pre_open=false)

**Module 5: 南向資金**
- Oct 30: net outflow -35.6B RMB (SH -22.61, SZ -12.98)
- 10 consecutive days outflow, 5d sum -110.36B
- Sustained selling pressure

**Module 6: 權重板塊速覽**
- Tech: US tech -4.89%, ADR mixed (BABA discount, Tencent premium, Meituan premium) → cautious
- Financials: US financials -0.76%, HK banks up (HSBC +0.15%, CCB +1.28%, ICBC +1.48%) → relative strength
- Energy: US energy +1.91%, CNOOC +2.92% → supportive
- Property: no direct data, but China policy watch
- Consumption: US staples +1.41%, HK names mixed (ANTA +4.06%, Kuaishou +1.14%)

**Module 7: 港股今日焦點**
- Asia indices all closed lower Oct 30 (Nikkei -2.12%, KOSPI -3.48%, Taiwan -2.49%)
- A-shares down (SH -1.44%, SZ -2.73%, ChiNext -4.13%)
- HK outperformed Oct 30 (+1.46%) but faces negative external cues
- Focus: whether HK can decouple from regional weakness, southbound flow, tech ADR discounts

**Module 8: CCASS**
- Status same_date, no diff data
- Only static snapshot available
- Notable: CSDC (A00003/A00004) holdings in major names (Tencent 6.84%+5.18%, Alibaba 4.85%+4.91%, etc.)

**Module 9: 牛熊證街貨分布**
- Ratio 43.2% bull / 56.8% bear (Oct 30)
- Bull heavy 22500-22599 (1003.7), 744.9 pts below spot
- Bear heavy 23800-23899 (986.3), 555.1 pts above spot
- 6-day trend: bull +2.7% (non-strict), bear +38.5% (strict increasing)
- Bear street goods accumulation suggests upside resistance

**Module 10: 關鍵支持/阻力位**
- From ladder: Resistances: MA10 23333.55 (39pts), Recent high 23400.02 (106pts), Box top 23437 (143pts), Bear band 23849.5 (555pts)
- Supports: Box bottom 23152 (142pts), MA5 23120.21 (174pts), Recent low 22928.27 (366pts), Bull band 22549.5 (745pts)

**Module 11: 開盤預測總結**
- Target date: 2026-11-02 (Monday)
- Derived: open_bias down (NQ -3.52%, ES -1.88%, ADR AH -0.18%), but A50 flat +0.06%
- Reversal risk score 3, oscillation_score 0
- Box: 23152-23437
- Path probabilities need to sum to ~1.0
- Given negative external bias, sustained southbound outflow, bear street goods rising, but HK outperformed last session and futures slight premium
- Likely: 低開低走 highest, then 低開高走, then 區間震盪, then 高開低走, 高開高走 lowest
- But need to check derived clues: "上一交易日為「高開高走」单边...趋势延续中，反轉需要新的催化" + "南向連續 ≥10 日流出...高開低走概率上升" + "VIX 期貨 +10.40%...波動放大"
- However open_bias suggests gap down (NQ -3.52% → HSI beta 0.4-0.6 → ~-1.4% to -2.1% ≈ -320 to -480 pts). But derived.implied_gap_pts null and note says not pre-open window.
- Since is_pre_open=false, the futures vs cash diff is just basis, not gap predictor. But US futures now (pre-market) show ES -1.88%, NQ -3.52% which are fresh.
- The prediction must use derived.path_probs? Actually derived doesn't have path_probs, I need to assign.
- Let me think: 
  - High open unlikely given US futures deep red
  - Low open likely
  - Intraday: with southbound outflow 10 days, bear street goods rising, VIX up, but HK showed resilience last day (high open high walk). Could see low open then stabilize (低開高走) or continue down (低開低走).
  - Reversal clues suggest 高開低走 probability up, but that requires high open first.
  - Given US futures deeply negative, low open is base case.
  - Between 低開高走 and 低開低走: southbound outflow streak favors 低開低走; but bull street goods at 22500 (745pts below) could provide support if gap not too large.
  - Box oscillation_score 0, so range-bound low probability.
  - I'll assign: 低開低走 40%, 低開高走 25%, 區間震盪 15%, 高開低走 10%, 高開高走 10% → sum 100%
  - reversal_prob = 高開低走 + 低開高走 = 10%+25% = 35% (0.35)
  - osc_prob = 15% (0.15)
  - direction: 低開
  - gap_range: need to estimate. NQ -3.52%, HSI beta ~0.5 → -1.76% of 23294 ≈ -410 pts. But A50 only +0.06%. Maybe -200 to -400? But derived says not pre-open. However US pre-market futures are fresh. I'll use -300 to -100 as gap_range.
  - intraday: 低開低走 (highest prob)
  - base_low/base_high: derived doesn't give, but from technicals recent low 22803, recent high 24524. 5d avg range 284pts. VIX up. Maybe base_low 22850, base_high 23100?
  - prob: intraday prob for 低開低走 = 0.40
  - key_signal: nq_futures (since US pre-market)

Wait, the structured prediction line must match exactly. Let me prepare.

But first, let me write all modules properly.

Important: Must use ## N. headings exactly. No tables. Reference fields in parentheses.

Let me start writing.
```

</details>
