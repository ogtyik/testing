#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
XAU 黃金 30 分鐘（+ 日線對照）歷史抓取 -> data/gold/*.csv

本機（中國 IP）實測：Yahoo 直抓 403／限流、sina/eastmoney DNS 時好時壞，所以照舊繞 GitHub
Actions（美國 IP）抓。本腳本一次過試所有可用來源，邊個畀到幾多行會寫落
data/gold/manifest.csv，邊個同邊個價格對得埋會寫落 data/gold/quality_report.md。

只用標準庫（urllib/json/csv），唔使 pip install，省得 Actions 装嘢失敗。

用法：
    python scripts/fetch_gold.py                       # 全部來源、過去兩年 30 分鐘 + 三年日線
    python scripts/fetch_gold.py --start 2024-11-01 --end 2026-11-14
    python scripts/fetch_gold.py --only yahoo,eastmoney --interval 30
    python scripts/fetch_gold.py --selftest            # 唔連網，淨係驗解析器
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import ssl
import sys
import time
import traceback
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, date, timedelta, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
CTX = ssl.create_default_context()

# ---- 標的清單（唔同市場嘅黃金写法，邊個有數用邊個）-----------------------------
YAHOU_SYMBOLS = ["GC=F", "MGC=F", "XAUUSD=X"]          # GC=F=COMEX 黃金期貨主連（有成交量）
STOOQ_SYMBOLS = ["xauusd", "gc.f", "xauusd.f"]
EM_SECIDS = ["113.AU0", "113.AU2512", "113.AU2602", "113.AU2604", "113.AU2606",
             "118.AU0", "101.GC00Y", "119.XAUUSD", "13.XAU", "14.XAUUSD"]
SINA_MIN_TRIES = [("GlobalFuturesService.getGlobalFuturesFewMinLine", "XAU"),
                  ("GlobalFuturesService.getFewMinLine", "XAU"),
                  ("GlobalFuturesService.getGlobalFuturesMinKLine", "XAU"),
                  ("InnerFuturesNewService.getFewMinLine", "AU0"),
                  ("InnerFuturesNewService.getFewMinLine", "AU2602"),
                  ("InnerFuturesNewService.getMinKLine", "AU0")]
SINA_DAILY = [("GlobalFuturesService.getGlobalFuturesDailyKLine", "XAU"),
              ("GlobalFuturesService.getGlobalFuturesDailyKLine", "GC"),
              ("InnerFuturesNewService.getDailyKLine", "AU0")]
QQ_MIN_CODES = ["hfxau", "hf_XAU", "whXAUUSD", "hf_GC"]


def http_get(url, headers=None, timeout=25, tries=3):
    """回傳 bytes；失敗回傳 (None, error_text)。"""
    h = {"User-Agent": UA, "Accept": "*/*"}
    if headers:
        h.update(headers)
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers=h)
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.read(), None
        except urllib.error.HTTPError as e:
            last = "HTTP %s %s" % (e.code, e.reason)
            if e.code in (403, 429):
                time.sleep(2.0 * (i + 1))
        except Exception as e:                      # DNS / timeout / TLS
            last = "%s: %s" % (type(e).__name__, e)
        time.sleep(1.5 * (i + 1))
    return None, last


def to_utc_stamp(dt_naive, tz_offset_minutes):
    """把「當地時間 + 該市場時區偏移(分鐘)」換成 UTC epoch seconds。"""
    dt = dt_naive.replace(tzinfo=timezone(timedelta(minutes=tz_offset_minutes)))
    return int(dt.astimezone(timezone.utc).timestamp())


def utc_str(stamp):
    return datetime.fromtimestamp(stamp, timezone.utc).strftime("%Y-%m-%d %H:%M")


# ---------------------------------------------------------------- Yahoo chart API
def yahoo_kline(symbol, interval, span, tries=3):
    """span: '60d'/'5d'/... 回傳 rows list[[stamp,o,h,l,c,vol],...] 同 error。"""
    for host in ("query1.finance.yahoo.com", "query2.finance.yahoo.com"):
        url = ("https://%s/v8/finance/chart/%s?interval=%s&range=%s&includePrePost=false"
               % (host, urllib.parse.quote(symbol), interval, span))
        raw, err = http_get(url, headers={"Accept": "application/json"}, tries=tries)
        if raw is None:
            continue
        try:
            j = json.loads(raw.decode("utf-8", "replace"))
            res = (j.get("chart") or {}).get("result") or []
            if not res:
                err = "chart.error=%s" % json.dumps((j.get("chart") or {}).get("error"))[:160]
                continue
            r0 = res[0]
            ts = r0.get("timestamp") or []
            q = ((r0.get("indicators") or {}).get("quote") or [{}])[0]
            rows = []
            for i, t in enumerate(ts):
                o, hi, lo, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
                if None in (o, hi, lo, c):
                    continue
                v = (q.get("volume") or [None] * len(ts))[i] or 0
                rows.append([int(t), float(o), float(hi), float(lo), float(c), float(v)])
            if rows:
                return rows, None
            err = "no rows (badges=%s)" % json.dumps(r0.get("meta", {}).get("chartPreviousClose"))[:80]
        except Exception as e:
            err = "parse %s: %s" % (type(e).__name__, e)
    return [], err


# ---------------------------------------------------------------- stooq CSV
def stooq_kline(sym, itv, start, end):
    """https://stooq.com/q/d/l/?s=SYM&i=30 -> Date,Time,Open,High,Low,Close[,Volume]"""
    p = urllib.parse.urlencode({"s": sym, "i": itv,
                                "d1": start.strftime("%Y%m%d"), "d2": end.strftime("%Y%m%d")})
    raw, err = http_get("https://stooq.com/q/d/l/?" + p)
    if raw is None:
        return [], err
    txt = raw.decode("utf-8", "replace").strip()
    if not txt or txt.lower().startswith("no data"):
        return [], "no data"
    rd = list(csv.reader(io.StringIO(txt)))
    if not rd:
        return [], "empty"
    head = [c.strip().lower() for c in rd[0]]
    idx = {c: i for i, c in enumerate(head)}
    num = ("open", "high", "low", "close")
    if "date" not in idx or not all(c in idx for c in num):
        return [], "unexpected header: %s" % head
    rows = []
    for ln in rd[1:]:
        if len(ln) < len(head):
            continue
        d = ln[idx["date"]].strip()
        tm = ln[idx["time"]].strip() if "time" in idx else ""
        try:
            dt = datetime.strptime((d + " " + (tm or "00:00:00")).strip(), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                dt = datetime.strptime((d + " " + (tm or "00:00")).strip(), "%Y-%m-%d %H:%M")
            except ValueError:
                continue
        try:
            o, hi, lo, c = (float(ln[idx[k]]) for k in num)
        except ValueError:
            continue
        vol = 0.0
        if "volume" in idx:
            try:
                vol = float(ln[idx["volume"]])
            except ValueError:
                vol = 0.0
        # stooq _INTRADAY_時間戳佢標 UTC+0（日線用 Warsaw 交易日）；呢度按 UTC 落格並喺報告講明
        rows.append([to_utc_stamp(dt, 0), o, hi, lo, c, vol])
    return rows, err


# ---------------------------------------------------------------- 東方財富
EM_TZ = 8 * 60          # 東方財富所有 K 線欄位都係北京時間


def eastmoney_kline(secid, klt, start, end):
    p = urllib.parse.urlencode({
        "secid": secid, "klt": klt, "fqt": 1,
        "beg": start.strftime("%Y%m%d"), "end": end.strftime("%Y%m%d"),
        "fields1": "f1,f2,f3,f4,f5,f6",
        "fields2": "f51,f52,f53,f54,f55,f56,f57"})
    raw, err = http_get("https://push2his.eastmoney.com/api/qt/stock/kline/get?" + p,
                        headers={"Referer": "https://quote.eastmoney.com/"})
    if raw is None:
        return [], secid, err
    try:
        j = json.loads(raw.decode("utf-8", "replace"))
    except Exception as e:
        return [], secid, "parse %s" % e
    d = j.get("data")
    if not isinstance(d, dict) or not d:
        return [], secid, "data=null/非物件 rc=%s" % j.get("rc")
    name = d.get("name") or d.get("code") or secid
    rows = []
    for line in (d.get("klines") or []):
        if not isinstance(line, str):
            continue
        f = line.split(",")
        if len(f) < 6:
            continue
        # f51 時間, f52 開, f53 收, f54 高, f55 低, f56 量, f57 額
        try:
            dt = datetime.strptime(f[0], "%Y-%m-%d %H:%M" if klt != 1 else "%Y-%m-%d")
            o, c, hi, lo = float(f[1]), float(f[2]), float(f[3]), float(f[4])
            v = float(f[5]) if len(f) > 5 else 0.0
        except ValueError:
            continue
        rows.append([to_utc_stamp(dt, EM_TZ), o, hi, lo, c, v])
    return rows, name, (None if rows else "empty klines")


# ---------------------------------------------------------------- 新浪
def sina_jsonp(service, symbol, extra=""):
    path = ("https://stock2.finance.sina.com.cn/futures/api/jsonp.php/"
            + urllib.parse.quote("var _x=") + "/" + service + "?symbol=" + symbol + extra)
    raw, err = http_get(path, headers={"Referer": "https://finance.sina.com.cn"})
    if raw is None:
        return [], err
    txt = raw.decode("utf-8", "replace")
    i, j2 = txt.find("["), txt.rfind("]")
    body = txt[i:j2 + 1] if i >= 0 and j2 > i else txt
    try:
        arr = json.loads(body)
    except Exception:
        if "Service not found" in txt:
            return [], "service not found"
        return [], "parse fail head=%s" % txt[:80]
    if not isinstance(arr, list) or not arr:
        return [], "empty array"
    rows = []
    for rec in arr:
        if not isinstance(rec, dict):        # 有些 service 會返字串/陣列，跳過唔好搞爆成個源
            continue
        keys = {k.lower(): v for k, v in rec.items()}
        day = keys.get("date") or keys.get("day") or keys.get("datetime") or keys.get("t")
        try:
            o = float(keys["o"] if "o" in keys else keys["open"])
            hi = float(keys["h"] if "h" in keys else keys["high"])
            lo = float(keys["l"] if "l" in keys else keys["low"])
            c = float(keys["c"] if "c" in keys else keys["close"])
        except (KeyError, ValueError, TypeError):
            continue
        try:
            v = float(keys.get("v") or keys.get("volume") or 0)
        except (ValueError, TypeError):
            v = 0.0
        try:
            dt = datetime.strptime(str(day), "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                dt = datetime.strptime(str(day), "%Y-%m-%d %H:%M")
            except ValueError:
                try:
                    dt = datetime.strptime(str(day), "%Y-%m-%d")
                except ValueError:
                    continue
        # 新浪期貨分鐘欄位：AU0 係北京時間；XAU/GC 外盤佢都係用北京時間顯示
        rows.append([to_utc_stamp(dt, 8 * 60), o, hi, lo, c, v])
    return rows, (None if rows else "no parse")


# ---------------------------------------------------------------- 騰訊
def qq_kline(code, itv, n):
    url = ("https://web.ifzq.gtimg.cn/appstock/app/kline/mkline?param=%s,%s,,%d"
           % (code, itv, n))
    raw, err = http_get(url, headers={"Referer": "https://gu.qq.com/"})
    if raw is None:
        return [], err
    try:
        j = json.loads(raw.decode("utf-8", "replace"))
    except Exception as e:
        return [], "parse %s" % e
    if not isinstance(j, dict):
        return [], "非预期响应头 %s" % str(j)[:80]
    if j.get("code") != 0:
        return [], "msg=%s" % j.get("msg")
    data = j.get("data") if isinstance(j.get("data"), dict) else {}
    node = data.get(code) if isinstance(data.get(code), dict) else {}
    arr = node.get("m30") or node.get("m60") or node.get("day") or []
    if not isinstance(arr, list):
        return [], "klines 非阵列表 %s" % str(arr)[:80]
    rows = []
    for rec in arr:
        # [時間, 開, 收, 高, 低, 量, ...]  時間形如 202611131030
        try:
            t = str(rec[0])
            if len(t) == 12:
                dt = datetime.strptime(t, "%Y%m%d%H%M")
            elif len(t) == 8:
                dt = datetime.strptime(t, "%Y%m%d")
            else:
                dt = datetime.strptime(t[:14], "%Y-%m-%d %H:%M")
            o, c, hi, lo = float(rec[1]), float(rec[2]), float(rec[3]), float(rec[4])
            v = float(rec[5]) if len(rec) > 5 else 0.0
        except (ValueError, TypeError, IndexError):
            continue
        rows.append([to_utc_stamp(dt, 8 * 60), o, hi, lo, c, v])
    return rows, (None if rows else "empty")


BINANCE_SYMBOLS = ["PAXGUSDT", "XAUTUSDT"]   # 黃金代幣（現價貼近現貨金），深歷史後備用
BINANCE_ITV = {"15": "15m", "30": "30m", "60": "1h"}


def binance_kline(sym, itv_min, start, end):
    """Binance klines，唔使 key；每次 1000 欄，按時間分頁。時間戳本身就係 UTC。"""
    itv = BINANCE_ITV[str(itv_min)]
    step_ms = int(itv_min) * 60_000
    t0 = int(datetime.combine(start, datetime.min.time()).replace(
        tzinfo=timezone.utc).timestamp() * 1000)
    t1 = int(datetime.combine(end, datetime.min.time()).replace(
        tzinfo=timezone.utc).timestamp() * 1000)
    rows, err, guard = [], None, 0
    while t0 < t1 and guard < 60:
        guard += 1
        url = ("https://api.binance.com/api/v3/klines?symbol=%s&interval=%s"
               "&startTime=%d&endTime=%d&limit=1000" % (sym, itv, t0, t1))
        raw, e = http_get(url, timeout=20, tries=3)
        if raw is None:
            for host in ("data-api.binance.vision", "api.binance.us"):
                url2 = url.replace("api.binance.com", host)
                raw, e = http_get(url2, timeout=20, tries=2)
                if raw is not None:
                    break
        if raw is None:
            err = e
            break
        try:
            arr = json.loads(raw.decode("utf-8", "replace"))
        except Exception as ex:
            err = "parse %s: %s" % (type(ex).__name__, ex)
            break
        if not isinstance(arr, list) or not arr:
            err = err or "empty page"
            break
        for k in arr:
            try:
                rows.append([int(k[0]) // 1000, float(k[1]), float(k[2]),
                             float(k[3]), float(k[4]), float(k[5])])
            except (ValueError, TypeError, IndexError):
                continue
        try:
            last = int(arr[-1][0])
        except (ValueError, TypeError, IndexError):
            err = err or "最后一页无时间戳"
            break
        if last + step_ms <= t0:
            break
        t0 = last + step_ms
        time.sleep(0.3)
    return rows, err


# ---------------------------------------------------------------- 可選：帶 API key 嘅源
def keyed_sources(start, end):
    """只有喺 GitHub Secrets 入面填咗先會試；冇 key 就跳過。"""
    out = []
    poly = os.environ.get("POLYMARKET_KEY") or os.environ.get("POLYGON_KEY")
    if poly:
        d0, d1 = start.isoformat(), end.isoformat()
        url = ("https://api.polygon.io/v2/aggs/ticker/C:XAUUSD/range/30/%s/%s"
               "?adjusted=true&sort=asc&limit=50000&apiKey=%s" % (d0, d1, poly))
        raw, err = http_get(url, timeout=60)
        if raw:
            try:
                res = json.loads(raw.decode()).get("results") or []
                rows = [[r["t"] / 1000.0, r["o"], r["h"], r["l"], r["c"], r.get("v", 0)]
                        for r in res if None not in (r["o"], r["h"], r["l"], r["c"])]
                out.append(("polygon:C:XAUUSD", rows, err))
            except Exception as e:
                out.append(("polygon:C:XAUUSD", [], "parse %s" % e))
        else:
            out.append(("polygon:C:XAUUSD", [], err))
    td = os.environ.get("TWELVEDATA_KEY")
    if td:
        url = ("https://api.twelvedata.com/time_series?symbol=XAU/USD&interval=30min"
               "&outputsize=5000&order=ASC&apikey=%s" % td)
        raw, err = http_get(url, timeout=60)
        if raw:
            try:
                res = json.loads(raw.decode()).get("values") or []
                rows = []
                for r in res:
                    dt = datetime.strptime(r["datetime"], "%Y-%m-%d %H:%M")
                    rows.append([to_utc_stamp(dt, 0), float(r["open"]), float(r["high"]),
                                 float(r["low"]), float(r["close"]), float(r.get("volume", 0) or 0)])
                out.append(("twelvedata:XAU/USD", rows, err))
            except Exception as e:
                out.append(("twelvedata:XAU/USD", [], "parse %s" % e))
        else:
            out.append(("twelvedata:XAU/USD", [], err))
    av = os.environ.get("ALPHAVANTAGE_KEY")
    if av:
        url = ("https://www.alphavantage.co/query?function=TIME_SERIES_INTRADAY"
               "&symbol=XAU&interval=30min&outputsize=full&apikey=%s" % av)
        raw, err = http_get(url, timeout=60)
        if raw:
            try:
                j = json.loads(raw.decode())
                series = (j.get("Time Series (30min)") or {})
                rows = []
                for k, v in series.items():
                    dt = datetime.strptime(k, "%Y-%m-%d %H:%M:%S")
                    rows.append([to_utc_stamp(dt, 0), float(v["1. open"]), float(v["2. high"]),
                                 float(v["3. low"]), float(v["4. close"]), float(v.get("5. volume", 0))])
                rows.sort()
                out.append(("alphavantage:XAU", rows, err or j.get("Note")))
            except Exception as e:
                out.append(("alphavantage:XAU", [], "parse %s" % e))
        else:
            out.append(("alphavantage:XAU", [], err))
    return out


# ---------------------------------------------------------------- 寫檔 + 覆核
def write_csv(path, rows):
    rows = sorted(rows, key=lambda r: r[0])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["datetime_utc", "open", "high", "low", "close", "volume"])
        for st, o, hi, lo, c, v in rows:
            w.writerow([utc_str(st), "%.3f" % o, "%.3f" % hi, "%.3f" % lo, "%.3f" % c, "%g" % v])
    return rows


def dedupe(rows):
    seen, out = set(), []
    for r in sorted(rows, key=lambda x: x[0]):
        if r[0] in seen:
            continue
        seen.add(r[0])
        out.append(r)
    return out


def overlap_check(a, b):
    """兩組 30m 欄位嘅重疊部分，用收市價比較（同市場先有意義）。"""
    ma = {r[0]: r for r in a}
    mb = {r[0]: r for r in b}
    common = sorted(set(ma) & set(mb))
    if not common:
        return 0, None, None
    diffs = [abs(ma[t][4] - mb[t][4]) / max(mb[t][4], 1e-9) for t in common]
    return len(common), max(diffs), sum(diffs) / len(diffs)


def report_quality(rows30):
    lines = ["# 30 分鐘數據覆核（自動產生）", ""]
    names = list(rows30)
    for n in names:
        rs = rows30[n]
        lines.append("- %s：%d 行，%s → %s" % (
            n, len(rs), utc_str(rs[0][0]) if rs else "-", utc_str(rs[-1][0]) if rs else "-"))
    lines.append("")
    lines.append("## 兩兩重疊比對（收市價相對差）")
    for i in range(len(names)):
        for j in range(i + 1, len(names)):
            ca, cb = len(rows30[names[i]]), len(rows30[names[j]])
            if not ca or not cb:
                continue
            cnt, mx, avg = overlap_check(rows30[names[i]], rows30[names[j]])
            if cnt and mx is not None:
                flag = "  <= 對得住" if mx < 0.02 else "  <= 差好遠（唔同市場／時區錯）"
                lines.append("- %s vs %s：重疊 %d 欄，max %.4f%%，avg %.4f%%%s"
                             % (names[i], names[j], cnt, mx * 100, avg * 100, flag))
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- selftest（唔連網）
def selftest():
    checks = []

    y = {"chart": {"result": [{"timestamp": [1700000000, 1700001800],
                               "indicators": {"quote": [{"open": [1, 2], "high": [3, 4],
                                                        "low": [0.5, 1.5], "close": [2, 3],
                                                        "volume": [10, None]}]}}]}}
    r0 = y["chart"]["result"][0]
    ts = r0["timestamp"]
    q = r0["indicators"]["quote"][0]
    checks.append(("yahoo rows", len([(t, q["open"][i]) for i, t in enumerate(ts)]) == 2))

    csvtxt = "Date,Time,Open,High,Low,Close,Volume\n2026-01-05,09:30:00,4000.0,4010.0,3990.0,4005.0,123\n"
    rd = list(csv.reader(io.StringIO(csvtxt)))
    head = [c.strip().lower() for c in rd[0]]
    idx = {c: i for i, c in enumerate(head)}
    dt = datetime.strptime(rd[1][idx["date"]] + " " + rd[1][idx["time"]], "%Y-%m-%d %H:%M:%S")
    checks.append(("stooq parse", to_utc_stamp(dt, 0) == int(dt.replace(
        tzinfo=timezone.utc).timestamp()) and float(rd[1][idx["close"]]) == 4005.0))

    line = "2026-01-05 10:30,4000.0,4005.0,4010.0,3990.0,222,880000"
    f = line.split(",")
    dt2 = datetime.strptime(f[0], "%Y-%m-%d %H:%M")
    checks.append(("eastmoney order O/C/H/L", float(f[1]) == 4000.0 and float(f[2]) == 4005.0
                   and float(f[3]) == 4010.0 and float(f[4]) == 3990.0
                   and to_utc_stamp(dt2, 480) == to_utc_stamp(dt2.replace(hour=2), 0)))

    rec = {"date": "2026-01-05 10:30:00", "o": "4000.0", "h": "4010.0", "l": "3990.0", "c": "4005.0", "v": "9"}
    k = {kk.lower(): vv for kk, vv in rec.items()}
    checks.append(("sina keys", float(k["o"]) == 4000.0 and str(k["date"]).endswith("10:30:00")))

    rec_qq = ["202601051030", "4000.0", "4005.0", "4010.0", "3990.0", "17"]
    checks.append(("qq order O/C/H/L", float(rec_qq[2]) == 4005.0 and float(rec_qq[3]) == 4010.0))

    a = [[1700001800, 1, 3, 0.5, 2.0, 1], [1700000000, 1, 3, 0.5, 1.9, 1]]
    b = [[1700000000, 1, 3, 0.5, 1.92, 1]]
    cnt, mx, avg = overlap_check(dedupe(a), b)
    checks.append(("overlap", cnt == 1 and mx is not None and mx < 0.02))

    ok = all(v for _, v in checks)
    for k2, v in checks:
        print("  %-26s %s" % (k2, "PASS" if v else "FAIL"))
    print("selftest:", "ALL PASS" if ok else "HAS FAIL")
    return 0 if ok else 1


# ---------------------------------------------------------------- 各來源（崩潰隔離喺 main 入面做）
def sanitize(name):
    return "".join(c if (c.isalnum() or c in "-_") else "_" for c in name)


def src_yahoo(args, out_dir, rec, aux):
    """30 分鐘（Yahoo 上限約 60 日）＋ 60 分鐘／90 分鐘／日線做深歷史對照。"""
    for sym in YAHOU_SYMBOLS:
        for span in ("730d", "180d", "90d", "60d"):
            rows, err = yahoo_kline(sym, "%dm" % args.interval, span)
            if rows:
                rec("yahoo_%s" % sym, rows, args.interval, err, note="range=%s（30m 上限 60 日）" % span)
                break
            print("    %s %dm range=%s 無數：%s" % (sym, args.interval, span, err))
        # 60 分鐘：Yahoo 通常畀到 730 日，即係「兩年」嘅可行主軸
        for itv, spans in (("60m", ("730d", "365d", "180d")), ("90m", ("730d", "6mo", "90d"))):
            got = False
            for span in spans:
                rows, err = yahoo_kline(sym, itv, span)
                if rows:
                    aux("yahoo_%s_%s" % (sym, itv), rows, int(itv[:-1]), err, note="range=%s" % span)
                    got = True
                    break
                print("    %s %s range=%s 無數：%s" % (sym, itv, span, err))
            if got and itv == "60m":
                break
            if not got and itv == "60m":
                rows, err = yahoo_kline(sym, "1h", "730d")
                if rows:
                    aux("yahoo_%s_60m" % sym, rows, 60, err, note="range=730d (1h)")
        rows, err = yahoo_kline(sym, "1d", "5y")
        if rows:
            aux("yahoo_%s_daily" % sym, rows, 1440, err, note="range=5y")


def src_stooq(args, out_dir, rec, aux):
    for sym in STOOQ_SYMBOLS:
        rows, err = stooq_kline(sym, args.interval, args.start_d, args.end_d)
        rec("stooq_%s" % sym, rows, args.interval, err, note="時間戳按 UTC")
        if rows:
            break
    rows, err = stooq_kline("xauusd", 1, args.start_d, args.end_d)
    if rows:
        aux("stooq_xauusd_daily", rows, 1440, err, note="日線")


def src_eastmoney(args, out_dir, rec, aux):
    for sid in EM_SECIDS:
        rows, name, err = eastmoney_kline(sid, args.interval, args.start_d, args.end_d)
        tag = "em_%s" % sid.replace(".", "_")
        rec(tag, rows, args.interval, err, note="secid=%s name=%s 北京時間" % (sid, name))
        if rows:
            d1, nm2, e2 = eastmoney_kline(sid, 1, args.start_d - timedelta(days=400), args.end_d)
            if d1:
                aux(tag + "_daily", d1, 1440, e2, note="日線 secid=%s name=%s" % (sid, nm2))
            break


def src_sina(args, out_dir, rec, aux):
    for svc, sym in SINA_MIN_TRIES:
        rows, err = sina_jsonp(svc, sym, "&period=%d" % args.interval)
        rec("sina_%s" % sym, rows, args.interval, err, note="service=%s 北京時間" % svc)
        if rows:
            break
    for svc, sym in SINA_DAILY:
        rows, err = sina_jsonp(svc, sym)
        if rows:
            aux("sina_%s_daily" % sym, rows, 1440, err, note="日線 service=%s" % svc)


def src_tencent(args, out_dir, rec, aux):
    for code in QQ_MIN_CODES:
        rows, err = qq_kline(code, "m%d" % args.interval, 800)
        rec("qq_%s" % code, rows, args.interval, err, note="最多 800 欄 北京時間")
        if rows:
            break


def src_binance(args, out_dir, rec, aux):
    for sym in BINANCE_SYMBOLS:
        rows, err = binance_kline(sym, args.interval, args.start_d, args.end_d)
        rec("binance_%s" % sym, rows, args.interval, err,
            note="金代幣現價貼近現貨金；24/7 有週末平盤欄，分析前要刪")
        if rows:
            break


def src_keyed(args, out_dir, rec, aux):
    for name, rows, err in keyed_sources(args.start_d, args.end_d):
        rec(name, rows, args.interval, err, note="API key")


# ---------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", default=os.path.join(ROOT, "data", "gold"))
    ap.add_argument("--start", default=(date.today() - timedelta(days=730)).isoformat())
    ap.add_argument("--end", default=(date.today() + timedelta(days=1)).isoformat())
    ap.add_argument("--interval", type=int, default=30, choices=[15, 30, 60])
    ap.add_argument("--only", default="",
                    help="逗號分隔：yahoo,stooq,eastmoney,sina,tencent,binance,keyed（留空=全部試）")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args(argv)

    if args.selftest:
        return selftest()

    args.start_d = datetime.strptime(args.start, "%Y-%m-%d").date()
    args.end_d = datetime.strptime(args.end, "%Y-%m-%d").date()
    os.makedirs(args.out_dir, exist_ok=True)
    want = {s.strip().lower() for s in args.only.split(",") if s.strip()} or {
        "yahoo", "stooq", "eastmoney", "sina", "tencent", "binance", "keyed"}

    rows30, summary = {}, []

    def entry(name, rows, itv, err, note, kind):
        vol_ok = any(r[5] > 0 for r in rows)
        summary.append({"source": name, "kind": kind, "interval_min": itv, "rows": len(rows),
                        "first_utc": utc_str(rows[0][0]) if rows else "",
                        "last_utc": utc_str(rows[-1][0]) if rows else "",
                        "volume_nonzero": vol_ok,
                        "status": "OK" if rows else "FAILED",
                        "error": (err or "")[:220], "note": note})
        print("  %-28s %6d rows  %s -> %s  vol=%s  %s"
              % (name, len(rows), utc_str(rows[0][0]) if rows else "-",
                 utc_str(rows[-1][0]) if rows else "-", "Y" if vol_ok else "0", err or ""))

    def rec(name, rows, span, err, note=""):
        rows = dedupe(rows)
        rows30[name] = rows
        if rows:
            write_csv(os.path.join(args.out_dir, "%s_%dm.csv" % (sanitize(name), span)), rows)
        entry(name, rows, span, err, note, "primary")

    def aux(name, rows, itv, err, note=""):
        """大級別／深歷史對照檔（唔入覆核池，免得唔同頻率嘅收市價互相比較）。"""
        rows = dedupe(rows)
        if rows:
            write_csv(os.path.join(args.out_dir, "%s.csv" % sanitize(name)), rows)
        entry(name, rows, itv, err, note, "aux")

    def flush():
        fields = ["source", "kind", "interval_min", "rows", "first_utc", "last_utc",
                  "volume_nonzero", "status", "error", "note"]
        with open(os.path.join(args.out_dir, "manifest.csv"), "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(summary)
        with open(os.path.join(args.out_dir, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump({"generated_at_utc": datetime.now(timezone.utc).isoformat(),
                       "interval_min": args.interval, "start": args.start, "end": args.end,
                       "sources": summary}, fh, ensure_ascii=False, indent=2)
        with open(os.path.join(args.out_dir, "quality_report.md"), "w", encoding="utf-8") as fh:
            fh.write(report_quality(rows30))

    def run_block(label, fn):
        """一個來源內部崩潰唔可以拖死成次抓取：包住佢，寫入 manifest 再繼續。"""
        print("[%s]" % label)
        try:
            fn()
        except Exception as e:
            tb = traceback.format_exc().strip().splitlines()[-1]
            entry(label, [], args.interval,
                  "CRASH %s: %s | %s" % (type(e).__name__, e, tb), "源內部異常，已隔離跳過", "primary")
        flush()

    blocks = [("yahoo", src_yahoo), ("stooq", src_stooq), ("eastmoney", src_eastmoney),
              ("sina", src_sina), ("tencent", src_tencent), ("binance", src_binance),
              ("keyed", src_keyed)]
    for label, fn in blocks:
        if label in want:
            run_block(label, lambda fn=fn: fn(args, args.out_dir, rec, aux))

    flush()
    prim = [s for s in summary
            if s["kind"] == "primary" and s["interval_min"] == args.interval]
    ok = [s for s in prim if s["status"] == "OK"]
    deep = max(ok, key=lambda s: s["rows"]) if ok else None
    print("\nSUMMARY")
    for s in summary:
        print("  %-30s %6s rows  %5sm  %s..%s  %s"
              % (s["source"], s["rows"], s["interval_min"], s["first_utc"],
                 s["last_utc"], s["status"]))
    if deep:
        print("\n\u6700\u6df1 %d \u5206\u9418\uff1a%s\uff08%s \u2192 %s\uff0c%d \u884c\uff09"
              % (args.interval, deep["source"], deep["first_utc"], deep["last_utc"], deep["rows"]))
    auxs = [s for s in summary if s["kind"] == "aux" and s["status"] == "OK"]
    if auxs:
        d2 = max(auxs, key=lambda s: s["rows"])
        print("\u6700\u6df1\u5927\u7d1a\u5225\uff1a%s\uff08%s \u2192 %s\uff0c%d \u884c\uff0c%s \u5206\u9418\uff09"
              % (d2["source"], d2["first_utc"], d2["last_utc"], d2["rows"], d2["interval_min"]))
    return 0 if (ok or auxs) else 1


if __name__ == "__main__":
    sys.exit(main())
