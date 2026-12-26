"""scanner_worker（港股版）— 單 shard 統一掃描入口。

抓一次 30mo 日線（騰訊回傳即前復權 qfq；core 內的復權倍率恒為 1），
五個掃描器各自選池、切片、跑偵測器，輸出 worker JSON。

與美股版的差異（港版口徑）：
  · 抓數走 core.hermes_core 的「騰訊 → 東方財富」路徑，帶本地快取（data/cache/klines），
    調參重跑時不再打網路。
  · 股票池只有一份（data/universe，HKEX ListOfSecurities）；美股版的 universe_a／universe_b
    在港版保留成別名、都指向同一份，所以美股版配置寫法照抄也能跑。
  · 流動性門檻＝20 日均成交額 ≥ 2000 萬港元（用來源給的真實成交額，不是復權價 × 成交量）。
  · K 線輸出的長天期均線欄是 ma250（美股版是 ma200）。
  · 動量基準＝盈富基金 2800.HK（取代 SPY）。

用法:
  python scanner_worker.py --shard-file symbols_01.txt --out output/STAMP/shards/worker_01.json
  python scanner_worker.py --symbols 0700,0005,2800 --out w.json
  可選: --config config/scan_config.yaml
        --scanners fake_breakout,pullback,vcp,head_shoulder,momentum
        --max-symbols N --period 30mo --cache-dir data/cache/klines --workers 6 --refresh-cache
"""

from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import datetime as _dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core import hermes_core as hc  # noqa: E402

SCANNER_MODULES = {
    "fake_breakout": "scanners.fake_breakout",
    "pullback": "scanners.pullback",
    "vcp": "scanners.vcp",
    "head_shoulder": "scanners.head_shoulder",
    "momentum": "scanners.momentum",
    "bottom_base": "scanners.bottom_base",   # 2026-12-07 自美股版移植
    "chanlun": "scanners.chanlun",           # 2026-12-18 自美股版移植（預設關閉，見 config）
}

# 港版只有一份股票池；universe_a / universe_b 保留為別名，讓美股版的 pool 寫法照舊可用
POOL_DIRS = {"universe": "data/universe", "universe_a": "data/universe", "universe_b": "data/universe"}
POOL_FALLBACKS = {"universe": "data/universe"}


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


def _read_symbol_list(path):
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out.append(hc.hk_yahoo_symbol(line) if not line.upper().endswith(".HK") else line.upper())
    return out


def build_kline(df, ma_long: int = 250):
    """命中股票的 K 線（前復權）+ 長天期均線。港版欄位名是 ma250。"""
    d = {"dates": [], "o": [], "h": [], "l": [], "c": [], "v": [], f"ma{ma_long}": []}
    closes = df["Close"].astype(float)
    ma = closes.rolling(int(ma_long)).mean()
    key = f"ma{int(ma_long)}"
    for idx, row in df.iterrows():
        d["dates"].append(hc.date_str(idx))
        d["o"].append(round(float(row["Open"]), 4))
        d["h"].append(round(float(row["High"]), 4))
        d["l"].append(round(float(row["Low"]), 4))
        d["c"].append(round(float(row["Close"]), 4))
        v = row.get("Volume")
        d["v"].append(int(v) if v == v and v is not None else 0)
        m = ma.loc[idx]
        d[key].append(round(float(m), 4) if m == m else None)
    return d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shard-file")
    ap.add_argument("--symbols", help="逗號分隔（0700 或 0700.HK），覆蓋 shard-file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--scanners", default=None,
                    help="逗號分隔；不傳則依 config 的 scanners.<name>.enabled（預設只跑開啟的引擎）")
    ap.add_argument("--period", default=None)
    ap.add_argument("--max-symbols", type=int, default=0)
    ap.add_argument("--offline-pkl", default=None,
                    help="用 pickle 的 {sym: OHLCV} 取代網路抓數（驗證／離線用）")
    ap.add_argument("--kline-out-dir", default=None,
                    help="另存命中股票 kline 單檔（combine 也能直接讀 worker 內嵌的）")
    ap.add_argument("--bench-file", default=None,
                    help="共用的基準 K 線 JSON（run_local.py 抓一次給所有 shard 用，避免每片重抓 2800.HK）")
    ap.add_argument("--cache-dir", default=os.environ.get("HERMES_KLINE_CACHE", "data/cache/klines"))
    ap.add_argument("--workers", type=int, default=int(os.environ.get("HERMES_FETCH_WORKERS", "6")))
    ap.add_argument("--refresh-cache", action="store_true", help="忽略快取、一律重抓")
    args = ap.parse_args()

    cfg = hc.load_config(args.config)
    period = args.period or cfg.get("stage2_period", "30mo")
    ma_long = int(cfg.get("ma_long", 250))
    # 2026-12-18 自美股版移植：沒顯式傳 --scanners 時，以 config 的 scanners.<name>.enabled 為準
    # （chanlun 預設 false：程式保留，但不進掃描清單）。顯式傳了就照使用者指定。
    if args.scanners:
        enabled = [s for s in args.scanners.split(",") if s.strip() in SCANNER_MODULES]
    else:
        enabled = [n for n in SCANNER_MODULES
                   if bool((cfg.get("scanners") or {}).get(n, {}).get("enabled", True))]
    # 2026-12-07 複核修復：下載深度取啟用掃描器的最大週期——bottom_base 要 5y 切片
    #   （70% 跌幅＋歷史高點）；日後若有人傳短 --period 會靜默縮窗，這裡對齊到啟用者最深
    #   （只升不降；显式 --period 仍照使用者指定）。
    if not args.period:
        _pm = getattr(hc, "PERIOD_MONTHS", {}) or {}
        _cur_m = float(_pm.get(period, 0.0))
        for _s in enabled:
            _p = (cfg.get("scanners") or {}).get(_s, {}).get("period")
            _v = float(_pm.get(_p, 0.0))
            if _v > _cur_m:
                period, _cur_m = _p, _v
    mods = {}
    for name in enabled:
        import importlib
        mods[name] = importlib.import_module(SCANNER_MODULES[name])

    if args.symbols:
        shard_symbols = [hc.hk_yahoo_symbol(x) for x in
                         (s.strip() for s in args.symbols.split(",")) if x.strip()]
    elif args.shard_file:
        shard_symbols = _read_symbol_list(args.shard_file)
    else:
        ap.error("need --shard-file or --symbols")
    if args.max_symbols:
        shard_symbols = shard_symbols[:args.max_symbols]

    # 每個掃描器自己的池（pool 可寫 "universe" 或沿用 "universe_a+universe_b" 聯集寫法）
    manual = hc.load_manual_excludes(os.path.join("config", "exclude_symbols.txt"))
    pool_sets = {}
    pool_errors = {}
    for name in enabled:
        pool_key = cfg["scanners"].get(name, {}).get("pool", "universe")
        dirs = [POOL_DIRS.get(k.strip(), "data/universe")
                for k in str(pool_key).split("+") if k.strip()] or ["data/universe"]
        merged, errs = [], []
        seen_dirs = set()
        for d in dirs:
            if d in seen_dirs:
                continue
            seen_dirs.add(d)
            try:
                merged += hc.load_pool(d, manual)
            except FileNotFoundError as exc:
                errs.append(str(exc))
        if not merged:
            pool_errors[name] = "; ".join(errs)
            pool_sets[name] = set(shard_symbols)  # 退化：shard 全跑
        else:
            if errs:
                pool_errors[name] = "; ".join(errs)
            pool_sets[name] = set(merged)

    names = sorted(set(shard_symbols))

    # ---- 動量基準（港版＝盈富基金 2800.HK）----
    bench = None
    bm_cfg = cfg.get("benchmark") or {}
    if getattr(args, "bench_file", None) and os.path.exists(args.bench_file):
        # 2026-12-19：run_local.py 抓一次、N 個 shard 共用同一個 benchmark 檔
        try:
            from core import momentum_lib as _ml
            bench = _ml.load_bench_file(args.bench_file)
            if bench is not None:
                print(f"[benchmark] 由 {os.path.basename(args.bench_file)} 載入 {len(bench)} 根"
                      f"（省掉本片重複抓基準）", flush=True)
        except Exception as exc:
            print(f"[benchmark] 載入 {args.bench_file} 失敗，退回自行抓取：{exc!r}", flush=True)
            bench = None
    if bench is None and ("momentum" in enabled or bool(bm_cfg.get("enabled", False))):
        if args.offline_pkl:
            # 離線重放不聯網：過去這裡會白等 30~40 秒抓基準
            print("[benchmark] 離線重放不聯網抓基準（要基準請給 --bench-file）", flush=True)
        else:
            try:
                from core import momentum_lib as _ml
                bench = _ml.fetch_benchmark(str(bm_cfg.get("symbol", "2800.HK")),
                                            period=str(bm_cfg.get("period", period)),
                                            cache_dir=str(bm_cfg.get("cache_dir", "data/cache/benchmark")))
            except Exception as exc:  # 基準抓不到：動量引擎照跑（REL 欄為 None），不拖垮整輪
                print(f"[benchmark] 基準抓取失敗：{exc!r}", flush=True)
                bench = None

    # 2026-12-26：基準交易日清單（快取新鮮度口徑用）。抓不到基準就空 → 退回日曆天。
    ref_dates = hc.ref_dates_from_index(bench.index) if bench is not None else []
    max_missing = int((cfg.get("kline_cache") or {}).get("max_missing_sessions", 0))

    if args.offline_pkl:
        frames = load_offline_frames(args.offline_pkl)
        frames = {s: frames[s] for s in names if s in frames}
        unresolved = {}
    else:
        unresolved = {}
        kc_cfg = cfg.get("kline_cache") or {}
        _fresh_days = 0 if (args.refresh_cache or not bool(kc_cfg.get("enabled", True))) \
            else int(kc_cfg.get("freshness_days", 4))
        # 2026-12-26：新鮮度改「交易日口徑」——以基準（2800.HK）最後一根為市場真值，
        # 數這檔缺幾個交易日。舊版只看日曆天（<=4），「個股停在 12-21、市場已到 12-24」
        # 會被判成新鮮 → 整輪 0 請求、看板日期卡住（美股版同一份邏輯的鏡像）。
        kinds: dict = {}
        frames = hc.download_daily(names, period=period, report=unresolved,
                                   cache_dir=args.cache_dir, workers=args.workers,
                                   max_age_hours=0.0 if args.refresh_cache else hc.CACHE_MAX_AGE_HOURS,
                                   freshness_days=_fresh_days, ref_dates=ref_dates,
                                   max_missing_sessions=max_missing, kinds=kinds)
        ref_note = (f"｜基準 {ref_dates[-1]} 容忍缺 {max_missing} 根"
                    if ref_dates else "｜無基準，退回日曆天口徑")
        print(f"[cache] 命中 {kinds.get('cache', 0)}｜重抓 {kinds.get('tencent', 0)}"
              f"｜備援 {kinds.get('eastmoney', 0)}｜退回舊快取 {kinds.get('stale', 0)}"
              f"｜無資料 {kinds.get('empty', 0) + kinds.get('error', 0)}{ref_note}", flush=True)

    # 2026-12-26：全池「最後一根 bar」直方圖 → combine 用它算 as_of（多數票）。
    # 舊版 combine 只在「命中股」的 klines 裡取 max，0 命中時直接填今天，會掩蓋資料落後。
    last_dates: dict = {}
    for _s in frames:
        try:
            _d = str(frames[_s].index[-1])[:10]
        except Exception:
            continue
        last_dates[_d] = last_dates.get(_d, 0) + 1
    if last_dates:
        _top = sorted(last_dates.items(), key=lambda kv: (-kv[1], kv[0]))[:3]
        print("[data] 全池最後一根 " + "、".join(f"{d}×{n}" for d, n in _top), flush=True)
        if ref_dates:
            _behind = []
            for _s, _df in frames.items():
                try:
                    _d = _dt.date.fromisoformat(str(_df.index[-1])[:10])
                except Exception:
                    continue
                if hc.missing_sessions(_d, ref_dates) > max_missing:
                    _behind.append(_s)
            _behind.sort()
            if _behind:
                print(f"[data] 仍落後基準 {len(_behind)}/{len(frames)} 檔（例："
                      f"{'、'.join(_behind[:5])}）", flush=True)

    liq_days = int(cfg.get("liquidity", {}).get("days", 20))
    liq_cfg = cfg.get("liquidity", {})
    liq_min = float(liq_cfg.get("min_avg20d_hkd", liq_cfg.get("min_avg20d_usd", 20_000_000)))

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
            # 2026-12-16（自美股版移植）：子形態可宣告自己的長窗口（head_shoulder.double_top.period='2y'）。
            # 只多切一份 frame 給那條分支，主路徑仍吃 sc['period']。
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

    # klines：命中股票（前復權 + MA250），嵌進 worker JSON
    klines = {}
    hit_syms = sorted({h["symbol"] for lst in hits.values() for h in lst})
    for sym in hit_syms:
        raw = frames.get(sym)
        if raw is None:
            continue
        adj = hc.make_adjusted(hc.slice_period(raw, period))
        klines[sym] = build_kline(adj, ma_long)
        if args.kline_out_dir:
            os.makedirs(args.kline_out_dir, exist_ok=True)
            with open(os.path.join(args.kline_out_dir, f"{sym}.json"), "w", encoding="utf-8") as fh:
                json.dump({"symbol": sym, **klines[sym]}, fh, ensure_ascii=False, separators=(",", ":"))

    # 做空的 position 分含 ma 權重 0.30。根數不足（新股／長期停牌，長 frame < ma_period+slope）
    # 時該分項會缺，分數上限掉到 70——正常情況不該發生，所以缺了就報。
    _fb_short = [h for h in (hits.get("fake_breakout") or [])
                 if str(h.get("direction")) in ("做空", "short")]
    if _fb_short:
        _miss_ma = sum(1 for h in _fb_short if (h.get("detail") or {}).get("pos_f_ma") is None)
        if _miss_ma:
            _pos = ((cfg.get("scanners", {}) or {}).get("fake_breakout", {}) or {}).get("position", {}) or {}
            print(f"[warn] fake_breakout 做空 {_miss_ma}/{len(_fb_short)} 筆缺 MA 壓制分"
                  f"（ma_period={_pos.get('ma_period')}+slope={_pos.get('ma_slope_bars')}；"
                  f"多為上市不足根數）", flush=True)

    # ---- 全池動量原始值（百分位要在 combine 算，因為那是橫截面排名）----
    mom_pool = {}
    if bench is not None or "momentum" in enabled:
        from core import momentum_lib as _ml
        for sym in downloaded:
            try:
                base = hc.select_base(frames[sym], "adjusted")
                mom_pool[sym] = _ml.pool_stats(base, bench, sma_n=ma_long)
            except Exception:
                continue

    out = {
        "generated_at_utc": hc.now_utc(),
        "market": "HK",
        "currency": "HKD",
        "ma_long": ma_long,
        "benchmark": (None if bench is None else
                      {"symbol": str(cfg.get("benchmark", {}).get("symbol", "2800.HK")),
                       "bars": int(len(bench)), "last_date": str(bench.index[-1])[:10]}),
        "mom_pool": mom_pool,
        "period": period,
        "scanners": enabled,
        "shard_symbols": len(shard_symbols),
        "downloaded_symbols": len(downloaded),
        "miss_symbols": [s for s in names if s not in frames],
        # 2026-12-26：全池最後一根直方圖（combine 用它算 as_of 多數票），
        # 旧版 combine 只在命中股的 klines 里取 max，0 命中時直接填今天。
        "last_dates": last_dates,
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
