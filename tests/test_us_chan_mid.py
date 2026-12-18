# -*- coding: utf-8 -*-
"""tests/test_us_chan_mid.py — 美股版「纏論中樞下沿（ZD）當籌碼密集區／支撐共振」的口徑紅線。

這批改動是從港股版（hk-all-scanner）同步過來的，最容易破掉的地方：
  1. chan_levels 的三個入口（centers / for_frame / pick_support）與預設值是 zd
  2. 做空鏡像：中樞在真實幀算、工作幀比，最後取負還原（價格必須是正的真實價）
  3. 圖上那條水平線一定畫在「框的下沿」（做空還原後是原上沿），而且標籤會分多空
  4. 共振池上限：有算出中樞的股票是 X/6，沒有的是 X/5
  5. config 的 chan_mid 段存在且預設 level=zd、enabled=true

跑法：python tests/test_us_chan_mid.py
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import chan_levels as clv          # noqa: E402
from scanners import pullback as pb          # noqa: E402


def _c(zd, zg, i1=10, i2=60, units=5, level=1):
    mid = (zd + zg) / 2.0
    return {"mid": mid, "zg": zg, "zd": zd, "sdt": "2026-01-01", "edt": "2026-03-01",
            "i1": i1, "i2": i2, "level": level, "units": units,
            "width_pct": (zg - zd) / mid * 100.0, "age_bars": 5}


# ── 1. chan_levels 的三個入口 ─────────────────────────────────────────
def test_defaults_are_lower_edge():
    p = clv._params({})
    assert p["level"] == "zd" and float(p["touch_tol_atr"]) == 0.5
    assert p["max_out"] == 4 and int(p["lookback_bars"]) == 0


def test_for_frame_mirrors_prices():
    c = _c(10.0, 12.0)
    f = clv.for_frame([c], flip=True)[0]
    assert f["zd"] == -12.0 and f["zg"] == -10.0 and f["mid"] == -11.0
    assert f["sdt"] == c["sdt"] and f["edt"] == c["edt"]        # 日期不動
    assert clv.for_frame([c], flip=False)[0]["zd"] == 10.0


def test_pick_support_prefers_nearest_lower_edge():
    # 現價 10.4；A 的下沿 10.0（0.4×ATR，ATR=1）、B 的下沿 9.0（太遠）
    a, b = _c(10.0, 12.0), _c(9.0, 9.5)
    got = clv.pick_support([a, b], px=10.4, atr=1.0, params={"level": "zd"})
    assert got is not None and got["p"] == 10.0 and got["kind"] == "zd"
    # 水平在現價上方超過 0.5×ATR（＝已跌穿框下沿）→ 不當支撐
    assert clv.pick_support([_c(12.0, 13.0)], px=10.4, atr=1.0, params={}) is None
    # 價格跌穿整個中樞（低於 zd − 0.5×ATR）→ 該密集區失效
    assert clv.pick_support([_c(10.0, 12.0)], px=9.0, atr=1.0, params={}) is None
    # 切到 mid 口徑時取中軸
    got = clv.pick_support([a], px=11.0, atr=1.0, params={"level": "mid"})
    assert got is not None and got["p"] == 11.0


def test_centers_survives_bad_input():
    assert clv.centers(pd.DataFrame({"Close": [1, 2, 3]})) == []          # 太短
    assert clv.centers(None) == []                                        # 不能拋


# ── 2. 做空鏡像的價格還原 ─────────────────────────────────────────────
def test_unmirror_chan_fields_are_real_prices():
    row = {"chan_mid": -12.0, "chan_mid_zg": -10.0, "chan_mid_zd": -12.0,
           "chan_mid_kind": "zd", "direction": "做空", "hit_levels": "chan_mid+chip_mid"}
    r = pb._unmirror_row(row)
    assert r["chan_mid"] == 12.0            # 鏡像幀的 zd＝原上沿，取負還原
    assert r["chan_mid_zd"] == 10.0 and r["chan_mid_zg"] == 12.0   # 取負後對調回真實上下沿
    assert r["chan_mid_kind"] == "zd"       # kind 保持工作幀寫法，靠 direction 翻標籤


# ── 3. 圖上標記（框 + 水平線）與標籤 ──────────────────────────────────
def _frame(n=80):
    d = pd.DataFrame({"Open": np.linspace(10, 12, n), "High": np.linspace(11, 13, n),
                      "Low": np.linspace(9, 11, n), "Close": np.linspace(10, 12, n)})
    d["Date"] = pd.date_range("2026-01-01", periods=n, freq="D")
    return d


def _row(direction="做多"):
    return {"symbol": "TEST", "direction": direction, "pattern": "p",
            "bottom_left": "2026-01-11",
            "bottom_right": "2026-02-10", "break_date": "2026-03-01",
            "reclaim_date": "2026-03-05", "trigger_date": "2026-03-10",
            "chan_mid": 10.5, "chan_mid_kind": "zd", "chan_mid_zd": 10.5, "chan_mid_zg": 11.5,
            "chan_mid_from": "2026-02-01", "chan_mid_to": "2026-03-01",
            "chan_mid_units": 5, "chan_mid_level": 2, "chan_mid_width_pct": 9.1}


def test_marks_draw_box_and_lower_edge_line():
    d = _frame()
    pos = {str(x.date()): i for i, x in enumerate(d["Date"])}
    marks = pb._build_marks(_row(), d, pos, 24, 2.0, None)
    cs = [m for m in marks if m.get("role") == "center"]
    rects = [m for m in cs if m["type"] == "rect"]
    hlines = [m for m in cs if m["type"] == "hline"]
    assert rects and hlines, "中樞框與水平線都要畫"
    assert (rects[0]["p1"], rects[0]["p2"]) == (10.5, 11.5)
    assert rects[0]["rpos"] == "insideTopLeft"         # 做多時下沿線佔框底，框文字擺框頂
    assert rects[0]["label"] == "中樞 L2"              # 框窄，標籤只留級別
    assert rects[0]["border"] is False                 # 不畫四邊框（豎邊會壓在陰陽燭上）
    main = [h for h in hlines if h.get("label")][0]
    assert main["p"] == 10.5                           # 主線＝框下沿
    assert main["lpos"] == "end"                       # 標籤掛右端點
    assert "中樞下沿" in main["label"]
    edge = [h for h in hlines if not h.get("label")]
    assert len(edge) == 1 and edge[0]["p"] == 11.5     # 另一條橫邊（無標籤），框只剩兩條橫線


def test_short_label_reads_upper_edge():
    d = _frame()
    pos = {str(x.date()): i for i, x in enumerate(d["Date"])}
    marks = pb._build_marks(_row("做空"), d, pos, 24, 2.0, None)
    cs = [m for m in marks if m.get("role") == "center"]
    hl = [m for m in cs if m["type"] == "hline" and m.get("label")][0]
    assert "中樞上沿" in hl["label"]                    # 做空的 zd 是原上沿，標籤不能騙人
    rc = [m for m in cs if m["type"] == "rect"][0]
    # 做空的 zd 數值＝原框底（10.5），主水平線貼框底 → 框文字擺框頂，避免壓線
    assert rc["rpos"] == "insideTopLeft"
    assert rc["border"] is False
    edge = [m for m in cs if m["type"] == "hline" and not m.get("label")]
    assert len(edge) == 1 and edge[0]["p"] == 11.5      # 框的另一條橫邊（zd=10.5，補邊在 11.5）


def test_no_chan_fields_no_center_marks():
    d = _frame()
    pos = {str(x.date()): i for i, x in enumerate(d["Date"])}
    row = _row()
    row["chan_mid"] = None
    marks = pb._build_marks(row, d, pos, 24, 2.0, None)
    assert not [m for m in marks if m.get("role") == "center"]


def test_support_labels_follow_kind_and_direction():
    long_row = {"hit_levels": "chan_mid+fib618", "chan_mid": 10.5, "chan_mid_kind": "zd",
                "direction": "做多", "fib618": 10.2}
    sup = pb._support_from_hit_levels(long_row)
    assert sup[0]["label"] == "中樞下沿" and sup[0]["price"] == 10.5
    short_row = dict(long_row, direction="做空")
    assert pb._support_from_hit_levels(short_row)[0]["label"] == "中樞上沿"


# ── 4. config 段 ─────────────────────────────────────────────────────
def test_config_section_is_wired():
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config", "scan_config.yaml"),
                              encoding="utf-8"))
    cm = (cfg["scanners"]["pullback"] or {}).get("chan_mid") or {}
    assert cm.get("enabled") is True
    assert cm.get("level") == "zd"
    assert float(cm.get("bonus") or 0) > 0 and int(cm.get("max_out") or 0) == 4
    # 前端要認得新的共振上限欄位與 hline 的 lpos
    html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
    assert "hit_confluence_max" in html and 'lpos==="end"' in html


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"\n{len(fns)} 項通過")
