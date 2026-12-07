"""hermes_core — us-all-scanner 共用抓數 / 股票池 / 流動性 / 復權 / 切片層。

由四個原倉的 us_pattern_scan.py 共用段整合而來，規則：
- 一律 auto_adjust=False 抓一次日線，前復權序列用 AdjClose/Close 本地倍率換算
  （等價 yfinance auto_adjust=True 的算法，錨在序列最後一天）。
- 不使用 signal.SIGALRM（Windows 本機可跑）；超時交給 yfinance timeout + 重試。
- 函數簽名是 scanners/* 與 combine.py 的依賴契約，改動需同步。
"""
from __future__ import annotations

import csv
import json
import math
import random
import time
import urllib.request
from datetime import datetime, timezone

import pandas as pd

UA = "Mozilla/5.0 (X11; Linux x86_64) Hermes-Agent/1.0"

PERIOD_MONTHS = {"5d": 0.2, "20d": 0.7, "1mo": 1.1, "2mo": 2.1, "3mo": 3.1,
                 "6mo": 6.1, "8mo": 8.1, "10mo": 10.1, "1y": 12.1, "24mo": 24.2, "2y": 24.2,
                 "3y": 36.2, "5y": 60.2}   # 2026-12-05：bottom_base 要 5y 窗看真正的歷史高點


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def chunked(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def split_into_shards(symbols, shard_count):
    symbols = list(symbols)
    shard_count = max(1, min(int(shard_count), len(symbols) or 1))
    shards = []
    base, rem = divmod(len(symbols), shard_count)
    pos = 0
    for i in range(shard_count):
        take = base + (1 if i < rem else 0)
        shards.append(symbols[pos:pos + take])
        pos += take
    return shards


# ---------------------------------------------------------------- 股票池

def load_pool(universe_dir, manual_excludes=()) -> list[str]:
    """讀 us_symbols.csv（Symbol 欄）減 monthly_excluded_symbols.json 的
    generated_symbols，減 yahoo_bad_symbols.txt，減 manual_excludes。"""
    import os
    csv_path = os.path.join(universe_dir, "us_symbols.csv")
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"universe csv missing: {csv_path}")
    symbols, seen = [], set()
    with open(csv_path, newline="", encoding="utf-8-sig") as fh:
        for row in csv.DictReader(fh):
            sym = (row.get("Symbol") or "").strip()
            if not sym or sym in seen:
                continue
            if str(row.get("test_issue", "")).lower() in ("true", "1"):
                continue
            seen.add(sym)
            symbols.append(sym)
    excl = set()
    mj = os.path.join(universe_dir, "monthly_excluded_symbols.json")
    if os.path.exists(mj):
        try:
            data = json.load(open(mj, encoding="utf-8"))
            excl |= set(data.get("generated_symbols") or [])
        except Exception:
            pass
    mt = os.path.join(universe_dir, "monthly_excluded_symbols.txt")
    if not os.path.exists(mj) and os.path.exists(mt):
        excl |= {l.strip() for l in open(mt, encoding="utf-8") if l.strip()}
    bad = os.path.join(universe_dir, "yahoo_bad_symbols.txt")
    if os.path.exists(bad):
        excl |= {l.strip() for l in open(bad, encoding="utf-8") if l.strip()}
    excl |= {s.strip() for s in manual_excludes if s.strip() and not s.startswith("#")}
    return [s for s in symbols if s not in excl]


def load_manual_excludes(path) -> list[str]:
    import os
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


# ---------------------------------------------------------------- 抓數

def download_daily(symbols, period="2y", batch=120, timeout=45, retries=3,
                   stagger=(0.35, 0.9), progress=False, report=None) -> dict:
    """回傳 {symbol: DataFrame(Open High Low Close AdjClose Volume)}，不復權。
    失敗重試 retries 次；整批失敗時逐只補抓一次。無 SIGALRM。
    report（可選 dict）：補抓後仍無資料的代號寫入 {sym: 'empty'|'error'}——
      'empty'＝Yahoo 正常回應但無報價（退市候選，auto_blacklist.py 據此自動進黑名單）；
      'error'＝網路/HTTP 例外（暫時性，不進黑名單）。"""
    import yfinance as yf
    frames: dict = {}
    symbols = [s for s in symbols if s]
    for bi, chunk in enumerate(chunked(symbols, batch)):
        tickers = " ".join(chunk)
        df = None
        for attempt in range(1, retries + 1):
            try:
                df = yf.download(tickers, period=period, interval="1d",
                                 auto_adjust=False, group_by="ticker",
                                 progress=progress, threads=False,
                                 prepost=False, timeout=timeout)
                if df is not None and not df.empty:
                    break
            except Exception:
                df = None
            time.sleep(0.8 * attempt + random.uniform(0.6, 1.8))
        if df is not None and not df.empty:
            if len(chunk) == 1:
                frames[chunk[0]] = _normalize_frame(df)
            else:
                for sym in chunk:
                    try:
                        sub = df[sym] if sym in df.columns.get_level_values(0) else None
                    except Exception:
                        sub = None
                    if sub is not None:
                        f = _normalize_frame(sub)
                        if f is not None:
                            frames[sym] = f
        missing = [s for s in chunk if s not in frames]
        for sym in missing:  # 單只補抓
            cands = [sym]
            if "." in sym:  # Yahoo 用連字號：BRK.A → BRK-A（BF.A、HEI.A、LEN.B、NWS.A 同理）
                cands.append(sym.replace(".", "-"))
            _kind = "empty"
            for cand in cands:
                try:
                    one = yf.download(cand, period=period, interval="1d",
                                      auto_adjust=False, group_by="ticker",
                                      progress=False, threads=False,
                                      prepost=False, timeout=timeout)
                    f = _normalize_frame(one)
                    if f is not None:
                        frames[sym] = f   # 仍用原代號當 key，榜單與 K 線檔名一致
                        break
                except Exception as exc:
                    # YFPricesMissingError 之類「查無報價」例外屬退市特徵（empty），
                    # 只有網路/逾時/HTTP 例外才算暫時性（error）。run 47277620785 實測：
                    # UHAL.B 拋 YFPricesMissingError 曾被誤判 error 而不拉黑。
                    if "Missing" in type(exc).__name__ or "possibly delisted" in str(exc):
                        _kind = "empty"
                    else:
                        _kind = "error"
            if report is not None and sym not in frames:
                report[sym] = _kind
        if bi + 1 < len(list(chunked(symbols, batch))):
            time.sleep(sum(stagger) * 0.5 + random.uniform(*stagger))
    return frames


def _normalize_frame(df):
    if df is None or len(df) == 0:
        return None
    # 離線 pkl 重放：Date 欄在、index 非日期時先搬到 index（Yahoo 正常回傳本就是 DatetimeIndex）
    if not isinstance(df.index, pd.DatetimeIndex):
        for cand in ("Date", "date", "datetime", "Datetime"):
            if cand in df.columns:
                try:
                    df = df.set_index(pd.to_datetime(df[cand]))
                except Exception:
                    break
                df = df.drop(columns=[cand])
                break
        if isinstance(df.index, pd.RangeIndex) and pd.api.types.is_integer_dtype(df.index):
            pass  # 無日期欄位可用，保留（稍後 to_datetime 會變 1970，屬數據問題非管線問題）
    df = df.dropna(subset=[c for c in ("Open", "High", "Low", "Close") if c in df.columns])
    if "Volume" in df.columns:
        # 2026-12-06（魔搭複核 infra#6）：只在「有量的列夠多」時才滤掉零量列；否則
        # （Volume 全 NaN 之类的怪数据）保留列、NaN 补 0——整檔变 None 会被当成「无报价」
        # 喂给 auto_blacklist，有误杀退市路径的风险。留着的怪数据会被流动性闸（ADV=0）挡掉。
        v_ok = df[df["Volume"].fillna(0) > 0]
        if len(v_ok) >= max(20, int(len(df) * 0.5)):
            df = v_ok
        else:
            df = df.assign(Volume=df["Volume"].fillna(0))
    if df.empty:
        return None
    keep = [c for c in ("Open", "High", "Low", "Close", "AdjClose", "Adj Close", "Volume") if c in df.columns]
    df = df[keep].copy()
    if "Adj Close" in df.columns:
        df = df.rename(columns={"Adj Close": "AdjClose"})
    if "AdjClose" not in df.columns:
        df["AdjClose"] = df["Close"]
    df.index = pd.to_datetime(df.index).tz_localize(None)
    return df.sort_index()


def drop_zero_flat_bars(df):
    """pullback 倉門禁：丟掉 O=H=L=C=0 的平 bar。"""
    m = (df[["Open", "High", "Low", "Close"]].abs().sum(axis=1) == 0)
    return df[~m] if m.any() else df


def make_adjusted(df) -> pd.DataFrame:
    """前復權：OHLC × (AdjClose/Close)（等價 yfinance auto_adjust=True）。"""
    factor = (df["AdjClose"] / df["Close"].where(df["Close"] != 0)).fillna(1.0)
    out = df.copy()
    for col in ("Open", "High", "Low", "Close"):
        out[col] = (out[col] * factor).astype(float)
    return out


def select_base(df, adjust="adjusted") -> pd.DataFrame:
    return make_adjusted(df) if adjust == "adjusted" else df.drop(columns=["AdjClose"], errors="ignore")


def slice_period(df, period="2y") -> pd.DataFrame:
    months = PERIOD_MONTHS.get(str(period))
    if months is None or df.empty:
        return df
    last = df.index[-1]
    cutoff = last - pd.DateOffset(months=math.floor(months), days=int((months % 1) * 30))
    return df[df.index >= cutoff]


# ---------------------------------------------------------------- 流動性 / 共通小工具

def trailing_avg_dollar_volume(df, days=20) -> float:
    tail = df.tail(days)
    if tail.empty:
        return 0.0
    px = tail["Close"].fillna(0.0)
    vol = tail["Volume"].fillna(0)
    return float((px * vol).mean())


def liquidity_band(avg_dollar_volume: float) -> str:
    if avg_dollar_volume >= 50_000_000:
        return "50m_plus"
    if avg_dollar_volume >= 20_000_000:
        return "20m_to_50m"
    return "below_20m"


def pct_diff(a: float, b: float) -> float:
    denom = (abs(a) + abs(b)) / 2.0
    if denom == 0:
        return 999.0
    return abs(a - b) / denom


def date_str(idx_value) -> str:
    return pd.Timestamp(idx_value).strftime("%Y-%m-%d")


def build_recent_windows(df, lookback_days=14, avg_days=20) -> list[dict]:
    """簡化版 recent_windows：最近 N 個交易日一組，帶代表價與流動性分帶。"""
    if df is None or df.empty:
        return []
    tail = df.tail(lookback_days)
    adv = trailing_avg_dollar_volume(df, avg_days)
    rep = tail.iloc[-1]
    return [{
        "start_date": date_str(tail.index[0]),
        "end_date": date_str(tail.index[-1]),
        "representative_date": date_str(tail.index[-1]),
        "representative_price": round(float(rep["Close"]), 4),
        "count": int(len(tail)),
        "avg_20d_dollar_volume": round(adv, 2),
        "liquidity_band": liquidity_band(adv),
    }]


def sma(series, n):
    return series.rolling(n).mean()


# ---------------------------------------------------------------- 配置

DEFAULT_CONFIG = {
    "adjust": "adjusted",
    "liquidity": {"min_avg20d_usd": 20_000_000, "days": 20},
    "stage2_period": "2y",
    "scanners": {
        "fake_breakout": {"enabled": True, "pool": "universe_a", "period": "8mo", "adjust": None},
        "pullback":      {"enabled": True, "pool": "universe_b", "period": "24mo", "adjust": None},
        "vcp":           {"enabled": True, "pool": "universe_a", "period": "10mo", "adjust": None},
        "head_shoulder": {"enabled": True, "pool": "universe_b", "period": "8mo", "adjust": None},
        # 2026-12-06（魔搭複核 infra#8）：補 momentum——yaml 缺檔时的保底跟其他五引擎一致
        "momentum":        {"enabled": True, "pool": "universe_a+universe_b", "period": "2y", "adjust": None},
        # 2026-12-05 第 6 引擎：底部橫盤（歷史低點 base）。yaml 缺檔时的保底；細節參數見
        # scanners/bottom_base.py 的模組常數（scan_config.yaml → bottom_base 段可覆蓋）。
        "bottom_base":   {"enabled": True, "pool": "universe_a+universe_b", "period": "5y", "adjust": None},
    },
}


def load_config(path="config/scan_config.yaml") -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    user = {}                      # 2026-12-06（魔搭複核 infra#2）：path 为空时 user 未初始化会 UnboundLocalError
    try:
        import yaml
        if path:
            user = yaml.safe_load(open(path, encoding="utf-8")) or {}
        for k, v in user.items():
            if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                # 2026-12-06（魔搭複核 infra#2）：top-level dict 一律深合併（原本只有 scanners
                # 深合併、其他 top-level key 整体替换会丢预设子键）。yaml 语法错仍让 YAMLError
                # 炸出来（fail loud 比静默用错预设安全）。
                for name, sub in (v or {}).items():
                    sub = sub or {}
                    cur = cfg[k].get(name)
                    if isinstance(cur, dict):
                        cur.update(sub)
                    else:
                        cfg[k][name] = sub
            else:
                cfg[k] = v
    except FileNotFoundError:
        pass
    return cfg


def scanner_adjust_mode(cfg: dict, scanner: str) -> str:
    sc = cfg.get("scanners", {}).get(scanner, {})
    return sc.get("adjust") or cfg.get("adjust") or "adjusted"
