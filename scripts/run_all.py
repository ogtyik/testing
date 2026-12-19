# -*- coding: utf-8 -*-
"""
一鍵執行：L2 資金流 → L1 歸因 → L4 延續性 → 日報 / 週報。

設計
  價格只抓一次（L1 負責），結果寫入 out/.price_cache.json，L4 直接讀取；
  重跑同一日不會重新打 500 檔。

輸出
  out/etf_flow.json / .csv           L2
  out/attribution.json               L1（含 5/20/60 日窗口與等權價差）
  out/persistence.json               L4
  out/reports/daily-<as_of>.html     日報
  out/reports/weekly-<as_of>.html    週報
  out/weights/<as_of>/<ticker>.json  PIT 權重快照
  out/snapshot/<as_of>/              去時間戳的穩定快照（供 repo commit）
"""
import json
import os
import subprocess
import sys
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from common import load_universe, stable_json_write  # noqa: E402

PY = sys.executable


def run(script, label):
    print(f"\n=== {label} ===")
    r = subprocess.run([PY, os.path.join(HERE, script)], cwd=os.path.dirname(HERE))
    return r.returncode


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    t0 = datetime.now(timezone.utc)

    codes = {
        "l2_flow.py": run("l2_flow.py", "L2 資金流"),
        "l1_attribution.py": run("l1_attribution.py", "L1 歸因"),
        "l4_persistence.py": run("l4_persistence.py", "L4 延續性"),
        "l5_momentum.py": run("l5_momentum.py", "L5 個股動能"),
        "build_reports.py": run("build_reports.py", "日報 / 週報"),
    }

    attr = None
    try:
        with open(os.path.join(outdir, "attribution.json"), encoding="utf-8") as f:
            attr = json.load(f)
    except (OSError, ValueError):
        pass

    # 穩定快照：欄位與順序固定、不含時間戳，重跑不會產生多餘 commit
    if attr:
        as_of = attr["as_of"]
        snap = os.path.join(outdir, "snapshot", as_of)
        for name in ("etf_flow.json", "attribution.json", "persistence.json", "momentum.json"):
            p = os.path.join(outdir, name)
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    stable_json_write(os.path.join(snap, name), json.load(f))
        print(f"\n[snapshot] {snap}")

    # Actions 摘要
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and attr:
        w20 = attr["windows"].get("20", {})
        lines = [f"## 板塊輪動（as of {attr['as_of']}）", "",
                 f"SPY 20 日 {w20.get('spy_ret', 0)*100:+.2f}%；"
                 f"超額＝Σ wᵢ(rᵢ−r_SPY)，價差＝RSP−XL", "",
                 "| 板塊 | 5日 | 20日 | 60日 | 20日廣度 | 等權價差 |", "|---|---:|---:|---:|---:|---:|"]
        s5 = {s["ticker"]: s for s in attr["windows"].get("5", {}).get("sectors", [])}
        s60 = {s["ticker"]: s for s in attr["windows"].get("60", {}).get("sectors", [])}
        for s in w20.get("sectors", []):
            sp = (s.get("equal_weight") or {}).get("spread_bp")
            lines.append(
                f"| {s['name']} {s['ticker']} | {s5.get(s['ticker'], {}).get('excess_bp', 0):+.0f} | "
                f"{s['excess_bp']:+.0f} | {s60.get(s['ticker'], {}).get('excess_bp', 0):+.0f} | "
                f"{s['breadth_pct']:.0f}% | {('n/a' if sp is None else f'{sp:+.0f}')} |")
        lines.append("")
        lines.append("> 權重為當日快照套用整個窗口，長窗口有漂移偏差，詳見報告方法頁。")
        with open(summary, "a", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")

    hard_fail = codes["l1_attribution.py"] != 0 or codes["build_reports.py"] != 0
    print(f"\n[run_all] 耗時 {(datetime.now(timezone.utc)-t0).total_seconds():.0f}s  "
          f"exit={'FAIL' if hard_fail else 'OK'}  {codes}")
    return 1 if hard_fail else 0


if __name__ == "__main__":
    sys.exit(main())