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
    "Emerging Markets": ["EEM", "VWO", "EWT", "EWS", "EIDO", "EZA", "EWM", "THD", "EPHE", "EPU", "EPOL", "ERUS", "TUR", "GXC", "MCHI", "FXI", "KWEB", "ASHR", "CQQQ"],
    "China Market": ["ASHR", "MCHI", "FXI", "KWEB", "CQQQ", "GXC"],
    "Treasury Bonds": ["TLT", "TLH", "IEF", "SHY", "GOVT", "SCHO", "SCHR", "VGSH", "VGIT", "VGLT"],
    "Commodities": ["GLD", "SLV", "USO", "UNG", "DBC", "PDBC", "WEAT", "CORN", "SOYB", "CANE"],
    "Bitcoin": ["IBIT", "FBTC", "ARKB", "BITB", "EZBC", "BRRR", "HODL", "BTCW", "DEFI"],
}

# Structure 分頁：市場結構 ETF
STRUCTURE_UNIVERSE = {
    "Broad": ["VTI", "IWM", "IWC", "IJR", "IWP", "IWN", "MAGS", "XLG", "SPMO", "SPHQ", "SPHB", "SPLV", "RSP"],
    "Factors": ["MTUM", "QUAL", "VLUE", "SIZE", "USMV", "SPYD", "DGRO", "SCHD", "SPMO", "SPHQ", "SPHB", "SPLV"],
    "Growth": ["IVW", "IWF", "IWO", "IWP", "QQQ", "QQQM", "QQQJ", "ARKK", "ARKG", "ARKW", "ARKF"],
    "Equal Weighted Sectors": ["RSP", "EWRE", "EWU", "XLG"],
    "Market Cap Weighted Sectors": ["XLK", "XLF", "XLV", "XLY", "XLP", "XLI", "XLB", "XLE", "XLU", "XLRE", "XLC"],
}

# Industry/Thematic 分頁：行業/主題 ETF
THEMATIC_UNIVERSE = {
    "Technology": ["SOXX", "SMH", "HACK", "CIBR", "SKYY", "WCLD", "BOTZ", "ROBO", "ARKK", "ARKW", "ARKF", "IGM", "VGT", "XLK"],
    "Semiconductors": ["SOXX", "SMH", "SOXQ", "XSD", "PSI", "FTXL", "SOXS", "SOXL"],
    "Cybersecurity": ["HACK", "CIBR", "BUG", "WCBR", "IHAK"],
    "Cloud/Software": ["WCLD", "SKYY", "CLOU", "SOCL", "ARKW"],
    "AI/Robotics": ["BOTZ", "ROBO", "ARKK", "ARKQ", "IRBO", "ROBT"],
    "Healthcare": ["XBI", "IHF", "XPH", "IBB", "XLV", "VHT", "IHI", "FHLC", "PTH", "PBE", "BBH"],
    "Biotech": ["XBI", "IBB", "BTEC", "GENE", "ARKG"],
    "Pharma": ["XPH", "PJP", "PPH", "IHE"],
    "Finance": ["KRE", "KBE", "KIE", "XLF", "VFH", "IYF", "IYG", "FNCL", "IAK", "KBWP"],
    "Banks": ["KRE", "KBE", "KBWR", "KBWB", "FTXO"],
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
    "Consumer Discretionary": ["XLY", "XRT", "FDIS", "VCR", "PEJ", "HERO", "IBUY", "ONLN", "EBIZ"],
    "Retail": ["XRT", "FDIS", "IBUY", "ONLN", "EBIZ", "AMZN", "PDD", "BABA", "JD", "MELI"],
    "Auto/EV": ["DRIV", "CARZ", "IDRV", "BATT", "LIT", "EVX"],
    "Consumer Staples": ["XLP", "VDC", "IYK", "PBJ", "PSL", "FSTA"],
    "Industrials": ["XLI", "VIS", "IYJ", "EXI", "RGI", "PKB", "AIRR", "JETS"],
    "Aerospace/Defense": ["JETS", "PPA", "ITA", "XAR"],
    "Transportation": ["JETS", "IYT", "XTN", "SEA"],
    "Real Estate": ["XLRE", "VNQ", "IYR", "SCHH", "RWR", "FREL", "ROOF", "REET", "USRT"],
    "Utilities": ["XLU", "VPU", "IDU", "RYU", "JHMU"],
    "Bitcoin/Crypto": ["IBIT", "FBTC", "ARKB", "BITB", "EZBC", "BRRR", "HODL", "BTCW", "DEFI", "BITO", "BTF", "XBTF"],
}
# 排除個股和加密貨幣 ETF 的常數
INDIVIDUAL_STOCKS = {
    'MELI', 'PDD', 'BABA',  # 中概/美股個股
    'AMZN', 'JD',  # Retail 分類中的個股
}

# For rotation signals - exclude individual stocks and crypto ETFs (keep IBIT only)
CRYPTO_EXCLUDE = {
    'ARKB', 'BITB', 'EZBC', 'BRRR', 'HODL', 'BTCW', 'DEFI', 'BITO', 'BTF', 'XBTF',
}


# ============================================================
# 閾值配置加載
# ============================================================

THRESHOLDS_PATH = Path(__file__).parent / "thresholds.yaml"

def load_thresholds() -> Dict[str, Any]:
    """加載閾值配置"""
    try:
        with open(THRESHOLDS_PATH, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        logging.warning(f"Failed to load thresholds.yaml: {e}, using defaults")
        return {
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
        }

THRESHOLDS = load_thresholds()


def get_all_tickers() -> List[str]:
    """獲取所有去重後的 ticker 列表"""
    all_tickers = set()
    for universe in [ASSETS_UNIVERSE, STRUCTURE_UNIVERSE, THEMATIC_UNIVERSE]:
        for tickers in universe.values():
            all_tickers.update(tickers)
    return sorted(all_tickers)


# ============================================================
# 數據結構
# ============================================================

@dataclass
class MomentumMetrics:
    """單一標的的動量指標"""
    ticker: str
    name: str
    price: float
    change_1d_pct: float
    sparkline_60d: List[float] = field(default_factory=list)

    # 排名百分位 (0-100, 越大越強)
    rank_20d: float = 0.0
    rank_60d: float = 0.0
    rank_120d: float = 0.0

    # 綜合排名 (權重: 20% * 20R + 40% * 60R + 40% * 120R)
    composite_rank: float = 0.0

    # 相對強弱 vs SPY (百分比點差)
    rel_5d: float = 0.0
    rel_20d: float = 0.0
    rel_60d: float = 0.0
    rel_120d: float = 0.0
    rel_ytd: float = 0.0

    # 原始收益率（供除錯）
    ret_5d: float = 0.0
    ret_20d: float = 0.0
    ret_60d: float = 0.0
    ret_120d: float = 0.0
    ret_ytd: float = 0.0

    tradetime: Optional[str] = None
    category: str = ""
    subcategory: str = ""
    
    # 量價指標
    obv_signal: str = "neutral"
    obv_trend_pct: float = 0.0
    volume_spike_ratio: float = 1.0
    divergence: str = "none"

    def to_dict(self) -> Dict:
        return asdict(self)

    def to_row(self) -> List:
        """輸出對應 Google Sheets 欄位順序的列表"""
        return [
            self.ticker,
            self.name,
            round(self.price, 2),
            round(self.change_1d_pct * 100, 2),
            self.sparkline_60d,
            round(self.rank_20d, 2),
            round(self.rank_60d, 2),
            round(self.rank_120d, 2),
            round(self.composite_rank, 2),
            round(self.rel_5d * 100, 2),
            round(self.rel_20d * 100, 2),
            round(self.rel_60d * 100, 2),
            round(self.rel_120d * 100, 2),
            round(self.rel_ytd * 100, 2),
            "",
            self.tradetime or "",
        ]


@dataclass
class DashboardData:
    """完整儀表板數據"""
    generated_at: str
    report_date: str
    assets: Dict[str, List[MomentumMetrics]]
    structure: Dict[str, List[MomentumMetrics]]
    thematic: Dict[str, List[MomentumMetrics]]
    spy_benchmark: MomentumMetrics
    missing_tickers: List[str] = field(default_factory=list)  # 新增：缺失標的
    prev_report_date: Optional[str] = None  # 新增：上期報告日期

    def to_json(self) -> str:
        return json.dumps({
            "generated_at": self.generated_at,
            "report_date": self.report_date,
            "assets": {k: [m.to_dict() for m in v] for k, v in self.assets.items()},
            "structure": {k: [m.to_dict() for m in v] for k, v in self.structure.items()},
            "thematic": {k: [m.to_dict() for m in v] for k, v in self.thematic.items()},
            "spy_benchmark": self.spy_benchmark.to_dict() if self.spy_benchmark else None,
            "missing_tickers": self.missing_tickers,
            "prev_report_date": self.prev_report_date,
        }, ensure_ascii=False, indent=2)


# ============================================================
# 數據獲取器介面
# ============================================================

class BasePriceFetcher(ABC):
    """價格數據獲取器基類"""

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


class YahooFinanceFetcher(BasePriceFetcher):
    """Yahoo Finance 免費數據源（支援美股/港股/ETF） - 優化版：批量下載 + 激進速率限制處理 + 動態批次 + 指數退避"""

    def __init__(self, timeout: int = 30, max_retries: int = 5, batch_size: int = 10):
        if not HAS_YFINANCE:
            raise ImportError("yfinance not installed. Run: pip install yfinance")
        self.timeout = timeout
        self.max_retries = max_retries
        self.batch_size = batch_size
        self._cache: Dict[str, pd.DataFrame] = {}
        self._info_cache: Dict[str, Dict] = {}
        self._last_request_time = 0
        self._min_request_interval = 2.0
        self._session = None
        # 動態批次調整狀態
        self._consecutive_failures = 0
        self._consecutive_successes = 0
        self._rate_limited_count = 0

    def _get_session(self):
        """獲取或創建 session (保持連接池)"""
        if self._session is None:
            import requests
            self._session = requests.Session()
            self._session.headers.update({
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            })
        return self._session

    def _normalize_ticker(self, ticker: str) -> str:
        return ticker

    def _rate_limit(self):
        """激進的速率限制 + 動態間隔調整"""
        import time
        elapsed = time.time() - self._last_request_time

        # 如果頻繁遇到限流，動態增加間隔
        dynamic_interval = self._min_request_interval
        if self._rate_limited_count > 0:
            dynamic_interval = self._min_request_interval * (1.5 ** min(self._rate_limited_count, 5))

        if elapsed < dynamic_interval:
            time.sleep(dynamic_interval - elapsed)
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

    def fetch_history_batch(self, tickers: List[str], days: int = 252) -> Dict[str, pd.DataFrame]:
        """批量獲取多個 ticker 的歷史數據 - 使用 yfinance 的多標的下載"""
        results = {}
        uncached = []

        # 檢查緩存
        for ticker in tickers:
            cache_key = f"{ticker}_{days}"
            if cache_key in self._cache:
                results[ticker] = self._cache[cache_key].copy()
            else:
                uncached.append(ticker)

        if not uncached:
            return results

        end = datetime.now()
        start = end - timedelta(days=days + 30)

        # 分批處理
        for i in range(0, len(uncached), self.batch_size):
            batch = uncached[i:i + self.batch_size]
            self._rate_limit()

            for attempt in range(self.max_retries):
                try:
                    # yfinance 批量下載：傳入列表
                    df = yf.download(
                        batch, start=start, end=end,
                        progress=False, auto_adjust=True,
                        timeout=self.timeout, threads=True,
                        group_by='ticker'
                    )

                    if not df.empty:
                        if len(batch) == 1:
                            # 單個 ticker 返回的結構不同
                            ticker_df = df
                            ticker_df.index = pd.to_datetime(ticker_df.index)
                            ticker_df = ticker_df[['Open', 'High', 'Low', 'Close', 'Volume']]
                            ticker_df.columns = ['open', 'high', 'low', 'close', 'volume']
                            ticker_df = ticker_df.dropna()
                            if not ticker_df.empty:
                                results[batch[0]] = ticker_df.copy()
                                cache_key = f"{batch[0]}_{days}"
                                self._cache[cache_key] = ticker_df.copy()
                        else:
                            # 多個 ticker：columns 是 MultiIndex (ticker, field)
                            for ticker in batch:
                                try:
                                    if ticker in df.columns.get_level_values(0):
                                        ticker_df = df[ticker].copy()
                                        ticker_df.index = pd.to_datetime(ticker_df.index)
                                        ticker_df = ticker_df[['Open', 'High', 'Low', 'Close', 'Volume']]
                                        ticker_df.columns = ['open', 'high', 'low', 'close', 'volume']
                                        ticker_df = ticker_df.dropna()
                                        if not ticker_df.empty:
                                            results[ticker] = ticker_df.copy()
                                            cache_key = f"{ticker}_{days}"
                                            self._cache[cache_key] = ticker_df.copy()
                                except Exception as e:
                                    logger.warning(f"Batch parse {ticker} failed: {e}")

                    # 成功 - 調整批次大小
                    self._adjust_batch_size(True)
                    self._rate_limited_count = 0
                    break  # 成功跳出重試循環

                except Exception as e:
                    wait_time = (attempt + 1) * 5  # 更長的指數退避: 5s, 10s, 15s, 20s, 25s
                    logger.warning(f"Batch {i//self.batch_size + 1} attempt {attempt+1}/{self.max_retries} failed: {e}. Waiting {wait_time}s...")

                    # 如果是限流錯誤，增加限流計數並延長等待
                    if self._is_rate_limited(e):
                        self._rate_limited_count += 1
                        wait_time = wait_time * 2  # 雙倍等待
                        logger.warning(f"Rate limit detected! Extended wait to {wait_time}s (count: {self._rate_limited_count})")

                    if attempt < self.max_retries - 1:
                        import time
                        time.sleep(wait_time)
                    else:
                        logger.error(f"Batch {i//self.batch_size + 1} failed after {self.max_retries} retries")
                        # 失敗 - 調整批次大小
                        self._adjust_batch_size(False)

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

        # yfinance Ticker 類不支援批量，但可以並行
        import concurrent.futures

        def fetch_one(ticker: str):
            self._rate_limit()
            for attempt in range(self.max_retries):
                try:
                    tk = yf.Ticker(ticker)
                    info = tk.info
                    return ticker, {
                        'name': info.get('longName', info.get('shortName', ticker)),
                        'currency': info.get('currency', 'USD'),
                    }
                except Exception as e:
                    if attempt < self.max_retries - 1:
                        import time
                        time.sleep((attempt + 1) * 2)
                    else:
                        logger.warning(f"Yahoo info {ticker} failed: {e}")
                        return ticker, {'name': ticker, 'currency': 'USD'}

        with concurrent.futures.ThreadPoolExecutor(max_workers=3) as executor:  # 減少並發
            futures = {executor.submit(fetch_one, t): t for t in uncached}
            for fut in concurrent.futures.as_completed(futures):
                ticker, info = fut.result()
                results[ticker] = info
                self._info_cache[ticker] = info

        return results

    def fetch_info(self, ticker: str) -> Dict:
        return self.fetch_info_batch([ticker]).get(ticker, {'name': ticker, 'currency': 'USD'})


class AkShareFetcher(BasePriceFetcher):
    """AkShare - A股免費數據源（備選）"""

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
    """Polygon.io 專業數據源（需 API Key，免費額度 5 requests/min = 精確 12.0 秒間隔）"""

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
        self._min_request_interval = 12.0  # 免費版 5 req/min = 精確 12.0 秒間隔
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
    """Mock 數據源（離線測試用）"""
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
        import numpy as np
        if ticker not in self._mock_data:
            self._mock_data[ticker] = {"price": 100.0, "vol": 0.015, "trend": 0.0}
        base = self._mock_data[ticker]["price"]
        vol = self._mock_data[ticker]["vol"]
        trend = self._mock_data[ticker]["trend"]
        dates = pd.date_range(end=datetime.now(), periods=days, freq="D")
        np.random.seed(hash(ticker) % 2**32)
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
# 動量計算引擎
# ============================================================

class MomentumEngine:
    """動量指標計算引擎"""

    def __init__(self, fetcher: BasePriceFetcher, benchmark_ticker: str = "SPY"):
        self.fetcher = fetcher
        self.benchmark_ticker = benchmark_ticker
        self._bench_hist: Optional[pd.DataFrame] = None

    def _get_benchmark(self, days: int = 252) -> pd.DataFrame:
        if self._bench_hist is None or len(self._bench_hist) < days:
            self._bench_hist = self.fetcher.get_benchmark(days)
        return self._bench_hist

    @staticmethod
    def _calc_returns(close: pd.Series, periods: List[int]) -> Dict[int, float]:
        rets = {}
        for p in periods:
            if len(close) > p:
                rets[p] = close.iloc[-1] / close.iloc[-(p+1)] - 1
            else:
                rets[p] = 0.0
        return rets

    @staticmethod
    def _calc_ytd_return(close: pd.Series) -> float:
        if close.empty:
            return 0.0
        first_date = close.index[0]
        year_start = pd.Timestamp(year=first_date.year, month=1, day=1, tz=first_date.tz)
        mask = close.index >= year_start
        if mask.any():
            first_close = close[mask].iloc[0]
            return close.iloc[-1] / first_close - 1
        return 0.0

    @staticmethod
    def calculate_volume_signals(hist: pd.DataFrame) -> Dict:
        """計算量價信號 (OBV, 成交量異動, 背離)"""
        if len(hist) < 20:
            return {"obv_signal": "neutral", "obv_trend_pct": 0.0, "volume_spike_ratio": 1.0, "divergence": "none"}

        close = hist['close']
        volume = hist['volume']
        
        # OBV 計算
        direction = np.sign(close.diff())
        obv = (direction * volume).cumsum()
        
        # OBV 趨勢 (最近 20 日)
        obv_recent = obv.tail(20)
        obv_trend = (obv_recent.iloc[-1] - obv_recent.iloc[0]) / (abs(obv_recent.mean()) + 1e-9) * 100
        
        # 成交量異動
        vol_ma = volume.rolling(20).mean().iloc[-1]
        vol_current = volume.iloc[-1]
        vol_spike_ratio = vol_current / vol_ma if vol_ma > 0 else 1.0
        
        # 價格趨勢
        price_trend = (close.iloc[-1] / close.iloc[-20] - 1) * 100
        
        # 背離檢測
        divergence = "none"
        if price_trend > 2 and obv_trend < -2:
            divergence = "bearish_divergence"  # 價漲量縮
        elif price_trend < -2 and obv_trend > 2:
            divergence = "bullish_divergence"  # 價跌量增
        
        # 綜合信號
        if divergence == "bearish_divergence" and vol_spike_ratio > 1.5:
            obv_signal = "strong_exit"
        elif divergence == "bullish_divergence" and vol_spike_ratio > 1.5:
            obv_signal = "strong_accumulation"
        elif divergence == "bearish_divergence":
            obv_signal = "weak_exit"
        elif divergence == "bullish_divergence":
            obv_signal = "weak_accumulation"
        elif vol_spike_ratio > 1.5:
            obv_signal = "volume_spike"
        else:
            obv_signal = "neutral"

        return {
            "obv_signal": obv_signal,
            "obv_trend_pct": round(obv_trend, 2),
            "volume_spike_ratio": round(vol_spike_ratio, 2),
            "divergence": divergence,
        }

    def calculate_batch(
        self,
        universe: Dict[str, List[str]],
        max_workers: int = 8
    ) -> Tuple[Dict[str, List[MomentumMetrics]], Optional[MomentumMetrics], List[str]]:
        """批量計算一個宇宙的動量指標"""

        all_tickers = []
        ticker_to_cat = {}
        for cat, tickers in universe.items():
            for t in tickers:
                all_tickers.append(t)
                ticker_to_cat[t] = cat

        all_tickers = list(dict.fromkeys(all_tickers))

        logger.info(f"Fetching price history for {len(all_tickers)} tickers...")
        hist_data = {}
        info_data = {}
        
        # 記錄缺失的標的
        missing = []

        if hasattr(self.fetcher, 'fetch_history_batch'):
            batch_results = self.fetcher.fetch_history_batch(all_tickers, days=252)
            for ticker, hist in batch_results.items():
                if not hist.empty:
                    hist_data[ticker] = hist
                else:
                    missing.append(ticker)
        else:
            def fetch_one(ticker: str):
                hist = self.fetcher.fetch_history(ticker, days=252)
                info = self.fetcher.fetch_info(ticker)
                return ticker, hist, info

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {executor.submit(fetch_one, t): t for t in all_tickers}
                for fut in as_completed(futures):
                    ticker, hist, info = fut.result()
                    if not hist.empty:
                        hist_data[ticker] = hist
                        info_data[ticker] = info
                    else:
                        missing.append(ticker)

        if hasattr(self.fetcher, 'fetch_info_batch'):
            info_data.update(self.fetcher.fetch_info_batch(list(hist_data.keys())))

        logger.info(f"Successfully fetched {len(hist_data)}/{len(all_tickers)} tickers")

        bench_hist = self._get_benchmark(252)
        bench_close = bench_hist['close'] if not bench_hist.empty else pd.Series(dtype=float)

        periods = [5, 20, 60, 120]
        ticker_rets = {}
        ticker_ytd = {}
        ticker_price = {}
        ticker_change_1d = {}
        ticker_sparkline = {}
        ticker_tradetime = {}
        ticker_name = {}

        for ticker, hist in hist_data.items():
            close = hist['close']
            if len(close) < 5:
                continue

            rets = self._calc_returns(close, periods)
            ytd = self._calc_ytd_return(close)

            ticker_rets[ticker] = rets
            ticker_ytd[ticker] = ytd
            ticker_price[ticker] = close.iloc[-1]
            ticker_change_1d[ticker] = close.iloc[-1] / close.iloc[-2] - 1 if len(close) >= 2 else 0
            ticker_sparkline[ticker] = close.tail(60).tolist()
            ticker_tradetime[ticker] = str(hist.index[-1])
            ticker_name[ticker] = info_data.get(ticker, {}).get('name', ticker)

        bench_rets = self._calc_returns(bench_close, periods) if not bench_close.empty else {p: 0 for p in periods}
        bench_ytd = self._calc_ytd_return(bench_close)

        rank_data = {p: {} for p in periods}
        for p in periods:
            valid = {t: r[p] for t, r in ticker_rets.items() if p in r}
            if not valid:
                continue
            series = pd.Series(valid)
            ranks = series.rank(pct=True) * 100
            rank_data[p] = ranks.to_dict()

        result_by_cat: Dict[str, List[MomentumMetrics]] = {}
        spy_benchmark = None

        for ticker in all_tickers:
            if ticker not in ticker_rets:
                continue

            cat = ticker_to_cat.get(ticker, "")
            subcat = ""

            rets = ticker_rets[ticker]
            price = ticker_price[ticker]
            change_1d = ticker_change_1d[ticker]
            sparkline = ticker_sparkline[ticker]
            tradetime = ticker_tradetime[ticker]
            name = ticker_name[ticker]

            rel = {}
            for p in periods:
                rel[p] = rets.get(p, 0) - bench_rets.get(p, 0)
            rel_ytd = ticker_ytd[ticker] - bench_ytd

            rank_20 = rank_data[20].get(ticker, 0)
            rank_60 = rank_data[60].get(ticker, 0)
            rank_120 = rank_data[120].get(ticker, 0)

            composite = 0.2 * rank_20 + 0.4 * rank_60 + 0.4 * rank_120

            # 計算量價信號
            vol_signals = self.calculate_volume_signals(hist_data[ticker])

            mm = MomentumMetrics(
                ticker=ticker,
                name=name,
                price=price,
                change_1d_pct=change_1d,
                sparkline_60d=sparkline,
                rank_20d=rank_20,
                rank_60d=rank_60,
                rank_120d=rank_120,
                composite_rank=composite,
                rel_5d=rel.get(5, 0),
                rel_20d=rel.get(20, 0),
                rel_60d=rel.get(60, 0),
                rel_120d=rel.get(120, 0),
                rel_ytd=rel_ytd,
                ret_5d=rets.get(5, 0),
                ret_20d=rets.get(20, 0),
                ret_60d=rets.get(60, 0),
                ret_120d=rets.get(120, 0),
                ret_ytd=ticker_ytd[ticker],
                tradetime=tradetime,
                category=cat,
                subcategory=subcat,
                obv_signal=vol_signals.get("obv_signal", "neutral"),
                obv_trend_pct=vol_signals.get("obv_trend_pct", 0.0),
                volume_spike_ratio=vol_signals.get("volume_spike_ratio", 1.0),
                divergence=vol_signals.get("divergence", "none"),
            )

            if ticker == self.benchmark_ticker:
                spy_benchmark = mm

            if cat not in result_by_cat:
                result_by_cat[cat] = []
            result_by_cat[cat].append(mm)

        for cat in result_by_cat:
            result_by_cat[cat].sort(key=lambda x: x.composite_rank, reverse=True)

        return result_by_cat, spy_benchmark, missing


# ============================================================
# Markdown 渲染器
# ============================================================

class DashboardRenderer:
    """儀表板 Markdown 渲染器 - 週報風格"""

    @staticmethod
    def _find_ticker(thematic: Dict[str, List], ticker: str):
        """在所有主題類別中查找 ticker"""
        for items in thematic.values():
            for item in items:
                if item.ticker == ticker:
                    return item
        return None

    @staticmethod
    def render_markdown(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []

        # ============ 頂部：結論層（核心信號）============
        lines.append("# 📊 全市場每周簡報")
        lines.append("")
        lines.append(f"📅 **數據日期**：{dashboard.report_date}")
        lines.append(f"🕐 **生成時間**：{dashboard.generated_at} (UTC)")
        lines.append("📡 **數據源**：Yahoo Finance (免費) / Polygon.io (專業)")
        lines.append("📊 **基準**：SPY")
        lines.append("")

        # 核心信號卡片
        lines.append("## 🎯 核心信號速覽")
        lines.append("")

        # 市場狀態判定
        spy_trend = "📈 上升" if spy.ret_20d > 0 else "📉 下降" if spy.ret_20d < 0 else "➡️ 橫盤"
        breadth = DashboardRenderer._calc_breadth(dashboard)

        # 核心關注 Top 3
        top_sectors = DashboardRenderer._get_top_sectors(dashboard, 3)

        lines.append(f"📈 **大盤趨勢**：SPY 20日 {spy_trend} ({spy.ret_20d*100:+.1f}%)")
        lines.append(f"📊 **市場廣度**：{breadth}")
        lines.append(f"🏆 **重點關注 Top 3**：{top_sectors}")
        lines.append("")

        # ============ 中部：趨勢層（市場結構）============
        lines.append("## 🧱 市場結構分析")
        lines.append(DashboardRenderer._generate_structure(dashboard, spy))
        lines.append("")

        # 真強勢列表（限制 Top 10-15）
        lines.append("## 🏆 真強勢 (Rank ≥ 90) - Top 15")
        truly_strong = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.composite_rank >= 90 and m.ticker not in INDIVIDUAL_STOCKS:
                        truly_strong.append((m.ticker, int(m.composite_rank)))

        if truly_strong:
            truly_strong.sort(key=lambda x: x[1], reverse=True)
            top_strong = truly_strong[:15]
            tickers_str = "、".join([f"{t[0]} ({t[1]})" for t in top_strong])
            lines.append(f"🚀 **{tickers_str}** {'...' if len(truly_strong) > 15 else ''}")
            lines.append(f"共 {len(truly_strong)} 支 ETF 達標。")
        else:
            lines.append("本期無 Rank ≥ 90 標的")
        lines.append("")

        # 動態生成真強勢板塊註釋
        strong_sectors_note = DashboardRenderer._generate_strong_sectors_note(dashboard)
        if strong_sectors_note:
            lines.append(f"> **註**：{strong_sectors_note}")
            lines.append("")

        # 變化追蹤（對比上期）
        if dashboard.prev_report_date:
            lines.append("## 🔄 週期變化追蹤")
            changes = DashboardRenderer._generate_changes(dashboard)
            lines.append(changes)
            lines.append("")

        # ============ 底部：細節層（完整排名、輪動訊號、歷史數據）============
        lines.append("## 🔄 板塊輪動訊號")
        lines.append(DashboardRenderer._generate_rotation_signals(dashboard, spy))
        lines.append("")

        lines.append("## 📊 量價配合信號 (OBV + 成交量)")
        lines.append(DashboardRenderer._generate_volume_signals(dashboard))
        lines.append("")

        lines.append("## ✅ 閱讀重點")
        lines.append(DashboardRenderer._generate_reading_points(dashboard, spy))
        lines.append("")

        lines.append("## 👀 下周優先順序")
        lines.append("```text")
        lines.append(DashboardRenderer._generate_priority(dashboard, spy))
        lines.append("```")
        lines.append("")

        # 動態生成的短期風險預警
        risk_warnings = DashboardRenderer._generate_risk_warnings(dashboard, spy)
        if risk_warnings:
            lines.append("## ⚠️ 短期風險預警")
            lines.extend(risk_warnings)
            lines.append("")

        # 數據缺失告警
        if dashboard.missing_tickers:
            lines.append("## ⚠️ 數據缺失告警")
            lines.append(f"以下標的本次未能獲取數據：{', '.join(dashboard.missing_tickers)}（可能原因：退市/停牌/數據源限制）")
            lines.append("")

        lines.append("---")
        lines.append("⚠️ *本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。*")

        return "\n".join(lines)

    @staticmethod
    def _generate_summary(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        strong_count = 0
        weak_count = 0
        total_count = 0

        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    total_count += 1
                    if m.composite_rank >= 70:
                        strong_count += 1
                    elif m.composite_rank <= 30:
                        weak_count += 1

        strong_pct = strong_count / total_count * 100 if total_count > 0 else 0
        weak_pct = weak_count / total_count * 100 if total_count > 0 else 0

        spy_trend = "上升" if spy.ret_20d > 0 else "下降" if spy.ret_20d < 0 else "横盘"

        # 收集真强势标的用于判断资金流向
        truly_strong = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.composite_rank >= 90 and m.ticker not in INDIVIDUAL_STOCKS:
                        truly_strong.append(m)

        # 判断资金流向描述
        if truly_strong:
            strong_tickers = [m.ticker for m in truly_strong]
            # 检查是否集中在特定板块
            has_cybersecurity = any(t in ['HACK', 'CIBR', 'BUG', 'WCBR', 'IHAK'] for t in strong_tickers)
            has_semi = any(t in ['SOXX', 'SMH', 'SOXQ', 'XSD', 'PSI', 'FTXL'] for t in strong_tickers)
            has_biotech = any(t in ['XBI', 'IBB', 'ARKG', 'BTEC', 'GENE'] for t in strong_tickers)
            has_ai = any(t in ['BOTZ', 'ROBO', 'ARKK', 'ARKQ', 'IRBO', 'ROBT'] for t in strong_tickers)

            if has_cybersecurity and has_semi:
                flow_desc = f"资金高度集中在 网络安全({', '.join([t for t in strong_tickers if t in ['HACK','CIBR','BUG','WCBR','IHAK']])}) 与 半导体({', '.join([t for t in strong_tickers if t in ['SOXX','SMH','SOXQ','XSD','PSI','FTXL']])})，但半导体短线已回吐较多，医疗({', '.join([t for t in strong_tickers if t in ['XBI','IBB','ARKG','BTEC','GENE']])})与防御(SPLV)开始有承接，属于强势板块内部的存量再分配，而非系统性轮出。"
            elif has_cybersecurity:
                other_themes = [t for t in strong_tickers if t not in ['HACK','CIBR','BUG','WCBR','IHAK','SOXX','SMH','SOXQ','XSD','PSI','FTXL','XBI','IBB','ARKG','BTEC','GENE']]
                if other_themes:
                    flow_desc = f"资金高度集中在 网络安全({', '.join([t for t in strong_tickers if t in ['HACK','CIBR','BUG','WCBR','IHAK']])}) 与 部分主题({', '.join(other_themes)})，属于强势板块内部的存量再分配，而非系统性轮出。"
                else:
                    flow_desc = f"资金高度集中在 网络安全({', '.join([t for t in strong_tickers if t in ['HACK','CIBR','BUG','WCBR','IHAK']])})，属于强势板块内部的存量再分配，而非系统性轮出。"
            else:
                flow_desc = f"资金正在从 {'弱势板块' if weak_pct > strong_pct else '强势板块'} 轮动。"
        else:
            flow_desc = f"资金正在从 {'弱势板块' if weak_pct > strong_pct else '强势板块'} 轮动。"

        return (f"美股大盤 (SPY) 20日 **{spy_trend}** ({spy.ret_20d*100:+.1f}%)，"
                f"全市場 {total_count} 支 ETF 中 **{strong_pct:.0f}% 強勢** (Rank≥70)，"
                f"**{weak_pct:.0f}% 弱勢** (Rank≤30)。"
                f"{flow_desc}")

    @staticmethod
    def _generate_macro(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []

        lines.append("- **美股仍是核心主場**：VTI / SPY 代表美股大盤，QQQ 代表科技成長；整體仍偏強，但科技短線有降溫。")

        dev_items = dashboard.assets.get("Developed Markets", [])
        ewj = next((x for x in dev_items if x.ticker == "EWJ"), None)
        ewi = next((x for x in dev_items if x.ticker == "EWI"), None)
        ewg = next((x for x in dev_items if x.ticker == "EWG"), None)
        ewq = next((x for x in dev_items if x.ticker == "EWQ"), None)

        if ewj and ewi and ewg and ewq:
            lines.append(f"- **海外市場分化大**：EWJ / EWI / EWP 代表的日本、義大利、西班牙較強（EWJ {ewj.rel_20d*100:+.1f}%、EWI {ewi.rel_20d*100:+.1f}%）；EWG / EWQ 代表的德國、法國較弱（EWG {ewg.rel_20d*100:+.1f}%、EWQ {ewq.rel_20d*100:+.1f}%）。")

        em_items = dashboard.assets.get("Emerging Markets", [])
        ews = next((x for x in em_items if x.ticker == "EWS"), None)
        ewt = next((x for x in em_items if x.ticker == "EWT"), None)
        eido = next((x for x in em_items if x.ticker == "EIDO"), None)
        eza = next((x for x in em_items if x.ticker == "EZA"), None)

        if ews and ewt and eido and eza:
            lines.append(f"- **新興市場分化更明顯**：EWS / EWT 代表的新加坡、台灣較強（EWS {ews.rel_20d*100:+.1f}%、EWT {ewt.rel_20d*100:+.1f}%）；EIDO / EZA / EWM 代表的印尼、南非、馬來西亞較弱。")

        cn_items = dashboard.assets.get("China Market", [])
        ashr = next((x for x in cn_items if x.ticker == "ASHR"), None)
        kweb = next((x for x in cn_items if x.ticker == "KWEB"), None)
        mchi = next((x for x in cn_items if x.ticker == "MCHI"), None)
        fxi = next((x for x in cn_items if x.ticker == "FXI"), None)

        if ashr and kweb and mchi and fxi:
            lines.append(f"- **中國市場不是主線**：ASHR 代表A股，KWEB / MCHI / FXI 代表中概互聯網與中資大盤；整體暫時都不是全球主攻方向。")

        bond_items = dashboard.assets.get("Treasury Bonds", [])
        tlt = next((x for x in bond_items if x.ticker == "TLT"), None)
        tlh = next((x for x in bond_items if x.ticker == "TLH"), None)
        ief = next((x for x in bond_items if x.ticker == "IEF"), None)

        if tlt and tlh and ief:
            lines.append(f"- **債券沒有明顯吸金**：TLT / TLH / IEF 代表長中期美債；目前看不出資金大幅回防。")

        comm_items = dashboard.assets.get("Commodities", [])
        gld = next((x for x in comm_items if x.ticker == "GLD"), None)
        slv = next((x for x in comm_items if x.ticker == "SLV"), None)
        btc_items = dashboard.assets.get("Bitcoin", [])
        ibit = next((x for x in btc_items if x.ticker == "IBIT"), None)

        if gld and slv and ibit:
            lines.append(f"- **商品與比特幣都不算強**：GLD / SLV 代表金銀，IBIT 代表比特幣；當前更像股票內部輪動市，而不是商品或 crypto 主導。")

        return "\n".join(lines)

    @staticmethod
    def _generate_structure(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []

        STRONG_THRESHOLD = 90

        def is_truly_strong(metric: MomentumMetrics) -> bool:
            return metric.composite_rank >= 90

        def fmt_rel(metric: MomentumMetrics) -> str:
            return f"{metric.rel_20d*100:+.1f}%"

        # ① 市場結構與廣度（大/小盤對比，動態邏輯判斷）
        broad_items = dashboard.structure.get("Broad", [])
        iwm = next((x for x in broad_items if x.ticker == "IWM"), None)
        iwc = next((x for x in broad_items if x.ticker == "IWC"), None)
        mags = next((x for x in broad_items if x.ticker == "MAGS"), None)
        rsp = next((x for x in broad_items if x.ticker == "RSP"), None)

        lines.append("### ① 市場結構與廣度（大/小盤對比）")
        if iwm and mags:
            iwm_rel = iwm.rel_20d * 100
            mags_rel = mags.rel_20d * 100
            
            # 動態生成解讀
            if iwm_rel < 0 and mags_rel > 0:
                breadth_interpretation = (
                    f"⚠️ **賺指數不賺錢**：超大型股（MAGS {mags_rel:+.1f}%）顯著跑贏小盤股（IWM {iwm_rel:+.1f}%），"
                    "資金並未擴散，市場廣度實際在惡化，需警惕少數權重股回調時的系統性風險。"
                )
            elif iwm_rel > 0 and mags_rel < 0:
                breadth_interpretation = (
                    f"✅ **廣度改善**：小盤股（IWM {iwm_rel:+.1f}%）跑贏超大型股（MAGS {mags_rel:+.1f}%），"
                    "資金正在從擁擠的巨頭擴散到更廣泛的股票池，市場結構趨於健康。"
                )
            elif iwm_rel > 0 and mags_rel > 0 and iwm_rel > mags_rel:
                breadth_interpretation = (
                    f"🚀 **全面走強**：大小盤同步上漲，且小盤（IWM {iwm_rel:+.1f}%）彈性更強，"
                    "市場風險偏好極高，屬於普漲格局。"
                )
            else:
                breadth_interpretation = (
                    f"➡️ **結構分化**：小盤（IWM {iwm_rel:+.1f}%）與超大盤（MAGS {mags_rel:+.1f}%）走勢分化，"
                    "資金有特定偏好，但未形成一致性方向。"
                )

            lines.append(f"- IWM（小盤） vs MAGS（超大型權值）：相對強弱差距為 **{mags_rel - iwm_rel:+.1f}%**。")
            lines.append(f"- 解讀：{breadth_interpretation}")

        if rsp:
            rsp_strong = "真強勢" if is_truly_strong(rsp) else "未達強勢線"
            lines.append(f"- **RSP vs SPY**：RSP 20日相對 {fmt_rel(rsp)}（Rank {rsp.composite_rank:.0f}，{rsp_strong}）。等權重指數若跑贏市值權，同樣說明廣度健康。")
        lines.append("")

        # ② 主結構：科技降溫，醫療/工業承接
        struct_items = dashboard.structure.get("Market Cap Weighted Sectors", [])
        xlk = next((x for x in struct_items if x.ticker == "XLK"), None)
        xlv = next((x for x in struct_items if x.ticker == "XLV"), None)
        xli = next((x for x in struct_items if x.ticker == "XLI"), None)

        lines.append("### ② 主結構：科技降溫，醫療/工業承接")
        if xlk and xlv and xli:
            xlk_strong = "真強勢" if is_truly_strong(xlk) else "未達強勢線"
            if xlk.rel_20d < 0:
                xlk_desc = f"科技板塊短期明顯降溫（XLK {xlk.rel_20d*100:+.1f}%，Rank {xlk.composite_rank:.0f}，{xlk_strong}），已不再是唯一的進攻主軸"
            elif xlk.rel_20d < 0.01:
                xlk_desc = f"科技板块走勢分化（XLK {xlk.rel_20d*100:+.1f}%，Rank {xlk.composite_rank:.0f}，{xlk_strong}），不再是單邊進攻"
            else:
                xlk_desc = f"科技仍是主線（XLK {xlk.rel_20d*100:+.1f}%，Rank {xlk.composite_rank:.0f}，{xlk_strong}）"
            lines.append(f"- XLK 代表科技；XLV 代表醫療；XLI 代表工業。")
            lines.append(f"- 解讀：{xlk_desc}，醫療（XLV {xlv.rel_20d*100:+.1f}%）與工業（XLI {xli.rel_20d*100:+.1f}%）開始承接，盤面不是單線作戰。")
        lines.append("")

        # ③ 風格判斷：進攻 vs 防守（動態邏輯）
        factor_items = dashboard.structure.get("Factors", [])
        spmo = next((x for x in factor_items if x.ticker == "SPMO"), None)
        sphq = next((x for x in factor_items if x.ticker == "SPHQ"), None)
        sphb = next((x for x in factor_items if x.ticker == "SPHB"), None)
        splv = next((x for x in factor_items if x.ticker == "SPLV"), None)

        lines.append("### ③ 風格判斷：進攻 vs 防守")
        if spmo and splv:
            spmo_rel = spmo.rel_20d * 100
            splv_rel = splv.rel_20d * 100
            spread = spmo_rel - splv_rel  # 進攻 - 防守
            
            # 動態生成風格解讀
            if spread > 2:
                style = "🔥 **進攻風格佔優**"
                detail = f"SPMO（動能）跑贏 SPLV（低波）{spread:+.1f}%，資金偏好高Beta、高成長品種，風險偏好較高。"
            elif spread < -2:
                style = "🛡️ **防守風格佔優**"
                detail = f"SPLV（低波）跑贏 SPMO（動能）{abs(spread):+.1f}%，資金正在撤出高波動品種，轉向防禦性板塊（公用事業、必需消費、醫療），市場情緒偏向謹慎。"
            else:
                style = "⚖️ **風格均衡**"
                detail = f"SPMO（動能 {spmo_rel:+.1f}%）與 SPLV（低波 {splv_rel:+.1f}%）差距不大，市場未出現明顯的風格偏移。"
            
            lines.append(f"- SPMO（動能/進攻）vs SPLV（低波/防守）：相對強弱差距為 **{spread:+.1f}%**")
            lines.append(f"- 解讀：{style} {detail}")
            
            # 額外補充：SPMO 絕對強度
            if spmo.composite_rank >= 90:
                lines.append(f"- **SPMO 本身是真強勢（Rank {spmo.composite_rank:.0f}）**，進攻風格有效")
            elif spmo.composite_rank >= 70:
                lines.append(f"- SPMO Rank {spmo.composite_rank:.0f}，動能策略尚可，但已非最強主線")
            else:
                lines.append(f"- SPMO Rank {spmo.composite_rank:.0f}，動能策略暫時失效")
        lines.append("")

        # ④ 成長仍有優勢，但不是只有大科技
        growth_items = dashboard.structure.get("Growth", [])
        ivw = next((x for x in factor_items if x.ticker == "IVW"), None)
        iwo = next((x for x in factor_items if x.ticker == "IWO"), None)

        lines.append("### ④ 成長仍有優勢，但不是只有大科技")
        if ivw and iwo:
            ivw_strong = "真強勢" if is_truly_strong(ivw) else "未達強勢線"
            lines.append(f"- IVW / IWO 代表成長風格。")
            lines.append(f"- 解讀：資金正從少數超大型權值，慢慢擴散到更廣泛股票池，後續仍有接力機會（IVW Rank {ivw.composite_rank:.0f}，{ivw_strong}）。")
        lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _find_ticker(thematic: Dict[str, List], ticker: str):
        """在所有主題類別中查找 ticker"""
        for items in thematic.values():
            for item in items:
                if item.ticker == ticker:
                    return item
        return None

    @staticmethod
    def _generate_focus_sectors(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []
        thematic = dashboard.thematic

        # ① 短線轉弱，但中線仍強｜半導體
        soxx = DashboardRenderer._find_ticker(dashboard.thematic, "SOXX")
        smh = DashboardRenderer._find_ticker(dashboard.thematic, "SMH")

        if soxx and smh:
            lines.append("### ① 短線轉弱，但中線仍強｜半導體")
            lines.append(f"**SOXX / SMH**")
            lines.append(f"- 短線：{DashboardRenderer._classify_short(soxx)}")
            lines.append(f"- 中線：{DashboardRenderer._classify_mid(soxx)}")
            lines.append(f"- 動作：{DashboardRenderer._classify_action(soxx)}")
            lines.append(f"- 解讀：這類屬於主線核心，趨勢本身未壞，但短線明顯降溫；直接追價的風險回報不理想。")
            lines.append("")

        # ② 短中期同步偏強｜網安
        hack = DashboardRenderer._find_ticker(dashboard.thematic, "HACK")
        cibr = DashboardRenderer._find_ticker(dashboard.thematic, "CIBR")

        if hack and cibr:
            lines.append("### ② 短中期同步偏強｜網安")
            lines.append(f"**HACK / CIBR**")
            lines.append(f"- 短線：{DashboardRenderer._classify_short(hack)}")
            lines.append(f"- 中線：{DashboardRenderer._classify_mid(hack)}")
            lines.append(f"- 動作：{DashboardRenderer._classify_action(hack)}")
            lines.append(f"- 解讀：屬於科技內相對順勢的方向，若市場風險偏好延續，仍有望吸引資金集中。")
            lines.append("")

        # ③ 短線轉強，中線改善中｜醫療 / 生技
        xbi = DashboardRenderer._find_ticker(dashboard.thematic, "XBI")
        ihf = DashboardRenderer._find_ticker(dashboard.thematic, "IHF")
        xph = DashboardRenderer._find_ticker(dashboard.thematic, "XPH")
        ibb = DashboardRenderer._find_ticker(dashboard.thematic, "IBB")

        if xbi and ihf and xph and ibb:
            lines.append("### ③ 短線轉強，中線改善中｜醫療 / 生技")
            lines.append(f"**XBI / IHF / XPH / IBB**")
            lines.append(f"- 短線：{DashboardRenderer._classify_short(xbi)}")
            lines.append(f"- 中線：{DashboardRenderer._classify_mid(xbi)}")
            lines.append(f"- 動作：{DashboardRenderer._classify_action(xbi)}")
            lines.append(f"- 解讀：若科技主線休息，醫療板塊有機會承接輪動資金，是值得持續追蹤的次主線。")
            lines.append("")

        # ④ 中線仍偏弱，但短線有轉強跡象｜金融
        kre = DashboardRenderer._find_ticker(dashboard.thematic, "KRE")
        kbe = DashboardRenderer._find_ticker(dashboard.thematic, "KBE")
        kie = DashboardRenderer._find_ticker(dashboard.thematic, "KIE")
        xlf = DashboardRenderer._find_ticker(dashboard.thematic, "XLF")

        if kre and kbe and kie and xlf:
            lines.append("### ④ 中線仍偏弱，但短線有轉強跡象｜金融")
            lines.append(f"**KRE / KBE / KIE / XLF**")
            lines.append(f"- 短線：{DashboardRenderer._classify_short(kre)}")
            lines.append(f"- 中線：{DashboardRenderer._classify_mid(kre)}")
            lines.append(f"- 動作：{DashboardRenderer._classify_action(kre)}")
            lines.append(f"- 解讀：這類未必是最強主攻，但如果短線持續穩住，可能成為後續的補漲區。")
            lines.append("")

        # ⑤ 明顯弱勢，暫不主攻｜材料 / 礦業鏈
        gdx = DashboardRenderer._find_ticker(dashboard.thematic, "GDX")
        sil = DashboardRenderer._find_ticker(dashboard.thematic, "SIL")
        ura = DashboardRenderer._find_ticker(dashboard.thematic, "URA")
        remx = DashboardRenderer._find_ticker(dashboard.thematic, "REMX")

        if gdx and sil and ura and remx:
            lines.append("### ⑤ 明顯弱勢，暫不主攻｜材料 / 礦業鏈")
            lines.append(f"**GDX / SIL / URA / REMX**")
            lines.append(f"- 短線：{DashboardRenderer._classify_short(gdx)}")
            lines.append(f"- 中線：{DashboardRenderer._classify_mid(gdx)}")
            lines.append(f"- 動作：{DashboardRenderer._classify_action(gdx)}")
            lines.append(f"- 解讀：這條鏈目前不在市場主升段，除非後續出現明確修復，否則不宜列為主攻方向。")
            lines.append("")

    @staticmethod
    def _generate_rotation_signals(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        """生成板塊輪動訊號：只顯示 ETF 代碼"""
        lines = []

        # 已知個股列表（需排除，只保留 ETF）
        INDIVIDUAL_STOCKS = {
            'MELI', 'PDD', 'BABA',  # 中概/美股個股
            # 加密貨幣：只保留 IBIT (iShares Bitcoin Trust)，其餘移除
            'ARKB', 'BITB', 'EZBC', 'BRRR', 'HODL', 'BTCW', 'DEFI', 'BITO', 'BTF', 'XBTF',
        }

        # 收集所有 ETF 的動量數據（只保留 ETF，排除個股）
        sector_metrics = {}
        for section_name, section_data in [
            ("Assets", dashboard.assets),
            ("Structure", dashboard.structure),
            ("Thematic", dashboard.thematic),
        ]:
            for category, items in section_data.items():
                for m in items:
                    # 排除已知個股
                    if m.ticker in INDIVIDUAL_STOCKS:
                        continue
                    if m.ticker not in sector_metrics:
                        sector_metrics[m.ticker] = {
                            'category': category,
                            'section': section_name,
                            'rel_5d': m.rel_5d * 100,
                            'rel_20d': m.rel_20d * 100,
                            'rel_60d': m.rel_60d * 100,
                            'rel_120d': m.rel_120d * 100,
                            'composite_rank': m.composite_rank,
                        }

        if not sector_metrics:
            return "無數據"

        # ① 滯漲/回調板塊：中長期強但短期轉弱（Rank ≥ 60 但 rel_20d < 0 且 rel_60d > 0）
        laggards = [
            t for t, d in sector_metrics.items()
            if d['composite_rank'] >= 60 and d['rel_20d'] < 0 and d['rel_60d'] > 0
        ]
        laggards.sort(key=lambda t: sector_metrics[t]['rel_20d'])  # 最弱在前

        if laggards:
            lines.append("### 🟡 滯漲/回調板塊（中長期強、短線回調）")
            lines.append("、".join(laggards[:10]))
            lines.append("")

        # ② 反轉候選：短期強、中線弱/改善（rel_20d > 2% 但 rel_60d < 0）
        reversal_candidates = [
            t for t, d in sector_metrics.items()
            if d['rel_20d'] > 2 and d['rel_60d'] < 0
        ]
        reversal_candidates.sort(key=lambda t: sector_metrics[t]['rel_20d'], reverse=True)

        if reversal_candidates:
            lines.append("### 🔄 反轉候選（短線轉強、中線仍弱/改善）")
            lines.append("、".join(reversal_candidates[:10]))
            lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _generate_reading_points(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []

        lines.append("- **先看市場結構**：如果廣度改善、風格偏進攻，代表大環境仍偏多。")
        lines.append("- **再看板塊節奏**：短線弱 + 中線強，代表主線沒死，但位置不佳。")
        lines.append("- **留意輪動切換**：短線強 + 中線弱/改善，代表有補漲或接力可能。")
        lines.append("- **短中期同步強**：優先度最高，最適合重點留意。")
        lines.append("")

        return "\n".join(lines)

    @staticmethod
    def _generate_priority(dashboard: DashboardData, spy: MomentumMetrics) -> str:
        lines = []
        lines.append("先看結構：廣度 / 小盤 / 風格是否續強")
        
        # 收集所有 ETF 數據
        all_metrics = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.ticker not in INDIVIDUAL_STOCKS and m.ticker not in CRYPTO_EXCLUDE:
                        all_metrics.append(m)
        
        if not all_metrics:
            return "\n".join(lines)
        
        # 1. 真強勢且無背離 → 優先留意
        strong_min_rank = THRESHOLDS.get("strong_sector", {}).get("min_composite_rank", 85)
        strong_clean = [
            m for m in all_metrics
            if m.composite_rank >= strong_min_rank
            and m.divergence != "bearish_divergence"
        ]
        strong_clean.sort(key=lambda x: x.composite_rank, reverse=True)
        
        # 2. 中強但短弱 → 等回調
        wait_pullback_min_rank = THRESHOLDS.get("wait_pullback", {}).get("min_composite_rank", 70)
        wait_pullback_max_rel20 = THRESHOLDS.get("wait_pullback", {}).get("max_rel_20d", 0)
        wait_pullback_min_rel60 = THRESHOLDS.get("wait_pullback", {}).get("min_rel_60d", 0)
        wait_pullback = [
            m for m in all_metrics
            if m.composite_rank >= wait_pullback_min_rank
            and m.rel_20d < wait_pullback_max_rel20
            and m.rel_60d > wait_pullback_min_rel60
        ]
        
        # 3. 明確弱勢 → 回避
        avoid_max_rank = THRESHOLDS.get("avoid", {}).get("max_composite_rank", 40)
        avoid_max_rel20 = THRESHOLDS.get("avoid", {}).get("max_rel_20d", 0)
        avoid = [
            m for m in all_metrics
            if m.composite_rank <= avoid_max_rank
            and m.rel_20d < avoid_max_rel20
        ]
        
        if strong_clean:
            tickers = "、".join([m.ticker for m in strong_clean[:5]])
            # 檢查是否有背離
            has_divergence = any(m.divergence == "bearish_divergence" for m in strong_clean[:5])
            warning = "（⚠️ 已出現量價背離，僅適合持有，不宜追高）" if has_divergence else ""
            lines.append(f"優先留意：{tickers} {warning}")
        
        if wait_pullback:
            tickers = "、".join([m.ticker for m in wait_pullback[:5]])
            lines.append(f"等回調：{tickers}")
        
        if avoid:
            tickers = "、".join([m.ticker for m in avoid[:5]])
            lines.append(f"暫回避：{tickers}")
        
        return "\n".join(lines)

    @staticmethod
    def _generate_strong_sectors_note(dashboard: DashboardData) -> str:
        """動態生成真強勢板塊註釋"""
        # 收集真強勢標的
        truly_strong = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.composite_rank >= 90 and m.ticker not in INDIVIDUAL_STOCKS:
                        truly_strong.append(m)
        
        if not truly_strong:
            return ""
        
        strong_tickers = [m.ticker for m in truly_strong]
        # 檢查特定板塊
        has_cybersecurity = any(t in ['HACK', 'CIBR', 'BUG', 'WCBR', 'IHAK'] for t in strong_tickers)
        has_semi = any(t in ['SOXX', 'SMH', 'SOXQ', 'XSD', 'PSI', 'FTXL'] for t in strong_tickers)
        has_biotech = any(t in ['XBI', 'IBB', 'ARKG', 'BTEC', 'GENE'] for t in strong_tickers)
        has_ai = any(t in ['BOTZ', 'ROBO', 'ARKK', 'ARKQ', 'IRBO', 'ROBT'] for t in strong_tickers)
        has_finance = any(t in ['KRE', 'KBE', 'KIE', 'XLF'] for t in strong_tickers)
        
        notes = []
        if has_cybersecurity:
            cs_tickers = [t for t in strong_tickers if t in ['HACK', 'CIBR', 'BUG', 'WCBR', 'IHAK']]
            notes.append(f"網絡安全（{', '.join(cs_tickers)}）屬於短中期同步強")
        if has_semi:
            semi_tickers = [t for t in strong_tickers if t in ['SOXX', 'SMH', 'SOXQ', 'XSD', 'PSI', 'FTXL']]
            notes.append(f"半導體（{', '.join(semi_tickers)}）雖中期仍強，但短線已回吐較多")
        if has_biotech:
            bio_tickers = [t for t in strong_tickers if t in ['XBI', 'IBB', 'ARKG', 'BTEC', 'GENE']]
            notes.append(f"生物醫藥（{', '.join(bio_tickers)}）短線轉強")
        if has_finance:
            fin_tickers = [t for t in strong_tickers if t in ['KRE', 'KBE', 'KIE', 'XLF']]
            notes.append(f"金融（{', '.join(fin_tickers)}）有補漲跡象")
        if has_ai:
            ai_tickers = [t for t in strong_tickers if t in ['BOTZ', 'ROBO', 'ARKK', 'ARKQ', 'IRBO', 'ROBT']]
            notes.append(f"AI/機器人（{', '.join(ai_tickers)}）保持關注")
        
        return "；".join(notes) + "，可繼續關注。"

    @staticmethod
    def _generate_risk_warnings(dashboard: DashboardData, spy: MomentumMetrics) -> list:
        """動態生成短期風險預警"""
        warnings = []
        
        # 收集所有 ETF 數據
        all_metrics = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.ticker not in INDIVIDUAL_STOCKS and m.ticker not in CRYPTO_EXCLUDE:
                        all_metrics.append(m)
        
        if not all_metrics:
            return warnings
        
        # 閾值
        short_weak_thresh = THRESHOLDS.get("risk_warnings", {}).get("short_term_weak_threshold", -0.10)
        chase_thresh = THRESHOLDS.get("risk_warnings", {}).get("short_term_chase_threshold", 0.10)
        med_neg_thresh = THRESHOLDS.get("risk_warnings", {}).get("medium_term_negative_threshold", 0)
        obv_vol_spike = THRESHOLDS.get("risk_warnings", {}).get("obv_divergence_volume_spike", 1.5)
        
        # 1. 短線相對收益過弱（已跌破關鍵均線，暫不抄底）
        weak_sectors = [
            m for m in all_metrics
            if m.rel_20d <= short_weak_thresh
        ]
        if weak_sectors:
            weak_sectors.sort(key=lambda x: x.rel_20d)
            tickers = "、".join([m.ticker for m in weak_sectors[:5]])
            warnings.append(f"**{tickers}**：短線相對收益 {weak_sectors[0].rel_20d*100:+.0f}% 起，已跌破關鍵均線，暫不抄底")
        
        # 2. 短線漲幅過大但中期為負（追高風險大）
        chase_sectors = [
            m for m in all_metrics
            if m.rel_20d >= chase_thresh and m.rel_60d < med_neg_thresh
        ]
        if chase_sectors:
            chase_sectors.sort(key=lambda x: x.rel_20d, reverse=True)
            tickers = "、".join([m.ticker for m in chase_sectors[:5]])
            warnings.append(f"**{tickers}**：短線漲幅過大（+{chase_sectors[0].rel_20d*100:.0f}% 起），但中期仍為負，追高風險大")
        
        # 3. 量價背離品種
        bear_div = [
            m for m in all_metrics
            if m.divergence == "bearish_divergence" and m.volume_spike_ratio > obv_vol_spike
        ]
        if bear_div:
            bear_div.sort(key=lambda x: x.composite_rank, reverse=True)
            tickers = "、".join([m.ticker for m in bear_div[:5]])
            warnings.append(f"**{tickers}**：價格創新高但 OBV 未同步（量價背離），需警惕獲利了結")
        
        return warnings

    @staticmethod
    def _classify_short(item: MomentumMetrics) -> str:
        """短期判定：使用 5日相對收益 (rel_5d)"""
        rel5 = item.rel_5d
        st = THRESHOLDS.get("short_term", {})
        if rel5 >= st.get("strong", 0.03):
            return "轉強"
        if rel5 >= st.get("moderate", 0.01):
            return "輪入"
        if rel5 > st.get("neutral", -0.02):
            return "整理"
        return "轉弱"

    @staticmethod
    def _classify_mid(item: MomentumMetrics) -> str:
        """中期判定：使用 20日相對收益 (rel_20d)"""
        rel20 = item.rel_20d
        mt = THRESHOLDS.get("medium_term", {})
        if rel20 >= mt.get("strong", 0.05):
            return "轉強"
        if rel20 >= mt.get("moderate", 0.01):
            return "輪入"
        if rel20 > mt.get("neutral", -0.02):
            return "整理"
        return "轉弱"

    @staticmethod
    def _classify_long(item: MomentumMetrics) -> str:
        """中長期判定：使用 60日相對收益 (rel_60d)"""
        rel60 = item.rel_60d
        lt = THRESHOLDS.get("long_term", {})
        if rel60 >= lt.get("strong", 0.15):
            return "強勢"
        if rel60 >= lt.get("moderate", 0.03):
            return "改善"
        if rel60 > lt.get("neutral", -0.05):
            return "中性偏弱"
        return "弱勢"

    @staticmethod
    def _classify_action(item: MomentumMetrics) -> str:
        short = DashboardRenderer._classify_short(item)
        mid = DashboardRenderer._classify_mid(item)
        long_ = DashboardRenderer._classify_long(item)
        if short in {"轉弱", "整理"} and mid == "強勢":
            return "不追高，等回調或重新轉強"
        if short in {"轉強", "輪入"} and mid in {"強勢", "改善"}:
            return "可留意"
        if short in {"轉強", "輪入"} and mid == "中性偏弱":
            return "觀察補漲"
        if mid == "弱勢":
            return "暫回避"
        return "觀察"


    @staticmethod
    def _generate_volume_signals(dashboard: DashboardData) -> str:
        """生成量價配合信號總覽 - 只顯示代碼"""
        lines = []

        # 收集所有 ETF 的量價信號
        volume_signals = {}
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.ticker in INDIVIDUAL_STOCKS:
                        continue
                    if m.ticker in CRYPTO_EXCLUDE:
                        continue
                    if m.ticker not in volume_signals:
                        volume_signals[m.ticker] = {
                            'obv_signal': m.obv_signal,
                            'obv_trend_pct': m.obv_trend_pct,
                            'volume_spike_ratio': m.volume_spike_ratio,
                            'divergence': m.divergence,
                            'rel_20d': m.rel_20d * 100,
                            'composite_rank': m.composite_rank,
                        }

        if not volume_signals:
            return "無量價數據"

            # 1. 量價配合吸籌 (OBV 吸籌 + 價格相對收益為正)
            obv_accum = [
                t for t, v in volume_signals.items()
                if v['obv_signal'] in ("strong_accumulation", "weak_accumulation") and v['rel_20d'] > 0
            ]
            if obv_accum:
                lines.append("### 🟢 量價配合吸籌")
                lines.append("、".join(obv_accum[:10]))
                lines.append("")

            # 2. 量價配合派發
            obv_dist = [
                t for t, v in volume_signals.items()
                if v['obv_signal'] in ("strong_exit", "weak_exit") and v['rel_20d'] < 0
            ]
            if obv_dist:
                lines.append("### 🔴 量價配合派發")
                lines.append("、".join(obv_dist[:10]))
                lines.append("")

            # 3. 量價背離警示 - 分離熊市背離(派發)與牛市背離(吸籌)
            bear_div = [
                t for t, v in volume_signals.items()
                if v['divergence'] == "bearish_divergence"
            ]
            if bear_div:
                lines.append("### 🔴 派發預警（價升量縮/潛在派發）")
                lines.append("、".join(bear_div[:10]))
                lines.append("")

            bull_div = [
                t for t, v in volume_signals.items()
                if v['divergence'] == "bullish_divergence"
            ]
            if bull_div:
                lines.append("### 🟢 吸籌信號（價跌量增/潛在吸籌）")
                lines.append("、".join(bull_div[:10]))
                lines.append("")

            # 4. 成交量異動
            vol_spike_threshold = THRESHOLDS.get("volume_spike", {}).get("threshold", 1.5)
            vol_spikes = [
                t for t, v in volume_signals.items()
                if v['volume_spike_ratio'] > vol_spike_threshold
            ]
            if vol_spikes:
                lines.append("### 🟡 成交量異動")
                lines.append("、".join(vol_spikes[:10]))
                lines.append("")

            # 5. OBV 趨勢強弱 - 只顯示代碼
            obv_min_trend = THRESHOLDS.get("obv_strong_trend", {}).get("min_abs_trend_pct", 5.0)
            obv_strong = [
                t for t, v in volume_signals.items()
                if abs(v['obv_trend_pct']) > obv_min_trend
            ]
            if obv_strong:
                lines.append("### 📈 OBV 強趨勢")
                lines.append("、".join(obv_strong[:10]))
                lines.append("")

            return "\n".join(lines) if lines else "無顯著量價信號"

    @staticmethod
    def _generate_changes(dashboard: DashboardData) -> str:
        """生成變化追蹤（需要有上期數據，這裡僅作示例框架）"""
        # 實際需要載入上期 JSON 對比，這裡返回佔位
        return f"*(對比上期 {dashboard.prev_report_date} 的數據功能待接入歷史 JSON)*"

    @staticmethod
    def _get_top_sectors(dashboard: DashboardData, n: int = 3) -> str:
        """獲取綜合排名前 N 的板塊"""
        all_metrics = []
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    if m.ticker not in INDIVIDUAL_STOCKS:
                        all_metrics.append(m)
        all_metrics.sort(key=lambda x: x.composite_rank, reverse=True)
        top = all_metrics[:n]
        return "、".join([f"{m.ticker} (Rank {int(m.composite_rank)})" for m in top])

    @staticmethod
    def _calc_breadth(dashboard: DashboardData) -> str:
        """計算市場廣度描述"""
        total = 0
        up = 0
        down = 0
        for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
            for items in section.values():
                for m in items:
                    total += 1
                    if m.rel_20d > 0:
                        up += 1
                    elif m.rel_20d < 0:
                        down += 1
        if total == 0:
            return "無數據"
        return f"上漲 {up}/{total} ({up/total*100:.0f}%)、下跌 {down}/{total} ({down/total*100:.0f}%)"

    @staticmethod
    def _get_volume_icon(m: MomentumMetrics) -> str:
        """根據量價信號返回圖標"""
        if m.obv_signal in ("strong_accumulation", "weak_accumulation"):
            return "🟢 吸籌"
        elif m.obv_signal in ("strong_exit", "weak_exit"):
            return "🔴 派發"
        elif m.obv_signal == "volume_spike":
            return "🟡 放量"
        elif m.divergence == "bearish_divergence":
            return "⚠️ 背離(熊)"
        elif m.divergence == "bullish_divergence":
            return "🔍 背離(牛)"
        else:
            return "⚪ 正常"

    @staticmethod
    def _generate_macro_table(dashboard: DashboardData) -> str:
        """生成大類資產表格 - 只顯示關鍵標的（核心10大資產）"""
        lines = []
        lines.append("```text")
        lines.append(f"{'代碼':<8} {'名稱':<10} {'價格':>8} {'1日%':>7} {'相對20日%':>10} {'相對60日%':>10} {'Rank':>5} {'量價':<10}")
        lines.append("-" * 80)
        
        # 只顯示核心標的
        CORE_MACRO = {
            "SPY": "標普500",
            "QQQ": "納斯達克",
            "IWM": "羅素2000",
            "TLT": "長債",
            "GLD": "黃金",
            "USO": "原油",
            "DBC": "商品指數",
            "IBIT": "比特幣",
            "XLU": "公用事業",  # 防守代表
            "XLV": "醫療",      # 防守代表
        }
        
        for cat, items in dashboard.assets.items():
            for m in items:
                if m.ticker in CORE_MACRO:
                    name = CORE_MACRO[m.ticker]
                    vol_icon = DashboardRenderer._get_volume_icon(m)
                    lines.append(f"{m.ticker:<8} {name:<10} {m.price:>8.2f} "
                                 f"{m.change_1d_pct*100:>+6.1f}% "
                                 f"{m.rel_20d*100:>+9.1f}% "
                                 f"{m.rel_60d*100:>+9.1f}% "
                                 f"{int(m.composite_rank):>5} {vol_icon:<10}")
        
        lines.append("```")
        lines.append("")
        
        # 添加一句文字總結，代替全部表格
        summary = DashboardRenderer._generate_macro_summary(dashboard)
        lines.append(f"📌 **一句話看大類**：{summary}")
        
        return "\n".join(lines)

    @staticmethod
    def _generate_macro_summary(dashboard: DashboardData) -> str:
        """生成大類資產的文字總結"""
        # 提取關鍵數據
        def find_ticker(ticker):
            for items in dashboard.assets.values():
                for m in items:
                    if m.ticker == ticker:
                        return m
            return None
        
        spy = find_ticker("SPY")
        qqq = find_ticker("QQQ")
        iwm = find_ticker("IWM")
        tlt = find_ticker("TLT")
        uso = find_ticker("USO")
        gld = find_ticker("GLD")
        ibit = find_ticker("IBIT")
        
        parts = []
        if spy:
            parts.append(f"大盤 {spy.rel_20d*100:+.1f}%")
        if qqq:
            parts.append(f"科技 {qqq.rel_20d*100:+.1f}%")
        if iwm:
            parts.append(f"小盤 {iwm.rel_20d*100:+.1f}%")
        if tlt:
            parts.append(f"長債 {tlt.rel_20d*100:+.1f}%")
        if uso:
            parts.append(f"原油 {uso.rel_20d*100:+.1f}%")
        if gld:
            parts.append(f"黃金 {gld.rel_20d*100:+.1f}%")
        if ibit:
            parts.append(f"比特幣 {ibit.rel_20d*100:+.1f}%")
        
        return "；".join(parts) if parts else "數據不足"


# ============================================================
# 主流程入口
# ============================================================
def run_dashboard(
    output_dir: str = "output",
    max_workers: int = 8,
    fetcher_type: str = "yahoo",
    api_key: str = None,
) -> DashboardData:
    """執行完整儀表板生成流程 - 支援 Polygon 失敗自動 fallback Yahoo"""
    import os
    from pathlib import Path
    
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    def _create_fetcher(ftype: str, key: str = None):
        """建立 fetcher，失敗時返回 None"""
        try:
            if ftype == "yahoo":
                return YahooFinanceFetcher()
            elif ftype == "akshare":
                return AkShareFetcher()
            elif ftype == "polygon":
                if not key:
                    key = os.getenv('POLYGON_API_KEY')
                if not key:
                    raise ValueError("POLYGON_API_KEY environment variable required for polygon fetcher")
                return PolygonFetcher(api_key=key)
            elif ftype == "mock":
                return MockFetcher()
            else:
                raise ValueError(f"Unknown fetcher: {ftype}")
        except Exception as e:
            logger.warning(f"Failed to create {ftype} fetcher: {e}")
            return None
    
    # 1. 初始化數據源（支援 fallback）
    fetcher = None
    actual_fetcher_type = fetcher_type
    
    if fetcher_type == "polygon":
        # Polygon 優先，失敗 fallback Yahoo
        fetcher = _create_fetcher("polygon", api_key)
        if fetcher is None:
            logger.warning("Polygon fetcher unavailable, falling back to Yahoo Finance...")
            fetcher = _create_fetcher("yahoo")
            actual_fetcher_type = "yahoo"
    else:
        fetcher = _create_fetcher(fetcher_type, api_key)
    
    if fetcher is None:
        raise RuntimeError("All fetchers failed to initialize")
    
    logger.info(f"Using data source: {actual_fetcher_type}")
    engine = MomentumEngine(fetcher, benchmark_ticker="SPY")

    # 2. 計算三大分頁
    logger.info("Calculating Assets universe...")
    assets_data, spy_benchmark, missing_assets = engine.calculate_batch(ASSETS_UNIVERSE, max_workers)

    logger.info("Calculating Structure universe...")
    structure_data, _, missing_structure = engine.calculate_batch(STRUCTURE_UNIVERSE, max_workers)

    logger.info("Calculating Thematic universe...")
    thematic_data, _, missing_thematic = engine.calculate_batch(THEMATIC_UNIVERSE, max_workers)

    # 收集所有缺失標的
    all_missing = list(set(missing_assets + missing_structure + missing_thematic))

    dashboard = DashboardData(
            generated_at=datetime.now(timezone.utc).isoformat(),
            report_date=datetime.now().strftime("%Y-%m-%d"),
            assets=assets_data,
            structure=structure_data,
            thematic=thematic_data,
            spy_benchmark=spy_benchmark,
            missing_tickers=all_missing,
        )
    
    # 3. 輸出三種格式
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    base = Path(output_dir) / f"momentum_dashboard_{ts}"
    
    # JSON
    with open(f"{base}.json", "w", encoding="utf-8") as f:
        f.write(dashboard.to_json())
    
    # Markdown
    md = DashboardRenderer.render_markdown(dashboard, spy_benchmark)
    with open(f"{base}.md", "w", encoding="utf-8") as f:
        f.write(md)
    
    # Parquet
    rows = []
    for section in [dashboard.assets, dashboard.structure, dashboard.thematic]:
        for cat, items in section.items():
            for m in items:
                rows.append(m.to_row())
    df = pd.DataFrame(rows, columns=[
        "ticker", "name", "price", "change_1d_pct", "sparkline_60d",
        "rank_20d", "rank_60d", "rank_120d", "composite_rank",
        "rel_5d", "rel_20d", "rel_60d", "rel_120d", "rel_ytd",
        "category", "tradetime"
    ])
    df.to_parquet(f"{base}.parquet", index=False)
    
    # latest symlinks
    for ext in [".json", ".md", ".parquet"]:
        latest = Path(output_dir) / f"momentum_dashboard_latest{ext}"
        if latest.exists() or latest.is_symlink():
            try:
                latest.unlink(missing_ok=True)
            except OSError:
                pass
        latest.symlink_to(f"{base}{ext}")
    
    logger.info(f"Dashboard generated: {base}.json/.md/.parquet")
    logger.info(f"Assets categories: {len(assets_data)}")
    logger.info(f"Structure categories: {len(structure_data)}")
    logger.info(f"Thematic categories: {len(thematic_data)}")
    total = sum(len(v) for v in assets_data.values())
    total += sum(len(v) for v in structure_data.values())
    total += sum(len(v) for v in thematic_data.values())
    logger.info(f"Total tickers: {total}")
    
    return dashboard


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Market Momentum Dashboard Generator")
    parser.add_argument("--output-dir", default="output", help="Output directory")
    parser.add_argument("--max-workers", type=int, default=8, help="Max parallel workers")
    parser.add_argument("--fetcher", choices=["yahoo", "akshare", "polygon", "mock"], 
                        default="yahoo", help="Data source")
    parser.add_argument("--api-key", help="Polygon API key (or use POLYGON_API_KEY env)")
    args = parser.parse_args()
    
    run_dashboard(
        output_dir=args.output_dir,
        max_workers=args.max_workers,
        fetcher_type=args.fetcher,
        api_key=args.api_key,
    )


if __name__ == "__main__":
    main()
