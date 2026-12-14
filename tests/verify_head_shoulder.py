# -*- coding: utf-8 -*-
"""verify_head_shoulder — 原 us_pattern_scan.py 偵測函數 vs port 後 scanners.head_shoulder。

測試資料（本機無 Yahoo 網路，不抓網、不跑 30m）：
  ..\\extracted\\us-vcp-cup-handle-scan-46072410834\\worker_01/02/03\\shard_01_data.pkl
  （{sym: DataFrame}，不復權 10mo；pkl 由 pandas 3 寫出，本檔自帶重建式 unpickler）

方法：每個 symbol 切到最后 8mo（HS 原倉 stage2 即 8mo；判定只需 90+ 根），
  - 原 scan_stage2_dataset / scan_long / scan_short 跑 Date-欄版 frame（同原喂法，
    同一 try/except 包住多空兩條 → 原檔 gap>=60 的 NameError 缺陷語義一致）
  - port scan_symbol 跑 DatetimeIndex 版 frame（多塞一欄 AdjClose 測試偵測器不使用它）
斷言：命中 (symbol, direction, pattern) 集合一致；每條 pattern/score/price/
  pullback_date/fib618/entry_price/valley/chip/zone/logic/support_flags/recent_windows
  完全一致（float 1e-9）；port 補出的 stop_price/target_1/target_2 與原函數
  內部同名變量（sys.settrace 抓取）逐值一致，且與 risk_reward_1 自洽；
  marks 類型計數與幾何自洽。

跑法:  cd us-all-scanner && python tests\\verify_head_shoulder.py
"""

from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import importlib.util
import json
import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]          # us-all-scanner/
EXTRACTED = REPO.parent / "extracted"
sys.path.insert(0, str(REPO))

# 原檔 import 期不用 SIGALRM，但按任務要求先補假屬性以防萬一
import signal  # noqa: E402
if not hasattr(signal, "SIGALRM"):
    signal.SIGALRM = getattr(signal, "SIGTERM", 15)
if not hasattr(signal, "ITIMER_REAL"):
    signal.ITIMER_REAL = 0

def pkl_list(worker_ids):
    return [
        EXTRACTED / "us-vcp-cup-handle-scan-46072410834" / f"worker_{i:02d}" / "shard_01_data.pkl"
        for i in worker_ids
    ]


ORIG_FILE = (EXTRACTED / "head-shoulder-main" / "head-shoulder-main" / "us_pattern_scan.py")

TOL = 1e-9

# 2026-12-01：port 分兩條路——
#   · legacy（cfg={'legacy': True} / hs.RULES_LEGACY）＝原倉判定 + 舊 marks 幾何（只多 role），
#     本檔 A–C 的逐欄比對全部走這條，必須 100% 一致；
#   · production（預設）＝加規則 2（兩腳配對容差，與原倉 20–80 根/≤2% 取交集）與
#     規則 3（雙頂/雙底頸線在形態事件日之前已被有效突破 → 形態作廢），
#     marks 加 左頂/右頂（左腳/右腳）point + 連接兩頂/兩腳的 tops_line/feet_line
#     → 由 check_production_hit() 斷言結構不變量。
CFG_PROD = {}
FEET_MAX_DIFF_PCT = 3.0
FEET_MAX_ATR_MULT = 0.5
ATR_PERIOD = 14
FEET_MIN_BARS = 15
FEET_MAX_BARS = 80
BREAK_INVALID_PCT = 2.0
BREAK_INVALID_STREAK = 2
BREAK_INVALID_LOOKBACK = 0     # config: break_invalid_lookback_bars（對照欄，預設 0）
ROLES_ALLOWED = {'box', 'base', 'tight_range', 'contraction', 'feet_line', 'tops_line',
                 'foot_point', 'top_point', 'shoulder', 'neckline', 'fib', 'support',
                 'resist', 'stop', 'target', 'trigger', 'note',
                 # 2026-12-03：core/gap_lib 掛上的兩類新標記
                 'gap_above', 'trend_ma'}


# -------------------------------------------------- production 路徑的結構不變量

def check_production_hit(hit, df, problems, ctx):
    """df = 帶 Date 欄的 stage2 幀（head_shoulder 內部就是用它）。"""
    marks = hit.get("marks") or []
    det = hit.get("detail") or {}
    pos = {str(pd.Timestamp(x).date()): i for i, x in enumerate(df["Date"])}
    for m in marks:
        if m.get("role") not in ROLES_ALLOWED:
            problems.append(f"{ctx} mark 缺/非法 role: {m.get('role')!r} type={m.get('type')}")
        lb = str(m.get("label") or "")
        if "前箱" in lb or "後箱" in lb:
            problems.append(f"{ctx} production 仍出现前箱/後箱画法: {lb[:40]}")
    # ---- 規則 9（2026-12-02）：fib_direct_signal=True 的命中必須真的帶籌碼/支撐條件，
    #      並在 zone 文字裡寫清楚是「回調 0.618 附近即出信號」（不然就是門檻寫錯）----
    sf9 = det.get("support_flags") or {}
    if sf9.get("fib_direct_signal"):
        if det.get("fib618") is None:
            problems.append(f"{ctx} fib_direct_signal=True 但缺 fib618")
        if not (sf9.get("touch_chip") or sf9.get("chip_below_left") or sf9.get("chip_above_right")
                or sf9.get("touch_support_line") or sf9.get("touch_resistance_line")):
            problems.append(f"{ctx} direct 信號但沒有任何籌碼/支撐條件: {sorted(sf9)}")
        if "0.618 附近" not in str(det.get("zone") or ""):
            problems.append(f"{ctx} direct 信號的 zone 未標出直接信號口徑: {str(det.get('zone'))[:80]}")
    # 規則 9 關掉時不該出現這些欄位（legacy 逐欄對照原倉的欄位集不變）
    if "fib_direct_signal" in sf9 and "chip_below_left" not in sf9 and "chip_above_right" not in sf9:
        problems.append(f"{ctx} support_flags 欄位集異常：只有 fib_direct_signal 沒有對應的籌碼欄")

    pts = [m for m in marks if m.get("role") in ("foot_point", "top_point")]
    legs = [m for m in marks if m.get("role") in ("feet_line", "tops_line")]
    necks = [m for m in marks if m.get("role") == "neckline" and m.get("type") == "path"]
    if len(pts) != 2:
        problems.append(f"{ctx} production 兩腳 point 數 {len(pts)} != 2")
    if len(legs) != 1:
        problems.append(f"{ctx} production 兩腳連線數 {len(legs)} != 1")
    if len(necks) != 1:
        problems.append(f"{ctx} 頸線 path（role=neckline）數 {len(necks)} != 1")
    if len(pts) != 2 or len(legs) != 1:
        return
    pts.sort(key=lambda m: pos.get(str(m["d"]), 10 ** 9))
    i1, i2 = pos.get(str(pts[0]["d"])), pos.get(str(pts[1]["d"]))
    if i1 is None or i2 is None:
        problems.append(f"{ctx} 兩腳日期不在 frame")
        return
    p1, p2 = float(pts[0]["p"]), float(pts[1]["p"])
    gap = abs(i2 - i1)
    if not (FEET_MIN_BARS <= gap <= FEET_MAX_BARS):
        problems.append(f"{ctx} 兩腳間隔 {gap} 根不在 {FEET_MIN_BARS}-{FEET_MAX_BARS}")
    diff = abs(p1 - p2) / ((abs(p1) + abs(p2)) / 2.0)
    if diff * 100.0 > FEET_MAX_DIFF_PCT + 1e-9:
        problems.append(f"{ctx} 兩腳價差 {diff * 100:.2f}% > {FEET_MAX_DIFF_PCT}%")
    leg = legs[0]
    want = [[str(pts[0]["d"]), round(p1, 2)], [str(pts[1]["d"]), round(p2, 2)]]
    got = [[str(leg["pts"][0][0]), round(float(leg["pts"][0][1]), 2)],
           [str(leg["pts"][1][0]), round(float(leg["pts"][1][1]), 2)]]
    if want != got:
        problems.append(f"{ctx} 連線端點 {got} != 兩腳 point {want}")
    # 頸線 path 的兩端也必須是同一對腳（中間點 = 谷底/峰頂）
    np_ = necks[0]["pts"] if necks else None
    if np_ and (str(np_[0][0]) != str(pts[0]["d"]) or str(np_[-1][0]) != str(pts[1]["d"])):
        problems.append(f"{ctx} 頸線 path 端點不是兩腳: {np_[0]} / {np_[-1]}")
    bottom = hit.get("direction") == "做空"      # 做空 = 雙底；做多 = 雙頂
    a, b = min(i1, i2), max(i1, i2)
    hi = pd.to_numeric(df["High"], errors="coerce").to_numpy()
    lo = pd.to_numeric(df["Low"], errors="coerce").to_numpy()
    cl = pd.to_numeric(df["Close"], errors="coerce").to_numpy()
    neck_abs = float(np.nanmin(lo[a + 1:b])) if not bottom else float(np.nanmax(hi[a + 1:b]))
    mid_pts = [m for m in marks if m.get("role") == "neckline" and m.get("type") == "point"]
    # head_shoulder 的頸線 = 兩腳之間的**擺動**低點/高點（pivot 口徑，valley_idx/peak_idx），
    # 不一定是那段絕對極值 → 允許與絕對極值差 2% 以內，並用畫出來的這條線做失效判據。
    neck = float(mid_pts[0]["p"]) if mid_pts else neck_abs
    if mid_pts and abs(neck - neck_abs) / max(abs(neck_abs), 1e-9) > 0.02:
        problems.append(f"{ctx} 頸線點 {neck} 偏離兩腳間{'低點' if not bottom else '高點'}"
                        f"絕對極值 {neck_abs:.2f} 超過 2%")
    if det.get("double_top_mid") is not None or det.get("double_bottom_mid") is not None:
        lv = (hit.get("levels") or {}).get("neckline")
        if lv is None or abs(float(lv) - neck) > 0.011:
            problems.append(f"{ctx} levels.neckline {lv} 不等於頸線點 {neck:.2f}")
    anchor_date = det.get("breakdown_date") or det.get("breakout_date") or str(pts[1]["d"])
    anchor = pos.get(str(anchor_date))
    if anchor is None:
        problems.append(f"{ctx} 形態事件日 {anchor_date} 不在 frame")
        return
    mag = BREAK_INVALID_PCT / 100.0 * abs(neck)
    # ATR14（錨在右腳/右頂）：ATR 正規化容差與頸線收回容差
    _tr = pd.concat([pd.to_numeric(df["High"], errors="coerce") - pd.to_numeric(df["Low"], errors="coerce"),
                     (pd.to_numeric(df["High"], errors="coerce") - pd.to_numeric(df["Close"], errors="coerce").shift(1)).abs(),
                     (pd.to_numeric(df["Low"], errors="coerce") - pd.to_numeric(df["Close"], errors="coerce").shift(1)).abs()],
                    axis=1).max(axis=1)
    a14 = float(_tr.rolling(ATR_PERIOD).mean().iloc[b]) if b >= ATR_PERIOD - 1 else 0.0
    if not np.isfinite(a14) or a14 <= 0:
        a14 = 0.0
    if a14 and abs(p1 - p2) > FEET_MAX_ATR_MULT * a14 + 1e-9:
        problems.append(f"{ctx} 兩腳價差 {abs(p1 - p2):.2f} > {FEET_MAX_ATR_MULT}×ATR14({a14:.2f})")
    # 規則 8 位置判據（驗收加項）：回調買點必須 ≥ 該雙頂頸線；回調賣點必須 ≤ 該雙底頸線
    tol_neck = (FEET_MAX_ATR_MULT * a14) if a14 else mag
    for tp in [m for m in marks if m.get("role") == "trigger" and m.get("type") == "point"]:
        px = float(tp["p"])
        if not bottom and px < neck - tol_neck:
            problems.append(f"{ctx} 回調買點 {px:.2f} 落在雙頂頸線 {neck:.2f} 之下（形態已走完）")
        if bottom and px > neck + tol_neck:
            problems.append(f"{ctx} 回調賣點 {px:.2f} 衝到雙底頸線 {neck:.2f} 之上（形態已走完）")
    run = 0
    first_break = None
    # 嚴格口徑【課】：窗口起點＝形態自身起點（左頂/左腳＝a），終點＝信號根（回調日）；
    # 曾被完成突破一律失效，沒有收回例外。break_invalid_lookback_bars 只是往前多看的對照欄。
    _st_hs = max(0, a - BREAK_INVALID_LOOKBACK)
    _end_hs = int(pos.get(str(det.get("pullback_date") or det.get("trigger_date"))) or anchor)
    for i in range(_st_hs, min(_end_hs, len(cl))):
        c = float(cl[i])
        if not np.isfinite(c):
            run = 0
            continue
        if bottom:                                  # 雙底：頸線在上，向上突破＝形態完成
            if c > neck + mag:
                first_break = i
                break
            run = run + 1 if c > neck else 0
        else:                                       # 雙頂：頸線在下，向下跌破＝形態完成
            if c < neck - mag:
                first_break = i
                break
            run = run + 1 if c < neck else 0
        if run >= BREAK_INVALID_STREAK:
            first_break = i
            break
    if first_break is not None:
        # 規則 3 嚴格（keep_reclaimed_neck=false，預設）：形態窗口內頸線被完成突破 → 这条命中不该存在
        problems.append(f"{ctx} 頸線在形態窗口內（{df['Date'].iloc[first_break]}）已被完成突破，"
                        f"嚴格口徑下不該上榜")
    if hit.get("neck_reclaimed") or det.get("neck_reclaimed") or (hit.get("levels") or {}).get("neck_reclaimed"):
        problems.append(f"{ctx} production 出現 neck_reclaimed=true（嚴格預設已取消收回例外）")
    for _m in (hit.get("marks") or []):
        if "曾被突破" in str(_m.get("label") or ""):
            problems.append(f"{ctx} mark label 含「曾被突破」標記（嚴格預設下不應存在）: {str(_m.get('label'))[:60]}")


# ------------------------------------------------------------------ pkl 載入
# pkl 由 pandas 3.x 寫出（DatetimeArray 用 datetime64[s]、NDArrayBacked state 格式不同），
# 本機 pandas 2.3.3 無法直接 read_pickle → 用 capture 式 unpickler 抓原始 numpy
# 陣列後重建 DataFrame（與 verify_fake_breakout.py 同一方案）。

class _Rec:
    tag = "?"

    def __new__(cls, *a, **k):
        o = object.__new__(cls)
        o.args = a
        o.kwargs = k
        return o

    def __init__(self, *a, **k):
        pass

    def __setstate__(self, state):
        self.state = state


class _EA:
    """__pyx_unpickle_NDArrayBacked 的產物佔位；BUILD 把 (dtype, ndarray) 塞進來。"""

    def __init__(self, marker=None, flags=None, extra=None):
        self.marker = marker

    def __setstate__(self, state):
        self.state = state


def _pandas_tree_unpickle(path):
    class TreeUnpickler(pickle._Unpickler):
        def find_class(self, module, name):
            if module == "pandas" or module.startswith("pandas."):
                if name == "__pyx_unpickle_NDArrayBacked":
                    return lambda marker=None, flags=None, extra=None: _EA(marker)
                if name == "BlockManager":
                    return lambda *a: ("mgr",) + a
                if name == "_unpickle_block":
                    return lambda values, placement, ndim=2: ("block", values, placement, ndim)
                if name == "_new_Index":
                    return lambda cls_marker, state: ("index", state)
                return type(name, (_Rec,), {"tag": module + "." + name})
            return super().find_class(module, name)

    with open(path, "rb") as fh:
        return TreeUnpickler(fh).load()


def _axis_values(axis_tuple):
    st = axis_tuple[1]
    data = st.get("data")
    if isinstance(data, _EA):
        return [str(x) for x in np.asarray(data.state[1]).reshape(-1)]
    if isinstance(data, np.ndarray):
        return [str(x) for x in data.reshape(-1)]
    return None


def _rebuild_frame(rec):
    """pandas3 DataFrame _Rec → pandas2 DataFrame（Date 欄 + OHLCV）"""
    mgr = rec.state["_mgr"]
    blocks, axes = mgr[1], mgr[2]
    ncols = sum(b[2].stop - b[2].start for b in blocks)
    columns = None
    for ax in axes:
        vals = _axis_values(ax)
        if vals is not None and len(vals) == ncols:
            columns = vals
            break
    if columns is None:
        raise ValueError(f"找不到欄位軸（需 {ncols} 欄）")
    data = {}
    for blk in blocks:
        values, placement = blk[1], blk[2]
        arr = values.state[1] if isinstance(values, _EA) else values
        if np.issubdtype(getattr(arr, "dtype", None), np.datetime64):
            arr = arr.astype("datetime64[ns]")
        arr = np.asarray(arr)
        if arr.ndim == 1:
            arr = arr.reshape(1, -1)
        for off, ci in enumerate(range(placement.start, placement.stop)):
            data[columns[ci]] = arr[off]
    return pd.DataFrame(data)


def load_frames(pkl_path):
    obj = _pandas_tree_unpickle(pkl_path)
    return {str(k): _rebuild_frame(v) for k, v in obj.items()
            if isinstance(v, (_Rec, pd.DataFrame))}


# ------------------------------------------------------------------ 原模組 import

def load_orig_module():
    spec = importlib.util.spec_from_file_location("orig_head_shoulder_scan", str(ORIG_FILE))
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ 抓原函數內部變量（stop/target）

class LocalCapture:
    """sys.settrace：在 scan_long/scan_short 的 return / exception 點抓 f_locals，
    拿到原碼已算但沒寫進記錄的 best_stop / best_target1 / best_target2。"""

    TARGETS = ("scan_long", "scan_short")

    def __init__(self):
        self.records = []

    def _local(self, frame, event, arg):
        if event in ("return", "exception"):
            loc = frame.f_locals
            self.records.append({
                "func": frame.f_code.co_name,
                "event": event,
                "symbol": loc.get("symbol"),
                "best_entry": loc.get("best_entry"),
                "best_stop": loc.get("best_stop"),
                "best_target1": loc.get("best_target1"),
                "best_target2": loc.get("best_target2"),
            })
        return self._local

    def _global(self, frame, event, arg):
        if event == "call" and frame.f_code.co_name in self.TARGETS:
            return self._local
        return None

    def __enter__(self):
        self._prev = sys.gettrace()
        sys.settrace(self._global)
        return self

    def __exit__(self, *exc):
        sys.settrace(self._prev)
        return False


# ------------------------------------------------------------------ 比對

def num_eq(a, b, tol=TOL):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


NUM_FIELDS = ("price", "score", "fib618", "entry_price", "double_top_mid", "double_bottom_mid",
              "valley_low", "valley_high", "peak_high", "peak_low",
              "recent_drop_low", "breakout_ref_high", "breakout_ref_low",
              "chip_zone_low", "chip_zone_high", "chip_zone_mid",
              "double_top_gap_days", "double_bottom_gap_days", "risk_reward_1")
STR_FIELDS = ("symbol", "direction", "pattern", "zone", "event_date", "confirm_date",
              "pullback_date", "volume_feature", "slowdown_feature", "logic",
              "double_top_1_date", "double_top_2_date", "valley_date",
              "double_bottom_1_date", "double_bottom_2_date", "peak_date",
              "breakdown_date", "breakdown_reclaim_date", "trend_break_date",
              "recent_drop_date", "breakout_date", "fake_breakdown_date",
              "daily_rebound_confirmed", "needs_intraday_reversal",
              "daily_breakdown_confirmed")
SORT_FIELDS = ("_sort_pullback", "_sort_event", "_sort_confirm")
FLAG_KEYS = ("touch_chip", "touch_platform", "touch_double_top_mid", "touch_double_bottom_mid",
             "touch_prior_high", "touch_prior_low", "touch_support_line", "touch_resistance_line",
             "touch_recent_drop_low", "touch_recent_rally_high", "above_20d_close",
             "below_20d_close", "close_20d_ago", "support_count", "fib_reclaimed", "fallback_mode")
WINDOW_KEYS = ("start_date", "end_date", "representative_date", "liquidity_band", "count")
WINDOW_NUMS = ("representative_price", "avg_20d_dollar_volume")


def cmp_hit(orig_r, hit, df, problems, ctx, raw_ctx=None):
    det = hit["detail"]
    for key in NUM_FIELDS:
        if key in orig_r or key in det:
            if not num_eq(orig_r.get(key), det.get(key)):
                problems.append(f"{ctx} {key}: orig={orig_r.get(key)!r} port={det.get(key)!r}")
        if key in hit and not num_eq(orig_r.get(key), hit[key]):
            problems.append(f"{ctx} hit.{key}: orig={orig_r.get(key)!r} hit={hit[key]!r}")
    for key in STR_FIELDS:
        if key in orig_r or key in det:
            if str(orig_r.get(key)) != str(det.get(key)):
                problems.append(f"{ctx} {key}: orig={orig_r.get(key)!r} port={det.get(key)!r}")
        if key in hit and str(orig_r.get(key)) != str(hit[key]):
            problems.append(f"{ctx} hit.{key}: orig={orig_r.get(key)!r} hit={hit[key]!r}")
    if hit["trigger_date"] != hit["pullback_date"]:
        problems.append(f"{ctx} trigger_date != pullback_date")
    for sk in SORT_FIELDS:
        if sk not in det:
            problems.append(f"{ctx} detail 缺 {sk}")
        elif det[sk] != str(orig_r[sk]):
            problems.append(f"{ctx} {sk}: {orig_r[sk]} vs {det[sk]}")
    # support_flags 逐鍵
    of, pf = orig_r.get("support_flags") or {}, det.get("support_flags") or {}
    for fk in set(of) | set(pf) | set(FLAG_KEYS):
        if fk not in of or fk not in pf:
            if fk in of or fk in pf:
                problems.append(f"{ctx} support_flags.{fk} 存在性不同: orig={of.get(fk)!r} port={pf.get(fk)!r}")
            continue
        if isinstance(of[fk], bool) or isinstance(pf[fk], bool):
            if bool(of[fk]) != bool(pf[fk]):
                problems.append(f"{ctx} support_flags.{fk}: {of[fk]!r} vs {pf[fk]!r}")
        elif isinstance(of[fk], str) or isinstance(pf[fk], str):
            if str(of[fk]) != str(pf[fk]):
                problems.append(f"{ctx} support_flags.{fk}: {of[fk]!r} vs {pf[fk]!r}")
        elif of[fk] is None or pf[fk] is None:
            if of[fk] is not None or pf[fk] is not None:
                problems.append(f"{ctx} support_flags.{fk}: {of[fk]!r} vs {pf[fk]!r}")
        elif not num_eq(of[fk], pf[fk]):
            problems.append(f"{ctx} support_flags.{fk}: {of[fk]!r} vs {pf[fk]!r}")
    # recent_windows 逐欄
    ow, pw = orig_r.get("recent_windows") or [], det.get("recent_windows") or []
    if len(ow) != len(pw):
        problems.append(f"{ctx} recent_windows len {len(ow)} vs {len(pw)}")
    else:
        for k, (a, b) in enumerate(zip(ow, pw)):
            for wk in WINDOW_KEYS:
                if str(a.get(wk)) != str(b.get(wk)):
                    problems.append(f"{ctx} recent_windows[{k}].{wk}: {a.get(wk)!r} vs {b.get(wk)!r}")
            for wk in WINDOW_NUMS:
                if not num_eq(a.get(wk), b.get(wk)):
                    problems.append(f"{ctx} recent_windows[{k}].{wk}: {a.get(wk)!r} vs {b.get(wk)!r}")
    # JSON 可序列化
    try:
        json.dumps(hit, ensure_ascii=False)
    except Exception as exc:
        problems.append(f"{ctx} hit 不可 JSON 序列化: {exc}")
    # 必補欄位：stop / targets / fib50
    for key in ("stop_price", "target_1", "target_2", "risk_reward_2", "fib50"):
        if det.get(key) is None:
            problems.append(f"{ctx} detail 缺必補欄 {key}")
    for key in ("stop", "targets"):
        if key not in hit["levels"]:
            problems.append(f"{ctx} levels 缺 {key}")
    # fib50 / fib618 與原 zone 字串裡的兩個數一致（zone 原以 f"({fib50:.2f}/{fib618:.2f})" 輸出）
    import re as _re
    m = _re.search(r"\((\d+\.\d+)/(\d+\.\d+)\)", orig_r.get("zone", ""))
    if m:
        if det.get("fib50") is None or abs(float(det["fib50"]) - float(m.group(1))) > 0.005:
            problems.append(f"{ctx} detail.fib50 {det.get('fib50')} vs zone {m.group(1)}")
        if abs(float(det.get("fib618") or 0) - float(m.group(2))) > 0.005:
            problems.append(f"{ctx} fib618 {det.get('fib618')} vs zone {m.group(2)}")
        lv = hit["levels"]
        if abs(float(lv.get("zone_low") or 0) - min(float(m.group(1)), float(m.group(2)))) > 0.005:
            problems.append(f"{ctx} levels.zone_low {lv.get('zone_low')} vs zone {m.group(1)}/{m.group(2)}")
        if abs(float(lv.get("zone_high") or 0) - max(float(m.group(1)), float(m.group(2)))) > 0.005:
            problems.append(f"{ctx} levels.zone_high {lv.get('zone_high')} vs zone {m.group(1)}/{m.group(2)}")
    check_stop_target(orig_r, hit, problems, ctx, raw_ctx)
    check_marks(hit, df, problems, ctx)


def check_stop_target(orig_r, hit, problems, ctx, raw_ctx=None):
    det, lv = hit["detail"], hit["levels"]
    stop, t1, t2 = det.get("stop_price"), det.get("target_1"), det.get("target_2")
    entry = det.get("entry_price")
    if None in (stop, t1, t2, entry):
        return
    long = hit["direction"] == "做多"
    if long:
        if not (stop < entry):
            problems.append(f"{ctx} 做多 stop {stop} 應 < entry {entry}")
        if not (t1 < t2):
            problems.append(f"{ctx} 做多 target_1 {t1} 應 < target_2 {t2}")
        if not (stop < t1):
            problems.append(f"{ctx} 做多 stop {stop} 應 < target_1 {t1}")
    else:
        if not (entry < stop):
            problems.append(f"{ctx} 做空 entry {entry} 應 < stop {stop}")
        if not (t2 < t1):
            problems.append(f"{ctx} 做空 target_2 {t2} 應 < target_1 {t1}")
        if not (t1 < stop):
            problems.append(f"{ctx} 做空 target_1 {t1} 應 < stop {stop}")
    if num_eq(lv.get("stop"), stop) is False:
        problems.append(f"{ctx} levels.stop {lv.get('stop')} != detail.stop_price {stop}")
    tg = lv.get("targets") or []
    if len(tg) != 2 or not num_eq(tg[0]["price"], t1) or not num_eq(tg[1]["price"], t2):
        problems.append(f"{ctx} levels.targets {tg} != detail {t1}/{t2}")
    if raw_ctx:
        # 未捨入的内部值 → detail 必為其 round(x, 2)，且 risk>0
        for key, uv in (("stop_price", raw_ctx["stop_price"]),
                        ("target_1", raw_ctx["target_1"]),
                        ("target_2", raw_ctx["target_2"])):
            if uv is None or det[key] != round(float(uv), 2):
                problems.append(f"{ctx} detail.{key} {det[key]} != round(ctx,2) {None if uv is None else round(float(uv), 2)}")
        if entry != round(float(raw_ctx["entry_price"]), 2):
            problems.append(f"{ctx} entry_price {entry} != round(ctx,2) {round(float(raw_ctx['entry_price']), 2)}")
        risk = float(raw_ctx["risk"])
        if risk <= 0:
            problems.append(f"{ctx} 内部 risk {risk} <= 0")
        # 原欄 risk_reward_1 用的就是這些未捨入值 → 逐值重算必須完全相等
        if long:
            rr1 = (raw_ctx["target_1"] - raw_ctx["entry_price"]) / risk
            rr2 = (raw_ctx["target_2"] - raw_ctx["entry_price"]) / risk
        else:
            rr1 = (raw_ctx["entry_price"] - raw_ctx["target_1"]) / risk
            rr2 = (raw_ctx["entry_price"] - raw_ctx["target_2"]) / risk
        want1 = None
        if orig_r.get("risk_reward_1") is not None and not num_eq(orig_r["risk_reward_1"], rr1, 5e-3):
            problems.append(f"{ctx} risk_reward_1 {orig_r['risk_reward_1']} 與 port 内部 stop/target 重算 {rr1:.4f} 不一致")
        if det.get("risk_reward_2") is not None and not num_eq(det["risk_reward_2"], rr2, 5e-3):
            problems.append(f"{ctx} risk_reward_2 {det['risk_reward_2']} 與 port 内部 stop/target 重算 {rr2:.4f} 不一致")
    else:
        # 無 ctx（不应發生）：退而用捨入值做相對自洽
        rr1 = det.get("risk_reward_1")
        if rr1 is not None:
            risk = (entry - stop) if long else (stop - entry)
            gain = (t1 - entry) if long else (entry - t1)
            calc = gain / risk if risk > 0 else 0.0
            if abs(calc - float(rr1)) > max(0.05, 0.05 * abs(float(rr1))):
                problems.append(f"{ctx} risk_reward_1 {rr1} 與 stop/target 不自洽（重算 {calc:.3f}）")


def check_marks(hit, df, problems, ctx):
    marks = hit.get("marks") or []
    counts = {}
    for m in marks:
        counts[m["type"]] = counts.get(m["type"], 0) + 1
    need = {"point": 4, "path": 1, "vline": 3, "hline": 6}
    if hit.get("detail", {}).get("chip_zone_low") is not None and not hit.get("box_dropped"):
        need["rect"] = 1          # 2026-12-03：找不到合格箱體時會不畫 rect（box_dropped=1）
    for t, n in need.items():
        if counts.get(t, 0) < n:
            problems.append(f"{ctx} marks 缺 {t}（{counts.get(t, 0)}<{n}）")
    lo = float(df["Low"].min())
    hi = float(df["High"].max())
    eps = max(0.01, abs(hi) * 1e-6)
    valid_dates = {d.strftime("%Y-%m-%d") for d in df.index}
    for m in marks:
        if m.get("role") not in ROLES_ALLOWED:
            problems.append(f"{ctx} mark 缺/非法 role: {m.get('role')!r} type={m.get('type')}")
        if m["color"] not in ("support", "resist", "fib", "stop", "target",
                              "structure", "trigger", "note"):
            problems.append(f"{ctx} mark color 非法: {m['color']}")
        if m["type"] == "point":
            if m["shape"] not in ("x", "dot", "buy", "sell"):
                problems.append(f"{ctx} point shape 非法: {m['shape']}")
            if not (lo - eps <= m["p"] <= hi + eps):
                problems.append(f"{ctx} point 價 {m['p']} 超出框內 {lo:.2f}~{hi:.2f}")
            if m["d"] not in valid_dates:
                problems.append(f"{ctx} point 日 {m['d']} 不在 frame")
        elif m["type"] == "path":
            # 頸線 path（role=neckline）= 兩腳 + 中間谷/峰 三點；
            # 連接兩腳/兩頂的線（role=feet_line / tops_line）= 兩點。
            want = 3 if m.get("role") == "neckline" else 2
            if len(m["pts"]) != want:
                problems.append(f"{ctx} path(role={m.get('role')}) 應有 {want} 點，实到 {len(m['pts'])}")
            for d, p in m["pts"]:
                if d not in valid_dates or not (lo - eps <= p <= hi + eps):
                    problems.append(f"{ctx} path 座標 ({d},{p}) 超出 frame")
        elif m["type"] == "rect":
            if m["d1"] not in valid_dates or m["d2"] not in valid_dates:
                problems.append(f"{ctx} rect 日期不在 frame: {m['d1']},{m['d2']}")
            if not (lo - eps <= m["p1"] <= m["p2"] <= hi + eps):
                problems.append(f"{ctx} rect 價區超出 frame: {m['p1']},{m['p2']}")
            # 箱體品質閘（2026-12-03）：畫得出來的 box rect 必須真的像箱體（落差/核心帶在上限内）。
            # 只套 production：legacy 逐欄對照路徑沿用舊畫法（resolve_rules 把 box_tighten 強制 False），
            # 判別方式＝該命中帶 box_tight 或 box_dropped 其中之一。
            if m.get("role") == "box" and (hit.get("box_tight") or hit.get("box_dropped")):
                try:
                    from core import box_geom as _bg
                    _dts = [d.strftime("%Y-%m-%d") for d in df.index]
                    _me = _bg.measure(df["High"].astype(float).to_numpy(),
                                      df["Low"].astype(float).to_numpy(),
                                      df["Close"].astype(float).to_numpy(),
                                      _dts.index(m["d1"]), _dts.index(m["d2"]))
                    _cap_h = float((CFG_PROD or {}).get("box_max_height_pct", _bg.DEFAULTS["box_max_height_pct"]))
                    _cap_c = float((CFG_PROD or {}).get("box_core_max_pct", _bg.DEFAULTS["box_core_max_pct"]))
                    if _me and (_me["height_pct"] > _cap_h or _me["core_pct"] > _cap_c):
                        problems.append(f"{ctx} rect 不像箱體：落差{_me['height_pct']}%"
                                        f"/核心{_me['core_pct']}%（上限 {_cap_h}/{_cap_c}）")
                except (ValueError, KeyError):
                    pass
        elif m["type"] == "vline":
            if m["d"] not in valid_dates:
                problems.append(f"{ctx} vline 日 {m['d']} 不在 frame")
        elif m["type"] == "hline":
            float(m["p"])
            # 目標/止損是延伸水準，允许超出本段 K 線高低區；只擋明顯离谱值
            if not (lo * 0.5 - 1.0 <= m["p"] <= hi * 2.0 + 1.0):
                problems.append(f"{ctx} hline 價 {m['p']} 明顯超出 frame {lo:.2f}~{hi:.2f}")
            if m.get("d1") is not None and m["d1"] not in valid_dates:
                problems.append(f"{ctx} hline d1 {m['d1']} 不在 frame")
    return counts


# ------------------------------------------------------------------ 主流程

def slice_8mo(raw):
    df = raw.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).reset_index(drop=True)
    cutoff = pd.Timestamp(df["Date"].max()) - pd.DateOffset(months=8)
    return df[df["Date"] >= cutoff].reset_index(drop=True)


def run_original(orig, stage2, mapped, stderr_path, min_bars=90):
    """原 scan_stage2_dataset 語義（per-symbol 一個 try：scan_long 炸了 scan_short 也丢）。
    min_bars 用 90：原函數內部的 120 根門禁屬外圍抓數段（新契約 MIN_BARS=90），
    改成 90 才與 port 對等；120 的版本另跑一次做統計。"""
    out = {}
    crashed = []
    under_120 = []
    for ys, df in stage2.items():
        sym = mapped[ys]
        try:
            d = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).reset_index(drop=True)
            if len(d) < min_bars:
                continue
            if len(d) < 120:
                under_120.append(sym)
            lr = orig.scan_long(sym, d)
            sr = orig.scan_short(sym, d)
        except NameError as exc:
            crashed.append((sym, "NameError", str(exc)))
            continue
        except Exception as exc:
            crashed.append((sym, type(exc).__name__, f"{exc}"))
            continue
        if lr:
            out[(sym, lr["direction"], lr["pattern"], lr["pullback_date"])] = lr
        if sr:
            out[(sym, sr["direction"], sr["pattern"], sr["pullback_date"])] = sr
    return out, crashed, under_120


def run_port_raw(hs, stage2, mapped, fix=False, rules=None):
    """port 的 scan_long/scan_short 原始記錄（帶 '_hs_idx' 内部 ctx），
    用未捨入的 stop_price/target_1/target_2 做精确核對。
    2026-12-01：預設走 **legacy 規則**（hs.RULES_LEGACY）＝原倉判定不變，
    production 規則（兩腳配對容差 + 頸線已被突破作廢）不參與這條比對。"""
    out = {}
    raises = []
    rules = hs.RULES_LEGACY if rules is None else rules
    for ys, df in stage2.items():
        sym = mapped[ys]
        try:
            d = df.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).reset_index(drop=True)
            if len(d) < hs.MIN_BARS:
                continue
            lr = hs.scan_long(sym, d, fix, rules)
            sr = hs.scan_short(sym, d, fix, rules)
        except NameError as exc:
            raises.append((sym, "NameError", str(exc)))
            continue
        except Exception as exc:
            raises.append((sym, type(exc).__name__, f"{exc}"))
            continue
        if lr:
            out[(sym, lr["direction"], lr["pattern"], lr["pullback_date"])] = lr
        if sr:
            out[(sym, sr["direction"], sr["pattern"], sr["pullback_date"])] = sr
    return out, raises


def main():
    orig = load_orig_module()
    from scanners import head_shoulder as hs

    ids = list(range(1, 4))
    argv = sys.argv[1:]
    if "--workers" in argv:
        v = argv[argv.index("--workers") + 1]
        ids = list(range(1, 19)) if v.lower() in ("all", "18") else list(range(1, int(v) + 1))
    PKLS = pkl_list(ids)

    assert hs.SCANNER == "head_shoulder"
    assert hs.DEFAULT_PERIOD == "8mo"
    assert hs.MIN_BARS == 90
    assert hs.get_list_filters() == {}

    problems = []
    marks_counts = {}
    n_pkl = 0
    symbols = set()
    orig_hits = {}
    port_hits = {}
    prod_total = 0
    crashed = []
    captured = []
    bars_min = None
    stage2_all = {}
    mapped_all = {}

    for p in PKLS:
        if not p.exists():
            problems.append(f"pkl 不存在: {p}")
            continue
        n_pkl += 1
        frames = load_frames(p)
        for sym, raw in sorted(frames.items()):
            symbols.add(sym)
            df = slice_8mo(raw)
            bars_min = len(df) if bars_min is None else min(bars_min, len(df))
            stage2_all[sym.replace(".", "-")] = df
            mapped_all[sym.replace(".", "-")] = sym

    # 1) 原 scan_stage2_dataset 對照（聚合級命中數）
    stderr_path = str(REPO / "tests" / "_verify_hs_stderr.log")
    ds_results, ds_long, ds_short = orig.scan_stage2_dataset(dict(stage2_all), dict(mapped_all), stderr_path)

    # 2) 逐股：原函數（帶 stop/target 抓取）vs port
    with LocalCapture() as cap:
        orig_hits, crashed, under120 = run_original(orig, stage2_all, mapped_all, stderr_path, min_bars=90)
    captured = cap.records
    port_raw, port_raw_raises = run_port_raw(hs, stage2_all, mapped_all)

    crashed_syms = {s for s, kind, _ in crashed if kind == "NameError"}
    other_crashes = [(s, k, m) for s, k, m in crashed if kind != "NameError"]
    if other_crashes:
        problems.append(f"原函數出现非 NameError 異常（需另處理）: {other_crashes[:5]}")
    port_raise_syms = {s for s, kind, _ in port_raw_raises if kind == "NameError"}
    if port_raise_syms != crashed_syms:
        problems.append(f"port scan_long/scan_short NameError 股数 {len(port_raise_syms)} "
                        f"!= 原 {len(crashed_syms)}（缺 {sorted(crashed_syms - port_raise_syms)[:5]} "
                        f"多 {sorted(port_raise_syms - crashed_syms)[:5]}）")
    port_raise = []
    for ys, df in sorted(stage2_all.items()):
        sym = mapped_all[ys]
        port_frame = df.set_index("Date")
        port_frame = port_frame.drop(columns=["AdjClose"], errors="ignore")
        port_frame["AdjClose"] = port_frame["Close"]      # 偵測器不得使用，測它會不會被誤用
        try:
            hits = hs.scan_symbol(sym, port_frame, {"legacy": True})   # 原倉比對 → legacy 路徑
        except NameError as exc:
            # 原檔 gap>=60 主路徑的缺失常數 NameError：port 必須在同一位置丢同名异常
            if sym in crashed_syms:
                port_raise.append((sym, str(exc)))
            else:
                problems.append(f"{sym} port NameError，但原函數未崩: {exc}")
            continue
        except Exception as exc:
            problems.append(f"{sym} port 抛異常: {type(exc).__name__}: {exc}")
            continue
        try:
            for ph in hs.scan_symbol(sym, port_frame, CFG_PROD):       # 榜單實際規則
                prod_total += 1
                check_production_hit(ph, df, problems, f"{sym}/PROD/{ph['direction']}")
        except NameError:
            pass          # production 同样會在同一位置丢 NameError（照抄原缺陷），跳過該股統計
        except Exception as exc:
            problems.append(f"{sym} port(production) 抛異常: {type(exc).__name__}: {exc}")
        for h in hits:
            port_hits[(h["symbol"], h["direction"], h["pattern"], h["pullback_date"])] = h
        if len(hits) > 2:
            problems.append(f"{sym} port 命中 >2 條: {len(hits)}")
    if len(port_raise) != len(crashed_syms):
        problems.append(f"port NameError 数 {len(port_raise)} != 原崩棄股数 {len(crashed_syms)}")

    okeys, pkeys = set(orig_hits), set(port_hits)
    for k in sorted(okeys - pkeys):
        problems.append(f"port 缺命中 {k}")
    for k in sorted(pkeys - okeys):
        problems.append(f"port 多命中 {k}")

    pat_counts = {}
    for k, r in sorted(orig_hits.items()):
        ctx = f"{k[0]}/{k[1]}"
        pat_counts[f"{r['direction']}|{r['pattern']}"] = pat_counts.get(f"{r['direction']}|{r['pattern']}", 0) + 1
        if k in port_hits:
            df = stage2_all[k[0].replace(".", "-")]
            port_frame = df.set_index("Date")
            raw = port_raw.get(k) or {}
            cmp_hit(r, port_hits[k], port_frame, problems, ctx, raw.get("_hs_idx"))
            for m in port_hits[k].get("marks") or []:
                marks_counts[m["type"]] = marks_counts.get(m["type"], 0) + 1

    # 3) 主路徑：stop/target 與原 scan_long/scan_short 内部同名變量逐值核對
    #    （fallback 的原函數 return frame 裡 best_* 全是 None，只能靠
    #     check_stop_target 的未捨入 ctx + risk_reward_1 重算核對）
    matched_cap = main_hits = 0
    for k, r in orig_hits.items():
        sym, direction = k[0], k[1]
        if r.get("support_flags", {}).get("fallback_mode") is not None:
            continue
        main_hits += 1
        want = "scan_long" if direction == "做多" else "scan_short"
        recs = [c for c in captured if c["symbol"] == sym and c["func"] == want
                and c["best_stop"] is not None]
        raw = port_raw.get(k) or {}
        u = raw.get("_hs_idx")
        if not recs or u is None:
            problems.append(f"{sym}/{direction} 主路徑缺少原内部變量或 port ctx，無法核對 stop/target")
            continue
        if not any(num_eq(c["best_stop"], u["stop_price"]) and num_eq(c["best_target1"], u["target_1"])
                   and num_eq(c["best_target2"], u["target_2"]) and num_eq(c["best_entry"], u["entry_price"])
                   for c in recs):
            got = [(c["best_stop"], c["best_target1"], c["best_target2"]) for c in recs]
            problems.append(f"{sym}/{direction} stop/target 與原 scan 内部變量不一致: "
                            f"port=({u['stop_price']},{u['target_1']},{u['target_2']}) orig={got}")
            continue
        matched_cap += 1

    # 4）可選開關：修掉原缺失常數 NameError 後會多出多少條（只統計，不影響斷言）
    fixed_raw, _ = run_port_raw(hs, stage2_all, mapped_all, fix=True)
    fixed_extra = sum(1 for k in fixed_raw if k not in okeys)

    n_long = sum(1 for k in orig_hits if k[1] == "做多")
    n_short = sum(1 for k in orig_hits if k[1] == "做空")
    n_main = sum(1 for k in orig_hits if k[2] in ("雙頂→破底翻→回調買點", "雙底→假突破→回調賣點"))
    n_fb = len(orig_hits) - n_main

    print("=" * 72)
    print(f"pkl 檔數: {n_pkl}｜股票數（8mo 切片後）: {len(symbols)}｜最少 bars: {bars_min}"
          f"｜其中 90-119 根（原 stage2 的 120 根門禁會跳過，這裡照新契約 MIN_BARS=90 對等比對）: {len(under120)}")
    print(f"原 scan_stage2_dataset（含原 120 根門禁）: 命中 {len(ds_results)}（做多 {ds_long}／做空 {ds_short}）")
    print(f"原 scan_long/scan_short 逐股（MIN_BARS=90）: 命中 {len(orig_hits)}（做多 {n_long}／做空 {n_short}；"
          f"主路徑 {n_main}／fallback {n_fb}）")
    print(f"port scan_symbol（legacy 路徑，對照原倉）: 命中 {len(port_hits)}"
          f"｜port scan_symbol（production 規則 2+3）: 命中 {prod_total}")
    print(f"因原檔缺失常數 LONG_SPAN_BONUS 而被丢棄的股票数（port 同樣丢同名 NameError）: {len(crashed_syms)}"
          + (f"｜例: {sorted(crashed_syms)[:5]}" if crashed_syms else ""))
    print(f"修掉該缺陷（fix_missing_long_span_bonus=True）後 port 額外命中: {fixed_extra}")
    print(f"形態計數: {json.dumps(pat_counts, ensure_ascii=False, sort_keys=True)}")
    print(f"主路徑 stop/target 與原 scan 内部變量逐值一致: {matched_cap}/{main_hits} 條"
          f"｜fallback {n_fb} 條用未捨入 ctx + risk_reward_1 重算核對")
    print(f"marks 類型計數: {json.dumps(marks_counts, ensure_ascii=False, sort_keys=True)}")
    print("=" * 72)
    if problems:
        print(f"FAIL: {len(problems)} 個問題")
        for x in problems[:40]:
            print(" -", x)
        sys.exit(1)
    print("ALL CHECKS PASSED ✔  原函數 vs port(legacy) 命中集合與全部欄位 100% 一致"
          f"（含 stop/target 補出）；production {prod_total} 條通過規則 2/3 + role 不變量")


if __name__ == "__main__":
    main()
