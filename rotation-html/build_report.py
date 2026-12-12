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
# 攞 2 年數據：K 線只嵌最近 250 根（≈1年），但 SMA200 線需要 200 根歷史，
# 攞 730 天先令可視區間每一根都有 SMA200 值（365 天嘅話頭 199 根係空）
YAHOO_RANGE_DAYS = 730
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
CANDLE_BARS = 250          # 嵌進 HTML 的 ETF K 線根數（≈1 年；HTML 內可切 3 個月）
STOCK_BARS = 250           # 股票 K 線根數（≈1 年；控制總抓檔數見 STOCK_CANDLE_MAX）
STOCK_CANDLE_MAX = 110     # 股票 K 線抓取上限（按 cat1-3 → 完整排名 → cat4 優先）
CRITICAL = ["SPY", "QQQ", "IWM", "TLT", "HYG"]

# ── 市場狀態判定（移植自上游 generate_narrative.py，門檻對齊 thresholds.yaml）──
# 注意：上游 defensive 關鍵詞「必消」匹配唔到「必需消費」，呢度修正為全称。
DEFENSIVE_KEYWORDS = ["公用", "必需消費", "醫療"]
OFFENSIVE_KEYWORDS = ["科技", "金融", "工業"]
BREADTH_EXPANSION = 0.72        # 上漲家數/總數 ≥ 0.72 → 擴散
BREADTH_CONTRACTION = 0.55      # 下跌家數/總數 ≥ 0.55 → 收斂
THEME_HOT_MIN = 3               # 主題中線強勢/改善 ≥ 此數算「題材活躍」
MF_EXIT = {"hy_rel20_max": -2.0, "tlt_rel20_min": 1.0}        # 離場避險
MF_ROTATION = {"iwm_rel20_min": 2.0, "tlt_rel20_max": 0.5}    # 高低切
MF_BULLISH_BOTH_CORE_UP_MIN = 8                                # 股債同漲需核心≥8升
CAUTIOUS_TRIGGER = 3               # 謹慎防禦：5 conditions 任 3
CAUTIOUS_ASSET_DROP = -1.0         # HYG/IWM 本身單日絕對跌幅門檻（%）
CAUTIOUS_DEFENSIVE_TOP3_MIN = 2    # 前三領漲至少幾多防守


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
    fromdate = (dt.date.today() - dt.timedelta(days=730)).isoformat()
    params = urllib.parse.urlencode({"assetclass": ASSET_CLASS.get(symbol, "etf"),
                                     "fromdate": fromdate, "limit": "500"})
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


def fetch_yfinance(symbol):
    """yfinance 主源：auto_adjust=True＝前復權（現價=實際價，拆股/派息已對齊）。

    統一復權口徑用：唔信各降級源的復權行為，主源用文件明確講自動復權嘅通道。
    冇安裝／被限流 → SourceMiss，降級去 chart API 鏈（降級源口徑係 raw，footer 會標）。
    """
    try:
        import yfinance as yf
    except ImportError:
        raise SourceMiss("yfinance not installed")
    import math
    end = dt.date.today() + dt.timedelta(days=1)
    start = end - dt.timedelta(days=YAHOO_RANGE_DAYS)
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


# 復權口徑標記：快取檔名帶 tag，舊嘅 raw 快取自然作廢（唔會混口徑）
CACHE_BASIS_TAG = "fwd1"

SOURCES = {"yfinance": fetch_yfinance, "yahoo": fetch_yahoo,
           "nasdaq": fetch_nasdaq, "stooq": fetch_stooq}
SOURCE_ORDER = ["yfinance", "yahoo", "nasdaq", "stooq"]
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
    cache_file = CACHE_DIR / f"{symbol}__{CACHE_BASIS_TAG}.json"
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


def load_sector_map(path):
    """讀 ETF 持倉 → 板塊映射（etf_sector_map.json），供股票表板塊標籤＋篩選。"""
    if not path:
        return {}
    p = Path(path)
    if not p.exists():
        log(f"板塊映射文件不存在：{p}（股票表唔會有板塊標籤）", "WARN")
        return {}
    try:
        blob = json.loads(p.read_text(encoding="utf-8"))
        return blob.get("map") or {}
    except (ValueError, OSError) as e:
        log(f"板塊映射讀取失敗：{e}", "WARN")
        return {}


def load_momentum(path, sector_map=None):
    if not path:
        return None
    p = Path(path)
    if not p.exists():
        log(f"動量文件不存在：{p}", "WARN")
        return None
    blob = json.loads(p.read_text(encoding="utf-8"))
    full = blob.get("full_rankings") or []
    cats_raw = blob.get("categories") or {}
    cats = {1: [], 2: [], 3: [], 4: []}
    if cats_raw:
        # 直接用掃描器的分類（單一共識；類別4 已含「貼近 SMA200」距離上限）
        cats[1] = sorted(cats_raw.get("category1_20R60R_75_89_120R_lt80") or [],
                         key=lambda x: -x["Rank"])
        cats[2] = sorted(cats_raw.get("category2_20R60R_ge90_120R_lt80") or [],
                         key=lambda x: -x["Rank"])
        cats[3] = sorted(cats_raw.get("category3_rank_ge90") or [],
                         key=lambda x: -x["Rank"])
        c4 = list(cats_raw.get("category4_near_sma200") or [])
        c4.sort(key=lambda x: (x.get("DistToSMA200", 9e9), x.get("VWAPDev", 9e9)))
        cats[4] = c4
    else:
        # 降級：舊版 JSON 冇 categories → 由完整排名重算（類別4 無距離上限，僅備用）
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
        cats[4] = cat4
    top_full = sorted(full, key=lambda x: -x["Rank"])[:80]
    sm = sector_map or {}

    def slim(rows):
        out = []
        for r in rows:
            d = {k: r.get(k) for k in
                 ("Symbol", "Price", "1D%", "20R", "60R", "120R", "Rank",
                  "REL20", "REL60", "REL120", "DistToSMA200")}
            info = sm.get(r.get("Symbol"))
            d["sector"] = info.get("sector", "") if isinstance(info, dict) else ""
            out.append(d)
        return out

    watch_raw = blob.get("watchlist") or []

    def slim_watch(rows):
        out = []
        for r in rows:
            d = dict(r)
            if not d.get("sector"):
                info = sm.get(r.get("Symbol"))
                d["sector"] = info.get("sector", "") if isinstance(info, dict) else ""
            out.append(d)
        return out

    return {
        "scan_date": (blob.get("scan_info") or {}).get("scan_date", ""),
        "universe_total": (blob.get("scan_info") or {}).get("universe_total"),
        "valid_count": (blob.get("scan_info") or {}).get("valid_count"),
        "cat1": slim(cats[1]), "cat2": slim(cats[2]),
        "cat3": slim(cats[3]), "cat4": slim(cats[4][:60]),
        "top_full": slim(top_full),
        "watchlist": slim_watch(watch_raw),
    }


def momentum_candle_symbols(momentum):
    """按優先次序揀股票 K 線標的：watchlist → cat1 → cat2 → cat3 → 完整排名 → cat4，去重 capped。
    watchlist 排最前：佢係「突破前」觀察對象，watchlist 行click要見到圖，優先確保有 K 線。"""
    syms, seen = [], set()
    for key in ("watchlist", "cat1", "cat2", "cat3", "top_full", "cat4"):
        for r in momentum.get(key) or []:
            s = r.get("Symbol")
            if s and s not in seen:
                seen.add(s)
                syms.append(s)
    return syms[:STOCK_CANDLE_MAX]


def sma_series(closes, window=200):
    """滾動簡單移動平均（不足 window 根的位置係 None）。"""
    out = []
    s = 0.0
    for i, c in enumerate(closes):
        s += c
        if i >= window:
            s -= closes[i - window]
        out.append(round(s / window, 2) if i >= window - 1 else None)
    return out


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
            rows = [r for r in rows if r["date"] <= baseline_date]
            if len(rows) >= 25:
                # SMA200 用全history計，再對齊到可視區間（避免只有尾段有值）
                sma = sma_series([r["close"] for r in rows])[-STOCK_BARS:]
                rows = rows[-STOCK_BARS:]
                out[s] = {
                    "dates": [r["date"][5:] for r in rows],
                    "ohlc": [[round(r["open"], 2), round(r["close"], 2),
                              round(r["low"], 2), round(r["high"], 2)] for r in rows],
                    "vols": [r["volume"] for r in rows],
                    "sma200": sma,
                }
    return out


# ──────────────────────────────────────────────
# 市場狀態判定（廣度 → 資金流向 → 定性；移植自上游 narrative）
# 數值口徑：build_report 的 rel20/raw_day/day_rel 皆為百分比（已 ×100）
# ──────────────────────────────────────────────
def core_avg_rel20(rows, keywords):
    """某類核心板塊的平均 20 日相對超額（%）。"""
    vals = [r["rel20"] for r in rows if any(k in r.get("板塊", "") for k in keywords)]
    return sum(vals) / len(vals) if vals else 0.0


def breadth_stats(core_rows):
    """廣度：漲跌家數用絕對口徑（raw_day），跑贏 SPY 家數用相對口徑（day_rel）。"""
    total = len(core_rows)
    ups = sum(1 for r in core_rows if r["raw_day"] > 0)
    downs = sum(1 for r in core_rows if r["raw_day"] < 0)
    beat = sum(1 for r in core_rows if r["day_rel"] > 0)
    up_ratio = ups / total if total else 0.0
    down_ratio = downs / total if total else 0.0
    if up_ratio >= BREADTH_EXPANSION:
        verdict, key = "核心板塊擴散", "expansion"
    elif down_ratio >= BREADTH_CONTRACTION:
        verdict, key = "核心板塊收斂", "contraction"
    else:
        verdict, key = "核心板塊分化", "divergence"
    return {"total": total, "ups": ups, "downs": downs, "beat_spy": beat,
            "key": key, "verdict": verdict,
            "note": f"{verdict}（{ups}升/{downs}跌/{total}個；{beat}個跑贏 SPY）"}


def check_cautious_defensive(macro_by_group, core_rows, theme_rows):
    """5 條件任 3 滿足即觸發（跌幅用絕對、領漲用相對，同上游口徑）。"""
    hy = macro_by_group.get("高收益債")
    tlt = macro_by_group.get("長債")
    iwm = macro_by_group.get("小盤")
    if not (hy and tlt and iwm):
        return False, []
    cond = []
    if hy["raw_day"] < CAUTIOUS_ASSET_DROP and hy["day_rel"] < 0:
        cond.append(f"HYG 本身 {hy['raw_day']:+.1f}%、相對 SPY {hy['day_rel']:+.1f}%")
    ranked = sorted(core_rows, key=lambda r: -r["day_rel"])
    top3 = [r["板塊"] for r in ranked[:3]]
    defensive_top = [n for n in top3 if any(k in n for k in DEFENSIVE_KEYWORDS)]
    if len(defensive_top) >= CAUTIOUS_DEFENSIVE_TOP3_MIN and len(ranked) >= 3:
        cond.append("相對 SPY 前三領漲皆防守：" + "、".join(top3))
    if iwm["raw_day"] < CAUTIOUS_ASSET_DROP and iwm["day_rel"] < 0:
        cond.append(f"IWM 本身 {iwm['raw_day']:+.1f}%、相對 SPY {iwm['day_rel']:+.1f}%")
    if tlt["day_rel"] > 0:
        cond.append(f"TLT 相對 SPY {tlt['day_rel']:+.1f}%")
    core_down = sum(1 for r in core_rows if r["raw_day"] < 0)
    theme_down = sum(1 for r in theme_rows if r["raw_day"] < 0)
    if core_rows and theme_rows and core_down > len(core_rows) - core_down \
            and theme_down > len(theme_rows) - theme_down:
        cond.append(f"核心 {core_down}跌>{len(core_rows)-core_down}漲、"
                    f"主題 {theme_down}跌>{len(theme_rows)-theme_down}漲")
    return len(cond) >= CAUTIOUS_TRIGGER, cond


def detect_money_flow(macro_by_group, core_rows, theme_rows):
    """資金態度判定（优先级：離場避險 → 高低切 → 謹慎防禦 → 股債同漲 → 修復中 → 中性）。"""
    hy = macro_by_group.get("高收益債")
    tlt = macro_by_group.get("長債")
    iwm = macro_by_group.get("小盤")
    if not (hy and tlt and iwm):
        missing = [lbl for lbl, row in (("高收益債 HYG", hy), ("長債 TLT", tlt), ("小盤 IWM", iwm))
                   if not row]
        return {"status": "資金態度無法判定", "type": "unknown",
                "desc": f"缺少關鍵資產：{'、'.join(missing)}，本輪不下資金流向結論。",
                "advice": "以板塊相對強弱與廣度為主。"}
    hy20, tlt20, iwm20 = hy["rel20"], tlt["rel20"], iwm["rel20"]
    hy_abs, tlt_abs = hy["raw_day"], tlt["raw_day"]
    defense = core_avg_rel20(core_rows, DEFENSIVE_KEYWORDS)
    offense = core_avg_rel20(core_rows, OFFENSIVE_KEYWORDS)

    # 1) 離場避險：信用端 20 日明顯跑輸，同時長債 20 日跑贏
    if hy20 < MF_EXIT["hy_rel20_max"] and tlt20 > MF_EXIT["tlt_rel20_min"]:
        return {"status": "資金離場避險", "type": "exit",
                "desc": (f"高收益債 20 日相對 SPY {hy20:+.1f}%、長債 {tlt20:+.1f}%，"
                         f"信用端被拋售、資金流向國債。"),
                "advice": "嚴控倉位，不追高任何強勢板塊；防守類（公用、必消、醫療）優先。"}
    # 2) 內部輪動（高低切）：小盤 20 日跑贏、長債沒被買、進攻類強於防守類
    if iwm20 > MF_ROTATION["iwm_rel20_min"] and tlt20 < MF_ROTATION["tlt_rel20_max"] \
            and offense > defense:
        return {"status": "資金內部輪動（高低切）", "type": "rotation",
                "desc": (f"小盤 20 日相對 SPY {iwm20:+.1f}%，進攻類平均超額 {offense:+.1f}% "
                         f"優於防守類 {defense:+.1f}%，資金未離場、在做結構性調倉。"),
                "advice": "關注弱勢板塊的補漲機會，強勢板塊可適度高拋。"}
    # 3) 謹慎防禦
    is_cautious, cond = check_cautious_defensive(macro_by_group, core_rows, theme_rows)
    if is_cautious:
        return {"status": "⚠️ 謹慎防禦", "type": "cautious_defensive",
                "desc": f"觸發 {len(cond)} 條防禦條件：{'；'.join(cond)}。",
                "advice": "嚴控倉位，防守類優先；減少進攻型倉位並嚴設止損。"}
    # 4) 股債同漲（普漲/流動性充裕）
    same_up_abs = tlt_abs > 0 and hy_abs > 0
    same_up_rel20 = tlt20 > 0 and hy20 > 0
    up_core = sum(1 for r in core_rows if r["raw_day"] > 0)
    if (same_up_abs or same_up_rel20) and up_core >= MF_BULLISH_BOTH_CORE_UP_MIN:
        if same_up_abs and same_up_rel20:
            basis = (f"長債與高收益債單日同步上漲（{tlt_abs:+.1f}%／{hy_abs:+.1f}%）、"
                     f"20 日相對也同步跑贏（{tlt20:+.1f}%／{hy20:+.1f}%）")
        elif same_up_abs:
            basis = f"長債與高收益債單日同步上漲（{tlt_abs:+.1f}%／{hy_abs:+.1f}%）"
        else:
            day_state = "同跌" if (tlt_abs < 0 and hy_abs < 0) else "一漲一跌"
            basis = (f"長債與高收益債 20 日相對同步跑贏 SPY（{tlt20:+.1f}%／{hy20:+.1f}%），"
                     f"但單日{day_state}（{tlt_abs:+.1f}%／{hy_abs:+.1f}%），"
                     "属「債券中線轉強」而非「當日股債齊漲」")
        return {"status": "股債同漲 / 普漲特徵", "type": "bullish_both",
                "desc": f"{basis}；核心板塊 {up_core}/{len(core_rows)} 上漲，廣度極佳。",
                "advice": "順勢持有強勢板塊，但留意高位的乖離風險。"}
    # 5) 信用弱、債也弱 → 震盪，唔係避險
    if hy20 < -1.0 and tlt20 < 0.5:
        return {"status": "風險偏好修復中", "type": "neutral",
                "desc": (f"高收益債 20 日相對 {hy20:+.1f}% 偏弱，但長債並未轉強（{tlt20:+.1f}%），"
                         f"属震盪整理而非避險。"),
                "advice": "聚焦主線板塊，關注 HYG 是否企穩。"}
    return {"status": "資金態度中性", "type": "neutral",
            "desc": (f"信用 20 日相對 {hy20:+.1f}%、長債 {tlt20:+.1f}%、小盤 {iwm20:+.1f}%，"
                     f"未出現系統性避險或搶筹信號。"),
            "advice": "去弱留強，聚焦主線板塊。"}


def _pick_tone(kind):
    tones = {
        "bullish": {"risk": "做多情緒積極，順勢而為", "action": "持有強勢、回踩短均線再加倉",
                    "warning": "注意高位乖離與獲利盤兌現"},
        "bearish": {"risk": "空頭佔優，恐慌蔓延", "action": "嚴控倉位，等待右側信號",
                    "warning": "不宜盲目抄底，防止踩踏"},
        "defensive": {"risk": "風險偏好下降，資金求穩", "action": "配置防禦、高股息、低波動",
                      "warning": "進攻型倉位需對沖或減倉"},
        "divergence": {"risk": "大小盤分化嚴重，指數失真", "action": "只做龍頭，放棄跟隨者",
                       "warning": "小盤股流動性風險驟增"},
        "rotation": {"risk": "題材快速輪動，游擊戰特徵", "action": "快進快出，設好止損",
                     "warning": "追高易被套，重在節奏"},
        "neutral": {"risk": "多空分歧加大，方向未定", "action": "去弱留強，緊盯短均線得失",
                    "warning": "突破前不重倉"},
    }
    return tones.get(kind, tones["neutral"])


def detect_market_regime(core_rows, theme_rows, macro_by_group, money_flow, breadth):
    """先廣度、再結構，避免「9 升 2 跌」被貼上「防禦避險」。"""
    qqq = macro_by_group.get("大型科技")
    iwm = macro_by_group.get("小盤")
    tlt = macro_by_group.get("長債")
    hy = macro_by_group.get("高收益債")
    defense = core_avg_rel20(core_rows, DEFENSIVE_KEYWORDS)
    offense = core_avg_rel20(core_rows, OFFENSIVE_KEYWORDS)
    theme_strong = sum(1 for r in theme_rows if r["mid"] in ("強勢", "改善"))
    mf = money_flow.get("type")

    # 1) 廣度優先
    if breadth["key"] == "expansion":
        extra = "；且呈現股債同漲的流動性特徵" if mf == "bullish_both" else ""
        return {"label": "普漲 / 廣度擴散",
                "description": (f"{breadth['note'].split('（')[0]}，核心板塊 "
                                f"{breadth['ups']}/{breadth['total']} 上漲，市場參與度高{extra}。"),
                "key_traits": [f"絕對上漲 {breadth['ups']} 個、下跌 {breadth['downs']} 個",
                               f"跑贏 SPY {breadth['beat_spy']}/{breadth['total']} 個",
                               f"防守類超額 {defense:+.1f}% vs 進攻類 {offense:+.1f}%"],
                "tone": _pick_tone("bullish")}
    if breadth["key"] == "contraction":
        return {"label": "普跌 / 廣度收斂",
                "description": f"核心板塊 {breadth['downs']}/{breadth['total']} 下跌，無處可藏。",
                "key_traits": [f"絕對下跌 {breadth['downs']} 個",
                               f"跑贏 SPY 僅 {breadth['beat_spy']} 個", "現金為王"],
                "tone": _pick_tone("bearish")}

    # 2) 結構：資金流向已給出明確類型時沿用（定性用精簡結構描述，
    #    具體數據證據留在「資金態度」欄，避免同一句長文出現兩次）
    if mf == "exit":
        return {"label": "資金離場", "description": "信用端被拋售、資金流向國債，風險偏好萎縮。",
                "key_traits": ["HYG 20 日跑輸", "TLT 20 日跑贏", "風險偏好萎縮"],
                "tone": _pick_tone("defensive")}
    if mf == "cautious_defensive":
        return {"label": "謹慎防禦", "description": "防守板塊相對領漲、風險偏好收縮。",
                "key_traits": ["防守板塊相對領漲", "小盤走弱", "債券相對走強"],
                "tone": _pick_tone("defensive")}
    if mf == "rotation":
        return {"label": "高低切輪動", "description": "資金在板塊間內部輪動（高低切），未離場。",
                "key_traits": ["IWM 相對跑贏", "進攻類優於防守類", "資金內部轉移"],
                "tone": _pick_tone("rotation")}

    # 3) 二八分化
    if qqq and iwm and qqq["mid"] in ("強勢", "改善") and iwm["mid"] in ("弱勢", "偏弱"):
        return {"label": "二八分化",
                "description": "資金集中在大盤科技，小盤未接力，賺指數不賺錢。",
                "key_traits": [f"QQQ 20 日相對 {qqq['rel20']:+.1f}%",
                               f"IWM 20 日相對 {iwm['rel20']:+.1f}%",
                               f"跑贏 SPY 的板塊僅 {breadth['beat_spy']}/{breadth['total']}"],
                "tone": _pick_tone("divergence")}

    # 4) 防禦相對佔優（相對口徑，唔係「在漲」）
    if defense > offense and defense > 0:
        tlt_txt = f"TLT 20 日相對 {tlt['rel20']:+.1f}%" if tlt else "TLT 缺數據"
        hy_txt = f"HYG 20 日相對 {hy['rel20']:+.1f}%" if hy else "HYG 缺數據"
        return {"label": "防禦相對佔優",
                "description": (f"防守類 20 日平均超額 {defense:+.1f}% 優於進攻類 {offense:+.1f}%，"
                                f"風險偏好偏低但非全面避險。"),
                "key_traits": [tlt_txt, hy_txt, "資金尋求確定性"],
                "tone": _pick_tone("defensive")}

    # 5) 題材輪動
    if theme_strong >= THEME_HOT_MIN and breadth["beat_spy"] < breadth["total"] / 2:
        return {"label": "題材輪動",
                "description": (f"核心缺乏方向，{theme_strong} 個主題中線轉強，"
                                f"資金在題材間打游擊。"),
                "key_traits": [f"主題中線強勢/改善 {theme_strong} 個",
                               f"核心僅 {breadth['beat_spy']}/{breadth['total']} 個跑贏 SPY",
                               "短線情緒主導"],
                "tone": _pick_tone("rotation")}

    return {"label": "有序輪動",
            "description": "板塊間輪動有序，無明顯極端特徵。",
            "key_traits": [breadth["note"], f"防守 {defense:+.1f}% vs 進攻 {offense:+.1f}%",
                           "適合個股/單邊 ETF 選擇"],
            "tone": _pick_tone("neutral")}


# ──────────────────────────────────────────────
# 總結文字（規則式：廣度＋資金流向＋市場定性，同上游 narrative 口徑一致）
# ──────────────────────────────────────────────
def build_summary(core_rows, theme_rows, macro_by_group, streaks, report_date):
    breadth = breadth_stats(core_rows)
    money_flow = detect_money_flow(macro_by_group, core_rows, theme_rows)
    regime = detect_market_regime(core_rows, theme_rows, macro_by_group,
                                  money_flow, breadth)
    up, down = breadth["ups"], breadth["downs"]
    n = breadth["total"]
    core_sorted = sorted(core_rows, key=lambda r: -r["rel20"])
    top, bottom = core_sorted[0], core_sorted[-1]
    theme_strong = sorted([r for r in theme_rows if r["short"] in ("轉強", "輪入")],
                          key=lambda r: -r["rel5"])
    headline = (f"【{breadth['verdict']}】核心板塊 {up}升/{down}跌。"
                f"中期最強：{top[label_key_of(top)]}（20日相對 {top['rel20_s']}），"
                f"最弱：{bottom[label_key_of(bottom)]}（{bottom['rel20_s']}）。")
    if theme_strong:
        names = "、".join(r["主題"] for r in theme_strong[:4])
        headline += f" 短線資金流入：{names}。"
    # 大環境
    def g(name):
        return macro_by_group.get(name)
    stance_bits = []
    qqq, iwm = g("大型科技"), g("小盤")
    if qqq:
        stance_bits.append(f"QQQ{qqq['short']}")
    if iwm:
        stance_bits.append(f"IWM{iwm['short']}")
    risk_bits = []
    tlt, hyg = g("長債"), g("高收益債")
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
    return {"breadth": breadth["key"], "headline": headline, "macro_line": macro_line,
            "divergences": divergences, "streak_line": streak_line,
            "up_count": up, "down_count": down, "total": n,
            "regime": regime, "money_flow": money_flow, "breadth_note": breadth["note"]}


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
# 進階分析：市場狀態時間線／風險偏好分／輪動速度（凍結口徑，公式見 footer）
# ──────────────────────────────────────────────
def regime_timeline(history_map, spy_hist, lookback=90):
    """用既有 K 線歷史重算過去 lookback 個交易日的市場狀態（唔需要外部存儲）。

    每个 offset（0=最新）用各標的自身序列尾部對齊（同一市場、交易日對齊），
    合成當日嘅 core/theme/macro 列，行同一套 detect_money_flow／detect_market_regime。
    回傳 [{date, label, mf_type}]，舊→新。

    已知限制（turn-12 複核 LOW，已核實純 cosmetic）：合成列嘅 rel5 恆 0.0、short 係
    近似值——但 regime／資金態度判定只用 raw_day／day_rel／rel20／mid，唔讀 short，
    所以唔影響 label／mf_type 輸出；如將來決策函數開始用 short，要補回 rel5 計算。
    """
    spy_closes = [c for _, c in spy_hist]
    spy_dates = [d for d, _ in spy_hist]
    n_spy = len(spy_closes)
    if n_spy < 32:
        return []
    core_syms = [(i["name"], i["symbol"]) for i in CORE_SECTORS if i["symbol"] in history_map]
    theme_syms = [(i["name"], i["symbol"]) for i in THEME_SECTORS if i["symbol"] in history_map]
    macro_need = {"大型科技": "QQQ", "小盤": "IWM", "長債": "TLT", "高收益債": "HYG",
                  "波動率": "VIXY", "黃金": "GLD"}
    macro_syms = {k: history_map[s] for k, s in macro_need.items() if s in history_map}

    def closes_at(hist, off, back):
        """hist 尾部 offset 日前、再退 back 日的收市價；唔夠歷史回 None。"""
        n = len(hist)
        i = n - 1 - off - back
        if i < 0:
            return None
        return hist[i][1]

    out = []
    for off in range(min(lookback - 1, n_spy - 21), -1, -1):
        s_day = pct(spy_closes[n_spy - 1 - off], spy_closes[n_spy - 2 - off]) if n_spy - 2 - off >= 0 else 0.0
        s20 = (pct(spy_closes[n_spy - 1 - off], spy_closes[n_spy - 21 - off])
               if n_spy - 21 - off >= 0 else 0.0)
        core_rows, theme_rows = [], []
        for name, sym in core_syms:
            hist = history_map[sym]
            c0 = closes_at(hist, off, 0)
            c1 = closes_at(hist, off, 1)
            c20 = closes_at(hist, off, 20)
            if c0 is None or c1 is None or c20 is None:
                continue
            rel20_dec = pct(c0, c20) - s20          # mid_status 食小數
            raw_day = pct(c0, c1) * 100
            day_rel = raw_day - s_day * 100
            core_rows.append({"板塊": name, "raw_day": raw_day, "day_rel": day_rel,
                              "rel5": 0.0, "rel20": rel20_dec * 100,
                              "short": short_status(day_rel / 100.0, 0.0),
                              "mid": mid_status(rel20_dec)})
        for name, sym in theme_syms:
            hist = history_map[sym]
            c0 = closes_at(hist, off, 0)
            c20 = closes_at(hist, off, 20)
            if c0 is None or c20 is None:
                continue
            rel20_dec = pct(c0, c20) - s20
            rel20 = rel20_dec * 100
            theme_rows.append({"主題": name, "raw_day": pct(c0, closes_at(hist, off, 1)) * 100
                               if closes_at(hist, off, 1) else 0.0,
                               "day_rel": 0.0, "rel5": 0.0, "rel20": rel20,
                               "short": "整理", "mid": mid_status(rel20_dec)})
        if not core_rows:
            continue
        breadth = breadth_stats(core_rows)
        macro_by_group = {}
        for grp, hist in macro_syms.items():
            c0 = closes_at(hist, off, 0)
            c1 = closes_at(hist, off, 1)
            c20 = closes_at(hist, off, 20)
            if c0 is None or c1 is None or c20 is None:
                continue
            rel20_dec = pct(c0, c20) - s20
            raw_day = pct(c0, c1) * 100
            macro_by_group[grp] = {"group": grp, "raw_day": raw_day, "day_rel": raw_day,
                                   "rel5": 0.0, "rel20": rel20_dec * 100,
                                   "short": "基準" if grp == "美股大盤" else short_status(raw_day / 100.0, 0.0),
                                   "mid": "基準" if grp == "美股大盤" else mid_status(rel20_dec)}
        mf = detect_money_flow(macro_by_group, core_rows, theme_rows)
        rg = detect_market_regime(core_rows, theme_rows, macro_by_group, mf, breadth)
        d = spy_dates[n_spy - 1 - off]
        out.append({"date": d, "label": rg["label"], "mf_type": mf["type"]})
    return out


def risk_score(macro_by_group, breadth):
    """風險偏好綜合分 0-100（凍結公式，footer 有全文）：
    50 基準 + 信用(HYG rel20×4, ±20) + 小盤(IWM rel20×3, ±15)
       − 長債(TLT rel20×4, ±20) − 波動(VIXY rel20×3, ±15) − 黃金(GLD rel20×2, ±10)
       + 廣度((beat_spy/total − 0.5)×40, ±20)。
     Bands：≥75 強力進攻 / ≥60 進攻偏好 / ≥40 中性 / ≥25 防守偏好 / 其余 強力防守。
    """
    def clamp(v, lo, hi):
        return max(lo, min(hi, v))

    score = 50.0
    comps = []
    hy = macro_by_group.get("高收益債")
    iwm = macro_by_group.get("小盤")
    tlt = macro_by_group.get("長債")
    vix = macro_by_group.get("波動率")
    gld = macro_by_group.get("黃金")
    if hy:
        score += clamp(hy["rel20"] * 4, -20, 20)
        comps.append({"name": "信用HYG", "v": round(hy["rel20"] * 4, 1)})
    if iwm:
        score += clamp(iwm["rel20"] * 3, -15, 15)
        comps.append({"name": "小盤IWM", "v": round(iwm["rel20"] * 3, 1)})
    if tlt:
        score -= clamp(tlt["rel20"] * 4, -20, 20)
        comps.append({"name": "長債TLT(反)", "v": round(-tlt["rel20"] * 4, 1)})
    if vix:
        score -= clamp(vix["rel20"] * 3, -15, 15)
        comps.append({"name": "波動VIXY(反)", "v": round(-vix["rel20"] * 3, 1)})
    if gld:
        score -= clamp(gld["rel20"] * 2, -10, 10)
        comps.append({"name": "黃金GLD(反)", "v": round(-gld["rel20"] * 2, 1)})
    beat_ratio = (breadth["beat_spy"] / breadth["total"]) if breadth["total"] else 0.5
    bw = clamp((beat_ratio - 0.5) * 40, -20, 20)
    score += bw
    comps.append({"name": "廣度", "v": round(bw, 1)})
    score = round(max(0.0, min(100.0, score)), 1)
    band = ("強力進攻" if score >= 75 else "進攻偏好" if score >= 60 else
            "中性" if score >= 40 else "防守偏好" if score >= 25 else "強力防守")
    return {"score": score, "band": band, "components": comps}


def rotation_velocity(weekly_rows):
    """輪動速度：本週 20 日強弱排名平均變化幅度 + top-10 新入榜數。
    band：平均 ≥8 快輪動 / ≥4 中速 / 其余 慢輪動。"""
    if not weekly_rows:
        return None
    deltas = [abs(r["rank_delta"]) for r in weekly_rows]
    mean_delta = sum(deltas) / len(deltas)
    top10_entrants = sum(1 for r in weekly_rows
                         if r["rank_now"] <= 10 and r["rank_then"] > 10)
    band = "快輪動" if mean_delta >= 8 else "中速輪動" if mean_delta >= 4 else "慢輪動"
    return {"mean_delta": round(mean_delta, 1), "top10_entrants": top10_entrants,
            "band": band}


def expected_last_completed_session(now_utc=None):
    """最近一個「已收市」的美股交易日（近似口径）。

    美東 ≈ UTC-5（12 月冇 DST）；17:00 美東收市前算今日 session 未完整；
    週末退回週五。用来對 baseline_date 做「源出版延遲」警示：
    run 嗰陣若源頭未出版預期 session 嘅 bar，報告會慢一個 session。
    """
    now_utc = now_utc or dt.datetime.now(dt.timezone.utc)
    et = now_utc - dt.timedelta(hours=5)
    d = et.date()
    if et.hour < 17:                      # 今日 session 未收市
        d -= dt.timedelta(days=1)
    while d.weekday() >= 5:               # 週六/日退回週五
        d -= dt.timedelta(days=1)
    return d


def weekly_summary(core_rows, theme_rows, weekly_rows, timeline, velocity):
    """週報總結：同每日簡報同一結構，但窗口係過去 5 個交易日。

    口徑：5日相對＝板塊 5 日報酬 − SPY 5 日報酬（weekly_rows.ret5_rel）；
    rank_delta＝20日相對強弱排名變化（rank_then − rank_now，正＝上升）。
    輪動訊號（參考原版每週簡報「板塊輪動訊號」）：
      滯漲/回調＝中期強勢/改善 但 5日相對 < 0（強但短線回調）
      反轉候選＝短期轉強/輪入 但 中期偏弱/弱勢（左側拐點）
    """
    by_sym = {r["symbol"]: r for r in weekly_rows}

    def attach(rows):
        out = []
        for r in rows:
            w = by_sym.get(r["symbol"])
            if not w:
                continue
            d = dict(r)
            d["ret5_rel"] = w["ret5_rel"]
            d["ret5_abs"] = w["ret5_abs"]
            d["rank_now"] = w["rank_now"]
            d["rank_then"] = w["rank_then"]
            d["rank_delta"] = w["rank_delta"]
            out.append(d)
        return out

    core_w = attach(core_rows)
    theme_w = attach(theme_rows)
    all_w = core_w + theme_w
    ups = sum(1 for r in core_w if r["ret5_abs"] > 0)
    downs = sum(1 for r in core_w if r["ret5_abs"] < 0)
    beat = sum(1 for r in core_w if r["ret5_rel"] > 0)
    ranked = sorted(all_w, key=lambda r: -r["ret5_rel"])
    strongest = ranked[0] if ranked else None
    weakest = ranked[-1] if ranked else None
    inflow = [r.get("主題") or r.get("板塊") for r in ranked[:4] if r["ret5_rel"] > 0]
    lagging = sorted(
        [{"name": r.get("主題") or r.get("板塊"), "rel5": r["rel5"], "rel20": r["rel20"],
          "mid": r["mid"]} for r in all_w
         if r["mid"] in ("強勢", "改善") and r["rel5"] < 0],
        key=lambda x: x["rel5"])
    reversal = sorted(
        [{"name": r.get("主題") or r.get("板塊"), "rel5": r["rel5"], "rel20": r["rel20"],
          "short": r["short"]} for r in all_w
         if r["short"] in ("轉強", "輪入") and r["mid"] in ("弱勢", "偏弱")],
        key=lambda x: -x["rel5"])
    evo = timeline[-5:] if timeline else []
    evo_labels = [e["label"] for e in evo]
    flips = [(evo_labels[i - 1], evo_labels[i]) for i in range(1, len(evo_labels))
             if evo_labels[i] != evo_labels[i - 1]]
    week_highlights = []
    if flips:
        week_highlights.append("週內 regime 翻轉：" + " → ".join(evo_labels))
    elif evo_labels:
        week_highlights.append(f"週內 regime 穩定：{' → '.join(evo_labels)}")
    if velocity:
        week_highlights.append(
            f"輪動速度{velocity['band']}（排名平均變化 Δ{velocity['mean_delta']}）、"
            f"top-10 新入榜 {velocity['top10_entrants']} 檔")
    headline = ""
    if strongest and weakest:
        headline = (f"【週廣度】核心板塊 {ups}升/{downs}跌（5日絕對），"
                    f"{beat}/{len(core_w)} 跑贏 SPY。"
                    f"本週最強：{strongest.get('主題') or strongest.get('板塊')}"
                    f"（5日相對 {strongest['ret5_rel']:+.1f}%），"
                    f"最弱：{weakest.get('主題') or weakest.get('板塊')}"
                    f"（{weakest['ret5_rel']:+.1f}%）。")
        if inflow:
            headline += f" 短線資金流入：{'、'.join(inflow)}。"

    def end_row(r):
        return {"sym": r["symbol"], "name": r.get("主題") or r.get("板塊"),
                "rel5": r["ret5_rel"], "rank_now": r["rank_now"],
                "rank_delta": r["rank_delta"], "short": r["short"], "mid": r["mid"]}

    return {"headline": headline, "highlights": "；".join(week_highlights),
            "evo": evo, "ups": ups, "downs": downs, "beat": beat,
            "total": len(core_w), "lagging": lagging, "reversal": reversal,
            "ends": {"top": [end_row(r) for r in ranked[:5]],
                     "bottom": [end_row(r) for r in ranked[-5:][::-1]]}}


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
    ap.add_argument("--sector-map", default=None,
                    help="ETF 持倉板塊映射 JSON（data/universe/etf_sector_map.json），股票表加板塊標籤＋篩選")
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

    # 源出版延遲偵測：baseline 落后预期最近已完成 session → 報告慢一個 session
    expected_session = expected_last_completed_session()
    source_lag = None
    if dt.date.fromisoformat(baseline_date) < expected_session:
        source_lag = {"baseline": baseline_date,
                      "expected": expected_session.isoformat()}
        log(f"SOURCE_LAG: 基準日 {baseline_date} 落后预期最近已完成 session "
            f"{expected_session}（源頭 run 嗰陣未出版该 bar）", "WARN")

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

    weekly = weekly_block(history_map, spy_hist, baseline_date)  # 速度指標永远計（唔限週報模式）
    name_by_symbol = {i["symbol"]: i["name"] for i in CORE_SECTORS + THEME_SECTORS}
    weekly_text = weekly_summary_text(weekly, name_by_symbol, baseline_date) if weekly_mode else ""

    summary = build_summary(core_rows, theme_rows, macro_by_group, streaks, baseline_date)
    sector_map = load_sector_map(args.sector_map)
    momentum = load_momentum(args.momentum, sector_map)
    sector_weights = {s: v.get("weight") for s, v in sector_map.items()
                      if isinstance(v, dict) and v.get("weight") is not None}
    stock_candles = build_stock_candles(momentum, results, baseline_date)

    # 進階分析：狀態時間線／風險偏好分／輪動速度／變更 Highlights（凍結口徑）
    timeline = regime_timeline(history_map, spy_hist)
    velocity = rotation_velocity(weekly)
    risk = risk_score(macro_by_group, breadth_stats(core_rows))
    streak_days = 1
    if timeline:
        cur_label = timeline[-1]["label"]
        for t in reversed(timeline[:-1]):
            if t["label"] == cur_label:
                streak_days += 1
            else:
                break
    highlights = ""
    if timeline:
        if len(timeline) >= 2 and timeline[-2]["label"] != timeline[-1]["label"]:
            prev, cur = timeline[-2], timeline[-1]
            highlights = (f"市場狀態由「{prev['label']}」轉為「{cur['label']}」"
                          f"（資金態度 {prev['mf_type']}→{cur['mf_type']}）。")
        else:
            highlights = f"無重大變化：狀態「{timeline[-1]['label']}」已持續 {streak_days} 個交易日。"
    summary.update({"timeline": timeline, "regime_streak": streak_days,
                    "highlights": highlights, "velocity": velocity, "risk": risk,
                    "source_lag": source_lag})
    # 週報總結（週窗口；同每日簡報結構，供週報 view 渲染）
    if weekly:
        summary["weekly_summary"] = weekly_summary(
            core_rows, theme_rows, weekly, timeline, velocity)

    # 純文字摘要（供 Discord／CI 推送；--summary-out 路徑）
    if args.summary_out:
        tag_txt = ("週報" if args.weekly
                   else ("簡報＋週報" if args.both else "簡報"))
        lines = [f"美股板塊輪動{tag_txt}（基準日 {baseline_date}）", ""]
        if source_lag:
            lines.append(f"⚠️ 源出版延遲：數據截至 {source_lag['baseline']}"
                         f"（run 嗰陣 {source_lag['expected']} 嘅 bar 未出版，報告慢一個 session）")
        rg = summary.get("regime")
        if rg:
            lines.append(f"【市場狀態】{rg['label']}：{rg['description']}")
        mf = summary.get("money_flow")
        if mf:
            lines.append(f"【資金態度】{mf['status']}：{mf['desc']}")
        if summary.get("highlights"):
            lines.append(f"【變更 Highlights】{summary['highlights']}")
        lines += ["", summary["headline"], "", summary["macro_line"]]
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

    # K 線數據（核心+主題，最近 CANDLE_BARS 根；SMA200 用全 history 計再對齊）
    candles = {}
    for i in CORE_SECTORS + THEME_SECTORS:
        rows, src = results.get(i["symbol"], ([], "none"))
        if not rows:
            continue
        rows = [r for r in rows if r["date"] <= baseline_date]
        if len(rows) >= 30:
            sma = sma_series([r["close"] for r in rows])[-CANDLE_BARS:]
            tail = rows[-CANDLE_BARS:]
            candles[i["symbol"]] = {
                "name": i["name"],
                "dates": [r["date"][5:] for r in tail],
                "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
                "vols": [r["volume"] for r in tail],
                "sma200": sma,
            }
    # SPY 基準線（同樣根數，供對比）
    spy_tail = [r for r in spy_rows if r["date"] <= baseline_date][-CANDLE_BARS:]
    spy_candle = {"dates": [r["date"][5:] for r in spy_tail],
                  "close": [round(r["close"], 2) for r in spy_tail]}

    # 可復現 manifest（task 10）：輸入指紋＋git SHA＋復權口徑＋源計數
    import hashlib
    import os as _os

    def _sha16(p):
        try:
            return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:16]
        except Exception:
            return None

    sources_used_counts = {src: sum(1 for v in source_used.values() if v == src)
                           for src in sorted(set(source_used.values()))}
    manifest = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "report_date": baseline_date,
        "git_sha": _os.environ.get("GITHUB_SHA") or "local",
        "basis": "前復權（yfinance 主源）；降級源 chart API/Nasdaq/Stooq 為 raw 價",
        "inputs": {
            "momentum_json": ({"path": str(args.momentum), "sha256_16": _sha16(args.momentum)}
                              if args.momentum else None),
            "sector_map": ({"path": str(args.sector_map), "sha256_16": _sha16(args.sector_map)}
                           if args.sector_map else None),
        },
        "sources_used": sources_used_counts,
    }
    manifest_path = ((Path(args.summary_out).parent / "rotation-manifest.json")
                     if args.summary_out else (OUT_DIR / "rotation-manifest.json"))
    try:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        log(f"WROTE {manifest_path}")
    except OSError as e:
        log(f"manifest 寫入失敗：{e}", "WARN")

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
        "sector_weights": sector_weights,
        "manifest": manifest,
        "data_quality": {
            "usable": len(history_map), "expected": len(ALL_SYMBOLS),
            "missing": missing,
            "sources": sources_used_counts,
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