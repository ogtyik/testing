"""replay_from_site — 用已產出看板的 K 線快取重跑引擎（不抓網路），用來預覽 marks 幾何改動的結果。

用途：改了掃描器的画框/標記後，不必等 CI，也能把新的 marks 灌回同一批股票資料，
產生可比較的新 site/。注意這是開發/預覽路徑：股票池與流動性改用快取 K 線自己算，
與 CI 的抓數口徑不完全相同，命中數只作參考。

用法:
  python tools/replay_from_site.py --site "D:\\new\\us-all-scanner-46391765784\\site" \
         --out output/replay --shards 6
  python combine.py --shards-dir output/replay/shards --out-dir _scratch/site_new --web-dir web --stamp replay
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import glob
import importlib
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd  # noqa: E402

from core import hermes_core as hc  # noqa: E402

SCANNER_MODULES = {
    "fake_breakout": "scanners.fake_breakout",
    "pullback": "scanners.pullback",
    "vcp": "scanners.vcp",
    "head_shoulder": "scanners.head_shoulder",
    "momentum": "scanners.momentum",
    "bottom_base": "scanners.bottom_base",
    "chanlun": "scanners.chanlun",
}


def load_site_klines(site_dir: str) -> dict:
    out = {}
    for fp in glob.glob(os.path.join(site_dir, "data", "klines", "*.json")):
        d = json.load(open(fp, encoding="utf-8"))
        sym = d.get("symbol") or os.path.basename(fp)[:-5].rstrip("~")
        n = len(d.get("dates", []))
        df = pd.DataFrame({
            "Date": pd.to_datetime(d["dates"]),
            "Open": d["o"], "High": d["h"], "Low": d["l"], "Close": d["c"], "Volume": d["v"],
        })
        df = df.dropna(subset=["Close"]).set_index("Date")
        if len(df) != n:
            d = {**d, "dates": [hc.date_str(i) for i in df.index]}
        out[sym] = {"df": df, "kline": d}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True, help="既有 site/ 目錄（含 data/klines）")
    ap.add_argument("--out", default="output/replay")
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--scanners", default=",".join(SCANNER_MODULES))
    ap.add_argument("--shards", type=int, default=6)
    ap.add_argument("--min-avg20d", type=float, default=15_000_000,
                    help="港版口徑：30 日均成交額門檻用港元的 1500 萬（美股版是 2000 萬美元）")
    a = ap.parse_args()

    cfg = hc.load_config(a.config)
    enabled = [s for s in a.scanners.split(",") if s.strip() in SCANNER_MODULES]
    mods = {n: importlib.import_module(SCANNER_MODULES[n]) for n in enabled}
    kls = load_site_klines(a.site)
    print(f"載入快取 K 線 {len(kls)} 檔")

    # 動量基準：港版＝盈富基金 2800.HK（抓得到就一併算 REL20/60/120，抓不到就留 None，結構照樣重放）
    bench = None
    if "momentum" in enabled or (cfg.get("benchmark") or {}).get("enabled"):
        try:
            from core import momentum_lib as _ml
            bench = _ml.fetch_benchmark(str((cfg.get("benchmark") or {}).get("symbol", "2800.HK")),
                                        period=str((cfg.get("benchmark") or {}).get("period", "2y")),
                                        cache_dir=str((cfg.get("benchmark") or {}).get("cache_dir",
                                                                                      "data/cache/benchmark")))
        except Exception as exc:  # noqa: BLE001
            print(f"  [benchmark] 基準抓不到，REL 欄留空：{exc!r}")
            bench = None

    syms = sorted(kls)
    per = max(1, a.shards)
    chunks = [syms[i::per] for i in range(per)]
    sh_dir = os.path.join(a.out, "shards")
    os.makedirs(sh_dir, exist_ok=True)

    mom_pool = {}
    from core import momentum_lib as _ml
    for sym in syms:
        try:
            mom_pool[sym] = _ml.pool_stats(kls[sym]["df"], bench)
        except Exception:  # noqa: BLE001
            continue

    for ci, chunk in enumerate(chunks, 1):
        hits = {n: [] for n in enabled}
        stats = {n: {"pool_in_shard": 0, "liquid": 0, "too_few_bars": 0, "hits": 0, "gated": []}
                 for n in enabled}
        out_k = {}
        for sym in chunk:
            df = kls[sym]["df"]
            adv = hc.trailing_avg_dollar_volume(df, 20)
            for name in enabled:
                mod, st = mods[name], stats[name]
                sc = cfg["scanners"].get(name, {})
                st["pool_in_shard"] += 1
                if adv < a.min_avg20d:
                    continue
                st["liquid"] += 1
                dfp = hc.slice_period(df, sc.get("period", mod.DEFAULT_PERIOD))
                # 子形態自帶長窗口（head_shoulder.double_top.period）時多切一份，只餵那條分支
                long_df = None
                _lp = getattr(mod, "btdt_long_period", None)
                if callable(_lp):
                    _per = _lp(sc)
                    if _per and _per != str(sc.get("period", mod.DEFAULT_PERIOD)):
                        long_df = hc.slice_period(df, _per)
                if len(dfp) < int(getattr(mod, "MIN_BARS", 120)):
                    st["too_few_bars"] += 1
                    st["gated"].append({"symbol": sym, "valid_bars": len(dfp)})
                    continue
                try:
                    if name == "momentum":
                        got = mod.scan_symbol(sym, dfp, sc, bench=bench) or []
                    elif long_df is not None:
                        got = mod.scan_symbol(sym, dfp, sc, long_df=long_df) or []
                    else:
                        got = mod.scan_symbol(sym, dfp, sc) or []
                except Exception as exc:  # noqa: BLE001
                    st.setdefault("errors", []).append({"symbol": sym, "error": repr(exc)[:200]})
                    continue
                for h in got:
                    h.setdefault("symbol", sym)
                    h["scanner"] = name
                    h.setdefault("band", hc.liquidity_band(adv))
                    h.setdefault("avg_20d_dollar_volume", round(adv, 2))
                hits[name].extend(got)
                st["hits"] += len(got)
        for name in enabled:
            for h in hits[name]:
                k = kls.get(h["symbol"], {}).get("kline")
                if k:
                    out_k[h["symbol"]] = {kk: vv for kk, vv in k.items() if kk != "symbol"}
        payload = {
            "generated_at_utc": hc.now_utc(), "period": "cache", "scanners": enabled,
            "shard_symbols": len(chunk), "downloaded_symbols": len(chunk), "miss_symbols": [],
            "pool_errors": {}, "stats": stats, "hits": hits, "klines": out_k,
            "benchmark": (None if bench is None else
                          {"symbol": str((cfg.get("benchmark") or {}).get("symbol", "2800.HK")),
                           "bars": int(len(bench)), "last_date": str(bench.index[-1])[:10]}),
            "mom_pool": {s: mom_pool[s] for s in chunk if s in mom_pool},
            "replay_note": "tools/replay_from_site.py：K 線取自 site/data/klines，命中數僅供 marks 預覽比對",
        }
        with open(os.path.join(sh_dir, f"worker_{ci:02d}.json"), "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, separators=(",", ":"))
        print(f"  shard {ci:02d}: {len(chunk)} 檔 → " +
              ", ".join(f"{n}={stats[n]['hits']}" for n in enabled))
    print(f"完成 → {sh_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
