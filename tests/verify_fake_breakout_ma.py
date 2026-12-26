"""fake_breakout 的 MA250 壓制項「真的算得出來嗎」（純本地，不聯網）。

2026-12-26 的教訓：這一項一度被判成「空轉」（理由：fake_breakout.period=8mo≈168 根 <
250+20=270 根），於是把 period 抬到 14mo。實際上位置分**不吃 period 這個窗口**：
`btdt_long_period()` 會回傳 position.long_period(2y)，worker 據此多切一份長 frame 只餵
position 區塊（命中判定仍在 8mo 短切片）——2y≈480 根，遠超 270。A/B 30 檔實測
8mo 與 14mo 的命中、分數、pos_f_ma 完全一致，因此 period 已回退 8mo。

本腳本守住真正的不變式：
1. `_ma_pressure()` 的邊界行為（根數不足回 {}、足夠回四欄、250 日均值正確）
2. `btdt_long_period()` 真的回一個夠長的窗口（worker 才拿得到長 frame）
3. 該窗口的月數 × 20 ≥ ma_period + ma_slope_bars（含真實日曆切片複驗）
4. 配置鍵在 position 子塊下（頂層讀不到——這正是上次誤判的成因）

用法：python tests/verify_fake_breakout_ma.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

from core import hermes_core as hc
from scanners import fake_breakout as fb

CHECKS = []


def ck(name, cond, extra=""):
    CHECKS.append((name, bool(cond), extra))


def frame(n=520, start="2024-06-03"):
    idx = pd.bdate_range(start, periods=n)
    c = 100 + np.arange(n, dtype=float) * 0.10 + np.sin(np.arange(n) / 7.0) * 2.0
    return pd.DataFrame({"Open": c, "High": c * 1.01, "Low": c * 0.99,
                         "Close": c, "Volume": np.full(n, 1e6), "Amount": c * 1e6}, index=idx)


cfg = hc.load_config("config/scan_config.yaml")
sc = (cfg.get("scanners", {}) or {}).get("fake_breakout", {}) or {}
pos = sc.get("position") or {}

# ---- 0. 鍵的位置（上次誤判的成因：頂層 sc.get('ma_period') 是 None）----
ck("ma_period 在 position 子塊、不在頂層", sc.get("ma_period") is None and pos.get("ma_period") is not None)
ma_period = int(pos.get("ma_period", 200))
slope_bars = int(pos.get("ma_slope_bars", 20))
need = ma_period + slope_bars
ck(f"ma_period={ma_period} 是港版 250 口徑", ma_period == 250)

# ---- 1. _ma_pressure 邊界 ----
short = frame(200)
ck("根數 < need → 空 dict", fb._ma_pressure(short, len(short) - 1, 100.0, "做空",
                                            period=ma_period, slope_bars=slope_bars) == {})
long = frame(520)
ma = fb._ma_pressure(long, len(long) - 1, float(long["Close"].iloc[-1]), "做空",
                     period=ma_period, slope_bars=slope_bars)
ck("根數足夠 → 有 ma200/ma_score", bool(ma) and "ma200" in ma and "ma_score" in ma)
ck(f"ma200 是 {ma_period} 日均值", abs(ma.get("ma200", 0) - float(long["Close"].tail(ma_period).mean())) < 0.01)

# ---- 2. worker 拿到的長 frame 真的夠長 ----
lp = fb.btdt_long_period(sc)
ck("btdt_long_period 回非空（worker 才會多切長 frame）", bool(lp), repr(lp))
months = hc.PERIOD_MONTHS.get(str(lp))
ck(f"long_period={lp} 在 PERIOD_MONTHS 裡", months is not None)
if months is not None:
    ck(f"{lp}（{months} 月 ×20 ≈ {int(months) * 20} 根）≥ 需要 {need} 根",
       int(months) * 20 >= need, f"{int(months) * 20} < {need}")
    n = len(hc.slice_period(frame(700), str(lp)))
    ck(f"真實切片 {n} 根 ≥ {need}", n >= need, f"{n} < {need}")
    # 位置分實際用的就是這份 frame：在同一份切片上直接算，必須有值
    cut = hc.slice_period(frame(700), str(lp))
    got = fb._ma_pressure(cut, len(cut) - 1, float(cut["Close"].iloc[-1]), "做多",
                          period=ma_period, slope_bars=slope_bars)
    ck("長 frame 上 _ma_pressure 有值（=沒有空轉）", bool(got))

# ---- 3. period 只管形態窗口，不該被當成 MA 的根數來源 ----
ck("period 回到 8mo（掃描窗口不被誤拉長）",
   str(sc.get("period")) == "8mo", str(sc.get("period")))

print()
bad = 0
for name, ok, extra in CHECKS:
    print(("  ok  " if ok else "  FAIL") + f" {name}" + (f"  [{extra}]" if extra and not ok else ""))
    bad += 0 if ok else 1
print(f"\n{len(CHECKS) - bad}/{len(CHECKS)} passed")
if bad:
    print("FAILED")
    raise SystemExit(1)
print("ALL PASS")
