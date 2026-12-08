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

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
RANGE_DAYS = 730            # 抓約 2 年日K（HTML 內預設顯示最近 250 根 ≈ 1 年）
CANDLE_BARS = 250
RETRYABLE_HTTP = (429, 500, 502, 503, 504)
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, OSError)

BENCHMARK = "2800.HK"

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
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(symbol)}?{params}"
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
    df = yf.download(symbol, start=start.isoformat(), end=end.isoformat(),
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


def sma_series(closes, window=200):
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


def build_sector_rows(input_rows, defs, kind_key, history_map, bench_day, bench_5, bench_20):
    """優先用 live_input.json 的數值欄位（掃描器口徑）；冇就用地圖歷史重算；再冇就parse字串。"""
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
        if day_rel is None and src.get("當日"):
            day_rel = parse_pct_str(src["當日"])
        rows.append({
            "name": item["name"],
            "display": src.get("代碼", item["symbols"][0].replace(".HK", "")),
            "symbols": item["symbols"],
            "day_rel": None if day_rel is None else round(day_rel * 100, 2),
            "rel5": None if rel5 is None else round(rel5 * 100, 2),
            "rel20": None if rel20 is None else round(rel20 * 100, 2),
            "day_rel_s": fmt_pct(day_rel),
            "rel5_s": fmt_pct(rel5),
            "rel20_s": fmt_pct(rel20),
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
    history_map, source_used, missing = {}, {}, []
    stale_days = None
    if args.no_candles:
        log("--no-candles：跳過 K 線抓取")
    else:
        log(f"抓取 {len(ALL_SYMBOLS)} 個港股標的日K（快取={use_cache}）")
        results = fetch_all(ALL_SYMBOLS, use_cache=use_cache)
        for sym in ALL_SYMBOLS:
            rows, src = results.get(sym, ([], "none"))
            source_used[sym] = src
            if len(rows) < 26:
                missing.append(sym)
                continue
            history_map[sym] = rows
        bench_rows = history_map.get(BENCHMARK)
        if bench_rows:
            age = (today - dt.date.fromisoformat(bench_rows[-1]["date"])).days
            # 港股長假期（農曆新年／国庆金色週等）最後交易日距今可以好幾日：
            # 只警告＋頁脚標示「數據可能過舊」，绝不 exit code 非零（免假期每日報紅）
            if age > 5:
                stale_days = age
                log(f"基準日 {bench_rows[-1]['date']} 距今 {age} 天，數據可能過舊"
                    "（可能係長假期；照常出報，頁脚會標示）", "WARN")
            if bench_rows[-1]["date"] > report_date:
                report_date = bench_rows[-1]["date"]
            log(f"K線就緒：{len(history_map)}/{len(ALL_SYMBOLS)} 檔，基準日 {bench_rows[-1]['date']}")
        else:
            log("2800.HK K線抓取失敗：報告照常生成，唯圖表/K區缺席", "WARN")

    # ── 相對強弱數值（掃描器 output 優先，其次重算）──
    bench_day = bench_5 = bench_20 = None
    if BENCHMARK in history_map:
        closes = [r["close"] for r in history_map[BENCHMARK]]
        if len(closes) >= 21:
            bench_day = pct(closes[-1], closes[-2])
            bench_5 = pct(closes[-1], closes[-6])
            bench_20 = pct(closes[-1], closes[-21])
    core_rows = build_sector_rows(inp.get("core_sectors") or [], CORE_SECTORS, "板塊",
                                  {k: [(r["date"], r["close"]) for r in v] for k, v in history_map.items()},
                                  bench_day, bench_5, bench_20)
    theme_rows = build_sector_rows(inp.get("theme_sectors") or [], THEME_SECTORS, "主題板塊",
                                   {k: [(r["date"], r["close"]) for r in v] for k, v in history_map.items()},
                                   bench_day, bench_5, bench_20)
    core_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))
    theme_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))

    regime = regime_from_breadth(core_rows, southbound_rows)
    candles = build_basket_candles(ALL_DEFS, history_map, history_map.get(BENCHMARK)) \
        if not args.no_candles else {}

    # ── 南向持股前五個股 K 線（點擊看圖用）──
    stock_candles = {}
    leader_codes = []
    for key in ("day_top5", "five_day_top5"):
        for row in leaders.get(key) or []:
            code = str(row.get("代碼", "")).strip()
            if code.isdigit():
                sym = code.zfill(5) + ".HK"
                row["sym"] = sym
                if sym not in leader_codes:
                    leader_codes.append(sym)
    if leader_codes and not args.no_candles:
        log(f"抓取南向持股前五 {len(leader_codes)} 檔個股 K 線")
        lres = fetch_all(leader_codes, use_cache=use_cache)
        for sym in leader_codes:
            rows = lres.get(sym, ([], "none"))[0]
            if len(rows) < 30:
                continue
            tail = rows[-CANDLE_BARS:]
            sma = sma_series([r["close"] for r in rows])[-CANDLE_BARS:]
            stock_candles[sym] = {
                "name": "",
                "dates": [r["date"][5:] for r in tail],
                "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
                "vols": [r["volume"] for r in tail],
                "sma200": [None if v is None else round(v, 2) for v in sma],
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
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "report_date": report_date,
        "git_sha": os.environ.get("GITHUB_SHA") or "local",
        "basis": "前復權（yfinance 主源 / 東方財富 fqt=1 備源）",
        "inputs": {"live_input": {"path": str(args.input),
                                   "sha256_16": hashlib.sha256(Path(args.input).read_bytes()).hexdigest()[:16]},
                   "momentum": ({"path": str(args.momentum),
                                 "sha256_16": hashlib.sha256(Path(args.momentum).read_bytes()).hexdigest()[:16]}
                                if momentum else None)},
        "sources_used": sources_used_counts,
        "data_source": inp.get("data_source", ""),
    }

    data = {
        "report_date": report_date,
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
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
        "manifest": manifest,
        "data_quality": {"usable": len(history_map), "expected": len(ALL_SYMBOLS),
                         "missing": missing, "sources": sources_used_counts,
                         "stale_days": stale_days},
    }

    # ── 純文字摘要（Discord／CI）──
    if args.summary_out:
        lines = [f"港股板塊輪動簡報（基準日 {report_date}）", ""]
        lines.append(f"【市場狀態】{regime['label']}：{regime['description']}")
        if inp.get("headline"):
            lines += ["", inp["headline"]]
        if inp.get("interpretation"):
            lines += ["", inp["interpretation"]]
        out_sum = Path(args.summary_out)
        out_sum.parent.mkdir(parents=True, exist_ok=True)
        out_sum.write_text("\n".join(lines), encoding="utf-8")
        log(f"WROTE {out_sum}")
        manifest_path = out_sum.parent / "rotation-manifest.json"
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