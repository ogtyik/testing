# -*- coding: utf-8 -*-
"""tools/tune_hk.py — 港版參數校準：VCP 與動量引擎的漏斗 + 敏感度（讀本地 K 線快取，不打網路）。

用途：回答「VCP／動量在港股池裡只有 2 筆，是參數太緊還是本來就稀有」。
做法：
  · 動量：照 scanners/momentum.py 的閘門順序，逐檔記「第一個失敗的規則」，再跑幾組變體數命中。
  · VCP：直接呼叫 detect_vcp（带 stderr_path 收 DEBUG  rejection），把拒絕原因計數；
         再用 HERMES_VCP_* 環境覆蓋跑變體。
輸出：_scratch/tune_YYYYmmddHHMM.md（表格）+ stdout。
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
import glob
import importlib
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from core import hermes_core as hc  # noqa: E402
from core import momentum_lib as ml  # noqa: E402


def load_frames(cache_dir, limit=0):
    frames = {}
    for fp in sorted(glob.glob(os.path.join(cache_dir, "*.json"))):
        try:
            blob = json.load(open(fp, encoding="utf-8"))
        except Exception:
            continue
        f = hc.bars_to_frame(blob.get("bars") or [])
        if f is None:
            continue
        sym = blob.get("symbol") or os.path.basename(fp)[:-5].replace("_", ".")
        frames[sym] = f
        if limit and len(frames) >= limit:
            break
    return frames


# ---------------------------------------------------------------- 動量漏斗
def momentum_funnel(frames, cfg, period, bench):
    """照 scanners/momentum.py 的順序，回傳（命中數, 各閘門失敗計數, 命中樣本）。"""
    mod = importlib.import_module("scanners.momentum")
    fails = collections.Counter()
    hits = []
    for sym, raw in frames.items():
        df = hc.slice_period(hc.select_base(raw, "adjusted"), period)
        if len(df) < int(cfg.get("min_bars", mod.MIN_BARS)):
            fails["根數不足(<MIN_BARS)"] += 1
            continue
        d = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
        close = d["Close"].astype(float)
        atr = ml.atr14(d).astype(float)
        atr_last = float(atr.iloc[-1]) if np.isfinite(atr.iloc[-1]) else 0.0
        if atr_last <= 0:
            fails["ATR 無效"] += 1
            continue
        n_sma = int(cfg.get("trend_sma", mod.TREND_SMA))
        sma = close.rolling(n_sma).mean()
        if not np.isfinite(sma.iloc[-1]):
            fails[f"SMA{n_sma} 算不出（根數不夠）"] += 1
            continue
        if float(close.iloc[-1]) <= float(sma.iloc[-1]):
            fails["收盤在 SMA 之下"] += 1
            continue
        slope = mod._slope_last(sma.tail(int(cfg.get("slope_bars", mod.SLOPE_BARS))).to_numpy())
        if slope <= float(cfg.get("slope_min", mod.SLOPE_MIN)):
            fails["SMA 斜率 ≤0"] += 1
            continue
        wl = int(cfg.get("wave_lookback", mod.WAVE_LOOKBACK))
        price = float(close.iloc[-1])
        high_w = float(d["High"].astype(float).tail(wl).max())
        dist_high = (price / high_w - 1.0) * 100.0
        if dist_high < -float(cfg.get("near_high_max_pct", mod.NEAR_HIGH_MAX_PCT)):
            fails["距 120 日高點太遠"] += 1
            continue
        wp = ml.wave_position(d, direction="long", atr_mult=float(cfg.get("wave_atr_mult", 1.5)),
                              lookback=wl)
        nwav = int(wp["wave_no"])
        if nwav < 1 or nwav > int(cfg.get("max_advance_waves", 2)):
            fails["波段序 0 或 >上限"] += 1
            continue
        cur = wp["cur_extreme"]
        hi_pos = int(cur["pos"])
        w_high = float(cur["price"])
        prev_lows = [p for p in wp["pivots"] if p[0] == "low" and p[1] < hi_pos]
        if not prev_lows:
            fails["找不到波段起點"] += 1
            continue
        w_low = float(prev_lows[-1][2])
        w_low_pos = int(prev_lows[-1][1])
        if w_high <= w_low:
            fails["波段高 ≤ 波段低"] += 1
            continue
        after = d.iloc[hi_pos + 1:]
        if len(after) < int(cfg.get("pullback_min_bars", 3)):
            fails["高點後 0–2 根（正在創高、沒回調）"] += 1
            continue
        if len(after) > int(cfg.get("pullback_max_bars", 40)):
            fails["回調拖太長(>max_bars)"] += 1
            continue
        lows_a = after["Low"].astype(float).to_numpy()
        pb_low = float(lows_a[int(np.argmin(lows_a))])
        depth = (w_high - pb_low) / w_high * 100.0
        if not (float(cfg.get("pullback_depth_min", 3.0)) <= depth <= float(cfg.get("pullback_depth_max", 25.0))):
            fails["回調深度不在帶内"] += 1
            continue
        retrace = (w_high - pb_low) / (w_high - w_low)
        lo_b, hi_b = float(cfg.get("fib_lo", 0.382)), float(cfg.get("fib_hi", 0.618))
        tol = float(cfg.get("fib_tol_pct", 2.0)) / 100.0
        if not (lo_b - tol <= retrace <= hi_b + tol):
            fails["回撤比不在 fib 帶"] += 1
            continue
        if bool(cfg.get("hold_wave_low", True)) and pb_low < w_low - 1e-9:
            fails["跌破波段起點"] += 1
            continue
        up_amt = mod._amt_mean(d.iloc[w_low_pos:hi_pos + 1])
        dn_amt = mod._amt_mean(d.iloc[hi_pos + 1:])
        vol_ratio = (dn_amt / up_amt) if up_amt > 0 else 9.9
        if vol_ratio > float(cfg.get("vol_shrink_max", 0.95)):
            fails["回調沒縮量"] += 1
            continue
        trigger = round(max(float(after["High"].astype(float).max()), price), 4)
        stop = round(pb_low - float(cfg.get("stop_atr_mult", 0.5)) * atr_last, 4)
        target = round(w_high + float(cfg.get("target_fib_ext", 0.618)) * (w_high - w_low), 4)
        risk, reward = trigger - stop, target - trigger
        if risk <= 0 or reward / risk < float(cfg.get("rr_min", 1.0)):
            fails["風報不足"] += 1
            continue
        hits.append((sym, nwav, round(retrace, 3), round(vol_ratio, 2), round(reward / risk, 2)))
    return len(hits), fails, hits


# ---------------------------------------------------------------- VCP 漏斗
def vcp_run(frames, period, env_overrides=None, collect_reasons=False):
    """跑 VCP；env_overrides 用 HERMES_VCP_* 覆蓋參數（重載模組生效）。"""
    for k, v in (env_overrides or {}).items():
        os.environ[k] = str(v)
    for k in ("scanners.vcp",):
        if k in sys.modules:
            del sys.modules[k]
    vcp = importlib.import_module("scanners.vcp")
    reasons = collections.Counter()
    log_path = os.path.join(ROOT, "_scratch", f"_vcp_dbg_{int(time.time()*1000)}.log")
    n = 0
    for sym, raw in frames.items():
        df = hc.slice_period(hc.select_base(raw, "adjusted"), period)
        if len(df) < int(getattr(vcp, "MIN_BARS", 180)):
            reasons["根數不足"] += 1
            continue
        try:
            row = vcp.detect_best_pattern(sym, df, log_path if collect_reasons else None, None)
        except Exception as exc:
            reasons[f"例外:{type(exc).__name__}"] += 1
            continue
        if row:
            n += 1
    if collect_reasons and os.path.exists(log_path):
        for line in open(log_path, encoding="utf-8", errors="replace"):
            if "DEBUG_VCP" in line or "DEBUG_CUP" in line:
                seg = line.split(":", 1)[1].strip() if ":" in line else line.strip()
                key = seg.split("(")[0].strip()[:70]
                reasons[key] += 1
        try:
            os.remove(log_path)
        except Exception:
            pass
    return n, reasons


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cache-dir", default="data/cache/klines")
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--bench-period", default="30mo")
    args = ap.parse_args()
    os.chdir(ROOT)

    cfg = hc.load_config(args.config)
    frames = load_frames(args.cache_dir, args.limit)
    print(f"[load] 快取 K 線 {len(frames)} 檔")
    liq_min = float((cfg.get("liquidity") or {}).get("min_avg20d_hkd", 20_000_000))
    liq_days = int((cfg.get("liquidity") or {}).get("days", 20))
    keep = {s: f for s, f in frames.items() if hc.trailing_avg_dollar_volume(f, liq_days) >= liq_min}
    print(f"[liquidity] 20日均額≥{liq_min/1e4:,.0f} 萬港元 → {len(keep)} 檔")

    bench = ml.fetch_benchmark(str((cfg.get("benchmark") or {}).get("symbol", "2800.HK")),
                               period=args.bench_period,
                               cache_dir=str((cfg.get("benchmark") or {}).get("cache_dir", "data/cache/benchmark")))
    print(f"[benchmark] {(cfg.get('benchmark') or {}).get('symbol')}: "
          f"{'ok ' + str(len(bench)) + ' bars' if bench is not None else 'MISSING'}")

    out = ["# 港版參數校準（VCP / 動量）\n",
           f"樣本：流動性入圍 {len(keep)} 檔｜as-of 最後一根 "
           f"{max(f.index[-1] for f in keep.values()):%Y-%m-%d}｜資料源 騰訊 qfq\n"]
    mcfg = dict((cfg.get("scanners") or {}).get("momentum") or {})
    mperiod = mcfg.get("period", "30mo")

    variants_m = {
        "現行(港版)": {},
        "trend_sma=200(美股口徑)": {"trend_sma": 200},
        "fib_lo=0.382(美股舊值)": {"fib_lo": 0.382},
        "near_high=25": {"near_high_max_pct": 25.0},
        "vol_shrink=1.00": {"vol_shrink_max": 1.00},
        "rr_min=0.8": {"rr_min": 0.8},
        "pb_max_bars=60": {"pullback_max_bars": 60},
        "放寬組合(25/1.00/0.8/60)": {"near_high_max_pct": 25.0, "vol_shrink_max": 1.00,
                                     "rr_min": 0.8, "pullback_max_bars": 60},
    }
    out.append("\n## 動量回調買點\n\n| 變體 | 命中 |")
    out.append("|---|---|")
    first = True
    for name, over in variants_m.items():
        c = dict(mcfg)
        c.update(over)
        n, fails, hits = momentum_funnel(keep, c, mperiod, bench)
        out.append(f"| {name} | {n} |")
        if first:
            out.append("\n**現行變體的閘門漏斗（第一個失敗的規則）**\n\n| 規則 | 檔數 |")
            out.append("|---|---|")
            for k, v in fails.most_common():
                out.append(f"| {k} | {v} |")
            if hits:
                out.append("\n命中例（symbol, 波段序, 回撤, 縮量, RR）：")
                for h in hits[:12]:
                    out.append(f"- {h}")
            first = False
        print(f"[momentum] {name}: {n}")

    vperiod = ((cfg.get("scanners") or {}).get("vcp") or {}).get("period", "10mo")
    variants_v = {
        "現行(港版 vcp_params.yaml)": ({}, True),
        "52週高門檻 0.65": ({"HERMES_VCP_MIN_PRICE_TO_YEAR_HIGH_PCT": 0.65}, False),
        "52週高門檻關掉(0)": ({"HERMES_VCP_MIN_PRICE_TO_YEAR_HIGH_PCT": 0.0}, False),
        "前期上漲門檻 15%": ({"HERMES_VCP_PRIOR_ADVANCE_MIN_PCT": 15.0}, False),
        "形態年齡上限 110 根": ({"HERMES_VCP_PATTERN_MAX_BARS": 110}, False),
        "tight range 12%": ({"HERMES_VCP_TIGHT_RANGE_MAX_PCT": 12.0}, False),
        "段序下限 0.05/0.04/0.03/0.03": ({"HERMES_VCP_MIN_DRAWDOWN_BY_INDEX": "0.05,0.04,0.03,0.03"}, False),
        "放寬組合": ({"HERMES_VCP_MIN_PRICE_TO_YEAR_HIGH_PCT": 0.65,
                      "HERMES_VCP_PRIOR_ADVANCE_MIN_PCT": 15.0,
                      "HERMES_VCP_PATTERN_MAX_BARS": 110,
                      "HERMES_VCP_TIGHT_RANGE_MAX_PCT": 12.0}, False),
    }
    out.append("\n## VCP／杯柄\n\n| 變體 | 命中 |")
    out.append("|---|---|")
    for name, (over, want_reasons) in variants_v.items():
        t0 = time.time()
        n, reasons = vcp_run(keep, vperiod, over, collect_reasons=want_reasons)
        out.append(f"| {name} | {n} |")
        print(f"[vcp] {name}: {n}  ({time.time()-t0:.0f}s)")
        if want_reasons and reasons:
            out.append("\n**現行變體被哪條規則擋掉（DEBUG 計數，同一檔可被多條記錄）**\n")
            out.append("| 拒絕原因 | 次數 |")
            out.append("|---|---|")
            for k, v in reasons.most_common(25):
                out.append(f"| {k} | {v} |")
        # 清掉覆蓋，避免污染下一組
        for k in over:
            os.environ.pop(k, None)

    stamp = time.strftime("%Y%m%d%H%M")
    os.makedirs(os.path.join(ROOT, "_scratch"), exist_ok=True)
    path = os.path.join(ROOT, "_scratch", f"tune_{stamp}.md")
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out) + "\n")
    print(f"[write] {path}")


if __name__ == "__main__":
    main()
