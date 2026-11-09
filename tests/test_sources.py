# -*- coding: utf-8 -*-
"""yf_batch_last 分支测试：mock yfinance.download，不依赖网络。

锁定两条列结构分支（依赖 yfinance 版本行为，未来变化时第一时间暴露）：
- MultiIndex（多 ticker）→ `df[t]` 成功
- 普通列（单 ticker / 部分版本行为）→ `df[t]` 抛 KeyError → 回退整表

运行：python tests/test_sources.py（需 pandas + yfinance，venv 已装）
"""
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，✓/中文会抛 UnicodeEncodeError
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass
from unittest.mock import patch

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from briefing import sources  # noqa: E402

FAILED = 0


def check(name, cond):
    global FAILED
    if cond:
        print(f"  ✓ {name}")
    else:
        FAILED += 1
        print(f"  ✗ {name}")


print("== yf_batch_last：MultiIndex 分支（多 ticker）==")
multi = pd.DataFrame({
    ("^VIX", "Open"): [16.0, 16.5],
    ("^VIX", "Close"): [16.68, 17.6],
    ("DX-Y.NYB", "Open"): [103.0, 103.5],
    ("DX-Y.NYB", "Close"): [103.5, 103.6],
}, index=pd.to_datetime(["2026-10-21", "2026-10-22"]))
multi.columns = pd.MultiIndex.from_tuples(multi.columns)
with patch("yfinance.download", return_value=multi):
    out = sources.yf_batch_last(["^VIX", "DX-Y.NYB"])
check("VIX last=17.6（取最后收盘）", out.get("^VIX", {}).get("last") == 17.6)
check("DXY last=103.6", out.get("DX-Y.NYB", {}).get("last") == 103.6)
check("pct 正确（17.6/16.68-1）", abs(out["^VIX"]["pct"] - ((17.6 / 16.68 - 1) * 100)) < 0.01)
check("as_of=2026-10-22", out["^VIX"]["as_of"] == "2026-10-22")

print("== yf_batch_last：普通列分支（单 ticker / 版本行为）==")
single = pd.DataFrame({
    "Open": [16.0, 16.5],
    "Close": [16.68, 17.6],
}, index=pd.to_datetime(["2026-10-21", "2026-10-22"]))
with patch("yfinance.download", return_value=single):
    out1 = sources.yf_batch_last(["^VIX"])
check("单 ticker 普通列：VIX last=17.6", out1.get("^VIX", {}).get("last") == 17.6)
check("as_of 正确", out1["^VIX"]["as_of"] == "2026-10-22")

print("== yf_batch_last：空列表（不触发 import/网络）==")
check("空 tickers → 空 dict", sources.yf_batch_last([]) == {})

print()
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("test_sources 全部通过")
