# -*- coding: utf-8 -*-
"""v5.21：seed 00700 一年席位歷史＋股價（用戶 CCASS/flow archive）→ 散戶 vs 機構背離圖有基線。

用法：
    python scripts/seed_ccass700_history.py --src "D:\\AI working place\\Doubao\\data get\\CCASS\\flow"

讀 ccass700_daily.csv（date,code,participant_id,participant_name,holding,pct_issued,pct_ccass）
＋ px700.csv（date,open,close,high,low,vol）：
  - 席位行**merge** 入 data/history/ccass_seats.csv（只取代 00700 嗰啲日，其他 code/日保留）；
  - 股價寫 data/history/stock_px.csv（date,code,close，覆蓋）。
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
    ap.add_argument("--src", required=True, help="CCASS/flow 目錄")
    a = ap.parse_args()
    seat_rows = []
    _by_date: dict[str, list] = {}
    with io.open(os.path.join(a.src, "ccass700_daily.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            _by_date.setdefault(r["date"], []).append(r)
    # v5.25（M3）：top-30 截斷——同 runner／backfill／seed_multi_seat 口徑一致
    for d, rows in sorted(_by_date.items()):
        rows.sort(key=lambda r: -float(r.get("holding") or 0))
        for r in rows[:30]:
            seat_rows.append([d, r["code"], r["participant_id"],
                              r["participant_name"], r["holding"], r["pct_issued"]])
    # merge：保留其他 code/日嘅現有行，00700 用 archive 取代
    existing = []
    if H.CCASS_SEAT_CSV.exists():
        with io.open(H.CCASS_SEAT_CSV, encoding="utf-8-sig") as f:
            for r in csv.reader(f):
                if r and r[0] != "日期" and r[1] != "00700":
                    existing.append(r)
    with io.open(H.CCASS_SEAT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "參與者ID", "名稱", "持股", "佔比%"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) +
                    sorted(seat_rows, key=lambda r: (r[0], r[2])))
    px_rows = []
    with io.open(os.path.join(a.src, "px700.csv"), encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            px_rows.append([r["date"], "00700", r["close"]])
    px_rows.sort(key=lambda r: r[0])
    # v5.25（M12）：merge 唔係覆蓋——之前整個覆蓋會洗走其他 10 股股價
    ex_px = []
    if H.STOCK_PX_CSV.exists():
        with io.open(H.STOCK_PX_CSV, encoding="utf-8-sig") as f:
            for r in csv.reader(f):
                if r and r[0] != "日期" and r[1] != "00700":
                    ex_px.append(r)
    with io.open(H.STOCK_PX_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "收盤"])
        w.writerows(sorted(ex_px, key=lambda r: (r[1], r[0])) +
                    sorted(px_rows, key=lambda r: (r[1], r[0])))
    print(f"seeded: seats {len(seat_rows)} rows (00700) + kept {len(existing)} other rows; "
          f"px {len(px_rows)} days")
    return 0


if __name__ == "__main__":
    sys.exit(main())