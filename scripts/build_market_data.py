#!/usr/bin/env python3
import argparse
import datetime as dt
import json
import re
import statistics
import time
from pathlib import Path

import akshare as ak
import requests
import yfinance as yf
from bs4 import BeautifulSoup

BENCHMARK = "2800.HK"

CORE_SECTORS = [
    {"name": "科技", "display": "0700等", "symbols": ["0700.HK", "9988.HK", "3690.HK", "9618.HK"]},
    {"name": "保險", "display": "2318等", "symbols": ["2318.HK", "1299.HK", "2628.HK", "0966.HK"]},
    {"name": "券商", "display": "6030等", "symbols": ["6030.HK", "6886.HK", "6066.HK", "2611.HK"]},
    {"name": "內銀", "display": "0939等", "symbols": ["0939.HK", "1398.HK", "3988.HK", "1288.HK"]},
    {"name": "地產", "display": "0016等", "symbols": ["0016.HK", "1113.HK", "0688.HK", "0012.HK"]},
    {"name": "公用", "display": "0002等", "symbols": ["0002.HK", "0006.HK", "0836.HK", "2638.HK"]},
    {"name": "電訊", "display": "0941等", "symbols": ["0941.HK", "0728.HK", "0762.HK", "0682.HK"]},
    {"name": "能源", "display": "0883等", "symbols": ["0883.HK", "0857.HK", "0386.HK", "1898.HK"]},
    {"name": "醫藥", "display": "1093等", "symbols": ["1093.HK", "1177.HK", "2269.HK", "2359.HK"]},
    {"name": "消費", "display": "2319等", "symbols": ["2319.HK", "2313.HK", "0322.HK", "0151.HK"]},
    {"name": "汽車", "display": "1211等", "symbols": ["1211.HK", "0175.HK", "9868.HK", "2333.HK"]},
]

THEME_SECTORS = [
    {"name": "平台互聯網", "display": "9988等", "symbols": ["9988.HK", "3690.HK", "0700.HK", "9618.HK"]},
    {"name": "AI概念", "display": "9888等", "symbols": ["9888.HK", "0700.HK", "1810.HK", "9999.HK"]},
    {"name": "晶片", "display": "0981等", "symbols": ["0981.HK", "1347.HK", "1385.HK", "0522.HK"]},
    {"name": "光學", "display": "2382等", "symbols": ["2382.HK", "2018.HK", "1478.HK", "0285.HK"]},
    {"name": "CXO", "display": "2359等", "symbols": ["2359.HK", "2269.HK", "3759.HK", "3347.HK"]},
    {"name": "光伏", "display": "0968等", "symbols": ["0968.HK", "3800.HK", "1108.HK", "3868.HK"]},
    {"name": "黃金", "display": "2899等", "symbols": ["2899.HK", "1818.HK", "1787.HK", "3933.HK"]},
    {"name": "航運", "display": "1919等", "symbols": ["1919.HK", "0316.HK", "1308.HK", "1138.HK"]},
    {"name": "物管", "display": "1209等", "symbols": ["1209.HK", "6098.HK", "6626.HK", "1995.HK"]},
    {"name": "中概電商", "display": "9618等", "symbols": ["9618.HK", "9988.HK", "1024.HK", "9878.HK"]},
    {"name": "博彩", "display": "1928等", "symbols": ["1928.HK", "1128.HK", "0027.HK", "0880.HK"]},
    {"name": "機器人", "display": "1810等", "symbols": ["1810.HK", "2015.HK", "1211.HK", "0700.HK"]},
    {"name": "創新藥", "display": "2269等", "symbols": ["2269.HK", "1801.HK", "9688.HK", "9995.HK"]},
    {"name": "內房", "display": "0688等", "symbols": ["0688.HK", "1109.HK", "0960.HK", "2007.HK"]},
]

SYMBOLS = sorted(
    {BENCHMARK}
    | {s for x in CORE_SECTORS for s in x["symbols"]}
    | {s for x in THEME_SECTORS for s in x["symbols"]}
)

UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
HKEX_SOUTHBOUND_URL = "https://www.hkexnews.hk/sdw/search/mutualmarket.aspx?t=hk"
EASTMONEY_WEB_API = "https://datacenter-web.eastmoney.com/web/api/data/v1/get"


def _rows_to_history(rows):
    """hk_kline 嘅 dict rows → history 格式 [(date, close), ...]，依日期升序。"""
    hist = []
    for r in rows:
        c = r.get("close")
        if c is None:
            continue
        try:
            hist.append((r["date"], float(c)))
        except (TypeError, ValueError):
            continue
    hist.sort(key=lambda x: x[0])
    return hist


def _fallback_fetch(symbols):
    """降級鏈補抓：hk_kline.fetch_all（yfinance → Yahoo v8 → 騰訊 → 東方財富）。

    2026-12-14 bugfix：yfinance 批量下載俾 rate-limit 时成批回空，原本直接擲
    RuntimeError 令成個 run 報紅；呢條鏈同 rotation-html/build_report.py 共用，
    任何單源掛咗都自動降級，全部失敗先回空（唔擲例外）。
    """
    import hk_kline
    out = {}
    try:
        results = hk_kline.fetch_all(symbols, use_cache=True)
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: 降級鏈抓取例外：{e}")
        return out
    for sym, (rows, _src) in results.items():
        hist = _rows_to_history(rows)
        if len(hist) >= 25:
            out[sym] = hist
    return out


def fetch_histories(symbols: list[str], period: str = "6mo", interval: str = "1d"):
    """日K history_map。主源 yfinance 批量下載；批量失敗／缺檔嘅標的行降級鏈補抓。

    只有基準股 BENCHMARK 所有來源都攞唔到先擲 RuntimeError（冇咗佢相對強弱無從計起）；
    其他標的降級後仍然缺住嘅，由 main() 喺板塊名單層面剔除（只降級、不報紅）。
    """
    history_map = {}
    try:
        frames = yf.download(
            symbols,
            period=period,
            interval=interval,
            progress=False,
            auto_adjust=False,
            threads=False,
            group_by="ticker",
        )
        if not getattr(frames, "empty", True):
            for symbol in symbols:
                if symbol not in frames.columns.get_level_values(0):
                    continue
                if (symbol, "Adj Close") in frames.columns:
                    series = frames[(symbol, "Adj Close")]
                else:
                    series = frames[(symbol, "Close")]
                series = series.dropna()
                history = [(idx.date().isoformat(), float(value)) for idx, value in series.items()]
                if len(history) < 25:
                    continue
                history_map[symbol] = history
    except Exception as e:  # noqa: BLE001
        print(f"WARNING: yfinance 批量下載失敗，行降級鏈補抓：{e}")

    missing = [s for s in symbols if s not in history_map]
    if missing:
        print(f"WARNING: yfinance 主源缺 {len(missing)}/{len(symbols)} 個標的，改用降級鏈補抓")
        history_map.update(_fallback_fetch(missing))

    still_missing = [s for s in symbols if s not in history_map]
    if still_missing:
        print(f"WARNING: 降級鏈後仍缺 {len(still_missing)} 個標的: {still_missing}")
    if BENCHMARK not in history_map:
        raise RuntimeError(f"基準股 {BENCHMARK} 所有來源均無數據，無法計算相對強弱")
    return history_map


def pct(new: float, old: float) -> float:
    return new / old - 1.0


def fmt_pct(value: float) -> str:
    return f"{value * 100:+.1f}%"


def short_status(day_rel: float, rel5: float) -> str:
    if day_rel >= 0.01 and rel5 >= 0.02:
        return "轉強"
    if day_rel >= 0.003 and rel5 >= 0:
        return "輪入"
    if day_rel < 0 and rel5 >= 0.02:
        return "鈍化"
    if rel5 <= -0.02 and day_rel < -0.003:
        return "轉弱"
    return "整理"


def mid_status(rel20: float) -> str:
    if rel20 >= 0.05:
        return "強勢"
    if rel20 >= 0.015:
        return "改善"
    if rel20 > -0.015:
        return "中性"
    if rel20 > -0.05:
        return "偏弱"
    return "弱勢"


def action_status(short: str, mid: str) -> str:
    if mid == "強勢":
        if short == "鈍化":
            return "等回調"
        if short == "整理":
            return "不追高"
        return "可留意"
    if mid == "改善":
        return "可留意" if short in {"轉強", "輪入"} else "觀察"
    if mid == "中性":
        return "暫觀察" if short == "轉弱" else "觀察"
    return "暫回避" if short == "轉弱" else "遠觀"


def sort_by_daily(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda x: float(str(x["當日"]).replace("%", "")), reverse=True)


def streak_vs_benchmark(group_closes: list[list[float]], bench_hist) -> int:
    bench = [c for _, c in bench_hist]
    n = min([len(bench)] + [len(closes) for closes in group_closes])
    streak = 0
    for i in range(1, n):
        sym_ret = statistics.mean(pct(closes[-i], closes[-i - 1]) for closes in group_closes)
        bench_ret = pct(bench[-i], bench[-i - 1])
        if sym_ret > bench_ret:
            streak += 1
        else:
            break
    return streak


def summarize(names: list[str]) -> str:
    return "、".join(names[:2]) if names else ""


def parse_pct_str(value: str) -> float:
    return float(str(value).replace('%', ''))


def core_breadth_summary(core_rows: list[dict]) -> str:
    ups = sum(parse_pct_str(row["當日"]) > 0 for row in core_rows)
    downs = sum(parse_pct_str(row["當日"]) < 0 for row in core_rows)
    total = len(core_rows)
    if ups >= 8:
        verdict = "核心板塊擴散"
    elif downs >= 6:
        verdict = "核心板塊收斂"
    else:
        verdict = "核心板塊分化"
    return f"{verdict}（{ups}升/{downs}跌/{total}個）"


def closes_for(history_map: dict, symbol: str):
    return [c for _, c in history_map[symbol]]


def average_return(history_map: dict, symbols: list[str], lookback: int) -> float:
    vals = []
    for symbol in symbols:
        closes = closes_for(history_map, symbol)
        vals.append(pct(closes[-1], closes[-(lookback + 1)]))
    return statistics.mean(vals)


def build_relative_row(label_key: str, item: dict, history_map: dict, bench_day: float, bench_5: float, bench_20: float):
    day_avg = average_return(history_map, item["symbols"], 1)
    rel5_avg = average_return(history_map, item["symbols"], 5)
    rel20_avg = average_return(history_map, item["symbols"], 20)
    day = day_avg - bench_day
    rel5 = rel5_avg - bench_5
    rel20 = rel20_avg - bench_20
    short = short_status(day, rel5)
    mid = mid_status(rel20)
    return {
        label_key: item["name"],
        "代碼": item["display"],
        "當日": fmt_pct(day),
        "短期": short,
        "中期": mid,
        "動作": action_status(short, mid),
        # 以下底線欄位不印在文字簡報，供 HTML 報告（rotation-html）與除錯使用
        "_day_rel": round(day, 6),
        "_rel5": round(rel5, 6),
        "_rel20": round(rel20, 6),
        "_raw_day": round(day_avg, 6),
    }


def read_json_cache(path: Path):
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        print(f"WARNING: 讀取快取失敗 {path}: {exc}")
        return None



def write_json_cache(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")



def normalize_southbound_rows(df, limit: int = 25) -> list[dict]:
    cleaned = []
    for row in df.tail(limit).to_dict("records"):
        cleaned.append(
            {
                "日期": str(row.get("日期", "")).split(" ")[0],
                "淨買額": float(row.get("当日成交净买额") or 0.0),
            }
        )
    cleaned.sort(key=lambda x: x["日期"])
    return cleaned



def fetch_southbound_flow_rows(limit: int = 25, retries: int = 3, cache_path: str = "data/cache_southbound_flow.json") -> list[dict]:
    cache_file = Path(cache_path)
    last_error = None
    for attempt in range(1, retries + 1):
        try:
            df = ak.stock_hsgt_hist_em(symbol="南向资金")
            if df is None or df.empty:
                raise RuntimeError("akshare 未返回南向資金歷史數據")
            cleaned = normalize_southbound_rows(df, limit=limit)
            if not cleaned:
                raise RuntimeError("南向資金歷史數據清洗後為空")
            write_json_cache(
                cache_file,
                {
                    "fetched_at": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
                    "rows": cleaned,
                },
            )
            if attempt > 1:
                print(f"WARNING: 南向資金第 {attempt} 次嘗試成功")
            return cleaned
        except Exception as exc:
            last_error = exc
            print(f"WARNING: 南向資金抓取失敗（第 {attempt}/{retries} 次）: {exc}")
            if attempt < retries:
                time.sleep(2 ** (attempt - 1))

    cached = read_json_cache(cache_file)
    cached_rows = cached.get("rows", []) if isinstance(cached, dict) else []
    if cached_rows:
        print(
            "WARNING: 南向資金改用快取資料"
            f"（{cache_file}，共 {len(cached_rows)} 筆，最後抓取 {cached.get('fetched_at', 'unknown')}）"
        )
        return cached_rows[-limit:]

    print(f"WARNING: 南向資金實時與快取均不可用，將略過此欄位: {last_error}")
    return []



def summarize_southbound_flow(rows: list[dict]) -> dict:
    if not rows:
        return {
            "report_date": "",
            "rows": [
                {"區間": "當日", "金額": "N/A", "方向": "獲取失敗"},
                {"區間": "3日累計", "金額": "N/A", "方向": "獲取失敗"},
                {"區間": "20日累計", "金額": "N/A", "方向": "獲取失敗"},
                {"區間": "連續淨流入", "金額": "N/A", "方向": "未知"},
            ],
        }

    def make_row(label: str, values: list[float]) -> dict:
        if not values:
            return {"區間": label, "金額": "N/A", "方向": "數據不足"}
        total = sum(values)
        direction = "淨流入" if total > 0 else ("淨流出" if total < 0 else "持平")
        return {"區間": label, "金額": f"{total:+.1f}億", "方向": direction}

    latest_date = rows[-1]["日期"]
    latest = [row["淨買額"] for row in rows]
    inflow_streak = 0
    for value in reversed(latest):
        if value > 0:
            inflow_streak += 1
        else:
            break
    return {
        "report_date": latest_date,
        "rows": [
            make_row("當日", latest[-1:]),
            make_row("3日累計", latest[-3:]),
            make_row("20日累計", latest[-20:]),
            {"區間": "連續淨流入", "金額": f"{inflow_streak}日" if latest else "N/A", "方向": "連續" if inflow_streak > 0 else "中斷"},
        ],
    }


def format_hk_amount(value: float, signed: bool = True) -> str:
    sign = "+" if signed and value > 0 else ("-" if signed and value < 0 else "")
    amount = abs(value)
    if amount >= 1e8:
        return f"{sign}{amount / 1e8:.1f}億"
    if amount >= 1e7:
        return f"{sign}{amount / 1e7:.1f}千萬"
    if amount >= 1e6:
        return f"{sign}{amount / 1e6:.1f}百萬"
    if amount >= 1e4:
        return f"{sign}{amount / 1e4:.1f}萬"
    return f"{sign}{amount:.0f}"


def normalize_stock_code(value: object) -> str:
    text = str(value).strip()
    digits = re.sub(r"\D", "", text)
    if digits:
        return digits.zfill(5)
    return text


def format_pct_points(value: float) -> str:
    return f"{value * 100:+.2f}%"


def format_percent(value: float) -> str:
    return f"{value:.2f}%"


def marketcap_change_ratio(change_value: float, current_value: float) -> str:
    previous_value = current_value - change_value
    if previous_value <= 0:
        return "-"
    return format_percent(change_value / previous_value * 100.0)


def parse_percent_text(value: object) -> float:
    text = str(value).strip().replace('%', '')
    if not text or text == '-':
        return float('-inf')
    try:
        return float(text)
    except ValueError:
        return float('-inf')


def hold_ratio_passes_minimum(value: object, minimum: float = 10.0) -> bool:
    return parse_percent_text(value) >= minimum


def _eastmoney_get(params: dict) -> dict:
    resp = requests.get(
        EASTMONEY_WEB_API,
        params=params,
        headers={
            "User-Agent": UA,
            "Referer": "https://data.eastmoney.com/hsgtV2/hsgtDetail/ggzj.html",
        },
        timeout=60,
    )
    resp.raise_for_status()
    payload = resp.json()
    if not payload.get("success"):
        raise RuntimeError(payload.get("message") or "Eastmoney API failed")
    return payload


def fetch_hkex_southbound_snapshot(limit: int = 5) -> dict:
    resp = requests.get(HKEX_SOUTHBOUND_URL, headers={"User-Agent": UA}, timeout=90)
    resp.raise_for_status()
    report_date_match = re.search(r'name="txtShareholdingDate"[^>]*value="([^"]+)"', resp.text)
    report_date = report_date_match.group(1) if report_date_match else ""

    soup = BeautifulSoup(resp.text, "html.parser")
    table = soup.find("table", id="mutualmarket-result")
    if table is None:
        raise RuntimeError("HKEX 南向頁面缺少 mutualmarket-result 表格")

    body = table.find("tbody") or table
    rows = []
    for tr in body.find_all("tr"):
        cells = tr.find_all("td")
        if len(cells) < 4:
            continue

        values = []
        for td in cells[:4]:
            mobile_body = td.find(class_="mobile-list-body")
            text = mobile_body.get_text(" ", strip=True) if mobile_body else td.get_text(" ", strip=True)
            values.append(text)

        code, name, shares, pct = values
        if not code or not name:
            continue
        rows.append(
            {
                "代碼": normalize_stock_code(code),
                "股份": str(name).strip(),
                "HKEX持股": str(shares).strip(),
                "持股佔比": str(pct).strip(),
            }
        )
        if len(rows) >= limit:
            break

    if not rows:
        raise RuntimeError("HKEX 南向頁面可打開，但未解析到任何持股行")
    return {"report_date": report_date, "sample_rows": rows}


def empty_southbound_stock_leaders(report_date: str = "") -> dict:
    return {
        "latest_date": report_date,
        "day_top5": [],
        "five_day_top5": [],
        "source_note": "",
    }


def _latest_eastmoney_southbound_date() -> str:
    payload = _eastmoney_get(
        {
            "reportName": "RPT_MUTUAL_TRADEDATE",
            "columns": "ALL",
            "pageNumber": "1",
            "pageSize": "5",
            "sortColumns": "HOLD_DATE",
            "sortTypes": "-1",
            "source": "WEB",
            "client": "WEB",
            "filter": '(MUTUAL_TYPE="S")',
        }
    )
    rows = (payload.get("result") or {}).get("data") or []
    if not rows:
        raise RuntimeError("Eastmoney 無法返回南向交易日期")
    return str(rows[0].get("HOLD_DATE", "")).split(" ")[0]


def _eastmoney_southbound_rows(trade_date: str, sort_field: str, ratio_field_name: str, limit: int = 5, fetch_size: int = 200) -> list[dict]:
    payload = _eastmoney_get(
        {
            "reportName": "RPT_MUTUAL_STOCK_HOLDRANKS",
            "columns": "ALL",
            "source": "WEB",
            "client": "WEB",
            "filter": f'(INTERVAL_TYPE="1")(RN=1)(TRADE_DATE=\'{trade_date}\')',
            "pageNumber": "1",
            "pageSize": str(fetch_size),
            "sortColumns": sort_field,
            "sortTypes": "-1",
        }
    )
    rows = (payload.get("result") or {}).get("data") or []
    out = []
    for record in rows:
        hold_ratio = record.get("HOLD_SHARES_RATIO")
        current_market_cap = float(record.get("HOLD_MARKET_CAP") or 0.0)
        day_change = float(record.get("HOLD_MARKETCAP_CHG1") or 0.0)
        five_day_change = float(record.get("HOLD_MARKETCAP_CHG5") or 0.0)
        ratio_text = marketcap_change_ratio(day_change, current_market_cap) if ratio_field_name == "1日增持比%" else marketcap_change_ratio(five_day_change, current_market_cap)
        sort_change_value = day_change if ratio_field_name == "1日增持比%" else five_day_change
        if sort_change_value <= 0:
            continue
        hold_ratio_text = f"{float(hold_ratio):.2f}%" if hold_ratio is not None else "-"
        if not hold_ratio_passes_minimum(hold_ratio_text, 10.0):
            continue
        out.append(
            {
                "代碼": normalize_stock_code(record.get("SECURITY_CODE", "")),
                "股份": str(record.get("SECURITY_NAME", "")),
                "1日變化": format_hk_amount(day_change),
                "5日變化": format_hk_amount(five_day_change),
                "持股佔比%": hold_ratio_text,
                "1日增持比%": marketcap_change_ratio(day_change, current_market_cap),
                "5日增持比%": marketcap_change_ratio(five_day_change, current_market_cap),
                "持股市值": format_hk_amount(current_market_cap, signed=False),
                "_sort_ratio": parse_percent_text(ratio_text),
            }
        )
    out.sort(key=lambda item: item.get("_sort_ratio", float('-inf')), reverse=True)
    out = out[:limit]
    for item in out:
        item.pop("_sort_ratio", None)
    if not out:
        raise RuntimeError(f"Eastmoney 南向排行返回空資料: {sort_field}")
    return out


def build_southbound_stock_leaders(report_date: str, retries: int = 3, cache_path: str = "data/cache_southbound_stock_leaders.json") -> dict:
    cache_file = Path(cache_path)
    last_error = None

    for attempt in range(1, retries + 1):
        try:
            hkex_snapshot = fetch_hkex_southbound_snapshot(limit=5)
            trade_date = _latest_eastmoney_southbound_date()
            day_top5 = _eastmoney_southbound_rows(trade_date, "HOLD_MARKETCAP_CHG1", "1日增持比%")
            five_day_top5 = _eastmoney_southbound_rows(trade_date, "HOLD_MARKETCAP_CHG5", "5日增持比%")

            payload = {
                "latest_date": hkex_snapshot.get("report_date") or trade_date,
                "day_top5": day_top5,
                "five_day_top5": five_day_top5,
                "source_note": "HKEX 主源快照 + Eastmoney fallback 排行欄位",
            }
            write_json_cache(
                cache_file,
                {
                    "fetched_at": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z",
                    "payload": payload,
                },
            )
            if attempt > 1:
                print(f"WARNING: 南向持股統計（HKEX + 東財 fallback）第 {attempt} 次嘗試成功")
            return payload
        except Exception as exc:
            last_error = exc
            print(f"WARNING: 南向持股統計抓取失敗（HKEX 主源 / 東財 fallback，第 {attempt}/{retries} 次）: {exc}")
            if attempt < retries:
                time.sleep(2 ** (attempt - 1))

    cached = read_json_cache(cache_file)
    cached_payload = cached.get("payload") if isinstance(cached, dict) else None
    if isinstance(cached_payload, dict):
        print(
            "WARNING: 南向持股統計改用快取資料（原策略：HKEX 主源 + 東財 fallback）"
            f"（{cache_file}，最後抓取 {cached.get('fetched_at', 'unknown')}）"
        )
        return cached_payload

    print(f"WARNING: 南向持股統計實時與快取均不可用，將略過此欄位: {last_error}")
    return empty_southbound_stock_leaders(report_date)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    history_map = fetch_histories(SYMBOLS)

    # 降級處理：所有來源都攞唔到嘅標由板塊名單剔除（板塊剔到空就成組跳過），
    # 避免 downstream closes_for 擲 KeyError 令成個 run 報紅。
    def _drop_missing(sectors):
        out = []
        for item in sectors:
            syms = [s for s in item["symbols"] if s in history_map]
            if syms:
                out.append({**item, "symbols": syms})
        return out

    core_sectors = _drop_missing(CORE_SECTORS)
    theme_sectors = _drop_missing(THEME_SECTORS)

    south_rows = fetch_southbound_flow_rows()
    southbound_flow = summarize_southbound_flow(south_rows)
    southbound_stock_leaders = build_southbound_stock_leaders(southbound_flow["report_date"])

    bench_hist = history_map[BENCHMARK]
    bench_closes = closes_for(history_map, BENCHMARK)
    # 2026-12-14 修正：report_date 必須係「價格基準日」，唔可以跟北水日期走。
    # 北水（南向持股）通常 T+1 才出，若照抄佢嘅日期，價格其實已經係今日／盤中，
    # 標籤會少一日（原本 2026-12-14 跑，板塊數字係 12-14，但 report_date 寫 12-11）。
    price_date = bench_hist[-1][0]
    report_date = price_date or southbound_flow["report_date"]
    southbound_date = southbound_flow["report_date"] or price_date
    bench_day = pct(bench_closes[-1], bench_closes[-2])
    bench_5 = pct(bench_closes[-1], bench_closes[-6])
    bench_20 = pct(bench_closes[-1], bench_closes[-21])

    core_rows = sort_by_daily([
        build_relative_row("板塊", item, history_map, bench_day, bench_5, bench_20)
        for item in core_sectors
    ])
    theme_rows = sort_by_daily([
        build_relative_row("主題板塊", item, history_map, bench_day, bench_5, bench_20)
        for item in theme_sectors
    ])
    streaks = []
    for item in core_sectors + theme_sectors:
        streaks.append({
            "板塊": item["name"],
            "連續上漲天數": streak_vs_benchmark([closes_for(history_map, symbol) for symbol in item["symbols"]], bench_hist),
        })
    streaks.sort(key=lambda x: x["連續上漲天數"], reverse=True)

    breadth_note = core_breadth_summary(core_rows)
    south_day = southbound_flow["rows"][0]
    south_3d = southbound_flow["rows"][1]
    south_20d = southbound_flow["rows"][2]

    headline = (
        f"{core_rows[0]['板塊']}與{theme_rows[0]['主題板塊']}暫時領先，"
        f"{breadth_note}，短線先看能否持續跑贏{BENCHMARK}。"
    )
    interpretation = (
        f"核心板塊以{summarize([x['板塊'] for x in core_rows])}較強；"
        f"主題方面由{summarize([x['主題板塊'] for x in theme_rows])}領先。"
        f"北水方面當日{south_day['方向']} {south_day['金額']}、3日{south_3d['方向']} {south_3d['金額']}、20日{south_20d['方向']} {south_20d['金額']}；"
        f"個股層面可同步觀察南向持股市值變化居前股票；操作上優先留意短中期同時改善、且當日仍跑贏{BENCHMARK}的組別。"
    )

    payload = {
        "report_date": report_date,
        # 北水（南向持股）基準日：通常比價格慢一日，HTML／簡報分開標示，免得兩者混用
        "southbound_date": southbound_date,
        "data_source": "Yahoo Finance Chart API + akshare（東方財富南向資金）+ HKEX 南向持股主源 / 東方財富 fallback 排行",
        "headline": headline,
        "southbound_flow": southbound_flow["rows"],
        # 原始每日淨買額（億），供 HTML 報告畫圖；文字簡報不使用
        "southbound_flow_rows": south_rows,
        "southbound_stock_leaders": southbound_stock_leaders,
        "core_sectors": core_rows,
        "theme_sectors": theme_rows,
        "streaks": streaks,
        "interpretation": interpretation,
    }

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"WROTE {out}")
    print(f"REPORT_DATE={report_date}")


if __name__ == "__main__":
    main()
