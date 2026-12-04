# -*- coding: utf-8 -*-
"""verify_fake_breakout — 原 us_pattern_scan.py 偵測函數 vs port 後 scanners.fake_breakout。

測試資料（本機無 Yahoo 網路，不抓網）：
  ..\\extracted\\us-vcp-cup-handle-scan-46072410834\\worker_01/02/03\\shard_01_data.pkl
  （{sym: DataFrame}，不復權 10mo；pkl 由 pandas 3 寫出，本檔自帶重建式 unpickler）

方法：每檔 pkl 的每個 symbol 切到最后 8mo，
  - 原 scan_long/scan_short 跑 Date-欄版 frame（同原 scan_stage2_dataset 的喂法）
  - port scan_symbol 跑 DatetimeIndex 版 frame
  - 2026-12-01 起 port 走兩條路：
      * legacy（cfg={'legacy': True}）＝原倉判定 + 舊 marks 幾何（只多 role 欄位）
        → 與原函數逐欄比對，必須 100% 一致；
      * production（預設 cfg）＝加規則 2（兩腳配對容差）與規則 3（頸線已被突破 → 形態作廢），
        marks 改成 左腳/右腳（左頂/右頂）point + 連接兩腳的 feet_line/tops_line + 頸線 hline，
        不再画雙底區/雙頂區箱体 → 由 check_production_hit() 斷言結構不變量。
斷言：命中 symbol 集合一致；每條 price/score/event_date/confirm_date/fib618/zone/
recent_windows 完全一致（float 1e-9 容差）；並打印 marks 統計與自洽檢查。

跑法:  cd us-all-scanner && python tests\\verify_fake_breakout.py
"""

from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import io as _io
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

PKLS = [
    EXTRACTED / "us-vcp-cup-handle-scan-46072410834" / f"worker_{i:02d}" / "shard_01_data.pkl"
    for i in (1, 2, 3)
]
ORIG_FILE = (EXTRACTED / "us-fake-breakout-scanner-main" / "us-fake-breakout-scanner-main"
             / "us_pattern_scan.py")

TOL = 1e-9

# 2026-12-01：命中判定改了（規則 2 兩腳配對容差 + 規則 3 頸線已被突破作廢）＋ marks 加 role。
#   · 原倉逐欄比對 → 走 **legacy 路徑**（cfg={'legacy': True}），判定與舊 marks 幾何不變。
#   · production（預設，榜單實際用的規則）→ 由 H 項做結構不變量斷言（腳差、頸線未被提前突破、
#     role 齊全、feet_line 端點 = 兩腳價位、不再出现前箱/後箱/雙底區箱体）。
CFG_LEGACY = {"legacy": True}
CFG_PROD = {}
FEET_MAX_DIFF_PCT = 3.0
FEET_MAX_ATR_MULT = 0.5
ATR_PERIOD = 14
FEET_MIN_BARS = 15
FEET_MAX_BARS = 80
BREAK_INVALID_PCT = 2.0
BREAK_INVALID_STREAK = 2
BREAK_INVALID_LOOKBACK = 0     # config: break_invalid_lookback_bars（對照欄，預設 0）
BOX_MIN_ATR_MULT = 3.0
RECLAIM_MAX_BARS = 12
PRIOR_LEVEL_TOUCHES = 2
ROLES_ALLOWED = {'box', 'base', 'tight_range', 'contraction', 'feet_line', 'tops_line',
                 'foot_point', 'top_point', 'shoulder', 'neckline', 'fib', 'support',
                 'resist', 'stop', 'target', 'trigger', 'note',
                 # 2026-12-03：core/gap_lib 掛上的兩類新標記
                 'gap_above', 'trend_ma'}


# ------------------------------------------------------------------ pkl 載入
# pkl 由 pandas 3.x 寫出（DatetimeArray 用 datetime64[s]、BlockManager 結構不同），
# 本機 pandas 2.3.3 無法直接 read_pickle → 用 capture式 unpickler 抓原始
# numpy 陣列後重建 DataFrame。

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
    """axis_tuple = ('index', state_dict) → python 值 list"""
    st = axis_tuple[1]
    data = st.get("data")
    if isinstance(data, _EA):
        return [str(x) for x in data.state[1]]
    if isinstance(data, np.ndarray):
        return [str(x) for x in data]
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
        if isinstance(values, _EA):
            arr = values.state[1]
            if np.issubdtype(arr.dtype, np.datetime64):
                arr = arr.astype("datetime64[ns]")
            if arr.ndim == 1:
                arr = arr.reshape(1, -1)
        else:
            arr = values
            if np.issubdtype(getattr(arr, "dtype", None), np.datetime64):
                arr = arr.astype("datetime64[ns]")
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
    spec = importlib.util.spec_from_file_location("orig_us_pattern_scan", str(ORIG_FILE))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


# ------------------------------------------------------------------ 比對

def num_eq(a, b, tol=TOL):
    if a is None or b is None:
        return a is None and b is None
    return abs(float(a) - float(b)) <= tol


def cmp_hit(orig_r, hit, df, problems, ctx):
    det = hit["detail"]
    for key in ("price", "score", "fib618"):
        if not num_eq(orig_r[key], det[key]):
            problems.append(f"{ctx} {key}: orig={orig_r[key]!r} port={det[key]!r}")
        if key in ("price", "score") and not num_eq(orig_r[key], hit[key]):
            problems.append(f"{ctx} hit.{key}: orig={orig_r[key]!r} hit={hit[key]!r}")
    # levels 與原 zone 字串/fib618 一致（zone 數值原是 f"{x:.2f}" 內嵌於字串）
    import re as _re
    zs = [float(x) for x in _re.findall(r"\d+\.\d+", orig_r["zone"])]
    if len(zs) != 2:
        problems.append(f"{ctx} zone 字串解析失敗: {orig_r['zone']!r}")
    else:
        if abs(hit["levels"]["zone_low"] - zs[0]) > 0.0051 or abs(hit["levels"]["zone_high"] - zs[1]) > 0.0051:
            problems.append(f"{ctx} levels zone {hit['levels']['zone_low']},{hit['levels']['zone_high']} vs zone 字串 {zs}")
    if not num_eq(hit["levels"]["fib618"], orig_r["fib618"]):
        problems.append(f"{ctx} levels.fib618: orig={orig_r['fib618']!r} levels={hit['levels']['fib618']!r}")
    for key in ("event_date", "confirm_date", "pullback_date", "zone", "pattern",
                "direction", "volume_feature", "slowdown_feature", "logic", "symbol"):
        if str(orig_r[key]) != str(det[key]):
            problems.append(f"{ctx} {key}: orig={orig_r[key]!r} port={det[key]!r}")
    for key in ("event_date", "confirm_date", "pullback_date", "pattern", "direction"):
        if str(orig_r[key]) != str(hit[key]):
            problems.append(f"{ctx} hit.{key}: orig={orig_r[key]!r} hit={hit[key]!r}")
    if hit["trigger_date"] != hit["confirm_date"]:
        problems.append(f"{ctx} trigger_date != confirm_date")
    # recent_windows 逐欄
    ow, pw = orig_r["recent_windows"], det["recent_windows"]
    if len(ow) != len(pw):
        problems.append(f"{ctx} recent_windows len {len(ow)} vs {len(pw)}")
    else:
        for k, (a, b) in enumerate(zip(ow, pw)):
            for wk in ("start_date", "end_date", "representative_date", "liquidity_band", "count"):
                if str(a[wk]) != str(b[wk]):
                    problems.append(f"{ctx} recent_windows[{k}].{wk}: {a[wk]!r} vs {b[wk]!r}")
            for wk in ("representative_price", "avg_20d_dollar_volume"):
                if not num_eq(a[wk], b[wk]):
                    problems.append(f"{ctx} recent_windows[{k}].{wk}: {a[wk]!r} vs {b[wk]!r}")
    # hit 頂層 band / adv 與 window 一致
    if pw and hit["band"] != pw[0]["liquidity_band"]:
        problems.append(f"{ctx} band vs window mismatch")
    if pw and not num_eq(hit["avg_20d_dollar_volume"], pw[0]["avg_20d_dollar_volume"]):
        problems.append(f"{ctx} avg_20d_dollar_volume vs window mismatch")
    # _sort_* 欄保留且值不變（原為 Timestamp，port 轉字串）
    for sk in ("_sort_pullback", "_sort_event", "_sort_confirm"):
        if sk not in det:
            problems.append(f"{ctx} detail 缺 {sk}")
        elif det[sk] != str(orig_r[sk]):
            problems.append(f"{ctx} {sk}: {orig_r[sk]} vs {det[sk]}")
    # JSON 可序列化（worker json.dump 無 default）
    try:
        json.dumps(hit, ensure_ascii=False)
    except Exception as exc:
        problems.append(f"{ctx} hit 不可 JSON 序列化: {exc}")
    # marks 自洽檢查
    check_marks(hit, df, problems, ctx)


def check_marks(hit, df, problems, ctx):
    marks = hit.get("marks") or []
    counts = {}
    for m in marks:
        counts[m["type"]] = counts.get(m["type"], 0) + 1
    # 2026-11-30 箱體幾何重做：整理箱包絡寬 <0.5% 時不画 rect，改画「窄帶|…」
    # 兩條 hline（保留原箱體語義）。有窄帶對時 rect 可不出現。
    narrow = any("窄帶|" in str(m.get("label", "")) for m in marks)
    need = {"point": 2, "path": 1, "rect": 0 if narrow else 1, "vline": 2, "hline": 3}
    for t, n in need.items():
        if counts.get(t, 0) < n:
            problems.append(f"{ctx} marks 缺 {t}（{counts.get(t, 0)}<{n}）")
    lo = float(df["Low"].min())
    hi = float(df["High"].max())
    eps = max(0.01, abs(hi) * 1e-6)
    valid_dates = {d.strftime("%Y-%m-%d") for d in df.index}
    for m in marks:
        # 2026-12-01：所有 marks（legacy 與 production 都是）必須帶 role 欄位
        if m.get("role") not in ROLES_ALLOWED:
            problems.append(f"{ctx} mark 缺/非法 role: {m.get('role')!r} type={m.get('type')}")
        if m["type"] == "point":
            if not (lo - eps <= m["p"] <= hi + eps):
                problems.append(f"{ctx} point 價 {m['p']} 超出框內 {lo:.2f}~{hi:.2f}")
            if m["d"] not in valid_dates:
                problems.append(f"{ctx} point 日 {m['d']} 不在 frame")
        elif m["type"] == "path":
            if len(m["pts"]) != 2:
                problems.append(f"{ctx} path 應有 2 腳")
            for d, p in m["pts"]:
                if d not in valid_dates or not (lo - eps <= p <= hi + eps):
                    problems.append(f"{ctx} path 座標 ({d},{p}) 超出 frame")
        elif m["type"] == "rect":
            if m["d1"] not in valid_dates or m["d2"] not in valid_dates:
                problems.append(f"{ctx} rect 日期不在 frame: {m['d1']},{m['d2']}")
            if not (lo - eps <= m["p1"] <= m["p2"] <= hi + eps):
                problems.append(f"{ctx} rect 價區超出 frame: {m['p1']},{m['p2']}")
        elif m["type"] == "vline":
            if m["d"] not in valid_dates:
                problems.append(f"{ctx} vline 日 {m['d']} 不在 frame")
        elif m["type"] == "hline":
            float(m["p"])
            if m.get("d1") is not None and m["d1"] not in valid_dates:
                problems.append(f"{ctx} hline d1 {m['d1']} 不在 frame")
            if m["color"] not in ("support", "resist", "fib", "stop", "target",
                                  "structure", "trigger", "note"):
                problems.append(f"{ctx} hline color 非法: {m['color']}")
    return counts


# ---------------------------------------------------------- production 路徑的結構不變量

def _pos_of(df):
    return {pd.Timestamp(d).strftime("%Y-%m-%d"): i for i, d in enumerate(df.index)}


def check_production_hit(hit, df, problems, ctx):
    """production（榜單實際用的規則）逐條斷言：
      1) marks 全部帶 role，且 role 在白名單內；
      2) 兩腳 = 兩個 point（foot_point/top_point）+ 一條連線（feet_line/tops_line），
         連線兩端的 (日期, y) 與兩個 point 一致（前端要靠 role 分圖層）；
      3) 兩腳價位差 ≤ feet_max_level_diff_pct，間隔在 feet_min_bars–feet_max_bars 根內；
      4) 不存在「信號日（破底日/突破日）之前收盤已有效越過頸線」的 hit，
         且圖上頸線 hline 的價位 = 兩腳之間的中間極值（雙底取最高 High／雙頂取最低 Low）；
      5) 不再出现前箱/後箱，也不再画以兩腳跨度推導的箱体 rect。"""
    marks = hit.get("marks") or []
    levels = hit.get("levels") or {}
    pos = _pos_of(df)
    for m in marks:
        if m.get("role") not in ROLES_ALLOWED:
            problems.append(f"{ctx} mark 缺/非法 role: {m.get('role')!r} type={m.get('type')}")
    for m in marks:
        lb = str(m.get("label") or "")
        if "前箱" in lb or "後箱" in lb:
            problems.append(f"{ctx} 仍出现前箱/後箱画法: {lb[:40]}")
    pts = [m for m in marks if m.get("role") in ("foot_point", "top_point")]
    legs = [m for m in marks if m.get("role") in ("feet_line", "tops_line")]
    if len(pts) != 2:
        problems.append(f"{ctx} production 兩腳 point 數 {len(pts)} != 2")
    if len(legs) != 1:
        problems.append(f"{ctx} production 兩腳連線數 {len(legs)} != 1")
    if any(m.get("type") == "rect" and m.get("role") == "box" for m in marks):
        problems.append(f"{ctx} production 不应再有箱体 rect（雙底區/雙頂區箱已取消）")
    if len(pts) != 2 or len(legs) != 1:
        return
    pts.sort(key=lambda m: pos.get(m["d"], 0))
    p1, p2 = float(pts[0]["p"]), float(pts[1]["p"])
    i1, i2 = pos.get(pts[0]["d"]), pos.get(pts[1]["d"])
    if i1 is None or i2 is None:
        problems.append(f"{ctx} 兩腳日期不在 frame")
        return
    gap = abs(i2 - i1)
    if not (FEET_MIN_BARS <= gap <= FEET_MAX_BARS):
        problems.append(f"{ctx} 兩腳間隔 {gap} 根不在 {FEET_MIN_BARS}-{FEET_MAX_BARS}")
    diff = abs(p1 - p2) / ((abs(p1) + abs(p2)) / 2.0)
    if diff * 100.0 > FEET_MAX_DIFF_PCT + 1e-9:
        problems.append(f"{ctx} 兩腳價差 {diff * 100:.2f}% > {FEET_MAX_DIFF_PCT}%")
    leg = legs[0]
    want = [[pts[0]["d"], round(p1, 2)], [pts[1]["d"], round(p2, 2)]]
    got = [[str(leg["pts"][0][0]), round(float(leg["pts"][0][1]), 2)],
           [str(leg["pts"][1][0]), round(float(leg["pts"][1][1]), 2)]]
    if want != got:
        problems.append(f"{ctx} 連線端點 {got} != 兩腳 point {want}")
    bottom = hit.get("direction") == "做多"
    a, b = min(i1, i2), max(i1, i2)
    seg = df.iloc[a + 1:b]
    if len(seg) == 0:
        problems.append(f"{ctx} 兩腳之間無中間段（無法定義頸線）")
        return
    neck = float(seg["High"].max()) if bottom else float(seg["Low"].min())
    necks = [m for m in marks if m.get("role") == "neckline"]
    if len(necks) != 1:
        problems.append(f"{ctx} 頸線 hline 數 {len(necks)} != 1")
    elif abs(float(necks[0]["p"]) - neck) > 0.011:
        problems.append(f"{ctx} 頸線画在 {necks[0]['p']}，實測兩腳間"
                        f"{'高點' if bottom else '低點'} {neck:.2f}")
    anchor = pos.get(str(hit.get("event_date")))
    if anchor is None:
        problems.append(f"{ctx} 破底/突破日不在 frame")
        return
    closes = df["Close"].astype(float).to_numpy()
    mag = BREAK_INVALID_PCT / 100.0 * abs(neck)
    # ATR14（錨在右腳）：兩腳 ATR 正規化容差、箱幅下限、頸線收回容差都用它
    tr = pd.concat([df["High"].astype(float) - df["Low"].astype(float),
                    (df["High"].astype(float) - df["Close"].astype(float).shift(1)).abs(),
                    (df["Low"].astype(float) - df["Close"].astype(float).shift(1)).abs()], axis=1).max(axis=1)
    a14 = float(tr.rolling(ATR_PERIOD).mean().iloc[b]) if b >= ATR_PERIOD - 1 else 0.0
    if not np.isfinite(a14) or a14 <= 0:
        a14 = 0.0
    # 規則 2 的 ATR 腿：|左腳−右腳| ≤ 0.5×ATR14
    if a14 and abs(p1 - p2) > FEET_MAX_ATR_MULT * a14 + 1e-9:
        problems.append(f"{ctx} 兩腳價差 {abs(p1 - p2):.2f} > {FEET_MAX_ATR_MULT}×ATR14({a14:.2f})")
    # 規則 5：箱體波幅（兩腳跨度 High/Low 包絡）≥ 3×ATR14
    if a14:
        bw = float(df.iloc[a:b + 1]["High"].max()) - float(df.iloc[a:b + 1]["Low"].min())
        if bw < BOX_MIN_ATR_MULT * a14 - 1e-9:
            problems.append(f"{ctx} 箱幅 {bw:.2f} < {BOX_MIN_ATR_MULT}×ATR14({a14:.2f})")
    det = hit.get("detail") or {}
    # 規則 6（F7）：插穿位必須是先決支撐/壓力
    if det.get("signal_kind"):
        if det.get("prior_level_touches") is None or int(det["prior_level_touches"]) < PRIOR_LEVEL_TOUCHES:
            problems.append(f"{ctx} prior_level_touches={det.get('prior_level_touches')} < {PRIOR_LEVEL_TOUCHES}")
        if int(det.get("prior_level_touches_before_foot") or 0) < 1:
            problems.append(f"{ctx} 無左腳之前的先決觸及（prior_level_touches_before_foot=0）")
    # 規則 7：signal_kind 只能是 2B / reclaim，且各自口徑成立
    kind = det.get("signal_kind")
    cidx = pos.get(str(hit.get("confirm_date")))
    if kind not in ("2B", "reclaim"):
        problems.append(f"{ctx} detail.signal_kind={kind!r} 不是 2B/reclaim")
    elif cidx is None:
        problems.append(f"{ctx} 確認日不在 frame")
    elif kind == "2B":
        if cidx != anchor:
            problems.append(f"{ctx} 2B 應在同一根完成（破底 {hit.get('event_date')} ≠ 確認 {hit.get('confirm_date')}）")
        elif bottom:
            if not (float(df["Low"].iloc[anchor]) < float(levels.get("structure_low") or p1) * 0.995
                    and float(closes[anchor]) >= float(levels.get("structure_low") or p1)):
                problems.append(f"{ctx} 2B 口徑不成立：Low/Close 未「插穿＋收盤返入面」")
    else:
        bars = cidx - anchor
        if not (1 <= bars <= RECLAIM_MAX_BARS):
            problems.append(f"{ctx} reclaim 用了 {bars} 根 > reclaim_max_bars={RECLAIM_MAX_BARS}")
        zl = float(levels.get("zone_low") or 0.0)
        lvl = float(levels.get("reclaim_low") or zl) if bottom else zl
        if bottom and float(closes[cidx]) < lvl - 0.011:
            problems.append(f"{ctx} reclaim 確認根收盤 {closes[cidx]:.2f} 未返入面（水準 {lvl:.2f}）")
        if (not bottom) and float(closes[cidx]) > lvl + 0.011:
            problems.append(f"{ctx} reclaim 確認根收盤 {closes[cidx]:.2f} 未跌回面（水準 {lvl:.2f}）")
    # 規則 3（嚴格預設【課】2026-12-01）：雙底/雙頂的頸線在**形態自身存續期間**（起點＝左腳 a，
    # 終點＝信號根＝確認日）被「完成突破」（收盤越過 break_invalid_pct% 或連續 break_invalid_streak
    # 根在另一側）→ 一律失效，**沒有**「突破後收回」例外。
    # 所以：窗口內找到突破 → 這條命中不該存在；production 也不該出現 neck_reclaimed=true
    # 或含「曾被突破」的 label（那是舊寬口徑的痕跡，留作防回歸）。
    # break_invalid_lookback_bars（預設 0）只作為「額外往前多看 N 根」的對照欄。
    _st = max(0, a - BREAK_INVALID_LOOKBACK)
    _end = cidx if cidx is not None else anchor
    run = 0
    first_break = None
    for i in range(_st, min(int(_end), len(closes))):
        c = float(closes[i])
        if bottom:
            if c > neck + mag:
                first_break = i
                break
            run = run + 1 if c > neck else 0
        else:
            if c < neck - mag:
                first_break = i
                break
            run = run + 1 if c < neck else 0
        if run >= BREAK_INVALID_STREAK:
            first_break = i
            break
    if first_break is not None:
        problems.append(f"{ctx} 頸線在形態窗口內（{df.index[first_break].date()}）已被完成突破，"
                        f"嚴格口徑下不該上榜")
    if det.get("neck_reclaimed") or (hit.get("levels") or {}).get("neck_reclaimed"):
        problems.append(f"{ctx} production 出現 neck_reclaimed=true（嚴格預設已取消收回例外）")
    for _m in marks:
        if "曾被突破" in str(_m.get("label") or ""):
            problems.append(f"{ctx} mark label 含「曾被突破」標記（嚴格預設下不應存在）: {str(_m.get('label'))[:60]}")
    # 規則 8 位置判據：確認收盤必須仍在形態未完成那一側
    _tol8 = FEET_MAX_ATR_MULT * a14 if a14 else mag
    if cidx is not None:
        _px = float(closes[cidx])
        if bottom and _px > neck + _tol8:
            problems.append(f"{ctx} 確認收盤 {_px:.2f} 已在雙底頸線 {neck:.2f} 之上（W 已走完）")
        if (not bottom) and _px < neck - _tol8:
            problems.append(f"{ctx} 確認收盤 {_px:.2f} 已在雙頂頸線 {neck:.2f} 之下（M 已走完）")


# ------------------------------------------------------------------ 主流程

def main():
    orig = load_orig_module()
    from scanners import fake_breakout as fb

    assert fb.SCANNER == "fake_breakout"
    assert fb.DEFAULT_PERIOD == "8mo"
    assert fb.MIN_BARS == 140
    assert fb.get_list_filters() == {}

    problems = []
    marks_counts = {}
    n_pkl = 0
    symbols = set()
    long_hits = short_hits = 0
    prod_total = 0
    n_bars_min = None

    for p in PKLS:
        if not p.exists():
            problems.append(f"pkl 不存在: {p}")
            continue
        n_pkl += 1
        frames = load_frames(p)
        for sym, raw in sorted(frames.items()):
            symbols.add(sym)
            # 與原 scan_stage2_dataset 相同的喂法：dropna + reset_index
            df = raw.dropna(subset=["Open", "High", "Low", "Close", "Volume"]).reset_index(drop=True)
            # 切到最后 8mo（原倉 stage2 抓數即 8mo）
            cutoff = pd.Timestamp(df["Date"].max()) - pd.DateOffset(months=8)
            df = df[df["Date"] >= cutoff].reset_index(drop=True)
            if n_bars_min is None or len(df) < n_bars_min:
                n_bars_min = len(df)
            orig_frame = df
            port_frame = df.set_index("Date").drop(columns=["AdjClose"], errors="ignore")

            o_long = orig.scan_long(sym, orig_frame)
            o_short = orig.scan_short(sym, orig_frame)
            hits = fb.scan_symbol(sym, port_frame, CFG_LEGACY)     # 原倉逐欄比對 → legacy 路徑
            prod_hits = fb.scan_symbol(sym, port_frame, CFG_PROD)  # 榜單實際規則 → production
            for ph in prod_hits:
                prod_total += 1
                check_production_hit(ph, port_frame, problems, f"{sym}/PROD/{ph['direction']}")
            by_dir = {h["direction"]: h for h in hits}
            if len(hits) != len(by_dir):
                problems.append(f"{sym} port 同方向多條: {[h['direction'] for h in hits]}")

            exp = {d: r for d, r in (("做多", o_long), ("做空", o_short)) if r}
            if set(exp) != set(by_dir):
                problems.append(f"{sym} 命中方向不一致: orig={sorted(exp)} port={sorted(by_dir)}")
            for d, r in exp.items():
                if d in by_dir:
                    ctx = f"{sym}/{d}"
                    cmp_hit(r, by_dir[d], port_frame, problems, ctx)
                    for m in by_dir[d].get("marks") or []:
                        marks_counts[m["type"]] = marks_counts.get(m["type"], 0) + 1
            # 反向多餘也計 marks 統計（若 port 多出，上面已報錯）
            for d, h in by_dir.items():
                if d not in exp:
                    for m in h.get("marks") or []:
                        marks_counts[m["type"]] = marks_counts.get(m["type"], 0) + 1
            if o_long:
                long_hits += 1
            if o_short:
                short_hits += 1

    print("=" * 68)
    print(f"pkl 檔數: {n_pkl}")
    print(f"股票數: {len(symbols)}")
    print(f"切片後最少 bars: {n_bars_min}")
    print(f"命中（legacy 路徑，對照原倉）: 做多 {long_hits}｜做空 {short_hits}｜合計 {long_hits + short_hits}")
    print(f"命中（production 路徑，規則 2+3 生效）: {prod_total}")
    print(f"marks 類型計數（legacy）: {json.dumps(marks_counts, ensure_ascii=False, sort_keys=True)}")
    print("=" * 68)
    if problems:
        print(f"FAIL: {len(problems)} 個問題")
        for x in problems[:40]:
            print(" -", x)
        sys.exit(1)
    print("ALL CHECKS PASSED ✔  原函數 vs port(legacy) 命中集合與全部欄位 100% 一致"
          f"；production {prod_total} 條通過規則 2/3 + role 不變量")


if __name__ == "__main__":
    main()
