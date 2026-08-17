#!/usr/bin/env python3
import argparse
import json
import os
import traceback
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from us_pattern_scan import (
    NASDAQ_LISTED_URL,
    OTHER_LISTED_URL,
    append_log,
    download_bars,
    fetch_text,
    is_regular_security,
    local_extrema,
    parse_nasdaq_listed,
    parse_other_listed,
    split_into_shards,
    trailing_avg_dollar_volume,
    yahoo_symbol,
)

def pct(a, b):
    if b == 0:
        return 0.0
    return (a / b - 1.0) * 100.0

def rolling_sma(series: pd.Series, n: int) -> pd.Series:
    return series.rolling(n).mean()

# ============================================================
# 參數配置加載
# ============================================================
CONFIG_PATH = Path(__file__).parent / "config" / "vcp_params.yaml"

def load_config() -> dict:
    try:
        with open(CONFIG_PATH, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Failed to load config: {e}, using defaults")
        return {}

CONFIG = load_config()

# ============================================================
# 動態參數（環境變量優先）
# ============================================================
def get_env_float(key: str, default: float) -> float:
    return float(os.environ.get(key, default))

def get_env_int(key: str, default: int) -> int:
    return int(os.environ.get(key, default))

_vcp = CONFIG.get("vcp", {})
_near_pivot = CONFIG.get("near_pivot", {})
_volume = CONFIG.get("volume", {})
_structure = CONFIG.get("structure", {})
_fibonacci = CONFIG.get("fibonacci", {})
_confirmation = CONFIG.get("confirmation", {})
_scoring = CONFIG.get("scoring", {})
_dynamic = CONFIG.get("dynamic_adjustment", {})
_data_fetch = CONFIG.get("data_fetch", {})
_parallel = CONFIG.get("parallel", {})
_output = CONFIG.get("output", {})
_quality_filter = CONFIG.get("quality_filter", {})
_cup = CONFIG.get("cup_handle", {})
_risk = CONFIG.get("risk_disclaimer", "這是 AI 掃描出的參考買賣點，不涉及投資建議，做多/做空有風險。")

# VCP 核心參數（收紧版）
PRICE_HIGH_LOOKBACK = get_env_int("HERMES_VCP_PRICE_HIGH_LOOKBACK", _vcp.get("price_high_lookback", 120))
CONTRACTION_LOOKBACK = get_env_int("HERMES_VCP_CONTRACTION_LOOKBACK", _vcp.get("contraction_lookback", 80))
PIVOT_WINDOW = get_env_int("HERMES_VCP_PIVOT_WINDOW", _vcp.get("pivot_window", 15))
LAST_TIGHT_WINDOW = get_env_int("HERMES_VCP_LAST_TIGHT_WINDOW", _vcp.get("last_tight_window", 10))
CUP_LOOKBACK = get_env_int("HERMES_VCP_CUP_LOOKBACK", _vcp.get("cup_lookback", 180))
CUP_MIN_BARS = get_env_int("HERMES_VCP_CUP_MIN_BARS", _vcp.get("cup_min_bars", 30))
HANDLE_MIN_BARS = get_env_int("HERMES_VCP_HANDLE_MIN_BARS", _vcp.get("handle_min_bars", 3))
HANDLE_MAX_BARS = get_env_int("HERMES_VCP_HANDLE_MAX_BARS", _vcp.get("handle_max_bars", 25))

# VCP 形態檢測參數（收紧）
MIN_DRAWDOWN = get_env_float("HERMES_VCP_MIN_DRAWDOWN", _vcp.get("min_drawdown", 0.03))
MAX_DRAWDOWN = get_env_float("HERMES_VCP_MAX_DRAWDOWN", _vcp.get("max_drawdown", 0.35))
DRAWDOWN_DECREASE_FACTOR = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_FACTOR", _vcp.get("drawdown_decrease_factor", 0.80))   # 收紧
DRAWDOWN_DECREASE_OFFSET = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_OFFSET", _vcp.get("drawdown_decrease_offset", 0.005))  # 收紧
LOW_PRICE_TOLERANCE = get_env_float("HERMES_VCP_LOW_PRICE_TOLERANCE", _vcp.get("low_price_tolerance", 0.95))                # 收紧
MIN_BARS_BETWEEN_LOWS = get_env_int("HERMES_VCP_MIN_BARS_BETWEEN_LOWS", _vcp.get("min_bars_between_lows", 5))
MIN_PULLBACKS = get_env_int("HERMES_VCP_MIN_PULLBACKS", _vcp.get("min_pullbacks", 3))                                     # 收紧
MAX_PULLBACKS = get_env_int("HERMES_VCP_MAX_PULLBACKS", _vcp.get("max_pullbacks", 4))
LAST_LOW_RECENCY = get_env_int("HERMES_VCP_LAST_LOW_RECENCY", _vcp.get("last_low_recency", 15))                           # 收紧
TIGHT_RANGE_MAX_PCT = get_env_float("HERMES_VCP_TIGHT_RANGE_MAX_PCT", _vcp.get("tight_range_max_pct", 7.0))               # 收紧

NEAR_PIVOT_MIN_PCT = get_env_float("HERMES_VCP_NEAR_PIVOT_MIN_PCT", _near_pivot.get("window_min_pct", -6.0))
NEAR_PIVOT_MAX_PCT = get_env_float("HERMES_VCP_NEAR_PIVOT_MAX_PCT", _near_pivot.get("window_max_pct", 3.0))

VOLUME_DRY_THRESHOLD = get_env_float("HERMES_VCP_VOLUME_DRY_THRESHOLD", _volume.get("dry_threshold", 0.85))
BREAKOUT_VOL_MULTIPLIER = get_env_float("HERMES_VCP_BREAKOUT_VOL_MULTIPLIER", _volume.get("breakout_vol_multiplier", 1.2))
VOLUME_SHRINK_THRESHOLD = get_env_float("HERMES_VCP_VOLUME_SHRINK_THRESHOLD", _volume.get("shrink_threshold", 0.85))

SHORT_TREND_LOOKBACK = get_env_int("HERMES_VCP_SHORT_TREND_LOOKBACK", _structure.get("short_trend_lookback", 30))
LONG_TREND_LOOKBACK = get_env_int("HERMES_VCP_LONG_TREND_LOOKBACK", _structure.get("long_trend_lookback", 90))
SWING_WINDOW = get_env_int("HERMES_VCP_SWING_WINDOW", _structure.get("swing_window", 3))
MIN_BARS_BETWEEN_SWINGS = get_env_int("HERMES_VCP_MIN_BARS_BETWEEN_SWINGS", _structure.get("min_bars_between_swings", 5))
LONG_TERM_TREND_BONUS = get_env_float("HERMES_VCP_LONG_TERM_TREND_BONUS", _structure.get("long_term_trend_bonus", 5.0))

FIB_MAX_RECLAIM_DAYS = get_env_int("HERMES_VCP_FIB_MAX_RECLAIM_DAYS", _fibonacci.get("max_reclaim_days", 5))
FIB_RECLAIM_CLOSE_ABOVE = get_env_float("HERMES_VCP_FIB_RECLAIM_CLOSE_ABOVE", _fibonacci.get("reclaim_close_above", True))
FIB_RECLAIM_GAP_OK = get_env_float("HERMES_VCP_FIB_RECLAIM_GAP_OK", _fibonacci.get("reclaim_gap_ok", True))
FIB_TOUCH_TOLERANCE = get_env_float("HERMES_VCP_FIB_TOUCH_TOLERANCE", _fibonacci.get("touch_tolerance_pct", 0.015))

CONF_MIN_BODY_SHRINK = get_env_float("HERMES_VCP_CONF_MIN_BODY_SHRINK", _confirmation.get("min_body_shrink_pct", 0.85))
CONF_MIN_TR_SHRINK = get_env_float("HERMES_VCP_CONF_MIN_TR_SHRINK", _confirmation.get("min_tr_shrink_pct", 0.90))
CONF_VOL_SHRINK = get_env_float("HERMES_VCP_CONF_VOL_SHRINK", _confirmation.get("vol_shrink_threshold", 1.0))

# 评分
VCP_BASE_SCORE = get_env_float("HERMES_VCP_BASE_SCORE", _scoring.get("vcp", {}).get("base_score", 50.0))
VCP_PER_CONTRACTION = get_env_float("HERMES_VCP_PER_CONTRACTION", _scoring.get("vcp", {}).get("per_contraction", 8.0))
VCP_DISTANCE_WEIGHT = get_env_float("HERMES_VCP_DISTANCE_WEIGHT", _scoring.get("vcp", {}).get("distance_weight", 2.0))
VCP_TIGHT_RANGE_WEIGHT = get_env_float("HERMES_VCP_TIGHT_RANGE_WEIGHT", _scoring.get("vcp", {}).get("tight_range_weight", 0.8))
VCP_TREND_STRENGTH_WEIGHT = get_env_float("HERMES_VCP_TREND_STRENGTH_WEIGHT", _scoring.get("vcp", {}).get("trend_strength_weight", 0.6))
VCP_VOLUME_DRY_BONUS = get_env_float("HERMES_VCP_VOLUME_DRY_BONUS", _scoring.get("vcp", {}).get("volume_dry_bonus", 8.0))
VCP_BREAKOUT_VOL_BONUS = get_env_float("HERMES_VCP_BREAKOUT_VOL_BONUS", _scoring.get("vcp", {}).get("breakout_vol_bonus", 8.0))
VCP_BREAKOUT_TODAY_BONUS = get_env_float("HERMES_VCP_BREAKOUT_TODAY_BONUS", _scoring.get("vcp", {}).get("breakout_today_bonus", 4.0))
VCP_STRONG_CONTRACTION_BONUS = get_env_float("HERMES_VCP_STRONG_CONTRACTION_BONUS", _scoring.get("vcp", {}).get("strong_contraction_bonus", 6.0))

CUP_BASE_SCORE = get_env_float("HERMES_CUP_BASE_SCORE", _scoring.get("cup_handle", {}).get("base_score", 56.0))
CUP_DISTANCE_WEIGHT = get_env_float("HERMES_CUP_DISTANCE_WEIGHT", _scoring.get("cup_handle", {}).get("distance_weight", 2.0))
CUP_DEPTH_WEIGHT = get_env_float("HERMES_CUP_DEPTH_WEIGHT", _scoring.get("cup_handle", {}).get("cup_depth_weight", 30.0))
CUP_HANDLE_DEPTH_WEIGHT = get_env_float("HERMES_CUP_HANDLE_DEPTH_WEIGHT", _scoring.get("cup_handle", {}).get("handle_depth_weight", 80.0))
CUP_TREND_STRENGTH_WEIGHT = get_env_float("HERMES_CUP_TREND_STRENGTH_WEIGHT", _scoring.get("cup_handle", {}).get("trend_strength_weight", 0.6))
CUP_VOLUME_DRY_BONUS = get_env_float("HERMES_CUP_VOLUME_DRY_BONUS", _scoring.get("cup_handle", {}).get("volume_dry_bonus", 6.0))
CUP_BREAKOUT_VOL_BONUS = get_env_float("HERMES_CUP_BREAKOUT_VOL_BONUS", _scoring.get("cup_handle", {}).get("breakout_vol_bonus", 8.0))
CUP_BREAKOUT_TODAY_BONUS = get_env_float("HERMES_CUP_BREAKOUT_TODAY_BONUS", _scoring.get("cup_handle", {}).get("breakout_today_bonus", 4.0))
CUP_HANDLE_DAYS_BONUS = get_env_float("HERMES_CUP_HANDLE_DAYS_BONUS", _scoring.get("cup_handle", {}).get("handle_days_bonus", 3.0))

DYNAMIC_ADJUSTMENT_ENABLED = _dynamic.get("enabled", True)
ATR_PERIOD = _dynamic.get("atr_period", 14)
HIGH_VOL_PERCENTILE = _dynamic.get("high_volatility_percentile", 80)
LOW_VOL_PERCENTILE = _dynamic.get("low_volatility_percentile", 20)

MIN_PRICE_TO_YEAR_HIGH_PCT = CONFIG.get("trend_filter", {}).get("min_price_to_year_high_pct", 0.65)
HANDLE_BELOW_MIDLINE_PENALTY = CONFIG.get("cup_handle", {}).get("handle_below_midline_penalty", -3.0)

# 杯柄严格参数
RIM_ALIGNMENT_MIN = get_env_float("HERMES_VCP_RIM_ALIGNMENT_MIN", _cup.get("rim_alignment_min", 0.85))
RIM_ALIGNMENT_MAX = get_env_float("HERMES_VCP_RIM_ALIGNMENT_MAX", _cup.get("rim_alignment_max", 1.08))
CUP_DEPTH_MIN = get_env_float("HERMES_VCP_CUP_DEPTH_MIN", _cup.get("cup_depth_min", 0.10))
CUP_DEPTH_MAX = get_env_float("HERMES_VCP_CUP_DEPTH_MAX", _cup.get("cup_depth_max", 0.45))
HANDLE_DEPTH_MIN = get_env_float("HERMES_VCP_HANDLE_DEPTH_MIN", _cup.get("handle_depth_min", 0.02))
HANDLE_DEPTH_MAX = get_env_float("HERMES_VCP_HANDLE_DEPTH_MAX", _cup.get("handle_depth_max", 0.20))
HANDLE_MAX_HEIGHT_PCT = get_env_float("HERMES_VCP_HANDLE_MAX_HEIGHT_PCT", _cup.get("handle_max_height_pct", 0.10))
HANDLE_ALLOW_BELOW_MIDLINE = get_env_float("HERMES_VCP_HANDLE_ALLOW_BELOW_MIDLINE", _cup.get("handle_allow_below_midline", False))

# 数据获取
STAGE1_PERIOD = os.environ.get('HERMES_VCP_STAGE1_PERIOD', _data_fetch.get("stage1_period", "20d"))
STAGE2_PERIOD = os.environ.get('HERMES_VCP_STAGE2_PERIOD', _data_fetch.get("stage2_period", "10mo"))
STAGE1_BATCH = get_env_int("HERMES_VCP_STAGE1_BATCH", _data_fetch.get("stage1_batch", 90))
STAGE2_BATCH = get_env_int("HERMES_VCP_STAGE2_BATCH", _data_fetch.get("stage2_batch", 100))
DOWNLOAD_TIMEOUT = get_env_int("HERMES_VCP_DOWNLOAD_TIMEOUT", _data_fetch.get("download_timeout", 30))
MAX_RETRIES = get_env_int("HERMES_VCP_MAX_RETRIES", _data_fetch.get("max_retries", 3))
RETRY_DELAY = get_env_float("HERMES_VCP_RETRY_DELAY", _data_fetch.get("retry_delay", 5.0))
NASDAQ_CACHE_HOURS = get_env_int("HERMES_VCP_NASDAQ_CACHE_HOURS", _data_fetch.get("nasdaq_cache_hours", 24))

# 并行
STAGE1_BATCH_SIZE = get_env_int("HERMES_VCP_STAGE1_BATCH", _parallel.get("stage1_batch_size", 90))
STAGE2_BATCH_SIZE = get_env_int("HERMES_VCP_STAGE2_BATCH", _parallel.get("stage2_batch_size", 100))
MAX_WORKERS = get_env_int("HERMES_VCP_MAX_WORKERS", _parallel.get("max_workers", 8))
UNIVERSE_SHARD_COUNT = get_env_int("HERMES_VCP_UNIVERSE_SHARD_COUNT", _parallel.get("universe_shard_count", 18))
WORKER_CONCURRENCY = get_env_int("HERMES_VCP_WORKER_CONCURRENCY", _parallel.get("worker_concurrency", 6))

TOP_N = get_env_int("HERMES_VCP_TOP_N", _output.get("top_n", 10))
MARKDOWN_FORMAT = _output.get("markdown_format", True)
INCLUDE_LOGIC = _output.get("include_logic", True)
INCLUDE_RECENT_WINDOWS = _output.get("include_recent_windows", True)

QUALITY_FILTER_ENABLED = _quality_filter.get("enabled", True)
QUALITY_MIN_SCORE_BY_STAGE = _quality_filter.get("min_score_by_stage", {
    "剛突破": 65.0,
    "近突破點": 55.0,
    "整理末端": 40.0,
})
DEFAULT_QUALITY_MIN_SCORE = _quality_filter.get("default_min_score", 50.0)

RISK_DISCLAIMER = _risk

# ============================================================
# 核心检测函数
# ============================================================

def calculate_atr(df, period=14):
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    close = df['Close'].astype(float)
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    return atr

def detect_vcp(symbol: str, df: pd.DataFrame):
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 180:
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        return None

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        return None

    min_price_to_year_high = MIN_PRICE_TO_YEAR_HIGH_PCT
    if DYNAMIC_ADJUSTMENT_ENABLED and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, MIN_PRICE_TO_YEAR_HIGH_PCT - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, MIN_PRICE_TO_YEAR_HIGH_PCT + 0.05)

    if not (latest_close > sma150 and sma150 > sma150_prev20):
        return None
    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    min_price_threshold = year_high * min_price_to_year_high
    if latest_close < min_price_threshold:
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        return None

    recent = df.tail(CONTRACTION_LOOKBACK).reset_index(drop=True)
    _, highs = local_extrema(recent, 'high', lookback=len(recent), window=3, max_results=None)
    _, lows = local_extrema(recent, 'low', lookback=len(recent), window=3, max_results=None)
    if len(highs) < 2 or len(lows) < 2:
        return None

    pullbacks = []
    for li in lows:
        prev_highs = [h for h in highs if h < li]
        if not prev_highs:
            continue
        hi = prev_highs[-1]
        if li - hi < MIN_BARS_BETWEEN_LOWS:
            continue
        h_price = float(recent.iloc[hi]['High'])
        l_price = float(recent.iloc[li]['Low'])
        if h_price <= 0 or l_price <= 0 or l_price >= h_price:
            continue
        dd = (h_price - l_price) / h_price
        if not (MIN_DRAWDOWN <= dd <= MAX_DRAWDOWN):
            continue
        pullbacks.append({
            'high_idx': hi,
            'low_idx': li,
            'high_price': h_price,
            'low_price': l_price,
            'drawdown': dd,
            'date': recent.iloc[li]['Date'],
        })

    if len(pullbacks) < MIN_PULLBACKS:
        return None

    best = None
    max_len = min(MAX_PULLBACKS, len(pullbacks))
    for seq_len in range(MIN_PULLBACKS, max_len + 1):
        for start in range(0, len(pullbacks) - seq_len + 1):
            seq = pullbacks[start:start + seq_len]
            ok = True
            for i in range(1, len(seq)):
                prev = seq[i - 1]
                cur = seq[i]
                if cur['drawdown'] > prev['drawdown'] * DRAWDOWN_DECREASE_FACTOR + DRAWDOWN_DECREASE_OFFSET:
                    ok = False
                    break
                if cur['low_price'] < prev['low_price'] * LOW_PRICE_TOLERANCE:
                    ok = False
                    break
                if cur['low_idx'] - prev['low_idx'] < MIN_BARS_BETWEEN_LOWS:
                    ok = False
                    break
            if not ok:
                continue
            last_low_idx = seq[-1]['low_idx']
            if last_low_idx < len(recent) - LAST_LOW_RECENCY:
                continue
            if best is None or (len(seq), seq[-1]['low_idx'], -seq[-1]['drawdown']) > (len(best), best[-1]['low_idx'], -best[-1]['drawdown']):
                best = seq

    if not best:
        return None

    # ---- 新增：高点收敛检查 ----
    high_prices = [float(recent.iloc[p['high_idx']]['High']) for p in best]
    for i in range(1, len(high_prices)):
        if high_prices[i] >= high_prices[i-1]:
            return None

    # ---- 波动率收缩检查 ----
    atr_80 = calculate_atr(df, 80).iloc[-1]
    atr_20 = calculate_atr(df, 20).iloc[-1]
    if not pd.isna(atr_80) and not pd.isna(atr_20) and atr_20 > atr_80 * 0.85:
        return None

    latest_seg = df.tail(LAST_TIGHT_WINDOW)
    tight_range_pct = (float(latest_seg['High'].max()) - float(latest_seg['Low'].min())) / latest_close * 100.0
    if tight_range_pct > TIGHT_RANGE_MAX_PCT:
        return None

    pivot_seg = df.iloc[-(PIVOT_WINDOW + 1):-1].copy()
    if len(pivot_seg) < PIVOT_WINDOW:
        return None
    pivot = float(pivot_seg['High'].max())
    if pivot <= 0:
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    if distance_to_pivot_pct < NEAR_PIVOT_MIN_PCT or distance_to_pivot_pct > NEAR_PIVOT_MAX_PCT:
        return None

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    volume_dry = avg_vol_10 < avg_vol_50 * VOLUME_DRY_THRESHOLD
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * BREAKOUT_VOL_MULTIPLIER if avg_vol_20 > 0 else False
    near_pivot = NEAR_PIVOT_MIN_PCT <= distance_to_pivot_pct <= NEAR_PIVOT_MAX_PCT

    # ---- 强化成交量条件：必须量缩或突破 ----
    if not (breakout_today or volume_dry):
        return None

    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        if vol_ratio < 1.5:
            return None

    breakout_date = None
    if breakout_today:
        breakout_idx = len(df) - 1
        while breakout_idx > 0 and float(df.iloc[breakout_idx - 1]['Close']) > pivot:
            breakout_idx -= 1
        breakout_date = pd.Timestamp(df.iloc[breakout_idx]['Date'])

    contraction_pcts = [round(x['drawdown'] * 100.0, 1) for x in best]
    if contraction_pcts[-1] > contraction_pcts[0]:
        return None

    last_low = best[-1]
    last_low_global = len(df) - len(recent) + last_low['low_idx']
    if last_low_global < 20:
        return None
    last_low_avg_dv = trailing_avg_dollar_volume(df, last_low_global, days=20)
    if last_low_avg_dv is None or last_low_avg_dv < 20_000_000:
        return None

    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            return None

    score = VCP_BASE_SCORE
    score += VCP_PER_CONTRACTION * len(best)
    score += max(0.0, 20.0 - abs(distance_to_pivot_pct) * VCP_DISTANCE_WEIGHT)
    score += max(0.0, 10.0 - tight_range_pct * VCP_TIGHT_RANGE_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * VCP_TREND_STRENGTH_WEIGHT)
    score += sma50_bonus
    if volume_dry:
        score += VCP_VOLUME_DRY_BONUS
    if breakout_today and breakout_vol:
        score += VCP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += VCP_BREAKOUT_TODAY_BONUS
    if contraction_pcts[-1] <= contraction_pcts[0] * 0.60:
        score += VCP_STRONG_CONTRACTION_BONUS

    return {
        'symbol': symbol,
        'stage': stage,
        'pattern': 'VCP',
        'feature_label': f"{len(contraction_pcts)}次收縮",
        'contractions': contraction_pcts,
        'contraction_count': len(contraction_pcts),
        'pivot': round(pivot, 2),
        'price': round(latest_close, 2),
        'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
        'tight_range_pct_10d': round(tight_range_pct, 2),
        'volume_feature': '量縮乾淨' if volume_dry else ('突破放量' if breakout_today and breakout_vol else '一般'),
        'last_pullback_date': pd.Timestamp(last_low['date']).strftime('%Y-%m-%d'),
        'breakout_date': breakout_date.strftime('%Y-%m-%d') if breakout_date is not None else '',
        'avg_20d_dollar_volume_m': round(avg_dollar_vol_20 / 1_000_000, 1),
        'score': round(score, 1),
        '_sort_score': score,
        '_sort_breakout_date': breakout_date.isoformat() if breakout_date is not None else '',
        '_sort_pullback_date': pd.Timestamp(last_low['date']).isoformat(),
    }


# 以下 detect_cup_handle, detect_best_pattern, pattern_code, sort_key, render_stage_table, render_markdown, main 等函数
# 与之前版本完全相同（您已提供，这里省略以节省篇幅，实际交付时需包含全部）。
# 请确保完整复制之前版本中的这些函数，或直接使用您已有代码。
