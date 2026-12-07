"""check_workflow — 離線校驗 GitHub Actions workflow 可被 GitHub 解析。

檢查：YAML 可解析 / 結構鍵合法 / ${{ }} 表達式無「點取帶連字號屬性」这类 GitHub 解析器會報
Unrecognized named-value 的寫法 / steps.<id> 都有對應 id: / 根 context 為已知名稱。
用法: python tools/check_workflow.py [.github/workflows/scan.yml]
"""
from __future__ import annotations

import re
import sys

import yaml

ROOTS = {"github", "inputs", "steps", "secrets", "env", "vars", "matrix", "needs",
         "strategy", "runner", "job", "jobs", "hashFiles", "fromJSON", "toJSON",
         "format", "contains", "startsWith", "endsWith", "always", "success",
         "cancelled"}

JOB_KEYS = {"needs", "if", "runs-on", "environment", "concurrency", "defaults",
            "env", "outputs", "permissions", "steps", "services", "container",
            "timeout-minutes", "continue-on-error", "strategy", "jobs", "uses", "with"}
STEP_KEYS = {"id", "if", "name", "uses", "with", "run", "shell", "working-directory",
             "env", "continue-on-error", "timeout-minutes", "container",
             "cancel-outside-timeout"}
TOP_KEYS = {"name", True, "on", "permissions", "concurrency", "defaults", "env",
            "jobs", "re-run-if", "run-name"}

EXPR = re.compile(r"\$\{\{(.*?)\}\}", re.S)
DOTTED = re.compile(r"[A-Za-z_][A-Za-z0-9_]*(?:\.[A-Za-z_0-9-]+)+")


def walk_exprs(node, path=""):
    if isinstance(node, dict):
        for k, v in node.items():
            yield from walk_exprs(v, f"{path}.{k}")
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_exprs(v, f"{path}[{i}]")
    elif isinstance(node, str):
        for m in EXPR.finditer(node):
            yield path, m.group(1).strip()


def main():
    fp = sys.argv[1] if len(sys.argv) > 1 else ".github/workflows/scan.yml"
    raw = open(fp, encoding="utf-8").read()
    fails, notes = [], []

    try:
        doc = yaml.safe_load(raw)
    except Exception as exc:
        print(f"FAIL YAML 解析: {exc}")
        return 1
    print(f"[1] YAML 可解析（safe_load）")

    bad_top = [k for k in doc if str(k) not in {str(x) for x in TOP_KEYS}]
    if bad_top:
        fails.append(f"頂層未知鍵: {bad_top}")
    if "jobs" not in doc:
        fails.append("缺少 jobs")

    # 結構鍵
    for jn, job in (doc.get("jobs") or {}).items():
        unk = [k for k in job if k not in JOB_KEYS]
        if unk:
            fails.append(f"job {jn} 未知鍵: {unk}")
        for st in job.get("steps") or []:
            unk = [k for k in st if k not in STEP_KEYS]
            if unk:
                fails.append(f"job {jn} 步驟 {st.get('name') or st.get('uses')} 未知鍵: {unk}")

    # 表達式
    ids = {st.get("id") for jn, job in (doc.get("jobs") or {}).items()
           for st in (job.get("steps") or []) if st.get("id")}
    n_expr = 0
    for path, expr in walk_exprs(doc):
        n_expr += 1
        for chain in DOTTED.findall(expr):
            if "-" in chain:
                fails.append(f"{path}: 點取帶連字號 → {chain}（GitHub 會把它當減號，報 Unrecognized named-value）；"
                             f"改用 ['{chain.split('.',1)[1]}'] 索引語法或正確輸出名")
        root = expr.split(".")[0].split("(")[0].strip().strip("'\"")
        if root and not root.isdigit() and root not in ROOTS and not expr.strip().startswith(("'", '"')):
            notes.append(f"{path}: 根 context = {root}")
        for m in re.finditer(r"\bsteps\.([A-Za-z_0-9]+)\.", expr):
            if m.group(1) not in ids:
                fails.append(f"{path}: steps.{m.group(1)} 沒有對應的 id:（可用 id: {sorted(i for i in ids if i)}）")
    print(f"[2] ${{{{ }}}} 表達式 {n_expr} 條，點取連字號檢查通過" if not any("連字號" in f for f in fails)
          else "[2] 表達式檢查有問題")
    print(f"[3] 宣告的 step id: {sorted(i for i in ids if i)}")
    if "environment" in raw:
        env_block = re.search(r"environment:\s*\n\s+name:\s*(\S+)\n\s+url:\s*([^#\n]+)", raw)
        if env_block:
            print(f"[4] environment: {env_block.group(1)} url: {env_block.group(1) and env_block.group(2).strip()}")

    uses = sorted({st["uses"] for jn, job in (doc.get("jobs") or {}).items()
                   for st in (job.get("steps") or []) if st.get("uses")})
    print(f"[5] uses: {' | '.join(uses)}")

    # workflow_dispatch inputs 的鍵與選項（GitHub 只認 options；choices 會被當成「無選項」→ dispatch 422）
    on = doc.get("on") if doc.get("on") is not None else doc.get(True)
    if isinstance(on, dict) and "workflow_dispatch" in on:
        wd = on.get("workflow_dispatch") or {}
        inp = wd.get("inputs") or {}
        if not isinstance(inp, dict):
            fails.append("workflow_dispatch.inputs 必須是 mapping")
        for name, spec in inp.items():
            if not isinstance(spec, dict):
                fails.append(f"inputs.{name} 必須是 mapping")
                continue
            unknown = [k for k in spec if k not in {"description", "required", "type", "default", "options"}]
            if unknown:
                fails.append(f"inputs.{name} 有 GitHub 不認識的鍵 {unknown}"
                             + ("（GitHub 的選項鍵是 options，不是 choices；寫錯會讓允許清單变空，dispatch 回 422）"
                                if "choices" in unknown else ""))
            if spec.get("type") == "choice" and not spec.get("options"):
                fails.append(f"inputs.{name} type=choice 但沒有 options → dispatch 任何值都會被拒")
            dft = spec.get("default")
            if spec.get("type") == "choice" and dft is not None and dft not in spec.get("options", []):
                fails.append(f"inputs.{name} 的 default {dft!r} 不在 options 裡")
        print(f"[6] workflow_dispatch inputs: {list(inp)}")

    for n in notes:
        print("NOTE", n)
    if fails:
        print("-" * 60)
        for f in fails:
            print("FAIL", f)
        print(f"\n{len(fails)} 項不合格")
        return 1
    print("=" * 60)
    print("ALL PASS：workflow 離線校驗通過")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
