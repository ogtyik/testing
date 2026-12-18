"""tools/build_chan_marks.py — 把纏論做成「指標圖層」的離線預計算。

為什麼要有這個檔案
------------------
原本纏論是第 7 個「引擎」：只有它自己挑中的股票才有筆／線段／中樞／買賣點可看。
使用者要的是**指標**：任何一個引擎的圖表，只要勾「纏論指標」就看得到同樣的東西，
預設不勾。所以這裡對 site/data/klines 裡的每一檔 K 線先跑一次結構，
把標記存成 data/chan_marks.json（key=代碼），前端在勾選時才載入、疊到圖上。

口徑
----
完全複用 scanners/chanlun.py 的 production 參數（P_DEFAULT）與同一組畫法：
  筆（_mark_bi）／線段（_mark_seg）／中樞（_mark_centers）／歷史買賣點（_past_marks）。
差別只有兩個：
  1. role 前面加 chan_（chan_bi / chan_seg / chan_center / chan_signal），
     前端才能把它們歸到「纏論指標」這一個獨立圖層，跟引擎自己的標記分開；
  2. live_keys 傳空集合 —— 指標層不屬於任何引擎，沒有「今天的實盤信號」要避重。

用法
----
python tools/build_chan_marks.py --klines site/data/klines --out site/data/chan_marks.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import chan_lib                      # noqa: E402
from scanners import chanlun as CL             # noqa: E402

ROLE_MAP = {"bi": "chan_bi", "seg": "chan_seg", "center": "chan_center", "signal": "chan_signal"}


def load_df(path: str) -> pd.DataFrame | None:
    with open(path, encoding="utf-8") as fh:
        d = json.load(fh)
    if not d.get("dates") or len(d["dates"]) < 60:
        return None
    idx = pd.to_datetime(d["dates"])
    df = pd.DataFrame({"Date": idx, "Open": d["o"], "High": d["h"], "Low": d["l"],
                       "Close": d["c"], "Volume": d["v"]})
    return df.reset_index(drop=True)


def marks_for(df: pd.DataFrame, P: dict) -> list[dict]:
    res = chan_lib.analyze(df, P)
    out: list[dict] = []
    out += CL._mark_bi(res, P)
    out += CL._mark_seg(res, P)
    out += CL._mark_centers(res, P)
    out += CL._past_marks(df, res, P, set())
    for m in out:
        m["role"] = ROLE_MAP.get(m.get("role"), "chan_signal")
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--klines", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    P = CL._p({})
    files = sorted(f for f in os.listdir(args.klines) if f.endswith(".json"))
    if args.limit:
        files = files[:args.limit]
    data: dict[str, list] = {}
    n_sig = 0
    for k, fn in enumerate(files, 1):
        sym = os.path.splitext(fn)[0]
        try:
            df = load_df(os.path.join(args.klines, fn))
            if df is None:
                continue
            ms = marks_for(df, P)
            if ms:
                data[sym] = ms
                n_sig += sum(1 for m in ms if m.get("role") == "chan_signal")
        except Exception as exc:                       # 單檔壞掉不連坐全部
            print(f"warn: {sym} {exc}", file=sys.stderr)
        if k % 50 == 0:
            print(f"  {k}/{len(files)} …", file=sys.stderr)

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(",", ":"))
    size = os.path.getsize(args.out)
    print(json.dumps({"symbols": len(data), "signals": n_sig, "bytes": size}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
