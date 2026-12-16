# -*- coding: utf-8 -*-
"""驗 .github/workflows/scan.yml：
  1) YAML 可解析
  2) 每個 heredoc 的 python 段落可 parse
  3) `if:` 表達式裡不出現該層不可用的 context（實測踩過：step 的 if 用 secrets. 會整份
     workflow Startup Failure，Actions 只在 run 開始前報錯，本機不驗就會白推一次）
"""
import ast
import io
import re
import sys

import yaml

sys.stdout.reconfigure(encoding="utf-8")
doc = yaml.safe_load(open(".github/workflows/scan.yml", encoding="utf-8"))
steps = doc["jobs"]["scan"]["steps"]
print("steps:", len(steps))

# ---- 3) if 表達式的 context 可用性（GitHub 文件裡的可用性表，只列會踩的幾個）----
ALLOW = {
    "job": {"github", "needs", "vars", "inputs", "matrix"},
    "step": {"github", "needs", "strategy", "matrix", "job", "runner", "env", "vars", "steps", "inputs"},
}
CTX = re.compile(r"\b([a-zA-Z_][\w-]*)\s*\.")
lint_fails = 0


def lint_if(where: str, expr: str, level: str):
    global lint_fails
    if not expr:
        return
    # 只看字串外的 context 名（'off' 這種帶引號的字面值先拿掉，避免誤判）
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", " ", expr)
    used = {m.group(1) for m in CTX.finditer(bare)}
    bad = sorted(n for n in used if n not in ALLOW[level])
    if bad:
        lint_fails += 1
        print(f"  FAIL if@{where}: 該層不可用的 context {bad} → {expr}")


for jname, jdef in doc["jobs"].items():
    lint_if(f"jobs.{jname}", jdef.get("if") or "", "job")
for s in steps:
    lint_if(s.get("name") or s.get("uses") or "?", s.get("if") or "", "step")
print(f"if 表達式檢查：失敗 {lint_fails} 處")
if lint_fails:
    sys.exit(1)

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
