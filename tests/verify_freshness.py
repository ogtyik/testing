"""新鮮度口徑自測（港版）：交易日口徑 vs 日曆天口徑、發布閘判定（純本地，不聯網）。

守的是 2026-12-25 美股那輪的同型事故，港版是同一份邏輯：
    基準（2800.HK）走到 12-24、個股全停在 12-21，但「日曆天 ≤4」判成新鮮 → 整輪不重抓 →
    看板日期卡住卻照樣發布。修完後必須同時滿足：
    1. 落後 3 個交易日 → 判 stale（要重抓）
    2. 與基準同日 → 判 fresh（0 請求）
    3. 抓不到基準 → 退回日曆天，不會把整個快取打成 stale
    4. combine 的閘：落後 > max_sessions_behind 要擋；缺基準不擋

用法：python tests/verify_freshness.py
"""
import os
import sys
import tempfile
from datetime import date, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd

from core import hermes_core as hc

CHECKS = []


def ck(name, cond, extra=""):
    CHECKS.append((name, bool(cond), extra))


# 港股基準：12-24 半日市收、12-25 聖誕休市
REF_DAYS = [d.date() for d in pd.bdate_range("2026-11-02", "2026-12-24")]


def bars(last="2026-12-21", n=40):
    ds = [d for d in REF_DAYS if d <= date.fromisoformat(last)][-n:]
    return [[d.strftime("%Y-%m-%d"), 1.0, 1.0, 1.0, 1.0, 1000.0] for d in ds]


# ---- 1. 交易日口徑 ----
lag = bars("2026-12-21")
ck("最後一根 = 12-21", hc._bars_last_date(lag) == date(2026, 12, 21))
ck("缺 3 個交易日 = 3", hc.missing_sessions(date(2026, 12, 21), REF_DAYS) == 3)
# 舊版口徑＝日曆天：12-25 當天看 12-21 剛好 4 天 → `<=4` 判新鮮（這就是要修的誤判）
ck("12-25 視角日曆天 = 4 天（舊版判新鮮）",
   (date(2026, 12, 25) - date(2026, 12, 21)).days == 4)
ck("交易日口徑判 stale", hc._cache_is_fresh("x.json", lag, 0.0, 4, ref_dates=REF_DAYS) is False)
ck("容忍 3 根時才 fresh",
   hc._cache_is_fresh("x.json", lag, 0.0, 4, ref_dates=REF_DAYS, max_missing_sessions=3) is True)

# ---- 2. 與基準同日 = fresh ----
same = bars("2026-12-24")
ck("同日 0 缺", hc.missing_sessions(date(2026, 12, 24), REF_DAYS) == 0)
ck("同日判 fresh", hc._cache_is_fresh("x.json", same, 0.0, 0, ref_dates=REF_DAYS) is True)

# ---- 3. 沒有基準 → 退回日曆天；再沒有 → mtime ----
old = bars("2026-11-20")
ck("無基準走日曆天 stale", hc._cache_is_fresh("x.json", old, 0.0, 4) is False)
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "0001.HK.json")
    hc._cache_write(p, "0001.HK", old)
    ck("無基準無日曆天 → mtime 新鮮", hc._cache_is_fresh(p, old, 6.0, 0) is True)

# ---- 4. 發布閘 ----
ck("閘：落後 3 根要擋", hc.sessions_behind("2026-12-21", "2026-12-24") == 3)
ck("閘：落後 1 根放行", hc.sessions_behind("2026-12-23", "2026-12-24") == 1)
ck("閘：同日放行", hc.sessions_behind("2026-12-24", "2026-12-24") == 0)
ck("閘：榜單比基準新不擋", hc.sessions_behind("2026-12-24", "2026-12-21") == 0)
ck("閘：缺基準不判", hc.sessions_behind("2026-12-21", None) is None)
ck("閘：缺 as_of 不判", hc.sessions_behind("", "2026-12-24") is None)

# ---- 5. 基準索引清洗 ----
idx = pd.DatetimeIndex(["2026-12-24", "2026-12-22", "2026-12-24", "2026-12-23"])
ck("索引去重+排序", hc.ref_dates_from_index(idx) ==
   [date(2026, 12, 22), date(2026, 12, 23), date(2026, 12, 24)])
ck("帶時區索引可用", hc.ref_dates_from_index(idx.tz_localize("Asia/Hong_Kong"))[-1] == date(2026, 12, 24))
ck("空索引 → 空清單", hc.ref_dates_from_index(None) == [])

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
