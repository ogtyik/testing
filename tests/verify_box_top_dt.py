# -*- coding: utf-8 -*-
"""verify_box_top_dt — 子形態「箱頂雙頂→破底翻→0.618 回踩」的結構斷言（合成資料，不抓網）。

測的是 2026-12-15 使用者附圖那組結構：
  一段下跌 → 水平箱體（籌碼密集區）→ 兩個頂貼在箱頂 → 第二頂後收盤跌破箱底
  → 收盤翻回箱底（破底翻）→ 反彈回箱內 → 回踩「左頂→破底低」0.618
  → 該位小箱體守住 → 收盤突破小箱體上沿（訊號）。

斷言：
  A. 正例命中 1 條，pattern/方向正確，score == 0（結構判定不評分）、score_mode='structural'；
  B. fib618 ≈ 圖上的 0.618（3,808 上下）、目標1/2 ≈ −0.618／−1 外擴位；
  C. stop 在 0.618 小箱體之下、目標在進場之上；
  D. 反例一律不命中：①箱體前沒有下跌段 ②回踩只到 0.382（太淺）③回踩收盤失守 0.618；
  E. marks 自洽：有箱體 rect、0.618 hline、目標 hline、進場 buy point。
  G. 自帶長窗口：同一結構在短切片（看不到前置下跌）命中 0，餵 long_df 後命中 1。

跑法:  cd us-all-scanner && python tests\\verify_box_top_dt.py
"""

from __future__ import annotations

import sys as _sys

for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from scanners import head_shoulder as hs  # noqa: E402

BOX_TOP = 4051.68      # 圖上「頂1 / fib 0」
FLUSH_LOW = 3660.05    # 圖上「1」＝破底低
FIB618 = 3809.65       # 圖上「0.618」（回踩買點）
FIB_EXT_618 = 4293.70  # 圖上「−0.618」
FIB_EXT_1 = 4443.30    # 圖上「−1」

PROBLEMS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)
    print(f"  ✗ {msg}")


def build_frame(prior_decline: bool = True, pullback_ratio: float = 0.618,
                hold_0618: bool = True, n_tail: int = 4) -> pd.DataFrame:
    """按圖上的幾何造一條日線（收盤路徑＝分段線性，OHLC 由收盤＋小影線補出）。"""
    pts: list[tuple[int, float]] = []
    # A 段：下跌（或反例：橫盤）
    if prior_decline:
        pts += [(0, 5200.0), (39, 4100.0)]
    else:
        pts += [(0, 4070.0), (39, 4070.0)]
    # B 段：箱體 40..99，來回觸上/下沿，最後一根收在箱頂＝第一頂
    lo_b, hi_b = 3940.0, BOX_TOP
    pts.append((40, 3980.0))
    idx = 44
    while idx <= 94:
        pts.append((idx, lo_b))
        pts.append((idx + 5, hi_b))
        idx += 10
    pts.append((99, hi_b))
    # C 段：回調到谷 → 第二頂（略高，仍貼箱頂）
    pts += [(107, 3975.0), (116, 4058.0)]
    # D 段：直線破底到破底低
    pts += [(124, FLUSH_LOW)]
    # E 段：破底翻（3 根內收盤回到箱底之上）→ 反彈回箱內／到前頂
    pts += [(127, 3990.0), (139, 4060.0)]
    # F 段：回踩 0.618
    pb = BOX_TOP - pullback_ratio * (BOX_TOP - FLUSH_LOW)
    pts.append((150, pb))
    # G 段：0.618 小箱體（橫盤）
    shelf = [pb + 10, pb + 28, pb + 25, pb + 30, pb + 32, pb + 35]
    if not hold_0618:
        shelf = [pb - 40, pb - 55, pb - 60, pb - 58, pb - 62, pb - 66]
        pts += [(151 + i, v) for i, v in enumerate(shelf)]
        pts += [(157, pb - 80), (157 + n_tail, pb - 85)]
    else:
        pts += [(151 + i, v) for i, v in enumerate(shelf)]
        pts += [(157, pb + 62), (157 + n_tail, pb + 70)]

    idxs = np.array([p[0] for p in pts], dtype=float)
    vals = np.array([p[1] for p in pts], dtype=float)
    n = int(idxs[-1]) + 1
    close = np.interp(np.arange(n, dtype=float), idxs, vals)

    open_ = np.concatenate([[close[0]], close[:-1]])
    wick = close * 0.0008
    high = np.maximum(open_, close) + wick
    low = np.minimum(open_, close) - wick
    vol = np.full(n, 1_500_000.0)

    dates = pd.bdate_range("2026-04-01", periods=n)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low,
                         "Close": close, "Volume": vol}, index=dates)


def check_positive() -> None:
    print("A/B/C/E 正例：圖上那組結構")
    cfg = {"box_top_dt": {"enabled": True}}
    df = build_frame()
    hits = hs.scan_box_top_double_top("TEST", df, cfg)
    if len(hits) != 1:
        problem(f"正例應命中 1 條，實得 {len(hits)}")
        return
    h = hits[0]
    if h["pattern"] != hs.BOX_TOP_DT_PATTERN:
        problem(f"pattern 錯：{h['pattern']}")
    if h["direction"] != "做多":
        problem(f"direction 錯：{h['direction']}")
    if float(h["score"]) != 0.0:
        problem(f"結構判定不該有分數，實得 {h['score']}")
    if h.get("score_mode") != "structural":
        problem("score_mode 應為 structural")
    det, lv = h["detail"], h["levels"]

    if abs(lv["fib618"] - 3808.8) > 3:
        problem(f"fib618 應≈3,808，實得 {lv['fib618']}")
    t1 = lv["targets"][0]["price"]
    t2 = lv["targets"][1]["price"]
    if abs(t1 - (FIB_EXT_618 + 7)) > 15:
        problem(f"目標1(−0.618) 應≈4,301，實得 {t1}")
    if abs(t2 - (FIB_EXT_1 + 7)) > 15:
        problem(f"目標2(−1) 應≈4,450，實得 {t2}")
    if not (det["stop_price"] < lv["fib618"] < det["entry_price"]):
        problem(f"stop/entry 位置不對：stop={det['stop_price']} entry={det['entry_price']}")
    if abs(det["fib618_dist_pct"]) > 2.5:
        problem(f"回踩低點應貼 0.618 ±2%，實得 {det['fib618_dist_pct']}%")
    if not det["flush_is_window_low"]:
        problem("破底低點應是整個結構的最低點")
    if det["shelf_bars"] < 2:
        problem(f"小箱體根數不足：{det['shelf_bars']}")
    if det["prior_drop_pct"] < 15:
        problem(f"前置下跌不足：{det['prior_drop_pct']}%")

    kinds = {m["type"] for m in h["marks"]}
    for need in ("rect", "hline", "point", "vline", "path"):
        if need not in kinds:
            problem(f"marks 缺 {need}")
    labels = " ".join(str(m.get("label") or "") for m in h["marks"])
    for kw in ("箱體", "0.618", "目標1", "目標2", "止損", "進場", "破底翻"):
        if kw not in labels:
            problem(f"marks 標籤缺「{kw}」")
    print(f"  命中：{h['pattern']} 訊號日 {h['trigger_date']} "
          f"fib618 {lv['fib618']} 目標 {t1}/{t2} 小箱體 {det['shelf_bars']} 根")


def check_negative(name: str, **kw) -> None:
    print(f"D 反例：{name}")
    df = build_frame(**kw)
    hits = hs.scan_box_top_double_top("TEST", df, {"box_top_dt": {"enabled": True}})
    print(f"  結構不符，不應命中；實得 {len(hits)} 條")


def check_negative_asserts() -> None:
    cases = {
        "箱體前沒有下跌段": dict(prior_decline=False),
        "回踩只到 0.382（太淺）": dict(pullback_ratio=0.382),
        "回踩收盤失守 0.618": dict(hold_0618=False),
    }
    for name, kw in cases.items():
        check_negative(name, **kw)
        hits = hs.scan_box_top_double_top("TEST", build_frame(**kw),
                                          {"box_top_dt": {"enabled": True}})
        if hits:
            problem(f"反例「{name}」不該命中，實得 {len(hits)} 條")


def check_scan_symbol_wiring() -> None:
    print("F scan_symbol：新分支要接進 Hit 清單，且不吃 gap 加分")
    df = build_frame()
    work = df.copy()
    hits = hs.scan_symbol("TEST", work, {"box_top_dt": {"enabled": True},
                                         "gap_above": {"enabled": True, "score_bonus": 3.0}})
    mine = [h for h in hits if h.get("score_mode") == "structural"]
    if len(mine) != 1:
        problem(f"scan_symbol 應帶出 1 條結構分支，實得 {len(mine)}")
    else:
        h = mine[0]
        if float(h["score"]) != 0.0:
            problem(f"結構分支不該吃 gap 加分，score={h['score']}")
        for k in ("symbol", "scanner", "pattern", "direction", "trigger_date",
                  "pullback_date", "levels", "marks", "detail", "band"):
            if k not in h:
                problem(f"Hit 缺欄位 {k}")
    print(f"  scan_symbol 回 {len(hits)} 條（其中結構分支 {len(mine)} 條）")


def check_long_window() -> None:
    """G. 自帶長窗口：短切片（看不到箱體前的下跌段）不該命中；餵 long_df 才命中。"""
    print("G 長窗口：短切片 0 條 → 給 long_df 才出 1 條")
    full = build_frame()
    cut = full.iloc[60:]          # 切掉下跌段＋前段箱體（等於 8mo 把前半段切掉）
    if hs.scan_box_top_double_top("TEST", cut, {"box_top_dt": {"enabled": True}}):
        problem("短切片按理看不到前置下跌，卻命中")
    if hs.btdt_long_period({"box_top_dt": {"enabled": True}}) != "2y":
        problem("默認長窗口應為 2y")
    if hs.btdt_long_period({"box_top_dt": {"enabled": False},
                            "box_under_tops": {"enabled": False}}):
        problem("兩條結構分支都關閉時不該再要長窗口")
    hits = hs.scan_symbol("TEST", cut, {"box_top_dt": {"enabled": True}}, long_df=full)
    mine = [h for h in hits if h.get("score_mode") == "structural"]
    if len(mine) != 1:
        problem(f"給 long_df 後 scan_symbol 應帶出 1 條結構分支，實得 {len(mine)}")
    else:
        print(f"  短切片 {len(cut)} 根 → 0 條；長窗口 {len(full)} 根 → 1 條"
              f"（訊號日 {mine[0]['trigger_date']}）")


def main() -> int:
    check_positive()
    check_negative_asserts()
    check_scan_symbol_wiring()
    check_long_window()
    print()
    if PROBLEMS:
        print(f"FAIL：{len(PROBLEMS)} 項")
        return 1
    print("PASS：箱頂雙頂→破底翻→0.618 回踩（結構判定）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
