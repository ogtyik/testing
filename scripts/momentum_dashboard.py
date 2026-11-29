#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Market Momentum Dashboard - 原生 Python 版本
將 Google Sheets「全市場動量觀察表」的邏輯移植到本地 Python 管線
數據源: Yahoo Finance (免費, 含美股/港股/ETF) / Polygon.io (專業)
輸出: Parquet + JSON + Markdown 週報
可接入現有 GitHub Actions matrix 平行掃描管線
"""

from __future__ import annotations

import os
import json
import logging
import shutil
import threading
import unicodedata
import warnings
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field, asdict
from datetime import datetime, date, timedelta, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

import numpy as np
import pandas as pd
import yaml

# 抑制 yfinance 警告
warnings.filterwarnings("ignore", category=FutureWarning)

try:
    import yfinance as yf
    HAS_YFINANCE = True
except ImportError:
    HAS_YFINANCE = False

try:
    import akshare as ak
    HAS_AKSHARE = True
except ImportError:
    HAS_AKSHARE = False

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(message)s",
    datefmt="%H:%M:%S"
)
logger = logging.getLogger(__name__)


# ============================================================
# 常數定義 - 對應 Google Sheets 的三大分頁
# ============================================================

# Assets 分頁：大類資產 ETF
ASSETS_UNIVERSE = {
    "Global Markets": ["VT", "ACWI", "ACWX"],
    "U.S. Market": ["VTI", "SPY", "QQQ", "DIA", "IWM", "IJR", "IWC"],
    "Developed Markets": ["EFA", "EZU", "EWJ", "EWG", "EWQ", "EWU", "EWC", "EWA", "EWS", "EWY"],
    "Emerging Markets": ["EEM", "VWO", "EWT", "EWS", "EIDO", "EZA", "EWM", "THD", "EPHE",
                                          "EPU", "EPOL", "TUR", "GXC", "MCHI", "FXI", "KWEB",
                                          "ASHR", "CQQQ"],
    "China Market": ["ASHR", "MCHI", "FXI", "KWEB", "CQQQ", "GXC"],
    "Treasury Bonds": ["TLT", "TLH", "IEF", "SHY", "GOVT", "SCHO", "SCHR", "VGSH", "VGIT",
                                        "VGLT"],
    "Commodities": ["GLD", "SLV", "USO", "UNG", "DBC", "PDBC", "WEAT", "CORN", "SOYB", "CANE"],
    "Bitcoin": ["IBIT", "FBTC", "ARKB", "BITB", "EZBC", "BRRR", "HODL", "BTCW"],
}

# Structure 分頁：市場結構 ETF
STRUCTURE_UNIVERSE = {
    "Broad": ["VTI", "IWM", "IWC", "IJR", "IWP", "IWN", "MAGS", "XLG", "SPMO", "SPHQ", "SPHB",
                                  "SPLV", "RSP"],
    "Factors": ["MTUM", "QUAL", "VLUE", "SIZE", "USMV", "SPYD", "DGRO", "SCHD", "SPMO", "SPHQ",
                                    "SPHB", "SPLV"],
    "Growth": ["IVW", "IWF", "IWO", "IWP", "QQQ", "QQQM", "QQQJ", "ARKK", "ARKG", "ARKW",
                                   "ARKF"],
    "Equal Weighted Sectors": ["RSP", "EWU", "XLG"],
    "Market Cap Weighted Sectors": ["XLK", "XLF", "XLV", "XLY", "XLP", "XLI", "XLB", "XLE",
                                                        "XLU", "XLRE", "XLC"],
}

# Industry/Thematic 分頁：行業/主題 ETF
THEMATIC_UNIVERSE = {
    "Technology": ["SOXX", "SMH", "HACK", "CIBR", "SKYY", "WCLD", "BOTZ", "ROBO", "ARKK",
                                      "ARKW", "ARKF", "IGM", "VGT", "XLK"],
    "Semiconductors": ["SOXX", "SMH", "SOXQ", "XSD", "PSI", "FTXL", "SOXS", "SOXL"],
    "Cybersecurity": ["HACK", "CIBR", "BUG", "WCBR", "IHAK"],
    "Cloud/Software": ["WCLD", "SKYY", "CLOU", "SOCL", "ARKW"],
    "AI/Robotics": ["BOTZ", "ROBO", "ARKK", "ARKQ", "ROBT"],
    "Healthcare": ["XBI", "IHF", "XPH", "IBB", "XLV", "VHT", "IHI", "FHLC", "PTH", "PBE", "BBH"],
    "Biotech": ["XBI", "IBB", "ARKG"],
    "Pharma": ["XPH", "PJP", "PPH", "IHE"],
    "Finance": ["KRE", "KBE", "KIE", "XLF", "VFH", "IYF", "IYG", "FNCL", "IAK", "KBWP"],
    "Banks": ["KRE", "KBE", "KBWB", "FTXO"],
    "Insurance": ["KIE", "IAK", "KBWP"],
    "Materials": ["GDX", "SIL", "URA", "REMX", "COPX", "SLX", "XME", "VAW", "MXI", "PICK"],
    "Gold Miners": ["GDX", "GDXJ", "GOEX", "SGDM", "RING"],
    "Silver": ["SIL", "SILJ"],
    "Uranium": ["URA", "URNM", "NLR"],
    "Rare Earth": ["REMX", "REMI"],
    "Energy": ["XLE", "XOP", "OIH", "IEO", "PXE", "FTXN", "AMLP", "ENFR", "MLPX"],
    "Oil Services": ["OIH", "IEZ", "PXE", "FTXN"],
    "Clean Energy": ["ICLN", "TAN", "FAN", "QCLN", "PBW", "ACES", "RNRG"],
    "Communication": ["XLC", "VOX", "IYZ", "FCOM"],
    "Consumer Discretionary": ["XLY", "XRT", "FDIS", "VCR", "PEJ", "HERO", "IBUY", "ONLN",
                                                  "EBIZ"],
    "Retail": ["XRT", "FDIS", "IBUY", "ONLN", "EBIZ"],
    "Auto/EV": ["DRIV", "CARZ", "IDRV", "BATT", "LIT", "EVX"],
    "Consumer Staples": ["XLP", "VDC", "IYK", "PBJ", "PSL", "FSTA"],
    "Industrials": ["XLI", "VIS", "IYJ", "EXI", "PKB", "AIRR", "JETS"],
    "Aerospace/Defense": ["JETS", "PPA", "ITA", "XAR"],
    "Transportation": ["JETS", "IYT", "XTN", "SEA"],
    "Real Estate": ["XLRE", "VNQ", "IYR", "SCHH", "RWR", "FREL", "REET", "USRT"],
    "Utilities": ["XLU", "VPU", "IDU", "JHMU"],
    "Bitcoin/Crypto": ["IBIT", "FBTC", "ARKB", "BITB", "EZBC", "BRRR", "HODL", "BTCW", "BITO"],
}

# 排除名單：一律以 thresholds.yaml 為準（單一資料來源），模組層變數只是其快照
INDIVIDUAL_STOCKS: set = set()
CRYPTO_EXCLUDE: set = set()
LEVERAGED_INVERSE: set = set()
EXCLUDE_FROM_RANKING: set = set()


# ============================================================
# 閾值配置加載
# ============================================================

THRESHOLDS_PATH = Path(__file__).parent / "thresholds.yaml"

_DEFAULT_THRESHOLDS: Dict[str, Any] = {
    "short_term": {"strong": 0.03, "moderate": 0.01, "neutral": -0.02},
    "medium_term": {"strong": 0.05, "moderate": 0.01, "neutral": -0.02},
    "long_term": {"strong": 0.15, "moderate": 0.03, "neutral": -0.05},
    "risk_warnings": {
        "short_term_weak_threshold": -0.10,
        "short_term_chase_threshold": 0.10,
        "medium_term_negative_threshold": 0,
        "obv_divergence_volume_spike": 1.5,
    },
    "strong_sector": {"min_composite_rank": 85},
    "wait_pullback": {"min_composite_rank": 70, "max_rel_20d": 0, "min_rel_60d": 0},
    "avoid": {"max_composite_rank": 40, "max_rel_20d": 0},
    "obv_strong_trend": {"min_abs_trend_pct": 5.0},
    "volume_spike": {"threshold": 1.5},
    "rotation": {
        "laggard_min_rank": 60, "laggard_rel_20d_below": 0.0, "laggard_rel_60d_above": 0.0,
        "reversal_rel_20d_above": 0.02, "reversal_rel_60d_below": 0.0,
    },
    "data_quality": {
        "max_stale_calendar_days": 5,      # 最後有效 bar 落後基準超過此數 → 標記 stale 並退出排名
        "min_bars_for_ranking": 61,        # 對齊後少於此 bar 數 → 不參與排名
        "require_common_calendar": True,   # 一律 reindex 到基準（SPY）日曆
        "drop_partial_last_bar": True,     # 若最後一根是未收盤的盤中 bar 則丟棄
    },
    "ranking": {
        "pools": ["equity", "bond", "commodity", "crypto"],
        "weights": {"20": 0.2, "60": 0.4, "120": 0.4},
    },
    "asset_class_by_category": {
        "assets": {
            "Treasury Bonds": "bond",
            "Commodities": "commodity",
            "Bitcoin": "crypto",
            "_default": "equity",
        },
        "structure": {"_default": "equity"},
        "thematic": {
            "Bitcoin/Crypto": "crypto",
            "Silver": "commodity",
            "_default": "equity",
        },
    },
    "asset_class_precedence": ["bond", "commodity", "crypto", "equity"],
    "exclusions": {
        "individual_stocks": ["MELI", "PDD", "BABA", "AMZN", "JD"],
        "crypto_non_ibit": ["ARKB", "BITB", "EZBC", "BRRR", "HODL", "BTCW", "BITO"],
        "leveraged_inverse": ["SOXL", "SOXS", "FTXL", "UBTY", "BITU", "BITX", "LABU", "SPXU", "TQQQ", "SQQQ", "UVIX"],
        "exclude_tickers": [],
    },
}


def _merge_defaults(loaded: Dict[str, Any], defaults: Dict[str, Any]) -> Dict[str, Any]:
    out = dict(defaults)
    for k, v in (loaded or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge_defaults(v, out[k])
        else:
            out[k] = v
    return out


def load_thresholds() -> Dict[str, Any]:
    """加載閾值配置（缺檔時退回內建預設，但仍會記錄警告）"""
    try:
        with open(THRESHOLDS_PATH, 'r', encoding='utf-8') as f:
            loaded = yaml.safe_load(f) or {}
        return _merge_defaults(loaded, _DEFAULT_THRESHOLDS)
    except Exception as e:
        logging.warning(f"Failed to load thresholds.yaml: {e}, using built-in defaults")
        return dict(_DEFAULT_THRESHOLDS)

THRESHOLDS = load_thresholds()


def refresh_exclusions() -> None:
    """把 thresholds.yaml 的排除名單載入模組層變數（單一來源）"""
    ex = THRESHOLDS.get("exclusions", {}) or {}
    INDIVIDUAL_STOCKS.clear(); INDIVIDUAL_STOCKS.update(ex.get("individual_stocks", []))
    CRYPTO_EXCLUDE.clear(); CRYPTO_EXCLUDE.update(ex.get("crypto_non_ibit", []))
    LEVERAGED_INVERSE.clear(); LEVERAGED_INVERSE.update(ex.get("leveraged_inverse", []))
    EXCLUDE_FROM_RANKING.clear(); EXCLUDE_FROM_RANKING.update(ex.get("exclude_tickers", []))

refresh_exclusions()


def asset_class_for(memberships: List[Tuple[str, str]]) -> str:
    """依 section/category 決定資產類別；多屬性地取 priority 較高的類別"""
    cmap = THRESHOLDS.get("asset_class_by_category", {}) or {}
    prec = THRESHOLDS.get("asset_class_precedence", ["bond", "commodity", "crypto", "equity"])
    classes = []
    for section, category in memberships:
        table = cmap.get(section, {}) or {}
        cls = table.get(category, table.get("_default", "equity"))
        classes.append(cls)
    for cls in prec:
        if cls in classes:
            return cls
    return "equity"


def get_all_tickers() -> List[str]:
    """獲取所有去重後的 ticker 列表（排除名單亦去重）"""
    all_tickers = set()
    for universe in [ASSETS_UNIVERSE, STRUCTURE_UNIVERSE, THEMATIC_UNIVERSE]:
        for tickers in universe.values():
            all_tickers.update(tickers)
    return sorted(all_tickers - EXCLUDE_FROM_RANKING - LEVERAGED_INVERSE)


# ============================================================
# 數據結構
# ============================================================

def _nan() -> float:
    return float("nan")


def is_num(x: Any) -> bool:
    """可用數值：非 None、非 NaN/inf"""
    try:
        return x is not None and np.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _json_fallback(obj: Any) -> Any:
    """JSON 序列化兜底：NaN/inf → null，numpy 純量 → python 純量"""
    if isinstance(obj, (np.floating, float)):
        v = float(obj)
        return None if not np.isfinite(v) else v
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (pd.Timestamp, date, datetime)):
        return obj.isoformat()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


@dataclass
class MomentumMetrics:
    """單一標的的動量指標。

    口徑說明（重要，輸出與文件必須遵守）：
      ret_*  = 該標的自身的區間報酬（絕對）
      rel_*  = 同一日期區間內，該標的報酬減去 SPY 報酬（相對，單位為小數）
      rank_* = 在 rank_pool（同一資產類別的橫截面母體）內的分位百分位
    資料不足時一律為 NaN，不會被當成 0。
    """
    ticker: str
    name: str
    price: float
    change_1d_pct: float
    sparkline_60d: List[float] = field(default_factory=list)

    # 排名百分位 (0-100, 越大越強)；NaN = 未參與排名
    rank_20d: float = field(default_factory=_nan)
    rank_60d: float = field(default_factory=_nan)
    rank_120d: float = field(default_factory=_nan)

    # 綜合排名 (權重: 20% * 20R + 40% * 60R + 40% * 120R，缺項按可用權重重分配)
    composite_rank: float = field(default_factory=_nan)

    # 相對強弱 vs SPY（小數；NaN = 區間資料不足）
    rel_5d: float = field(default_factory=_nan)
    rel_20d: float = field(default_factory=_nan)
    rel_60d: float = field(default_factory=_nan)
    rel_120d: float = field(default_factory=_nan)
    rel_ytd: float = field(default_factory=_nan)

    # 自身區間報酬（絕對）
    ret_5d: float = field(default_factory=_nan)
    ret_20d: float = field(default_factory=_nan)
    ret_60d: float = field(default_factory=_nan)
    ret_120d: float = field(default_factory=_nan)
    ret_ytd: float = field(default_factory=_nan)

    # 排名母體
    asset_class: str = "equity"
    rank_pool: str = "equity"
    pool_size: int = 0

    # 資料品質
    last_bar_date: Optional[str] = None      # 對齊後的最後一個共同交易日
    source_last_bar_date: Optional[str] = None  # 原始來源的最後一根日期
    bars_used: int = 0
    stale: bool = False                      # 最後有效 bar 落後基準超過閾值
    insufficient: Dict[str, bool] = field(default_factory=dict)  # {"120": True} = 該區間資料不足

    tradetime: Optional[str] = None
    category: str = ""
    subcategory: str = ""
    memberships: List[str] = field(default_factory=list)  # 所屬 section/category

    # 價格結構（供「跌破均線」「創高」等敘事有數據依據）
    ma_20: float = field(default_factory=_nan)
    ma_50: float = field(default_factory=_nan)
    ma_200: float = field(default_factory=_nan)
    pct_vs_ma20: float = field(default_factory=_nan)
    new_20d_high: bool = False
    new_60d_high: bool = False

    # 量價指標
    obv_signal: str = "neutral"
    obv_trend_pct: float = 0.0
    volume_spike_ratio: float = 1.0
    divergence: str = "none"
    volume_note: str = ""

    @property
    def rankable(self) -> bool:
        return is_num(self.composite_rank)

    def to_dict(self) -> Dict:
        d = asdict(self)
        return d

    def to_row(self) -> List:
        """輸出對應 Google Sheets 欄位順序的列表（NaN 保持為空白）"""
        def r2(x, scale=1.0):
            return round(float(x) * scale, 2) if is_num(x) else None
        return [
            self.ticker,
            self.name,
            round(self.price, 2),
            r2(self.change_1d_pct, 100),
            self.sparkline_60d,
            r2(self.rank_20d),
            r2(self.rank_60d),
            r2(self.rank_120d),
            r2(self.composite_rank),
            r2(self.rel_5d, 100),
            r2(self.rel_20d, 100),
            r2(self.rel_60d, 100),
            r2(self.rel_120d, 100),
            r2(self.rel_ytd, 100),
            r2(self.ret_20d, 100),
            r2(self.ret_60d, 100),
            self.asset_class,
            self.rank_pool,
            self.pool_size,
            self.last_bar_date or "",
            self.source_last_bar_date or "",
            self.bars_used,
            self.stale,
            ";".join(self.memberships),
            self.tradetime or "",
        ]


@dataclass
class DashboardData:
    """完整儀表板數據"""
    generated_at: str
    report_date: str                     # = 基準（SPY）最後一個共同交易日，非牆鐘日期
    assets: Dict[str, List[MomentumMetrics]]
    structure: Dict[str, List[MomentumMetrics]]
    thematic: Dict[str, List[MomentumMetrics]]
    spy_benchmark: Optional[MomentumMetrics]
    missing_tickers: List[str] = field(default_factory=list)
    prev_report_date: Optional[str] = None
    # 新增：口徑與品質中樞
    metrics: List[MomentumMetrics] = field(default_factory=list)   # 去重後的唯一標的清單
    data_source: str = ""
    bench_last_date: Optional[str] = None
    bench_calendar_size: int = 0
    pool_sizes: Dict[str, int] = field(default_factory=dict)
    excluded_tickers: List[str] = field(default_factory=list)
    off_calendar_tickers: List[str] = field(default_factory=list)
    stale_tickers: List[str] = field(default_factory=list)
    insufficient_tickers: List[str] = field(default_factory=list)
    unranked_tickers: List[str] = field(default_factory=list)
    fetch_attempts: int = 0
    fetch_failures: int = 0
    fetch_stats: Dict[str, Any] = field(default_factory=dict)
    wow: Optional[Dict[str, Any]] = None

    def to_json(self) -> str:
        return json.dumps({
            "schema_version": 2,
            "generated_at": self.generated_at,
            "report_date": self.report_date,
            "data_source": self.data_source,
            "bench_last_date": self.bench_last_date,
            "bench_calendar_size": self.bench_calendar_size,
            "pool_sizes": self.pool_sizes,
            "assets": {k: [m.to_dict() for m in v] for k, v in self.assets.items()},
            "structure": {k: [m.to_dict() for m in v] for k, v in self.structure.items()},
            "thematic": {k: [m.to_dict() for m in v] for k, v in self.thematic.items()},
            "metrics": [m.to_dict() for m in self.metrics],
            "spy_benchmark": self.spy_benchmark.to_dict() if self.spy_benchmark else None,
            "missing_tickers": self.missing_tickers,
            "excluded_tickers": self.excluded_tickers,
            "off_calendar_tickers": self.off_calendar_tickers,
            "stale_tickers": self.stale_tickers,
            "insufficient_tickers": self.insufficient_tickers,
            "unranked_tickers": self.unranked_tickers,
            "fetch_attempts": self.fetch_attempts,
            "fetch_failures": self.fetch_failures,
            "fetch_stats": self.fetch_stats,
            "prev_report_date": self.prev_report_date,
            "wow": self.wow,
        }, ensure_ascii=False, indent=2, default=_json_fallback)


# ============================================================
# 數據獲取器介面
# ============================================================

class BasePriceFetcher(ABC):
    """價格數據獲取器基類"""

    name = "unknown"

    @abstractmethod
    def fetch_history(self, ticker: str, days: int = 252) -> pd.DataFrame:
        """返回 DataFrame: index=date, columns=[open, high, low, close, volume]"""
        pass

    @abstractmethod
    def fetch_info(self, ticker: str) -> Dict:
        """返回 {name, currency, ...}"""
        pass

    def get_benchmark(self, days: int = 252) -> pd.DataFrame:
        """獲取 SPY 基準數據"""
        return self.fetch_history("SPY", days)

    @staticmethod
    def normalize_history(df: pd.DataFrame) -> pd.DataFrame:
        """統一各資料源的歷史檔格式，避免跨來源日期位移與欄位名稱造成靜默錯誤：
        - index 轉為 tz-naive 的「日期」（丟掉时分秒與時區）
        - 欄位統一為小寫 open/high/low/close/volume
        - 依日期排序、去重、移除 close 為空的列
        """
        if df is None or len(df) == 0:
            return pd.DataFrame()
        out = df.copy()
        if isinstance(out.columns, pd.MultiIndex):
            # 取第一層或第二層中符合名稱的那一層
            for level in (0, 1):
                names = [str(c).lower() for c in out.columns.get_level_values(level)]
                if "close" in names:
                    out.columns = out.columns.get_level_values(level)
                    break
        out.columns = [str(c).strip().lower() for c in out.columns]
        ren = {"adj close": "adj_close", "adjclose": "adj_close"}
        out = out.rename(columns=ren)
        for col in ("open", "high", "low", "close", "volume"):
            if col not in out.columns:
                alt = {"open": "o", "high": "h", "low": "l", "close": "c", "volume": "v"}.get(col)
                if alt in out.columns:
                    out = out.rename(columns={alt: col})
        needed = ["close"]
        if not all(c in out.columns for c in needed):
            return pd.DataFrame()
        for c in ("open", "high", "low", "volume"):
            if c not in out.columns:
                out[c] = np.nan
        out = out[["open", "high", "low", "close", "volume"]]
        idx = pd.to_datetime(out.index)
        if getattr(idx, "tz", None) is not None:
            idx = idx.tz_localize(None)
        out.index = pd.DatetimeIndex(idx).normalize()
        out = out[~out.index.duplicated(keep="last")].sort_index()
        out = out[pd.to_numeric(out["close"], errors="coerce").notna()]
        return out


class YahooFinanceFetcher(BasePriceFetcher):
    """Yahoo Finance 免費數據源（支援美股/港股/ETF）
    批次下載 + 速率限制 + 動態批次 + 指數退避 + chart 端點兜底 + 時間預算護欄
    """

    name = "yahoo"

    def __init__(self, timeout: int = 30, max_retries: int = 2, batch_size: int = 10,
                 request_interval: float = 2.0, time_budget_s: int = None, workers: int = 4):
        if not HAS_YFINANCE:
            raise ImportError("yfinance not installed. Run: pip install yfinance")
        self.timeout = timeout
        self.max_retries = int(os.getenv("YAHOO_BATCH_RETRIES", max_retries))
        self.batch_size = batch_size
        self.workers = max(1, int(workers))
        self._cache: Dict[str, pd.DataFrame] = {}
        self._info_cache: Dict[str, Dict] = {}
        self._name_cache: Dict[str, str] = {}
        self._want_info = False
        self._last_request_time = 0.0
        self._min_request_interval = float(os.getenv("YAHOO_REQUEST_INTERVAL", request_interval))
        self._chart_interval = float(os.getenv("YAHOO_CHART_INTERVAL", "0.35"))
        self._session = None
        self._lock = threading.Lock()
        self._start_ts = time.time()
        # 時間預算：避免整個 job 被 GitHub Actions 的 timeout-minutes 砍掉而毫無產出
        self._budget = float(os.getenv("FETCH_BUDGET_SECONDS", time_budget_s or 1500))
        self._deadline = self._start_ts + self._budget * 0.95
        # 批次端點（yfinance）只給 25% 預算；其餘保留給較穩定的 chart 端點
        self._batch_deadline = self._start_ts + self._budget * 0.25
        self._chart_mode = False      # 一旦 yfinance 被限流，直接全量改用 chart 端點
        self.fetch_stats = {"attempts": 0, "failures": 0, "fallback_ok": 0,
                            "batch_ok": 0, "batch_failed": 0}
        # 動態批次調整狀態
        self._consecutive_failures = 0
        self._consecutive_successes = 0
        self._rate_limited_count = 0

    def _get_session(self):
        """獲取或創建 session (保持連接池)"""
        with self._lock:
            if self._session is None:
                self._session = requests.Session()
                self._session.headers.update({
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
                })
            return self._session

    def _normalize_ticker(self, ticker: str) -> str:
        return ticker

    def _rate_limit(self, interval: float = None):
        """全域速率限制（執行緒安全）：所有請求共用同一個最小間隔"""
        target = self._min_request_interval if interval is None else interval
        with self._lock:
            elapsed = time.time() - self._last_request_time
            if elapsed < target:
                time.sleep(target - elapsed)
            self._last_request_time = time.time()

    def _adjust_batch_size(self, success: bool):
        """動態調整批次大小"""
        if success:
            self._consecutive_failures = 0
            self._consecutive_successes += 1
            # 連續成功 3 次，嘗試增大批次
            if self._consecutive_successes >= 3 and self.batch_size < 20:
                self.batch_size = min(self.batch_size + 2, 20)
                self._consecutive_successes = 0
                logger.info(f"Increased batch size to {self.batch_size}")
        else:
            self._consecutive_successes = 0
            self._consecutive_failures += 1
            # 連續失敗 2 次，縮小批次
            if self._consecutive_failures >= 2 and self.batch_size > 3:
                self.batch_size = max(self.batch_size - 2, 3)
                self._consecutive_failures = 0
                logger.warning(f"Decreased batch size to {self.batch_size}")

    def _is_rate_limited(self, error: Exception) -> bool:
        """判斷是否為速率限制錯誤"""
        error_str = str(error).lower()
        return any(keyword in error_str for keyword in ['429', 'too many requests', 'rate limit', 'throttle'])

    @staticmethod
    def _yf_error_dump() -> str:
        """yfinance 被限流時不會丟例外，只會印錯誤並回傳空表 → 必須去它內部錯誤簿看。"""
        try:
            errs = getattr(getattr(yf, "shared", None), "_ERRORS", None) or {}
            vals = errs.values() if isinstance(errs, dict) else errs
            return " ".join(str(v) for v in vals).lower()
        except Exception:
            return ""

    def _note_batch_failure(self) -> None:
        """連續失敗就整体改用 chart 端點，別把時間預算燒在注定失敗的批次請求上。"""
        self._failed_batches = getattr(self, "_failed_batches", 0) + 1
        dump = self._yf_error_dump()
        if "too many requests" in dump or "rate limit" in dump or "429" in dump:
            self._chart_mode = True
            logger.warning("偵測到 yfinance 限流錯誤 → 本輪全量改用 chart 端點")
        elif self._failed_batches >= int(os.getenv("YAHOO_PROBE_BATCHES", "3")):
            self._chart_mode = True
            logger.warning(f"批次端點連續 {self._failed_batches} 批失敗 → 改用 chart 端點")

    def _window_start(self, end: datetime, days: int) -> datetime:
        """把 days 當作「交易日」來換算日曆跨度，並保證一定能覆蓋 YTD。
        原本 only days+30 個日曆天 ≈ 190 個交易日，不足以支撐 252 日與真正的 YTD。
        """
        trading_span = end - timedelta(days=int(days * 1.45) + 20)
        ytd_span = pd.Timestamp(year=end.year, month=1, day=1) - timedelta(days=12)
        return min(trading_span, pd.Timestamp(ytd_span))

    def _budget_left(self) -> bool:
        return time.time() < self._deadline

    def _fetch_chart_api(self, ticker: str, start: datetime, end: datetime) -> pd.DataFrame:
        """Yahoo v8 chart 端點：單檔請求，但行為比 yfinance 批次端點穩定，作為主力/兜底路徑。"""
        try:
            sess = self._get_session()
            self._rate_limit(self._chart_interval)
            url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
            params = {
                "period1": int(start.timestamp()),
                "period2": int(end.timestamp()),
                "interval": "1d",
                "includePrePost": "false",
            }
            resp = sess.get(url, params=params, timeout=self.timeout)
            with self._lock:
                self.fetch_stats["attempts"] += 1
            if resp.status_code != 200:
                with self._lock:
                    self.fetch_stats["failures"] += 1
                return pd.DataFrame()
            res = (resp.json().get("chart", {}).get("result") or [{}])[0]
            ts = res.get("timestamp") or []
            meta = res.get("meta") or {}
            long_name = meta.get("longName") or meta.get("shortName")
            if long_name:
                with self._lock:
                    self._name_cache[ticker] = long_name
            quote = (res.get("indicators", {}).get("quote") or [{}])[0]
            if not ts:
                with self._lock:
                    self.fetch_stats["failures"] += 1
                return pd.DataFrame()
            idx = pd.DatetimeIndex(pd.to_datetime(ts, unit="s")).normalize()
            adj = (res.get("indicators", {}).get("adjclose") or [{}])[0].get("adjclose")
            raw_close = quote.get("close")
            df = pd.DataFrame({
                "open": quote.get("open"), "high": quote.get("high"),
                "low": quote.get("low"),
                # 與 auto_adjust=True 一致：報酬/動量一律用調整後收盤
                "close": adj if adj else raw_close,
                "volume": quote.get("volume"),
            }, index=idx)
            df = self.normalize_history(df)
            with self._lock:
                self.fetch_stats["fallback_ok" if not df.empty else "failures"] += 1
            return df
        except Exception as e:
            with self._lock:
                self.fetch_stats["failures"] += 1
            logger.warning(f"chart-api {ticker} failed: {e}")
            return pd.DataFrame()

    def _parse_batch_df(self, df: pd.DataFrame, batch: List[str]) -> Dict[str, pd.DataFrame]:
        """yfinance 的回傳結構在不同版次會變（單檔是否 MultiIndex、有無 Adj Close）；
        這裡一律走 normalize_history，解析失敗就交給 chart 端點，不再靜默丢檔。
        """
        out: Dict[str, pd.DataFrame] = {}
        if df is None or df.empty:
            return out
        if isinstance(df.columns, pd.MultiIndex):
            lvl0 = [str(c) for c in df.columns.get_level_values(0)]
            for t in batch:
                if t in lvl0:
                    parsed = self.normalize_history(df[t].copy())
                    if not parsed.empty:
                        out[t] = parsed
        else:
            if len(batch) == 1:
                parsed = self.normalize_history(df.copy())
                if not parsed.empty:
                    out[batch[0]] = parsed
        return out

    def fetch_history_batch(self, tickers: List[str], days: int = 252) -> Dict[str, pd.DataFrame]:
        """抓歷史：先用 yfinance 批次端點（省請求），一旦限流/超預算就整體改用 chart 端點並行抓。

        設計理由（對應上次實測故障）：yfinance 被 Yahoo 限流時，原本會把整個時間預算
        燒在重試上，結果可用的 chart 端點一分鐘都沒跑到，SPY 也抓不到 → 整個 job 失敗。
        """
        results: Dict[str, pd.DataFrame] = {}
        uncached: List[str] = []
        for ticker in tickers:
            ck = f"{ticker}_{days}"
            if ck in self._cache:
                results[ticker] = self._cache[ck].copy()
            else:
                uncached.append(ticker)
        if not uncached:
            return results

        end = datetime.now()
        start = self._window_start(end, days)

        if self._chart_mode:
            logger.info("yfinance 此前已被限流，本輪直接使用 chart 端點")
        else:
            for i in range(0, len(uncached), self.batch_size):
                if time.time() > self._batch_deadline:
                    logger.warning("批次端點預算用盡，其餘改用 chart 端點")
                    break
                batch = uncached[i:i + self.batch_size]
                self._rate_limit()
                ok = False
                for attempt in range(self.max_retries):
                    try:
                        with self._lock:
                            self.fetch_stats["attempts"] += 1
                        df = yf.download(
                            batch, start=start, end=end,
                            progress=False, auto_adjust=True,
                            timeout=self.timeout, threads=True,
                            group_by='ticker'
                        )
                        parsed_map = self._parse_batch_df(df, batch)
                        if not parsed_map:
                            raise RuntimeError("empty/unparsable download result")
                        for t, parsed in parsed_map.items():
                            results[t] = parsed
                            self._cache[f"{t}_{days}"] = parsed.copy()
                        with self._lock:
                            self.fetch_stats["batch_ok"] += len(parsed_map)
                        ok = True
                        break
                    except Exception as e:
                        if self._is_rate_limited(e):
                            self._chart_mode = True
                            with self._lock:
                                self.fetch_stats["batch_failed"] += 1
                            logger.warning("yfinance 被限流 → 本輪全量改用 chart 端點（不再浪費重試）")
                            break
                        logger.warning(f"Batch {i//self.batch_size + 1} attempt {attempt+1}/"
                                       f"{self.max_retries} failed: {e}")
                        if attempt < self.max_retries - 1:
                            nap = min(3 * (attempt + 1), max(0.0, self._batch_deadline - time.time()))
                            if nap > 0:
                                time.sleep(nap)
                        else:
                            with self._lock:
                                self.fetch_stats["batch_failed"] += 1
                            # 關鍵：yfinance 限流時不丟例外、只回傳空表，
                            # 必須主動檢查它的錯誤簿/連續失敗次數，否則預算會被浪費在重試上
                            self._note_batch_failure()
                self._adjust_batch_size(ok)
                if self._chart_mode:
                    break

        missing = [t for t in uncached if t not in results]
        if missing:
            logger.info(f"chart 端點抓取 {len(missing)} 檔（併發 {self.workers}）")
            with ThreadPoolExecutor(max_workers=self.workers) as ex:
                futs = {}
                for t in missing:
                    if time.time() > self._deadline:
                        logger.error("時間預算耗盡，剩餘標的回報為缺失")
                        break
                    futs[ex.submit(self._fetch_chart_api, t, start, end)] = t
                for fut in as_completed(futs):
                    t = futs[fut]
                    try:
                        parsed = fut.result()
                    except Exception as e:
                        logger.warning(f"chart 執行緒 {t} 失敗: {e}")
                        parsed = pd.DataFrame()
                    if parsed is not None and not parsed.empty:
                        results[t] = parsed
                        self._cache[f"{t}_{days}"] = parsed.copy()
        return results

    def fetch_history(self, ticker: str, days: int = 252) -> pd.DataFrame:
        """單個 ticker 獲取（內部調用批量方法）"""
        return self.fetch_history_batch([ticker], days).get(ticker, pd.DataFrame())

    def fetch_info_batch(self, tickers: List[str]) -> Dict[str, Dict]:
        """批量獲取基本信息"""
        results = {}
        uncached = [t for t in tickers if t not in self._info_cache]

        for cached_ticker in [t for t in tickers if t in self._info_cache]:
            results[cached_ticker] = self._info_cache[cached_ticker].copy()

        if not uncached:
            return results

        # 名稱改由 chart 端點的 meta 順帶取得（免費、無額外請求）。原本每個 ticker 都要
        # 再打一次 yf.Ticker().info（200+ 次請求 + 限流重試），只為了拿一個顯示名稱，
        # 是整條管線最常見的時間殺手。需要完整名稱時用 --fetch-info 明確開啟。
        if getattr(self, "_want_info", False):
            def fetch_one(ticker: str):
                self._rate_limit()
                try:
                    tk = yf.Ticker(ticker)
                    info = tk.info or {}
                    return ticker, {'name': info.get('longName', info.get('shortName', ticker)),
                                    'currency': info.get('currency', 'USD')}
                except Exception as e:
                    logger.warning(f"Yahoo info {ticker} failed: {e}")
                    return ticker, {'name': ticker, 'currency': 'USD'}

            with ThreadPoolExecutor(max_workers=3) as executor:
                for fut in as_completed({executor.submit(fetch_one, t): t for t in uncached}):
                    ticker, one = fut.result()
                    results[ticker] = one
                    self._info_cache[ticker] = one
        else:
            for t in uncached:
                results[t] = {'name': getattr(self, "_name_cache", {}).get(t, t), 'currency': 'USD'}

        return results

    def fetch_info(self, ticker: str) -> Dict:
        return self.fetch_info_batch([ticker]).get(ticker, {'name': ticker, 'currency': 'USD'})


class AkShareFetcher(BasePriceFetcher):
    """AkShare - A股免費數據源（備選）"""

    name = "akshare"

    def __init__(self):
        if not HAS_AKSHARE:
            raise ImportError("akshare not installed. Run: pip install akshare")

    def _normalize_symbol(self, symbol: str) -> str:
        symbol = symbol.strip().upper()
        for suffix in ['.SS', '.SZ', '.SH', '.SHE', '.SHG']:
            symbol = symbol.replace(suffix, '')
        return symbol

    def fetch_history(self, ticker: str, days: int = 252) -> pd.DataFrame:
        symbol = self._normalize_symbol(ticker)
        end_date = datetime.now().strftime("%Y%m%d")
        start_date = (datetime.now() - timedelta(days=days + 30)).strftime("%Y%m%d")

        try:
            df = ak.stock_zh_a_hist(
                symbol=symbol, period="daily",
                start_date=start_date, end_date=end_date,
                adjust="qfq"
            )
            if not df.empty:
                df = df.rename(columns={
                    '日期': 'date', '開盤': 'open', '最高': 'high',
                    '最低': 'low', '收盤': 'close', '成交量': 'volume'
                })
                df['date'] = pd.to_datetime(df['date'])
                df = df.set_index('date')[['open', 'high', 'low', 'close', 'volume']]
                df.index = pd.to_datetime(df.index)
                return df.dropna()
        except Exception as e:
            logger.warning(f"AkShare fetch {symbol} failed: {e}")
        return pd.DataFrame()

    def fetch_info(self, ticker: str) -> Dict:
        return {'name': ticker, 'currency': 'CNY'}


class PolygonFetcher(BasePriceFetcher):
    """Polygon.io 專業數據源（需 API Key）

    注意：免費額度 5 req/min → 全 universe（200+ 檔）需 40 分鐘以上，會超過
    GitHub Actions 的 30 分鐘 job timeout。要用 Polygon 必須：升付費方案、
    或縮小 universe（--max-tickers），或把 timeout-minutes 提高。
    """

    name = "polygon"

    def __init__(self, api_key: str = None, timeout: int = 30):
        if not api_key:
            api_key = os.getenv('POLYGON_API_KEY')
        if not api_key:
            raise ValueError("Polygon API key required. Set POLYGON_API_KEY env var or pass api_key parameter.")
        self.api_key = api_key
        self.timeout = timeout
        self.base_url = "https://api.polygon.io"
        self.session = requests.Session()
        self._cache: Dict[str, pd.DataFrame] = {}
        self._last_request_time = 0
        self._min_request_interval = float(os.getenv("POLYGON_MIN_INTERVAL", "12.0"))
        self.fetch_stats = {"attempts": 0, "failures": 0, "fallback_ok": 0}
        self._deadline = time.time() + float(os.getenv("FETCH_BUDGET_SECONDS", 900))
        # 精準排程狀態
        self._request_count = 0
        self._window_start = time.time()

    def _rate_limit(self):
        """精準 12 秒排程：確保每分鐘不超過 5 次請求"""
        import time
        now = time.time()

        # 重置視窗計數器
        if now - self._window_start >= 60.0:
            self._window_start = now
            self._request_count = 0

        # 如果本視窗已用完 5 次，等待到下一個視窗
        if self._request_count >= 5:
            wait_time = 60.0 - (now - self._window_start)
            if wait_time > 0:
                logger.info(f"Polygon rate limit: waiting {wait_time:.1f}s for next minute window")
                time.sleep(wait_time)
            self._window_start = time.time()
            self._request_count = 0

        # 精確間隔控制
        elapsed = now - self._last_request_time
        if elapsed < self._min_request_interval:
            time.sleep(self._min_request_interval - elapsed)

        self._last_request_time = time.time()
        self._request_count += 1

    def _normalize_ticker(self, ticker: str) -> str:
        """Polygon 使用標準 ticker，如 SPY, AAPL, QQQ"""
        return ticker

    def fetch_history(self, ticker: str, days: int = 252) -> pd.DataFrame:
        norm = self._normalize_ticker(ticker)
        cache_key = f"{norm}_{days}"

        if cache_key in self._cache:
            return self._cache[cache_key].copy()

        end = datetime.now().strftime("%Y-%m-%d")
        start = (datetime.now() - timedelta(days=days + 30)).strftime("%Y-%m-%d")

        url = f"{self.base_url}/v2/aggs/ticker/{norm}/range/1/day/{start}/{end}"
        params = {
            'adjusted': 'true',
            'sort': 'asc',
            'limit': 50000,
            'apiKey': self.api_key
        }

        for attempt in range(3):
            try:
                self._rate_limit()
                resp = self.session.get(url, params=params, timeout=self.timeout)

                if resp.status_code == 429:
                    logger.warning(f"Polygon rate limited for {norm}, waiting...")
                    import time
                    time.sleep(30)
                    continue

                resp.raise_for_status()
                data = resp.json()

                if data.get('results'):
                    results = data['results']
                    df = pd.DataFrame(results)
                    df['date'] = pd.to_datetime(df['t'], unit='ms')
                    df = df.rename(columns={
                        'o': 'open', 'h': 'high', 'l': 'low', 'c': 'close', 'v': 'volume'
                    })
                    df = df.set_index('date')[['open', 'high', 'low', 'close', 'volume']]
                    df.index = pd.to_datetime(df.index)
                    df = df.dropna()
                    cache_key = f"{norm}_{days}"
                    self._cache[cache_key] = df.copy()
                    return df
                else:
                    logger.warning(f"Polygon no data for {norm}: {data}")
                    break

            except Exception as e:
                logger.warning(f"Polygon fetch {norm} attempt {attempt+1}/3 failed: {e}")
                if attempt < 2:
                    import time
                    time.sleep((attempt + 1) * 5)

        return pd.DataFrame()

    def fetch_info(self, ticker: str) -> Dict:
        """獲取基本信息 - 使用 Ticker Details v3"""
        norm = self._normalize_ticker(ticker)

        url = f"{self.base_url}/v3/reference/tickers/{norm}"
        params = {'apiKey': self.api_key}

        try:
            self._rate_limit()
            resp = self.session.get(url, params=params, timeout=self.timeout)
            if resp.status_code == 200:
                data = resp.json()
                if data.get('results'):
                    r = data['results']
                    return {
                        'name': r.get('name', norm),
                        'currency': r.get('currency_name', 'USD'),
                    }
        except Exception as e:
            logger.warning(f"Polygon info {norm} failed: {e}")

        return {'name': norm, 'currency': 'USD'}

    def fetch_history_batch(self, tickers: List[str], days: int = 252) -> Dict[str, pd.DataFrame]:
        """批量獲取 - 順序請求避免速率限制"""
        results = {}
        uncached = []

        for ticker in tickers:
            cache_key = f"{ticker}_{days}"
            if cache_key in self._cache:
                results[ticker] = self._cache[cache_key].copy()
            else:
                uncached.append(ticker)

        for ticker in uncached:
            hist = self.fetch_history(ticker, days)
            if not hist.empty:
                results[ticker] = hist

        return results

    def fetch_info_batch(self, tickers: List[str]) -> Dict[str, Dict]:
        results = {}
        for ticker in tickers:
            results[ticker] = self.fetch_info(ticker)
        return results


class MockFetcher(BasePriceFetcher):
    """Mock 數據源（離線測試用）：交易日頻率 + 固定種子，結果可重現"""

    name = "mock"
    def __init__(self):
        self._mock_data = {
            "SPY": {"price": 440.0, "vol": 0.012, "trend": 0.0002},
            "QQQ": {"price": 360.0, "vol": 0.015, "trend": 0.0003},
            "VTI": {"price": 220.0, "vol": 0.011, "trend": 0.0002},
            "IWM": {"price": 180.0, "vol": 0.016, "trend": -0.0001},
            "RSP": {"price": 155.0, "vol": 0.013, "trend": 0.0001},
            "SPMO": {"price": 145.0, "vol": 0.014, "trend": 0.0003},
            "SPHQ": {"price": 130.0, "vol": 0.011, "trend": 0.0002},
            "SPHB": {"price": 120.0, "vol": 0.018, "trend": 0.0001},
            "SPLV": {"price": 65.0, "vol": 0.010, "trend": -0.0001},
            "XLK": {"price": 170.0, "vol": 0.015, "trend": 0.0003},
            "XLV": {"price": 135.0, "vol": 0.011, "trend": 0.0001},
            "XLF": {"price": 38.0, "vol": 0.014, "trend": 0.0001},
            "XLY": {"price": 160.0, "vol": 0.014, "trend": 0.0002},
            "XLI": {"price": 105.0, "vol": 0.013, "trend": 0.0002},
            "HACK": {"price": 55.0, "vol": 0.018, "trend": 0.0003},
            "CIBR": {"price": 50.0, "vol": 0.017, "trend": 0.0002},
            "XBI": {"price": 85.0, "vol": 0.020, "trend": 0.0001},
            "IHF": {"price": 55.0, "vol": 0.015, "trend": 0.0001},
            "XPH": {"price": 45.0, "vol": 0.015, "trend": 0.0001},
            "IBB": {"price": 125.0, "vol": 0.017, "trend": 0.0002},
            "KRE": {"price": 45.0, "vol": 0.020, "trend": 0.0001},
            "KBE": {"price": 40.0, "vol": 0.018, "trend": 0.0001},
            "KIE": {"price": 35.0, "vol": 0.017, "trend": 0.0001},
            "GDX": {"price": 32.0, "vol": 0.022, "trend": 0.0001},
            "SIL": {"price": 30.0, "vol": 0.020, "trend": 0.0001},
            "URA": {"price": 25.0, "vol": 0.020, "trend": 0.0002},
            "REMX": {"price": 28.0, "vol": 0.020, "trend": 0.0001},
            "SOXX": {"price": 450.0, "vol": 0.018, "trend": 0.0003},
            "SMH": {"price": 240.0, "vol": 0.016, "trend": 0.0002},
        }

    def fetch_history(self, ticker: str, days: int = 252) -> pd.DataFrame:
        import zlib
        if ticker not in self._mock_data:
            self._mock_data[ticker] = {"price": 100.0, "vol": 0.015, "trend": 0.0}
        base = self._mock_data[ticker]["price"]
        vol = self._mock_data[ticker]["vol"]
        trend = self._mock_data[ticker]["trend"]
        # freq="B"：用交易日，避免把週末當成 bar（原本 freq="D" 會讓區間口徑失真）
        dates = pd.date_range(end=pd.Timestamp.now().normalize(), periods=days, freq="B")
        # hash() 受 PYTHONHASHSEED 影響，每個行程結果不同 → 改用 crc32 使測試可重現
        np.random.seed(zlib.crc32(ticker.encode("utf-8")) % 2**32)
        returns = np.random.normal(trend, vol, days)
        prices = base * np.exp(np.cumsum(returns))
        df = pd.DataFrame({
            "open": prices * (1 + np.random.normal(0, 0.001, days)),
            "high": prices * (1 + np.abs(np.random.normal(0, 0.005, days))),
            "low": prices * (1 - np.abs(np.random.normal(0, 0.005, days))),
            "close": prices,
            "volume": np.random.lognormal(10, 0.5, days).astype(int),
        }, index=dates)
        df.index.name = "date"
        return df

    def fetch_info(self, ticker: str) -> Dict:
        return {"name": ticker, "currency": "USD"}

    def fetch_history_batch(self, tickers: List[str], days: int = 252) -> Dict[str, pd.DataFrame]:
        return {t: self.fetch_history(t, days) for t in tickers}

    def fetch_info_batch(self, tickers: List[str]) -> Dict[str, Dict]:
        return {t: self.fetch_info(t) for t in tickers}


# ============================================================
# 動量計算引擎（重寫版）
# 口徑原則：
#   1) 所有標的的價格序列一律 reindex 到基準（SPY）的交易日曆，杜絕「不同日期區間互相相減」
#   2) 資料不足一律 NaN，不會被當成 0% 報酬，也不會參與排名
#   3) 排名分位在「資產類別母體」內計算，並記錄母體大小，榜單不再混池比較
#   4) 任何敘事（跌破均線、創高、量能異動）都必须有對應的計算欄位支撐
# ============================================================

class MomentumEngine:
    """動量指標計算引擎（去重、對齊、分池）"""

    def __init__(self, fetcher: BasePriceFetcher, benchmark_ticker: str = "SPY",
                 lookback_days: int = 252):
        self.fetcher = fetcher
        self.benchmark_ticker = benchmark_ticker
        self.lookback_days = lookback_days
        self._bench_hist: Optional[pd.DataFrame] = None
        dq = THRESHOLDS.get("data_quality", {}) or {}
        self.max_stale_days = int(dq.get("max_stale_calendar_days", 5))
        self.min_bars = int(dq.get("min_bars_for_ranking", 61))
        self.max_gap_sessions = int(dq.get("max_alignment_gap_sessions", 3))
        self.drop_partial = bool(dq.get("drop_partial_last_bar", True))
        self.periods = [5, 20, 60, 120]

    # ---------- 基準與視窗 ----------
    def _get_benchmark(self) -> pd.DataFrame:
        if self._bench_hist is None:
            self._bench_hist = self.fetcher.normalize_history(
                self.fetcher.get_benchmark(self.lookback_days))
        return self._bench_hist

    @staticmethod
    def _partial_bar_cutoff(hist: pd.DataFrame) -> bool:
        """最後一根 bar 是否為「尚未收盤」的盤中資料（若是應丟棄，避免污染 1 日/20 日報酬）。"""
        if hist is None or hist.empty:
            return False
        try:
            from zoneinfo import ZoneInfo
            now_et = datetime.now(ZoneInfo("America/New_York"))
        except Exception:
            return False
        last = hist.index[-1]
        if last.date() != now_et.date():
            return False
        return now_et.hour < 16 or (now_et.hour == 16 and now_et.minute < 5)

    def build_calendar(self) -> pd.DatetimeIndex:
        hist = self._get_benchmark()
        if hist is None or hist.empty:
            raise RuntimeError(f"基準 {self.benchmark_ticker} 無資料，無法建立交易日曆")
        if self.drop_partial and self._partial_bar_cutoff(hist):
            logger.warning("最後一根基準 bar 疑似盤中未收盤，已丟棄後再計算")
            hist = hist.iloc[:-1]
            self._bench_hist = hist
        return pd.DatetimeIndex(hist.index).normalize()

    # ---------- 數值工具 ----------
    @staticmethod
    def _safe_ret(a: float, b: float) -> float:
        if not is_num(a) or not is_num(b) or float(b) == 0.0:
            return float("nan")
        r = float(a) / float(b) - 1.0
        return r if np.isfinite(r) else float("nan")

    @staticmethod
    def _align_to_calendar(df: pd.DataFrame, calendar: pd.DatetimeIndex,
                           max_gap: int) -> Tuple[pd.Series, pd.Series]:
        """回傳 (對齊後收盤, 對齊後成交量)。
        收盤以 ffill(limit=max_gap) 補跨市場假日造成的短缺口；成交量缺日補 0（當日沒有成交）。
        """
        close = pd.to_numeric(df["close"], errors="coerce")
        close.index = pd.DatetimeIndex(close.index).normalize()
        close = close[~close.index.duplicated(keep="last")].sort_index()
        vol = pd.to_numeric(df.get("volume"), errors="coerce") if "volume" in df else pd.Series(dtype=float)
        if len(vol):
            vol.index = pd.DatetimeIndex(vol.index).normalize()
            vol = vol[~vol.index.duplicated(keep="last")].sort_index()
        close_al = close.reindex(calendar).ffill(limit=max_gap)
        vol_al = vol.reindex(calendar).fillna(0.0) if len(vol) else pd.Series(0.0, index=calendar)
        return close_al, vol_al

    def _calc_returns(self, close_al: pd.Series) -> Dict[int, float]:
        """區間報酬一律以「日曆位置」取值：aligned 後 iloc[-1-p] 就是 p 個交易日前。
        資料不足 → NaN（舊版回傳 0.0，會把新上市標的變成「報酬 0%」的假訊號）。
        """
        out: Dict[int, float] = {}
        for p in self.periods:
            if len(close_al) <= p:
                out[p] = float("nan")
                continue
            base = close_al.iloc[-(p + 1)]
            last = close_al.iloc[-1]
            out[p] = self._safe_ret(last, base)
        return out

    @staticmethod
    def _ytd_return(close_al: pd.Series) -> float:
        """真正的 YTD：以「last bar 年份的 1/1 之前最後一個收盤」為基準。
        舊版用視窗內第一根 bar 當基準，等於把近 9～12 個月報酬貼上 YTD 標籤。
        """
        valid = close_al.dropna()
        if valid.empty:
            return float("nan")
        last_date = valid.index[-1]
        year_start = pd.Timestamp(year=last_date.year, month=1, day=1)
        prior = valid[valid.index < year_start]
        if prior.empty:
            return float("nan")  # 視窗內沒有跨年資料 → 不自製假 YTD
        return MomentumEngine._safe_ret(valid.iloc[-1], prior.iloc[-1])

    @staticmethod
    def _price_structure(close_al: pd.Series) -> Dict[str, Any]:
        valid = close_al.dropna()
        if valid.empty:
            last = float("nan")
        else:
            last = float(valid.iloc[-1])
        res: Dict[str, Any] = {"ma_20": float("nan"), "ma_50": float("nan"),
                               "ma_200": float("nan"), "pct_vs_ma20": float("nan"),
                               "new_20d_high": False, "new_60d_high": False}
        if not is_num(last):
            return res
        for w, key in ((20, "ma_20"), (50, "ma_50"), (200, "ma_200")):
            if len(valid) >= w:
                res[key] = float(valid.tail(w).mean())
        if is_num(res["ma_20"]) and res["ma_20"] != 0:
            res["pct_vs_ma20"] = last / res["ma_20"] - 1.0
        if len(valid) >= 5:
            res["new_20d_high"] = bool(last >= valid.tail(20).max() * 0.999)
            res["new_60d_high"] = bool(last >= valid.tail(60).max() * 0.999) if len(valid) >= 60 else False
        return res

    @staticmethod
    def calculate_volume_signals(close_al: pd.Series, vol_al: pd.Series,
                                 calendar: pd.DatetimeIndex) -> Dict[str, Any]:
        """OBV / 量能 / 背離。

        修正重點：
        - OBV 趨勢改成「相對於常態換手的百分比」，原本除以 OBV 自身均值，跨標的不可比
        - 量能倍數的比較基準排除當根 bar，避免自己吃掉自己的平均
        - 缺成交量（跨市場/數據源缺值）時明確標記，不給出「放量/吸籌」結論
        """
        res = {"obv_signal": "neutral", "obv_trend_pct": float("nan"),
               "volume_spike_ratio": float("nan"), "divergence": "none", "volume_note": ""}
        if close_al is None or len(close_al) < 21:
            res["volume_note"] = "bars<21"
            return res

        close = close_al.dropna()
        if len(close) < 21:
            res["volume_note"] = "insufficient_close"
            return res

        vol = vol_al.reindex(calendar).fillna(0.0)
        recent_vol = vol.tail(60)
        avg_vol = float(recent_vol[recent_vol > 0].mean()) if (recent_vol > 0).any() else 0.0
        if avg_vol <= 0:
            res["volume_note"] = "no_volume_data"
            return res

        # 對齊後的收盤（含 ffill 的假日缺口）不會產生假 OBV：缺口日成交為 0
        direction = np.sign(close_al.diff().fillna(0.0))
        obv = (direction * vol).cumsum()
        window = obv.tail(20)
        # 以「20 個交易日的常態成交總量」為分母 → 數值代表資金流相對換手強度，可跨標的比較
        base_flow = avg_vol * 20.0
        obv_trend = float((window.iloc[-1] - window.iloc[0]) / base_flow * 100.0) if base_flow else float("nan")

        cur_vol = float(vol.iloc[-1])
        prev_vol = float(vol.iloc[-21:-1].mean()) if len(vol) > 21 else 0.0
        if cur_vol <= 0:
            res["volume_note"] = "last_bar_no_volume"
        spike = (cur_vol / prev_vol) if prev_vol > 0 else float("nan")

        price_trend = MomentumEngine._safe_ret(close_al.iloc[-1], close_al.iloc[-21])
        divergence = "none"
        if is_num(price_trend) and is_num(obv_trend):
            if price_trend > 0.02 and obv_trend < -2:
                divergence = "bearish_divergence"
            elif price_trend < -0.02 and obv_trend > 2:
                divergence = "bullish_divergence"

        spike_th = float((THRESHOLDS.get("volume_spike", {}) or {}).get("threshold", 1.5))
        spiked = is_num(spike) and spike > spike_th and cur_vol > 0
        if divergence == "bearish_divergence" and spiked:
            sig = "strong_exit"
        elif divergence == "bullish_divergence" and spiked:
            sig = "strong_accumulation"
        elif divergence == "bearish_divergence":
            sig = "weak_exit"
        elif divergence == "bullish_divergence":
            sig = "weak_accumulation"
        elif spiked:
            sig = "volume_spike"
        else:
            sig = "neutral"

        res.update({"obv_signal": sig, "obv_trend_pct": obv_trend,
                    "volume_spike_ratio": spike, "divergence": divergence})
        return res

    # ---------- 主流程 ----------
    def memberships_by_ticker(self) -> Dict[str, List[Tuple[str, str]]]:
        mem: Dict[str, List[Tuple[str, str]]] = {}
        for section_name, universe in (("assets", ASSETS_UNIVERSE),
                                       ("structure", STRUCTURE_UNIVERSE),
                                       ("thematic", THEMATIC_UNIVERSE)):
            for category, tickers in universe.items():
                for t in tickers:
                    mem.setdefault(t, []).append((section_name, category))
        return mem

    def compute_all(self, max_workers: int = 8, limit: Optional[int] = None
                    ) -> Tuple[Dict[str, Dict[str, List[MomentumMetrics]]], Dict[str, Any]]:
        """一次算完三個 section：每個 ticker 只有一份指標（去重），排名在各自母體內。

        回傳 (views, meta)，views = {section: {category: [MomentumMetrics,...]}}，
        三份 view 裡的同一檔標的是同一個物件 → 不可能出現「XLV 同時 Rank 96 與 91」。
        """
        mem = self.memberships_by_ticker()
        excluded = sorted(set(mem) & (LEVERAGED_INVERSE | EXCLUDE_FROM_RANKING))
        tickers = sorted(t for t in mem if t not in set(excluded))
        if limit and limit > 0:
            keep = tickers[:limit]
            if self.benchmark_ticker in tickers and self.benchmark_ticker not in keep:
                keep = sorted(set(keep) | {self.benchmark_ticker})
            tickers = keep

        logger.info(f"Universe: {len(tickers)} 檔（去重後）、排除 {len(excluded)} 檔（槓桿/反向/手工排除）")
        # 先抓基準：日曆是所有報酬口徑的地基。基準失敗必須在第一時間爆掉，
        # 而不是等時間預算被其他標的燒光後才發現 SPY 是空的
        calendar = self.build_calendar()
        hist_raw = self.fetcher.fetch_history_batch(tickers, days=self.lookback_days)
        hist_raw = {t: self.fetcher.normalize_history(df) for t, df in hist_raw.items()}
        info = self.fetcher.fetch_info_batch(list(hist_raw.keys())) if hasattr(self.fetcher, "fetch_info_batch") else {}

        bench_hist = self._get_benchmark()
        bench_close, _ = self._align_to_calendar(bench_hist, calendar, self.max_gap_sessions)
        bench_rets = self._calc_returns(bench_close)
        bench_ytd = self._ytd_return(bench_close)
        bench_last = calendar[-1]

        metrics: Dict[str, MomentumMetrics] = {}
        missing: List[str] = []
        off_calendar: List[str] = []
        stale: List[str] = []
        insufficient: List[str] = []

        for t in tickers:
            df = hist_raw.get(t)
            if df is None or df.empty:
                missing.append(t)
                continue
            close_al, vol_al = self._align_to_calendar(df, calendar, self.max_gap_sessions)
            if int(close_al.last_valid_index() is not None and close_al.notna().sum()) < 5:
                missing.append(t)
                continue

            src_last = df.index[-1]
            if src_last.normalize() != bench_last:
                off_calendar.append(t)
            lag_days = (bench_last - src_last.normalize()).days
            is_stale = lag_days > self.max_stale_days
            if is_stale:
                stale.append(t)

            rets = self._calc_returns(close_al)
            ytd = self._ytd_return(close_al)
            shortfalls = {str(p): (not is_num(rets[p])) for p in self.periods}
            if shortfalls.get("120") or shortfalls.get("60"):
                insufficient.append(t)

            valid_bars = int(close_al.notna().sum())
            ps = self._price_structure(close_al)
            vol_sig = self.calculate_volume_signals(close_al, vol_al, calendar)
            last_valid = close_al.last_valid_index()
            valid = close_al.dropna()

            m = MomentumMetrics(
                ticker=t,
                name=(info.get(t) or {}).get("name", t),
                price=float(valid.iloc[-1]) if len(valid) else float("nan"),
                change_1d_pct=self._safe_ret(close_al.iloc[-1], close_al.iloc[-2]),
                sparkline_60d=[float(x) for x in valid.tail(60).tolist()],
                ret_5d=rets[5], ret_20d=rets[20], ret_60d=rets[60], ret_120d=rets[120], ret_ytd=ytd,
                rel_5d=(rets[5] - bench_rets[5]) if is_num(rets[5]) and is_num(bench_rets[5]) else float("nan"),
                rel_20d=(rets[20] - bench_rets[20]) if is_num(rets[20]) and is_num(bench_rets[20]) else float("nan"),
                rel_60d=(rets[60] - bench_rets[60]) if is_num(rets[60]) and is_num(bench_rets[60]) else float("nan"),
                rel_120d=(rets[120] - bench_rets[120]) if is_num(rets[120]) and is_num(bench_rets[120]) else float("nan"),
                rel_ytd=(ytd - bench_ytd) if is_num(ytd) and is_num(bench_ytd) else float("nan"),
                last_bar_date=str(pd.Timestamp(last_valid).date()) if last_valid is not None else None,
                source_last_bar_date=str(pd.Timestamp(src_last).date()),
                bars_used=valid_bars,
                stale=is_stale,
                insufficient={k: v for k, v in shortfalls.items() if v},
                tradetime=str(pd.Timestamp(src_last)),
                asset_class=asset_class_for(mem[t]),
                memberships=[f"{s}/{c}" for s, c in mem[t]],
                **ps, **vol_sig,
            )
            m.category = mem[t][0][1]
            metrics[t] = m

        # 排名母體：依資產類別分池；stale / 資料過少 / 區間不足者不參與排名
        pools: Dict[str, List[str]] = {}
        for t, m in metrics.items():
            if m.stale or m.bars_used < self.min_bars:
                continue
            pools.setdefault(m.asset_class, []).append(t)
        pool_sizes = {k: len(v) for k, v in pools.items()}

        weights = (THRESHOLDS.get("ranking", {}) or {}).get("weights", {"20": 0.2, "60": 0.4, "120": 0.4})
        rank_pct: Dict[int, Dict[str, float]] = {}
        for p in self.periods:
            for cls, names in pools.items():
                vals = {t: metrics[t].__dict__[f"ret_{p}d"] for t in names}
                s = pd.Series({k: v for k, v in vals.items() if is_num(v)})
                if s.empty:
                    continue
                rank_pct[(p, cls)] = (s.rank(pct=True) * 100).to_dict()

        unranked = []
        for t, m in metrics.items():
            cls = m.asset_class
            m.rank_pool = cls
            m.pool_size = pool_sizes.get(cls, 0)
            r20 = rank_pct.get((20, cls), {}).get(t)
            r60 = rank_pct.get((60, cls), {}).get(t)
            r120 = rank_pct.get((120, cls), {}).get(t)
            m.rank_20d = float(r20) if r20 is not None else float("nan")
            m.rank_60d = float(r60) if r60 is not None else float("nan")
            m.rank_120d = float(r120) if r120 is not None else float("nan")
            parts = [(float(weights.get("20", .2)), m.rank_20d),
                     (float(weights.get("60", .4)), m.rank_60d),
                     (float(weights.get("120", .4)), m.rank_120d)]
            avail = [(w, r) for w, r in parts if is_num(r)]
            if avail:
                m.composite_rank = sum(w * r for w, r in avail) / sum(w for w, _ in avail)
            else:
                m.composite_rank = float("nan")
                unranked.append(t)

        # 三個 section 的 view 共用同一批物件（去重的關鍵：同一檔只有一份指標）
        views: Dict[str, Dict[str, List[MomentumMetrics]]] = {"assets": {}, "structure": {}, "thematic": {}}
        for section_name, universe in (("assets", ASSETS_UNIVERSE),
                                       ("structure", STRUCTURE_UNIVERSE),
                                       ("thematic", THEMATIC_UNIVERSE)):
            for category, cat_tickers in universe.items():
                items = [metrics[t] for t in dict.fromkeys(cat_tickers) if t in metrics]
                items.sort(key=lambda x: -(x.composite_rank if is_num(x.composite_rank) else -1.0))
                views[section_name][category] = items

        meta = {
            "metrics": metrics,
            "missing": missing,
            "excluded": excluded,
            "off_calendar": sorted(set(off_calendar)),
            "stale": sorted(set(stale)),
            "insufficient": sorted(set(insufficient)),
            "unranked": sorted(set(unranked)),
            "pool_sizes": pool_sizes,
            "bench_last_date": str(bench_last.date()),
            "bench_calendar_size": len(calendar),
            "bench_rets": bench_rets,
            "bench_ytd": bench_ytd,
            "data_source": getattr(self.fetcher, "name", type(self.fetcher).__name__),
            "fetch_stats": getattr(self.fetcher, "fetch_stats", {}),
        }
        return views, meta


# ============================================================
# Markdown 渲染器（重寫版）
# 鐵律：
#   - 絕對報酬寫「20日」，相對 SPY 一律寫「20日 vs SPY」，不再讓讀者猜
#   - 任何榜單先依 ticker 去重；標明所屬排名母體
#   - 敘述只用「已經算出來的欄位」支撐（均線、創高、量能倍數），不寫無依據的判斷
# ============================================================

def fmt_pct(x: Any, dp: int = 1, signed: bool = True, blank: str = "—") -> str:
    if not is_num(x):
        return blank
    v = float(x) * 100.0
    if round(v, dp) == 0:          # 避免「-0.0%」這種假負號
        return f"{0.0:.{dp}f}%"
    return f"{v:+.{dp}f}%" if signed else f"{v:.{dp}f}%"


def fmt_rank(x: Any, blank: str = "—") -> str:
    return f"{float(x):.0f}" if is_num(x) else blank


def fmt_raw_pct(x: Any, dp: int = 1) -> str:
    """欄位本身已是百分數（如 obv_trend_pct），不可再乘 100。"""
    return f"{float(x):+.{dp}f}%" if is_num(x) else "—"


def _disp_w(s: str) -> int:
    """等寬字體下的顯示寬度：中日韓字元算 2 格。用来對齊 code block 表格。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)


def _pad(s: str, width: int, right: bool = False) -> str:
    fill = " " * max(0, width - _disp_w(s))
    return (fill + s) if right else (s + fill)


def trend_word(x: Any, up: float = 0.005, down: float = -0.005) -> str:
    if not is_num(x):
        return "➡️ 無資料"
    if x > up:
        return "📈 上升"
    if x < down:
        return "📉 下降"
    return "➡️ 橫盤"


class DashboardRenderer:
    """儀表板 Markdown 渲染器 - 週報風格"""

    # 大類資產表的核心標的（依 section 全域查找，不再只查 assets）
    CORE_MACRO = [
        ("SPY", "標普500"), ("QQQ", "納斯達克100"), ("IWM", "羅素2000"),
        ("TLT", "長債"), ("IEF", "中債"), ("GLD", "黃金"), ("SLV", "白銀"),
        ("USO", "原油"), ("DBC", "商品指數"), ("IBIT", "比特幣"),
        ("XLK", "科技"), ("XLV", "醫療"), ("XLU", "公用事業"),
    ]

    @staticmethod
    def render_markdown(dashboard: DashboardData) -> str:
        spy = DashboardRenderer._find(dashboard, "SPY")
        L: List[str] = []

        L.append("# 📊 全市場每周簡報")
        L.extend(DashboardRenderer._render_header(dashboard, spy))

        L.append("## 🧭 一句話總結")
        L.append(DashboardRenderer._generate_summary(dashboard, spy))
        L.append("")

        L.append("## 🌍 大類資產概覽")
        L.append(DashboardRenderer._generate_macro_table(dashboard))
        L.append("")

        L.append("## 🧱 市場結構分析")
        L.append(DashboardRenderer._generate_structure(dashboard, spy))
        L.append("")

        L.append("## 🎯 重點板塊（本週強弱兩端）")
        L.append(DashboardRenderer._generate_focus_sectors(dashboard))
        L.append("")

        L.append("## 🏆 真強勢（池內 Rank ≥ 90，依 ticker 去重）")
        L.append(DashboardRenderer._generate_strong_list(dashboard))
        L.append("")

        note = DashboardRenderer._generate_strong_sectors_note(dashboard)
        if note:
            L.append(f"> **註**：{note}")
            L.append("")

        if dashboard.prev_report_date:
            L.append("## 🔄 本週變化追蹤（vs 上期）")
            L.append(DashboardRenderer._generate_changes(dashboard))
            L.append("")

        L.append("## 🔄 板塊輪動訊號")
        L.append(DashboardRenderer._generate_rotation_signals(dashboard))
        L.append("")

        L.append("## 📊 量價配合信號 (OBV + 成交量)")
        L.append(DashboardRenderer._generate_volume_signals(dashboard))
        L.append("")

        L.append("## ✅ 閱讀重點")
        L.append(DashboardRenderer._generate_reading_points(dashboard, spy))
        L.append("")

        L.append("## 👀 下周優先順序")
        L.append("```text")
        L.append(DashboardRenderer._generate_priority(dashboard, spy))
        L.append("```")
        L.append("")

        risks = DashboardRenderer._generate_risk_warnings(dashboard, spy)
        if risks:
            L.append("## ⚠️ 短期風險預警")
            L.extend(risks)
            L.append("")

        L.append("## 🔎 資料品質與口徑")
        L.append(DashboardRenderer._generate_data_quality(dashboard))
        L.append("")

        L.append("---")
        L.append("⚠️ *本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。*")
        return "\n".join(L)

    # ---------- header ----------
    @staticmethod
    def _find(dashboard: DashboardData, ticker: str) -> Optional[MomentumMetrics]:
        for m in dashboard.metrics:
            if m.ticker == ticker:
                return m
        return None

    @staticmethod
    def _ranked(dashboard: DashboardData) -> List[MomentumMetrics]:
        """去重 + 可排名 + 非排除名單"""
        return [m for m in dashboard.metrics if m.rankable and m.ticker not in CRYPTO_EXCLUDE]

    @staticmethod
    def _render_header(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> List[str]:
        L = ["## 🎯 核心信號速覽"]
        L.append(f"📅 **數據日期**：{dashboard.report_date}（基準 {BENCH_LABEL} 最後一個共同交易日）")
        L.append(f"🕐 **生成時間**：{dashboard.generated_at} (UTC)")
        L.append(f"📡 **數據源**：{dashboard.data_source}")
        pools = "、".join(f"{k}:{v}" for k, v in sorted((dashboard.pool_sizes or {}).items()))
        L.append(f"📊 **基準**：{BENCH_LABEL}｜**排名母體**：{pools or '—'}")
        if spy:
            L.append(f"📈 **大盤自身 20 日**：{trend_word(spy.ret_20d)} {fmt_pct(spy.ret_20d)}"
                     f"（60日 {fmt_pct(spy.ret_60d)}、120日 {fmt_pct(spy.ret_120d)}）")
        L.append(f"📊 **市場廣度**：{DashboardRenderer._calc_breadth(dashboard)}")
        top = DashboardRenderer._get_top_sectors(dashboard, 3)
        L.append(f"🏆 **重點關注 Top 3**：{top}")
        L.append("")
        return L

    # ---------- 一句話總結 ----------
    @staticmethod
    def _generate_summary(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> str:
        ranked = DashboardRenderer._ranked(dashboard)
        eq = [m for m in ranked if m.asset_class == "equity"]
        if not eq:
            return "本期無可用排名數據。"
        strong = sum(1 for m in eq if m.composite_rank >= 70)
        weak = sum(1 for m in eq if m.composite_rank <= 30)
        sp, wp = strong / len(eq), weak / len(eq)
        lead = sorted(eq, key=lambda x: -x.composite_rank)[:3]
        lag = sorted(eq, key=lambda x: x.composite_rank)[:3]
        tone = "偏多" if sp > wp + 0.15 else "偏空" if wp > sp + 0.15 else "中性分化"
        parts = [
            f"股票型 ETF（{len(eq)} 檔）中 **{sp*100:.0f}% 強勢**（Rank≥70）、**{wp*100:.0f}% 弱勢**（Rank≤30），"
            f"整體環境 **{tone}**。",
        ]
        if spy and is_num(spy.ret_20d):
            parts.append(f"大盤自身 20 日 {fmt_pct(spy.ret_20d)}，因此下列強度多為「相對 SPY」的板塊間差異。")
        parts.append("最強：" + "、".join(f"{m.ticker}(Rank {fmt_rank(m.composite_rank)})" for m in lead) +
                     "；最弱：" + "、".join(f"{m.ticker}(Rank {fmt_rank(m.composite_rank)})" for m in lag) + "。")
        return " ".join(parts)

    # ---------- 大類資產表 ----------
    @staticmethod
    def _generate_macro_table(dashboard: DashboardData) -> str:
        """手機窄版：只有 代碼 / 20日vsSPY / 60日vsSPY（整行 ≤ 28 顯示寬度，Discord 手機版不會折行錯位）。

        絕對報酬仍保留在 JSON/Parquet 的 ret_* 欄位；頁首也已寫過大盤自身的絕對報酬，
        所以正文只留相對強弱，避免表格太寬。
        """
        L = ["```text",
             _pad("代碼", 8) + _pad("20日vsSPY", 10, right=True) + _pad("60日vsSPY", 10, right=True),
             "-" * 28]
        for ticker, _label in DashboardRenderer.CORE_MACRO:
            m = DashboardRenderer._find(dashboard, ticker)
            if not m:
                continue
            L.append(_pad(ticker, 8) + _pad(fmt_pct(m.rel_20d), 10, right=True)
                     + _pad(fmt_pct(m.rel_60d), 10, right=True))
        L.append("```")
        L.append(f"*數值 = 同一日期區間 vs {BENCH_LABEL}；絕對報酬見 JSON/Parquet 的 ret_*。*")
        return "\n".join(L)

    # ---------- 市場結構 ----------
    @staticmethod
    def _generate_structure(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> str:
        L: List[str] = []
        iwm = DashboardRenderer._find(dashboard, "IWM")
        mags = DashboardRenderer._find(dashboard, "MAGS")
        rsp = DashboardRenderer._find(dashboard, "RSP")
        xlk = DashboardRenderer._find(dashboard, "XLK")
        xlv = DashboardRenderer._find(dashboard, "XLV")
        xli = DashboardRenderer._find(dashboard, "XLI")
        spmo = DashboardRenderer._find(dashboard, "SPMO")
        splv = DashboardRenderer._find(dashboard, "SPLV")
        ivw = DashboardRenderer._find(dashboard, "IVW")
        iwo = DashboardRenderer._find(dashboard, "IWO")

        # ① 廣度：小盤 vs 超大盤（用同一日期區間的相對差距，符號 = 前者減後者）
        L.append("### ① 市場結構與廣度（大/小盤對比）")
        if iwm and mags and is_num(iwm.rel_20d) and is_num(mags.rel_20d):
            gap = (iwm.ret_20d - mags.ret_20d) if is_num(iwm.ret_20d) and is_num(mags.ret_20d) else float("nan")
            L.append(f"- IWM（小盤）減 MAGS（超大盤）20 日差距：**{fmt_pct(gap)}**"
                     f"（IWM 自身 {fmt_pct(iwm.ret_20d)}、MAGS 自身 {fmt_pct(mags.ret_20d)}，"
                     f"兩者 vs SPY 分別 {fmt_pct(iwm.rel_20d)}／{fmt_pct(mags.rel_20d)}）")
            both_down = is_num(iwm.ret_20d) and iwm.ret_20d < 0 and is_num(mags.ret_20d) and mags.ret_20d < 0
            if is_num(gap) and gap > 0.01:
                if both_down:
                    L.append("- 解讀：⚠️ **只有相對差異，沒有絕對上漲**——小盤跌幅較小，但兩邊都在跌，"
                             "這屬於防守型輪動，不代表結構轉健康。")
                else:
                    L.append("- 解讀：✅ **廣度擴散**：小盤跑贏超大盤且絕對報酬不差，資金往更廣的股票池移動。")
            elif is_num(gap) and gap < -0.01:
                L.append("- 解讀：⚠️ **賺指數不賺錢**：權值超大盤明顯跑贏小盤，廣度在收斂，"
                         "需留意少數權重回調時的系統性風險。")
            else:
                L.append("- 解讀：➡️ **大小盤差距不大**：沒有明確的廣度偏移訊號。")
            if rsp and is_num(rsp.rel_20d):
                verdict = "等權重跑贏" if rsp.rel_20d > 0.005 else ("等權重跑輸" if rsp.rel_20d < -0.005 else "等權重大致持平")
                L.append(f"- **RSP（等權重）vs SPY**：{fmt_pct(rsp.rel_20d)}（Rank {fmt_rank(rsp.composite_rank)}，{verdict}）。")
        else:
            L.append("- 本期 IWM／MAGS 資料不足，跳過廣度判斷。")

        # ② 主結構：動態判斷誰在降溫、誰在承接（標題不再寫死）
        L.append("")
        if xlk and xlv and xli:
            trio = [("XLK", xlk), ("XLV", xlv), ("XLI", xli)]
            trio.sort(key=lambda x: -(x[1].rel_20d if is_num(x[1].rel_20d) else -99))
            leader, laggard = trio[0], trio[-1]
            state = "降溫" if is_num(laggard[1].rel_20d) and laggard[1].rel_20d < -0.02 else \
                    ("轉強" if is_num(leader[1].rel_20d) and leader[1].rel_20d > 0.02 else "持平")
            L.append(f"### ② 主結構：{leader[0]} 相對領先、{laggard[0]} {state}")
            L.append("- XLK 代表科技；XLV 代表醫療；XLI 代表工業（以下皆為 20 日 vs SPY）。")
            L.append("- 數值：" + "、".join(f"{t} {fmt_pct(m.rel_20d)}（Rank {fmt_rank(m.composite_rank)}）" for t, m in trio))

        # ③ 風格：進攻 vs 防守
        L.append("")
        L.append("### ③ 風格判斷：進攻 vs 防守")
        if spmo and splv and is_num(spmo.rel_20d) and is_num(splv.rel_20d):
            spread = spmo.ret_20d - splv.ret_20d if is_num(spmo.ret_20d) and is_num(splv.ret_20d) else spmo.rel_20d - splv.rel_20d
            L.append(f"- SPMO（動能/進攻）減 SPLV（低波/防守）20 日差距：**{fmt_pct(spread)}**"
                     f"（SPMO 自身 {fmt_pct(spmo.ret_20d)}、SPLV 自身 {fmt_pct(splv.ret_20d)}）")
            if spread > 0.02:
                L.append(f"- 解讀：🔥 **進攻風格佔優**：資金偏好高波動品種，風險偏好高。"
                         f"（SPMO 自身 {fmt_pct(spmo.ret_20d)}，需確認不是「跌得少」造成的假進攻）")
            elif spread < -0.02:
                L.append(f"- 解讀：🛡️ **防守風格佔優**：資金往低波/防禦遷移。"
                         f"注意 SPLV 自身報酬為 {fmt_pct(splv.ret_20d)}"
                         f"{'（也在跌，屬於殺估值階段的防禦，不是避險資金流入）' if splv.ret_20d < 0 else ''}")
            else:
                L.append("- 解讀：⚖️ **風格均衡**：未出現明確風格偏移。")
            rank_txt = (f"SPMO Rank {fmt_rank(spmo.composite_rank)}（動能策略仍有效）" if spmo.composite_rank >= 70
                        else f"SPMO Rank {fmt_rank(spmo.composite_rank)}（動能策略暫時失效）")
            L.append(f"- {rank_txt}")
        else:
            L.append("- 本期 SPMO／SPLV 資料不足。")

        # ④ 成長風格（修正：IVW/IWO 原本在錯誤的 category 裡查找，導致這段永遠空白）
        L.append("")
        L.append("### ④ 成長 vs 價值（IVW / IWO）")
        if ivw and iwo:
            L.append("- 數值：" + "、".join(f"{t} 20日 {fmt_pct(m.ret_20d)}（vs SPY {fmt_pct(m.rel_20d)}，Rank {fmt_rank(m.composite_rank)}）"
                                           for t, m in (("IVW", ivw), ("IWO", iwo))))
        else:
            L.append("- 本期 IVW／IWO 未取得資料。")
        return "\n".join(L)

    # ---------- 重點板塊（資料驅動，取代寫死的五段敘事）----------
    @staticmethod
    def _generate_focus_sectors(dashboard: DashboardData) -> str:
        eq = [m for m in DashboardRenderer._ranked(dashboard) if m.asset_class == "equity"]
        if not eq:
            return "本期無可用板塊排名。"
        gain = sorted(eq, key=lambda x: -(x.rel_20d if is_num(x.rel_20d) else -99))[:4]
        drop = sorted(eq, key=lambda x: (x.rel_20d if is_num(x.rel_20d) else 99))[:4]
        L: List[str] = []
        for i, m in enumerate(gain, 1):
            L.append(f"▲ {i}. **{m.ticker}**｜短 {DashboardRenderer._classify_short(m)}、"
                     f"中 {DashboardRenderer._classify_mid(m)}、中長 {DashboardRenderer._classify_long(m)}｜"
                     f"20日 {fmt_pct(m.ret_20d)}（vs SPY {fmt_pct(m.rel_20d)}）、60日 {fmt_pct(m.ret_60d)}｜"
                     f"Rank {fmt_rank(m.composite_rank)}｜動作：{DashboardRenderer._classify_action(m)}")
        L.append("")
        for i, m in enumerate(drop, 1):
            L.append(f"▼ {i}. **{m.ticker}**｜短 {DashboardRenderer._classify_short(m)}、"
                     f"中 {DashboardRenderer._classify_mid(m)}、中長 {DashboardRenderer._classify_long(m)}｜"
                     f"20日 {fmt_pct(m.ret_20d)}（vs SPY {fmt_pct(m.rel_20d)}）、60日 {fmt_pct(m.ret_60d)}｜"
                     f"Rank {fmt_rank(m.composite_rank)}｜動作：{DashboardRenderer._classify_action(m)}")
        L.append(f"*對照：{BENCH_LABEL} 自身 20 日 "
                 f"{fmt_pct((DashboardRenderer._find(dashboard, 'SPY').ret_20d if DashboardRenderer._find(dashboard, 'SPY') else float('nan')))}；"
                 "兩端都是同一日期區間的絕對值與相對值，可直接對照。*")
        return "\n".join(L)

    # ---------- 真強勢榜 ----------
    @staticmethod
    def _generate_strong_list(dashboard: DashboardData) -> str:
        seen: Dict[str, MomentumMetrics] = {}
        for m in dashboard.metrics:
            if not m.rankable or m.composite_rank < 90:
                continue
            if m.ticker in INDIVIDUAL_STOCKS:
                continue
            prev = seen.get(m.ticker)
            if prev is None or m.composite_rank > prev.composite_rank:
                seen[m.ticker] = m
        items = sorted(seen.values(), key=lambda x: -x.composite_rank)
        if not items:
            return "本期無 Rank ≥ 90 標的。"
        txt = "、".join(f"{m.ticker} ({fmt_rank(m.composite_rank)}/{m.rank_pool})" for m in items[:15])
        out = [f"🚀 {txt}{' …' if len(items) > 15 else ''}"]
        out.append(f"共 **{len(items)}** 檔達標（依 ticker 去重；括號內為池別：{'、'.join(f'{k}:{v}' for k, v in sorted((dashboard.pool_sizes or {}).items()))}）。")
        return "\n".join(out)

    @staticmethod
    def _generate_strong_sectors_note(dashboard: DashboardData) -> str:
        """只描述「哪些群組有人上榜」，不再貼上寫死的市場判斷（舊版 note 會與本週數據矛盾）。

        同一檔只歸到最貼近的那個群組（清單較短的群組優先），避免 BBH/IHI 同時出現在
        「生物醫藥」與「必需消費/醫療」兩段、把手機上的註解拉得很長。
        """
        strong = {m.ticker for m in dashboard.metrics if m.rankable and m.composite_rank >= 90}
        groups = list((THRESHOLDS.get("sector_groups", {}) or {}).values())
        groups.sort(key=lambda g: len(g.get("tickers", [])))
        remaining, hits = set(strong), []
        for info in groups:
            present = sorted(remaining & set(info.get("tickers", [])))
            if present:
                hits.append(f"{info.get('name')}（{', '.join(present)}）")
                remaining -= set(present)
        if not hits:
            return ""
        txt = "；".join(hits) + " 有標的進入強勢池。"
        if remaining:
            txt += f"（其他：{', '.join(sorted(remaining))}）"
        return txt if len(txt) <= 240 else txt[:237] + "…"

    # ---------- 輪動 ----------
    @staticmethod
    def _collect_unique(dashboard: DashboardData) -> Dict[str, MomentumMetrics]:
        return {m.ticker: m for m in dashboard.metrics}

    @staticmethod
    def _generate_rotation_signals(dashboard: DashboardData) -> str:
        rot = THRESHOLDS.get("rotation", {}) or {}
        lag_min_rank = float(rot.get("laggard_min_rank", 60))
        lag_rel20_below = float(rot.get("laggard_rel_20d_below", 0.0))
        lag_rel60_above = float(rot.get("laggard_rel_60d_above", 0.0))
        rev_rel20_above = float(rot.get("reversal_rel_20d_above", 0.02))
        rev_rel60_below = float(rot.get("reversal_rel_60d_below", 0.0))

        pool = DashboardRenderer._ranked(dashboard)
        L: List[str] = []
        laggards = sorted([m for m in pool
                           if m.composite_rank >= lag_min_rank
                           and is_num(m.rel_20d) and m.rel_20d < lag_rel20_below
                           and is_num(m.rel_60d) and m.rel_60d > lag_rel60_above],
                          key=lambda m: m.rel_20d)
        if laggards:
            L.append("### 🟡 滯漲/回調（中長期強、短線回調）")
            L.append("、".join(f"{m.ticker}({fmt_pct(m.rel_20d)})" for m in laggards[:10]))
        reversal = sorted([m for m in pool
                           if is_num(m.rel_20d) and m.rel_20d > rev_rel20_above
                           and is_num(m.rel_60d) and m.rel_60d < rev_rel60_below],
                          key=lambda m: -m.rel_20d)
        if reversal:
            L.append("")
            L.append("### 🔄 反轉候選（短線轉強、中線仍弱）")
            L.append("、".join(f"{m.ticker}({fmt_pct(m.rel_20d)})" for m in reversal[:10]))
        if not L:
            return "本期無符合閾值的輪動標的。"
        L.append("")
        L.append(f"*閾值來自 thresholds.yaml：滯漲 Rank≥{lag_min_rank:.0f} 且 20日vsSPY<{lag_rel20_below*100:.0f}% 且 60日vsSPY>{lag_rel60_above*100:.0f}%；"
                 f"反轉 20日vsSPY>{rev_rel20_above*100:.0f}% 且 60日vsSPY<{rev_rel60_below*100:.0f}%。*")
        return "\n".join(L)

    # ---------- 量價 ----------
    @staticmethod
    def _generate_volume_signals(dashboard: DashboardData) -> str:
        pool = [m for m in dashboard.metrics
                if m.ticker not in INDIVIDUAL_STOCKS and m.ticker not in CRYPTO_EXCLUDE and not m.stale]
        L: List[str] = []
        groups = [
            ("### 🟢 量價配合吸籌（OBV 吸籌 + 20日 vs SPY 為正）",
             [m for m in pool if m.obv_signal in ("strong_accumulation", "weak_accumulation") and is_num(m.rel_20d) and m.rel_20d > 0]),
            ("### 🔴 量價配合派發（OBV 轉弱 + 20日 vs SPY 為負）",
             [m for m in pool if m.obv_signal in ("strong_exit", "weak_exit") and is_num(m.rel_20d) and m.rel_20d < 0]),
            ("### 🔴 背離警示（20 日價格正、OBV 負）",
             [m for m in pool if m.divergence == "bearish_divergence"]),
            ("### 🟢 背離候選（20 日價格負、OBV 正）",
             [m for m in pool if m.divergence == "bullish_divergence"]),
            ("### 🟡 放量（單日量 > 20 日均量 × 閾值）",
             [m for m in pool if is_num(m.volume_spike_ratio) and m.volume_spike_ratio >
              float((THRESHOLDS.get("volume_spike", {}) or {}).get("threshold", 1.5))]),
        ]
        obv_min = float((THRESHOLDS.get("obv_strong_trend", {}) or {}).get("min_abs_trend_pct", 5.0))
        groups.append((f"### 📈 OBV 強趨勢（|換手相對強度| > {obv_min:.0f}%）",
                       sorted([m for m in pool if is_num(m.obv_trend_pct) and abs(m.obv_trend_pct) > obv_min],
                              key=lambda m: -abs(m.obv_trend_pct))))
        for title, items in groups:
            if items:
                L.append(title)
                L.append("、".join(f"{m.ticker}({fmt_raw_pct(m.obv_trend_pct, 0)})" if "OBV" in title else m.ticker
                                   for m in items[:10]))
                L.append("")
        if not L:
            return "無顯著量價信號"
        L.append(f"*OBV 趨勢以「相對 20 日常態換手的百分比」表示，已可跨標的比較；缺成交量的標的會被標記而非猜測。*")
        return "\n".join(L).rstrip()

    # ---------- 閱讀重點 ----------
    @staticmethod
    def _generate_reading_points(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> str:
        L: List[str] = []
        spmo = DashboardRenderer._find(dashboard, "SPMO")
        splv = DashboardRenderer._find(dashboard, "SPLV")
        if spmo and splv and is_num(spmo.rel_20d) and is_num(splv.rel_20d):
            spread = spmo.rel_20d - splv.rel_20d
            if spread > 0.02:
                L.append("- 🚀 **進攻風格佔優**：高 Beta 受青睞，但先確認大盤自身報酬為正再追價。")
            elif spread < -0.02:
                if is_num(splv.ret_20d) and splv.ret_20d > 0:
                    L.append(f"- ⚠️ **防守風格佔優**：SPLV 自身 {fmt_pct(splv.ret_20d)} 為正 → "
                             "是真正的資金回防，進攻品種承受壓力。")
                else:
                    L.append(f"- ⚠️ **防守風格佔優**：但 SPLV 自身 {fmt_pct(splv.ret_20d)}，"
                             "防守品種也在跌 → 這是普遍回調中的相對抗跌，不是避險資金流入。")
            else:
                L.append("- ⚖️ **風格均衡**：沒有明確的風格偏移，板塊內差異比風格更值得看。")
        if spy and is_num(spy.ret_20d):
            if spy.ret_20d < -0.03:
                L.append(f"- 📉 **大盤自身 20 日 {fmt_pct(spy.ret_20d)}**：本期所有「vs SPY」正值只代表跌得少／漲得少，不等於賺錢效應。")
            elif spy.ret_20d > 0.03:
                L.append(f"- 📈 **大盤自身 20 日 {fmt_pct(spy.ret_20d)}**：順風環境，相對強度差異可直接對應絕對報酬差異。")
        L.append("- **先看結構再看板塊**：廣度／風格決定環境，板塊 Rank 決定位置。")
        L.append("- **短線弱 + 中線強**：主線未壞，但位置不佳，等回調或重新轉強。")
        L.append("- **短中期同步強**：優先度最高；債券/商品/crypto 的強勢只反映資產配置，不是板塊輪動。")
        return "\n".join(L)

    # ---------- 優先順序 ----------
    @staticmethod
    def _generate_priority(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> str:
        pool = DashboardRenderer._ranked(dashboard)
        if not pool:
            return "先看結構：本期無可用排名"
        strong_min = float((THRESHOLDS.get("strong_sector", {}) or {}).get("min_composite_rank", 85))
        wait = THRESHOLDS.get("wait_pullback", {}) or {}
        avoid = THRESHOLDS.get("avoid", {}) or {}

        def dedupe(seq):
            return list(dict.fromkeys(m.ticker for m in seq))

        eq = [m for m in pool if m.asset_class == "equity"]
        safe = [m for m in pool if m.asset_class in ("bond", "commodity", "crypto")]

        strong_eq = sorted([m for m in eq if m.composite_rank >= strong_min and m.divergence != "bearish_divergence"],
                           key=lambda x: -x.composite_rank)
        wait_eq = sorted([m for m in eq
                          if m.composite_rank >= float(wait.get("min_composite_rank", 70))
                          and is_num(m.rel_20d) and m.rel_20d < float(wait.get("max_rel_20d", 0))
                          and is_num(m.rel_60d) and m.rel_60d > float(wait.get("min_rel_60d", 0))],
                         key=lambda x: -x.composite_rank)
        avoid_eq = sorted([m for m in eq
                           if m.composite_rank <= float(avoid.get("max_composite_rank", 40))
                           and is_num(m.rel_20d) and m.rel_20d < float(avoid.get("max_rel_20d", 0))],
                          key=lambda x: x.composite_rank)
        out = ["先看結構：廣度 / 小盤 / 風格是否續強",
               f"優先留意（股票池）：{'、'.join(dedupe(strong_eq)[:5]) or '—'}",
               f"等回調（股票池）：{'、'.join(dedupe(wait_eq)[:5]) or '—'}",
               f"暫回避（股票池）：{'、'.join(dedupe(avoid_eq)[:5]) or '—'}"]
        if safe:
            top_safe = sorted(safe, key=lambda x: -x.composite_rank)[:4]
            out.append(f"非股票池強勢（僅作資產配置參考）："
                       + "、".join(f"{m.ticker}({m.asset_class})" for m in top_safe))
        div = [m for m in strong_eq[:5] if m.divergence == "bearish_divergence"]
        if div:
            out.append(f"註：{'、'.join(m.ticker for m in div)} 已出現量價背離，僅適合持有、不宜追高")
        return "\n".join(out)

    # ---------- 風險預警（敘事必須有數據欄位支撐）----------
    @staticmethod
    def _generate_risk_warnings(dashboard: DashboardData, spy: Optional[MomentumMetrics]) -> List[str]:
        out: List[str] = []
        pool = [m for m in DashboardRenderer._ranked(dashboard) if m.asset_class == "equity"]
        rw = THRESHOLDS.get("risk_warnings", {}) or {}

        def rng(vals, dp: int = 0) -> str:
            """min==max（四捨五入後）時只印一個值，避免「+12%~+12%」這種噪音"""
            lo, hi = fmt_pct(min(vals), dp), fmt_pct(max(vals), dp)
            return lo if lo == hi else f"{lo}~{hi}"

        weak = sorted([m for m in pool if is_num(m.rel_20d) and m.rel_20d <= float(rw.get("short_term_weak_threshold", -0.10))],
                      key=lambda m: m.rel_20d)
        if weak:
            shown = weak[:5]
            below_ma = [m for m in shown if is_num(m.pct_vs_ma20) and m.pct_vs_ma20 < 0]
            ma_txt = f"其中 {len(below_ma)} 檔收盤低於 20 日均線" if below_ma else "均未跌破 20 日均線"
            out.append(f"**{'、'.join(m.ticker for m in shown)}**：20 日 vs SPY "
                       f"{rng([m.rel_20d for m in shown])}，{ma_txt}")
            for m in shown[:3]:
                out.append(f"- {m.ticker}：自身 20 日 {fmt_pct(m.ret_20d)}、60 日 {fmt_pct(m.ret_60d)}、"
                           f"收盤 vs 20日均線 {fmt_pct(m.pct_vs_ma20)}、50日均線 {fmt_pct((m.price/m.ma_50-1) if is_num(m.ma_50) and m.ma_50 else float('nan'))}")

        chase = sorted([m for m in pool
                        if is_num(m.rel_20d) and m.rel_20d >= float(rw.get("short_term_chase_threshold", 0.10))
                        and is_num(m.rel_60d) and m.rel_60d < float(rw.get("medium_term_negative_threshold", 0))],
                       key=lambda m: -m.rel_20d)
        if chase:
            shown = chase[:5]
            out.append(f"**{'、'.join(m.ticker for m in shown)}**：20 日 vs SPY {rng([m.rel_20d for m in shown])}，"
                       f"但 60 日 vs SPY 仍為負 → 追高風險（反彈尚未改變中期結構）")

        divv = sorted([m for m in pool
                       if m.divergence == "bearish_divergence" and is_num(m.volume_spike_ratio)
                       and m.volume_spike_ratio > float(rw.get("obv_divergence_volume_spike", 1.5))],
                      key=lambda m: -m.composite_rank)
        if divv:
            shown = divv[:5]
            hh = [m.ticker for m in shown if m.new_20d_high]
            fact = f"其中 {'、'.join(hh)} 處於 20 日收盤高點" if hh else "皆非 20 日收盤高點（背離但不等於創高出貨）"
            out.append(f"**{'、'.join(m.ticker for m in shown)}**：20 日價格正而 OBV 負、且單日放量 → 獲利了結警戒；{fact}")
        return out

    # ---------- WoW ----------
    @staticmethod
    def _generate_changes(dashboard: DashboardData) -> str:
        wow = dashboard.wow or {}
        if not wow:
            return f"*(找不到上期報告 {dashboard.prev_report_date} 的數據，無法對比)*"
        L = [f"- 上期日期：{dashboard.prev_report_date}｜本期：{dashboard.report_date}"]
        for key, label in (("entered_strong", "🆕 新進入強勢池"),
                           ("dropped_strong", "📤 退出強勢池"),
                           ("big_up", "⬆️ Rank 大幅上升"),
                           ("big_down", "⬇️ Rank 大幅下降")):
            items = wow.get(key) or []
            if items:
                if key in ("big_up", "big_down"):
                    L.append(f"- {label}：" + "、".join(f"{d['ticker']}({d['from']:.0f}→{d['to']:.0f}, {d['delta']:+.0f})" for d in items[:8]))
                else:
                    L.append(f"- {label}：" + "、".join(items[:12]))
        if wow.get("breadth_delta") is not None:
            L.append(f"- 廣度變化：本期強勢占比 {wow.get('strong_pct_now', 0):.0f}%（上期 {wow.get('strong_pct_prev', 0):.0f}%，"
                     f"{wow['breadth_delta']:+.0f} 個百分點）")
        L.append(f"- 說明：兩期母體略有差異（{wow.get('common_count', 0)} 檔可比），Rank 為池內分位，"
                 "絕對報酬的對比請以 ret_20d 為準。")
        if wow.get("prev_date") and wow.get("prev_date") == dashboard.report_date:
            L.append("- ⚠️ 上期與本期是**同一個數據日**（同資料重複生成），下面的進出榜僅反映母體/抓取差異，不是市場變化。")
        common = wow.get("common_count", 0) or 0
        now_total = wow.get("now_total", 0) or 0
        if now_total and common < now_total * 0.6:
            L.append(f"- ⚠️ 可比標的只有 {common}/{now_total} 檔（上期 {wow.get('prev_total')} 檔），"
                     "進出榜可能來自兩期抓取範圍不同，解讀要保守。")
        return "\n".join(L)

    # ---------- 資料品質 ----------
    @staticmethod
    def _generate_data_quality(dashboard: DashboardData) -> str:
        L: List[str] = []
        L.append(f"- 數據日期以基準 {BENCH_LABEL} 最後一根 **已收盤** 日 bar 為準（{dashboard.report_date}）；"
                 f"共用日曆 {dashboard.bench_calendar_size} 個交易日，所有標的皆 reindex 到同一日曆後再算報酬。")
        if dashboard.off_calendar_tickers:
            L.append(f"- ⚠️ **最後成交日不同於基準**（已用最多 {MAX_GAP_LABEL} 個交易日的carry-forward 對齊）："
                     f"{', '.join(dashboard.off_calendar_tickers[:20])}"
                     f"{'…' if len(dashboard.off_calendar_tickers) > 20 else ''}")
        if dashboard.stale_tickers:
            L.append(f"- ⚠️ **價格落後超過閾值，未參與排名**：{', '.join(dashboard.stale_tickers[:20]) or '—'}")
        if dashboard.insufficient_tickers:
            L.append(f"- ⚠️ **區間資料不足（該區間以 NaN 處理，未當成 0%）**："
                     f"{', '.join(dashboard.insufficient_tickers[:20])}{'…' if len(dashboard.insufficient_tickers) > 20 else ''}")
        if dashboard.unranked_tickers:
            L.append(f"- 未排名：{', '.join(dashboard.unranked_tickers[:20])}")
        if dashboard.excluded_tickers:
            L.append(f"- 已排除（槓桿/反向/手工名單）：{', '.join(dashboard.excluded_tickers)}")
        if dashboard.missing_tickers:
            L.append(f"- ❌ **本次抓不到資料**：{', '.join(dashboard.missing_tickers)}"
                     "（退市/停牌/代碼失效/數據源限流）")
        fs = dashboard.fetch_stats or {}
        if fs:
            L.append(f"- 抓取統計：請求 {fs.get('attempts', 0)} 次、失敗 {fs.get('failures', 0)} 次、"
                     f"chart 端點兜底成功 {fs.get('fallback_ok', 0)} 次")
        L.append(f"- 標的總數（去重）：{len(dashboard.metrics)} 檔；"
                 f"池別：{'、'.join(f'{k}:{v}' for k, v in sorted((dashboard.pool_sizes or {}).items()))}")
        return "\n".join(L)

    # ---------- 分類（詞彙與 _classify_action 一致）----------
    @staticmethod
    def _classify_short(item: MomentumMetrics) -> str:
        rel5 = item.rel_5d
        st = THRESHOLDS.get("short_term", {}) or {}
        if not is_num(rel5):
            return "資料不足"
        if rel5 >= st.get("strong", 0.03):
            return "轉強"
        if rel5 >= st.get("moderate", 0.01):
            return "輪入"
        if rel5 > st.get("neutral", -0.02):
            return "整理"
        return "轉弱"

    @staticmethod
    def _classify_mid(item: MomentumMetrics) -> str:
        rel20 = item.rel_20d
        mt = THRESHOLDS.get("medium_term", {}) or {}
        if not is_num(rel20):
            return "資料不足"
        if rel20 >= mt.get("strong", 0.05):
            return "轉強"
        if rel20 >= mt.get("moderate", 0.01):
            return "輪入"
        if rel20 > mt.get("neutral", -0.02):
            return "整理"
        return "轉弱"

    @staticmethod
    def _classify_long(item: MomentumMetrics) -> str:
        rel60 = item.rel_60d
        lt = THRESHOLDS.get("long_term", {}) or {}
        if not is_num(rel60):
            return "資料不足"
        if rel60 >= lt.get("strong", 0.15):
            return "強勢"
        if rel60 >= lt.get("moderate", 0.03):
            return "改善"
        if rel60 > lt.get("neutral", -0.05):
            return "中性偏弱"
        return "弱勢"

    @staticmethod
    def _classify_action(item: MomentumMetrics) -> str:
        """動作建議：短線用 rel_5d、中線用 rel_20d、中長期用 rel_60d。
        舊版把 mid 的詞彙拿去比對 long 的詞彙（轉強 vs 強勢），所有規則都不會命中。
        """
        short = DashboardRenderer._classify_short(item)
        mid = DashboardRenderer._classify_mid(item)
        long_ = DashboardRenderer._classify_long(item)
        if "資料不足" in (short, mid, long_):
            return "觀望（數據不足）"
        if mid in ("轉強", "輪入") and long_ in ("強勢", "改善"):
            if short in ("轉弱",):
                return "主線未壞，等回測支撐再介入"
            return "可留意（短中同步強）"
        if mid in ("轉弱",) and long_ in ("弱勢", "中性偏弱"):
            return "暫回避"
        if mid in ("轉弱", "整理") and long_ in ("強勢", "改善"):
            return "不追高，等回調或重新轉強"
        if short in ("轉強", "輪入") and long_ in ("中性偏弱", "弱勢"):
            return "觀察是否補漲（尚未確認中期）"
        return "觀察"

    @staticmethod
    def _calc_breadth(dashboard: DashboardData) -> str:
        """市場廣度：只算股票池、依 ticker 去重，分母明確。"""
        eq = [m for m in dashboard.metrics if m.asset_class == "equity" and m.rankable]
        if not eq:
            return "無數據"
        up = sum(1 for m in eq if is_num(m.rel_20d) and m.rel_20d > 0)
        down = sum(1 for m in eq if is_num(m.rel_20d) and m.rel_20d < 0)
        flat = len(eq) - up - down
        total = len(eq)
        return (f"股票池 {total} 檔中，20日 vs SPY 上漲 {up} ({up/total*100:.0f}%)、"
                f"下跌 {down} ({down/total*100:.0f}%)"
                + (f"、持平/無資料 {flat}" if flat else "")
                + f"（已去重，不含債券/商品/crypto/槓桿型）")

    @staticmethod
    def _get_top_sectors(dashboard: DashboardData, n: int = 3) -> str:
        pool = [m for m in dashboard.metrics if m.asset_class == "equity" and m.rankable
                and m.ticker not in INDIVIDUAL_STOCKS]
        top = sorted(pool, key=lambda x: -x.composite_rank)[:n]
        return "、".join(f"{m.ticker} (Rank {fmt_rank(m.composite_rank)})" for m in top) or "—"

    @staticmethod
    def _get_volume_icon(m: MomentumMetrics) -> str:
        if m.obv_signal in ("strong_accumulation", "weak_accumulation"):
            return "🟢 吸籌"
        if m.obv_signal in ("strong_exit", "weak_exit"):
            return "🔴 派發"
        if m.obv_signal == "volume_spike":
            return "🟡 放量"
        if m.divergence == "bearish_divergence":
            return "⚠️ 背離(熊)"
        if m.divergence == "bullish_divergence":
            return "🔍 背離(牛)"
        return "⚪ 正常"


# ============================================================
# 期別對比（Week-over-Week）
# ============================================================

BENCH_LABEL = "SPY"
MAX_GAP_LABEL = str((THRESHOLDS.get("data_quality", {}) or {}).get("max_alignment_gap_sessions", 3))


def load_prev_report(path: str) -> Optional[Dict[str, Any]]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict) or "metrics" not in data:
            logger.warning(f"上期報告格式不符（缺少 metrics 欄位），跳過 WoW：{path}")
            return None
        return data
    except Exception as e:
        logger.warning(f"讀取上期報告失敗：{e}")
        return None


def find_prev_json(history_dir: str, exclude_ts: str) -> Optional[str]:
    p = Path(history_dir)
    if not p.is_dir():
        return None
    cands = sorted([f for f in p.glob("momentum_dashboard_*.json") if exclude_ts not in f.name])
    return str(cands[-1]) if cands else None


def week_over_week(dashboard: DashboardData, prev: Dict[str, Any]) -> Dict[str, Any]:
    """與上期對比：進出強勢池、Rank 大幅變動、強勢占比變化。

    注意：Rank 是「池內分位」，兩期母體不同時會有位移，因此這裡同時回報可比檔數，
    絕對強弱的比較請以 ret_20d 為準。
    """
    prev_metrics = {m.get("ticker"): m for m in (prev.get("metrics") or []) if m.get("ticker")}
    now_metrics = {m.ticker: m for m in dashboard.metrics}
    common = set(prev_metrics) & set(now_metrics)

    def _rank_of(m: Any) -> float:
        """本期是 MomentumMetrics 物件、上期是 JSON 字典，兩者都要能取值。"""
        c = m.composite_rank if isinstance(m, MomentumMetrics) else m.get("composite_rank")
        return float(c) if isinstance(c, (int, float)) and np.isfinite(c) else float("nan")

    def strong_set(mp: Dict[str, Any]) -> set:
        return {t for t, m in mp.items() if is_num(_rank_of(m)) and _rank_of(m) >= 90}

    now_strong, prev_strong = strong_set(now_metrics), strong_set(prev_metrics)

    deltas = []
    for t in common:
        a, b = now_metrics[t].composite_rank, prev_metrics[t].get("composite_rank")
        if not is_num(a):
            continue
        if not isinstance(b, (int, float)) or not np.isfinite(b):
            continue
        deltas.append({"ticker": t, "from": float(b), "to": float(a), "delta": float(a) - float(b)})

    moves = sorted(deltas, key=lambda d: d["delta"])
    wow = {
        "entered_strong": sorted(now_strong - prev_strong),
        "dropped_strong": sorted(prev_strong - now_strong),
        "prev_total": len(prev_metrics),
        "now_total": len(now_metrics),
        "prev_date": prev.get("report_date") or prev.get("bench_last_date"),
        "big_up": [{"ticker": d["ticker"], "from": d["from"], "to": d["to"], "delta": d["delta"]}
                   for d in reversed(moves[-8:]) if d["delta"] > 5],
        "big_down": [{"ticker": d["ticker"], "from": d["from"], "to": d["to"], "delta": d["delta"]}
                     for d in moves[:8] if d["delta"] < -5],
        "common_count": len(common),
    }

    def strong_ratio(mp):
        vals = [_rank_of(m) for m in mp.values()]
        vals = [v for v in vals if is_num(v)]
        if not vals:
            return None
        return sum(1 for v in vals if v >= 70) / len(vals) * 100.0

    sn, sp = strong_ratio(now_metrics), strong_ratio(prev_metrics)
    if sn is not None:
        wow["strong_pct_now"] = sn
    if sp is not None:
        wow["strong_pct_prev"] = sp
    if sn is not None and sp is not None:
        wow["breadth_delta"] = sn - sp
    return wow


# ============================================================
# 主流程入口
# ============================================================

def _rows_for_parquet(dashboard: DashboardData) -> pd.DataFrame:
    rows = [m.to_row() for m in dashboard.metrics]
    cols = ["ticker", "name", "price", "change_1d_pct", "sparkline_60d",
            "rank_20d", "rank_60d", "rank_120d", "composite_rank",
            "rel_5d", "rel_20d", "rel_60d", "rel_120d", "rel_ytd",
            "ret_20d", "ret_60d", "asset_class", "rank_pool", "pool_size",
            "last_bar_date", "source_last_bar_date", "bars_used", "stale",
            "memberships", "tradetime"]
    return pd.DataFrame(rows, columns=cols)


def run_dashboard(
    output_dir: str = "output",
    max_workers: int = 8,
    fetcher_type: str = "yahoo",
    api_key: str = None,
    limit_tickers: Optional[int] = None,
    prev_json: Optional[str] = None,
    history_dir: Optional[str] = None,
    lookback_days: int = 252,
    min_coverage: float = 0.6,
    fetch_info: bool = False,
) -> DashboardData:
    """執行完整儀表板生成流程。

    品質閘門：抓到資料的標的少於 min_coverage × universe 時直接 raise，
    避免「半個市場的週報」被當成完整週報推送到 Discord。
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    def _create_fetcher(ftype: str, key: str = None):
        try:
            if ftype == "yahoo":
                return YahooFinanceFetcher()
            if ftype == "akshare":
                return AkShareFetcher()
            if ftype == "polygon":
                return PolygonFetcher(api_key=key or os.getenv("POLYGON_API_KEY"))
            if ftype == "mock":
                return MockFetcher()
            raise ValueError(f"Unknown fetcher: {ftype}")
        except Exception as e:
            logger.warning(f"Failed to create {ftype} fetcher: {e}")
            return None

    fetcher = None
    actual_type = fetcher_type
    if fetcher_type == "auto":
        fetcher = _create_fetcher("polygon", api_key)
        if fetcher is not None:
            actual_type = "polygon"
        else:
            fetcher = _create_fetcher("yahoo")
            actual_type = "yahoo"
    else:
        fetcher = _create_fetcher(fetcher_type, api_key)

    if fetcher is None:
        raise RuntimeError("所有數據源都無法初始化（檢查 yfinance 安裝或 POLYGON_API_KEY）")
    if fetch_info:
        try:
            fetcher._want_info = True
        except Exception:
            pass

    logger.info(f"Using data source: {actual_type}")
    engine = MomentumEngine(fetcher, benchmark_ticker=BENCH_LABEL, lookback_days=lookback_days)

    views, meta = engine.compute_all(max_workers=max_workers, limit=limit_ticker_placeholder(limit_tickers))
    metrics_list = sorted(meta["metrics"].values(),
                          key=lambda m: (-(m.composite_rank if is_num(m.composite_rank) else -1.0)))

    if not meta["metrics"]:
        raise RuntimeError("未取得任何標的資料（數據源可能被限流或全部解析失敗），本週報告中止")
    universe_n = len(get_all_tickers())
    coverage = len(meta["metrics"]) / max(1, universe_n)
    if coverage < min_coverage:
        raise RuntimeError(
            f"資料覆蓋率 {coverage*100:.0f}% 低於門檻 {min_coverage*100:.0f}%"
            f"（{len(meta['metrics'])}/{universe_n}），缺席 {len(meta['missing'])} 檔 → 中止，避免推送殘缺週報")

    spy = meta["metrics"].get(BENCH_LABEL)
    if spy is None:
        raise RuntimeError(f"基準 {BENCH_LABEL} 未取得資料，所有 rel_* 口徑失效 → 中止")

    fs = meta.get("fetch_stats", {}) or {}
    src_label = meta["data_source"]
    if fs.get("fallback_ok"):
        src_label += f"（批次端點 + chart 端點兜底 {fs['fallback_ok']} 檔）"

    dashboard = DashboardData(
        generated_at=datetime.now(timezone.utc).isoformat(),
        report_date=meta["bench_last_date"],          # 資料日期 = 基準最後交易日
        assets=views["assets"],
        structure=views["structure"],
        thematic=views["thematic"],
        spy_benchmark=spy,
        metrics=metrics_list,
        data_source=src_label,
        bench_last_date=meta["bench_last_date"],
        bench_calendar_size=meta["bench_calendar_size"],
        pool_sizes=meta["pool_sizes"],
        missing_tickers=sorted(meta["missing"]),
        excluded_tickers=meta["excluded"],
        off_calendar_tickers=meta["off_calendar"],
        stale_tickers=meta["stale"],
        insufficient_tickers=meta["insufficient"],
        unranked_tickers=meta["unranked"],
        fetch_stats=meta.get("fetch_stats", {}),
    )

    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    # 上期對比：優先用 --prev-json，其次掃 history 目錄
    prev_path = prev_json or (find_prev_json(history_dir, ts) if history_dir else None)
    if prev_path:
        prev = load_prev_report(prev_path)
        if prev:
            dashboard.prev_report_date = prev.get("report_date") or prev.get("bench_last_date")
            dashboard.wow = week_over_week(dashboard, prev)
            logger.info(f"WoW 對比基準：{dashboard.prev_report_date}（{prev_path}）")

    base = Path(output_dir) / f"momentum_dashboard_{ts}"
    with open(f"{base}.json", "w", encoding="utf-8") as f:
        f.write(dashboard.to_json())
    md = DashboardRenderer.render_markdown(dashboard)
    with open(f"{base}.md", "w", encoding="utf-8") as f:
        f.write(md)
    try:
        _rows_for_parquet(dashboard).to_parquet(f"{base}.parquet", index=False)
    except Exception as e:
        logger.warning(f"Parquet 輸出失敗（不影響週報）：{e}")

    # latest 別名：用檔案副本而非 symlink，Windows/Actions 兩邊都可用
    for ext in (".json", ".md", ".parquet"):
        src = Path(f"{base}{ext}")
        if src.exists():
            try:
                shutil.copyfile(src, Path(output_dir) / f"momentum_dashboard_latest{ext}")
            except Exception as e:
                logger.warning(f"latest 別名失敗 {ext}: {e}")

    logger.info(f"Dashboard generated: {base}.json/.md/.parquet")
    logger.info(f"標的（去重）: {len(metrics_list)}｜池別: {meta['pool_sizes']}"
                f"｜缺失 {len(meta['missing'])}｜跨日曆 {len(meta['off_calendar'])}｜落後 {len(meta['stale'])}")
    return dashboard


def limit_ticker_placeholder(n: Optional[int]) -> Optional[int]:
    """讓 --limit-tickers 的語意明確：只做 smoke test，不影響正式排名（母體會變小）。"""
    if n and n > 0:
        logger.warning(f"--limit-tickers={n} 只套用前 {n} 檔，排名母體隨之縮小，結果僅供測試，不可作為正式週報")
        return n
    return None


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Market Momentum Dashboard Generator")
    parser.add_argument("--output-dir", default="output", help="Output directory")
    parser.add_argument("--max-workers", type=int, default=8,
                        help="併發 worker 數（僅用於無批次端點的 fetcher 與資料抓取）")
    parser.add_argument("--fetcher", choices=["yahoo", "akshare", "polygon", "mock", "auto"],
                        default="yahoo", help="數據源；auto = 有 POLYGON_API_KEY 就用 Polygon，否則 Yahoo")
    parser.add_argument("--api-key", help="Polygon API key（或設 POLYGON_API_KEY env）")
    parser.add_argument("--lookback-days", type=int, default=252,
                        help="回溯交易日數（換算日曆跨度時已乘 1.45，保證 250 日與 YTD 都夠）")
    parser.add_argument("--prev-json", help="上期 JSON 路徑，提供後輸出 WoW 變化追蹤")
    parser.add_argument("--history-dir", help="歷史 JSON 目錄，自動取最近一期作為上期")
    parser.add_argument("--limit-tickers", type=int, default=0, help="除錯用：只跑前 N 檔")
    parser.add_argument("--min-coverage", type=float, default=0.6,
                        help="資料覆蓋率門檻，低於此值直接失敗（讓 cron/Actions 報警而不是發殘缺週報）")
    parser.add_argument("--fetch-info", action="store_true",
                        help="額外抓取每個標的的完整名稱（多 200+ 次請求，容易被限流；預設用 chart meta）")
    args = parser.parse_args()

    run_dashboard(
        output_dir=args.output_dir,
        max_workers=args.max_workers,
        fetcher_type=args.fetcher,
        api_key=args.api_key,
        limit_tickers=args.limit_tickers or None,
        prev_json=args.prev_json,
        history_dir=args.history_dir,
        lookback_days=args.lookback_days,
        min_coverage=args.min_coverage,
        fetch_info=args.fetch_info,
    )


if __name__ == "__main__":
    main()
