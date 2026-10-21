# -*- coding: utf-8 -*-
"""
美股盤前綜合簡報 —— GitHub Actions 自動化版
================================================
繁體中文市場簡報，於美股開盤前（香港時間週一至五 20:30）自動生成並推送至 Discord。

數據來源（多源回退，全部免費、無需 API Key）：
  1. Yahoo Finance chart API        —— 行情主源（美股期貨/指數/VIX、港股、黃金、原油、銅、匯率、BTC、美債）
  2. 東方財富 push2 API             —— 港股指數備源、南向資金（滬/深港股通淨買賣）
  3. CoinGecko                      —— BTC/USD 備源
  4. open.er-api                    —— EUR/USD 匯率備源
  5. FRED (St. Louis Fed)           —— 美債 10Y / 2Y 收益率備源
  6. Financial Modeling Prep（選配）—— 財報日曆 / 經濟日曆（需 FMP_API_KEY，免費方案即可）

AI 分析：NVIDIA 平台 nemotron-3-ultra-550b-a55b（OpenAI 相容 API）

環境變數：
  NVIDIA_API_KEY         必填，NVIDIA build 平台 API Key
  DISCORD_WEBHOOK_URL    必填，Discord 頻道 Webhook URL
  FMP_API_KEY            選填，FMP 免費 API Key（啟用財報/經濟日曆）
  HKT_OFFSET             （保留）時區固定 Asia/Hong_Kong

用法：
  python src/premarket_briefing.py              正常執行（抓數據 → AI 生成 → 推 Discord）
  python src/premarket_briefing.py --dry-run    只抓數據並輸出 data.json / prompt.txt，不呼叫 AI、不推 Discord
  python src/premarket_briefing.py --no-discord 生成簡報但不推 Discord（僅存檔 output/）
"""

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone

# ---------------------------------------------------------------------------
# 常數與配置
# ---------------------------------------------------------------------------

# 香港時間 = UTC+8（全年固定，無夏令時）；不用 zoneinfo 以保持零依賴、跨平台可跑
HKT = timezone(timedelta(hours=8))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))  # 專案根目錄
OUTPUT_DIR = os.path.join(BASE_DIR, "output")

NVIDIA_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
NVIDIA_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"

# 行情定義：(內部鍵, 顯示名稱, Yahoo ticker, 備源)
# 備源: None | ("sina", 新浪代碼) | ("coingecko",) | ("erapi", 幣種) | ("fred", 系列ID)
QUOTES = [
    # --- 美股期貨 ---
    {"key": "ES_F",      "name": "標普500期貨",   "yahoo": "ES=F",       "fallback": None},
    {"key": "NQ_F",      "name": "納斯達克100期貨","yahoo": "NQ=F",      "fallback": None},
    {"key": "YM_F",      "name": "道瓊期貨",      "yahoo": "YM=F",       "fallback": None},
    # --- 美股指數 / VIX ---
    {"key": "SPX",       "name": "標普500指數",   "yahoo": "^GSPC",      "fallback": None},
    {"key": "IXIC",      "name": "納斯達克綜合",   "yahoo": "^IXIC",      "fallback": None},
    {"key": "DJI",       "name": "道瓊工業",       "yahoo": "^DJI",       "fallback": None},
    {"key": "VIX",       "name": "VIX恐慌指數",    "yahoo": "^VIX",       "fallback": None},
    # --- 港股 ---
    {"key": "HSI",       "name": "恒生指數",       "yahoo": "^HSI",       "fallback": ("sina", "rt_hkHSI")},
    {"key": "HSTECH",    "name": "恒生科技指數",   "yahoo": "^HSTECH",    "fallback": ("sina", "rt_hkHSTECH")},
    {"key": "HSCEI",     "name": "恒生國企指數",   "yahoo": "^HSCE",      "fallback": ("sina", "rt_hkHSCEI")},
    # --- 黃金 / 美元 / 歐元 ---
    {"key": "GOLD",      "name": "COMEX黃金期貨",  "yahoo": "GC=F",       "fallback": None},
    {"key": "DXY",       "name": "美元指數",       "yahoo": "DX-Y.NYB",   "fallback": None},
    {"key": "EURUSD",    "name": "EUR/USD",        "yahoo": "EURUSD=X",   "fallback": ("erapi", "EUR", None)},
    # --- 比特幣 ---
    {"key": "BTC",       "name": "比特幣",         "yahoo": "BTC-USD",    "fallback": [("coinbase",), ("coingecko",)]},
    # --- 美債收益率 ---
    {"key": "US10Y",     "name": "美債10年收益率", "yahoo": "^TNX",       "fallback": ("fred", "DGS10")},
    {"key": "US2Y",      "name": "美債2年收益率",  "yahoo": "^UST2Y",     "fallback": ("fred", "DGS2")},
    {"key": "US5Y",      "name": "美債5年收益率",  "yahoo": "^FVX",       "fallback": None},
    # --- 大宗商品 ---
    {"key": "WTI",       "name": "WTI原油期貨",    "yahoo": "CL=F",       "fallback": None},
    {"key": "BRENT",     "name": "布倫特原油期貨", "yahoo": "BZ=F",       "fallback": None},
    {"key": "COPPER",    "name": "COMEX銅期貨",    "yahoo": "HG=F",       "fallback": None},
]

# 美股 2026 年官方休市日（美東日期；含固定與週末規則）
US_HOLIDAYS_2026 = {
    "2026-01-01", "2026-01-19", "2026-02-16", "2026-04-03", "2026-05-25",
    "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25",
}

# 港股 2026 年主要休市日（固定假日；春節等農曆節日依官方公佈，腳本內已收錄已知日期）
HK_HOLIDAYS_2026 = {
    "2026-01-01", "2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19",
    "2026-04-03", "2026-04-04", "2026-04-06", "2026-05-01", "2026-05-25",
    "2026-07-01", "2026-10-01", "2026-10-02", "2026-12-25", "2026-12-28",
}

# 2026 年 FOMC 會議日期（公開已知，用於經濟日曆補充）
FOMC_2026 = {
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17",
    "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
}

MISSING = "【數據暫未獲取】"

# ---------------------------------------------------------------------------
# 基礎網路工具（純標準庫）
# ---------------------------------------------------------------------------


def http_get(url, timeout=20, headers=None, retries=2, backoff=2.0):
    """GET 請求：帶重試與退避。返回 (status, text)。"""
    hdrs = {"User-Agent": UA, "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read().decode("utf-8", errors="replace")
                return resp.status, data
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code in (429, 403) or 500 <= e.code < 600:
                time.sleep(backoff * (attempt + 1))
                continue
            return e.code, ""
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"GET 失敗 [{url}] -> {last_err}")


def http_post_json(url, payload, headers=None, timeout=180):
    """POST JSON：返回解析後的 dict。"""
    hdrs = {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    return json.loads(raw)


# ---------------------------------------------------------------------------
# 數據抓取
# ---------------------------------------------------------------------------


def _is_today_bar(meta, timestamps):
    """最後一根日線 bar 是否為「當前交易日」：比較其 UTC 日期與當前 UTC 日期。
    今日 bar 尚未生成（如美債盤前、週末後的首個交易日開盤前）時返回 False。
    對 24 小時交易的加密貨幣與已收盤市場（如港股）均適用。"""
    if not timestamps:
        return True
    try:
        last_utc = datetime.fromtimestamp(timestamps[-1], tz=timezone.utc).date()
        today_utc = datetime.now(timezone.utc).date()
        return last_utc == today_utc
    except Exception:
        return True


def _resolve_prev_close(meta, timestamps, closes):
    """昨收：以歷史日線為準（meta.chartPreviousClose 對部分標的不可靠）。
    今日 bar 存在 → 倒數第二根為昨收；今日 bar 未生成 → 最後一根即昨收。"""
    if len(closes) >= 2:
        if _is_today_bar(meta, timestamps):
            return closes[-2]
        return closes[-1]
    return meta.get("chartPreviousClose")


def fetch_yahoo(sym):
    """Yahoo chart API：返回 {price, prev_close, chg_pct, chg_5d_pct, hi_50d, lo_50d, currency, ts} 或 None。
    處理：雙主機、403/429 冷卻退避。單日/5日漲跌一律由歷史日線 bars 計算，不信任 chartPreviousClose。"""
    enc = urllib.parse.quote(sym, safe="")
    hosts = ["query1", "query2"]
    for host in hosts:
        url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{enc}?interval=1d&range=3mo"
        for attempt in range(3):
            try:
                status, text = http_get(url, timeout=20, retries=1, backoff=3.0)
                if status != 200 or not text:
                    time.sleep(2.0)
                    continue
                data = json.loads(text)
                res = data.get("chart", {}).get("result")
                if not res:
                    time.sleep(2.0)
                    continue
                meta = res[0].get("meta", {})
                price = meta.get("regularMarketPrice")
                if price is None:
                    time.sleep(2.0)
                    continue
                quotes = res[0].get("indicators", {}).get("quote", [{}])[0]
                closes = [c for c in (quotes.get("close") or []) if c is not None]
                timestamps = res[0].get("timestamp") or []
                prev = _resolve_prev_close(meta, timestamps, closes)
                chg = (price / prev - 1) * 100 if (prev and prev > 0) else None
                hi50 = max(closes[-50:]) if len(closes) >= 2 else None
                lo50 = min(closes[-50:]) if len(closes) >= 2 else None
                # 5日變動：以「昨收」位置再往前 5 根完整日線
                if len(closes) >= 7 and _is_today_bar(meta, timestamps):
                    c5 = closes[-7]
                elif len(closes) >= 6:
                    c5 = closes[-6]
                else:
                    c5 = None
                chg5 = (price / c5 - 1) * 100 if (c5 and c5 > 0) else None
                return {
                    "price": price,
                    "prev_close": prev,
                    "chg_pct": chg,
                    "chg_5d_pct": chg5,
                    "hi_50d": hi50,
                    "lo_50d": lo50,
                    "currency": meta.get("currency"),
                    "ts": datetime.now(HKT).isoformat(timespec="minutes"),
                    "src": "yahoo",
                }
            except Exception:
                time.sleep(2.0)
                continue
        time.sleep(2.0)
    return None


def fetch_sina_index(sina_code):
    """新浪財經港股指數備源。sina_code 例：rt_hkHSI / rt_hkHSTECH / rt_hkHSCEI。
    回傳格式：var hq_str_rt_hkHSI="HSI,恒生指数,開,昨收,高,低,最新,漲跌額,漲跌幅%,...";
    最新價 idx=6、昨收 idx=3、漲跌幅% idx=8、52週高 idx=13、52週低 idx=14。
    """
    url = f"https://hq.sinajs.cn/list={urllib.parse.quote(sina_code)}"
    try:
        status, text = http_get(url, timeout=15,
                                headers={"Referer": "https://finance.sina.com.cn/",
                                         "Accept": "*/*"})
        if status != 200 or "=" not in text:
            return None
        payload = text.split("=", 1)[1].strip().strip('"').strip(";").strip('"')
        f = payload.split(",")
        if len(f) < 9 or not f[6]:
            return None
        price = float(f[6])
        prev = float(f[3]) if f[3] else None
        chg_pct = float(f[8]) if f[8] else None
        hi52 = float(f[13]) if len(f) > 13 and f[13] not in ("", "0", "0.000") else None
        lo52 = float(f[14]) if len(f) > 14 and f[14] not in ("", "0", "0.000") else None
        return {
            "price": price,
            "prev_close": prev,
            "chg_pct": chg_pct,
            "chg_5d_pct": None,
            "hi_50d": hi52,
            "lo_50d": lo52,
            "currency": "HKD",
            "ts": datetime.now(HKT).isoformat(timespec="minutes"),
            "src": "sina",
        }
    except Exception:
        return None


def fetch_coinbase():
    """Coinbase 現貨價（BTC 備源，無 key）。"""
    url = "https://api.coinbase.com/v2/prices/BTC-USD/spot"
    try:
        status, text = http_get(url, timeout=20)
        if status != 200:
            return None
        data = json.loads(text)
        amount = (data.get("data") or {}).get("amount")
        if not amount:
            return None
        return {
            "price": float(amount),
            "prev_close": None,
            "chg_pct": None,
            "chg_5d_pct": None,
            "hi_50d": None,
            "lo_50d": None,
            "currency": "USD",
            "ts": datetime.now(HKT).isoformat(timespec="minutes"),
            "src": "coinbase",
        }
    except Exception:
        return None


def fetch_coingecko():
    """CoinGecko BTC 備源。"""
    url = ("https://api.coingecko.com/api/v3/simple/price"
           "?ids=bitcoin&vs_currencies=usd&include_24hr_change=true")
    try:
        status, text = http_get(url, timeout=20)
        if status != 200:
            return None
        data = json.loads(text)
        btc = data.get("bitcoin") or {}
        price = btc.get("usd")
        if not price:
            return None
        chg24 = btc.get("usd_24h_change")
        return {
            "price": float(price),
            "prev_close": None,
            "chg_pct": float(chg24) if chg24 is not None else None,
            "chg_5d_pct": None,
            "hi_50d": None,
            "lo_50d": None,
            "currency": "USD",
            "ts": datetime.now(HKT).isoformat(timespec="minutes"),
            "src": "coingecko",
        }
    except Exception:
        return None


def fetch_erapi(currency):
    """open.er-api 匯率備源：回報 1 USD = X <currency>。"""
    url = "https://open.er-api.com/v6/latest/USD"
    try:
        status, text = http_get(url, timeout=20)
        if status != 200:
            return None
        data = json.loads(text)
        rate = (data.get("rates") or {}).get(currency)
        if not rate:
            return None
        # EUR/USD = 1 / (USD/EUR)
        return {
            "price": 1.0 / float(rate),
            "prev_close": None,
            "chg_pct": None,
            "chg_5d_pct": None,
            "hi_50d": None,
            "lo_50d": None,
            "currency": "USD",
            "ts": datetime.now(HKT).isoformat(timespec="minutes"),
            "src": "erapi",
        }
    except Exception:
        return None


def fetch_fred(series_id):
    """FRED 美債收益率備源（GitHub Actions 美國環境可用）。返回最新值。"""
    url = ("https://fred.stlouisfed.org/graph/fredgraph.csv"
           f"?id={urllib.parse.quote(series_id)}")
    try:
        status, text = http_get(url, timeout=25)
        if status != 200:
            return None
        lines = [ln for ln in text.strip().splitlines() if ln and "," in ln][1:]
        if not lines:
            return None
        last = lines[-1].split(",")
        if len(last) < 2 or last[1] in ("", "."):
            return None
        val = float(last[1])
        prev = None
        for ln in reversed(lines[:-1]):
            parts = ln.split(",")
            if len(parts) >= 2 and parts[1] not in ("", "."):
                prev = float(parts[1])
                break
        return {
            "price": val,
            "prev_close": prev,
            "chg_pct": ((val / prev) - 1) * 100 if prev else None,
            "chg_5d_pct": None,
            "hi_50d": None,
            "lo_50d": None,
            "currency": "%",
            "ts": datetime.now(HKT).isoformat(timespec="minutes"),
            "src": "fred",
        }
    except Exception:
        return None


def fetch_quote(q):
    """依設定抓取單一標的：Yahoo 主源（失敗冷卻後再試一次）→ 備源 → 返回 dict 或含 MISSING 的佔位。"""
    try:
        y = fetch_yahoo(q["yahoo"])
        if not y:
            time.sleep(5.0)  # 冷卻後二次重試（Yahoo 對連發請求會臨時限流）
            y = fetch_yahoo(q["yahoo"])
        if y:
            return {**q, **y}
    except Exception:
        pass
    fb = q.get("fallback")
    if fb:
        fbs = fb if isinstance(fb, list) else [fb]
        for f in fbs:
            kind = f[0]
            try:
                if kind == "sina":
                    r = fetch_sina_index(f[1])
                elif kind == "coinbase":
                    r = fetch_coinbase()
                elif kind == "coingecko":
                    r = fetch_coingecko()
                elif kind == "erapi":
                    r = fetch_erapi(f[1])
                elif kind == "fred":
                    r = fetch_fred(f[1])
                else:
                    r = None
                if r:
                    return {**q, **r}
            except Exception:
                continue
    return {**q, "price": None, "prev_close": None, "chg_pct": None,
            "chg_5d_pct": None, "hi_50d": None, "lo_50d": None,
            "currency": None, "ts": None, "src": None}


def fetch_southbound():
    """東財南向資金（滬股通+深股通淨買入，單位：億元人民幣）。失敗回 None。"""
    url = ("https://push2his.eastmoney.com/api/qt/kamt/get"
           "?fields1=f1,f2,f3,f4&fields2=f51,f52,f53,f54,f55,f56")
    try:
        status, text = http_get(url, timeout=15, headers={"Referer": "https://data.eastmoney.com/"})
        if status != 200:
            return None
        data = json.loads(text)
        d = (data.get("data") or {})
        sh = d.get("sh2hk") or {}
        sz = d.get("sz2hk") or {}
        net_sh = sh.get("dayNetAmtIn")
        net_sz = sz.get("dayNetAmtIn")
        if net_sh in (None, "-") and net_sz in (None, "-"):
            return None
        net_sh = float(net_sh) if net_sh not in (None, "-") else 0.0
        net_sz = float(net_sz) if net_sz not in (None, "-") else 0.0
        total_wan = net_sh + net_sz          # 單位：萬元
        return {
            "sh": net_sh / 10000.0,          # 億元
            "sz": net_sz / 10000.0,
            "total": total_wan / 10000.0,
            "date": sh.get("date2") or sz.get("date2") or "",
            "src": "eastmoney",
        }
    except Exception:
        return None


def fetch_fmp_calendar(fmp_key, kind, date_from, date_to):
    """FMP 日曆（選配）：kind ∈ {earnings, economic}。失敗回 None。"""
    url = (f"https://financialmodelingprep.com/stable/{kind}-calendar"
           f"?from={date_from}&to={date_to}&apikey={urllib.parse.quote(fmp_key)}")
    try:
        status, text = http_get(url, timeout=25)
        if status != 200:
            return None
        return json.loads(text)
    except Exception:
        return None


# ---------------------------------------------------------------------------
# 簡報組裝與 AI 生成
# ---------------------------------------------------------------------------


def build_data_snapshot(quotes, southbound, fmp_key):
    """收集全部數據，輸出結構化 dict（用於 prompt 與 JSON 存檔）。"""
    qs = {}
    for q in quotes:
        d = fetch_quote(q)
        qs[d["key"]] = {
            "name": d["name"],
            "price": d["price"],
            "prev_close": d["prev_close"],
            "chg_pct": d["chg_pct"],
            "chg_5d_pct": d["chg_5d_pct"],
            "hi_50d": d["hi_50d"],
            "lo_50d": d["lo_50d"],
            "currency": d["currency"],
            "src": d["src"],
            "ts": d["ts"],
        }
        time.sleep(1.2)  # 慢速取數，避免 Yahoo 限流

    cal = {"earnings": [], "economic": []}
    if fmp_key:
        today = datetime.now(HKT).date()
        tom = today + timedelta(days=1)
        try:
            er = fetch_fmp_calendar(fmp_key, "earnings", tom.isoformat(), tom.isoformat())
            if isinstance(er, list):
                for it in er[:25]:
                    sym = it.get("symbol") or it.get("ticker")
                    if sym:
                        cal["earnings"].append({
                            "date": it.get("date", ""),
                            "symbol": sym,
                            "name": it.get("name", ""),
                            "time": it.get("time", ""),
                        })
        except Exception:
            pass
        try:
            ec = fetch_fmp_calendar(fmp_key, "economic", tom.isoformat(), tom.isoformat())
            if isinstance(ec, list):
                for it in ec[:25]:
                    if it.get("event"):
                        cal["economic"].append({
                            "date": it.get("date", ""),
                            "event": it.get("event", ""),
                            "country": it.get("country", ""),
                            "impact": it.get("impact", ""),
                            "actual": it.get("actual"),
                            "forecast": it.get("forecast"),
                            "previous": it.get("previous"),
                        })
        except Exception:
            pass

    # FOMC 已知會議補充（明日是否為 FOMC 日）
    tom = (datetime.now(HKT).date() + timedelta(days=1)).isoformat()
    if tom in FOMC_2026:
        cal["economic"].append({
            "date": tom, "event": "FOMC 利率決議（預定）", "country": "US",
            "impact": "high", "actual": None, "forecast": None, "previous": None,
        })

    return {
        "generated_at_hkt": datetime.now(HKT).isoformat(timespec="seconds"),
        "quotes": qs,
        "southbound": southbound,
        "calendar_tomorrow": cal,
        "holidays": {
            "us_today": is_holiday("US", datetime.now(HKT).date()),
            "hk_today": is_holiday("HK", datetime.now(HKT).date()),
        },
    }


def is_holiday(market, date_obj):
    """休市判斷：週末或內置假日表命中。美股以美東日期計（香港 20:30 = 美東同日 8:30）。"""
    if date_obj.weekday() >= 5:
        return True
    iso = date_obj.isoformat()
    if market == "US":
        return iso in US_HOLIDAYS_2026
    return iso in HK_HOLIDAYS_2026


def fmt_num(v, digits=2):
    if v is None:
        return MISSING
    try:
        return f"{float(v):,.{digits}f}"
    except (TypeError, ValueError):
        return str(v)


def fmt_pct(v):
    if v is None:
        return MISSING
    try:
        return f"{float(v):+.2f}%"
    except (TypeError, ValueError):
        return str(v)


def build_prompt(snap):
    """把數據快照組裝成 AI prompt。"""
    q = snap["quotes"]
    rows = []
    for key, order in [
        ("ES_F", "美股期貨"), ("NQ_F", None), ("YM_F", None),
        ("SPX", "美股指數"), ("IXIC", None), ("DJI", None), ("VIX", None),
        ("HSI", "港股"), ("HSTECH", None), ("HSCEI", None),
        ("GOLD", "黃金/美元/歐元"), ("DXY", None), ("EURUSD", None),
        ("BTC", "比特幣"),
        ("US10Y", "美債收益率"), ("US2Y", None), ("US5Y", None),
        ("WTI", "大宗商品"), ("BRENT", None), ("COPPER", None),
    ]:
        d = q[key]
        label = order if order else ""
        rows.append(
            f"- {label + '：' if label else ''}{d['name']} | 最新 {fmt_num(d['price'])} "
            f"| 單日 {fmt_pct(d['chg_pct'])} | 5日 {fmt_pct(d['chg_5d_pct'])} "
            f"| 50日高/低 {fmt_num(d['hi_50d'])} / {fmt_num(d['lo_50d'])} | 來源 {d['src'] or '無'}"
        )

    sb = snap.get("southbound")
    if sb:
        sb_text = (f"南向資金（{sb['date']}）：滬股通淨買 {fmt_num(sb['sh'])} 億元、"
                   f"深股通淨買 {fmt_num(sb['sz'])} 億元、合計 {fmt_num(sb['total'])} 億元（來源：東方財富）")
    else:
        sb_text = MISSING

    us_hol = snap["holidays"]["us_today"]
    hk_hol = snap["holidays"]["hk_today"]
    hol_text = (
        f"美股今日是否休市：{'是' if us_hol else '否'}（依 2026 官方假日表＋週末）；"
        f"港股今日是否休市：{'是' if hk_hol else '否'}"
    )

    cal = snap["calendar_tomorrow"]
    cal_text = "（未取得）"
    if cal["economic"] or cal["earnings"]:
        parts = []
        if cal["economic"]:
            parts.append("經濟事件：" + "；".join(
                f"{c.get('event')}（{c.get('country')}，影響{c.get('impact')}）預期{c.get('forecast') if c.get('forecast') is not None else 'N/A'} 前值{c.get('previous') if c.get('previous') is not None else 'N/A'}"
                for c in cal["economic"][:20]))
        if cal["earnings"]:
            parts.append("財報：" + "；".join(
                f"{e['symbol']}{('（' + e['name'] + '）') if e.get('name') else ''}{(' ' + e['time']) if e.get('time') else ''}"
                for e in cal["earnings"][:25]))
        cal_text = "；".join(parts)

    data_json = json.dumps(snap, ensure_ascii=False, indent=1)

    prompt = f"""你是一名專業的金融市場分析師，請根據以下「實時市場數據」生成一份繁體中文的《美股盤前綜合簡報》，用於發送給 Discord 投資社群。

【硬性要求】
1. 所有數字必須完全來自下方提供之數據，嚴禁自行編造任何價格、漲跌幅或事件。數據中某欄位為 {MISSING} 時，在正文對應位置明確標註「{MISSING}」，不得留白、不得虛構。
2. 全文使用繁體中文。
3. 輸出格式（Markdown）嚴格依以下結構：

# 【市場簡報】{snap['generated_at_hkt'][:10]}｜美股盤前綜合簡報

## TL;DR（核心總結）
- 用 3~5 行點出：今日核心矛盾、最重要風險、明日關注點。結論前置。

## 行情速覽表
| 資產 | 最新水平 | 單日變動 | 5日變動 | 關鍵支撐/壓力位 |
（逐行列出下方數據中的所有資產；支撐/壓力位請參考 50 日高/低點與合理整數關口，若數據缺失則填「{MISSING}」）

## 1. 美股盤前簡報
概述美股期貨/盤前表現、VIX 情緒、當日重要經濟數據與市場焦點事件。先下結論再展開。

## 2. 港股盤後分析
總結今日港股收盤表現（恒指、恒生科技、國企）、板塊與資金面（南向資金）、重點個股新聞與明日關注點。先下結論再展開。若港股今日休市，只給簡短休市提示並引用最近交易日數據。

## 3. 黃金、美元、歐元分析
黃金現貨/期貨走勢、美元指數、EUR/USD 近期與當日走勢、關鍵價位與驅動因素。先下結論再展開。

## 4. 比特幣分析
BTC/USD 最新價格、當日與近期走勢、關鍵價位、驅動因素與風險提示。先下結論再展開。

## 5. 美債收益率分析
美國 10 年與 2 年國債收益率最新水平與變動、10Y-2Y 利差及對風險資產的影響。先下結論再展開。

## 6. 大宗商品分析
原油（WTI/布倫特）、銅等主要商品的當日/近期表現與驅動因素。先下結論再展開。

## 風險提示
集中彙總：宏觀、地緣、流動性、加密貨幣風險，4~8 條，每條一行「- 」開頭。

## 明日財報 & 經濟日曆（香港時間）
- 依下方「明日日曆」如實列出；未取得則寫「{MISSING}」。

---
【市場狀態】{hol_text}
【明日日曆（香港時間）】{cal_text}
【南向資金】{sb_text}
【數據時點】{snap['generated_at_hkt']}（香港時間）

【行情逐行】
{chr(10).join(rows)}

【原始數據 JSON】
{data_json}

請直接輸出完整簡報 Markdown，不要輸出任何額外說明。"""

    return prompt


def call_nvidia(prompt, api_key):
    """呼叫 NVIDIA nemotron-3-ultra-550b-a55b（OpenAI 相容）。返回正文明文。"""
    payload = {
        "model": NVIDIA_MODEL,
        "messages": [
            {"role": "system", "content": "你是一位嚴謹的繁體中文金融市場分析師，只依據提供的數據作答，絕不編造。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.5,
        "top_p": 0.95,
        "max_tokens": 16384,
        "chat_template_kwargs": {"enable_thinking": True},
    }
    data = http_post_json(NVIDIA_URL, payload, headers={"Authorization": f"Bearer {api_key}"})
    try:
        msg = data["choices"][0]["message"]
        content = msg.get("content") or ""
    except (KeyError, IndexError, TypeError):
        raise RuntimeError(f"NVIDIA API 回傳異常: {json.dumps(data, ensure_ascii=False)[:500]}")
    if not content.strip():
        raise RuntimeError("NVIDIA API 回傳空內容")
    return content.strip()


# ---------------------------------------------------------------------------
# Discord 推送
# ---------------------------------------------------------------------------


def extract_section(md, header):
    """從簡報 Markdown 提取「## header...」段落的文字（供 Discord 摘要）。
    支援標題帶後綴（如「## TL;DR（核心總結）」）。"""
    m = re.search(rf"##\s*{re.escape(header)}[^\n]*\n(.*?)(?=\n##\s|\Z)", md, re.S)
    return m.group(1).strip() if m else ""


def build_embed(md, brief_date):
    """將簡報轉成 Discord Embed（單一 embed）。
    依用戶要求僅顯示「美股盤前簡報」＋「核心總結（TL;DR）」兩塊內容，
    其餘章節（行情速覽、港股、比特幣、美債、大宗商品、風險提示、明日日曆）請用戶查看附件。
    Discord 限制：title≤256、description≤4096、field name≤256、value≤1024、
    fields≤25、footer≤2048、embed 合計≤6000 字元——全部強制保護。"""
    tldr = extract_section(md, "TL;DR")
    premarket = extract_section(md, "1. 美股盤前簡報")

    desc_lines = [ln.lstrip("- ").strip() for ln in tldr.splitlines() if ln.strip()]
    desc = "\n".join(desc_lines)[:4096] or "（本日無核心總結內容）"

    fields = []
    if premarket and premarket not in (MISSING, "【數據暫未獲取】"):
        p_lines = [ln.strip() for ln in premarket.splitlines() if ln.strip()]
        value = "\n".join(p_lines[:14])[:1024]
        fields.append({"name": "美股盤前簡報", "value": value or "（無內容）", "inline": False})

    embed = {
        "title": f"美股盤前簡報｜{brief_date}",
        "description": desc,
        "color": 0x3498DB,  # 專業藍
        "fields": fields[:25],
        "footer": {"text": "完整報告見附件（.md）｜數據來源：Yahoo / 新浪 / 東方財富 / FRED"},
    }

    # 合計 ≤6000 字元保護：超限時依序截斷欄位值與描述
    total = (len(embed["title"]) + len(embed["description"]) + len(embed["footer"]["text"])
             + sum(len(f["name"]) + len(f["value"]) for f in embed["fields"]))
    over = total - 6000
    if over > 0:
        for f in embed["fields"]:
            if over <= 0:
                break
            cut = min(len(f["value"]), over)
            f["value"] = f["value"][:len(f["value"]) - cut] + "…"
            over -= cut
        if over > 0:
            embed["description"] = embed["description"][:max(0, len(embed["description"]) - over)] + "…"
    return embed


def build_discord_payload(md, brief_date):
    """組裝 Discord Webhook payload：content（≤2000）＋ embeds（≤6000）。"""
    embed = build_embed(md, brief_date)
    content = f"美股盤前簡報 {brief_date}｜核心總結與盤前分析見下方，完整報告見附件"
    return {"content": content[:2000], "embeds": [embed]}


def send_discord(webhook_url, content, embeds, file_path):
    """推送 Discord（multipart：payload_json＋完整報告附件）。
    僅發送摘要 Embed 與附件；絕不把建置日誌等冗長內容發送至頻道。"""
    payload_json = json.dumps({"content": content, "embeds": embeds}, ensure_ascii=False)
    boundary = "----DoubaoBriefing" + str(int(time.time() * 1000))
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    fname = os.path.basename(file_path)

    parts = []
    # payload_json 欄位（含 content 與 embeds）
    parts.append(
        f"--{boundary}\r\n"
        'Content-Disposition: form-data; name="payload_json"\r\n'
        "Content-Type: application/json\r\n\r\n"
        f"{payload_json}\r\n"
    )
    # 附件欄位
    parts.append(
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'
        "Content-Type: text/markdown\r\n\r\n"
    )
    body = "".join(parts).encode("utf-8") + file_bytes + f"\r\n--{boundary}--\r\n".encode("utf-8")

    req = urllib.request.Request(
        webhook_url, data=body, method="POST",
        headers={
            "Content-Type": f"multipart/form-data; boundary={boundary}",
            "User-Agent": UA,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return resp.status
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Discord 推送失敗 HTTP {e.code}: {err_body}")


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description="美股盤前綜合簡報（GitHub Actions / 本機）")
    ap.add_argument("--dry-run", action="store_true", help="只抓數據並輸出快照與 prompt，不呼叫 AI、不推 Discord")
    ap.add_argument("--no-discord", action="store_true", help="生成簡報但不推送 Discord")
    args = ap.parse_args()

    nvidia_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    fmp_key = os.environ.get("FMP_API_KEY", "").strip()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print("==> 抓取市場數據…", flush=True)
    southbound = fetch_southbound()
    snap = build_data_snapshot(QUOTES, southbound, fmp_key)

    data_path = os.path.join(OUTPUT_DIR, "market_data.json")
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)

    prompt = build_prompt(snap)
    prompt_path = os.path.join(OUTPUT_DIR, "prompt.txt")
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)

    missing = [k for k, v in snap["quotes"].items() if v.get("price") is None]
    print(f"==> 數據抓取完成：{len(snap['quotes']) - len(missing)}/{len(snap['quotes'])} 項成功；"
          f"缺失：{', '.join(missing) if missing else '無'}", flush=True)

    brief_date = snap["generated_at_hkt"][:10]
    out_md = os.path.join(OUTPUT_DIR, f"美股盤前簡報_{brief_date}.md")

    if args.dry_run:
        print(f"==> Dry-run 完成。數據快照：{data_path}；Prompt：{prompt_path}")
        print("    未呼叫 AI、未推送 Discord。")
        return

    if not nvidia_key:
        print("錯誤：缺少環境變數 NVIDIA_API_KEY（可用 --dry-run 先行測試數據抓取）。", file=sys.stderr)
        sys.exit(1)

    print("==> 呼叫 NVIDIA nemotron-3-ultra-550b-a55b 生成簡報…", flush=True)
    md = call_nvidia(prompt, nvidia_key)
    with open(out_md, "w", encoding="utf-8") as f:
        f.write(md + "\n")
    print(f"==> 簡報已生成：{out_md}（{len(md)} 字元）", flush=True)

    if args.no_discord:
        print("==> --no-discord：跳過 Discord 推送。")
        return

    if not discord_url:
        print("警告：缺少環境變數 DISCORD_WEBHOOK_URL，已跳過 Discord 推送（簡報仍保存在 output/）。",
              file=sys.stderr)
        return

    print("==> 推送 Discord（Embed 摘要＋完整報告附件）…", flush=True)
    payload = build_discord_payload(md, brief_date)
    status = send_discord(discord_url, payload["content"], payload["embeds"], out_md)
    print(f"==> Discord 推送成功（HTTP {status}）。", flush=True)


if __name__ == "__main__":
    main()
