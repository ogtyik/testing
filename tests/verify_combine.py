"""combine 純函式自測：score_percentile / annotate_confluence（不入 CI 網路，純本地）。

用法：python tests/verify_combine.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import combine

CHECKS = []


def ck(name, cond, extra=""):
    CHECKS.append((name, bool(cond), extra))


def mk(sym, sc, dirn, date, score=50):
    return {"symbol": sym, "scanner": sc, "direction": dirn,
            "trigger_date": date, "score": score}


# ---- score_percentile ----
s = [10.0, 20.0, 30.0, 40.0]
ck("pct 最高分=100", combine.score_percentile(40, s) == 100.0)
ck("pct 最低分=25", combine.score_percentile(10, s) == 25.0)
ck("pct 中位=50", combine.score_percentile(20, s) == 50.0)
ck("pct 空榜 None", combine.score_percentile(5, []) is None)
ck("pct 同分取上界", combine.score_percentile(20, [10, 20, 20, 30]) == 75.0)

# ---- annotate_confluence ----
hits = [mk("AAA", "pullback", "long", "2026-01-05"),
        mk("AAA", "bottom_base", "long", "2026-01-06"),
        mk("AAA", "vcp", "long", "2026-03-01")]
n_conf, n_cfl0 = combine.annotate_confluence(hits, 3)
ck("共振：窗口內 2 引擎", hits[0]["confluence_count"] == 2, hits[0]["confluence_count"])
ck("共振：引擎清單含自己", hits[0]["confluence_engines"] == ["pullback", "bottom_base"],
   hits[0]["confluence_engines"])
ck("共振：窗口外不計", hits[2]["confluence_count"] == 1, hits[2]["confluence_count"])
ck("共振：計數=2 筆", n_conf == 2, n_conf)

hits2 = [mk("BBB", "pullback", "long", "2026-02-02"),
         mk("BBB", "head_shoulder", "short", "2026-02-03")]
n_conf2, n_cfl = combine.annotate_confluence(hits2, 3)
ck("衝突：多空標記", hits2[0].get("conflict") is True and hits2[1].get("conflict") is True)
ck("衝突：對方引擎", hits2[0]["conflict_engines"] == ["head_shoulder"])
ck("衝突：計數=2 筆", n_cfl == 2, n_cfl)
ck("衝突不算共振", n_conf2 == 0, n_conf2)
ck("detail 有 confluence", hits2[0]["detail"]["confluence"]["count"] == 1)
ck("detail 有 conflict", hits2[0]["detail"]["conflict"]["engines"] == ["head_shoulder"])

# 同引擎同日多筆不算共振
hits3 = [mk("CCC", "pullback", "long", "2026-04-01"), mk("CCC", "pullback", "long", "2026-04-01")]
combine.annotate_confluence(hits3, 3)
ck("同引擎不共振", all(h["confluence_count"] == 1 for h in hits3))

# 缺信號日不炸、不共振
hits4 = [{"symbol": "DDD", "scanner": "vcp", "direction": "long"}]
combine.annotate_confluence(hits4, 3)
ck("缺日期安全", hits4[0]["confluence_count"] == 1)

bad = [n for n, ok, _ in CHECKS if not ok]
for n, ok, extra in CHECKS:
    print(("PASS " if ok else "FAIL ") + n + ("" if ok else f"  -> {extra}"))
print(f"\n{len(CHECKS) - len(bad)}/{len(CHECKS)} PASS")
sys.exit(1 if bad else 0)
