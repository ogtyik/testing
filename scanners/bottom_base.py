"""scanners.bottom_base — 第 6 引擎：底部橫盤（歷史相對低點 base）買點。

使用者口徑（2026-12-05）：
  【課】股價要在歷史相對低點位置——曾經從歷史高點跌過 ≥70%（避免「半山腰」整理）。
  【課】橫盤時間可用勾選框選：≥3 個月／≥6 個月／≥1 年（scan_config.yaml → bottom_base.duration_tiers）。
  【課】base 越長越好。
  【課】若盤整期間出現「破底翻」更好（加分＋標記； occurring 當日＝信號①）。
  【課】橫盤區間必須緊湊穩定——不能把持續下跌或持續上升的股票誤判為橫盤。
  【課】四種信號狀態（任一成立即進榜；優先序 ①>③>②>④；每股最多一條）：
    ① 破底翻出現的當下（跌破前低 → N 根內收盤翻回區間內，翻回日＝最後一根 K）
    ② 站上中軸（(區間上緣+下緣)/2）且 收盤 ≥ 20 天前收盤
    ③ 剛突破盤整區間（最後 breakout_recency_bars 根內首次收盤越過區間上緣）
    ④ 在區間上緣壓力下方小範圍盤整、等待突破（觀測狀態：收盤在中軸之上、區間上緣之下）

口徑說明（【未】＝我定的工程數字，全部可在 config 調）：
  - 「歷史高點」＝5y 切片內最高 High（2026-12-05 加深：worker 下載深度取各掃描器
    週期最大值，bottom_base 拿 5y；跌幅關否則只看得到 2 年內的頂，2 年前重挫、
    其後一直在低檔打底的長底部股會被誤擋）。上市未滿約一年的股票不进池
    （MIN_BARS=250），所以「歷史」實際口徑是「5 年內歷史」。
  - 橫盤判定雙保險：① 兩側包絡（High/Low）區間高度/中值 ≤ max_range_pct（兩指針找最長合格窗）；
    ② 核心帶（收盤 P90−P10）、回歸斜率比、端點漂移比、上下緣觸碰次數——四道結構關，
    把「單邊趨勢」「寬幅震盪」擋在門外（【課】不能誤判下跌/上升股）。
  - 破底翻＝盤整窗內「跌破截至當時的前低 → false_breakout_reclaim_bars 根內收盤收復前低」。
    緩跌股會一直创新低但收不回來 → 不算破底翻（【未】）。
  - 信號③「剛突破」用「箱體上緣」＝橫盤窗內收盤的 95 分位判定：突破幅度不大時，
    窗的包絡可能把尾端幾根突破 K（或跌勢段尾巴）一併框進去，若用包絡上緣，它就成了
    突破日高點本身、收盤永遠越不過 → ③ 永不成立（2026-12-05 修正）。
    ② 則放寬「≥20 天前股價＋站上中軸」即可，突破超過 recency 根仍站穩者歸②（③只收「剛」突破）。
  - 方向一律「做多」（CONTRACT §3；看板方向勾選框是 做多/做空，寫 long 會整列消失）。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SCANNER = "bottom_base"
DEFAULT_PERIOD = "5y"            # 要吃整段 5y 切片才看得到「歷史高點」與 70% 跌幅（2026-12-05 加深）
MIN_BARS = 250                   # 【未】約一年；不足者沒有「歷史低點」的判斷本錢

# ---------------- 預設參數（【未】＝工程數字，config 可覆蓋）----------------
MIN_DROP_FROM_HIGH_PCT = 70.0    # 【課】曾經從歷史高點跌 ≥70%
LOW_POSITION_MAX = 0.35          # 【未】現價须在 5 年區間（高–低）的下緣 35% 以內（防半山腰）
MAX_RANGE_PCT = 30.0             # 【課】橫盤「不要太寬」：包絡高度/中值 ≤30%
CORE_MAX_PCT = 18.0              # 【未】核心帶（收盤 P90−P10）/P10 ≤18%（緊湊）
MAX_SLOPE_RATIO = 0.5            # 【課】|回歸斜率|×根數/區間高度 ≤0.5（防單邊趋势）
MAX_DRIFT_RATIO = 0.45           # 【未】|末收−首收|/區間高度 ≤0.45（防單邊漂移）
MIN_TOUCHES_EACH = 2             # 【未】上/下緣（±0.75×ATR14）各至少被收盤碰 2 次（真「盤整」）
TOUCH_ATR_MULT = 0.75            # 【未】觸碰判定tolerance＝0.75×ATR14
MIN_BASE_BARS = 63               # 【課】3 個月 ≈63 個交易日（duration_tiers 的最小檔下限）
MAX_WINDOW_BARS = 1250           # 【未】橫盤窗最長根數（2026-12-05：5y 切片全長；包絡≤30% 會自然收窄）
ZONE_END_GRACE = 15              # 【未】橫盤區允許在最後 N 根之前結束（突破後 K 線不屬於盤整區）
BREAKOUT_RECENCY_BARS = 5        # 【課】信號③「剛突破」＝最後 N 根內首次收盤越過區間上緣
RECLAIM_BARS = 10                # 【課】破底翻：跌破前低後 N 根內收盤收復才算「翻」
FALSE_BREAK_TOL = 0.002          # 【未】跌破前低的 tolerance（0.2%；防浮動誤報）
WATCH_PROXIMITY_ATR = 3.0        # 【未】信號④：收盤距區間上緣 ≤3×ATR14（真的「貼著壓力」）
PRICE_LAG_BARS = 20              # 【課】信號②：收盤 ≥ 20 天前收盤
STOP_ATR_MULT = 0.5              # 【未】止損＝區間下緣 −0.5×ATR14
TARGET_EXT = 1.618               # 【未】第二目標＝區間高度×1.618 量度漲幅
MONTH_BARS = 21                  # 【未】一個月 ≈21 個交易日
TIER_MONTHS = {"m3": 3, "m6": 6, "m12": 12}   # 勾選框三檔：≥3月/≥6月/≥1年


def _flag(v, default: bool) -> bool:
    if v is None:
        return bool(default)
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return bool(v)
    return str(v).strip().lower() not in ("0", "off", "no", "false", "")


def _dstr(idx, pos: int):
    try:
        v = idx[pos]
        return v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else str(v)[:10]
    except Exception:
        return None


def _slope_of(seg: np.ndarray) -> float:
    if len(seg) < 2:
        return 0.0
    x = np.arange(len(seg), dtype=float)
    try:
        return float(np.polyfit(x, seg, 1)[0])
    except Exception:
        return 0.0


# ============================================================
# 橫盤區偵測
# ============================================================

def _structure_ok(s: int, e: int, highs, lows, closes, atr_last: float, cfg: dict):
    """對候選窗 [s,e] 做四道結構關：斜率比／端點漂移／核心帶／上下緣觸碰。回傳 (ok, info)。"""
    seg = closes[s:e + 1]
    seg_hi = float(highs[s:e + 1].max())
    seg_lo = float(lows[s:e + 1].min())
    span = max(seg_hi - seg_lo, 1e-9)
    mid = (seg_hi + seg_lo) / 2.0
    range_pct = span / mid * 100.0 if mid > 0 else 999.0
    # ① 斜率比：|slope|×(根數−1)/高度 —— 單邊趨勢會超標【課】
    slope = _slope_of(seg)
    slope_ratio = abs(slope) * (len(seg) - 1) / span
    max_slope_ratio = float(cfg.get("max_slope_ratio", MAX_SLOPE_RATIO))
    # ② 端點漂移比【未】
    drift_ratio = abs(float(seg[-1]) - float(seg[0])) / span
    max_drift_ratio = float(cfg.get("max_drift_ratio", MAX_DRIFT_RATIO))
    # ③ 核心帶（P90−P10）【未】
    p10, p90 = np.percentile(seg, [10, 90])
    core_pct = float((p90 - p10) / p10 * 100.0) if p10 > 0 else 999.0
    core_max_pct = float(cfg.get("core_max_pct", CORE_MAX_PCT))
    # ④ 上下緣觸碰次數【未】
    tol = TOUCH_ATR_MULT * atr_last
    upper_touch = int(np.sum(seg >= seg_hi - tol))
    lower_touch = int(np.sum(seg <= seg_lo + tol))
    min_touch = int(cfg.get("min_touches_each", MIN_TOUCHES_EACH))
    info = {"range_pct": round(range_pct, 2), "slope_ratio": round(slope_ratio, 3),
            "drift_ratio": round(drift_ratio, 3), "core_pct": round(core_pct, 2),
            "upper_touch": upper_touch, "lower_touch": lower_touch}
    if slope_ratio > max_slope_ratio:
        return False, info
    if drift_ratio > max_drift_ratio:
        return False, info
    if core_pct > core_max_pct:
        return False, info
    if upper_touch < min_touch or lower_touch < min_touch:
        return False, info
    return True, info


def _find_zone(highs, lows, closes, atr_last: float, cfg: dict, e_lo: int, e_hi: int):
    """兩指針掃描：對每個收盤日 e ∈ [e_lo, e_hi]，找「結束於 e」的最長合格窗。
    回傳 (bars, e, s, info) 或 None。區間高度隨窗變長單調不減 → 可提前 break。"""
    n = len(closes)
    tiers_cfg = cfg.get("duration_tiers") or {}
    enabled_tiers = [m for k, m in TIER_MONTHS.items() if _flag(tiers_cfg.get(k), True)]
    min_months = min(enabled_tiers) if enabled_tiers else 3
    min_bars = max(int(cfg.get("min_base_bars", MIN_BASE_BARS)), int(round(min_months * MONTH_BARS)))
    max_range_pct = float(cfg.get("max_range_pct", MAX_RANGE_PCT))
    max_window = min(int(cfg.get("max_window_bars", MAX_WINDOW_BARS)), n)
    shrink_cap = int(cfg.get("shrink_cap", 260))     # 【未】縮窗重試上限（效能保險絲）

    best = None   # (bars, e, s, info)
    for e in range(e_hi, e_lo - 1, -1):
        if e + 1 < min_bars:
            break
        run_hi, run_lo, s = float(highs[e]), float(lows[e]), e
        while s - 1 >= 0 and (e - s + 1) < max_window:
            nh = max(run_hi, float(highs[s - 1]))
            nl = min(run_lo, float(lows[s - 1]))
            mid = (nh + nl) / 2.0
            if mid <= 0 or (nh - nl) / mid * 100.0 > max_range_pct:
                break
            run_hi, run_lo = nh, nl
            s -= 1
        if e - s + 1 < min_bars:
            continue
        s2, tries = s, 0
        while s2 <= e and tries < shrink_cap:
            bars = e - s2 + 1
            if bars < min_bars:
                break
            ok, info = _structure_ok(s2, e, highs, lows, closes, atr_last, cfg)
            if ok:
                cand = (bars, e, s2, info)
                if best is None or cand[0] > best[0] or (cand[0] == best[0] and cand[1] > best[1]):
                    best = cand
                break
            s2 += 1
            tries += 1
    return best


def _mk_zone(cand, highs, lows, cfg: dict):
    """(bars,e,s,info) → 區間 dict（日期由呼叫端填，需 idx）。"""
    bars, e, s, info = cand
    seg_hi = float(highs[s:e + 1].max())
    seg_lo = float(lows[s:e + 1].min())
    mid = (seg_hi + seg_lo) / 2.0
    return {"s": s, "e": e, "bars": bars, "months": round(bars / MONTH_BARS, 1),
            "high": round(seg_hi, 4), "low": round(seg_lo, 4), "mid": round(mid, 4),
            "height_pct": info["range_pct"], "info": info,
            "start_date": None, "end_date": None,
            "tiers_met": {k: (bars / MONTH_BARS) >= m for k, m in TIER_MONTHS.items()}}


def _find_base(highs, lows, closes, atr_last: float, cfg: dict):
    """找最長合格橫盤窗（結束日在最後 ZONE_END_GRACE 根內）。可能回傳 None。

    注意：突破幅度不大時，包絡可能把尾端幾根「突破 K 線」（或跌勢段尾巴）一併框進去——
    所以信號③「剛突破」不用包絡上緣 zone_hi 判定（突破日的高點自己就成了上緣、
    收盤永遠越不過它），改用「箱體上緣」＝窗內收盤的 95 分位（對尾端突破 K 與
    跌勢尾巴robust）（2026-12-05 修正）。
    """
    n = len(closes)
    grace = int(cfg.get("zone_end_grace", ZONE_END_GRACE))
    best = _find_zone(highs, lows, closes, atr_last, cfg, max(0, n - 1 - grace), n - 1)
    return _mk_zone(best, highs, lows, cfg) if best else None


# ============================================================
# 破底翻偵測（盤整窗內）
# ============================================================

def _find_false_breakouts(s: int, e: int, highs, lows, closes, idx, reclaim_bars: int):
    """盤整窗內「跌破截至當時的前低 → reclaim_bars 根內收盤收復」的事件序列。

    緩跌股一直创新低但收不回來 → 不成事件【未】。回傳 list（依時間序）。
    """
    events = []
    run_low = float(lows[s])
    i = s + 1
    while i <= e:
        li = float(lows[i])
        if li < run_low * (1.0 - FALSE_BREAK_TOL):
            brk_low = run_low
            j = i + 1
            jj = min(i + int(reclaim_bars), e)
            while j <= jj:
                if float(closes[j]) >= brk_low - 1e-9:
                    events.append({"break_pos": int(i), "reclaim_pos": int(j),
                                   "break_date": _dstr(idx, i), "reclaim_date": _dstr(idx, j),
                                   "break_low": round(brk_low, 4), "bars_to_reclaim": int(j - i)})
                    break
                j += 1
            run_low = li
        i += 1
    return events


# ============================================================
# 主入口
# ============================================================

def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict | None = None) -> list:
    """回傳 hit list（0–1 條）。cfg＝scan_config.yaml 的 scanners.bottom_base 段。"""
    cfg = cfg or {}
    if df is None or len(df) < MIN_BARS:
        return []
    d = df.dropna(subset=["Open", "High", "Low", "Close"])
    if len(d) < MIN_BARS:
        return []
    n = len(d)
    idx = d.index
    highs = d["High"].astype(float).to_numpy()
    lows = d["Low"].astype(float).to_numpy()
    closes = d["Close"].astype(float).to_numpy()
    price = float(closes[-1])
    if price <= 0:
        return []

    # ATR14（tolerance／止損用）
    prev_close = np.concatenate([[closes[0]], closes[:-1]])
    tr = np.maximum(highs - lows, np.maximum(np.abs(highs - prev_close), np.abs(lows - prev_close)))
    if n < 15:
        return []
    atr_last = float(np.mean(tr[-14:]))
    if not np.isfinite(atr_last) or atr_last <= 0:
        return []

    # ---- 歷史高點／跌幅／低檔位置（【課】≥70% 跌幅＋防半山腰）----
    min_drop = float(cfg.get("min_drop_from_high_pct", MIN_DROP_FROM_HIGH_PCT))
    hist_hi_pos = int(np.argmax(highs))
    hist_lo_pos = int(np.argmin(lows))
    hist_high = float(highs[hist_hi_pos])
    hist_low = float(lows[hist_lo_pos])
    if hist_high <= 0 or hist_high - hist_low <= 0:
        return []
    drop_from_high_pct = (hist_high - hist_low) / hist_high * 100.0
    if drop_from_high_pct < min_drop - 1e-9:
        return []                                  # 没跌过 70% → 不是「歷史相對低點」
    range_pos = (price - hist_low) / (hist_high - hist_low)
    low_pos_max = float(cfg.get("low_position_max", LOW_POSITION_MAX))
    if range_pos > low_pos_max + 1e-9:
        return []                                  # 現價在半山腰（2 年區間中上部）

    # ---- 橫盤區（最長合格窗）----
    base = _find_base(highs, lows, closes, atr_last, cfg)
    if not base:
        return []
    base["start_date"] = _dstr(idx, base["s"])
    base["end_date"] = _dstr(idx, base["e"])

    # ---- 四種信號狀態判定（優先序 ①>③>②>④）【課】----
    reclaim_bars = int(cfg.get("false_breakout_reclaim_bars", RECLAIM_BARS))
    fb_base = _find_false_breakouts(base["s"], base["e"], highs, lows, closes, idx, reclaim_bars)
    recency = int(cfg.get("breakout_recency_bars", BREAKOUT_RECENCY_BARS))
    prev20 = float(closes[-1 - PRICE_LAG_BARS]) if n > PRICE_LAG_BARS else None

    state = None
    signal_date = None
    zone = base
    fb_events = fb_base
    streak = 0
    # ① 破底翻當日：最後一個事件的收復日＝最後一根 K
    if fb_base and fb_base[-1]["reclaim_pos"] == n - 1:
        state = "破底翻當日"
        signal_date = fb_base[-1]["reclaim_date"]
    else:
        # ③ 剛突破盤整區：對「箱體上緣」＝窗內收盤 95 分位判定。不用包絡上緣——
        #    突破不大時包絡可能把尾端幾根突破 K（或跌勢段尾巴）一起框進去，
        #    包絡上緣就成了突破日高點、收盤永遠越不過 → ③ 永不成立（2026-12-05 修正）。
        body_hi = float(np.percentile(closes[base["s"]:base["e"] + 1], 95.0))
        k = n - 1
        k_min = max(0, n - 1 - 60)
        while k >= k_min and float(closes[k]) > body_hi + 1e-9:
            streak += 1
            k -= 1
        if 1 <= streak <= recency:
            state = "剛突破盤整區"
            signal_date = _dstr(idx, n - streak)     # 連續突破段的第一根＝首次越過日
    if state is None:
        zone_mid_b = base["mid"]
        zone_hi_b = base["high"]
        if price > zone_mid_b + 1e-9 and prev20 is not None and price >= prev20:
            # ② 站上中軸且 ≥20 天前股價（含突破超過 recency 根仍站穩者——③只收「剛」突破）
            state = "中軸突破"
            signal_date = _dstr(idx, n - 1)
        else:
            # ④ 上緣壓力下方小範圍盤整、等待突破（觀測狀態）
            prox = float(cfg.get("watch_proximity_atr", WATCH_PROXIMITY_ATR))
            if zone_mid_b - 1e-9 <= price < zone_hi_b and (zone_hi_b - price) <= prox * atr_last:
                state = "觀測中待突破"
                signal_date = _dstr(idx, n - 1)
    if state is None:
        return []          # 區間下緣附近盤整且無任何信號 → 不進榜

    s, e = zone["s"], zone["e"]
    zone_lo, zone_hi, zone_mid = zone["low"], zone["high"], zone["mid"]
    height = zone_hi - zone_lo

    # ---- 計分（base 越長越好【課】；各分量【未】）----
    months = zone["months"]
    sc_duration = min(30.0, months * 2.5)
    sc_depth = 6.0 + min(9.0, max(0.0, drop_from_high_pct - min_drop) * 0.45)
    sc_tight = max(0.0, min(15.0, (float(cfg.get("max_range_pct", MAX_RANGE_PCT)) - zone["height_pct"]) * 0.75))
    sc_pos = max(0.0, (1.0 - min(range_pos, 1.0))) * 10.0
    sc_fb = 10.0 if fb_events else 0.0
    sc_state = {"破底翻當日": 15.0, "剛突破盤整區": 12.0, "中軸突破": 8.0, "觀測中待突破": 4.0}[state]
    vol_ratio = None
    sc_vol = 0.0
    if "Volume" in d.columns and zone["bars"] >= 80:
        vols = d["Volume"].astype(float).to_numpy()
        v_recent = float(vols[e - 19:e + 1].mean())
        v_prior = float(vols[max(s, e - 79):e - 19].mean())
        if v_prior > 0:
            vol_ratio = round(v_recent / v_prior, 3)
            if vol_ratio <= 0.6:
                sc_vol = 10.0
            elif vol_ratio <= 0.8:
                sc_vol = 6.0
    score = round(min(100.0, sc_duration + sc_depth + sc_tight + sc_pos + sc_fb + sc_state + sc_vol), 1)

    # ---- 水位／圖上標記 ----
    stop = round(zone_lo - float(cfg.get("stop_atr_mult", STOP_ATR_MULT)) * atr_last, 4)
    target = round(zone_hi + height, 4)                       # 量度漲幅＝區間高度
    target_ext = round(zone_hi + height * float(cfg.get("target_ext", TARGET_EXT)), 4)
    levels = {"support": zone_lo, "resistance": zone_hi, "mid_axis": zone_mid,
              "stop": stop, "target": target, "target_ext": target_ext,
              "hist_high": round(hist_high, 4),
              "risk_reward": round((target - price) / max(price - stop, 1e-9), 2) if price > stop else None}
    marks = [
        {"type": "rect", "role": "base", "d1": zone["start_date"], "d2": zone["end_date"],
         "p1": zone_lo, "p2": zone_hi,
         "label": (f"底部橫盤區｜{zone['start_date']}→{zone['end_date']}"
                   f"（{zone['bars']}根≈{months}個月）｜高度 {zone['height_pct']}%"
                   f"｜高 {zone_hi:.2f} 低 {zone_lo:.2f}"),
         "color": "structure"},
        {"type": "hline", "role": "mid_axis", "p": zone_mid, "d1": None, "d2": None,
         "label": f"中軸 {zone_mid:.2f}", "color": "note", "dash": True},
        {"type": "hline", "role": "resistance", "p": zone_hi, "d1": zone["start_date"], "d2": None,
         "label": f"區間上緣（壓力）{zone_hi:.2f}", "color": "resist", "dash": False},
        {"type": "hline", "role": "support", "p": zone_lo, "d1": zone["start_date"], "d2": None,
         "label": f"區間下緣（支撐）{zone_lo:.2f}", "color": "support", "dash": False},
        {"type": "point", "role": "hist_high", "d": _dstr(idx, hist_hi_pos), "p": round(hist_high, 4),
         "label": f"2年高點 {hist_high:.2f}（最大跌幅 −{drop_from_high_pct:.1f}%）",
         "shape": "dot", "color": "note"},
        {"type": "point", "role": "hist_low", "d": _dstr(idx, hist_lo_pos), "p": round(hist_low, 4),
         "label": f"2年低點 {hist_low:.2f}", "shape": "dot", "color": "note"},
    ]
    for ev in fb_events:
        marks.append({"type": "point", "role": "false_breakout", "d": ev["break_date"],
                      "p": ev["break_low"], "label": f"破底 {ev['break_low']:.2f}",
                      "shape": "dot", "color": "note"})
        _rl = {"type": "point", "role": "false_breakout_reclaim", "d": ev["reclaim_date"],
               "label": "破底翻收復", "shape": "dot",
               "color": "trigger" if (state == "破底翻當日" and ev["reclaim_pos"] == n - 1) else "note"}
        marks.append(_rl)
    if signal_date:
        marks.append({"type": "vline", "d": signal_date, "label": f"信號：{state}", "color": "trigger"})
    marks.append({"type": "hline", "role": "stop", "p": stop, "d1": signal_date, "d2": None,
                  "label": f"止損 {stop:.2f}", "color": "risk", "dash": True})
    marks.append({"type": "hline", "role": "target", "p": target, "d1": signal_date, "d2": None,
                  "label": f"目標（量度）{target:.2f}", "color": "target", "dash": True})

    last_date = _dstr(idx, n - 1)
    detail = {
        "scanner": SCANNER, "state": state, "direction": "做多",
        "base": {"start_date": zone["start_date"], "end_date": zone["end_date"],
                 "bars": zone["bars"], "months": months, "low": zone_lo, "high": zone_hi,
                 "mid": zone_mid, "height_pct": zone["height_pct"],
                 "duration_tiers_met": zone["tiers_met"], "structure": zone["info"]},
        "breakout_streak_bars": streak if state == "剛突破盤整區" else None,
        "hist_high": {"price": round(hist_high, 4), "date": _dstr(idx, hist_hi_pos)},
        "hist_low": {"price": round(hist_low, 4), "date": _dstr(idx, hist_lo_pos)},
        "drop_from_high_pct": round(drop_from_high_pct, 1),
        "range_pos_in_2y": round(range_pos, 3),
        "false_breakouts": fb_events,
        "false_breakout_bonus": bool(fb_events),
        "vol_ratio_recent_vs_prior": vol_ratio,
        "price": round(price, 4), "price_20d_ago": round(prev20, 4) if prev20 else None,
        "atr14": round(atr_last, 4),
        "score_parts": {"duration": round(sc_duration, 1), "depth": round(sc_depth, 1),
                        "tightness": round(sc_tight, 1), "low_position": round(sc_pos, 1),
                        "false_breakout": sc_fb, "signal_state": sc_state, "volume_dry": sc_vol},
        "as_of_date": last_date,
    }
    hit = {
        "symbol": symbol, "scanner": SCANNER,
        "pattern": f"底部橫盤·{state}",
        "direction": "做多", "score": score,
        "date": last_date, "price": round(price, 4),
        "event_date": signal_date or last_date,
        "confirm_date": last_date,
        "trigger_date": signal_date or last_date,
        "pullback_date": zone["start_date"],     # dedup key 用（combine）
        "stage": state, "stage_label": f"底部橫盤·{state}",
        "detail": detail, "marks": marks, "levels": levels,
    }
    return [hit]


def get_list_filters() -> dict:
    """榜單門檻在 scan_symbol 內已完成（跌幅/位置/橫盤結構都是硬門檻）；這裡回 {}。"""
    return {}