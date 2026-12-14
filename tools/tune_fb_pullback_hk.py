# -*- coding: utf-8 -*-
"""tools/tune_fb_pullback_hk.py — 假突破／回踩（回抽）在港版的規則消融。

要回答的問題：港版舊倉（hk-fake-break-out-scanner / hk-pullback-buy）在 2026-12-03 那輪
給出 127 組（code,方向）命中，新版只留 36 組，差在哪條規則？逐條關掉看看。
（注意：舊倉用 Yahoo 不復權、舊倉的雙頂/雙底配對只要求相隔 ≥20 根，沒有
 頸線失效、水準帶被打穿、先決支撐等條件，所以差距主要是規則嚴度，不是資料日期。）

用法：python tools/tune_fb_pullback_hk.py [--limit N]
輸出：_scratch/tune_fbpb_<stamp>.md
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
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
os.chdir(ROOT)

from core import hermes_core as hc  # noqa: E402
import scanners.fake_breakout as FB  # noqa: E402
import scanners.pullback as PB  # noqa: E402
import importlib

FB_VARIANTS = {
    "現行（港版＝美股 production）": {},
    "關：先決支撐必須被觸及過（F7）": {"require_prior_level": False},
    "關：頸線曾被突破就失效（留收回例外）": {"keep_reclaimed_neck": True},
    "關：水準帶被收盤擊穿即作廢（規則10）": {"zone_hold": False},
    "關：只算完成突破（規則8）": {"pattern_completed_invalidates": False},
    "放寬：兩腳價差 3%→4.5%": {"feet_max_level_diff_pct": 4.5},
    "放寬：兩腳價差 ATR 上限 0.5→1.0": {"feet_max_atr_multiple": 1.0},
    "放寬：頸線突破失效門檻 2%→4%": {"break_invalid_pct": 4.0},
    "放寬：兩腳間隔 15–80 → 10–120": {"feet_min_bars": 10, "feet_max_bars": 120},
    "放寬：收復窗口 12→30 根": {"reclaim_max_bars": 30},
    "放寬：箱體最小波幅 3→1.5×ATR": {"box_min_atr_multiple": 1.5},
    "全部放寬（舊倉粗口徑對照）": {
        "require_prior_level": False, "keep_reclaimed_neck": True, "zone_hold": False,
        "pattern_completed_invalidates": False, "feet_max_level_diff_pct": 4.5,
        "feet_max_atr_multiple": 1.0, "break_invalid_pct": 4.0,
        "feet_min_bars": 10, "feet_max_bars": 120, "reclaim_max_bars": 60,
        "box_min_atr_multiple": 1.5},
}

PB_VARIANTS = {
    "現行（港版＝美股 production）": {},
    "關：第二波段上限（max_advance_waves）": {"max_advance_waves": 99},
    "關：先決支撐（F7）": {"require_prior_level": False},
    "關：頸線失效（嚴格）": {"keep_reclaimed_neck": True},
    "關：水準帶擊穿作廢": {"zone_hold": False},
    "放寬：兩腳價差 3.5%→5%": {"feet_max_level_diff_pct": 5.0},
    "放寬：兩腳價差 ATR 0.5→1.0": {"feet_max_atr_multiple": 1.0},
    "放寬：收復窗口 12→30": {"reclaim_max_bars": 30},
    "放寬：箱體高度 12%→18%": {"box_max_height_pct": 18.0, "box_core_max_pct": 8.0},
    "放寬：箱體要觸邊 3→0 次": {"box_min_touches": 0, "box_min_touches_each": 0},
    "全部放寬（舊倉粗口徑對照）": {
        "max_advance_waves": 99, "require_prior_level": False, "keep_reclaimed_neck": True,
        "zone_hold": False, "feet_max_level_diff_pct": 5.0, "feet_max_atr_multiple": 1.0,
        "reclaim_max_bars": 60, "box_max_height_pct": 18.0, "box_core_max_pct": 8.0,
        "box_min_touches": 0, "box_min_touches_each": 0},
}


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


def run(mod, frames, base_cfg, period, variants, min_bars):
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
        print(f"  {name}: {n}")
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    cfg = hc.load_config(args.config)

    frames = load_liquid(cfg, args.limit)
    print(f"[pool] 流動性入圍 {len(frames)} 檔")
    fb_cfg = dict(((cfg.get("scanners") or {}).get("fake_breakout") or {}))
    pb_cfg = dict(((cfg.get("scanners") or {}).get("pullback") or {}))

    fb_rows = run(FB, frames, fb_cfg, fb_cfg.get("period", "8mo"), FB_VARIANTS, int(FB.MIN_BARS))
    pb_rows = run(PB, frames, pb_cfg, pb_cfg.get("period", "24mo"), PB_VARIANTS, int(PB.MIN_BARS))

    out = [f"# 假突破／回踩 港版規則消融｜樣本 {len(frames)} 檔",
           "\n## fake_breakout（命中筆數，含做多／做空）\n\n| 變體 | 命中 | 形態分布 |", "|---|---|---|"]
    for name, n, pat in fb_rows:
        out.append(f"| {name} | {n} | {json.dumps(pat, ensure_ascii=False)} |")
    out.append("\n## pullback（回踩／回抽提醒）\n\n| 變體 | 命中 | 形態分布 |", "|---|---|---|")
    for name, n, pat in pb_rows:
        out.append(f"| {name} | {n} | {json.dumps(pat, ensure_ascii=False)} |")
    os.makedirs("_scratch", exist_ok=True)
    p = os.path.join("_scratch", f"tune_fbpb_{time.strftime('%Y%m%d%H%M')}.md")
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[write]", p)


if __name__ == "__main__":
    main()
