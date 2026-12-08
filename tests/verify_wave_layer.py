# tests/verify_wave_layer.py — 波浪資訊層自測（2026-12-07）
# 合成幀的 zigzag 樞軸對齊脆弱，故斷言採「枚舉內＋不崩＋雜訊 unconfirmed＋attach 欄位齊」；
# 預測力證據見 _scratch/_wave_test2.py（262 hits forward-return 實測）。
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from core import wave_lib

FAIL = []
ENUM = {"wave3_advance", "wave5_late", "abc_corrective", "impulse_old", "unconfirmed"}


def chk(name, cond, extra=""):
    print(("PASS " if cond else "FAIL ") + name + ("" if cond else f"  got={extra}"))
    if not cond:
        FAIL.append(name)


def frame_from_legs(legs, tail=3, tail_drop=0.06):
    cs = []
    for bars, a, b in legs:
        for k in range(bars):
            cs.append(a + (b - a) * k / max(bars - 1, 1))
    top = cs[-1]
    for k in range(tail):
        cs.append(top * (1 - tail_drop * (k + 1) / tail))
    c = np.array(cs, dtype=float)
    rng = np.random.default_rng(7)
    c = c * (1 + rng.normal(0, 0.002, len(c)))
    return c * 1.004, c * 0.996, c


h, l, c = frame_from_legs([(70, 8, 10), (10, 10, 14), (6, 14, 12.2), (14, 12.2, 18), (7, 18, 16.9), (12, 16.9, 20.3)])
lay = wave_lib.wave_layer(h, l, c)
chk("五浪状 frame stage 在枚舉內", lay["stage"] in ENUM, lay)
chk("agreed 為 bool", isinstance(lay["agreed"], bool), lay)
chk("alert 與 stage 一致", (lay["alert"] == "浪完成警戒") == (lay["stage"] == "wave5_late")
    and (lay["alert"] == "調整觀察") == (lay["stage"] == "abc_corrective"), lay)

rng = np.random.default_rng(3)
cn = 100 * np.cumprod(1 + rng.normal(0, 0.01, 200))
hn = cn * (1 + np.abs(rng.normal(0, 0.004, 200)))
ln = cn * (1 - np.abs(rng.normal(0, 0.004, 200)))
lay3 = wave_lib.wave_layer(hn, ln, cn)
chk("雜訊 frame stage=unconfirmed", lay3["stage"] == "unconfirmed", lay3)

import combine as CB  # noqa: E402

dates = [f"2026-{m:02d}-{d:02d}" for m in (1, 2, 3, 4, 5, 6) for d in range(1, 29)][:len(c)]
hh = {"symbol": "T", "trigger_date": dates[-1]}
klines = {"T": {"dates": dates, "h": list(h), "l": list(l), "c": list(c)}}
CB.attach_wave(hh, klines)
det = hh.get("detail") or {}
chk("attach_wave 寫入 wave_stage（枚舉內）", det.get("wave_stage") in ENUM, det)
chk("attach_wave 寫入 agreed/alert 欄", "wave_agreed" in det and "wave_alert" in det, det)

hh2 = {"symbol": "T", "trigger_date": dates[-1]}
CB.attach_wave(hh2, {"T": {"dates": dates[:40], "h": list(h[:40]), "l": list(l[:40]), "c": list(c[:40])}})
chk("短 frame 不寫 wave 欄", "wave_stage" not in (hh2.get("detail") or {}), hh2)

# 2026-12-08 複核 MINOR 修復：short 方向鏡像——下跌幀＋direction="short" 應還原出與上行幀 long 相同 stage5
lay_s = wave_lib.wave_layer([-x for x in l], [-x for x in h], [-x for x in c], direction="short")
chk("short 鏡像 stage5 與 long 上行幀一致", lay_s["stage5"] == lay["stage5"], (lay["stage5"], lay_s["stage5"]))

print("FAILURES:", FAIL if FAIL else "none")
sys.exit(1 if FAIL else 0)