#!/usr/bin/env python3
"""
shelf_scan.py — 「平台线 shelf + 踩线/破线收回」扫描器（A/B/C 方案）

与原 us_pattern_scan.py 的关系：
  - 取数、股票池、流动性过滤、下载编排全部复用 us_pattern_scan 的函数，
    所以 Yahoo Finance 的抓数行为与 GitHub Actions 环境完全一致，不做任何本地化改动。
  - 只替换形态判定逻辑（scan_long / scan_short），并新增诊断产物。

三处关键改动（对应上一轮分析的 A/B/C）：
  A. 触发 bar 改为「最近一根踩线/破线又收回的 K」，且必须落在最新 N 根内；
     不再把「簇内最低价那天」（往往是深 V 假摔那天）当成回调日输出。
     同时删除原代码 `global_confirm < len(df)-30` 的 30 根确认日限制。
  B. 用「水平平台线 shelf」（>=3 个局部低点落在同一价位带）替换「双底两脚 + 两脚价差<=3%」；
     允许两脚之间出现更低低点（shakeout 假摔），只要收盘价没有连续破线过多根。
  C. 所有容差改用 ATR 倍数；加入趋势语境硬条件（shelf 位于近 60 根区间中上段 + 前置 impulse 涨幅）；
     移除「下降趋势线必须被向上突破」这条硬条件（它和「递升低点」结构互斥），改为加分；
     另存 shelf 价位 / 触发日 / 假摔日 / 止损 / 测量目标，并渲染带横线与圆圈的 PNG 便于人工核对。

本地调试（内地网络连不上 Yahoo 时）：
  1) 在有代理的机器/Actions 上抓一次数据存成 pkl；
  2) 本地用 --local-data 反复调参，无需联网。
     python shelf_scan.py --dump-data stage2.pkl            # 联网抓一次
     python shelf_scan.py --local-data stage2.pkl           # 离线重跑
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

# 取数与工具函数全部复用原模块，保证与 GitHub 环境行为一致
import us_pattern_scan as base

# ---------------------------------------------------------------------------
# 可调参数（全部集中在这里，便于网格标定）
# ---------------------------------------------------------------------------
SWING_WINDOW = base.SWING_WINDOW          # 分形左右确认根数 = 3

SHELF_LOOKBACK = 120                      # 找平台线回看的 K 线数
SHELF_MIN_TOUCHES = 3                     # 平台至少几次触碰
SHELF_MIN_SPAN_BARS = 26                  # 首次触碰与末次触碰的最小间隔（交易日）
SHELF_MAX_SPAN_BARS = 115                 # 平台太老则失效
SHELF_MAX_BAND = 0.018                    # 触碰簇价位带（对 line 的比例），硬门槛
SHELF_TOUCH_ATR = 0.85                    # 单次触碰容差：0.85 x ATR(20)
SHELF_MAX_CLOSE_BREAK = 4                 # 收盘破线连续根数上限，超过判平台失效

# A —— 触发 bar
TRIGGER_LOOKBACK_BARS = 12                # 在最近几根里找触发 bar
TRIGGER_RECENT_WITHIN = 5                 # 触发 bar 必须落在最新 N 根内，否则整只淘汰
TAP_IN_BAND_ATR = 0.75                    # 最低价进入 [line-0.85ATR, line+0.75ATR]
RECLAIM_ATR = 2.0                         # 破线后允许的最大破线深度（ATR）
RECLAIM_WINDOW_BARS = 4                   # 破线后几根内必须收回

# C —— 趋势语境硬条件
CONTEXT_LOOKBACK = 60                     # shelf 相对位置所用的区间
CONTEXT_SHELF_MIN_POS = 0.0              # 近端位置护栏，默认关闭（设 0.2 可开启）
                                         # 实测：价格反复擦着平台线走时 pos 会很低（0.06），
                                         # 与「崩盘」无法区分，反而误杀健康平台；崩盘交给
                                         # shelf 失效规则（收盘连续破线 >4 根）+ elevation 拦。
PRE_SHELF_LOOKBACK = 120                  # shelf 形成之前，用来找深底的回看
SHELF_MIN_ELEVATION = 0.15                # shelf 必须比「shelf 之前的深底」至少高 15%
IMPULSE_LOOKBACK = 90                     # 前置上涨段回看
IMPULSE_MIN_GAIN = 0.12                   # 首个触碰前的上涨段至少 +12%
TREND_WINDOW = 40                         # 趋势过滤所用窗口
TREND_QUANTILE = 0.05                     # 用近 40 根收盘的 5/95 分位做护栏
TREND_SHORE_ATR = 0.5                     # 该分位必须到达 shelf ± 0.5 ATR 以内（证明这是活的平台）
                                          # 注：不能用「近端最低点不得跌破 shelf」这类条件 —— 深 V 假摔本身
                                          # 就是跌破线的，与用户形态冲突；崩盘情形由 shelf 失效规则拦住。
                                          # 也不能拿触发 bar 的收盘去比分位 —— 回踩/回抽日的收盘天然处在
                                          # 近期分布的极端位置，多空两侧会不对称地误杀。

# 加分项
BONUS_TOUCH = 4                           # 每次有效触碰
BONUS_TOUCH_CAP = 12
BONUS_HIGHER_LOWS = 5                     # 递升低点结构（替代原趋势线硬条件）
BONUS_SHAKEOUT = 8                        # 出现「假摔又收回」，这是加分不是扣分
BONUS_TAP_LOCAL_LOW = 4                   # 触发 bar 本身是局部低点
BONUS_TRIGGER_VOLUME = 5                  # 触发 bar 缩量（回踩缩量）
BONUS_BAND_TIGHT = 6                      # 价位带越窄越好
BONUS_ATR_CALM = 4                        # ATR 相对适中（不炸裂）
BONUS_TOUCH_DIST = 4.0                    # 触碰越贴近线越好
SCORE_BASE = 50.0
MIN_BARS = 140                            # 与原实现一致

# 测量涨幅目标（对应用户图上的 0 / -0.272 / -0.618）
MM_TARGETS = (0.272, 0.618, 1.0)

MODULE_DIR = Path(__file__).resolve().parent


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def atr_of(df: pd.DataFrame, period: int = 20) -> float:
    """ATR 均值（与原 avg_tr 同一算法，取最近 period 根）。无效时返回 -1。"""
    seg = df.tail(period)
    if len(seg) < 10:
        return -1.0
    prev_close = seg['Close'].shift(1)
    tr = pd.concat([
        seg['High'] - seg['Low'],
        (seg['High'] - prev_close).abs(),
        (seg['Low'] - prev_close).abs(),
    ], axis=1).max(axis=1).dropna()
    if len(tr) == 0:
        return -1.0
    val = float(tr.mean())
    return val if np.isfinite(val) and val > 0 else -1.0


def rel_pos_of_line(df: pd.DataFrame, line: float, lookback: int, bullish: bool) -> float:
    """shelf 价位在最近 lookback 根高低区间的相对位置（0=最低，1=最高）。"""
    seg = df.tail(lookback)
    if len(seg) < 15:
        return -1.0
    hi = float(seg['High'].max())
    lo = float(seg['Low'].min())
    if not np.isfinite(hi) or not np.isfinite(lo) or hi <= lo:
        return -1.0
    pos = (line - lo) / (hi - lo)
    return pos if bullish else 1.0 - pos


def impulse_gain_before(df: pd.DataFrame, first_touch_idx: int, lookback: int, bullish: bool) -> float:
    """首个触碰之前那段 impulse 的幅度：从更早的极值到触碰附近高点的比例。"""
    start = max(0, first_touch_idx - lookback)
    end = first_touch_idx
    if end - start < 15:
        return -1.0
    seg = df.iloc[start:end]
    if bullish:
        lo = float(seg['Low'].min())
        hi = float(seg['High'].max())
    else:
        hi = float(seg['High'].max())
        lo = float(seg['Low'].min())
    if lo <= 0 or not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return -1.0
    return (hi - lo) / lo


# ---------------------------------------------------------------------------
# B —— 平台线 shelf 检测
# ---------------------------------------------------------------------------
def find_pivots_uncapped(df: pd.DataFrame, kind: str, lookback: int = SHELF_LOOKBACK,
                         window: int = SWING_WINDOW):
    """局部极值，**不做 base.local_extrema 的 `idxs[-10:]` 截断**。
    那个上限是为「双底两脚配对」设计的；平台线需要窗口内**全部**触碰点
    （120 根里常有 15~25 个分形低点），否则最早的那几次触碰会被丢掉，平台跨度算短。"""
    sdf = df.tail(lookback).reset_index(drop=True)
    arr = sdf['Low'].to_numpy() if kind == 'low' else sdf['High'].to_numpy()
    idxs = []
    for i in range(window, len(sdf) - window):
        seg = arr[i - window:i + window + 1]
        if kind == 'low':
            if arr[i] == np.nanmin(seg) and int(np.argmin(seg)) == window:
                idxs.append(i)
        else:
            if arr[i] == np.nanmax(seg) and int(np.argmax(seg)) == window:
                idxs.append(i)
    return sdf, idxs


def find_shelf(df: pd.DataFrame, bullish: bool = True) -> dict | None:
    """
    找水平平台线。做多用局部低点簇（支撑 shelf），做空用局部高点簇（阻力 shelf）。

    与旧实现的关键差别：
      * 不要求两脚价差 <=3%，改成 >=3 次触碰聚在同一价位带；
      * 不要求「两脚之间不得出现更低低点」—— 假摔（shakeout）是允许的，收回即可；
      * 只要求收盘价没有连续破线过多根（真破位才判失效）。
    """
    sdf, pivots = find_pivots_uncapped(df, 'low' if bullish else 'high', SHELF_LOOKBACK, SWING_WINDOW)
    if len(pivots) < SHELF_MIN_TOUCHES:
        return None
    offset = len(df) - len(sdf)
    col = 'Low' if bullish else 'High'
    levels = [(offset + i, float(sdf.iloc[i][col])) for i in pivots]
    levels = [(idx, p) for idx, p in levels if np.isfinite(p) and p > 0]
    if len(levels) < SHELF_MIN_TOUCHES:
        return None

    atr = atr_of(df)
    if atr <= 0:
        return None
    n = len(df)
    best = None
    for _, ref_price in levels:
        cluster = [(idx, p) for idx, p in levels if base.pct_diff(p, ref_price) <= SHELF_MAX_BAND]
        if len(cluster) < SHELF_MIN_TOUCHES:
            continue
        cluster.sort(key=lambda x: x[0])
        first_idx, last_idx = cluster[0][0], cluster[-1][0]
        span = last_idx - first_idx
        if span < SHELF_MIN_SPAN_BARS or span > SHELF_MAX_SPAN_BARS:
            continue
        # 末次触碰必须够新，否则平台已过期
        if last_idx < n - TRIGGER_LOOKBACK_BARS:
            continue
        hi_p = max(p for _, p in cluster)
        lo_p = min(p for _, p in cluster)
        line = float(np.median([p for _, p in cluster]))
        band = hi_p - lo_p
        if line <= 0 or band / line > SHELF_MAX_BAND:
            continue
        # 平台有效性：收盘不得连续破线过多根
        broken = worst_streak = 0
        for i in range(first_idx, n):
            close_i = float(df.iloc[i]['Close'])
            below = close_i < line if bullish else close_i > line
            broken = broken + 1 if below else 0
            worst_streak = max(worst_streak, broken)
        if worst_streak > SHELF_MAX_CLOSE_BREAK:
            continue
        if atr > line * 0.09 or atr < line * 0.002:
            # ATR 相对价格过大（事件驱动/妖股）或过小（僵尸股）都不做几何判定
            continue
        if band > atr * 2.5:
            # 触碰次数越多，带跨几个 ATR 是正常的；只有带太宽（已不是「一条线」）才拒
            continue

        score = len(cluster) * 1.0 + (SHELF_MAX_BAND - band / line) * 60.0
        cand = {
            'line': round(line, 4),
            'band': round(band, 4),
            'band_rel': round(band / line, 5),
            'touches': [idx for idx, _ in cluster],
            'touch_dates': [df.iloc[idx]['Date'].strftime('%Y-%m-%d') for idx, _ in cluster],
            'touch_prices': [round(p, 2) for _, p in cluster],
            'first_touch': int(first_idx),
            'last_touch': int(last_idx),
            'span_bars': int(span),
            'atr': round(atr, 4),
            '_score': score,
        }
        if best is None or score > best['_score']:
            best = cand
    return best


def detect_shakeout(df: pd.DataFrame, shelf: dict, bullish: bool = True) -> dict | None:
    """平台存续期间出现「刺穿 shelf 又收回」的深 V（用户图中的深 V）。返回最深的一次。"""
    line, atr = shelf['line'], shelf['atr']
    lo_bar = int(shelf['first_touch'])
    hi_bar = min(len(df) - 1, int(shelf['last_touch']) + RECLAIM_WINDOW_BARS)
    extreme_idx = extreme_price = None
    best_depth = -1.0
    for k in range(lo_bar, hi_bar + 1):
        row = df.iloc[k]
        price = float(row['Low']) if bullish else float(row['High'])
        if bullish:
            breach = line - price
            if breach < 0.20 * atr or breach > RECLAIM_ATR * atr:
                continue
            recovered = any(float(df.iloc[j]['Close']) >= line
                            for j in range(k, min(len(df), k + RECLAIM_WINDOW_BARS + 1)))
        else:
            breach = price - line
            if breach < 0.20 * atr or breach > RECLAIM_ATR * atr:
                continue
            recovered = any(float(df.iloc[j]['Close']) <= line
                            for j in range(k, min(len(df), k + RECLAIM_WINDOW_BARS + 1)))
        if not recovered:
            continue
        depth = breach / atr
        if depth > best_depth:
            best_depth, extreme_idx, extreme_price = depth, k, price
    if extreme_idx is None:
        return None
    return {
        'date': df.iloc[extreme_idx]['Date'].strftime('%Y-%m-%d'),
        'idx': int(extreme_idx),
        'price': round(float(extreme_price), 2),
        'depth_atr': round(best_depth, 2),
    }


# ---------------------------------------------------------------------------
# A —— 触发 bar（踩线 / 破线收回）
# ---------------------------------------------------------------------------
def find_trigger(df: pd.DataFrame, shelf: dict, bullish: bool = True) -> dict | None:
    """
    从最新一根往前找触发 bar，返回第一个（=最近的）符合条件的：
      类型 tap     ：最低价进入 line 附近，且收盘守在 line 正确一侧
      类型 reclaim ：最低价破线（不深于 RECLAIM_ATR x ATR），其后几根内收盘收回 line
    触发 bar 必须在最新 TRIGGER_RECENT_WITHIN 根内（A 方案核心：信号要新鲜）。
    """
    line, atr = shelf['line'], shelf['atr']
    n = len(df)
    newest = n - 1
    oldest_k = max(int(shelf['first_touch']) + 1, n - TRIGGER_LOOKBACK_BARS)
    for k in range(newest, oldest_k - 1, -1):
        if newest - k > TRIGGER_RECENT_WITHIN:
            break
        row = df.iloc[k]
        low, high = float(row['Low']), float(row['High'])
        close = float(row['Close'])
        date = df.iloc[k]['Date']

        if bullish:
            if line - SHELF_TOUCH_ATR * atr <= low <= line + TAP_IN_BAND_ATR * atr and close >= line:
                return {'kind': 'tap', 'idx': k, 'date': date, 'extreme': low,
                        'touch_low': low, 'close': close, 'dist_atr': abs(low - line) / atr}
            if line - RECLAIM_ATR * atr <= low < line - 0.05 * atr:
                for j in range(k, min(n, k + RECLAIM_WINDOW_BARS + 1)):
                    if float(df.iloc[j]['Close']) >= line:
                        return {'kind': 'reclaim', 'idx': j, 'date': df.iloc[j]['Date'],
                                'extreme': low, 'touch_low': low,
                                'close': float(df.iloc[j]['Close']),
                                'breach_idx': k, 'breach_date': date,
                                'dist_atr': abs(low - line) / atr}
        else:
            if line - TAP_IN_BAND_ATR * atr <= high <= line + SHELF_TOUCH_ATR * atr and close <= line:
                return {'kind': 'tap', 'idx': k, 'date': date, 'extreme': high,
                        'touch_high': high, 'close': close, 'dist_atr': abs(high - line) / atr}
            if line + 0.05 * atr < high <= line + RECLAIM_ATR * atr:
                for j in range(k, min(n, k + RECLAIM_WINDOW_BARS + 1)):
                    if float(df.iloc[j]['Close']) <= line:
                        return {'kind': 'reclaim', 'idx': j, 'date': df.iloc[j]['Date'],
                                'extreme': high, 'touch_high': high,
                                'close': float(df.iloc[j]['Close']),
                                'breach_idx': k, 'breach_date': date,
                                'dist_atr': abs(high - line) / atr}
    return None


def higher_low_bonus(df: pd.DataFrame, shelf: dict, bullish: bool = True) -> float:
    """递升低点（做多）/ 递降高点（做空）加分 —— 替代原来的趋势线硬条件。"""
    prices = shelf['touch_prices']
    runs = 0
    for a, b in zip(prices[:-1], prices[1:]):
        if bullish and b > a:
            runs += 1
        elif (not bullish) and b < a:
            runs += 1
    return min(BONUS_HIGHER_LOWS, runs * (BONUS_HIGHER_LOWS / 2.0))


# ---------------------------------------------------------------------------
# C —— 图表标注与 CSV 诊断
# ---------------------------------------------------------------------------
def render_shelf_chart(df: pd.DataFrame, row: dict, out_png: Path) -> bool:
    """画 K 线 + shelf 横线 + 触发圆圈 + 假摔标记 + 止损/目标线。失败返回 False。"""
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
    except Exception:
        return False
    fig = None
    try:
        bars = 130
        d = df.tail(bars).reset_index(drop=True)
        x = np.arange(len(d))
        fig, (ax, axv) = plt.subplots(
            2, 1, figsize=(13, 7), sharex=True, gridspec_kw={'height_ratios': [4, 1]})
        up = (d['Close'] >= d['Open']).to_numpy()
        ax.vlines(x, d['Low'].to_numpy(), d['High'].to_numpy(),
                  color=np.where(up, '#2e7d32', '#c62828'), linewidth=0.8)
        body = (d['Close'] - d['Open']).to_numpy()
        ax.bar(x[up], body[up], bottom=d['Open'].to_numpy()[up], width=0.6, color='#2e7d32')
        ax.bar(x[~up], body[~up], bottom=d['Open'].to_numpy()[~up], width=0.6, color='#c62828')
        for period, color in ((20, '#2196F3'), (50, '#FF9800')):
            if len(d) >= period:
                ax.plot(x, d['Close'].rolling(period).mean().to_numpy(), color=color, linewidth=1, alpha=0.8)

        line = float(row['shelf_line'])
        is_long = row['direction'] == '做多'
        ax.axhline(line, color='#00695c', linewidth=1.4)
        for t in row.get('touch_dates', []) or []:
            hits = d.index[d['Date'].dt.strftime('%Y-%m-%d') == str(t)].tolist()
            if hits:
                i = hits[0]
                y = float(d.iloc[i]['Low']) if is_long else float(d.iloc[i]['High'])
                ax.plot(i, y, marker='o', color='#00695c', markersize=5)
        if row.get('shakeout_date'):
            hits = d.index[d['Date'].dt.strftime('%Y-%m-%d') == str(row['shakeout_date'])].tolist()
            if hits:
                i = hits[0]
                y = float(d.iloc[i]['Low']) if is_long else float(d.iloc[i]['High'])
                ax.plot(i, y, marker='x', color='#6a1b9a', markersize=9, markeredgewidth=2)

        pdate = str(row['pullback_date'])
        hits = d.index[d['Date'].dt.strftime('%Y-%m-%d') == pdate].tolist()
        if hits:
            i = hits[0]
            y = float(d.iloc[i]['Low']) if is_long else float(d.iloc[i]['High'])
            r_x = max(len(d) * 0.045, 1.2)
            r_y = max((float(d['High'].max()) - float(d['Low'].min())) * 0.06, line * 0.01)
            circ = plt.Circle((i, y), 1.0, fill=False, color='#e65100', linewidth=2)
            from matplotlib.patches import Ellipse
            ax.add_patch(Ellipse((i, y), r_x * 2, r_y * 2, fill=False, color='#e65100', linewidth=2))
            ax.annotate('TRIGGER', (i, y), xytext=(max(i - 14, 0), y), color='#e65100', fontsize=9, weight='bold')
        for key, color, lab in (('stop', '#b71c1c', 'stop'),
                                ('target_272', '#1565c0', 't272'),
                                ('target_618', '#1565c0', 't618'),
                                ('target_full', '#1565c0', 't100')):
            v = row.get(key)
            if v:
                ax.axhline(float(v), color=color, linestyle='--', linewidth=0.9, alpha=0.7)
                ax.annotate(f'{lab} {float(v):.2f}', (len(d) * 0.015, float(v)), color=color, fontsize=8)

        d_side = 'LONG' if is_long else 'SHORT'
        ax.set_title(f"{row['symbol']} {d_side} shelf={line:.2f} trigger={pdate} "
                     f"touches={row.get('touch_count')} atr={row.get('atr')} score={row.get('score')}")
        step = max(len(d) // 12, 1)
        ax.set_xticks(x[::step])
        ax.set_xticklabels(d['Date'].dt.strftime('%m-%d').to_numpy()[::step], fontsize=8)
        axv.bar(x, d['Volume'].to_numpy(), width=0.6,
                color=np.where(up, '#2e7d32', '#c62828'))
        fig.tight_layout()
        out_png.parent.mkdir(parents=True, exist_ok=True)
        fig.savefig(out_png, dpi=110)
        plt.close(fig)
        return True
    except Exception:
        try:
            import matplotlib.pyplot as plt
            plt.close('all')
        except Exception:
            pass
        return False


def write_diag_csv(rows: list[dict], path: Path) -> None:
    cols = ['symbol', 'direction', 'pattern', 'pullback_date', 'trigger_kind', 'shelf_line',
            'touch_count', 'touch_dates', 'shakeout_date', 'shakeout_depth_atr',
            'atr', 'atr_pct', 'stop', 'target_272', 'target_618', 'target_full',
            'last_close', 'score', 'score_detail']
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        f.write(','.join(cols) + '\n')
        for r in rows:
            vals = []
            for c in cols:
                v = r.get(c)
                if isinstance(v, list):
                    v = ' '.join(str(x) for x in v)
                vals.append(str(v if v is not None else '').replace(',', ';'))
            f.write(','.join(vals) + '\n')


# ---------------------------------------------------------------------------
# 主判定
# ---------------------------------------------------------------------------
def trend_ok_percentile(df: pd.DataFrame, idx: int, shelf: dict, bullish: bool = True,
                        detail: dict | None = None) -> bool:
    """趋势护栏，替代原 `回调日收盘 >= 20 个交易日前收盘` 硬条件。

    原条件要求回踩日收盘不低于 20 天前的收盘，但「回踩买」的定义本身就是回踩到比近期反弹
    高点更低的位置，所以它恰好会杀掉用户图上那种合格买点（实测：触发日收盘 100.50，
    20 日前收盘 104.50 → 被拒）。

    新护栏不去评判触发 bar（回踩/回抽日的收盘天然处在近期分布的极端位置，多空两侧会不对称误杀），
    而是检查**近端区间本身是否围绕 shelf 交投**：
      做多：近 TREND_WINDOW 根收盘的 TREND_QUANTILE 分位 <= line + TREND_SHORE_ATR*ATR
            —— 证明价格确实回落到过平台附近（不是悬在高位），同时若价格早已崩到平台下方很远，
               该分位会远低于 line，配合 shelf 失效规则一起把「接自由落体的刀」筛掉。
      做空：完全镜像。
    """
    left = max(0, idx - TREND_WINDOW + 1)
    seg = df.iloc[left:idx + 1]['Close'].astype(float)
    if len(seg) < 20:
        return False
    line = float(shelf['line'])
    atr = float(shelf['atr'])
    if bullish:
        shore = float(seg.quantile(TREND_QUANTILE))
        ok = shore <= line + TREND_SHORE_ATR * atr
    else:
        shore = float(seg.quantile(1.0 - TREND_QUANTILE))
        ok = shore >= line - TREND_SHORE_ATR * atr
    if detail is not None:
        detail['trend_shore'] = round(shore, 2)
        detail['trend_line'] = round(line, 2)
        detail['trend_pass'] = 1.0 if ok else 0.0
    return ok


def scan_shelf_long(symbol: str, df: pd.DataFrame) -> dict | None:
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(df) < MIN_BARS:
        return None
    shelf = find_shelf(df, bullish=True)
    if shelf is None:
        return None

    detail: dict[str, float] = {}
    if not _shelf_in_context(df, shelf, bullish=True, detail=detail):
        return None
    trig = find_trigger(df, shelf, bullish=True)
    if trig is None:
        return None
    shake = detect_shakeout(df, shelf, bullish=True)

    k = trig['idx']
    # 触发 bar 之后不能已经脱离平台（收盘距 shelf 不超过 4 ATR）
    if (float(trig['close']) - shelf['line']) > 4.0 * shelf['atr']:
        return None

    score = SCORE_BASE
    detail['base'] = SCORE_BASE
    n_touch = len(shelf['touches'])
    detail['touches'] = min(BONUS_TOUCH_CAP, n_touch * BONUS_TOUCH)
    score += detail['touches']
    hl = higher_low_bonus(df, shelf, bullish=True)
    detail['higher_lows'] = round(hl, 1)
    score += hl
    detail['shelf_tight'] = round(BONUS_BAND_TIGHT * (1 - min(shelf['band_rel'] / SHELF_MAX_BAND, 1.0)), 1)
    score += detail['shelf_tight']
    if shake:
        detail['shakeout'] = BONUS_SHAKEOUT
        score += BONUS_SHAKEOUT
    if trig['kind'] == 'reclaim':
        detail['reclaim'] = BONUS_SHAKEOUT
        score += BONUS_SHAKEOUT
    if k + 1 < len(df) and float(df.iloc[k]['Low']) <= float(df.iloc[k - 1]['Low']) \
            and float(df.iloc[k]['Low']) <= float(df.iloc[k + 1]['Low']):
        detail['local_low'] = BONUS_TAP_LOCAL_LOW
        score += BONUS_TAP_LOCAL_LOW
    vol20 = float(df.iloc[max(0, k - 20):k]['Volume'].mean()) if k > 0 else 0.0
    vol_shrink = vol20 > 0 and float(df.iloc[k]['Volume']) < vol20
    if vol_shrink:
        detail['vol_shrink'] = BONUS_TRIGGER_VOLUME
        score += BONUS_TRIGGER_VOLUME
    detail['touch_dist'] = round(max(0.0, BONUS_TOUCH_DIST - trig['dist_atr'] * 3), 1)
    score += detail['touch_dist']
    atr_pct = shelf['atr'] / shelf['line']
    detail['atr_calm'] = round(BONUS_ATR_CALM * (1 - min(atr_pct / 0.06, 1.0)), 1)
    score += detail['atr_calm']

    depth_bonus = base.calc_pullback_depth_bonus(df, k, bullish=True)
    detail['depth'] = round(depth_bonus, 1)
    score += depth_bonus
    w52 = base.calc_week52_proximity_bonus_long(df, k)
    detail['week52'] = w52
    score += w52
    slope = base.calc_20d_slope_bonus(df, k, bullish=True)
    detail['slope'] = slope
    score += slope
    candle = base.score_confirm_day(df, k, bullish=True)
    detail['candle'] = candle
    score += candle

    # 趋势过滤（分位数版，替代原「回调日收盘 >= 20 日前收盘」硬条件）
    if not trend_ok_percentile(df, k, shelf, bullish=True, detail=detail):
        return None

    seg_min_low = float(df.iloc[shelf['first_touch']:]['Low'].min())
    base_height = max(shelf['line'] - min(seg_min_low, shelf['line']), 0.0)
    stop = float(min(seg_min_low, float(df.iloc[k]['Low'])))
    close_last = float(df.iloc[-1]['Close'])
    zone = (f"{shelf['line'] - shelf['band'] / 2:.2f}-{shelf['line'] + shelf['band'] / 2:.2f}"
            f" (shelf {shelf['line']:.2f}, {n_touch} touches, band {shelf['band_rel'] * 100:.2f}%)")
    logic = (f"平台线{shelf['line']:.2f}经{n_touch}次触碰；"
             f"{('假摔破线' + str(shake['depth_atr']) + 'ATR已收回') if shake else '无假摔'}；"
             f"触发={trig['kind']}({trig['date'].strftime('%m-%d')})收盘守线上；"
             f"前置上涨+{detail.get('impulse_gain', 0) * 100:.0f}%，中期趋势向上")

    row = base.make_result(
        symbol=symbol,
        direction='做多',
        pattern='平台线回踩',
        zone=zone,
        event_date=df.iloc[shelf['first_touch']]['Date'],
        confirm_date=trig['date'],
        pullback_date=trig['date'],
        price=close_last,
        fib618=shelf['line'] + MM_TARGETS[1] * base_height,
        volume_feature='量缩' if vol_shrink else '量平/放量',
        slowdown_feature=('破线收回' if trig['kind'] == 'reclaim' else '踩线未破') + ('+假摔' if shake else ''),
        score=score,
        logic=logic,
        recent_windows=_build_windows(df, shelf, trig),
    )
    row.update({
        'trigger_kind': trig['kind'],
        'trigger_idx': int(trig['idx']),
        'shelf_line': shelf['line'],
        'shelf_band': shelf['band'],
        'shelf_band_rel': shelf['band_rel'],
        'touch_count': n_touch,
        'touch_dates': shelf['touch_dates'],
        'touch_prices': shelf['touch_prices'],
        'shakeout_date': shake['date'] if shake else None,
        'shakeout_depth_atr': shake['depth_atr'] if shake else None,
        'atr': shelf['atr'],
        'atr_pct': round(atr_pct * 100, 2),
        'stop': round(stop, 2),
        'target_272': round(shelf['line'] + MM_TARGETS[0] * base_height, 2),
        'target_618': round(shelf['line'] + MM_TARGETS[1] * base_height, 2),
        'target_full': round(shelf['line'] + MM_TARGETS[2] * base_height, 2),
        'last_close': round(close_last, 2),
        'score_detail': json.dumps({kk: round(vv, 1) for kk, vv in detail.items()}, ensure_ascii=False),
    })
    return row


def scan_shelf_short(symbol: str, df: pd.DataFrame) -> dict | None:
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(df) < MIN_BARS:
        return None
    shelf = find_shelf(df, bullish=False)
    if shelf is None:
        return None

    detail: dict[str, float] = {}
    if not _shelf_in_context(df, shelf, bullish=False, detail=detail):
        return None
    trig = find_trigger(df, shelf, bullish=False)
    if trig is None:
        return None
    shake = detect_shakeout(df, shelf, bullish=False)

    k = trig['idx']
    if (shelf['line'] - float(trig['close'])) > 4.0 * shelf['atr']:
        return None

    score = SCORE_BASE
    detail['base'] = SCORE_BASE
    n_touch = len(shelf['touches'])
    detail['touches'] = min(BONUS_TOUCH_CAP, n_touch * BONUS_TOUCH)
    score += detail['touches']
    hl = higher_low_bonus(df, shelf, bullish=False)
    detail['higher_lows'] = round(hl, 1)
    score += hl
    detail['shelf_tight'] = round(BONUS_BAND_TIGHT * (1 - min(shelf['band_rel'] / SHELF_MAX_BAND, 1.0)), 1)
    score += detail['shelf_tight']
    if shake:
        detail['shakeout'] = BONUS_SHAKEOUT
        score += BONUS_SHAKEOUT
    if trig['kind'] == 'reclaim':
        detail['reclaim'] = BONUS_SHAKEOUT
        score += BONUS_SHAKEOUT
    if k + 1 < len(df) and float(df.iloc[k]['High']) >= float(df.iloc[k - 1]['High']) \
            and float(df.iloc[k]['High']) >= float(df.iloc[k + 1]['High']):
        detail['local_low'] = BONUS_TAP_LOCAL_LOW
        score += BONUS_TAP_LOCAL_LOW
    vol20 = float(df.iloc[max(0, k - 20):k]['Volume'].mean()) if k > 0 else 0.0
    vol_shrink = vol20 > 0 and float(df.iloc[k]['Volume']) < vol20
    if vol_shrink:
        detail['vol_shrink'] = BONUS_TRIGGER_VOLUME
        score += BONUS_TRIGGER_VOLUME
    detail['touch_dist'] = round(max(0.0, BONUS_TOUCH_DIST - trig['dist_atr'] * 3), 1)
    score += detail['touch_dist']
    atr_pct = shelf['atr'] / shelf['line']
    detail['atr_calm'] = round(BONUS_ATR_CALM * (1 - min(atr_pct / 0.06, 1.0)), 1)
    score += detail['atr_calm']

    depth_bonus = base.calc_pullback_depth_bonus(df, k, bullish=False)
    detail['depth'] = round(depth_bonus, 1)
    score += depth_bonus
    w52 = base.calc_week52_proximity_bonus_short(df, k)
    detail['week52'] = w52
    score += w52
    slope = base.calc_20d_slope_bonus(df, k, bullish=False)
    detail['slope'] = slope
    score += slope
    candle = base.score_confirm_day(df, k, bullish=False)
    detail['candle'] = candle
    score += candle

    if not trend_ok_percentile(df, k, shelf, bullish=False, detail=detail):
        return None

    seg_max_high = float(df.iloc[shelf['first_touch']:]['High'].max())
    base_height = max(min(seg_max_high, shelf['line']) - shelf['line'], 0.0)
    stop = float(max(seg_max_high, float(df.iloc[k]['High'])))
    close_last = float(df.iloc[-1]['Close'])
    zone = (f"{shelf['line'] - shelf['band'] / 2:.2f}-{shelf['line'] + shelf['band'] / 2:.2f}"
            f" (shelf {shelf['line']:.2f}, {n_touch} touches, band {shelf['band_rel'] * 100:.2f}%)")
    logic = (f"阻力平台{shelf['line']:.2f}经{n_touch}次触碰；"
             f"{('假突破上穿' + str(shake['depth_atr']) + 'ATR已跌回') if shake else '无假突破'}；"
             f"触发={trig['kind']}({trig['date'].strftime('%m-%d')})收盘压线下；"
             f"前置下跌-{detail.get('impulse_gain', 0) * 100:.0f}%，中期趋势向下")

    row = base.make_result(
        symbol=symbol,
        direction='做空',
        pattern='平台线回抽',
        zone=zone,
        event_date=df.iloc[shelf['first_touch']]['Date'],
        confirm_date=trig['date'],
        pullback_date=trig['date'],
        price=close_last,
        fib618=shelf['line'] - MM_TARGETS[1] * base_height,
        volume_feature='量缩' if vol_shrink else '量平/放量',
        slowdown_feature=('上穿跌回' if trig['kind'] == 'reclaim' else '触线未破') + ('+假突破' if shake else ''),
        score=score,
        logic=logic,
        recent_windows=_build_windows(df, shelf, trig),
    )
    row.update({
        'trigger_kind': trig['kind'],
        'trigger_idx': int(trig['idx']),
        'shelf_line': shelf['line'],
        'shelf_band': shelf['band'],
        'shelf_band_rel': shelf['band_rel'],
        'touch_count': n_touch,
        'touch_dates': shelf['touch_dates'],
        'touch_prices': shelf['touch_prices'],
        'shakeout_date': shake['date'] if shake else None,
        'shakeout_depth_atr': shake['depth_atr'] if shake else None,
        'atr': shelf['atr'],
        'atr_pct': round(atr_pct * 100, 2),
        'stop': round(stop, 2),
        'target_272': round(shelf['line'] - MM_TARGETS[0] * base_height, 2),
        'target_618': round(shelf['line'] - MM_TARGETS[1] * base_height, 2),
        'target_full': round(shelf['line'] - MM_TARGETS[2] * base_height, 2),
        'last_close': round(close_last, 2),
        'score_detail': json.dumps({kk: round(vv, 1) for kk, vv in detail.items()}, ensure_ascii=False),
    })
    return row


def _shelf_in_context(df: pd.DataFrame, shelf: dict, bullish: bool, detail: dict) -> bool:
    """C 的趋势语境硬条件：
       1) elevation：shelf 必须明显高于「shelf 形成之前的深底」（做多 ≥15%）。
          这判的是用户图1/图2/图3 左半段那种「从深底涨上来之后的高位平台」，
          不能用 shelf 自身的近端最低点（深 V 假摔会把它打穿，导致自我否定）。
       2) pos：shelf 在近 60 根区间里不能贴地板 —— 防止在崩盘下跌途中接刀。
       3) impulse：首个触碰前有一段 >=12% 的拉升（用户图左侧那段上涨）。"""
    ft = int(shelf['first_touch'])
    pre_start = max(0, ft - PRE_SHELF_LOOKBACK)
    pre_seg = df.iloc[pre_start:ft]
    if len(pre_seg) < 20:
        return False
    if bullish:
        extreme = float(pre_seg['Low'].min())
        elevation = (shelf['line'] - extreme) / extreme if extreme > 0 else -1.0
    else:
        extreme = float(pre_seg['High'].max())
        elevation = (extreme - shelf['line']) / extreme if extreme > 0 else -1.0
    pos = rel_pos_of_line(df, shelf['line'], CONTEXT_LOOKBACK, bullish)
    gain = impulse_gain_before(df, ft, IMPULSE_LOOKBACK, bullish)
    detail['shelf_elevation'] = round(elevation, 4)
    detail['shelf_pos'] = round(pos, 3)
    detail['impulse_gain'] = round(gain, 4)
    if elevation < 0 or elevation < SHELF_MIN_ELEVATION:
        return False
    if pos < 0 or pos < CONTEXT_SHELF_MIN_POS:
        return False
    if gain < 0 or gain < IMPULSE_MIN_GAIN:
        return False
    return True


def _build_windows(df: pd.DataFrame, shelf: dict, trig: dict) -> list[dict]:
    """把 shelf 的触碰点聚成窗口，交给 base.add_liquidity_band_to_windows 做流动性分带。
       代表日 = 窗口内**最贴近平台线**的那天，而不是「簇内最低价」（往往是深 V 假摔那天）。"""
    points = [{'idx': int(idx), 'price_level': float(p)}
              for idx, p in zip(shelf['touches'], shelf['touch_prices']) if int(idx) <= trig['idx']]
    points.append({'idx': int(trig['idx']), 'price_level': float(trig['extreme'])})
    windows = base.build_recent_windows(df, points, bullish=True, max_windows=3, max_gap_days=5)
    for w in windows:
        s, e = w['start_date'], w['end_date']
        cand = [p for p in points if s <= df.iloc[p['idx']]['Date'].strftime('%Y-%m-%d') <= e]
        if cand:
            best = min(cand, key=lambda p: abs(p['price_level'] - shelf['line']))
            w['representative_date'] = df.iloc[best['idx']]['Date'].strftime('%Y-%m-%d')
            w['representative_price'] = round(float(best['price_level']), 2)
    return base.add_liquidity_band_to_windows(df, windows)


def add_liquidity_windows_compat(df: pd.DataFrame, box: dict, trigger_idx: int) -> list[dict]:
    """line_scan 的箱体结构也产出 recent_windows（供流动性分带 / 多日期显示复用同一下游管道）。"""
    points = []
    for key in ('floor', 'ceil'):
        line = box.get(key)
        if not line:
            continue
        for i, p in line['touches']:
            if i <= trigger_idx:
                points.append({'idx': int(i), 'price_level': float(p)})
    if not points:
        return []
    points.append({'idx': int(trigger_idx),
                   'price_level': float(df.iloc[trigger_idx]['Low'])})
    windows = base.build_recent_windows(df, points, bullish=True, max_windows=3, max_gap_days=5)
    return base.add_liquidity_band_to_windows(df, windows)


def scan_shelf_dataset(stage2: dict, mapped: dict, stderr_path: str) -> tuple[list, int, int]:
    results = []
    long_count = short_count = 0
    for ys, df in stage2.items():
        try:
            sym = mapped.get(ys, ys)
            lr = scan_shelf_long(sym, df)
            sr = scan_shelf_short(sym, df)
            if lr:
                results.append(lr)
                long_count += 1
            if sr:
                results.append(sr)
                short_count += 1
        except Exception as e:
            base.append_log(stderr_path, f"SHELF_SCAN_ERROR {ys} {e}\n{traceback.format_exc()}")
    return results, long_count, short_count


# ---------------------------------------------------------------------------
# 独立 CLI：便于本地 smoke test / 调参 / 上传前自测
# ---------------------------------------------------------------------------
def _resolve_symbols_from_universe(max_symbols: int) -> list[str]:
    """与原实现同一股票池逻辑（优先本地缓存），只做 Yahoo-friendly 过滤。"""
    cache = MODULE_DIR / 'data' / 'universe' / 'us_symbols.csv'
    if cache.exists():
        uni = pd.read_csv(cache)
        if 'Symbol' not in uni.columns and 'ACT Symbol' in uni.columns:
            uni = uni = uni.rename(columns={'ACT Symbol': 'Symbol'})
        uni['Symbol'] = uni['Symbol'].astype(str).str.upper()
        if 'name' in uni.columns:
            keep = uni.apply(lambda r: base.is_regular_security(
                r['Symbol'], r.get('name', ''), bool(r.get('etf', False)), bool(r.get('test_issue', False))), axis=1)
            uni = uni[keep]
        syms = uni['Symbol'].tolist()
    else:
        nasdaq = base.parse_nasdaq_listed(base.fetch_text(base.NASDAQ_LISTED_URL))
        other = base.parse_other_listed(base.fetch_text(base.OTHER_LISTED_URL))
        uni = base.pd.concat([nasdaq, other], ignore_index=True).drop_duplicates(subset=['Symbol'])
        uni['keep'] = uni.apply(lambda r: base.is_regular_security(
            r['Symbol'], r['name'], bool(r['etf']), bool(r['test_issue'])), axis=1)
        syms = uni[uni['keep']]['Symbol'].tolist()
    excl_file = MODULE_DIR / 'config' / 'exclude_symbols.txt'
    excl = set()
    if excl_file.exists():
        for raw in excl_file.read_text(encoding='utf-8').splitlines():
            s = raw.strip().upper()
            if s and not s.startswith('#'):
                excl |= {s, s.replace('.', '-'), s.replace('-', '.')}
    monthly = MODULE_DIR / 'data' / 'universe' / 'monthly_excluded_symbols.json'
    if monthly.exists():
        payload = json.loads(monthly.read_text(encoding='utf-8'))
        for s in payload.get('generated_symbols', []) or []:
            s = str(s).strip().upper()
            if s:
                excl |= {s, s.replace('.', '-'), s.replace('-', '.')}
    bad = base.load_known_bad_symbols()
    syms = [s for s in syms if s.upper() not in excl and base.is_probably_yahoo_friendly_symbol(str(s).upper())
            and s.upper() not in bad]
    if max_symbols and max_symbols > 0:
        syms = syms[:max_symbols]
    return syms


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description='Shelf-based pullback scanner (A/B/C)')
    ap.add_argument('--max-symbols', type=int, default=int(os.environ.get('SHELF_SCAN_MAX_SYMBOLS', '200')))
    ap.add_argument('--symbols', default=os.environ.get('SHELF_SCAN_FORCE_SYMBOLS', ''),
                    help='逗号分隔的股票代码，跳过股票池（用于自测指定标的）')
    ap.add_argument('--out-dir', default=os.environ.get('SHELF_SCAN_OUT', 'output/shelf'))
    ap.add_argument('--stderr-path', default='')
    ap.add_argument('--local-data', default='', help='离线模式：读取 pkl 里的 {yahoo_symbol: df}')
    ap.add_argument('--dump-data', default='', help='联网模式：把 stage2 数据存成 pkl 供离线调参')
    ap.add_argument('--stage1-period', default='1mo')
    ap.add_argument('--stage2-period', default=os.environ.get('SHELF_SCAN_STAGE2_PERIOD', '1y'))
    ap.add_argument('--render-charts', action='store_true', default=os.environ.get('SHELF_SCAN_CHARTS') == '1')
    ap.add_argument('--top-n', type=int, default=int(os.environ.get('SHELF_SCAN_TOPN', '40')))
    args = ap.parse_args(argv)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stderr_path = args.stderr_path or str(out_dir / 'shelf_scan.stderr.log')
    open(stderr_path, 'w').close()

    if args.local_data:
        stage2 = pickle.loads(Path(args.local_data).read_bytes())
        mapped = {ys: ys.replace('-', '.') for ys in stage2}
        universe_total = len(stage2)
        base.append_log(stderr_path, f"OFFLINE_MODE file={args.local_data} symbols={len(stage2)}")
    else:
        if args.symbols:
            syms = [s.strip().upper() for s in args.symbols.split(',') if s.strip()]
        else:
            syms = _resolve_symbols_from_universe(args.max_symbols)
        mapped = {base.yahoo_symbol(s): s for s in syms}
        universe_total = len(syms)
        base.append_log(stderr_path, f"STAGE1_START universe={len(syms)}")
        stage1, miss1 = base.download_bars(list(mapped.keys()), args.stage1_period, stderr_path,
                                           batch=int(os.environ.get('SHELF_STAGE1_BATCH', '120')), phase='STAGE1')
        liquid = []
        for ys, df in stage1.items():
            x = df.dropna(subset=['Close', 'Volume']).reset_index(drop=True)
            if len(x) == 0:
                continue
            adv = base.trailing_avg_dollar_volume(x, len(x) - 1, days=20)
            if adv is not None and adv >= 20_000_000:
                liquid.append(ys)
        base.append_log(stderr_path, f"STAGE1_DONE ok={len(stage1)} liquid={len(liquid)} misses={len(miss1)}")
        if not liquid:
            print('STAGE1 无流动性标的（多为 Yahoo 不可达）。先在有代理处 --dump-data，再本地 --local-data 调参。')
            return 2
        stage2, miss2 = base.download_bars(liquid, args.stage2_period, stderr_path,
                                           batch=int(os.environ.get('SHELF_STAGE2_BATCH', '100')), phase='STAGE2')
        if args.dump_data:
            Path(args.dump_data).write_bytes(pickle.dumps(stage2))
            base.append_log(stderr_path, f"STAGE2_DUMPED {len(stage2)} -> {args.dump_data}")

    results, long_n, short_n = scan_shelf_dataset(stage2, mapped, stderr_path)
    # 排序口径与 us_pattern_scan.list_sort_key 一致：**回调日倒序为主键，同回调日比分数**，
    # 再按事件日/确认日倒序（2026-11-10 晚三定稿：当晚 M 版一度改成评分优先，已按用户要求退回）
    results.sort(key=lambda x: (x['_sort_pullback'], float(x.get('score') or 0.0),
                                x['_sort_event'], x['_sort_confirm']), reverse=True)
    dedup = []
    seen = set()
    for r in results:
        key = (r['symbol'], r['direction'])
        if key in seen:
            continue
        seen.add(key)
        dedup.append(r)

    charts_dir = out_dir / 'charts'
    rendered = 0
    if args.render_charts:
        for r in dedup[:args.top_n]:
            ys = base.yahoo_symbol(r['symbol'])
            if ys in stage2:
                png = charts_dir / f"{r['symbol']}_{r['direction']}.png"
                if render_shelf_chart(stage2[ys], r, png):
                    r['chart'] = str(png)
                    rendered += 1

    write_diag_csv(dedup, out_dir / 'shelf_scan_candidates.csv')
    payload = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'scanner': 'shelf_scan (A/B/C)',
        'universe_total': universe_total,
        'deep_scan_count': len(stage2),
        'candidate_total': len(results),
        'long_candidates': long_n,
        'short_candidates': short_n,
        'charts_rendered': rendered,
        'params': {k: v for k, v in globals().items()
                   if k.isupper() and k not in ('MODULE_DIR',) and isinstance(v, (int, float, str, tuple))},
        'stderr_log': stderr_path,
        'results': dedup,
    }
    (out_dir / 'shelf_scan.json').write_text(
        json.dumps(payload, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    print(json.dumps({k: payload[k] for k in ('universe_total', 'deep_scan_count', 'candidate_total',
                                              'long_candidates', 'short_candidates', 'charts_rendered')},
                     ensure_ascii=False, indent=2))
    for r in dedup[:args.top_n]:
        print(f"{r['symbol']:<7} {r['direction']} {r['pattern']} trigger={r['pullback_date']} "
              f"kind={r['trigger_kind']} shelf={r['shelf_line']} touches={r['touch_count']} "
              f"shakeout={r['shakeout_date']} stop={r['stop']} t618={r['target_618']} score={r['score']:.1f}")
    return 0


if __name__ == '__main__':
    sys.exit(main())
