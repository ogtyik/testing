#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from us_pattern_scan import build_final_output


def main() -> None:
    parser = argparse.ArgumentParser(description='Aggregate US pullback shard outputs')
    parser.add_argument('--stage1', required=True, help='Path to stage1 liquid_symbols JSON')
    parser.add_argument('--shard-dir', required=True, help='Directory containing shard_*.json files')
    parser.add_argument('--stderr-path', required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--universe-source', default='local_cache')
    args = parser.parse_args()

    stage1_summary = json.loads(Path(args.stage1).read_text(encoding='utf-8'))
    shard_dir = Path(args.shard_dir)
    shard_payloads = []
    for path in sorted(shard_dir.glob('shard_*.json')):
        shard_payloads.append(json.loads(path.read_text(encoding='utf-8')))
    universe_source = stage1_summary.get('universe_source') or args.universe_source
    out = build_final_output(
        stage1_summary,
        shard_payloads,
        stderr_path=args.stderr_path,
        universe_source=universe_source,
    )
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    print(json.dumps(out, ensure_ascii=False, indent=2, default=str))


if __name__ == '__main__':
    main()
