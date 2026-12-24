# -*- coding: utf-8 -*-
"""渲染层 v2：Markdown 简报 + ECharts HTML + **由程序生成的关键数据表**。

设计原则（v2 新增）：
- 所有「数字表」由 Python 直接生成并注入到对应模块标题下方，模型只写解读，
  不再自己抄数字/做算术 → 数字错误率归零，且省 token。
- 注入失败（模型没生成该模块标题）时，全部表格退到文末附录，绝不丢数据。

图表约定（与原豆包定时任务保持一致）：
- 牛证：蓝色 #2563EB；熊证：红色 #DC2626
- 收回价指数区间由高至低排列（高收回价在上方、低收回价在下方、现货价居中标注）

图表两条硬规则（11-09 线上把整页图表搞坏之后写死，别再犯）：
1. option 必须是**纯 JSON**：json.dumps 不会把 "function(...)" 变成 JS 函数，只会被当文字打印
   （当时坐标轴上直接出现 `function(v){return v.toLocaleString();}`）。要格式化就用 ECharts
   的字符串模板（{b}/{c}/{value}）或不填让默认生效；`_sanitize_option` 会把违规写法清掉并告警。
2. 每个图表 init 必须独立 try/catch：所有 init 在同一段 script 里顺序跑，前一个 setOption 抛错
   （当时 markArea 用了 `{"yAxis":[lo,hi]}` 这种不存在的写法 → Cannot read 'coord'）会让后面所有
   图表都不再初始化，页面一片空白。现在坏一个只坏一个，错误文字显示在该框里。
本地可用 `node scripts/check_charts.cjs output/<日期>/briefing.html` 以 SSR 方式真实跑一遍 ECharts。
"""
from __future__ import annotations

import copy
import datetime
import json
import logging
import re
from pathlib import Path
from typing import Any, Optional

from . import history as histmod
from . import config

log = logging.getLogger(__name__)

ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"

# --------------------------------------------------------------------------
# 深色終端風（v4.9，2026-12-09：用戶要求「像美股板塊輪動簡報同一套格式風格」）
# 與 us-sector-rotation-site / hk-rotation template 同一套視覺語彙：
# 終端深底 #0D1117、卡片 #161B22、琥珀強調 #E3B341、漲=琥珀、跌=淺灰、陰陽燭中性。
# 只用 CSS 變數與語彙常量，不引入外部字體/圖示庫；對比度按 WCAG AA（正文 ≥4.5:1）校過。
# --------------------------------------------------------------------------
DARK_CSS = """
:root{
  --bg:#0D1117;           /* 終端深底 */
  --card:#161B22;         /* 卡片 */
  --card-2:#1C2128;       /* 卡片 hover / chip 底 */
  --line:#30363D;         /* 邊線 */
  --line-soft:#21262D;    /* 弱分隔線 */
  --txt:#E6EDF3;          /* 主文字 */
  --txt-2:#9DA7B3;        /* 次文字 */
  --accent:#E3B341;       /* 琥珀（漲／強調） */
  --accent-dim:#9E6A03;   /* 琥珀暗邊 */
  --up:#E3B341;           /* 漲：橘黃 */
  --down:#9AA4B2;         /* 跌：淺灰 */
  --warn:#F85149;         /* 警示紅（深底可讀版） */
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{
  background-color:var(--bg);
  background-image:radial-gradient(ellipse 900px 340px at 50% -80px, rgba(227,179,65,.06), transparent 70%);
  color:var(--txt);
  font-family:"Segoe UI","Microsoft JhengHei","PingFang TC","Noto Sans TC",sans-serif;
  font-size:15px;line-height:1.7;font-variant-numeric:tabular-nums;
  margin:0;
}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px 56px}
a{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

/* ===== 頁眉（美股版同款：標題＋豎排印章＋時窗徽章＋琥珀起筆分隔線） ===== */
header{padding:34px 0 6px}
.head-row{display:flex;align-items:flex-start;gap:16px;flex-wrap:wrap}
.title-block{min-width:0;flex:1 1 320px}
h1{font-size:28px;font-weight:700;letter-spacing:.08em;line-height:1.3;color:var(--txt);margin:0}
.subtitle{color:var(--txt-2);font-size:14px;margin-top:6px;line-height:1.9}
.subtitle b{color:var(--txt);font-weight:600}
.seal{width:52px;height:52px;flex:0 0 auto;border-radius:8px;background:transparent;
  border:2px solid var(--accent);color:var(--accent);
  display:flex;align-items:center;justify-content:center;
  writing-mode:vertical-rl;letter-spacing:3px;font-size:19px;font-weight:700;line-height:1.1;
  box-shadow:0 0 14px rgba(227,179,65,.18)}
.mode-badge{display:inline-block;margin-top:10px;padding:3px 12px;border:1px solid var(--accent-dim);
  color:var(--accent);border-radius:4px;font-size:13px;letter-spacing:.12em;background:rgba(227,179,65,.07)}
.head-rule{height:1px;margin-top:18px;background:linear-gradient(90deg,var(--accent) 0,var(--accent) 90px,var(--line) 90px,var(--line) 100%)}

/* ===== 圖表區（卡片＝美股版 .panel 語彙） ===== */
.charts{display:flex;flex-wrap:wrap;gap:16px;margin:26px 0}
.chart-box{background:var(--card);border:1px solid var(--line);border-radius:8px;padding:14px;
  flex:1 1 46%;min-width:340px}
.chart-box h3{font-size:13.5px;margin:0 2px 10px;color:var(--txt-2);font-weight:600;line-height:1.7}
.chart{width:100%;height:420px}
.chart-box.wide{flex:1 1 100%}
.chart.tall{height:520px}
.note{color:var(--txt-2);font-size:13px;line-height:1.8}
.chart-box .note{margin:8px 2px 2px}
.cerr{color:var(--warn);font-size:13px;padding:16px}

/* ===== 正文（模組文章卡片） ===== */
.briefing{background:var(--card);border:1px solid var(--line);border-radius:8px;
  padding:20px 26px;line-height:1.85;margin-top:8px}
.briefing h2{font-size:20px;font-weight:700;letter-spacing:.05em;margin:32px 0 12px;
  display:flex;align-items:center;color:var(--txt)}
.briefing h2::before{content:"";width:6px;height:18px;background:var(--accent);border-radius:1px;
  margin-right:10px;flex:0 0 auto}
.briefing h2:first-child{margin-top:4px}
.briefing h3{font-size:16px;font-weight:700;margin:20px 0 8px;color:var(--txt)}
.briefing h4,.briefing h5,.briefing h6{font-size:14.5px;font-weight:600;margin:16px 0 6px;color:var(--txt-2)}
.briefing p{margin:8px 0}
.briefing ul{margin:8px 0;padding-left:22px}
.briefing li{margin:5px 0}
.briefing li::marker{color:var(--accent-dim)}
.briefing strong{color:var(--txt);font-weight:700}
.briefing em{color:var(--txt-2)}
.briefing code{background:var(--card-2);border:1px solid var(--line-soft);padding:1px 6px;
  border-radius:4px;font-size:.92em;color:var(--txt-2)}
.briefing pre{background:var(--bg);border:1px solid var(--line-soft);padding:12px 16px;
  border-radius:6px;overflow-x:auto;line-height:1.6}
.briefing pre code{background:transparent;border:0;padding:0;color:var(--txt-2)}
.briefing blockquote{margin:12px 0;padding:8px 14px;border-left:3px solid var(--accent-dim);
  color:var(--txt-2);background:rgba(227,179,65,.05);border-radius:0 6px 6px 0}
.briefing blockquote p{margin:4px 0}
.briefing hr{border:0;border-top:1px solid var(--line-soft);margin:28px 0}

/* ===== 表格（深色終端風：數字右對齊、首列左對齊、橫向滾動保底） ===== */
.tbl-wrap{overflow-x:auto;margin:12px 0}
.briefing table{border-collapse:collapse;font-size:13.5px;width:100%}
.briefing th{font-size:12.5px;color:var(--txt-2);font-weight:600;text-align:right;letter-spacing:.05em;
  padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
.briefing td{padding:7px 10px;border-bottom:1px solid var(--line-soft);text-align:right;white-space:nowrap}
.briefing th:first-child,.briefing td:first-child{text-align:left}
.briefing tbody tr:hover{background:var(--card-2)}
.briefing td.num-up{color:var(--up);font-weight:600}
.briefing td.num-down{color:var(--down);font-weight:600}

/* ===== 頁脚 ===== */
footer{margin:36px 0 10px;padding-top:16px;border-top:1px solid var(--line-soft);
  color:var(--txt-2);font-size:13px;line-height:1.9}
footer .warn{color:var(--txt-2)}

@media (min-width:768px){
  h1{font-size:32px}
  .chart{height:440px}
}
@media (prefers-reduced-motion:reduce){
  *{transition:none!important;animation:none!important}
  html{scroll-behavior:auto}
}

/* ===== SR multi-theme（dark＝原樣，其餘覆寫）===== */
/* dark 只補齊原本沒有的語義變數，不動既有配色 */
html:not([data-theme]),html[data-theme="dark"]{--accent-weak:#241D10;--blue:#4AA3DF;--purple:#8E7CC3;--txt-3:#9AA0A6;--sel-bg:#1A212D;--warn-bg:#3A2F14;--err-bg:#3A1717}
/* ===== SR 主題切換器 ===== */
.sr-theme-pick{position:relative;display:inline-flex;align-items:center;margin-left:auto;z-index:60}
.sr-theme-pick select{
  appearance:none;-webkit-appearance:none;-moz-appearance:none;
  font-family:inherit;font-size:12.5px;font-weight:700;letter-spacing:.02em;cursor:pointer;
  padding:6px 30px 6px 11px;border-radius:8px;min-width:106px;
  color:var(--text,var(--txt,#E6EDF3));
  background-color:var(--panel2,var(--card-2,#161C26));
  border:1px solid var(--line,#30363D)}
.sr-theme-pick select:hover{border-color:var(--accent)}
.sr-theme-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.sr-theme-pick::after{content:"";position:absolute;right:11px;top:calc(50% - 2px);
  width:0;height:0;border-left:4px solid transparent;border-right:4px solid transparent;
  border-top:5px solid var(--accent);pointer-events:none}
.sr-theme-pick.fixed{position:fixed;top:10px;right:14px;margin-left:0}
html[data-theme="gold"]{
  --bg:#090B0F; --panel:#101319; --panel2:#151A21;
  --card:#101319; --card-2:#151A21;
  --line:#3A3222; --line-soft:#241F15;
  --text:#ECE9E1; --txt:#ECE9E1;
  --muted:#A9A293; --txt-2:#A9A293; --txt-3:#6E6A60;
  --accent:#E3B341; --accent-dim:#9E7B2A; --accent-weak:#1C1710;
  --up:#E9BE55; --down:#7C86A8; --warn:#DB6D28;
  --blue:#6FA8FF; --purple:#9E86E0;
  --sel-bg:#1F1A10; --warn-bg:#2A2312; --err-bg:#2A1512;
  --chart-bg:#101319;
}
html[data-theme="gold"] body{background:
  radial-gradient(820px 380px at 96% -8%,rgba(227,179,65,.14),transparent 62%),
  radial-gradient(700px 420px at 4% 108%,rgba(111,168,255,.09),transparent 66%),var(--bg)!important}
html[data-theme="gold"] h1{text-shadow:0 0 30px rgba(227,179,65,.22)}
html[data-theme="neon"]{
  --bg:#FFFFFF; --panel:#FFFFFF; --panel2:#F6FEFF;
  --card:#FFFFFF; --card-2:#F6FEFF;
  --line:#12141A; --line-soft:#E3E6EC;
  --text:#0C0E14; --txt:#0C0E14;
  --muted:#454B57; --txt-2:#454B57; --txt-3:#8A909C;
  --accent:#00B8AC; --accent-dim:#C6F5F1; --accent-weak:#E6FF3D;
  --up:#0FA958; --down:#F0355A; --warn:#F0355A;
  --blue:#6D3BE8; --purple:#6D3BE8;
  --sel-bg:#E6FF3D; --warn-bg:#FFF7D6; --err-bg:#FFE9EC;
  --chart-bg:#FFFFFF;
}
html[data-theme="neon"] body{background:
  radial-gradient(620px 300px at 100% -6%,rgba(0,209,193,.13),transparent 62%),
  radial-gradient(560px 280px at -6% 0%,rgba(124,58,237,.10),transparent 66%),#fff!important}
html[data-theme="neon"] header{border-bottom:2px solid #12141A!important}
html[data-theme="neon"] h1{font-weight:900;color:#0C0E14}
html[data-theme="neon"] .kpi,html[data-theme="neon"] .card,html[data-theme="neon"] .chart-box{
  border:2px solid #12141A;box-shadow:4px 4px 0 #12141A}
html[data-theme="neon"] .badge{border:1.5px solid #12141A;background:#fff;color:#454B57}
html[data-theme="neon"] .badge b{color:#0C0E14}
html[data-theme="neon"] .sr-theme-pick select{border:2px solid #12141A;box-shadow:3px 3px 0 #12141A;background:#fff}
html[data-theme="neon"] .symrail button.on{background:#E6FF3D!important;border-color:#12141A!important;color:#0C0E14}
html[data-theme="neon"] .grp>label.scg-fake_breakout:has(input:checked){color:#C2502A}
html[data-theme="neon"] .score{color:#B4600F}
html[data-theme="neon"] tbody tr.sel .score{color:#0C0E14}
html[data-theme="light"]{
  --bg:#F6F6F3; --panel:#FFFFFF; --panel2:#F0F0EB;
  --card:#FFFFFF; --card-2:#F0F0EB;
  --line:#E4E4DE; --line-soft:#EEEAE3;
  --text:#1C1C1A; --txt:#1C1C1A;
  --muted:#4A4A45; --txt-2:#4A4A45; --txt-3:#8A8A84;
  --accent:#EB6834; --accent-dim:#F0DCC0; --accent-weak:#FFF1E4;
  --up:#1BAF7A; --down:#E34948; --warn:#D9534F;
  --blue:#2A78D6; --purple:#7A5AF8;
  --sel-bg:#FFF1E4; --warn-bg:#FFF3DF; --err-bg:#FDECEC;
  --chart-bg:#FFFFFF;
}
html[data-theme="light"] body{background:var(--bg)!important}
html[data-theme="light"] h1{color:#1C1C1A}
html[data-theme="light"] .grp>label.scg-fake_breakout:has(input:checked){color:#C2502A}
html[data-theme="light"] .score{color:#B4600F}
"""

THEME_JS = r"""<script id="sr-theme-js">
/* SR 四檔主題橋：?theme= → localStorage → postMessage(hub) → dark */
(function(){
 if(window.__SRT) return; window.__SRT=1;
 var ORD=['dark','gold','neon','light'];
 var LBL={dark:'\u263E \u9ED1\u591C',gold:'\u2726 \u6697\u91D1',neon:'\u26A1 \u9713\u8679',light:'\u2600 \u767D\u65E5'};
 var HUB=['https://hub.geminix.ccwu.cc','https://ogtyik.github.io'];
 var PAL={"gold": {"#0a0c10": "#090B0F", "#0d1117": "#090B0F", "#090b0f": "#090B0F", "#111827": "#090B0F", "#10141b": "#101319", "#101418": "#101319", "#161b22": "#151A21", "#12161c": "#101319", "#0f1420": "#101319", "#141a24": "#151A21", "#151b25": "#151A21", "#161c26": "#151A21", "#171d27": "#151A21", "#1c2128": "#151A21", "#1f262e": "#151A21", "#1e2530": "#241F15", "#2a333d": "#241F15", "#30363d": "#241F15", "#333333": "#241F15", "#21262d": "#241F15", "#242c38": "#241F15", "#e8edf4": "#ECE9E1", "#e6edf3": "#ECE9E1", "#eeeeee": "#ECE9E1", "#c6cfd9": "#ECE9E1", "#79828e": "#A9A293", "#8b98a5": "#A9A293", "#9da7b3": "#A9A293", "#9ca3af": "#A9A293", "#6e7681": "#A9A293", "#4b5563": "#A9A293", "#7f8c8d": "#A9A293", "#9aa4b2": "#6E6A60", "#8a9099": "#6E6A60", "#9aa0a6": "#6E6A60", "#f5a623": "#E3B341", "#e3b341": "#E3B341", "#e8a33d": "#E3B341", "#e8c46b": "#E3B341", "#f2c14e": "#E3B341", "#f59e0b": "#E3B341", "#c9a227": "#E3B341", "#9e6a03": "#E3B341", "#b98d2f": "#9E7B2A", "#2e9e6b": "#E9BE55", "#5ad18a": "#E9BE55", "#3fb950": "#E9BE55", "#e05252": "#7C86A8", "#e08585": "#7C86A8", "#dc2626": "#7C86A8", "#cc0000": "#7C86A8", "#f85149": "#7C86A8", "#a04040": "#7C86A8", "#4aa3df": "#6FA8FF", "#5b9bd5": "#6FA8FF", "#2563eb": "#6FA8FF", "#6cb8ff": "#6FA8FF", "#8e7cc3": "#9E86E0", "#b39ddb": "#9E86E0", "#241d10": "#9E7B2A", "#1a212d": "#1F1A10", "#3a2f14": "#2A2312", "#3a1717": "#2A1512"}, "neon": {"#0a0c10": "#FFFFFF", "#0d1117": "#FFFFFF", "#090b0f": "#FFFFFF", "#111827": "#FFFFFF", "#10141b": "#FFFFFF", "#101418": "#FFFFFF", "#161b22": "#F6FEFF", "#12161c": "#FFFFFF", "#0f1420": "#FFFFFF", "#141a24": "#F6FEFF", "#151b25": "#F6FEFF", "#161c26": "#F6FEFF", "#171d27": "#F6FEFF", "#1c2128": "#F6FEFF", "#1f262e": "#F6FEFF", "#1e2530": "#E3E6EC", "#2a333d": "#E3E6EC", "#30363d": "#E3E6EC", "#333333": "#E3E6EC", "#21262d": "#E3E6EC", "#242c38": "#E3E6EC", "#e8edf4": "#0C0E14", "#e6edf3": "#0C0E14", "#eeeeee": "#0C0E14", "#c6cfd9": "#0C0E14", "#79828e": "#454B57", "#8b98a5": "#454B57", "#9da7b3": "#454B57", "#9ca3af": "#454B57", "#6e7681": "#454B57", "#4b5563": "#454B57", "#7f8c8d": "#454B57", "#9aa4b2": "#8A909C", "#8a9099": "#8A909C", "#9aa0a6": "#8A909C", "#f5a623": "#00B8AC", "#e3b341": "#00B8AC", "#e8a33d": "#00B8AC", "#e8c46b": "#00B8AC", "#f2c14e": "#00B8AC", "#f59e0b": "#00B8AC", "#c9a227": "#00B8AC", "#9e6a03": "#00B8AC", "#b98d2f": "#C6F5F1", "#2e9e6b": "#0FA958", "#5ad18a": "#0FA958", "#3fb950": "#0FA958", "#e05252": "#F0355A", "#e08585": "#F0355A", "#dc2626": "#F0355A", "#cc0000": "#F0355A", "#f85149": "#F0355A", "#a04040": "#F0355A", "#4aa3df": "#6D3BE8", "#5b9bd5": "#6D3BE8", "#2563eb": "#6D3BE8", "#6cb8ff": "#6D3BE8", "#8e7cc3": "#6D3BE8", "#b39ddb": "#6D3BE8", "#241d10": "#C6F5F1", "#1a212d": "#E6FF3D", "#3a2f14": "#FFF7D6", "#3a1717": "#FFE9EC"}, "light": {"#0a0c10": "#F6F6F3", "#0d1117": "#F6F6F3", "#090b0f": "#F6F6F3", "#111827": "#F6F6F3", "#10141b": "#FFFFFF", "#101418": "#FFFFFF", "#161b22": "#F0F0EB", "#12161c": "#FFFFFF", "#0f1420": "#FFFFFF", "#141a24": "#F0F0EB", "#151b25": "#F0F0EB", "#161c26": "#F0F0EB", "#171d27": "#F0F0EB", "#1c2128": "#F0F0EB", "#1f262e": "#F0F0EB", "#1e2530": "#E6E4DD", "#2a333d": "#E6E4DD", "#30363d": "#E6E4DD", "#333333": "#E6E4DD", "#21262d": "#E6E4DD", "#242c38": "#E6E4DD", "#e8edf4": "#1C1C1A", "#e6edf3": "#1C1C1A", "#eeeeee": "#1C1C1A", "#c6cfd9": "#1C1C1A", "#79828e": "#4A4A45", "#8b98a5": "#4A4A45", "#9da7b3": "#4A4A45", "#9ca3af": "#4A4A45", "#6e7681": "#4A4A45", "#4b5563": "#4A4A45", "#7f8c8d": "#4A4A45", "#9aa4b2": "#8A8A84", "#8a9099": "#8A8A84", "#9aa0a6": "#8A8A84", "#f5a623": "#EB6834", "#e3b341": "#EB6834", "#e8a33d": "#EB6834", "#e8c46b": "#EB6834", "#f2c14e": "#EB6834", "#f59e0b": "#EB6834", "#c9a227": "#EB6834", "#9e6a03": "#EB6834", "#b98d2f": "#F0DCC0", "#2e9e6b": "#1BAF7A", "#5ad18a": "#1BAF7A", "#3fb950": "#1BAF7A", "#e05252": "#E34948", "#e08585": "#E34948", "#dc2626": "#E34948", "#cc0000": "#E34948", "#f85149": "#E34948", "#a04040": "#E34948", "#4aa3df": "#2A78D6", "#5b9bd5": "#2A78D6", "#2563eb": "#2A78D6", "#6cb8ff": "#2A78D6", "#8e7cc3": "#7A5AF8", "#b39ddb": "#7A5AF8", "#241d10": "#F0DCC0", "#1a212d": "#FFF1E4", "#3a2f14": "#FFF3DF", "#3a1717": "#FDECEC"}};
 var CAND={neon:{up:'#0FA958',down:'#F0355A'}};
 /* 半透明色（缺口帶、dataZoom 滑條、區間陰影）用 hex 表映射不到，另備一張 */
 var RGBA={
  gold:{'rgba(255,255,255,0.22)':'rgba(227,179,65,0.15)','rgba(22,27,34,0.6)':'rgba(36,31,21,0.72)',
        'rgba(48,54,61,0.35)':'rgba(227,179,65,0.10)','rgba(227,179,65,0.12)':'rgba(227,179,65,0.20)'},
  neon:{'rgba(255,255,255,0.22)':'rgba(0,184,172,0.13)','rgba(22,27,34,0.6)':'rgba(227,230,236,0.85)',
        'rgba(48,54,61,0.35)':'rgba(18,20,26,0.08)','rgba(227,179,65,0.12)':'rgba(0,184,172,0.20)'},
  light:{'rgba(255,255,255,0.22)':'rgba(28,28,26,0.07)','rgba(22,27,34,0.6)':'rgba(240,240,235,0.85)',
        'rgba(48,54,61,0.35)':'rgba(28,28,26,0.06)','rgba(227,179,65,0.12)':'rgba(235,104,52,0.16)'}};
 var CUR='dark';
 function ok(t){ return ORD.indexOf(t)>=0; }
 function pick(){ var q=null; try{ q=new URLSearchParams(location.search).get('theme'); }catch(e){}
   if(ok(q)) return q;
   try{ var s=localStorage.getItem('sr-theme'); if(ok(s)) return s; }catch(e){}
   return 'dark'; }
 function mapC(c){ if(CUR==='dark') return c;
   var k=String(c).toLowerCase().replace(/\s+/g,'');
   var r=RGBA[CUR]; if(r&&r[k]!==undefined) return r[k];
   var m=PAL[CUR]; if(!m) return c;
   return (m[k]!==undefined)?m[k]:c; }
 function deep(v){ if(typeof v==='string') return mapC(v);
   if(v&&v.nodeType) return v;
   if(v instanceof Date) return v;
   if(Array.isArray(v)){ var a=new Array(v.length); for(var i=0;i<v.length;i++) a[i]=deep(v[i]); return a; }
   if(v&&typeof v==='object'){ var o={}; for(var k in v){ o[k]=deep(v[k]); } return o; }
   return v; }
 function fixC(o){ var cs=CAND[CUR]; if(!cs||!o) return o;
   var a=o.series; if(!a) return o; if(!Array.isArray(a)) a=[a];
   for(var i=0;i<a.length;i++){ var s=a[i]; if(!s||s.type!=='candlestick') continue;
     s.itemStyle=s.itemStyle||{};
     s.itemStyle.color=cs.up; s.itemStyle.color0=cs.down;
     s.itemStyle.borderColor=cs.up; s.itemStyle.borderColor0=cs.down; }
   return o; }
 function patchEC(){ if(!window.echarts||echarts.__srPatched) return;
   var init=echarts.init, reg=[];
   echarts.init=function(){ var c=init.apply(echarts,arguments);
     if(c&&c.setOption){ var so=c.setOption.bind(c);
       c.setOption=function(o){ c.__srOpt=o; var r=[fixC(deep(o))]; for(var i=1;i<arguments.length;i++) r.push(arguments[i]); return so.apply(c,r); }; }
     reg.push(c); return c; };
   echarts.__srPatched=1; window.__srCharts=reg;
   window.__srRetint=function(){ for(var i=0;i<reg.length;i++){ var c=reg[i];
     if(c.__srOpt){ try{ c.setOption(c.__srOpt,{notMerge:true,lazyUpdate:false}); }catch(e){} } } }; }
 function apply(t,silent){
   if(!ok(t)) t='dark';
   CUR=t;
   document.documentElement.setAttribute('data-theme',t);
   try{ localStorage.setItem('sr-theme',t); }catch(e){}
   var sel=document.getElementById('theme-sel'); if(sel&&sel.value!==t) sel.value=t;
   patchEC(); if(window.__srRetint) window.__srRetint();
   if(!silent){ try{ window.dispatchEvent(new CustomEvent('srthemechange',{detail:{theme:t}})); }catch(e){} } }
 function mount(){
   if(document.querySelector('.sr-theme-pick')) return;
   var host=document.querySelector('header')||document.body;
   var flex=false; try{ flex=(getComputedStyle(host).display||'').indexOf('flex')>=0; }catch(e){}
   var w=document.createElement('label'); w.className='sr-theme-pick'+(flex?'':' fixed');
   var opts=''; for(var i=0;i<ORD.length;i++){ opts+='<option value="'+ORD[i]+'">'+LBL[ORD[i]]+'</option>'; }
   w.innerHTML='<select id="theme-sel" aria-label="\u4E3B\u984C\u5207\u63DB" title="\u4E3B\u984C">'+opts+'</select>';
   host.appendChild(w);
   var sel=w.querySelector('select'); sel.value=CUR;
   sel.addEventListener('change',function(){ apply(sel.value); }); }
 apply(pick(),true);
 if(document.readyState==='loading') document.addEventListener('DOMContentLoaded',function(){ mount(); patchEC(); if(window.__srRetint) window.__srRetint(); });
 else { mount(); patchEC(); if(window.__srRetint) window.__srRetint(); }
 window.addEventListener('storage',function(e){ if(e.key==='sr-theme'&&ok(e.newValue)) apply(e.newValue,true); });
 window.addEventListener('message',function(e){
   var same=(e.origin===location.origin);
   var fileok=(location.protocol==='file:'&&(e.origin==='null'||e.origin==='file://'));
   if(HUB.indexOf(e.origin)<0 && !same && !fileok) return;
   var t=(e.data&&e.data.theme)||e.data;
   if(typeof t==='string'&&ok(t)) apply(t,true); });
 window.SRTheme={apply:apply,get:function(){return CUR;}};
})();
</script>
"""


# 淺色主題圖表選項 → 深色終端風的「顏色替換表」（只換底/文字/軸/網格線/tooltip 的顏色，
# 系列語義色——牛藍 #2563EB、熊紅 #DC2626、南向綠、琥珀等——一律保留，因為正文與圖例都引用咗佢哋）。
# 注意：呢個映射只喺網頁 HTML 路徑（_echarts_init）生效；Discord PNG（write_overlay_spec）
# 保持淺色底，唔經呢度，唔受影響。
_DARK_COLOR_MAP = {
    "#EEEEEE": "#21262D",                        # 網格線
    "#111827": "#E6EDF3",                        # 現貨線／标签文字（黑→亮）
    # markLine 标签chip：保留**淺底**——标签文字係語義色（牛藍/熊紅 11px），
    # 深底上只有 ~3.7:1 達唔到 AA；淺底＋語義色文字両邊都顧及（覆核 P1-3a）。
    "rgba(255,255,255,0.85)": "rgba(230,237,243,0.92)",
    "#6B7280": "#9DA7B3",                        # 次级文字灰
    "#c00": "#F85149",                           # 警示紅（深底可讀版）
}


def _dark_chart(option: dict) -> dict:
    """把圖表 option 轉成深色終端風（v4.9）。

    做兩件事：
    1. 精確替換 _DARK_COLOR_MAP 入面的淺色主題專用顏色（整值匹配，唔做子字串替換）；
    2. 對「冇特別講明顏色」嘅 chrome（軸標籤/軸線/網格線/圖例/tooltip/標題/dataZoom 滑块）
       注入深色預設值——已明確設定嘅颜色一律 setdefault 不覆蓋，語義色因此保留。
    陰陽燭 itemStyle（有 color0/borderColor0 簽名）換成用戶 2026-12-09 指定口徑：
    **陽＝橘黃、陰＝灰**（與美股板塊輪動簡報同色係）。
    """
    def walk(o):
        if isinstance(o, dict):
            if "color0" in o or "borderColor0" in o:  # candlestick itemStyle signature
                return {"color": "#E3B341", "color0": "#9AA4B2",
                        "borderColor": "#E3B341", "borderColor0": "#9AA4B2"}
            return {k: walk(v) for k, v in o.items()}
        if isinstance(o, list):
            return [walk(v) for v in o]
        if isinstance(o, str) and o in _DARK_COLOR_MAP:
            return _DARK_COLOR_MAP[o]
        return o

    opt = walk(option)
    opt.setdefault("backgroundColor", "transparent")
    ts = opt.get("textStyle")
    if isinstance(ts, dict):
        ts.setdefault("color", "#E6EDF3")
    else:
        opt["textStyle"] = {"color": "#E6EDF3"}
    tt = opt.get("tooltip")
    if isinstance(tt, dict):
        tt.setdefault("backgroundColor", "#1C2128")
        tt.setdefault("borderColor", "#30363D")
        tt.setdefault("textStyle", {"color": "#E6EDF3"})
    lgs = opt.get("legend")
    lg_list = lgs if isinstance(lgs, list) else ([lgs] if isinstance(lgs, dict) else [])
    for lg in lg_list:
        if isinstance(lg, dict):
            lg.setdefault("textStyle", {"color": "#9DA7B3"})
    for axkey in ("xAxis", "yAxis"):
        ax = opt.get(axkey)
        axes = ax if isinstance(ax, list) else ([ax] if isinstance(ax, dict) else [])
        for a in axes:
            if not isinstance(a, dict):
                continue
            # 覆核 P1-3b：冇 axisLabel/axisLine/splitLine/nameTextStyle dict 嘅軸會落回
            # ECharts 默認深灰（#6E7079，≈3.5:1 達唔到 AA）→ 缺乜建乜再 setdefault，
            # 已明確設定嘅颜色照樣不覆蓋。
            al = a.get("axisLabel")
            if not isinstance(al, dict):
                al = {}
                a["axisLabel"] = al
            al.setdefault("color", "#9DA7B3")
            aal = a.get("axisLine")
            if not isinstance(aal, dict):
                aal = {}
                a["axisLine"] = aal
            ls = aal.get("lineStyle")
            if not isinstance(ls, dict):
                ls = {}
                aal["lineStyle"] = ls
            ls.setdefault("color", "#30363D")
            spl = a.get("splitLine")
            if not isinstance(spl, dict):
                spl = {}
                a["splitLine"] = spl
            ls2 = spl.get("lineStyle")
            if not isinstance(ls2, dict):
                ls2 = {}
                spl["lineStyle"] = ls2
            ls2.setdefault("color", "#21262D")
            nts = a.get("nameTextStyle")
            if not isinstance(nts, dict):
                nts = {}
                a["nameTextStyle"] = nts
            nts.setdefault("color", "#9DA7B3")
    # 覆核 P1-3b：markLine label 冇顯式 color 時 ECharts 默認色偏深，深底上近乎不可見
    # （chart_street 現貨标签、chart_south 零軸标签就係呢种）→ 主動補亮色；已有色不覆蓋。
    for ser in (opt.get("series") or []):
        if not isinstance(ser, dict):
            continue
        mls = ser.get("markLine")
        items = []
        if isinstance(mls, dict):
            items = mls.get("data") or []
        elif isinstance(mls, list):
            for m in mls:
                if isinstance(m, dict):
                    items += m.get("data") or []
        for m in items:
            if not isinstance(m, dict):
                continue
            lab = m.get("label")
            if not isinstance(lab, dict):
                lab = {}
                m["label"] = lab
            lab.setdefault("color", "#E6EDF3")
    ti = opt.get("title")
    if isinstance(ti, dict):
        if isinstance(ti.get("textStyle"), dict):
            ti["textStyle"].setdefault("color", "#E6EDF3")
        if isinstance(ti.get("subtextStyle"), dict):
            ti["subtextStyle"].setdefault("color", "#9DA7B3")
    dzs = opt.get("dataZoom")
    if isinstance(dzs, list):
        for dz in dzs:
            if isinstance(dz, dict) and dz.get("type") == "slider":
                dz.setdefault("borderColor", "#30363D")
                dz.setdefault("backgroundColor", "rgba(22,27,34,0.6)")
                dz.setdefault("fillerColor", "rgba(227,179,65,0.12)")
                dz.setdefault("handleStyle", {"color": "#E3B341", "borderColor": "#9E6A03"})
                dz.setdefault("moveHandleStyle", {"color": "#9E6A03"})
                dz.setdefault("textStyle", {"color": "#9DA7B3"})
                dz.setdefault("dataBackground", {"lineStyle": {"color": "#30363D"},
                                                 "areaStyle": {"color": "rgba(48,54,61,0.35)"}})
                dz.setdefault("selectedDataBackground",
                               {"lineStyle": {"color": "#9E6A03"},
                                "areaStyle": {"color": "rgba(227,179,65,0.15)"}})
    return opt


def _f(v, nd=2, dash="暫缺"):
    if v is None:
        return dash
    try:
        return f"{float(v):,.{nd}f}"
    except (TypeError, ValueError):
        return str(v)


def _pf(v, dash="暫缺"):
    """百分比带符号。"""
    if v is None:
        return dash
    try:
        return f"{float(v):+.2f}%"
    except (TypeError, ValueError):
        return str(v)


# --------------------------------------------------------------------------
# 程序生成的数据表（模块标题下注入）
# --------------------------------------------------------------------------
def _stock_net(data: dict, code: str) -> tuple[int, float | None, str] | None:
    """v5.32：整隻股票嘅持股淨變動（前 N 大參與者合計），用返上期快照對照。

    回 (淨變動股數, 佔上期合計%, 口徑備註)；冇足夠資料回 None。
    """
    code = str(code).zfill(5)
    cur = ((data.get("ccass") or {}).get("data") or {}).get(code) or {}
    prev = ((data.get("ccass_prev_snapshot") or {}).get("data") or {}).get(code) or {}
    c_rows = {str(r.get("id")): _num(r.get("shares")) for r in (cur.get("top") or [])}
    p_rows = {str(r.get("id")): _num(r.get("shares")) for r in (prev.get("top") or [])}
    common = {k for k in (set(c_rows) & set(p_rows)) if c_rows.get(k) is not None and p_rows.get(k) is not None}
    if not common:
        return None
    delta = int(sum(c_rows[k] - p_rows[k] for k in common))
    prev_sum = int(sum(p_rows[k] for k in common))
    pct = round(delta / prev_sum * 100, 3) if prev_sum else None
    return delta, pct, f"前 {len(common)} 大參與者合計（非全部參與者）"


def build_tables(data: dict) -> dict[str, str]:
    """返回 {模块关键词: markdown 表格}，供 inject_tables / 附录使用。"""
    tables: dict[str, str] = {}

    # ---- 模块 1：隔夜美股（常规盘收盘 + 盘后） ----
    us = data.get("us_market") or {}
    ah_map = {r.get("ticker"): r for r in (data.get("us_afterhours") or {}).get("rows") or []}
    # 延展时段口径：gb_ f[21..24] 在美股盘前时段(ET 04:00–09:30)会被盘前价占用（实测 10-30 19:36 那次全是 pre_market）
    _mix = (data.get("us_afterhours") or {}).get("window_mix") or {}
    _EL = "盤前" if (_mix.get("pre_market") and not _mix.get("after_hours")) else "盤後"
    # 美股盘中触发时，gb_ f[1] 是盘中最新价而不是收盘价（实测 22:42/23:5x 北京 = 美股盘中）
    _REG = "常規盤（盤中最新價）" if ((us.get("session_state") or "") in ("盘中", "盤中")) else "常規盤收盤"
    rows = [f"| 品種 | {_REG} | 漲跌 | 漲跌幅 | {_EL}最新 | {_EL}漲跌幅 | {_EL}時點(ET) |",
            "|---|---|---|---|---|---|---|"]
    idx_names = {"dji": "道瓊斯", "spx": "標普500", "ixic": "納斯達克"}
    for k, nm in idx_names.items():
        q = (us.get("indices") or {}).get(k)
        if q and q.get("last") is not None:
            rows.append(f"| {nm} | {_f(q.get('regular_close') or q.get('last'), 2)} | {_f(q.get('change'), 2)} "
                        f"| {_pf(q.get('pct'))} | 指數無{_EL}報價 | — | {q.get('session_end_et') or '—'} |")
    for sym, q in (us.get("megacap") or {}).items():
        if not q or q.get("last") is None:
            continue
        ahr = ah_map.get(sym) or {}
        ah = ahr.get("after_hours") or {}
        rows.append(f"| {sym} | {_f(q.get('regular_close') or q.get('last'), 2)} | {_f(q.get('change'), 2)} "
                    f"| {_pf(q.get('pct'))} | {_f(ah.get('last'), 2) if ah else '無/' + (ahr.get('no_ah_reason') or '暫缺')} "
                    f"| {_pf(ah.get('pct')) if ah else '—'} | {(ah.get('as_of_et') or '—')} |")
    for nm, q in (us.get("sectors") or {}).items():
        if q and q.get("last") is not None:
            sah = q.get("after_hours") or {}
            rows.append(f"| 板塊:{nm} | {_f(q.get('last'), 2)} | {_f(q.get('change'), 2)} | {_pf(q.get('pct'))} "
                        f"| {_f(sah.get('last'), 2) if sah else '無盤後'} | {_pf(sah.get('pct')) if sah else '—'} "
                        f"| {(sah.get('as_of_et') or q.get('session_end_et') or '—')} |")
    fut = (data.get("us_futures") or {}).get("futures") or {}
    # v3.3（fix.txt #4）：新浪 hf_NQ 是**纳斯达克100 E-mini**，不是纳斯达克综合指数；
    # 与 IXIC 现货直接比点位会误导（本表 IXIC 25,437 vs NQ 28,520），只能比涨跌幅方向。
    _FUT_NAME = {"納斯達克期貨": "納指100期貨（NQ）", "標普500期貨": "標普500期貨（ES）",
                 "道瓊斯期貨": "道瓊斯期貨（YM）", "VIX期貨": "VIX 期貨（VX）",
                 "富時A50期貨": "富時A50期貨（A50）"}
    for nm, q in fut.items():
        if q and q.get("last") is not None:
            rows.append(f"| **{_FUT_NAME.get(nm, nm)}**（連續報價，覆蓋盤后與亞洲時段） | {_f(q.get('last'), 2)} "
                        f"| {_f(q.get('change'), 2)} "
                        f"| {_pf(q.get('pct'))} | 不適用（本身就是連續價） | — | {q.get('date')} {q.get('time')}（北京時間） |")
    if len(rows) > 2:
        tables["美股"] = "\n".join(rows)
        tables["美股"] += ("\n\n> 比較口徑：期指（ES/NQ/YM）報的是**期貨点位**，與同名現貨指數点位不同"
                           "（NQ=納指100 E-mini，不是納斯達克綜合指數 IXIC；本表 IXIC 與 NQ 相差数千点属正常），"
                           "两者只能比**涨跌幅方向**，不能比点位高低。")
        if (us.get("session_state") or "") in ("盘中", "盤中"):
            tables["美股"] += ("\n\n> 口徑：本輪採集時**美股正在盤中**，因此「常規盤（盤中最新價）」是进行中的价格，"
                               "不是收盘价；涨跌幅也是当日盘中临时值。ADR 折溢价同理（对当日港股收盘基准仍可比）。")
        mix = (data.get("us_afterhours") or {}).get("window_mix") or {}
        if mix:
            _dist = "、".join(f"{k}={v}" for k, v in sorted(mix.items()))
            if mix.get("pre_market"):
                tables["美股"] += (f"\n\n> ⚠️ 「{_EL}」列的時間戳分布：{_dist}。其中有 {mix['pre_market']} 條落在 "
                                   "ET 04:00–09:30，屬**美股盤前**報價（新浪 gb_ 的 f[21..24] 在盘前时段会被盘前价占用），"
                                   "解读为「隔夜盘后」会错；表头已按多数口径改名，仍请逐行看 as_of_et。")
            elif not mix.get("after_hours"):
                tables["美股"] += (f"\n\n> AH 列時間戳分布：{_dist}（after_hours=真盤後 16:00–20:00 ET、"
                                   "pre_market=盤前、regular=盤中）。本期沒有落在盤後窗口的記錄 → "
                                   "「隔夜盤後」這一層缺失，隔夜方向請以期指（ES/NQ/A50）為準。")
            else:
                tables["美股"] += (f"\n\n> AH 列時間戳分布：{_dist}；after_hours 為**上一交易日 ET 16:00–20:00 的盤後終值**，"
                                   "可作隔夜指向（若美股今日尚未收市，今日盤後要等明早才有）。")

    # ---- 模块 3：ADR 折算（正式盘 vs 延展时段；延展时段口径由 window_mix 决定） ----
    _mix = (data.get("us_afterhours") or {}).get("window_mix") or {}
    _EL = "盤前" if (_mix.get("pre_market") and not _mix.get("after_hours")) else "盤後"
    adr = (data.get("adr") or {}).get("rows") or []
    _ADR_REG = "ADR現價（盤中）" if _REG.endswith("（盤中最新價）") else "ADR常規收盤"
    arows = [f"| 股票 | ADR隔夜漲跌幅 | ADR現價(USD) | ADS:普通股 | 折算(HKD/普通股) | 折溢價(常規盤) | ADR{_EL}(USD) | {_EL}折算 | {_EL}折溢價 | 港股參考收(HKD)(來源) |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for r in adr:
        reg = r.get("regular") or {}
        ah = r.get("after_hours") or {}
        ratio = (config.ADR_MAP.get(r.get("hk_code")) or {}).get("ratio")
        no_hk = not str(r.get("hk_code") or "").endswith(".HK")
        ref_txt = "無港股對標" if no_hk else f"{_f(r.get('hk_ref_close'))}（{r.get('hk_ref_source') or '—'}）"
        _p = (r.get("adr") or {}).get("pct")
        _p_txt = ("—（收盤定價，無盤後成交）" if (_p == 0 and (r.get("ah_note") or "").startswith("OTC"))
                  else _pf(_p))
        arows.append(
            f"| {r.get('name')} | {_p_txt} | {_f(reg.get('adr_usd'))} | 1:{ratio if ratio else '—'} | {_f(reg.get('implied_hkd'))} "
            f"| {('—' if no_hk else _pf(reg.get('discount_pct')))} "
            f"| {_f(ah.get('adr_usd')) if ah else (r.get('ah_note') or '—')} | {_f(ah.get('implied_hkd')) if ah else '—'} "
            f"| {('—' if no_hk else _pf(ah.get('discount_pct')) if ah else '—')} | {ref_txt} |")
    if len(arows) > 2:
        u = (data.get("adr") or {}).get("usdhkd") or {}
        tables["ADR"] = ("\n".join(arows)
                         + "\n\n> **兩個百分比唔同義**：「ADR隔夜漲跌幅」＝ADR 自己嘅漲跌（第 2 列）；"
                           "「折溢價」＝折算價相對港股收市嘅溢價/折價（負數＝折價），**唔係跌幅**，兩者唔准混用。"
                         + f"\n> USDHKD = {_f(u.get('last'), 4)}（{u.get('time') or '-'}，中間價口徑）；"
                           "折算價 = ADR(USD) × USDHKD ÷ (ADS:普通股比率)，比率随拆股變化（騰訊1:1、阿里1:8、美團1:2、"
                           "京東1:2、百度1:8、網易1:5），拆合股後需核對 config.ADR_MAP.ratio。"
                           "拼多多無港股對標，僅作中概代理，不計折溢價。")
        if _EL == "盤前":
            tables["ADR"] += ("\n> ⚠️ 口徑：本表「盤前」列取自新浪 gb_ f[21..24]（ET 04:00–09:30 的盘前报价），"
                              "**不是上一交易日的盘后**；与「折溢價(正式盤)」对比时请注意两者代表的时点不同。")

    # ---- 模块 4：夜期与基差 ----
    f4 = data.get("futures") or {}
    if not (data.get("gates") or {}).get("night_sig", True):
        # v5.8 gate（用戶 2026-12-10：減噪）：基差無顯著變化 → 模組 3 只出一行（v5.29：模組 9 已取消）
        tables["夜期"] = ("> 基差變化 insignificant（|Δ基差| ＜ "
                          f"{config.NIGHT_BASIS_SIG_PTS} 點），夜期基差無顯著變化——結論由程式嘅期貨/夜期影響塊承擔。")
    elif f4.get("futures"):
        q = f4["futures"]
        cash = f4.get("hsi_cash") or {}
        basis = f4.get("basis")
        basis_txt = "暫缺" if basis is None else ("%+.2f 點" % basis)
        if basis is not None and f4.get("basis_suspect"):
            basis_txt += "（標記 suspect，僅供參考）"
        tables["夜期"] = (
            "| 項目 | 數值 |\n|---|---|\n"
            f"| 恒指期貨最新 | {_f(q.get('last'), 2)}（{_f(q.get('change'),2)} / {_pf(q.get('pct'))}） |\n"
            f"| 期貨數據時點 | {q.get('date')} {q.get('time')} |\n"
            f"| 恒指現貨收盤 | {_f(cash.get('last'), 2)}（{_pf(cash.get('pct'))}，as_of {f4.get('cash_as_of') or '—'}） |\n"
            f"| 期現基差 | {basis_txt} |\n"
            f"| 持倉量(OI) | {f4.get('oi_note') or '暫缺'} |")
        _oi = f4.get("oi") or {}
        if _oi.get("status") == "ok":
            tables["夜期"] += (
                f"\n\n> 持倉量口徑：新浪**主連拼接**日線（非港交所分月合約），`position` 欄 2021-03-12 起先有值；"
                f"最新 {int(_oi['oi']):,} 張喺自身歷史（{_oi['oi_min']:,}–{_oi['oi_max']:,} 張）嘅 "
                f"{_oi['oi_pct_rank']}% 分位（⚠️ 分位喺**拼接序列**上計，受換月影響，只作粗參考）"
                + (f"；5 日持倉 × 5 日價格象限＝**{_oi['quadrant_5d']}**" if _oi.get("quadrant_5d") else "")
                + f"。⚠️ 換月會造成人造跳變，單日 |ΔOI|>25% 已標記。回測結論：{_oi.get('verdict', '')}。"
                "持倉量變化只當**倉位狀態描述**，唔准當方向訊號。")

    # ---- 模块 5：南向资金 ----
    sb = data.get("southbound") or {}
    srows = ["| 交易日 | 滬港股通 | 深港股通 | 合計 | 恒指漲跌 |", "|---|---|---|---|---|"]
    for h in (sb.get("history") or [])[-10:]:
        srows.append(f"| {h.get('date')} | {_f(h.get('sh2hk'))} | {_f(h.get('sz2hk'))} "
                     f"| {_f(h.get('total'))} | {_pf(h.get('index_change'))} |")
    if len(srows) > 2:
        tables["南向"] = ("\n".join(srows)
                          + f"\n\n> 口徑：{sb.get('unit') or '億元'}（幣種未逐一核實，見 README 已知限制）；"
                            f"源：{sb.get('source')}；本表與下方南向圖**同一窗口**（近 {min(10, len((sb.get('history') or [])))} 個交易日）。")
    # ---- 模块 6：板块（港股权重） ----
    hk = (data.get("hk_stocks") or {}).get("stocks") or {}
    if hk:
        hrows = ["| 股票 | 收盤 | 漲跌幅 | 成交額(億港元) | 成交量(股) |", "|---|---|---|---|---|"]
        for c, v in sorted(hk.items(), key=lambda kv: (kv[1].get("pct") if kv[1].get("pct") is not None else 0),
                           reverse=True):
            hrows.append(f"| {v.get('name')}({c}) | {_f(v.get('last'), 3)} | {_pf(v.get('pct'))} "
                         f"| {_f(v.get('turnover_yi_hkd'), 1)} | "
                         f"{format(int(v['volume_share']), ',') if v.get('volume_share') else '—'} |")
        tables["板塊"] = "\n".join(hrows)
        mkt = [b for b in ((data.get("hsi_history") or {}).get("HSI") or []) if b.get("amount_yi_hkd")]
        if mkt:
            tables["板塊"] += (f"\n\n> 恒指整市成交額：{mkt[-1].get('date')} 為 {_f(mkt[-1].get('amount_yi_hkd'), 0)} 億港元；"
                              "量能縮放請对比 hsi_history 逐日 amount_yi_hkd（個股成交額與整市口徑不同，勿混用）。")

    # ---- 模块 8：CCASS 差分（真信号） ----
    # v3.8：股票列同时给出中文名（config.HK_CORE），否则模型会自己猜名字——线上把 00939 建行写成「中行」两次
    def _stk(code: str) -> str:
        nm = (getattr(config, "HK_CORE", {}) or {}).get(str(code), "")
        return f"{code} {nm}".strip()

    cd = data.get("ccass_diff") or {}
    _gates = data.get("gates") or {}
    if not _gates.get("ccass_sig", True):
        # v5.8 gate（用戶 2026-12-10：減噪）：無顯著變動只出一行，唔出全表
        _mx = _gates.get("ccass_max_pct")
        tables["CCASS"] = ("> 本期核心權重持倉**無顯著變動**"
                           + (f"（最大 |Δ| {_mx:.2f}% ＜ 閾值 {config.CCASS_SIG_PCT:.2f}%）"
                              if _mx is not None else "")
                           + "，模組正文從簡；明細見 data.json / 圖表。")
    elif cd.get("status") == "ok" and cd.get("moved"):
        # v5.32（12-24 事故）：「增減%」其實係**該參與者自身持股變動%**，線上被讀成
        # 「2800 淨流出 53.242%」。→ 加股票層合計表＋改列名，令兩種口徑一眼分得開。
        nrows = ["| 股票（代碼） | 全體參與者合計淨變動(股) | 佔上期合計% | 備註 |",
                 "|---|---|---|---|"]
        for code in cd["moved"]:
            net = _stock_net(data, code)
            if net is None:
                continue
            delta, pct, note = net
            nrows.append(f"| {_stk(code)} | {delta:+,} | {_pf(pct)} | {note} |")
        crows = ["| 股票 | 參與者（ID） | 持股(股) | 增減(股) | 該參與者變動% | 佔CCASS總持股 |",
                 "|---|---|---|---|---|---|"]
        for code, lst in cd["moved"].items():
            for r in lst[:4]:
                _pt = r.get("pct_of_total")
                if isinstance(_pt, (int, float)):
                    _pt = f"{_pt:.4f}%"
                crows.append(f"| {_stk(code)} | {_cc_name(r['participant'], r.get('id'))} | {_f(r['shares'], 0)} | {r['delta']:+,} "
                             f"| {_pf(r['delta_pct'])} | {_pt if _pt else '—'} |")
        tables["CCASS"] = ("\n".join(nrows) + "\n\n" + "\n".join(crows)
                           + f"\n\n> 差分區間：{cd.get('prev_date')} → {cd.get('cur_date')}；"
                             "**口徑**：上表＝整隻股票（前 N 大參與者合計）淨變動；下表「該參與者變動%」"
                             "＝單一席位自己持股嘅變動百分比（席位規模細就會出現 -50% 之類），"
                             "**唔係整隻股票嘅淨流出比例，亦唔係佔總持股比例**——講股票層要用上表。"
                           + _CCASS_GLOSS)
    else:
        snap = (data.get("ccass") or {}).get("data") or {}
        if snap:
            crows = ["| 股票 | 參與者（ID） | 持股(股) | 佔比 |", "|---|---|---|---|"]
            for code, v in snap.items():
                for r in (v.get("top") or [])[:4]:
                    crows.append(f"| {_stk(code)} | {_cc_name(r['participant'], r.get('id'))} | "
                                 f"{_f(_num(r['shares']), 0)} | {r.get('pct') or '—'} |")
            tables["CCASS"] = ("\n".join(crows)
                               + "\n\n> " + (cd.get("note") or "本期無差分，僅靜態快照") + _CCASS_GLOSS)

    # v5.9：異常席位變動表＋散戶/機構背離度＋類別合計（seat 分析；gate 唔顯著時唔出）
    _ca = data.get("ccass_analysis")
    if _ca is None and (data.get("ccass_diff") or {}).get("status") == "ok":
        # 舊快照重渲染（rerender_html）冇 ccass_analysis 鍵 → 即場計（prev/hist 缺，
        # 新入席判定會跳過、見 ccass.analyze 嘅 prev guard）
        try:
            from . import ccass as _cc_lazy
            _ca = _cc_lazy.analyze(data.get("ccass") or {}, data.get("ccass_diff") or {},
                                   None, None)
        except Exception:  # noqa: BLE001
            _ca = None
    if _ca and _ca.get("status") == "ok" and _gates.get("ccass_sig", True):
        _an = _ca.get("anomalies") or []
        _seat_lines: list[str] = []
        if _an:
            _arows = ["| 股票 | 席位 | 類別 | Δ股數 | Δ佔總持股 | 注記 |",
                      "|---|---|---|---|---|---|"]
            for a in _an[:10]:
                _arows.append(f"| {a['code']} | {a['id']} {a['name']} | {a['class_label']} "
                              f"| {a['delta']:+,} | {a['delta_total_pct']:+.3f}% | {a['note']} |")
            _seat_lines.append("\n".join(_arows))
        _dv = _ca.get("divergence") or {}
        if _dv:
            _seat_lines.append(
                f"> 散戶 vs 機構背離（top-seat 口徑、T+1）：散戶券商合計 "
                f"{_dv.get('retail', 0):+,} 股 vs 託管銀行合計 {_dv.get('custodian', 0):+,} 股"
                f"（差額 {_dv.get('diff', 0):+,}；北水 {_dv.get('northbound', 0):+,}）。"
                f"{_dv.get('note', '')}")
        _cats = _ca.get("categories") or {}
        if _cats:
            _seat_lines.append(
                "> 類別席位合計 Δ（股）：" + "、".join(f"{k} {v:+,}" for k, v in _cats.items())
                + "。⚠ 投行席位多為對沖倉、唔係方向性看法；分類係概率標籤、唔係身份證。")
        if _seat_lines:
            # v5.0 起 _INJECT_KEYS 空＝程式表不注入正文 → seat 塊改行显式插入模組 6 標題下
            tables["CCASS_SEAT"] = "\n\n".join(_seat_lines)

    # ---- 模块 11（v4.8）：期權與大戶持倉（HKEX 免費官方數據）----
    # 表格由 hkexdata/optionspos 機械產生；模型只准解讀，不得改寫數字。
    op = data.get("options_pos") or {}
    if op:
        try:
            from . import optionspos as _op
            tables["期權"] = _op.table(op)
        except Exception:  # noqa: BLE001
            log.exception("期權持倉表格產生失敗（該節會標『表格生成失敗』而非留空）")
            tables["期權"] = "> ⚠️ 期權與大戶持倉表格生成失敗，本期該節數字不可信。"

    # ---- 模块 11：开盘路径判定的程序侧输入（高開低走/低開高走这类反转要靠这些） ----
    dv = data.get("derived") or {}
    if dv:
        from . import derived as _derived
        tables["預測"] = _derived.markdown_table(dv)

    # ---- 模块 10（v4.3，v4.8 起預設退用）：三系統技術判斷表格 ----
    # SYSTEMS_ON=0 → data["systems"] 唔存在 → 唔產生「系統」表（避免留低一個空標題）。
    sy = data.get("systems") or {}
    if sy:
        try:
            from . import systems as _systems
            if sy.get("status") == "ok":
                tables["系統"] = _systems.table(
                    sy, (data.get("prediction_review") or {}).get("systems_track"), data)
            else:
                tables["系統"] = ("### 10A｜三系統本期不可用\n\n"
                                  + str(sy.get("note") or sy.get("status"))
                                  + "\n\n> 按資料契約：缺數據就降級說明，不用近似值補出一個方向。")
        except Exception as e:  # noqa: BLE001
            log.warning("三系統表格生成失敗：%s", e)
    # ---- 模块 11（v4.7）：日內執行層 10D（日線 → 5m 切入 → 30m 止損/盈虧比 → 只掛當日單）----
    # v4.8.3：三系統退用後呢張表唔再掛喺「系統」鍵下面（之前會變成附錄入面一個空「### 系統」標題），
    # 改用「日內」鍵並注入到模組 11，模型先至可以照抄方向判斷一行、唔會誤寫「本期無 30 分鐘數據」。
    i30 = data.get("intraday") or {}
    if i30:
        try:
            from . import intraday as _intraday
            key = "系統" if tables.get("系統") else "日內"
            tables[key] = (tables.get(key) or "") + _intraday.table(i30, data)
        except Exception as e:  # noqa: BLE001
            log.warning("多週期表格生成失敗：%s", e)
    return tables


def _num(s):
    try:
        return int(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None


# v3.3（fix.txt #5/#6）：CCASS 参与者中文名 + 术语纠正。
# CCASS 参与者 ID 是关键：A00003/A00004 都叫 CHINA SECURITIES DEPOSITORY AND CLEARING，
# 但一个是沪港通（沪侧结算通道）、一个是深港通（深侧结算通道），持股不同、必须按 ID 区分；
# 它们是内地投资者经**港股通**买入后在 HKEX 的托管记录（南向），写成「北向」是方向性错误。
_CC_ALIAS = {
    "A00003": "中國結算（港股通·滬通道）",
    "A00004": "中國結算（港股通·深通道）",
    "C00019": "匯豐（代客通道）", "C00010": "花旗（代客通道）", "C00039": "渣打（代客通道）",
    "B01161": "UBS", "B01451": "高盛", "B01274": "摩根士丹利", "B01555": "摩根大通",
}
_CCASS_GLOSS = ("\n> 術語口徑：`A00003/A00004` 均為中國證券登記結算（CSDC），分別是**港股通滬/深兩條結算通道**的托管记录，"
                "代表内地投资者经港股通（南向）持有的股份，**不是「北向」**；同一股票出现两行 CSDC 属正常。"
                "正文引用增减持时必须带 ID，避免与同名行混淆。")


def _cc_name(name, pid: str = "") -> str:
    pid = str(pid or "").upper().strip()
    zh = _CC_ALIAS.get(pid)
    out = f"{name}（{pid}）" if pid else str(name)
    return f"{out}｜{zh}" if zh else out


# 程序注入块的起止标记（Discord 摘要据此剔除；markdown 渲染器不显示 HTML 注释）
_PROG_BEGIN = "<!-- PROGRAM-BLOCK-BEGIN 以下内容由程式產生，數字以此為準 -->"
_PROG_END = "<!-- PROGRAM-BLOCK-END -->"


_PATH_SEG = r"[A-Za-z0-9_\u4e00-\u9fff]+"
# 字段路径可能带中文段（实测模型写 sectors.科技.regular_close：上一版只匹配 ASCII 段，
# 于是中文段之后的路径没删掉，还把斜体星号留在原地 → 线上出现 megacap[</em>] 这类乱码）。
# 所以：段内允许 CJK；首段必须小写开头（避免把 U.S. 这种正常写法删掉）；
# 并且把包裹路径的 * _ ` 一起删，防止留下空的 emphasis 标记被 Markdown 配对成斜体。
_FIELD_PATH = re.compile(r"[*_`]{0,3}(?<![A-Za-z0-9_])[a-z][a-z0-9_]+(?:\." + _PATH_SEG + r"|\[[0-9]{0,4}\])+\.?(?![\d])(?:\s*=\s*[^\s，。；、）)】]*)?[*_`]{0,3}")
_FIELD_KV = re.compile(r"[*_`]{0,3}\b[a-z][a-z0-9_]{3,}\s*=\s*(?:true|false|True|False|None|null|-?[\d.]+)[*_`]{0,3}")
# 反引號包住的純 ASCII 片段（字段名／路徑／key=value）一律剔走；含中文嘅反引號唔郁。
_BT_FIELD = re.compile(r"`[A-Za-z0-9_./\[\]()=+\-%]{4,}`")
# v5.29（用戶：(derived.structure.bull_6d_net_pct/bear_6d_net_pct) 呢類英文串不用放文章）：
# 斜線分隔嘅字段路徑（dot 段＋slash 段）——_FIELD_PATH 只 cover dot 段，呢啲漏走。
_PATH_SLASH = re.compile(r"(?<![A-Za-z0-9_])[a-z][a-z0-9_]+(?:\.[a-z0-9_]+)+(?:/[a-z0-9_]+)+")


def _normalize_bullets(line: str) -> str:
    """把 `* 项目` 这种单星号列表统一成 `- 项目`。

    模型有时用 `*` 做列表符（有时还和 `*斜体*` 混在一行），markdown 转 HTML 时会把配不上对的
    星号变成 <em>，线上出现过「megacap[</em>]」这类乱码（fix.txt 一.4）。
    只处理「星号 + 空格」开头的行；`*text*` 这种斜体没有空格，不会误伤。
    """
    return re.sub(r"^(\s*)\*(\s+)", r"\1- \2", line, count=1)


def _strip_field_paths(line: str) -> str:
    """把正文里夹带的字段路径（bear_heavy.band、rates_assets.vix、bull_6d_strict=false…）机械剔除。

    prompt 里几版都要求「别在正文写路径」，但模型照旧（实测 10-31 17:5x 那次模块 9 又写了
    `ratio`、`bear_heavy.band`、`bull_6d_strict=true`）。既然要求不管用，就在渲染层删掉：
    只删路径本身，保留它旁边的数字/单位，读者看到的仍是完整信息。表格行/标题行不动。
    """
    if line.lstrip().startswith(("|", "#", "<!--", "`")):
        return line
    if ("." not in line and not re.search(r"[a-z_]{4,}\s*=\s*\w", line)
            and not _BT_FIELD.search(line)):
        return line
    s = line
    for m in list(re.finditer(r"https?://\S+|www\.\S+", s)):        # 保护 URL
        s = s.replace(m.group(0), " ")
    # v4.8.5：反引號包住嘅**純 ASCII** token 一律當字段路徑刪走。
    #   線上 45757805548 實測：模型寫「4 週顯著上升 +6.8%（`atm_chg_4w`）」呢類裸字段名，
    #   舊規則要麼有 `.` 要麼有 `=值`，全部漏走；而 `roll_suspect=持倉量單日 +95% → …` 呢種
    #   只刪到第一個空格，留低半句（「基差 +14.48 點， 僅供參考**」呢類殘缺）。
    s = re.sub(r"`\s*[A-Za-z_][A-Za-z0-9_]*\s*=\s*([^`]*)`", r"\1", s)   # `key=說明` → 說明（留低中文解釋）
    s = _BT_FIELD.sub("", s)
    s = _FIELD_PATH.sub("", s)
    s = _PATH_SLASH.sub("", s)  # v5.29：slash 分隔字段路徑
    s = _FIELD_KV.sub("", s)
    s = re.sub(r"\*\*\s*\*\*", "", s)                                # 刪走字段後留低嘅空粗體對
    s = re.sub(r"[（(]\s*[，,]\s*", "（", s)                          # （，xxx → （xxx
    s = re.sub(r"[，,]\s*[)）]", "）", s)                              # xxx，） → xxx）
    s = re.sub(r"[（(]\s*[)）]", "", s)                              # 空括号
    s = re.sub(r"([，、；])\s*(?=[，、；])", "", s)                    # 删掉路径后留下的连续标点
    s = re.sub(r"(?<=[一-鿿（【])\s*[，,](?=\s*\d)", " ", s)           # 「另有 ，986.3 張」→「另有 986.3 張」
    s = re.sub(r"^[\s，、；]+", "", s)                                # 行首残留标点
    # （不再单独删「孤立句点」：实测会误伤 e.g. / U.S. 这类正常缩写；
    #   路径结尾的点号已由 _FIELD_PATH 里的 `\.?(?![\d])` 吃掉）
    s = re.sub(r"\s+([，。、；）])", r"\1", s)
    s = re.sub(r"\s{2,}", " ", s)
    s = re.sub(r"（\s*）", "", s)
    return s


def strip_program_blocks(text: str) -> str:
    """去掉程序注入块（表格、派生指标、口径阈值、五路径骨架）。

    Discord 摘要只给读者看模型的结论，程序证据在附件 md/html 里看。
    没有标记的旧快照/旧正文则退化到按标题剔除。
    """
    if not text:
        return text
    out, skip = [], False
    has_marks = _PROG_BEGIN in text
    for ln in text.splitlines():
        s = ln.strip()
        if s == _PROG_BEGIN or s.startswith("<!-- 以下數據表由程式"):
            skip = True
            continue
        if s == _PROG_END:
            skip = False
            continue
        if not skip and not has_marks and (s.startswith("**反轉/延續線索") or s.startswith("**口徑與閾值")
                                           or s.startswith("**五條開盤路徑的證據骨架")
                                           or s.startswith("**派生指標")):
            skip = True          # 没有起止标记时的退化路径
            continue
        if not skip:
            out.append(ln)
    return "\n".join(out)


# 模块关键词 → 注入位置（按 ## 标题匹配）
_INJECT_KEYS: list[tuple[str, list[str]]] = []  # v5.0（2026-12-09 用户要求：各模块只简易总结、数据改看图；表格注入停用但机制保留，日后想恢复填返 keys 即可）



def _clean_content(text: str) -> str:
    """清掉模型输出里的替换字符/孤立代理对（实测标题出现「\ufffd 港股盤前市場簡報」乱码）。

    成因：LLM 返回的 emoji 有时是半个代理对（surrogate），拼进 md/html 就变成替换字符。
    我们不猜它原本是什么，直接删掉坏字符，保证标题与正文可读。
    """
    if not text:
        return text
    text = re.sub(r"[\ud800-\udfff]", "", text)          # 孤立代理对
    text = text.replace("\ufffd", "")                     # U+FFFD 替换字符
    text = re.sub(r"^\s*[\s]*\uFFFD+", "", text, flags=re.M)
    return text


_CONCLUSION_KW = ("預期", "focus", "風險", "因為", "所以", "判斷", "方向", "訊號", "警告",
                  "注意", "反指", "回測", "勝率", "暗示", "建議", "watch", "留意", "機會", "壓力", "支撐")
_NUM_TOK_RE = re.compile(r"\d[\d,]*(?:\.\d+)?%?")


def _dedup_restatements(content: str, tables: dict[str, str]) -> str:
    """v5.8 減噪（用戶 2026-12-10）：刪「只復述程式表數字」的短句。

    規則保守：一句入面所有數字 token 都見於程式表、句長 ≤50 字、且冇結論關鍵詞
    （預期/風險/判斷/方向/訊號…）先刪；有判斷含義的句子一律保留。
    """
    if not content or not tables:
        return content
    tbl_toks: set[str] = set()
    for t in tables.values():
        tbl_toks |= {m.group(0) for m in _NUM_TOK_RE.finditer(t)}
    if not tbl_toks:
        return content
    out_lines: list[str] = []
    for ln in content.split("\n"):
        s = ln.strip()
        if not s or s.startswith(("#", "|", ">", "<!--", "-")):
            out_lines.append(ln)
            continue
        parts = re.split(r"(?<=。)|(?<=；)", ln)
        kept = []
        for p in parts:
            toks = {m.group(0) for m in _NUM_TOK_RE.finditer(p)}
            if (toks and toks <= tbl_toks and len(p.strip()) <= 50
                    and not any(k in p for k in _CONCLUSION_KW)):
                continue
            kept.append(p)
        out_lines.append("".join(kept))
    return "\n".join(out_lines)


def _insert_after_title(content: str, block: str, kws: tuple[str, ...]) -> str:
    """v5.32：按**標題關鍵詞**插塊（唔再靠模組編號——12-24 事故就係編號漂移，
    牛熊表插咗入「期權」節）。搵唔到標題就原樣返回（唔好把塊堆去尾）。
    """
    if not block:
        return content
    lines = content.split("\n")
    for i, ln in enumerate(lines):
        m = re.match(r"^##\s*(?:\d+\s*[.、]\s*)?(.+?)\s*$", ln.strip())   # 只認模組級標題
        if not m:
            continue
        title = m.group(1).lower()
        if all(k.lower() in title for k in kws):
            return "\n".join(lines[:i + 1] + ["", block] + lines[i + 1:])
    return content


def _insert_after_module6(content: str, block: str) -> str:
    """v5.32：CCASS 明細塊插「資金流向與持倉結構」節（舊：模組 5）。"""
    return _insert_after_title(content, block, ("資金流向",))


def _insert_after_module7(content: str, block: str) -> str:
    """v5.32：牛熊街貨分析塊插「牛熊證街貨分布分析」節。"""
    return _insert_after_title(content, block, ("牛熊",))


def _insert_after_module_opt(content: str, block: str) -> str:
    """v5.32：期權倉位規模 leading 句插「期權與大戶持倉」節（新嘅模組 1）。"""
    return _insert_after_title(content, block, ("期權",))


def _strip_key_changes(content: str) -> str:
    """v5.29（用戶：關鍵變動逐股清單不用顯示）：line-level 剔除——
    「**關鍵變動**：」開首嗰行連同佢下面嘅逐股清單 bullet，直到下一個 **粗體標籤** 或空行。
    （md 實測係一個 paragraph 入面嘅 soft-break 清單，paragraph-level 捉唔到。）"""
    out = []
    skipping = False
    for ln in content.split("\n"):
        t = ln.lstrip().lstrip("*")
        if t.startswith("關鍵變動"):
            skipping = True
            continue
        if skipping:
            if ln.strip() == "" or ln.lstrip().startswith("**"):
                skipping = False
                out.append(ln)
            continue
        out.append(ln)
    return "\n".join(out)


def _insert_after_module3(content: str, block: str) -> str:
    """v5.32：期貨/夜期影響塊插「夜期與期指」節（新嘅模組 3）。"""
    return _insert_after_title(content, block, ("夜期",))


def inject_tables(content: str, tables: dict[str, str],
                  key_map: list[tuple[str, list[str]]] | None = None) -> tuple[str, list[str]]:
    """把程序生成的表格插到对应模块标题下方。返回 (新正文, 未能注入的表名)。

    v3.4 关键修正（实测 10-31 那次）：模型有时把模块标题写成 `### 1. …`（h3）而不是 `## 1.`，
    旧正则只认 `## 数字.` → **七张程序表格全部没插进去**，模型只能自己编表格与列
    （「今日预期观察方向」那种自制列、ADR 拼多多正文与表不一致、支持阻力层级乱，根子都在这里）。
    现在容忍 2–4 级标题；并对没匹配上的表做第二轮模糊注入。
    """
    if not tables:
        return content, []
    eff = _INJECT_KEYS if key_map is None else key_map
    if not eff:
        # v5.0：注入鍵為空（用戶要求各模块不羅列、數字看圖）→ 不注入、也唔准跌入附錄；
        # 只保留正文清理（剔字段路徑／bullet 正規化）。
        return _clean_content(content), []
    content = _clean_content(content)
    lines = content.split("\n")
    used: set[str] = set()
    out: list[str] = []
    i = 0
    while i < len(lines):
        ln = lines[i]
        # 正文里的字段路径剔除（表格行/标题/标记行不动，避免破坏表格与标题）
        if not ln.lstrip().startswith(("|", "<!--", "#", "`")):
            ln = _normalize_bullets(_strip_field_paths(ln))
        out.append(ln)
        m = re.match(r"^#{2,4}\s*\d+\.\s*(.+?)\s*$", ln.strip())
        if m:
            title = m.group(1)
            for key, kws in eff:
                tbl = tables.get(key)
                if not tbl or key in used:
                    continue
                if all(k.lower() in title.lower() for k in kws):
                    out.append("")
                    # v3.5：给程序注入块加起止标记，Discord 摘要据此剔除（正文里那些
                    # 「反轉/延續線索」「口徑與閾值」是给我们的、不是给读者的）
                    out.append(_PROG_BEGIN)
                    out.append(tbl)
                    out.append(_PROG_END)
                    out.append("")
                    used.add(key)
        i += 1
    # 第二轮：标题写法不规范（无编号/用了别的词）时，按关键词宽松匹配再插一次
    # v5.9：CCASS_SEAT 塊行显式插入（_insert_after_module6），唔行 inject/missed 通道
    missed = [k for k in tables if k not in used and not k.startswith("CCASS_SEAT")]
    if missed:
        out2: list[str] = []
        for ln in out:
            out2.append(ln)
            m2 = re.match(r"^#{2,4}\s*(.+?)\s*$", ln.strip())
            if not m2:
                continue
            title = m2.group(1)
            for key in list(missed):
                for k in dict(eff).get(key, []):
                    if k.lower() in title.lower():
                        out2 += ["", _PROG_BEGIN, tables[key], _PROG_END, ""]
                        missed.remove(key)
                        used.add(key)
                        break
        out = out2
    missed = [k for k in tables if k not in used and not k.startswith("CCASS_SEAT")]
    return "\n".join(out), missed


_TODAY_MAP = (("今日開盤", "下一交易日開盤"), ("今日开盘", "下一交易日開盤"),
              ("今日焦點", "下一交易日焦點"), ("今日焦点", "下一交易日焦點"),
              ("今日重點觀察", "下一交易日重點觀察"), ("今日重點观察", "下一交易日重點觀察"),
              ("今日面臨", "下一交易日面臨"), ("今日面临", "下一交易日面臨"))


def _relabel_today(content: str, timing: dict) -> str:
    """非盘前窗采集时，模型照样写「今日開盤/今日焦點」（11-09 那次 5 处，被校验点名也不改）。
    校验只能提示、改不了正文，所以在渲染层做**定向替换**：只换这几个短语，
    「今日已收市」「今日盤中」这类指采集日的正确说法不动。
    """
    tm = timing or {}
    if tm.get("is_pre_open") or tm.get("hk_phase") == "pre_open":
        return content
    out = content
    for a, b in _TODAY_MAP:
        out = out.replace(a, b)
    return out


def _llm_label(data: dict) -> str:
    """v5.3：生成來源标签（Groq／NVIDIA／AI 罷工／程式試跑）。

    data["llm_meta"] 由 main.py 写：{"provider","model","failed","skipped"?}。
    舊快照冇 llm_meta → fallback 舊标签（ nemotron），唔准 crash。
    """
    m = data.get("llm_meta") or {}
    if m.get("failed"):
        return "AI 罷工（模型不可用，圖表/數據表不受影響）"
    if m.get("skipped"):
        return "程式運行（未調用模型）"
    if m.get("provider"):
        return f"{m['provider']} · {m.get('model') or ''}".strip(" ·")
    return "NVIDIA nemotron-3-ultra-550b-a55b"


def _adr_fact_line(data: dict) -> str:
    """v5.32：程式口徑嘅 ADR 升降統計，插在 ADR 模組開頭。

    12-24 事故：模型寫「ADR 普遍下跌」而表內 7 隻多數係升（佢睇錯咗折溢價欄）。
    方向性事實改由程式先講，模型文字只作補充。
    """
    rows = ((data.get("adr") or {}).get("rows") or [])
    vals = [(r.get("name"), (r.get("adr") or {}).get("pct")) for r in rows]
    vals = [(n, p) for n, p in vals if p is not None]
    if not vals:
        return ""
    up = [v for v in vals if v[1] > 0.005]
    dn = [v for v in vals if v[1] < -0.005]
    fl = len(vals) - len(up) - len(dn)
    best = max(vals, key=lambda x: x[1])
    worst = min(vals, key=lambda x: x[1])
    return (f"**程式口徑（以此為準）：{len(vals)} 隻 ADR 中 {len(up)} 升 / {len(dn)} 跌 / {fl} 平**；"
            f"升幅最大 {best[0]} {best[1]:+.2f}%，跌幅最大 {worst[0]} {worst[1]:+.2f}%")


def _south_fact_line(data: dict) -> str:
    """v5.34：南向資金方向事實句（插在資金流模組開頭）。

    12-24 事故：南向表 5 日有 2 日淨流入，模型寫「連續五日淨流出」。
    同 ADR 一樣，方向性事實由程式先講，模型只補充含義。
    """
    hist = ((data.get("southbound") or {}).get("history") or [])
    latest = ((data.get("southbound") or {}).get("latest") or {})
    rows: dict[str, float] = {}
    for r in hist:
        if r.get("date") and r.get("total") is not None:
            rows[str(r["date"])] = float(r["total"])
    if latest.get("date") and latest.get("total") is not None:
        rows[str(latest["date"])] = float(latest["total"])
    if not rows:
        return ""
    days = sorted(rows)[-5:]
    seq = [rows[d] for d in days]
    up = sum(1 for x in seq if x > 0)
    dn = sum(1 for x in seq if x < 0)
    # 連續天數（由最新一日倒數）
    streak, sign = 0, None
    for x in reversed(seq):
        s = (x > 0) - (x < 0)
        if s == 0:
            break
        if sign is None:
            sign = s
        if s != sign:
            break
        streak += 1
    streak_txt = (f"；最新連續 {streak} 日淨{'流入' if sign > 0 else '流出'}" if sign else "")
    return (f"**程式口徑（以此為準）：最近 {len(seq)} 個已結算交易日（{days[0]} → {days[-1]}）"
            f"{up} 日淨流入 / {dn} 日淨流出，合計 {sum(seq):+.2f} 億{streak_txt}**")


def _adr_contradiction(data: dict, content: str) -> str:
    """模型概括（普遍下跌／全線收跌）與 ADR 實際方向相反時，喺頭部出警示。"""
    rows = [((r.get("adr") or {}).get("pct"), r.get("name"))
            for r in ((data.get("adr") or {}).get("rows") or [])]
    rows = [(p, n) for p, n in rows if p is not None]
    if len(rows) < 4:
        return ""
    ups = sum(1 for p, _ in rows if p > 0.005)
    downs = sum(1 for p, _ in rows if p < -0.005)
    body = content or ""
    if ups / len(rows) >= 0.5 and re.search(r"普遍下跌|普遍收跌|全線收跌|全線下跌|普遍下挫|普遍承壓|普遍受壓", body):
        return (f"> ⚠️ **ADR 方向校驗**：正文寫「普遍下跌」，但程式表 {len(rows)} 隻中有 {ups} 隻係升、"
                f"{downs} 隻係跌 → 以程式 ADR 表為準（正文可能把「折溢價」誤讀成跌幅）。\n")
    if downs / len(rows) >= 0.6 and re.search(r"普遍上升|普遍上漲|全線收漲|全線上升", body):
        return (f"> ⚠️ **ADR 方向校驗**：正文寫「普遍上升」，但程式表 {len(rows)} 隻中有 {ups} 隻係升、"
                f"{downs} 隻係跌 → 以程式 ADR 表為準。\n")
    return ""


def render_markdown(content: str, reasoning: str, data: dict, output_dir) -> None:
    """輸出 briefing.md 與 reasoning.md（思考過程）。表格注入 + 缺数提示 + 溯源校验结果。"""
    date = data["briefing_date"]
    gap_lines = _collect_gaps(data)
    tables = build_tables(data)
    content = _relabel_today(content.strip(), data.get("timing") or {})
    content = _dedup_restatements(content, tables)
    content = _strip_key_changes(content)  # v5.29：關鍵變動逐股清單唔顯示
    content, _missed_raw = inject_tables(content, tables)
    # v5.32：程式表一律按模組標題插入（唔再靠編號）；錯節＝數字對錯模組，比唔出表更差。
    def _wrap(block: str) -> str:
        return f"{_PROG_BEGIN}\n{block}\n{_PROG_END}"

    for _kws, _keys in ((("期權",), ("期權",)),
                        (("美股",), ("美股",)),
                        (("夜期",), ("夜期",)),
                        (("ADR",), ("ADR",)),
                        (("資金流向",), ("南向", "CCASS", "CCASS_SEAT")),
                        (("牛熊",), ())):
        _blocks = [tables[k] for k in _keys if tables.get(k)]
        if _blocks:
            content = _insert_after_title(content, _wrap("\n\n".join(_blocks)), _kws)
    # v5.32：ADR 方向事實先由程式講（模型文字只作補充），並喺頭部校驗矛盾
    _adr_fact = _adr_fact_line(data)
    if _adr_fact:
        content = _insert_after_title(content, _adr_fact, ("ADR",))
    # v5.34：南向方向事實句（連續 N 日嘅講法由程式定，模型唔准自行合成）
    _sf = _south_fact_line(data)
    if _sf:
        content = _insert_after_title(content, _sf, ("資金流向",))
    # v5.32：牛熊證街貨分析塊／期貨夜期影響塊／期權倉位規模句（idempotent）
    try:
        from . import cbbc as _cbbc59
        from . import flow as _flow59m
        _cbbc_md = _cbbc59.analysis(data)
        if _cbbc_md:
            content = _insert_after_module7(content, _cbbc_md)
        _fnm = _flow59m.futures_notes_md(data)
        if _fnm and "期貨/夜期影響" not in content:
            content = _insert_after_module3(content, _fnm)
        _olo = _flow59m.options_lead_md(data)
        if _olo and "倉位規模：" not in content:
            content = _insert_after_module_opt(content, _olo)
    except Exception:  # noqa: BLE001
        pass
    # v5.32：模組缺節但表有數據 → 程式補一個模組節（唔好靜靜丟表，數據必須出齊）
    _nums = [int(x) for x in re.findall(r"^##\s*(\d+)\.", content, re.M)]
    _n = max(_nums) if _nums else 0
    for _title, _kws, _keys in (("期權與大戶持倉", ("期權",), ("期權",)),
                                ("隔夜美股盤後分析", ("美股",), ("美股",)),
                                ("夜期與期指", ("夜期",), ("夜期",)),
                                ("港股 ADR 表現", ("ADR",), ("ADR",)),
                                ("資金流向與持倉結構", ("資金流向",), ("南向", "CCASS", "CCASS_SEAT")),
                                ("牛熊證街貨分布分析", ("牛熊",), ())):
        _blocks = [tables[k] for k in _keys if tables.get(k)]
        if not _blocks:
            continue
        _has = any(l.startswith("## ") and all(k.lower() in l.lower() for k in _kws)
                   for l in content.split("\n"))
        if _has:
            continue
        _n += 1
        content = (content.rstrip() + f"\n\n## {_n}. {_title}\n\n"
                   "（本期模型未提供此段文字解讀；以下數據由程式產生）\n\n"
                   + _wrap("\n\n".join(_blocks)))
    missed: list[str] = []

    tm = data.get("timing") or {}
    phase_label = {"pre_open": "盤前窗", "intraday": "恒指盤中", "post_close": "恒指收市後",
                   "non_session": "非交易日/休市", "closed_day": "非交易日"}.get(tm.get("hk_phase"), "未標注")
    # 「美股收市」这个词在美股盘中触发时是错的（实测 22:42 北京=10:42 ET，标着「美股收市 10:42AM EDT」）。
    _us_state = ((data.get("us_market") or {}).get("session_state") or "").strip()
    _us_lbl = "美股" + ({"盘中": "盤中", "交易中": "盤中", "已收盘": "收市", "已收市": "收市"}.get(_us_state, "收市"))
    _us_stamp = ((data.get("us_market") or {}).get("session_end_et") or "-")
    title = f"# 每日港股盤前簡報（{date}）"
    if tm.get("hk_phase") and tm["hk_phase"] != "pre_open":
        title = f"# 每日港股簡報（{date}，採集於{phase_label}）"
    md = (
        title + "\n\n"
        f"> 數據時點：港股 {data.get('last_trade_date', '-')} 收盤 ｜ {_us_lbl} {_us_stamp} ｜ 採集 {_hkt_stamp(data)}\n"
        f"> 採集時窗：{phase_label}（{tm.get('collected_local') or '-'}）｜ 美股盤後口徑：{tm.get('ah_status') or '-'} ｜ 本期預測對應交易日：{tm.get('target_date') or date}\n"
        f"> 生成方式：GitHub Actions（手動或外部定時器觸發）+ {_llm_label(data)}\n"
        f"> 說明：文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考\n\n"
    )
    if tm.get("note"):
        _extra = "；".join(x for x in (tm.get("ah_note"),
                                      tm.get("us_phase_note") if tm.get("us_phase") not in (None, "us_closed") else None)
                          if x)
        md += f"> **時窗說明：** {tm['note']}" + (f"（{_extra}）" if _extra else "") + "\n\n"
    _adr_warn = _adr_contradiction(data, content)
    if _adr_warn:
        md += _adr_warn + "\n"
        data.setdefault("validation", {}).setdefault("notes", []).append(
            "ADR 方向矛盾：正文概括與程式 ADR 表不符（已喺頭部警示）")
    # v5.33：數字對賬警示（模型講咗程式表／數據都冇嘅數）
    try:
        from . import audit as _audit
        _num_warn = _audit.header_warning(data)
        if _num_warn:
            md += _num_warn + "\n"
    except Exception:  # noqa: BLE001
        pass
    if gap_lines:
        md += "**數據可用性提示：**\n\n" + "\n".join(f"- {g}" for g in gap_lines) + "\n\n---\n\n"
    vnotes = data.get("validation", {}).get("notes", [])
    vmissing = data.get("validation", {}).get("missing_modules", [])
    numcheck = data.get("validation", {}).get("number_check", [])
    if vnotes or vmissing or numcheck:
        items = []
        if vnotes:
            items += [f"數據異常：{n}" for n in vnotes]
        if numcheck:
            items += [f"數字溯源可疑：{n}" for n in numcheck[:8]]
        if vmissing:
            items += [f"缺少模組：{'、'.join(vmissing)}"]
        md += "\n> ⚠️ 本期校驗未完全通過：" + "；".join(items) + "\n"
    md += content + "\n"
    if missed:
        md += "\n---\n\n## 附錄：程式產生的關鍵數據表（未能插入對應模組）\n\n"
        for k in missed:
            md += f"### {k}\n\n{tables[k]}\n\n"
    review = (data.get("prediction_review") or {}).get("markdown")
    if review:
        md += "\n---\n\n" + review + "\n"
    # v4.3：三系統嘅回測／實盤附錄（含各系統最近交易與凍結參數）
    sapx = data.get("systems_appendix")
    if sapx:
        md += "\n---\n\n" + sapx + "\n"
    # v4.7：日內層最近重放單附錄（四角色：動量順做／獵人A順做／獵人B順做／獵人B反做）
    iapx = data.get("intraday_appendix")
    if iapx:
        md += "\n---\n\n" + iapx + "\n"
    if reasoning.strip():
        md += ("\n---\n\n<details><summary>模型思考過程（推理鏈，可展開）</summary>\n\n```\n"
               + reasoning.strip() + "\n```\n\n</details>\n")
    (output_dir / "briefing.md").write_text(md, encoding="utf-8")
    if reasoning.strip():
        (output_dir / "reasoning.md").write_text(reasoning.strip(), encoding="utf-8")


def _collect_gaps(data: dict) -> list[str]:
    """匯總本期數據暫缺的模組，供簡報頭部提示。"""
    gaps = []
    cs = data.get("cbbc_street") or {}
    st = cs.get("status")
    if st == "stale":
        gaps.append("牛熊證街貨分布：" + (cs.get("note") or "用緊上一個成功日嘅值"))
    elif st != "ok":
        gaps.append("牛熊證街貨分布：數據暫缺（" + (cs.get("note", "無免費穩定接口") or "") + "）")
        if cs.get("attempts"):
            gaps.append("　└ 已試過嘅源：" + "；".join(str(a).split("/")[-1][:60] for a in cs["attempts"][:3]))
    cc = data.get("ccass", {}).get("status")
    if cc != "ok":
        gaps.append("CCASS 持倉：數據暫缺（" + (data.get("ccass", {}).get("note", "接口不可用") or "") + "）")
    elif (data.get("ccass_diff") or {}).get("status") != "ok":
        gaps.append("CCASS 增減倉差分：" + ((data.get("ccass_diff") or {}).get("note") or "尚無可差分快照"))
    if not data.get("rates_assets", {}).get("yields"):
        gaps.append("美債收益率：數據暫缺")
    if not (data.get("southbound") or {}).get("latest") and not (data.get("southbound") or {}).get("today"):
        sb_note = data.get("southbound", {}).get("note") or "接口暫不可用"
        gaps.append(f"南向資金：數據暫缺（{sb_note}）")
    if not data.get("futures", {}).get("futures"):
        gaps.append("恒指期貨/夜期：數據暫缺")
    if not (data.get("global") or {}).get("asia"):
        gaps.append("亚太指數（日經/KOSPI/台股）：數據暫缺（"
                    + ((data.get("global") or {}).get("note") or "東財與 yfinance 均無回傳") + "）")
    if not (data.get("us_futures") or {}).get("futures"):
        gaps.append("美股期指（ES/NQ/YM）：數據暫缺")
    ah = data.get("us_afterhours") or {}
    if ah.get("status") == "missing":
        gaps.append("美股盤後（after-hours）：本期暫缺（源無回傳/限流；指數層請看期指）")
    elif ah.get("status") == "partial":
        gaps.append("美股盤後：部分標的無盤後報價（OTC ADR 無正式盤後時段屬正常）")
    for note in data.get("validation", {}).get("notes", []):
        # 时窗/口径类说明不是「数据异常」，不该都挂 suspect（实测把 --no-llm 试跑也标成异常）
        if note.startswith(("採集時刻", "美股時窗", "美股盤后可能", "--no-llm", "派生指標")):
            gaps.append(f"時窗/口徑：{note}")
        else:
            gaps.append(f"數據校驗：{note}（標記為 suspect，請謹慎引用）")
    for m in data.get("validation", {}).get("missing_modules", []):
        gaps.append(f"輸出校驗：缺少模組「{m}」（模型未生成該章節）")
    return gaps


# --------------------------------------------------------------------------
# HTML 输出
# --------------------------------------------------------------------------
def render_html(data: dict, content: str, output_dir) -> None:
    date = data["briefing_date"]
    tables = build_tables(data)
    content = _relabel_today(content.strip(), data.get("timing") or {})
    content = _dedup_restatements(content, tables)
    content = _strip_key_changes(content)  # v5.29：關鍵變動逐股清單唔顯示
    content, missed = inject_tables(content, tables)
    charts_js = _build_charts_js(data, tables)
    # v4.3：附錄（預測回填 + 散戶反指 + 三系統回測/實盤）以前只進 briefing.md，
    #       網頁看不到 → 現在兩者都渲染。
    _apx = []
    _rev = (data.get("prediction_review") or {}).get("markdown")
    if _rev:
        _apx.append(_rev)
    if data.get("flow_appendix"):
        _apx.append(data["flow_appendix"])
    if data.get("systems_appendix"):
        _apx.append(data["systems_appendix"])
    if data.get("intraday_appendix"):
        _apx.append(data["intraday_appendix"])
    if _apx:
        content += "\n\n---\n\n" + "\n\n---\n\n".join(_apx)
    # v3.9：新增「恒指 × 牛熊街货档位」叠加图（放最前），原条形图保留在后面
    _ov_opt, _ov_note = _street_overlay_option(data)
    # v4.9：叠加图脚注自带 **粗体** 标记（旧版直接当星号露在页面上），进 HTML 前先转 <strong>
    _ov_note = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", _ov_note)
    # v5.8：有未補裂口帶先出 checkbox（用戶：添加可勾選選項顯示未補裂口）
    _gap_ser = ((_ov_opt or {}).get("series") or [None, None])[1] or {}
    _has_gap = bool((_gap_ser.get("markArea") or {}).get("data"))
    _gap_cb = ('<label style="font-size:12px;color:#9DA7B3;margin:2px 0 6px;display:inline-block">'
               '<input type="checkbox" id="toggleGap" checked> 顯示未補裂口</label>'
               if _has_gap else "")
    _ov_box = (
        '<div class="chart-box wide"><h3>恒指日 K（約一年，陰陽燭）× 牛熊證街貨檔位：'
        '橫線＝收回價區間（線粗＝街貨多，口徑為「相對期指張數」），加粗虛線＝離現貨最近的街貨前三重貨帶＝攻擊目標；'
        '可拖動下方滑塊或滾輪放大看每一根</h3>'
        + _gap_cb +
        '<div id="chart_overlay" class="chart tall"></div>'
        f'<p class="note">{_ov_note}</p></div>\n    '
        if _ov_opt else "")
    _cm = _chart_meta_notes(data)
    _sy_note, _cy_note = _cm.get("south") or "", _cm.get("cbbc") or ""
    _oy_note = _cm.get("opt") or ""  # v5.25：_co_note 已死（ccass 兩圖移除）
    _tgt = ((data.get("timing") or {}).get("target_date") or date)
    # v5.26：idempotent 插入牛熊分析（rerender 用舊 md 時都要有；full run 的 md 已帶就跳過）
    if "牛熊證街貨結構" not in content:
        try:
            from . import cbbc as _cbbc59h
            _m59h = _cbbc59h.analysis(data)
            if _m59h:
                content = _insert_after_module7(content, _m59h)
        except Exception:  # noqa: BLE001
            pass
    if "期貨/夜期影響" not in content:
        try:
            from . import flow as _flow59h
            _fn59h = _flow59h.futures_notes_md(data)
            if _fn59h:
                content = _insert_after_module3(content, _fn59h)
        except Exception:  # noqa: BLE001
            pass
    content = _strip_key_changes(content)  # v5.29：關鍵變動逐股清單唔顯示
    # v5.29：field-path 剔除都要喺 html 路徑做（rerender 用舊 md 時都生效）
    content = "\n".join(_strip_field_paths(ln) for ln in content.split("\n"))
    if "倉位規模：" not in content:
        try:
            from . import flow as _flow59o
            _olo59 = _flow59o.options_lead_md(data)
            if _olo59:
                content = _insert_after_module_opt(content, _olo59)
        except Exception:  # noqa: BLE001
            pass
    body_html = _md_to_html(content)
    if missed:
        extra = "\n\n".join(f"### {k}\n\n{tables[k]}" for k in missed)
        body_html += "\n<hr><h2>附錄：程式產生的關鍵數據表</h2>\n" + _md_to_html(extra)
    sess = ((data.get("us_market") or {}).get("session_end_et") or "-")
    _uss = ((data.get("us_market") or {}).get("session_state") or "").strip()
    _uslbl = "美股" + {"盘中": "盤中", "交易中": "盤中", "已收盘": "收市", "已收市": "收市"}.get(_uss, "收市")
    # v4.9：深色終端風頁眉（美股板塊輪動簡報同款語彙：標題＋竖排印章＋時窗徽章）
    _tm = data.get("timing") or {}
    _phase_label = {"pre_open": "盤前窗", "intraday": "恒指盤中", "post_close": "恒指收市後",
                    "non_session": "非交易日/休市", "closed_day": "非交易日"}.get(_tm.get("hk_phase"), "時窗未標注")
    # v5.8 失敗分層：warning（AI 罷工）vs info（主通道失敗、退備通道成功）vs 無
    _lm = data.get("llm_meta") or {}
    if _lm.get("failed"):
        _sev_html = ('<span class="mode-badge" style="border-color:#F85149;color:#F85149">'
                     '⚠ warning：AI 罷工（模型不可用），本期僅程式表/圖</span>')
    elif _lm.get("failover"):
        _sev_html = ('<span class="mode-badge" style="border-color:#3FB950;color:#3FB950">'
                     'info：主通道 ' + "、".join(_lm["failover"]) +
                     ' 失敗 → 退備通道成功（報告不受影響）</span>')
    else:
        _sev_html = ""
    html = f"""<!DOCTYPE html>
<html lang="zh-Hant">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>港股盤前簡報 {date}</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='8' fill='%230d1117'/%3E%3Crect x='4' y='4' width='56' height='56' rx='6' fill='none' stroke='%23e3b341' stroke-width='3'/%3E%3Ctext x='32' y='44' font-size='34' text-anchor='middle' fill='%23e3b341' font-family='sans-serif'%3E晨%3C/text%3E%3C/svg%3E">
<script src="{ECHARTS_CDN}"></script>
<script>if(!window.echarts){{document.write('<scr'+'ipt src="https://registry.npmmirror.com/echarts/5/files/dist/echarts.min.js"><\/scr'+'ipt>');}}</script>
<script>if(!window.echarts){{document.write('<scr'+'ipt src="https://cdnjs.cloudflare.com/ajax/libs/echarts/5.5.1/echarts.min.js"><\/scr'+'ipt>');}}</script>
<style>
{DARK_CSS}
</style>
{THEME_JS}
</head>
<body>
<div class="wrap">
<header>
  <div class="head-row">
    <div class="title-block">
      <h1>每日港股盤前簡報</h1>
      <div class="subtitle">採集日 <b>{date}</b>{'' if _tgt == date else f' ｜ 預測對應交易日 <b>{_tgt}</b>'} ｜ 數據時點：港股 {data.get('last_trade_date', '-')} 收盤 ｜ {_uslbl} {sess} ｜ 採集 {_hkt_stamp(data)}</div>
      <span class="mode-badge">{_phase_label} ｜ 生成：{_llm_label(data)}</span>{_sev_html}
    </div>
    <div class="seal" aria-hidden="true">晨報</div>
  </div>
  <div class="head-rule" aria-hidden="true"></div>
</header>
<div class="charts">
    {_ov_box}<div class="chart-box"><h3>恒指牛熊證街貨分布（收回價指數區間 高→低，牛藍/熊紅）</h3><div id="chart_street" class="chart"></div></div>
    <div class="chart-box"><h3>美股七巨頭：常規盤漲幅 vs 延展時段漲幅</h3><div id="chart_ah" class="chart"></div></div>
    <div class="chart-box wide"><h3>南向資金 × 恒指陰陽燭：副圖＝逐日淨流量（流入橘黃/流出灰）＋20日均線{_sy_note}</h3><div id="chart_south_year" class="chart tall"></div></div>
    <!-- v5.25：chart_ccass_anom / chart_ccass_div 兩 box 已按用戶要求移除（2026-12-11）；
         用 HTML comment 唔係 Python `#`——f-string template 入面 `#` 會當文字漏出頁面（M5） -->
    <div class="chart-box wide"><h3>散戶 vs 機構 籌碼背離（可選股票）：累計流 bp × 股價（top-seat 口徑；散戶線平＝該股Seats冇零售券商席位、係冇數據唔係冇變動）</h3><div style="margin:2px 0 6px;font-size:12px;color:#9DA7B3">股票 <select id="flowDivSel" style="background:#161B22;color:#E6EDF3;border:1px solid #30363D;border-radius:4px;padding:2px 6px" onchange="var o=window.__FD_OPTS__&&window.__FD_OPTS__[this.value];var _so=window.__FD_CH__&&window.__FD_CH__.setOption.bind(window.__FD_CH__);if(o&&_so)_so(o,{{notMerge:true}});"></select></div><div id="chart_flow_div" class="chart tall"></div></div>
    <!-- v5.27：chart_hsi_oi box 已按用戶要求移除（太亂）；結論入模組 3 正文 -->
    <div class="chart-box wide"><h3>牛熊證 × 恒指陰陽燭：副圖＝牛熊比（牛證÷熊證）棒型＋分界線＝1{_cy_note}</h3><div id="chart_cbbc_year" class="chart tall"></div></div>
    <div class="chart-box wide"><h3>期權 × 恒指陰陽燭：副圖＝持仓PCR＋加權IV（HKEX 期權日報口徑）{_oy_note}</h3><div id="chart_opt_year" class="chart tall"></div></div>
    <!-- v5.0：恒指/恒生科技趨勢圖、ADR 折溢價圖、舊南向条形圖、開盤跳空路徑圖已按用戶要求移除（2026-12-09） -->
</div>
<div class="briefing">
{body_html}
</div>
<footer>
  <div class="warn">本簡報由自動數據採集與模型生成，僅供研究參考，不構成投資建議。</div>
  <div>文中數據表一律由程式產生並注入，模型僅作解讀；標記 suspect 的數據僅供參考。</div>
</footer>
</div>
<script>
(function() {{
  if (!window.echarts) {{
    document.querySelectorAll('.chart').forEach(function (el) {{
      el.innerHTML = '<div style="padding:28px 16px;color:#9DA7B3;font-size:13px">'
        + '圖表庫（ECharts）未能載入（三個 CDN 都連不到；內地下 jsDelivr/cdnjs 常被擋）。'
        + '請連網後刷新本頁；或直接看正文與附件 briefing.md 裡的數據表（數字都在）。</div>';
    }});
    return;
  }}
  var CHARTS = [];
{charts_js}
  var _gapCb = document.getElementById('toggleGap');
  if (_gapCb) {{ _gapCb.addEventListener('change', function () {{
    try {{
      if (!window.__OV_CH__) {{ return; }}
      var _g = _gapCb.checked ? (window.__GAP_AR__ || []) : [];
      // 用 bound reference 调用：setOption 内部食 `this`（拆裸函数会丢 binding →
      // 读 __flagInMainProcess 爆 undefined）。注釋同代碼都唔好寫出「dot + setOption +
      // 開括號」呢個記號（check_charts.cjs 會佢當 chart option 起頭做純 JSON 掃描）。
      var _so = window.__OV_CH__.setOption.bind(window.__OV_CH__);
      if (_so) {{ _so({{
        series: [window.__OV_SER0__, {{name: '未補裂口', type: 'line', data: [],
                  tooltip: {{show: false}}, markArea: {{silent: true, data: _g}}}}]
      }}, {{replaceMerge: ['series']}}); }}
    }} catch (e) {{
      var _el = document.getElementById('chart_overlay');
      if (_el) {{ _el.innerHTML = '<div class="cerr">裂口切換失敗：'
        + (e&&e.message?e.message:e) + '</div>'; }}
    }}
  }}); }}
  window.addEventListener('resize', function () {{ CHARTS.forEach(function (c) {{ c.resize(); }}); }});
}})();
</script>
</body>
</html>
"""
    (output_dir / "briefing.html").write_text(html, encoding="utf-8")


# v4.9：「整格就係一個帶符號數字」（可選千分逗號／小數／百分號）先喺表格上色；
# 其他寫法（「+0.28% (溢價)」「+98.3億」「暫缺」「—」）一律唔上色，避免誤傷。
_SIGNED_NUM_RE = re.compile(r"^[+＋]\d[\d,，]*(?:\.\d+)?[%％]?$|^[-－−]\d[\d,，]*(?:\.\d+)?[%％]?$")


def _hkt_stamp(data: dict) -> str:
    """v5.8（用戶 2026-12-10）：採集時間顯示改**香港時間**（UTC+8）。
    data 欄位保留 UTC 原值（machine-readable）；只改顯示層。"""
    s = (data.get("collected_at_utc") or "").strip()
    try:
        dtm = datetime.datetime.strptime(s, "%Y-%m-%d %H:%M UTC") + datetime.timedelta(hours=8)
        return dtm.strftime("%Y-%m-%d %H:%M HKT")
    except ValueError:
        return s or "-"


def _inline(s: str) -> str:
    """行内 Markdown 转换：加粗/斜体/行内代码。

    顺序敏感：`**` 必须先于 `*`，否则 `**加粗**` 会被单星号规则吃掉；
    行内代码 `xxx` 最后处理，且不进入 code block（调用方保证）。
    """
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", r"<em>\1</em>", s)
    s = re.sub(r"`([^`]+?)`", r"<code>\1</code>", s)
    return s


def _md_to_html(md: str) -> str:
    """轻量 Markdown → HTML（标题/加粗/斜体/列表/表格/代码块/引用/分隔线），无第三方依赖。"""
    lines = md.split("\n")
    out: list[str] = []
    i, n = 0, len(lines)
    in_code = False
    in_list = False
    while i < n:
        line = lines[i]
        if line.strip().startswith("<!--"):
            out.append("<!-- auto table marker -->")
            i += 1
            continue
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
        if line.strip().startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:|-]+\|\s*$", lines[i + 1]):
            if in_list:
                out.append("</ul>")
                in_list = False
            header = [c.strip() for c in line.strip().strip("|").split("|")]
            # v4.9：表格包一層 .tbl-wrap（窄屏横向滾動，唔會撑爆版面）；
            #      「整格就係一個帶符號數字」嘅单元格上色（漲=琥珀/跌=淺灰，美股版同款）。
            #      只認整格精確匹配：「+0.28% (溢價)」「+98.3億」「暫缺」「—」呢類一律唔上色，
            #      避免誤傷代碼、日期、備注欄。
            out.append('<div class="tbl-wrap"><table><thead><tr>'
                       + "".join(f"<th>{_inline(h)}</th>" for h in header) + "</tr></thead><tbody>")
            i += 2
            while i < n and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                tds = []
                for c in cells:
                    cls = ""
                    if _SIGNED_NUM_RE.match(c):
                        cls = ' class="num-up"' if c[0] in "+＋" else ' class="num-down"'
                    tds.append(f"<td{cls}>{_inline(c)}</td>")
                out.append("<tr>" + "".join(tds) + "</tr>")
                i += 1
            out.append("</tbody></table></div>")
            continue
        s = line
        s = re.sub(r"^######\s+", "<h6>", s)
        s = re.sub(r"^#####\s+", "<h5>", s)
        s = re.sub(r"^####\s+", "<h4>", s)
        s = re.sub(r"^###\s+", "<h3>", s)
        s = re.sub(r"^##\s+", "<h2>", s)
        s = re.sub(r"^#\s+", "<h3>", s)  # 简报正文不用一级标题
        s = _inline(s)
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
def _fnum(s):
    """浮点安全的取数（v3.9）。注意本模块原有的 _num 只走 int(str(...))，
    对 24481.86 这类价格会返回 None —— 叠加图取收盘价/现价必须用这个。"""
    try:
        if s is None or isinstance(s, bool):
            return None
        return float(str(s).replace(",", "").replace("%", ""))
    except (TypeError, ValueError):
        return None


def _norm_street_bands(rows: Any) -> list:
    """把牛熊街货档位统一成 [{band_low, band, oi}]（源格式是 [[100 点档位下沿, 张数], …]）。"""
    outb: list = []
    for r in rows or []:
        k = v = None
        if isinstance(r, dict):
            k = r.get("band") or r.get("strike") or r.get("low")
            v = r.get("oi") if r.get("oi") is not None else r.get("count")
            k = str(k).split("-")[0] if k is not None else None
        elif isinstance(r, (list, tuple)) and len(r) >= 2:
            k, v = r[0], r[1]
        k2, v2 = _fnum(k), _fnum(v)
        if k2 and v2 is not None:
            low = int(k2) // 100 * 100
            outb.append({"band_low": low, "band": f"{low}-{low + 99}", "oi": float(v2)})
    return outb


def _street_overlay_option(data: dict):
    """v3.9 新显示模式：把牛熊街货档位叠加在恒指收市走势上（用户要求）。

    读法：横线＝该 100 点档位的中点（牛蓝／熊红，线宽随张数增加）；浅色区间底色＝该侧张数前三的
    重货带；**加粗虚线＋「攻擊目標」标签＝该侧重货带里离现价最近的一档**——牛证在现价下方（回落至此
    易杀牛）、熊证在现价上方（上破至此易杀熊），因为离得近的重货带更容易被当成靶子。
    v3.9.5（用户反馈「多余的实线挡住字」）：默认只画重货档（该侧前三＋攻击目标）与現貨線，其余档位
    只在脚注列数字；标签还会按优先级避让，同侧隔得太近就不写字（线仍画）。
    返回 (option, 脚注文字)；数据不足时返回 (None, "")。
    """
    st = ((data.get("derived") or {}).get("structure") or {})
    cs = data.get("cbbc_street") or {}
    if cs.get("status") not in ("ok", "stale"):
        return None, ""
    hist = ((data.get("hsi_history") or {}).get("HSI")) or []
    rows = [r for r in hist if _fnum(r.get("close")) is not None]
    bull = st.get("bull_bands") or _norm_street_bands(cs.get("bull"))
    bear = st.get("bear_bands") or _norm_street_bands(cs.get("bear"))
    if len(rows) < 3 or not (bull or bear):
        return None, ""
    dates = [r.get("date") for r in rows]
    closes = [float(_fnum(r.get("close"))) for r in rows]
    # v3.9.2：改用阴阳烛（用户要求「起码近一年走势 + 牛熊分布线画在上面」）。
    # ECharts candlestick 的数据顺序是 [开, 收, 低, 高]；缺 open/high/low 的行退化成四价同值
    # （不会画错，只是那根看不出实体/影线）。
    kline = []
    for r in rows:
        c = float(_fnum(r.get("close")))
        o, hi_, lo_ = _fnum(r.get("open")), _fnum(r.get("high")), _fnum(r.get("low"))
        kline.append([o if o is not None else c, c, lo_ if lo_ is not None else c,
                      hi_ if hi_ is not None else c])
    fut = (data.get("futures") or {}).get("hsi_cash") or {}
    spot = _fnum(fut.get("last")) or closes[-1]
    bull_top = sorted(bull, key=lambda b: b["oi"], reverse=True)[:3]
    bear_top = sorted(bear, key=lambda b: b["oi"], reverse=True)[:3]
    heavy = bull_top + bear_top
    lows = [k[2] for k in kline]
    highs = [k[3] for k in kline]
    # 纵轴 = 「整段价格区间」与「所有街货档位」的并集：一年区间通常 5,000 点以上，档位都在现价附近，
    # 并集基本等于一年区间；这样保证每一档街货都能画上线（用户要的就是「分布线画在走势图上」）。
    band_mids = [b["band_low"] + 50 for b in (bull + bear)]
    lo_all = min(lows + [float(spot)] + band_mids)
    hi_all = max(highs + [float(spot)] + band_mids)
    pad = max(120.0, (hi_all - lo_all) * 0.02)
    ymin, ymax = lo_all - pad, hi_all + pad
    inside = [b for b in (bull + bear) if ymin <= b["band_low"] + 50 <= ymax]
    outside_heavy = [b for b in heavy if not (ymin <= b["band_low"] + 50 <= ymax)]

    max_oi = max([b["oi"] for b in inside] + [1.0])
    atk = {(st.get("attack_bull") or {}).get("band"), (st.get("attack_bear") or {}).get("band")}
    top_bands = {b["band"] for b in (bull_top + bear_top)}
    top_oi = {"bull": max([b["oi"] for b in bull_top] or [0.0]),
              "bear": max([b["oi"] for b in bear_top] or [0.0])}

    def _prio(b):
        """标签优先级：攻擊目標 > 该侧张数第一 > 其余重货档 > 非重货档（只在 all 模式出现）。"""
        if b["band"] in atk:
            return 3
        side = "bull" if b in bull else "bear"
        if abs(b["oi"] - top_oi[side]) < 1e-9:
            return 2
        return 1

    # v3.9.5（用户反馈：「多余的实线可以不用显示，只显示重货区的几条」）：
    # 一年尺度下 y 窗口常有 5,800 点，100 点的档位只隔 7~8px，21 条实线连成一片，
    # 标签互相压字、线也把蜡烛上的数字糊掉 → 默认只画重货档（该侧前三＋攻击目标）与現貨線，
    # 其余档位的张数照旧在脚注逐档列出（_band_list）。想全画：HSI_OVERLAY_LINE_MODE=all。
    line_mode = str(getattr(config, "HSI_OVERLAY_LINE_MODE", "heavy")).strip().lower()
    drawn = [b for b in inside
             if line_mode == "all" or b["band"] in top_bands or b["band"] in atk]
    # 标签避让：按优先级依次占位，同侧两条标签太近（< 15px）就把后者留空（线仍画，悬停可看数字），
    # 并在脚注点名，免得读者以为漏了一档。
    plot_px = float(getattr(config, "HSI_OVERLAY_PLOT_PX", 432))
    min_px = float(getattr(config, "HSI_OVERLAY_LABEL_MIN_PX", 15))
    px_per_pt = plot_px / max(1.0, ymax - ymin)
    taken = {"bull": [], "bear": []}
    hidden: list = []
    ml_data = []
    for b in sorted(drawn, key=lambda x: (-_prio(x), -x["oi"])):
        mid = b["band_low"] + 50
        side = "bull" if b in bull else "bear"
        is_atk = b["band"] in atk
        col = config.CHART_STYLE["bull_color" if side == "bull" else "bear_color"]
        ypx = (ymax - mid) * px_per_pt
        show_lab = all(abs(ypx - t) >= min_px for t in taken[side])
        if show_lab:
            taken[side].append(ypx)
        else:
            hidden.append(b)
        ml_data.append({
            "yAxis": mid,
            "lineStyle": {"color": col,
                          "width": (3.6 if is_atk else 1.2 + 2.4 * (b["oi"] / max_oi)),
                          "type": ("dashed" if is_atk else "solid"),
                          "opacity": 0.95 if is_atk else 0.8},
            "label": {
                "show": show_lab,
                "position": ("insideStartTop" if side == "bull" else "insideEndTop"),
                "fontSize": 11,
                "fontWeight": ("bold" if is_atk else "normal"),
                "color": col,
                # 白底＋细边框：字压在蜡烛上也能读（用户反馈「字看不清」）
                "backgroundColor": "rgba(255,255,255,0.85)",
                "borderColor": col, "borderWidth": 0.6, "borderRadius": 2,
                "padding": [2, 4],
                "formatter": (f"{'攻擊目標 ' if is_atk else ''}"
                              f"{'牛' if side == 'bull' else '熊'} {b['band']}｜{b['oi']:,.0f} 張"
                              f"｜距現貨 {mid - spot:+,.0f}"),
            },
        })
    ml_data.sort(key=lambda m: m["yAxis"], reverse=True)
    # 重货带底色提示（该侧张数前三，且在窗口内）。
    # v3.9.3 修正：markArea 的 data 必须是**成对两点**的写法 [[{yAxis:下沿},{yAxis:上沿}], …]；
    # 之前写成 [{"yAxis":[lo,hi]}] 会让 ECharts 5 抛 "Cannot read properties of undefined
    # (reading 'coord')"，而且因为所有图表在同一段 script 里顺序 init，一个抛错 → 后面六个图表
    # 全部空白（11-09 用户截图就是这样）。用 SSR 复现确认（scripts/check_charts.mjs）。
    # v3.9.4：一年尺度下 y 窗口常有 ~5,800 点，100 点的档位只占高度 1.7%，底色几乎看不见。
    # 于是底色高度取 max(100, 窗口的 2%)，并给「该侧张数第一」的重货带更高的不透明度＋描边，
    # 让读者一眼看到最厚的那一块在哪里。
    band_h = int(round(max(100.0, (ymax - ymin) * 0.02) / 5.0) * 5)
    ar = []
    for b in heavy:
        if not (ymin <= b["band_low"] + 50 <= ymax):
            continue
        side2 = "bull" if b in bull_top else "bear"
        col = config.CHART_STYLE["bull_color" if side2 == "bull" else "bear_color"]
        heaviest = abs(b["oi"] - top_oi[side2]) < 1e-9
        ar.append([{"yAxis": b["band_low"],
                    "itemStyle": {"color": col,
                                  "opacity": 0.18 if heaviest else 0.11,
                                  "borderColor": col,
                                  "borderWidth": 1.2 if heaviest else 0.6}},
                   {"yAxis": b["band_low"] + band_h}])

    # v3.9.4：260 根蜡烛挤在一张图里每根只有 ~4px，街货线与重货带会被压糊 →
    # 默认只显示最近 HSI_OVERLAY_ZOOM_BARS 根（滑块/滚轮仍可拉回整年）。
    zb = int(getattr(config, "HSI_OVERLAY_ZOOM_BARS", 120))
    zstart = 0 if len(kline) <= zb else round(100.0 * (1.0 - zb / float(len(kline))), 1)

    # v5.1 用戶指定：未補嘅裂口跳空用**橫向白色帶**顯示（裂口＝當日開市 vs 前日收市；
    # 補咗＝其後交易日曾經穿返裂口邊界）。帶寬＝裂口區間，由裂口當日起至最新一日。
    gap_ar = []
    for _i in range(1, len(rows)):
        _pc = _fnum(rows[_i - 1].get("close"))
        _op = _fnum(rows[_i].get("open"))
        _lj = _fnum(rows[_i].get("low"))
        _hj = _fnum(rows[_i].get("high"))
        if _pc is None or _op is None or _lj is None or _hj is None or abs(_op - _pc) < 1e-9:
            continue
        _up = _op > _pc
        _zlo, _zhi = min(_pc, _op), max(_pc, _op)
        _filled = False
        for _j in range(_i + 1, len(rows)):
            _l2 = _fnum(rows[_j].get("low"))
            _h2 = _fnum(rows[_j].get("high"))
            if _l2 is None or _h2 is None:
                continue
            if (_up and _l2 <= _zlo) or ((not _up) and _h2 >= _zhi):
                _filled = True
                break
        if _filled:
            continue
        gap_ar.append([{"xAxis": rows[_i].get("date"), "yAxis": _zlo,
                        "itemStyle": {"color": "rgba(255,255,255,0.22)"},
                        "label": {"show": True, "position": "insideLeft",
                                  "formatter": "未補裂口", "fontSize": 9,
                                  "color": "#E6EDF3"}},
                       {"xAxis": rows[-1].get("date"), "yAxis": _zhi}])

    option: dict[str, Any] = {
        "title": {"text": "", "show": False},
        "grid": {"left": 74, "right": 92, "top": 26, "bottom": 62},
        # 不写 formatter：ECharts 对 candlestick 的默认 tooltip 就是 开/收/低/高；
        # 写 "function(...)" 只会被 JSON 变成字符串、当成文字打印出来（见 _sanitize_option）。
        "tooltip": {"trigger": "axis", "confine": True, "axisPointer": {"type": "cross"}},
        "xAxis": {"type": "category", "data": dates, "boundaryGap": True,
                  "axisLine": {"lineStyle": {"color": "#9CA3AF"}},
                  "axisLabel": {"fontSize": 10, "interval": "auto"}},
        "yAxis": {"type": "value", "min": round(ymin, 0), "max": round(ymax, 0),
                  "scale": True, "axisLabel": {"fontSize": 10},
                  "splitLine": {"lineStyle": {"color": "#EEEEEE"}}},
        # 默认聚焦最近 zb 根（其余留在窗口里，用滑块/滚轮可拉回整年并看到每一根阴阳烛）。
        # filterMode:'none' 保证 x 轴缩放时不会把街货横线/底色这些 y 向元素过滤掉。
        "dataZoom": [{"type": "inside", "start": zstart, "end": 100},
                     {"type": "slider", "height": 16, "bottom": 10, "start": zstart, "end": 100,
                      "filterMode": "none"}],
        "series": [{
            "name": "恒指日 K", "type": "candlestick", "data": kline,
            # v5.10（用戶 2026-12-10）：陰陽燭源頭就定「陽＝橘黃、陰＝灰」——
            # 網頁深色路、Discord PNG 淺色路、toggle 重塞嘅 series[0] 三處一致
            # （藍/紅留給牛/熊街貨線，唔撞色）
            "itemStyle": {"color": "#E3B341", "color0": "#9AA4B2",
                          "borderColor": "#E3B341", "borderColor0": "#9AA4B2"},
            "markLine": {"silent": True, "symbol": "none",
                         "data": ([{"yAxis": float(spot),
                                    "lineStyle": {"color": "#111827", "width": 1, "type": "dotted"},
                                    "label": {"show": True, "position": "insideEndBottom",
                                              "fontSize": 10, "color": "#111827",
                                              "formatter": f"現貨 {float(spot):,.0f}"}}] + ml_data)},
            "markArea": {"silent": True, "data": ar},
        }, {
            # v5.8：未補裂口独立成一個系列（空 data＋markArea）→ 網頁 checkbox 可整系列開關
            "name": "未補裂口", "type": "line", "data": [], "showInLegend": False,
            "tooltip": {"show": False},
            "markArea": {"silent": True, "data": gap_ar},
        }],
    }
    # v5.0 用戶指定：脚註只寫「最近嘅牛熊重貨區離現價幾多點」，簡易，唔寫其他解說。
    nearest = None
    for b in inside:
        mid = b["band_low"] + 50
        side = "bull" if b in bull else "bear"
        d = mid - spot
        if nearest is None or abs(d) < abs(nearest[0]):
            nearest = (d, side, b["band"], b["oi"])
    if nearest:
        d, side, band, oi = nearest
        note = (f"最近牛熊重貨區：{'牛' if side == 'bull' else '熊'}證 {band}"
                f"（{oi:,.0f} 張，相對期指張數口徑），離現貨 {d:+,.0f} 點。")
    else:
        note = f"本期牛熊街貨暫缺（數據日 {cs.get('date') or '-'}）。"
    return option, note


# 静态图（Discord 附件）用的文件名；scripts/render_chart_png.cjs 读它。
CHART_PNG_SPEC = "chart_overlay.json"


def write_overlay_spec(data: dict, output_dir) -> Optional[Path]:
    """v4.0：把叠加图**同一份** option 落成 JSON，交给 node 脚本渲成 PNG 发到 Discord。

    为什么单独落一份 JSON：网页里的 option 是嵌在 JS 里的，让 node 去 html 里抓容易受模板改动影响；
    直接落一份纯 JSON，渲染脚本只认这份数据，出问题时两边都能单独查。
    静态图与网页版的差异只有三处（其余完全同源）：去掉 dataZoom 滑块（静态图拖不动，整年蜡烛全画）、
    把省下的底部空间给绘图区、标题与「攻擊目標」那行短结论用 ECharts title 画在图内。
    """
    option, _full_note = _street_overlay_option(data)
    if not option:
        return None
    fam = config.CHART_PNG_CJK_FAMILY
    spec_opt = _sanitize_option(copy.deepcopy(option), "overlay_png")
    spec_opt["dataZoom"] = []
    spec_opt["grid"] = {"left": 78, "right": 96, "top": 78, "bottom": 34}
    spec_opt["textStyle"] = {"fontFamily": fam}
    # 短结论直接从 markLine 标签里取（同源，不再重算一遍，免得两边口径不一致）
    atk: list[str] = []
    for ser in spec_opt.get("series", []):
        for m in ((ser.get("markLine") or {}).get("data") or []):
            fmt = str(((m.get("label") or {}) or {}).get("formatter") or "")
            if fmt.startswith("攻擊目標"):
                atk.append(fmt.replace("攻擊目標 ", ""))
    sub = "  ｜  ".join(atk) if atk else "攻擊目標＝離現貨最近的張數前三重貨帶（虛線加粗）"
    spec_opt["title"] = {
        "text": "恒指日 K（近一年）× 牛熊證街貨：重貨區與攻擊目標",
        "subtext": ("只画該側張數前三的重貨檔＋攻擊目標（虛線加粗）；藍＝牛證、紅＝熊證；"
                    "張數為 T+1 披露。" + sub)[:230],
        "left": 10, "top": 8,
        "textStyle": {"fontSize": 17, "fontWeight": "bold", "color": "#111827", "fontFamily": fam},
        "subtextStyle": {"fontSize": 12, "color": "#4B5563", "fontFamily": fam},
    }
    spec_opt["title"] = _sanitize_option(spec_opt["title"], "overlay_png_title")
    spec = {
        "date": data.get("briefing_date"),
        "width": config.CHART_PNG_WIDTH,
        "height": config.CHART_PNG_HEIGHT,
        "scale": config.CHART_PNG_SCALE,
        "family": fam,
        "option": spec_opt,
    }
    fp = Path(output_dir) / CHART_PNG_SPEC
    try:
        fp.write_text(json.dumps(spec, ensure_ascii=False), encoding="utf-8")
    except Exception as e:  # noqa: BLE001
        log.warning("寫 %s 失敗：%s", CHART_PNG_SPEC, e)
        return None
    return fp


def _flow_div_codes() -> list:
    """席位歷史 ≥10 日且有股價嘅股票（背離圖篩選 options）。"""
    hist = histmod.ccass_seat_history()
    out = []
    for code, per in hist.items():
        dates = {h["date"] for lst in per.values() for h in lst}
        if len(dates) < 10:
            continue
        if histmod.stock_px_history(code):
            out.append(code)
    return sorted(out)


def _flow_div_option(code: str = "00700", hist: Optional[dict] = None,
                     px: Optional[list] = None) -> Optional[dict]:
    """v5.21（復刻用戶 fig2「散戶 vs 機構 籌碼背離」）：
    累計籌碼流（bp of CCASS）三線——機構（託管＋投行）藍、散戶券商紅、南向橘虛——
    ＋股價灰線（右軸）。bp＝Δshares/當日 top-seat 合計×1e4（top-10 口徑，脚注標明）；
    只計兩日都在嘅席位（进/出 top-10 唔計，免假跳變）。歷史 <10 日回 None（空狀態）。"""
    hist = hist if hist is not None else histmod.ccass_seat_history()
    per = (hist or {}).get(code) or {}
    if not per:
        return None
    by_date: dict[str, dict[str, float]] = {}
    for pid, lst in per.items():
        for h in lst:
            by_date.setdefault(h["date"], {})[pid] = float(h.get("shares") or 0)
    dates = sorted(by_date)
    if len(dates) < 10:
        return None
    px = px if px is not None else histmod.stock_px_history(code)
    px_map = {h["date"]: h["close"] for h in px}
    if not any(px_map.get(d) is not None for d in dates):
        return None
    from . import flow as _fl
    groups = {"機構累計": set(_fl.CUSTODY_IDS) | set(_fl.IB_IDS),
              "散戶累計": set(_fl.RETAIL_IDS),
              "南向累計": set(_fl.NB_IDS)}
    cum = {k: 0.0 for k in groups}
    pts = {k: [] for k in groups}
    prev: dict[str, float] = {}
    for d in dates:
        today = by_date.get(d) or {}
        total = sum(today.values())
        if total > 0:
            for g, ids in groups.items():
                delta = 0.0
                for pid in ids:
                    if pid in today and pid in prev:
                        delta += today[pid] - prev[pid]
                cum[g] += delta / total * 10000.0
        for g in groups:
            pts[g].append(round(cum[g], 1))
        prev = today
    last = {g: pts[g][-1] for g in groups}
    return {
        "title": {"text": "", "show": False,
                  "subtext": (f"南向 {last['南向累計']:+.0f}bp ／ 散戶 {last['散戶累計']:+.0f}bp"
                              f" ／ 機構 {last['機構累計']:+.0f}bp（累計）"),
                  "left": "center", "top": 0,
                  "subtextStyle": {"fontSize": 11, "color": "#9DA7B3"}},
        "tooltip": {"trigger": "axis"},
        "legend": {"data": list(groups) + ["股價"], "top": 0, "right": 10},
        "grid": {"left": 70, "right": 70, "top": 40, "bottom": 40},
        "xAxis": {"type": "category", "data": dates, "axisLabel": {"fontSize": 10}},
        "yAxis": [{"type": "value", "name": "累計流（bp of CCASS）",
                   "axisLabel": {"fontSize": 10},
                   "splitLine": {"lineStyle": {"color": "#21262D"}}},
                  {"type": "value", "name": "股價（HKD）", "scale": True,
                   "axisLabel": {"fontSize": 10}, "splitLine": {"show": False}}],
        "series": [
            {"name": "機構累計", "type": "line", "data": pts["機構累計"],
             "itemStyle": {"color": "#2563EB"}, "lineStyle": {"width": 1.5},
             "showSymbol": False,
             "endLabel": {"show": True, "fontSize": 9, "color": "#2563EB",
                          "formatter": "機構"}},
            {"name": "散戶累計", "type": "line", "data": pts["散戶累計"],
             "itemStyle": {"color": "#DC2626"}, "lineStyle": {"width": 1.5},
             "showSymbol": False,
             "endLabel": {"show": True, "fontSize": 9, "color": "#DC2626",
                          "formatter": "散戶"}},
            {"name": "南向累計", "type": "line", "data": pts["南向累計"],
             "itemStyle": {"color": "#F59E0B"},
             "lineStyle": {"width": 1.5, "type": "dashed"}, "showSymbol": False,
             "endLabel": {"show": True, "fontSize": 9, "color": "#F59E0B",
                          "formatter": "南向"}},
            {"name": "股價", "type": "line", "yAxisIndex": 1,
             "data": [px_map.get(d) for d in dates], "connectNulls": True,
             "itemStyle": {"color": "#9CA3AF"}, "lineStyle": {"width": 1},
             "showSymbol": False},
        ],
    }


# v5.27：_hsi_oi_option（恒指×OI×牛證佔比三軸圖）已按用戶要求移除（「太亂、不好看」）——
# 四象限/假買盤/殺倉/週內嘅結論改寫入模組 3（期貨/夜期分析）正文（flow.futures_notes_md）。


def _build_charts_js(data: dict, tables: Optional[dict] = None) -> str:
    street = data.get("cbbc_street", {})
    hist = data.get("hsi_history", {})
    fut = data.get("futures", {})
    js: list[str] = []

    # ---- 图1：牛熊街货双向条形图 ----
    # v4.8.7：源失效但有用得上嘅缓存值（status=stale）時，圖照樣畫，唔准因為一個 status 就整塊消失
    bull = street.get("bull", []) if street.get("status") in ("ok", "stale") else []
    bear = street.get("bear", []) if street.get("status") in ("ok", "stale") else []
    spot = None
    if fut and fut.get("hsi_cash"):
        spot = fut["hsi_cash"].get("last")
    if bull or bear:
        bands: dict[int, dict] = {}
        for strike, oi in bull:
            bands.setdefault(int(strike), {"bull": 0.0, "bear": 0.0})["bull"] = float(oi)
        for strike, oi in bear:
            bands.setdefault(int(strike), {"bull": 0.0, "bear": 0.0})["bear"] = float(oi)
        strikes = sorted(bands.keys())
        # v3.3（fix.txt 三.1/2/3）：类目轴只列出「有街货」的区间会让现货落在被省略的档位上
        # （实测 23294 落在 23300/23200/23100/23000 全被跳过，图上还写「超出圖表區間」）。
        # 现在补齐 100 点一档的空区间，并把现货 ±1500 点以外的档位裁掉；inverse:true 让高档位在上。
        lo, hi = strikes[0] // 100 * 100, strikes[-1] // 100 * 100
        if spot is not None:
            lo, hi = max(lo, int(spot) - 1500), min(hi, int(spot) + 1500)
            lo, hi = lo // 100 * 100, hi // 100 * 100
        full = list(range(hi, lo - 1, -100))          # 高 → 低
        if len(full) > 40:
            full = full[:40]
        bull_vals = [bands.get(s, {"bull": 0.0})["bull"] for s in full]
        bear_vals = [-bands.get(s, {"bear": 0.0})["bear"] for s in full]
        cat = [f"{s}-{s + 99}" for s in full]
        option: dict[str, Any] = {
            # v3.9.3：不再写 formatter 函数（JSON 序列化后只是字符串，会被当文字打印）。
            # 默认 tooltip 会列出两个系列，熊證一侧本来就是负值 → 轴名直接说明这一点。
            "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
            "legend": {"data": ["牛證街貨", "熊證街貨"], "top": 0},
            "grid": {"left": 80, "right": 80, "top": 32, "bottom": 40},
            "xAxis": {"type": "value", "name": "街貨量（熊證以負值畫在左側）"},
            "yAxis": {"type": "category", "data": cat, "name": "收回價區間", "inverse": True,
                      "axisLabel": {"interval": 0, "fontSize": 10}},
            "series": [
                {"name": "牛證街貨", "type": "bar", "data": bull_vals,
                 "itemStyle": {"color": config.CHART_STYLE["bull_color"]}, "stack": "s"},
                {"name": "熊證街貨", "type": "bar", "data": bear_vals,
                 "itemStyle": {"color": config.CHART_STYLE["bear_color"]}, "stack": "s"},
            ],
        }
        if spot is not None:
            target_band = next((f"{s}-{s + 99}" for s in full if s <= spot < s + 100), None)
            mark = {
                "silent": True, "symbol": "none",
                "lineStyle": {"color": config.CHART_STYLE["spot_color"], "type": "dashed", "width": 1},
                # v3.4（fix.txt 三.2）：类目轴上的 markLine 只能落在档位中心，label 必须说明这一点，
                # 否则读者会以为线精确画在 23,294。
                "label": {"formatter": (f"現貨 {spot:,.0f}（落在 {target_band} 檔，線畫在檔位中心）"
                                        if target_band else f"現貨 {spot:,.0f}"),
                          "position": "insideEndTop"},
            }
            if target_band:
                # markLine 必须有 data 坐标，否则只画 label 不画线（fix.txt 三.3）
                mark["data"] = [{"yAxis": target_band}]
            else:
                mark["data"] = [{"yAxis": cat[0]}]
                mark["label"]["formatter"] = f"現貨 {spot:,.0f}（在本圖展示區間之外）"
            option["series"][0]["markLine"] = mark
        # v5.31：紅色虛線＝恆指夜期（期貨）收盤價，與現貨線對照看升水/貼水位置
        nf = (fut.get("futures") or {}).get("last")
        if nf:
            nf_band = next((f"{s}-{s + 99}" for s in full if s <= nf < s + 100), None)
            nf_label = (f"夜期收盤 {nf:,.0f}（落在 {nf_band} 檔）" if nf_band
                        else f"夜期收盤 {nf:,.0f}（在本圖展示區間之外）")
            nf_mark = {
                "silent": True, "symbol": "none",
                "lineStyle": {"color": config.CHART_STYLE["night_color"], "type": "dashed", "width": 1.5},
                "label": {"formatter": nf_label, "position": "insideStartTop",
                          "color": config.CHART_STYLE["night_color"]},
                # data 項 label 優先級高過 markLine 級，顏色要喺項上再標一次，
                # 否則深色主題補色 helper 會把佢覆成淺灰
                "data": [{"yAxis": nf_band or cat[0],
                          "label": {"color": config.CHART_STYLE["night_color"]}}],
            }
            option["series"].append({"name": "夜期收盤", "type": "bar", "stack": "s",
                                     "data": [0] * len(full),
                                     "itemStyle": {"color": "transparent"},
                                     "tooltip": {"show": False},
                                     "markLine": nf_mark})
        if street.get("status") == "stale":
            # 用缓存值嘅时候要喺張圖上面直接講明數據日，唔准睇落似當日值
            option["title"] = {"text": f"⚠️ 源本期取唔到：以下為數據日 {street.get('date')} 嘅最近可用值",
                               "left": "center", "top": 0, "textStyle": {"fontSize": 11, "color": "#c00"}}
            option["legend"]["top"] = 22
            option["grid"]["top"] = 48
        js.append(_echarts_init("chart_street", option))
    else:
        js.append(_echarts_init("chart_street", {
            "title": {"text": "牛熊街貨數據暫缺（" + (street.get("note") or "接口暫不可用") + "）",
                      "left": "center", "top": "middle", "textStyle": {"fontSize": 13, "color": "#9CA3AF"}},
            "xAxis": {"type": "value", "show": False},
            "yAxis": {"type": "category", "show": False},
            "series": [],
        }))

    # ---- 图1b（v3.9）：恒指收市 × 牛熊街货档位（叠加显示，攻击目标加粗虚线）----
    _ov, _ = _street_overlay_option(data)
    if _ov:
        # v5.25（n15）：expose 喺 init 成功嗰陣先做（catch 分支唔會指錯圖）
        js.append(_echarts_init("chart_overlay", _ov, expose_as="__OV_CH__"))
        # v5.8： expose series[0]＋裂口帶俾 checkbox toggle（replaceMerge 重塞 series）
        _ser0 = json.dumps((_ov.get("series") or [{}])[0], ensure_ascii=False)
        _gapj = json.dumps(
            (((_ov.get("series") or [None, {}])[1] or {}).get("markArea") or {}).get("data") or [],
            ensure_ascii=False)
        js.append("(function(){window.__OV_SER0__=" + _ser0 + ";"
                  "window.__GAP_AR__=" + _gapj + ";})();")

    # ---- 图4：七巨头 常规盘 vs 盘后 涨跌幅 ----
    us = data.get("us_market") or {}
    ah_map = {r.get("ticker"): r for r in (data.get("us_afterhours") or {}).get("rows") or []}
    syms = [s for s, q in (us.get("megacap") or {}).items() if q and q.get("pct") is not None]
    reg_p = [(us["megacap"][s].get("pct")) for s in syms]
    ah_p = [((ah_map.get(s) or {}).get("after_hours") or {}).get("pct") for s in syms]
    if syms:
        js.append(_echarts_init("chart_ah", {
            "tooltip": {"trigger": "axis"},
            "legend": {"data": ["常規盤漲跌幅", "盤後漲跌幅"], "top": 0},
            "grid": {"left": 50, "right": 30, "top": 32, "bottom": 30},
            "xAxis": {"type": "category", "data": syms},
            "yAxis": {"type": "value", "name": "%"},
            "series": [
                {"name": "常規盤漲跌幅", "type": "bar", "data": reg_p, "itemStyle": {"color": "#0EA5E9"}},
                {"name": "盤後漲跌幅", "type": "bar", "data": ah_p, "itemStyle": {"color": "#F59E0B"}},
            ],
        }))
    else:
        js.append(_empty_chart("chart_ah", "美股個股數據暫缺"))

    # ---- 圖6 已取消（v5.12，用戶 2026-12-10）：牛熊證街貨 30 日趨勢圖移除 ----
    # 街貨口徑本身仍喺 data/history 同 cbbc_ratio CSV；牛熊比棒型圖（cbbc_year）保留。

    # ---- 圖9 已移除（v4.8，用戶 2026-11-25：三系統＋綜合累積贏輸點數圖表取消）----
    # 三系統技術分析本身由 v4.8 起預設退出簡報（SYSTEMS_ON=0），對應嘅累積贏輸點數曲線
    # 都一齊取消：唔再產生 chart_sys 佔位圖，亦唔喺 HTML 留低標題。
    # 引擎仍然保留俾日內執行層（10D）用，但唔再畫呢條曲線。
    # ---- v5.0 新合成图（用户 2026-12-09 指定）：南向／牛熊／期权／CCASS ----
    _sy, _ = _south_year_option(data)
    js.append(_echarts_init("chart_south_year", _sy) if _sy
              else _empty_chart("chart_south_year", "南向資金數據暫缺"))
    _cy, _ = _cbbc_year_option(data)
    js.append(_echarts_init("chart_cbbc_year", _cy) if _cy
              else _empty_chart("chart_cbbc_year", "牛熊街貨歷史基線暫缺"))
    _oy, _ = _opt_year_option(data)
    js.append(_echarts_init("chart_opt_year", _oy) if _oy
              else _empty_chart("chart_opt_year", "期權 PCR/IV 歷史暫缺"))
    # v5.12：席位分析兩張圖（用戶 2026-12-10：異常席位變動／散戶 vs 機構背離改做圖表）
    # v5.25：用戶要求移除 chart_ccass_anom / chart_ccass_div 兩張圖（2026-12-11）；
    # 席位異常同類別合計唔再出圖——散戶 vs 機構嘅觀測由 chart_flow_div 背離圖承擔。
    # v5.21/v5.23：散戶 vs 機構背離圖（用戶 fig2 復刻）＋逐股篩選（用戶 2026-12-11）
    _fdc = _flow_div_codes()
    # v5.25：00700 排第一做默認（席位 Coverage 最全，散戶線先郁得）
    if "00700" in _fdc:
        _fdc = ["00700"] + [c for c in _fdc if c != "00700"]
    _fd_opts = {}
    for _c in _fdc:
        _o = _flow_div_option(_c)
        if _o:
            _fd_opts[_c] = _o
    if _fd_opts:
        # v5.25（M1）：用「第一個有 option 嘅股」做初始圖＋默認 selection——
        # _fdc[0] 可能因股價/席位日零重疊而冇 option，直接索引會 KeyError 炸成個 HTML
        _fd_first = next(iter(_fd_opts))
        js.append(_echarts_init("chart_flow_div", _fd_opts[_fd_first],
                                expose_as="__FD_CH__"))
        js.append("window.__FD_OPTS__=" + json.dumps(_fd_opts, ensure_ascii=False) + ";")
        js.append("(function(){var s=document.getElementById('flowDivSel');"
                  "if(!s||!window.__FD_OPTS__)return;"
                  "Object.keys(window.__FD_OPTS__).forEach(function(k){"
                  "var o=document.createElement('option');o.value=k;o.textContent=k;"
                  "s.appendChild(o);});})();")
    else:
        js.append(_empty_chart("chart_flow_div",
                               "席位歷史不足（<10 日或冇股價）→ 背離圖暫缺"))
    # v5.22：恒指×OI×牛證佔比圖（用戶 fig7 復刻）
    # v5.27：chart_hsi_oi init 已移除（圖唔顯示）；結論入模組 3 正文
    return "\n".join(js)


def _hsi_kline_aligned(data: dict, dates: list[str]) -> list:
    """恒指日 K 对齐到给定交易日序列（缺当日 K 线 → None 占位，ECharts 画空）。"""
    by = {r.get("date"): r for r in ((data.get("hsi_history") or {}).get("HSI") or [])}
    out = []
    for d in dates:
        r = by.get(d)
        if not r:
            out.append(None)
            continue
        c = _fnum(r.get("close"))
        o = _fnum(r.get("open"))
        hi = _fnum(r.get("high"))
        lo = _fnum(r.get("low"))
        out.append([o if o is not None else c, c,
                    lo if lo is not None else c, hi if hi is not None else c])
    return out


_KLINE_STYLE = {"color": "#E3B341", "color0": "#9AA4B2",
                "borderColor": "#E3B341", "borderColor0": "#9AA4B2"}


def _south_year_option(data: dict):
    """v5.0 用户指定：南向资金合成图——主图恒指阴烛（阳橘黄/阴灰），副图＝南向净流量柱
    （流入橘黄/流出灰）＋20 日净流量均线；一年窗。
    数据：runtime history_full（pageSize=300，含最新日）优先；不足 60 日退回基线 CSV。
    返回 (option, 脚注后缀)。"""
    sb = data.get("southbound") or {}
    flow = [r for r in (sb.get("history_full") or []) if r.get("total") is not None]
    src_note = "runtime"
    if len(flow) < 60:
        flow = [r for r in ((data.get("history_base") or {}).get("southbound")
                            or histmod.southbound_history()) if r.get("total") is not None]
        src_note = "基線 CSV"
    if len(flow) < 20:
        return None, ""
    flow = flow[-244:]
    dates = [r["date"] for r in flow]
    # 对齐恒指 K 线；缺当日 K 线的日子整条剔除（candlestick 食唔落 null，SSR 会抛错）
    kline = _hsi_kline_aligned(data, dates)
    keep = [i for i, v in enumerate(kline) if v is not None]
    if not keep:
        return None, ""
    dates = [dates[i] for i in keep]
    kline = [kline[i] for i in keep]
    vals = [flow[i]["total"] for i in keep]
    ma20 = histmod.ma(vals, 20)
    bars = [{"value": v, "itemStyle": {"color": "#E3B341" if (v or 0) >= 0 else "#9AA4B2"}}
            for v in vals]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
        "axisPointer": {"link": [{"xAxisIndex": "all"}]},
        "legend": {"data": ["恒指日 K", "南向淨流量", "20日淨流量均線"], "top": 0},
        "grid": [{"left": 70, "right": 60, "top": 30, "height": "48%"},
                 {"left": 70, "right": 60, "top": "64%", "height": "24%"}],
        "xAxis": [{"type": "category", "data": dates, "gridIndex": 0,
                   "axisLabel": {"show": False}},
                  {"type": "category", "data": dates, "gridIndex": 1}],
        "yAxis": [{"type": "value", "scale": True, "gridIndex": 0, "name": "恒指"},
                  {"type": "value", "gridIndex": 1, "name": "億元", "scale": True}],
        "dataZoom": [{"type": "inside", "xAxisIndex": [0, 1], "start": 0, "end": 100},
                     {"type": "slider", "xAxisIndex": [0, 1], "height": 16, "bottom": 6,
                      "start": 0, "end": 100}],
        "series": [
            {"name": "恒指日 K", "type": "candlestick", "xAxisIndex": 0, "yAxisIndex": 0,
             "itemStyle": dict(_KLINE_STYLE), "data": kline},
            {"name": "南向淨流量", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1,
             "data": bars},
            {"name": "20日淨流量均線", "type": "line", "xAxisIndex": 1, "yAxisIndex": 1,
             "data": ma20, "smooth": True, "showSymbol": False,
             "itemStyle": {"color": "#E3B341"}, "lineStyle": {"width": 1.5}},
        ],
    }, f"（數據源：{src_note}，近 {len(dates)} 個交易日）"


def _cbbc_year_option(data: dict):
    """v5.8（用戶 2026-12-10）：牛熊證合成圖——主圖恒指陰陽燭，副圖＝**牛熊比（牛證÷熊證）棒型**
    ＋以 1 為界嘅分界虛線（>1＝牛證街貨多過熊證）。份數口徑基線 CSV；一年窗。
    HKEX 免費包只保留本年度 → 覆蓋範圍在圖腳注明。返回 (option, 腳註后缀)。"""
    cb = (data.get("history_base") or {}).get("cbbc") or histmod.cbbc_history()
    if not cb or len(cb.get("dates") or []) < 20:
        return None, ""
    dates = cb["dates"][-244:]
    ratio = list(cb["ratio"][-244:])
    # 對齊恒指 K 線；缺當日 K 線的日子整條剔除（candlestick 食唔落 null）
    kline = _hsi_kline_aligned(data, dates)
    keep = [i for i, v in enumerate(kline) if v is not None]
    if not keep:
        return None, ""
    dates = [dates[i] for i in keep]
    kline = [kline[i] for i in keep]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
        "axisPointer": {"link": [{"xAxisIndex": "all"}]},
        "legend": {"data": ["牛熊比（牛÷熊）"], "top": 0},
        "grid": [{"left": 70, "right": 60, "top": 30, "height": "46%"},
                 {"left": 70, "right": 60, "top": "62%", "height": "26%"}],
        "xAxis": [{"type": "category", "data": dates, "gridIndex": 0,
                   "axisLabel": {"show": False}},
                  {"type": "category", "data": dates, "gridIndex": 1}],
        "yAxis": [{"type": "value", "scale": True, "gridIndex": 0, "name": "恒指"},
                  {"type": "value", "gridIndex": 1, "name": "牛÷熊", "scale": True}],
        "dataZoom": [{"type": "inside", "xAxisIndex": [0, 1], "start": 0, "end": 100},
                     {"type": "slider", "xAxisIndex": [0, 1], "height": 16, "bottom": 6,
                      "start": 0, "end": 100}],
        "series": [
            {"name": "恒指日 K", "type": "candlestick", "xAxisIndex": 0, "yAxisIndex": 0,
             "itemStyle": dict(_KLINE_STYLE), "data": kline},
            {"name": "牛熊比（牛÷熊）", "type": "bar", "xAxisIndex": 1, "yAxisIndex": 1,
             # v5.10（用戶 2026-12-10）：棒色＝比 <1 紅（熊證多）、>1 藍（牛證多）、＝1 灰
             "data": [{"value": ratio[i],
                       "itemStyle": {"color": ("#DC2626" if (ratio[i] or 0) < 1 else
                                               "#2563EB" if (ratio[i] or 0) > 1 else "#9AA4B2")}}
                      for i in keep],
             "itemStyle": {"color": "#9AA4B2"},
             "markLine": {"silent": True, "symbol": "none",
                          "lineStyle": {"color": "#9CA3AF", "type": "dashed", "width": 1},
                          "label": {"show": True, "position": "insideEndTop", "fontSize": 10,
                                    "color": "#9CA3AF", "formatter": "分界＝1（牛熊街貨相等）"},
                          "data": [{"yAxis": 1}]}},
        ],
    }, f"（覆蓋 {cb.get('coverage') or '-'}；棒＝牛÷熊比，紅<1／藍>1）"


def _opt_year_option(data: dict):
    """v5.1 用戶指定：期权与大户持仓合成图——主图恒指阴烛，副图＝**持仓PCR＋成交量加權IV**
    （真 put/call 比，来源＝HKEX 恒生指数期权每日市场报告日度汇总，2025-10-02 起）。
    成交量PCR 属 D 级噪音（研究结论_可靠性评级.md）→ 不画；skew 唔再放呢度（改行警示標記）。
    返回 (option, 脚注后缀)。"""
    od = histmod.hsioption_history()
    if len(od) < 20:
        return None, ""
    od = od[-244:]
    dates = [r["date"] for r in od]
    pcr = [r["pcr_oi"] for r in od]
    ivs = [r["iv"] for r in od]
    # 对齐恒指 K 线；缺当日 K 线的日子整条剔除（candlestick 食唔落 null）
    kline = _hsi_kline_aligned(data, dates)
    keep = [i for i, v in enumerate(kline) if v is not None]
    if not keep:  # 冇任何一日對得上恒指 K 線 → 降級缺席（唔准 crash）
        return None, ""
    dates = [dates[i] for i in keep]
    kline = [kline[i] for i in keep]
    pcr = [pcr[i] for i in keep]
    ivs = [ivs[i] for i in keep]
    # v5.2：用戶要求底部/頂部警示 pin 放呢幅圖（v5.1 放疊加圖，移過嚟）。
    # 警示日唔喺本圖窗口（對唔上 K 線）就自動捨棄；口徑見 history.warning_signals。
    _sig = histmod.warning_signals(data)
    _by_date = {r.get("date"): r for r in ((data.get("hsi_history") or {}).get("HSI") or [])}
    _dset = set(dates)
    _mp = []
    for _d in _sig["bottom"]:
        _lo = _fnum((_by_date.get(_d) or {}).get("low"))
        if _lo is not None and _d in _dset:
            _mp.append({"coord": [_d, _lo], "symbol": "pin", "symbolSize": 26,
                        "itemStyle": {"color": "#E3B341"},
                        "label": {"show": True, "formatter": "底", "fontSize": 9,
                                  "color": "#0D1117"}})
    for _d in _sig["top"]:
        _hi = _fnum((_by_date.get(_d) or {}).get("high"))
        if _hi is not None and _d in _dset:
            _mp.append({"coord": [_d, _hi], "symbol": "pin", "symbolSize": 26,
                        "itemStyle": {"color": "#9AA4B2"},
                        "label": {"show": True, "formatter": "頂", "fontSize": 9,
                                  "color": "#0D1117"}})
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "cross"}},
        "axisPointer": {"link": [{"xAxisIndex": "all"}]},
        "legend": {"data": ["恒指日 K", "PCR(持仓量)", "加權IV%"], "top": 0},
        "grid": [{"left": 70, "right": 70, "top": 30, "height": "46%"},
                 {"left": 70, "right": 70, "top": "62%", "height": "26%"}],
        "xAxis": [{"type": "category", "data": dates, "gridIndex": 0,
                   "axisLabel": {"show": False}},
                  {"type": "category", "data": dates, "gridIndex": 1}],
        "yAxis": [{"type": "value", "scale": True, "gridIndex": 0, "name": "恒指"},
                  {"type": "value", "gridIndex": 1, "name": "PCR(持仓量)", "scale": True},
                  {"type": "value", "gridIndex": 1, "position": "right", "name": "IV%",
                   "scale": True, "splitLine": {"show": False}}],
        "dataZoom": [{"type": "inside", "xAxisIndex": [0, 1], "start": 0, "end": 100},
                     {"type": "slider", "xAxisIndex": [0, 1], "height": 16, "bottom": 6,
                      "start": 0, "end": 100}],
        "series": [
            {"name": "恒指日 K", "type": "candlestick", "xAxisIndex": 0, "yAxisIndex": 0,
             "itemStyle": dict(_KLINE_STYLE), "data": kline,
             # v5.2：底部/頂部警示 pins（僅位置警示，唔係方向預測）
             "markPoint": {"data": _mp}},
            {"name": "PCR(持仓量)", "type": "line", "xAxisIndex": 1, "yAxisIndex": 1,
             "data": pcr, "showSymbol": False, "itemStyle": {"color": "#E3B341"}},
            {"name": "加權IV%", "type": "line", "xAxisIndex": 1, "yAxisIndex": 2,
             "data": ivs, "showSymbol": False, "itemStyle": {"color": "#9DA7B3"}},
        ],
    }, (f"（PCR＝持仓量口徑；IV＝成交量加權；覆蓋 {dates[0]} → {dates[-1]}；成交量PCR 屬 D 級噪音不畫）"
        f" 底部/頂部警示 pin（用戶回測規則：底＝skew>2；頂＝牛證z>0.5 且PCR z>0.5 或南向20日<-300億）："
        f"窗口內觸發 底{len(_sig['bottom'])}日／頂{len(_sig['top'])}日（全歷史）；僅位置警示，唔係方向預測。")


def _ccass_option(data: dict):
    """v5.0 用户指定：CCASS 核心权重持仓变动图——每股净变动（全体参与者和差，万股），
    增持橘黄/减持灰。数据＝ccass_diff.moved（两日快照差分）；本期无差分返回 None。"""
    cd = data.get("ccass_diff") or {}
    moved = cd.get("moved") or {}
    if not moved:
        return None, ""
    names = {"00700": "騰訊", "09988": "阿里", "00941": "中移動",
             "00005": "匯豐", "02800": "盈富"}
    nets = []
    for c in moved:
        if not moved.get(c):
            continue
        nets.append((c, round(sum((m.get("delta") or 0) for m in moved[c]) / 1e4, 1)))
    if not nets:
        return None, ""
    nets.sort(key=lambda x: x[1])
    labels = [f"{names.get(c, c)} {c}" for c, _ in nets]
    vals = [v for _, v in nets]
    bars = [{"value": v, "itemStyle": {"color": "#E3B341" if v >= 0 else "#9AA4B2"}}
            for v in vals]
    return {
        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
        "grid": {"left": 110, "right": 70, "top": 20, "bottom": 30},
        "xAxis": {"type": "value", "name": "萬股"},
        "yAxis": {"type": "category", "data": labels, "axisLabel": {"fontSize": 11}},
        "series": [{"name": "淨變動", "type": "bar", "data": bars,
                    "markLine": {"silent": True, "symbol": "none",
                                 "data": [{"xAxis": 0, "lineStyle": {"color": "#30363D"}}]},
                    "label": {"show": True, "position": "right", "fontSize": 10,
                              "color": "#9DA7B3", "formatter": "{c}"}}],
    }, f"（差分區間 {cd.get('prev_date')} → {cd.get('cur_date')}）"


def _chart_meta_notes(data: dict) -> dict:
    """render_html 模板用的新合成图脚注（覆盖/口径提示）。与 _build_charts_js 分开重算
    （builder 都係纯本地计算，无网络成本）。"""
    out = {}
    for key, fn in (("south", _south_year_option), ("cbbc", _cbbc_year_option),
                    ("opt", _opt_year_option), ("ccass", _ccass_option)):
        opt, note = fn(data)
        out[key] = note if opt else ""
    return out


def _empty_chart(dom_id: str, text: str) -> str:
    return _echarts_init(dom_id, {
        "title": {"text": text, "left": "center", "top": "middle",
                  "textStyle": {"fontSize": 13, "color": "#9CA3AF"}},
        "xAxis": {"type": "value", "show": False},
        "yAxis": {"type": "category", "show": False},
        "series": [],
    })


def _sanitize_option(option: dict, where: str = "") -> dict:
    """递归清掉「被 JSON 序列化成字符串的 JS 函数」。

    线上事故（11-09 用户截图）：`"formatter": "function(v){return v.toLocaleString();}"` 经过
    json.dumps 之后在 JS 里只是**普通字符串**，ECharts 不会把它当函数，于是轴标签/tooltip 上
    直接把整段 `function(...)` 当文字打印出来。option 必须是纯 JSON——要格式化就用 ECharts
    的字符串模板（{b}/{c}/{value}）或者干脆不填（它自带默认格式）。这里发现就删掉该键并告警，
    避免再出现"能生成但看不懂"的图。
    """
    if isinstance(option, dict):
        out: dict = {}
        for k, v in option.items():
            if isinstance(v, str) and v.strip().startswith("function("):
                log.warning("图表 %s 的 %s 写成了函数字符串（JSON 序列化后不会生效），已移除", where or "?", k)
                continue
            out[k] = _sanitize_option(v, where)
        return out
    if isinstance(option, list):
        return [_sanitize_option(v, where) for v in option]
    return option


def _echarts_init(dom_id: str, option: dict, expose_as: str = "") -> str:
    """生成一个图表的初始化代码：option 强制纯 JSON + **每个图表独立 try/catch**。

    为什么必须 try/catch：所有 init 都在同一段 script 里顺序执行，前一个 setOption 抛错会让
    后面的图表全部不再初始化（11-09 实测：叠加图 markArea 写法错误抛 'coord' → 趋势图、ADR、
    七巨头、南向、六日趋势、路径图六个框全空白）。现在坏一个只坏一个，并把错误文字显示在框里。

    v5.25（n15）：expose_as 喺 **init 成功嗰陣**先 expose 實例——之前用
    `CHARTS[CHARTS.length-1]` 喺 catch 分支會指錯圖（dropdown/toggle 改錯圖）。
    """
    opt = _dark_chart(_sanitize_option(option, dom_id))
    payload = json.dumps(opt, ensure_ascii=False)
    # v5.28 fix：expose 變数名必须加引號——之前 window[__OV_CH__] 係 runtime
    # ReferenceError（SSR/node --check 捉唔到），catch 住就顯示「渲染失敗」框
    expose = ("if(window[\"" + expose_as + "\"]==null)window[\"" + expose_as + "\"]=ch;"
              if expose_as else "")
    return ("(function(){try{var el=document.getElementById('" + dom_id + "');"
            "if(!el){return;}var ch=echarts.init(el);ch.setOption(" + payload + ");CHARTS.push(ch);"
            + expose + "}"
            "catch(e){var el2=document.getElementById('" + dom_id + "');"
            "if(el2){el2.innerHTML='<div class=\"cerr\">此圖表渲染失敗（不影響其他圖表）：'"
            "+(e&&e.message?e.message:e)+'</div>';}}})();")
