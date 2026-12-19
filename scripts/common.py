# -*- coding: utf-8 -*-
"""
共用層：HTTP、xlsx 解析、價格取得（Nasdaq 優先，Yahoo 備援）、格式化。

價格源的選擇理由（2026-12-12 實測）
  Nasdaq historical API
    + 穩定、無需 cookie、單檔 0.3–0.5 秒
    - 只有未調整收盤，除息會造成偏差
  Yahoo chart API
    + 有 adjclose，可消除除息偏差
    - 在部分網路環境會 403（本機實測連 SPY 都 403；GitHub runner 實測可用）
  因此 Nasdaq 先試，失敗或不支援時退回 Yahoo；Yahoo 回來的序列標記為 adjclose。

快取
  同一輪 L1 與 L4 都要用價格，用 out/.price_cache.json 避免重複抓取。
  快取鍵含日期，跨日自動失效。
"""
import io
import json
import os
import random
import re
import ssl
import time
import urllib.error
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
# 預設驗證憑證；只有在明確設定 SR_INSECURE_SSL=1 時才關閉（給企業代理／自簽環境用）。
CTX = ssl.create_default_context()
if os.environ.get("SR_INSECURE_SSL", "").strip() == "1":
    CTX.check_hostname = False
    CTX.verify_mode = ssl.CERT_NONE

NASDAQ_URL = ("https://api.nasdaq.com/api/quote/{sym}/historical"
              "?assetclass={ac}&fromdate={start}&limit={limit}&todate={end}")
YAHOO_URL = ("https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
             "?range={rng}&interval=1d&includeAdjustedClose=true")

# 抓一年以上，才能算 200 日均線（Watchlist 需要）
PRICE_START = os.environ.get("PRICE_START", "2024-11-01")

# ---------------------------------------------------------------- 抓價預算（快速失敗）
# L1 要抓 ~640 檔；來源掛掉或限流時，不能讓它把整個 job 拖到 timeout。
# 照 providers.FetchBudget 的思路：單次請求 timeout 隨剩餘預算縮小，
# 全域預算用盡後不再發新請求，呼叫端用已抓到的部分繼續跑。
PRICE_TIMEOUT = float(os.environ.get("PRICE_TIMEOUT", "10"))        # 單次請求秒數
PRICE_TRIES = int(os.environ.get("PRICE_TRIES", "2"))               # 每源每档重試次數
_PRICE_BUDGET_S = float(os.environ.get("PRICE_BUDGET_SECONDS", "600"))  # 全域 ~10 分鐘
_deadline = None
_budget_announced = False


def set_price_budget(seconds=None):
    """L1 抓價前呼叫，開始倒數；不呼叫就沒有全域預算（本機手跑預設不設限）。"""
    global _deadline
    _deadline = time.monotonic() + (seconds if seconds else _PRICE_BUDGET_S)


def _budget_left():
    return None if _deadline is None else _deadline - time.monotonic()

# OHLCV 走勢圖用的旁路資料：symbol -> {date: [open, high, low, close, volume]}
# 只給報告的 K 線彈窗用，不參與任何超額計算；價格口徑仍以收盤序列為準。
_BARS = {}
# 快取裡 OHLC bar 的格式版本：v2 = OHLC 同比例復權（v1 的 open 是 raw、close 是 adjclose，
# 除息股陰陽燭會誤判）。版本升級時舊快取整包失效。
BARS_V = 2


def price_bars():
    return _BARS


def http_get(url, referer=None, timeout=30, tries=4, accept="application/json, text/plain, */*",
             label=None):
    last = None
    for i in range(tries):
        headers = {"User-Agent": UA, "Accept": accept, "Accept-Language": "en-US,en;q=0.9"}
        if referer:
            headers["Referer"] = referer
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (400, 403, 404, 410):
                raise
            last = e
        except Exception as e:
            last = e
        # 重試是可觀察事件：印出「哪隻、第幾次、什麼錯」，卡住時日誌能指名道姓
        who = label or url[:80]
        print(f"  [重試] {who} 第{i + 1}/{tries}次失敗：{type(last).__name__}: {str(last)[:100]}",
              flush=True)
        time.sleep(min(1.5 * (2 ** i), 8) + random.random())
    raise last


# ---------------------------------------------------------------- xlsx
def xlsx_rows(blob):
    z = zipfile.ZipFile(io.BytesIO(blob))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{NS}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{NS}t")))
    sheets = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
    if not sheets:
        raise ValueError("xlsx 內找不到 worksheet")
    root = ET.fromstring(z.read(sheets[0]))
    rows = []
    for row in root.iter(f"{NS}row"):
        cells = {}
        for c in row.findall(f"{NS}c"):
            m = re.match(r"([A-Z]+)", c.get("r", ""))
            idx = 0
            if m:
                for ch in m.group(1):
                    idx = idx * 26 + (ord(ch) - 64)
            t, v = c.get("t"), c.find(f"{NS}v")
            if t == "s" and v is not None and v.text:
                n = int(v.text)
                val = shared[n] if n < len(shared) else ""
            else:
                val = v.text if v is not None else ""
            cells[idx] = val
        if cells:
            rows.append([cells.get(i, "") for i in range(1, max(cells) + 1)])
    return rows


def num(x):
    try:
        v = float(str(x).replace(",", "").replace("$", ""))
        return v
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------- 價格
def _variants(sym):
    """BRK.B 在 Nasdaq 不收、在 Yahoo 要寫成 BRK-B，逐一嘗試。"""
    out = [sym]
    if "." in sym:
        out.append(sym.replace(".", "-"))
        out.append(sym.replace(".", ""))
    return list(dict.fromkeys(out))


def nasdaq_hist(sym, assetclass="stocks", start=None, limit=500, bars_sink=None,
                timeout=None, tries=None):
    start = start or PRICE_START
    end = datetime.now(timezone.utc).date().isoformat()
    url = NASDAQ_URL.format(sym=sym, ac=assetclass, start=start, limit=limit, end=end)
    js = json.loads(http_get(url, referer="https://www.nasdaq.com/", label=f"nasdaq:{sym}",
                             timeout=timeout or PRICE_TIMEOUT, tries=tries or PRICE_TRIES))
    rows = ((js.get("data") or {}).get("tradesTable") or {}).get("rows") or []
    out = {}
    for r in rows:
        try:
            d = datetime.strptime(r["date"], "%m/%d/%Y").date()
            c = float(str(r["close"]).replace("$", "").replace(",", ""))
        except (KeyError, ValueError):
            continue
        out[d] = c
        if bars_sink is not None:
            o, h, l = num(r.get("open")), num(r.get("high")), num(r.get("low"))
            v = num(r.get("volume"))
            bars_sink[d] = [o if o is not None else c, h if h is not None else c,
                            l if l is not None else c, c, v or 0]
    return out


def yahoo_hist(sym, rng="1y", bars_sink=None, timeout=None, tries=None):
    js = json.loads(http_get(YAHOO_URL.format(sym=sym, rng=rng),
                             referer="https://finance.yahoo.com/", label=f"yahoo:{sym}",
                             timeout=timeout or PRICE_TIMEOUT, tries=tries or PRICE_TRIES))
    res = (js.get("chart") or {}).get("result") or []
    if not res:
        return {}
    r0 = res[0]
    ts = r0.get("timestamp") or []
    ind = r0.get("indicators") or {}
    adj = ((ind.get("adjclose") or [{}])[0] or {}).get("adjclose")
    q = (ind.get("quote") or [{}])[0] or {}
    close = q.get("close") or []
    series = adj if adj and any(v is not None for v in adj) else close
    out = {}
    for i, t in enumerate(ts):
        if i < len(series) and series[i] is not None:
            d = datetime.fromtimestamp(t, timezone.utc).date()
            out[d] = float(series[i])
            if bars_sink is not None:
                def at(key, fallback):
                    arr = q.get(key) or []
                    return float(arr[i]) if i < len(arr) and arr[i] is not None else fallback
                # OHLC 必須與 close 用同一個復權因子，不然「raw open vs adj close」
                # 會在除息日誤判陰陽：配息股（如 IBM）歷史區會幾乎全畫成陰燭。
                # 同比例放大不改變 c>=o 的判斷，還原成真實收盤 vs 開盤。
                f = 1.0
                if adj and i < len(adj) and adj[i] is not None:
                    try:
                        cr = float(close[i]) if i < len(close) and close[i] else 0.0
                        if cr > 0:
                            f = float(adj[i]) / cr
                    except (TypeError, ValueError):
                        f = 1.0
                o, h, l = at("open", None), at("high", None), at("low", None)
                base = out[d] / f  # 還原成 raw 收盤，供缺值備用
                bars_sink[d] = [(o if o is not None else base) * f,
                                (h if h is not None else base) * f,
                                (l if l is not None else base) * f,
                                out[d], at("volume", 0)]
    return out


PRICE_PREF = os.environ.get("PRICE_PREF", "nasdaq").strip().lower()


def fetch_price(sym, assetclass="stocks", start=None):
    """回傳 (series, source, adjust)。source 用於報告的方法說明。

    PRICE_PREF=yahoo 時先抓 Yahoo（有 adjclose，可消掉除息偏差），失敗才退回 Nasdaq。
    預設 nasdaq：本機連 Yahoo 常被 403，CI 兩邊都通（CI 由 workflow 設 PRICE_PREF=yahoo）。
    全域預算（set_price_budget）用盡後直接回空序列，不再發請求。
    """
    global _budget_announced
    start = start or PRICE_START
    left = _budget_left()
    if left is not None and left <= 0:
        if not _budget_announced:
            _budget_announced = True
            print(f"  [預算] 抓價全域預算 {_PRICE_BUDGET_S:.0f}s 已用盡，"
                  "後續不再發新請求，用已抓到的部分繼續", flush=True)
        return {}, "budget", None
    # 單次 timeout 隨剩餘預算縮小，避免最後幾档把預算燒光
    to = PRICE_TIMEOUT if left is None else max(3.0, min(PRICE_TIMEOUT, left))

    def _yahoo(cand):
        bars = {}
        s = yahoo_hist(cand.replace(".", "-") if "." in cand else cand, rng="2y",
                       bars_sink=bars, timeout=to)
        return s, bars

    if PRICE_PREF == "yahoo":
        for cand in _variants(sym):
            try:
                s, bars = _yahoo(cand)
                if len(s) >= 2:
                    _BARS[sym] = bars
                    return s, "yahoo", "adjclose"
            except Exception:
                pass
        for cand in _variants(sym):
            bars = {}
            try:
                s = nasdaq_hist(cand, assetclass=assetclass, start=start, bars_sink=bars,
                                timeout=to)
                if len(s) >= 2:
                    _BARS[sym] = bars
                    return s, "nasdaq", "close"
            except Exception:
                pass
        print(f"  [失敗] {sym}：Yahoo 與 Nasdaq 所有來源都拿不到資料", flush=True)
        return {}, "none", None
    for cand in _variants(sym):
        bars = {}
        try:
            s = nasdaq_hist(cand, assetclass=assetclass, start=start, bars_sink=bars,
                            timeout=to)
            if len(s) >= 2:
                _BARS[sym] = bars
                return s, "nasdaq", "close"
        except Exception:
            pass
    for cand in _variants(sym):
        try:
            s, bars = _yahoo(cand)
            if len(s) >= 2:
                _BARS[sym] = bars
                return s, "yahoo", "adjclose"
        except Exception:
            pass
    print(f"  [失敗] {sym}：Nasdaq 與 Yahoo 所有來源都拿不到資料", flush=True)
    return {}, "none", None


def load_price_cache(path, strict_same_day=True):
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            cj = json.load(f)
    except (ValueError, OSError):
        return {}
    if strict_same_day and cj.get("date") != datetime.now(timezone.utc).date().isoformat():
        return {}
    # 起抓日改了（例如為了算 200 日均線往前拉），舊快取深度不足，直接失效
    if cj.get("start") != PRICE_START:
        return {}
    # 快取也存陰陽燭的 OHLC。舊版 bar 的 open 是 raw、close 是 adjclose（會誤判陰陽），
    # 版本不符就整包失效重抓，別把壞 bar 塞回報告。
    if cj.get("bars_v") != BARS_V:
        return {}
    bars = cj.get("bars") or {}
    for s, kv in bars.items():
        _BARS[s] = {date.fromisoformat(k): v for k, v in kv.items()}
    return {s: ({date.fromisoformat(k): v for k, v in kv.items()}, src, adj)
            for s, (kv, src, adj) in cj.get("series", {}).items()}


def save_price_cache(path, prices):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    payload = {"date": datetime.now(timezone.utc).date().isoformat(),
               "start": PRICE_START, "bars_v": BARS_V, "series": {}, "bars": {}}
    for s, (series, src, adj) in prices.items():
        payload["series"][s] = ({k.isoformat(): v for k, v in sorted(series.items())}, src, adj)
        b = _BARS.get(s)
        if b:
            payload["bars"][s] = {k.isoformat(): [round(x, 4) if i < 4 else int(x)
                                                 for i, x in enumerate(v)]
                                  for k, v in sorted(b.items())}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False)


# ---------------------------------------------------------------- 工具
def ret_between(series, d0, d1, max_gap=7):
    """在兩端各取最接近且有值的收盤；超出 max_gap 視為資料不足。"""
    if not series:
        return None
    a = [d for d in series if d <= d0]
    b = [d for d in series if d <= d1]
    if not a or not b:
        return None
    da, db = max(a), max(b)
    if (d0 - da).days > max_gap or (d1 - db).days > max_gap:
        return None
    pa = series[da]
    if not pa:
        return None
    return series[db] / pa - 1.0


def trading_window(dates, n):
    """回傳 (d0, d1)：以最後一天為終點往前 n 個交易日。資料不足回 (None, None)。"""
    ds = sorted(dates)
    if len(ds) <= n:
        return None, None
    return ds[-1 - n], ds[-1]


def fmt_money(v):
    if v is None:
        return "n/a"
    sign = "-" if v < 0 else "+"
    v = abs(v)
    if v >= 1e9:
        return f"{sign}{v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{sign}{v / 1e6:.1f}M"
    return f"{sign}{v / 1e3:.0f}K"


def fmt_pct(v, digits=2, signed=True):
    if v is None:
        return "n/a"
    return f"{v * 100:+.{digits}f}%" if signed else f"{v * 100:.{digits}f}%"


def fmt_bp(v):
    if v is None:
        return "n/a"
    return f"{v:+.0f}"


def today_utc():
    return datetime.now(timezone.utc).date()


def load_universe(path=None):
    """讀 config/universe.json；呼叫端可覆寫路徑。"""
    if path is None:
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        path = os.path.join(here, "config", "universe.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def sma(values, n):
    if len(values) < n:
        return None
    return sum(values[-n:]) / n


def relative_path(series, bench, dates, n=60):
    """相對強弱路徑：把「板塊 / 基準」的累積比值歸一到 0，回傳最後 n 個交易日。"""
    if not dates or n <= 0:
        return []
    start = max(1, len(dates) - n)
    cum_s = cum_b = 1.0
    out = []
    for i in range(start, len(dates)):
        p, d = dates[i - 1], dates[i]
        if p in series and d in series and p in bench and d in bench and series[p] and bench[p]:
            cum_s *= series[d] / series[p]
            cum_b *= bench[d] / bench[p]
        out.append((d, cum_s / cum_b - 1.0))
    return out


def daily_returns(series, dates):
    out = []
    for i in range(1, len(dates)):
        p, d = dates[i - 1], dates[i]
        if p in series and d in series and series[p]:
            out.append(series[d] / series[p] - 1.0)
    return out


def stable_json_write(path, obj):
    """不含時間戳的輸出，供 repo 快照用；同資料重跑不會產生多餘 commit。"""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    drop = ("built_at", "run_at", "elapsed_s", "generated_at")
    def scrub(o):
        if isinstance(o, dict):
            return {k: scrub(v) for k, v in o.items() if k not in drop}
        if isinstance(o, list):
            return [scrub(v) for v in o]
        return o
    with open(path, "w", encoding="utf-8") as f:
        json.dump(scrub(obj), f, ensure_ascii=False, indent=2, sort_keys=True)