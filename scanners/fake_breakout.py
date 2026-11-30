"""fake_breakout — 假突破／破底翻 偵測器（統一掃描器模組）。

由 us-fake-breakout-scanner 的 us_pattern_scan.py 逐行忠實移植（CONTRACT §3）：
判定邏輯與全部打分常數照抄原檔，改動只有：
  1) 資料介面：df = DatetimeIndex 的 OHLCV 切片（無 Date 欄、無 AdjClose）。
     原 ``df.iloc[k]['Date']`` → ``df.index[k]``（同一 Timestamp，值不變）。
  2) 去重鍵修復：做多、做空各留最高分一條（原 downstream 按 symbol 單鍵去重
     會互吃多空兩條，本模組不複製該缺陷；方向內部行為與原檔一致）。
  3) 新增標記輸出：scan_long/scan_short 在选中最佳候選時把兩腳 idx、
     突破/破底 idx、confirm idx 與水準值記入 '_fb_idx'，scan_symbol 轉成
     marks/levels（CONTRACT §4 fake_breakout 行）。
股票池/抓數/榜單分帶等外圍邏輯由 core + worker + combine 提供，不在本模組。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

SCANNER = "fake_breakout"
DEFAULT_PERIOD = "8mo"
MIN_BARS = 140

# ---- 原檔模組級常數（行 23-29，逐字照抄）----
SWING_WINDOW = 3
SHORT_TREND_LOOKBACK = 30
LONG_TREND_LOOKBACK = 90
LONG_TERM_TREND_BONUS = 5
MIN_DOUBLE_STRUCTURE_GAP = 20
DOUBLE_STRUCTURE_WIDE_GAP_BONUS = 5
DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD = 60

# 原檔打分硬編碼常數（scan_long/scan_short 內）
BREAK_MAG_MIN = 0.005
BREAK_MAG_MAX = 0.08
DOUBLE_STRUCTURE_PCT_MAX = 0.03
CONFIRM_RECENT_BARS = 30

# ---- 箱體幾何參數（2026-11-30：只影響畫出来的 marks，不改命中判定/分數；
#      cfg（scan_config.yaml 的 scanners.fake_breakout 段）可用
#      box_max_bars / box_min_width_pct 覆蓋）----
BOX_MAX_BARS = 60            # 箱體日數上限（以靠近突破/破底日的腳為準往回含）
BOX_MIN_WIDTH_PCT = 0.005    # 包絡帶寬 <0.5% → 不画長方形，改画 hline 窄帶對


def get_list_filters() -> dict:
    """榜單門檻沿用原倉：主掃描段無門檻（分帶/榜單在 combine），回 {}。"""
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
        score += 12
    if (not bullish) and row['Close'] < row['Open']:
        score += 12
    if avg20_body > 0 and body > avg20_body:
        score += 8
    if avg20_vol > 0 and row['Volume'] > avg20_vol:
        score += 8
    return score


def trailing_avg_dollar_volume(df, idx, days=20):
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


def pct_diff(a, b):
    denom = (abs(a)+abs(b))/2.0
    return abs(a-b)/denom if denom else 999


def valid_double_bottom_structure(sdf: pd.DataFrame, li: int, lj: int) -> bool:
    if lj <= li:
        return False
    if (lj - li) < MIN_DOUBLE_STRUCTURE_GAP:
        return False
    middle = sdf.iloc[li+1:lj]
    if len(middle) == 0:
        return False
    left_low = float(sdf.iloc[li]['Low'])
    right_low = float(sdf.iloc[lj]['Low'])
    threshold = min(left_low, right_low)
    if float(middle['Low'].min()) < threshold:
        return False
    return True


def valid_double_top_structure(sdf: pd.DataFrame, hi: int, hj: int) -> bool:
    if hj <= hi:
        return False
    if (hj - hi) < MIN_DOUBLE_STRUCTURE_GAP:
        return False
    middle = sdf.iloc[hi+1:hj]
    if len(middle) == 0:
        return False
    left_high = float(sdf.iloc[hi]['High'])
    right_high = float(sdf.iloc[hj]['High'])
    threshold = max(left_high, right_high)
    if float(middle['High'].max()) > threshold:
        return False
    return True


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
        prev_date = df.index[current[-1]['idx']]
        point_date = df.index[point['idx']]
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
            'start_date': df.index[group[0]['idx']].strftime('%Y-%m-%d'),
            'end_date': df.index[group[-1]['idx']].strftime('%Y-%m-%d'),
            'representative_date': df.index[rep['idx']].strftime('%Y-%m-%d'),
            'representative_price': round(float(rep['price_level']), 2),
            'count': len(group),
        })
    return out


# ---------------------------------------------------------------- 主掃描

def scan_long(symbol, df):
    """破底翻做多：與原檔 scan_long 逐行一致，只在選中最佳 candidate 前
    把兩腳/破底/收復 idx 與水準值塞進 '_fb_idx'（供 marks 用）。"""
    if len(df) < 140:
        return None
    sdf, lows = local_extrema(df, 'low', 90, SWING_WINDOW)
    candidates = []
    base_offset = len(df) - len(sdf)
    for i in range(len(lows)):
        for j in range(i+1, len(lows)):
            li, lj = lows[i], lows[j]
            if not valid_double_bottom_structure(sdf, li, lj):
                continue
            p1, p2 = float(sdf.iloc[li]['Low']), float(sdf.iloc[lj]['Low'])
            if pct_diff(p1, p2) > 0.03:
                continue
            zone_low = min(p1, p2)
            post = sdf.iloc[lj+1:].copy()
            if len(post) < 3:
                continue
            breakdown_idx = None
            breakdown_mag = None
            for k in range(lj+1, len(sdf)):
                low = float(sdf.iloc[k]['Low'])
                close = float(sdf.iloc[k]['Close'])
                break_price = min(low, close)
                mag = (zone_low - break_price) / zone_low
                if 0.005 <= mag <= 0.08:
                    breakdown_idx = k
                    breakdown_mag = mag
                    break
            if breakdown_idx is None or breakdown_idx <= 0:
                continue
            prev_bar = sdf.iloc[breakdown_idx - 1]
            reclaim_low = min(float(prev_bar['Open']), float(prev_bar['Close']))
            reclaim_high = max(float(prev_bar['Open']), float(prev_bar['Close']))
            confirm_idx = None
            for k in range(breakdown_idx + 1, len(sdf)):
                close = float(sdf.iloc[k]['Close'])
                high = float(sdf.iloc[k]['High'])
                if close >= reclaim_low or high >= reclaim_low:
                    confirm_idx = k
                    break
            if confirm_idx is None:
                continue
            global_breakdown = base_offset + breakdown_idx
            global_confirm = base_offset + confirm_idx
            if global_confirm < len(df) - 30:
                continue
            avg_dollar_volume = trailing_avg_dollar_volume(df, global_confirm, days=20)
            liquidity_band = liquidity_band_from_avg_dollar_volume(avg_dollar_volume)
            if not liquidity_band or avg_dollar_volume is None:
                continue
            confirm_close = float(df.iloc[global_confirm]['Close'])
            confirm_high = float(df.iloc[global_confirm]['High'])
            confirm_low = float(df.iloc[global_confirm]['Low'])
            fib618 = reclaim_low + 0.618 * (reclaim_high - reclaim_low)
            avg20_vol = float(df.iloc[max(0, global_confirm - 20):global_confirm]['Volume'].mean()) if global_confirm > 0 else 0.0
            confirm_vol = float(df.iloc[global_confirm]['Volume'])
            volume_feature = '确认放量' if avg20_vol > 0 and confirm_vol > avg20_vol else '一般'
            recent_windows = [{
                'start_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'end_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_price': round(confirm_close, 2),
                'count': 1,
                'avg_20d_dollar_volume': round(float(avg_dollar_volume), 2),
                'liquidity_band': liquidity_band,
            }]
            score = 50
            score += max(0, 15 - pct_diff(p1, p2) * 500)
            if (lj - li) >= DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD:
                score += DOUBLE_STRUCTURE_WIDE_GAP_BONUS
            score += max(0, 10 - abs(float(breakdown_mag or 0.0) - 0.025) * 120)
            score += score_confirm_day(df, global_confirm, bullish=True)
            if confirm_close >= reclaim_high:
                score += 6
            elif confirm_high >= reclaim_high:
                score += 3
            if confirm_low >= zone_low:
                score += 4
            logic = '破底翻本體：近似雙底被向下跌破後，價格拉回至跌破日前一天陰陽燭區間；不包含突破趨勢線後再找回調的延伸條件'
            cand = make_result(
                symbol=symbol,
                direction='做多',
                pattern='破底翻确认',
                zone=f"前一日陰陽燭區間 {reclaim_low:.2f}-{reclaim_high:.2f}",
                event_date=df.index[global_breakdown],
                confirm_date=df.index[global_confirm],
                pullback_date=df.index[global_confirm],
                price=df.iloc[-1]['Close'],
                fib618=fib618,
                volume_feature=volume_feature,
                slowdown_feature='不適用',
                score=score,
                logic=logic,
                recent_windows=recent_windows,
            )
            # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
            cand['_fb_idx'] = {
                'foot1_idx': base_offset + li,
                'foot2_idx': base_offset + lj,
                'event_idx': global_breakdown,
                'confirm_idx': global_confirm,
                'p1': p1, 'p2': p2,
                'structure_low': zone_low,          # 雙底低線（原 zone_low）
                'zone_low': reclaim_low,            # 收復區間下沿（原 zone 字串）
                'zone_high': reclaim_high,          # 收復區間上沿
                'reclaim_low': reclaim_low,
                'reclaim_high': reclaim_high,
            }
            candidates.append(cand)
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x['score'], x['_sort_confirm'], x['_sort_event']), reverse=True)
    return candidates[0]


def scan_short(symbol, df):
    """假突破做空：與原檔 scan_short 逐行一致，只在選中最佳 candidate 前
    把兩腳/突破/確認 idx 與水準值塞進 '_fb_idx'（供 marks 用）。"""
    if len(df) < 140:
        return None
    sdf, highs = local_extrema(df, 'high', 90, SWING_WINDOW)
    candidates = []
    base_offset = len(df) - len(sdf)
    for i in range(len(highs)):
        for j in range(i+1, len(highs)):
            hi, hj = highs[i], highs[j]
            if not valid_double_top_structure(sdf, hi, hj):
                continue
            p1, p2 = float(sdf.iloc[hi]['High']), float(sdf.iloc[hj]['High'])
            if pct_diff(p1, p2) > 0.03:
                continue
            zone_low = min(p1, p2)
            zone_high = max(p1, p2)
            post = sdf.iloc[hj+1:].copy()
            if len(post) < 3:
                continue
            breakout_idx = None
            breakout_mag = None
            for k in range(hj+1, len(sdf)):
                high = float(sdf.iloc[k]['High'])
                close = float(sdf.iloc[k]['Close'])
                break_price = max(high, close)
                mag = (break_price - zone_high) / zone_high
                if 0.005 <= mag <= 0.08:
                    breakout_idx = k
                    breakout_mag = mag
                    break
            if breakout_idx is None:
                continue
            confirm_idx = None
            for k in range(breakout_idx + 1, len(sdf)):
                close = float(sdf.iloc[k]['Close'])
                if close <= zone_low:
                    confirm_idx = k
                    break
            if confirm_idx is None:
                continue
            global_breakout = base_offset + breakout_idx
            global_confirm = base_offset + confirm_idx
            if global_confirm < len(df) - 30:
                continue
            avg_dollar_volume = trailing_avg_dollar_volume(df, global_confirm, days=20)
            liquidity_band = liquidity_band_from_avg_dollar_volume(avg_dollar_volume)
            if not liquidity_band or avg_dollar_volume is None:
                continue
            confirm_close = float(df.iloc[global_confirm]['Close'])
            confirm_high = float(df.iloc[global_confirm]['High'])
            confirm_low = float(df.iloc[global_confirm]['Low'])
            fib618 = zone_low + 0.618 * (zone_high - zone_low)
            avg20_vol = float(df.iloc[max(0, global_confirm - 20):global_confirm]['Volume'].mean()) if global_confirm > 0 else 0.0
            confirm_vol = float(df.iloc[global_confirm]['Volume'])
            volume_feature = '确认放量' if avg20_vol > 0 and confirm_vol > avg20_vol else '一般'
            recent_windows = [{
                'start_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'end_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_price': round(confirm_close, 2),
                'count': 1,
                'avg_20d_dollar_volume': round(float(avg_dollar_volume), 2),
                'liquidity_band': liquidity_band,
            }]
            score = 50
            score += max(0, 15 - pct_diff(p1, p2) * 500)
            if (hj - hi) >= DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD:
                score += DOUBLE_STRUCTURE_WIDE_GAP_BONUS
            score += max(0, 10 - abs(float(breakout_mag) - 0.025) * 120)
            score += score_confirm_day(df, global_confirm, bullish=False)
            if confirm_close <= zone_low:
                score += 6
            elif confirm_low <= zone_low:
                score += 3
            if confirm_high <= zone_high:
                score += 4
            logic = '假突破本體：近似雙頂被向上假突破後，價格重新跌回原阻力區下方；不包含跌破趨勢線後再等回抽的延伸條件'
            cand = make_result(
                symbol=symbol,
                direction='做空',
                pattern='假突破确认',
                zone=f"原阻力區 {zone_low:.2f}-{zone_high:.2f}",
                event_date=df.index[global_breakout],
                confirm_date=df.index[global_confirm],
                pullback_date=df.index[global_confirm],
                price=df.iloc[-1]['Close'],
                fib618=fib618,
                volume_feature=volume_feature,
                slowdown_feature='不適用',
                score=score,
                logic=logic,
                recent_windows=recent_windows,
            )
            # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
            cand['_fb_idx'] = {
                'foot1_idx': base_offset + hi,
                'foot2_idx': base_offset + hj,
                'event_idx': global_breakout,
                'confirm_idx': global_confirm,
                'p1': p1, 'p2': p2,
                'structure_low': zone_low,          # 雙頂低沿（= zone_low）
                'zone_low': zone_low,
                'zone_high': zone_high,
            }
            candidates.append(cand)
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x['score'], x['_sort_confirm'], x['_sort_event']), reverse=True)
    return candidates[0]


# 原檔 scan_stage2_dataset（行 728）的照抄版（stderr 日誌改由 worker 分派）。
# 統一流程中由 scanner_worker 直接逐股調 scan_symbol，本函數僅保留對照用。
def scan_stage2_dataset(stage2, mapped):
    results = []
    long_count = 0
    short_count = 0
    for ys, df in stage2.items():
        try:
            df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
            if len(df) < 120:
                continue
            long_r = scan_long(mapped[ys], df)
            short_r = scan_short(mapped[ys], df)
            if long_r:
                results.append(long_r)
                long_count += 1
            if short_r:
                results.append(short_r)
                short_count += 1
        except Exception:
            continue
    return results, long_count, short_count


# ---------------------------------------------------------------- Hit 組裝

def _d(df, idx) -> str:
    return pd.Timestamp(df.index[idx]).strftime('%Y-%m-%d')


def _box_envelope(df, a, b):
    """[a, b]（含端點，位置索引）內實際 High/Low 的包絡 (lo, hi)。"""
    lo = float(df['Low'].iloc[a:b + 1].min())
    hi = float(df['High'].iloc[a:b + 1].max())
    return lo, hi


def _box_width_pct(lo, hi):
    mid = (lo + hi) / 2.0
    return (hi - lo) / mid * 100.0 if mid else 999.0


def _consolidation_marks(df, mi, box_lbl, band_lbl,
                         box_max_bars=BOX_MAX_BARS,
                         box_min_width_pct=BOX_MIN_WIDTH_PCT):
    """取代舊「兩腳等高線帶 × 兩腳全跨度」細長條 rect。
    新箱體 = 突破/破底前的實際整理段落：
      * 日期段 [foot1_idx, foot2_idx]（結構兩腳即整理段），跨度超過
        box_max_bars 根時從左端截斷，保留靠近突破日的一段；
      * 價格帶 = 該段 actual High/Low 包絡（不是兩腳突破水準的 min/max）；
      * 包絡寬 < box_min_width_pct（本来就是兩三根 K 線內的窄帶）→ 不画
        長方形壓在走勢上，改画 hline 窄帶對（label 保留原箱體語義）；
      * label 一律附「區間高/低、跨 N 根、寬 x.x%」方便核對。"""
    a, b = sorted((int(mi['foot1_idx']), int(mi['foot2_idx'])))
    a = max(a, b - max(int(box_max_bars), 3) + 1)
    lo, hi = _box_envelope(df, a, b)
    n = b - a + 1
    w = _box_width_pct(lo, hi)
    stats = f"區間高{hi:.2f}/低{lo:.2f}·跨{n}根·寬{w:.2f}%"
    if w < float(box_min_width_pct):
        return [
            {'type': 'hline', 'p': round(lo, 2), 'd1': _d(df, a), 'd2': _d(df, b),
             'label': f'窄帶|{band_lbl} {stats}', 'color': 'structure'},
            {'type': 'hline', 'p': round(hi, 2), 'd1': _d(df, a), 'd2': _d(df, b),
             'label': f'窄帶|{band_lbl} {stats}', 'color': 'structure'},
        ]
    return [{'type': 'rect', 'd1': _d(df, a), 'd2': _d(df, b),
             'p1': round(lo, 2), 'p2': round(hi, 2),
             'label': f'{box_lbl} {stats}', 'color': 'structure'}]


def _build_marks(df, mi, direction, fib618,
                 box_max_bars=BOX_MAX_BARS, box_min_width_pct=BOX_MIN_WIDTH_PCT):
    """CONTRACT §4 fake_breakout：兩腳 point + 連線 path、突破前整理箱 rect
    （舊「雙底區／原阻力區」等高細長條已換成 High/Low 包絡箱，見
    _consolidation_marks）、突破(破底)日 vline、收復/跌回水準 hline、
    fib618 hline、確認日 vline。"""
    d1, d2 = _d(df, mi['foot1_idx']), _d(df, mi['foot2_idx'])
    p1, p2 = float(mi['p1']), float(mi['p2'])
    zl, zh = float(mi['zone_low']), float(mi['zone_high'])
    if direction == '做多':
        foot_lbl1, foot_lbl2, leg_lbl = '底1', '底2', '雙底兩腳'
        box_lbl, band_lbl = '破底前箱體（雙底整理區）', '雙底區'
        ev_lbl, lvl_lbls = '破底日', ('收復水準（前一日K線下沿）', '前一日K線上沿')
        lvl_colors = ('support', 'resist')
    else:
        foot_lbl1, foot_lbl2, leg_lbl = '頂1', '頂2', '雙頂兩腳'
        box_lbl, band_lbl = '突破前箱體（雙頂整理區）', '原阻力區（突破區）'
        ev_lbl, lvl_lbls = '突破日', ('跌回水準（原阻力區下沿）', '原阻力區上沿')
        lvl_colors = ('support', 'resist')
    marks = [
        {'type': 'point', 'd': d1, 'p': round(p1, 2), 'label': foot_lbl1, 'color': 'structure', 'shape': 'dot'},
        {'type': 'point', 'd': d2, 'p': round(p2, 2), 'label': foot_lbl2, 'color': 'structure', 'shape': 'dot'},
        {'type': 'path', 'pts': [[d1, round(p1, 2)], [d2, round(p2, 2)]], 'label': leg_lbl, 'color': 'structure'},
    ]
    marks += _consolidation_marks(df, mi, box_lbl, band_lbl,
                                  box_max_bars, box_min_width_pct)
    marks += [
        {'type': 'vline', 'd': _d(df, mi['event_idx']), 'label': ev_lbl, 'color': 'trigger'},
        {'type': 'hline', 'p': round(zl, 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': lvl_lbls[0], 'color': lvl_colors[0]},
        {'type': 'hline', 'p': round(zh, 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': lvl_lbls[1], 'color': lvl_colors[1]},
        {'type': 'hline', 'p': round(float(fib618), 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': 'fib618', 'color': 'fib'},
        {'type': 'vline', 'd': _d(df, mi['confirm_idx']), 'label': '確認日', 'color': 'note'},
    ]
    return marks


def _to_hit(symbol, r, df, box_cfg=None):
    """把原 make_result 記錄包裝成 CONTRACT §3 Hit；原欄位全進 detail。"""
    mi = r.pop('_fb_idx')
    box_max_bars, box_min_width_pct = box_cfg or (BOX_MAX_BARS, BOX_MIN_WIDTH_PCT)
    detail = dict(r)
    # _sort_* 是 Timestamp（原欄位），轉成字串以便 JSON 序列化（值不變）
    for k in ('_sort_pullback', '_sort_event', '_sort_confirm'):
        if k in detail and not isinstance(detail[k], str):
            detail[k] = str(detail[k])
    win = (r.get('recent_windows') or [{}])[0]
    levels = {
        'zone_low': round(float(mi['zone_low']), 2),
        'zone_high': round(float(mi['zone_high']), 2),
        'fib618': float(r['fib618']),
        'structure_low': round(float(mi['structure_low']), 2),
    }
    if r['direction'] == '做多':
        levels['reclaim_high'] = round(float(mi['reclaim_high']), 2)
    hit = {
        'symbol': symbol,
        'scanner': SCANNER,
        'pattern': r['pattern'],
        'direction': r['direction'],
        'score': r['score'],
        'event_date': r['event_date'],
        'confirm_date': r['confirm_date'],
        'trigger_date': r['confirm_date'],
        'pullback_date': r['pullback_date'],
        'price': r['price'],
        'levels': levels,
        'marks': _build_marks(df, mi, r['direction'], r['fib618'],
                              box_max_bars, box_min_width_pct),
        'band': win.get('liquidity_band') or '20m_to_50m',
        'avg_20d_dollar_volume': win.get('avg_20d_dollar_volume'),
        'detail': detail,
    }
    return hit


def scan_symbol(symbol, df, cfg):
    """df = 已按 8mo 切片、已復權、流動性已在 combine 前過濾的 OHLCV
    （DatetimeIndex，欄 Open/High/Low/Close/Volume；不用 AdjClose）。
    做多、做空各留最高分一條（原按整股單鍵去重吃條的缺陷不複製）。"""
    hits = []
    cfg = cfg or {}
    box_cfg = (int(cfg.get('box_max_bars', BOX_MAX_BARS)),
               float(cfg.get('box_min_width_pct', BOX_MIN_WIDTH_PCT)))
    long_r = scan_long(symbol, df)
    if long_r:
        hits.append(_to_hit(symbol, long_r, df, box_cfg))
    short_r = scan_short(symbol, df)
    if short_r:
        hits.append(_to_hit(symbol, short_r, df, box_cfg))
    return hits
