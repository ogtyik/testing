# -*- coding: utf-8 -*-
"""回歸：確認 tools/check_workflow.py 會抓到「step 的 if 裡用 secrets.」這種寫法。
做法是把壞的 if 暫存成 _scratch/scan_bad.yml，用同樣的 linter 邏輯跑它（不動正式檔）。
"""
import ast
import os
import re
import shutil
import subprocess
import sys

sys.stdout.reconfigure(encoding="utf-8")
GOOD = ".github/workflows/scan.yml"
BAD = "_scratch/scan_bad.yml"
TMP = "_scratch/scan_under_test.yml"

os.makedirs("_scratch", exist_ok=True)
t = open(GOOD, encoding="utf-8").read()
# 港股版 workflow 的 Discord step 是 `!cancelled() && inputs.post_discord != 'disabled'`
# （美股版寫法不同，這裡跟著本倉的實際寫法抓 needle）
needle = "inputs.post_discord != 'disabled'"
assert needle in t, "找不到要驗證的步驟，linter 回歸測試沒意義"
bad = t.replace(needle, needle + " && secrets.DISCORD_WEBHOOK_URL != ''", 1)
open(BAD, "w", encoding="utf-8").write(bad)

linter = open("tools/check_workflow.py", encoding="utf-8").read()
linter = linter.replace('open(".github/workflows/scan.yml"', 'open(sys.argv[1] if len(sys.argv) > 1 else ".github/workflows/scan.yml"', 1)
open("_scratch/_lint.py", "w", encoding="utf-8").write(linter)

print("== 正確版：")
print(subprocess.run([sys.executable, "_scratch/_lint.py", GOOD], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout.strip())
r = subprocess.run([sys.executable, "_scratch/_lint.py", BAD], capture_output=True, text=True, encoding="utf-8", errors="replace")
print("== 壞版（secrets. 在 step if）：")
print("\n".join(r.stdout.strip().splitlines()[:4]))
print("坏版 exit code =", r.returncode, "（非 0 才代表 linter 抓到了）")
ok = r.returncode != 0 and "secrets" in r.stdout
print("回归属于成功抓到:", ok)
sys.exit(0 if ok else 1)
