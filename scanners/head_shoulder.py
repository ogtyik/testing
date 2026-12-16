"""head_shoulder — 雙頂→破底翻→回調買點／雙底→假突破→回調賣點（＋fallback）偵測器。

由 head-shoulder 倉的 us_pattern_scan.py（2,350 行）逐行忠實移植（CONTRACT §3）：
判定邏輯、全部常數與打分照抄原檔（scan_long 1465-1823 / scan_short 1825-2181 /
build_long_pullback_after_double_top 940-1137 / build_short_right_shoulder_after_double_bottom
1140-1341 及其用到的 local_extrema / find_chip_dense_zone / find_platform_zone /
趨勢線函數）。改動只有四類：

  1) import 來源與資料介面：df = 已按 8mo 切片、已復權的 OHLCV（DatetimeIndex）。
     原檔 frame 帶 'Date' 欄（download_bars 產物），本模組在 scan_symbol 入口把
     df.index 寫成 'Date' 欄，其後所有 ``df.iloc[k]['Date']`` 原樣保留（同一
     Timestamp，值不變），並丟掉 AdjClose（偵測器不得使用）。
  2) 去重鍵修復：做多、做空各留最高分一條；本模組不做「按 symbol 單鍵去重」
     （原聚合段 run_scan.sh 行 362-368 的缺陷不複製），同股多空兩條都保留。
  3) 新增 stop/target 輸出：原 scan_long/scan_short/build_* 已算出 stop_price、
     target1、target2 但沒寫進記錄 → 選中候補時把內部 idx 與水準記入 '_hs_idx'，
     scan_symbol 轉成 Hit.levels（stop / targets）與 detail 的 stop_price /
     target_1 / target_2 / risk_reward_2 / fib50，以及 CONTRACT §4 的 marks
     （雙頂或雙底三點 path+point、破底翻日/回調日/趨勢線突破日 vline、
     fib50/fib618 hline、chip 區 rect、stop/target hline、entry point）。
  4) 原檔行 1768/2127 的 ``score += LONG_SPAN_BONUS`` 引用了一個从未定義的常數
     （NameError）。原流水線 scan_stage2_dataset 以 per-symbol try/except 吞掉它，
     該股做多＋做空兩條一齊丢；新流程 scanner_worker 的 per-symbol try/except
     語義相同，故此處在同一位置丢出同名 NameError（忠实照抄）。
     若要修掉這個缺陷（該條改拿 +0 分並繼續跑），在 scan_config.yaml 的
     scanners.head_shoulder 段加 ``fix_missing_long_span_bonus: true``。

股票池／抓數／榜單分帶／30m 富化排程由 core + worker + combine 負責；
本模組只保留可選的 enrich_hits_intraday(hits)（預設不在流程內）。
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from .fake_breakout import (RULES_LEGACY, atr_at, feet_params, feet_pair_ok,
                            neck_already_broken, neck_any_broken, neck_depth_ok,
                            neckline_candidates, neck_prev_tol, neck_vs_prev_structure_ok,
                            prev_structure_level,
                            resolve_rules, signal_on_open_side, zone_hold_ok)

SCANNER = "head_shoulder"
DEFAULT_PERIOD = "8mo"
MIN_BARS = 90

# ---- 原檔模組級常數（行 23-42，逐字照抄）----
SWING_WINDOW = 3
SHORT_TREND_LOOKBACK = 30
LONG_TREND_LOOKBACK = 90
LONG_TERM_TREND_BONUS = 5
LONG_SPAN_BONUS_PER_10D = 1   # 每 10 日加 1 分
LONG_SPAN_BONUS_MAX = 15       # 上限 15 分
DIRECTION_FILTER_DAYS = 5
DIRECTION_FILTER_MIN_PCT = 1.0

# 籌碼密集區參數
CHIP_LOOKBACK = 80             # 籌碼密集區看回 80 日

# ---- 箱體幾何參數（2026-11-30：只影響畫出来的 marks，不改命中判定/分數；
#      cfg（scan_config.yaml 的 scanners.head_shoulder 段）可用
#      chip_box_bars 覆蓋）----
#      舊 rect 掛「回調日前 80 根」（CHIP_LOOKBACK），但 chip 帶實際是
#      find_chip_dense_zone(df, confirm_idx/recent_valley_idx, lookback=30)
#      算出来的 → 画窗改掛 30 根並錨到真正的推導日，日期與數值才自洽。
#      chip 帶寬恒 ≥1.2%（find_chip_dense_zone: width=max(…, peak*0.006)，
#      帶 = peak±width），不會出現 <0.5% 窄帶，故不需要 hline 降級。
CHIP_BOX_BARS = 30             # 籌碼密集區 rect 画窗根數 = 推導该帶的 lookback

# 30m 信號參數
INTRADAY_30M_BONUS = 8         # 30m 信號加分降為 8 分
INTRADAY_30M_MAX_HOURS_AFTER = 36  # 回調日當日或次日上午 (約 36 小時內)

# 確認日燭線品質參數
CONFIRM_BODY_DIR_BONUS = 3
CONFIRM_BODY_SIZE_BONUS = 3
CONFIRM_VOLUME_BONUS = 3

# 原檔硬編碼判定常數（雙頂/雙底間隔、價差、破底翻窗口、confirm 窗口、急跌門檻）
DOUBLE_GAP_MIN = 20            # top2_idx - 80 <= top1_idx <= top2_idx - 20
DOUBLE_GAP_MAX = 80
DOUBLE_PCT_MAX = 0.02          # pct_diff(兩頂) <= 0.02
BREAK_RECLAIM_WINDOW = 46      # top2+1..top2+46 内找破底，其後 6 根内收回
RECLAIM_FOLLOW_BARS = 6
CONFIRM_SEARCH_BARS = 31       # reclaim+2..reclaim+30
CONFIRM_RECENT_BARS = 35       # confirm 須在最近 35 根内
CONFIRM_RISE_MIN_PCT = 6.0
FALLBACK_MOVE_MIN_PCT = 12.0   # fallback 急跌/急漲 >= 12%
PULLBACK_WINDOW_MIN = 5        # fallback 回調窗口 top2+5..top2+31
PULLBACK_WINDOW_MAX = 31
REBOUND_FOLLOW_BARS = 6        # 1-5 根内重新轉強/轉弱
SUPPORT_COUNT_MIN = 1
# ---- 規則 9（2026-12-02 使用者指令）：回調達 0.618 附近＋籌碼/支撐 → 直接出信號 ----
#   雙頂回調：回踩低點在 fib618 ±FIB_DIRECT_TOUCH_PCT% 之內，且「左邊有籌碼密集區 /
#     左下方有籌碼密集區（密集帶整體在低點之下 ≤FIB_DIRECT_CHIP_BELOW_MAX_PCT%）/
#     到達上升趨勢線支撐」任一條成立 → 不必等 1–5 日內重新轉強，也不必「跌穿 0.618 後 5 根內收回」。
#   雙底回抽鏡像（密集帶在高點之上＝右上方籌碼墙、到達下降趨勢線阻力）。
#   開關 = rules['fib_direct_signal']（production 預設開、legacy 關）；
#   容忍帶可用 scan_config.yaml 的 scanners.head_shoulder 段覆蓋：
#     fib_direct_touch_pct / fib_direct_chip_below_max_pct
FIB_DIRECT_TOUCH_PCT = 2.0
FIB_DIRECT_CHIP_BELOW_MAX_PCT = 8.0
# 「到達 0.618」在回調方向上允許多深：0.786 = 從 0.618 一路到 0.786 回撤位都算回到位
#   （CRUS 2026-11-20 低點比 0.618 再深 2.3%，用 ±2% 的對稱帶會漏掉，信號拖到 11-25）
FIB_DIRECT_DEEP_RATIO = 0.786
# 信號日偏好：回調第一次到達位置就出信號；後到的那一根要「明顯更好」（超過這個分差）才准搶走
FIB_DIRECT_EARLY_SLACK = 20.0

# ---- 兩腳配對 / 形態失效參數（2026-12-01；與 fake_breakout / pullback 共用語意，
#      參數與判據實作在 scanners/fake_breakout.py，這裡只引用）----
#      原倉口徑已是「兩頂/兩底相隔 20–80 根、價差 ≤2%（DOUBLE_GAP_MIN/MAX、DOUBLE_PCT_MAX）」，
#      production 再與 cfg 的 feet_min_bars / feet_max_bars / feet_max_level_diff_pct **取交集**
#      （較緊的一家生效，預設 effective = 間隔 20–80 根、價差 ≤2%），不放鬆原口徑；
#      多組可配對的腳中偏好「價差最小」的一組。
#      規則 3：雙頂的頸線 = 兩頂之間的谷低點（valley_low）；雙底的頸線 = 兩腳之間的峰高點
#      （peak_high）。在形態自身的破底翻日／假突破日（含；fallback 無該事件 → 以右腳日為錨）
#      之前，收盤已越過頸線 break_invalid_pct% 或連續 break_invalid_streak 根在頸線另一側
#      → 該雙頂/雙底作廢（不進榜、不画線）。


def get_list_filters() -> dict:
    """榜單門檻沿用原倉：主掃描段無 score/置信門檻（分帶在 combine），回 {}。"""
    return {}


# ---------------------------------------------------------------- 輔助函數（照抄原檔）

def local_extrema(df: pd.DataFrame, kind: str, lookback=90, window=SWING_WINDOW):
    sdf = df.tail(lookback).reset_index(drop=True)
    arr = sdf['Low'].to_numpy() if kind == 'low' else sdf['High'].to_numpy()
    idxs = []
    for i in range(window, len(sdf)-window):
        segment = arr[i-window:i+window+1]
        if kind == 'low':
            if arr[i] == np.nanmin(segment):
                if int(np.argmin(segment)) == window:
                    idxs.append(i)
        else:
            if arr[i] == np.nanmax(segment):
                if int(np.argmax(segment)) == window:
                    idxs.append(i)
    return sdf, idxs[-10:]


def avg_body(df):
    s = (df['Close'] - df['Open']).abs()
    return float(s.mean()) if len(s) else 0.0


def avg_tr(df):
    prev_close = df['Close'].shift(1)
    tr = pd.concat([
        df['High'] - df['Low'],
        (df['High'] - prev_close).abs(),
        (df['Low'] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return float(tr.mean()) if len(tr.dropna()) else 0.0


def score_confirm_day(df, idx, bullish=True):
    if idx <= 0 or idx >= len(df):
        return 0.0
    row = df.iloc[idx]
    trailing = df.iloc[max(0, idx-20):idx]
    body = abs(row['Close'] - row['Open'])
    avg20_body = avg_body(trailing)
    avg20_vol = float(trailing['Volume'].mean()) if len(trailing) else 0.0
    score = 0.0
    if bullish and row['Close'] > row['Open']:
        score += CONFIRM_BODY_DIR_BONUS
    if (not bullish) and row['Close'] < row['Open']:
        score += CONFIRM_BODY_DIR_BONUS
    if avg20_body > 0 and body > avg20_body:
        score += CONFIRM_BODY_SIZE_BONUS
    if avg20_vol > 0 and row['Volume'] > avg20_vol:
        score += CONFIRM_VOLUME_BONUS
    return score


def reference_close_n_trading_days_ago(df, idx, days=DIRECTION_FILTER_DAYS):
    ref_idx = idx - days
    if idx < 0 or idx >= len(df) or ref_idx < 0:
        return None
    return float(df.iloc[ref_idx]['Close'])


def passes_direction_filter_on_idx(df, idx, bullish=True, days=DIRECTION_FILTER_DAYS, min_pct=DIRECTION_FILTER_MIN_PCT):
    ref_close = reference_close_n_trading_days_ago(df, idx, days=days)
    if ref_close is None:
        return False
    current_close = float(df.iloc[idx]['Close'])
    pct = (current_close / ref_close - 1.0) * 100.0
    if bullish:
        return pct >= min_pct
    return pct <= -min_pct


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


def filter_recent_windows_by_direction(df, windows, bullish=True, days=DIRECTION_FILTER_DAYS, min_pct=DIRECTION_FILTER_MIN_PCT):
    filtered = []
    if not windows:
        return filtered
    date_to_idx = {
        pd.Timestamp(row['Date']).strftime('%Y-%m-%d'): i
        for i, row in df.iterrows()
    }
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
        filtered.append(new_w)
    return filtered


def date_to_index(df, date_str):
    matches = df.index[df['Date'].dt.strftime('%Y-%m-%d') == str(date_str)].tolist()
    return matches[0] if matches else None


def find_platform_zone(series, around_idx, direction='long'):
    left = max(0, around_idx - 10)
    right = min(len(series), around_idx + 1)
    seg = series.iloc[left:right]
    if len(seg) == 0:
        return None
    return float(seg.quantile(0.35)), float(seg.quantile(0.65))


def find_chip_dense_zone(df, around_idx, lookback=CHIP_LOOKBACK, bins=24):
    left = max(0, around_idx - lookback + 1)
    seg = df.iloc[left:around_idx+1].dropna(subset=['High', 'Low', 'Close', 'Volume'])
    if len(seg) < 8:
        return None
    price_low = float(seg['Low'].min())
    price_high = float(seg['High'].max())
    if not np.isfinite(price_low) or not np.isfinite(price_high) or price_high <= price_low:
        return None
    edges = np.linspace(price_low, price_high, bins + 1)
    weights = np.zeros(bins, dtype=float)
    for _, row in seg.iterrows():
        lo = float(row['Low'])
        hi = float(row['High'])
        vol = max(float(row['Volume']), 0.0)
        if not np.isfinite(lo) or not np.isfinite(hi) or hi < lo:
            continue
        if hi == lo:
            idx = int(np.clip(np.searchsorted(edges, lo, side='right') - 1, 0, bins - 1))
            weights[idx] += vol
            continue
        touched = np.where((edges[:-1] < hi) & (edges[1:] > lo))[0]
        if len(touched) == 0:
            idx = int(np.clip(np.searchsorted(edges, (lo + hi) / 2.0, side='right') - 1, 0, bins - 1))
            weights[idx] += vol
            continue
        span = hi - lo
        for idx in touched:
            overlap = max(0.0, min(hi, edges[idx + 1]) - max(lo, edges[idx]))
            if overlap > 0:
                weights[idx] += vol * (overlap / span)
    if float(weights.sum()) <= 0:
        return None
    peak_idx = int(np.argmax(weights))
    peak_mid = float((edges[peak_idx] + edges[peak_idx + 1]) / 2.0)
    width = max((price_high - price_low) / bins * 1.5, peak_mid * 0.006)
    return peak_mid - width, peak_mid + width, peak_mid


def _recent_desc_break_from_anchors(df, confirm_idx, anchors, min_gap=3, overshoot_tol=0.0075):
    if len(anchors) < 2:
        return None
    for b in range(len(anchors) - 1, 0, -1):
        for a in range(b - 1, -1, -1):
            idx1, p1 = anchors[a]
            idx2, p2 = anchors[b]
            if idx2 - idx1 < min_gap or p2 >= p1:
                continue
            slope = (p2 - p1) / (idx2 - idx1)
            line_at_confirm = p1 + slope * (confirm_idx - idx1)
            close_confirm = float(df.iloc[confirm_idx]['Close'])
            if close_confirm <= line_at_confirm:
                continue
            seg_ok = True
            for t in range(idx1 + 1, confirm_idx):
                line_t = p1 + slope * (t - idx1)
                if float(df.iloc[t]['Close']) > line_t * (1.0 + overshoot_tol):
                    seg_ok = False
                    break
            if not seg_ok:
                continue
            prev_idx = max(idx2, confirm_idx - 3)
            prev_close = float(df.iloc[prev_idx]['Close']) if prev_idx < confirm_idx else float(df.iloc[confirm_idx - 1]['Close'])
            line_prev = p1 + slope * (prev_idx - idx1)
            recent_touch = prev_close <= line_prev * (1.0 + overshoot_tol)
            return {
                'anchor1': idx1,
                'anchor2': idx2,
                'line_value': line_at_confirm,
                'recent_touch': recent_touch,
            }
    return None


def _recent_asc_break_from_anchors(df, confirm_idx, anchors, min_gap=3, overshoot_tol=0.0075):
    if len(anchors) < 2:
        return None
    for b in range(len(anchors) - 1, 0, -1):
        for a in range(b - 1, -1, -1):
            idx1, p1 = anchors[a]
            idx2, p2 = anchors[b]
            if idx2 - idx1 < min_gap or p2 <= p1:
                continue
            slope = (p2 - p1) / (idx2 - idx1)
            line_at_confirm = p1 + slope * (confirm_idx - idx1)
            close_confirm = float(df.iloc[confirm_idx]['Close'])
            if close_confirm >= line_at_confirm:
                continue
            seg_ok = True
            for t in range(idx1 + 1, confirm_idx):
                line_t = p1 + slope * (t - idx1)
                if float(df.iloc[t]['Close']) < line_t * (1.0 - overshoot_tol):
                    seg_ok = False
                    break
            if not seg_ok:
                continue
            prev_idx = max(idx2, confirm_idx - 3)
            prev_close = float(df.iloc[prev_idx]['Close']) if prev_idx < confirm_idx else float(df.iloc[confirm_idx - 1]['Close'])
            line_prev = p1 + slope * (prev_idx - idx1)
            recent_touch = prev_close >= line_prev * (1.0 - overshoot_tol)
            return {
                'anchor1': idx1,
                'anchor2': idx2,
                'line_value': line_at_confirm,
                'recent_touch': recent_touch,
            }
    return None


def _fd_touch_pct(cfg) -> float:
    return float((cfg or {}).get('fib_direct_touch_pct', FIB_DIRECT_TOUCH_PCT))


def _fd_deep_ratio(cfg) -> float:
    return float((cfg or {}).get('fib_direct_deep_ratio', FIB_DIRECT_DEEP_RATIO))


def _fd_early_slack(cfg) -> float:
    return float((cfg or {}).get('fib_direct_early_slack', FIB_DIRECT_EARLY_SLACK))


def _fd_chip_pct(cfg) -> float:
    return float((cfg or {}).get('fib_direct_chip_below_max_pct', FIB_DIRECT_CHIP_BELOW_MAX_PCT))


def _fallback_desc_anchors(seg, start, max_points=12):
    highs = seg['High'].astype(float)
    ranked = sorted(range(len(seg) - 1), key=lambda i: (float(highs.iloc[i]), -i), reverse=True)
    out = []
    seen = set()
    for idx in ranked:
        if idx in seen:
            continue
        seen.add(idx)
        out.append((start + idx, float(highs.iloc[idx])))
        if len(out) >= max_points:
            break
    out.sort(key=lambda x: x[0])
    return out


def _fallback_asc_anchors(seg, start, max_points=12):
    lows = seg['Low'].astype(float)
    ranked = sorted(range(len(seg) - 1), key=lambda i: (float(lows.iloc[i]), i))
    out = []
    seen = set()
    for idx in ranked:
        if idx in seen:
            continue
        seen.add(idx)
        out.append((start + idx, float(lows.iloc[idx])))
        if len(out) >= max_points:
            break
    out.sort(key=lambda x: x[0])
    return out


def find_recent_desc_trendline_break(df, confirm_idx, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW):
    start = max(0, confirm_idx - lookback)
    seg = df.iloc[start:confirm_idx+1].reset_index(drop=True)
    _, highs = local_extrema(seg, 'high', lookback=len(seg), window=window)
    anchors = [(start + idx, float(seg.iloc[idx]['High'])) for idx in highs]
    result = _recent_desc_break_from_anchors(df, confirm_idx, anchors)
    if result is not None:
        result['source'] = 'swing'
        return result
    fallback_anchors = _fallback_desc_anchors(seg, start)
    result = _recent_desc_break_from_anchors(df, confirm_idx, fallback_anchors)
    if result is not None:
        result['source'] = 'fallback'
        return result
    return None


def find_recent_asc_trendline_break(df, confirm_idx, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW):
    start = max(0, confirm_idx - lookback)
    seg = df.iloc[start:confirm_idx+1].reset_index(drop=True)
    _, lows = local_extrema(seg, 'low', lookback=len(seg), window=window)
    anchors = [(start + idx, float(seg.iloc[idx]['Low'])) for idx in lows]
    result = _recent_asc_break_from_anchors(df, confirm_idx, anchors)
    if result is not None:
        result['source'] = 'swing'
        return result
    fallback_anchors = _fallback_asc_anchors(seg, start)
    result = _recent_asc_break_from_anchors(df, confirm_idx, fallback_anchors)
    if result is not None:
        result['source'] = 'fallback'
        return result
    return None


def qualifies_reclaim_after_fib_break_long(df, fib618, idx, max_days=5):
    close = float(df.iloc[idx]['Close'])
    low = float(df.iloc[idx]['Low'])
    if not (close < fib618 and low < fib618):
        return True, False
    end = min(len(df) - 1, idx + max_days)
    for j in range(idx + 1, end + 1):
        row = df.iloc[j]
        prev = df.iloc[j - 1]
        bullish_candle = float(row['Close']) > float(row['Open']) and float(row['Close']) >= fib618
        gap_reclaim = float(row['Open']) >= fib618 and float(prev['Close']) < fib618
        if bullish_candle or gap_reclaim:
            return True, True
    return False, False


def qualifies_reclaim_after_fib_break_short(df, fib618, idx, max_days=5):
    close = float(df.iloc[idx]['Close'])
    high = float(df.iloc[idx]['High'])
    if not (close > fib618 and high > fib618):
        return True, False
    end = min(len(df) - 1, idx + max_days)
    for j in range(idx + 1, end + 1):
        row = df.iloc[j]
        prev = df.iloc[j - 1]
        bearish_candle = float(row['Close']) < float(row['Open']) and float(row['Close']) <= fib618
        gap_reclaim = float(row['Open']) <= fib618 and float(prev['Close']) > fib618
        if bearish_candle or gap_reclaim:
            return True, True
    return False, False


def nearest_swing_high(df, start_idx, end_idx):
    if end_idx <= start_idx:
        return None
    seg = df.iloc[start_idx:end_idx+1]
    if len(seg) == 0:
        return None
    idx = int(seg['High'].idxmax())
    return idx


def nearest_swing_low(df, start_idx, end_idx):
    if end_idx <= start_idx:
        return None
    seg = df.iloc[start_idx:end_idx+1]
    if len(seg) == 0:
        return None
    idx = int(seg['Low'].idxmin())
    return idx


def pct_diff(a, b):
    denom = (abs(a)+abs(b))/2.0
    return abs(a-b)/denom if denom else 999


def has_higher_high_between(df, left_idx, right_idx, ceiling):
    if right_idx - left_idx <= 1:
        return False
    seg = df.iloc[left_idx + 1:right_idx]
    if len(seg) == 0:
        return False
    return float(seg['High'].max()) > float(ceiling)


def has_lower_low_between(df, left_idx, right_idx, floor):
    if right_idx - left_idx <= 1:
        return False
    seg = df.iloc[left_idx + 1:right_idx]
    if len(seg) == 0:
        return False
    return float(seg['Low'].min()) < float(floor)


def breaks_below_level_after(df, start_idx, level):
    if start_idx >= len(df) - 1:
        return False
    seg = df.iloc[start_idx + 1:]
    if len(seg) == 0:
        return False
    return float(seg['Low'].min()) < float(level)


def breaks_above_level_after(df, start_idx, level):
    if start_idx >= len(df) - 1:
        return False
    seg = df.iloc[start_idx + 1:]
    if len(seg) == 0:
        return False
    return float(seg['High'].max()) > float(level)


def make_result(symbol, direction, pattern, zone, event_date, confirm_date, pullback_date, price, fib618, volume_feature, slowdown_feature, score, logic, recent_windows=None):
    return {
        'symbol': symbol,
        'direction': direction,
        'pattern': pattern,
        'zone': zone,
        'event_date': event_date.strftime('%Y-%m-%d'),
        'confirm_date': confirm_date.strftime('%Y-%m-%d'),
        'pullback_date': pullback_date.strftime('%Y-%m-%d'),
        'price': round(float(price), 2),
        'fib618': round(float(fib618), 2),
        'volume_feature': volume_feature,
        'slowdown_feature': slowdown_feature,
        'score': round(float(score), 1),
        'logic': logic,
        'recent_windows': recent_windows or [],
        '_sort_pullback': pullback_date,
        '_sort_event': event_date,
        '_sort_confirm': confirm_date,
    }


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


# ---------------------------------------------------------------- fallback：雙頂→右側回調買點

def build_long_pullback_after_double_top(symbol, df, top1_idx, top2_idx, valley_idx,
                                         rules: dict | None = None, cfg: dict | None = None):
    top1_high = float(df.iloc[top1_idx]['High'])
    top2_high = float(df.iloc[top2_idx]['High'])
    valley_low = float(df.iloc[valley_idx]['Low'])
    if valley_low >= top2_high:
        return None
    if has_higher_high_between(df, top1_idx, top2_idx, max(top1_high, top2_high)):
        return None
    if breaks_below_level_after(df, top2_idx, valley_low):
        return None

    fib50 = top2_high - 0.5 * (top2_high - valley_low)
    fib618 = top2_high - 0.618 * (top2_high - valley_low)
    if fib50 < fib618:
        fib50, fib618 = fib618, fib50

    recent_valley_search_end = min(len(df) - 1, top2_idx + 31)
    if recent_valley_search_end - (top2_idx + 3) < 3:
        return None

    recent_valley_idx = min(range(top2_idx + 3, recent_valley_search_end), key=lambda idx: float(df.iloc[idx]['Low']))
    recent_valley_low = float(df.iloc[recent_valley_idx]['Low'])
    drop_pct = (top2_high / recent_valley_low - 1.0) * 100.0 if recent_valley_low > 0 else 0.0
    if drop_pct < FALLBACK_MOVE_MIN_PCT:
        return None

    chip_zone = find_chip_dense_zone(df, recent_valley_idx, lookback=30)
    platform_zone = find_platform_zone(df['Close'], recent_valley_idx, direction='long')
    best = None
    pullback_candidates = []
    double_top_mid = (top1_high + top2_high) / 2.0

    for k in range(top2_idx + PULLBACK_WINDOW_MIN, min(len(df) - 1, top2_idx + PULLBACK_WINDOW_MAX)):
        low = float(df.iloc[k]['Low'])
        high = float(df.iloc[k]['High'])
        close = float(df.iloc[k]['Close'])
        if not (low <= float(df.iloc[k - 1]['Low']) and low <= float(df.iloc[k + 1]['Low'])):
            continue

        # 支撐條件先算（規則 9 要在 fib 帶門檻之前拿到；只調順序，判定不變）
        touch_chip = False
        chip_low = chip_high = chip_mid = None
        if chip_zone:
            chip_low, chip_high, chip_mid = chip_zone
            touch_chip = (chip_low * 0.99 <= low <= chip_high * 1.01) or (chip_low * 0.99 <= close <= chip_high * 1.01)
        chip_below_left = bool(chip_high is not None and chip_high < low
                               and (low / chip_high - 1.0) * 100.0 <= _fd_chip_pct(cfg))

        touch_platform = False
        platform_low = platform_high = None
        if platform_zone:
            platform_low, platform_high = platform_zone
            touch_platform = (platform_low * 0.992 <= low <= platform_high * 1.008) or (platform_low * 0.992 <= close <= platform_high * 1.008)

        in_fib_zone = fib618 * 0.995 <= low <= fib50 * 1.005
        # ---- 規則 9（fib618_direct_signal）：回踩低點在 0.618 回撤位 ±tol% 之內，
        #      且「左邊有籌碼密集區」∨「左下方有籌碼密集區」任一條 → 不必回檔進 0.5–0.618 帶就出信號。
        direct_signal = False
        if (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal'):
            _tol = _fd_touch_pct(cfg) / 100.0
            # 回調方向＝往下：允许比 0.618 更深，最深到 fib_direct_deep_ratio 回撤位
            _deep = fib618 - (_fd_deep_ratio(cfg) - 0.618) * abs(fib50 - fib618) / 0.118
            _near = _deep <= low <= fib618 * (1.0 + _tol)
            direct_signal = bool(_near and (touch_chip or chip_below_left))
        if not (in_fib_zone or direct_signal):
            continue
        if low <= valley_low * 1.002:
            continue

        touch_double_top_mid = abs(low / double_top_mid - 1.0) <= 0.03
        touch_recent_drop_low = abs(low / recent_valley_low - 1.0) <= 0.005
        support_count = sum(1 for flag in [touch_chip, touch_platform, touch_double_top_mid, touch_recent_drop_low] if flag)
        if support_count < SUPPORT_COUNT_MIN:
            continue

        rebound_follow_idx = None
        trendline_break = None
        for j in range(k + 1, min(len(df), k + REBOUND_FOLLOW_BARS)):
            if float(df.iloc[j]['Close']) > float(df.iloc[j - 1]['High']):
                trendline_break = find_recent_desc_trendline_break(df, j, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW)
                if trendline_break is None:
                    continue
                rebound_follow_idx = j
                break
        daily_rebound_confirmed = rebound_follow_idx is not None
        needs_intraday_reversal = rebound_follow_idx is None

        vol20 = trailing_avg_dollar_volume(df, k, days=20) or 0.0
        pullback_day_dv = float(df.iloc[k]['Close']) * float(df.iloc[k]['Volume'])
        vol_shrink = vol20 > 0 and pullback_day_dv < vol20
        above_20d_close = False
        close_20d_ago = None
        if k >= 20:
            close_20d_ago = float(df.iloc[k - 20]['Close'])
            above_20d_close = close > close_20d_ago * 1.01

        decline_seg = df.iloc[top2_idx:k + 1]
        slowdown = 0
        if len(decline_seg) >= 4:
            tail_seg = decline_seg.iloc[-3:]
            head_seg = decline_seg.iloc[:-3]
            if len(head_seg) >= 2:
                if avg_body(tail_seg) < avg_body(head_seg) * 0.85:
                    slowdown += 1
                if avg_tr(tail_seg) < avg_tr(head_seg) * 0.90:
                    slowdown += 1

        entry_anchor_idx = rebound_follow_idx if rebound_follow_idx is not None else k
        entry_price = max(float(df.iloc[entry_anchor_idx]['Close']), high)
        if touch_chip and chip_low is not None:
            stop_price = chip_low * 0.985
        elif platform_low is not None:
            stop_price = platform_low * 0.985
        else:
            stop_price = low * 0.985
        risk = entry_price - stop_price
        if risk <= 0:
            continue

        target1 = double_top_mid
        if target1 <= entry_price:
            target1 = max(top2_high, entry_price + max(risk * 1.2, entry_price * 0.03))
        target2 = low + 1.618 * (top2_high - recent_valley_low)
        if target2 <= target1:
            target2 = max(target1 + risk, entry_price + 1.618 * risk)

        bonus = 0.0
        bonus += 10 if touch_chip else 0       # 籌碼密集區 +10
        bonus += 6 if touch_platform else 0    # 平台區 +6
        bonus += 4 if touch_double_top_mid else 0  # 雙頂中軸 +4
        bonus += 8 if in_fib_zone else 0       # Fib 區間 +8
        bonus += 6 if vol_shrink else 0
        bonus += slowdown * 4
        bonus += 5 if above_20d_close else 0
        bonus += 4 if daily_rebound_confirmed and rebound_follow_idx - k <= 2 else 0
        # 長期跨度加分：每 10 日 +1 分，上限 15 分
        long_span_bonus = min((top2_idx - top1_idx) // 10 * LONG_SPAN_BONUS_PER_10D, LONG_SPAN_BONUS_MAX)
        bonus += long_span_bonus
        if needs_intraday_reversal:
            bonus -= 3

        zone_parts = [f"回踩 大升段0.5-0.618 ({fib50:.2f}/{fib618:.2f})"]
        if (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal'):
            if chip_below_left and not touch_chip and chip_low is not None:
                zone_parts.append(f"下方籌碼密集區 {chip_low:.2f}-{chip_high:.2f}")
            if direct_signal:
                zone_parts.append("回調達 0.618 附近＋籌碼即出信號（不要求 1–5 日轉強）")
        if touch_chip and chip_mid is not None:
            zone_parts.append(f"籌碼密集區 {chip_low:.2f}-{chip_high:.2f} / 中軸 {chip_mid:.2f}")
        if touch_platform and platform_low is not None and platform_high is not None:
            zone_parts.append(f"平台區 {platform_low:.2f}-{platform_high:.2f}")
        if touch_double_top_mid:
            zone_parts.append(f"雙頂中軸 {double_top_mid:.2f}")
        if above_20d_close and close_20d_ago is not None:
            zone_parts.append(f"回調價高於20日前收市 {close_20d_ago:.2f}")

        score = 52.0 + bonus + max(0.0, 10.0 - max(0, (top2_idx - top1_idx) - DOUBLE_GAP_MIN) * 0.15)
        score += max(0.0, 10.0 - pct_diff(top1_high, top2_high) * 400.0)
        candidate = make_result(
            symbol=symbol,
            direction='做多',
            pattern='雙頂→右側回調買點',
            zone=' / '.join(zone_parts),
            event_date=df.iloc[valley_idx]['Date'],
            confirm_date=df.iloc[entry_anchor_idx]['Date'],
            pullback_date=df.iloc[k]['Date'],
            price=df.iloc[-1]['Close'],
            fib618=fib618,
            volume_feature='回調量縮' if vol_shrink else '一般',
            slowdown_feature='回調減速' if slowdown >= 1 else '回調正常',
            score=score,
            logic='先找雙頂，再以雙頂之間的主升段低點到第二頂高點量度回調；若第二頂後先出現一段明顯下跌，之後回踩0.5-0.618並靠近籌碼/平台，且1-5日內重新轉強，視作右側回調買點。',
            recent_windows=[],
        )
        candidate.update({
            'entry_price': round(float(entry_price), 2),
            'double_top_1_date': df.iloc[top1_idx]['Date'].strftime('%Y-%m-%d'),
            'double_top_2_date': df.iloc[top2_idx]['Date'].strftime('%Y-%m-%d'),
            'double_top_mid': round(double_top_mid, 2),
            'double_top_gap_days': int(top2_idx - top1_idx),
            'valley_date': df.iloc[valley_idx]['Date'].strftime('%Y-%m-%d'),
            'valley_low': round(valley_low, 2),
            'recent_drop_date': df.iloc[recent_valley_idx]['Date'].strftime('%Y-%m-%d'),
            'recent_drop_low': round(recent_valley_low, 2),
            'trend_break_date': df.iloc[entry_anchor_idx]['Date'].strftime('%Y-%m-%d'),
            'chip_zone_low': round(float(chip_low), 2) if chip_low is not None else None,
            'chip_zone_high': round(float(chip_high), 2) if chip_high is not None else None,
            'chip_zone_mid': round(float(chip_mid), 2) if chip_mid is not None else None,
            'support_flags': {
                'touch_chip': touch_chip,
                'touch_platform': touch_platform,
                'touch_double_top_mid': touch_double_top_mid,
                'touch_recent_drop_low': touch_recent_drop_low,
                'above_20d_close': above_20d_close,
                'close_20d_ago': round(float(close_20d_ago), 2) if close_20d_ago is not None else None,
                'support_count': support_count,
                'fallback_mode': 'double_top_right_side_pullback',
                **({} if not (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal') else {
                    'chip_below_left': chip_below_left,
                    'fib_direct_signal': direct_signal}),
            },
            'risk_reward_1': round(float((target1 - entry_price) / risk), 2) if target1 > entry_price else None,
            'daily_rebound_confirmed': daily_rebound_confirmed,
            'needs_intraday_reversal': needs_intraday_reversal,
        })
        # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
        ctx = {
            'path': 'double_top',
            'foot1_idx': top1_idx, 'foot1_price': top1_high,
            'foot2_idx': top2_idx, 'foot2_price': top2_high,
            'mid_idx': valley_idx, 'mid_price': valley_low,
            'mid_label': '谷底',
            'pullback_idx': k,
            'entry_anchor_idx': entry_anchor_idx,
            'drop_idx': recent_valley_idx,
            'fib50': fib50, 'fib618': fib618,
            'mid_level': double_top_mid, 'mid_level_label': '雙頂中軸',
            'chip_low': chip_low, 'chip_high': chip_high, 'chip_mid': chip_mid,
            'platform_low': platform_low, 'platform_high': platform_high,
            'stop_price': stop_price, 'target_1': target1, 'target_2': target2,
            'entry_price': entry_price, 'risk': risk,
            'main_path': False,
            'fallback_mode': 'double_top_right_side_pullback',
        }
        pullback_candidates.append({'idx': k, 'price_level': low})
        _early = (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal')
        if (best is None
                or candidate['score'] > best['score'] + (_fd_early_slack(cfg) if _early else 0.0)
                or (_early and candidate['score'] >= best['score'] - FIB_DIRECT_EARLY_SLACK
                    and candidate['_sort_pullback'] < best['_sort_pullback'])
                or (math.isclose(candidate['score'], best['score'])
                    and candidate['_sort_pullback'] > best['_sort_pullback'])):
            best = candidate
            best['_hs_idx'] = ctx

    if best is not None:
        best['recent_windows'] = filter_recent_windows_by_direction(
            df,
            build_recent_windows(df, pullback_candidates, bullish=True, max_windows=3, max_gap_days=3),
            bullish=True,
            days=20,
            min_pct=1.0,
        )
    return best


# ---------------------------------------------------------------- fallback：雙底→右肩回調賣點

def build_short_right_shoulder_after_double_bottom(symbol, df, low1_idx, low2_idx, peak_idx,
                                                 rules: dict | None = None, cfg: dict | None = None):
    low1_price = float(df.iloc[low1_idx]['Low'])
    low2_price = float(df.iloc[low2_idx]['Low'])
    peak_high = float(df.iloc[peak_idx]['High'])
    if peak_high <= low2_price:
        return None
    if has_lower_low_between(df, low1_idx, low2_idx, min(low1_price, low2_price)):
        return None
    if breaks_above_level_after(df, low2_idx, peak_high):
        return None

    fib50 = low2_price + 0.5 * (peak_high - low2_price)
    fib618 = low2_price + 0.618 * (peak_high - low2_price)
    if fib50 > fib618:
        fib50, fib618 = fib618, fib50

    recent_peak_search_end = min(len(df) - 1, low2_idx + 31)
    if recent_peak_search_end - (low2_idx + 3) < 3:
        return None

    recent_peak_idx = max(range(low2_idx + 3, recent_peak_search_end), key=lambda idx: float(df.iloc[idx]['High']))
    recent_peak_high = float(df.iloc[recent_peak_idx]['High'])
    rise_pct = (recent_peak_high / low2_price - 1.0) * 100.0 if low2_price > 0 else 0.0
    if rise_pct < FALLBACK_MOVE_MIN_PCT:
        return None

    chip_zone = find_chip_dense_zone(df, recent_peak_idx, lookback=30)
    platform_zone = find_platform_zone(df['Close'], recent_peak_idx, direction='short')
    best = None
    pullback_candidates = []
    double_bottom_mid = (low1_price + low2_price) / 2.0

    for k in range(low2_idx + PULLBACK_WINDOW_MIN, min(len(df) - 1, low2_idx + PULLBACK_WINDOW_MAX)):
        high = float(df.iloc[k]['High'])
        low = float(df.iloc[k]['Low'])
        close = float(df.iloc[k]['Close'])
        if not (high >= float(df.iloc[k - 1]['High']) and high >= float(df.iloc[k + 1]['High'])):
            continue

        # 阻力條件先算（規則 9 要在 fib 帶門檻之前拿到；只調順序，判定不變）
        touch_chip = False
        chip_low = chip_high = chip_mid = None
        if chip_zone:
            chip_low, chip_high, chip_mid = chip_zone
            touch_chip = (chip_low * 0.99 <= high <= chip_high * 1.01) or (chip_low * 0.99 <= close <= chip_high * 1.01)
        chip_above_right = bool(chip_low is not None and chip_low > high
                                and (chip_low / high - 1.0) * 100.0 <= _fd_chip_pct(cfg))

        touch_platform = False
        platform_low = platform_high = None
        if platform_zone:
            platform_low, platform_high = platform_zone
            touch_platform = (platform_low * 0.992 <= high <= platform_high * 1.008) or (platform_low * 0.992 <= close <= platform_high * 1.008)

        in_fib_zone = fib50 * 0.995 <= high <= fib618 * 1.005
        # ---- 規則 9（做空鏡像）：回抽高點在 0.618 回撤位 ±tol% 之內，且右邊／右上方有籌碼密集區
        #      → 不必回抽進 0.5–0.618 帶就出信號。----
        direct_signal = False
        if (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal'):
            _tol = _fd_touch_pct(cfg) / 100.0
            # 回抽方向＝往上：允许比 0.618 更高，最高到 fib_direct_deep_ratio 回撤位
            _deep = fib618 + (_fd_deep_ratio(cfg) - 0.618) * abs(fib50 - fib618) / 0.118
            _near = fib618 * (1.0 - _tol) <= high <= _deep
            direct_signal = bool(_near and (touch_chip or chip_above_right))
        if not (in_fib_zone or direct_signal):
            continue
        if high >= peak_high * 0.998:
            continue

        touch_double_bottom_mid = abs(high / double_bottom_mid - 1.0) <= 0.03
        touch_recent_rally_high = abs(high / recent_peak_high - 1.0) <= 0.005
        support_count = sum(1 for flag in [touch_chip, touch_platform, touch_double_bottom_mid, touch_recent_rally_high] if flag)
        if support_count < SUPPORT_COUNT_MIN:
            continue

        breakdown_follow_idx = None
        trendline_break = None
        for j in range(k + 1, min(len(df), k + REBOUND_FOLLOW_BARS)):
            if float(df.iloc[j]['Close']) < float(df.iloc[j - 1]['Low']):
                trendline_break = find_recent_asc_trendline_break(df, j, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW)
                if trendline_break is None:
                    continue
                if float(df.iloc[j]['Close']) > trendline_break['line_value'] * 1.002:
                    continue
                breakdown_follow_idx = j
                break
        daily_breakdown_confirmed = breakdown_follow_idx is not None
        needs_intraday_reversal = breakdown_follow_idx is None

        vol20 = trailing_avg_dollar_volume(df, k, days=20) or 0.0
        pullback_day_dv = float(df.iloc[k]['Close']) * float(df.iloc[k]['Volume'])
        vol_shrink = vol20 > 0 and pullback_day_dv < vol20
        below_20d_close = False
        close_20d_ago = None
        if k >= 20:
            close_20d_ago = float(df.iloc[k - 20]['Close'])
            below_20d_close = close < close_20d_ago * 0.99

        rise_seg = df.iloc[low2_idx:k + 1]
        slowdown = 0
        if len(rise_seg) >= 4:
            tail_seg = rise_seg.iloc[-3:]
            head_seg = rise_seg.iloc[:-3]
            if len(head_seg) >= 2:
                if avg_body(tail_seg) < avg_body(head_seg) * 0.85:
                    slowdown += 1
                if avg_tr(tail_seg) < avg_tr(head_seg) * 0.90:
                    slowdown += 1

        entry_anchor_idx = breakdown_follow_idx if breakdown_follow_idx is not None else k
        entry_price = min(float(df.iloc[entry_anchor_idx]['Close']), low)
        if touch_chip and chip_high is not None:
            stop_price = chip_high * 1.015
        elif platform_high is not None:
            stop_price = platform_high * 1.015
        else:
            stop_price = high * 1.015
        risk = stop_price - entry_price
        if risk <= 0:
            continue

        target1 = double_bottom_mid
        if target1 >= entry_price:
            target1 = min(low2_price, entry_price - max(risk * 1.2, entry_price * 0.03))
        target2 = high - 1.618 * (high - low2_price)
        if target2 >= target1:
            target2 = min(target1 - risk, entry_price - 1.618 * risk)

        bonus = 0.0
        bonus += 10 if touch_chip else 0       # 籌碼密集區 +10
        bonus += 6 if touch_platform else 0    # 平台區 +6
        bonus += 4 if touch_double_bottom_mid else 0  # 雙底中軸 +4
        bonus += 8 if in_fib_zone else 0       # Fib 區間 +8
        bonus += 6 if vol_shrink else 0
        bonus += slowdown * 4
        bonus += 5 if below_20d_close else 0
        bonus += 4 if daily_breakdown_confirmed and breakdown_follow_idx - k <= 2 else 0
        # 長期跨度加分：每 10 日 +1 分，上限 15 分
        long_span_bonus = min((low2_idx - low1_idx) // 10 * LONG_SPAN_BONUS_PER_10D, LONG_SPAN_BONUS_MAX)
        bonus += long_span_bonus
        if needs_intraday_reversal:
            bonus -= 3

        zone_parts = [f"回抽 大跌段0.5-0.618 ({fib50:.2f}/{fib618:.2f})"]
        if (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal'):
            if chip_above_right and not touch_chip and chip_high is not None:
                zone_parts.append(f"上方籌碼密集區 {chip_low:.2f}-{chip_high:.2f}")
            if direct_signal:
                zone_parts.append("回抽達 0.618 附近＋籌碼即出信號（不要求 1–5 日轉弱）")
        if touch_chip and chip_mid is not None:
            zone_parts.append(f"籌碼密集區 {chip_low:.2f}-{chip_high:.2f} / 中軸 {chip_mid:.2f}")
        if touch_platform and platform_low is not None and platform_high is not None:
            zone_parts.append(f"平台區 {platform_low:.2f}-{platform_high:.2f}")
        if touch_double_bottom_mid:
            zone_parts.append(f"雙底中軸 {double_bottom_mid:.2f}")
        if below_20d_close and close_20d_ago is not None:
            zone_parts.append(f"回抽價低於20日前收市 {close_20d_ago:.2f}")

        score = 52.0 + bonus + max(0.0, 10.0 - max(0, (low2_idx - low1_idx) - DOUBLE_GAP_MIN) * 0.15)
        score += max(0.0, 10.0 - pct_diff(low1_price, low2_price) * 400.0)
        candidate = make_result(
            symbol=symbol,
            direction='做空',
            pattern='雙底→右肩回調賣點',
            zone=' / '.join(zone_parts),
            event_date=df.iloc[peak_idx]['Date'],
            confirm_date=df.iloc[entry_anchor_idx]['Date'],
            pullback_date=df.iloc[k]['Date'],
            price=df.iloc[-1]['Close'],
            fib618=fib618,
            volume_feature='回抽量縮' if vol_shrink else '一般',
            slowdown_feature='回抽減速' if slowdown >= 1 else '回抽正常',
            score=score,
            logic='先找雙底，再以雙底之間的主要跌段高點到第二底低點量度回抽；若後續反彈只到0.5-0.618、靠近籌碼/平台且1-5日內重新跌破短升勢，視作右肩回調賣點。',
            recent_windows=[],
        )
        candidate.update({
            'entry_price': round(float(entry_price), 2),
            'double_bottom_1_date': df.iloc[low1_idx]['Date'].strftime('%Y-%m-%d'),
            'double_bottom_2_date': df.iloc[low2_idx]['Date'].strftime('%Y-%m-%d'),
            'double_bottom_mid': round(double_bottom_mid, 2),
            'double_bottom_gap_days': int(low2_idx - low1_idx),
            'peak_date': df.iloc[peak_idx]['Date'].strftime('%Y-%m-%d'),
            'peak_high': round(peak_high, 2),
            'peak_low': round(float(df.iloc[peak_idx]['Low']), 2),
            'breakout_date': df.iloc[recent_peak_idx]['Date'].strftime('%Y-%m-%d'),
            'fake_breakdown_date': df.iloc[entry_anchor_idx]['Date'].strftime('%Y-%m-%d'),
            'breakout_ref_low': round(low, 2),
            'trend_break_date': df.iloc[entry_anchor_idx]['Date'].strftime('%Y-%m-%d'),
            'chip_zone_low': round(float(chip_low), 2) if chip_low is not None else None,
            'chip_zone_high': round(float(chip_high), 2) if chip_high is not None else None,
            'chip_zone_mid': round(float(chip_mid), 2) if chip_mid is not None else None,
            'support_flags': {
                'touch_chip': touch_chip,
                'touch_platform': touch_platform,
                'touch_double_bottom_mid': touch_double_bottom_mid,
                'touch_recent_rally_high': touch_recent_rally_high,
                'below_20d_close': below_20d_close,
                'close_20d_ago': round(float(close_20d_ago), 2) if close_20d_ago is not None else None,
                'support_count': support_count,
                'fallback_mode': 'double_bottom_right_shoulder',
                **({} if not (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal') else {
                    'chip_above_right': chip_above_right,
                    'fib_direct_signal': direct_signal}),
            },
            'risk_reward_1': round(float((entry_price - target1) / risk), 2) if target1 < entry_price else None,
            'daily_breakdown_confirmed': daily_breakdown_confirmed,
            'needs_intraday_reversal': needs_intraday_reversal,
        })
        # 新增（僅供 marks/levels，不改判定）
        ctx = {
            'path': 'double_bottom',
            'foot1_idx': low1_idx, 'foot1_price': low1_price,
            'foot2_idx': low2_idx, 'foot2_price': low2_price,
            'mid_idx': peak_idx, 'mid_price': peak_high,
            'mid_label': '峰頂',
            'pullback_idx': k,
            'entry_anchor_idx': entry_anchor_idx,
            'drop_idx': recent_peak_idx,
            'fib50': fib50, 'fib618': fib618,
            'mid_level': double_bottom_mid, 'mid_level_label': '雙底中軸',
            'chip_low': chip_low, 'chip_high': chip_high, 'chip_mid': chip_mid,
            'platform_low': platform_low, 'platform_high': platform_high,
            'stop_price': stop_price, 'target_1': target1, 'target_2': target2,
            'entry_price': entry_price, 'risk': risk,
            'main_path': False,
            'fallback_mode': 'double_bottom_right_shoulder',
        }
        pullback_candidates.append({'idx': k, 'price_level': high})
        _early = (rules if rules is not None else resolve_rules(cfg)).get('fib_direct_signal')
        if (best is None
                or candidate['score'] > best['score'] + (_fd_early_slack(cfg) if _early else 0.0)
                or (_early and candidate['score'] >= best['score'] - FIB_DIRECT_EARLY_SLACK
                    and candidate['_sort_pullback'] < best['_sort_pullback'])
                or (math.isclose(candidate['score'], best['score'])
                    and candidate['_sort_pullback'] > best['_sort_pullback'])):
            best = candidate
            best['_hs_idx'] = ctx

    if best is not None:
        best['recent_windows'] = filter_recent_windows_by_direction(
            df,
            build_recent_windows(df, pullback_candidates, bullish=False, max_windows=3, max_gap_days=3),
            bullish=False,
            days=20,
            min_pct=1.0,
        )
    return best


# ---------------------------------------------------------------- 原檔缺失常數 LONG_SPAN_BONUS

def _missing_long_span_bonus(fix: bool = False) -> float:
    """原 us_pattern_scan.py 行 1768 / 2127：``score += LONG_SPAN_BONUS``，
    但该常數在原倉从未定義（只有 LONG_SPAN_BONUS_PER_10D / _MAX）→ NameError。
    原流水線 scan_stage2_dataset 的 per-symbol try/except 吞掉该异常，
    該股做多＋做空兩條一齊丢；新流程 scanner_worker 語義相同，故預設在同一位置
    丢出同名 NameError（忠实照抄）。cfg['fix_missing_long_span_bonus']=True 時
    改為 +0 分並繼續跑（該股結果保留，供修補/對照）。"""
    if fix:
        return 0.0
    raise NameError("name 'LONG_SPAN_BONUS' is not defined")


# ---------------------------------------------------------------- 主路徑：雙頂→破底翻→回調買點

def scan_long(symbol, df, fix_missing_long_span_bonus=False, rules: dict | None = None,
              cfg: dict | None = None):
    if len(df) < 90:
        return None
    rules = rules or resolve_rules(cfg)
    fp = feet_params(cfg)
    df = df.copy().dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(df) < 90:
        return None

    pivot_window = SWING_WINDOW
    pivot_lows = []
    pivot_highs = []
    for i in range(pivot_window, len(df) - pivot_window):
        low_seg = df['Low'].iloc[i-pivot_window:i+pivot_window+1]
        high_seg = df['High'].iloc[i-pivot_window:i+pivot_window+1]
        if float(df.iloc[i]['Low']) == float(low_seg.min()) and int(low_seg.argmin()) == pivot_window:
            pivot_lows.append(i)
        if float(df.iloc[i]['High']) == float(high_seg.max()) and int(high_seg.argmax()) == pivot_window:
            pivot_highs.append(i)

    if len(pivot_highs) < 2 or len(pivot_lows) < 2:
        return None

    candidates = []
    qualifying_pullbacks_all = []

    for top2_idx in pivot_highs:
        if top2_idx < 30 or top2_idx > len(df) - 10:
            continue
        top2_high = float(df.iloc[top2_idx]['High'])
        # ATR14（錨在右頂）：兩腳價差的 ATR 正規化容差與頸線收回容差都用它
        atr14 = atr_at(df, top2_idx, fp['atr_period'])
        neck_reclaimed = False

        top1_candidates = [
            idx for idx in pivot_highs
            if top2_idx - DOUBLE_GAP_MAX <= idx <= top2_idx - DOUBLE_GAP_MIN
            and pct_diff(float(df.iloc[idx]['High']), top2_high) <= DOUBLE_PCT_MAX
        ]
        if rules['feet_pair']:
            # 規則 2（與原倉 20–80 根 / ≤2% 口徑取交集，不放鬆）：超出容差 → 不宣稱雙頂
            top1_candidates = [x for x in top1_candidates
                               if feet_pair_ok(top2_idx - x, float(df.iloc[x]['High']),
                                               top2_high, fp, min_gap=DOUBLE_GAP_MIN,
                                               atr=atr14)]
        if not top1_candidates:
            continue
        if rules['feet_pair']:
            # 多組可配對的頂 → 偏好「價差最小」，同差再偏好間隔靠 15 根（原倉排序）
            top1_idx = min(top1_candidates, key=lambda idx: (
                pct_diff(float(df.iloc[idx]['High']), top2_high), abs((top2_idx - idx) - 15)))
        else:
            top1_idx = min(top1_candidates, key=lambda idx: abs((top2_idx - idx) - 15))
        top1_high = float(df.iloc[top1_idx]['High'])
        if has_higher_high_between(df, top1_idx, top2_idx, max(top1_high, top2_high)):
            continue
        if rules.get('zone_hold') and not rules.get('legacy'):
            # 規則 10（2026-12-04）：右頂之後雙頂上沿被收盤連續上破 ≥2% → M 已向上完成，雙頂作廢
            if not zone_hold_ok(df, top2_idx, max(top1_high, top2_high),
                                fp['invalid_pct'], fp['invalid_streak'], 'top',
                                fp['zone_deep_pct']):
                continue
        double_top_mid = (top1_high + top2_high) / 2.0
        double_top_gap = top2_idx - top1_idx

        valley_candidates = [idx for idx in pivot_lows if top1_idx + 2 <= idx <= top2_idx - 2]
        if not valley_candidates:
            continue
        valley_idx = min(valley_candidates, key=lambda idx: float(df.iloc[idx]['Low']))
        valley_low = float(df.iloc[valley_idx]['Low'])
        valley_high = float(df.iloc[valley_idx]['High'])
        if breaks_below_level_after(df, top2_idx, valley_low):
            continue
        # 防線二【課】：兩頂之間的谷比兩頂均價深超過 neck_max_depth_* → 跨結構配對，不宣稱雙頂
        if rules.get('neck_depth') and not neck_depth_ok(
                valley_low, top1_high, top2_high, atr14,
                fp['neck_max_depth_pct'], fp['neck_max_depth_atr']):
            continue

        breakdown_idx = None
        reclaim_idx = None
        breakdown_ref_high = None
        for j in range(top2_idx + 1, min(len(df) - 1, top2_idx + BREAK_RECLAIM_WINDOW)):
            low_j = float(df.iloc[j]['Low'])
            close_j = float(df.iloc[j]['Close'])
            if low_j > valley_low * 0.997:
                continue
            prev_body_low = min(float(df.iloc[j - 1]['Open']), float(df.iloc[j - 1]['Close']))
            prev_body_high = max(float(df.iloc[j - 1]['Open']), float(df.iloc[j - 1]['Close']))
            for r in range(j, min(len(df), j + RECLAIM_FOLLOW_BARS)):
                close_r = float(df.iloc[r]['Close'])
                if close_r >= prev_body_low or close_r >= valley_low:
                    breakdown_idx = j
                    reclaim_idx = r
                    breakdown_ref_high = prev_body_high
                    break
            if breakdown_idx is not None:
                break
        if rules['neck_invalidate']:
            # 規則 3（已被突破過的雙頂一律失效）：錨點 = 形態自身的破底日
            # （主路徑 breakdown_idx）；找不到破底翻（走 fallback）時以右頂 top2_idx 為錨。
            # 規則 8（pattern_completed_invalidates）：跌破頸線後又收回到頸線之上（≥0.5×ATR14）
            # → 形態沒走完，保留並記 neck_reclaimed。
            # 形態層先做一遍（終點＝信號根 best_pullback_idx；此時未知 → 先用水位 top2_idx／破底翻日），
            # 選出回調點後在下方再用「信號根」複核一次（neck_check_until）。
            _anchor = breakdown_idx if breakdown_idx is not None else top2_idx
            # 加嚴版（neck_all_candidates，預設開）：兩頂之間**每一條**擺動低點都當成頸線候選，
            # 任一在信號日前被收盤跌破 → 雙頂作廢（ALSN 2026-11 那類跨結構配對就是這樣擋掉）。
            _necks = (neckline_candidates(df, top1_idx, top2_idx, 'top', mode=fp['neck_candidate_mode'])
                      if rules.get('neck_all_candidates') else [valley_low])
            # 防線三【課】：左頂之前那段上升結構的頸線（前一擺動低點）若被收盤跌破，
            # 代表兩個頂之間已經走完一段破底，屬於跨結構配對 → 雙頂不作數。
            if rules.get('neck_prev_structure'):
                _pv = prev_structure_level(df, top1_idx, 'top')
                if _pv is not None and not neck_vs_prev_structure_ok(
                        valley_low, _pv[1], 'top', neck_prev_tol(_pv[1], fp['invalid_pct'])):
                    continue   # 防線三：谷底下破左頂之前的擺動低點 → 跨結構配對，不宣稱雙頂
            _bad, _why, _bad_neck, _rec = neck_any_broken(df, _necks, _anchor, 'top',
                                                   fp['invalid_pct'], fp['invalid_streak'],
                                                   fp['invalid_lookback'],
                                                   allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                                                   atr=atr14, start_idx=top1_idx)   # 起點＝左頂（形態自身起點）
            if _bad is not None and not _rec:
                continue          # 頸線（兩頂之間的低點）早已被收盤跌破且未收回 → 雙頂作廢
            neck_reclaimed = bool(_rec)
        if breakdown_idx is None or reclaim_idx is None:
            fallback_candidate = build_long_pullback_after_double_top(symbol, df, top1_idx, top2_idx, valley_idx,
                                                          rules=rules, cfg=cfg)
            if fallback_candidate is not None and rules['pattern_completed']:
                # 規則 8 位置判據（fallback：雙頂→右側回調買點）：買點須仍在頸線之上。
                fctx = fallback_candidate.get('_hs_idx') or {}
                _buy = fctx.get('entry_price')
                if _buy is None and fctx.get('pullback_idx') is not None:
                    _buy = float(df.iloc[int(fctx['pullback_idx'])]['Low'])
                if _buy is not None and not signal_on_open_side(_buy, valley_low, 'top',
                                                                0.5 * float(atr14 or 0.0)):
                    fallback_candidate = None       # 買點掉到頸線之下＝雙頂已走完
                elif rules['neck_invalidate'] and fctx.get('pullback_idx') is not None:
                    # 規則 3 終點＝信號根（回調日）：雙頂的頸線在此之前曾被完成突破 → 一律失效
                    _b3, _w3, _l3, _r3 = neck_any_broken(
                        df, _necks, int(fctx['pullback_idx']), 'top',
                        fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                        allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                        atr=atr14, start_idx=top1_idx)
                    if _b3 is not None and not _r3:
                        fallback_candidate = None
                    else:
                        fctx['neck_reclaimed'] = bool(neck_reclaimed or _r3)
                        fctx['neck_level'] = round(float(valley_low), 4)
                        fctx['signal_point_vs_neck'] = 'above'
                else:
                    fctx['neck_reclaimed'] = bool(neck_reclaimed)
                    fctx['neck_level'] = round(float(valley_low), 4)
                    fctx['signal_point_vs_neck'] = 'above'
            if fallback_candidate is not None:
                candidates.append(fallback_candidate)
            continue

        confirm_idx = None
        trendline_break = None
        rise_start = reclaim_idx
        rise_low = min(float(df.iloc[breakdown_idx]['Low']), float(df.iloc[reclaim_idx]['Low']))
        for j in range(reclaim_idx + 2, min(len(df) - 3, reclaim_idx + CONFIRM_SEARCH_BARS)):
            close_j = float(df.iloc[j]['Close'])
            high_j = float(df.iloc[j]['High'])
            rise_pct = (high_j / rise_low - 1.0) * 100.0 if rise_low > 0 else 0.0
            if rise_pct < CONFIRM_RISE_MIN_PCT:
                continue
            trendline_break = find_recent_desc_trendline_break(df, j, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW)
            if trendline_break is None:
                continue
            confirm_idx = j
            break
        if confirm_idx is None:
            continue
        if confirm_idx < len(df) - CONFIRM_RECENT_BARS:
            continue

        long_term_trend_break = find_recent_desc_trendline_break(df, confirm_idx, lookback=LONG_TREND_LOOKBACK, window=SWING_WINDOW)

        breakout_leg_low = rise_low
        breakout_leg_high = float(df.iloc[confirm_idx]['High'])
        if breakout_leg_high <= breakout_leg_low:
            continue
        fib50 = breakout_leg_high - 0.5 * (breakout_leg_high - breakout_leg_low)
        fib618 = breakout_leg_high - 0.618 * (breakout_leg_high - breakout_leg_low)
        if fib50 < fib618:
            fib50, fib618 = fib618, fib50

        best_pullback_idx = None
        best_score = -1e9
        best_zone_text = f"雙頂壓力 {double_top_mid:.2f}"
        best_volume_feature = '一般'
        best_slowdown_feature = '一般'
        best_entry = None
        best_stop = None
        best_target1 = None
        best_target2 = None
        best_band_mid = None
        best_chip_zone_low = None
        best_chip_zone_high = None
        best_support_flags = {}
        best_ctx = None
        pullback_candidates = []

        chip_zone = find_chip_dense_zone(df, confirm_idx, lookback=30)
        platform_zone = find_platform_zone(df['Close'], confirm_idx, direction='long')
        breakout_vol20 = trailing_avg_dollar_volume(df, confirm_idx, days=20) or 0.0
        breakout_day_dv = float(df.iloc[confirm_idx]['Close']) * float(df.iloc[confirm_idx]['Volume'])
        breakout_volume_feature = '確認放量' if breakout_vol20 > 0 and breakout_day_dv > breakout_vol20 else '確認量平'

        prior_high_idx = nearest_swing_high(df, reclaim_idx, max(reclaim_idx + 1, confirm_idx - 1))
        prior_high = float(df.iloc[prior_high_idx]['High']) if prior_high_idx is not None else None
        support_line = trendline_break['line_value'] if trendline_break is not None else None

        # ---- 規則 9 參數（回調直接出信號的容忍帶；legacy 不套，见 rules['fib_direct_signal']）----
        fd_touch_pct = float((cfg or {}).get('fib_direct_touch_pct', FIB_DIRECT_TOUCH_PCT))
        fd_chip_below_pct = float((cfg or {}).get('fib_direct_chip_below_max_pct',
                                                  FIB_DIRECT_CHIP_BELOW_MAX_PCT))
        fd_deep_ratio = float((cfg or {}).get('fib_direct_deep_ratio', FIB_DIRECT_DEEP_RATIO))

        post_confirm_high = breakout_leg_high
        for k in range(confirm_idx + 2, len(df) - 1):
            low = float(df.iloc[k]['Low'])
            close = float(df.iloc[k]['Close'])
            high = float(df.iloc[k]['High'])
            post_confirm_high = max(post_confirm_high, high)

            # 支撐／共振條件先算（規則 9 要在 fib 門檻之前拿到；只有調順序，判定不變）
            touch_chip = False
            chip_mid = None
            chip_low = None
            chip_high = None
            if chip_zone:
                chip_low, chip_high, chip_mid = chip_zone
                touch_chip = (chip_low * 0.99 <= low <= chip_high * 1.01) or (chip_low * 0.99 <= close <= chip_high * 1.01)
            # 左下方籌碼密集區：整個密集帶在回踩低點之下、且不超過 fd_chip_below_pct% → 下方籌碼墙
            chip_below_left = bool(chip_high is not None and chip_high < low
                                   and (low / chip_high - 1.0) * 100.0 <= fd_chip_below_pct)

            touch_platform = False
            platform_low = None
            platform_high = None
            if platform_zone:
                platform_low, platform_high = platform_zone
                touch_platform = (platform_low * 0.992 <= low <= platform_high * 1.008) or (platform_low * 0.992 <= close <= platform_high * 1.008)

            touch_prior_high = bool(prior_high is not None and abs(low / prior_high - 1.0) <= 0.02)
            touch_support_line = bool(support_line and close >= support_line * 0.995)

            in_fib_zone = fib618 * 0.995 <= low <= fib50 * 1.002
            fib_ok, fib_reclaimed = qualifies_reclaim_after_fib_break_long(df, fib618, k, max_days=5)
            # ---- 規則 9（fib618_direct_signal）：回調摸到 0.618 附近，且左邊／左下方有籌碼密集區
            #      或到達支撐線 → 直接出信號，不要求 1–5 日內轉強、也不要求跌穿 0.618 後 5 根內收回。
            #      沒有這些支撐的，仍走原本「0.5–0.618 帶＋收回」的舊門檻。----
            direct_signal = False
            if rules.get('fib_direct_signal'):
                _deep = fib618 - (fd_deep_ratio - 0.618) * abs(fib50 - fib618) / 0.118
                _near = _deep <= low <= fib618 * (1.0 + fd_touch_pct / 100.0)
                direct_signal = bool(_near and (touch_chip or chip_below_left or touch_support_line))
            if not direct_signal:
                if not in_fib_zone and not fib_reclaimed:
                    continue
                if not fib_ok:
                    continue
            if low <= breakout_leg_low * 1.002:
                continue
            above_20d_close = False
            close_20d_ago = None
            if k >= 20:
                close_20d_ago = float(df.iloc[k - 20]['Close'])
                above_20d_close = close > close_20d_ago * 1.01
            support_count = sum(1 for flag in [touch_chip, touch_platform, touch_prior_high, touch_support_line] if flag)
            if support_count < SUPPORT_COUNT_MIN:
                continue

            if not (low <= float(df.iloc[k-1]['Low']) and low <= float(df.iloc[k+1]['Low'])):
                continue

            rebound_idx = None
            for j in range(k + 1, min(len(df), k + REBOUND_FOLLOW_BARS)):
                if float(df.iloc[j]['Close']) > float(df.iloc[j-1]['High']):
                    rebound_idx = j
                    break
            daily_rebound_confirmed = rebound_idx is not None
            needs_intraday_reversal = rebound_idx is None

            vol20 = trailing_avg_dollar_volume(df, k, days=20) or 0.0
            pullback_day_dv = float(df.iloc[k]['Close']) * float(df.iloc[k]['Volume'])
            vol_shrink = vol20 > 0 and pullback_day_dv < vol20

            rise_seg = df.iloc[max(breakdown_idx, confirm_idx - 8):confirm_idx + 1]
            pb_seg = df.iloc[confirm_idx + 1:k + 1]
            slowdown = 0
            if len(rise_seg) >= 3 and len(pb_seg) >= 2:
                if avg_body(pb_seg) < avg_body(rise_seg) * 0.85:
                    slowdown += 1
                if avg_tr(pb_seg) < avg_tr(rise_seg) * 0.90:
                    slowdown += 1

            bonus = 0.0
            bonus += 10 if touch_chip else 0       # 籌碼密集區 +10 (原 +14)
            bonus += 6 if touch_platform else 0    # 平台區 +6 (原 +8)
            bonus += 4 if touch_prior_high else 0  # 前高 +4 (原 +6)
            bonus += 4 if touch_support_line else 0 # 支撐線 +4 (原 +4)
            bonus += 5 if above_20d_close else 0
            bonus += 6 if touch_chip and touch_platform else 0
            bonus += 8 if in_fib_zone else 0       # Fib 區間 +8 (原 +5)
            bonus += 4 if fib_reclaimed else 0
            bonus += 6 if vol_shrink else 0
            bonus += slowdown * 4
            bonus += min(support_count, 4) * 3
            if daily_rebound_confirmed and rebound_idx - k <= 2:
                bonus += 5
            # 長期跨度加分：每 10 日 +1 分，上限 15 分
            long_span_bonus = min((double_top_gap // 10) * LONG_SPAN_BONUS_PER_10D, LONG_SPAN_BONUS_MAX)
            bonus += long_span_bonus
            if needs_intraday_reversal:
                bonus -= 3

            entry_anchor_idx = rebound_idx if rebound_idx is not None else k
            entry_price = max(float(df.iloc[entry_anchor_idx]['Close']), float(df.iloc[k]['High']))
            stop_price = None
            if touch_chip and chip_low is not None:
                stop_price = chip_low * 0.985
            elif platform_low is not None:
                stop_price = platform_low * 0.985
            elif prior_high is not None and low > prior_high * 0.985:
                stop_price = prior_high * 0.985
            else:
                structural_low = min(low, breakout_leg_low)
                if structural_low < entry_price * 0.985:
                    stop_price = structural_low * 0.985
                else:
                    stop_price = entry_price * 0.95
            risk = entry_price - stop_price
            if risk <= 0:
                continue

            target1 = double_top_mid
            if target1 <= entry_price:
                target1 = max(double_top_mid, post_confirm_high, entry_price + max(risk * 1.2, entry_price * 0.03))
            target2 = low + 1.618 * (breakout_leg_high - breakout_leg_low)
            if target2 <= target1:
                target2 = max(target1 + risk, entry_price + 1.618 * risk)
            rr1 = (target1 - entry_price) / risk if target1 > entry_price else 0.0
            bonus += min(rr1, 4.0) * 6

            pullback_candidates.append({'idx': k, 'price_level': low})
            qualifying_pullbacks_all.append({'idx': k, 'price_level': low})

            if (bonus > best_score + (float((cfg or {}).get('fib_direct_early_slack', FIB_DIRECT_EARLY_SLACK)) if rules.get('fib_direct_signal') else 0.0)
                    or best_pullback_idx is None
                    or (rules.get('fib_direct_signal') and bonus >= best_score - FIB_DIRECT_EARLY_SLACK
                        and k < best_pullback_idx)
                    or (math.isclose(bonus, best_score) and k > best_pullback_idx)):
                best_score = bonus
                best_pullback_idx = k
                best_entry = entry_price
                best_stop = stop_price
                best_target1 = target1
                best_target2 = target2
                best_band_mid = chip_mid
                best_chip_zone_low = chip_low
                best_chip_zone_high = chip_high
                zone_parts = [f"回踩 0.5-0.618 ({fib50:.2f}/{fib618:.2f})"]
                if fib_reclaimed and not in_fib_zone:
                    zone_parts.append('跌穿0.618後5日內收回')
                if touch_chip and chip_mid is not None:
                    zone_parts.append(f"籌碼密集區 {chip_low:.2f}-{chip_high:.2f} / 中軸 {chip_mid:.2f}")
                if touch_platform and platform_low is not None and platform_high is not None:
                    zone_parts.append(f"平台區 {platform_low:.2f}-{platform_high:.2f}")
                if touch_prior_high and prior_high is not None:
                    zone_parts.append(f"前高支撐 {prior_high:.2f}")
                if above_20d_close and close_20d_ago is not None:
                    zone_parts.append(f"回調價高於20日前收市 {close_20d_ago:.2f}")
                if rules.get('fib_direct_signal') and chip_below_left and not touch_chip and chip_low is not None:
                    zone_parts.append(f"下方籌碼密集區 {chip_low:.2f}-{chip_high:.2f}")
                if direct_signal:
                    zone_parts.append("回調達 0.618 附近＋籌碼/支撐即出信號（不要求 1–5 日轉強）")
                best_zone_text = ' / '.join(zone_parts)
                best_volume_feature = '確認放量+回調量縮' if breakout_volume_feature == '確認放量' and vol_shrink else (breakout_volume_feature if not vol_shrink else '回調量縮')
                best_slowdown_feature = '回調減速' if slowdown >= 1 else '回調正常'
                best_support_flags = {
                    'touch_chip': touch_chip,
                    'touch_platform': touch_platform,
                    'touch_prior_high': touch_prior_high,
                    'touch_support_line': touch_support_line,
                    'above_20d_close': above_20d_close,
                    'close_20d_ago': round(float(close_20d_ago), 2) if close_20d_ago is not None else None,
                    'support_count': support_count,
                    'fib_reclaimed': fib_reclaimed,
                    **({} if not rules.get('fib_direct_signal') else {
                        'chip_below_left': chip_below_left,
                        'fib_direct_signal': direct_signal}),
                }
                # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
                best_ctx = {
                    'path': 'double_top',
                    'foot1_idx': top1_idx, 'foot1_price': top1_high,
                    'foot2_idx': top2_idx, 'foot2_price': top2_high,
                    'mid_idx': valley_idx, 'mid_price': valley_low,
                    'mid_label': '谷底',
                    'breakdown_idx': breakdown_idx, 'reclaim_idx': reclaim_idx,
                    'confirm_idx': confirm_idx,
                    'pullback_idx': k,
                    'entry_anchor_idx': entry_anchor_idx,
                    'fib50': fib50, 'fib618': fib618,
                    'mid_level': double_top_mid, 'mid_level_label': '雙頂中軸',
                    'chip_low': chip_low, 'chip_high': chip_high, 'chip_mid': chip_mid,
                    'platform_low': platform_low, 'platform_high': platform_high,
                    'prior_high': prior_high,
                    'stop_price': stop_price, 'target_1': target1, 'target_2': target2,
                    'entry_price': entry_price, 'risk': risk,
                    'leg_low': breakout_leg_low, 'leg_high': breakout_leg_high,
                    'main_path': True,
                    'fallback_mode': None,
                }

        if best_pullback_idx is None:
            continue

        recent_windows = build_recent_windows(df, pullback_candidates, bullish=True, max_windows=3, max_gap_days=3)
        recent_windows = filter_recent_windows_by_direction(df, recent_windows, bullish=True, days=20, min_pct=1.0)
        # 規則 9 開著時不要把信號日改指向「最近那一段」——使用者要的是第一次到達位置的那根
        if recent_windows and not rules.get('fib_direct_signal'):
            filtered_pullback = date_to_index(df, recent_windows[-1]['representative_date'])
            if filtered_pullback is not None:
                best_pullback_idx = filtered_pullback
                if best_ctx is not None:
                    best_ctx['pullback_idx'] = filtered_pullback

        score = 50.0
        score += max(0.0, 10.0 - max(0, double_top_gap - DOUBLE_GAP_MIN) * 0.15)
        score += max(0.0, 12.0 - pct_diff(top1_high, top2_high) * 800.0)
        score += score_confirm_day(df, confirm_idx, bullish=True)
        score += best_score
        if long_term_trend_break is not None:
            score += LONG_TERM_TREND_BONUS
        if double_top_gap >= 60:
            score += _missing_long_span_bonus(fix_missing_long_span_bonus)

        logic = '先找兩個相隔至少20日、頂價差2%內的明顯雙頂；雙頂之間不可出現更高價，第二頂後不可再跌破谷底；其後等待結構確認與趨勢線突破，最後只做回踩0.5-0.618且有籌碼密集區/平台/前高/支撐線共振的第二買點；回調後可用日線重新轉強或同日30m反轉確認。'
        candidate = make_result(
            symbol=symbol,
            direction='做多',
            pattern='雙頂→破底翻→回調買點',
            zone=best_zone_text,
            event_date=df.iloc[breakdown_idx]['Date'],
            confirm_date=df.iloc[confirm_idx]['Date'],
            pullback_date=df.iloc[best_pullback_idx]['Date'],
            price=df.iloc[-1]['Close'],
            fib618=fib618,
            volume_feature=best_volume_feature,
            slowdown_feature=best_slowdown_feature,
            score=score,
            logic=logic,
            recent_windows=recent_windows,
        )
        if rules['pattern_completed']:
            # 規則 8 位置判據：回調買點必須仍在該雙頂的頸線之上（M 還沒走完）。
            # 買點掉到頸線之下（容差 0.5×ATR14）＝雙頂已被完成突破 → 不作回調買點、不画線。
            # 若頸線曾被跌破之後又有效收回（規則 8 的例外）→ 保留，ctx/detail 記 neck_reclaimed。
            _buy = best_entry
            if _buy is None and best_pullback_idx is not None:
                _buy = float(df.iloc[best_pullback_idx]['Low'])
            if _buy is not None and not signal_on_open_side(
                    _buy, valley_low, 'top', 0.5 * float(atr14 or 0.0)):
                continue
            if best_ctx is not None:
                best_ctx['neck_reclaimed'] = bool(neck_reclaimed)
                best_ctx['neck_level'] = round(float(valley_low), 4)
                best_ctx['signal_point_vs_neck'] = 'above'
        if rules['neck_invalidate'] and best_pullback_idx is not None:
            # 規則 3 終點＝信號根：從形態起點（左頂）到回調買點之前，任何一條頸線被「完成突破」→ 雙頂失效
            _b2, _w2, _l2, _r2 = neck_any_broken(
                df, _necks, int(best_pullback_idx), 'top',
                fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                atr=atr14, start_idx=top1_idx)
            if _b2 is not None and not _r2:
                continue
            if _r2:
                neck_reclaimed = True
        candidate.update({
            'entry_price': round(float(best_entry), 2) if best_entry is not None else None,
            'double_top_1_date': df.iloc[top1_idx]['Date'].strftime('%Y-%m-%d'),
            'double_top_2_date': df.iloc[top2_idx]['Date'].strftime('%Y-%m-%d'),
            'double_top_mid': round(float(double_top_mid), 2),
            'double_top_gap_days': int(double_top_gap),
            'valley_date': df.iloc[valley_idx]['Date'].strftime('%Y-%m-%d'),
            'valley_low': round(float(valley_low), 2),
            'valley_high': round(float(valley_high), 2),
            'breakdown_date': df.iloc[breakdown_idx]['Date'].strftime('%Y-%m-%d'),
            'breakdown_reclaim_date': df.iloc[reclaim_idx]['Date'].strftime('%Y-%m-%d'),
            'breakdown_ref_high': round(float(breakdown_ref_high), 2) if breakdown_ref_high is not None else None,
            'trend_break_date': df.iloc[confirm_idx]['Date'].strftime('%Y-%m-%d'),
            'chip_zone_low': round(float(best_chip_zone_low), 2) if best_chip_zone_low is not None else None,
            'chip_zone_high': round(float(best_chip_zone_high), 2) if best_chip_zone_high is not None else None,
            'chip_zone_mid': round(float(best_band_mid), 2) if best_band_mid is not None else None,
            'support_flags': best_support_flags,
            'risk_reward_1': round(float((best_target1 - best_entry) / (best_entry - best_stop)), 2) if best_entry is not None and best_stop is not None and best_target1 is not None and best_entry > best_stop else None,
            'daily_rebound_confirmed': daily_rebound_confirmed,
            'needs_intraday_reversal': needs_intraday_reversal,
        })
        candidate['_hs_idx'] = best_ctx
        candidates.append(candidate)

    if not candidates:
        return None

    candidates.sort(key=lambda x: (x['score'], x['_sort_pullback'], x['_sort_confirm']), reverse=True)
    best = candidates[0]
    best['recent_windows'] = filter_recent_windows_by_direction(
        df,
        build_recent_windows(df, qualifying_pullbacks_all, bullish=True, max_windows=3, max_gap_days=3),
        bullish=True,
        days=20,
        min_pct=1.0,
    )
    return best


# ---------------------------------------------------------------- 主路徑：雙底→假突破→回調賣點

def scan_short(symbol, df, fix_missing_long_span_bonus=False, rules: dict | None = None,
               cfg: dict | None = None):
    if len(df) < 90:
        return None
    rules = rules or resolve_rules(cfg)
    fp = feet_params(cfg)
    df = df.copy().dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(df) < 90:
        return None

    pivot_window = SWING_WINDOW
    pivot_lows = []
    pivot_highs = []
    for i in range(pivot_window, len(df) - pivot_window):
        low_seg = df['Low'].iloc[i-pivot_window:i+pivot_window+1]
        high_seg = df['High'].iloc[i-pivot_window:i+pivot_window+1]
        if float(df.iloc[i]['Low']) == float(low_seg.min()) and int(low_seg.argmin()) == pivot_window:
            pivot_lows.append(i)
        if float(df.iloc[i]['High']) == float(high_seg.max()) and int(high_seg.argmax()) == pivot_window:
            pivot_highs.append(i)

    if len(pivot_highs) < 2 or len(pivot_lows) < 2:
        return None

    candidates = []
    qualifying_pullbacks_all = []

    for low2_idx in pivot_lows:
        if low2_idx < 30 or low2_idx > len(df) - 10:
            continue
        low2_price = float(df.iloc[low2_idx]['Low'])
        # ATR14（錨在右腳）：兩腳價差的 ATR 正規化容差與頸線收回容差都用它
        atr14 = atr_at(df, low2_idx, fp['atr_period'])
        neck_reclaimed = False

        low1_candidates = [
            idx for idx in pivot_lows
            if low2_idx - DOUBLE_GAP_MAX <= idx <= low2_idx - DOUBLE_GAP_MIN
            and pct_diff(float(df.iloc[idx]['Low']), low2_price) <= DOUBLE_PCT_MAX
        ]
        if rules['feet_pair']:
            # 規則 2（與原倉 20–80 根 / ≤2% 口徑取交集，不放鬆）：超出容差 → 不宣稱雙底
            low1_candidates = [x for x in low1_candidates
                               if feet_pair_ok(low2_idx - x, float(df.iloc[x]['Low']),
                                               low2_price, fp, min_gap=DOUBLE_GAP_MIN,
                                               atr=atr14)]
        if not low1_candidates:
            continue
        if rules['feet_pair']:
            # 多組可配對的底 → 偏好「價差最小」，同差再偏好間隔靠 15 根（原倉排序）
            low1_idx = min(low1_candidates, key=lambda idx: (
                pct_diff(float(df.iloc[idx]['Low']), low2_price), abs((low2_idx - idx) - 15)))
        else:
            low1_idx = min(low1_candidates, key=lambda idx: abs((low2_idx - idx) - 15))
        low1_price = float(df.iloc[low1_idx]['Low'])
        if has_lower_low_between(df, low1_idx, low2_idx, min(low1_price, low2_price)):
            continue
        if rules.get('zone_hold') and not rules.get('legacy'):
            # 規則 10（2026-12-04）：右脚之後雙底下沿被收盤連續下破 ≥2% → W 已向下完成，雙底作廢
            if not zone_hold_ok(df, low2_idx, min(low1_price, low2_price),
                                fp['invalid_pct'], fp['invalid_streak'], 'bottom',
                                fp['zone_deep_pct']):
                continue
        double_bottom_mid = (low1_price + low2_price) / 2.0
        double_bottom_gap = low2_idx - low1_idx

        peak_candidates = [idx for idx in pivot_highs if low1_idx + 2 <= idx <= low2_idx - 2]
        if not peak_candidates:
            continue
        peak_idx = max(peak_candidates, key=lambda idx: float(df.iloc[idx]['High']))
        peak_high = float(df.iloc[peak_idx]['High'])
        peak_low = float(df.iloc[peak_idx]['Low'])
        if breaks_above_level_after(df, low2_idx, peak_high):
            continue
        # 防線二【課】：兩腳之間的峰比兩腳均價高超過 neck_max_depth_* → 跨結構配對，不宣稱雙底
        if rules.get('neck_depth') and not neck_depth_ok(
                peak_high, low1_price, low2_price, atr14,
                fp['neck_max_depth_pct'], fp['neck_max_depth_atr']):
            continue

        breakout_idx = None
        reclaim_idx = None
        breakout_ref_low = None
        for j in range(low2_idx + 1, min(len(df) - 1, low2_idx + BREAK_RECLAIM_WINDOW)):
            high_j = float(df.iloc[j]['High'])
            close_j = float(df.iloc[j]['Close'])
            if high_j < peak_high * 1.003:
                continue
            prev_body_low = min(float(df.iloc[j - 1]['Open']), float(df.iloc[j - 1]['Close']))
            prev_body_high = max(float(df.iloc[j - 1]['Open']), float(df.iloc[j - 1]['Close']))
            for r in range(j, min(len(df), j + RECLAIM_FOLLOW_BARS)):
                close_r = float(df.iloc[r]['Close'])
                if close_r <= prev_body_high or close_r <= peak_high:
                    breakout_idx = j
                    reclaim_idx = r
                    breakout_ref_low = prev_body_low
                    break
            if breakout_idx is not None:
                break
        if rules['neck_invalidate']:
            # 規則 3（已被突破過的雙底一律失效）：錨點 = 形態自身的假突破日
            # （主路徑 breakout_idx）；找不到假突破（走 fallback）時以右腳 low2_idx 為錨。
            # 規則 8：突破頸線後又收回到頸線之下 → 形態沒走完，保留並記 neck_reclaimed。
            _anchor = breakout_idx if breakout_idx is not None else low2_idx
            # 加嚴版（neck_all_candidates，預設開）：兩腳之間**每一條**擺動高點都當成頸線候選。
            _necks = (neckline_candidates(df, low1_idx, low2_idx, 'bottom', mode=fp['neck_candidate_mode'])
                      if rules.get('neck_all_candidates') else [peak_high])
            # 防線三【課】：左腳之前那段下降結構的頸線（前一擺動高點）若被收盤突破 → 雙底不作數。
            if rules.get('neck_prev_structure'):
                _pv = prev_structure_level(df, low1_idx, 'bottom')
                if _pv is not None and not neck_vs_prev_structure_ok(
                        peak_high, _pv[1], 'bottom', neck_prev_tol(_pv[1], fp['invalid_pct'])):
                    continue   # 防線三：反彈高點上破左腳之前的擺動高點 → 跨結構配對，不宣稱雙底
            _bad, _why, _bad_neck, _rec = neck_any_broken(df, _necks, _anchor, 'bottom',
                                                   fp['invalid_pct'], fp['invalid_streak'],
                                                   fp['invalid_lookback'],
                                                   allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                                                   atr=atr14, start_idx=low1_idx)   # 起點＝左腳（形態自身起點）
            if _bad is not None and not _rec:
                continue          # 頸線（兩腳之間的峰高點）早已被收盤突破且未收回 → 雙底作廢
            neck_reclaimed = bool(_rec)
        if breakout_idx is None or reclaim_idx is None:
            fallback_candidate = build_short_right_shoulder_after_double_bottom(symbol, df, low1_idx, low2_idx, peak_idx,
                                                                 rules=rules, cfg=cfg)
            if fallback_candidate is not None and rules['pattern_completed']:
                # 規則 8 位置判據（fallback：雙底→右肩回調賣點）：賣點須仍在頸線之下。
                fctx = fallback_candidate.get('_hs_idx') or {}
                _sell = fctx.get('entry_price')
                if _sell is None and fctx.get('pullback_idx') is not None:
                    _sell = float(df.iloc[int(fctx['pullback_idx'])]['High'])
                if _sell is not None and not signal_on_open_side(_sell, peak_high, 'bottom',
                                                                 0.5 * float(atr14 or 0.0)):
                    fallback_candidate = None       # 賣點衝到頸線之上＝雙底已走完
                elif rules['neck_invalidate'] and fctx.get('pullback_idx') is not None:
                    # 規則 3 終點＝信號根（回調日）：雙底的頸線在此之前曾被完成突破 → 一律失效
                    _b3, _w3, _l3, _r3 = neck_any_broken(
                        df, _necks, int(fctx['pullback_idx']), 'bottom',
                        fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                        allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                        atr=atr14, start_idx=low1_idx)
                    if _b3 is not None and not _r3:
                        fallback_candidate = None
                    else:
                        fctx['neck_reclaimed'] = bool(neck_reclaimed or _r3)
                        fctx['neck_level'] = round(float(peak_high), 4)
                        fctx['signal_point_vs_neck'] = 'below'
                else:
                    fctx['neck_reclaimed'] = bool(neck_reclaimed)
                    fctx['neck_level'] = round(float(peak_high), 4)
                    fctx['signal_point_vs_neck'] = 'below'
            if fallback_candidate is not None:
                candidates.append(fallback_candidate)
            continue

        confirm_idx = None
        trendline_break = None
        drop_high = max(float(df.iloc[breakout_idx]['High']), float(df.iloc[reclaim_idx]['High']))
        for j in range(reclaim_idx + 2, min(len(df) - 3, reclaim_idx + CONFIRM_SEARCH_BARS)):
            close_j = float(df.iloc[j]['Close'])
            low_j = float(df.iloc[j]['Low'])
            drop_pct = (drop_high / low_j - 1.0) * 100.0 if low_j > 0 else 0.0
            if drop_pct < CONFIRM_RISE_MIN_PCT:
                continue
            trendline_break = find_recent_asc_trendline_break(df, j, lookback=SHORT_TREND_LOOKBACK, window=SWING_WINDOW)
            if trendline_break is None:
                continue
            confirm_idx = j
            break
        if confirm_idx is None:
            continue
        if confirm_idx < len(df) - CONFIRM_RECENT_BARS:
            continue

        long_term_trend_break = find_recent_asc_trendline_break(df, confirm_idx, lookback=LONG_TREND_LOOKBACK, window=SWING_WINDOW)

        breakout_leg_high = drop_high
        breakout_leg_low = float(df.iloc[confirm_idx]['Low'])
        if breakout_leg_high <= breakout_leg_low:
            continue
        fib50 = breakout_leg_low + 0.5 * (breakout_leg_high - breakout_leg_low)
        fib618 = breakout_leg_low + 0.618 * (breakout_leg_high - breakout_leg_low)
        if fib50 > fib618:
            fib50, fib618 = fib618, fib50

        best_pullback_idx = None
        best_score = -1e9
        best_zone_text = f"雙底支撐 {double_bottom_mid:.2f}"
        best_volume_feature = '一般'
        best_slowdown_feature = '一般'
        best_entry = None
        best_stop = None
        best_target1 = None
        best_target2 = None
        best_band_mid = None
        best_chip_zone_low = None
        best_chip_zone_high = None
        best_support_flags = {}
        best_ctx = None
        pullback_candidates = []

        chip_zone = find_chip_dense_zone(df, confirm_idx, lookback=30)
        platform_zone = find_platform_zone(df['Close'], confirm_idx, direction='short')
        breakout_vol20 = trailing_avg_dollar_volume(df, confirm_idx, days=20) or 0.0
        breakout_day_dv = float(df.iloc[confirm_idx]['Close']) * float(df.iloc[confirm_idx]['Volume'])
        breakout_volume_feature = '確認放量' if breakout_vol20 > 0 and breakout_day_dv > breakout_vol20 else '確認量平'

        prior_low_idx = nearest_swing_low(df, reclaim_idx, max(reclaim_idx + 1, confirm_idx - 1))
        prior_low = float(df.iloc[prior_low_idx]['Low']) if prior_low_idx is not None else None
        resistance_line = trendline_break['line_value'] if trendline_break is not None else None

        # ---- 規則 9 參數（回調直接出信號的容忍帶；legacy 不套，见 rules['fib_direct_signal']）----
        fd_touch_pct = float((cfg or {}).get('fib_direct_touch_pct', FIB_DIRECT_TOUCH_PCT))
        fd_chip_below_pct = float((cfg or {}).get('fib_direct_chip_below_max_pct',
                                                  FIB_DIRECT_CHIP_BELOW_MAX_PCT))
        fd_deep_ratio = float((cfg or {}).get('fib_direct_deep_ratio', FIB_DIRECT_DEEP_RATIO))

        post_confirm_low = breakout_leg_low
        for k in range(confirm_idx + 2, len(df) - 1):
            low = float(df.iloc[k]['Low'])
            close = float(df.iloc[k]['Close'])
            high = float(df.iloc[k]['High'])
            post_confirm_low = min(post_confirm_low, low)

            # 阻力／共振條件先算（規則 9 要在 fib 門檻之前拿到；只有調順序，判定不變）
            touch_chip = False
            chip_mid = None
            chip_low = None
            chip_high = None
            if chip_zone:
                chip_low, chip_high, chip_mid = chip_zone
                touch_chip = (chip_low * 0.99 <= high <= chip_high * 1.01) or (chip_low * 0.99 <= close <= chip_high * 1.01)
            # 右上方籌碼密集區：整個密集帶在回抽高點之上、且不超過 fd_chip_below_pct% → 上方籌碼墙
            chip_above_right = bool(chip_low is not None and chip_low > high
                                    and (chip_low / high - 1.0) * 100.0 <= fd_chip_below_pct)

            touch_platform = False
            platform_low = None
            platform_high = None
            if platform_zone:
                platform_low, platform_high = platform_zone
                touch_platform = (platform_low * 0.992 <= high <= platform_high * 1.008) or (platform_low * 0.992 <= close <= platform_high * 1.008)

            touch_prior_low = bool(prior_low is not None and abs(high / prior_low - 1.0) <= 0.02)
            touch_resistance_line = bool(resistance_line and close <= resistance_line * 1.005)

            in_fib_zone = fib50 * 0.99 <= high <= fib618 * 1.005
            fib_ok, fib_reclaimed = qualifies_reclaim_after_fib_break_short(df, fib618, k, max_days=5)
            # ---- 規則 9（fib618_direct_signal，做空鏡像）：回抽摸到 0.618 附近，且有籌碼密集區
            #      （右邊或右上方）或到達阻力線 → 直接出信號，不要求 1–5 日內重新轉弱。----
            direct_signal = False
            if rules.get('fib_direct_signal'):
                _deep = fib618 + (fd_deep_ratio - 0.618) * abs(fib50 - fib618) / 0.118
                _near = fib618 * (1.0 - fd_touch_pct / 100.0) <= high <= _deep
                direct_signal = bool(_near and (touch_chip or chip_above_right or touch_resistance_line))
            if not direct_signal:
                if not in_fib_zone and not fib_reclaimed:
                    continue
                if not fib_ok:
                    continue
            if high >= breakout_leg_high * 0.998:
                continue
            below_20d_close = False
            close_20d_ago = None
            if k >= 20:
                close_20d_ago = float(df.iloc[k - 20]['Close'])
                below_20d_close = close < close_20d_ago * 0.99
            support_count = sum(1 for flag in [touch_chip, touch_platform, touch_prior_low, touch_resistance_line] if flag)
            if support_count < SUPPORT_COUNT_MIN:
                continue

            if not (high >= float(df.iloc[k-1]['High']) and high >= float(df.iloc[k+1]['High'])):
                continue

            breakdown_follow_idx = None
            for j in range(k + 1, min(len(df), k + REBOUND_FOLLOW_BARS)):
                if float(df.iloc[j]['Close']) < float(df.iloc[j-1]['Low']):
                    breakdown_follow_idx = j
                    break
            daily_breakdown_confirmed = breakdown_follow_idx is not None
            needs_intraday_reversal = breakdown_follow_idx is None

            vol20 = trailing_avg_dollar_volume(df, k, days=20) or 0.0
            pullback_day_dv = float(df.iloc[k]['Close']) * float(df.iloc[k]['Volume'])
            vol_shrink = vol20 > 0 and pullback_day_dv < vol20

            drop_seg = df.iloc[max(breakout_idx, confirm_idx - 8):confirm_idx + 1]
            pb_seg = df.iloc[confirm_idx + 1:k + 1]
            slowdown = 0
            if len(drop_seg) >= 3 and len(pb_seg) >= 2:
                if avg_body(pb_seg) < avg_body(drop_seg) * 0.85:
                    slowdown += 1
                if avg_tr(pb_seg) < avg_tr(drop_seg) * 0.90:
                    slowdown += 1

            bonus = 0.0
            bonus += 10 if touch_chip else 0       # 籌碼密集區 +10 (原 +14)
            bonus += 6 if touch_platform else 0    # 平台區 +6 (原 +8)
            bonus += 4 if touch_prior_low else 0   # 前低 +4 (原 +6)
            bonus += 4 if touch_resistance_line else 0  # 阻力線 +4
            bonus += 5 if below_20d_close else 0
            bonus += 6 if touch_chip and touch_platform else 0
            bonus += 8 if in_fib_zone else 0       # Fib 區間 +8 (原 +5)
            bonus += 4 if fib_reclaimed else 0
            bonus += 6 if vol_shrink else 0
            bonus += slowdown * 4
            bonus += min(support_count, 4) * 3
            if daily_breakdown_confirmed and breakdown_follow_idx - k <= 2:
                bonus += 5
            # 長期跨度加分：每 10 日 +1 分，上限 15 分
            long_span_bonus = min((double_bottom_gap // 10) * LONG_SPAN_BONUS_PER_10D, LONG_SPAN_BONUS_MAX)
            bonus += long_span_bonus
            if needs_intraday_reversal:
                bonus -= 3

            entry_anchor_idx = breakdown_follow_idx if breakdown_follow_idx is not None else k
            entry_price = min(float(df.iloc[entry_anchor_idx]['Close']), float(df.iloc[k]['Low']))
            stop_price = None
            if touch_chip and chip_high is not None:
                stop_price = chip_high * 1.015
            elif platform_high is not None:
                stop_price = platform_high * 1.015
            elif prior_low is not None and high < prior_low * 1.015:
                stop_price = prior_low * 1.015
            else:
                structural_high = max(high, breakout_leg_high)
                if structural_high > entry_price * 1.015:
                    stop_price = structural_high * 1.015
                else:
                    stop_price = entry_price * 1.05
            risk = stop_price - entry_price
            if risk <= 0:
                continue

            target1 = double_bottom_mid
            if target1 >= entry_price:
                target1 = min(double_bottom_mid, post_confirm_low, entry_price - max(risk * 1.2, entry_price * 0.03))
            target2 = high - 1.618 * (breakout_leg_high - breakout_leg_low)
            if target2 >= target1:
                target2 = min(target1 - risk, entry_price - 1.618 * risk)
            rr1 = (entry_price - target1) / risk if target1 < entry_price else 0.0
            bonus += min(rr1, 4.0) * 6

            pullback_candidates.append({'idx': k, 'price_level': high})
            qualifying_pullbacks_all.append({'idx': k, 'price_level': high})

            if (bonus > best_score + (float((cfg or {}).get('fib_direct_early_slack', FIB_DIRECT_EARLY_SLACK)) if rules.get('fib_direct_signal') else 0.0)
                    or best_pullback_idx is None
                    or (rules.get('fib_direct_signal') and bonus >= best_score - FIB_DIRECT_EARLY_SLACK
                        and k < best_pullback_idx)
                    or (math.isclose(bonus, best_score) and k > best_pullback_idx)):
                best_score = bonus
                best_pullback_idx = k
                best_entry = entry_price
                best_stop = stop_price
                best_target1 = target1
                best_target2 = target2
                best_band_mid = chip_mid
                best_chip_zone_low = chip_low
                best_chip_zone_high = chip_high
                zone_parts = [f"回抽 0.5-0.618 ({fib50:.2f}/{fib618:.2f})"]
                if fib_reclaimed and not in_fib_zone:
                    zone_parts.append('升穿0.618後5日內跌回')
                if touch_chip and chip_mid is not None:
                    zone_parts.append(f"籌碼密集區 {chip_low:.2f}-{chip_high:.2f} / 中軸 {chip_mid:.2f}")
                if touch_platform and platform_low is not None and platform_high is not None:
                    zone_parts.append(f"平台區 {platform_low:.2f}-{platform_high:.2f}")
                if touch_prior_low and prior_low is not None:
                    zone_parts.append(f"前低阻力 {prior_low:.2f}")
                if below_20d_close and close_20d_ago is not None:
                    zone_parts.append(f"回抽價低於20日前收市 {close_20d_ago:.2f}")
                if rules.get('fib_direct_signal') and chip_above_right and not touch_chip and chip_high is not None:
                    zone_parts.append(f"上方籌碼密集區 {chip_low:.2f}-{chip_high:.2f}")
                if direct_signal:
                    zone_parts.append("回抽達 0.618 附近＋籌碼/阻力即出信號（不要求 1–5 日轉弱）")
                best_zone_text = ' / '.join(zone_parts)
                best_volume_feature = '確認放量+回抽量縮' if breakout_volume_feature == '確認放量' and vol_shrink else (breakout_volume_feature if not vol_shrink else '回抽量縮')
                best_slowdown_feature = '回抽減速' if slowdown >= 1 else '回抽正常'
                best_support_flags = {
                    'touch_chip': touch_chip,
                    'touch_platform': touch_platform,
                    'touch_prior_low': touch_prior_low,
                    'touch_resistance_line': touch_resistance_line,
                    'below_20d_close': below_20d_close,
                    'close_20d_ago': round(float(close_20d_ago), 2) if close_20d_ago is not None else None,
                    'support_count': support_count,
                    'fib_reclaimed': fib_reclaimed,
                    **({} if not rules.get('fib_direct_signal') else {
                        'chip_above_right': chip_above_right,
                        'fib_direct_signal': direct_signal}),
                }
                # 新增（僅供 marks/levels，不改判定）
                best_ctx = {
                    'path': 'double_bottom',
                    'foot1_idx': low1_idx, 'foot1_price': low1_price,
                    'foot2_idx': low2_idx, 'foot2_price': low2_price,
                    'mid_idx': peak_idx, 'mid_price': peak_high,
                    'mid_label': '峰頂',
                    'breakdown_idx': breakout_idx, 'reclaim_idx': reclaim_idx,
                    'confirm_idx': confirm_idx,
                    'pullback_idx': k,
                    'entry_anchor_idx': entry_anchor_idx,
                    'fib50': fib50, 'fib618': fib618,
                    'mid_level': double_bottom_mid, 'mid_level_label': '雙底中軸',
                    'chip_low': chip_low, 'chip_high': chip_high, 'chip_mid': chip_mid,
                    'platform_low': platform_low, 'platform_high': platform_high,
                    'prior_low': prior_low,
                    'stop_price': stop_price, 'target_1': target1, 'target_2': target2,
                    'entry_price': entry_price, 'risk': risk,
                    'leg_low': breakout_leg_low, 'leg_high': breakout_leg_high,
                    'main_path': True,
                    'fallback_mode': None,
                }

        if best_pullback_idx is None:
            continue

        recent_windows = build_recent_windows(df, pullback_candidates, bullish=False, max_windows=3, max_gap_days=3)
        recent_windows = filter_recent_windows_by_direction(df, recent_windows, bullish=False, days=20, min_pct=1.0)
        if recent_windows and not rules.get('fib_direct_signal'):
            filtered_pullback = date_to_index(df, recent_windows[-1]['representative_date'])
            if filtered_pullback is not None:
                best_pullback_idx = filtered_pullback
                if best_ctx is not None:
                    best_ctx['pullback_idx'] = filtered_pullback

        score = 50.0
        score += max(0.0, 10.0 - max(0, double_bottom_gap - DOUBLE_GAP_MIN) * 0.15)
        score += max(0.0, 12.0 - pct_diff(low1_price, low2_price) * 800.0)
        score += score_confirm_day(df, confirm_idx, bullish=False)
        score += best_score
        if long_term_trend_break is not None:
            score += LONG_TERM_TREND_BONUS
        if double_bottom_gap >= 60:
            score += _missing_long_span_bonus(fix_missing_long_span_bonus)

        logic = '先找兩個相隔至少20日、底價差2%內的明顯雙底；雙底之間不可出現更低價，第二底後不可再升破峰頂；其後等待結構確認與跌破近期上升趨勢線，最後只做回抽0.5-0.618且有籌碼密集區/平台/前低/阻力線共振的第二賣點；回抽後可用日線重新轉弱或同日30m反轉確認。'
        candidate = make_result(
            symbol=symbol,
            direction='做空',
            pattern='雙底→假突破→回調賣點',
            zone=best_zone_text,
            event_date=df.iloc[breakout_idx]['Date'],
            confirm_date=df.iloc[confirm_idx]['Date'],
            pullback_date=df.iloc[best_pullback_idx]['Date'],
            price=df.iloc[-1]['Close'],
            fib618=fib618,
            volume_feature=best_volume_feature,
            slowdown_feature=best_slowdown_feature,
            score=score,
            logic=logic,
            recent_windows=recent_windows,
        )
        if rules['pattern_completed']:
            # 規則 8 位置判據（做空對稱）：回調賣點必須仍在該雙底的頸線之下（W 還沒走完）；
            # 賣點衝到頸線之上（容差 0.5×ATR14）＝雙底已被完成突破 → 不作回調賣點。
            _sell = best_entry
            if _sell is None and best_pullback_idx is not None:
                _sell = float(df.iloc[best_pullback_idx]['High'])
            if _sell is not None and not signal_on_open_side(
                    _sell, peak_high, 'bottom', 0.5 * float(atr14 or 0.0)):
                continue
            if best_ctx is not None:
                best_ctx['neck_reclaimed'] = bool(neck_reclaimed)
                best_ctx['neck_level'] = round(float(peak_high), 4)
                best_ctx['signal_point_vs_neck'] = 'below'
        if rules['neck_invalidate'] and best_pullback_idx is not None:
            # 規則 3 終點＝信號根：從形態起點（左腳）到回調賣點之前，任何一條頸線被「完成突破」→ 雙底失效
            _b2, _w2, _l2, _r2 = neck_any_broken(
                df, _necks, int(best_pullback_idx), 'bottom',
                fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                atr=atr14, start_idx=low1_idx)
            if _b2 is not None and not _r2:
                continue
            if _r2:
                neck_reclaimed = True
        candidate.update({
            'entry_price': round(float(best_entry), 2) if best_entry is not None else None,
            'double_bottom_1_date': df.iloc[low1_idx]['Date'].strftime('%Y-%m-%d'),
            'double_bottom_2_date': df.iloc[low2_idx]['Date'].strftime('%Y-%m-%d'),
            'double_bottom_mid': round(float(double_bottom_mid), 2),
            'double_bottom_gap_days': int(double_bottom_gap),
            'peak_date': df.iloc[peak_idx]['Date'].strftime('%Y-%m-%d'),
            'peak_high': round(float(peak_high), 2),
            'peak_low': round(float(peak_low), 2),
            'breakout_date': df.iloc[breakout_idx]['Date'].strftime('%Y-%m-%d'),
            'fake_breakdown_date': df.iloc[reclaim_idx]['Date'].strftime('%Y-%m-%d'),
            'breakout_ref_low': round(float(breakout_ref_low), 2) if breakout_ref_low is not None else None,
            'trend_break_date': df.iloc[confirm_idx]['Date'].strftime('%Y-%m-%d'),
            'chip_zone_low': round(float(best_chip_zone_low), 2) if best_chip_zone_low is not None else None,
            'chip_zone_high': round(float(best_chip_zone_high), 2) if best_chip_zone_high is not None else None,
            'chip_zone_mid': round(float(best_band_mid), 2) if best_band_mid is not None else None,
            'support_flags': best_support_flags,
            'risk_reward_1': round(float((best_entry - best_target1) / (best_stop - best_entry)), 2) if best_entry is not None and best_stop is not None and best_target1 is not None and best_stop > best_entry else None,
            'daily_breakdown_confirmed': daily_breakdown_confirmed,
            'needs_intraday_reversal': needs_intraday_reversal,
        })
        candidate['_hs_idx'] = best_ctx
        candidates.append(candidate)

    if not candidates:
        return None

    candidates.sort(key=lambda x: (x['score'], x['_sort_pullback'], x['_sort_confirm']), reverse=True)
    best = candidates[0]
    best['recent_windows'] = filter_recent_windows_by_direction(
        df,
        build_recent_windows(df, qualifying_pullbacks_all, bullish=False, max_windows=3, max_gap_days=3),
        bullish=False,
        days=20,
        min_pct=1.0,
    )
    return best


# 原檔 scan_stage2_dataset（行 1443）的照抄版（stderr 日誌改由 worker 分派）。
# 統一流程中由 scanner_worker 直接逐股調 scan_symbol，本函數僅保留對照用。
def scan_stage2_dataset(stage2, mapped, fix_missing_long_span_bonus=False):
    results = []
    long_count = 0
    short_count = 0
    for ys, df in stage2.items():
        try:
            df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
            if len(df) < 120:
                continue
            long_r = scan_long(mapped[ys], df, fix_missing_long_span_bonus, RULES_LEGACY)
            short_r = scan_short(mapped[ys], df, fix_missing_long_span_bonus, RULES_LEGACY)
            if long_r:
                results.append(long_r)
                long_count += 1
            if short_r:
                results.append(short_r)
                short_count += 1
        except Exception:
            continue
    return results, long_count, short_count


# ---------------------------------------------------------------- Hit 組裝（levels + marks）

def _d(df, idx) -> str:
    return pd.Timestamp(df.iloc[idx]['Date']).strftime('%Y-%m-%d')


def _r2(x):
    return None if x is None else round(float(x), 2)


def _build_marks(df, ctx, r, chip_box_bars=CHIP_BOX_BARS, rules: dict | None = None):
    """CONTRACT §4 head_shoulder：
      * 三點 path（頂‑谷‑頂 / 底‑峰‑底）= 頸線 → role 'neckline'（中點的 point 也歸 neckline）；
      * 兩腳/兩頂：**production（預設）** label 寫 左頂/右頂（雙頂）或 左腳/右腳（雙底）
        + 價位 + 日期，role 'top_point'/'foot_point'；**legacy** 保留原「頂1/頂2」「底1/底2」。
      * 多畫一條**連接兩頂（或兩腳）的線**：type=path，端點 = 兩頂/兩腳的 (日期, 價位)，
        role 'tops_line'（雙頂）／'feet_line'（雙底）；規則 2 保證價差 ≤2% → 接近水平。
      * 其後：破底翻日/回調日/趨勢線突破日 vline、fib50/fib618 hline、chip 區 rect、
        stop_price/target_1/target_2 hline、entry point（buy/sell 按 direction）。
    chip rect 的日期窗 = 推導該帶的窗口（錨定 confirm_idx／急跌(漲)日往前
    chip_box_bars 根），不再是 pullback 往前 80 根的錯掛窗。"""
    rules = rules or resolve_rules(None)
    new_marks = bool(rules['marks_new'])
    long = r['direction'] == '做多'
    marks = []
    d1, dm, d2 = _d(df, ctx['foot1_idx']), _d(df, ctx['mid_idx']), _d(df, ctx['foot2_idx'])
    p1, pm, p2 = _r2(ctx['foot1_price']), _r2(ctx['mid_price']), _r2(ctx['foot2_price'])
    if ctx['path'] == 'double_top':
        f_lbl = ('頂1', '頂2') if not new_marks else ('左頂', '右頂')
        role_pt, role_leg, leg_lbl = 'top_point', 'tops_line', '雙頂兩頂連線'
    else:
        f_lbl = ('底1', '底2') if not new_marks else ('左腳', '右腳')
        role_pt, role_leg, leg_lbl = 'foot_point', 'feet_line', '雙底兩腳連線'
    # 三點頸線 path + 三個 point
    _neck_tag = '（曾被突破後已收回）' if ctx.get('neck_reclaimed') else ''
    marks.append({'type': 'path',
                  'pts': [[d1, p1], [dm, pm], [d2, p2]],
                  'label': ('雙頂頸線（兩頂之間的谷低點）' if ctx['path'] == 'double_top'
                            else '雙底頸線（兩腳之間的峰高點）') + _neck_tag,
                  'color': 'structure', 'role': 'neckline'})
    for d, p, lb, role in ((d1, p1, f_lbl[0], role_pt), (dm, pm, ctx['mid_label'], 'neckline'),
                           (d2, p2, f_lbl[1], role_pt)):
        lbl = f'{lb} {p:.2f} {d}' if (new_marks and role == role_pt) else lb
        marks.append({'type': 'point', 'd': d, 'p': p, 'label': lbl,
                      'color': 'structure', 'shape': 'dot', 'role': role})
    # 連接兩腳（兩頂）的線：兩端 y 值 = 兩腳（兩頂）價位，與上面兩個 point 一致
    marks.append({'type': 'path', 'pts': [[d1, p1], [d2, p2]],
                  'label': f'{leg_lbl} {p1:.2f}-{p2:.2f} 價差{pct_diff(p1, p2) * 100:.2f}%',
                  'color': 'structure', 'role': role_leg})

    d_pb = r['pullback_date']
    d_ev = r['event_date']
    d_tb = r.get('trend_break_date') or r['confirm_date']

    if ctx.get('main_path'):
        if long:
            marks.append({'type': 'vline', 'd': _d(df, ctx['breakdown_idx']), 'label': '破底翻日', 'color': 'trigger', 'role': 'trigger'})
            marks.append({'type': 'vline', 'd': _d(df, ctx['reclaim_idx']), 'label': '破底翻收回日', 'color': 'note', 'role': 'note'})
        else:
            marks.append({'type': 'vline', 'd': _d(df, ctx['breakdown_idx']), 'label': '假突破日', 'color': 'trigger', 'role': 'trigger'})
            marks.append({'type': 'vline', 'd': _d(df, ctx['reclaim_idx']), 'label': '假突破跌回日', 'color': 'note', 'role': 'note'})
        marks.append({'type': 'vline', 'd': _d(df, ctx['confirm_idx']), 'label': '趨勢線突破日', 'color': 'note', 'role': 'note'})
    else:
        drop_lbl = '急跌低點日' if long else '急漲高點日'
        marks.append({'type': 'vline', 'd': _d(df, ctx['drop_idx']), 'label': drop_lbl, 'color': 'note', 'role': 'note'})
    marks.append({'type': 'vline', 'd': d_pb, 'label': '回調日' if long else '回抽日', 'color': 'note', 'role': 'note'})
    main_confirm = _d(df, ctx['confirm_idx']) if ctx.get('main_path') else None
    if d_tb and d_tb != main_confirm:
        marks.append({'type': 'vline', 'd': d_tb, 'label': '日線轉強確認日' if long else '日線轉弱確認日', 'color': 'note', 'role': 'note'})

    fib618, fib50 = _r2(ctx['fib618']), _r2(ctx['fib50'])
    band_d1 = d_ev if ctx.get('main_path') else _d(df, ctx['foot2_idx'])
    marks.append({'type': 'hline', 'p': fib618, 'd1': band_d1, 'd2': None, 'label': '回調 0.618', 'color': 'fib', 'role': 'fib'})
    if fib50 is not None:
        marks.append({'type': 'hline', 'p': fib50, 'd1': band_d1, 'd2': None, 'label': '回調 0.5', 'color': 'fib', 'role': 'fib'})

    if ctx.get('chip_low') is not None and ctx.get('chip_high') is not None:
        # 錨定日 = 推導 chip 帶的 find_chip_dense_zone around_idx：
        #   主路徑 = confirm_idx（趨勢線突破/確認日）；fallback = drop_idx（急跌低點/急漲高點日）。
        anchor_idx = int(ctx['confirm_idx'] if ctx.get('main_path') else ctx['drop_idx'])
        a = max(0, anchor_idx - (max(int(chip_box_bars), 3) - 1))
        b = anchor_idx
        lo = _r2(min(ctx['chip_low'], ctx['chip_high']))
        hi = _r2(max(ctx['chip_low'], ctx['chip_high']))
        n = b - a + 1
        _mid = (lo + hi) / 2.0
        w = (hi - lo) / _mid * 100.0 if _mid else 999.0
        anchor_lbl = '趨勢線突破日' if ctx.get('main_path') else ('急跌低點日' if long else '急漲高點日')
        # 箱體/密集帶品質閘（2026-12-03）：原本一律畫「錨點前 N 根」的固定窗口（GPGI 41.6%、
        #   FDXF 26.8%、EVR 24.8% 這種根本不是箱體）。改成找緊緻子窗（高度/核心/drift/之後未被破），
        #   找不到就不畫框；籌碼帶的數值本身仍留在 levels/support 裡，只是不硬畫成箱體。
        _rules = rules or {}
        draw_box = True
        _legacy_rules = bool(_rules.get("legacy")) or _rules is RULES_LEGACY or dict(_rules) == dict(RULES_LEGACY)
        if bool(_rules.get("box_tighten", True)) and not _legacy_rules:
            from core import box_geom as _bg
            _H = df["High"].astype(float).to_numpy() if "High" in df.columns else None
            _L = df["Low"].astype(float).to_numpy() if "Low" in df.columns else None
            _C = df["Close"].astype(float).to_numpy() if "Close" in df.columns else None
            if _H is not None and _C is not None:
                _got = _bg.tight_box(_H, _L, _C, anchor_idx, _rules,
                                     dirn="support" if long else "resistance")
                if _got is None:
                    r["box_dropped"] = 1
                    draw_box = False           # 找不到合格箱體 → 寧可不畫
                else:
                    a, b = int(_got["a"]), int(_got["b"])
                    lo, hi = _r2(_got["lo"]), _r2(_got["hi"])
                    n = _got["bars"]
                    _mid = (lo + hi) / 2.0
                    w = (hi - lo) / _mid * 100.0 if _mid else 999.0
                    anchor_lbl = f'{anchor_lbl}·緊緻化'
                    r["box_tight"] = {"d1": _d(df, a), "d2": _d(df, b), "bars": n,
                                      "height_pct": _got["height_pct"],
                                      "core_pct": _got["core_pct"]}
        if draw_box:
            marks.append({'type': 'rect',
                          'd1': _d(df, a),
                          'd2': _d(df, b),
                          'p1': lo,
                          'p2': hi,
                          'label': (f'籌碼密集區（{anchor_lbl}前{n}根） '
                                    f'區間高{hi:.2f}/低{lo:.2f}·跨{n}根·寬{w:.2f}%'),
                          'color': 'support', 'role': 'box'})

    if ctx.get('stop_price') is not None:
        marks.append({'type': 'hline', 'p': _r2(ctx['stop_price']), 'd1': d_pb, 'd2': None,
                      'label': '止損', 'color': 'stop', 'dash': True, 'role': 'stop'})
    if ctx.get('target_1') is not None:
        marks.append({'type': 'hline', 'p': _r2(ctx['target_1']), 'd1': d_pb, 'd2': None,
                      'label': '目標1', 'color': 'target', 'role': 'target'})
    if ctx.get('target_2') is not None:
        marks.append({'type': 'hline', 'p': _r2(ctx['target_2']), 'd1': d_pb, 'd2': None,
                      'label': '目標2', 'color': 'target', 'role': 'target'})

    if ctx.get('mid_level') is not None:
        marks.append({'type': 'hline', 'p': _r2(ctx['mid_level']), 'd1': d_pb, 'd2': None,
                      'label': ctx['mid_level_label'],
                      'color': 'resist' if long else 'support', 'role': 'target'})

    marks.append({'type': 'point', 'd': r['confirm_date'], 'p': _r2(ctx['entry_price']),
                  'label': '進場', 'color': 'trigger', 'shape': 'buy' if long else 'sell',
                  'role': 'trigger'})
    return marks


def _build_levels(ctx, r, marks_ready):
    long = r['direction'] == '做多'
    f50, f618 = float(ctx['fib50']), float(ctx['fib618'])
    levels = {
        'zone_low': round(min(f50, f618), 2),
        'zone_high': round(max(f50, f618), 2),
        'fib618': float(r['fib618']),
        'fib50': round(f50, 2),
        'entry': _r2(ctx['entry_price']),
    }
    if ctx.get('stop_price') is not None:
        levels['stop'] = _r2(ctx['stop_price'])
    targets = []
    if ctx.get('target_1') is not None:
        targets.append({'price': _r2(ctx['target_1']), 'label': '目標1'})
    if ctx.get('target_2') is not None:
        targets.append({'price': _r2(ctx['target_2']), 'label': '目標2'})
    levels['targets'] = targets
    support, resist = [], []
    if ctx.get('chip_mid') is not None:
        (resist if not long else support).append({'price': _r2(ctx['chip_mid']), 'label': '籌碼密集區中軸'})
    if ctx['path'] == 'double_top':
        support.append({'price': _r2(ctx['mid_price']), 'label': '谷底'})
        if ctx.get('mid_level') is not None:
            resist.append({'price': _r2(ctx['mid_level']), 'label': '雙頂中軸'})
    else:
        if ctx.get('mid_level') is not None:
            support.append({'price': _r2(ctx['mid_level']), 'label': '雙底中軸'})
        resist.append({'price': _r2(ctx['mid_price']), 'label': '峰頂'})
    levels['support'] = [x for x in support if x['price'] is not None]
    levels['resistance'] = [x for x in resist if x['price'] is not None]
    # 頸線（雙頂 = 兩頂之間的谷低點；雙底 = 兩腳之間的峰高點）：規則 3 檢驗的同一個水準
    levels['neckline'] = _r2(ctx.get('mid_price'))
    return levels


def _to_hit(symbol, r, df, chip_box_bars=CHIP_BOX_BARS, rules: dict | None = None):
    """把原 make_result 記錄包裝成 CONTRACT §3 Hit；原欄位全進 detail，
    另補 stop_price/target_1/target_2/risk_reward_2/fib50（原碼已算但未輸出）。"""
    ctx = r.pop('_hs_idx', None) or {}
    detail = dict(r)
    # _sort_* 是 Timestamp（原欄位），轉成字串以便 JSON 序列化（值不變）
    for k in ('_sort_pullback', '_sort_event', '_sort_confirm'):
        if k in detail and not isinstance(detail[k], str):
            detail[k] = str(detail[k])

    entry = ctx.get('entry_price')
    stop = ctx.get('stop_price')
    t1, t2 = ctx.get('target_1'), ctx.get('target_2')
    detail['fib50'] = _r2(ctx.get('fib50')) if ctx.get('fib50') is not None else None
    detail['stop_price'] = _r2(stop)
    detail['target_1'] = _r2(t1)
    detail['target_2'] = _r2(t2)
    if entry is not None and stop is not None and t2 is not None and abs(entry - stop) > 1e-12:
        risk = (entry - stop) if r['direction'] == '做多' else (stop - entry)
        gain = (t2 - entry) if r['direction'] == '做多' else (entry - t2)
        detail['risk_reward_2'] = round(float(gain / risk), 2) if risk > 0 else None
    else:
        detail['risk_reward_2'] = None

    win = (r.get('recent_windows') or [{}])[-1]
    adv = win.get('avg_20d_dollar_volume')
    band = win.get('liquidity_band')
    if not band:
        tail = df.tail(20)
        adv = float((tail['Close'].astype(float) * tail['Volume'].astype(float)).mean()) if len(tail) else 0.0
        band = '50m_plus' if adv >= 50_000_000 else ('20m_to_50m' if adv >= 20_000_000 else 'below_20m')
        adv = round(adv, 2)

    hit = {
        'symbol': symbol,
        'scanner': SCANNER,
        'pattern': r['pattern'],
        'direction': r['direction'],
        'score': r['score'],
        'event_date': r['event_date'],
        'confirm_date': r['confirm_date'],
        'trigger_date': r['pullback_date'],      # 回調/回抽日＝觸發日
        'pullback_date': r['pullback_date'],
        'price': r['price'],
        'levels': _build_levels(ctx, r, True) if ctx else {
            'fib618': float(r['fib618']), 'targets': [], 'support': [], 'resistance': []},
        'marks': _build_marks(df, ctx, r, chip_box_bars, rules) if ctx else [],
        'band': band,
        'avg_20d_dollar_volume': adv,
        'detail': detail,
    }
    # _build_marks 把箱體緊緻化的結果寫回 r（marks 先於 detail 求值，故在此補進 hit/detail）
    if r.get('box_dropped'):
        hit['box_dropped'] = 1
        detail['box_dropped'] = 1
    if r.get('box_tight'):
        hit['box_tight'] = r['box_tight']
        detail['box_tight'] = r['box_tight']
    if ctx:
        if 'neck_reclaimed' in ctx:
            # 規則 8：頸線曾被完成突破但之後又有效收回 → 形態保留（前端可核對）
            hit['neck_reclaimed'] = bool(ctx.get('neck_reclaimed'))
            hit['signal_point_vs_neck'] = ctx.get('signal_point_vs_neck')
        hit['signal_kind'] = ('double_top_pullback' if ctx.get('path') == 'double_top'
                              else 'double_bottom_pullback')
    return hit


# ---------------------------------------------------------------- 雙頂回調買點（2026-12-15 重新定義）
# 使用者 2026-12-15 晚間指令：**作廢舊的兩條「雙頂」分支**（箱頂雙頂→破底翻→0.618 回踩、
# 雙頂下緊貼小箱體），改成「一個引擎、兩個買點」。規則原文按使用者的編號：
#   ① 兩頂之間必須大於 60 個交易日；兩頂之間不得有更高點。
#   ② 右頂開始回調之後，最少要曾經回測 50–65%，但不能超過 70%，且不得低過兩頂之間的最低點。
#   ④ 兩頂之間的最低點曾經升穿左邊的某個箱體，而這個箱體在兩頂之間。
#   ⑤ 第一個買點在右頂形成後：回撤 > 0.5、在 0.618 左右、不低於 0.70，且該位同時在
#      左邊箱體／支撐上 → 出訊號。
#   ⑥ 第二個買點在右頂右邊、貼上沿的小箱體：小箱體要在雙頂之下，5–20 個交易日；
#      「待突破」＝箱體成形、收盤還在箱內，「突破」＝收盤站上箱頂（仍未破雙頂）。
# fib 錨點：0 ＝ 兩頂之間那個谷的最低點、1 ＝ 右頂最高點（回撤比例都在這條腿上量）。
# **只看結構、不算分數**：全部 pass/fail，命中即出；score 固定 DOUBLE_TOP_DEFAULTS['score']，
# detail 標 score_mode='structural'（看板據此把數字放圖下方「關鍵位」行）。
DT_BUY1_PATTERN = '雙頂回調買點（0.618 回踩）'
DT_PENDING_PATTERN = '雙頂回調買點（待突破小箱體）'
DT_BREAK_PATTERN = '雙頂回調買點（突破小箱體）'

DOUBLE_TOP_DEFAULTS = {
    'enabled': True,
    'short_enabled': True,        # 做空鏡像（雙底回調賣點三支）：同一套 detector 跑翻轉幀
    'score': 0.0,                 # 結構判定：不比分數（想讓它排前面可自己改）
    # ① 兩頂跨 60 個交易日以上＋形態本身橫跨一年 → 這條分支自帶長窗口，
    #    不吃 head_shoulder 全域 8mo（171 根）切片，否則前一個頂一定被切掉。
    'period': '2y',
    # ① 兩頂
    'gap_min': 61,                # 兩頂之間 > 60 個交易日（含 61 根起算）
    'gap_max': 260,               # 上限（避免把兩年前的頂拿來配）
    'top_diff_pct': 2.0,          # 兩頂價差上限（%）：同一個壓力帶
    'between_top_tol_pct': 0.0,   # ① 兩頂之間不得有更高點（0＝一根都不行，含上影線）
    'after_top2_max_above_pct': 0.0,  # ①-b 右頂之後不得再站上去（0＝右頂後任何一根 High 都不得超過雙頂）
    # ④ 兩頂之間的箱體（谷之後升穿它，箱體本身必須在兩頂之間）
    'mid_box_min_bars': 20,       # 兩週的停頓不算箱體（LAMR／PNW 那種 13 根窗＝下跌中繼，不是支撐箱）
    'mid_box_max_bars': 60,       # 取「最寬的橫盤窗」：上限放寬到 60 根（原本 45 常常只框到一段）
    'mid_box_max_pct': 8.0,       # 箱體高度上限（(H-L)/中值 %）
    'mid_box_max_drift': 0.55,     # 箱體淨漂移上限（|收尾-開頭| / 箱高）＝要橫著走，不是趨勢段
    'mid_box_touch_tol_pct': 0.4,  # 打到上／下沿的容忍（價格 %）
    'mid_box_touches_each': 3,     # 上沿、下沿各自至少要被觸及幾根（真箱體兩條邊都會被來回踩）
    'mid_box_min_alt': 5,          # 觸及序列至少要交錯幾次（上→下→上→下；單邊下滑只有 1 次）
    'box_expand_tol_pct': 10.0,    # 形狀：右段高度不得超過左段的這個比例（0＝不准擴張三角形）
    'box_max_taper': 0.40,         # 形狀：左右兩段高度差上限（|左-右|/左）；擋連續上漲／下跌的斜帶
    'mid_box_wick_tol_pct': 2.0,   # 影線容許：極值可超出「第 3 高／第 3 低」這條邊這麼多（%）
                                   # （箱體邊用第 k 高／第 k 低，影線尖頂不算邊；HLI 中間插 145 也不誤判）
    'mid_box_break_min_pct': 0.3, # 收盤要升穿箱頂這麼多才算「升穿」（破底翻）
    'mid_box_break_down_min_pct': 0.3,  # 谷要跌破箱底這麼多才算「破底」
    # ② 右頂後的回調（fib：谷＝0、右頂＝1）
    'retr_min': 0.50,             # 最少要回測到 50%
    'retr_max': 0.70,             # 不能超過 70%（＝不得再深）
    'fresh_bars': 130,            # 右頂必須在最近這麼多根之內（舊結構不算「當下買點」）
    'pb_max_age': 60,             # 回調低點必須在最近這麼多根之內
    'rally_min_bars': 3,          # ⑥ 回調低點 → 小箱體之間至少要有的反彈根數
    # ⑤ 買點一：0.618
    'fib_buy': 0.618,
    'fib_zone_tol_pct': 2.0,      # 0.618 帶寬（價格 ±%）
    'fib_box_tol_pct': 25.0,      # ⑤ 0.618 要落在中間箱體上（以箱高為單位：25＝上下各放 1/4 箱高）
    'buy1_max_age': 8,            # 觸及 0.618 之後幾根內才算「當下的買點」
    'buy1_hold_tol_pct': 2.0,     # 收盤不得跌破 0.618 超過此值（再低就以 0.70 水位為硬底）
    # ⑥ 買點二：貼上沿小箱體（5–20 根、在雙頂之下）
    'box_min_bars': 5,
    'box_max_bars': 20,
    'box_max_pct': 3.0,           # 小箱體波幅上限（(H-L)/中值 %）
    'box_max_drift': 0.50,        # 小箱體淨漂移上限（|收尾-開頭| / 箱高）
    'box_top_touches': 2,         # 箱頂至少要被打到幾次（是一條水平線，不是一根尖頂）
    'box_touch_tol_pct': 0.3,     #   「打到」的容忍（價格 %）
    'hug_pct': 3.0,               # 箱頂距雙頂上限（要貼上沿）
    'breakout_min_pct': 0.5,      # 突破要像樣：收盤超出箱頂 ≥此比例
    'breakout_max_age': 5,        # 突破日必須在最近 N 根內
    'breakout_hold': True,        # 突破日之後收盤仍守在箱頂之上
    'hold_tol_pct': 0.5,          #   容忍度
    # 看板：籌碼密集區（volume profile，與 legacy scan_long 的 chip rect 同一套）
    'chip_show': True,
    'chip_box_bars': CHIP_BOX_BARS,
    'max_hits': 3,
}


def _dt_params(cfg) -> dict:
    out = dict(DOUBLE_TOP_DEFAULTS)
    raw = (cfg or {}).get('double_top')
    if isinstance(raw, bool):
        raw = {'enabled': bool(raw)}
    if isinstance(raw, dict):
        for k, v in raw.items():
            if v is not None and k in out:
                out[str(k)] = v
    return out


def btdt_long_period(cfg) -> str:
    """結構分支宣告的長窗口（worker／replay 用它多切一份 frame 只餵這條分支）。

    回空字串＝沿用 head_shoulder 的 period（8mo）。預設 '2y'。
    """
    from core import hermes_core as _hc
    pm = getattr(_hc, 'PERIOD_MONTHS', {}) or {}
    p = _dt_params(cfg)
    if not bool(p.get('enabled', True)):
        return ''
    per = str(p.get('period') or '').strip()
    return per if (per and per in pm) else ''


def _btdt_pivots(H, L, w=SWING_WINDOW):
    highs, lows = [], []
    n = len(H)
    for i in range(w, n - w):
        seg_h = H[i - w:i + w + 1]
        if H[i] == seg_h.max() and int(seg_h.argmax()) == w:
            highs.append(i)
        seg_l = L[i - w:i + w + 1]
        if L[i] == seg_l.min() and int(seg_l.argmin()) == w:
            lows.append(i)
    return highs, lows


def _dt_band_taper_ok(segH, segL, length: int, expand_tol: float, max_taper: float) -> bool:
    """箱體形狀（④中間箱體與⑥小箱體共用）：准縮窄、不准擴張。

    使用者口徑（2026-12-16）：「箱體的所有陰陽燭都限制在某個高低範圍內，容許慢慢縮窄
    （縮窄三角形），但不能逐漸擴大（擴張三角形），最左邊和右邊的高度差不能超過某個範圍
    ——避免一些連續上漲、連續下跌也被判斷為箱體。」

      * 左段／右段各取 length//4 根（至少 3 根）量這一段自己走出來的高度；
      * 右段高度 > 左段 ×(1+expand_tol) → 越走越寬＝擴張三角形（趨勢加速段，CRH 型）→ 不成立；
      * |左−右| / 左 > max_taper → 兩端高度差太大（收窄成尖、或斜帶）→ 不成立。
    收窄（右 < 左）只要在 max_taper 內一律放行。
    """
    k = max(3, length // 4)
    if length < 2 * k:
        k = max(2, length // 2)
    if k < 2 or length < 4:
        return True
    lh = float(np.max(segH[:k]) - np.min(segL[:k]))
    rh = float(np.max(segH[-k:]) - np.min(segL[-k:]))
    if lh <= 0:
        return False
    if rh > lh * (1.0 + expand_tol):
        return False
    if abs(lh - rh) / lh > max_taper:
        return False
    return True


def _dt_mid_box(H, L, C, top1: int, valley: int, top2: int, vl: float,
                fib_px: float, p: dict):
    """④ 兩頂之間、位於「谷的左邊」的那個箱體：谷先跌破它、之後又收復它（破底翻）。

    2026-12-15 第二輪（使用者逐檔驗收後的兩處修正）：
      * 「範圍不够／沒看全」（IDA、HLI、IT、FDXF、OTIS）→ 改成**取最寬的那個橫盤窗**：
        對每個起點往右一路擴，擴到高度超過上限為止，取那一整段（不再挑最窄的 8–45 根切片）。
      * 「連續下跌、沒有明顯箱體」（CRH／CP／LAMR）→ 只靠高度＋漂移擋不住單邊下滑
        （一段下跌裡每個 20 根窗都是「窄箱體」），所以要求**兩條邊都被反覆打到**：
        上沿觸及 ≥ mid_box_touches_each 根、下沿也 ≥ 同數，且觸及序列至少交錯
        mid_box_min_alt 次（上→下→上→下）。單邊下滑只會「先打上沿、最後打下沿」
        ＝交錯 1 次，直接剔除。
    其餘三個硬條件不變：箱體落在 [左頂, 谷]、谷跌破箱底（破底）、谷之後收盤升穿箱頂（收復）。
    """
    mn = int(p['mid_box_min_bars'])
    mx = int(p['mid_box_max_bars'])
    maxp = float(p['mid_box_max_pct'])
    brk = float(p['mid_box_break_min_pct']) / 100.0
    under = float(p['mid_box_break_down_min_pct']) / 100.0
    drift = float(p['mid_box_max_drift'])
    box_tol = float(p['fib_box_tol_pct']) / 100.0
    touch_tol = float(p.get('mid_box_touch_tol_pct', 0.4)) / 100.0
    need_each = int(p.get('mid_box_touches_each', 3))
    need_alt = int(p.get('mid_box_min_alt', 5))
    wick_tol = float(p.get('mid_box_wick_tol_pct', 2.0)) / 100.0
    if valley - top1 < mn + 2 or top2 <= valley + 1:
        return None
    suf = float(np.max(C[valley + 1:top2 + 1]))
    best = None
    for a in range(top1 + 1, valley - mn + 1):
        for b in range(a + mn - 1, min(valley, a + mx)):
            segH = H[a:b + 1]
            segL = L[a:b + 1]
            length = b - a + 1
            # 箱體的兩條邊＝「第 need_each 高的高點／第 need_each 低的低點」——
            # 影線尖頂不算邊。真實箱體常常在中間插一根衝出去又回來的影線
            # （HLI 131–140 中間插到 145），用 H/L 極值當邊會把整段判成「不夠橫」而漏掉。
            k = min(need_each, length)
            hi = float(np.partition(segH, length - k)[length - k])
            lo = float(np.partition(segL, k - 1)[k - 1])
            mid = (hi + lo) / 2.0
            # 做空鏡像（2026-12-16）：翻轉幀價格為負，mid 也是負的 → 用 |mid| 量高度，
            # 只擋「mid 恰好為 0」與退化區間。
            if mid == 0 or hi <= lo:
                continue
            if (hi - lo) / abs(mid) * 100.0 > maxp:
                break                       # 第 k 高的高點只會越高，再往右不會縮
            # 影線容許：真正的極值不得超出箱邊這麼多（否則那根就是「突破箱體」了）
            if (float(segH.max()) > hi * (1.0 + wick_tol)
                    or float(segL.min()) < lo * (1.0 - wick_tol)):
                continue
            if abs(float(C[b]) - float(C[a])) > drift * (hi - lo):
                continue
            # 形狀：准縮窄、不准擴張＋左右高度差上限（擋連續上漲／下跌的斜帶）
            if not _dt_band_taper_ok(segH, segL, length,
                                     float(p.get('box_expand_tol_pct', 0.0)) / 100.0,
                                     float(p.get('box_max_taper', 0.50))):
                continue
            if vl >= lo * (1.0 - under):
                continue                    # 這個窗沒有被谷跌破（沒有破底）
            if suf <= hi * (1.0 + brk):
                continue                    # 谷之後沒有收復
            seq = []
            for t in range(a, b + 1):
                up = float(H[t]) >= hi * (1.0 - touch_tol)
                dn = float(L[t]) <= lo * (1.0 + touch_tol)
                if up and not dn:
                    seq.append(1)
                elif dn and not up:
                    seq.append(-1)
            if seq.count(1) < need_each or seq.count(-1) < need_each:
                continue                    # 只有一條邊被打到＝不是橫盤（多半是趨勢段的切面）
            alt = sum(1 for kk in range(1, len(seq)) if seq[kk] != seq[kk - 1])
            if alt < need_alt:
                continue                    # 先打上沿、最後打下沿＝單邊下滑，交錯次數不夠
            pad = box_tol * (hi - lo)
            fib_in = bool(lo - pad <= fib_px <= hi + pad)
            key = (1 if fib_in else 0, length, alt)
            if best is None or key > best[0]:
                best = (key, a, b, length, hi, lo, fib_in, alt)
    if best is None:
        return None
    _key, a, b, bars, bhi, blo, fib_in, alt = best
    bi = None
    for t in range(valley + 1, top2 + 1):
        if float(C[t]) > bhi * (1.0 + brk):
            bi = t
            break
    if bi is None:                         # pragma: no cover（suf 已保證存在）
        return None
    mid = (bhi + blo) / 2.0
    return {'a': a, 'b': b, 'bars': bars, 'hi': bhi, 'lo': blo,
            'hi_i': int(a + int(np.argmax(H[a:b + 1]))),
            'lo_i': int(a + int(np.argmin(L[a:b + 1]))),
            'height_pct': round((bhi - blo) / abs(mid) * 100.0, 2) if mid else 999.0,
            'break_i': bi, 'fib_in': fib_in, 'touches_alt': alt,
            'break_pct': round((float(C[bi]) / bhi - 1.0) * 100.0, 2)}


def _dt_small_box(H, L, C, end_idx: int, p: dict, right_top: float):
    """⑥ 右頂右側「貼上沿」的小箱體：5–20 根、箱頂在雙頂之下且距離 ≤ hug_pct、波幅 ≤ box_max_pct。

    回最寬的合格窗（同 _but_box 的走法：逐個長度直接量整個窗，不用增量累積）。
    """
    mn = int(p['box_min_bars'])
    mx = int(p['box_max_bars'])
    maxp = float(p['box_max_pct'])
    hug = float(p['hug_pct'])
    drift = float(p['box_max_drift'])
    cands = []
    for length in range(mn, mx + 1):
        a = end_idx - length + 1
        if a < 0:
            break
        hi = float(H[a:end_idx + 1].max())
        lo = float(L[a:end_idx + 1].min())
        mid = (hi + lo) / 2.0
        if mid == 0:                      # 做空鏡像：負價下 mid 必為負，只有 0 才是退化
            continue
        height_pct = (hi - lo) / abs(mid) * 100.0
        if height_pct > maxp:
            continue
        if abs(float(C[end_idx]) - float(C[a])) > drift * (hi - lo):
            continue                      # 淨漂移太大＝還在走趨勢，不是橫盤箱體
        # 形狀：准縮窄、不准擴張＋左右高度差上限（同 ④ 中間箱體的口徑）
        if not _dt_band_taper_ok(H[a:end_idx + 1], L[a:end_idx + 1], length,
                                 float(p.get('box_expand_tol_pct', 0.0)) / 100.0,
                                 float(p.get('box_max_taper', 0.50))):
            continue
        if hi > right_top * (1.0 + 1e-9):
            continue                      # 箱頂不得頂到／超過雙頂
        hug_pct = (right_top / hi - 1.0) * 100.0
        if hug_pct > hug:
            continue                      # 還不夠貼上沿
        # 箱頂要是「一條被反覆觸及的水平線」，不是一根衝上去的尖頂（否則突破＝衝破前高，
        # 就不叫「突破小箱體」了；也擋掉把前面那段上漲的最高點算進箱體）
        touch = hi * (1.0 - float(p['box_touch_tol_pct']) / 100.0)
        if int((H[a:end_idx + 1] >= touch).sum()) < int(p['box_top_touches']):
            continue
        cands.append((height_pct, length, a, hi, lo, hug_pct))
    if not cands:
        return None
    # 「要緊緻」：先看最緊的那個窗有多緊（h_min），再在「差不多一樣緊」的窗裡挑最長的一段
    # （factor 1.5 ＋ 0.15pp：讓箱體吃得住整段橫盤，又不會把前面的上漲段吞進來）
    h_min = min(c[0] for c in cands)
    ok = [c for c in cands if c[0] <= h_min * 1.5 + 0.15]
    height_pct, length, a, hi, lo, hug_pct = max(ok, key=lambda c: c[1])
    return {'a': a, 'b': int(end_idx), 'bars': length, 'hi': hi, 'lo': lo,
            'hi_i': int(a + int(np.argmax(H[a:end_idx + 1]))),
            'lo_i': int(a + int(np.argmin(L[a:end_idx + 1]))),
            'height_pct': round(height_pct, 2), 'hug_pct': round(hug_pct, 2)}


def _dt_hit(symbol, df, p: dict, c: dict) -> dict:
    """把一個「雙頂回調買點」候選包成 Hit（結構判定、不評分）。"""
    phase = c['phase']
    top1, top2, pb = int(c['top1']), int(c['top2']), int(c['pb'])
    d = (lambda i: _d(df, int(i)))
    right_top = float(c['right_top'])
    vl = float(c['vl'])
    span = right_top - vl
    last_close = float(df['Close'].iloc[-1])
    mbox = c['mbox']
    box = c.get('box')
    fib_px = float(c['fib_px'])
    fib_lo = fib_px * (1.0 - float(p['fib_zone_tol_pct']) / 100.0)
    fib_hi = fib_px * (1.0 + float(p['fib_zone_tol_pct']) / 100.0)
    deep_px = right_top - float(p['retr_max']) * span        # 0.70（跌破就不做）
    is_break = phase == '突破'
    is_buy1 = phase == '0.618 回踩'

    if is_buy1:
        entry = fib_px
        stop = deep_px * (1.0 - 0.01)
        trig_date, trig_i = d(c['buy1_i']), int(c['buy1_i'])
    elif box is not None:
        entry = float(box['hi']) * 1.002 if not is_break else float(df['Close'].iloc[int(c['t'])])
        stop = float(box['lo']) * 0.985
        trig_date, trig_i = (d(c['t']) if is_break else d(box['b'])), int(box['b'] if not is_break else c['t'])
    else:                                                      # pragma: no cover
        entry, stop = fib_px, deep_px * 0.99
        trig_date, trig_i = d(pb), pb
    t1 = right_top
    t2 = right_top + 0.618 * span
    risk = entry - stop
    adv_tail = df.tail(20)
    try:
        adv = float((adv_tail['Close'].astype(float) * adv_tail['Volume'].astype(float)).mean())
    except Exception:  # noqa: BLE001
        adv = 0.0
    band = ('50m_plus' if adv >= 50_000_000
            else ('20m_to_50m' if adv >= 20_000_000 else 'below_20m'))

    retr = float(c['retr'])
    detail = {
        'pattern_logic': ('① 兩頂跨 >60 個交易日、兩頂之間不得有更高點；④ 兩頂之間的谷之後要升穿'
                          '一個也在兩頂之間的箱體；② 右頂後回調最深落在 50–70%（fib：谷＝0、右頂＝1）'
                          '且不得破谷底；⑤ 回撤到 0.618（落在中間箱體／支撐上）＝買點一；'
                          '⑥ 右頂右側貼上沿、5–20 根的小箱體（在雙頂之下）＝買點二（待突破／突破）。'
                          '只看結構，不評分。'),
        'score_mode': 'structural',
        'signal_state': ('breakout' if is_break else ('watch' if phase == '待突破' else 'pullback')),
        'phase': phase,
        'double_top_1_date': d(top1), 'double_top_2_date': d(top2),
        'double_top_gap_days': int(top2 - top1),
        'double_top_mid': round((float(c['t1h']) + float(c['t2h'])) / 2.0, 2),
        'top_diff_pct': round(pct_diff(float(c['t1h']), float(c['t2h'])) * 100.0, 2),
        'tops_high': round(right_top, 2),
        'between_tops_high': round(float(df['High'].iloc[top1:top2 + 1].max()), 2),
        'valley_date': d(c['valley']), 'valley_low': round(vl, 2),
        'valley_depth_pct': round((right_top / vl - 1.0) * 100.0, 2) if vl else None,
        'mid_box_start_date': d(mbox['a']), 'mid_box_end_date': d(mbox['b']),
        'mid_box_low': round(float(mbox['lo']), 2), 'mid_box_high': round(float(mbox['hi']), 2),
        'mid_box_bars': int(mbox['bars']), 'mid_box_height_pct': mbox['height_pct'],
        'mid_box_break_date': d(mbox['break_i']) if mbox.get('break_i') is not None else None,
        'mid_box_break_pct': mbox.get('break_pct'),
        'pullback_date': d(pb), 'pullback_low': round(float(c['pb_low']), 2),
        'retr_pct': round(retr * 100.0, 2),
        'fib_0618': round(fib_px, 2), 'fib_zone_low': round(fib_lo, 2), 'fib_zone_high': round(fib_hi, 2),
        'fib_070': round(deep_px, 2),
        'buy1_date': d(c['buy1_i']) if c.get('buy1_i') is not None else None,
        'buy1_price': round(float(c['buy1_price']), 2) if c.get('buy1_price') else None,
        'trigger_price': round(float(box['hi']) if box is not None else fib_px, 2),
        'breakout_date': d(c['t']) if is_break else None,
        'breakout_bars_ago': int(len(df) - 1 - int(c['t'])) if is_break else None,
        'entry_price': round(entry, 2), 'stop_price': round(stop, 2),
        'last_close': round(last_close, 2),
        'target_1': round(t1, 2), 'target_2': round(t2, 2),
        'risk_reward_1': round(float((t1 - entry) / risk), 2) if risk > 0 else None,
        'risk_reward_2': round(float((t2 - entry) / risk), 2) if risk > 0 else None,
        'checks': {
            'gap_over_60_bars': bool(int(top2 - top1) > 60),
            'no_higher_high_between_tops': True,
            'mid_box_broken_up': True,
            'pullback_in_50_70': True,
            'pullback_above_valley': True,
            'fib_0618_at_mid_box': bool(c.get('fib_at_box')),
            'small_box_5_20_below_tops': box is not None,
            'breakout_of_box': bool(is_break),
        },
    }
    if box is not None:
        detail.update({
            'box_start_date': d(box['a']), 'box_end_date': d(box['b']), 'box_bars': int(box['bars']),
            'box_high': round(float(box['hi']), 2), 'box_low': round(float(box['lo']), 2),
            'box_height_pct': box['height_pct'],
            'box_hug_tops_pct': box['hug_pct'],
        })

    # 籌碼密集區（volume profile）：錨在「兩頂之間的谷」與「回調低點」各往前 chip_box_bars 根
    chip_marks, chip_zones = [], []
    if bool(p.get('chip_show', True)):
        _lb = int(p.get('chip_box_bars', CHIP_BOX_BARS))
        for _anchor in (int(c['valley']), pb):
            _z = find_chip_dense_zone(df, _anchor, lookback=_lb)
            if not _z:
                continue
            _lo, _hi, _mid = float(_z[0]), float(_z[1]), float(_z[2])
            if _lo == 0 or _hi <= _lo:      # 做空鏡像：負價下只擋退化，不擋負值
                continue
            if box is not None:
                _ovb = min(_hi, float(box['hi'])) - max(_lo, float(box['lo']))
                if _ovb > 0 and _ovb / max(1e-9, _hi - _lo) > 0.5:
                    continue
            _ovm = min(_hi, float(mbox['hi'])) - max(_lo, float(mbox['lo']))
            if _ovm > 0 and _ovm / max(1e-9, _hi - _lo) > 0.6:
                continue                 # 本來就壓在中間箱體上（重複資訊）
            _dup = False
            for _e in chip_zones:
                _ov = min(_hi, _e['high']) - max(_lo, _e['low'])
                if _ov > 0 and _ov / max(1e-9, min(_hi - _lo, _e['high'] - _e['low'])) > 0.5:
                    _dup = True
                    break
            if _dup:
                continue
            chip_zones.append({'low': round(_lo, 2), 'high': round(_hi, 2), 'mid': round(_mid, 2),
                               'anchor_date': d(_anchor), 'bars': _lb,
                               'from_date': d(max(0, _anchor - _lb + 1))})
            chip_marks.append({'type': 'rect', 'd1': d(max(0, _anchor - _lb + 1)), 'd2': d(_anchor),
                               'p1': round(_lo, 2), 'p2': round(_hi, 2),
                               'label': f'籌碼區 {_lo:.2f}–{_hi:.2f}',
                               'color': 'fib', 'role': 'base'})
    if chip_zones:
        detail['chip_zones'] = chip_zones

    marks = [
        {'type': 'path', 'pts': [[d(top1), round(float(c['t1h']), 2)],
                                 [d(c['valley']), round(vl, 2)],
                                 [d(top2), round(float(c['t2h']), 2)]],
         'label': '雙頂（兩頂之間的谷＝頸線）', 'color': 'structure', 'role': 'neckline'},
        {'type': 'point', 'd': d(top1), 'p': round(float(c['t1h']), 2),
         'label': f'左頂 {float(c["t1h"]):.2f} {d(top1)}', 'color': 'structure',
         'shape': 'dot', 'role': 'top_point'},
        {'type': 'point', 'd': d(top2), 'p': round(float(c['t2h']), 2),
         'label': f'右頂 {float(c["t2h"]):.2f} {d(top2)}', 'color': 'structure',
         'shape': 'dot', 'role': 'top_point'},
        {'type': 'hline', 'p': round(right_top, 2), 'd1': d(top1), 'd2': None,
         'label': f'雙頂壓力 {right_top:.2f}', 'color': 'resist', 'role': 'resistance'},
        {'type': 'rect', 'd1': d(mbox['a']), 'd2': d(mbox['b']),
         'p1': round(float(mbox['lo']), 2), 'p2': round(float(mbox['hi']), 2),
         'label': (f'中間箱體 {mbox["lo"]:.2f}–{mbox["hi"]:.2f}（{mbox["bars"]} 根·'
                   f'升穿 {detail["mid_box_break_pct"]}%）'),
         'color': 'support', 'role': 'box'},
        {'type': 'hline', 'p': round(fib_px, 2), 'd1': d(c['valley']), 'd2': None,
         'label': f'0.618 {fib_px:.2f}（買點一）', 'color': 'fib', 'role': 'fib'},
        {'type': 'hline', 'p': round(deep_px, 2), 'd1': d(c['valley']), 'd2': None,
         'label': f'0.70 {deep_px:.2f}（不得再深）', 'color': 'stop', 'dash': True, 'role': 'stop'},
        {'type': 'point', 'd': d(pb), 'p': round(float(c['pb_low']), 2),
         'label': f'回調低點 {float(c["pb_low"]):.2f}（回撤 {retr * 100:.1f}%）',
         'color': 'note', 'shape': 'dot', 'role': 'note'},
    ]
    if box is not None:
        marks += [
            {'type': 'rect', 'd1': d(box['a']), 'd2': d(box['b']),
             'p1': round(float(box['lo']), 2), 'p2': round(float(box['hi']), 2),
             'label': (f'小箱體 {box["lo"]:.2f}–{box["hi"]:.2f}（{box["bars"]} 根·'
                       f'波幅{box["height_pct"]:.2f}%·貼上沿{box["hug_pct"]:.2f}%）'),
             'color': 'trigger', 'role': 'tight_range'},
            {'type': 'hline', 'p': round(float(box['hi']), 2), 'd1': d(box['a']), 'd2': None,
             'label': f'箱頂／觸發 {float(box["hi"]):.2f}', 'color': 'trigger', 'dash': True,
             'role': 'trigger'},
            {'type': 'hline', 'p': round(float(box['lo']), 2), 'd1': d(box['a']), 'd2': None,
             'label': f'箱底 {float(box["lo"]):.2f}', 'color': 'support', 'role': 'support'},
        ]
    marks += [
        {'type': 'hline', 'p': round(stop, 2), 'd1': d(c['valley']), 'd2': None, 'label': '止損',
         'color': 'stop', 'dash': True, 'role': 'stop'},
        {'type': 'hline', 'p': round(t1, 2), 'd1': d(box['b']) if box is not None else d(pb), 'd2': None,
         'label': '目標1（前雙頂壓力）', 'color': 'target', 'role': 'target'},
        {'type': 'hline', 'p': round(t2, 2), 'd1': d(box['b']) if box is not None else d(pb), 'd2': None,
         'label': '目標2（破雙頂後 +0.618）', 'color': 'target', 'role': 'target'},
    ]
    if is_break:
        _vi = next((i for i, mk in enumerate(marks) if mk.get('role') == 'tight_range'), len(marks))
        marks.insert(_vi, {'type': 'vline', 'd': d(c['t']), 'label': '突破小箱體（訊號）',
                           'color': 'trigger', 'role': 'trigger'})
    if chip_marks:
        _at = next((i for i, mk in enumerate(marks) if mk.get('role') == 'tight_range'), len(marks))
        marks[_at:_at] = chip_marks
    marks.append({'type': 'point', 'd': trig_date, 'p': round(entry, 2),
                  'label': ('買點一 0.618' if is_buy1 else ('買點二 突破' if is_break else '買點二 待突破')),
                  'color': 'trigger', 'shape': 'buy', 'role': 'trigger'})

    levels = {
        'zone_low': round(fib_lo if is_buy1 else float(box['lo']), 2),
        'zone_high': round(fib_hi if is_buy1 else float(box['hi']), 2),
        'trigger': round(float(box['hi']) if box is not None else fib_hi, 2),
        'entry': round(entry, 2), 'stop': round(stop, 2),
        'fib618': round(fib_px, 2), 'fib070': round(deep_px, 2),
        'targets': [{'price': round(t1, 2), 'label': '目標1（前雙頂壓力）'},
                    {'price': round(t2, 2), 'label': '目標2（破雙頂後 +0.618）'}],
        'support': [{'price': round(float(mbox['hi']), 2), 'label': '中間箱體上沿（前箱頂＝支撐）'},
                    {'price': round(float(mbox['lo']), 2), 'label': '中間箱體下沿'}],
        'resistance': [{'price': round(right_top, 2), 'label': '雙頂壓力'}],
        'neckline': round(vl, 2),
    }
    if box is not None:
        levels['support'].insert(0, {'price': round(float(box['lo']), 2), 'label': '小箱體下沿'})
        levels['resistance'].append({'price': round(float(box['hi']), 2), 'label': '小箱體上沿'})
    for _e in chip_zones:
        _bucket = 'resistance' if _e['mid'] > (float(box['hi']) if box is not None else fib_hi) else 'support'
        levels[_bucket].append({'price': _e['mid'],
                                'label': f'籌碼區中軸（{_e["low"]:.2f}–{_e["high"]:.2f}）'})

    pat = (DT_BUY1_PATTERN if is_buy1 else (DT_BREAK_PATTERN if is_break else DT_PENDING_PATTERN))
    return {
        'symbol': symbol,
        'scanner': SCANNER,
        'pattern': pat,
        'direction': '做多',
        'score': float(p.get('score', 0.0) or 0.0),
        'score_mode': 'structural',
        'event_date': trig_date,
        'confirm_date': trig_date,
        'trigger_date': trig_date,
        'pullback_date': d(pb),
        'dedup_key': f"dt:{d(top1)}:{d(top2)}:{phase}",
        'price': round(last_close, 2),
        'levels': levels,
        'marks': marks,
        'band': band,
        'avg_20d_dollar_volume': round(adv, 2),
        'detail': detail,
    }


def scan_double_top(symbol, df, cfg=None) -> list:
    """雙頂回調買點：①>60 根＋兩頂之間無更高點 ④中間箱體被升穿 ②回撤 50–70%（不破谷底）
    ⑤0.618 買點一（要落在中間箱體） ⑥右頂右側 5–20 根貼上沿小箱體＝買點二（待突破／突破）。"""
    p = _dt_params(cfg)
    if not bool(p.get('enabled', True)):
        return []
    work = df.drop(columns=['AdjClose'], errors='ignore').copy()
    if 'Date' not in work.columns:
        idx = pd.to_datetime(work.index)
        if getattr(idx.dtype, 'tz', None) is not None:
            idx = idx.tz_localize(None)
        work.insert(0, 'Date', idx)
    work = work.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    n = len(work)
    if n < 120:
        return []
    H = work['High'].astype(float).to_numpy()
    L = work['Low'].astype(float).to_numpy()
    C = work['Close'].astype(float).to_numpy()

    highs, _lows = _btdt_pivots(H, L, SWING_WINDOW)
    if len(highs) < 2:
        return []

    out = []
    min_box = int(p['box_min_bars'])
    gap_min, gap_max = int(p['gap_min']), int(p['gap_max'])
    tol_hi = float(p['between_top_tol_pct']) / 100.0
    retr_min, retr_max = float(p['retr_min']), float(p['retr_max'])
    fib_buy = float(p['fib_buy'])
    zone_tol = float(p['fib_zone_tol_pct']) / 100.0
    box_tol = float(p['fib_box_tol_pct']) / 100.0   # 以「箱高」為單位（25＝上下各放 1/4 箱高）

    tol_after = float(p['after_top2_max_above_pct']) / 100.0
    for top2 in highs:
        if top2 > n - min_box - 1:
            continue
        # ①-b 右頂之後的最高點（O(1)，先算好給所有配對用）
        after_max = float(H[top2 + 1:].max()) if top2 + 1 < n else 0.0
        for top1 in highs:
            gap = top2 - top1
            if gap < gap_min or gap > gap_max:
                continue
            t1h, t2h = float(H[top1]), float(H[top2])
            right_top = max(t1h, t2h)
            if (right_top / min(t1h, t2h) - 1.0) * 100.0 > float(p['top_diff_pct']):
                continue
            # ① 兩頂之間不得有更高點（含上影線）
            if float(H[top1:top2 + 1].max()) > right_top * (1.0 + tol_hi):
                continue
            # ①-b 右頂之後不得再站上去：右頂之後任何一根 High 超過雙頂 → 有更高的頂，雙頂不成立
            if after_max > right_top * (1.0 + tol_after):
                continue
            valley = int(top1 + 1 + int(np.argmin(L[top1 + 1:top2]))) if top2 - top1 > 1 else top1
            vl = float(L[valley])
            # 2026-12-16：原本寫 vl <= 0（假設價格為正）。做空鏡像跑在「取負」的幀上，
            # 所有價格都是負的 → 這條會把所有做空候選一次砍光。改成只擋 0 與退化情形。
            if vl == 0.0 or right_top <= vl:
                continue
            if n - 1 - top2 > int(p['fresh_bars']):
                continue                     # 右頂太舊：形態已經翻頁，不再算「當下的回調買點」
            span = right_top - vl
            # ⑤ 0.618 價位（fib：谷＝0、右頂＝1）——箱體要用它挑
            fib_px = right_top - fib_buy * span
            fib_hi = fib_px * (1.0 + zone_tol)
            # ② 右頂之後的回調（最深那一根）——比箱體便宜，先篩
            pb = int(top2 + 1 + int(np.argmin(L[top2 + 1:])))
            pb_low = float(L[pb])
            retr = (right_top - pb_low) / span
            if retr < retr_min or retr > retr_max:
                continue
            if pb_low < vl:                      # ② 不得低過兩頂之間的最低點
                continue
            if n - 1 - pb > int(p['pb_max_age']):
                continue                     # 回調低點太舊：這條腿已經走完，不是現在的回調
            if float(np.max(C[pb:])) >= right_top * (1.0 - 1e-9):
                continue                     # 回調之後收盤已經站上雙頂＝形態已兌現，不再等買點
            # ④ 左側（左頂→谷）那個被跌破又收復的箱體（最貴的一步，放最後）
            mbox = _dt_mid_box(H, L, C, top1, valley, top2, vl, fib_px, p)
            if not mbox:
                continue
            fib_at_box = bool(mbox['fib_in'])
            # ⑤ 買點一：最近 buy1_max_age 根內曾回踩到 0.618 帶、且現在還站在 0.618 上
            buy1_i = None
            for t in range(max(top2 + 1, n - 1 - int(p['buy1_max_age'])), n):
                if float(L[t]) <= fib_hi:
                    buy1_i = t
                    break
            # 下限取「0.618 再往下的容忍」與「0.70 水位」較高者——使用者規則：
            # 回撤 >0.5、在 0.618 左右、但不低於 0.70。OTIS 收在 69.11（0.618＝70.08，
            # 0.70＝68.46）就是「略低於 0.618、仍在 0.70 之上」，以前被 1% 硬容忍擋掉。
            hold_floor = max(fib_px * (1.0 - float(p['buy1_hold_tol_pct']) / 100.0),
                             right_top - retr_max * span)
            if (fib_at_box and buy1_i is not None
                    and float(C[-1]) >= hold_floor and float(C[-1]) <= fib_hi * 1.01):
                    out.append(_dt_hit(symbol, work, p, {
                        'phase': '0.618 回踩', 'top1': top1, 'top2': top2, 'valley': valley,
                        't1h': t1h, 't2h': t2h, 'right_top': right_top, 'vl': vl, 'pb': pb,
                        'pb_low': pb_low, 'retr': retr, 'mbox': mbox, 'fib_px': fib_px,
                        'fib_at_box': fib_at_box, 'buy1_i': buy1_i,
                        'buy1_price': float(L[buy1_i]), 'box': None, 't': None,
                    }))
            # ⑥ 買點二：右頂右側、貼上沿的 5–20 根小箱體（箱體起點必須在回調低點之後）
            box = _dt_small_box(H, L, C, n - 1, p, right_top)
            if (box and pb < int(box['a'])
                    and int(box['a']) - pb >= int(p['rally_min_bars'])
                    and float(C[-1]) <= float(box['hi']) * 1.001):
                out.append(_dt_hit(symbol, work, p, {
                    'phase': '待突破', 'top1': top1, 'top2': top2, 'valley': valley,
                    't1h': t1h, 't2h': t2h, 'right_top': right_top, 'vl': vl, 'pb': pb,
                    'pb_low': pb_low, 'retr': retr, 'mbox': mbox, 'fib_px': fib_px,
                    'fib_at_box': fib_at_box, 'buy1_i': buy1_i,
                    'buy1_price': float(L[buy1_i]) if buy1_i is not None else None,
                    'box': box, 't': None,
                }))
            # ⑥ 突破：收盤剛站上小箱頂（仍在雙頂之下）
            for t in range(max(min_box + 1, n - int(p['breakout_max_age'])), n):
                box2 = _dt_small_box(H, L, C, t - 1, p, right_top)
                if not box2 or pb >= int(box2['a']):
                    continue
                if int(box2['a']) - pb < int(p['rally_min_bars']):
                    continue
                if float(C[t]) <= float(box2['hi']) * (1.0 + float(p['breakout_min_pct']) / 100.0):
                    continue
                if float(C[t]) > right_top * 1.0000001:
                    continue
                if bool(p.get('breakout_hold', True)) and t + 1 < n:
                    hd = float(box2['hi']) * (1.0 - float(p['hold_tol_pct']) / 100.0)
                    if float(C[t + 1:].min()) < hd:
                        continue
                out.append(_dt_hit(symbol, work, p, {
                    'phase': '突破', 'top1': top1, 'top2': top2, 'valley': valley,
                    't1h': t1h, 't2h': t2h, 'right_top': right_top, 'vl': vl, 'pb': pb,
                    'pb_low': pb_low, 'retr': retr, 'mbox': mbox, 'fib_px': fib_px,
                    'fib_at_box': fib_at_box, 'buy1_i': buy1_i,
                    'buy1_price': float(L[buy1_i]) if buy1_i is not None else None,
                    'box': box2, 't': t,
                }))

    # 同一個壓力帶只留一條：兩頂價差 ≤ top_diff_pct 的視為同一組，留事件日最新、階段最先進的
    if out:
        rank = {'突破': 3, '待突破': 2, '0.618 回踩': 1}
        out.sort(key=lambda h: (h['detail']['tops_high'], h.get('event_date') or '',
                                rank.get(h['detail']['phase'], 0)), reverse=True)
        kept = []
        tol = float(p['top_diff_pct'])
        for h in out:
            det = h['detail']
            dup = False
            for k in kept:
                kd = k['detail']
                if pct_diff(det['tops_high'], kd['tops_high']) * 100.0 <= tol:
                    dup = True
                    break
            if not dup:
                kept.append(h)
        out = kept

    out.sort(key=lambda h: (h.get('trigger_date') or '', h.get('pattern') or ''), reverse=True)
    return out[:int(p['max_hits'])]


# ===================== 雙頂底：做空鏡像（雙底回調賣點） =====================
# 2026-12-16（使用者）：雙頂底引擎要補做空鏡像，三支與做多一一對應：
#   做多 雙頂回調買點（0.618 回踩）      ↔ 做空 雙底回調賣點（0.618 反抽）
#   做多 雙頂回調買點（待突破小箱體）    ↔ 做空 雙底回調賣點（待跌破小箱體）
#   做多 雙頂回調買點（突破小箱體）      ↔ 做空 雙底回調賣點（跌破小箱體）
# 做法與 pullback 的鏡像同一套：把 K 線上下翻轉（High'=-Low、Low'=-High、Close'=-Close），
# 同一支 detector 原封不動再跑一次——雙底在翻轉幀上就是「雙頂」，破底翻變成假突破，
# 回調變成反抽；算完把價格取負還原、標籤改寫成做空讀法。門檻與權重一條都不改。
DT_SHORT_BUY1_PATTERN = '雙底回調賣點（0.618 反抽）'
DT_SHORT_PENDING_PATTERN = '雙底回調賣點（待跌破小箱體）'
DT_SHORT_BREAK_PATTERN = '雙底回調賣點（跌破小箱體）'

_DT_PAT_SHORT = {
    DT_BUY1_PATTERN: DT_SHORT_BUY1_PATTERN,
    DT_PENDING_PATTERN: DT_SHORT_PENDING_PATTERN,
    DT_BREAK_PATTERN: DT_SHORT_BREAK_PATTERN,
}

_DT_MIRROR_PRICE_KEYS = {
    # top-level / levels
    'price', 'zone_low', 'zone_high', 'trigger', 'entry', 'stop', 'fib618', 'fib070',
    'neckline', 'p', 'p1', 'p2', 'mid_level',
    # detail
    'double_top_mid', 'tops_high', 'between_tops_high', 'valley_low', 'mid_box_low',
    'mid_box_high', 'pullback_low', 'fib_0618', 'fib_zone_low', 'fib_zone_high', 'fib_070',
    'buy1_price', 'trigger_price', 'entry_price', 'stop_price', 'last_close',
    'target_1', 'target_2',
}
# 取負之後要對調的成對欄位（low/high 的數值順序會被翻轉）
_DT_MIRROR_SWAP_PAIRS = (('zone_low', 'zone_high'),
                         ('fib_zone_low', 'fib_zone_high'),
                         ('mid_box_low', 'mid_box_high'))

# 標籤改寫：先做「整詞」再逐字，避免「雙頂壓力」被拆成兩個詞各翻一次
_DT_LABEL_SEQ = (
    ('雙頂壓力', '雙底支撐'), ('前雙頂', '前雙底'), ('破雙頂', '破雙底'),
    ('雙頂中軸', '雙底中軸'), ('雙頂', '雙底'),
    ('左頂', '左底'), ('右頂', '右底'),
    ('壓力', '壓力\u0000S'), ('支撐', '壓力'), ('壓力\u0000S', '支撐'),   # 支撐↔壓力 對調
    ('箱頂', '箱頂\u0000S'), ('箱底', '箱頂'), ('箱頂\u0000S', '箱底'),   # 箱頂↔箱底 對調
    ('買點', '賣點'), ('回調低點', '反抽高點'), ('跌穿', '升穿'), ('跌破', '升穿'),
)


def _dt_label(txt):
    if not isinstance(txt, str) or not txt:
        return txt
    s = txt
    for a, b in _DT_LABEL_SEQ:
        s = s.replace(a, b)
    return s.replace('\u0000S', '')


def mirror_frame_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    """做空鏡像幀：上下翻轉（High'=-Low、Low'=-High、Close'=-Close），日期與量不動。"""
    m = df.copy()
    h = df['High'].astype(float)
    l = df['Low'].astype(float)
    c = df['Close'].astype(float)
    m['Open'] = -c
    m['High'] = -l
    m['Low'] = -h
    m['Close'] = -c
    return m


def _dt_unmirror(hit: dict) -> dict:
    """把「翻轉幀上的雙頂買點」還原成「真實幀上的雙底賣點」。"""
    import copy as _copy
    r = _copy.deepcopy(hit)
    r['direction'] = '做空'
    r['pattern'] = _DT_PAT_SHORT.get(hit.get('pattern'), hit.get('pattern'))

    def neg(d: dict):
        for k, v in list(d.items()):
            if isinstance(v, dict):
                neg(v)
            elif isinstance(v, list):
                for it in v:
                    if isinstance(it, dict):
                        neg(it)
                    elif isinstance(it, (int, float)) and k in _DT_MIRROR_PRICE_KEYS:
                        pass            # list of numbers 少見，交給下面 dict 分支處理
                # 清單裡的成對欄位（marks 的 p1/p2）
                for it in v:
                    if isinstance(it, dict) and 'p1' in it and 'p2' in it:
                        it['p1'], it['p2'] = -float(it['p2']), -float(it['p1'])
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                if k in _DT_MIRROR_PRICE_KEYS:
                    d[k] = -float(v)
            elif isinstance(v, str):
                d[k] = _dt_label(v)
        # 成對欄位對調
        for a, b in _DT_MIRROR_SWAP_PAIRS:
            if a in d and b in d and d[a] is not None and d[b] is not None:
                d[a], d[b] = d[b], d[a]
    neg(r)

    # 支撐／壓力兩個桶對調（做空的支撐＝做多的壓力）
    lv = r.get('levels') or {}
    if isinstance(lv.get('support'), list) and isinstance(lv.get('resistance'), list):
        lv['support'], lv['resistance'] = lv['resistance'], lv['support']
    # 標記角色對調（shapes 不動，看板靠 role 決定顏色/圖例）
    for mk in (r.get('marks') or []):
        if mk.get('role') == 'support':
            mk['role'] = 'resistance'
        elif mk.get('role') == 'resistance':
            mk['role'] = 'support'
    r['dedup_key'] = 'dts:' + str(hit.get('dedup_key') or '')
    return r


def scan_double_bottom(symbol, df, cfg=None) -> list:
    """雙底回調賣點：把同一支 scan_double_top 跑在鏡像幀上，再還原成做空讀法。"""
    p = _dt_params(cfg)
    if not bool(p.get('short_enabled', True)):
        return []
    work = df.drop(columns=['AdjClose'], errors='ignore').copy()
    if 'Date' not in work.columns:
        idx = pd.to_datetime(work.index)
        if getattr(idx.dtype, 'tz', None) is not None:
            idx = idx.tz_localize(None)
        work.insert(0, 'Date', idx)
    work = work.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(work) < 120:
        return []
    return [_dt_unmirror(h) for h in scan_double_top(symbol, mirror_frame_ohlc(work), cfg)]

def scan_symbol(symbol, df, cfg, long_df=None):
    """df = 已按 8mo 切片、已按口徑復權的 OHLCV（DatetimeIndex + Open/High/Low/Close/Volume；
    AdjClose 若存在會被丟掉，偵測器不使用）。
    long_df（可選）= 同一檔的長窗口 frame（預設 2y），只給「箱頂雙頂→破底翻→0.618回踩」
    這條結構分支用；不傳就退回 df。其他路徑（主路徑／fallback）永遠只看 df。
    做多、做空各留最高分一條；不按 symbol 單鍵去重（同股多空兩條都留，
    pattern 不同的主路徑／fallback 也不互吃）。
    注意：原檔 gap>=60 主路徑會丢 NameError（見 _missing_long_span_bonus），
    预設照抄，該异常原封不動往上丢給 worker 的 per-symbol try/except。"""
    cfg = cfg or {}
    rules = resolve_rules(cfg)
    fix_missing = bool(cfg.get('fix_missing_long_span_bonus', False))
    chip_box = int(cfg.get('chip_box_bars', CHIP_BOX_BARS))

    work = df.drop(columns=['AdjClose'], errors='ignore').copy()
    if 'Date' not in work.columns:
        idx = pd.to_datetime(work.index)
        if getattr(idx.dtype, 'tz', None) is not None:
            idx = idx.tz_localize(None)
        work.insert(0, 'Date', idx)
    # 2026-12-06（魔搭複核 hs#2）：先 dropna+reset（與 scan_long:1126／scan_short:1652 內部
    # 同一欄位子集一致）——否則輸入含 NaN 列時，scan_long/short 過濾後的 _hs_idx 與未過濾的
    # work 錯位，marks／levels／wave_gate 的日期與價格會靜默平移。生產輸入已被
    # _normalize_frame 洗過，此修為防御性（清潔輸入下零行為變化）。
    work = work.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
    if len(work) < MIN_BARS:
        return []

    # ---- 第八輪步驟 1（wave_limit）：超過第二個上漲波段不做（雙頂/雙底的回調買點同一條）----
    _wg = {}
    if rules.get('wave_limit'):
        from core import momentum_lib as _ml
        # 做多數上漲波段、做空數下跌波段（方向要分開，否則下跌趨勢裡的空頭信號會被上漲波段數誤擋）
        _wg = {'long': _ml.wave_gate(symbol, work, cfg, direction='long'),
               'short': _ml.wave_gate(symbol, work, cfg, direction='short')}

    hits = []
    # 2026-12-15（使用者）：取消「雙頂→右側回調買點」「雙頂→破底翻→回調買點」
    # 與鏡像的「雙底→右肩回調賣點」「雙底→假突破→回調賣點」——head_shoulder 現在只輸出
    # 下面的 double_top 結構分支。legacy 路徑（tests/verify_head_shoulder.py 逐欄比對原倉）
    # 仍走舊流程，所以原倉 fidelity 不受影響。
    _legacy_path = bool(rules.get('legacy'))
    long_r = scan_long(symbol, work, fix_missing, rules, cfg) if _legacy_path else None
    if long_r and _wg:
        _g = _wg['long']
        long_r['wave_gate'] = _g
        if not _g['ok']:
            long_r = None
    if long_r:
        hits.append(_to_hit(symbol, long_r, work, chip_box, rules))
    short_r = scan_short(symbol, work, fix_missing, rules, cfg) if _legacy_path else None
    if short_r and _wg:
        _g2 = _wg['short']
        short_r['wave_gate'] = _g2
        if not _g2['ok']:
            short_r = None
    if short_r:
        hits.append(_to_hit(symbol, short_r, work, chip_box, rules))

    # 子形態（2026-12-15 重新定義）：雙頂回調買點 —— 純結構判定、不評分。
    # legacy 路徑（tests/verify_head_shoulder.py 逐欄比對）不掛，原倉輸出不動。
    # 判定用 long_df（長窗口，預設 2y）——形態跨度 >60 根＋中間箱體，8mo 切片一定會切掉前一個頂。
    if not rules.get('legacy'):
        src = work
        if long_df is not None and len(long_df) >= MIN_BARS:
            try:
                src = long_df.drop(columns=['AdjClose'], errors='ignore')
            except Exception:  # noqa: BLE001
                src = long_df
        hits.extend(scan_double_top(symbol, src, cfg))
        # 做空鏡像（2026-12-16）：雙底回調賣點三支，跑在同一份長窗口 src 上
        if bool(_dt_params(cfg).get('short_enabled', True)):
            hits.extend(scan_double_bottom(symbol, src, cfg))

    # 只擋完全重複的同一事件（去重鍵含 direction+pattern，不用 symbol 單鍵）
    seen, out = set(), []
    for h in hits:
        key = (h['symbol'], h['direction'], h['pattern'],
               h.get('dedup_key') or h.get('pullback_date'))
        if key in seen:
            continue
        seen.add(key)
        out.append(h)
    # 2026-12-03：上方未補的下跌裂口（口徑見 core/gap_lib.py）→ detail／marks／levels＋可選加分。
    # cfg['legacy']（原倉逐欄比對路徑）時 attach_gaps 原樣回傳，不會動到 fidelity 輸出。
    # 結構判定分支（score_mode='structural'）不吃分數：掛裂口資訊但 score_bonus 強制 0。
    from core import gap_lib as _gl
    struct = [h for h in out if h.get('score_mode') == 'structural']
    normal = [h for h in out if h.get('score_mode') != 'structural']
    normal = _gl.attach_gaps(normal, work, cfg)
    if struct:
        _cfg_ns = dict(cfg or {})
        _g = _cfg_ns.get('gap_above')
        if isinstance(_g, dict):
            _g = dict(_g)
            _g['score_bonus'] = 0.0
            _cfg_ns['gap_above'] = _g
        struct = _gl.attach_gaps(struct, work, _cfg_ns)
    return normal + struct


# ---------------------------------------------------------------- 可選：30 分鐘確認（預設不在流程內）

def yahoo_symbol(sym: str) -> str:
    return str(sym).replace('.', '-')


def default_intraday_30m_signal(signal_type: str = '無訊號') -> dict:
    return {
        'has_30m_signal': False,
        'signal_type': signal_type,
        'signal_priority': 0,
        'signal_time': None,
        'signal_detail': '',
    }


def analyze_intraday_30m_buy_signal(df30: pd.DataFrame, pullback_date=None) -> dict:
    result = default_intraday_30m_signal()
    if df30 is None or len(df30) < 12:
        return result

    x = df30.copy().dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(x) < 12:
        return result
    if pullback_date:
        try:
            cutoff = pd.Timestamp(str(pullback_date))
            x = x[x['Date'] >= cutoff].reset_index(drop=True)
        except Exception:
            pass
    if len(x) < 12:
        return result

    best = None
    for i in range(6, len(x)):
        base = x.iloc[max(0, i - 6):i]
        if len(base) < 4:
            continue
        prev_low = float(base['Low'].min())
        prev_high = float(base['High'].max())
        low_i = float(x.iloc[i]['Low'])
        close_i = float(x.iloc[i]['Close'])

        # 30m 破底翻後回前高
        if low_i < prev_low * 0.998 and close_i >= prev_low:
            trigger_high = max(prev_high, float(x.iloc[i]['High']))
            for j in range(i, min(len(x), i + 7)):
                close_j = float(x.iloc[j]['Close'])
                if close_j >= trigger_high * 0.998:
                    cand = {
                        'has_30m_signal': True,
                        'signal_type': '30m破底翻回前高',
                        'signal_priority': 2,
                        'signal_time': pd.Timestamp(x.iloc[j]['Date']).strftime('%Y-%m-%d %H:%M'),
                        'signal_detail': f'30m低點跌破前低後，{pd.Timestamp(x.iloc[j]["Date"]).strftime("%m-%d %H:%M")} 收回前高 {trigger_high:.2f}',
                    }
                    best = cand if best is None or cand['signal_priority'] > best['signal_priority'] else best
                    break

        # 30m 震倉後回前高
        body_low = min(float(x.iloc[i]['Open']), close_i)
        wick_ratio = ((body_low - low_i) / body_low) if body_low > 0 else 0.0
        if low_i < prev_low * 0.997 and wick_ratio >= 0.003:
            for j in range(i, min(len(x), i + 9)):
                close_j = float(x.iloc[j]['Close'])
                if close_j >= prev_high * 0.998:
                    cand = {
                        'has_30m_signal': True,
                        'signal_type': '30m震倉後回前高',
                        'signal_priority': 1,
                        'signal_time': pd.Timestamp(x.iloc[j]['Date']).strftime('%Y-%m-%d %H:%M'),
                        'signal_detail': f'30m震倉下插後，{pd.Timestamp(x.iloc[j]["Date"]).strftime("%m-%d %H:%M")} 收回前高 {prev_high:.2f}',
                    }
                    if best is None or cand['signal_priority'] > best['signal_priority']:
                        best = cand
                    break

    return best or result


def analyze_intraday_30m_short_signal(df30: pd.DataFrame, pullback_date=None) -> dict:
    result = default_intraday_30m_signal()
    if df30 is None or len(df30) < 12:
        return result

    x = df30.copy().dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(x) < 12:
        return result
    if pullback_date:
        try:
            cutoff = pd.Timestamp(str(pullback_date))
            x = x[x['Date'] >= cutoff].reset_index(drop=True)
        except Exception:
            pass
    if len(x) < 12:
        return result

    best = None
    for i in range(6, len(x)):
        base = x.iloc[max(0, i - 6):i]
        if len(base) < 4:
            continue
        prev_low = float(base['Low'].min())
        prev_high = float(base['High'].max())
        high_i = float(x.iloc[i]['High'])
        close_i = float(x.iloc[i]['Close'])

        # 30m 假突破後回前低
        if high_i > prev_high * 1.002 and close_i <= prev_high:
            trigger_low = min(prev_low, float(x.iloc[i]['Low']))
            for j in range(i, min(len(x), i + 7)):
                close_j = float(x.iloc[j]['Close'])
                if close_j <= trigger_low * 1.002:
                    cand = {
                        'has_30m_signal': True,
                        'signal_type': '30m假突破回前低',
                        'signal_priority': 2,
                        'signal_time': pd.Timestamp(x.iloc[j]['Date']).strftime('%Y-%m-%d %H:%M'),
                        'signal_detail': f'30m高點假突破前高後，{pd.Timestamp(x.iloc[j]["Date"]).strftime("%m-%d %H:%M")} 跌回前低 {trigger_low:.2f}',
                    }
                    best = cand if best is None or cand['signal_priority'] > best['signal_priority'] else best
                    break

        # 30m 上插震倉後回前低
        body_high = max(float(x.iloc[i]['Open']), close_i)
        wick_ratio = ((high_i - body_high) / body_high) if body_high > 0 else 0.0
        if high_i > prev_high * 1.003 and wick_ratio >= 0.003:
            for j in range(i, min(len(x), i + 9)):
                close_j = float(x.iloc[j]['Close'])
                if close_j <= prev_low * 1.002:
                    cand = {
                        'has_30m_signal': True,
                        'signal_type': '30m上插震倉後回前低',
                        'signal_priority': 1,
                        'signal_time': pd.Timestamp(x.iloc[j]['Date']).strftime('%Y-%m-%d %H:%M'),
                        'signal_detail': f'30m上插震倉後，{pd.Timestamp(x.iloc[j]["Date"]).strftime("%m-%d %H:%M")} 跌回前低 {prev_low:.2f}',
                    }
                    if best is None or cand['signal_priority'] > best['signal_priority']:
                        best = cand
                    break

    return best or result


def enrich_hits_intraday(hits, frames_30m=None, batch=20, period='1mo'):
    """可選（預設不在流程內；combine／排程端會另接，本機無網測不到）。
    行為照抄原 enrich_rows_with_intraday_30m（行 458-513）：
      - 寫 intraday_30m_signal / _status / _signal_time / _priority / _detail 進 Hit.detail
      - 36 小時内（回調日當日或次日上午）有訊號 → score += 8，否則 status='過期'
      - needs_intraday_reversal=True 且無 30m 訊號 → 該條剔除（不進榜單）
    frames_30m = {yahoo_symbol: 30m OHLCV(帶 'Date' 欄)}；缺省時才用 yfinance 抓
    （period='1mo', interval='30m', batch=20, prepost=False；不使用 SIGALRM）。
    回傳保留下來的 hits 清單。"""
    if not hits:
        return hits
    symbol_map = {}
    for h in hits:
        if h.get('direction') in ('做多', '做空'):
            symbol_map.setdefault(yahoo_symbol(str(h['symbol'])), []).append(h)
    if not symbol_map:
        return hits

    intraday = dict(frames_30m or {})
    missing = [ys for ys in symbol_map if ys not in intraday]
    if missing:
        try:
            import yfinance as yf
            data = yf.download(tickers=' '.join(missing), period=period, interval='30m',
                               auto_adjust=False, group_by='ticker', progress=False,
                               threads=False, prepost=False, timeout=30)
            if data is not None and len(data):
                if isinstance(data.columns, pd.MultiIndex) and data.columns.nlevels == 2:
                    for ys in missing:
                        try:
                            sdf = data[ys].copy().reset_index()
                            if len(sdf.dropna(how='all')):
                                intraday[ys] = sdf
                        except Exception:
                            pass
                elif len(missing) == 1:
                    intraday[missing[0]] = data.reset_index()
        except Exception:
            pass

    kept = []
    for ys, rows in symbol_map.items():
        df30 = intraday.get(ys)
        for row in rows:
            det = row['detail']
            if df30 is None:
                signal = default_intraday_30m_signal('無數據')
            elif row.get('direction') == '做空':
                signal = analyze_intraday_30m_short_signal(df30, pullback_date=row.get('pullback_date'))
            else:
                signal = analyze_intraday_30m_buy_signal(df30, pullback_date=row.get('pullback_date'))
            det['intraday_30m_signal'] = signal
            det['intraday_30m_status'] = '有' if signal.get('has_30m_signal') else '無'
            det['intraday_30m_signal_time'] = signal.get('signal_time')
            det['intraday_30m_priority'] = int(signal.get('signal_priority', 0) or 0)
            det['intraday_30m_detail'] = signal.get('signal_detail', '')

            if signal.get('has_30m_signal'):
                signal_time_str = signal.get('signal_time')
                pullback_date_str = row.get('pullback_date')
                add_bonus = False
                if signal_time_str and pullback_date_str:
                    try:
                        signal_dt = pd.Timestamp(signal_time_str)
                        pullback_dt = pd.Timestamp(str(pullback_date_str))
                        hours_diff = (signal_dt - pullback_dt).total_seconds() / 3600
                        if 0 <= hours_diff <= INTRADAY_30M_MAX_HOURS_AFTER:
                            add_bonus = True
                    except Exception:
                        pass
                if add_bonus:
                    row['score'] = round(float(row.get('score', 0.0)) + INTRADAY_30M_BONUS, 1)
                    det['score'] = row['score']
                else:
                    det['intraday_30m_status'] = '過期'
            needs_intraday_reversal = bool(det.get('needs_intraday_reversal'))
            if needs_intraday_reversal and not signal.get('has_30m_signal'):
                continue
            kept.append(row)
    return kept

