#!/usr/bin/env python3
"""港股日K抓取鏈（共享模塊）。

降級鏈：yfinance（主源，與掃描器同源，前復權 auto_adjust）
      → Yahoo v8 chart API（帶瀏覽器 UA）
      → 東方財富 push2his（備用源，fqt=1 前復權，港股 secid=116.XXXXX）

任何一環失敗都自動降級；全部失敗回傳空清單（不擲例外）。
供 scripts/momentum_scanner.py 使用；rotation-html/build_report.py 內嵌同一條鏈
（保持單檔獨立），兩者快取同目錄同格式（rotation-html/_cache/{symbol}.json），可互用。
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE.parent / "rotation-html" / "_cache"

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
RANGE_DAYS = 730            # 抓約 2 年日K
RETRYABLE_HTTP = (429, 500, 502, 503, 504)
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, OSError)


def log(msg, level="INFO"):
    prefix = {"INFO": "[kline]", "WARN": "[kline:WARN]", "ERROR": "[kline:ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


class SourceMiss(Exception):
    pass


class TransientMiss(SourceMiss):
    pass


def _yahoo_symbol(symbol):
    """內部 5 位補零代碼（09988.HK）→ Yahoo/yfinance 符號格式。

    Yahoo 港股符號係「去前導零、補到至少 4 位」：09988→9988、00700→0700、
    00020→0020、00005→0005。直接用 5 位補零格式會俾 Yahoo 報 Quote not found。
    （東方財富備源用 5 位 secid=116.XXXXX，不受影響。）
    """
    digits = "".join(ch for ch in str(symbol) if ch.isdigit())
    return (digits.lstrip("0") or "0").zfill(4) + ".HK"


def _http_get(url, headers, timeout=10, max_retries=2, backoff=1.0, label=""):
    last = None
    for attempt in range(max_retries):
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code not in RETRYABLE_HTTP:
                raise SourceMiss(f"{label} HTTP {e.code}") from e
            last = e
            if attempt < max_retries - 1:
                time.sleep(backoff * (attempt + 1) + random.uniform(0, 0.5))
        except NETWORK_ERRORS as e:
            last = e
            if attempt < max_retries - 1:
                time.sleep(min(backoff * (attempt + 1), 4))
    raise TransientMiss(f"{label} 暫時性失敗：{last}")


def fetch_yahoo(symbol):
    """Yahoo v8 chart API（必須帶瀏覽器 UA，否則 404/403）。"""
    end = int(time.time())
    start = end - RANGE_DAYS * 86400
    params = urllib.parse.urlencode({"period1": str(start), "period2": str(end),
                                     "interval": "1d", "events": "div,splits"})
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(_yahoo_symbol(symbol))}?{params}"
    raw = _http_get(url, {"User-Agent": BROWSER_UA,
                          "Accept": "application/json, text/plain, */*",
                          "Referer": "https://finance.yahoo.com/"},
                    label=f"yahoo:{symbol}")
    payload = json.loads(raw.decode("utf-8"))
    chart = (payload or {}).get("chart") or {}
    if chart.get("error"):
        raise SourceMiss(f"yahoo:{symbol} {chart['error']}")
    result = (chart.get("result") or [{}])[0]
    ts = result.get("timestamp") or []
    quote = (result.get("indicators") or {}).get("quote") or [{}]
    if not ts or not quote:
        raise SourceMiss(f"yahoo:{symbol} 無數據")
    q = quote[0]
    rows = []
    n = len(ts)
    for i, epoch in enumerate(ts):
        close = (q.get("close") or [None] * n)[i]
        if close is None:
            continue
        rows.append({
            "date": dt.datetime.fromtimestamp(epoch, dt.timezone.utc).date().isoformat(),
            "open": round((q.get("open") or [close] * n)[i] or close, 4),
            "high": round((q.get("high") or [close] * n)[i] or close, 4),
            "low": round((q.get("low") or [close] * n)[i] or close, 4),
            "close": round(float(close), 4),
            "volume": int((q.get("volume") or [0] * n)[i] or 0),
        })
    if not rows:
        raise SourceMiss(f"yahoo:{symbol} 解析後 0 根")
    return rows


def fetch_eastmoney(symbol):
    """東方財富 push2his 日K（備用源）。fqt=1＝前復權，與主源口徑一致。

    港股 secid = 116.XXXXX（5 位補零代碼，唔帶 .HK 後綴）。
    """
    digits = "".join(ch for ch in symbol if ch.isdigit()).zfill(5)
    url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?"
           + urllib.parse.urlencode({
               "secid": f"116.{digits}",
               "fields1": "f1,f2,f3,f4,f5,f6",
               "fields2": "f51,f52,f53,f54,f55,f56,f57",
               "klt": "101", "fqt": "1",
               "beg": (dt.date.today() - dt.timedelta(days=RANGE_DAYS)).strftime("%Y%m%d"),
               "end": "20500101",
           }))
    raw = _http_get(url, {"User-Agent": BROWSER_UA,
                          "Referer": "https://quote.eastmoney.com/"},
                    timeout=15, max_retries=3, backoff=2.0,
                    label=f"eastmoney:{symbol}")
    payload = json.loads(raw.decode("utf-8"))
    data = (payload or {}).get("data") or {}
    klines = data.get("klines") or []
    if not klines:
        raise SourceMiss(f"eastmoney:{symbol} 無數據")
    rows = []
    for line in klines:
        parts = str(line).split(",")
        if len(parts) < 6:
            continue
        try:
            rows.append({
                "date": parts[0],
                "open": float(parts[1]), "close": float(parts[2]),
                "high": float(parts[3]), "low": float(parts[4]),
                "volume": int(float(parts[5])),
            })
        except (ValueError, IndexError):
            continue
    if not rows:
        raise SourceMiss(f"eastmoney:{symbol} 解析後 0 根")
    return rows


def _etf_secid(code):
    """A股 ETF 代碼 → 東方財富 secid（5 開頭＝滬市 market 1，其餘＝深市 market 0）。"""
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    return ("1." if digits.startswith("5") else "0.") + digits


def _etf_yahoo_symbol(code):
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    return f"{digits}.{'SS' if digits.startswith('5') else 'SZ'}"


def fetch_etf_kline(code):
    """A股上市 ETF 日K（東方財富主源 → Yahoo .SS/.SZ 備源），fqt=1 前復權。"""
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    try:
        url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?"
               + urllib.parse.urlencode({
                   "secid": _etf_secid(digits),
                   "fields1": "f1,f2,f3,f4,f5,f6",
                   "fields2": "f51,f52,f53,f54,f55,f56,f57",
                   "klt": "101", "fqt": "1",
                   "beg": (dt.date.today() - dt.timedelta(days=RANGE_DAYS)).strftime("%Y%m%d"),
                   "end": "20500101",
               }))
        raw = _http_get(url, {"User-Agent": BROWSER_UA,
                              "Referer": "https://quote.eastmoney.com/"},
                        timeout=15, max_retries=3, backoff=2.0,
                        label=f"eastmoney-etf:{code}")
        payload = json.loads(raw.decode("utf-8"))
        klines = (payload or {}).get("data", {}).get("klines") or []
        rows = []
        for line in klines:
            parts = str(line).split(",")
            if len(parts) < 6:
                continue
            try:
                rows.append({"date": parts[0], "open": float(parts[1]), "close": float(parts[2]),
                             "high": float(parts[3]), "low": float(parts[4]),
                             "volume": int(float(parts[5]))})
            except (ValueError, IndexError):
                continue
        if rows:
            rows.sort(key=lambda r: r["date"])
            return rows, "eastmoney-etf"
    except (SourceMiss, TransientMiss):
        pass
    except Exception as e:  # noqa: BLE001
        log(f"eastmoney-etf:{code} 未預期錯誤 {e}", "WARN")
    # 備源：Yahoo .SS/.SZ
    ysym = _etf_yahoo_symbol(digits)
    rows = fetch_yahoo(ysym)
    return rows, "yahoo-etf"


def fetch_etf_rows(code, use_cache=True, cache_ttl_days=0):
    """帶快取嘅 ETF 日K抓取（快取檔 ETF{code}.json，同港股 K 線同目錄同格式）。"""
    cache_file = CACHE_DIR / f"ETF{code}.json"
    if use_cache and cache_file.exists():
        try:
            blob = json.loads(cache_file.read_text(encoding="utf-8"))
            age = (dt.date.today() - dt.date.fromisoformat(blob["fetched_on"])).days
            if age <= cache_ttl_days and blob.get("rows"):
                return blob["rows"], "cache"
        except (ValueError, KeyError, TypeError):
            pass
    try:
        rows, src = fetch_etf_kline(code)
    except Exception as e:  # noqa: BLE001
        log(f"ETF K線抓取失敗 {code}：{e}", "WARN")
        return [], "none"
    if rows:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps({"fetched_on": dt.date.today().isoformat(),
                                          "source": src, "rows": rows},
                                         ensure_ascii=False), encoding="utf-8")
    return rows, src


def fetch_yfinance(symbol):
    """yfinance 主源（與掃描器同源）。auto_adjust=True＝前復權。"""
    try:
        import yfinance as yf
    except ImportError:
        raise SourceMiss("yfinance not installed")
    import math
    end = dt.date.today() + dt.timedelta(days=1)
    start = end - dt.timedelta(days=RANGE_DAYS)
    df = yf.download(_yahoo_symbol(symbol), start=start.isoformat(), end=end.isoformat(),
                     interval="1d", auto_adjust=True, progress=False, threads=False)
    if df is None or len(df) == 0:
        raise SourceMiss(f"yfinance:{symbol} 無數據")
    rows = []
    dates = df.index
    for i in range(len(dates)):
        try:
            c = df["Close"].iloc[i]
            if c is None or math.isnan(float(c)):
                continue
        except (TypeError, ValueError, KeyError):
            continue
        d = dates[i]
        dstr = d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10]

        def num(key, fallback):
            try:
                v = df[key].iloc[i]
                if v is None or math.isnan(float(v)):
                    return fallback
                return float(v)
            except Exception:  # noqa: BLE001
                return fallback

        rows.append({"date": dstr,
                     "open": round(num("Open", c), 4), "high": round(num("High", c), 4),
                     "low": round(num("Low", c), 4), "close": round(float(c), 4),
                     "volume": int(num("Volume", 0))})
    if not rows:
        raise SourceMiss(f"yfinance:{symbol} 解析後 0 根")
    return rows


SOURCES = {"yfinance": fetch_yfinance, "yahoo": fetch_yahoo,
           "eastmoney": fetch_eastmoney}
SOURCE_ORDER = ["yfinance", "yahoo", "eastmoney"]
_health_lock = threading.Lock()
_health = {}


def _health_open(name, limit=12):
    with _health_lock:
        return _health.get(name, 0) >= limit


def _health_record(name, ok):
    with _health_lock:
        _health[name] = 0 if ok else _health.get(name, 0) + 1


def fetch_rows(symbol, use_cache=True, cache_ttl_days=0):
    """回傳 (rows, source)。rows 依日期升序。

    cache_ttl_days 預設 0＝只信「今日抓嘅」快取：隔夜快取（age≥1）一律重抓，
    避免每日 run 用到昨日的 K 線令報告滯後一個交易日。
    """
    cache_file = CACHE_DIR / f"{symbol}.json"
    if use_cache and cache_file.exists():
        try:
            blob = json.loads(cache_file.read_text(encoding="utf-8"))
            age = (dt.date.today() - dt.date.fromisoformat(blob["fetched_on"])).days
            if age <= cache_ttl_days and blob.get("rows"):
                return blob["rows"], "cache"
        except (ValueError, KeyError, TypeError):
            pass
    for src in SOURCE_ORDER:
        if _health_open(src):
            continue
        try:
            rows = SOURCES[src](symbol)
            rows.sort(key=lambda r: r["date"])
            _health_record(src, True)
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            cache_file.write_text(json.dumps({"fetched_on": dt.date.today().isoformat(),
                                              "source": src, "rows": rows},
                                             ensure_ascii=False), encoding="utf-8")
            return rows, src
        except TransientMiss as e:
            _health_record(src, False)
            log(str(e), "WARN")
        except SourceMiss:
            continue
        except Exception as e:  # noqa: BLE001
            _health_record(src, False)
            log(f"{src}:{symbol} 未預期錯誤 {e}", "WARN")
    return [], "none"


def fetch_all(symbols, use_cache=True, max_workers=3):
    out = {}
    # 第一輪：yfinance 批量下載（一次 session 攔全部，CI 效能好很多）；
    # 批量缺檔／失敗嘅標的再行逐檔降級鏈
    missing = list(symbols)
    try:
        import math as _math
        import yfinance as yf
        yahoo_syms = {_yahoo_symbol(s): s for s in missing}
        end = dt.date.today() + dt.timedelta(days=1)
        start = end - dt.timedelta(days=RANGE_DAYS)
        df = yf.download(list(yahoo_syms.keys()), start=start.isoformat(), end=end.isoformat(),
                         interval="1d", auto_adjust=True, progress=False, threads=True,
                         group_by="ticker")
        if df is not None and not df.empty:
            for ysym, sym in yahoo_syms.items():
                try:
                    sub = df[ysym]
                except KeyError:
                    continue
                rows = []
                for i in range(len(sub)):
                    c = sub["Close"].iloc[i]
                    if c is None or _math.isnan(float(c)):
                        continue
                    d = sub.index[i]
                    dstr = d.strftime("%Y-%m-%d") if hasattr(d, "strftime") else str(d)[:10]

                    def _num(key, fallback):
                        try:
                            v = sub[key].iloc[i]
                            return fallback if v is None or _math.isnan(float(v)) else float(v)
                        except Exception:  # noqa: BLE001
                            return fallback

                    rows.append({"date": dstr,
                                 "open": round(_num("Open", float(c)), 4),
                                 "high": round(_num("High", float(c)), 4),
                                 "low": round(_num("Low", float(c)), 4),
                                 "close": round(float(c), 4),
                                 "volume": int(_num("Volume", 0))})
                rows.sort(key=lambda r: r["date"])
                if rows:
                    out[sym] = (rows, "yfinance-batch")
                    missing.remove(sym)
                    try:
                        CACHE_DIR.mkdir(parents=True, exist_ok=True)
                        (CACHE_DIR / f"{sym}.json").write_text(
                            json.dumps({"fetched_on": dt.date.today().isoformat(),
                                        "source": "yfinance-batch", "rows": rows},
                                       ensure_ascii=False), encoding="utf-8")
                    except OSError:
                        pass
            if missing:
                log(f"批量下載後仍缺 {len(missing)} 檔，行逐檔降級鏈")
    except Exception as e:  # noqa: BLE001
        log(f"yfinance 批量下載失敗，全行逐檔鏈：{e}", "WARN")
    with cf.ThreadPoolExecutor(max_workers=max_workers) as pool:
        futs = {pool.submit(fetch_rows, s, use_cache): s for s in missing}
        for fut in cf.as_completed(futs):
            s = futs[fut]
            try:
                out[s] = fut.result()
            except Exception as e:  # noqa: BLE001
                log(f"{s} 抓取例外 {e}", "ERROR")
                out[s] = ([], "none")
    # 第二輪補抓（錯開 rate-limit 窗口）
    failed = [s for s, (rows, _) in out.items() if not rows]
    for s in sorted(failed):
        time.sleep(0.4)
        rows, src = fetch_rows(s, use_cache=False)
        if rows:
            out[s] = (rows, src)
            log(f"{s} 第二輪補抓成功（{src}）")
    return out
