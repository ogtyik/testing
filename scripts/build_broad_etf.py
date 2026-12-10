#!/usr/bin/env python3
"""宽基 ETF 护盘雷达数据构建器。

数据与信号规则来自《宽基ETF护盘效应回测报告》（2013-2026 回测，8 只沪市宽基 ETF）：
- 标的：510300/510310/510330（沪深300）、510050（上证50）、510500（中证500）、
  512100/560010（中证1000）、588000（科创50）
- 净申购金额 = 份额变化 × 当日不复权收盘价（份额取自上交所官方接口，T 日晚间才可得）
- K线三级降级：腾讯 fqkline（不复权、限流宽容、~320根/请求）→ 东方财富 push2his（fqt=0）
  → yfinance（auto_adjust=False，A股覆盖最不稳故排最后）；
  workflow 将本步骤排喺动量扫描之前（动量池~200档请求易触发东方财富限流）
- 清洗：份额环比 0.72~1.40 之外＝份额折算/记录异常（置空）；单只单日 |净申购|>400 亿＝异常（置空）
- **护盘信号**：沪深300 当日跌超 1% 且 8 只合计净申购 ≥ +100 亿
  （回测：次日超额 +106bp、胜率 69%；5 日 +164bp、80%；有效期约 20 个交易日）
- **大额赎回警示**：合计净申购 ≤ -100 亿（回测：20 日 -236bp 胜率 30%、60 日 -535bp 胜率 22%，
  去聚类后仍显着——赎回侧比申购侧稳健）
- 注意：净申购≠国家队（代理指标，混有保险/理财/机构申赎）；样本集中于 2024/2026 两个政策周期，
  只作定性过滤器，不是可照抄的交易信号。

产出：output/broad_etf.json（build_report.py --broad 消费；失败时报告该区块缺席，不报红）
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
REPO = HERE.parent

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
CACHE_DIR = REPO / "data" / "_cache"

# 默认配置（config/sectors.json 的 broad_etf 段可覆盖）
DEFAULT_CODES = ["510300", "510310", "510330", "510050", "510500", "512100", "560010", "588000"]
DEFAULT_INDEX = "000300"          # 沪深300 指数（东方财富 secid=1.000300）
THRESH_SUB = 100.0                # 护盘信号：合计净申购 ≥ +100 亿
THRESH_DROP = -1.0                # 护盘信号：沪深300 当日跌幅 < -1%
THRESH_REDEEM = -100.0            # 赎回警示：合计净申购 ≤ -100 亿
RATIO_LO, RATIO_HI = 0.72, 1.40  # 份额环比合理区间（份额折算清洗）
MAX_SINGLE_DAY = 400.0            # 单只单日净申购异常阈值（亿）
SUPPORT_VALID_DAYS = 20           # 护盘信号有效期（交易日）
FLOW_WINDOW_DAYS = 400            # 份额抓取窗口（日曆日，≈270 个交易日）——覆盖阴阳烛 250 根窗口，
                                  # 信号日才标得满全年（旧值 145 只覆盖 ~95 个交易日，
                                  # 2026-01 赎回 cluster 会标唔到）
CANDLE_BARS = 250

# 单位自检锚点：2026-01-21 510300 份额（万份），来自回测资料库 shares/2026-01-21.csv
UNIT_ANCHOR_DATE = "2026-01-21"
UNIT_ANCHOR_CODE = "510300"
UNIT_ANCHOR_WANFEN = 7197798.77


def log(msg, level="INFO"):
    prefix = {"INFO": "[broad]", "WARN": "[broad:WARN]", "ERROR": "[broad:ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


def _http_get(url, headers=None, timeout=20, retries=3, backoff=1.5):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return resp.read()
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries - 1:
                time.sleep(backoff * (attempt + 1))
    raise RuntimeError(f"HTTP 失败：{last}")


def _em_kline(secid, beg_date, fqt=0):
    """东方财富 push2his 日K。fqt=0＝不复权（净申购计算必须用不复权价）。"""
    url = ("https://push2his.eastmoney.com/api/qt/stock/kline/get?"
           + urllib.parse.urlencode({
               "secid": secid,
               "fields1": "f1,f2,f3,f4,f5,f6",
               "fields2": "f51,f52,f53,f54,f55,f56,f57",
               "klt": "101", "fqt": str(fqt),
               "beg": beg_date.strftime("%Y%m%d"),
               "end": "20500101",
           }))
    raw = _http_get(url, {"User-Agent": UA, "Referer": "https://quote.eastmoney.com/"},
                    timeout=20, retries=3, backoff=2.0)
    payload = json.loads(raw.decode("utf-8"))
    klines = (payload or {}).get("data", {}).get("klines") or []
    rows = []
    for line in klines:
        parts = str(line).split(",")
        if len(parts) < 6:
            continue
        try:
            rows.append({"date": parts[0], "open": float(parts[1]), "close": float(parts[2]),
                         "high": float(parts[3]), "low": float(parts[4]),
                         "volume": int(float(parts[5]))})
        except (ValueError, IndexError):
            continue
    if not rows:
        raise RuntimeError(f"eastmoney {secid} 无数据")
    rows.sort(key=lambda r: r["date"])
    return rows


def _yf_kline(yahoo_symbol, beg_date):
    """yfinance 備源（auto_adjust=False＝不復權收盤，同回測口徑一致）。"""
    try:
        import yfinance as yf
    except ImportError:
        raise RuntimeError("yfinance not installed")
    import math
    end = dt.date.today() + dt.timedelta(days=1)
    df = yf.download(yahoo_symbol, start=beg_date.isoformat(), end=end.isoformat(),
                     interval="1d", auto_adjust=False, progress=False, threads=False)
    if df is None or len(df) == 0:
        raise RuntimeError(f"yfinance {yahoo_symbol} 无数据")
    rows = []
    for i in range(len(df.index)):
        try:
            c = df["Close"].iloc[i]
            if c is None or math.isnan(float(c)):
                continue
        except (TypeError, ValueError, KeyError):
            continue
        d = df.index[i]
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
        raise RuntimeError(f"yfinance {yahoo_symbol} 解析后 0 根")
    rows.sort(key=lambda r: r["date"])
    return rows


def _tencent_rows_from_payload(payload, key):
    """騰訊 fqkline 回包解析（純函數，便於離線測試）。
    行格式：[date, open, close, high, low, volume, ...]；key 可能是 day/qfqday/hfqday。
    """
    data = (payload.get("data") or {}).get(key) or {}
    rows_raw = data.get("day") or data.get("qfqday") or data.get("hfqday") or []
    rows = []
    for r in rows_raw:
        try:
            rows.append({"date": str(r[0]), "open": float(r[1]), "close": float(r[2]),
                         "high": float(r[3]), "low": float(r[4]),
                         "volume": int(float(r[5]))})
        except (ValueError, IndexError, TypeError):
            continue
    rows.sort(key=lambda r: r["date"])
    return rows


def _tencent_prefix(digits: str, is_index: bool = False) -> str:
    """騰訊符號前綴規則（純函數，便於離線測試）。
    股票/ETF：5/6/9 開頭＝sh，其餘＝sz。
    指數：399 開頭（深市指數）＝sz，其餘（000300 等滬市指數）＝sh——
    指数不能套股票規則，否則 000300 會被譯做 sz000300（查無此碼）。
    """
    if is_index:
        return "sz" if digits.startswith("399") else "sh"
    return "sh" if digits[0] in "569" else "sz"


def _tencent_kline(code, beg_date, is_index=False):
    """騰訊備源日K（不復權：fq 參數留空）。代碼帶滬/深前綴；指數用指數規則。"""
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    prefix = _tencent_prefix(digits, is_index)
    symbol = f"{prefix}{digits}"
    url = ("https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?"
           + urllib.parse.urlencode({"param": f"{symbol},day,,,320,"}))
    raw = _http_get(url, {"User-Agent": UA, "Referer": "https://gu.qq.com/"},
                    timeout=20, retries=2)
    payload = json.loads(raw.decode("utf-8"))
    rows = _tencent_rows_from_payload(payload, symbol)
    if not rows:
        raise RuntimeError(f"tencent {symbol} 无数据")
    rows = [r for r in rows if r["date"] >= beg_date.isoformat()]
    if not rows:
        raise RuntimeError(f"tencent {symbol} 窗口内无数据")
    return rows


def fetch_klines(codes, index_code, beg_date):
    """不复权日K三級降級：騰訊 → 東方財富 → yfinance。

    順序依據（2026-12 CI 實測）：東方財富 bursts 易限流（Remote end closed）；
    yfinance 對 A 股覆蓋不穩（CI 實測 7/8 檔回 0 根、本機 429）；騰訊 A 股
    股票/ETF/指數覆蓋齊且限流寬容——但每次請求僅 ~320 根日K，夠本步驟 250 根
    陰陽燭窗（SMA250 覆蓋不足時模板自帶提示），不夠動量掃描的深歷史（那邊保持
    東方財富優先＋熔斷）。騰訊 fq 參數留空＝不復權，與回測口徑一致。
    指数失败只降级（护盘信号的跌幅条件跳过，赎回侧信号仍有效）。
    指数 secid/Yahoo 后缀规则：399 开头＝深市指数（0./SZ），其余（000xxx 等）＝沪市指数（1./SS）。
    """
    def _with_fallback(digits, secid, yahoo, is_index=False):
        try:
            return _tencent_kline(digits, beg_date, is_index=is_index)
        except Exception as exc:  # noqa: BLE001
            log(f"騰訊 K线失败 {digits}：{exc}，试東方財富", "WARN")
        try:
            return _em_kline(secid, beg_date, fqt=0)
        except Exception as exc:  # noqa: BLE001
            log(f"東方財富 K线失败 {digits}：{exc}，试 yfinance", "WARN")
        time.sleep(0.5)
        return _yf_kline(yahoo, beg_date)

    out = {}
    for code in codes:
        digits = "".join(ch for ch in str(code) if ch.isdigit())
        secid = ("1." if digits[0] in "569" else "0.") + digits
        yahoo = f"{digits}.{'SS' if digits[0] in '569' else 'SZ'}"
        try:
            out[code] = _with_fallback(digits, secid, yahoo)
            log(f"{code} K线就绪（{len(out[code])} 根）")
        except Exception as exc:  # noqa: BLE001
            log(f"K线抓取失败 {code}（三源都失败）：{exc}", "WARN")
        time.sleep(0.2)
    index_rows = []
    idx_digits = "".join(ch for ch in str(index_code) if ch.isdigit())
    idx_secid = ("0." if idx_digits.startswith("399") else "1.") + idx_digits
    idx_yahoo = f"{idx_digits}.{'SZ' if idx_digits.startswith('399') else 'SS'}"
    try:
        index_rows = _with_fallback(idx_digits, idx_secid, idx_yahoo, is_index=True)
        log(f"指数 {index_code} K线就绪（{len(index_rows)} 根）")
    except Exception as exc:  # noqa: BLE001
        log(f"指数 K线抓取失败 {index_code}（三源都失败）：{exc}"
            "（护盘信号的跌幅条件降级）", "WARN")
    return out, index_rows


def sse_etf_shares(stat_date: dt.date) -> dict:
    """上交所官方 ETF 份额：回传 {code: 份额}。非交易日返回空 dict。
    接口：query.sse.com.cn commonQuery（sqlId=COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L）。
    TOT_VOL 原始单位由调用方用锚点自检（见 detect_share_unit）。
    """
    url = ("https://query.sse.com.cn/commonQuery.do?" + urllib.parse.urlencode({
        "isPagination": "true",
        "pageHelp.pageSize": "10000",
        "pageHelp.pageNo": "1",
        "pageHelp.beginPage": "1",
        "pageHelp.cacheSize": "1",
        "pageHelp.endPage": "1",
        "sqlId": "COMMON_SSE_ZQPZ_ETFZL_XXPL_ETFGM_SEARCH_L",
        "STAT_DATE": stat_date.strftime("%Y-%m-%d"),
    }))
    raw = _http_get(url, {"User-Agent": UA, "Referer": "https://www.sse.com.cn/"},
                    timeout=25, retries=2)
    payload = json.loads(raw.decode("utf-8"))
    result = payload.get("result") or []
    out = {}
    for row in result:
        code = str(row.get("SEC_CODE", "")).strip()
        try:
            vol = float(row.get("TOT_VOL"))
        except (TypeError, ValueError):
            continue
        if code:
            out[code] = {"vol": vol, "name": str(row.get("SEC_NAME", ""))}
    return out


def detect_share_unit(codes) -> float:
    """用 2026-01-21 510300 锚点自检 TOT_VOL 单位。
    回传乘数 u：份额(万份) = TOT_VOL × u。
    u=1 → 原始就是万份；u=1e4 → 原始是亿份（1亿份＝1e4万份）。
    接口网络失败（无法自检）→ 回 1（万份假设）＋WARN，靠下游 sanity check 兜底；
    接口有回包但锚点不匹配任何候选单位 → raise RuntimeError（单位无法核实，
    宁可不算，避免重现 1 万倍 bug）。
    """
    anchor = dt.date.fromisoformat(UNIT_ANCHOR_DATE)
    try:
        shares = sse_etf_shares(anchor)
    except Exception as exc:  # noqa: BLE001
        log(f"单位自检失败（按万份假设）：{exc}", "WARN")
        return 1.0
    raw = shares.get(UNIT_ANCHOR_CODE, {}).get("vol")
    if raw is None:
        # 接口有回包但锚点日无 510300 → 数据异常，单位无法核实：宁缺毋滥
        raise RuntimeError(
            f"份額單位自檢失敗：錨點日 {UNIT_ANCHOR_DATE} 無 510300 數據，"
            "無法核實 TOT_VOL 單位（本次跳過淨申購計算）")
    ratio = raw / UNIT_ANCHOR_WANFEN
    if 0.99 <= ratio <= 1.01:
        log(f"单位自检通过：TOT_VOL 原始单位＝万份（锚点 {raw:,.2f}）")
        return 1.0
    if 0.99 <= raw / (UNIT_ANCHOR_WANFEN / 1e4) <= 1.01:
        log(f"单位自检通过：TOT_VOL 原始单位＝亿份（锚点 {raw:,.2f}）")
        return 1e4
    # 两个候选单位都唔匹配（接口单位变更/锚点数据错）：单位无法核实，
    # 继续算会重现 1 万倍 bug（信号永不触发或假信号）——宁可安全降级
    raise RuntimeError(
        f"份額單位自檢失敗：錨點原始值 {raw:,.2f} 既不匹配万份（{UNIT_ANCHOR_WANFEN:,.2f}）"
        f"也不匹配亿份（{UNIT_ANCHOR_WANFEN / 1e4:,.2f}），"
        "可能接口单位变更，本次跳过净申购计算（请人工核查）")


def fetch_share_window(codes, start_date, end_date, unit_u):
    """逐日抓份额窗口（跳过非交易日）。回传 ({date: {code: 万份}}, names)。

    快取合併（steady-state 提速）：歷史份額不可變，直接从 CI 快取讀窗口內已有日期，
    只對缺失日期在線抓——每次 run 通常只需 1~4 個請求（舊全量抓法 ~270 請求/~20 分鐘）。
    非交易日（接口回空）記入 empty_dates，下次 run 跳過，唔會重複打接口。
    """
    cache_file = CACHE_DIR / "broad_shares.json"
    cached = None
    if cache_file.exists():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
        except (ValueError, OSError):
            cached = None
    shares_by_date = {}
    names = {}
    empty_dates = set()
    if cached and isinstance(cached.get("shares_by_date"), dict):
        s0, e0 = start_date.isoformat(), end_date.isoformat()
        for d, v in cached["shares_by_date"].items():
            if s0 <= d <= e0:
                shares_by_date[d] = v
        names = cached.get("names", {}) or {}
        empty_dates = set(cached.get("empty_dates") or [])
        if shares_by_date:
            log(f"份額快取命中 {len(shares_by_date)} 日"
                f"（{min(shares_by_date)} → {max(shares_by_date)}）")
    day = start_date
    fails = 0
    fetched_live = 0
    while day <= end_date:
        iso = day.isoformat()
        if day.weekday() < 5 and iso not in shares_by_date and iso not in empty_dates:
            try:
                shares = sse_etf_shares(day)
                row = {}
                for code in codes:
                    if code in shares:
                        # 万份 = TOT_VOL × u（u=1 原始万份；u=1e4 原始亿份）
                        row[code] = shares[code]["vol"] * unit_u
                        names[code] = shares[code].get("name", "")
                if row:
                    shares_by_date[iso] = row
                    fetched_live += 1
                else:
                    empty_dates.add(iso)   # 工作日回空＝非交易日，記低下次跳過
                fails = 0
            except Exception as exc:  # noqa: BLE001
                fails += 1
                log(f"份额抓取失败 {day}：{exc}", "WARN")
                if fails >= 5:
                    log("份额接口连续失败，停止抓取", "ERROR")
                    break
        day += dt.timedelta(days=1)
        time.sleep(0.15)
    log(f"份額窗口完成：{len(shares_by_date)} 日（本次在線新抓 {fetched_live} 日）")
    if not shares_by_date:
        raise RuntimeError("上交所份额接口无数据且无快取")
    # 新鲜度检查：序列最新日期落后 end_date 超 10 日＝近期份额缺失（接口挂且快取旧）
    latest = max(shares_by_date)
    try:
        gap = (end_date - dt.date.fromisoformat(latest)).days
    except ValueError:
        gap = -1
    if gap > 10:
        log(f"份額序列最新只到 {latest}（落后 {gap} 日）——近期份额缺失"
            "（接口不可用且快取旧），净申购/信号可能失真", "ERROR")
    try:
        CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file.write_text(json.dumps(
            {"fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
             "shares_by_date": shares_by_date, "names": names,
             "empty_dates": sorted(empty_dates)}, ensure_ascii=False),
            encoding="utf-8")
    except OSError:
        pass
    return shares_by_date, names


def compute_flows(shares_by_date, klines, codes, unit_note=""):
    """净申购（亿）＝Δ万份 × 1e4 × 不复权收盘价 / 1e8；含份额折算/异常清洗。
    回传 (flows, per_code_amt)：flows=[{date, total, per_code:{}}] 按日期升序。
    """
    dates = sorted(shares_by_date)
    px_by_code = {c: {r["date"]: r["close"] for r in klines.get(c, [])} for c in codes}
    prev = {}
    flows = []
    per_code_amt = {c: {} for c in codes}
    for i, d in enumerate(dates):
        cur = shares_by_date[d]
        per = {}
        for code in codes:
            vol = cur.get(code)
            if vol is None:
                continue
            px = px_by_code.get(code, {}).get(d)
            if px is None:
                continue
            pv = prev.get(code)
            if pv is None or pv <= 0:
                prev[code] = vol
                continue
            ratio = vol / pv
            if ratio < RATIO_LO or ratio > RATIO_HI:
                # 份额折算/记录异常：当日流量置空，并更新基准避免连环误判
                prev[code] = vol
                continue
            amt = (vol - pv) * 1e4 * px / 1e8   # 万份→份→元→亿
            if abs(amt) > MAX_SINGLE_DAY:
                prev[code] = vol
                continue
            per[code] = round(amt, 2)
            per_code_amt[code][d] = round(amt, 2)
            prev[code] = vol
        if per:
            flows.append({"date": d, "total": round(sum(per.values()), 2), "per_code": per})
    return flows, per_code_amt


def detect_signals(flows, index_rows, cfg):
    """护盘/赎回信号检测（规则见模块 docstring）。"""
    th_sub = float(cfg.get("sub_amt", THRESH_SUB))
    th_drop = float(cfg.get("drop_pct", THRESH_DROP))
    th_redeem = float(cfg.get("redeem_amt", THRESH_REDEEM))
    px_by_date = {r["date"]: r["close"] for r in index_rows}
    signals = []
    for i, f in enumerate(flows):
        d = f["date"]
        amt = f["total"]
        # 指数当日涨跌幅
        idx_chg = None
        if d in px_by_date:
            # 找前一交易日
            prev_d = None
            for j in range(i - 1, -1, -1):
                cand = flows[j]["date"]
                if cand in px_by_date:
                    prev_d = cand
                    break
            if prev_d is None:
                # 用 index_rows 自身找前收
                ds = [r["date"] for r in index_rows if r["date"] < d]
                if ds:
                    prev_d = ds[-1]
            if prev_d:
                idx_chg = (px_by_date[d] / px_by_date[prev_d] - 1.0) * 100
        sig_type = None
        if amt <= th_redeem:
            sig_type = "redeem"
        elif amt >= th_sub and idx_chg is not None and idx_chg < th_drop:
            sig_type = "support"
        if sig_type:
            signals.append({"date": d, "type": sig_type, "amt_yi": round(amt, 1),
                            "index_chg_pct": None if idx_chg is None else round(idx_chg, 2)})
    return signals


def sma_series(closes, window=250):
    out, s = [], 0.0
    for i, c in enumerate(closes):
        s += c
        if i >= window:
            s -= closes[i - window]
        out.append(s / window if i >= window - 1 else None)
    return out


def load_config():
    try:
        cfg = json.loads((REPO / "config" / "sectors.json").read_text(encoding="utf-8"))
        return cfg.get("broad_etf") or {}
    except (OSError, ValueError):
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", default=str(REPO / "output" / "broad_etf.json"))
    ap.add_argument("--flow-days", type=int, default=FLOW_WINDOW_DAYS,
                    help="份额抓取窗口（日曆日）")
    args = ap.parse_args()

    cfg = load_config()
    codes = [str(c) for c in (cfg.get("codes") or DEFAULT_CODES)]
    index_code = str(cfg.get("index") or DEFAULT_INDEX)
    # 閾值統一從 config 讀（同一組值餵 detect_signals 同 payload，避免 reporting 同計算唔一致）
    th_sub = float(cfg.get("sub_amt", THRESH_SUB))
    th_drop = float(cfg.get("drop_pct", THRESH_DROP))
    th_redeem = float(cfg.get("redeem_amt", THRESH_REDEEM))
    valid_days = int(cfg.get("valid_days") or SUPPORT_VALID_DAYS)
    today = dt.date.today()
    beg_kline = today - dt.timedelta(days=430)     # ≈300 根日K
    start_shares = today - dt.timedelta(days=args.flow_days)

    log(f"宽基 ETF：{codes}｜指数 {index_code}｜份额窗口 {start_shares} → {today}")
    klines, index_rows = fetch_klines(codes, index_code, beg_kline)
    if not klines:
        raise SystemExit("所有宽基 ETF K线抓取失败（请检查网络/源）")

    unit_u = detect_share_unit(codes)
    shares_by_date, names = fetch_share_window(codes, start_shares, today, unit_u)
    flows, per_code_amt = compute_flows(shares_by_date, klines, codes)
    if not flows:
        raise SystemExit("份额/价格无法合成净申购序列（窗口内无有效重叠数据）")
    # 单位 sanity check：单日合计净申购历史多见十亿级；全窗口峰值 <1 亿＝单位口径疑似有误
    peak = max((abs(f["total"]) for f in flows), default=0.0)
    if peak < 1.0:
        log(f"Sanity check：单日合计净申购峰值仅 {peak:.2f} 亿（历史多见十亿级），"
            "份额单位口径疑似有误，请检查上方单位自检日志", "WARN")
    signals = detect_signals(flows, index_rows, cfg)

    # 最新信号状态（含有效期）
    flow_dates = [f["date"] for f in flows]
    last_signal = signals[-1] if signals else None
    active = {"support": False, "redeem": False, "support_days": 0,
              "last_date": "", "last_amt": None, "last_type": ""}
    if last_signal:
        last_idx = flow_dates.index(last_signal["date"])
        days_since = len(flow_dates) - 1 - last_idx
        active.update({"last_date": last_signal["date"],
                       "last_amt": last_signal["amt_yi"],
                       "last_type": last_signal["type"]})
        if last_signal["type"] == "support" and days_since <= valid_days:
            active["support"] = True
            active["support_days"] = valid_days - days_since
        if last_signal["type"] == "redeem" and days_since <= valid_days:
            active["redeem"] = True

    # ETF 蜡烛图数据（不复权；信号日标记：护盘/赎回分开，模板分别着色）
    support_dates = {s["date"] for s in signals if s["type"] == "support"}
    redeem_dates = {s["date"] for s in signals if s["type"] == "redeem"}
    etf_payload = []
    for code in codes:
        rows = klines.get(code, [])
        if len(rows) < 30:
            continue
        tail = rows[-CANDLE_BARS:]
        tail_dates = {r["date"] for r in tail}
        sma = sma_series([r["close"] for r in rows])[-CANDLE_BARS:]
        amt_map = per_code_amt.get(code, {})
        etf_payload.append({
            "code": code,
            "name": names.get(code, code),
            "candle": {
                "dates": [r["date"][5:] for r in tail],
                "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
                "vols": [r["volume"] for r in tail],
                "SMA250": [None if v is None else round(v, 3) for v in sma],
            },
            "support_dates": sorted(d[5:] for d in support_dates if d in tail_dates),
            "redeem_dates": sorted(d[5:] for d in redeem_dates if d in tail_dates),
            "own_flows": [{"date": d, "amt": v} for d, v in
                          sorted(amt_map.items()) if d >= tail[0]["date"]],
        })

    # 净流入长条图数据（近 60 个交易日）
    recent = flows[-60:]
    flow_payload = [{"date": f["date"], "amt": f["total"],
                     "support": any(s["date"] == f["date"] and s["type"] == "support"
                                    for s in signals),
                     "redeem": any(s["date"] == f["date"] and s["type"] == "redeem"
                                   for s in signals)}
                    for f in recent]

    payload = {
        "as_of": flows[-1]["date"],
        "codes": codes,
        "index_code": index_code,
        "thresholds": {"sub_amt": th_sub, "drop_pct": th_drop,
                       "redeem_amt": th_redeem, "valid_days": valid_days},
        "active": active,
        "signals": signals,
        "flows": flow_payload,
        "etfs": etf_payload,
        "unit_note": ("净申购＝份额变化×不复权收盘价；份额取自上交所官方接口"
                      + ("（TOT_VOL 原始单位＝亿份，已换算）" if unit_u > 1 else "")),
        "stats_note": ("回测（2013-2026，3383 交易日）：大跌日＋≥100亿申购 → 次日超额 +106bp、"
                       "胜率 69%（5日 +164bp、80%），有效期约 20 个交易日；"
                       "≤-100亿赎回 → 60日 -535bp、胜率 22%（赎回侧更稳健）。"
                       "样本集中于 2024/2026 政策周期，去聚类后显着性下降——"
                       "只作定性过滤器（收紧止盈/不追空），不是可照抄的进场信号。"),
        "caveat_note": "ETF 净申购≠国家队（代理指标，混有保险/理财/机构申赎）；份额 T 日晚间披露。",
        "source_note": "上交所份额接口 + 东方财富不复权日K（fqt=0）",
    }
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    log(f"WROTE {out}（信号 {len(signals)} 个 / 净流入序列 {len(flows)} 日 / ETF {len(etf_payload)} 只）")
    if last_signal:
        log(f"最近信号：{last_signal['date']} {last_signal['type']} {last_signal['amt_yi']}亿")
    else:
        log("窗口内无护盘/赎回信号")


if __name__ == "__main__":
    main()