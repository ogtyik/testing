# 每日港股盤前簡報（2026-10-23）

> 數據時點：2026-10-22 收盤 / 隔夜美股及夜期
> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b

**數據可用性提示：**

- 南向資金當日數據：數據暫缺（東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺）

---

# � 港股盤前市場簡報｜2026-10-23

## 開盤總判斷
**核心判斷：低開震盪，科網承壓，金融或撐指數。** 隔夜納指重挫 2.6%（ixic.pct -2.6），科技七巨頭普跌，風險厭惡情緒升溫（VIX 飆升 14% 至 19.03，vix.pct 14.09）。ADR 端顯示核心權重對港股昨收普遍升水 1.5%-2.5%，但騰訊/美團 ADR 報價滯後（04:09 靜止），阿里/京東/百度/網易美股盤中已跌 1%-3.5%，升水恐已消失甚至轉折價。夜期收 22954（futures.futures.prev），較現貨收市 22934.68（hsi_cash.prev_close）升水約 20 點，但日盤開盤價 22925（futures.futures.open）已回落轉折價。綜合亞太股普跌（日經 -0.98%、台股 -1.43%，global.asia），預計恒指低開 100-200 點（22800-22900 區間），關注 22800 牛證重貨支持。

---

## 1. 隔夜美股盤後分析
**結論：科技領跌觸發避險輪動，納指創近期最大單日跌幅，對港股科網構成直接利空傳導。**

- **三大指數**：道指微漲 0.02%（dji.pct 0.02，52867.98），標普跌 1.21%（spx.pct -1.21，7663.43），**納指重挫 2.60%**（ixic.pct -2.6，26008.86），成交額放大至 7.8 萬億（ixic.volume 7832683576）。
- **板塊輪動極致**：科技（XLK）跌 3.29%（sectors.科技.pct -3.29），可選消費跌 0.45%，能源跌 0.87%；防禦板塊全線收漲——必需消費漲 3.31%（sectors.必需消費.pct 3.31），公用事業漲 2.07%，醫療漲 1.32%，金融漲 1.09%（sectors.金融.pct 1.09）。
- **權重股表現**：英偉達跌 4.4%（megacap.NVDA.pct -4.4），Meta 跌 6.98%（megacap.META.pct -6.98），亞馬遜跌 4.57%（megacap.AMZN.pct -4.57），微軟跌 2.23%（megacap.MSFT.pct -2.23），谷歌跌 3.15%（megacap.GOOGL.pct -3.15）；蘋果逆勢漲 1.23%（megacap.AAPL.pct 1.23）。
- **傳導判斷**：美股科技權重大幅調整，且 VIX 飆升顯示恐慌情緒釋放，港股科網（佔恒指權重超 40%）今日極大概率跟隨低開，資金或流向高股息金融、公用事業等防禦板塊。

---

## 2. 宏觀與資產
**結論：長端利率高企、VIX 驟升、黃金回落，風險偏好明顯降溫，美元指數企穩限制港匯波動。**

- **美債收益率**：10 年期 4.953%（rates_assets.yields.y10），5 年期 4.768%（rates_assets.yields.y5），3 個月 4.022%（rates_assets.yields.y3m）；**2 年期數據暫缺**（rates_assets.yields.note）。10Y-3M 利差約 93 基點，長端利率維持高位壓制成長股估值。
- **美元指數**：DXY 101.716（rates_assets.dxy.last），微漲 0.07%（rates_assets.dxy.pct 0.07），港匯 7.841（adr.usdhkd.last）貼近 7.85 強方兌換保證，資金流出壓力可控。
- **大宗商品**：WTI 原油 100.32（rates_assets.commodities.WTI原油.last），漲 0.85%；COMEX 黃金 4029.86（rates_assets.commodities.COMEX黃金.last），跌 0.75%，避險需求未能支撐金價，或因實質利率上行。
- **恐慌指數**：VIX 19.03（rates_assets.vix.last），單日暴漲 14.09%（rates_assets.vix.pct 14.09），前收 16.68（rates_assets.vix.prev_close），**VHSI 數據暫缺**，但 VIX 飆升明確指向短期風險厭惡升級。

---

## 3. ADR 盤前折價
**結論：核心權重 ADR 普遍對港股昨收呈升水 1.5%-2.5%，但美股盤中科技股大跌導致實時折價已大幅收窄甚至轉折，開盤指向偏負面。**

| 股票 | ADR 收盤/最新 | 港股昨收 | 折算港幣 | 折溢價 % | 關鍵備註 |
|------|---------------|----------|----------|----------|----------|
| 騰訊 (0700) | 49.53（adr.rows[0].adr.last） | 382.8（adr.rows[0].hk.last） | 388.36（adr.rows[0].implied_hkd） | **+1.56%**（adr.rows[0].discount_pct） | ADR 時間 04:09（adr.rows[0].adr.time），**報價滯後，未反映納指 -2.6%**，實時或已轉折價 |
| 阿里 (9988) | 101.82（adr.rows[1].adr.last） | 97.5（adr.rows[1].hk.last） | 99.80（adr.rows[1].implied_hkd） | **+2.51%**（adr.rows[1].discount_pct） | 美股盤中跌 2.48%（adr.rows[1].adr.pct -2.48），升水已大幅縮窄 |
| 美團 (3690) | 18.47（adr.rows[2].adr.last） | 71.85（adr.rows[2].hk.last） | 72.41（adr.rows[2].implied_hkd） | **+1.56%**（adr.rows[2].discount_pct） | ADR 時間 04:09（adr.rows[2].adr.time），**報價滯後，未反映美股科技跌勢** |
| 京東 (9618) | 25.68（adr.rows[3].adr.last） | 100.4（adr.rows[3].hk.last） | 100.68（adr.rows[3].implied_hkd） | **+2.42%**（adr.rows[3].discount_pct） | 美股盤中跌 0.43%（adr.rows[3].adr.pct -0.43） |
| 百度 (9888) | 77.98（adr.rows[4].adr.last） | 75.3（adr.rows[4].hk.last） | 76.43（adr.rows[4].implied_hkd） | **+1.77%**（adr.rows[4].discount_pct） | 美股盤中跌 1.07%（adr.rows[4].adr.pct -1.07） |
| 網易 (9999) | 118.67（adr.rows[5].adr.last） | 183.7（adr.rows[5].hk.last） | 186.10（adr.rows[5].implied_hkd） | **+2.36%**（adr.rows[5].discount_pct） | 美股盤中跌 3.50%（adr.rows[5].adr.pct -3.5），升水幾乎消失 |

- **綜合指向**：ADR 升水主要源於港股昨收相對疲軟（恒指 22 日跌 0.72%），但美股盤中科技股補跌已抵消大部分升水。**推測**：恒指科技指數開盤恐面臨 1%-1.5% 的補跌壓力。

---

## 4. 夜期與期指
**結論：夜期收市微升水 20 點，但日盤開盤即轉折價 10 點，基差數據標記異常，指向今日現貨低開 100 點上下。**

- **夜期收盤**：22954（futures.futures.prev），較現貨收市 22934.68（hsi_cash.prev_close）升水約 19 點。
- **日盤開盤**：22925（futures.futures.open），較夜期跌 29 點，較現貨折價約 10 點。
- **即時價/基差**：最新 23105.93（futures.futures.last），基差 +6.44（futures.basis），**但標記 suspect=true（futures.basis_suspect true）**，備註稱「期貨時點 13:09:27 疑為日盤收盤價，基差僅供參考」（futures.note）。
- **未平倉合約**：**OI 數據暫缺**（futures.oi_note）。
- **開盤指向**：以日盤開盤價 22925 為參考，預示恒指現貨低開約 100-150 點（約 22800-22850）。

---

## 5. 南向資金
**結論：本期數據暫缺，無法判斷最新流向趨勢。**

- **狀態**：東財接口返回佔位值，休市未刷新（southbound.status missing，southbound.note）。
- **風險提示**：近期港股連續下跌期間，南向資金若持續流出將加劇拋壓；若今日開盤後出現淨流入，或為短線企穩信號。需留意盤中實時數據更新。

---

## 6. 權重板塊速覽
**結論：科網承接美股跌勢調整，金融受益於長債收益率高企與美股金融股抗跌，內房/消費關注 A 股創業板強勢帶動。**

| 板塊 | 預期方向 | 核心邏輯與觀察點 |
|------|----------|------------------|
| **科網/半導體** | **偏弱** | 納指 -2.6%，七巨頭普跌；ADR 實時折價收窄；關注小米 (01810) 能否延續昨日 +4.4%（hk_stocks.01810.pct 4.419）強勢獨立行情 |
| **金融/銀行** | **偏強/抗跌** | 美股金融 ETF (XLF) 漲 1.09%（sectors.金融.pct 1.09），10Y 美債 4.95% 利好淨息差；滙控 (00005) 昨日 -0.83%（hk_stocks.00005.pct -0.833），建行 (00939) +0.93%（hk_stocks.00939.pct 0.926），工行 (01398) -1.09%（hk_stocks.01398.pct -1.088）分化 |
| **能源/公用** | **中性偏強** | 油價 100 美元上方（rates_assets.commodities.WTI原油.last 100.32），中海油 (00883) 昨日 -0.94%（hk_stocks.00883.pct -0.942）；高股息防禦屬性受青睞 |
| **內房/地產** | **觀望** | A 股創業板漲 1.5%（global.a_share.創業板指.pct 1.5），深成指漲 0.67%（global.a_share.深證成指.pct 0.67），內地風險偏好修復或帶動港股內房情緒 |
| **消費/醫藥** | **分化** | 美股必需消費漲 3.31%（sectors.必需消費.pct 3.31），安踏 (02020) 昨日 +3.63%（hk_stocks.02020.pct 3.63），快手 (01024) +1.94%（hk_stocks.01024.pct 1.942）顯示消費韌性 |

---

## 7. 港股今日焦點
**結論：外圍亞太普跌拖累大市，A 股結構性強勢或提供結構性支撐，焦點在於科網跟跌幅度與金融股能否護盤。**

- **亞太市場**：日經 225 跌 0.98%（global.asia.日經225.pct -0.98），韓國 KOSPI 跌 0.76%（global.asia.韓國KOSPI.pct -0.76），**台灣加權跌 1.43%**（global.asia.台灣加權.pct -1.43），半導體產業鏈聯動下行。
- **A 股表現**：上證跌 0.40%（global.a_share.上證指數.pct -0.4），但**深成指漲 0.67%、創業板指漲 1.50%**（global.a_share.創業板指.pct 1.5），題材/成長風格活躍，或帶動港股創新藥、硬科技、消費電子相關個股。
- **今日焦點（推測）**：
    1. **科網補跌節奏**：騰訊/美團 ADR 滯後報價，開盤後價格發現過程中或出現「殺估值」急跌。
    2. **金融股護盤力度**：滙控、三大行能否對沖科網跌幅，守住恒指 22800 關口。
    3. **小米/汽車鏈延續性**：昨日大漲 4.4%，若今日放量回踩 26.5-26.8 支持企穩，或成短線領漲旗手。
    4. **南向資金實時向**：盤中首 30 分鐘淨流向將決定早盤情緒延續性。

---

## 8. CCASS 核心權重持倉變動（精簡版）
**結論：僅有 2026-10-22 收市前十大持倉人快照，無每日變動數據，無法判斷增減倉方向。**

- **數據狀態**：CCASS 提供 8 隻核心權重（00700/09988/03690/00005/00939/01398/00941/02318）前 8 大參與者持股量佔比（ccass.data），**缺乏 T-1 對比數據**，無法計算單日變化。
- **靜態觀察**：滙豐 (C00019) 為多數權重股第一大持有人（佔比 9%-41%），中央結算 (A00003/A00004) 為南向資金代理持倉窗口，佔比穩定。**建議關注後續披露的每日變動數據以捕捉主動資金動向。**

---

## 9. 牛熊證街貨分布分析
**結論：牛證佔比 58.4% 佔優，下方 22500-22800 形成密集支持帶，上方 24000-24600 為熊證重貨阻力帶，短線風險傾向「殺牛」而非「殺熊」。**

- **牛熊比例**：牛證 58.4% : 熊證 41.6%（cbbc_street.ratio，日期 2026-10-22），**牛證佔優 16.8 個百分點**，市場多頭情緒仍濃，但隱含回調風險。
- **牛證重貨支持帶（下方）**：
    - 22800：1274 張（cbbc_street.bull[0]）
    - 22700：1138 張（cbbc_street.bull[1]）
    - **22500：1139 張（cbbc_street.bull[3]）**：最大單一價位牛證街貨，**關鍵心理與技術支持**。
    - 22400：916 張（cbbc_street.bull[4]）
- **熊證重貨阻力帶（上方）**：
    - 24000：241 張（cbbc_street.bear[9]）
    - 24500：217 張（cbbc_street.bear[4]）
    - 24600：281 張（cbbc_street.bear[3]）
    - 24900：227 張（cbbc_street.bear[0]）
- **風險提示**：當前恒指夜期/現貨約 22930-23100，距離 22500 牛證重倉區約 400-600 點（1.8%-2.6%），**若今日跌破 22800 並加速向 22500 靠近，觸發「殺牛」機制概率顯著上升**；反彈需上破 23200 並站上 23500 才能緩解牛證壓力。

---

## 10. 關鍵支持/阻力位
**結論：恒指短線支撐看 22800/22500，阻力看 23200/23500/24000；恒生科技支撐 3790/3750，阻力 3850/3900。牛熊街貨與技術位高度重疊驗證有效性。**

### 恒生指數 (HSI)
| 類別 | 價位 | 依據 |
|------|------|------|
| **第一支持** | **22,800** | 牛證最重倉價位（1274 張，cbbc_street.bull[0]），近期成交密集區 |
| **第二支持/關鍵** | **22,500** | 牛證第二重倉（1139 張，cbbc_street.bull[3]），10 月 13 日以來箱體底部區域（hsi_history.HSI[0].close 24345 至 [6].close 22934 回調趨勢線延伸） |
| **第三支持** | **22,200** | 牛證街貨仍有 273 張（cbbc_street.bull[6]），200 日均線約略位置（推測） |
| **第一阻力** | **23,200** | 夜期高點 23176（futures.futures.high）附近，5 日均線壓制（推測） |
| **第二阻力** | **23,500** | 10 月 21 日收盤 23651（hsi_history.HSI[5].close）缺口下沿 |
| **第三阻力/強阻** | **24,000** | 熊證重倉起始帶（241 張，cbbc_street.bear[9]），20 日均線壓制（推測） |

### 恒生科技指數 (HSTECH)
| 類別 | 價位 | 依據 |
|------|------|------|
| **第一支持** | **3,790** | 10 月 22 日收盤 3793.93（hsi_history.HSTECH[6].close），近期低點 |
| **第二支持** | **3,750** | 整數關口，ADR 折價隱含跌幅約 1.5% 對應位置（推測） |
| **第一阻力** | **3,850** | 10 月 23 日盤中高點 3853.54（hsi_history.HSTECH[7].close），5 日均線（推測） |
| **第二阻力** | **3,900** | 10 月 21 日收盤 3994.77（hsi_history.HSTECH[5].close）下行缺口邊緣 |

---

## 11. 開盤預測總結

### 基準情景 —— **低開震盪，科網拖累，金融護盤（概率 60%）**
- **開盤區間**：恒指 22,800 - 22,900（低開 100-200 點），恒生科技 3,780 - 3,820。
- **觸發條件**：夜期開盤價 22925 兌現；ADR 實時折價收窄至平水/折價；亞太股普跌 1% 左右；南向資金開盤前 30 分鐘淨流出或平衡。
- **盤中觀察點**：
    1. 恒指能否守住 22,800 牛證重倉線；
    2. 騰訊/美團開盤跌幅是否超過 2%（驗證 ADR 滯後修正幅度）；
    3. 滙控、建行、中移動等高股息權重是否逆勢紅盤，支撐指數不破 22,800。

### 樂觀情景 —— **低開高走，科網超跌反彈，收復 23,000（概率 20%）**
- **觸發條件**：
    1. **美股期貨盤前轉紅**（納指期貨漲超 0.5%）；
    2. **南向資金開盤大幅淨流入**（> 30 億港元）；
    3. **恒指開盤後快速收復 22,950（夜期收市價）並站上 23,000 整數關口**；
    4. 內地政策利好消息刺激（如降準降息傳聞落地）。
- **應對觀察**：若科網權重股（騰訊、阿里、美團）開盤跌幅收窄至 1% 以內並轉紅，可嘗試輕倉博反彈，目標 23,200。

### 悲觀情景 —— **加速下探，擊穿 22,800 直指 22,500（概率 20%）**
- **觸發條件**：
    1. **夜期/美股期貨轉跌**，納指期貨跌超 1%；
    2. **恒指開盤即跌破 22,800**，半小時內失守 22,750；
    3. **南向資金大幅淨流出**（> 50 億港元）；
    4. **VIX 持續走高衝 20 以上**，美元指數突破 102。
- **應對觀察**：
    1. 22,500 牛證「核按鈕」區域能否引發買盤接力；
    2. 關注成交量是否放大至 1,500 億以上（恐慌性拋售特徵）；
    3. 若跌破 22,500，下一目標 22,200（200 日線/趨勢線支撐）。

---

### 今日重點觀察清單（3-5 條）
1. **科網 ADR 價格發現**：騰訊 (0700)、美團 (3690) 開盤首 15 分鐘成交價與成交量，**驗證滯後 ADR 修正幅度**，若跌超 2.5% 需減倉避險。
2. **22,800 牛證防線**：恒指能否在早盤 10:00 前企穩 22,800 上方，**失守則啟動「殺牛」預期，目標直指 22,500**。
3. **金融/高股息護盤力度**：滙控 (00005)、建行 (00939)、中移動 (00941)、中銀 (03988) 是否集體紅盤，**若金融板塊轉綠則大市難有反彈基礎**。
4. **南向資金實時流向**：開盤 9:30-10:00 淨流入/流出額，**流入 > 20 億為強烈多頭信號，流出 > 30 億為空頭確認信號**。（本期歷史數據暫缺，盤中必看）
5. **小米 (01810) / 汽車鏈延續性**：昨日放量大漲 4.4%，今日能否**縮量回踩 26.5-26.8 企穩**，將決定短線題材熱點輪動方向。

---

<details><summary>模型思考過程（推理鏈，可展開）</summary>

```
The user wants a pre-market briefing for Hong Kong stocks based on the provided JSON data.
I need to follow the 11 modules structure strictly.
Key requirements:
1. Conclusion first in each module.
2. Use data from JSON only, cite field names in brackets.
3. Mark suspect data (like basis_suspect: true) and missing data (southbound missing).
4. Traditional Chinese, professional tone.
5. Markdown format.
6. Final "Key Watchlist" (3-5 items).

Let's parse the data first.

**Data Summary:**
- **Date:** 2026-10-23 (Briefing date), Last trade date 2026-10-22.
- **US Market (Overnight):**
    - DJI: +0.02% (52867.98)
    - SPX: -1.21% (7663.43)
    - IXIC: -2.60% (26008.86)
    - Sectors: Tech -3.29% (XLK), Financials +1.09% (XLF), Energy -0.87%, Cons Staples +3.31%, Utilities +2.07%, Healthcare +1.32%. Clear rotation out of Tech/Growth into Defensives/Value.
    - Megacaps: NVDA -4.4%, AAPL +1.23%, MSFT -2.23%, GOOGL -3.15%, AMZN -4.57%, META -6.98%, TSLA -3.08%. Heavy tech selloff.
- **Macro/Assets:**
    - Yields: 10Y 4.953%, 5Y 4.768%, 3M 4.022%. (2Y missing). Curve steepening? 10Y-3M ~93bps.
    - WTI: 100.32 (+0.85% vs prev 99.47).
    - Gold: 4029.86 (-0.75% vs prev 4060.4).
    - VIX: 19.03 (+14.09% jump from 16.68). Fear rising.
    - DXY: 101.716 (+0.07%). Flat.
- **ADR:**
    - Tencent: ADR 49.53 (flat), HK 382.8. Implied HKD 388.36. Premium +1.56% (discount_pct positive means ADR implied > HK close? Wait, discount_pct: 1.56. Usually discount_pct = (Implied - HK)/HK. If positive, ADR premium. Data says "discount_pct": 1.56. Implied 388.36 vs HK Last 382.8. Yes, premium).
    - Alibaba: ADR 101.82 (-2.48%), HK 97.5. Implied 99.8. Premium +2.51%.
    - Meituan: ADR 18.47 (flat), HK 71.85. Implied 72.41. Premium +1.56%.
    - JD: ADR 25.68 (-0.43%), HK 100.4. Implied 100.68. Premium +2.42%.
    - Baidu: ADR 77.98 (-1.07%), HK 75.3. Implied 76.43. Premium +1.77%.
    - NetEase: ADR 118.67 (-3.5%), HK 183.7. Implied 186.1. Premium +2.36%.
    - PDD: ADR 79.17 (+0.57%), HK null.
    - USDHKD: 7.841.
    - **Conclusion:** Major ADRs trading at premiums (1.5%-2.5%) vs HK close. Suggests positive open for HK tech, but note US tech sold off heavily *after* ADR close? ADR times: Tencent 04:09, Meituan 04:09 (early), Alibaba 09:40, JD 09:36, Baidu 09:46, NetEase 09:38. US market closed 04:00 ET (04:00 NY = 16:00 HK? No, 04:00 NY = 16:00 HK next day? Wait. NY 4pm close = HK 4am next day. Data times: "2026-10-23 04:09:09" for Tencent ADR. That is 4:09 AM ET? Or 4:09 HK time? Source sina_gb usually gives US time. If US time, 4:09 AM is pre-market. But "time": "2026-10-23 09:40:37" for Alibaba. 9:40 AM ET is during market hours. 04:09 for Tencent/Meituan looks like early print or previous close? "pct": 0.0 for both. Likely previous close or stale. Alibaba/JD/Baidu/NetEase show drops (-2.48% to -3.5%) at ~09:30-09:40 ET. This aligns with US tech selloff. HK close was 22 Oct. ADR prices reflect 23 Oct US session. HK opens 23 Oct 9:30 AM. So ADR moves during US day 23 Oct guide HK open 23 Oct.
    - **Crucial:** ADR data shows *premiums* vs HK *previous close* (22 Oct). But ADRs *dropped* during US session (23 Oct) for BABA, JD, BIDU, NTES. Tencent/Meituan ADR data seems stale (0% change, early timestamp). If Tencent/Meituan ADRs follow Nasdaq -2.6%, they should be down ~3-4%. The premium might evaporate or turn to discount.
- **Futures:**
    - HSI Futures (Night/Last): 23105.93 (High 23176, Low 22838). Prev 22954. Open 22925.
    - HSI Cash (Last trade 22 Oct): 23099.49 (Close 22 Oct).
    - Basis: +6.44 (Futures > Cash). **Suspect: true**. Note: "期貨時點 13:09:27 疑為日盤收盤價，基差僅供參考". Futures time 13:09 HK time (23 Oct) is day session close? Or 13:09 US time? 13:09 HK time is lunch break. Likely day session data for 23 Oct. But briefing is pre-market 23 Oct. This is confusing. "date": "2026-10-23". "prev": 22954.0 (Night session close 22 Oct?). "open": 22925. "last": 23105.93. This looks like 23 Oct day session data (up to 13:09). But we are writing pre-market for 23 Oct. The "prev" 22954 is likely the night session close (22 Oct night). The "last" 23105 is current day session (23 Oct) price? But market hasn't opened for cash yet (9:30). Futures trade 9:15-12:00, 13:00-16:00 (T+1 session). Wait, HKFE hours: Day 9:15-12:00, 13:00-16:15. Night 17:15-03:00 (next day).
    - Current time context: Briefing date 2026-10-23. Pre-market ~9:00 AM.
    - Futures "last" 23105 at "13:09:27" implies data is *from the future* relative to pre-market 9:00 AM, or it's the previous day's day session close? No, date is 2026-10-23. Previous day close (22 Oct) cash was 22934. Futures night session close (22 Oct night) "prev" 22954.
    - **Interpretation:** The futures data provided seems to be *intraday* data for 23 Oct (up to 13:09). Since I am writing a *pre-market* briefing (before 9:30), I should rely on "prev" (night session close 22954) and "open" (22925) for the day session opening indication. The "last" 23105 is already day session trading (if 13:09 is HK time). However, the prompt says "夜期與期指" (Night session & Futures). I will use night session close (prev 22954) vs Cash close (22934). Basis = 22954 - 22934 = +20 points (Futures premium). The JSON "basis": 6.44 uses "last" (23105) - "hsi_cash.last" (23099). That's intraday basis. I must flag suspect and use night session for pre-market guide.
    - Night session close (prev): 22954. Cash close (22 Oct): 22934.68. Night session premium ~20 points. Futures Open (Day session 23 Oct): 22925 (Gap down from night close).
- **Southbound:** Missing. "status": "missing". "note": "東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺".
- **Global/Asia:**
    - Nikkei: -0.98% (62520)
    - KOSPI: -0.76% (5489)
    - TWSE: -1.43% (46041)
    - A-Share: SH -0.40%, SZ +0.67%, ChiNext +1.50%. Mixed, ChiNext strong.
- **HK Stocks (22 Oct Close):**
    - Tencent 382.4 -> 383.2 (Last in hk_stocks shows 383.2? Wait, hk_stocks shows "last": 383.2, "prev_close": 382.4. This looks like 23 Oct pre-market indicative or 22 Oct actual? "source": "sina_rt_hk". Usually real-time. If briefing date 23 Oct, this might be pre-open indicative. But ADR hk data shows "last": 382.8 for 22 Oct. hk_stocks shows 383.2. Close enough.)
    - Xiaomi +4.4% (26.94 vs 25.8). Strong.
    - HSBC -0.83%.
    - Banks mixed. CCB +0.93%, ICBC -1.09%.
    - Ping An +1.24%.
    - CNOOC -0.94%.
    - HKEX +0.71%.
    - Tech strong (Xiaomi, JD, Meituan, Kuaishou, Anta).
- **CCASS (22 Oct):**
    - Top holders listed. No *change* data (daily flow), only snapshot. Prompt asks for "明顯增倉/減倉參與者" (notable increase/decrease participants). Since only snapshot (top holders) provided without previous day comparison, I cannot calculate changes. I will state data is snapshot only, changes unavailable.
- **CBBC Street (22 Oct Close):**
    - Ratio: Bull 58.4% : Bear 41.6%. Bull heavy.
    - Bull concentration: 22800 (1274), 22700 (1138), 22500 (1139), 22400 (916). Support zones 22500-22800.
    - Bear concentration: 24900 (227), 24600 (281), 24500 (217), 24000 (241). Resistance zones 24000-24900.
    - Current HSI ~23100 (Cash close 22 Oct 22934, Futures night 22954, Day open 22925). Price is between major bull support (22800) and bear resistance (24000).
- **HSI History:** Downtrend from 24345 (13 Oct) to 22934 (22 Oct). 23 Oct close 23100 (intraday?).
- **HSTECH History:** Downtrend 4136 -> 3793 (22 Oct). 23 Oct 3853.

**Structure Plan:**

1.  **隔夜美股盤後分析**: Tech rout, rotation to defensives. Nasdaq -2.6%. Megacaps hit. Negative for HK Tech open.
2.  **宏觀與資產**: 10Y yield high 4.95%. VIX spike +14% to 19. Gold down, Oil up. DXY flat. Risk-off.
3.  **ADR 盤前折價**: Major names show premiums vs HK close (1.5-2.5%) *but* ADRs for BABA/JD/BIDU/NTES fell 1-3.5% in US session. Tencent/Meituan ADR stale. **Net implication: Premiums likely erased, HK Tech may open lower tracking US session drop.** Need to highlight the timestamp discrepancy.
4.  **夜期與期指**: Night session closed 22954 (+20 pts vs cash 22934). Day session open 22925 (gap down). Basis suspect. Guide: Slightly lower open.
5.  **南向資金**: Data missing.
6.  **權重板塊速覽**: Tech (Negative, track Nasdaq), Financials (Positive, track XLF +1%, yields high), Energy (Oil up, CNOOC down), Property (A-share strength?), Consumption (XLF up, XLY down).
7.  **港股今日焦點**: Asia down (Nikkei -1%, TW -1.4%). A-share mixed (ChiNext +1.5%). Focus on Tech selloff transmission, Xiaomi strength, Bank yield play.
8.  **CCASS**: Snapshot only, no flow data.
9.  **牛熊證**: Bull heavy (58.4%). Support 22500-22800. Resistance 24000-24600. Current ~22950-23100. Risk of "Kill Bull" if breaks 22500.
10. **關鍵支持/阻力位**: Tech levels from history/cbbc. HSI Support 22800/22500, Resistance 23200/23500/24000. HSTECH Support 3790/3750, Resistance 3850/3900.
11. **開盤預測總結**: Base: Low open -0.5% to -1% (22800-22900). Bull: US futures rebound + Southbound inflow (if data later). Bear: Break 22800 support + VIX spike.

**Drafting content with citations.**

*Self-Correction on ADR:* The `adr.rows[i].discount_pct` is positive. `implied_hkd` > `hk.last` (HK close 22 Oct). This means ADR *was* at premium at ADR timestamp. For Tencent/Meituan, timestamp 04:09 (likely 4:09 AM ET 23 Oct, pre-market). For others, 09:30-09:40 ET (market hours). US Tech crashed during market hours. So for BABA/JD/BIDU/NTES, the ADR *drop* is captured. For 0700/3690, the ADR quote is stale (pre-market flat). **Inference:** 0700/3690 ADRs likely gapped down at US open (09:30 ET) following Nasdaq. The premium shown is misleading for open prediction. I must explain this.

*Self-Correction on Futures:* The `futures.futures.last` (23105) at `13:09:27` on `2026-10-23` is intraday day-session data. Pre-market briefing is before 09:15. The relevant figure is `futures.futures.prev` (22954) - Night Session Close (22 Oct night). And `futures.futures.open` (22925) - Day Session Open (23 Oct morning). The basis calculated in JSON (6.44) uses intraday last vs cash last (intraday). I will calculate Night Basis: 22954 - 22934.68 = +19.32. Day Open Basis: 22925 - 22934.68 = -9.68 (Discount). This suggests a lower open.

*Southbound:* Explicitly missing.

*CCASS:* Only top holders list. No delta. State clearly.

*CBBC:* Data date 2026-10-22. Valid.

*Validation:* No notes.

Now write the report.
```

</details>
