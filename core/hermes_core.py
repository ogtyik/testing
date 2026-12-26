"""hermes_core（港股版）— hk-all-scanner 共用股票池 / 抓數 / 流動性 / 復權 / 切片層。

與美股版的差異（港版契約，所有 scanners/* 與 combine.py 都依賴這裡）：

1. 資料源：美股版用 yfinance；本機 yfinance 被 Yahoo 限流（實測 YFRateLimitError），
   且港版舊倉本來就有一大堆 Yahoo 對不到的代號（3033 檔裡 2326 檔被拉黑）。
   港版改用騰訊.gtimg 的港股日線介面（免 key、穩定、單檔可回看 1200 根）：
     https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get?param=hk<5位代碼>,day,,<count>,qfq
   實測（2026-12-04）：00700 / 02800（盈富基金 ETP）/ 00823（Link REIT）/ 08007（GEM）
   都回 1200 根，8 執行緒 50 檔 37 秒，無一檔空資料。
   騰訊的 qfq（前復權）以序列最後一根為錨，與美股版 yfinance auto_adjust=True 同口徑
   （最新一根 = 實際成交價）。備援：東方財富 push2his（本機實測容易被遠端斷線，只做第二顺位）。

2. 計價單位：港幣（HKD）。騰訊日線最後一個欄位是**當日成交額（萬港元）**，
   所以流動性門檻直接用真實成交額（Amount），不用「復權價 × 成交量」推算
   （復權價會被除權除息扭曲）。門檻與分帶一律港幣：
     入圍＝20 日均成交額 ≥ 2000 萬港元；分帶＝5000 萬+ / 2000–5000 萬（沿用港版舊倉口徑）。

3. 代碼：內部一律 Yahoo 風格 4 位 + 後綴（0700.HK、2800.HK），與港版舊倉一致；
   取數時轉成騰訊/東方財富的 5 位代碼（00700）。RMB 櫃枱（80700 之類）由股票池
   currency==HKD 的過濾排除。

4. 長天期均線：港股慣用 **250 日線**（美股 200）。本檔只負責給夠根數
   （stage2_period 預設 30mo；騰訊單檔 1200 根 ≈ 4.8 年，SMA250 + 24mo 切片 + 斜率預熱都夠），
   均線週期由 config 的 ma_long / trend_sma 決定，K 線輸出欄位是 ma250。

函數簽名與美股版對齊，移植過的 scanners/* 不用改 import。
"""
from __future__ import annotations

import csv  # noqa: F401  (keep parity with us version imports)
import gzip
import json
import math
import os
import random
import threading
import time
import urllib.request
from datetime import datetime, timezone

import pandas as pd

UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Hermes-Agent/1.0 HK"
TC_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
         "(KHTML, like Gecko) Chrome/120.0 Safari/537.36")

# 港版多留到 30mo：250 日均線 + 24mo 回調窗口 + 波段/斜率預熱
PERIOD_MONTHS = {"5d": 0.2, "20d": 0.7, "1mo": 1.1, "2mo": 2.1, "3mo": 3.1,
                 "6mo": 6.1, "8mo": 8.1, "10mo": 10.1, "12mo": 12.1, "1y": 12.1,
                 "14mo": 14.1,
                 "18mo": 18.1, "24mo": 24.2, "2y": 24.2, "30mo": 30.2, "3y": 36.2,
                 "5y": 60.2}   # 2026-12-07：底部橫盤引擎要 5y 切片（70% 跌幅＋歷史高點）
                               # 2026-12-26：加 14mo —— fake_breakout 的 MA250 壓制需要
                               #   250+20=270 根，8mo(≈168) 永遠不夠，這項一直空轉。

# 騰訊三台同源主機（實測都能回港股 qfq 日線）；取數時輪流，單台出問題就換下一台
TC_HOSTS = ("web.ifzq.gtimg.cn", "ifzq.gtimg.cn", "proxy.finance.qq.com")


def _tc_path(host: str, code5: str, count: int, fq: str) -> str:
    """param 格式：hk<5位代碼>,day,,<根數>,<fq>（day 後面是**兩個**空欄，共三個逗號）。"""
    base = "/ifzqgtimg/appstock/app/hkfqkline/get" if host.startswith("proxy") else "/appstock/app/hkfqkline/get"
    return f"{base}?param=hk{code5},day,,,{int(count)},{fq}"
EM_KLINE_URL = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?secid=116.{code5}"
                "&fields1=f1,f2,f3,f4,f5,f6&fields2=f51,f52,f53,f54,f55,f56,f57,f58"
                "&klt=101&fqt=1&beg={beg}&end=20501231&lmt=10000")

DEFAULT_KLINE_BARS = 1200          # 騰訊單檔可回看 1200 根（≈4.8 年）
CACHE_MAX_AGE_HOURS = 6            # 快取超過 6 小時視為過期，重抓（同一輪內調參重跑用）
CACHE_MAX_BARS = 1500              # 每檔快取最多留這麼多根（≈6 年）；actions/cache 的體積天花板


def now_utc() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run_stamp() -> str:
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")


def chunked(seq, n):
    seq = list(seq)
    for i in range(0, len(seq), n):
        yield seq[i:i + n]


def split_into_shards(symbols, shard_count):
    symbols = list(symbols)
    shard_count = max(1, min(int(shard_count), len(symbols) or 1))
    shards, pos = [], 0
    base, rem = divmod(len(symbols), shard_count)
    for i in range(shard_count):
        take = base + (1 if i < rem else 0)
        shards.append(symbols[pos:pos + take])
        pos += take
    return shards


# ---------------------------------------------------------------- 代碼正規化

def normalize_stock_code(value) -> str:
    """'00700' / '700' / '0700.HK' / 700 → '0700'（Yahoo 風格 4 位）。

    只認「純數字（可帶 .HK 尾碼）」。舊版是抽掉所有非數字字元再補零，
    於是 'URL8.B' 這種美股代號會被抽成 '0008' → '0008.HK'，
    把真港股（0008.HK 電訊盈科）誤踢出池——手動黑名單只要混進一個字母代號就會中招。
    """
    t = str(value).strip().upper()
    if t.endswith(".HK"):
        t = t[:-3].strip()
    if not t or not t.isdigit() or len(t) > 5:
        return ""
    return f"{int(t):04d}"


def hk_yahoo_symbol(stock_code) -> str:
    code = normalize_stock_code(stock_code)
    return f"{code}.HK" if code else ""


def to_code5(symbol: str) -> str:
    """內部代號（0700.HK）→ 騰訊/東方財富 5 位代碼（00700）。"""
    code = normalize_stock_code(str(symbol).upper().replace(".HK", ""))
    return f"{int(code):05d}" if code else ""


def from_code5(code5: str) -> str:
    return hk_yahoo_symbol(code5)


# ---------------------------------------------------------------- 股票池

UNIVERSE_CSV = "hk_symbols.csv"
MONTHLY_EXCL_JSON = "monthly_excluded_symbols.json"
MANUAL_EXCL_TXT = "exclude_symbols.txt"


def load_universe_frame(universe_dir) -> pd.DataFrame:
    """讀 hk_symbols.csv（HKEX ListOfSecurities 解析後的快取）。"""
    csv_path = os.path.join(universe_dir, UNIVERSE_CSV)
    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"universe csv missing: {csv_path}")
    df = pd.read_csv(csv_path, dtype=str).fillna("")
    req = ["stock_code", "symbol", "name", "category", "sub_category", "currency"]
    if not set(req).issubset(set(df.columns)):
        raise ValueError(f"universe csv columns incomplete: {csv_path}")
    df["stock_code"] = df["stock_code"].astype(str).apply(normalize_stock_code)
    df["symbol"] = df["symbol"].astype(str).str.strip().str.upper()
    df = df[df["symbol"].str.endswith(".HK") & df["stock_code"].ne("")].copy()
    df = df.drop_duplicates(subset=["symbol"], keep="first").reset_index(drop=True)
    return df[req]


def load_pool(universe_dir, manual_excludes=(), apply_monthly: bool = True) -> list[str]:
    """港股池：hk_symbols.csv 減 monthly_excluded_symbols.json 減手動黑名單。

    apply_monthly=False 給 stage1 用：流動性預篩必須從**完整池**重算，
    否則「上個月被排掉、這個月成交額變大」的代號永遠回不來（排除池會自我鎖死）。
    """
    df = load_universe_frame(universe_dir)
    excl: set[str] = set()
    mj = os.path.join(universe_dir, MONTHLY_EXCL_JSON)
    if apply_monthly and os.path.exists(mj):
        try:
            data = json.load(open(mj, encoding="utf-8"))
            for raw in data.get("generated_symbols") or []:
                c = normalize_stock_code(str(raw).upper().replace(".HK", ""))
                if c:
                    excl.add(hk_yahoo_symbol(c))
        except Exception:
            pass
    for s in manual_excludes:
        t = str(s).strip()
        if not t or t.startswith("#"):
            continue
        c = normalize_stock_code(t)
        if c:
            excl.add(hk_yahoo_symbol(c))
    return [s for s in df["symbol"].tolist() if s not in excl]


def load_manual_excludes(path) -> list[str]:
    if not path or not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line and not line.startswith("#"):
            out.append(line)
    return out


def load_name_map(universe_dir) -> dict:
    """symbol → 公司名稱（看板顯示用）。"""
    try:
        df = load_universe_frame(universe_dir)
    except Exception:
        return {}
    return {r["symbol"]: (r["name"] or "") for r in df.to_dict("records")}


def fetch_cn_names(symbols, batch: int = 40, sleep: float = 0.15) -> dict:
    """用騰訊即時報價介面批次取港股中文簡稱（qt.gtimg.cn，GBK 編碼）。

    回傳 {symbol: 中文名}。股票池來自 HKEX，只有英文名；看板要有中文名列就用這個。
    失敗不擲例外，回傳已拿到的部分。
    """
    out: dict = {}
    symbols = [s for s in symbols if s]
    for chunk in chunked(symbols, batch):
        q = ",".join("hk" + to_code5(s) for s in chunk if to_code5(s))
        if not q:
            continue
        try:
            req = urllib.request.Request("https://qt.gtimg.cn/q=" + q,
                                         headers={"User-Agent": TC_UA})
            with urllib.request.urlopen(req, timeout=20) as resp:
                txt = resp.read().decode("gbk", "replace")
        except Exception:
            continue
        for line in txt.split(";"):
            if "=" not in line or '"' not in line:
                continue
            key = line.split("=")[0].strip().replace("v_", "")
            fields = line.split('"')[1].split("~")
            if len(fields) < 3:
                continue
            name = fields[1].strip()
            if name:
                out[from_code5(key[2:] if key.startswith("hk") else key)] = name
        if sleep:
            time.sleep(sleep)
    return out


def load_cn_name_map(cache_dir: str = "data/universe") -> dict:
    """讀 data/universe/hk_names_cn.json（由 fetch_cn_names 產生）。"""
    fp = os.path.join(cache_dir, "hk_names_cn.json")
    if not os.path.exists(fp):
        return {}
    try:
        return json.load(open(fp, encoding="utf-8"))
    except Exception:
        return {}


def load_short_flags(universe_dir: str = "data/universe") -> dict:
    """symbol → {"short": 可否賣空, "board_lot": 每手股數}，由 scripts/build_short_flags.py 產出。

    港股賣空限 HKEX 指定（可賣空）名單；每手股數决定實際下單單位。
    檔不存在時回傳空 dict（旗標缺缺，看板會顯示「未知」而不誤標為可做空）。
    """
    fp = os.path.join(universe_dir, "short_eligible.json")
    if not os.path.exists(fp):
        return {}
    try:
        return json.load(open(fp, encoding="utf-8")).get("flags") or {}
    except Exception:
        return {}


def load_short_flags_meta(universe_dir: str = "data/universe") -> dict:
    fp = os.path.join(universe_dir, "short_eligible.json")
    if not os.path.exists(fp):
        return {}
    try:
        return json.load(open(fp, encoding="utf-8")).get("meta") or {}
    except Exception:
        return {}


def load_meta_map(universe_dir) -> dict:
    """symbol → {name, board, kind, sub_category}；看板用它標 主板/GEM/ETP/REIT。"""
    try:
        df = load_universe_frame(universe_dir)
    except Exception:
        return {}
    out = {}
    for r in df.to_dict("records"):
        sub = (r.get("sub_category") or "").lower()
        board = "GEM" if "gem" in sub else ("MAIN" if "main board" in sub else "")
        cat = (r.get("category") or "").lower()
        if "exchange traded" in cat:
            kind = "ETP"
        elif "real estate" in cat:
            kind = "REIT"
        elif "equity" in cat:
            kind = "EQUITY"
        else:
            kind = ""
        out[r["symbol"]] = {"name": r.get("name") or "", "board": board, "kind": kind,
                            "sub_category": r.get("sub_category") or ""}
    return out


# ---------------------------------------------------------------- 抓數

_TL = threading.local()


def _ka_conn(host: str):
    """每條執行緒各留一個 HTTPS 長連線（TLS 握手只付一次）。"""
    conns = getattr(_TL, "conns", None)
    if conns is None:
        conns = _TL.conns = {}
    c = conns.get(host)
    if c is None:
        import http.client
        import ssl
        c = http.client.HTTPSConnection(host, timeout=25, context=ssl.create_default_context())
        conns[host] = c
    return c


def _close_conn(host: str) -> None:
    c = (getattr(_TL, "conns", None) or {}).pop(host, None)
    if c is not None:
        try:
            c.close()
        except Exception:
            pass


def _http_get(url: str, timeout: int = 25, ua: str = TC_UA) -> str:
    """一般 urllib 取數（東方財富備援用這條；每個請求重新握手）。"""
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def _http_get_keepalive(host: str, path: str, ua: str = TC_UA) -> str:
    """keep-alive 取數：同一條 TLS 連線連續取多檔（港版主路徑）。"""
    last_exc = None
    for attempt in (1, 2):
        c = _ka_conn(host)
        try:
            c.request("GET", path, headers={"User-Agent": ua, "Accept": "*/*",
                                            "Connection": "keep-alive"})
            resp = c.getresponse()
            body = resp.read()
            if resp.status != 200:
                raise RuntimeError(f"HTTP {resp.status} from {host}")
            return body.decode("utf-8", "replace")
        except Exception as exc:
            last_exc = exc
            _close_conn(host)
            time.sleep(0.25 * attempt)
    raise last_exc if last_exc else RuntimeError("keepalive get failed")


def _bars_from_tencent(symbol: str, count: int = DEFAULT_KLINE_BARS, fq: str = "qfq",
                       host: str | None = None) -> list:
    """騰訊港股日線 bar：[date, open, close, high, low, volume, {}, turnover_rate, amount(萬港元)]

    主路徑走 keep-alive；host 不給就照 TC_HOSTS 輪流（某台被擋/斷線時自動換下一台）。"""
    code5 = to_code5(symbol)
    if not code5:
        return []
    hosts = (host,) if host else TC_HOSTS
    last_exc = None
    for h in hosts:
        try:
            j = json.loads(_http_get_keepalive(h, _tc_path(h, code5, count, fq)))
        except Exception as exc:
            last_exc = exc
            continue
        d = (j.get("data") or {}).get(f"hk{code5}") or {}
        bars = d.get(f"{fq}day") or d.get("day") or []
        if bars:
            return bars
    if last_exc:
        raise last_exc
    return []


def _bars_from_eastmoney(symbol: str, beg: str = "2022-01-01") -> list:
    """東方財富前復權日線（第二顺位；本機實測容易被遠端斷線）。
    統一換成騰訊的 bar 形狀，amount 單位由「元」換成「萬港元」。"""
    code5 = to_code5(symbol)
    if not code5:
        return []
    txt = _http_get(EM_KLINE_URL.format(code5=code5, beg=beg.replace("-", "")), ua=TC_UA)
    j = json.loads(txt)
    kl = ((j.get("data") or {}).get("klines")) or []
    out = []
    for row in kl:
        f = row.split(",")
        if len(f) < 7:
            continue
        try:
            amt_wan = float(f[6]) / 10000.0
        except Exception:
            amt_wan = ""
        out.append([f[0], f[1], f[2], f[3], f[4], f[5], {}, "", amt_wan])
    return out


def bars_to_frame(bars: list) -> pd.DataFrame | None:
    """騰訊 bar 陣列 → OHLCV + Amount（Amount 統一為「港元」）。"""
    if not bars:
        return None
    rec = []
    for b in bars:
        try:
            d = str(b[0])[:10]
            o, c, h, l = float(b[1]), float(b[2]), float(b[3]), float(b[4])
            v = float(b[5]) if len(b) > 5 and b[5] not in (None, "") else 0.0
            amt_raw = b[8] if len(b) > 8 else ""
            amt = float(amt_raw) * 10000.0 if amt_raw not in (None, "", "0") else 0.0
        except Exception:
            continue
        if not d or c <= 0 or h <= 0 or l <= 0:
            continue
        rec.append((d, o, h, l, c, v, amt))
    if not rec:
        return None
    df = pd.DataFrame(rec, columns=["date", "Open", "High", "Low", "Close", "Volume", "Amount"])
    _idx = pd.to_datetime(df["date"])
    df.index = _idx.tz_localize(None) if getattr(_idx, "tz", None) is not None else _idx
    df = df.drop(columns=["date"])
    df = df[~df.index.duplicated(keep="last")].sort_index()
    df["AdjClose"] = df["Close"]          # 騰訊回傳即 qfq，復權倍率恒為 1
    df["Volume"] = df["Volume"].astype("int64")
    return _normalize_frame(df)


def cache_path(cache_dir: str, symbol: str) -> str:
    # 2026-12-19：改成 .json.gz。港股 3000+ 檔 × 1500 根如果寫明文 JSON 約 280MB，
    # 每天往 actions/cache 存一份太重（上傳/還原本身就要幾十秒，快取的意義被吃掉）；
    # gzip 後同樣資料約 10~15KB/檔、總量 30~45MB，還原只花幾秒。
    return os.path.join(cache_dir, f"{symbol.replace('.', '_')}.json.gz")


def _cache_bars(path: str) -> list | None:
    """讀出快取 bar（不判新舊）；壞檔當沒有。同時相容舊版明文 .json（升級期讀得到一次）。"""
    if not path:
        return None
    cands = [path]
    if path.endswith(".gz"):
        cands.append(path[:-3])
    for fp in cands:
        if not os.path.exists(fp):
            continue
        try:
            opener = gzip.open if fp.endswith(".gz") else open
            with opener(fp, "rt", encoding="utf-8") as fh:
                bars = json.load(fh).get("bars") or []
            if bars:
                return bars
        except Exception:
            continue
    return None


def _bars_last_date(bars: list):
    """最後一根 bar 的日期（騰訊格式 b[0]='YYYY-MM-DD'）。"""
    import datetime as _dt
    for b in reversed(bars or []):
        try:
            return _dt.date.fromisoformat(str(b[0])[:10])
        except Exception:
            continue
    return None


def ref_dates_from_index(idx) -> list:
    """把基準 K 線索引洗成「排序去重的 date 清單」，給快取新鮮度用。

    2026-12-26 新增：港股版的快取新鮮度原本只看日曆天（見 _cache_is_fresh），
    於是「個股停在 12-21、市場已交易到 12-24」會被判成新鮮、整輪不重抓。
    """
    if idx is None:
        return []
    out = set()
    for v in idx:
        try:
            ts = pd.Timestamp(v)
        except Exception:
            continue
        try:
            if pd.isna(ts):
                continue
        except Exception:
            pass
        out.add(ts.date())
    return sorted(out)


def missing_sessions(last, ref_dates) -> int:
    """基準有、這檔最後一根之後還缺幾個交易日。"""
    if not ref_dates or last is None:
        return 0
    return sum(1 for d in ref_dates if d > last)


def sessions_behind(asof, bench_last) -> int | None:
    """榜單 as_of 落後基準最後一根幾個交易日（只算週一~週五，不含香港公眾假期）。

    用途是「發布前的新鮮度閘」：差 1 根可能是資料源慢一格，差 2 根以上就是快取沒更新，
    不該把上一輪的榜單當新榜發出去。
    """
    if not asof or not bench_last:
        return None
    import datetime as _dt
    try:
        a = _dt.date.fromisoformat(str(asof)[:10])
        b = _dt.date.fromisoformat(str(bench_last)[:10])
    except Exception:
        return None
    if b <= a:
        return 0
    n = 0
    d = a + _dt.timedelta(days=1)
    while d <= b:
        if d.weekday() < 5:
            n += 1
        d += _dt.timedelta(days=1)
    return n


def _cache_is_fresh(path: str, bars: list, max_age_hours: float, freshness_days: int = 0,
                    ref_dates=None, max_missing_sessions: int = 0) -> bool:
    """新鮮度判定（2026-12-19 為 actions/cache 而改；2026-12-26 改交易日口徑）。

    三種口徑，按優先級：

    1. ref_dates 給了就用**交易日**口徑：數「基準有、這檔沒有」的根數，
       <= max_missing_sessions 才算新鮮。基準＝港股基準（預設 2800.HK）最後一段 K 線。
       2026-12-26 修：舊版只有日曆天，於是「最後一根停在 12-21、實際已交易到 12-24」
       這種 3 個交易日的落後會被判成新鮮 —— 整輪 0 請求、看板日期卡住（美股 12-25 那輪
       就是這樣炸的，港股是同一份邏輯）。
    2. freshness_days > 0（沒有基準時的回退）：最後一根 bar 距今 <= N 個日曆天。
       不看 mtime 的原因：CI 每天 checkout，mtime 永遠是「剛建立」。
    3. 都沒有（本機調參重跑）：只看 mtime 的 max_age_hours。
    """
    if not bars:
        return False
    if ref_dates:
        last = _bars_last_date(bars)
        if last is None:
            return False
        return missing_sessions(last, ref_dates) <= int(max_missing_sessions)
    if freshness_days and int(freshness_days) > 0:
        last = _bars_last_date(bars)
        if last is None:
            return False
        import datetime as _dt
        return (_dt.date.today() - last).days <= int(freshness_days)
    try:
        return (time.time() - os.stat(path).st_mtime) / 3600.0 <= max_age_hours
    except Exception:
        return False


def _cache_write(path: str, symbol: str, bars: list) -> None:
    if not path:
        return
    # 2026-12-19：只保留最近 CACHE_MAX_BARS 根，快取體積從此有天花板（不再逐日無限變長）
    if CACHE_MAX_BARS and len(bars) > CACHE_MAX_BARS:
        bars = bars[-int(CACHE_MAX_BARS):]
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    tmp = path + ".tmp"
    opener = gzip.open if path.endswith(".gz") else open
    with opener(tmp, "wt", encoding="utf-8") as fh:
        json.dump({"symbol": symbol, "fetched_at_utc": now_utc(), "bars": bars},
                  fh, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp, path)


def fetch_symbol(symbol: str, count: int = DEFAULT_KLINE_BARS, cache_dir: str | None = None,
                 max_age_hours: float = CACHE_MAX_AGE_HOURS, retries: int = 3,
                 use_eastmoney_fallback: bool = True, freshness_days: int = 0,
                 ref_dates=None, max_missing_sessions: int = 0) -> tuple:
    """回傳 (DataFrame | None, kind)。kind: cache|tencent|eastmoney|empty|error|stale

    ref_dates/max_missing_sessions（2026-12-26）：有基準交易日清單時走交易日口徑，
    比「日曆天」可靠——週末＋假日的正常空檔與「真的少了幾根 bar」不會再混為一談。
    """
    cached = None
    if cache_dir:
        cached = _cache_bars(cache_path(cache_dir, symbol))
        # 快取根數不足（stage1 只抓了 90 根）→ 視為不算，重抓完整根數
        if cached and len(cached) >= int(count) and \
                _cache_is_fresh(cache_path(cache_dir, symbol), cached, max_age_hours,
                                freshness_days, ref_dates=ref_dates,
                                max_missing_sessions=max_missing_sessions):
            f = bars_to_frame(cached)
            if f is not None:
                return f, "cache"
    last_err = "empty"
    for attempt in range(1, max(1, retries) + 1):
        try:
            bars = _bars_from_tencent(symbol, count)   # 內部已輪流三台主機
            if bars:
                f = bars_to_frame(bars)
                if f is not None:
                    if cache_dir:
                        _cache_write(cache_path(cache_dir, symbol), symbol, bars)
                    return f, "tencent"
        except Exception:
            last_err = "error"
        time.sleep(0.2 * attempt + random.uniform(0.05, 0.3))
    if use_eastmoney_fallback:
        try:
            bars = _bars_from_eastmoney(symbol)
            if bars:
                f = bars_to_frame(bars)
                if f is not None:
                    return f, "eastmoney"
        except Exception:
            last_err = "error"
    # 2026-12-19：重抓失敗時退回舊快取（少最新一根，總比整檔沒有好；這條只在「過期＋網路壞」
    # 同時成立時才走到，不會掩蓋資料正常的檔）
    if cached:
        f = bars_to_frame(cached)
        if f is not None:
            return f, "stale"
    return None, last_err


def download_daily(symbols, period: str = "30mo", batch: int = 120, timeout: int = 45,
                   retries: int = 3, stagger=(0.1, 0.4), progress: bool = False,
                   report: dict | None = None, cache_dir: str = "data/cache/klines",
                   workers: int = 8, max_age_hours: float = CACHE_MAX_AGE_HOURS,
                   freshness_days: int = 0, ref_dates=None,
                   max_missing_sessions: int = 0, kinds: dict | None = None) -> dict:
    """回傳 {symbol: DataFrame(Open High Low Close AdjClose Volume Amount)}，前復權。

    美股版走 yfinance 批次下載；港版走騰訊單檔 + 執行緒池 + 本地快取（调參重跑時不重複抓）。
    report（可選 dict）：仍拿不到資料的代號寫入 {sym: 'empty'|'error'}。
    freshness_days（2026-12-19）：>0 時用「最後一根 bar 距今幾天」判快取新鮮度，
      配合 actions/cache 跨日沿用；0 則維持舊行為（只看 mtime 的 max_age_hours）。
    ref_dates / max_missing_sessions（2026-12-26）：給了就改用交易日口徑，優先於 freshness_days。
    kinds（可選 dict）：累計各來源命中數（cache / tencent / eastmoney / stale / empty），
      給 worker 印一行能一眼看出「這輪到底有沒有聯網」的日誌。
    """
    from concurrent.futures import ThreadPoolExecutor

    count = max(320, int(PERIOD_MONTHS.get(str(period), 30.2) * 250) + 60)
    count = min(count, DEFAULT_KLINE_BARS)
    symbols = [s for s in symbols if s]
    frames: dict = {}

    def work(sym):
        f, kind = fetch_symbol(sym, count=count, cache_dir=cache_dir,
                               max_age_hours=max_age_hours, retries=retries,
                               freshness_days=freshness_days, ref_dates=ref_dates,
                               max_missing_sessions=max_missing_sessions)
        return sym, f, kind

    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        for sym, f, kind in ex.map(work, symbols):
            if kinds is not None:
                kinds[kind] = int(kinds.get(kind, 0)) + 1
            if f is not None:
                frames[sym] = f
            elif report is not None:
                report[sym] = kind
    if progress:
        print(f"[fetch] {len(frames)}/{len(symbols)} 檔有資料（cache: {cache_dir}）", flush=True)
    return frames


def _normalize_frame(df):
    if df is None or len(df) == 0:
        return None
    if not isinstance(df.index, pd.DatetimeIndex):
        for cand in ("Date", "date", "datetime", "Datetime"):
            if cand in df.columns:
                try:
                    df = df.set_index(pd.to_datetime(df[cand]))
                except Exception:
                    break
                df = df.drop(columns=[cand])
                break
    keep_cols = [c for c in ("Open", "High", "Low", "Close", "AdjClose", "Adj Close", "Volume", "Amount")
                 if c in df.columns]
    df = df[keep_cols].copy()
    if "Adj Close" in df.columns:
        df = df.rename(columns={"Adj Close": "AdjClose"})
    if "AdjClose" not in df.columns:
        df["AdjClose"] = df["Close"]
    core = [c for c in ("Open", "High", "Low", "Close") if c in df.columns]
    if core:
        df = df.dropna(subset=core)
    if "Volume" in df.columns:
        df = df[df["Volume"].fillna(0) > 0]
    if df.empty:
        return None
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:      # 已經 naive 就不要再 tz_localize（pandas 會丟錯）
        idx = idx.tz_localize(None)
    df.index = idx
    return df.sort_index()


def drop_zero_flat_bars(df):
    """pullback 倉門禁：丟掉 O=H=L=C=0 的平 bar。"""
    m = (df[["Open", "High", "Low", "Close"]].abs().sum(axis=1) == 0)
    return df[~m] if m.any() else df


def make_adjusted(df) -> pd.DataFrame:
    """前復權：OHLC × (AdjClose/Close)。騰訊來源倍率恒為 1（回傳即 qfq）。"""
    factor = (df["AdjClose"] / df["Close"].where(df["Close"] != 0)).fillna(1.0)
    out = df.copy()
    for col in ("Open", "High", "Low", "Close"):
        out[col] = (out[col] * factor).astype(float)
    return out


def select_base(df, adjust: str = "adjusted") -> pd.DataFrame:
    return make_adjusted(df) if adjust == "adjusted" else df.drop(columns=["AdjClose"], errors="ignore")


def slice_period(df, period: str = "30mo") -> pd.DataFrame:
    months = PERIOD_MONTHS.get(str(period))
    if months is None or df is None or df.empty:
        return df
    last = df.index[-1]
    cutoff = last - pd.DateOffset(months=math.floor(months), days=int((months % 1) * 30))
    return df[df.index >= cutoff]


# ---------------------------------------------------------------- 流動性 / 共通小工具

def trailing_avg_dollar_volume(df, days: int = 20) -> float:
    """20 日平均成交額（港幣）。有 Amount（騰訊/東方財富的成交额）就用它；
    沒有才退回「收盤 × 成交量」推算（復權價會被除息扭曲，故屬次選）。"""
    if df is None or df.empty:
        return 0.0
    tail = df.tail(days)
    if "Amount" in tail.columns and float(tail["Amount"].fillna(0).sum()) > 0:
        return float(tail["Amount"].fillna(0.0).mean())
    px = tail["Close"].fillna(0.0)
    vol = tail["Volume"].fillna(0)
    return float((px * vol).mean())


def liquidity_band(avg_dollar_volume_hkd: float) -> str:
    """分帶鍵名沿用美股版（前端與榜單不用改鍵），數值是港幣：
    50m_plus = ≥5000 萬港元、20m_to_50m = 2000–5000 萬港元。"""
    if avg_dollar_volume_hkd >= 50_000_000:
        return "50m_plus"
    if avg_dollar_volume_hkd >= 20_000_000:
        return "20m_to_50m"
    return "below_20m"


def pct_diff(a: float, b: float) -> float:
    denom = (abs(a) + abs(b)) / 2.0
    if denom == 0:
        return 999.0
    return abs(a - b) / denom


def date_str(idx_value) -> str:
    return pd.Timestamp(idx_value).strftime("%Y-%m-%d")


def build_recent_windows(df, lookback_days: int = 14, avg_days: int = 20) -> list:
    if df is None or df.empty:
        return []
    tail = df.tail(lookback_days)
    adv = trailing_avg_dollar_volume(df, avg_days)
    rep = tail.iloc[-1]
    return [{
        "start_date": date_str(tail.index[0]),
        "end_date": date_str(tail.index[-1]),
        "representative_date": date_str(tail.index[-1]),
        "representative_price": round(float(rep["Close"]), 4),
        "count": int(len(tail)),
        "avg_20d_dollar_volume": round(adv, 2),
        "liquidity_band": liquidity_band(adv),
    }]


def sma(series, n):
    return series.rolling(n).mean()


# ---------------------------------------------------------------- 配置

DEFAULT_CONFIG = {
    "adjust": "adjusted",
    "stage2_period": "30mo",
    "liquidity": {"min_avg20d_hkd": 20_000_000, "days": 20},
    "ma_long": 250,
    "benchmark": {"enabled": True, "symbol": "2800.HK", "period": "30mo",
                  "cache_dir": "data/cache/benchmark"},
    "scanners": {
        "fake_breakout": {"enabled": True, "pool": "universe", "period": "8mo", "adjust": None},
        "pullback":      {"enabled": True, "pool": "universe", "period": "24mo", "adjust": None},
        "vcp":           {"enabled": True, "pool": "universe", "period": "10mo", "adjust": None},
        "head_shoulder": {"enabled": True, "pool": "universe", "period": "8mo", "adjust": None},
        "momentum":      {"enabled": True, "pool": "universe", "period": "30mo", "adjust": None},
    },
}


def load_config(path: str = "config/scan_config.yaml") -> dict:
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    try:
        import yaml
        if path:
            user = yaml.safe_load(open(path, encoding="utf-8")) or {}
        for k, v in user.items():
            if k == "scanners" and isinstance(v, dict):
                for name, sub in v.items():
                    cfg["scanners"].setdefault(name, {}).update(sub or {})
            else:
                cfg[k] = v
    except FileNotFoundError:
        pass
    return cfg


def scanner_adjust_mode(cfg: dict, scanner: str) -> str:
    sc = cfg.get("scanners", {}).get(scanner, {})
    return sc.get("adjust") or cfg.get("adjust") or "adjusted"
