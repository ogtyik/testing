"""fix_console_utf8 — 在腳本頂部（docstring 之後）插入 stdout/stderr 重新編碼為 utf-8 的防護。

Windows 控制台預設 CP960/GBK，腳本印 ✔ 或繁體中文會 UnicodeEncodeError 中途掛掉
（運算其實已完成）。跑一次即可，重複跑會跳過。

用法: python tools/fix_console_utf8.py            # 預設處理 tests/verify_*.py、combine.py、scanner_worker.py
      python tools/fix_console_utf8.py a.py b.py
"""
from __future__ import annotations

import glob
import io
import re
import sys

GUARD = (
    "import sys as _sys\n"
    "for _s in (_sys.stdout, _sys.stderr):\n"
    "    try:\n"
    "        _s.reconfigure(encoding=\"utf-8\")\n"
    "    except Exception:\n"
    "        pass\n"
)

DOC_RE = re.compile(r'^\s*(?:"""(?:.|\n)*?"""|\'\'\'(?:.|\n)*?\'\'\')', re.M)


FUT_RE = re.compile(r'^from __future__ import [^\n]*\n', re.M)


def main():
    targets = sys.argv[1:] or (glob.glob("tests/verify_*.py") + ["combine.py", "scanner_worker.py"])
    for f in targets:
        src = io.open(f, encoding="utf-8").read()
        # 先拿掉可能插錯位置的舊防護，再重新插到 docstring 與 __future__ import 之後
        src = src.replace("\n\n" + GUARD, "\n").replace(GUARD, "")
        m = DOC_RE.search(src)
        i = m.end() if m else 0
        fut = FUT_RE.search(src, i)
        while fut:
            i = fut.end()
            fut = FUT_RE.search(src, i)
        io.open(f, "w", encoding="utf-8", newline="\n").write(src[:i] + "\n\n" + GUARD + src[i:])
        print("ok", f)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
