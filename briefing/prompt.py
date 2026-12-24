# -*- coding: utf-8 -*-
"""提示词构建 v2：市场数据 JSON + 11 模块结构 + 结构化预测行。

v2 关键变化：
1. 数据表由程序生成并注入到各模块下方（render.inject_tables），模型【不得】重抄或自算数字，
   只做解读与传导判断 → 数字错误率归零。
2. 模块 1 新增「美股期指(ES/NQ/YM)」与「美股盘后(after-hours)」数据，必须在正文使用；
   模块 3 的 ADR 新增「盘后折算折溢价」，并明确 OTC ADR（腾讯/美团）无盘后属正常。
3. 模块 11 必须输出一行可被程序解析的结构化预测（供次日回填统计命中率）。
"""
from __future__ import annotations

import json
from typing import Any

SYSTEM_PROMPT = (
    "你是資深港美股盤前分析師。你的任務是根據給定的市場數據，撰寫一份繁體中文的港股盤前市場簡報。\n"
    "輸出要求：\n"
    "1. 結論前置：每個模組先給判斷/結論，再給關鍵數據支撐；開篇給出今日開盤總判斷。\n"
    "2. 只使用輸入數據中的事實，不得編造數字；可結合金融常識做邏輯推演，但推演必須明確標注為「推測」。\n"
    "3. 若某個模組的數據標記為「數據暫缺」或欄位為空，明確寫「本期數據暫缺」，並給出基於其他模組的風險提示，不要編造。\n"
    "4. 用 Markdown 輸出，小標題組織，適合在終端/網頁閱讀。\n"
    "5. 全文繁體中文（台灣/香港用語均可，保持一致），專業、克制、簡潔；不使用誇張措辭。\n"
    "6. 【結構硬性】只准輸出下面 8 個模組，標題文字與編號一律照抄，不得改名、不得新增、不得合併、"
    "不得調整順序；不得輸出「今日重點觀察清單」「技術面與資金流向」「開盤預測總結」一類額外章節"
    "（用戶 2026-12-24 已取消）。全文只有一個一級標題。\n"
    "7. 【重要】文中每個模組標題下方會由程式插入數據表格。你不得重複製作表格、"
    "不得重抄表內數字、不得自行做任何加減乘除（含加權平均、折溢價、基差、匯率折算）。"
    "需要引用數字時，直接寫數值並括號標注字段名即可，其餘只做解讀與傳導判斷。\n"
    "8. 【名稱硬性】股票代碼與中文名必須成對照抄數據/表格裡的寫法（例如 00941 中國移動、02800 盈富基金）；"
    "數據裡只有代碼、冇對應中文名 → **就只寫代碼本身**（寫「02800」，唔准寫成「02800 恒生科技指數 ETF」）；"
    "唔肯定就只寫代碼，絕對唔准靠記憶配名（2026-12-24 事故：941 被寫成京東、2800 被寫成科技指數 ETF）。\n"
    "9. 【數字對賬】正文出現的每個數字（張／點／%／股／億）都必須能在輸入數據或程式表裡找到同值；"
    "程式有獨立對賬閘，搵唔到來源的數會被標記並印在簡報頭部，等於公開標明你作數。"
    "寧願唔寫具體數字（用「明顯」「略高」），都唔准憑印象、記憶或心算填；自己推算出來的值必須寫明「推算」。\n"
)

MODULES_GUIDE = """請嚴格按照以下 8 個模組組織簡報（每個模組一個二級標題，標題文字與下面完全一致，唔准改名／新增／合併）。
**用戶 2026-12-24 指定新結構（順序照抄，牛熊證街貨分布分析排第一、期權與大戶持倉排第二）**：
1. 牛熊證街貨分布分析｜2. 期權與大戶持倉｜3. 隔夜美股盤後分析｜4. 夜期與期指｜
5. 港股 ADR 表現｜6. 宏觀利率與匯率｜7. 資金流向與持倉結構｜8. 風險提示。
已取消（**唔准再寫**）：今日重點觀察清單、技術面與資金流向、技術面與反轉路徑、開盤預測總結、港股今日焦點、ADR 盤前折價、權重板塊速覽。

**用戶 2026-12-09 要求：每個模組只寫簡易總結、唔好羅列**——數字看圖表，文字講結論。
**開篇只寫一次「今日開盤總判斷」**，之後逐個模組講；唔准在總判斷後面再把 1–8 模組重述一遍。

**v5.8 模組 gate（程式會俾 `gates`：ccass_sig／night_sig／retail_sig）**：
- gates.ccass_sig=false → 模組 7（資金流向與持倉結構）只寫一行「本期核心權重持倉無顯著變動」，唔寫正文段；
- gates.night_sig=false → 模組 4（夜期與期指）標題下只留一行「基差無顯著變化」（結論由程式嘅期貨/夜期影響塊承擔）；
- gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）。
**正文唔准復述程式表/圖表已有嘅數字**（收盤、漲跌幅、流量、OI 等）——文字只講判斷同行動含義。
**正文唔准出現字段路徑或反引號欄位名**（`derived.xxx`／`southbound.latest.total` 呢類，要講就用中文口徑）。
**模組 7 唔准逐參與者羅列增減清單**——明細在程式表。
**唔准把有數據嘅模組講成「數據暫缺」**（2026-12-24 事故：牛熊段明明有完整累計掃蕩表，正文卻寫「數據暫缺，無法評估」）。
模組下有程式表（牛熊／期權／美股／夜期／ADR／資金流）就當數據齊；真正暫缺嘅只有 digest 明確標 `missing`／`note` 嘅欄位，
而且要講明係邊個子項暫缺（例如「2Y 美債暫缺」），唔可以整段判死。

## 1. 牛熊證街貨分布分析
圖表：一年合成圖（副圖街貨＝**份數口徑，HKEX 月度包**，圖腳已標明，引用時唔好混算）。
正文**簡易總結**：
- 街貨比例方向＋最近重貨帶離現貨幾多點。方向照抄程序措辞：牛證帶在現貨**下方**→回落至此可殺牛；熊證帶在現貨**上方**→上破可殺熊；写反会完全反转交易含义；
- status 三種講法（睇 `cbbc_street.status`，唔准自己猜）：`ok` 寫明數據日（收市後 T+1，唔係即時）；`stale` **照樣要寫街貨比例／重貨帶**，但每一處掛住數據日（唔准寫成當日值）；`missing` 先講「本期暫缺」再講邊個源失效；
- 程式嘅「牛熊證街貨結構」表（累計掃蕩表：0.5/1/1.5/2/3% × 約點數 × 觸發位 × 兩邊累計張數，另附日內吸收行）已插喺本標題下——正文唔好重複佢嘅數字。**夾硬要比較厚薄時，只可以用同一把尺**：講「近場 0–1.5%」就唔可以同時用「最重倉帶距離」落結論，反之亦然；程式已分三行寫（近場／第二圈／全邊），照抄佢嘅分層，唔好自己合成一句「上方料厚得多」或「下行殺牛風險較大」。佔比分母係**全邊總量**，唔係表內十檔合計。
- **表有數就唔准寫「數據暫缺／無法評估」**（12-24 事故：表齊但正文寫暫缺，讀者見到自相矛盾）。

## 2. 期權與大戶持倉
**圖表主導**（恒指陰陽燭主圖＋put/call IV skew 副圖）。注意：HKEX 免費檔冇 per-strike 未平倉量／期權成交 → **冇真 put/call ratio**；
skew（put IV − call IV）係日頻代理口徑，正文唔好講成 PCR。
正文**最多 2 句**結論；程式嘅「倉位規模」leading 句（大戶長/短倉總數＋增減%＋長短淨差＋規模判定）已插喺本標題下，正文唔好重複。
**「參與者持倉合計與對照」表（Top 10 長／短倉、淨差、象限）就係大戶持倉變動本身**——唔准寫「大戶持倉數據暫缺」。
紀律（違反即算錯）：
- 「📉 回測證據」兩行如果程式塊冇出就先唔寫；有出就講明係**狀態描述唔係方向訊號**；唔准自己發明「IV 升＝看空」「加倉＝看多」呢類無證據嘅因果；
- 三個硬限制必須寫出：參與者**匿名**、**每週**、只**恒指期貨**；HKEX 免費檔冇 per-strike 未平倉量，唔准用 IV 或成交量冒充持倉；
- 換月跳變標記（單日 |ΔOI|>25%）一定要照抄，唔准當真加倉；
- 產品中文名照抄：HSI＝恒指期貨（底層）、PHS＝**恒指期貨期權**、MHI＝**小恒指期權**、TCH＝騰訊期權、ALB＝阿里期權。

## 3. 隔夜美股盤後分析
**總判斷 1–2 句＋最多 3 個關鍵點**（三大指數方向、領漲領跌板塊、對港股開盤的傳導）。
盤後口徑必須按 timing.ah_status 表述（settled=最終值／live=盤後進行中快照／stale=陳舊值／pre_session=只有正式盤收盤）；
美股自身時段按 timing.us_phase 表述（us_regular=美股正在盤中，不得宣稱「美股收高/收低」）；
期指（ES/NQ/YM/VIX 期貨）係盤後與亞洲時段的方向代理，指數本身無盤後報價請以期指說明。

## 4. 夜期與期指
**1–2 句**：夜期升貼水水平＋基差結構含義＋對開盤的方向指向；OI 數據暫缺請註明。
**唔准自己寫期指點位、基差點數、升跌點數或百分比**（2026-12-24 事故：程式表 22,772.40／+0.67%／基差 +74.99，
正文卻寫「夜期收報 21,850、跌 120 點、貼水 35 點」，方向完全相反）。呢啲數一律睇表；
要講就講「價升 OI 減＝空頭回補」「基差偏離方向」呢類含義，唔准複述或另創數值。
timing.is_pre_open=false 時（夜期與現貨同為當日數據，差值只是基差）唔好寫「回補基差/低開壓力」这类暗示。
全文只允許一個開盤缺口估计：以 derived.open_bias.implied_gap_pts 為準。
程式嘅「期貨/夜期影響（可能性最高嘅結論）」塊已插喺本標題下——正文唔好重複佢嘅結論。

## 5. 港股 ADR 表現
**ADR 隔夜漲跌幅（pct）同折算折溢價（discount_pct）係兩件唔同事，絕對唔准混用**：
- 講「ADR 上升／下跌 X%」只可以用 **pct**（ADR 自己嘅隔夜漲跌）；
- 講「相對港股收市溢價／折價 X%」只可以用 **discount_pct**（折算價 vs 港股收市），呢個數字**唔係跌幅**，唔准寫成「跌 X%」；
- OTC ADR（騰訊 TCEHY／美團 MPNGY）無正式盤後，pct 記 0.00 屬「收盤定價、無盤後成交」，唔准講成「平盤」。
寫之前逐隻核對程式 ADR 表：正數就係升，負數就係跌，唔准概括成「普遍下跌」而表內多數為正。

## 6. 宏觀利率與匯率
**1–2 句總結**：利率曲線方向（只有 derived.rates_curve.spread_10y3m_bp < 0 先可寫「倒挂」）、美元指數、油金、VIX 風險情緒一句帶過（VIX 現貨被标 suspect 時只引用期貨）。
美元指數（DXY）點位只可以照抄 `rates_assets.dxy.last`（12-24 事故：數據 106.37，正文寫 104.50＝憑記憶）。
VHSI 無免費源，本期一律寫「暫缺」，不要編造；人民幣匯率 digest 冇畀就唔准寫具體價位。

## 7. 資金流向與持倉結構
**圖表主導**（南向合成圖＋CCASS 權重股淨變動柱狀圖）。內容＝南向資金（最近已結算交易日淨流入/流出，億元人民幣口徑）＋CCASS 持倉變動。
正文**1–2 句**，按 status 分三種講法、**唔好逐參與者羅列**：
- `ccass_diff.status = ok`：一句講邊側主導＋幅度量級；A00003/A00004＝中國結算經港股通滬/深兩條通道（**禁止寫成「北向」**）；
- `same_date`：寫「CCASS 快照已取到（數據日 ccass.date），但與上期同一日 → 本期無增減倉差分」，**唔准講成「CCASS 未取到」**；
- 源失敗：寫「本期 CCASS 未取到（原因照抄 ccass.note）」。
**南向方向要同表對得上**（12-24 事故：表內 5 日有 2 日淨流入，正文寫「連續五日淨流出」）：
程式嘅南向事實句已寫明「最近 N 個已結算交易日 X 流入 / Y 流出」，只可以照佢講，唔准用「連續」除非程式講連續。
**口徑硬性（2026-12-24 事故）**：程式表嘅「該參與者變動%」係**單一參與者自身持股嘅變動百分比**，唔係整隻股票嘅淨變動，亦唔係佔總持股比例；
講整隻股票要引「全體參與者合計淨變動（佔比）」嗰行。任何情況下都唔准用單一席位嘅 % 講成「某股淨流出 X%」。
股票代碼＋中文名一律照抄程式表（00941 中國移動、02800 盈富基金、07300 南方一倍放空恒生指數）；02800 係盈富基金（恒指 ETF），**唔係恒生科技 ETF**。

## 8. 風險提示
**最多 3 條、每條一句**，只講「呢個狀態下風險喺邊」（例如某關口失守會觸發什麼），唔准重述前面模組已講過嘅數字或結論。


**全局硬規則**：
- 標題一律 `## N. 模块名` 二級標題＋編號格式（程序靠佢對齊圖表與校驗）；模块内部小標題才用 ###/####。
- **全文只有一個一級標題**；唔准在總判斷之後重寫第二份簡報、唔准重複任何模組、唔准寫「今日重點觀察清單」。
- 時間指代：timing.is_pre_open=false 或非交易日採集時，全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date）」。
- 唔好写没有数据支撑的极值表述；结论要先给判定再给依据，判定必须与程序分数一致。
- 涉及下單工具（牛熊證／期指／期權策略）只能講「呢個狀態下風險喺邊」，唔准給倉位、注碼、權利金收益預測或策略建議。
- 不要輸出任何 `【預測】direction=…` 之類嘅結構化行或分號串字段行。
- 中文表达：不要自问自答式病句；全文繁體中文。
"""


def _slim(data: dict[str, Any]) -> dict[str, Any]:
    """給模型的副本：剔掉「只給程式/圖表用」的大體積欄位。

    v4.1 必剔的三樣：
      - hsi_history.HSI_LONG / HSTECH_LONG：900 根日 K 係俾 systems.py 做走前式重放用嘅，
        塞進 prompt 會多 ~100KB（≈3 萬 token）而模型用不著（三系統結論已喺 `systems` 裡）。
      - systems_appendix：附錄正文（回測明細），模型不需要、也不准照抄進正文。
      - systems.*.equity：累計點數曲線嘅逐筆序列，只有圖表用得到。
      - v4.2 多週期層：`hsi_30m.bars`（828 根 30m ≈ 130KB）、`cbbc_bands_hist.by_date`（逐日檔位快照）、
        `intraday_appendix`、`intraday.systems.*.recent`（逐筆單）一律剔走；模型只需要 `intraday.today`
        （今日 30m 計劃）、`intraday.aux`（裂口/重貨區統計）與 `intraday.systems.*` 的 stats。
    """
    d = {k: v for k, v in data.items() if k not in ("systems_appendix", "intraday_appendix")}
    hh = d.get("hsi_history")
    if isinstance(hh, dict) and any(str(k).endswith("_LONG") for k in hh):
        d["hsi_history"] = {k: v for k, v in hh.items() if not str(k).endswith("_LONG")}
    h30 = d.get("hsi_30m")
    if isinstance(h30, dict) and h30.get("bars"):
        d["hsi_30m"] = {k: v for k, v in h30.items() if k != "bars"}
        d["hsi_30m"]["bars_已剔除"] = f"{len(h30['bars'])} 根 30m 序列只給程式做多週期重放，不入模型輸入"
    bh = d.get("cbbc_bands_hist")
    if isinstance(bh, dict) and bh.get("by_date"):
        d["cbbc_bands_hist"] = {k: v for k, v in bh.items() if k != "by_date"}
        d["cbbc_bands_hist"]["by_date_已剔除"] = f"{len(bh['by_date'])} 個交易日嘅檔位快照只給輔助層回溯"
    sy = d.get("systems")
    if isinstance(sy, dict):
        sy = dict(sy)
        subs = sy.get("systems")
        if isinstance(subs, dict):
            sy["systems"] = {k: {kk: vv for kk, vv in (v or {}).items() if kk != "equity"}
                             for k, v in subs.items()}
        d["systems"] = sy
    i30 = d.get("intraday")
    if isinstance(i30, dict):
        i30 = dict(i30)
        subs = i30.get("systems")
        if isinstance(subs, dict):
            i30["systems"] = {k: {m: {kk: vv for kk, vv in (v or {}).get(m, {}).items()
                                      if kk not in ("recent",)}
                                  for m, v in (v or {}).items()}
                              for k, v in subs.items()}
        # v4.8.3：而家日內層用「roles」（四角色），逐筆單 recent 一樣要剔走，只留 stats/diag
        roles = i30.get("roles")
        if isinstance(roles, dict):
            i30["roles"] = {k: {kk: vv for kk, vv in (v or {}).items() if kk != "recent"}
                            for k, v in roles.items()}
        d["intraday"] = i30
    return d


def _ccass_watch_legend(data: dict[str, Any]) -> list[dict[str, Any]]:
    """v5.32：CCASS 監控名單嘅權威（代碼, 名稱, 當日全體參與者合計淨變動）對照。

    2026-12-24 線上事故：模型手上只有 {代碼: [delta, delta_pct]}，冇中文名，
    結果自己配名（00941→京東、02800→恒生科技 ETF）。寧願唔寫名，都唔准估。
    """
    from . import config

    cur = (data.get("ccass") or {}).get("data") or {}
    prev = (data.get("ccass_prev_snapshot") or {}).get("data") or {}
    out: list[dict[str, Any]] = []
    for code in (getattr(config, "CCASS_WATCH", []) or []):
        c = str(code).zfill(5)
        nm = (getattr(config, "HK_CORE", {}) or {}).get(c) or ""
        row: dict[str, Any] = {"代碼": c, "名稱": nm or None}
        c_rows = {str(r.get("id")): _as_int(r.get("shares")) for r in ((cur.get(c) or {}).get("top") or [])}
        p_rows = {str(r.get("id")): _as_int(r.get("shares")) for r in ((prev.get(c) or {}).get("top") or [])}
        common = set(c_rows) & set(p_rows)
        if common:
            delta = sum(c_rows[i] - p_rows[i] for i in common)
            prev_sum = sum(p_rows[i] for i in common)
            row["全體參與者合計淨變動(股)"] = delta
            row["佔上期合計%"] = round(delta / prev_sum * 100, 3) if prev_sum else None
            row["口徑"] = f"前 {len(common)} 大參與者合計"
        out.append(row)
    return out


def _as_int(v: Any) -> int:
    try:
        return int(float(str(v).replace(",", "")))
    except (TypeError, ValueError):
        return 0


def build_user_prompt(data: dict[str, Any]) -> str:
    """把採集結果序列化為 JSON 並嵌入提示詞。"""
    payload = {
        "說明": "以下是自動採集的市場數據（單位：價格/漲跌幅已按原始口徑給出；None/null 表示該數據本次未取到）。"
                "成交量 volume 單位為股，直接引用或按億股換算並標註單位，勿當成成交額或自行臆測量級。"
                "所有表格由程式生成，你不得重製或重抄表格數字。"
                "after_hours 字段 = 美股盤後報價（指數無盤後、OTC ADR 無盤後屬正常）。"
                "us_futures.futures = ES/NQ/YM/VIX 期貨與 A50，近 24 小時連續，是盤後方向代理。"
                "ccass_diff 才是持股增減倉信號；ccass.data 只是靜態快照。"
                "量能字段：hk_stocks.stocks[*].turnover_yi_hkd=個股成交額(億港元)、volume_share=成交量(股)；"
                "恒指整日成交額用 hsi_history.HSI[*].amount_yi_hkd(億港元)——两者口径不同，勿混用；"
                "恒指期貨主連持倉量(OI)自 2021-03-12 起有免費日線（新浪 position 欄），喺 futures.oi；⚠️ 主連係拼接序列，換月會人造跳變（程式已標 roll_suspect）；加減倉回測無邊際，只准當狀態描述。"
                "timing = 本次採集所處時窗（pre_open/intraday/post_close/non_session）、預測應指向的交易日 target_date、"
                "以及美股盤後口徑 ah_status（settled=已收市最終值 / live=盤後仍在進行 / stale=陳舊 / pre_session=未進入盤後）"
                "與美股時段 us_phase / us_et_now / us_phase_note（us_regular=美股正在盤中，此时「收盤」欄其實是盤中價）。"
                "derived = 程式算好的开盘指向与反转线索（open_bias、structure 含距牛熊重貨帶點數與六日街貨趨勢、"
                "flow 南向連續性、technicalals/technicals 位置、reversal_risk_score 0-4、reversal_clues 文字線索），"
                "判定「高開低走/低開高走」这类反转路径时必须引用它，不得自己心算。"
                "⚠️ 三系統技術判斷（量價／動量／纏論）由 v4.8 起唔再輸出，data 入面冇 systems 鍵；"
                "唔准喺正文寫三系統、票數、入場/止損/目標或嗰套勝率。"
                "⚠️ **日內執行層（10D／四角色／5m 切入／30m 止損／出手率診斷／裂口與重貨區輔助線統計）"
                "由 v4.8.4 起一併退出簡報**（用戶 2026-11-26 指定，INTRA_ON=0）：data 入面冇 intraday 鍵，"
                "正文同附錄都唔准出現任何日內層內容、角色名稱（動量順做／獵人A／獵人B）或嗰套勝率與點數。"
                "方向判斷只用模組 4／9／11 已有嘅期指基差、牛熊街貨與 derived 線索。"
                "options_pos.analysis = 程式算好嘅期權/持倉解讀指標（IV 分位、4 週變化、IV−已實現波動、"
                "參與者長短倉合計與淨差、市場 OI、持倉×價格象限）；verdicts 係兩項回測結論，必須引用。"
                "⚠️ **ADR 兩個百分比唔同義**：adr[*].adr.pct＝ADR 自己嘅隔夜漲跌幅；"
                "adr[*].discount_pct＝折算價相對港股收市嘅折溢價（負數＝折價，唔係「跌」）。"
                "講「ADR 升跌」只准用 pct，講「相對港股溢價/折價」先用 discount_pct，兩者唔准混用。"
                "⚠️ **ccass_diff.moved[代碼] 入面嘅 delta_pct 係「該參與者自己持股嘅變動%」，唔係整隻股票嘅淨變動**；"
                "ccass_watch 有齊每個代碼嘅權威中文名，名稱只准照抄，唔肯定就只寫代碼。"
                "請僅使用這些數據撰寫簡報，缺失數據標注暫缺。",
        "gates": data.get("gates") or {},
        "hsi_chip": (((data.get("flow") or {}).get("market") or {}).get("hsi_chip")) or {},
        "ccass_watch": _ccass_watch_legend(data),
        "data": _slim(data),
    }
    return MODULES_GUIDE + "\n\n===== 市場數據開始 =====\n" + json.dumps(
        payload, ensure_ascii=False, indent=1, default=str
    ) + "\n===== 市場數據結束 =====\n\n請現在撰寫港股盤前簡報。"


def build_slim_user_prompt(data: dict[str, Any]) -> str:
    """v5.7：精簡 prompt（Groq 備通道用；免費層 ITPM=7000 食唔落全量 ~200k chars）。

    Curated digest：只留各模組「簡易總結」需要嘅關鍵數字，總長度 control 喺 7000 chars 以內
    （llm 用 1 字符≈1 token 保守上限計）。全量表格仍然由程式生成注入（inject_tables），
    唔受精簡影響；digest 入面冇嘅數字以程式表為準、唔准編造。
    """
    tm = data.get("timing") or {}
    um = data.get("us_market") or {}
    idx = um.get("indices") or {}

    def _ix(k: str):
        r = idx.get(k) or {}
        return [r.get("close"), r.get("pct")]

    mega = {}
    mk = um.get("megacap") or {}
    if isinstance(mk, dict):
        for sym, r in list(mk.items())[:7]:
            if isinstance(r, dict):
                mega[sym] = [r.get("last"), r.get("pct"),
                             (r.get("after_hours") or {}).get("price")]
    uf = (data.get("us_futures") or {}).get("futures") or {}
    fut = {}
    if isinstance(uf, dict):
        for k, r in list(uf.items())[:6]:
            if isinstance(r, dict):
                fut[k] = [r.get("last"), r.get("pct")]
    ra = data.get("rates_assets") or {}
    # v5.32：ADR 兩個百分比要一齊俾（只俾 discount_pct 會被模型講成「跌幅」——12-24 事故）
    adr = [[r.get("name"), (r.get("adr") or {}).get("pct"), r.get("discount_pct")]
           for r in ((data.get("adr") or {}).get("rows") or [])[:8]
           if isinstance(r, dict)]
    sb = [[h.get("date"), h.get("total")]
          for h in ((data.get("southbound") or {}).get("history") or [])[-5:]
          if isinstance(h, dict)]
    cs = data.get("cbbc_street") or {}
    op = (data.get("options_pos") or {}).get("analysis") or {}
    der = data.get("derived") or {}
    mv = (data.get("ccass_diff") or {}).get("moved") or {}
    ccass = {}
    if isinstance(mv, dict):
        for code, lst in list(mv.items())[:6]:
            if isinstance(lst, list) and lst and isinstance(lst[0], dict):
                ccass[code] = {"part": [lst[0].get("delta"), lst[0].get("delta_pct")]}
    for row in _ccass_watch_legend(data):
        c = row["代碼"]
        ccass.setdefault(c, {})
        ccass[c]["n"] = row.get("名稱")
        if row.get("全體參與者合計淨變動(股)") is not None:
            ccass[c]["net"] = [row["全體參與者合計淨變動(股)"], row.get("佔上期合計%")]
    hsi = [[h.get("date"), h.get("close")]
           for h in ((data.get("hsi_history") or {}).get("HSI") or [])[-5:]
           if isinstance(h, dict)]
    ob = der.get("open_bias") or {}
    digest = {
        "d": data.get("briefing_date"), "ltd": data.get("last_trade_date"),
        "ph": tm.get("hk_phase"), "tgt": tm.get("target_date"), "ah": tm.get("ah_status"),
        "idx": {"dji": _ix("dji"), "spx": _ix("spx"), "ixic": _ix("ixic")},
        "mega": mega, "fut": fut,
        "hsi_cash": ((data.get("futures") or {}).get("hsi_cash") or {}).get("last"),
        "rates": {k: ra.get(k) for k in ("yields", "dxy", "vix", "commodities")},
        "adr": adr, "sb5": sb,
        "cbbc": {"ratio": cs.get("ratio"), "bull_heavy": cs.get("bull_heavy"),
                 "bear_heavy": cs.get("bear_heavy"), "d": cs.get("date")},
        "opt_verdicts": (op.get("verdicts") or [])[:2],
        "der": {"range5": (der.get("box") or {}).get("avg_range_5d_pts"),
                "range_last": (der.get("box") or {}).get("last_range_pts"),
                "rev": der.get("reversal_risk_score"),
                "osc": der.get("oscillation_score"),
                "ob": {k: ob.get(k) for k in ("us_megacap_close_pct_mean", "es_pct",
                                              "nq_pct", "a50_pct")}},
        "ccass": ccass, "hsi5": hsi,
        "gates": data.get("gates") or {},
        "chip": (((data.get("flow") or {}).get("market") or {}).get("hsi_chip")) or {},
        "warn": ((data.get("validation") or {}).get("notes") or [])[:3],
    }
    guide = ("跟 8 模組固定結構（## 1. 期權與大戶持倉 … ## 8. 風險提示），標題照抄、唔准改名／新增／合併，"
             "唔准寫今日重點觀察清單或技術面章節；每模組只簡易總結、唔羅列；\n"
             "表格一律由程式生成注入，你不得重製或重抄數字；缺失數據標注暫缺；唔准編造 digest 以外嘅數字；\n"
             "adr 每行＝[名稱, ADR隔夜漲跌幅%, 折算折溢價%]——講升跌只可用第 2 個數，第 3 個係相對港股收市折溢價、唔係跌幅；\n"
             "ccass 每隻＝{n: 中文名, part: [該參與者增減股, 該參與者自身變動%], net: [全體參與者合計淨變動股, 佔上期%]}——"
             "講整隻股票要用 net，唔准用 part 嘅 % 講成「該股淨流出 X%」；名稱只准照抄 n；\n"
             "反轉路徑判定必須引用 derived 線索；本訊息係精簡 digest（欄位縮寫），digest 冇嘅數字以程式表為準。\n")
    return guide + json.dumps(digest, ensure_ascii=False, default=str)
