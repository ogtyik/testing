# -*- coding: utf-8 -*-
"""数据采集层。

数据源设计（全部免 API Key）：
- 新浪财经 hq.sinajs.cn：美股指数/行业ETF/大市值美股/ADR/港股/恒指期货/汇率（主源，已验证）
- FRED fredgraph.csv：2Y/10Y 美债收益率（主源；runner 偶发超时，yfinance 备用）
- 东方财富 push2 kamt：南向资金（主源，已验证）
- yfinance：VIX / 美元指数 / 亚太指数 / 美债备用（备用源，处理 cookie+crumb）
- 腾讯财经 fqkline：恒指/恒生科技历史序列（主源）
- 港交所 CCASS：标准表单流程（best-effort，失败优雅降级）
- 恒生银行牛熊证超级市场 cbbcBandChart：牛熊街货分布（与豆包原任务同源，已验证）

每个采集函数都不抛异常：失败时返回空值/None，并在返回结构中标记 source_status。
"""
from __future__ import annotations

import datetime as dt
import logging
import re
import time
from typing import Any, Optional

import requests

from . import config

log = logging.getLogger("briefing.sources")

UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
SINA_HEADERS = {"User-Agent": "Mozilla/5.0", "Referer": "https://finance.sina.com.cn"}


# --------------------------------------------------------------------------
# 工具函数
# --------------------------------------------------------------------------
def _to_float(v: Any) -> Optional[float]:
    try:
        f = float(v)
        return f if f == f else None  # 排除 NaN
    except (TypeError, ValueError):
        return None


def _safe(fn, default=None):
    """执行 fn，任何异常都返回 default（数据采集层不允许抛异常）。"""
    try:
        return fn()
    except Exception as e:  # noqa: BLE001
        log.warning("source call failed: %s", e)
        return default


def _retry(fn, tries: int = 3, delay: float = 2.0):
    """带退避重试的 _safe：网络抖动（如 FRED 偶发超时）时更稳。"""
    last = None
    for i in range(tries):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001
            last = e
            if i < tries - 1:
                time.sleep(delay * (i + 1))
    log.warning("source call failed after %d tries: %s", tries, last)
    return None


# --------------------------------------------------------------------------
# 新浪财经
# --------------------------------------------------------------------------
def sina_fetch(codes: str) -> dict[str, str]:
    """批量拉取新浪行情，返回 {代码: 原始逗号字符串}。网络抖动时重试一次。"""
    url = f"https://hq.sinajs.cn/list={codes}"
    last_err = None
    for i in range(2):
        try:
            r = requests.get(url, headers=SINA_HEADERS, timeout=15)
            r.raise_for_status()
            txt = r.content.decode("gbk", errors="replace")
            out: dict[str, str] = {}
            for line in txt.strip().splitlines():
                m = re.match(r'var hq_str_(\w+)="([^"]*)"', line)
                if m:
                    out[m.group(1)] = m.group(2)
            return out
        except Exception as e:  # noqa: BLE001
            last_err = e
            if i == 0:
                time.sleep(1.0)
    log.warning("sina_fetch failed after retry: %s", last_err)
    return {}


def parse_rt_hk(raw: str) -> Optional[dict]:
    """解析新浪 rt_hk 港股/指数字段。"""
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 9:
        return None
    return {
        "en_name": f[0], "name": f[1],
        "open": _to_float(f[2]), "prev_close": _to_float(f[3]),
        "high": _to_float(f[4]), "low": _to_float(f[5]),
        "last": _to_float(f[6]), "change": _to_float(f[7]), "pct": _to_float(f[8]),
        "turnover": _to_float(f[11]) if len(f) > 11 else None,
        "volume": _to_float(f[12]) if len(f) > 12 else None,
        "high52w": _to_float(f[15]) if len(f) > 15 else None,
        "low52w": _to_float(f[16]) if len(f) > 16 else None,
        "raw_time": None,
    }


def parse_gb(raw: str) -> Optional[dict]:
    """解析新浪 gb_ 美股/ETF/ADR 字段。"""
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 8:
        return None
    return {
        "name": f[0],
        "last": _to_float(f[1]), "pct": _to_float(f[2]),
        "time": f[3] if len(f) > 3 else None,
        "change": _to_float(f[4]) if len(f) > 4 else None,
        "open": _to_float(f[5]) if len(f) > 5 else None,
        "high": _to_float(f[6]) if len(f) > 6 else None,
        "low": _to_float(f[7]) if len(f) > 7 else None,
        "high52w": _to_float(f[8]) if len(f) > 8 else None,
        "low52w": _to_float(f[9]) if len(f) > 9 else None,
        "volume": _to_float(f[10]) if len(f) > 10 else None,
    }


def parse_hf(raw: str) -> Optional[dict]:
    """解析新浪 hf_ 期货字段：最新/最高/最低/昨收/时间。"""
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 9:
        return None
    return {
        "last": _to_float(f[0]),
        "high": _to_float(f[4]), "low": _to_float(f[5]),
        "time": f[6], "date": f[12] if len(f) > 12 else None,
        "prev": _to_float(f[7]), "open": _to_float(f[8]),
        "name": f[-1] if f[-1] else None,
    }


def parse_a_share(raw: str) -> Optional[dict]:
    """解析新浪 A 股指数/个股字段（與 rt_hk 不同！）。

    实测 A 股格式：名称,今开,昨收,现价,最高,最低,买一,卖一,成交量,成交额,...,日期,时间
    → f[1] 今開、f[2] 昨收、f[3] 現價、f[4] 最高、f[5] 最低。
    """
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 6:
        return None
    last = _to_float(f[3])
    prev = _to_float(f[2])
    change = (last - prev) if (last is not None and prev is not None) else None
    pct = (last / prev - 1) * 100 if (last is not None and prev) else None
    return {
        "name": f[0],
        "open": _to_float(f[1]), "prev_close": prev, "last": last,
        "high": _to_float(f[4]), "low": _to_float(f[5]),
        "change": round(change, 2) if change is not None else None,
        "pct": round(pct, 2) if pct is not None else None,
        "volume": _to_float(f[8]) if len(f) > 8 else None,
        "amount": _to_float(f[9]) if len(f) > 9 else None,
    }


def parse_fx(raw: str) -> Optional[dict]:
    """解析新浪 fx_ 汇率字段。

    实测格式：时间,买价,卖价,昨收,昨结,最高,最低,开盘,中间价(现价),名称,涨跌额,涨跌幅,...
    f[8] 為中間價（現價）；f[1]/f[2] 為買/賣價；f[9] 為名稱（末尾是日期，勿取 f[-1]）。
    """
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 3:
        return None
    bid = _to_float(f[1])
    ask = _to_float(f[2])
    mid = _to_float(f[8]) if len(f) > 8 else None
    last = mid if mid is not None else ((bid + ask) / 2 if (bid is not None and ask is not None) else bid)
    name = f[9] if len(f) > 9 and f[9] else None
    if name and re.match(r"^\d{4}-\d{2}-\d{2}", name):
        name = None
    return {
        "time": f[0], "last": last, "bid": bid, "ask": ask,
        "prev_close": _to_float(f[3]) if len(f) > 3 else None,
        "name": name,
    }


# --------------------------------------------------------------------------
# 模块采集
# --------------------------------------------------------------------------
def collect_us_market() -> dict:
    """模块1：隔夜美股（指数 / 板块 / 大市值个股）。"""
    codes = ",".join(list(config.US_INDEX_SINA.values()) + list(config.US_SECTOR_ETF.values()) + list(config.US_MEGACAP.values()))
    data = _safe(lambda: sina_fetch(codes), {})
    indices, sectors, megacap = {}, {}, {}
    for k, c in config.US_INDEX_SINA.items():
        indices[k] = parse_gb(data.get(c))
    for k, c in config.US_SECTOR_ETF.items():
        sectors[k] = parse_gb(data.get(c))
    for k, c in config.US_MEGACAP.items():
        megacap[k] = parse_gb(data.get(c))
    return {"indices": indices, "sectors": sectors, "megacap": megacap,
            "source": "sina_gb", "status": "ok" if indices.get("spx") else "missing"}


def collect_rates_and_assets() -> dict:
    """模块2：美债 2Y/10Y（FRED 主源 + yfinance 备用）、油、金、VIX、DXY。"""
    out = {"yields": {}, "commodities": {}, "vix": None, "dxy": None, "source": {}}

    # 美债：FRED（GitHub runner 上偶发超时，加重试；仍失败则 yfinance 备用）
    def _fred():
        url = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS2,DGS10"
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        lines = [l for l in r.text.strip().splitlines() if l and l[0].isdigit()]
        if not lines:
            return {}
        last = lines[-1].split(",")
        return {"date": last[0], "y2": _to_float(last[1]), "y10": _to_float(last[2])}
    fred = _retry(_fred, tries=3, delay=2.0) or {}
    if fred.get("y2") and fred.get("y10"):
        out["yields"] = {"date": fred.get("date"), "y2": fred["y2"], "y10": fred["y10"]}
        out["source"]["yields"] = "fred"
    else:
        # FRED 备用：yfinance 美债收益率（runner 上已验证 yfinance 可用）
        yf_yields = {}
        for key, ticker in (("y10", "^TNX"), ("y5", "^FVX"), ("y3m", "^IRX")):
            v = _safe(lambda t=ticker: yf_last(t), None)
            if v and v.get("last") is not None:
                yf_yields[key] = v["last"]
        if yf_yields:
            out["yields"] = {"date": dt.date.today().isoformat(), **yf_yields,
                             "note": "FRED 主源逾時，改由 yfinance 提供（2Y 無對應符號，暫缺）"}
            out["source"]["yields"] = "yfinance"

    # 油/金（新浪期货）
    codes = ",".join(config.COMMODITY_SINA.values())
    data = _safe(lambda: sina_fetch(codes), {})
    for k, c in config.COMMODITY_SINA.items():
        out["commodities"][k] = parse_hf(data.get(c))
    if out["commodities"]:
        out["source"]["commodities"] = "sina_hf"

    # VIX / DXY（yfinance 备用源；新浪无对应代码则跳过）
    for key, ticker in config.GLOBAL_INDEX_YF.items():
        v = _safe(lambda t=ticker: yf_last(t), None)
        if v:
            if key == "VIX":
                out["vix"] = v
            elif key in ("美元指数DXY", "美元指數DXY"):
                out["dxy"] = v
            out["source"][key] = "yfinance"
    return out


def yf_last(ticker: str) -> Optional[dict]:
    """yfinance 单标的快照：现价 / 涨跌幅 / 前收。"""
    import yfinance as yf
    t = yf.Ticker(ticker)
    info = t.fast_info
    last = _to_float(getattr(info, "last_price", None))
    if last is None:
        return None
    prev = _to_float(getattr(info, "previous_close", None))
    pct = None
    if prev:
        pct = (last / prev - 1) * 100
    return {"last": last, "pct": pct, "prev_close": prev, "ticker": ticker}


def collect_adr_premarket() -> dict:
    """模块3：ADR 盘前折价（对比港股昨收）。"""
    gb_codes = ",".join(v["gb"] for v in config.ADR_MAP.values())
    # 新浪 rt_hk 港股代码须 5 位补零（如 0700 → 00700）
    hk_codes = ",".join("rt_hk" + k.split(".")[0].zfill(5)
                        for k in config.ADR_MAP if k.endswith(".HK"))
    data = _safe(lambda: sina_fetch(gb_codes + "," + hk_codes + ",fx_susdhkd"), {})

    usdhkd = parse_fx(data.get("fx_susdhkd"))
    rows = []
    for hk_code, cfg in config.ADR_MAP.items():
        adr = parse_gb(data.get(cfg["gb"]))
        hk = (parse_rt_hk(data.get("rt_hk" + hk_code.split(".")[0].zfill(5)))
              if hk_code.endswith(".HK") else None)
        row = {"name": cfg["name"], "hk_code": hk_code, "adr": adr, "hk": hk}
        # 折算价与折溢价：港股折算价(HKD) = ADR价(USD) × USDHKD ÷ 每股ADR对应港股股数(ratio)
        if adr and adr.get("last") and hk and hk.get("prev_close") and usdhkd and usdhkd.get("last"):
            implied = adr["last"] * usdhkd["last"] / cfg["ratio"]
            discount = (implied / hk["prev_close"] - 1) * 100
            row["implied_hkd"] = round(implied, 2)
            row["discount_pct"] = round(discount, 2)
        rows.append(row)
    return {"rows": rows, "usdhkd": usdhkd, "source": "sina_gb+rt_hk", "status": "ok" if rows else "missing"}


def collect_futures_and_basis() -> dict:
    """模块4：恒指期货（夜期）+ 期现基差。OI 无免费源，标记暂缺。"""
    data = _safe(lambda: sina_fetch("hf_HSI,rt_hkHSI"), {})
    fut = parse_hf(data.get("hf_HSI"))
    hsi = parse_rt_hk(data.get("rt_hkHSI"))
    basis = None
    if fut and hsi and fut.get("last") and hsi.get("last"):
        basis = round(fut["last"] - hsi["last"], 2)
    note = ""
    basis_suspect = False
    if fut and fut.get("time") and fut.get("date"):
        # 期貨行情時點：早晨採集時可能為前一日日盤收盤價（夜盤已收但接口未刷新），基差含義不同
        # 日盤時段 09:30–16:00；夜盤 17:15–次日03:00。落在日盤時段 → 不是夜盤收盤價
        try:
            t = dt.datetime.strptime(f"{fut['date']} {fut['time']}", "%Y-%m-%d %H:%M:%S")
            if 9 <= t.hour < 17:
                basis_suspect = True
                note = f"期貨時點 {fut['time']} 疑為日盤收盤價，基差僅供參考"
        except (ValueError, TypeError):
            pass
    return {"futures": fut, "hsi_cash": hsi, "basis": basis,
            "basis_suspect": basis_suspect,
            "oi_note": "恒指期貨未平倉合約(OI)無免費數據源，本期暫缺",
            "note": note,
            "status": "ok" if fut else "missing"}


def collect_southbound(state: dict) -> dict:
    """模块5：南向资金。当日实时（东财）+ 历史（state 累积，形成连续趋势）。"""
    today = {}

    def _em():
        url = ("https://push2.eastmoney.com/api/qt/kamt/get"
               "?fields1=f1,f2,f3,f4&fields2=f51,f52,f53,f54,f55,f56"
               "&ut=b2884a393a59ad64002292a3e90d46a5")
        r = requests.get(url, headers=UA, timeout=20)
        d = r.json().get("data") or {}
        out = {}
        for k in ("sh2hk", "sz2hk", "hk2sh", "hk2sz"):
            v = d.get(k)
            if not v:
                out[k] = {"net": None, "date": None, "placeholder": True}
                continue
            net = _to_float(v.get("dayNetAmtIn"))
            th = _to_float(v.get("dayAmtThreshold"))
            # 休市/未刷新时东财返回占位值：净流入==当日额度 且 剩余额度==0（status=3）
            placeholder = (
                net is not None and th is not None
                and net >= th
                and _to_float(v.get("dayAmtRemain")) == 0
            )
            out[k] = {"net": None if placeholder else net,
                      "date": v.get("date2"),
                      "placeholder": placeholder}
        return out
    em = _safe(_em, {})
    placeholder_hit = False
    if em:
        sh_raw = em.get("sh2hk", {}).get("net")
        sz_raw = em.get("sz2hk", {}).get("net")
        placeholder_hit = bool(em.get("sh2hk", {}).get("placeholder")
                              or em.get("sz2hk", {}).get("placeholder"))
        # 东财口径为万元：日额度 4200000 = 420 亿元 → ÷10000 换算为亿元
        sh = round(sh_raw / 10000, 2) if sh_raw is not None else None
        sz = round(sz_raw / 10000, 2) if sz_raw is not None else None
        if sh is not None or sz is not None:
            today = {"sh2hk": sh, "sz2hk": sz,
                     "total": round((sh or 0) + (sz or 0), 2),
                     "unit": "億元人民幣（東財日淨流入口徑，萬元÷10000）",
                     "date": em.get("sh2hk", {}).get("date"),
                     "status": em.get("sh2hk", {}).get("status"),
                     "placeholder": placeholder_hit}
    if placeholder_hit and not today:
        today = {}
    # 歷史趨勢（上次運行起累計；兼容舊條目：原始萬元口徑 total≥100000 視為未換算）
    # 過濾規則：佔位值（休市未刷新，淨流入=當日額度）不計入趨勢；不採用數值閾值，
    # 因為真實大額淨流入可能超過 400 億，靠總額反推會誤殺。
    history = []
    for h in (state.get("southbound_history", []) if state else []):
        total = h.get("total")
        if total is None:
            continue
        if h.get("placeholder"):  # 佔位值（休市未刷新）不計入趨勢
            continue
        if total >= 100000:  # 舊條目為萬元口徑 → 換算為億元
            total = round(total / 10000, 2)
        history.append(dict(h, total=total, unit="億元人民幣"))
    return {"today": today, "history": history[-10:], "source": "eastmoney_kamt",
            "status": "ok" if today else "missing",
            "note": "" if today else "東財南向接口返回佔位值（休市未刷新，淨流入=當日額度），本期數據暫缺"}


def collect_global_indices() -> dict:
    """模块7：亚太市场（日经/KOSPI/台湾）+ A股指数。"""
    out = {}
    # 先试 yfinance
    for key, ticker in config.GLOBAL_INDEX_YF.items():
        if key in ("VIX", "美元指数DXY", "美元指數DXY"):
            continue
        v = _safe(lambda t=ticker: yf_last(t), None)
        if v:
            out[key] = v
    # A股（新浪；字段与 rt_hk 不同，必须用 parse_a_share）
    a = _safe(lambda: sina_fetch("sh000001,sz399001,sz399006"), {})
    a_out = {}
    for c, n in (("sh000001", "上證指數"), ("sz399001", "深證成指"), ("sz399006", "創業板指")):
        p = parse_a_share(a.get(c))
        if p:
            a_out[n] = {"last": p["last"], "pct": p["pct"], "prev_close": p["prev_close"],
                        "open": p["open"], "high": p["high"], "low": p["low"], "name": p["name"]}
    return {"asia": out, "a_share": a_out, "source": "yfinance+sina"}


def collect_hk_stocks() -> dict:
    """港股核心权重股快照（收盘/涨跌）。"""
    codes = ",".join("rt_hk" + c for c in config.HK_CORE)
    data = _safe(lambda: sina_fetch(codes), {})
    out = {}
    for c, name in config.HK_CORE.items():
        p = parse_rt_hk(data.get("rt_hk" + c))
        if p:
            out[c] = {"name": name, "last": p["last"], "pct": p["pct"],
                      "prev_close": p["prev_close"], "high": p["high"], "low": p["low"]}
    return {"stocks": out, "source": "sina_rt_hk", "status": "ok" if out else "missing"}


def tencent_kline(symbol: str, days: int = 8) -> list[dict]:
    """腾讯财经日 K 线：symbol 形如 hkHSI / hkHSTECH（已实测可用）。

    返回 [{date, close}]，按日期升序。Yahoo 无 ^HSTECH 符号，恒生科技改用此源。
    """
    url = f"https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param={symbol},day,,,{days + 2},qfq"
    r = requests.get(url, headers=UA, timeout=20)
    j = r.json()
    if j.get("code") != 0:
        return []
    node = j.get("data", {}).get(symbol, {})
    rows_raw = node.get("day") or node.get("qfqday") or []
    rows = []
    for row in rows_raw:
        if len(row) < 3:
            continue
        close = _to_float(row[2])  # [date, open, close, high, low, vol]
        if close is not None:
            rows.append({"date": row[0], "close": round(close, 2)})
    return rows[-days:]


def collect_hsi_history(days: int = 8) -> dict:
    """恒指/恒生科技近 N 个交易日收盘序列（腾讯 K 线主源，yfinance 备用）。"""
    out = {}
    for key, symbol in (("HSI", "hkHSI"), ("HSTECH", "hkHSTECH")):
        h = _safe(lambda s=symbol, d=days: tencent_kline(s, d), [])
        if not h:
            h = _safe(lambda s=key, d=days: yf_history({"HSI": "^HSI", "HSTECH": "^HSTECH"}[s], d), [])
        if h:
            out[key] = h
    return out


def yf_history(ticker: str, days: int = 8):
    """yfinance 最近 days 个交易日 {date, close} 列表。"""
    import yfinance as yf
    df = yf.download(ticker, period=f"{max(days + 3, 5)}d", interval="1d", progress=False, auto_adjust=True)
    if df is None or df.empty:
        return []
    rows = []
    for idx, row in df.iterrows():
        close = _to_float(row.get("Close"))
        if close is not None:
            rows.append({"date": idx.strftime("%Y-%m-%d"), "close": round(close, 2)})
    return rows[-days:]


# --------------------------------------------------------------------------
# CCASS（best-effort）
# --------------------------------------------------------------------------
def collect_ccass(date_str: str) -> dict:
    """模块8：CCASS 核心权重持仓变动（精简版）。

    标准 ASP.NET 表单流程（已实测修复）：
    - 搜索按钮是 LinkButton（__doPostBack），提交必须带 __EVENTTARGET=btnSearch；
    - 日期格式必须为 YYYY/MM/DD（txtShareholdingDate / originalShareholdingDate），
      today 为紧凑 YYYYMMDD；
    - 每次 POST 后 __VIEWSTATE 会更新，下一次查询必须复用新的令牌；
    - 成功标志：返回表格含 class 'table-sort' / 'table-mobile-list'。
    失败则优雅降级，由渲染层标注暂缺。
    """
    try:
        import bs4
        s = requests.Session()
        s.headers.update(UA)
        page = s.get("https://www3.hkexnews.hk/sdw/search/searchsdw.aspx", timeout=30)
        vs = re.search(r'name="__VIEWSTATE" id="__VIEWSTATE" value="([^"]*)"', page.text)
        vg = re.search(r'name="__VIEWSTATEGENERATOR" id="__VIEWSTATEGENERATOR" value="([^"]*)"', page.text)
        if not (vs and vg):
            return {"status": "missing", "note": "無法獲取 CCASS 表單令牌"}

        y, m, d = date_str.split("-")
        date_slash = f"{y}/{m}/{d}"
        date_compact = f"{y}{m}{d}"

        results = {}
        ok_count = 0
        viewstate = vs.group(1)
        viewgen = vg.group(1)
        deadline = time.time() + 120  # 8 隻股 × 40s 最壞 5 分+；被攔截時總超時 120s 提前結束
        for code in config.CCASS_WATCH:
            if time.time() > deadline:
                log.warning("CCASS deadline hit after %d stocks, return partial", ok_count)
                break
            data = {
                "__VIEWSTATE": viewstate, "__VIEWSTATEGENERATOR": viewgen,
                "__EVENTTARGET": "btnSearch", "__EVENTARGUMENT": "",
                "today": date_compact, "sortBy": "shareholding", "sortDirection": "desc",
                "originalShareholdingDate": date_slash, "alertMsg": "",
                "txtShareholdingDate": date_slash, "txtStockCode": code, "txtStockName": "",
                "txtParticipantID": "", "txtParticipantName": "", "txtSelPartID": "",
            }
            r = s.post("https://www3.hkexnews.hk/sdw/search/searchsdw.aspx", data=data, timeout=40)
            # 下一次查询复用本次返回的新 VIEWSTATE
            m_vs = re.search(r'name="__VIEWSTATE" id="__VIEWSTATE" value="([^"]*)"', r.text)
            if m_vs:
                viewstate = m_vs.group(1)
            m_vg = re.search(r'name="__VIEWSTATEGENERATOR" id="__VIEWSTATEGENERATOR" value="([^"]*)"', r.text)
            if m_vg:
                viewgen = m_vg.group(1)

            soup = bs4.BeautifulSoup(r.text, "lxml")
            tbl = (soup.find("table", class_=re.compile("table-sort"))
                   or soup.find("table", class_=re.compile("mobile-list"))
                   or soup.find("table", {"id": "searchResult"}))
            if not tbl:
                results[code] = {"error": "no result table"}
                continue
            rows = []
            for tr in tbl.find_all("tr")[1:]:
                tds = [td.get_text(strip=True) for td in tr.find_all("td")]
                if len(tds) >= 5:
                    pid = re.sub(r"^Participant ID\s*:?\s*", "", tds[0])
                    name = re.sub(r"^Name of CCASS Participant[^:]*:?\s*", "", tds[1])
                    shares = re.sub(r"[^\d]", "", tds[3])
                    pct_raw = re.sub(r"^% of the total[^:]*:?\s*", "", tds[4])
                    pct = re.sub(r"[^\d.%-]", "", pct_raw)
                    rows.append({"participant": name, "id": pid,
                                 "shares": shares, "pct": pct})
            if not rows:
                results[code] = {"error": "empty table"}
                continue
            results[code] = {"top": rows[:8], "total_rows": len(rows)}
            ok_count += 1
        if ok_count == 0:
            return {"status": "missing", "date": date_str,
                    "note": "CCASS 搜索未返回結果（可能被網絡攔截），本期暫缺", "data": {}}
        if ok_count < len(config.CCASS_WATCH):
            return {"status": "partial", "date": date_str, "data": results,
                    "note": f"CCASS 部分完成（{ok_count}/{len(config.CCASS_WATCH)} 隻，總超時提前結束）"}
        return {"status": "ok", "date": date_str, "data": results}
    except Exception as e:  # noqa: BLE001
        log.warning("CCASS unavailable: %s", e)
        return {"status": "missing", "note": f"CCASS 抓取失敗（{type(e).__name__}），本期暫缺"}


# --------------------------------------------------------------------------
# 牛熊证街货（best-effort）
# --------------------------------------------------------------------------
def collect_cbbc_street(date_str: str) -> dict:
    """模块9：恒指牛熊证街货分布（双向条形图数据源）。

    数据源：恒生银行认股证及牛熊证超级市场 cbbcBandChart JSON 接口
    （https://www.cbbc.hangseng.com/zh-cn/cbbc/cbbc-outstanding-chart 页面的数据接口，
    与豆包原定时任务同源；港交所每日 xls 已实测各种 URL 模式全 404，属死路）。

    接口字段（已实测）：
    - mainData[]: {fr, to, ty(bull/bear), d1..d6(相對期指張數近6日), o1..o6(對沖股數千)}
    - furtherData: {sdate(实际数据日期), sumBull[6], sumBear[6], udates[6]}

    d1 = 最新交易日相對期指張數（豆包原任務口徑：如 24,600-24,699 區 1,237 張）。
    """
    try:
        # 恒生接口的 sdate 接受 YYYY-MM-DD / YYYY/MM/DD，实际数据日期以 furtherData.sdate 为准
        url = ("https://www.cbbc.hangseng.com/zh-cn/data/cbbcBandChart"
               f"?pricedetails=0&ucode=HSI&step=10&spread=100&sdate={date_str}")
        r = requests.get(url, headers=UA, timeout=30)
        r.raise_for_status()
        j = r.json()
        md = j.get("mainData") or []
        if not md:
            return {"status": "missing", "note": "恒生街貨接口未返回數據，本期暫缺"}
        bulls, bears = [], []
        for item in md:
            ty = item.get("ty")
            fr = _to_float(item.get("fr"))
            d1 = _to_float(item.get("d1"))  # 最新交易日相對期指張數
            if fr is None or d1 is None:
                continue
            if ty == "bull":
                bulls.append((int(fr), round(d1, 1)))
            elif ty == "bear":
                bears.append((int(fr), round(d1, 1)))
        # 高→低排列（渲染层 y 轴按此顺序）
        bulls.sort(key=lambda kv: -kv[0])
        bears.sort(key=lambda kv: -kv[0])
        if not bulls and not bears:
            return {"status": "missing", "note": "恒生街貨接口返回空表，本期暫缺"}
        fd = j.get("furtherData") or {}
        sum_bull = fd.get("sumBull") or []
        sum_bear = fd.get("sumBear") or []
        ratio_note = ""
        if sum_bull and sum_bear:
            try:
                tb, tr = float(sum_bull[0]), float(sum_bear[0])
                if tb + tr > 0:
                    ratio_note = (f"牛證 {tb/(tb+tr)*100:.1f}% : 熊證 {tr/(tb+tr)*100:.1f}%"
                                  f"（數據日期 {fd.get('sdate') or date_str} 收市後）")
            except (TypeError, ValueError):
                pass
        return {"status": "ok", "bull": bulls, "bear": bears,
                "date": fd.get("sdate") or date_str,
                "ratio": ratio_note,
                "unit": "相對期指張數（恒生銀行官網口徑）",
                "note": ratio_note}
    except Exception as e:  # noqa: BLE001
        log.warning("CBBC street unavailable: %s", e)
        return {"status": "missing", "note": "牛熊街貨數據源暫不可用，本期暫缺"}


# --------------------------------------------------------------------------
# 汇总
# --------------------------------------------------------------------------
def _validate_data(data: dict) -> list[str]:
    """輕量數據質量校驗：明顯越界值打 suspect 標記，供 LLM 謹慎引用。"""
    notes = []
    for row in data.get("adr", {}).get("rows", []):
        d = row.get("discount_pct")
        if d is not None and abs(d) > 15:  # 折溢價異常 → 疑 ADR 代碼/比例配錯
            row["suspect"] = True
            notes.append(f"ADR 折溢價異常（{row.get('name')} {d:+.1f}%）")
    cash = data.get("futures", {}).get("hsi_cash") or {}
    last = cash.get("last")
    if last is not None and not (10000 <= last <= 40000):
        cash["suspect"] = True
        notes.append(f"恒指現貨異常（{last:,.0f}）")
    # basis = 期货 - 现货：现货 suspect 时基差同样不可信，传导标记
    if cash.get("suspect"):
        data["futures"]["basis_suspect"] = True
    return notes


def collect_all(briefing_date: dt.date, last_trade_date: str, state: dict) -> dict:
    """采集全部模块数据，返回结构化 dict（供 LLM prompt 使用）。"""
    data = {
        "briefing_date": briefing_date.isoformat(),
        "last_trade_date": last_trade_date,
        "us_market": collect_us_market(),
        "rates_assets": collect_rates_and_assets(),
        "adr": collect_adr_premarket(),
        "futures": collect_futures_and_basis(),
        "southbound": collect_southbound(state),
        "global": collect_global_indices(),
        "hk_stocks": collect_hk_stocks(),
        "hsi_history": collect_hsi_history(),
        "ccass": collect_ccass(last_trade_date),
        "cbbc_street": collect_cbbc_street(last_trade_date),
    }
    data["validation"] = {"notes": _validate_data(data)}
    return data
