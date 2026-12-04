# -*- coding: utf-8 -*-
"""驗 .github/workflows/scan.yml：YAML 可解析＋每個 heredoc 的 python 段落可 parse。"""
import ast
import io
import re
import sys

import yaml

sys.stdout.reconfigure(encoding="utf-8")
doc = yaml.safe_load(open(".github/workflows/scan.yml", encoding="utf-8"))
steps = doc["jobs"]["scan"]["steps"]
print("steps:", len(steps))

blocks = 0
fails = 0
for s in steps:
    run = s.get("run") or ""
    lines = run.split("\n")
    i = 0
    while i < len(lines):
        m = re.search(r"<<-?\s*'?PY'?", lines[i])
        if not m:
            i += 1
            continue
        body, j = [], i + 1
        while j < len(lines) and lines[j].strip() != "PY":
            body.append(lines[j])
            j += 1
        code = "\n".join(body)
        nonempty = [l for l in code.split("\n") if l.strip()]
        ind = min(len(l) - len(l.lstrip()) for l in nonempty) if nonempty else 0
        code = "\n".join(l[ind:] if l.strip() else l for l in code.split("\n"))
        blocks += 1
        try:
            ast.parse(code)
            print("  ok  ", s.get("name"), "->", len(nonempty), "行 python")
        except SyntaxError as e:
            fails += 1
            print("  FAIL", s.get("name"), "->", e)
        i = j + 1

print(f"python 段落 {blocks} 個，語法失敗 {fails} 個")
names = [s.get("name") or s.get("uses") for s in steps]
print("步驟順序:")
for k, n in enumerate(names, 1):
    print(f"  {k:2d}. {n}")
if fails:
    sys.exit(1)
