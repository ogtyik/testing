import csv, io, os, sys, zipfile
from collections import defaultdict

src = r"C:\Users\Administrator\AppData\Local\Temp\cbbc2026"
out_dir = r"D:\AI working place\Doubao\data get"

# date -> counters
agg = defaultdict(lambda: {
    "bull_units": 0.0, "bear_units": 0.0,
    "bull_turn": 0.0, "bear_turn": 0.0,
    "bull_n": 0, "bear_n": 0,
    "all_turn": 0.0,
    "bull_close_units": 0.0,
})
rows_total = 0
files = sorted(f for f in os.listdir(src) if f.lower().endswith(".zip"))

for fn in files:
    path = os.path.join(src, fn)
    with zipfile.ZipFile(path) as z:
        for entry in z.namelist():
            if not entry.lower().endswith(".csv"):
                continue
            with z.open(entry) as fh:
                text = io.TextIOWrapper(fh, encoding="utf-16", errors="replace", newline="")
                rdr = csv.reader(text, delimiter="\t", quotechar='"')
                header = next(rdr)
                idx = {h.strip(): i for i, h in enumerate(header)}
                i_date = idx["Trade Date"]
                i_out = idx["No. of CBBC still out in market *"]
                i_turn = idx["Turnover"]
                i_und = idx["Underlying"]
                i_bb = idx["Bull/Bear"]
                for row in rdr:
                    rows_total += 1
                    if not row or len(row) < len(header) - 2:
                        continue
                    try:
                        d = row[i_date].strip()
                        und = row[i_und].strip()
                        bb = row[i_bb].strip()
                        out_units = float(row[i_out] or 0)
                        turn = float(row[i_turn] or 0)
                    except Exception:
                        continue
                    a = agg[d]
                    a["all_turn"] += turn
                    if und != "HSI":
                        continue
                    if bb == "Bull":
                        a["bull_units"] += out_units
                        a["bull_turn"] += turn
                        if out_units > 0:
                            a["bull_n"] += 1
                    elif bb == "Bear":
                        a["bear_units"] += out_units
                        a["bear_turn"] += turn
                        if out_units > 0:
                            a["bear_n"] += 1

print("files:", len(files), "rows scanned:", rows_total, "dates:", len(agg))

dates = sorted(agg)
out_path = os.path.join(out_dir, "恒指牛熊证比例_2026日频.csv")
with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "日期", "恒指牛证街货量(份)", "恒指熊证街货量(份)", "牛证街货占比(%)", "熊证街货占比(%)",
        "牛熊街货比(牛/熊)", "恒指牛证成交额(港元)", "恒指熊证成交额(港元)",
        "牛证成交占比(%)", "熊证成交占比(%)", "牛熊成交比(牛/熊)",
        "活跃牛证数目", "活跃熊证数目", "全部牛熊证成交额(港元)", "恒指占牛熊证成交比(%)",
    ])
    for d in dates:
        a = agg[d]
        bu, be = a["bull_units"], a["bear_units"]
        bt, et = a["bull_turn"], a["bear_turn"]
        us = bu + be
        ts = bt + et
        w.writerow([
            d,
            round(bu, 0), round(be, 0),
            round(bu / us * 100, 2) if us else "",
            round(be / us * 100, 2) if us else "",
            round(bu / be, 3) if be else "",
            round(bt, 0), round(et, 0),
            round(bt / ts * 100, 2) if ts else "",
            round(et / ts * 100, 2) if ts else "",
            round(bt / et, 3) if et else "",
            a["bull_n"], a["bear_n"],
            round(a["all_turn"], 0),
            round(ts / a["all_turn"] * 100, 2) if a["all_turn"] else "",
        ])

print("written:", out_path, "rows:", len(dates))
print("first:", dates[0], "last:", dates[-1])