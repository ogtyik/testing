# -*- coding: utf-8 -*-
"""run_local — hk-all-scanner（港股版）本機一鍵跑：抓數 → 多 worker 掃描 → combine 出看板。

美股版靠 GitHub Actions（run_all.sh + 18 片 × 6 併發）；港版先在本地跑通，
所以這裡把同一條流水線包成一支腳本，Windows / PowerShell 可直接雙擊 run_board.bat。

用法：
  python run_local.py                       # 全量：五個引擎、整個港股池、產 site/ + 單檔看板
  python run_local.py --limit 120           # 前 120 檔（調參/試跑）
  python run_local.py --scanners vcp,momentum
  python run_local.py --shards 8 --workers 6
  python run_local.py --refresh-cache       # 忽略本地 K 線快取、一律重抓
  python run_local.py --standalone on       # 額外產 board-standalone.html（雙擊就能看）
  python run_local.py --universe-source local   # 不用共享池，改用倉內 HKEX 全名單自己篩
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import concurrent.futures as cf
import json
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from core import hermes_core as hc  # noqa: E402

# 2026-12-17：補上 bottom_base（底部橫盤）。此前清單硬編碼漏了它，
# 導致雲端跑出來只有 5 個引擎；bottom_base 啟用後下載深度會由 30mo 拉到 5y。
ALL_SCANNERS = "fake_breakout,pullback,vcp,head_shoulder,momentum,bottom_base"


def build_pool(cfg, universe_dir, apply_monthly: bool = True):
    manual = hc.load_manual_excludes(os.path.join(HERE, "config", "exclude_symbols.txt"))
    pool = hc.load_pool(universe_dir, manual, apply_monthly=apply_monthly)
    uni = cfg.get("universe") or {}
    if bool(uni.get("exclude_gem")) or bool(uni.get("exclude_etp")) or bool(uni.get("exclude_reit")):
        meta = hc.load_meta_map(universe_dir)
        keep = []
        for s in pool:
            m = meta.get(s) or {}
            if uni.get("exclude_gem") and m.get("board") == "GEM":
                continue
            if uni.get("exclude_etp") and m.get("kind") == "ETP":
                continue
            if uni.get("exclude_reit") and m.get("kind") == "REIT":
                continue
            keep.append(s)
        pool = keep
    return pool


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--universe-dir", default="data/universe")
    ap.add_argument("--cache-dir", default="data/cache/klines")
    ap.add_argument("--out-root", default="output")
    ap.add_argument("--site-dir", default="site")
    ap.add_argument("--shards", type=int, default=8)
    ap.add_argument("--workers", type=int, default=6, help="同時跑幾個 worker 行程")
    ap.add_argument("--fetch-workers", type=int, default=6, help="每個 worker 內部抓數執行緒數")
    ap.add_argument("--scanners", default=None,
                    help="逗號分隔；不傳則依 config 的 scanners.<name>.enabled（chanlun 預設關）")
    ap.add_argument("--limit", type=int, default=0, help="只掃前 N 檔（0＝全量）")
    ap.add_argument("--period", default=None)
    ap.add_argument("--standalone", default=os.environ.get("HERMES_BUILD_STANDALONE", "on"))
    ap.add_argument("--refresh-cache", action="store_true")
    ap.add_argument("--no-stage1", action="store_true", help="跳過 stage1（直接用池內全部代號）")
    ap.add_argument("--skip-stage1-write", action="store_true")
    ap.add_argument("--universe-source", default=os.environ.get("HK_UNIVERSE_SOURCE", ""),
                    choices=["", "shared", "local"],
                    help="股票池來源：shared（預設，讀 config）＝ogtyik/hk-data-share 月度可掃池；"
                         "local＝倉內 HKEX 全名單自己篩")
    ap.add_argument("--shared-universe-dir", default=os.environ.get("HK_SHARED_UNIVERSE_DIR", ""),
                    help="共享倉 data/universe 的路徑（預設讀 config 的 universe.shared_universe_dir）")
    args = ap.parse_args()

    os.chdir(HERE)

    # 先把共享池裝進來（校驗不過自動回落倉內池，並把原因印出來）。
    # 這一步會改寫 data/universe/hk_symbols.csv，並把倉內原池備份成 hk_symbols_local.csv。
    from scripts.stage_universe import stage as stage_universe
    st = stage_universe(source=args.universe_source, shared_dir=args.shared_universe_dir)
    print(f"[universe] source={st['source']} rows={st['rows']}"
          f" as_of={st.get('as_of') or '-'}｜{st.get('reason') or st.get('from') or ''}", flush=True)

    cfg = hc.load_config(args.config)
    stamp = hc.run_stamp()
    run_dir = os.path.join(args.out_root, stamp)
    shard_dir = os.path.join(run_dir, "shards")
    os.makedirs(shard_dir, exist_ok=True)

    # stage1 要看**完整池**（不扣月更排除池）；只有跳過 stage1 時才沿用上一輪的月更池，
    # 否則排除池會自我鎖死（上個月被排掉、這個月成交額變大的代號永遠回不來）。
    pool = build_pool(cfg, args.universe_dir, apply_monthly=bool(args.no_stage1))

    # ---- stage1：先只用 90 根日線算 20 日均成交額（港幣），把小流動性 / 拿不到資料的代號先排掉 ----
    #   2026-12-14 起股票池默認吃共享倉（ogtyik/hk-data-share，已過 1500 萬 HKD / 30 日），
    #   所以 stage1 這道 2000 萬 / 20 日相當於美股版的「掃描層二次流動性」；
    #   池源設 local 時，它就退回改之前那種「自己從全名單篩」的角色。
    uni_cfg = cfg.get("universe") or {}
    liq_min = float((cfg.get("liquidity") or {}).get("min_avg20d_hkd", 20_000_000))
    liq_days = int((cfg.get("liquidity") or {}).get("days", 20))
    if bool(uni_cfg.get("stage1_prefilter", True)):
        from scripts.stage1_liquidity import run_stage1
        pool, s1 = run_stage1(pool, cfg, args.universe_dir, args.cache_dir, args.fetch_workers,
                              refresh=args.refresh_cache, skip=bool(args.no_stage1))
        print(f"[stage1] 有資料 {s1['ok']}／{s1['total']} 檔｜20日均額≥{liq_min/1e4:,.0f} 萬港元 → {len(pool)} 檔"
              f"｜月更排除 {s1['excluded']} 檔（30日均額<{float(uni_cfg.get('monthly_exclude_min30d_hkd', 15000000))/1e4:,.0f} 萬港元或無資料）",
              flush=True)
        if not pool:
            print("[stage1] 沒有通過流動性的股票，結束", flush=True)
            return

    if args.limit:
        pool = pool[:args.limit]
    shards = hc.split_into_shards(pool, args.shards)
    print(f"[pool] {len(pool)} 檔 → {len(shards)} 片"
          f"（{', '.join(str(len(s)) for s in shards)}）｜池目錄 {args.universe_dir}", flush=True)

    paths = []
    for i, sh in enumerate(shards, 1):
        p = os.path.join(shard_dir, f"symbols_{i:02d}.txt")
        with open(p, "w", encoding="utf-8") as fh:
            fh.write("\n".join(sh) + "\n")
        paths.append(p)

    # 2026-12-19（與美股版同步）：2800.HK 基準只抓一次、所有 shard 共用。過去每個 worker
    # 各自 fetch_benchmark()，同一支 ETF 抓 N 次；被限流時還要走備援吃 30 秒 timeout。
    bench_file = None
    try:
        from core import momentum_lib as _ml
        _bm = cfg.get("benchmark") or {}
        _b = _ml.fetch_benchmark(str(_bm.get("symbol", "2800.HK")),
                                 period=str(_bm.get("period", "30mo")),
                                 cache_dir=str(_bm.get("cache_dir", "data/cache/benchmark")))
        if _b is not None and len(_b) >= 220:
            bench_file = os.path.join(shard_dir, "bench_hk.json")
            _ml._dump_bench(bench_file, _b)
            print(f"[bench] {_bm.get('symbol', '2800.HK')} {len(_b)} 根 -> {bench_file}", flush=True)
        else:
            print("[bench] 基準抓不到或不足 220 根，各 shard 自行嘗試（動量層可能退化）", flush=True)
    except Exception as exc:
        print(f"[bench] 基準抓取失敗：{exc!r}（各 shard 自行嘗試）", flush=True)

    t0 = time.time()
    logs = []

    def run_worker(i, sym_file):
        out = os.path.join(shard_dir, f"worker_{i:02d}.json")
        log = os.path.join(shard_dir, f"worker_{i:02d}.log")
        cmd = [sys.executable, "scanner_worker.py",
               "--shard-file", sym_file, "--out", out,
               "--config", args.config,
               "--cache-dir", args.cache_dir, "--workers", str(args.fetch_workers)]
        if bench_file:
            cmd += ["--bench-file", bench_file]
        # 2026-12-18：不指定 --scanners 就讓 worker 依 config 的 enabled 決定（chanlun 預設關）
        if args.scanners:
            cmd += ["--scanners", args.scanners]
        if args.period:
            cmd += ["--period", args.period]
        if args.refresh_cache:
            cmd += ["--refresh-cache"]
        with open(log, "w", encoding="utf-8") as fh:
            fh.write(" ".join(cmd) + "\n")
            fh.flush()
            r = subprocess.run(cmd, stdout=fh, stderr=subprocess.STDOUT, cwd=HERE)
        with open(log, encoding="utf-8") as fh:
            tail = fh.read().strip().splitlines()[-3:]
        return {"i": i, "rc": r.returncode, "out": out, "log": log, "tail": tail}

    with cf.ThreadPoolExecutor(max_workers=max(1, args.workers)) as ex:
        futs = [ex.submit(run_worker, i, p) for i, p in enumerate(paths, 1)]
        for f in cf.as_completed(futs):
            res = f.result()
            logs.append(res)
            print(f"[worker {res['i']:02d}] rc={res['rc']} {' | '.join(res['tail'])[:300]}", flush=True)

    dt = time.time() - t0
    print(f"[scan] 完成 {len(logs)} 個 worker，用時 {dt:.0f}s", flush=True)

    # 2026-12-19：K 線快取設天花板（孤兒檔 + 檔案數硬上限；逐檔根數已在寫入端裁剪）
    try:
        from scripts.prune_kline_cache import prune as _prune
        _prune(args.cache_dir, shard_dir, max_age_days=45, hard_cap=4000)
    except Exception as exc:
        print(f"[prune] 快取清理失敗（不影響本輪榜單）：{exc!r}", flush=True)

    cmd = [sys.executable, "combine.py", "--shards-dir", shard_dir,
           "--out-dir", args.site_dir, "--web-dir", "web",
           "--stamp", stamp, "--standalone", args.standalone]
    r = subprocess.run(cmd, cwd=HERE)
    print(f"[combine] rc={r.returncode} → {args.site_dir}/（看板：雙擊 site/start_board.bat 或直接開 site/board-standalone.html）",
          flush=True)
    summary = {"stamp": stamp, "pool": len(pool), "shards": len(shards),
               "worker_rc": {x["i"]: x["rc"] for x in logs}, "seconds": round(dt, 1),
               "site": args.site_dir}
    with open(os.path.join(run_dir, "run_summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1)
    # 給 downstream（workflow 的第二次 combine）一個確定的 stamp，不要讓它去 ls output/ 猜；
    # output/ 裡可能有歷史遺留的雜檔（例如舊版寫的 rotation-summary.txt），按名字排序會挑錯。
    stamp_file = os.path.join(args.out_root, ".last_stamp")
    with open(stamp_file, "w", encoding="utf-8") as fh:
        fh.write(stamp + "\n")
    print(json.dumps(summary, ensure_ascii=False))


if __name__ == "__main__":
    main()
