#!/usr/bin/env python3
"""
line_scan.py — 「双线楔形尖端」扫描器（v2，按用户 6 个真实案例重建）

为什么要有这个文件：
  shelf_scan (v1/A/B/C) 只实现了「水平平台线 + 踩线收回」这一种触发。
  但把用户的 6 个真实截图逐根核对后，触发分两类：
    A. 底部水平线回踩         —— BTC(18.8K)、TSLA 第一个圈(159.10 线)
    B. 下降趋势线末端（楔尖）  —— HOOD、P、MRNA、棉花、TSLA 第二个圈   ← v1 完全没有这一类
  两类共同点：箱体 = 下边界(水平线，由 2+ 个主要低点) + 上边界(下降或平的线，由 2+ 个主要高点)，
  圆圈 = 最近一次触碰其中一条线、且收盘守住有利一侧的那根 K；下边界下方 = 止损。

本模块复用 shelf_scan / us_pattern_scan 的全部取数与辅助函数，只重写判定。
参数全部用 ATR 倍数（真实案例里水平线两脚价差可达 3~5%，固定百分比带会全漏）。
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import us_pattern_scan as base          # noqa: E402  取数/股票池/通用工具
import shelf_scan as v1                 # noqa: E402  ATR、不截断拐点、图表、CSV


# --------------------------------------------------------------------------
# 参数
# --------------------------------------------------------------------------
BOX_LOOKBACK = 130            # 箱体回看根数
PIVOT_WINDOW = 3              # 分形左右确认根数
PIVOT_PROMINENCE_ATR = 1.3    # 主要拐点的最小幅度（ATR 倍数），过滤小反弹
MIN_LINE_TOUCHES = 2          # 一条线至少要被 2 个主要拐点定义（用户 6 例都是 2~3 点画线）
TOUCH_ATR = 1.2               # 主要拐点算「碰这条线」的容差
LINE_AT_TRIGGER_ATR = 3.0     # 候选线必须穿过「最近触发处」价位带（从触发反推线）
CEILING_WICK_ATR = 2.0        # 上边界允许的越线（近端）：楔形上方的反弹上影穿越下降线很常见（TSLA 04-29 实测越线 2.1ATR）
FLOOR_WICK_ATR = 0.5          # 下边界允许影线小幅下穿
FLOOR_CLOSE_BREAK = 4         # 收盘连续跌破下边界超过几根 → 箱体失效

TRIGGER_RECENT_WITHIN = 6     # 触发 bar 必须落在最新 N 根内
TRIGGER_LOOKBACK = 10         # 找触发 bar 的回看
TRIGGER_ON_ATR = 1.2          # 最低价进入 线 ± 该 ATR 倍数
# ---- 支撑「区域」（筹码密集区 + 画线水平融合，允许 overshoot）----
ZP_LOOKBACK = 90              # 筹码分布回看根数
ZP_BINS = 24                  # 价格分档数
ZP_TOP_WEIGHT = 0.45          # 取权重合计前 45% 的价格档作为密集区
ZP_HALF_LIFE_DAYS = 20        # 时间衰减半衰期（越近的成交权重越高）
ZONE_UP_ATR = 1.0             # 支撑带上沿高出锚点
OVERSHOOT_ATR = 1.5           # 允许刺穿带下沿的深度（overshoot），须在规定时间内收回
ZONE_VP_EXTRA_ATR = 3.0       # 筹码密集区最多还能把带下沿往下放宽多少 ATR
TRIGGER_THROUGH_ATR = 2.2     # 允许刺穿线多深
RECLAIM_WINDOW = 4            # 刺穿后几根内必须收回
MIN_PRIOR_TOUCHES = 1         # 触发之前，这条线至少要已被碰过 1 次（证明是「线」不是噪音）
MIN_LINE_SPAN_BARS = 25       # 定义这条线的两个拐点至少要相隔
MIN_BARS = 90                 # 最短历史根数（本地只有 89 行存档时可调低做回放）
MIN_LINE_SPAN_SHORT = 15      # 若这条线有 ≥3 次触碰，可放宽到 15 根（短线画线也成立）
MIN_TOUCHES_FOR_SHORT_SPAN = 3
# ---- 锚点新鲜度（关键修正）----
# 之前「任意两个摆动高点都能定线」，导致下降线用 4~8 个月前的锚点、线跑到远离现价的位置
# （实测：HOOD 圈处下降线算出 44.25，实际约 73；MRNA 算出 -3.30）。
# 用户画下降线用的是**最近的几个下降低点 + 楔尖那一次触碰**，所以锚点必须新鲜。
CEIL_ANCHOR_WINDOW = 90       # 下降上边界锚点只取最近 N 根内的摆动高点
CEIL_RECENT_ANCHOR = 20       # 且至少一个锚点落在最近 N 根内（= 楔尖本身）
FLOOR_ANCHOR_WINDOW = 130
FLOOR_RECENT_ANCHOR = 25
RECENT_TOUCH_BARS = 12      # 边界线最近 N 根内必须被碰过（楔尖正在起效），否则判为过期线
CEIL_CAP_WINDOW = 60          # 「下降线盖住高点」只在最近 N 根上检查
CEIL_UPPER_ANCHOR_RECENT = 25  # 下降线的第二个锚点(楔尖)必须落在最近 N 根内
CEIL_REF_WINDOW = 40        # 判断下降线是否在现价附近所用的回看根数

MIN_TRIGGER_PRICE = 0.0       # （保留位）
CONVERGE_MAX_ATR = 3.0        # 两线交叉后还允许多远（ATR 倍数）；小幅交叉=三角尖端，大幅交叉=箱体已破坏
SCORE_BASE = 50.0
MM_TARGETS = (0.272, 0.618, 1.0)


def _line_at(line, idx):
    if isinstance(line, dict):
        return line['m'] * idx + line['b']
    m, b = line
    return m * idx + b


def leg_points(df: pd.DataFrame, lookback: int, atr: float):
    """把窗口切成「摆动腿(leg)」，取每条腿的极值端点作为画线锚点。

    这就是人用趋势线工具的方式：线连的是腿的转折点（swing high / swing low）。
    之前用「分形极值 + 显著度」当锚点会漏掉用户实际画的那些线（HOOD 的 70→74 递升低点线
    就是典型：那几个低点显著度不够，但它们是 leg 的端点）。"""
    d = df.tail(lookback).reset_index(drop=True)
    n = len(d)
    if n < 20:
        return [], [], d
    closes = d['Close'].to_numpy(dtype=float)
    lows = d['Low'].to_numpy(dtype=float)
    highs = d['High'].to_numpy(dtype=float)
    min_leg = max(3.0, 1.2 * atr)
    piv_idx, piv_val, piv_kind = [0], [float(closes[0])], ['S']
    last_idx, last_val, last_kind = 0, float(closes[0]), 'S'
    run_hi, run_hi_i = float(highs[0]), 0
    run_lo, run_lo_i = float(lows[0]), 0
    for i in range(1, n):
        if float(highs[i]) > run_hi:
            run_hi, run_hi_i = float(highs[i]), i
        if float(lows[i]) < run_lo:
            run_lo, run_lo_i = float(lows[i]), i
        if last_kind != 'H' and run_hi - last_val >= min_leg:
            if run_lo_i > last_idx and run_lo < last_val:
                piv_idx.append(run_lo_i); piv_val.append(run_lo); piv_kind.append('L')
            last_idx, last_val, last_kind = run_hi_i, run_hi, 'H'
            piv_idx.append(last_idx); piv_val.append(last_val); piv_kind.append(last_kind)
            run_lo, run_lo_i = float(lows[run_hi_i]), run_hi_i
        elif last_kind != 'L' and last_val - run_lo >= min_leg:
            if run_hi_i > last_idx and run_hi > last_val:
                piv_idx.append(run_hi_i); piv_val.append(run_hi); piv_kind.append('H')
            last_idx, last_val, last_kind = run_lo_i, run_lo, 'L'
            piv_idx.append(last_idx); piv_val.append(last_val); piv_kind.append(last_kind)
            run_hi, run_hi_i = float(highs[run_lo_i]), run_lo_i
    highs_pts = [(i, v) for i, v, k in zip(piv_idx, piv_val, piv_kind) if k == 'H']
    lows_pts = [(i, v) for i, v, k in zip(piv_idx, piv_val, piv_kind) if k == 'L']

    # 补锚点：腿端点会漏掉「腿内部的小转折点」（HOOD 5 月的 74.25/73.18 就是这种）。
    # 把窗口内所有局部极值（window=2）也纳入，最后统一去重。
    for i in range(2, n - 2):
        if lows[i] == min(lows[i - 2:i + 3]) and lows[i] < lows[i - 1] and lows[i] <= lows[i + 1]:
            lows_pts.append((i, float(lows[i])))
        if highs[i] == max(highs[i - 2:i + 3]) and highs[i] > highs[i - 1] and highs[i] >= highs[i + 1]:
            highs_pts.append((i, float(highs[i])))

    def dedup(pts):
        seen = {}
        for i, v in pts:
            if i not in seen or abs(seen[i] - v) < 1e-9:
                seen[i] = float(v)
        return sorted(seen.items())
    return dedup(highs_pts), dedup(lows_pts), d


def find_lines(df: pd.DataFrame, bullish: bool = True, anchor_idx: int | None = None) -> dict | None:
    """在 BOX_LOOKBACK 窗口内找箱体上下边界（锚点来自 leg_points）。

    bullish=True：下边界=支撑线（swing lows），上边界=下降/平的高点线（swing highs）。
    返回 {'floors':[候选线...], 'ceil_options':[候选线...], 'floor':最优, 'ceil':最优, ...} 或 None。
    """
    sdf = df.tail(BOX_LOOKBACK).reset_index(drop=True)
    n = len(sdf)
    if n < 60:
        return None
    atr = v1.atr_of(sdf, 20)
    if atr <= 0:
        return None
    hi = sdf['High'].to_numpy(dtype=float)
    lo = sdf['Low'].to_numpy(dtype=float)
    closes = sdf['Close'].to_numpy(dtype=float)
    high_pts, low_pts, _ = leg_points(df, BOX_LOOKBACK, atr)
    if not bullish:                    # 做空镜像：阻力水平线取 swing highs，下边界取 swing lows
        high_pts, low_pts = low_pts, high_pts
    if len(low_pts) < MIN_LINE_TOUCHES:
        return None

    def scan_line(points, kind, anchor_idx=None):
        """kind='support'（支撑）/'resist'（阻力）。返回按分数排序的候选线列表。

        anchor_idx：若给定，则只接受**穿过该处价位带**的线（±LINE_AT_TRIGGER_ATR×ATR）。
        这是「从触发反推线」：用户画的那条线，一定是价格最近真的踩到的那条，
        而不是窗口里碰得到的点最多的那条（后者常常是 10 美元之外的远古地板）。"""
        out = []
        wick = FLOOR_WICK_ATR if kind == 'support' else CEILING_WICK_ATR
        aw = FLOOR_ANCHOR_WINDOW if kind == 'support' else CEIL_ANCHOR_WINDOW
        recent_lim = FLOOR_RECENT_ANCHOR if kind == 'support' else CEIL_RECENT_ANCHOR
        points = [p for p in points if p[0] >= n - aw]
        if not any(p[0] >= n - recent_lim for p in points):
            return out
        # 下降上边界重写：用户连的是**最近的下降低高(lower-high)对**，
        # 所以定线的第二个锚点必须落在最近 CEIL_UPPER_ANCHOR_RECENT 根内（=楔尖那一次），
        # 且线必须仍然「盖住」近期高点（在近期最高价之下太远的线不是那条下降线，而是地板）。
        upper_anchor_min = n - CEIL_UPPER_ANCHOR_RECENT
        hi_recent_min = float(hi[max(0, n - CEIL_REF_WINDOW):].min())
        hi_recent_max = float(hi[max(0, n - CEIL_REF_WINDOW):].max())
        for a in range(len(points)):
            for b in range(a + 1, len(points)):
                (i1, p1), (i2, p2) = points[a], points[b]
                if kind == 'resist' and i2 < upper_anchor_min:
                    continue
                span0 = i2 - i1
                m = (p2 - p1) / (i2 - i1)
                # 上边界必须下降或平（用户 6 例里 4 例的圈就在下降线上）。
                # 下边界允许「递升低点」线（手绘图1/图3 与 HOOD 都是 rising lows），
                # 但不能太陡——太陡=跟着跌势下移的滑动支撑，不是箱体。
                if kind == 'resist' and m > 0.02 * atr:
                    continue
                if kind == 'support' and not (-0.20 * atr <= m <= 0.50 * atr):
                    continue
                mm, bb = m, p1 - m * i1
                vals = np.array([mm * i + bb for i in range(n)])
                lv_now = float(vals[n - 1])      # 这条线在窗口末端（=今天）的位置
                if anchor_idx is not None:
                    # 用触发端的极值（支撑用最低价、阻力用最高价）来判断线是否穿过触发带
                    ref = float(lo[anchor_idx]) if kind == 'support' else float(hi[anchor_idx])
                    if abs(vals[anchor_idx] - ref) > LINE_AT_TRIGGER_ATR * atr:
                        continue
                touches = [(i, p) for i, p in points if abs(p - (mm * i + bb)) <= TOUCH_ATR * atr]
                if len(touches) < MIN_LINE_TOUCHES:
                    continue
                if span0 < MIN_LINE_SPAN_BARS and len(touches) < MIN_TOUCHES_FOR_SHORT_SPAN:
                    continue
                if span0 < MIN_LINE_SPAN_SHORT:
                    continue
                last_touch = touches[-1][0]
                # 硬门槛：这条线**最近必须被碰过**（=楔尖/正在起效的边界）。
                # 只靠「所有高点 ≤ 线+容差」拦不住旧高点定出的低线：那条线在窗口末端
                # 仍高于近期低点，所以位置类约束全都通过（TSLA 实测 147.88 vs 用户 217）。
                if (n - 1) - last_touch > RECENT_TOUCH_BARS:
                    continue
                if kind == 'support':
                    # 关键修正：不再要求「所有低点都在线上方」。用户会画在递升低点上，
                    # 而线下方本来就有更早的深底/假摔低点。改用微信任两项纪律：
                    #   (1) 线下方最深的 K 线不能太深；(2) 大部分 K 线不得深在线下方；
                    #   (3) 收盘连续破线不得过多根。
                    if float((vals - lo).max()) > 1.8 * atr:
                        continue
                    if float(np.mean(lo < vals - 0.6 * atr)) > 0.35:
                        continue
                    streak = worst = 0
                    for i in range(n):
                        below = closes[i] < (mm * i + bb)
                        streak = streak + 1 if below else 0
                        worst = max(worst, streak)
                    if worst > FLOOR_CLOSE_BREAK:
                        continue
                else:
                    # 「盖住高点」只能在**最近 CEIL_CAP_WINDOW 根**上量：箱体回看 130 根的左端
                    # 往往是上一段行情的高点（TSLA 实测 268.9），任何一条 2024 年的下降线都盖不住它
                    # → 用整窗口量会让下降线候选恒为 0（实测 22 条候选 100% 被此约束杀掉）。
                    cap_lo = max(0, n - CEIL_CAP_WINDOW)
                    if float((hi[cap_lo:] - vals[cap_lo:]).max()) > wick * atr:
                        continue
                    # 线必须还在近期价格带附近：太低=地板，太高=悬空（不是用户那条下降线）。
                    # 下界用近期收盘最低（不是近期最高价最低），因为楔尖常出现在回落段。
                    if lv_now < float(closes[max(0, n - CEIL_REF_WINDOW):].min()) - 1.5 * atr:
                        continue
                    if lv_now > hi_recent_max + 2.5 * atr:
                        continue
                score = (len(touches) * 2.0 + (last_touch - (n - 1)) * 0.25
                         - min(3.0, abs(mm) / max(atr, 1e-9) * 1.5))
                if kind == 'resist':
                    # 偏好：(1) 第二个锚点越近越好（楔尖）；(2) 线在窗口末端越贴近近期价格越好
                    score += max(0.0, 6.0 - (n - 1 - i2) * 0.35)
                    score += max(0.0, 6.0 - abs(lv_now - float(closes[n - 1])) / atr * 1.2)
                out.append({'m': mm, 'b': bb, 'touches': touches, 'last_touch': last_touch,
                            'span': touches[-1][0] - touches[0][0], 'score': score})
        out.sort(key=lambda x: x['score'], reverse=True)
        return out

    # 从触发反推：下边界候选必须穿过「最近一根」的收盘价位带
    anchor = (n - 1) if anchor_idx is None else min(max(anchor_idx, 0), n - 1)
    floors = scan_line(low_pts, 'support', anchor)
    ceils = scan_line(high_pts, 'resist', None)
    if not floors:
        return None
    off = len(df) - n
    return {'floors': floors, 'ceil_options': ceils or [], 'floor': floors[0],
            'ceil': (ceils[0] if ceils else None), 'atr': atr, 'offset': off, 'n': n,
            'pivot_highs': [(off + i, p) for i, p in high_pts],
            'pivot_lows': [(off + i, p) for i, p in low_pts]}


def volume_profile_zone(df: pd.DataFrame, idx: int, lookback: int = ZP_LOOKBACK,
                        bins: int = ZP_BINS, top_w: float = ZP_TOP_WEIGHT,
                        flip: bool = False):
    """筹码密集区（成交量按价格分档，带时间半衰期）。返回 None 表示无有效分布（如成交量缺失）。

    用途：回调支撑不是某一个具体价位，而是**一段密集区**。把这条带和画线水平融合成
    「支撑区」，触发只要落在区内即可；价格 overshoot 刺穿区下沿也允许，只要规定根数内收回。
    复用 v1 的半衰期权重逻辑思路（半衰期 20 交易日），这里取权重前 top_w 的价格档。

    flip=True（做空镜像：retest_scan 在上下翻转的帧上调它，价格全为负）：分档、取权重前
    top_w 档、lo/hi/mid 的几何在纯取负下自动对称，**不用改**。只有 width_pct 的分母跟符号
    有关：原写法除区下沿 zone_lo，负价帧上 zone_lo 对应的是**真实上沿**且为负，
    max(zone_lo, 1e-9) 会把分母兜成 1e-9 → 数值爆表（实测 CZR 7.1e10 / CMC 2.1e11 /
    SNOW 4.9e12）。镜像口径与 retest_scan.flat_region_before 一致：真实下沿 = |zone_hi|
    → 除以 abs(zone_hi)。
    注：本函数内部不用 width_pct 做过滤，它只是返回字段，所以这个错不改判定、只脏数值。
    """
    left = max(0, idx - lookback + 1)
    seg = df.iloc[left:idx + 1].dropna(subset=['High', 'Low', 'Close', 'Volume'])
    if len(seg) < 20:
        return None
    vols = seg['Volume'].astype(float).to_numpy()
    if float(np.nansum(vols)) <= 0:                 # 棉花这类存档没有成交量
        return None
    p_lo = float(seg['Low'].min())
    p_hi = float(seg['High'].max())
    if not (np.isfinite(p_lo) and np.isfinite(p_hi)) or p_hi <= p_lo:
        return None
    edges = np.linspace(p_lo, p_hi, bins + 1)
    w = np.zeros(bins, dtype=float)
    days_ago = np.arange(len(seg) - 1, -1, -1)
    decay = 0.5 ** (days_ago / ZP_HALF_LIFE_DAYS)
    for r, (_, row) in enumerate(seg.iterrows()):
        lo, hi, vol = float(row['Low']), float(row['High']), max(float(row['Volume']), 0.0)
        if not (np.isfinite(lo) and np.isfinite(hi)) or hi < lo or vol <= 0:
            continue
        touched = np.where((edges[:-1] < hi) & (edges[1:] > lo))[0]
        if len(touched) == 0:
            j = int(np.clip(np.searchsorted(edges, (lo + hi) / 2.0, side='right') - 1, 0, bins - 1))
            w[j] += vol * decay[r]
            continue
        span = hi - lo
        for j in touched:
            overlap = max(0.0, min(hi, edges[j + 1]) - max(lo, edges[j]))
            if overlap > 0:
                w[j] += vol * (overlap / span) * decay[r]
    total = float(w.sum())
    if total <= 0:
        return None
    order = np.argsort(w)[::-1]
    acc, picked = 0.0, []
    for j in order:
        picked.append(j)
        acc += w[j]
        if acc >= top_w * total:
            break
    zone_lo = float(edges[min(picked)])
    zone_hi = float(edges[max(picked)])
    peak = int(order[0])
    denom = max(abs(zone_hi), 1e-9) if flip else max(zone_lo, 1e-9)
    return {'lo': zone_lo, 'hi': zone_hi,
            'mid': float((edges[peak] + edges[peak + 1]) / 2.0),
            'width_pct': (zone_hi - zone_lo) / denom * 100.0}


def support_zone(box: dict, k: int, anchor: str, close_k: float,
                 zp: dict | None) -> dict | None:
    """把「画线水平」和「筹码密集区」融合成一条支撑带（做多）。anchor='floor'|'ceiling'。

    用户的要求：支撑是一段区域而不是一个点，且允许 overshoot。所以：
      * **上沿只贴线**（lv + ZONE_UP_ATR×ATR）——触发必须是「回到线的附近」，
        不能用密集区上沿当上沿（那样价格远在支撑上方也会被算成触发，实测会大量误报）；
      * **下沿用密集区/overshoot 放宽**：取「锚点 − OVERSHOOT_ATR×ATR」与筹码密集区下沿的更低者，
        即价格刺穿线一定深度仍算在支撑区内（overshoot 正常）。
    anchor='floor'|'ceiling'（做多）。"""
    line = box.get(anchor)
    if line is None:
        return None
    lv = _line_at(line, k)
    atr = box['atr']
    if lv <= 0 or atr <= 0:
        return None
    top = lv + ZONE_UP_ATR * atr
    bot = lv - OVERSHOOT_ATR * atr
    src = [anchor]
    if zp:
        # 密集区只往下放宽（且最多再放宽 ZONE_VP_EXTRA_ATR），不动上沿
        extra_floor = lv - ZONE_VP_EXTRA_ATR * atr
        bot = max(min(bot, zp['lo']), extra_floor)
        src.append('vp')
    if close_k < bot - 0.2 * atr:
        return None
    return {'lo': bot, 'hi': top, 'anchor_val': lv, 'anchor': anchor, 'src': '+'.join(src)}


def trigger_candidates(df: pd.DataFrame, box: dict, bullish: bool = True) -> list[dict]:
    """最近 TRIGGER_LOOKBACK 根里，**回踩进入支撑区**（画线水平 + 筹码密集区融合带）
    且收盘守住带的上侧的 bar；overshoot 刺穿带下沿也接受，但须在 RECLAIM_WINDOW 根内收回。
    kind 用来记录这次触发主要是踩在哪条线上（下降线 / 地板线）。"""
    atr = box['atr']
    n = len(df)
    out = []
    for k in range(n - 1, max(0, n - 1 - TRIGGER_LOOKBACK) - 1, -1):
        if n - 1 - k > TRIGGER_RECENT_WITHIN:
            break
        row = df.iloc[k]
        ext = float(row['Low']) if bullish else float(row['High'])
        close = float(row['Close'])
        zp = volume_profile_zone(df, k)
        # 两条锚点都试（圈可能踩在下降线上，也可能踩在地板线上），取更近的那个
        best = None
        for anchor, kind in (('ceiling', 'ceiling'), ('floor', 'floor')):
            zone = support_zone(box, k, anchor, close, zp)
            if zone is None:
                continue
            lo_z, hi_z = zone['lo'], zone['hi']
            if bullish:
                in_zone = (lo_z <= ext <= hi_z) or ext < lo_z
                below = max(0.0, lo_z - ext)
            else:
                in_zone = (lo_z <= ext <= hi_z) or ext > hi_z
                below = max(0.0, ext - hi_z)
            if not in_zone:
                continue
            if below > (OVERSHOOT_ATR + 1.0) * atr:      # overshoot 太深 = 支撑失效
                continue
            held = (close >= lo_z) if bullish else (close <= hi_z)
            j, reclaim = k, False
            if below > 0.05 * atr or not held:
                ok = False
                for jj in range(k, min(n, k + RECLAIM_WINDOW + 1)):
                    c = float(df.iloc[jj]['Close'])
                    lv = zone['anchor_val']
                    if (c >= lv) if bullish else (c <= lv):
                        j, ok, reclaim = jj, True, True
                        break
                    if (c >= lo_z) if bullish else (c <= hi_z):
                        j, ok = jj, True
                        break
                if not ok:
                    continue
            prior = [i for i, _ in box[anchor]['touches'] if i < k]
            if len(prior) < MIN_PRIOR_TOUCHES:
                continue
            dist = abs(ext - zone['anchor_val']) / atr
            if best is None or dist < best['dist_atr']:
                best = {'idx': j, 'touch_idx': k, 'kind': kind, 'anchor': anchor,
                        'line_val': round(zone['anchor_val'], 4), 'zone_lo': round(lo_z, 4),
                        'zone_hi': round(hi_z, 4), 'zone_src': zone['src'], 'reclaim': reclaim,
                        'overshoot_atr': round(below / atr, 2), 'dist_atr': dist,
                        'prior_touches': len(prior), 'close': close,
                        'vp_mid': round(zp['mid'], 4) if zp else None,
                        'vp_width_pct': round(zp['width_pct'], 2) if zp else None}
        if best:
            return [best]
    return out


def scan_line_long(symbol: str, df: pd.DataFrame) -> dict | None:
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(df) < MIN_BARS:      # 存档回放时可调低；生产用 90
        return None
    box = find_lines(df, bullish=True)
    if box is None:
        return None

    # 逐条试候选线：优先「触碰多、离现价近」的组合，第一条能产生有效触发就用它。
    pairs = []
    for _f in box['floors'][:4]:
        for _c in (box['ceil_options'][:3] or [None]):
            pairs.append((_f, _c))
        if box['ceil_options']:
            pairs.append((_f, None))   # 同一档下界也要试「仅下界」，否则永远轮不到 solo 组合
    floor, ceil, cands = None, None, []
    for f_cand, c_cand in pairs:
        trial = dict(box)
        trial['floor'], trial['ceil'] = f_cand, c_cand
        got = trigger_candidates(df, trial, bullish=True)
        if got:
            floor, ceil, cands = f_cand, c_cand, got
            break
    if not cands:
        return None
    box = dict(box)
    box['floor'], box['ceil'] = floor, ceil
    t = cands[0]
    k = t['idx']
    floor_v = _line_at(floor, k)
    ceil_v = _line_at(ceil, k) if ceil else None
    atr = box['atr']
    if ceil is not None:
        conv = floor_v - ceil_v          # >0 表示两条线已经交叉
        if conv > CONVERGE_MAX_ATR * atr:
            return None                  # 交叉太久 = 箱体早已破坏；小幅交叉 = 对称/收缩三角的尖端，正是买点
    close_i = float(df.iloc[k]['Close'])
    if close_i < floor_v:
        return None
    # 线必须离现价不远：|收盘 - 下界| > 5 ATR 说明这条线是「很久以前的地板」，不是现在的箱体
    if abs(close_i - floor_v) > 5.0 * atr:
        return None
    # 护栏：支撑线很陡 + 近 60 根明显下跌 = 下跌途中跟着画的滑动支撑，不是箱体（回放中主要误报来源）
    ref60 = float(df.iloc[max(0, k - 60)]['Close'])
    net_change = (close_i / ref60 - 1.0) if ref60 > 0 else 0.0
    if floor['m'] > 0.25 * atr and net_change < -0.10:
        return None

    detail = {}
    score = SCORE_BASE
    detail['floor_touches'] = min(10, len(floor['touches']) * 3)
    score += detail['floor_touches']
    if ceil:
        detail['ceil_touches'] = min(12, len(ceil['touches']) * 4)
        score += detail['ceil_touches']
    detail['trigger_reclaim'] = 8 if t['reclaim'] else 0
    score += detail['trigger_reclaim']
    detail['trigger_kind_ceil'] = 6 if t['kind'] == 'ceiling' else 0
    score += detail['trigger_kind_ceil']
    detail['prior_touches'] = min(8, (t['prior_touches'] - 1) * 4)
    score += detail['prior_touches']
    # 深 V 假摔（下影刺穿下边界又收回）是加分
    seg_lo = float(df.iloc[max(0, k - BOX_LOOKBACK):k + 1]['Low'].min())
    shake = max(0.0, (floor_v - seg_lo) / atr)
    detail['shakeout'] = 8 if 0.2 <= shake <= 2.5 else 0
    score += detail['shakeout']
    detail['fresh'] = max(0.0, 6 - (len(df) - 1 - k) * 1.5)
    score += detail['fresh']
    # 箱体压缩：越接近楔尖越好（交叉后取绝对值，仍视为「收到极窄」）
    w_now = abs(ceil_v - floor_v) if ceil else None
    w_prev = None
    if ceil:
        kb = max(0, k - 40)
        w_prev = abs(_line_at(ceil, kb) - _line_at(floor, kb))
    if w_now is not None and w_prev and w_prev > 0:
        ratio = min(w_now, w_prev * 0.98) / w_prev
        detail['compression'] = round(max(0.0, (1.0 - ratio)) * 15, 1)
        score += detail['compression']
    # 沿用 v1 的加分因子
    score += v1.base.calc_20d_slope_bonus(df, k, bullish=True)
    score += v1.base.score_confirm_day(df, k, bullish=True)

    touch_lows = [float(df.iloc[i]['Low']) for i, _ in floor['touches']]
    if t['kind'] == 'ceiling':
        # 圈在下降线上：止损放箱体地板（用户图里止损都画在下边界下方）
        stop = min(touch_lows + [float(df.iloc[max(0, k - BOX_LOOKBACK):k + 1]['Low'].min())])
    else:
        # 圈在下界线上：止损 = 该线附近最低影线（含本次触发），即「线的下沿」
        stop = min(touch_lows + [float(df.iloc[k]['Low'])])
    # 测量高度：有上边界时取「触发处上界线 - 止损」；只有下界时取「窗口内高点 - 止损」
    ref_top = _line_at(ceil, k) if ceil else float(df.iloc[max(0, k - BOX_LOOKBACK):k + 1]['High'].max())
    box_height = max(ref_top - stop, 0.0)
    width_txt = f'{w_now / atr:.1f}ATR' if w_now is not None else 'n/a'
    zone = (f"下界 {floor_v:.2f} / 上界 {ceil_v:.2f}" if ceil else f"下界 {floor_v:.2f}")
    logic = (f"箱体双线：下界{floor_v:.2f}({len(floor['touches'])}触) + "
             f"{'下降上界' + format(ceil_v, '.2f') + '(' + str(len(ceil['touches'])) + '触)' if ceil else '仅下界'}；"
             f"触发=碰{'下降线' if t['kind'] == 'ceiling' else '下界线'}"
             f"{'并收回' if t['reclaim'] else ''}，楔尖宽度{width_txt}")

    trig_date = df.iloc[k]['Date']
    row = base.make_result(
        symbol=symbol, direction='做多', pattern='楔形尖端/箱体下沿',
        zone=zone,
        event_date=df.iloc[floor['touches'][0][0]]['Date'],
        confirm_date=trig_date, pullback_date=trig_date,
        price=float(df.iloc[-1]['Close']), fib618=floor_v + MM_TARGETS[1] * box_height,
        volume_feature='量缩' if k > 5 and float(df.iloc[k]['Volume']) < float(df.iloc[max(0, k-20):k]['Volume'].mean()) else '量平/放量',
        slowdown_feature=('下降线末端' if t['kind'] == 'ceiling' else '下界回踩') + ('+假摔收回' if detail['shakeout'] else ''),
        score=score, logic=logic,
        recent_windows=v1.add_liquidity_windows_compat(df, box, k),
    )
    row.update({
        'trigger_kind': 'ceil' if t['kind'] == 'ceiling' else 'floor',
        'shelf_line': round(floor_v, 4),
        'ceil_line': round(ceil_v, 4) if ceil else None,
        'touch_count': len(floor['touches']),
        'ceil_touch_count': len(ceil['touches']) if ceil else 0,
        'touch_dates': [df.iloc[i]['Date'].strftime('%Y-%m-%d') for i, _ in floor['touches']],
        'ceil_touch_dates': [df.iloc[i]['Date'].strftime('%Y-%m-%d') for i, _ in (ceil['touches'] if ceil else [])],
        'shakeout_depth_atr': round(shake, 2),
        'atr': round(atr, 4), 'atr_pct': round(atr / floor_v * 100, 2),
        'stop': round(stop, 2),
        'target_272': round(floor_v + MM_TARGETS[0] * box_height, 2),
        'target_618': round(floor_v + MM_TARGETS[1] * box_height, 2),
        'target_full': round(floor_v + MM_TARGETS[2] * box_height, 2),
        'last_close': round(float(df.iloc[-1]['Close']), 2),
        'trigger_idx': int(k),
        'zone_lo': t.get('zone_lo'), 'zone_hi': t.get('zone_hi'), 'zone_src': t.get('zone_src'),
        'overshoot_atr': t.get('overshoot_atr'), 'vp_mid': t.get('vp_mid'), 'vp_width_pct': t.get('vp_width_pct'),
        'box_width_atr': round(w_now / atr, 2) if ceil else None,
        'score_detail': json.dumps({kk: round(vv, 1) for kk, vv in detail.items()}, ensure_ascii=False),
    })
    return row


def scan_line_short(symbol: str, df: pd.DataFrame) -> dict | None:
    """镜像：箱体上界(阻力水平线) + 上升下边界(上升支撑线)，触发=碰其中一条并收盘压回下方。"""
    box = find_lines(df, bullish=False)
    if box is None:
        return None
    pairs = []
    for _f in box['floors'][:4]:
        for _c in (box['ceil_options'][:3] or [None]):
            pairs.append((_f, _c))
        if box['ceil_options']:
            pairs.append((_f, None))
    floor, ceil, cands = None, None, []
    for f_cand, c_cand in pairs:
        trial = dict(box)
        trial['floor'], trial['ceil'] = f_cand, c_cand
        got = trigger_candidates(df, trial, bullish=False)
        if got:
            floor, ceil, cands = f_cand, c_cand, got
            break
    if not cands:
        return None
    box = dict(box)
    box['floor'], box['ceil'] = floor, ceil
    t = cands[0]
    k = t['idx']
    floor, ceil = box['floor'], box['ceil']   # 做空时 floor=阻力水平线(用词保持结构一致), ceil=上升下边界
    floor_v, ceil_v = _line_at(floor, k), _line_at(ceil, k) if ceil else None
    atr = box['atr']
    if ceil is not None and ceil_v - floor_v > CONVERGE_MAX_ATR * atr:
        return None
    if float(df.iloc[k]['Close']) > floor_v:
        return None
    stop = max([float(df.iloc[i]['High']) for i, _ in floor['touches']] + [float(df.iloc[k]['High'])])
    box_height = max(stop - (ceil_v if ceil else floor_v), 0.0)
    trig_date = df.iloc[k]['Date']
    row = base.make_result(
        symbol=symbol, direction='做空', pattern='楔形尖端/箱体上沿',
        zone=f"上界 {floor_v:.2f} / 下界 {ceil_v:.2f}" if ceil else f"上界 {floor_v:.2f}",
        event_date=df.iloc[floor['touches'][0][0]]['Date'],
        confirm_date=trig_date, pullback_date=trig_date,
        price=float(df.iloc[-1]['Close']), fib618=floor_v - MM_TARGETS[1] * box_height,
        volume_feature='量平/放量', slowdown_feature='箱体镜像做空', score=SCORE_BASE,
        logic='做空镜像结构', recent_windows=v1.add_liquidity_windows_compat(df, box, k))
    row.update({'trigger_kind': 'ceil' if t['kind'] == 'ceiling' else 'floor',
                'shelf_line': round(floor_v, 4), 'ceil_line': round(ceil_v, 4) if ceil else None,
                'touch_count': len(floor['touches']), 'stop': round(stop, 2),
                'target_272': round(floor_v - MM_TARGETS[0] * box_height, 2),
                'target_618': round(floor_v - MM_TARGETS[1] * box_height, 2),
                'target_full': round(floor_v - MM_TARGETS[2] * box_height, 2),
                'atr': round(atr, 4), 'atr_pct': round(atr / floor_v * 100, 2),
                'last_close': round(float(df.iloc[-1]['Close']), 2), 'trigger_idx': int(k)})
    return row


def scan_line_dataset(stage2: dict, mapped: dict, stderr_path: str):
    results, lc, sc = [], 0, 0
    for ys, df in stage2.items():
        try:
            sym = mapped.get(ys, ys)
            r1 = scan_line_long(sym, df)
            r2 = scan_line_short(sym, df)
            if r1:
                results.append(r1); lc += 1
            if r2:
                results.append(r2); sc += 1
        except Exception as e:
            import traceback
            base.append_log(stderr_path, f"LINE_SCAN_ERROR {ys} {e}\n{traceback.format_exc()}")
    return results, lc, sc


base_ = base            # run_scan.sh 用 getattr(mod,'base') 取助手
