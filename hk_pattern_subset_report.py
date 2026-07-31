#!/usr/bin/env python3
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import hk_pattern_scan as base

FALSE_BREAKOUT = '假突破确认'
BREAKDOWN_RECLAIM = '破底翻确认'


def load_payloads_from_base_json(base_json_path: str):
    base_path = Path(base_json_path)
    out = json.loads(base_path.read_text(encoding='utf-8'))
    artifact_dir = Path(out.get('artifact_dir') or '')
    if not artifact_dir or not artifact_dir.exists():
        raise SystemExit(f'artifact_dir not found in base json: {artifact_dir}')
    stage1_path = artifact_dir / 'liquid_symbols.json'
    if not stage1_path.exists():
        raise SystemExit(f'stage1 summary not found: {stage1_path}')
    stage1_summary = json.loads(stage1_path.read_text(encoding='utf-8'))
    shard_payloads = []
    for path in sorted(artifact_dir.glob('shard_*.json')):
        shard_payloads.append(json.loads(path.read_text(encoding='utf-8')))
    if not shard_payloads:
        raise SystemExit(f'no shard payloads found under {artifact_dir}')
    return out, artifact_dir, stage1_summary, shard_payloads


def _dedupe_sorted_results(shard_payloads):
    results = []
    deep_scan_count = 0
    miss2 = set()
    shard_summaries = []
    for payload in shard_payloads:
        shard_results = payload.get('results') or []
        results.extend(shard_results)
        summary = dict(payload.get('summary') or {})
        shard_summaries.append(summary)
        deep_scan_count += int(summary.get('downloaded_symbols') or payload.get('deep_scan_count') or 0)
        miss2.update(payload.get('miss_symbols') or [])
    results.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)
    deduped = []
    seen_symbols = set()
    for row in results:
        symbol = str(row.get('symbol') or '')
        if not symbol or symbol in seen_symbols:
            continue
        deduped.append(row)
        seen_symbols.add(symbol)
    return deduped, deep_scan_count, miss2, shard_summaries


def build_subset_output(stage1_summary: dict, shard_payloads: list[dict], *, stderr_path: str, report_kind: str) -> dict:
    deduped, deep_scan_count, miss2, shard_summaries = _dedupe_sorted_results(shard_payloads)
    generated_at = datetime.now(timezone.utc).isoformat()

    if report_kind == 'false_breakout':
        pattern = FALSE_BREAKOUT
        report_title = '📘 港股假突破每日簡報'
        section_50m = '🔻 假突破做空前10名'
        section_10m = '🔻 假突破做空前10名'
        empty_line = '今日無符合「假突破確認做空」條件，且收復日過去20日平均成交額達2000萬港元以上的標的。'
    elif report_kind == 'breakdown_reclaim':
        pattern = BREAKDOWN_RECLAIM
        report_title = '📗 港股破底翻每日簡報'
        section_50m = '🔺 破底翻做多前10名'
        section_10m = '🔺 破底翻做多前10名'
        empty_line = '今日無符合「破底翻確認做多」條件，且收復日過去20日平均成交額達2000萬港元以上的標的。'
    else:
        raise ValueError(f'unsupported report_kind={report_kind}')

    filtered = [row for row in deduped if str(row.get('pattern', '')) == pattern]
    band_rows_20m_to_50m = []
    band_rows_50m_plus = []
    for row in filtered:
        row_20m = base.clone_row_for_liquidity_band(row, '20m_to_50m')
        row_50m = base.clone_row_for_liquidity_band(row, '50m_plus')
        if row_20m:
            band_rows_20m_to_50m.append(row_20m)
        if row_50m:
            band_rows_50m_plus.append(row_50m)
    band_rows_20m_to_50m.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)
    band_rows_50m_plus.sort(key=lambda x: (x['_sort_pullback'], x['score'], x['_sort_event'], x['_sort_confirm']), reverse=True)

    return {
        'generated_at_utc': generated_at,
        'market': 'HK',
        'report_kind': report_kind,
        'report_title': report_title,
        'data_sources': [
            'HKEX 月更港股股票池快取（HKD櫃台；掃描前先排除每月小流動性/失效代號池）',
            'Yahoo Finance / yfinance 日線 OHLCV',
            '形態：雙頂假突破後重新跌回原阻力區下方確認做空；破底翻做多定義為向下突破後拉回至跌破日前一天陰陽燭區間確認',
            '收復日過去20個交易日平均成交額分組（2000萬-5000萬港元；5000萬港元以上）',
        ],
        'universe_total': int(stage1_summary.get('universe_total') or 0),
        'liquid_count': int(stage1_summary.get('liquid_count') or 0),
        'deep_scan_count': int(deep_scan_count),
        'stage1_misses': int(stage1_summary.get('stage1_misses') or 0),
        'stage2_misses': int(len(miss2)),
        'candidate_total': int(len(filtered)),
        'stderr_log': stderr_path,
        'universe_source': stage1_summary.get('universe_source') or 'local_cache',
        'shard_count': len(shard_summaries),
        'shards': shard_summaries,
        'section_title_50m_plus': section_50m,
        'section_title_10m_to_50m': section_10m,
        'empty_line': empty_line,
        'top10_all': filtered[:10],
        'top10_20m_to_50m': band_rows_20m_to_50m[:10],
        'top10_50m_plus': band_rows_50m_plus[:10],
        'all_results': filtered,
    }


def _fmt_mmdd(date_str: str) -> str:
    s = str(date_str)
    return s[5:10] if len(s) >= 10 else s


def _display_dates(row: dict) -> str:
    windows = row.get('recent_windows') or []
    if windows:
        dates = []
        seen = set()
        for w in windows:
            raw = w.get('representative_date', '')
            if not raw:
                continue
            mmdd = _fmt_mmdd(raw)
            if mmdd and mmdd not in seen:
                dates.append(mmdd)
                seen.add(mmdd)
        if dates:
            return ' / '.join(dates)
    return _fmt_mmdd(row.get('pullback_date', ''))


def _render_fixed_width_table(rows: list[dict], direction: str) -> list[str]:
    header = [('代碼', 8), ('方向', 4), ('收復日', 17)]
    def fmt_row(symbol: str, side: str, dates: str) -> str:
        return f"{symbol:<8}{side:<4}{dates:<17}".rstrip()

    lines = ['```text']
    lines.append(fmt_row(*[col for col, _ in header]))
    lines.append(fmt_row(*['-' * width for _, width in header]))
    if rows:
        for row in rows[:10]:
            lines.append(fmt_row(str(row.get('symbol', '')), direction, _display_dates(row)))
    else:
        lines.append(fmt_row('無', direction, '-'))
    lines.append('```')
    return lines


def render_subset_report(out: dict) -> str:
    lines = []
    lines.append(out.get('report_title', '港股形態簡報'))
    lines.append('')
    generated_at = str(out.get('generated_at_utc', ''))
    report_date = generated_at[5:10] if len(generated_at) >= 10 else '未知'
    data_sources = out.get('data_sources') or []
    data_sources = [str(x).replace('日线', '日線').replace('数据', '數據').replace('代码', '代碼') for x in data_sources]
    lines.append(f"🗂️ 數據來源：{'；'.join(data_sources)}")
    lines.append(f'🗓️ 數據日期：{report_date}')
    lines.append('')

    rows_20m = out.get('top10_20m_to_50m', []) or []
    rows_50m = out.get('top10_50m_plus', []) or []
    if not rows_20m and not rows_50m:
        lines.append(out.get('empty_line', '今日無符合條件的標的。'))
        lines.append('')
        lines.append('⚠️ 風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險')
        return '\n'.join(lines)

    direction = '做空' if out.get('report_kind') == 'false_breakout' else '做多'

    lines.append('💰 過去20日平均成交額：5000萬港元以上')
    lines.append('')
    lines.append(out.get('section_title_50m_plus', '前10名'))
    lines.extend(_render_fixed_width_table(rows_50m, direction))
    lines.append('')
    lines.append('💵 過去20日平均成交額：2000萬-5000萬港元')
    lines.append('')
    lines.append(out.get('section_title_10m_to_50m', '前10名'))
    lines.extend(_render_fixed_width_table(rows_20m, direction))
    lines.append('')
    lines.append('⚠️ 風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser(description='Build a subset report from base HK fake-breakout scan artifacts')
    parser.add_argument('--base-json', required=True)
    parser.add_argument('--report-kind', choices=['false_breakout', 'breakdown_reclaim'], required=True)
    parser.add_argument('--format', choices=['json', 'markdown'], default='markdown')
    parser.add_argument('--output-json', default='')
    parser.add_argument('--output-md', default='')
    args = parser.parse_args()

    base_out, artifact_dir, stage1_summary, shard_payloads = load_payloads_from_base_json(args.base_json)
    out = build_subset_output(stage1_summary, shard_payloads, stderr_path=str(base_out.get('stderr_log') or ''), report_kind=args.report_kind)

    if args.output_json:
        Path(args.output_json).write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
    if args.output_md:
        Path(args.output_md).write_text(render_subset_report(out), encoding='utf-8')

    if args.format == 'json':
        print(json.dumps(out, ensure_ascii=False, indent=2, default=str))
    else:
        print(render_subset_report(out))


if __name__ == '__main__':
    main()
