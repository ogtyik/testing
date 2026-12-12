# -*- coding: utf-8 -*-
"""
L5 個股動能：從成分股（核心板塊 + 主題板塊持倉）裡挑出真正在跑的股票。

為什麼放在板塊輪動裡
  板塊超額告訴你哪個板塊強，但 20 日超額 1072bp 的通訊服務裡，可能只有三檔股票在漲。
  個股動能是 L1 歸因的下一層放大鏡。

排名方式（對齊原版 momentum_rank_scanner）
  20R / 60R / 120R = 該檔「相對 SPY 超額」在全池的百分位（1–99，method=min）
  總 Rank = 0.2 × 20R + 0.4 × 60R + 0.4 × 120R
  原版用分數而不是名次平均，是因為四類候選的門檻就是按這個分數定的。

四類候選（原版口徑，門檻固定）
  類別1 底部反轉：20R、60R 都在 75–89，但 120R < 80（短中期轉強、長期還弱）
  類別2 底部反轉：20R、60R 都 ≥ 90，但 120R < 80（更強的左側拐點）
  類別3 超強勢：總 Rank ≥ 90
  類別4 貼近 200 日線：站上 SMA200 且距離 ≤ 20%、SMA200 斜率為正

板塊標籤
  個股先看是否屬於某個主題（ETF 前 10 大持倉，權重最高者），否則用核心板塊。
  這樣「板塊篩選」才看得到中概互聯網、水資源這種題材分組。

輸出
  out/momentum.json
"""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import daily_returns, load_price_cache, load_universe, ret_between, sma  # noqa: E402
from themes import theme_holdings, theme_meta  # noqa: E402

TOP_N = int(os.environ.get("TOP_N", "30"))
WATCH_MIN_SCORE = 3
CAT4_NEAR_MAX = float(os.environ.get("MOMENTUM_CAT4_NEAR_MAX", "20"))
TABLE_ROWS = int(os.environ.get("MOMENTUM_TABLE_ROWS", "600"))


def pct_rank(values):
    """1–99 百分位，對齊 pandas rank(pct=True, method='min') × 99。"""
    n = len(values)
    if not n:
        return []
    order = sorted(range(n), key=lambda i: values[i])
    out = [0] * n
    i = 0
    while i < n:
        j = i
        while j + 1 < n and values[order[j + 1]] == values[order[i]]:
            j += 1
        v = max(1, min(99, round((i + 1) / n * 99)))
        for k in range(i, j + 1):
            out[order[k]] = v
        i = j + 1
    return out


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    u = load_universe()
    try:
        with open(os.path.join(outdir, "attribution.json"), encoding="utf-8") as f:
            attr = json.load(f)
    except (OSError, ValueError):
        print("ERROR: 缺少 attribution.json，請先跑 L1")
        return 1
    as_of = attr["as_of"]

    prices = load_price_cache(os.path.join(outdir, ".price_cache.json"))
    if "SPY" not in prices:
        print("ERROR: 價格快取缺少 SPY")
        return 1
    spy_ser = prices["SPY"][0]
    dates = sorted(spy_ser)

    # 個股 → 核心板塊、名稱、權重（當日持股快照）
    sec_of, name_of, weight_of = {}, {}, {}
    wdir = os.path.join(outdir, "weights", as_of)
    if os.path.isdir(wdir):
        for fn in os.listdir(wdir):
            if not fn.endswith(".json"):
                continue
            with open(os.path.join(wdir, fn), encoding="utf-8") as f:
                snap = json.load(f)
            sector = snap["ticker"]
            for h in snap["holdings"]:
                t = h["ticker"]
                if t not in weight_of or h["weight"] > weight_of[t]:
                    weight_of[t] = h["weight"]
                    sec_of[t] = sector
                    name_of[t] = h.get("name", "")

    th = theme_holdings()
    tmap = th.get("map") or {}
    theme_ac = set(theme_meta())

    bench_cache = {}

    def bench_ret(n):
        if n not in bench_cache:
            bench_cache[n] = None
            if len(dates) > n:
                bench_cache[n] = spy_ser[dates[-1]] / spy_ser[dates[-(n + 1)]] - 1
        return bench_cache[n]

    rows = []
    for t, (ser, _src, _adj) in prices.items():
        if t in {"SPY"} or t in u["sectors"] or t in u.get("macros", {}) or t in theme_ac:
            continue
        if t not in sec_of and t not in tmap:
            continue
        # 以 SPY 行事曆對齊：個股缺日沿用前一日收盤，避免 closes[-21] 位移成「非 20 個交易日前」。
        closes, _last = [], None
        for _d in dates:
            _v = ser.get(_d)
            if _v is not None:
                _last = _v
            elif _last is None:
                continue
            closes.append(_last)
        if len(closes) < 70:
            continue

        r20 = r60 = r120 = None
        if len(closes) > 21:
            r20 = closes[-1] / closes[-21] - 1
        if len(closes) > 61:
            r60 = closes[-1] / closes[-61] - 1
        if len(closes) > 121:
            r120 = closes[-1] / closes[-121] - 1

        b20, b60, b120 = bench_ret(20), bench_ret(60), bench_ret(120)

        def excess(r, b):
            return (r - b) * 10000 if (r is not None and b is not None) else None

        ex20 = excess(r20, b20)
        ex60 = excess(r60, b60)
        ex120 = excess(r120, b120)

        dist200 = slope200 = vol_ratio = rs_delta = None
        s200 = sma(closes, 200)
        if s200:
            dist200 = (closes[-1] / s200 - 1) * 100
            s200_prev = sma(closes[:-20], 200)
            if s200_prev:
                slope200 = (s200 / s200_prev - 1) * 100
        rets = daily_returns(ser, dates)
        if len(rets) >= 30:
            v10 = (sum((x - sum(rets[-10:]) / 10) ** 2 for x in rets[-10:]) / 10) ** 0.5
            seg = rets[-30:-10]
            vprev = (sum((x - sum(seg) / len(seg)) ** 2 for x in seg) / len(seg)) ** 0.5
            if vprev:
                vol_ratio = v10 / vprev
        if ex20 is not None and len(dates) > 31:
            d0, d1 = dates[-31], dates[-11]
            r_old = ret_between(ser, d0, d1)
            rb_old = ret_between(spy_ser, d0, d1)
            if r_old is not None and rb_old is not None:
                # ex20 是 bp，先換成 %；r_old - rb_old 是比率，×100 才是 %
                rs_delta = ex20 / 100.0 - (r_old - rb_old) * 100.0

        theme = tmap.get(t)
        rows.append({
            "ticker": t,
            "name": name_of.get(t) or (theme or {}).get("name", ""),
            "sector": theme["theme"] if theme else sec_of.get(t, ""),
            "weight": theme["weight"] if theme else weight_of.get(t),
            "src": "theme" if theme else "core",
            "r20": r20, "r60": r60, "r120": r120,
            "ex20_bp": ex20, "ex60_bp": ex60, "ex120_bp": ex120,
            "dist200_pct": dist200, "sma200_slope": slope200,
            "vol_ratio": vol_ratio, "rs_delta_pp": rs_delta,
        })

    eligible = [r for r in rows
                if r["ex20_bp"] is not None and r["ex60_bp"] is not None
                and r["ex120_bp"] is not None]
    if not eligible:
        print("ERROR: 沒有可用樣本（120 日歷史不足？）")
        return 1

    p20 = pct_rank([r["ex20_bp"] for r in eligible])
    p60 = pct_rank([r["ex60_bp"] for r in eligible])
    p120 = pct_rank([r["ex120_bp"] for r in eligible])
    for r, a, b, c in zip(eligible, p20, p60, p120):
        r["rank20"], r["rank60"], r["rank120"] = a, b, c
        r["score_rank"] = round(0.2 * a + 0.4 * b + 0.4 * c, 1)

    top = sorted(eligible, key=lambda r: -r["score_rank"])[:TOP_N]

    cat1 = sorted([r for r in eligible if 75 <= r["rank20"] <= 89
                   and 75 <= r["rank60"] <= 89 and r["rank120"] < 80],
                  key=lambda r: -r["score_rank"])
    cat2 = sorted([r for r in eligible if r["rank20"] >= 90 and r["rank60"] >= 90
                   and r["rank120"] < 80], key=lambda r: -r["score_rank"])
    cat3 = sorted([r for r in eligible if r["score_rank"] >= 90],
                  key=lambda r: -r["score_rank"])
    cat4 = sorted([r for r in eligible if r["dist200_pct"] is not None
                   and 0 < r["dist200_pct"] <= CAT4_NEAR_MAX
                   and (r["sma200_slope"] or 0) > 0],
                  key=lambda r: r["dist200_pct"])

    watch = []
    for r in eligible:
        c1 = r["dist200_pct"] is not None and 0 <= r["dist200_pct"] <= 15
        c2 = r["sma200_slope"] is not None and r["sma200_slope"] > 0
        c3 = r["vol_ratio"] is not None and r["vol_ratio"] <= 0.8
        c4 = r["rs_delta_pp"] is not None and r["rs_delta_pp"] > 0
        score = sum([c1, c2, c3, c4])
        if score >= WATCH_MIN_SCORE and r["dist200_pct"] is not None:
            watch.append({**r, "score": score,
                          "cond": {"C1貼近200日線": c1, "C2均線上彎": c2,
                                   "C3波動收縮": c3, "C4相對轉強": c4}})
    watch.sort(key=lambda r: (-r["score"], r["dist200_pct"]))

    keys = ("ticker", "name", "sector", "weight", "score_rank", "rank20",
            "rank60", "rank120", "dist200_pct", "vol_ratio", "rs_delta_pp", "src")

    def slim(lst):
        return [{k: r.get(k) for k in keys} for r in lst[:TABLE_ROWS]]

    full = sorted(eligible, key=lambda r: -r["score_rank"])

    payload = {
        "layer": "L5",
        "as_of": as_of,
        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "universe": len(rows),
        "eligible": len(eligible),
        "top": top,
        "watchlist": watch[:25],
        "watchlist_total": len(watch),
        "labels": sorted({r["sector"] for r in eligible if r["sector"]}),
        "cats": {
            "cat1": slim(cat1), "cat2": slim(cat2), "cat3": slim(cat3),
            "cat4": slim(cat4), "full": slim(full),
        },
        "counts": {"cat1": len(cat1), "cat2": len(cat2), "cat3": len(cat3),
                   "cat4": len(cat4), "full": len(eligible)},
        "method": "20R/60R/120R＝相對 SPY 超額的全池百分位（1–99）；"
                  "總 Rank = 0.2×20R + 0.4×60R + 0.4×120R。"
                  "類別1：20R、60R 在 75–89 且 120R<80；類別2：20R、60R ≥90 且 120R<80；"
                  "類別3：總 Rank ≥90；類別4：站上 SMA200、距離 ≤20%、SMA200 上彎。",
    }
    with open(os.path.join(outdir, "momentum.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    print(f"[L5] 個股動能 | 候選 {len(eligible)}/{len(rows)} 檔 | as_of={as_of} | "
          f"類別 1/2/3/4 = {len(cat1)}/{len(cat2)}/{len(cat3)}/{len(cat4)}")
    for r in top[:10]:
        print(f"  {r['ticker']:<6s} {r['sector']:<8s} Rank{r['score_rank']:6.1f} "
              f"20R{r['rank20']:>3} 60R{r['rank60']:>3} 120R{r['rank120']:>3}")
    print(f"  Watchlist {len(watch)} 檔")
    return 0


if __name__ == "__main__":
    sys.exit(main())