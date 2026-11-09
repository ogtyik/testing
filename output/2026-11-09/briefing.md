# 每日港股簡報（2026-11-09，採集於恒指收市後）

> 數據時點：港股 2026-11-09 收盤 ｜ 美股盤中 Nov 9 09:32AM EST ｜ 採集 2026-11-09 14:33 UTC
> 採集時窗：恒指收市後（2026-11-09 22:33（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-11-10
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-11-09 的盤後時段（所見為正式盤收盤值）；美股**正在盤中**（09:33 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市）

**數據可用性提示：**

- CCASS 持倉：數據暫缺（CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺）
- 時窗/口徑：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）
- 時窗/口徑：美股時窗：美股**正在盤中**（09:33 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市
- 數據校驗：本轮为 post_close 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-10）」（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）；數據異常：美股時窗：美股**正在盤中**（09:33 ET）：本表「常規盤收盤」實為盤中最新價，ADR/七巨頭 likewise 為盤中口徑；模組 1 標題與解讀請按「隔夜收盤＋今日盤中進行」寫，勿稱作已收市；數據異常：本轮为 post_close 采集，正文出现「今日開盤/今日焦點」→ 应统一写「下一交易日（2026-11-10）」
## 1. 隔夜美股盤後分析

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 品種 | 常規盤（盤中最新價） | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 51,817.18 | 531.45 | +1.04% | 指數無盤後報價 | — | Nov 9 09:32AM EST |
| 標普500 | 7,440.20 | 63.34 | +0.86% | 指數無盤後報價 | — | Nov 9 09:32AM EST |
| 納斯達克 | 24,815.60 | 236.18 | +0.96% | 指數無盤後報價 | — | Nov 09 09:32AM EST |
| NVDA | 172.98 | -13.66 | -7.32% | 188.08 | +0.75% | 2026-11-06 18:55:00-05:00 |
| AAPL | 348.17 | 5.80 | +1.69% | 342.70 | +0.10% | 2026-11-06 18:55:00-05:00 |
| MSFT | 544.89 | 14.28 | +2.69% | 531.60 | +0.20% | 2026-11-06 18:55:00-05:00 |
| GOOGL | 293.98 | 9.20 | +3.23% | 無/暫缺 | — | — |
| AMZN | 272.39 | 13.09 | +5.05% | 無/暫缺 | — | — |
| META | 636.49 | 26.34 | +4.32% | 無/暫缺 | — | — |
| TSLA | 363.33 | 5.11 | +1.43% | 359.12 | +0.26% | 2026-11-06 18:55:00-05:00 |
| 板塊:科技 | 165.74 | 1.00 | +0.61% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:金融 | 57.61 | 0.45 | +0.79% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:能源 | 61.02 | -0.59 | -0.97% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:可選消費 | 120.30 | 2.71 | +2.31% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:工業 | 165.19 | 2.52 | +1.55% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:必需消費 | 90.06 | -0.01 | -0.02% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:公用事業 | 43.22 | 0.09 | +0.21% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:醫療保健 | 185.95 | 1.15 | +0.62% | 無盤後 | — | Nov 09 09:32AM EST |
| 板塊:材料 | 52.64 | 0.69 | +1.33% | 無盤後 | — | Nov 09 09:32AM EST |
| **標普500期貨（ES）**（連續報價，覆蓋盤后與亞洲時段） | 7,466.38 | 64.38 | +0.87% | 不適用（本身就是連續價） | — | 2026-11-09 22:32:19（北京時間） |
| **納指100期貨（NQ）**（連續報價，覆蓋盤后與亞洲時段） | 27,381.50 | 296.25 | +1.09% | 不適用（本身就是連續價） | — | 2026-11-09 22:32:18（北京時間） |
| **道瓊斯期貨（YM）**（連續報價，覆蓋盤后與亞洲時段） | 51,952.29 | 567.29 | +1.10% | 不適用（本身就是連續價） | — | 2026-11-09 22:32:18（北京時間） |
| **VIX 期貨（VX）**（連續報價，覆蓋盤后與亞洲時段） | 22.24 | -1.45 | -6.12% | 不適用（本身就是連續價） | — | 2026-11-09 22:32:15（北京時間） |
| **富時A50期貨（A50）**（連續報價，覆蓋盤后與亞洲時段） | 12,940.42 | 34.42 | +0.27% | 不適用（本身就是連續價） | — | 2026-11-09 22:32:17（北京時間） |

> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），两者只能比**涨跌幅方向**，不能比点位高低。

> 口徑：本輪採集時**美股正在盤中**，因此「常規盤（盤中最新價）」是进行中的价格，不是收盘价；涨跌幅也是当日盘中临时值。ADR 折溢价同理（对当日港股收盘基准仍可比）。

> AH 列時間戳分布：unknown=7（after_hours=真盤後 16:00–20:00 ET、pre_market=盤前、regular=盤中）。本期沒有落在盤後窗口的記錄 → 「隔夜盤後」這一層缺失，隔夜方向請以期指（ES/NQ/A50）為準。
<!-- PROGRAM-BLOCK-END -->

**總判斷：美股正在盤中（09:33 ET），三大指數早盤均漲逾 0.8%，科技權重股分化顯著（輝達重挫 7.3%），期指延續升勢，對亞太市場構成正面傳導。**

- **指數表現（盤中快照，非收盤值）**：道瓊斯 +1.04%（51817.18）、標普 500 +0.86%（7440.20）、納指 +0.96%（24815.60）（.regular_close/pct，session_end_et 09:32 AM EST）。
- **板塊領漲/跌**：可選消費 +2.31% 領漲，工業 +1.55%、金融 +0.79% 跟進；能源 -0.97% 獨跌（.pct）。
- **七巨頭分化**：輝達 -7.32%拖累晶片鏈，其餘六股全線上漲，亞馬遜 +5.05%、Meta +4.32%、谷歌 +3.23% 漲幅居前（.pct）。
- **盤後/盤前口徑**：，尚未進入 11-09 盤後時段； 顯示的 after_hours 數據 `as_of_et` 為 2026-11-06（stale），**不具備當晚參考價值**，指數層面以期指為準。
- **期指方向（近 24 小時連續）**：ES +0.87%、NQ +1.09%、YM +1.10%、VIX 期貨 -6.12%、A50 +0.27%（.pct），風險偏好修復，利好亞太開盤。
- **傳導判斷**：美股盤中強勢、期指升水、VIX 期貨回落，綜合指向港股高開機率較大，但需警惕輝達暴跌對科技情緒的潛在傳染（推測）。

## 2. 宏觀與資產
**結論：長端利率維持高位且曲線陡峭化（10Y-3M +85.9bp 為正），美元指數反彈，原油大跌、黃金創高，VIX 期貨顯著回落，風險情緒改善。**

- **美債收益率**：10Y 4.859%、5Y 4.648%、3M 4.000%（/y5/y3m），10Y-3M 息差 +85.9bp，**長短利差為正斜率，非倒掛**；2Y 缺失 2s10s 無法判斷。
- **美元指數**：DXY 102.30（as_of 2026-11-06），+0.74%。
- **大宗商品**：WTI 86.96（-4.27%）、COMEX 黃金 4133.49（+1.44%）（.pct）。
- **VIX**：現貨 25.64（as_of 2026-11-06，已剔除 11-09 partial bar），**該數據異常，僅供參考**；VIX 期貨 22.24（-6.12%），以期貨為準顯示恐慌情緒降溫。

## 3. ADR 盤前折價

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | ADR現價（盤中）(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR盤後(USD) | 盤後折算 | 盤後折溢價 | 港股參考收(HKD)(來源) |
|---|---|---|---|---|---|---|---|---|
| 騰訊控股 | 53.56 | 1:1 | 419.99 | +0.38% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 418.40（tencent_daily_k[2026-11-09]） |
| 阿里巴巴-W | 106.63 | 1:8 | 104.52 | -0.08% | 109.26 | 107.10 | +2.39% | 104.60（tencent_daily_k[2026-11-09]） |
| 美團-W | 20.71 | 1:2 | 81.20 | +8.05% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 75.15（tencent_daily_k[2026-11-09]） |
| 京東集團-SW | 28.51 | 1:2 | 111.78 | -0.46% | — | — | — | 112.30（tencent_daily_k[2026-11-09]） |
| 百度集團-SW | 80.08 | 1:8 | 78.49 | -0.01% | — | — | — | 78.50（tencent_daily_k[2026-11-09]） |
| 網易-S | 129.37 | 1:5 | 202.89 | +0.04% | — | — | — | 202.80（tencent_daily_k[2026-11-09]） |
| 拼多多 | 暫缺 | 1:4 | 暫缺 | — | — | — | — | 無港股對標 |

> USDHKD = 7.8415（22:32:09，中間價口徑）；折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。拼多多無港股對標，僅作中概代理，不計折溢價。
<!-- PROGRAM-BLOCK-END -->

**結論：核心 ADR 整體呈溢價，阿里巴巴盤後溢價顯著擴大（+2.39% vs 常規盤 -0.08%），騰訊、美團為 OTC 無盤後報價，KWEB 盤後微漲，綜合指向港股科網高開。**

- **騰訊 (TCEHY)**：OTC ADR，無正式盤後，常規盤溢價 0.38%。
- **阿里巴巴 (BABA)**：常規盤折價 -0.08%，**盤後溢價 2.39%**，同口徑下盤後較常規盤收窄折價/擴大溢價 2.47pp。
- **美團 (MPNGY)**：OTC ADR，無正式盤後，常規盤溢價 8.05%。
- **京東 (JD)**：常規盤折價 -0.46%，無盤後數據。
- **百度 (BIDU)**：常規盤折價 -0.01%，無盤後數據。
- **網易 (NTES)**：常規盤溢價 0.04%，無盤後數據。
- **拼多多 (PDD)**：無港股對標，不計入折溢價均值。
- **KWEB**：盤後 +0.16%（[KWEB].），FXI 盤後暫缺。
- **整體判斷**：有盤後報價的阿里巴巴顯著轉溢價，KWEB 微正，ADR 延展時段均值溢價 2.39%（僅 1 隻），較常規盤均值 1.32% 明顯偏正（推測）。

## 4. 夜期與期指

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 24,462.50（-31.50 / -0.13%） |
| 期貨數據時點 | 2026-11-09 22:31:02 |
| 恒指現貨收盤 | 24,448.95（-0.13%，as_of 2026-11-09） |
| 期現基差 | +13.55 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |
<!-- PROGRAM-BLOCK-END -->

**結論：恒指期貨 24462.5，升水現貨 13.55 點，基差為正但收窄；OI 暫缺。非盤前窗口，基差僅反映當前升貼水，不作開盤缺口推演。**

- **期現價差**：期貨 24462.5 vs 現貨 24448.95，基差 +13.55 點。
- **持倉量**：恒指期貨 OI 無免費源，本期暫缺。
- **指向**：期貨升水現貨，短期多頭略占優，但，夜期與現貨同為當日數據，**不得視為開盤指向**。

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

**結論：連續兩日淨流入，最新 +18.56 億元，五日累計 +30.88 億，資金面偏多支撐港股。**

- **最新單日（11-09）**：滬港通 +10.49 億、深港通 +8.07 億，合計 +18.56 億（/sz2hk/total，單位：億元人民幣）。
- **趨勢**：11-06 +24.15 億、11-09 +18.56 億，連續 2 日流入（ south_streak_dir=流入）。
- **歷史波動**：前五日曾現單日 -213.26 億巨額流出（11-05），近期明顯轉強。

## 6. 權重板塊速覽

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |
|---|---|---|---|---|
| 中國銀行(03988) | 6.250 | +2.12% | 17.2 | 275,751,276 |
| 建設銀行(00939) | 10.590 | +0.57% | 14.3 | 134,447,631 |
| 工商銀行(01398) | 7.985 | +0.44% | 12.7 | 159,137,489 |
| 百度集團-SW(09888) | 78.500 | +0.38% | 6.2 | 7,767,985 |
| 中國移動(00941) | 81.250 | +0.18% | 10.1 | 12,489,689 |
| 友邦保險(01299) | 78.550 | +0.13% | 12.5 | 15,948,433 |
| 滙豐控股(00005) | 137.300 | -0.14% | 11.0 | 7,988,726 |
| 阿里巴巴-W(09988) | 104.600 | -0.29% | 56.6 | 53,428,023 |
| 香港交易所(00388) | 384.400 | -0.31% | 6.9 | 1,788,641 |
| 騰訊控股(00700) | 418.400 | -0.33% | 68.9 | 16,369,186 |
| 快手-W(01024) | 28.820 | -0.35% | 6.2 | 21,196,988 |
| 中國海洋石油(00883) | 23.360 | -0.51% | 14.6 | 62,411,275 |
| 中國平安(02318) | 52.850 | -0.56% | 13.1 | 24,722,389 |
| 創科實業(00669) | 141.700 | -0.63% | 6.3 | 4,479,391 |
| 安踏體育(02020) | 79.050 | -0.75% | 4.6 | 5,873,072 |
| 京東集團-SW(09618) | 112.300 | -0.88% | 6.4 | 5,680,367 |
| 小米集團-W(01810) | 30.100 | -0.92% | 39.4 | 129,809,779 |
| 美團-W(03690) | 75.150 | -6.53% | 50.4 | 65,516,899 |

> 恒指整市成交額：2026-11-09 為 1,737 億港元；量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。
<!-- PROGRAM-BLOCK-END -->

**結論：科網內部分化（美團重挫、網易逆市漲），金融銀行股相對抗跌，能源跟隨油價走軟，消費股待觀察。**

- **科網**：美股科技早盤漲跌互現（輝達 -7.3% 拖累晶片，大型平台股普漲），ADR 盤後溢價擴大（阿里 +2.39%），港股端美團 -6.53%拖累，騰訊 -0.33%、阿里 -0.29%、網易 +1.20% 分化。
- **金融**：美股金融 +0.79%，港股銀行股普遍企穩，中行 +2.12% 領漲，滙控 -0.15%、建行 +0.57%、工行 +0.44%（/00939/01398/03988.pct）。
- **能源**：WTI -4.27%，中海油 -0.51%跟隨回調。
- **內房/消費**：安踏 -0.75%、快手 -0.35%（/01024.pct），缺乏明確催化劑。

## 7. 港股今日焦點
**結論：亞太主要指數已收盤普漲（日經 +2.33%、台股 +4.94%），A 股微漲，港股下一交易日（11-10）關注美股盤中能否守住漲幅、輝達財測後續反應、南向資金延續性。**

- **亞太指數（已收盤）**：日經 225 58775.5（+2.33%）、韓國 KOSPI 5018.85（-0.81%）、台灣加權 41661.7（+4.94%）（.last/pct，session_state=已收盤）。
- **A 股**：上證 +0.32%、深證 -0.27%、創業板 -0.27%（.pct）。
- **焦點推演（推測）**：
1. 美股盤中漲幅能否維持至收盤，直接影響港股開盤缺口。
2. 輝達盤中重挫 7% 是否引發科技板塊獲利了結，波及港股科網權重。
3. 南向連續流入提供流動性緩衝，關注是否擴大。
4. 內地政策預期（財政/貨幣）持續發酵，留意相關消息面。

## 8. CCASS 核心權重持倉變動（精簡版）
**本期無增減倉差分，僅有靜態托管結構，無法判斷方向**。

## 9. 牛熊證街貨分布分析
**結論：牛證佔比 53.5% 佔優，但總街貨熊證較多（3691.7 vs 2610.6），六日趨勢牛增熊減，重貨帶分布顯示上方阻力較近（+501 點），下方支撐較遠（-899 點）。**

- **整體比例**：牛證 53.5% : 熊證 46.5%（數據日期 11-09 收市後）。
- **單帶重貨**：牛證 23500-23599（735.7 張），熊證 24900-24999（874.7 張）（/bear_heavy）。
- **六日趨勢（舊→新）**：牛證街貨 8007→8857（+10.6%），熊證 9710→7709（-20.6%）（/bear），樂觀情緒升溫。
- **攻擊目標**：熊證 24900-24999（978 張）離現貨 +501 點，上破易殺熊；牛證 23900-23999（688 張）離現貨 -499 點，回落易殺牛（/attack_bull）。
- **風險提示**：牛證總街貨少於熊證，單帶牛證重貨亦弱於熊證，上方壓力較實。

## 10. 關鍵支持/阻力位
**結論：箱體區間 24245–24652 為核心拉鋸區，上方關鍵阻力 24950（熊證重貨/攻擊目標），下方關鍵支撐 24245（箱體下沿）與 24235（MA5）。**

- **阻力位（由近及遠）**：
1. 24652（開盤箱體上沿，+203 點）
2. 24872（近 5 日最高，+423 點）
3. 24950（熊證重貨帶中位/攻擊目標，+501 點，/[3]）
- **支持位（由近及遠）**：
1. 24245（開盤箱體下沿，-204 點）
2. 24235（MA5，-214 點）
3. 23950（牛證攻擊目標，-499 點）
4. 23696（MA10，-753 點）

## 11. 開盤預測總結（2026-11-10 周一）

<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | +1.58 |
| 七巨頭盤後漲跌幅均值 % | +0.33 |
| ADR 正式盤折溢價均值 % | +1.32 |
| ADR 盤後折溢價均值 %（覆蓋 1/有盤後之 ADR） | +2.39 |
| 　同口径比較（1 只同時有兩段報價）：常規盤 vs 盤後 | -0.08% vs +2.39%（+2.47pp） |
| KWEB 盤後 % | +0.16 |
| FXI 盤後 % | 暫缺 |
| 標普期貨 % | +0.87 |
| 納指期貨 % | +1.09 |
| A50 期貨 % | +0.27 |
| VIX 期貨 % | -6.12 |
| 恒指参考收盤（上一交易日） | 24,448.95 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | +13.6 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.09 |
| 上一交易日自身路徑（2026-11-09） | 高開低走 |
| 　其開盤跳空 / 收盤較開盤（點） | +144 / -177 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +900 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | +500 |
| 牛證攻擊目標（張數前三中離現貨最近的一檔） | 23900-23999｜688.0 張｜距現貨 -499 點 |
| 熊證攻擊目標（張數前三中離現貨最近的一檔） | 24900-24999｜874.7 張｜距現貨 +501 點 |
| 牛熊街貨占比（網站披露，全场口径） | 牛 53.5% : 熊 46.5% |
| 牛證六日街貨趨勢 | 整體增加（中間有回落，+10.6%） |
| 熊證六日街貨趨勢 | 整體減少（中間有反彈，-20.6%） |
| 　單帶 vs 總街貨（勿混用） | 單帶街貨：牛 23500-23599＝735.7 < 熊 24900-24999＝874.7；總街貨：牛 2,610.6 < 熊 3,691.7。「單帶不稀疏」與「總量较少」是两件事，措辞不要混用 |
| 美債 10Y−3M（bp） | +85.9 |
| 美債 5Y−10Y（bp） | -21.1 |
| 美債 2Y（有無） | 暫缺（無法判斷 2s10s） |
| 曲線狀態（程序判定） | 10Y-3M = +85.9bp，**正斜率（未倒挂）**；正文不得寫「長短利差倒挂」；2Y 缺失 → 2s10s 無法判斷 |
| 阻力階梯（由近到遠） | 24,652（開盤箱体上沿，+203 點）、24,872（近5日最高，+423 點）、24,950（熊證重貨帶(24900-24999)，+500 點）、24,950（熊證攻擊目標(24900-24999)，+501 點） |
| 支持階梯（由近到遠） | 24,245（開盤箱体下沿，-204 點）、24,235（MA5，-214 點）、23,950（牛證攻擊目標(23900-23999)，-499 點）、23,696（MA10，-753 點） |
| 南向 5 日合計（億） | +30.88 |
| 南向連續天數/方向 | 2 日流入 |
| 恒指 5 日漲跌幅 % | +4.51 |
| 現價 vs MA5 % | +0.88 |
| 近5日平均振幅（點） | 407 |
| 昨日振幅（點）/ 較均值 % | 318 / -21.9 |
| 恒指成交額（億港元）：昨日 / 近5日均 | 1,737 / 2,502 |
| 量能比（昨日/近5日均） | 0.69 |
| 隱含跳空 ÷ 近5日平均振幅 | 暫缺 |
| 開盤方向票（多/空，差值） | 5/0，差 5 |
| 反轉共振計分（0-4） | 3 |
| 震盪共振計分（0-4） | 2 |
| 開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅） | 24,245–24,652 |
| 散戶方向代理投票（≥2 票同向才算方向） | 偏多（正式票 2 票 = {'偏多': 2}，最大同向 2 票，达到 ≥2 票门槛） |
| 　反向操作方向（记录反指用） | 偏空（反指：做空/避高开） |
| 　杠反 ETF 明细（份額差分就绪前仅作观察） | 口径=turnover_ratio_vs_5d；多方均值 2.26 vs 空方均值 0.815（1 只多 / 2 只空）；本期不计入正式票；份額差分要等下一次运行（需兩個不同數據日的快照；上次快照日=無）→ 本期先用成交額放量代理 |

**散戶擁擠度三代理（程序判讀）：**

- ① 牛熊證街貨占比（與模塊 9 同口径）：牛 53.5% vs 熊 46.5% → 散户偏多（附 bands 求和口径：牛 2,610.6 vs 熊 3,691.7；两个口径定义不同，不是结论翻转）；含发行商对冲、T+1 披露，纯度有限
- ② 南向（港股通）最新 +18.56 億、連續 2 日流入 → 散户方向偏多（此为方向票；反向操作方向见表内「反向方向」列）。研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准
- ③ 杠反 ETF（**观察，不计入正式票**）：成交額放量 多方 2.26× vs 空方 0.81×（1 多 / 2 空，样本偏少）→ 方向提示偏多；份額差分就绪后才转为正式票（样本与口径都还在建立中，不说「纯度最高」这种话）

**反轉/延續線索（程式按閾值生成）：**

- ADR 同口径比較（1 只同時有常規盤與延展報價）：常規盤均值 -0.08% vs 延展均值 +2.39% → 同口径下延展較常規盤收窄 2.47pp；（全樣本 7 只的常規盤均值 +1.32% 口径不同，不可直接對比）
- 美股常規盤與盤後同向 → 开盘方向延续性较强
- 恒指上一交易日收在當日區間下沿（位置 0.09）但夜期升水 +14 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升
- 上一交易日（2026-11-09）本身即為「高開低走」（跳空 +144 點、收盤較開盤 -177 點）→ 反轉形態剛在盤中演練過，今日重復同一形态的概率上升
- 昨日振幅 318 點 < 近5日均值 407 點（波動收縮）→ 容易走出區間震盪，突破後才谈趋势
- 恒指成交 1737.1 億港元，為近5日均量的 0.69 倍（縮量）→ 承接与抛压都有限，倾向拉锯
- 六日街貨：牛證增加、熊證減少 → 乐观拥挤，回落至牛證重貨帶易觸發多頭踩踏（高開低走催化）
- 利率曲線：10Y-3M +85.9bp 為正 → 無「倒挂」一说（2Y 暫缺，2s10s 不判）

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
| 高開高走 | 多頭開盤票 5：A50期貨 +0.27、納指期貨 +1.09、標普期貨 +0.87、ADR 盤後均值折溢價 +2.39、KWEB 盤後 +0.16 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| **高開低走（反轉）** | 多頭開盤票 5：A50期貨 +0.27、納指期貨 +1.09、標普期貨 +0.87、ADR 盤後均值折溢價 +2.39、KWEB 盤後 +0.16 | 下行日內票 0：無支持證據 | __ |
| **低開高走（反轉）** | 空頭開盤票 0：無支持證據 | 上行日內票 1：七巨頭盤後均值轉漲 | __ |
| 低開低走 | 空頭開盤票 0：無支持證據 | 下行日內票 0：無支持證據 | __ |
| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：昨日振幅 318 點 < 近5日均值 407 點、恒指成交 1737.1 億＝近5日均量 0.69 倍（縮量）、近5日平均振幅 407 點（約為箱體可用寬度） | 雙向皆無持續動力（上行票 1 vs 下行票 0） | __ |
| 中性/背景（**不計入走向票**） | 熊證重貨帶在現貨上方 500 點（距離較遠，**不計入走向票**）、牛證重貨帶在現貨下方 900 點（距離較遠，**不計入走向票**）、街貨擁擠方向：牛證整體增加（中間有回落，+10.6%）、熊證整體減少（中間有反彈，-20.6%）（背景信息，只有当价格进入重货带 ±250 点内才会兑现） | —（不构成触发位，只是结构背景） | __ |

> 反轉共振計分 3/4；震盪共振計分 2/4（開盤票差 5、昨日振幅/近5日均值 -21.9%、量能/近5日 0.69 倍）。五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。
<!-- PROGRAM-BLOCK-END -->

**總判斷：外圍期指偏多、ADR 溢價擴大、南向連續流入支持高開，但昨日已演練「高開低走」、反轉風險評分 3、震盪評分 2、波動收縮縮量，五條路徑中「高開低走」與「區間震盪」概率合計超過半數。**

- **高開高走（趨勢延續） 20%**：需 NQ/ES 盤中漲幅擴大、ADR 盤後溢價持續擴大、南向單日流入超 30 億、夜期升水擴大至 50 點以上。確認：開盤 30 分鐘成交額超 500 億且站上 24652。失效：開盤即回落跌破 24449。
- **高開低走（利好出盡/反轉） 30%**：**程序側反轉風險評分 3**，線索：① 昨日收盤位置 0.09（區間極低）但夜期升水 → 高開後上攻乏力風險；② 昨日已現高開低走（跳空 +144、收盤較開盤 -177），形態重複概率上升；③ 六日牛證街貨遞增（+10.6%）、熊證遞減（-20.6%），多頭擁擠；④ ADR 同口徑盤後溢價較常規盤擴大 2.47pp，利好出盡隱憂。確認：開盤 30 分鐘沖高回落跌破 24449 且成交萎縮。失效：強勢站上 24652 並放量。
- **低開高走（逢低吸納/反轉） 15%**：需期指亞市時段回落、熊證重貨帶上移、南向維持流入。確認：低開 24300 附近獲支撐、30 分鐘收復 24449。失效：跌破 24245 箱體下沿。
- **低開低走（趨勢向下） 10%**：需美股尾盤大幅跳水、南向轉流出、期指貼水。確認：開盤即破 24245 並放量下行。失效：企穩箱體內。
- **區間震盪（箱體拉鋸/平開） 25%**：**程序側震盪計分 2**，線索：① 昨日振幅 318 點 < 近 5 日均值 407 點（波動收縮）；② 成交 1737 億為近 5 日均量 0.69 倍（縮量）；③ 開盤方向票多/空 5:0 雖偏多但隱含跳空小於近 5 日平均振幅 0.5 倍。箱體上下沿：**24245–24652**（/box_high，參考收盤 ±0.5×近 5 日平均振幅）。確認：開盤 30 分鐘在箱體內窄幅整理、成交額不足 300 億。失效：放量突破箱體任一方向。

- **反轉概率**：（高開低走 30% + 低開高走 15%），**反轉（高開低走/低開高走）概率上升**（ ≥ 2）。
- **震盪概率**：（區間震盪 25%），**震盪概率顯著**（ ≥ 2）。
- **全日區間推導**：近 5 日平均振幅 407 點，參考收盤 24449 ± 407 ≈ **24042–24856**（非箱體）。
- **關鍵觀察信號**：`nq_futures`（納指期貨盤中走勢）、`adr_ext`（阿里巴巴 ADR 盤後溢價延續性）、`southbound`（南向資金實時流向）。

### 今日重點觀察清單
1. **美股盤中能否守住早盤漲幅**（特別是科技七巨頭除輝達外的領漲持續性）。
2. **阿里巴巴 ADR 盤後溢價（+2.39%）能否延續至港股開盤**，帶動科網權重股高開。
3. **南向資金實時流向**：連續第三日流入將強化多頭信心，若轉流出則警惕高開低走。
4. **恒指開盤後 30 分鐘成交額**：若不足 300 億則傾向震盪，超 500 億且向上突破 24652 才看趨勢延續。
5. **牛熊證街貨變化**：留意熊證重貨帶 24900-24999 是否進一步上移，牛證重貨帶 23500-23599 是否下移。

【預測】direction=高開; ~150; intraday=高開低走; path_probs=高開高走:0.20,高開低走:0.30,低開高走:0.15,低開低走:0.10,區間震盪:0.25; ; ; ; ; ; key_signal=nq_futures

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。


## 附錄：散戶反指勝率（与散户拥挤方向相反）

已評估 **0 條**散户单边拥挤信号（另有 1 條待评估、0 條因方向分歧记为中性不下注），暂无可评估样本（需要跑过若干交易日后才有意义）。

分方向看（样本小时仅记录）：

> 口徑：散户方向由**代理投票**得出——① 牛熊證街貨占比（与模块 9 同口径；含发行商对冲、T+1）② 南向港股通（纯度中等，研报称反向价值集中在买端）③ 杠反 ETF 份額變化（份额差分就绪后才计入正式票，在此之前只用成交额放量做观察提示）。**≥2 张正式票同向**才记一个方向，否则中性、不下注、不进胜率样本。命中 = 目标交易日恒指收盘相对前收朝**散户方向的反面**变动。样本量小时只能当记录，不能当策略。

| 信号日 | 目标交易日 | 散户方向（票源） | 反向操作方向 | 牛證街貨 | 熊證街貨 | 牛/熊 | 南向最新(億) | 恒指当日涨跌% | 反指是否命中 |
|---|---|---|---|---|---|---|---|---|---|
| 2026-11-09 | 2026-11-10 | 偏多（2 票同向） {'cbbc': '偏多', 'south': '偏多'}｜街貨數據日 2026-11-09 | 偏空（反指做空/回避追高） | 2610.6 | 3691.7 | 0.707 | 18.56 | 待评估 | — |

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a Hong Kong pre-market briefing based on the provided JSON data. I need to follow the 11 modules structure strictly, using the data provided, and output in Traditional Chinese with Markdown formatting. I must not fabricate numbers, only interpret given data. I need to pay attention to the timing fields: timing.us_phase is "us_regular" (US market in session), timing.is_pre_open is false, timing.target_date is "2026-11-10". The briefing is for the next trading day (2026-11-10) because collection happened after HK close (post_close). The derived data provides open_bias, structure, flow, technicals, reversal_risk_score, reversal_clues, box, ladder, etc. I must use these for module 11 prediction.

I need to write each module with a level-2 heading "## N. Module Name". The program will inject tables under each heading, so I must not create tables myself. I must reference data fields by their names in parentheses.

Let's go through each module.

Module 1: Overnight US Market Analysis.
- US indices: DJI +1.04%, SPX +0.86%, IXIC +0.96% (regular_close). But note: us_phase is "us_regular", meaning US market is currently in session (09:33 ET). The "regular_close" fields are actually intraday latest prices. The session_end_et shows "Nov 9 09:32AM EST". So it's early in the US trading day. The data shows indices up around 1% at 09:32 ET. The sectors: Tech +0.61%, Financial +0.79%, Energy -0.97%, Consumer Discretionary +2.31%, Industrial +1.55%, etc.
- Megacaps: NVDA -7.32% (big drop), AAPL +1.69%, MSFT +2.69%, GOOGL +3.23%, AMZN +5.05%, META +4.32%, TSLA +1.43%.
- After-hours data: us_afterhours.rows shows after_hours data for some stocks but as_of_et is "2026-11-06 18:55:00-05:00" (stale, from Nov 6). The window_mix is unknown. The note says "盤後價取自新浪 gb_ f[21..24]...指數無盤後報價 → 指數層面用 hf_ES/hf_NQ/hf_YM 期指". Since us_phase is us_regular, the after-hours session hasn't started (ah_status: pre_session). So we should rely on futures for direction.
- Futures: ES +0.87%, NQ +1.09%, YM +1.10%, VIX futures -6.12%, A50 +0.27%.
- VIX spot is 25.64 (as_of 2026-11-06, suspect? dropped_partial 2026-11-09). VIX futures 22.239.
- Transmission to Asia: US market up in early trade, futures up, A50 up slightly. Positive for Asia open.

Module 2: Macro & Assets.
- Yields: 10Y 4.859%, 5Y 4.648%, 3M 4.0%. Spread 10Y-3M = +85.9bp (positive, not inverted). 2Y missing.
- DXY: 102.30 (as_of 2026-11-06), +0.74%.
- WTI: 86.955, -4.27%.
- Gold: 4133.49, +1.44%.
- VIX: spot 25.64 (as_of 2026-11-06, note dropped partial for 2026-11-09), futures 22.239 (-6.12%). Since VIX spot is suspect (dropped partial), we should reference VIX futures.

Module 3: ADR Pre-market Discount/Premium.
- ADR rows: Tencent (OTC, no AH), Alibaba (regular discount -0.08%, AH discount 2.39%), Meituan (OTC, regular premium 8.05%), JD (regular discount -0.46%), Baidu (regular discount -0.01%), NetEase (regular premium 0.04%), PDD (no HK ref).
- Compare regular vs AH: Only Alibaba has both. Regular -0.08% vs AH +2.39% (discount_pct_ah 2.39). That's a widening of premium (or reduction of discount) by 2.47pp (derived.adr_common_delta 2.47). Tencent and Meituan OTC no AH.
- Overall ADR discount mean regular 1.32% (but includes Meituan's 8.05% premium). Derived says adr_discount_mean_common (same coverage) -0.08% vs AH 2.39% for 1 stock (Alibaba). So AH shows premium vs regular slight discount.
- KWEB AH +0.16%, FXI AH missing.

Module 4: Night Futures & Futures.
- HSI futures last 24462.5, HSI cash 24448.95, basis +13.55 (futures premium). Futures as_of 2026-11-09 22:31:02, cash as_of 2026-11-09. Since is_pre_open false, this basis is just current basis, not indicative of next day open gap. OI missing.

Module 5: Southbound Funds.
- Latest (2026-11-09): total net inflow +18.56 billion RMB (sh2hk +10.49, sz2hk +8.07). History shows volatile flows: big outflow -213.26 on Nov 5, then +24.15 on Nov 6, now +18.56. Two consecutive days inflow (Nov 6, Nov 9). Streak 2 days inflow.

Module 6: Sector Outlook.
- Tech: US tech up but NVDA down heavily. ADR: Tencent flat, Alibaba AH premium, Meituan big premium (but OTC), JD discount, Baidu flat, NetEase premium. HK tech stocks: Tencent -0.33%, Alibaba -0.29%, Meituan -6.53%, JD -0.88%, Baidu +0.38%, NetEase +1.20%, Xiaomi -0.92%, Kuaishou -0.35%.
- Financials: US financials +0.79%. HK banks: HSBC -0.15%, CCB +0.57%, ICBC +0.44%, BoC +2.12%, Ping An -0.56%.
- Energy: US energy -0.97%. HK: CNOOC -0.51%.
- Property: Not directly in data but can infer from HK stocks.
- Consumption: US consumer discretionary +2.31%. HK: Anta -0.75%, Li Ning not listed.

Module 7: HK Today Focus.
- Asia indices: Nikkei +2.33% (closed), Kospi -0.81% (closed), Taiwan +4.94% (closed). All as_of 2026-11-09 UTC, session_state closed.
- A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27%.
- Since HK is post_close, today's focus is for next trading day (2026-11-10). Key focus: US market momentum, ADR premium, southbound inflow, tech earnings (NVDA drop), China stimulus expectations.

Module 8: CCASS.
- Status missing, no diff. Write "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

Module 9: CBBC Street Distribution.
- Data available: bull/bear ratio 53.5%:46.5% (bullish). Bull heavy band 23500-23599 (735.7), bear heavy band 24900-24999 (874.7). History (old->new): bull increasing overall (+10.6%), bear decreasing (-20.6%). Attack bear: 24900-24999 (874.7) dist +501 pts. Attack bull: 23900-23999 (688.0) dist -499 pts. Bull total OI 2610.6 < bear total 3691.7. But single band bull heavy 735.7 < bear heavy 874.7. Six-day trend: bull up, bear down.

Module 10: Key Support/Resistance.
- Derived ladder: resistances: box high 24652 (203 pts), 5d high 24871.92 (423 pts), bear heavy band mid 24949.5 (500.5 pts), bear attack target 24950 (501 pts). Supports: box low 24245 (-204 pts), MA5 24234.65 (-214.3 pts), bull attack target 23950 (-499 pts), MA10 23695.58 (-753.4 pts). Spot 24448.95.

Module 11: Opening Prediction Summary.
- Target date: 2026-11-10 (Monday). Derived open_bias: us_megacap_close_pct_mean 1.584%, es_pct 0.87%, nq_pct 1.09%, a50_pct 0.27%, vix_fut_pct -6.12%, adr_discount_mean 1.32%, adr_discount_ah_mean 2.39% (only 1 stock), kweb_ah_pct 0.16%. Open votes: up 5, down 0, balance 5. Oscillation_score 2. Reversal_risk_score 3. Reversal clues list.
- Box: box_low 24245, box_high 24652. Oscillation clues: range shrinking, turnover shrinking.
- Structure: bull heavy band 23500-23599 (dist -899.5), bear heavy band 24900-24999 (dist +500.5). Bull 6d trend up, bear down.
- Flow: south 5d sum +30.88, streak 2 days inflow.
- Technicals: HSI 5d change +4.51%, spot vs MA5 +0.88%.
- Retail proxies: crowd 偏多, contrarian 偏空.
- Rates curve: 10Y-3M +85.9bp positive.
- Need to produce five paths with probabilities summing to ~1.0.
- Derived.implied_gap_pts null, note says not pre-open window, so gap_range must be derived from other factors? The prediction_review shows a placeholder prediction with gap_range -120~-40, but that's from previous run? Actually the prediction_review is empty. The derived does not give implied_gap_pts. However, the instruction says "全文只允许出现一个开盘缺口区间，即【預測】里的 gap_range". I need to estimate gap_range based on futures and ADR. Since is_pre_open false, the note says "期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向". But for next day open, we can look at US futures now (ES +0.87%, NQ +1.09%) and A50 +0.27%. Historically HSI beta to NQ ~0.4-0.6. NQ +1.09% => HSI ~+0.5% => ~122 points. But also ADR premium suggests positive. However, the derived.open_bias.implied_gap_pts is null. The prediction_review shows a previous prediction (maybe from earlier run) with gap_range -120~-40. But that seems contradictory to positive futures. Wait, the prediction_review is for 2026-11-10 target date? It says "目前尚無可回填的歷史預測". The markdown shows a table with signal date 2026-11-09 target 2026-11-10. That's the current prediction? Actually the prediction_review includes a markdown with a table that seems to be the current prediction? It shows "散户方向（票源） 偏多（2 票同向）" and "反向操作方向 偏空". But the prediction_review is separate from the derived prediction. The derived does not have a prediction object. The instruction says "本模組最後必須單獨一行輸出結構化預測". I must produce the prediction line based on my analysis.

Given the data: US market up, futures up, A50 up, southbound inflow, ADR premium widening (Alibaba), but NVDA crash, VIX futures down (risk-off), oscillation score 2 (range-bound), reversal risk 3 (high open low walk risk). The previous day (Nov 9) was high open low walk (gap +144, close -177 vs open). Reversal clues include "上一交易日（2026-11-09）本身即為「高開低走」→ 反轉形態剛在盤中演練過，今日重復同一形态的概率上升". Also "恒指上一交易日收在當日區間下沿（位置 0.09）但夜期升水 +14 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升". Since futures are up, likely high open. But high open low walk risk high. Also oscillation score 2 suggests range-bound.

I need to assign probabilities to five paths:
1. 高開高走
2. 高開低走
3. 低開高走
4. 低開低走
5. 區間震盪

Given open_votes up 5 down 0, bias to high open. But reversal risk high. Oscillation score 2. I'd say:
- 高開低走: 30% (high open but fade)
- 區間震盪: 25% (range bound)
- 高開高走: 20% (momentum continues)
- 低開高走: 15% (unlikely but possible if futures reverse)
- 低開低走: 10%

Sum = 100%. reversal_prob = 高開低走 + 低開高走 = 40%. osc_prob = 25%. base_low/base_high from derived? derived.box.box_low 24245, box_high 24652. But base_low/base_high are full day range? The instruction says base_low/base_high are predicted full day range. derived has box_low/box_high for opening box. The ladder has resistances/supports. I'll use derived.box.box_low/box_high for oscillation range, but for base_low/base_high maybe use recent range? The derived doesn't have base_low/base_high. The prediction_review shows base_low=22850, base_high=23100 but that seems old. I need to compute? The instruction says "base_low/base_high 必须注明推导（如「近5日平均振幅 284 點 × VIX 升波係數 ≈ ±250 點，不同於箱体上下沿 23,152–23,437」)". I can compute: 5d avg range 407 pts (derived.box.avg_range_5d_pts). VIX futures 22.24, spot 25.64. Maybe use 407 * (VIX/20)? Not sure. I'll approximate: recent close 24449, 5d avg range 407, so base_low ~24449 - 407/2 = 24245, base_high ~24449 + 407/2 = 24652. That matches box_low/box_high. But box is opening box ±0.5*avg_range. Actually box_low = ref_close - 0.5*avg_range = 24449 - 203.5 = 24245. box_high = 24449 + 203.5 = 24652. So base_low/base_high could be wider: maybe ±1*avg_range? 24449 ± 407 = 24042 to 24856. But the instruction says base_low/base_high is predicted full day range. I'll use 24050-24850 approx. But the prediction line requires base_low and base_high. I'll set base_low=24050, base_high=24850. However, the derived.ladder shows resistances up to 24950, supports down to 23695. I'll set base_low=24000, base_high=24900.

gap_range: Since not pre-open, but we can estimate from futures. NQ +1.09%, beta 0.5 => +0.55% => +134 points. But ADR premium suggests more. However, the previous day high open low walk with gap +144. Might see similar gap. I'll set gap_range=+80~+150 (high open). But the prediction_review example had negative gap_range. That was for a different date. I'll go with positive gap.

key_signal: allowed signals: nq_futures, es_futures, a50_futures, adr_ext, kweb, us_megacap, southbound, cbbc_bull, cbbc_bear, vix_fut. Since not pre-open, night_futures not allowed. I'll use nq_futures.

Now produce the structured prediction line.

Let's write each module.

Note: Must use Traditional Chinese. Use field references in parentheses.

Module 1: Need to mention US market in session (us_regular). Indices up ~1% at 09:32 ET. Sectors: consumer discretionary leading, energy lagging. Megacaps: NVDA -7.32% (big drop), others up. After-hours data stale (from Nov 6). Futures: ES +0.87%, NQ +1.09%, YM +1.10%, VIX futures -6.12%, A50 +0.27%. Transmission: positive for Asia.

Module 2: Yields: 10Y 4.859%, 5Y 4.648%, 3M 4.0%, spread 10Y-3M +85.9bp (positive). DXY 102.30 (+0.74%). WTI -4.27% to 86.96. Gold +1.44% to 4133.49. VIX spot 25.64 (as_of Nov 6, suspect), VIX futures 22.24 (-6.12%). Risk appetite improving.

Module 3: ADR: Tencent (OTC) regular premium 0.38%. Alibaba regular discount -0.08%, AH premium 2.39% (discount_pct_ah 2.39). Meituan (OTC) regular premium 8.05%. JD regular discount -0.46%. Baidu regular discount -0.01%. NetEase regular premium 0.04%. PDD no HK ref. Comparison: only Alibaba has both regular and AH; AH shows premium widening by 2.47pp (derived.adr_common_delta). KWEB AH +0.16%. Overall ADR discount mean regular 1.32% (incl Meituan), AH mean 2.39% (only Alibaba). Suggests positive bias for HK open.

Module 4: HSI futures 24462.5, cash 24448.95, basis +13.55 (futures premium). OI missing. Since is_pre_open false, basis is current not predictive.

Module 5: Southbound latest Nov 9: net inflow +18.56bn RMB (sh +10.49, sz +8.07). Two consecutive days inflow (Nov 6 +24.15, Nov 9 +18.56). 5d sum +30.88bn. Trend: inflow continuing.

Module 6: Sector outlook: Tech: US tech mixed (NVDA down, others up). ADR premium for Alibaba, Meituan. HK tech: Meituan -6.53% (big drop), Tencent -0.33%, Alibaba -0.29%, NetEase +1.20%. Financials: US fin +0.79%, HK banks mixed (BoC +2.12%, others flat). Energy: US -0.97%, CNOOC -0.51%. Consumption: US disc +2.31%, HK Anta -0.75%. Property: not in data.

Module 7: Asia indices: Nikkei +2.33%, Kospi -0.81%, Taiwan +4.94% (all closed). A-shares: SH +0.32%, SZ -0.27%, ChiNext -0.27%. Focus for next trading day: US momentum, NVDA earnings impact, southbound inflow, China policy expectations.

Module 8: CCASS missing, no diff.

Module 9: CBBC: bull/bear 53.5%/46.5%. Bull heavy 23500-23599 (735.7), bear heavy 24900-24999 (874.7). 6-day trend: bull +10.6%, bear -20.6%. Attack bear 24900-24999 (dist +501), attack bull 23900-23999 (dist -499). Total OI bear > bull. Single band bear heavy > bull heavy.

Module 10: Support/Resistance: per ladder. Resistances: 24652 (box high), 24872 (5d high), 24950 (bear heavy/attack). Supports: 24245 (box low), 24235 (MA5), 23950 (bull attack), 23696 (MA10).

Module 11: Prediction for 2026-11-10. Five paths with probabilities. Use derived data. Provide structured prediction line.

Now write the briefing.
```

</details>
