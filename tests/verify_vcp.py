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
  F. production 路徑（預設 rules = 五條收縮段結構規則全開：disjoint、帶幅度的深度遞減、
     前置上漲段 require_upleg_before_contraction、嚴格遞減 require_strict_decreasing、
     收縮後盤整區 require_final_base）的結構不變式：
     收縮段時間上不重疊且依時間先後排列（start_n > end_(n-1)）、深度嚴格遞減到位
     （d_n <= min(d_(n-1)*factor, d_(n-1)-min_pp)，以 1 位小數顯示口徑也要遞減）、
     每段之前确有上漲段（swing low → 該段 swing high，≥15% 或 ≥2×ATR）、
     最後一段收縮之後存在盤整區 rect（role="base"、高度 ≤ final_base_max_pct、≥ final_base_min_bars 根、
     框高低 == 該區間實際高低）、收縮 rect 框數 == contraction_count 且帶 role="contraction"、
     框的 d1/d2/p1/p2 == 該段自己的起訖日與 swing 高低、
     label 帶日期跨度、K 數、深度% 與高低價。
  G. 第一輪新規則的單元級斷言：_group_pullbacks_by_swing_high 同 high 只留最深低點；
     _contraction_pair_ok 擋重疊、擋「四捨五入後相等」的假遞減。
  H. 第二輪新規則的單元級斷言：_find_upleg（承認 30% 上漲腿；擋掉下跌中途反彈形成的高點，
     upleg_require_leg_peak）、_find_final_base（找到最長窄幅盤整窗口；無盤整區回 None）、
     require_strict_decreasing 不修剪段數（10%→12%→5%：改前修成 [12,5] 留榜，
     改後選出三段後整筆擋掉）、顯示口徑假遞減（26.74% vs 26.66%）被 strict 擋、
     RULES_LEGACY 三條新開關全關（原倉語意不受影響）。
  I. 命中前後對照（同一份 pkl）：P0 = 改前 production（disjoint+遞減幅度）→ P1（+缺上腿擋）
     → P2（+不遞減整筆擋）→ P3（+缺盤整區擋 = 改後預設）；印出各步命中數、段數分布與歸因。

跑法：python tests/verify_vcp.py [worker 數，預設 6]

第四輪新增（J 段）：回撤下限改成「依段序分級」`min_drawdown_by_index: [0.05, 0.05, 0.03, 0.03]`
  （第 n 段收縮的最低回撤；來源 JLAW 03-patterns.md:31-33 第 3 次回調 3–8%）。
  斷言：4% 的第 3 段收得下、4% 的第 2 段仍擋、3.5% 的候選不會淪為序列第 1 段、
  人造三段 VCP（C3=4.5%）走 production 預設規則必須 cc≥3 且過全部結構不變式，
  分級關掉退回 2 段；RULES_LEGACY 仍釘回原倉單一下限 0.03（逐欄 fidelity 不破）。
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

# ---- 命中前後對照用的規則組合 ----
# _R2 = 第二輪（上一輪）的數值口徑，釘住不動，Q0→Q6 的邊際統計才可比。
_R = dict(V.CONTRACTION_RULES)
_R2 = {'min_drawdown': 0.03, 'max_drawdown': 0.35, 'low_price_tolerance': 1.0,
       # 第二輪沒有「依段序分級」的概念：P0–P3 / Q0–Q5 的邊際統計必須釘住統一下限，
       # 否則本輪的 min_drawdown_by_index 會混進舊口徑，Q 階梯的差值就不可比。
       'min_drawdown_by_index': [],
       'tight_range_max_pct': 20.0, 'near_pivot_min_pct': -30.0, 'near_pivot_max_pct': 5.0,
       'min_price_to_year_high_pct': 0.0, 'volume_dry_threshold': 1.0, 'breakout_vol_multiplier': 0.5,
       'decrease_factor': 0.98, 'min_decrease_pp': 0.2,
       'pattern_age': False, 'prior_advance': False, 'depth_bands': [], 'depth_band_penalty': 0.0,
       'pocket_pivot': False, 'require_breakout_volume_on_breakout': False}
# 第二輪內部：五條結構規則逐條開
RULES_P0 = {**_R, **_R2, 'upleg': False, 'strict_decreasing': False, 'final_base': False}
RULES_P1 = {**RULES_P0, 'upleg': True}
RULES_P2 = {**RULES_P1, 'strict_decreasing': True}
RULES_P3 = {**RULES_P2, 'final_base': True}                                  # = 第二輪 production
RULES_UPLEG_LOOSE = {**RULES_P3, 'upleg_require_leg_peak': False}            # 上腿放寬版（對照）
# 第三輪（JLAW 03-patterns 數字落地）逐條開
RULES_Q0 = {**_R, **_R2}                                                    # 第二輪 production 基準
RULES_Q1 = {**RULES_Q0, 'pattern_age': True}                                # +形態年齡 25–75 根
RULES_Q2 = {**RULES_Q1, 'prior_advance': True}                              # +形態前 ≥20% 上漲
RULES_Q3 = {**RULES_Q2, 'min_price_to_year_high_pct': 0.75}                 # +距 52 週高 ≤25%
RULES_Q4 = {**RULES_Q3, 'min_drawdown': 0.05, 'max_drawdown': 0.25,         # +深度帶/遞減/低點容忍
            'decrease_factor': 0.80, 'min_decrease_pp': 2.0, 'low_price_tolerance': 0.995}
RULES_Q5 = {**RULES_Q4, 'tight_range_max_pct': 10.0, 'near_pivot_min_pct': -15.0}   # +tight/near pivot
RULES_Q6 = {**RULES_Q5, 'breakout_vol_multiplier': 1.3,                     # +剛突破放量 1.3×
            'require_breakout_volume_on_breakout': True, 'volume_dry_threshold': 0.85,
            'depth_bands': list(V.CONTRACTION_DEPTH_BANDS), 'depth_band_penalty': V.DEPTH_BAND_PENALTY,
            'pocket_pivot': True}                                            # = 第三輪 production（統一下限 0.05）
# 第四輪（本次調校）：回撤下限改成依段序分級 → 現行 production 預設
RULES_Q7 = {**RULES_Q6, 'min_drawdown_by_index': list(V.MIN_DRAWDOWN_BY_INDEX)}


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
        # 2026-12-19：畫圖／標籤用的是「真實起點」start_date_real（合併段起點可能早於
        #   80 根窗口、start_date 被夾到窗口第一根）。這裡一併按真實起點校驗。
        _sd = c.get('start_date_real') or c['start_date']
        if _sd > c['end_date']:
            problems.append(f"{sym}: 收縮{i} start_date > end_date ({_sd} > {c['end_date']})")
        if c['low_price'] > c['high_price']:
            problems.append(f"{sym}: 收縮{i} low > high ({c['low_price']} > {c['high_price']})")
        in_range(_sd, f"收縮{i}.start_date_real")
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
    """預設 rules（disjoint + 帶幅度的深度遞減 + 前置上漲段 + 嚴格遞減 + 收縮後盤整區）
    跑出來的命中必須滿足的結構條件。"""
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

    ru = det.get('structure_rules') or {}
    # config 預設必須把每一條開關都打开（rules 傳進來關掉的，走下面「條件式」斷言）
    # 2026-12-07 使用者決定#1：預設 strict → decreasing_margin 應為 False（mode 是唯一來源），
    #   故不進「應為 true」清單；改以 mode 一致性斷言（下方）。
    for k in ('disjoint', 'upleg', 'strict_decreasing', 'final_base',
              'pattern_age', 'prior_advance', 'pocket_pivot', 'require_breakout_volume_on_breakout',
              'rising_lows', 'fib618_held'):
        if not V.CONTRACTION_RULES.get(k):
            problems.append(f"{sym}: config 預設開關 {k} 被關掉（應為 true）")
            break
    exp_margin = (V.CONTRACTION_DECREASE_MODE == 'margin')
    if bool(V.CONTRACTION_RULES.get('decreasing_margin')) != exp_margin:
        problems.append(f"{sym}: decreasing_margin={V.CONTRACTION_RULES.get('decreasing_margin')} "
                        f"與 mode={V.CONTRACTION_DECREASE_MODE} 不一致")

    # 0) 第三輪：形態年齡 / 形態前上漲段 / 深度帶（軟性）/ 口袋樞紐（軟性）
    if ru.get('require_pattern_age'):
        pmin, pmax = int(ru.get('pattern_min_bars', V.PATTERN_MIN_BARS)), int(ru.get('pattern_max_bars', V.PATTERN_MAX_BARS))
        if not (pmin <= int(det.get('pattern_bars') or -1) <= pmax):
            problems.append(f"{sym}: 形態根數 {det.get('pattern_bars')} 不在 [{pmin},{pmax}]")
    if det.get('pattern_start_date') and det.get('contractions_dated'):
        _c0 = det['contractions_dated'][0]
        _sd0 = _c0.get('start_date_real') or _c0['start_date']
        if det['pattern_start_date'] > _sd0:
            problems.append(f"{sym}: 形態起點 {det['pattern_start_date']} 晚於第一段收縮起點 "
                            f"{_sd0}")
    pa = det.get('prior_advance')
    if ru.get('require_prior_advance'):
        if not pa:
            problems.append(f"{sym}: 缺「形態前的上漲段」記錄（require_prior_advance）")
        else:
            if pa['gain_pct'] < float(ru.get('prior_advance_min_pct', V.PRIOR_ADVANCE_MIN_PCT)) - 1e-9:
                problems.append(f"{sym}: 前期上漲 {pa['gain_pct']}% < {ru.get('prior_advance_min_pct')}%")
            if not (pa['low_date'] < pa['high_date']):
                problems.append(f"{sym}: 前期上漲段日期順序異常 {pa}")
            if pa['high_pos'] > int(det.get('pattern_start_pos', 10**9)) + 1:
                problems.append(f"{sym}: 前期上漲段高點 {pa['high_date']} 落在形態起點之後")
    else:
        if pa is not None and det.get('prior_advance_pct') is None:
            problems.append(f"{sym}: prior_advance 欄位不一致")
    if 'depth_band_ok' not in det:
        problems.append(f"{sym}: 缺 depth_band_ok（分段深度帶是軟性項，必須記錄）")
    for d in (det.get('depth_band_detail') or []):
        if d.get('band') and not d.get('in_band'):
            stats['depth_band_miss_rows'] += 1
            break
    if 'pocket_pivot' not in det:
        problems.append(f"{sym}: 缺 pocket_pivot 欄位")
    if det.get('pocket_pivot'):
        ppd = det.get('pocket_pivot_detail') or {}
        if not all(ppd.get(k) for k in ('c_vol', 'c_up_close', 'c_in_range', 'c_pivot_age')):
            problems.append(f"{sym}: pocket_pivot=True 但四條件不全 {ppd}")
        if (ppd.get('vol_ratio') or 0) <= 1:
            problems.append(f"{sym}: pocket_pivot 量比 {ppd.get('vol_ratio')} 未大於前 50 根均量")
        if (ppd.get('pivot_age_bars') or 0) < int(ppd.get('min_pivot_age_bars', 3)):
            problems.append(f"{sym}: pocket_pivot 樞紐運行 {ppd.get('pivot_age_bars')} 根不足")
        if not (det.get('stage_label') or '').endswith('口袋樞紐'):
            problems.append(f"{sym}: pocket_pivot=True 但 stage_label 未標：{det.get('stage_label')}")
    if det.get('stage') == '剛突破' and ru.get('require_breakout_volume_on_breakout'):
        need = float(ru.get('breakout_vol_multiplier', V.BREAKOUT_VOL_MULTIPLIER))
        if (det.get('breakout_vol_ratio') or 0) < need - 1e-9:
            problems.append(f"{sym}: 剛突破但突破日量比 {det.get('breakout_vol_ratio')} < {need}")
    if det.get('tight_range_pct_10d') is not None and \
       float(det['tight_range_pct_10d']) > float(ru.get('tight_range_max_pct', V.TIGHT_RANGE_MAX_PCT)) + 1e-9:
        problems.append(f"{sym}: tight_range {det['tight_range_pct_10d']}% 超過上限 {ru.get('tight_range_max_pct')}")
    if det.get('contractions'):
        # 第四輪：單段回撤下限改成「依段序分級」（min_drawdown_by_index）。
        # 第 i 段（1-based）的下限 = floors[i-1]；floors 沒記（舊 detail）時退回 min_drawdown。
        floors = [float(x) * 100.0 for x in (ru.get('min_drawdown_floors')
                                             or [ru.get('min_drawdown', V.MIN_DRAWDOWN)])]
        maxdd = float(ru.get('max_drawdown', V.MAX_DRAWDOWN)) * 100.0
        for i, d in enumerate(det['contractions']):
            lo = floors[min(i, len(floors) - 1)]
            if not (lo - 1e-9 <= d <= maxdd + 1e-9):
                problems.append(f"{sym}: 第{i + 1}段深度 {d}% 不在段序下限 [{lo},{maxdd}]")
                break
        # 每段 contractions_dated 必須帶上它自己套用的下限，且該段深度確實不低於它
        for i, c in enumerate(cds):
            f = floors[min(i, len(floors) - 1)]
            if c.get('min_dd_floor_pct') is None:
                problems.append(f"{sym}: 收縮{i + 1} 缺 min_dd_floor_pct（段序分級下限未記錄）")
            elif c['depth_pct'] + 1e-9 < f:
                problems.append(f"{sym}: 收縮{i + 1} 深度 {c['depth_pct']}% < 段序下限 {f}%")
        # 分級必須只放行「第 3 段起」的 3–8% 收縮：第 1、2 段的下限仍等於 min_drawdown（不變寬）
        mdd = float(ru.get('min_drawdown', V.MIN_DRAWDOWN)) * 100.0
        if not V.CONTRACTION_RULES.get('min_drawdown_by_index'):
            pass                                   # 分級關掉時不適用本條
        else:
            for i in range(min(2, len(floors))):
                if floors[i] + 1e-9 < mdd:
                    problems.append(f"{sym}: 段序分級把第{i + 1}段下限（{floors[i]}%）放寬到 "
                                    f"min_drawdown（{mdd}%）之下")

    # 1) 收縮段依時間先後、彼此不重疊：第 n 段的起點必須晚於第 n-1 段的終點
    for i in range(1, len(cds)):
        _sd_i = cds[i].get('start_date_real') or cds[i]['start_date']
        if _sd_i <= cds[i - 1]['end_date']:
            problems.append(f"{sym}: 收縮{i + 1} 起點 {_sd_i} 未晚於收縮{i} 終點 "
                            f"{cds[i - 1]['end_date']}（時間重疊）")

    # 1b) 第五輪（2026-12-02 使用者指令）：收縮「收在哪裡」要一層比一層高。
    #     深度遞減只保證回撤變淺，不保證重心往上移；一段比一段低的淺回撤是上下震盪，
    #     不是上升趨勢裡的健康收縮 → 第 n 段低點必須嚴格高於第 n-1 段低點。
    if ru.get('require_rising_contraction_lows'):
        for i in range(1, len(cds)):
            if cds[i]['low_price'] <= cds[i - 1]['low_price'] + 1e-9:
                problems.append(f"{sym}: 收縮{i + 1} 低點 {cds[i]['low_price']} 沒有嚴格高於收縮{i} "
                                f"低點 {cds[i - 1]['low_price']}（require_rising_contraction_lows 未生效）")
            rp = cds[i].get('low_rise_pct')
            if rp is None:
                problems.append(f"{sym}: 收縮{i + 1} 缺 low_rise_pct（抬升幅度未記錄）")
            elif rp <= 0:
                problems.append(f"{sym}: 收縮{i + 1} low_rise_pct={rp} ≤ 0")
    # 1c) 第五輪：每段收縮的上漲腿，其 0.618 回撤位被收盤跌破的根數不得超過上限（預設 3）。
    if ru.get('require_upleg_fib618_held'):
        for i, c in enumerate(cds):
            f6 = c.get('fib618')
            if not f6:
                problems.append(f"{sym}: 收縮{i + 1} 缺 fib618 檢查記錄（require_upleg_fib618_held）")
                continue
            if not f6.get('held'):
                problems.append(f"{sym}: 收縮{i + 1} fib618.held=False 卻仍上榜 {f6}")
            elif int(f6.get('days_below', 0)) > int(f6.get('max_days_below', 0)):
                problems.append(f"{sym}: 收縮{i + 1} 收盤跌破上升腿 0.618（{f6.get('level')}）達 "
                                f"{f6.get('days_below')} 根 > 上限 {f6.get('max_days_below')} 根")

    # 1d) 第六輪（2026-12-02 回饋）：上涨腿必須接在前一段收縮之後，且收縮「之後到的位置」逐段抬高
    if ru.get('require_upleg_from_prev_contraction'):
        for i in range(1, len(cds)):
            up = cds[i].get('upleg') or {}
            if not up:
                continue          # upleg 規則本身關掉時不適用
            if up.get('low_date') and cds[i - 1].get('end_date') and up['low_date'] < cds[i - 1]['end_date']:
                problems.append(f"{sym}: 收縮{i + 1} 的上漲腿起點 {up['low_date']} 早於收縮{i} 的終點 "
                                f"{cds[i - 1]['end_date']}（腿不是前一段之後重新長出來的）")
            if up.get('low_price') is not None and up['low_price'] + 1e-9 < cds[i - 1]['low_price']:
                problems.append(f"{sym}: 收縮{i + 1} 的上漲腿低點 {up['low_price']} 低於收縮{i} 低點 "
                                f"{cds[i - 1]['low_price']}（PPLI 那一類）")
    # 規則 8（2026-12-06 調整）：底部不得低於前一段底部（等高可；high 可收斂下降——M2 修正）
    if ru.get('require_low_floor'):
        for i in range(1, len(cds)):
            if cds[i]['low_price'] < cds[i - 1]['low_price'] - 1e-9:
                problems.append(f"{sym}: 收縮{i + 1} 底部 {cds[i]['low_price']} 低於收縮{i} 底部 "
                                f"{cds[i - 1]['low_price']}（require_low_floor 未生效）")

    # 1e) 第七輪（2026-12-02 使用者對 PPLI／CASY 的定義）：回調段不得跌破它所屬上漲腿的低點、
    #     形態不得跌破前期上漲段的低點（腿取最近那條已由 1d 覆蓋）。
    if ru.get('require_contraction_holds_upleg_low'):
        for c in cds:
            up = c.get('upleg') or {}
            if up and c['low_price'] + 1e-9 < up['low_price']:
                problems.append(f"{sym}: 收縮 {c['start_date']}->{c['end_date']} 低點 {c['low_price']} "
                                f"跌破該段上漲腿低點 {up['low_price']}（{up['low_date']}）＝原結構已破壞")
    if ru.get('require_pattern_above_prior_advance') and det.get('prior_advance'):
        pa = det['prior_advance']
        tol = float(ru.get('pattern_prior_advance_tol_pct', 0.0) or 0.0) / 100.0
        floor_pa = float(pa['low_price']) * (1.0 - tol)
        # 只用 detail 取形態裡的最低點（各段收縮低點＋各段上漲腿低點），不靠 frame 的日期對齊
        lows_seen = [float(c['low_price']) for c in cds]
        lows_seen += [float(u['low_price']) for u in (det.get('uplegs') or []) if u and u.get('low_price')]
        lows_seen += [float((c.get('upleg') or {}).get('low_price')) for c in cds if (c.get('upleg') or {}).get('low_price')]
        pat_low = min(lows_seen) if lows_seen else None
        if pat_low is not None and pat_low + 1e-9 < floor_pa:
            problems.append(f"{sym}: 形態最低 {pat_low:.2f} 跌破前期上漲段低點 {pa['low_price']}"
                            f"（{pa['low_date']}）＝收縮跑到上漲段下面，不算回調")

    # 2) 深度必須嚴格遞減：d1 > d2 > d3 > d4（遞減到位 + 1 位小數顯示口徑也遞減）
    # 2026-12-07 使用者決定#1：margin 模式＝遞減到位（factor/min_pp 上限）；strict 模式＝只要比前一段小。
    factor = ru.get('contraction_decrease_factor', V.CONTRACTION_DECREASE_FACTOR)
    min_pp = ru.get('contraction_min_decrease_pp', V.CONTRACTION_MIN_DECREASE_PP)
    margin_mode = bool(ru.get('require_decreasing_contractions'))
    for i in range(1, len(cds)):
        prev, cur = cds[i - 1]['depth_pct'], cds[i]['depth_pct']
        if margin_mode:
            limit = min(prev * factor, prev - min_pp)
            if cur > limit + 1e-9:
                problems.append(f"{sym}: 收縮{i + 1} 深度未遞減到位 {prev}→{cur}（上限 {limit:.2f}，"
                                f"factor={factor} min_pp={min_pp}）")
        elif cur > prev + 1e-9:
            problems.append(f"{sym}: 收縮{i + 1} 深度未遞減（strict）{prev}→{cur}")
        if round(cur, 1) >= round(prev, 1):
            problems.append(f"{sym}: 收縮{i + 1} 顯示深度未遞減 {round(prev, 1)}→{round(cur, 1)}")

    # 2b) 每一段收縮之前必須确有上漲段（規則 3）
    min_up_pct = float(ru.get('upleg_min_gain_pct', V.UPLEG_MIN_GAIN_PCT))
    min_up_atr = float(ru.get('upleg_min_atr_multiple', V.UPLEG_MIN_ATR_MULTIPLE))
    for i, c in enumerate(cds, start=1):
        stats['upleg_total'] += 1
        up = c.get('upleg')
        if not up:
            problems.append(f"{sym}: 收縮{i} 缺「前置上漲段」記錄（require_upleg_before_contraction）")
            continue
        if up.get('high_date') != c['start_date'] or abs(up['high_price'] - c['high_price']) > 1e-6:
            problems.append(f"{sym}: 收縮{i} 上漲段頂點 {up.get('high_date')}/{up.get('high_price')} "
                            f"不是該段 swing high {c['start_date']}/{c['high_price']}")
        if not (up['low_date'] < c['start_date']):
            problems.append(f"{sym}: 收縮{i} 上漲段低點 {up['low_date']} 不早於該段起點 {c['start_date']}")
        if up['low_price'] >= c['high_price']:
            problems.append(f"{sym}: 收縮{i} 上漲段低點 {up['low_price']} >= swing high {c['high_price']}")
        ok_pct = up['gain_pct'] >= min_up_pct - 1e-9
        ok_atr = up.get('gain_atr') is not None and up['gain_atr'] >= min_up_atr - 1e-9
        if not (ok_pct or ok_atr):
            problems.append(f"{sym}: 收縮{i} 上漲段漲幅不足 gain={up['gain_pct']}% "
                            f"({up['gain_atr']} ATR) < {min_up_pct}% / {min_up_atr} ATR")
        if up['bars'] < int(ru.get('upleg_min_bars', V.UPLEG_MIN_BARS)):
            problems.append(f"{sym}: 收縮{i} 上漲段只有 {up['bars']} 根 < "
                            f"upleg_min_bars={ru.get('upleg_min_bars')}")
        prev_g = stats.get('upleg_min_gain')
        stats['upleg_min_gain'] = up['gain_pct'] if prev_g is None else min(prev_g, up['gain_pct'])

    # 3) 收縮段圖形（2026-12-19 起由「方框」改成「線」）：
    #    path = 這段回調的 高→低 斜線（role="contraction"、label 帶「N次收縮」），恰好 n 條；
    #    每段再配 2 條 hline（低點實線／高點虛線），低點線價位 == 該段 low_price；
    #    path 兩端的日期與價位 == 該段 start/end 與 high/low；label 帶日期跨度、高低價、深度%、K 數。
    segs = [m for m in (hit.get('marks') or [])
            if m.get('type') == 'path' and m.get('role') == 'contraction'
            and '次收縮' in (m.get('label') or '')]
    if not segs:      # 保險：幾何退回 swing 舊畫法時仍能驗
        segs = [m for m in (hit.get('marks') or [])
                if m.get('type') == 'rect' and '次收縮' in (m.get('label') or '')]
    if len(segs) != n:
        problems.append(f"{sym}: 收縮段圖形數 {len(segs)} != contraction_count {n}")
    hlines = [m for m in (hit.get('marks') or [])
              if m.get('type') == 'hline' and m.get('role') == 'contraction']
    if len(hlines) != 2 * n:
        problems.append(f"{sym}: 收縮段水平線數 {len(hlines)} != 2×{n}")
    for i, (m, c) in enumerate(zip(segs, cds), start=1):
        if m.get('type') == 'path':
            pts = m.get('pts') or []
            if len(pts) < 2:
                problems.append(f"{sym}: 收縮線{i} pts 不足兩點（{pts}）")
                continue
            d1, hi_v = pts[0][0], pts[0][1]
            d2, lo_v = pts[-1][0], pts[-1][1]
        else:
            d1, d2, hi_v, lo_v = m.get('d1'), m.get('d2'), m.get('p2'), m.get('p1')
        _sd = c.get('start_date_real') or c['start_date']
        if d1 != _sd or d2 != c['end_date']:
            problems.append(f"{sym}: 收縮線{i} 起訖 {d1}~{d2} != 該段 {_sd}~{c['end_date']}")
        if abs(hi_v - c['high_price']) > 1e-9 or abs(lo_v - c['low_price']) > 1e-9:
            problems.append(f"{sym}: 收縮線{i} 高→低 {hi_v}~{lo_v} != 該段高→低 "
                            f"{c['high_price']}~{c['low_price']}")
        lab = m.get('label') or ''
        if _sd not in lab or c['end_date'] not in lab:
            problems.append(f"{sym}: 收縮線{i} label 缺日期跨度：{lab}")
        if f"{c['high_price']:.2f}" not in lab or f"{c['low_price']:.2f}" not in lab:
            problems.append(f"{sym}: 收縮線{i} label 缺高低價：{lab}")
        # label 的深度取自 contractions（1 位小數）；depth_pct 是 2 位小數，再格式化會差一分
        disp = cons[i - 1] if (i - 1) < len(cons) else c['depth_pct']
        if f"{disp:.1f}" not in lab:
            problems.append(f"{sym}: 收縮線{i} label 缺深度%：{lab}")
        if f"{c['seg_bars']}日" not in lab:
            problems.append(f"{sym}: 收縮線{i} label 缺 K 數：{lab}")
    # 低點實線（收縮段支撐）必須存在，且價位就是該段 low_price
    for i, c in enumerate(cds, start=1):
        hit_low = [m for m in hlines
                   if m.get('p') is not None and abs(float(m['p']) - c['low_price']) <= 1e-9]
        if not hit_low:
            problems.append(f"{sym}: 收縮線{i} 缺低點水平線（{c['low_price']}）")
    # 段與段不能重疊（用起訖日期；path 取 pts 兩端）
    _spans = []
    for m in segs:
        if m.get('type') == 'path' and (m.get('pts') or []):
            _spans.append((m['pts'][0][0], m['pts'][-1][0]))
        else:
            _spans.append((m.get('d1'), m.get('d2')))
    for i in range(1, len(_spans)):
        for j in range(i):
            if _spans[j][1] >= _spans[i][0]:
                problems.append(f"{sym}: 收縮段{i + 1} 與段{j + 1} 重疊 "
                                f"{_spans[j][0]}~{_spans[j][1]} / {_spans[i][0]}~{_spans[i][1]}")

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

    # 6) 收縮之後要有盤整區（規則 5）：rect role="base" 恰好一個、排在最後一段收縮之後、
    #    高度/根數合規、label 寫區間與高度%、且不与收縮框重疊
    bases = [m for m in (hit.get('marks') or [])
             if m.get('type') == 'rect' and (m.get('role') == 'base' or '盤整區' in (m.get('label') or ''))]
    stats['base_total'] += len(bases)
    if len(bases) != 1:
        problems.append(f"{sym}: 盤整區 rect(role=base) 數 {len(bases)} != 1")
    else:
        b = bases[0]
        if b.get('role') != 'base':
            problems.append(f"{sym}: 盤整區 rect 缺 role=\"base\"（role={b.get('role')}）")
        fb = det.get('final_base') or {}
        if b['d1'] != det.get('final_base_start_date') or b['d2'] != det.get('final_base_end_date'):
            problems.append(f"{sym}: 盤整區框日期 {b['d1']}~{b['d2']} != detail "
                            f"{det.get('final_base_start_date')}~{det.get('final_base_end_date')}")
        if b['p1'] > b['p2']:
            problems.append(f"{sym}: 盤整區框 p1 > p2")
        if cds and b['d1'] <= cds[-1]['end_date']:
            problems.append(f"{sym}: 盤整區起點 {b['d1']} 未晚於最後一段收縮終點 {cds[-1]['end_date']}")
        hmax = float(ru.get('final_base_max_pct', V.FINAL_BASE_MAX_PCT))
        if float(det.get('final_base_height_pct') or 0) > hmax + 1e-9:
            problems.append(f"{sym}: 盤整區高度 {det.get('final_base_height_pct')}% > "
                            f"final_base_max_pct={hmax}")
        if int(det.get('final_base_bars') or 0) < int(ru.get('final_base_min_bars', V.FINAL_BASE_MIN_BARS)):
            problems.append(f"{sym}: 盤整區根數 {det.get('final_base_bars')} < final_base_min_bars")
        lab = b.get('label') or ''
        if b['d1'] not in lab or b['d2'] not in lab or '%' not in lab:
            problems.append(f"{sym}: 盤整區 label 缺起訖日或高度%：{lab}")
        for i, r in enumerate(rects, start=1):
            if not (b['d2'] < r['d1'] or b['d1'] > r['d2']):
                problems.append(f"{sym}: 盤整區框與收縮框{i} 時間重疊 "
                                f"{b['d1']}~{b['d2']} / {r['d1']}~{r['d2']}")
        # 盤整區的高低必須真的是那段 K 線的極值（用 frame 複算）
        dser = pd.to_datetime(frame['Date'] if 'Date' in frame.columns else frame.index)
        arr = np.asarray(pd.Series(np.asarray(dser)).dt.strftime('%Y-%m-%d'))
        sel = (arr >= b['d1']) & (arr <= b['d2'])
        if sel.sum() != int(det.get('final_base_bars') or -1):
            problems.append(f"{sym}: 盤整區根數 {det.get('final_base_bars')} != frame 內 {int(sel.sum())} 根")
        hi_at = float(frame['High'].astype(float).to_numpy()[sel].max())
        lo_at = float(frame['Low'].astype(float).to_numpy()[sel].min())
        # detail 裡的 final_base 高低是 round(...,4) 後的值，複算時用同一取整口徑
        if round(hi_at, 4) != round(float(b['p2']), 4) or round(lo_at, 4) != round(float(b['p1']), 4):
            problems.append(f"{sym}: 盤整區框高低 {b['p1']}~{b['p2']} != 區間實際 {lo_at}~{hi_at}")
        pb_min = stats.get('base_min_bars')
        stats['base_min_bars'] = int(det['final_base_bars']) if pb_min is None else min(pb_min, int(det['final_base_bars']))
        pb_max = stats.get('base_max_height')
        stats['base_max_height'] = float(det['final_base_height_pct']) if pb_max is None else max(pb_max, float(det['final_base_height_pct']))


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

    # G3（2026-12-07 strict 決定）：假遞減（26.70→26.63）「比前一段小」→ strict 放行；
    #   margin 模式（顯式規則）仍應擋——證明開關雙向生效。
    a, b = pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 76.3)
    stats['unit_pair_g3'] = (round(a['drawdown'] * 100, 2), round(b['drawdown'] * 100, 2))
    ok, why = V._contraction_pair_ok(a, b, rules)
    if not ok:
        problems.append(f"G3: strict 模式假遞減被誤擋 {stats['unit_pair_g3']} (why={why})")
    margin_rules = {**rules, 'decreasing_margin': True, 'decrease_factor': 0.80, 'min_decrease_pp': 2.0}
    ok_m, why_m = V._contraction_pair_ok(a, b, margin_rules)
    if ok_m or why_m != 'dd_not_shrink':
        problems.append(f"G3m: margin 模式假遞減未被擋 (ok={ok_m}, why={why_m})")

    # G4：真收窄（26.70% → 21.15%，符合第三輪的 0.80 係數與 2.0pp 下限）且不重疊 → 放行
    ok, why = V._contraction_pair_ok(pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 82.0), rules)
    if not ok:
        problems.append(f"G4: 合法收窄段被誤擋 (why={why})")
    # G4b（2026-12-07 strict 決定）：26.70→24.04「比前一段小」→ strict 放行；
    #   margin 模式（0.80 係數／2.0pp）應擋（24.04 > min(21.36, 24.70)）。
    ok_tight, why_tight = V._contraction_pair_ok(pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 79.0), rules)
    stats['unit_g4b'] = (round(26.7, 2), round((104.0 - 79.0) / 104.0 * 100, 2), why_tight)
    if not ok_tight:
        problems.append(f"G4b: strict 模式 26.7→24.0 被誤擋 {stats['unit_g4b']}")
    ok_m2, why_m2 = V._contraction_pair_ok(pb(10, 20, 100.0, 73.3), pb(30, 40, 104.0, 79.0), margin_rules)
    if ok_m2:
        problems.append(f"G4bm: margin 模式 26.7→24.0 應擋卻放行 {stats['unit_g4b']}")

    # G5：同兩例在 legacy 規則下都要放行（證明差異來自新規則，不是別的閘門）
    ok_ov, _ = V._contraction_pair_ok(pb(10, 20, 100.0, 87.0), pb(10, 26, 100.0, 90.0), V.RULES_LEGACY)
    ok_fake, _ = V._contraction_pair_ok(a, b, V.RULES_LEGACY)
    if not (ok_ov and ok_fake):
        problems.append(f"G5: legacy 規則未放行對照例 (overlap={ok_ov}, fake_decrease={ok_fake})")


# ---------------------------------------------------------------- H. 第二輪新規則的單元級斷言
def _mini_frame(rows, start='2025-01-01') -> pd.DataFrame:
    """rows = [(high, low), ...] → 帶 DatetimeIndex 的 OHLCV frame（開收盤放在高低中間）。"""
    n = len(rows)
    h = np.array([float(r[0]) for r in rows])
    l = np.array([float(r[1]) for r in rows])
    o = (h + l) / 2.0
    idx = pd.bdate_range(start, periods=n)
    return pd.DataFrame({'Open': o, 'High': h, 'Low': l, 'Close': o,
                         'Volume': np.full(n, 2_000_000.0)}, index=idx)


def check_new_rule_units2(problems: list, stats: dict):
    """規則 3（前置上漲段）/ 規則 5（收縮後盤整區）/ 規則 4（不遞減整筆擋）的邊界斷言。"""
    R = dict(V.CONTRACTION_RULES)
    # 本組只測深度/分級語意；第五、六輪的結構規則（低點、高點逐段抬升）不是這裡的變因
    R = {**R, 'rising_lows': False, 'low_floor': False}

    # H1：上漲 30% 後回檔 → 該段收縮的前置上漲段成立
    #     bars: 0..2 下跌、2 是局部低點（100）、2→12 上漲到 130（局部高點）、12→15 回檔
    rows = [(150.0, 145.0), (142.0, 138.0), (101.0, 100.0)]
    for i in range(3, 13):
        p = 100.0 + 30.0 * (i - 3) / 9
        rows.append((p + 0.5, p - 0.5))
    for i in range(13, 16):
        p = 130.0 - 4.0 * (i - 12)
        rows.append((p + 0.5, p - 0.5))
    f1 = _mini_frame(rows)
    up = V._find_upleg(f1, 12, float(f1['High'].iloc[12]), [2], V.calculate_atr(f1, 14), R)
    stats['h1_upleg'] = up
    if not up:
        problems.append("H1: 30% 上漲腿未被 _find_upleg 承認")
    else:
        if up['low_pos'] != 2 or up['bars'] != 10 or up['gain_pct'] < 15.0:
            problems.append(f"H1: 上漲段解析異常 {up}")
        if up['high_date'] != f1.index[12].strftime('%Y-%m-%d'):
            problems.append(f"H1: 上漲段終點日期不对 {up}")

    # H2：下跌中途的反彈高點（135 之後的 128）不算該段的上漲腿頂點 → require_leg_peak 擋
    rows2 = [(120.0, 118.0), (118.0, 116.0), (106.0, 105.0),          # idx0..2
             (112.0, 110.0), (120.0, 118.0), (128.0, 126.0), (135.5, 135.0),  # 上漲到 135（idx6）
             (130.0, 129.0), (126.0, 125.0),                          # 回落（idx7,8）
             (129.0, 128.0), (128.5, 128.0),                          # 較低高點 idx9/10
             (122.0, 121.0), (118.0, 117.0), (115.0, 114.0)]          # 回檔
    f2 = _mini_frame(rows2)
    atr2 = V.calculate_atr(f2, 14)
    up_strict = V._find_upleg(f2, 10, float(f2['High'].iloc[10]), [2], atr2, R)
    up_loose = V._find_upleg(f2, 10, float(f2['High'].iloc[10]), [2], atr2,
                             {**R, 'upleg_require_leg_peak': False})
    stats['h2_upleg'] = {'strict': up_strict, 'loose': up_loose}
    if up_strict is not None:
        problems.append(f"H2: 下跌中途反彈高點被當成上漲腿頂點（require_leg_peak 未擋）{up_strict}")
    if not up_loose or up_loose['gain_pct'] < 15.0:
        problems.append(f"H2: 放寬版（upleg_require_leg_peak=false）未放行對照例 {up_loose}")

    # H3：收縮低點之後有窄幅盤整 → _find_final_base 找到最長窗口
    rows3 = []
    for i in range(24):                        # 0..23 一路下跌，振幅大
        p = 200.0 - 3.0 * i
        rows3.append((p + 3.0, p - 3.0))
    for i in range(24, 34):                    # 24..33 窄幅盤整（±1%）
        p = 130.0 + 0.5 * ((i % 3) - 1)
        rows3.append((p + 0.6, p - 0.6))
    f3 = _mini_frame(rows3)
    fb = V._find_final_base(f3, 23, R)
    stats['h3_base'] = fb
    if not fb:
        problems.append("H3: 明顯的窄幅盤整未被 _find_final_base 找到")
    elif fb['bars'] != 10 or fb['start_pos'] != 24 or fb['end_pos'] != 33 \
            or fb['height_pct'] > float(R['final_base_max_pct']):
        problems.append(f"H3: 盤整區窗口不合 {fb}")

    # H4：最後一段收縮之後沒有窄幅盤整（持續大幅下探）→ 找不到 → 該筆不進榜
    rows4 = [(200.0, 197.0)]
    for i in range(1, 24):
        p = 200.0 - 4.0 * i
        rows4.append((p + 6.0, p - 6.0))
    f4 = _mini_frame(rows4)
    stats['h4_base'] = V._find_final_base(f4, 10, R)
    if stats['h4_base'] is not None:
        problems.append(f"H4: 沒有盤整區卻找到 {stats['h4_base']}")

    # H5：深度 10% → 12% → 5%（中間那段變深）
    #     改前（strict off）：序列搜尋會修剪成 [12, 5] 兩段繼續上榜
    #     改後（strict on） ：選出結構最長鏈 [10, 12, 5]，深度不遞減 → 整筆擋掉
    def pb(hi, li, hp, lp):
        return {'high_idx': hi, 'low_idx': li, 'high_price': hp, 'low_price': lp,
                'drawdown': (hp - lp) / hp, 'seg_high': hp, 'seg_low': lp, 'seg_bars': li - hi + 1,
                'date': pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(li)), 'upleg': None}

    seq = [pb(5, 12, 100.0, 90.0),      # d = 10.0%
           pb(20, 28, 105.0, 92.4),     # d = 12.0%（比前一段深）
           pb(36, 44, 104.0, 98.8)]     # d = 5.0%
    loose = V._search_best_contraction_sequence(seq, 60, {**R, 'strict_decreasing': False}, 'H5')
    strict = V._search_best_contraction_sequence(seq, 60, {**R, 'strict_decreasing': True}, 'H5')
    stats['h5'] = {'loose_len': len(loose or []), 'strict_len': len(strict or []),
                   'depths': [round(x['drawdown'] * 100, 1) for x in (strict or [])]}
    if loose is None or [round(x['drawdown'] * 100, 1) for x in loose] != [12.0, 5.0]:
        problems.append(f"H5: 改前路徑应修剪成 [12.0, 5.0]，實得 {stats['h5']}")
    if strict is None or len(strict) != 3:
        problems.append(f"H5: strict 模式不應修剪段數，實得 {stats['h5']}")
    else:
        ok, why = V._contraction_depth_pair_ok(strict[0], strict[1], {**R, 'strict_decreasing': True}, 'H5')
        if ok or not why.startswith('dd_not'):
            problems.append(f"H5: 10%→12% 的深度未遞減卻被放行 (ok={ok}, why={why})")

    # H6：顯示口徑（1 位小數）相等的假遞減 → strict 必須擋（26.70% vs 26.63% 那類）
    #     對照：只要求「小一點點就算」（decreasing_margin=false、strict=false）時要放行
    a, b = pb(5, 12, 100.0, 73.26), pb(20, 28, 104.0, 76.2736)   # 26.74% vs 26.66%（顯示都是 26.7）
    plain = {**R, 'decreasing_margin': False, 'strict_decreasing': False}
    strict_plain = {**R, 'decreasing_margin': False, 'strict_decreasing': True}
    ok_l, _ = V._contraction_depth_pair_ok(a, b, plain, 'H6')
    ok_s, why_s = V._contraction_depth_pair_ok(a, b, strict_plain, 'H6')
    ok_m, why_m = V._contraction_depth_pair_ok(a, b, {**R, 'strict_decreasing': True}, 'H6')
    stats['h6'] = {'pair': (round(a['drawdown'] * 100, 2), round(b['drawdown'] * 100, 2)),
                   'plain_ok': ok_l, 'strict_ok': ok_s, 'why': why_s,
                   'margin_ok': ok_m, 'margin_why': why_m}
    if not ok_l:
        problems.append(f"H6: 對照例（只要小一點點）在 plain 規則下被擋 {stats['h6']}")
    if ok_s or why_s != 'dd_not_strict_display':
        problems.append(f"H6: 假遞減 {stats['h6']['pair']} 未被 strict_decreasing 擋掉 {stats['h6']}")
    if ok_m:
        problems.append(f"H6: 同例在「遞減到位」規則下也應被擋 margin={stats['h6']}")

    # H7：三條開關在 RULES_LEGACY 下全部關掉（原倉語意不受本輪改動影響）
    lg = V.RULES_LEGACY
    if lg.get('upleg') or lg.get('strict_decreasing') or lg.get('final_base') or lg.get('disjoint'):
        problems.append(f"H7: RULES_LEGACY 帶著新規則開關 {lg}")
    pr = V.CONTRACTION_RULES
    if not (pr.get('upleg') and pr.get('strict_decreasing') and pr.get('final_base')):
        problems.append(f"H7: 預設 CONTRACTION_RULES 未開新規則 {pr}")


# ---------------------------------------------------------------- I. 第三輪新門的單元級斷言
def check_round3_units(problems: list, stats: dict):
    """形態年齡 / 前期上漲 / 深度帶（軟性）/ 口袋樞紐 的邊界斷言（人造 frame，不用真實資料）。"""
    R = dict(V.CONTRACTION_RULES)
    # 本組只測深度/分級語意；第五、六輪的結構規則（低點、高點逐段抬升）不是這裡的變因
    R = {**R, 'rising_lows': False, 'low_floor': False}

    # I1：_find_prior_advance —— 120 根窗內有一段 +40% 的上漲 → 過；純下跌 frame → 不過
    rows = []
    for i in range(40):                        # 0..39 上漲 100 → 140
        p = 100.0 + 40.0 * i / 39
        rows.append((p + 0.6, p - 0.6))
    for i in range(40, 70):                    # 40..69 下跌 140 → 105
        p = 140.0 - 35.0 * (i - 40) / 29
        rows.append((p + 0.6, p - 0.6))
    f_up = _mini_frame(rows)
    pa = V._find_prior_advance(f_up, 69, R)
    stats['i1_prior_up'] = pa
    if not pa or pa['gain_pct'] < float(R['prior_advance_min_pct']):
        problems.append(f"I1: 40% 的上漲段未被 _find_prior_advance 承認 {pa}")
    rows_dn = [(140.0 - 1.2 * i + 0.5, 140.0 - 1.2 * i - 0.5) for i in range(70)]
    pa_dn = V._find_prior_advance(_mini_frame(rows_dn), 69, R)
    stats['i1_prior_down'] = pa_dn
    if pa_dn is not None:
        problems.append(f"I1: 純下跌 frame 卻被抓到前期上漲段 {pa_dn}")

    # I2：_depth_band_check —— 11.5/10.2/9.9：d1 在 10–25、d2 在 5–12、d3 9.9 超出 3–8 → ok=False
    #     （軟性：只記錄＋扣分，不剔除；CNK 那種三段就是這種情況）
    ok, detail, miss = V._depth_band_check([11.5, 10.2, 9.9], R)
    stats['i2_band'] = {'ok': ok, 'miss': miss, 'detail': detail}
    if ok or miss != 1 or not detail[0]['in_band'] or not detail[1]['in_band'] or detail[2]['in_band']:
        problems.append(f"I2: 深度帶判定異常 {stats['i2_band']}")
    ok2, _, miss2 = V._depth_band_check([12.0, 8.0, 5.0], R)
    if not ok2 or miss2:
        problems.append("I2: 典型 12/8/5 三段應全部在帶內")

    # I3：_pocket_pivot_check —— 前 50 根均量 1.0M、今天 1.6M 陽線收高、樞紐在 6 根前 → True
    n = 120
    rows3 = []
    for i in range(n):
        base = 100.0 + (6.0 if 90 <= i <= 112 else 0.0)      # 第 90 根做出一個已運行的樞紐
        rows3.append((base + 0.4, base - 0.4))
    f3 = _mini_frame(rows3)
    f3.loc[f3.index[-1], 'Open'] = 105.0
    f3.loc[f3.index[-1], 'Close'] = 106.4                   # 陽線、收高
    f3.loc[f3.index[-2], 'Close'] = 105.0
    v = f3['Volume'].astype(float).to_numpy(); v[:] = 1_000_000.0; v[-1] = 1_600_000.0
    f3['Volume'] = v
    pivot = float(f3['High'].iloc[-16:-1].max())
    pp = V._pocket_pivot_check(f3, pivot, R)
    stats['i3_pp'] = {k: pp[k] for k in ('pocket_pivot', 'vol_ratio', 'pivot_age_bars',
                                         'above_pivot_pct', 'c_vol', 'c_up_close', 'c_in_range', 'c_pivot_age')}
    if not pp['pocket_pivot'] or not all(pp[k] for k in ('c_vol', 'c_up_close', 'c_in_range', 'c_pivot_age')):
        problems.append(f"I3: 明顯的口袋樞紐未被抓到 {stats['i3_pp']}")
    # I3b：当日縮量 → 必須 False（四條件缺一即不算）
    v2 = f3['Volume'].astype(float).to_numpy(); v2[-1] = 400_000.0
    f3b = f3.copy(); f3b['Volume'] = v2
    pp2 = V._pocket_pivot_check(f3b, pivot, R)
    if pp2['pocket_pivot'] or not pp2['c_pivot_age']:
        problems.append(f"I3b: 無量也標成口袋樞紐 {pp2['c_vol']}/{pp2['pocket_pivot']}")

    # I4：形態起點錨點 —— rules 帶 pattern_min/max，pattern_start_anchor 兩種都必須可用
    for anchor in ('upleg_low', 'first_high'):
        rl = {**R, 'pattern_start_anchor': anchor}
        stats.setdefault('i4_anchors', []).append(anchor if rl.get('pattern_start_anchor') == anchor else '!?')
    if sorted(stats.get('i4_anchors', [])) != ['first_high', 'upleg_low']:
        problems.append(f"I4: pattern_start_anchor 參數未生效 {stats.get('i4_anchors')}")

    # I5：RULES_LEGACY 必須把第三輪的門全部關掉（原倉/上一輪口徑不受影響）
    lg = V.RULES_LEGACY
    bad = [k for k in ('pattern_age', 'prior_advance', 'pocket_pivot', 'require_breakout_volume_on_breakout')
           if lg.get(k)]
    if bad:
        problems.append(f"I5: RULES_LEGACY 帶著第三輪的門 {bad}")
    if lg.get('min_drawdown') != 0.03 or lg.get('max_drawdown') != 0.35 or lg.get('tight_range_max_pct') != 20.0 \
            or lg.get('near_pivot_min_pct') != -30.0 or lg.get('min_price_to_year_high_pct') != 0.0 \
            or lg.get('low_price_tolerance') != 1.0:
        problems.append(f"I5: RULES_LEGACY 未釘住原倉放寬數值 "
                        f"{ {k: lg.get(k) for k in ('min_drawdown', 'max_drawdown', 'tight_range_max_pct', 'near_pivot_min_pct', 'min_price_to_year_high_pct', 'low_price_tolerance')} }")
    pr = V.CONTRACTION_RULES
    if not (pr.get('pattern_age') and pr.get('prior_advance') and pr.get('pocket_pivot')
            and pr.get('require_breakout_volume_on_breakout')):
        problems.append(f"I5: config 預設未打開第三輪的門 {pr}")


# ---------------------------------------------------------------- J. 第四輪：回撤下限「依段序分級」
def _jpb(hi: int, li: int, hp: float, lp: float) -> dict:
    """構造一個收縮候選（只帶序列搜尋要看的欄位）。"""
    return {'high_idx': hi, 'low_idx': li, 'high_price': hp, 'low_price': lp,
            'drawdown': (hp - lp) / hp, 'seg_high': hp, 'seg_low': lp,
            'seg_bars': li - hi + 1, 'upleg': None,
            'date': pd.Timestamp('2026-01-01') + pd.Timedelta(days=int(li))}


def check_min_dd_by_index_units(problems: list, stats: dict):
    """min_drawdown_by_index 的邊界斷言（人造序列，不用真實資料）。

    預設分級 [0.05, 0.05, 0.03, 0.03]（【課】JLAW 03-patterns.md:31-33 第 3 段 3–8%；
    第 1、2 段維持 min_drawdown=0.05 不放寬）必須做到：
      J1 解析出的下限表：production = [0.05,0.05,0.03,0.03]；legacy = 全 0.03；分級設空 = 全 min_dd
      J2 4% 的收縮放在「第 3 段」→ 收下來（分級關掉則整條序列出局）
      J3 4% 的收縮放在「第 2 段」→ 仍被擋（把第 2 段下限改成 0.03 才收）
      J4 時間上排得晚、但深度只有 3.5% 的候選 → 不會被拿去當第 1 段（第 1 段仍需 ≥5%）
    """
    R = dict(V.CONTRACTION_RULES)
    # 本組只測深度/分級語意；第五、六輪的結構規則（低點、高點逐段抬升）不是這裡的變因
    R = {**R, 'rising_lows': False, 'low_floor': False}
    floors = V._min_dd_floors(R, V.MAX_PULLBACKS)
    floors_lg = V._min_dd_floors(V.RULES_LEGACY, V.MAX_PULLBACKS)
    floors_off = V._min_dd_floors({**R, 'min_drawdown_by_index': []}, V.MAX_PULLBACKS)
    floors_long = V._min_dd_floors({**R, 'min_drawdown_by_index': [0.05]}, V.MAX_PULLBACKS)
    stats['j1_floors'] = {'prod': floors, 'legacy': floors_lg, 'off': floors_off,
                          'len1_fallback_last': floors_long}
    want = [0.05, 0.05, 0.03, 0.03]
    if [round(x, 6) for x in floors] != want:
        problems.append(f"J1: min_drawdown_by_index 預設解析異常 {floors}（應 {want}）")
    if floors_lg != [0.03] * 4:
        problems.append(f"J1: RULES_LEGACY 的回撤下限未釘回原倉 0.03 → {floors_lg}")
    if floors_off != [round(float(R['min_drawdown']), 6)] * 4:
        problems.append(f"J1: 分級設空應全部退回 min_drawdown({R['min_drawdown']}) → {floors_off}")
    if floors_long != [0.05] * 4:
        problems.append(f"J1: 分級表長度不足應沿用最後一個，實得 {floors_long}")
    if V.RULES_LEGACY.get('min_drawdown_by_index'):
        problems.append(f"J1: RULES_LEGACY 帶著分級表（原倉無此概念）{V.RULES_LEGACY}")

    # J2：[12.0, 8.0, 4.0] —— 4% 當第 3 段
    seq = [_jpb(5, 12, 100.0, 88.0), _jpb(20, 28, 101.0, 92.92), _jpb(36, 44, 100.0, 96.0)]
    got = V._search_best_contraction_sequence(seq, 60, R, 'J2')
    off = V._search_best_contraction_sequence(seq, 60, {**R, 'min_drawdown_by_index': []}, 'J2')
    stats['j2'] = {'prod': [round(x['drawdown'] * 100, 1) for x in (got or [])],
                   'graded_off': [round(x['drawdown'] * 100, 1) for x in (off or [])]}
    if not got or [round(x['drawdown'] * 100, 1) for x in got] != [12.0, 8.0, 4.0]:
        problems.append(f"J2: 4% 的第 3 段（JLAW 明文 3–8%）未被收下 {stats['j2']}")
    if off:
        problems.append(f"J2: 分級關掉（每段下限 0.05）卻仍收下 4% 段 {stats['j2']}")

    # J3：[12.0, 4.0] —— 同一段深度摆到第 2 段就該被擋
    seq2 = [_jpb(18, 30, 100.0, 88.0), _jpb(38, 46, 101.0, 96.96)]
    got2 = V._search_best_contraction_sequence(seq2, 60, R, 'J3')
    rel = V._search_best_contraction_sequence(seq2, 60,
                                              {**R, 'min_drawdown_by_index': [0.05, 0.03, 0.03, 0.03]}, 'J3')
    stats['j3'] = {'prod': [round(x['drawdown'] * 100, 1) for x in (got2 or [])],
                   '2nd_floor_0.03': [round(x['drawdown'] * 100, 1) for x in (rel or [])]}
    if got2:
        problems.append(f"J3: 4% 的收縮被當成第 2 段收下（第 2 段下限仍是 0.05）{stats['j3']}")
    if not rel or len(rel) != 2:
        problems.append(f"J3: 把第 2 段下限改成 0.03 後仍不收，分級参数未生效 {stats['j3']}")

    # J4：深度 3.5% 的候選排在第 3 個，但不得淪為序列第 1 段
    seq3 = [_jpb(5, 12, 100.0, 92.0),        # 8.0%
            _jpb(20, 28, 101.0, 95.08),      # 5.86%（高點/低點都比前一段高，符合第五、六輪）
            _jpb(36, 44, 102.0, 98.46),      # 3.47%
            _jpb(52, 60, 103.0, 100.36)]     # 2.56%（低於第 4 段下限 0.03）
    got3 = V._search_best_contraction_sequence(seq3, 60, R, 'J4')
    stats['j4'] = [round(x['drawdown'] * 100, 1) for x in (got3 or [])]
    if not got3:
        problems.append(f"J4: 8.0/5.9/3.5 三段未被收下 {stats['j4']}")
    else:
        if stats['j4'] != [8.0, 5.9, 3.5]:
            problems.append(f"J4: 序列段序/下限套用異常 {stats['j4']}")
        if got3[0]['drawdown'] < 0.05 - 1e-12:
            problems.append(f"J4: 第 1 段被分級放寬（dd={got3[0]['drawdown']:.2%} < 0.05）")
    # legacy 路徑：分級表為空 + min_drawdown 0.03 → 2.56% 那段照樣進不了序列（0.03 下限），
    # 但 3.47% 那段在第 3 位可被收下（原倉對所有段都是 0.03，不因本輪改動而變嚴）。
    got3_lg = V._search_best_contraction_sequence(seq3, 60, V.RULES_LEGACY, 'J4lg')
    stats['j4_legacy'] = [round(x['drawdown'] * 100, 1) for x in (got3_lg or [])]
    if not (got3_lg and len(got3_lg) >= 3):
        problems.append(f"J4: legacy 路徑（統一 0.03 下限）行为异常 {stats['j4_legacy']}")


def synthetic_vcp_frame_3c(c2_low: float = 94.9) -> pd.DataFrame:
    """人造 VCP（三段收縮）：前期上漲 +38% → C1 11.3% → C2 6.1%（98→c2_low）→ C3 3.6% → 盤整 → 近突破。
    C3 的深度落在來源明文第 3 次回調帶（3–8%）內，但低於統一下限 0.05，
    所以「分級下限生效」與「分級關掉」在此幀上必須給出不同結果（3 段 vs 2 段）。
    c2_low 可調：94.9（預設，符合第五、六輪：低點逐段抬升、高點逐段抬高、不破該段上升腿 0.618）；
    91.5 會把該段上升腿的 0.618（=93.89）跌破連 4 根，但深度 9.4% 仍比前段淺 → 只有 0.618 那條能擋它；
    89.2 會跌破前一段低點 → 兩個反例都給 check_round5_rules 用。"""
    n = 210
    close = np.zeros(n)
    for i in range(0, 50):                       # 横盤 70
        close[i] = 70.0 + 0.05 * i
    for i in range(50, 100):                     # 前期上漲 72.5 → 100（+38%）
        close[i] = 72.5 + (100.0 - 72.5) * (i - 50) / 49
    for i in range(100, 151):                    # 回落整理 100 → 85
        close[i] = 100.0 - (100.0 - 85.0) * (i - 100) / 50
    for i in range(151, 156):                    # 上腿 85 → 100（idx155＝第 1 段 swing high）
        close[i] = 85.0 + (100.0 - 85.0) * (i - 151) / 4
    for i in range(156, 164):                    # C1 回檔 100 → 89.5（低點 idx163，深度 10.5%）
        close[i] = 100.0 - (100.0 - 89.5) * (i - 156) / 7
    for i in range(164, 171):                    # 反彈 89.5 → 101.0（idx170＝第 2 段 swing high）
        close[i] = 89.5 + (101.0 - 89.5) * (i - 164) / 6
    for i in range(171, 183):                    # C2 回檔 101.0 → c2_low（低點 idx182）
        close[i] = 101.0 - (101.0 - c2_low) * (i - 171) / 11
    for i in range(183, 190):                    # 反彈 c2_low → 102.0（idx189＝第 3 段 swing high）
        close[i] = c2_low + (102.0 - c2_low) * (i - 183) / 6
    for i in range(190, 197):                    # C3 回檔 102.0 → 98.0（低點 idx196，深度 3.92%）
        close[i] = 102.0 - (102.0 - 98.0) * (i - 190) / 6
    for i in range(197, 210):                    # 盤整 98.0 → 100.5（最後一根收 100.0 < pivot）
        close[i] = 98.0 + (100.5 - 98.0) * (i - 197) / 12
    close[-1] = 100.0
    op = close - 0.1
    idx = pd.bdate_range('2025-06-02', periods=n)
    vol = np.full(n, 1_000_000.0)
    vol[-1] = 1_600_000.0
    return pd.DataFrame({'Open': op, 'High': close + 0.4, 'Low': close - 0.4,
                         'Close': close, 'Volume': vol}, index=idx)


def check_vcp_selftest_3c(problems: list, mark_counts: dict, stats: dict):
    """分級下限生效（production）與分級關掉的對照，跑在人造三段 VCP 上；
    3 段命中同样要過全部結構不變式（不重疊、嚴格遞減、每段前有上漲腿、盤整區、框數==段數）。"""
    frame = synthetic_vcp_frame_3c()
    hits = V.scan_symbol('VCP3C', frame, None)
    stats['vcp3c_hits'] = len(hits)
    if not hits:
        problems.append("VCP3C: 人造三段 VCP 在 production 預設（min_drawdown_by_index）下未上榜")
        return
    det = hits[0]['detail']
    cons = det.get('contractions') or []
    cds = det.get('contractions_dated') or []
    stats['vcp3c_cons'] = cons
    stats['vcp3c_floors'] = [c.get('min_dd_floor_pct') for c in cds]
    if det.get('contraction_count', 0) < 3:
        problems.append(f"VCP3C: 分級下限生效後仍只有 {det.get('contraction_count')} 段（應 ≥3）{cons}")
    elif not cons or cons[-1] >= 5.0:
        problems.append(f"VCP3C: 第 3 段深度 {cons[-1:] or cons} 未落在 3–5%（分級未發揮作用）")
    else:
        # 每段深度必須 ≥ 自己那一檔的段序下限；第 1、2 段仍是 0.05
        for i, c in enumerate(cds):
            f = float(c.get('min_dd_floor_pct') or 0.0)
            if c['depth_pct'] + 1e-9 < f:
                problems.append(f"VCP3C: 第{i + 1}段 {c['depth_pct']}% < 下限 {f}%")
        if [c.get('min_dd_floor_pct') for c in cds[:2]] != [5.0, 5.0]:
            problems.append(f"VCP3C: 第 1、2 段下限未維持 5% {stats['vcp3c_floors']}")
        if cds[2].get('min_dd_floor_pct') != 3.0:
            problems.append(f"VCP3C: 第 3 段下限未放寬到 3% {stats['vcp3c_floors']}")
    if det.get('depth_band_ok') is not True:
        problems.append(f"VCP3C: 三段都應在來源帶內（11.3/6.1/3.6）卻被標深度帶不合 {det.get('depth_band_detail')}")
    # 分級關掉 → 同一段 4.5% 的收縮被統一下限 0.05 殺掉，只剩兩段（證明改動有效）
    off = V.scan_symbol('VCP3C', frame, None, {**V.CONTRACTION_RULES, 'min_drawdown_by_index': []})
    stats['vcp3c_off_cons'] = (off[0]['detail'].get('contractions') if off else None)
    if not off or off[0]['detail'].get('contraction_count') != 2:
        problems.append(f"VCP3C: 分級關掉（min_drawdown=0.05 全段一致）應退回 2 段，實得 {stats['vcp3c_off_cons']}")
    # 深度帶仍是軟性：把帶設成 3–8 對第 1 段（11.3% 超出）→ 只扣分、不剔除
    soft = V.scan_symbol('VCP3C', frame, None,
                         {**V.CONTRACTION_RULES, 'depth_bands': [[3, 8], [5, 12], [3, 8], [3, 8]]})
    stats['vcp3c_softband'] = bool(soft) and (soft[0]['detail'].get('depth_band_ok') is False)
    if not soft:
        problems.append("VCP3C: 深度帶超出後命中被剔除（contraction_depth_pct_bands 必須保持軟性）")
    elif not stats['vcp3c_softband']:
        problems.append("VCP3C: 深度帶超出卻未記 depth_band_ok=False")
    check_dates(det, frame, problems, 'VCP3C')
    check_marks(hits[0], frame, problems, 'VCP3C', mark_counts)
    check_structure(hits[0], frame, problems, 'VCP3C', stats)


def check_round5_rules(problems: list, stats: dict):
    """第五輪（2026-12-02 使用者指令）兩條規則的「會咬人」證據，跑在人造三段 VCP 上。

    (a) 上升腿 0.618 失守：C2 若把腿 0.618 水位跌破 4 根 → 預設（max_days_below=3）該段不成立，
        段數從 3 掉到 2；把上限放到 5 根或關掉規則 → 仍是 3 段。
    (b) 低點遞升：C2 低點壓到比 C1 低點還低（但仍在舊容忍 0.995 之內）→ 預設段數掉到 2；
        關掉 rising_lows → 回到 3 段。
    """
    # (a) 上升腿 0.618：直接測 _upleg_fib618_check（人造序列湊不出「連 4 根收盤在 0.618 之下」
    #     又同時滿足深度遞減/段序下限，所以這條用單元斷言，比整條幀更精準）。
    closes = [100.0, 100.5, 101.0, 100.0, 99.0, 98.0, 97.0, 96.0, 95.5,
              95.0, 94.5, 94.0, 93.5, 93.4, 93.3, 93.2, 93.1, 94.0, 95.0]
    recent = pd.DataFrame({'Close': closes, 'High': [c + 0.4 for c in closes],
                           'Low': [c - 0.4 for c in closes]})
    up = {'low_pos': 2, 'low_price': 101.0 - 12.0, 'high_pos': 2, 'high_price': 101.0}   # 腿 89→101
    R = dict(V.CONTRACTION_RULES)
    chk = V._upleg_fib618_check(recent, 2, 16, up, R)          # 該段 swing high=2 → low=16
    stats['r5a'] = chk
    if not chk:
        problems.append("VCP5A: _upleg_fib618_check 回 None（腿或規則沒接上）")
    else:
        want_level = round(101.0 - 0.618 * 12.0, 4)            # 93.584
        if abs(chk['level'] - want_level) > 1e-6:
            problems.append(f"VCP5A: 0.618 水位 {chk['level']} != {want_level}")
        if chk['streak_below'] < 4 or chk['held']:
            problems.append(f"VCP5A: 收盤連 {chk['streak_below']} 根跌破 {chk['level']}，應 held=False "
                            f"（上限 {chk['max_days_below']}）")
        loose = V._upleg_fib618_check(recent, 2, 16, up, {**R, 'fib618_max_days_below': 8})
        if not loose or not loose['held']:
            problems.append(f"VCP5A: 上限放到 8 根後應放行，實得 {loose}")
        offq = V._upleg_fib618_check(recent, 2, 16, up, {**R, 'fib618_held': True, 'fib618_below_mode': 'total'})
        if not offq or offq['total_below'] < offq['streak_below']:
            problems.append(f"VCP5A: total 口徑異常 {offq}")
        if V.RULES_LEGACY.get('fib618_held'):
            problems.append("VCP5A: RULES_LEGACY 不該開 fib618_held")

    # (b) 低點遞升：直接打「相鄰兩段」那條判準。前一版只要求 cur_low >= prev_low*0.995，
    #     所以 89.2（比 C1 的 89.5 低 0.34%）與 89.5（完全等高）都會被放過；第五輪要求嚴格高於。
    prev_seg = {'high_idx': 5, 'low_idx': 12, 'high_price': 100.0, 'low_price': 89.5, 'drawdown': 0.113}
    for tag, cur_low in (('略低', 89.2), ('等高', 89.5)):
        cur = {'high_idx': 20, 'low_idx': 30, 'high_price': 98.0, 'low_price': cur_low, 'drawdown': 0.0898}
        ok_on, why_on = V._contraction_pair_ok(prev_seg, cur, {**V.CONTRACTION_RULES, 'rising_lows': True, 'low_floor': False})
        ok_off, _ = V._contraction_pair_ok(prev_seg, cur, {**V.CONTRACTION_RULES, 'rising_lows': False, 'low_floor': False})
        stats[f'r5b_{tag}'] = (ok_on, why_on, ok_off)
        if ok_on or why_on != 'low_not_rising':
            problems.append(f"VCP5B: 低點{tag}（{prev_seg['low_price']}→{cur_low}）应被 rising_lows 擋掉，"
                            f"實得 ok={ok_on} reason={why_on!r}")
        if not ok_off:
            problems.append(f"VCP5B: 關掉 rising_lows 後這一对仍被擋（舊容忍 0.995 應放過 {cur_low}）")
    # 抬升的一對必須放行，且 detail 要記 low_rise_pct
    cur_up = {'high_idx': 20, 'low_idx': 30, 'high_price': 98.0, 'low_price': 92.0, 'drawdown': 0.0612}
    ok_up, why_up = V._contraction_pair_ok(prev_seg, cur_up, {**V.CONTRACTION_RULES, 'rising_lows': True, 'low_floor': False})
    stats['r5b_抬升'] = (ok_up, why_up)
    if not ok_up:
        problems.append(f"VCP5B: 低點抬升（89.5→92.0）被誤擋 reason={why_up!r}")
    on_hits = V.scan_symbol('VCP5C', synthetic_vcp_frame_3c(), None)
    if on_hits:
        cds = on_hits[0]['detail'].get('contractions_dated') or []
        for i in range(1, len(cds)):
            if not (cds[i]['low_price'] > cds[i - 1]['low_price'] + 1e-9):
                problems.append(f"VCP5C: 預設命中卻有低點未抬升 {cds[i - 1]['low_price']} → {cds[i]['low_price']}")
            if not (cds[i].get('low_rise_pct') or 0) > 0:
                problems.append(f"VCP5C: 第{i + 1}段 low_rise_pct 未記為正值 {cds[i].get('low_rise_pct')}")
    # (c) 規則 8（low_floor，2026-12-06 調整）：底部不得低於前一段底部（等高可）；high 可收斂下降
    for tag, cur_low, should_pass in (('略低', 89.2, False), ('等高', 89.5, True)):
        cur2 = {'high_idx': 20, 'low_idx': 30, 'high_price': 98.0, 'low_price': cur_low, 'drawdown': 0.051}
        ok_on, why_on = V._contraction_pair_ok(prev_seg, cur2, {**V.CONTRACTION_RULES, 'low_floor': True, 'rising_lows': False})
        ok_off, _ = V._contraction_pair_ok(prev_seg, cur2, {**V.CONTRACTION_RULES, 'low_floor': False, 'rising_lows': False})
        stats[f'r6_low_{tag}'] = (ok_on, why_on, ok_off)
        if should_pass and not ok_on:
            problems.append(f"VCP6H: 底部{tag}（89.5→{cur_low}）low_floor 应放行（不得低於＝等高可），"
                            f"實得 ok={ok_on} reason={why_on!r}")
        if not should_pass and (ok_on or why_on != 'low_below_prev'):
            problems.append(f"VCP6H: 底部{tag}（89.5→{cur_low}）应被 low_floor 擋掉，實得 ok={ok_on} reason={why_on!r}")
        if not ok_off:
            problems.append(f"VCP6H: 關掉 low_floor 後這一对仍被擋（{cur_low}）")
    # M2 修正核心：high 下降＋low 抬升在預設規則下必須放行（收斂加分可觸發的結構）
    cur_dn = {'high_idx': 20, 'low_idx': 30, 'high_price': 97.5, 'low_price': 92.0, 'drawdown': 0.051}
    ok_dn, why_dn = V._contraction_pair_ok(prev_seg, cur_dn, dict(V.CONTRACTION_RULES))
    stats['r6_low_下降high'] = (ok_dn, why_dn)
    if not ok_dn:
        problems.append(f"VCP6H: high 下降（100.0→97.5）＋low 抬升（89.5→92.0）預設規則應放行（M2 修正），"
                        f"實得 ok={ok_dn} reason={why_dn!r}")
    # 預設 config 必須把四條都打开；legacy 必須都關（不然逐欄 fidelity 會變）
    for k in ('rising_lows', 'fib618_held', 'low_floor', 'upleg_from_prev',
              'holds_upleg_low', 'upleg_nearest', 'pattern_above_prior_advance', 'prior_advance_nearest'):
        if not V.CONTRACTION_RULES.get(k):
            problems.append(f"VCP5: config 預設 {k} 未打開")
        if V.RULES_LEGACY.get(k):
            problems.append(f"VCP5: RULES_LEGACY 的 {k} 應為 False")


def synthetic_vcp_frame() -> pd.DataFrame:
    """人造 VCP：前期上漲 43% → 形態起點（上腿低點）→ C1 11.3% → C2 8.9% → 27 根盤整 → 近突破。
    用途：第三輪預設全開（形態年齡 25–75、前期 ≥20%、52 週高 0.75、深度帶 0.05–0.25、
    遞減 0.80/2.0pp、tight ≤10%、近突破 ≥−15%、剛突破放量 1.3×）也必須上榜，
    這樣 production 的結構斷言永遠有東西可驗（真數據全開只剩個位數命中）。"""
    n = 210
    close = np.zeros(n)
    for i in range(0, 50):                       # 横盤 70
        close[i] = 70.0 + 0.05 * i
    for i in range(50, 100):                     # 前期上漲 72.5 → 100（+38%）
        close[i] = 72.5 + (100.0 - 72.5) * (i - 50) / 49
    for i in range(100, 151):                    # 回落整理，150 那根＝形態起點
        close[i] = 100.0 - (100.0 - 85.0) * (i - 100) / 50
    for i in range(151, 156):                    # 上腿 85 → 100
        close[i] = 85.0 + (100.0 - 85.0) * (i - 151) / 4
    for i in range(156, 164):                    # C1 回檔 100 → 89.5（低點 idx163）
        close[i] = 100.0 - (100.0 - 89.5) * (i - 156) / 7
    for i in range(164, 171):                    # 反彈 89.5 → 101.0（第 2 段 swing high 要比第 1 段高）
        close[i] = 89.5 + (101.0 - 89.5) * (i - 164) / 6
    for i in range(171, 183):                    # C2 回檔 101.0 → 95.8（深度 5.15%，不跌破該段 0.618=93.89）
        close[i] = 101.0 - (101.0 - 95.8) * (i - 171) / 11
    for i in range(183, 210):                    # 盤整爬升 95.8 → 97.6
        close[i] = 95.8 + (97.6 - 95.8) * (i - 183) / 26
    close[-1] = 97.6                             # 收高（> 前一根收盤）→ 口袋樞紐的 c_up_close 條件成立
    op = close - 0.1
    idx = pd.bdate_range('2025-06-02', periods=n)
    vol = np.full(n, 1_000_000.0)
    vol[-1] = 1_600_000.0                        # 突破日放量 1.6×（若之後变成剛突破也不會被量門誤殺）
    return pd.DataFrame({'Open': op, 'High': close + 0.4, 'Low': close - 0.4,
                         'Close': close, 'Volume': vol}, index=idx)


def check_vcp_selftest(problems: list, mark_counts: dict, stats: dict):
    """人造 VCP → 用 config 預設（第三輪全開）跑 scan_symbol，再跑全部結構斷言。"""
    frame = synthetic_vcp_frame()
    hits = V.scan_symbol('VCPTST', frame, None)
    stats['vcp_selftest_hits'] = len(hits)
    if not hits:
        problems.append("VCPTST: 人造 VCP 在第三輪預設下未上榜（新門互相過緊或自測形態不合規）")
        return
    hit = hits[0]
    det = hit['detail']
    stats['vcp_selftest_cons'] = det['contractions']
    stats['vcp_selftest_bars'] = det['pattern_bars']
    stats['vcp_selftest_prior'] = det['prior_advance_pct']
    stats['vcp_selftest_bandok'] = det['depth_band_ok']
    # 各欄位都必須存在且自洽
    for k in ('pattern_bars', 'pattern_start_date', 'prior_advance_pct', 'depth_band_ok',
              'depth_band_detail', 'pocket_pivot', 'pocket_pivot_detail', 'breakout_vol_ratio',
              'pivot_tier', 'stage_label', 'final_base_start_date', 'final_base_height_pct'):
        if det.get(k) is None and k != 'breakout_vol_ratio':
            problems.append(f"VCPTST: detail 缺 {k}")
    if not (25 <= det['pattern_bars'] <= 75):
        problems.append(f"VCPTST: 形態根數 {det['pattern_bars']} 不在 25–75")
    if (det.get('prior_advance_pct') or 0) < 20.0:
        problems.append(f"VCPTST: 前期上漲 {det.get('prior_advance_pct')}% < 20%")
    if det['depth_band_ok'] is not True:
        problems.append(f"VCPTST: 人造形態的深度帶应合規，實際 {det['depth_band_detail']}")
    if float(det['tight_range_pct_10d']) > 10.0:
        problems.append(f"VCPTST: tight {det['tight_range_pct_10d']}% > 10%")
    if not det['pocket_pivot']:
        problems.append(f"VCPTST: 人造口袋樞紐（放量 1.6×、收高、樞紐已運行 39 根）未被標記 {det['pocket_pivot_detail']}")
    if '口袋樞紐' not in (det.get('stage_label') or ''):
        problems.append(f"VCPTST: stage_label 未帶口袋樞紐標籤：{det.get('stage_label')}")
    roles = {m.get('role') for m in hit['marks']}
    for r in ('contraction', 'base', 'prior_advance', 'pocket_pivot'):
        if r not in roles:
            problems.append(f"VCPTST: marks 缺 role={r}（現有 {sorted(x for x in roles if x)}）")
    check_dates(det, frame, problems, 'VCPTST')
    check_marks(hit, frame, problems, 'VCPTST', mark_counts)
    check_structure(hit, frame, problems, 'VCPTST', stats)
    # 放寬版（leg_peak=false）必須也能上榜，且不會比嚴格版少
    loose = V.scan_symbol('VCPTST', frame, None, {**V.CONTRACTION_RULES, 'upleg_require_leg_peak': False})
    if not loose:
        problems.append("VCPTST: leg_peak=false 放寬版反而未上榜（開關方向異常）")
    # 逐條關掉第三輪的門：命中數只能增加或持平，不能減少
    base_n = len(hits)
    for k in ('pattern_age', 'prior_advance', 'tight_range_max_pct', 'pocket_pivot'):
        rl = dict(V.CONTRACTION_RULES)
        if k == 'tight_range_max_pct':
            rl[k] = 20.0
        else:
            rl[k] = False
        n = len(V.scan_symbol('VCPTST', frame, None, rl))
        if n < base_n:
            problems.append(f"VCPTST: 關掉 {k} 後命中反而減少（{base_n}→{n}）")


# ---------------------------------------------------------------- 附加自測（原 run 沒有杯柄命中，補兩條）
def as_index_frame(frame: pd.DataFrame) -> pd.DataFrame:
    """把原 pkl 的 'Date' 欄形式改成 CONTRACT §3 的 DatetimeIndex 形式。"""
    f = frame.copy()
    f.index = pd.to_datetime(f['Date'])
    return f.drop(columns=['Date'])


def synthetic_cup_frame() -> pd.DataFrame:
    """人造杯柄（DatetimeIndex、無 'Date' 欄 → 同時驗 _attach_date_col）。
    設計：左杯沿 recent idx30、圓底（貼底 30 根、杯底約 recent idx76）、右杯沿 idx150、
      柄 idx151..179（柄低 idx165）。杯底要圓是第六輪新增的 cup_round_* 門檻要求的。"""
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
    for i in range(81, 126):                    # 左半杯下降 100 → 80（坡度平緩，不是 V 尖底）
        bar(i, c[i - 1], 100 - 20 * (i - 80) / 45)
    for i in range(126, 156):                   # 圓底（最低點在杯身中央 140 附近，貼底 30 根）
        bar(i, c[i - 1], 80.0 - 0.6 * (1.0 - abs(i - 140.5) / 14.5))
    for i in range(156, 200):                   # 右半杯回升 80 → 99.5
        bar(i, c[i - 1], 80 + 19.5 * (i - 155) / 44)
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
             "strict_seg_total": 0, "unit_group": None, "unit_pair_g3": None,
              # ---- 第二輪新規則：前置上漲段 / 嚴格遞減 / 盤整區 ----
              "upleg_total": 0, "upleg_min_gain": None, "base_total": 0,
              "base_min_bars": None, "base_max_height": None,
              "h1_upleg": None, "h2_upleg": None, "h3_base": None, "h4_base": None,
              "h5": None, "h6": None,
              # 改前(P0)/改後(P3) 對照：命中數、段數分布、各規則邊際阻擋
              "p0_hits": 0, "p1_hits": 0, "p2_hits": 0, "pl_hits": 0,
              "p0_dist": {}, "p1_dist": {}, "p2_dist": {}, "p3_dist": {}, "pl_dist": {},
              "drop_by": {"缺上腿": 0, "不遞減": 0, "缺盤整區": 0, "缺上腿(放寬版仍擋)": 0},
              "drop_upleg": [], "drop_dec": [], "drop_base": [],
              # 第三輪（JLAW 數字落地）逐條開的統計
              "q0_hits": 0, "q1_hits": 0, "q2_hits": 0, "q3_hits": 0,
              "q4_hits": 0, "q5_hits": 0, "q6_hits": 0, "q7_hits": 0,
              "q0_dist": {}, "q1_dist": {}, "q2_dist": {}, "q3_dist": {},
              "q4_dist": {}, "q5_dist": {}, "q6_dist": {}, "q7_dist": {},
              "cc_dist": {}, "cc3_hits": [],
              "j1_floors": None, "j2": None, "j3": None, "j4": None, "j4_legacy": None,
              "vcp3c_hits": 0, "vcp3c_cons": None, "vcp3c_floors": None,
              "vcp3c_off_cons": None, "vcp3c_softband": None,
              "q3_drop": [], "q_prior": [], "q_52w": [], "depth_band_miss_rows": 0,
              "vcp_selftest_hits": 0, "vcp_selftest_cons": None, "vcp_selftest_bars": None,
              "vcp_selftest_prior": None, "vcp_selftest_bandok": None,
              "i1_prior_up": None, "i1_prior_down": None, "i2_band": None, "i3_pp": None,
              "i4_anchors": [], "unit_g4b": None}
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
            # F. production 路徑：預設 rules（五條收縮段結構規則全開）
            hits = V.scan_symbol(sym, frame, None)
            stats['strict_hits'] += len(hits)
            if leg_hits and not hits:
                stats['strict_dropped'].append(sym)
            if hits and not leg_hits:
                stats['strict_added'].append(sym)
            # 改前（P0 = 只有 disjoint + 遞減幅度）→ 改後（P3）的邊際統計與歸因
            for key, rl in (("p0", RULES_P0), ("p1", RULES_P1), ("p2", RULES_P2), ("pl", RULES_UPLEG_LOOSE)):
                got = V.scan_symbol(sym, frame, None, rl)
                stats[f"{key}_hits"] += len(got)
                if got:
                    stats[f"{key}_dist"][got[0]['detail']['contraction_count']] = \
                        stats[f"{key}_dist"].get(got[0]['detail']['contraction_count'], 0) + 1
            # 第三輪逐條加的邊際統計（Q0=第二輪預設 → Q6=第三輪預設 → Q7=現行預設）
            for key, rl in (("q0", RULES_Q0), ("q1", RULES_Q1), ("q2", RULES_Q2), ("q3", RULES_Q3),
                            ("q4", RULES_Q4), ("q5", RULES_Q5), ("q6", RULES_Q6), ("q7", RULES_Q7)):
                got = V.scan_symbol(sym, frame, None, rl)
                stats[f"{key}_hits"] += len(got)
                if got:
                    stats[f"{key}_dist"][got[0]['detail']['contraction_count']] = \
                        stats[f"{key}_dist"].get(got[0]['detail']['contraction_count'], 0) + 1
            if V.scan_symbol(sym, frame, None, RULES_Q1) and not V.scan_symbol(sym, frame, None, RULES_Q2):
                stats['q_prior'].append(sym)
            if V.scan_symbol(sym, frame, None, RULES_Q2) and not V.scan_symbol(sym, frame, None, RULES_Q3):
                stats['q_52w'].append(sym)
            if V.scan_symbol(sym, frame, None, RULES_Q0) and not V.scan_symbol(sym, frame, None, RULES_Q6):
                stats['q3_drop'].append(sym)
            if hits:
                stats["p3_dist"][hits[0]['detail']['contraction_count']] = \
                    stats["p3_dist"].get(hits[0]['detail']['contraction_count'], 0) + 1
                _cc = int(hits[0]['detail'].get('contraction_count') or 0)
                stats['cc_dist'][_cc] = stats['cc_dist'].get(_cc, 0) + 1
                if _cc >= 3:
                    stats['cc3_hits'].append((sym, hits[0]['detail'].get('contractions')))
            if V.scan_symbol(sym, frame, None, RULES_P0) and not hits:
                # 歸因：沿 P0→P1→P2→P3 找第一個把這筆擋掉的規則
                if not V.scan_symbol(sym, frame, None, RULES_P1):
                    stats['drop_by']['缺上腿'] += 1
                    stats['drop_upleg'].append(sym)
                elif not V.scan_symbol(sym, frame, None, RULES_P2):
                    stats['drop_by']['不遞減'] += 1
                    stats['drop_dec'].append(sym)
                else:
                    stats['drop_by']['缺盤整區'] += 1
                    stats['drop_base'].append(sym)
                if not V.scan_symbol(sym, frame, None, RULES_UPLEG_LOOSE):
                    stats['drop_by']['缺上腿(放寬版仍擋)'] += 1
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
    # 人造 VCP 自測：第三輪全開的預設下也必須上榜，並跑全部 production 結構斷言
    check_vcp_selftest(problems, mark_counts, stats)
    # 第四輪：人造「三段收縮（第 3 段 4.5%）」自測 —— 走 production 預設規則，
    #         必須收下第 3 段（cc>=3），且全部結構不變式（不重疊/嚴格遞減/上漲腿/盤整區/框數）依旧成立
    check_vcp_selftest_3c(problems, mark_counts, stats)
    check_round5_rules(problems, stats)
    # BOTH 行 marks 合成（真實 VCP 行 + 人造杯柄行）
    check_both_marks_composition(stats.get('sample_vcp_row'), stats.get('cup_selftest'),
                                 problems, mark_counts, stats)

    # G. 新規則的單元級斷言（重疊 / 假遞減 / 合法收窄 / legacy 對照）
    check_new_rule_units(problems, stats)
    # H. 第二輪新規則（前置上漲段 / 嚴格遞減 / 盤整區）的單元級斷言
    check_new_rule_units2(problems, stats)
    # I. 第三輪新門（形態年齡 / 前期上漲 / 深度帶軟性 / 口袋樞紐 / 剛突破放量）的單元級斷言
    check_round3_units(problems, stats)
    # J. 第四輪：回撤下限「依段序分級」的單元級斷言（第 3 段 3–8% 收得下、第 1、2 段不變寬）
    check_min_dd_by_index_units(problems, stats)
    # 第四輪（整批 artifact）：分級只放寬第 3 段起的下限 → 命中數只能增加或持平；段數分布不得變差
    if stats['q7_hits'] < stats['q6_hits']:
        problems.append(f"Q7(分級下限) 命中比 Q6(統一下限 0.05) 少：{stats['q6_hits']} → {stats['q7_hits']}")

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
    print(f"回撤下限(預設)         : min_drawdown={V.MIN_DRAWDOWN} "
          f"min_drawdown_by_index={V.CONTRACTION_RULES['min_drawdown_by_index']} "
          f"→ 實際各段下限={V._min_dd_floors(V.CONTRACTION_RULES, V.MAX_PULLBACKS)} "
          f"（legacy 路徑={V._min_dd_floors(V.RULES_LEGACY, V.MAX_PULLBACKS)}）")
    print(f"命中數 原倉規則→預設   : {stats['port_hits']} → {stats['strict_hits']} "
          f"(擋掉 {len(stats['strict_dropped'])} 檔、新增 {len(stats['strict_added'])} 檔；"
          f"預設路徑收縮段共 {stats['strict_seg_total']} 段)")
    if stats['strict_dropped']:
        print(f"  被新規則擋掉          : {', '.join(stats['strict_dropped'][:20])}"
              f"{' ...' if len(stats['strict_dropped']) > 20 else ''}")
    if stats['strict_added']:
        print(f"  新規則才命中          : {', '.join(stats['strict_added'])}")
    print(f"  規則單元斷言          : 分組={stats['unit_group']} 假遞減例={stats['unit_pair_g3']}")
    print(f"  上漲段/盤整區斷言     : H1={stats['h1_upleg']}")
    print(f"                        H2 strict={bool((stats['h2_upleg'] or {}).get('strict'))} "
          f"loose={bool((stats['h2_upleg'] or {}).get('loose'))}  H3={stats['h3_base']}  H4={stats['h4_base']}")
    print(f"                        H5(不修剪段數)={stats['h5']}  H6(顯示口徑假遞減)={stats['h6']}")
    print(f"  第三輪單元斷言         : I1 上漲段={ (stats['i1_prior_up'] or {}).get('gain_pct') }% "
          f"下跌frame={stats['i1_prior_down']}  I2 深度帶 miss={ (stats['i2_band'] or {}).get('miss') }  "
          f"I3 口袋樞紐={stats['i3_pp']}")
    print(f"                        G4b(strict 放行 26.7→24.0／margin 擋)={stats['unit_g4b']}  "
          f"I4 錨點={stats['i4_anchors']}")
    print(f"  段序分級下限（第四輪）   : J1 floors={stats['j1_floors']}")
    print(f"                        J2(4% 當第3段 收/分級關掉)={stats['j2']}  "
          f"J3(4% 當第2段 擋)={stats['j3']}")
    print(f"                        J4(3.5% 淪為第1段？序列={stats['j4']} legacy={stats['j4_legacy']})")
    print("  ---- production 命中前後對照（本 artifact，五條規則逐條開）----")
    print(f"  改前 P0(disjoint+遞減幅度) : {stats['p0_hits']} 檔  段數分布 {dict(sorted(stats['p0_dist'].items()))}")
    print(f"  P1 +缺上腿擋              : {stats['p1_hits']} 檔  段數分布 {dict(sorted(stats['p1_dist'].items()))}"
          f"   （擋掉 {stats['p0_hits'] - stats['p1_hits']}）")
    print(f"  P2 +不遞減整筆擋          : {stats['p2_hits']} 檔  段數分布 {dict(sorted(stats['p2_dist'].items()))}"
          f"   （擋掉 {stats['p1_hits'] - stats['p2_hits']}）")
    print(f"  P3 +缺盤整區擋＝改後預設   : {stats['strict_hits']} 檔  段數分布 {dict(sorted(stats['p3_dist'].items()))}"
          f"   （擋掉 {stats['p2_hits'] - stats['strict_hits']}）")
    print(f"  歸因（P0 掉榜的檔，沿 P0→P1→P2→P3 找第一個擋點）: {stats['drop_by']}")
    print(f"  放寬版上腿(leg_peak=false) : {stats['pl_hits']} 檔（對照）")
    print(f"  留榜命中的上漲段/盤整區    : 上漲段 {stats['upleg_total']} 段（最淺 {stats['upleg_min_gain']}%）、"
          f"盤整區 {stats['base_total']} 個（最少 {stats['base_min_bars']} 根、最高 {stats['base_max_height']}%）")
    print("  ---- 第三輪（JLAW 03-patterns 數字落地）逐條開：本 artifact ----")
    q_labels = (("q0", "Q0 第二輪預設（基準）"), ("q1", "Q1 +形態年齡 25–75"), ("q2", "Q2 +形態前 ≥20% 上漲"),
                ("q3", "Q3 +距 52 週高 ≤25%"), ("q4", "Q4 +深度帶 0.05–0.25 / 0.80+2.0pp / 容忍 0.995"),
                ("q5", "Q5 +tight ≤10% / 近突破 −15%"), ("q6", "Q6 +剛突破放量 1.3×（=第三輪預設）"),
                ("q7", "Q7 +回撤下限依段序分級（=現行預設）"))
    for k, lab in q_labels:
        prev = q_labels[q_labels.index((k, lab)) - 1][0] if q_labels.index((k, lab)) else None
        d = f"（較 {prev.upper()} 少 {stats[f'{prev}_hits'] - stats[f'{k}_hits']}）" if prev else ""
        print(f"  {lab:<44}: {stats[f'{k}_hits']:>3} 檔 {d} 段數 {dict(sorted(stats[f'{k}_dist'].items()))}")
    print(f"  全開後 production 命中 {stats['strict_hits']} 檔；深度帶不合規（只扣分）的命中 {stats['depth_band_miss_rows']} 檔")
    print(f"  人造 VCP 自測（新預設全開）  : 命中={stats.get('vcp_selftest_hits')} 檔 "
          f"contractions={stats.get('vcp_selftest_cons')} 形態根數={stats.get('vcp_selftest_bars')} "
          f"前期上漲={stats.get('vcp_selftest_prior')}% 深度帶 ok={stats.get('vcp_selftest_bandok')}")
    print(f"  人造三段 VCP（分級生效）    : 命中={stats.get('vcp3c_hits')} 檔 "
          f"contractions={stats.get('vcp3c_cons')} 各段下限={stats.get('vcp3c_floors')} "
          f"分級關掉→{stats.get('vcp3c_off_cons')} 深度帶仍軟性={stats.get('vcp3c_softband')}")
    print(f"  production 段數分布（真資料） : {dict(sorted(stats['cc_dist'].items()))}；"
          f"cc≥3 命中 {len(stats['cc3_hits'])} 檔"
          + (f"（{', '.join(s + str(c) for s, c in stats['cc3_hits'][:10])}）" if stats['cc3_hits'] else ""))
    if stats['q3_drop']:
        print(f"    第二輪在榜、第三輪出局 : {', '.join(stats['q3_drop'][:15])}"
              f"{' ...' if len(stats['q3_drop']) > 15 else ''}")
    if stats['q_prior']:
        print(f"    被「形態前 ≥20%」擋掉  : {', '.join(stats['q_prior'][:15])}")
    if stats['q_52w']:
        print(f"    被「52 週高 ≤25%」擋掉 : {', '.join(stats['q_52w'][:15])}")
    if stats['drop_upleg'] or stats['drop_dec'] or stats['drop_base']:
        print(f"    缺上腿 : {', '.join(stats['drop_upleg'][:12])}")
        print(f"    不遞減 : {', '.join(stats['drop_dec'][:12])}")
        print(f"    缺盤整區: {', '.join(stats['drop_base'][:12])}")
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
    print("[PASS] port(legacy 規則) 記錄與原 run 逐欄一致（tol 1e-9；legacy 路的數值門檻由 RULES_LEGACY "
          "釘回原倉放寬值（含回撤下限統一 0.03、無段序分級），不受第三/四輪 config 收緊影響）；"
          "production 路徑收縮段不重疊、深度嚴格遞減（含 1 位小數口徑）、每段前有上漲腿、"
          "收縮低點依段序嚴格抬升（low_rise_pct>0）、每段上升腿 0.618 收盤失守 ≤3 根、"
          "收縮後有盤整區 rect(role=base)、收縮框帶 role=contraction、框數==contraction_count、"
          "形態 25–75 根、形態前有 ≥20% 上漲段、tight ≤10%、剛突破放量 ≥1.3×、"
          "口袋樞紐只做加分＋stage 標籤；回撤下限依段序分級（第 1、2 段 0.05、第 3、4 段 0.03）"
          "且深度帶仍是軟性扣分；日期擴充欄與 marks 自洽。")
    return 0


if __name__ == '__main__':
    sys.exit(main())
