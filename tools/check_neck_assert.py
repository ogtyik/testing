"""check_neck_assert — 三引擎「信號價位 vs 頸線」的方向性斷言（榜單層門禁）。

口徑（2026-12-01 定稿）：
  * 雙頂未走完 → 信號價位必須在頸線之上；雙底未走完 → 必須在頸線之下。
    （方向由**結構種類**決定，不由買賣方向決定：雙頂的回調買點與破頂翻回抽賣點都該在頸線之上。）
  * head_shoulder / fake_breakout 有規則 8 位置門 → 違反就判敗。
  * pullback 的 0.618 回踩量的是「腿」不是形態，引擎本身沒有位置門 → 只統計不判敗。
  * detail/levels.neck_reclaimed=true 是舊寬口徑（keep_reclaimed_neck=true）的痕跡；
    production 預設已是嚴格口徑 → 出現就計數並判敗（防回歸）。
用法: python tools/check_neck_assert.py <results.json> [--verbose]
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import json

LONG_SIDE = {"long", "做多", "buy"}
SHORT_SIDE = {"short", "做空", "sell"}


def signal_price(h):
    det = h.get("detail") or {}
    lv = h.get("levels") or {}
    for v in (det.get("price"), det.get("entry_price"), det.get("pullback_price"),
              det.get("trade_price"), det.get("buy_price"), det.get("sell_price"), lv.get("entry")):
        if v is not None:
            return float(v)
    for m in (h.get("marks") or []):
        if m.get("role") == "trigger" and m.get("type") == "point" and m.get("p") is not None:
            return float(m["p"])
    return None


def structure_of(h, det):
    pat = str(h.get("pattern") or "") + '|' + str(det.get("pattern") or "") + '|' + str(det.get("logic") or "")
    top = ('雙頂' in pat) or ('破顶翻' in pat) or ('破頂翻' in pat) \
          or ('假突破回抽' in pat)   # 2026-12-02 改名：破頂翻 → 假突破回抽提醒（做空）
    bottom = ('雙底' in pat) or ('破底翻' in pat)
    return top, bottom, pat


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("results")
    ap.add_argument("--verbose", action="store_true")
    a = ap.parse_args()
    d = json.load(open(a.results, encoding="utf-8"))
    bad = []
    checked = 0
    skipped = 0
    reclaimed = 0
    label_hits = 0
    info_pb = 0
    for h in d["hits"]:
        if h["scanner"] == "vcp":
            continue
        det = h.get("detail") or {}
        lv = h.get("levels") or det.get("levels") or {}
        neck = lv.get("neckline") or det.get("neckline") or lv.get("neck")
        pt = signal_price(h)
        side = (h.get("direction") or "").lower()
        for m in (h.get("marks") or []):
            if "曾被突破" in str(m.get("label") or ""):
                label_hits += 1
                break
        if det.get("neck_reclaimed") or lv.get("neck_reclaimed") or h.get("neck_reclaimed"):
            reclaimed += 1
        if neck is None or pt is None:
            skipped += 1
            continue
        checked += 1
        top, bottom, pat = structure_of(h, det)
        tol = 0.005 * abs(neck)                      # 引擎內部用 0.5×ATR14，榜單沒帶 ATR → 用 0.5% 近似
        if not top and not bottom:
            skipped += 0
            continue
        if h["scanner"] == "pullback":               # 只統計，不判敗
            off = (pt < neck - tol) if top else (pt > neck + tol)
            info_pb += 1 if off else 0
            continue
        if top and pt + tol < neck:
            bad.append((h["scanner"], h["symbol"], side, "信號在雙頂頸線之下＝形態已走完", round(pt, 2), round(neck, 2)))
        elif bottom and pt - tol > neck:
            bad.append((h["scanner"], h["symbol"], side, "信號在雙底頸線之上＝形態已走完", round(pt, 2), round(neck, 2)))
    print(f"可核對 {checked} 筆（無頸線/無信號價位跳過 {skipped}）")
    print(f"production 帶 neck_reclaimed 標記的命中: {reclaimed}（嚴格預設下應為 0）")
    print(f"production 帶「曾被突破」label 的命中: {label_hits}（嚴格預設下應為 0）")
    print(f"pullback（無位置門，僅統計）信號落在形態已走完那一側: {info_pb}")
    print(f"違反方向性（head_shoulder / fake_breakout）: {len(bad)}")
    for b in bad[:25]:
        print("   ", b)
    return 1 if (bad or reclaimed or label_hits) else 0


if __name__ == "__main__":
    raise SystemExit(main())
