#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
美股板塊輪動簡報 HTML 生成器（單文件產出）

合併兩個掃描任務的數據：
  1) 板塊輪動（核心板塊 ETF + 主題板塊 + 大類資產，相對 SPY 口徑）
  2) 動量股票排名（可選：--momentum 帶入 momentum_rank_output.json）

用法：
  python build_report.py                          # 每日模式（週六自動切週報）
  python build_report.py --weekly                 # 強制週報模式（過去5個交易日回顧）
  python build_report.py --both                   # 合一模式：單檔包含簡報＋週報（HTML 內 tab 切換）
  python build_report.py --momentum path\to\momentum_rank_output.json

產出：output/美股板塊輪動簡報-YYYY-MM-DD.html（白底水墨風，陰陽燭：陽=橘黃、陰=黑）
數據源：Yahoo → Nasdaq → Stooq 三線降級（沿用上遊 providers 的實測經驗）
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import random
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
CACHE_DIR = HERE / "_cache"
OUT_DIR = HERE / "output"

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
YAHOO_RANGE_DAYS = 365
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, OSError,
                  json.JSONDecodeError, ValueError)
RETRYABLE_HTTP = (429, 500, 502, 503, 504)

# ──────────────────────────────────────────────
# 板塊配置（與 us-sector-rotation 的 sectors.yaml / assets.yaml 對齊）
# ──────────────────────────────────────────────
CORE_SECTORS = [
    {"name": "醫療", "symbol": "XLV"},
    {"name": "公用事業", "symbol": "XLU"},
    {"name": "必需消費", "symbol": "XLP"},
    {"name": "原材料", "symbol": "XLB"},
    {"name": "金融", "symbol": "XLF"},
    {"name": "房地產", "symbol": "XLRE"},
    {"name": "能源", "symbol": "XLE"},
    {"name": "工業", "symbol": "XLI"},
    {"name": "通訊服務", "symbol": "XLC"},
    {"name": "非必需消費", "symbol": "XLY"},
    {"name": "科技", "symbol": "XLK"},
]
THEME_SECTORS = [
    {"name": "人工智能", "symbol": "BOTZ"},
    {"name": "半導體", "symbol": "SOXX"},
    {"name": "半導體設備", "symbol": "SMH"},
    {"name": "軟件", "symbol": "IGV"},
    {"name": "雲計算", "symbol": "SKYY"},
    {"name": "網絡安全", "symbol": "CIBR"},
    {"name": "量子計算", "symbol": "QTUM"},
    {"name": "機器人自動化", "symbol": "ROBO"},
    {"name": "工業自動化", "symbol": "ARKQ"},
    {"name": "生物科技", "symbol": "XBI"},
    {"name": "基因組學", "symbol": "ARKG"},
    {"name": "金融科技", "symbol": "FINX"},
    {"name": "中概互聯網", "symbol": "KWEB"},
    {"name": "清潔能源", "symbol": "ICLN"},
    {"name": "太陽能", "symbol": "TAN"},
    {"name": "鋰電池", "symbol": "LIT"},
    {"name": "核電", "symbol": "NLR"},
    {"name": "關鍵礦產", "symbol": "REMX"},
    {"name": "數據中心", "symbol": "SRVR"},
    {"name": "光通信", "symbol": "LITE"},
    {"name": "存儲概念", "symbol": "MU"},
    {"name": "太空概念", "symbol": "ARKX"},
    {"name": "宇航國防", "symbol": "ITA"},
    {"name": "元宇宙/VR", "symbol": "METV"},
    {"name": "水資源", "symbol": "PHO"},
]
MACRO_ASSETS = [
    {"group": "美股大盤", "symbols": ["SPY"], "display": "SPY"},
    {"group": "大型科技", "symbols": ["QQQ"], "display": "QQQ"},
    {"group": "小盤", "symbols": ["IWM"], "display": "IWM"},
    {"group": "長債", "symbols": ["TLT"], "display": "TLT"},
    {"group": "高收益債", "symbols": ["HYG"], "display": "HYG"},
    {"group": "中程美債", "symbols": ["IEF"], "display": "IEF"},
    {"group": "黃金", "symbols": ["GLD"], "display": "GLD"},
    {"group": "商品", "symbols": ["DBC"], "display": "DBC"},
    {"group": "比特幣", "symbols": ["IBIT"], "display": "IBIT"},
    {"group": "中國相關", "symbols": ["FXI", "KWEB", "ASHR"], "display": "KWEB等", "weights": [0.4, 0.4, 0.2]},
    {"group": "波動率", "symbols": ["VIXY"], "display": "VIXY"},
]

ASSET_CLASS = {}
for _s in ([i["symbol"] for i in CORE_SECTORS + THEME_SECTORS]
           + [x for m in MACRO_ASSETS for x in m["symbols"]]):
    ASSET_CLASS[_s] = "etf"
ASSET_CLASS["LITE"] = "stocks"
ASSET_CLASS["MU"] = "stocks"

ALL_SYMBOLS = sorted(ASSET_CLASS)

# ── 閾值（與 thresholds.yaml 一致）──
ST = {
    "turn_strong": {"day_rel_min": 0.01, "rel5_min": 0.02},
    "rotate_in": {"day_rel_min": 0.003, "rel5_min": 0.0},
    "fade": {"day_rel_max": -0.0001, "rel5_min": 0.02},
    "turn_weak": {"rel5_max": -0.02, "day_rel_max": -0.003},
}
MT = {"strong_min": 0.05, "improve_min": 0.015, "neutral_min": -0.015,
      "neutral_max": 0.015, "weak_max": -0.05}
ACTION_RULES = {
    "轉強": {"強勢": "可留意", "改善": "可留意", "中性": "可留意", "偏弱": "觀察", "弱勢": "觀察"},
    "輪入": {"強勢": "可留意", "改善": "可留意", "中性": "觀察", "偏弱": "觀察", "弱勢": "觀察"},
    "鈍化": {"強勢": "等回調", "改善": "觀察", "中性": "觀察", "偏弱": "遠觀", "弱勢": "遠觀"},
    "整理": {"強勢": "不追高", "改善": "觀察", "中性": "觀察", "偏弱": "遠觀", "弱勢": "遠觀"},
    "轉弱": {"強勢": "暫回避", "改善": "暫觀察", "中性": "暫觀察", "偏弱": "暫回避", "弱勢": "遠觀"},
}
STREAK_MIN = 3
CANDLE_BARS = 120          # 嵌進 HTML 的 ETF K 線根數
STOCK_BARS = 60            # 股票 K 線根數（控制 HTML 體積）
STOCK_CANDLE_MAX = 110     # 股票 K 線抓取上限（按 cat1-3 → 完整排名 → cat4 優先）
CRITICAL = ["SPY", "QQQ", "IWM", "TLT", "HYG"]


def log(msg, level="INFO"):
    prefix = {"INFO": "[INFO]", "WARN": "[WARN]", "ERROR": "[ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


# ──────────────────────────────────────────────
# 抓取（Yahoo → Nasdaq → Stooq，快取 + 併發 + 熔斷）
# ──────────────────────────────────────────────
class SourceMiss(Exception):
    pass


class TransientMiss(SourceMiss):
    pass


def _http_get(url, headers, timeout=8, max_retries=2, backoff=1.0, label=""):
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
    end = int(time.time())
    start = end - YAHOO_RANGE_DAYS * 86400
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
    for i, epoch in enumerate(ts):
        close = (q.get("close") or [None] * len(ts))[i]
        if close is None:
            continue
        rows.append({
            "date": dt.datetime.fromtimestamp(epoch, dt.timezone.utc).date().isoformat(),
            "open": round(q.get("open", [None] * len(ts))[i] or close, 4),
            "high": round(q.get("high", [None] * len(ts))[i] or close, 4),
            "low": round(q.get("low", [None] * len(ts))[i] or close, 4),
            "close": round(float(close), 4),
            "volume": int(q.get("volume", [None] * len(ts))[i] or 0),
        })
    if not rows:
        raise SourceMiss(f"yahoo:{symbol} 解析後 0 根")
    return rows


def fetch_nasdaq(symbol):
    fromdate = (dt.date.today() - dt.timedelta(days=400)).isoformat()
    params = urllib.parse.urlencode({"assetclass": ASSET_CLASS.get(symbol, "etf"),
                                     "fromdate": fromdate, "limit": "300"})
    url = f"https://api.nasdaq.com/api/quote/{symbol}/historical?{params}"
    raw = _http_get(url, {"User-Agent": BROWSER_UA, "Accept": "application/json",
                          "Origin": "https://www.nasdaq.com", "Referer": "https://www.nasdaq.com/"},
                    label=f"nasdaq:{symbol}")
    payload = json.loads(raw.decode("utf-8"))
    data = (payload or {}).get("data")
    rows_raw = ((data or {}).get("tradesTable") or {}).get("rows") or []
    if not rows_raw:
        raise SourceMiss(f"nasdaq:{symbol} rows=0")
    rows = []
    for row in reversed(rows_raw):
        try:
            rows.append({
                "date": dt.datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat(),
                "open": float(str(row["open"]).replace(",", "").replace("$", "")),
                "high": float(str(row["high"]).replace(",", "").replace("$", "")),
                "low": float(str(row["low"]).replace(",", "").replace("$", "")),
                "close": float(str(row["close"]).replace(",", "").replace("$", "")),
                "volume": int(str(row["volume"]).replace(",", "").replace("$", "") or 0),
            })
        except (ValueError, TypeError, KeyError):
            continue
    return rows


def fetch_stooq(symbol):
    url = f"https://stooq.com/q/d/l/?s={urllib.parse.quote(symbol.lower() + '.us')}&i=d"
    raw = _http_get(url, {"User-Agent": BROWSER_UA, "Accept": "text/csv,*/*"},
                    label=f"stooq:{symbol}")
    import csv, io
    text = raw.decode("utf-8", errors="replace").strip()
    if not text or text.lstrip().startswith(("<", "No such symbol", "Exceeded")):
        raise SourceMiss(f"stooq:{symbol} 非 CSV")
    rows = []
    for rec in csv.DictReader(io.StringIO(text)):
        try:
            rows.append({
                "date": str(rec["Date"])[:10],
                "open": float(str(rec["Open"]).replace(",", "")),
                "high": float(str(rec["High"]).replace(",", "")),
                "low": float(str(rec["Low"]).replace(",", "")),
                "close": float(str(rec["Close"]).replace(",", "")),
                "volume": int(str(rec.get("Volume", "0")).replace(",", "") or 0),
            })
        except (ValueError, KeyError):
            continue
    if not rows:
        raise SourceMiss(f"stooq:{symbol} 無有效列")
    return rows


SOURCES = {"yahoo": fetch_yahoo, "nasdaq": fetch_nasdaq, "stooq": fetch_stooq}
SOURCE_ORDER = ["yahoo", "nasdaq", "stooq"]
_health_lock = threading.Lock()
_health = {}


def _health_open(name, limit=5):
    with _health_lock:
        return _health.get(name, 0) >= limit


def _health_record(name, ok):
    with _health_lock:
        _health[name] = 0 if ok else _health.get(name, 0) + 1


def fetch_one(symbol, use_cache=True, cache_ttl_days=1):
    """回傳 (rows, source)。rows 依日期升序。"""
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
    with ThreadPoolExecutor(max_workers=3) as pool:
        futs = {pool.submit(fetch_one, s, use_cache): s for s in symbols}
        for fut in as_completed(futs):
            s = futs[fut]
            try:
                out[s] = fut.result()
            except Exception as e:  # noqa: BLE001
                log(f"{s} 抓取例外 {e}", "ERROR")
                out[s] = ([], "none")
    # 第二輪補抓
    failed = [s for s, (rows, _) in out.items() if not rows]
    for s in sorted(failed):
        time.sleep(0.4)
        rows, src = fetch_one(s, use_cache=False)
        if rows:
            out[s] = (rows, src)
            log(f"{s} 第二輪補抓成功（{src}）")
    return out


# ──────────────────────────────────────────────
# 指標計算
# ──────────────────────────────────────────────
def pct(new, old):
    return new / old - 1.0


def fmt_pct(v):
    return f"{v * 100:+.1f}%"


def short_status(day_rel, rel5):
    if day_rel >= ST["turn_strong"]["day_rel_min"] and rel5 >= ST["turn_strong"]["rel5_min"]:
        return "轉強"
    if day_rel >= ST["rotate_in"]["day_rel_min"] and rel5 >= ST["rotate_in"]["rel5_min"]:
        return "輪入"
    if day_rel <= ST["fade"]["day_rel_max"] and rel5 >= ST["fade"]["rel5_min"]:
        return "鈍化"
    if rel5 <= ST["turn_weak"]["rel5_max"] and day_rel <= ST["turn_weak"]["day_rel_max"]:
        return "轉弱"
    return "整理"


def mid_status(rel20):
    if rel20 >= MT["strong_min"]:
        return "強勢"
    if rel20 >= MT["improve_min"]:
        return "改善"
    if rel20 > MT["neutral_min"]:
        return "中性"
    if rel20 > MT["weak_max"]:
        return "偏弱"
    return "弱勢"


def action_status(short, mid):
    return ACTION_RULES.get(short, {}).get(mid, "觀察")


def metrics(closes, spy_day, spy_5, spy_20):
    raw_day = pct(closes[-1], closes[-2])
    return {"raw_day": raw_day, "day_rel": raw_day - spy_day,
            "rel5": pct(closes[-1], closes[-6]) - spy_5,
            "rel20": pct(closes[-1], closes[-21]) - spy_20}


def streak_vs_spy(sym_hist, spy_hist):
    sym = {d: c for d, c in sym_hist}
    spy = {d: c for d, c in spy_hist}
    common = sorted(set(sym) & set(spy), reverse=True)
    if len(common) < 2:
        return 0
    streak = 0
    for i in range(len(common) - 1):
        d0, d1 = common[i], common[i + 1]
        if pct(sym[d0], sym[d1]) > pct(spy[d0], spy[d1]):
            streak += 1
        else:
            break
    return streak


def build_row(kind, label_key, label, symbol, closes, spy_day, spy_5, spy_20):
    m = metrics(closes, spy_day, spy_5, spy_20)
    short = short_status(m["day_rel"], m["rel5"])
    mid = mid_status(m["rel20"])
    return {
        "kind": kind, label_key: label, "symbol": symbol,
        "day_rel": round(m["day_rel"] * 100, 2),
        "raw_day": round(m["raw_day"] * 100, 2),
        "rel5": round(m["rel5"] * 100, 2),
        "rel20": round(m["rel20"] * 100, 2),
        "day_rel_s": fmt_pct(m["day_rel"]), "raw_day_s": fmt_pct(m["raw_day"]),
        "rel5_s": fmt_pct(m["rel5"]), "rel20_s": fmt_pct(m["rel20"]),
        "short": short, "mid": mid, "action": action_status(short, mid),
    }


def weekly_block(history_map, spy_hist, report_date):
    """過去 5 個交易日：每檔 5 日絕對漲跌、5 日相對 SPY、20 日相對 Strength 排名變化。"""
    spy_closes = [c for _, c in spy_hist]
    spy_dates = [d for d, _ in spy_hist]
    # 5 日前的Spy相對基準
    spy5_now = pct(spy_closes[-1], spy_closes[-6])
    out = []
    for sym, hist in history_map.items():
        closes = [c for _, c in hist]
        dates = [d for d, _ in hist]
        if len(closes) < 27:
            continue
        ret5_abs = pct(closes[-1], closes[-6])
        ret5_rel = ret5_abs - spy5_now
        # 5 個交易日前的 20 日相對strength（排名用）
        rel20_then = pct(closes[-6], closes[-26]) - pct(spy_closes[-6], spy_closes[-26])
        rel20_now = pct(closes[-1], closes[-21]) - pct(spy_closes[-1], spy_closes[-21])
        week_start = dates[-6] if len(dates) >= 6 else dates[0]
        out.append({"symbol": sym, "ret5_abs": round(ret5_abs * 100, 2),
                    "ret5_rel": round(ret5_rel * 100, 2),
                    "rel20_now": round(rel20_now * 100, 2),
                    "rel20_then": round(rel20_then * 100, 2),
                    "week_start": week_start, "week_end": dates[-1]})
    # 排名（rel20）_now vs then
    now_rank = {r["symbol"]: i + 1 for i, r in enumerate(
        sorted(out, key=lambda x: x["rel20_now"], reverse=True))}
    then_rank = {r["symbol"]: i + 1 for i, r in enumerate(
        sorted(out, key=lambda x: x["rel20_then"], reverse=True))}
    for r in out:
        r["rank_now"] = now_rank[r["symbol"]]
        r["rank_then"] = then_rank[r["symbol"]]
        r["rank_delta"] = r["rank_then"] - r["rank_now"]  # 正=上升
    return out


# ──────────────────────────────────────────────
# 動量股票排名（合併 momentum_rank_output.json）
# ──────────────────────────────────────────────
def classify_stock(r):
    r20, r60, r120, rank = r["20R"], r["60R"], r["120R"], r["Rank"]
    if 75 <= r20 <= 89 and 75 <= r60 <= 89 and r120 < 80:
        return 1
    if r20 >= 90 and r60 >= 90 and r120 < 80:
        return 2
    if rank >= 90:
        return 3
    return 0


def load_momentum(path):
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        log(f"動量文件不存在：{p}", "WARN")
        return None
    blob = json.loads(p.read_text(encoding="utf-8"))
    full = blob.get("full_rankings") or []
    cats = {1: [], 2: [], 3: [], 4: []}
    for r in full:
        c = classify_stock(r)
        if c:
            cats[c].append(r)
    cats[3].sort(key=lambda x: -x["Rank"])
    cats[1].sort(key=lambda x: -x["Rank"])
    cats[2].sort(key=lambda x: -x["Rank"])
    cat4 = [r for r in full if r.get("Price", 0) > r.get("SMA200", 0)
            and r.get("SMA200Slope", 0) > 0]
    cat4.sort(key=lambda x: (x.get("DistToSMA200", 9e9), x.get("VWAPDev", 9e9)))
    top_full = sorted(full, key=lambda x: -x["Rank"])[:80]
    slim = lambda rows: [{k: r.get(k) for k in
                          ("Symbol", "Price", "1D%", "20R", "60R", "120R", "Rank",
                           "REL20", "REL60", "REL120", "DistToSMA200")} for r in rows]
    return {
        "scan_date": (blob.get("scan_info") or {}).get("scan_date", ""),
        "universe_total": (blob.get("scan_info") or {}).get("universe_total"),
        "valid_count": (blob.get("scan_info") or {}).get("valid_count"),
        "cat1": slim(cats[1]), "cat2": slim(cats[2]),
        "cat3": slim(cats[3]), "cat4": slim(cat4[:60]),
        "top_full": slim(top_full),
    }


def momentum_candle_symbols(momentum):
    """按優先次序揀股票 K 線標的：cat1 → cat2 → cat3 → 完整排名 → cat4，去重 capped。"""
    syms, seen = [], set()
    for key in ("cat1", "cat2", "cat3", "top_full", "cat4"):
        for r in momentum.get(key) or []:
            s = r.get("Symbol")
            if s and s not in seen:
                seen.add(s)
                syms.append(s)
    return syms[:STOCK_CANDLE_MAX]


def build_stock_candles(momentum, results, baseline_date):
    """為動量股抓 K 線（Yahoo → Nasdaq → Stooq，沿用 ETF 快取鏈）。"""
    out = {}
    if not momentum:
        return out
    syms = momentum_candle_symbols(momentum)
    # 已在 ETF candles 入面（LITE/MU 等）唔重複抓
    have_etf_candles = {i["symbol"] for i in CORE_SECTORS + THEME_SECTORS}
    need = [s for s in syms if s not in have_etf_candles]
    for s in need:
        ASSET_CLASS.setdefault(s, "stocks")  # Nasdaq 降級要用 assetclass=stocks
    if need:
        log(f"抓取 {len(need)} 檔動量股 K 線（{STOCK_BARS} 根）")
        fetched = fetch_all(need, use_cache=True)
        for s in need:
            rows = fetched.get(s, ([], "none"))[0]
            rows = [r for r in rows if r["date"] <= baseline_date][-STOCK_BARS:]
            if len(rows) >= 25:
                out[s] = {
                    "dates": [r["date"][5:] for r in rows],
                    "ohlc": [[round(r["open"], 2), round(r["close"], 2),
                              round(r["low"], 2), round(r["high"], 2)] for r in rows],
                    "vols": [r["volume"] for r in rows],
                }
    return out


# ──────────────────────────────────────────────
# 總結文字（規則式，與上游 narrative 口徑一致的精簡版）
# ──────────────────────────────────────────────
def build_summary(core_rows, theme_rows, macro_by_group, streaks, report_date):
    up = [r for r in core_rows if r["raw_day"] > 0]
    down = [r for r in core_rows if r["raw_day"] < 0]
    n = len(core_rows)
    if len(up) / max(n, 1) >= 0.72:
        breadth = "普漲"
    elif len(down) / max(n, 1) >= 0.55:
        breadth = "普跌"
    else:
        breadth = "分歧"
    core_sorted = sorted(core_rows, key=lambda r: -r["rel20"])
    top, bottom = core_sorted[0], core_sorted[-1]
    theme_strong = sorted([r for r in theme_rows if r["short"] in ("轉強", "輪入")],
                          key=lambda r: -r["rel5"])
    headline = (f"【{breadth}】核心板塊 {len(up)}升/{len(down)}跌。"
                f"中期最強：{top[label_key_of(top)]}（20日相對 {top['rel20_s']}），"
                f"最弱：{bottom[label_key_of(bottom)]}（{bottom['rel20_s']}）。")
    if theme_strong:
        names = "、".join(r["主題"] for r in theme_strong[:4])
        headline += f" 短線資金流入：{names}。"
    # 大環境
    def g(name):
        return macro_by_group.get(name)
    stance_bits = []
    qqq, iwm, tlt, hyg = g("大型科技"), g("小盤"), g("長債"), g("高收益債")
    if qqq:
        stance_bits.append(f"QQQ{qqq['short']}")
    if iwm:
        stance_bits.append(f"IWM{iwm['short']}")
    risk_bits = []
    if tlt and tlt["short"] in ("轉強", "輪入"):
        risk_bits.append("長債轉強")
    if hyg and hyg["raw_day"] <= -1:
        risk_bits.append("高收益債走弱")
    macro_line = "，".join(stance_bits) + "。"
    if risk_bits:
        macro_line += "注意：" + "、".join(risk_bits) + "。"
    # 背離提示
    divergences = []
    for r in core_rows + theme_rows:
        key = "板塊" if r["kind"] == "core" else "主題"
        if r["mid"] == "弱勢" and r["short"] == "轉強":
            divergences.append(f"{r[key]}：中線偏弱但短線突然發力，留意是否左側探底信號")
    # 連勝
    streak_line = ""
    if streaks:
        s = streaks[0]
        streak_line = f"{s['name']}已連續 {s['days']} 個交易日跑贏 SPY。"
    return {"breadth": breadth, "headline": headline, "macro_line": macro_line,
            "divergences": divergences, "streak_line": streak_line,
            "up_count": len(up), "down_count": len(down), "total": n}


def label_key_of(row):
    return "板塊" if row["kind"] == "core" else "主題"


def weekly_summary_text(weekly_rows, name_by_symbol, report_date):
    rows = [r for r in weekly_rows if r["symbol"] in name_by_symbol]
    if not rows:
        return ""
    rows.sort(key=lambda r: -r["ret5_rel"])
    tops = "、".join(f"{name_by_symbol[r['symbol']]}({r['ret5_rel']:+.1f}%)" for r in rows[:3])
    bots = "、".join(f"{name_by_symbol[r['symbol']]}({r['ret5_rel']:+.1f}%)" for r in rows[-3:])
    climbers = [r for r in rows if r["rank_delta"] >= 3]
    climbers.sort(key=lambda r: -r["rank_delta"])
    climber_txt = ""
    if climbers:
        c = climbers[0]
        climber_txt = (f" 排名升幅最大：{name_by_symbol[c['symbol']]}"
                       f"（{c['rank_then']}→{c['rank_now']}）。")
    ws = rows[0].get("week_start", "")
    we = rows[0].get("week_end", "")
    return (f"過去5個交易日（{ws} ~ {we}）相對 SPY 最強：{tops}。"
            f"最弱：{bots}。{climber_txt}")


# ──────────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--weekly", action="store_true", help="強制週報模式")
    ap.add_argument("--momentum", default=None, help="momentum_rank_output.json 路徑")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--allow-stale", action="store_true")
    ap.add_argument("--daily", action="store_true", help="強制簡報模式（覆蓋週六自動週報）")
    ap.add_argument("--both", action="store_true",
                    help="合一模式：單檔同時包含簡報＋週報（HTML 內 tab 切換）")
    ap.add_argument("--summary-out", default=None, help="另輸出純文字摘要（供 Discord 推送）")
    args = ap.parse_args()

    today = dt.date.today()
    weekly_mode = (args.weekly or args.both
                   or (today.weekday() == 5 and not args.daily))  # 週六自動週報；--both 必計週報區
    # 快取 TTL=1 天：當日內重複生成不重複抓數；跨日自動失效重新抓
    use_cache = not args.no_cache

    log(f"抓取 {len(ALL_SYMBOLS)} 個標的（週報模式={weekly_mode}，快取={use_cache}）")
    results = fetch_all(ALL_SYMBOLS, use_cache=use_cache)

    spy_rows = results.get("SPY", ([], "none"))[0]
    if not spy_rows:
        log("SPY 抓取失敗，無法計算基準", "ERROR")
        return 2
    baseline_date = spy_rows[-1]["date"]
    age = (today - dt.date.fromisoformat(baseline_date)).days
    if age > 4 and not args.allow_stale:
        log(f"基準日 {baseline_date} 距今 {age} 天，疑似數據過舊（--allow-stale 覆蓋）", "ERROR")
        return 3

    history_map, source_used, missing = {}, {}, []
    for sym in ALL_SYMBOLS:
        rows, src = results.get(sym, ([], "none"))
        source_used[sym] = src
        if not rows:
            missing.append(sym)
            continue
        rows = [r for r in rows if r["date"] <= baseline_date]
        if len(rows) < 27:
            missing.append(sym)
            continue
        if rows[-1]["date"] != baseline_date:
            gap = (dt.date.fromisoformat(baseline_date)
                   - dt.date.fromisoformat(rows[-1]["date"])).days
            if gap > 5:
                missing.append(sym)
                continue
        history_map[sym] = [(r["date"], r["close"]) for r in rows]

    spy_hist = history_map["SPY"]
    spy_closes = [c for _, c in spy_hist]
    spy_day = pct(spy_closes[-1], spy_closes[-2])
    spy_5 = pct(spy_closes[-1], spy_closes[-6])
    spy_20 = pct(spy_closes[-1], spy_closes[-21])
    log(f"report_date={baseline_date} SPY 日={spy_day:+.4f} 5日={spy_5:+.4f} 20日={spy_20:+.4f}")

    valid = set(history_map)
    core_rows, theme_rows = [], []
    for i in CORE_SECTORS:
        if i["symbol"] in valid:
            closes = [c for _, c in history_map[i["symbol"]]]
            core_rows.append(build_row("core", "板塊", i["name"], i["symbol"],
                                       closes, spy_day, spy_5, spy_20))
    for i in THEME_SECTORS:
        if i["symbol"] in valid:
            closes = [c for _, c in history_map[i["symbol"]]]
            theme_rows.append(build_row("theme", "主題", i["name"], i["symbol"],
                                        closes, spy_day, spy_5, spy_20))
    core_rows.sort(key=lambda r: -r["rel20"])
    theme_rows.sort(key=lambda r: -r["rel20"])

    macro_rows, macro_by_group = [], {}
    for item in MACRO_ASSETS:
        pairs = [(s, w) for s, w in zip(item["symbols"], item.get("weights") or [1.0] * len(item["symbols"]))
                 if s in valid]
        if not pairs:
            continue
        total_w = sum(w for _, w in pairs)
        acc = {"raw_day": 0.0, "day_rel": 0.0, "rel5": 0.0, "rel20": 0.0}
        for sym, w in pairs:
            closes = [c for _, c in history_map[sym]]
            m = metrics(closes, spy_day, spy_5, spy_20)
            k = w / total_w
            for key in acc:
                acc[key] += m[key] * k
        short = "基準" if item["group"] == "美股大盤" else short_status(acc["day_rel"], acc["rel5"])
        mid = "基準" if item["group"] == "美股大盤" else mid_status(acc["rel20"])
        row = {"group": item["group"], "display": item["display"],
               "day_rel": round(acc["day_rel"] * 100, 2),
               "raw_day": round(acc["raw_day"] * 100, 2),
               "rel5": round(acc["rel5"] * 100, 2),
               "rel20": round(acc["rel20"] * 100, 2),
               "day_rel_s": fmt_pct(acc["day_rel"]), "raw_day_s": fmt_pct(acc["raw_day"]),
               "rel5_s": fmt_pct(acc["rel5"]), "rel20_s": fmt_pct(acc["rel20"]),
               "short": short, "mid": mid}
        macro_rows.append(row)
        macro_by_group[item["group"]] = row
    macro_rows.sort(key=lambda r: -r["rel20"])

    streaks = []
    for i in CORE_SECTORS + THEME_SECTORS:
        if i["symbol"] in valid:
            s = streak_vs_spy(history_map[i["symbol"]], spy_hist)
            if s >= STREAK_MIN:
                key = "板塊" if i in CORE_SECTORS else "主題"
                streaks.append({"name": i["name"], "symbol": i["symbol"], "days": s, "kind": key})
    streaks.sort(key=lambda x: -x["days"])

    weekly = weekly_block(history_map, spy_hist, baseline_date) if weekly_mode else []
    name_by_symbol = {i["symbol"]: i["name"] for i in CORE_SECTORS + THEME_SECTORS}
    weekly_text = weekly_summary_text(weekly, name_by_symbol, baseline_date) if weekly_mode else ""

    summary = build_summary(core_rows, theme_rows, macro_by_group, streaks, baseline_date)
    momentum = load_momentum(args.momentum)
    stock_candles = build_stock_candles(momentum, results, baseline_date)

    # 純文字摘要（供 Discord／CI 推送；--summary-out 路徑）
    if args.summary_out:
        tag_txt = ("週報" if args.weekly
                   else ("簡報＋週報" if args.both else "簡報"))
        lines = [f"美股板塊輪動{tag_txt}（基準日 {baseline_date}）", "",
                 summary["headline"], "", summary["macro_line"]]
        if summary["streak_line"]:
            lines += ["", summary["streak_line"]]
        for d in summary["divergences"][:3]:
            lines.append("⚠ " + d)
        if weekly_text:
            lines += ["", weekly_text]
        out_sum = Path(args.summary_out)
        out_sum.parent.mkdir(parents=True, exist_ok=True)
        out_sum.write_text("\n".join(lines), encoding="utf-8")
        log(f"WROTE {out_sum}")

    # K 線數據（核心+主題，最近 CANDLE_BARS 根）
    candles = {}
    for i in CORE_SECTORS + THEME_SECTORS:
        rows, src = results.get(i["symbol"], ([], "none"))
        if not rows:
            continue
        rows = [r for r in rows if r["date"] <= baseline_date][-CANDLE_BARS:]
        if len(rows) >= 30:
            candles[i["symbol"]] = {
                "name": i["name"],
                "dates": [r["date"][5:] for r in rows],
                "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in rows],
                "vols": [r["volume"] for r in rows],
            }
    # SPY 基準線（同樣根數，供對比）
    spy_tail = [r for r in spy_rows if r["date"] <= baseline_date][-CANDLE_BARS:]
    spy_candle = {"dates": [r["date"][5:] for r in spy_tail],
                  "close": [round(r["close"], 2) for r in spy_tail]}

    data = {
        "report_date": baseline_date,
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "weekly_mode": weekly_mode,
        "both_mode": args.both,
        "summary": summary,
        "macro_rows": macro_rows,
        "core_rows": core_rows,
        "theme_rows": theme_rows,
        "streaks": streaks[:6],
        "weekly": weekly,
        "weekly_text": weekly_text,
        "momentum": momentum,
        "candles": candles,
        "stock_candles": stock_candles,
        "spy_candle": spy_candle,
        "data_quality": {
            "usable": len(history_map), "expected": len(ALL_SYMBOLS),
            "missing": missing,
            "sources": {src: sum(1 for v in source_used.values() if v == src)
                        for src in sorted(set(source_used.values()))},
        },
    }

    template = (HERE / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    html = template.replace("/*__DATA__*/null", payload)
    if html == template:
        log("模板佔位符未命中", "ERROR")
        return 4

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    tag = ("週報" if args.weekly
           else ("簡報週報" if args.both else "簡報"))
    out_path = OUT_DIR / f"美股板塊輪動{tag}-{baseline_date}.html"
    out_path.write_text(html, encoding="utf-8")
    log(f"WROTE {out_path}（{out_path.stat().st_size / 1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())