"""scanners.momentum — 第 5 引擎：動量回調買點（日線級別）。

來源與口徑（逐條標出【課】=照動量掃描器/使用者明示，【未】=我定的工程數字，全部可在 config 調）：
  【課】momentum_rank_scanner.py:30-40     標的池＝Nasdaq Trader 清單；流動性＝20 日均額 ≥ 20M
                                          港版改成：HKEX ListOfSecurities 池；流動性＝20 日均成交額 ≥ 2000 萬港元
  【課】momentum_rank_scanner.py:420-430   REL20/60/120＝個股區間報酬 − 基準區間報酬（港版基準＝盈富基金 2800.HK）
  【課】momentum_rank_scanner.py:529-530   Rank = 0.2·20R + 0.4·60R + 0.4·120R（百分位排名）
  【課】momentum_rank_scanner.py:465-514   長天期均線與「最近 20 根的線性回歸斜率」、High120、VWAP120
                                          港版：均線用 SMA250（港股慣用 250 日線，美股版是 200）
  【課】使用者（2026-12-02）               「超過第二個波段的不要做」＋「買點要是回調，不是追高」

分工（重要）：
  本檔只算「不需要全池」的東西：趨勢、位置、波段序、回調結構、量能、觸發/止損/目標。
  20R/60R/120R/Rank 的百分位與 cat1–cat4 歸屬、`rank_min` 過濾，全部在 combine 做——
  worker 是一檔一档跑的，在 worker 裡算百分位會變成只看 shard 內樣本的錯排名。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core import momentum_lib as ml

DEFAULT_PERIOD = "30mo"
MIN_BARS = 280                       # 港版：SMA250 要 250 根，再留 20 根算斜率 + 緩衝（美股版 220）

TREND_SMA = 250                      # 【課→港】港股用 250 日線（美股版 200）
SLOPE_BARS = 20                      # 【課】polyfit 最近 20 根 SMA250
WAVE_LOOKBACK = 120                  # 【課】波段窗口對齊 High120/VWAP120
WAVE_ATR_MULT = 1.5                  # 【未】折線翻轉門檻＝1.5×ATR14
MAX_WAVES = 2                        # 【課】使用者：超過第二個波段不做
PB_DEPTH_MIN = 3.0                   # 【未】淺過 3% 不算回調
PB_DEPTH_MAX = 25.0                  # 【未】深過 25% 已是反轉不是回調
FIB_LO = 0.236                       # 2026-12-03 美股版放寬（原 0.382）；港版沿用並在 config 覆寫
FIB_HI = 0.618
FIB_TOL_PCT = 2.0                    # 【未】帶的上下容忍
VOL_SHRINK_MAX = 0.95                # 【未】回調期均額 ≤ 上漲期均額 ×0.95（美股版同值；港版用真實成交額）
NEAR_HIGH_MAX_PCT = 20.0             # 【未】收盤距 120 日高 ≤20%（美股版實測 12% 太緊 → 0 筆）
SLOPE_MIN = 0.0                      # 【課】SMA250 斜率 > 0
PB_MIN_BARS = 3                      # 【未】回調至少 3 根（單根不算回調）
PB_MAX_BARS = 40                     # 【未】回調太久就不是回調了
STOP_ATR = 0.5                       # 【未】止損＝回調低 −0.5×ATR14
TARGET_EXT = 0.618                   # 【課】目標＝波段高 +0.618×波段高
RR_MIN = 1.0                         # 【未】風報下限。實測：目標用「波段高 +0.618×波段高」、
                                     #   止損用「回調低 −0.5×ATR14」時，回撤 0.382 的標準回調 R/R≈1.2、
                                     #   回撤 0.618 只有≈0.9；1.5 會把帶内上半部全殺掉（415 檔×18 as-of 0 筆）


def _amt_mean(part: pd.DataFrame) -> float:
    """一段区間的平均成交額。
    港版優先直接用來源的 Amount（港幣成交額）——復權價 × 成交量會被除權除息扭曲，
    港股高股息標的（如 0005 匯豐）這塊誤差可達數個百分點。沒有 Amount 才退回 Close×Volume。"""
    if part is None or part.empty:
        return 0.0
    if "Amount" in part.columns:
        a = part["Amount"].astype(float)
        if float(a.sum()) > 0:
            return float(a.mean())
    return float((part["Close"].astype(float) * part["Volume"].astype(float)).mean())


def _slope_last(vals: np.ndarray) -> float:
    if len(vals) < 2:
        return 0.0
    x = np.arange(len(vals), dtype=float)
    try:
        return float(np.polyfit(x, vals, 1)[0])
    except Exception:
        return 0.0


def _vwap(df: pd.DataFrame, n: int):
    tail = df.tail(n)
    if len(tail) < n:
        return None
    vol = tail["Volume"].astype(float)
    tot = float(vol.sum())
    if tot <= 0:
        return None
    return float((tail["Close"].astype(float) * vol).sum() / tot)


def _dstr(idx, pos: int) -> str:
    try:
        v = idx[pos]
        return v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else str(v)[:10]
    except Exception:
        return None


def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict | None = None,
                bench: pd.DataFrame | None = None) -> list:
    """回傳 hit list（可空）。cfg＝scan_config.yaml 的 scanners.momentum 段；
    bench＝基準（港版 2800.HK）的 OHLCV（有就順帶算 REL20/60/120 放 detail，沒有就留 None）。"""
    cfg = cfg or {}
    if df is None or len(df) < MIN_BARS:
        return []
    d = df.dropna(subset=["Open", "High", "Low", "Close"]).copy()
    if len(d) < MIN_BARS or "Volume" not in d.columns:
        return []
    close = d["Close"].astype(float)
    idx = d.index
    atr = ml.atr14(d).astype(float)
    atr_last = float(atr.iloc[-1])
    if not np.isfinite(atr_last) or atr_last <= 0:
        return []

    # ---- 趨勢與位置（【課】SMA250／斜率／距 120 日高點）----
    n_sma = int(cfg.get("trend_sma", TREND_SMA))
    sma = close.rolling(n_sma).mean()
    if not np.isfinite(sma.iloc[-1]) or float(close.iloc[-1]) <= float(sma.iloc[-1]):
        return []
    slope = _slope_last(sma.tail(int(cfg.get("slope_bars", SLOPE_BARS))).to_numpy())
    if slope <= float(cfg.get("slope_min", SLOPE_MIN)):
        return []
    wl = int(cfg.get("wave_lookback", WAVE_LOOKBACK))
    price = float(close.iloc[-1])
    high_w = float(d["High"].astype(float).tail(wl).max())
    dist_high_pct = (price / high_w - 1.0) * 100.0
    if dist_high_pct < -float(cfg.get("near_high_max_pct", NEAR_HIGH_MAX_PCT)):
        return []
    vwap_w = _vwap(d, wl)

    # ---- 波段序（【課】使用者：超過第二個波段不做）----
    wp = ml.wave_position(d, direction="long", atr_mult=float(cfg.get("wave_atr_mult", WAVE_ATR_MULT)),
                          lookback=wl)
    nwav = int(wp["wave_no"])
    mx = int(cfg.get("max_advance_waves", MAX_WAVES))
    if nwav < 1 or nwav > mx:
        return []
    cur = wp["cur_extreme"]
    hi_pos = int(cur["pos"])
    w_high = float(cur["price"])
    # 該波段起點＝hi_pos 之前最近的那個低點 pivot
    prev_lows = [p for p in wp["pivots"] if p[0] == "low" and p[1] < hi_pos]
    if not prev_lows:
        return []
    w_low_pos, w_low = int(prev_lows[-1][1]), float(prev_lows[-1][2])
    if w_high <= w_low:
        return []

    # ---- 回調結構（從波段高點之後算起，必須落在 0.382–0.618 且不破波段起點）----
    after = d.iloc[hi_pos + 1:]
    if len(after) < int(cfg.get("pullback_min_bars", PB_MIN_BARS)):
        return []
    # 回調拖超過 pullback_max_bars 根＝那已不是「這一筆回調」（多半變成長期盤整或已走出下一波），
    # 直接拒；不去 tail 截一段假回調。
    if len(after) > int(cfg.get("pullback_max_bars", PB_MAX_BARS)):
        return []
    lows_a = after["Low"].astype(float).to_numpy()
    highs_a = after["High"].astype(float).to_numpy()
    o_lo = int(np.argmin(lows_a))
    o_hi = int(np.argmax(highs_a))
    pb_low = float(lows_a[o_lo])
    pb_high = float(highs_a[o_hi])
    pb_low_pos = int(after.index.get_loc(after.index[o_lo])) if not hasattr(after.index[o_lo], "strftime") else hi_pos + 1 + o_lo
    pb_low_date = _dstr(idx, hi_pos + 1 + o_lo)
    pb_high_date = _dstr(idx, hi_pos + 1 + o_hi)
    depth_pct = (w_high - pb_low) / w_high * 100.0
    if not (float(cfg.get("pullback_depth_min", PB_DEPTH_MIN)) <= depth_pct
            <= float(cfg.get("pullback_depth_max", PB_DEPTH_MAX))):
        return []
    retrace = (w_high - pb_low) / (w_high - w_low)
    lo_b, hi_b = float(cfg.get("fib_lo", FIB_LO)), float(cfg.get("fib_hi", FIB_HI))
    tol = float(cfg.get("fib_tol_pct", FIB_TOL_PCT)) / 100.0
    if not (lo_b - tol <= retrace <= hi_b + tol):
        return []
    if bool(cfg.get("hold_wave_low", True)) and pb_low < w_low - 1e-9:
        return []

    # ---- 回調期縮量 ----
    up_leg = d.iloc[w_low_pos:hi_pos + 1]
    dn_leg = d.iloc[hi_pos + 1:]
    up_amt = _amt_mean(up_leg)
    dn_amt = _amt_mean(dn_leg)
    vol_ratio = (dn_amt / up_amt) if up_amt > 0 else 9.9
    if vol_ratio > float(cfg.get("vol_shrink_max", VOL_SHRINK_MAX)):
        return []

    # ---- 觸發／止損／目標 ----
    trigger = round(max(pb_high, price), 4)
    stop = round(pb_low - float(cfg.get("stop_atr_mult", STOP_ATR)) * atr_last, 4)
    target = round(w_high + float(cfg.get("target_fib_ext", TARGET_EXT)) * (w_high - w_low), 4)
    risk, reward = trigger - stop, target - trigger
    if risk <= 0 or reward / risk < float(cfg.get("rr_min", RR_MIN)):
        return []
    rr = round(reward / risk, 2)

    fib618 = round(w_high - hi_b * (w_high - w_low), 4)
    signal_date = _dstr(idx, len(d) - 1)
    triggered = price >= trigger * 0.999
    stage = "已觸發（收盤到位）" if triggered else "回調中（等收盤過回調高點）"
    rel = ml.rel_to_benchmark(d, bench)

    score = round(60.0
                  + min(12.0, max(0.0, slope / atr_last) * 60.0)
                  + (10.0 - min(10.0, abs(retrace - 0.5) * 20.0))
                  + (6.0 if vol_ratio <= 0.7 else 3.0 if vol_ratio <= float(cfg.get("vol_shrink_max", VOL_SHRINK_MAX)) else 0.0)
                  + min(8.0, max(0.0, rr - 1.0) * 4.0)
                  + (5.0 if dist_high_pct >= -4.0 else 0.0)
                  + (4.0 if price > float(sma.iloc[-1]) * 1.10 else 0.0), 1)

    marks = [
        {"type": "path", "role": "wave_leg",
         "pts": [[_dstr(idx, w_low_pos), round(w_low, 4)], [_dstr(idx, hi_pos), round(w_high, 4)]],
         "label": f"第{nwav}波段 上漲 {(w_high / w_low - 1.0) * 100:.1f}%｜{_dstr(idx, w_low_pos)}→{_dstr(idx, hi_pos)}",
         "color": "structure"},
        {"type": "rect", "role": "pullback",
         "d1": _dstr(idx, hi_pos), "d2": pb_low_date, "p1": round(pb_low, 4), "p2": round(w_high, 4),
         "label": f"回調 {depth_pct:.1f}%（回撤 {retrace:.3f}）｜{_dstr(idx, hi_pos)}→{pb_low_date}",
         "color": "structure"},
        {"type": "hline", "role": "fib", "p": fib618, "d1": _dstr(idx, hi_pos), "d2": None,
         "label": f"0.618 回撤 {fib618:.2f}", "color": "fib"},
        {"type": "hline", "role": "trigger", "p": trigger, "d1": pb_high_date, "d2": None,
         "label": f"觸發（回調高點）{trigger:.2f}", "color": "trigger"},
        {"type": "hline", "role": "stop", "p": stop, "d1": pb_low_date, "d2": None,
         "label": f"止損 {stop:.2f}（回調低 −{cfg.get('stop_atr_mult', STOP_ATR)}×ATR14）", "color": "stop"},
        {"type": "hline", "role": "target", "p": target, "d1": _dstr(idx, hi_pos), "d2": None,
         "label": f"目標 {target:.2f}（+{cfg.get('target_fib_ext', TARGET_EXT)}×波段高）", "color": "target"},
        {"type": "point", "role": "pullback_low", "d": pb_low_date, "p": round(pb_low, 4),
         "label": f"回調低 {pb_low:.2f} {pb_low_date}", "color": "structure", "shape": "dot"},
        {"type": "point", "role": "top_point", "d": _dstr(idx, hi_pos), "p": round(w_high, 4),
         "label": f"波段高 {w_high:.2f} {signal_date and _dstr(idx, hi_pos)}", "color": "structure", "shape": "dot"},
        {"type": "vline", "role": "note", "d": signal_date,
         "label": f"第{nwav}個上漲波段（上限 {mx}）｜縮量 {vol_ratio:.2f}×｜風報 {rr}", "color": "note"},
    ]

    detail = {
        "symbol": symbol, "pattern": f"動量回調買點（第{nwav}波段）", "direction": "做多",
        "date": signal_date, "stage": stage, "score": score,
        "wave_no": nwav, "wave_max": mx,
        "wave_chain": wp["chain"],
        "wave_low_date": _dstr(idx, w_low_pos), "wave_low": round(w_low, 4),
        "wave_high_date": _dstr(idx, hi_pos), "wave_high": round(w_high, 4),
        "wave_gain_pct": round((w_high / w_low - 1.0) * 100.0, 2),
        "wave_bars": int(hi_pos - w_low_pos),
        "pullback_low_date": pb_low_date, "pullback_low": round(pb_low, 4),
        "pullback_high_date": pb_high_date, "pullback_high": round(pb_high, 4),
        "pullback_bars": int(len(after)), "pullback_depth_pct": round(depth_pct, 2),
        "retrace_ratio": round(retrace, 3), "fib_band": [lo_b, hi_b],
        "vol_ratio": round(vol_ratio, 3), "atr14": round(atr_last, 4),
        "sma250": round(float(sma.iloc[-1]), 4), "sma250_slope": round(slope, 6),
        "dist_to_high_pct": round(dist_high_pct, 2), "high_120": round(high_w, 4),
        "vwap120": None if vwap_w is None else round(vwap_w, 4),
        "rel20": rel.get("rel20"), "rel60": rel.get("rel60"), "rel120": rel.get("rel120"),
        "trigger": trigger, "stop": stop, "target": target, "risk_reward": rr,
        "zone": (f"回調 {depth_pct:.1f}% 落在 {lo_b}-{hi_b} 帶（實測回撤 {retrace:.3f}）"
                 f" / 不破波段低 {w_low:.2f} / 縮量 {vol_ratio:.2f}× / 距 120 日高 {dist_high_pct:+.1f}%"),
        "logic": ("動量回調買點：收盤在 SMA250 上且斜率>0、距 120 日高點 ≤"
                  f"{cfg.get('near_high_max_pct', NEAR_HIGH_MAX_PCT)}%、120 根内第 {nwav} 個上漲波段"
                  f"（上限 {mx}，超過不做）、回調 {depth_pct:.1f}% 落在 {lo_b}-{hi_b} 回撤帶且不破波段起點、"
                  f"回調期均額 {vol_ratio:.2f}×上漲期"),
    }
    hit = {"symbol": symbol, "scanner": "momentum",
           "pattern": detail["pattern"],
           # 方向欄一律用「做多／做空」：看板的方向勾選框是 做多/做空，寫成 "long" 會被
           # render() 的 `!f.dirs.has(h.direction)` 直接濾掉（動量列會整列消失）。
           "direction": "做多", "date": signal_date,
           "price": round(price, 4), "score": score, "stage": stage,
           "detail": detail, "marks": marks,
           "levels": {"stop": stop, "trigger": trigger, "target": target, "fib618": fib618,
                      "wave_low": round(w_low, 4), "wave_high": round(w_high, 4),
                      "sma250": round(float(sma.iloc[-1]), 4)},
           "pullback_date": pb_low_date, "confirm_date": signal_date,
           "event_date": _dstr(idx, hi_pos),
           "trigger_date": signal_date if triggered else None}
    return [hit]


def get_list_filters() -> dict:
    """榜單門檻（rank_min 等）要用全池百分位，放在 combine；這裡回 {}。"""
    return {}
