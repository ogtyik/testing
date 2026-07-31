#!/usr/bin/env python3
import json
import sys
from pathlib import Path


def render(out: dict) -> str:
    lines = []
    lines.append('# 📊 美股回調交易形態簡報')
    lines.append('')
    generated_at = str(out.get('generated_at_utc', ''))
    report_date = generated_at[:10] if len(generated_at) >= 10 else '未知'
    data_sources = out.get('data_sources') or [
        'Nasdaq Trader nasdaqlisted.txt',
        'Nasdaq Trader otherlisted.txt',
        'Yahoo Finance / yfinance 日線 OHLCV',
    ]
    data_sources = [str(x).replace('日线', '日線').replace('数据', '數據').replace('代码', '代碼') for x in data_sources]
    lines.append(f"🔎 數據來源：{'｜'.join(data_sources)}")
    lines.append(f"📅 數據日期：{report_date}")
    lines.append('')

    long_top_20m_to_50m = out.get('top10_long_20m_to_50m', []) or []
    short_top_20m_to_50m = out.get('top10_short_20m_to_50m', []) or []
    long_top_50m_plus = out.get('top10_long_50m_plus', []) or []
    short_top_50m_plus = out.get('top10_short_50m_plus', []) or []

    all_rows = long_top_20m_to_50m + short_top_20m_to_50m + long_top_50m_plus + short_top_50m_plus
    if not all_rows:
        lines.append("今日無符合「確認後回調再介入」條件，且回調日過去20日平均成交額達2000萬美元以上的標的。")
        lines.append('')
        lines.append('⚠️ 風險提示：這是 AI 掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險。')
        return '\n'.join(lines)

    def fmt_mmdd(date_str: str) -> str:
        s = str(date_str)
        return s[5:10] if len(s) >= 10 else (s or '-')

    def display_dates(row: dict) -> str:
        windows = row.get('recent_windows') or []
        if windows:
            dates = []
            seen = set()
            for w in windows:
                raw = w.get('representative_date', '')
                if not raw:
                    continue
                mmdd = fmt_mmdd(raw)
                if mmdd and mmdd not in seen:
                    dates.append(mmdd)
                    seen.add(mmdd)
            if dates:
                return ' / '.join(dates)
        return fmt_mmdd(row.get('pullback_date', ''))

    def add_table(title: str, rows: list[dict], direction: str, icon: str) -> None:
        lines.append(f'### {icon} {title}')
        lines.append('')
        if not rows:
            lines.append('今日沒有符合條件的標的。')
            lines.append('')
            return
        lines.append('```text')
        lines.append('代碼     方向  回調日')
        lines.append('-------  ----  -------')
        for row in rows[:10]:
            symbol = str(row.get('symbol', '-'))[:7].ljust(7)
            lines.append(f"{symbol}  {direction:<4}  {display_dates(row):<7}")
        lines.append('```')
        lines.append('')

    add_table('適合做多前10名（50M+）', long_top_50m_plus, '做多', '🚀')
    add_table('適合做空前10名（50M+）', short_top_50m_plus, '做空', '🛡️')
    add_table('適合做多前10名（20M-50M）', long_top_20m_to_50m, '做多', '✨')
    add_table('適合做空前10名（20M-50M）', short_top_20m_to_50m, '做空', '🔍')

    lines.append('⚠️ 風險提示：這是 AI 掃描出的參考買賣點，不涉及投資建議，做多或做空都有風險。')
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
