# -*- coding: utf-8 -*-
"""auto_blacklist — 把「Yahoo 正常回應但無報價」（退市特徵）的代号写进手工黑名单。

2026-12-14 加固（audit P0-2）：單輪就永久拉黑太危險——限流時 yfinance 不拋例外、只回
空 DataFrame，舊邏輯會把一整個 chunk（120 檔）誤判成退市。現在：
  * 只在 worker 記為 'empty'（明確無報價）時才計數，'error' 一律不計；
  * 同一檔要「連續 confirm_runs 輪（預設 2）」都 empty 才真的寫進黑名單；
  * 單輪新增上限 max_new（預設 5）；
  * 單輪「退市候選 / 本輪嘗試檔數」超過 max_ratio（預設 5%）→ 整輪判定不可信，
    只警告、不計數也不寫入（限流風暴的典型長相）；
  * 中間態存在 data/blacklist_pending.json（隨 repo 提交，可人工審）。

用法：
  python scripts/auto_blacklist.py output [config/exclude_symbols.txt]
         [--pending data/blacklist_pending.json] [--confirm-runs 2]
         [--max-new 5] [--max-ratio 0.05] [--dry-run]
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from datetime import datetime, timedelta, timezone

PENDING_TTL_DAYS = 120


def load_pending(path: str) -> dict:
    if not path or not os.path.exists(path):
        return {}
    try:
        return json.load(open(path, encoding="utf-8")) or {}
    except Exception:
        return {}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("out_root", nargs="?", default="output")
    ap.add_argument("blacklist", nargs="?", default=os.path.join("config", "exclude_symbols.txt"))
    ap.add_argument("--pending", default=os.path.join("data", "blacklist_pending.json"))
    ap.add_argument("--config", default=os.path.join("config", "scan_config.yaml"))
    ap.add_argument("--confirm-runs", type=int, default=None)
    ap.add_argument("--max-new", type=int, default=None)
    ap.add_argument("--max-ratio", type=float, default=None)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    bl = {}
    try:
        sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        from core import hermes_core as hc
        bl = (hc.load_config(a.config).get("blacklist") or {})
    except Exception:
        bl = {}
    a.confirm_runs = a.confirm_runs if a.confirm_runs is not None else int(bl.get("confirm_runs", 2))
    a.max_new = a.max_new if a.max_new is not None else int(bl.get("max_new_per_run", 5))
    a.max_ratio = a.max_ratio if a.max_ratio is not None else float(bl.get("max_ratio_per_run", 0.05))

    stamps = sorted(glob.glob(os.path.join(a.out_root, "*", "shards", "worker_*.json")))
    if not stamps:
        print(f"[auto_blacklist] 没找到 worker JSON（{a.out_root}/*/shards/worker_*.json）")
        return 0
    latest = os.path.dirname(os.path.dirname(stamps[-1]))          # output/<STAMP>
    files = sorted(glob.glob(os.path.join(latest, "shards", "worker_*.json")))
    print(f"[auto_blacklist] 掃描批次 {os.path.basename(latest)}，{len(files)} 個 worker")

    kinds: dict[str, set] = {}
    attempted = 0
    for f in files:
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception as exc:
            print(f"[auto_blacklist] 讀取失敗 {f}: {exc!r}")
            continue
        attempted += int(data.get("shard_symbols") or 0)
        for sym, kind in (data.get("unresolved") or {}).items():
            kinds.setdefault(str(sym).upper(), set()).add(str(kind))

    delisted = sorted(s for s, ks in kinds.items() if ks == {"empty"})
    transient = sorted(s for s, ks in kinds.items() if "error" in ks and ks != {"empty"})
    if transient:
        print(f"[auto_blacklist] 暫時性失敗（不拉黑）: {' '.join(transient)}")
    if not delisted:
        print("[auto_blacklist] 本次沒有退市特徵的失敗，黑名單不動")
        _prune_pending(a.pending)
        return 0

    ratio = len(delisted) / max(attempted, 1)
    print(f"[auto_blacklist] 退市候選 {len(delisted)} 檔 / 本輪嘗試 {attempted} 檔 = {ratio:.2%}")
    if ratio > a.max_ratio:
        print(f"::warning::本輪退市候選比例 {ratio:.2%} 超過 {a.max_ratio:.0%}，"
              f"高度疑似 Yahoo 限流／整批失敗；本輪不計數、不寫黑名單（下次再確認）")
        return 0

    pending = load_pending(a.pending)
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    # 只有本輪仍 empty 的才累計；已恢復的直接從 pending 移除
    new_pending: dict = {}
    for sym in delisted:
        rec = pending.get(sym) or {}
        new_pending[sym] = {"n": int(rec.get("n", 0)) + 1, "first": rec.get("first") or today,
                            "last": today}

    have = set()
    if os.path.exists(a.blacklist):
        for line in open(a.blacklist, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                have.add(line.upper())

    confirmed = [s for s in delisted
                 if new_pending[s]["n"] >= a.confirm_runs and s not in have]
    deferred = [s for s in delisted if new_pending[s]["n"] < a.confirm_runs]
    if deferred:
        print(f"[auto_blacklist] 待確認（第 1 輪，需連續 {a.confirm_runs} 輪）: {' '.join(deferred)}")
    dropped = sorted(set(pending) - set(new_pending))
    if dropped:
        print(f"[auto_blacklist] 已恢復報價，移出待確認: {' '.join(dropped)}")

    if not confirmed:
        print(f"[auto_blacklist] 本輪無新確認，黑名單不動（待確認 {len(new_pending)} 檔）")
        if not a.dry_run:
            _write_pending(a.pending, new_pending)
        return 0

    if len(confirmed) > a.max_new:
        print(f"::warning::本輪確認 {len(confirmed)} 檔超過單輪上限 {a.max_new}，"
              f"只寫前 {a.max_new} 檔，其餘留待下輪")
        confirmed = confirmed[:a.max_new]

    if a.dry_run:
        print(f"[auto_blacklist][dry-run] 將新增: {' '.join(confirmed)}")
        return 0

    os.makedirs(os.path.dirname(a.blacklist) or ".", exist_ok=True)
    with open(a.blacklist, "a", encoding="utf-8") as fh:
        fh.write(f"\n# auto {today}：Yahoo 無報價（疑退市/除牌），連續 {a.confirm_runs} 輪確認\n")
        for s in confirmed:
            fh.write(s + "\n")
    _write_pending(a.pending, new_pending)
    print(f"[auto_blacklist] 新增 {len(confirmed)} 檔到 {a.blacklist}: {' '.join(confirmed)}")
    return 0


def _write_pending(path: str, data: dict) -> None:
    if not path:
        return
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(dict(sorted(data.items())), fh, ensure_ascii=False, indent=1)
        fh.write("\n")


def _prune_pending(path: str, keep: set | None = None) -> None:
    """只做 TTL 清理（keep=None 表示保留全部未過期的）。

    注意：不能因為「本輪沒有退市候選」就清空 pending——那些檔可能只是這輪沒被分到
    同一個 shard，清掉會讓「連續確認」永遠湊不滿。
    """
    if not path or not os.path.exists(path):
        return
    pending = load_pending(path)
    cutoff = (datetime.now(timezone.utc) - timedelta(days=PENDING_TTL_DAYS)).strftime("%Y-%m-%d")
    kept = {s: r for s, r in pending.items()
            if (keep is None or s in keep) and str(r.get("last", "")) >= cutoff}
    if kept != pending:
        _write_pending(path, kept)


if __name__ == "__main__":
    sys.exit(main())
