#!/usr/bin/env python3
"""
Discord Embed payload generator for pullback scan results.

Generates a rich Discord embed with:
- Title + metadata (scan date, data sources, candidate counts)
- Four grouped fields (Long 50M+, Long 20M-50M, Short 50M+, Short 20M-50M)
- Each field shows top 10 with Rank, Symbol, Pullback Date
- Footer with data source + risk warning
- Color-coded: Green for Long, Red for Short
"""

import json
import sys
from pathlib import Path
from datetime import datetime, timezone
from typing import Dict, List, Any

# Discord embed color constants
COLOR_LONG = 0x00FF7F   # Spring Green
COLOR_SHORT = 0xFF4444  # Red
COLOR_NEUTRAL = 0xFFAA00  # Orange (for main embed)


def fmt_mmdd(date_str: str) -> str:
    """Format YYYY-MM-DD to MM-DD."""
    s = str(date_str)
    return s[5:10] if len(s) >= 10 else s


def display_pullback_dates(row: Dict) -> str:
    """Get pullback date(s) from row - use recent_windows if available."""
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


def shelf_detail_line(row: Dict) -> str:
    """shelf_scan 产物的紧凑明细行，用来肉眼判断「像不像图上那个圈」。"""
    kind = {'tap': '踩线', 'reclaim': '破收'}.get(row.get('trigger_kind'), '?')
    shake = f"假摔{row['shakeout_date'][5:]}" if row.get('shakeout_date') else '无假摔'
    dates = display_pullback_dates(row)
    return (f"   line {row.get('shelf_line')} 触{row.get('touch_count')} {kind} "
            f"停{row.get('stop')} 618={row.get('target_618')} {shake} [{dates}]")


def build_group_lines(rows: List[Dict], direction: str, max_show: int = 10, with_detail: bool = False) -> str:
    """Build formatted lines for a group table."""
    if not rows:
        return "  --  無  --\n"

    lines = []
    # Header row - aligned with data: rank, symbol, date, score, confluence
    # Data format: `01.` SYMBOL    `DATE`   分   共振
    # Symbol column starts after `01.` (4 chars) + 1 space = position 5
    # 2026-11-10 加「分 / 共振」两列：用户要求 Discord 文字里也能看到共振数，
    # 不必回 Excel/md 才知道谁的分高、几条水平叠在一起。
    lines.append("`編號  代碼    回調日      分  共振`")
    for idx, row in enumerate(rows[:max_show], start=1):
        symbol = str(row.get('symbol', ''))
        pdate = display_pullback_dates(row)
        try:
            sv = float(row.get('score'))
            # 整数分就显示整数（114 而不是 114.0），和 md 表格口径一致；带小数才保留一位（108.5）。
            score = f"{sv:.0f}" if abs(sv - round(sv)) < 1e-9 else f"{sv:.1f}"
        except (TypeError, ValueError):
            score = '--'
        conf = row.get('hit_confluence')
        conf = str(conf) if conf is not None else '--'
        lines.append(f"`{idx:02d}.` {symbol:<6}  `{pdate}`  {score:>5}  {conf:>2}")
        if with_detail:
            lines.append(shelf_detail_line(row))
    return '\n'.join(lines) + '\n'


def build_field_value(rows: List[Dict], direction: str, with_detail: bool = False) -> str:
    """Build Discord embed field value with code block."""
    content = build_group_lines(rows, direction, with_detail=with_detail)
    return f"```text\n{content}```"


def create_discord_payload(scan_result: Dict[str, Any]) -> Dict[str, Any]:
    """Create Discord webhook payload with embed."""

    # Extract metadata
    generated_at = scan_result.get('generated_at_utc', datetime.now(timezone.utc).isoformat())
    try:
        scan_date = generated_at[:10]
    except Exception:
        scan_date = datetime.now(timezone.utc).strftime('%Y-%m-%d')

    universe_total = scan_result.get('universe_total', 'N/A')
    liquid_count = scan_result.get('liquid_count', 'N/A')
    deep_scan = scan_result.get('deep_scan_count', 'N/A')

    # 視覺分析覆蓋率統計
    all_rows = (scan_result.get('top10_long_50m_plus', []) or []) + \
               (scan_result.get('top10_long_20m_to_50m', []) or []) + \
               (scan_result.get('top10_short_50m_plus', []) or []) + \
               (scan_result.get('top10_short_20m_to_50m', []) or [])
    visual_ok = 0
    visual_total = 0
    for row in all_rows:
        va = row.get('visual_analysis')
        if va:
            visual_total += 1
            if isinstance(va, dict) and 'error' not in va:
                visual_ok += 1
    visual_info = f"👁️ **視覺分析覆蓋率**: {visual_ok}/{visual_total}\n" if visual_total > 0 else ""

    # Get grouped candidates
    long_50m = scan_result.get('top10_long_50m_plus', []) or []
    long_20m = scan_result.get('top10_long_20m_to_50m', []) or []
    short_50m = scan_result.get('top10_short_50m_plus', []) or []
    short_20m = scan_result.get('top10_short_20m_to_50m', []) or []

    total_long = len(long_50m) + len(long_20m)
    total_short = len(short_50m) + len(short_20m)
    total_candidates = total_long + total_short
    is_shelf = bool(long_50m and 'shelf_line' in long_50m[0]) or \
               bool(long_20m and 'shelf_line' in long_20m[0]) or \
               bool(short_50m and 'shelf_line' in short_50m[0]) or \
               bool(short_20m and 'shelf_line' in short_20m[0])

    # Build main embed
    embed = {
        "title": "📊 美股回調交易形態掃描報告",
        "description": (
            f"**掃描日期**: {scan_date}\n"
            f"📊 **掃描範圍**: {universe_total} 支 → 流動性 {liquid_count} 支 → 深度掃描 {deep_scan} 支\n"
            f"{visual_info}"
            f"🟢 **做多候選**: {total_long} ｜ 🔴 **做空候選**: {total_short}"
        ),
        "color": COLOR_NEUTRAL,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "footer": {
            "text": ("Pullback Scanner v0.4 shelf (平台線 A/B/C) | 數據來源: Yahoo Finance (1y) | 僅供參考非投資建議"
                     if is_shelf else
                     "Pullback Scanner v0.3 | 數據來源: Yahoo Finance (1y) | 僅供參考非投資建議")
        },
        "fields": []
    }

    # Add four groups as fields (inline=False for full width)
    groups = [
        ("🟢 做多・50M+ (高流通量)", long_50m, "做多", COLOR_LONG),
        ("🟢 做多・20M-50M (中流通量)", long_20m, "做多", COLOR_LONG),
        ("🔴 做空・50M+ (高流通量)", short_50m, "做空", COLOR_SHORT),
        ("🔴 做空・20M-50M (中流通量)", short_20m, "做空", COLOR_SHORT),
    ]

    for title, rows, direction, _ in groups:
        field_value = build_field_value(rows, direction, with_detail=is_shelf)
        embed["fields"].append({
            "name": f"{title} ({len(rows)}檔)",
            "value": field_value[:1000],
            "inline": False
        })

    # Return payload for Discord webhook
    return {
        "embeds": [embed],
        "username": "Pullback Scanner",
        "avatar_url": "https://cdn.discordapp.com/emojis/123456789.png"
    }


def save_payload(scan_result_path: Path, output_dir: Path) -> Path:
    """Load scan result, generate payload, save to output_dir."""
    with open(scan_result_path, 'r', encoding='utf-8') as f:
        scan_result = json.load(f)

    payload = create_discord_payload(scan_result)

    scan_date = scan_result.get('generated_at_utc', datetime.now().strftime('%Y-%m-%d'))[:10]
    out_path = output_dir / f"discord_embed_{scan_date}_US-Stocks.json"
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

    return out_path


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: render_discord.py <scan_result.json> <output_dir>")
        sys.exit(1)

    out = save_payload(Path(sys.argv[1]), Path(sys.argv[2]))
    print(f"Discord embed payload saved: {out}")