# core/wave_lib.py — 波浪資訊層（2026-12-07 使用者核准採用：雙計數一致門＋wave_stage＋浪完成警戒）
# 規格來源：longbridge-technical references/elliott.md（zigzag 5% → 五浪鐵律 → fib 軟驗證 → ABC）
# 只產「資訊欄位」：不改任何掃描器的命中數／排序／过滤。
#   wave_stage ：wave3_advance / wave5_late / abc_corrective / impulse_old / unconfirmed
#   wave_agreed：5% 與 10% 雙 zigzag 閾值結論是否一致（實測：一致組 forward win 66.7%/+3.40%
#                vs 不一致組 52.0%/−0.27%，US 日線 262 hits）→ 一致才給 stage，否則 unconfirmed
#   wave_alert ：wave5_late → 「浪完成警戒」（實測 US win 14.3%/−6.37%；黃金60m post_impulse
#                win 10.3%/−1.57%）；abc_corrective → 「觀察」（win 42.5%/med −0.70%）
from __future__ import annotations

import numpy as np


def zigzag(h, l, c, pct):
    """Extremum zigzag：同向腿取極值，收盤反向超過 pct 才確認樞軸。"""
    h = np.asarray(h, dtype=float)
    l = np.asarray(l, dtype=float)
    c = np.asarray(c, dtype=float)
    piv = [(0, h[0], "H")]
    dirn = 1
    ext_i, ext_p = 0, h[0]
    for i in range(1, len(h)):
        if dirn == 1:
            if h[i] > ext_p:
                ext_i, ext_p = i, h[i]
            elif c[i] < ext_p * (1 - pct):
                piv.append((ext_i, ext_p, "H"))
                dirn = -1
                ext_i, ext_p = i, l[i]
        else:
            if l[i] < ext_p:
                ext_i, ext_p = i, l[i]
            elif c[i] > ext_p * (1 + pct):
                piv.append((ext_i, ext_p, "L"))
                dirn = 1
                ext_i, ext_p = i, h[i]
    piv.append((ext_i, ext_p, "H" if dirn == 1 else "L"))
    return piv


def match_impulse(piv):
    """最近一個符合鐵律的五浪結構（L,H,L,H,L,H）：波2不破波1起點、波4不疊波1、波3非最短。
    回傳 dict（含 i5/p0..p5/fib 軟驗證分 score）或 None。"""
    if len(piv) < 6:
        return None
    for end in range(len(piv), 5, -1):
        p6 = piv[end-6:end]
        if [t for _, _, t in p6] != ["L", "H", "L", "H", "L", "H"]:
            continue
        (i0, p0, _), (i1, p1, _), (i2, p2, _), (i3, p3, _), (i4, p4, _), (i5, p5, _) = p6
        w1, w2, w3, w4, w5 = p1-p0, p1-p2, p3-p2, p3-p4, p5-p4
        if p2 <= p0:
            continue
        if p4 <= p1:
            continue
        if min(w1, w2, w3, w4, w5) == w3:
            continue
        fib2 = w2/w1 if w1 > 0 else None
        fib3 = w3/w1 if w1 > 0 else None
        fib4 = w4/w3 if w3 > 0 else None
        fib5 = w5/w1 if w1 > 0 else None
        score = sum([fib2 is not None and 0.23 <= fib2 <= 0.77,
                     fib3 is not None and fib3 >= 1.4,
                     fib4 is not None and 0.09 <= fib4 <= 0.53,
                     fib5 is not None and abs(fib5-1.0) <= 0.3])
        return dict(i5=i5, p0=p0, p1=p1, p2=p2, p3=p3, p4=p4, p5=p5, score=score)
    return None


def abc_match(piv, imp):
    """imp 之後 ≥3 樞軸匹配 ABC：B 回撤 0.30–0.86×A（spec 0.382–0.786 放寬容差）、C≈A±25%。"""
    seq = [p for p in piv if p[0] > imp["i5"]]
    if len(seq) < 3:
        return False
    a0 = imp["p5"]
    a1 = seq[0][1]
    b_hi = seq[1][1]
    c_lo = seq[2][1]
    if a0 - a1 <= 0:
        return False
    retr = (a0-b_hi)/(a0-a1)
    return 0.30 <= retr <= 0.86 and abs(c_lo-a1)/a1 <= 0.25


def _stage_at(piv, c, pct):
    n = len(c)
    imp = match_impulse(piv)
    if imp is None:
        seq = piv[-4:]
        if len(seq) == 4 and [t for _, _, t in seq] == ["L", "H", "L", "H"]:
            (i0, p0, _), (i1, p1, _), (i2, p2, _), (i3, p3, _) = seq
            w3 = p3-p2
            if p2 > p0 and c[-1] < p3 and c[-1] > p1 and (n-1-i3) <= 12:
                return "wave3_advance"
        return "unconfirmed"
    if abc_match(piv, imp):
        return "abc_corrective"
    if (n-1-imp["i5"]) <= 6:
        return "wave5_late"
    return "impulse_old"


def wave_layer(h, l, c, direction="long"):
    """雙閾值（5%/10%）各跑一次；結論一致才採信 stage，否則 unconfirmed（agreed=False）。
    direction="short"：價格序列鏡像（高/低互換取負）後跑同一套五浪匹配——下跌 impulse 的
    「浪完成」＝空單 move 成熟，語意與多頭對稱。2026-12-08 雲端複核 MINOR：原本 long-only
    matching 會讓做空 hits 系統性 unconfirmed。
    回傳 dict(stage, stage5, stage10, agreed, alert, piv5, piv10)。"""
    if str(direction).lower() in ("short", "做空"):
        mh = [-x for x in l]          # 鏡像後的「高」＝原低取負
        ml = [-x for x in h]          # 鏡像後的「低」＝原高取負
        mc = [-x for x in c]
        h, l, c = mh, ml, mc
    piv5 = zigzag(h, l, c, 0.05)
    piv10 = zigzag(h, l, c, 0.10)
    s5 = _stage_at(piv5, c, 0.05)
    s10 = _stage_at(piv10, c, 0.10)
    agreed = (s5 == s10)
    stage = s5 if agreed else "unconfirmed"
    if stage == "wave5_late":
        alert = "浪完成警戒"
    elif stage == "abc_corrective":
        alert = "調整觀察"
    else:
        alert = ""
    return dict(stage=stage, stage5=s5, stage10=s10, agreed=agreed, alert=alert, piv5=piv5, piv10=piv10)