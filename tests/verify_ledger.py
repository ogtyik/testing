"""tests/verify_ledger.py — 信号台账自测（合成数据，免下载、免 site）。

覆盖：前瞻收益/方向调整、MFE/MAE、止损与目标先触（同根算止损）、未到期状态、
K 線快取合併（不重复 bar、重疊價格漂移整檔替換）、分組統計（勝率/共振分桶）、
端到端 update 產出 signals.jsonl / outcomes.json / report.md。

用法：python tests/verify_ledger.py
"""
from __future__ import annotations

import json
import os
import shutil
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
sys.path.insert(0, os.path.join(REPO, "scripts"))

import ledger as L  # noqa: E402

FAILS: list[str] = []
N = [0]


def check(name: str, cond, extra=""):
    N[0] += 1
    if not cond:
        FAILS.append(f"{name}｜{extra}")


def mk_kline(n=80, start_px=10.0, step=0.05, with_dip=False):
    dates = [f"2025-{1 + (i // 28):02d}-{1 + (i % 28):02d}" for i in range(n)]
    c = [round(start_px + step * i, 4) for i in range(n)]
    o = [round(x * 0.999, 4) for x in c]
    h = [round(x * 1.01, 4) for x in c]
    lo = [round(x * 0.99, 4) for x in c]
    if with_dip:                     # 第 12 根深跌 → 觸發止損
        lo[12] = round(c[12] * 0.80, 4)
    return {"symbol": "AAA", "dates": dates, "o": o, "h": h, "l": lo, "c": c,
            "v": [1_000_000] * n, "ma200": [None] * n}


def t_outcome():
    kl = mk_kline()
    rec = {"symbol": "AAA", "direction": "做多", "signal_date": kl["dates"][10],
           "stop": round(kl["c"][10] * 0.97, 4), "target": round(kl["c"][10] * 1.05, 4)}
    out = L.compute_outcome(rec, kl, [5, 10, 20], 20)
    check("matured 狀態", out["status"] == "matured", out)
    check("r5 為正（上升序列）", out["r5"] and out["r5"] > 0, out)
    check("r20 > r5", out["r20"] > out["r5"], out)
    check("MAE 為負、MFE 為正", out["mae"] < 0 < out["mfe"], out)
    check("先到目標（一路上漲）", out.get("target_first") is True, out)

    rec_short = dict(rec, direction="做空")
    o2 = L.compute_outcome(rec_short, kl, [5, 10, 20], 20)
    check("做空報酬取負號", o2["r5"] < 0, o2)

    kl2 = mk_kline(with_dip=True)
    rec2 = dict(rec, stop=round(kl2["c"][10] * 0.97, 4))
    o3 = L.compute_outcome(rec2, kl2, [5, 20], 20)
    check("先到止損", o3.get("stop_first") is True and o3.get("target_first") is False, o3)

    rec_open = dict(rec, signal_date=kl["dates"][-3])
    o4 = L.compute_outcome(rec_open, kl, [5, 20], 20)
    check("未到期 → open 且 r20 為 None", o4["status"] == "open" and o4.get("r20") is None, o4)

    o5 = L.compute_outcome(dict(rec, signal_date="1999-01-01"), kl, [5], 5)
    check("找不到 bar → no_bar", o5["status"] == "no_bar", o5)


def t_cache(tmp):
    kl_dir = os.path.join(tmp, "site", "data", "klines")
    cache = os.path.join(tmp, "ledger", "klines")
    os.makedirs(kl_dir, exist_ok=True)
    kl = mk_kline(60)
    p = os.path.join(kl_dir, "AAA.json")
    json.dump(kl, open(p, "w", encoding="utf-8"))
    L.merge_kline_cache(kl_dir, cache)
    one = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("首次合併長度", len(one["dates"]) == 60, len(one["dates"]))

    # 第二次：同一份（沒有新 bar）不應追加
    L.merge_kline_cache(kl_dir, cache)
    again = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("重複合併不重複 bar", again["dates"] == one["dates"])

    # 第三份：多 2 根
    kl2 = mk_kline(62)
    json.dump(kl2, open(p, "w", encoding="utf-8"))
    L.merge_kline_cache(kl_dir, cache)
    three = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("只追加新 bar", len(three["dates"]) == 62, len(three["dates"]))
    check("追加後無重複日期", len(set(three["dates"])) == len(three["dates"]))

    # 復權漂移：整檔替換
    kl3 = mk_kline(62)
    kl3["c"] = [round(x * 0.9, 4) for x in kl3["c"]]
    json.dump(kl3, open(p, "w", encoding="utf-8"))
    L.merge_kline_cache(kl_dir, cache)
    four = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("重疊價格漂移 >0.5% → 整檔替換", abs(four["c"][0] - kl3["c"][0]) < 1e-6,
          (four["c"][0], kl3["c"][0]))

    # 2026-12-14 回歸：快取（750 根上限）比 site（2y）長時，仍要按日期接上新 bar。
    # 舊實作用索引對齊（start=len(old) > len(new)）→ 新 bar 直接被丟掉，快取再也長不大。
    site_short = {k: (v[-40:] if isinstance(v, list) else v) for k, v in kl3.items()}
    extra_date = "2025-12-31"
    site_short["dates"] = site_short["dates"] + [extra_date]
    for col in ("o", "h", "l", "c"):
        site_short[col] = site_short[col] + [round(site_short[col][-1] * 1.01, 4)]
    site_short["v"] = site_short["v"] + [1_000_000]
    site_short["ma200"] = site_short["ma200"] + [None]
    json.dump(site_short, open(p, "w", encoding="utf-8"))
    L.merge_kline_cache(kl_dir, cache)
    five = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("快取比 site 長時仍接上新 bar", five["dates"][-1] == extra_date
          and len(five["dates"]) == len(kl3["dates"]) + 1, (five["dates"][-1], len(five["dates"])))
    check("接上新 bar 後無重複日期", len(set(five["dates"])) == len(five["dates"]))

    # site 比快取舊 → 不動
    older = {k: (v[-10:] if isinstance(v, list) else v) for k, v in kl3.items()}
    json.dump(older, open(p, "w", encoding="utf-8"))
    L.merge_kline_cache(kl_dir, cache)
    six = json.load(open(os.path.join(cache, "AAA.json"), encoding="utf-8"))
    check("site 比快取舊 → 快取不縮水", len(six["dates"]) == len(five["dates"]), len(six["dates"]))


def t_stats():
    rows = []
    for k, (score_pct, conf, ret) in enumerate([(95, 3, 4.0), (92, 2, 2.0), (40, 1, -3.0),
                                                (30, 1, -1.0), (85, 3, 5.0)]):
        rows.append({"signal_date": "2025-01-02", "scanner": "momentum", "direction": "做多",
                     "band": "50m_plus", "confluence_count": conf, "score_pct": score_pct,
                     "rank_pct": 88,
                     "out": {"status": "matured", "r5": ret, "r10": ret, "r20": ret,
                             "stop_first": False, "target_first": True}})
    md, rep = L.build_report(rows, [5, 10, 20], {"generated_at_utc": "x", "asof": "2025-01-02",
                                                 "signals": 5, "matured": 5, "cache_symbols": 1})
    hi = rep["by_score_pct"].get("90-100")
    lo = rep["by_score_pct"].get("<50")
    check("高分桶勝率 100%", hi and hi["r20"]["win"] == 100.0, hi)
    check("低分桶勝率 0%", lo and lo["r20"]["win"] == 0.0, lo)
    check("共振 3+ 桶存在", "3+" in rep["by_confluence"], list(rep["by_confluence"]))
    check("報告含表格", "| 分組 |" in md and "按共振引擎數" in md, md[:80])


def t_e2e(tmp):
    site = os.path.join(tmp, "site2")
    kl_dir = os.path.join(site, "data", "klines")
    os.makedirs(kl_dir, exist_ok=True)
    kl = mk_kline(70)
    json.dump(kl, open(os.path.join(kl_dir, "AAA.json"), "w", encoding="utf-8"))
    hits = [{"id": "momentum-001-AAA", "scanner": "momentum", "symbol": "AAA",
             "direction": "做多", "pattern": "動量回調買點（第1波段）",
             "trigger_date": kl["dates"][20], "score": 88, "score_pct": 90.0,
             "confluence_count": 2, "levels": {"stop": kl["c"][20] * 0.95,
                                               "target": kl["c"][20] * 1.10},
             "momentum": {"rank_pct": 85}}]
    json.dump({"meta": {"as_of_trade_date": kl["dates"][-1], "run_stamp": "test"},
               "summary": {}, "hits": hits},
              open(os.path.join(site, "data", "results.json"), "w", encoding="utf-8"))
    led = os.path.join(tmp, "ledger2")
    ns = type("NS", (), {"site": site, "ledger": led, "horizons": [5, 10, 20], "window": 20,
                         "config": os.path.join(REPO, "config", "scan_config.yaml"),
                         "dry_run": False})()
    L.cmd_update(ns)
    sig = L.read_jsonl(os.path.join(led, "signals.jsonl"))
    check("端到端寫入 1 筆信號", len(sig) == 1, len(sig))
    out = L.read_json(os.path.join(led, "outcomes.json"), {})
    check("端到端 outcome 已到期", list(out.values())[0]["status"] == "matured", out)
    check("報告檔存在", os.path.exists(os.path.join(led, "report.md")))
    check("report.json 有 overall", "overall" in L.read_json(os.path.join(led, "report.json"), {}))
    # 第二輪同一份 → 不重複
    L.cmd_update(ns)
    check("冪等：重跑不新增信號", len(L.read_jsonl(os.path.join(led, "signals.jsonl"))) == 1)


def main() -> int:
    t_outcome()
    t_stats()
    tmp = tempfile.mkdtemp(prefix="ledger_test_")
    try:
        t_cache(tmp)
        t_e2e(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"[verify_ledger] {N[0]} checks, {len(FAILS)} failed")
    for f in FAILS:
        print("  [FAIL]", f)
    print("ALL PASS" if not FAILS else "FAILED")
    return 0 if not FAILS else 1


if __name__ == "__main__":
    raise SystemExit(main())
