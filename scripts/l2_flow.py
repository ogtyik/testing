# -*- coding: utf-8 -*-
"""
L2 資金流：ETF 份額變動 → 淨申贖。

為什麼要這一層
  價格只告訴你誰漲，份額告訴你錢是不是真的進去。兩者背離時信息量最大
  （例如價格最弱但持續淨流入，通常代表有承接方在配置）。

資料源
  SSGA navhist（T+1）：Date | NAV | Shares Outstanding | Total Net Assets
  flow_t = (shares_t − shares_{t−1}) × NAV_t
  z20    = 近 20 日累計 flow_pct 在過去 252 日同長窗口中的標準分

輸出
  out/etf_flow.json、out/etf_flow.csv
"""
import csv
import json
import re
import os
import sys
import time
from datetime import datetime, timezone

RE_DATE = re.compile(r"\d{1,2}-[A-Za-z]{3}-\d{4}")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import http_get, load_universe, fmt_money, xlsx_rows, num  # noqa: E402

SSGA_URL = ("https://www.ssga.com/us/en/intermediary/library-content/"
            "products/fund-data/etfs/us/navhist-us-en-{ticker}.xlsx")


def parse_navhist(blob):
    rows = xlsx_rows(blob)
    hdr = None
    for i, r in enumerate(rows[:10]):
        if r and str(r[0]).strip().lower() == "date":
            hdr = i
            break
    if hdr is None:
        raise ValueError("找不到表頭（第一欄應為 Date）")
    out = []
    for r in rows[hdr + 1:]:
        if not r or not RE_DATE.match(str(r[0]).strip()):
            continue
        try:
            d = datetime.strptime(str(r[0]).strip(), "%d-%b-%Y").date()
        except ValueError:
            continue
        from common import num
        nav = num(r[1]) if len(r) > 1 else None
        sh = num(r[2]) if len(r) > 2 else None
        aum = num(r[3]) if len(r) > 3 else None
        if not nav:
            continue
        out.append({"date": d, "nav": nav, "shares": sh, "aum": aum})
    out.sort(key=lambda x: x["date"])
    return out


def compute_series(series):
    clean = [dict(p) for p in series if p.get("shares") is not None]
    for p in clean:
        if p.get("aum") is None:
            p["aum"] = p["shares"] * p["nav"]
    for i, p in enumerate(clean):
        if i == 0:
            p["flow"], p["flow_pct"] = None, None
            continue
        prev = clean[i - 1]
        p["flow"] = (p["shares"] - prev["shares"]) * p["nav"]
        base = prev["aum"] or prev["shares"] * prev["nav"]
        p["flow_pct"] = p["flow"] / base if base else None
    return clean


def window_sum(clean, n, field="flow"):
    vals = [p[field] for p in clean[-n:] if p.get(field) is not None]
    return sum(vals) if vals else None


def zscore(clean, n=20, lookback=252):
    pct = [p["flow_pct"] for p in clean if p["flow_pct"] is not None]
    if len(pct) < n + 20:
        return None
    s = pct[-lookback:]
    if len(s) < n + 10:
        return None
    wins = [sum(s[i:i + n]) for i in range(0, len(s) - n + 1)]
    cur, mu = wins[-1], sum(wins) / len(wins)
    var = sum((w - mu) ** 2 for w in wins) / max(1, len(wins) - 1)
    sd = var ** 0.5
    return None if sd == 0 else (cur - mu) / sd


def streak_sign(clean, field="flow", max_n=60):
    """連續同向天數：正數代表連續淨流入，負數代表連續淨流出。"""
    vals = [p[field] for p in clean if p.get(field) is not None][-max_n:]
    if not vals:
        return None
    sign = 1 if vals[-1] > 0 else -1
    if vals[-1] == 0:
        return 0
    n = 0
    for v in reversed(vals):
        if (v > 0 and sign > 0) or (v < 0 and sign < 0):
            n += 1
        else:
            break
    return sign * n


def build_one(ticker, name):
    t0 = time.time()
    clean = compute_series(parse_navhist(http_get(SSGA_URL.format(ticker=ticker.lower()),
                                                 referer="https://www.ssga.com/")))
    if not clean:
        raise ValueError("解析後無有效資料")
    last = clean[-1]
    aum = last.get("aum") or last["shares"] * last["nav"]
    drift = abs(last["shares"] * last["nav"] - aum) / aum if aum else None
    f20 = window_sum(clean, 20)
    f5 = window_sum(clean, 5)
    z20 = zscore(clean, 20)
    z5 = zscore(clean, 5)
    return {
        "ticker": ticker,
        "name": name,
        "as_of": last["date"].isoformat(),
        "nav": round(last["nav"], 4),
        "shares": last["shares"],
        "aum": round(aum, 2),
        "history_days": len(clean),
        "flow_1d": round(last["flow"], 2) if last.get("flow") is not None else None,
        # 資料不足時保留 None（＝n/a），不要偽裝成 0 流入
        "flow_5d": round(f5, 2) if f5 is not None else None,
        "flow_5d_pct_aum": round(f5 / aum, 6) if (f5 is not None and aum) else None,
        "flow_20d": round(f20, 2) if f20 is not None else None,
        "flow_20d_pct_aum": round(f20 / aum, 6) if (f20 is not None and aum) else None,
        "flow_20d_z": round(z20, 3) if z20 is not None else None,
        "flow_5d_z": round(z5, 3) if z5 is not None else None,
        "flow_streak": streak_sign(clean),
        "integrity_err": round(drift, 10) if drift is not None else None,
        "elapsed_s": round(time.time() - t0, 1),
    }


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    u = load_universe()
    only = [t.strip().upper() for t in os.environ.get("TICKERS", "").split(",") if t.strip()]
    universe = {k: v["name"] for k, v in u["sectors"].items() if not only or k in only}

    print(f"[L2] 資金流 | {len(universe)} 檔 | {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}")
    rows, errors = [], []
    for tk, nm in universe.items():
        try:
            r = build_one(tk, nm)
            rows.append(r)
            print(f"  {tk:5s} {nm:<5s} as_of={r['as_of']} 20d={fmt_money(r['flow_20d']):>9s} "
                  f"z20={r['flow_20d_z']} streak={r['flow_streak']} {r['elapsed_s']}s")
        except Exception as e:
            errors.append({"ticker": tk, "error": f"{type(e).__name__}: {str(e)[:160]}"})
            print(f"  {tk:5s} FAIL {type(e).__name__}: {str(e)[:100]}")

    as_of = max((r["as_of"] for r in rows), default=None)
    payload = {
        "layer": "L2",
        "as_of": as_of,
        "rows": rows,
        "errors": errors,
        "method": "flow_t = (shares_t - shares_t-1) × NAV_t；份額與 NAV 取自 SSGA navhist，T+1；z20 相對過去 252 日同長窗口",
    }
    with open(os.path.join(outdir, "etf_flow.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    with open(os.path.join(outdir, "etf_flow.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "name", "as_of", "nav", "shares", "aum", "flow_1d",
                    "flow_5d", "flow_5d_pct_aum", "flow_5d_z",
                    "flow_20d", "flow_20d_pct_aum", "flow_20d_z", "flow_streak"])
        for r in rows:
            w.writerow([r["ticker"], r["name"], r["as_of"], r["nav"], r["shares"], r["aum"],
                        r["flow_1d"], r["flow_5d"], r["flow_5d_pct_aum"], r["flow_5d_z"],
                        r["flow_20d"], r["flow_20d_pct_aum"], r["flow_20d_z"], r["flow_streak"]])

    print(f"\n[L2] as_of={as_of} rows={len(rows)} errors={len(errors)}")
    return 0 if rows else 1


if __name__ == "__main__":
    sys.exit(main())