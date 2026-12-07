# -*- coding: utf-8 -*-
"""build_short_flags — 從 HKEX《List of Securities》解析「可賣空 / 每手股數」旗標。

港股跟美股最大的結構差異之一：**賣空只能做 HKEX 指定的「可賣空股票」**（Recognized
Short Selling Eligible / Designated Securities），不是所有股票都能借券做空。
掃描器會產出做空信號（假突破、雙底→右肩回調賣點），但那些是**形態信號**，
能不能真的建倉得看這張名單。

另外 `Board Lot`（每手股數）也是美股沒有的概念：港股下單以「手」為單位，
每手 100～5000 股不等，同一筆金額在不同標的對應的手數差異很大，看板列出來才不會
误以為可以買 0.5 股。

名單來源就是股票池本身那張 hkex_ListOfSecurities.xlsx（不打網路），
產出 data/universe/short_eligible.json：

  {"meta": {...}, "flags": {"0700.HK": {"short": true, "board_lot": 100}, ...}}

用法：
  python scripts/build_short_flags.py            # 讀 data/universe 下的 xlsx
  python scripts/build_short_flags.py --xlsx 路徑  # 換一份新的 ListOfSecurities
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
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from core import hermes_core as hc  # noqa: E402

OUT_NAME = "short_eligible.json"


def _yn(v) -> bool:
    return str(v or "").strip().upper() in {"Y", "YES", "TRUE", "1"}


def _lot(v):
    try:
        n = int(float(str(v).replace(",", "").strip()))
        return n if n > 0 else None
    except Exception:
        return None


def build(xlsx: str, universe_dir: str = "data/universe") -> dict:
    import pandas as pd
    df = pd.read_excel(xlsx, sheet_name=0, header=None, dtype=str)
    # 前兩列是標題與「Updated as at dd/mm/yyyy」，欄名在第 3 列
    as_of = ""
    for r in range(min(4, len(df))):
        m = re.search(r"Updated as at\s+(\d{2}/\d{2}/\d{4})", str(df.iloc[r, 0]))
        if m:
            d, mo, y = m.group(1).split("/")
            as_of = f"{y}-{mo}-{d}"
            break
    hdr = None
    for r in range(min(6, len(df))):
        cells = [str(c).strip() for c in df.iloc[r].tolist()]
        if "Stock Code" in cells:
            hdr = r
            break
    if hdr is None:
        raise SystemExit(f"找不到標題列（Stock Code）：{xlsx}")
    cols = {str(c).strip(): i for i, c in enumerate(df.iloc[hdr].tolist())}
    short_col = next((cols[k] for k in cols if "shortsell" in k.lower() or "short selling" in k.lower()), None)
    if short_col is None:
        raise SystemExit(f"这份 ListOfSecurities 没有 Shortsell Eligible 栏：{list(cols)}")
    lot_col = cols.get("Board Lot")
    cur_col = next((cols[k] for k in cols if "currency" in k.lower()), None)
    cat_col = cols.get("Category")
    # 旗標表要跟「會被掃描的池」一致：拿 hk_symbols.csv 當白名單，
    # 否則牛熊證(CBBC)、窩輪、債務項目也會寫進來（實測會多到 9000+ 筆）。
    try:
        pool = set(hc.load_universe_frame(universe_dir)["symbol"])
    except Exception:
        pool = set()

    flags: dict[str, dict] = {}
    n_short = 0
    for r in range(hdr + 1, len(df)):
        code = hc.normalize_stock_code(df.iloc[r, cols["Stock Code"]])
        if not code:
            continue
        sym = hc.hk_yahoo_symbol(code)
        if pool and sym not in pool:
            continue
        if cur_col is not None:
            cur = str(df.iloc[r, cur_col] or "").strip().upper()
            if cur and cur != "HKD":          # RMB 櫃台 / 其它計價不進旗標表
                continue
        if cat_col is not None:
            cat = str(df.iloc[r, cat_col] or "").strip().lower()
            # 債卷與衍生工具不需要旗標；ETP 與 REIT 要——牠們也在可賣空名單裡，
            # 而且確實會進掃描池（前一輪 two 筆「名單查無」就是 ETP）。
            if cat and any(k in cat for k in ("debt", "derivative", "warrant")):
                continue
        ok = _yn(df.iloc[r, short_col])
        flags[sym] = {"short": ok, "board_lot": _lot(df.iloc[r, lot_col]) if lot_col is not None else None}
        if ok:
            n_short += 1
    return {"meta": {"source": os.path.basename(xlsx), "updated_as_at": as_of,
                     "symbols": len(flags), "short_eligible": n_short,
                     "generated_at_utc": hc.now_utc()},
            "flags": flags}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", default=os.path.join(ROOT, "data", "universe", "hkex_ListOfSecurities.xlsx"))
    ap.add_argument("--universe-dir", default=os.path.join(ROOT, "data", "universe"))
    args = ap.parse_args()
    doc = build(args.xlsx, args.universe_dir)
    os.makedirs(args.universe_dir, exist_ok=True)
    out = os.path.join(args.universe_dir, OUT_NAME)
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps(doc["meta"], ensure_ascii=False))


if __name__ == "__main__":
    main()
