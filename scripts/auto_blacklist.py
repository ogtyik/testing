# -*- coding: utf-8 -*-
"""auto_blacklist — 把扫描中「Yahoo 正常回应但无报价」（退市特征）的代号写进手工黑名单。

用法：python scripts/auto_blacklist.py <output根目录> [黑名单文件路径]
  * 只处理最新一个 run stamp（output/<STAMP>/shards/worker_*.json）；
  * worker JSON 的 unresolved = {sym: 'empty'|'error'}（core.hermes_core.download_daily 记录）；
  * 'empty'＝下载没抛例外但拿不到任何 K 线（YFPricesMissingError/404 类，退市候选）→ 拉黑；
    'error'＝网络/HTTP 暂时性失败 → 不拉黑，留给下次重试；
  * 已在黑名单里的跳过；追加时带一行日期注释，方便人工复核/删除。
"""
from __future__ import annotations
import glob
import json
import os
import sys
from datetime import datetime, timezone


def main() -> int:
    out_root = sys.argv[1] if len(sys.argv) > 1 else "output"
    black = sys.argv[2] if len(sys.argv) > 2 else os.path.join("config", "exclude_symbols.txt")

    stamps = sorted(glob.glob(os.path.join(out_root, "*", "shards", "worker_*.json")))
    if not stamps:
        print(f"[auto_blacklist] 没找到 worker JSON（{out_root}/*/shards/worker_*.json）")
        return 0
    latest = os.path.dirname(os.path.dirname(stamps[-1]))          # output/<STAMP>
    files = sorted(glob.glob(os.path.join(latest, "shards", "worker_*.json")))
    print(f"[auto_blacklist] 掃描批次 {os.path.basename(latest)}，{len(files)} 個 worker")

    kinds: dict[str, set] = {}
    for f in files:
        try:
            data = json.load(open(f, encoding="utf-8"))
        except Exception as exc:
            print(f"[auto_blacklist] 讀取失敗 {f}: {exc!r}")
            continue
        for sym, kind in (data.get("unresolved") or {}).items():
            kinds.setdefault(str(sym).upper(), set()).add(str(kind))

    delisted = sorted(s for s, ks in kinds.items() if ks == {"empty"})
    transient = sorted(s for s, ks in kinds.items() if "error" in ks and ks != {"empty"})
    if transient:
        print(f"[auto_blacklist] 暫時性失敗（不拉黑）: {' '.join(transient)}")
    if not delisted:
        print("[auto_blacklist] 本次沒有退市特徵的失敗，黑名單不動")
        return 0

    os.makedirs(os.path.dirname(black) or ".", exist_ok=True)
    have = set()
    if os.path.exists(black):
        for line in open(black, encoding="utf-8"):
            line = line.strip()
            if line and not line.startswith("#"):
                have.add(line.upper())
    new = [s for s in delisted if s not in have]
    if not new:
        print(f"[auto_blacklist] 退市候選都已在黑名單: {' '.join(delisted)}")
        return 0
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    with open(black, "a", encoding="utf-8") as fh:
        fh.write(f"\n# auto {stamp}：Yahoo 無報價（疑退市/除牌），由 auto_blacklist.py 追加\n")
        for s in new:
            fh.write(s + "\n")
    print(f"[auto_blacklist] 新增 {len(new)} 檔到 {black}: {' '.join(new)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
