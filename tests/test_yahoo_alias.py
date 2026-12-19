"""Yahoo 類股代號對照（BRK.A → BRK-A）的迴歸測試。

2026-12-19：CI 用 80 檔/片的批次，BRK.A / BRK.B / HEI.A / MOG.A / UHAL.B 每次都被
判「查無資料」，最後被 auto_blacklist 當退市拉黑——實際上 Yahoo 只是用連字號。
universe 的 us_symbols.csv 早就有 yahoo_symbol 欄，這條測試守住「對照表一路帶到
download_daily，且回傳 key 仍是顯示代號」這個契約。
"""
import os
import sys
import types

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import hermes_core as hc  # noqa: E402


def _fake_yf(monkeypatch, seen):
    """假的 yfinance.download：只認得 BRK-A，回 MultiIndex(ticker, field) 的 DataFrame。"""
    def download(tickers, period="2y", interval="1d", **kw):
        seen.append(tickers)
        names = str(tickers).split()
        if len(names) != 1 or names[0] != "BRK-A":
            return pd.DataFrame()
        idx = pd.bdate_range("2026-01-01", periods=30)
        cols = pd.MultiIndex.from_product(
            [["BRK-A"], ["Open", "High", "Low", "Close", "Adj Close", "Volume"]])
        data = np.zeros((30, 6))
        data[:, 0] = data[:, 1] = data[:, 2] = data[:, 3] = data[:, 4] = 600000.0
        data[:, 5] = 1000.0
        return pd.DataFrame(data, index=idx, columns=cols)

    mod = types.SimpleNamespace(download=download)
    monkeypatch.setitem(sys.modules, "yfinance", mod)


def test_alias_downloads_yahoo_symbol_but_keys_display_symbol(monkeypatch):
    seen = []
    _fake_yf(monkeypatch, seen)
    rep = {}
    frames = hc.download_daily(["BRK.A"], period="5y", report=rep, alias={"BRK.A": "BRK-A"})
    assert seen and seen[0] == "BRK-A", f"下載應直接用 Yahoo 代號，實際 {seen}"
    assert list(frames) == ["BRK.A"], "回傳 key 必須是顯示代號（榜單/K 線檔名靠它）"
    assert len(frames["BRK.A"]) == 30
    assert rep == {}, "抓到了就不該寫進 report（否則 auto_blacklist 會誤拉黑）"


def test_no_alias_falls_back_to_derivation(monkeypatch):
    """沒給 alias 時仍要能靠「. → -」補抓（單機手動跑、舊 shard 相容）。"""
    seen = []
    _fake_yf(monkeypatch, seen)
    frames = hc.download_daily(["BRK.A"], period="5y")
    assert list(frames) == ["BRK.A"]
    assert any("BRK-A" in s for s in seen), f"補抓候選應含 BRK-A，實際 {seen}"


def test_universe_carries_yahoo_symbol():
    """us_symbols.csv 的 yahoo_symbol 欄要被 load_pool_with_yahoo 讀出來。"""
    csv_path = os.path.join("data", "universe_a", "us_symbols.csv")
    if not os.path.exists(csv_path):
        pytest.skip("universe csv 不在本機（CI 由 data-share 倉庫掛載）")
    syms, ymap = hc.load_pool_with_yahoo("data/universe_a")
    assert syms, "股票池不能為空"
    if "BRK.A" in syms:
        assert ymap.get("BRK.A") == "BRK-A"
        assert "BRK.A" not in ymap.values()      # 對照表只收「不同」的
    assert hc.load_pool("data/universe_a") == syms  # 舊簽名向後相容
