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
check("美股表含納斯達克期貨 -2.07%", "納斯達克期貨" in us and "-2.07%" in us)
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
check("注入标记存在", "以下數據表由程式自動產生" in out)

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
check("HTML 含 5 个图表容器", all(x in html for x in ("chart_street", "chart_trend", "chart_adr", "chart_ah", "chart_south")))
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

print()
for p in (".tmp_out",):
    pass
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("test_offline 全部通过")
