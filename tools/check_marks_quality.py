"""check_marks_quality — 對 site/data/results.json 的畫框品質做斷言（改掃描器後的回歸檢查）。

檢查：
  1) rect 價差 <0.5%（細長條，箱體無意義）
  2) rect 日期跨度 > max_bars（默认 60；VCP 收縮框另限 90）
  3) VCP 收縮框互相重疊 / 起點相同
  4) VCP contractions 深度未做到 1 位小數嚴格遞減
用法: python tools/check_marks_quality.py [site/data/results.json] [--klines-dir site/data/klines]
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
import os
import re
from collections import defaultdict

NARROW_PCT = 0.005
MAX_BARS_DEFAULT = 60
MAX_BARS_VCP = 90


def load_klines(kdir):
    out = {}
    if not os.path.isdir(kdir):
        return out
    for fn in os.listdir(kdir):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(kdir, fn)
        try:
            d = json.load(open(p, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        if d.get("symbol"):
            out[d["symbol"]] = d
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("results", nargs="?", default="site/data/results.json")
    ap.add_argument("--klines-dir", default="")
    a = ap.parse_args()
    kdir = a.klines_dir or os.path.join(os.path.dirname(a.results), "klines")
    data = json.load(open(a.results, encoding="utf-8"))
    kl = load_klines(kdir)
    hits = data["hits"]

    narrow, wide, overlap, same_start, nondec = [], [], [], [], []
    rect_count = 0
    for h in hits:
        marks = h.get("marks") or []
        rects = [m for m in marks if m.get("type") == "rect"]
        rect_count += len(rects)
        k = kl.get(h["symbol"])
        dates = k["dates"] if k else []
        pos = {d: i for i, d in enumerate(dates)}

        for m in rects:
            p1, p2 = m.get("p1"), m.get("p2")
            if p1 and p2:
                band = abs(p2 - p1) / max(abs(p1), abs(p2), 1e-9)
                if band < NARROW_PCT:
                    narrow.append((h["scanner"], h["symbol"], round(band * 100, 3), m.get("label")))
            if dates and m.get("d1") in pos:
                i = pos[m["d1"]]
                j = pos.get(m.get("d2"), len(dates) - 1)
                span = j - i + 1
                lim = MAX_BARS_VCP if h["scanner"] == "vcp" else MAX_BARS_DEFAULT
                if span > lim:
                    wide.append((h["scanner"], h["symbol"], span, round(float(m.get("label") or 0) if False else 0, 0) or str(m.get("label"))[:22]))

        if h["scanner"] != "vcp":
            continue
        cons = [m for m in rects if re.match(r"^\d+\s*次收縮", str(m.get("label") or ""))]
        cons.sort(key=lambda m: str(m.get("d1")))
        for x, y in zip(cons, cons[1:]):
            if x.get("d2") and y.get("d1") and str(y["d1"]) <= str(x["d2"]):
                overlap.append((h["symbol"], x.get("d1"), x.get("d2"), y.get("d1"), y.get("d2")))
            if x.get("d1") == y.get("d1"):
                same_start.append((h["symbol"], x.get("d1")))
        seq = (h.get("detail") or {}).get("contractions") or []
        for x, y in zip(seq, seq[1:]):
            if float(y) >= float(x):
                nondec.append((h["symbol"], seq))
                break

    print(f"命中 {len(hits)} 條｜rect {rect_count} 個｜K 線快取 {len(kl)} 檔")
    for name, lst in (("價差<0.5% 的細長條", narrow), (f"跨度過長(>{MAX_BARS_DEFAULT}/{MAX_BARS_VCP}根)", wide),
                      ("VCP 收縮框重疊", overlap), ("VCP 收縮框同起點", same_start),
                      ("VCP 深度未嚴格遞減", nondec)):
        print(f"  {name}: {len(lst)}")
        for x in lst[:8]:
            print("      ", x)
    bad = sum(len(x) for x in (narrow, wide, overlap, same_start, nondec))
    print("=" * 60)
    print("ALL PASS：畫框品質斷言全過" if bad == 0 else f"FAIL：{bad} 項待處理")
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
