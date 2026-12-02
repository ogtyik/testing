# make_fake_site.py — 生成看板自測用小假數據（integration 時會被真數據覆蓋）
import json, math, os, random
from datetime import date, timedelta

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DD = os.path.join(ROOT, "site", "data")
os.makedirs(os.path.join(DD, "klines"), exist_ok=True)

def bars(sym, n=300, seed=1):
    random.seed(seed)
    px, out = 100.0, {"symbol": sym, "dates": [], "o": [], "h": [], "l": [], "c": [], "v": [], "ma200": []}
    d = date(2026, 11, 27) - timedelta(days=int(n * 1.45))
    closes = []
    for i in range(n):
        while d.weekday() >= 5:
            d += timedelta(days=1)
        o = px * (1 + random.uniform(-0.012, 0.012))
        c = o * (1 + random.uniform(-0.02, 0.022))
        h = max(o, c) * (1 + random.uniform(0, 0.01))
        l = min(o, c) * (1 - random.uniform(0, 0.01))
        out["dates"].append(d.strftime("%Y-%m-%d"))
        out["o"].append(round(o, 2)); out["h"].append(round(h, 2))
        out["l"].append(round(l, 2)); out["c"].append(round(c, 2))
        out["v"].append(random.randint(2_000_000, 30_000_000))
        closes.append(c)
        out["ma200"].append(round(sum(closes[-200:]) / min(200, len(closes)), 2) if i >= 60 else None)
        px = c
        d += timedelta(days=1)
    return out

def hit(sym, sc, pat, marks, lv, det, score, sig, days):
    return {"symbol": sym, "scanner": sc, "pattern": pat, "direction": "做多",
            "score": score, "event_date": sig, "confirm_date": sig, "trigger_date": sig,
            "pullback_date": sig, "price": 101.0, "levels": lv, "marks": marks,
            "band": "50m_plus", "avg_20d_dollar_volume": 80_000_000, "detail": det,
            "id": f"{sc}-001-{sym}", "rank": 1, "days_since": days}

k1 = bars("FAKE"); k2 = bars("TEST"); k3 = bars("DEMO", seed=3); k4 = bars("MOMX", seed=7)
for k in (k1, k2, k3, k4):
    with open(os.path.join(DD, "klines", k["symbol"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(k, f, ensure_ascii=False, separators=(",", ":"))
dts = k1["dates"]
hits = [
    hit("FAKE", "fake_breakout", "假突破确认", [
        {"type": "point", "d": dts[-80], "p": 118.0, "label": "頂1", "color": "structure"},
        {"type": "point", "d": dts[-20], "p": 119.0, "label": "頂2", "color": "structure"},
        {"type": "path", "pts": [[dts[-80], 118.0], [dts[-20], 119.0]], "label": "雙頂連線", "color": "resist"},
        {"type": "rect", "d1": dts[-80], "d2": dts[-20], "p1": 117.0, "p2": 119.5, "label": "阻力區", "color": "resist"},
        {"type": "hline", "p": 117.0, "d1": dts[-20], "label": "跌回水準", "color": "resist"},
        {"type": "hline", "p": 115.5, "d1": dts[-20], "label": "0.618", "color": "fib", "dash": True},
        {"type": "vline", "d": dts[-3], "label": "確認日", "color": "note"},
    ], {"zone_low": 117.0, "zone_high": 119.5, "fib618": 115.5}, {"logic": "假突破標記自測", "zone": "原阻力區 117.00-119.50"}, 93.5, dts[-3], 3),
    hit("TEST", "pullback", "破底翻回踩提醒", [
        {"type": "rect", "d1": dts[-120], "d2": dts[-40], "p1": 96.0, "p2": 100.0, "label": "雙底區", "color": "structure"},
        {"type": "hline", "p": 98.5, "d1": dts[-40], "label": "chip_mid", "color": "support"},
        {"type": "point", "d": dts[-3], "p": 99.0, "label": "回踩觸發", "color": "trigger", "shape": "buy"},
    ], {"zone_low": 96.0, "zone_high": 100.0, "fib618": 102.3, "stop": 95.0, "chip_mid": 98.5,
        "targets": [{"price": 106.0, "label": "目標618延伸"}]},
     {"logic": "回踩chip_mid", "hit_levels": "chip_mid+fib618", "hit_confluence": 2, "risk_flags": "R10_回调阴线实体偏大"}, 107.0, dts[-3], 3),
    hit("DEMO", "vcp", "VCP", [
        {"type": "rect", "d1": dts[-90], "d2": dts[-70], "p1": 104.0, "p2": 112.0, "label": "收縮1 12.7%", "color": "structure"},
        {"type": "rect", "d1": dts[-55], "d2": dts[-40], "p1": 106.5, "p2": 112.0, "label": "收縮2 9.5%", "color": "structure"},
        {"type": "rect", "d1": dts[-20], "d2": dts[-8], "p1": 109.0, "p2": 112.0, "label": "收縮3 3.5%", "color": "structure"},
        {"type": "hline", "p": 112.0, "d1": dts[-90], "label": "pivot", "color": "resist"},
        {"type": "vline", "d": dts[-2], "label": "突破", "color": "trigger"},
    ], {"pivot": 112.0}, {"contractions": [12.7, 9.5, 3.5], "contraction_count": 3, "stage": "剛突破",
       "feature_label": "3次收縮", "distance_to_pivot_pct": 0.4, "pivot_date": dts[-6]}, 156.9, dts[-2], 2),
    hit("MOMX", "momentum", "動量回調買點（第2波段）", [
        {"type": "path", "role": "wave_leg", "pts": [[dts[-60], 96.0], [dts[-25], 121.0]],
         "label": "第2波段 上漲 26.0%", "color": "structure"},
        {"type": "rect", "role": "pullback", "d1": dts[-25], "d2": dts[-6], "p1": 107.0, "p2": 121.0,
         "label": "回調 11.6%（回撤 0.500）", "color": "structure"},
        {"type": "hline", "role": "fib", "p": 106.7, "d1": dts[-25], "label": "0.618 回撤 106.70", "color": "fib"},
        {"type": "hline", "role": "trigger", "p": 120.5, "d1": dts[-10], "label": "觸發（回調高點）120.50", "color": "trigger"},
        {"type": "hline", "role": "stop", "p": 105.0, "d1": dts[-6], "label": "止損 105.00", "color": "stop"},
        {"type": "hline", "role": "target", "p": 136.3, "d1": dts[-25], "label": "目標 136.30", "color": "target"},
        {"type": "point", "role": "pullback_low", "d": dts[-6], "p": 107.0, "label": "回調低 107.00",
         "color": "structure", "shape": "dot"},
        {"type": "vline", "role": "note", "d": dts[-3],
         "label": "第2個上漲波段｜縮量 0.72×｜風報 1.42", "color": "note"},
    ], {"stop": 105.0, "trigger": 120.5, "target": 136.3, "fib618": 106.7,
        "wave_low": 96.0, "wave_high": 121.0, "sma200": 103.0},
     {"logic": "動量回調買點自測：第2波段、回撤 0.500 落在帶內、縮量 0.72×",
      "zone": "回調 11.6% 落在 0.382-0.618 帶", "wave_no": 2, "risk_reward": 1.42,
      "momentum": {"rank_pct": 91.4, "r20": 95, "r60": 92, "r120": 88, "momentum_category": "cat3"}},
     118.0, dts[-3], 3),
]
results = {"meta": {"generated_at_utc": "2026-11-29T00:00:00Z", "as_of_trade_date": dts[-1],
                    "run_stamp": "FAKE", "kline_symbols": 4},
           "summary": {"fake_breakout": {"label": "假突破／破底翻", "ranked_hits": 1},
                       "pullback": {"label": "破底翻回踩", "ranked_hits": 1},
                       "vcp": {"label": "VCP／杯柄", "ranked_hits": 1},
                       "momentum": {"label": "動量回調買點", "ranked_hits": 1},
                       # 空榜引擎也要在看板出現（否則看起來只有四個掃描器）
                       "head_shoulder": {"label": "雙頂雙底回調", "ranked_hits": 0}},
           "hits": hits}
with open(os.path.join(DD, "results.json"), "w", encoding="utf-8") as f:
    json.dump(results, f, ensure_ascii=False, separators=(",", ":"))
import shutil
shutil.copy(os.path.join(ROOT, "web", "index.html"), os.path.join(ROOT, "site", "index.html"))
shutil.copytree(os.path.join(ROOT, "web", "assets"), os.path.join(ROOT, "site", "assets"), dirs_exist_ok=True)
print("fake site ready:", dts[0], "->", dts[-1])
