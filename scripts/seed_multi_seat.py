# -*- coding: utf-8 -*-
"""v5.23：seed 多股席位歷史＋股價（用戶 成果归档_20261211/09_原始流水_CCASS）。

每股 part*.csv（part_w0.csv 或 part700_w0/1/2.csv 等分片；
date,code,participant_id,participant_name,holding,pct_issued,pct_ccass）
取**每日 top-30 席位**（v5.25 M3：同 runner／backfill 口徑一致）merge 入
data/history/ccass_seats.csv（只取代嗰啲 code 嘅日，其他保留）；
_价格/<code>/px<code>.csv merge 入 stock_px.csv。

用法：
    python scripts/seed_multi_seat.py --src "D:\\AI working place\\Doubao\\data get\\CCASS\\成果归档_20261211\\09_原始流水_CCASS"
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
    a = ap.parse_args()
    seat_rows: list[list] = []
    codes: list[str] = []
    px_rows: list[list] = []
    for code_dir in sorted(os.listdir(a.src)):
        # v5.25（M4）：part*.csv glob——00700 嘅分片係 part700_w0/1/2.csv（唔係 part_w0.csv），
        # 之前只讀 part_w0.csv 會跳過 00700 → 佢嘅席位歷史得 seed_ccass700 嗰 10 日
        import glob as _glob
        parts = sorted(_glob.glob(os.path.join(a.src, code_dir, "part*.csv")))
        if not (code_dir.isdigit() and parts):
            continue
        codes.append(code_dir)
        by_date: dict[str, list] = {}
        for p in parts:
            with io.open(p, encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    by_date.setdefault(r["date"], []).append(r)
        for d, rows in by_date.items():
            rows.sort(key=lambda r: -float(r.get("holding") or 0))
            for r in rows[:30]:  # v5.25：top-30（散戶券商席位好多時喺 top-10 之外）
                seat_rows.append([d, code_dir, r["participant_id"],
                                  r["participant_name"], r["holding"], r["pct_issued"]])
        pxp = os.path.join(a.src, "_价格", code_dir, f"px{code_dir}.csv")
        if os.path.exists(pxp):
            with io.open(pxp, encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    px_rows.append([r["date"], code_dir, r["close"]])
    existing = []
    if H.CCASS_SEAT_CSV.exists():
        with io.open(H.CCASS_SEAT_CSV, encoding="utf-8-sig") as f:
            for r in csv.reader(f):
                if r and r[0] != "日期" and r[1] not in codes:
                    existing.append(r)
    with io.open(H.CCASS_SEAT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "參與者ID", "名稱", "持股", "佔比%"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) +
                    sorted(seat_rows, key=lambda r: (r[0], r[1])))
    ex_px = []
    if H.STOCK_PX_CSV.exists():
        keys = {(r[0], r[1]) for r in px_rows}
        with io.open(H.STOCK_PX_CSV, encoding="utf-8-sig") as f:
            ex_px = [r for r in csv.reader(f)
                     if r and r[0] != "日期" and (r[0], r[1]) not in keys]
    with io.open(H.STOCK_PX_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "收盤"])
        w.writerows(sorted(ex_px, key=lambda r: (r[1], r[0])) +
                    sorted(px_rows, key=lambda r: (r[1], r[0])))
    print(f"seeded seats {len(seat_rows)} rows for {codes}; px {len(px_rows)} rows")
    return 0


if __name__ == "__main__":
    sys.exit(main())