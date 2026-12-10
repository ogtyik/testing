#!/usr/bin/env python3
"""离线单元测试（不打网絡）。行法：python tests/test_all.py

守住曾出过的 regression：A股代码→secid/Yahoo 格式、状态词法、北向成交额换算、
国家队增减解析、排名计算、降级 schema、ETF 折线正规化、sanity check 等。
"""
import datetime as dt
import random
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "scripts"))
sys.path.insert(0, str(REPO / "rotation-html"))

import cn_kline  # noqa: E402
import build_market_data as bmd  # noqa: E402
import build_etf_universe as beu  # noqa: E402
import momentum_scanner as ms  # noqa: E402
import build_report as br  # noqa: E402
import render_brief as rb  # noqa: E402


def synthetic_history(codes, n=300, seed=1):
    rnd = random.Random(seed)
    dates = [f"2026-{m:02d}-{d:02d}" for m in range(1, 13) for d in range(1, 29)][:n]
    hist = {}
    for i, code in enumerate(codes):
        v = 10.0 + i
        rows = []
        for d in dates:
            v *= 1 + rnd.gauss(0.0005, 0.02)
            rows.append({"date": d, "open": v, "high": v * 1.01, "low": v * 0.99,
                         "close": round(v, 4), "volume": 1000000})
        hist[code] = rows
    return hist


class TestCodeFormat(unittest.TestCase):
    def test_market_and_secid(self):
        # 沪市：5 开头 ETF、6 开头股票；深市：0/1/2/3 开头
        self.assertEqual(cn_kline.market_of("510300"), "1")
        self.assertEqual(cn_kline.market_of("600519"), "1")
        self.assertEqual(cn_kline.market_of("159915"), "0")
        self.assertEqual(cn_kline.market_of("159995"), "0")
        self.assertEqual(cn_kline.market_of("300750"), "0")
        self.assertEqual(cn_kline.market_of("002594"), "0")
        self.assertEqual(cn_kline.secid_of("510300"), "1.510300")
        self.assertEqual(cn_kline.secid_of("159995"), "0.159995")
        self.assertEqual(cn_kline.secid_of("601398"), "1.601398")

    def test_yahoo_symbol(self):
        self.assertEqual(cn_kline.yahoo_symbol_of("510300"), "510300.SS")
        self.assertEqual(cn_kline.yahoo_symbol_of("600519"), "600519.SS")
        self.assertEqual(cn_kline.yahoo_symbol_of("159915"), "159915.SZ")
        self.assertEqual(cn_kline.yahoo_symbol_of("300750"), "300750.SZ")


class TestStatusVocab(unittest.TestCase):
    def test_short_mid_action(self):
        self.assertEqual(bmd.short_status(0.015, 0.025), "转强")
        self.assertEqual(bmd.short_status(0.005, 0.001), "轮入")
        self.assertEqual(bmd.short_status(-0.001, 0.025), "钝化")
        self.assertEqual(bmd.short_status(-0.005, -0.025), "转弱")
        self.assertEqual(bmd.short_status(0.0, 0.0), "整理")
        self.assertEqual(bmd.mid_status(0.06), "强势")
        self.assertEqual(bmd.mid_status(-0.06), "弱势")
        self.assertEqual(bmd.action_status("转强", "强势"), "可留意")
        self.assertEqual(bmd.action_status("转弱", "弱势"), "暂回避")
        # render_brief 的合法词库要同 build_market_data 一致
        self.assertTrue(bmd.SHORT_ALLOWED <= rb.SHORT_ALLOWED)
        self.assertTrue(bmd.MID_ALLOWED <= rb.MID_ALLOWED if hasattr(bmd, "MID_ALLOWED") else True)


class TestNorthbound(unittest.TestCase):
    def test_summarize(self):
        rows = [{"日期": f"2026-12-{d:02d}", "成交额": 1000.0 + i * 10} for i, d in enumerate(range(1, 26))]
        out = bmd.summarize_northbound(rows)
        self.assertEqual(out["report_date"], "2026-12-25")
        labels = [r["区间"] for r in out["rows"]]
        self.assertEqual(labels, ["当日成交额", "5日成交额", "20日成交额"])
        for r in out["rows"]:
            self.assertTrue(r["金额"].endswith("亿"))
            self.assertIn(r["方向"], {"较前期放量", "较前期缩量", "持平", "数据不足"})

    def test_summarize_empty(self):
        out = bmd.summarize_northbound([])
        self.assertEqual(out["rows"][0]["方向"], "获取失败")

    def test_sanity_note(self):
        self.assertEqual(bmd.northbound_sanity_note([]), "")
        self.assertIn("少于 5 笔", bmd.northbound_sanity_note([{"成交额": 100.0}] * 3))
        self.assertIn("偏离常态", bmd.northbound_sanity_note([{"成交额": 9000.0}] * 20))
        self.assertEqual(bmd.northbound_sanity_note([{"成交额": 800.0}] * 20), "")

    def test_ratio_and_amt(self):
        self.assertEqual(bmd._fmt_amt_yi(2.5e9), "+25.0亿")
        self.assertEqual(bmd._ratio_text(110.0, 10.0), "+10.00%")
        self.assertEqual(bmd._ratio_text(50.0, 60.0), "-")


class TestNationalTeam(unittest.TestCase):
    def test_change_num(self):
        self.assertEqual(bmd._change_num("不变"), 0.0)
        self.assertEqual(bmd._change_num(None), 0.0)
        self.assertEqual(bmd._change_num("--"), 0.0)
        self.assertEqual(bmd._change_num("123456"), 123456.0)
        self.assertEqual(bmd._change_num("-5000"), -5000.0)

    def test_quarter_candidates(self):
        # 2026-12-09：最新可用报告期应该系 2026-09-30（Q3，10/31 已披露）
        cands = bmd._quarter_candidates(dt.date(2026, 12, 9))
        self.assertEqual(cands[0], "2026-09-30")
        self.assertEqual(cands[1], "2026-06-30")
        # 全部在截止日之后
        for c in cands:
            self.assertLessEqual(dt.date.fromisoformat(c), dt.date(2026, 12, 9))
        # 年初（未过披露期）：2026-02-15 最新可用应该系 2025-12-31（年报 4/30 已过）
        cands2 = bmd._quarter_candidates(dt.date(2026, 2, 15))
        self.assertEqual(cands2[0], "2025-09-30")


class TestRanking(unittest.TestCase):
    def test_percentile_ranks(self):
        vals = {"a": 1.0, "b": 2.0, "c": 3.0, "d": 4.0}
        ranks = ms.percentile_ranks(vals)
        self.assertEqual(ranks["a"], 0.0)
        self.assertEqual(ranks["d"], 100.0)
        self.assertTrue(all(0 <= v <= 100 for v in ranks.values()))
        tied = ms.percentile_ranks({"x": 1.0, "y": 1.0, "z": 2.0})
        self.assertEqual(tied["x"], tied["y"])

    def test_sma_series(self):
        closes = list(range(1, 261))
        sma = ms.sma_series(closes, window=250)
        self.assertIsNone(sma[248])
        self.assertIsNotNone(sma[249])
        self.assertAlmostEqual(sma[249], sum(closes[:250]) / 250, places=6)

    def test_empty_result_schema(self):
        er = ms.empty_result("2026-12-08", 147, "510300", 3)
        for key in ("scan_date", "benchmark", "universe_total", "valid_count",
                    "missing_count", "rank_formula", "cat_strong",
                    "cat_near_sma", "top_full", "stock_candles"):
            self.assertIn(key, er)
        self.assertEqual(er["valid_count"], 0)
        self.assertEqual(er["missing_count"], 3)


class TestBuildReport(unittest.TestCase):
    def test_fmt_and_parse_pct(self):
        self.assertEqual(br.fmt_pct(0.0123), "+1.2%")
        self.assertEqual(br.fmt_pct(-0.001), "-0.1%")
        self.assertEqual(br.fmt_pct(None), "—")
        self.assertAlmostEqual(br.parse_pct_str("+1.5%"), 0.015)
        self.assertIsNone(br.parse_pct_str("—"))

    def test_regime(self):
        up_rows = [{"day_rel": 0.01} for _ in range(8)]
        rg = br.regime_from_breadth(up_rows, [])
        self.assertIn("扩散", rg["label"])
        down_rows = [{"day_rel": -0.01} for _ in range(7)]
        rg2 = br.regime_from_breadth(
            down_rows, [{"区间": "当日成交额", "方向": "较前期缩量", "金额": "1,500亿"}])
        self.assertIn("收敛", rg2["label"])
        self.assertEqual(rg2["attitude"], "防守")
        rg3 = br.regime_from_breadth(up_rows, [{"区间": "当日成交额", "方向": "较前期放量", "金额": "2,000亿"}])
        self.assertEqual(rg3["attitude"], "进攻")

    def test_weekly_block(self):
        codes = ["512800", "512880", "510300"]
        hist = synthetic_history(codes)
        rows = br.weekly_block(hist, br.CORE_SECTORS[:2])
        self.assertEqual(len(rows), 2)
        for r in rows:
            self.assertIn("ret5_rel", r)
            self.assertIn("rank_delta", r)
        names = {r["name"] for r in rows}
        self.assertEqual(names, {"银行", "券商"})

    def test_etf_lines(self):
        codes = ["512800", "510300"]
        hist = synthetic_history(codes)
        bench = [{"date": r["date"], "close": r["close"]} for r in hist["510300"]]
        defs = [{"name": "银行", "etf": "512800", "symbols": ["512800"], "etf_name": "银行ETF"}]
        candles = br.build_etf_lines(defs, hist, bench)
        self.assertIn("银行", candles)
        cd = candles["银行"]
        self.assertEqual(len(cd["dates"]), len(cd["basket"]))
        self.assertEqual(len(cd["basket"]), len(cd["bench"]))

    def test_sector_rows_recompute(self):
        # live_input 没 _day_rel 时，用地图歷史重算
        codes = ["512800", "510300"]
        hist = synthetic_history(codes)
        defs = br._normalize_defs([{"name": "银行", "etf": "512800"}])
        rows = br.build_sector_rows([], defs, "板块", hist, 0.001, 0.002, 0.003)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertIsNotNone(r["day_rel"])
        self.assertEqual(r["etf_code"], "512800")

    def test_normalize_defs(self):
        defs = br._normalize_defs([{"name": "银行", "etf": "512800"},
                                   {"name": "坏定义", "symbols": []},
                                   {"name": "旧格式", "symbols": ["159995"]}])
        self.assertEqual(len(defs), 2)
        self.assertEqual(defs[1]["symbols"], ["159995"])


class TestRenderBrief(unittest.TestCase):
    def test_render_minimal(self):
        data = {
            "report_date": "2026-12-08",
            "data_source": "测试",
            "benchmark_name": "沪深300ETF",
            "headline": "测试标题",
            "interpretation": "测试解读",
            "northbound_flow": [{"区间": "当日成交额", "金额": "+1,800亿", "方向": "较前期放量"}],
            "northbound_note": "成交额口径",
            "north_stock_leaders": {"latest_date": "2026-12-08", "day_top5": [], "five_day_top5": []},
            "national_team": {"as_of": "2026-09-30", "stocks": [
                {"code": "601398", "name": "工商银行", "hold_yi": 1240.0,
                 "ratio_pct": 34.79, "change_text": "不变", "change_shares": 0}]},
            "core_sectors": [{"板块": "银行", "代码": "512800", "当日": "+0.5%",
                              "短期": "整理", "中期": "中性", "动作": "观察"}],
            "theme_sectors": [{"主题板块": "人工智能", "代码": "515070", "当日": "-0.3%",
                               "短期": "整理", "中期": "偏弱", "动作": "远观"}],
            "streaks": [{"板块": "银行", "连续上涨天数": 3}],
        }
        text = rb.render(data)
        self.assertIn("A股板块轮动简报", text)
        self.assertIn("北向资金", text)
        self.assertIn("国家队持仓", text)
        self.assertIn("工商银行", text)
        self.assertIn("核心板块", text)

    def test_validate_rejects_bad_status(self):
        with self.assertRaises(ValueError):
            rb.validate_rows([{"板块": "X", "短期": "非法状态", "中期": "中性", "动作": "观察"}], "板块")


class TestEtfUniverse(unittest.TestCase):
    # fundf10 jjcc 模板：第2个 cell＝代码、第3个＝名称、第7个＝占净值比例
    RAW = """
    var apidata={ content:"<div class='box'><div class='boxitem w790'>
    <h4>截止至：<font class='px12'>2026-09-30</font></h4>
    <table class='w782'><tr><th>股票代码</th></tr>
    <tr><td>1</td><td>600519</td><td><a>贵州茅台</a></td><td>股吧</td><td>5.20%</td><td>1,234</td><td>56,789</td></tr>
    <tr><td>2</td><td>300750</td><td><a>宁德时代</a></td><td>股吧</td><td>4.10%</td><td>2,345</td><td>67,890</td></tr>
    <tr><td>3</td><td>601398</td><td><a>工商银行</a></td><td>股吧</td><td>3.00%</td><td>3,456</td><td>78,901</td></tr>
    <tr><td>4</td><td>600519</td><td><a>贵州茅台重复</a></td><td>股吧</td><td>5.20%</td><td>1</td><td>2</td></tr>
    <tr><td>5</td><td>512800</td><td><a>基金代码不收</a></td><td>股吧</td><td>1.00%</td><td>1</td><td>2</td></tr>
    </table></div></div>"};
    """

    def test_normalize_symbol(self):
        self.assertEqual(beu.normalize_symbol("600519"), "600519")
        self.assertEqual(beu.normalize_symbol("sz300750"), "300750")
        with self.assertRaises(ValueError):
            beu.normalize_symbol("159915")   # ETF 基金代码不收
        with self.assertRaises(ValueError):
            beu.normalize_symbol("700")      # 非 6 位不收

    def test_parse_holdings(self):
        out, as_of = beu.parse_fundf10_holdings(self.RAW, 10)
        self.assertEqual(as_of, "2026-09-30")
        syms = [s for s, _, _ in out]
        # 重复代码去重；基金代码（5开头）剔除
        self.assertEqual(syms, ["600519", "300750", "601398"])
        weights = {s: w for s, _, w in out}
        self.assertAlmostEqual(weights["600519"], 5.20)

    def test_parse_top_limit(self):
        out, _ = beu.parse_fundf10_holdings(self.RAW, 2)
        self.assertEqual(len(out), 2)

    def test_parse_empty_raises(self):
        with self.assertRaises(RuntimeError):
            beu.parse_fundf10_holdings("no boxitem here", 10)

    def test_map_age_days_missing(self):
        from pathlib import Path as _P
        self.assertIsNone(beu.map_age_days(_P("nonexistent_file.json")))


class TestBroadEtf(unittest.TestCase):
    """宽基ETF护盘雷达：净申购计算＋信号检测（合成数据，不打网络）。"""

    def setUp(self):
        import build_broad_etf as be  # noqa: E402
        self.be = be

    def test_compute_flows_basic(self):
        be = self.be
        shares = {
            "2026-12-01": {"510300": 1000.0},
            "2026-12-02": {"510300": 1000.0},
            "2026-12-03": {"510300": 1200.0},
        }
        klines = {"510300": [
            {"date": "2026-12-01", "close": 3.0},
            {"date": "2026-12-02", "close": 3.0},
            {"date": "2026-12-03", "close": 3.1},
        ]}
        flows, per = be.compute_flows(shares, klines, ["510300"])
        d3 = [f for f in flows if f["date"] == "2026-12-03"][0]
        # Δ200万份 × 1e4 × 3.1元 / 1e8 = 0.062亿 → round(…, 2) = 0.06
        self.assertAlmostEqual(d3["per_code"]["510300"], 0.06, places=2)

    def test_compute_flows_share_split_masked(self):
        be = self.be
        shares = {
            "2026-12-01": {"510300": 1000.0},
            "2026-12-02": {"510300": 500.0},   # 份额折算（ratio 0.5 < 0.72）→ 置空
            "2026-12-03": {"510300": 500.0},
        }
        klines = {"510300": [{"date": d, "close": 3.0}
                             for d in ("2026-12-01", "2026-12-02", "2026-12-03")]}
        flows, per = be.compute_flows(shares, klines, ["510300"])
        # 折算日（12-02）流量被清洗 → 该日不入序列；12-03 差额为 0 仍入序列
        self.assertEqual([f["date"] for f in flows], ["2026-12-03"])

    def test_detect_signals_support_and_redeem(self):
        be = self.be
        flows = [
            {"date": "2026-12-01", "total": 20.0, "per_code": {}},
            {"date": "2026-12-02", "total": 250.0, "per_code": {}},   # 大跌＋大额申购 → 护盘
            {"date": "2026-12-03", "total": 250.0, "per_code": {}},   # 上涨日大额申购 → 无信号
            {"date": "2026-12-04", "total": -150.0, "per_code": {}},  # 大额赎回 → 警示
        ]
        index_rows = [
            {"date": "2026-12-01", "close": 4000.0},
            {"date": "2026-12-02", "close": 3950.0},   # -1.25% → 触发
            {"date": "2026-12-03", "close": 3970.0},   # +0.5% → 不触发
            {"date": "2026-12-04", "close": 3960.0},
        ]
        cfg = {"sub_amt": 100, "drop_pct": -1.0, "redeem_amt": -100}
        sigs = be.detect_signals(flows, index_rows, cfg)
        types = [(s["date"], s["type"]) for s in sigs]
        self.assertIn(("2026-12-02", "support"), types)
        self.assertIn(("2026-12-04", "redeem"), types)
        self.assertNotIn(("2026-12-03", "support"), types)

    def test_detect_signals_missing_index_no_support(self):
        be = self.be
        flows = [{"date": "2026-12-02", "total": 250.0, "per_code": {}}]
        sigs = be.detect_signals(flows, [], {"sub_amt": 100, "drop_pct": -1.0,
                                             "redeem_amt": -100})
        self.assertEqual(sigs, [])   # 无指数数据时护盘信号不触发（赎回侧仍会触发）
        flows2 = [{"date": "2026-12-02", "total": -150.0, "per_code": {}}]
        sigs2 = be.detect_signals(flows2, [], {})
        self.assertEqual([s["type"] for s in sigs2], ["redeem"])

    def test_fetch_share_window_cache_merge(self):
        # 快取合併：歷史日期用快取、只新抓缺失日期、非交易日跳過
        be = self.be
        import tempfile
        from datetime import date as _date
        from pathlib import Path as _P
        orig_cache = be.CACHE_DIR
        orig_sse = be.sse_etf_shares
        orig_sleep = be.time.sleep
        be.time.sleep = lambda s: None
        try:
            with tempfile.TemporaryDirectory() as td:
                be.CACHE_DIR = _P(td)
                # 窗口內嘅工作日（函數自己跳週末）
                days = []
                d0 = _date(2026, 12, 1)
                for i in range(10):
                    d = d0 + dt.timedelta(days=i)
                    if d.weekday() < 5:
                        days.append(d)
                wd0, wd1, wd2, wd3 = days[:4]
                cache = {"fetched_at": "2026-12-09T00:00:00+00:00",
                         "shares_by_date": {wd0.isoformat(): {"510300": 100.0},
                                              wd1.isoformat(): {"510300": 101.0}},
                         "names": {"510300": "沪深300ETF"},
                         "empty_dates": [wd3.isoformat()]}
                (_P(td) / "broad_shares.json").write_text(
                    __import__("json").dumps(cache), encoding="utf-8")
                calls = []
                def fake_sse(day):
                    calls.append(day)
                    if day == wd2:
                        return {"510300": {"vol": 200.0, "name": "沪深300ETF"}}
                    raise RuntimeError("boom")
                be.sse_etf_shares = fake_sse
                shares, names = be.fetch_share_window(["510300"], d0, d0 + dt.timedelta(days=9), 1.0)
                # 快取両日＋在線新抓 wd2；wd3 在 empty_dates 跳過；其餘工作日失敗不炸
                self.assertEqual(sorted(shares.keys()),
                                 sorted([wd0.isoformat(), wd1.isoformat(), wd2.isoformat()]))
                self.assertEqual(shares[wd2.isoformat()]["510300"], 200.0)
                self.assertNotIn(wd3, calls)
                self.assertIn(wd2, calls)
                # 快取回寫合併結果
                saved = __import__("json").loads((_P(td) / "broad_shares.json").read_text(encoding="utf-8"))
                self.assertIn(wd2.isoformat(), saved["shares_by_date"])
                self.assertIn(wd3.isoformat(), saved["empty_dates"])
        finally:
            be.CACHE_DIR = orig_cache
            be.sse_etf_shares = orig_sse
            be.time.sleep = orig_sleep

    def test_tencent_prefix_rules(self):
        be = self.be
        # 股票/ETF 规则
        self.assertEqual(be._tencent_prefix("510300"), "sh")
        self.assertEqual(be._tencent_prefix("159995"), "sz")
        self.assertEqual(be._tencent_prefix("600519"), "sh")
        # 指数规则：000300 等沪市指数＝sh（唔可以套股票规则译做 sz000300）
        self.assertEqual(be._tencent_prefix("000300", is_index=True), "sh")
        self.assertEqual(be._tencent_prefix("399006", is_index=True), "sz")
        self.assertEqual(be._tencent_prefix("000300"), "sz")  # 股票规则下 0 开头＝sz

    def test_tencent_rows_parsing(self):
        be = self.be
        payload = {"data": {"sh510300": {"day": [
            ["2026-12-01", "3.00", "3.10", "3.12", "2.99", "1000000.00"],
            ["2026-12-02", "3.10", "3.05", "3.11", "3.04", "900000"],
            ["bad-row"],
        ]}}}
        rows = be._tencent_rows_from_payload(payload, "sh510300")
        self.assertEqual(len(rows), 2)          # 坏行剔除
        self.assertEqual(rows[0]["close"], 3.10)
        self.assertEqual(rows[1]["volume"], 900000)
        # qfqday 键都识（fallback）
        payload2 = {"data": {"sh510300": {"qfqday": [["2026-12-01", "1", "2", "3", "0.5", "10"]]}}}
        self.assertEqual(len(be._tencent_rows_from_payload(payload2, "sh510300")), 1)
        # 空回包不炸
        self.assertEqual(be._tencent_rows_from_payload({}, "sh510300"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)