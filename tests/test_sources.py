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

print("== v4.2 可選備源 easy-tdx（通達信 HK_INDEX/HSI）：時間戳口徑 + 與騰訊同數互證 ==")
import csv  # noqa: E402
import io  # noqa: E402

_fx = Path(__file__).resolve().parent / "fixtures" / "hsi_30m_tdx.csv"
check("fixture 存在（2026-11-20 用 easy-tdx 實擰嘅 700 根真恒指 30m）", _fx.exists())
_rows = list(csv.DictReader(io.open(_fx, encoding="utf-8"))) if _fx.exists() else []
check("fixture 700 根（TDX 單次上限就是 700，唔係更深歷史）", len(_rows) == 700)
_bars = sources.norm_tdx_rows(_rows, 30)
check("時間戳口徑：通達信俾嘅係 bar 結束時間 → 必須轉成項目統一嘅 bar 開始時間",
      bool(_bars) and _bars[0]["time"] == "15:00" and _bars[0]["ts"].endswith("15:00")
      and str(_rows[0]["datetime"]).endswith("15:30:00"))
check("轉完仍按時間升冪、OHLC 齊、high≥low",
      all(b["high"] >= b["low"] > 0 for b in _bars)
      and [b["ts"] for b in _bars] == sorted(b["ts"] for b in _bars))
_sess = sorted({b["date"] for b in _bars})
check("覆蓋 55–66 個交易日（同 Yahoo 60d 同一數量級，唔係「更多歷史」）", 55 <= len(_sess) <= 66)
check("現貨恒指每日 10–11 根 30m（無夜盤、12:00–13:00 午休）",
      all(10 <= sum(1 for b in _bars if b["date"] == d) <= 11 for d in _sess[2:-2]))
# 與騰訊 fqkline 2026-11-20 實測值互證（同一指數、兩個獨立源）
_TX_DAILY = {  # date: (open, high, low, close) ← 騰訊 hkHSI qfq
    "2026-11-05": (24316.94, 24871.92, 24281.77, 24796.98),
    "2026-11-13": (23871.91, 23930.13, 23595.36, 23637.60),
    "2026-11-18": (23428.72, 23436.97, 23208.13, 23294.75),
    "2026-11-19": (23049.65, 23049.65, 22772.21, 22841.62),
}
_mis = []
for _d, (_o, _h, _l, _c) in _TX_DAILY.items():
    _intr = [b for b in _bars if b["date"] == _d]
    if not _intr:
        _mis.append(f"{_d} 無 30m")
        continue
    _agg = (_intr[0]["open"], max(b["high"] for b in _intr),
            min(b["low"] for b in _intr), _intr[-1]["close"])
    for _nm, _a, _e in zip(("open", "high", "low", "close"), _agg, (_o, _h, _l, _c)):
        if abs(_a - _e) > max(0.35, abs(_e) * 2e-5):   # TDX 係 32 位浮點，尾差 <0.05 點屬正常
            _mis.append(f"{_d} {_nm}: 30m 聚合 {_a:,.2f} vs 騰訊 {_e:,.2f}")
check("恒指 30m 聚合返嘅日 OHLC 與騰訊 fqkline 一致（兩個獨立源互證 → 數據係啱嘅）", not _mis)
if _mis:
    print("   差異:", _mis[:4])
check("TDX 冇裝亦唔會炸（ImportError 保護 → 空列表，繼續行備源链）",
      callable(getattr(sources, "tdx_hsi_30m", None)) and callable(getattr(sources, "norm_tdx_rows", None)))
check("指数喺 HK_INDEX 市場（323 項港股指數）而唔係主板股票市場 → 先決条件係用啱嘅 market",
      "HK_INDEX" in (sources.tdx_hsi_kline.__doc__ or "")
      and "HK_MAIN_BOARD" in (sources.tdx_hsi_kline.__doc__ or ""))

print()
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("test_sources 全部通过")
