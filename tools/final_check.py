"""final_check — 打包前的總驗收：四個引擎 verify + 全站重放 + 畫框品質 + 結構斷言。

用法: python tools/final_check.py [--site <既有 site 目錄>] [--out output/final] [--skip-verify]
輸出: 每一項的 PASS/FAIL 與一行結論；任何一項 FAIL → exit 1。
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import collections
import json
import os
import shutil
import subprocess

VERIFIES = ["tests/verify_fake_breakout.py", "tests/verify_pullback.py",
            "tests/verify_head_shoulder.py", "tests/verify_vcp.py",
             "tests/verify_momentum.py"]
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def run(cmd, label, results, tail=2):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = ((p.stdout or "") + "\n" + (p.stderr or "")).strip().splitlines()
    ok = p.returncode == 0
    results.append((label, ok))
    print(f"[{'PASS' if ok else 'FAIL'}] {label}")
    for line in out[-tail:]:
        print("      " + line[:200])
    return ok, "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=r"..\_scratch\ci_latest\site", help="含 data/klines 的 site 目錄")
    ap.add_argument("--out", default="output/final")
    ap.add_argument("--board", default=r"..\_scratch\site_final")
    ap.add_argument("--shards", type=int, default=6)
    ap.add_argument("--skip-verify", action="store_true")
    a = ap.parse_args()
    res = []

    if not a.skip_verify:
        for v in VERIFIES:
            if os.path.exists(os.path.join(ROOT, v.replace("/", os.sep))):
                run([sys_exe(), v], f"verify {os.path.basename(v)}", res, tail=1)

    site = a.site if os.path.isabs(a.site) else os.path.join(ROOT, a.site)
    klines = os.path.join(site, "data", "klines")
    if not os.path.isdir(klines):
        print(f"找不到 klines：{klines}")
        return 1

    shutil.rmtree(os.path.join(ROOT, a.out), ignore_errors=True)
    run([sys_exe(), "tools/replay_from_site.py", "--site", site, "--out", a.out,
         "--shards", str(a.shards)], "四引擎重放", res, tail=1)

    board = a.board if os.path.isabs(a.board) else os.path.join(ROOT, a.board)
    shutil.rmtree(board, ignore_errors=True)
    run([sys_exe(), "combine.py", "--shards-dir", os.path.join(a.out, "shards"),
         "--out-dir", board, "--web-dir", "web", "--stamp", "final"], "combine 建站", res, tail=1)

    rj = os.path.join(board, "data", "results.json")
    if os.path.exists(rj):
        d = json.load(open(rj, encoding="utf-8"))
        cnt = collections.Counter(h["scanner"] for h in d["hits"])
        print("   命中:", dict(cnt), "總", len(d["hits"]))
        # 結構斷言：VCP 盤整區順序／重疊；三引擎腳差
        bad_base = bad_box = 0
        for h in d["hits"]:
            det = h.get("detail") or {}
            if h["scanner"] == "vcp":
                cs = det.get("contractions_dated") or []
                if cs:
                    last_end = max(c["end_date"] for c in cs)
                    bs, be = det.get("final_base_start_date"), det.get("final_base_end_date")
                    if bs and bs < last_end:
                        bad_base += 1
                    for c in cs:
                        if bs and be and not (be < c["start_date"] or bs > c["end_date"]):
                            bad_box += 1
        print(f"   VCP 盤整區順序違規 {bad_base}｜盤整區與收縮框重疊 {bad_box}")
        res.append(("VCP 盤整區排在末段收縮之後且不重疊", bad_base == 0 and bad_box == 0))
    run([sys_exe(), "tools/check_marks_quality.py", rj,
         "--klines-dir", os.path.join(board, "data", "klines")], "畫框品質斷言", res, tail=6)

    fails = [n for n, ok in res if not ok]
    print("=" * 60)
    print("FINAL: ALL PASS" if not fails else "FINAL FAILURES: " + ", ".join(fails))
    print("看板:", board)
    return 1 if fails else 0


def sys_exe():
    return _sys.executable or "python"


if __name__ == "__main__":
    raise SystemExit(main())
