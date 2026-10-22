# -*- coding: utf-8 -*-
"""渲染层：Markdown 简报 + ECharts HTML（牛熊街货双向条形图 / 恒指趋势图）。

图表约定（与原豆包定时任务保持一致）：
- 牛证：蓝色 #2563EB；熊证：红色 #DC2626
- 收回价指数区间由高至低排列（高收回价在上方、低收回价在下方、现货价居中标注）
"""
from __future__ import annotations

import json
import re
from typing import Any, Optional

from . import config

ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"


# --------------------------------------------------------------------------
# Markdown 输出
# --------------------------------------------------------------------------
def render_markdown(content: str, reasoning: str, data: dict, output_dir) -> None:
    """輸出 briefing.md 與 reasoning.md（思考過程）。"""
    date = data["briefing_date"]
    gap_lines = _collect_gaps(data)
    md = (
        f"# 每日港股盤前簡報（{date}）\n\n"
        f"> 數據時點：{data.get('last_trade_date', '-')} 收盤 / 隔夜美股及夜期\n"
        f"> 生成方式：GitHub Actions 定時任務 + NVIDIA nemotron-3-ultra-550b-a55b\n\n"
    )
    if gap_lines:
        md += "**數據可用性提示：**\n\n" + "\n".join(f"- {g}" for g in gap_lines) + "\n\n---\n\n"
    # 输出校验/数据质量有异常时，正文顶部加醒目 banner（避免只看头部提示而漏看）
    vnotes = data.get("validation", {}).get("notes", [])
    vmissing = data.get("validation", {}).get("missing_modules", [])
    if vnotes or vmissing:
        items = []
        if vnotes:
            items += [f"數據異常：{n}" for n in vnotes]
        if vmissing:
            items += [f"缺少模組：{'、'.join(vmissing)}"]
        md += "\n> ⚠️ 本期輸出校驗未完全通過：" + "；".join(items) + "\n"
    md += content.strip() + "\n"
    if reasoning.strip():
        md += "\n---\n\n<details><summary>模型思考過程（推理鏈，可展開）</summary>\n\n```\n" + reasoning.strip() + "\n```\n\n</details>\n"
    (output_dir / "briefing.md").write_text(md, encoding="utf-8")
    if reasoning.strip():
        (output_dir / "reasoning.md").write_text(reasoning.strip(), encoding="utf-8")


def _collect_gaps(data: dict) -> list[str]:
    """匯總本期數據暫缺的模組，供簡報頭部提示。"""
    gaps = []
    st = data.get("cbbc_street", {}).get("status")
    if st != "ok":
        gaps.append("牛熊證街貨分布：數據暫缺（" + (data.get("cbbc_street", {}).get("note", "無免費穩定接口") or "") + "）")
    cc = data.get("ccass", {}).get("status")
    if cc != "ok":
        gaps.append("CCASS 持倉變動：數據暫缺（" + (data.get("ccass", {}).get("note", "接口不可用") or "") + "）")
    if not data.get("rates_assets", {}).get("yields"):
        gaps.append("美債收益率：數據暫缺")
    if not data.get("southbound", {}).get("today"):
        sb_note = data.get("southbound", {}).get("note") or "接口暫不可用"
        gaps.append(f"南向資金當日數據：數據暫缺（{sb_note}）")
    if not data.get("futures", {}).get("futures"):
        gaps.append("恒指期貨/夜期：數據暫缺")
    for note in data.get("validation", {}).get("notes", []):
        gaps.append(f"數據校驗：{note}（標記為 suspect，請謹慎引用）")
    for m in data.get("validation", {}).get("missing_modules", []):
        gaps.append(f"輸出校驗：缺少模組「{m}」（模型未生成該章節）")
    return gaps


# --------------------------------------------------------------------------
# HTML 输出
# --------------------------------------------------------------------------
def render_html(data: dict, content: str, output_dir) -> None:
    date = data["briefing_date"]
    charts_js = _build_charts_js(data)
    body_html = _md_to_html(content)
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>港股盤前簡報 {date}</title>
<script src="{ECHARTS_CDN}"></script>
<style>
  body {{ font-family: -apple-system, "Microsoft JhengHei", "PingFang TC", "Noto Sans TC", sans-serif; margin: 0; background: #F9FAFB; color: #111827; }}
  .wrap {{ max-width: 1080px; margin: 0 auto; padding: 24px 16px 64px; }}
  h1 {{ font-size: 22px; }}
  .charts {{ display: flex; flex-wrap: wrap; gap: 16px; margin: 20px 0; }}
  .chart-box {{ background: #fff; border: 1px solid #E5E7EB; border-radius: 8px; padding: 8px; flex: 1 1 46%; min-width: 340px; }}
  .chart-box h3 {{ font-size: 14px; margin: 6px 10px; color: #374151; }}
  .chart {{ width: 100%; height: 420px; }}
  .briefing {{ background: #fff; border: 1px solid #E5E7EB; border-radius: 8px; padding: 16px 24px; line-height: 1.75; }}
  .briefing h2 {{ font-size: 18px; margin: 20px 0 8px; border-left: 4px solid #2563EB; padding-left: 10px; }}
  .briefing h3 {{ font-size: 15px; }}
  .briefing pre {{ background: #F3F4F6; padding: 10px 14px; border-radius: 6px; overflow-x: auto; }}
  .briefing code {{ background: #F3F4F6; padding: 1px 5px; border-radius: 4px; }}
  .briefing table {{ border-collapse: collapse; margin: 10px 0; }}
  .briefing th, .briefing td {{ border: 1px solid #E5E7EB; padding: 6px 10px; }}
  .briefing blockquote {{ margin: 0; padding: 4px 14px; border-left: 4px solid #D1D5DB; color: #6B7280; }}
  .note {{ color: #6B7280; font-size: 13px; }}
</style>
</head>
<body>
<div class="wrap">
  <h1>每日港股盤前簡報（{date}）</h1>
  <p class="note">數據時點：{data.get('last_trade_date', '-')} 收盤 / 隔夜美股及夜期 ｜ 生成：NVIDIA nemotron-3-ultra-550b-a55b</p>
  <div class="charts">
    <div class="chart-box"><h3>恒指牛熊證街貨分布（收回價指數區間 高→低，牛藍/熊紅）</h3><div id="chart_street" class="chart"></div></div>
    <div class="chart-box"><h3>恒指/恒生科技近 8 日收盤與期現基差</h3><div id="chart_trend" class="chart"></div></div>
  </div>
  <div class="briefing">
{body_html}
  </div>
  <p class="note">本簡報由自動數據採集與模型生成，僅供研究參考，不構成投資建議。</p>
</div>
<script>
{charts_js}
</script>
</body>
</html>
"""
    (output_dir / "briefing.html").write_text(html, encoding="utf-8")


def _md_to_html(md: str) -> str:
    """轻量 Markdown → HTML（标题/加粗/斜体/列表/表格/代码块/引用/分隔线），无第三方依赖。"""
    lines = md.split("\n")
    out: list[str] = []
    i, n = 0, len(lines)
    in_code = False
    in_list = False
    while i < n:
        line = lines[i]
        # 代码块
        if line.strip().startswith("```"):
            if in_list:
                out.append("</ul>")
                in_list = False
            if not in_code:
                out.append("<pre><code>")
                in_code = True
            else:
                out.append("</code></pre>")
                in_code = False
            i += 1
            continue
        if in_code:
            out.append(line.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;"))
            i += 1
            continue
        # 表格
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            if in_list:
                out.append("</ul>")
                in_list = False
            header = [c.strip() for c in line.strip().strip("|").split("|")]
            out.append("<table><thead><tr>" + "".join(f"<th>{h}</th>" for h in header) + "</tr></thead><tbody>")
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                out.append("<tr>" + "".join(f"<td>{c}</td>" for c in cells) + "</tr>")
                i += 1
            out.append("</tbody></table>")
            continue
        s = line
        s = re.sub(r"^######\s+", "<h6>", s)
        s = re.sub(r"^#####\s+", "<h5>", s)
        s = re.sub(r"^####\s+", "<h4>", s)
        s = re.sub(r"^###\s+", "<h3>", s)
        s = re.sub(r"^##\s+", "<h2>", s)
        s = re.sub(r"^#\s+", "<h3>", s)  # 简报正文不用一级标题
        s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
        s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
        s = re.sub(r"`([^`]+?)`", r"<code>\1</code>", s)
        # 标题补闭合标签
        m = re.match(r"^(<h[2-6]>)(.*)$", s)
        if m:
            s = m.group(1) + m.group(2) + m.group(1).replace("<", "</")
        if s.startswith("<h"):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append(s)
        elif s.startswith("- "):
            if not in_list:
                out.append("<ul>")
                in_list = True
            out.append("<li>" + s[2:] + "</li>")
        elif s.startswith("> "):
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<blockquote>" + s[2:] + "</blockquote>")
        elif s.strip() == "---":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<hr>")
        elif s.strip() == "":
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("")
        else:
            if in_list:
                out.append("</ul>")
                in_list = False
            out.append("<p>" + s + "</p>")
        i += 1
    if in_code:
        out.append("</code></pre>")
    if in_list:
        out.append("</ul>")
    return "\n".join(out)


# --------------------------------------------------------------------------
# ECharts
# --------------------------------------------------------------------------
def _build_charts_js(data: dict) -> str:
    street = data.get("cbbc_street", {})
    hist = data.get("hsi_history", {})
    fut = data.get("futures", {})
    js: list[str] = []

    # ---- 图1：牛熊街货双向条形图 ----
    bull = street.get("bull", []) if street.get("status") == "ok" else []
    bear = street.get("bear", []) if street.get("status") == "ok" else []
    spot = None
    if fut and fut.get("hsi_cash"):
        spot = fut["hsi_cash"].get("last")
    if bull or bear:
        bands: dict[int, dict] = {}
        for strike, oi in bull:
            bands.setdefault(int(strike), {"bull": 0.0, "bear": 0.0})["bull"] = float(oi)
        for strike, oi in bear:
            bands.setdefault(int(strike), {"bull": 0.0, "bear": 0.0})["bear"] = float(oi)
        strikes = sorted(bands.keys(), reverse=True)  # 高→低
        cat = [f"{s}-{s+99}" for s in strikes]
        bull_vals = [bands[s]["bull"] for s in strikes]
        bear_vals = [-bands[s]["bear"] for s in strikes]
        option: dict[str, Any] = {
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"},
                        "formatter": "function(ps){var s='';ps.forEach(function(p){if(p.value!==0){s+=p.marker+p.seriesName+': '+Math.abs(p.value)+'<br>';}});return s;}"},
            "legend": {"data": ["牛證街貨", "熊證街貨"], "top": 0},
            "grid": {"left": 80, "right": 80, "top": 32, "bottom": 40},
            "xAxis": {"type": "value", "name": "街貨量",
                      "axisLabel": {"formatter": "function(v){return Math.abs(v);}"}},
            "yAxis": {"type": "category", "data": cat, "name": "收回價區間", "inverse": False},
            "series": [
                {"name": "牛證街貨", "type": "bar", "data": bull_vals,
                 "itemStyle": {"color": config.CHART_STYLE["bull_color"]}, "stack": "s"},
                {"name": "熊證街貨", "type": "bar", "data": bear_vals,
                 "itemStyle": {"color": config.CHART_STYLE["bear_color"]}, "stack": "s"},
            ],
        }
        if spot is not None:
            # 现货价水平参考线：y 轴是 category（收回价区间），
            # 用分类名定位（落在哪个区间就画在哪一行）。
            # 注意：ECharts 的 markLine 必须挂在 series 上（series-level），顶层 option 会被忽略。
            target_band = next((f"{s}-{s+99}" for s in strikes if s <= spot < s + 100), None)
            mark = {
                "silent": True, "symbol": "none",
                "lineStyle": {"color": config.CHART_STYLE["spot_color"], "type": "dashed", "width": 1},
                "label": {"formatter": f"現貨 {spot:,.0f}", "position": "insideEndTop"},
            }
            if target_band:
                mark["data"] = [{"yAxis": target_band}]
            else:
                # 现货超出可见区间：不画线，仅以标注提示
                mark["label"]["formatter"] = f"現貨 {spot:,.0f}（超出圖表區間）"
            option["series"][0]["markLine"] = mark
        js.append(_echarts_init("chart_street", option))
    else:
        js.append(_echarts_init("chart_street", {
            "title": {"text": "牛熊街貨數據暫缺（" + (street.get("note") or "接口暫不可用") + "）",
                      "left": "center", "top": "middle", "textStyle": {"fontSize": 13, "color": "#9CA3AF"}},
            "xAxis": {"type": "value", "show": False},
            "yAxis": {"type": "category", "show": False},
            "series": [],
        }))

    # ---- 图2：恒指/恒生科技近 8 日 + 基差 ----
    dates = [r["date"] for r in hist.get("HSI", [])]
    hsi_line = [r["close"] for r in hist.get("HSI", [])]
    htech_line = [r["close"] for r in hist.get("HSTECH", [])]
    basis = fut.get("basis")
    basis_text = f"基差: {basis:+.2f} 點" if basis is not None else "基差: 暫缺"
    js.append(_echarts_init("chart_trend", {
        "tooltip": {"trigger": "axis",
                    "formatter": f"function(ps){{var s=ps[0].axisValue+'<br>';ps.forEach(function(p){{s+=p.marker+p.seriesName+': '+p.value+'<br>';}});s+='{basis_text}';return s;}}"},
        "legend": {"data": ["恒指", "恒生科技"], "top": 0},
        "grid": {"left": 60, "right": 30, "top": 32, "bottom": 30},
        "xAxis": {"type": "category", "data": dates},
        # 基差为单一数值，不适合独立 y 轴（无 series 使用会画出孤立轴）；放进 tooltip 避免与 legend 重叠
        "yAxis": {"type": "value", "name": "指數"},
        "series": [
            {"name": "恒指", "type": "line", "data": hsi_line, "smooth": True, "itemStyle": {"color": "#2563EB"}},
            {"name": "恒生科技", "type": "line", "data": htech_line, "smooth": True, "itemStyle": {"color": "#7C3AED"}},
        ],
    }))
    return "\n".join(js)


def _echarts_init(dom_id: str, option: dict) -> str:
    """生成 ECharts 初始化代码（option 整体序列化，保证 JS 语法正确）。"""
    return f"""echarts.init(document.getElementById('{dom_id}')).setOption({json.dumps(option, ensure_ascii=False)});"""
