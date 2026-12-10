#!/usr/bin/env python3
"""A股板块轮动 HTML 报告产生器（港股版 build_report.py 的 A 股適配，深色终端风）。

读取 scripts/build_market_data.py 的产物 data/live_input.json，再补抓日K歷史给
板块 ETF 图表用。K线抓取链：东方财富 push2his（主源，fqt=1 前复权）→ yfinance
→ Yahoo v8 chart API。任何一环挂了都自动降级；全部连不上时 HTML 照常生成
（表格＋北向摘要仍在，仅缺少图表/K线区）。

产出（相对于本脚本位置）：
  output/A股板块轮动简报-<日期>.html   自包含单页 HTML
  --summary-out 路径                    纯文字摘要（供 Discord／CI）
  output/rotation-manifest.json         可复现指纹（与 summary 同资料夾）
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

# 批量下载优先用 scripts/cn_kline.py 的 fetch_all（东方财富主源）；
# import 失败（单档部署没 scripts/）先退化用本档内嵌的逐档链
try:
    sys.path.insert(0, str(HERE.parent / "scripts"))
    from cn_kline import fetch_all as _cn_fetch_all
except Exception:  # noqa: BLE001
    _cn_fetch_all = None

BROWSER_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
              "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
RANGE_DAYS = 730            # 抓约 2 年日K（HTML 内预设显示最近 250 根 ≈ 1 年）
CANDLE_BARS = 250
RETRYABLE_HTTP = (429, 500, 502, 503, 504)
NETWORK_ERRORS = (urllib.error.URLError, TimeoutError, OSError)

BENCHMARK = "510300"

# 与 config/sectors.json 同一组板块定義（live_input.json 带了 sector_defs 就用那份，
# 呢度系降级备用）。A股版核心/主题板块全部用代表 ETF（单代码）。
CORE_SECTORS = [
    {"name": "银行", "etf": "512800"},
    {"name": "券商", "etf": "512880"},
    {"name": "证券保险", "etf": "512070"},
    {"name": "医药", "etf": "512010"},
    {"name": "医疗", "etf": "512170"},
    {"name": "消费", "etf": "159928"},
    {"name": "地产", "etf": "512200"},
    {"name": "军工", "etf": "512660"},
    {"name": "煤炭", "etf": "515220"},
    {"name": "有色", "etf": "512400"},
    {"name": "汽车", "etf": "515030"},
]
THEME_SECTORS = [
    {"name": "人工智能", "etf": "515070"},
    {"name": "半导体", "etf": "512480"},
    {"name": "计算机", "etf": "512720"},
    {"name": "通信", "etf": "515880"},
    {"name": "机器人", "etf": "562500"},
    {"name": "游戏", "etf": "159869"},
    {"name": "传媒", "etf": "512980"},
    {"name": "创新药", "etf": "159992"},
    {"name": "白酒", "etf": "512690"},
    {"name": "光伏", "etf": "515790"},
    {"name": "新能源", "etf": "516160"},
    {"name": "黄金", "etf": "518880"},
    {"name": "红利", "etf": "510880"},
    {"name": "农业", "etf": "159825"},
    {"name": "稀土", "etf": "516780"},
    {"name": "家电", "etf": "159996"},
]


def _normalize_defs(defs):
    """板块定義统一带 symbols 列表（单 ETF）。"""
    out = []
    for item in defs or []:
        code = item.get("etf") or (item.get("symbols") or [None])[0]
        if not code:
            continue
        out.append({"name": item["name"], "etf": code, "symbols": [code],
                    "etf_name": item.get("etf_name", "")})
    return out


CORE_SECTORS = _normalize_defs(CORE_SECTORS)
THEME_SECTORS = _normalize_defs(THEME_SECTORS)
ALL_DEFS = CORE_SECTORS + THEME_SECTORS
ALL_SYMBOLS = sorted({BENCHMARK} | {s for x in ALL_DEFS for s in x["symbols"]})


def log(msg, level="INFO"):
    prefix = {"INFO": "[INFO]", "WARN": "[WARN]", "ERROR": "[ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


# ──────────────────────────────────────────────
# 内嵌降级抓取链（东方财富 → yfinance → Yahoo；cn_kline import 失败先用）
# ──────────────────────────────────────────────
class SourceMiss(Exception):
    pass


class TransientMiss(SourceMiss):
    pass


def _market_prefix(code: str) -> str:
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    return "1" if digits[0] in "569" else "0"


def _yahoo_symbol(code: str) -> str:
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    return f"{digits}.{'SS' if digits[0] in '569' else 'SZ'}"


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
    raise TransientMiss(f"{label} 暂时性失败：{last}")


def fetch_eastmoney(code):
    """东方财富 push2his 日K（主源）。fqt=1＝前复权。"""
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?"
           + urllib.parse.urlencode({
               "secid": f"{_market_prefix(digits)}.{digits}",
               "fields1": "f1,f2,f3,f4,f5,f6",
               "fields2": "f51,f52,f53,f54,f55,f56,f57",
               "klt": "101", "fqt": "1",
               "beg": (dt.date.today() - dt.timedelta(days=RANGE_DAYS)).strftime("%Y%m%d"),
               "end": "20500101",
           }))
    raw = _http_get(url, {"User-Agent": BROWSER_UA,
                          "Referer": "https://quote.eastmoney.com/"},
                    timeout=15, max_retries=3, backoff=2.0,
                    label=f"eastmoney:{code}")
    payload = json.loads(raw.decode("utf-8"))
    klines = (payload or {}).get("data", {}).get("klines") or []
    if not klines:
        raise SourceMiss(f"eastmoney:{code} 无数据")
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
        raise SourceMiss(f"eastmoney:{code} 解析后 0 根")
    return rows


def fetch_yahoo(code):
    end = int(time.time())
    start = end - RANGE_DAYS * 86400
    params = urllib.parse.urlencode({"period1": str(start), "period2": str(end),
                                     "interval": "1d", "events": "div,splits"})
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/"
           f"{urllib.parse.quote(_yahoo_symbol(code))}?{params}")
    raw = _http_get(url, {"User-Agent": BROWSER_UA,
                          "Accept": "application/json, text/plain, */*",
                          "Referer": "https://finance.yahoo.com/"},
                    label=f"yahoo:{code}")
    payload = json.loads(raw.decode("utf-8"))
    chart = (payload or {}).get("chart") or {}
    if chart.get("error"):
        raise SourceMiss(f"yahoo:{code} {chart['error']}")
    result = (chart.get("result") or [{}])[0]
    ts = result.get("timestamp") or []
    quote = (result.get("indicators") or {}).get("quote") or [{}]
    if not ts or not quote:
        raise SourceMiss(f"yahoo:{code} 无数据")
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
        raise SourceMiss(f"yahoo:{code} 解析后 0 根")
    return rows


def fetch_yfinance(code):
    try:
        import yfinance as yf
    except ImportError:
        raise SourceMiss("yfinance not installed")
    import math
    end = dt.date.today() + dt.timedelta(days=1)
    start = end - dt.timedelta(days=RANGE_DAYS)
    df = yf.download(_yahoo_symbol(code), start=start.isoformat(), end=end.isoformat(),
                     interval="1d", auto_adjust=True, progress=False, threads=False)
    if df is None or len(df) == 0:
        raise SourceMiss(f"yfinance:{code} 无数据")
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
        raise SourceMiss(f"yfinance:{code} 解析后 0 根")
    return rows


SOURCES = {"eastmoney": fetch_eastmoney, "yfinance": fetch_yfinance, "yahoo": fetch_yahoo}
SOURCE_ORDER = ["eastmoney", "yfinance", "yahoo"]
_health_lock = threading.Lock()
_health = {}


def _health_open(name, limit=12):
    with _health_lock:
        return _health.get(name, 0) >= limit


def _health_record(name, ok):
    with _health_lock:
        _health[name] = 0 if ok else _health.get(name, 0) + 1


def fetch_one(code, use_cache=True, cache_ttl_days=0):
    cache_file = CACHE_DIR / f"{code}.json"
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
            rows = SOURCES[src](code)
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
            log(f"{src}:{code} 未预期错误 {e}", "WARN")
    return [], "none"


def fetch_all(symbols, use_cache=True):
    out = {}
    with cf.ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(fetch_one, s, use_cache): s for s in symbols}
        for fut in cf.as_completed(futs):
            s = futs[fut]
            try:
                out[s] = fut.result()
            except Exception as e:  # noqa: BLE001
                log(f"{s} 抓取例外 {e}", "ERROR")
                out[s] = ([], "none")
    failed = [s for s, (rows, _) in out.items() if not rows]
    for s in sorted(failed):
        time.sleep(0.3)
        rows, src = fetch_one(s, use_cache=False)
        if rows:
            out[s] = (rows, src)
            log(f"{s} 第二轮补抓成功（{src}）")
    return out


# ──────────────────────────────────────────────
# 计算（相对 510300 超额）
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


def build_sector_rows(input_rows, defs, kind_key, history_map, bench_day, bench_5, bench_20):
    """优先用 live_input.json 的数值栏位（扫描器口径）；没就用地图歷史重算。"""
    by_name = {r.get(kind_key, ""): r for r in input_rows}
    rows = []
    for item in defs:
        src = by_name.get(item["name"], {})
        code = item["etf"]
        closes = [r["close"] for r in history_map.get(code, [])]
        day_rel = src.get("_day_rel")
        rel5 = src.get("_rel5")
        rel20 = src.get("_rel20")
        if day_rel is None and len(closes) >= 2 and bench_day is not None:
            day_rel = pct(closes[-1], closes[-2]) - bench_day
        if rel5 is None and len(closes) >= 6 and bench_5 is not None:
            rel5 = pct(closes[-1], closes[-6]) - bench_5
        if rel20 is None and len(closes) >= 21 and bench_20 is not None:
            rel20 = pct(closes[-1], closes[-21]) - bench_20
        if day_rel is None and src.get("当日"):
            day_rel = parse_pct_str(src["当日"])
        rows.append({
            "name": item["name"],
            "display": src.get("代码", item.get("etf", code)),
            "etf_code": code,
            "etf_name": src.get("ETF", item.get("etf_name", "")),
            "symbols": [code],
            "day_rel": None if day_rel is None else round(day_rel * 100, 2),
            "rel5": None if rel5 is None else round(rel5 * 100, 2),
            "rel20": None if rel20 is None else round(rel20 * 100, 2),
            "day_rel_s": fmt_pct(day_rel),
            "rel5_s": fmt_pct(rel5),
            "rel20_s": fmt_pct(rel20),
            "short": src.get("短期", ""),
            "mid": src.get("中期", ""),
            "action": src.get("动作", ""),
        })
    return rows


def build_etf_lines(defs, history_map, bench_rows):
    """每个板块 ETF：自身收盘價正规化（窗口起点=100）vs 基准，最近 CANDLE_BARS 根。
    ETF 阴阳烛抓不到时做折线降级用（保持可点击）。返回值 key＝板块名。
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
        rows = history_map.get(item["etf"])
        if not rows:
            continue
        m = {r["date"]: r["close"] for r in rows}
        first_date = bench_dates[0]
        base_val = m.get(first_date)
        if base_val is None:
            prior = [v for kd, v in m.items() if kd <= first_date]
            base_val = prior[-1] if prior else None
        if not base_val:
            continue
        series = []
        for d in bench_dates:
            cur = m.get(d)
            if cur is None:
                prior = [v for kd, v in m.items() if kd <= d]
                cur = prior[-1] if prior else None
            series.append(round(cur / base_val * 100, 2) if cur else None)
        if not any(v is not None for v in series):
            continue
        out[item["name"]] = {
            "name": item["name"],
            "dates": [d[5:] for d in bench_dates],
            "basket": series,
            "bench": bench_series,
            "members": [item["etf"]],
        }
    return out


def regime_from_breadth(core_rows, northbound_rows):
    """规则式市场定性：廣度（核心板块相对基准升跌家数）＋北向成交额趨势。"""
    ups = sum(1 for r in core_rows if (r.get("day_rel") or 0) > 0)
    downs = sum(1 for r in core_rows if (r.get("day_rel") or 0) < 0)
    total = len(core_rows)
    if total and ups >= 7:
        verdict = "核心板块扩散"
    elif total and downs >= 6:
        verdict = "核心板块收敛"
    else:
        verdict = "核心板块分化"
    nb_dir = ""
    nb_amt = ""
    for row in northbound_rows or []:
        if row.get("区间") == "当日成交额":
            nb_dir = row.get("方向", "")
            nb_amt = row.get("金额", "")
    desc = f"{ups}升/{downs}跌/{total}个核心板块跑赢/跑输 510300"
    if nb_dir:
        desc += f"；北向当日成交额 {nb_amt}（{nb_dir}）"
    if "扩散" in verdict and "放量" in nb_dir:
        attitude = "进攻"
        tone = ("板块普涨加上北向成交放量，资金风险偏好偏高；留意强势组会否延续。",
                "涨幅已大的组别小心追高。")
    elif "收敛" in verdict and "缩量" in nb_dir:
        attitude = "防守"
        tone = ("核心板块收敛且北向成交缩量，资金转守；以观望为主。",
                "北向持续缩量时不宜急着抄底。")
    elif "扩散" in verdict or "放量" in nb_dir:
        attitude = "轮动"
        tone = ("结构性轮动中：选短中期同步改善、还在赢沪深300的组别。",
                "轮动快，注码分散、不要单押一个主题。")
    else:
        attitude = "中性"
        tone = ("强弱信号混杂，方向未明；等确认再动作。",
                "数据不足或信号矛盾时，保守为上。")
    return {
        "label": verdict,
        "description": desc,
        "attitude": attitude,
        "tone": {"action": tone[0], "warning": tone[1]},
    }


def weekly_block(history_map, defs=None):
    """5 日滚动回顾：每板块 5 日相对/絕对报酬＋排名变化（rel20 五个交易日前 vs 而家）。"""
    bench_closes = [r["close"] for r in history_map.get(BENCHMARK, [])]
    if len(bench_closes) < 26:
        return []
    b5 = pct(bench_closes[-1], bench_closes[-6])
    b20 = pct(bench_closes[-1], bench_closes[-21])
    b20_then = pct(bench_closes[-6], bench_closes[-26])
    groups = (("core", CORE_SECTORS), ("theme", THEME_SECTORS)) if defs is None else (("core", defs),)
    raw = []
    for kind, group in groups:
        for item in group:
            closes = [r["close"] for r in history_map.get(item["etf"], [])]
            if len(closes) < 26:
                continue
            ret5 = pct(closes[-1], closes[-6])
            rel20_now = pct(closes[-1], closes[-21]) - b20
            rel20_then = pct(closes[-6], closes[-26]) - b20_then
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
    parts = ["本周 5 日相对强弱：" + "、".join(
        f"{r['name']} {r['ret5_rel']:+.1f}%" for r in top)]
    if rise:
        parts.append(f"排名上升最多：{rise['name']}（{rise['rank_then']}→{rise['rank_now']}）")
    if fall and fall["rank_delta"] < 0:
        parts.append(f"排名回落最多：{fall['name']}（{fall['rank_then']}→{fall['rank_now']}）")
    return "；".join(parts) + "。"


def short_status(day_rel, rel5):
    if day_rel >= 0.01 and rel5 >= 0.02:
        return "转强"
    if day_rel >= 0.003 and rel5 >= 0:
        return "轮入"
    if day_rel < 0 and rel5 >= 0.02:
        return "钝化"
    if rel5 <= -0.02 and day_rel < -0.003:
        return "转弱"
    return "整理"


def mid_status(rel20):
    if rel20 >= 0.05:
        return "强势"
    if rel20 >= 0.015:
        return "改善"
    if rel20 > -0.015:
        return "中性"
    if rel20 > -0.05:
        return "偏弱"
    return "弱势"


def action_status(short, mid):
    if mid == "强势":
        if short == "钝化":
            return "等回调"
        if short == "整理":
            return "不追高"
        return "可留意"
    if mid == "改善":
        return "可留意" if short in {"转强", "轮入"} else "观察"
    if mid == "中性":
        return "暂观察" if short == "转弱" else "观察"
    return "暂回避" if short == "转弱" else "远观"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="live_input.json（build_market_data.py 产物）")
    ap.add_argument("--summary-out", default=None, help="纯文字摘要输出口径（Discord 用）")
    ap.add_argument("--no-cache", action="store_true")
    ap.add_argument("--no-candles", action="store_true", help="跳过 K 线抓取（debug 用，报告没图表区）")
    ap.add_argument("--momentum", default=None,
                    help="momentum_rank_output.json（momentum_scanner.py 产物），带入动量排名区")
    ap.add_argument("--sector-map", default=None,
                    help="etf_sector_map.json（build_etf_universe.py 产物），股票表加多重板块标签")
    ap.add_argument("--broad", default=None,
                    help="broad_etf.json（build_broad_etf.py 产物），宽基ETF护盘雷达区")
    ap.add_argument("--weekly", action="store_true", help="周报模式（本周回顾取代今日总结）")
    ap.add_argument("--both", action="store_true", help="合一模式：简报＋周报 tab 切换")
    args = ap.parse_args()

    today = dt.date.today()
    use_cache = not args.no_cache
    inp = json.loads(Path(args.input).read_text(encoding="utf-8"))
    report_date = inp.get("report_date") or ""
    northbound_rows = inp.get("northbound_flow") or []
    nb_rows_raw = inp.get("northbound_flow_rows") or []
    leaders = inp.get("north_stock_leaders") or {}
    national = inp.get("national_team") or {}
    streaks_in = inp.get("streaks") or []

    # 板块定義：live_input 带了 sector_defs 就用那份（config 单一来源），没就内嵌备用
    sector_defs = inp.get("sector_defs") or {}
    core_defs = _normalize_defs(sector_defs.get("core")) or CORE_SECTORS
    theme_defs = _normalize_defs(sector_defs.get("theme")) or THEME_SECTORS
    all_defs = core_defs + theme_defs
    all_symbols = sorted({BENCHMARK} | {x["etf"] for x in all_defs})

    # ── K 线歷史（东方财富 → yfinance → Yahoo；全部失败都只降级，不中止）──
    fetch_symbols = sorted(set(all_symbols))
    history_map, source_used, missing = {}, {}, []
    stale_days = None
    if args.no_candles:
        log("--no-candles：跳过 K 线抓取")
    else:
        log(f"抓取 {len(fetch_symbols)} 个 A 股标的日K（快取={use_cache}）")
        _fetch = _cn_fetch_all or fetch_all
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
            # 日历感知：A股最长自然休市（春节＋周末）约 9-10 个日历日，
            # threshold 设 12 日可覆蓋所有正常假期；超过先标「数据可能过旧」。
            if age > 12:
                stale_days = age
                log(f"基准日 {bench_rows[-1]['date']} 距今 {age} 天，数据可能过旧"
                    "（或非寻常休市）；照常出报，页脚会标示", "WARN")
            if bench_rows[-1]["date"] > report_date:
                report_date = bench_rows[-1]["date"]
            log(f"K线就绪：{len(history_map)}/{len(fetch_symbols)} 档，基准日 {bench_rows[-1]['date']}")
        else:
            log("510300 K线抓取失败：报告照常生成，唯图表/K区缺席", "WARN")
            if report_date:
                try:
                    age0 = (today - dt.date.fromisoformat(report_date)).days
                    if age0 > 12:
                        stale_days = age0
                        log(f"live_input 基准日 {report_date} 距今 {age0} 天，页脚会标示可能过旧", "WARN")
                except ValueError:
                    pass

    # ── 相对强弱数值（扫描器 output 优先，其次重算）──
    bench_day = bench_5 = bench_20 = None
    if BENCHMARK in history_map:
        closes = [r["close"] for r in history_map[BENCHMARK]]
        if len(closes) >= 21:
            bench_day = pct(closes[-1], closes[-2])
            bench_5 = pct(closes[-1], closes[-6])
            bench_20 = pct(closes[-1], closes[-21])
    core_rows = build_sector_rows(inp.get("core_sectors") or [], core_defs, "板块",
                                  history_map, bench_day, bench_5, bench_20)
    theme_rows = build_sector_rows(inp.get("theme_sectors") or [], theme_defs, "主题板块",
                                   history_map, bench_day, bench_5, bench_20)
    core_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))
    theme_rows.sort(key=lambda r: -(r["day_rel"] if r["day_rel"] is not None else -99))

    regime = regime_from_breadth(core_rows, northbound_rows)

    # ── 北向持股前五个股 K 线（点击看图用）──
    stock_candles = {}
    leader_codes = []
    leader_name = {}
    for key in ("day_top5", "five_day_top5"):
        for row in leaders.get(key) or []:
            code = str(row.get("代码", "")).strip()
            if code.isdigit():
                row["sym"] = code
                leader_name[code] = row.get("名称", "")
                if code not in leader_codes:
                    leader_codes.append(code)
    if leader_codes and not args.no_candles:
        log(f"抓取北向持股前五 {len(leader_codes)} 档个股 K 线")
        lres = (_cn_fetch_all or fetch_all)(leader_codes, use_cache=use_cache)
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

    # ── 动量排名区（momentum_scanner.py 产物，可选）──
    momentum = None
    if args.momentum and Path(args.momentum).exists():
        try:
            momentum = json.loads(Path(args.momentum).read_text(encoding="utf-8"))
            log(f"动量排名：{momentum.get('valid_count', 0)} 档有效"
                f"（扫描日 {momentum.get('scan_date', '?')}）")
        except (ValueError, OSError) as e:
            log(f"momentum JSON 读取失败，跳过动量区：{e}", "WARN")
            momentum = None
    if momentum:
        for sym, cd in (momentum.get("stock_candles") or {}).items():
            stock_candles.setdefault(sym, cd)
        # 板块映射（etf_sector_map.json）：每档股票带多重板块，筛选时跨板块都匹配到
        sector_map = {}
        if args.sector_map and Path(args.sector_map).exists():
            try:
                sm_raw = json.loads(Path(args.sector_map).read_text(encoding="utf-8"))
                sector_map = sm_raw.get("stocks") or {}
            except (ValueError, OSError) as e:
                log(f"sector-map 读取失败，动量区只用 CSV 单一板块：{e}", "WARN")
        for key in ("cat_strong", "cat_near_sma", "top_full"):
            for row in momentum.get(key) or []:
                info = sector_map.get(row.get("Symbol"), {})
                row["sectors"] = info.get("sectors") or [row.get("sector", "")]
        momentum = {k: v for k, v in momentum.items() if k != "stock_candles"}

    # ── 宽基 ETF 护盘雷达（build_broad_etf.py 产物，可选）──
    broad = None
    if args.broad and Path(args.broad).exists():
        try:
            broad = json.loads(Path(args.broad).read_text(encoding="utf-8"))
            sig = broad.get("signals") or []
            log(f"宽基护盘雷达：{len(broad.get('etfs') or [])} 只 ETF / 信号 {len(sig)} 个"
                f"（截至 {broad.get('as_of', '?')}）")
        except (ValueError, OSError) as e:
            log(f"broad JSON 读取失败，跳过护盘雷达区：{e}", "WARN")
            broad = None

    # ── 周报区（5 日滚动回顾＋排名变化）──
    weekly_rows = weekly_block(history_map) if history_map else []
    weekly_text = weekly_summary_text(weekly_rows)
    weekly_mode = args.weekly or args.both

    # ── 板块 ETF 阴阳烛（东方财富 → yfinance → Yahoo；cn_kline 同一条链）──
    etf_candles = {}
    etf_missing = []
    if not args.no_candles:
        def _mk_candle(rows, item):
            tail = rows[-CANDLE_BARS:]
            sma = sma_series([x["close"] for x in rows])[-CANDLE_BARS:]
            etf_candles[item["etf"]] = {
                "name": item.get("etf_name") or item["etf"],
                "dates": [x["date"][5:] for x in tail],
                "ohlc": [[x["open"], x["close"], x["low"], x["high"]] for x in tail],
                "vols": [x["volume"] for x in tail],
                "SMA250": [None if v is None else round(v, 2) for v in sma],
            }

        for item in all_defs:
            rows = history_map.get(item["etf"])
            if rows and len(rows) >= 30:
                _mk_candle(rows, item)
        etf_missing = [x["etf"] for x in all_defs if x["etf"] not in etf_candles]
        log(f"ETF 阴阳烛：{len(etf_candles)}/{len(all_defs)} 档"
            + (f"（缺：{etf_missing}，该啲板块退回折线）" if etf_missing else ""))

    # ETF 阴阳烛缺档时用折线降级（自身 vs 基准，正规化=100）
    candles = build_etf_lines(all_defs, history_map, history_map.get(BENCHMARK)) \
        if not args.no_candles else {}

    # ── 510300 对比线（正规化基准，供勾选叠加）──
    bench = [{"date": r["date"], "close": round(r["close"], 2)}
             for r in history_map.get(BENCHMARK, [])][-CANDLE_BARS:]

    # ── 北向 sanity check ──
    nb_note = ""
    if nb_rows_raw:
        if len(nb_rows_raw) < 5:
            nb_note = "北向成交额数据少于 5 笔，区间汇总可能不完整"
        else:
            amts = [abs(float(r.get("成交额") or 0)) for r in nb_rows_raw[-20:]]
            peak = max(amts)
            if peak > 5000 or peak < 50:
                nb_note = f"北向单日成交额峰值 {peak:,.0f} 亿偏离常态，单位口径请人手核对"
    if nb_note:
        log(f"北向数据提示：{nb_note}", "WARN")

    streaks = sorted(
        ({"name": s.get("板块", ""), "days": int(s.get("连续上涨天数", 0) or 0)}
         for s in streaks_in if int(s.get("连续上涨天数", 0) or 0) > 0),
        key=lambda x: -x["days"])[:8]

    stats = [
        {"k": "核心升跌", "v": f"{sum(1 for r in core_rows if (r['day_rel'] or 0) > 0)}升 / "
                               f"{sum(1 for r in core_rows if (r['day_rel'] or 0) < 0)}跌", "c": ""},
    ]
    for row in northbound_rows:
        if row.get("区间") in ("当日成交额", "5日成交额", "20日成交额"):
            stats.append({"k": f"北向 {row['区间']}", "v": row.get("金额", "N/A"),
                          "c": "up" if "放量" in str(row.get("方向", ""))
                          else ("down" if "缩量" in str(row.get("方向", "")) else "")})
    if national.get("stocks"):
        adds = sum(1 for s in national["stocks"] if s.get("change_shares", 0) > 0)
        cuts = sum(1 for s in national["stocks"] if s.get("change_shares", 0) < 0)
        stats.append({"k": "国家队加/减仓", "v": f"{adds}加 / {cuts}减", "c": ""})
    if streaks:
        stats.append({"k": "最长连跑赢", "v": f"{streaks[0]['name']} {streaks[0]['days']}日", "c": "up"})

    sources_used_counts = {src: sum(1 for v in source_used.values() if v == src)
                           for src in sorted(set(source_used.values()))} if source_used else {}
    manifest = {
        "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "report_date": report_date,
        "git_sha": os.environ.get("GITHUB_SHA") or "local",
        "basis": "前复权（东方财富 fqt=1 主源 / yfinance 备源）",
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
        "generated_at": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "data_source": inp.get("data_source", ""),
        "benchmark": inp.get("benchmark", BENCHMARK),
        "benchmark_name": inp.get("benchmark_name", "沪深300ETF"),
        "summary": {
            "regime": regime,
            "headline": inp.get("headline", ""),
            "interpretation": inp.get("interpretation", ""),
            "stats": stats,
        },
        "core_rows": core_rows,
        "theme_rows": theme_rows,
        "northbound": {"rows": northbound_rows,
                       "note": inp.get("northbound_note", ""),
                       "daily": [{"date": r.get("日期", ""), "amt": r.get("成交额")}
                                 for r in nb_rows_raw][-20:]},
        "stock_leaders": leaders,
        "national_team": national,
        "broad": broad,
        "streaks": streaks,
        "candles": candles,
        "stock_candles": stock_candles,
        "momentum": momentum,
        "main_rows": [{**r, "kind": "etf", "chart": {"type": "etf", "code": r["etf_code"]}}
                      for r in core_rows + theme_rows],
        "etf_candles": etf_candles,
        "bench": bench,
        "weekly": weekly_rows,
        "weekly_text": weekly_text,
        "weekly_mode": weekly_mode,
        "both_mode": args.both,
        "manifest": manifest,
        "data_quality": {"usable": len(history_map), "expected": len(fetch_symbols),
                         "missing": missing, "sources": sources_used_counts,
                         "stale_days": stale_days, "northbound_note": nb_note},
    }

    # ── 纯文字摘要（Discord／CI）──
    if args.summary_out:
        lines = [f"A股板块轮动简报（基准日 {report_date}）", ""]
        lines.append(f"【市场状态】{regime['label']}：{regime['description']}")
        if inp.get("headline"):
            lines += ["", inp["headline"]]
        if inp.get("interpretation"):
            lines += ["", inp["interpretation"]]
        cum20 = next((r for r in northbound_rows if r.get("区间") == "20日成交额"), None)
        if cum20:
            lines += ["", f"【北向趋势】20日成交额 {cum20.get('金额')}（{cum20.get('方向')}）"]
        if national.get("stocks"):
            top3 = national["stocks"][:3]
            lines += ["", "【国家队持仓前列】" + "、".join(
                f"{s.get('name')}（占流通 {s.get('ratio_pct')}%，{s.get('change_text')}）"
                for s in top3)]
        if momentum:
            top3 = (momentum.get("top_full") or [])[:3]
            if top3:
                lines += ["", "【动量 Top 3】" + "、".join(
                    f"{r.get('Symbol')} {r.get('Name', '')}（Rank {r.get('Rank')}）" for r in top3)]
        if weekly_mode and weekly_text:
            lines += ["", "【本周回顾】" + weekly_text]
        out_sum = Path(args.summary_out)
        out_sum.parent.mkdir(parents=True, exist_ok=True)
        out_sum.write_text("\n".join(lines), encoding="utf-8")
        log(f"WROTE {out_sum}")
        manifest_path = out_sum.parent / "rotation-manifest.json"
        # 北向持股 top5 快照（Pages 仓 archive 用）
        snap = {"date": leaders.get("latest_date", "") or report_date,
                "day_top5": [{"code": r.get("代码"), "name": r.get("名称")}
                             for r in (leaders.get("day_top5") or [])],
                "five_day_top5": [{"code": r.get("代码"), "name": r.get("名称")}
                                  for r in (leaders.get("five_day_top5") or [])]}
        try:
            (out_sum.parent / "north_stock_top5_snapshot.json").write_text(
                json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            log(f"北向快照写入失败：{e}", "WARN")
    else:
        manifest_path = OUT_DIR / "rotation-manifest.json"
    try:
        manifest_path.parent.mkdir(parents=True, exist_ok=True)
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1),
                                 encoding="utf-8")
        log(f"WROTE {manifest_path}")
    except OSError as e:
        log(f"manifest 写入失败：{e}", "WARN")

    # ── 渲染 HTML ──
    template = (HERE / "template.html").read_text(encoding="utf-8")
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    # 防注入：json.dumps 不 escape「</」，外来字串（名称等）若含 </script> 会提前闭合标签
    payload = payload.replace("</", "<\\/")
    html = template.replace("/*__DATA__*/null", payload)
    if html == template:
        log("模板占位符未命中", "ERROR")
        return 4
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / f"A股板块轮动简报-{report_date}.html"
    out_path.write_text(html, encoding="utf-8")
    log(f"WROTE {out_path}（{out_path.stat().st_size / 1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())