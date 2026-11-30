"""verify_pullback — 用原倉 artifact 的 pkl 重放，校驗 scanners/pullback.py 的判定一致性。

跑法（本機，無網路）：
    cd us-all-scanner ; python tests\\verify_pullback.py

資料：..\\extracted\\pullback-scan-46071260779\\20261127T213542Z\\artifacts\\worker_01..worker_06
      shard_01_data.pkl = 原 worker 過完資料門禁後的 stage2 幀（前復權 2y，含 Date 欄）
      shard_01.json     = 同一個 pkl 跑 retest_scan（scan_shelf_dataset）的原樣輸出

斷言：
  A. 原 shard json 的每條記錄（symbol+direction+pattern+pullback_date）都能在 port 結果裡找到，
     且 price / score / fib618 / stop / trigger_date 完全一致（|Δ| < 1e-9）。
  B. 反向：port 不得多出原 shard 沒有的命中（同 pkl、同 short_mirror=1）。
  C. 加分項：port 的 detail 與原 shard 記錄逐欄比對（88 鍵），統計欄位级差異。
  D. 加分項：若本機能 import 原 retest_scan（需要 yfinance 套件），
     在同一份 pkl 幀上再跑原模組，逐欄 diff port 的 detail（全字段）。
  E. marks 統計 + 內部自洽（座標落在 frame 的高低/日期範圍內）。
"""

from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import json
import math
import os
import sys
from collections import Counter

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from scanners import pullback as pb  # noqa: E402

ART_ROOT = os.path.abspath(os.path.join(
    REPO, os.pardir, "extracted", "pullback-scan-46071260779", "20261127T213542Z", "artifacts"))
WORKERS = [f"worker_{i:02d}" for i in range(1, 7)]
CFG = {"short_mirror": True}
TOL = 1e-9
CHECK_KEYS = ("price", "score", "fib618", "stop", "trigger_date")

failures: list[str] = []
notes: list[str] = []


def key_of(row: dict):
    return (row.get("symbol"), row.get("direction"), row.get("pattern"), row.get("pullback_date"))


def num_eq(a, b):
    if a is None and b is None:
        return True
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b)
    if a is None or b is None:
        return False
    try:
        fa, fb = float(a), float(b)
    except (TypeError, ValueError):
        return a == b
    if math.isnan(fa) and math.isnan(fb):
        return True
    return abs(fa - fb) < TOL


def main():
    total_syms = total_orig = total_port = 0
    miss_in_port = []
    extra_in_port = []
    field_diffs = Counter()
    diff_examples = []
    marks_types = Counter()
    marks_colors = Counter()
    marks_cov = Counter()
    marks_out_of_range = Counter()
    marks_total = 0
    marks_bad = []
    orig_mod_rows = 0
    orig_mod_field_diffs = Counter()
    orig_mod_examples = []
    orig_mod_syms = 0

    orig_mod = None
    try:
        ext = os.path.abspath(os.path.join(REPO, os.pardir, "extracted",
                                           "US-pullback-scanner-main", "US-pullback-scanner-main"))
        sys.path.insert(0, ext)
        import retest_scan as _orig          # noqa: F401
        orig_mod = _orig
    except Exception as exc:                # 本機無 yfinance 等情況：跳過 D 項
        notes.append(f"D 項跳過（無法 import 原 retest_scan）：{exc!r}")

    for w in WORKERS:
        wdir = os.path.join(ART_ROOT, w)
        pkl = os.path.join(wdir, "shard_01_data.pkl")
        sj = os.path.join(wdir, "shard_01.json")
        if not (os.path.exists(pkl) and os.path.exists(sj)):
            failures.append(f"{w}: 缺 pkl 或 shard json")
            continue
        frames = pd.read_pickle(pkl)
        payload = json.load(open(sj, encoding="utf-8"))
        orig_rows = payload.get("results") or []
        by_key = {key_of(r): r for r in orig_rows}

        port_all = {}
        for sym, frame in frames.items():
            total_syms += 1
            hits = pb.scan_symbol(sym, frame, CFG)
            for h in hits:
                k = (h["symbol"], h["direction"], h["pattern"], h["pullback_date"])
                if k in port_all:
                    notes.append(f"{w} {sym}: port 出現重複鍵 {k}")
                port_all[k] = h
            if orig_mod is not None:
                orig_mod_syms += 1
                o_long = orig_mod.scan_retest_long(sym, pd.DataFrame(frame))
                o_short = orig_mod.scan_retest_short(sym, pd.DataFrame(frame))
                got = [o for o in (o_long, o_short) if o]
                exp = [h["detail"] for h in hits]
                if len(got) != len(exp):
                    orig_mod_field_diffs["<hit 數不同>"] += 1
                    orig_mod_examples.append(f"{w} {sym}: 原 {len(got)} vs port {len(exp)}")
                else:
                    for g, e in zip(got, exp):
                        orig_mod_rows += 1
                        for kk in set(g) | set(e):
                            gv = str(g[kk]) if isinstance(g.get(kk), pd.Timestamp) else g.get(kk)
                            ev = e.get(kk)
                            if kk in ("recent_windows",):
                                if json.dumps(gv, ensure_ascii=False, default=str) != \
                                   json.dumps(ev, ensure_ascii=False, default=str):
                                    orig_mod_field_diffs[kk] += 1
                                    orig_mod_examples.append(f"{w} {sym}.{kk}: 原={gv} port={ev}")
                            elif not num_eq(gv, ev):
                                orig_mod_field_diffs[kk] += 1
                                orig_mod_examples.append(f"{w} {sym}.{kk}: 原={gv!r} port={ev!r}")

        total_orig += len(by_key)
        total_port += len(port_all)

        # A. 原 → port
        for k, r in by_key.items():
            h = port_all.get(k)
            if h is None:
                miss_in_port.append(f"{w}: 原命中在 port 找不到 {k}")
                continue
            det = h.get("detail") or {}
            for ck in CHECK_KEYS:
                if not num_eq(r.get(ck), det.get(ck)):
                    field_diffs[ck] += 1
                    diff_examples.append(f"{w} {k[0]} {k[1]} {ck}: 原={r.get(ck)!r} port={det.get(ck)!r}")
            # C. 全欄位
            for kk in set(r) | set(det):
                if kk in CHECK_KEYS:
                    continue
                rv = r.get(kk)
                dv = det.get(kk)
                if kk in ("recent_windows",):
                    if json.dumps(rv, ensure_ascii=False) != json.dumps(dv, ensure_ascii=False):
                        field_diffs[kk] += 1
                        diff_examples.append(f"{w} {k[0]}.{kk}: 原={rv} port={dv}")
                elif not num_eq(rv, dv):
                    field_diffs[kk] += 1
                    diff_examples.append(f"{w} {k[0]} {k[1]}.{kk}: 原={rv!r} port={dv!r}")

        # B. port → 原
        for k in port_all:
            if k not in by_key:
                extra_in_port.append(f"{w}: port 多出原沒有的命中 {k}")

        # E. marks 自洽 + 統計
        for k, h in port_all.items():
            sym = k[0]
            frame = frames[sym]
            lo = float(pd.to_numeric(frame["Low"], errors="coerce").min())
            hi = float(pd.to_numeric(frame["High"], errors="coerce").max())
            dmin = str(pd.Timestamp(frame["Date"].iloc[0]).date())
            dmax = str(pd.Timestamp(frame["Date"].iloc[-1]).date())
            for mk in h.get("marks") or []:
                marks_total += 1
                marks_types[mk.get("type")] += 1
                marks_colors[mk.get("color")] += 1
                # target（0.618R / 1R / 打錢位）是**推導出的價格目標**，本來就可能落在 2y
                # frame 的高低區間之外（AEP target 139.70 > 區間高 138.46），不參與區間校驗；
                # 其餘標記都是 frame 上實際存在價位（row 欄位保留 2~4 位小數 → 容差 1e-3）。
                projected = mk.get("color") == "target"
                for pkey in ("p", "p1", "p2"):
                    if mk.get(pkey) is None:
                        continue
                    val = float(mk[pkey])
                    if not math.isfinite(val):
                        marks_bad.append(f"{sym} {k[1]} {mk.get('type')} {pkey}={val} 非有限值")
                    elif not projected and not (lo - 1e-3 <= val <= hi + 1e-3):
                        marks_bad.append(f"{sym} {k[1]} {mk.get('type')} {pkey}={mk[pkey]} "
                                         f"超出 frame 區間 [{lo:.4f}, {hi:.4f}]")
                    elif projected and not (lo - 1e-3 <= val <= hi + 1e-3):
                        marks_out_of_range["target/projected"] += 1
                for dkey in ("d", "d1", "d2"):
                    v = mk.get(dkey)
                    if v and not (dmin <= str(v) <= dmax):
                        marks_bad.append(f"{sym} {k[1]} {mk.get('type')} {dkey}={v} 超出 {dmin}..{dmax}")
                if mk.get("type") == "point" and "shape" not in mk:
                    marks_bad.append(f"{sym} {k[1]} point 缺 shape")
            # 覆蓋率：CONTRACT §4 pullback 行要求每條命中都要有 兩腳 point + 突破前整理箱 rect
            # （兩腳跨度>BOX_MAX_BARS 時拆前箱/後箱兩個 rect；帶寬<0.5% 時降級為「窄帶|…」hline 對）+
            # 4 條 vline + zone/fib/stop/target hline + chip 三線（有 chip 時）+ flat rect（有 flat 時）
            # + stage_top point + trigger point。
            det = h.get("detail") or {}
            pts = [m for m in (h.get("marks") or []) if m.get("type") == "point"]
            vls = [m for m in (h.get("marks") or []) if m.get("type") == "vline"]
            rcs = [m for m in (h.get("marks") or []) if m.get("type") == "rect"]
            hls = [m for m in (h.get("marks") or []) if m.get("type") == "hline"]
            marks_cov["point"] += 1 if pts else 0
            marks_cov["vline"] += 1 if vls else 0
            marks_cov["rect"] += 1 if rcs else 0
            marks_cov["hline"] += 1 if hls else 0
            narrow = any('窄帶|' in str(m.get('label', '')) for m in hls)
            if len(pts) < 4:      # 兩腳 + stage_top + trigger
                marks_bad.append(f"{sym} {k[1]}: point 只有 {len(pts)} 個（應含兩腳+stage_top+trigger）")
            if len(vls) < 4:
                marks_bad.append(f"{sym} {k[1]}: vline 只有 {len(vls)} 條（破底/翻回/破線/觸發）")
            if len(rcs) < 1 and not narrow:
                marks_bad.append(f"{sym} {k[1]}: 缺整理箱 rect（亦無窄帶 hline 對）")
            if not any(m.get("color") == "trigger" for m in (h.get("marks") or [])):
                marks_bad.append(f"{sym} {k[1]}: 缺 trigger 標記")
            for ck in ("chip_mid", "chip_top", "chip_lo"):
                if det.get(ck) is not None and not any(
                        m.get("type") == "hline" and m.get("label") == ck for m in hls):
                    marks_bad.append(f"{sym} {k[1]}: 有 {ck} 但缺對應 hline")
            if det.get("flat_lo") is not None and len(rcs) < 2 and not narrow:
                marks_bad.append(f"{sym} {k[1]}: 有 flat 箱體但缺 rect")

        # F/G 門禁與 DatetimeIndex 路徑（只在第一隻上驗，省時間）
        first_sym = next(iter(frames))
        f0 = frames[first_sym]
        if len(f0) > pb.MIN_BARS:
            cut = f0.iloc[:pb.MIN_BARS - 1]
            if pb.scan_symbol(first_sym, cut, CFG):
                failures.append(f"F 項: {w} {first_sym} 只有 {len(cut)} 根卻仍回傳命中（應為 []）")
            di = f0.set_index(pd.to_datetime(f0["Date"])).drop(columns=["Date"])
            hits_di = pb.scan_symbol(first_sym, di, CFG)
            hits_dt = [h for k, h in port_all.items() if k[0] == first_sym]
            if len(hits_di) != len(hits_dt or []):
                failures.append(f"G 項: {w} {first_sym} DatetimeIndex 路徑命中數 {len(hits_di)} "
                                f"!= Date 欄路徑 {len(hits_dt or [])}")
            for a, b in zip(hits_di, hits_dt or []):
                for ck in CHECK_KEYS:
                    if not num_eq(a["detail"].get(ck), b["detail"].get(ck)):
                        failures.append(f"G 項: {w} {first_sym} {a['direction']} {ck} "
                                        f"DI={a['detail'].get(ck)!r} Date欄={b['detail'].get(ck)!r}")
                # 日期欄也必須一致（Date 欄由 index 補出）
                for dk in ("bottom_left", "break_date", "reclaim_date", "trigger_date",
                           "pullback_date", "stage_top_date"):
                    if str(a["detail"].get(dk)) != str(b["detail"].get(dk)):
                        failures.append(f"G 項: {w} {first_sym} {a['direction']} {dk} "
                                        f"DI={a['detail'].get(dk)!r} Date欄={b['detail'].get(dk)!r}")
        else:
            notes.append(f"{w} {first_sym}: 根數 {len(f0)} < MIN_BARS，跳過 F/G 單股檢查")

    if miss_in_port:
        failures.extend([f"A 項缺命中 {n}" for n in miss_in_port])
    if extra_in_port:
        failures.extend([f"B 項多命中 {n}" for n in extra_in_port])
    if field_diffs:
        failures.append(f"A/C 欄位差異 {dict(field_diffs)}；例：{diff_examples[:12]}")
    if marks_bad:
        failures.append(f"E 項 marks 不自洽 {len(marks_bad)} 條；例：{marks_bad[:10]}")
    if orig_mod is not None and (orig_mod_field_diffs or orig_mod_syms):
        if orig_mod_field_diffs:
            failures.append(f"D 項 port vs 原模組欄位差異 {dict(orig_mod_field_diffs)}；"
                            f"例：{orig_mod_examples[:12]}")

    print("=" * 78)
    print(f"workers: {', '.join(WORKERS)}")
    print(f"pkl 股票數: {total_syms}    原命中: {total_orig}    port 命中: {total_port}")
    print(f"原缺於 port: {len(miss_in_port)}    port 多於原: {len(extra_in_port)}")
    print(f"檢查欄位 ({', '.join(CHECK_KEYS)}) + 全 88 欄差異: {dict(field_diffs) or '無'}")
    if orig_mod is not None:
        print(f"D 項（原 retest_scan 同幀重放）: 股票 {orig_mod_syms} 條對 {orig_mod_rows} → "
              f"欄位差異 {dict(orig_mod_field_diffs) or '無'}")
    else:
        print("D 項: 跳過")
    print(f"marks 總數: {marks_total}")
    print("marks 類型計數: " + json.dumps(dict(marks_types), ensure_ascii=False, sort_keys=True))
    print("marks 顏色計數: " + json.dumps(dict(marks_colors), ensure_ascii=False, sort_keys=True))
    print("marks 覆蓋（含該類標記的命中數 / 141）: "
          + json.dumps(dict(marks_cov), ensure_ascii=False, sort_keys=True))
    print("推導價（target 類）落在 2y frame 區間外的條數: "
          + json.dumps(dict(marks_out_of_range), ensure_ascii=False, sort_keys=True))
    print(f"F 項 門禁（{pb.MIN_BARS} 根）與 G 項 DatetimeIndex 補 Date 欄路徑: "
          f"每個 worker 首檔已檢（失敗會進 failures）")
    if notes:
        print("說明:")
        for n in notes:
            print("  - " + n)
    if failures:
        print("\n!!! 失敗:")
        for f in failures:
            print("  - " + f)
        sys.exit(1)
    print("\nALL GREEN：scan 層判定與原 retest_scan 逐欄一致，marks 自洽。")
    sys.exit(0)


if __name__ == "__main__":
    main()
