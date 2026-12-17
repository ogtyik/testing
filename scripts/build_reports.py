# -*- coding: utf-8 -*-
"""
把 L1/L2/L4/L5 的 JSON 組成日報與週報（單一自包含 HTML，不依賴 CDN）。

版面沿用原版「深色專業終端風」，另提供 light 主題切換。
長表與圖表放在固定高度的滾動窗口內，避免版面被拉長；
表格任一行、貢獻 chip 都可點開走勢圖（原生 SVG 畫 K 線 + MA200 + 成交量）。

設計原則
  1. 所有數字都來自 JSON，報告不自己編行情。
  2. 規則生成的摘要句會明確標示「規則生成」，避免被誤讀成人工判斷。
  3. 偏差與口徑寫進最後一節，不藏在附註。
"""
import html
import json
import os
import re
import sys
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (fmt_money, load_price_cache, load_universe, price_bars,  # noqa: E402
                    ret_between, trading_window)
from style import CSS, JS  # noqa: E402

CHART_DAYS = 250          # 走勢圖最長一年
MA_LONG = 200
HKT = timezone(timedelta(hours=8), "HKT")   # 頁面時鐘一律香港時間
EXTRA_NAMES = {}          # 大類資產等非板塊標的的中文名

# 短期／中期狀態門檻（與原版 build_report.py 的 ST / MT / ACTION_RULES 一致）
ST = {
    "turn_strong": {"day_rel_min": 0.01, "rel5_min": 0.02},
    "rotate_in": {"day_rel_min": 0.003, "rel5_min": 0.0},
    "fade": {"day_rel_max": -0.0001, "rel5_min": 0.02},
    "turn_weak": {"rel5_max": -0.02, "day_rel_max": -0.003},
}
MT = {"strong_min": 0.05, "improve_min": 0.015}
ACTION_RULES = {
    "轉強": {"強勢": "可留意", "改善": "可留意", "中性": "可留意", "偏弱": "觀察", "弱勢": "觀察"},
    "輪入": {"強勢": "可留意", "改善": "可留意", "中性": "觀察", "偏弱": "觀察", "弱勢": "觀察"},
    "鈍化": {"強勢": "等回調", "改善": "觀察", "中性": "觀察", "偏弱": "遠觀", "弱勢": "遠觀"},
    "整理": {"強勢": "不追高", "改善": "觀察", "中性": "觀察", "偏弱": "遠觀", "弱勢": "遠觀"},
    "轉弱": {"強勢": "暫回避", "改善": "暫觀察", "中性": "暫觀察", "偏弱": "暫回避", "弱勢": "遠觀"},
}


def short_status(day_rel, rel5):
    if day_rel is None or rel5 is None:
        return "整理"
    if day_rel >= ST["turn_strong"]["day_rel_min"] and rel5 >= ST["turn_strong"]["rel5_min"]:
        return "轉強"
    if day_rel >= ST["rotate_in"]["day_rel_min"] and rel5 >= ST["rotate_in"]["rel5_min"]:
        return "輪入"
    if day_rel <= ST["fade"]["day_rel_max"] and rel5 >= ST["fade"]["rel5_min"]:
        return "鈍化"
    if rel5 <= ST["turn_weak"]["rel5_max"] and day_rel <= ST["turn_weak"]["day_rel_max"]:
        return "轉弱"
    return "整理"


def mid_status(rel20):
    if rel20 is None:
        return "中性"
    if rel20 >= MT["strong_min"]:
        return "強勢"
    if rel20 >= MT["improve_min"]:
        return "改善"
    if rel20 > -0.015:
        return "中性"
    if rel20 > -0.05:
        return "偏弱"
    return "弱勢"


def action_status(short, mid):
    return ACTION_RULES.get(short, {}).get(mid, "觀察")


def rel_rows(items, prices, spy, windows=(1, 5, 20, 60)):
    """給定 [(ticker, name)]，算出單日／5／20／60 日相對 SPY 與短期、動作。"""
    ser = spy.get("ser") or {}
    ds = spy.get("dates") or []
    if not ds:
        return []
    base = {}
    for n in windows:
        if len(ds) > n:
            d0, d1 = ds[-(n + 1)], ds[-1]
            r = spy["ser"].get(d1, 0) / spy["ser"].get(d0, 1) - 1
            base[n] = r
    out = []
    for t, name in items:
        p = prices.get(t)
        if not p or not p[0]:
            continue
        s = p[0]
        m = {}
        for n in windows:
            if n in base and len(ds) > n:
                d0, d1 = ds[-(n + 1)], ds[-1]
                if d0 in s and d1 in s and s[d0]:
                    m[n] = s[d1] / s[d0] - 1 - base[n]
        if 1 not in m or 20 not in m:
            continue
        short = short_status(m.get(1), m.get(5))
        mid = mid_status(m.get(20))
        out.append({"t": t, "n": name,
                    "day": m.get(1), "rel5": m.get(5), "rel20": m.get(20),
                    "rel60": m.get(60), "short": short, "mid": mid,
                    "act": action_status(short, mid)})
    out.sort(key=lambda r: -(r["rel20"] or -9))
    return out


# ---------------------------------------------------------------- 小工具
def esc(x):
    return html.escape(str(x)) if x is not None else ""


def pct(v, d=2):
    return "n/a" if v is None else f"{v*100:+.{d}f}%"


def bp(v, d=2):
    """內部以 bp 儲存（100bp = 1%），輸出統一換成百分比。"""
    return "n/a" if v is None else f"{v/100:+.{d}f}%"


def cls(v):
    if v is None:
        return "mut"
    return "up" if v > 0 else ("down" if v < 0 else "mut")


HERE = os.path.dirname(os.path.abspath(__file__))
THEME_CFG = os.path.join(os.path.dirname(HERE), "config", "themes.json")


def theme_list():
    try:
        with open(THEME_CFG, encoding="utf-8") as f:
            return json.load(f).get("themes") or []
    except (OSError, ValueError):
        return []


def sec(title, inner, note="", extra_head=""):
    head = f'<div class="sec-head"><h2>{esc(title)}</h2>' + (
        f'<span class="note">{note}</span>' if note else "") + extra_head + "</div>"
    return f"<section>{head}{inner}</section>"


def scroll_table(headers, rows, min_width=""):
    style = f' style="min-width:{min_width}"' if min_width else ""
    th = "".join(f"<th>{h}</th>" for h in headers)
    return (f'<div class="tbl-scroll"><div class="rank-scroll">'
            f'<table{style}><thead><tr>{th}</tr></thead><tbody>{rows}</tbody></table>'
            f"</div></div>")


def flat_table(headers, rows):
    th = "".join(f"<th>{h}</th>" for h in headers)
    return (f'<div class="tbl-scroll"><table class="flat"><thead><tr>{th}</tr></thead>'
            f"<tbody>{rows}</tbody></table></div>")


# ---------------------------------------------------------------- 走勢資料
def _aligned(sym, dates, prices, bars):
    """把某檔的 OHLC 對齊到全域交易日；缺資料的日子沿用前一根收盤（不畫假振幅）。"""
    ser = (prices.get(sym) or ({},))[0]
    bb = bars.get(sym) or {}
    o, h, l, c, v = [], [], [], [], []
    prev = None
    for d in dates:
        bar = bb.get(d)
        if bar:
            o.append(round(bar[0], 2)); h.append(round(bar[1], 2))
            l.append(round(bar[2], 2)); c.append(round(bar[3], 2))
            v.append(int((bar[4] or 0) / 1000))
            prev = bar[3]
        elif d in ser and ser[d]:
            px = round(ser[d], 2)
            o.append(px); h.append(px); l.append(px); c.append(px); v.append(0)
            prev = px
        elif prev is not None:
            px = round(prev, 2)
            o.append(px); h.append(px); l.append(px); c.append(px); v.append(0)
        else:
            o.append(None); h.append(None); l.append(None); c.append(None); v.append(0)
    # 前置空值去掉
    while c and c[0] is None:
        for a in (o, h, l, c, v):
            a.pop(0)
    if not c:
        return None
    ma = []
    run = 0.0
    for i, px in enumerate(c):
        run += px or 0
        if i >= MA_LONG:
            run -= c[i - MA_LONG] or 0
        ma.append(round(run / MA_LONG, 2) if i >= MA_LONG - 1 else None)
    n = min(CHART_DAYS, len(c))
    return {"d0": CHART_DAYS - n, "o": o[-n:], "h": h[-n:], "l": l[-n:],
            "c": c[-n:], "v": v[-n:], "ma": ma[-n:]}


def build_payload(attr, flow, pers, mom, outdir, syms):
    prices = load_price_cache(os.path.join(outdir, ".price_cache.json"))
    bars = price_bars()
    dates = sorted((prices.get("SPY") or ({},))[0]) or sorted(
        {d for p in prices.values() for d in p[0]})
    labels = [d.strftime("%m-%d") for d in dates[-CHART_DAYS:]]

    w20 = (attr.get("windows") or {}).get("20") or {}
    secs20 = w20.get("sectors", [])

    # 核心板塊明細 + 主題板塊明細（單日／5／20／60 日相對）
    spy_proxy = {"ser": (prices.get("SPY") or ({},))[0], "dates": dates}
    core_rows = rel_rows([(s["ticker"], s["name"]) for s in secs20], prices, spy_proxy)
    th_items = [(t["ticker"], t["name"]) for t in theme_list()]
    theme_rows = rel_rows(th_items, prices, spy_proxy)
    for r in core_rows + theme_rows:
        syms.add(r["t"])
    for r in theme_rows:
        EXTRA_NAMES.setdefault(r["t"], r["n"])

    # 動能表：把類別裡會用到的股票補進 K 線集合（上限 130 檔）
    mom_cats = (mom or {}).get("cats") or {}
    extra_order = [r["ticker"] for r in (mom or {}).get("top", [])]
    for key in ("cat1", "cat2", "cat3", "cat4"):
        extra_order += [r["ticker"] for r in mom_cats.get(key, [])]
    seen = set()
    kept = []
    for t in extra_order:
        if t in seen:
            continue
        seen.add(t)
        kept.append(t)
    for t in kept[:130]:
        syms.add(t)

    candles, names, sector_of = {}, {}, {}
    for s in sorted(syms):
        cd = _aligned(s, dates, prices, bars)
        if cd:
            candles[s] = cd
        names[s] = EXTRA_NAMES.get(s, s)
    # 名稱與板塊：從 L1/L5 的資料補
    for wn in ("5", "20", "60"):
        for s in ((attr.get("windows") or {}).get(wn) or {}).get("sectors", []):
            names[s["ticker"]] = s["name"]
            sector_of[s["ticker"]] = s["name"]
            for c in (s.get("top3") or []) + (s.get("bottom2") or []):
                names.setdefault(c["ticker"], c.get("name") or c["ticker"])
    for r in (mom or {}).get("top", []) + (mom or {}).get("watchlist", []):
        names[r["ticker"]] = (r.get("name") or r["ticker"]).title()
        sector_of.setdefault(r["ticker"], r.get("sector") or "")
    for r in (flow or {}).get("rows", []):
        names.setdefault(r["ticker"], r["name"])
        sector_of.setdefault(r["ticker"], r["name"])

    hbar_rows = [{"name": s["name"], "v": round(s["excess_bp"], 1), "t": s["ticker"]}
                 for s in sorted(secs20, key=lambda s: -s["excess_bp"])]
    secs60 = (attr.get("windows") or {}).get("60", {}).get("sectors") or []
    hbar60 = [{"name": s["name"], "v": round(s["excess_bp"], 1), "t": s["ticker"]}
              for s in sorted(secs60, key=lambda s: -s["excess_bp"])]
    theme_bar = [{"name": r["n"], "v": round((r["rel20"] or 0) * 10000, 1), "t": r["t"]}
                 for r in theme_rows]

    sp = attr.get("strength_path") or {}
    series, legend = [], []
    order = [s["ticker"] for s in secs20]
    strong = order[:2]
    weak = order[-2:] if len(order) >= 2 else []
    p_dates = []
    for i, t in enumerate(order):
        pts = sp.get(t) or []
        if not pts:
            continue
        vals = [round(p["rel"], 4) for p in pts]
        if not p_dates:
            p_dates = [p["date"][5:] for p in pts]
        hi = 1 if (strong and t == strong[0]) else \
            2 if (len(strong) > 1 and t == strong[1]) else \
            3 if (weak and t == weak[0]) else \
            4 if (len(weak) > 1 and t == weak[1]) else 0
        series.append({"n": names.get(t, t), "v": vals, "hi": hi})
        if hi:
            legend.append({"n": names.get(t, t), "v": vals[-1],
                           "c": ["", "@accent", "@blue", "@weak1", "@weak2"][hi]})

    scatter = []
    if flow and flow.get("rows"):
        s_map = {s["ticker"]: s for s in secs20}
        for r in flow["rows"]:
            s = s_map.get(r["ticker"])
            if s and r.get("flow_20d_pct_aum") is not None:
                scatter.append({"n": s["name"], "x": round(r["flow_20d_pct_aum"] * 100, 3),
                                "y": round(s["excess_bp"], 1)})

    mom_data = {
        "counts": (mom or {}).get("counts") or {},
        "cats": mom_cats,
        "labels": (mom or {}).get("labels") or [],
        "eligible": (mom or {}).get("eligible", 0),
        "universe": (mom or {}).get("universe", 0),
    }

    return {"dates": labels, "candles": candles, "names": names, "sectorOf": sector_of,
            "hbar": hbar_rows, "hbar60": hbar60, "themeBar": theme_bar,
            "coreRows": core_rows, "themeRows": theme_rows, "mom": mom_data,
            "paths": {"dates": p_dates, "series": series, "legend": legend},
            "scatter": scatter}


def payload_script(payload):
    blob = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'<script type="application/json" id="payload">{blob}</script>'


# ---------------------------------------------------------------- 區塊
def header(title, as_of, mode, subtitle):
    nav = ('<nav class="report-nav">'
           + '<a class="%s" href="daily-%s.html">日報</a>' % ("on" if mode == "日報" else "", esc(as_of))
           + '<a class="%s" href="weekly-%s.html">週報</a>' % ("on" if mode == "週報" else "", esc(as_of))
           + "</nav>")
    return f"""
<header>
  <div class="head-row">
    <div class="title-block">
      <h1>{esc(title)}</h1>
      <div class="subtitle">{subtitle}</div>
      {nav}
    </div>
    <div class="seal" aria-hidden="true">輪動</div>
  </div>
  <div class="head-rule" aria-hidden="true"></div>
  <div class="toolbar">
    <label class="theme-pick" title="主題：黑夜／暗金／霓虹／白日">
      <select id="theme-sel" aria-label="選擇主題">
        <option value="dark">☾ 黑夜</option>
        <option value="gold">✦ 暗金</option>
        <option value="neon">⚡ 霓虹</option>
        <option value="light">☀ 白日</option>
      </select>
    </label>
    <span class="sub">表格任一行、貢獻 chip、板塊代碼都可點開走勢圖（K 線 + MA200 + 量）</span>
    <span class="spacer"></span>
    <span class="sub">資料截止 {esc(as_of)}</span>
  </div>
</header>"""


def summary_block(spy, attr, flow, pers, mode="daily"):
    win = 60 if mode == "weekly" else 20
    wtxt = f"{win} 日"
    w20 = (attr.get("windows") or {}).get(str(win), {})
    secs = sorted(w20.get("sectors", []), key=lambda s: -s["excess_bp"])
    if not secs:
        return ""
    top, bot = secs[0], secs[-1]
    vals = sorted(s["excess_bp"] for s in secs)
    med = vals[len(vals) // 2]

    bullets = [
        f"{wtxt}超額最高為 <b>{esc(top['name'])}</b>（{bp(top['excess_bp'])}），廣度 "
        f"{top['breadth_pct']:.0f}%"
        + (f"，第一大貢獻 {esc(top['top3'][0]['ticker'])} {bp(top['top3'][0]['contrib_bp'])}。"
           if top.get("top3") else "。"),
        f"最低為 <b>{esc(bot['name'])}</b>（{bp(bot['excess_bp'])}），廣度 {bot['breadth_pct']:.0f}%。",
    ]
    eq = [s for s in secs if (s.get("equal_weight") or {}).get("spread_bp") is not None]
    if eq:
        e = max(eq, key=lambda s: s["equal_weight"]["spread_bp"])
        if e["equal_weight"]["spread_bp"] > 60:
            bullets.append(f"<b>{esc(e['name'])}</b> 等權重跑贏市值加權（價差 "
                           f"{bp(e['equal_weight']['spread_bp'])}），壓抑指數的是少數權重股，不是全面下跌。")
        e2 = min(eq, key=lambda s: s["equal_weight"]["spread_bp"])
        if e2["equal_weight"]["spread_bp"] < -60:
            bullets.append(f"<b>{esc(e2['name'])}</b> 反向（價差 {bp(e2['equal_weight']['spread_bp'])}），"
                           "龍頭撐住指數、多數成分更弱。")
    if flow and flow.get("rows"):
        f = max(flow["rows"], key=lambda r: r["flow_20d"] or 0)
        g = min(flow["rows"], key=lambda r: r["flow_20d"] or 0)
        bullets.append(f"20 日資金流：<b>{esc(f['name'])}</b> {fmt_money(f['flow_20d'])}、"
                       f"<b>{esc(g['name'])}</b> {fmt_money(g['flow_20d'])}。")
    full = []  # pers 缺失時也要有定義（L4 失敗的降級路徑）
    if pers:
        div = [r for r in pers["sectors"]
               if (r.get("quadrant") or {}).get("tag") in ("漲＋流出", "跌＋流入")]
        if div:
            seg = "、".join(f"{esc(r['name'])}（{r['quadrant']['tag']}）" for r in div[:4])
            bullets.append(f"價格與資金背離：{seg}。背離比同向更需要解釋。")
        full = [r for r in pers["sectors"] if r["consistency"].endswith("全正")]
    bullets.extend(rotation_bullets(attr))
    if full:
        bullets.append("各窗口全正：" + "、".join(esc(r["name"]) for r in full)
                       + "，屬於結構性而非單日現象。")

    infl = max(flow["rows"], key=lambda r: r["flow_20d"] or 0) if flow and flow.get("rows") else None
    outl = min(flow["rows"], key=lambda r: r["flow_20d"] or 0) if flow and flow.get("rows") else None
    stats = [
        (("標普 500 本週", pct(spy.get(5)), "5 個交易日", spy.get(5)) if mode == "weekly"
         else ("標普 500 當日", pct(spy.get(1)), "1 個交易日", spy.get(1))),
        ("標普 500 近 20 日", pct(spy.get(20)), "20 個交易日", spy.get(20)),
        ("板塊超額中位數", f"{bp(med)}", f"{wtxt}、相對 SPY", med),
        ("最強板塊", top["name"], f"{bp(top['excess_bp'])}", top["excess_bp"]),
        ("最弱板塊", bot["name"], f"{bp(bot['excess_bp'])}", bot["excess_bp"]),
    ]
    if infl:
        stats.append(("20 日最大淨流入", infl["ticker"], fmt_money(infl["flow_20d"]), 1))
    if outl:
        stats.append(("20 日最大淨流出", outl["ticker"], fmt_money(outl["flow_20d"]), -1))
    cells = "".join(
        f'<div class="stat"><div class="k">{esc(k)}</div>'
        f'<div class="v {cls(sign)}">{esc(v)}</div><div class="n">{esc(n)}</div></div>'
        for k, v, n, sign in stats)
    lis = "".join(f"<li>{b}</li>" for b in bullets)
    return (f'<div class="summary-card"><div class="headline">'
            f'<span class="mut">規則生成摘要，只描述排序與背離，不含預測。</span></div>'
            f'<div class="stat-row">{cells}</div><ul>{lis}</ul></div>')


GROUPS = [("防禦", ["XLP", "XLV", "XLU"]),
          ("週期", ["XLB", "XLI", "XLY"]),
          ("成長", ["XLK", "XLC"]),
          ("利率敏感", ["XLF", "XLRE"])]


def rotation_bullets(attr, limit=3):
    """比較 20 日與 60 日排名，找出大類內部的資金換手。"""
    w = attr.get("windows") or {}

    def ranks(n):
        secs = (w.get(str(n)) or {}).get("sectors") or []
        order = sorted(secs, key=lambda x: -x["excess_bp"])
        return {x["ticker"]: (i + 1, x) for i, x in enumerate(order)}

    r20, r60 = ranks(20), ranks(60)
    out = []
    for gname, members in GROUPS:
        ms = [t for t in members if t in r20 and t in r60]
        if len(ms) < 2:
            continue
        l20 = min(ms, key=lambda t: r20[t][0])
        l60 = min(ms, key=lambda t: r60[t][0])
        if l20 != l60:
            out.append(f"<b>{gname}</b>內部換手：20 日由 {esc(r20[l20][1]['name'])} 領先"
                       f"（第 {r20[l20][0]}），{esc(r20[l60][1]['name'])} 退到第 {r20[l60][0]}；"
                       f"60 日仍是 {esc(r60[l60][1]['name'])} 第 {r60[l60][0]}、"
                       f"{esc(r60[l20][1]['name'])} 第 {r60[l20][0]}。")
        else:
            mv = max(ms, key=lambda t: abs(r20[t][0] - r60[t][0]))
            if abs(r20[mv][0] - r60[mv][0]) >= 3:
                a, b = r60[mv][0], r20[mv][0]
                nm = esc(r20[mv][1]["name"])
                lead = esc(r20[l20][1]["name"])
                if b < a:
                    if mv == l20:
                        out.append(f"<b>{gname}</b>內部換手：{nm} 由 60 日第 {a} 升上"
                                   f" 20 日第 {b}，成為組內最強。")
                    else:
                        out.append(f"<b>{gname}</b>內部換手：{nm} 由 60 日第 {a} 升到"
                                   f" 20 日第 {b}，逼近 {lead}（第 {r20[l20][0]}）。")
                else:
                    out.append(f"<b>{gname}</b>內部換手：{nm} 由 60 日第 {a} 退到"
                               f" 20 日第 {b}，改由 {lead} 帶頭"
                               f"（20 日第 {r20[l20][0]}、60 日第 {r60[l20][0]}）。")
    return out[:limit]


def macro_strip(u, outdir, syms):
    mac = (u.get("macros") or {})
    if not mac:
        return ""
    items = mac.items() if isinstance(mac, dict) else [(m.get("ticker"), m.get("label")) for m in mac]
    prices = load_price_cache(os.path.join(outdir, ".price_cache.json"))
    spy20 = None
    spy_ser = (prices.get("SPY") or ({},))[0]
    if spy_ser:
        d0, d1 = trading_window(sorted(spy_ser), 20)
        if d0:
            spy20 = ret_between(spy_ser, d0, d1)
    rows = []
    for t, label in items:
        if not t:
            continue
        syms.add(t)
        EXTRA_NAMES[t] = label or t
        ser = (prices.get(t) or ({},))[0]
        if not ser:
            continue
        ds = sorted(ser)
        r5 = r20 = None
        d0, d1 = trading_window(ds, 5)
        if d0:
            r5 = ret_between(ser, d0, d1)
        d0, d1 = trading_window(ds, 20)
        if d0:
            r20 = ret_between(ser, d0, d1)
        rel = (r20 - spy20) if (r20 is not None and spy20 is not None) else None
        rows.append(f'<tr data-sym="{esc(t)}"><td class="name">{esc(label)}</td>'
                    f'<td class="mut">{esc(t)}</td>'
                    f'<td class="{cls(r5)}">{pct(r5)}</td>'
                    f'<td class="{cls(r20)}">{pct(r20)}</td>'
                    f'<td class="{cls(rel)}">{pct(rel)}</td></tr>')
    if not rows:
        return ""
    body = flat_table(["資產", "代碼", "5 日（絕對）", "20 日（絕對）", "20 日 vs SPY"],
                      "".join(rows))
    return body + ('<div class="sub">前三欄是<b>絕對報酬</b>（該資產自己的漲跌），'
                   '最後一欄才是相對 SPY 的差額。判斷避險與否看絕對方向，'
                   '判斷資金偏好才看相對。QQQ 為大型科技（納指 100）；'
                   'IBIT 為比特幣現貨 ETF，用來代理比特幣（Nasdaq 沒有加密貨幣行情）。</div>')


def chart_block():
    return ('<div class="chart-scroll"><div id="chart-hbar"></div></div>'
            '<div class="sub">橫條為 20 日相對 SPY 超額（%），<span data-legend-cols>琥珀為正、淺灰為負</span>；'
            '點任一橫條、或右側歸因表的板塊列，都可開該檔 ETF 走勢圖。</div>')


def paths_block(attr, note=True):
    out = '<div class="chart-scroll"><div id="chart-paths"></div></div>'
    if note:
        out += ('<div class="sub">最強兩檔（琥珀）與最弱兩檔（藍）上色，其餘為灰線；'
                '縱軸是相對 SPY 的累積比值換成百分比。線走 ETF 本身價格，'
                '下方 Σw 歸因表走成分股加權，追蹤差大的板塊（如 XLK）幅度會有落差，方向一致。</div>')
    return out


def attribution_table(attr, n, syms):
    w = (attr.get("windows") or {}).get(str(n)) or {}
    secs = w.get("sectors", [])
    if not secs:
        return '<p class="sub">此窗口無資料</p>'
    maxabs = max(abs(s["excess_bp"]) for s in secs) or 1
    rows = []
    for s in secs:
        t1 = (s.get("top3") or [None])[0]
        eq = s.get("equal_weight") or {}
        spread = eq.get("spread_bp")
        syms.add(s["ticker"])
        warn = ' <span class="tag c">追蹤差大</span>' if s.get("tracking_warn") else ""
        w_pct = min(100, abs(s["excess_bp"]) / maxabs * 100)
        rows.append(
            f'<tr data-sym="{esc(s["ticker"])}">'
            f'<td class="name">{esc(s["name"])} <span class="mut">{esc(s["ticker"])}</span>{warn}</td>'
            f'<td class="{cls(s["excess_bp"])}">{bp(s["excess_bp"])}</td>'
            f'<td><span class="rankbar" style="width:{w_pct*0.9:.0f}px;'
            f'background:{("var(--accent)" if s["excess_bp"] >= 0 else "var(--down)")};opacity:.7"></span></td>'
            f'<td>{s["breadth_pct"]:.0f}%</td>'
            f'<td>{s["effective_n"] if s["effective_n"] else "n/a"}</td>'
            f'<td class="left">{esc(t1["ticker"]) + " " + bp(t1["contrib_bp"]) if t1 else "n/a"}</td>'
            f'<td>{("%.0f%%" % s["top1_share_pct"]) if s.get("top1_share_pct") else "n/a"}</td>'
            f'<td class="{cls(spread)}">{bp(spread) if spread is not None else "n/a"}</td>'
            f'<td class="mut">{s["coverage_pct"]:.1f}%</td></tr>')
    head = (f'<div class="sub">窗口 {esc(w.get("start"))} → {esc(w.get("end"))}，'
            f'{w.get("trading_days")} 個交易日，SPY {pct(w.get("spy_ret"))}</div>')
    table = scroll_table(["板塊", "超額", "", "廣度", "有效檔數", "第一大貢獻", "佔正貢獻", "等權價差", "覆蓋"],
                         "".join(rows), min_width="900px")
    return head + table + ('<div class="sub">超額＝Σ wᵢ(rᵢ−r_SPY)；廣度＝超前 SPY 的成分權重佔比；'
                           '有效檔數＝貢獻分布的等效檔數（越小越集中）；等權價差＝RSP 對 XL，正代表上漲面較廣。</div>')


def contributions_detail(attr, n, syms, top_k=3):
    w = (attr.get("windows") or {}).get(str(n)) or {}
    secs = w.get("sectors", [])
    if not secs:
        return ""
    rows = []
    for s in secs:
        chips = "　".join(
            f'<span class="chip {"pos" if c["contrib_bp"] > 0 else ""}" data-sym="{esc(c["ticker"])}">'
            f'{esc(c["ticker"])} {bp(c["contrib_bp"])}</span>' for c in (s.get("top3") or [])[:top_k])
        lows = "　".join(
            f'<span class="chip" data-sym="{esc(c["ticker"])}">▼{esc(c["ticker"])} {bp(c["contrib_bp"])}</span>'
            for c in (s.get("bottom2") or [])[:2] if c["contrib_bp"] < 0)
        rows.append(f'<tr><td class="name">{esc(s["name"])}</td>'
                    f'<td class="left">{chips}</td><td class="left">{lows or "<span class=mut>—</span>"}</td></tr>')
    return scroll_table(["板塊", "前三大正貢獻", "最大拖累"], "".join(rows), min_width="760px")


def flow_table(flow, syms, key="flow_20d", label="20 日"):
    if not flow or not flow.get("rows"):
        return '<p class="sub">資金流資料不可用</p>'
    suffix = "5d" if key == "flow_5d" else "20d"
    pct_key, z_key = f"flow_{suffix}_pct_aum", f"flow_{suffix}_z"
    rows_sorted = sorted(flow["rows"],
                         key=lambda r: (r.get(key) is None, -(r.get(key) or 0)))
    maxabs = max(abs(r.get(key) or 0) for r in rows_sorted) or 1
    rows = []
    for r in rows_sorted:
        v, z, p, st = r.get(key), r.get(z_key), r.get(pct_key), r.get("flow_streak")
        syms.add(r["ticker"])
        rows.append(
            f'<tr data-sym="{esc(r["ticker"])}"><td class="name">{esc(r["name"])} '
            f'<span class="mut">{esc(r["ticker"])}</span></td>'
            f'<td class="{cls(v)}">{fmt_money(v)}</td>'
            f'<td><span class="rankbar" style="width:{abs(v or 0)/maxabs*90:.0f}px;'
            f'background:{("var(--bar-pos)" if (v or 0) >= 0 else "var(--bar-neg)")};opacity:.7"></span></td>'
            f'<td>{(("%+.2f%%") % (p*100)) if p is not None else "n/a"}</td>'
            f'<td class="{cls(z)}">{("%+.2f" % z) if z is not None else "n/a"}</td>'
            f'<td class="mut">{("%+d" % st) if st is not None else "n/a"}</td></tr>')
    return scroll_table(["板塊", f"{label}淨申贖", "", "佔 AUM", f"z{label.split()[0]}", "連續天數"],
                        "".join(rows)) + (
        '<div class="sub">淨申贖＝Δ份額 × NAV，來源 SSGA navhist（T+1）。佔 AUM 與 z 值同口徑；'
        '連續天數正＝連續淨流入、負＝連續淨流出。</div>')


def persistence_table(pers):
    if not pers:
        return '<p class="sub">延續性資料不可用</p>'
    rows = []
    for r in pers["sectors"]:
        w = r.get("windows", {})
        cells = "".join(f'<td class="{cls((w.get(str(n)) or {}).get("excess_bp"))}">'
                        f'{bp((w.get(str(n)) or {}).get("excess_bp"))}</td>' for n in (5, 20, 60))
        tag = "a" if r["consistency"].endswith("全正") else (
            "c" if r["consistency"].endswith("全負") else "")
        chg = r.get("ex20_change_bp")
        q = r.get("quadrant") or {}
        qcls = "b" if q.get("tag") in ("漲＋流入", "跌＋流入") else ""
        rows.append(
            f'<tr><td class="name">{esc(r["name"])}</td>{cells}'
            f'<td><span class="tag {tag}">{esc(r["consistency"])}</span></td>'
            f'<td class="{cls(chg)}">{bp(chg) if chg is not None else "n/a"}</td>'
            f'<td><span class="tag {qcls}">{esc(q.get("tag", "n/a"))}</span></td></tr>')
    return scroll_table(["板塊", "5 日", "20 日", "60 日", "一致性", "20 日排名動能", "價格 × 資金"],
                        "".join(rows)) + (
        '<div class="sub">一致性＝5/20/60 日超額同向程度；排名動能＝20 日超額相對 5 個交易日的變化；'
        '四象限：漲＋流入＝資金追價、漲＋流出＝獲利了結、跌＋流入＝越跌越買、跌＋流出＝撤離。</div>')


def momentum_block(mom):
    if not mom or not mom.get("top"):
        return '<p class="sub">動能資料不可用</p>'
    tabs = [("cat1", "類別1 · 底部反轉"), ("cat2", "類別2 · 底部反轉"),
            ("cat3", "類別3 · 超強勢"), ("cat4", "類別4 · 貼近200日線"),
            ("full", "完整排名")]
    btns = ""
    for i, (k, label) in enumerate(tabs):
        act = " class='active'" if i == 0 else ""
        btns += (f'<button type="button" data-cat="{k}"{act}>'
                 f'{esc(label)}<b data-count="{k}"></b></button>')
    head = ('<div class="mom-bar"><div class="range-toggle" id="mom-tabs">' + btns + "</div>"
            '<div class="sector-filter"><label for="mom-sector">板塊篩選</label>'
            '<select id="mom-sector"><option value="">全部</option></select></div></div>')
    table = ('<div class="tbl-scroll"><div class="rank-scroll">'
             '<table style="min-width:880px"><thead><tr><th>#</th><th>代碼</th><th>名稱</th>'
             '<th>板塊</th><th>總 Rank</th><th>20R</th><th>60R</th><th>120R</th>'
             '<th>距 200 日</th><th>量能比</th></tr></thead><tbody id="mom-body"></tbody>'
             '</table></div></div>')
    note = (f'<div class="sub" id="mom-note">候選 {mom.get("eligible", 0)}／{mom.get("universe", 0)} 檔'
            '（核心板塊成分股 + 主題 ETF 前 10 大持倉）。總 Rank ＝ 0.2×20R ＋ 0.4×60R ＋ 0.4×120R，'
            'R 為相對 SPY 超額的全池百分位（1–99）。類別1：20R、60R 在 75–89 且 120R<80；'
            '類別2：20R、60R ≥90 且 120R<80；類別3：總 Rank ≥90；'
            '類別4：站上 SMA200、距離 ≤20%、SMA200 上彎。板塊標籤以主題優先，'
            '所以「中概互聯網」「水資源」這類題材會直接出現在篩選裡。</div>')
    return head + table + note


def board_panels():
    def panel(key, title, col):
        return ('<div class="panel"><h3>' + title +
                f'<span class="cnt" id="cnt-{key}"></span></h3>'
                '<div class="tbl-scroll"><div class="rank-scroll">'
                f'<table style="min-width:620px"><thead><tr><th>{col}</th><th>單日相對</th><th>5 日相對</th>'
                '<th>20 日相對</th><th>短期</th><th>動作</th></tr></thead>'
                f'<tbody id="tbl-{key}"></tbody></table></div></div></div>')

    return ('<h3>板塊明細（核心／主題）</h3>'
            + panel("core", "核心板塊明細", "板塊")
            + panel("theme", "主題板塊明細", "主題")
            + '<div class="sub">單日／5／20 日為相對 SPY 的報酬差；'
            '短期＝轉強／輪入／鈍化／轉弱／整理，動作依「短期 × 中期」查表（可留意、等回調、'
            '不追高、觀察、遠觀、暫回避）。點任一列可開該檔 ETF 的走勢圖。</div>')


def watchlist_table(mom, syms):
    if not mom or not mom.get("watchlist"):
        return '<p class="sub">本次沒有符合條件的標的</p>'
    rows = []
    for r in mom["watchlist"]:
        syms.add(r["ticker"])
        def _tag(k, v):
            m = re.match(r"^(C\d+)", k)
            short = m.group(1) if m else esc(k[:3])
            return f'<span class="tag {"a" if v else "c"}" title="{esc(k)}">{short}</span> '

        cond = "".join(_tag(k, v) for k, v in r["cond"].items())
        rows.append(
            f'<tr data-sym="{esc(r["ticker"])}"><td class="name">{esc(r["ticker"])}</td>'
            f'<td class="left">{esc((r["name"] or "")[:22])}</td>'
            f'<td class="mut">{esc(r["sector"])}</td>'
            f'<td class="left">{r["score"]}/4　{cond}</td>'
            f'<td>{("%+.1f%%" % r["dist200_pct"]) if r["dist200_pct"] is not None else "n/a"}</td>'
            f'<td class="mut">{("%+.2f%%" % r["sma200_slope"]) if r["sma200_slope"] is not None else "n/a"}</td>'
            f'<td class="{cls(r["rs_delta_pp"])}">'
            f'{("%+.1f%%" % r["rs_delta_pp"]) if r["rs_delta_pp"] is not None else "n/a"}</td></tr>')
    return scroll_table(["代碼", "名稱", "板塊", "符合", "距 200 日線", "均線斜率", "相對轉強"],
                        "".join(rows), min_width="780px") + (
        f'<div class="sub">本次符合條件 {mom.get("watchlist_total", len(mom["watchlist"]))} 檔，'
        '依符合數與貼近 200 日線程度排序取前 25。C1 距 200 日線 0–15%；C2 200 日均線 20 日斜率為正；'
        'C3 波動收縮（近 10 日 vs 前 20 日 ≤0.8）；C4 20 日相對超額比 10 日前改善。符合 ≥3 項入列。'
        '這是「還沒漲完但結構先好」的清單，不是買進建議。</div>')


def method_block(attr, flow, spy):
    src = (attr.get("meta") or {}).get("price_sources", {})
    if isinstance(src, dict) and src:
        src_txt = "、".join(f"{k} {v} 檔" for k, v in sorted(src.items(), key=lambda x: -x[1]))
    else:
        src_txt = esc(src) if src else "n/a"
    pb = (attr.get("meta") or {}).get("price_basis") or {}
    bc = pb.get("counts") or {}
    if bc:
        bits = []
        if bc.get("close"):
            bits.append(f"Nasdaq 未調整收盤 {bc['close']} 檔")
        if bc.get("adjclose"):
            bits.append(f"Yahoo 調整後收盤 {bc['adjclose']} 檔")
        basis_txt = "、".join(bits) or "n/a"
        if pb.get("mixed"):
            basis_txt += ("；<b>本次兩種基準混用</b>，除息落在窗口內的檔（多為 XLE／XLU／XLP／XLRE 等高息板塊）"
                          "會少計股息，超額被系統性低估，方向是「高息板塊偏弱」")
        basis_line = f"<li>價格基準：{basis_txt}。</li>"
    else:
        basis_line = ""
    return sec("來源與方法", f"""
<div class="note">
<b>計算口徑</b>
<ul>
<li>板塊超額 = Σ wᵢ × (rᵢ − r_SPY) × 10000，wᵢ 只在有價成分內歸一化（缺價不計入分母）。</li>
<li>等權價差 = (r_RSP − r_XL) × 10000，同窗口、同價格源。</li>
<li>資金流 =（當期份額 − 前一期份額）× 當期 NAV；z20 為近 20 日累計佔比相對過去 252 日同長窗口的標準分。252 日內是滾動窗口、彼此重疊，z 值天然偏保守，只看相對大小、不要當顯著性檢定。</li>
<li>延續性＝5/20/60 日超額同向數；價格×資金四象限以 20 日為準。</li>
<li>走勢圖為日 K（開高低收＋成交量）與 200 日均線，資料源同下；未調整股息。</li>
</ul>
<b>資料源</b>
<ul>
<li>持股與權重：SSGA holdings-daily（每日更新，含 Weight）。本次共
{esc((attr.get('meta') or {}).get('constituents', 'n/a'))} 檔去重成分股。</li>
<li>價格：Nasdaq historical API 為主（未調整收盤）；失敗時退回 Yahoo chart API（調整後收盤）。
本次來源分佈 {src_txt}。</li>
{basis_line}
<li>ETF 份額與 NAV：SSGA navhist，T+1。</li>
</ul>
<b>已知偏差</b>
<ul>
<li>權重是當日快照套用整個窗口。急漲急跌的成分股權重會漂移，20 日窗口實測誤差多在 ±0.35%，
少數板塊（如科技）可達 1.5% 以上；60 日窗口偏差更大，僅供方向參考。</li>
<li>Nasdaq 價格未調整股息，高股息板塊（公用事業、必需消費、房地產）與 SPY 本身會有小幅低估。</li>
<li>通訊服務的等權對照 RSPC 規模過小（約 5,500 萬美元、23 檔持股），價差訊號不可靠。</li>
<li>追蹤差超過 0.45% 的板塊以「追蹤差大」標記，該列數值請保守使用。</li>
</ul>
</div>""")


# ---------------------------------------------------------------- 組裝
def page(title, as_of, mode, parts, payload):
    gen = datetime.now(HKT).strftime("%Y-%m-%d %H:%M")
    sub = (f'基準日 <b>{esc(as_of)}</b> · 生成於 {esc(gen)} HKT · '
           f'L1 貢獻歸因 / L2 資金流 / L4 延續性 / L5 個股動能 · '
           f'口徑：相對 SPY 超額')
    head = (f"<!DOCTYPE html><html lang='zh-Hant' data-theme='dark'><head><meta charset='utf-8'>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>{esc(title)} {esc(as_of)}</title><style>{CSS}</style></head><body><div class='wrap'>")
    body = (header(title, as_of, mode, sub) + "".join(parts)
            + f"<footer>本報告由自動化流程產生，資料截止 {esc(as_of)}。"
              "所有數值可從同目錄的 JSON 重算；報告不含投資建議。</footer>")
    modal = ("<div class='modal-mask' id='candle'><div class='modal'>"
            "<div class='modal-head'><b id='cd-name'>—</b>"
            "<span class='meta' id='cd-meta'></span>"
            "<span class='meta' id='cd-sector'></span>"
            "<span class='range-toggle' data-target='cd'>"
            "<button type='button' data-bars='63'>3M</button>"
            "<button type='button' data-bars='126'>6M</button>"
            "<button type='button' data-bars='250' class='active'>1Y</button></span>"
            "<button class='modal-close' type='button' onclick='closeCandle()'>✕</button></div>"
            "<div id='cd-chart'></div><div class='cd-readout' id='cd-readout'>—</div>"
            "</div></div>")
    tail = modal + payload_script(payload) + f"<script>{JS}</script></body></html>"
    return head + body + tail


def build_daily(outdir, attr, flow, pers, mom, spy, u):
    syms = {"SPY"}
    as_of = attr.get("as_of")
    parts = [summary_block(spy, attr, flow, pers, "daily")]
    parts.append(sec("大類資產", macro_strip(u, outdir, syms), "跨資產對照"))
    parts.append(sec("板塊相對強弱", "<h3>核心板塊 · 20 日超額（相對 SPY）</h3>" + chart_block()
                     + "<h3>主題板塊 · 20 日相對強弱</h3>"
                     + '<div class="chart-scroll"><div id="chart-theme"></div></div>'
                     + "<h3>60 日超額排行（核心板塊）</h3>"
                     '<div class="chart-scroll"><div id="chart-hbar60"></div></div>'
                     '<div class="sub">同一批板塊的 60 日相對 SPY 超額，'
                     '和上面 20 日並排看「短線動能 vs 中期結構」是否同向。</div>',
                     "先看方向，再看幅度"))
    parts.append(sec("板塊明細", board_panels(), "核心 11 個 + 主題 25 個"))
    parts.append(sec("20 日超額與歸因", attribution_table(attr, 20, syms) + "<h3>誰在貢獻</h3>"
                     + contributions_detail(attr, 20, syms)))
    parts.append(sec("5 日短線位置", attribution_table(attr, 5, syms)))
    parts.append(sec("資金流：錢是不是真的進去",
                     flow_table(flow, syms) + "<h3>資金流 × 超額</h3>"
                     + '<div class="chart-scroll"><div id="chart-scatter"></div></div>'
                     + '<div class="sub">橫軸＝20 日淨申贖／AUM（右為流入）；'
                       '縱軸＝20 日超額（上為跑贏）。右上＝漲＋流入（資金追價）、'
                       '左上＝漲＋流出（獲利了結）、右下＝跌＋流入（越跌越買）、'
                       '左下＝跌＋流出（撤離）。</div>'))
    parts.append(sec("延續性：這是形成中還是走完", persistence_table(pers)))
    parts.append(sec("強勢股動量排名", momentum_block(mom), "20R／60R／120R 百分位"))
    parts.append(sec("突破前 Watchlist", watchlist_table(mom, syms), "四條件符合 ≥3 項"))
    parts.append(method_block(attr, flow, spy))
    payload = build_payload(attr, flow, pers, mom, outdir, syms)
    return page("美股板塊輪動日報", as_of, "日報", parts, payload)


def build_weekly(outdir, attr, flow, pers, mom, spy, u):
    syms = {"SPY"}
    as_of = attr.get("as_of")
    w5 = (attr.get("windows") or {}).get("5", {})
    w20 = (attr.get("windows") or {}).get("20", {})
    s5 = {s["ticker"]: s for s in w5.get("sectors", [])}
    s20 = {s["ticker"]: s for s in w20.get("sectors", [])}
    ranks20 = {t: i + 1 for i, t in enumerate(sorted(s20, key=lambda k: -s20[k]["excess_bp"]))}

    parts = [summary_block(spy, attr, flow, pers, "weekly")]
    parts.append(sec("大類資產", macro_strip(u, outdir, syms), "跨資產對照"))
    parts.append(sec("60 日結構位置", '<div class="chart-scroll">'
                     '<div id="chart-hbar60"></div></div>'
                     + '<div class="sub">60 日相對 SPY 超額；點橫條可開該檔 ETF 走勢圖。</div>'
                     + attribution_table(attr, 60, syms),
                     "中期結構比一週排名更慢、也更固執"))
    parts.append(sec("主題板塊", "<h3>主題板塊 · 20 日相對強弱</h3>"
                     + '<div class="chart-scroll"><div id="chart-theme"></div></div>'
                     + board_panels(), "題材比核心板塊更早反應"))

    rows = []
    for i, t in enumerate(sorted(s5, key=lambda k: -s5[k]["excess_bp"]), 1):
        a, b = s5[t], s20.get(t)
        syms.add(t)
        db = (a["breadth_pct"] - b["breadth_pct"]) if b else None
        spr = (a.get("equal_weight") or {}).get("spread_bp")
        rows.append(
            f'<tr data-sym="{esc(t)}"><td class="mut">{i}</td>'
            f'<td class="name">{esc(a["name"])} <span class="mut">({ranks20.get(t, "-")})</span></td>'
            f'<td class="{cls(a["excess_bp"])}">{bp(a["excess_bp"])}</td>'
            f'<td class="{cls((b or {}).get("excess_bp"))}">{bp((b or {}).get("excess_bp"))}</td>'
            f'<td>{a["breadth_pct"]:.0f}%</td><td>{(b or {}).get("breadth_pct", 0):.0f}%</td>'
            f'<td class="{cls(db)}">{("%+.0f%%" % db) if db is not None else "n/a"}</td>'
            f'<td class="{cls(spr)}">{bp(spr)}</td></tr>')
    parts.append(sec("一週排名變遷", f'<div class="sub">窗口 {esc(w5.get("start"))} → '
                     f'{esc(w5.get("end"))}，SPY {pct(w5.get("spy_ret"))}；括號內為 20 日排名。</div>'
                     + scroll_table(["名次", "板塊", "5 日超額", "20 日超額", "5 日廣度",
                                     "20 日廣度", "廣度變化", "等權價差(5日)"], "".join(rows),
                                    min_width="880px")
                     + '<div class="sub">廣度變化＝5 日廣度減 20 日廣度，正值代表上漲面正在擴散。</div>'))

    parts.append(sec("一週資金流", flow_table(flow, syms, key="flow_5d", label="5 日")))
    parts.append(sec("20 日資金流（同期對照）",
                     flow_table(flow, syms, key="flow_20d", label="20 日")
                     + '<h3>資金流 × 超額</h3>'
                     + '<div class="chart-scroll"><div id="chart-scatter"></div></div>'))

    div_html = ""
    if pers:
        div = [r for r in pers["sectors"]
               if (r.get("quadrant") or {}).get("tag") in ("漲＋流出", "跌＋流入")]
        if div:
            lis = "".join(
                f'<li><b>{esc(r["name"])}</b>：{esc(r["quadrant"]["tag"])}，20 日超額 '
                f'{bp((r["windows"].get("20") or {}).get("excess_bp"))}、淨申贖 '
                f'{fmt_money(r["quadrant"]["flow_20d"])}。{esc(r["quadrant"]["meaning"])}</li>'
                for r in div)
            div_html = (f'<div class="warn"><b>價格與資金背離</b><ul>{lis}</ul>'
                        '背離代表「價格已經反映」與「資金正在配置」指向不同方向，後續看哪一邊先修正。</div>')
    parts.append(sec("延續性與背離", persistence_table(pers) + div_html))
    parts.append(sec("強勢股動量排名", momentum_block(mom), "20R／60R／120R 百分位"))
    parts.append(sec("突破前 Watchlist", watchlist_table(mom, syms), "四條件符合 ≥3 項"))
    parts.append(method_block(attr, flow, spy))
    payload = build_payload(attr, flow, pers, mom, outdir, syms)
    return page("美股板塊輪動週報", as_of, "週報", parts, payload)


def load(outdir):
    def rd(name):
        p = os.path.join(outdir, name)
        if not os.path.exists(p):
            return None
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (ValueError, OSError):
            return None
    return rd("attribution.json"), rd("etf_flow.json"), rd("persistence.json"), rd("momentum.json")


def spy_returns(outdir):
    prices = load_price_cache(os.path.join(outdir, ".price_cache.json"))
    if "SPY" not in prices:
        return {}
    ser = prices["SPY"][0]
    dates = sorted(ser)
    out = {}
    for n in (1, 5, 20, 60):
        d0, d1 = trading_window(dates, n)
        if d0:
            out[n] = ret_between(ser, d0, d1)
    out["as_of"] = dates[-1].isoformat() if dates else None
    return out


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    rdir = os.path.join(outdir, "reports")
    os.makedirs(rdir, exist_ok=True)
    attr, flow, pers, mom = load(outdir)
    if not attr:
        print("ERROR: 缺少 attribution.json，請先跑 L1")
        return 1
    u = load_universe()
    spy = spy_returns(outdir)
    as_of = attr.get("as_of") or "unknown"

    dpath = os.path.join(rdir, f"daily-{as_of}.html")
    with open(dpath, "w", encoding="utf-8") as f:
        f.write(build_daily(outdir, attr, flow, pers, mom, spy, u))
    wpath = os.path.join(rdir, f"weekly-{as_of}.html")
    with open(wpath, "w", encoding="utf-8") as f:
        f.write(build_weekly(outdir, attr, flow, pers, mom, spy, u))
    for p in (dpath, wpath):
        print(f"  寫入 {p}  {os.path.getsize(p)/1024:.0f} KB")
    print(f"[report] as_of={as_of} 完成")
    return 0


if __name__ == "__main__":
    sys.exit(main())