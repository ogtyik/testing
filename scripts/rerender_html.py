# -*- coding: utf-8 -*-
"""用既有快照＋既有 briefing.md 正文，離線重渲染 HTML（v4.9）。

場景：模板改版（例如 2026-12-09 深色終端風）之後，想將**往期**簡報用新模板重出一份，
但不想重新採集、也不想再燒一次 LLM。做法：
  1. 讀 output/<date>/data_full.json.gz（或 data.json）快照；
  2. 從 output/<date>/briefing.md 還原「模型正文」——去掉標題/引言/缺數提示、
     去掉已注入的 PROGRAM-BLOCK 表格（render_html 會用快照數據重新注入同一批表）、
     去掉文末附錄（render_html 會自己從 data 附加）；
  3. 调 render.render_html 出新的 briefing.html（寫到 --out 目錄，不覆蓋原檔）。

用法：
  python scripts/rerender_html.py --date 2026-12-08 --out output/2026-12-08-dark/
  python scripts/rerender_html.py --date 2026-12-08 --out ... --snapshot output/2026-12-08/data.json
"""
from __future__ import annotations

import argparse
import gzip
import json
import re
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，✓/中文会抛 UnicodeEncodeError
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE))

from briefing import render  # noqa: E402


def _load_snapshot(path: Path) -> dict:
    if path.suffix == ".gz" or path.name == "data_full.json.gz":
        return json.loads(gzip.open(path, "rt", encoding="utf-8").read())
    return json.loads(path.read_text(encoding="utf-8"))


def _strip_to_model_content(md: str) -> str:
    """briefing.md → 模型正文（供 render_html 重新注入表格/附錄）。"""
    out: list[str] = []
    in_prog = False
    started = False
    for ln in md.split("\n"):
        s = ln.strip()
        if not started:
            if re.match(r"^##\s*1\.", s):
                started = True
            else:
                continue
        if s == "---":
            break                      # 文末附錄分隔：render_html 會自己附加
        if s.startswith("<!-- PROGRAM-BLOCK-BEGIN"):
            in_prog = True
            continue
        if s.startswith("<!-- PROGRAM-BLOCK-END"):
            in_prog = False
            continue
        if in_prog:
            continue
        if s.startswith(">"):
            continue
        out.append(ln)
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description="用快照+既有 md 正文離線重渲染 HTML")
    ap.add_argument("--date", required=True, help="簡報日期 YYYY-MM-DD（output/<date>/）")
    ap.add_argument("--out", required=True, help="輸出目錄（不覆蓋原 output/<date>/）")
    ap.add_argument("--snapshot", default="", help="快照路徑（預設自動揀 data_full.json.gz → data.json）")
    args = ap.parse_args()

    odir = BASE / "output" / args.date
    snap = Path(args.snapshot) if args.snapshot else None
    if snap is None:
        for cand in (odir / "data_full.json.gz", odir / "data.json"):
            if cand.exists():
                snap = cand
                break
    if snap is None or not snap.exists():
        print(f"✗ 搵唔到快照：{odir}/data_full.json.gz 或 data.json")
        return 2
    md_path = odir / "briefing.md"
    if not md_path.exists():
        print(f"✗ 搵唔到 {md_path}")
        return 2

    data = _load_snapshot(snap)
    content = _strip_to_model_content(md_path.read_text(encoding="utf-8"))
    outdir = Path(args.out)
    outdir.mkdir(parents=True, exist_ok=True)
    render.render_html(data, content, outdir)
    print(f"✓ 已重渲染：{outdir / 'briefing.html'}（快照 {snap.name}，正文 {len(content.splitlines())} 行）")
    return 0


if __name__ == "__main__":
    sys.exit(main())