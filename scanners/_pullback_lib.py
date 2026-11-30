"""_pullback_lib — pullback 掃描器（retest_scan.py）實際用到的 base/shelf/line 工具函數。

來源（逐行照抄，只改 import 與去掉非判定路徑的東西）：
  * us_pattern_scan.py（retest 裡的 `base`）：SWING_WINDOW / pct_diff /
    trailing_avg_dollar_volume / liquidity_band_from_avg_dollar_volume /
    add_liquidity_band_to_windows / build_recent_windows / frame_health +
    資料門禁常量（MIN_VALID_BARS_STAGE2 / DROP_ZERO_FLAT_BARS）
  * shelf_scan.py（retest 裡的 `v1`）：atr_of / find_pivots_uncapped
  * line_scan.py（retest 裡的 `L2`）：leg_points / volume_profile_zone + ZP_* 常量

砍掉的函數（確認 retest 判定路徑完全沒用到）：
  us_pattern_scan：fetch_text / parse_nasdaq_listed / parse_other_listed /
    load_known_bad_symbols / is_probably_yahoo_friendly_symbol / is_regular_security /
    yahoo_symbol / chunked / split_into_shards / append_log / download_bars /
    local_extrema / avg_body / avg_tr / score_confirm_day /
    reference_close_n_trading_days_ago / passes_direction_filter_on_idx /
    filter_recent_windows_by_direction（retest 只用 add_liquidity_band_to_windows，不做方向過濾）/
    date_to_index / find_platform_zone / find_chip_dense_zone /
    _recent_desc_break_from_anchors / _recent_asc_break_from_anchors /
    _fallback_desc_anchors / _fallback_asc_anchors /
    find_recent_desc_trendline_break / find_recent_asc_trendline_break /
    qualifies_reclaim_after_fib_break_long / qualifies_reclaim_after_fib_break_short /
    nearest_swing_high / nearest_swing_low / calc_20d_slope_bonus /
    get_week52_high_low / calc_week52_proximity_bonus_long / _short /
    calc_pullback_depth_bonus / check_pullback_20d_filter_long / _short /
    valid_double_bottom_structure / valid_double_top_structure / make_result /
    clone_row_for_liquidity_band（榜單段用，新流程由 combine.py 負責）/
    list_sort_key / render_markdown_report / scan_stage2_dataset / scan_long / scan_short / main /
    gate_frames（門禁改在 scan_symbol 內按單股做，語義與 frame_health 一致）
  shelf_scan：rel_pos_of_line / impulse_gain_before / find_shelf / detect_shakeout /
    find_trigger / higher_low_bonus / render_shelf_chart / trend_ok_percentile /
    scan_shelf_long / scan_shelf_short / _shelf_in_context / _build_windows /
    scan_shelf_dataset / main（retest 只 import v1.atr_of 與 v1.find_pivots_uncapped）
  line_scan：find_lines / support_zone / trigger_candidates / scan_line_long /
    scan_line_short / scan_line_dataset / _line_at 與 BOX_*/PIVOT_*/MIN_LINE_* 常量
    （retest 只用 L2.leg_points 與 L2.volume_profile_zone）
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- us_pattern_scan（base）

SWING_WINDOW = 3                       # base.SWING_WINDOW（分形左右確認根數）

# base 的資料門禁常量（env 可覆蓋，口徑與原倉一致）
MIN_VALID_BARS_STAGE1 = int(os.environ.get('MIN_VALID_BARS_STAGE1', '20'))
MIN_VALID_BARS_STAGE2 = int(os.environ.get('MIN_VALID_BARS_STAGE2', '170'))
DROP_ZERO_FLAT_BARS = os.environ.get('DROP_ZERO_FLAT_BARS', '1') == '1'


def pct_diff(a, b):
    denom = (abs(a)+abs(b))/2.0
    return abs(a-b)/denom if denom else 999


def trailing_avg_dollar_volume(df, idx, days=5):
    if idx < 0 or idx >= len(df):
        return None
    left = max(0, idx - days + 1)
    seg = df.iloc[left:idx+1].dropna(subset=['Close', 'Volume'])
    if len(seg) == 0:
        return None
    dv = seg['Close'].astype(float) * seg['Volume'].astype(float)
    if len(dv) == 0:
        return None
    return float(dv.mean())


def liquidity_band_from_avg_dollar_volume(avg_dollar_volume):
    if avg_dollar_volume is None or not np.isfinite(avg_dollar_volume):
        return None
    if avg_dollar_volume >= 50_000_000:
        return '50m_plus'
    if avg_dollar_volume >= 20_000_000:
        return '20m_to_50m'
    return None


def add_liquidity_band_to_windows(df, windows):
    """為窗口添加流動性分組信息（不進行方向過濾）"""
    if not windows:
        return []
    date_to_idx = {
        pd.Timestamp(row['Date']).strftime('%Y-%m-%d'): i
        for i, row in df.iterrows()
    }
    result = []
    for w in windows:
        rep_date = w.get('representative_date')
        if not rep_date:
            continue
        idx = date_to_idx.get(str(rep_date))
        if idx is None:
            continue
        avg_dollar_volume = trailing_avg_dollar_volume(df, idx, days=20)
        liquidity_band = liquidity_band_from_avg_dollar_volume(avg_dollar_volume)
        if not liquidity_band:
            continue
        new_w = dict(w)
        avg_dollar_volume_val = float(avg_dollar_volume if avg_dollar_volume is not None else 0.0)
        new_w['avg_20d_dollar_volume'] = round(avg_dollar_volume_val, 2)
        new_w['liquidity_band'] = liquidity_band
        result.append(new_w)
    return result


def build_recent_windows(df, points, bullish=True, max_windows=3, max_gap_days=3):
    if not points:
        return []
    ordered = sorted(points, key=lambda x: x['idx'])
    grouped = []
    current = [ordered[0]]
    for point in ordered[1:]:
        prev_date = df.iloc[current[-1]['idx']]['Date']
        point_date = df.iloc[point['idx']]['Date']
        gap_days = int((point_date - prev_date).days)
        if gap_days <= max_gap_days:
            current.append(point)
        else:
            grouped.append(current)
            current = [point]
    grouped.append(current)

    out = []
    for group in grouped[-max_windows:]:
        if bullish:
            rep = min(group, key=lambda x: (x['price_level'], x['idx']))
        else:
            rep = max(group, key=lambda x: (x['price_level'], -x['idx']))
        out.append({
            'start_date': df.iloc[group[0]['idx']]['Date'].strftime('%Y-%m-%d'),
            'end_date': df.iloc[group[-1]['idx']]['Date'].strftime('%Y-%m-%d'),
            'representative_date': df.iloc[rep['idx']]['Date'].strftime('%Y-%m-%d'),
            'representative_price': round(float(rep['price_level']), 2),
            'count': len(group),
        })
    return out


def frame_health(df, stderr_path: str = '', tag: str = ''):
    '''清洗單只日線幀並給出有效根數（原 us_pattern_scan.frame_health 口徑）。
    返回 (清洗後的幀, 有效根數, 丟棄的全 NaN 行數, 丟棄的平 bar 數)。
    只刪行、不補值、不前向填充。'''
    if df is None or len(df) == 0:
        return df, 0, 0, 0
    sub = [c for c in ('Open', 'High', 'Low', 'Close', 'Volume') if c in df.columns]
    d = df.dropna(subset=sub)
    dropped_nan = int(len(df) - len(d))
    dropped_flat = 0
    if DROP_ZERO_FLAT_BARS and len(d) > 0:
        flat = ((d['Volume'].fillna(0) <= 0) & (d['Open'] == d['High']) &
                (d['High'] == d['Low']) & (d['Low'] == d['Close']))
        dropped_flat = int(flat.sum())
        if dropped_flat > 0:
            d = d[~flat]
    d = d.reset_index(drop=True)
    return d, len(d), dropped_nan, dropped_flat


# ---------------------------------------------------------------- shelf_scan（v1）

def atr_of(df: pd.DataFrame, period: int = 20) -> float:
    """ATR 均值（與原 avg_tr 同一算法，取最近 period 根）。無效時返回 -1。"""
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


def find_pivots_uncapped(df: pd.DataFrame, kind: str, lookback: int,
                         window: int = SWING_WINDOW):
    """局部極值，**不做 base.local_extrema 的 `idxs[-10:]` 截斷**。"""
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


# ---------------------------------------------------------------- line_scan（L2）

ZP_LOOKBACK = 90              # 籌碼分布回看根數
ZP_BINS = 24                  # 價格分檔數
ZP_TOP_WEIGHT = 0.45          # 取權重合計前 45% 的價格檔作為密集區
ZP_HALF_LIFE_DAYS = 20        # 時間衰減半衰期（越近的成交權重越高）


def leg_points(df: pd.DataFrame, lookback: int, atr: float):
    """把窗口切成「擺動腿(leg)」，取每條腿的極值端點作為畫線錨點。"""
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

    # 補錨點：腿端點會漏掉「腿內部的小轉折點」。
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


def volume_profile_zone(df: pd.DataFrame, idx: int, lookback: int = ZP_LOOKBACK,
                        bins: int = ZP_BINS, top_w: float = ZP_TOP_WEIGHT,
                        flip: bool = False):
    """籌碼密集區（成交量按價格分檔，帶時間半衰期）。返回 None 表示無有效分布。"""
    left = max(0, idx - lookback + 1)
    seg = df.iloc[left:idx + 1].dropna(subset=['High', 'Low', 'Close', 'Volume'])
    if len(seg) < 20:
        return None
    vols = seg['Volume'].astype(float).to_numpy()
    if float(np.nansum(vols)) <= 0:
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
