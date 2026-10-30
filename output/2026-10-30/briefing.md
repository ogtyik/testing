# 每日港股簡報（2026-10-30，採集於恒指收市後）

> 數據時點：港股 2026-10-30 收盤 ｜ 美股收市 Oct 30 10:42AM EDT ｜ 採集 2026-10-30 14:43 UTC
> 採集時窗：恒指收市後（2026-10-30 22:43（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-10-30 的盤後時段（所見為正式盤收盤值）；美股**正在盤中**（10:43 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市）

**數據可用性提示：**

- CCASS 持倉：數據暫缺（CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺）
- 數據校驗：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）（標記為 suspect，請謹慎引用）
- 數據校驗：美股時窗：美股**正在盤中**（10:43 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）；數據異常：美股時窗：美股**正在盤中**（10:43 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市
## 1. 隔夜美股盤後分析

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 52,065.79 | -276.77 | -0.53% | 指數無盤後報價 | — | Oct 30 10:42AM EDT |
| 標普500 | 7,623.46 | -96.93 | -1.26% | 指數無盤後報價 | — | Oct 30 10:42AM EDT |
| 納斯達克 | 25,645.41 | -539.32 | -2.06% | 指數無盤後報價 | — | Oct 30 10:42AM EDT |
| NVDA | 207.42 | -6.24 | -2.92% | 210.15 | -1.67% | 2026-10-29 19:55:00-04:00 |
| AAPL | 348.13 | -0.78 | -0.22% | 352.05 | +0.89% | 2026-10-29 19:55:00-04:00 |
| MSFT | 524.07 | -6.07 | -1.14% | 529.05 | -0.26% | 2026-10-29 19:55:00-04:00 |
| GOOGL | 280.74 | -3.08 | -1.09% | 無/暫缺 | — | — |
| AMZN | 239.39 | -4.40 | -1.80% | 無/暫缺 | — | — |
| META | 623.08 | -1.44 | -0.23% | 無/暫缺 | — | — |
| TSLA | 401.55 | -1.75 | -0.43% | 397.45 | -1.45% | 2026-10-29 19:55:00-04:00 |
| 板塊:科技 | 181.64 | -7.10 | -3.76% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:金融 | 56.67 | -0.27 | -0.47% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:能源 | 69.68 | 0.97 | +1.41% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:可選消費 | 115.50 | -0.70 | -0.60% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:工業 | 168.66 | -1.47 | -0.86% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:必需消費 | 89.26 | 1.08 | +1.22% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:公用事業 | 43.48 | 0.34 | +0.78% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:醫療保健 | 185.40 | 1.36 | +0.74% | 無盤後 | — | Oct 30 10:42AM EDT |
| 板塊:材料 | 52.37 | -0.16 | -0.30% | 無盤後 | — | Oct 30 10:42AM EDT |
| **標普500期貨**（連續報價，覆蓋盤后與亞洲時段） | 7,651.39 | -102.86 | -1.33% | 不適用（本身就是連續價） | — | 2026-10-30 22:42:38（北京時間） |
| **納斯達克期貨**（連續報價，覆蓋盤后與亞洲時段） | 28,784.96 | -777.04 | -2.63% | 不適用（本身就是連續價） | — | 2026-10-30 22:42:38（北京時間） |
| **道瓊斯期貨**（連續報價，覆蓋盤后與亞洲時段） | 52,205.51 | -306.49 | -0.58% | 不適用（本身就是連續價） | — | 2026-10-30 22:42:38（北京時間） |
| **VIX期貨**（連續報價，覆蓋盤后與亞洲時段） | 19.68 | 1.53 | +8.42% | 不適用（本身就是連續價） | — | 2026-10-30 22:42:36（北京時間） |
| **富時A50期貨**（連續報價，覆蓋盤后與亞洲時段） | 12,830.52 | 21.52 | +0.17% | 不適用（本身就是連續價） | — | 2026-10-30 22:42:37（北京時間） |

> 注意：本期 AH 列没有任何一条落在 ET 16:00–20:00（盤後）窗口内。

**總判斷：美股正在盤中（10:43 ET），三大指數普跌，科技領跌；期指延續跌勢，VIX 期貨顯著升波，富時 A50 微升，對亞太開盤構成偏負面傳導。**

美股處於**盤中交易時段**（`timing.us_phase=us_regular`，`timing.us_et_now=2026-10-30 10:43 ET`），所見「收盤」數值實為盤中最新價。道指 -0.53%（`us_market.indices.dji.pct`）、標普 -1.26%（`us_market.indices.spx.pct`）、納指 -2.06%（`us_market.indices.ixic.pct`）。板塊方面，科技（XLK）領跌 -3.76%（`us_market.sectors.科技.pct`），能源（XLE）+1.41%、必需消費（XLP）+1.22%、醫療（XLV）+0.74% 逆市上漲。七巨頭普跌，輝達 -2.92%（`us_market.megacap.NVDA.pct`）、亞馬遜 -1.80%、微軟 -1.14%、谷歌 -1.09%、蘋果 -0.22%、Meta -0.23%、特斯拉 -0.43%。

**盤後/期指指向：** 因 `timing.ah_status=pre_session`，**尚未進入盤後時段**，`us_afterhours.rows` 顯示的盤後數據均為前一日（10-29）舊數據，不具參考意義。指數無盤後報價，以期指為方向代理：標普期貨 (ES) -1.33%、納指期貨 (NQ) -2.63%、道指期貨 (YM) -0.58%（`us_futures.futures`），顯示美股盤中跌勢於電子盤延續；VIX 期貨 +8.42%（`us_futures.futures.VIX期貨.pct`）顯著升波，反映風險厭惡升溫；富時 A50 期貨 +0.17%（`us_futures.futures.富時A50期貨.pct`）微升，中資資產相對抗跌。

**傳導判斷：** 美股盤中大幅走弱、期指延續下行、VIX 升波，對港股下一交易日（11-02）開盤構成**偏負面傳導**；A50 期貨微升或提供部分緩衝，但難扭轉外圍弱勢主導。

---

## 2. 宏觀與資產
**總判斷：長端美債收益率高企（10Y 近 4.99%），美元指數回落，油升金跌，VIX 期貨升波顯著，風險偏好惡化。**

10 年期美債收益率 4.989%（`rates_assets.yields.y10`，日期 2026-10-30），5 年期 4.801%（`rates_assets.yields.y5`），3 個月 3.998%（`rates_assets.yields.y3m`），2 年期數據暫缺。美元指數 DXY 102.04（`rates_assets.dxy.last`，as_of 2026-10-29），日跌 -0.15%。WTI 原油 104.31 美元（`rates_assets.commodities.WTI原油.last`），日漲 +2.26%；COMEX 黃金 3920.56 美元（`rates_assets.commodities.COMEX黃金.last`），日跌 -2.75%。VIX 指數收盤 17.20（`rates_assets.vix.last`，as_of 2026-10-29），但 **VIX 期貨 +8.42%**（`us_futures.futures.VIX期貨.pct`，口徑為期貨），隱含波動率快速上揚，預示短期市場動盪加劇。VHSI 無免費源，**本期數據暫缺**。

---

## 3. ADR 盤前折價

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | ADR常規收盤 | 折算港幣 | 折溢價 | ADR盤後 | 盤後折算 | 盤後折溢價 | 港股參考收(來源) |
|---|---|---|---|---|---|---|---|
| 騰訊控股 | 48.90 | 383.63 | +0.01% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 383.60（tencent_daily_k[2026-10-30]） |
| 阿里巴巴-W | 98.94 | 97.02 | -0.03% | 97.90 | 96.00 | -1.08% | 97.05（tencent_daily_k[2026-10-30]） |
| 美團-W | 18.25 | 71.59 | -0.02% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 71.60（tencent_daily_k[2026-10-30]） |
| 京東集團-SW | 25.72 | 100.89 | +0.49% | — | — | — | 100.40（tencent_daily_k[2026-10-30]） |
| 百度集團-SW | 77.31 | 75.82 | +0.16% | — | — | — | 75.70（tencent_daily_k[2026-10-30]） |
| 網易-S | 113.70 | 178.40 | +0.96% | — | — | — | 176.70（tencent_daily_k[2026-10-30]） |
| 拼多多 | 暫缺 | 暫缺 | 暫缺 | — | — | — | 暫缺（—） |

> USDHKD = 7.8451（22:43:06，中間價口徑）

**總判斷：核心權重 ADR 正式盤折溢價整體貼近平水（均值 +0.26%），阿里巴巴盤後折價顯著擴大至 -1.08%，騰訊/美團為 OTC 無盤後屬正常；盤後折價擴大暗示港股開盤承接壓力。**

| 股票 | 正式盤折溢價 | 盤後折溢價 | 差異說明 |
|------|--------------|------------|----------|
| 騰訊 (0700) | +0.01%（`adr.rows[0].regular.discount_pct`） | 無（OTC） | `adr.rows[0].ah_note`：OTC ADR 無正式盤後 |
| 阿里巴巴 (9988) | -0.03%（`adr.rows[1].regular.discount_pct`） | -1.08%（`adr.rows[1].after_hours.discount_pct`，as_of 10-29 19:55 ET） | 盤後折價明顯擴大，隱含港股下行壓力 |
| 美團 (3690) | -0.02%（`adr.rows[2].regular.discount_pct`） | 無（OTC） | `adr.rows[2].ah_note`：OTC ADR 無正式盤後 |
| 京東 (9618) | +0.49%（`adr.rows[3].regular.discount_pct`） | 暫缺 | 正式盤呈溢價 |
| 百度 (9888) | +0.16%（`adr.rows[4].regular.discount_pct`） | 暫缺 | 正式盤微溢價 |
| 網易 (9999) | +0.96%（`adr.rows[5].regular.discount_pct`） | 暫缺 | 正式盤溢價較大 |

**對比結論：** 正式盤平均折溢價 +0.26%（`derived.open_bias.adr_discount_mean`），僅阿里巴巴有盤後數據且折價擴大至 -1.08%（`derived.open_bias.adr_discount_ah_mean`，覆蓋率 1 家）。因騰訊、美團為 OTC 無盤後屬正常（`adr.rows[0].ah_note`），盤後指向參考 KWEB 盤後 -0.53%（`us_afterhours.rows[8].after_hours.pct`）及納指期貨 -2.63%，綜合指向**港股開盤面臨下行壓力**。

---

## 4. 夜期與期指

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,400.11（112.11 / +0.48%） |
| 期貨數據時點 | 2026-10-30 22:42:39 |
| 恒指現貨收盤 | 23,294.42（+1.46%，as_of 2026-10-30） |
| 期現基差 | +105.69 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |

**總判斷：恒指期貨夜盤報 23400，升水現貨 106 點，基差轉正且擴大，指向高開，但外圍期指大跌下夜期升水或難維持。**

恒指期貨（10-30 22:42）最新 23400.11（`futures.futures.last`），較恒指現貨收盤 23294.42（`futures.hsi_cash.last`）升水 105.69 點（`futures.basis`），期貨日內 +0.48%（`futures.futures.pct`）。現貨全日 +1.46%（`futures.hsi_cash.pct`），收於日內高位附近。OI 數據**本期數據暫缺**（`futures.oi_note`）。**開盤指向：** 夜期升水支持高開，但美股期指大跌（ES -1.33%、NQ -2.63%）與 VIX 升波，夜期升水能否持續至開盤存疑，若外圍跌勢傳導則升水可能收窄甚至轉貼水。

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

**總判斷：單日淨流出 35.6 億元，連續 10 日流出，5 日累計流出 110.36 億，承接力持續疲軟。**

最新結算日（10-30）滬港通 -22.61 億、深港通 -12.98 億，合計 **-35.6 億元**（`southbound.latest.total`），成交額 741.91 億。歷史序列顯示連續 10 個交易日淨流出（`derived.flow.south_streak_days=10`，`derived.flow.south_streak_dir=流出`），5 日累計 -110.36 億（`derived.flow.south_5d_sum`）。**趨勢判斷：** 南向資金持續流出，反映內地資金避險情緒濃厚，對港股反彈高度構成實質制約。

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

**總判斷：科網板塊港股強於美股 ADR，金融/能源/消費跟隨港股普漲；今日關注外圍弱勢傳導下的回吐風險。**

- **科網：** 美股科技 -3.76%、輝達 -2.92%，但港股科網 10-30 全線上漲（騰訊 +1.59%、阿里 +0.99%、美團 +3.47%、小米 +3.12%、網易 +2.49%），ADR 正式盤折溢價多在平水/微溢價，顯示港股自主走強；**今日觀察** 能否抵禦納指期貨 -2.63% 的下行壓力。
- **金融：** 美股金融 -0.47%，港股三大行及滙控普漲 0.15%-1.48%，友邦 +5.23% 領漲，板塊抗跌。
- **能源：** WTI +2.26%，中海油 +2.92%，受惠油價支撐。
- **內房/消費：** 安踏 +4.06%、快手 +1.14%，消費板塊活躍；內房股無數據暫缺。
- **重點觀察方向：** 外圍期指大跌 + 南向連續流出 + VIX 升波，權重股高開後能否守住升水、避免「高開低走」是關鍵。

---

## 7. 港股今日焦點
**總判斷：亞太市場全線大跌（日經 -2.12%、韓國 -3.48%、台股 -2.49%），A 股三大指數重挫（創業板 -4.13%），港股 10-30 逆勢收漲（HSI +1.46%、HSTECH +0.29%），成交額放大至 2143 億港元；今日焦點在於「港股強勢能否延續」與「南向流出是否緩解」。**

亞太指數均為 **10-30 已收盤** 數據（`global.asia.*.session_state=已收盘`）：日經 225 -2.12%、KOSPI -3.48%、台加權 -2.49%。A 股同步大跌：上證 -1.44%、深證 -2.73%、創業板 -4.13%（`global.a_share`）。港股 10-30 **今日盤中（截至 16:08）** 表現強勢：恒指收 23294.42（`futures.hsi_cash.last`），+1.46%，成交 2143 億港元（`hsi_history.HSI[11].amount_yi_hkd`）較前日放量；恒生科技收 3754.9（`hsi_history.HSTECH[11].close`），+0.29%。

**焦點推演（標注為推測）：** 港股逆周期走強或源於估值修復與南向流出邊際改善（10-28/29 曾現小幅流入），但 10-30 再度流出 35.6 億、外圍期指大跌、VIX 升波，**推測** 11-02 開盤將面臨追高回吐壓力，關鍵觀察 23400 夜期升水能否守住、南向資金能否止血。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**本期無增減倉差分，僅有靜態托管結構，無法判斷方向。**（`ccass_diff.status=missing`，`ccass_diff.note`）

---

## 9. 牛熊證街貨分布分析
**總判斷：熊證佔比 56.8% 顯著高於牛證 43.2%，熊證街貨六日連增（7329→10148），上方 23800-23899 形成重貨阻力帶；牛證街貨雖增（7505→7709）但重貨帶在 22500-22599，距現貨 745 點，下方支撐相對遙遠。**

- 街貨比例：牛證 43.2% : 熊證 56.8%（`cbbc_street.ratio`，數據日期 10-30 收市後）。
- 牛證重貨帶：22500-22599（1003.7 張，`cbbc_street.bull_heavy`），距現貨 23294 **745 點**（`derived.structure.dist_to_bull_heavy_pts`）。
- 熊證重貨帶：23800-23899（986.3 張，`cbbc_street.bear_heavy`），距現貨 **555 點**（`derived.structure.dist_to_bear_heavy_pts`）。
- 六日趨勢（舊→新，`cbbc_street.history`）：牛證 7505→7709（**遞增**），熊證 7329→10148（**大幅遞增**）。
- **風險提示：** 熊證街貨快速堆積於上方，若指數反彈觸及 23800 附近將面臨殺熊回吐壓力；牛證重貨帶較遠，短線下行缺乏密集支撐，殺牛風險位相對較低（約 22500）。

---

## 10. 關鍵支持/阻力位
**總判斷：上方阻力 23800（熊證重貨帶、近期高點 23400 上方）、24000（整數關口）；下方支撐 23120（MA5）、23000（整數/心理關口）、22800（近期低點 22804）、22500（牛證重貨帶）。**

綜合 `hsi_history` 收盤序列、`futures.basis` 升水 106 點、`cbbc_street` 牛熊重貨帶：
- **阻力位：** 23800-23899（熊證重貨帶，`cbbc_street.bear_heavy.band`），24000 整數關口，近期高點 23400（夜期高點）若被突破則打開上行空間。
- **支撐位：** 23120（MA5，`derived.technicals.ma5`），23000 整數關口，22804（10-23 低點，`hsi_history.HSI[6].low`），22500-22599（牛證重貨帶，`cbbc_street.bull_heavy.band`）。
- **基差參考：** 夜期升水 106 點（`futures.basis`），若開盤升水維持則支持向上測試 23400-23800；若升水收窄轉貼水則易測試 23120-23000。

---

## 11. 開盤預測總結（2026-11-02）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | -1.12 |
| 七巨頭盤後漲跌幅均值 % | -0.62 |
| ADR 正式盤折溢價均值 % | +0.26 |
| ADR 盤後折溢價均值 %（覆蓋 1/有盤後之 ADR） | -1.08 |
| KWEB 盤後 % | -0.53 |
| FXI 盤後 % | 暫缺 |
| 標普期貨 % | -1.33 |
| 納指期貨 % | -2.63 |
| A50 期貨 % | +0.17 |
| VIX 期貨 % | +8.42 |
| 恒指参考收盤（上一交易日） | 23,294.42 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | +105.7 |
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
| 開盤方向票（多/空，差值） | 1/4，差 3 |
| 反轉共振計分（0-4） | 2 |
| 震盪共振計分（0-4） | 0 |

**反轉/延續線索（程式按閾值生成）：**

- 美股常規盤與盤後同向 → 开盘方向延续性较强
- 上一交易日為「高開高走」单边（跳空 +53 點、收盤較開盤 +283 點）→ 趋势延续中，反轉需要新的催化
- 南向連續 ≥10 日流出淨流出（5 日合計 -110.36 億）→ 承接力弱，反彈高度受限（高開低走概率上升）
- VIX 期貨 +8.42%（升波）→ 波動放大，日內反抽/杀跌更容易走扩

**四條開盤路徑的證據骨架（程序側，概率由模型填）：**

| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |
|---|---|---|---|
| 高開高走 | 多頭開盤票 1：A50期貨 +0.17 | 上行日內票 2：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 555 點（殺熊已部分兑现） | __ |
| **高開低走（反轉）** | 多頭開盤票 1：A50期貨 +0.17 | 下行日內票 5：牛證街貨六日遞增（回落重貨帶可觸發殺牛）、牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 ≥10 日流出、七巨頭盤後均值續跌、VIX 期貨 +8.4%（升波，殺跌易走擴） | __ |
| **低開高走（反轉）** | 空頭開盤票 4：納指期貨 -2.63、標普期貨 -1.33、ADR 盤後均值折溢價 -1.08、KWEB 盤後 -0.53 | 上行日內票 2：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 555 點（殺熊已部分兑现） | __ |
| 低開低走 | 空頭開盤票 4：納指期貨 -2.63、標普期貨 -1.33、ADR 盤後均值折溢價 -1.08、KWEB 盤後 -0.53 | 下行日內票 5：牛證街貨六日遞增（回落重貨帶可觸發殺牛）、牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 ≥10 日流出、七巨頭盤後均值續跌、VIX 期貨 +8.4%（升波，殺跌易走擴） | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：近5日平均振幅 284 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 2 vs 下行票 5） | __ |

> 反轉共振計分 2/4；震盪共振計分 0/4（開盤票差 3、昨日振幅/近5日均值 59.0%、量能/近5日 1.14 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。

**總判斷：外圍美股期指大跌、VIX 升波、南向連續 10 日流出、ADR 盤後折價擴大，開盤方向票傾向「低開」（下 4 上 1 平 3）；上一交易日「高開高走」單邊上漲，反轉風險評分 2，箱體震盪評分 0，基準情景為「低開低走」，反轉路徑「低開高走」次之。**

### 五條路徑機率與條件

| 路徑 | 機率 | 觸發條件 | 開盤 30 分鐘確認信號 | 失效條件 |
|------|------|----------|----------------------|----------|
| **高開高走（趨勢延續）** | 5% | 夜期升水維持 >150 點、ADR 盤後轉溢價、南向資金轉流入 | 開盤升水 >150 點、成交額超前 30 分鐘、南向實時轉正 | 夜期升水快速收窄、南向持續流出 |
| **高開低走（利好出盡/反轉）** | 15% | 夜期高開但升水<50 點、上一日收盤位置 0.77（高位）、牛證重貨帶遠、南向連續流出、常規盤與盤後方向相反（美股盤中跌、期指跌） | 開盤高開 50-150 點但 30 分鐘內翻綠、成交萎縮、外圍期指轉跌 | 開盤即大幅高開>200 點且成交放量 |
| **低開高走（逢低吸納/反轉）** | 25% | 夜期低開但基差未轉貼水、熊證重貨帶在上方且熊證街貨遞增（利多殺熊）、南向流出縮窄、期指亞市時段回穩 | 低開 50-150 點、開盤 30 分鐘收復失地、成交放大、南向實時減流出 | 低開>200 點且繼續下探、VIX 期貨再升 |
| **低開低走（趨勢向下）** | 45% | 美股期指大跌（ES -1.33%、NQ -2.63%）、南向連續 10 日流出 -110 億、ADR 盤後折價 -1.08%、開盤方向票下 4 上 1、VIX 期貨 +8.42% | 低開>100 點、開盤 30 分鐘創新低、成交額不縮反增、南向實時大幅流出 | 開盤低開<50 點且迅速收復、A50 期貨大漲 |
| **區間震盪（箱體拉鋸/平開）** | 10% | `derived.box.oscillation_score=0`（不達標）、隱含跳空小、昨日振幅擴大（452 點 > 5 日均 284 點）、成交額放大（2143 億 > 5 日均 1879 億） | 開盤 |跳空|≤30 點、30 分鐘內震盪、成交額極度萎縮 | 任一方向突破 100 點且成交放大 |

**反轉風險：** `derived.reversal_risk_score=2`，**反轉（高開低走/低開高走）概率上升至約 40%**，關鍵線索：① 南向連續 ≥10 日流出承接力弱；② 上一日「高開高走」趨勢延續中，反轉需新催化；③ VIX 期貨升波放大日內波動；④ 美股常規盤與期指同向下行，開盤方向延續性強（`derived.reversal_clues`）。

**箱體震盪：** `derived.box.oscillation_score=0`，**區間震盪概率低（約 10%）**，昨日振幅擴大 59%、成交額放大 14%、開盤方向票多空不平衡（下 4 上 1），不符合縮量收斂特徵。

**基準情景：** **低開低走（45%）**，預計開盤跳空 -200 至 -50 點，全日區間 23100-23400（寬度 300 點，兼容 5 日均幅 284 點），關鍵驅動為美股期指與南向資金雙重利空。

### 今日重點觀察清單
1. **美股收盤最終表現**（美股尚在盤中，10:43 ET 收盤價將決定最終外圍傳導強度）。
2. **夜期升水能否維持**（現升水 106 點，若跌破 50 點甚至貼水，確認低開低走）。
3. **南向資金實時流向**（連續 10 日流出能否在開盤首小時出現邊際改善）。
4. **23800 熊證重貨帶壓力**（若反彈觸及，觀察殺熊回吐力度）。
5. **VIX 期貨走勢**（持續升波將放大日內波動，利好波段操作不利趨勢持續）。

【預測】direction=低開; gap_range=-200~-50; intraday=低開低走; reversal_prob=0.40; osc_prob=0.10; base_low=23100; base_high=23400; prob=0.45; key_signal=us_futures

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, referencing fields correctly, and outputting in Traditional Chinese with Markdown.

Key constraints:
1. Conclusion first in each module.
2. Only use input data, no fabrication.
3. Mark missing data as "本期數據暫缺".
4. Use Markdown, professional tone.
5. Final "今日重點觀察清單" (3-5 items).
6. Do not reproduce tables, reference numbers with field names in parentheses.
7. Module 11 must have a specific structured prediction line at the end.

Let's analyze the data first.

**Timing Context:**
- `timing.collected_utc`: "2026-10-30 14:43 UTC" (22:43 HKT)
- `timing.hk_phase`: "post_close" (HK market closed)
- `timing.us_phase`: "us_regular" (US market **in session** at 10:43 ET)
- `timing.us_phase_note`: "美股**正在盤中**（10:43 ET）：本表「常規盤收盤」實為盤中最新價..."
- `timing.ah_status`: "pre_session" (US after-hours not started yet)
- `timing.target_date`: "2026-11-02" (Next trading day is Nov 2, likely Monday)
- `timing.is_pre_open`: false (Collection happened after HK close)

**Module 1: Overnight US Market Analysis**
- US Indices (DJI, SPX, IXIC) show "regular_close" but `timing.us_phase` is `us_regular`, meaning these are **intraday latest prices**, not final closes. The session_end_et is "Oct 30 10:42AM EDT".
- Sectors: Tech (XLK) -3.76%, Energy (XLE) +1.41%, Staples (XLP) +1.22%, Healthcare (XLV) +0.74%.
- Megacaps: NVDA -2.92%, AAPL -0.22%, MSFT -1.14%, GOOGL -1.09%, AMZN -1.80%, META -0.23%, TSLA -0.43%.
- US Futures (ES, NQ, YM, VIX, A50): ES -1.33%, NQ -2.63%, YM -0.58%, VIX Fut +8.42%, A50 +0.17%. These are 24h continuous.
- US After-hours: `ah_status` is `pre_session`, so no after-hours data yet. `us_afterhours.rows` show `after_hours` data but `as_of_et` is "2026-10-29 19:55:00-04:00" (previous day's after-hours). `window_mix` is "unknown". Since US is in regular session, after-hours hasn't started.
- Transmission to Asia: US futures down (ES, NQ), VIX up, A50 slightly up.

**Module 2: Macro & Assets**
- Yields: 10Y 4.989%, 5Y 4.801%, 3M 3.998%. 2Y missing. Date 2026-10-30.
- Commodities: WTI 104.305 (+2.26%), Gold 3920.556 (-2.75%). Date 2026-10-30.
- VIX: 17.20 (+1.71%), as_of 2026-10-29 (previous close).
- DXY: 102.04 (-0.15%), as_of 2026-10-29 (previous close).
- VHSI: Not available (write "暫缺").

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (0700/TCEHY): Regular discount +0.01% (implied 383.63 vs hk_ref 383.6). OTC, no AH.
- Alibaba (9988/BABA): Regular discount -0.03% (implied 97.02 vs hk_ref 97.05). AH discount -1.08% (implied 96.0 vs hk_ref 97.05, as_of 2026-10-29 19:55 ET).
- Meituan (3690/MPNGY): Regular discount -0.02% (implied 71.59 vs hk_ref 71.6). OTC, no AH.
- JD (9618/JD): Regular premium +0.49% (implied 100.89 vs hk_ref 100.4). No AH data.
- Baidu (9888/BIDU): Regular premium +0.16% (implied 75.82 vs hk_ref 75.7). No AH data.
- NetEase (9999/NTES): Regular premium +0.96% (implied 178.4 vs hk_ref 176.7). No AH data.
- PDD: No HK ref.
- USDHKD: 7.8451.
- Mean regular discount: 0.262% (derived.open_bias.adr_discount_mean). Mean AH discount: -1.08% (derived.open_bias.adr_discount_ah_mean, only 1 coverage BABA).

**Module 4: Night Futures & Futures**
- HSI Futures (Oct 30 22:42): 23400.11, +0.48% (change +112.11). Prev 23288.
- HSI Cash (Oct 30 16:08): 23294.42, +1.46%.
- Basis: +105.69 (Futures premium). Not suspect.
- OI: Missing.
- Direction: Futures higher than cash close, premium widened.

**Module 5: Southbound Funds**
- Latest (2026-10-30): Total net outflow -35.6bn RMB (SH -22.61, SZ -12.98). Turnover 741.91bn.
- History: 10 consecutive days of net outflow (streak 10 days, capped). 5-day sum -110.36bn (derived.flow.south_5d_sum).
- Trend: Persistent outflow.

**Module 6: Sector Outlook**
- Tech: US Tech down heavily (-3.76%), NVDA -2.92%. ADR regular discounts small/positive (Tencent +0.01%, BABA -0.03%, Meituan -0.02%, JD +0.49%, BIDU +0.16%, NTES +0.96%). HK Tech stocks today (Oct 30) closed up (Tencent +1.59%, BABA +0.99%, Meituan +3.47%, JD +1.88%, NTES +2.49%, Xiaomi +3.12%). HSTECH closed +0.29% (3754.9 vs 3744.14).
- Financials: US Financials -0.47%. HK Banks up (HSBC +0.15%, CCB +1.28%, ICBC +1.48%, BoC +0.16%). Ping An +0.24%.
- Energy: US Energy +1.41%, WTI +2.26%. HK CNOOC +2.92%.
- Property: No specific HK property data in hk_stocks, but general sentiment.
- Consumption: US Staples +1.22%, Discretionary -0.61%. HK Anta +4.06%, Kuaishou +1.14%.

**Module 7: HK Today Focus (Global Asia & A-share)**
- Asia indices (session_state "已收盘" - Oct 30): Nikkei -2.12%, KOSPI -3.48%, TWSE -2.49%.
- A-share (Oct 30): SH -1.44%, SZ -2.73%, ChiNext -4.13%.
- HK Market (Oct 30): HSI +1.46% (23294.42), HSTECH +0.29% (3754.9). Turnover 2143.18bn HKD (high).
- Focus: Divergence between HK strength (HSI +1.46%) and US/Asia weakness. Southbound outflow continues. A-share sharp drop.

**Module 8: CCASS**
- Status: missing. "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

**Module 9: CBBC Street Distribution**
- Status: ok. Date 2026-10-30.
- Ratio: Bull 43.2% : Bear 56.8%.
- Bull Heavy: 22500-22599 (1003.7).
- Bear Heavy: 23800-23899 (986.3).
- Spot (Futures?): 23294.42 (derived.structure.spot).
- Dist to Bull Heavy: 744.9 pts. Dist to Bear Heavy: 555.1 pts.
- 6-day History (Old->New): Bull: 7504.8 -> 7708.7 (Increasing). Bear: 7329.1 -> 10147.9 (Increasing sharply).
- Interpretation: Bear street goods increasing significantly, pressure above. Bull goods increasing but further away.

**Module 10: Key Support/Resistance**
- HSI History: Recent high 24524.63 (Oct 14), Recent low 22803.77 (Oct 23).
- MA5: 23120.21, MA10: 23333.55. Spot 23294.42 (above MA5, below MA10).
- Futures Basis: +105.69.
- CBBC: Bear heavy 23800-23899 (Resistance), Bull heavy 22500-22599 (Support).
- Derived Box: avg_range_5d 284.3, last_range 452.1 (expanding). Turnover ratio 1.14 (expanding). Oscillation score 0.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived inputs:
  - `open_bias`: US megacap close mean -1.12%, AH mean -0.62%, ES -1.33%, NQ -2.63%, A50 +0.17%, VIX Fut +8.42%, ADR regular mean +0.26%, ADR AH mean -1.08% (1 coverage), KWEB AH -0.53%.
  - `implied_gap_pts`: null (not pre-open window).
  - `last_day_close_position`: 0.77 (Close near high of day).
  - `last_day_path`: "高開高走" (Gap +53, Close-Open +283).
  - `box`: avg_range_5d 284.3, last_range 452.1 (expanding), turnover ratio 1.14 (expanding). Open votes: Up 1, Down 4, Balance 3. Oscillation score 0.
  - `structure`: Bull heavy 22500-22599 (dist 745), Bear heavy 23800-23899 (dist 555). Bull 6d trend "递增", Bear 6d trend "递增".
  - `flow`: South 5d sum -110.36, Streak 10 days outflow.
  - `technicals`: HSI 5d chg +0.87%, Spot vs MA5 +0.75%, MA5 23120, MA10 23333.
  - `reversal_risk_score`: 2.
  - `reversal_clues`: 
    1. US regular & AH same direction -> open direction continuity strong.
    2. Last day "高開高走" -> trend continuing, reversal needs new catalyst.
    3. Southbound continuous >=10 days outflow -> weak support, rebound limited (high open low go prob up).
    4. VIX Fut +8.42% -> vol expansion, intraday reversal/selloff easier.

- Prediction Logic for Nov 2 (Monday):
  - US Market (Friday Oct 30) closed weak (indices down 0.5% to 2%). Futures (ES/NQ) down significantly (-1.33%/-2.63%) during US session (data as of 22:42 HKT / 10:42 ET). Since US was still in session, the "close" prices are intraday. The futures reflect the continuation.
  - A50 futures slightly up (+0.17%).
  - ADR regular discounts mostly flat/slight premium. BABA AH discount -1.08% (stale, from prev day AH).
  - Southbound: 10 days outflow.
  - HSI Friday closed +1.46% at 23294, near day high (position 0.77). "高開高走".
  - Night Futures (HSI Fut) at 22:42 HKT: 23400 (+105 pts premium vs cash close 23294).
  - For Monday open: US Friday close (final) unknown yet (data is 10:43 ET). But futures point down. A50 flat. HK outperformed Friday.
  - Derived `open_bias` votes: Down 4, Up 1, Balance 3. Suggests **Low Open** bias.
  - `reversal_risk_score` 2: Reversal prob up. Clues point to "High Open Low Go" risk if opens high, but bias is Low Open. So "Low Open High Go" (reversal up) or "Low Open Low Go" (trend down).
  - `oscillation_score` 0: Low oscillation prob.
  - Structure: Bear heavy at 23800-23899 (above), Bull heavy at 22500-22599 (below). Spot 23294.
  - Flow: Southbound outflow 10 days.

- Five Paths:
  1. **高開高走**: Unlikely given US futures down, open_bias down votes 4.
  2. **高開低走**: Possible if A50/China sentiment diverges strongly positive at open, but US futures drag later. Reversal clues: Southbound outflow, VIX up, Last day trend up.
  3. **低開高走**: Possible if US futures rebound overnight, Southbound stems outflow, Bear heavy absorbed. Reversal clues: VIX up (vol helps bounce), Bull street goods increasing.
  4. **低開低走**: Most aligned with US futures down, Southbound outflow, Bear heavy above, Open bias down.
  5. **區間震盪**: Oscillation score 0, range expanding, volume expanding. Unlikely.

- Probabilities:
  - Low Open Low Go (Trend Down): High, say 45%.
  - Low Open High Go (Reversal Up): Moderate, say 25% (Reversal risk score 2).
  - High Open Low Go (Reversal Down): Low-Moderate, say 15% (If opens high on A50/China news).
  - High Open High Go: Low, say 5%.
  - Range Bound: Low, say 10% (Oscillation score 0).

- Reversal Prob (High Open Low Go + Low Open High Go): 15% + 25% = 40% (derived.reversal_risk_score 2 supports elevated).
- Osc Prob: 10% (derived.oscillation_score 0).
- Base Range: Avg 5d range 284 pts. Last range 452. Box center ~23294. Low ~23150, High ~23450? Or wider given vol expansion. Derived box avg_range_5d 284. Last range 452. Let's use 23000 - 23500 (500 pts) or 23100 - 23400 (300 pts). `base_low`/`base_high` should be compatible with avg_range_5d (284). Let's say 23100 - 23400 (300 pts).
- Key Signal: `us_futures` (ES/NQ down) / `southbound` (outflow).

- Structured Prediction Line:
  `direction=低開` (Gap negative), `gap_range=-200~-50` (guessing based on ES -1.33% ~ -100 pts, NQ -2.6% ~ -200 pts on HSI beta), `intraday=低開低走`, `reversal_prob=0.40`, `osc_prob=0.10`, `base_low=23100`, `base_high=23400`, `prob=0.45`, `key_signal=us_futures`.

Wait, `direction` options: 高開|低開|平開|區間震盪. `intraday` options: 高開低走|高開高走|低開高走|低開低走|區間震盪.
If `direction=低開`, `intraday` can be `低開高走` or `低開低走`.
I will set `direction=低開`, `intraday=低開低走` as base case.
`reversal_prob` = Prob(高開低走 or 低開高走).
`osc_prob` = Prob(區間震盪).

Let's draft the report.

**Formatting Checklist:**
- Module titles exactly as specified (## 1. 隔夜美股盤後分析 etc.)
- Reference format: `(field.name)`.
- No tables.
- Traditional Chinese.
- Final prediction line exactly as format.

**Module 1 Specifics:**
- Must state "隔夜收盤＋今日盤中進行" because `us_phase` = `us_regular`.
- Must reference `timing.us_et_now` (10:43 ET).
- Indices: DJI -0.53%, SPX -1.26%, IXIC -2.06% (intraday).
- Sectors: Tech lead decline, Energy/Staples/Healthcare up.
- Megacaps: NVDA -2.92%, others mixed.
- Futures: ES -1.33%, NQ -2.63%, YM -0.58%, VIX Fut +8.42%, A50 +0.17%.
- After-hours: `ah_status` = `pre_session`, so "尚未進入盤後時段". `us_afterhours` data is stale (Oct 29).
- Transmission: US futures point lower, VIX up, A50 resilient. Negative bias for Asia open.

**Module 3 Specifics:**
- Compare Regular vs AH discount.
- Tencent/Meituan OTC no AH (normal).
- BABA Regular -0.03%, AH -1.08% (wider discount in AH).
- Mean Regular +0.26%, Mean AH -1.08% (only BABA).
- AH discount wider suggests potential downside pressure if tracked.

**Module 11 Prediction Construction:**
- Target Date: 2026-11-02 (Monday).
- Title: "## 11. 開盤預測總結（2026-11-02）"
- Five paths with probabilities, conditions, confirmation, invalidation.
- Structured line at end.

Let's write.
```

</details>
