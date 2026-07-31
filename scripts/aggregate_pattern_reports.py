#!/usr/bin/env python3
import argparse
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from us_pattern_scan import clone_row_for_liquidity_band
from us_pattern_subset_report import build_subset_output, render_subset_report


def strip_first_heading(md: str) -> str:
    lines = md.splitlines()
    if lines and lines[0].startswith('# '):
        lines = lines[1:]
        while lines and not lines[0].strip():
            lines = lines[1:]
    return '\n'.join(lines).strip()


def copy_inputs(stage1_path: Path, shard_dir: Path, artifact_dir: Path) -> list[dict]:
    artifact_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(stage1_path, artifact_dir / 'liquid_symbols.json')
    shard_payloads = []
    for path in sorted(shard_dir.glob('shard_*.json')):
        target = artifact_dir / path.name
        shutil.copy2(path, target)
        shard_payloads.append(json.loads(target.read_text(encoding='utf-8')))
    if not shard_payloads:
        raise SystemExit(f'no shard_*.json found under {shard_dir}')
    return shard_payloads


def build_base_output(stage1_summary: dict, shard_payloads: list[dict], *, stderr_path: str, universe_source: str, artifact_dir: Path) -> dict:
    results = []
    long_count = 0
    short_count = 0
    deep_scan_count = 0
    miss2 = set()
    shard_summaries = []
    for payload in shard_payloads:
        results.extend(payload.get('results') or [])
        deep_scan_count += int(payload.get('deep_scan_count') or 0)
        miss2.update(payload.get('miss_symbols') or [])
        summary = dict(payload.get('summary') or {})
        shard_summaries.append(summary)
        long_count += int(summary.get('long_candidates') or 0)
        short_count += int(summary.get('short_candidates') or 0)

    results.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)
    deduped = []
    seen_symbols = set()
    for row in results:
        symbol = row.get('symbol')
        if not symbol or symbol in seen_symbols:
            continue
        deduped.append(row)
        seen_symbols.add(symbol)

    top10 = deduped[:10]
    top10_long = [row for row in deduped if row.get('direction') == '做多'][:10]
    top10_short = [row for row in deduped if row.get('direction') == '做空'][:10]

    band_rows_20m_to_50m = []
    band_rows_50m_plus = []
    for row in deduped:
        row_20m_to_50m = clone_row_for_liquidity_band(row, '20m_to_50m')
        row_50m_plus = clone_row_for_liquidity_band(row, '50m_plus')
        if row_20m_to_50m:
            band_rows_20m_to_50m.append(row_20m_to_50m)
        if row_50m_plus:
            band_rows_50m_plus.append(row_50m_plus)

    band_rows_20m_to_50m.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)
    band_rows_50m_plus.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)

    top10_long_20m_to_50m = [row for row in band_rows_20m_to_50m if row.get('direction') == '做多'][:10]
    top10_short_20m_to_50m = [row for row in band_rows_20m_to_50m if row.get('direction') == '做空'][:10]
    top10_long_50m_plus = [row for row in band_rows_50m_plus if row.get('direction') == '做多'][:10]
    top10_short_50m_plus = [row for row in band_rows_50m_plus if row.get('direction') == '做空'][:10]

    source_note = '本地月更股票池快取（Nasdaq Trader 清單優先）' if universe_source == 'local_cache' else 'Nasdaq Trader 即時下載'
    return {
        'generated_at_utc': datetime.now(timezone.utc).isoformat(),
        'data_sources': [
            f'{source_note}（nasdaqlisted.txt / otherlisted.txt）',
            'Yahoo Finance / yfinance 日線 OHLCV',
            '確認日過去20個交易日平均成交額分組（2000萬-5000萬美元；5000萬美元以上）',
        ],
        'universe_total': int(stage1_summary.get('universe_total') or 0),
        'liquid_count': int(stage1_summary.get('liquid_count') or 0),
        'deep_scan_count': int(deep_scan_count),
        'stage1_misses': int(stage1_summary.get('stage1_misses') or 0),
        'stage2_misses': int(len(miss2)),
        'candidate_total': int(len(results)),
        'long_candidates': int(long_count),
        'short_candidates': int(short_count),
        'stderr_log': stderr_path,
        'artifact_dir': str(artifact_dir),
        'universe_source': universe_source,
        'run_config': stage1_summary.get('run_config') or {},
        'worker_stage1_summaries': stage1_summary.get('workers') or [],
        'shard_count': len(shard_summaries),
        'shards': shard_summaries,
        'top10': top10,
        'top10_long': top10_long,
        'top10_short': top10_short,
        'top10_long_20m_to_50m': top10_long_20m_to_50m,
        'top10_short_20m_to_50m': top10_short_20m_to_50m,
        'top10_long_50m_plus': top10_long_50m_plus,
        'top10_short_50m_plus': top10_short_50m_plus,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description='Aggregate staged US pattern scan outputs and render combined reports')
    parser.add_argument('--stage1', required=True, help='Path to stage1 liquid_symbols.json')
    parser.add_argument('--shard-dir', required=True, help='Directory containing shard_*.json files')
    parser.add_argument('--stderr-path', required=True, help='Path to stderr log for metadata')
    parser.add_argument('--output-dir', required=True, help='Directory to write final reports into')
    parser.add_argument('--universe-source', default='local_cache')
    args = parser.parse_args()

    stage1_path = Path(args.stage1)
    shard_dir = Path(args.shard_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    artifact_dir = output_dir / 'artifacts'

    stage1_summary = json.loads(stage1_path.read_text(encoding='utf-8'))
    shard_payloads = copy_inputs(stage1_path, shard_dir, artifact_dir)
    universe_source = stage1_summary.get('universe_source') or args.universe_source

    base_out = build_base_output(
        stage1_summary,
        shard_payloads,
        stderr_path=args.stderr_path,
        universe_source=universe_source,
        artifact_dir=artifact_dir,
    )

    base_json_path = output_dir / 'pullback_scan.json'
    base_json_path.write_text(json.dumps(base_out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')

    false_out = build_subset_output(stage1_summary, shard_payloads, stderr_path=args.stderr_path, report_kind='false_breakout')
    break_out = build_subset_output(stage1_summary, shard_payloads, stderr_path=args.stderr_path, report_kind='breakdown_reclaim')

    false_json = output_dir / 'us_false_breakout.json'
    false_md = output_dir / 'us_false_breakout.md'
    break_json = output_dir / 'us_breakdown_reclaim.json'
    break_md = output_dir / 'us_breakdown_reclaim.md'
    combined_md = output_dir / 'us_patterns_combined.md'

    false_json.write_text(json.dumps(false_out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    false_text = render_subset_report(false_out)
    false_md.write_text(false_text, encoding='utf-8')
    break_json.write_text(json.dumps(break_out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    break_text = render_subset_report(break_out)
    break_md.write_text(break_text, encoding='utf-8')

    combined_text = '# 📊 美股假突破和破底翻每日簡報\n\n' + strip_first_heading(break_text) + '\n\n---\n\n' + strip_first_heading(false_text)
    combined_md.write_text(combined_text, encoding='utf-8')
    print(combined_text)


if __name__ == '__main__':
    main()
