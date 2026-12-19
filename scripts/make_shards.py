"""make_shards — 依 scan_config 的池取聯集，切 shard 檔。"""
from __future__ import annotations
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import hermes_core as hc

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--shards", type=int, default=18)
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--max-symbols", type=int, default=0,
                    help="全域截斷（smoke 用）。2026-12-14：原本只傳給每個 worker，"
                         "那是「每片最多 N 隻」而非「總共 N 隻」，smoke_200 在 18 片時等於全量。")
    args = ap.parse_args()
    cfg = hc.load_config(args.config)
    manual = hc.load_manual_excludes("config/exclude_symbols.txt")
    pools = {}
    yahoo = {}
    for name, sc in cfg["scanners"].items():
        if not sc.get("enabled", True):
            continue
        # pool 現在只有 "universe_a"（ogtyik/data-share 單一真源）；"a+b" 寫法仍解析，但 universe_b 目錄已刪
        acc = []
        for k in str(sc.get("pool", "universe_a")).split("+"):
            k = k.strip()
            if k:
                syms, ym = hc.load_pool_with_yahoo("data/" + k, manual)
                acc += syms
                yahoo.update(ym)
        pools[name] = set(acc)
    union = sorted(set().union(*pools.values())) if pools else []
    total_before = len(union)
    if args.max_symbols:
        union = union[:args.max_symbols]
    os.makedirs(args.out_dir, exist_ok=True)
    shards = hc.split_into_shards(union, args.shards)
    for i, sh in enumerate(shards, 1):
        with open(os.path.join(args.out_dir, f"symbols_{i:02d}.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(sh) + "\n")
    # 2026-12-19：Yahoo 的類股代號用連字號（BRK.A→BRK-A）。shard 檔仍寫「顯示代號」，
    # 對照表單獨落檔，worker 下載時查表——批次裡就不會再因 . 代號浪費一輪請求。
    ymap_path = os.path.join(args.out_dir, "yahoo_map.json")
    with open(ymap_path, "w", encoding="utf-8") as fh:
        json.dump({k: v for k, v in sorted(yahoo.items()) if k in set(union)},
                  fh, ensure_ascii=False, indent=0)
    meta = {"union": len(union), "union_before_trunc": total_before,
            "max_symbols": args.max_symbols,
            "pools": {k: len(v) for k, v in pools.items()},
            "shard_count": len(shards),
            "shard_sizes": [len(s) for s in shards],
            "yahoo_alias": len([k for k in yahoo if k in set(union)])}
    with open(os.path.join(args.out_dir, "shard_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))

if __name__ == "__main__":
    main()
