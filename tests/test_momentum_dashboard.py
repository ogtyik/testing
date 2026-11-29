#!/usr/bin/env python3
"""口徑與回歸測試（不需要網路，全部用合成資料）。

執行：python -m unittest discover -s tests -v
這些測試對應本輪修掉的每個實際 bug，任何一條倒退都表示口徑又被改壞。
"""
import importlib.util
import json
import os
import sys
import unittest
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

spec = importlib.util.spec_from_file_location("md", ROOT / "scripts" / "momentum_dashboard.py")
md = importlib.util.module_from_spec(spec)
sys.modules["md"] = md
spec.loader.exec_module(md)

import numpy as np
import pandas as pd


def make_series(dates, level=100.0, drift=0.0):
    """線性合成收盤：drift 為每日報酬"""
    px = [level * (1 + drift) ** i for i in range(len(dates))]
    return pd.DataFrame({"open": px, "high": px, "low": px, "close": px,
                         "volume": [1_000_000] * len(dates)}, index=pd.DatetimeIndex(dates))


class SyntheticFetcher(md.BasePriceFetcher):
    """可控制日曆的測試用資料源"""
    name = "synthetic"

    def __init__(self, calendar, series_map):
        self.calendar = calendar
        self.series = series_map
        self.fetch_stats = {"attempts": 0, "failures": 0, "fallback_ok": 0}

    def fetch_history(self, ticker, days=252):
        return self.series.get(ticker, pd.DataFrame()).copy()

    def fetch_history_batch(self, tickers, days=252):
        return {t: self.series.get(t, pd.DataFrame()).copy() for t in tickers if t in self.series}

    def fetch_info(self, ticker):
        return {"name": ticker, "currency": "USD"}

    def fetch_info_batch(self, tickers):
        return {t: {"name": t, "currency": "USD"} for t in tickers}

    def get_benchmark(self, days=252):
        return self.series.get("SPY", pd.DataFrame()).copy()


class TestCalendarAlignment(unittest.TestCase):
    def setUp(self):
        # compute_all 的標的來自模組層 universe，測試時换成合成 universe（tearDown 還原）
        self._orig = (md.ASSETS_UNIVERSE, md.STRUCTURE_UNIVERSE, md.THEMATIC_UNIVERSE)
        md.ASSETS_UNIVERSE = {"U.S. Market": ["SPY", "OFFCAL", "NEW"]}
        md.STRUCTURE_UNIVERSE = {}
        md.THEMATIC_UNIVERSE = {}
        self.cal = pd.DatetimeIndex(pd.bdate_range("2025-01-02", periods=260))
        # SPY：完整日曆，每天 +0.1%
        spy = make_series(self.cal, drift=0.001)
        # OFFCAL：原市場少交易最後 2 天（模擬跨市場假日）
        off = make_series(self.cal[:-2], drift=0.004)
        # NEW：只有 30 根 bar（資料不足）
        new = make_series(self.cal[-30:], drift=0.01)
        self.fetcher = SyntheticFetcher(self.cal, {"SPY": spy, "OFFCAL": off, "NEW": new})
        self.engine = md.MomentumEngine(self.fetcher, "SPY", 252)

    def tearDown(self):
        md.ASSETS_UNIVERSE, md.STRUCTURE_UNIVERSE, md.THEMATIC_UNIVERSE = self._orig

    def test_benchmark_calendar_is_used(self):
        cal = self.engine.build_calendar()
        self.assertEqual(len(cal), 260)

    def test_offcalendar_ticker_measured_over_same_window(self):
        """舊版用 iloc 位置取值 → 跨市場假日會讓 20 日窗口覆蓋不同日期區間。"""
        views, meta = self.engine.compute_all()
        m = meta["metrics"]["OFFCAL"]
        self.assertIn("OFFCAL", meta["off_calendar"])
        # 對齊後 ret_20d 必須等於 SPY 日曆上 20 個交易日的報酬
        eng = self.engine
        close_al, _ = eng._align_to_calendar(self.fetcher.series["OFFCAL"], self.cal, eng.max_gap_sessions)
        expected = close_al.iloc[-1] / close_al.iloc[-21] - 1
        self.assertAlmostEqual(m.ret_20d, expected, places=10)

    def test_insufficient_history_is_nan_not_zero(self):
        """舊版 bar 數不足時回傳 0.0，等於宣稱「報酬 0%」並參與排名。"""
        views, meta = self.engine.compute_all()
        m = meta["metrics"]["NEW"]
        self.assertTrue(np.isnan(m.ret_120d), "120 日資料不足必須是 NaN")
        self.assertTrue(np.isnan(m.composite_rank) or m.ticker in meta["unranked"],
                        "資料不足的標的不進排名")
        self.assertIn("NEW", meta["insufficient"])

    def test_ytd_uses_prior_year_close(self):
        """舊版把「視窗內第一根 bar」當 YTD 基準 → 實為近 9~12 個月報酬。"""
        cal = pd.DatetimeIndex(pd.bdate_range("2025-06-02", periods=300))  # 跨到 2026 年
        spy = make_series(cal, drift=0.001)
        f = SyntheticFetcher(cal, {"SPY": spy})
        eng = md.MomentumEngine(f, "SPY", 252)
        calendar = eng.build_calendar()
        close_al, _ = eng._align_to_calendar(spy, calendar, 3)
        ytd = eng._ytd_return(close_al)
        valid = close_al.dropna()
        year = valid.index[-1].year
        prior = valid[valid.index < pd.Timestamp(year=year, month=1, day=1)]
        self.assertFalse(prior.empty)
        self.assertAlmostEqual(ytd, valid.iloc[-1] / prior.iloc[-1] - 1, places=12)


class TestDedupeAndPools(unittest.TestCase):
    def setUp(self):
        self.cal = pd.DatetimeIndex(pd.bdate_range("2025-01-02", periods=260))
        series = {"SPY": make_series(self.cal, drift=0.001)}
        for i, t in enumerate(["XLV", "XLP", "TLT", "GLD", "IBIT", "SOXL"]):
            series[t] = make_series(self.cal, drift=0.0005 * (i + 1))
        self.fetcher = SyntheticFetcher(self.cal, series)
        self.engine = md.MomentumEngine(self.fetcher, "SPY", 252)

    def test_same_ticker_has_one_metric_object(self):
        """XLV 同時屬於 structure 與 thematic；舊版會出現「XLV Rank 96」與「XLV Rank 91」。"""
        views, meta = self.engine.compute_all()
        s = [m for m in views["structure"].get("Market Cap Weighted Sectors", []) if m.ticker == "XLV"]
        t = [m for m in views["thematic"].get("Healthcare", []) if m.ticker == "XLV"]
        self.assertTrue(s and t)
        self.assertIs(s[0], t[0])
        self.assertEqual(s[0].composite_rank, t[0].composite_rank)

    def test_leveraged_etfs_excluded(self):
        _, meta = self.engine.compute_all()
        self.assertIn("SOXL", meta["excluded"])
        self.assertNotIn("SOXL", meta["metrics"])

    def test_asset_class_pools_separate_bonds_and_equity(self):
        _, meta = self.engine.compute_all()
        self.assertEqual(meta["metrics"]["TLT"].asset_class, "bond")
        self.assertEqual(meta["metrics"]["GLD"].asset_class, "commodity")
        self.assertEqual(meta["metrics"]["IBIT"].asset_class, "crypto")
        self.assertEqual(meta["metrics"]["XLV"].asset_class, "equity")
        # 債券池與股票池的 Rank 不可互相比較 → 必須各自標記母體大小
        self.assertNotEqual(meta["metrics"]["TLT"].pool_size, meta["metrics"]["XLV"].pool_size)


class TestVolumeSignals(unittest.TestCase):
    def test_obv_trend_is_normalized_and_bounded(self):
        cal = pd.DatetimeIndex(pd.bdate_range("2025-01-02", periods=120))
        df = make_series(cal, drift=0.002)
        close_al, vol_al = md.MomentumEngine._align_to_calendar(df, cal, 3)
        sig = md.MomentumEngine.calculate_volume_signals(close_al, vol_al, cal)
        # 除以「20 日常態換手」後，理論上 |值| 不會爆到 thousands of percent
        self.assertLess(abs(sig["obv_trend_pct"]), 110)

    def test_missing_volume_is_flagged_not_guessed(self):
        cal = pd.DatetimeIndex(pd.bdate_range("2025-01-02", periods=120))
        df = make_series(cal, drift=0.002)
        df["volume"] = 0
        close_al, vol_al = md.MomentumEngine._align_to_calendar(df, cal, 3)
        sig = md.MomentumEngine.calculate_volume_signals(close_al, vol_al, cal)
        self.assertEqual(sig["volume_note"], "no_volume_data")
        self.assertEqual(sig["obv_signal"], "neutral")

    def test_partial_bar_detection(self):
        """最後一根 bar 是「今天的盤中 bar」時要丟棄；若 tzdata 缺失則退回不丟棄（兩者都要一致）。"""
        try:
            from zoneinfo import ZoneInfo
            now_et = datetime.now(ZoneInfo("America/New_York"))
        except Exception:
            now_et = None
        today_et = pd.Timestamp(now_et.date()) if now_et else None
        cal = pd.DatetimeIndex(pd.date_range(end=today_et, periods=22)) if today_et is not None else \
            pd.DatetimeIndex(pd.bdate_range("2020-01-02", periods=22))
        expected = bool(now_et is not None and (now_et.hour < 16 or (now_et.hour == 16 and now_et.minute < 5)))
        self.assertEqual(md.MomentumEngine._partial_bar_cutoff(make_series(cal)), expected)
        # 明顯是歷史區間 → 一定不是盤中 bar
        old = pd.DatetimeIndex(pd.bdate_range("2020-01-02", periods=22))
        self.assertFalse(md.MomentumEngine._partial_bar_cutoff(make_series(old)))


class TestClassificationConsistency(unittest.TestCase):
    def test_action_rules_reachable(self):
        """舊版 _classify_action 拿 mid 的詞去比對 long 的詞，所有規則都不会命中。"""
        m = md.MomentumMetrics(ticker="A", name="A", price=1.0, change_1d_pct=0.0,
                               rel_5d=0.05, rel_20d=0.10, rel_60d=0.25)
        self.assertEqual(md.DashboardRenderer._classify_short(m), "轉強")
        self.assertEqual(md.DashboardRenderer._classify_mid(m), "轉強")
        self.assertEqual(md.DashboardRenderer._classify_long(m), "強勢")
        self.assertNotEqual(md.DashboardRenderer._classify_action(m), "觀察")

    def test_missing_data_classified_as_insufficient(self):
        m = md.MomentumMetrics(ticker="B", name="B", price=1.0, change_1d_pct=0.0)
        self.assertEqual(md.DashboardRenderer._classify_mid(m), "資料不足")
        self.assertIn("數據不足", md.DashboardRenderer._classify_action(m))


def _mk(t, comp=None, rel20=0.0, rel60=0.0, cls="equity"):
    return md.MomentumMetrics(ticker=t, name=t, price=1.0, change_1d_pct=0.0,
                              composite_rank=comp if comp is not None else float("nan"),
                              rel_20d=rel20, rel_60d=rel60, ret_20d=rel20,
                              asset_class=cls, rank_pool=cls)


class TestRendering(unittest.TestCase):
    def _dashboard(self, metrics):
        return md.DashboardData(generated_at="2026-01-01T00:00:00+00:00", report_date="2025-12-31",
                                assets={}, structure={}, thematic={}, spy_benchmark=None,
                                metrics=metrics, bench_last_date="2025-12-31",
                                pool_sizes={"equity": len(metrics)})

    def test_strong_list_deduped(self):
        d = self._dashboard([_mk("XLV", 95.0), _mk("XLV", 91.0), _mk("XLP", 98.0)])
        out = md.DashboardRenderer._generate_strong_list(d)
        self.assertEqual(out.count("XLV"), 1)
        self.assertIn("共 **2** 檔", out)

    def test_breadth_denominator_is_unique_equity(self):
        d = self._dashboard([_mk("A", 50.0, rel20=0.01), _mk("B", 50.0, rel20=-0.01),
                             _mk("T", 50.0, cls="bond")])
        out = md.DashboardRenderer._calc_breadth(d)
        self.assertIn("股票池 2 檔", out)

    def test_render_markdown_smoke(self):
        d = self._dashboard([_mk("SPY", 50.0, 0.0, 0.0), _mk("XLV", 91.0, 0.06, 0.08)])
        md_text = md.DashboardRenderer.render_markdown(d)
        for needed in ("數據日期", "一句話總結", "大類資產概覽", "真強勢", "資料品質與口徑"):
            self.assertIn(needed, md_text)


class TestUniverseHygiene(unittest.TestCase):
    DEAD = {"BTEC", "BTF", "DEFI", "ERUS", "EWRE", "GENE", "IRBO", "KBWR", "RGI", "ROOF", "RYU", "XBTF"}

    def test_no_dead_tickers_in_universe(self):
        """這 12 檔在 Yahoo 已 404 或無歷史，留在清單裡只會每期產生「抓不到資料」噪音。"""
        codes = set(md.get_all_tickers())
        self.assertFalse(codes & self.DEAD, f"仍殘留死代碼: {sorted(codes & self.DEAD)}")

    def test_no_implicit_string_concat_artifacts(self):
        """防呆：universe 排版錯誤會讓兩個代碼被串成一個（"EPHE" "EPU" → EPHEEPU）。"""
        for codes in [t for v in (md.ASSETS_UNIVERSE, md.STRUCTURE_UNIVERSE, md.THEMATIC_UNIVERSE)
                      for t in v.values()]:
            for t in codes:
                self.assertTrue(2 <= len(t) <= 6 and t.isalpha() and t.isupper(), f"可疑代碼 {t!r}")

    def test_macro_table_fits_mobile_width(self):
        """Discord 手機版寬度有限：大類資產表只能有 代碼 / 20日vsSPY / 60日vsSPY。"""
        d = md.DashboardData(generated_at="x", report_date="2026-01-02", assets={}, structure={}, thematic={},
                             spy_benchmark=None,
                             metrics=[_mk("SPY", 50.0, 0.0, 0.0), _mk("XLV", 91.0, 0.054, 0.115)],
                             pool_sizes={"equity": 2}, bench_last_date="2026-01-02")
        block = md.DashboardRenderer._generate_macro_table(d)
        # 只檢查 code fence 內的行（散文會自動折行，只有等寬區塊會錯位）
        inner = block.split("```")[1].strip("\n").split("\n")
        lines = [l for l in inner if l.strip() and l.strip() != "text"]
        for ln in lines:
            self.assertLessEqual(md._disp_w(ln), 30, f"這行在手機上會折行：{ln!r} ({md._disp_w(ln)})")
        joined = "\n".join(lines)
        self.assertIn("20日vsSPY", joined)
        self.assertIn("60日vsSPY", joined)
        self.assertNotIn("1日", lines[0])
        self.assertNotIn("60日 ", lines[0] + " ")   # 不該再有絕對報酬的 60日 欄位
        # 對齊：數值行的顯示寬度要與表頭一致（CJK 不能只用 len 對齊）
        self.assertEqual(md._disp_w(lines[0]), md._disp_w(lines[2]))

    def test_no_negative_zero(self):
        self.assertEqual(md.fmt_pct(-0.00001), "0.0%")
        self.assertEqual(md.fmt_pct(0.0), "0.0%")
        self.assertEqual(md.fmt_pct(-0.05), "-5.0%")

    def test_strong_note_assigns_ticker_to_one_group(self):
        d = md.DashboardData(generated_at="x", report_date="2026-01-02", assets={}, structure={}, thematic={},
                             spy_benchmark=None,
                             metrics=[_mk("BBH", 93.0), _mk("IHI", 92.0), _mk("XLP", 92.0)],
                             pool_sizes={"equity": 3})
        note = md.DashboardRenderer._generate_strong_sectors_note(d)
        self.assertEqual(note.count("BBH"), 1)
        self.assertEqual(note.count("IHI"), 1)


class TestWeekOverWeek(unittest.TestCase):
    def test_wow_handles_object_and_dict_mix(self):
        d = md.DashboardData(generated_at="x", report_date="2026-01-02", assets={}, structure={},
                             thematic={}, spy_benchmark=None,
                             metrics=[_mk("A", 95.0), _mk("B", 40.0)],
                             pool_sizes={"equity": 2})
        prev = {"report_date": "2025-12-26",
                "metrics": [{"ticker": "A", "composite_rank": 40.0},
                            {"ticker": "B", "composite_rank": 95.0}]}
        wow = md.week_over_week(d, prev)
        self.assertEqual(wow["entered_strong"], ["A"])
        self.assertEqual(wow["dropped_strong"], ["B"])
        self.assertEqual(wow["common_count"], 2)

    def test_old_schema_is_skipped_gracefully(self):
        d = md.DashboardData(generated_at="x", report_date="2026-01-02", assets={}, structure={},
                             thematic={}, spy_benchmark=None, metrics=[_mk("A", 95.0)])
        self.assertIsNone(md.load_prev_report(str(ROOT / "tests" / "_no_such_file.json")))


if __name__ == "__main__":
    unittest.main()
