#!/usr/bin/env python3
"""
美股動量排名掃描器
計算 20R/60R/120R/Rank 並分四類輸出：
1. 20R和60R同時在75-89但120R在80以下（底部反轉 1）
2. 20R和60R同時在90以上但120R在80以下（底部反轉 2）
3. 總Rank >= 90（超強勢）
4. 貼近 200日均線（全掃描池篩選：價格在 SMA200 上方且距離 ≤ MOMENTUM_CAT4_NEAR_MAX%，預設 20；斜率為正）
排序：類別 1/2/3 按 Rank 從高到低；類別 4 按 DistToSMA200 升序（越貼近越前），同距則 VWAPDev 升序
"""

import argparse
import json
import math
import os
import random
import signal
import sys
import time
import traceback
from datetime import datetime, timedelta, timezone
from io import StringIO
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
import pandas as pd
import yfinance as yf

NASDAQ_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
OTHER_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
UA = "Mozilla/5.0 (X11; Linux x86_64) Hermes-Agent/1.0"

# 動量窗口
MOMENTUM_WINDOWS = [20, 60, 120]
SPY_SYMBOL = "SPY"

# 掃描參數
MIN_LOOKBACK_DAYS = 200  # 至少需要 200 個交易日數據
LIQUIDITY_THRESHOLD = 20_000_000  # 20日均交易額門檻

# ===== 快取設定 =====
CACHE_DIR = Path(__file__).resolve().parent.parent / 'data' / 'cache' / 'yfinance'
CACHE_DIR.mkdir(parents=True, exist_ok=True)
# 可用環境變數覆蓋：export MOMENTUM_CACHE_KEEP_DAYS=365
CACHE_DAYS_KEEP = int(os.environ.get('MOMENTUM_CACHE_KEEP_DAYS', '365'))


def _hard_timeout_handler(signum, frame):
    raise TimeoutError('hard timeout waiting for yfinance download')


def run_with_hard_timeout(seconds, fn):
    previous = signal.getsignal(signal.SIGALRM)
    signal.signal(signal.SIGALRM, _hard_timeout_handler)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        return fn()
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def fetch_text(url: str) -> str:
    req = Request(url, headers={"User-Agent": UA})
    with urlopen(req, timeout=60) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_nasdaq_listed(text: str) -> pd.DataFrame:
    df = pd.read_csv(StringIO(text), sep="|")
    df = df[df["Symbol"].notna()]
    df = df[df["Symbol"] != "File Creation Time"]
    df["source"] = "nasdaq"
    df["name"] = df["Security Name"].fillna("")
    df["etf"] = df["ETF"].fillna("N").astype(str).str.upper().eq("Y")
    df["test_issue"] = df["Test Issue"].fillna("N").astype(str).str.upper().eq("Y")
    return df[["Symbol", "name", "etf", "test_issue", "source"]]


def parse_other_listed(text: str) -> pd.DataFrame:
    df = pd.read_csv(StringIO(text), sep="|")
    df = df[df["ACT Symbol"].notna()]
    df = df[df["ACT Symbol"] != "File Creation Time"]
    df["source"] = "other"
    df["name"] = df["Security Name"].fillna("")
    df["etf"] = df["ETF"].fillna("N").astype(str).str.upper().eq("Y")
    df["test_issue"] = df["Test Issue"].fillna("N").astype(str).str.upper().eq("Y")
    return df.rename(columns={"ACT Symbol": "Symbol"})[["Symbol", "name", "etf", "test_issue", "source"]]


BAD_PATTERNS = [
    " warrant", " warrants", " right", " rights", " unit", " units", " preferred", " depositary", " depository",
    " adr", " ads", " note", " notes", " bond", " etn", " nextshares", " when issued", " due ", " rate ",
    " income cap", " preferred stock", " preference", " senior note", " trust preferred"
]
GOOD_STOCK_PATTERNS = [
    " common stock", " common shares", " ordinary shares", " common share", " ordinary share", " class a common", " class b common"
]
BAD_SYMBOL_SUFFIXES = ('-V', '.V', '-WI', '.WI', '-WD', '.WD', '-WS', '.WS', '-W', '.W', '-U', '.U', '-R', '.R', '-RT', '.RT', '-P', '.P')
BAD_SYMBOL_SUBSTRINGS = ('^', '/', '=')

DEFAULT_BAD_SYMBOLS_FILE = Path(__file__).resolve().parent / 'data' / 'universe' / 'yahoo_bad_symbols.txt'


def load_known_bad_symbols(path: Path | None = None) -> set[str]:
    target = Path(path) if path else DEFAULT_BAD_SYMBOLS_FILE
    if not target.exists():
        return set()
    out = set()
    for raw in target.read_text(encoding='utf-8').splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        upper = line.upper()
        out.add(upper)
        out.add(upper.replace('.', '-'))
    return out


KNOWN_BAD_SYMBOLS = load_known_bad_symbols()


def is_probably_yahoo_friendly_symbol(symbol: str) -> bool:
    sym = str(symbol or '').upper().strip()
    if not sym:
        return False
    yahoo_sym = yahoo_symbol(sym)
    if sym in KNOWN_BAD_SYMBOLS or yahoo_sym in KNOWN_BAD_SYMBOLS:
        return False
    if any(ch in sym for ch in ["$", "+", "*"]):
        return False
    if any(token in sym for token in BAD_SYMBOL_SUBSTRINGS):
        return False
    if any(sym.endswith(suffix) for suffix in BAD_SYMBOL_SUFFIXES):
        return False
    if any(yahoo_sym.endswith(suffix.replace('.', '-')) for suffix in BAD_SYMBOL_SUFFIXES):
        return False
    return True


def is_regular_security(symbol: str, name: str, is_etf: bool, test_issue: bool) -> bool:
    if not symbol or test_issue:
        return False
    sym = symbol.upper()
    if not is_probably_yahoo_friendly_symbol(sym):
        return False
    lname = f" {str(name).lower()} "
    if is_etf:
        if any(x in lname for x in ["etn", "exchange traded note", "nextshares", "trust preferred"]):
            return False
        return True
    if any(p in lname for p in BAD_PATTERNS):
        return False
    if " fund" in lname or " trust" in lname or " acquisition" in lname or " acquisition corp" in lname:
        return False
    if any(p in lname for p in GOOD_STOCK_PATTERNS):
        return True
    if any(token in lname for token in [" class a", " class b", " class c", " ordinary", " common"]):
        return True
    return False


def yahoo_symbol(sym: str) -> str:
    return sym.replace('.', '-')


def chunked(seq, n):
    for i in range(0, len(seq), n):
        yield seq[i:i+n]


def split_into_shards(seq, shard_count):
    if shard_count <= 1 or len(seq) <= 1:
        return [list(seq)] if seq else []
    shard_count = max(1, min(int(shard_count), len(seq)))
    base = len(seq) // shard_count
    extra = len(seq) % shard_count
    out = []
    start = 0
    for idx in range(shard_count):
        size = base + (1 if idx < extra else 0)
        end = start + size
        if start < len(seq):
            out.append(list(seq[start:end]))
        start = end
    return out


def append_log(stderr_path: str, message: str):
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(stderr_path, 'a', encoding='utf-8') as f:
        f.write(f"[{ts}] {message}\n")


# ===== 快取輔助函數 =====
# 復權口徑標記：2026-12 起統一前復權（yfinance auto_adjust=True）。
# 舊快取係 raw 價；口徑不符就視快取無效、重新下載（防止混合口徑污染動量計算）。
CACHE_BASIS = 'fwd1'
CACHE_BASIS_FILE = CACHE_DIR / '_basis.json'


def _cache_basis_ok() -> bool:
    try:
        return json.loads(CACHE_BASIS_FILE.read_text(encoding='utf-8')).get('basis') == CACHE_BASIS
    except Exception:
        return False


def _mark_cache_basis() -> None:
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        CACHE_BASIS_FILE.write_text(json.dumps({'basis': CACHE_BASIS}), encoding='utf-8')
    except Exception:
        pass


def load_cached_bars(symbol: str) -> pd.DataFrame | None:
    """載入快取，若檔案不存在或損壞或口徑不符則回傳 None"""
    if not _cache_basis_ok():
        return None
    cache_path = CACHE_DIR / f"{symbol}.parquet"
    if not cache_path.exists():
        return None
    try:
        df = pd.read_parquet(cache_path)
        df['Date'] = pd.to_datetime(df['Date']).dt.tz_localize(None)
        return df
    except Exception:
        return None


def save_cached_bars(symbol: str, df: pd.DataFrame) -> None:
    """儲存快取：與現有快取合併（按日期去重、保留較新列），唔覆蓋甩歷史數據。

    舊版直接覆蓋：stage1（1mo，約20行）寫入後會洗甩 stage2（1y，250+行）嘅快取，
    令下一次 run 要重新下載全年數據，好易觸發 Yahoo rate limit。
    合併之後，stage1 嘅小更新只係「刷新」last_date，歷史數據保留。
    """
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    # 先判斷舊快取口徑，先mark marker —— 否則第一次跑時 load 會通過檢查、
    # 將 raw 舊數據同前復權新數據合併成混合口徑
    basis_was_ok = _cache_basis_ok()
    cache_path = CACHE_DIR / f"{symbol}.parquet"
    old = load_cached_bars(symbol) if basis_was_ok else None
    if old is not None and not old.empty:
        df = pd.concat([old, df], ignore_index=True)
        df = df.drop_duplicates(subset=['Date'], keep='last').sort_values('Date').reset_index(drop=True)
    df = trim_to_rolling_window(df)
    df.to_parquet(cache_path, index=False)
    _mark_cache_basis()


def _last_trading_day(ref_date):
    """最近交易日的近似值：週末退回週五（不計假日，寧鬆勿緊）。

    舊版快取新鲜度用「>= 昨日」，週末／假日時最後交易日嘅快取永遠被判过期，
    強制全量重下載（CI 的 both 模式正好喺週末行，風險疊加）。
    """
    d = ref_date
    while d.weekday() >= 5:  # 5=週六 6=週日
        d -= timedelta(days=1)
    return d


def trim_to_rolling_window(df: pd.DataFrame, days: int = CACHE_DAYS_KEEP) -> pd.DataFrame:
    """只保留最近 N 天的資料"""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).date()
    df['DateOnly'] = pd.to_datetime(df['Date']).dt.date
    df = df[df['DateOnly'] >= cutoff].copy()
    df = df.drop(columns=['DateOnly'])
    return df


# ===== 降級數據源：Yahoo v8 chart API =====
# yf.download 俾 Yahoo rate limit／封锁時（YFRateLimitError 等）逐檔降級用。
# 同 build_report.py 同一條 chart API 源（帶瀏覽器 UA＋Referer），實測 CI runner 行得通。
_PERIOD_UNIT_DAYS = {'d': 1, 'w': 7, 'mo': 30, 'y': 365}
CHART_API_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36")


def _period_to_days(period: str) -> int:
    """'1mo'→30、'1y'→365、'2y'→730、'max'→1825"""
    p = (period or '1y').strip().lower()
    if p == 'max':
        return 365 * 5
    digits = ''.join(ch for ch in p if ch.isdigit())
    n = int(digits) if digits else 1
    return n * _PERIOD_UNIT_DAYS.get(p[-1] if p else 'y', 30)


def fetch_bars_chart_api(symbol: str, start_dt, stderr_path: str,
                         phase: str = 'DOWNLOAD') -> pd.DataFrame | None:
    """直接調 Yahoo v8 chart API 攞日 K（yf.download 失败時嘅逐檔降級）。"""
    from urllib.parse import quote
    end_ts = int(time.time())
    start_ts = int(datetime.combine(start_dt, datetime.min.time(),
                                    tzinfo=timezone.utc).timestamp())
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{quote(symbol)}"
           f"?period1={start_ts}&period2={end_ts}&interval=1d&events=div,splits")
    for attempt in range(3):
        try:
            req = Request(url, headers={
                "User-Agent": CHART_API_UA,
                "Accept": "application/json, text/plain, */*",
                "Referer": "https://finance.yahoo.com/",
            })
            with urlopen(req, timeout=30) as resp:
                payload = json.loads(resp.read().decode('utf-8'))
            chart = (payload or {}).get('chart') or {}
            if chart.get('error'):
                append_log(stderr_path, f"{phase}_FALLBACK_YAHOO_ERR {symbol}: {chart['error']}")
                return None
            result = (chart.get('result') or [{}])[0]
            ts = result.get('timestamp') or []
            quote_arr = (result.get('indicators') or {}).get('quote') or [{}]
            if not ts or not quote_arr:
                append_log(stderr_path, f"{phase}_FALLBACK_EMPTY {symbol}")
                return None
            q = quote_arr[0]
            n = len(ts)
            rows = []
            for i, epoch in enumerate(ts):
                close = (q.get('close') or [None] * n)[i]
                if close is None:
                    continue

                def _fill(key, _i=i, _n=n, _q=q):
                    v = (_q.get(key) or [None] * _n)[_i]
                    return close if v is None else v

                rows.append({
                    'Date': pd.Timestamp(datetime.fromtimestamp(epoch, tz=timezone.utc)
                                         .replace(tzinfo=None)).normalize(),
                    'Open': float(_fill('open')),
                    'High': float(_fill('high')),
                    'Low': float(_fill('low')),
                    'Close': float(close),
                    'Volume': int((q.get('volume') or [0] * n)[i] or 0),
                })
            if not rows:
                append_log(stderr_path, f"{phase}_FALLBACK_NOROWS {symbol}")
                return None
            df = pd.DataFrame(rows, columns=['Date', 'Open', 'High', 'Low', 'Close', 'Volume'])
            append_log(stderr_path, f"{phase}_FALLBACK_OK {symbol} rows={len(df)}")
            return df
        except Exception as e:
            append_log(stderr_path, f"{phase}_FALLBACK_RETRY {symbol} attempt={attempt + 1}: {e}")
            time.sleep(1.5 * (attempt + 1) + random.uniform(0, 1))
    return None


def download_bars(symbols, period, stderr_path, batch=200, phase='DOWNLOAD'):
    """
    支援「滾動視窗增量快取」的批次下載器
    - 若有快取：只下載缺失的日期區間（從快取最後日期到今天）
    - 若無快取：下載完整 1 年資料（使用 period 參數）
    - 合併後自動修剪至最近 CACHE_DAYS_KEEP 天
    """
    frames = {}
    misses = set()

    today_dt = datetime.now(timezone.utc).date()
    cutoff_dt = today_dt - timedelta(days=CACHE_DAYS_KEEP)

    # ----- 第一步：分類 -----
    full_download_list = []   # 完全沒有快取或行數不足 → 需要完整下載
    update_list = []          # 有快取但太舊 → 需要增量更新（帶入最後日期）

    # 新鲜度基準＝最近交易日（週末退回週五）。舊版用「>= 昨日」，
    # 週末／假日時連最新嘅快取都被判过期 → 全量重下載 → 易撞 rate limit。
    fresh_ref = _last_trading_day(today_dt)

    for sym in symbols:
        cached_df = load_cached_bars(sym)
        if cached_df is None or cached_df.empty:
            full_download_list.append(sym)
        else:
            last_date = pd.to_datetime(cached_df['Date']).max().date()
            rows = len(cached_df)
            if last_date >= fresh_ref and rows >= MIN_LOOKBACK_DAYS:
                # 快取新鲜且行數足夠 → 直接使用
                frames[sym] = cached_df
            elif rows >= MIN_LOOKBACK_DAYS:
                # 数据旧但行數足夠 → 增量更新（舊版呢啲全入 full_download，update_list 永遠係空）
                update_list.append((sym, last_date))
            else:
                # 行數不足 → 無法增量更新，需要完整重新下載
                append_log(stderr_path, f"{phase}_CACHE_INSUFFICIENT_ROWS {sym}: rows={rows} < MIN_LOOKBACK_DAYS={MIN_LOOKBACK_DAYS}, will full re-download")
                full_download_list.append(sym)

    append_log(stderr_path,
               f"{phase}_CACHE_STATUS: full_download={len(full_download_list)}, "
               f"update={len(update_list)}, cache_hit={len(frames)}")

    # ----- 第二步：完整下載（首次或快取遺失） -----
    if full_download_list:
        total_batches = max(1, math.ceil(len(full_download_list) / batch))
        for group_idx, group in enumerate(chunked(full_download_list, batch), start=1):
            append_log(stderr_path, f"{phase}_FULL_BATCH {group_idx}/{total_batches} size={len(group)}")
            time.sleep(0.5 + random.uniform(0.0, 0.5))

            try:
                data = yf.download(
                    tickers=' '.join(group),
                    period=period,
                    interval='1d',
                    auto_adjust=True,   # 前復權（統一口径；舊版 False=raw 價，拆股/派息會扭曲動量窗口）
                    group_by='ticker',
                    progress=False,
                    threads=False,
                    prepost=False,
                    timeout=30,
                )
            except Exception as e:
                append_log(stderr_path, f"{phase}_FULL_ERROR: {e}")
                misses.update(group)
                continue

            # 解析並儲存
            for sym in group:
                try:
                    if isinstance(data.columns, pd.MultiIndex):
                        if sym in data.columns.levels[0]:
                            df = data[sym].reset_index()
                        else:
                            misses.add(sym)
                            continue
                    else:
                        df = data.reset_index()

                    # 標準化欄位
                    df = df.rename(columns={df.columns[0]: 'Date'})
                    df = df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']]
                    df['Date'] = pd.to_datetime(df['Date']).dt.tz_localize(None)
                    df = df.dropna(subset=['Close'])

                    if df.empty:
                        misses.add(sym)
                        continue

                    # 修剪至一年內
                    df = trim_to_rolling_window(df)
                    save_cached_bars(sym, df)
                    frames[sym] = df

                except Exception as e:
                    append_log(stderr_path, f"{phase}_FULL_PARSE_ERROR {sym}: {e}")
                    misses.add(sym)

            # ----- yfinance 失敗/缺失 → chart API 逐檔降級 -----
            fb_syms = [s for s in group if s in misses]
            if fb_syms:
                append_log(stderr_path, f"{phase}_FALLBACK_BATCH {group_idx}/{total_batches} symbols={len(fb_syms)}")
                fb_start = today_dt - timedelta(days=_period_to_days(period))
                for sym in fb_syms:
                    time.sleep(0.2 + random.uniform(0.0, 0.3))
                    df_fb = fetch_bars_chart_api(sym, fb_start, stderr_path, phase)
                    if df_fb is None:
                        continue
                    try:
                        df_fb = trim_to_rolling_window(df_fb)
                        save_cached_bars(sym, df_fb)
                        frames[sym] = df_fb
                        misses.discard(sym)
                    except Exception as e:
                        append_log(stderr_path, f"{phase}_FALLBACK_SAVE_ERROR {sym}: {e}")

    # ----- 第三步：增量更新（有快取但資料太舊） -----
    if update_list:
        update_symbols = [sym for sym, _ in update_list]
        total_batches = max(1, math.ceil(len(update_symbols) / batch))
        for group_idx, group in enumerate(chunked(update_symbols, batch), start=1):
            # 找出該批中「最早的最後日期」
            min_last_date = min([last_date for sym, last_date in update_list if sym in group])
            # 下載起點：從「最早最後日期 - 1 天」開始（重疊 1 天以防缺口）
            start_dl = min_last_date - timedelta(days=1)
            # 若起點早於一年前，則設為一年前（避免下載過多）
            if start_dl < cutoff_dt:
                start_dl = cutoff_dt

            # 若起點已經大於等於今天，則跳過
            if start_dl >= today_dt:
                append_log(stderr_path, f"{phase}_INCR_SKIP batch={group_idx} start={start_dl} >= today")
                continue

            append_log(stderr_path, f"{phase}_INCR_BATCH {group_idx}/{total_batches} "
                                   f"size={len(group)} from {start_dl} to {today_dt}")
            time.sleep(0.5 + random.uniform(0.0, 0.5))

            try:
                data = yf.download(
                    tickers=' '.join(group),
                    start=start_dl.strftime('%Y-%m-%d'),
                    end=(today_dt + timedelta(days=1)).strftime('%Y-%m-%d'),
                    interval='1d',
                    auto_adjust=True,   # 前復權（統一口径；舊版 False=raw 價，拆股/派息會扭曲動量窗口）
                    group_by='ticker',
                    progress=False,
                    threads=False,
                    prepost=False,
                    timeout=30,
                )
            except Exception as e:
                append_log(stderr_path, f"{phase}_INCR_ERROR: {e}")
                misses.update(group)
                continue

            # 解析並合併
            for sym in group:
                try:
                    # 解析下載的 DataFrame
                    if isinstance(data.columns, pd.MultiIndex):
                        if sym in data.columns.levels[0]:
                            new_df = data[sym].reset_index()
                        else:
                            # 下載失敗，保留舊快取
                            old_df = load_cached_bars(sym)
                            if old_df is not None:
                                frames[sym] = old_df
                            else:
                                misses.add(sym)
                            continue
                    else:
                        new_df = data.reset_index()

                    # 標準化
                    new_df = new_df.rename(columns={new_df.columns[0]: 'Date'})
                    new_df = new_df[['Date', 'Open', 'High', 'Low', 'Close', 'Volume']]
                    new_df['Date'] = pd.to_datetime(new_df['Date']).dt.tz_localize(None)
                    new_df = new_df.dropna(subset=['Close'])

                    if new_df.empty:
                        # 下載無資料，保留舊快取
                        old_df = load_cached_bars(sym)
                        if old_df is not None:
                            frames[sym] = old_df
                        else:
                            misses.add(sym)
                        continue

                    # 合併舊資料
                    old_df = load_cached_bars(sym)
                    if old_df is not None:
                        combined = pd.concat([old_df, new_df], ignore_index=True)
                        combined = combined.drop_duplicates(subset=['Date']).sort_values('Date')
                    else:
                        combined = new_df

                    # 修剪至一年內
                    combined = trim_to_rolling_window(combined)
                    save_cached_bars(sym, combined)
                    frames[sym] = combined

                except Exception as e:
                    append_log(stderr_path, f"{phase}_INCR_PARSE_ERROR {sym}: {e}")
                    # 保留舊快取
                    old_df = load_cached_bars(sym)
                    if old_df is not None:
                        frames[sym] = old_df
                    else:
                        misses.add(sym)

            # ----- yfinance 失敗/缺失 → chart API 逐檔降級（合併舊快取）-----
            fb_syms = [s for s in group if s in misses]
            if fb_syms:
                append_log(stderr_path, f"{phase}_FALLBACK_BATCH {group_idx}/{total_batches} symbols={len(fb_syms)}")
                for sym in fb_syms:
                    time.sleep(0.2 + random.uniform(0.0, 0.3))
                    df_fb = fetch_bars_chart_api(sym, start_dl, stderr_path, phase)
                    if df_fb is None:
                        continue
                    try:
                        old_df = load_cached_bars(sym)
                        if old_df is not None:
                            combined = pd.concat([old_df, df_fb], ignore_index=True)
                            combined = combined.drop_duplicates(subset=['Date']).sort_values('Date')
                        else:
                            combined = df_fb
                        combined = trim_to_rolling_window(combined)
                        save_cached_bars(sym, combined)
                        frames[sym] = combined
                        misses.discard(sym)
                    except Exception as e:
                        append_log(stderr_path, f"{phase}_FALLBACK_SAVE_ERROR {sym}: {e}")

    # 回傳所有成功載入的資料（含快取和更新）
    return frames, misses


def calculate_momentum_ranks(price_data: dict, spy_data: pd.DataFrame) -> pd.DataFrame:
    """
    計算所有標的的動量排名
    Returns DataFrame with columns: Symbol, Price, 1D%, 20R, 60R, 120R, Rank, REL20, REL60, REL120,
    High120, VWAP120, SMA200, BreakoutPct, VWAPDev, DistToSMA200
    """
    # 計算 SPY 的各窗口報酬率
    spy_close = spy_data['Close'].astype(float).values
    if len(spy_close) < max(MOMENTUM_WINDOWS) + 5:
        raise ValueError("SPY 數據不足")

    spy_returns = {}
    for window in MOMENTUM_WINDOWS:
        if len(spy_close) > window:
            spy_returns[window] = (spy_close[-1] / spy_close[-window-1] - 1.0) * 100.0
        else:
            spy_returns[window] = 0.0

    # 計算每個標的的報酬率和超額報酬
    results = []
    for sym, df in price_data.items():
        if len(df) < max(MOMENTUM_WINDOWS) + 5:
            continue
        close = df['Close'].astype(float).values
        high = df['High'].astype(float).values
        volume = df['Volume'].astype(float).values
        if len(close) < max(MOMENTUM_WINDOWS) + 5:
            continue

        # 當日價格和漲跌幅
        price_today = float(close[-1])
        price_prev = float(close[-2])
        pct_1d = (price_today / price_prev - 1.0) * 100.0

        # 各窗口報酬率
        returns = {}
        excess_returns = {}
        for window in MOMENTUM_WINDOWS:
            if len(close) > window:
                ret = (close[-1] / close[-window-1] - 1.0) * 100.0
                returns[window] = ret
                excess_returns[window] = ret - spy_returns[window]
            else:
                returns[window] = 0.0
                excess_returns[window] = 0.0

        # 計算 120日最高價、VWAP、突破幅度、VWAP偏離度
        lookback_120 = min(120, len(close))
        high_120 = float(high[-lookback_120:].max())
        vwap_120 = float((close[-lookback_120:] * volume[-lookback_120:]).sum() / volume[-lookback_120:].sum())
        
        # 計算 200日均線 (SMA200)
        lookback_200 = min(200, len(close))
        sma_200 = float(close[-lookback_200:].mean())
        
        # 計算 200日均線斜率 (SMA200 線本身的斜率，近 20 日)
        # 先計算 SMA200 序列，再取近 20 日做線性回歸
        slope_lookback = min(20, lookback_200)
        if slope_lookback >= 2:
            # 計算 SMA200 序列
            sma_200_series = pd.Series(close).rolling(window=200, min_periods=1).mean().values
            # 取近 slope_lookback 日的 SMA200 值
            sma_200_recent = sma_200_series[-slope_lookback:]
            x = np.arange(slope_lookback)
            y = sma_200_recent
            slope_200 = float(np.polyfit(x, y, 1)[0])  # SMA200 線的斜率
        else:
            slope_200 = 0.0
        
        # 突破幅度：只有當收盤價 > 120日最高價時才算突破
        if price_today > high_120:
            breakout_pct = (price_today / high_120 - 1.0) * 100.0
        else:
            breakout_pct = 0.0  # 未突破，設為 0
        
        # 距離 200日均線的百分比 (正值 = 價格在均線上方)
        dist_to_sma200 = (price_today / sma_200 - 1.0) * 100.0
        
        # VWAP偏離度
        vwap_dev = abs(price_today / vwap_120 - 1.0) * 100.0

        results.append({
            'Symbol': sym,
            'Price': round(price_today, 2),
            '1D%': round(pct_1d, 2),
            'REL20': round(excess_returns[20], 2),
            'REL60': round(excess_returns[60], 2),
            'REL120': round(excess_returns[120], 2),
            'excess_20': excess_returns[20],
            'excess_60': excess_returns[60],
            'excess_120': excess_returns[120],
            'High120': round(high_120, 2),
            'VWAP120': round(vwap_120, 2),
            'SMA200': round(sma_200, 2),
            'SMA200Slope': round(slope_200, 6),
            'BreakoutPct': round(breakout_pct, 2),
            'VWAPDev': round(vwap_dev, 2),
            'DistToSMA200': round(dist_to_sma200, 2),
        })

    if not results:
        return pd.DataFrame()

    df_results = pd.DataFrame(results)

    # 計算百分位排名 (1-99, 越大越強)
    for window in MOMENTUM_WINDOWS:
        col_excess = f'excess_{window}'
        col_rank = f'{window}R'
        # 使用 rank(pct=True) 得到 0-1 百分位，再轉為 1-99
        df_results[col_rank] = (df_results[col_excess].rank(pct=True, method='min') * 99).clip(1, 99).round(0).astype(int)

    # 計算綜合 Rank = 0.2*20R + 0.4*60R + 0.4*120R
    df_results['Rank'] = (0.2 * df_results['20R'] + 0.4 * df_results['60R'] + 0.4 * df_results['120R']).round(1)

    # 排序：Rank 從高到低
    df_results = df_results.sort_values('Rank', ascending=False).reset_index(drop=True)

    # 只保留需要的欄位（包含新增的突破/籌碼/均線欄位）
    output_cols = ['Symbol', 'Price', '1D%', '20R', '60R', '120R', 'Rank', 'REL20', 'REL60', 'REL120', 'High120', 'VWAP120', 'SMA200', 'SMA200Slope', 'BreakoutPct', 'VWAPDev', 'DistToSMA200']
    return df_results[output_cols]


# ========== 以下是顶层函数（已修正缩进） ==========

def filter_categories(df: pd.DataFrame, breakout_threshold: float = 5.0) -> dict:
    """依照四個條件分類"""
    if df.empty:
        return {
            'category1_20R60R_75_89_120R_lt80': df.copy(),
            'category2_20R60R_ge90_120R_lt80': df.copy(),
            'category3_rank_ge90': df.copy(),
            'category4_near_sma200': df.copy(),
        }

    # 1. 20R和60R同時在75-89但120R在80以下
    cat1 = df[
        (df['20R'] >= 75) & (df['20R'] <= 89) &
        (df['60R'] >= 75) & (df['60R'] <= 89) &
        (df['120R'] < 80)
    ].copy()

    # 2. 20R和60R同時在90以上但120R在80以下
    cat2 = df[
        (df['20R'] >= 90) &
        (df['60R'] >= 90) &
        (df['120R'] < 80)
    ].copy()

    # 3. 總Rank >= 90
    cat3 = df[df['Rank'] >= 90].copy()

    # 都按 Rank 從高到低排序
    for cat in [cat1, cat2, cat3]:
        cat.sort_values('Rank', ascending=False, inplace=True)

    # 4. 貼近 200日均線：從【全部掃描標的】中篩選（舊版只從 cat1-3 候選篩，
    #    實測 ETF 池掃描時 cat1-3 冇一档貼近 SMA200 → cat4 成個空；
    #    全池其實有幾十檔貼近，例如 dist=0.15%）
    # 條件：價格在 200日均線之上且「距離 ≤ 上限」（貼近字面化，舊版無上限，
    #       結果高出 SMA200 150% 的股票都入列）、200日均線斜率為正、
    #       按距離升序（越接近越前）、VWAPDev 升序（越接近 VWAP 越前）
    # 上限可經 MOMENTUM_CAT4_NEAR_MAX 覆蓋（百分比，預設 20）
    near_max = float(os.environ.get('MOMENTUM_CAT4_NEAR_MAX', '20'))
    all_candidates = df
    cat4 = all_candidates[
        (all_candidates['DistToSMA200'] > 0) &          # 價格在 200日均線之上
        (all_candidates['DistToSMA200'] <= near_max) &  # 且真的「貼近」（≤ 上限）
        (all_candidates['SMA200Slope'] > 0)             # 200日均線斜率為正
    ].copy()
    # 排序：先按距離 200日均線升序（越接近越前），再按 VWAPDev 升序
    cat4 = cat4.sort_values(['DistToSMA200', 'VWAPDev'], ascending=[True, True])

    return {
        'category1_20R60R_75_89_120R_lt80': cat1,
        'category2_20R60R_ge90_120R_lt80': cat2,
        'category3_rank_ge90': cat3,
        'category4_near_sma200': cat4,
    }


def compute_watchlist(momentum_df, price_data, spy_data, sector_by_symbol, cap=40):
    """突破前 watchlist（凍結口徑，2026-12-08；要「提早發現」而唔係漲咗先知）。

    四條件（各佔一票）：
      C1 貼近/微高於200日線：0 ≤ DistToSMA200 ≤ 15（未大幅延伸）
      C2 中期趨勢未壞：SMA200Slope > 0
      C3 波動收縮：近10日報酬 stdev ≤ 0.8 × 前段（-30..-10日）stdev
      C4 RS 拐點：相對 SPY 的 20 日超額報酬比 10 日前改善
    score = 满足条件数；score ≥ 3 入列；按 (score 降, dist 升) 排，cap 截斷。
    """
    if momentum_df is None or spy_data is None:
        return []
    spy_closes = spy_data['Close'].astype(float).values
    if len(spy_closes) < 32:
        return []

    def spy_rel20(offset):
        i = len(spy_closes) - offset
        if i - 21 < 0:
            return None
        return spy_closes[i - 1] / spy_closes[i - 21] - 1

    rows = []
    for _, r in momentum_df.iterrows():
        sym = r['Symbol']
        df = price_data.get(sym)
        if df is None or len(df) < 60:
            continue
        dist = float(r['DistToSMA200'])
        slope = float(r['SMA200Slope'])
        c1 = 0 <= dist <= 15
        c2 = slope > 0
        closes = df['Close'].astype(float).values
        c3 = False
        contract = None
        ret = np.diff(closes) / closes[:-1]
        if len(ret) >= 30:
            v10 = float(np.std(ret[-10:]))
            vprev = float(np.std(ret[-30:-10]))
            if vprev > 0:
                contract = v10 / vprev
                c3 = contract <= 0.8
        c4 = False
        rs_delta = None
        i = len(closes)

        def rel20_at(off):
            j = i - off
            if j - 21 < 0:
                return None
            return closes[j - 1] / closes[j - 21] - 1

        r0, r10 = rel20_at(0), rel20_at(10)
        s0, s10 = spy_rel20(0), spy_rel20(10)
        if None not in (r0, r10, s0, s10):
            rs_delta = (r0 - s0) - (r10 - s10)
            c4 = rs_delta > 0
        score = int(c1) + int(c2) + int(c3) + int(c4)
        if score < 3:
            continue
        rows.append({
            'Symbol': sym,
            'sector': sector_by_symbol.get(sym, ''),
            'DistToSMA200': round(dist, 2),
            'SMA200Slope': round(slope, 6),
            'vol_contract_ratio': round(contract, 3) if contract is not None else None,
            'rs_delta': round(rs_delta * 100, 2) if rs_delta is not None else None,
            'Rank': float(r['Rank']),
            'score': score,
            'flags': {'near_sma200': c1, 'slope_up': c2,
                      'vol_contract': c3, 'rs_inflect': c4},
        })
    rows.sort(key=lambda x: (-x['score'], x['DistToSMA200']))
    return rows[:cap]


def generate_report(categories: dict, scan_info: dict) -> str:
    """生成 Markdown 簡報"""
    lines = []

    lines.append("📊 **美股動量排名週報**")
    lines.append("")
    lines.append(f"📅 掃描日期：{scan_info.get('scan_date', '未知')}")
    lines.append(f"🔢 掃描標的數：{scan_info.get('universe_total', 0)}")
    lines.append(f"✅ 有效數據：{scan_info.get('valid_count', 0)}")
    lines.append(f"📈 數據來源：Nasdaq Trader + Yahoo Finance (yfinance)")
    lines.append("")
    lines.append("---")
    lines.append("")

    # 類別 1
    cat1 = categories['category1_20R60R_75_89_120R_lt80']
    lines.append("底部反轉 1")
    lines.append("")
    if len(cat1) > 0:
        lines.append("| 代碼 | 20R | 60R | 120R | Rank |")
        lines.append("|------|-----|-----|------|------|")
        for _, row in cat1.iterrows():
            lines.append(f"| {row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f} |")
    else:
        lines.append("*無符合條件標的*")
    lines.append("")

    # 類別 2
    cat2 = categories['category2_20R60R_ge90_120R_lt80']
    lines.append("底部反轉 2")
    lines.append("")
    if len(cat2) > 0:
        lines.append("| 代碼 | 20R | 60R | 120R | Rank |")
        lines.append("|------|-----|-----|------|------|")
        for _, row in cat2.iterrows():
            lines.append(f"| {row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f} |")
    else:
        lines.append("*無符合條件標的*")
    lines.append("")

    # 類別 3
    cat3 = categories['category3_rank_ge90']
    lines.append("超強勢")
    lines.append("")
    if len(cat3) > 0:
        lines.append("| 代碼 | 20R | 60R | 120R | Rank |")
        lines.append("|------|-----|-----|------|------|")
        for _, row in cat3.iterrows():
            lines.append(f"| {row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f} |")
    else:
        lines.append("*無符合條件標的*")
    lines.append("")

    # 類別 4：貼近 200日均線 / 籌碼密集
    cat4 = categories.get('category4_near_sma200', pd.DataFrame())
    lines.append(f"## 📈 貼近 200日均線 / 籌碼密集（價格在 SMA200 上方，斜率為正） （共 {len(cat4)} 檔）")
    lines.append("")
    if len(cat4) > 0:
        lines.append("| 代碼 | 20R | 60R | 120R | Rank |")
        lines.append("|------|-----|-----|------|------|")
        for _, row in cat4.iterrows():
            lines.append(f"| {row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f} |")
    else:
        lines.append("*無符合條件標的*")
    lines.append("")

    lines.append("---")
    lines.append("")
    lines.append("⚠️ **風險提示**：此為動量排名篩選結果，非買賣建議。排名基於相對 SPY 的超額報酬百分位，數值越大代表相對動量越強。請自行判斷風險。")

    return "\n".join(lines)


def generate_discord_embed(categories: dict, scan_info: dict) -> dict:
    """生成 Discord Embed JSON"""
    cat1 = categories['category1_20R60R_75_89_120R_lt80']
    cat2 = categories['category2_20R60R_ge90_120R_lt80']
    cat3 = categories['category3_rank_ge90']
    cat4 = categories.get('category4_near_sma200', pd.DataFrame())

    def format_category(df, title, show_sma=False):
        if len(df) == 0:
            return {"name": title, "value": "```\n無符合條件標的\n```", "inline": False}

        # 限制最多顯示 10 只
        MAX_ROWS = 10
        display_df = df.head(MAX_ROWS)
        lines = []
        # 表頭
        if show_sma:
            lines.append(f"{'代碼':<6} | {'20R':>3} | {'60R':>3} | {'120R':>4} | {'Rank':>5}")
            lines.append(f"{'------':-<6}-|-{'-'*3:->3}-|-{'-'*3:->3}-|-{'-'*4:->4}-|-{'-'*5:->5}")
            for _, row in display_df.iterrows():
                lines.append(f"{row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f}")
        else:
            lines.append(f"{'代碼':<6} | {'20R':>3} | {'60R':>3} | {'120R':>4} | {'Rank':>5}")
            lines.append(f"{'------':-<6}-|-{'-'*3:->3}-|-{'-'*3:->3}-|-{'-'*4:->4}-|-{'-'*5:->5}")
            for _, row in display_df.iterrows():
                lines.append(f"{row['Symbol']:<6} | {int(row['20R']):>3} | {int(row['60R']):>3} | {int(row['120R']):>4} | {row['Rank']:>5.1f}")

        value = "```\n" + "\n".join(lines) + "\n```"
        if len(df) > MAX_ROWS:
            value += f"\n... 共 {len(df)} 檔，僅顯示前 {MAX_ROWS}"

        # 強制截斷，確保不超過 Discord 限制（1024 字符，留一些餘量）
        MAX_VALUE_LEN = 1000
        if len(value) > MAX_VALUE_LEN:
            value = value[:MAX_VALUE_LEN-20] + "\n... (截斷)"

        return {"name": title, "value": value, "inline": False}

    embed = {
        "title": "美股動量排名週報",
        "description": f"掃描日期: {scan_info.get('scan_date', '未知')} | 目標: {scan_info.get('valid_count', 0)}/{scan_info.get('universe_total', 0)}",
        "color": 0x3498db,
        "fields": [
            format_category(cat1, "底部反轉 1"),
            format_category(cat2, "底部反轉 2"),
            format_category(cat3, "超強勢"),
            format_category(cat4, "📈 貼近 200日均線 / 籌碼密集", show_sma=True),
        ],
        "footer": {"text": "相對 SPY 超額報酬百分位排名 | 非投資建議"},
        "timestamp": datetime.now(timezone.utc).isoformat()
    }

    return {"embeds": [embed]}


def load_universe_from_cache() -> pd.DataFrame | None:
    """讀取共享篩選池（僅回傳股票池）"""
    cache_path = Path("data/universe/us_symbols.csv")
    if cache_path.exists():
        df = pd.read_csv(cache_path)
        # 只保留一般股票（排除 ETF 和測試標的）
        df = df[(df['etf'] == False) & (df['test_issue'] == False)]
        return df[['Symbol', 'name']].copy()
    return None


def load_universe_file(path: str) -> pd.DataFrame | None:
    """讀取自訂股票池 CSV（例如 ETF 持倉前10去重池）。

    期望欄位：`Symbol`（必要）。可選 `name`。大小寫不敏感、自動去重、去空白。
    回傳 None 如果檔案不存在或冇 Symbol 欄。
    """
    p = Path(path)
    if not p.exists():
        return None
    try:
        df = pd.read_csv(p)
    except Exception:
        return None
    # 欄位名大小寫對映
    colmap = {str(c).strip().lower(): c for c in df.columns}
    if 'symbol' not in colmap:
        return None
    sym_col = colmap['symbol']
    name_col = colmap.get('name')
    sector_col = colmap.get('sector')
    out = pd.DataFrame({'Symbol': df[sym_col].astype(str).str.strip().str.upper()})
    out['name'] = df[name_col].fillna('').astype(str) if name_col else ''
    out['sector'] = df[sector_col].fillna('').astype(str) if sector_col else ''
    out = out[out['Symbol'].str.len() > 0]
    out = out.drop_duplicates(subset=['Symbol']).reset_index(drop=True)
    return out[['Symbol', 'name', 'sector']].copy() if len(out) else None


def load_monthly_excluded() -> set:
    """讀取月更排除清單"""
    excluded = set()
    path = Path("data/universe/monthly_excluded_symbols.json")
    if path.exists():
        try:
            import json
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            for sym in data.get('generated_symbols', []) or []:
                s = str(sym).strip().upper()
                if s:
                    excluded.add(s)
                    excluded.add(s.replace('-', '.'))
                    excluded.add(s.replace('.', '-'))
        except Exception:
            pass
    return excluded


def main():
    # Windows 控制台預設 GBK，印 📊 等 emoji 會 UnicodeEncodeError；強制 UTF-8（CI 上係 no-op）
    try:
        sys.stdout.reconfigure(encoding='utf-8', errors='replace')
        sys.stderr.reconfigure(encoding='utf-8', errors='replace')
    except Exception:
        pass
    parser = argparse.ArgumentParser(description='U.S. Momentum Rank Scanner')
    parser.add_argument('--format', choices=['json', 'markdown', 'discord'], default='json')
    parser.add_argument('--max-symbols', type=int, default=0, help='Optional cap on universe size for smoke tests')
    parser.add_argument('--universe-file', default=os.environ.get('MOMENTUM_SCAN_UNIVERSE_FILE', ''),
                        help='自訂股票池 CSV（如 ETF 持倉池 data/universe/momentum_universe.csv）；'
                             '唔存在時改讀 data/universe/us_symbols.csv，兩者都冇就報錯（不再降級去 Nasdaq 全名單）')
    parser.add_argument('--stderr-path', default='/tmp/momentum_scan_stderr.log')
    parser.add_argument('--shards', type=int, default=int(os.environ.get('MOMENTUM_SCAN_SHARDS', '4')))
    parser.add_argument('--artifact-dir', default=os.environ.get('MOMENTUM_SCAN_ARTIFACT_DIR', ''))
    parser.add_argument('--stage1-period', default=os.environ.get('MOMENTUM_SCAN_STAGE1_PERIOD', '1mo'))
    parser.add_argument('--stage1-batch', type=int, default=int(os.environ.get('MOMENTUM_SCAN_STAGE1_BATCH', '120')))
    parser.add_argument('--stage2-batch', type=int, default=int(os.environ.get('MOMENTUM_SCAN_STAGE2_BATCH', '100')))
    parser.add_argument('--stage2-period', default=os.environ.get('MOMENTUM_SCAN_STAGE2_PERIOD', '1y'))
    parser.add_argument('--spy-period', default=os.environ.get('MOMENTUM_SCAN_SPY_PERIOD', '2y'), help='SPY dedicated download period (e.g., 2y)')
    parser.add_argument('--breakout-threshold', type=float, default=float(os.environ.get('MOMENTUM_BREAKOUT_THRESHOLD', '5.0')), help='突破幅度上限（百分比），默认5%')
    args = parser.parse_args()

    stderr_path = args.stderr_path
    open(stderr_path, 'w').close()
    artifact_dir = Path(args.artifact_dir).expanduser() if args.artifact_dir else Path(stderr_path).resolve().parent / (Path(stderr_path).stem + '.artifacts')
    artifact_dir.mkdir(parents=True, exist_ok=True)

    scan_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')
    append_log(stderr_path, f"MOMENTUM_SCAN_START format={args.format} max_symbols={args.max_symbols or 'all'} shards={max(1, args.shards)} stage1_period={args.stage1_period}")

    # 1. 獲取股票池（優先級：自訂股票池檔案 → 共享篩選池）
    #   2026-12-14：全市場掃描入口（run_momentum_scan.sh）已下線——本檔留下來是給
    #   rotation-html 的單元測試與 L5 復用（compute_watchlist / load_universe_file）。
    #   所以「兩個來源都沒有」不再降級去 Nasdaq Trader 全名單（那是 1 萬檔無流動性過濾的坑），
    #   直接報錯要求顯式指定池。
    uni = None
    curated = False
    if args.universe_file:
        uni = load_universe_file(args.universe_file)
        if uni is not None:
            curated = True
            append_log(stderr_path, f"UNIVERSE_LOADED_FROM_FILE {args.universe_file}: {len(uni)} symbols")
        else:
            append_log(stderr_path, f"UNIVERSE_FILE_UNUSABLE {args.universe_file}")
    if uni is None:
        uni = load_universe_from_cache()
    if uni is not None:
        if not curated:
            append_log(stderr_path, f"UNIVERSE_LOADED_FROM_CACHE: {len(uni)} symbols")
    else:
        append_log(stderr_path, "UNIVERSE_NOT_FOUND")
        raise SystemExit(
            "沒有可用股票池：data/universe/us_symbols.csv 不存在，也沒有傳 --universe-file。\n"
            "  全市場掃描入口已於 2026-12-14 下線；請顯式指定池，例如：\n"
            "    --universe-file data/universe/momentum_universe.csv   # ETF 持倉去重池（本倉現用）\n"
            "  或先把 ogtyik/data-share 的 data/universe 放到 data/universe/。"
        )

    # 2. 應用月更排除清單（curated 池跳過：持倉已篩選，避免誤刪）
    monthly_excluded = set() if curated else load_monthly_excluded()
    if monthly_excluded:
        uni['Symbol'] = uni['Symbol'].astype(str).str.upper()
        pre_count = len(uni)
        uni = uni[~uni['Symbol'].isin(monthly_excluded)].reset_index(drop=True)
        append_log(stderr_path, f"MONTHLY_EXCLUDED_APPLIED: removed {pre_count - len(uni)} symbols")

    if args.max_symbols and args.max_symbols > 0:
        uni = uni.head(args.max_symbols).copy()
    original_symbols = uni['Symbol'].tolist()
    mapped = {yahoo_symbol(sym): sym for sym in original_symbols}
    yahoo_symbols = list(mapped.keys())

    # 確保 SPY 在列表中
    if 'SPY' not in yahoo_symbols:
        yahoo_symbols.append('SPY')
        mapped['SPY'] = 'SPY'

    append_log(stderr_path, f"UNIVERSE_TOTAL={len(original_symbols)} (含SPY)")

    # 2. 階段1：流動性篩選 (1mo 數據)
    stage1, miss1 = download_bars(yahoo_symbols, args.stage1_period, stderr_path, batch=args.stage1_batch, phase='STAGE1')
    liquid = []
    for ys, df in stage1.items():
        x = df.dropna(subset=['Close', 'Volume']).reset_index(drop=True)
        if len(x) == 0:
            continue
        avg_dollar_vol_20d = float((x['Close'].astype(float) * x['Volume'].astype(float)).tail(20).mean())
        if avg_dollar_vol_20d >= LIQUIDITY_THRESHOLD:
            liquid.append(ys)
    append_log(stderr_path, f"STAGE1_DONE ok={len(stage1)} liquid={len(liquid)} misses={len(miss1)}")

    # 3. 階段2：下載深度數據用於動量計算
    # SPY 獨立下載（最穩健）：單獨下載、單獨驗證、不受 shard 分片影響
    # SPY 強制使用更長的 period 確保獲得足夠數據（至少 252 個交易日），可透過環境變數覆蓋
    stage2_symbols = list(liquid)
    spy_yahoo = yahoo_symbol('SPY')
    spy_period = getattr(args, 'spy_period', None) or os.environ.get('MOMENTUM_SCAN_SPY_PERIOD', '2y')

    append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY start symbol={spy_yahoo} period={spy_period}")

    # SPY 下載重試機制（最多 3 次）
    spy_data_dict = {}
    spy_miss = set()
    for attempt in range(3):
        append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY_ATTEMPT {attempt+1}/3 symbol={spy_yahoo} period={spy_period}")
        spy_data_dict, spy_miss = download_bars([spy_yahoo], spy_period, stderr_path, batch=1, phase='STAGE2_SPY')

        if spy_yahoo in spy_data_dict:
            rows = len(spy_data_dict[spy_yahoo])
            append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY_ATTEMPT {attempt+1} done rows={rows}")
            if rows >= MIN_LOOKBACK_DAYS:
                append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY success rows={rows} (>= MIN_LOOKBACK_DAYS={MIN_LOOKBACK_DAYS})")
                break
            else:
                append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY_ATTEMPT {attempt+1} insufficient data rows={rows} < MIN_LOOKBACK_DAYS={MIN_LOOKBACK_DAYS}")
        else:
            append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY_ATTEMPT {attempt+1} failed misses={spy_miss}")

        if attempt < 2:
            wait_s = 5 + random.uniform(2, 5)
            append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY_RETRY wait={wait_s:.1f}s before next attempt")
            time.sleep(wait_s)

    # SPY 專用最小行數門檻（可比全域更寬鬆，例如 200），不影響其他標的
    SPY_MIN_DAYS = 200

    if spy_yahoo in spy_data_dict and len(spy_data_dict[spy_yahoo]) >= SPY_MIN_DAYS:
        all_price_data = {spy_yahoo: spy_data_dict[spy_yahoo]}
        append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY final success rows={len(spy_data_dict[spy_yahoo])} (>= SPY_MIN_DAYS={SPY_MIN_DAYS})")
    else:
        append_log(stderr_path, f"STAGE2_DOWNLOAD_SPY failed after 3 attempts: {spy_yahoo} not available or insufficient data, misses={spy_miss}")
        # 即使失敗也寫出錯誤 JSON
        error_output = {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'scan_info': {
                'scan_date': scan_date,
                'universe_total': len(original_symbols),
                'liquid_count': len(liquid),
                'valid_count': 0,
                'stage1_misses': len(miss1),
                'stage2_misses': len(miss1) | len(spy_miss),
                'error': f'SPY ({spy_yahoo}) download failed or insufficient data after 3 attempts'
            },
            'full_rankings': [],
            'categories': {},
        }
        (artifact_dir / 'momentum_rank_output.json').write_text(json.dumps(error_output, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
        print(json.dumps(error_output, ensure_ascii=False, indent=2, default=str))
        sys.exit(1)

    # 其餘標的照常分 shard 下載（不含 SPY）
    shard_lists = split_into_shards(stage2_symbols, max(1, args.shards))
    all_price_data = {spy_yahoo: spy_data_dict[spy_yahoo]}
    miss2 = set()
    deep_scan_count = 0
    stage2_period = args.stage2_period

    for shard_idx, shard_symbols in enumerate(shard_lists, start=1):
        append_log(stderr_path, f"STAGE2_SHARD_START shard={shard_idx}/{len(shard_lists)} symbols={len(shard_symbols)}")
        stage2, shard_miss = download_bars(shard_symbols, stage2_period, stderr_path, batch=args.stage2_batch, phase=f'STAGE2_SHARD_{shard_idx:02d}')
        deep_scan_count += len(stage2)
        miss2.update(shard_miss)

        # 過濾數據長度足夠的
        for ys, df in stage2.items():
            if len(df) >= MIN_LOOKBACK_DAYS:
                all_price_data[ys] = df

        append_log(stderr_path, f"STAGE2_SHARD_DONE shard={shard_idx} downloaded={len(stage2)} valid={len([d for d in stage2.values() if len(d)>=MIN_LOOKBACK_DAYS])} misses={len(shard_miss)}")

    # 4. 計算動量排名
    spy_data = all_price_data.get('SPY')
    if spy_data is None:
        append_log(stderr_path, "ERROR: SPY data not available!")
        # 即使失敗也寫出基本 JSON，避免後續找不到檔案
        error_output = {
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'scan_info': {
                'scan_date': scan_date,
                'universe_total': len(original_symbols),
                'liquid_count': len(liquid),
                'valid_count': 0,
                'stage1_misses': len(miss1),
                'stage2_misses': len(miss2),
                'error': 'SPY data not available'
            },
            'full_rankings': [],
            'categories': {},
        }
        (artifact_dir / 'momentum_rank_output.json').write_text(json.dumps(error_output, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
        print(json.dumps(error_output, ensure_ascii=False, indent=2, default=str))
        sys.exit(1)

    # 移除 SPY 不參與排名
    scan_data = {k: v for k, v in all_price_data.items() if k != 'SPY'}

    append_log(stderr_path, f"MOMENTUM_CALC_START symbols={len(scan_data)}")
    momentum_df = calculate_momentum_ranks(scan_data, spy_data)
    append_log(stderr_path, f"MOMENTUM_CALC_DONE ranked={len(momentum_df)}")

    # 5. 分類
    categories = filter_categories(momentum_df, breakout_threshold=args.breakout_threshold)

    # 5b. 突破前 watchlist（凍結口徑見 compute_watchlist docstring）
    sector_by_symbol = {}
    if 'sector' in uni.columns:
        sector_by_symbol = {yahoo_symbol(s): v
                            for s, v in zip(uni['Symbol'].astype(str), uni['sector'].astype(str))}
    watchlist = compute_watchlist(momentum_df, all_price_data, spy_data, sector_by_symbol)
    append_log(stderr_path, f"WATCHLIST_DONE count={len(watchlist)}")

    # 6. 準備輸出
    scan_info = {
        'scan_date': scan_date,
        'universe_total': len(original_symbols),
        'liquid_count': len(liquid),
        'valid_count': len(momentum_df),
        'stage1_misses': len(miss1),
        'stage2_misses': len(miss2),
        'cat1_count': len(categories['category1_20R60R_75_89_120R_lt80']),
        'cat2_count': len(categories['category2_20R60R_ge90_120R_lt80']),
        'cat3_count': len(categories['category3_rank_ge90']),
        'cat4_count': len(categories['category4_near_sma200']),
        'watchlist_count': len(watchlist),
    }

    # 輸出 JSON 給後續處理
    output_json = {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'scan_info': scan_info,
        'full_rankings': momentum_df.to_dict('records'),
        'categories': {k: v.to_dict('records') for k, v in categories.items()},
        'watchlist': watchlist,
    }

    (artifact_dir / 'momentum_rank_output.json').write_text(json.dumps(output_json, ensure_ascii=False, indent=2, default=str), encoding='utf-8')

    # 根據格式輸出
    if args.format == 'markdown':
        report = generate_report(categories, scan_info)
        (artifact_dir / 'momentum_rank_report.md').write_text(report, encoding='utf-8')
        print(report)
    elif args.format == 'discord':
        discord_payload = generate_discord_embed(categories, scan_info)
        (artifact_dir / 'momentum_discord_embed.json').write_text(json.dumps(discord_payload, ensure_ascii=False, indent=2), encoding='utf-8')
        print(json.dumps(discord_payload, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(output_json, ensure_ascii=False, indent=2, default=str))

    append_log(stderr_path, f"MOMENTUM_SCAN_DONE cat1={scan_info['cat1_count']} cat2={scan_info['cat2_count']} cat3={scan_info['cat3_count']} cat4={scan_info['cat4_count']}")


if __name__ == '__main__':
    main()
