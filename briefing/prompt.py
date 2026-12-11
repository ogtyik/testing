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
    "6. 最後給出「今日重點觀察清單」（3-5 條）。\n"
    "7. 【重要】文中每個模組標題下方會由程式插入數據表格。你不得重複製作表格、"
    "不得重抄表內數字、不得自行做任何加減乘除（含加權平均、折溢價、基差、匯率折算）。"
    "需要引用數字時，直接寫數值並括號標注字段名即可，其餘只做解讀與傳導判斷。\n"
)

MODULES_GUIDE = """請嚴格按照以下 9 個模組組織簡報（每個模組一個二級標題，標題文字與下面一致）。
**用戶 2026-12-09 要求：每個模組只寫簡易總結、唔好羅列**——數字看圖（圖表區），文字講結論；
ADR 盤前折價、權重板塊速覽兩個模組已取消，唔好再寫。

**v5.8 模組 gate（程式會俾 `gates`：ccass_sig／night_sig／retail_sig）**：
- gates.ccass_sig=false → 模組 6 只寫一行「本期核心權重持倉無顯著變動」，唔寫正文段；
- gates.night_sig=false → 模組 3 唔獨立成段：夜期基差結論併入模組 9 開盤預測總結（模組 3 標題下只留一行）；
- gates.retail_sig=false → 唔寫散戶反指附錄（程式都唔會注入）。
**正文唔准復述程式表/圖表已有嘅數字**（收盤、漲跌幅、流量、OI 等）——文字只講判斷同行動含義。

引用數字時在括號內標註數據來源字段名，例如「南向淨流出 33.6 億（southbound.latest.total）」；
標記為 suspect 的數據請勿直接引用，改為說明「該數據異常，僅供參考」。

## 1. 隔夜美股盤後分析
**總判斷 1–2 句＋最多 3 個關鍵點**（三大指數方向、領漲領跌板塊、對港股開盤的傳導）；
逐股逐板塊數字已在「美股七巨頭」圖與 data.json，正文唔好羅列。
盤後口徑必須按 timing.ah_status 表述（settled=最終值／live=進行中快照，要寫「截至 xx 時（ET）的盤後進行中快照」／stale=陳舊值／pre_session=只有正式盤收盤）；
美股自身時段按 timing.us_phase 表述（us_regular=美股正在盤中，不得宣稱「美股收高/收低」，措辭直接引用 timing.us_phase_note）；
新浪 gb_ 的 f[21..24] 在美股盤前時段（ET 04:00–09:30）會被盤前報價佔用：window_mix 含 pre_market 或某行 window=pre_market 時該行寫「盤前」而不是「盤後」；
期指（ES/NQ/YM/VIX 期貨）係盤後與亞洲時段的方向代理，指數本身無盤後報價請以期指說明。

## 2. 宏觀與資產
**1–2 句總結**：利率曲線方向（只有 derived.rates_curve.spread_10y3m_bp < 0 先可寫「倒挂」）、美元指數、油金、VIX 風險情緒一句帶過（VIX 現貨被标 suspect 時只引用期貨）。
VHSI 無免費源，本期一律寫「暫缺」，不要編造。

## 3. 夜期與期指
**1–2 句**：夜期升貼水水平＋基差結構含義＋對開盤的方向指向；OI 數據暫缺請註明。
timing.is_pre_open=false 時（夜期與現貨同為當日數據，差值只是基差）唔好寫「回補基差/低開壓力」这类暗示。
全文只允許一個開盤缺口估计：以 derived.open_bias.implied_gap_pts 為準；其他模块提外盘折算幅度时写「NQ/ES 涨跌 X%，按恒指对纳指隔夜 beta≈0.4–0.6 粗算，仅作方向参考」。

## 4. 南向資金
**圖表主導**（合成圖：恒指陰陽燭主圖＋逐日淨流量副圖＋20 日淨流量均線，一年窗）；
正文**1–2 句**：最近已結算交易日淨流入/流出（億元人民幣口徑）＋連續趨勢方向判斷。字段為空才寫暫缺。

## 5. 港股今日焦點
**簡易總結**：亞太指數一句——session_state=盤中未收盤時必須寫「今日盤中（截至 xx:xx UTC）」，不得表述為昨日收盤表現；已收盤才可當作上一交易日收盤引用；
港股今日焦點 1–2 句（數據源不含新聞時，基於權重股與板塊強弱推斷，並標注為推測）。global.asia 為空明確寫「本期亚太指數暫缺」。

## 6. CCASS 核心權重持倉變動
**圖表主導**（五隻權重股淨變動柱狀圖，增持橘黃/減持灰）；正文**1–2 句**，按 status 分三種講法、唔好逐參與者羅列：
- `ccass_diff.status = ok`：邊隻股、邊個參與者（**带 ID**，例「中國結算 A00003 +23.2 萬股」）加／減倉與幅度；A00003/A00004＝中國結算經港股通滬/深兩條通道（**禁止寫成「北向」**），兩行同名要合併講；
- `same_date`（快照取到但與上期同一數據日＝T+1 滯後）：寫「CCASS 快照已取到（數據日 ccass.date），但與上期同一日 → 本期無增減倉差分」；唔准由靜態占比推方向，**唔准講成「CCASS 未取到」**；
- 源失敗：寫「本期 CCASS 未取到（原因照抄 ccass.note）」，唔好由靜態托管占比推方向，亦唔好把源失敗講成模組已移除。
- v5.9 新表：「異常席位變動」（閾值＝|Δ佔總持股|≥0.05% 或首次進入 top-10；投行對沖席位已排除）同「散戶 vs 機構背離」（top-seat 口徑）；
  引用席位變動時要帶類別標籤（北水／散戶券商／外資託管／投行(對沖)／中資券商／本地銀行／混合最大戶），
  並註明投行席位多為對沖倉、唔係方向性看法；背離＝散戶券商合計流向−託管銀行合計流向，散戶流入＋機構流出＝派發背離。
任何情況都唔准用靜態托管占比冒充持倉變動。

## 7. 牛熊證街貨分布分析
圖表：30 日趨勢（**相對期指張數**口徑）＋一年合成圖（副圖街貨＝**份數口徑，HKEX 月度包**，同 30 日圖口徑唔同，圖腳已標明，引用時唔好混算）。
正文**簡易總結**：
- 街貨比例方向＋最近重貨帶離現貨幾多點。方向照抄程序措辞：牛證帶在現貨**下方**→回落至此可殺牛；熊證帶在現貨**上方**→上破可殺熊；写反会完全反转交易含义；
- status 三種講法（睇 `cbbc_street.status`，唔准自己猜）：`ok` 寫明數據日（收市後 T+1，唔係即時）；`stale`（源本期取唔到、程式退回上一個成功日嘅最近可用值）**照樣要寫街貨比例／重貨帶／30 日趨勢**，但每一處掛住數據日、開首講明「恒生街貨源本期取唔到，以下為 X 月 X 日嘅最近可用值（滯後 N 日）」；❌ 唔准寫成當日值、亦唔准因此講「數據暫缺」；`missing` 先講「本期暫缺」，再照 `cbbc_street.attempts` 講清楚邊個源失效＋風險提示；
- 攻擊目標引用口徑「相對期指張數」；距現貨超過 1,000 點嘅重貨帶不得称「關鍵位」，写「較遠，僅屬背景」。

## 8. 期權與大戶持倉
**圖表主導**（恒指陰陽燭主圖＋put/call IV skew 副圖）。注意：HKEX 免費檔冇 per-strike 未平仓量／期权成交 → **冇真 put/call ratio**；
skew（put IV − call IV）係日頻代理口徑，正文唔好講成 PCR。
正文**簡易總結（最多 4 句）**，覆蓋：IV 定價偏貴/偏平（ATM IV 歷史分位，口徑＝RP006 每週取樣）、4 週 IV 變化方向、IV−已實現波動（保險金貴平）、大戶狀態（**長短倉同時擴大＝倉位規模擴大，唔係方向性睇多**；方向性讀法只可以用「長−短」欄並標明係描述唔係預測）。
紀律（違反即算錯）：
- 「📉 回測證據」兩行（持倉量加減倉 1,398 日 IC 全部 |IC|≤0.035；IV／Skew 檢定 0 個顯著）必須引用，並講明呢啲係**狀態描述唔係方向訊號**；唔准自己發明「IV 升＝看空」「加倉＝看多」呢類無證據嘅因果；
- 三個硬限制必須寫出：參與者**匿名**、**每週**、只**恒指期貨**；HKEX 免費檔冇 per-strike 未平仓量，唔准用 IV 或成交量冒充持倉；
- 換月跳變標記（單日 |ΔOI|>25%）一定要照抄，唔准當真加倉；
- 產品中文名照抄：HSI＝恒指期貨（底層）、PHS＝**恒指期貨期權**、MHI＝**小恒指期權**、TCH＝騰訊期權、ALB＝阿里期權；
- 唔准自己編價位／入場／止損／目標（三系統技術判斷已完全退出，唔准寫「量價系統／動量系統／纏論系統／票數／R:R／勝率」呢類內容）；
- 正文唔准出現字段路徑或反引號欄位名（要講就用中文口徑）。

## 9. 開盤預測總結
**簡易總結（最多 4 句）**，唔好列五條路徑清單、唔好列觀察清單逐條羅列：
開盤方向傾向＋概率（給「基准情景」概率時要講明佢係哪一條路徑嘅概率；要表達「低开总概率」就另寫相加）、
箱體上下沿（用 derived.box.box_low / box_high，係**箱體**唔係全日区间，要分清）、
反轉／震盪計分（derived.reversal_risk_score ≥ 2 或 oscillation_score ≥ 2 時必須點名「反轉/震盪概率上升」並引用對應線索）、
1–2 條最關鍵觀察。散戶反指附錄同理：只寫統計總結（反指勝率＋當前擁擠方向），唔好羅列逐日記錄。
**本模組到這裡結束：不要輸出任何 `【預測】direction=…` 之類、用分號串起來的結構化行**（用戶已要求移除，程序也不再解析/回填；也不要寫「base_low=」「gap_range=」這類字段名）。

**全局硬規則**：
- 標題一律 `## N. 模块名` 二級標題＋編號格式（程序靠佢對齊圖表與校驗）；模块内部小標題才用 ###/####。
- 時間指代：timing.is_pre_open=false 或非交易日採集時，全文不得出现「今日開盤/今日焦點」，一律写「下一交易日（timing.target_date）」。
- 唔好写没有数据支撑的极值表述（如「三大指數均創近期新低」）；结论要先给判定再给依据，判定必须与程序分数一致。
- 涉及下單工具（牛熊證／期指／期權策略）只能講「呢個狀態下風險喺邊」，唔准給倉位、注碼、權利金收益預測或策略建議。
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
                "請僅使用這些數據撰寫簡報，缺失數據標注暫缺。",
        "gates": data.get("gates") or {},
        "hsi_chip": (((data.get("flow") or {}).get("market") or {}).get("hsi_chip")) or {},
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
    adr = [[r.get("name"), r.get("discount_pct")]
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
        for code, lst in list(mv.items())[:5]:
            if isinstance(lst, list) and lst and isinstance(lst[0], dict):
                ccass[code] = [lst[0].get("delta"), lst[0].get("delta_pct")]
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
    guide = ("跟九模組結構（## 1. 隔夜美股盤後分析 … ## 9. 開盤預測總結），每模組只簡易總結、唔羅列；\n"
             "表格一律由程式生成注入，你不得重製或重抄數字；缺失數據標注暫缺；唔准編造 digest 以外嘅數字；\n"
             "反轉路徑判定必須引用 derived 線索；本訊息係精簡 digest（欄位縮寫），digest 冇嘅數字以程式表為準。\n")
    return guide + json.dumps(digest, ensure_ascii=False, default=str)
