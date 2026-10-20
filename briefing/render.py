# -*- coding: utf-8 -*-
"""美股盤前簡報 — 渲染（繁體 Markdown + HTML + ECharts）"""
import html as _html
import json
from pathlib import Path

from . import config


def render_markdown(data: dict, content: str, reasoning: str = "") -> str:
    us = data["us_stocks"]["stocks"]
    stk_lines = "".join(
        f"| {x['name']} | {x['code']} | {x['last']:.2f} | {x['chg_pct']:+.2f}% | {x['prev_close']:.2f} |\n"
        for x in us if x["status"] == "ok")
    stk_missing = "、".join(x["code"] for x in us if x["status"] != "ok")
    fut = data["us_futures"]["futures"]
    fut_lines = "".join(
        f"| {x['name']} | {x['last']:.2f} | {x['chg_pct']:+.2f}% |\n"
        for x in fut if x["status"] == "ok" and x.get("last"))
    com = data["commodities"]["assets"]
    com_lines = "".join(
        f"| {x['name']}（{x['cat']}） | {x['last']:.2f} | {x['chg_pct']:+.2f}% |\n"
        for x in com if x["status"] == "ok" and x.get("last"))
    fx = data["fx"]["pairs"]
    fx_lines = "".join(
        f"| {x['name']}（{x['disp']}） | {x['last']:.4f} | {x['chg_pct']:+.2f}% |\n"
        for x in fx if x["status"] == "ok" and x.get("last"))
    y = data["rates"].get("yields")
    rates_txt = "數據暫缺" if not y else (
        f"2年 {y.get('y2')}% ｜ 10年 {y.get('y10')}% ｜ 30年 {y.get('y30')}% ｜ 10年-2年利差 {y.get('spread_10_2')}pp（數據日期 {y.get('date')}）")
    og = data["oil_gold"]
    og_txt = "數據暫缺" if not og.get("ratio") else (
        f"現價比 {og['ratio']:.4f}（原油/黃金）" +
        (f"，近30日 {og['chg_pct']:+.2f}%" if og.get("chg_pct") is not None else ""))

    md = f"""# 📊 美股盤前簡報（繁體中文）

**日期**：{data['briefing_date']} ｜ **上一交易日**：{data['last_trade_date']} ｜ **生成方式**：NVIDIA {config.NVIDIA_MODEL}（AI 自動生成）

> ⚠️ 本簡報由 AI 自動生成，僅供參考，不構成任何投資建議。

## 重點股盤前報價
| 股票 | 代碼 | 盤前價 | 漲跌幅 | 昨收 |
|---|---|---|---|---|
{stk_lines or '|（數據暫缺）|||||'}
{f'*數據暫缺：{stk_missing}*' if stk_missing else ''}

## 美股指數期貨（盤前實時）
| 期貨 | 盤前 | 漲跌幅 |
|---|---|---|
{fut_lines or '|（數據暫缺）|||'}

## 大宗商品 / 加密貨幣（實時）
| 資產 | 現價 | 漲跌幅 |
|---|---|---|
{com_lines or '|（數據暫缺）|||'}

## 外匯（實時）
| 貨幣對 | 現價 | 漲跌幅 |
|---|---|---|
{fx_lines or '|（數據暫缺）|||'}

## 美債收益率
{rates_txt}

## 油金比
{og_txt}

---
## 📄 盤前簡報正文
{content}

"""
    if reasoning:
        md += f"""
<details><summary>🧠 模型推理鏈（點擊展開）</summary>

{reasoning}

</details>
"""
    return md


def render_html(data: dict, content: str, reasoning: str = "") -> str:
    charts = _build_charts(data)
    summary = _collect_summary(data)
    c = _html.escape(content)
    r = _html.escape(reasoning or "")
    j = json.dumps(charts, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>美股盤前簡報 {data['briefing_date']}</title>
<script src="{config.ECHARTS_CDN}"></script>
<style>
  :root {{ --up:#DC2626; --down:#2563EB; --flat:#9CA3AF; --ink:#111827; --sub:#6B7280; --bg:#F8FAFC; --card:#FFFFFF; --line:#E5E7EB; }}
  * {{ box-sizing:border-box; margin:0; padding:0; }}
  body {{ font-family:'Microsoft JhengHei','PingFang TC','Noto Sans TC',sans-serif; background:var(--bg); color:var(--ink); line-height:1.7; }}
  .wrap {{ max-width:960px; margin:0 auto; padding:24px 16px 48px; }}
  header {{ padding:24px 0 16px; border-bottom:3px solid var(--ink); margin-bottom:24px; }}
  h1 {{ font-size:26px; letter-spacing:1px; }}
  .meta {{ color:var(--sub); font-size:13px; margin-top:6px; }}
  .disclaimer {{ background:#FEF3C7; border:1px solid #FDE68A; color:#92400E; font-size:13px; padding:8px 12px; border-radius:8px; margin:12px 0 24px; }}
  h2 {{ font-size:19px; margin:28px 0 12px; padding-left:10px; border-left:4px solid var(--ink); }}
  .card {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:14px 12px 8px; margin:10px 0; }}
  .chart {{ width:100%; height:340px; }}
  .kpis {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; margin:12px 0; }}
  .kpi {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:10px 12px; }}
  .kpi .k {{ font-size:12px; color:var(--sub); }}
  .kpi .v {{ font-size:20px; font-weight:600; margin-top:2px; }}
  .kpi .d {{ font-size:12px; margin-top:2px; }}
  .up {{ color:var(--up); }} .down {{ color:var(--down); }} .flat {{ color:var(--flat); }}
  article {{ background:var(--card); border:1px solid var(--line); border-radius:10px; padding:20px 22px; margin-top:12px; }}
  article h3 {{ font-size:16px; margin:18px 0 8px; color:var(--ink); }}
  article p, article li {{ font-size:14.5px; }}
  article ul {{ padding-left:20px; }}
  details {{ margin-top:16px; font-size:13px; color:var(--sub); }}
  details summary {{ cursor:pointer; }}
  details pre {{ background:#111827; color:#E5E7EB; padding:12px; border-radius:8px; overflow-x:auto; font-size:12px; margin-top:8px; white-space:pre-wrap; }}
  table {{ border-collapse:collapse; width:100%; font-size:13.5px; margin:8px 0; }}
  th,td {{ border:1px solid var(--line); padding:6px 10px; text-align:left; }}
  th {{ background:#F1F5F9; }}
  .missing {{ color:var(--sub); font-style:italic; }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <h1>🇺🇸 美股盤前簡報</h1>
    <div class="meta">日期：{data['briefing_date']} ｜ 上一交易日：{data['last_trade_date']} ｜ 生成方式：NVIDIA {config.NVIDIA_MODEL}</div>
  </header>
  <div class="disclaimer">⚠️ 本簡報由 AI 自動生成，僅供參考，不構成任何投資建議。</div>

  {_kpi_html(summary)}

  <h2>重點股盤前報價</h2>
  <div class="card"><div id="ch_stocks" class="chart"></div></div>

  <h2>資產全景漲跌（實時）</h2>
  <div class="card"><div id="ch_assets" class="chart"></div></div>

  <h2>美債收益率</h2>
  <div class="card"><div id="ch_rates" class="chart"></div></div>

  <h2>油金比（近30日）</h2>
  <div class="card"><div id="ch_og" class="chart"></div></div>

  <h2>亞洲收盤 / 歐洲盤中</h2>
  <div class="card"><div id="ch_markets" class="chart"></div></div>

  <h2>VIX 近30日</h2>
  <div class="card"><div id="ch_vix" class="chart"></div></div>

  <h2>📄 盤前簡報正文</h2>
  <article>{c}</article>

  <details><summary>🧠 模型推理鏈（點擊展開）</summary><pre>{r}</pre></details>
</div>
<script>
(function(){{
  var charts = {j};
  function base(title) {{
    return {{
      title: {{ text: title, left: 'center', textStyle: {{ fontSize: 14, color: '#111827' }} }},
      tooltip: {{ trigger: 'axis', axisPointer: {{ type: 'shadow' }} }},
      grid: {{ left: 60, right: 40, top: 44, bottom: 40 }},
      backgroundColor: '#FFFFFF'
    }};
  }}
  var colors = {{ up: '#DC2626', down: '#2563EB', flat: '#9CA3AF' }};

  if (charts.stocks) {{
    var opt = base('重點股盤前漲跌幅 (%)');
    opt.xAxis = {{ type: 'value' }};
    opt.yAxis = {{ type: 'category', data: charts.stocks.names, axisLabel: {{ fontSize: 12 }} }};
    opt.series = [{{
      type: 'bar', data: charts.stocks.vals, barWidth: '60%',
      itemStyle: {{ color: function(p) {{ return p.value >= 0 ? colors.up : colors.down; }} }},
      label: {{ show: true, position: 'right', formatter: '{{c}}%' }}
    }}];
    echarts.init(document.getElementById('ch_stocks')).setOption(opt);
  }}
  if (charts.assets) {{
    var opt = base('資產全景漲跌幅 (%)');
    opt.xAxis = {{ type: 'category', data: charts.assets.names, axisLabel: {{ rotate: 30, fontSize: 11 }} }};
    opt.yAxis = {{ type: 'value' }};
    opt.series = [{{
      type: 'bar', data: charts.assets.vals, barWidth: '55%',
      itemStyle: {{ color: function(p) {{ return p.value >= 0 ? colors.up : colors.down; }} }},
      label: {{ show: true, position: 'top', formatter: '{{c}}%' }}
    }}];
    echarts.init(document.getElementById('ch_assets')).setOption(opt);
  }}
  if (charts.rates) {{
    var opt = base('美債收益率 (%)');
    opt.xAxis = {{ type: 'category', data: charts.rates.names, axisLabel: {{ fontSize: 12 }} }};
    opt.yAxis = {{ type: 'value' }};
    opt.series = [{{
      type: 'bar', data: charts.rates.vals, barWidth: '50%',
      itemStyle: {{ color: '#F59E0B' }},
      label: {{ show: true, position: 'top', formatter: '{{c}}%' }}
    }}];
    if (charts.rates.spread !== null) {{
      opt.graphic = [{{ type:'text', left:'center', top:4, style:{{ text:'10年-2年利差：' + charts.rates.spread + ' pp', fill:'#111827', fontSize:12 }} }}];
    }}
    echarts.init(document.getElementById('ch_rates')).setOption(opt);
  }}
  if (charts.og) {{
    var opt = base('油金比趨勢（原油 ÷ 黃金）');
    opt.tooltip = {{ trigger: 'axis' }};
    opt.xAxis = {{ type: 'category', data: charts.og.dates, axisLabel: {{ fontSize: 10 }} }};
    opt.yAxis = {{ type: 'value', scale: true }};
    opt.series = [{{
      type: 'line', data: charts.og.vals, smooth: true, symbol: 'none',
      lineStyle: {{ color: '#2563EB', width: 2 }},
      areaStyle: {{ color: 'rgba(37,99,235,0.08)' }}
    }}];
    echarts.init(document.getElementById('ch_og')).setOption(opt);
  }}
  if (charts.markets) {{
    var opt = base('亞洲收盤 / 歐洲盤中漲跌幅 (%)');
    opt.xAxis = {{ type: 'category', data: charts.markets.names, axisLabel: {{ rotate: 25, fontSize: 11 }} }};
    opt.yAxis = {{ type: 'value' }};
    opt.series = [{{
      type: 'bar', data: charts.markets.vals, barWidth: '55%',
      itemStyle: {{ color: function(p) {{ return p.value >= 0 ? colors.up : colors.down; }} }},
      label: {{ show: true, position: 'top', formatter: '{{c}}%' }}
    }}];
    echarts.init(document.getElementById('ch_markets')).setOption(opt);
  }}
  if (charts.vix) {{
    var opt = base('VIX 近30日');
    opt.tooltip = {{ trigger: 'axis' }};
    opt.xAxis = {{ type: 'category', data: charts.vix.dates, axisLabel: {{ fontSize: 10 }} }};
    opt.yAxis = {{ type: 'value', scale: true }};
    opt.series = [{{
      type: 'line', data: charts.vix.vals, smooth: true, symbol: 'none',
      lineStyle: {{ color: '#DC2626', width: 2 }},
      areaStyle: {{ color: 'rgba(220,38,38,0.08)' }}
    }}];
    echarts.init(document.getElementById('ch_vix')).setOption(opt);
  }}
}})();
</script>
</body>
</html>"""


def _kpi_html(s):
    cells = []
    for k, v, cls in s:
        cells.append(f'<div class="kpi"><div class="k">{_html.escape(k)}</div>'
                     f'<div class="v {cls}">{v}</div></div>')
    return f'<div class="kpis">{"".join(cells)}</div>'


def _collect_summary(data):
    """頂部 KPI：標普期貨、納指期貨、比特幣、黃金、原油、VIX、10年美債、油金比。"""
    out = []
    fut = {x["name"]: x for x in data["us_futures"]["futures"] if x.get("status") == "ok" and x.get("last")}
    if fut.get("標普500期貨"):
        x = fut["標普500期貨"]
        out.append(("標普500期貨", f"{x['last']:.0f}", "up" if (x['chg_pct'] or 0) >= 0 else "down"))
    if fut.get("納斯達克期貨"):
        x = fut["納斯達克期貨"]
        out.append(("納斯達克期貨", f"{x['last']:.0f}", "up" if (x['chg_pct'] or 0) >= 0 else "down"))
    for name in ("比特幣", "紐約黃金", "紐約原油"):
        for a in data["commodities"]["assets"]:
            if a["name"] == name and a.get("status") == "ok" and a.get("last"):
                cls = "up" if (a["chg_pct"] or 0) >= 0 else "down"
                out.append((name, f"{a['last']:.1f}", cls))
                break
    for q in data["yf_quotes"]["quotes"]:
        if q.get("sym") == "^VIX" and q.get("status") == "ok":
            out.append(("VIX", f"{q['last']:.1f}", "flat"))
    y = data["rates"].get("yields")
    if y and y.get("y10") is not None:
        out.append(("10年美債", f"{y['y10']:.2f}%", "flat"))
    if data["oil_gold"].get("ratio"):
        out.append(("油金比", f"{data['oil_gold']['ratio']:.3f}", "flat"))
    return out


def _build_charts(data):
    charts = {}

    # 1. 重點股盤前漲跌
    ok = [x for x in data["us_stocks"]["stocks"] if x.get("status") == "ok" and x.get("chg_pct") is not None]
    if ok:
        ok_sorted = sorted(ok, key=lambda x: x["chg_pct"])
        charts["stocks"] = {
            "names": [f"{x['name']} {x['code']}" for x in ok_sorted],
            "vals": [x["chg_pct"] for x in ok_sorted],
        }

    # 2. 資產全景（大宗 + 外匯 + VIX + DXY）
    assets = []
    for a in data["commodities"]["assets"]:
        if a.get("status") == "ok" and a.get("chg_pct") is not None:
            assets.append((a["name"], a["chg_pct"]))
    for p in data["fx"]["pairs"]:
        if p.get("status") == "ok" and p.get("chg_pct") is not None:
            assets.append((p["name"], p["chg_pct"]))
    for q in data["yf_quotes"]["quotes"]:
        if q.get("cat") in ("vol", "fx") and q.get("status") == "ok" and q.get("chg_pct") is not None:
            assets.append((q["name"], q["chg_pct"]))
    if assets:
        assets_sorted = sorted(assets, key=lambda x: x[1])
        charts["assets"] = {"names": [x[0] for x in assets_sorted], "vals": [x[1] for x in assets_sorted]}

    # 3. 美債收益率
    y = data["rates"].get("yields")
    if y and any(v is not None for v in (y.get("y2"), y.get("y10"), y.get("y30"))):
        names, vals = [], []
        for k, n in (("y2", "2年期"), ("y10", "10年期"), ("y30", "30年期")):
            if y.get(k) is not None:
                names.append(n)
                vals.append(y[k])
        charts["rates"] = {"names": names, "vals": vals, "spread": y.get("spread_10_2")}

    # 4. 油金比近30日
    og = data["oil_gold"]
    if og.get("series") and len(og["series"]["dates"]) > 1:
        charts["og"] = {"dates": og["series"]["dates"], "vals": og["series"]["vals"]}

    # 5. 亞洲/歐洲
    mk = [x for x in data["asia_europe"]["markets"] if x.get("status") == "ok" and x.get("chg_pct") is not None]
    if mk:
        mk_sorted = sorted(mk, key=lambda x: x["chg_pct"])
        charts["markets"] = {"names": [x["name"] for x in mk_sorted], "vals": [x["chg_pct"] for x in mk_sorted]}

    # 6. VIX 近30日
    vh = data["vix_history"]
    if vh.get("status") == "ok" and len(vh["dates"]) > 1:
        charts["vix"] = {"dates": vh["dates"], "vals": vh["vals"]}

    return charts


def write_outputs(data: dict, content: str, reasoning: str, out_dir) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "briefing.md").write_text(render_markdown(data, content, reasoning), encoding="utf-8")
    (out_dir / "briefing.html").write_text(render_html(data, content, reasoning), encoding="utf-8")
    (out_dir / "reasoning.md").write_text(reasoning or "（無推理鏈）", encoding="utf-8")
