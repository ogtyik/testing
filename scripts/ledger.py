"""ledger — 信號台账 + 自動戰績（2026-12-14）。

為什麼要它：看板每輪都是「覆蓋式」產出，昨天的榜今天就不見了，沒有任何東西能回答
「這套掃描器到底準不準」「分數高的、共振多的，成功率是不是真的更高」。台账把每輪
信號落成不可變的紀錄，並用自帶的 K 線快取回填前瞻收益，輸出分組戰績。

產出（全部在倉庫裡，不上看板）：
  data/ledger/signals.jsonl      每筆信號一行（首次出現時寫入，之後不改）
  data/ledger/outcomes.json      id → 前瞻結果（每輪重算/續算）
  data/ledger/klines/<SYM>.json  台账自帶的 K 線快取（跨輪累積，上限 750 根）
  data/ledger/report.md / .json  分組戰績（按日／引擎／分數分位／共振次數／動量分桶）

用法：
  python scripts/ledger.py update --site site --ledger data/ledger
  python scripts/ledger.py report --ledger data/ledger
  python scripts/ledger.py update --site site --ledger data/ledger --dry-run

口徑：
  · 基準價＝信號日收盤；報酬＝(第 T 根收盤/信號日收盤−1)×100，做空取負號。
  · MFE/MAE ＝ 信號日之後 outcome_window 根內的最大有利/不利偏移（%）。
  · 止損/目標先觸：逐根檢查 low<=stop / high>=target；同一根同時觸及算止損（保守）。
  · 全部只用信號日之後的 K 線，沒有 look-ahead。
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import statistics as stats
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MAX_CACHE_BARS = 750          # 台账 K 線快取上限（更舊的 bars 丟掉；結果已存在 outcomes.json）
KEEP_BARS_AFTER = 5           # 合併時保留的重疊根數，用來對齊/校正

BUCKETS_SCORE = [(0, 50), (50, 75), (75, 90), (90, 100.01)]
BUCKETS_RANK = [(0, 60), (60, 75), (75, 90), (90, 100.01)]
BUCKETS_CONF = [(1, 1), (2, 2), (3, 99)]


# ---------------------------------------------------------------- IO

def read_jsonl(path: str) -> list[dict]:
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return out


def write_jsonl(path: str, rows: list[dict]) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")


def read_json(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        return json.load(open(path, encoding="utf-8"))
    except Exception:
        return default


def write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=1, sort_keys=True)
        fh.write("\n")


# ---------------------------------------------------------------- K 線快取

def merge_kline_cache(site_klines_dir: str, cache_dir: str) -> int:
    """把本次 site/data/klines 併進台账快取；回傳更新的檔數。

    只往後接（不改歷史 bar），並在重疊區做一次一致性校驗（收盤價差 >0.5% 就整檔重寫，
    多半是復權因子變動——前復權序列每次除權都會縮放歷史值）。
    """
    os.makedirs(cache_dir, exist_ok=True)
    n = 0
    for path in glob.glob(os.path.join(site_klines_dir, "*.json")):
        try:
            new = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        sym = new.get("symbol") or os.path.basename(path).split(".")[0].rstrip("~")
        if not new.get("dates"):
            continue
        dst = os.path.join(cache_dir, f"{sym}.json")
        old = read_json(dst, None)
        merged = None
        if not old or not old.get("dates"):
            merged = new
        else:
            od, nd = old["dates"], new["dates"]
            if nd[-1] < od[-1]:
                continue                     # 這份 site 比快取還舊：沒有新資訊
            if od[-1] in nd and old.get("c"):
                # 2026-12-14：用「日期對齊」而非「索引對齊」。快取上限 750 根、site 只給
                # 2y（約 500 根），索引對齊在快取比 site 長之後就會整個錯位（新 bar 被丟掉）。
                i = len(nd) - 1 - nd[::-1].index(od[-1])
                oc, nc = old["c"][-1], (new.get("c") or [None] * (i + 1))[i]
                drift = abs(nc / oc - 1.0) if oc and nc else None
                if drift is not None and drift > 0.005:
                    merged = new               # 前復權重算會縮放歷史值 → 整檔替換
                elif i == len(nd) - 1:
                    continue                   # 重疊末日沒有新 bar
                else:
                    merged = {k: (list(old.get(k) or []) + list(new.get(k) or [])[i + 1:])
                              for k in ("dates", "o", "h", "l", "c", "v", "ma200")}
                    merged["symbol"] = sym
            else:
                # 舊快取最後一根不在新檔裡（中間有缺口／site 換了復權口徑）→ 用新檔，
                # 寧可丟歷史也不拼接出假的連續序列。
                merged = new
        if not merged or not merged.get("dates"):
            continue
        # 裁到上限（保留最近 MAX_CACHE_BARS 根）
        for k in ("dates", "o", "h", "l", "c", "v", "ma200"):
            merged[k] = (merged.get(k) or [])[-MAX_CACHE_BARS:]
        write_json(dst, merged)
        n += 1
    return n


def load_cache(cache_dir: str) -> dict[str, dict]:
    out = {}
    for path in glob.glob(os.path.join(cache_dir, "*.json")):
        kl = read_json(path, None)
        if kl and kl.get("dates"):
            out[kl.get("symbol") or os.path.basename(path).split(".")[0]] = kl
    return out


# ---------------------------------------------------------------- 信號

def _first_target(levels: dict):
    t = (levels or {}).get("target")
    if t is not None:
        return t
    for x in (levels or {}).get("targets") or []:
        if isinstance(x, dict) and x.get("price") is not None:
            return x["price"]
    return None


def signal_id(h: dict) -> str:
    return "|".join(str(x) for x in (h.get("scanner"), h.get("symbol"), h.get("direction"),
                                     h.get("pattern"), (h.get("trigger_date") or h.get("pullback_date")
                                                        or h.get("confirm_date") or "")[:10]))


def make_record(h: dict, run_stamp: str, asof: str) -> dict:
    lv = h.get("levels") or {}
    m = h.get("momentum") or {}
    return {
        "id": signal_id(h),
        "first_seen_run": run_stamp,
        "first_seen_asof": asof,
        "scanner": h.get("scanner"),
        "symbol": h.get("symbol"),
        "direction": h.get("direction"),
        "pattern": h.get("pattern"),
        "signal_date": (h.get("trigger_date") or h.get("pullback_date")
                        or h.get("confirm_date") or "")[:10],
        "score": h.get("score"),
        "score_pct": h.get("score_pct"),
        "confluence_count": h.get("confluence_count"),
        "confluence_engines": h.get("confluence_engines"),
        "conflict": bool(h.get("conflict")),
        "rank_pct": m.get("rank_pct"),
        "momentum_category": m.get("momentum_category"),
        "band": h.get("band"),
        "adv": h.get("avg_20d_dollar_volume"),
        "price": h.get("price"),
        "stop": lv.get("stop"),
        "target": _first_target(lv),
        "entry_date": h.get("entry_date"),
        "entry_price_next_open": h.get("entry_price_next_open"),
        "entry_status": h.get("entry_status"),
        "dedup_key": h.get("dedup_key"),
    }


def compute_outcome(rec: dict, kl: dict, horizons: list[int], window: int) -> dict:
    dates = kl.get("dates") or []
    c = kl.get("c") or []
    h_ = kl.get("h") or []
    l_ = kl.get("l") or []
    sd = rec.get("signal_date")
    if not dates or not c or not sd or sd not in dates:
        return {"status": "no_bar"}
    i = dates.index(sd)
    sign = -1.0 if rec.get("direction") == "做空" else 1.0
    base = float(c[i]) if c[i] else None
    if not base:
        return {"status": "no_bar"}
    out = {"status": "open", "signal_bar": i, "last_bar": dates[-1],
           "bars_since": len(dates) - 1 - i}
    for n in horizons:
        out[f"r{n}"] = (round((float(c[i + n]) / base - 1.0) * 100.0 * sign, 3)
                        if i + n < len(c) and c[i + n] else None)
    w = min(window, len(c) - 1 - i)
    if w > 0:
        hs = [float(x) for x in h_[i + 1:i + 1 + w] if x]
        ls = [float(x) for x in l_[i + 1:i + 1 + w] if x]
        if hs and ls:
            if sign > 0:
                out["mfe"] = round((max(hs) / base - 1.0) * 100.0, 3)
                out["mae"] = round((min(ls) / base - 1.0) * 100.0, 3)
            else:
                out["mfe"] = round((base - min(ls)) / base * 100.0, 3)
                out["mae"] = round((base - max(hs)) / base * 100.0, 3)
    if i + max(horizons) < len(c):
        out["status"] = "matured"
    # 止損/目標先觸（逐根）
    stop, target = rec.get("stop"), rec.get("target")
    if (stop is not None and target is not None and w > 0
            and len(h_) > i and len(l_) > i):
        for k in range(i + 1, min(i + 1 + w, len(h_), len(l_))):
            hi, lo = float(h_[k] or 0), float(l_[k] or 0)
            hit_stop = (lo <= float(stop)) if sign > 0 else (hi >= float(stop))
            hit_tgt = (hi >= float(target)) if sign > 0 else (lo <= float(target))
            if hit_stop:          # 同根同時觸及 → 算止損（保守）
                out["stop_first"] = True
                out["target_first"] = False
                out["hit_bar"] = k - i
                break
            if hit_tgt:
                out["stop_first"] = False
                out["target_first"] = True
                out["hit_bar"] = k - i
                break
    return out


# ---------------------------------------------------------------- 統計

def wilson(k: int, n: int, z: float = 1.96):
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    ctr = p + z * z / (2 * n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return ((ctr - half) / d * 100, (ctr + half) / d * 100)


def agg(rows: list[dict], key: str, horizons: list[int]) -> dict:
    """rows 已帶 outcome（out.<key> 在 outcome 裡）。回傳 {n, matured, win, avg, med, stop_first...}"""
    res = {"n": len(rows), "matured": 0}
    for n in horizons:
        vals = [r["out"].get(f"r{n}") for r in rows]
        vals = [v for v in vals if v is not None]
        if not vals:
            res[f"r{n}"] = None
            continue
        k = sum(1 for v in vals if v > 0)
        lo, hi = wilson(k, len(vals))
        res[f"r{n}"] = {"n": len(vals), "win": round(100.0 * k / len(vals), 1),
                        "avg": round(stats.fmean(vals), 2),
                        "med": round(stats.median(vals), 2),
                        "ci": [None if lo is None else round(lo, 1), None if hi is None else round(hi, 1)]}
    matured = [r for r in rows if r["out"].get("status") == "matured"]
    res["matured"] = len(matured)
    stops = [r for r in rows if r["out"].get("stop_first") is not None]
    if stops:
        res["stop_first_pct"] = round(100.0 * sum(1 for r in stops if r["out"]["stop_first"]) / len(stops), 1)
        res["target_first_pct"] = round(100.0 * sum(1 for r in stops if r["out"]["target_first"]) / len(stops), 1)
        res["stop_sample"] = len(stops)
    return res


def bucketize(v, buckets, labels):
    if v is None:
        return None
    for (lo, hi), lab in zip(buckets, labels):
        if lo <= v < hi:
            return lab
    return None


def build_report(rows: list[dict], horizons: list[int], meta: dict) -> tuple[str, dict]:
    L = horizons
    rep: dict = {"meta": meta, "overall": agg(rows, "all", L),
                 "by_horizon": {f"r{n}": agg(rows, "all", [n])[f"r{n}"] for n in L}}
    def group(attr, fn=None, order=None):
        g: dict[str, list] = {}
        for r in rows:
            k = fn(r) if fn else r.get(attr)
            if k is None or k == "":
                continue
            g.setdefault(str(k), []).append(r)
        keys = order or sorted(g)
        return {k: agg(g[k], k, L) for k in keys if k in g}

    rep["by_scanner"] = group("scanner")
    rep["by_direction"] = group("direction")
    rep["by_band"] = group("band")
    rep["by_confluence"] = group("confluence_count",
                                 lambda r: ("3+" if (r.get("confluence_count") or 1) >= 3
                                            else str(r.get("confluence_count") or 1)),
                                 ["1", "2", "3+"])
    rep["by_score_pct"] = group(None, lambda r: bucketize(r.get("score_pct"), BUCKETS_SCORE,
                                                          ["<50", "50-75", "75-90", "90-100"]),
                                ["<50", "50-75", "75-90", "90-100"])
    rep["by_rank_pct"] = group(None, lambda r: bucketize(r.get("rank_pct"), BUCKETS_RANK,
                                                         ["<60", "60-75", "75-90", "90-100"]),
                               ["<60", "60-75", "75-90", "90-100"])
    # 每日（最近 40 個有信號的交易日）
    days: dict[str, list] = {}
    for r in rows:
        days.setdefault(r["signal_date"], []).append(r)
    rep["by_day"] = {d: agg(days[d], d, L) for d in sorted(days)[-40:]}
    rep["by_day_all_count"] = len(days)

    md = []
    md.append(f"# 美股掃描器 信號台账／戰績\n")
    md.append(f"生成 {meta.get('generated_at_utc')}｜數據截至 {meta.get('asof')}｜"
              f"信號 {meta.get('signals')} 筆（已到期 {meta.get('matured')} 筆）｜"
              f"K 線快取 {meta.get('cache_symbols')} 檔\n")
    md.append("基準＝信號日收盤；報酬為方向調整後 %；括號內為勝率 95% Wilson 區間。"
              "「先到止損/目標」只算同時有 stop 與 target 的信號，樣本數見 stop_sample。\n")

    def table(title: str, groups: dict, note: str = ""):
        md.append(f"\n## {title}\n")
        if note:
            md.append(note + "\n")
        md.append("| 分組 | n | 到期 | r5 勝率(均值) | r10 勝率(均值) | r20 勝率(均值) | 先到止損 | 先到目標 |")
        md.append("|---|---|---|---|---|---|---|---|")
        for k, a in groups.items():
            cells = []
            for n in L:
                v = a.get(f"r{n}")
                if not v:
                    cells.append("–")
                else:
                    ci = f" [{v['ci'][0]}–{v['ci'][1]}]" if v["ci"][0] is not None and v["n"] >= 10 else ""
                    cells.append(f"{v['win']}% ({v['avg']:+}){ci}")
            sf = f"{a['stop_first_pct']}%" if a.get("stop_first_pct") is not None else "–"
            tf = f"{a['target_first_pct']}%" if a.get("target_first_pct") is not None else "–"
            flag = " ⚠低樣本" if a.get("n", 0) < 10 else ""
            md.append(f"| {k}{flag} | {a['n']} | {a['matured']} | " + " | ".join(cells) + f" | {sf} | {tf} |")

    ov = rep["overall"]
    cells = []
    for n in L:
        v = ov.get(f"r{n}")
        cells.append("–" if not v else f"{v['win']}% / {v['avg']:+}% (n={v['n']}, 中位 {v['med']:+})")
    md.append("\n## 總覽\n")
    md.append("| 窗口 | 勝率 / 平均 / 中位 |")
    md.append("|---|---|")
    for n, c in zip(L, cells):
        md.append(f"| T+{n} | {c} |")
    table("按引擎", rep["by_scanner"])
    table("按共振引擎數", rep["by_confluence"], "共振＝同代號、同向、信號日相差 ≤ window_days 的不同引擎數（含自己）。")
    table("按同引擎分數分位", rep["by_score_pct"], "分數分位＝該引擎內百分位（跨引擎原始分數不可比）。")
    table("按動量排名分桶", rep["by_rank_pct"])
    table("按流動性分帶", rep["by_band"])
    table("按方向", rep["by_direction"])
    table("按信號日（最近 40 個交易日）", rep["by_day"])
    md.append("\n> 樣本 <10 的分組只作觀察；跨引擎原始分數不可比，請看「分數分位」。"
              "台账樣本仍受「現存股票池」的倖存者偏差影響（未含已退市股）。\n")
    return "\n".join(md) + "\n", rep


# ---------------------------------------------------------------- 主流程

def cmd_update(a) -> int:
    site = a.site
    results_path = os.path.join(site, "data", "results.json")
    if not os.path.exists(results_path):
        print(f"[ledger] 找不到 {results_path}，跳過")
        return 0
    res = json.load(open(results_path, encoding="utf-8"))
    meta = res.get("meta") or {}
    asof = str(meta.get("as_of_trade_date") or "")
    run_stamp = str(meta.get("run_stamp") or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))

    horizons = [int(x) for x in (a.horizons or _cfg_ledger(a.config).get("horizons") or [5, 10, 20])]
    window = int(a.window or _cfg_ledger(a.config).get("outcome_window") or 20)

    led = a.ledger
    sig_path = os.path.join(led, "signals.jsonl")
    out_path = os.path.join(led, "outcomes.json")
    cache_dir = os.path.join(led, "klines")

    old = read_jsonl(sig_path)
    seen = {r["id"] for r in old}
    new_rows = []
    for h in res.get("hits") or []:
        rec = make_record(h, run_stamp, asof)
        if not rec.get("signal_date") or rec["id"] in seen:
            continue
        seen.add(rec["id"])
        new_rows.append(rec)

    if a.dry_run:
        print(f"[ledger][dry-run] 新信號 {len(new_rows)} 筆（既有 {len(old)}）")
        return 0

    nk = merge_kline_cache(os.path.join(site, "data", "klines"), cache_dir)
    cache = load_cache(cache_dir)

    prev_out = read_json(out_path, {})
    outcomes = {}
    all_rows = old + new_rows
    for rec in all_rows:
        kl = cache.get(rec["symbol"])
        cur = compute_outcome(rec, kl, horizons, window) if kl else {"status": "no_bar"}
        if cur.get("status") == "no_bar" and prev_out.get(rec["id"], {}).get("status") in ("matured", "open"):
            cur = prev_out[rec["id"]]          # 快取被裁掉/暫時缺檔 → 保留上一次結果
        outcomes[rec["id"]] = cur

    write_jsonl(sig_path, sorted(all_rows, key=lambda r: (r["signal_date"], r["id"])))
    write_json(out_path, outcomes)

    rows = [dict(r, out=outcomes[r["id"]]) for r in all_rows]
    matured = sum(1 for r in rows if r["out"].get("status") == "matured")
    meta_out = {"generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "asof": asof, "run_stamp": run_stamp, "signals": len(rows),
                "matured": matured, "cache_symbols": len(cache),
                "new_signals": len(new_rows), "kline_files_updated": nk,
                "horizons": horizons, "window": window}
    md, rep = build_report(rows, horizons, meta_out)
    write_json(os.path.join(led, "report.json"), rep)
    with open(os.path.join(led, "report.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(md)
    print(json.dumps({k: meta_out[k] for k in ("asof", "signals", "matured", "new_signals",
                                               "cache_symbols", "kline_files_updated")},
                     ensure_ascii=False))
    return 0


def _cfg_ledger(path: str) -> dict:
    try:
        from core import hermes_core as hc
        return hc.load_config(path).get("ledger") or {}
    except Exception:
        return {}


def cmd_report(a) -> int:
    led = a.ledger
    rows_raw = read_jsonl(os.path.join(led, "signals.jsonl"))
    outcomes = read_json(os.path.join(led, "outcomes.json"), {})
    rows = [dict(r, out=outcomes.get(r["id"], {"status": "no_bar"})) for r in rows_raw]
    horizons = [int(x) for x in (a.horizons or _cfg_ledger(a.config).get("horizons") or [5, 10, 20])]
    meta = {"generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "asof": max((r.get("first_seen_asof") or "") for r in rows) if rows else "",
            "signals": len(rows),
            "matured": sum(1 for r in rows if r["out"].get("status") == "matured"),
            "cache_symbols": len(load_cache(os.path.join(led, "klines")))}
    md, _ = build_report(rows, horizons, meta)
    print(md)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("update", "report"):
        p = sub.add_parser(name)
        p.add_argument("--ledger", default="data/ledger")
        p.add_argument("--horizons", type=int, nargs="*", default=None)
        p.add_argument("--window", type=int, default=None)
        p.add_argument("--config", default="config/scan_config.yaml")
        if name == "update":
            p.add_argument("--site", default="site")
            p.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    return cmd_update(a) if a.cmd == "update" else cmd_report(a)


if __name__ == "__main__":
    raise SystemExit(main())
