# -*- coding: utf-8 -*-
"""rotation-html 離線單元測試（task 9）：regime 邏輯／風險分／速度／timeline／watchlist／
load_momentum＋sector map／template 守門。全部離線、唔打網絡。"""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
BR_PATH = ROOT / "rotation-html" / "build_report.py"
TPL_PATH = ROOT / "rotation-html" / "template.html"
SCAN_PATH = ROOT / "scripts" / "momentum_rank_scanner.py"


def _load_mod(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture(scope="module")
def br():
    return _load_mod("br_under_test", BR_PATH)


@pytest.fixture(scope="module")
def scan():
    return _load_mod("scan_under_test", SCAN_PATH)


# ── 基礎狀態函數 ──────────────────────────────────────────────
def test_status_thresholds(br):
    # mid_status/short_status 食小數（0.01 = 1%）；row 欄位先係百分比
    assert br.mid_status(0.06) == "強勢"
    assert br.mid_status(0.02) == "改善"
    assert br.mid_status(0.0) == "中性"
    assert br.mid_status(-0.02) == "偏弱"
    assert br.mid_status(-0.06) == "弱勢"
    assert br.short_status(0.015, 0.03) == "轉強"
    assert br.short_status(-0.005, -0.03) == "轉弱"


def test_breadth_stats(br):
    rows = [{"raw_day": 1.0, "day_rel": 0.5}] * 8 + [{"raw_day": -1.0, "day_rel": -0.5}] * 3
    b = br.breadth_stats(rows)
    assert b["total"] == 11 and b["ups"] == 8 and b["downs"] == 3 and b["beat_spy"] == 8
    assert b["key"] == "expansion"


# ── 資金態度分支 ──────────────────────────────────────────────
def _macro(hy20, tlt20, iwm20, hy_day=0.0, tlt_day=0.0, iwm_day=0.0):
    def mk(raw, rel20):
        return {"raw_day": raw, "day_rel": raw, "rel5": 0.0, "rel20": rel20,
                "short": "整理", "mid": "中性"}
    return {"高收益債": mk(hy_day, hy20), "長債": mk(tlt_day, tlt20),
            "小盤": mk(iwm_day, iwm20), "大型科技": mk(0.0, 0.0)}


def test_money_flow_exit(br):
    mf = br.detect_money_flow(_macro(hy20=-3.0, tlt20=2.0, iwm20=0.0), [], [])
    assert mf["type"] == "exit"


def test_money_flow_rotation(br):
    core = [{"板塊": "科技", "raw_day": 0.5, "day_rel": 0.5, "rel5": 0.0, "rel20": 2.0,
             "short": "整理", "mid": "中性"}]
    mf = br.detect_money_flow(_macro(hy20=0.0, tlt20=0.0, iwm20=3.0), core, [])
    assert mf["type"] == "rotation"


def test_money_flow_missing_assets(br):
    mf = br.detect_money_flow({"高收益債": {"raw_day": 0, "rel20": 0}}, [], [])
    assert mf["type"] == "unknown"


# ── 市場定性 ──────────────────────────────────────────────────
def test_regime_expansion(br):
    core = [{"板塊": n, "raw_day": 0.5, "day_rel": 0.5, "rel5": 0.0, "rel20": 1.0,
             "short": "整理", "mid": "改善"} for n in ("科技", "醫療", "金融")] * 3
    breadth = br.breadth_stats(core)
    mf = {"type": "neutral", "status": "資金態度中性", "desc": "", "advice": ""}
    rg = br.detect_market_regime(core, [], _macro(0, 0, 0), mf, breadth)
    assert "普漲" in rg["label"]


def test_regime_contraction(br):
    core = [{"板塊": n, "raw_day": -1.0, "day_rel": -1.0, "rel5": 0.0, "rel20": -1.0,
             "short": "轉弱", "mid": "弱勢"} for n in ("科技", "醫療", "金融")] * 3
    breadth = br.breadth_stats(core)
    mf = {"type": "neutral", "status": "", "desc": "", "advice": ""}
    rg = br.detect_market_regime(core, [], _macro(0, 0, 0), mf, breadth)
    assert "普跌" in rg["label"]


# ── 風險偏好分 ────────────────────────────────────────────────
def test_risk_score_bounds_and_components(br):
    macro = _macro(hy20=-4.0, tlt20=3.0, iwm20=-3.0)
    macro["波動率"] = {"raw_day": 0, "day_rel": 0, "rel5": 0, "rel20": 5.0, "short": "", "mid": ""}
    macro["黃金"] = {"raw_day": 0, "day_rel": 0, "rel5": 0, "rel20": 4.0, "short": "", "mid": ""}
    breadth = {"total": 10, "beat_spy": 2, "ups": 2, "downs": 8}
    r = br.risk_score(macro, breadth)
    assert 0 <= r["score"] <= 100
    assert r["band"] in ("強力進攻", "進攻偏好", "中性", "防守偏好", "強力防守")
    names = {c["name"] for c in r["components"]}
    assert {"信用HYG", "小盤IWM", "長債TLT(反)", "波動VIXY(反)", "黃金GLD(反)", "廣度"} <= names
    assert r["score"] < 40  # 全防御信号 → 低分


# ── 輪動速度 ──────────────────────────────────────────────────
def test_rotation_velocity(br):
    rows = [{"rank_now": i, "rank_then": i + 10, "rank_delta": -10} for i in range(1, 11)]
    v = br.rotation_velocity(rows)
    assert v["mean_delta"] == 10.0 and v["band"] == "快輪動"
    assert v["top10_entrants"] >= 1
    assert br.rotation_velocity([]) is None


# ── timeline ──────────────────────────────────────────────────
def test_regime_timeline(br):
    # 合成 40 個交易日、4 個標的嘅歷史
    import datetime as dt
    dates = [(dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(40)]
    def hist(base):
        return [(d, base * (1 + 0.001 * i)) for i, d in enumerate(dates)]
    history_map = {"SPY": hist(100.0), "XLK": hist(100.0), "XLU": hist(50.0),
                   "XLF": hist(40.0), "QQQ": hist(100.0), "IWM": hist(90.0),
                   "TLT": hist(90.0), "HYG": hist(75.0), "VIXY": hist(20.0), "GLD": hist(80.0)}
    tl = br.regime_timeline(history_map, history_map["SPY"], lookback=10)
    assert len(tl) == 10
    assert all("label" in t and "mf_type" in t and "date" in t for t in tl)


def test_regime_timeline_alignment_regression(br):
    """regression：全線下跌嘅合成歷史 → 最新一日應判普跌/廣度收斂。
    舊 bug：closes_at 忽略 back 參數 → raw_day 全 0 → 判錯 regime。"""
    import datetime as dt
    dates = [(dt.date(2026, 10, 1) + dt.timedelta(days=i)).isoformat() for i in range(40)]

    def hist(base):
        return [(d, base * (0.995 ** i)) for i, d in enumerate(dates)]

    history_map = {s: hist(100.0) for s in
                   ("SPY", "XLK", "XLU", "XLP", "XLB", "XLF", "XLRE", "XLE", "XLI",
                    "XLC", "XLY", "QQQ", "IWM", "TLT", "HYG", "VIXY", "GLD")}
    tl = br.regime_timeline(history_map, history_map["SPY"], lookback=5)
    assert len(tl) == 5
    assert "普跌" in tl[-1]["label"], tl[-1]


# ── sma_series ────────────────────────────────────────────────
def test_sma_series(br):
    closes = list(range(1, 205))  # 204 個值
    sma = br.sma_series(closes)
    assert sma[0] is None and sma[198] is None
    assert abs(sma[199] - sum(range(1, 201)) / 200) < 1e-6
    assert sma[-1] is not None


# ── load_momentum / sector map ────────────────────────────────
def test_load_momentum_categories_and_watchlist(br, tmp_path):
    blob = {
        "scan_info": {"scan_date": "2026-12-07", "universe_total": 168, "valid_count": 156},
        "full_rankings": [{"Symbol": "AAA", "Price": 10, "1D%": 0, "20R": 80, "60R": 80,
                           "120R": 70, "Rank": 80.0, "REL20": 1, "REL60": 1, "REL120": 1,
                           "DistToSMA200": 5.0}],
        "categories": {
            "category1_20R60R_75_89_120R_lt80": [{"Symbol": "AAA", "Rank": 80.0}],
            "category2_20R60R_ge90_120R_lt80": [],
            "category3_rank_ge90": [],
            "category4_near_sma200": [{"Symbol": "BBB", "Rank": 50.0, "DistToSMA200": 3.0,
                                       "VWAPDev": 1.0}],
        },
        "watchlist": [{"Symbol": "CCC", "score": 4, "DistToSMA200": 2.0,
                       "SMA200Slope": 0.1, "vol_contract_ratio": 0.7, "rs_delta": 1.0,
                       "Rank": 60.0, "flags": {}}],
    }
    p = tmp_path / "mom.json"
    p.write_text(json.dumps(blob), encoding="utf-8")
    smap = {"CCC": {"sector": "半導體", "etf": "SOXX", "name": "x", "weight": 5.5}}
    mom = br.load_momentum(str(p), smap)
    assert mom["cat1"][0]["Symbol"] == "AAA"
    assert mom["cat4"][0]["Symbol"] == "BBB"
    assert mom["watchlist"][0]["sector"] == "半導體"  # sector map 補標籤
    sm = br.load_sector_map(str(tmp_path / "none.json"))
    assert sm == {}


# ── 掃描器 watchlist 邏輯 ─────────────────────────────────────
def test_scanner_watchlist(scan):
    import pandas as pd
    import numpy as np
    n = 300
    dates = pd.date_range("2025-10-01", periods=n, freq="D")
    # 合成：加速趨勢（RS 拐點>0）＋尾段波動收縮（C3）；貼近 SMA200、斜率正由 momentum_df 給
    i = np.arange(n, dtype=float)
    trend = 100 + 0.05 * i + 0.0003 * i * i
    amp = np.where(i < n - 30, 0.5, 0.05)          # 尾段波動收縮
    close = trend + np.sin(i / 3.0) * amp
    df = pd.DataFrame({"Date": dates, "Open": close, "High": close, "Low": close,
                       "Close": close, "Volume": [1e6] * n})
    spy = pd.DataFrame({"Date": dates, "Open": [100.0] * n, "High": [100.0] * n,
                        "Low": [100.0] * n, "Close": [100.0] * n, "Volume": [1e6] * n})
    mdf = pd.DataFrame([{"Symbol": "AAA", "Rank": 70.0, "DistToSMA200": 3.0,
                         "SMA200Slope": 0.05}])
    wl = scan.compute_watchlist(mdf, {"AAA": df}, spy, {"AAA": "半導體"})
    assert len(wl) >= 1
    row = wl[0]
    assert row["Symbol"] == "AAA" and row["sector"] == "半導體"
    assert row["flags"]["near_sma200"] and row["flags"]["slope_up"]
    assert row["flags"]["vol_contract"] and row["flags"]["rs_inflect"]
    assert row["score"] == 4


def test_scanner_watchlist_empty(scan):
    wl = scan.compute_watchlist(None, {}, None, {})
    assert wl == []


# ── 掃描器復權口徑 ────────────────────────────────────────────
def test_scanner_forward_adjusted(scan):
    src = SCAN_PATH.read_text(encoding="utf-8")
    assert "auto_adjust=True" in src
    assert "auto_adjust=False" not in src
    assert scan.CACHE_BASIS == "fwd1"


def test_scanner_universe_file_sector(scan, tmp_path):
    csv = tmp_path / "u.csv"
    csv.write_text("Symbol,name,sector\nAAA,Alpha,半導體\nBBB,Beta,水資源\n", encoding="utf-8")
    uni = scan.load_universe_file(str(csv))
    assert uni is not None and "sector" in uni.columns
    assert uni.loc[uni["Symbol"] == "AAA", "sector"].iloc[0] == "半導體"


# ── template 守門（防 regression） ────────────────────────────
def test_template_guards():
    tpl = TPL_PATH.read_text(encoding="utf-8")
    assert "interval:0,fontSize:11" in tpl          # 條形圖标签全显
    assert tpl.count("tbl-scroll rank-scroll") >= 4  # 滾動容器
    assert "function attitudeOf" in tpl              # 共用映射
    assert 'id="sum-risk"' in tpl and 'id="sum-timeline"' in tpl
    assert 'id="tbl-watch"' in tpl and 'id="sec-watchlist"' in tpl
    assert 'id="theme-drill"' in tpl and 'id="tbl-drill"' in tpl
    assert 'id="foot-basis"' in tpl
    assert "details class=" not in tpl               # 折疊下拉已移除


def test_build_report_basis_tags():
    src = BR_PATH.read_text(encoding="utf-8")
    assert 'CACHE_BASIS_TAG = "fwd1"' in src
    assert '"yfinance"' in src and "auto_adjust=True" in src
    assert "def regime_timeline" in src and "def risk_score" in src
    assert "def rotation_velocity" in src


def test_expected_last_completed_session(br):
    """基準日延遲警示嘅预期 session 計算（美東=UTC-5、17:00 收市、週末退週五）。"""
    import datetime as dt
    utc = dt.timezone.utc
    # 週二 20:11 ET（=週三 01:11 UTC）：週二 session 已收市 → 预期週二
    assert br.expected_last_completed_session(
        dt.datetime(2026, 12, 9, 1, 11, tzinfo=utc)) == dt.date(2026, 12, 8)
    # 週三 01:36 ET（=週三 06:36 UTC）：週二已收市 → 预期週二
    assert br.expected_last_completed_session(
        dt.datetime(2026, 12, 9, 6, 36, tzinfo=utc)) == dt.date(2026, 12, 8)
    # 週一 17:00 ET（=週一 22:00 UTC）：週一剛收市 → 预期週一
    assert br.expected_last_completed_session(
        dt.datetime(2026, 12, 7, 22, 0, tzinfo=utc)) == dt.date(2026, 12, 7)
    # 週日 07:00 ET（=週日 12:00 UTC）：週末 → 退回週五
    assert br.expected_last_completed_session(
        dt.datetime(2026, 12, 6, 12, 0, tzinfo=utc)) == dt.date(2026, 12, 4)


def test_weekly_summary(br):
    """週報總結：週窗口廣度／強弱兩端／輪動訊號／evo。"""
    core = [{"symbol": "XLK", "板塊": "科技", "raw_day": 0.5, "day_rel": 0.2,
             "rel5": -1.0, "rel20": 3.0, "short": "整理", "mid": "強勢"},
            {"symbol": "XLE", "板塊": "能源", "raw_day": 1.0, "day_rel": 0.8,
             "rel5": 2.0, "rel20": -1.0, "short": "轉強", "mid": "弱勢"}]
    theme = [{"symbol": "CIBR", "主題": "網絡安全", "raw_day": 0.5, "day_rel": 0.3,
              "rel5": 4.0, "rel20": 5.0, "short": "轉強", "mid": "強勢"}]
    weekly = [{"symbol": "XLK", "ret5_rel": 1.0, "ret5_abs": 0.8,
               "rank_now": 5, "rank_then": 8, "rank_delta": 3},
              {"symbol": "XLE", "ret5_rel": 3.0, "ret5_abs": 2.5,
               "rank_now": 2, "rank_then": 6, "rank_delta": 4},
              {"symbol": "CIBR", "ret5_rel": 5.0, "ret5_abs": 4.5,
               "rank_now": 1, "rank_then": 1, "rank_delta": 0}]
    timeline = [{"date": "2026-12-04", "label": "謹慎防禦", "mf_type": "cautious_defensive"},
                {"date": "2026-12-08", "label": "普跌 / 廣度收斂", "mf_type": "cautious_defensive"}]
    velocity = {"mean_delta": 2.3, "top10_entrants": 2, "band": "中速輪動"}
    ws = br.weekly_summary(core, theme, weekly, timeline, velocity)
    assert ws["ups"] == 2 and ws["downs"] == 0 and ws["beat"] == 2  # beat 係 core-only（同 breadth_stats 口徑）
    assert "本週最強" in ws["headline"] and "網絡安全" in ws["headline"]
    assert ws["ends"]["top"][0]["name"] == "網絡安全"
    assert ws["ends"]["bottom"][0]["name"] == "科技"
    # 滯漲/回調＝mid 強＋rel5<0 → 科技；反轉候選＝short 轉強＋mid 弱 → 能源
    assert any(x["name"] == "科技" for x in ws["lagging"])
    assert any(x["name"] == "能源" for x in ws["reversal"])
    assert len(ws["evo"]) == 2
    assert "翻轉" in ws["highlights"]
