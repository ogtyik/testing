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


def _rolling_flags(vals, win=250):
    """回傳 (is_high, is_low)，累積未滿 win 根不判定。

    窗口與門檻必須同一個數：之前窗口 252、門檻 250，邊界兩根會用比窗口短的
    區間去比，讀起來自相矛盾。統一用 250 根（約 52 週交易日），與 MA250 一致。
    """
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
        if i + 1 >= win:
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


def interpret(market, ma_long, stats, divergence, sectors, table, table_bottom):
    """規則式生成寬度解讀：一段結論 + 3–5 條依據，全部可由 payload 數字覆核。"""
    p = stats.get("pct_ma")
    if p is None:
        return {"tone": "neutral", "verdict": "寬度數據不足，本期不做解讀。", "points": []}

    chg = stats.get("pct_ma_chg20")
    adv, dec = stats.get("market_adv"), stats.get("market_dec")
    adv_ratio = stats.get("adv_ratio")
    mcc = stats.get("mcclellan")
    nh, nl = stats.get("nh"), stats.get("nl")
    n = stats.get("n_latest")
    points = []

    if p >= 60:
        band, tone = "偏寬（普漲區間）", "pos"
    elif p >= 50:
        band, tone = "中性偏多", "up"
    elif p >= 40:
        band, tone = "中性偏弱", "down"
    else:
        band, tone = "偏窄（普跌區間）", "neg"

    if chg is None:
        trend = "20 日對照不足"
    elif chg >= 5:
        trend = f"20 日明顯改善 {chg:+.1f}%"
    elif chg >= 1:
        trend = f"20 日小幅回升 {chg:+.1f}%"
    elif chg <= -5:
        trend = f"20 日明顯惡化 {chg:+.1f}%"
    elif chg <= -1:
        trend = f"20 日小幅走弱 {chg:+.1f}%"
    else:
        trend = f"20 日大致持平（{chg:+.1f}%）"
    points.append(f"位置：站上 MA{ma_long} 的樣本佔 {p:.1f}%，落在{band}；{trend}。")

    if adv is not None and dec is not None and adv_ratio is not None:
        if adv_ratio >= 60:
            day = "當日買盤全面，短線情緒偏熱"
        elif adv_ratio >= 52:
            day = "當日買盤略佔上風"
        elif adv_ratio >= 48:
            day = "當日漲跌接近五五波"
        elif adv_ratio >= 40:
            day = "當日賣壓略重"
        else:
            day = "當日賣壓全面，屬於恐慌式普跌"
        points.append(f"當日廣度：全市場漲 {adv:,} / 跌 {dec:,}，上漲占比 {adv_ratio:.1f}%，{day}。")

    if divergence:
        points.append("背離：基準指數仍在長期均線之上，但站上均線的個股不到一半，"
                      "漲勢集中在少數權值股，參與度正在收窄。")
    elif mcc is not None:
        points.append(f"動能：McClellan {mcc:+.1f}，"
                      + ("短線動能偏多，賣壓正在消化。" if mcc >= 0
                         else "短線動能偏空，賣壓尚未消化。"))

    if nh is not None and nl is not None and n:
        if nh >= nl * 1.5 and nh >= 5:
            points.append(f"極值：52 週新高 {nh} 檔、新低 {nl} 檔，新高持續擴張，屬於健康輪動。")
        elif nl >= max(nh, 1) * 1.5 and nl >= 5:
            points.append(f"極值：52 週新低 {nl} 檔多於新高 {nh} 檔，個股層面仍在破底。")
        else:
            points.append(f"極值：新高 {nh} / 新低 {nl}，兩端都不極端，方向未定。")

    if sectors:
        top, bot = sectors[0], sectors[-1]
        points.append(f"行業：最強 {top['name']}（{top['pct_ma']:.0f}% 站上均線）、"
                      f"最弱 {bot['name']}（{bot['pct_ma']:.0f}%），"
                      + ("資金明顯集中在少數行業。" if top["pct_ma"] - bot["pct_ma"] >= 30
                         else "行業之間差距不大，屬於全面性行情。"))
    elif table and table_bottom:
        hi = sum(r["dist"] for r in table) / len(table)
        lo = sum(r["dist"] for r in table_bottom) / len(table_bottom)
        points.append(f"分化：最強 15 檔平均距均線 {hi:+.1f}%、最弱 15 檔 {lo:+.1f}%，"
                      f"兩端相差 {hi - lo:.0f} 個百分點，"
                      + ("個股走勢非常分裂。" if hi - lo >= 60 else "分化程度屬正常範圍。"))

    if tone == "neg":
        verdict = ("寬度在低位" + ("繼續收窄" if (chg or 0) < 0 else "開始修復")
                   + "，屬於「指數撐住、個股走弱」的結構；"
                   + ("在站上均線比例回到 40% 以上之前，右側訊號不成立，反彈先當修復看待。"
                      if (chg or 0) < 0 else
                      "這是築底階段常見的型態，需要站上 50% 並維持 3–5 個交易日才算確認。"))
    elif tone == "down":
        verdict = ("參與度偏弱，指數上行缺乏廣度支撐；"
                   "適合以防守部位應對，等寬度重回 50% 以上再考慮加風險。")
    elif tone == "up":
        verdict = ("參與度中性偏多，屬健康但未過熱的狀態；"
                   "留意 60% 能否被突破，那是行情加速的訊號。")
    else:
        verdict = ("普漲結構，超過六成個股站在長期均線上；這種環境回檔通常較淺，"
                   "但若寬度從高位開始連續回落，要先減碼漲多的強勢股。")
    if divergence and tone != "neg":
        verdict += " 目前指數與寬度背離，追高要更謹慎。"

    return {"tone": tone, "verdict": verdict, "points": points[:5]}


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
        hi, lo = _rolling_flags(cs, 250)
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
        # A/D 用百分比才直觀：最近 20 個交易日「每日平均淨漲跌」佔樣本的比例
        "ad_pct20": round((ad_line[-1] - ad_line[-21]) / (num_ma[-1] * 20) * 100, 1)
        if T > 21 and num_ma[-1] else None,
        "mcclellan": mcc[-1],
        "nh": nh[-1], "nl": nl[-1],
        "pct_nh": pct_nh[-1],
        "n_hl": num_hl[-1],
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

    top15, bot15 = table[:15], table[-15:][::-1]
    reading = interpret(market, ma_long, stats, divergence, sector_rows, top15, bot15)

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
        "table": top15,
        "table_bottom": bot15,
        "candles": candle_out,
        "divergence": divergence,
        "interpret": reading,
    }


def refresh_interpret(res):
    """全市場漲跌等欄位是抓取層補進來的，補完後重算一次解讀。"""
    res["interpret"] = interpret(res["key"], res["ma_long"], res["stats"],
                                 res.get("divergence"),
                                 res.get("sectors") or [],
                                 res.get("table") or [],
                                 res.get("table_bottom") or [])
    return res