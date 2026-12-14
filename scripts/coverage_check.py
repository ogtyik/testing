"""coverage_check — 抓數覆蓋率閘（2026-12-14 audit P0-4）。

問題：一輪 yfinance 被限流/半途失敗時，worker 只要寫出 JSON 就不算「崩」，combine
照樣出一份看起來正常的榜單——但池子其實只剩一半，信號是假的「稀疏」。

本工具讀 shard_meta.json 與每個 worker JSON，檢查：
  1) worker 檔齊不齊（缺檔直接 FAIL，run_all 也有檢查，這裡是第二道）
  2) 總覆蓋率 = Σdownloaded / Σshard_symbols ≥ min_total（預設 0.80）
  3) 任一片覆蓋率 = downloaded/shard_symbols ≥ min_shard（預設 0.50）

用法:
  python scripts/coverage_check.py output/STAMP/shards [--min-total 0.8] [--min-shard 0.5]
  python scripts/coverage_check.py output/STAMP/shards --json
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("shards_dir")
    ap.add_argument("--min-total", type=float, default=None, help="預設讀 config 的 coverage.min_total")
    ap.add_argument("--min-shard", type=float, default=None, help="預設讀 config 的 coverage.min_shard")
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    cov_cfg = {}
    try:
        from core import hermes_core as hc
        cov_cfg = (hc.load_config(a.config).get("coverage") or {})
    except Exception:
        cov_cfg = {}
    min_total = a.min_total if a.min_total is not None else float(cov_cfg.get("min_total", 0.80))
    min_shard = a.min_shard if a.min_shard is not None else float(cov_cfg.get("min_shard", 0.50))
    a.min_total, a.min_shard = min_total, min_shard

    meta_path = os.path.join(a.shards_dir, "shard_meta.json")
    meta = {}
    if os.path.exists(meta_path):
        meta = json.load(open(meta_path, encoding="utf-8"))
    expected_files = int(meta.get("shard_count") or 0)
    files = sorted(glob.glob(os.path.join(a.shards_dir, "worker_*.json")))

    problems: list[str] = []
    rows = []
    tot_expected = tot_down = 0
    for path in files:
        w = json.load(open(path, encoding="utf-8"))
        exp = int(w.get("shard_symbols") or 0)
        down = int(w.get("downloaded_symbols") or 0)
        tot_expected += exp
        tot_down += down
        cov = (down / exp) if exp else 0.0
        rows.append({"worker": os.path.basename(path), "symbols": exp,
                     "downloaded": down, "coverage": round(cov, 3)})
        if exp and cov < a.min_shard:
            problems.append(f"{os.path.basename(path)} 覆蓋率 {cov:.1%} < {a.min_shard:.0%}"
                            f"（{down}/{exp}）")
        if down == 0:
            problems.append(f"{os.path.basename(path)} 抓到 0 檔")
    if expected_files and len(files) != expected_files:
        problems.append(f"worker 檔數 {len(files)} != shard_count {expected_files}")

    total_cov = (tot_down / tot_expected) if tot_expected else 0.0
    if tot_expected and total_cov < a.min_total:
        problems.append(f"總覆蓋率 {total_cov:.1%} < {a.min_total:.0%}（{tot_down}/{tot_expected}）")

    report = {"ok": not problems, "total_coverage": round(total_cov, 4),
              "symbols": tot_expected, "downloaded": tot_down,
              "min_total": a.min_total, "min_shard": a.min_shard,
              "workers": rows, "problems": problems}
    if a.json:
        print(json.dumps(report, ensure_ascii=False, indent=1))
    else:
        print(f"[coverage] {tot_down}/{tot_expected} = {total_cov:.1%}"
              f"（門檻 {a.min_total:.0%}；單片 {a.min_shard:.0%}）")
        for r in rows:
            flag = "OK " if r["coverage"] >= a.min_shard else "LOW"
            print(f"  [{flag}] {r['worker']:<20} {r['downloaded']:>5}/{r['symbols']:<5} {r['coverage']:.1%}")
        if problems:
            print("\n".join("::error::" + p for p in problems))
        else:
            print("[coverage] PASS")
    return 0 if not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
