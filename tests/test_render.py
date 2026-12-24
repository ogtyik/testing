# -*- coding: utf-8 -*-
"""渲染层单元测试：_md_to_html（手写 Markdown→HTML）与 _strip_reasoning（推理链截断）。

这两个纯函数改动最频繁、最易回归（尤其 code block 内 ** 不应被转成 <strong>）。
运行：python tests/test_render.py（无第三方依赖）
"""
import json
import sys
from pathlib import Path

try:  # Windows 控制台默认 GBK，✓/中文会抛 UnicodeEncodeError
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from briefing import notify, render  # noqa: E402

FAILED = 0


def check(name, cond):
    global FAILED
    if cond:
        print(f"  ✓ {name}")
    else:
        FAILED += 1
        print(f"  ✗ {name}")


print("== _strip_reasoning（附件去推理链）==")
md = "# 每日港股盤前簡報（2026-10-22）\n\n正文第一段\n\n## 1. 隔夜美股盤後分析\n內容\n\n---\n\n<details><summary>模型思考過程（推理鏈，可展開）</summary>\n\n```\n推理鏈內容\n```\n\n</details>\n"
out = notify._strip_reasoning(md)
check("不含 <details>", "<details>" not in out)
check("不含推理链正文", "推理鏈內容" not in out)
check("正文完整保留", "正文第一段" in out and "隔夜美股盤後分析" in out)
check("无 details 的输入原样返回", notify._strip_reasoning("純正文無推理鏈") == "純正文無推理鏈")

print("== _md_to_html（表格+列表+加粗+code block 内 ** 不转换）==")
md2 = """## 1. 隔夜美股盤後分析

| 指數 | 收盤 | 漲跌 |
| --- | --- | --- |
| 道瓊斯 | 42,100 | +0.05% |
| 納斯達克 | 18,500 | +1.11% |

- 科技板塊領漲
- 金融板塊平穩

重點股：**蘋果** +0.8%、**輝達** +2.3%。

程式碼示例：

```
if x ** 2 > 10:   # ** 不應變成 <strong>
    print("ok")
```

結尾段落。"""
html = render._md_to_html(md2)
check("h2 正确闭合", "<h2>1. 隔夜美股盤後分析</h2>" in html)
check("表格生成", "<table>" in html and "<th>指數</th>" in html and "</tbody></table>" in html)
check("表格行数（1 表头 + 2 数据）", html.count("<tr>") == 3)

print("== _md_to_html（表格单元格内行内语法转换）==")
md3 = """| 股票 | 折溢價 | 數據來源 |
| --- | --- | --- |
| **騰訊 (0700)** | **+0.28% (溢價)** | `adr.rows[0].discount_pct` |
| 阿里 (9988) | -1.29% | 普通文本 |"""
html3 = render._md_to_html(md3)
check("td 内加粗转换", "<td><strong>騰訊 (0700)</strong></td>" in html3)
check("td 内加粗+括号转换", "<td><strong>+0.28% (溢價)</strong></td>" in html3)
check("td 内行内代码转换", "<td><code>adr.rows[0].discount_pct</code></td>" in html3)
check("td 内无裸 ** 残留", "**" not in html3)
check("td 内无裸反引号残留", "`" not in html3)

check("列表生成", "<ul>" in html and "<li>科技板塊領漲</li>" in html and "</ul>" in html)
check("加粗转换", "<strong>蘋果</strong>" in html and "<strong>輝達</strong>" in html)
check("code block 生成", "<pre><code>" in html and "</code></pre>" in html)
check("code block 内 ** 未被转换", "if x ** 2 &gt; 10" in html or "if x ** 2 > 10" in html)
check("code block 内无 <strong>", "<strong>2</strong>" not in html)
check("正文段落", "<p>重點股：<strong>蘋果</strong>" in html)
check("html 标签数量平衡（粗略）", html.count("<table>") == html.count("</table>")
      and html.count("<ul>") == html.count("</ul>")
      and html.count("<pre><code>") == html.count("</code></pre>"))

print("== v3.9.1：非盘前窗「今日」定向替换（模型不遵守也纠正）==")
_c91 = ("## 11. 開盤預測總結\n今日開盤方向為低開；港股今日焦點在熊證重貨帶；今日重點觀察清單如下。"
        "今日已收市，恒指跌 1.3%。\n")
_o91 = render._relabel_today(_c91, {"is_pre_open": False, "hk_phase": "post_close",
                                    "target_date": "2026-11-10"})
check("今日開盤 → 下一交易日開盤", "下一交易日開盤方向" in _o91)
check("今日焦點 → 下一交易日焦點", "下一交易日焦點" in _o91)
check("今日重點觀察 → 下一交易日重點觀察", "下一交易日重點觀察清單" in _o91)
check("「今日已收市」这类指采集日的正确说法保留", "今日已收市" in _o91)
check("盘前窗不改（今日就是目标交易日）",
      render._relabel_today(_c91, {"is_pre_open": True, "hk_phase": "pre_open"}) == _c91)

print("== v4.9：深色終端風（_dark_chart／表格數字上色／render_html）==")
# _dark_chart：語義色保留、chrome 轉深、陰陽燭換美股版口徑
_dopt = {"tooltip": {"trigger": "axis"},
         "legend": {"data": ["牛證街貨", "熊證街貨"], "top": 0},
         "xAxis": {"type": "category", "splitLine": {"lineStyle": {"color": "#EEEEEE"}}},
         "yAxis": {"type": "value", "splitLine": {"lineStyle": {"color": "#111827"}}},
         "series": [{"name": "K", "type": "candlestick",
                     "itemStyle": {"color": "#FFFFFF", "color0": "#374151",
                                   "borderColor": "#374151", "borderColor0": "#374151"},
                     "markLine": {"data": [{"lineStyle": {"color": "#111827"},
                                            "label": {"backgroundColor": "rgba(255,255,255,0.85)"}}]}},
                    {"name": "牛證街貨", "type": "bar", "itemStyle": {"color": "#2563EB"}}],
         "dataZoom": [{"type": "slider", "height": 16}]}
_d = render._dark_chart(_dopt)
check("背景透明", _d.get("backgroundColor") == "transparent")
check("網格線 #EEEEEE → #21262D", _d["xAxis"]["splitLine"]["lineStyle"]["color"] == "#21262D")
check("現貨線 #111827 → 亮色", _d["yAxis"]["splitLine"]["lineStyle"]["color"] == "#E6EDF3")
check("tooltip 深底", _d["tooltip"]["backgroundColor"] == "#1C2128" and _d["tooltip"]["borderColor"] == "#30363D")
check("圖例文字色注入", _d["legend"]["textStyle"]["color"] == "#9DA7B3")
check("牛證藍保留（語義色唔改）", _d["series"][1]["itemStyle"]["color"] == "#2563EB")
check("陰陽燭 → 用戶指定口徑（陽橘黃／陰灰，2026-12-09）",
      _d["series"][0]["itemStyle"] == {"color": "#E3B341", "color0": "#9AA4B2",
                                       "borderColor": "#E3B341", "borderColor0": "#9AA4B2"})
check("markLine 标签保留淺底（語義色文字在深底上達唔到 AA，淺底＋語義色先讀得）",
      _d["series"][0]["markLine"]["data"][0]["label"]["backgroundColor"] == "rgba(230,237,243,0.92)")
check("dataZoom 滑块深色＋琥珀", _d["dataZoom"][0]["fillerColor"] == "rgba(227,179,65,0.12)"
      and _d["dataZoom"][0]["handleStyle"]["color"] == "#E3B341")
# 已明確設定嘅顏色唔比深色預設覆蓋
_d2 = render._dark_chart({"xAxis": {"axisLabel": {"color": "#FF0000"}}})
check("明確設定嘅 axisLabel 色不被覆蓋", _d2["xAxis"]["axisLabel"]["color"] == "#FF0000")
# _md_to_html：整格純帶符號數字先上色；表格包横向滾動容器
_md4 = ("| 板塊 | 漲跌 | 備注 |\n| --- | --- | --- |\n"
        "| 科技 | +0.05% | 領漲 |\n| 金融 | -1.29% | 回落 |\n"
        "| 能源 | 暫缺 | +98.3億 |")
_h4 = render._md_to_html(_md4)
check("正數格 num-up", '<td class="num-up">+0.05%</td>' in _h4)
check("負數格 num-down", '<td class="num-down">-1.29%</td>' in _h4)
check("非純數字格不上色", "<td>暫缺</td>" in _h4 and "<td>+98.3億</td>" in _h4)
check("表格包 tbl-wrap", '<div class="tbl-wrap"><table>' in _h4 and "</tbody></table></div>" in _h4)
# render_html 冒煙：最小 data 都出深色頁（唔會因缺欄位而崩）
import tempfile
from pathlib import Path as _P
with tempfile.TemporaryDirectory() as _td:
    render.render_html({"briefing_date": "2026-12-08", "timing": {"hk_phase": "pre_open"}},
                       "## 1. 測試模組\n\n測試內容。", _P(_td))
    _html = (_P(_td) / "briefing.html").read_text(encoding="utf-8")
    check("深色變數在場", "--bg:#0D1117" in _html and "--accent:#E3B341" in _html)
    check("頁眉印章／徽章在場", "晨報" in _html and "mode-badge" in _html)
    check("圖表佔位 id 在場", 'id="chart_street"' in _html)
    check("淺色主題殘留已清", "#F9FAFB" not in _html)

print("== v5.1：期權基線／多因子面板／底部頂部警示／裂口白带 ==")
from briefing import history as _hist51  # noqa: E402
_od = _hist51.hsioption_history()
check("期權日度匯總加载（PCR/IV）", len(_od) > 100 and _od[-1].get("pcr_oi") is not None
      and _od[-1].get("iv") is not None)
_pan = _hist51.panel_history()
check("多因子面板加载（skew/z/牛證/PCR）", len(_pan) > 100
      and "z_skew" in next(iter(_pan.values())) and "z_bull_share" in next(iter(_pan.values())))
_sig = _hist51.warning_signals({})
check("警示結構（bottom/top/state/coverage）",
      set(_sig) >= {"bottom", "top", "state", "coverage"} and isinstance(_sig["bottom"], list)
      and isinstance(_sig["top"], list))
_z51 = _hist51.rolling_z(list(range(40)))
check("rolling_z 未滿窗 None、滿窗出數", _z51[10] is None and _z51[35] is not None)
_sb20 = _hist51.southbound_20d({})
check("南向20日累計可算", _sb20 is None or abs(_sb20) > 1)
# 裂口白带：overlay option 的 markArea 应含「未補裂口」标签带（v5.0 快照数据）
import gzip  # noqa: E402
_snap = Path(__file__).resolve().parent / "fixtures" / "briefing_2026-12-08_data_full.json.gz"
if _snap.exists():
    _d51 = json.loads(gzip.open(_snap, "rt", encoding="utf-8").read())
    _ov51, _note51 = render._street_overlay_option(_d51)
    # v5.8：裂口帶搬咗去獨立系列（series[1]）→ 掃全部系列嘅 markArea
    _ar51 = [a for s in ((_ov51 or {}).get("series") or [])
             for a in ((s.get("markArea") or {}).get("data") or [])]
    check("裂口以横向白带标出（markArea 含未補裂口）",
          any("未補裂口" in str((a[0] or {}).get("label", {}).get("formatter", "")) for a in _ar51))
    check("v5.8：裂口帶係獨立系列（checkbox 可開關）",
          len((_ov51 or {}).get("series") or []) >= 2
          and (_ov51 or {}).get("series")[1].get("name") == "未補裂口")
    _mp51 = ((_ov51 or {}).get("series", [{}])[0].get("markPoint") or {}).get("data") or []
    check("v5.2：警示 pins 已移出疊加圖", not _mp51)
    check("v5.2：疊加圖脚註收回單句（警示句搬去期權圖）", "底部/頂部警示標記" not in _note51)
    _opt51, _onote51 = render._opt_year_option(_d51)
    _omp51 = ((_opt51 or {}).get("series", [{}])[0].get("markPoint") or {}).get("data") or []
    check("v5.2：警示 pins 在期權圖 markPoint",
          any((a.get("label") or {}).get("formatter") in ("底", "頂") for a in _omp51))
    check("期權圖脚注含警示口徑句", "底部/頂部警示 pin" in _onote51)
else:
    print("  （快照不在，跳過裂口/警示檢查）")

print("== v5.3：LLM 雙通道＋AI 罷工 placeholder ==")
import re as _re53  # noqa: E402
from briefing import config as _cfg53, llm as _llm53, prompt as _pr53  # noqa: E402
_g, _n = _cfg53.GROQ_API_KEY, _cfg53.NVIDIA_API_KEY
try:
    _cfg53.GROQ_API_KEY, _cfg53.NVIDIA_API_KEY = "g", "n"
    check("通道順序 NVIDIA→groq（v5.7：nvidia 主、groq 備）",
          [p["name"] for p in _llm53._providers()] == ["nvidia", "groq"])
    check("groq 通道帶 max_chars 上限",
          _llm53._providers()[1].get("max_chars") == _cfg53.GROQ_MAX_PROMPT_CHARS)
    _cfg53.GROQ_API_KEY = ""
    check("Groq 冇 key 跳過", [p["name"] for p in _llm53._providers()] == ["nvidia"])
    _cfg53.NVIDIA_API_KEY = ""
    check("両 key 空 → 冇通道", _llm53._providers() == [])
finally:
    _cfg53.GROQ_API_KEY, _cfg53.NVIDIA_API_KEY = _g, _n
_st = _llm53.strike_content("demo：両通道都失敗")
_mods53 = _re53.findall(r"^##\s*(.+?)\s*$", _pr53.MODULES_GUIDE, _re53.M)
check("罷工正文含全部模組標題（表可以照樣注入）",
      len(_mods53) == 8 and all(f"## {m}" in _st for m in _mods53))
check("罷工正文含罷工提示", "AI 罷工" in _st)
check("LLMUnavailableError 係 RuntimeError", issubclass(_llm53.LLMUnavailableError, RuntimeError))
_sl_src = globals().get("_d51") or {"briefing_date": "2026-12-08",
                                    "timing": {"hk_phase": "pre_open"}}
_sl = _pr53.build_slim_user_prompt(_sl_src)
check("v5.7：slim prompt 長度 < 7000 chars（Groq 免費層上限）", len(_sl) < 7000)
check("v5.7：slim prompt 帶日期＋idx digest", '"d":' in _sl and "spx" in _sl)

print("== v5.9：CCASS 席位分類／異常表／背離度／席位歷史 ==")
import tempfile  # noqa: E402
from briefing import ccass as _cc59, history as _h59  # noqa: E402
check("v5.9：分類表（北水/散戶/投行/other）",
      _cc59.classify("A00003") == "northbound" and _cc59.classify("B01955") == "retail"
      and _cc59.classify("B01451") == "ibank" and _cc59.classify("XXXXX") == "other")
_diff59 = {"status": "ok", "prev_date": "d1", "cur_date": "d2", "moved": {"00700": [
    {"participant": "FUTU", "id": "B01955", "shares": 100000000, "delta": 6000000,
     "delta_pct": 6.4, "pct_of_total": "0.87%", "prev_shares": 94000000},
    {"participant": "GS", "id": "B01451", "shares": 364000000, "delta": 30000000,
     "delta_pct": 9.0, "pct_of_total": "4.00%", "prev_shares": 334000000}]}}
_cur59 = {"status": "ok", "data": {"00700": {"top": [
    {"participant": "FUTU", "id": "B01955", "shares": 100000000, "pct": 0.87},
    {"participant": "GS", "id": "B01451", "shares": 364000000, "pct": 4.00},
    {"participant": "HSBC", "id": "C00019", "shares": 2939000000, "pct": 32.32}]}}}
_prev59 = {"status": "ok", "data": {"00700": {"top": [
    {"participant": "FUTU", "id": "B01955", "shares": 94000000, "pct": 0.8}]}}}
_an59 = _cc59.analyze(_cur59, _diff59, prev=_prev59, hist={})
check("v5.9：異常表排除投行對沖席位",
      all(a["id"] != "B01451" for a in _an59["anomalies"]))
check("v5.9：閾值異常命中（散戶席位 Δ佔總持股 ≥0.05%）",
      any(a["id"] == "B01955" for a in _an59["anomalies"]))
check("v5.9：背離度＝散戶−託管（本期無託管席位 → 差額＝散戶）",
      _an59["divergence"]["retail"] == 6000000 and _an59["divergence"]["diff"] == 6000000)
check("v5.9：類別合計帶中文標籤", "散戶券商" in _an59["categories"])
_h59.CCASS_SEAT_CSV = Path(tempfile.mkdtemp()) / "ccass_seats.csv"
_n59 = _h59.append_ccass_seats({"ccass": _cur59}, "2026-12-10")
_h59r = _h59.ccass_seat_history()
check("v5.9：席位歷史累積＋讀回", _n59 == 3
      and _h59r["00700"]["B01955"][0]["date"] == "2026-12-10")

print("== v5.17：北水序列＋dqe 期权汇总解析 ==")
from briefing import sources as _src57  # noqa: E402
_ln57 = "ALB BABA                    (09988)     46,325     23,289     23,036   1,885,542     943,056     942,486     48"
_m57 = _src57._DQE_ROW_RE.match(_ln57.strip())
check("v5.17：dqe 行 regex 命中（代碼/volume/OI/IV）",
      bool(_m57) and _m57.group(3) == "09988"
      and _m57.group(7) == "1,885,542" and _m57.group(10) == "48")
_h59.CCASS_NB_CSV = Path(tempfile.mkdtemp()) / "nb.csv"
_n57 = _h59.append_ccass_northbound(
    {"00700": {"northbound": {"shares": 1200000000, "pct_issued": 12.22}}}, "2026-12-10")
check("v5.17：北水序列落盤", _n57 == 1)
_h59.DQE_OI_CSV = Path(tempfile.mkdtemp()) / "dqe.csv"
_d57 = _h59.append_dqe_opt_oi(
    [{"code": "00700", "name": "TENCENT", "vol_t": 1, "vol_c": 1, "vol_p": 0,
      "oi_t": 2, "oi_c": 1, "oi_p": 1, "iv": 40}], "2026-12-10")
check("v5.17：dqe OI 落盤", _d57 == 1)

print("== v5.18：沽空解析＋期貨 OI 解析＋三源合流判定 ==")
from briefing import sources as _src58, flow as _flow58  # noqa: E402
_ln58 = "      5 HSBC HOLDINGS         3,714,400         468,809,920      12,387,980       1,565,047,635"
_m58 = _src58._SHORT_ROW_RE.match(_ln58)
check("v5.18：沽空行 regex（code/name/四欄）",
      bool(_m58) and _m58.group(2) == "5" and _m58.group(3).strip() == "HSBC HOLDINGS"
      and _m58.group(5) == "468,809,920")
_m58b = _src58._SHORT_ROW_RE.match(
    " % 9008 BOS HSK BTC-U           53,200              25,004          53,300              25,051")
check("v5.20：% 標記欄唔漏（用戶 s9 pitfall 一）",
      bool(_m58b) and _m58b.group(1) == "%" and _m58b.group(2) == "9008")
_fd58 = render._flow_div_option(
    "00700",
    hist={"00700": {pid: [{"date": f"2026-11-{i + 1:02d}", "shares": s * (i + 1)}
                           for i in range(12)]
                     for pid, s in [("C00019", 100), ("B01451", 100),
                                    ("B01955", 50), ("A00003", 60)]}},
    px=[{"date": f"2026-11-{i + 1:02d}", "close": 300 + i} for i in range(12)])
check("v5.21：背離圖 4 系列（機構/散戶/南向/股價右軸）",
      bool(_fd58) and len(_fd58["series"]) == 4
      and _fd58["series"][3]["yAxisIndex"] == 1
      and "機構" in _fd58["title"]["subtext"])
check("v5.21：背離圖空歷史回 None",
      render._flow_div_option("00700", hist={}, px=[]) is None)
_chip = _flow58._hsi_chip(-0.8, -2444, -4460, [10.0] * 19 + [13.5])
check("v5.22：四象限＝價跌OI減（多頭平倉）", _chip["quad"].startswith("價跌OI減"))
check("v5.22：散戶偏多但 OI↓ → 假買盤 False（中性）",
      _chip["bull_bias"] is True and _chip["fake_buy"] is False)
_chip2 = _flow58._hsi_chip(0.5, -2444, +4460, [10.0] * 19 + [13.5])
check("v5.22：散戶偏多＋OI↑ → 假買盤 True",
      _chip2["fake_buy"] is True and "假買盤" in _chip2["fake_note"])
_chip3 = _flow58._hsi_chip(0.5, -2444, +4460, [10.0] * 19 + [11.0])
check("v5.22：偏多唔高 → 無假買盤判定",
      _chip3["fake_buy"] is None and _chip3["bull_bias"] is False)
# v5.9 block redirected CCASS_SEAT_CSV to tmp; restore real path for this check
_h59.CCASS_SEAT_CSV = (Path(__file__).resolve().parent.parent
                       / "data" / "history" / "ccass_seats.csv")
_codes59 = render._flow_div_codes()
check("v5.23：背離圖股票清單（seed 席位＋股價）",
      "00700" in _codes59 and len(_codes59) >= 6)
import csv as _csv59  # noqa: E402
import io as _io59  # noqa: E402
_h59.CCASS_SEAT_CSV = Path(tempfile.mkdtemp()) / "seats2.csv"
_h59.append_ccass_seats({"ccass": {"status": "ok", "data": {"00700": {"top": [
    {"id": "A1", "shares": 100, "pct": 1.0, "participant": "X"}]}}}}, "2026-12-10")
_h59.append_ccass_seats({"ccass": {"status": "ok", "data": {"00700": {"top": [
    {"id": "A2", "shares": 200, "pct": 2.0, "participant": "Y"}]}}}}, "2026-12-11")
_rows59 = list(_csv59.reader(_io59.open(_h59.CCASS_SEAT_CSV, encoding="utf-8")))
check("v5.25（M2）：append 唔會將 header 行混入數據體",
      not any(r and r[0] == "日期" for r in _rows59[1:]))
_chip0 = _flow58._hsi_chip(0.0, -100.0, None, [10.0] * 20)
check("v5.25（m7）：零值不入四象限", _chip0["quad"].startswith("持平"))
from briefing import cbbc as _cbbc59  # noqa: E402
_d59c = {"cbbc_street": {"status": "ok",
                         "bull": [[22300, 37], [22200, 1018], [22100, 400], [22000, 5820]],
                         "bear": [[22450, 2], [22500, 400], [22600, 8467]]},
         "futures": {"hsi_cash": {"last": 22424}},
         "hsi_history": {"HSI": [{"high": 22500, "low": 22300, "close": 22424}]},
         "flow": {"market": {"kill": {"type": "殺牛", "chg": -20.0}}}}
_t59 = _cbbc59.analysis(_d59c, as_txt=True)
check("v5.30：最近收回檔＋距離（熊 22,450／0.12%）",
      "最近一道係" in _t59 and "22,450" in _t59 and "0.12%" in _t59)
check("v5.30：吸收行帶殺牛解讀＋只值當天 caveat",
      "日內吸收" in _t59 and "殺牛" in _t59 and "唔延續隔夜" in _t59)
_m59 = _cbbc59.analysis(_d59c)
check("v5.30：md 用累計掃蕩表＋分行結論",
      "累計掃蕩表" in _m59 and "累計掃牛證" in _m59 and "近場 0–1.5%" in _m59
      and "約點數" in _m59)
_dt59 = _cbbc59.analysis(_d59c, as_txt=True, md_table=True)
check("v5.30：Discord 版把 md 表放入圍欄", "```" in _dt59 and "| 幅度 |" in _dt59
      and "| 2.0% |" in _dt59)
# 精確 ladder 口徑：全邊總量用逐檔合計，表頭標「精確收回價」，分母不再被 10 條 band 截斷
_d59l = {"cbbc_street": {"status": "ok", "date": "2026-12-11",
                         "ladder": {"bull": [[22300, 37], [22200, 1018]],
                                    "bear": [[22450, 2], [22500, 400]]},
                         "bull": [[22300, 37]], "bear": [[22450, 2]]},
         "futures": {"hsi_cash": {"last": 22424}},
         "hsi_history": {"HSI": [{"high": 22500, "low": 22300, "close": 22424}]}}
_l59 = _cbbc59.analysis(_d59l)
check("v5.30：ladder 口徑生效且全邊用逐檔合計",
      "精確收回價" in _l59 and "1,055" in _l59 and "402" in _l59)
check("v5.30：數據唔夠回空字串", _cbbc59.analysis({"cbbc_street": {"status": "missing"}}) == "")
# v5.30.1：恒生 band 整站失效（status=missing）時，ladder 仍要撐起模組
_d59m = {"cbbc_street": {"status": "missing", "attempts": ["hangseng: 非 JSON"],
                         "ladder": {"date": "2026-12-11",
                                    "bull": [[22300, 37], [22200, 1018]],
                                    "bear": [[22450, 2], [22500, 400]]}},
         "futures": {"hsi_cash": {"last": 22424}}}
_m59l = _cbbc59.analysis(_d59m)
check("v5.30.1：band 源死、有 ladder 照出表",
      "精確收回價" in _m59l and "累計掃牛證" in _m59l)
_fn59 = _flow58.futures_notes_md({"flow": {"market": {
    "hsi_chip": {"quad": "價跌OI減（多頭平倉）", "quad_note": "5日技術反彈",
                 "fake_buy": False, "bull_bias": False, "fake_note": "中性"},
    "kill": None, "weekday_note": ["週四系統性偏弱"],
    "hsi_fut_oi": 141107, "hsi_fut_oi_chg": -4460,
    "market_short_ratio": 20.9, "market_ratio_med20": 20.06}}})
check("v5.27：期貨/夜期影響塊帶四象限/殺倉/週內/OI/沽空",
      "四象限" in _fn59 and "殺倉事件：今日冇" in _fn59 and "週四" in _fn59
      and "141,107" in _fn59 and "20.9%" in _fn59)
check("v5.27：完全冇信号回空字串", _flow58.futures_notes_md({}) == "")
_f58 = _src58._parse_fut_oi(
    "DEC-26   22,563  22,563  22,395  22,505  11,160  |  22,462  22,490  22,305  55,211"
    "   22,458     -100  |   28,100   16,695   66,371   127,862     +2,444\n"
    "JAN-27   22,587  22,594  22,438  22,541     141  |  22,471  22,526  22,348     435"
    "   22,502     -100  |   24,635   22,092      576     8,792        +60\n")
check("v5.18：期貨 OI 加總＋日變化（含符號）",
      _f58["total_oi"] == 127862 + 8792 and _f58["chg_oi"] == 2444 + 60
      and _f58["contracts"] == 2)
# 判定：投行席位↓＋沽空 z 高 → 對沖平倉；投行↓＋平 → 真實減持
import tempfile as _tf58  # noqa: E402
_h59.SHORT_CSV = Path(_tf58.mkdtemp()) / "ss.csv"
with open(_h59.SHORT_CSV, "w", encoding="utf-8", newline="") as _f:
    _f.write("日期,股票,名稱,沽空股數,沽空金額,總成交股數,總成交金額,沽空比率%,前日調整比率%\n")
    for _i in range(19):
        _f.write(f"2026-11-{_i + 1:02d},00700,T,1,1,1000,10000,10.0,\n")
_d58 = {"ccass_diff": {"status": "ok", "moved": {"00700": [
    {"id": "B01451", "delta": -5000000, "shares": 30000000, "pct_of_total": "4.0"}]}},
    "short_selling": {"watch": {"00700": {"ratio": 40.0}}},
    "futures": {"hsi_cash": {"pct": 0.0}}, "futures_oi_daily": {"series": {}}}
_fl58 = _flow58.compute(_d58)
check("v5.18：投行↓＋沽空 z 高 → 對沖平倉",
      _fl58["signals"][0]["verdict"].startswith("對沖平倉"))
_h59.SHORT_CSV = Path(_tf58.mkdtemp()) / "ss2.csv"
with open(_h59.SHORT_CSV, "w", encoding="utf-8", newline="") as _f:
    _f.write("日期,股票,名稱,沽空股數,沽空金額,總成交股數,總成交金額,沽空比率%,前日調整比率%\n")
    for _i in range(19):
        _f.write(f"2026-11-{_i + 1:02d},00700,T,1,1,1000,10000,10.0,\n")
_d58["short_selling"]["watch"]["00700"]["ratio"] = 10.2
_fl58b = _flow58.compute(_d58)
check("v5.18：投行↓＋沽空平 → 真實減持",
      _fl58b["signals"][0]["verdict"].startswith("真實減持"))
check("v5.18：附錄 markdown 带判定表", "三源合流判定" in _flow58.appendix_md(
    {**_d58, "flow": _fl58b}))

print("== v5.33：數字對賬警示要出喺簡報頭部＋Discord 欄位 ==")
from briefing import audit as _au533, notify as _nf533  # noqa: E402
_d533 = {"briefing_date": "2026-12-24", "timing": {}, "validation": {
    "number_audit": [{"v": 410.0, "raw": "410", "unit": "張", "ctx": "掃 410 張熊證"},
                     {"v": 13.1, "raw": "13.1", "unit": "%", "ctx": "（13.1%）"}]}}
_w533 = _au533.header_warning(_d533)
check("v5.33：header_warning 帶件數與被標記數字", "2 個數字" in _w533 and "410" in _w533)
_emb533 = _nf533._build_embed("## 8. 風險提示\n\n風險可控。\n", "2026-12-24", None, _d533)
_f533 = [f for f in _emb533.get("fields", []) if "數字對賬" in f.get("name", "")]
check("v5.33：Discord embed 有「數字對賬」欄位", len(_f533) == 1 and "410" in _f533[0]["value"])
_emb533b = _nf533._build_embed("## 8. 風險提示\n\n風險可控。\n", "2026-12-24", None, {"validation": {}})
check("v5.33：冇問題時 Discord 唔出該欄位",
      not any("數字對賬" in f.get("name", "") for f in _emb533b.get("fields", [])))

print()
if FAILED:
    print(f"✗ {FAILED} 项失败")
    sys.exit(1)
print("全部渲染测试通过")
