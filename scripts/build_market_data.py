#!/usr/bin/env python3
"""A股板块轮动数据构建器（港股版 build_market_data.py 的 A 股適配）。

数据源（全部免费接口，GitHub Actions 可直接跑）：
1. 板块强弱：东方财富 push2his 日K（前复权 fqt=1）→ yfinance → Yahoo 降级链，
   核心/主题板块各用 1 只代表 ETF，相对 510300（沪深300ETF）计单日/5日/20日超额。
2. 北向资金：东方财富 RPT_MUTUAL_DEAL_HISTORY（MUTUAL_TYPE=005）。
   ⚠️ 2024-08-19 起沪深港通每日「净买额」停止披露（NET_DEAL_AMT=null，已实测），
   改用「成交额」口径：当日/5日/20日成交额＋较前期放量/缩量。
3. 北向持股增减（加减仓）：东方财富 RPT_MUTUAL_STOCK_NORTHSTA（akshare
   stock_hsgt_hold_stock_em 同源），1日/5日持股市值变化前五（增持比排序）。
4. 国家队持仓＋加减仓：东方财富 F10 十大流通股东（PageSDLTGD，季报口径），
   监控汇金/证金/社保/养老在关键蓝筹持股与增减；另附汇金增持过的宽基 ETF
   份额/规模观察（接口失败自动跳过）。

产出：--output 路径的 live_input.json（schema 见 README / docs/data-sources.md）。
任何外圍数据源失败都只降级（该区缺席＋页脚标注），不中断主流程。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import statistics
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cn_kline import fetch_all as kline_fetch_all  # noqa: E402

CONFIG_PATH = HERE.parent / "config" / "sectors.json"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
EASTMONEY_DC_API = "https://datacenter-web.eastmoney.com/api/data/v1/get"
EASTMONEY_ULIST_API = "https://push2.eastmoney.com/api/qt/ulist.np/get"
EMWEB_F10 = "https://emweb.securities.eastmoney.com/PC_HSF10/ShareholderResearch/PageSDLTGD"
CACHE_DIR = HERE.parent / "data" / "_cache"

# 状态词与港股版同一套（render_brief / template 共用词库）
SHORT_ALLOWED = {"转强", "轮入", "钝化", "整理", "转弱"}


def log(msg, level="INFO"):
    prefix = {"INFO": "[data]", "WARN": "[data:WARN]", "ERROR": "[data:ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


# ──────────────────────────────────────────────
# 基礎工具
# ──────────────────────────────────────────────
def pct(new: float, old: float) -> float:
    return new / old - 1.0


def fmt_pct(value: float) -> str:
    return f"{value * 100:+.1f}%"


def short_status(day_rel: float, rel5: float) -> str:
    if day_rel >= 0.01 and rel5 >= 0.02:
        return "转强"
    if day_rel >= 0.003 and rel5 >= 0:
        return "轮入"
    if day_rel < 0 and rel5 >= 0.02:
        return "钝化"
    if rel5 <= -0.02 and day_rel < -0.003:
        return "转弱"
    return "整理"


def mid_status(rel20: float) -> str:
    if rel20 >= 0.05:
        return "强势"
    if rel20 >= 0.015:
        return "改善"
    if rel20 > -0.015:
        return "中性"
    if rel20 > -0.05:
        return "偏弱"
    return "弱势"


def action_status(short: str, mid: str) -> str:
    if mid == "强势":
        if short == "钝化":
            return "等回调"
        if short == "整理":
            return "不追高"
        return "可留意"
    if mid == "改善":
        return "可留意" if short in {"转强", "轮入"} else "观察"
    if mid == "中性":
        return "暂观察" if short == "转弱" else "观察"
    return "暂回避" if short == "转弱" else "远观"


def sort_by_daily(rows: list[dict], key: str = "当日") -> list[dict]:
    def parse(v):
        m = re.search(r"[-+]?\d+(?:\.\d+)?", str(v).replace("%", ""))
        return float(m.group(0)) if m else float("-inf")
    return sorted(rows, key=lambda x: parse(x[key]), reverse=True)


def closes_of(history_map: dict, code: str):
    return [r["close"] for r in history_map.get(code, [])]


def average_return(history_map: dict, symbols: list[str], lookback: int) -> float:
    vals = []
    for symbol in symbols:
        closes = closes_of(history_map, symbol)
        if len(closes) < lookback + 1:
            continue
        vals.append(pct(closes[-1], closes[-(lookback + 1)]))
    return statistics.mean(vals) if vals else None


def streak_vs_benchmark_aligned(rows: list[dict], bench_rows: list[dict]) -> int:
    bench_by_date = {r["date"]: r["close"] for r in bench_rows}
    streak = 0
    for i in range(len(rows) - 1, 0, -1):
        d0, d1 = rows[i]["date"], rows[i - 1]["date"]
        c0, c1 = rows[i]["close"], rows[i - 1]["close"]
        bc0, bc1 = bench_by_date.get(d0), bench_by_date.get(d1)
        if not (bc0 and bc1):
            break
        if pct(c0, c1) > pct(bc0, bc1):
            streak += 1
        else:
            break
    return streak


def summarize(names: list[str]) -> str:
    return "、".join(names[:2]) if names else ""


def core_breadth_summary(core_rows: list[dict]) -> str:
    ups = sum(1 for row in core_rows if _pct_num(row["当日"]) > 0)
    downs = sum(1 for row in core_rows if _pct_num(row["当日"]) < 0)
    total = len(core_rows)
    if total and ups >= 7:
        verdict = "核心板块扩散"
    elif total and downs >= 6:
        verdict = "核心板块收斂"
    else:
        verdict = "核心板块分化"
    return f"{verdict}（{ups}升/{downs}跌/{total}个）"


def _pct_num(value) -> float:
    m = re.search(r"[-+]?\d+(?:\.\d+)?", str(value).replace("%", ""))
    return float(m.group(0)) if m else 0.0


# ──────────────────────────────────────────────
# 快取（降级用）
# ──────────────────────────────────────────────
def cache_path(name: str) -> Path:
    return CACHE_DIR / name


def read_json_cache(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        log(f"读取快取失败 {path}: {exc}", "WARN")
        return None


def write_json_cache(path: Path, payload: dict) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    except OSError as exc:  # noqa: BLE001
        log(f"写入快取失败 {path}: {exc}", "WARN")


def utcnow_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


# ──────────────────────────────────────────────
# 东方财富 HTTP 工具
# ──────────────────────────────────────────────
def em_get(url: str, params: dict | None = None, referer: str = "https://data.eastmoney.com/",
           timeout: int = 30, retries: int = 3) -> dict:
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Referer": referer})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                payload = json.loads(resp.read().decode("utf-8"))
            return payload
        except Exception as exc:  # noqa: BLE001
            last = exc
            if attempt < retries - 1:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"东方财富接口失败：{last}")


def dc_query(report_name: str, flt: str, sort_columns: str = "", sort_types: str = "",
             page_size: int = 100, page_number: int = 1, extra: dict | None = None):
    params = {
        "reportName": report_name,
        "columns": "ALL",
        "source": "WEB",
        "client": "WEB",
        "filter": flt,
        "pageNumber": str(page_number),
        "pageSize": str(page_size),
    }
    if sort_columns:
        params["sortColumns"] = sort_columns
        params["sortTypes"] = sort_types or "-1"
    if extra:
        params.update(extra)
    payload = em_get(EASTMONEY_DC_API, params)
    if not payload.get("success"):
        raise RuntimeError(payload.get("message") or "dc_query 失败")
    return (payload.get("result") or {}).get("data") or []


# ──────────────────────────────────────────────
# 板块 ETF 配置＋運行时覆核
# ──────────────────────────────────────────────
def load_config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def secid_of_code(code: str) -> str:
    digits = "".join(ch for ch in str(code) if ch.isdigit())
    return ("1." if digits[0] in "569" else "0.") + digits


def verify_etfs(cfg: dict) -> dict:
    """用东方财富行情接口覆核所有 ETF 代码：回传 {code: 官方名称}；
    解析不到的代码剔除（告警），避免配置错误污染报告。"""
    codes = [cfg["benchmark"]["code"]]
    for group in ("core_sectors", "theme_sectors"):
        codes += [x["etf"] for x in cfg.get(group) or []]
    codes = sorted(set(codes))
    secids = ",".join(secid_of_code(c) for c in codes)
    try:
        payload = em_get(EASTMONEY_ULIST_API, {
            "secids": secids, "fields": "f12,f14", "fltt": "2", "pn": "1", "pz": "100",
        }, referer="https://quote.eastmoney.com/")
        diff = ((payload.get("data") or {}).get("diff")) or []
        found = {str(r.get("f12")): str(r.get("f14") or "") for r in diff if r.get("f12")}
    except Exception as exc:  # noqa: BLE001
        log(f"ETF 行情覆核失败（沿用配置名称，不剔除）：{exc}", "WARN")
        names = {cfg["benchmark"]["code"]: cfg["benchmark"]["name"]}
        for group in ("core_sectors", "theme_sectors"):
            for x in cfg.get(group) or []:
                names[x["etf"]] = x.get("etf_name", "")
        return names
    names = {}
    missing = []
    bench = cfg["benchmark"]["code"]
    names[bench] = found.get(bench) or cfg["benchmark"]["name"]
    if bench not in found:
        missing.append(bench)
    for group in ("core_sectors", "theme_sectors"):
        for x in cfg.get(group) or []:
            code = x["etf"]
            if code in found:
                names[code] = found[code]
            else:
                names[code] = x.get("etf_name", "")
                missing.append(code)
    if missing:
        log(f"以下代码行情接口无返回（可能已退市/代码错）：{missing}；"
            "仍保留在池中，K线抓取失败时自动缺席", "WARN")
    return names


def filter_sectors(cfg: dict, etf_names: dict) -> tuple[list, list]:
    """保留 K 线池有效的板块（行情覆核有名称的先保留；覆核失败时全保留）。"""
    def ok(x):
        return bool(etf_names.get(x["etf"]))
    core = [x for x in cfg.get("core_sectors") or [] if ok(x)]
    theme = [x for x in cfg.get("theme_sectors") or [] if ok(x)]
    return core, theme


# ──────────────────────────────────────────────
# 板块强弱行（单 ETF vs 基准）
# ──────────────────────────────────────────────
def build_relative_row(label_key: str, item: dict, etf_names: dict, history_map: dict,
                       bench_day, bench_5, bench_20) -> dict:
    code = item["etf"]
    closes = closes_of(history_map, code)
    day_avg = rel5_avg = rel20_avg = None
    if len(closes) >= 2:
        day_avg = pct(closes[-1], closes[-2])
    if len(closes) >= 6:
        rel5_avg = pct(closes[-1], closes[-6])
    if len(closes) >= 21:
        rel20_avg = pct(closes[-1], closes[-21])
    day = None if (day_avg is None or bench_day is None) else day_avg - bench_day
    rel5 = None if (rel5_avg is None or bench_5 is None) else rel5_avg - bench_5
    rel20 = None if (rel20_avg is None or bench_20 is None) else rel20_avg - bench_20
    short = short_status(day, rel5) if (day is not None and rel5 is not None) else ""
    mid = mid_status(rel20) if rel20 is not None else ""
    return {
        label_key: item["name"],
        "代码": code,
        "ETF": etf_names.get(code, item.get("etf_name", "")),
        "当日": fmt_pct(day) if day is not None else "—",
        "短期": short,
        "中期": mid,
        "动作": action_status(short, mid) if (short and mid) else "",
        # 底线栏位不印在文字简报，供 HTML 报告与除错使用
        "_day_rel": None if day is None else round(day, 6),
        "_rel5": None if rel5 is None else round(rel5, 6),
        "_rel20": None if rel20 is None else round(rel20, 6),
        "_raw_day": None if day_avg is None else round(day_avg, 6),
    }


# ──────────────────────────────────────────────
# 北向资金（成交额口径；净买额已停披露）
# ──────────────────────────────────────────────
def fetch_northbound_rows(limit: int = 30, retries: int = 3) -> list[dict]:
    """东方财富 RPT_MUTUAL_DEAL_HISTORY（MUTUAL_TYPE=005 北向资金）。
    DEAL_AMT 单位＝千万元（以 2024-08-16 最后披露净买额日交叉核实），换算亿＝/100。
    """
    cache_file = cache_path("northbound_flow.json")
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            rows = dc_query("RPT_MUTUAL_DEAL_HISTORY",
                            '(MUTUAL_TYPE="005")',
                            sort_columns="TRADE_DATE", sort_types="-1",
                            page_size=limit)
            cleaned = []
            for row in rows:
                amt_qw = row.get("DEAL_AMT")
                if amt_qw is None:
                    continue
                cleaned.append({
                    "日期": str(row.get("TRADE_DATE", "")).split(" ")[0],
                    "成交额": round(float(amt_qw) / 100.0, 1),   # 千万 → 亿
                    "笔数": row.get("DEAL_NUM"),
                    "涨幅居前": str(row.get("LEAD_STOCKS_NAME") or ""),
                })
            if not cleaned:
                raise RuntimeError("北向成交额数据清洗后为空")
            cleaned.sort(key=lambda x: x["日期"])
            write_json_cache(cache_file, {"fetched_at": utcnow_iso(), "rows": cleaned})
            if attempt > 1:
                log(f"北向成交额第 {attempt} 次嘗试成功")
            return cleaned
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            log(f"北向成交额抓取失败（第 {attempt}/{retries} 次）: {exc}", "WARN")
            if attempt < retries:
                time.sleep(2 ** (attempt - 1))
    cached = read_json_cache(cache_file)
    cached_rows = cached.get("rows", []) if isinstance(cached, dict) else []
    if cached_rows:
        log(f"北向成交额改用快取资料（{len(cached_rows)} 笔，"
            f"最后抓取 {cached.get('fetched_at', 'unknown')}）", "WARN")
        return cached_rows[-limit:]
    log(f"北向成交额实时与快取均不可用，将略过此区: {last_error}", "WARN")
    return []


def summarize_northbound(rows: list[dict]) -> dict:
    """成交额汇总：当日/5日/20日＋较前期放量缩量。
    方向栏＝成交额相对上一同长窗口的变化（放量/缩量/持平），不冒充净流入流出。
    """
    if not rows:
        return {"report_date": "", "rows": [
            {"区间": "当日成交额", "金额": "N/A", "方向": "获取失败"},
            {"区间": "5日成交额", "金额": "N/A", "方向": "获取失败"},
            {"区间": "20日成交额", "金额": "N/A", "方向": "获取失败"},
        ]}
    amts = [r["成交额"] for r in rows]

    def window(n):
        return amts[-n:] if len(amts) >= n else amts

    def prev_window(n):
        if len(amts) < 2 * n:
            return []
        return amts[-2 * n:-n]

    def make_row(label: str, n: int) -> dict:
        cur, prev = window(n), prev_window(n)
        total = sum(cur)
        if not prev:
            direction = "数据不足"
        else:
            diff = total - sum(prev)
            if abs(diff) < 0.02 * max(sum(prev), 1e-9):
                direction = "持平"
            else:
                direction = "较前期放量" if diff > 0 else "较前期缩量"
        return {"区间": label, "金额": f"{total:+,.0f}亿", "方向": direction}

    return {
        "report_date": rows[-1]["日期"],
        "rows": [make_row("当日成交额", 1), make_row("5日成交额", 5), make_row("20日成交额", 20)],
    }


def northbound_sanity_note(rows_raw: list[dict]) -> str:
    if not rows_raw:
        return ""
    if len(rows_raw) < 5:
        return "北向成交额数据少于 5 笔，区间汇总可能不完整"
    amts = [abs(float(r.get("成交额") or 0)) for r in rows_raw[-20:]]
    peak = max(amts)
    if peak > 5000 or peak < 50:
        return f"北向单日成交额峰值 {peak:,.0f} 亿偏离常态（歷史多见 500-3000 亿），单位口径请人手核对"
    return ""


# ──────────────────────────────────────────────
# 北向持股增减（加减仓）前五
# ──────────────────────────────────────────────
def _fmt_amt_yi(value: float) -> str:
    """东方财富持股市值字段单位＝元 → 亿。"""
    return f"{value / 1e8:+,.1f}亿"


def _ratio_text(current: float, change: float) -> str:
    prev = current - change
    if prev <= 0:
        return "-"
    return f"{change / prev * 100:+.2f}%"


def _akshare_north_rank(indicator: str):
    """akshare stock_hsgt_hold_stock_em（北向，今日/5日排行）。"""
    import akshare as ak
    df = ak.stock_hsgt_hold_stock_em(market="北向", indicator=indicator)
    if df is None or df.empty:
        raise RuntimeError(f"akshare 北向{indicator}为空")
    return df


def _north_rows_from_akshare(df, indicator: str, top_n: int, ratio_min: float,
                             out_prefix: str = "1日") -> list[dict]:
    prefix = indicator.split("排")[0]  # 今日 / 5日（akshare 栏名前綴）
    capchg_col = f"{prefix}增持估计-市值"
    cap_col = "今日持股-市值"
    ratio_hold_col = "今日持股-占流通股比"
    out = []
    for row in df.to_dict("records"):
        code = str(row.get("代码", "")).strip()
        name = str(row.get("名称", "")).strip()
        if not code or not name:
            continue
        cap = float(row.get(cap_col) or 0)
        cap_chg = float(row.get(capchg_col) or 0)
        hold_ratio = float(row.get(ratio_hold_col) or 0)
        if cap_chg <= 0:
            continue
        if hold_ratio < ratio_min:
            continue
        out.append({
            "代码": code,
            "名称": name,
            "sym": code,
            "持股占流通比%": f"{hold_ratio:.2f}%",
            f"{out_prefix}增持比%": _ratio_text(cap, cap_chg),
            f"{out_prefix}变化": _fmt_amt_yi(cap_chg),
            "持股市值": f"{cap / 1e8:,.1f}亿",
            "_sort_ratio": cap_chg / max(cap - cap_chg, 1e-9),
            "_cap_chg": cap_chg,
        })
    out.sort(key=lambda x: x["_sort_ratio"], reverse=True)
    out = out[:top_n]
    for item in out:
        item.pop("_sort_ratio", None)
        item.pop("_cap_chg", None)
    return out


def _north_rows_from_api(trade_date: str, interval_type: str, top_n: int,
                         ratio_min: float) -> list[dict]:
    """原始接口备用路径（akshare 挂了先用）。栏位名 defensively 匹配。"""
    rows = dc_query("RPT_MUTUAL_STOCK_NORTHSTA",
                    f"(TRADE_DATE='{trade_date}')(INTERVAL_TYPE=\"{interval_type}\")",
                    sort_columns="ADD_MARKET_CAP", sort_types="-1",
                    page_size=5000)
    if not rows:
        raise RuntimeError(f"NORTHSTA {trade_date} INTERVAL={interval_type} 为空")
    sample = rows[0]
    # 栏位名探测：持股市值／增持市值／占流通股比
    def pick(keys):
        for k in keys:
            for sk in sample:
                if sk.upper() == k:
                    return sk
        for k in keys:
            for sk in sample:
                if k.lower() in sk.lower():
                    return sk
        return None
    cap_key = pick(["HOLD_MARKET_CAP", "HOLD.market.cap", "NORTH_HOLD_MARKET_CAP"])
    chg_key = pick(["ADD_MARKET_CAP", "ADD.market.cap"])
    ratio_key = pick(["HOLD_SHARES_RATIO", "FREE_HOLDNUM_RATIO", "HOLD.ratio"])
    code_key = pick(["SECURITY_CODE", "SECUCODE"])
    name_key = pick(["SECURITY_NAME_ABBR", "SECURITY_NAME"])
    if not (cap_key and chg_key and code_key):
        raise RuntimeError(f"NORTHSTA 栏位无法識別：{list(sample)[:20]}")
    out = []
    for row in rows:
        try:
            cap = float(row.get(cap_key) or 0)
            cap_chg = float(row.get(chg_key) or 0)
            hold_ratio = float(row.get(ratio_key) or 0) if ratio_key else 0.0
        except (TypeError, ValueError):
            continue
        if cap_chg <= 0 or hold_ratio < ratio_min:
            continue
        code = str(row.get(code_key, "")).strip().split(".")[0]
        prefix = "1日" if interval_type == "1" else f"{interval_type}日"
        out.append({
            "代码": code,
            "名称": str(row.get(name_key, "")).strip() if name_key else code,
            "sym": code,
            "持股占流通比%": f"{hold_ratio:.2f}%",
            f"{prefix}增持比%": _ratio_text(cap, cap_chg),
            f"{prefix}变化": _fmt_amt_yi(cap_chg),
            "持股市值": f"{cap / 1e8:,.1f}亿",
            "_sort_ratio": cap_chg / max(cap - cap_chg, 1e-9),
        })
    out.sort(key=lambda x: x["_sort_ratio"], reverse=True)
    out = out[:top_n]
    for item in out:
        item.pop("_sort_ratio", None)
    if not out:
        raise RuntimeError("NORTHSTA 过濾后为空")
    return out


def build_north_stock_leaders(cfg: dict, retries: int = 2) -> dict:
    """北向持股市值变化前五（1日/5日，按增持比排序）＝北向加减仓雷达。"""
    cache_file = cache_path("north_stock_leaders.json")
    nb_cfg = cfg.get("northbound") or {}
    ratio_min = float(nb_cfg.get("hold_ratio_min_pct", 1.0))
    top_n = int(nb_cfg.get("top_n", 5))
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            day_df = _akshare_north_rank("今日排行")
            five_df = _akshare_north_rank("5日排行")
            latest_date = str(day_df.iloc[0].get("日期", "")).split(" ")[0] \
                if "日期" in day_df.columns else ""
            day_top = _north_rows_from_akshare(day_df, "今日排行", top_n, ratio_min, out_prefix="1日")
            five_top = _north_rows_from_akshare(five_df, "5日排行", top_n, ratio_min)
            if not day_top and not five_top:
                raise RuntimeError("北向持股排行过濾后为空")
            payload = {
                "latest_date": latest_date,
                "day_top5": day_top,
                "five_day_top5": five_top,
                "source_note": "东方财富北向持股（RPT_MUTUAL_STOCK_NORTHSTA）· 增持估计口径",
            }
            write_json_cache(cache_file, {"fetched_at": utcnow_iso(), "payload": payload})
            if attempt > 1:
                log(f"北向持股统计第 {attempt} 次嘗试成功")
            return payload
        except Exception as exc:  # noqa: BLE001
            last_error = exc
            log(f"北向持股统计抓取失败（akshare 路径，第 {attempt}/{retries} 次）: {exc}", "WARN")
            if attempt < retries:
                time.sleep(2 ** (attempt - 1))

    # 原始接口备用：最近 10 个日历日逐日探日期
    try:
        for back in range(0, 11):
            trade_date = (dt.date.today() - dt.timedelta(days=back)).isoformat()
            try:
                day_top = _north_rows_from_api(trade_date, "1", top_n, ratio_min)
                try:
                    five_top = _north_rows_from_api(trade_date, "5", top_n, ratio_min)
                except Exception:  # noqa: BLE001
                    five_top = []
                payload = {
                    "latest_date": trade_date,
                    "day_top5": day_top,
                    "five_day_top5": five_top,
                    "source_note": "东方财富北向持股原始接口（备用路径）",
                }
                write_json_cache(cache_file, {"fetched_at": utcnow_iso(), "payload": payload})
                log(f"北向持股统计经原始接口成功（{trade_date}）")
                return payload
            except Exception:  # noqa: BLE001
                continue
    except Exception as exc:  # noqa: BLE001
        last_error = exc

    cached = read_json_cache(cache_file)
    cached_payload = cached.get("payload") if isinstance(cached, dict) else None
    if isinstance(cached_payload, dict):
        log(f"北向持股统计改用快取资料（最后抓取 {cached.get('fetched_at', 'unknown')}）", "WARN")
        return cached_payload
    log(f"北向持股统计实时与快取均不可用，将略过此区: {last_error}", "WARN")
    return {"latest_date": "", "day_top5": [], "five_day_top5": [], "source_note": ""}


# ──────────────────────────────────────────────
# 国家队持仓＋加减仓
# ──────────────────────────────────────────────
def _quarter_candidates(today: dt.date) -> list[str]:
    """最近 10 个季末，按「披露截止日已过」过濾，新→旧。"""
    out = []
    year, month = today.year, today.month
    for _ in range(12):
        if month in (1, 2, 3):
            q_end = dt.date(year - 1, 12, 31)
            deadline = dt.date(year, 4, 30)          # 年报截止次年 4/30
        elif month in (4, 5, 6):
            if month >= 5:
                q_end, deadline = dt.date(year, 3, 31), dt.date(year, 4, 30)
            else:
                q_end, deadline = dt.date(year - 1, 12, 31), dt.date(year, 4, 30)
        elif month in (7, 8):
            q_end, deadline = dt.date(year, 6, 30), dt.date(year, 8, 31)
        elif month == 9:
            q_end, deadline = dt.date(year, 6, 30), dt.date(year, 8, 31)
        elif month in (10, 11):
            q_end, deadline = dt.date(year, 9, 30), dt.date(year, 10, 31)
        else:  # 12
            q_end, deadline = dt.date(year, 9, 30), dt.date(year, 10, 31)
        if deadline <= today and q_end.isoformat() not in out:
            out.append(q_end.isoformat())
        # 退一季
        month -= 3
        if month <= 0:
            month += 12
            year -= 1
    return out[:10]


def _f10_free_holders(code: str, end_date: str) -> list[dict]:
    """东方财富 F10 十大流通股东（PageSDLTGD）。"""
    market = "SH" if code.startswith(("5", "6", "9")) else "SZ"
    params = {"code": f"{market}{code}", "date": end_date}
    payload = em_get(EMWEB_F10, params, referer="https://emweb.securities.eastmoney.com/")
    rows = payload.get("sdltgd") or []
    if not rows:
        raise RuntimeError(f"{code} {end_date} 无十大流通股东数据")
    return rows


def _change_num(value) -> float:
    """HOLD_NUM_CHANGE："不变"→0；数字→float。"""
    if value is None:
        return 0.0
    text = str(value).strip()
    if text in ("不变", "--", ""):
        return 0.0
    try:
        return float(text)
    except ValueError:
        return 0.0


def build_national_team(cfg: dict, retries: int = 2) -> dict:
    nt_cfg = cfg.get("national_team") or {}
    patterns = nt_cfg.get("holder_patterns") or ["中央汇金", "中国证券金融"]
    watchlist = nt_cfg.get("watchlist") or []
    cache_file = cache_path("national_team.json")
    today = dt.date.today()

    # 1) 探最新报告期（用 601398 做 canary）
    as_of = ""
    canary = next((w["code"] for w in watchlist if w["code"] == "601398"),
                  watchlist[0]["code"] if watchlist else "601398")
    for end_date in _quarter_candidates(today):
        try:
            rows = _f10_free_holders(canary, end_date)
            if rows:
                as_of = end_date
                break
        except Exception:  # noqa: BLE001
            continue
    if not as_of:
        cached = read_json_cache(cache_file)
        if cached:
            log("国家队接口失败，改用快取", "WARN")
            return cached.get("payload") or {}
        return {"as_of": "", "note": "十大流通股东接口暂不可用", "stocks": [], "etf_scale": None}

    # 2) 逐股扫描 watchlist
    stocks = []
    pattern_re = re.compile("|".join(re.escape(p) for p in patterns))
    for item in watchlist:
        code, name = item["code"], item["name"]
        try:
            rows = _f10_free_holders(code, as_of)
        except Exception as exc:  # noqa: BLE001
            log(f"国家队扫描 {code} {name} 失败：{exc}", "WARN")
            continue
        hits = [r for r in rows if pattern_re.search(str(r.get("HOLDER_NAME", "")))]
        if not hits:
            continue
        total_shares = 0.0
        total_ratio = 0.0
        total_change = 0.0
        holders = []
        for r in hits:
            hold_num = float(r.get("HOLD_NUM") or 0)
            ratio = float(r.get("FREE_HOLDNUM_RATIO") or 0)
            change = _change_num(r.get("HOLD_NUM_CHANGE"))
            holder_name = str(r.get("HOLDER_NAME", ""))
            # 归类
            if "汇金" in holder_name:
                category = "汇金"
            elif "证券金融" in holder_name or "证金" in holder_name:
                category = "证金"
            elif "社会保障基金" in holder_name:
                category = "社保"
            elif "养老" in holder_name:
                category = "养老"
            else:
                category = "其他"
            total_shares += hold_num
            total_ratio += ratio
            total_change += change
            holders.append({"holder": holder_name, "category": category,
                            "ratio": round(ratio, 3), "change": change})
        if total_change > 0:
            change_text = f"加仓 {total_change / 1e8:+.2f}亿股"
        elif total_change < 0:
            change_text = f"减仓 {total_change / 1e8:+.2f}亿股"
        else:
            change_text = "不变"
        stocks.append({
            "code": code, "name": name,
            "hold_yi": round(total_shares / 1e8, 2),
            "ratio_pct": round(total_ratio, 3),
            "change_text": change_text,
            "change_shares": total_change,
            "holders": holders,
        })
        time.sleep(0.2)

    stocks.sort(key=lambda x: -x["ratio_pct"])
    adds = sum(1 for s in stocks if s["change_shares"] > 0)
    cuts = sum(1 for s in stocks if s["change_shares"] < 0)
    note = (f"季报口径（报告期 {as_of}）· 扫描 {len(watchlist)} 只关键蓝筹 · "
            f"汇金/证金/社保/养老在场 {len(stocks)} 只 · 较上期加仓 {adds} 只 / 减仓 {cuts} 只")

    # 3) 宽基 ETF 份额/规模观察（汇金增持池；接口失败跳过）
    etf_scale = _broad_etf_scale(nt_cfg.get("broad_etf_watch") or [], as_of)

    payload = {"as_of": as_of, "note": note, "stocks": stocks, "etf_scale": etf_scale}
    write_json_cache(cache_file, {"fetched_at": utcnow_iso(), "payload": payload})
    return payload


def _broad_etf_scale(codes: list[str], as_of: str):
    """汇金增持宽基 ETF 的场内份额/规模（交易所官方口径）。
    沪市 fund_etf_scale_sse(date) / 深市 fund_etf_scale_szse()；全部失败回 None。
    注意：份额变化＝全市场申購赎回口径，非仅国家队。
    """
    try:
        import akshare as ak
    except ImportError:
        return None
    rows = []
    today = dt.date.today().strftime("%Y%m%d")
    try:
        df_sse = ak.fund_etf_scale_sse(date=today)
        for _, r in df_sse.iterrows():
            code = str(r.get("基金代码", r.get("代码", ""))).strip()
            if code in codes:
                rows.append({"code": code,
                             "name": str(r.get("基金简称", r.get("简称", ""))).strip(),
                             "scale": str(r.get("规模(亿元)", r.get("最新规模", ""))),
                             "market": "沪"})
    except Exception as exc:  # noqa: BLE001
        log(f"沪市 ETF 规模接口失败（跳过沪市）：{exc}", "WARN")
    try:
        df_szse = ak.fund_etf_scale_szse()
        for _, r in df_szse.iterrows():
            code = str(r.get("基金代码", r.get("代码", ""))).strip()
            if code in codes:
                rows.append({"code": code,
                             "name": str(r.get("基金简称", r.get("简称", ""))).strip(),
                             "scale": str(r.get("规模(亿元)", r.get("最新规模", ""))),
                             "market": "深"})
    except Exception as exc:  # noqa: BLE001
        log(f"深市 ETF 规模接口失败（跳过深市）：{exc}", "WARN")
    if not rows:
        return None
    return {"note": "交易所口径 · 份额/规模变化＝全市场资金，非仅国家队", "rows": rows}


# ──────────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    ap.add_argument("--no-national", action="store_true", help="跳过国家队扫描（除错用）")
    ap.add_argument("--no-north-leaders", action="store_true", help="跳过北向持股前五（除错用）")
    args = ap.parse_args()

    cfg = load_config()
    bench_code = cfg["benchmark"]["code"]
    bench_name = cfg["benchmark"].get("name", "沪深300ETF")
    etf_names = verify_etfs(cfg)
    core_defs, theme_defs = filter_sectors(cfg, etf_names)
    all_codes = sorted({bench_code} | {x["etf"] for x in core_defs + theme_defs})

    log(f"抓取 {len(all_codes)} 个标的日K（东方财富→yfinance→Yahoo）")
    results = kline_fetch_all(all_codes, use_cache=True)
    history_map = {}
    for code in all_codes:
        rows, src = results.get(code, ([], "none"))
        if len(rows) >= 26:
            history_map[code] = rows
        else:
            log(f"{code} K线不足（{len(rows)} 根），该板块缺席", "WARN")

    if bench_code not in history_map:
        raise SystemExit(f"基准 {bench_code} K线抓取失败，无法计算相对强弱（请检查网絡/源）")
    bench_rows = history_map[bench_code]
    bench_closes = closes_of(history_map, bench_code)
    report_date = bench_rows[-1]["date"]
    bench_day = pct(bench_closes[-1], bench_closes[-2]) if len(bench_closes) >= 2 else None
    bench_5 = pct(bench_closes[-1], bench_closes[-6]) if len(bench_closes) >= 6 else None
    bench_20 = pct(bench_closes[-1], bench_closes[-21]) if len(bench_closes) >= 21 else None

    core_rows = sort_by_daily([
        build_relative_row("板块", item, etf_names, history_map, bench_day, bench_5, bench_20)
        for item in core_defs
    ])
    theme_rows = sort_by_daily([
        build_relative_row("主题板块", item, etf_names, history_map, bench_day, bench_5, bench_20)
        for item in theme_defs
    ])

    streaks = []
    for item in core_defs + theme_defs:
        rows = history_map.get(item["etf"], [])
        streaks.append({
            "板块": item["name"],
            "连续上涨天数": streak_vs_benchmark_aligned(rows, bench_rows) if rows else 0,
        })
    streaks.sort(key=lambda x: x["连续上涨天数"], reverse=True)

    breadth_note = core_breadth_summary(core_rows)

    # ── 北向资金（成交额口径）──
    nb_rows = fetch_northbound_rows()
    nb_flow = summarize_northbound(nb_rows)
    nb_note = ("2024-08-19 起沪深港通每日净买额停止披露，本区改用成交额口径"
               "（方向＝较前期放量/缩量）")
    nb_sanity = northbound_sanity_note(nb_rows)

    # ── 北向持股增减前五 ──
    if args.no_north_leaders:
        north_leaders = {"latest_date": "", "day_top5": [], "five_day_top5": [],
                         "source_note": "本次跳过（--no-north-leaders）"}
    else:
        north_leaders = build_north_stock_leaders(cfg)

    # ── 国家队 ──
    if args.no_national:
        national = {"as_of": "", "note": "本次跳过（--no-national）", "stocks": [],
                    "etf_scale": None}
    else:
        national = build_national_team(cfg)

    # ── headline / interpretation ──
    top_core = core_rows[0] if core_rows else None
    top_theme = theme_rows[0] if theme_rows else None
    headline_parts = []
    if top_core and top_theme:
        headline_parts.append(f"{top_core['板块']}与{top_theme['主题板块']}暂时领先")
    headline_parts.append(breadth_note)
    nb_today = next((r for r in nb_flow["rows"] if r["区间"] == "当日成交额"), None)
    if nb_today and nb_today["金额"] != "N/A":
        headline_parts.append(f"北向当日成交额 {nb_today['金额']}（{nb_today['方向']}）")
    headline = "，".join(headline_parts) + f"。短线先看能否持续跑赢{bench_name}。"

    interp_parts = []
    if core_rows:
        interp_parts.append(f"核心板块以{summarize([x['板块'] for x in core_rows])}较强")
    if theme_rows:
        interp_parts.append(f"主题方面由{summarize([x['主题板块'] for x in theme_rows])}领先")
    if nb_today and nb_today["金额"] != "N/A":
        nb20 = next((r for r in nb_flow["rows"] if r["区间"] == "20日成交额"), None)
        interp_parts.append(
            f"北向当日成交额 {nb_today['金额']}（{nb_today['方向']}）"
            + (f"、20日 {nb20['金额']}（{nb20['方向']}）" if nb20 and nb20["金额"] != "N/A" else "")
            + "；个股层面可同步观察北向持股增减居前股票")
    if national.get("stocks"):
        adds = sum(1 for s in national["stocks"] if s["change_shares"] > 0)
        cuts = sum(1 for s in national["stocks"] if s["change_shares"] < 0)
        interp_parts.append(
            f"国家队（汇金/证金/社保，{national.get('as_of', '?')} 季报）扫描蓝筹中 "
            f"加仓 {adds} 只 / 减仓 {cuts} 只")
    interp_parts.append(f"操作上优先留意短中期同时改善、且当日仍跑赢{bench_name}的板块")
    interpretation = "；".join(interp_parts) + "。"

    payload = {
        "report_date": report_date,
        "data_source": ("东方财富行情（板块ETF日K，前复权）＋东方财富北向成交额/持股"
                        + ("＋东方财富F10十大流通股东（国家队）" if national.get("stocks") else "")),
        "benchmark": bench_code,
        "benchmark_name": bench_name,
        "sector_defs": {"core": core_defs, "theme": theme_defs,
                        "benchmark": cfg["benchmark"]},
        "headline": headline,
        "northbound_flow": nb_flow["rows"],
        # 原始每日成交额（亿），供 HTML 报告画图；文字简报不使用
        "northbound_flow_rows": [{"日期": r["日期"], "成交额": r["成交额"]} for r in nb_rows[-25:]],
        "northbound_note": nb_note,
        "north_stock_leaders": north_leaders,
        "national_team": national,
        "core_sectors": core_rows,
        "theme_sectors": theme_rows,
        "streaks": streaks,
        "interpretation": interpretation,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"WROTE {out}")
    log(f"REPORT_DATE={report_date}")
    if nb_sanity:
        log(f"北向数据提示：{nb_sanity}", "WARN")


if __name__ == "__main__":
    main()