"""scanners/vcp.py — VCP + 杯柄 偵測器（us-all-scanner 統一掃描器）。

忠實移植自 `VCP-Scanner-main/us_vcp_scan.py`：
  - detect_vcp（原行 206–486）
  - detect_cup_handle（原行 488–759）
  - detect_best_pattern（原行 761–786）
  - calculate_atr / rolling_sma / pct / load_config / get_env_float / get_env_int（原行 28–58, 194–204）
  - local_extrema、trailing_avg_dollar_volume（原 `us_pattern_scan.py` 行 247–263 / 319–329，
    本模組自帶副本，因為 core/hermes_core.py 沒有同名同簽名函數）

依 CONTRACT.md §3/§4：
  - 判定與打分的全部常數逐行照抄，只改：import 來源、設定檔路徑、新增日期維度欄位與 marks。
  - Hit 結構：direction 一律 "做多"；trigger_date = breakout_date or last_pullback_date；
    levels 帶 pivot / distance_to_pivot_pct；marks 見 §4；detail 保留原 19 欄 + 擴充欄。
  - quality_filter（min_score_by_stage）由本模組內部套用（原 main() 行 1024–1030），
    get_list_filters() 回 {}。

新增（原代碼沒有輸出、CONTRACT §4 / ANALYSIS §C 要求補的日期維度）：
  detail.contractions_dated / first_high_date / pivot_date / tight_range_start_date ...
  detail.left_rim_date / right_rim_date / cup_low_date / handle_start_date / handle_end_date /
  handle_low_date / handle_low_price / handle_high_price / cup_high_price / pivot_date
（這些日期在原代碼內部的 idx 都已存在，只是沒輸出。）
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from core import hermes_core as hc      # 共用流動性分帶（CONTRACT §2）

# ---------------------------------------------------------------- CONTRACT §3 模組契約
SCANNER = "vcp"
DEFAULT_PERIOD = "10mo"          # 原 data_fetch.stage2_period / main() 行 1011 硬編碼 '10mo'
MIN_BARS = 180                   # VCP 最少根數；杯柄另自帶 len(df) >= 200 檢查
DIRECTION = "做多"               # VCP/杯柄全設做多（CONTRACT §3）

Hit = dict                       # CONTRACT §3 的 Hit 就是 dict

# ============================================================
# 參數配置加載（原 us_vcp_scan.py 行 39–49）
# 差異：CONFIG_PATH 由「相對本檔」改成「相對 repo root」，可用環境變數覆蓋。
# ============================================================
REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(os.environ.get("HERMES_VCP_CONFIG_PATH",
                                  str(REPO_ROOT / "config" / "vcp_params.yaml")))


def load_config(config_path=None) -> dict:
    path = Path(config_path) if config_path else CONFIG_PATH
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Failed to load config: {e}, using defaults")
        return {}


CONFIG = load_config()


# ============================================================
# 動態參數（環境變量優先）—— 原行 54–188，逐行照抄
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

MIN_DRAWDOWN = get_env_float("HERMES_VCP_MIN_DRAWDOWN", _vcp.get("min_drawdown", 0.03))
MAX_DRAWDOWN = get_env_float("HERMES_VCP_MAX_DRAWDOWN", _vcp.get("max_drawdown", 0.35))
DRAWDOWN_DECREASE_FACTOR = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_FACTOR", _vcp.get("drawdown_decrease_factor", 0.80))
DRAWDOWN_DECREASE_OFFSET = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_OFFSET", _vcp.get("drawdown_decrease_offset", 0.005))
LOW_PRICE_TOLERANCE = get_env_float("HERMES_VCP_LOW_PRICE_TOLERANCE", _vcp.get("low_price_tolerance", 0.95))
MIN_BARS_BETWEEN_LOWS = get_env_int("HERMES_VCP_MIN_BARS_BETWEEN_LOWS", _vcp.get("min_bars_between_lows", 5))
MIN_PULLBACKS = get_env_int("HERMES_VCP_MIN_PULLBACKS", _vcp.get("min_pullbacks", 3))
MAX_PULLBACKS = get_env_int("HERMES_VCP_MAX_PULLBACKS", _vcp.get("max_pullbacks", 4))
LAST_LOW_RECENCY = get_env_int("HERMES_VCP_LAST_LOW_RECENCY", _vcp.get("last_low_recency", 15))
TIGHT_RANGE_MAX_PCT = get_env_float("HERMES_VCP_TIGHT_RANGE_MAX_PCT", _vcp.get("tight_range_max_pct", 7.0))

# ---- 收縮段結構規則（port 新增；原倉無此過濾，詳見 config/vcp_params.yaml 註解）----
# 規則 1 disjoint：第 n 段收縮的起點（swing high 根）必須在第 n-1 段終點（swing low 根）之後，
#                  即 high_idx_n > low_idx_(n-1)；兩段时间上不重疊、依時間先後排列。
# 規則 2 decreasing（帶幅度）：d_n <= min(d_(n-1) * CONTRACTION_DECREASE_FACTOR,
#                  d_(n-1) - CONTRACTION_MIN_DECREASE_PP/100)，d 為回撤深度（小數）。
#                  关掉開關則退回原倉的「d_n < d_(n-1) 即可」。
REQUIRE_DISJOINT_CONTRACTIONS = str(_vcp.get("require_disjoint_contractions", True)).lower() not in ("false", "0", "no")
REQUIRE_DECREASING_CONTRACTIONS = str(_vcp.get("require_decreasing_contractions", True)).lower() not in ("false", "0", "no")
CONTRACTION_DECREASE_FACTOR = get_env_float("HERMES_VCP_CONTRACTION_DECREASE_FACTOR", _vcp.get("contraction_decrease_factor", 0.98))
CONTRACTION_MIN_DECREASE_PP = get_env_float("HERMES_VCP_CONTRACTION_MIN_DECREASE_PP", _vcp.get("contraction_min_decrease_pp", 0.2))

# 預設規則（production 走這條）
CONTRACTION_RULES = {
    "disjoint": REQUIRE_DISJOINT_CONTRACTIONS,
    "decreasing_margin": REQUIRE_DECREASING_CONTRACTIONS,
    "decrease_factor": CONTRACTION_DECREASE_FACTOR,
    "min_decrease_pp": CONTRACTION_MIN_DECREASE_PP,
}
# 原倉規則（只供測試做逐欄 fidelity 比對用：低點容忍照舊、深度只要小一點點就算）
RULES_LEGACY = {
    "disjoint": False,
    "decreasing_margin": False,
    "decrease_factor": 1.0,
    "min_decrease_pp": 0.0,
}

# 最後低點最小成交額（可配置，預設 1000 萬）
LAST_LOW_MIN_DOLLAR_VOLUME = get_env_float("HERMES_VCP_LAST_LOW_MIN_DOLLAR_VOLUME", _vcp.get("last_low_min_dollar_volume", 10_000_000))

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
HANDLE_MAX_FIB_RETRACEMENT = get_env_float("HERMES_VCP_HANDLE_MAX_FIB_RETRACEMENT", _cup.get("handle_max_fib_retracement", 0.618))

STAGE1_PERIOD = os.environ.get('HERMES_VCP_STAGE1_PERIOD', _data_fetch.get("stage1_period", "20d"))
STAGE2_PERIOD = os.environ.get('HERMES_VCP_STAGE2_PERIOD', _data_fetch.get("stage2_period", "10mo"))
STAGE1_BATCH = get_env_int("HERMES_VCP_STAGE1_BATCH", _data_fetch.get("stage1_batch", 90))
STAGE2_BATCH = get_env_int("HERMES_VCP_STAGE2_BATCH", _data_fetch.get("stage2_batch", 100))
DOWNLOAD_TIMEOUT = get_env_int("HERMES_VCP_DOWNLOAD_TIMEOUT", _data_fetch.get("download_timeout", 30))
MAX_RETRIES = get_env_int("HERMES_VCP_MAX_RETRIES", _data_fetch.get("max_retries", 3))
RETRY_DELAY = get_env_float("HERMES_VCP_RETRY_DELAY", _data_fetch.get("retry_delay", 5.0))
NASDAQ_CACHE_HOURS = get_env_int("HERMES_VCP_NASDAQ_CACHE_HOURS", _data_fetch.get("nasdaq_cache_hours", 24))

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
# 核心函数（原行 28–34, 194–204；以及原 us_pattern_scan.py 的 local_extrema /
# trailing_avg_dollar_volume / append_log 副本）
# ============================================================

def pct(a, b):
    if b == 0:
        return 0.0
    return (a / b - 1.0) * 100.0


def rolling_sma(series: pd.Series, n: int) -> pd.Series:
    return series.rolling(n).mean()


def local_extrema(df: pd.DataFrame, kind: str, lookback=90, window=SWING_WINDOW, max_results=None):
    """原 us_pattern_scan.py 行 247–263，逐行照抄。"""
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
    if max_results is not None and len(idxs) > max_results:
        return sdf, idxs[-max_results:]
    return sdf, idxs


def trailing_avg_dollar_volume(df, idx, days=20):
    """原 us_pattern_scan.py 行 319–329（idx 版），逐行照抄。
    注意：core.hermes_core.trailing_avg_dollar_volume(df, days) 簽名不同（無 idx），不可代換。"""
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


def append_log(stderr_path: str, message: str):
    """原 us_pattern_scan.py 行 128–131。"""
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(stderr_path, 'a', encoding='utf-8') as f:
        f.write(f"[{ts}] {message}\n")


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


# ---------------------------------------------------------------- 日期維度（本 port 新增）
# 原代碼把日期放在 df['Date'] 欄（yfinance 抓數後 reset_index 的形狀）。
# us-all-scanner 的 df 索引是交易日 DatetimeIndex（CONTRACT §3），此時先補出一個
# 'Date' 欄，讓原代碼所有 ['Date'] 取值照舊成立，且完全不影响數值計算。
def _attach_date_col(df: pd.DataFrame) -> pd.DataFrame:
    if 'Date' in df.columns:
        return df
    if isinstance(df.index, pd.DatetimeIndex):
        idx = df.index
        try:
            if getattr(idx, 'tz', None) is not None:
                idx = idx.tz_localize(None)
        except Exception:
            pass
        out = df.copy()
        out['Date'] = idx
        return out
    return df


def _dstr(value) -> str | None:
    """任何 pandas Timestamp/datetime → 'YYYY-MM-DD'；取不到回 None。"""
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        ts = pd.Timestamp(value)
        if pd.isna(ts):
            return None
        return ts.strftime('%Y-%m-%d')
    except Exception:
        return None


def _date_at(frame: pd.DataFrame, pos: int) -> str | None:
    """以「位置」取日期（frame 已 reset_index(drop=True) 或帶 DatetimeIndex）。"""
    try:
        row = frame.iloc[pos]
    except Exception:
        return None
    if 'Date' in frame.columns:
        return _dstr(row['Date'])
    return _dstr(frame.index[pos])


def _argmax_pos(series: pd.Series) -> int:
    return int(series.astype(float).idxmax())


def _group_pullbacks_by_swing_high(cands: list) -> list:
    """規則 1（disjoint）的收縮段切分。

    原倉把「每個局部低點」配對「它之前最近的局部高點」，所以同一個 swing high 後面的多個
    局部低點會各自成一段——兩段同一起點、後段把前段整段包住（實測 234 條命中裡 38 條有重疊框）。
    但兩段之間沒有 swing high，代表中間沒有反彈，本質上是同一段回檔。

    本函數把候選按 swing high 分組，一組只留「該段最深的那個低點」（同 high → 最低 low =
    最大回撤；平低點取較後者），其餘丟掉。分組後的段天然依時間先後排列、且
    high_idx_(n) > low_idx_(n-1)（段與段之間必定隔了一次 swing high），時間上不重疊。
    """
    grouped: dict[int, dict] = {}
    for p in cands:
        g = grouped.get(p['high_idx'])
        if g is None or (p['low_price'], p['low_idx']) < (g['low_price'], g['low_idx']):
            grouped[p['high_idx']] = p
    return sorted(grouped.values(), key=lambda p: p['low_idx'])


def _contraction_pair_ok(prev: dict, cur: dict, rules: dict, symbol: str = '', stderr_path: str = None):
    """相鄰兩段收縮能不能排成同一組 VCP。回傳 (ok, reason)。

    rules['disjoint']            規則 1：cur 的起點必須在 prev 的終點之後（時間不重疊）。
                                 （候補已先用 _group_pullbacks_by_swing_high 切過，此處是保險 assertions。）
    rules['decreasing_margin']   規則 2：深度要「遞減到位」；False 時退回原倉的 d_n < d_(n-1)。
    低點容忍與低點間隔兩條規則照原倉不動。
    """
    # ---- 規則 1：收縮段時間上不重疊（先擋結構性錯誤，再比深度）----
    if rules.get('disjoint') and cur['high_idx'] <= prev['low_idx']:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail overlap (prev_low_idx={prev['low_idx']}, cur_high_idx={cur['high_idx']}, prev_high_idx={prev['high_idx']})")
        return False, 'overlap'

    # ---- 規則 2：深度遞減 ----
    if rules.get('decreasing_margin'):
        factor = float(rules.get('decrease_factor', 1.0))
        min_pp = float(rules.get('min_decrease_pp', 0.0)) / 100.0
        limit = min(prev['drawdown'] * factor, prev['drawdown'] - min_pp)
        if cur['drawdown'] > limit + 1e-12:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail dd_not_shrink (prev_dd={prev['drawdown']:.2%}, cur_dd={cur['drawdown']:.2%}, limit={limit:.2%}, factor={factor}, min_pp={min_pp:.4f})")
            return False, 'dd_not_shrink'
    else:
        # 放寬：只要後波回撤 < 前波即可（factor=1.0, offset=0）
        if cur['drawdown'] >= prev['drawdown']:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail dd_not_decrease (prev_dd={prev['drawdown']:.2%}, cur_dd={cur['drawdown']:.2%})")
            return False, 'dd_not_decrease'

    # 低點容忍：low_price_tolerance=1.0 允許低點平齊或略微下探（原倉規則，未改）
    if cur['low_price'] < prev['low_price'] * LOW_PRICE_TOLERANCE:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail low_not_higher (prev_low={prev['low_price']:.2f}, cur_low={cur['low_price']:.2f}, tolerance={LOW_PRICE_TOLERANCE})")
        return False, 'low_not_higher'

    if cur['low_idx'] - prev['low_idx'] < MIN_BARS_BETWEEN_LOWS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail bars_between_lows (prev_idx={prev['low_idx']}, cur_idx={cur['low_idx']}, min={MIN_BARS_BETWEEN_LOWS})")
        return False, 'bars_between_lows'

    return True, ''


def _search_best_contraction_sequence(pullbacks: list, recent_len: int, rules: dict,
                                      symbol: str = '', stderr_path: str = None):
    """在原倉的序列搜尋（MIN_PULLBACKS..MAX_PULLBACKS 的連續窗口 + 同 tie-break）裡，
    用 `rules` 決定相鄰兩段是否可排；回傳選中的序列或 None。"""
    best = None
    max_len = min(MAX_PULLBACKS, len(pullbacks))
    for seq_len in range(MIN_PULLBACKS, max_len + 1):
        for start in range(0, len(pullbacks) - seq_len + 1):
            seq = pullbacks[start:start + seq_len]
            ok = True
            reject = ''
            for i in range(1, len(seq)):
                ok, reject = _contraction_pair_ok(seq[i - 1], seq[i], rules, symbol, stderr_path)
                if not ok:
                    break
            if not ok:
                continue
            last_low_idx = seq[-1]['low_idx']
            if last_low_idx < recent_len - LAST_LOW_RECENCY:
                if stderr_path:
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low too old (idx={last_low_idx}, recency_limit={LAST_LOW_RECENCY}, recent_len={recent_len})")
                continue
            if best is None or (len(seq), seq[-1]['low_idx'], -seq[-1]['drawdown']) > (len(best), best[-1]['low_idx'], -best[-1]['drawdown']):
                best = seq
    return best


def detect_vcp(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 206–486。判定/打分逐行照抄；新增日期擴充欄（標「port 新增」）
    與收縮段結構規則（規則 1 disjoint / 規則 2 帶幅度的深度遞減，見 config/vcp_params.yaml）。

    rules=None → 用 CONTRACTION_RULES（config + HERMES_VCP_* 覆蓋，預設兩條都開）。
    rules=RULES_LEGACY → 完全走原倉的相鄰段規則（tests/verify_vcp.py 逐欄比對用）。
    """
    rules = dict(CONTRACTION_RULES) if rules is None else rules
    df = _attach_date_col(df)
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 180:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: insufficient data ({len(df)} < 180)")
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: SMA NaN (sma50={df.iloc[-1]['sma50']}, sma150={df.iloc[-1]['sma150']}, sma150_prev20={df.iloc[-21]['sma150']})")
        return None

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: year_high <= 0")
        return None

    # 趨勢結構：不再硬性要求，改為加分項
    trend_structure_ok = (latest_close > sma150 and sma150 > sma150_prev20)
    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    # 價格相對 52 週高點：min_price_to_year_high_pct=0 時不限制
    min_price_to_year_high = MIN_PRICE_TO_YEAR_HIGH_PCT
    if DYNAMIC_ADJUSTMENT_ENABLED and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, MIN_PRICE_TO_YEAR_HIGH_PCT - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, MIN_PRICE_TO_YEAR_HIGH_PCT + 0.05)

    min_price_threshold = year_high * min_price_to_year_high
    if min_price_to_year_high > 0 and latest_close < min_price_threshold:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: price below {min_price_to_year_high:.0%} of year_high (close={latest_close:.2f}, year_high={year_high:.2f}, threshold={min_price_threshold:.2f})")
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: avg dollar vol < 20M ({avg_dollar_vol_20:,.0f})")
        return None

    recent = df.tail(CONTRACTION_LOOKBACK).reset_index(drop=True)
    _, highs = local_extrema(recent, 'high', lookback=len(recent), window=3, max_results=None)
    _, lows = local_extrema(recent, 'low', lookback=len(recent), window=3, max_results=None)
    if len(highs) < 2 or len(lows) < 2:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: insufficient extrema (highs={len(highs)}, lows={len(lows)})")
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
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: pullback dd={dd:.2%} out of range [{MIN_DRAWDOWN:.0%},{MAX_DRAWDOWN:.0%}] (high_idx={hi}, low_idx={li})")
            continue
        span = recent.iloc[hi:li + 1]
        pullbacks.append({
            'high_idx': hi,
            'low_idx': li,
            'high_price': h_price,
            'low_price': l_price,
            'drawdown': dd,
            'date': recent.iloc[li]['Date'],
            # port 新增：該段區間內實際的高低極值（僅供画框/核對，深度仍用 swing high→low）
            'seg_high': float(span['High'].astype(float).max()),
            'seg_low': float(span['Low'].astype(float).min()),
            'seg_bars': int(li - hi + 1),
        })

    if rules.get('disjoint'):
        pullbacks = _group_pullbacks_by_swing_high(pullbacks)

    if len(pullbacks) < MIN_PULLBACKS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pullbacks={len(pullbacks)} < MIN_PULLBACKS={MIN_PULLBACKS}")
        return None

    best = _search_best_contraction_sequence(pullbacks, len(recent), rules, symbol, stderr_path)

    if not best:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: no valid contraction sequence found")
        return None

    # 高点收敛检查 - 改為加分項
    high_prices = [float(recent.iloc[p['high_idx']]['High']) for p in best]
    highs_converging = True
    for i in range(1, len(high_prices)):
        if high_prices[i] >= high_prices[i-1]:
            highs_converging = False
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: highs not converging (high_prices={high_prices}) - no bonus")
            break

    # 波动率收缩检查 - 改為加分項
    atr_80 = calculate_atr(df, 80).iloc[-1]
    atr_20 = calculate_atr(df, 20).iloc[-1]
    atr_contracted = False
    if not pd.isna(atr_80) and not pd.isna(atr_20) and atr_20 <= atr_80 * 0.85:
        atr_contracted = True
    else:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: ATR not contracted (atr_20={atr_20:.4f}, atr_80={atr_80:.4f}, ratio={atr_20/atr_80:.2f}) - no bonus")

    latest_seg = df.tail(LAST_TIGHT_WINDOW)
    tight_range_pct = (float(latest_seg['High'].max()) - float(latest_seg['Low'].min())) / latest_close * 100.0
    if tight_range_pct > TIGHT_RANGE_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: tight_range_pct={tight_range_pct:.2f}% > max={TIGHT_RANGE_MAX_PCT}%")
        return None

    pivot_seg = df.iloc[-(PIVOT_WINDOW + 1):-1].copy()
    if len(pivot_seg) < PIVOT_WINDOW:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pivot_seg too short ({len(pivot_seg)} < {PIVOT_WINDOW})")
        return None
    pivot = float(pivot_seg['High'].max())
    if pivot <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pivot <= 0")
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    if distance_to_pivot_pct < NEAR_PIVOT_MIN_PCT or distance_to_pivot_pct > NEAR_PIVOT_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: distance_to_pivot={distance_to_pivot_pct:.2f}% out of range [{NEAR_PIVOT_MIN_PCT},{NEAR_PIVOT_MAX_PCT}] (pivot={pivot:.2f})")
        return None

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    volume_dry = avg_vol_10 < avg_vol_50 * VOLUME_DRY_THRESHOLD
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * BREAKOUT_VOL_MULTIPLIER if avg_vol_20 > 0 else False
    near_pivot = NEAR_PIVOT_MIN_PCT <= distance_to_pivot_pct <= NEAR_PIVOT_MAX_PCT

    # 量價位置組合：改為加分項，不再硬性要求
    volume_position_ok = breakout_today or volume_dry or near_pivot
    if not volume_position_ok and stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: volume/position combo fail (breakout_today={breakout_today}, volume_dry={volume_dry}, near_pivot={near_pivot}, vol10={avg_vol_10:.0f}, vol50={avg_vol_50:.0f}) - no bonus")

    # 突破日成交量：不再硬性要求 1.5 倍
    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        # 不再因 vol_ratio < 1.5 而拒絕

    breakout_date = None
    if breakout_today:
        breakout_idx = len(df) - 1
        while breakout_idx > 0 and float(df.iloc[breakout_idx - 1]['Close']) > pivot:
            breakout_idx -= 1
        breakout_date = pd.Timestamp(df.iloc[breakout_idx]['Date'])

    contraction_pcts = [round(x['drawdown'] * 100.0, 1) for x in best]
    if contraction_pcts[-1] > contraction_pcts[0]:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last contraction > first ({contraction_pcts})")
        return None

    last_low = best[-1]
    last_low_global = len(df) - len(recent) + last_low['low_idx']
    if last_low_global < 20:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low_global < 20 ({last_low_global})")
        return None
    last_low_avg_dv = trailing_avg_dollar_volume(df, last_low_global, days=20)
    # 最後低點流動性：改為可配置閾值，預設降為 1000 萬
    last_low_min_dv = LAST_LOW_MIN_DOLLAR_VOLUME
    if last_low_avg_dv is None or last_low_avg_dv < last_low_min_dv:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low avg dollar vol < {last_low_min_dv/1e6:.0f}M ({last_low_avg_dv}) - no bonus")
        # 不再硬性拒絕，改為記錄

    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: days_since_breakout={days_since_breakout} > 5")
            return None

    score = VCP_BASE_SCORE
    score += VCP_PER_CONTRACTION * len(best)
    score += max(0.0, 20.0 - abs(distance_to_pivot_pct) * VCP_DISTANCE_WEIGHT)
    score += max(0.0, 10.0 - tight_range_pct * VCP_TIGHT_RANGE_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * VCP_TREND_STRENGTH_WEIGHT)
    score += sma50_bonus
    # 新增加分項（配合 config.yaml）
    if trend_structure_ok:
        score += 10.0  # trend_structure_bonus
    if atr_contracted:
        score += 8.0   # atr_contraction_bonus
    if highs_converging:
        score += 8.0   # highs_convergence_bonus
    if volume_dry:
        score += VCP_VOLUME_DRY_BONUS
    if volume_position_ok:
        score += VCP_VOLUME_DRY_BONUS  # 量價位置組合加分
    if breakout_today and breakout_vol:
        score += VCP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += VCP_BREAKOUT_TODAY_BONUS
    if contraction_pcts[-1] <= contraction_pcts[0] * 0.60:
        score += VCP_STRONG_CONTRACTION_BONUS

    if stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: PASS stage={stage} score={score:.1f} contractions={len(best)} pivot={pivot:.2f} dist={distance_to_pivot_pct:.2f}% tight={tight_range_pct:.2f}% vol_dry={volume_dry}")

    # ---- port 新增：日期維度（内部 idx 全在原代碼裡，只是沒輸出）----
    #      seg_high/seg_low/seg_bars 是本 port 再補的「該段自己的極值」，画框與核對用。
    contractions_dated = [{
        'start_date': _date_at(recent, p['high_idx']),
        'end_date': _date_at(recent, p['low_idx']),
        'high_price': round(float(p['high_price']), 4),
        'low_price': round(float(p['low_price']), 4),
        'depth_pct': round(float(p['drawdown']) * 100.0, 2),
        'seg_high': round(float(p['seg_high']), 4),
        'seg_low': round(float(p['seg_low']), 4),
        'seg_bars': int(p['seg_bars']),
    } for p in best]
    pivot_pos = _argmax_pos(pivot_seg['High'])          # pivot_seg 保留 df 的位置索引
    pivot_date = _date_at(df, pivot_pos)
    tight_low = float(latest_seg['Low'].min())
    tight_high = float(latest_seg['High'].max())
    tight_start_date = _dstr(latest_seg['Date'].iloc[0]) if 'Date' in latest_seg.columns else _date_at(df, len(df) - len(latest_seg))
    tight_end_date = _dstr(latest_seg['Date'].iloc[-1]) if 'Date' in latest_seg.columns else _date_at(df, len(df) - 1)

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
        # ---- 擴充欄（CONTRACT §4 / ANALYSIS §C 要求補的日期維度）----
        'contractions_dated': contractions_dated,
        'first_high_date': contractions_dated[0]['start_date'] if contractions_dated else None,
        'pivot_date': pivot_date,
        'pivot_price_raw': pivot,
        'tight_range_start_date': tight_start_date,
        'tight_range_end_date': tight_end_date,
        'tight_range_low': round(tight_low, 4),
        'tight_range_high': round(tight_high, 4),
        'as_of_date': _date_at(df, len(df) - 1),
        'last_contraction_low': contractions_dated[-1]['low_price'] if contractions_dated else None,
        # ---- 本 port 新增：這筆命中套用的收縮段結構規則（核對/除錯用）----
        'structure_rules': {
            'require_disjoint_contractions': bool(rules.get('disjoint')),
            'require_decreasing_contractions': bool(rules.get('decreasing_margin')),
            'contraction_decrease_factor': float(rules.get('decrease_factor', 1.0)),
            'contraction_min_decrease_pp': float(rules.get('min_decrease_pp', 0.0)),
        },
    }


def detect_cup_handle(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 488–759。判定/打分逐行照抄；新增日期擴充欄（標「port 新增」）。
    rules 只供 detect_vcp 的收縮段結構規則使用，杯柄無收縮段概念，此處收下不用。"""
    df = _attach_date_col(df)
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 200:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: insufficient data ({len(df)} < 200)")
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: SMA NaN (sma50={df.iloc[-1]['sma50']}, sma150={df.iloc[-1]['sma150']}, sma150_prev20={df.iloc[-21]['sma150']})")
        return None

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: year_high <= 0")
        return None

    # 趨勢結構：不再硬性要求，改為加分項
    trend_structure_ok = (latest_close > sma150 and sma150 > sma150_prev20)
    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    # 價格相對 52 週高點：min_price_to_year_high_pct=0 時不限制
    min_price_to_year_high = MIN_PRICE_TO_YEAR_HIGH_PCT
    if DYNAMIC_ADJUSTMENT_ENABLED and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, MIN_PRICE_TO_YEAR_HIGH_PCT - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, MIN_PRICE_TO_YEAR_HIGH_PCT + 0.05)

    min_price_threshold = year_high * min_price_to_year_high
    if min_price_to_year_high > 0 and latest_close < min_price_threshold:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: price below {min_price_to_year_high:.0%} of year_high (close={latest_close:.2f}, year_high={year_high:.2f}, threshold={min_price_threshold:.2f})")
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: avg dollar vol < 20M ({avg_dollar_vol_20:,.0f})")
        return None

    recent = df.tail(CUP_LOOKBACK).reset_index(drop=True)
    if len(recent) < CUP_MIN_BARS + HANDLE_MIN_BARS + 20:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: recent too short ({len(recent)} < {CUP_MIN_BARS + HANDLE_MIN_BARS + 20})")
        return None

    right_search_end = len(recent) - HANDLE_MIN_BARS
    if right_search_end <= 60:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: right_search_end <= 60 ({right_search_end})")
        return None
    left_peak_idx = int(recent.iloc[: right_search_end - 20]['High'].astype(float).idxmax())
    left_peak = float(recent.iloc[left_peak_idx]['High'])
    right_search_start = max(left_peak_idx + 25, len(recent) // 2)
    if right_search_start >= right_search_end:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: right_search_start >= right_search_end ({right_search_start} >= {right_search_end})")
        return None
    right_peak_idx = int(recent.iloc[right_search_start:right_search_end]['High'].astype(float).idxmax())
    right_peak = float(recent.iloc[right_peak_idx]['High'])

    if right_peak < left_peak * RIM_ALIGNMENT_MIN or right_peak > left_peak * RIM_ALIGNMENT_MAX:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: rim alignment fail (left_peak={left_peak:.2f}, right_peak={right_peak:.2f}, min={RIM_ALIGNMENT_MIN}, max={RIM_ALIGNMENT_MAX})")
        return None
    if right_peak_idx - left_peak_idx < CUP_MIN_BARS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup_min_bars fail (right_peak_idx={right_peak_idx}, left_peak_idx={left_peak_idx}, min={CUP_MIN_BARS})")
        return None

    cup_low_idx = int(recent.iloc[left_peak_idx:right_peak_idx + 1]['Low'].astype(float).idxmin())
    cup_low = float(recent.iloc[cup_low_idx]['Low'])
    cup_peak = max(left_peak, right_peak)
    if cup_peak <= 0 or cup_low >= cup_peak:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: invalid cup (cup_peak={cup_peak:.2f}, cup_low={cup_low:.2f})")
        return None
    cup_depth = (cup_peak - cup_low) / cup_peak
    if not (CUP_DEPTH_MIN <= cup_depth <= CUP_DEPTH_MAX):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup_depth={cup_depth:.2%} out of range [{CUP_DEPTH_MIN:.0%},{CUP_DEPTH_MAX:.0%}]")
        return None
    if cup_low_idx - left_peak_idx < 12 or right_peak_idx - cup_low_idx < 12:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup shape fail (left_to_low={cup_low_idx - left_peak_idx}, low_to_right={right_peak_idx - cup_low_idx})")
        return None

    bottom_left = max(left_peak_idx, cup_low_idx - 3)
    bottom_right = min(right_peak_idx, cup_low_idx + 3)
    bottom_zone = recent.iloc[bottom_left:bottom_right + 1]
    if len(bottom_zone) < 3 or int((bottom_zone['Low'].astype(float) <= cup_low * 1.05).sum()) < 3:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: bottom zone fail (len={len(bottom_zone)}, touches={(bottom_zone['Low'].astype(float) <= cup_low * 1.05).sum()})")
        return None

    handle = recent.iloc[right_peak_idx + 1:right_peak_idx + 1 + HANDLE_MAX_BARS].copy()
    if len(handle) < HANDLE_MIN_BARS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle too short ({len(handle)} < {HANDLE_MIN_BARS})")
        return None
    handle_low_idx = int(handle['Low'].astype(float).idxmin())
    handle_low = float(handle.loc[handle_low_idx, 'Low'])
    handle_depth = (right_peak - handle_low) / right_peak if right_peak > 0 else 0.0

    # 严格柄检查
    if not (HANDLE_DEPTH_MIN <= handle_depth <= HANDLE_DEPTH_MAX):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_depth={handle_depth:.2%} out of range [{HANDLE_DEPTH_MIN:.0%},{HANDLE_DEPTH_MAX:.0%}]")
        return None

    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_high = float(handle['High'].astype(float).max())
    if handle_high > cup_mid + (cup_peak - cup_low) * HANDLE_MAX_HEIGHT_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_height fail (handle_high={handle_high:.2f}, cup_mid={cup_mid:.2f}, max_pct={HANDLE_MAX_HEIGHT_PCT})")
        return None

    # 計算 0.618 斐波那契回撤位：cup_low + 0.618 * (cup_peak - cup_low)
    fib_618 = cup_low + HANDLE_MAX_FIB_RETRACEMENT * (cup_peak - cup_low)
    if handle_low < fib_618:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle below 0.618 fib (handle_low={handle_low:.2f}, fib_618={fib_618:.2f}, cup_low={cup_low:.2f}, cup_peak={cup_peak:.2f})")
        return None

    handle_range_pct = (handle_high - handle_low) / handle_low * 100
    if handle_range_pct > TIGHT_RANGE_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_range_pct={handle_range_pct:.2f}% > max={TIGHT_RANGE_MAX_PCT}%")
        return None

    # 柄區域成交量：改為加分項，不再硬性要求 ≤ 50日均量 75%
    handle_vol = float(handle['Volume'].mean())
    avg_vol_50 = float(vol.tail(50).mean())
    handle_vol_dry = handle_vol <= avg_vol_50 * 0.75
    if not handle_vol_dry and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_vol not dry (handle_vol={handle_vol:.0f}, avg_vol_50={avg_vol_50:.0f}, ratio={handle_vol/avg_vol_50:.2f}) - no bonus")

    handle_days = int(handle_low_idx - right_peak_idx)
    if not (HANDLE_MIN_BARS <= handle_days <= HANDLE_MAX_BARS):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_days={handle_days} out of range [{HANDLE_MIN_BARS},{HANDLE_MAX_BARS}]")
        return None

    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_below_mid = handle_low < cup_mid

    pivot = float(max(right_peak, handle['High'].astype(float).max()))
    if pivot <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: pivot <= 0")
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    if distance_to_pivot_pct < NEAR_PIVOT_MIN_PCT or distance_to_pivot_pct > NEAR_PIVOT_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: distance_to_pivot={distance_to_pivot_pct:.2f}% out of range [{NEAR_PIVOT_MIN_PCT},{NEAR_PIVOT_MAX_PCT}] (pivot={pivot:.2f})")
        return None

    # 高點收斂檢查 - 改為加分項
    high_prices = [left_peak, right_peak]
    highs_converging = (right_peak < left_peak)
    if not highs_converging and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: highs not converging (left={left_peak:.2f}, right={right_peak:.2f}) - no bonus")

    # 波動率收縮檢查 - 改為加分項
    atr_80 = calculate_atr(df, 80).iloc[-1]
    atr_20 = calculate_atr(df, 20).iloc[-1]
    atr_contracted = False
    if not pd.isna(atr_80) and not pd.isna(atr_20) and atr_20 <= atr_80 * 0.85:
        atr_contracted = True
    elif stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: ATR not contracted (atr_20={atr_20:.4f}, atr_80={atr_80:.4f}, ratio={atr_20/atr_80:.2f}) - no bonus")

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    volume_dry = avg_vol_10 < avg_vol_50 * VOLUME_DRY_THRESHOLD
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * BREAKOUT_VOL_MULTIPLIER if avg_vol_20 > 0 else False
    near_pivot = NEAR_PIVOT_MIN_PCT <= distance_to_pivot_pct <= NEAR_PIVOT_MAX_PCT

    # 量價位置組合：改為加分項，不再硬性要求
    volume_position_ok = breakout_today or volume_dry or near_pivot
    if not volume_position_ok and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: volume/position combo fail (breakout_today={breakout_today}, volume_dry={volume_dry}, near_pivot={near_pivot}, vol10={avg_vol_10:.0f}, vol50={avg_vol_50:.0f}) - no bonus")

    # 突破日成交量：不再硬性要求 1.5 倍
    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        # 不再因 vol_ratio < 1.5 而拒絕

    breakout_date = None
    if breakout_today:
        breakout_date = pd.Timestamp(df.iloc[-1]['Date'])

    handle_days = int(handle_low_idx - right_peak_idx)
    last_pullback_date = pd.Timestamp(recent.loc[handle_low_idx, 'Date'])
    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_CUP {symbol}: days_since_breakout={days_since_breakout} > 5")
            return None

    score = CUP_BASE_SCORE
    score += max(0.0, 12.0 - abs(distance_to_pivot_pct) * CUP_DISTANCE_WEIGHT)
    score += max(0.0, 12.0 - cup_depth * CUP_DEPTH_WEIGHT)
    score += max(0.0, 10.0 - handle_depth * CUP_HANDLE_DEPTH_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * CUP_TREND_STRENGTH_WEIGHT)
    if handle_below_mid:
        score += HANDLE_BELOW_MIDLINE_PENALTY
    # 新增加分項（配合 config.yaml）
    if trend_structure_ok:
        score += 10.0  # trend_structure_bonus
    if atr_contracted:
        score += 8.0   # atr_contraction_bonus
    if highs_converging:
        score += 8.0   # highs_convergence_bonus
    if volume_dry:
        score += CUP_VOLUME_DRY_BONUS
    if handle_vol_dry:
        score += CUP_VOLUME_DRY_BONUS  # 柄區縮量同權重
    if volume_position_ok:
        score += CUP_VOLUME_DRY_BONUS  # 量價位置組合加分
    if breakout_today and breakout_vol:
        score += CUP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += CUP_BREAKOUT_TODAY_BONUS
    if handle_days >= 5:
        score += CUP_HANDLE_DAYS_BONUS

    if stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: PASS stage={stage} score={score:.1f} cup_depth={cup_depth:.2%} handle_depth={handle_depth:.2%} handle_days={handle_days} pivot={pivot:.2f} dist={distance_to_pivot_pct:.2f}% vol_dry={volume_dry}")

    # ---- port 新增：杯身/柄的日期維度（idx 全在原代碼內部）----
    handle_high_idx = int(handle['High'].astype(float).idxmax())
    handle_start_idx = right_peak_idx + 1
    handle_end_idx = right_peak_idx + len(handle)
    pivot_from_handle = handle_high > right_peak
    return {
        'symbol': symbol,
        'stage': stage,
        'pattern': '杯柄',
        'feature_label': f'柄{handle_days}天',
        'cup_depth_pct': round(cup_depth * 100.0, 1),
        'handle_depth_pct': round(handle_depth * 100.0, 1),
        'handle_days': handle_days,
        'pivot': round(pivot, 2),
        'price': round(latest_close, 2),
        'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
        'volume_feature': '量縮乾淨' if volume_dry else ('突破放量' if breakout_today and breakout_vol else '一般'),
        'last_pullback_date': last_pullback_date.strftime('%Y-%m-%d'),
        'breakout_date': breakout_date.strftime('%Y-%m-%d') if breakout_date is not None else '',
        'avg_20d_dollar_volume_m': round(avg_dollar_vol_20 / 1_000_000, 1),
        'score': round(score, 1),
        '_sort_score': score,
        '_sort_breakout_date': breakout_date.isoformat() if breakout_date is not None else '',
        '_sort_pullback_date': last_pullback_date.isoformat(),
        # ---- 擴充欄（CONTRACT §4 / ANALYSIS §C 要求補的日期維度）----
        'left_rim_date': _date_at(recent, left_peak_idx),
        'left_rim_price': round(left_peak, 4),
        'right_rim_date': _date_at(recent, right_peak_idx),
        'right_rim_price': round(right_peak, 4),
        'cup_high_price': round(cup_peak, 4),
        'cup_low_date': _date_at(recent, cup_low_idx),
        'cup_low_price': round(cup_low, 4),
        'handle_start_date': _date_at(recent, handle_start_idx),
        'handle_end_date': _date_at(recent, handle_end_idx),
        'handle_low_date': _dstr(last_pullback_date),
        'handle_low_price': round(handle_low, 4),
        'handle_high_date': _dstr(handle.loc[handle_high_idx, 'Date']) if 'Date' in handle.columns else _date_at(recent, handle_high_idx),
        'handle_high_price': round(handle_high, 4),
        'fib618': round(fib_618, 4),
        'pivot_date': _date_at(recent, handle_high_idx) if pivot_from_handle else _date_at(recent, right_peak_idx),
        'as_of_date': _date_at(df, len(df) - 1),
        'last_contraction_low': round(handle_low, 4),
    }


def detect_best_pattern(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 761–786，逐行照抄（兩邊都中 → pattern='BOTH' + matched_patterns）。
    rules 傳給 detect_vcp（收縮段結構規則）；None = 用 config 的預設（兩條規則都開）。"""
    candidates = []
    for detector in (detect_vcp, detect_cup_handle):
        row = detector(symbol, df, stderr_path, rules)
        if row:
            candidates.append(row)
    if not candidates:
        return None
    if len(candidates) >= 2:
        patterns = [c.get('pattern') for c in candidates]
        best = sorted(
            candidates,
            key=lambda x: (x.get('_sort_score', 0.0), 1 if x.get('pattern') == '杯柄' else 0),
            reverse=True,
        )[0]
        best['pattern'] = 'BOTH'
        best['matched_patterns'] = patterns
        return best
    best = sorted(
        candidates,
        key=lambda x: (x.get('_sort_score', 0.0), 1 if x.get('pattern') == '杯柄' else 0),
        reverse=True,
    )[0]
    matched = [x.get('pattern') for x in candidates if x.get('pattern')]
    best['matched_patterns'] = matched
    return best


# ============================================================
# marks（CONTRACT §4）
# ============================================================

def _build_marks(row: dict) -> list[dict]:
    """由 detail 裡的日期擴充欄組出圖上標記；缺資料的標記直接跳過。"""
    marks: list[dict] = []
    pivot = row.get('pivot')
    pattern = row.get('pattern', '')

    if pattern in ('VCP', 'BOTH') or row.get('contractions_dated'):
        contractions = row.get('contractions_dated') or []
        pcts = row.get('contractions') or []
        for i, c in enumerate(contractions):
            if not c.get('start_date') or not c.get('end_date'):
                continue
            depth = pcts[i] if i < len(pcts) else c.get('depth_pct')
            # 框 = 這一段收縮自己的 swing high → swing low（不是從 first_high 累計到該段低點）
            hi_p = c.get('high_price')
            lo_p = c.get('low_price')
            span = f"{c['start_date']}→{c['end_date']}"
            if c.get('seg_bars'):
                span += f"（{c['seg_bars']}日）"
            marks.append({
                "type": "rect", "d1": c['start_date'], "d2": c['end_date'],
                "p1": lo_p, "p2": hi_p,
                "label": (f"{i + 1}次收縮 {depth:.1f}%｜{span}｜"
                          f"高 {hi_p:.2f} 低 {lo_p:.2f}"),
                "color": "structure",
            })
        if pivot is not None and row.get('first_high_date'):
            marks.append({"type": "hline", "p": pivot, "d1": row['first_high_date'], "d2": None,
                          "label": "pivot 樞紐點", "color": "resist", "dash": False})
        if row.get('pivot_date'):
            marks.append({"type": "vline", "d": row['pivot_date'], "label": "樞紐日", "color": "note"})
        if row.get('tight_range_start_date') and row.get('tight_range_end_date'):
            marks.append({"type": "rect", "d1": row['tight_range_start_date'], "d2": row['tight_range_end_date'],
                          "p1": row.get('tight_range_low'), "p2": row.get('tight_range_high'),
                          "label": f"近{LAST_TIGHT_WINDOW}日振幅 {row.get('tight_range_pct_10d')}%",
                          "color": "structure"})

    if pattern in ('杯柄', 'BOTH') or row.get('left_rim_date'):
        pts = []
        for dkey, pkey in (('left_rim_date', 'left_rim_price'),
                           ('cup_low_date', 'cup_low_price'),
                           ('right_rim_date', 'right_rim_price')):
            if row.get(dkey) and row.get(pkey) is not None:
                pts.append([row[dkey], row[pkey]])
        if len(pts) == 3:
            marks.append({"type": "path", "pts": pts, "label": "杯身（左沿-杯底-右沿）", "color": "structure"})
        if pivot is not None and row.get('left_rim_date'):
            marks.append({"type": "hline", "p": pivot, "d1": row['left_rim_date'], "d2": None,
                          "label": "杯沿 / pivot", "color": "resist", "dash": False})
        if row.get('pivot_date'):
            marks.append({"type": "vline", "d": row['pivot_date'], "label": "樞紐日（右杯沿/柄高）", "color": "note"})
        if row.get('handle_start_date') and row.get('handle_end_date'):
            hd = row.get('handle_depth_pct')
            marks.append({"type": "rect", "d1": row['handle_start_date'], "d2": row['handle_end_date'],
                          "p1": row.get('handle_low_price'), "p2": row.get('handle_high_price'),
                          "label": f"柄 {hd}%" if hd is not None else "柄", "color": "structure"})
        if row.get('handle_low_date') and row.get('handle_low_price') is not None:
            marks.append({"type": "point", "d": row['handle_low_date'], "p": row['handle_low_price'],
                          "label": "柄低點", "color": "structure", "shape": "dot"})
        if row.get('fib618') is not None:
            marks.append({"type": "hline", "p": row['fib618'], "d1": row.get('cup_low_date'), "d2": None,
                          "label": "杯身 0.618", "color": "fib", "dash": True})

    bd = row.get('breakout_date')
    if bd:
        marks.append({"type": "vline", "d": bd, "label": "剛突破", "color": "trigger"})
    return marks


def _levels_of(row: dict) -> dict:
    lv = {
        "pivot": row.get('pivot'),
        "distance_to_pivot_pct": row.get('distance_to_pivot_pct'),
        "resistance": [{"price": row.get('pivot'), "label": "樞紐點 pivot"}] if row.get('pivot') is not None else [],
        "support": [],
    }
    if row.get('last_contraction_low') is not None:
        lv["support"].append({"price": row['last_contraction_low'],
                              "label": "柄低點" if row.get('pattern') == '杯柄' else "末次收縮低點"})
    if row.get('fib618') is not None:
        lv["fib618"] = row['fib618']
    if row.get('tight_range_low') is not None:
        lv["tight_range_low"] = row['tight_range_low']
        lv["tight_range_high"] = row['tight_range_high']
    return lv


def _to_hit(symbol: str, row: dict) -> Hit:
    """原 row（19 欄 + 擴充欄）→ CONTRACT §3 的 Hit。"""
    breakout = row.get('breakout_date') or None
    last_pullback = row.get('last_pullback_date') or None
    dv_m = row.get('avg_20d_dollar_volume_m')
    adv = round((dv_m or 0.0) * 1_000_000, 2) if dv_m is not None else None
    detail = dict(row)
    detail.setdefault('matched_patterns', row.get('matched_patterns') or [row.get('pattern')])
    return {
        "symbol": symbol,
        "scanner": SCANNER,
        "pattern": row.get('pattern'),
        "direction": DIRECTION,
        "score": row.get('score'),
        "event_date": breakout or last_pullback,
        "confirm_date": row.get('as_of_date'),
        "trigger_date": breakout or last_pullback,
        "pullback_date": last_pullback,
        "price": row.get('price'),
        "levels": _levels_of(row),
        "marks": _build_marks(row),
        "band": hc.liquidity_band(adv) if adv is not None else None,
        "avg_20d_dollar_volume": adv,
        "stage": row.get('stage'),          # VCP 專用分榜欄位（top10_* 依 stage 切）
        "detail": detail,
    }


# ============================================================
# CONTRACT §3 入口
# ============================================================

def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict | None = None,
                rules: dict | None = None) -> list[Hit]:
    """跑 detect_best_pattern → 依原 main() 的 quality_filter（min_score_by_stage）過濾
    → 回傳 Hit 列表（VCP/杯柄/BOTH 各最多一條；同股不會有多條）。

    cfg = scan_config.yaml 的 scanners.vcp 區段（enabled/pool/period/adjust）；
    形態判定與打分的參數一律取自 config/vcp_params.yaml + HERMES_VCP_* 環境覆蓋
    （與原 us_vcp_scan.py 的 load_config 一致），不用 cfg 覆蓋。
    rules=None → 收縮段結構規則走 config 預設（disjoint + 帶幅度的深度遞減都開）；
    測試要對原倉逐欄比對時傳 V.RULES_LEGACY（過濾前的原倉語意）。
    """
    row = detect_best_pattern(symbol, df, None, rules)
    if not row:
        return []
    if QUALITY_FILTER_ENABLED:
        stage = row.get('stage', '整理末端')
        min_score = QUALITY_MIN_SCORE_BY_STAGE.get(stage, DEFAULT_QUALITY_MIN_SCORE)
        if (row.get('score') or 0) < min_score:
            return []
    hit = _to_hit(symbol, row)
    hit.setdefault('symbol', symbol)
    return [hit]


def get_list_filters() -> dict:
    """榜單門檻已由本模組 scan_symbol 內部的 quality_filter 套用，combine 不再重複擋。"""
    return {}
