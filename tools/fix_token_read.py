"""fix_token_read — 讓所有 gh_* 工具只取第一个 token、去空白，避免把多行內容塞進 header（會在外洩在錯誤訊息裡）。

用法: python tools/fix_token_read.py
"""
from __future__ import annotations

import glob
import io
import re

OLD = 'os.environ.get("GH_PAT") or os.environ.get("GH_TOKEN") or ""'
NEW = '_tok_from_env()'
OLD2 = "os.environ.get('GH_PAT') or os.environ.get('GH_TOKEN') or ''"
NEW2 = "_tok_from_env()"

HELPER = '''

def _tok_from_env() -> str:
    """只取第一個 token（去掉空白/換行/BOM），避免多行內容被當成 header 值而外洩在錯誤訊息裡。"""
    import os as _os
    raw = _os.environ.get("GH_PAT") or _os.environ.get("GH_TOKEN") or ""
    for line in raw.replace("\\ufeff", "").splitlines():
        line = line.strip()
        if line.lower().startswith(("ghp_", "github_pat_", "gho_", "ghu_", "ghs_")):
            return line
    parts = raw.replace("\\ufeff", "").split()
    return parts[0].strip() if parts else ""
'''


def main():
    changed = []
    for f in glob.glob("tools/gh_*.py"):
        src = io.open(f, encoding="utf-8").read()
        if "_tok_from_env" in src:
            print("skip", f)
            continue
        if OLD not in src and OLD2 not in src:
            print("沒有 token 讀取行，跳過", f)
            continue
        src = src.replace(OLD, NEW).replace(OLD2, NEW2)
        # 插到 import 區塊之後
        m = re.search(r"^(?:import|from)[^\n]*\n(?:(?:(?:import|from)[^\n]*|)\n)*", src, re.M)
        i = m.end() if m else 0
        src = src[:i] + HELPER + src[i:]
        io.open(f, "w", encoding="utf-8", newline="\n").write(src)
        changed.append(f)
        print("patched", f)
    print("合計", len(changed))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
