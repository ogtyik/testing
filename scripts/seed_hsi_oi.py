# -*- coding: utf-8 -*-
"""v5.22：seed 恒指期指 OI 日頻歷史（用戶 CCASS/flow hsi_oi_daily.csv，240 日）→
data/history/futures_oi_daily.csv（series=hsif）。merge：只取代 hsif 嗰啲日，其他 series 保留。

用法：
    python scripts/seed_hsi_oi.py --src "D:\\AI working place\\Doubao\\data get\\CCASS\\flow"
"""
from __future__ import annotations

import argparse
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from briefing import history as H  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", required=True)
    ap.add_argument("--parts", default="",
                    help="hsi_oi_parts 目錄（key,value 格式、逐日一檔；補 src 彙總冇嘅日）")
    a = ap.parse_args()
    rows = []
    with io.open(os.path.join(a.src, "hsi_oi_daily.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            rows.append([r["date"], "hsif", "恒指期貨",
                         r["total_oi"], r["oi_chg"], r["n_contract"]])
    if a.parts and os.path.isdir(a.parts):
        have = {r[0] for r in rows}
        for fn in sorted(os.listdir(a.parts)):
            if not (fn.startswith("oi_") and fn.endswith(".csv")):
                continue
            kv = {}
            with io.open(os.path.join(a.parts, fn), encoding="utf-8-sig") as f:
                for r in csv.reader(f):
                    if len(r) == 2 and r[0] != "key":
                        kv[r[0]] = r[1]
            d = (kv.get("date") or "").strip()
            oi = (kv.get("total_oi") or "").strip()
            if not d or not oi or d in have:
                continue
            rows.append([d, "hsif", "恒指期貨", oi,
                         (kv.get("oi_chg") or "0").strip(),
                         (kv.get("n_contract") or "").strip()])
    existing = []
    if H.FUT_OI_CSV.exists():
        with io.open(H.FUT_OI_CSV, encoding="utf-8-sig") as f:
            for r in csv.reader(f):
                if r and r[0] != "日期" and r[1] != "hsif":
                    existing.append(r)
    with io.open(H.FUT_OI_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "series", "名稱", "總OI", "日變化", "合約數"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) +
                    sorted(rows, key=lambda r: r[0]))
    print(f"seeded hsif {len(rows)} days (kept {len(existing)} other rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())