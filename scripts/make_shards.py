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
    args = ap.parse_args()
    cfg = hc.load_config(args.config)
    manual = hc.load_manual_excludes("config/exclude_symbols.txt")
    pools = {}
    for name, sc in cfg["scanners"].items():
        if not sc.get("enabled", True):
            continue
        # pool 可寫 "universe_a" / "universe_b" 或 "universe_a+universe_b"（兩池聯集）
        acc = []
        for k in str(sc.get("pool", "universe_a")).split("+"):
            k = k.strip()
            if k:
                acc += hc.load_pool("data/" + k, manual)
        pools[name] = set(acc)
    union = sorted(set().union(*pools.values())) if pools else []
    os.makedirs(args.out_dir, exist_ok=True)
    shards = hc.split_into_shards(union, args.shards)
    for i, sh in enumerate(shards, 1):
        with open(os.path.join(args.out_dir, f"symbols_{i:02d}.txt"), "w", encoding="utf-8") as fh:
            fh.write("\n".join(sh) + "\n")
    meta = {"union": len(union), "pools": {k: len(v) for k, v in pools.items()},
            "shard_count": len(shards)}
    with open(os.path.join(args.out_dir, "shard_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=1)
    print(json.dumps(meta, ensure_ascii=False))

if __name__ == "__main__":
    main()
