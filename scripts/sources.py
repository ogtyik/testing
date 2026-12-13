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
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timedelta, timezone

from common import (http_get, http_text, log, warn, num, read_json, write_json,
                    xlsx_rows, ensure_dir, utc_today, NS)

NASDAQ_SCREENER = ("https://api.nasdaq.com/api/screener/stocks"
                   "?tableonly=true&limit=25&offset=0&download=true")
NASDAQ_HIST = ("https://api.nasdaq.com/api/quote/{sym}/historical"
               "?assetclass=stocks&fromdate={start}&limit=9999&todate={end}")
NASDAQ_HIST_INDEX = ("https://api.nasdaq.com/api/quote/{sym}/historical"
                     "?assetclass=index&fromdate={start}&limit=9999&todate={end}")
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


# ================================================================ 美股全市場
def us_snapshot(min_price=0.0, min_mcap=0.0):
    """回傳 list[dict]：symbol / name / price / pct / mcap / sector / industry。"""
    raw = http_get(NASDAQ_SCREENER, referer="https://www.nasdaq.com/market-activity/stocks/screener",
                   timeout=45)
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
    out = {}
    for m in re.finditer(r'v_hk(\d{5})="([^"]*)"', text):
        code, body = m.group(1), m.group(2)
        f = body.split("~")
        if len(f) < 6:
            continue
        last, prev = num(f[3]), num(f[4])
        if not last or not prev or last <= 0 or prev <= 0:
            continue
        amount = num(f[38]) if len(f) > 38 else None
        if amount is not None and amount < 1e4:   # 單位可能是「萬」，太小就當無效
            amount = amount * 1e4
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
                out.update(_parse_tencent_hk(text))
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


def _tencent_kline(tsym, n=700):
    """騰訊日 K；tsym 需帶市場前綴（hk00700 / sh600519 / sh000001）。

    A 股與港股用不同端點：港股 hkfqkline，A 股 fqkline；用錯端點會回空。
    """
    host = "fqkline" if tsym[:2] in ("sh", "sz") else "hkfqkline"
    url = TENCENT_KLINE_ANY.format(host=host, tsym=tsym, n=n)
    js = json.loads(http_get(url, referer="https://gu.qq.com/",
                             accept="*/*", timeout=25))
    node = ((js.get("data") or {}).get(tsym)) or {}
    rows = node.get("qfqday") or node.get("day") or []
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
                d, _, _, _, _, _, a = yahoo_series(code, "3y")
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
        try:
            if market == "cn":
                d, o, h, l, c, v, _ = tencent_cn_series(sym, bars + 60)
            elif market == "hk":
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