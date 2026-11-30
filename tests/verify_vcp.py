"""tests/verify_vcp.py — VCP/杯柄 port 的忠實度驗證（離線，不打網路）。

對照素材（CONTRACT §6）：
  extracted/us-vcp-cup-handle-scan-46072410834/worker_01..worker_06/
      shard_01_data.pkl   = 原 run 的 stage2 原始 frame（不復權、10mo、帶 'Date' 欄）
      final_output.json   = 同 worker 的原結果（results[]，19 欄記錄）

檢查項目：
  A. 命中集合一致（過濾前，原倉語意）：pkl 內每一檔，port 用 `rules=V.RULES_LEGACY`
     （= 原倉的相鄰收縮段規則：深度只要小一點點就算、收縮段可共用同一個 swing high）
     有無命中 == 原記錄有無命中。
  B. 記錄欄位一致（abs tol 1e-9，比對在「新結構過濾前」的 legacy 路徑上）：
     pattern / stage / pivot / price / score / contractions / contraction_count /
     distance_to_pivot_pct / tight_range_pct_10d / feature_label / volume_feature /
     last_pullback_date / breakout_date / avg_20d_dollar_volume_m / matched_patterns /
     _sort_score / _sort_breakout_date / _sort_pullback_date。
  C. 日期擴充欄自洽：start<=end、low<=high、日期都在 frame 範圍內、
     depth_pct ≈ contractions 序列、first_high_date == 第一個收縮 start_date、
     pivot_date 那根的 High == pivot、trigger_date == breakout_date or last_pullback_date。
  D. marks 自洽：日期在 frame 範圍內、rect p1<=p2、價位落在 frame 高低區間內；打印類型計數。
  E. 杯柄路徑 smoke：直接呼叫 detect_cup_handle，確認可跑不抛錯（原 run 杯柄 0 條）。
  F. production 路徑（預設 rules = disjoint + 帶幅度的深度遞減）的結構不變式：
     收縮段時間上不重疊且依時間先後排列（start_n > end_(n-1)）、深度嚴格遞減到位
     （d_n <= min(d_(n-1)*factor, d_(n-1)-min_pp)）、收縮 rect 框數 == contraction_count、
     框的 d1/d2/p1/p2 == 該段自己的起訖日與 swing 高低、label 帶日期跨度與高低價。
  G. 新規則的單元級斷言：_group_pullbacks_by_swing_high 同 high 只留最深低點；
     _contraction_pair_ok 擋重疊、擋「四捨五入後相等」的假遞減。

跑法：python tests/verify_vcp.py [worker 數，預設 6]
"""
from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]           # us-all-scanner/
ART = ROOT.parent / "extracted" / "us-vcp-cup-handle-scan-46072410834"
TOL = 1e-9

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding='utf-8')
    except Exception:
        pass

sys.path.insert(0, str(ROOT))
from scanners import vcp as V                        # noqa: E402


# ---------------------------------------------------------------- 讀 pandas3 寫的 pkl
# artifact 的 pkl 由 CI 上的 pandas 3.x / numpy 2.x 序列化（datetime64[s]、StringArray），
# 本機 pandas 2.3 的 NDArrayBacked.__setstate__ 吃不下 → 用自訂 Unpickler 轉 ds 欄。
class _Pending:
    __slots__ = ('cls', 'state')

    def __init__(self, cls):
        self.cls = cls
        self.state = None

    def __setstate__(self, state):
        self.state = state


def _ndarraybacked(cls, change_state, state):
    obj = _Pending(cls)
    if state is not None:
        obj.state = state
    return obj


def _conv(x):
    if not isinstance(x, _Pending):
        return x
    st = x.state
    vals = st.get('_data') if isinstance(st, dict) else (st[-1] if isinstance(st, tuple) else st)
    if isinstance(vals, np.ndarray):
        if vals.dtype.kind == 'M':
            return vals.astype('datetime64[ns]')
        return np.asarray(vals, dtype=object)
    return np.asarray(vals, dtype=object)


class _Blk:
    __slots__ = ('values', 'placement', 'ndim')

    def __init__(self, values, placement, ndim):
        self.values, self.placement, self.ndim = values, placement, ndim


def _unpickle_block(*args, **kw):
    from pandas.core.internals import make_block
    values = _conv(args[0])
    placement = args[1] if len(args) > 1 else kw.get('placement')
    ndim = args[2] if len(args) > 2 else kw.get('ndim', 2)
    if isinstance(placement, slice):
        n = values.shape[1] if isinstance(values, np.ndarray) and values.ndim > 1 else 0
        placement = np.arange(*placement.indices(n))
    if not isinstance(placement, np.ndarray):
        placement = np.asarray(placement)
    return _Blk(values, placement, ndim)


def _to_block(b):
    from pandas.core.internals import make_block
    b = _conv(b)
    if isinstance(b, _Blk):
        return make_block(b.values, placement=b.placement, ndim=b.ndim)
    return b


class _BMShim(pd.core.internals.managers.BlockManager):
    def __new__(cls, *args, **kw):
        if args or kw:
            from pandas.core.internals.managers import BlockManager as BM
            return BM([_to_block(b) for b in args[0]], [_conv(a) for a in args[1]])
        return object.__new__(cls)

    def __init__(self, *args, **kw):
        pass

    def __setstate__(self, state):
        from pandas.core.internals.managers import BlockManager as BM
        if isinstance(state, dict):
            object.__setattr__(self, '_axes', [_conv(a) for a in (state.get('_axes') or [])])
            object.__setattr__(self, '_blocks', [_to_block(b) for b in (state.get('_blocks') or [])])
            return
        if isinstance(state, tuple) and len(state) >= 2:
            object.__setattr__(self, '_blocks', [_to_block(b) for b in state[0]])
            object.__setattr__(self, '_axes', [_conv(a) for a in state[1]])
            return
        BM.__setstate__(self, state)


def _new_index(cls, d=None, *extra):
    if isinstance(d, dict):
        name = d.get('name')
        if 'start' in d:
            return pd.RangeIndex(d['start'], d['stop'], d.get('step', 1), name=name)
        data = _conv(d.get('data'))
    else:
        name = None
        data = _conv(d)
    if data is None:
        return cls.__new__(cls)
    if isinstance(data, np.ndarray) and data.dtype.kind == 'M':
        return pd.DatetimeIndex(data, name=name)
    return pd.Index(data, name=name)


class _Shim(pickle.Unpickler):
    def find_class(self, module, name):
        if module == 'pandas._libs.arrays' and name == '__pyx_unpickle_NDArrayBacked':
            return _ndarraybacked
        if module == 'pandas._libs.internals' and name == '_unpickle_block':
            return _unpickle_block
        if module == 'pandas.core.internals.managers' and name == 'BlockManager':
            return _BMShim
        if module == 'pandas.core.indexes.base' and name == '_new_Index':
            return _new_index
        return super().find_class(module, name)


def load_frames(pkl_path: Path) -> dict[str, pd.DataFrame]:
    with open(pkl_path, 'rb') as fh:
        obj = _Shim(fh).load()
    out = {}
    for k, v in obj.items():
        if isinstance(v, pd.DataFrame):
            out[str(k)] = v
    return out


# ---------------------------------------------------------------- 比對工具
def eq_num(a, b, tol=TOL) -> bool:
    if a is None or b is None:
        return a == b
    try:
        return abs(float(a) - float(b)) <= tol
    except (TypeError, ValueError):
        return False


COMPARE_NUM = ['pivot', 'price', 'score', 'distance_to_pivot_pct', 'tight_range_pct_10d',
               'avg_20d_dollar_volume_m', '_sort_score']
COMPARE_STR = ['pattern', 'stage', 'feature_label', 'volume_feature', 'last_pullback_date',
               'breakout_date', '_sort_breakout_date', '_sort_pullback_date']
COMPARE_INT = ['contraction_count']


def compare_row(orig: dict, det: dict, problems: list, sym: str):
    for k in COMPARE_NUM:
        if k in orig and not eq_num(orig[k], det.get(k)):
            problems.append(f"{sym}: {k} 原={orig[k]!r} port={det.get(k)!r}")
    for k in COMPARE_STR:
        if k in orig and str(orig[k]) != str(det.get(k, '')):
            problems.append(f"{sym}: {k} 原={orig[k]!r} port={det.get(k)!r}")
    for k in COMPARE_INT:
        if k in orig and int(orig[k]) != int(det.get(k, -1)):
            problems.append(f"{sym}: {k} 原={orig[k]!r} port={det.get(k)!r}")
    if 'contractions' in orig:
        a, b = list(orig['contractions']), list(det.get('contractions') or [])
        if len(a) != len(b) or not all(eq_num(x, y) for x, y in zip(a, b)):
            problems.append(f"{sym}: contractions 原={a} port={b}")
    for k in ('cup_depth_pct', 'handle_depth_pct', 'handle_days'):
        if k in orig and not eq_num(orig[k], det.get(k)):
            problems.append(f"{sym}: {k} 原={orig[k]!r} port={det.get(k)!r}")
    oa = sorted(orig.get('matched_patterns') or [])
    ob = sorted(det.get('matched_patterns') or [])
    if oa != ob:
        problems.append(f"{sym}: matched_patterns 原={oa} port={ob}")


def check_dates(det: dict, frame: pd.DataFrame, problems: list, sym: str):
    dts = pd.to_datetime(frame['Date'] if 'Date' in frame.columns else frame.index)
    lo_d, hi_d = dts.min(), dts.max()

    def in_range(ds, what):
        if ds is None:
            return
        d = pd.Timestamp(ds)
        if not (lo_d <= d <= hi_d):
            problems.append(f"{sym}: {what} 日期 {ds} 不在 frame 範圍 [{lo_d.date()}..{hi_d.date()}]")

    cds = det.get('contractions_dated') or []
    cons = det.get('contractions') or []
    for i, c in enumerate(cds):
        if c['start_date'] > c['end_date']:
            problems.append(f"{sym}: 收縮{i} start_date > end_date ({c['start_date']} > {c['end_date']})")
        if c['low_price'] > c['high_price']:
            problems.append(f"{sym}: 收縮{i} low > high ({c['low_price']} > {c['high_price']})")
        in_range(c['start_date'], f"收縮{i}.start_date")
        in_range(c['end_date'], f"收縮{i}.end_date")
        if i < len(cons) and abs(c['depth_pct'] - cons[i]) > 0.05 + TOL:
            problems.append(f"{sym}: 收縮{i} depth_pct={c['depth_pct']} 與 contractions={cons[i]} 不符")
    if cds and det.get('first_high_date') != cds[0]['start_date']:
        problems.append(f"{sym}: first_high_date={det.get('first_high_date')} != 收縮1 start={cds[0]['start_date']}")
    if cons and len(cds) != len(cons):
        problems.append(f"{sym}: contractions_dated={len(cds)} != contractions={len(cons)}")

    in_range(det.get('pivot_date'), 'pivot_date')
    # pivot 那根的 High 必須就是 pivot 價位（日期維度與價位互相對得上）
    if det.get('pivot_date') and det.get('pivot') is not None:
        sel = np.asarray(dts == pd.Timestamp(det['pivot_date']))
        if sel.any():
            hi_at = float(np.max(frame['High'].astype(float).to_numpy()[sel]))
            if abs(round(hi_at, 2) - float(det['pivot'])) > 0.011:
                problems.append(f"{sym}: pivot_date {det['pivot_date']} 的 High {hi_at} != pivot {det['pivot']}")
        else:
            problems.append(f"{sym}: pivot_date {det['pivot_date']} 不在 frame 日期內")
    # tight range 必須是最後 LAST_TIGHT_WINDOW 根
    if det.get('tight_range_start_date') and det.get('tight_range_end_date'):
        span = int(np.sum((np.asarray(dts) >= np.datetime64(det['tight_range_start_date'])) &
                          (np.asarray(dts) <= np.datetime64(det['tight_range_end_date']))))
        if span != V.LAST_TIGHT_WINDOW:
            problems.append(f"{sym}: tight range 跨 {span} 根 != LAST_TIGHT_WINDOW={V.LAST_TIGHT_WINDOW}")
    in_range(det.get('tight_range_start_date'), 'tight_range_start_date')
    in_range(det.get('tight_range_end_date'), 'tight_range_end_date')
    if det.get('tight_range_start_date') and det.get('tight_range_end_date') and \
       det['tight_range_start_date'] > det['tight_range_end_date']:
        problems.append(f"{sym}: tight range start > end")
    if det.get('tight_range_low') is not None and det.get('tight_range_high') is not None and \
       det['tight_range_low'] > det['tight_range_high']:
        problems.append(f"{sym}: tight range low > high")

    # 杯柄日期維度
    for k in ('left_rim_date', 'right_rim_date', 'cup_low_date', 'handle_start_date',
              'handle_end_date', 'handle_low_date', 'handle_high_date'):
        if det.get(k) is not None:
            in_range(det[k], k)
    if det.get('left_rim_date') and det.get('cup_low_date') and det.get('right_rim_date'):
        if not (det['left_rim_date'] <= det['cup_low_date'] <= det['right_rim_date']):
            problems.append(f"{sym}: 杯沿/杯底日期順序異常 "
                            f"{det['left_rim_date']} / {det['cup_low_date']} / {det['right_rim_date']}")
    if det.get('handle_start_date') and det.get('handle_end_date') and \
       det['handle_start_date'] > det['handle_end_date']:
        problems.append(f"{sym}: handle start > end")
    if det.get('handle_low_price') is not None and det.get('handle_high_price') is not None and \
       det['handle_low_price'] > det['handle_high_price']:
        problems.append(f"{sym}: handle low > high")
    if det.get('cup_low_price') is not None and det.get('cup_high_price') is not None and \
       det['cup_low_price'] > det['cup_high_price']:
        problems.append(f"{sym}: cup_low_price > cup_high_price")


def check_marks(hit: dict, frame: pd.DataFrame, problems: list, sym: str, mark_counts: dict):
    dts = pd.to_datetime(frame['Date'] if 'Date' in frame.columns else frame.index)
    lo_d, hi_d = dts.min(), dts.max()
    p_lo = float(frame['Low'].astype(float).min())
    p_hi = float(frame['High'].astype(float).max())
    # mark 價位來自 round(...,2/4) 的擴充欄，容許 0.01 或 0.1% 的取整誤差
    pad = max(0.01, abs(p_hi) * 0.001, abs(p_lo) * 0.001)
    for m in hit.get('marks') or []:
        t = m.get('type')
        mark_counts[t] = mark_counts.get(t, 0) + 1
        if t not in ('hline', 'rect', 'point', 'path', 'vline'):
            problems.append(f"{sym}: 非法 mark type {t}")
            continue
        for k in ('d1', 'd2', 'd'):
            v = m.get(k)
            if v is None:
                continue
            d = pd.Timestamp(v)
            if not (lo_d <= d <= hi_d):
                problems.append(f"{sym}: mark {t}.{k}={v} 超出 frame 日期範圍")
        ps = []
        if t in ('hline', 'point'):
            ps = [m.get('p')]
        elif t == 'rect':
            ps = [m.get('p1'), m.get('p2')]
            if m.get('p1') is not None and m.get('p2') is not None and m['p1'] > m['p2']:
                problems.append(f"{sym}: mark rect p1 > p2")
            if m.get('d2') is not None and m.get('d1') is not None and m['d1'] > m['d2']:
                problems.append(f"{sym}: mark rect d1 > d2")
        elif t == 'path':
            ps = [p[1] for p in (m.get('pts') or [])]
            for p in m.get('pts') or []:
                d = pd.Timestamp(p[0])
                if not (lo_d <= d <= hi_d):
                    problems.append(f"{sym}: mark path 日期 {p[0]} 超出 frame 範圍")
        for p in ps:
            if p is None:
                problems.append(f"{sym}: mark {t} 缺價格")
            elif not (p_lo - pad <= float(p) <= p_hi + pad):
                problems.append(f"{sym}: mark {t} 價格 {p} 不在 frame 高低區間 [{p_lo:.2f},{p_hi:.2f}]")
        if m.get('color') not in ('support', 'resist', 'fib', 'stop', 'target', 'structure', 'trigger', 'note'):
            problems.append(f"{sym}: mark {t} 非法 color {m.get('color')}")


# ---------------------------------------------------------------- F. production 路徑的結構不變式
def check_structure(hit: dict, frame: pd.DataFrame, problems: list, sym: str, stats: dict):
    """預設 rules（disjoint + 帶幅度的深度遞減）跑出來的命中必須滿足的結構條件。"""
    det = hit['detail']
    cds = det.get('contractions_dated') or []
    cons = det.get('contractions') or []
    n = det.get('contraction_count')
    stats['strict_rows'] += 1
    if not cds:
        problems.append(f"{sym}: production 命中但 contractions_dated 空")
        return
    if not (len(cds) == len(cons) == n):
        problems.append(f"{sym}: 段數不一致 dated={len(cds)} contractions={len(cons)} count={n}")

    # 1) 收縮段依時間先後、彼此不重疊：第 n 段的起點必須晚於第 n-1 段的終點
    for i in range(1, len(cds)):
        if cds[i]['start_date'] <= cds[i - 1]['end_date']:
            problems.append(f"{sym}: 收縮{i + 1} 起點 {cds[i]['start_date']} 未晚於收縮{i} 終點 "
                            f"{cds[i - 1]['end_date']}（時間重疊）")

    # 2) 深度必須「遞減到位」：d_n <= min(d_(n-1)*factor, d_(n-1)-min_pp)
    ru = det.get('structure_rules') or {}
    factor = ru.get('contraction_decrease_factor', V.CONTRACTION_DECREASE_FACTOR)
    min_pp = ru.get('contraction_min_decrease_pp', V.CONTRACTION_MIN_DECREASE_PP)
    if not ru.get('require_disjoint_contractions', True) or not ru.get('require_decreasing_contractions', True):
        problems.append(f"{sym}: production 命中但規則開關被關掉 {ru}")
    for i in range(1, len(cds)):
        prev, cur = cds[i - 1]['depth_pct'], cds[i]['depth_pct']
        limit = min(prev * factor, prev - min_pp)
        if cur > limit + 1e-9:
            problems.append(f"{sym}: 收縮{i + 1} 深度未遞減到位 {prev}→{cur}（上限 {limit:.2f}，"
                            f"factor={factor} min_pp={min_pp}）")
        if round(cur, 1) >= round(prev, 1):
            problems.append(f"{sym}: 收縮{i + 1} 顯示深度未遞減 {round(prev, 1)}→{round(cur, 1)}")

    # 3) 收縮 rect 框數 == contraction_count；框 = 該段自己的起訖日 + 高低；label 帶日期與高低價
    rects = [m for m in (hit.get('marks') or [])
             if m.get('type') == 'rect' and '次收縮' in (m.get('label') or '')]
    if len(rects) != n:
        problems.append(f"{sym}: 收縮 rect 框數 {len(rects)} != contraction_count {n}")
    for i, (m, c) in enumerate(zip(rects, cds), start=1):
        if m['d1'] != c['start_date'] or m['d2'] != c['end_date']:
            problems.append(f"{sym}: 收縮框{i} 日期 {m['d1']}~{m['d2']} != 該段 {c['start_date']}~{c['end_date']}")
        if abs(m['p1'] - c['low_price']) > 1e-9 or abs(m['p2'] - c['high_price']) > 1e-9:
            problems.append(f"{sym}: 收縮框{i} 上下緣 {m['p1']}~{m['p2']} != 該段低高 "
                            f"{c['low_price']}~{c['high_price']}")
        lab = m.get('label') or ''
        if c['start_date'] not in lab or c['end_date'] not in lab:
            problems.append(f"{sym}: 收縮框{i} label 缺日期跨度：{lab}")
        if f"{c['high_price']:.2f}" not in lab or f"{c['low_price']:.2f}" not in lab:
            problems.append(f"{sym}: 收縮框{i} label 缺高低價：{lab}")
    for i in range(1, len(rects)):
        for j in range(i):
            if rects[j]['d2'] >= rects[i]['d1']:
                problems.append(f"{sym}: 收縮框{i + 1} 與框{j + 1} 重疊 "
                                f"{rects[j]['d1']}~{rects[j]['d2']} / {rects[i]['d1']}~{rects[i]['d2']}")

    # 4) 深度序列（1 位小數口徑）必須嚴格遞減
    for i in range(1, len(cons)):
        if cons[i] >= cons[i - 1]:
            problems.append(f"{sym}: contractions 顯示值非嚴格遞減 {cons}")
            break

    # 5) 框的上下緣是該段自己的 swing 高低，必須落在該段區間內（不被段內極值超出）
    for i, c in enumerate(cds, start=1):
        if c['seg_high'] < c['high_price'] - 1e-9 or c['seg_low'] > c['low_price'] + 1e-9:
            problems.append(f"{sym}: 收縮段{i} 段內極值 {c['seg_high']}/{c['seg_low']} 不含 swing 高低 "
                            f"{c['high_price']}/{c['low_price']}")


# ---------------------------------------------------------------- G. 新規則的單元級斷言
def check_new_rule_units(problems: list, stats: dict):
    """直接驗兩條新規則的接受/拒絕邊界（不用真實資料）。"""
    def pb(hi, li, hp, lp):
        dd = (hp - lp) / hp
        return {'high_idx': hi, 'low_idx': li, 'high_price': hp, 'low_price': lp,
                'drawdown': dd, 'seg_high': hp * 1.02, 'seg_low': lp * 0.98,
                'seg_bars': li - hi + 1,
                'date': pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(li))}

    # G1：同一個 swing high 後面的多個局部低點 → 只留最深那個（同 high 只成一段）
    cands = [pb(10, 17, 100.0, 87.0), pb(10, 24, 100.0, 90.5), pb(30, 40, 104.0, 99.0)]
    grouped = V._group_pullbacks_by_swing_high(cands)
    stats['unit_group'] = [(g['high_idx'], g['low_idx'], round(g['drawdown'] * 100, 2)) for g in grouped]
    if [(g['high_idx'], g['low_idx']) for g in grouped] != [(10, 17), (30, 40)]:
        problems.append(f"G1: _group_pullbacks_by_swing_high 切分異常 {stats['unit_group']}")
    elif grouped[1]['high_idx'] <= grouped[0]['low_idx']:
        problems.append("G1: 分組後的段仍然時間重疊")

    rules = dict(V.CONTRACTION_RULES)
    # G2：cur 的 high 沒在 prev 的 low 之後（同 high 共用）→ 規則 1 擋
    ok, why = V._contraction_pair_ok(pb(10, 20, 100.0, 87.0), pb(10, 26, 100.0, 90.0), rules)
    if ok or why != 'overlap':
        problems.append(f"G2: 重疊段未被規則 1 擋掉 (ok={ok}, why={why})")

    # G3：深度只差 0.07 個百分點（四捨五入後都是 26.7）→ 規則 2 擋
    a, b = pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 76.3)
    stats['unit_pair_g3'] = (round(a['drawdown'] * 100, 2), round(b['drawdown'] * 100, 2))
    ok, why = V._contraction_pair_ok(a, b, rules)
    if ok or why != 'dd_not_shrink':
        problems.append(f"G3: 假遞減 {stats['unit_pair_g3']} 未被規則 2 擋掉 (ok={ok}, why={why})")

    # G4：真收窄（26.70% → 24.04%）且不重疊 → 放行
    ok, why = V._contraction_pair_ok(pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 79.0), rules)
    if not ok:
        problems.append(f"G4: 合法收窄段被誤擋 (why={why})")

    # G5：同兩例在 legacy 規則下都要放行（證明差異來自新規則，不是別的閘門）
    ok_ov, _ = V._contraction_pair_ok(pb(10, 20, 100.0, 87.0), pb(10, 26, 100.0, 90.0), V.RULES_LEGACY)
    ok_fake, _ = V._contraction_pair_ok(a, b, V.RULES_LEGACY)
    if not (ok_ov and ok_fake):
        problems.append(f"G5: legacy 規則未放行對照例 (overlap={ok_ov}, fake_decrease={ok_fake})")


# ---------------------------------------------------------------- 附加自測（原 run 沒有杯柄命中，補兩條）
def as_index_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """把原 pkl 的 'Date' 欄形式改成 CONTRACT §3 的 DatetimeIndex 形式。"""
    f = frame.copy()
    f.index = pd.to_datetime(f['Date'])
    return f.drop(columns=['Date'])


def synthetic_cup_frame() -> pd.DataFrame:
    """人造杯柄（DatetimeIndex、無 'Date' 欄 → 同時驗 _attach_date_col）。
    設計：左杯沿 recent idx30、杯底 idx60、右杯沿 idx150、柄 idx151..179（柄低 idx165）。"""
    n = 230
    o = np.zeros(n); h = np.zeros(n); l = np.zeros(n); c = np.zeros(n); v = np.full(n, 1_000_000.0)
    def bar(i, op, cl, vol=1_000_000.0):
        o[i], c[i] = op, cl
        h[i] = max(op, cl) + 0.05
        l[i] = min(op, cl) - 0.05
        v[i] = vol
    for i in range(0, 80):                      # 杯前上升段 70 → 99
        bar(i, 70 + 29 * (i - 1) / 79 if i else 70.0, 70 + 29 * i / 79)
    bar(80, 99.0, 100.0)                        # 左杯沿（recent idx30）High 100.05
    for i in range(81, 111):                    # 左半杯下降 100 → 80
        bar(i, c[i - 1], 100 - 20 * (i - 80) / 30)
    for i in range(111, 118):                   # 杯底平段
        bar(i, 80.0, 80.0)
    for i in range(118, 200):                   # 右半杯回升 80 → 99.5
        bar(i, c[i - 1], 80 + 19.5 * (i - 117) / 82)
    bar(200, 99.5, 100.0)                       # 右杯沿（recent idx150）High 100.05
    for i in range(201, 230):                   # 柄：93.0–93.9 平順整理（recent idx151..179）
        if i == 215:                            # 柄低點（recent idx165 → handle_days=15）
            bar(i, 93.2, 92.95, 300_000.0)
        else:
            mid = 93.4 + 0.15 * ((i % 4) - 1.5)
            bar(i, mid + 0.15, mid - 0.05, 300_000.0)
    idx = pd.bdate_range('2025-06-02', periods=n)
    return pd.DataFrame({'Open': o, 'High': h, 'Low': l, 'Close': c, 'Volume': v}, index=idx)


def check_cup_selftest(problems: list, mark_counts: dict, stats: dict):
    frame = synthetic_cup_frame()
    row = V.detect_cup_handle('CUPTEST', frame, None)
    if not row:
        problems.append("CUPTEST: 人造杯柄未被 detect_cup_handle 抓到（自測形態不合規）")
        return
    stats['cup_selftest'] = row
    need = ['left_rim_date', 'right_rim_date', 'cup_low_date', 'handle_start_date',
            'handle_end_date', 'handle_low_date', 'handle_low_price', 'handle_high_price',
            'cup_high_price', 'cup_low_price', 'pivot_date', 'fib618', 'as_of_date']
    for k in need:
        if row.get(k) in (None, ''):
            problems.append(f"CUPTEST: 缺日期/價位擴充欄 {k}")
    if row.get('left_rim_date') and row.get('cup_low_date') and row.get('right_rim_date'):
        if not (row['left_rim_date'] <= row['cup_low_date'] <= row['right_rim_date']):
            problems.append("CUPTEST: 杯沿/杯底日期順序異常")
    if not (row['right_rim_date'] <= row['handle_start_date'] <= row['handle_low_date'] <= row['handle_end_date']):
        problems.append("CUPTEST: 柄日期順序異常")
    if row['handle_low_price'] > row['handle_high_price']:
        problems.append("CUPTEST: handle_low_price > handle_high_price")
    hit = V._to_hit('CUPTEST', row)
    check_marks(hit, frame, problems, 'CUPTEST', mark_counts)
    kinds = {m['type'] for m in hit['marks']}
    for t in ('path', 'hline', 'rect', 'vline'):
        if t not in kinds:
            problems.append(f"CUPTEST: marks 缺 {t}")
    if hit['direction'] != '做多' or hit['levels'].get('pivot') is None:
        problems.append("CUPTEST: Hit 契約欄位異常")
    if hit['trigger_date'] != row['last_pullback_date']:
        problems.append(f"CUPTEST: trigger_date={hit['trigger_date']} != last_pullback_date")
    # BOTH 組合自測：VCP 與杯柄同時命中時只出一條 pattern='BOTH'
    best = V.detect_best_pattern('CUPTEST', frame, None)
    stats['cup_selftest_best'] = best.get('pattern') if best else None
    stats['cup_selftest_matched'] = list(best.get('matched_patterns') or []) if best else []


def check_both_marks_composition(vcp_row: dict, cup_row: dict, problems: list, mark_counts: dict, stats: dict):
    """BOTH 記錄（detect_best_pattern 兩邊都中時）的 marks 合成自測：
    把一條真實 VCP 記錄與人造杯柄記錄併成一條 pattern='BOTH' 的行，
    確認 rect(收縮)+path(杯身)+柄 rect+hline+vline 全部組出來、且自洽。
    （production 的 BOTH 行只帶獲勝形態自己的 pivot_date，不混用落敗形態的。）"""
    if not vcp_row or not cup_row:
        return
    merged = dict(vcp_row)
    for k, val in cup_row.items():
        if k.startswith(('left_rim', 'right_rim', 'cup_', 'handle_', 'fib618')):
            merged[k] = val
    merged['pattern'] = 'BOTH'
    merged['matched_patterns'] = ['VCP', '杯柄']
    hit = V._to_hit('BOTHTST', merged)
    if hit['pattern'] != 'BOTH' or hit['direction'] != '做多':
        problems.append("BOTHTST: BOTH 行 Hit 欄位異常")
    kinds = {}
    for m in hit['marks']:
        kinds[m['type']] = kinds.get(m['type'], 0) + 1
    if kinds.get('rect', 0) < 1 + 1:            # 收縮 rect + 柄 rect
        problems.append(f"BOTHTST: BOTH 行 marks 缺 rect（收縮/柄）: {kinds}")
    if kinds.get('path', 0) < 1:
        problems.append(f"BOTHTST: BOTH 行 marks 缺杯身 path: {kinds}")
    if kinds.get('hline', 0) < 2:
        problems.append(f"BOTHTST: BOTH 行 marks 缺 pivot/杯沿 hline: {kinds}")
    stats['both_marks'] = kinds


# ---------------------------------------------------------------- 主流程
def main():
    n_workers = int(sys.argv[1]) if len(sys.argv) > 1 else 6
    if not ART.is_dir():
        print(f"找不到 artifact：{ART}", file=sys.stderr)
        return 2

    problems: list[str] = []
    stats = {"workers": 0, "symbols": 0, "orig_hits": 0, "port_hits": 0,
             "vcp_hits": 0, "cup_hits": 0, "both_hits": 0,
             "with_contractions_dated": 0, "with_pivot_date": 0, "with_first_high": 0,
             "cup_rows": 0, "cup_rows_with_rim_dates": 0,
             "cup_hits_direct": 0, "cup_errors": 0, "bars_min": 10**9, "bars_max": 0,
             "parity_checked": 0, "parity_ok": 0, "cup_selftest": None,
             "cup_selftest_best": None, "cup_selftest_matched": [],
             "sample_vcp_row": None, "both_marks": None,
             # ---- 收縮段結構規則（本 port 新增）----
             "strict_hits": 0, "strict_rows": 0, "strict_dropped": [], "strict_added": [],
             "strict_seg_total": 0, "unit_group": None, "unit_pair_g3": None}
    mark_counts: dict[str, int] = {}
    legacy_mark_counts: dict[str, int] = {}
    stage_counts: dict[str, int] = {}

    for wi in range(1, n_workers + 1):
        wdir = ART / f"worker_{wi:02d}"
        pkl, fout = wdir / "shard_01_data.pkl", wdir / "final_output.json"
        if not pkl.is_file() or not fout.is_file():
            problems.append(f"{wdir.name}: 缺 shard_01_data.pkl 或 final_output.json")
            continue
        frames = load_frames(pkl)
        orig_rows = json.loads(fout.read_text(encoding='utf-8'))["results"]
        # 原 run 的 symbol → yahoo symbol（yahoo_symbol: '.' → '-'），pkl 的 key 是 yahoo 形
        by_yahoo = {r['symbol'].replace('.', '-'): r for r in orig_rows}
        stats['workers'] += 1
        stats['orig_hits'] += len(orig_rows)

        for sym, frame in sorted(frames.items()):
            stats['symbols'] += 1
            stats['bars_min'] = min(stats['bars_min'], len(frame))
            stats['bars_max'] = max(stats['bars_max'], len(frame))
            if 'Date' not in frame.columns:
                problems.append(f"{sym}: pkl frame 缺 'Date' 欄（port 預期帶 Date 欄）")
            # E. 杯柄 smoke（直接叫 detect_cup_handle，看能否跑完）
            try:
                if V.detect_cup_handle(sym, frame, None):
                    stats['cup_hits_direct'] += 1
            except Exception as exc:
                stats['cup_errors'] += 1
                problems.append(f"{sym}: detect_cup_handle 抛錯 {exc!r}")

            # A/B. 對原倉逐欄比對：用 legacy 規則（= 原倉的相鄰收縮段規則，新結構過濾前）
            leg_hits = V.scan_symbol(sym, frame, None, V.RULES_LEGACY)
            # F. production 路徑：預設 rules（disjoint + 帶幅度的深度遞減）
            hits = V.scan_symbol(sym, frame, None)
            stats['strict_hits'] += len(hits)
            if leg_hits and not hits:
                stats['strict_dropped'].append(sym)
            if hits and not leg_hits:
                stats['strict_added'].append(sym)
            # G. 同一份資料改成 CONTRACT §3 的 DatetimeIndex 形式，兩條路的結果都必須完全相同
            stats['parity_checked'] += 1
            try:
                leg_idx = V.scan_symbol(sym, as_index_frame(frame), None, V.RULES_LEGACY)
                hits_idx = V.scan_symbol(sym, as_index_frame(frame), None)
                ja = json.dumps([h['detail'] for h in leg_hits], sort_keys=True, default=str)
                jb = json.dumps([h['detail'] for h in leg_idx], sort_keys=True, default=str)
                jc = json.dumps([h['detail'] for h in hits], sort_keys=True, default=str)
                jd = json.dumps([h['detail'] for h in hits_idx], sort_keys=True, default=str)
                if ja == jb and jc == jd:
                    stats['parity_ok'] += 1
                else:
                    problems.append(f"{sym}: DatetimeIndex 輸入與 'Date' 欄輸入結果不一致 "
                                    f"(legacy={ja == jb} production={jc == jd})")
            except Exception as exc:
                problems.append(f"{sym}: DatetimeIndex 輸入抛錯 {exc!r}")

            # F. production 路徑（預設規則）：結構不變式 + marks 自洽（與原記錄有無命中無關）
            if hits:
                phit = hits[0]
                pdet = phit['detail']
                if not stats.get('sample_vcp_row') and pdet.get('contractions_dated'):
                    stats['sample_vcp_row'] = pdet
                stats['strict_seg_total'] += len(pdet.get('contractions_dated') or [])
                check_dates(pdet, frame, problems, sym)
                check_marks(phit, frame, problems, sym, mark_counts)
                check_structure(phit, frame, problems, sym, stats)

            orig = by_yahoo.get(sym)
            if orig is None and leg_hits:
                problems.append(f"{sym}: port(legacy) 命中 {len(leg_hits)} 條，但原記錄無此檔")
                continue
            if orig is not None and not leg_hits:
                problems.append(f"{sym}: 原記錄有（pattern={orig['pattern']} stage={orig['stage']}），port(legacy) 未命中")
                continue
            if not orig:
                continue
            stats['port_hits'] += len(leg_hits)
            hit = leg_hits[0]
            det = hit['detail']
            stage_counts[det.get('stage')] = stage_counts.get(det.get('stage'), 0) + 1
            pat = det.get('pattern')
            if pat == 'VCP':
                stats['vcp_hits'] += 1
            elif pat == '杯柄':
                stats['cup_hits'] += 1
            elif pat == 'BOTH':
                stats['both_hits'] += 1
            compare_row(orig, det, problems, sym)
            if det.get('contractions'):
                if det.get('contractions_dated'):
                    stats['with_contractions_dated'] += 1
                if det.get('pivot_date'):
                    stats['with_pivot_date'] += 1
                if det.get('first_high_date'):
                    stats['with_first_high'] += 1
            if det.get('pattern') in ('杯柄', 'BOTH') or det.get('left_rim_date'):
                stats['cup_rows'] += 1
                if det.get('left_rim_date') and det.get('right_rim_date'):
                    stats['cup_rows_with_rim_dates'] += 1
            # Hit 契約欄位
            for k in ('symbol', 'scanner', 'pattern', 'direction', 'score', 'trigger_date',
                      'pullback_date', 'price', 'levels', 'marks', 'detail'):
                if k not in hit:
                    problems.append(f"{sym}: Hit 缺欄位 {k}")
            if hit.get('direction') != '做多':
                problems.append(f"{sym}: direction={hit.get('direction')}")
            if hit.get('scanner') != 'vcp':
                problems.append(f"{sym}: scanner={hit.get('scanner')}")
            if hit['levels'].get('pivot') is None or hit['levels'].get('distance_to_pivot_pct') is None:
                problems.append(f"{sym}: levels 缺 pivot/distance_to_pivot_pct")
            if hit.get('band') not in ('50m_plus', '20m_to_50m'):
                problems.append(f"{sym}: band={hit.get('band')}")
            if orig.get('avg_20d_dollar_volume_m') is not None and hit.get('avg_20d_dollar_volume') is not None:
                if abs(hit['avg_20d_dollar_volume'] - float(orig['avg_20d_dollar_volume_m']) * 1e6) > 1.0:
                    problems.append(f"{sym}: avg_20d_dollar_volume={hit['avg_20d_dollar_volume']} "
                                    f"vs 原 {orig['avg_20d_dollar_volume_m']}M")
            bd = det.get('breakout_date') or ''
            expect_trig = bd or det.get('last_pullback_date')
            if hit.get('trigger_date') != expect_trig:
                problems.append(f"{sym}: trigger_date={hit.get('trigger_date')} != {expect_trig}")
            check_dates(det, frame, problems, sym)
            check_marks(hit, frame, problems, sym, legacy_mark_counts)

    # 杯柄自測（原 run 杯柄 0 條 → 用人造杯柄驗 date/marks 那條路）
    check_cup_selftest(problems, mark_counts, stats)
    # BOTH 行 marks 合成（真實 VCP 行 + 人造杯柄行）
    check_both_marks_composition(stats.get('sample_vcp_row'), stats.get('cup_selftest'),
                                 problems, mark_counts, stats)

    # G. 新規則的單元級斷言（重疊 / 假遞減 / 合法收窄 / legacy 對照）
    check_new_rule_units(problems, stats)

    # 報告
    print("=" * 74)
    print(f"artifact: {ART}")
    print(f"worker 數            : {stats['workers']}")
    print(f"掃描股票數           : {stats['symbols']}  (根數 {stats['bars_min']}–{stats['bars_max']})")
    print(f"原記錄命中           : {stats['orig_hits']}   port 命中: {stats['port_hits']}")
    print(f"pattern 分布         : VCP={stats['vcp_hits']} 杯柄={stats['cup_hits']} BOTH={stats['both_hits']}")
    print(f"stage 分布           : " + "  ".join(f"{k}={v}" for k, v in sorted(stage_counts.items())))
    vc = stats['vcp_hits'] + stats['both_hits']
    print(f"contractions_dated   : {stats['with_contractions_dated']}/{vc} "
          f"({(stats['with_contractions_dated'] / vc * 100 if vc else 0):.0f}%)")
    print(f"pivot_date           : {stats['with_pivot_date']}/{vc} "
          f"({(stats['with_pivot_date'] / vc * 100 if vc else 0):.0f}%)")
    print(f"first_high_date      : {stats['with_first_high']}/{vc} "
          f"({(stats['with_first_high'] / vc * 100 if vc else 0):.0f}%)")
    print(f"杯柄路徑（直接呼叫）  : detect_cup_handle 命中 {stats['cup_hits_direct']} 檔、抛錯 {stats['cup_errors']} 檔"
          f"；命中記錄帶杯沿日期 {stats['cup_rows_with_rim_dates']}/{stats['cup_rows']}")
    print(f"杯柄自測（人造形態）   : 命中={stats['cup_selftest'] is not None} "
          f"pattern={stats['cup_selftest_best']} matched={stats['cup_selftest_matched']} "
          f"stage={(stats['cup_selftest'] or {}).get('stage')} 柄 {(stats['cup_selftest'] or {}).get('handle_days')} 天")
    print(f"DatetimeIndex 輸入對齊: {stats['parity_ok']}/{stats['parity_checked']} 檔結果與 'Date' 欄輸入完全相同")
    print(f"收縮段結構規則(預設)   : disjoint={V.CONTRACTION_RULES['disjoint']} "
          f"decreasing={V.CONTRACTION_RULES['decreasing_margin']} "
          f"factor={V.CONTRACTION_DECREASE_FACTOR} min_pp={V.CONTRACTION_MIN_DECREASE_PP}")
    print(f"命中數 原倉規則→預設   : {stats['port_hits']} → {stats['strict_hits']} "
          f"(擋掉 {len(stats['strict_dropped'])} 檔、新增 {len(stats['strict_added'])} 檔；"
          f"預設路徑收縮段共 {stats['strict_seg_total']} 段)")
    if stats['strict_dropped']:
        print(f"  被新規則擋掉          : {', '.join(stats['strict_dropped'][:20])}"
              f"{' ...' if len(stats['strict_dropped']) > 20 else ''}")
    if stats['strict_added']:
        print(f"  新規則才命中          : {', '.join(stats['strict_added'])}")
    print(f"  規則單元斷言          : 分組={stats['unit_group']} 假遞減例={stats['unit_pair_g3']}")
    print(f"  legacy 路徑 marks     : {sum(legacy_mark_counts.values())} "
          + " ".join(f"{k}={legacy_mark_counts.get(k, 0)}" for k in ('rect', 'hline', 'vline', 'point', 'path')))
    print(f"BOTH 行 marks 合成    : {stats['both_marks']}")
    total_marks = sum(mark_counts.values())
    print(f"marks 總數           : {total_marks}")
    for k in ('rect', 'hline', 'vline', 'point', 'path'):
        print(f"  {k:<6}: {mark_counts.get(k, 0)}")
    print("=" * 74)
    if problems:
        print(f"[FAIL] {len(problems)} 項：")
        for p in problems[:60]:
            print("  -", p)
        return 1
    print("[PASS] port(legacy 規則) 記錄與原 run 逐欄一致（tol 1e-9，比對在新結構過濾前）；"
          "production 路徑收縮段不重疊、深度遞減到位、框數==contraction_count；日期擴充欄與 marks 自洽。")
    return 0


if __name__ == '__main__':
    sys.exit(main())
