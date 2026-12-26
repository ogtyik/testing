"""新鮮度口徑自測：交易日口徑 vs 日曆天口徑、以及發布前硬閘的判定（純本地，不聯網）。

守的是 2026-12-25 那輪的 bug：
    SPY 基準 12-24、個股全部停在 12-21，但 4 天日曆天容差判成「新鮮」→ 0 次請求 →
    榜單 as_of 卡在 12-21 卻照樣發布。修完後必須能同時滿足：
    1. 落後 3 個交易日 → 判 stale（要補增量）
    2. 與基準同日 → 判 fresh（0 請求）
    3. 抓不到基準時 → 退回日曆天口徑，不會把整個快取打成 stale
    4. combine 的閘：落後 > max_sessions_behind 要擋；沒基準不擋

用法：python tests/verify_freshness.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import pandas as pd

from core import kline_cache as kc

CHECKS = []


def ck(name, cond, extra=""):
    CHECKS.append((name, bool(cond), extra))


REF = pd.bdate_range("2026-11-02", "2026-12-24")      # 基準：12-25 休市，最後一根 12-24


def bars(last, n=30, base=100.0):
    idx = pd.DatetimeIndex([d for d in REF if d <= pd.Timestamp(last)])[-n:]
    c = base + np.arange(len(idx), dtype=float) * 0.5
    return pd.DataFrame({"Open": c, "High": c + 1, "Low": c - 1, "Close": c,
                         "AdjClose": c, "Volume": np.full(len(idx), 1e6)}, index=idx)


# ---- 1. 交易日口徑 ----
lag = bars("2026-12-21")
ck("缺 3 個交易日 = 3", kc.missing_sessions(lag.index[-1], REF) == 3)
ck("日曆天口徑誤判為新鮮（重現舊 bug）",
   kc.is_fresh(lag, freshness_days=4, today="2026-12-25") is True)
ck("交易日口徑判 stale", kc.is_fresh(lag, freshness_days=4, today="2026-12-25",
                                ref_index=REF) is False)
ck("容忍 3 根時才 fresh", kc.is_fresh(lag, ref_index=REF, max_missing_sessions=3) is True)

# ---- 2. 與基準同日 = fresh、0 請求 ----
same = bars("2026-12-24")
ck("同日 0 缺", kc.missing_sessions(same.index[-1], REF) == 0)
ck("同日判 fresh", kc.is_fresh(same, ref_index=REF, max_missing_sessions=0) is True)
# 12-25 當天（休市）看：最後一根 12-24 距今 1 天，日曆天也 fresh
ck("假日視角日曆天 fresh", kc.is_fresh(same, freshness_days=4, today="2026-12-25") is True)

# ---- 3. 沒有基準 → 退回日曆天（不會把整庫打成 stale）----
ck("無基準走日曆天 fresh", kc.is_fresh(same, freshness_days=4, today="2026-12-26") is True)
old = bars("2026-11-20")
ck("無基準走日曆天 stale", kc.is_fresh(old, freshness_days=4, today="2026-12-26") is False)

# ---- 4. partition 三分 ----
with tempfile.TemporaryDirectory() as d:
    kc.write(d, "LAG", lag)
    kc.write(d, "OK", same)
    fresh, stale, absent = kc.partition(["LAG", "OK", "NONE"], d, freshness_days=99,
                                        ref_index=REF)
    ck("partition: 有基準時 freshness_days 不起作用", list(fresh) == ["OK"] and list(stale) == ["LAG"])
    ck("partition: 無快取進 absent", absent == ["NONE"])
    fresh2, stale2, absent2 = kc.partition(["LAG", "OK"], d, freshness_days=1,
                                           today="2026-12-26")
    ck("partition: 無基準時退回日曆天（兩檔都超 1 天）",
       list(fresh2) == [] and len(stale2) == 2)

# ---- 5. combine 的發布閘 ----
ck("閘：落後 3 根要擋", kc.sessions_behind("2026-12-21", "2026-12-24") == 3 > 1)
ck("閘：落後 1 根放行", kc.sessions_behind("2026-12-23", "2026-12-24") == 1)
ck("閘：同日放行", kc.sessions_behind("2026-12-24", "2026-12-24") == 0)
ck("閘：榜單比基準新不擋", kc.sessions_behind("2026-12-24", "2026-12-21") == 0)
ck("閘：缺基準不判", kc.sessions_behind("2026-12-21", None) is None)
ck("閘：缺 as_of 不判", kc.sessions_behind("", "2026-12-24") is None)

# ---- 6. 基準索引髒資料要能容錯 ----
ck("帶時區的基準索引可用",
   kc.is_fresh(lag, ref_index=pd.DatetimeIndex(REF).tz_localize("UTC")) is False)
ck("重複/亂序索引可用",
   kc.is_fresh(lag, ref_index=list(REF[::-1]) + [REF[-1]]) is False)
ck("空索引回退日曆天",
   kc.is_fresh(same, freshness_days=4, today="2026-12-25", ref_index=[]) is True)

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
