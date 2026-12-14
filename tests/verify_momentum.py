"""tests/verify_momentum.py — 第 5 引擎（動量回調買點）與動量層的自測。

沒有「原倉」可比，所以分兩段：
  A) 人造 K 線的單元斷言：把每一條規則（波段序、0.382–0.618 帶、不破波段起點、縮量、風報）
     一條一條「只破壞它」，看是否只有那一條會擋下來。
  B) 真資料不變式：用 site/data/klines 快取重放，檢查每一筆上榜 hit 的欄位與 marks 自洽。
  C) 動量層（combine 那側的純函式）：百分位排名、加權 Rank、cat1–cat4 歸屬。
用法：python tests/verify_momentum.py [--site <site目錄>]（缺省用 config 的樣本目錄）
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
os.chdir(REPO)

from core import momentum_lib as ml  # noqa: E402
import scanners.momentum as MO  # noqa: E402

CFG = dict(MO.__dict__)  # 只是佔位，實際參數用下面 DEFAULTS


def defaults() -> dict:
    from core import hermes_core as hc
    return dict(hc.load_config("config/scan_config.yaml")["scanners"]["momentum"])


# ---------------------------------------------------------------- A) 人造幀
def frame(closes, vols=None, start="2025-01-02") -> pd.DataFrame:
    """把收盤序列變成 OHLCV（每天 tiny range），日期用交易日常量。"""
    n = len(closes)
    idx = pd.bdate_range(start=start, periods=n)
    c = np.asarray(closes, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * 1.006
    l = np.minimum(o, c) * 0.994
    v = np.asarray(vols if vols is not None else [1_000_000] * n, dtype=float)
    return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}, index=idx)


def base_uptrend(n: int = 200, p0: float = 100.0, per_day: float = 0.18) -> list:
    """前 200 根：平穩小漲（讓 SMA200 存在且斜率>0、ATR 小）。"""
    out, p = [], p0
    for i in range(n):
        p *= (1.0 + per_day / 100.0)
        out.append(round(p, 3))
    return out


def scenario(wave2: bool = True, third_wave: bool = False, deep_break: bool = False,
             shallow_pb: bool = False, deep_pb: bool = False, no_shrink: bool = False,
             far_from_high: bool = False) -> pd.DataFrame:
    """造一個「兩段上漲＋末端回調」的標準案例，開關只破壞一條規則。"""
    px = base_uptrend(200)
    vols = [1_000_000] * len(px)
    w1_low = px[-1]
    for i in range(1, 21):                       # 第 1 上漲波段 +21%
        px.append(round(px[-1] * 1.0095, 3))
        vols.append(1_600_000)
    w1_high = px[-1]
    for i in range(1, 9):                        # 第 1 回檔 -4.3%
        px.append(round(px[-1] * 0.9945, 3))
        vols.append(900_000)
    w2_low = px[-1]
    if wave2:
        for i in range(1, 21):                   # 第 2 上漲波段 +21%
            px.append(round(px[-1] * 1.0095, 3))
            vols.append(1_700_000)
    w2_high = px[-1]
    # 末端回調：目標回撤 ≈ 0.5（波段低=前一個 pivot 低點）
    base_low = w2_low if wave2 else w1_low
    span = w2_high - base_low
    if deep_break:
        target = base_low - span * 0.08          # 跌破波段起點
    elif shallow_pb:
        target = w2_high - span * 0.15           # 回撤 0.15（太淺）
    elif deep_pb:
        target = w2_high - span * 0.80           # 回撤 0.80（太深）
    else:
        target = w2_high - span * 0.382          # 回撤 0.382（合格帶内）
    nb = 10
    step = (w2_high - target) / nb
    for i in range(nb):
        px.append(round(px[-1] - step, 3))
        vols.append(1_700_000 if no_shrink else 700_000)
    if third_wave:                               # 再加一個上漲波段 → 第 3 波段
        for i in range(1, 21):
            px.append(round(px[-1] * 1.0066, 3))
            vols.append(1_800_000)
        for i in range(10):
            px.append(round(px[-1] * 0.9945, 3))
            vols.append(700_000)
    if far_from_high:                            # 最後再跌一段，距 120 日高點遠超過門檻
        for i in range(40):
            px.append(round(px[-1] * 0.9945, 3))
            vols.append(700_000)
    return frame(px, vols)


def check_units(problems: list, stats: dict):
    cfg = defaults()
    # 基准案例必須上榜
    got = MO.scan_symbol("MTEST", scenario(), cfg, None)
    stats["base"] = [g["detail"]["wave_no"] for g in got]
    if len(got) != 1:
        problems.append(f"M-A1 標準兩波段回調案例未上榜（實得 {len(got)}）")
    else:
        d = got[0]["detail"]
        if d["wave_no"] > cfg.get("max_advance_waves", 2):
            problems.append(f"M-A2 wave_no {d['wave_no']} 超上限")
        if not (0.382 - 0.02 <= d["retrace_ratio"] <= 0.618 + 0.02):
            problems.append(f"M-A3 標準案例回撤 {d['retrace_ratio']} 不在帶內")
        if got[0]["levels"]["stop"] >= got[0]["levels"]["trigger"]:
            problems.append("M-A4 止損不低於觸發")

    for tag, kw in (("第三波段", dict(third_wave=True)),
                    ("跌破波段起點", dict(deep_break=True)),
                    ("回撤太淺", dict(shallow_pb=True)),
                    ("回撤太深", dict(deep_pb=True)),
                    ("回調沒縮量", dict(no_shrink=True)),
                    ("距高點太遠", dict(far_from_high=True))):
        got2 = MO.scan_symbol("MTEST", scenario(**kw), cfg, None)
        stats[f"kill_{tag}"] = len(got2)
        if got2:
            problems.append(f"M-A5「{tag}」應該被擋，實得 {len(got2)} 筆 "
                            f"(wave {got2[0]['detail'].get('wave_no')}, "
                            f"retrace {got2[0]['detail'].get('retrace_ratio')}, "
                            f"vol {got2[0]['detail'].get('vol_ratio')})")

    # wave_position 的方向性：上漲鏈數多、下跌鏈數 1
    d = scenario()
    up = ml.wave_position(d, direction="long")
    dn = ml.wave_position(d, direction="short")
    stats["wave_pos"] = {"long": up["wave_no"], "short": dn["wave_no"]}
    if up["wave_no"] < 2:
        problems.append(f"M-A6 兩波段案例的做多波段序应 ≥2，實得 {up['wave_no']}")
    # 空頭在同一個上漲走勢里不該數出 2 個下跌波段
    if dn["wave_no"] > up["wave_no"]:
        problems.append(f"M-A7 方向搞反：空頭序 {dn['wave_no']} > 多頭序 {up['wave_no']}")

    # 完全平盤：不該有信號也不該 crash
    flat = frame([100.0 + (i % 3) * 0.05 for i in range(260)])
    stats["flat"] = len(MO.scan_symbol("MFLAT", flat, cfg, None))
    if stats["flat"]:
        problems.append("M-A8 平盤走出信號（折線門檻失效？）")


# ---------------------------------------------------------------- C) 動量層純函式
def check_rank_units(problems: list, stats: dict):
    vals = {f"S{i}": float(i) for i in range(101)}          # 0..100
    pr = ml.percentile_ranks(vals)
    stats["rank_edges"] = {"min": pr["S0"], "max": pr["S100"], "mid": pr["S50"]}
    if pr["S100"] != 100 or pr["S0"] != 1:
        problems.append(f"M-C1 百分位邊界異常 {pr['S0']}/{pr['S100']}")
    if pr["S50"] != 50:
        problems.append(f"M-C2 中位百分位 {pr['S50']} != 50")
    if ml.percentile_ranks({"A": None, "B": 1.0}) != {"B": 100}:
        problems.append("M-C3 None 應不参与排名")
    r = ml.composite_rank(80, 90, 95)
    if abs(r - (0.2 * 80 + 0.4 * 90 + 0.4 * 95)) > 1e-9:
        problems.append(f"M-C4 Rank 加權 {r} 不等於 0.2/0.4/0.4 加權")
    cat = [
        (ml.momentum_category(80, 80, 70), "cat1"),
        (ml.momentum_category(95, 92, 70), "cat2"),
        (ml.momentum_category(95, 95, 95), "cat3"),
        # cat4 不是獨立類別：先要進 cat1/cat2/cat3，才會被標成貼近 SMA200 的那批
        (ml.momentum_category(10, 10, 10, dist_sma200=2.0, sma200_slope=0.1), None),
        (ml.momentum_category(10, 10, 10, dist_sma200=-2.0, sma200_slope=0.1), None),
        (ml.momentum_category(95, 95, 95, dist_sma200=1.5, sma200_slope=0.2), "cat3"),
    ]
    stats["cats"] = [c[0] for c in cat]
    for got, want in cat:
        if got != want:
            problems.append(f"M-C5 類別歸屬 {got} != {want}")
    # rel_to_benchmark：個股 +10%、SPY +4% → rel ≈ +6
    own = frame([100.0, 101.0, 102.0, 103.0, 110.0])
    spy = frame([400.0, 401.0, 402.0, 403.0, 416.0])
    rel = ml.rel_to_benchmark(own, spy)
    stats["rel"] = rel
    if set(rel.keys()) != {"rel20", "rel60", "rel120"}:
        problems.append(f"M-C6 rel 欄位不對 {sorted(rel.keys())}")
    if not all(rel[k] is None for k in rel):
        problems.append(f"M-C7 樣本不足時 rel 必須全是 None，實得 {rel}")
    rel2 = ml.rel_to_benchmark(
        frame([100.0] * 130 + [100.0 * (1 + 0.003 * i) for i in range(1, 71)]),
        frame([400.0] * 130 + [400.0 * (1 + 0.001 * i) for i in range(1, 71)]))
    stats["rel_enough"] = rel2
    r20, r60, r120 = rel2.get("rel20"), rel2.get("rel60"), rel2.get("rel120")
    if None in (r20, r60, r120) or not (0 < r20 < r60 < r120 < 60):
        problems.append(f"M-C8 對基準超額報酬不合邏輯（個股漲得比基準快，應單調遞增）{rel2}")


# ---------------------------------------------------------------- B) 真資料不變式
def check_live(site: str, problems: list, stats: dict):
    if not os.path.isdir(os.path.join(site, "data", "klines")):
        stats["live"] = "缺 site 快取，跳過"
        return
    from core import hermes_core as hc
    sys.path.insert(0, os.path.join(REPO, "tools"))
    from replay_from_site import load_site_klines
    cfg = defaults()
    kls = load_site_klines(site)
    n = sig = 0
    for sym in sorted(kls):
        df = hc.slice_period(kls[sym]["df"], cfg.get("period", "2y"))
        if len(df) < MO.MIN_BARS:
            continue
        n += 1
        for h in (MO.scan_symbol(sym, df, cfg, None) or []):
            sig += 1
            d = h["detail"]
            mx = int(cfg.get("max_advance_waves", 2))
            if d["wave_no"] > mx:
                problems.append(f"{sym}: wave_no {d['wave_no']} > {mx}")
            tol = float(cfg.get("fib_tol_pct", 2.0)) / 100.0
            if not (cfg["fib_lo"] - tol <= d["retrace_ratio"] <= cfg["fib_hi"] + tol):
                problems.append(f"{sym}: retrace {d['retrace_ratio']} 不在帶內")
            if d["pullback_low"] < d["wave_low"] - 1e-9:
                problems.append(f"{sym}: 回調低 {d['pullback_low']} 跌破波段低 {d['wave_low']}")
            if d["vol_ratio"] > cfg["vol_shrink_max"] + 1e-9:
                problems.append(f"{sym}: vol_ratio {d['vol_ratio']} 未縮量")
            if d["risk_reward"] < cfg["rr_min"] - 1e-9:
                problems.append(f"{sym}: RR {d['risk_reward']} 不足")
            if not (d["stop"] < d["trigger"] < d["target"]):
                problems.append(f"{sym}: stop/trigger/target 排序異常 {d['stop']}/{d['trigger']}/{d['target']}")
            if d["dist_to_high_pct"] < -float(cfg["near_high_max_pct"]) - 1e-9:
                problems.append(f"{sym}: 距 120 日高 {d['dist_to_high_pct']}% 太遠")
            if d["sma200_slope"] <= 0:
                problems.append(f"{sym}: SMA200 斜率 {d['sma200_slope']} 未朝上")
            marks = h["marks"]
            types = {m["type"] for m in marks}
            for need in ("path", "rect", "hline", "point"):
                if need not in types:
                    problems.append(f"{sym}: marks 缺 {need}（圖層會少東西）")
            kl_dates = {hc.date_str(x) for x in kls[sym]["df"].index}
            for m in marks:
                for key in ("d", "d1", "d2"):
                    v = m.get(key)
                    if v and v not in kl_dates:
                        problems.append(f"{sym}: mark {m.get('role')} 的日期 {v} 不在 K 線裡")
    stats["live"] = {"symbols": n, "signals": sig}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=os.path.join("..", "_scratch", "ci46814669257", "site"))
    a = ap.parse_args()
    problems: list = []
    stats: dict = {}
    check_units(problems, stats)
    check_rank_units(problems, stats)
    check_live(a.site, problems, stats)
    print("=" * 70)
    print("A 單元:", {k: v for k, v in stats.items() if not k.startswith("live")})
    print("B 真資料:", stats.get("live"))
    print("=" * 70)
    if problems:
        print(f"[FAIL] {len(problems)} 項：")
        for p in problems:
            print("  -", p)
        return 1
    print("[PASS] 動量引擎規則逐條可證（人造幀）、真資料不變式與 marks 自洽、"
          "排名/Rank/cat1-4 純函式正確")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
