# -*- coding: utf-8 -*-
"""tools/tune_vcp_hk.py — VCP 港版規則消融（用 rules dict 覆蓋，不用環境變數）。

上一版（tune_hk.py）的 VCP 段有兩個問題，已在這裡修掉：
  1) DEBUG log 目錄不存在 → 475 檔被 FileNotFoundError 吃掉，_baseline 誤報 0 筆；
  2) `min_price_to_year_high_pct` 沒有 HERMES_ 環境入口（只有 yaml），
     所以「52 週高 0.65」那幾個變體其實是空跑。
這裡直接拿 scanners.vcp.CONTRACTION_RULES 複製成 rules，再逐條覆蓋傳進 detect_best_pattern。

用法：python tools/tune_vcp_hk.py [--limit N]
輸出：_scratch/tune_vcp_<stamp>.md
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
import scanners.vcp as V  # noqa: E402

VARIANTS = {
    "現行（港版＝美股 production 值）": {},
    # --- 門檻類：放寬 ---
    "52 週高門檻 0.75→0.65": {"min_price_to_year_high_pct": 0.65},
    "52 週高門檻關掉": {"min_price_to_year_high_pct": 0.0},
    "線下股 52 週高門檻 0.55→0（不設限）": {"min_price_to_year_high_pct_below_ma": 0.0},
    "前期上漲段門檻 20%→12%": {"prior_advance_min_pct": 12.0},
    "形態年齡 25–75 → 25–110 根": {"pattern_max_bars": 110},
    "最後盤整區高度 10%→14%": {"final_base_max_pct": 14.0},
    "tight range 10%→14%": {"tight_range_max_pct": 14.0},
    "段序下限 0.05/0.05/0.03/0.03 → 0.04/0.03/0.03/0.02":
        {"min_drawdown_by_index": [0.04, 0.03, 0.03, 0.02]},
    "回撤上限 25%→35%": {"max_drawdown": 0.35},
    "上升腿最小漲幅 15%→10%": {"upleg_min_gain_pct": 10.0},
    "突破放量 1.3×→1.0×": {"breakout_vol_multiplier": 1.0},
    "口袋樞紐加分關掉": {"pocket_pivot": False},
    # --- 結構規則逐條關掉（看哪條在港股池咬得最兇；鍵名＝CONTRACTION_RULES 的鍵）---
    "關：上升腿 0.618 不得跌破 3 天": {"fib618_held": False},
    "關：收縮低點遞升": {"rising_lows": False},
    "關：收縮後位置遞升": {"rising_highs": False},
    "關：收縮不破上腿低點": {"holds_upleg_low": False},
    "關：上腿必須接在前一段收縮之後": {"upleg_from_prev": False},
    "關：形態不得跌破前期上漲段低點": {"pattern_above_prior_advance": False},
    "關：收縮後要有盤整區": {"final_base": False},
    "關：形態年齡門": {"pattern_age": False},
    "關：形態前須有上漲段": {"prior_advance": False},
    "關：每段收縮前必須先有上漲腿": {"upleg": False},
    "關：深度嚴格遞減（連幅度門檻）": {"strict_decreasing": False, "decreasing": False},
    "全部結構規則關（最鬆對照）": {
        "fib618_held": False, "rising_lows": False, "rising_highs": False,
        "holds_upleg_low": False, "upleg_from_prev": False, "pattern_above_prior_advance": False,
        "final_base": False, "pattern_age": False, "prior_advance": False, "upleg": False,
        "strict_decreasing": False, "decreasing": False, "disjoint": False},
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    cfg = hc.load_config(args.config)
    period = ((cfg.get("scanners") or {}).get("vcp") or {}).get("period", "10mo")
    frames = load_liquid(cfg, args.limit)
    print(f"[pool] 流動性入圍 {len(frames)} 檔｜period {period}")

    rows = []
    for name, over in VARIANTS.items():
        rules = copy.deepcopy(V.CONTRACTION_RULES)
        rules.update(over)
        n, examples = 0, []
        for sym, base in frames.items():
            df = hc.slice_period(base, period)
            if len(df) < int(V.MIN_BARS):
                continue
            try:
                row = V.detect_best_pattern(sym, df, None, rules)
            except Exception as exc:
                continue
            if not row:
                continue
            if V.QUALITY_FILTER_ENABLED:
                stage = row.get("stage", "整理末端")
                if (row.get("score") or 0) < V.QUALITY_MIN_SCORE_BY_STAGE.get(stage,
                                                                              V.DEFAULT_QUALITY_MIN_SCORE):
                    continue
            n += 1
            if len(examples) < 6:
                examples.append(f"{sym}({row.get('pattern')}/{row.get('stage')}/{row.get('score')})")
        rows.append((name, n, examples))
        print(f"  {name}: {n}")

    out = [f"# VCP 港版規則消融｜樣本 {len(frames)} 檔｜period {period}",
           f"\n基線＝美股 production 結構規則全開。逐條放寬/關閉後命中數：\n",
           "\n| 變體 | 命中 | 例 |", "|---|---|---|"]
    for name, n, ex in rows:
        out.append(f"| {name} | {n} | {'、'.join(ex)} |")
    os.makedirs("_scratch", exist_ok=True)
    p = os.path.join("_scratch", f"tune_vcp_{time.strftime('%Y%m%d%H%M')}.md")
    open(p, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("[write]", p)


if __name__ == "__main__":
    main()
