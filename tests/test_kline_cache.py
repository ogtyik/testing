"""K 線快取與增量下載的契約測試（2026-12-19 引入 actions/cache 時新增）。

守的是四件事，任何一件破了都會讓「快取」從省時間變成出錯或長胖：
1. round-trip 不丟欄（AdjClose 丟了，adjust='adjusted' 的引擎結果就變了）
2. max_bars 裁剪（快取體積的天花板）
3. 新鮮度看資料日期、不看 mtime（CI 每天 checkout，mtime 永遠是新的）
4. 增量模式傳的是 start= 而不是 period=，且整批空不算退市
"""
import os
import sys
from datetime import date, timedelta

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import hermes_core as hc  # noqa: E402
from core import kline_cache as kc  # noqa: E402


def frame(n=120, start="2025-01-02", base=100.0):
    idx = pd.bdate_range(start, periods=n)
    c = base + np.arange(n, dtype=float) * 0.5
    return pd.DataFrame({"Open": c, "High": c + 1, "Low": c - 1, "Close": c,
                         "AdjClose": c * 0.99, "Volume": np.full(n, 1_000_000.0)}, index=idx)


def test_round_trip_keeps_all_columns(tmp_path):
    df = frame()
    kc.write(str(tmp_path), "AAPL", df)
    got = kc.read(str(tmp_path), "AAPL")
    assert got is not None
    assert list(got.columns) == ["Open", "High", "Low", "Close", "AdjClose", "Volume"]
    assert len(got) == len(df)
    assert got.index[0] == df.index[0] and got.index[-1] == df.index[-1]
    # 價格 4 位小數、量整數
    assert abs(float(got["AdjClose"].iloc[-1]) - float(df["AdjClose"].iloc[-1])) < 1e-4
    assert float(got["Volume"].iloc[-1]).is_integer()


def test_max_bars_caps_growth(tmp_path):
    kc.write(str(tmp_path), "MSFT", frame(300), max_bars=50)
    got = kc.read(str(tmp_path), "MSFT")
    assert len(got) == 50
    # 留的是最近 50 根
    assert got.index[-1] == frame(300).index[-1]


def test_append_dedupes_and_prefers_new(tmp_path):
    old = frame(60)
    new = frame(60, start="2025-03-01", base=200.0)      # 與 old 有重疊日期、價格不同
    merged = kc.append(old, new, max_bars=1000)
    assert not merged.index.duplicated().any()
    assert merged.index.is_monotonic_increasing
    overlap = merged.index.intersection(new.index)
    assert len(overlap) > 0
    # 重疊日期以 new 為準
    d = overlap[-1]
    assert float(merged.loc[d, "Close"]) == pytest.approx(float(new.loc[d, "Close"]))


def test_freshness_uses_bar_date_not_mtime(tmp_path):
    # 20 個工作日從 100 天前起算 → 最後一根約 72 天前，屬過期；但檔案是剛寫的（mtime 新）
    df = frame(20, start=str(date.today() - timedelta(days=100)))
    kc.write(str(tmp_path), "OLD", df)
    assert kc.is_fresh(df, freshness_days=4) is False
    # 手動把最後一根挪到今天
    fresh = df.copy()
    fresh.index = list(fresh.index[:-1]) + [pd.Timestamp(date.today())]
    assert kc.is_fresh(fresh, freshness_days=4) is True


def test_partition_splits_three_ways(tmp_path):
    d = str(tmp_path)
    kc.write(d, "FRESH", frame(40, start=str(date.today() - timedelta(days=20))))
    kc.write(d, "STALE", frame(40, start=str(date.today() - timedelta(days=120))))
    fresh, stale, absent = kc.partition(["FRESH", "STALE", "NONE"], d, freshness_days=4)
    assert list(fresh) == ["FRESH"]
    assert list(stale) == ["STALE"]
    assert absent == ["NONE"]


def test_next_day():
    df = frame(5, start="2026-12-14")      # 週一
    assert kc.next_day(df) == "2026-12-19"  # 週五，隔天就是週六


def test_dir_stats(tmp_path):
    kc.write(str(tmp_path), "A", frame(10))
    kc.write(str(tmp_path), "B", frame(10))
    s = kc.dir_stats(str(tmp_path))
    assert s["files"] == 2 and s["bytes"] > 0


class _FakeYF:
    """假 yfinance：記下每次呼叫的 kwargs，回一個正常多代號 frame。"""

    def __init__(self):
        self.calls = []
        self.payload = None

    def download(self, tickers, **kw):
        self.calls.append((tickers, kw))
        if self.payload is not None:
            return self.payload
        cols = pd.MultiIndex.from_product([tickers.split(), ["Open", "High", "Low", "Close", "AdjClose", "Volume"]])
        idx = pd.bdate_range("2026-12-01", periods=10)
        data = np.arange(10 * len(tickers.split()) * 6, dtype=float).reshape(10, -1)
        return pd.DataFrame(data, index=idx, columns=cols)


def test_download_daily_uses_start_for_incremental(monkeypatch):
    fake = _FakeYF()
    monkeypatch.setitem(sys.modules, "yfinance", fake)
    got = hc.download_daily(["AAPL", "MSFT"], start="2026-12-18")
    assert "AAPL" in got and "MSFT" in got
    (_t, kw), *_ = fake.calls
    assert kw.get("start") == "2026-12-18"
    assert "period" not in kw


def test_download_daily_period_when_no_start(monkeypatch):
    fake = _FakeYF()
    monkeypatch.setitem(sys.modules, "yfinance", fake)
    hc.download_daily(["AAPL"], period="5y")
    (_t, kw), *_ = fake.calls
    assert kw.get("period") == "5y"
    assert "start" not in kw


def test_incremental_empty_does_not_mark_delisted(monkeypatch):
    """增量批次回空是「今天沒新 bar」，不能被當成退市寫進 report。"""
    fake = _FakeYF()
    fake.payload = pd.DataFrame()
    monkeypatch.setitem(sys.modules, "yfinance", fake)
    report = {}
    got = hc.download_daily(["AAPL", "MSFT"], start="2026-12-18", report=report, allow_empty=True)
    assert got == {}
    assert report == {}
    assert len(fake.calls) == 1     # 且沒有為每一隻做補抓


def test_prune_removes_orphans_and_caps(tmp_path, monkeypatch):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from scripts import prune_kline_cache as pk

    d = tmp_path / "klines"
    shards = tmp_path / "shards"
    d.mkdir()
    shards.mkdir()
    (shards / "symbols_01.txt").write_text("KEEP\n", encoding="utf-8")

    kc.write(str(d), "KEEP", frame(10))
    kc.write(str(d), "ORPHAN", frame(10))
    # 把孤兒檔的 mtime 推到 60 天前
    old = 1_000_000_000
    os.utime(os.path.join(str(d), "ORPHAN.json.gz"), (old, old))

    rc = None  # noqa: F841 — 下面用 argv 注入呼叫 main()
    monkeypatch.setattr(sys, "argv", ["prune", "--dir", str(d), "--shards-dir", str(shards),
                                      "--max-age-days", "45", "--hard-cap", "10"])
    assert pk.main() == 0
    left = sorted(f for f in os.listdir(str(d)) if f.endswith(".json.gz"))
    assert left == ["KEEP.json.gz"]
