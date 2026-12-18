# -*- coding: utf-8 -*-
"""
預置名單快取：把各市場的清單源抓一遍寫進 data/cache/。

執行
  python scripts/seed_universe_cache.py          # 三市場全抓
  python scripts/seed_universe_cache.py us cn    # 隻抓指定市場

只抓「清單源」（TradingView 掃描／Nasdaq screener／HKEX 清單＋快照／新浪 A 股清單），
不抓日線，本機 Yahoo 不通也能跑。預置完記得把 data/cache/ 提交進仓库，
CI 才讀得到；之後每輪成功的 workflow 會自動刷新快取。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sources
from common import log, warn
from run_all import settings, load_config, save_universe


def seed_us(cfg):
    mcfg = cfg["us"]
    # 與管線相同優先序：TradingView 掃描第一順位，Nasdaq screener 備用。
    try:
        rows = sources.us_snapshot_tv(min_price=float(mcfg.get("min_price", 3)),
                                      min_mcap=float(mcfg.get("min_mcap", 0)))
    except Exception as e:  # noqa: BLE001
        warn(f"TradingView 掃描失敗（{e}），改用 Nasdaq screener")
        rows = sources.us_snapshot(min_price=float(mcfg.get("min_price", 3)),
                                   min_mcap=float(mcfg.get("min_mcap", 0)))
    if not rows:
        raise RuntimeError("TradingView 與 Nasdaq screener 都回空名單")
    save_universe("us", [{"symbol": r["symbol"], "name": r["name"],
                          "mcap": r.get("mcap"), "sector": r.get("sector")}
                         for r in rows])
    log(f"美股快取預置完成：{len(rows)} 檔")


def seed_hk(cfg):
    mcfg = cfg["hk"]
    core = (load_config("hk_core.json", {}) or {}).get("codes", [])
    min_amt = float(mcfg.get("min_amount", 0))
    cap = int(mcfg.get("universe_cap", 400))
    listing = sources.hk_listing()
    if not listing:
        raise RuntimeError("HKEX 清單為空")
    codes = [x["code"] for x in listing]
    names = {x["code"]: x["name"] for x in listing}
    snap = sources.hk_snapshot(codes)
    log(f"港股快照成功 {len(snap)}/{len(codes)} 檔")
    for c, v in snap.items():
        if v.get("name"):
            names[c] = v["name"]
    ranked = sorted(codes, key=lambda c: (snap.get(c) or {}).get("amount") or 0, reverse=True)
    universe = [c for c in ranked if ((snap.get(c) or {}).get("amount") or 0) >= min_amt][:cap]
    universe += [c for c in core if c not in universe]
    if len(universe) < 50:
        raise RuntimeError(f"港股樣本池過小（{len(universe)} 檔），快照覆蓋可能不足")
    save_universe("hk", [{"code": c, "name": names.get(c, c)} for c in universe])
    log(f"港股快取預置完成：{len(universe)} 檔")


def seed_cn(cfg):
    rows = sources.cn_listing()
    if not rows:
        raise RuntimeError("新浪 A 股清單為空")
    save_universe("cn", [{"symbol": r["symbol"], "name": r["name"],
                          "amount": r.get("amount")} for r in rows])
    log(f"A 股快取預置完成：{len(rows)} 檔")


SEEDERS = {"hk": seed_hk, "us": seed_us, "cn": seed_cn}


def main():
    markets = sys.argv[1:] or list(SEEDERS)
    cfg = settings()
    failed = []
    for m in markets:
        if m not in SEEDERS:
            warn(f"未知市場：{m}（可選：{'/'.join(SEEDERS)}）")
            continue
        try:
            SEEDERS[m](cfg)
        except Exception as e:  # noqa: BLE001
            warn(f"{m} 預置失敗：{e}")
            failed.append(m)
    if failed:
        log(f"失敗市場：{', '.join(failed)}（可單獨重跑）")
        sys.exit(1)


if __name__ == "__main__":
    main()