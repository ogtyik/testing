# -*- coding: utf-8 -*-
"""数据采集层。

数据源设计（全部免 API Key）：
- 新浪财经 hq.sinajs.cn：美股指数/行业ETF/大市值美股/ADR/港股/恒指期货/汇率（主源，已验证）
- FRED fredgraph.csv：2Y/10Y 美债收益率（主源，已验证）
- 东方财富 push2 kamt：南向资金（主源，已验证）
- yfinance：VIX / 美元指数 / 亚太指数（备用源，处理 cookie+crumb）
- 港交所 CCASS / 牛熊证日报：标准表单流程（best-effort，失败优雅降级）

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
    """批量拉取新浪行情，返回 {代码: 原始逗号字符串}。"""
    url = f"https://hq.sinajs.cn/list={codes}"
    r = requests.get(url, headers=SINA_HEADERS, timeout=15)
    r.raise_for_status()
    txt = r.content.decode("gbk", errors="replace")
    out: dict[str, str] = {}
    for line in txt.strip().splitlines():
        m = re.match(r'var hq_str_(\w+)="([^"]*)"', line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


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
        "time": f[6],
        "prev": _to_float(f[7]), "open": _to_float(f[8]),
        "name": f[-1] if f[-1] else None,
    }


def parse_fx(raw: str) -> Optional[dict]:
    """解析新浪 fx_ 汇率字段。"""
    if not raw:
        return None
    f = raw.split(",")
    if len(f) < 3:
        return None
    return {"time": f[0], "last": _to_float(f[1]), "name": f[-1] if f[-1] else None}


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

    # 美债：FRED（GitHub runner 上偶发超时，加重试）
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
            elif key == "美元指数DXY":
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
    return {"futures": fut, "hsi_cash": hsi, "basis": basis,
            "oi_note": "恒指期货未平仓合约(OI)无免费数据源，本期暂缺",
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
                     "unit": "亿元人民币（东财日净流入口径，万元÷10000）",
                     "date": em.get("sh2hk", {}).get("date"),
                     "status": em.get("sh2hk", {}).get("status")}
    if placeholder_hit and not today:
        today = {}
    # 历史趋势（上次运行起累计；兼容旧条目：原始万元口径 total≥100000 视为未换算）
    history = []
    for h in (state.get("southbound_history", []) if state else []):
        total = h.get("total")
        if total is None:
            continue
        if total >= 100000:  # 旧条目为万元口径 → 换算为亿元
            total = round(total / 10000, 2)
        if total >= 400:  # ≥400 亿 = 占满每日额度的占位签名，丢弃
            continue
        history.append(dict(h, total=total, unit="亿元人民币"))
    return {"today": today, "history": history[-10:], "source": "eastmoney_kamt",
            "status": "ok" if today else "missing",
            "note": "" if today else "东财南向接口返回占位值（休市未刷新，净流入=当日额度），本期数据暂缺"}


def collect_global_indices() -> dict:
    """模块7：亚太市场（日经/KOSPI/台湾）+ A股指数。"""
    out = {}
    # 先试 yfinance
    for key, ticker in config.GLOBAL_INDEX_YF.items():
        if key in ("VIX", "美元指数DXY"):
            continue
        v = _safe(lambda t=ticker: yf_last(t), None)
        if v:
            out[key] = v
    # A股（新浪）
    a = _safe(lambda: sina_fetch("sh000001,sz399001,sz399006"), {})
    a_out = {}
    for c, n in (("sh000001", "上证指数"), ("sz399001", "深证成指"), ("sz399006", "创业板指")):
        p = parse_rt_hk(a.get(c))  # 字段结构与 rt_hk 相同
        if p:
            a_out[n] = {"last": p["last"], "pct": p["pct"], "prev_close": p["prev_close"]}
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
            return {"status": "missing", "note": "无法获取 CCASS 表单令牌"}

        y, m, d = date_str.split("-")
        date_slash = f"{y}/{m}/{d}"
        date_compact = f"{y}{m}{d}"

        results = {}
        ok_count = 0
        viewstate = vs.group(1)
        viewgen = vg.group(1)
        for code in config.CCASS_WATCH:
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
                    "note": "CCASS 搜索未返回结果（可能被网络拦截），本期暂缺", "data": {}}
        return {"status": "ok", "date": date_str, "data": results}
    except Exception as e:  # noqa: BLE001
        log.warning("CCASS unavailable: %s", e)
        return {"status": "missing", "note": f"CCASS 抓取失败（{type(e).__name__}），本期暂缺"}


# --------------------------------------------------------------------------
# 牛熊证街货（best-effort）
# --------------------------------------------------------------------------
def collect_cbbc_street(date_str: str) -> dict:
    """模块9：恒指牛熊证街货分布（双向条形图数据源）。

    候选源：港交所每日牛熊证报告 xls（每日发布，URL 含日期）。
    免费无 key 的街货接口极不稳定，失败时返回 missing，由渲染层给出占位说明。
    """
    try:
        y, m, d = date_str.split("-")
        url = f"https://www.hkex.com.hk/eng/stat/smstat/cbbc/daily/{y}/cbbc{y}{m}{d}.xls"
        r = requests.get(url, headers=UA, timeout=30)
        if r.status_code != 200 or len(r.content) < 5000:
            return {"status": "missing", "note": "港交所牛熊证每日报告未取到，街货数据本期暂缺"}
        # 解析 xls：工作表含牛证/熊证街货明细（列含收回价、街货量）
        import xlrd
        wb = xlrd.open_workbook(file_contents=r.content)
        buckets = []
        for sh in wb.sheets():
            header = [str(sh.cell_value(0, c)).strip() for c in range(sh.ncols)]
            if not any("收回" in h for h in header):
                continue
            col_idx = {h: i for i, h in enumerate(header)}
            i_strike = col_idx.get("收回價") or col_idx.get("收回价") or 0
            i_oi = next((col_idx.get(k) for k in ("街貨量", "街货量", "街貨(份)", "街货(份)") if k in col_idx), None)
            if i_oi is None:
                continue
            for row in range(1, sh.nrows):
                strike = _to_float(sh.cell_value(row, i_strike))
                oi = _to_float(sh.cell_value(row, i_oi))
                if strike is not None and oi is not None:
                    buckets.append({"strike": strike, "oi": oi})
        if not buckets:
            return {"status": "missing", "note": "报告解析为空，街货数据本期暂缺"}
        bulls = [b for b in buckets if b["strike"] < 100000]
        bears = [b for b in buckets if b["strike"] >= 100000]
        # 按收回价区间聚合（100 点一档），输出按 高→低 排列
        def _agg(items):
            d = {}
            for b in items:
                band = int(b["strike"] // 100 * 100)
                d[band] = d.get(band, 0) + b["oi"]
            return sorted(d.items(), key=lambda kv: -kv[0])
        return {"status": "ok", "bull": _agg(bulls), "bear": _agg(bears), "date": date_str,
                "note": "街货量单位：份（近似期指合约换算见简报正文）"}
    except Exception as e:  # noqa: BLE001
        log.warning("CBBC street unavailable: %s", e)
        return {"status": "missing", "note": "牛熊街货数据源暂不可用，本期暂缺"}


# --------------------------------------------------------------------------
# 汇总
# --------------------------------------------------------------------------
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
    return data
