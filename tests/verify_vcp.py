"""tests/verify_vcp.py — VCP/杯柄 port 的忠實度驗證（離線，不打網路）。

對照素材（CONTRACT §6）：
  extracted/us-vcp-cup-handle-scan-46072410834/worker_01..worker_06/
      shard_01_data.pkl   = 原 run 的 stage2 原始 frame（不復權、10mo、帶 'Date' 欄）
      final_output.json   = 同 worker 的原結果（results[]，19 欄記錄）

檢查項目：
  A. 命中集合一致：pkl 內每一檔，port 有無命中 == 原記錄有無命中。
  B. 記錄欄位一致（abs tol 1e-9）：pattern / stage / pivot / price / score / contractions /
     contraction_count / distance_to_pivot_pct / tight_range_pct_10d / feature_label /
     volume_feature / last_pullback_date / breakout_date / avg_20d_dollar_volume_m /
     matched_patterns / _sort_score / _sort_breakout_date / _sort_pullback_date。
  C. 日期擴充欄自洽：start<=end、low<=high、日期都在 frame 範圍內、
     depth_pct ≈ contractions 序列、first_high_date == 第一個收縮 start_date、
     pivot_date 那根的 High == pivot、trigger_date == breakout_date or last_pullback_date。
  D. marks 自洽：日期在 frame 範圍內、rect p1<=p2、價位落在 frame 高低區間內；打印類型計數。
  E. 杯柄路徑 smoke：直接呼叫 detect_cup_handle，確認可跑不抛錯（原 run 杯柄 0 條）。

跑法：python tests/verify_vcp.py [worker 數，預設 6]
"""
from __future__ import annotations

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
             "sample_vcp_row": None, "both_marks": None}
    mark_counts: dict[str, int] = {}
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

            hits = V.scan_symbol(sym, frame, None)
            # F. 同一份資料改成 CONTRACT §3 的 DatetimeIndex 形式，結果必須完全相同
            stats['parity_checked'] += 1
            try:
                hits_idx = V.scan_symbol(sym, as_index_frame(frame), None)
                a = json.dumps([h['detail'] for h in hits], sort_keys=True, default=str)
                b = json.dumps([h['detail'] for h in hits_idx], sort_keys=True, default=str)
                if a == b:
                    stats['parity_ok'] += 1
                else:
                    problems.append(f"{sym}: DatetimeIndex 輸入與 'Date' 欄輸入結果不一致")
            except Exception as exc:
                problems.append(f"{sym}: DatetimeIndex 輸入抛錯 {exc!r}")
            orig = by_yahoo.get(sym)
            if orig is None and hits:
                problems.append(f"{sym}: port 命中 {len(hits)} 條，但原記錄無此檔")
                continue
            if orig is not None and not hits:
                problems.append(f"{sym}: 原記錄有（pattern={orig['pattern']} stage={orig['stage']}），port 未命中")
                continue
            if not orig:
                continue
            stats['port_hits'] += len(hits)
            hit = hits[0]
            det = hit['detail']
            if not stats.get('sample_vcp_row') and det.get('contractions_dated'):
                stats['sample_vcp_row'] = det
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
            check_marks(hit, frame, problems, sym, mark_counts)

    # 杯柄自測（原 run 杯柄 0 條 → 用人造杯柄驗 date/marks 那條路）
    check_cup_selftest(problems, mark_counts, stats)
    # BOTH 行 marks 合成（真實 VCP 行 + 人造杯柄行）
    check_both_marks_composition(stats.get('sample_vcp_row'), stats.get('cup_selftest'),
                                 problems, mark_counts, stats)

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
    print("[PASS] port 記錄與原 run 逐欄一致（tol 1e-9）、日期擴充欄自洽、marks 自洽。")
    return 0


if __name__ == '__main__':
    sys.exit(main())
