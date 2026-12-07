"""tests/verify_vcp_short_mirror.py — VCP 做空鏡像（2026-12-05）自測（合成資料，免下載）。

覆盖：
  mirror_bars：OHLC 翻轉關係（Open/Close 取負、High=-Low、Low=-High）、Date/Volume/欄位不動
  _unmirror_vcp_row：鏡像幀輸出的全部價格欄位還原（取負／對調／日期语义），
    比率量（score）與位置日期（breakout/pullback）原樣保留，做空標記與標籤前綴
  scan_symbol 雙 hit 路徑（monkeypatch detect_best_pattern）：
    short_mirror=True → 做多＋做空各一條；False → 僅做多；direction 一律「做多/做空」字串
用法：python tests/verify_vcp_short_mirror.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

import scanners.vcp as V

FAILURES = []


def check(name: str, cond, extra=""):
    mark = "PASS" if cond else "FAIL"
    print(f"  [{mark}] {name}" + (f"｜got {extra}" if extra and not cond else ""))
    if not cond:
        FAILURES.append(name)


def close_enough(a, b, tol=1e-6):
    return a is not None and b is not None and abs(float(a) - float(b)) <= tol


# ---------------------------------------------------------------- mirror_bars

def test_mirror_bars():
    d = pd.DataFrame({
        "Open": [10.0, 11.0, 12.0, 13.0],
        "High": [11.0, 12.5, 13.0, 14.0],
        "Low": [9.5, 10.0, 11.5, 12.0],
        "Close": [10.5, 12.0, 12.5, 13.5],
        "Volume": [100.0, 200.0, 300.0, 400.0],
    }, index=pd.bdate_range("2026-01-05", periods=4))
    m = V.mirror_bars(d)
    check("mirror_bars：Open 取負", np.allclose(m["Open"], -d["Open"]))
    check("mirror_bars：Close 取負", np.allclose(m["Close"], -d["Close"]))
    check("mirror_bars：High = -原Low", np.allclose(m["High"], -d["Low"]))
    check("mirror_bars：Low = -原High", np.allclose(m["Low"], -d["High"]))
    check("mirror_bars：High ≥ Low（鏡像幀仍合法）", bool((m["High"] >= m["Low"]).all()))
    check("mirror_bars：Volume 不動", np.allclose(m["Volume"], d["Volume"]))
    check("mirror_bars：Date 不動", list(m.index) == list(d.index))
    check("mirror_bars：欄位集合相同", set(m.columns) == set(d.columns))


# ------------------------------------------------------- _unmirror_vcp_row

def fake_mirror_row():
    """鏡像幀（上下翻轉）上 detect 出來的列——價格皆為鏡像口徑（負值）。
    真實口徑：pivot 52、price 50、tight range 53–56、final base 52–57、
    前期上漲段＝真實前期下跌（30→90，日期 d1 低 d2 高）…"""
    return {
        "pattern": "VCP", "stage": "整理末端", "stage_label": "SL", "feature_label": "FL",
        "score": 95.0, "price": -50.0,
        "pivot": -52.0, "pivot_price_raw": -52.0, "fib618": -48.0,
        "left_rim_price": -60.0, "right_rim_price": -58.0,
        "cup_high_price": -45.0, "cup_low_price": -70.0,
        "handle_low_price": -55.0, "handle_high_price": -51.0,
        # 鏡像幀 tight range：low=-56（＝真實高 56）、high=-53（＝真實低 53）
        "tight_range_low": -56.0, "tight_range_high": -53.0,
        "final_base_low": -57.0, "final_base_high": -52.0,
        "final_base": {"high": -52.0, "low": -57.0, "start_date": "fb_s", "end_date": "fb_e"},
        # 鏡像幀的「前期上漲」＝真實前期下跌：low 日 d2（價 90）、high 日 d1（價 30）
        "prior_advance": {"low_date": "d2", "high_date": "d1", "low_price": -90.0,
                          "high_price": -30.0, "gain_pct": 200.0, "bars": 40, "gain_atr": 6.0},
        "prior_advance_low_date": "d2", "prior_advance_high_date": "d1", "prior_advance_pct": 200.0,
        "contractions_dated": [{
            "start_date": "c1", "end_date": "c2",
            "high_price": -40.0, "low_price": -65.0, "seg_high": -39.0, "seg_low": -66.0,
            "upleg": {"low_date": "u2", "high_date": "u1", "low_price": -65.0,
                      "high_price": -40.0, "gain_pct": 62.5, "gain_atr": 2.5},
            "fib618": {"level": -55.0, "leg_low": -65.0, "leg_high": -40.0},
        }],
        "contractions": [15.0],   # depth pct list（_build_marks 的收縮 label 要用）
        "last_contraction_low": -65.0,
        "avg_20d_dollar_volume_m": 30.0,
        "breakout_date": "2026-12-01", "last_pullback_date": "2026-11-20", "as_of_date": "2026-12-04",
    }


def test_unmirror():
    r = V._unmirror_vcp_row(fake_mirror_row())
    # 單價鍵：取負
    for k, want in [("price", 50.0), ("pivot", 52.0), ("pivot_price_raw", 52.0), ("fib618", 48.0),
                    ("left_rim_price", 60.0), ("right_rim_price", 58.0),
                    ("cup_high_price", 45.0), ("cup_low_price", 70.0),
                    ("handle_low_price", 55.0), ("handle_high_price", 51.0)]:
        check(f"unmirror {k} 取負 → {want}", close_enough(r[k], want), r[k])
    # 對調鍵：取負＋對調（鏡像 low=-56 → 真實 high=56；鏡像 high=-53 → 真實 low=53）
    check("unmirror tight_range_low/high 取負＋對調 → 53/56",
          close_enough(r["tight_range_low"], 53.0) and close_enough(r["tight_range_high"], 56.0),
          (r["tight_range_low"], r["tight_range_high"]))
    check("unmirror final_base_low/high（頂層）取負＋對調 → 52/57",
          close_enough(r["final_base_low"], 52.0) and close_enough(r["final_base_high"], 57.0),
          (r["final_base_low"], r["final_base_high"]))
    fb = r["final_base"]
    check("unmirror final_base dict high/low 對調取負 → 57/52",
          close_enough(fb["high"], 57.0) and close_enough(fb["low"], 52.0), (fb["high"], fb["low"]))
    check("unmirror final_base 日期不動", fb["start_date"] == "fb_s" and fb["end_date"] == "fb_e")
    pa = r["prior_advance"]
    check("unmirror prior_advance 日期對調（d1 低／d2 高）",
          pa["low_date"] == "d1" and pa["high_date"] == "d2", (pa["low_date"], pa["high_date"]))
    check("unmirror prior_advance 價格對調取負（30 低／90 高）",
          close_enough(pa["low_price"], 30.0) and close_enough(pa["high_price"], 90.0),
          (pa["low_price"], pa["high_price"]))
    check("unmirror prior_advance gain 取負", close_enough(pa["gain_pct"], -200.0) and close_enough(pa["gain_atr"], -6.0))
    check("unmirror 頂層 prior_advance 日期/pct 同步",
          r["prior_advance_low_date"] == "d1" and r["prior_advance_high_date"] == "d2"
          and close_enough(r["prior_advance_pct"], -200.0))
    c = r["contractions_dated"][0]
    check("unmirror 收縮段 high/low 對調取負 → 65/40",
          close_enough(c["high_price"], 65.0) and close_enough(c["low_price"], 40.0),
          (c["high_price"], c["low_price"]))
    check("unmirror 收縮段 seg_high/low 對調取負 → 66/39",
          close_enough(c["seg_high"], 66.0) and close_enough(c["seg_low"], 39.0),
          (c["seg_high"], c["seg_low"]))
    u = c["upleg"]
    check("unmirror upleg 日期對調＋價格對調取負＋gain 取負",
          u["low_date"] == "u1" and u["high_date"] == "u2"
          and close_enough(u["low_price"], 40.0) and close_enough(u["high_price"], 65.0)
          and close_enough(u["gain_pct"], -62.5) and close_enough(u["gain_atr"], -2.5))
    f = c["fib618"]
    check("unmirror fib618 level 取負＋leg 對調取負 → 55／40–65",
          close_enough(f["level"], 55.0) and close_enough(f["leg_low"], 40.0) and close_enough(f["leg_high"], 65.0),
          (f["level"], f["leg_low"], f["leg_high"]))
    check("unmirror last_contraction_low = 最後收縮段真實 low → 40",
          close_enough(r["last_contraction_low"], 40.0), r["last_contraction_low"])
    check("unmirror 位置日期不動（breakout/pullback/as_of）",
          r["breakout_date"] == "2026-12-01" and r["last_pullback_date"] == "2026-11-20"
          and r["as_of_date"] == "2026-12-04")
    check("unmirror score 原樣（比率量與方向無關）", close_enough(r["score"], 95.0))
    check("unmirror 標記 mirror_short + 標籤前綴",
          r["mirror_short"] is True and r["feature_label"] == "做空鏡像·FL"
          and r["stage_label"] == "做空鏡像·SL")


# ------------------------------------------------- scan_symbol 雙 hit 路徑

def fake_long_row():
    """多頭幀 detect 輸出（價格正值）——monkeypatch 用。"""
    row = fake_mirror_row()
    out = {}
    for k, v in row.items():
        if isinstance(v, dict):
            out[k] = dict(v)
        elif isinstance(v, list):
            out[k] = [dict(x) if isinstance(x, dict) else x for x in v]
        else:
            out[k] = v
    for k in V.MIRROR_PRICE_KEYS:
        if out.get(k) is not None:
            out[k] = -float(out[k])
    for a, b in V.MIRROR_SWAP_KEYS:
        if out.get(a) is not None and out.get(b) is not None:
            out[a], out[b] = -float(out[b]), -float(out[a])
    fb = out["final_base"]
    fb["high"], fb["low"] = -float(fb["low"]), -float(fb["high"])
    pa = out["prior_advance"]
    pa["low_date"], pa["high_date"] = pa["high_date"], pa["low_date"]
    pa["low_price"], pa["high_price"] = -float(pa["high_price"]), -float(pa["low_price"])
    pa["gain_pct"] = -float(pa["gain_pct"])
    pa["gain_atr"] = -float(pa["gain_atr"])
    out["prior_advance_low_date"], out["prior_advance_high_date"] = pa["high_date"], pa["low_date"]
    out["prior_advance_pct"] = -float(pa["gain_pct"])
    c = out["contractions_dated"][0]
    c["high_price"], c["low_price"] = -float(c["low_price"]), -float(c["high_price"])
    c["seg_high"], c["seg_low"] = -float(c["seg_low"]), -float(c["seg_high"])
    u = c["upleg"]
    u["low_date"], u["high_date"] = u["high_date"], u["low_date"]
    u["low_price"], u["high_price"] = -float(u["high_price"]), -float(u["low_price"])
    u["gain_pct"] = -float(u["gain_pct"])
    u["gain_atr"] = -float(u["gain_atr"])
    f = c["fib618"]
    f["level"] = -float(f["level"])
    f["leg_low"], f["leg_high"] = -float(f["leg_high"]), -float(f["leg_low"])
    out["last_contraction_low"] = c["low_price"]
    return out


def test_scan_symbol_dual_hit():
    df = pd.DataFrame({
        "Open": np.linspace(10, 12, 300), "High": np.linspace(10.5, 12.5, 300),
        "Low": np.linspace(9.5, 11.5, 300), "Close": np.linspace(10, 12, 300),
        "Volume": np.full(300, 1e6),
    }, index=pd.bdate_range("2025-01-02", periods=300))

    orig = V.detect_best_pattern
    calls = []

    def fake(symbol, d, *_a, **_kw):
        calls.append(len(d))
        # 真實行為：多頭幀 detect 回傳正值價格列；鏡像幀 detect 回傳負值（鏡像口徑）價格列
        return fake_long_row() if len(calls) == 1 else fake_mirror_row()

    V.detect_best_pattern = fake
    try:
        hits = V.scan_symbol("XYZ", df, cfg={"short_mirror": True})
        check("scan_symbol short_mirror=True → 2 條 hit", len(hits) == 2, len(hits))
        check("scan_symbol 兩條都跑過 detect（多頭幀＋鏡像幀）", len(calls) == 2, len(calls))
        dirs = [h["direction"] for h in hits]
        check("direction 集合＝{做多, 做空}", set(dirs) == {"做多", "做空"}, dirs)
        short_hits = [h for h in hits if h["direction"] == "做空"]
        long_hits = [h for h in hits if h["direction"] == "做多"]
        check("做空 hit：price 還原為真實口徑 50", short_hits and close_enough(short_hits[0]["price"], 50.0),
              short_hits[0]["price"] if short_hits else None)
        check("做空 hit：detail.mirror_short=True", short_hits and short_hits[0]["detail"].get("mirror_short") is True)
        check("做多 hit：price 原樣 50、無 mirror_short",
              long_hits and close_enough(long_hits[0]["price"], 50.0)
              and not long_hits[0]["detail"].get("mirror_short"))
        check("dedup key 欄位齊（scanner/symbol/direction/pattern/pullback_date）",
              all(h["scanner"] and h["symbol"] and h["pattern"] and h["pullback_date"] for h in hits))
        calls.clear()
        hits2 = V.scan_symbol("XYZ", df, cfg={"short_mirror": False})
        check("scan_symbol short_mirror=False → 僅 1 條做多", len(hits2) == 1 and hits2[0]["direction"] == "做多",
              len(hits2))
        check("short_mirror=False 不跑鏡像幀", len(calls) == 1, len(calls))
    finally:
        V.detect_best_pattern = orig


def main():
    print("== VCP 做空鏡像自測 ==")
    test_mirror_bars()
    test_unmirror()
    test_scan_symbol_dual_hit()
    print()
    if FAILURES:
        print(f"FAILED {len(FAILURES)} 項：{FAILURES}")
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()