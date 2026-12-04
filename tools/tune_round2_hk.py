# -*- coding: utf-8 -*-
"""tools/tune_round2_hk.py — 第二輪針對性校準（修掉第一輪 json.dumps(tuple 鍵) 的崩潰）

要回答：
  1) fb／pullback：`zone_hold`（水準帶被收盤擊穿即作廢）在港股是最兇的一條（36→64）。
     港版到底該關掉、還是把「深擊穿」門檻按港股波動放寬？逐檔测：
       zone_hold_deep_pct 3.0 → 4.0 / 5.0、break_invalid_streak 2 → 3、兩者組合。
  2) VCP：港版的 period（10mo）該不該拉到 12/14mo（SMA250 需要更長的預熱與前期上漲段窗口）。
  3) 動量：vol_shrink_max 0.95 vs 1.00、pullback_depth_max 25 vs 28、trend_sma 250 vs 200 的組合。
輸出：_scratch/tune_round2_<stamp>.md
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import collections
import copy
import glob
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from core import hermes_core as hc  # noqa: E402
from core import momentum_lib as ml  # noqa: E402
import scanners.fake_breakout as FB  # noqa: E402
import scanners.pullback as PB  # noqa: E402
import scanners.momentum as MO  # noqa: E402
import scanners.vcp as V  # noqa: E402


def load_liquid(cfg, limit=0):
    frames = {}
    for fp in sorted(glob.glob(os.path.join("data", "cache", "klines", "*.json"))):
        try:
            blob = json.load(open(fp, encoding="utf-8"))
        except Exception:
            continue
        f = hc.bars_to_frame(blob.get("bars") or [])
        if f is None:
            continue
        sym = blob.get("symbol") or os.path.basename(fp)[:-5].replace("_", ".")
        if hc.trailing_avg_dollar_volume(f, int((cfg.get("liquidity") or {}).get("days", 20))) \
                < float((cfg.get("liquidity") or {}).get("min_avg20d_hkd", 20_000_000)):
            continue
        frames[sym] = hc.select_base(f, "adjusted")
        if limit and len(frames) >= limit:
            break
    return frames


def run_engine(mod, frames, base_cfg, period, variants, min_bars):
    rows = []
    for name, over in variants.items():
        cfg = dict(base_cfg)
        cfg.update(over)
        n = 0
        pat = collections.Counter()
        for sym, base in frames.items():
            df = hc.slice_period(base, period)
            if len(df) < min_bars:
                continue
            try:
                got = mod.scan_symbol(sym, df, cfg) or []
            except Exception:
                continue
            for h in got:
                n += 1
                pat[f"{h.get('pattern')}|{h.get('direction')}"] += 1
        rows.append((name, n, dict(pat)))
        print(f"  {name}: {n}", flush=True)
    return rows


def run_vcp(frames, period, variants):
    rows = []
    for name, over in variants.items():
        rules = copy.deepcopy(V.CONTRACTION_RULES)
        rules.update(over)
        n = 0
        pat = collections.Counter()
        for sym, base in frames.items():
            df = hc.slice_period(base, period)
            if len(df) < int(V.MIN_BARS):
                continue
            try:
                row = V.detect_best_pattern(sym, df, None, rules)
            except Exception:
                continue
            if not row:
                continue
            if V.QUALITY_FILTER_ENABLED:
                stage = row.get("stage", "整理末端")
                if (row.get("score") or 0) < V.QUALITY_MIN_SCORE_BY_STAGE.get(stage,
                                                                              V.DEFAULT_QUALITY_MIN_SCORE):
                    continue
            n += 1
            pat[f"{row.get('pattern')}|{row.get('stage')}"] += 1
        rows.append((name, n, dict(pat)))
        print(f"  {name}: {n}", flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    cfg = hc.load_config(args.config)
    frames = load_liquid(cfg, args.limit)
    print(f"[pool] 流動性入圍 {len(frames)} 檔", flush=True)

    fb_cfg = dict(((cfg.get("scanners") or {}).get("fake_breakout") or {}))
    pb_cfg = dict(((cfg.get("scanners") or {}).get("pullback") or {}))
    mo_cfg = dict(((cfg.get("scanners") or {}).get("momentum") or {}))

    ZONE = {
        "現行（deep 3.0 / streak 2）": {},
        "deep 4.0": {"zone_hold_deep_pct": 4.0},
        "deep 5.0": {"zone_hold_deep_pct": 5.0},
        "streak 3": {"break_invalid_streak": 3},
        "deep 4.0 + streak 3": {"zone_hold_deep_pct": 4.0, "break_invalid_streak": 3},
        "deep 4.0 + ATR 上限 1.0": {"zone_hold_deep_pct": 4.0, "feet_max_atr_multiple": 1.0},
    }
    fb_rows = run_engine(FB, frames, fb_cfg, fb_cfg.get("period", "8mo"), ZONE, int(FB.MIN_BARS))
    pb_rows = run_engine(PB, frames, pb_cfg, pb_cfg.get("period", "24mo"), ZONE, int(PB.MIN_BARS))

    vperiod = ((cfg.get("scanners") or {}).get("vcp") or {}).get("period", "10mo")
    vcp_all = []
    for per in ("10mo", "12mo", "14mo"):
        for _nm, n, pat in run_vcp(frames, per, {"現行規則": {}}):
            vcp_all.append((f"period {per}", n, pat))
    # 14mo 再加兩條港版可能需要的放寬
    vcp_all += run_vcp(frames, "14mo", {"14mo + 52週高 0.65": {"min_price_to_year_high_pct": 0.65},
                                        "14mo + 前期上漲段門檻 12%": {"prior_advance_min_pct": 12.0}})

    mo_rows = run_engine(MO, frames, mo_cfg, mo_cfg.get("period", "30mo"), {
        "現行（sma250 / 縮量0.95 / 深28）": {},
        "縮量 1.00": {"vol_shrink_max": 1.00},
        "深度上限 25": {"pullback_depth_max": 25.0},
        "sma200（美股口徑）": {"trend_sma": 200},
        "縮量1.00 + 深度32 + near_high 25": {"vol_shrink_max": 1.00, "pullback_depth_max": 32.0,
                                            "near_high_max_pct": 25.0},
    }, int(MO.MIN_BARS))

    out = [f"# 第二輪校準（港版）｜樣本 {len(frames)} 檔",
           "\n## fake_breakout\n\n| 變體 | 命中 | 形態\|方向 |\n|---|---|---|"]
    out += [f"| {n_} | {n} | {json.dumps(p, ensure_ascii=False)} |" for n_, n, p in fb_rows]
    out.append("\n## pullback\n\n| 變體 | 命中 | 形態\|方向 |\n|---|---|---|")
    out += [f"| {n_} | {n} | {json.dumps(p, ensure_ascii=False)} |" for n_, n, p in pb_rows]
    out.append("\n## VCP（period 掃描）\n\n| 變體 | 命中 | 形態\|階段 |\n|---|---|---|")
    out += [f"| {n_} | {n} | {json.dumps(p, ensure_ascii=False)} |" for n_, n, p in vcp_all]
    out.append("\n## momentum\n\n| 變體 | 命中 | 形態\|方向 |\n|---|---|---|")
    out += [f"| {n_} | {n} | {json.dumps(p, ensure_ascii=False)} |" for n_, n, p in mo_rows]
    os.makedirs("_scratch", exist_ok=True)
    p = os.path.join("_scratch", f"tune_round2_{time.strftime('%Y%m%d%H%M')}.md")
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[write]", p)


if __name__ == "__main__":
    main()
