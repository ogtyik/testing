#!/usr/bin/env python
"""prune_kline_cache.py — 給 K 線快取設天花板，避免 Actions cache 無限長大。

三種會讓快取膨脹的情況，這裡各有一道閘：
  1. 逐日 append 不裁剪 → 由寫入端的 max_bars 處理（每檔固定 <= max_bars 根）。
  2. 代號池變動（新股／退市／改名）留下的孤兒檔 → 不在本輪 shard 清單、且 max-age-days
     天沒被更新過的，直接刪。
  3. 池子本身變大（今天 1433 檔、明年 2000 檔）→ 硬上限 hard-cap，超了按 mtime 由舊到新刪。

支援兩種檔案格式（自動判斷）：美股 `<SYM>.json.gz`、港股 `<SYM>.json`。

用法（run_all.sh / run_local.py 已接好，跑在 worker 之後）：
    python scripts/prune_kline_cache.py --dir data/cache/klines \
        --shards-dir output/<STAMP>/shards --max-age-days 45 --hard-cap 4000
"""
from __future__ import annotations

import argparse
import glob
import os
import sys
import time


def _cache_files(d: str) -> list:
    return [fn for fn in os.listdir(d) if fn.endswith((".json.gz", ".json"))]


def _stem(fn: str) -> str:
    for suf in (".json.gz", ".json"):
        if fn.endswith(suf):
            return fn[: -len(suf)]
    return fn


def _stats(d: str) -> dict:
    files, size = 0, 0
    if d and os.path.isdir(d):
        for fn in _cache_files(d):
            files += 1
            try:
                size += os.path.getsize(os.path.join(d, fn))
            except OSError:
                pass
    return {"files": files, "bytes": size, "mb": round(size / 1024 / 1024, 2)}


def union_from_shards(shards_dir: str) -> set:
    """從 symbols_*.txt 重建本輪 union。"""
    out = set()
    for fp in glob.glob(os.path.join(shards_dir, "symbols_*.txt")):
        try:
            for line in open(fp, encoding="utf-8"):
                s = line.strip()
                if s:
                    out.add(s)
        except Exception:
            continue
    return out


def prune(d: str, shards_dir: str | None = None, max_age_days: int = 45,
          hard_cap: int = 4000, dry_run: bool = False) -> dict:
    """執行清理，回 {before, after, orphan, cap}。CLI 與 run_local.py 共用這一個入口。"""
    if not d or not os.path.isdir(d):
        return {"skipped": True, "dir": d}
    before = _stats(d)
    now = time.time()
    pool = union_from_shards(shards_dir) if shards_dir else None
    pool_norm = {s.replace(".", "_").replace("/", "_") for s in pool} if pool is not None else None

    removed_orphan = 0
    for fn in _cache_files(d):
        stem = _stem(fn)
        fp = os.path.join(d, fn)
        try:
            age_d = (now - os.path.getmtime(fp)) / 86400.0
        except OSError:
            continue
        if pool_norm is not None and stem not in pool_norm and age_d > max_age_days:
            if not dry_run:
                try:
                    os.remove(fp)
                except OSError:
                    continue
            removed_orphan += 1

    removed_cap = 0
    files = _cache_files(d)
    # 升級遺留：同一代號同時有 .json.gz 與舊明文 .json 時，刪掉明文那份
    #（2026-12-19 港股快取改成 gzip；不刪的話 CI cache 會白白多背一份約 10 倍大的舊檔）
    removed_dup = 0
    names = set(files)
    for fn in files:
        if fn.endswith(".json.gz"):
            continue
        if fn + ".gz" in names:
            if not dry_run:
                try:
                    os.remove(os.path.join(d, fn))
                except OSError:
                    continue
            removed_dup += 1
    if removed_dup:
        files = _cache_files(d)
    if len(files) > hard_cap:
        files.sort(key=lambda fn: os.path.getmtime(os.path.join(d, fn)))
        for fn in files[: len(files) - hard_cap]:
            if not dry_run:
                try:
                    os.remove(os.path.join(d, fn))
                except OSError:
                    continue
            removed_cap += 1

    after = _stats(d)
    removed_bench = _prune_benchmark_cache(d, keep=10, dry_run=dry_run)
    print(f"[prune] {before['files']} 檔 {before['mb']}MB → {after['files']} 檔 {after['mb']}MB"
          f"（孤兒 -{removed_orphan}，超上限 -{removed_cap}，舊明文 -{removed_dup}"
          f"{'，dry-run 未實際刪除' if dry_run else ''}）", flush=True)
    if removed_bench:
        print(f"[prune] 基準快取（每日一份）清掉 {removed_bench} 份，只留最近 10 份", flush=True)
    if pool is not None:
        print(f"[prune] 本輪池 {len(pool)} 檔｜快取 {after['files']} 檔｜上限 {hard_cap} 檔", flush=True)
    return {"before": before, "after": after, "orphan": removed_orphan, "cap": removed_cap,
            "bench": removed_bench}


def _prune_benchmark_cache(cache_dir: str, keep: int = 10, dry_run: bool = False) -> int:
    """基準快取是 `<symbol>_<YYYY-MM-DD>.json`，每天一份、永不覆蓋——不清就會一直長。
    只留最近 keep 份（按 mtime），其餘刪掉。"""
    bench_dir = os.path.join(os.path.dirname(os.path.normpath(cache_dir)), "benchmark")
    if not os.path.isdir(bench_dir):
        return 0
    files = [fn for fn in os.listdir(bench_dir) if fn.endswith(".json")]
    if len(files) <= keep:
        return 0
    files.sort(key=lambda fn: os.path.getmtime(os.path.join(bench_dir, fn)))
    removed = 0
    for fn in files[: len(files) - keep]:
        if not dry_run:
            try:
                os.remove(os.path.join(bench_dir, fn))
            except OSError:
                continue
        removed += 1
    return removed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="data/cache/klines")
    ap.add_argument("--shards-dir", default=None,
                    help="本輪 shard 目錄（用來判斷哪些代號還在池子裡）；不給就只做硬上限")
    ap.add_argument("--max-age-days", type=int, default=45,
                    help="不在池中且超過這麼多天沒更新的檔才刪（防止某天池子抓失敗就清光快取）")
    ap.add_argument("--hard-cap", type=int, default=4000,
                    help="檔案數硬上限，超過就按 mtime 刪最舊的")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    res = prune(args.dir, args.shards_dir, args.max_age_days, args.hard_cap, args.dry_run)
    if res.get("skipped"):
        print(f"[prune] 目錄不存在，跳過：{args.dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
