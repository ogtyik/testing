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
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timedelta, timezone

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
    {"key": "SOX",       "name": "費城半導體指數", "yahoo": "^SOX",       "fallback": None},
    # --- 港股 ---
    {"key": "HSI",       "name": "恒生指數",       "yahoo": "^HSI",       "fallback": ("sina", "rt_hkHSI")},
    {"key": "HSTECH",    "name": "恒生科技指數",   "yahoo": "^HSTECH",    "fallback": ("sina", "rt_hkHSTECH")},
    {"key": "HSCEI",     "name": "恒生國企指數",   "yahoo": "^HSCE",      "fallback": ("sina", "rt_hkHSCEI")},
    # --- 亞洲其他 ---
    {"key": "N225",      "name": "日經225指數",    "yahoo": "^N225",      "fallback": None},
    # --- 黃金 / 美元 / 歐元 ---
    {"key": "GOLD",      "name": "COMEX黃金期貨",  "yahoo": "GC=F",       "fallback": None},
    {"key": "DXY",       "name": "美元指數",       "yahoo": "DX-Y.NYB",   "fallback": None},
    {"key": "EURUSD",    "name": "EUR/USD",        "yahoo": "EURUSD=X",   "fallback": ("erapi", "EUR", None)},
    {"key": "USDJPY",    "name": "USD/JPY",        "yahoo": "JPY=X",      "fallback": None},
    # --- 比特幣 ---
    {"key": "BTC",       "name": "比特幣",         "yahoo": "BTC-USD",    "fallback": [("coinbase",), ("coingecko",)]},
    # --- 美債收益率 ---
    {"key": "US10Y",     "name": "美債10年收益率", "yahoo": "^TNX",       "fallback": ("fred", "DGS10")},
    {"key": "US2Y",      "name": "美債2年收益率",  "yahoo": None,         "fallback": ("fred", "DGS2")},
    {"key": "US5Y",      "name": "美債5年收益率",  "yahoo": "^FVX",       "fallback": None},
    {"key": "US30Y",     "name": "美債30年收益率", "yahoo": "^TYX",       "fallback": ("fred", "DGS30")},
    # --- 大宗商品 ---
    {"key": "WTI",       "name": "WTI原油期貨",    "yahoo": "CL=F",       "fallback": None},
    {"key": "BRENT",     "name": "布倫特原油期貨", "yahoo": "BZ=F",       "fallback": None},
    {"key": "COPPER",    "name": "COMEX銅期貨",    "yahoo": "HG=F",       "fallback": None},
    {"key": "NG",        "name": "天然氣期貨",     "yahoo": "NG=F",       "fallback": None},
]

# ---------------------------------------------------------------------------
# 假日計算（美股依 NYSE 標準規則逐年自動推算，2027+ 亦有效；
# 港股固定假日規則化＋農曆/官方補假人工表——農曆無法規則推算，需每年依官方公佈更新）
# ---------------------------------------------------------------------------


def _weekday_observed(year, month, day):
    """美股固定日期假日規則：落在週六→提前至週五；落在週日→順延至週一。"""
    d = date(year, month, day)
    if d.weekday() == 5:
        return d - timedelta(days=1)
    if d.weekday() == 6:
        return d + timedelta(days=1)
    return d


def _nth_weekday(year, month, weekday, n):
    """某年某月的第 n 個 weekday（0=週一）。"""
    d = date(year, month, 1)
    offset = (weekday - d.weekday()) % 7
    return d + timedelta(days=offset + 7 * (n - 1))


def _last_weekday(year, month, weekday):
    """某年某月的最後一個 weekday（0=週一）。"""
    if month == 12:
        d = date(year + 1, 1, 1) - timedelta(days=1)
    else:
        d = date(year, month + 1, 1) - timedelta(days=1)
    offset = (d.weekday() - weekday) % 7
    return d - timedelta(days=offset)


def _easter_sunday(year):
    """Anonymous Gregorian 復活節算法（1583 後適用），返回復活節週日日期。"""
    a = year % 19
    b = year // 100
    c = year % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    month = (h + l - 7 * m + 114) // 31
    day = (h + l - 7 * m + 114) % 31 + 1
    return date(year, month, day)


def us_holidays(year):
    """NYSE 標準休市日（美東日期），逐年自動推算，涵蓋 2027 及之後年份。"""
    hs = {
        _weekday_observed(year, 1, 1),                    # 新年
        _nth_weekday(year, 1, 0, 3),                      # 馬丁路德金紀念日
        _nth_weekday(year, 2, 0, 3),                      # 總統日（華盛頓誕辰）
        _easter_sunday(year) - timedelta(days=2),         # 耶穌受難日
        _last_weekday(year, 5, 0),                        # 陣亡將士紀念日
        _weekday_observed(year, 6, 19),                   # 六月節
        _weekday_observed(year, 7, 4),                    # 獨立日
        _nth_weekday(year, 9, 0, 1),                      # 勞動節
        _nth_weekday(year, 11, 3, 4),                     # 感恩節（11月第四個週四）
        _weekday_observed(year, 12, 25),                  # 聖誕節
    }
    return {d.isoformat() for d in hs}


# 港股農曆/官方補假人工表（逐年維護；固定假日由 hk_holidays 規則生成，不需在此收錄）
HK_LUNAR_HOLIDAYS = {
    2026: {"2026-02-16", "2026-02-17", "2026-02-18", "2026-02-19",
           "2026-04-03", "2026-04-04", "2026-04-06", "2026-05-25",
           "2026-12-28"},
}


def hk_holidays(year):
    """港股休市日（iso 字符串集合）：固定假日規則（元旦/勞動節/特區成立日/國慶及翌日/聖誕節）
    ＋農曆及官方補假人工表。"""
    hs = {
        _weekday_observed(year, 1, 1).isoformat(),     # 元旦
        _weekday_observed(year, 5, 1).isoformat(),     # 勞動節
        _weekday_observed(year, 7, 1).isoformat(),     # 香港特區成立紀念日
        _weekday_observed(year, 10, 1).isoformat(),    # 國慶日
        _weekday_observed(year, 10, 2).isoformat(),    # 國慶翌日
        _weekday_observed(year, 12, 25).isoformat(),   # 聖誕節
    }
    # 農曆及官方補假人工表；未收錄年份僅對「當年及未來」警告（歷史年份如 2025 不重複提醒，避免告警疲勞）
    lunar = HK_LUNAR_HOLIDAYS.get(year)
    if lunar is None:
        if year >= datetime.now(HKT).year:
            log(f"[警告] 港股 {year} 年農曆/補假表未收錄，休市判斷僅含固定假日", "WARN")
        lunar = set()
    hs |= set(lunar)
    return hs

# 2026 年 FOMC 會議日期（公開已知，用於經濟日曆補充）
FOMC_2026 = {
    "2026-01-28", "2026-03-18", "2026-04-29", "2026-06-17",
    "2026-07-29", "2026-09-16", "2026-10-28", "2026-12-09",
}

MISSING = "【數據暫未獲取】"

# ---------------------------------------------------------------------------
# 基礎網路工具（純標準庫）
# ---------------------------------------------------------------------------

# 節流（並行抓取共用）：按目標 host 分片，不同 host 可同時發送、同一 host 限速
# （每 host 請求間隔 ≥0.5 秒 = 2 QPS，約為舊串行 1.2s（0.83 QPS）的 2.4 倍，屬可控範圍）。
# Yahoo 雙主機（query1/query2）各自計速，20 標的跨源抓取可真正並行。
MIN_REQ_INTERVAL = 0.5
_THROTTLE_GUARD = threading.Lock()
_THROTTLE = {}  # host → [last_ts, lock]

# 診斷：--debug KEY 時記錄每次 HTTP 請求（時間, 線程ID, status/錯誤, 響應長度, url）
DEBUG_KEYS = set()
_HTTP_LOG = []
_HTTP_LOG_LOCK = threading.Lock()


def log(msg, level="INFO"):
    """帶香港時間戳的日誌（取代裸 print，Actions 日誌可讀性更好）。"""
    print(f"[{datetime.now(HKT).strftime('%Y-%m-%d %H:%M:%S')}] [{level}] {msg}", flush=True)


def _throttle_for(url):
    """按 host 限速：持該 host 專用鎖 sleep，不阻塞其他 host 的請求。"""
    host = urllib.parse.urlsplit(url).netloc
    with _THROTTLE_GUARD:
        if host not in _THROTTLE:
            _THROTTLE[host] = [[0.0], threading.Lock()]
    state, lock = _THROTTLE[host]
    with lock:
        now = time.time()
        wait = state[0] + MIN_REQ_INTERVAL - now
        if wait > 0:
            time.sleep(wait)
        state[0] = time.time()


def _log_http(t, status, length, url):
    with _HTTP_LOG_LOCK:
        _HTTP_LOG.append((t, threading.get_ident(), status, length, url))
        if len(_HTTP_LOG) > 1000:
            del _HTTP_LOG[:len(_HTTP_LOG) - 1000]


def http_get(url, timeout=20, headers=None, retries=2, backoff=2.0, encoding="utf-8"):
    """GET 請求：帶重試與退避。返回 (status, text)。
    403 視為硬性拒絕（封鎖/crumb 問題），不重試；僅對 429 / 5xx 退避重試。
    並行模式下由 _throttle_for 按 host 節流（同 host 每請求 ≥0.5s）。"""
    _throttle_for(url)
    t0 = time.time()
    hdrs = {"User-Agent": UA, "Accept": "application/json,text/plain,*/*",
            "Accept-Language": "zh-TW,zh;q=0.9,en;q=0.8"}
    if headers:
        hdrs.update(headers)
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, headers=hdrs)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = resp.read().decode(encoding, errors="replace")
                _log_http(t0, resp.status, len(data), url)
                return resp.status, data
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            _log_http(t0, e.code, 0, url)
            if e.code == 403:  # 硬性拒絕：重試無意義
                return e.code, ""
            if e.code == 429 or 500 <= e.code < 600:
                time.sleep(backoff * (attempt + 1))
                continue
            return e.code, ""
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            _log_http(t0, f"{type(e).__name__}", 0, url)
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"GET 失敗 [{url}] -> {last_err}")


def http_post_json(url, payload, headers=None, timeout=180, retries=0, backoff=5.0):
    """POST JSON：返回解析後的 dict。可選退避重試（對 429/5xx，供 NVIDIA 等長耗時接口）。"""
    hdrs = {"User-Agent": UA, "Content-Type": "application/json", "Accept": "application/json"}
    if headers:
        hdrs.update(headers)
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    last_err = None
    for attempt in range(retries + 1):
        try:
            req = urllib.request.Request(url, data=body, headers=hdrs, method="POST")
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            return json.loads(raw)
        except urllib.error.HTTPError as e:
            last_err = f"HTTP {e.code}"
            if e.code == 403 or attempt >= retries:
                break
            time.sleep(backoff * (attempt + 1))
        except Exception as e:
            last_err = f"{type(e).__name__}: {e}"
            if attempt >= retries:
                break
            time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"POST 失敗 [{url}] -> {last_err}")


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
    """昨收：以歷史日線為準（meta.chartPreviousClose 不可靠，一律不使用）。
    今日 bar 存在 → 倒數第二根為昨收；今日 bar 未生成 → 最後一根即昨收；
    日線不足 2 根時回傳 None（該標的視為無法計算漲跌）。"""
    if len(closes) >= 2:
        if _is_today_bar(meta, timestamps):
            return closes[-2]
        return closes[-1]
    return None


def fetch_yahoo(sym):
    """Yahoo chart API：返回 {price, prev_close, chg_pct, chg_5d_pct, hi_50d, lo_50d, currency, ts} 或 None。
    處理：雙主機（每主機僅試 1 次）、403/429/5xx 由 http_get 內部退避。
    單日/5日漲跌一律由歷史日線 bars 計算，不信任 chartPreviousClose；50日高低用 high/low 極值。"""
    enc = urllib.parse.quote(sym, safe="")
    hosts = ["query1", "query2"]
    for host in hosts:
        url = f"https://{host}.finance.yahoo.com/v8/finance/chart/{enc}?interval=1d&range=3mo"
        try:
            status, text = http_get(url, timeout=20, retries=1, backoff=3.0)
            if status != 200 or not text:
                continue
            data = json.loads(text)
            res = data.get("chart", {}).get("result")
            if not res:
                continue
            meta = res[0].get("meta", {})
            price = meta.get("regularMarketPrice")
            if price is None:
                continue
            quotes = res[0].get("indicators", {}).get("quote", [{}])[0]
            closes = [c for c in (quotes.get("close") or []) if c is not None]
            highs = [h for h in (quotes.get("high") or []) if h is not None]
            lows = [l for l in (quotes.get("low") or []) if l is not None]
            timestamps = res[0].get("timestamp") or []
            prev = _resolve_prev_close(meta, timestamps, closes)
            chg = (price / prev - 1) * 100 if (prev and prev > 0) else None
            hi50 = max(highs[-50:]) if len(highs) >= 2 else None
            lo50 = min(lows[-50:]) if len(lows) >= 2 else None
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
            continue
    return None


def fetch_sina_index(sina_code):
    """新浪財經港股指數備源。sina_code 例：rt_hkHSI / rt_hkHSTECH / rt_hkHSCEI。
    回傳格式：var hq_str_rt_hkHSI="HSI,恒生指数,開,昨收,高,低,最新,漲跌額,漲跌幅%,...";
    最新價 idx=6、昨收 idx=3、漲跌幅% idx=8、52週高 idx=13、52週低 idx=14。
    注意：新浪只有 52 週高低、無 50 日高低，故 hi_50d/lo_50d 回傳 None（避免語義誤標），
    52 週區間另以 hi_52w/lo_52w 回傳，由表格/prompt 誠實標註。"""
    url = f"https://hq.sinajs.cn/list={urllib.parse.quote(sina_code)}"
    try:
        status, text = http_get(url, timeout=15,
                                headers={"Referer": "https://finance.sina.com.cn/",
                                         "Accept": "*/*"},
                                encoding="gbk")  # 新浪回傳 GBK；數字欄位不受影響，中文名可正常解讀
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
            "hi_50d": None,
            "lo_50d": None,
            "hi_52w": hi52,
            "lo_52w": lo52,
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
    """FRED 美債收益率備源（GitHub Actions 美國環境可用）。返回最新值。
    CSV 首行必須為 DATE,<series>，否則視為維護頁/錯誤頁而失敗。"""
    url = ("https://fred.stlouisfed.org/graph/fredgraph.csv"
           f"?id={urllib.parse.quote(series_id)}")
    try:
        status, text = http_get(url, timeout=25)
        if status != 200:
            return None
        lines = [ln for ln in text.strip().splitlines() if ln and "," in ln]
        if not lines or not lines[0].startswith("DATE,"):
            return None  # 非 CSV（HTML 錯誤頁等）
        rows = lines[1:]
        if not rows:
            return None
        last = rows[-1].split(",")
        if len(last) < 2 or last[1] in ("", "."):
            return None
        val = float(last[1])
        prev = None
        for ln in reversed(rows[:-1]):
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


# sanity check：價格必須為正、漲跌幅不得誇張（BTC/NG 天然氣放寬至 40——冬季天氣/颶風單日波動可超 20%）、50日高≥低
CHG_ABS_MAX = 20.0
CHG_ABS_MAX_LOOSE = 40.0
LOOSE_CHG_KEYS = {"BTC", "NG"}


def _sane(data):
    """數值合理性檢查。data 為 fetch 函數返回 dict（含 price/chg_pct/hi_50d/lo_50d）。"""
    price = data.get("price")
    if price is None or price <= 0:
        return False
    chg = data.get("chg_pct")
    if chg is not None:
        lim = CHG_ABS_MAX_LOOSE if data.get("key") in LOOSE_CHG_KEYS else CHG_ABS_MAX
        if not (-lim <= chg <= lim):
            return False
    hi, lo = data.get("hi_50d"), data.get("lo_50d")
    if hi is not None and lo is not None and hi < lo:
        return False
    hi52, lo52 = data.get("hi_52w"), data.get("lo_52w")
    if hi52 is not None and lo52 is not None and hi52 < lo52:
        return False
    return True


def fetch_quote(q):
    """依設定抓取單一標的：Yahoo 主源（yahoo=None 時跳過）→ 備源 → 返回 dict 或含 MISSING 的佔位。
    所有來源結果皆經數值 sanity check，異常視為失敗並嘗試下一來源。
    Yahoo 的重試與退避由 fetch_yahoo/http_get 內部處理，此處不再外層重試。
    標的在 DEBUG_KEYS 時（--debug），逐來源打印決策與期間 HTTP 記錄。"""
    debug = q["key"] in DEBUG_KEYS
    t0 = time.time()
    if q.get("yahoo"):
        try:
            y = fetch_yahoo(q["yahoo"])
            if y and _sane({**q, **y}):
                if debug:
                    log(f"[debug] {q['key']}: Yahoo 成功 price={y.get('price')} chg={y.get('chg_pct')}", "DEBUG")
                return {**q, **y}
            if debug:
                log(f"[debug] {q['key']}: Yahoo {q['yahoo']} 失敗或未通過 sanity"
                    f"（price={y and y.get('price')} chg={y and y.get('chg_pct')}）", "DEBUG")
        except Exception as e:
            if debug:
                log(f"[debug] {q['key']}: Yahoo 例外 {type(e).__name__}: {e}", "DEBUG")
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
                if r and _sane({**q, **r}):
                    if debug:
                        log(f"[debug] {q['key']}: 備源 {kind} 成功 price={r.get('price')} chg={r.get('chg_pct')}", "DEBUG")
                    return {**q, **r}
                if debug:
                    log(f"[debug] {q['key']}: 備源 {kind} 失敗或未通過 sanity"
                        f"（price={r and r.get('price')} chg={r and r.get('chg_pct')}）", "DEBUG")
            except Exception as e:
                if debug:
                    log(f"[debug] {q['key']}: 備源 {kind} 例外 {type(e).__name__}: {e}", "DEBUG")
    if debug:
        # 同線程 + 時間窗雙重過濾，避免並行模式下抓到其他標的的請求
        tid = threading.get_ident()
        with _HTTP_LOG_LOCK:
            recs = [(s, l, u) for (t, tid2, s, l, u) in _HTTP_LOG
                    if tid2 == tid and t0 <= t <= time.time()]
        log(f"[debug] {q['key']}: 全部來源失敗；期間本線程 HTTP 記錄：{recs}", "DEBUG")
    return {**q, "price": None, "prev_close": None, "chg_pct": None,
            "chg_5d_pct": None, "hi_50d": None, "lo_50d": None,
            "hi_52w": None, "lo_52w": None,
            "currency": None, "ts": None, "src": None}


def fetch_southbound():
    """東財南向資金（滬股通+深股通淨買入，單位：億元人民幣）。失敗回 None。
    含 sanity check：合計淨買入超過 2000 億元視為欄位/單位異常，丟棄。
    原始 sh2hk/sz2hk 欄位列印到 stdout（Actions 日誌可對賬）。"""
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
        log(f"南向資金對賬 sh2hk={json.dumps(sh, ensure_ascii=False)} sz2hk={json.dumps(sz, ensure_ascii=False)}")
        net_sh = sh.get("dayNetAmtIn")
        net_sz = sz.get("dayNetAmtIn")
        if net_sh in (None, "-") and net_sz in (None, "-"):
            return None
        net_sh = float(net_sh) if net_sh not in (None, "-") else 0.0
        net_sz = float(net_sz) if net_sz not in (None, "-") else 0.0
        total_wan = net_sh + net_sz          # 單位：萬元
        total_yi = total_wan / 10000.0       # 億元
        if abs(total_yi) > 2000.0:           # sanity：欄位或單位異常
            log(f"南向資金 sanity 合計 {total_yi:.1f} 億元超常規閾值，已丟棄", "WARN")
            return None
        return {
            "sh": net_sh / 10000.0,          # 億元
            "sz": net_sz / 10000.0,
            "total": total_yi,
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
    """收集全部數據，輸出結構化 dict（用於 prompt 與 JSON 存檔）。
    並行抓取（3 workers）＋全局節流（http_get 內 QPS≤2）；
    同時回傳 fetch_log（每標的耗時/來源/成功與否，供 run_summary）。"""
    qs = {}
    fetch_log = {}

    def _work(q):
        t0 = time.time()
        d = fetch_quote(q)
        return q, d, time.time() - t0

    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(_work, q) for q in quotes]
        for fut in futs:
            q, d, elapsed = fut.result()
            ok = d["price"] is not None
            entry = {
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
            # 新浪源額外欄位（52週高低）— 動態複製，避免漏帶導致下游靜默失效
            for extra in ("hi_52w", "lo_52w"):
                if extra in d:
                    entry[extra] = d[extra]
            qs[d["key"]] = entry
            fetch_log[d["key"]] = {
                "name": d["name"],
                "ok": ok,
                "src": d["src"] or "無",
                "elapsed_sec": round(elapsed, 1),
            }

    # 依 QUOTES 原始順序輸出（render_table / build_prompt 依賴）
    qs = {q["key"]: qs[q["key"]] for q in quotes}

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

    # 本地算期限利差（AI 自行相減易算錯；寫入 snap 供 prompt／validate_numbers／market_data.json 共用）
    u10 = qs.get("US10Y", {}).get("price")
    u2 = qs.get("US2Y", {}).get("price")
    u5 = qs.get("US5Y", {}).get("price")
    spreads = {
        "spread_10y_2y": round(u10 - u2, 3) if u10 is not None and u2 is not None else None,
        "spread_10y_5y": round(u10 - u5, 3) if u10 is not None and u5 is not None else None,
        "spread_5y_2y": round(u5 - u2, 3) if u5 is not None and u2 is not None else None,
    }

    return {
        "generated_at_hkt": datetime.now(HKT).isoformat(timespec="seconds"),
        "quotes": qs,
        "southbound": southbound,
        "calendar_tomorrow": cal,
        "holidays": {
            "us_today": is_holiday("US", datetime.now(HKT).date()),
            "hk_today": is_holiday("HK", datetime.now(HKT).date()),
        },
        "fetch_log": fetch_log,
        **spreads,
    }


def is_holiday(market, date_obj):
    """休市判斷：週末或按市場規則推算的假日（美股 NYSE 規則逐年自動；港股固定假日＋人工農曆表）。
    跨年查 ±1 年三張表：新年觀察日可能落在前一年（如 2028-01-01 為週六 → 2027-12-31 休市），
    港股週末補假同理可能跨年。"""
    if date_obj.weekday() >= 5:
        return True
    iso = date_obj.isoformat()
    if market == "US":
        return any(iso in us_holidays(date_obj.year + dy) for dy in (-1, 0, 1))
    return any(iso in hk_holidays(date_obj.year + dy) for dy in (-1, 0, 1))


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


# 資產分組標籤（build_prompt 依 QUOTES 順序渲染，此表提供「：」前綴）
GROUP_MAP = {
    "ES_F": "美股期貨", "NQ_F": None, "YM_F": None,
    "SPX": "美股指數", "IXIC": None, "DJI": None, "VIX": None, "SOX": None,
    "HSI": "港股", "HSTECH": None, "HSCEI": None,
    "N225": "亞洲其他",
    "GOLD": "黃金/美元/歐元", "DXY": None, "EURUSD": None, "USDJPY": None,
    "BTC": "比特幣",
    "US10Y": "美債收益率", "US2Y": None, "US5Y": None, "US30Y": None,
    "WTI": "大宗商品", "BRENT": None, "COPPER": None, "NG": None,
}

# 各資產顯示精度（位數）：美債 3 位、比特幣 0 位、其餘 2 位
PRECISION = {"US10Y": 3, "US2Y": 3, "US5Y": 3, "US30Y": 3, "BTC": 0}

# 盤前尚無今日報價的資產（現貨指數與美債收益率在美東盤前 price=昨收，單日≈0% 屬正常）
NO_PREMARKET_QUOTE_KEYS = {"SPX", "IXIC", "DJI", "VIX", "SOX",
                           "US10Y", "US2Y", "US5Y", "US30Y"}


def render_table(snap):
    """本地生成行情速覽表 Markdown（數字 100% 來自快照，AI 不參與，零幻覺）。
    區間欄：優先顯示 50 日低/高；新浪源無 50 日數據時如實標註「52週低/高」。"""
    lines = ["| 資產 | 最新水平 | 單日變動 | 5日變動 | 50日區間（低/高） |", "|---|---|---|---|---|"]
    for key, d in snap["quotes"].items():
        digits = PRECISION.get(key, 2)
        if d.get("hi_50d") is not None:
            support = f"{fmt_num(d['lo_50d'], digits)} / {fmt_num(d['hi_50d'], digits)}"
        elif d.get("hi_52w") is not None:  # 新浪源：無 50 日，標 52 週並註明
            support = f"52週 {fmt_num(d['lo_52w'], digits)}~{fmt_num(d['hi_52w'], digits)}"
        else:
            support = MISSING
        lines.append(
            f"| {d['name']} | {fmt_num(d['price'], digits)} | "
            f"{fmt_pct(d['chg_pct'])} | {fmt_pct(d['chg_5d_pct'])} | {support} |"
        )
    return "\n".join(lines)


def remove_section(md, header):
    """移除 Markdown 中「## header...」段落（用於剔除 AI 誤輸出的表格）。"""
    pat = rf"##\s*{re.escape(header)}[^\n]*\n.*?(?=\n##\s|\Z)"
    return re.sub(pat, "", md, flags=re.S)


def validate_numbers(md, snap):
    """數字校驗後處理（防 AI 幻覺最後一道閘）：從 AI 輸出抽出數值，
    與數據快照容差 ±0.5% 比對，找不到來源的數值打 WARN 日誌（只記錄、不篡改）。
    百分比校驗集合除漲跌幅外，擴展至收益率（US10Y/US2Y/US5Y/US30Y）與期限利差，
    避免「美聯儲利率 4.5%」「10Y-2Y 利差 0.38%」等外部百分比誤報。
    誤報源防護（v11）：百分比集合收錄正負雙向（token 不含符號，符號由敘述語境承載）；
    百分比容差 10bp（AI 四捨五入至小數一位：4.99→4.9 差 0.09 不誤報）；
    後綴 bp（×0.01 轉 %）與「萬」（×10000 轉絕對值）先做單位歸一；
    南向資金（sh/sz/total 億元）納入價格集合。
    純小整數（第1條/10年期/3~5行——原始無逗號無小數）不校驗。"""
    # 收集快照全部數值（百分比值與絕對值分開處理：chg_pct 是 % 值）
    vals = set()
    pcts = set()
    for d in snap["quotes"].values():
        for k in ("price", "prev_close", "hi_50d", "lo_50d", "hi_52w", "lo_52w"):
            v = d.get(k)
            if v is not None:
                try:
                    vals.add(float(v))
                except (TypeError, ValueError):
                    pass
        p = d.get("chg_pct")
        if p is not None:
            try:
                # abs：token 抽不出負號，AI 用「下跌 0.33%」語境承載符號；倒掛/負增長 AI 也可能寫正值
                pcts.add(abs(float(p)))
            except (TypeError, ValueError):
                pass
        p5 = d.get("chg_5d_pct")
        if p5 is not None:
            try:
                pcts.add(abs(float(p5)))
            except (TypeError, ValueError):
                pass
    # 美債收益率是百分比（快照存絕對值，如 4.240 = 4.24%）→ 加入百分比集合
    for k in ("US10Y", "US2Y", "US5Y", "US30Y"):
        v = snap["quotes"].get(k, {}).get("price")
        if v is not None:
            try:
                pcts.add(abs(float(v)))
            except (TypeError, ValueError):
                pass
    # 期限利差（本地系統計算，prompt 已提供）→ 加入百分比集合（abs：倒挂時 AI 可能引用正值）
    for k in ("spread_10y_2y", "spread_10y_5y", "spread_5y_2y"):
        v = snap.get(k)
        if v is not None:
            try:
                pcts.add(abs(float(v)))
            except (TypeError, ValueError):
                pass
    # 南向資金（億元）→ 價格集合（AI 常引用「淨買 840 億元」，非行情欄位）
    sb = snap.get("southbound")
    if isinstance(sb, dict):
        for k in ("sh", "sz", "total"):
            v = sb.get(k)
            if isinstance(v, (int, float)):
                try:
                    vals.add(float(v))
                except (TypeError, ValueError):
                    pass

    def _ok_with_tol(v, allowed, abs_tol=0.0):
        return any(abs(v - a) <= max(0.005 * abs(a), abs_tol, 1e-6) for a in allowed)

    suspicious = []
    # 千分位整數（1,234）完整匹配；lookbehind 排除 CJK 緊鄰數字（「標普500」的 500 不抓）
    # 後綴支援 %/％、bp/bps、萬：先做單位歸一再比對（18.5bp→0.185%、8.2 萬→82000）
    pat = r"(?<![\w\u4e00-\u9fff])(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+\.\d+)(?:\s*%|％|\s*bps?|\s*萬)?"
    for m in re.finditer(pat, md):
        token = m.group(0)
        num_txt = m.group(1).replace(",", "")
        try:
            num = float(num_txt)
        except ValueError:
            continue
        if re.search(r"(?:%|％)\s*$", token):
            # 百分比用絕對容差 10bp（0.1）：AI 四捨五入一位小數（0.380→0.4、4.99→4.9）不誤報
            if not _ok_with_tol(num, pcts, abs_tol=0.1):
                suspicious.append(token)
            continue
        if re.search(r"bp\s*$", token):
            # bp 單位：0.185% = 18.5bp → ×0.01 回百分比後比對。
            # 不用 abs_tol：否則盤前 ≈0% 的 chg_pct（集合內的 0.0）會把 3.85bp→0.0385 當「接近 0」
            # 通配放行；純相對 0.5% 容差下 18.5bp→0.185 vs 0.185 通過、3.85bp→0.0385 vs 0.185 告警
            if not _ok_with_tol(num * 0.01, pcts):
                suspicious.append(token)
            continue
        if token.rstrip().endswith("萬"):
            # 「萬」單位簡寫：8.2 萬 = 82,000 → ×10000 回絕對值後比對（相對 0.5% 容差）
            if not _ok_with_tol(num * 10000, vals):
                suspicious.append(token)
            continue
        # 只有「純小整數」（原始無逗號無小數，如 1/10/500——章節編號、點數）才跳過；
        # 千分位整數（7,724）、帶小數（7,724.25）都視為價格參與校驗（AI 漏小數/寫錯位也能抓到）
        raw = m.group(1)
        if "," not in raw and "." not in raw:
            continue
        if not _ok_with_tol(num, vals):
            suspicious.append(token)
    if suspicious:
        log(f"AI 輸出中找不到數據來源的數值（僅記錄不篡改）：{suspicious[:20]}", "WARN")
    return md


def assemble_briefing(md, snap):
    """把 AI 敘述與本地行情速覽表拼接成最終簡報：
    先移除 AI 可能誤輸出的表格段，再於「1. 美股盤前簡報」之前插入系統生成的表格。"""
    md = remove_section(md, "行情速覽表")
    table = render_table(snap)
    m = re.search(r"\n##\s*(?:\d+[.、]\s*)?美股盤前簡報", md)
    if m:
        at = m.start()
        return md[:at] + f"\n\n## 行情速覽表\n{table}\n" + md[at:]
    # AI 未輸出「1. 美股盤前簡報」時，表格附加在 TL;DR 段落之後
    m2 = re.search(r"\n##\s*TL;DR[^\n]*\n.*?(?=\n##\s|\Z)", md, re.S)
    if m2:
        return md[:m2.end()] + f"\n\n## 行情速覽表\n{table}\n" + md[m2.end():]
    return md.rstrip() + f"\n\n## 行情速覽表\n{table}\n"


def build_prompt(snap):
    """把數據快照組裝成 AI prompt。順序與 QUOTES 一致，精度與分組依映射表。"""
    rows = []
    for key, d in snap["quotes"].items():
        label = GROUP_MAP.get(key) or ""
        digits = PRECISION.get(key, 2)
        note = ""
        if d["chg_pct"] is not None and abs(d["chg_pct"]) < 0.005 and key in NO_PREMARKET_QUOTE_KEYS:
            note = "（上一交易日收盤，盤前尚無新報價，單日≈0% 屬正常）"
        if d.get("hi_50d") is not None:
            range_txt = f"50日高/低 {fmt_num(d['hi_50d'], digits)} / {fmt_num(d['lo_50d'], digits)}"
        elif d.get("hi_52w") is not None:
            range_txt = f"52週高/低 {fmt_num(d['hi_52w'], digits)} / {fmt_num(d['lo_52w'], digits)}（新浪源）"
        elif d.get("src") == "sina":
            range_txt = f"區間 {MISSING}（新浪源無區間數據）"
        else:
            range_txt = f"50日高/低 {MISSING} / {MISSING}"
        rows.append(
            f"- {label + '：' if label else ''}{d['name']} | 最新 {fmt_num(d['price'], digits)} "
            f"| 單日 {fmt_pct(d['chg_pct'])} | 5日 {fmt_pct(d['chg_5d_pct'])} "
            f"| {range_txt} "
            f"| 來源 {d['src'] or '無'}{note}"
        )

    sb = snap.get("southbound")
    if sb:
        sb_text = (f"南向資金（{sb['date']}）：滬股通淨買 {fmt_num(sb['sh'])} 億元、"
                   f"深股通淨買 {fmt_num(sb['sz'])} 億元、合計 {fmt_num(sb['total'])} 億元（來源：東方財富）")
    else:
        sb_text = MISSING

    # 期限利差：已在 build_data_snapshot 計算並寫入 snap（只讀，無副作用）
    spreads = {}
    for k, label in (("spread_10y_2y", "10Y-2Y"), ("spread_10y_5y", "10Y-5Y"), ("spread_5y_2y", "5Y-2Y")):
        v = snap.get(k)
        if v is not None:
            spreads[label] = v
    if spreads:
        spread_text = "；".join(f"{k} {v:+.3f}%（即 {v*100:+.0f}bp）" for k, v in spreads.items())
    else:
        spread_text = MISSING

    us_hol = snap["holidays"]["us_today"]
    hk_hol = snap["holidays"]["hk_today"]
    hol_text = (
        f"美股今日是否休市：{'是' if us_hol else '否'}（依 NYSE 標準假日規則＋週末）；"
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

    data_json = json.dumps({k: v for k, v in snap.items() if k != "fetch_log"},
                           ensure_ascii=False, indent=1)

    prompt = f"""你是一名專業的金融市場分析師，請根據以下「實時市場數據」生成一份繁體中文的《美股盤前綜合簡報》，用於發送給 Discord 投資社群。

【硬性要求】
1. 所有數字必須完全來自下方提供之數據，嚴禁自行編造任何價格、漲跌幅或事件。數據中某欄位為 {MISSING} 時，在正文對應位置明確標註「{MISSING}」，不得留白、不得虛構。
2. 全文使用繁體中文。
3. 標註「（上一交易日收盤，盤前尚無新報價，單日≈0% 屬正常）」的資產，其單日變動為 0 是盤前數據特性，不得解讀為「今日持平」或編造當日漲跌。
4. 輸出格式（Markdown）嚴格依以下結構（行情速覽表由系統自動生成並置於「1. 美股盤前簡報」之前，你**不要**輸出表格，也不要輸出與表格相同的逐行明細）：

# 【市場簡報】{snap['generated_at_hkt'][:10]}｜美股盤前綜合簡報

## TL;DR（核心總結）
- 用 3~5 行點出：今日核心矛盾、最重要風險、明日關注點。結論前置。

## 1. 美股盤前簡報
概述美股期貨/盤前表現、SOX 費半指數、VIX 情緒、當日重要經濟數據與市場焦點事件。先下結論再展開。

## 2. 港股盤後分析
總結今日港股收盤表現（恒指、恒生科技、國企）、亞洲情緒（日經 225）、板塊與資金面（南向資金）、重點個股新聞與明日關注點。先下結論再展開。若港股今日休市，只給簡短休市提示並引用最近交易日數據。

## 3. 黃金、美元、歐元、日元分析
黃金現貨/期貨走勢、美元指數、EUR/USD、USD/JPY 近期與當日走勢、關鍵價位與驅動因素。先下結論再展開。

## 4. 比特幣分析
BTC/USD 最新價格、當日與近期走勢、關鍵價位、驅動因素與風險提示。先下結論再展開。

## 5. 美債收益率分析
美國 10 年、2 年、30 年國債收益率最新水平與變動、10Y-2Y / 10Y-5Y 利差及對風險資產的影響。先下結論再展開。

## 6. 大宗商品分析
原油（WTI/布倫特）、天然氣、銅等主要商品的當日/近期表現與驅動因素。先下結論再展開。

## 風險提示
集中彙總：宏觀、地緣、流動性、加密貨幣風險，4~8 條，每條一行「- 」開頭。

## 明日財報 & 經濟日曆（香港時間）
- 依下方「明日日曆」如實列出；未取得則寫「{MISSING}」。

---
【市場狀態】{hol_text}
【期限利差（系統計算，請直接引用）】{spread_text}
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
    """呼叫 NVIDIA nemotron-3-ultra-550b-a55b（OpenAI 相容）。返回正文明文。
    啟用 thinking；若模型不支援該參數（400）或 thinking 吃掉 max_tokens 導致
    content 為空，自動退回「非 thinking」模式再要一次，避免單點故障。"""
    def _post(payload, timeout):
        return http_post_json(NVIDIA_URL, payload,
                              headers={"Authorization": f"Bearer {api_key}"},
                              timeout=timeout, retries=3, backoff=10.0)

    def _extract(data):
        try:
            msg = data["choices"][0]["message"]
            return msg.get("content") or ""
        except (KeyError, IndexError, TypeError):
            raise RuntimeError(f"NVIDIA API 回傳異常: {json.dumps(data, ensure_ascii=False)[:500]}")

    payload = {
        "model": NVIDIA_MODEL,
        "messages": [
            {"role": "system", "content": "你是一位嚴謹的繁體中文金融市場分析師，只依據提供的數據作答，絕不編造。"},
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.3,
        "top_p": 0.95,
        "max_tokens": 16384,
        "chat_template_kwargs": {"enable_thinking": True},
    }
    try:
        content = _extract(_post(payload, 300))
    except RuntimeError as e:
        # 結構異常（含 HTTP 400：模型不認 chat_template_kwargs）→ 直接退 thinking
        log(f"NVIDIA thinking 模式異常，退回非 thinking：{e}", "WARN")
        content = ""
    if content.strip():
        return content.strip()

    # 退回非 thinking：去掉 chat_template_kwargs、收緊 max_tokens
    fallback = {k: v for k, v in payload.items() if k != "chat_template_kwargs"}
    fallback["max_tokens"] = 8192
    content = _extract(_post(fallback, 240))
    if not content.strip():
        raise RuntimeError("NVIDIA API 兩次回傳空內容（已嘗試 thinking 與非 thinking）")
    return content.strip()


# ---------------------------------------------------------------------------
# Discord 推送
# ---------------------------------------------------------------------------


def extract_section(md, header):
    """從簡報 Markdown 提取「## header...」段落的文字（供 Discord 摘要）。
    標題後綴寬鬆匹配任意非換行字符（全角/半角括號、冒號、橫線、空白皆可）。
    TL;DR 等短標頭無「章節同義詞」風險，直接寬泛匹配；多字章節僅排除
    「重點/摘要/詳解/補充」後綴——寬鬆的代價（多抓一段）遠低於收緊的代價（欄位全空）。"""
    if header == "TL;DR":
        pats = [rf"##\s*{re.escape(header)}[^\n]*\n(.*?)(?=\n##\s|\Z)"]
    else:
        ban = r"(?![^\n]*(?:重點|摘要|詳解|補充))"
        pats = [
            rf"##\s*(?:\d+[.、]\s*)?{re.escape(header)}{ban}[^\n]*\n(.*?)(?=\n##\s|\Z)",
            rf"##\s*{re.escape(header)}{ban}[^\n]*\n(.*?)(?=\n##\s|\Z)",
        ]
    for pat in pats:
        m = re.search(pat, md, re.S)
        if m:
            return m.group(1).strip()
    return ""


def build_embed(md, brief_date):
    """將簡報轉成 Discord Embed（單一 embed）。
    依用戶要求僅顯示「美股盤前簡報」＋「核心總結（TL;DR）」兩塊內容，
    其餘章節（行情速覽、港股、比特幣、美債、大宗商品、風險提示、明日日曆）請用戶查看附件。
    Discord 限制：title≤256、description≤4096、field name≤256、value≤1024、
    fields≤25、footer≤2048、embed 合計≤6000 字元——全部強制保護。"""
    tldr = extract_section(md, "TL;DR")
    premarket = extract_section(md, "美股盤前簡報")  # 傳不帶編號的名字：兼容「## 1. 美股盤前簡報」與「## 美股盤前簡報」

    desc_lines = [re.sub(r"^[-*]\s+", "", ln).strip() for ln in tldr.splitlines() if ln.strip()]
    desc = "\n".join(desc_lines)[:4096] or "（本日無核心總結內容）"

    fields = []
    if premarket and premarket != MISSING:
        p_lines = [ln.strip() for ln in premarket.splitlines() if ln.strip()]
        value = "\n".join(p_lines[:14])[:1024]  # premarket 非空保證 value 至少 1 字元
        fields.append({"name": "美股盤前簡報", "value": value, "inline": False})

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


def send_discord(webhook_url, content, embeds, file_path, attach_name=None):
    """推送 Discord（multipart：payload_json＋完整報告附件）。
    僅發送摘要 Embed 與附件；絕不把建置日誌等冗長內容發送至頻道。
    attach_name 提供時上傳用 ASCII 檔名（避免 Discord 對中文檔名亂碼），本機檔案名不受影響。"""
    payload_json = json.dumps({"content": content, "embeds": embeds}, ensure_ascii=False)
    boundary = "----DoubaoBriefing" + str(int(time.time() * 1000))
    with open(file_path, "rb") as f:
        file_bytes = f.read()
    fname = attach_name or os.path.basename(file_path)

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
    ap.add_argument("--debug", metavar="KEY", nargs="*", default=None,
                    help="診斷指定標的（可多個，空格分隔，如 --debug US10Y BTC）：逐來源打印失敗原因與 HTTP 狀態")
    args = ap.parse_args()

    if args.debug is not None:
        if not args.debug:
            ap.error("--debug 至少需要一個 KEY（如 --debug US10Y）")
        DEBUG_KEYS.update(args.debug)
        log(f"debug 模式：{sorted(DEBUG_KEYS)}（將逐來源打印診斷）", "DEBUG")

    nvidia_key = os.environ.get("NVIDIA_API_KEY", "").strip()
    discord_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    fmp_key = os.environ.get("FMP_API_KEY", "").strip()

    os.makedirs(OUTPUT_DIR, exist_ok=True)

    log("抓取市場數據…")
    t_fetch0 = time.time()
    southbound = fetch_southbound()
    snap = build_data_snapshot(QUOTES, southbound, fmp_key)
    t_fetch = time.time() - t_fetch0

    data_path = os.path.join(OUTPUT_DIR, "market_data.json")
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(snap, f, ensure_ascii=False, indent=2)

    prompt = build_prompt(snap)
    prompt_path = os.path.join(OUTPUT_DIR, "prompt.txt")
    with open(prompt_path, "w", encoding="utf-8") as f:
        f.write(prompt)

    missing = [k for k, v in snap["quotes"].items() if v.get("price") is None]
    log(f"數據抓取完成：{len(snap['quotes']) - len(missing)}/{len(snap['quotes'])} 項成功；"
        f"缺失：{', '.join(missing) if missing else '無'}")

    brief_date = snap["generated_at_hkt"][:10]
    out_md = os.path.join(OUTPUT_DIR, f"美股盤前簡報_{brief_date}.md")

    run_summary = {
        "generated_at_hkt": snap["generated_at_hkt"],
        "brief_date": brief_date,
        "fetch": {
            "elapsed_sec": round(t_fetch, 1),
            "ok_count": len(snap["quotes"]) - len(missing),
            "total": len(snap["quotes"]),
            "missing": missing,
            "per_quote": snap.get("fetch_log", {}),
        },
    }

    if args.dry_run:
        _write_run_summary(run_summary)
        log(f"Dry-run 完成。數據快照：{data_path}；Prompt：{prompt_path}")
        log("未呼叫 AI、未推送 Discord。")
        return

    if not nvidia_key:
        _write_run_summary(run_summary)  # 保留已抓取的數據與耗時診斷
        log("錯誤：缺少環境變數 NVIDIA_API_KEY（可用 --dry-run 先行測試數據抓取）。", "ERROR")
        sys.exit(1)

    log("呼叫 NVIDIA nemotron-3-ultra-550b-a55b 生成簡報…")
    try:
        t_ai0 = time.time()
        ai_md = call_nvidia(prompt, nvidia_key)
        run_summary["ai"] = {"elapsed_sec": round(time.time() - t_ai0, 1), "chars": len(ai_md)}
        validate_numbers(ai_md, snap)  # 數字校驗（只記錄不篡改，防 AI 幻覺最後一道閘）
        md = assemble_briefing(ai_md, snap)  # 拼接本地行情速覽表（AI 不生成表格，數字零幻覺）
        with open(out_md, "w", encoding="utf-8") as f:
            f.write(md + "\n")
        log(f"簡報已生成：{out_md}（AI {len(ai_md)} 字元＋本地表格）")

        if args.no_discord:
            log("--no-discord：跳過 Discord 推送。")
            return

        if not discord_url:
            log("警告：缺少環境變數 DISCORD_WEBHOOK_URL，已跳過 Discord 推送（簡報仍保存在 output/）。", "WARN")
            return

        log("推送 Discord（Embed 摘要＋完整報告附件）…")
        t_d0 = time.time()
        payload = build_discord_payload(md, brief_date)
        status = send_discord(discord_url, payload["content"], payload["embeds"], out_md,
                              attach_name=f"premarket-briefing-{brief_date}.md")
        run_summary["discord"] = {"status": status, "elapsed_sec": round(time.time() - t_d0, 1)}
        log(f"Discord 推送成功（HTTP {status}）。")
    finally:
        # 異常路徑也要留證據：至少保存 fetch 階段數據（ai/discord 缺 key 時如實缺失）
        _write_run_summary(run_summary)


def _write_run_summary(run_summary):
    """把運行摘要寫入 output/run_summary.json（供排查：每標的來源/耗時/缺失）。"""
    try:
        path = os.path.join(OUTPUT_DIR, "run_summary.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(run_summary, f, ensure_ascii=False, indent=2)
    except Exception as e:
        log(f"警告：寫入 run_summary 失敗：{e}", "WARN")


if __name__ == "__main__":
    main()
