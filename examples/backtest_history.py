"""历史触发日回测（可复用）。

用法：
    python examples/backtest_history.py                      # 用 data/history/*.csv
    python examples/backtest_history.py --horizons 3 7 20    # 自定义持有天数
    python examples/backtest_history.py --out backtest_signals.csv

对每只标的走完整段历史，列出**每个**成立过的触发日，并按两种买入口径统计
N 天后的胜率、平均、最好、最坏：
    close    = 触发日收盘价买入
    nextopen = 触发日次日开盘买入（更接近看到信号后动手）
明细存 CSV，可直接在 Excel 里继续筛（分数 / dist_atr / 水平类型 / 横向区）。
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
import pandas as pd
import retest_scan as R


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', default='data/history')
    ap.add_argument('--horizons', type=int, nargs='+', default=[3, 7, 20])
    ap.add_argument('--out', default='backtest_signals.csv')
    ap.add_argument('--min-bars', type=int, default=150)
    a = ap.parse_args()

    hs = a.horizons
    sigs, errors = [], []
    files = sorted(p for p in Path(a.dir).glob('*.csv') if p.name != 'manifest.csv')
    for f in files:
        sym = f.stem
        df = pd.read_csv(f, parse_dates=['Date']).reset_index(drop=True)
        if len(df) < a.min_bars:
            continue
        try:
            rows = R.scan_retest_history(sym, df)
        except Exception as exc:
            # 修（2026-11-10 晚三）：切片优先级 —— 'a' % (x, y)[:120] 解析成 'a' % ((x, y)[:120])，
            # 长度 2 的元组切片等于它自己，所以 [:120] 完全没截到字符串，报错信息照旧全长入库。
            errors.append(('%s: %r' % (sym, exc))[:120]); continue
        O = df['Open'].astype(float).to_numpy(); C = df['Close'].astype(float).to_numpy()
        H = df['High'].astype(float).to_numpy(); Lo = df['Low'].astype(float).to_numpy()
        n = len(df)
        for r in rows:
            k = int(r['trigger_index'])
            rec = {'symbol': sym, 'date': r['trigger_date'], 'idx': k, 'kind': r['zone_kind'],
                   'score': float(r['score']), 'dist_atr': r.get('dist_atr'),
                   'flat_before_break': r.get('flat_before_break'),
                   'hit_levels': r.get('hit_levels'), 'hit_confluence': r.get('hit_confluence'),
                   'chip_mid': r.get('chip_mid'), 'chip_top': r.get('chip_top'),
                   'prior_high_level': r.get('prior_high_level'),
                   'speed_ratio': r.get('speed_ratio'), 'pull_vol_ratio': r.get('pull_vol_ratio'),
                   'up_speed_atr': r.get('up_speed_atr'), 'pullback_speed_atr': r.get('pullback_speed_atr'),
                   'pull_vol_vs_60d': r.get('pull_vol_vs_60d'),
                    'nflag': r.get('nflag'), 'risk_flags': r.get('risk_flags'),
                    'risk_flags_shown': r.get('risk_flags_shown'),
                    'bear_bull_body': r.get('bear_bull_body'), 'vol_trend': r.get('vol_trend'),
                    'ma50_slope60_pct': r.get('ma50_slope60_pct'), 'leg_gain_pct': r.get('leg_gain_pct'),
                    'rsi14': r.get('rsi14'), 'ret60_pct': r.get('ret60_pct'),
                    'bars_since_touch': r.get('bars_since_touch'),
                    'flat_pen_pct': r.get('flat_pen_pct'), 'all_bear_pullback': r.get('all_bear_pullback'),
                    'flat_before_break': r.get('flat_before_break'),
                    'hit_levels': r.get('hit_levels'), 'hit_confluence': r.get('hit_confluence'),
                   'long_box_before_flip': r.get('long_box_before_flip'),
                   'bottom_left': r.get('bottom_left'), 'bottom_right': r.get('bottom_right'),
                   'break_date': r.get('break_date'), 'stage_top_date': r.get('stage_top_date'),
                   'fib618': r.get('fib618'), 'zone_level': r.get('zone_level'),
                   # 底部时长/位置（2026-11-11 加分实验的特征口径，生产代码已同口径输出）
                   'base_span_bars': r.get('base_span_bars'),
                   'base_pos_in_range': r.get('base_pos_in_range'),
                   'ref_bars': r.get('ref_bars'),
                   'bump_span': r.get('bump_span'), 'bump_pos': r.get('bump_pos'),
                   'bump_combo': r.get('bump_combo'),
                    # ---- 2026-11-17 融入猎人口径（hunter-trading-system）：只带字段，不改判定/分数 ----
                    #      生产行本来就有 stop/target_618/target_full，原先回测没带出来，
                    #      所以「R:R≥1.5」「打钱 vs 延伸尺」这类判据以前测不了。做空镜像帧上
                    #      target_zone 已由 _unmirror_row 还原成真实价格；pb_depth / pb_bars_ratio /
                    #      rr_* 是比值（分子分母一起取负）→ 天然 flip 不变，无需还原。
                    'price': r.get('price'), 'stop': r.get('stop'),
                    'target_618': r.get('target_618'), 'target_full': r.get('target_full'),
                    'target_zone': r.get('target_zone'),
                    'pb_depth': r.get('pb_depth'), 'pb_band': r.get('pb_band'),
                    'pb_bars_ratio': r.get('pb_bars_ratio'),
                    'fz_same_touch': r.get('fz_same_touch'), 'fz_opp_touch': r.get('fz_opp_touch'),
                    'fz_dist_zone': r.get('fz_dist_zone'), 'fz_age_bars': r.get('fz_age_bars'),
                    'pre_2b_bars': r.get('pre_2b_bars'),
                    'rr_ext618': r.get('rr_ext618'), 'rr_ext100': r.get('rr_ext100'),
                    'rr_money_zone': r.get('rr_money_zone')}
            for mode, entry in (('close', C[k]), ('nextopen', O[k + 1] if k + 1 < n else np.nan)):
                if not np.isfinite(entry) or entry <= 0:
                    continue
                for h in hs:
                    j = k + h
                    if j >= n:
                        continue
                    rec['%s_%d' % (mode, h)] = (C[j] - entry) / entry * 100.0
                    rec['%s_%d_hi' % (mode, h)] = (H[k + 1:j + 1].max() - entry) / entry * 100.0
                    rec['%s_%d_lo' % (mode, h)] = (Lo[k + 1:j + 1].min() - entry) / entry * 100.0
            sigs.append(rec)

    if not sigs:
        print('没有信号（数据够不够？%s）' % a.dir); return 1
    S = pd.DataFrame(sigs)
    print('标的 %d 只 → 信号 %d 条 | 跨度 %s ~ %s | 水平类型 %s'
          % (S.symbol.nunique(), len(S), S.date.min(), S.date.max(),
             S.kind.value_counts().to_dict()))
    if errors:
        print('出错 %d 只:' % len(errors)); [print('   ', e) for e in errors[:8]]

    for prefix, lab in (('close', '触发日收盘价买'), ('nextopen', '次日开盘买')):
        print('\n=== %s ===' % lab)
        print('%-6s %-7s %-7s %-9s %-9s %-9s' % ('持有', '样本', '胜率', '平均%', '最好%', '最坏%'))
        for h in hs:
            c = prefix + '_' + str(h)
            v = S[c].dropna() if c in S else pd.Series(dtype=float)
            if not len(v):
                continue
            print('%-6d %-7d %-6.0f%% %-9.1f %-9.1f %-9.1f'
                  % (h, len(v), (v > 0).mean() * 100, v.mean(), v.max(), v.min()))

    col = 'nextopen_%d' % hs[-1]
    if col in S:
        q = S.dropna(subset=[col])
        print('\n=== 分数阈值（次日开盘买、持有 %d 天）===' % hs[-1])
        for th in (0, 70, 75, 79, 83, 86):
            s = q[q['score'] >= th]
            if len(s) < 15:
                break
            print('  score>=%-3d n=%-4d (%2.0f%% 留) 胜率 %3.0f%% 平均 %+5.2f%% 最差 %+5.1f%%'
                  % (th, len(s), len(s) / len(q) * 100, (s[col] > 0).mean() * 100, s[col].mean(), s[col].min()))
        print('\n=== 水平类型 ===')
        for k, sub in q.groupby('kind'):
            print('  %-9s n=%-4d 胜率 %3.0f%% 平均 %+5.2f%%' % (k, len(sub), (sub[col] > 0).mean() * 100, sub[col].mean()))
    S.to_csv(a.out, index=False, encoding='utf-8-sig')
    print('\n明细已存:', Path(a.out).resolve(), '(%d 行)' % len(S))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
