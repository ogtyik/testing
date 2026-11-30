"""combine — 合併所有 worker 產出 → 統一 results.json + klines/ + 榜單 MD + summary。

用法:
  python combine.py --shards-dir output/STAMP/shards --out-dir site [--web-dir web] [--keep-site]
"""
from __future__ import annotations

import argparse
import glob
import importlib
import json
import os
import shutil
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import hermes_core as hc  # noqa: E402

SCANNER_MODULES = {
    "fake_breakout": "scanners.fake_breakout",
    "pullback": "scanners.pullback",
    "vcp": "scanners.vcp",
    "head_shoulder": "scanners.head_shoulder",
}
SCANNER_LABELS = {
    "fake_breakout": "假突破／破底翻",
    "pullback": "破底翻回踩（回調買點）",
    "vcp": "VCP／杯柄",
    "head_shoulder": "雙頂雙底回調",
}


def apply_list_filters(scanner: str, hits: list[dict]) -> list[dict]:
    try:
        mod = importlib.import_module(SCANNER_MODULES[scanner])
        lf = mod.get_list_filters() or {}
    except Exception:
        lf = {}
    out = []
    for h in hits:
        det = h.get("detail") or {}
        if "score_min" in lf and (h.get("score") or 0) < lf["score_min"]:
            continue
        if "conf_min" in lf:
            conf = det.get("hit_confluence")
            if conf is not None and conf < lf["conf_min"]:
                continue
        if "s200_touch_list_max" in lf:
            t = det.get("s200_touch_count")
            if t is not None and t > lf["s200_touch_list_max"]:
                continue
        out.append(h)
    return out


def signal_date(h: dict) -> str:
    for k in ("trigger_date", "pullback_date", "confirm_date", "event_date"):
        if h.get(k):
            return h[k]
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards-dir", required=True)
    ap.add_argument("--out-dir", default="site")
    ap.add_argument("--web-dir", default="web")
    ap.add_argument("--stamp", default=None)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.shards_dir, "worker_*.json")))
    if not files:
        print(f"no worker json under {args.shards_dir}", file=sys.stderr)
        sys.exit(2)

    hits_by_scanner: dict[str, list] = {}
    klines: dict[str, dict] = {}
    stats: dict[str, dict] = {}
    meta_sc = {}
    downloaded = misses = 0
    shard_count = 0
    for fp in files:
        try:
            w = json.load(open(fp, encoding="utf-8"))
        except Exception as exc:
            print(f"skip {fp}: {exc}", file=sys.stderr)
            continue
        shard_count += 1
        downloaded += w.get("downloaded_symbols", 0)
        misses += len(w.get("miss_symbols", []))
        for sc, lst in (w.get("hits") or {}).items():
            hits_by_scanner.setdefault(sc, []).extend(lst)
            st = stats.setdefault(sc, {"pool_in_shard": 0, "liquid": 0, "too_few_bars": 0, "hits": 0})
            ws = (w.get("stats") or {}).get(sc) or {}
            for k in list(st):
                st[k] += ws.get(k, 0)
        klines.update(w.get("klines") or {})
        meta_sc = {"period": w.get("period")}

    asof = ""
    for kl in klines.values():
        if kl.get("dates"):
            asof = max(asof, kl["dates"][-1])
    if not asof:
        asof = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    hits_out = []
    summary = {}
    for sc, lst in hits_by_scanner.items():
        ranked = apply_list_filters(sc, lst)
        # 去重：同 scanner/symbol/direction/pattern 保留分高者；同股不同事件（pullback_date 不同）都保留
        best = {}
        for h in ranked:
            key = (h.get("symbol"), h.get("direction"), h.get("pattern"), h.get("pullback_date") or h.get("event_date"))
            if key not in best or (h.get("score") or 0) > (best[key].get("score") or 0):
                best[key] = h
        ranked = sorted(best.values(), key=lambda h: (signal_date(h), h.get("score") or 0), reverse=True)
        for i, h in enumerate(ranked, 1):
            h["id"] = f"{sc}-{i:03d}-{h.get('symbol')}"
            h["rank"] = i
            sd = signal_date(h)
            try:
                h["days_since"] = (datetime.strptime(asof, "%Y-%m-%d") - datetime.strptime(sd[:10], "%Y-%m-%d")).days
            except Exception:
                h["days_since"] = None
            hits_out.append(h)
        patterns = {}
        for h in ranked:
            patterns[h.get("pattern")] = patterns.get(h.get("pattern"), 0) + 1
        summary[sc] = {"label": SCANNER_LABELS.get(sc, sc), "raw_hits": len(lst),
                       "ranked_hits": len(ranked), "patterns": patterns, "stats": stats.get(sc, {})}

    # results.json
    data_dir = os.path.join(args.out_dir, "data")
    kl_dir = os.path.join(data_dir, "klines")
    os.makedirs(kl_dir, exist_ok=True)
    results = {
        "meta": {
            "generated_at_utc": hc.now_utc(),
            "run_stamp": args.stamp or os.path.basename(os.path.dirname(args.shards_dir.rstrip("/"))) or "",
            "as_of_trade_date": asof,
            "shard_files": shard_count,
            "downloaded_symbols": downloaded,
            "miss_symbols": misses,
            "kline_symbols": len(klines),
            "period": meta_sc.get("period"),
        },
        "summary": summary,
        "hits": hits_out,
    }
    with open(os.path.join(data_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, separators=(",", ":"))

    for sym, kl in klines.items():
        with open(os.path.join(kl_dir, f"{sym}.json"), "w", encoding="utf-8") as fh:
            json.dump({"symbol": sym, **kl}, fh, ensure_ascii=False, separators=(",", ":"))

    # 精簡榜單 MD（Discord／step summary 用）
    rep_dir = "reports"
    os.makedirs(rep_dir, exist_ok=True)
    with open(os.path.join(rep_dir, "combined_top.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# 美股形態掃描總榜（{asof}）\n\n數據日期 {asof}｜命中 {len(hits_out)} 條｜K線覆蓋 {len(klines)} 檔\n")
        for sc in SCANNER_MODULES:
            lst = [h for h in hits_out if h["scanner"] == sc][:15]
            if not lst:
                continue
            fh.write(f"\n## {SCANNER_LABELS.get(sc, sc)}\n\n| # | 代碼 | 形態 | 方向 | 信號日 | 分數 |\n|---|---|---|---|---|---|\n")
            for h in lst:
                fh.write(f"| {h['rank']} | {h['symbol']} | {h.get('pattern')} | {h.get('direction')} |"
                         f" {signal_date(h)[:10]} | {h.get('score')} |\n")

    with open(os.path.join(data_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"meta": results["meta"], "summary": summary}, fh, ensure_ascii=False, indent=1)

    # web 靜態檔複製到 site/（保留已生成的 data/）
    if args.web_dir and os.path.isdir(args.web_dir):
        for entry in os.listdir(args.web_dir):
            src = os.path.join(args.web_dir, entry)
            dst = os.path.join(args.out_dir, entry)
            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)

    print(json.dumps({"as_of": asof, "hits": len(hits_out), "kline_files": len(klines),
                      "by_scanner": {k: v["ranked_hits"] for k, v in summary.items()}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
