"""tests/verify_bottom_base.py — 第 6 引擎（底部橫盤）的自測（合成資料，免下載）。

覆盖：
  ① 破底翻當日（最後一根 K＝收復日）
  ③ 剛突破盤整區（含「base 包絡把突破 K 框進去」的修正路徑——③ 用突破前箱 pre 判定）
  ② 中軸突破（含突破超過 recency 根仍站穩者）
  ④ 觀測中待突破（上緣壓力下方、收盤 < 20 天前）
  拒絕：跌幅 <70%、半山腰（現價在 5y 區間中上部）、無橫盤窗
  計分/水位/marks/dedup key（pullback_date＝base 起始日）健全性
用法：python tests/verify_bottom_base.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

import scanners.bottom_base as BB

FAILURES = []


def check(name: str, cond, extra=""):
    mark = "PASS" if cond else "FAIL"
    print(f"  [{mark}] {name}" + (f"｜{extra}" if extra and not cond else ""))
    if not cond:
        FAILURES.append(name)


def make_df(n=520, seed=7):
    """520 根日線：前 150 根從 100 跌到 25（−75%），其後緊湊橫盤 24.6–26.9。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2024-01-02", periods=n)
    close = np.zeros(n)
    drop_end = 150
    close[:drop_end] = np.linspace(100.0, 25.0, drop_end)
    base_part = close[drop_end:]
    m = len(base_part)
    osc = 25.75 + 1.15 * np.sin(np.arange(m) * 0.7) + rng.normal(0, 0.12, m)
    close[drop_end:] = np.clip(osc, 24.6, 26.9)
    high = close + rng.uniform(0.1, 0.2, n)
    low = close - rng.uniform(0.1, 0.2, n)
    high[:drop_end] = close[:drop_end] * 1.005
    low[:drop_end] = close[:drop_end] * 0.995
    open_ = np.concatenate([[close[0]], close[:-1]])
    vol = np.full(n, 1_000_000.0)
    return pd.DataFrame({"Date": dates, "Open": open_, "High": high, "Low": low,
                         "Close": close, "Volume": vol}).set_index("Date")


def scenario_breakout_3(df, bars_above=3):
    """最後 bars_above 根收盤越過橫盤上緣 → ③ 剛突破盤整區。"""
    d = df.copy()
    c = d["Close"].to_numpy().copy()
    h = d["High"].to_numpy().copy()
    l = d["Low"].to_numpy().copy()
    o = d["Open"].to_numpy().copy()
    zone_hi = h[150:-bars_above].max()      # 橫盤段（非跌勢段）的上緣 ≈27.1
    for i in range(len(c) - bars_above, len(c)):
        c[i] = zone_hi * 1.02 + (i - (len(c) - bars_above)) * 0.15
        h[i] = c[i] + 0.2
        l[i] = c[i] - 0.2
        o[i] = c[i] - 0.1 if i else c[i]
    d["Close"], d["High"], d["Low"], d["Open"] = c, h, l, o
    return d


def scenario_watch_4(df):
    """最後收盤貼著區間上緣下方、且 < 20 天前收盤 → ④ 觀測中待突破。"""
    d = df.copy()
    c = d["Close"].to_numpy().copy()
    h = d["High"].to_numpy().copy()
    l = d["Low"].to_numpy().copy()
    zone_hi = h[150:-25].max()
    for i in range(len(c) - 25, len(c)):
        c[i] = zone_hi - 0.15 - (25 - (len(c) - i)) * 0.005   # 上緣下方、微幅下滑
        h[i] = c[i] + 0.15
        l[i] = c[i] - 0.15
    d["Close"], d["High"], d["Low"] = c, h, l
    return d


def scenario_false_break_today(df):
    """最後兩根：跌破前低 → 收盤收復 → ① 破底翻當日。
    跌破幅度剛過 tolerance（0.2%），讓 seg_lo 附近的收盤觸碰數不被單根深跌獨占。"""
    d = df.copy()
    c = d["Close"].to_numpy().copy()
    h = d["High"].to_numpy().copy()
    l = d["Low"].to_numpy().copy()
    n = len(c)
    run_low = l[:n - 2].min()                # 盤整窗內前低 ≈24.4
    l[n - 2] = run_low - 0.06               # 跌破（< run_low×0.998）
    h[n - 2] = run_low + 0.02
    c[n - 2] = run_low - 0.02               # 當根收不回去（收復從下一根算）
    c[n - 1] = run_low + 0.45               # 收復 ≥ 前低 → ①
    h[n - 1] = run_low + 0.65
    l[n - 1] = run_low - 0.05
    d["Close"], d["High"], d["Low"] = c, h, l
    return d


def scenario_old_breakout_2(df, bars_above=10):
    """突破超過 recency 根仍站穩 → ② 中軸突破。"""
    return scenario_breakout_3(df, bars_above=bars_above)


def main():
    cfg = {"min_drop_from_high_pct": 70.0}
    print("== bottom_base 合成資料自測 ==")

    # ---- ③ 剛突破盤整區（3 根，recency=5 內）----
    d3 = scenario_breakout_3(make_df(), bars_above=3)
    hits = BB.scan_symbol("T3", d3, cfg)
    check("③ 剛突破盤整區：1 條 hit", len(hits) == 1, f"got {len(hits)}")
    if hits:
        h = hits[0]
        check("③ 狀態＝剛突破盤整區", h["stage"] == "剛突破盤整區", h["stage"])
        check("③ 方向＝做多", h["direction"] == "做多")
        check("③ pattern 前綴", h["pattern"].startswith("底部橫盤·"))
        check("③ pullback_date＝base 起始日（dedup key）", bool(h["pullback_date"]))
        check("③ streak 記錄", (h["detail"].get("breakout_streak_bars") or 0) >= 1)
        check("③ 分數 >0", h["score"] > 0, str(h["score"]))
        check("③ marks 有 base rect／中軸／止損／目標",
              any(m.get("role") == "base" for m in h["marks"]) and
              any(m.get("role") == "mid_axis" for m in h["marks"]) and
              any(m.get("role") == "stop" for m in h["marks"]) and
              any(m.get("role") == "target" for m in h["marks"]))
        check("③ levels 齊（support/resistance/mid/stop/target/hist_high）",
              all(k in h["levels"] for k in ("support", "resistance", "mid_axis", "stop", "target", "hist_high")))

    # ---- ② 中軸突破（突破 10 根，超過 recency=5）----
    d2 = scenario_old_breakout_2(make_df(), bars_above=10)
    hits2 = BB.scan_symbol("T2", d2, cfg)
    check("② 舊突破→中軸突破：1 條 hit", len(hits2) == 1, f"got {len(hits2)}")
    if hits2:
        check("② 狀態＝中軸突破", hits2[0]["stage"] == "中軸突破", hits2[0]["stage"])

    # ---- ④ 觀測中待突破 ----
    d4 = scenario_watch_4(make_df())
    hits4 = BB.scan_symbol("T4", d4, cfg)
    check("④ 觀測中待突破：1 條 hit", len(hits4) == 1, f"got {len(hits4)}")
    if hits4:
        check("④ 狀態＝觀測中待突破", hits4[0]["stage"] == "觀測中待突破", hits4[0]["stage"])

    # ---- ① 破底翻當日 ----
    d1 = scenario_false_break_today(make_df())
    hits1 = BB.scan_symbol("T1", d1, cfg)
    check("① 破底翻當日：1 條 hit", len(hits1) == 1, f"got {len(hits1)}")
    if hits1:
        check("① 狀態＝破底翻當日", hits1[0]["stage"] == "破底翻當日", hits1[0]["stage"])
        check("① false_breakout_bonus=True", hits1[0]["detail"]["false_breakout_bonus"] is True)

    # ---- 拒絕：跌幅 <70%（整條序列只從 100 跌到 80）----
    d_rej = make_df()
    c = d_rej["Close"].to_numpy().copy()
    c[:150] = np.linspace(100.0, 84.0, 150)
    c[150:] = np.linspace(84.0, 80.0, len(c) - 150)
    d_rej["Close"] = c
    d_rej["High"] = c * 1.01
    d_rej["Low"] = c * 0.99
    check("拒絕：跌幅 <70% → 0 條", len(BB.scan_symbol("R1", d_rej, cfg)) == 0)

    # ---- 拒絕：半山腰（跌過 70% 但現價已 recovering 到區間中上部）----
    d_mid = make_df()
    c = d_mid["Close"].to_numpy().copy()
    c[-60:] = np.linspace(25.0, 65.0, 60)            # 現價 65 ≈ 區間 54% 位置
    d_mid["Close"] = c
    d_mid["High"] = c + 0.3
    d_mid["Low"] = c - 0.3
    check("拒絕：半山腰 → 0 條", len(BB.scan_symbol("R2", d_mid, cfg)) == 0)

    # ---- 拒絕：持續下跌（無橫盤窗）----
    d_decl = make_df()
    c = d_decl["Close"].to_numpy().copy()
    c[150:] = np.linspace(25.0, 20.0, len(c) - 150)  # 一路緩跌、無橫盤
    d_decl["Close"] = c
    d_decl["High"] = c + 0.3
    d_decl["Low"] = c - 0.3
    check("拒絕：持續下跌 → 0 條", len(BB.scan_symbol("R3", d_decl, cfg)) == 0)

    # ---- 拒絕：上市未滿一年（MIN_BARS=250）----
    check("拒絕：<250 根 → 0 條", len(BB.scan_symbol("R4", make_df()[:200], cfg)) == 0)

    # ---- 模組契約 ----
    check("SCANNER 名稱", BB.SCANNER == "bottom_base")
    check("DEFAULT_PERIOD=5y", BB.DEFAULT_PERIOD == "5y")
    check("MIN_BARS=250", BB.MIN_BARS == 250)
    check("get_list_filters 回 {}", BB.get_list_filters() == {})

    print()
    if FAILURES:
        print(f"FAILED {len(FAILURES)} 項：{FAILURES}")
        sys.exit(1)
    print("ALL PASS")


if __name__ == "__main__":
    main()