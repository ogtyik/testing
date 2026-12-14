"""tests/verify_vcp_playbook.py — 2026-12-07 playbook 層自測（Phase 1-5）。

覆盖：
  _attach_playbook 直接呼叫：stop_width/chase 計算、verdict 三級（ACTIONABLE/WATCH/REJECTED）、
    VCP n/5 清單、Stage-2 1-7 條件、Base-High AVWAP、部位 shares
  parity 門：_attach_pattern_extras 在 RULES_LEGACY（playbook False）下不掛任何 playbook 欄位；
    CONTRACTION_RULES（playbook True）下掛
用法：python tests/verify_vcp_playbook.py
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

import scanners.vcp as V

FAILURES = []


def check(name: str, cond, extra=""):
    mark = "PASS" if cond else "FAIL"
    print(f"  [{mark}] {name}" + (f"｜got {extra}" if extra and not cond else ""))
    if not cond:
        FAILURES.append(name)


def make_df(tight_top: bool = True, n: int = 300, seed: int = 11) -> pd.DataFrame:
    """300 根强势上升：前段带 ~3% 摆动上升（10→100），tight_top=True 时仅最后 30 根紧致
    （ATR20 遠小於 ATR80——80 根窗口含摆动段 → ATR 收缩成立；若尾端整段紧则比值≈1 不成立）。"""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2025-01-02", periods=n)
    c = np.zeros(n)
    tight_from = n - 30 if tight_top else n
    for i in range(n):
        base = 10 + 90 * (i / (n - 1.0))
        amp = 0.004 if i >= tight_from else 0.03
        noise = 0.001 if i >= tight_from else 0.004
        c[i] = base * (1 + amp * np.sin(i * 0.55) + rng.normal(0, noise))
    high = c * (1 + np.where(np.arange(n) >= tight_from, 0.003, 0.006))
    low = c * (1 - np.where(np.arange(n) >= tight_from, 0.003, 0.006))
    o = np.concatenate([[c[0]], c[:-1]])
    vol = np.full(n, 1_000_000.0)
    return pd.DataFrame({"Date": dates, "Open": o, "High": high, "Low": low,
                         "Close": c, "Volume": vol}).set_index("Date")


def base_row(close: float, pivot: float, stop_ref: float, **over) -> dict:
    row = {
        "symbol": "PBK", "pattern": "VCP", "price": round(close, 2), "pivot": round(pivot, 2),
        "last_contraction_low": round(stop_ref, 4),
        "tight_range_pct_10d": 6.0,
        "contractions": [18.0, 11.0, 7.0],
        "contraction_count": 3,
        "contractions_dated": [
            {"start_date": "d0", "end_date": "d1", "high_price": 1.0, "low_price": 1.0, "low_rise_pct": None},
            {"start_date": "d2", "end_date": "d3", "high_price": 1.0, "low_price": 1.0, "low_rise_pct": 3.0},
            {"start_date": "d4", "end_date": "d5", "high_price": 1.0, "low_price": 1.0, "low_rise_pct": 2.0},
        ],
        "prior_advance_pct": 30.0,
        "volume_feature": "量縮乾淨",
        "pocket_pivot": False,
        "pattern_start_pos": 200,
        "stage": "近突破點",
    }
    row.update(over)
    return row


def main():
    df_tight = make_df(tight_top=True)
    df_swing = make_df(tight_top=False)
    close = float(df_tight["Close"].iloc[-1])

    # ---- 1) ACTIONABLE：停损/追高通过 + 清单 5/5 + Stage2 强 ----
    row = base_row(close, close * 0.99, close * 0.98)
    V._attach_playbook("PBK", row, df_tight, dict(V.CONTRACTION_RULES))
    check("ACTIONABLE verdict", row.get("verdict") == "ACTIONABLE", row.get("verdict"))
    check("stop_width_pct ≈2%", close_enough(row.get("stop_width_pct"), 2.0), row.get("stop_width_pct"))
    check("chase_pct ≈1%", close_enough(row.get("chase_pct"), 1.01), row.get("chase_pct"))
    check("VCP 清单 5/5", row.get("vcp_check_count") == 5, row.get("vcp_check_count"))
    check("Stage2 ≥5/7", (row.get("stage2_count") or 0) >= 5, row.get("stage2_count"))
    check("AVWAP 有值", row.get("base_high_avwap") is not None)
    check("shares 公式", row.get("position_shares") == int(80000 * 0.5 / 100 / (row["price"] * row["stop_width_pct"] / 100)),
          row.get("position_shares"))
    check("audit_note Ready 开头", str(row.get("audit_note", "")).startswith("Ready"), row.get("audit_note"))

    # ---- 2) WATCH：停损 4.5%（>4 cap、<6 硬上限）----
    row2 = base_row(close, close * 0.99, close * 0.955)
    V._attach_playbook("PBK", row2, df_tight, dict(V.CONTRACTION_RULES))
    check("WATCH verdict（stop 4.5%）", row2.get("verdict") == "WATCH", row2.get("verdict"))
    check("WATCH 理由含 stop", "stop" in str(row2.get("audit_note", "")), row2.get("audit_note"))

    # ---- 3) REJECTED：停损 7%（>6% 硬上限）----
    row3 = base_row(close, close * 0.99, close * 0.93)
    V._attach_playbook("PBK", row3, df_tight, dict(V.CONTRACTION_RULES))
    check("REJECTED verdict（stop 7%）", row3.get("verdict") == "REJECTED", row3.get("verdict"))

    # ---- 4) REJECTED：清单 ≤2/5（ATR 未收缩＋量一般＋低点未抬＋深度未递减）----
    row4 = base_row(close, close * 0.99, close * 0.98,
                    volume_feature="一般",
                    contractions=[7.0, 11.0, 18.0],
                    contractions_dated=[
                        {"start_date": "d0", "end_date": "d1", "low_rise_pct": None},
                        {"start_date": "d2", "end_date": "d3", "low_rise_pct": -2.0},
                        {"start_date": "d4", "end_date": "d5", "low_rise_pct": -1.0},
                    ])
    V._attach_playbook("PBK", row4, df_swing, dict(V.CONTRACTION_RULES))
    check("REJECTED verdict（清单 ≤2/5）", row4.get("verdict") == "REJECTED", row4.get("verdict"))
    check("清单计数 ≤2", (row4.get("vcp_check_count") or 9) <= 2, row4.get("vcp_check_count"))

    # ---- 5) parity 门：RULES_LEGACY 不挂 playbook 欄位 ----
    row5 = base_row(close, close * 0.99, close * 0.98)
    V._attach_pattern_extras("PBK", row5, df_tight, V.RULES_LEGACY)
    check("RULES_LEGACY 不挂 verdict", "verdict" not in row5)
    check("RULES_LEGACY 不挂 stop_width_pct", "stop_width_pct" not in row5)
    row6 = base_row(close, close * 0.99, close * 0.98)
    V._attach_pattern_extras("PBK", row6, df_tight, V.CONTRACTION_RULES)
    check("CONTRACTION_RULES 挂 verdict", row6.get("verdict") is not None)

    print()
    if FAILURES:
        print(f"FAILED {len(FAILURES)} 项：{FAILURES}")
        sys.exit(1)
    print("ALL PASS")


def close_enough(a, b, tol=0.05):
    return a is not None and abs(float(a) - float(b)) <= tol


if __name__ == "__main__":
    main()