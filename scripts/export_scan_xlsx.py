#!/usr/bin/env python3
"""把本次扫描的候选合并导成 Excel（便于事后标注/核对）。

用法（Actions 里由 run_scan.sh 之后调用，或本地手动）：
    python scripts/export_scan_xlsx.py --run-dir output/<RUN_ID> --out scan_candidates.xlsx

Excel 里含「判定 / 真实买点日期 / 备注」三个空列，可直接标注后回传。
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path

FIELDS = ['symbol', 'direction', 'pattern', 'score', 'trigger_date', 'pullback_date',
          'event_date', 'confirm_date', 'bottom_left', 'bottom_right', 'zone_low', 'zone_high',
          'break_date', 'reclaim_date', 'prior_break_date', 'stage_top_date', 'stage_top',
          'fib618', 'zone_level', 'zone_kind', 'dist_atr', 'trendline_now', 'stop',
          'flat_before_break', 'flat_lo', 'flat_hi', 'flat_height', 'flat_break_depth_pct',
          'reclaimed_prior_high', 'price', 'last_close', 'atr',
          'nflag', 'risk_flags', 'risk_flags_shown', 'hit_levels', 'hit_confluence',
          'bear_bull_body', 'ma50_slope60_pct', 'vol_trend', 'leg_gain_pct', 'rsi14',
          'ret60_pct', 'chip_mid', 'chip_top', 'prior_high_level',
          'bars_since_touch', 'all_bear_pullback', 'touch_kind',
           # 2026-11-17 猎人口径的 12 栏（§5.38 用户定案：进 Excel／榜单）
           'pb_depth', 'pb_band', 'pb_bars_ratio',
           'fz_same_touch', 'fz_opp_touch', 'fz_dist_zone', 'fz_age_bars', 'pre_2b_bars',
           'target_zone', 'rr_ext618', 'rr_ext100', 'rr_money_zone',
           # 2026-11-18 双均线口径的测量栏（只列事实、不进分；抵扣价口径见 retest_scan.ma_overlay_fields）
           'ma_spread_pct', 'ded_headroom_20', 'ded_headroom_60', 'ded_below_frac_20',
           'clock_band', 'clock_g250', 'px_vs_sma200_pct', 'sma200_dist_atr',
           's200_touch_count']

HEAD = {'symbol': '代码', 'direction': '方向', 'pattern': '形态', 'score': '分数',
        'trigger_date': '触发日', 'pullback_date': '回调日', 'event_date': '翻回日',
        'confirm_date': '破线确认日', 'bottom_left': '左脚', 'bottom_right': '右脚',
        'zone_low': '底区低', 'zone_high': '底区高', 'break_date': '破底日',
        'reclaim_date': '翻回', 'prior_break_date': '破线日(通道线或前高)', 'stage_top_date': '见顶日',
        'stage_top': '见顶价', 'fib618': '0.618', 'zone_level': '触发水平',
        'zone_kind': '水平类型', 'dist_atr': '距水平ATR', 'trendline_now': '趋势线',
        'stop': '止损', 'flat_before_break': '破底前有横向区', 'flat_lo': '横向区低',
        'flat_hi': '横向区高', 'flat_height': '横向区高差', 'flat_break_depth_pct': '跌穿深度%区高',
        'reclaimed_prior_high': '今收≥破底前一根高', 'price': '现价', 'last_close': '今收', 'atr': 'ATR',
        'nflag': '风险标记数', 'risk_flags': '计入筛的标记', 'risk_flags_shown': '全部命中标记(仅显示)',
        'hit_levels': '同时命中水平', 'hit_confluence': '同时命中数',
        'bear_bull_body': '回调阴/阳实体比', 'ma50_slope60_pct': 'MA50六十日斜率%',
        'vol_trend': '量趋势20/60', 'leg_gain_pct': '前段涨幅%', 'rsi14': 'RSI14',
        'ret60_pct': '60日涨幅%', 'chip_mid': '筹码密集中轴', 'chip_top': '筹码箱体上沿',
        'prior_high_level': '前高水平(实为本段见顶价)',
        'bars_since_touch': '到位后到今天的根数', 'all_bear_pullback': '回调全阴线',
        'touch_kind': '触到的水平种类',
         # 猎人口径 12 栏（只列事实：数值与分档，不做买卖建议；深度以「见顶价→本段低」为 1）
         'pb_depth': '回踩深度(顶→本段低=1)', 'pb_band': '回踩深度档(0.618/0.70/0.73)',
         'pb_bars_ratio': '回踩根数÷推动根数',
         'fz_same_touch': '回踩进同向禁区(相对口径)', 'fz_opp_touch': '回踩进反向禁区(相对口径)',
         'fz_dist_zone': '最近同向禁区距÷该区高', 'fz_age_bars': '禁区形成后根数',
         'pre_2b_bars': '前置假突破距今根数', 'target_zone': '打钱目标(对面区最近水平)',
         'rr_ext618': '计划盈亏比(延伸0.618)', 'rr_ext100': '计划盈亏比(延伸1.00)',
         'rr_money_zone': '计划盈亏比(打钱区)',
         # 双均线口径测量（2026-11-18）：六线极差、抵扣价顺向余量/占比、时钟带、200 天线位置
         'ma_spread_pct': '均线六线极差%(20/60/120 SMA+EMA)',
         'ded_headroom_20': 'SMA20抵扣价顺向余量(ATR)',
         'ded_headroom_60': 'SMA60抵扣价顺向余量(ATR)',
         'ded_below_frac_20': 'SMA20抵扣价在顺向一侧比例',
         'clock_band': '时钟带(对数120根年化斜率)', 'clock_g250': '时钟斜率g250',
         'px_vs_sma200_pct': '今收离200天线%', 'sma200_dist_atr': '今收离200天线(ATR)',
         # 2026-11-18 晚：做空侧「第几次回抽接近200天线」（第3次起 S200_TOUCH_PENALTY 扣分）；非做空/不构成接近 = 空
         's200_touch_count': '回抽接近200天线(第几次)'}


def load_rows(run_dir: Path):
    rows = []
    for f in sorted(run_dir.rglob('shard_*.json')):
        try:
            d = json.loads(f.read_text(encoding='utf-8'))
        except Exception:
            continue
        rs = d.get('results') if isinstance(d, dict) else d
        if isinstance(rs, dict):
            rs = rs.get('results', [])
        rows += [r for r in (rs or []) if isinstance(r, dict)]
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run-dir', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    rows = load_rows(Path(a.run_dir))
    print('candidates:', len(rows))
    if not rows:
        return 0
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb = Workbook()
    ws = wb.active
    ws.title = '候选待标注'
    cols = [c for c in FIELDS if any(c in r for r in rows)] + ['判定', '真实买点日期', '备注']
    ws.append([HEAD.get(c, c) for c in cols])
    for cell in ws[1]:
        cell.font = Font(bold=True)
        cell.fill = PatternFill('solid', fgColor='DDEBF7')
    rows.sort(key=lambda r: (-float(r.get('score') or 0), str(r.get('pullback_date') or '')))
    for r in rows:
        ws.append([r.get(c, '') for c in cols[:-3]] + ['', '', ''])
    for j, c in enumerate(cols, 1):
        ws.column_dimensions[ws.cell(row=1, column=j).column_letter].width = 13 if j <= len(cols) - 3 else 16
    ws.freeze_panes = 'B2'
    ws.auto_filter.ref = 'A1:%s%d' % (ws.cell(row=1, column=len(cols)).column_letter, len(rows) + 1)
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    wb.save(a.out)
    print('wrote', a.out)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
