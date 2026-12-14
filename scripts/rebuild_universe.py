# -*- coding: utf-8 -*-
"""rebuild_universe — 用 HKEX《List of Securities》重建股票池（含可賣空旗標）。

港版股票池的規則是**舊倉留下來的那條**（見 data/universe/manifest.json 的 rules）：
  keep_categories = Equity / Exchange Traded Products / Real Estate Investment Trusts
  exclude_subcategories = Depositary Receipts / Trading Only Securities
  只留 Trading Currency == HKD（RMB 櫃台 8xxxx 自然被排掉）
  窩輪(REIT 之外還有 Equity Derivatives/Warrants)、債卷 由 category 排除

以前這一步是手動跑舊腳本，池停在 2026-07-09；已除牌的代號會一直留在池裡，
騰訊的 K 線照样回傳，於是掃描器會拿「早就不能交易的老股」出信號。所以港版要有
一支可重跑的建池腳本，順帶把「可賣空 / 每手股數」一起落地（build_short_flags）。

用法：
  python scripts/rebuild_universe.py --xlsx data/universe/hkex_ListOfSecurities_latest.xlsx
  （會先備份舊的 hk_symbols.csv 成 hk_symbols_<舊 as-of>.csv，並把新 xlsx 轉成正式檔名）
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from core import hermes_core as hc  # noqa: E402
from scripts.build_short_flags import build as build_flags, _yn  # noqa: E402

KEEP_CATEGORIES = ["Equity", "Exchange Traded Products", "Real Estate Investment Trusts"]
EXCLUDE_SUBS = ["Depositary Receipts", "Trading Only Securities"]
CANON_XLSX = "hkex_ListOfSecurities.xlsx"


def sha256(p: str) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def parse(xlsx: str):
    import pandas as pd
    raw = pd.read_excel(xlsx, sheet_name=0, header=None, dtype=str)
    as_of = ""
    for r in range(min(4, len(raw))):
        cell = str(raw.iloc[r, 0])
        m = re.search(r"Updated as at\s+(\d{2})/(\d{2})/(\d{4})", cell)
        if m:
            as_of = f"{m.group(3)}-{m.group(2)}-{m.group(1)}"
            break
    hdr = next(r for r in range(6) if "Stock Code" in [str(c).strip() for c in raw.iloc[r]])
    cols = [str(c).strip() for c in raw.iloc[hdr]]
    df = raw.iloc[hdr + 1:].copy()
    df.columns = cols
    df = df.dropna(subset=["Stock Code"])
    df["stock_code"] = df["Stock Code"].astype(str).map(hc.normalize_stock_code)
    df = df[df["stock_code"].astype(bool)]
    df = df[df["Category"].isin(KEEP_CATEGORIES)]
    df = df[~df["Sub-Category"].isin(EXCLUDE_SUBS)]
    df = df[df["Trading Currency"].astype(str).str.strip().str.upper() == "HKD"]
    df["symbol"] = df["stock_code"].map(hc.hk_yahoo_symbol)
    df = df.drop_duplicates(subset=["symbol"], keep="first")
    out = pd.DataFrame({
        "stock_code": df["stock_code"],
        "symbol": df["symbol"],
        "name": df["Name of Securities"].astype(str).str.strip(),
        "category": df["Category"],
        "sub_category": df["Sub-Category"],
        "currency": df["Trading Currency"].astype(str).str.strip().str.upper(),
    })
    return out.reset_index(drop=True), as_of, df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--xlsx", default=os.path.join(ROOT, "data", "universe", CANON_XLSX))
    ap.add_argument("--universe-dir", default=os.path.join(ROOT, "data", "universe"))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    uni = args.universe_dir
    csv_path = os.path.join(uni, "hk_symbols.csv")
    import pandas as pd
    old = None
    if os.path.exists(csv_path):
        old = pd.read_csv(csv_path, dtype=str)
    new_df, as_of, rawdf = parse(args.xlsx)
    print(f"[universe] 新池 {len(new_df)} 檔（HKEX 名單 as-of {as_of}）", flush=True)
    if old is not None:
        oldset, newset = set(old["symbol"]), set(new_df["symbol"])
        print(f"  對照舊池 {len(oldset)} 檔：新增 {len(newset - oldset)}、剔除 {len(oldset - newset)}"
              f"（除牌/改類/非 HKD 計價）", flush=True)
    if args.dry_run:
        return

    if old is not None:
        bak = os.path.join(uni, "hk_symbols_prev.csv")
        if not os.path.exists(bak):          # 只留最早那份，重跑不會把舊池蓋掉
            shutil.copy2(csv_path, bak)
            print(f"  舊池備份 → {os.path.basename(bak)}", flush=True)
    canon = os.path.join(uni, CANON_XLSX)
    if os.path.abspath(args.xlsx) != canon:
        if os.path.exists(canon):
            shutil.copy2(canon, os.path.join(uni, "hkex_ListOfSecurities_prev.xlsx"))
        shutil.copy2(args.xlsx, canon)
    new_df.to_csv(csv_path, index=False, encoding="utf-8")

    # 可賣空 / 每手股數
    doc = build_flags(canon, uni)
    with open(os.path.join(uni, "short_eligible.json"), "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, separators=(",", ":"))
    print(f"[short] 可賣空 {doc['meta']['short_eligible']}/{doc['meta']['symbols']} 檔"
          f"（名單 as-of {doc['meta']['updated_as_at']}）", flush=True)

    # 中文簡稱：不在這裡抓（qt.gtimg.cn 報價主機本機實測會卡住/DNS 失敗）。
    # 新進池的代號等 stage1 跑完後用 `python scripts/update_cn_names.py --only-liquid --resume`
    # 從 kline 主機的 qt 區塊補，既穩又快，而且只補流動性池，不會白抓 3000 檔。
    cn_path = os.path.join(uni, "hk_names_cn.json")
    cn = json.load(open(cn_path, encoding="utf-8")) if os.path.exists(cn_path) else {}
    miss = [s for s in new_df["symbol"] if s not in cn]
    print(f"[names] 中文名目前 {len(cn)} 檔；池內尚缺 {len(miss)} 檔"
          f"（跑完 stage1 後用 scripts/update_cn_names.py --only-liquid --resume 補）", flush=True)

    man_path = os.path.join(uni, "manifest.json")
    man = json.load(open(man_path, encoding="utf-8")) if os.path.exists(man_path) else {}
    man.setdefault("sources", {})["hkex_list_of_securities_xlsx"] = (
        "https://www.hkex.com.hk/eng/services/trading/securities/securitieslists/ListOfSecurities.xlsx")
    man["rules"] = {"keep_categories": KEEP_CATEGORIES, "exclude_subcategories": EXCLUDE_SUBS,
                    "keep_currency": "HKD",
                    "pre_scan_generated_exclusions": man.get("rules", {}).get(
                        "pre_scan_generated_exclusions",
                        "30日平均成交額 < 1500萬港元，或 對不到 / 疑似已下市代號"),
                    "short_sell_and_board_lot": "data/universe/short_eligible.json（HKEX「Shortsell Eligible」欄 + Board Lot）"}
    man["hkex_updated_as_at"] = as_of
    man["updated_at_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    man["counts"] = {"symbols": int(len(new_df)),
                     "short_eligible": int(doc["meta"]["short_eligible"]),
                     "cn_names": int(len(cn))}
    files = {}
    for fn in [CANON_XLSX, "hk_symbols.csv", "short_eligible.json", "hk_names_cn.json"]:
        p = os.path.join(uni, fn)
        if os.path.exists(p):
            files[fn] = {"sha256": sha256(p), "bytes": os.path.getsize(p)}
    man["files"] = files
    with open(man_path, "w", encoding="utf-8") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=1)
    print(f"[manifest] 已更新 → {man_path}", flush=True)


if __name__ == "__main__":
    main()
