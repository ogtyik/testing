# -*- coding: utf-8 -*-
"""多週期层（v4.2）：日線級先定趨勢與位置 → 30 分鐘圖搵切入點 → 用「裂口」同
「牛熊證重貨區攻擊方向」兩條輔助線判當日優先方向 → 按各自系統喺 30m 落單，
配合推倉（到 30m 短期前高/前低減半倉 → 剩餘推保本 → 目標價或當日收市了結）。

用戶 2026-11-20 原话拆成五件事，本文件逐条落实；三个硬口径先写死：

1) **数据现实**：30m 只有 Yahoo `^HSI` 一条可靠路（实测 828 根 / 60 个交易日）；
   恒指**期货** 30m 没有免费源（HSI=F / MHI=F 实测皆空），腾讯分钟线本机域名解析失败
   （只当备份）。所以「裂口」与「30m 前高/前低」一律用**现货指数**口径，不与夜期混算。
2) **样本量**：30m 层最多回溯 60 个交易日 ≈ 8 bar/日 ≈ 480 根。任何胜率/点数都必须同时给出
   `n` 与「只有 60 日」的提示；长期统计仍以日線層（900 根）为准，两层并列、不混用。
3) **推倉不是免费的午餐**：同时输出「推倉」与「唔推倉（固定止損/目標）」两组的胜率与累积点数。
   猎人系统 v2.1 的 XAU 量化附录实测：+1R 减半＋推保本把胜率 38.0%→52.0%，但期望值
   只从 −0.071R→−0.011R（仍为负）；在本来已正期望的组里反而**损失** 0.176R/笔。
   所以「胜率高了」可能只是把赢的笔数变多、单笔变小——两组必须一起看。

前视保护：30m 层每一天只能用「该日开盘之前已收盘的日线」决定方向门（严格 date < 当日），
日内第 k 根只能用 bars[0..k]；成交与出场在同一根内冲突时按止损优先（沿用 systems.P 的约定）。
"""
from __future__ import annotations

import copy
from typing import Any, Optional

from . import systems as S
from .systems import CITES, COMPOSITE_NAME, SYSTEM_NAMES, _f, _lvl

MODES = ("推倉", "唔推倉")
NAME30 = "多週期"
AUX_NAME = "輔助層（裂口＋牛熊重貨區）"

# 30m 层的参数：从日線層复制再按分钟级重标（改任何一个都必须同时改 README 与本表注释）
P30_DEFAULTS: dict[str, Any] = {
    "swing_atr": 0.8,          # 30m 的摆动确认门槛（日線用 1.2；分钟级噪声多，收紧幅度、放宽计数）
    "atr_n": 14,
    "entry_valid_bars": 4,     # 挂单有效期：4 根 30m（=2 小时），过了就作废
    "min_live_bars": 60,       # 60 根 30m ≈ 7~8 个交易日才允许出信号（MACD/均线预热）
    "amount_avg_n": 16,        # 「放量」的基准：16 根 30m ≈ 2 个交易日
    "session_bars": 8,         # 港股 09:30–16:00 扣除午休 = 8 根 30m
    "partial_at_pivot": True,  # 減半倉位 = 最近一个**已确认**的 30m 前高/前低
    "partial_floor_atr": 1.0,  # 若无确认摆动点，则用 entry ± 1.0×ATR30 当作减半位
    "breakeven_after_half": True,
    "close_at_session_end": True,
    "aux_gap_min_atr": 0.25,   # 小于这个的开盘裂口当噪音，不进辅助层统计
    "aux_fill_window": 4,      # 判断「先补/测试裂口」的观察窗口（4 根 30m = 2 小时）
}

# 推倉手法的定义（写死，避免每天口径漂移）
PUSH_RULE = ("30m 前高/前低觸及 → 減半倉（實現 0.5 份），止損即刻推到入場價保本；"
             "剩低 0.5 份跟原目標，或收市（16:00）強制了結")
FIXED_RULE = "固定止損/目標（同 10A 嘅三檔位），只加多一條：未觸止損未達目標都要喺 16:00 收市了結"


def clean_30m(raw: list[dict]) -> list[dict]:
    """Yahoo/腾讯 30m → 统一 bar（含 amount 代理）。指数没有成交额，用**成交量**（亿股）代理量能。"""
    out: list[dict] = []
    for b in raw or []:
        o, h, l, c = (_f(b.get("open")), _f(b.get("high")), _f(b.get("low")), _f(b.get("close")))
        if None in (o, h, l, c) or min(o, h, l, c) <= 0 or h < l:
            continue
        v = _f(b.get("volume"))
        out.append({"ts": b.get("ts") or f"{b.get('date')} {b.get('time')}",
                    "date": b.get("date"), "time": b.get("time") or "",
                    "open": o, "high": h, "low": l, "close": c,
                    "volume": v, "amount_yi_hkd": (v / 1e8) if v else None})
    out.sort(key=lambda x: (x["date"] or "", x["time"] or x["ts"] or ""))
    return out


def sessions_of(bars: list[dict]) -> dict[str, list[int]]:
    g: dict[str, list[int]] = {}
    for k, b in enumerate(bars):
        g.setdefault(b["date"], []).append(k)
    return g


def p30_params(overrides: Optional[dict] = None) -> dict:
    """把 systems.P（日線）复制成 30m 版：结构参数不变，尺度参数按分钟级重标。"""
    p = copy.deepcopy(S.P)
    p.update(P30_DEFAULTS)
    p["min_live_bars"] = P30_DEFAULTS["min_live_bars"]
    p["hunter"]["crash_stop_atr"] = p["hunter"]["crash_stop_atr"]      # 尺度无关（ATR 自适应）
    p["hunter"]["max_hold"] = 8          # 日内单：最多 8 根 30m（=1 个交易日）
    p["momentum"]["time_stop"] = 6       # 日内动量：6 根 30m
    p["momentum"]["look"] = 16           # 「20 日新高/新低」→ 16 根 30m（≈2 日）
    p["momentum"]["gap_min_atr"] = 0.15
    # ↓ 以下兩組屬於**已退用系統**（雙均線／VCP）嘅 30m 覆蓋：唔再進入簡報，但保留俾本地回測重開
    p["dual_ma"]["groups"] = (8, 21, 55)     # 日線 20/60/120 → 30m 约 8/21/55 根（半日/一日/两日半）
    p["dual_ma"]["refs"] = (100,)            # SMA200 日 → 100 根 30m ≈ 12 个交易日
    p["dual_ma"]["clock_win"] = 100
    # 時鐘帶年化要用「呢個週期一年有幾多根」，唔可以沿用日線寫死嘅 250：
    # 30m 一年 ≈ 492 日 × 11 根 = 5,412 根。用 250 等於將 30m 斜率當 23 個交易日去年化，五個帶全部失準。
    p["dual_ma"]["ann_bars"] = 5412
    p["dual_ma"]["max_hold"] = 24
    p["vcp"]["ma_fast"], p["vcp"]["ma_slow"] = 8, 40   # 50/200 → 8/40 根
    p["vcp"]["pivot_lb"] = 8
    p["vcp"]["max_hold"] = 16
    p["chan"]["min_bi_len"] = 4            # 笔的最小跨度：分钟级 4 根（老筆在日線是 6 根）
    p["chan"]["max_hold"] = 16
    p["composite"]["votes_min"] = 2      # v4.3：三系統時代 ≥3 即全票，日內幾乎無單 → 用多數票
    p["composite"]["max_hold"] = 8
    if overrides:
        for k, v in overrides.items():
            if isinstance(v, dict) and isinstance(p.get(k), dict):
                p[k].update(v)
            else:
                p[k] = v
    return p


# --------------------------------------------------------------------------
# 日線方向门：每一天只能用「开盘前已收盘」的日线（严格 date < 当日），避免前视
# --------------------------------------------------------------------------
def daily_gate(d_bars: list[dict], d_ctx: S.Ctx, session_dates: list[str]) -> dict[str, dict]:
    """{当日: {系统: 日線判斷}}；日線判斷用 systems.ENGINE，索引 = 该日之前最后一根日线。"""
    d_dates = [b["date"] for b in d_bars]
    out: dict[str, dict] = {}
    for sd in session_dates:
        idx = [k for k, d in enumerate(d_dates) if d < sd]
        if not idx:
            out[sd] = {}
            continue
        j = idx[-1]
        plans = {}
        for nm in SYSTEM_NAMES:
            pl = S.safe_plan(S.ENGINE[nm], d_ctx, j, None, nm)
            if pl:
                plans[nm] = pl
        plans[COMPOSITE_NAME] = S.composite_plan(plans, j, d_ctx)
        plans["_as_of_daily_bar"] = d_dates[j]
        out[sd] = plans
    return out


# --------------------------------------------------------------------------
# 輔助層：裂口 + 牛熊證重貨區攻擊方向
# --------------------------------------------------------------------------
def gap_records(bars: list[dict], sess: dict[str, list[int]], p: dict) -> list[dict]:
    """每个交易日的开盘裂口（現貨口徑：今开 vs 上日收市）与其后走势。

    「上升/下降裂口」在这里＝跳空方向；`filled`＝观察窗内价格回到未跳空前水平（补裂口）；
    `held`＝收市仍站在缺口同一侧（延续）。两者可以同时为 True：先测试缺口再延续。
    """
    order = sorted(sess)
    rec: list[dict] = []
    for n, sd in enumerate(order):
        ks = sess[sd]
        if n == 0:
            continue
        prev_sd = order[n - 1]
        prev_close = bars[sess[prev_sd][-1]]["close"]
        bar0 = bars[ks[0]]
        gap = bar0["open"] - prev_close
        atr = None
        k0 = ks[0]
        if k0 >= p["atr_n"]:
            hi_lo = [max(bars[m]["high"] - bars[m]["low"],
                          abs(bars[m]["high"] - bars[m - 1]["close"]),
                          abs(bars[m]["low"] - bars[m - 1]["close"]))
                     for m in range(k0 - p["atr_n"], k0)]
            atr = sum(hi_lo) / len(hi_lo)
        if not atr or abs(gap) < p["aux_gap_min_atr"] * atr:
            rec.append({"date": sd, "gap": None, "atr": atr, "noise": True})
            continue
        side = "做多" if gap > 0 else "做空"
        w = ks[0] + p["aux_fill_window"] - 1
        w = min(w, ks[-1])
        touched = any((bars[m]["low"] <= prev_close) if gap > 0 else (bars[m]["high"] >= prev_close)
                      for m in range(ks[0], w + 1))
        end_close = bars[ks[-1]]["close"]
        day_move = end_close - bar0["open"]
        rec.append({"date": sd, "gap": round(gap, 1), "side": side, "atr": round(atr, 1),
                    "gap_atr": round(abs(gap) / atr, 2), "prev_close": prev_close,
                    "filled": touched, "fill_then_continue": bool(touched and (day_move > 0) == (gap > 0)),
                    "held": bool((end_close - prev_close > 0) == (gap > 0)),
                    "day_move": round(day_move, 1),
                    # 「跟裂口方向做一日」的账面点数（开盘进、收市出）
                    "points_if_follow": round(day_move if gap > 0 else -day_move, 1)})
    return rec


def cbbc_bias(bands_hist: dict, session_date: str, spot: float) -> Optional[dict]:
    """牛熊證重貨區 → 當日「優先攻擊方向」。

    用**上日（或更早）已披露**嘅檔位快照（恒生係收市後 T+1，天然无前瞻），
    在现货两侧各取街貨最厚嘅 100 點帶，邊一邊離現貨近 → 優先攻擊嗰邊
    （上破殺熊＝向上；回落殺牛＝向下）。距離太遠（>3×当日ATR 概念上）只當背景。
    """
    by = (bands_hist or {}).get("by_date") or {}
    dates = sorted(d for d in by if d < session_date and by[d].get("as_of"))
    if not dates or not spot:
        return None
    d = dates[-1]
    snap = by[d]
    atr_ref = None
    up_best, dn_best = None, None
    for b, v in (snap.get("bear") or []):
        lo = float(str(b).split("-")[0])
        if lo > spot:
            dist = lo - spot
            if up_best is None or dist < up_best[1] or (v or 0) > (up_best[2] or 0):
                up_best = (b, dist, v)
    for b, v in (snap.get("bull") or []):
        hi = float(str(b).split("-")[-1])
        if hi < spot:
            dist = spot - hi
            if dn_best is None or dist < dn_best[1]:
                dn_best = (b, dist, v)
    if not up_best and not dn_best:
        return None
    if up_best and dn_best:
        side, band = ("做多", up_best) if up_best[1] <= dn_best[1] else ("做空", dn_best)
    else:
        side, band = ("做多", up_best) if up_best else ("做空", dn_best)
    return {"as_of": d, "side": side, "band": band[0], "dist_pts": round(band[1], 0),
            "oi": band[2], "other": {"做多": up_best and [up_best[0], round(up_best[1], 0)],
                                     "做空": dn_best and [dn_best[0], round(dn_best[1], 0)]}}


def aux_stats(gaps: list[dict], sess: dict, bars: list[dict], bands_hist: dict,
              gates: dict[str, dict], p: dict) -> dict:
    """輔助層自己都要有账：裂口跟随/補裂口後延續嘅比率，同埋重貨區攻擊方向嘅命中率。"""
    g = [x for x in gaps if x.get("gap")]
    out: dict[str, Any] = {"gap": {"n": len(g)}, "cbbc": {"n": 0}, "combined": {"n": 0}}
    if g:
        out["gap"].update({
            "follow_cum_points": round(sum(x["points_if_follow"] for x in g), 1),
            "follow_win_rate": round(sum(1 for x in g if x["points_if_follow"] > 0) / len(g) * 100, 1),
            "filled_rate": round(sum(1 for x in g if x["filled"]) / len(g) * 100, 1),
            "held_rate": round(sum(1 for x in g if x["held"]) / len(g) * 100, 1),
            "fill_then_continue_rate": round(sum(1 for x in g if x["fill_then_continue"]) / len(g) * 100, 1),
            "after_fill_points": round(sum(x["points_if_follow"] for x in g if x["filled"]), 1),
            "after_fill_n": sum(1 for x in g if x["filled"]),
            "by_gap_atr": {},
        })
        for lo, hi, tag in ((0.25, 0.75, "0.25–0.75×ATR"), (0.75, 1.5, "0.75–1.5×ATR"),
                            (1.5, 99.0, "≥1.5×ATR")):
            sel = [x for x in g if lo <= x["gap_atr"] < hi]
            if sel:
                out["gap"]["by_gap_atr"][tag] = {
                    "n": len(sel),
                    "filled_rate": round(sum(1 for x in sel if x["filled"]) / len(sel) * 100, 1),
                    "held_rate": round(sum(1 for x in sel if x["held"]) / len(sel) * 100, 1),
                    "follow_cum_points": round(sum(x["points_if_follow"] for x in sel), 1)}
    # 牛熊重貨區優先攻擊方向 vs 當日實際
    hits = n = 0
    cum = 0.0
    agree_daily = agree_daily_hits = 0
    for sd, ks in sorted(sess.items()):
        open_px = bars[ks[0]]["open"]
        bz = cbbc_bias(bands_hist, sd, open_px)
        if not bz:
            continue
        n += 1
        day_move = bars[ks[-1]]["close"] - open_px
        pts = day_move if bz["side"] == "做多" else -day_move
        cum += pts
        if pts > 0:
            hits += 1
        dg = (gates.get(sd) or {}).get(COMPOSITE_NAME) or {}
        # 「同向」用日線層嘅**淨表決**（唔係綜合層落單與否）：綜合層要多數票先落單，
        # 喺恒指日線上多數日子都係觀望 → 用佢做對照得 0 個样本，講唔出協同效果。
        net = 0
        for _n5 in SYSTEM_NAMES:
            _s5 = ((gates.get(sd) or {}).get(_n5) or {}).get("side")
            net += 1 if _s5 == "做多" else (-1 if _s5 == "做空" else 0)
        d_side2 = "做多" if net > 0 else ("做空" if net < 0 else None)
        if d_side2:
            agree_daily += 1
            if d_side2 == bz["side"] and pts > 0:
                agree_daily_hits += 1
        bz["session"], bz["points"] = sd, round(pts, 1)
    out["cbbc"] = {"n": n, "hits": hits,
                   "hit_rate": round(hits / n * 100, 1) if n else None,
                   "cum_points": round(cum, 1) if n else None,
                   "with_daily_agree_n": agree_daily, "with_daily_agree_hits": agree_daily_hits,
                   "note": ("用**上日已披露**嘅檔位快照（恒生 T+1），所以無前瞻；"
                            "命中率只講「跟較近嗰邊攻擊方向做一日」，唔係建議持倉")}
    return out


# --------------------------------------------------------------------------
# 30m 层的走前式重放：两种出场模式各跑一遍（同一条信号、同一批成交，只差在出场手法）
# --------------------------------------------------------------------------
def _partial_level(pl: dict, cx: S.Ctx, k: int, p: dict) -> Optional[float]:
    """30m「短期前高/前低」：最近一个已确认的同向摆动极值；没有就用 entry ± 1×ATR30。"""
    up = pl["side"] == "做多"
    pv = cx.pivots(k)
    ent = pl["entry"]
    a = cx.atr_at(k)
    # 地板：減倉位太近（實測 p10 得 3–4 點）會一入場就減倉，造出大量「只赚幾個點」嘅假贏單，
    # 勝率俾呢啲 scratch 推到 70%+。所以減倉位至少要喺 0.6×ATR 之外（唔够遠就改用 1×ATR）。
    floor_pts = max(0.6 * (a or 0), 15.0)
    cand = [x["price"] for x in pv if x["kind"] == ("high" if up else "low")
            and ((x["price"] > ent + floor_pts) if up else (x["price"] < ent - floor_pts))]
    cand.sort(key=lambda x: abs(x - ent))
    if cand and p["partial_at_pivot"]:
        return round(cand[0], 2)
    if a:
        return round(ent + (a if up else -a) * p["partial_floor_atr"], 2)
    return None


def _open_trade(pl: dict, sig_date: str, sig_ts: str, p: dict) -> dict:
    return {"side": pl["side"], "entry": pl["entry"], "stop": pl["stop"], "target": pl["target"],
            "entry_date": sig_date, "entry_ts": sig_ts, "sig_date": sig_date, "sig_ts": sig_ts,
            "bars_held": 0, "sys": pl["sys"], "setup": pl.get("setup"),
            "half_at": pl.get("_half_at"), "halved": False, "stop_now": pl["stop"],
            "booked": 0.0, "rules": pl.get("rules") or []}


def _close_30m(tr: dict, px: float, why: str) -> dict:
    sign = 1.0 if tr["side"] == "做多" else -1.0
    pts = sign * (px - tr["entry"]) + tr["booked"]
    # 「保本出局」要单独计：減半後剩低嘅一半喺入場價止損 → 呢筆只賺咗減半嗰份嘅細價。
    # 如果唔分开，勝率会被一大疊 +2/+7 點嘅 scratch 推高到 80%，读者会以为系统变强。
    scratch = bool(tr["halved"] and abs(sign * (px - tr["entry"])) < max(1.0, abs(tr["entry"]) * 1e-5))
    return {"sys": tr["sys"], "side": tr["side"], "signal_date": tr["sig_date"],
            "signal_ts": tr["sig_ts"], "entry_date": tr["entry_date"], "entry_ts": tr["entry_ts"],
            "entry": round(tr["entry"], 1), "exit": round(px, 1),
            "exit_date": tr["entry_date"], "exit_ts": tr.get("exit_ts"),
            "points": round(pts, 1), "win": pts > 0, "scratch": scratch,
            "half_at": tr.get("half_at"), "booked": round(tr["booked"], 1),
            "bars_held": tr["bars_held"],
            "exit_reason": why, "halved": tr["halved"], "rules": tr["rules"]}


def walk_30m(bars: list[dict], cx: S.Ctx, sess: dict[str, list[int]], gates: dict[str, dict],
             aux_bias: dict[str, Optional[str]], p: dict, mode: str,
             need_aux: bool = False) -> tuple[list[dict], dict[str, int]]:
    """对每个交易日、每套系统只允许一张日内单（同系统不重叠；跨日不持仓）。

    mode="推倉"：到 30m 前高/前低減半倉 + 推保本；mode="唔推倉"：固定止損/目標。
    两种模式的**入场信号完全相同**，只差出场手法 → 差异可直接归因于推倉。
    """
    trades: list[dict] = []
    unfilled = {nm: 0 for nm in SYSTEM_NAMES}
    signals = {nm: 0 for nm in SYSTEM_NAMES}      # 30m 引擎出過幾次同向信號（解釋「得幾多筆」）
    gate_days = {nm: 0 for nm in SYSTEM_NAMES}    # 日線給得出方向的交易日數（出手率上限）
    order = sorted(sess)
    for sd in order:
        ks = sess[sd]
        dg = gates.get(sd) or {}
        if len(ks) < 2:
            continue
        open_bar = ks[0]
        for nm in SYSTEM_NAMES:
            dplan = dg.get(nm) or {}
            d_side = dplan.get("side")
            if d_side not in ("做多", "做空"):
                continue                      # 日線無方向 → 30m 唔做（用戶要求「先睇日線定趨勢」）
            gate_days[nm] += 1
            tr = pend = None
            pend_expire = None
            done_today = False               # 每套系統每個交易日最多一張單（兩組模式 1:1 對照先至有意義）
            for k in range(ks[0], ks[-1] + 1):
                pl = S.safe_plan(S.ENGINE[nm], cx, k, None, nm)
                if pl and pl["side"] == d_side and pl.get("entry"):
                    # 輔助層過濾：裂口/重貨區同日線相反時，用戶要求「輔助判斷當日方向」→ 记录但不强开
                    if need_aux and aux_bias.get(sd) and aux_bias[sd] != d_side:
                        pl = None
                if tr is None and pend is not None:
                    if k > pend_expire:
                        pend = None
                        unfilled[nm] += 1
                    else:
                        f = S.try_fill(pend, cx, k)
                        if f:
                            f["_half_at"] = _partial_level(pend, cx, k, p)
                            tr = _open_trade(f, sd, bars[k]["ts"], p)
                            pend = None
                if tr is None and pend is None and not done_today and pl is not None \
                        and pl["side"] == d_side and pl.get("entry"):
                    pl["_i"] = k
                    signals[nm] += 1
                    pend, pend_expire = pl, k + p["entry_valid_bars"]
                    continue
                if tr is None:
                    continue
                tr["bars_held"] += 1
                b = bars[k]
                up = tr["side"] == "做多"
                sign = 1.0 if up else -1.0
                # 1) 減半倉（只一次）
                if mode == "推倉" and not tr["halved"] and tr["half_at"]:
                    hit = (b["high"] >= tr["half_at"]) if up else (b["low"] <= tr["half_at"])
                    if hit:
                        tr["halved"] = True
                        tr["booked"] += 0.5 * sign * (tr["half_at"] - tr["entry"])
                        if p["breakeven_after_half"]:
                            tr["stop_now"] = tr["entry"]
                # 2) 止損（同 bar 內止損優先於目標 — 沿用日線層同一條保守約定）
                stop_hit = (b["low"] <= tr["stop_now"]) if up else (b["high"] >= tr["stop_now"])
                tgt_hit = (b["high"] >= tr["target"]) if up else (b["low"] <= tr["target"])
                if stop_hit:
                    px = min(tr["stop_now"], b["open"]) if up else max(tr["stop_now"], b["open"])
                    tr["exit_ts"] = b["ts"]
                    trades.append(_close_30m(tr, px, "止損（30m）" + ("，剩餘保本出" if tr["halved"] else "")))
                    tr, done_today = None, True
                    continue
                if tgt_hit and tr is not None:
                    tr["exit_ts"] = b["ts"]
                    trades.append(_close_30m(tr, tr["target"], "達目標（30m）"))
                    tr, done_today = None, True
                    continue
                # 3) 收市強制了結（用戶：「或者當日結束了結」）
                if k == ks[-1] and tr is not None and p["close_at_session_end"]:
                    tr["exit_ts"] = b["ts"]
                    trades.append(_close_30m(tr, b["close"], "收市了結（16:00）"))
                    tr, done_today = None, True
            # 日内单不得跨日留存；未成交嘅挂单也不带到下一日
            if pend is not None:
                unfilled[nm] += 1
    return trades, unfilled, signals, gate_days


# --------------------------------------------------------------------------
# 汇总
# --------------------------------------------------------------------------
def analyze(data: dict, sys_res: Optional[dict] = None) -> dict:
    h30 = (data.get("hsi_30m") or {})
    if h30.get("status") != "ok" or not h30.get("bars"):
        return {"status": "missing", "note": h30.get("note") or "hsi_30m 缺失 → 多週期層跳過",
                "reason": h30.get("reason") or "no_30m_data"}
    bars = clean_30m(h30["bars"])
    hh = data.get("hsi_history") or {}
    d_bars = S.clean_bars(hh.get("HSI_LONG") or hh.get("HSI") or [])
    if len(bars) < P30_DEFAULTS["min_live_bars"] or len(d_bars) < 260:
        return {"status": "degraded",
                "note": (f"30m 只有 {len(bars)} 根 / 日線 {len(d_bars)} 根，未夠預熱 "
                         f"（要 ≥{P30_DEFAULTS['min_live_bars']} 根 30m 與 260 根日線）→ 本期唔出 30m 統計"),
                "sample": {"n_bars": len(bars), "n_daily": len(d_bars)}}
    p = p30_params()
    cx = S.Ctx(bars, p)
    d_cx = S.Ctx(d_bars, S.P)
    sess = sessions_of(bars)
    order = sorted(sess)
    gates = daily_gate(d_bars, d_cx, order)
    gaps = gap_records(bars, sess, p)
    bands_hist = data.get("cbbc_bands_hist") or {}
    aux = aux_stats(gaps, sess, bars, bands_hist, gates, p)
    # 当日（最后一个 session 之后要判断嘅一日 → 用最新已收盘资料出计划）
    bias_by_day: dict[str, Optional[str]] = {}
    for sd in order:
        bz = cbbc_bias(bands_hist, sd, bars[sess[sd][0]]["open"])
        bias_by_day[sd] = (bz or {}).get("side")
    sessions = sorted({b["date"] for b in bars})
    # 跨源互證：30m 最後一根收市 應該 ≈ 同日日線收市（Yahoo/TDX 邊個來源都適用）。
    # 對唔上通常係「時間戳口徑錯一格」或「复權/盤後口徑不同」，呢種錯會直接毁掉缺口與前高前低，
    # 所以寧可標出來，都唔好讓 10D 安靜地錯。
    xchk = {"done": False}
    d_map = {b["date"]: b for b in d_bars}
    last_sd = sessions[-1]
    if last_sd in d_map:
        c30 = bars[sess[last_sd][-1]]["close"]
        cday = d_map[last_sd]["close"]
        diff = c30 - cday
        xchk = {"done": True, "session": last_sd, "close_30m": round(c30, 2), "close_daily": round(cday, 2),
                "diff_pts": round(diff, 2),
                "diff_pct": round(diff / cday * 100, 3) if cday else None,
                "consistent": bool(cday and abs(diff) / cday < 0.003),
                "note": "30m 最後一根收市 vs 同日日線收市（兩個獨立源互證；>0.3% 即口徑可疑）"}
    res: dict[str, Any] = {"status": "ok", "interval_min": int(h30.get("interval_min") or 30),
                           "source": h30.get("source"), "tz": h30.get("tz"),
                           "sample": {"n_bars": len(bars), "n_sessions": len(order),
                                      "first": bars[0]["date"], "last": bars[-1]["date"],
                                      "n_daily_bars": len(d_bars), "xcheck": xchk},
                           "sessions": order[-3:], "params_30m": {
                               "swing_atr": p["swing_atr"], "entry_valid_bars": p["entry_valid_bars"],
                               "dual_ma_groups": p["dual_ma"]["groups"], "vcp_ma": (p["vcp"]["ma_fast"], p["vcp"]["ma_slow"]),
                               "momentum_look": p["momentum"]["look"], "chan_min_bi_len": p["chan"]["min_bi_len"],
                               "max_hold_日内": p["hunter"]["max_hold"]},
                           "gaps": gaps[-8:], "aux": aux, "rules": {"推倉": PUSH_RULE, "唔推倉": FIXED_RULE}}
    per: dict[str, Any] = {}
    for mode in MODES:
        trs, unf, sig, gd = walk_30m(bars, cx, sess, gates, bias_by_day, p, mode)
        for nm in SYSTEM_NAMES:
            sub = [t for t in trs if t["sys"] == nm]
            st = S.stats_of(sub, len(order))
            sc = [t for t in sub if t.get("scratch")]
            real = [t for t in sub if t["win"] and not t.get("scratch")]
            pts = sorted(t["points"] for t in sub)
            slot = per.setdefault(nm, {})
            slot[mode] = {"stats": st, "unfilled": unf.get(nm, 0),
                          "signals_30m": sig.get(nm, 0), "gate_days": gd.get(nm, 0),
                          "recent": sub[-5:],
                          "scratch_n": len(sc),
                          "scratch_rate": round(len(sc) / len(sub) * 100, 1) if sub else None,
                          # 剔走「減半後喺入場價保本出局」嘅 scratch 之後嘅勝率：先至係真贏嘅比例
                          "win_rate_clean": (round(len(real) / (len(sub) - len(sc)) * 100, 1)
                                             if (sub and len(sub) > len(sc)) else None),
                          "median_points": round(pts[len(pts) // 2], 1) if pts else None,
                          "halved_rate": round(sum(1 for t in sub if t.get("halved")) / len(sub) * 100, 1) if sub else None}
    res["systems"] = per
    res["n_trades_total"] = {m: sum((per[nm][m]["stats"] or {}).get("n", 0) for nm in SYSTEM_NAMES)
                             for m in MODES}
    res["n_unfilled_total"] = {m: sum(per[nm][m].get("unfilled", 0) for nm in SYSTEM_NAMES) for m in MODES}
    # 今日计划（下一交易日）：日線方向 + 30m 结构位 + 兩條輔助線
    last_sd = order[-1]
    dg = gates.get(last_sd) or {}
    ks = sess[last_sd]
    piv = cx.pivots(ks[-1])
    day_hi = max(b["high"] for b in bars[ks[0]:ks[-1] + 1])
    day_lo = min(b["low"] for b in bars[ks[0]:ks[-1] + 1])
    a30 = cx.atr_at(ks[-1])
    plans: dict[str, Any] = {}
    for nm in SYSTEM_NAMES:
        pl = (sys_res or {}).get("plans", {}).get(nm) if sys_res else dg.get(nm)
        side = (pl or {}).get("side")
        if side not in ("做多", "做空"):
            plans[nm] = {"side": "觀望", "note": "日線無方向 → 30m 唔開單"}
            continue
        up = side == "做多"
        cand = [x["price"] for x in piv if x["kind"] == ("high" if up else "low")
                and ((x["price"] > (pl.get("entry") or 0)) if up else (x["price"] < (pl.get("entry") or 9e9)))]
        cand.sort(key=lambda x: abs(x - (pl.get("entry") or 0)))
        half = cand[0] if cand else round((pl.get("entry") or day_hi) + ((a30 or 0) if up else -(a30 or 0)), 1)
        plans[nm] = {"side": side, "daily_entry": pl.get("entry"), "daily_stop": pl.get("stop"),
                     "daily_target": pl.get("target"), "rr": pl.get("rr"),
                     "half_at": round(half, 1), "session_hi": round(day_hi, 1), "session_lo": round(day_lo, 1),
                     "atr30": round(a30, 1) if a30 else None,
                     "setup": (dg.get(nm) or {}).get("setup"),
                     "note": (f"30m 減半倉位 = {'30m 前高' if up else '30m 前低'} {half:,.0f}；"
                              f"減半後止損推到入場價保本；剩低跟目標 {(pl.get('target') or 0):,.0f}，"
                              "未達都要 16:00 收市了結")}
    res["today"] = {"session_date_last_done": last_sd, "as_of_daily_bar": dg.get("_as_of_daily_bar"),
                    "systems": plans,
                    "last_gap": gaps[-1] if gaps else None,
                    "cbbc_bias": cbbc_bias(bands_hist, last_sd, bars[ks[0]]["open"]),
                    "spot": bars[ks[-1]]["close"]}
    return res


def digest(res: dict) -> str:
    if not res or res.get("status") != "ok":
        return ""
    per = res.get("systems") or {}
    bits = []
    for nm in SYSTEM_NAMES:
        slot = per.get(nm) or {}
        f, g = slot.get("唔推倉") or {}, slot.get("推倉") or {}
        if not f.get("stats") or f["stats"]["n"] == 0:
            bits.append(f"{nm}=無單")
        else:
            bits.append(f"{nm}={f['stats']['win_rate']}%/{f['stats']['cum_points']:+,.0f}→"
                        f"推倉{g['stats']['win_rate']}%/{g['stats']['cum_points']:+,.0f}")
    return "**30m 層（推倉 vs 唔推倉）：** " + " ｜ ".join(bits)


def table(res: dict, data: dict) -> str:
    if not res or res.get("status") != "ok":
        return (f"\n\n### 10D｜多週期（日線定方向 → 30m 切入）\n\n"
                f"> 本期不可用：{res.get('note') if res else '未計算'}。"
                f"日線層（10A–10C）不受影響。\n")
    out = ["", "### 10D｜多週期執行計劃（日線定趨勢與位置 → 30 分鐘搵切入點 → 減半／保本／收市了結）", ""]
    out.append(f"> 30m 源：{res.get('source')}｜{res.get('tz')}｜{res['sample']['n_bars']} 根 "
               f"{res['interval_min']} 分鐘 bar，覆蓋 {res['sample']['n_sessions']} 個交易日"
               f"（{res['sample']['first']} → {res['sample']['last']}）。"
               f"**30m 只能回溯 60 個交易日**（Yahoo 現貨 intraday 上限；恒指期貨 30m 無免費源），"
               f"所以呢度嘅胜率只係短期記錄，長期統計以 10A 嘅日線層為準。")
    out += ["", "| 系統 | 日線方向 | 日線入場/止損/目標 | 30m 減半倉位（前高/前低） | 減半後 | 剩低目標 | 尾市 |",
            "|---|---|---|---|---|---|---|"]
    for nm in SYSTEM_NAMES:
        t = (res.get("today") or {}).get("systems", {}).get(nm) or {}
        if t.get("side") not in ("做多", "做空"):
            out.append(f"| {nm} | 觀望 | — | — | — | — | — |")
            continue
        out.append(f"| {nm} | {t['side']} | {_lvl(t.get('daily_entry'))} / {_lvl(t.get('daily_stop'))} / "
                   f"{_lvl(t.get('daily_target'))} | {_lvl(t.get('half_at'))} | 止損推到入場價保本 | "
                   f"{_lvl(t.get('daily_target'))} | 16:00 未達都要收市了結 |")
    xc = (res.get("sample") or {}).get("xcheck") or {}
    if xc.get("done"):
        out.append(f"> **跨源互證**：30m 最後一根（{xc.get('session')}）收市 {S._lvl(xc.get('close_30m'))} "
                   f"vs 同日日線收市 {S._lvl(xc.get('close_daily'))} → 差 {S._pts(xc.get('diff_pts'))} 點"
                   f"（{xc.get('diff_pct')}%）→ "
                   + ("**一致**（口徑無錯格）。" if xc.get("consistent")
                      else "**不一致，口徑可疑**（時間戳錯格/复權/盤後口徑不同），本期 30m 結論只作參考。"))
    # 辅助层
    aux = res.get("aux") or {}
    gg, cb = aux.get("gap") or {}, aux.get("cbbc") or {}
    out += ["", "**輔助層（當日優先方向）— 都有自己嘅账：**", ""]
    out.append(f"- **裂口（現貨口徑，非夜期）**：{gg.get('n')} 個有效跳空（門槛 ≥{P30_DEFAULTS['aux_gap_min_atr']}×ATR30）。"
               f"先補/測試裂口比率 **{gg.get('filled_rate')}%**；補完仲延續同一方向 **{gg.get('fill_then_continue_rate')}%**；"
               f"收市仍企喺缺口同一側 **{gg.get('held_rate')}%**；「跟裂口方向做一日」平均統計："
               f"命中率 {gg.get('follow_win_rate')}%／累積 {S._pts(gg.get('follow_cum_points'))} 點。")
    for tag, v in (gg.get("by_gap_atr") or {}).items():
        out.append(f"  - 缺口 {tag}：n={v['n']}，先補 {v['filled_rate']}%，延續 {v['held_rate']}%，"
                   f"跟隨累積 {S._pts(v['follow_cum_points'])} 點")
    out.append(f"- **牛熊證重貨區攻擊方向**（用上日已披露嘅檔位快照，恒生 T+1 → 無前瞻；"
               f"回溯天數由 `CBBC_BAND_DAYS` 決定，本期 {res['sample']['n_sessions']} 日內有快照嘅日子先入样本）："
               f"n={cb.get('n')}，跟「離現貨較近嗰邊」做一日：命中率 **{cb.get('hit_rate')}%**／"
               f"累積 {S._pts(cb.get('cum_points'))} 點。同日線淨表決同向時先至計協同样本：n={cb.get('with_daily_agree_n')}、"
               f"命中 {cb.get('with_daily_agree_hits')}。")
    # 推倉对照
    out += ["", "**推倉手法對照（同一批 30m 信號、同一日最多一張單、只差出場手法；60 日样本）**", ""]
    out.append("| 系統 | 唔推倉：筆/勝率/累積點/期望 | 推倉：筆/勝率/累積點/期望 | 勝率變化 | 期望變化 "
               "| 減半觸發率 | 保本出局 | 剔走保本後嘅勝率 | 點數中位 |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for nm in SYSTEM_NAMES:
        slot = (res.get("systems") or {}).get(nm) or {}
        f, g = slot.get("唔推倉") or {}, slot.get("推倉") or {}
        fs, gs = f.get("stats") or {}, g.get("stats") or {}
        dw = None if (fs.get("win_rate") is None or gs.get("win_rate") is None) else round(gs["win_rate"] - fs["win_rate"], 1)
        de = None if (fs.get("expectancy") is None or gs.get("expectancy") is None) else round(gs["expectancy"] - fs["expectancy"], 1)
        out.append(f"| {nm} | {fs.get('n')}／{S._fmt_pct(fs.get('win_rate'))}／{S._pts(fs.get('cum_points'))}／"
                   f"{S._pts(fs.get('expectancy'))} | {gs.get('n')}／{S._fmt_pct(gs.get('win_rate'))}／"
                   f"{S._pts(gs.get('cum_points'))}／{S._pts(gs.get('expectancy'))} | "
                   f"{('+' if (dw or 0) > 0 else '')}{dw if dw is not None else '—'}pp | "
                   f"{('+' if (de or 0) > 0 else '')}{de if de is not None else '—'} | "
                   f"{S._fmt_pct(g.get('halved_rate'))} | {g.get('scratch_n') if g.get('scratch_n') is not None else '—'}"
                   f"（{S._fmt_pct(g.get('scratch_rate'))}） | {S._fmt_pct(g.get('win_rate_clean'))} "
                   f"| {S._pts(g.get('median_points'))} |")
    out.append("")
    diag = []
    for nm in SYSTEM_NAMES:
        slot = (res.get("systems") or {}).get(nm) or {}
        f = slot.get("唔推倉") or {}
        diag.append(f"{nm}：日線有方向 {f.get('gate_days', 0)}/{res['sample']['n_sessions']} 日 → "
                    f"30m 同向信號 {f.get('signals_30m', 0)} 次 → 掛單未觸發 {f.get('unfilled', 0)} → 成交 {f.get('stats', {}).get('n', 0)} 筆")
    out.append("**點解 30m 層得幾筆（出手率診斷，唔好當「系統冇用」）**：" + "；".join(diag) + "。")
    out.append("")
    out.append("> ⚠️ 睇推倉結果一定要睇埋最後三欄：「減半＋推保本」會造出大量**只賺幾個點嘅保本出局單**，"
               "佢哋會計入「勝率」，令勝率由 30% 變 80% 但每筆期望只剩幾個點——嗰欄唔係系統變強，"
               "係統計口径被出场手法扭曲。「剔走保本後嘅勝率」同「點數中位」先至係实质。"
               "獵人系統 v2.1 嘅 XAU 量化附錄獨立實測同样：+1R 減半＋推保本將胜率 38.0%→52.0%，"
               "但期望值只從 −0.071R→−0.011R（仲係負）；喺本来已正期望嘅組反而蝕 0.176R/筆。")
    return "\n".join(out)


def appendix(res: dict) -> str:
    if not res or res.get("status") != "ok":
        return ""
    lines = ["", "## 附錄：30 分鐘層最近重放單（程式自動統計）", ""]
    lines.append(digest(res) + "\n")
    lines.append(f"> 樣本：{res['sample']['first']} → {res['sample']['last']}"
                 f"（{res['sample']['n_sessions']} 個交易日、{res['sample']['n_bars']} 根 30m）；"
                 "每套系統每個交易日最多一張單；日線無方向當日唔開單；同 bar 止損優先；未計成本。")
    for nm in SYSTEM_NAMES:
        slot = (res.get("systems") or {}).get(nm) or {}
        for mode in MODES:
            rec = (slot.get(mode) or {}).get("recent") or []
            if not rec:
                continue
            lines += ["", f"**{nm}｜{mode}**", ""]
            lines.append("| 信號日 | 方向 | 入場(bar) | 出場(bar) | 點數 | 減半? | 出場原因 |")
            lines.append("|---|---|---|---|---|---|---|")
            for t in rec:
                lines.append(f"| {t['signal_date']} | {t['side']} | {t['entry']:,.0f} "
                             f"| {t['exit']:,.0f} | {S._pts(t['points'])} | {'✓' if t.get('halved') else '—'} "
                             f"| {t['exit_reason']} |")
    return "\n".join(lines)
