"""scanner_worker — 單 shard 統一掃描入口。

抓一次 2y 日線（auto_adjust=False，core 內本地換算前復權），
各掃描器各自選池、切片、跑偵測器，輸出 worker JSON。

用法:
  python scanner_worker.py --shard-file symbols_01.txt --out output/STAMP/shards/worker_01.json
  python scanner_worker.py --symbols AAPL,EBAY --out w.json --offline-pkl shard_01_data.pkl
  可選: --config config/scan_config.yaml --scanners fake_breakout,pullback,vcp,head_shoulder,momentum,bottom_base
        --max-symbols N --period 2y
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
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import hermes_core as hc  # noqa: E402
from core import registry  # noqa: E402

SCANNER_MODULES = registry.SCANNER_MODULES

# universe_b 自 2026-12-14 起不再拉取，且 2026-12-16 已從倉庫/發佈檔實際刪除
# （原本與 universe_a 幾乎完全重複，純死重）；配置只有 universe_a。
# 這裡保留鍵名只是為了讓舊 config 報「檔案不存在」而不是 KeyError。
POOL_DIRS = {"universe_a": "data/universe_a", "universe_b": "data/universe_b"}
POOL_FALLBACKS = {
    "universe_a": "data/universe_a",
    "universe_b": "data/universe_b",
}


def load_offline_frames(pkl_path):
    import pandas as pd
    obj = pd.read_pickle(pkl_path)
    frames = {}
    if isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(v, pd.DataFrame):
                f = hc._normalize_frame(v)
                if f is not None:
                    frames[str(k)] = f
    return frames


def build_kline(df):
    """OHLCV + MA200 → 前端用的 columnar JSON。

    2026-12-14：原本逐列 iterrows（5y×近千檔時是上百萬次 Python 迴圈），改成 numpy
    直取；輸出的 key 順序與捨入位數完全不變，前端與單檔版不需改。
    """
    closes = df["Close"]
    ma200 = closes.rolling(200).mean().to_numpy()
    vol = df["Volume"].to_numpy() if "Volume" in df.columns else None
    n = len(df)

    def col(name):
        return [round(float(x), 4) for x in df[name].to_numpy()]

    return {
        "dates": [hc.date_str(x) for x in df.index],
        "o": col("Open"), "h": col("High"), "l": col("Low"), "c": col("Close"),
        "v": ([int(x) if x == x else 0 for x in vol] if vol is not None else [0] * n),
        "ma200": [None if m != m else round(float(m), 4) for m in ma200],
    }


def _last_date_hist(frames: dict) -> dict:
    """{YYYY-MM-DD: 檔數}，只保留 top 8，worker JSON 體積可忽略。"""
    hist: dict = {}
    for df in frames.values():
        if df is None or df.empty:
            continue
        d = hc.date_str(df.index[-1])
        hist[d] = hist.get(d, 0) + 1
    return dict(sorted(hist.items(), key=lambda kv: -kv[1])[:8])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard-file")
    ap.add_argument("--symbols", help="逗號分隔，覆蓋 shard-file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--scanners", default=None,
                    help="逗號分隔；省略時以 config 的 scanners[*].enabled 為準（registry.enabled_names）")
    ap.add_argument("--period", default=None)
    ap.add_argument("--max-symbols", type=int, default=0)
    ap.add_argument("--offline-pkl", default=None,
                    help="用 pickle 的 {sym: OHLCV} 取代網路抓數（驗證/離線用）")
    ap.add_argument("--kline-out-dir", default=None,
                    help="另存命中股票 kline 單檔（combine 也能直接讀 worker 內嵌的）")
    ap.add_argument("--bench-file", default=None,
                    help="共用的基準 K 線 JSON（run_all.sh 抓一次給所有 shard 用，避免每片重抓 SPY）")
    ap.add_argument("--cache-dir", default=None,
                    help="本地 K 線快取目錄（預設吃 config kline_cache.dir，即 data/cache/klines）")
    ap.add_argument("--no-cache", action="store_true",
                    help="忽略 K 線快取、全部重抓（除錯用；CI 不要用，等於回到每輪全量下載）")
    args = ap.parse_args()

    cfg = hc.load_config(args.config)
    period = args.period or cfg.get("stage2_period", "2y")
    # 2026-12-14：--scanners 給定時照用（run_all 會傳），否則完全聽 config 的 enabled
    _req = ([s.strip() for s in args.scanners.split(",") if s.strip()]
            if args.scanners else registry.enabled_names(cfg))
    enabled = [s for s in registry.ORDER if s in set(_req) and s in SCANNER_MODULES]
    unknown = sorted(set(_req) - set(SCANNER_MODULES))
    if unknown:
        print(f"[worker] 忽略未知掃描器：{','.join(unknown)}", flush=True)
    mods = {}
    for name in enabled:
        import importlib
        mods[name] = importlib.import_module(SCANNER_MODULES[name])

    # 2026-12-05：下載深度取「要求週期 ∨ 各掃描器週期」的最大值——
    # bottom_base 需要 5y 歷史（70% 跌幅關要看得到真正的歷史高點；2y 窗會把
    # 「2 年前重挫、其後一直在低檔打底」的股票全部擋掉），其他掃描器照樣
    # 按自己的 period 切片（2y/10mo 等）不受影響，只是下載深一點。
    _pm = hc.PERIOD_MONTHS
    _sc = cfg.get("scanners") or {}          # 2026-12-06（魔搭複核）：cfg 缺 scanners 區時不 KeyError
    _cands = [(float(_pm.get(str(period), 24.2)), str(period))]
    for name in enabled:
        _p = str(_sc.get(name, {}).get("period", mods[name].DEFAULT_PERIOD))
        if _p not in _pm:
            print(f"[worker] 警告：掃描器 {name} 的 period '{_p}' 不在 PERIOD_MONTHS，"
                  f"下載深度以 2y 計", flush=True)
        _cands.append((float(_pm.get(_p, 24.2)), _p))
    period = max(_cands)[1]

    if args.symbols:
        shard_symbols = [s.strip() for s in args.symbols.split(",") if s.strip()]
        yahoo_alias = {}
    elif args.shard_file:
        shard_symbols = [l.strip() for l in open(args.shard_file, encoding="utf-8") if l.strip() and not l.startswith("#")]
        # 2026-12-19：make_shards 會在同目錄落 yahoo_map.json（BRK.A→BRK-A 這種類股代號），
        # 有就照它下載，沒有就退回舊的「. → -」推導（單機手動跑不受影響）。
        yahoo_alias = {}
        _ym = os.path.join(os.path.dirname(os.path.abspath(args.shard_file)), "yahoo_map.json")
        if os.path.exists(_ym):
            try:
                _raw = json.load(open(_ym, encoding="utf-8"))
                _want = set(shard_symbols)
                yahoo_alias = {k: str(v) for k, v in _raw.items() if k in _want and v}
            except Exception as exc:
                print(f"[worker] yahoo_map.json 讀取失敗（改用推導）：{exc!r}", flush=True)
        if yahoo_alias:
            print(f"[worker] Yahoo 代號對照 {len(yahoo_alias)} 檔（例："
                  f"{next(iter(yahoo_alias.items()))}）", flush=True)
    else:
        ap.error("need --shard-file or --symbols")
    if args.max_symbols:
        shard_symbols = shard_symbols[:args.max_symbols]

    # 每個掃描器自己的池（2026-12-14 起只有單一真源 universe_a ← ogtyik/data-share）
    #   pool 可寫 "universe_a"（預設）；"universe_a+universe_b" 舊寫法仍認得，但 universe_b 目錄已刪
    manual = hc.load_manual_excludes(os.path.join("config", "exclude_symbols.txt"))
    pool_sets = {}
    pool_errors = {}
    for name in enabled:
        pool_key = cfg["scanners"].get(name, {}).get("pool", "universe_a")
        dirs = [POOL_DIRS.get(k.strip(), POOL_DIRS["universe_a"])
                for k in str(pool_key).split("+") if k.strip()] or [POOL_DIRS["universe_a"]]
        merged, errs = [], []
        for d in dirs:
            try:
                merged += hc.load_pool(d, manual)
            except FileNotFoundError as exc:
                errs.append(str(exc))
        if not merged:
            pool_errors[name] = "; ".join(errs)
            pool_sets[name] = set(shard_symbols)  # 退化：shard 全跑
        else:
            if errs:
                pool_errors[name] = "; ".join(errs)   # 部分池缺檔：用抓到的那部分，並記进 meta
            pool_sets[name] = set(merged)

    names = sorted(set(shard_symbols))
    # ---- 動量基準（SPY）：只有開了 momentum 或 benchmark.enabled 才抓 ----
    bench = None
    bm_cfg = cfg.get("benchmark") or {}
    if args.bench_file and os.path.exists(args.bench_file):
        # 2026-12-19：run_all.sh 抓一次、18 個 shard 共用同一個 benchmark 檔
        try:
            from core import momentum_lib as _ml
            bench = _ml.load_bench_file(args.bench_file)
            if bench is not None:
                print(f"[benchmark] 由 {os.path.basename(args.bench_file)} 載入 {len(bench)} 根"
                      f"（省掉本片重複抓 SPY）", flush=True)
        except Exception as exc:
            print(f"[benchmark] 載入 {args.bench_file} 失敗，退回自行抓取：{exc!r}", flush=True)
            bench = None
    if bench is None and ("momentum" in enabled or bool(bm_cfg.get("enabled", False))):
        if args.offline_pkl:
            # 離線重放（本機 debug / pkl 回放）不聯網：過去這裡會白等 30~40 秒抓 SPY
            print("[benchmark] 離線重放不聯網抓基準（要基準請給 --bench-file）", flush=True)
        else:
            try:
                from core import momentum_lib as _ml
                bench = _ml.fetch_benchmark(str(bm_cfg.get("symbol", "SPY")),
                                            period=str(bm_cfg.get("period", "2y")),
                                            cache_dir=str(bm_cfg.get("cache_dir", "data/cache/benchmark")))
            except Exception as exc:  # 基準抓不到：動量引擎照跑（REL 欄為 None），不拖垮整輪
                print(f"[benchmark] 基準抓取失敗：{exc!r}", flush=True)
                bench = None

    if args.offline_pkl:
        frames = load_offline_frames(args.offline_pkl)
        frames = {s: frames[s] for s in names if s in frames}
        unresolved = {}
    else:
        unresolved = {}
        # ---- 本地 K 線快取（配合 GitHub Actions cache 做跨日增量）----
        #   2026-12-19：過去每輪 1433 檔全部重抓 5y，是 8 分 33 秒裡最大的一塊。
        #   三段式：新鮮的直接用（0 請求）／過期的只抓 last_date 之後的增量／沒快取的全量。
        kc_cfg = cfg.get("kline_cache") or {}
        use_cache = bool(kc_cfg.get("enabled", True)) and not getattr(args, "no_cache", False)
        cache_dir = str(getattr(args, "cache_dir", None) or kc_cfg.get("dir", "data/cache/klines"))
        max_bars = int(kc_cfg.get("max_bars", 1400))
        fresh_days = int(kc_cfg.get("freshness_days", 4))
        frames = {}
        if not use_cache:
            frames = hc.download_daily(names, period=period, report=unresolved,
                                       alias=yahoo_alias)
        else:
            from core import kline_cache as kc
            st0 = kc.dir_stats(cache_dir)
            # 2026-12-26：新鮮度改「交易日口徑」——以基準（SPY）最後一根為市場真值，
            # 數這檔缺幾個交易日。舊版只看日曆天（<=4），「個股停在 12-21、市場已到 12-24」
            # 會被判成新鮮 → 整輪 0 請求、榜單日期卡住。沒抓到基準才退回日曆天。
            max_missing = int(kc_cfg.get("max_missing_sessions", 0))
            ref_index = bench.index if (bench is not None and len(bench)) else None
            fresh, stale, absent = kc.partition(names, cache_dir, fresh_days,
                                                ref_index=ref_index,
                                                max_missing_sessions=max_missing)
            ref_note = (f"｜基準 {str(ref_index[-1])[:10]} 容忍缺 {max_missing} 根"
                        if ref_index is not None else "｜無基準，退回日曆天口徑")
            print(f"[cache] 命中 {len(fresh)}｜過期 {len(stale)}｜無快取 {len(absent)}"
                  f"｜目錄 {st0['files']} 檔 {st0['mb']}MB（{cache_dir}）{ref_note}", flush=True)
            frames.update(fresh)
            if stale:
                # 增量起點取最早的那個（通常全部同一天），一次 batch 覆蓋，append 時去重
                starts = sorted(kc.next_day(d) for d in stale.values())
                inc = {}
                try:
                    inc = hc.download_daily(list(stale), period=period, report=None,
                                            alias=yahoo_alias, start=starts[0], allow_empty=True)
                except Exception as exc:
                    print(f"[cache] 增量抓取失敗，沿用舊快取：{exc!r}", flush=True)
                for s, old in stale.items():
                    merged = kc.append(old, inc.get(s), max_bars)
                    frames[s] = merged
                    if s in inc:
                        kc.write(cache_dir, s, merged, max_bars)
                print(f"[cache] 增量補到 {len(inc)}／{len(stale)} 檔", flush=True)
            if absent:
                got = hc.download_daily(absent, period=period, report=unresolved,
                                        alias=yahoo_alias)
                for s, df in got.items():
                    frames[s] = df
                    kc.write(cache_dir, s, df, max_bars)
                print(f"[cache] 全量寫入 {len(got)}／{len(absent)} 檔", flush=True)
            # 增量失敗的 stale 已由舊快取頂著（frames 已填），不算缺失
            # 補完再量一次：還有幾檔落後基準（Yahoo 慢/停牌/退市），印出來方便事後判斷
            if ref_index is not None and frames:
                behind = sorted(
                    s for s, df in frames.items()
                    if df is not None and len(df)
                    and kc.missing_sessions(df.index[-1], ref_index) > max_missing)
                if behind:
                    head = "、".join(behind[:5])
                    print(f"[cache] 補完仍落後基準 {len(behind)}／{len(frames)} 檔"
                          f"（例：{head}）", flush=True)

    liq_days = int(cfg.get("liquidity", {}).get("days", 20))
    liq_min = float(cfg.get("liquidity", {}).get("min_avg20d_usd", 20_000_000))

    hits = {name: [] for name in enabled}
    stats = {name: {"pool_in_shard": 0, "liquid": 0, "too_few_bars": 0, "hits": 0, "gated": []}
             for name in enabled}
    downloaded = sorted(frames)

    for name, mod in mods.items():
        sc = cfg["scanners"].get(name, {})
        adjust = hc.scanner_adjust_mode(cfg, name)
        base_cache = {}
        for sym in downloaded:
            if sym not in pool_sets[name]:
                continue
            st = stats[name]
            st["pool_in_shard"] += 1
            raw = frames[sym]
            adv = hc.trailing_avg_dollar_volume(raw, liq_days)
            if adv < liq_min:
                continue
            st["liquid"] += 1
            ck = (sym, adjust)
            if ck not in base_cache:
                base_cache[ck] = hc.select_base(raw, adjust)
            df = hc.slice_period(base_cache[ck], sc.get("period", mod.DEFAULT_PERIOD))
            # 2026-12-15：子形態可宣告自己的長窗口（head_shoulder.double_top.period='2y'）。
            # 只多切一份 frame 給那條分支，主路徑／fallback 仍吃 sc['period']（8mo）。
            long_df = None
            _lp = getattr(mod, "btdt_long_period", None)
            if callable(_lp):
                _per = _lp(sc)
                if _per and _per != str(sc.get("period", mod.DEFAULT_PERIOD)):
                    long_df = hc.slice_period(base_cache[ck], _per)
            min_bars = int(getattr(mod, "MIN_BARS", 120))
            if len(df) < min_bars:
                st["too_few_bars"] += 1
                st["gated"].append({"symbol": sym, "valid_bars": len(df)})
                continue
            try:
                if name == "momentum":
                    got = mod.scan_symbol(sym, df, sc, bench=bench) or []
                elif long_df is not None:
                    got = mod.scan_symbol(sym, df, sc, long_df=long_df) or []
                else:
                    got = mod.scan_symbol(sym, df, sc) or []
            except Exception as exc:  # 單股失敗不拖垮 worker
                st.setdefault("errors", []).append({"symbol": sym, "error": repr(exc)[:200]})
                continue
            for h in got:
                h.setdefault("symbol", sym)
                h["scanner"] = name
                h.setdefault("band", hc.liquidity_band(adv))
                h.setdefault("avg_20d_dollar_volume", round(adv, 2))
            hits[name].extend(got)
            st["hits"] += len(got)

    # klines：命中股票（前復權 + MA200），嵌進 worker JSON
    # 2026-12-14：圖表深度用 kline_period（預設 2y），與下載深度 period（5y）解耦。
    kline_period = str(cfg.get("kline_period") or period)
    if kline_period not in hc.PERIOD_MONTHS:
        print(f"[worker] 警告：kline_period '{kline_period}' 不在 PERIOD_MONTHS，回退為 2y", flush=True)
        kline_period = "2y"
    klines = {}
    hit_syms = sorted({h["symbol"] for lst in hits.values() for h in lst})
    for sym in hit_syms:
        raw = frames.get(sym)
        if raw is None:
            continue
        adj = hc.make_adjusted(hc.slice_period(raw, kline_period))
        klines[sym] = build_kline(adj)
        if args.kline_out_dir:
            os.makedirs(args.kline_out_dir, exist_ok=True)
            with open(os.path.join(args.kline_out_dir, f"{sym}.json"), "w", encoding="utf-8") as fh:
                json.dump({"symbol": sym, **klines[sym]}, fh, ensure_ascii=False, separators=(",", ":"))

    # ---- 全池動量原始值（百分位要在 combine 算，因為那是橫截面排名）----
    mom_pool = {}
    if bench is not None or "momentum" in enabled:
        from core import momentum_lib as _ml
        for sym in downloaded:
            try:
                base = hc.select_base(frames[sym], "adjusted")
                mom_pool[sym] = _ml.pool_stats(base, bench)
            except Exception:
                continue

    out = {
        "generated_at_utc": hc.now_utc(),
        "benchmark": (None if bench is None else
                      {"symbol": str(cfg.get("benchmark", {}).get("symbol", "SPY")),
                       "bars": int(len(bench)), "last_date": str(bench.index[-1])[:10]}),
        "mom_pool": mom_pool,
        "period": period,
        "kline_period": kline_period,
        # 每檔最後一根的日期分布：combine 用它算穩健 as_of（多數票），避免單一異常
        # 未來日期把整榜的 days_since 帶歪（2026-12-14 audit P0-4）。
        "last_dates": _last_date_hist(frames),
        "scanners": enabled,
        "shard_symbols": len(shard_symbols),
        "downloaded_symbols": len(downloaded),
        "miss_symbols": [s for s in names if s not in frames],
        "pool_errors": pool_errors,
        "stats": stats,
        "unresolved": unresolved,
        "hits": hits,
        "klines": klines,
    }
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(",", ":"))
    print(json.dumps({k: out[k] for k in ("shard_symbols", "downloaded_symbols")} |
                     {"stats": {n: s["hits"] for n, s in stats.items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
