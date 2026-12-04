"""core.box_geom — 「真的是箱體」的判定與緊緻化（只影響 marks，不改命中判定／分數）。

為什麼要這層：兩個引擎原本都是「錨點前固定 N 根的高低範圍」直接畫 rect
（pullback：破底前 40 根；head_shoulder：chip 帶前 30 根）。固定窗口在趨勢段上必然
畫出一個很高的「箱體」（FSS 21.5%、SLG 25.5%、TXN 22.0%），使用者判定＝不如不畫。

規則（全部可在 config 調，`box_tighten: false` 可退回舊畫法）：
  1. 在錨點附近搜尋子窗口（長度 box_min_bars..box_search_max_bars、結尾在 anchor±anchor_end_slack）。
  2. 子窗口要同時滿足：
       高低落差 (max(H)-min(L))/mid ≤ box_max_height_pct
       核心帶   (P90(C)-P10(C))/P10   ≤ box_core_max_pct      ← 真正的「緊緻」
       收盤落在 [L,H] 内的比例        ≥ box_contain_min_pct
  3. 合格者取「落差最小、其次較長」的那個窗口 → 用它的日期與高低畫 box。
  4. 找不到 → 回 None → **不畫 box**（寧缺勿濫；支撑/前高前低照樣給）。
"""
from __future__ import annotations

import numpy as np

DEFAULTS = {
    "box_tighten": True,
    "box_min_bars": 15,
    "box_search_max_bars": 45,
    "box_max_height_pct": 10.0,
    "box_core_max_pct": 7.0,
    "box_contain_min_pct": 80.0,
    "box_anchor_end_slack": 3,
    "box_end_lookback": 60,
    "box_max_drift_ratio": 0.45,
    "box_max_break_bars": 2,
    "box_break_tol_pct": 2.0,
    "box_max_slope_ratio": 0.5,     # 回歸斜率×根數 ÷ 框高：>0.5 就是趨勢段（下降浪）不是箱體
    "box_min_touches_each": 2,      # 上沿、下沿各自至少要被觸及的次數
}


def _p(a, q):
    return float(np.percentile(a, q)) if len(a) else float("nan")


def measure(H, L, C, a, b):
    """窗口 [a,b]（含）的箱體度量。回 dict 或 None。"""
    if b < a or b < 0:
        return None
    h = np.asarray(H[a:b + 1], dtype=float)
    l = np.asarray(L[a:b + 1], dtype=float)
    c = np.asarray(C[a:b + 1], dtype=float)
    if not (np.isfinite(h).all() and np.isfinite(l).all() and np.isfinite(c).all()):
        return None
    hi, lo = float(h.max()), float(l.min())
    mid = (hi + lo) / 2.0
    if mid <= 0 or hi <= lo:
        return None
    p10, p90 = _p(c, 10), _p(c, 90)
    if p10 <= 0:
        return None
    contain = 100.0 * float(np.sum((c >= lo) & (c <= hi))) / len(c)
    drift = abs(float(c[-1]) - float(c[0]))
    # 「是不是橫的」：窗口内收盤的線性回歸斜率×根數 ÷ 框高。
    #   下降浪/上升浪（FSS 那種台階式下跌）→ 比值≈1；真箱體≈0～0.3。
    #   端點差 drift_ratio 會被「先跌後弹」的窗口蒙混，回歸斜率較穩。
    x = np.arange(len(c), dtype=float)
    try:
        slope = float(np.polyfit(x, c, 1)[0])
    except Exception:
        slope = 0.0
    slope_ratio = abs(slope) * (len(c) - 1) / (hi - lo) if hi > lo else 9.9
    # 觸邊次數：收盤貼到上/下沿（±0.75×窗口 ATR14 近似）的根數——真箱體會被反覆觸及。
    #   上下沿要**各自**有觸及，才擋得掉只反复碰單側的通道（下降通道只碰下沿）。
    tr = np.maximum(h - l, np.maximum(np.abs(h - np.roll(c, 1)), np.abs(l - np.roll(c, 1))))
    tr[0] = h[0] - l[0]
    atr = float(np.nanmean(tr[1:])) if len(tr) > 1 else float("nan")
    near = 0.75 * atr if np.isfinite(atr) and atr > 0 else (hi - lo) * 0.15
    t_bot = int(np.sum(np.abs(c - lo) <= near))
    t_top = int(np.sum(np.abs(c - hi) <= near))
    return {"a": int(a), "b": int(b), "bars": int(b - a + 1), "lo": lo, "hi": hi,
            "height_pct": round((hi - lo) / mid * 100.0, 2),
            "core_pct": round((p90 - p10) / p10 * 100.0, 2),
            "contain_pct": round(contain, 1),
            "touches": t_top + t_bot, "touches_top": t_top, "touches_bottom": t_bot,
            "slope_ratio": round(slope_ratio, 2),
            "drift_ratio": round(drift / (hi - lo), 2) if hi > lo else 9.9}


def _broken_side(C, lo, hi, start, end, dirn, tol_pct):
    """箱體形成之後到 anchor 之間，價格把箱體「破掉且沒收回來」的最長連續根數。

    dirn='support' 看跌破下沿；'resistance' 看突破上沿；'any' 兩者取較長。
    """
    if end < start:
        return 0
    c = np.asarray(C[start:end + 1], dtype=float)
    down = c < lo * (1.0 - tol_pct / 100.0)
    up = c > hi * (1.0 + tol_pct / 100.0)
    def longest(mask):
        best = cur = 0
        for v in mask:
            cur = cur + 1 if v else 0
            best = max(best, cur)
        return best
    if dirn == "support":
        return longest(down)
    if dirn == "resistance":
        return longest(up)
    return max(longest(down), longest(up))


def tight_box(H, L, C, anchor_idx, cfg=None, search_start=None, dirn="support"):
    """回傳合格的緊緻箱 dict，或 None（不該畫 box）。

    anchor_idx: 錨點（pullback 用破底日前一根；head_shoulder 用 chip 帶錨點日 index）。
    search_start: 允許的最早起點（不給就用 anchor-search_max_bars）。
    """
    cfg = cfg or {}
    if not bool(cfg.get("box_tighten", DEFAULTS["box_tighten"])):
        return None                      # None 代表「不干預」，呼叫端沿用舊幾何
    n_min = int(cfg.get("box_min_bars", DEFAULTS["box_min_bars"]))
    n_max = int(cfg.get("box_search_max_bars", DEFAULTS["box_search_max_bars"]))
    max_h = float(cfg.get("box_max_height_pct", DEFAULTS["box_max_height_pct"]))
    max_core = float(cfg.get("box_core_max_pct", DEFAULTS["box_core_max_pct"]))
    min_cont = float(cfg.get("box_contain_min_pct", DEFAULTS["box_contain_min_pct"]))
    slack = int(cfg.get("box_anchor_end_slack", DEFAULTS["box_anchor_end_slack"]))
    end_back = int(cfg.get("box_end_lookback", 60))        # 箱體可以整個落在錨點之前（支撑區常在左邊）
    max_drift = float(cfg.get("box_max_drift_ratio", 0.45))
    n = len(C)
    anchor = min(int(anchor_idx), n - 1)
    first = max(0, anchor - (n_max + end_back)) if search_start is None else max(0, int(search_start))
    best = None
    for end in range(max(first + n_min - 1, anchor - end_back), min(anchor + slack, n - 1) + 1):
        for length in range(n_min, n_max + 1):
            start = end - length + 1
            if start < first:
                continue
            m = measure(H, L, C, start, end)
            if m is None:
                continue
            need_total = int(cfg.get("box_min_touches", 3))
            need_each = int(cfg.get("box_min_touches_each", 2)) if need_total > 0 else 0
            # ↑ 觸邊要求只適用於「用上下沿定義的橫盤箱」（pullback）。head_shoulder 的
            #   籌碼密集帶是成交量聚集（CRUS 9-16~10-06 收盤一次都不觸邊、EVR 只觸上沿），
            #   用觸邊去卡會把真密集帶也趕掉，所以那边把 box_min_touches 設 0 即可整體豁免。
            side_t = m["touches_bottom"] if dirn == "support" else m["touches_top"]
            if (m["height_pct"] > max_h or m["core_pct"] > max_core
                    or m["contain_pct"] < min_cont or m["drift_ratio"] > max_drift
                    or m["slope_ratio"] > float(cfg.get("box_max_slope_ratio", 0.5))
                    or m["touches"] < need_total
                    or min(m["touches_top"], m["touches_bottom"]) < need_each
                    or side_t < need_each):
                continue
            brk = _broken_side(C, m["lo"], m["hi"], end + 1, anchor,
                               dirn, float(cfg.get("box_break_tol_pct", 2.0)))
            if brk > int(cfg.get("box_max_break_bars", 2)):
                continue      # 箱體之後被破掉且沒收回來 → 已失效，不算箱體
            m["break_runs"] = brk
            key = (round(m["height_pct"] + m["core_pct"], 2), -m["bars"])   # 越緊緻越好，其次越長
            if best is None or key < best["_key"]:
                m["_key"] = key
                best = m
    if best is not None:
        best.pop("_key", None)
    return best
