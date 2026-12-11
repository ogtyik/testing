# -*- coding: utf-8 -*-
"""v5.20：由用戶 CCASS/flow/short_parts 存檔一次seed 沽空歷史（z-score／相對倍数由第一天就有基線）。

用法：
    python scripts/seed_short_history.py --src "D:\\AI working place\\Doubao\\data get\\CCASS\\flow\\short_parts"

讀 short_YYYYMMDD.csv（date,code,name,short_shares,short_value,total_shares,total_value,flag）
同 mkt_YYYYMMDD.csv（date,n_sec_traded,market_turnover,market_shares,total_short_value,short_ratio_pct），
**覆蓋寫** data/history/short_selling.csv 同 market_short.csv（同日重跑覆蓋；runner 日頻 append
接喺後面——seed 係一次性动作，跑咗就唔好再跑，唔係會清甩 runner append 咗嘅日）。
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
    ap.add_argument("--src", required=True, help="short_parts 目錄")
    a = ap.parse_args()
    short_rows: list[list] = []
    mkt_rows: list[list] = []
    for fn in sorted(os.listdir(a.src)):
        if not fn.startswith("short_") or not fn.endswith(".csv"):
            continue
        ymd = fn[6:14]
        date = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
        with io.open(os.path.join(a.src, fn), encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                tv = float(r.get("total_value") or 0)
                sv = float(r.get("short_value") or 0)
                short_rows.append([
                    date, r.get("code"), r.get("name"),
                    int(float(r.get("short_shares") or 0)), int(sv),
                    int(float(r.get("total_shares") or 0)), int(tv),
                    round(sv / tv * 100, 2) if tv else None,
                    r.get("flag") or ""])
        mp = os.path.join(a.src, fn.replace("short_", "mkt_"))
        if os.path.exists(mp):
            with io.open(mp, encoding="utf-8-sig") as f:
                for r in csv.DictReader(f):
                    mkt_rows.append([r.get("date"), r.get("n_sec_traded"),
                                     r.get("market_turnover"),
                                     r.get("total_short_value"),
                                     r.get("short_ratio_pct")])
    short_rows.sort(key=lambda x: (x[0], x[1]))
    mkt_rows.sort(key=lambda x: x[0])
    with io.open(H.SHORT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "名稱", "沽空股數", "沽空金額", "總成交股數",
                    "總成交金額", "沽空比率%", "標記"])
        w.writerows(short_rows)
    with io.open(H.MARKET_SHORT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "成交證券數", "市場成交額", "沽空金額", "沽空比率%"])
        w.writerows(mkt_rows)
    print(f"seeded: short {len(short_rows)} rows / market {len(mkt_rows)} days")
    return 0


if __name__ == "__main__":
    sys.exit(main())