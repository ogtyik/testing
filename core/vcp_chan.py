"""纏論口徑的 VCP 幾何層（2026-12-18）。

為什麼要有這個檔案
------------------
VCP 原本的收縮段是「局部極值（local_extrema, window=3）→ 每個低點配前一個高點」，
高點低點各自獨立挑，噪聲大、同一個回檔會被切成兩段（所以才需要 _group_pullbacks_by_swing_high
去重），而且深度是「swing high 收盤段高 → 局部最低」這種拼湊出來的區間。
纏論的筆（Bi）本身就是「相鄰兩個反向分型之間、至少 min_bi_len 根 K」的轉折，
高低點天然成對、依時間嚴格交替、端點連續，畫在圖上就是使用者說的「波浪線」。

實測（197 檔、10 個月、lookback 80 根）：
  線段（Seg，>=3 筆）在這個窗口內只有 1–4 條（中位 2）——太粗，裝不下 3 段收縮；
  筆（Bi）在同一個窗口有 8–25 條，正好對得上 VCP 的 2–4 次回檔。
所以分工是：
  收縮段  = 向下的筆（bi.dirn == -1），深度 = (筆起點價 - 筆終點價) / 筆起點價；
  上漲段  = 該收縮段之前那一筆向上的筆（逐段的上腿），
            以及形態之前的「段」（Seg, dirn == +1）＝大級別上漲段（prior_advance 的纏論版）。

介面
----
build(df, rules)                      → {'legs': [...], 'n_bi': .., 'n_seg': .., 'params': ..}
pullback_candidates(view, df, rules, recent_offset, n_recent, dd_floors, max_dd)
                                      → 與 vcp.py 的 pullbacks 同 schema 的候選（src='chan'）
advance_segment(view, df, before_pos) → 形態之前最近一條向上線段（含漲幅）
seq_stats(seq)                        → 序列的量能收縮/段數統計（給 detail 與評分用）
bi_path_marks(view, df, start_pos)    → 圖上用的波浪線 path（role='bi'）

所有函數失敗都回空值，呼叫端（vcp.detect_vcp）包 try，壞了不會連坐既有命中。
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import chan_lib

# 預設結構參數：與 scanners/chanlun.py 的 production 口徑一致（min_bi_len=4）。
DEFAULTS = dict(min_bi_len=4, min_seg_bi=3, fractal_mode="strict_both", gap_mode="no_gap",
                merge_features=True, center_promote="log3", expansion="gg_dd")


def _params(rules: dict | None) -> dict:
    r = rules or {}
    P = dict(chan_lib.DEFAULTS)
    P.update({k: v for k, v in DEFAULTS.items() if v is not None})
    for key, ck in (("chan_min_bi_len", "min_bi_len"), ("chan_min_seg_bi", "min_seg_bi"),
                    ("chan_fractal_mode", "fractal_mode"), ("chan_gap_mode", "gap_mode")):
        if r.get(key) not in (None, ""):
            P[ck] = r[key]
    return P


def build(df: pd.DataFrame, rules: dict | None = None, params: dict | None = None) -> dict | None:
    """跑一次纏論結構，把筆整理成「段」的序列（位置用 df 的絕對位置）。"""
    if df is None or len(df) < 60:
        return None
    P = params or _params(rules)
    res = chan_lib.analyze(df, P)
    bis, segs = res["bis"], res["segs"]
    if not bis:
        return None
    vol = df["Volume"].astype(float).to_numpy()
    highs = df["High"].astype(float).to_numpy()
    lows = df["Low"].astype(float).to_numpy()
    # 日期來源：vcp.py 傳進來的 frame 是「RangeIndex + Date 欄」，chanlun 那條路才是 DatetimeIndex
    if "Date" in df.columns:
        _idx = [str(pd.Timestamp(x).date()) for x in df["Date"]]
    else:
        _idx = [str(pd.Timestamp(x).date()) for x in df.index]

    def _d(pos: int) -> str:
        return _idx[max(0, min(int(pos), len(_idx) - 1))]
    legs = []
    for b in bis:
        r0, r1 = int(b.r0), int(b.r1)
        if r1 >= len(df):
            continue
        legs.append({
            "dirn": int(b.dirn), "r0": r0, "r1": r1,
            "d0": _d(r0), "d1": _d(r1),
            "p0": round(float(b.p0), 4), "p1": round(float(b.p1), 4),
            "bars": r1 - r0 + 1,
            "vol": float(np.nanmean(vol[r0:r1 + 1])) if r1 >= r0 else float("nan"),
            "hi": round(float(np.max(highs[r0:r1 + 1])), 4),
            "lo": round(float(np.min(lows[r0:r1 + 1])), 4),
        })
    if not legs:
        return None
    seg_list = []
    for s in segs:
        seg_list.append({"dirn": int(s.dirn), "r0": int(s.r0), "r1": int(s.r1),
                         "sdt": _d(s.r0), "edt": _d(s.r1), "high": round(float(s.high), 4),
                         "low": round(float(s.low), 4), "n_bi": int(s.n_bi),
                         "provisional": bool(getattr(s, "provisional", False))})
    return {"legs": legs, "segs": seg_list, "n_bi": len(legs), "n_seg": len(seg_list),
            "params": P, "dates": res["dates"]}


def _find_leg(view: dict, r1: int) -> dict | None:
    """找出終點在 r1 的筆（二分；筆按 r1 單調）。"""
    legs = view["legs"]
    lo, hi = 0, len(legs) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if legs[mid]["r1"] == r1:
            return legs[mid]
        if legs[mid]["r1"] < r1:
            lo = mid + 1
        else:
            hi = mid - 1
    return None


def pullback_candidates(view: dict, df: pd.DataFrame, rules: dict, recent_offset: int,
                        n_recent: int, dd_floors: list, max_dd: float) -> list[dict]:
    """把「向下的筆」轉成 vcp.py 的 pullback 候選（schema 完全相同，只多 src/chan_* 欄）。

    收縮段＝向下的筆；深度用筆的起點價→終點價（就是那條波浪線的兩端），
    比 swing 口徑乾淨：不會出現「同一個回檔被拆成兩段」或「框比實際回撤還寬」。
    """
    if not view:
        return []
    upleg_min_pct = float(rules.get("upleg_min_gain_pct", 15.0))
    need_upleg = bool(rules.get("upleg"))
    out: list[dict] = []
    rank = 0
    for leg in view["legs"]:
        if leg["dirn"] != -1:
            continue
        if leg["r0"] < recent_offset or leg["r1"] > recent_offset + n_recent - 1:
            continue
        hi_idx = leg["r0"] - recent_offset
        lo_idx = leg["r1"] - recent_offset
        if lo_idx - hi_idx < 2:
            continue
        h_price, l_price = float(leg["p0"]), float(leg["p1"])
        if h_price <= 0 or l_price <= 0 or l_price >= h_price:
            continue
        rank += 1
        dd = (h_price - l_price) / h_price
        floor_dd = float(dd_floors[min(rank - 1, len(dd_floors) - 1)]) if dd_floors else 0.0
        if not (floor_dd <= dd <= max_dd):
            continue
        # 上腿＝這筆之前那一筆（向上）；gain 不夠就記 None（序列第 2 段起會被擋）
        upleg = None
        prev = _find_leg(view, leg["r0"])
        if prev is not None and prev["dirn"] == 1:
            gain = (float(prev["p1"]) / float(prev["p0"]) - 1.0) * 100.0 if prev["p0"] else 0.0
            if (not need_upleg) or gain >= upleg_min_pct - 1e-9:
                upleg = {"low_pos": prev["r0"] - recent_offset, "low_date": prev["d0"],
                         "low_price": round(float(prev["p0"]), 4),
                         "high_date": prev["d1"], "high_price": round(float(prev["p1"]), 4),
                         "bars": prev["bars"], "gain_pct": round(gain, 2),
                         "gain_atr": None, "via": "chan"}
        span_vol = leg["vol"] if np.isfinite(leg["vol"]) else None
        out.append({
            "high_idx": hi_idx, "low_idx": lo_idx,
            "high_price": h_price, "low_price": l_price,
            "drawdown": dd,
            # 2026-12-19 修：r1 是 recent 的相對位置，df.index[r1] 取不到正確日期（RangeIndex → 1970）。
            #   筆本身已帶 d1（收縮段低點日期），直接用它。
            "date": leg["d1"],
            "upleg": upleg,
            "seg_high": float(leg["hi"]), "seg_low": float(leg["lo"]),
            "seg_bars": int(leg["bars"]),
            "fib618_check": None,
            "src": "chan",
            "chan_vol": (round(span_vol, 1) if span_vol else None),
            "chan_vol_ratio_upleg": (round(span_vol / prev["vol"], 3)
                                     if (span_vol and prev is not None and prev.get("vol"))
                                     else None),
            "chan_bars": leg["bars"],
            "chan_d0": leg["d0"], "chan_d1": leg["d1"],
        })
    return out


def merged_pullbacks(view: dict, df: pd.DataFrame, rules: dict, recent_offset: int,
                     n_recent: int, dd_floors: list, max_dd: float) -> list[dict]:
    """把相鄰的「向下筆」合併成**一整段回調**，再轉成 vcp.py 的 pullback 候選。

    為什麼要合併（2026-12-19 使用者）：
      筆是纏論最小的轉折單位，一次回調常常拆成 2–3 條筆（中間只反彈一兩根）。
      直接拿單一筆當收縮段，畫出來的區間只有 5–8 根，使用者看到的是「一個小方框」，
      跟肉眼看到的「從 58 一路跌到 52 那一整段」不是同一件事。
      合併規則（就是纏論「線段」的思路，但用回撤比例當門檻，不硬性要求 3 筆）：
        同一段回調裡的向上筆，只要**沒有收復前段跌幅的 rebound_max 以上**，就視為中繼反彈，
        繼續把回調段往後延；一旦反彈收復超過門檻（結構被打斷），這一段就封閉。

    high_idx/low_idx 是 recent 的相對位置（下游 _date_at / recent.iloc 直接用）；
    回調起點落在 recent 之前時夾到 0，真實高點仍在 high_price，並標 start_extended。
    """
    if not view or not view.get("legs"):
        return []
    rb = float(rules.get("chan_rebound_max", 0.618) or 0.618)
    # 合併段的最長根數：防止「一路陰跌 + 淺反彈」把兩個波段併成一條超長段
    # （實測 WMG 會被併成 100 根／19%，那不是一次回調，是兩段行情）。
    max_bars = int(rules.get("chan_merge_max_bars", 60) or 60)
    upleg_min_pct = float(rules.get("upleg_min_gain_pct", 15.0))
    need_upleg = bool(rules.get("upleg"))
    highs = df["High"].astype(float).to_numpy()
    lows = df["Low"].astype(float).to_numpy()
    vols = df["Volume"].astype(float).to_numpy()

    legs = view["legs"]
    raw: list[dict] = []
    cur = None
    for leg in legs:
        if leg["dirn"] == 1:
            if cur is None:
                continue
            base = float(cur["p0"]) - float(cur["p1"])
            up = ((float(leg["p1"]) - float(cur["p1"])) / base) if base > 0 else 9.0
            cur["last_up"] = round(up, 3)
            if up >= rb:                      # 反彈收復夠多
                # 2026-12-19 使用者：反彈夠深 ≠ 這一段回調結束。
                #   若反彈還沒回到段起點之上（沒創新高），且整段還沒超長，
                #   只當它是這段回調裡的中繼反彈（例：MAIN 08-13→08-18 跌完反彈到 57.56，
                #   仍低於段起點 57.88 → 續延，段才不會被切成 7 根的小段）。
                if (float(leg["p1"]) <= float(cur["p0"])
                        and (int(leg["r1"]) - int(cur["r0"]) + 1) <= max_bars):
                    cur["r1"] = leg["r1"]
                    continue
                raw.append(cur)
                cur = None
            continue
        # 向下筆
        if cur is None:
            cur = {"r0": leg["r0"], "r1": leg["r1"], "p0": float(leg["p0"]),
                   "p1": float(leg["p1"]), "n_bi": 1, "last_up": None,
                   "d0": leg.get("d0")}   # 真實起點日期（r0 可能落在 recent 窗口外）
        elif float(leg["p1"]) < float(cur["p1"]):
            cur["r1"] = leg["r1"]
            cur["p1"] = float(leg["p1"])
            cur["n_bi"] += 1
        else:
            # 2026-12-19 使用者：低點沒破前低 ≠ 回調結束。
            #   震盪式回調常常「一底比一底高、但每次反彈都很淺」（CUZ 07-29→10-19 就是），
            #   舊寫法在這種地方封段，只截到中間一小截，跟肉眼看到的一整段回調對不上。
            #   改成：只要沒超長，就繼續算同一段回調；低點不更新（真正低點仍是 cur['p1']），
            #   只把段尾往後延（後面會再夾回最低點）。
            if (int(leg["r1"]) - int(cur["r0"]) + 1) <= max_bars:
                cur["r1"] = leg["r1"]
                cur["n_bi"] += 1
            else:
                raw.append(cur)
                cur = {"r0": leg["r0"], "r1": leg["r1"], "p0": float(leg["p0"]),
                       "p1": float(leg["p1"]), "n_bi": 1, "last_up": None,
                       "d0": leg.get("d0")}
    if cur is not None:
        raw.append(cur)

    out: list[dict] = []
    rank = 0
    for c in raw:
        r0, r1 = int(c["r0"]), int(c["r1"])
        if r1 < recent_offset or r1 > recent_offset + n_recent - 1:
            continue
        hp, lp = float(c["p0"]), float(c["p1"])
        if hp <= 0 or lp <= 0 or lp >= hp:
            continue
        # 低點必須是「這段回調的最低點」：合併後低點可能不在 r1（例如最後一根反彈），取區間最低
        lo_abs = r0 + int(np.argmin(lows[r0:r1 + 1]))
        r1 = lo_abs if lo_abs >= recent_offset else r1
        lp = float(lows[r1]) if r1 >= recent_offset else lp
        if lp >= hp:
            continue
        rank += 1
        dd = (hp - lp) / hp
        floor_dd = float(dd_floors[min(rank - 1, len(dd_floors) - 1)]) if dd_floors else 0.0
        if not (floor_dd <= dd <= max_dd):
            continue
        start_ext = r0 < recent_offset
        hi_idx = max(0, r0 - recent_offset)
        lo_idx = r1 - recent_offset
        bars = r1 - r0 + 1
        span_vol = float(np.nanmean(vols[r0:r1 + 1]))
        # 上腿：這段回調起點之前那一筆（向上）
        upleg = None
        prev = _find_leg(view, r0)
        if prev is not None and prev["dirn"] == 1:
            gain = (float(prev["p1"]) / float(prev["p0"]) - 1.0) * 100.0 if prev["p0"] else 0.0
            if (not need_upleg) or gain >= upleg_min_pct - 1e-9:
                upleg = {"low_pos": max(0, prev["r0"] - recent_offset), "low_date": prev["d0"],
                         "low_price": round(float(prev["p0"]), 4),
                         "high_date": prev["d1"], "high_price": round(float(prev["p1"]), 4),
                         "bars": prev["bars"], "gain_pct": round(gain, 2),
                         "gain_atr": None, "via": "chan"}
        out.append({
            "high_idx": hi_idx, "low_idx": lo_idx,
            "high_price": round(hp, 4), "low_price": round(lp, 4),
            "drawdown": dd,
            # 2026-12-19 修：原本寫 df.index[r1]，但 vcp.py 傳進來的 frame 是「RangeIndex + Date 欄」，
            #   df.index[r1] 只是整數 → pd.Timestamp(整數) = 1970-01-01，前端「信號日／距今」全錯、
            #   recency 過濾也一併失效（MAIN/DOC/UDR/OHI/MLM/CUZ/SARO 這些走 chan_merged 的全中）。
            "date": (str(pd.Timestamp(df["Date"].iloc[r1]).date())
                     if "Date" in df.columns else df.index[r1]),
            # 真實起點日期：合併段的起點可能落在 recent 窗口之外（hi_idx 被夾到 0），
            # 畫線要用真實日期，否則線會從窗口左緣、卻掛著更早的高價，視覺上會「飄」。
            "start_date_real": c.get("d0"),
            "upleg": upleg,
            "seg_high": round(float(np.max(highs[r0:r1 + 1])), 4),
            "seg_low": round(float(np.min(lows[r0:r1 + 1])), 4),
            "seg_bars": int(bars),
            "fib618_check": None,
            "src": "chan_merged",
            "chan_vol": round(span_vol, 1) if np.isfinite(span_vol) else None,
            "chan_vol_ratio_upleg": (round(span_vol / prev["vol"], 3)
                                     if (np.isfinite(span_vol) and prev is not None and prev.get("vol"))
                                     else None),
            "chan_bars": int(bars),
            "chan_n_bi": int(c["n_bi"]),
            "chan_last_rebound": c.get("last_up"),
            "start_extended": bool(start_ext),
        })
    return out


def advance_segment(view: dict, before_pos: int) -> dict | None:
    """形態起點之前最近的一條「向上線段」＝大級別上漲段（prior_advance 的纏論版）。"""
    if not view:
        return None
    best = None
    for s in view["segs"]:
        if s["dirn"] != 1 or s["r1"] > before_pos:
            continue
        best = s
    if not best:
        return None
    gain = (best["high"] / best["low"] - 1.0) * 100.0 if best["low"] > 0 else None
    return {**best, "gain_pct": (round(gain, 2) if gain is not None else None),
            "bars": best["r1"] - best["r0"] + 1}


def seq_stats(seq: list[dict]) -> dict:
    """序列的量能/幾何統計：每段量 vs 前一段量、vs 自己的上腿量。"""
    vols, ratios, shrink = [], [], []
    for i, p in enumerate(seq):
        v = p.get("chan_vol")
        if v is None:
            vols.append(None)
            continue
        vols.append(v)
        if i == 0:
            ratios.append(p.get("chan_vol_ratio_upleg"))
        else:
            prev = seq[i - 1].get("chan_vol")
            ratios.append(round(v / prev, 3) if prev else None)
            if prev:
                shrink.append(bool(v < prev))
    good = [r for r in ratios if r is not None]
    return {"vols": vols, "vol_ratios": ratios,
            "vol_shrink_all": bool(shrink) and all(shrink) if shrink else False,
            "vol_shrink_n": int(sum(1 for x in shrink if x)), "vol_shrink_of": len(shrink),
            "last_vs_upleg": next((r for r in reversed(ratios) if r is not None), None),
            "ratio_span": (round(max(good) - min(good), 3) if len(good) >= 2 else None)}


def seg_path_marks(view: dict, start_pos: int, label: str = "纏論線段（粗一級）") -> list[dict]:
    """線段層的 polyline（role='seg'）：比筆粗一級，用來標大級別上漲段／下跌段。"""
    if not view:
        return []
    pts = []
    for s in view["segs"]:
        if s["r1"] < start_pos:
            continue
        if not pts:
            pts.append([s["sdt"], s["low"] if s["dirn"] == 1 else s["high"]])
        pts.append([s["edt"], s["high"] if s["dirn"] == 1 else s["low"]])
    if len(pts) < 2:
        return []
    return [{"type": "path", "role": "seg", "pts": pts, "label": label, "color": "seg"}]


def bi_path_marks(view: dict, start_pos: int, label: str = "纏論筆（波浪線）") -> list[dict]:
    """形態窗口內的筆 → 一條 polyline（前端 role='bi'，可跟「纏論筆」複選框一起關）。"""
    if not view:
        return []
    pts = []
    for leg in view["legs"]:
        if leg["r1"] < start_pos:
            continue
        if not pts:
            pts.append([leg["d0"], leg["p0"]])
        pts.append([leg["d1"], leg["p1"]])
    if len(pts) < 2:
        return []
    return [{"type": "path", "role": "bi", "pts": pts, "label": label, "color": "bi"}]
