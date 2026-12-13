# -*- coding: utf-8 -*-
"""
寬度計算層。

輸入
  bars    {sym: (dates[int], adjclose[])}   寬度樣本池（指數成分 + 流動性前 N）
  candles {sym: {d,o,h,l,c,v}}              指數完整 OHLCV，只給走勢圖
  sectors {sym: sector}                     美股用 Nasdaq screener 的行業；港股可留空

輸出（單一市場）
  dates / series（站上長均線比例、站上 MA50 比例、漲跌家數、A/D Line、McClellan、新高占比）
  stats（最新值與 20 日前對照）
  indices / sectors / table / candles

指標定義
  站上長均線  close > SMA(N)，N 港股 250、美股 200；用復權收盤，除息不會造成假跌破
  漲跌家數    close 對比自己上一根 K 線，只統計當日有報價的樣本
  A/D Line    cumsum(adv − dec)，以窗口第一天為 0
  McClellan   r=(adv−dec)/(adv+dec)×1000，EMA19(r) − EMA39(r)
  52 週新高   收盤 ≥ 近 250 根的最高（上市不足 250 根不計）
"""
from collections import deque

from sources import int_to_iso


def _rolling_flags(vals, win=252):
    """回傳 (is_high, is_low)，累積未滿 250 根不判定。"""
    n = len(vals)
    hi = [False] * n
    lo = [False] * n
    dh, dl = deque(), deque()
    for i, v in enumerate(vals):
        while dh and vals[dh[-1]] <= v:
            dh.pop()
        dh.append(i)
        while dh[0] < i - win + 1:
            dh.popleft()
        while dl and vals[dl[-1]] >= v:
            dl.pop()
        dl.append(i)
        while dl[0] < i - win + 1:
            dl.popleft()
        if i + 1 >= 250:
            hi[i] = vals[dh[0]] <= v + 1e-9
            lo[i] = vals[dl[0]] >= v - 1e-9
    return hi, lo


def _ema(values, n):
    a = 2.0 / (n + 1)
    out, prev = [], None
    for v in values:
        prev = v if prev is None else prev + a * (v - prev)
        out.append(prev)
    return out


def compute_market(market, label, cfg, bars, candles, names, sectors, listed_total=None):
    ma_long = int(cfg.get("ma_long", 250 if market == "hk" else 200))
    window = int(cfg.get("window", 260))
    indices_cfg = cfg.get("indices") or []

    # ---------- 交易日曆：優先用基準指數，其次用樣本池聯集
    calendar = []
    for spec in indices_cfg:
        cd = candles.get(spec["sym"])
        if cd and len(cd["d"]) > 60:
            calendar = cd["d"]
            break
    if not calendar:
        alld = set()
        for ds, _ in bars.values():
            alld.update(ds)
        calendar = sorted(alld)
    calendar = calendar[-window:]
    if len(calendar) < 30:
        raise ValueError(f"{market}: 交易日不足（{len(calendar)} 天）")

    di = {d: i for i, d in enumerate(calendar)}
    T = len(calendar)
    adv = [0] * T
    dec = [0] * T
    unc = [0] * T
    num_ma = [0] * T
    num_ma50 = [0] * T
    num_hl = [0] * T
    above_long = [0] * T
    above_mid = [0] * T
    nh = [0] * T
    nl = [0] * T
    last_flags = {}

    for sym, (ds, cs) in bars.items():
        n = len(ds)
        if n < 30 or len(cs) != n:
            continue
        pre = [0.0] * (n + 1)
        for i, c in enumerate(cs):
            pre[i + 1] = pre[i] + c
        hi, lo = _rolling_flags(cs, 252)
        sma = sma50 = None
        for i in range(n):
            j = di.get(ds[i])
            if j is None:
                continue
            if i > 0:
                p = cs[i - 1]
                if cs[i] > p * (1 + 1e-9):
                    adv[j] += 1
                elif cs[i] < p * (1 - 1e-9):
                    dec[j] += 1
                else:
                    unc[j] += 1
            if i + 1 >= ma_long:
                sma = (pre[i + 1] - pre[i + 1 - ma_long]) / ma_long
                num_ma[j] += 1
                if cs[i] > sma:
                    above_long[j] += 1
            if i + 1 >= 50:
                sma50 = (pre[i + 1] - pre[i + 1 - 50]) / 50
                num_ma50[j] += 1
                if cs[i] > sma50:
                    above_mid[j] += 1
            if i + 1 >= 250:
                num_hl[j] += 1
                if hi[i]:
                    nh[j] += 1
                if lo[i]:
                    nl[j] += 1
            if j == T - 1:
                last_flags[sym] = {
                    "close": cs[i],
                    "ma": sma,
                    "ma50": sma50,
                    "dist": (cs[i] / sma - 1) * 100 if sma else None,
                    "above": bool(sma and cs[i] > sma),
                    "above50": bool(sma50 and cs[i] > sma50),
                    "pct": (cs[i] / cs[i - 1] - 1) * 100 if i > 0 else None,
                }

    # ---------- 序列
    pct_ma = [round(above_long[i] / num_ma[i] * 100, 1) if num_ma[i] else None for i in range(T)]
    pct_ma50 = [round(above_mid[i] / num_ma50[i] * 100, 1) if num_ma50[i] else None for i in range(T)]
    ad_line, run = [], 0
    for i in range(T):
        run += adv[i] - dec[i]
        ad_line.append(run)
    ratio = []
    for i in range(T):
        tot = adv[i] + dec[i]
        ratio.append(((adv[i] - dec[i]) / tot * 1000.0) if tot else 0.0)
    e19, e39 = _ema(ratio, 19), _ema(ratio, 39)
    mcc = [round(e19[i] - e39[i], 1) for i in range(T)]
    pct_nh = [round(nh[i] / num_hl[i] * 100, 1) if num_hl[i] else None for i in range(T)]

    def at(arr, back=0):
        idx = T - 1 - back
        return arr[idx] if 0 <= idx < T else None

    latest_pct = at(pct_ma)
    prev20 = at(pct_ma, 20)
    stats = {
        "as_of": int_to_iso(calendar[-1]),
        "ma_long": ma_long,
        "n_latest": num_ma[-1],
        "pct_ma": latest_pct,
        "pct_ma_prev20": prev20,
        "pct_ma_chg20": round(latest_pct - prev20, 1)
        if latest_pct is not None and prev20 is not None else None,
        "pct_ma50": at(pct_ma50),
        "adv": adv[-1], "dec": dec[-1], "unch": unc[-1],
        "adv_ratio": round(adv[-1] / (adv[-1] + dec[-1]) * 100, 1)
        if (adv[-1] + dec[-1]) else None,
        "ad_line": ad_line[-1],
        "ad_line_chg20": (ad_line[-1] - ad_line[-21]) if T > 21 else None,
        "mcclellan": mcc[-1],
        "nh": nh[-1], "nl": nl[-1],
        "pct_nh": pct_nh[-1],
        "listed_total": listed_total,
        "pct_ma_min": min([v for v in pct_ma if v is not None], default=None),
        "pct_ma_max": max([v for v in pct_ma if v is not None], default=None),
    }

    # ---------- 指數
    indices = []
    candle_out = {}
    for spec in indices_cfg:
        sym = spec["sym"]
        cd = candles.get(sym)
        if not cd or len(cd["c"]) < 30:
            continue
        closes = cd["c"]
        n = len(closes)
        sma = sum(closes[-ma_long:]) / ma_long if n >= ma_long else None
        last, prev = closes[-1], (closes[-2] if n > 1 else None)
        ma_series = [None] * n
        run_sum = 0.0
        for i, c in enumerate(closes):
            run_sum += c
            if i >= ma_long:
                run_sum -= closes[i - ma_long]
            if i >= ma_long - 1:
                ma_series[i] = round(run_sum / ma_long, 4)
        take = min(400, n)
        candle_out[sym] = {
            "name": spec.get("name", sym),
            "d": [int_to_iso(x) for x in cd["d"][-take:]],
            "o": cd["o"][-take:], "h": cd["h"][-take:],
            "l": cd["l"][-take:], "c": cd["c"][-take:],
            "v": cd["v"][-take:],
            "ma": ma_series[-take:],
            "ma_n": ma_long,
        }
        indices.append({
            "sym": sym,
            "name": spec.get("name", sym),
            "last": round(last, 2),
            "pct": round((last / prev - 1) * 100, 2) if prev else None,
            "ma": round(sma, 2) if sma else None,
            "dist": round((last / sma - 1) * 100, 2) if sma else None,
            "above": bool(sma and last > sma),
            "candle": sym,
            "proxy": cd.get("proxy"),
            "display": spec.get("name", sym) + (
                f"（{str(cd.get('proxy')).split()[0]} 代理）" if cd.get("proxy") else ""),
        })

    # ---------- 行業寬度（美股有 sector 欄才成立）
    sector_rows = []
    if sectors:
        agg = {}
        for sym, f in last_flags.items():
            sec = sectors.get(sym)
            if not sec:
                continue
            a = agg.setdefault(sec, {"n": 0, "above": 0, "dist": []})
            a["n"] += 1
            a["above"] += 1 if f["above"] else 0
            if f["dist"] is not None:
                a["dist"].append(f["dist"])
        for sec, a in agg.items():
            if a["n"] < 3:
                continue
            sector_rows.append({
                "name": sec,
                "n": a["n"],
                "pct_ma": round(a["above"] / a["n"] * 100, 1),
                "dist": round(sum(a["dist"]) / len(a["dist"]), 2) if a["dist"] else None,
            })
        sector_rows.sort(key=lambda x: -x["pct_ma"])

    # ---------- 表格：距長均線最遠／最近
    table = []
    for sym, f in last_flags.items():
        if f["dist"] is None:
            continue
        table.append({
            "sym": sym,
            "name": names.get(sym, sym),
            "sector": (sectors or {}).get(sym, ""),
            "close": round(f["close"], 2),
            "pct": round(f["pct"], 2) if f["pct"] is not None else None,
            "ma": round(f["ma"], 2) if f["ma"] else None,
            "dist": round(f["dist"], 1),
            "above": f["above"],
        })
    table.sort(key=lambda x: -x["dist"])

    divergence = bool(indices and indices[0]["above"] and latest_pct is not None and latest_pct < 50)

    return {
        "key": market,
        "label": label,
        "ma_long": ma_long,
        "dates": [int_to_iso(d) for d in calendar],
        "series": {
            "pct_ma": pct_ma,
            "pct_ma50": pct_ma50,
            "adv": adv, "dec": dec, "unch": unc,
            "ad_line": ad_line,
            "mcclellan": mcc,
            "pct_nh": pct_nh,
        },
        "stats": stats,
        "indices": indices,
        "sectors": sector_rows,
        "table": table[:15],
        "table_bottom": table[-15:][::-1],
        "candles": candle_out,
        "divergence": divergence,
    }