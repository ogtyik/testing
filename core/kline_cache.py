"""本地 K 線快取：按代號一檔的 gzip JSON，配合 GitHub Actions cache 做跨日增量。

為甚麼不用現成的 parquet / 港股那套裸 JSON：
- 體積。1433 檔 × 1400 根，寫成 `[{"date":..,"open":..}, ...]` 這種 dict 列表約 240MB，
  每天往 Actions cache 存一份，很快就頂到 10GB 上限。改成「欄序陣列 + gzip」後約 15~20MB。
- 增長。只保留 max_bars 根（預設 1400 ≈ 5.5 年，對齊 bottom_base 的 5y），檔案大小從此有天花板，
  不會因為「每天 append 一根、永不裁剪」而一年比一年肥。

新鮮度判定**不看檔案 mtime**：CI 每天 checkout、mtime 永遠是「剛建立」，用 mtime 判會永遠過期。
這裡看最後一根 bar 的日期——2026-12-19 決定：距今 <= freshness_days（預設 4，容週末＋一個假日）
就當已是最新、完全不聯網；否則只抓 last_date 之後的增量再 append。

檔案格式（每檔）：
    {"symbol": "AAPL", "fetched_at_utc": "...", "cols": "date,o,h,l,c,adj,v",
     "rows": [[20240102, 185.6, 186.1, 184.9, 185.9, 184.2, 51000000], ...]}
"""
from __future__ import annotations

import gzip
import json
import os
import time

import numpy as np
import pandas as pd

COLS = ("Open", "High", "Low", "Close", "AdjClose", "Volume")
DEFAULT_MAX_BARS = 1400      # 5.5 年交易日；bottom_base 的 5y 需要 ~1250，留 150 根緩衝
DEFAULT_FRESH_DAYS = 4       # 週末 + 一個假日仍算新鮮
DAYS_IN_YEAR = 252


def path_for(cache_dir: str, symbol: str) -> str:
    return os.path.join(cache_dir, f"{symbol.replace('.', '_').replace('/', '_')}.json.gz")


def read(cache_dir: str, symbol: str):
    """回傳 DataFrame(OHLCV+AdjClose) 或 None。壞檔一律當沒有，不讓單檔拖垮整片。"""
    fp = path_for(cache_dir, symbol)
    if not os.path.exists(fp):
        return None
    try:
        with gzip.open(fp, "rt", encoding="utf-8") as fh:
            blob = json.load(fh)
        rows = blob.get("rows") or []
        if len(rows) < 2:
            return None
        arr = np.asarray(rows, dtype=float)
        idx = pd.to_datetime(arr[:, 0].astype(np.int64).astype(str), format="%Y%m%d")
        df = pd.DataFrame(arr[:, 1:7], index=idx, columns=list(COLS))
        df["Volume"] = df["Volume"].round()
        return df[~df.index.duplicated(keep="last")].sort_index()
    except Exception:
        return None


def write(cache_dir: str, symbol: str, df, max_bars: int = DEFAULT_MAX_BARS) -> None:
    """裁剪到最近 max_bars 根後寫入。這裡是「快取不無限長大」的唯一出口。"""
    if df is None or len(df) == 0:
        return
    try:
        d = df.tail(int(max_bars)) if max_bars and int(max_bars) > 0 else df
        d = d[~d.index.duplicated(keep="last")].sort_index()
        rows = []
        for ts, r in zip(d.index, d[list(COLS)].to_numpy(dtype=float)):
            rows.append([int(ts.strftime("%Y%m%d"))] + [round(float(x), 4) for x in r])
        os.makedirs(cache_dir, exist_ok=True)
        tmp = path_for(cache_dir, symbol) + ".tmp"
        with gzip.open(tmp, "wt", encoding="utf-8", compresslevel=6) as fh:
            json.dump({"symbol": symbol,
                       "fetched_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                       "cols": "date,o,h,l,c,adj,v", "rows": rows},
                      fh, separators=(",", ":"))
        os.replace(tmp, path_for(cache_dir, symbol))
    except Exception:
        # 寫快取失敗不影響本輪掃描（下一輪重抓而已）
        pass


def append(old, new, max_bars: int = DEFAULT_MAX_BARS):
    """把增量 new 併到 old 上：同一日期以 new 為準（Yahoo 會修當日價），裁剪後回傳。"""
    if new is None or len(new) == 0:
        return old
    if old is None or len(old) == 0:
        return new.tail(int(max_bars)) if max_bars else new
    cols = [c for c in COLS if c in old.columns and c in new.columns]
    merged = pd.concat([old[cols], new[cols]])
    merged = merged[~merged.index.duplicated(keep="last")].sort_index()
    return merged.tail(int(max_bars)) if max_bars and int(max_bars) > 0 else merged


def is_fresh(df, freshness_days: int = DEFAULT_FRESH_DAYS, today=None) -> bool:
    """最後一根 bar 距今 <= freshness_days 天就算最新（不看檔案 mtime）。"""
    if df is None or len(df) == 0:
        return False
    last = df.index[-1]
    if today is None:
        today = pd.Timestamp.utcnow().normalize().tz_localize(None)
    else:
        today = pd.Timestamp(today).normalize()
    return (today - pd.Timestamp(last).normalize()).days <= int(freshness_days)


def next_day(df) -> str:
    """增量抓取的起點（YYYY-MM-DD）：最後一根 bar 的隔天。"""
    last = pd.Timestamp(df.index[-1]).normalize()
    return (last + pd.Timedelta(days=1)).strftime("%Y-%m-%d")


def partition(names, cache_dir: str, freshness_days: int = DEFAULT_FRESH_DAYS):
    """把待抓清單分成 (fresh{sym:df}, stale{sym:df}, absent[list]) 三堆。"""
    fresh, stale, absent = {}, {}, []
    for s in names:
        df = read(cache_dir, s)
        if df is None:
            absent.append(s)
        elif is_fresh(df, freshness_days):
            fresh[s] = df
        else:
            stale[s] = df
    return fresh, stale, absent


def dir_stats(cache_dir: str) -> dict:
    """回傳 {files, bytes}——CI log 用來確認快取真的被還原（不是每輪都空）。"""
    files, size = 0, 0
    if cache_dir and os.path.isdir(cache_dir):
        for fn in os.listdir(cache_dir):
            if fn.endswith(".json.gz"):
                files += 1
                try:
                    size += os.path.getsize(os.path.join(cache_dir, fn))
                except OSError:
                    pass
    return {"files": files, "bytes": size, "mb": round(size / 1024 / 1024, 2)}
