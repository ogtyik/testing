# -*- coding: utf-8 -*-
"""美股盤前簡報 — 數據採集（新浪主源 + yfinance/FRED 補充）"""
import datetime as dt
import json
import re
import time

import requests

from . import config

_REFERER = {"Referer": "https://finance.sina.com.cn"}


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _sina(symbols, timeout=10):
    """批量請求新浪行情（GBK）。返回 {code: 字段list}。"""
    url = "https://hq.sinajs.cn/list=" + ",".join(symbols)
    r = requests.get(url, headers=_REFERER, timeout=timeout)
    r.encoding = "gbk"
    out = {}
    for line in r.text.strip().splitlines():
        m = re.match(r'var hq_str_([^=]+)="(.*)";', line)
        if not m:
            continue
        code, payload = m.group(1), m.group(2)
        if payload:
            out[code] = payload.split(",")
    return out


# ---------------- 美股（盤前實時） ----------------

def collect_us_stocks():
    """新浪 gb_ 重點股盤前報價。
    字段：0名稱 1現價 2漲跌幅% 4漲跌額 5今開 6最高 7最低 26昨收 27盤前/今日量 24盤前時間 25收盤時間
    """
    out = {"status": "ok", "stocks": [], "note": ""}
    try:
        codes = [s[0] for s in config.US_STOCKS]
        rows = _sina(["gb_" + c.lower() for c in codes])
        for code, name, tag in config.US_STOCKS:
            f = rows.get("gb_" + code.lower())
            if not f or len(f) < 28:
                out["stocks"].append({"code": code, "name": name, "tag": tag, "last": None, "chg_pct": None, "chg_amt": None, "prev_close": None, "pre_vol": None, "status": "missing"})
                continue
            out["stocks"].append({
                "code": code, "name": name, "tag": tag,
                "last": _f(f[1]), "chg_pct": _f(f[2]), "chg_amt": _f(f[4]),
                "prev_close": _f(f[26]) if len(f) > 26 else None,
                "pre_vol": _f(f[27]) if len(f) > 27 else None,
                "last_time": f[24] if len(f) > 24 else "",
                "status": "ok",
            })
        missing = [s["code"] for s in out["stocks"] if s["status"] == "missing"]
        if missing:
            out["status"] = "partial" if out["stocks"] else "missing"
            out["note"] = f"新浪盤前報價缺失: {','.join(missing)}"
    except Exception as e:
        out = {"status": "missing", "stocks": [], "note": f"新浪美股接口異常: {e}"}
    return out


# ---------------- 美股指數（昨收） ----------------

def collect_us_indexes():
    out = {"status": "ok", "indexes": [], "note": ""}
    try:
        rows = _sina([c for c, _ in config.US_INDEXES])
        for code, name in config.US_INDEXES:
            f = rows.get(code)
            if not f or len(f) < 5:
                out["indexes"].append({"name": name, "last": None, "chg_pct": None, "status": "missing"})
                continue
            out["indexes"].append({
                "name": name, "last": _f(f[1]), "chg_pct": _f(f[2]),
                "chg_amt": _f(f[4]), "close_time": f[22] if len(f) > 22 else "",
                "status": "ok",
            })
        if any(i["status"] == "missing" for i in out["indexes"]):
            out["status"] = "partial"
    except Exception as e:
        out = {"status": "missing", "indexes": [], "note": f"新浪指數接口異常: {e}"}
    return out


# ---------------- 美股期貨（盤前實時） ----------------

def collect_us_futures():
    """新浪 hf_ 盤前實時 + yfinance 昨收交叉驗證（如可用）。
    hf_ 字段：0現價 4今日最高 5今日最低 7昨收 8今開 10成交量 11持倉 12日期 13名稱
    """
    out = {"status": "ok", "futures": [], "note": ""}
    try:
        rows = _sina([c for c, _, _ in config.US_FUTURES])
        yf_prev = _safe(lambda: {s: _yf_prev(s) for s in ("ES=F", "NQ=F", "YM=F")}, {})
        for code, name, spot in config.US_FUTURES:
            f = rows.get(code)
            if not f or len(f) < 15:
                out["futures"].append({"name": name, "spot": spot, "last": None, "chg_pct": None, "status": "missing"})
                continue
            last = _f(f[0])
            prev = _f(f[7])
            yf_key = {"hf_ES": "ES=F", "hf_NQ": "NQ=F", "hf_YM": "YM=F"}.get(code)
            if yf_key and yf_prev.get(yf_key):
                prev = yf_prev[yf_key]
            chg = (last / prev - 1) * 100 if last and prev else None
            out["futures"].append({
                "name": name, "spot": spot, "last": last, "prev_close": prev,
                "high": _f(f[4]), "low": _f(f[5]),
                "chg_pct": round(chg, 2) if chg is not None else None,
                "time": f[6], "status": "ok" if last else "missing",
            })
        if any(x["status"] == "missing" for x in out["futures"]):
            out["status"] = "partial"
    except Exception as e:
        out = {"status": "missing", "futures": [], "note": f"新浪期貨接口異常: {e}"}
    return out


# ---------------- 大宗商品 / 加密貨幣 / 外匯 ----------------

def collect_commodities():
    """新浪 hf_ 大宗商品 + 加密貨幣。昨收優先 yfinance 交叉驗證。"""
    out = {"status": "ok", "assets": [], "note": ""}
    try:
        rows = _sina([c for c, _, _ in config.COMMODITIES])
        yf_map = {"hf_BTC": "BTC-USD", "hf_GC": "GC=F", "hf_SI": "SI=F",
                  "hf_HG": "HG=F", "hf_CL": "CL=F", "hf_NG": "NG=F"}
        yf_prev = _safe(lambda: {s: _yf_prev(s) for s in set(yf_map.values())}, {})
        for code, name, cat in config.COMMODITIES:
            f = rows.get(code)
            if not f or len(f) < 15:
                out["assets"].append({"name": name, "cat": cat, "last": None, "chg_pct": None, "status": "missing"})
                continue
            last = _f(f[0])
            prev = _f(f[7])
            yf_key = yf_map.get(code)
            if yf_key and yf_prev.get(yf_key):
                prev = yf_prev[yf_key]
            chg = (last / prev - 1) * 100 if last and prev else None
            out["assets"].append({
                "name": name, "cat": cat, "last": last, "prev_close": prev,
                "high": _f(f[4]), "low": _f(f[5]),
                "chg_pct": round(chg, 2) if chg is not None else None,
                "time": f[6], "status": "ok" if last else "missing",
            })
        if any(x["status"] == "missing" for x in out["assets"]):
            out["status"] = "partial"
    except Exception as e:
        out = {"status": "missing", "assets": [], "note": f"新浪商品接口異常: {e}"}
    return out


def collect_fx():
    """新浪 fx_s 外匯。字段：1現價 3昨收 10漲跌幅% 6高 7低 9名稱 17日期"""
    out = {"status": "ok", "pairs": [], "note": ""}
    try:
        rows = _sina([c for c, _, _ in config.FX_PAIRS])
        for code, name, disp in config.FX_PAIRS:
            f = rows.get(code)
            if not f or len(f) < 10:
                out["pairs"].append({"name": name, "disp": disp, "last": None, "chg_pct": None, "status": "missing"})
                continue
            out["pairs"].append({
                "name": name, "disp": disp, "last": _f(f[1]),
                "chg_pct": _f(f[10]) if len(f) > 10 else None,
                "high": _f(f[6]) if len(f) > 6 else None,
                "low": _f(f[7]) if len(f) > 7 else None,
                "date": f[17] if len(f) > 17 else "",
                "status": "ok",
            })
        if any(x["status"] == "missing" for x in out["pairs"]):
            out["status"] = "partial"
    except Exception as e:
        out = {"status": "missing", "pairs": [], "note": f"新浪外匯接口異常: {e}"}
    return out


# ---------------- yfinance 補充（VIX / DXY / 亞洲 / 歐洲） ----------------

def _yf_prev(sym):
    import yfinance as yf
    return float(yf.Ticker(sym).fast_info.previous_close)


def collect_yf_quotes():
    """VIX / DXY / 日經 / 韓國 / 歐股。失敗標 missing 不影響主流程。"""
    import yfinance as yf
    out = {"status": "ok", "quotes": [], "note": ""}
    for sym, name, cat in config.YF_QUOTES:
        try:
            fi = yf.Ticker(sym).fast_info
            last = float(fi.last_price)
            prev = float(fi.previous_close)
            chg = (last / prev - 1) * 100 if prev else None
            out["quotes"].append({
                "sym": sym, "name": name, "cat": cat, "last": last,
                "chg_pct": round(chg, 2) if chg is not None else None,
                "phase": "收盤" if sym in config.YF_INDEX_LAST else ("盤中" if sym in config.YF_INDEX_INTRADAY else ""),
                "status": "ok",
            })
        except Exception:
            out["quotes"].append({"sym": sym, "name": name, "cat": cat, "last": None, "chg_pct": None, "status": "missing"})
        time.sleep(0.3)
    if all(q["status"] == "missing" for q in out["quotes"]):
        out["status"] = "missing"
        out["note"] = "yfinance 全部不可用（限流或網路）"
    elif any(q["status"] == "missing" for q in out["quotes"]):
        out["status"] = "partial"
    return out


def collect_vix_history():
    """VIX 近30日序列（圖表用）。失敗或無數據返回 missing。"""
    import yfinance as yf
    try:
        d = yf.download("^VIX", period="1mo", interval="1d", progress=False)["Close"].dropna()
        if len(d) < 2:
            return {"status": "missing", "dates": [], "vals": [], "note": "VIX 序列無數據"}
        return {"status": "ok", "dates": [i.strftime("%m-%d") for i in d.index], "vals": [round(float(x), 2) for x in d.values], "note": ""}
    except Exception as e:
        return {"status": "missing", "dates": [], "vals": [], "note": f"VIX 序列不可用: {e}"}


# ---------------- 美債收益率（FRED 主 + yfinance 備用） ----------------

def collect_rates():
    """FRED DGS2/10/30（3次退避重試）；失敗切 yfinance（13週/5年/10年/30年）。"""
    out = {"status": "ok", "yields": None, "note": "", "source": "fred"}
    last_err = None
    for attempt in range(3):
        try:
            r = requests.get(config.FRED_RATES_URL, params={"id": config.FRED_RATES_IDS},
                             headers={"User-Agent": "Mozilla/5.0"}, timeout=30)
            lines = [l for l in r.text.strip().splitlines() if l and not l.startswith("DATE")]
            if not lines:
                raise ValueError("FRED 無數據")
            last = lines[-1].split(",")
            vals = {k: _f(v) for k, v in zip(config.FRED_RATES_IDS.split(","), last[1:])}
            if not any(v for v in vals.values()):
                raise ValueError("FRED 數據為空")
            out["yields"] = {"date": last[0], "y2": vals.get("DGS2"), "y10": vals.get("DGS10"), "y30": vals.get("DGS30")}
            if out["yields"]["y10"] is not None and out["yields"]["y2"] is not None:
                out["yields"]["spread_10_2"] = round(out["yields"]["y10"] - out["yields"]["y2"], 2)
            return out
        except Exception as e:
            last_err = e
            if attempt < 2:
                time.sleep(8 * (attempt + 1))
    out["status"] = "missing"
    out["source"] = "yfinance"
    out["note"] = f"FRED 不可用（{last_err}），改用 yfinance"
    try:
        import yfinance as yf
        rates = {}
        for sym, name, key in config.YF_RATES:
            v = float(yf.Ticker(sym).fast_info.last_price)
            if v:
                rates[key] = round(v, 2)
        if rates:
            out["status"] = "ok"
            out["yields"] = {
                "date": dt.date.today().isoformat(),
                "y2": rates.get("DGS5"),      # 無 2Y 對應符號，以 5Y 近似並註記
                "y10": rates.get("DGS10"),
                "y30": rates.get("DGS30"),
            }
            if out["yields"]["y10"] is not None and out["yields"]["y2"] is not None:
                out["yields"]["spread_10_2"] = round(out["yields"]["y10"] - out["yields"]["y2"], 2)
            out["note"] = "FRED 不可用，改用 yfinance（2Y 以 5Y 近似）"
    except Exception as e2:
        out["note"] += f"；yfinance 備用亦失敗: {e2}"
    return out


# ---------------- 油金比 ----------------

def collect_oil_gold_ratio():
    """油金比 = 原油現價 / 黃金現價；近30日序列（yfinance）標註區間變化。"""
    out = {"status": "ok", "ratio": None, "prev": None, "chg_pct": None, "series": None, "note": ""}
    try:
        rows = _sina(["hf_CL", "hf_GC"])
        oil = _f(rows.get("hf_CL", [""] * 15)[0])
        gold = _f(rows.get("hf_GC", [""] * 15)[0])
        if oil and gold:
            out["ratio"] = round(oil / gold, 4)
        # 近30日序列（yfinance）
        import yfinance as yf
        o = yf.download(config.OIL_SYMBOL, period="1mo", interval="1d", progress=False)["Close"].dropna()
        g = yf.download(config.GOLD_SYMBOL, period="1mo", interval="1d", progress=False)["Close"].dropna()
        r = (o / g).dropna()
        if len(r) >= 2:
            out["series"] = {
                "dates": [i.strftime("%m-%d") for i in r.index],
                "vals": [round(float(x), 4) for x in r.values],
            }
            out["prev"] = round(float(r.iloc[-1]), 4)
            out["chg_pct"] = round((float(r.iloc[-1]) / float(r.iloc[0]) - 1) * 100, 2)
    except Exception as e:
        out["status"] = "partial" if out["ratio"] else "missing"
        out["note"] = f"油金比序列不可用: {e}"
    return out


# ---------------- 財報日曆（未來7天） ----------------

def collect_earnings():
    """重點股未來7天財報日期（yfinance，容錯）。"""
    import yfinance as yf
    out = {"status": "ok", "earnings": [], "note": ""}
    today = dt.date.today()
    end = today + dt.timedelta(days=config.EARNINGS_LOOKAHEAD_DAYS)
    for sym in config.EARNINGS_STOCKS:
        try:
            ed = yf.Ticker(sym).get_earnings_dates(limit=4)
            nxt = ed[ed.index.date >= today]
            if len(nxt):
                d = nxt.index[0].date()
                if d <= end:
                    out["earnings"].append({"code": sym, "date": d.isoformat()})
        except Exception:
            pass
        time.sleep(0.2)
    if not out["earnings"]:
        out["status"] = "missing"
        out["note"] = "未來7天無重點股財報日（或數據不可用）"
    return out


# ---------------- 亞洲 / 歐洲（新浪恒指 + yfinance） ----------------

def collect_asia_europe():
    """恒指（新浪 rt_hk）收盤 + 日經/韓國收盤 + 歐股盤中（yfinance）。"""
    out = {"status": "ok", "markets": [], "note": ""}
    try:
        rows = _sina(["rt_hkHSI", "rt_hkHSTECH"])
        hsi = rows.get("rt_hkHSI", [])
        if hsi and len(hsi) > 10:
            out["markets"].append({
                "name": "恒生指數", "last": _f(hsi[6]), "chg_pct": _f(hsi[8]),
                "phase": "已收盤", "src": "新浪", "status": "ok",
            })
        htech = rows.get("rt_hkHSTECH", [])
        if htech and len(htech) > 10:
            out["markets"].append({
                "name": "恒生科技指數", "last": _f(htech[6]), "chg_pct": _f(htech[8]),
                "phase": "已收盤", "src": "新浪", "status": "ok",
            })
    except Exception:
        pass
    try:
        q = collect_yf_quotes()
        for x in q["quotes"]:
            if x["cat"] in ("asia", "europe") and x["status"] == "ok":
                out["markets"].append({
                    "name": x["name"], "last": x["last"], "chg_pct": x["chg_pct"],
                    "phase": x["phase"] or ("已收盤" if x["cat"] == "asia" else "盤中"),
                    "src": "yfinance", "status": "ok",
                })
        if q["status"] == "missing":
            out["note"] = (out["note"] + "；" if out["note"] else "") + "yfinance 指數不可用"
    except Exception as e:
        out["note"] = (out["note"] + "；" if out["note"] else "") + f"yfinance 指數異常: {e}"
    out["status"] = "ok" if any(m["status"] == "ok" for m in out["markets"]) else "missing"
    return out


# ---------------- 匯總 ----------------

def collect_all(briefing_date: dt.date, last_trade_date: dt.date):
    us = collect_us_stocks()
    idx = collect_us_indexes()
    fut = collect_us_futures()
    com = collect_commodities()
    fx = collect_fx()
    yfq = collect_yf_quotes()
    rates = collect_rates()
    ogr = collect_oil_gold_ratio()
    earns = collect_earnings()
    aeu = collect_asia_europe()
    vixh = collect_vix_history()
    return {
        "briefing_date": briefing_date.isoformat(),
        "last_trade_date": last_trade_date.isoformat(),
        "us_stocks": us,
        "us_indexes": idx,
        "us_futures": fut,
        "commodities": com,
        "fx": fx,
        "yf_quotes": yfq,
        "rates": rates,
        "oil_gold": ogr,
        "earnings": earns,
        "asia_europe": aeu,
        "vix_history": vixh,
    }


def _f(x):
    try:
        if x is None or x == "" or x == "--":
            return None
        return float(x)
    except (ValueError, TypeError):
        return None


def dump(data, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
