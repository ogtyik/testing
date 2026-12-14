#!/usr/bin/env python3
"""離線單元測試（唔打網絡）。行法：python tests/test_all.py

守住曾出過嘅 regression：符號格式（09988.HK vs 9988.HK）、fundf10 解析、
排名計算、降級 schema、basket 正規化、sanity check 等。
"""
import importlib.util
import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "rotation-html"))

import hk_kline  # noqa: E402
import momentum_scanner as ms  # noqa: E402
import build_etf_universe as beu  # noqa: E402
try:
    import build_market_data as bmd  # noqa: E402
except Exception as _e:  # noqa: BLE001
    # 只 build_market_data 依賴 akshare / yfinance / bs4；缺套件時應跳過該組，
    # 唔好連其餘 17 項純離線測試一齊 import 失敗。
    print(f"[skip] build_market_data 無法載入（{_e}），跳過降級鏈測試")
    bmd = None
import build_report as br  # noqa: E402


def synthetic_history(symbols, n=300, seed=1):
    rnd = random.Random(seed)
    dates = [f"2026-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)][:n]
    hist = {}
    for i, sym in enumerate(symbols):
        v = 10.0 + i
        rows = []
        for d in dates:
            v *= 1 + rnd.gauss(0.0005, 0.02)
            rows.append({"date": d, "open": v, "high": v * 1.01, "low": v * 0.99,
                         "close": round(v, 4), "volume": 1000000})
        hist[sym] = rows
    return hist


class TestSymbolFormat(unittest.TestCase):
    def test_yahoo_symbol(self):
        # 呢個係曾出過嘅严重 bug：5 位補零代碼直接俾 Yahoo 會 Quote not found
        self.assertEqual(hk_kline._yahoo_symbol("09988.HK"), "9988.HK")
        self.assertEqual(hk_kline._yahoo_symbol("00700.HK"), "0700.HK")
        self.assertEqual(hk_kline._yahoo_symbol("00020.HK"), "0020.HK")
        self.assertEqual(hk_kline._yahoo_symbol("00005.HK"), "0005.HK")
        self.assertEqual(hk_kline._yahoo_symbol("01810.HK"), "1810.HK")
        self.assertEqual(hk_kline._yahoo_symbol("03696.HK"), "3696.HK")

    def test_normalize_symbol(self):
        self.assertEqual(beu.normalize_symbol("00700"), "00700.HK")
        self.assertEqual(beu.normalize_symbol("09988"), "09988.HK")
        with self.assertRaises(ValueError):
            beu.normalize_symbol("600519")   # 6 位 A 股代碼唔合法
        with self.assertRaises(ValueError):
            beu.normalize_symbol("0981")     # 4 位唔合法（池一律 5 位補零）


class TestRanking(unittest.TestCase):
    def test_percentile_ranks(self):
        vals = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.0}
        ranks = ms.percentile_ranks(vals)
        self.assertEqual(ranks["a"], 0.0)
        self.assertEqual(ranks["d"], 100.0)
        self.assertTrue(all(0 <= v <= 100 for v in ranks.values()))
        # 同值取平均秩
        tied = ms.percentile_ranks({"x": 1.0, "y": 1.0, "z": 2.0})
        self.assertEqual(tied["x"], tied["y"])

    def test_sma_series(self):
        closes = list(range(1, 261))
        sma = ms.sma_series(closes, window=250)
        self.assertIsNone(sma[248])
        self.assertIsNotNone(sma[249])
        self.assertAlmostEqual(sma[249], sum(closes[:250]) / 250, places=6)

    def test_empty_result_schema(self):
        er = ms.empty_result("2026-12-08", 78, "2800.HK", 3)
        for key in ("scan_date", "benchmark", "universe_total", "valid_count",
                    "missing_count", "rank_formula", "cat_strong",
                    "cat_near_sma", "top_full", "stock_candles"):
            self.assertIn(key, er)
        self.assertEqual(er["valid_count"], 0)
        self.assertEqual(er["missing_count"], 3)


class TestFundF10Parse(unittest.TestCase):
    RAW = """
    var apidata={ content:"<div class='box'><div class='boxitem w790'>
    <h4>截止至：<font class='px12'>2026-09-30</font></h4>
    <table class='w782'><tr><th>序號</th></tr>
    <tr><td>1</td><td><a>00700</a></td><td><a>騰訊控股</a></td><td>1</td><td>2</td><td>3</td><td>13.38%</td></tr>
    <tr><td>2</td><td><a>09988</a></td><td><a>阿里巴巴</a></td><td>1</td><td>2</td><td>3</td><td>9.14%</td></tr>
    <tr><td>3</td><td><a>09988</a></td><td><a>阿里巴巴重複</a></td><td>1</td><td>2</td><td>3</td><td>9.14%</td></tr>
    <tr><td>4</td><td><a>600519</a></td><td><a>貴州茅台雜行</a></td><td>1</td><td>2</td><td>3</td><td>5.00%</td></tr>
    <tr><td>5</td><td><a>03690</a></td><td><a>美團</a></td><td>1</td><td>2</td><td>3</td><td>9.49%</td></tr>
    <tr><td>6</td><td><a>09618</a></td><td><a>京東雜行</a></td><td>1</td><td>2</td><td>3</td><td>8,452.03</td></tr>
    </table></div></div>"};
    """

    def test_parse(self):
        out, as_of = beu.parse_fundf10_holdings(self.RAW, 10)
        self.assertEqual(as_of, "2026-09-30")
        syms = [s for s, _, _ in out]
        self.assertEqual(syms, ["00700.HK", "09988.HK", "03690.HK"])
        # 重複代碼去重；6 位 A 股代碼剔除；非百分數比例欄剔除
        self.assertNotIn("600519.HK", syms)

    def test_parse_empty(self):
        with self.assertRaises(RuntimeError):
            beu.parse_fundf10_holdings("no boxitem here", 10)


class TestBuildReport(unittest.TestCase):
    def test_fmt_and_parse_pct(self):
        self.assertEqual(br.fmt_pct(0.0123), "+1.2%")
        self.assertEqual(br.fmt_pct(-0.001), "-0.1%")
        self.assertEqual(br.fmt_pct(None), "—")
        self.assertAlmostEqual(br.parse_pct_str("+1.5%"), 0.015)
        self.assertIsNone(br.parse_pct_str("—"))

    def test_regime(self):
        up_rows = [{"day_rel": 0.01} for _ in range(9)]
        rg = br.regime_from_breadth(up_rows, [])
        self.assertIn("擴散", rg["label"])
        down_rows = [{"day_rel": -0.01} for _ in range(7)]
        rg2 = br.regime_from_breadth(down_rows, [{"區間": "當日", "方向": "淨流出", "金額": "-50億"}])
        self.assertIn("收斂", rg2["label"])
        self.assertEqual(rg2["attitude"], "防守")

    def test_weekly_block(self):
        hist = synthetic_history(["00700.HK", "09988.HK", "3690.HK", "9618.HK",
                                  "2318.HK", "1299.HK", "2628.HK", "0966.HK",
                                  "2800.HK"])
        rows = br.weekly_block(hist, br.CORE_SECTORS[:2])
        self.assertEqual(len(rows), 2)
        for r in rows:
            self.assertIn("ret5_rel", r)
            self.assertIn("rank_delta", r)
        names = {r["name"] for r in rows}
        self.assertEqual(names, {"科技", "保險"})

    def test_etf_sector_rows(self):
        hist = synthetic_history(["00700.HK", "09988.HK", "03690.HK", "9618.HK",
                                  "2318.HK", "1299.HK", "2628.HK", "0966.HK"])
        eh = {"etfs": {"159751": {"name": "港股通科技ETF鵬華", "sector": "科技",
                                  "holdings": [{"sym": "00700.HK", "name": "騰訊", "weight": 9.0},
                                               {"sym": "09988.HK", "name": "阿里", "weight": 9.0},
                                               {"sym": "3690.HK", "name": "美團", "weight": 9.0},
                                               {"sym": "9618.HK", "name": "京東", "weight": 9.0}]}}}
        rows = br.etf_sector_rows(eh, hist, 0.0, 0.0, 0.0)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r["name"], "ETF·科技")
        self.assertEqual(r["etf_code"], "159751")
        self.assertIsNotNone(r["day_rel"])

    def test_southbound_sanity(self):
        self.assertEqual(br.southbound_sanity_note([]), "")
        self.assertIn("少於 5 筆", br.southbound_sanity_note([{"淨買額": 1.0}] * 3))
        self.assertIn("偏離常態", br.southbound_sanity_note(
            [{"淨買額": 900.0}] * 20))
        self.assertEqual(br.southbound_sanity_note([{"淨買額": 50.0}] * 20), "")

    def test_basket_candles(self):
        hist = synthetic_history(["00700.HK", "09988.HK", "3690.HK", "9618.HK",
                                  "00002.HK"])
        bench = [{"date": r["date"], "close": r["close"]} for r in hist["00002.HK"]]
        candles = br.build_basket_candles(
            [{"name": "科技", "symbols": ["00700.HK", "09988.HK", "3690.HK", "9618.HK"]}],
            hist, bench)
        self.assertIn("科技", candles)
        cd = candles["科技"]
        self.assertEqual(len(cd["dates"]), len(cd["basket"]))
        self.assertEqual(len(cd["basket"]), len(cd["bench"]))


    # ── 2026-12 新增：三窗一致性／貢獻分解／Watchlist／北水板塊化 ──

    def test_persistence_states(self):
        rows = [
            {"name": "A", "rel5": 1, "rel20": 2, "rel60": 3},
            {"name": "B", "rel5": -1, "rel20": 2, "rel60": 3},
            {"name": "C", "rel5": 1, "rel20": -2, "rel60": -3},
            {"name": "D", "rel5": -1, "rel20": -2, "rel60": -3},
        ]
        out = {r["name"]: r["state"] for r in br.persistence_rows(rows)}
        self.assertEqual(out["A"], "三窗同向強")
        self.assertEqual(out["B"], "強勢回踩")
        self.assertEqual(out["C"], "短線反彈")
        self.assertEqual(out["D"], "三窗同向弱")
        # 缺 60 日的行直接跳過（唔好當地 0 處理）
        self.assertEqual(br.persistence_rows([{"name": "E", "rel5": 1, "rel20": 1}]), [])

    def test_contribution_sums_to_excess(self):
        hist = synthetic_history(["00700.HK", "09988.HK"])
        closes = {s: [r["close"] for r in hist[s]] for s in hist}
        b = br.pct(closes["00700.HK"][-1], closes["00700.HK"][-21])
        rows = [{"name": "科技", "symbols": ["00700.HK", "09988.HK"], "kind": "basket"}]
        out = br.contribution_rows(rows, closes, b)[0]
        # 成員貢獻加總＝板塊超額（等權口徑自洽）
        self.assertAlmostEqual(out["excess"], round(sum(p["c"] for p in out["parts"]), 2), delta=0.02)
        self.assertEqual(out["n"], 2)
        self.assertLessEqual(out["breadth"], out["n"])

    def test_watchlist_conditions(self):
        mom = {"top_full": [
            {"Symbol": "02700.HK", "Name": "x", "DistToSMA250": 8.0, "SMA250Slope": 1.2,
             "RankDelta": 5.0, "VolRatio": 1.0, "Rank": 90.0},
            {"Symbol": "02800.HK", "Name": "y", "DistToSMA250": 30.0, "SMA250Slope": -1.0,
             "RankDelta": -3.0, "VolRatio": 3.0, "Rank": 88.0},
        ]}
        out = br.watchlist_rows(mom)
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0]["Symbol"], "02700.HK")
        self.assertEqual(out[0]["score"], 4)

    def test_sector_rows_rel60(self):
        hist = synthetic_history(["00700.HK", "09988.HK", "00002.HK"])
        closes = {s: [(r["date"], r["close"]) for r in hist[s]] for s in hist}
        defs = [{"name": "科技", "symbols": ["00700.HK", "09988.HK"]}]
        bench = hist["00002.HK"]
        b60 = br.pct(bench[-1]["close"], bench[-61]["close"])
        rows = br.build_sector_rows([], defs, "板塊", closes, None, None, None, b60)
        self.assertIsNotNone(rows[0]["rel60"])
        self.assertTrue(rows[0]["rel60_s"].endswith("%"))
        # 冇 bench_60 就應該係 None，而唔係 0（避免假裝有數）
        rows0 = br.build_sector_rows([], defs, "板塊", closes, None, None, None, None)
        self.assertIsNone(rows0[0]["rel60"])
        self.assertEqual(rows0[0]["rel60_s"], "—")


@unittest.skipUnless(bmd is not None, "需要 akshare / yfinance / bs4")
class TestBuildMarketDataFallback(unittest.TestCase):
    """2026-12-14 regression：yfinance 批量下載俾 rate-limit（87/87 全滅）時，
    build_market_data.fetch_histories 原本直接擲 RuntimeError，成個 run 報紅；
    應降級行 hk_kline.fetch_all 鏈（yfinance → Yahoo v8 → 騰訊 → 東方財富）。"""

    def _synthetic_rows(self, sym, n=40):
        return [{"date": f"2026-10-{d:02d}", "close": 100.0 + d * 0.5} for d in range(1, n + 1)]

    def test_yfinance_empty_falls_back_to_chain(self):
        import pandas as pd
        syms = ["2800.HK", "0700.HK", "0939.HK"]
        real_download, real_fetch_all = bmd.yf.download, hk_kline.fetch_all
        try:
            bmd.yf.download = lambda *a, **k: pd.DataFrame()
            hk_kline.fetch_all = lambda s, **k: {x: (self._synthetic_rows(x), "test") for x in s}
            hist = bmd.fetch_histories(syms)
            self.assertEqual(set(hist), set(syms))
            self.assertTrue(all(len(v) >= 25 for v in hist.values()))
            self.assertIsInstance(hist["2800.HK"][0], tuple)
        finally:
            bmd.yf.download, hk_kline.fetch_all = real_download, real_fetch_all

    def test_yfinance_exception_falls_back(self):
        real_download, real_fetch_all = bmd.yf.download, hk_kline.fetch_all
        try:
            def boom(*a, **k):
                raise RuntimeError("YFRateLimitError: Too Many Requests. Rate limited.")
            bmd.yf.download = boom
            hk_kline.fetch_all = lambda s, **k: {x: (self._synthetic_rows(x), "test") for x in s}
            hist = bmd.fetch_histories(["2800.HK", "0700.HK"])
            self.assertIn("2800.HK", hist)
            self.assertIn("0700.HK", hist)
        finally:
            bmd.yf.download, hk_kline.fetch_all = real_download, real_fetch_all

    def test_partial_batch_failure_falls_back_per_symbol(self):
        # 批量下載只覆到一半，另一半行降級鏈，唔好成組報紅
        import pandas as pd
        idx = pd.date_range("2026-10-01", periods=40)
        df = pd.DataFrame({"Close": range(40, 80)}, index=idx)
        df.columns = pd.MultiIndex.from_product([["0700.HK"], ["Close"]])
        real_download, real_fetch_all = bmd.yf.download, hk_kline.fetch_all
        try:
            bmd.yf.download = lambda *a, **k: df
            hk_kline.fetch_all = lambda s, **k: {x: (self._synthetic_rows(x), "test") for x in s}
            hist = bmd.fetch_histories(["0700.HK", "2800.HK"])
            self.assertIn("0700.HK", hist)   # 批量源攞到
            self.assertIn("2800.HK", hist)   # 降級鏈補到
        finally:
            bmd.yf.download, hk_kline.fetch_all = real_download, real_fetch_all

    def test_benchmark_missing_everywhere_raises(self):
        # 基準股所有來源都攞唔到先至擲例外（冇咗佢成份報告嘅相對強弱無從計起）
        import pandas as pd
        real_download, real_fetch_all = bmd.yf.download, hk_kline.fetch_all
        try:
            bmd.yf.download = lambda *a, **k: pd.DataFrame()
            hk_kline.fetch_all = lambda s, **k: {"0700.HK": (self._synthetic_rows("0700.HK"), "test")}
            with self.assertRaises(RuntimeError):
                bmd.fetch_histories(["2800.HK", "0700.HK"])
        finally:
            bmd.yf.download, hk_kline.fetch_all = real_download, real_fetch_all


if __name__ == "__main__":
    unittest.main(verbosity=2)