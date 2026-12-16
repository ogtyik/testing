# -*- coding: utf-8 -*-
"""做空鏡像（回調賣／雙底賣點）的最小回歸測試。

為什麼要這一支：鏡像幀的價格是負的，判定式若按「正價」寫（`x*(1+pct)`、`lo <= 0`、
`Low <= thr`…）就會在負價上往反方向跑，症狀是「做空永遠 0 命中」而且沒有任何報錯。
2026-12-16 就因為兩個地方二次取負＋fib 觸碰用 Low 量，導致做空全樣本 0 命中。

本測試不依賴任何資料檔，只驗「變換本身精確／方向正確」這幾條契約：
  A1 pullback.mirror_bars 兩次 = 原樣
  A2 fib_touch_ordinal 在鏡像幀上（向上反抽）數得對，且不把「第 3 次」放行
  A3 head_shoulder.mirror_frame_ohlc 兩次 = 原樣
  A4 head_shoulder._dt_unmirror 價格取負、上／下沿對調、方向改做空
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scanners import pullback as pb          # noqa: E402
from scanners import head_shoulder as hs     # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(("  PASS  " if ok else "  FAIL  ") + name + ("" if ok else f"  → {detail}"))
    if not ok:
        FAILS.append(name)


def _df(seg):
    idx = pd.bdate_range("2026-01-01", periods=len(seg))
    a = np.asarray(seg, dtype=float)
    return pd.DataFrame({"Open": a, "High": a, "Low": a, "Close": a,
                         "Volume": np.full(len(a), 1e6), "Date": idx}, index=idx)


def test_mirror_exact():
    print("\n[A] 鏡像變換必須是可逆的恆等變換")
    d = _df([100] * 5 + [120] * 3 + [110, 105, 102, 104])
    m2 = pb.mirror_bars(pb.mirror_bars(d))
    same = all(np.allclose(d[c].to_numpy(), m2[c].to_numpy()) for c in ("Open", "High", "Low", "Close"))
    check("A1 pullback.mirror_bars 兩次 → 原樣", same)

    h2 = hs.mirror_frame_ohlc(hs.mirror_frame_ohlc(d))
    same2 = all(np.allclose(d[c].to_numpy(), h2[c].to_numpy()) for c in ("Open", "High", "Low", "Close"))
    check("A3 head_shoulder.mirror_frame_ohlc 兩次 → 原樣", same2)


def test_fib_touch_flip():
    print("\n[B] 0.618 觸碰計數：做空鏡像要「由下往上」接觸 fib 位")
    # 鏡像幀：負價格。腿高 −100、腿低 −200，fib 0.618 = -100 - 0.618*(-100) ... 直接用數值：
    # 取 fib 位 -161.8，band 2% → 觸碰帶 = [-165.04, -161.8]（由下往上進入）
    fib = -161.8
    # 兩次反抽進帶：High 由下方頂到 -162 一帶 → 2 次
    seg = [-200.0, -190, -180, -162, -175, -200, -180, -163, -180, -200]
    d = _df(seg)
    n2 = pb.fib_touch_ordinal(d, 0, len(d) - 1, fib, 2.0, flip=True)
    check("B1 反抽進帶兩次 → 2", n2 == 2, n2)
    seg3 = [-200.0, -190, -162, -180, -200, -162, -180, -200, -162, -180, -200]
    d3 = _df(seg3)
    n3 = pb.fib_touch_ordinal(d3, 0, len(d3) - 1, fib, 2.0, flip=True)
    check("B2 反抽進帶三次 → 3（會被「只有前兩次」擋掉）", n3 == 3, n3)
    # 做多口徑不受影響：正價格、Low 由上往下進帶
    segL = [100.0, 110, 120, 102, 115, 120, 101, 118]
    dL = _df(segL)
    nL = pb.fib_touch_ordinal(dL, 2, len(dL) - 1, 120 - 0.618 * 20, 2.0)
    check("B3 做多口徑（Low 由上往下）仍數 2 次", nL == 2, nL)


def test_dt_unmirror():
    print("\n[C] 雙底賣點的輸出口徑（價格取負、上下沿對調、方向＝做空）")
    row = {"pattern": "雙頂回調買點（0.618 回踩）", "direction": "做多",
           "price": 100.0, "zone_low": 95.0, "zone_high": 105.0, "stop": 90.0,
           "levels": {"support": [1.0], "resistance": [2.0]}}
    out = hs._dt_unmirror(row)
    check("C1 價格取負", abs(out["price"] + 100.0) < 1e-9, out.get("price"))
    check("C2 zone 上下沿對調（低＝−105，高＝−95）",
          abs(out["zone_low"] + 105.0) < 1e-9 and abs(out["zone_high"] + 95.0) < 1e-9,
          (out.get("zone_low"), out.get("zone_high")))
    check("C3 方向改做空", out.get("direction") == "做空", out.get("direction"))
    check("C4 支撐／壓力桶互換",
          out["levels"]["support"] == [2.0] and out["levels"]["resistance"] == [1.0],
          out.get("levels"))


def main():
    test_mirror_exact()
    test_fib_touch_flip()
    test_dt_unmirror()
    print()
    if FAILS:
        print("FAIL：", FAILS)
        sys.exit(1)
    print("全部 PASS（做空鏡像）")


if __name__ == "__main__":
    main()
