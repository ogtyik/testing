#!/usr/bin/env python3
"""
US Sector Rotation - Narrative Generator (Enhanced Analyst Version)
從結構化數據生成三段文案：headline、macro_headline、interpretation
核心升級：市場定性、背離檢測、敘事歸因、動態語氣、未來推演、資金流向判定、量價分析、謹慎防禦
"""

from pathlib import Path
from typing import Any


def parse_pct_str(val: str) -> float:
    """解析 '+2.5%' -> 0.025"""
    if not val or val == "-":
        return 0.0
    return float(val.replace("%", "").replace("+", "")) / 100.0


def get_top_names(rows: list[dict], key: str, n: int = 2) -> str:
    """取前 N 名稱用頓號連接"""
    names = [r.get(key, "") for r in rows[:n] if r.get(key)]
    return "、".join(names) if names else "—"


def format_pct_for_text(val: float) -> str:
    """0.025 -> '+2.5%'"""
    return f"{val*100:+.1f}%"


def _find_macro(macro_rows: list[dict], asset_name: str) -> dict:
    """按資產名稱查找宏觀資產行"""
    return next((m for m in macro_rows if m.get("資產") == asset_name), {})


def _get_mid_status(row: dict) -> str:
    """獲取中期狀態（20日欄位）"""
    return row.get("20日", "")


def _get_short_status(row: dict) -> str:
    """獲取短期狀態（5日欄位）"""
    return row.get("5日", "")


def _get_daily_pct(row: dict) -> float:
    """獲取當日漲幅數值"""
    return parse_pct_str(row.get("漲幅", ""))


# ════════════════════════════════════════════════════════════════
# 輔助函數
# ════════════════════════════════════════════════════════════════

def get_daily_pct_display(row: dict) -> float:
    """獲取實際漲幅（用於顯示，返回百分比數值如 0.9）"""
    v = row.get("漲幅", "0.0%")
    if isinstance(v, str):
        return float(v.replace("%", "").replace("+", ""))
    return float(v)


def get_rel20(row: dict) -> float:
    """獲取 20日相對 SPY 收益率（內部原始欄位 _rel20）"""
    return row.get("_rel20", 0.0)


def get_core_avg(core_rows: list[dict], category_keywords: list[str]) -> float:
    """計算核心板塊某類別的平均 _rel20"""
    total, cnt = 0.0, 0
    for r in core_rows:
        name = r.get("板塊", "")
        if any(k in name for k in category_keywords):
            total += r.get("_rel20", 0.0)
            cnt += 1
    return total / cnt if cnt > 0 else 0.0


def get_daily_rel_spy(row: dict) -> float:
    """獲取當日相對 SPY 收益率（內部原始欄位 _day_rel）"""
    return row.get("_day_rel", 0.0)


# ════════════════════════════════════════════════════════════════
# 新增：謹慎防禦檢測（用戶要求的 5 條件任 3 滿足）
# ════════════════════════════════════════════════════════════════

def check_cautious_defensive(macro_rows: list[dict], core_rows: list[dict], theme_rows: list[dict]) -> tuple[bool, list[str]]:
    """
    檢查謹慎防禦條件（任 3 滿足即觸發）
    條件1：HYG 跌超 1% 且相對 SPY 是跌的
    條件2：核心板塊只有 XLU、XLV、XLI 當天相對 SPY 是漲的
    條件3：IWM 跌超過 1% 且相對 SPY 是跌的
    條件4：TLT 同時當天相對與 SPY 是漲的
    條件5：核心板塊和主題板塊同時都是漲少跌多
    """
    hy = next((m for m in macro_rows if m.get("資產") == "高收債"), {})
    tlt = next((m for m in macro_rows if m.get("資產") == "長債"), {})
    iwm = next((m for m in macro_rows if m.get("資產") == "小盤"), {})
    
    hy_day_rel = get_daily_rel_spy(hy)
    tlt_day_rel = get_daily_rel_spy(tlt)
    iwm_day_rel = get_daily_rel_spy(iwm)
    hy_daily = get_daily_pct_display(hy)
    iwm_daily = get_daily_pct_display(iwm)
    
    # 核心板塊當日相對 SPY 漲跌
    core_up_rel = []
    core_down_rel = []
    for r in core_rows:
        name = r.get("板塊", "")
        rel = get_daily_rel_spy(r)
        if rel > 0:
            core_up_rel.append(name)
        elif rel < 0:
            core_down_rel.append(name)
    
    # 主題板塊當日相對 SPY 漲跌
    theme_up_rel = []
    theme_down_rel = []
    for r in theme_rows:
        name = r.get("主題", "")
        rel = get_daily_rel_spy(r)
        if rel > 0:
            theme_up_rel.append(name)
        elif rel < 0:
            theme_down_rel.append(name)
    
    conditions = []
    triggered = []
    
    # 條件1：HYG 跌超 1% 且相對 SPY 是跌的
    if hy_daily < -1.0 and hy_day_rel < 0:
        conditions.append("HYG 跌超 1% 且相對 SPY 為負")
        triggered.append("cond1")
    
    # 條件2：核心板塊 XLU、XLV、XLI 當天相對 SPY 領漲（排在前三）
    # 找出當日相對 SPY 前三的核心板塊
    core_rel_list = [(r.get("板塊", ""), get_daily_rel_spy(r)) for r in core_rows]
    core_rel_list.sort(key=lambda x: x[1], reverse=True)
    top3_names = [name for name, _ in core_rel_list[:3]]
    # 檢查前三是否全是 XLU、XLV、XLI
    def_sectors = {"公用", "公用事業", "醫療", "工業", "XLU", "XLV", "XLI"}
    if set(top3_names) <= def_sectors and len(set(top3_names) & def_sectors) >= 2:
        conditions.append(f"核心板塊相對 SPY 前三皆為防守板塊：{', '.join(top3_names)}")
        triggered.append("cond2")
    
    # 條件3：IWM 跌超過 1% 且相對 SPY 是跌的
    if iwm_daily < -1.0 and iwm_day_rel < 0:
        conditions.append("IWM 跌超 1% 且相對 SPY 為負")
        triggered.append("cond3")
    
    # 條件4：TLT 同時當天相對與 SPY 是漲的
    if tlt_day_rel > 0:
        conditions.append("TLT 相對 SPY 為正")
        triggered.append("cond4")
    
    # 條件5：核心板塊和主題板塊同時都是漲少跌多
    if len(core_down_rel) > len(core_up_rel) and len(theme_down_rel) > len(theme_up_rel):
        conditions.append(f"核心({len(core_down_rel)}跌>{len(core_up_rel)}漲)與主題({len(theme_down_rel)}跌>{len(theme_up_rel)}漲)同步收斂")
        triggered.append("cond5")
    
    is_cautious = len(triggered) >= 3
    
    return is_cautious, conditions


# ════════════════════════════════════════════════════════════════
# 新增：資金流向判定引擎
# ════════════════════════════════════════════════════════════════

def detect_money_flow(macro_rows: list[dict], core_rows: list[dict], theme_rows: list[dict], volume_signals: dict = None) -> dict:
    """
    判斷資金性質：離場(EXIT) / 轉移(ROTATION) / 積極(AGGRESSIVE) / 股債同漲(BULLISH_BOTH) / 謹慎防禦(CAUTIOUS_DEFENSIVE)
    參考：HYG、TLT、IWM、核心板塊結構、量價信號
    """
    # 1. 提取關鍵資產
    hy = next((m for m in macro_rows if m.get("資產") == "高收債"), {})
    tlt = next((m for m in macro_rows if m.get("資產") == "長債"), {})
    iwm = next((m for m in macro_rows if m.get("資產") == "小盤"), {})
    spy = next((m for m in macro_rows if m.get("資產") == "大盤"), {})
    qqq = next((m for m in macro_rows if m.get("資產") == "科技"), {})

    # 解析相對收益（使用內部原始欄位 _rel20 存儲的 20日相對收益率）
    def get_rel20(row):
        return row.get("_rel20", 0.0)

    hy_20 = get_rel20(hy)
    tlt_20 = get_rel20(tlt)
    iwm_20 = get_rel20(iwm)
    spy_20 = get_rel20(spy)
    qqq_20 = get_rel20(qqq)

    # 獲取實際漲幅（用於顯示）
    def get_daily_pct_display(row):
        v = row.get("漲幅", "0.0%")
        if isinstance(v, str):
            return float(v.replace("%", "").replace("+", ""))
        return float(v)

    tlt_daily = get_daily_pct_display(tlt)
    hy_daily = get_daily_pct_display(hy)

    # 2. 提取核心板塊中的防禦 vs 進攻
    def get_core_avg(core_rows: list[dict], category_keywords: list[str]) -> float:
        total, cnt = 0.0, 0
        for r in core_rows:
            name = r.get("板塊", "")
            if any(k in name for k in category_keywords):
                total += r.get("_rel20", 0.0)
                cnt += 1
        return total / cnt if cnt > 0 else 0.0

    defense_score = get_core_avg(core_rows, ["公用", "必消", "醫療"])
    offense_score = get_core_avg(core_rows, ["科技", "金融", "工業"])

    # 3. 量價信號加權（如果有的話）
    hy_signal = volume_signals.get("HYG", {}) if volume_signals else {}
    tlt_signal = volume_signals.get("TLT", {}) if volume_signals else {}
    iwm_signal = volume_signals.get("IWM", {}) if volume_signals else {}
    spy_signal = volume_signals.get("SPY", {}) if volume_signals else {}

    # 4. 判定邏輯
    # 4.1 明確離場：HYG大跌(<-2%) 且 TLT大漲(>+1%)
    is_exit = (hy_20 < -0.02 and tlt_20 > 0.01)

    # 4.2 明確輪動：IWM跑贏(>+2%) 且 TLT沒漲(<+0.5%) 且 進攻>防守
    is_rotation = (iwm_20 > 0.02 and tlt_20 < 0.005 and offense_score > defense_score)

    # 4.3 量價信號確認
    hy_obv_exit = hy_signal.get("signal") in ("strong_exit", "weak_exit")
    tlt_obv_strong = tlt_signal.get("signal") in ("strong_accumulation", "weak_accumulation")
    iwm_obv_strong = iwm_signal.get("signal") in ("strong_accumulation", "weak_accumulation")

    if is_exit:
        # 量價確認增強信心
        confidence = "高" if hy_obv_exit and tlt_obv_strong else "中"
        return {
            "status": "資金離場避險",
            "desc": f"高收益債大跌{hy_20*100:.1f}%，長債大漲{tlt_20*100:.1f}%，資金正在逃向國債，風險偏好急劇萎縮。量價確認度：{confidence}。",
            "advice": "嚴控倉位，不宜追高任何強勢板塊；關注防禦股（公用、必消、醫療）防禦屬性。",
            "type": "exit"
        }
    elif is_rotation:
        confidence = "高" if iwm_obv_strong else "中"
        return {
            "status": "資金內部輪動（高低切）",
            "desc": f"小盤股相對強勢（{iwm_20*100:.1f}%），進攻板塊（科技/金融/工業）領漲，資金並未離場，而是在做結構性調倉。量價確認度：{confidence}。",
            "advice": "關注弱勢板塊中的補漲機會，強勢板塊可適度高拋；留意 IWM 5日線得失。",
            "type": "rotation"
        }
    else:
        # 4.4 新增：謹慎防禦檢測（優先於其他判定）
        is_cautious, cautious_conditions = check_cautious_defensive(macro_rows, core_rows, theme_rows)
        if is_cautious:
            return {
                "status": "⚠️ 謹慎防禦",
                "desc": f"觸發 {len(cautious_conditions)} 條防禦條件：{'；'.join(cautious_conditions)}。資金顯現避險傾向，防守板塊領漲、小盤股走弱、債券相對走強。",
                "advice": "嚴控倉位，優先配置防守板塊（公用、醫療、必消）；減少進攻型倉位；嚴設止損。",
                "type": "cautious_defensive"
            }

        # 綜合判斷：若 HYG 弱但 TLT 也弱 → 風險偏好仍在，只是震盪
        if hy_20 < -0.01 and tlt_20 < 0.005:
            return {
                "status": "風險偏好修復中",
                "desc": "高收益債走弱但長債未顯著走強，信用利差擴大但無避險情緒，屬於震盪整理階段。",
                "advice": "聚焦主線板塊（強者恆強），忽略短期噪音；關注 HYG 是否企穩。",
                "type": "neutral"
            }
        # 4.5 新增：股債同漲 / 普漲特徵 —— TLT與HYG同漲，且核心廣度極佳
        def get_daily_pct_display(row):
            v = row.get("漲幅", "0.0%")
            if isinstance(v, str):
                return float(v.replace("%", "").replace("+", ""))
            return float(v)

        tlt_20 = tlt.get("_rel20", 0.0)
        hy_20 = hy.get("_rel20", 0.0)
        tlt_daily = get_daily_pct_display(tlt)
        hy_daily = get_daily_pct_display(hy)

        # 檢查 20日相對收益 或 當日漲幅
        tlt_up_20 = tlt_20 > 0
        hy_up_20 = hy_20 > 0
        tlt_up_daily = tlt_daily > 0
        hy_up_daily = hy_daily > 0

        core_up_count = len([r for r in core_rows if r.get("_rel20", 0.0) > 0])

        if (tlt_20 > 0 and hy_20 > 0) or (tlt_daily > 0 and hy_daily > 0):
            core_up_count = len([r for r in core_rows if r.get("_rel20", 0.0) > 0])
            if core_up_count >= 8:
                return {
                    "status": "股債同漲 / 普漲特徵",
                    "desc": f"長債(TLT {tlt_daily:.1f}%)、高收益債(HYG {hy_daily:.1f}%)同步上漲，核心板塊廣度極佳，多頭情緒極度充沛，流動性充裕推動股債雙贏。",
                    "advice": "順勢持有強勢板塊，但需警惕流動性過剩導致的乖離風險；關注 TLT/HYG 是否持續走強。",
                    "type": "bullish_both"
                }

        return {
            "status": "資金活躍，風險偏好中性偏強",
            "desc": "未出現系統性避險信號，板塊間分化屬於正常輪動。",
            "advice": "聚焦主線板塊（強者恆強），忽略短期噪音。",
            "type": "neutral"
        }


# ════════════════════════════════════════════════════════════════
# 新增：市場定性引擎
# ════════════════════════════════════════════════════════════════

def detect_market_regime(core_rows: list[dict], theme_rows: list[dict], macro_rows: list[dict], money_flow: dict = None) -> dict:
    """
    檢測市場氛圍，返回定性描述與關鍵特徵
    返回：{
        'label': str,           # 如 "二八分化"、"防禦避險"、"題材輪動"、"普漲"、"普跌"、"有序輪動"
        'description': str,     # 一句話描述
        'key_traits': list[str], # 關鍵特徵列表
        'tone': dict            # 對應的語氣配置
    }
    """
    qqq = _find_macro(macro_rows, "科技")   # QQQ
    iwm = _find_macro(macro_rows, "小盤")   # IWM
    tlt = _find_macro(macro_rows, "長債")   # TLT
    hy  = _find_macro(macro_rows, "高收債") # HYG
    xlu = next((r for r in core_rows if r.get("板塊") in ["公用", "公用事業"]), {})
    xlp = next((r for r in core_rows if r.get("板塊") in ["必消", "必需消費"]), {})

    qqq_mid = _get_mid_status(qqq)
    iwm_mid = _get_mid_status(iwm)
    tlt_mid = _get_mid_status(tlt)
    xlu_mid = _get_mid_status(xlu)
    xlp_mid = _get_mid_status(xlp)

    # 廣度
    core_up = sum(1 for r in core_rows if _get_daily_pct(r) > 0)
    core_total = len(core_rows)

    # 獲取 20日相對收益率（用於股債同漲判定）
    def get_rel20(row):
        return row.get("_rel20", 0.0)
    tlt_20 = get_rel20(tlt)
    hy_20 = get_rel20(hy)

    # 獲取實際漲幅（用於顯示）
    def get_daily_pct_display(row):
        v = row.get("漲幅", "0.0%")
        if isinstance(v, str):
            return float(v.replace("%", "").replace("+", ""))
        return float(v)

    tlt_daily = get_daily_pct_display(tlt)
    hy_daily = get_daily_pct_display(hy)

    # ── 條件判斷 ──
    tech_strong = "強勢" in qqq_mid or "改善" in qqq_mid
    small_weak  = "弱勢" in iwm_mid or "偏弱" in iwm_mid
    defensive_strong = ("強勢" in xlu_mid or "改善" in xlu_mid or
                        "強勢" in xlp_mid or "改善" in xlp_mid)
    bonds_strong = "強勢" in tlt_mid or "改善" in tlt_mid
    hy_strong    = "強勢" in _get_mid_status(hy) or "改善" in _get_mid_status(hy)

    # 資金流向覆蓋優先
    if money_flow and money_flow.get("type") == "exit":
        return {
            "label": "資金離場",
            "description": money_flow["desc"],
            "key_traits": ["HYG 大跌", "TLT 大漲", "風險偏好急劇萎縮"],
            "tone": _pick_tone("defensive", core_up, core_total)
        }
    if money_flow and money_flow.get("type") == "rotation":
        return {
            "label": "高低切輪動",
            "description": money_flow["desc"],
            "key_traits": ["IWM 跑贏 SPY", "進攻板塊領漲", "資金內部轉移"],
            "tone": _pick_tone("rotation", core_up, core_total)
        }
    if money_flow and money_flow.get("type") == "cautious_defensive":
        return {
            "label": "謹慎防禦",
            "description": money_flow["desc"],
            "key_traits": ["防守板塊領漲", "小盤股走弱", "債券相對走強"],
            "tone": _pick_tone("defensive", core_up, core_total)
        }
    if money_flow and money_flow.get("type") == "bullish_both":
        return {
            "label": "股債同漲 / 普漲特徵",
            "description": money_flow["desc"],
            "key_traits": ["TLT/HYG 同漲", "核心廣度極佳", "股債雙贏"],
            "tone": _pick_tone("bullish", core_up, core_total)
        }

    # 1. 二八分化：大盤科技強 + 小盤弱
    if tech_strong and small_weak:
        return {
            "label": "二八分化",
            "description": "資金高度聚焦大盤科技，中小股被拋售，賺指數不賺錢",
            "key_traits": ["QQQ/大盤科技中線強勢", "IWM/小盤中線走弱", "市場參與度低"],
            "tone": _pick_tone("divergence", core_up, core_total)
        }

    # 2. 防禦避險：公用事業/必消強 + 債券強
    if defensive_strong and (bonds_strong or hy_strong):
        return {
            "label": "防禦避險",
            "description": "防禦型板塊占據主導，暗示資金風險偏好明顯下降",
            "key_traits": ["公用事業/必需消費中線走強", "長債/高收益債企穩", "資金尋求確定性收益"],
            "tone": _pick_tone("defensive", core_up, core_total)
        }

    # 3. 題材輪動：核心分化 + 主題活躍
    theme_strong_count = sum(1 for r in theme_rows if _get_mid_status(r) in ("強勢", "改善"))
    theme_hot = theme_strong_count >= 3
    if core_up < 6 and theme_hot:
        return {
            "label": "題材輪動",
            "description": "核心板塊缺乏方向，資金在熱門題材間快速輪換打游擊",
            "key_traits": ["核心板塊廣度不足", f"主題板塊有 {theme_strong_count} 個中線強勢", "短線情緒主導"],
            "tone": _pick_tone("rotation", core_up, core_total)
        }

    # 4. 普漲
    if core_up >= 8:
        # 檢測股債同漲特徵
        tlt_up_20 = tlt_20 > 0
        hy_up_20 = hy_20 > 0
        tlt_daily = get_daily_pct_display(tlt)
        hy_daily = get_daily_pct_display(hy)
        tlt_up_daily = tlt_daily > 0
        hy_up_daily = hy_daily > 0

        both_up_note = ""
        if (tlt_up_20 and hy_up_20) or (tlt_up_daily and hy_up_daily):
            both_up_note = f"；長債(TLT {tlt_daily:.1f}%)、高收益債(HYG {hy_daily:.1f}%)同步上漲，流動性充裕推動股債雙贏"
        return {
            "label": "普漲",
            "description": f"多頭情緒高漲，資金像潮水一樣湧入絕大多數板塊{both_up_note}。",
            "key_traits": [f"核心板塊 {core_up}/{core_total} 上漲", "市場參與度極高", "順勢為王"],
            "tone": _pick_tone("bullish", core_up, core_total)
        }

    # 5. 普跌
    core_down = sum(1 for r in core_rows if _get_daily_pct(r) < 0)
    if core_down >= 7:
        return {
            "label": "普跌",
            "description": "空頭佔優，恐慌情緒蔓延，無處可藏",
            "key_traits": [f"核心板塊 {core_down}/{core_total} 下跌", "風險厭惡情緒濃厚", "現金為王"],
            "tone": _pick_tone("bearish", core_up, core_total)
        }

    # 6. 預設：有序輪動
    return {
        "label": "有序輪動",
        "description": "板塊間輪動有序，市場情緒偏積極，去弱留強",
        "key_traits": ["核心板塊分化", "無明顯極端特徵", "適合股票級選擇"],
        "tone": _pick_tone("neutral", core_up, core_total)
    }


def _pick_tone(regime_type: str, core_up: int, core_total: int) -> dict:
    """根據市場狀態與廣度選擇語氣配置"""
    base_tones = {
        "bullish": {
            "risk": "做多情緒積極，順勢而為",
            "action": "持有強勢、回踩均線加倉",
            "warning": "注意高位乖離與獲利盤兌現"
        },
        "bearish": {
            "risk": "空頭佔優，恐慌蔓延",
            "action": "嚴控倉位，等待右側信號",
            "warning": "不宜盲目抄底，防止踩踏"
        },
        "defensive": {
            "risk": "風險偏好下降，資金求穩",
            "action": "配置防禦、高股息、低波動",
            "warning": "進攻型倉位需對沖或減倉"
        },
        "divergence": {
            "risk": "二八分化嚴重，指數失真",
            "action": "只做龍頭，放棄跟隨者",
            "warning": "小盤股流動性風險驟增"
        },
        "rotation": {
            "risk": "題材快速輪動，游擊戰特徵",
            "action": "快進快出，設好止損",
            "warning": "追高易被套，重在節奏"
        },
        "neutral": {
            "risk": "多空分歧加大，方向未定",
            "action": "去弱留強，緊盯5日線得失",
            "warning": "突破前不重倉"
        }
    }
    return base_tones.get(regime_type, base_tones["neutral"])


# ════════════════════════════════════════════════════════════════
# 新增：背離檢測
# ════════════════════════════════════════════════════════════════

def detect_divergences(core_rows: list[dict], theme_rows: list[dict], macro_rows: list[dict]) -> list[str]:
    """檢測關鍵背離，返回人類可讀的描述列表"""
    divs = []

    # 1. 價量/趨勢背離：中線強但短線鈍化/轉弱（核心板塊）
    for r in core_rows:
        mid = r.get("20日", "")
        short = r.get("5日", "")
        name = r.get("板塊", "")
        if mid in ("強勢", "改善") and short in ("鈍化", "轉弱"):
            divs.append(f"{name}：中線趨勢完好但短線動能衰竭（{mid} → {short}），獲利盤兌現明顯")

    # 2. 反向背離：中線弱但短線轉強（潛在反轉信號）
    for r in core_rows + theme_rows:
        mid = r.get("20日", "")
        short = r.get("5日", "")
        name = r.get("板塊") or r.get("主題", "")
        if mid in ("弱勢", "偏弱") and short in ("轉強", "輪入"):
            divs.append(f"{name}：中線偏弱但短線突然發力（{mid} → {short}），留意是否為左側探底信號")

    # 3. 宏觀背離：QQQ強但IWM弱（已在regime中覆蓋，這裡作為細節補充）
    qqq = _find_macro(macro_rows, "科技")
    iwm = _find_macro(macro_rows, "小盤")
    if "強勢" in qqq.get("20日", "") and "弱勢" in iwm.get("20日", ""):
        divs.append("大小盤嚴重背離：大盤科技中線強勢 vs 小盤股中線走弱，市場參與度極低")

    # 4. 債券股票背離：股票強但長債也強（罕見，通常互斥）
    spy = _find_macro(macro_rows, "大盤")
    tlt = _find_macro(macro_rows, "長債")
    if ("強勢" in spy.get("20日", "") or "改善" in spy.get("20日", "")) and \
       ("強勢" in tlt.get("20日", "") or "改善" in tlt.get("20日", "")):
        divs.append("股債同強罕見：SPY與TLT中線同升，資金同時買入風險與避險，暗示宏觀不確定性極高")

    return divs


# ════════════════════════════════════════════════════════════════
# 新增：未來推演
# ════════════════════════════════════════════════════════════════

def build_scenarios(regime: dict, core_rows: list[dict], macro_rows: list[dict], money_flow: dict = None) -> list[str]:
    """生成 2-3 條關鍵『如果...則...』推演"""
    scenarios = []
    label = regime["label"]

    qqq = _find_macro(macro_rows, "科技")
    iwm = _find_macro(macro_rows, "小盤")
    tlt = _find_macro(macro_rows, "長債")
    spy = _find_macro(macro_rows, "大盤")

    spy_mid = spy.get("20日", "")
    qqq_mid = qqq.get("20日", "")
    iwm_mid = iwm.get("20日", "")
    tlt_mid = tlt.get("20日", "")

    if label in ("資金離場", "防禦避險", "謹慎防禦"):
        scenarios.append(
            "若長債收益率持續下行（TLT轉強），防禦股仍具吸引力；"
            "一旦長債轉弱且高收益債（HYG）企穩，風險偏好可能修復，週期股將迎來反彈窗口。"
        )
    elif label in ("資金內部輪動", "高低切輪動", "二八分化"):
        scenarios.append(
            "若 QQQ 守住 5 日均線且 10 年期美債收益率不破 4.2%，大盤科技有望延續攻勢；"
            "反之若跌破支撐，則需提防獲利盤踩踏，屆時防禦板塊（公用、醫療）可能重獲青睞。"
        )
    elif label == "題材輪動":
        scenarios.append(
            "題材輪動的關鍵在於『龍頭不破，輪動不止』——留意主題板塊龍頭（如網安、生科）5日線得失；"
            "一旦龍頭跌破短線均線，題材退潮速度極快，需嚴格止損。"
        )
    elif label == "普漲":
        scenarios.append(
            "普漲行情中『順勢持有』勝過『精選』，但需警惕乖離率過大："
            "若核心板塊集體偏離 20 日均線超 5%，短線回調概率顯著上升。"
        )
    elif label == "普跌":
        scenarios.append(
            "普跌環境現金為王。觀察信號："
            "① SPY 重回 20 日均線上方；② HYG 止跌企穩；③ IWM 相對 SPY 走強。"
            "三條同時出現才考慮試探性做多。"
        )
    else:  # 有序輪動
        scenarios.append(
            "當前屬於選股者市場：關注『中長線共振且短線啟動』的核心板塊（如能源、金融），"
            "以及『短線動能增強』的題材龍頭（網安、生科）。若 SPY 突破近期高點，輪動可望擴散。"
        )

    # 通用：關鍵支撐/壓力位
    scenarios.append(
        f"關鍵觀察位：SPY 20日線（{spy_mid}）得失、QQQ 5日線、10年期美債收益率 4.2% 關口。"
    )

    return scenarios[:3]  # 最多 3 條


# ════════════════════════════════════════════════════════════════
# 原有：主題分類
# ════════════════════════════════════════════════════════════════

def group_theme_by_category(theme_rows: list[dict], sectors_cfg: dict) -> dict[str, list[dict]]:
    """將主題板塊按 category 分組，保持排序；每組前插入分類標題行"""
    symbol_to_cat = {}
    for item in sectors_cfg.get("theme_sectors", []):
        symbol_to_cat[item["symbol"]] = item.get("category", "other")

    cat_order = [
        "ai_hardtech", "robotics", "biotech", "crypto_fintech",
        "china_geo", "energy_transition", "digital_infra",
        "space_defense", "metaverse", "water_infra", "other"
    ]
    cat_display = {
        "ai_hardtech": "AI / 硬科技",
        "robotics": "機器人/自動化",
        "biotech": "生物醫藥創新",
        "crypto_fintech": "加密/金融科技",
        "china_geo": "中概/地緣",
        "energy_transition": "能源轉型",
        "digital_infra": "數據中心/數位基建",
        "space_defense": "太空/國防",
        "metaverse": "元宇宙/VR",
        "water_infra": "水資源/基建",
        "other": "其他",
    }

    groups: dict[str, list[dict]] = {}
    for row in theme_rows:
        symbol = row.get("代碼", "")
        cat = symbol_to_cat.get(symbol, "other")
        groups.setdefault(cat, []).append(row)

    result = {}
    for cat in cat_order:
        if cat in groups and groups[cat]:
            rows = groups[cat]
            titled_rows = [{"_category_title": cat_display[cat]}] + rows
            result[cat] = titled_rows
    return result


# ════════════════════════════════════════════════════════════════
# 新增：專項風險提示
# ════════════════════════════════════════════════════════════════

def build_risk_warning(money_flow: dict, core_rows: list[dict], macro_rows: list[dict], volume_signals: dict) -> str:
    """根據資金流向與盤面生成專項風險提示"""
    mf_type = money_flow.get("type", "neutral")
    lines = []

    # 1. 根據資金流向類型給出基礎風險等級與提示
    if mf_type == "exit":
        lines.append("🔴 **高風險｜資金離場避險**：HYG 大跌、TLT 大漲，信用利差擴大，資金大幅逃向國債。")
        lines.append("   • 建議：嚴控倉位、現金為王、嚴設止損、避免抄底強勢股。")
        lines.append("   • 關注：HYG 是否持續放量下跌、VIX 是否突破 30。")
    elif mf_type == "rotation":
        lines.append("🟡 **中風險｜資金高低切輪動**：小盤股（IWM）領漲，資金在板塊間快速切換。")
        lines.append("   • 建議：快進快出、嚴設止損（-3%~-5%）、避免追高龍頭。")
        lines.append("   • 關注：IWM 5日線得失、成交量是否萎縮。")
    elif mf_type == "cautious_defensive":
        lines.append("🟡 **中風險｜謹慎防禦**：防守板塊領漲、小盤股走弱、債券相對走強，資金顯現避險傾向。")
        lines.append("   • 建議：嚴控倉位、優先配置防守板塊（公用、醫療、必消）；減少進攻型倉位；嚴設止損。")
        lines.append("   • 關注：HYG 是否跌破支撐、TLT 是否持續相對走強。")
    elif mf_type == "bullish_both":
        lines.append("🟢 **低風險但警惕乖離｜股債同漲流動性充裕**：股債同漲、廣度極佳，流動性充裕。")
        lines.append("   • 警惕：核心板塊集體偏離 20 日線 > 5% 時短線回調概率大增。")
        lines.append("   • 關注：TLT/HYG 是否持續走強、美元指數（DXY）是否反彈。")
    else:  # neutral
        lines.append("🟡 **中性風險｜正常輪動震盪**：無系統性避險信號，板块間正常分化。")
        lines.append("   • 建議：去弱留強、單邊止損 -3%、避免滿倉單邊押注。")
        lines.append("   • 關注：HYG 是否企穩、VIX 是否突破 25。")

    # 2. 盤面結構性風險（通用檢查）
    # VIX 檢查（如果有數據）
    vix_row = next((m for m in macro_rows if m.get("資產") == "波動率"), None)
    if vix_row:
        vix_val = vix_row.get("漲幅", "")
        try:
            vix_pct = float(vix_val.replace("%", "").replace("+", ""))
            if vix_pct > 30:
                lines.append(f"🔴 **VIX 風險**：VIX 飆升 {vix_pct:.1f}%，恐慌情緒升溫。")
            elif vix_pct > 25:
                lines.append(f"🟡 **VIX 警示**：VIX 升至 {vix_pct:.1f}%，恐慌情緒升溫。")
        except:
            pass

    # 信用利差檢查
    hy_20 = next((m for m in macro_rows if m.get("資產") == "高收債"), {}).get("_rel20", 0)
    tlt_20 = next((m for m in macro_rows if m.get("資產") == "長債"), {}).get("_rel20", 0)
    if hy_20 < -0.015 and tlt_20 > 0.005:
        lines.append("🔴 **信用利差擴大**：HYG 相對大跌、TLT 相對大漲，信用風險升高。")

    # 成交量異常檢查
    vol_spikes = [s for s in volume_signals.values() if s.get("signal") == "volume_spike"]
    if vol_spikes:
        symbols = ", ".join([k for k, v in volume_signals.items() if v.get("signal") == "volume_spike"])
        lines.append(f"🟡 **成交量異動**：{symbols} 出現放量異動，留意主力意圖。")

    # 量價背離檢查
    bear_divs = [k for k, v in volume_signals.items() if v.get("divergence") == "bearish_divergence"]
    if bear_divs:
        lines.append(f"🔴 **量價背離**：{', '.join(bear_divs)} 價升量縮/派發跡象，謹防短線回調。")

    # 3. 核心板塊乖離檢查
    core_over_extended = [r for r in core_rows if r.get("_rel20", 0) > 0.05]
    if core_over_extended:
        names = "、".join([r.get("板塊", "") for r in core_over_extended[:3]])
        lines.append(f"🟡 **乖離風險**：{names} 相對 SPY 偏離 20 日線超 5%，短線回調概率上升。")

    return "\n".join(lines) if lines else ""


# ════════════════════════════════════════════════════════════════
# 主入口
# ════════════════════════════════════════════════════════════════

def generate_narrative(data: dict, sectors_cfg: dict) -> dict:
    """
    生成三段文案 + theme_by_category
    核心輸出：
    - headline: 一句話總結（含市場定性標籤）
    - macro_headline: 大環境觀察（含關鍵背離提示、資金流向判定）
    - interpretation: 完整交易解讀（故事線：定性→進攻→風險→推演→專項風險提示）
    - theme_by_category: 主題分類（供模板渲染）
    """
    core = data.get("core_sectors", [])
    theme = data.get("theme_sectors", [])
    macro = data.get("macro_assets", [])
    volume_signals = data.get("volume_signals", {})
    report_date = data.get("report_date", "")

    # ── 1. 關鍵巨觀指標 ──
    qqq = _find_macro(macro, "科技")
    iwm = _find_macro(macro, "小盤")
    tlt = _find_macro(macro, "長債")
    hy  = _find_macro(macro, "高收債")
    gold = _find_macro(macro, "黃金")
    spy = _find_macro(macro, "大盤")

    # ── 2. 核心板塊廣度 ──
    core_up = sum(1 for r in core if _get_daily_pct(r) > 0)
    core_down = sum(1 for r in core if _get_daily_pct(r) < 0)
    core_total = len(core)

    if core_up >= 8:
        breadth_verdict = "核心板塊擴散"
    elif core_down >= 6:
        breadth_verdict = "核心板塊收斂"
    else:
        breadth_verdict = "核心板塊分化"
    breadth_note = f"{breadth_verdict}（{core_up}升/{core_down}跌/{core_total}個）"

    # ── 3. 領先板塊 ──
    core_leader = get_top_names(core, "板塊", 1)
    theme_leader = get_top_names(theme, "主題", 1)

    # ── 4. 資金流向判定（核心升級）──
    money_flow = detect_money_flow(macro, core, theme, volume_signals)

    # ── 5. 市場定性（融合資金流向）──
    regime = detect_market_regime(core, theme, macro, money_flow)
    regime_label = regime["label"]
    regime_desc = regime["description"]
    regime_traits = regime["key_traits"]
    tone = regime["tone"]

    # ── 6. 一句話總結 ──
    headline = (
        f"【{regime_label}】{regime_desc}。"
        f"核心領軍 {core_leader}、題材龍頭 {theme_leader}，{breadth_note}。"
    )

    # ── 7. 大環境觀察（含背離提示、資金流向）──
    qqq_mid = qqq.get("20日", "")
    iwm_mid = iwm.get("20日", "")
    tlt_mid = tlt.get("20日", "")

    qqq_desc = "仍強" if qqq_mid in ("強勢", "改善") else "轉弱"
    iwm_desc = "有補漲" if iwm_mid in ("改善", "強勢") else "未接力"
    tlt_desc = "轉強" if tlt_mid in ("強勢", "改善") else "未明顯轉強"

    # 背離檢測
    divergences = detect_divergences(core, theme, macro)
    div_text = ""
    if divergences:
        div_text = " ⚠️ 背離提示：" + "；".join(divergences[:2]) + "。"

    # 資金流向總結
    flow_summary = f"【資金態度】{money_flow['status']}。{money_flow['desc']}"

    macro_headline = (
        f"QQQ{qqq_desc}，IWM{iwm_desc}；TLT{tlt_desc}，整體仍偏風險偏好。{div_text} {flow_summary}"
    )

    # ── 8. 詳細解讀組裝 ──
    core_top2 = get_top_names(core, "板塊", 2)
    theme_top2 = get_top_names(theme, "主題", 2)
    core_top5 = get_top_names(core, "板塊", 5)
    theme_top5 = get_top_names(theme, "主題", 5)

    # 強弱分組
    core_strong = [r for r in core if r.get("20日") in ("強勢", "改善")]
    core_weak = [r for r in core if r.get("20日") in ("弱勢", "偏弱")]
    theme_strong = [r for r in theme if r.get("20日") in ("強勢", "改善")]
    theme_weak = [r for r in theme if r.get("20日") in ("弱勢", "偏弱")]

    # 短線動能
    core_turning = [r for r in core if r.get("5日") in ("轉強", "輪入")]
    theme_turning = [r for r in theme if r.get("5日") in ("轉強", "輪入")]

    # 中線強短線鈍化
    core_fading = [r for r in core if r.get("5日") == "鈍化" and r.get("20日") in ("強勢", "改善")]
    core_fade_names = get_top_names(core_fading, "板塊", 2) or "暫無"

    # 共振（中長線強 + 短線強）
    core_resonant = get_top_names(
        [r for r in core if r.get("20日") in ("強勢", "改善") and r.get("5日") in ("轉強", "輪入")],
        "板塊", 3
    ) or "暫無"
    theme_resonant = get_top_names(
        [r for r in theme if r.get("20日") in ("改善", "強勢") and r.get("5日") in ("轉強", "輪入")],
        "主題", 3
    ) or "暫無"

    # ── 故事線拼接 ──
    parts = []

    # 8.1 盤面定性
    parts.append(
        f"【盤面定性】{regime_desc}。" + "；".join(regime_traits) + "。"
    )

    # 8.2 進攻方向
    parts.append(
        f"【進攻方向】資金最認可的是 {core_top2}，屬於中長線共振方向（{core_resonant}）；"
        f"短線游資則圍繞 {theme_top2} 打游擊（{theme_resonant}），快進快出特徵明顯。"
    )

    # 8.3 風險預警
    parts.append(
        f"【風險預警】{core_fade_names} 雖大趨勢未壞，但短線浮籌較多，回踩 20 日線企穩後再看性價比更稳妥。"
        f"{tone['warning']}。"
    )

    # 8.4 資金流向建議
    parts.append(
        f"【資金策略】{money_flow['advice']}"
    )

    # 8.5 後市推演
    scenarios = build_scenarios(regime, core, macro, money_flow)
    if scenarios:
        parts.append("【後市關鍵觀察】" + " ".join(scenarios))

    # 8.6 專項風險提示
    risk_warning = build_risk_warning(money_flow, core, macro, volume_signals)
    if risk_warning:
        parts.append("⚠️ **專項風險提示**\n" + risk_warning)

    # 8.7 結語
    parts.append(f"策略上宜 {tone['action']}。風險提示：本分析僅反映板塊相對表現與資金輪動跡象，不構成投資建議。")

    interpretation = "\n\n".join(parts)

    # ── 9. 主題分類（供模板）──
    theme_by_category = group_theme_by_category(theme, sectors_cfg)

    return {
        "headline": headline,
        "macro_headline": macro_headline,
        "interpretation": interpretation,
        "theme_by_category": theme_by_category,
    }


# ════════════════════════════════════════════════════════════════
# 測試入口
# ════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    import yaml
    import json

    with (Path(__file__).parent.parent / "config" / "sectors.yaml").open("r", encoding="utf-8") as f:
        sectors_cfg = yaml.safe_load(f)

    with (Path(__file__).parent.parent / "data" / "sample_input.json").open("r", encoding="utf-8") as f:
        test_data = json.load(f)

    result = generate_narrative(test_data, sectors_cfg)
    print(json.dumps(result, ensure_ascii=False, indent=2))