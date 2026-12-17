#!/usr/bin/env python3
"""港股板塊輪動 HTML 報告產生器（美股版格式風格）。

讀取 scripts/build_market_data.py 的產物 data/live_input.json（數據源沿用原掃描器：
Yahoo Finance + akshare 南向資金 + HKEX/東方財富南向持股），再補抓日K歷史給
板塊籃子圖表用。K線抓取鏈：yfinance（主源，與掃描器同源）→ Yahoo v8 chart API
→ 東方財富 push2his（備用源，前復權 fqt=1）。任何一環掛咗都自動降級；
全部連不上時 HTML 照常生成（表格＋北水摘要仍在，僅缺少圖表/K線區）。

產出（相對於本腳本位置）：
  output/港股板塊輪動簡報-<日期>.html   自包含單頁 HTML
  --summary-out 路徑                    純文字摘要（供 Discord／CI）
  output/rotation-manifest.json         可復現指紋（與 summary 同資料夾）
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import random
import statistics
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE / "_cache"
OUT_DIR = HERE / "output"

# 批量下載第一輪優先用 scripts/hk_kline.py 嘅 fetch_all（yfinance 一次session批量）；
# import 失敗（單檔部署冇 scripts/）先退化用本檔內嵌嘅逐檔鏈
try:
    sys.path.insert(0, str(HERE.parent / "scripts"))
    from hk_kline import fetch_all as _hk_fetch_all
    from hk_kline import fetch_etf_rows as _hk_fetch_etf_rows
except Exception:  # noqa: BLE001
    _hk_fetch_all = None
    _hk_fetch_etf_rows = None

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
RANGE_DAYS = 730            # 抓約 2 年日K（HTML 內預設顯示最近 250 根 ≈ 1 年）
CANDLE_BARS = 250
RETRYABLE_HTTP = (429, 500, 502, 503, 504)
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, OSError)

BENCHMARK = "2800.HK"

# 頁面時鐘一律用香港時間（UTC+8，無夏令時），避免 GitHub Actions（UTC）出錯時區
HKT = dt.timezone(dt.timedelta(hours=8), "HKT")

# ── 繁簡統一：個股名來自港交所／東方財富（簡體），頁面顯示一律轉繁體（香港字形）──
# opencc 缺席時不轉換（只降級，不當機）：個股名照原文顯示
_NAME_KEYS = {"股份", "名稱", "名称", "股票名", "Name", "name", "etf_name", "display"}
try:
    from opencc import OpenCC as _OpenCC
    _S2HK = _OpenCC("s2hk")
except Exception:  # noqa: BLE001
    _S2HK = None


def to_hant(s):
    """簡體 → 繁體（s2hk：香港用字，如「裏」「着」按港式）。"""
    if _S2HK is None or not isinstance(s, str) or not s:
        return s
    return _S2HK.convert(s)


def hantify(obj):
    """遞歸把股票名稱欄位轉繁體；其餘欄位（數字／說明文字）原樣返回。"""
    if isinstance(obj, dict):
        return {k: (to_hant(v) if (k in _NAME_KEYS and isinstance(v, str)) else hantify(v))
                for k, v in obj.items()}
    if isinstance(obj, list):
        return [hantify(x) for x in obj]
    return obj

# 與 scripts/build_market_data.py 同一組板塊定義（籃子 K 線圖用）
CORE_SECTORS = [
    {"name": "科技", "symbols": ["0700.HK", "9988.HK", "3690.HK", "9618.HK"]},
    {"name": "保險", "symbols": ["2318.HK", "1299.HK", "2628.HK", "0966.HK"]},
    {"name": "券商", "symbols": ["6030.HK", "6886.HK", "6066.HK", "2611.HK"]},
    {"name": "內銀", "symbols": ["0939.HK", "1398.HK", "3988.HK", "1288.HK"]},
    {"name": "地產", "symbols": ["0016.HK", "1113.HK", "0688.HK", "0012.HK"]},
    {"name": "公用", "symbols": ["0002.HK", "0006.HK", "0836.HK", "2638.HK"]},
    {"name": "電訊", "symbols": ["0941.HK", "0728.HK", "0762.HK", "0682.HK"]},
    {"name": "能源", "symbols": ["0883.HK", "0857.HK", "0386.HK", "1898.HK"]},
    {"name": "醫藥", "symbols": ["1093.HK", "1177.HK", "2269.HK", "2359.HK"]},
    {"name": "消費", "symbols": ["2319.HK", "2313.HK", "0322.HK", "0151.HK"]},
    {"name": "汽車", "symbols": ["1211.HK", "0175.HK", "9868.HK", "2333.HK"]},
]
THEME_SECTORS = [
    {"name": "平台互聯網", "symbols": ["9988.HK", "3690.HK", "0700.HK", "9618.HK"]},
    {"name": "AI概念", "symbols": ["9888.HK", "0700.HK", "1810.HK", "9999.HK"]},
    {"name": "晶片", "symbols": ["0981.HK", "1347.HK", "1385.HK", "0522.HK"]},
    {"name": "光學", "symbols": ["2382.HK", "2018.HK", "1478.HK", "0285.HK"]},
    {"name": "CXO", "symbols": ["2359.HK", "2269.HK", "3759.HK", "3347.HK"]},
    {"name": "光伏", "symbols": ["0968.HK", "3800.HK", "1108.HK", "3868.HK"]},
    {"name": "黃金", "symbols": ["2899.HK", "1818.HK", "1787.HK", "3933.HK"]},
    {"name": "航運", "symbols": ["1919.HK", "0316.HK", "1308.HK", "1138.HK"]},
    {"name": "物管", "symbols": ["1209.HK", "6098.HK", "6626.HK", "1995.HK"]},
    {"name": "中概電商", "symbols": ["9618.HK", "9988.HK", "1024.HK", "9878.HK"]},
    {"name": "博彩", "symbols": ["1928.HK", "1128.HK", "0027.HK", "0880.HK"]},
    {"name": "機器人", "symbols": ["1810.HK", "2015.HK", "1211.HK", "0700.HK"]},
    {"name": "創新藥", "symbols": ["2269.HK", "1801.HK", "9688.HK", "9995.HK"]},
    {"name": "內房", "symbols": ["0688.HK", "1109.HK", "0960.HK", "2007.HK"]},
]
ALL_DEFS = CORE_SECTORS + THEME_SECTORS
ALL_SYMBOLS = sorted({BENCHMARK} | {s for x in ALL_DEFS for s in x["symbols"]})


def log(msg, level="INFO"):
    prefix = {"INFO": "[INFO]", "WARN": "[WARN]", "ERROR": "[ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


# ──────────────────────────────────────────────
# 抓取（yfinance → Yahoo chart API → 東方財富，快取 + 併發 + 熔斷）
# ──────────────────────────────────────────────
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


def fetch_tencent(symbol):
    """騰訊財經 hkfqkline 日K（qfq 前復權）。

    加入原因：本地實測 yahoo 對港股回 403、東財 push2his 約 6 次先成功一次
    （RemoteDisconnected），令基準股 2800.HK 一抓唔到就整份報告冇圖。騰訊源實測
    4/4 一次成功、730 根齊全，故排在 eastmoney 之前做港股主備源。
    行格式：[日期, 開, 收, 高, 低, 成交量, {}, ...]
    """
    code = "".join(ch for ch in symbol if ch.isdigit()).zfill(5)
    url = ("https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?"
           + urllib.parse.urlencode({"param": f"hk{code},day,,,{RANGE_DAYS},qfq"}))
    raw = _http_get(url, {"User-Agent": BROWSER_UA, "Referer": "https://gu.qq.com/"},
                    timeout=20, max_retries=3, backoff=1.5,
                    label=f"tencent:{symbol}")
    payload = json.loads(raw.decode("utf-8", "replace"))
    node = ((payload or {}).get("data") or {}).get(f"hk{code}") or {}
    klines = node.get("qfqday") or node.get("day") or []
    rows = []
    for line in klines:
        if not isinstance(line, list) or len(line) < 5:
            continue
        try:
            rows.append({
                "date": str(line[0])[:10],
                "open": float(line[1]), "close": float(line[2]),
                "high": float(line[3]), "low": float(line[4]),
                "volume": int(float(line[5])) if len(line) > 5 and line[5] else 0,
            })
        except (ValueError, TypeError):
            continue
    if not rows:
        raise SourceMiss(f"tencent:{symbol} 解析後 0 根")
    return rows


SOURCES = {"yfinance": fetch_yfinance, "yahoo": fetch_yahoo,
           "tencent": fetch_tencent, "eastmoney": fetch_eastmoney}
SOURCE_ORDER = ["yfinance", "yahoo", "tencent", "eastmoney"]
_health_lock = threading.Lock()
_health = {}


def _health_open(name, limit=20):
    with _health_lock:
        return _health.get(name, 0) >= limit


def _health_record(name, ok):
    with _health_lock:
        _health[name] = 0 if ok else _health.get(name, 0) + 1


def fetch_one(symbol, use_cache=True, cache_ttl_days=0):
    """回傳 (rows, source)。rows 依日期升序。

    cache_ttl_days 預設 0＝只信「今日抓嘅」快取：隔夜快取（age≥1）一律重抓，
    避免 CI 每日 run 用到昨日的 K 線令籃子圖／基準日滯後一個交易日。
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


def fetch_all(symbols, use_cache=True):
    out = {}
    with cf.ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(fetch_one, s, use_cache): s for s in symbols}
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
        rows, src = fetch_one(s, use_cache=False)
        if rows:
            out[s] = (rows, src)
            log(f"{s} 第二輪補抓成功（{src}）")
    return out


# ──────────────────────────────────────────────
# 計算（與掃描器同口徑：相對 2800.HK 超額）
# ──────────────────────────────────────────────
def pct(new, old):
    return new / old - 1.0


def fmt_pct(v):
    return "—" if v is None else f"{v * 100:+.1f}%"


def parse_pct_str(value):
    import re
    text = str(value).strip().replace("%", "").replace("+", "")
    m = re.search(r"\d+(?:\.\d+)?", text)
    return (float(m.group(0)) / 100.0) if m else None


def sma_series(closes, window=250):
    out, s = [], 0.0
    for i, c in enumerate(closes):
        s += c
        if i >= window:
            s -= closes[i - window]
        out.append(s / window if i >= window - 1 else None)
    return out


def avg_ret(closes_by_sym, lookback):
    """籃子等權平均區間報酬（各股自己計，再平均）——與掃描器 average_return 同口徑。"""
    vals = []
    for closes in closes_by_sym:
        if len(closes) < lookback + 1:
            continue
        vals.append(pct(closes[-1], closes[-(lookback + 1)]))
    return statistics.mean(vals) if vals else None


def build_sector_rows(input_rows, defs, kind_key, history_map, bench_day, bench_5, bench_20,
                      bench_60=None):
    """優先用 live_input.json 的數值欄位（掃描器口徑）；冇就用地圖歷史重算；再冇就parse字串。

    rel60（60 日相對超額）live_input 冇供應，一律由 2 年日K 現場重算——history_map 本身
    已有 730 日資料，屬零額外網絡成本。
    """
    by_name = {r.get(kind_key, ""): r for r in input_rows}
    rows = []
    for item in defs:
        src = by_name.get(item["name"], {})
        closes_by_sym = [[c for _, c in history_map[s]] for s in item["symbols"] if s in history_map]
        day_rel = src.get("_day_rel")
        rel5 = src.get("_rel5")
        rel20 = src.get("_rel20")
        if day_rel is None and closes_by_sym:
            day_avg = avg_ret(closes_by_sym, 1)
            day_rel = None if day_avg is None or bench_day is None else day_avg - bench_day
        if rel5 is None and closes_by_sym and bench_5 is not None:
            rel5_avg = avg_ret(closes_by_sym, 5)
            rel5 = None if rel5_avg is None else rel5_avg - bench_5
        if rel20 is None and closes_by_sym and bench_20 is not None:
            rel20_avg = avg_ret(closes_by_sym, 20)
            rel20 = None if rel20_avg is None else rel20_avg - bench_20
        rel60 = None
        if closes_by_sym and bench_60 is not None:
            rel60_avg = avg_ret(closes_by_sym, 60)
            rel60 = None if rel60_avg is None else rel60_avg - bench_60
        if day_rel is None and src.get("當日"):
            day_rel = parse_pct_str(src["當日"])
        rows.append({
            "name": item["name"],
            "display": src.get("代碼", item["symbols"][0].replace(".HK", "")),
            "symbols": item["symbols"],
            "day_rel": None if day_rel is None else round(day_rel * 100, 2),
            "rel5": None if rel5 is None else round(rel5 * 100, 2),
            "rel20": None if rel20 is None else round(rel20 * 100, 2),
            "rel60": None if rel60 is None else round(rel60 * 100, 2),
            "day_rel_s": fmt_pct(day_rel),
            "rel5_s": fmt_pct(rel5),
            "rel20_s": fmt_pct(rel20),
            "rel60_s": fmt_pct(rel60),
            "short": src.get("短期", ""),
            "mid": src.get("中期", ""),
            "action": src.get("動作", ""),
        })
    return rows


def build_basket_candles(defs, history_map, bench_rows):
    """每個板塊：籃子等權（各股基準日歸零）vs 2800.HK，最近 CANDLE_BARS 根。

    以基準日曆 ALIGN：各成員喺基準日上冇交易就沿用最後收市價（forward fill），
    避免停牌股成日缺失。返回值 key＝板塊名。
    """
    if not bench_rows:
        return {}
    bench_dates = [r["date"] for r in bench_rows][-CANDLE_BARS:]
    bench_closes = {r["date"]: r["close"] for r in bench_rows}
    bench_base = bench_closes.get(bench_dates[0])
    if not bench_base:
        return {}
    bench_series = [round(bench_closes[d] / bench_base * 100, 2) if d in bench_closes else None
                    for d in bench_dates]
    out = {}
    for item in defs:
        member_maps = []
        for sym in item["symbols"]:
            rows = history_map.get(sym)
            if not rows:
                continue
            member_maps.append({r["date"]: r["close"] for r in rows})
        if len(member_maps) < 2:
            continue
        first_date = bench_dates[0]
        # 各成員股以窗內第一日（或之前最後已知價）為基準 normalize 到 100
        bases = []
        for m in member_maps:
            base_val = m.get(first_date)
            if base_val is None:
                prior = [v for kd, v in m.items() if kd <= first_date]
                base_val = prior[-1] if prior else None
            bases.append(base_val)
        basket = []
        for d in bench_dates:
            vals = []
            for m, base_val in zip(member_maps, bases):
                cur = m.get(d)
                if cur is None:
                    prior = [v for kd, v in m.items() if kd <= d]
                    cur = prior[-1] if prior else None
                if base_val and cur:
                    vals.append(cur / base_val * 100)
            basket.append(round(statistics.mean(vals), 2) if vals else None)
        if not any(v is not None for v in basket):
            continue
        out[item["name"]] = {
            "name": item["name"],
            "dates": [d[5:] for d in bench_dates],
            "basket": basket,
            "bench": bench_series,
            "members": item["symbols"],
        }
    return out


def regime_from_breadth(core_rows, southbound_rows):
    """規則式市場定性：廣度（核心板塊相對盈富升跌家數）＋北水方向。"""
    ups = sum(1 for r in core_rows if (r.get("day_rel") or 0) > 0)
    downs = sum(1 for r in core_rows if (r.get("day_rel") or 0) < 0)
    total = len(core_rows)
    if total and ups >= 8:
        verdict = "核心板塊擴散"
    elif total and downs >= 6:
        verdict = "核心板塊收斂"
    else:
        verdict = "核心板塊分化"
    sb_dir = ""
    sb_amt = ""
    for row in southbound_rows or []:
        if row.get("區間") == "當日":
            sb_dir = row.get("方向", "")
            sb_amt = row.get("金額", "")
    desc = f"{ups}升/{downs}跌/{total}個核心板塊跑贏/跑輸 2800.HK"
    if sb_dir:
        desc += f"；北水當日{sb_dir} {sb_amt}"
    if "擴散" in verdict and "淨流入" in sb_dir:
        attitude = "進攻"
        tone = ("板塊普漲加上北水淨流入，資金風險偏好偏高；留意強勢組會否延續。",
                "漲幅已大的組別小心追高。")
    elif "收斂" in verdict and "淨流出" in sb_dir:
        attitude = "防守"
        tone = ("核心板塊收斂且北水淨流出，資金轉守；以觀望為主。",
                "北水持續流出時唔好急住撈底。")
    elif "擴散" in verdict or "淨流入" in sb_dir:
        attitude = "輪動"
        tone = ("結構性輪動中：揀短中期同步改善、仲行緊贏盈富嘅組別。",
                "輪動快，注碼分散、唔好單押一個主題。")
    else:
        attitude = "中性"
        tone = ("強弱訊號_mix_，方向未明；等確認先動作。",
                "數據不足或訊號矛盾時，保守為上。")
    return {
        "label": verdict,
        "description": desc,
        "attitude": attitude,
        "tone": {"action": tone[0], "warning": tone[1]},
    }


def _closes_of(history_map, sym):
    """history_map 值可以是 row dict 列表、(date, close) tuple 列表，或純收市價列表。"""
    v = history_map.get(sym) or []
    if not v:
        return []
    if isinstance(v[0], dict):
        return [r["close"] for r in v]
    if isinstance(v[0], (int, float)):
        return [float(c) for c in v]
    return [c for _, c in v]


def weekly_block(history_map, defs=None):
    """5 日滾動回顧：每板塊 5 日相對/絕對報酬＋排名變化（rel20 五個交易日前 vs 而家）。

    排名口徑同主表一致（20 日相對 2800.HK）；rank_then 用 5 日前截點的 rel20 計秩。
    defs=None 時計晒核心＋主題；有 defs 就只計嗰組。
    回傳 [{name, kind, ret5_rel, ret5_abs, rank_then, rank_now, rank_delta}]，rank_delta>0＝上升。
    """
    bench_closes = _closes_of(history_map, BENCHMARK)
    if len(bench_closes) < 26:
        return []
    b5 = pct(bench_closes[-1], bench_closes[-6])
    b20 = pct(bench_closes[-1], bench_closes[-21])
    b20_then = pct(bench_closes[-6], bench_closes[-26])
    groups = (("core", CORE_SECTORS), ("theme", THEME_SECTORS)) if defs is None else (("core", defs),)
    raw = []
    for kind, group in groups:
        for item in group:
            closes_by_sym = [_closes_of(history_map, s) for s in item["symbols"] if s in history_map]
            closes_by_sym = [cs for cs in closes_by_sym if len(cs) >= 26]
            if not closes_by_sym:
                continue
            ret5 = statistics.mean(pct(cs[-1], cs[-6]) for cs in closes_by_sym)
            rel20_now = statistics.mean(pct(cs[-1], cs[-21]) for cs in closes_by_sym) - b20
            rel20_then = statistics.mean(pct(cs[-6], cs[-26]) for cs in closes_by_sym) - b20_then
            raw.append({"name": item["name"], "kind": kind,
                        "ret5_rel": round((ret5 - b5) * 100, 2),
                        "ret5_abs": round(ret5 * 100, 2),
                        "rel20_now": rel20_now, "rel20_then": rel20_then})
    if not raw:
        return []
    by_now = sorted(raw, key=lambda r: -r["rel20_now"])
    by_then = sorted(raw, key=lambda r: -r["rel20_then"])
    rank_now = {r["name"]: i + 1 for i, r in enumerate(by_now)}
    rank_then = {r["name"]: i + 1 for i, r in enumerate(by_then)}
    out = []
    for r in raw:
        out.append({"name": r["name"], "kind": r["kind"],
                    "ret5_rel": r["ret5_rel"], "ret5_abs": r["ret5_abs"],
                    "rank_then": rank_then[r["name"]], "rank_now": rank_now[r["name"]],
                    "rank_delta": rank_then[r["name"]] - rank_now[r["name"]]})
    out.sort(key=lambda r: -r["ret5_rel"])
    return out


def weekly_summary_text(weekly_rows):
    if not weekly_rows:
        return ""
    top = weekly_rows[:3]
    movers = sorted(weekly_rows, key=lambda r: -r["rank_delta"])
    rise = movers[0] if movers and movers[0]["rank_delta"] > 0 else None
    fall = sorted(weekly_rows, key=lambda r: r["rank_delta"])[0] if movers else None
    parts = ["本週 5 日相對強弱：" + "、".join(
        f"{r['name']} {r['ret5_rel']:+.1f}%" for r in top)]
    if rise:
        parts.append(f"排名上升最多：{rise['name']}（{rise['rank_then']}→{rise['rank_now']}）")
    if fall and fall["rank_delta"] < 0:
        parts.append(f"排名回落最多：{fall['name']}（{fall['rank_then']}→{fall['rank_now']}）")
    return "；".join(parts) + "。"


def short_status(day_rel, rel5):
    if day_rel >= 0.01 and rel5 >= 0.02:
        return "轉強"
    if day_rel >= 0.003 and rel5 >= 0:
        return "輪入"
    if day_rel < 0 and rel5 >= 0.02:
        return "鈍化"
    if rel5 <= -0.02 and day_rel < -0.003:
        return "轉弱"
    return "整理"


def mid_status(rel20):
    if rel20 >= 0.05:
        return "強勢"
    if rel20 >= 0.015:
        return "改善"
    if rel20 > -0.015:
        return "中性"
    if rel20 > -0.05:
        return "偏弱"
    return "弱勢"


def action_status(short, mid):
    if mid == "強勢":
        if short == "鈍化":
            return "等回調"
        if short == "整理":
            return "不追高"
        return "可留意"
    if mid == "改善":
        return "可留意" if short in {"轉強", "輪入"} else "觀察"
    if mid == "中性":
        return "暫觀察" if short == "轉弱" else "觀察"
    return "暫回避" if short == "轉弱" else "遠觀"


def etf_sector_rows(etf_holdings, history_map, bench_day, bench_5, bench_20, bench_60=None):
    """ETF 板塊 basket：每隻港股通 ETF 的前 N 大持股做等權籃子，計相對強弱。

    history_map 值係 row dict 列表（{date, close, ...}），同 build_basket_candles 一致。
    """
    rows = []
    for code, info in (etf_holdings.get("etfs") or {}).items():
        syms = [h["sym"] for h in (info.get("holdings") or []) if h.get("sym") in history_map]
        if len(syms) < 2:
            continue
        closes_by_sym = [[r["close"] for r in history_map[s]] for s in syms]
        day = avg_ret(closes_by_sym, 1)
        rel5 = avg_ret(closes_by_sym, 5)
        rel20 = avg_ret(closes_by_sym, 20)
        rel60_avg = avg_ret(closes_by_sym, 60)
        d = None if (day is None or bench_day is None) else day - bench_day
        r5 = None if (rel5 is None or bench_5 is None) else rel5 - bench_5
        r20 = None if (rel20 is None or bench_20 is None) else rel20 - bench_20
        r60 = None if (rel60_avg is None or bench_60 is None) else rel60_avg - bench_60
        short = short_status(d, r5) if d is not None and r5 is not None else ""
        mid = mid_status(r20) if r20 is not None else ""
        rows.append({"name": "ETF·" + info.get("sector", code), "sector": info.get("sector", code),
                     "etf_code": code, "etf_name": info.get("name", ""),
                     "display": code,
                     "symbols": syms,
                     "day_rel": None if d is None else round(d * 100, 2),
                     "rel5": None if r5 is None else round(r5 * 100, 2),
                     "rel20": None if r20 is None else round(r20 * 100, 2),
                     "rel60": None if r60 is None else round(r60 * 100, 2),
                     "day_rel_s": fmt_pct(d), "rel5_s": fmt_pct(r5), "rel20_s": fmt_pct(r20),
                     "rel60_s": fmt_pct(r60),
                     "short": short, "mid": mid,
                     "action": action_status(short, mid) if short and mid else ""})
    rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))
    return rows


def merge_main_rows(etf_rows, core_rows, theme_rows):
    """合併主表：先 ETF 板塊（去重），再用冇被 ETF 覆蓋的股票籃子補全。

    去重口徑：籃子板塊名同 ETF 板塊名相同＝視為已覆蓋（科技/消費/汽車/創新藥等）；
    概念級重疊（醫藥≈醫療健康、平台互聯網≈互聯網）唔自動合併，避免誤刪。
    每行帶 chart 描述：ETF 行用 etf_candles 陰陽燭，籃子行用 basket 折線。
    """
    main = []
    seen = set()
    for r in etf_rows:
        seen.add(r["sector"])
        # 主表顯示用板塊名（唔帶 ETF· 前綴），chart 描述先標明係 ETF 陰陽燭
        main.append({**r, "name": r["sector"], "kind": "etf",
                     "chart": {"type": "etf", "code": r["etf_code"]}})
    for group in (core_rows, theme_rows):
        for r in group:
            if r["name"] in seen:
                continue
            seen.add(r["name"])
            main.append({**r, "kind": "basket", "etf_code": "", "etf_name": "",
                         "chart": {"type": "basket", "key": r["name"]}})
    return main


def southbound_sanity_note(south_rows_raw):
    """北水數據 sanity check：筆數過少或單日淨買額偏離常態（>500億）時回傳提示。"""
    if not south_rows_raw:
        return ""
    if len(south_rows_raw) < 5:
        return "北水數據少於 5 筆，區間匯總可能不完整"
    amts = [abs(float(r.get("淨買額") or 0)) for r in south_rows_raw[-20:]]
    peak = max(amts)
    if peak > 500:
        return f"北水單日淨買額峰值 {peak:.0f} 億偏離常態（歷史多見 ±100 億內），請人手核對"
    return ""


# ══════════════════════════════════════════════════════════════════════════
#  L1／L2／L4 深化：三窗一致性、貢獻分解、北水板塊化、突破前 Watchlist
# ══════════════════════════════════════════════════════════════════════════

def persistence_rows(rows):
    """三窗口一致性（L4）：5／20／60 日相對 2800.HK 同向＝結構性，背離＝短線噪音或末段。

    單一 20 日窗口的問題：實測 2026-12-11 港股，11 個核心板塊有 6 個 5 日與 20 日方向相反
    （醫藥 20日 +7.1% 但 5日 −1.6%；汽車 20日 −1.4% 但 5日 +7.1%）。三窗口交叉驗證可把
    「真正在輪入」與「已經走完」分開。
    """
    out = []
    for r in rows:
        w5, w20, w60 = r.get("rel5"), r.get("rel20"), r.get("rel60")
        if w20 is None or w60 is None:
            continue
        pos = sum(1 for v in (w5, w20, w60) if v is not None and v > 0)
        neg = sum(1 for v in (w5, w20, w60) if v is not None and v < 0)
        if pos == 3:
            state, tag = "三窗同向強", "結構性資金流入，回踩可加"
        elif neg == 3:
            state, tag = "三窗同向弱", "結構性流出，反彈減倉"
        elif w20 > 0 and w60 > 0 and w5 is not None and w5 <= 0:
            state, tag = "強勢回踩", "中期仍強，短線歇腳"
        elif w5 is not None and w5 > 0 and w20 <= 0 and w60 <= 0:
            state, tag = "短線反彈", "未確認，勿追高"
        elif w5 is not None and w5 > 0 and w20 > 0 and w60 <= 0:
            state, tag = "中期修復", "60日仍負，等確認"
        elif w20 > 0 and w5 is not None and w5 <= 0 and w60 <= 0:
            state, tag = "強勢鈍化", "兩個窗口已轉弱"
        else:
            state, tag = "方向混雜", "等窗口收斂"
        out.append({"name": r["name"], "rel5": w5, "rel20": w20, "rel60": w60,
                    "state": state, "tag": tag,
                    "gap": round(w20 - w60, 2)})
    out.sort(key=lambda x: -(x["rel20"] or 0))
    return out


def contribution_rows(rows, history_map, bench20):
    """20 日超額歸因（L1）：每隻成員貢獻 (rᵢ − r_2800)/n，全部成員加總＝板塊超額。

    口徑說明：等權籃子，所以單一成員權重 = 1/n；貢獻單位為百分點（pp），已 ×100。
    breadth＝籃子內跑贏 2800 的成員數，用來看「是一個板塊在動，還是只有一兩隻在撐」。
    """
    if bench20 is None:
        return []
    out = []
    for r in rows:
        rets = []
        for sym in r.get("symbols") or []:
            cs = _closes_of(history_map, sym)
            if cs and len(cs) >= 21:
                rets.append((sym, pct(cs[-1], cs[-21])))
        if len(rets) < 2:
            continue
        n = len(rets)
        parts = [{"sym": s.replace(".HK", ""), "c": (v - bench20) / n * 100.0} for s, v in rets]
        parts.sort(key=lambda p: -p["c"])
        excess = sum(p["c"] for p in parts)
        gross = sum(abs(p["c"]) for p in parts) or 1.0
        out.append({
            "name": r["name"],
            "kind": r.get("kind", "basket"),
            "excess": round(excess, 2),
            "breadth": sum(1 for _, v in rets if v > bench20),
            "n": n,
            "top": parts[0]["sym"], "top_c": round(parts[0]["c"], 2),
            "worst": parts[-1]["sym"], "worst_c": round(parts[-1]["c"], 2),
            "conc": round(abs(parts[0]["c"]) / gross * 100),
            "parts": [{"sym": p["sym"], "c": round(p["c"], 2)} for p in parts],
        })
    out.sort(key=lambda x: -x["excess"])
    return out


SB_API = "https://datacenter-web.eastmoney.com/web/api/data/v1/get"
SB_HEADERS = {
    "User-Agent": ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                   "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"),
    "Referer": "https://data.eastmoney.com/hsgtV2/hsgtDetail/ggzj.html",
}


def _sb_api(params, timeout=40):
    q = urllib.parse.urlencode({"source": "WEB", "client": "WEB", **params})
    req = urllib.request.Request(SB_API + "?" + q, headers=SB_HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        obj = json.loads(resp.read().decode("utf-8", "replace"))
    result = obj.get("result") if isinstance(obj, dict) else None
    if not result:
        raise ValueError(f"南向 API 無結果：{str(obj)[:150]}")
    return result.get("data") or []


def _sb_trade_dates(n=25):
    rows = _sb_api({"reportName": "RPT_MUTUAL_TRADEDATE", "columns": "ALL",
                    "filter": '(MUTUAL_TYPE="S")',
                    "sortColumns": "HOLD_DATE", "sortTypes": "-1",
                    "pageNumber": "1", "pageSize": str(n)})
    return [str(r.get("HOLD_DATE") or "")[:10] for r in rows if r.get("HOLD_DATE")]


def _sb_holdings(date, use_cache=True):
    """某交易日南向持股全表 → {5位代碼: {cap, shares, add_cap, ratio}}。

    每頁上限 500（傳 2000 都只回 500），實測 668 檔 → 2 頁；逐日快取，同一交易日只抓一次。
    """
    cache_f = CACHE_DIR / f"sb_hold_{date}.json"
    if use_cache and cache_f.exists():
        try:
            return json.loads(cache_f.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            pass
    out = {}
    for page in (1, 2):
        rows = _sb_api({"reportName": "RPT_MUTUAL_STOCK_HOLDRANKS", "columns": "ALL",
                        "filter": f"(INTERVAL_TYPE=\"1\")(RN=1)(TRADE_DATE='{date}')",
                        "sortColumns": "HOLD_MARKET_CAP", "sortTypes": "-1",
                        "pageNumber": str(page), "pageSize": "500"})
        if not rows:
            break
        for r in rows:
            code = str(r.get("SECURITY_CODE") or "").strip()
            if not code:
                continue
            out[code.zfill(5)] = {
                "cap": round(float(r.get("HOLD_MARKET_CAP") or 0), 0),
                "shares": float(r.get("HOLD_SHARES") or 0),
                "add": round(float(r.get("ADD_MARKET_CAP") or 0), 0),
                "ratio": float(r.get("HOLD_SHARES_RATIO") or 0),
                "close": float(r.get("CLOSE_PRICE") or 0),
            }
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_f.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    except OSError as e:
        log(f"南向持股快取寫入失敗：{e}", "WARN")
    return out


def southbound_sector_block(rows, use_cache=True):
    """北水板塊化（L2）：南向持股按籃子聚合，計 1／5／20 日淨買估算（億元）。

    淨買估算口徑：Σ(持股數變動 × 現價)。持股數變動不受股價波動污染，比「持倉市值變動」乾淨；
    當日則直接用東財 ADD_MARKET_CAP（當日增持市值，源頭已算好）。
    """
    try:
        dates = _sb_trade_dates(25)
    except Exception as e:  # noqa: BLE001 — 網絡層任何失敗都只降級
        log(f"南向交易日抓取失敗，北水板塊區隱藏：{e}", "WARN")
        return None
    if len(dates) < 2:
        return None
    latest = dates[0]
    i5 = 5 if len(dates) > 5 else len(dates) - 1
    i20 = 20 if len(dates) > 20 else len(dates) - 1
    try:
        now = _sb_holdings(latest, use_cache)
        d5 = _sb_holdings(dates[i5], use_cache)
        d20 = _sb_holdings(dates[i20], use_cache)
    except Exception as e:  # noqa: BLE001
        log(f"南向持股抓取失敗，北水板塊區隱藏：{e}", "WARN")
        return None
    if not now:
        return None

    def net_buy(base_map, label):
        """Σ(股數變動 × 現價)／1e8 = 億元。"""
        total, n = 0.0, 0
        for sym, cur in now.items():
            old = base_map.get(sym)
            if not old or not old.get("shares"):
                continue
            price = cur.get("close") or old.get("close") or 0
            total += (cur["shares"] - old["shares"]) * price
            n += 1
        return round(total / 1e8, 2), n

    tot5, n5 = net_buy(d5, "5d")
    tot20, n20 = net_buy(d20, "20d")
    tot1 = round(sum(v["add"] for v in now.values()) / 1e8, 2)

    out = []
    for r in rows:
        # 籃子代碼有兩種寫法（0700.HK 4 位 / 09988.HK 5 位），南向全表用 5 位補零做主鍵
        syms = [str(s).replace(".HK", "").zfill(5) for s in (r.get("symbols") or [])]
        hit = [s for s in syms if s in now]
        if not hit:
            continue
        cap = sum(now[s]["cap"] for s in hit)
        if cap <= 0:
            continue
        sb1 = round(sum(now[s]["add"] for s in hit) / 1e8, 2)

        def agg(base_map):
            tot, w, wsum = 0.0, 0, 0.0
            for s in hit:
                old = base_map.get(s)
                if not old or not old.get("shares"):
                    continue
                price = now[s].get("close") or old.get("close") or 0
                tot += (now[s]["shares"] - old["shares"]) * price
                w += 1
                wsum += old["shares"] * price
            pct = (tot / wsum * 100) if wsum > 0 else None
            return round(tot / 1e8, 2), (None if pct is None else round(pct, 2)), w

        sb5, pct5, _ = agg(d5)
        sb20, pct20, _ = agg(d20)
        ratio = sum(now[s]["ratio"] * now[s]["cap"] for s in hit) / cap
        row_out = {"name": r["name"], "kind": r.get("kind", "basket"),
                   "sb1": sb1, "sb5": sb5, "sb20": sb20, "sb20_pct": pct20,
                   "hold": round(cap / 1e8, 1), "ratio": round(ratio, 2),
                   "coverage": len(hit), "total": len(syms),
                   "rel20": r.get("rel20")}
        row_out["quad"] = _quadrant(row_out)[0]
        out.append(row_out)
    if not out:
        return None
    out.sort(key=lambda x: -(x["sb20"] if x["sb20"] is not None else -9e9))
    return {"rows": out, "date": latest, "d5": dates[i5], "d20": dates[i20],
            "market": {"sb1": tot1, "sb5": tot5, "sb20": tot20,
                       "n5": n5, "n20": n20, "stocks": len(now)}}


def watchlist_rows(momentum):
    """突破前 Watchlist（C1–C4）：候選池＝完整排名前 60 ＋ 超強勢 ＋ 貼近 250 日線。

    C1 距 250 日線 0–15%（未追高）／C2 250 日線 20 日斜率為正／C3 排名較 5 日前改善
    （RankDelta > 0，掃描器已算）／C4 量比 ≤ 1.5（未爆量追高）。
    註：VolRatio 是「當日量 ÷ 前 20 日均量」的量比，不是波動收縮，所以 C4 用「未爆量」定義。
    """
    if not momentum:
        return []
    pool = {}
    for key in ("top_full", "cat_strong", "cat_near_sma"):
        for r in momentum.get(key) or []:
            pool.setdefault(r.get("Symbol"), r)
    out = []
    for sym, r in pool.items():
        if not sym:
            continue
        d = r.get("DistToSMA250")
        slope = r.get("SMA250Slope")
        delta = r.get("RankDelta")
        vol = r.get("VolRatio")
        c = [d is not None and 0 <= d <= 15,
             slope is not None and slope > 0,
             delta is not None and delta > 0,
             vol is not None and vol <= 1.5]
        score = sum(c)
        if score < 3:
            continue
        secs = r.get("sectors") or [r.get("sector") or ""]
        out.append({"Symbol": sym, "Name": r.get("Name", ""), "sector": secs[0],
                    "score": score, "c": [bool(x) for x in c],
                    "dist": d, "slope": slope, "delta": delta, "vol": vol,
                    "rank": r.get("Rank"), "price": r.get("Price"),
                    "streak": r.get("StreakDays")})
    out.sort(key=lambda x: (-x["score"], -(x["rank"] or 0)))
    return out[:20]


def _quadrant(row):
    """北水 × 超額四象限。回傳 (短標, 語氣)。語氣 up=利好組合，down=不利。"""
    sb, rel = row.get("sb20"), row.get("rel20")
    if sb is None or rel is None:
        return "—", ""
    if sb >= 0 and rel >= 0:
        return "流入且強", "up"
    if sb >= 0 and rel < 0:
        return "流入未反映", ""
    if sb < 0 and rel >= 0:
        return "強但資金走", "down"
    return "雙弱", "down"


def deep_summary(persist, contrib, sb_sector, watch):
    """今日總結的「深化解讀」：把三窗／歸因／北水／Watchlist 的結論壓成 4 行。

    寫法刻意唔重複 live_input 嘅 headline（掃描器講當日強弱），而係答「呢個強弱可信幾多、
    邊個喺撐、資金同價格有冇背離、有咩喺突破前」——每行都帶可點擊核對的板塊名。
    """
    lines = []

    # 1) 結構性 vs 短線噪音
    if persist:
        strong = [r["name"] for r in persist if r["state"] == "三窗同向強"]
        pull = [r["name"] for r in persist if r["state"] == "強勢回踩"]
        rebound = [r["name"] for r in persist if r["state"] == "短線反彈"]
        weak = [r["name"] for r in persist if r["state"] in ("強勢鈍化", "三窗同向弱")]
        bits = []
        if strong:
            bits.append(f"三窗同向強 {len(strong)} 個（{'、'.join(strong[:3])}）")
        if pull:
            bits.append(f"強勢回踩 {'、'.join(pull[:2])}")
        if rebound:
            bits.append(f"只靠 5 日反彈 {'、'.join(rebound[:2])}，未確認")
        if weak:
            bits.append(f"已轉弱 {'、'.join(weak[:2])}")
        lines.append({"k": "結構還是短線",
                      "v": "；".join(bits) or "—",
                      "c": "up" if len(strong) >= len(weak) else "down"})

    # 2) 誰在撐：超額第一的板塊，以及是否只靠一兩隻
    if contrib:
        top = contrib[0]
        txt = (f"{top['name']} 20日超額 {top['excess']:+.1f}%，"
               f"廣度 {top['breadth']}/{top['n']}，最大貢獻 {top['top']} {top['top_c']:+.1f}%")
        if top["conc"] >= 60:
            txt += f"——集中度 {top['conc']}%，靠一兩隻撐，持續性要打折"
        elif top["breadth"] == top["n"]:
            txt += "——全員跑贏，屬板塊級行情"
        lines.append({"k": "誰在撐", "v": txt,
                      "c": "down" if top["conc"] >= 60 else "up"})

    # 3) 北水與價格背離
    if sb_sector and sb_sector.get("rows"):
        rows = sb_sector["rows"]
        inflow_weak = [r for r in rows
                       if r.get("sb20") is not None and r["sb20"] >= 0
                       and r.get("rel20") is not None and r["rel20"] < 0]
        inflow_weak.sort(key=lambda r: -r["sb20"])
        strong_out = [r for r in rows
                      if r.get("sb20") is not None and r["sb20"] < 0
                      and r.get("rel20") is not None and r["rel20"] >= 0]
        strong_out.sort(key=lambda r: r["sb20"])
        bits = []
        if inflow_weak:
            r = inflow_weak[0]
            bits.append(f"{r['name']} 吸金 {r['sb20']:+.0f} 億但超額 {r['rel20']:+.1f}%（錢先到價未到）")
        if strong_out:
            r = strong_out[0]
            bits.append(f"{r['name']} 超額 {r['rel20']:+.1f}% 但淨賣 {r['sb20']:+.0f} 億（價先到錢未到）")
        if bits:
            lines.append({"k": "北水背離", "v": "；".join(bits),
                          "c": "down" if strong_out and not inflow_weak else ""})

    # 4) 埋伏名單
    if watch:
        full = [w for w in watch if w.get("score") == 4][:3]
        if full:
            names = "、".join(f"{w.get('Name') or w['Symbol']}（{w['Symbol'].replace('.HK','')}）"
                              for w in full)
            lines.append({"k": "突破前 4/4", "v": f"{len([w for w in watch if w.get('score') == 4])} 檔全中，"
                                                  f"貼 250 日線且量能未爆：{names}", "c": "up"})
        else:
            lines.append({"k": "突破前 4/4", "v": "今次冇全中標的，只有 3/4 命中，等確認", "c": ""})
    return {"lines": lines}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="live_input.json（build_market_data.py 產物）")
    ap.add_argument("--summary-out", default=None, help="純文字摘要輸出路徑（Discord 用）")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--no-candles", action="store_true", help="跳過 K 線抓取（除錯用，報告冇圖表區）")
    ap.add_argument("--momentum", default=None,
                    help="momentum_rank_output.json（momentum_scanner.py 產物），帶入動量排名區")
    ap.add_argument("--sector-map", default=None,
                    help="etf_sector_map.json（build_etf_universe.py 產物），股票表加板塊標籤")
    ap.add_argument("--etf-holdings", default=None,
                    help="etf_holdings.json（build_etf_universe.py 產物），加 ETF 板塊 basket 區")
    ap.add_argument("--weekly", action="store_true", help="週報模式（本週回顧取代今日總結）")
    ap.add_argument("--both", action="store_true", help="合一模式：簡報＋週報 tab 切換")
    ap.add_argument("--no-southbound", action="store_true",
                    help="跳過北水板塊化抓取（斷網／除錯用，該區隱藏）")
    args = ap.parse_args()

    today = dt.date.today()
    use_cache = not args.no_cache
    inp = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report_date = inp.get("report_date") or ""
    southbound_rows = inp.get("southbound_flow") or []
    south_rows_raw = inp.get("southbound_flow_rows") or []
    leaders = inp.get("southbound_stock_leaders") or {}
    streaks_in = inp.get("streaks") or []

    # ── K 線歷史（yfinance → yahoo → eastmoney；全部失敗都只降級，不中止）──
    # ETF 持股代碼（--etf-holdings）一併納入抓取清單，basket 區先有數據
    etf_holdings_raw = None
    if args.etf_holdings and Path(args.etf_holdings).exists():
        try:
            etf_holdings_raw = json.loads(Path(args.etf_holdings).read_text(encoding="utf-8"))
        except (ValueError, OSError) as e:
            log(f"etf-holdings 讀取失敗，跳過 ETF basket 區：{e}", "WARN")
    etf_symbols = sorted({h.get("sym")
                          for info in (etf_holdings_raw or {}).get("etfs", {}).values()
                          for h in (info.get("holdings") or []) if h.get("sym")})
    fetch_symbols = sorted(set(ALL_SYMBOLS) | set(etf_symbols))
    history_map, source_used, missing = {}, {}, []
    stale_days = None
    if args.no_candles:
        log("--no-candles：跳過 K 線抓取")
    else:
        log(f"抓取 {len(fetch_symbols)} 個港股標的日K（快取={use_cache}）")
        _fetch = _hk_fetch_all or fetch_all
        results = _fetch(fetch_symbols, use_cache=use_cache)
        for sym in fetch_symbols:
            rows, src = results.get(sym, ([], "none"))
            source_used[sym] = src
            if len(rows) < 26:
                missing.append(sym)
                continue
            history_map[sym] = rows
        bench_rows = history_map.get(BENCHMARK)
        if bench_rows:
            age = (today - dt.date.fromisoformat(bench_rows[-1]["date"])).days
            # 日曆感知：港股最長自然休市（農曆新年／復活節週＋週末）約 5-6 個日曆日，
            # threshold 設 8 日可覆蓋所有正常假期；超過先標「數據可能過舊」。
            # 只警告＋頁脚標示，绝不 exit code 非零（免假期每日報紅）
            if age > 8:
                stale_days = age
                log(f"基準日 {bench_rows[-1]['date']} 距今 {age} 天，數據可能過舊"
                    "（或非尋常休市）；照常出報，頁脚會標示", "WARN")
            if bench_rows[-1]["date"] > report_date:
                report_date = bench_rows[-1]["date"]
            log(f"K線就緒：{len(history_map)}/{len(fetch_symbols)} 檔，基準日 {bench_rows[-1]['date']}")
        else:
            log("2800.HK K線抓取失敗：報告照常生成，唯圖表/K區缺席", "WARN")
            # 基準股抓唔到時都要有過舊標註：用 live_input 的 report_date 計
            if report_date:
                try:
                    age0 = (today - dt.date.fromisoformat(report_date)).days
                    if age0 > 8:
                        stale_days = age0
                        log(f"live_input 基準日 {report_date} 距今 {age0} 天，頁脚會標示可能過舊", "WARN")
                except ValueError:
                    pass

    # ── 相對強弱數值（掃描器 output 優先，其次重算）──
    bench_day = bench_5 = bench_20 = bench_60 = None
    if BENCHMARK in history_map:
        closes = [r["close"] for r in history_map[BENCHMARK]]
        if len(closes) >= 21:
            bench_day = pct(closes[-1], closes[-2])
            bench_5 = pct(closes[-1], closes[-6])
            bench_20 = pct(closes[-1], closes[-21])
        if len(closes) >= 61:
            bench_60 = pct(closes[-1], closes[-61])
    history_closes = {k: [(r["date"], r["close"]) for r in v] for k, v in history_map.items()}
    core_rows = build_sector_rows(inp.get("core_sectors") or [], CORE_SECTORS, "板塊",
                                  history_closes,
                                  bench_day, bench_5, bench_20, bench_60)
    theme_rows = build_sector_rows(inp.get("theme_sectors") or [], THEME_SECTORS, "主題板塊",
                                   history_closes,
                                   bench_day, bench_5, bench_20, bench_60)
    core_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))
    theme_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))

    regime = regime_from_breadth(core_rows, southbound_rows)
    candles = build_basket_candles(ALL_DEFS, history_map, history_map.get(BENCHMARK)) \
        if not args.no_candles else {}

    # ── 南向持股前五個股 K 線（點擊看圖用）──
    stock_candles = {}
    leader_codes = []
    leader_name = {}
    for key in ("day_top5", "five_day_top5"):
        for row in leaders.get(key) or []:
            code = str(row.get("代碼", "")).strip()
            if code.isdigit():
                sym = code.zfill(5) + ".HK"
                row["sym"] = sym
                leader_name[sym] = row.get("股份", "")
                if sym not in leader_codes:
                    leader_codes.append(sym)
    if leader_codes and not args.no_candles:
        log(f"抓取南向持股前五 {len(leader_codes)} 檔個股 K 線")
        lres = (_hk_fetch_all or fetch_all)(leader_codes, use_cache=use_cache)
        for sym in leader_codes:
            rows = lres.get(sym, ([], "none"))[0]
            if len(rows) < 30:
                continue
            tail = rows[-CANDLE_BARS:]
            sma = sma_series([r["close"] for r in rows])[-CANDLE_BARS:]
            stock_candles[sym] = {
                "name": leader_name.get(sym, ""),
                "dates": [r["date"][5:] for r in tail],
                "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
                "vols": [r["volume"] for r in tail],
                "SMA250": [None if v is None else round(v, 2) for v in sma],
            }

    # ── 動量排名區（momentum_scanner.py 產物，可選）──
    momentum = None
    if args.momentum and Path(args.momentum).exists():
        try:
            momentum = json.loads(Path(args.momentum).read_text(encoding="utf-8"))
            log(f"動量排名：{momentum.get('valid_count', 0)} 檔有效"
                f"（掃描日 {momentum.get('scan_date', '?')}）")
        except (ValueError, OSError) as e:
            log(f"momentum JSON 讀取失敗，跳過動量區：{e}", "WARN")
            momentum = None
    if momentum:
        for sym, cd in (momentum.get("stock_candles") or {}).items():
            stock_candles.setdefault(sym, cd)
        # 板塊映射（etf_sector_map.json）：每檔股票帶多重板塊，篩選時跨板塊都匹配到
        sector_map = {}
        if args.sector_map and Path(args.sector_map).exists():
            try:
                sm_raw = json.loads(Path(args.sector_map).read_text(encoding="utf-8"))
                sector_map = sm_raw.get("stocks") or {}
            except (ValueError, OSError) as e:
                log(f"sector-map 讀取失敗，動量區只用 CSV 單一板塊：{e}", "WARN")
        for key in ("cat_strong", "cat_near_sma", "top_full"):
            for row in momentum.get(key) or []:
                info = sector_map.get(row.get("Symbol"), {})
                row["sectors"] = info.get("sectors") or [row.get("sector", "")]
        momentum = {k: v for k, v in momentum.items() if k != "stock_candles"}

    # ── 週報區（5 日滾動回顧＋排名變化）──
    weekly_rows = weekly_block({k: [(r["date"], r["close"]) for r in v]
                                for k, v in history_map.items()}) if history_map else []
    weekly_text = weekly_summary_text(weekly_rows)
    weekly_mode = args.weekly or args.both

    # ── ETF 板塊 basket（港股通 ETF 持股籃子）──
    etf_rows = []
    if etf_holdings_raw:
        etf_rows = etf_sector_rows(etf_holdings_raw, history_map, bench_day, bench_5, bench_20,
                                   bench_60)
        log(f"ETF 板塊 basket：{len(etf_rows)} 個板塊")
        # basket 折線留做降級：ETF 陰陽燭抓唔到時（例如本地連唔到源）點擊退回 basket 圖
        etf_defs = [{"name": "ETF·" + r["sector"], "symbols": r["symbols"]} for r in etf_rows]
        for key, cd_val in (build_basket_candles(etf_defs, history_map,
                                                 history_map.get(BENCHMARK)) or {}).items():
            cd_val["name"] = key
            candles[key] = cd_val

    # ── 合併主表：ETF 板塊先行＋股票籃子補全缺口 ──
    main_rows = merge_main_rows(etf_rows, core_rows, theme_rows)

    # ── L4 三窗一致性／L1 貢獻分解（純本地運算，零額外網絡成本）──
    persist = persistence_rows(main_rows)
    contrib = contribution_rows(main_rows, history_map, bench_20)
    log(f"三窗一致性 {len(persist)} 個板塊；貢獻分解 {len(contrib)} 個板塊")

    # ── L2 北水板塊化（東財南向持股全表，逐日快取）──
    sb_sector = None
    if args.no_southbound:
        log("--no-southbound：跳過北水板塊區")
    else:
        sb_sector = southbound_sector_block(main_rows, use_cache=use_cache)
        if sb_sector:
            log(f"北水板塊化：{len(sb_sector['rows'])} 個板塊，基準日 {sb_sector['date']}"
                f"（20日對比 {sb_sector['d20']}）")
        else:
            log("北水板塊區無數據，該區隱藏", "WARN")

    watch = watchlist_rows(momentum)

    # ── Watchlist 補圖：動量掃描器 K 線封頂 60 檔，「貼近 250 日線」名單可能冇圖 ──
    if watch and not args.no_candles:
        miss = [w["Symbol"] for w in watch if w["Symbol"] not in stock_candles]
        if miss:
            log(f"補抓 Watchlist {len(miss)} 檔個股 K 線")
            wres = (_hk_fetch_all or fetch_all)(miss, use_cache=use_cache)
            wname = {w["Symbol"]: w.get("Name", "") for w in watch}
            for sym in miss:
                rows = wres.get(sym, ([], "none"))[0]
                if len(rows) < 30:
                    continue
                tail = rows[-CANDLE_BARS:]
                sma = sma_series([r["close"] for r in rows])[-CANDLE_BARS:]
                stock_candles[sym] = {
                    "name": wname.get(sym, ""),
                    "dates": [r["date"][5:] for r in tail],
                    "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
                    "vols": [r["volume"] for r in tail],
                    "SMA250": [None if v is None else round(v, 2) for v in sma],
                }
            log(f"Watchlist 補圖後 K 線覆蓋 {sum(1 for w in watch if w['Symbol'] in stock_candles)}/{len(watch)} 檔")

    # ── ETF 自身陰陽燭（A股 ETF 代碼；東方財富→Yahoo .SS/.SZ）──
    # 兩遍：第一遍東方財富先（fqt=1 前復權），錯開 0.3s 減 rate-limit；
    # 第二遍對漏網嘅代碼換 Yahoo 先再試一次（CI 實測有半數代碼第一遍被源拒）
    etf_candles = {}
    etf_missing = []
    if etf_rows and not args.no_candles and _hk_fetch_etf_rows:
        def _mk_candle(rows, r):
            tail = rows[-CANDLE_BARS:]
            sma = sma_series([x["close"] for x in rows])[-CANDLE_BARS:]
            etf_candles[r["etf_code"]] = {
                "name": r.get("etf_name") or r["etf_code"],
                "dates": [x["date"][5:] for x in tail],
                "ohlc": [[x["open"], x["close"], x["low"], x["high"]] for x in tail],
                "vols": [x["volume"] for x in tail],
                "SMA250": [None if v is None else round(v, 2) for v in sma],
            }

        for pass_no, prefer in ((1, "eastmoney"), (2, "yahoo")):
            for r in etf_rows:
                code = r["etf_code"]
                if code in etf_candles:
                    continue
                time.sleep(0.3 if pass_no == 1 else 0.8)
                rows, src = _hk_fetch_etf_rows(code, use_cache=use_cache, prefer=prefer)
                if len(rows) < 30:
                    continue
                _mk_candle(rows, r)
        etf_missing = [r["etf_code"] for r in etf_rows if r["etf_code"] not in etf_candles]
        log(f"ETF 陰陽燭：{len(etf_candles)}/{len(etf_rows)} 檔"
            + (f"（缺：{etf_missing}，該啲板塊退回 basket 折線）" if etf_missing else ""))

    # ── 2800 對比線（正規化基准，供勾選疊加）──
    bench = [{"date": r["date"], "close": round(r["close"], 2)}
             for r in history_map.get(BENCHMARK, [])][-CANDLE_BARS:]

    # ── 北水 sanity check ──
    south_note = southbound_sanity_note(south_rows_raw)
    if south_note:
        log(f"北水數據提示：{south_note}", "WARN")

    streaks = sorted(
        ({"name": s.get("板塊", ""), "days": int(s.get("連續上漲天數", 0) or 0)}
         for s in streaks_in if int(s.get("連續上漲天數", 0) or 0) > 0),
        key=lambda x: -x["days"])[:8]

    stats = [
        {"k": "核心升跌", "v": f"{sum(1 for r in core_rows if (r['day_rel'] or 0) > 0)}升 / "
                               f"{sum(1 for r in core_rows if (r['day_rel'] or 0) < 0)}跌", "c": ""},
    ]
    for row in southbound_rows:
        if row.get("區間") in ("當日", "3日累計", "20日累計"):
            stats.append({"k": f"北水 {row['區間']}", "v": row.get("金額", "N/A"),
                          "c": "up" if row.get("方向") == "淨流入" else ("down" if row.get("方向") == "淨流出" else "")})
    if streaks:
        stats.append({"k": "最長連跑贏", "v": f"{streaks[0]['name']} {streaks[0]['days']}日", "c": "up"})

    sources_used_counts = {src: sum(1 for v in source_used.values() if v == src)
                           for src in sorted(set(source_used.values()))} if source_used else {}
    manifest = {
        "generated_at": dt.datetime.now(HKT).isoformat(timespec="seconds"),
        "report_date": report_date,
        "git_sha": os.environ.get("GITHUB_SHA") or "local",
        "basis": "前復權（yfinance 主源 / 東方財富 fqt=1 備源）",
        "inputs": {"live_input": {"path": str(args.input),
                                   "sha256_16": hashlib.sha256(Path(args.input).read_bytes()).hexdigest()[:16]},
                   "momentum": ({"path": str(args.momentum),
                                 "sha256_16": hashlib.sha256(Path(args.momentum).read_bytes()).hexdigest()[:16]}
                                if args.momentum and Path(args.momentum).exists() else None)},
        "sources_used": sources_used_counts,
        "data_source": inp.get("data_source", ""),
    }

    data = {
        "report_date": report_date,
        "generated_at": dt.datetime.now(HKT).strftime("%Y-%m-%d %H:%M"),
        "data_source": inp.get("data_source", ""),
        "summary": {
            "regime": regime,
            "headline": inp.get("headline", ""),
            "interpretation": inp.get("interpretation", ""),
            "stats": stats,
        },
        "core_rows": core_rows,
        "theme_rows": theme_rows,
        "southbound": {"rows": southbound_rows,
                       "daily": [{"date": r.get("日期", ""), "amt": r.get("淨買額")}
                                 for r in south_rows_raw][-20:]},
        "stock_leaders": leaders,
        "streaks": streaks,
        "candles": candles,
        "stock_candles": stock_candles,
        "momentum": momentum,
        "main_rows": main_rows,
        "persistence": persist,
        "contrib": contrib,
        "sb_sector": sb_sector,
        "watchlist": watch,
        "deep": deep_summary(persist, contrib, sb_sector, watch),        "etf_candles": etf_candles,
        "bench": bench,
        "weekly": weekly_rows,
        "weekly_text": weekly_text,
        "weekly_mode": weekly_mode,
        "both_mode": args.both,
        "manifest": manifest,
        "data_quality": {"usable": len(history_map), "expected": len(fetch_symbols),
                         "missing": missing, "sources": sources_used_counts,
                         "stale_days": stale_days, "southbound_note": south_note},
    }

    # ── 純文字摘要（Discord／CI）──
    if args.summary_out:
        lines = [f"港股板塊輪動簡報（基準日 {report_date}）", ""]
        lines.append(f"【市場狀態】{regime['label']}：{regime['description']}")
        if inp.get("headline"):
            lines += ["", inp["headline"]]
        if inp.get("interpretation"):
            lines += ["", inp["interpretation"]]
        # 北水趨勢＋動量 Top3（摘要升級）
        cont = next((r for r in southbound_rows if r.get("區間") == "連續淨流入"), None)
        cum20 = next((r for r in southbound_rows if r.get("區間") == "20日累計"), None)
        if cont or cum20:
            trend = []
            if cont:
                trend.append(f"連續淨流入 {cont.get('金額')}")
            if cum20:
                trend.append(f"20日累計 {cum20.get('金額')}（{cum20.get('方向')}）")
            lines += ["", "【北水趨勢】" + " · ".join(trend)]
        if momentum:
            top3 = (momentum.get("top_full") or [])[:3]
            if top3:
                lines += ["", "【動量 Top 3】" + "、".join(
                    f"{r.get('Symbol')} {r.get('Name', '')}（Rank {r.get('Rank')}）" for r in top3)]
        if weekly_mode and weekly_text:
            lines += ["", "【本週回顧】" + weekly_text]
        out_sum = Path(args.summary_out)
        out_sum.parent.mkdir(parents=True, exist_ok=True)
        out_sum.write_text("\n".join(lines), encoding="utf-8")
        log(f"WROTE {out_sum}")
        manifest_path = out_sum.parent / "rotation-manifest.json"
        # 南向持股 top5 快照（Pages 倉 archive 用）
        snap = {"date": leaders.get("latest_date", "") or report_date,
                "day_top5": [{"code": r.get("代碼"), "name": r.get("股份")}
                             for r in (leaders.get("day_top5") or [])],
                "five_day_top5": [{"code": r.get("代碼"), "name": r.get("股份")}
                                  for r in (leaders.get("five_day_top5") or [])]}
        try:
            (out_sum.parent / "southbound_top5_snapshot.json").write_text(
                json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log(f"南向快照寫入失敗：{e}", "WARN")
    else:
        manifest_path = OUT_DIR / "rotation-manifest.json"
    try:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        log(f"WROTE {manifest_path}")
    except OSError as e:
        log(f"manifest 寫入失敗：{e}", "WARN")

    # ── 渲染 HTML ──
    template = (HERE / "template.html").read_text(encoding="utf-8")
    data = hantify(data)   # 個股名簡體 → 繁體（頁面統一繁體）
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # 防注入：json.dumps 唔 escape「</」，外來字串（股份名等）若含 </script> 會提前閉合標籤
    payload = payload.replace("</", "<\\/")
    html = template.replace("/*__DATA__*/null", payload)
    if html == template:
        log("模板佔位符未命中", "ERROR")
        return 4
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"港股板塊輪動簡報-{report_date}.html"
    out_path.write_text(html, encoding="utf-8")
    log(f"WROTE {out_path}（{out_path.stat().st_size / 1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())