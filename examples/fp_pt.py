"""单独补跑 P / TSLA 的误报摸底，并打印异常（上一轮跑完 SIRI 就中断）。"""
import sys, traceback
from pathlib import Path
sys.path.insert(0, str(Path('.').resolve()))
sys.path.insert(0, str(Path('examples').resolve()))
import pandas as pd
import retest_scan as A
from parse_yahoo_html import load_all

CIRCLES = {}
for line in (Path('examples') / 'structures.csv').read_text(encoding='utf-8-sig').splitlines():
    p = [x.strip() for x in line.split(',')]
    if len(p) >= 4 and p[2] == 'entry':
        CIRCLES.setdefault(p[0].upper(), set()).add(pd.Timestamp(p[3]))

data = load_all()
print('CIRCLES keys:', sorted(CIRCLES))
for sym in ['P', 'TSLA']:
    df = data[sym].reset_index(drop=True)
    fires, errs = [], []
    for end in range(120, len(df)):
        try:
            r = A.scan_retest_long(sym, df.iloc[:end + 1].reset_index(drop=True))
            if r:
                fires.append(pd.Timestamp(r['trigger_date']))
        except Exception as exc:
            errs.append((str(df.Date.iloc[end].date()), '%s: %s' % (type(exc).__name__, exc)))
    evs = []
    for t in fires:
        if evs and (t - evs[-1][-1]).days <= 7:
            evs[-1].append(t)
        else:
            evs.append([t])
    n = len(df) - 120
    circ = CIRCLES.get(sym, set())
    print('\n%-8s 窗口%d根 触发%d bar → %d 事件 | 异常%d次' % (sym, n, len(fires), len(evs), len(errs)))
    if errs:
        print('  异常样本:', errs[0], ('… 共%d' % len(errs)) if len(errs) > 1 else '')
    for e in evs:
        tag = '★含你的圈' if any(c in circ and (e[0] - c).days <= 10 and (c - e[-1]).days <= 3 for c in circ) else ''
        print('   %s ~ %s (%d bar) %s' % (e[0].date(), e[-1].date(), len(e), tag))
