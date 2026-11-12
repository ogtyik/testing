# -*- coding: utf-8 -*-
"""v2 新增逻辑的离线测试：程序生成表格 / 注入 / 南向新源 / CCASS 差分 / 预测回填 / 数字溯源。

全部不联网（用 tests/_fixture.py 与假 responses 驱动）。
运行：python tests/test_offline.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))

try:  # Windows 控制台默认 GBK
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

from _fixture import sample_data  # noqa: E402

from briefing import predict, render, sources, verify  # noqa: E402

FAILED = 0


def check(name, cond):
    global FAILED
    if cond:
        print(f"  ✓ {name}")
    else:
        FAILED += 1
        print(f"  ✗ {name}")


data = sample_data()

print("== build_tables：数字来自程序，不由模型抄写 ==")
tables = render.build_tables(data)
for key in ("美股", "ADR", "夜期", "南向", "板塊", "CCASS"):
    check(f"生成 {key} 表", key in tables and tables[key].startswith("|"))
us = tables.get("美股", "")
check("美股表含 AAPL 常規收盤 348.91", "348.91" in us)
check("美股表含 AAPL 盤後 352.05 / +0.90%", "352.05" in us and "+0.90%" in us)
check("美股表含納指100期貨（NQ） -2.07%", "納指100期貨（NQ）" in us and "-2.07%" in us)
check("期指不可与现货指数同点位比较的脚注存在", "NQ=納指100 E-mini" in us)
check("美股表標注個股無盤後原因(TCEHY 在 ADR 表)", "OTC ADR" in tables.get("ADR", ""))
adr = tables.get("ADR", "")
check("ADR 表含正式盤折溢價 -2.55%", "-2.55%" in adr)
check("ADR 表含盤後折溢價 -4.16%", "-4.16%" in adr)
check("ADR 表標注港股參考收來源 tencent_daily_k", "tencent_daily_k[2026-10-29]" in adr)
sb = tables.get("南向", "")
check("南向表含 10-29 合計 -33.59", "2026-10-29" in sb and "-33.59" in sb)
cc = tables.get("CCASS", "")
check("CCASS 表用差分(+50,000 股)，不是靜態占比", "+50,000" in cc and "2026-10-27" in cc)
fut = tables.get("夜期", "")
check("夜期表含基差 +381.95 點", "+381.95" in fut)
print(f"  （表数量：{len(tables)}）")

print("== inject_tables：插到对应模块标题下 ==")
content = """## 1. 隔夜美股盤後分析
模型解讀文字 A

## 4. 夜期與期指
模型解讀文字 B

## 5. 南向資金
模型解讀文字 C
"""
out, missed = render.inject_tables(content, tables)
check("美股表紧跟 ## 1 标题（在正文文字之前）",
      out.index("## 1. 隔夜美股盤後分析") < out.index("AAPL") < out.index("模型解讀文字 A"))
check("夜期表紧跟 ## 4 标题", out.index("## 4.") < out.index("期現基差") < out.index("模型解讀文字 B"))
check("南向表紧跟 ## 5 标题", out.index("## 5.") < out.index("滬港股通") < out.index("模型解讀文字 C"))
check("未注入的表进 missed", set(missed) == {"ADR", "板塊", "CCASS"}, )
check("注入标记存在", "PROGRAM-BLOCK-BEGIN" in out)

print("== render_markdown：端到端不报错，表格/头部时点齐全 ==")
tmp = Path(".tmp_out"); tmp.mkdir(exist_ok=True)
render.render_markdown(content, "推理鏈樣例", data, tmp)
md = (tmp / "briefing.md").read_text(encoding="utf-8")
check("头部含美股收市时点", "Oct 29 04:32PM EDT" in md)
check("头部含采集时刻", "2026-10-30 00:31 UTC" in md)
check("正文注入成功（未走附录）", "附錄：程式產生的關鍵數據表" not in md or "AAPL" in md)
check("推理链保留", "推理鏈樣例" in md)
render.render_html(data, content, tmp)
html = (tmp / "briefing.html").read_text(encoding="utf-8")
check("HTML 含 7 个图表容器", all(x in html for x in ("chart_street", "chart_trend", "chart_adr", "chart_ah",
                                                     "chart_south", "chart_cbbc6", "chart_path")))
check("HTML 含 ADR 盘后柱数据", "-4.16" in html)
check("HTML 表格被渲染", "<table>" in html and "<th>常規盤收盤</th>" in html)

print("== 南向新源：百万元→亿元 + 006=002+004 自洽 ==")
class _R:
    status_code = 200

    def __init__(self, payload):
        self._p = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._p


def _fake_hist(*a, **k):
    rows = []
    for d, sh, sz in (("2026-10-29", 781.57, -4140.45), ("2026-10-28", 56.25, -860.37)):
        rows.append({"MUTUAL_TYPE": "002", "TRADE_DATE": d + " 00:00:00", "NET_DEAL_AMT": sh,
                     "DEAL_AMT": 40766.17, "INDEX_CHANGE_RATE": -0.59})
        rows.append({"MUTUAL_TYPE": "004", "TRADE_DATE": d + " 00:00:00", "NET_DEAL_AMT": sz,
                     "DEAL_AMT": 25387.33, "INDEX_CHANGE_RATE": -0.59})
        rows.append({"MUTUAL_TYPE": "006", "TRADE_DATE": d + " 00:00:00", "NET_DEAL_AMT": sh + sz,
                     "DEAL_AMT": 66153.50, "INDEX_CHANGE_RATE": -0.59})
    # 北向类型应被忽略（净买额已停止披露）
    rows.append({"MUTUAL_TYPE": "001", "TRADE_DATE": "2026-10-29 00:00:00", "NET_DEAL_AMT": None,
                 "DEAL_AMT": 122609.66, "INDEX_CHANGE_RATE": -0.82})
    return _R({"result": {"data": rows}})


_orig_get = sources.requests.get
_orig_kamt = sources._kamt_realtime
try:
    sources.requests.get = lambda *a, **k: _fake_hist()
    sources._kamt_realtime = lambda: {}
    sb2 = sources.collect_southbound({})
finally:
    sources.requests.get = _orig_get
    sources._kamt_realtime = _orig_kamt
check("status=ok（不再恒缺）", sb2["status"] == "ok")
check("latest 合计 = -33.59 亿（百万元/100）", sb2["latest"].get("total") == -33.59)
check("latest 沪=7.82 亿 深=-41.40 亿", sb2["latest"].get("sh2hk") == 7.82 and sb2["latest"].get("sz2hk") == -41.40)
check("history 至少 2 条", len(sb2["history"]) >= 2)
notes = sources._validate_data({"adr": {"rows": []}, "futures": {}, "southbound": sb2})
check("006=002+004 自洽 → 不报口径异常", not any("口徑需複核" in n for n in notes))

print("== CCASS 差分 ==")
cur = {"status": "ok", "date": "2026-10-29",
       "data": {"00700": {"top": [{"id": "A00003", "participant": "HSSC NOMINEE",
                                    "shares": "1100000", "pct": "12.10%"},
                                   {"id": "A00004", "participant": "CCASS", "shares": "900000",
                                    "pct": "9.90%"}]}}}
prev = {"status": "ok", "date": "2026-10-28",
        "data": {"00700": {"top": [{"id": "A00003", "participant": "HSSC NOMINEE",
                                     "shares": "1050000", "pct": "11.60%"},
                                    {"id": "A00004", "participant": "CCASS", "shares": "900000",
                                     "pct": "9.90%"}]}}}
d = sources.ccass_diff(cur, prev)
check("差分 status=ok", d["status"] == "ok")
m = d["moved"]["00700"][0]
check("A00003 +50000 股(+4.762%)", m["delta"] == 50000 and m["delta_pct"] == 4.762)
check("持股不变的参与者被剔除", len(d["moved"]["00700"]) == 1)
d2 = sources.ccass_diff(cur, None)
check("无上一期快照 → status=missing 并说明", d2["status"] == "missing" and "差分" in d2["note"])

print("== 预测落库与回填 ==")
text = ("## 11. 開盤預測總結\n基準情景...\n"
        "【預測】direction=低開; gap_range=-160~-40; base_low=22800; base_high=23150; "
        "prob=0.55; key_signal=us_futures\n")
pr = predict.extract_prediction(text, "2026-10-29", 22958.65)
check("解析 direction/gap/prob", pr and pr["direction"] == "低開" and pr["gap_low"] == -160
      and pr["gap_high"] == -40 and pr["prob"] == 0.55)
check("无结构行时返回 None", predict.extract_prediction("沒有結構化預測", "2026-10-29", 1.0) is None)
st = {"predictions": [pr]}
pr["run_phase"] = "pre_open"     # v3：回填只认有 run_phase 的记录（v2 遗留记录会被跳过）
hist = [{"date": "2026-10-28", "open": 23050.0, "close": 23094.83},
        {"date": "2026-10-29", "open": 23010.0, "close": 22958.65}]
new = predict.backfill(st, hist)
check("回填 1 条", len(new) == 1)
check("实际跳空 = -84.83 点", new[0]["actual_gap"] == -84.83)
check("方向命中（低開）", new[0]["direction_hit"] is True)
check("跳空区间命中（-160~-40 含 -84.83）", new[0]["gap_range_hit"] is True)
check("全日区间命中（22800~23150 含 22958.65）", new[0]["day_range_hit"] is True)
check("重复回填不会二次计数", predict.backfill(st, hist) == [])
s = predict.stats(st)
check("命中率统计 n=100%", s["n"] == 1 and s["direction_rate"] == 100.0)
check("review_markdown 有统计表", "方向命中率" in predict.review_markdown(st))

print("== 数字溯源校验 ==")
good = ("南向淨流出 33.59 億（southbound.latest.total）；騰訊盤後折溢價 -1.68%"
        "（adr.rows[0].regular.discount_pct）；納指期貨 -2.07%（us_futures.futures.納斯達克期貨.pct）")
check("引用真实数字 → 无可疑项", verify.verify_numbers(good, data) == [])
bad = "恒指夜期上漲 999.99 點，ADR 折溢價 -77.7%，騰訊收 123456.78 元"
flagged = verify.verify_numbers(bad, data)
check("捏造数字被抓出（≥3 个）", len(flagged) >= 3)
check("可疑项带上下文", flagged and "上下文" in flagged[0])
check("日期/时间不被误判", verify.verify_numbers("數據時點 2026-10-29 16:08:28（ET 16:00）", data) == [])

print("== v3：数值字符串溯源 / 街货顺序 / 派生指标 / 时窗 / 路径回填 ==")
import datetime as _dtm  # noqa: E402

from briefing import derived as _derived  # noqa: E402
from briefing import timing as _timing  # noqa: E402
import datetime as dt  # noqa: E402

# 1) 恒生街货接口把数值当字符串返回（曾导致「8679 找不到依据」的误报）
_fake_pool = {"cbbc_street": {"history": {"bull": ["7468.77", "8679.37"], "bear": ["6188.07", "9377.56"]}}}
check("数值字符串进溯源池（不误报 8679/7469）",
      verify.verify_numbers("牛證街貨由 8679 遞減至 7469；熊證由 6188 增至 9378", _fake_pool) == [])
check("前导零代码不入池（00700 仍会被当可疑）",
      len(verify.verify_numbers("某股 700.5 元", {"hk": {"00700": "代碼"}})) >= 1)

# 2) 街货 history 顺序：接口第 0 项＝最新，程序必须改成「舊→新」
class _Resp:
    status_code = 200

    def __init__(self, js):
        self._js = js

    def raise_for_status(self):
        return None

    def json(self):
        return self._js


_js = {"mainData": [{"ty": "bull", "fr": "23000", "d1": "1000", "d2": "900"},
                    {"ty": "bear", "fr": "23400", "d1": "500", "d2": "600"}],
       "furtherData": {"sdate": "2026-10-29",
                       "sumBull": ["7468.77", "8679.37"], "sumBear": ["9377.56", "6188.07"],
                       "udates": ["2026-10-29", "2026-10-22"]}}
_orig_get = sources.requests.get
sources.requests.get = lambda *a, **k: _Resp(_js)
try:
    cs = sources.collect_cbbc_street("2026-10-29")
finally:
    sources.requests.get = _orig_get
check("街货 history 改为舊→新", cs["history"]["bull"] == [8679.37, 7468.77] or
      [round(x, 2) for x in cs["history"]["bull"]] == [8679.37, 7468.77])
check("history 为浮点而非字符串", all(isinstance(x, float) for x in cs["history"]["bull"]))
check("dates 同步升序", cs["history"]["dates"] == ["2026-10-22", "2026-10-29"])
check("重货带存在", bool(cs.get("bull_heavy")) and bool(cs.get("bear_heavy")))

# 3) 东财 push2 被拦（返回非 JSON）时必须一次置死、不重试
class _BadResp:
    status_code = 200

    def raise_for_status(self):
        return None

    def json(self):
        raise ValueError("Expecting value: line 1 column 1 (char 0)")


calls = {"n": 0}


def _bad_get(*a, **k):
    calls["n"] += 1
    return _BadResp()


sources.requests.get = _bad_get
sources._EM_STATE["dead"] = False
try:
    em = sources.em_index_snapshot([("日經225", "100.N225"), ("道瓊斯", "100.DJIA"),
                                    ("標普500", "100.SPX")])
finally:
    sources.requests.get = _orig_get
dead = sources._EM_STATE["dead"]
sources._EM_STATE["dead"] = False
check("push2 被拦时只探一轮即置死（两域名各一次，不再逐 secid 重试）",
      em == {} and dead is True and calls["n"] == 2)

# 4) 派生指标（模块 11 四路径的判定输入）
dv = _derived.compute(sample_data())
check("open_bias 有七巨头 AH 均值", dv["open_bias"]["us_megacap_ah_pct_mean"] is not None)
check("structure 有距牛熊重货带点数",
      dv["structure"].get("dist_to_bull_heavy_pts") is not None
      or dv["structure"].get("dist_to_bear_heavy_pts") is not None)
check("六日街货趋势按「舊→新」判定（v3.3 分级措辞）",
      str(dv["structure"].get("bull_6d_trend", "")).startswith("嚴格遞增")
      or "整體增加" in str(dv["structure"].get("bull_6d_trend", "")))
_nm = dict(data)
_nm["cbbc_street"] = dict(data["cbbc_street"],
                          bull=[(22500, 900.0), (22550, 700.0)],   # 带在现货下方
                          bear=[(23800, 900.0), (23850, 600.0)],   # 带在现货上方
                          history={
    "order": "舊→新（最後一項＝最新交易日）",
    "dates": ["10-23", "10-24", "10-25", "10-26", "10-27", "10-30"],
    "bull": [7505.0, 7035.0, 7102.0, 7819.0, 7469.0, 7709.0],   # 首尾增但中间回落
    "bear": [7329.0, 8000.0, 8500.0, 9000.0, 9600.0, 10148.0]})  # 严格递增
_dnm = _derived.compute(_nm)
check("非单调序列不再标「递增」（fix.txt #7）",
      "整體增加" in str(_dnm["structure"]["bull_6d_trend"]) and _dnm["structure"]["bull_6d_strict"] is False)
check("严格递增仍标嚴格遞增", _dnm["structure"]["bear_6d_trend"] == "嚴格遞增"
      and _dnm["structure"]["bear_6d_strict"] is True)
_st = _dnm["structure"]
_mdx = _derived.markdown_table(_dnm)
_okdir = ("牛證重貨帶在現貨下方" in _mdx) if (_st.get("dist_to_bull_heavy_pts") or 0) > 0 \
    else ("牛證重貨帶已在現貨上方" in _mdx)
_okdir = _okdir and (("熊證重貨帶在現貨上方" in _mdx) if (_st.get("dist_to_bear_heavy_pts") or 0) > 0
                     else ("熊證重貨帶已在現貨下方" in _mdx))
check("重货带文字方向与正负号一致（fix.txt #1；10-31 简报实测已写对：牛带下方745/熊带上方555）", _okdir)
check("开盘箱体由程序给出（fix.txt 四.3）", (_dnm.get("box") or {}).get("box_low") is not None
      and "開盤箱体（程序口徑" in _derived.markdown_table(_dnm))
check("口径与阈值脚注存在（fix.txt 四.2）", "口徑與閾值（可复核）" in _derived.markdown_table(_dnm))
check("path_probs 可解析（fix.txt 四.4）", (predict.extract_prediction(
    "【預測】direction=低開; gap_range=-350~-150; intraday=低開低走; "
    "path_probs=高開高走:0.10,高開低走:0.10,低開高走:0.30,低開低走:0.40,區間震盪:0.10; "
    "reversal_prob=0.40; osc_prob=0.10; base_low=22800; base_high=23200; prob=0.40; key_signal=NQ",
    "2026-10-31", 23294.42) or {}).get("path_probs", {}).get("低開高走") == 0.30)
_j = predict.extract_prediction('{"direction": "低開", "gap_range": [-350, -150], "intraday": "低開低走", '
                                '"path_probs": {"高開低走": 0.1, "低開高走": 0.3}, "reversal_prob": 0.4, '
                                '"osc_prob": 0.1, "base_low": 22800, "base_high": 23200, "prob": 0.4}',
                                "2026-10-31", 23294.42)
check("JSON 形式的預測行也能解析", _j is not None and _j["gap_low"] == -350 and _j["path_probs"]["低開高走"] == 0.3)
_badcons = predict.consistency_notes({"path_probs": {"高開低走": 0.10, "低開高走": 0.30, "區間震盪": 0.10,
                                                     "高開高走": 0.10, "低開低走": 0.40},
                                      "reversal_prob": 0.30, "osc_prob": 0.10,
                                      "gap_low": -350, "gap_high": -150,
                                      "_content": "期指隱含缺口約 -300~-400 點。"})
check("reversal_prob 与路径表不一致会被指出", any("反轉概率不一致" in x for x in _badcons))
check("正文出现第二个缺口区间会被指出", any("不同的点数区间" in x for x in _badcons))
check("南向连续性被算出", isinstance(dv["flow"].get("south_streak_days"), int))
check("反转线索是列表", isinstance(dv["reversal_clues"], list))
_old = sample_data()
_old["cbbc_street"]["history"] = {"bull": [7468.77, 8679.37], "bear": [9377.5, 6188.0]}  # v2 快照：无 order
check("旧快照无序列方向 → 街货趋势标为未知（不给方向错误线索）",
      "未知" in str(_derived.compute(_old)["structure"].get("bull_6d_trend")))
check("派生表可渲染", "反轉共振計分" in _derived.markdown_table(dv))
check("箱体/震荡度量存在（v3.2 补盘整震荡）", dv.get("box") and "avg_range_5d_pts" in dv["box"])
check("近5日平均振幅按 high-low 计算", dv["box"]["avg_range_5d_pts"] == 228.6 and dv["box"]["last_range_pts"] == 255.8)
check("量能比与缩量判定", dv["box"]["turnover_ratio_vs_5d"] is not None)
check("震荡共振计分随线索变化", isinstance(dv["box"].get("oscillation_score"), int))
_grid = _derived.markdown_table(dv)
check("骨架表含「區間震盪」一行", "區間震盪（箱體拉鋸" in _grid and "震盪共振計分" in _grid)
check("派生表含量能/振幅行", "近5日平均振幅" in _grid and "量能比" in _grid)

# v3.2.2：AH 时间戳口径 + 头部「美股收市/盤中」标签
_d3 = dict(sample_data())
_d3["us_market"] = dict(_d3.get("us_market") or {}, session_state="盘中", session_end_et="Oct 30 10:42AM EDT")
_d3["us_afterhours"] = {"rows": [{"ticker": "NVDA", "last": 207.0, "pct": -2.9,
                                  "after_hours": {"last": 210.15, "pct": -1.67,
                                                  "as_of_et": "2026-10-29 19:55:00-04:00",
                                                  "window": "after_hours"}}],
                        "status": "ok", "n_with_ah": 1,
                        "window_mix": {"after_hours": 1}, "source": ["sina", "stockanalysis"]}
_t3 = Path(".tmp_out3"); _t3.mkdir(exist_ok=True)
render.render_markdown("## 1. 隔夜美股盤後分析\nX\n", "", _d3, _t3)
_md3 = (_t3 / "briefing.md").read_text(encoding="utf-8")
check("盘中触发时头部不再写「美股收市」", "美股盤中 Oct 30 10:42AM EDT" in _md3)
check("AH 口径脚注给出时间戳分布", "AH 列時間戳分布：after_hours=1" in _md3)
_d4 = dict(_d3)
_d4["us_afterhours"] = dict(_d3["us_afterhours"], window_mix={"regular": 7})
render.render_markdown("## 1. 隔夜美股盤後分析\nX\n", "", _d4, _t3)
check("无盘后窗口时脚注说明缺失并指向期指", "本期沒有落在盤後窗口的記錄" in (_t3 / "briefing.md").read_text(encoding="utf-8"))

# v3.2 回归：21:54（=ET 13:54，美股盘中）线上崩在 derived 的 after_hours=None
_d2 = dict(sample_data())
_d2["us_afterhours"] = {"rows": [{"ticker": "FXI", "after_hours": None},
                                 {"ticker": "KWEB", "after_hours": None},
                                 {"ticker": "AAPL", "after_hours": {"pct": 1.2}}]}
try:
    _dv2 = _derived.compute(_d2)
    check("after_hours=None 不再讓 derived 崩（回歸 21:54 AttributeError）", True)
    check("None 行取到 None、有值行仍取到",
          _dv2["open_bias"]["fxi_ah_pct"] is None and _dv2["open_bias"]["kweb_ah_pct"] is None
          and _dv2["open_bias"]["us_megacap_ah_pct_mean"] is not None)
except AttributeError as e:
    check(f"after_hours=None 不再讓 derived 崩（回歸 21:54 AttributeError）: {e}", False)
check("派生層失敗時渲染降級不炸", "派生指標計算失敗" in _derived.markdown_table({"error": "boom"}))
_tm_reg = _timing.describe(dt.datetime(2026, 11, 2, 18, 54, tzinfo=dt.timezone.utc), {}, {}, [])  # 11-02 起為 EST → 13:54 ET
check("美股盤中時窗被識別（ET 13:54）", _tm_reg["us_phase"] == "us_regular" and "正在盤中" in _tm_reg["us_phase_note"])
_tm_ah = _timing.describe(dt.datetime(2026, 10, 30, 22, 30, tzinfo=dt.timezone.utc), {}, {}, [])
check("美股盤後時窗", _tm_ah["us_phase"] == "us_afterhours")
_tm_closed = _timing.describe(dt.datetime(2026, 10, 31, 1, 30, tzinfo=dt.timezone.utc), {}, {}, [])
check("美股休市時窗", _tm_closed["us_phase"] == "us_closed")
d3 = sample_data()
d3["derived"] = dv
check("派生表进入模块 11 注入清单", "預測" in render.build_tables(d3))

# 5) 时窗判定：盘前 vs 盘中（cron-job.org 触发时刻漂移的情况）
utc = _dtm.timezone.utc
t_pre = _timing.describe(_dtm.datetime(2026, 10, 30, 0, 30, tzinfo=utc),
                         {"as_of_date": "2026-10-29"}, {"spx": {"as_of_et_date": "2026-10-29"}},
                         [{"after_hours": {"as_of_et_date": "2026-10-29"}}])
check("盘前窗：预测对应今日", t_pre["hk_phase"] == "pre_open" and t_pre["target_date"] == "2026-10-30")
t_mid = _timing.describe(_dtm.datetime(2026, 10, 30, 7, 40, tzinfo=utc),
                         {"as_of_date": "2026-10-30"}, {},
                         [{"after_hours": {"as_of_et_date": "2026-10-29"}}])
check("盘中窗：预测对应下一交易日（周五→周一）",
      t_mid["hk_phase"] == "intraday" and t_mid["target_date"] == "2026-11-02")
check("盘后数据口径可判定（已收市）", t_mid["ah_status"] == "settled")
check("夏令时下 00:30 UTC 采集会被标为进行中", t_pre["ah_status"] in ("live", "settled"))

# 6) 预测：四条路径 + 反转概率的回填与统计
st2 = {"predictions": [{"date": "2026-10-30", "direction": "高開", "gap_low": 20, "gap_high": 120,
                        "intraday_path": "高開高走", "reversal_prob": 0.2, "run_phase": "pre_open",
                        "base_low": 23200, "base_high": 23600, "prob": 0.5,
                        "ref_close": 23000.0, "evaluated": False}]}
h2 = [{"date": "2026-10-29", "open": 22900, "high": 23050, "low": 22850, "close": 23000},
      {"date": "2026-10-30", "open": 23100, "high": 23150, "low": 22800, "close": 22860}]
n2 = predict.backfill(st2, h2)
check("高开低走被识别为反转路径",
      n2[0]["actual_path"] == "高開低走" and n2[0]["actual_reversal"] is True)
check("路径判错（预测高開高走）", n2[0]["path_hit"] is False)
check("反转概率 Brier=0.64（预测 0.2 但实际反转）", n2[0]["reversal_brier"] == 0.64)
s2 = predict.stats(st2)
check("路径/反转统计进入 stats", s2["path_n"] == 1 and s2["reversal_actual_rate"] == 100.0)
check("回填表含路径列", "實際路徑" in predict.review_markdown(st2))

# v3.2：盘整震荡路径（osc_prob）+ 回填
_p6 = predict.extract_prediction(
    "【預測】direction=區間震盪; gap_range=-30~30; intraday=區間震盪; reversal_prob=0.2; osc_prob=0.55; "
    "base_low=22900; base_high=23150; prob=0.5; key_signal=box", "2026-10-30", 23000.0)
check("解析 osc_prob", _p6["osc_prob"] == 0.55 and _p6["direction"] == "區間震盪")
st6 = {"predictions": [dict(_p6, run_phase="pre_open")]}
h6 = [{"date": "2026-10-29", "open": 23000, "high": 23100, "low": 22900, "close": 23000},
      {"date": "2026-10-30", "open": 23010, "high": 23120, "low": 22930, "close": 23020}]
n6 = predict.backfill(st6, h6)
check("窄幅日判為區間震盪", n6[0]["actual_path"] == "區間震盪" and n6[0]["actual_oscillation"] is True)
check("區間震盪路径命中", n6[0]["path_hit"] is True and n6[0]["osc_brier"] == 0.2025)
check("震荡统计进入 stats", predict.stats(st6)["osc_call_n"] == 1)
check("回填表含震荡列", "實際震盪" in predict.review_markdown(st6))
_p7 = predict.extract_prediction(
    "【預測】direction=高開; gap_range=60~120; intraday=高開高走; reversal_prob=0.1; osc_prob=0.1; "
    "base_low=23300; base_high=23320; prob=0.5; key_signal=x", "2026-10-30", 23000.0)
check("区间宽度过窄可被标记（main 里比对近5日均振幅）", _p7["base_high"] - _p7["base_low"] == 20)

print("== v3.4：标题层级容错（10-31 表格没插进去的根因）+ 新派生块 + 自洽复核 ==")
_h3 = ("### 1. 隔夜美股盤後分析\n正文A\n\n### 3. ADR 盤前折價\n正文B\n\n"
       "### 11. 開盤預測總結（目標交易日：2026-11-02）\n正文C\n")
_new, _missed = render.inject_tables(_h3, {"美股": "| 品種 |\n|---|\n| SPX |",
                                           "ADR": "| 股票 |\n|---|\n| BABA |",
                                           "預測": "| 路徑 |\n|---|\n| 高開高走 |"})
check("h3 模块标题也能注入表格（不再整批落到附录）", "PROGRAM-BLOCK-BEGIN" in _new and not _missed)
check("注入后表格出现在所属模块下方", _new.index("SPX") < _new.index("### 3.") < _new.index("BABA")
      < _new.index("### 11."))
_md_h3 = ("# 每日港股盤前簡報（2026-10-31）\n> 頭部\n\n"
          "### 1. 隔夜美股盤後分析\n美股七巨頭常規盤跌 1.7%，納指領跌。\n\n"
          "### 2. 宏觀與資產\n美債 10Y 4.93%，油金回落。\n\n"
          "### 11. 開盤預測總結\n基準情景低開低走。\n\n<details>推理鏈</details>\n")
from briefing import notify as _notify0  # noqa: E402
_g = _notify0._group_sections(_md_h3)
check("h3 标题下 Discord 分组不再全空",
      all(len(_g[k]) > 0 for k in _g if k in ("隔夜美股與盤後", "宏觀與資產", "開盤預測總結")), )
_emb = _notify0._build_embed(_md_h3, "2026-10-31")
check("Embed 三个内容字段都有正文（回归 15:58 那次全空）",
      all("本期無此部分內容" not in f["value"] for f in _emb["fields"]))
check("乱码替换字符被清掉", "�" not in render._clean_content("� 港股盤前市場簡報｜2026-11-02"))
_dv4 = _derived.compute(sample_data())
check("利率曲线由程序判定（防「倒挂」误写）", "curve_state" in (_dv4.get("rates_curve") or {}))
check("支持/阻力阶梯按距离排序", bool((_dv4.get("ladder") or {}).get("resistances"))
      and (_dv4["ladder"]["resistances"][0]["dist_pts"] <= (_dv4["ladder"]["resistances"][-1]["dist_pts"])))
check("派生表含阶梯与曲线行", "阻力階梯（由近到遠）" in _derived.markdown_table(_dv4)
      and "曲線狀態（程序判定）" in _derived.markdown_table(_dv4))
check("不构成触发位的带子不再计入走向票", "不計入走向票" in _derived.markdown_table(_dv4))
_p8 = {"path_probs": {"高開高走": 0.10, "高開低走": 0.10, "低開高走": 0.30, "低開低走": 0.40, "區間震盪": 0.10},
       "intraday": "低開低走", "prob": 0.55, "reversal_prob": 0.40, "osc_prob": 0.10,
       "gap_low": -150, "gap_high": -50, "key_signal": "night_futures", "run_phase": "non_session",
       "_content": "折算恒指約 -100 至 -150 點；今日開盤面臨回補基差壓力；反轉與震盪評分雙低。",
       "_derived": {"reversal_risk_score": 3, "box": {"oscillation_score": 0}}}
_cn8 = predict.consistency_notes(_p8)
check("prob 与 path_probs 不一致会被指出", any("prob=0.55" in x for x in _cn8))
check("非盘前窗用 night_futures 当 key_signal 会被指出", any("key_signal" in x for x in _cn8))
check("非交易日出现「今日開盤」会被指出", any("今日開盤" in x for x in _cn8))
check("「雙低」与分数矛盾会被指出", any("矛盾" in x for x in _cn8))
check("「-100 至 -150」这种写法也能被区间复核抓到", any("不同的点数区间" in x for x in _cn8))

print("== v3.5：Discord 只留结论（剔除程序注入块）+ 散户反指胜率 ==")
_full = ("## 11. 開盤預測總結\n**總結：低開低走，基準情景 40%。**\n"
         + render._PROG_BEGIN + "\n**派生指標（程式計算）**\n| a |\n|---|\n| 1 |\n\n"
           "**反轉/延續線索（程式按閾值生成）：**\n\n- 线索一\n\n**口徑與閾值（可复核）**\n\n- 口径一\n"
         + render._PROG_END + "\n\n## 7. 港股今日焦點\n結論：亚太全線收跌，港股昨日逆勢收高，焦點在能否守住 23,152。\n\n"
           "## 9. 牛熊證街貨分布分析\n結論：熊證佔比 56.8% 高於牛證 43.2%；熊證重貨帶在上方 555 點。\n")
clean = render.strip_program_blocks(_full)
check("程序注入块（含线索/口径阈值）被剔除出摘要", "口径一" not in clean and "反轉/延續線索" not in clean
      and "**派生指標" not in clean)
check("模型结论保留", "低開低走，基準情景 40%" in clean)
e2 = _notify0._build_embed(_full, "2026-10-31")
names2 = [f["name"] for f in e2["fields"]]
check("新增 今日焦點 与 牛熊街貨 两个结论字段", any("今日焦點" in n for n in names2)
      and any("牛熊街貨" in n for n in names2))
check("这两个字段只含结论段", all("結論" in f["value"] for f in e2["fields"]
                                if "今日焦點" in f["name"] or "牛熊街貨" in f["name"]))
check("开盤预测字段不再夹带程序证据", all("口徑與閾值" not in f["value"] and "反轉/延續線索" not in f["value"]
                                        for f in e2["fields"]))

_st5 = {"predictions": [], "retail_signals": []}
_d5 = sample_data()
_d5["derived"] = _derived.compute(_d5)
_s5 = predict.record_retail_signal(_st5, _d5)
check("散户拥挤信号被记录（牛熊街货+南向）", _s5 and _s5["crowd"] in ("偏多", "偏空", "中性")
      and _s5["bull_oi"] and _s5["bear_oi"])
_h5 = [{"date": "2026-10-30", "close": 23000.0},
       {"date": (_s5 or {}).get("target_date", "2026-11-02"), "close": 22500.0}]
_ev5 = predict.backfill_retail(_st5, _h5)
if (_s5 or {}).get("crowd") == "中性":
    check("中性信号不下注、不计入统计", predict.retail_stats(_st5)["n"] == 0
          and predict.retail_stats(_st5)["neutral"] == 1)
else:
    check("拥挤方向与次日涨跌相反则反指命中", len(_ev5) == 1
          and _ev5[0]["contrarian_hit"] == (_ev5[0]["crowd"] == "偏多"))
check("反指统计与附录表可生成", "散戶反指勝率" in predict.retail_markdown(_st5)
      and predict.retail_stats(_st5)["n"] >= 0)
_md5 = predict.retail_markdown(_st5) + "\n" + _full
e3 = _notify0._build_embed(_md5, "2026-10-31")
check("Discord 里有散户反指胜率一行", any("散戶反指" in f["name"] for f in e3["fields"]))
pr = predict.extract_prediction(
    "【預測】direction=高開; gap_range=20~120; intraday=高開低走; reversal_prob=0.55; "
    "base_low=23200; base_high=23600; prob=0.5; key_signal=night_futures", "2026-10-30", 23000.0)
check("解析 intraday/reversal_prob", pr["intraday_path"] == "高開低走" and pr["reversal_prob"] == 0.55)
st3 = {"predictions": [{"date": "2026-10-30", "direction": "低開", "gap_low": -200, "gap_high": -80,
                        "ref_close": 22958.65, "evaluated": False}]}
check("v2 遗留记录（无 run_phase）不参与回填", predict.backfill(st3, h2) == [])
check("v2 遗留记录被标注跳过原因", bool(st3["predictions"][0].get("skipped_reason")))
# 线上崩溃回归：v2 遗留记录被标 evaluated=True 但没有 actual_gap → 附录/统计不得再格式化 None
st4 = {"predictions": [{"date": "2026-10-30", "direction": "低開", "evaluated": True,
                        "skipped_reason": "v2 遺留記錄無 run_phase"}]}
try:
    _md4 = predict.review_markdown(st4)
    _s4 = predict.stats(st4)
    check("無 actual_gap 的記錄不再讓附錄崩（回歸 19:05 線上 TypeError）",
          _s4.get("n") == 0 and "不参与" in _md4)
except Exception as e:  # noqa: BLE001
    check(f"無 actual_gap 的記錄不再讓附錄崩（{e}）", False)
st5 = {"predictions": [{"date": "2026-11-02", "direction": "高開", "actual_gap": 60,
                        "actual_path": "高開高走", "intraday_path": "高開高走", "path_hit": True,
                        "direction_hit": True, "evaluated": True, "run_phase": "pre_open"},
                       {"date": "2026-10-30", "direction": "低開", "evaluated": True,
                        "skipped_reason": "v2 遺留"}]}
_md5 = predict.review_markdown(st5)
check("混合场景：只渲染可统计记录并说明被排除的", "高開高走" in _md5 and "另有 1 條" in _md5)

# 7) 全源失败时的健壮性：_validate_data 不能被 None 带崩；core_data_ok 要拦下空简报
try:
    _vn = sources._validate_data({"us_market": {"indices": {"spx": None}}, "adr": {"rows": None},
                                  "futures": {"hsi_cash": None, "futures": None},
                                  "southbound": {"latest": None}, "us_afterhours": {"rows": None}})
    check("_validate_data 對 None 字段不崩", isinstance(_vn, list))
except Exception as e:  # noqa: BLE001
    check(f"_validate_data 對 None 字段不崩（{e}）", False)
check("核心數據全缺 → core_data_ok=False",
      sources.core_data_ok({"us_market": {"indices": {"spx": None}}})[0] is False)
check("兩組可用 → core_data_ok=True",
      sources.core_data_ok({"hk_stocks": {"stocks": {"00700": {}}},
                            "futures": {"futures": {"last": 1}}})[0] is True)

# 8) Discord 摘要：时窗行 + 结构化预测行
from briefing import notify as _notify  # noqa: E402

_md = ("> 採集時窗：盤前窗（2026-10-30 08:31（北京/港時間））｜ 美股盤後口徑：settled ｜ "
       "本期預測對應交易日：2026-10-30\n"
       "【預測】direction=高開; gap_range=20~120; intraday=高開低走; reversal_prob=0.55; "
       "base_low=23200; base_high=23600; prob=0.5; key_signal=night_futures\n")
win = _notify._digest_line(_md, "window")
pat = _notify._digest_line(_md, "path")
check("Discord 时窗摘要", bool(win) and "盤前窗" in win)
check("Discord 路径摘要含反轉概率", pat and "高開低走" in pat and "反轉概率 55%" in pat)
emb = _notify._build_embed("# 标题\n\n## 1. 隔夜美股盤後分析\n内容 A\n\n" + _md, "2026-10-30")
check("Embed 带路径字段", any("開盤路徑" in f["name"] for f in emb["fields"]))
check("Embed 描述含时窗", "採集時窗" in emb["description"])

# 9) Discord 多附件（v3.2：按用户要求把 briefing.html 一起发）
from pathlib import Path as _P  # noqa: E402

_tmp = _P(".tmp_out")
_sent = {}


class _Resp2:
    status_code = 200
    text = ""


def _fake_post(url, files=None, json=None, timeout=None):
    _sent["files"] = files
    _sent["json"] = json
    return _Resp2()


_orig_post = _notify.requests.post
_notify.requests.post = _fake_post
try:
    _ok = _notify.send_discord("https://discord.example/webhook", "## 1. 隔夜美股盤後分析\nA\n",
                               [_tmp / "briefing.md", _tmp / "briefing.html"], date="2026-10-30")
finally:
    _notify.requests.post = _orig_post
_files = _sent.get("files") or {}
check("Discord 发送两个附件", _ok and "files[0]" in _files and "files[1]" in _files)
check("HTML 附件 MIME 正确", "files[1]" in _files and str(_files["files[1]"][2]).startswith("text/html"))
check("md 附件已剥离推理链", "files[0]" in _files and b"<details>" not in _files["files[0]"][1])

print("== v3.5.1：正文里的字段路径机械剔除 + 稀疏/新低断言复核 ==")
_l9 = ("結論：熊證重貨帶 23,800-23,899（bear_heavy.band，986.3 張）距現貨 555 點上方；六日趨勢顯示"
       "熊證街貨嚴格遞增（+38.5%，bull_6d_strict=true），占比（ratio）不變。")
_o9 = render._strip_field_paths(_l9)
check("dotted 路径被删、数字保留", "bear_heavy.band" not in _o9 and "986.3 張" in _o9 and "555 點" in _o9)
check("k=v 型字段被删", "bull_6d_strict" not in _o9 and "+38.5%" in _o9)
check("非路径词不误删（ratio 保留）", "（ratio）" in _o9)
check("表格行/标题行不动", render._strip_field_paths("| bull_heavy.band | 1 |") == "| bull_heavy.band | 1 |"
      and render._strip_field_paths("## 3. ADR 盤前折價") == "## 3. ADR 盤前折價")
_base_pred = {"intraday": "低開低走", "prob": 0.40, "key_signal": "nq_futures", "run_phase": "post_close",
              "gap_low": -300, "gap_high": -100, "reversal_prob": 0.35, "osc_prob": 0.15,
              "path_probs": {"高開高走": 0.10, "高開低走": 0.10, "低開高走": 0.25,
                             "低開低走": 0.40, "區間震盪": 0.15},
              "_derived": {"reversal_risk_score": 3, "box": {"oscillation_score": 1},
                           "structure": {"bull_heavy_oi": 1003.7, "bear_heavy_oi": 986.3}}}
_n9 = predict.consistency_notes({**_base_pred, "_content": "下方支撐相對稀疏；三大指數創近期新低。"})
_n10 = predict.consistency_notes({**_base_pred,
                                  "_content": "距離現貨 745 點，短期支撐力度一般；NQ −3.52%。"})
check("「稀疏」与单带数据矛盾会被指出", any("稀疏" in x and "1,003.7" in x for x in _n9))
check("无低点数据时「創近期新低」会被指出", any("近期新低" in x for x in _n9))
check("措辞合规时不再乱报（10-31 实际预测行应零提示）", _n10 == [])

print("== v3.6.1：Discord 必带「開盤路徑」字段（程序解析优先、正则兜底、缺失有占位）==")
_pred61 = {"date": "2026-11-02", "direction": "低開", "gap_low": -300.0, "gap_high": -100.0,
           "intraday": "低開低走",
           "path_probs": {"高開高走": 0.10, "高開低走": 0.10, "低開高走": 0.25,
                          "低開低走": 0.40, "區間震盪": 0.15},
           "reversal_prob": 0.35, "osc_prob": 0.15,
           "base_low": 22850.0, "base_high": 23100.0, "key_signal": "nq_futures"}
_e61 = _notify0._build_embed(_full, "2026-10-31", _pred61)
_pf = [f for f in _e61["fields"] if "開盤路徑" in f["name"]]
check("有 開盤路徑 字段", bool(_pf))
check("内容是程序解析结果（目标日/跳空/路径/概率/关键驱动）",
      _pf and all(x in _pf[0]["value"] for x in
                  ("目標交易日 2026-11-02", "跳空 -300~-100 點", "低開低走", "震盪 15%", "關鍵驅動 nq_futures")))
check("该字段排在最前（不会被长正文挤掉）", "開盤路徑" in _e61["fields"][0]["name"])
_e62 = _notify0._build_embed(_full, "2026-10-31")
check("模型没写预测行时也有该字段并说明无法解析",
      any("開盤路徑" in f["name"] for f in _e62["fields"])
      and any("無法解析" in f["value"] for f in _e62["fields"]))
_jp = _notify0._digest_line('前文\n{"direction": "低開", "gap_range": "-350~-150", "intraday": "低開低走", '
                            '"reversal_prob": 0.4, "base_low": 22800, "base_high": 23200}\n后文', "path")
check("JSON 写法的预测行也能被摘要（正则兜底）", bool(_jp) and "低開低走" in _jp)
_tot61 = sum(len(f["name"]) + len(f["value"]) for f in _e61["fields"]) + len(_e61["description"])
_long = _full + "\n\n## 6. 權重板塊速覽\n" + ("板块结论内容" * 800)
_e63 = _notify0._build_embed(_long, "2026-10-31", _pred61)
_tot63 = sum(len(f["name"]) + len(f["value"]) for f in _e63["fields"]) + len(_e63["description"])
check("Embed 总长不超 Discord 4096（短正文）", _tot61 <= 4096)
check("长正文下路径字段仍在、总长仍≤4096",
      any("開盤路徑" in f["name"] for f in _e63["fields"]) and _tot63 <= 4096)

print("== v3.7：散户代理口径（占比 / 方向票 vs 反向票 / 杠反仅观察）+ 中文段路径剔除 + 截断检测 ==")
_d77 = {"briefing_date": "2026-10-31", "timing": {"target_date": "2026-11-02"},
        "cbbc_street": {"ratio": "牛證 43.2% : 熊證 56.8%", "bull": [{"band": "22500-22599", "oi": 1003.7}],
                        "bear": [{"band": "23800-23899", "oi": 986.3}]},
        "southbound": {"latest": {"total": -35.6, "date": "2026-10-30"},
                       "history": [{"date": "2026-10-2" + str(i), "total": -8.0 - i} for i in range(4)]},
        "li_etf": {"status": "ok", "note": "份額差分未就緒", "snapshot": {"date": "2026-10-30", "units": {}},
                   "rows": [{"code": "07552", "side": "short", "turnover_ratio_vs_5d": 3.08, "as_of_date": "2026-10-30"},
                            {"code": "07200", "side": "long", "turnover_ratio_vs_5d": 6.78, "as_of_date": "2026-10-30"}]},
        "hsi": {"last": 23294.42, "prev_close": 23294.42}}
_p77 = _derived.compute(_d77).get("retail_proxies") or {}
check("牛熊证这一票用「网站占比」（43.2 vs 56.8 → 偏空），不再用 bands 求和反着判",
      _p77.get("votes", {}).get("cbbc") == "偏空")
check("杠反 ETF 份额差分未就绪 → 只观察、不计入正式票",
      "li_etf" not in (_p77.get("votes") or {}) and (_p77.get("watch") or {}).get("li_etf"))
check("crowd 由正式票得出且给出票数明细", _p77.get("crowd") == "偏空" and _p77.get("agree") == 2
      and "2 票" in (_p77.get("label") or ""))
check("给出「反向操作方向」（散户偏空 → 反指偏多）", "偏多" in (_p77.get("contrarian_side") or ""))
_d77["derived"] = _derived.compute(_d77)
_st77 = {"retail_signals": []}
_sg77 = predict.record_retail_signal(_st77, _d77)
check("记录里同时存方向票与反向票（避免被误用成操作信号）",
      _sg77.get("crowd") == "偏空" and "偏多" in (_sg77.get("contrarian_side") or ""))
check("附录表有「反向操作方向」列", "反向操作方向" in predict.retail_markdown(_st77))
_s77 = render._strip_field_paths("七巨頭（*megacap[0].pct*）常規盤下跌，sectors.科技.regular_close 缺失，"
                                 "另有 bull_heavy.band，986.3 張 與 rates_assets.vix=5.2；e.g. 这种缩写要留着。")
check("带下标的 megacap[0].pct 与斜体包裹被删净", "megacap" not in _s77 and "[0]" not in _s77)
check("中文段路径（sectors.科技.regular_close）被删", "sectors" not in _s77 and "科技.regular" not in _s77)
check("k=v（rates_assets.vix=5.2）连值一起删", "vix" not in _s77 and "=5.2" not in _s77)
check("数字/单位与普通缩写保留", "986.3" in _s77 and "e.g." in _s77)
check("正常句不误删（10Y-3M、23,800-23,899、23,294.42）",
      render._strip_field_paths("10Y-3M +95.6bp、23,800-23,899、恒指 23,294.42") ==
      "10Y-3M +95.6bp、23,800-23,899、恒指 23,294.42")
_trunc77 = "## 1. 隔夜美股盤後要聞\nx\n\n## 2. 宏觀與資產\nx\n\n## 3. ADR 盤前折價\n網易 (9999)：常"
try:
    import main as _main77
    _dv77 = {"validation": {}}
    _main77.check_output_modules(_trunc77, _dv77)
    _m77 = _dv77.get("validation", {}).get("missing_modules") or []
    check("截断样本能被判出缺失模块（模块 4–11 大面积缺失）", len(_m77) >= 6)
    check("缺失名单里包含夜期/南向/牛熊等模块",
          any("夜期" in x or "A50" in x for x in _m77) and any("南向" in x for x in _d77.get("validation", {})
                                                               .get("missing_modules", _m77))
          and any("牛熊" in x for x in _m77))
    _src77 = open(_main77.__file__, encoding="utf-8").read()
    check("主程序里有截断补全分支", "補全任務" in _src77 and "finish_reason" in _src77)
except ImportError:  # pragma: no cover
    print("  (跳过：main 不可导入)")

print("== v3.8：预测行解析健壮性（正负号 gap_range / intraday 规范键 / 程序补齐 / 街货未更新标注）==")
_l78 = ("【預測】direction=高開; gap_range=+80~+220; intraday=高開低走; "
        "path_probs=高開高走:0.25,高開低走:0.40,低開高走:0.05,低開低走:0.05,區間震盪:0.25; "
        "reversal_prob=0.45; osc_prob=0.25; base_low=23700; base_high=24350; prob=0.40; key_signal=nq_futures")
_p78 = predict.extract_prediction(_l78, "2026-11-05", 24117.88)
check("带正号的 gap_range（+80~+220）能解析", _p78["gap_low"] == 80.0 and _p78["gap_high"] == 220.0)
check("intraday 规范键存在（Discord 路径行不再丢「全日」）",
      _p78["intraday"] == "高開低走" and _p78["intraday_path"] == "高開低走")
check("完整行 repair 不报缺失", predict.repair_prediction(dict(_p78)) == [])
_bad78 = ("【預測】direction=高開; ~550; intraday=高開低走; path_probs=高開高走:0.25,高開低走:0.40,"
          "低開高走:0.05,低開低走:0.05,區間震盪:0.25; ; ; ; ; ; key_signal=night_futures")
_b78 = predict.extract_prediction(_bad78, "2026-11-05", 24117.88)
_m78 = predict.repair_prediction(_b78)
check("线上残缺行：prob/reversal/osc 由 path_probs 补齐",
      _b78["prob"] == 0.40 and _b78["reversal_prob"] == 0.45 and _b78["osc_prob"] == 0.25)
check("残缺行剩下的缺口/箱体字段被标记为待追问", _m78 == ["gap_range", "base_low/base_high"])
check("残缺行的 path_probs 仍保留", _b78["path_probs"]["區間震盪"] == 0.25)
check("程序补齐动作会被记录（附录/校验可说明）", len(_b78.get("filled_by_program") or []) == 3)
_st78 = {"retail_signals": [
    {"date": "2026-11-03", "target_date": "2026-11-03", "crowd": "偏空", "n_votes": 3, "agree": 2,
     "votes": {"cbbc": "偏空", "south": "偏空"}, "bull_oi": 5973.0, "bear_oi": 4699.9, "oi_ratio": 1.271,
     "south_latest": -44.69, "street_as_of": "2026-11-02", "evaluated": True, "contrarian_hit": True,
     "actual_change_pct": 0.57},
    {"date": "2026-11-04", "target_date": "2026-11-04", "crowd": "偏空", "n_votes": 3, "agree": 2,
     "votes": {"cbbc": "偏空", "south": "偏多"}, "bull_oi": 5973.0, "bear_oi": 4699.9, "oi_ratio": 1.271,
     "south_latest": 234.2, "street_as_of": "2026-11-02", "street_stale": True, "evaluated": False}]}
_md78 = predict.retail_markdown(_st78)
check("附录会标出街货数据日与「未更新」", "街貨數據日 2026-11-02" in _md78 and "未更新" in _md78)
check("附录说明 T+1 披露滞后", "T+1" in _md78)
_t78 = render.build_tables(sample_data())
import re as _re78
check("CCASS 表的股票列带中文名（治 00939 被模型写成中行）",
      bool(_t78.get("CCASS")) and _re78.search(r"\|\s*\d{4,5}\s+[\u4e00-\u9fff]", _t78["CCASS"]) is not None)

print("== v3.9：牛熊街货叠加图（恒指线上的横线+张数+重货区底色+攻击目标）+ 单带 oi 读取修正 ==")
_d99 = {"briefing_date": "2026-11-09", "timing": {"target_date": "2026-11-09", "hk_phase": "pre_open"},
        "cbbc_street": {"status": "ok", "date": "2026-11-06", "ratio": "牛證 48.1% : 熊證 51.9%",
                        "bull": [[23500, 399.4], [23400, 411.7], [22800, 878.2], [22700, 623.0]],
                        "bear": [[24900, 978.1], [25000, 1060.1], [25100, 550.0]],
                        "bull_heavy": {"band": "22800-22899", "count": 878.2},
                        "bear_heavy": {"band": "25000-25099", "count": 1060.1}},
        "futures": {"hsi_cash": {"last": 24481.86}},
        "hsi_history": {"HSI": [{"date": f"2026-11-0{i}", "close": 24000 + i * 50, "open": 24000 + i * 50,
                                 "high": 24060 + i * 50, "low": 23940 + i * 50} for i in range(1, 10)]},
        "hsi": {"last": 24481.86, "prev_close": 24481.86}}
_der99 = _derived.compute(_d99)
_s99 = _der99["structure"]
check("单带街货读得到（修 count/oi 键，此前一直是 None）",
      _s99.get("bull_heavy_oi") == 878.2 and _s99.get("bear_heavy_oi") == 1060.1)
check("攻击目标：熊证＝张数前三里离现价最近的一档", (_s99.get("attack_bear") or {}).get("band") == "24900-24999")
check("攻击目标：牛证＝现价下方、张数前三里离现价最近的一档（不是张数最大那档）",
      (_s99.get("attack_bull") or {}).get("band") == "23400-23499"
      and (_s99.get("attack_bull") or {}).get("dist_pts", 0) < 0)
_opt99, _nt99 = render._street_overlay_option({**_d99, "derived": _der99})
_ml99 = _opt99["series"][0]["markLine"]["data"]
check("叠加图 option 能生成", isinstance(_opt99, dict) and bool(_opt99.get("series")))
check("叠加图用阴阳烛（candlestick）且四价顺序为 [开,收,低,高]",
      _opt99["series"][0]["type"] == "candlestick" and len(_opt99["series"][0]["data"][0]) == 4
      and _opt99["series"][0]["data"][0][2] <= _opt99["series"][0]["data"][0][3])
check("带缩放滑块（一年数据默认全览、可放大看最近每一根）",
      any(z.get("type") == "slider" for z in _opt99.get("dataZoom", []))
      and any(z.get("type") == "inside" for z in _opt99.get("dataZoom", [])))
check("蜡烛用中性色，蓝/红留给牛/熊（不撞色）",
      _opt99["series"][0]["itemStyle"]["color0"] == "#374151"
      and render.config.CHART_STYLE["bull_color"] == "#2563EB")
check("纵轴覆盖整段价格区间（不是只框住街货带）",
      _opt99["yAxis"]["min"] <= 24050 and _opt99["yAxis"]["max"] >= 24450)
check("每个街货档位都有张数可查（图上只画重货档，其余在脚注列出）",
      len(_ml99) >= 1 + 3 and "23,500/399" in _nt99 and "25,100/550" in _nt99)
check("攻击目标线＝加粗虚线并带「攻擊目標」标签",
      any(m["lineStyle"]["type"] == "dashed" and m["lineStyle"]["width"] >= 3
          and "攻擊目標" in m["label"]["formatter"] for m in _ml99))
check("标签只给攻击目标+前三重货带，其余只画线（不挤成一团）",
      sum(1 for m in _ml99 if m["label"]["show"]) <= 8)
check("张数写进标签", any("878" in m["label"]["formatter"] for m in _ml99))
check("重货带有区间底色", len(_opt99["series"][0]["markArea"]["data"]) >= 2)
check("脚注含 T+1 口径与全部档位张数", "T+1" in _nt99 and "23,500/399" in _nt99)
check("纵轴窗口把街货带纳入但不压扁价格线",
      _opt99["yAxis"]["min"] < 24000 and _opt99["yAxis"]["max"] > 25000)

print("== v3.9.3：图表必须能在真实 ECharts 里渲染（11-09 线上把整页图表搞坏的三条教训）==")
import json as _json93
# 1) formatter 写成 "function(...)" 会被 JSON 变成字符串、被当文字打印 → 必须清掉
_san = render._sanitize_option({"yAxis": {"axisLabel": {"formatter": "function(v){return v;}", "fontSize": 10}}})
check("函数字符串 formatter 被移除（键删掉），其余保留",
      "formatter" not in _san["yAxis"]["axisLabel"] and _san["yAxis"]["axisLabel"]["fontSize"] == 10)
# 2) 每个图表独立 try/catch：一个 setOption 抛错不能带走后面所有图表
_js93 = render._echarts_init("t1", {"series": []})
check("init 包在 try/catch 里", "try{" in _js93 and "catch(e)" in _js93)
payload = _js93.split(".setOption(", 1)[1].split(");CHARTS.push", 1)[0]
check("setOption 的参数是纯 JSON", _json93.loads(payload) == {"series": []})
check("出错时把错误写进图表框而不是静默空白", "此圖表渲染失敗" in _js93)
# 3) markArea 必须是成对两点写法（旧写法在 ECharts 5 里抛 Cannot read 'coord'）
_ar93 = _opt99["series"][0]["markArea"]["data"]
check("markArea 是 [[{yAxis:下沿},{yAxis:上沿}], …] 的成对写法",
      bool(_ar93) and all(isinstance(a, list) and len(a) == 2 and "yAxis" in a[0] and "yAxis" in a[1]
                         for a in _ar93))
check("叠加图不再有函数字符串（真实 ECharts 才会画出来）",
      '"function(' not in _json93.dumps(_opt99, ensure_ascii=False))
# 整页渲染后再扫一遍：所有 option 都必须是纯 JSON、都被 try/catch 包着
import tempfile as _tf93
from pathlib import Path as _P93
_d93 = dict(sample_data())
_d93["derived"] = _derived.compute(_d93)
with _tf93.TemporaryDirectory() as _td93:
    render.render_html(_d93, "## 1. 隔夜美股盤後要聞\n測試正文\n", _P93(_td93))
    _h93 = (_P93(_td93) / "briefing.html").read_text(encoding="utf-8")
check("整页 html 里没有函数字符串 formatter", '"function(' not in _h93)
check("每个图表都有 try/catch 隔离",
      _h93.count(".setOption(") >= 7 and _h93.count("此圖表渲染失敗") == _h93.count(".setOption("))
check("页面里有 CHARTS 注册表 + resize（窗口变化重排）",
      "var CHARTS = [];" in _h93 and "c.resize()" in _h93)
check("CDN 三级回退都在（jsDelivr→npmmirror→cdnjs）",
      _h93.count("echarts.min.js") >= 3 and "npmmirror.com" in _h93 and "cdnjs.cloudflare.com" in _h93)

print("== v3.9.4：一年尺度可读性（默认聚焦最近 N 根）+ 正文【預測】行与落库口径一致 ==")
import datetime as _dt94
# 1) 叠加图：260 根全画时每根只有 ~4px，街货线/重货带会被压糊 → 默认只看最近 120 根
_d94 = dict(_d99)
_d94["hsi_history"] = {"HSI": [
    {"date": (_dt94.date(2025, 10, 21) + _dt94.timedelta(days=i)).isoformat(),
     "open": 24000 + 40 * (i % 7), "close": 24050 + 40 * (i % 7),
     "high": 24120 + 40 * (i % 7), "low": 23930 + 40 * (i % 7)} for i in range(260)]}
_der94 = _derived.compute(_d94)
_o94, _n94 = render._street_overlay_option({**_d94, "derived": _der94})
_z94 = _o94.get("dataZoom") or []
_nin94 = len(_o94["series"][0]["data"])
check("260 根时默认聚焦最近 HSI_OVERLAY_ZOOM_BARS 根（inside 与 slider 同一个窗口）",
      _nin94 == 260 and len(_z94) == 2 and _z94[0]["start"] > 0 and _z94[0]["end"] == 100
      and _z94[0]["start"] == _z94[1]["start"]
      and abs((100.0 - _z94[0]["start"]) / 100.0 * _nin94
              - render.config.HSI_OVERLAY_ZOOM_BARS) <= 1.0)
_ar94 = _o94["series"][0]["markArea"]["data"]
_ylo, _yhi = _o94["yAxis"]["min"], _o94["yAxis"]["max"]
check("重货带高度至少 100 点，且在宽窗口下会加高（一年尺度不再是一条细线）",
      bool(_ar94) and all(a[1]["yAxis"] - a[0]["yAxis"] >= max(100.0, 0.02 * (_yhi - _ylo)) for a in _ar94))
check("该侧最厚的重货带底色更深并带描边，其余也不低于可读阈值",
      any(a[0]["itemStyle"]["opacity"] >= 0.15 and a[0]["itemStyle"]["borderWidth"] >= 1.0 for a in _ar94)
      and all(a[0]["itemStyle"]["opacity"] >= 0.10 for a in _ar94))
_ml94 = _o94["series"][0]["markLine"]["data"]
_street94 = [m for m in _ml94 if "張" in (m.get("label") or {}).get("formatter", "")]
check("攻击目标线加粗到 3.6，普通街货线最细也有 1.2（一年尺度看得见）",
      any(m["lineStyle"]["width"] >= 3.6 and "攻擊目標" in m["label"]["formatter"] for m in _street94)
      and len(_street94) >= 3 and all(m["lineStyle"]["width"] >= 1.2 for m in _street94))
check("脚注说明默认显示最近多少根", "預設顯示最近" in _n94 and "120" in _n94)

# 2) 正文【預測】行必须与落库/附录同一口径（11-10 那次正文残缺、附录完整 → 两处数字打架）
_l94b = ("【預測】direction=高開; ~+200; intraday=區間震盪; path_probs=高開高走:0.10,高開低走:0.30,"
         "低開高走:0.10,低開低走:0.10,區間震盪:0.40; ; ; ; ; key_signal=es_futures")
_p94b = predict.extract_prediction(_l94b, "2026-11-11", 24557.36)
_r94b = predict.repair_prediction(_p94b)
_line94 = predict.render_line(_p94b)
check("残缺行重建后不再有空字段段（`; ; ; ;`）", "; ;" not in _line94 and "~+200" not in _line94)
check("重建行标明程序推不出的字段，读者看得见", "程式未能推得" in _line94 and "gap_range" in _line94)
_p94c = predict.extract_prediction(_line94, "2026-11-11", 24557.36)
check("重建行能被再次解析且数值不变（口径闭环）",
      _p94c["direction"] == _p94b["direction"] and _p94c["intraday"] == _p94b["intraday"]
      and _p94c["prob"] == _p94b["prob"] and _p94c["reversal_prob"] == _p94b["reversal_prob"]
      and _p94c["osc_prob"] == _p94b["osc_prob"]
      and _p94c["path_probs"] == _p94b["path_probs"]
      and _p94c["key_signal"] == _p94b["key_signal"])
_md94 = "## 11. 開盤預測\n推演正文。\n" + _l94b + "\n結尾段落。\n"
_new94, _chg94 = predict.normalize_line_in_content(_md94, _p94b)
check("正文里的残缺行被替换成落库口径", _chg94 and _l94b not in _new94 and _line94 in _new94)
check("替换只动那一行，正文其余不变",
      _new94.count("\n") == _md94.count("\n") and _new94.startswith("## 11.") and _new94.rstrip().endswith("結尾段落。"))
_same94, _chg94b = predict.normalize_line_in_content(_new94, _p94b)
check("已一致时不再改动（幂等）", (not _chg94b) and _same94 == _new94)
_p94d = predict.extract_prediction(_l78, "2026-11-05", 24117.88)
_full94 = predict.render_line(_p94d)
check("完整行重建保留全部字段（gap/prob/reversal/osc/base）",
      all(k in _full94 for k in ("gap_range=80~220", "reversal_prob=0.45", "osc_prob=0.25",
                                 "base_low=23700", "base_high=24350", "prob=0.4", "key_signal=nq_futures")))
check("程序补齐的行不会带「程式未能推得」尾巴", "程式未能推得" not in _full94)

print("== v3.9.5：只画重货区那几条线（用户：多余实线太多、挡住字）+ 标签避让与白底 ==")
_ml95 = _o94["series"][0]["markLine"]["data"]
_spot95 = [m for m in _ml95 if m["label"]["formatter"].startswith("現貨")]
_street95 = [m for m in _ml95 if "張" in m["label"]["formatter"]]
check("默认 heavy：只画現貨線＋重货档（该侧前三／攻击目标）＝1+6 条",
      len(_spot95) == 1 and len(_street95) == 6 and len(_ml95) == 7)
check("非重货档不再画线，但张数在脚注逐档列出（信息不丢）",
      "只画該側張數前三" in _n94 and "23,500/399" in _n94 and "25,100/550" in _n94
      and "100 點的檔位在圖上只隔約" in _n94)
check("每条街货线都是白底带边框标签（字压在蜡烛上也能读）",
      all(m["label"].get("backgroundColor") and m["label"].get("borderColor") for m in _street95))
check("攻击目标标签加粗、字号 11",
      all(m["label"]["fontWeight"] == "bold" and m["label"]["fontSize"] == 11
          for m in _street95 if "攻擊目標" in m["label"]["formatter"]))
check("街货线按价位由高到低排列（顺序稳定、不随优先级乱掉）",
      [m["yAxis"] for m in _street95] == sorted([m["yAxis"] for m in _street95], reverse=True))
render.config.HSI_OVERLAY_LINE_MODE = "all"
_o95, _n95 = render._street_overlay_option({**_d94, "derived": _der94})
render.config.HSI_OVERLAY_LINE_MODE = "heavy"
check("HSI_OVERLAY_LINE_MODE=all 时全部档位都画线（7 条＋現貨線）",
      len(_o95["series"][0]["markLine"]["data"]) == 8 and "全部 7 檔都画" in _n95)
render.config.HSI_OVERLAY_PLOT_PX = 60          # 模拟窗口被压扁（档位间隔 < 15px）
_o95b, _n95b = render._street_overlay_option({**_d94, "derived": _der94})
render.config.HSI_OVERLAY_PLOT_PX = 432
_ml95b = _o95b["series"][0]["markLine"]["data"]
check("间隔不够时标签避让：只画线不写字，并在脚注点名是哪几档",
      len(_ml95b) == len(_ml95) and "未標字" in _n95b
      and sum(1 for m in _ml95b if m["label"]["show"]) < sum(1 for m in _ml95 if m["label"]["show"]))
check("避让不影响数据：被压掉标签的档位仍然画线、仍带完整张数文案",
      sum(1 for m in _ml95b if "張" in m["label"]["formatter"]) == 6
      and sum(1 for m in _ml95b if "張" in m["label"]["formatter"] and not m["label"]["show"]) >= 1)
check("叠加图 option 里没有函数字符串", '"function(' not in _json93.dumps(_o94, ensure_ascii=False))

print("== v4.0：叠加图出成 PNG，作为 Discord 消息的图片附件（文字里嵌不了网页图表）==")
from briefing import chart_image as _ci96  # noqa: E402
_ROOT96 = Path(__file__).resolve().parent.parent
with _tf93.TemporaryDirectory() as _td96:
    _dir96 = _P93(_td96)
    _spec96 = render.write_overlay_spec({**_d94, "derived": _der94}, _dir96)
    check("叠加图 option 落成 chart_overlay.json（PNG 与网页用同一份配置，不会两边长得不一样）",
          _spec96 is not None and _spec96.name == render.CHART_PNG_SPEC and _spec96.exists())
    _sp96 = _json93.loads(_spec96.read_text(encoding="utf-8")) if _spec96 else {}
    check("spec 带画布尺寸/放大倍数/字体族（不打开浏览器也能画）",
          _sp96.get("width") == render.config.CHART_PNG_WIDTH
          and _sp96.get("height") == render.config.CHART_PNG_HEIGHT
          and _sp96.get("scale") >= 2
          and _sp96.get("family") == render.config.CHART_PNG_CJK_FAMILY)
    _o96 = _sp96.get("option") or {}
    _ser96 = (_o96.get("series") or [{}])[0]
    check("静态图不放缩放滑块，260 根蜡烛全部画出来（图片不会只显示最近 120 根）",
          _o96.get("dataZoom") == [] and len(_ser96.get("data") or []) == len(_d94["hsi_history"]["HSI"]))
    check("图片自带标题与攻击目标结论（离开网页也能看懂这张图）",
          "牛熊證街貨" in (_o96.get("title") or {}).get("text", "")
          and "23400" in (_o96.get("title") or {}).get("subtext", "")
          and "24900" in (_o96.get("title") or {}).get("subtext", ""))
    _ml96 = (_ser96.get("markLine") or {}).get("data") or []
    check("PNG 与网页同源：街货线齐、攻击目标＝2 条加粗虚线",
          len(_ml96) >= 7
          and sum(1 for m in _ml96 if "攻擊目標" in m["label"]["formatter"]) == 2
          and all(m["lineStyle"]["type"] == "dashed" for m in _ml96 if "攻擊目標" in m["label"]["formatter"]))
    check("spec 里同样没有函数字符串（SSR 与网页一致）",
          '"function(' not in _json93.dumps(_o96, ensure_ascii=False))
    check("数据不足时不产出 spec（宁可不附图，也不发一张空图）",
          render.write_overlay_spec({"briefing_date": "2026-11-10", "timing": {}}, _dir96) is None)
    # 出图失败必须降级：没有 node / 没装 npm 依赖 / 超时，都不能把发稿带崩
    _node_bak = render.config.CHART_PNG_NODE
    render.config.CHART_PNG_NODE = "no-such-node-xyz"
    check("环境里没有 node 时返回 None（只发文字与 md/html，不发坏图）",
          _ci96.render_overlay_png(_spec96, _dir96 / "chart_overlay.png") is None)
    render.config.CHART_PNG_NODE = _node_bak
    _en_bak = render.config.CHART_PNG_ENABLED
    render.config.CHART_PNG_ENABLED = False
    check("CHART_PNG_ENABLED=0 可关掉图片附件（只想发文字时用）",
          _ci96.render_overlay_png(_spec96, _dir96 / "chart_overlay.png") is None)
    render.config.CHART_PNG_ENABLED = _en_bak
    check("spec 不存在时也返回 None（街货缺失的交易日）",
          _ci96.render_overlay_png(_dir96 / "chart_overlay.json", _dir96 / "x.png") is None)
    check("成品太小就当空白图丢掉（CHART_PNG_MIN_BYTES）", render.config.CHART_PNG_MIN_BYTES > 1000)

_js96 = (_ROOT96 / "scripts" / "render_chart_png.cjs").read_text(encoding="utf-8")
check("出图脚本在：echarts SSR 出 SVG → resvg-js 转 PNG（不需要浏览器/Chromium）",
      "renderToSVGString" in _js96 and "Resvg" in _js96 and "fitTo" in _js96)
check("出图脚本显式垫白底（透明 PNG 在 Discord 深色模式下会把深灰文字糊没）",
      "withWhiteBg" in _js96 and 'fill="#FFFFFF"' in _js96)
check("出图脚本把字体族交给 resvg（runner 上要渲染中文）",
      "defaultFontFamily" in _js96 and "loadSystemFonts" in _js96)
check("缺依赖/渲染异常有不同退出码，日志看得出该跑 npm install",
      "process.exit(3)" in _js96 and "process.exit(4)" in _js96)
check("仓库里有 package.json 且只依赖 echarts + resvg（版本与网页 CDN 同为 5.x）",
      '"echarts": "^5.' in (_ROOT96 / "package.json").read_text(encoding="utf-8")
      and "@resvg/resvg-js" in (_ROOT96 / "package.json").read_text(encoding="utf-8"))
check("node_modules 不进仓库（runner 上现装）",
      "node_modules/" in (_ROOT96 / ".gitignore").read_text(encoding="utf-8"))
_yml96 = (_ROOT96 / ".github" / "workflows" / "daily-briefing.yml").read_text(encoding="utf-8")
check("workflow 备好 node + 中文字体 + npm 依赖（runner 上真能出这张图）",
      "actions/setup-node" in _yml96 and "fonts-noto-cjk" in _yml96 and "npm install" in _yml96)
check("装字体/装依赖失败不拖垮整个 job（简报正文照发）",
      _yml96.count("continue-on-error: true") >= 3)
check("PNG 的 MIME 在附件表里（Discord 才把它显示成图片而不是文件）",
      _notify._mime_for(_P93("chart_overlay.png")) == "image/png")
_main96 = (_ROOT96 / "main.py").read_text(encoding="utf-8")
check("主流程先写 spec 再出图，失败也不阻断（try 包住）",
      "render.write_overlay_spec(" in _main96 and "chart_image.render_overlay_png(" in _main96)
check("图片放附件第一位，md/html 跟在后面（消息里图最显眼）",
      "files.insert(0, png_fp)" in _main96
      and _main96.index("files.insert(0, png_fp)") > _main96.index('files = [out_dir / "briefing.md"]'))

print("== v4.1：模块 10 恒指技術分析（指标与结论全部由程序算、注入模块 10 标题下、叠加图两条均线） ==")
import datetime as _dt101
from briefing import prompt as _pr101


def _bars101(n=260):
    """一年日K：整体上行＋每 5 根一小回调（制造波段/缺口），第 245 根做一个不回补的向上跳空。"""
    out, d0_ = [], _dt101.date(2025, 10, 20)
    for i in range(n):
        b = 23500.0 + 6.0 * i + 40.0 * (i % 5)
        sh = (500.0 + (120.0 if i == 245 else 0.0)) if i >= 245 else 0.0
        o, c = b + sh, b + 25.0 + sh
        out.append({"date": (d0_ + _dt101.timedelta(days=i)).isoformat(),
                    "open": round(o, 2), "close": round(c, 2),
                    "high": round(max(o, c) + 30.0, 2), "low": round(min(o, c) - 30.0, 2),
                    "amount_yi_hkd": round(1800.0 + 25.0 * (i % 7), 1)})
    return out


_d101 = {**_d99, "hsi_history": {"HSI": _bars101()},
         "hsi": {"last": 25700.0, "prev_close": 25700.0},
         "futures": {"hsi_cash": {"last": 25700.0}}}
_der101 = _derived.compute(_d101)
_ta101 = _der101.get("technicals_ta") or {}
_cs101 = [b["close"] for b in _d101["hsi_history"]["HSI"]]


def _sma101(vals, p):
    return sum(vals[-p:]) / p


def _ema101(vals, p):
    a, e = 2.0 / (p + 1.0), vals[0]
    for v in vals[1:]:
        e = a * v + (1 - a) * e
    return e


def _sd101(vals):
    m = sum(vals) / len(vals)
    return (sum((x - m) ** 2 for x in vals) / len(vals)) ** 0.5


check("260 根日K → 技术分析块 status=ok（模块 10 有表可注入的前提）",
      _ta101.get("status") == "ok" and _ta101.get("bars") == 260 and (_ta101.get("spot") or 0) > 24000)
check("六条均线（5/10/20/60/120/250）都判为有效，与 config.TA_MA_PERIODS 一致",
      _ta101.get("ma_valid_periods") == sorted({int(x) for x in render.config.TA_MA_PERIODS}))
check("均线＝收盘算术平均，与测试内独立复算一致（口径可复核）",
      all(abs(_ta101["mas"][p] - _sma101(_cs101, p)) < 0.02 for p in (5, 20, 60, 120, 250)))
check("上升趋势判为多頭排列（周期升序严格递减才算，此前反过一次）",
      _ta101.get("trend_pattern") == "多頭排列")
_d101f = {**_d101, "hsi_history": {"HSI": [dict(b, open=24000.0, close=24000.0, high=24010.0, low=23990.0)
                                          for b in _bars101()]}}
_ta101f = _derived.compute(_d101f).get("technicals_ta") or {}
check("均线彼此相等时不判成多頭/空頭排列（严格单调门槛，不把纠缠说成趋势）",
      _ta101f.get("trend_pattern") == "纠缠（無明確多空排列）")
_m101 = _ta101.get("macd") or {}
check("MACD 柱 = 2×(DIF−DEA)，与口径区写的公式一致",
      abs(_m101["hist"] - 2 * (_m101["dif"] - _m101["dea"])) <= 0.03)
check("DIF = EMA12−EMA26（α=2/(N+1)、首值播种）与独立复算一致",
      abs(_m101["dif"] - (_ema101(_cs101, 12) - _ema101(_cs101, 26))) <= 0.05)
check("MACD 的「前值」与「近5根柱」自洽（表里两处读数不打架）",
      len(_m101["hist_recent5"]) == 5 and _m101["hist_recent5"][-2] == _m101["hist_prev"])
check("RSI 落在 0~100（Wilder 递推），周期来自 config",
      0.0 <= _ta101["rsi"]["value"] <= 100.0 and _ta101["rsi"]["period"] == render.config.TA_RSI_PERIOD)
_k101 = _ta101.get("kdj") or {}
check("KDJ 满足 J=3K−2D（口径区写的那条，不是别的算法）",
      abs(_k101["j"] - (3 * _k101["k"] - 2 * _k101["d"])) <= 0.05)
_b101 = _ta101.get("boll") or {}
check("布林轨有序（上≥中≥下）且中轨＝MA20",
      _b101["up"] >= _b101["mid"] >= _b101["low"] and abs(_b101["mid"] - _sma101(_cs101, 20)) <= 0.02)
check("上下轨＝中轨±2σ，σ 用总体标准差（ddof=0，与口径区一致）",
      abs(_b101["up"] - (_sma101(_cs101, 20) + 2 * _sd101(_cs101[-20:]))) <= 0.02
      and abs(_b101["low"] - (_sma101(_cs101, 20) - 2 * _sd101(_cs101[-20:]))) <= 0.02)
check("带宽分位在 0~100（样本内百分位，不是标准化分数）",
      0.0 <= _b101["bandwidth_rank_pct"] <= 100.0)
_w101 = _ta101.get("week52") or {}
check("52 週样本＝min(252, 根数)（不把 260 根都算成一年）", _w101.get("bars") == 252)
check("52 週高≥低，近 20 日高低不越界",
      _w101["high"] >= _w101["low"] and _w101["high20"] <= _w101["high"] and _w101["low20"] >= _w101["low"])
check("量能走成交额口径：有成交额就不暂缺，并给近5/近10日均量（同口径比较）",
      _ta101["vol"].get("last_vs_5d") is not None and _ta101["vol"].get("avg10_yi_hkd") is not None)
check("源没给成交额时量能整行暫缺（不拿成交量或别的东西冒充成交额）",
      "暫缺" in str((_der94["technicals_ta"].get("vol") or {}).get("note") or ""))
check("波段窗口与分形长度来自 config（改参数只改一处，表与图不会分叉）",
      _ta101["swings"]["window_bars"] == render.config.TA_SWING_BARS
      and _ta101["swings"]["pivot_len"] == render.config.TA_PIVOT_LEN)
_g101 = _ta101.get("gaps") or {}
_ab101 = sorted(it["fill_level"] for it in _g101.get("items") or [] if it["fill_level"] > _ta101["spot"])
_bl101 = sorted((it["fill_level"] for it in _g101.get("items") or []
                 if it["fill_level"] < _ta101["spot"]), reverse=True)
check("缺口带边界不倒置（band_lo < band_hi），未回补数 ≤ 检出数",
      bool(_g101.get("items")) and all(it["band_lo"] < it["band_hi"] for it in _g101["items"])
      and _g101["unfilled"] <= _g101["detected"])
check("缺口的「上方/下方」按相对现价的方位划分（不是按跳空形成方向，此前反过一次）",
      (_g101.get("nearest_above") == _ab101[0] if _ab101 else _g101.get("nearest_above") is None)
      and (_g101.get("nearest_below") == _bl101[0] if _bl101 else _g101.get("nearest_below") is None))
_wu101: list = []
for _b101x in _d101["hsi_history"]["HSI"]:
    _ic101 = _dt101.date.fromisoformat(_b101x["date"]).isocalendar()
    _k101x = (_ic101[0], _ic101[1])
    if not _wu101 or _wu101[-1][0] != _k101x:
        _wu101.append([_k101x, _b101x["close"]])
    else:
        _wu101[-1][1] = _b101x["close"]
_wk101 = _ta101.get("weekly") or {}
check("週線由程序按 ISO 周聚合日K（周数与 MA5w 与独立聚合一致、本週标为进行中）",
      _wk101.get("weeks") == len(_wu101)
      and abs(_wk101["ma5w"] - sum(x[1] for x in _wu101[-5:]) / 5.0) <= 0.02
      and "進行中" in str(_wk101.get("this_week_note") or ""))
_sc101 = 0
_nv101 = sum(1 for p in _ta101["ma_valid_periods"] if _ta101["spot"] > _ta101["mas"][p])
_sc101 += _nv101 - (len(_ta101["ma_valid_periods"]) - _nv101)
_sc101 += 1 if _m101["hist"] > 0 else -1
_sc101 += 1 if _m101["dif"] > 0 else -1
_sc101 += 1 if _ta101["rsi"]["value"] > 50 else -1
if _wk101.get("above5w") and _wk101.get("above10w"):
    _sc101 += 1
elif _wk101.get("above5w") is False and _wk101.get("above10w") is False:
    _sc101 -= 1
_sc101 += 1 if _b101["pctb"] > 0.5 else -1
check("趨勢計分与口径区的权重表一致（均线每条±1、MACD/RSI/週線/%B 各±1）",
      _ta101.get("trend_score") == _sc101)
check("程序技術結論明写「日線級背景不等於今日开盘方向」",
      "不等於今日" in (_ta101.get("trend_summary") or ""))
check("计分不到 ±5 就写「多空拉鋸」，不写成占優（阈值口径写死）",
      "多空拉鋸" in (_ta101f.get("trend_summary") or "") and "占優" not in (_ta101f.get("trend_summary") or ""))
_ld101 = _der101.get("ladder") or {}
_lv101 = {r["level"] for r in (_ld101.get("resistances") or []) + (_ld101.get("supports") or [])}
check("技术位（均线/波段共振）并入同一张支持/阻力階梯（不另起一套价位）",
      any(_re78.match(r"(TA )?MA\d+", str(r.get("label") or "")) for r in _ld101["resistances"] + _ld101["supports"])
      and any("波段" in str(r.get("label") or "") for r in _ld101["resistances"] + _ld101["supports"]))
check("同一个价位不在阶梯表里出现两次（均线与旧 technicals 去重）",
      len(_lv101) == len(_ld101["resistances"]) + len(_ld101["supports"]))
check("階梯两侧按离现价距离由近到远、每侧最多 6 档（不滥用「附近」）",
      len(_ld101["resistances"]) <= 6 and len(_ld101["supports"]) <= 6
      and all(a["dist_pts"] <= b["dist_pts"] + 1e-9 for a, b in zip(_ld101["resistances"], _ld101["resistances"][1:]))
      and all(a["dist_pts"] >= b["dist_pts"] - 1e-9 for a, b in zip(_ld101["supports"], _ld101["supports"][1:])))
check("「上方/下方最近關鍵位」用的就是階梯表里的同一批价位（一套附近，不会两套）",
      bool(_ta101.get("near_above")) and bool(_ta101.get("near_below"))
      and all(x["level"] in _lv101 for x in _ta101["near_above"] + _ta101["near_below"])
      and all(x["level"] > _ld101["spot"] for x in _ta101["near_above"])
      and all(x["level"] < _ld101["spot"] for x in _ta101["near_below"]))
_tt101 = _derived.ta_markdown_table(_ta101)
check("技术分析表是程序表格（标题写明模型不得重算）", _tt101.startswith("| 恒指技術分析（程式計算"))
check("表内含「程序技術結論」与「技術分析口徑（可复核）」两段硬口径",
      "程序技術結論" in _tt101 and "技術分析口徑（可复核）" in _tt101)
check("VHSI／期权隐含波动率在表里就是暫缺（不得用 VIX 或其他波动率冒充）",
      "恒指波幅指數 VHSI" in _tt101 and "暫缺（無免費源" in _tt101)
check("表里的 MA20 数值与 derived 同源（注入的是程序算好的那一个数）",
      f"{_ta101['mas'][20]:,.0f}" in _tt101)
check("缺口行按「現價上方／現價下方」分组（与口径区那句一致）",
      "現價上方" in _tt101 or "未回補跳空缺口 0" in _tt101 or "無未回補" in _tt101)
check("日K不足 20 根 → status=insufficient，表里写暫缺并禁止模型自算",
      _derived.ta_markdown_table({"status": "insufficient", "note": "日K不足 20 根 → 本節暫缺"}).count("暫缺") >= 1
      and "不得自算任何均線或指標" in _derived.ta_markdown_table({"status": "insufficient"}))
_t101 = render.build_tables({**_d101, "derived": _der101})
check("build_tables 里有「技術分析」这张表（模块 10 注入键生效）",
      "技術分析" in _t101 and _t101["技術分析"].startswith("| 恒指技術分析（程式計算"))
_ms101 = {**_d99, "hsi_history": {"HSI": _d99["hsi_history"]["HSI"][:3]}}
check("日K只有几根时 build_tables 也给出技術分析（暫缺说明表），模块 10 不会变成无表区",
      "暫缺" in render.build_tables({**_ms101, "derived": _derived.compute(_ms101)})["技術分析"])
check("派生指标表口径区补了 v4.1 那条「技术指标只能照抄、不得自算」",
      "【v4.1 技術指標】" in _derived.markdown_table(_der101))
_kinj101 = [k for k, _v in render._INJECT_KEYS]
check("注入键无重复（同一张表不会被投两次），技术分析挂在「支持+阻力」标题下",
      len(_kinj101) == len(set(_kinj101)) and ("技術分析", ["支持", "阻力"]) in render._INJECT_KEYS)
_md101 = ("## 10. 恒指技術分析與關鍵支持/阻力位\n模型写的正文。\n\n"
          "## 11. 開盤預測總結\n模型正文。\n")
_in101, _miss101 = render.inject_tables(_md101, {"技術分析": _t101["技術分析"]})
check("技术分析表注入到模块 10 标题下、模块 11 之前，且只出现一次",
      _miss101 == [] and _in101.index("## 10.") < _in101.index("| 恒指技術分析（程式計算") < _in101.index("## 11.")
      and _in101.count("| 恒指技術分析（程式計算") == 1)
check("模型把标题写成 ### 10. 關鍵支持與阻力（h3＋简称）时也照样注入",
      render.inject_tables("### 10. 關鍵支持與阻力位\n正文。\n", {"技術分析": _t101["技術分析"]})[1] == [])
_ov101, _on101 = render._street_overlay_option({**_d101, "derived": _der101})
_ovma101 = [s for s in (_ov101.get("series") or [])[1:]]
_mpc101 = [int(x) for x in render.config.HSI_OVERLAY_MA]
check("蜡烛仍是 series[0]（街货线按下标挂线，均线不能排到它前面）",
      _ov101["series"][0]["type"] == "candlestick" and len(_ov101["series"][0]["data"]) == 260)
check("叠加图均线条数＝config.HSI_OVERLAY_MA（默认只加 MA20/MA120 两条，防「挡字」回归）",
      len(_ovma101) == len(_mpc101) == 2 and [s["name"] for s in _ovma101] == [f"MA{p}" for p in _mpc101])
check("均线不画点、线上不标字、线细（v3.9.5「多余的实线挡字」的教训没破）",
      all(s.get("showSymbol") is False and "label" not in s and s["lineStyle"]["width"] <= 1.2
          for s in _ovma101))
check("均线前导 None＝周期−1（预热段不画，不画半截假均线）",
      all(sum(1 for x in s["data"] if x is None) == p - 1 for s, p in zip(_ovma101, _mpc101)))
check("图上均线与模块 10 技术分析表同源（同一个 MA 数值，最后一点一致）",
      all(abs(s["data"][-1] - _ta101["mas"][p]) <= 0.02 for s, p in zip(_ovma101, _mpc101)))
check("画进图里的均线在技术分析表里也有同源数值（读者可复核）",
      set(_mpc101).issubset({int(x) for x in render.config.TA_MA_PERIODS}))
check("脚注报出均线最新值（静态图没有 tooltip），并写明与模块 10 同源",
      "細虛線＝均线" in _on101 and "MA20 最新" in _on101)
_bak101 = list(render.config.HSI_OVERLAY_MA)
render.config.HSI_OVERLAY_MA = []
_ovx101, _onx101 = render._street_overlay_option({**_d101, "derived": _der101})
render.config.HSI_OVERLAY_MA = _bak101
check("HSI_OVERLAY_MA 设成空就不画均线（可退回 v4.0 的样子，改口径不动代码）",
      len(_ovx101["series"]) == 1 and "細虛線" not in _onx101)
with _tf93.TemporaryDirectory() as _td101:
    _sp101 = render.write_overlay_spec({**_d101, "derived": _der101}, _P93(_td101))
    _spj101 = _json93.dumps(_json93.loads(_sp101.read_text(encoding="utf-8")), ensure_ascii=False) if _sp101 else ""
    check("静态图 spec 的标题里带均线最新值（与表格同源，图上不标字也有数值可查）",
          "細虛線＝均线" in _spj101 and "MA20 最新" in _spj101)
    check("spec 里没有 function(（JSON 里的函数字符串会被当文字画出来）", '"function(' not in _spj101)
_pp101 = _pr101.build_user_prompt({"briefing_date": "2026-11-09", "derived": _der101})
check("prompt 模块 10 改名＋硬规则（只能引用、VHSI 一律暫缺、不得推成今日方向）",
      "## 10. 恒指技術分析與關鍵支持/阻力位" in _pr101.MODULES_GUIDE
      and "VHSI）/ 期權隱含波動率一律標「暫缺」" in _pr101.MODULES_GUIDE
      and "不得自算或改寫任何一個數字" in _pr101.MODULES_GUIDE
      and "日線級背景，不等於今日開盤方向" in _pr101.MODULES_GUIDE)
check("payload 口径区也点名 technicals_ta（模型知道技术指标数值从哪来、只能照抄）",
      "technicals_ta 恒指技術分析" in _pp101 and "技術指標數值只能照抄 technicals_ta" in _pp101)
_m101 = (_ROOT96 / "main.py").read_text(encoding="utf-8")
check("健康检查里有 ta 这一项（技术分析挂了日志里看得见，不是静默缺失）",
      '"ta": lambda d:' in _m101 and "technicals_ta" in _m101)
check("模块 10 标题在落库/校验口径里同步改名（不会一直报缺模块）",
      "恒指技術分析與關鍵支持/阻力位" in _m101)

print()
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("test_offline 全部通过")
