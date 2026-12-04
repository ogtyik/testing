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

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, REPO)

from core import hermes_core as hc  # noqa: E402
from scanners import fake_breakout as fb  # noqa: E402
from scanners import pullback as pb  # noqa: E402

ART_ROOT = os.path.abspath(os.path.join(
    REPO, os.pardir, "extracted", "pullback-scan-46071260779", "20261127T213542Z", "artifacts"))
WORKERS = [f"worker_{i:02d}" for i in range(1, 7)]
# 2026-12-01：命中判定加了規則 2（兩腳配對容差）與規則 3（雙底/雙頂頸線已被突破 → 形態作廢），
#   marks 加了 role，且不再画「雙底區/雙頂區 前箱+後箱」。
#   · A/B/C/D 的**原倉逐欄比對**走 legacy 路徑（cfg 加 "legacy": True），
#     判定與舊 marks 幾何保持不變 → 仍須 100% 一致；
#   · production（榜單實際規則）由 check_production_hit() 斷言結構不變量
#     （腳差 ≤3%、間隔 15–80 根、頸線未被提前突破、feet_line 端點＝兩腳價位、無前箱/後箱）。
CFG = {"short_mirror": True, "legacy": True}
CFG_PROD = {"short_mirror": True}
TOL = 1e-9
CHECK_KEYS = ("price", "score", "fib618", "stop", "trigger_date")
FEET_MAX_DIFF_PCT = 3.0
FEET_MAX_ATR_MULT = 0.5
ATR_PERIOD = 14
FEET_MIN_BARS = 15
FEET_MAX_BARS = 80
BREAK_INVALID_PCT = 2.0
BREAK_INVALID_STREAK = 2
RECLAIM_MAX_BARS = 12
PRIOR_LEVEL_TOUCHES = 2
# 2026-12-01【課】使用者指令：「所有雙頂或雙底只要曾被突破過就失效，就不能算了」
#   production 預設 keep_reclaimed_neck=false（嚴格：曾被完成突破就失效，不因後來收回而留）
#   ＋ break_check_all_necklines=true（兩腳之間每一條候選頸線都要過規則 3）。
#   下面兩個常數跟著 config／HERMES_* 環境切換，寬口徑下舊斷言仍成立。
_RULES_PROD = fb.resolve_rules(CFG_PROD)
STRICT_NECK = not _RULES_PROD.get('keep_reclaimed')
ALL_NECK_CANDIDATES = bool(_RULES_PROD.get('neck_all_candidates'))
PREV_STRUCTURE = bool(_RULES_PROD.get('neck_prev_structure'))
NECK_MAX_DEPTH_PCT = float(fb.feet_params(CFG_PROD).get('neck_max_depth_pct') or 0.0)
NECK_MAX_DEPTH_ATR = float(fb.feet_params(CFG_PROD).get('neck_max_depth_atr') or 0.0)
# ALSN 回歸樣本用的 site 快取 K 線目錄（本地 _scratch；找不到就只記 note）
KLINE_CACHES = [os.path.join(REPO, os.pardir, '_scratch', d, 'data', 'klines')
                for d in ('site_final', 'site5', 'site4', 'site3', os.path.join('ci_latest', 'site'))]
ROLES_ALLOWED = {'box', 'base', 'tight_range', 'contraction', 'feet_line', 'tops_line',
                 'foot_point', 'top_point', 'shoulder', 'neckline', 'fib', 'support',
                 'resist', 'stop', 'target', 'trigger', 'note',
                 # 2026-12-03：core/gap_lib 掛上的兩類新標記（未補裂口＝resist 虛線、長天期均線＝註記）
                 'gap_above', 'trend_ma'}

failures: list[str] = []
notes: list[str] = []


def _pos_of_date_col(df):
    return {str(pd.Timestamp(x).date()): i for i, x in enumerate(df["Date"])}


def start_of_neck(idx):
    """絕對極值頸線（idx=None）→ 全切片回看（跟 scan_config 的 break_invalid_lookback_bars=0 一致）；
    較淺的擺動頸線 → 從它自己成立的那天起算。"""
    return 0 if idx is None else int(idx)


def first_neck_break(closes, level, side, end, start=0):
    """規則 3 判據重現：收盤越過 level×(1±break_invalid_pct%)、或連續 break_invalid_streak 根
    收在另一側 → 回傳首個成立的 idx；沒有則 None。
    side='bottom' 雙底（完成方向＝向上突破）；'top' 雙頂（完成方向＝向下跌破）。"""
    lv = float(level)
    mag = BREAK_INVALID_PCT / 100.0 * abs(lv)
    up, dn = lv + mag, lv - mag
    run = 0
    for i in range(max(0, int(start)), min(int(end), len(closes))):
        c = float(closes[i])
        if not np.isfinite(c):
            run = 0
            continue
        if side == 'bottom':
            if c > up:
                return i
            run = run + 1 if c > lv else 0
        else:
            if c < dn:
                return i
            run = run + 1 if c < lv else 0
        if run >= BREAK_INVALID_STREAK:
            return i
    return None


def check_alsn_regression(failures):
    """ALSN 2026-11-27 的回歸（使用者點名的例子）。

    定稿口徑（B 預設）：回看窗口＝形態自身存續期間，且**取消**「突破後收回仍留榜」例外。
    在這個口徑下 ALSN 仍可能留 1–2 條回抽命中（已寫進 README 的「已知漏網」），
    但不得再出現舊寬口徑的痕跡：detail/levels.neck_reclaimed=true 或 label 含「曾被突破」；
    而且每條命中的頸線在窗口內都不得有「完成突破」。
    對照組：把兩個加嚴開關（全頸線候補／防線三）打開 → ALSN 必須完全不上榜。
    """
    import os
    sym = "ALSN"
    path = None
    for _cache in KLINE_CACHES:
        cand = os.path.join(_cache, sym + ".json")
        if os.path.exists(cand):
            path = cand
            break
    if path is None:
        print(f"H 項 ALSN 回歸：找不到 {sym} 快取 K 線（{KLINE_CACHES}），跳過")
        return
    with open(path, encoding="utf-8") as _fh:
        raw = json.loads(_fh.read())
    df = pd.DataFrame({"Date": pd.to_datetime(raw["dates"]), "Open": raw["o"], "High": raw["h"],
                       "Low": raw["l"], "Close": raw["c"], "Volume": raw["v"]})
    df = df.dropna(subset=["Close"]).set_index("Date")
    frame = hc.slice_period(df, str(CFG_PROD.get("period", "24mo")))

    def _sweep(env, cfg=None):
        keep = {k: os.environ.get(k) for k in (fb.NECK_RECLAIM_ENV, fb.NECK_ALL_ENV, fb.NECK_PREV_ENV)}
        for k, v in env.items():
            os.environ[k] = v
        try:
            return pb.scan_symbol(sym, frame, cfg or CFG_PROD) or []
        finally:
            for k, v in keep.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v

    hits = _sweep({fb.NECK_RECLAIM_ENV: "0"})          # 預設（B：嚴格＋形態窗口）
    # 舊寬口徑＝收回例外 + 回看跨整個切片（用大 lookback 重現当时的行為）
    cfg_wide = dict(CFG_PROD)
    cfg_wide["break_invalid_lookback_bars"] = 100000
    legacy = _sweep({fb.NECK_RECLAIM_ENV: "1"}, cfg_wide)
    wide_strict = _sweep({fb.NECK_RECLAIM_ENV: "0"}, cfg_wide)
    strict2 = _sweep({fb.NECK_RECLAIM_ENV: "0", fb.NECK_ALL_ENV: "1", fb.NECK_PREV_ENV: "1"})

    def _labels(hs):
        out = []
        for h in hs:
            det = h.get("detail") or {}
            lv = h.get("levels") or {}
            if det.get("neck_reclaimed") or lv.get("neck_reclaimed") or h.get("neck_reclaimed"):
                out.append((h.get("pattern"), "neck_reclaimed=true"))
            for m in (h.get("marks") or []):
                if "曾被突破" in str(m.get("label") or ""):
                    out.append((h.get("pattern"), "曾被突破"))
        return out

    traces = _labels(hits)
    if traces:
        failures.append(f"ALSN(嚴格預設) 仍帶舊寬口徑痕跡 {traces} → keep_reclaimed_neck=false 沒生效")
    if not _labels(legacy):
        failures.append("ALSN(舊寬口徑對照＝收回例外＋全切片回看) 沒有出現 neck_reclaimed／曾被突破 痕跡 "
                        "→ 寬口徑路徑可能被改壞，這條回歸失去鑒別力")
    if len(wide_strict) >= len(hits):
        failures.append(f"回看窗口沒有效果：全切片回看＋嚴格 {len(wide_strict)} 條 ≥ 形態窗口＋嚴格 {len(hits)} 條")
    # 預設口徑下每條命中的頸線在其窗口內都不得有完成突破
    closes = df["Close"].astype(float).to_numpy()
    pos = {str(pd.Timestamp(dd).date()): i for i, dd in enumerate(df.index)}
    for h in hits:
        det = h.get("detail") or {}
        neck = (h.get("levels") or {}).get("neckline") or det.get("neckline")
        fp = hc.feet_params(CFG_PROD) if hasattr(hc, "feet_params") else fb.feet_params(CFG_PROD)
        a = pos.get(str(det.get("bottom_left") or det.get("top_left")))
        b = pos.get(str(det.get("bottom_right") or det.get("top_right")))
        end = pos.get(str(det.get("trigger_date") or det.get("pullback_date")))
        if neck is None or a is None or b is None or end is None:
            continue
        side = "bottom" if h.get("direction") == "做多" else "top"
        brk = first_neck_break(closes, float(neck), side, int(end), max(0, min(a, b)))
        if brk is not None:
            failures.append(f"ALSN(嚴格預設) {h.get('pattern')} 的頸線 {neck} 在窗口內"
                            f"（{df.index[brk].date()}）已被完成突破，卻仍上榜")
    off = [h.get("pattern") for h in strict2]
    if off:
        failures.append(f"ALSN 在 break_check_all_necklines＋break_check_prev_structure 開啟後仍上榜: {off}")
    print(f"H 項 ALSN 回歸：嚴格預設命中 {len(hits)} 條（已知漏網，見 README）；窗口內未破頸 ✔；"
          f"舊寬口徑（收回＋全切片回看）命中 {len(legacy)} 條且帶痕跡 {_labels(legacy)}；"
          f"全切片回看＋嚴格 {len(wide_strict)} 條（窗口修正的意義）；"
          f"兩個加嚴開關開啟 {len(strict2)} 條（期望 0）")


def check_production_hit(hit, frame, problems, ctx):
    """production 命中逐條斷言（frame = pkl 的 Date 欄幀，真實價格口徑）。
    做空行是鏡像幀跑出來的，但 bottom_left/bottom_right 是**真實日期**，
    因此這裡一律在真實幀上驗：做空 = 雙頂 → 頸線 = 兩頂之間最低 Low，突破 = 收盤跌破。"""
    marks = hit.get("marks") or []
    det = hit.get("detail") or {}
    pos = _pos_of_date_col(frame)
    for m in marks:
        if m.get("role") not in ROLES_ALLOWED:
            problems.append(f"{ctx} mark 缺/非法 role: {m.get('role')!r} type={m.get('type')}")
        lb = str(m.get("label") or "")
        if "前箱" in lb or "後箱" in lb:
            problems.append(f"{ctx} production 仍出现前箱/後箱画法: {lb[:40]}")
    pts = [m for m in marks if m.get("role") in ("foot_point", "top_point")]
    legs = [m for m in marks if m.get("role") in ("feet_line", "tops_line")]
    if len(pts) != 2:
        problems.append(f"{ctx} production 兩腳 point 數 {len(pts)} != 2")
    if len(legs) != 1:
        problems.append(f"{ctx} production 兩腳連線數 {len(legs)} != 1")
    for m in marks:
        # production 取消的是「以兩腳跨度推導的雙底區/雙頂區箱体」（含前箱/後箱拆法）；
        # 破底前 40 根橫盤區的 flat 箱体 rect 是獨立結構，保留（role=box）。
        lb = str(m.get("label") or "")
        if m.get("type") in ("rect", "hline") and any(x in lb for x in ("双底区", "双顶区", "前箱", "後箱", "窄帶|双")):
            problems.append(f"{ctx} production 仍出现兩腳箱体画法: {lb[:44]}")
    # 箱體畫框品質閘（2026-12-03，只對 production）：畫出來的 role=box rect 必須真的像箱體；
    # 不合格時引擎會「不畫」並標 box_dropped → 此時不該再有 box rect。
    from core import box_geom as _bg
    _pcfg = globals().get("CFG_PROD") or {}
    _cap_h = float(_pcfg.get("box_max_height_pct", _bg.DEFAULTS["box_max_height_pct"]))
    _cap_c = float(_pcfg.get("box_core_max_pct", _bg.DEFAULTS["box_core_max_pct"]))
    _boxrcs = [m for m in marks if m.get("type") == "rect" and m.get("role") == "box"]
    if det.get("box_dropped") and _boxrcs:
        problems.append(f"{ctx} box_dropped=1 卻仍畫了 box rect")
    if "Date" in frame.columns and _boxrcs:
        _dts = [str(pd.Timestamp(x).date()) for x in frame["Date"]]
        _H = pd.to_numeric(frame["High"], errors="coerce").to_numpy(float)
        _L = pd.to_numeric(frame["Low"], errors="coerce").to_numpy(float)
        _C = pd.to_numeric(frame["Close"], errors="coerce").to_numpy(float)
        for _m in _boxrcs:
            if _m.get("d1") not in _dts or _m.get("d2") not in _dts:
                continue
            _me = _bg.measure(_H, _L, _C, _dts.index(_m["d1"]), _dts.index(_m["d2"]))
            if _me and (_me["height_pct"] > _cap_h or _me["core_pct"] > _cap_c):
                problems.append(f"{ctx} box 不像箱體：落差{_me['height_pct']}%/"
                                f"核心{_me['core_pct']}%（上限 {_cap_h}/{_cap_c}）")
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
    want = [[str(pts[0]["d"]), round(p1, 4)], [str(pts[1]["d"]), round(p2, 4)]]
    got = [[str(leg["pts"][0][0]), round(float(leg["pts"][0][1]), 4)],
           [str(leg["pts"][1][0]), round(float(leg["pts"][1][1]), 4)]]
    if want != got:
        problems.append(f"{ctx} 連線端點 {got} != 兩腳 point {want}")
    a, b = min(i1, i2), max(i1, i2)
    bottom = hit.get("direction") == "做多"
    lo_arr = pd.to_numeric(frame["Low"], errors="coerce").to_numpy()
    hi_arr = pd.to_numeric(frame["High"], errors="coerce").to_numpy()
    cl_arr = pd.to_numeric(frame["Close"], errors="coerce").to_numpy()
    if b - a < 2:
        problems.append(f"{ctx} 兩腳之間無中間段（無法定義頸線）")
        return
    neck = float(np.nanmax(hi_arr[a + 1:b])) if bottom else float(np.nanmin(lo_arr[a + 1:b]))
    necks = [m for m in marks if m.get("role") == "neckline"]
    if len(necks) != 1:
        problems.append(f"{ctx} 頸線 hline 數 {len(necks)} != 1")
    elif abs(float(necks[0]["p"]) - neck) > 0.011:
        problems.append(f"{ctx} 頸線画在 {necks[0]['p']}，實測兩腳間{'高點' if bottom else '低點'} {neck:.2f}")
    anchor = pos.get(str(det.get("break_date")))
    if anchor is None:
        problems.append(f"{ctx} 破底/破頂日不在 frame")
        return
    # ATR14（錨在右腳）與規則 2 的 ATR 腿
    tr = pd.concat([pd.to_numeric(frame["High"], errors="coerce") - pd.to_numeric(frame["Low"], errors="coerce"),
                    (pd.to_numeric(frame["High"], errors="coerce") - pd.to_numeric(frame["Close"], errors="coerce").shift(1)).abs(),
                    (pd.to_numeric(frame["Low"], errors="coerce") - pd.to_numeric(frame["Close"], errors="coerce").shift(1)).abs()],
                   axis=1).max(axis=1)
    a14 = float(tr.rolling(ATR_PERIOD).mean().iloc[b]) if b >= ATR_PERIOD - 1 else 0.0
    if not np.isfinite(a14) or a14 <= 0:
        a14 = 0.0
    if a14 and abs(p1 - p2) > FEET_MAX_ATR_MULT * a14 + 1e-9:
        problems.append(f"{ctx} 兩腳價差 {abs(p1 - p2):.2f} > {FEET_MAX_ATR_MULT}×ATR14({a14:.2f})")
    # 規則 6（F7）：回踩位必須是先決支撐/阻力
    if det.get("signal_kind"):
        if int(det.get("prior_level_touches") or 0) < PRIOR_LEVEL_TOUCHES:
            problems.append(f"{ctx} prior_level_touches={det.get('prior_level_touches')} < {PRIOR_LEVEL_TOUCHES}")
        if int(det.get("prior_level_touches_before_break") or 0) < 1:
            problems.append(f"{ctx} 無破底日之前的先決觸及")
    # 規則 7：signal_kind 與 reclaim 窗口
    kind = det.get("signal_kind")
    if kind not in ("2B", "reclaim"):
        problems.append(f"{ctx} detail.signal_kind={kind!r} 不是 2B/reclaim")
    else:
        rb = int(det.get("reclaim_bars") or 0)
        if rb > RECLAIM_MAX_BARS:
            problems.append(f"{ctx} reclaim_bars={rb} > reclaim_max_bars={RECLAIM_MAX_BARS}")
    # 規則 3 + 8：頸線曾被「完成突破」→ 形態作廢。
    #   嚴格（預設，keep_reclaimed_neck=false）：不論後來有收回，一律不准上榜；
    #   break_check_all_necklines=true（預設）時，兩腳之間**每一條**擺動頸線都要驗
    #   （起點＝該頸線自己成立的那天，避免把形態誕生前的高低算成突破）；
    #   寬口徑（keep_reclaimed_neck=true）：破而復返可留榜，但必須記 detail.neck_reclaimed。
    mag = BREAK_INVALID_PCT / 100.0 * abs(neck)
    _side = 'bottom' if bottom else 'top'
    _cands = (list(fb.neckline_candidates(frame, a, b, _side))
              if ALL_NECK_CANDIDATES else [(None, neck)])
    _cands = _cands or [(None, neck)]
    if PREV_STRUCTURE:
        _pv = fb.prev_structure_level(frame, a, _side)
        if _pv is not None:
            _cands = list(_cands) + [(None, float(_pv[1]))]
    # 窗口：起點＝形態自身起點（左腳 a），終點＝信號根（trigger/pullback），不是只看破底日之前
    _end = pos.get(str(det.get('trigger_date') or det.get('pullback_date'))) or anchor
    _broken = []
    for _idx, _lvl in _cands:
        _st = max(a, int(start_of_neck(_idx)))
        _i = first_neck_break(cl_arr, _lvl, _side, _end, _st)
        if _i is not None:
            _broken.append((float(_lvl), _i))
    if _broken:
        if STRICT_NECK:
            _txt = ', '.join(f'{x[0]:.2f}({frame["Date"].iloc[x[1]].date()})' for x in _broken[:3])
            problems.append(f"{ctx} 頸線 {_txt} 在破底/破頂日之前已被完成突破 → "
                            f"嚴格口徑（曾被突破過就失效）下該形態不准上榜")
        else:
            tol = (FEET_MAX_ATR_MULT * a14) if a14 else mag
            _lvl0, _i0 = _broken[0]
            back = any((cl_arr[i] <= _lvl0 - tol) if bottom else (cl_arr[i] >= _lvl0 + tol)
                       for i in range(_i0 + 1, min(anchor, len(cl_arr))) if np.isfinite(cl_arr[i]))
            if not back and not det.get("neck_reclaimed"):
                problems.append(f"{ctx} 破底日前頸線已被突破且未收回（{frame['Date'].iloc[_i0]}），"
                                f"但仍上榜且未記 neck_reclaimed")
    # 防線二【課】：頸線相對兩腳均價的深度上限（%、×ATR14 任一超過即不该上榜）
    if _RULES_PROD.get('neck_depth'):
        if not fb.neck_depth_ok(neck, p1, p2, a14, NECK_MAX_DEPTH_PCT, NECK_MAX_DEPTH_ATR):
            _d = abs(abs(float(neck)) - (abs(p1) + abs(p2)) / 2.0)
            problems.append(f"{ctx} 頸線深度 {_d / max((abs(p1)+abs(p2))/2.0, 1e-9) * 100:.1f}%"
                            f"（{_d / a14 if a14 else 0:.1f}×ATR14）超過 neck_max_depth 上限 "
                            f"（{NECK_MAX_DEPTH_PCT}% / {NECK_MAX_DEPTH_ATR}×）→ 跨結構配對不该上榜")
    elif det.get("neck_reclaimed"):
        problems.append(f"{ctx} 頸線從未被完成突破，卻記了 neck_reclaimed=true（標記與判定不一致）")
    # 規則 8 位置判據：觸發根收盤必須仍在形態未完成那一側
    _tol8 = (FEET_MAX_ATR_MULT * a14) if a14 else mag
    _ti = pos.get(str(det.get("trigger_date")))
    if _ti is not None:
        _px = float(cl_arr[_ti])
        if bottom and _px > neck + _tol8:
            problems.append(f"{ctx} 觸發收盤 {_px:.2f} 在雙底頸線 {neck:.2f} 之上（W 已走完）")
        if (not bottom) and _px < neck - _tol8:
            problems.append(f"{ctx} 觸發收盤 {_px:.2f} 在雙頂頸線 {neck:.2f} 之下（M 已走完）")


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
    total_syms = total_orig = total_port = total_prod = 0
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
        prod_all = {}
        for sym, frame in frames.items():
            total_syms += 1
            hits = pb.scan_symbol(sym, frame, CFG)          # 原倉逐欄比對 → legacy 路徑
            for h in pb.scan_symbol(sym, frame, CFG_PROD):  # 榜單實際規則 → production
                k = (h["symbol"], h["direction"], h["pattern"], h["pullback_date"])
                prod_all[k] = h
                check_production_hit(h, frame, failures, f"{w} {sym}/PROD/{h['direction']}")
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
        total_prod += len(prod_all)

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
                if mk.get("role") not in ROLES_ALLOWED:
                    marks_bad.append(f"{sym} {k[1]} legacy mark 缺/非法 role: "
                                     f"{mk.get('role')!r} type={mk.get('type')}")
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
            if len(rcs) < 1 and not narrow and not det.get("box_dropped"):
                marks_bad.append(f"{sym} {k[1]}: 缺整理箱 rect（亦無窄帶 hline 對，且未標 box_dropped）")
            if not any(m.get("color") == "trigger" for m in (h.get("marks") or [])):
                marks_bad.append(f"{sym} {k[1]}: 缺 trigger 標記")
            for ck in ("chip_mid", "chip_top", "chip_lo"):
                if det.get(ck) is not None and not any(
                        m.get("type") == "hline" and m.get("label") == ck for m in hls):
                    marks_bad.append(f"{sym} {k[1]}: 有 {ck} 但缺對應 hline")
            if det.get("flat_lo") is not None and len(rcs) < 2 and not narrow and not det.get("box_dropped"):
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

    # H 項：ALSN 回歸（用 site 快取 K 線重跑 production，驗「曾被突破過就失效」）
    check_alsn_regression(failures)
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
    print(f"pkl 股票數: {total_syms}    原命中: {total_orig}    port 命中(legacy 路徑): {total_port}"
          f"    port 命中(production 規則 2+3): {total_prod}")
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
    print("H 項 ALSN 回歸：雙頂頸線曾被完成突破 → 一律失效"
          f"（嚴格={STRICT_NECK}，全頸線候選={ALL_NECK_CANDIDATES}）")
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
    print("\nALL GREEN：scan 層判定（legacy 路徑）與原 retest_scan 逐欄一致，"
          f"marks 自洽；production {total_prod} 條通過規則 2/3 + role 不變量。")
    sys.exit(0)


if __name__ == "__main__":
    main()
