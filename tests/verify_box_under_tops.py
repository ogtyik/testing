# -*- coding: utf-8 -*-
"""verify_box_under_tops — 子形態二「雙頂下緊貼小箱體（待突破／剛突破）」的結構斷言（合成資料）。

對應 2026-12-15 第二張圖：
  一段下跌 → 籌碼密集區箱體 → 兩個頂貼在箱頂（4,051.68／4,058 附近）
  → 破底翻 → 0.618 回踩買點（3,809.65）→ **重新上漲**到雙頂下方但不突破
  → 貼著雙頂橫出波幅很小的小箱體 → 收盤站上箱頂（仍未破雙頂）＝訊號。

斷言：
  A. 待突破：箱體成形、收盤仍在箱內 → 命中 1 條、pattern=待突破、觸發價＝箱頂；
  B. 剛突破：最後一根收盤站上箱頂 → 命中 1 條、pattern=剛突破、突破日正確；
  C. 反例一律不命中：①箱體太寬（不緊緻）②已突破雙頂 ③沒有回調（不夠深）；
  D. scan_symbol 會把這條接進 Hit 清單、score=0、score_mode='structural'；
  E. marks 自洽：雙頂壓力 hline、小箱體 rect、觸發價 hline、目標/止損 hline。

跑法:  cd us-all-scanner && python tests\\verify_box_under_tops.py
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

BOX_TOP = 4051.68        # 圖上「頂」(0)
FLUSH_LOW = 3660.05      # 圖上「1」
FIB618 = 3809.65         # 圖上「0.618」回踩買點
TOP2 = 4058.0            # 第二頂（略高於第一頂）

PROBLEMS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)
    print(f"  ✗ {msg}")


def build_frame(box_lo: float = 4022.0, box_hi: float = 4044.0,
                breakout: bool = False, pullback_low: float = FIB618,
                overshoot: bool = False, wide_tail: bool = False,
                flush_low: float = FLUSH_LOW, fade: bool = False,
                mid_spike: bool = False, sink_end: bool = False,
                breakout_weak: bool = False, top_lift: float = 1.0,
                approach: float = 4035.0) -> pd.DataFrame:
    """按圖上的幾何造一條日線：收盤路徑分段線性，OHLC 由收盤＋小影線補出。"""
    pts: list[tuple[int, float]] = [(0, 5200.0), (39, 4100.0)]
    # 籌碼密集區箱體 40..99，最後一根收在箱頂＝第一頂
    pts.append((40, 3980.0))
    idx = 44
    while idx <= 94:
        pts.append((idx, 3940.0))
        pts.append((idx + 5, BOX_TOP))
        idx += 10
    pts.append((99, BOX_TOP))
    # 回調谷 → 第二頂
    pts += [(107, 3975.0), (116, TOP2)]
    if mid_spike:
        # 反例（MAA 型）：兩頂之間又冒出一個比兩頂都高的頂 → 根本不是雙頂
        pts.append((111, TOP2 * 1.03))
    # 破底 → 破底翻 → 反彈 → 0.618 回踩
    pts += [(124, flush_low), (127, 3990.0), (130, 3900.0), (134, pullback_low)]
    # 回調後重新上漲：逼近雙頂但不突破
    pts += [(140, 3940.0), (146, approach)]
    if wide_tail:
        # 反例：箱體波幅過大（3,900↔4,030 來回，任何 4 根都超 3%，且不突破前高）
        for i in range(7):
            pts.append((147 + i, 3900.0 if i % 2 == 0 else 4030.0))
    else:
        # 雙頂下方緊貼小箱體（147..153 來回，波幅很小）
        mid = (box_lo + box_hi) / 2.0
        for i, v in enumerate([box_lo, box_hi, mid, box_hi - (box_hi - box_lo) * 0.3,
                               box_lo + (box_hi - box_lo) * 0.2, box_hi - (box_hi - box_lo) * 0.1,
                               mid]):
            pts.append((147 + i, v))
    if breakout:
        # 明確站上箱頂 0.8%（要 > breakout_min_pct）；box 與雙頂之間才留得下突破空間
        pts.append((154, box_hi * 1.008))
    if breakout_weak:
        # 反例（MCD 型）：只高出箱頂 0.1%，貼著箱頂「碰到」不算突破
        pts += [(154, box_hi * 1.001)]
    if sink_end:
        # 反例（KIM 型）：箱體最後一根往下漏、收在箱底附近（箱體已經不是橫盤）
        pts += [(154, box_hi * 0.9995), (155, box_lo * 1.002)]
    if overshoot:
        pts += [(154, TOP2 * 1.02)]
    if fade:
        # 反例：突破當天站上箱頂，隔兩根又跌回箱頂之下（突破失敗）
        pts += [(154, box_hi * 1.008),
                (155, box_hi * 0.99), (156, box_lo * 0.99), (157, box_lo)]

    idxs = np.array([p[0] for p in pts], dtype=float)
    vals = np.array([p[1] for p in pts], dtype=float)
    n = int(idxs[-1]) + 1
    close = np.interp(np.arange(n, dtype=float), idxs, vals)
    if top_lift != 1.0:
        # 把兩頂那一段整體抬高：讓「箱頂 ↔ 雙頂」之間留得下 ≥0.5% 的突破空間
        close[99:min(147, n)] *= top_lift

    open_ = np.concatenate([[close[0]], close[:-1]])
    wick = close * 0.0006
    high = np.maximum(open_, close) + wick
    low = np.minimum(open_, close) - wick
    vol = np.full(n, 1_500_000.0)
    dates = pd.bdate_range("2026-04-01", periods=n)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low,
                         "Close": close, "Volume": vol}, index=dates)


CFG = {"box_under_tops": {"enabled": True}}


def check_pending() -> None:
    print("A 待突破：小箱體成形、收盤還在箱內")
    hits = hs.scan_box_under_tops("TEST", build_frame(), CFG)
    if len(hits) != 1:
        problem(f"待突破應命中 1 條，實得 {len(hits)}")
        return
    h = hits[0]
    det = h["detail"]
    if h["pattern"] != hs.BOX_UT_PENDING_PATTERN:
        problem(f"pattern 錯：{h['pattern']}")
    if det["phase"] != "待突破" or det["signal_state"] != "watch":
        problem(f"階段欄錯：{det['phase']}/{det['signal_state']}")
    if det["breakout_date"] is not None:
        problem("待突破不該有突破日")
    if abs(det["trigger_price"] - det["box_high"]) > 1e-6:
        problem("觸發價應等於箱頂")
    if not (det["box_low"] < det["box_high"] < det["tops_high"]):
        problem("箱體應整條在雙頂之下")
    if not (det["stop_price"] < det["entry_price"] < det["target_1"]):
        problem("止損/進場/目標 位置不對")
    if det["box_height_pct"] > 3.0:
        problem(f"箱體波幅不夠小：{det['box_height_pct']}%")
    if det["box_hug_tops_pct"] > 2.5:
        problem(f"箱體不夠貼雙頂：{det['box_hug_tops_pct']}%")
    print(f"  箱體 {det['box_low']}-{det['box_high']}（{det['box_bars']} 根、"
          f"波幅 {det['box_height_pct']}%、距雙頂 {det['box_hug_tops_pct']}%）、"
          f"觸發 {det['trigger_price']}、止損 {det['stop_price']}、"
          f"目標 {det['target_1']}/{det['target_2']}")
    labels = " ".join(str(m.get("label") or "") for m in h["marks"])
    for kw in ("雙頂壓力", "小箱體", "觸發價", "止損", "目標1", "目標2"):
        if kw not in labels:
            problem(f"marks 標籤缺「{kw}」")


def check_breakout() -> None:
    print("B 剛突破：最後一根收盤站上箱頂（仍未破雙頂）")
    hits = hs.scan_box_under_tops(
        "TEST", build_frame(box_lo=3996.0, box_hi=4018.0, approach=4012.0, breakout=True), CFG)
    br = [h for h in hits if h["detail"]["phase"] == "剛突破"]
    if len(br) != 1:
        problem(f"剛突破應命中 1 條，實得 {len(br)}（全部 {len(hits)}）")
        return
    det = br[0]["detail"]
    if br[0]["pattern"] != hs.BOX_UT_BREAK_PATTERN:
        problem(f"pattern 錯：{br[0]['pattern']}")
    if det["breakout_date"] != br[0]["detail"]["box_end_date"] and det["breakout_bars_ago"] != 0:
        problem(f"突破日應為最後一根，實得 {det['breakout_date']}（ago={det['breakout_bars_ago']}）")
    if not (det["box_high"] < det["entry_price"]):
        problem("剛突破的進場價應高於箱頂")
    print(f"  突破日 {det['breakout_date']}、突破價 {det['entry_price']}、"
          f"止損 {det['stop_price']}、目標 {det['target_1']}/{det['target_2']}、"
          f"RR {det['risk_reward_1']}/{det['risk_reward_2']}")


def check_negatives() -> None:
    print("C 反例：都不該命中")
    cases = {
        "箱體太寬（不緊緻：3900↔4045 來回）": dict(wide_tail=True),
        "已突破雙頂（收盤 2% 站上）": dict(overshoot=True),
        "沒有回調（破底只到 3,980，深度 2%）": dict(flush_low=3980.0, pullback_low=3975.0),
    }
    for name, kw in cases.items():
        hits = hs.scan_box_under_tops("TEST", build_frame(**kw), CFG)
        print(f"  {name} → {len(hits)} 條")
        if hits:
            problem(f"反例「{name}」不該命中，實得 {len(hits)} 條")

    # 失敗突破：突破日之後又收在箱頂之下 → 不准再報「剛突破」
    hits = hs.scan_box_under_tops("TEST", build_frame(fade=True), CFG)
    br = [h for h in hits if h["detail"]["phase"] == "剛突破"]
    print(f"  突破後跌回箱頂之下（突破失敗）→ 剛突破 {len(br)} 條／全部 {len(hits)} 條")
    if br:
        problem(f"突破已失敗卻仍報「剛突破」{len(br)} 條（{br[0]['detail']['breakout_date']}）")


def check_new_guards() -> None:
    print("E 新增防線（2026-12-15 用戶驗收 MAA／KIM／MCD）")
    P = dict(hs.BOX_UT_DEFAULTS)

    # E1 兩頂之間不得有更高的頂（MAA：11-05 高 124.51 > 兩頂 119.15）
    maa = np.array([120.9, 119.15, 124.51, 119.15, 118.6])
    if hs._but_between_high_ok(maa, 1, 3, 119.15, 0.3):
        problem("E1 MAA 型（兩頂之間有更高的頂 124.51 > 119.15）應判不合格")
    ok_pair = np.array([120.9, 119.15, 118.2, 119.15, 118.6])
    if not hs._but_between_high_ok(ok_pair, 1, 3, 119.15, 0.3):
        problem("E1 正常雙頂（兩頂之間沒有更高的頂）應判合格")
    # 只有一兩根影線略高（MAIN：58.19 vs 58.06＝+0.22%，落在 0.3% 容忍內）→ 仍算合格
    main = np.array([58.06, 57.5, 58.19, 58.06])
    if not hs._but_between_high_ok(main, 0, 3, 58.06, 0.3):
        problem("E1 MAIN 型（高出 0.22%，在容忍內）不該被剔掉")
    print("  E1 MAA 型 124.51/119.15 → 剔；正常雙頂 → 留；MAIN 型 +0.22% → 留")

    # E2 箱底要站得住（KIM：箱底由最後一根創出、收盤＝箱底）
    kim = {"lo": 24.86, "b": 10, "lo_i": 10}
    if hs._but_box_floor_ok(kim, 24.86, P):
        problem("E2 箱底由最後一根創出＋收在箱底（KIM 型）應判不合格")
    near = {"lo": 24.86, "b": 10, "lo_i": 7}
    if hs._but_box_floor_ok(near, 24.90, P):
        problem("E2 收盤只高出箱底 0.16%（貼底）應判不合格")
    good = {"lo": 24.86, "b": 10, "lo_i": 7}
    if not hs._but_box_floor_ok(good, 25.10, P):
        problem("E2 箱底在箱內、收盤高出箱底 0.97% 應判合格")
    print("  E2 箱底＝最後一根 → 剔；收盤貼底 +0.16% → 剔；箱底在箱內且 +0.97% → 留")

    # E3 突破幅度不足（MCD：箱頂 287.39、收 287.52＝+0.05%）
    f = build_frame(breakout_weak=True)
    hits = hs.scan_box_under_tops("TEST", f, CFG)
    loose = hs.scan_box_under_tops("TEST", f, {"box_under_tops": {
        "enabled": True, "breakout_min_pct": 0.0}})
    br = [h for h in hits if h["detail"]["phase"] == "剛突破"]
    loose_br = [h for h in loose if h["detail"]["phase"] == "剛突破"]
    print(f"  E3 只高出箱頂 0.1% → 剛突破 {len(br)} 條"
          f"（放寬 breakout_min_pct=0 → {len(loose_br)} 條）")
    if br:
        problem(f"E3 貼線假突破卻仍報「剛突破」{len(br)} 條")
    if not loose_br:
        problem("E3 放寬後也該命中（否則這條 case 測不到防線本身）")

    # E4 _but_box 要回報箱底/箱頂是哪一根（E2 那條防線靠它）
    H = np.array([100.0, 101.0, 100.5, 100.2, 100.1])
    L = np.array([99.0, 99.5, 99.2, 99.0, 98.5])
    C = np.array([99.5, 100.8, 99.6, 99.3, 98.6])
    box = hs._but_box(H, L, C, 4, dict(hs.BOX_UT_DEFAULTS), 102.5, 50.0)
    if not box or int(box["lo_i"]) != 4:
        problem(f"E4 _but_box 應指認箱底在第 4 根（實得 {box and box.get('lo_i')}）")
    else:
        print(f"  E4 _but_box 箱底在第 {box['lo_i']} 根（＝最後一根，E2 防線才擋得住）")


def check_floor_hold() -> None:
    print("F 底部不得被『往後跌破』（用戶 2026-12-15 定義：Low、成形後往右、破一根就算）")
    P = dict(hs.BOX_UT_DEFAULTS)
    L6 = np.array([10.0, 9.5, 9.2, 10.0, 9.9, 10.2])
    bx = {"lo": 9.2, "lo_i": 2, "b": 5}
    if not hs._but_floor_hold_ok(L6, bx, P):
        problem("F 箱底 9.2 之後每根都 ≥9.2，應判守住")
    L7 = L6.copy()
    L7[4] = 9.1
    if hs._but_floor_hold_ok(L7, bx, P):
        problem("F 箱底 9.2 之後有一根 9.1，應判被跌破")
    if not hs._but_neck_hold_ok(L7, 1, 9.2, P):
        problem("F neck_hold 預設關閉，應一律放行")
    if hs._but_neck_hold_ok(L7, 1, 9.2, {"neck_hold": True, "neck_hold_tol_pct": 0.0}):
        problem("F 頸線 9.2 之後有 9.1，開 neck_hold 應判被跌破")
    print("  F 箱底/頸線：成形後往右無更低價 → 留；有一根更低 → 剔（頸線版預設關）")


def check_scan_symbol() -> None:
    print("D scan_symbol：接進 Hit 清單、不吃分數")
    hits = hs.scan_symbol("TEST", build_frame(),
                          {"box_under_tops": {"enabled": True},
                           "gap_above": {"enabled": True, "score_bonus": 3.0}})
    mine = [h for h in hits if h.get("pattern", "").startswith("雙頂下緊貼小箱體")]
    if not mine:
        problem("scan_symbol 沒帶出新分支")
        return
    for h in mine:
        if float(h["score"]) != 0.0:
            problem(f"結構分支不該有分數：{h['score']}")
        if h.get("score_mode") != "structural":
            problem("score_mode 應為 structural")
    print(f"  scan_symbol 回 {len(hits)} 條，其中新分支 {len(mine)} 條")


def main() -> int:
    check_pending()
    check_breakout()
    check_negatives()
    check_new_guards()
    check_floor_hold()
    check_scan_symbol()
    print()
    if PROBLEMS:
        print(f"FAIL：{len(PROBLEMS)} 項")
        return 1
    print("PASS：雙頂下緊貼小箱體（待突破／剛突破）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
