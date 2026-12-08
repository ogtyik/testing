#!/usr/bin/env python3
"""港股動量排名掃描器（美股版 momentum 區的港股簡化移植）。

股票池：data/universe/momentum_universe.csv（build_etf_universe.py 月更產物）
基準：2800.HK（盈富基金）

指標（與美股版同類，口徑簡化）：
- 20R / 60R / 120R：20/60/120 日報酬在池內的百分位排名（0-100，越高越強）
- 總Rank = 0.5×20R + 0.3×60R + 0.2×120R
- 距250日：收市價相对 SMA250 的距離（%）；SMA250斜率：5 日變化（%）
- 類別「超強勢」：總Rank ≥ 85
- 類別「貼近250日線」：價在 SMA250 上方、距離 ≤ 20%、斜率為正，按貼近程度排序
- 完整排名：總Rank 前 60

K線抓取走 scripts/hk_kline.py 降級鏈（yfinance → Yahoo → 東方財富）。
K線全掛時輸出空結果（退出碼 0），報告區自動降級缺席。

產出：--output 路徑的 momentum_rank_output.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hk_kline import fetch_all  # noqa: E402

CANDLE_BARS = 250
STRONG_MIN = 85.0          # 超強勢門檻（總Rank）
NEAR_SMA_MAX = 20.0        # 貼近250日線距離上限（%）
TOP_FULL_N = 60
MIN_BARS = 250             # SMA250 要 250 根日K先有值（120R 只要 121 根，取較嚴者）
STOCK_CANDLE_MAX = 60      # 嵌入 HTML 的股票 K 線上限
RANK_FORMULA = "總Rank = 0.5×20R + 0.3×60R + 0.2×120R（相對 2800.HK 超額報酬百分位）"


def empty_result(scan_date, universe_total, benchmark, missing_count=0):
    """所有降級路徑與完整輸出共用同一 schema（免 template 讀到 undefined）。"""
    return {"scan_date": scan_date, "benchmark": benchmark,
            "universe_total": universe_total, "valid_count": 0,
            "missing_count": missing_count, "rank_formula": RANK_FORMULA,
            "cat_strong": [], "cat_near_sma": [], "top_full": [],
            "stock_candles": {}}


def log(msg, level="INFO"):
    prefix = {"INFO": "[momentum]", "WARN": "[momentum:WARN]", "ERROR": "[momentum:ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


def pct(new, old):
    return new / old - 1.0


def percentile_ranks(values: dict[str, float]) -> dict[str, float]:
    """{sym: value} → {sym: 0-100 百分位}（同值取平均秩）。"""
    items = sorted(values.items(), key=lambda kv: kv[1])
    n = len(items)
    out = {}
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[items[j + 1][0]] == values[items[i][0]]:
            j += 1
        avg_rank = (i + j) / 2.0
        for k in range(i, j + 1):
            out[items[k][0]] = 100.0 * avg_rank / (n - 1) if n > 1 else 50.0
        i = j + 1
    return out


def sma_series(closes, window=250):
    out = []
    s = 0.0
    for i, c in enumerate(closes):
        s += c
        if i >= window:
            s -= closes[i - window]
        out.append(s / window if i >= window - 1 else None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--universe", default=str(HERE.parent / "data" / "universe" / "momentum_universe.csv"))
    ap.add_argument("--benchmark", default="2800.HK")
    ap.add_argument("--output", default=str(HERE.parent / "output" / "momentum_rank_output.json"))
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args()

    uni_path = Path(args.universe)
    if not uni_path.exists():
        log(f"股票池檔案不存在：{uni_path}（先跑 build_etf_universe.py）", "WARN")
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps(empty_result("", 0, args.benchmark), ensure_ascii=False),
            encoding="utf-8")
        return 0

    with uni_path.open(encoding="utf-8") as f:
        universe = [r for r in csv.DictReader(f) if r.get("symbol")]
    sector_of = {r["symbol"]: r.get("sector", "") for r in universe}
    name_of = {r["symbol"]: r.get("name", "") for r in universe}
    symbols = sorted(set(sector_of) | {args.benchmark})
    log(f"掃描池 {len(sector_of)} 檔 ＋ 基準 {args.benchmark}，共 {len(symbols)} 檔")

    use_cache = not args.no_cache
    results = fetch_all(symbols, use_cache=use_cache)
    bench_rows = results.get(args.benchmark, ([], "none"))[0]
    if len(bench_rows) < MIN_BARS:
        log(f"基準 {args.benchmark} K線不足（{len(bench_rows)} 根），本次掃描降級為空結果", "WARN")
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps(empty_result("", len(sector_of), args.benchmark), ensure_ascii=False),
            encoding="utf-8")
        return 0
    baseline_date = bench_rows[-1]["date"]
    bench_closes = [r["close"] for r in bench_rows]

    def bench_ret(lookback):
        if len(bench_closes) < lookback + 1:
            return None
        return pct(bench_closes[-1], bench_closes[-(lookback + 1)])

    b20, b60, b120 = bench_ret(20), bench_ret(60), bench_ret(120)

    scored = []
    missing = 0
    for sym in sorted(sector_of):
        rows, src = results.get(sym, ([], "none"))
        rows = [r for r in rows if r["date"] <= baseline_date]
        if len(rows) < MIN_BARS:
            missing += 1
            continue
        gap = (dt.date.fromisoformat(baseline_date) - dt.date.fromisoformat(rows[-1]["date"])).days
        if gap > 5:
            missing += 1
            continue
        closes = [r["close"] for r in rows]
        vols = [r["volume"] for r in rows]
        r20 = pct(closes[-1], closes[-21])
        r60 = pct(closes[-1], closes[-61])
        r120 = pct(closes[-1], closes[-121])
        sma = sma_series(closes)
        if sma[-1] is None:
            missing += 1
            continue
        dist = (closes[-1] / sma[-1] - 1.0) * 100
        slope = (sma[-1] / sma[-6] - 1.0) * 100 if sma[-6] else 0.0
        # 量比：最近一日成交量 ÷ 前 20 日均量
        base_vol = sum(vols[-21:-1]) / 20.0 if len(vols) >= 21 else 0.0
        vol_ratio = round(vols[-1] / base_vol, 2) if base_vol > 0 else None
        # 5 日前截點嘅 20/60/120 日超額報酬（rank_then 用同一加權口徑，避免口徑錯配）
        r20_then = r60_then = r120_then = None
        b20_then = b60_then = b120_then = None
        if len(closes) >= 126 and len(bench_closes) >= 126:
            r20_then = pct(closes[-6], closes[-26])
            r60_then = pct(closes[-6], closes[-66])
            r120_then = pct(closes[-6], closes[-126])
            b20_then = pct(bench_closes[-6], bench_closes[-26])
            b60_then = pct(bench_closes[-6], bench_closes[-66])
            b120_then = pct(bench_closes[-6], bench_closes[-126])
        scored.append({
            "symbol": sym, "rows": rows, "sma": sma,
            "r20": r20, "r60": r60, "r120": r120,
            "x20": None if b20 is None else r20 - b20,
            "x60": None if b60 is None else r60 - b60,
            "x120": None if b120 is None else r120 - b120,
            "dist_SMA250": round(dist, 1), "sma_slope": round(slope, 2),
            "price": round(closes[-1], 2),
            "vol_ratio": vol_ratio,
            "x20_then": None if (r20_then is None or b20_then is None) else r20_then - b20_then,
            "x60_then": None if (r60_then is None or b60_then is None) else r60_then - b60_then,
            "x120_then": None if (r120_then is None or b120_then is None) else r120_then - b120_then,
        })
    log(f"有效 {len(scored)}/{len(sector_of)} 檔（缺檔/數據不足 {missing}）")
    if not scored:
        Path(args.output).parent.mkdir(parents=True, exist_ok=True)
        Path(args.output).write_text(
            json.dumps(empty_result(baseline_date, len(sector_of), args.benchmark, missing),
                       ensure_ascii=False),
            encoding="utf-8")
        return 0

    # 百分位排名（用相對基準的超額報酬計秩，與美股版「相對強弱」口徑一致）
    p20 = percentile_ranks({s["symbol"]: s["x20"] for s in scored if s["x20"] is not None})
    p60 = percentile_ranks({s["symbol"]: s["x60"] for s in scored if s["x60"] is not None})
    p120 = percentile_ranks({s["symbol"]: s["x120"] for s in scored if s["x120"] is not None})
    p20_then = percentile_ranks({s["symbol"]: s["x20_then"] for s in scored
                                 if s.get("x20_then") is not None})
    p60_then = percentile_ranks({s["symbol"]: s["x60_then"] for s in scored
                                 if s.get("x60_then") is not None})
    p120_then = percentile_ranks({s["symbol"]: s["x120_then"] for s in scored
                                  if s.get("x120_then") is not None})
    bench_by_date = {r["date"]: r["close"] for r in bench_rows}
    for s in scored:
        sym = s["symbol"]
        a, b, c = p20.get(sym), p60.get(sym), p120.get(sym)
        # 總Rank 需要齊三個百分位（MIN_BARS=250 保證三個 lookback 都夠數）；
        # 齊唔到就唔入排名，避免加權口徑不一致
        if a is None or b is None or c is None:
            s["rank"] = None
            continue
        s["r20_rank"] = round(a, 1)
        s["r60_rank"] = round(b, 1)
        s["r120_rank"] = round(c, 1)
        s["rank"] = round(0.5 * a + 0.3 * b + 0.2 * c, 1)
        # 5 日前百分位：用同一加權公式（0.5/0.3/0.2），Δ5 口徑先同總Rank 一致
        ta, tb, tc = p20_then.get(sym), p60_then.get(sym), p120_then.get(sym)
        if ta is None or tb is None or tc is None:
            rt = None
        else:
            rt = round(0.5 * ta + 0.3 * tb + 0.2 * tc, 1)
        s["rank_then"] = rt
        s["rank_delta"] = round(s["rank"] - rt, 1) if rt is not None else None
        s["new_entrant"] = bool(rt is None or rt < 50) and s["rank"] >= 70
        # 連續跑贏基準天數（由最近一日往回數，日報酬 > 基準日報酬）
        rows = s["rows"]
        streak = 0
        for i in range(len(rows) - 1, 0, -1):
            d0, d1 = rows[i]["date"], rows[i - 1]["date"]
            bc0, bc1 = bench_by_date.get(d0), bench_by_date.get(d1)
            if not (bc0 and bc1):
                break
            if pct(rows[i]["close"], rows[i - 1]["close"]) > pct(bc0, bc1):
                streak += 1
            else:
                break
        s["streak_days"] = streak

    valid = [s for s in scored if s.get("rank") is not None]
    valid.sort(key=lambda s: -s["rank"])

    def pack(s):
        return {"Symbol": s["symbol"], "Name": name_of.get(s["symbol"], ""),
                "sector": sector_of.get(s["symbol"], ""), "Price": s["price"],
                "20R": s["r20_rank"], "60R": s["r60_rank"], "120R": s["r120_rank"],
                "Rank": s["rank"], "DistToSMA250": s["dist_SMA250"],
                "SMA250Slope": s["sma_slope"],
                "VolRatio": s.get("vol_ratio"), "StreakDays": s.get("streak_days"),
                "RankThen": s.get("rank_then"), "RankDelta": s.get("rank_delta"),
                "NewEntrant": s.get("new_entrant", False),
                "X20": None if s["x20"] is None else round(s["x20"] * 100, 2),
                "X60": None if s["x60"] is None else round(s["x60"] * 100, 2),
                "X120": None if s["x120"] is None else round(s["x120"] * 100, 2)}

    cat_strong = [pack(s) for s in valid if s["rank"] >= STRONG_MIN]
    near = [s for s in valid if s["price"] > 0 and s["dist_SMA250"] > 0
            and s["dist_SMA250"] <= NEAR_SMA_MAX and s["sma_slope"] > 0]
    near.sort(key=lambda s: s["dist_SMA250"])
    cat_near_sma = [pack(s) for s in near]
    top_full = [pack(s) for s in valid[:TOP_FULL_N]]

    # 股票 K 線：超強勢 → 貼近250日 → 完整排名，總量封頂
    cand = ([s["symbol"] for s in valid if s["rank"] >= STRONG_MIN]
            + [s["symbol"] for s in near[:20]]
            + [s["symbol"] for s in valid[:TOP_FULL_N]])
    seen = set()
    stock_candles = {}
    rows_by_sym = {s["symbol"]: s for s in scored}
    for sym in cand:
        if sym in seen or len(stock_candles) >= STOCK_CANDLE_MAX:
            continue
        seen.add(sym)
        s = rows_by_sym.get(sym)
        if not s:
            continue
        tail = s["rows"][-CANDLE_BARS:]
        sma_tail = s["sma"][-CANDLE_BARS:]
        stock_candles[sym] = {
            "name": name_of.get(sym, ""),
            "dates": [r["date"][5:] for r in tail],
            "ohlc": [[r["open"], r["close"], r["low"], r["high"]] for r in tail],
            "vols": [r["volume"] for r in tail],
            "SMA250": [None if v is None else round(v, 2) for v in sma_tail],
        }

    out = {
        "scan_date": baseline_date,
        "benchmark": args.benchmark,
        "universe_total": len(sector_of),
        "valid_count": len(valid),
        "missing_count": missing,
        "rank_formula": RANK_FORMULA,
        "cat_strong": cat_strong,
        "cat_near_sma": cat_near_sma,
        "top_full": top_full,
        "stock_candles": stock_candles,
    }
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
    log(f"WROTE {out_path}（超強勢 {len(cat_strong)} / 貼近250日 {len(cat_near_sma)} / "
        f"完整排名 {len(top_full)} / K線 {len(stock_candles)} 檔）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())