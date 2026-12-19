#!/usr/bin/env python
"""fetch_benchmark.py — 全輪只抓一次基準 K 線（SPY），存成 JSON 給所有 shard 共用。

2026-12-19：過去 18 個 scanner_worker 各自呼叫 momentum_lib.fetch_benchmark()，
等於同一個 SPY 被抓 18 次；CI 那輪 8m33s 裡固定開銷有很大一塊是這件事，而且
併發 6 片同時打 Yahoo 會把限流機率拉高（本機實測：一被限流，fetch 內部要走
Nasdaq 備援並吃 30 秒 timeout，直接變成本片的牆鐘下限）。

用法（run_all.sh 已接好）：
    python scripts/fetch_benchmark.py --out output/<STAMP>/bench_spy.json
    python scanner_worker.py ... --bench-file output/<STAMP>/bench_spy.json
抓不到時 exit 1，run_all.sh 只記 warning 不中斷。
"""
from __future__ import annotations

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import momentum_lib as ml  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--symbol", default="SPY")
    ap.add_argument("--period", default="2y")
    ap.add_argument("--out", required=True)
    ap.add_argument("--min-bars", type=int, default=220)
    args = ap.parse_args()

    frames = ml.fetch_benchmark(args.symbol, args.period)
    if frames is None or len(frames) < args.min_bars:
        got = 0 if frames is None else len(frames)
        print(f"[bench] {args.symbol} 抓不到或不足 {args.min_bars} 根（實得 {got}）", flush=True)
        return 1
    ml._dump_bench(args.out, frames)
    print(f"[bench] {args.symbol} {len(frames)} 根 -> {args.out}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
