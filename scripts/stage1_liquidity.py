# -*- coding: utf-8 -*-
"""stage1_liquidity（港股版）— 用真實港幣成交額做流動性預篩 + 月更排除池。

規則沿用港版舊倉（hk-fake-break-out-scanner）：
  · 正式掃描入圍：20 個交易日平均成交額 ≥ 2000 萬港元
  · 月更排除池：30 個交易日平均成交額 < 1500 萬港元，或來源完全拿不到資料（疑似下市）
差別在資料源：舊倉用 Yahoo（本機被限流、而且 3033 檔裡 2326 檔 Yahoo 對不到），
港版改騰訊 qfq 日線，Amount 欄就是當日港幣成交額。
"""
from __future__ import annotations

import json
import os
import time

from core import hermes_core as hc

STAGE1_BARS = 90


def run_stage1(symbols, cfg, universe_dir="data/universe", cache_dir="data/cache/klines",
               workers=6, refresh=False, skip=False):
    """回傳 (通過流動性的代號清單, 統計 dict)。會寫：
      data/universe/monthly_excluded_symbols.json  （月更排除池，load_pool 會自動套用）
      data/universe/liquid_symbols_stage1.json     （本次 stage1 名冊與數值，除錯用）
    """
    liq_days = int((cfg.get("liquidity") or {}).get("days", 20))
    liq_min = float((cfg.get("liquidity") or {}).get("min_avg20d_hkd", 20_000_000))
    uni_cfg = cfg.get("universe") or {}
    excl_min = float(uni_cfg.get("monthly_exclude_min30d_hkd", 15_000_000))

    if skip:
        return list(symbols), {"total": len(symbols), "ok": len(symbols), "excluded": 0, "skipped": True}

    from concurrent.futures import ThreadPoolExecutor
    max_age = 0.0 if refresh else 24 * 30      # stage1 只用來排序流動性，30 天內的快取够用
    rows, missing = {}, []

    def work(sym):
        f, kind = hc.fetch_symbol(sym, count=STAGE1_BARS, cache_dir=cache_dir, max_age_hours=max_age)
        if f is None:
            return sym, None, kind
        return sym, f, kind

    with ThreadPoolExecutor(max_workers=max(1, int(workers))) as ex:
        for sym, f, kind in ex.map(work, symbols):
            if f is None:
                missing.append(sym)
                continue
            a20 = hc.trailing_avg_dollar_volume(f, liq_days)
            a30 = hc.trailing_avg_dollar_volume(f, 30)
            rows[sym] = {"symbol": sym, "avg20_hkd": round(a20, 2), "avg30_hkd": round(a30, 2),
                         "bars": int(len(f)), "last_date": hc.date_str(f.index[-1]),
                         "close": round(float(f["Close"].iloc[-1]), 4)}

    liquid = [s for s in symbols if rows.get(s) and rows[s]["avg20_hkd"] >= liq_min]
    small = [s for s, r in rows.items() if r["avg30_hkd"] < excl_min]
    generated = sorted(set(small) | set(missing))

    os.makedirs(universe_dir, exist_ok=True)
    stamp = hc.now_utc()
    payload = {
        "updated_at_utc": stamp,
        "thresholds": {"avg30_hkd_below": excl_min, "stage1_min_avg20_hkd": liq_min,
                       "source": "tencent hkfqkline (qfq) amount field"},
        "counts": {"symbols": len(symbols), "with_data": len(rows), "liquid": len(liquid),
                   "generated_exclusions": len(generated), "smallcap_symbols": len(small),
                   "missing_symbols": len(missing)},
        "generated_symbols": generated,
        "smallcap_symbols": sorted(small),
        "missing_symbols": sorted(missing),
        "rows": rows,
    }
    with open(os.path.join(universe_dir, "monthly_excluded_symbols.json"), "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(universe_dir, "liquid_symbols_stage1.json"), "w", encoding="utf-8") as fh:
        json.dump({"updated_at_utc": stamp, "liquid": liquid, "stats": payload["counts"]},
                  fh, ensure_ascii=False, separators=(",", ":"))
    stats = {"total": len(symbols), "ok": len(rows), "liquid": len(liquid),
             "excluded": len(generated), "missing": len(missing)}
    return liquid, stats
