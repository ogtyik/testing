"""render_marks — 把看板 data 裡的 K 線與 marks 用 matplotlib 畫成 PNG（核對画框是否合理，不需瀏覽器）。

用法: python tools/render_marks.py --site <site目錄> --symbols RXO,OLLI,XEL --out _scratch\chk
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402


def load(site, sym):
    for fn in (f"{sym}.json", f"{sym}~.json"):
        p = os.path.join(site, "data", "klines", fn)
        if os.path.exists(p):
            return json.load(open(p, encoding="utf-8"))
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", required=True)
    ap.add_argument("--symbols", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--bars", type=int, default=252)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    res = json.load(open(os.path.join(a.site, "data", "results.json"), encoding="utf-8"))

    for sym in a.symbols.split(","):
        k = load(a.site, sym.strip())
        if not k:
            print("skip", sym)
            continue
        hits = [h for h in res["hits"] if h["symbol"] == sym]
        dates = k["dates"][-a.bars:]
        idx = {d: i for i, d in enumerate(k["dates"])}
        start = len(k["dates"]) - a.bars
        o, h_, l, c, v = (x[start:] for x in (k["o"], k["h"], k["l"], k["c"], k["v"]))
        up = ["#2e9e6b" if cc >= oo else "#e05252" for oo, cc in zip(o, c)]

        fig, (ax, axv) = plt.subplots(2, 1, figsize=(15, 9), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 1]})
        for i in range(len(dates)):
            ax.plot([i, i], [l[i], h_[i]], color=up[i], lw=0.7)
            ax.add_patch(plt.Rectangle((i - 0.35, min(o[i], c[i])), 0.7,
                                       abs(c[i] - o[i]) or 0.01, color=up[i], lw=0))
            axv.bar(i, v[i], color=up[i], alpha=0.7, width=0.7)
        ma = k.get("ma200", [])[start:]
        if any(x is not None for x in ma):
            ax.plot(range(len(dates)), ma, color="#c9a227", lw=1, label="MA200")

        for hgt in hits:
            for m in (hgt.get("marks") or []):
                d1 = idx.get(m.get("d1"), -1) - start
                d2 = idx.get(m.get("d2"), len(dates) - 1) - start
                col = {"support": "g", "resist": "r", "fib": "orange", "stop": "gray",
                       "target": "purple", "structure": "blue", "trigger": "gold",
                       "note": "0.5"}.get(m.get("color"), "0.4")
                if d2 < 0 or d1 > len(dates) - 1:
                    continue
                d1 = max(0, d1)
                if m["type"] == "rect" and m.get("p1") is not None:
                    ax.add_patch(plt.Rectangle((d1, min(m["p1"], m["p2"])), d2 - d1 + 1,
                                               abs(m["p2"] - m["p1"]), fill=True, facecolor=col,
                                               alpha=0.13, edgecolor=col, lw=1.1))
                    ax.text(d1, max(m["p1"], m["p2"]), str(m.get("label", ""))[:34],
                            color=col, fontsize=7, va="bottom")
                    axv.add_patch(plt.Rectangle((d1, 0), d2 - d1 + 1,
                                                max(v[d1:d2 + 1]) if v[d1:d2 + 1] else 0,
                                                fill=False, edgecolor=col, lw=0.7, ls="--"))
                elif m["type"] == "hline" and m.get("p") is not None:
                    ax.plot([d1, d2], [m["p"], m["p"]], color=col, lw=1.2,
                            ls="--" if m.get("dash") else "-")
                elif m["type"] == "vline":
                    ax.axvline(d1, color=col, ls=":", lw=1)
                elif m["type"] == "point" and m.get("p") is not None:
                    ax.plot(d1, m["p"], marker="^" if m.get("shape") == "buy" else
                            ("v" if m.get("shape") == "sell" else "x"), color=col, ms=8)
                elif m["type"] == "path" and m.get("pts"):
                    xs, ys = [], []
                    for d, p in m["pts"]:
                        i = idx.get(d, -1) - start
                        if 0 <= i < len(dates):
                            xs.append(i); ys.append(p)
                    if len(xs) >= 2:
                        ax.plot(xs, ys, color=col, lw=1.4)

        step = max(1, len(dates) // 14)
        ax.set_xticks(range(0, len(dates), step))
        ax.set_xticklabels([dates[i] for i in range(0, len(dates), step)], rotation=45, fontsize=8)
        tag = "; ".join(h["scanner"] + ":" + str(h["pattern"]) for h in hits)
        ax.set_title(f"{sym}｜{tag}", fontsize=11)
        ax.grid(alpha=0.15)
        axv.set_title("成交量（虛線框＝同一個箱體/整理段）", fontsize=9)
        axv.grid(alpha=0.15)
        out = os.path.join(a.out, f"{sym}.png")
        fig.tight_layout()
        fig.savefig(out, dpi=110)
        plt.close(fig)
        print("saved", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
