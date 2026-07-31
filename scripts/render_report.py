#!/usr/bin/env python3
import json
import sys
from pathlib import Path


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
    def fmt_row(symbol: str, side: str, dates: str) -> str:
        return f"{symbol:<8}{side:<4}{dates:<17}".rstrip()

    lines = ['```text']
    lines.append(fmt_row('代碼', '方向', '收復日'))
    lines.append(fmt_row('--------', '----', '-----------------'))
    if rows:
        for row in rows[:10]:
            lines.append(fmt_row(str(row.get('symbol', '')), direction, _display_dates(row)))
    else:
        lines.append(fmt_row('無', direction, '-'))
    lines.append('```')
    return lines


def _add_pattern_sections(lines: list[str], title: str, icon: str, direction: str, rows_50m: list[dict], rows_20m: list[dict]) -> None:
    lines.append(f'{icon} {title}')
    lines.append('')
    lines.append('💰 過去20日平均成交額：5000萬港元以上')
    lines.extend(_render_fixed_width_table(rows_50m, direction))
    lines.append('')
    lines.append('💵 過去20日平均成交額：2000萬-5000萬港元')
    lines.extend(_render_fixed_width_table(rows_20m, direction))
    lines.append('')


def render(out: dict) -> str:
    lines = []
    lines.append('📘 港股假突破和破底翻每日簡報')
    lines.append('')
    generated_at = str(out.get('generated_at_utc', ''))
    report_date = generated_at[5:10] if len(generated_at) >= 10 else '未知'
    data_sources = out.get('data_sources') or [
        '本地月更港股股票池快取（掃描前先排除每月小流動性/失效代號池）',
        'Yahoo Finance / yfinance 日線 OHLCV',
    ]
    data_sources = [str(x).replace('日线', '日線').replace('数据', '數據').replace('代码', '代碼') for x in data_sources]
    lines.append(f"🗂️ 數據來源：{'；'.join(data_sources)}")
    lines.append(f"🗓️ 數據日期：{report_date}")
    lines.append('')

    long_top_20m_to_50m = out.get('top10_long_20m_to_50m', []) or []
    short_top_20m_to_50m = out.get('top10_short_20m_to_50m', []) or []
    long_top_50m_plus = out.get('top10_long_50m_plus', []) or []
    short_top_50m_plus = out.get('top10_short_50m_plus', []) or []

    all_rows = long_top_20m_to_50m + short_top_20m_to_50m + long_top_50m_plus + short_top_50m_plus
    if not all_rows:
        lines.append('今日無符合「港股假突破 / 破底翻確認」條件，且收復日過去20日平均成交額達2000萬港元以上的標的。')
        lines.append('')
        lines.append('⚠️ 風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險')
        return '\n'.join(lines)

    _add_pattern_sections(lines, '破底翻做多前10名', '🟢', '做多', long_top_50m_plus, long_top_20m_to_50m)
    _add_pattern_sections(lines, '假突破做空前10名', '🔴', '做空', short_top_50m_plus, short_top_20m_to_50m)
    lines.append('⚠️ 風險提示：這是AI掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險')
    return '\n'.join(lines)


if __name__ == '__main__':
    if len(sys.argv) != 3:
        raise SystemExit('Usage: render_report.py input.json output.md')
    json_path = Path(sys.argv[1])
    md_path = Path(sys.argv[2])
    out = json.loads(json_path.read_text(encoding='utf-8'))
    text = render(out)
    md_path.write_text(text, encoding='utf-8')
    print(text)
