# -*- coding: utf-8 -*-
"""
共用層：HTTP 抓取、xlsx 解析、日期工具、JSON 讀寫、日誌。

設計原則
  1. 純標準庫，不需要 pip install（與板塊輪動報告同一套約定，CI 不會因依賴掛掉）。
  2. 所有外部請求集中走 http_get：統一 UA／Referer／重試／限速。
  3. 失敗要留下 ::warning:: 註解，GitHub Actions 會把它標成黃色提示；本地執行只是普通輸出。
"""
import io
import json
import os
import random
import re
import ssl
import threading
import time
import urllib.error
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta, timezone

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")

# 預設驗證憑證；企業代理／自簽環境才設 BREADTH_INSECURE_SSL=1 關掉。
CTX = ssl.create_default_context()
if os.environ.get("BREADTH_INSECURE_SSL", "").strip() == "1":
    CTX.check_hostname = False
    CTX.verify_mode = ssl.CERT_NONE

_LOCK = threading.Lock()
_LAST_REQ = [0.0]


def log(msg=""):
    print(msg, flush=True)


def warn(msg):
    print("::warning::" + str(msg), flush=True)


def error(msg):
    print("::error::" + str(msg), flush=True)


# ---------------------------------------------------------------- HTTP
def throttle(min_gap=0.0):
    """全域最小請求間隔，避免同一瞬間打出太多連線被限流。"""
    if min_gap <= 0:
        return
    with _LOCK:
        gap = time.time() - _LAST_REQ[0]
        if gap < min_gap:
            time.sleep(min_gap - gap)
        _LAST_REQ[0] = time.time()


def http_get(url, referer=None, timeout=30, tries=4, accept="application/json, text/plain, */*",
             min_gap=0.0, extra_headers=None):
    """回傳 bytes。404/403 直接拋出（呼叫端自己決定 fallback），其餘錯誤退避重試。"""
    last = None
    for i in range(tries):
        throttle(min_gap)
        headers = {
            "User-Agent": UA,
            "Accept": accept,
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate",
        }
        if referer:
            headers["Referer"] = referer
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding", "").lower() == "gzip":
                    import gzip
                    raw = gzip.decompress(raw)
                return raw
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 410):
                raise
            last = e
            # 429 退避久一點，其他 5xx 一般退避
            time.sleep((3.0 if e.code == 429 else 1.4) * (2 ** i) + random.random())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(1.5 * (2 ** i), 8) + random.random())
    raise last


def http_text(url, encoding="utf-8", **kwargs):
    return http_get(url, **kwargs).decode(encoding, errors="replace")


def http_post_json(url, payload, referer=None, timeout=30, tries=3, min_gap=0.0,
                   extra_headers=None):
    """POST JSON payload，回傳 bytes。重試／退避策略與 http_get 一致。
    給只收 POST 的端點用（例如 TradingView scanner）。"""
    body = json.dumps(payload).encode("utf-8")
    last = None
    for i in range(tries):
        throttle(min_gap)
        headers = {
            "User-Agent": UA,
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Content-Type": "application/json",
        }
        if referer:
            headers["Referer"] = referer
        if extra_headers:
            headers.update(extra_headers)
        req = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                raw = r.read()
                if r.headers.get("Content-Encoding", "").lower() == "gzip":
                    import gzip
                    raw = gzip.decompress(raw)
                return raw
        except urllib.error.HTTPError as e:
            if e.code in (400, 401, 403, 404, 410):
                raise
            last = e
            # 429 退避久一點，其他 5xx 一般退避
            time.sleep((3.0 if e.code == 429 else 1.4) * (2 ** i) + random.random())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(min(1.5 * (2 ** i), 8) + random.random())
    raise last


# ---------------------------------------------------------------- xlsx
def xlsx_rows(blob):
    """把 xlsx 第一個工作表讀成 list[list[str]]，不需要 openpyxl。"""
    z = zipfile.ZipFile(io.BytesIO(blob))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{NS}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{NS}t")))
    sheets = [n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n)]
    # 按 sheet 編號排序，不能按字串排：字串排序會把 sheet10 排在 sheet2 前面
    sheets.sort(key=lambda n: int(re.search(r"sheet(\d+)\.xml$", n).group(1)))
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
            elif t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter(f"{NS}t"))
            else:
                val = v.text if v is not None else ""
            cells[idx] = val
        if cells:
            rows.append([cells.get(i, "") for i in range(1, max(cells) + 1)])
    return rows


# ---------------------------------------------------------------- 數值
def num(x):
    """把 '$1,234.5'、'12.3%'、'--'、'' 之類轉成 float；失敗回 None。"""
    if x is None:
        return None
    if isinstance(x, (int, float)):
        return float(x)
    s = str(x).strip().replace(",", "").replace("$", "").replace("%", "").replace("HK$", "")
    if s in ("", "--", "-", "N/A", "n/a", "null", "None"):
        return None
    try:
        return float(s)
    except ValueError:
        return None


def fmt_pct(v, digits=1, signed=False):
    if v is None:
        return "n/a"
    return f"{v:+.{digits}f}%" if signed else f"{v:.{digits}f}%"


def fmt_num(v, digits=2):
    if v is None:
        return "n/a"
    if abs(v) >= 1e12:
        return f"{v / 1e12:.2f}T"
    if abs(v) >= 1e9:
        return f"{v / 1e9:.2f}B"
    if abs(v) >= 1e6:
        return f"{v / 1e6:.1f}M"
    if abs(v) >= 1e3:
        return f"{v / 1e3:.0f}K"
    return f"{v:.{digits}f}"


# ---------------------------------------------------------------- 日期
def utc_today():
    return datetime.now(timezone.utc).date()


def iso(d):
    return d.isoformat() if isinstance(d, date) else str(d)


def parse_iso(s):
    return date.fromisoformat(str(s)[:10])


def shift_days(d, n):
    return d + timedelta(days=n)


# ---------------------------------------------------------------- 檔案
def ensure_dir(path):
    if path:
        os.makedirs(path, exist_ok=True)


def read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def write_json(path, obj, indent=2, sort_keys=False):
    ensure_dir(os.path.dirname(path))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=indent, sort_keys=sort_keys)
    os.replace(tmp, path)


def write_text(path, s):
    ensure_dir(os.path.dirname(path))
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(s)
    os.replace(tmp, path)


def root_dir():
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_config(name, default=None):
    path = os.path.join(root_dir(), "config", name)
    return read_json(path, default)