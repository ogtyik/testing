"""walkforward — 出樣本（walk-forward）事件研究框架（2026-12-14）。

目的：把「樣本內調參」的影子去掉。做法不是另寫一套規則，而是**在每個 as-of 切片上
直接跑 production 的 scanner.scan_symbol**，只讓它看到當天以前的 K 線，再用同一份
K 線的未來段計算前瞻報酬/止損目標先觸。因此它衡量的是「現在這套參數在歷史上會出
什麼信號、那些信號後來怎樣」，而不是重寫一份回測邏輯。

  python tools/walkforward.py --source site --scanners all --step 5 --horizon 20 \
      --holdout-from 2025-01-01 --out output/walkforward/2026-12-14

  --source  含 data/klines/*.json 的目錄（site/）或台账目錄（data/ledger，其 klines/）
  --step    每隔幾根當一次 as-of（越小越密、越慢；預設 5）
  --split-from / --holdout-from  分段日：之前＝in_sample、之後＝out_of_sample，
            報告分開列，調參只看 in_sample、驗證只看 out_of_sample
  --cost-bps  單邊成本（bps，預設 0；雙邊各扣一次）
  --max-symbols / --symbols  控制樣本量

限制（報告首行也會寫）：
  · 股票池是「現存名單」，不含期間退市股 → 仍有倖存者偏差；
  · K 線為前復權序列（錨在快取最後一天），除權會縮放歷史價，但比率類判定不受影響；
  · 停牌/缺 bar 的個股以實際 bar 計，不做補值。
"""
from __future__ import annotations

import argparse
import csv
import glob
import importlib
import json
import os
import statistics as stats
import sys
from collections import Counter
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd  # noqa: E402

from core import hermes_core as hc  # noqa: E402
from core import registry  # noqa: E402


def find_klines_dir(source: str) -> str:
    for cand in (os.path.join(source, "data", "klines"), os.path.join(source, "klines"), source):
        if os.path.isdir(cand) and glob.glob(os.path.join(cand, "*.json")):
            return cand
    raise SystemExit(f"找不到 K 線：{source}（需要 site/data/klines 或 ledger/klines）")


def load_frames(kl_dir: str, symbols: list[str] | None = None) -> dict[str, pd.DataFrame]:
    out = {}
    for path in sorted(glob.glob(os.path.join(kl_dir, "*.json"))):
        try:
            kl = json.load(open(path, encoding="utf-8"))
        except Exception:
            continue
        sym = kl.get("symbol") or os.path.basename(path).split(".")[0].rstrip("~")
        if symbols and sym not in symbols:
            continue
        if not kl.get("dates") or len(kl["dates"]) < 60:
            continue
        df = pd.DataFrame({"Open": kl.get("o"), "High": kl.get("h"), "Low": kl.get("l"),
                           "Close": kl.get("c"), "Volume": kl.get("v")},
                          index=pd.to_datetime(kl["dates"]))
        df = df.dropna(subset=["Open", "High", "Low", "Close"])
        df["AdjClose"] = df["Close"]
        if len(df) >= 60:
            out[sym] = df.sort_index()
    return out


def _sig(h: dict) -> str:
    for k in ("trigger_date", "pullback_date", "confirm_date", "event_date"):
        if h.get(k):
            return str(h[k])[:10]
    return ""


def _first_target(lv: dict):
    if lv.get("target") is not None:
        return lv["target"]
    for x in lv.get("targets") or []:
        if isinstance(x, dict) and x.get("price") is not None:
            return x["price"]
    return None


def evaluate(df: pd.DataFrame, i: int, h: dict, horizon: int, cost_bps: float) -> dict | None:
    """i = as-of 索引；進場＝i+1 開盤，出場＝i+1+horizon 收盤。未到期回 None。"""
    n = len(df)
    if i + 1 >= n or i + 1 + horizon >= n:
        return None
    o = df["Open"].to_numpy()
    c = df["Close"].to_numpy()
    hi = df["High"].to_numpy()
    lo = df["Low"].to_numpy()
    entry = float(o[i + 1])
    exitp = float(c[i + 1 + horizon])
    if not entry or not exitp:
        return None
    sign = -1.0 if h.get("direction") == "做空" else 1.0
    cost = 2.0 * cost_bps / 100.0
    ret = (exitp / entry - 1.0) * 100.0 * sign - cost
    w_h = hi[i + 1:i + 2 + horizon]
    w_l = lo[i + 1:i + 2 + horizon]
    if sign > 0:
        mfe = (float(max(w_h)) / entry - 1.0) * 100.0
        mae = (float(min(w_l)) / entry - 1.0) * 100.0
    else:
        mfe = (1.0 - float(min(w_l)) / entry) * 100.0
        mae = (1.0 - float(max(w_h)) / entry) * 100.0
    lv = h.get("levels") or {}
    stop, target = lv.get("stop"), _first_target(lv)
    stop_first = target_first = None
    if stop is not None and target is not None:
        for k in range(i + 1, i + 2 + horizon):
            hit_s = (lo[k] <= float(stop)) if sign > 0 else (hi[k] >= float(stop))
            hit_t = (hi[k] >= float(target)) if sign > 0 else (lo[k] <= float(target))
            if hit_s:
                stop_first, target_first = True, False
                break
            if hit_t:
                stop_first, target_first = False, True
                break
        if stop_first is None:
            stop_first, target_first = False, False
    return {"entry_date": str(df.index[i + 1])[:10], "entry": round(entry, 4),
            "exit_date": str(df.index[i + 1 + horizon])[:10], "ret": round(ret, 3),
            "mfe": round(mfe, 3), "mae": round(mae, 3),
            "stop_first": stop_first, "target_first": target_first}


def wilson(k: int, n: int, z: float = 1.96):
    if not n:
        return (None, None)
    p = k / n
    d = 1 + z * z / n
    ctr = p + z * z / (2 * n)
    half = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5)
    return (round((ctr - half) / d * 100, 1), round((ctr + half) / d * 100, 1))


def agg(events: list[dict]) -> dict | None:
    if not events:
        return None
    rets = [e["ret"] for e in events]
    k = sum(1 for r in rets if r > 0)
    lo, hi = wilson(k, len(rets))
    sf = [e for e in events if e.get("stop_first") is not None]
    return {"n": len(rets), "win": round(100.0 * k / len(rets), 1),
            "avg": round(stats.fmean(rets), 3), "med": round(stats.median(rets), 3),
            "ci": [lo, hi],
            "expectancy_pos": round(100.0 * k / len(rets), 1),
            "mfe_avg": round(stats.fmean([e["mfe"] for e in events]), 2),
            "mae_avg": round(stats.fmean([e["mae"] for e in events]), 2),
            "stop_first_pct": (round(100.0 * sum(1 for e in sf if e["stop_first"]) / len(sf), 1)
                               if sf else None),
            "target_first_pct": (round(100.0 * sum(1 for e in sf if e["target_first"]) / len(sf), 1)
                                 if sf else None),
            "stop_sample": len(sf)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="site")
    ap.add_argument("--scanners", default="all")
    ap.add_argument("--step", type=int, default=5)
    ap.add_argument("--horizon", type=int, default=20)
    ap.add_argument("--holdout-from", default="", help="YYYY-MM-DD：此日之後＝out_of_sample")
    ap.add_argument("--cost-bps", type=float, default=0.0)
    ap.add_argument("--max-symbols", type=int, default=0)
    ap.add_argument("--symbols", default="")
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--out", default="")
    a = ap.parse_args()

    cfg_all = hc.load_config(a.config)
    names = registry.enabled_names(cfg_all) if a.scanners.strip() in ("all", "") else \
        [s.strip() for s in a.scanners.split(",") if s.strip() in registry.SCANNER_MODULES]
    if not names:
        raise SystemExit("沒有可跑的引擎")

    kl_dir = find_klines_dir(a.source)
    want = [s.strip().upper() for s in a.symbols.split(",") if s.strip()] or None
    frames = load_frames(kl_dir, want)
    if a.max_symbols:
        frames = dict(sorted(frames.items())[:a.max_symbols])
    if not frames:
        raise SystemExit(f"{kl_dir} 沒有可用 K 線")

    bench = frames.get("SPY")
    mods = {n: importlib.import_module(registry.SCANNER_MODULES[n]) for n in names}
    liq_min = float((cfg_all.get("liquidity") or {}).get("min_avg20d_usd", 20_000_000))
    liq_days = int((cfg_all.get("liquidity") or {}).get("days", 20))

    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    out_dir = a.out or os.path.join("output", "walkforward", stamp)
    os.makedirs(out_dir, exist_ok=True)

    events: list[dict] = []
    per_asof = 0
    for sym, df in frames.items():
        if sym == "SPY" and bench is not None:
            pass                                  # SPY 本身也可以被掃（保留）
        n = len(df)
        for ai in range(1, n - a.horizon, max(1, a.step)):
            base = df.iloc[:ai + 1]
            adv = hc.trailing_avg_dollar_volume(base, liq_days)
            if adv < liq_min:
                continue
            per_asof += 1
            asof_date = str(df.index[ai])[:10]
            got = []
            for name in names:
                mod = mods[name]
                sc = (cfg_all.get("scanners") or {}).get(name, {}) or {}
                period = sc.get("period", getattr(mod, "DEFAULT_PERIOD", "2y"))
                sub = hc.slice_period(base, period)
                if len(sub) < int(getattr(mod, "MIN_BARS", 120)):
                    continue
                try:
                    hits = (mod.scan_symbol(sym, sub, sc, bench=bench) if name == "momentum"
                            else mod.scan_symbol(sym, sub, sc)) or []
                except Exception:
                    continue
                for h in hits:
                    if _sig(h) != asof_date:      # 只收「當天新出」的信號，避免重複計數
                        continue
                    h.setdefault("symbol", sym)
                    h["scanner"] = name
                    got.append(h)
            if not got:
                continue
            # 同一 as-of 內算共振（同向、同日 ±window 的其他引擎）
            win = int((cfg_all.get("confluence") or {}).get("window_days", 3))
            for h in got:
                same = {g["scanner"] for g in got
                        if g is not h and g["scanner"] != h["scanner"]
                        and g.get("direction") == h.get("direction")
                        and abs((pd.Timestamp(_sig(g)) - pd.Timestamp(_sig(h))).days) <= win}
                opp = {g["scanner"] for g in got
                       if g["scanner"] != h["scanner"] and g.get("direction") != h.get("direction")
                       and abs((pd.Timestamp(_sig(g)) - pd.Timestamp(_sig(h))).days) <= win}
                ev = evaluate(df, ai, h, a.horizon, a.cost_bps)
                if ev is None:
                    continue
                events.append({
                    "symbol": sym, "scanner": h["scanner"], "pattern": h.get("pattern"),
                    "direction": h.get("direction"), "signal_date": _sig(h),
                    "score": h.get("score"), "confluence": 1 + len(same),
                    "conflict": bool(opp), "band": hc.liquidity_band(adv),
                    "adv_musd": round(adv / 1e6, 1), **ev,
                    "split": ("out_of_sample" if a.holdout_from and _sig(h) >= a.holdout_from
                              else "in_sample"),
                })

    # ---- 輸出 ----
    cols = ["symbol", "scanner", "pattern", "direction", "signal_date", "score", "confluence",
            "conflict", "band", "adv_musd", "split", "entry_date", "entry", "exit_date",
            "ret", "mfe", "mae", "stop_first", "target_first"]
    csv_path = os.path.join(out_dir, "events.csv")
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(events, key=lambda e: (e["signal_date"], e["symbol"], e["scanner"])))

    splits = sorted({e["split"] for e in events}) or ["in_sample"]
    by_scanner = {sp: {sc: agg([e for e in events if e["split"] == sp and e["scanner"] == sc])
                       for sc in names} for sp in splits}
    by_conf = {sp: {k: agg([e for e in events if e["split"] == sp and
                            (1 if e["confluence"] <= 1 else 2 if e["confluence"] == 2 else 3) == v])
                    for k, v in (("1", 1), ("2", 2), ("3+", 3))} for sp in splits}
    summary = {"meta": {"generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                        "source": os.path.abspath(kl_dir), "symbols": len(frames),
                        "scanners": names, "step": a.step, "horizon": a.horizon,
                        "holdout_from": a.holdout_from, "cost_bps": a.cost_bps,
                        "asof_evaluated": per_asof, "events": len(events),
                        "caveat": "現存股票池（不含期間退市）→ 倖存者偏差"},
               "overall": {sp: agg([e for e in events if e["split"] == sp]) for sp in splits},
               "by_scanner": by_scanner, "by_confluence": by_conf}
    with open(os.path.join(out_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=1, sort_keys=True)

    md = [f"# Walk-forward 事件研究（{a.horizon} 根持有，step={a.step}）\n",
          f"生成 {summary['meta']['generated_at_utc']}｜來源 `{summary['meta']['source']}`｜"
          f"{len(frames)} 檔 × {per_asof} 個 as-of｜事件 {len(events)} 筆"
          f"｜成本 {a.cost_bps} bps/邊\n",
          "> 跑的是 production 引擎（逐 as-of 切片、只看當天以前的資料）。"
          "仍含倖存者偏差（池子是現存名單）。Holdout 之前＝in_sample、之後＝out_of_sample。\n"]
    for sp in splits:
        o = summary["overall"][sp]
        if not o:
            continue
        md.append(f"## {sp}：n={o['n']}，勝率 {o['win']}%（CI {o['ci'][0]}–{o['ci'][1]}），"
                  f"均值 {o['avg']:+}%，中位 {o['med']:+}%，MFE {o['mfe_avg']:+}／MAE {o['mae_avg']:+}"
                  + (f"，先到止損 {o['stop_first_pct']}%／先到目標 {o['target_first_pct']}%"
                     f"（n={o['stop_sample']}）" if o["stop_sample"] else ""))
        md.append("")
        md.append("| 引擎 | n | 勝率 | 均值 | 中位 | CI | 先到止損 | 先到目標 |")
        md.append("|---|---|---|---|---|---|---|---|")
        for sc in names:
            s = by_scanner[sp].get(sc)
            if not s:
                continue
            md.append(f"| {registry.SCANNER_LABELS.get(sc, sc)} | {s['n']} | {s['win']}% | "
                      f"{s['avg']:+} | {s['med']:+} | {s['ci'][0]}–{s['ci'][1]} | "
                      f"{s['stop_first_pct'] if s['stop_first_pct'] is not None else '–'} | "
                      f"{s['target_first_pct'] if s['target_first_pct'] is not None else '–'} |")
        md.append("")
        md.append("| 共振引擎數 | n | 勝率 | 均值 |")
        md.append("|---|---|---|---|")
        for k, s in by_conf[sp].items():
            if s:
                md.append(f"| {k} | {s['n']} | {s['win']}% | {s['avg']:+} |")
        md.append("")
    md.append(f"\n明細：`{csv_path}`｜匯總：`{os.path.join(out_dir, 'summary.json')}`\n")
    with open(os.path.join(out_dir, "report.md"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(md))
    print(json.dumps({"out": out_dir, "events": len(events), "asof": per_asof,
                      "splits": splits}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
