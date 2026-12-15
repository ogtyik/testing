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
                flush_low: float = FLUSH_LOW, fade: bool = False) -> pd.DataFrame:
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
    # 破底 → 破底翻 → 反彈 → 0.618 回踩
    pts += [(124, flush_low), (127, 3990.0), (130, 3900.0), (134, pullback_low)]
    # 回調後重新上漲：逼近雙頂但不突破
    pts += [(140, 3940.0), (146, 4035.0)]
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
        pts += [(154, (box_hi + TOP2) / 2.0 + (box_hi - box_lo) * 0.2)]
    if overshoot:
        pts += [(154, TOP2 * 1.02)]
    if fade:
        # 反例：突破當天站上箱頂，隔兩根又跌回箱頂之下（突破失敗）
        pts += [(154, (box_hi + TOP2) / 2.0 + (box_hi - box_lo) * 0.2),
                (155, box_hi * 0.99), (156, box_lo * 0.99), (157, box_lo)]

    idxs = np.array([p[0] for p in pts], dtype=float)
    vals = np.array([p[1] for p in pts], dtype=float)
    n = int(idxs[-1]) + 1
    close = np.interp(np.arange(n, dtype=float), idxs, vals)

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
    hits = hs.scan_box_under_tops("TEST", build_frame(breakout=True), CFG)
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
    check_scan_symbol()
    print()
    if PROBLEMS:
        print(f"FAIL：{len(PROBLEMS)} 項")
        return 1
    print("PASS：雙頂下緊貼小箱體（待突破／剛突破）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
