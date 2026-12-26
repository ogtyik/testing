# -*- coding: utf-8 -*-
"""
資料源層。

市場      全市場清單／快照                        歷史日線（主）        歷史日線（備援）
港股      HKEX ListOfSecurities.xlsx + 新浪批次報價   Yahoo chart API     騰訊港股前復權日 K
美股      Nasdaq screener download（含市值、行業）   Yahoo chart API      Nasdaq historical API

為什麼是這個組合
  · 全市場漲跌家數只需要「今收 / 昨收」，用批次報價一次拿完，比逐隻抓 K 線快兩個數量級。
  · 均線寬度需要 200/250 根日線，只對「指數成分 + 流動性前 N」的樣本池抓，
    控制請求量在 1000 檔上下，GitHub runner 5 分鐘內可完成。
  · Yahoo 有調整後收盤（adjclose），除息不會污染均線；Nasdaq／新浪只有原始收盤，作備援。
  · 本機網路常被 Yahoo 403，CI 通常正常；抓不到就降級並在報告標示，不讓整條流水線失敗。

記憶體與體積
  全市場只保留「日期整數 + 復權收盤」兩個平行陣列（每檔約 600 根），
  完整 OHLCV 只留給 6 個指數，payload 不會爆。
"""
import gzip
import json
import os
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from common import (http_get, http_post_json, http_text, log, warn, num, read_json,
                    write_json, xlsx_rows, ensure_dir, utc_today, NS)

NASDAQ_SCREENER = ("https://api.nasdaq.com/api/screener/stocks"
                   "?tableonly=true&limit=25&offset=0&download=true")
TRADINGVIEW_SCAN = "https://scanner.tradingview.com/america/scan"
NASDAQ_HIST = ("https://api.nasdaq.com/api/quote/{sym}/historical"
               "?assetclass=stocks&fromdate={start}&limit=9999&todate={end}")
NASDAQ_HIST_INDEX = ("https://api.nasdaq.com/api/quote/{sym}/historical"
                     "?assetclass=index&fromdate={start}&limit=9999&todate={end}")
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={sid}&cosd={cosd}"
FRED_API = "https://api.stlouisfed.org/fred/series/observations"
YAHOO_CHART = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
               "?range={rng}&interval=1d&includeAdjustedClose=true")
HKEX_LIST = ("https://www.hkex.com.hk/eng/services/trading/securities/"
             "securitieslists/ListOfSecurities.xlsx")
SINA_HK = "http://hq.sinajs.cn/list={syms}"
TENCENT_HK = "http://qt.gtimg.cn/q={syms}"
TENCENT_KLINE = ("https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get"
                 "?param=hk{code},day,,,{n},qfq")
TENCENT_KLINE_ANY = ("https://web.ifzq.gtimg.cn/appstock/app/{host}/get"
                     "?param={tsym},day,,,{n},qfq")
SINA_A_LIST = ("http://vip.stock.finance.sina.com.cn/quotes_service/api/json_v2.php/"
               "Market_Center.getHQNodeData?page={page}&num=100&sort=amount&asc=0&node=hs_a")
TENCENT_A_PREFIX = ("sh", "sz")

YAHOO_GAP = 0.10          # 全域最小請求間隔（秒），避免 429
SKIP_NAME = re.compile(r"(etf|warrant|right(s)?\b|unit(s)?\b|preferred|depositary share|"
                       r"notes? due|\bbond\b|fund\b|acquisition corp)", re.I)
SYMBOL_OK = re.compile(r"^[A-Z][A-Z0-9.\-]{0,7}$")
NAME_CUT = re.compile(
    r"\s*(?:,?\s*(?:Common Stock|Class [A-Z](?:\s+Common Stock)?|Ordinary Shares?|"
    r"American Depositary(?: Shares)?|Depositary Shares?|Sponsored ADR|ADR|"
    r"Preferred Stock|Warrants?|Units?|Rights?)\b.*)$", re.I)


def clean_us_name(name):
    """把 Nasdaq 的長法定名稱收成顯示用短名。"""
    n = NAME_CUT.sub("", str(name or "")).strip(" ,.-")
    n = re.sub(r"\s{2,}", " ", n)
    return n or str(name or "").strip()


# ================================================================ 工具
def ymd_int(d):
    return d.year * 10000 + d.month * 100 + d.day


def int_to_iso(v):
    v = int(v)
    return f"{v // 10000:04d}-{(v // 100) % 100:02d}-{v % 100:02d}"


def dstr(v):
    """日期統一成 'YYYY-MM-DD'：Yahoo 回 int、騰訊回字串，前端只吃字串。"""
    s = str(v).strip()
    if len(s) == 8 and s.isdigit():
        return f"{s[:4]}-{s[4:6]}-{s[6:]}"
    return s[:10]


def hk_yahoo(code):
    """'00700' -> '0700.HK'（Yahoo 用 4 位）。"""
    try:
        n = int(str(code).strip())
    except (TypeError, ValueError):
        return None
    if n <= 0 or n >= 80000:
        return None
    return f"{n:04d}.HK"


def hk_sina(code):
    return "hk" + str(code).strip().zfill(5)


def cn_yahoo(code):
    """'sh600519' -> '600519.SS'、'sz000001' -> '000001.SZ'；認不出就回 None。

    Yahoo 對 A 股個股與場內 ETF 都有日線（指數 000001.SS 已驗證可用）。
    走 Yahoo 可以避開騰訊對同一 IP 的 K 線限流，兩邊互為備援。
    """
    s = str(code or "").strip().lower()
    if len(s) != 8:
        return None
    body, tail = s[2:], s[:2]
    if not body.isdigit():
        return None
    if tail == "sh":
        return f"{body}.SS"
    if tail == "sz":
        return f"{body}.SZ"
    return None


# ================================================================ 美股全市場
def us_snapshot(min_price=0.0, min_mcap=0.0):
    """回傳 list[dict]：symbol / name / price / pct / mcap / sector / industry。"""
    # download=true 是全市場大表，偶爾會慢到 45 秒都讀不完（2026-12-18 CI 實測
    # 4×45 秒全部 read timeout）。拉長單次超時、減少重試次數；真掛了由
    # run_all.build_us 降級走 us_core_snapshot，不在這裡硬撐。
    raw = http_get(NASDAQ_SCREENER, referer="https://www.nasdaq.com/market-activity/stocks/screener",
                   timeout=75, tries=3)
    js = json.loads(raw)
    rows = ((js.get("data") or {}).get("rows")) or []
    if not rows:
        raise ValueError("Nasdaq screener 回傳 0 筆")
    out, seen = [], set()
    for r in rows:
        sym = str(r.get("symbol") or "").strip().upper()
        if not sym or not SYMBOL_OK.match(sym) or sym in seen:
            continue
        name = str(r.get("name") or "").strip()
        if SKIP_NAME.search(name):
            continue
        price = num(r.get("lastsale"))
        mcap = num(r.get("marketCap"))
        if price is None or price < max(min_price, 1.0):
            continue
        if mcap is not None and mcap < min_mcap:
            continue
        seen.add(sym)
        out.append({
            "symbol": sym,
            "name": clean_us_name(name) or sym,
            "price": price,
            "pct": num(r.get("pctchange")),
            "mcap": mcap or 0.0,
            "sector": (str(r.get("sector") or "").strip() or "未分類"),
            "industry": str(r.get("industry") or "").strip(),
        })
    return out


def us_snapshot_tv(min_price=0.0, min_mcap=0.0):
    """TradingView 全美股掃描——Nasdaq screener 掛掉時的第二順位。

    一次 POST 拿全市場（原始表含 NASDAQ/NYSE/AMEX/OTC 約 1.4 萬檔，
    OTC 外資普通股會剔掉，只留美股挂牌；2026-12-18 實測耗時 15 秒上下），
    回傳結構與 us_snapshot 同構。兩個欄位口徑已實測驗證：
    change 欄是當日漲幅百分比（與騰訊行情交叉核對過），type 欄用來剔
    fund(ETF)／dr(存託憑證)。
    """
    payload = {
        "filter": [{"left": "market_cap_basic", "operation": "greater", "right": 0}],
        "options": {"lang": "en"},
        "markets": ["america"],
        # 欄位順序要與回傳 d 陣列一一對應，不可更動
        "columns": ["description", "name", "market_cap_basic", "sector",
                    "close", "type", "change"],
        "sort": {"sortBy": "market_cap_basic", "sortOrder": "desc"},
        "range": [0, 15000],
    }
    raw = http_post_json(TRADINGVIEW_SCAN, payload,
                         referer="https://www.tradingview.com/",
                         extra_headers={"Origin": "https://www.tradingview.com"},
                         timeout=60, tries=3)
    js = json.loads(raw)
    rows = js.get("data") or []
    if not rows:
        raise ValueError("TradingView scanner 回傳 0 筆")
    out, seen = [], set()
    for item in rows:
        d = item.get("d") or []
        if len(d) < 7:
            continue
        s = str(item.get("s") or "")
        # 只取 NASDAQ/NYSE/AMEX：america 掃描混進 7000+ 檔 OTC 股（2026-12-19
        # 實測佔全表一半、市值前 800 的四成，多是 ASMLF/NSRGF 這類在外國
        # 普通股），剔掉才與主源的「美股挂牌」覆蓋一致。
        if ":" not in s:
            continue
        exch, sym = s.split(":", 1)
        sym = sym.strip().upper()
        if exch.strip().upper() not in ("NASDAQ", "NYSE", "AMEX"):
            continue
        if not sym or not SYMBOL_OK.match(sym) or sym in seen:
            continue
        if str(d[5] or "").strip().lower() != "stock":  # 剔 fund(ETF)／dr(存託憑證)
            continue
        name = str(d[0] or "").strip() or str(d[1] or "").strip()
        if SKIP_NAME.search(name):
            continue
        price = num(d[4])
        mcap = num(d[2])
        if price is None or price < max(min_price, 1.0):
            continue
        if mcap is not None and mcap < min_mcap:
            continue
        seen.add(sym)
        out.append({
            "symbol": sym,
            "name": clean_us_name(name) or sym,
            "price": price,
            "pct": num(d[6]),
            "mcap": mcap or 0.0,
            "sector": (str(d[3] or "").strip() or "未分類"),
            "industry": "",
        })
    return out


def us_core_snapshot(symbols):
    """Screener 備援：對保底權值名單逐檔抓 Yahoo 日線，取最後兩根算當日漲跌。

    只保證「美股有可用數字」，不保證全市場覆蓋：市值與行業拿不到，
    報告的 sector_note 會標明本輪為降級。
    Yahoo 在 CI runner 上通常可用（本機常被 403，那里就讓它降級失敗）。
    """
    out = []
    for sym in symbols:
        try:
            ds, _, _, _, c, _, a = yahoo_series(yahoo_us_symbol(sym), "1mo")
        except Exception as e:  # noqa: BLE001
            warn(f"美股備援 {sym} 抓取失敗：{e}")
            continue
        closes = [x for x in (a or c) if x is not None]
        if len(closes) < 2 or not closes[-2]:
            continue
        last, prev = closes[-1], closes[-2]
        out.append({
            "symbol": str(sym).strip().upper(),
            "name": str(sym).strip().upper(),
            "price": round(last, 4),
            "pct": round((last / prev - 1) * 100, 2),
            "mcap": 0.0,
            "sector": "未分類",
            "industry": "",
        })
    return out


# ================================================================ 港股清單／快照
def hk_listing():
    """HKEX 證券清單 → list[dict(code, name)]，只留股本證券。"""
    blob = http_get(HKEX_LIST, referer="https://www.hkex.com.hk/",
                    accept="*/*", timeout=60)
    rows = xlsx_rows(blob)
    head_i, cols = None, {}
    want = {"stock code": "code", "name of stock": "name",
            "category": "cat", "sub-category": "sub"}
    for i, row in enumerate(rows[:25]):
        lowered = {str(c).strip().lower(): j for j, c in enumerate(row) if str(c).strip()}
        if "stock code" in lowered:
            head_i = i
            for k, j in lowered.items():
                if k in want:
                    cols[want[k]] = j
            break
    if head_i is None or "code" not in cols:
        raise ValueError("HKEX 清單格式改變，找不到 Stock Code 欄")

    out, seen = [], set()
    for row in rows[head_i + 1:]:
        code = str(row[cols["code"]] if cols["code"] < len(row) else "").strip()
        if not code.isdigit() or len(code) > 5:
            continue
        code = code.zfill(5)
        if code in seen or int(code) >= 80000:
            continue
        cat = str(row[cols["cat"]] if "cat" in cols and cols["cat"] < len(row) else "").lower()
        if "equity" not in cat:
            continue
        name = str(row[cols["name"]] if "name" in cols and cols["name"] < len(row) else "").strip()
        seen.add(code)
        out.append({"code": code, "name": name or code})
    if not out:
        raise ValueError("HKEX 清單解析後 0 筆")
    return out


def _parse_sina_hk(text):
    out = {}
    for m in re.finditer(r'hq_str_rt_hk(\d{5})="([^"]*)"', text):
        code, body = m.group(1), m.group(2)
        f = body.split(",")
        if len(f) < 9:
            continue
        last, prev = num(f[6]), num(f[3])
        if not last or not prev or last <= 0 or prev <= 0:
            continue
        out[code] = {
            "name": f[1] or code,
            "last": last,
            "prev": prev,
            "pct": (last / prev - 1.0) * 100.0,
            "amount": num(f[11]) if len(f) > 11 else None,
        }
    return out


def _parse_tencent_hk(text):
    """騰訊港股快照。實測欄位：f[36] 成交量（股）、f[37] 成交額（港元，非萬元）。

    早期版本讀 f[38]（那個位置是 0），導致備援路徑每檔成交額都是 0、
    被 min_amount 全部剔掉，只剩 core 保底名單。這裡以 f[37] 為準，不做單位換算。
    """
    out = {}
    for m in re.finditer(r'v_hk(\d{5})="([^"]*)"', text):
        code, body = m.group(1), m.group(2)
        f = body.split("~")
        if len(f) < 6:
            continue
        last, prev = num(f[3]), num(f[4])
        if not last or not prev or last <= 0 or prev <= 0:
            continue
        amount = num(f[37]) if len(f) > 37 else None
        out[code] = {"name": f[1] or code, "last": last, "prev": prev,
                     "pct": (last / prev - 1.0) * 100.0, "amount": amount}
    return out


def hk_snapshot(codes, chunk=60):
    """批次取港股今收／昨收／成交額。新浪為主，騰訊備援。"""
    codes = [c for c in dict.fromkeys(codes) if c]
    out, failed = {}, []
    for i in range(0, len(codes), chunk):
        part = codes[i:i + chunk]
        syms = ",".join("rt_hk" + c for c in part)
        try:
            text = http_get(SINA_HK.format(syms=syms),
                            referer="https://finance.sina.com.cn/",
                            accept="*/*", min_gap=0.08, timeout=20).decode("gbk", "ignore")
            got = _parse_sina_hk(text)
        except Exception:
            got = {}
        out.update(got)
        failed.extend([c for c in part if c not in got])

    if failed:
        log(f"新浪港股快照缺 {len(failed)} 檔，改用騰訊補")
        for i in range(0, len(failed), chunk):
            part = failed[i:i + chunk]
            syms = ",".join("hk" + c for c in part)
            try:
                text = http_get(TENCENT_HK.format(syms=syms), accept="*/*",
                                min_gap=0.08, timeout=20).decode("gbk", "ignore")
                got = _parse_tencent_hk(text)
                if got and not any((v.get("amount") or 0) > 0 for v in got.values()):
                    warn("騰訊港股快照成交額全為 0，欄位可能又改了（目前取 f[37]）")
                out.update(got)
            except Exception as e:  # noqa: BLE001
                warn(f"騰訊港股備援失敗：{e}")
                break
    return out


# ================================================================ 歷史日線
def yahoo_series(sym, rng="3y"):
    """回傳 (dates[int], open[], high[], low[], close[], volume[], adjclose[])。"""
    url = YAHOO_CHART.format(sym=sym.replace("^", "%5E"), rng=rng)
    js = json.loads(http_get(url, referer="https://finance.yahoo.com/",
                             min_gap=YAHOO_GAP, timeout=25))
    res = (js.get("chart") or {}).get("result") or []
    if not res:
        raise ValueError(f"{sym}: Yahoo 無資料")
    r0 = res[0]
    ts = r0.get("timestamp") or []
    ind = r0.get("indicators") or {}
    q = (ind.get("quote") or [{}])[0] or {}
    adj = ((ind.get("adjclose") or [{}])[0] or {}).get("adjclose") or []
    off = ((r0.get("meta") or {}).get("gmtoffset")) or 0
    o, h, l, c, v = (q.get(k) or [] for k in ("open", "high", "low", "close", "volume"))

    ds, O, H, L, C, V, A = [], [], [], [], [], [], []
    for i, t in enumerate(ts):
        if i >= len(c) or c[i] is None:
            continue
        d = datetime.fromtimestamp(t + off, timezone.utc).date()
        ds.append(ymd_int(d))
        O.append(round(o[i], 4) if i < len(o) and o[i] is not None else round(c[i], 4))
        H.append(round(h[i], 4) if i < len(h) and h[i] is not None else round(c[i], 4))
        L.append(round(l[i], 4) if i < len(l) and l[i] is not None else round(c[i], 4))
        C.append(round(c[i], 4))
        V.append(int(v[i]) if i < len(v) and v[i] is not None else 0)
        ac = adj[i] if i < len(adj) and adj[i] is not None else c[i]
        A.append(round(ac, 4))
    if len(ds) < 2:
        raise ValueError(f"{sym}: Yahoo 有效 bars 不足")
    return ds, O, H, L, C, V, A


def yahoo_us_symbol(sym):
    """美股 Yahoo 符號正規化：Yahoo 特股用連字號（BRK-A），
    清單與 Nasdaq API 用點號（BRK.A），點號格式在 Yahoo 永遠 404。"""
    return str(sym).strip().upper().replace(".", "-")


def nasdaq_series(sym, years=3, assetclass="stocks"):
    end = utc_today()
    start = end - timedelta(days=365 * years)
    url = NASDAQ_HIST.format(sym=sym, start=start.isoformat(), end=end.isoformat())
    if assetclass != "stocks":
        url = url.replace("assetclass=stocks", f"assetclass={assetclass}")
    js = json.loads(http_get(url, referer="https://www.nasdaq.com/", timeout=30))
    rows = ((js.get("data") or {}).get("tradesTable") or {}).get("rows") or []
    ds, O, H, L, C, V = [], [], [], [], [], []
    clean = lambda x: num(str(x or "").replace(",", ""))  # noqa: E731
    for r in rows:
        try:
            d = datetime.strptime(r["date"], "%m/%d/%Y").date()
            c = clean(r.get("close"))
            if c is None:
                continue
        except (KeyError, ValueError):
            continue
        ds.append(ymd_int(d))
        O.append(clean(r.get("open")) or c)
        H.append(clean(r.get("high")) or c)
        L.append(clean(r.get("low")) or c)
        C.append(c)
        V.append(int(clean(r.get("volume")) or 0))
    if len(ds) < 2:
        raise ValueError(f"{sym}: Nasdaq 有效 bars 不足")
    order = sorted(range(len(ds)), key=lambda i: ds[i])
    pick = lambda arr: [round(arr[i], 4) for i in order]  # noqa: E731
    return ([ds[i] for i in order], pick(O), pick(H), pick(L), pick(C), pick(V), pick(C))


_TX_LOCK = threading.Lock()
_TX_LAST = [0.0]
_TX_FAILS = [0]
_TX_TRIPS = [0]
_TX_DEAD = [False]
_CN_YAHOO_LOCK = threading.Lock()
_CN_YAHOO_OK = [None]
TX_MIN_INTERVAL = float(os.environ.get("TX_MIN_INTERVAL", "0.35"))  # 兩次騰訊請求的最小間隔
TX_BREAK_AFTER = int(os.environ.get("TX_BREAK_AFTER", "8"))          # 連續失敗幾次開始降溫
TX_BREAK_SLEEP = float(os.environ.get("TX_BREAK_SLEEP", "45"))       # 降溫秒數


def _tx_throttle():
    if _TX_DEAD[0]:
        raise ValueError("騰訊本輪已停用（疑似限流）")
    with _TX_LOCK:
        gap = TX_MIN_INTERVAL - (time.time() - _TX_LAST[0])
        if gap > 0:
            time.sleep(gap)
        _TX_LAST[0] = time.time()


def _tx_ok():
    with _TX_LOCK:
        _TX_FAILS[0] = 0


def _tx_failed(tsym=""):
    """連續失敗達門檻就整批暫停一下：限流通常幾十秒就恢復，硬打只會更久。

    連續兩輪降溫都沒有一次成功，就判定這個 IP 已被封，本輪直接停用騰訊，
    免得白白把整個 job 的時間燒在重試上（曾在 GitHub 上吃掉 12 分鐘）。
    """
    trips = 0
    with _TX_LOCK:
        if _TX_DEAD[0]:
            return
        _TX_FAILS[0] += 1
        n = _TX_FAILS[0]
        if n >= TX_BREAK_AFTER:
            _TX_FAILS[0] = 0
            _TX_TRIPS[0] += 1
            trips = _TX_TRIPS[0]
    if n >= TX_BREAK_AFTER:
        if trips >= 2:
            _TX_DEAD[0] = True
            warn(f"騰訊連續 {trips} 輪降溫仍抓不到（{tsym}），本輪停用騰訊")
            return
        warn(f"騰訊連續 {n} 次抓不到（{tsym}），暫停 {TX_BREAK_SLEEP:.0f}s 降溫")
        time.sleep(TX_BREAK_SLEEP)


def _tencent_kline(tsym, n=700):
    """騰訊日 K；tsym 需帶市場前綴（hk00700 / sh600519 / sh000001）。

    A 股與港股用不同端點：港股 hkfqkline，A 股 fqkline；用錯端點會回空。
    同一個 IP 短時間打太多次會被限流（回空或 5xx），所以全域節流 + 連續失敗降溫。
    """
    host = "fqkline" if tsym[:2] in ("sh", "sz") else "hkfqkline"
    url = TENCENT_KLINE_ANY.format(host=host, tsym=tsym, n=n)
    _tx_throttle()
    try:
        js = json.loads(http_get(url, referer="https://gu.qq.com/",
                                 accept="*/*", timeout=25))
    except Exception:
        _tx_failed(tsym)
        raise
    node = ((js.get("data") or {}).get(tsym)) or {}
    rows = node.get("qfqday") or node.get("day") or []
    if not rows:
        _tx_failed(tsym)
        raise ValueError(f"{tsym}: 騰訊回空（可能被限流）")
    _tx_ok()
    ds, O, H, L, C, V = [], [], [], [], [], []
    for r in rows:
        try:
            day = str(r[0])[:10]
            o, c, h, l, v = num(r[1]), num(r[2]), num(r[3]), num(r[4]), num(r[5])
            if len(day) != 10 or c is None:
                continue
        except (IndexError, TypeError):
            continue
        ds.append(ymd_int(datetime.strptime(day, "%Y-%m-%d").date()))
        O.append(o or c)
        C.append(c)
        H.append(h or c)
        L.append(l or c)
        V.append(int(v or 0))
    if len(ds) < 2:
        raise ValueError(f"{tsym}: 騰訊 K 線不足")
    order = sorted(range(len(ds)), key=lambda i: ds[i])
    pick = lambda arr: [round(arr[i], 4) for i in order]  # noqa: E731
    return ([ds[i] for i in order], pick(O), pick(H), pick(L), pick(C), pick(V))


def tencent_hk_series(code, n=700):
    """騰訊港股前復權日 K；欄位順序 date, open, close, high, low, volume。"""
    d, o, h, l, c, v = _tencent_kline("hk" + str(code).zfill(5), n)
    return d, o, h, l, c, v, c


def tencent_index_series(tsym, n=700):
    """騰訊指數日 K，tsym 如 hkHSI / hkHSCEI / hkHSTECH / sh000001。"""
    d, o, h, l, c, v = _tencent_kline(tsym, n)
    return d, o, h, l, c, v, c


def tencent_cn_series(sym, n=700):
    """騰訊 A 股前復權日 K；sym 需帶 sh／sz 前綴（sh600000）。"""
    d, o, h, l, c, v = _tencent_kline(sym, n)
    return d, o, h, l, c, v, c


def cn_listing(max_pages=80):
    """新浪 A 股全市場快照（按成交額排序分頁），回傳 list[dict]。

    欄位：symbol(sh600000) / code / name / price / prev / pct / amount(元) / mcap(元)
    """
    out, seen = [], set()
    for page in range(1, max_pages + 1):
        try:
            js = json.loads(http_get(SINA_A_LIST.format(page=page),
                                     referer="https://finance.sina.com.cn/",
                                     accept="*/*", timeout=25))
        except Exception as e:  # noqa: BLE001
            warn(f"新浪 A 股第 {page} 頁失敗（{e}）")
            break
        if not js:
            break
        for r in js:
            sym = str(r.get("symbol") or "").strip()
            name = str(r.get("name") or "").strip()
            if not sym or sym in seen or not sym.startswith(TENCENT_A_PREFIX):
                continue
            if "ST" in name.upper() or "退" in name:
                continue
            price, prev = num(r.get("trade")), num(r.get("settlement"))
            if not price or not prev:
                continue
            seen.add(sym)
            out.append({
                "symbol": sym,
                "code": str(r.get("code") or sym[2:]),
                "name": name or sym,
                "price": price,
                "prev": prev,
                "pct": num(r.get("changepercent")),
                "amount": num(r.get("amount")) or 0.0,
                "mcap": (num(r.get("mktcap")) or 0.0) * 1e4,
            })
        if len(js) < 100:
            break
    if not out:
        raise ValueError("新浪 A 股清單回傳 0 筆")
    return out


def cn_yahoo_ok():
    """A 股能不能走 Yahoo？只探一次，之後記住結果。

    本機（含國內雲主機）Yahoo 一律 403，逐檔試只會白白多花幾分鐘；
    探測失敗就整批直接走騰訊，GitHub runner 上正常時才用 Yahoo 分散負載。
    """
    if _CN_YAHOO_OK[0] is not None:
        return _CN_YAHOO_OK[0]
    with _CN_YAHOO_LOCK:
        if _CN_YAHOO_OK[0] is not None:
            return _CN_YAHOO_OK[0]
        ok = False
        for probe in ("600519.SS", "000001.SZ"):
            try:
                d, *_ = yahoo_series(probe, "3y")
                if len(d) >= 120:
                    ok = True
                    break
            except Exception:  # noqa: BLE001
                continue
        _CN_YAHOO_OK[0] = ok
        if not ok:
            warn("Yahoo 對 A 股不可用（多半是本機 403），A 股全部改走騰訊")
        return ok


def nasdaq_index_series(sym, rng="4y"):
    """Nasdaq 指數歷史（assetclass=index）；實測只涵蓋 NDX / COMP 這類代碼。"""
    days = 365 * int(str(rng).rstrip("y") or 4)
    start = (utc_today() - timedelta(days=days)).isoformat()
    end = utc_today().isoformat()
    url = NASDAQ_HIST_INDEX.format(sym=sym, start=start, end=end)
    js = json.loads(http_get(url, referer="https://www.nasdaq.com/",
                             accept="*/*", timeout=30))
    rows = (((js.get("data") or {}).get("tradesTable") or {}).get("rows")) or []
    ds, O, H, L, C, V = [], [], [], [], [], []
    for r in rows:
        try:
            day = str(r.get("date") or "")
            date = datetime.strptime(day, "%m/%d/%Y").date() if "/" in day \
                else datetime.strptime(day, "%m-%d-%Y").date()
            c = num(str(r.get("close", "")).replace(",", ""))
            o = num(str(r.get("open", "")).replace(",", ""))
            h = num(str(r.get("high", "")).replace(",", ""))
            l = num(str(r.get("low", "")).replace(",", ""))
            v = num(str(r.get("volume", "")).replace(",", ""))
        except (ValueError, TypeError):
            continue
        if c is None:
            continue
        ds.append(ymd_int(date))
        O.append(o or c)
        H.append(h or c)
        L.append(l or c)
        C.append(c)
        V.append(int(v or 0))
    if len(ds) < 30:
        raise ValueError(f"{sym}: Nasdaq 指數有效 bars 不足")
    order = sorted(range(len(ds)), key=lambda i: ds[i])
    pick = lambda arr: [round(arr[i], 4) for i in order]  # noqa: E731
    return ([ds[i] for i in order], pick(O), pick(H), pick(L), pick(C), pick(V), pick(C))


# ================================================================ FRED（信用利差等總體序列）
def fred_series(sid, cosd=None):
    """FRED 免費 CSV（無需 API key）→ (dates[ISO str], values[float])。

    缺失值在 CSV 裡是 '.'，直接略過；cosd 為起始日期，做增量合併用。
    美股信用面板目前只用到 BAMLH0A3HYC（ICE BofA US CCC & Below High Yield OAS）。
    """
    url = FRED_CSV.format(sid=sid, cosd=cosd or "1900-01-01")
    text = http_text(url, accept="text/csv,*/*", timeout=30, tries=3)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if len(lines) < 2:
        raise ValueError(f"FRED {sid}: 回傳 0 筆")
    ds, vals = [], []
    for ln in lines[1:]:
        f = ln.split(",")
        if len(f) < 2:
            continue
        v = num(f[1])
        if v is None:
            continue
        ds.append(f[0].strip())
        vals.append(round(v, 4))
    if len(ds) < 2:
        raise ValueError(f"FRED {sid}: 有效觀測值不足")
    return ds, vals


def fred_api_series(sid, api_key, cosd=None):
    """FRED API JSON（需 api_key）→ (dates[ISO str], values[float], 單位 %)。

    與免 key 的 fredgraph.csv 走不同主機（api.stlouisfed.org），作為主源；
    缺失值在 JSON 裡是 '.'，略過。cosd 為起始日期，增量合用。
    """
    if not api_key:
        raise ValueError("FRED_API_KEY 未設定")
    start = cosd or "1900-01-01"
    url = (FRED_API + f"?series_id={sid}&api_key={api_key}&file_type=json"
           f"&observation_start={start}&sort_order=asc")
    js = json.loads(http_get(url, accept="application/json,*/*", timeout=30, tries=3))
    obs = js.get("observations") or []
    ds, vals = [], []
    for o in obs:
        v = num(o.get("value"))
        if v is None:
            continue
        ds.append(str(o.get("date")).strip())
        vals.append(round(v, 4))
    if len(ds) < 2:
        raise ValueError(f"FRED API {sid}: 有效觀測值不足")
    return ds, vals


DOLLARLIQUIDITY_SERIES = "https://dollarliquidity.com/api/series/{slug}?days={days}"


def dollarliquidity_series(slug, days=1095):
    """免費鏡像站（上游 FRED）JSON → (dates[ISO], values[%])。

    回傳 `data: [{date, value(bps), zScore}]`；值是基點，這裡換成百分點（÷100），
    與 FRED OAS 口徑一致。只作 FRED 連不通時的備援，序列為整體高收益 OAS，
    不是 CCC 分檔；深度約 3 年。
    """
    url = DOLLARLIQUIDITY_SERIES.format(slug=slug, days=days)
    js = json.loads(http_text(url, referer="https://dollarliquidity.com/",
                             accept="application/json,*/*", timeout=20, tries=2))
    rows = js.get("data") or []
    ds, vals = [], []
    for r in rows:
        v = num(r.get("value"))
        if v is None:
            continue
        ds.append(str(r["date"]).strip())
        vals.append(round(v / 100, 4))
    if len(ds) < 2:
        raise ValueError(f"mirror {slug}: 有效觀測值不足")
    return ds, vals


# ================================================================ 抓取器（含快取／併發）
class Fetcher:
    def __init__(self, workers=5, cache_path=None, use_cache=True, trim=620):
        self.workers = max(1, int(workers))
        self.trim = trim
        self.cache_path = cache_path
        self.use_cache = use_cache and bool(cache_path)
        self._lock = threading.Lock()
        self.stats = {"yahoo": 0, "nasdaq": 0, "tencent": 0, "cache": 0, "fail": 0}
        self.failures = []
        self.notes = []
        self._cache = {}
        if self.use_cache:
            self._load_cache()

    # ------------------------------------------------ 快取
    def _load_cache(self):
        try:
            with gzip.open(self.cache_path, "rt", encoding="utf-8") as f:
                blob = json.load(f)
        except (OSError, ValueError):
            return
        if blob.get("date") != utc_today().isoformat():
            return
        self._cache = blob.get("items") or {}
        log(f"讀取當日快取 {len(self._cache)} 档")

    def _save_cache(self):
        if not self.use_cache or not self._cache:
            return
        ensure_dir(os.path.dirname(self.cache_path))
        try:
            with gzip.open(self.cache_path, "wt", encoding="utf-8", compresslevel=5) as f:
                json.dump({"date": utc_today().isoformat(), "items": self._cache}, f)
        except OSError as e:  # noqa: BLE001
            warn(f"快取寫入失敗：{e}")

    # ------------------------------------------------ 單檔
    def closes(self, key, market, code):
        """回傳 (dates[int], adjclose[])，失敗回 (None, None)。"""
        if key in self._cache:
            it = self._cache[key]
            if it.get("d"):
                with self._lock:
                    self.stats["cache"] += 1
                return it["d"], it["c"]
        ds = cs = None
        src = None
        errors = []

        if market == "us":
            try:
                # Yahoo 特股符號用連字號（BRK-A），點號格式（BRK.A）會 404，先正規化。
                d, _, _, _, _, _, a = yahoo_series(yahoo_us_symbol(code), "3y")
                ds, cs, src = d, a, "yahoo"
            except Exception as e:  # noqa: BLE001
                errors.append(f"yahoo:{e}")
            if ds is None:
                try:
                    d, _, _, _, c, _, _ = nasdaq_series(code, 3)
                    ds, cs, src = d, c, "nasdaq"
                except Exception as e:  # noqa: BLE001
                    errors.append(f"nasdaq:{e}")
        elif market == "cn":
            ys = cn_yahoo(code) if cn_yahoo_ok() else None
            if ys:
                try:
                    d, _, _, _, _, _, a = yahoo_series(ys, "3y")
                    if len(d) >= 120:
                        ds, cs, src = d, a, "yahoo"
                except Exception as e:  # noqa: BLE001
                    errors.append(f"yahoo:{e}")
            if ds is None:
                try:
                    d, _, _, _, c, _, _ = tencent_cn_series(code, 700)
                    ds, cs, src = d, c, "tencent"
                except Exception as e:  # noqa: BLE001
                    errors.append(f"tx:{e}")
        else:  # hk
            ys = hk_yahoo(code)
            if ys:
                try:
                    d, _, _, _, _, _, a = yahoo_series(ys, "3y")
                    ds, cs, src = d, a, "yahoo"
                except Exception as e:  # noqa: BLE001
                    errors.append(f"yahoo:{e}")
            if ds is None:
                try:
                    d, _, _, _, c, _, _ = tencent_hk_series(code, 700)
                    ds, cs, src = d, c, "tencent"
                except Exception as e:  # noqa: BLE001
                    errors.append(f"tx:{e}")

        if ds is None or len(ds) < 30:
            if ds is not None:
                # 源正常回傳但歷史太短（新掛牌等）：把原因記下來，
                # 否則警告訊息冒號後是空的，看不出被剔除的原因。
                errors.append(f"{src}: 僅 {len(ds)} 根日線，少於 30 根門檻")
            with self._lock:
                self.stats["fail"] += 1
                self.failures.append({"key": key, "err": "; ".join(errors)[:180]})
            return None, None

        ds, cs = ds[-self.trim:], cs[-self.trim:]
        with self._lock:
            self.stats[src] = self.stats.get(src, 0) + 1
            self._cache[key] = {"d": ds, "c": cs, "s": src}
        return ds, cs

    def candles(self, sym, fallbacks=None):
        """指數用完整 OHLCV。fallbacks 形式：["hk:hkHSI", "idx:NDX", "etf:SPY"]"""
        def pack(t):
            d, o, h, l, c, v = t[0], t[1], t[2], t[3], t[4], t[5]
            return {"d": d, "o": o, "h": h, "l": l, "c": c, "v": v}

        try:
            d, o, h, l, c, v, _ = yahoo_series(sym, "4y")
            return {"d": d, "o": o, "h": h, "l": l, "c": c, "v": v,
                    "proxy": None}, "yahoo"
        except Exception as e:  # noqa: BLE001
            warn(f"指數 {sym} 走 Yahoo 失敗（{e}），試備援")

        for fb in (fallbacks or []):
            kind, _, target = str(fb).partition(":")
            try:
                if kind in ("hk", "tx"):
                    cd = pack(tencent_index_series(target, 700))
                    return {**cd, "proxy": None}, "tencent"
                if kind == "idx":
                    cd = pack(nasdaq_index_series(target))
                    return {**cd, "proxy": None}, "nasdaq-index"
                if kind == "etf":
                    cd = pack(nasdaq_series(target, 4, "etf"))
                    return {**cd, "proxy": f"{target} ETF 代理"}, "nasdaq-etf"
            except Exception as e:  # noqa: BLE001
                warn(f"指數 {sym} 備援 {fb} 失敗：{e}")
        return None, None

    def detail(self, market, sym, bars=180):
        """單檔完整 OHLCV，只給彈窗 K 線圖用；失敗回 None。"""
        d = o = h = l = c = v = None
        if market == "cn":
            ys = cn_yahoo(sym) if cn_yahoo_ok() else None
            if ys:
                try:
                    d, o, h, l, c, v, _ = yahoo_series(ys, "2y")
                except Exception:  # noqa: BLE001
                    d = None
            if d is None or len(d) < bars * 0.5:
                try:
                    d, o, h, l, c, v, _ = tencent_cn_series(sym, bars + 60)
                except Exception:  # noqa: BLE001
                    return None
        else:
            try:
                if market == "hk":
                    d, o, h, l, c, v, _ = tencent_hk_series(sym, bars + 60)
                else:
                    d, o, h, l, c, v, _ = yahoo_series(sym, "2y")
            except Exception:  # noqa: BLE001
                if market != "us":
                    return None
                try:
                    d, o, h, l, c, v, _ = nasdaq_series(sym, 2)
                except Exception:  # noqa: BLE001
                    return None
        keep = min(bars, len(d))
        if keep < 20:
            return None
        return {"d": [dstr(x) for x in d[-keep:]], "o": o[-keep:], "h": h[-keep:],
                "l": l[-keep:], "c": c[-keep:], "v": v[-keep:]}

    # ------------------------------------------------ 批量
    def many(self, items, label=""):
        """items: list[(key, market, code)] → dict[key] = (dates, closes)"""
        out = {}
        total = len(items)
        if not total:
            return out
        done = [0]

        def task(it):
            key, market, code = it
            ds, cs = self.closes(key, market, code)
            return key, ds, cs

        with ThreadPoolExecutor(max_workers=self.workers) as ex:
            futs = [ex.submit(task, it) for it in items]
            for fu in as_completed(futs):
                key, ds, cs = fu.result()
                if ds:
                    out[key] = (ds, cs)
                with self._lock:
                    done[0] += 1
                    if done[0] % 100 == 0 or done[0] == total:
                        log(f"  {label} {done[0]}/{total} 檔完成"
                            f"（成功 {len(out)}，失敗 {self.stats['fail']}）")
        self._save_cache()
        return out

    def summary(self):
        return dict(self.stats)