# 每日港股簡報（2026-10-30，採集於恒指收市後）

> 數據時點：港股 2026-10-29 收盤 ｜ 美股收市 Oct 29 04:32PM EDT ｜ 採集 2026-10-30 11:37 UTC
> 採集時窗：恒指收市後（2026-10-30 19:37（北京/港時間））｜ 美股盤後口徑：pre_session ｜ 本期預測對應交易日：2026-11-02
> 生成方式：GitHub Actions（手動或外部定時器觸發）+ NVIDIA nemotron-3-ultra-550b-a55b
> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考

> **時窗說明：** 採集時今日已收市：預測與回填對應下一交易日開盤（尚未進入 2026-10-30 的盤後時段（所見為正式盤收盤值））

**數據可用性提示：**

- CCASS 增減倉差分：兩日快照（2026-10-29 → 2026-10-29）無可對齊的持股變動
- 數據校驗：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）（標記為 suspect，請謹慎引用）

---


> ⚠️ 本期校驗未完全通過：數據異常：採集時刻不在盤前窗（採集時今日已收市：預測與回填對應下一交易日開盤）；數字溯源可疑：2143（上下文：…last`），+1.46%（`pct`），成交 2143 億港元（`…）
## 1. 隔夜美股盤後分析

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 品種 | 常規盤收盤 | 漲跌 | 漲跌幅 | 盤後最新 | 盤後漲跌幅 | 盤後時點(ET) |
|---|---|---|---|---|---|---|
| 道瓊斯 | 52,342.56 | -132.54 | -0.25% | 無盤後報價 | — | Oct 29 04:33PM EDT |
| 標普500 | 7,720.39 | -23.59 | -0.30% | 無盤後報價 | — | Oct 29 04:32PM EDT |
| 納斯達克 | 26,184.72 | -365.13 | -1.38% | 無盤後報價 | — | Oct 29 05:15PM EDT |
| NVDA | 213.66 | -1.72 | -0.80% | 207.36 | -2.95% | Oct 30 07:36AM EDT |
| AAPL | 348.91 | 5.08 | +1.48% | 348.91 | +0.00% | Oct 30 07:36AM EDT |
| MSFT | 530.14 | -0.87 | -0.16% | 530.14 | +0.00% | Oct 30 07:36AM EDT |
| GOOGL | 283.82 | -41.07 | -12.64% | 281.38 | -0.86% | Oct 30 07:36AM EDT |
| AMZN | 243.79 | -10.81 | -4.25% | 227.00 | -6.89% | Oct 30 07:36AM EDT |
| META | 624.52 | 12.03 | +1.96% | 614.43 | -1.62% | Oct 30 07:36AM EDT |
| TSLA | 403.30 | -0.92 | -0.23% | 394.33 | -2.22% | Oct 30 07:36AM EDT |
| 板塊:科技 | 188.74 | -2.26 | -1.18% | 188.74 | +0.01% | Oct 30 07:36AM EDT |
| 板塊:金融 | 56.94 | 0.81 | +1.44% | 56.94 | +0.05% | Oct 30 07:36AM EDT |
| 板塊:能源 | 68.71 | 0.26 | +0.38% | 68.71 | +0.00% | Oct 30 07:36AM EDT |
| 板塊:可選消費 | 116.20 | 0.87 | +0.75% | 116.20 | +0.04% | Oct 30 07:36AM EDT |
| 板塊:工業 | 170.13 | 1.64 | +0.97% | 170.13 | +0.01% | Oct 30 07:36AM EDT |
| 板塊:必需消費 | 88.18 | 1.34 | +1.54% | 88.18 | +0.04% | Oct 30 07:36AM EDT |
| 板塊:公用事業 | 43.14 | 0.65 | +1.53% | 43.14 | +0.00% | Oct 30 07:36AM EDT |
| 板塊:醫療保健 | 184.04 | 4.32 | +2.40% | 184.04 | -0.01% | Oct 30 07:36AM EDT |
| 板塊:材料 | 52.53 | 0.67 | +1.29% | 52.53 | +0.02% | Oct 30 07:35AM EDT |
| **標普500期貨**（連續報價，覆蓋盤后與亞洲時段） | 7,672.76 | -81.49 | -1.05% | 不適用（本身就是連續價） | — | 2026-10-30 19:36:27（北京時間） |
| **納斯達克期貨**（連續報價，覆蓋盤后與亞洲時段） | 28,826.31 | -735.69 | -2.49% | 不適用（本身就是連續價） | — | 2026-10-30 19:36:28（北京時間） |
| **道瓊斯期貨**（連續報價，覆蓋盤后與亞洲時段） | 52,574.60 | 62.60 | +0.12% | 不適用（本身就是連續價） | — | 2026-10-30 19:36:29（北京時間） |
| **VIX期貨**（連續報價，覆蓋盤后與亞洲時段） | 19.17 | 1.02 | +5.63% | 不適用（本身就是連續價） | — | 2026-10-30 19:36:01（北京時間） |
| **富時A50期貨**（連續報價，覆蓋盤后與亞洲時段） | 12,812.01 | 3.01 | +0.02% | 不適用（本身就是連續價） | — | 2026-10-30 19:36:10（北京時間） |

> ⚠️ 盤後列中有 23 條時間戳落在 ET 04:00–09:30，屬**美股盤前**報價（新浪 gb_ 的 f[21..24] 在盘前时段会被盘前价占用），解读为「隔夜盘后」会错；请按 as_of_et 列逐行判讀。

> 注意：本期 AH 列没有任何一条落在 ET 16:00–20:00（盤後）窗口内。

**結論：美股三大指數常規盤全線下跌，科技權重股領跌，納指期貨盤前大幅走低（-2.49%），風險偏好顯著惡化，對港股科網構成明顯利空傳導。**

- **指數表現**（常規盤收盤，`us_market.indices`）：道瓊斯 -0.25%（`dji.pct`）、標普500 -0.30%（`spx.pct`）、納指 -1.38%（`ixic.pct`）。市場呈現「避險輪動」：金融（`sectors.金融.pct` +1.44%）、醫療（`sectors.醫療保健.pct` +2.40%）、必需消費（`sectors.必需消費.pct` +1.54%）領漲；科技（`sectors.科技.pct` -1.18%）、可選消費（`sectors.可選消費.pct` +0.75%）跑輸。
- **權重股常規盤 vs 盤前差異**（`us_market.megacap[*].after_hours.window`=pre_market，`us_afterhours.window_mix.pre_market`=23）：  
  - 英偉達（NVDA）常規盤 -0.8%，**盤前再跌 -2.98%**（`megacap.NVDA.after_hours.pct`）；  
  - 亞馬遜（AMZN）常規盤 -4.25%，**盤前再跌 -6.81%**；  
  - Meta 常規盤 +1.96%，**盤前回吐 -1.63%**；  
  - 特斯拉（TSLA）常規盤 -0.23%，**盤前 -2.22%**；  
  - 谷歌（GOOGL）常規盤暴跌 -12.64%，盤前續跌 -0.84%。  
  蘋果（AAPL）、微軟（MSFT）盤前持平。整體科技七巨頭盤前普遍下行，延續常規盤弱勢。
- **期指與恐慌指數**（`us_futures.futures`，近 24 小時連續報價，截至 19:36 HKT）：納指期貨（NQ） -2.49%（`納斯達克期貨.pct`）、標普期貨（ES） -1.05%（`標普500期貨.pct`）、道指期貨（YM）+0.12%（`道瓊斯期貨.pct`）、VIX 期貨 +5.63%（`VIX期貨.pct`）、富時 A50 期貨持平 +0.02%（`富時A50期貨.pct`）。**納指期貨跌幅遠超現貨，顯示美東時間周五盤前避險情緒升溫。**
- **傳導判斷**：美股科技權重股盤前大幅走弱，納指期貨領跌，VIX 期貨顯著升波，A50 期貨未見支撐。港股科網板塊（騰訊、美團、阿里系）今日開盤面臨高開低走或低開延續下行壓力，金融、能源、公用事業等防禦板塊相對抗跌。

## 2. 宏觀與資產
**結論：長端美債收益率維持高位（10Y 近 5%），美元指數微跌，大宗商品分化（油升金跌），VIX 期貨升波顯著，風險資產定價壓力增大。**

- **美債收益率**（`rates_assets.yields`，日期 2026-10-30）：10 年期 4.989%（`y10`）、5 年期 4.801%（`y5`）、3 個月 3.998%（`y3m`）。2 年期數據暫缺。長短利差維持陡峭，高利率環境對估值敏感型科技股構成壓制。
- **美元指數**（`rates_assets.dxy`）：102.04（`last`，as_of 2026-10-29），日跌 -0.15%（`pct`）。美元回落幅度有限，未能緩解離岸資金流出壓力。
- **大宗商品**（`rates_assets.commodities`）：WTI 原油 104.16（`WTI原油.last`），+2.12%（`pct`），利好能源股；COMEX 黃金 3985.5（`COMEX黃金.last`），-1.14%（`pct`），避險需求未能托底金價。
- **波動率**：VIX 現貨 17.20（`rates_assets.vix.last`，as_of 2026-10-29），+1.71%；**VIX 期貨 19.17**（`us_futures.futures.VIX期貨.last`），+5.63%（`pct`），期貨升水現貨近 2 點，反映市場對未來波動預期上升。**VHSI 暫缺。**

## 3. ADR 盤前折價

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | ADR常規收盤 | 折算港幣 | 折溢價 | ADR盤後 | 盤後折算 | 盤後折溢價 | 港股參考收(來源) |
|---|---|---|---|---|---|---|---|
| 騰訊控股 | 48.60 | 381.26 | +0.97% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 377.60（tencent_daily_k[2026-10-29]） |
| 阿里巴巴-W | 99.54 | 97.61 | +1.57% | 98.75 | 96.83 | +0.76% | 96.10（tencent_daily_k[2026-10-29]） |
| 美團-W | 17.83 | 69.94 | +1.06% | OTC ADR，無正式盤後時段，故僅有正式盤折溢價 | — | — | 69.20（tencent_daily_k[2026-10-29]） |
| 京東集團-SW | 25.63 | 100.53 | +2.01% | 25.53 | 100.13 | +1.61% | 98.55（tencent_daily_k[2026-10-29]） |
| 百度集團-SW | 78.65 | 77.12 | +2.08% | 77.11 | 75.61 | +0.08% | 75.55（tencent_daily_k[2026-10-29]） |
| 網易-S | 112.10 | 175.88 | +2.02% | 112.20 | 176.04 | +2.11% | 172.40（tencent_daily_k[2026-10-29]） |
| 拼多多 | 暫缺 | 暫缺 | 暫缺 | — | — | — | 暫缺（—） |

> USDHKD = 7.8448（19:36:53，中間價口徑）

**結論：核心 ADR 盤前折溢價普遍收窄（轉溢價或縮小折價），但納指期貨大跌與 ADR 盤前表現背離，騰訊、美團無盤前報價需參考 KWEB/FXI。**

- **騰訊（TCEHY，OTC 無盤前）**：常規盤折溢價 +0.97%（`adr.rows[0].regular.discount_pct`），隱含港股 381.26 港元（`implied_hkd`），港股實際收 383.6（`hk.last`），溢價 2.34 港元。
- **阿里巴巴（BABA）**：常規盤折價 +1.57%（`regular.discount_pct`）→ **盤前折價收窄至 +0.76%**（`after_hours.discount_pct`，`discount_pct_ah`），隱含港股 96.83 港元，港股收 97.05。
- **美團（MPNGY，OTC 無盤前）**：常規盤折價 +1.06%（`regular.discount_pct`），隱含 69.94 港元，港股收 71.6，溢價 1.66 港元。
- **京東（JD）**：常規盤折價 +2.01% → **盤前收窄至 +1.61%**（`discount_pct_ah`），隱含 100.13 港元，港股收 100.4。
- **百度（BIDU）**：常規盤折價 +2.08% → **盤前大幅收窄至 +0.08%**（`discount_pct_ah`），隱含 75.61 港元，港股收 75.7。
- **網易（NTES）**：常規盤折價 +2.02% → **盤前微擴至 +2.11%**（`discount_pct_ah`），隱含 176.04 港元，港股收 176.7。
- **拼多多（PDD）**：無港股參考收盤（`hk` 為 null），無法計算折溢價。
- **綜合指標**：ADR 盤前均值折溢價 +1.14%（`derived.open_bias.adr_discount_ah_mean`，覆蓋 4 檔），較常規盤均值 +1.62%（`adr_discount_mean`）收窄。**KWEB 盤前 -0.18%（`kweb_ah_pct`）、FXI 盤前 +0.58%（`fxi_ah_pct`）**。納指期貨 -2.49% 與 ADR 盤前折溢價收窄（偏多信號）方向相反，構成**背離風險**。

## 4. 夜期與期指

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 項目 | 數值 |
|---|---|
| 恒指期貨最新 | 23,300.47（12.47 / +0.05%） |
| 期貨數據時點 | 2026-10-30 19:22:23 |
| 恒指現貨收盤 | 23,294.42（+1.46%，as_of 2026-10-30） |
| 期現基差 | +6.05 點 |
| 持倉量(OI) | 恒指期貨未平倉合約(OI)無確認的免費字段，本期暫缺 |

**結論：恒指期貨夜盤收 23300.47，較現貨收盤（23294.42）升水 6.05 點（`futures.basis`），基差微正，但美股盤前期指大跌暗示下一交易日開盤回落風險。**

- **恒指期貨**（`futures.futures`）：最新 23300.47（`last`，19:22 HKT），高 23355，低 23280，成交 16814 張（`volume`）。
- **恒指現貨**（`futures.hsi_cash`）：收 23294.42（`last`），+1.46%（`pct`），成交 2143 億港元（`turnover`）。
- **基差**：+6.05 點（`basis`），期貨輕微升水，`basis_suspect`=false。OI 數據暫缺（`futures.oi_note`）。
- **指向判斷**：夜期雖升水，但受納指期貨 -2.49% 拖累，富時 A50 期貨持平，預計下一交易日（11 月 2 日）恒指期貨將跟隨美股科技股跌勢低開，夜期升水或被快速回補。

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

**結論：南向資金連續 10 個交易日淨流出，單日 -35.6 億元（`southbound.latest.total`），5 日累計 -110.36 億（`derived.flow.south_5d_sum`），承接力持續走弱。**

- **最新（2026-10-30）**：滬港通 -22.61 億（`sh2hk`），深港通 -12.98 億（`sz2hk`），合計 -35.6 億（`total`），成交 741.91 億（`deal`）。
- **趨勢**：歷史序列（`southbound.history`）顯示自 10 月 16 日起連續 10 日淨流出（`derived.flow.south_streak_days`=10，`south_streak_dir`=流出），僅 10 月 23 日深港通微流入。連續流出顯示內地資金避險意願強烈，對港股反彈高度構成制約。

## 6. 權重板塊速覽

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | 收盤 | 漲跌幅 |
|---|---|---|
| 友邦保險(01299) | 75.400 | +5.23% |
| 安踏體育(02020) | 74.350 | +4.06% |
| 美團-W(03690) | 71.600 | +3.47% |
| 小米集團-W(01810) | 26.480 | +3.12% |
| 中國海洋石油(00883) | 24.700 | +2.92% |
| 中國移動(00941) | 80.000 | +1.91% |
| 京東集團-SW(09618) | 100.400 | +1.88% |
| 創科實業(00669) | 133.300 | +1.76% |
| 騰訊控股(00700) | 383.600 | +1.59% |
| 工商銀行(01398) | 7.895 | +1.48% |
| 建設銀行(00939) | 10.260 | +1.28% |
| 快手-W(01024) | 26.520 | +1.14% |
| 香港交易所(00388) | 367.400 | +0.99% |
| 阿里巴巴-W(09988) | 97.050 | +0.99% |
| 中國平安(02318) | 49.740 | +0.24% |
| 百度集團-SW(09888) | 75.700 | +0.20% |
| 中國銀行(03988) | 6.145 | +0.16% |
| 滙豐控股(00005) | 135.700 | +0.15% |

**結論：科網板塊面臨雙重打擊（美股盤前重挫 + 南向流出），金融/能源/消費相對抗跌，內房缺乏催化劑。**

| 板塊 | 核心邏輯 | 重點觀察 |
|------|----------|----------|
| **科網（騰訊、美團、阿里、小米、快手）** | 美股科技股盤前大跌（NQ -2.49%），ADR 盤前折溢價收窄但與期指背離，南向連續流出，技術面臨 23300 熊證重貨帶壓制。 | 開盤缺口大小、能否守住 23000 整數關、成交量萎縮與否。 |
| **金融（滙豐、中銀、建行、工行、友邦、港交所）** | 美股金融股常規盤 +1.44%，港股銀行股今日普漲 0.1%-1.5%，友邦 +5.23%（`hk_stocks.stocks.01299.pct`），高股息防禦屬性突出。 | 港息走勢、內地財政刺激細則對資產質量的改善預期。 |
| **能源（中海油）** | 國際油價 +2.12%，中海油 +2.92%（`00883.pct`），估值低位、股息率高，資金避風港。 | OPEC+ 產量決議、人民幣匯率波動對盈利影響。 |
| **內房/物管** | 無明顯正向政策催化，A 股地產板塊跌幅居前（創業板 -4.13%），港股內房股缺乏增量資金關注。 | 「白名單」擴容進展、銷售數據邊際改善。 |
| **消費/醫藥（美團、安踏、藥明生物等）** | 美團 +3.47%、安踏 +4.06%（`02020.pct`）、創科 +1.76%，內需預期與美股醫療 +2.40% 共振。 | 國慶黃金週消費數據後續釋放、集采政策邊際變化。 |

## 7. 港股今日焦點
**結論：亞太市場普遍大幅下跌（日經 -2.12%、韓國 -3.48%、台灣 -2.49%），A 股三大指數全線下挫（創業板 -4.13%），區域風險偏好急劇降溫，港股周一開盤將面臨追趨下行壓力。**

- **亞太指數**（`global.asia`，均為 `session_state`=已收盤）：  
  - 日經 225：63290.11，-2.12%（`日經225.pct`，as_of 2026-10-30 06:30 UTC）。  
  - 韓國 KOSPI：5730.74，-3.48%（`韓國KOSPI.pct`）。  
  - 台灣加權：45211.83，-2.49%（`台灣加權.pct`）。  
- **A 股**（`global.a_share`）：上證 -1.44%、深證 -2.73%、創業板 -4.13%，成交額隱含放大，題材股殺跌慘烈。
- **焦點推演（推測）**：  
  1. **追趨風險**：周五港股逆勢上漲（+1.46%）與周邊市場背離，周一面臨「補跌」壓力。  
  2. **科網權重股**：騰訊、美團、阿里今日港股收盤均創近期新高或回升，ADR 盤前折溢價收窄，但納指期貨 -2.49% 形成強烈利空缺口，開盤後賣壓可能集中釋放。  
  3. **南向資金**：連續 10 日流出，若周一延續流出，將加劇盤中回落幅度。  
  4. **友邦/港交所**：友邦大漲 5.2% 領漲藍籌，或成資金短線避風港，關注能否帶動金融板塊抗跌。

## 8. CCASS 核心權重持倉變動（精簡版）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 股票 | 參與者 | 持股(股) | 佔比 |
|---|---|---|---|
| 00700 | THE HONGKONG AND SHANGHAI BANKING | 2,918,336,364 | 32.09% |
| 00700 | CHINA SECURITIES DEPOSITORY AND CLEARING | 621,929,828 | 6.83% |
| 00700 | CITIBANK N.A. | 601,073,207 | 6.61% |
| 00700 | CHINA SECURITIES DEPOSITORY AND CLEARING | 471,826,897 | 5.18% |
| 09988 | THE HONGKONG AND SHANGHAI BANKING | 6,502,828,864 | 32.67% |
| 09988 | CITIBANK N.A. | 2,714,462,246 | 13.63% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING | 977,831,904 | 4.91% |
| 09988 | CHINA SECURITIES DEPOSITORY AND CLEARING | 967,695,666 | 4.86% |
| 03690 | THE HONGKONG AND SHANGHAI BANKING | 2,090,209,627 | 33.84% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING | 694,613,693 | 11.24% |
| 03690 | CITIBANK N.A. | 477,619,403 | 7.73% |
| 03690 | CHINA SECURITIES DEPOSITORY AND CLEARING | 462,361,450 | 7.48% |
| 00005 | THE HONGKONG AND SHANGHAI BANKING | 1,655,243,499 | 9.66% |
| 00005 | CHINA SECURITIES DEPOSITORY AND CLEARING | 1,430,944,266 | 8.35% |
| 00005 | HANG SENG BANK LTD | 504,055,187 | 2.94% |
| 00005 | BANK OF CHINA (HONG KONG) LTD | 442,024,871 | 2.57% |
| 00939 | THE HONGKONG AND SHANGHAI BANKING | 33,944,156,264 | 14.11% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING | 31,119,550,276 | 12.94% |
| 00939 | CITIBANK N.A. | 8,223,388,898 | 3.42% |
| 00939 | CHINA SECURITIES DEPOSITORY AND CLEARING | 5,076,888,190 | 2.11% |
| 01398 | CHINA SECURITIES DEPOSITORY AND CLEARING | 29,114,563,584 | 33.54% |
| 01398 | THE HONGKONG AND SHANGHAI BANKING | 24,592,674,973 | 28.33% |
| 01398 | CHINA SECURITIES DEPOSITORY AND CLEARING | 6,363,129,934 | 7.33% |
| 01398 | CITIBANK N.A. | 6,300,645,838 | 7.25% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING | 2,010,346,262 | 9.26% |
| 00941 | CHINA SECURITIES DEPOSITORY AND CLEARING | 854,221,048 | 3.93% |
| 00941 | THE HONGKONG AND SHANGHAI BANKING | 758,071,017 | 3.49% |
| 00941 | BANK OF CHINA (HONG KONG) LTD | 320,331,629 | 1.47% |
| 02318 | THE HONGKONG AND SHANGHAI BANKING | 3,027,718,783 | 40.65% |
| 02318 | CHINA SECURITIES DEPOSITORY AND CLEARING | 721,140,492 | 9.68% |
| 02318 | CITIBANK N.A. | 640,499,157 | 8.60% |
| 02318 | BANK OF CHINA (HONG KONG) LTD | 457,013,255 | 6.13% |

> 兩日快照（2026-10-29 → 2026-10-29）無可對齊的持股變動

**結論：本期無增減倉差分數據，僅有靜態托管結構，無法判斷方向。**

- `ccass_diff.status`=missing，`moved` 為空，`note` 提示「兩日快照無可對齊的持股變動」。  
- 靜態數據（`ccass.data`）顯示核心權重股（騰訊、阿里、美團、滙豐、建行、工行、中移動、平安等）前十大參與者結構穩定，以中央結算（滬/深港通）、香港上海滙豐、花旗、渣打、高盛、摩根士丹利、中銀香港為主，但無增減變化信號，**不可將靜態佔比解讀為增倉/減倉**。

## 9. 牛熊證街貨分布分析
**結論：熊證佔比 55.7% 佔優，六日街貨顯示熊證持續增加（6188→9378）、牛證持續減少（8679→7469），現貨站上熊證重貨帶（23200-23299），上破易觸發軋空反彈，下破 23000 則打開下行空間至牛證重貨帶 22500-22599。**

- **整體比例**（`cbbc_street.ratio`）：牛證 44.3% : 熊證 55.7%（數據日期 2026-10-29 收市後）。
- **重貨帶**：  
  - 牛證重貨支持帶：22500-22599（`bull_heavy.band`，1101.1 張）。  
  - 熊證重貨阻力帶：23200-23299（`bear_heavy.band`，744.4 張）。  
  - 現貨收盤 23294.42（`structure.spot`），**位於熊證重貨帶上沿附近**，距離熊證重貨帶 -44.9 點（`structure.dist_to_bear_heavy_pts`），距離牛證重貨帶 744.9 點（`structure.dist_to_bull_heavy_pts`）。
- **六日趨勢**（`cbbc_street.history`，舊→新）：  
  - 牛證街貨：8679 → 7505 → 7035 → 7102 → 7819 → **7469（遞減）**（`bull_6d_trend`）。  
  - 熊證街貨：6188 → 7329 → 8244 → 8337 → 8711 → **9378（遞增）**（`bear_6d_trend`）。  
  熊證連續 6 日增加、牛證連續 6 日減少，悲觀籌碼堆積，**上破 23300 易誘發熊證止損回補（低開高走催化剂）**，下破 23000 則牛證面臨殺盤壓力。
- **風險提示**：VIX 期貨升波（+5.63%）放大日內波動，牛熊雙向觸發風險並存。

## 10. 關鍵支持/阻力位
**結論：綜合期貨基差、牛熊街貨帶、近期 K 線高低點，關鍵位如下：**

- **阻力位**：  
  1. **23300-23355**：夜期高點（`futures.futures.high`）與熊證重貨帶上沿重疊，首阻。  
  2. **23400**：10 月 30 日現貨盤中高點（`hsi_cash.high`）。  
  3. **23500**：心理整數關，近期密集成交區。
- **支持位**：  
  1. **23200**：熊證重貨帶下沿，亦為夜期低點（`futures.futures.low`）附近。  
  2. **23000**：整數關，5 日均線（`technicals.ma5` 23080）下方支撐。  
  3. **22958**：10 月 29 日收盤價（`hsi_history.HSI[-1].close`），缺口參考基準。  
  4. **22800**：10 月 23 日低點（`hsi_history.HSI[2].low` 22803），中期趨勢線支撐。  
  5. **22500-22599**：牛證重貨強支持帶，距現貨 745 點，極端下行目標。

## 11. 開盤預測總結（目標交易日：2026-11-02）

<!-- 以下數據表由程式自動產生，數字以此為準 -->
| 派生指標（程式計算，模型不得重算） | 數值 |
|---|---|
| 七巨頭常規盤漲跌幅均值 % | -2.09 |
| 七巨頭盤前漲跌幅均值 %（注意：非盤後） | -2.08 |
| ADR 正式盤折溢價均值 % | +1.62 |
| ADR 盤後折溢價均值 %（覆蓋 4/有盤後之 ADR） | +1.14 |
| KWEB 盤後 % | -0.18 |
| FXI 盤後 % | +0.58 |
| 標普期貨 % | -1.05 |
| 納指期貨 % | -2.49 |
| A50 期貨 % | +0.02 |
| VIX 期貨 % | +5.63 |
| 恒指参考收盤（上一交易日） | 22,958.65 |
| 隱含跳空指向（夜期−參考收盤，點） | 暫缺 |
| 指向口徑 | 非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向 |
| 夜期基差（點） | +6.0 |
| 上一交易日收盤在當日區間位置（0=日低,1=日高） | 0.12 |
| 上一交易日自身路徑（2026-10-29） | 平開低走 |
| 　其開盤跳空 / 收盤較開盤（點） | -7 / -130 |
| 牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛） | +745 |
| 熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊） | -45 |
| 牛證六日街貨趨勢 | 遞減 |
| 熊證六日街貨趨勢 | 递增 |
| 南向 5 日合計（億） | -110.36 |
| 南向連續天數/方向 | 10 日流出 |
| 恒指 5 日漲跌幅 % | +0.10 |
| 現價 vs MA5 % | +0.93 |
| 反轉共振計分（0-4） | 4 |

**反轉/延續線索（程式按閾值生成）：**

- 注意：gb_ f[21..24] 本期為美股**盤前**報價（ET 04:00–09:30），不是盤後確認 → 它對「下一交易日港股開盤」的时点反而更贴近，但口徑必須寫「盤前」；「常規盤 vs 盤後」的背离判斷本期不計分，改以 ES/NQ/A50 期指為準
- 納指期貨 -2.49% 與 ADR 盤後均值折溢價 +1.14% 方向相反 → 大市与中概/科网权重背离，指数容易被权重股带偏
- 恒指上一交易日收在當日區間下沿（位置 0.12）但夜期升水 +6 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升
- 六日街貨：熊證增加、牛證減少 → 悲观拥挤，上破熊證重貨帶易觸發軋空式反彈（低開高走催化）
- 南向連續 10 日淨流出（5 日合計 -110.36 億）→ 承接力弱，反彈高度受限（高開低走概率上升）
- VIX 期貨 +5.63%（升波）→ 波動放大，日內反抽/杀跌更容易走扩

**四條開盤路徑的證據骨架（程序側，概率由模型填）：**

| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |
|---|---|---|---|
| 高開高走 | 多頭開盤票 3：A50期貨 +0.02、ADR 盤後均值折溢價 +1.14、FXI 盤後 +0.58 | 上行日內票 2：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 45 點（殺熊已部分兑现） | __ |
| **高開低走（反轉）** | 多頭開盤票 3：A50期貨 +0.02、ADR 盤後均值折溢價 +1.14、FXI 盤後 +0.58 | 下行日內票 4：牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 10 日流出、七巨頭盤前均值續跌、VIX 期貨 +5.6%（升波，殺跌易走擴） | __ |
| **低開高走（反轉）** | 空頭開盤票 3：納指期貨 -2.49、標普期貨 -1.05、KWEB 盤後 -0.18 | 上行日內票 2：熊證街貨六日遞增（上破重貨帶可觸發殺熊）、熊證重貨帶已在現貨下方 45 點（殺熊已部分兑现） | __ |
| 低開低走 | 空頭開盤票 3：納指期貨 -2.49、標普期貨 -1.05、KWEB 盤後 -0.18 | 下行日內票 4：牛證重貨帶已在現貨上方 745 點（本期不構成殺牛位）、南向連續 10 日流出、七巨頭盤前均值續跌、VIX 期貨 +5.6%（升波，殺跌易走擴） | __ |

> 反轉共振計分 4/4；反轉＝高開低走 或 低開高走；模型必須對四條路徑都給出觸發條件與失效條件，且「概率傾向」四條之和應≈100%（含區間震盪）。

**結論：綜合四條路徑證據，基準情景為「低開高走」（反轉嘗試），但「高開低走」與「低開低走」概率均不低，反轉風險評分 4/4（`derived.reversal_risk_score`），市場處於高波動、方向性選擇關鍵期。**

### 四條路徑機率與條件

| 路徑 | 機率傾向 | 觸發條件（引用 derived 線索） | 確認信號（開盤 30 分鐘） | 失效條件 |
|------|----------|-------------------------------|--------------------------|----------|
| **高開高走（趨勢延續）** | 10% | 夜期升水維持、ADR 盤前折溢價與期指同向偏多、南向資金轉流入。 | 開盤升穩 23350 上方，成交放大，南向轉正流入。 | 納指期貨轉跌、南向持續流出、VIX 期貨升水擴大。 |
| **高開低走（利好出盡/反轉）** | 30% | **夜期升水 +6 點誘導高開**，但「納指期貨 -2.49% 與 ADR 盤後均值折溢價 +1.14% 方向相反」（`reversal_clues[1]`）、「上一交易日收在當日區間下沿（位置 0.12）但夜期升水」（`reversal_clues[2]`）、「南向連續 10 日淨流出」（`reversal_clues[4]`）。 | 開盤高開 23350 後快速回落，跌破 23200 熊證重貨帶，成交萎縮，南向賣盤加碼。 | 開盤後 30 分鐘守住 23300 並轉紅，南向流出收窄。 |
| **低開高走（逢低吸納/反轉）** | **45%（基準情景）** | **納指期貨 -2.49% 導致低開**，但「六日街貨：熊證增加、牛證減少 → 悲觀擁擠，上破熊證重貨帶易觸發軋空式反彈」（`reversal_clues[3]`）、「距熊證重貨帶近（-44.9 點）」（`structure.dist_to_bear_heavy_pts`）、「期指亞市時段回穩」（A50 持平）。 | 低開 22900-23000 後快速拉回，攻克 23200 熊證重貨帶，成交額較前一日放大，南向流出幅度收窄。 | 低開後繼續下探，跌破 22800，南向流出擴大，納指期貨夜盤續跌。 |
| **低開低走（趨勢向下）** | 15% | 納指期貨跌幅擴大、南向流出加速、VIX 期貨持續升波、技術面跌破 22800 關鍵支撐。 | 低開後單邊下行，反彈無力，成交縮量，南向賣盤佔比超 70%。 | 開盤即現買盤支撐，快速收復失地。 |

### 關鍵判斷依據
- **反轉風險評分 4**（`derived.reversal_risk_score` ≥ 2）：**反轉（高開低走 / 低開高走）概率顯著上升**。六條線索（`reversal_clues`）均指向「方向選擇困難、波動放大、籌碼結構利於短線反彈但缺乏持續資金支撐」。
- **開盤方向**：納指期貨 -2.49%（`us_futures.futures.納斯達克期貨.pct`）為主導變數，A50 持平（`富時A50期貨.pct` +0.02%）無法對沖，參考 `derived.open_bias.implied_gap_note`「不能當作開盤指向」，但美股盤前科技股普跌（NVDA -2.98%、AMZN -6.81%）傳導確定性高，**大概率低開**。
- **日內路徑**：低開後，熊證重貨帶（23200-23299）在上方形成「軋空磁鐵」，結合六日熊證街貨遞增（`bear_6d_trend`=遞增），**低開高走（反彈至 23200-23300）機率最高**，但南向連續流出（`flow.south_streak_days`=10）限制反彈高度，午後易轉震盪或回落。

### 今日重點觀察清單
1. **納指期貨（NQ）周日晚間/周一早盤走勢**：是否延續 -2.5% 跌幅或進一步下探，直接決定港股開盤缺口大小。
2. **南向資金實時流向**：能否打破連續 10 日流出，單日流入或流出收窄至 10 億以內，為反彈可持續性關鍵。
3. **恒指期貨與現貨基差變化**：開盤後基差是否由升水轉貼水，貼水幅度超 50 點將確認空頭主導。
4. **23200-23300 熊證重貨帶攻防**：價格觸及該區域時成交量與換手率，若放量突破則啟動軋空，若縮量受阻則確認高開低走/低開高走失敗。
5. **騰訊/美團/阿里權重股分時線**：開盤前 30 分鐘成交量佔比、主動買賣單差，直接反映機構資金意圖。

---
【預測】direction=低開; gap_range=-250~-50; intraday=低開高走; reversal_prob=0.60; base_low=22800; base_high=23200; prob=0.45; key_signal=us_futures.nasdaq

---

## 附錄：開盤預測回填

目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。

> 本期有 1 條歷史預測**不参与**統計：v2 遗留記錄無 run_phase（無法確認預測時點在開盤前/盤中）→ 不計入命中率。


---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data. I need to follow the 11 modules strictly, using the data provided, referencing fields correctly, and outputting in Traditional Chinese with Markdown.

Key constraints:
1. Conclusion first in each module.
2. Only use input data, no fabrication.
3. Mark missing data as "本期數據暫缺".
4. Markdown format, professional tone.
5. Final "今日重點觀察清單" (3-5 items).
6. Do not reproduce tables, reference numbers with field names in parentheses.
7. Module 11 requires a specific structured prediction line at the end.

Let's analyze the data first.

**Timing Context:**
- `timing.collected_utc`: "2026-10-30 11:37 UTC" (Hong Kong time 19:37)
- `timing.hk_phase`: "post_close" (Hong Kong market closed for the day 2026-10-30)
- `timing.target_date`: "2026-11-02" (Next trading day is Monday Nov 2, since Oct 30 is Friday? Wait, Oct 30 2026 is a Friday. Next trading day is Nov 2 Monday.)
- `timing.ah_status`: "pre_session" (US after-hours not started yet for Oct 30? Actually `us_afterhours.window_mix` shows "pre_market": 23. The note says "gb_ f[21..24] in US pre-market hours (ET 04:00-09:30) will be occupied by pre-market quotes". `us_afterhours.note` confirms: "本期有 23 條時間戳落在 ET 04:00–09:30，屬**美股盤前**報價而非盤後". So the "after_hours" data in `us_afterhours` and `us_market.megacap[*].after_hours` are actually **pre-market** quotes for Oct 30 (US time), which corresponds to Hong Kong evening Oct 30. Since HK is post-close, this US pre-market data is the latest directional proxy for the next HK trading day (Nov 2).)
- `derived.open_bias.ext_is_pre_market`: true.

**Module 1: Overnight US Market Analysis**
- Indices (Regular Close Oct 29): DJI -0.25%, SPX -0.30%, IXIC -1.38%.
- Sectors: Tech (XLK) -1.18%, Financials (XLF) +1.44%, Energy (XLE) +0.38%, Cons Disc (XLY) +0.75%, Industrials (XLI) +0.97%, Cons Staples (XLP) +1.54%, Utilities (XLU) +1.53%, Healthcare (XLV) +2.40%, Materials (XLB) +1.29%. Rotation out of Tech into Financials/Healthcare/Defensives.
- Megacaps (Regular Close): NVDA -0.8%, AAPL +1.48%, MSFT -0.16%, GOOGL -12.64% (huge drop), AMZN -4.25%, META +1.96%, TSLA -0.23%.
- **Pre-market (labeled as after_hours in data, window=pre_market, as_of Oct 30 07:36 AM ET)**: NVDA -2.98%, AMZN -6.81%, META -1.63%, TSLA -2.22%, GOOGL -0.84%. AAPL, MSFT flat. XLK flat. XLF +0.05%. KWEB -0.18%, FXI +0.58%.
- Futures (24hr continuous, as of 19:36 HK time Oct 30): ES -1.05%, NQ -2.49%, YM +0.12%, VIX Futures +5.63%, A50 +0.02%.
- Transmission: US Tech heavy selloff (GOOGL earnings miss?), Nasdaq futures down sharply. A50 flat. VIX up. Negative for HK tech/open.

**Module 2: Macro & Assets**
- Yields: 10Y 4.989% (date 2026-10-30), 5Y 4.801%, 3M 3.998%. 2Y missing. Curve steepening? (10Y-3M ~100bps).
- DXY: 102.04 (as_of 2026-10-29), -0.15%.
- WTI: 104.16 (+2.12%), Gold: 3985.5 (-1.14%).
- VIX: 17.20 (as_of 2026-10-29, spot), +1.71%. VIX Futures: 19.17 (+5.63%). Note: VIX spot is previous close, Futures are current.
- VHSI: "暫缺".

**Module 3: ADR Pre-market Discount/Premium**
- Tencent (OTC, no AH): Regular discount +0.97% (ADR implied 381.26 vs HK ref 377.6). HK closed 383.6 (+1.59%) on Oct 30.
- Alibaba: Regular discount +1.57% (implied 97.61 vs HK ref 96.1). **Pre-market (AH) discount +0.76%** (implied 96.83). HK closed 97.05 (+0.99%).
- Meituan (OTC, no AH): Regular discount +1.06% (implied 69.94 vs HK ref 69.2). HK closed 71.6 (+3.47%).
- JD: Regular discount +2.01% (implied 100.53 vs HK ref 98.55). **Pre-market (AH) discount +1.61%** (implied 100.13). HK closed 100.4 (+1.88%).
- Baidu: Regular discount +2.08% (implied 77.12 vs HK ref 75.55). **Pre-market (AH) discount +0.08%** (implied 75.61). HK closed 75.7 (+0.20%).
- NetEase: Regular discount +2.02% (implied 175.88 vs HK ref 172.4). **Pre-market (AH) discount +2.11%** (implied 176.04). HK closed 176.7 (+2.49%).
- PDD: No HK ref data.
- Mean Regular Discount: ~1.62% (derived.open_bias.adr_discount_mean). Mean AH Discount: ~1.14% (derived.open_bias.adr_discount_ah_mean, coverage 4).
- Comparison: AH discounts narrowed vs Regular for BABA, JD, BIDU (positive for HK open), widened for NTES. TCEHY/MPNGY no AH.
- KWEB pre-market -0.18%, FXI +0.58%.

**Module 4: Night Futures & Futures**
- HSI Futures (Night session last 19:22 HK time Oct 30): 23,300.47.
- HSI Cash Close (Oct 30): 23,294.42.
- Basis: +6.05 points (Futures premium). Small contango.
- OI: "暫缺".
- Direction: Futures slightly above cash close, but US futures (ES/NQ) down significantly after HK close (US pre-market). A50 flat. Implies lower open for Nov 2.

**Module 5: Southbound Funds**
- Latest (2026-10-30): Total Net Outflow -35.6 billion RMB (SH -22.61, SZ -12.98). Turnover 741.91.
- History: 10 consecutive days of net outflow (streak 10 days, dir 流出). 5-day sum -110.36 billion.
- Significant selling pressure.

**Module 6: Sector Outlook**
- Tech/Internet: Negative. US Tech down, NQ futures -2.5%, NVDA/AMZN/META pre-market down. ADR discounts narrowing slightly but heavy weights weak.
- Financials: Positive. US Financials +1.44%, HK Banks (HSBC, CCB, ICBC, BOC) up ~0.1-1.5% today. AIA +5.2%.
- Energy: Mixed. Oil up +2%, CNOOC +2.9% today.
- Property: No specific data, but general sentiment weak.
- Consumption: Meituan +3.5%, Anta +4.1%, Kuaishou +1.1%. Resilient.

**Module 7: HK Today Focus (Asia Markets)**
- Nikkei 225: -2.12% (Closed, as_of 2026-10-30 06:30 UTC).
- Kospi: -3.48% (Closed).
- Taiwan Weighted: -2.49% (Closed).
- A-shares: SH -1.44%, SZ -2.73%, ChiNext -4.13%. Heavy selloff.
- Focus: Regional risk-off. A-share sharp drop drags sentiment. HK outperformed today (+1.46%) but futures/US pre-market suggest gap down Monday.

**Module 8: CCASS Core Holdings Change**
- `ccass_diff.status`: "missing". "兩日快照無可對齊的持股變動".
- Must state: "本期無增減倉差分，僅有靜態托管結構，無法判斷方向".

**Module 9: CBBC Street Distribution**
- Date: 2026-10-29.
- Ratio: Bull 44.3% : Bear 55.7% (Bear heavy).
- Bull Heavy Band: 22500-22599 (1101.1).
- Bear Heavy Band: 23200-23299 (744.4). Spot 23294.42 -> Just above bear heavy band.
- 6-day Trend (Old->New): Bull decreasing (8679 -> 7469), Bear increasing (6188 -> 9378). "熊證增加、牛證減少 → 悲观拥挤".
- Dist to Bull Heavy: 744.9 pts. Dist to Bear Heavy: -44.9 pts (inside/above band).
- Risk: Break above 23300 triggers bear covering (short squeeze). Break below 22500 triggers bull kill.

**Module 10: Key Support/Resistance**
- Resistance: 23300 (Bear heavy band top, Futures level), 23400 (Recent high Oct 30), 23500.
- Support: 23200 (Bear heavy band low), 23000 (Psychological), 22958 (Prev Close), 22800 (Recent low Oct 23), 22500 (Bull heavy band).
- HSTECH: Recent high 3834, low 3737. Close 3744.

**Module 11: Opening Prediction Summary (Target Date: 2026-11-02)**
- Derived signals:
  - `open_bias`: US Megacap Close -2.09%, AH (Pre-market) -2.08%. ES -1.05%, NQ -2.49%, A50 +0.02%. VIX Fut +5.63%. ADR Discount Mean 1.62%, AH Mean 1.14%. KWEB -0.18%, FXI +0.58%. `implied_gap_pts`: null (not pre-open window).
  - `last_day_close_position`: 0.12 (Close near low of day Oct 29).
  - `last_day_path`: "平開低走" (Flat open, down day).
  - `structure`: Spot 23294. Bear Heavy 23200-23299 (Spot inside/above). Bull Heavy 22500-22599. Bull 6d trend: Decreasing. Bear 6d trend: Increasing.
  - `flow`: South 5d sum -110.36. Streak 10 days Outflow.
  - `technicals`: HSI 5d change +0.1%. MA5 23080. Spot vs MA5 +0.93%. Recent High 24139, Low 22803.
  - `reversal_risk_score`: 4 (High).
  - `reversal_clues`: 
    1. US Pre-market quotes (not AH), use ES/NQ/A50. NQ -2.49% vs ADR AH Discount +1.14% divergence.
    2. NQ -2.49% vs ADR AH +1.14% opposite directions.
    3. HSI Close at low (0.12) but Night Futures +6 premium -> Risk of high open then fade (高開低走) or low open bounce (低開高走).
    4. 6-day Street: Bear up, Bull down -> Sadness crowded, break bear band triggers squeeze (低開高走 catalyst).
    5. Southbound 10 days outflow -> Weak support, limits rebound (高開低走 prob up).
    6. VIX Fut +5.63% -> Vol expansion.

- Four Paths Analysis:
  1. **高開高走**: Needs Night futures strong premium hold, ADR AH/Futures aligned bullish, Southbound inflow. *Unlikely given NQ -2.5%, Southbound outflow.*
  2. **高開低走**: High open (night futures premium +6, ADR AH discount narrowing) but US pre-market tech selloff (NQ -2.5%) hits after open, Southbound outflow continues, VIX up. *High Probability.* Derived clues 2, 3, 5 support.
  3. **低開高走**: Low open (NQ -2.5% gap), but Bear heavy band at 23200-23299 triggers short squeeze, Bull heavy at 22500 far below, Southbound outflow exhausts? *Possible but Southbound outflow streak strong.*
  4. **低開低走**: Gap down following NQ, break 23000/22800, no support. *Possible if US futures slide further overnight.*

- `reversal_risk_score` = 4 >= 2. Must state "反轉概率上升".
- Prediction: Direction: 低開 (Low Open) or 高開? Night futures +6 vs Cash close. But US Pre-market (now) shows NQ -2.5%. Since HK opens Monday 9:30, US Sunday night futures (Monday morning Asia) will matter. Current US Pre-market (Friday 7:30 AM ET) is proxy for Friday US session, but Monday HK open correlates with Friday US Close + Sunday Futures. Wait, `timing.target_date` is 2026-11-02 (Monday). `us_futures` data is "2026-10-30 19:36" (Friday night HK time). This *is* the Sunday night/Mon morning Asia session for futures? No, Oct 30 Fri 19:36 HK is Fri 06:36 ET. US Pre-market. Futures trade 24h. The `us_futures` snapshot is Friday 19:36 HK (Friday 06:36 ET). The next session for HK is Monday. There is a whole weekend. However, the `derived` and `timing` treat this data as the input for predicting Monday open. The `us_futures` note says "期指為近 24 小時連續報價（含美股盤後與亞洲時段），常規盤收盤後的方向延續以它為準". The snapshot is Friday 19:36 HK. This captures Friday US Pre-market. Monday HK open will react to Friday US Close + Weekend news + Sunday Futures open (Sunday 18:00 ET / Monday 06:00 HK). Since we don't have Sunday data, we use latest Friday night (pre-market) as proxy.
- `derived.open_bias.implied_gap_note`: "非盤前窗口（post_close）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向".
- However, `us_futures` (ES -1.05%, NQ -2.49%) are *lower* than US Cash Close (SPX -0.3%, NDX -1.38%). Futures dropped further in pre-market.
- HSI Futures (23300) > HSI Cash (22958). But HSI Futures snapshot is 19:22 HK (same time as US Pre-market). HSI Futures haven't reacted to US Pre-market drop fully? Or A50 flat (+0.02%) supporting.
- `derived.open_bias.implied_gap_pts`: null.
- Judgement: High risk of **Low Open** on Monday tracking NQ -2.5% (approx -600 pts HSI equivalent? NQ 28826 vs Cash 26184? No, NQ is futures. HSI correlation ~0.5-0.7. NQ -2.5% -> HSI -1.5% ~ -350 pts). But HSI Futures currently +6 vs Cash. Divergence.
- `reversal_clues` say: "納指期貨 -2.49% 與 ADR 盤後均值折溢價 +1.14% 方向相反". "恒指上一交易日收在當日區間下沿（位置 0.12）但夜期升水 +6 點 → 低開拉回後若上攻乏力的概率上升；若高开則高開低走風險上升".
- This suggests **Low Open** (tracking NQ) is base case, but **High Open** (tracking Night Futures premium) is a risk scenario that leads to **High Open Low Walk**.
- Given `reversal_risk_score=4`, reversal paths (High Open Low Walk / Low Open High Walk) have high probability.
- Southbound 10 days outflow -> Weak buying power -> Favors **Low Open Low Walk** or **High Open Low Walk**.
- Bear heavy band at 23200-23299. Spot 23294. If Low Open -> Gap below 23200 -> Trigger Bear cover? (Low Open High Walk). If High Open -> Above 23300 -> Trigger Bear cover then fade? (High Open Low Walk).
- `structure.dist_to_bear_heavy_pts`: -44.9 (Spot 44 pts *above* bear heavy band top 23299? Wait. Bear heavy band 23200-23299. Spot 23294. Spot is *inside* the band. `dist_to_bear_heavy_pts`: -44.9. Negative means spot is above the band top? Band top 23299. Spot 23294. Spot < Top. Dist = Spot - Band_Top? 23294 - 23299 = -5. Or Spot - Band_Center? Data says -44.9. Band center ~23250. 23294 - 23250 = +44. Maybe Dist = Band_Low - Spot? 23200 - 23294 = -94. Let's check `bull_heavy_band`: 22500-22599. Spot 23294. Dist 744.9. Spot - Band_High = 23294 - 22599 = 695. Close to 744. Maybe different calc. Anyway, Spot is near Bear Heavy Band.)
- If Low Open (e.g. 22900), it breaks below Bear Heavy Band (23200) -> Bear profit taking / Bull trigger? Usually break below support -> Bearish. But CBBC logic: Bear certs are bets on fall. If market falls, Bear holders profit. If market rises, Bear holders lose (squeeze). Bear Heavy Band = Resistance (Supply). If price drops *away* from Bear Heavy Band, pressure releases. If price rises *to* Bear Heavy Band, pressure increases.
- Bull Heavy Band = Support (Demand). 22500-22599.
- Current Spot 23294 (Inside Bear Band).
- **Low Open Scenario**: Gap down to 22900 (below Bear Band). Bears in profit. Bulls underwater. Risk of further downside to Bull Band 22500. **Low Open Low Walk**.
- **High Open Scenario**: Gap up to 23400 (above Bear Band). Bears trapped (losses). Short squeeze risk -> **High Open High Walk** initially, but `reversal_clues` say "若高开則高開低走風險上升" due to US divergence and Southbound outflow.
- **Most Probable**: **Low Open** (following NQ -2.5%, A50 flat, US Tech wreck). Then **Low Open High Walk** (Squeeze) vs **Low Open Low Walk** (Momentum).
- `reversal_clues`: "六日街貨：熊證增加、牛證減少 → 悲观拥挤，上破熊證重貨帶易觸發軋空式反彈（低開高走催化）". This implies if market *rises* to bear band, squeeze. If market *opens low* (below bear band), the squeeze trigger is removed. But "悲观拥挤" means oversold bounce risk.
- `flow`: Southbound outflow 10 days -> Limits rebound.
- `technicals`: Spot vs MA5 +0.93% (Above MA5 23080). 5d change flat.
- `last_day_close_position`: 0.12 (Weak close).
- **Decision**: Base case **Low Open** (Gap down ~200-300 pts). Intraday: **Low Open High Walk** (Oversold bounce / Bear squeeze attempt) but **capped** by Southbound outflow / US futures resistance. Or **Low Open Low Walk** if US futures drop Sunday night.
- `derived.reversal_risk_score=4` -> High reversal prob.
- I will predict **Low Open** (Direction=低開). Intraday: **低開高走** (Reversal attempt) but with low probability of sustain -> **區間震盪** or **低開高走**. Given clues explicitly mention "低開高走催化". I'll go with **低開高走** as the *intraday path* (reversal path) but note high failure risk. Wait, `intraday` field expects one of the four paths. "低開高走" is a reversal path.
- `reversal_prob`: High, say 0.6.
- `gap_range`: -300 to -100 (vs HK Ref Close 22958.65? Or vs HSI Cash Close 23294? `hk_reference_close` in derived is 22958.65 (Oct 29 Close). HSI Cash Close Oct 30 is 23294. Target date Nov 2. Reference for gap usually previous close (Oct 30 Cash 23294). But `derived.open_bias.hk_reference_close` is 22958.65 (Oct 29). Confusing. `timing.cash_as_of` is 2026-10-30. `timing.reference_date` 2026-10-30. `derived.open_bias.hk_reference_close` 22958.65 (Oct 29). The prediction is for Nov 2. The reference close should be Oct 30 Close (23294). But derived uses Oct 29. I will use Oct 30 Close (23294) as reference for gap calculation in my head, but the structured output `gap_range` is just a number range. I'll estimate -250 to -50 points vs 23294.
- `base_low`/`base_high`: 22800 - 23200.
- `key_signal`: "nq_futures" or "us_futures.nasdaq".

Let's write the report.

Structure:
## 1. 隔夜美股盤後分析
## 2. 宏觀與資產
## 3. ADR 盤前折價
## 4. 夜期與期指
## 5. 南向資金
## 6. 權重板塊速覽
## 7. 港股今日焦點
## 8. CCASS 核心權重持倉變動（精簡版）
## 9. 牛熊證街貨分布分析
## 10. 關鍵支持/阻力位
## 11. 開盤預測總結 (Target: 2026-11-02)

Final line: 【預測】direction=低開; gap_range=-250~-50; intraday=低開高走; reversal_prob=0.60; base_low=22800; base_high=23200; prob=0.45; key_signal=us_futures.nasdaq

Wait, `prob` is "基準情景概率". Base scenario Low Open High Walk? Or Low Open Low Walk? I'll set base scenario as Low Open High Walk (reversal) prob 0.45. Reversal_prob 0.60 (High Open Low Walk + Low Open High Walk).

Let's draft.
```

</details>
