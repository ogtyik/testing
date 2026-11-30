# -*- coding: utf-8 -*-
"""verify_fake_breakout — 原 us_pattern_scan.py 偵測函數 vs port 後 scanners.fake_breakout。

測試資料（本機無 Yahoo 網路，不抓網）：
  ..\\extracted\\us-vcp-cup-handle-scan-46072410834\\worker_01/02/03\\shard_01_data.pkl
  （{sym: DataFrame}，不復權 10mo；pkl 由 pandas 3 寫出，本檔自帶重建式 unpickler）

方法：每檔 pkl 的每個 symbol 切到最后 8mo，
  - 原 scan_long/scan_short 跑 Date-欄版 frame（同原 scan_stage2_dataset 的喂法）
  - port scan_symbol 跑 DatetimeIndex 版 frame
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
            hits = fb.scan_symbol(sym, port_frame, {})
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
    print(f"命中: 做多 {long_hits}｜做空 {short_hits}｜合計 {long_hits + short_hits}")
    print(f"marks 類型計數: {json.dumps(marks_counts, ensure_ascii=False, sort_keys=True)}")
    print("=" * 68)
    if problems:
        print(f"FAIL: {len(problems)} 個問題")
        for x in problems[:40]:
            print(" -", x)
        sys.exit(1)
    print("ALL CHECKS PASSED ✔  原函數 vs port 命中集合與全部欄位 100% 一致")


if __name__ == "__main__":
    main()
