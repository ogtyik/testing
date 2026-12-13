# -*- coding: utf-8 -*-
"""
報告的樣式與前端腳本：沿用原版「深色專業終端風」（深底、琥珀強調、淺灰陰燭），
另外提供 light 主題對照。圖表全部由內嵌 JS 用 SVG 繪製，不依賴任何 CDN。
"""

CSS = r"""
:root{
  --bg:#0D1117; --card:#161B22; --card-2:#1C2128;
  --line:#30363D; --line-soft:#21262D;
  --txt:#E6EDF3; --txt-2:#9DA7B3; --txt-3:#6E7681;
  --accent:#E3B341; --accent-dim:#9E6A03;
  --up:#E3B341; --down:#9AA4B2; --blue:#58A6FF;
  --candle-up:#E3B341; --candle-down:#9AA4B2;
  --bar-pos:#E3B341; --bar-neg:#9AA4B2;
  --weak1:#DB6D28; --weak2:#8B949E;
  --shadow:0 10px 40px rgba(0,0,0,.55);
}
html[data-theme="light"]{
  /* 白日（清新紙感）＝ 早期 UI 設計的那套配色：#F6F6F3 紙底、白卡、#EB6834 橙、
     漲綠 #1BAF7A / 跌紅 #E34948（A 股習慣），藍 #2A78D6 */
  --bg:#F6F6F3; --card:#FFFFFF; --card-2:#F0F0EB;
  --line:#E4E4DE; --line-soft:#EEEAE3;
  --txt:#1C1C1A; --txt-2:#4A4A45; --txt-3:#8A8A84;
  --accent:#EB6834; --accent-dim:#F0DCC0;
  --up:#1BAF7A; --down:#E34948; --blue:#2A78D6;
  --candle-up:#F2A93B; --candle-down:#1C1C1A;
  --bar-pos:#1BAF7A; --bar-neg:#E34948;
  --weak1:#B03634; --weak2:#8A8A84;
  --shadow:0 8px 24px rgba(28,28,26,.10);
}

html[data-theme="gold"]{
  /* 暗金（玻璃光感）：琥珀主色不變，加深底、玻璃卡、柔光。
     漲跌維持原版語義（漲琥珀金、跌灰藍），不放綠紅。 */
  --bg:#090B0F; --card:#101319; --card-2:#151A21;
  --line:rgba(227,179,65,.16); --line-soft:rgba(227,179,65,.09);
  --txt:#ECE9E1; --txt-2:#A9A293; --txt-3:#6E6A60;
  --accent:#E3B341; --accent-dim:rgba(227,179,65,.42);
  --up:#E9BE55; --down:#7C86A8; --blue:#6FA8FF;
  --candle-up:#E3B341; --candle-down:#7C86A8;
  --bar-pos:#E3B341; --bar-neg:#7C86A8;
  --weak1:#DB6D28; --weak2:#8B949E;
  --shadow:0 24px 60px -46px rgba(227,179,65,.45);
}
html[data-theme="gold"] body{
  background:radial-gradient(820px 380px at 96% -8%,rgba(227,179,65,.16),transparent 62%),
    radial-gradient(700px 420px at 4% 108%,rgba(111,168,255,.10),transparent 66%),var(--bg)}
html[data-theme="gold"] h1{text-shadow:0 0 30px rgba(227,179,65,.20)}
html[data-theme="gold"] .seal{border-color:rgba(227,179,65,.45);color:#F3D688;border-radius:14px;
  background:radial-gradient(circle at 30% 20%,rgba(227,179,65,.16),transparent 70%);
  box-shadow:0 0 22px rgba(227,179,65,.18),inset 0 0 16px rgba(227,179,65,.10)}
html[data-theme="gold"] .report-nav a{background:rgba(255,255,255,.025);border-color:rgba(227,179,65,.16)}
html[data-theme="gold"] .report-nav a.on{background:linear-gradient(92deg,rgba(227,179,65,.22),rgba(255,138,61,.14));
  color:#FFE7AE;border-color:rgba(227,179,65,.44);box-shadow:0 0 16px rgba(227,179,65,.22)}
html[data-theme="gold"] .mode-badge{color:#F3D688;border-color:rgba(227,179,65,.35);background:rgba(227,179,65,.08)}
html[data-theme="gold"] .panel,
html[data-theme="gold"] .summary-card,
html[data-theme="gold"] .rank-scroll,
html[data-theme="gold"] .chart-scroll,
html[data-theme="gold"] .note{border-radius:12px;border-color:rgba(227,179,65,.13);
  background:linear-gradient(180deg,rgba(227,179,65,.055),transparent 46%),var(--card);
  box-shadow:0 24px 60px -46px rgba(227,179,65,.45),inset 0 1px 0 rgba(255,255,255,.03)}
html[data-theme="gold"] .stat{border-radius:10px;border-color:rgba(227,179,65,.14);
  background:linear-gradient(180deg,rgba(227,179,65,.07),transparent 72%)}
html[data-theme="gold"] .stat .v{text-shadow:0 0 18px rgba(227,179,65,.28)}
html[data-theme="gold"] .stat .v.down{text-shadow:0 0 18px rgba(124,134,168,.35)}
html[data-theme="gold"] .sec-head h2::before{background:linear-gradient(180deg,#F3D688,#B7862A);border-radius:2px}
html[data-theme="gold"] th{background:transparent;border-bottom-color:rgba(227,179,65,.22);letter-spacing:.1em}
html[data-theme="gold"] tbody tr:hover{background:rgba(227,179,65,.06)}
html[data-theme="gold"] tbody tr.active{background:rgba(227,179,65,.10);box-shadow:inset 3px 0 0 #E3B341}
html[data-theme="gold"] .chip.pos{background:rgba(227,179,65,.12);border-color:rgba(227,179,65,.36);color:#F3D688}
html[data-theme="gold"] .tag.a{background:rgba(227,179,65,.12);border-color:rgba(227,179,65,.36);color:#F3D688}
html[data-theme="gold"] .btn{border-color:rgba(227,179,65,.22)}
html[data-theme="gold"] .btn.accent{color:#F3D688;border-color:rgba(227,179,65,.42)}

html[data-theme="neon"]{
  /* 霓虹（青春炫酷）：白底、電光青 #00D1C1 + 螢光紫 #7C3AED、粗黑邊 + 實心硬陰影。
     漲綠跌紅維持白日口徑，陰陽燭同白日（陽燭橘黃／陰燭黑）。 */
  --bg:#FFFFFF; --card:#FFFFFF; --card-2:#F6FEFF;
  --line:#12141A; --line-soft:#E3E6EC;
  --txt:#0C0E14; --txt-2:#454B57; --txt-3:#8A909C;
  --accent:#00B8AC; --accent-dim:#C6F5F1;
  --up:#0FA958; --down:#F0355A; --blue:#6D3BE8;
  --candle-up:#F2A93B; --candle-down:#1C1C1A;
  --bar-pos:#0FA958; --bar-neg:#F0355A;
  --weak1:#F0355A; --weak2:#8A909C;
  --shadow:5px 5px 0 #12141A;
}
html[data-theme="neon"] body{background:
  radial-gradient(620px 300px at 100% -6%,rgba(0,209,193,.13),transparent 62%),
  radial-gradient(560px 280px at -6% 0%,rgba(124,58,237,.10),transparent 66%),#fff}
html[data-theme="neon"] h1{font-weight:900;letter-spacing:-.01em;color:#0C0E14}
html[data-theme="neon"] h1::after{content:"";display:inline-block;width:34px;height:10px;margin-left:12px;
  vertical-align:middle;border-radius:2px;background:linear-gradient(90deg,#00D1C1,#7C3AED)}
html[data-theme="neon"] .seal{border:2px solid #12141A;border-radius:10px;color:#0C0E14;background:#E6FF3D;
  box-shadow:3px 3px 0 #12141A}
html[data-theme="neon"] .report-nav a{background:#fff;border:2px solid #12141A;border-radius:10px;color:#454B57}
html[data-theme="neon"] .report-nav a.on{background:#12141A;color:#E6FF3D;border-color:#12141A;
  box-shadow:3px 3px 0 #00D1C1}
html[data-theme="neon"] .mode-badge{background:#F0FFFC;border-color:#00B8AC;color:#00706A;border-radius:6px;
  letter-spacing:.18em}
html[data-theme="neon"] .head-rule{height:4px;border-radius:2px;
  background:linear-gradient(90deg,#00D1C1 0,#7C3AED 170px,#E3E6EC 170px,#E3E6EC 100%)}
html[data-theme="neon"] .panel,
html[data-theme="neon"] .summary-card,
html[data-theme="neon"] .rank-scroll,
html[data-theme="neon"] .chart-scroll{border:2px solid #12141A;border-radius:14px;background:#fff;
  box-shadow:5px 5px 0 #12141A}
html[data-theme="neon"] .note{border:2px solid #12141A;border-radius:10px;background:#F0FFFC;
  box-shadow:3px 3px 0 #12141A}
html[data-theme="neon"] .summary-card{padding:18px 20px}
html[data-theme="neon"] .stat{background:#fff;border:2px solid #E3E6EC;border-radius:12px;padding:10px 12px 8px;
  box-shadow:none}
html[data-theme="neon"] .stat .k{letter-spacing:.10em;color:#8A909C;font-weight:700;font-size:10.5px}
html[data-theme="neon"] .stat .v{font-weight:900;letter-spacing:-.01em}
html[data-theme="neon"] .sec-head{border-bottom:2px solid #12141A}
html[data-theme="neon"] .sec-head h2{font-weight:900;letter-spacing:.01em;color:#0C0E14}
html[data-theme="neon"] .sec-head h2::before{width:10px;height:10px;border-radius:3px;margin-right:11px;
  background:linear-gradient(135deg,#00D1C1,#7C3AED)}
html[data-theme="neon"] th{background:#F6FEFF;border-bottom:2px solid #12141A;color:#454B57;
  letter-spacing:.08em;font-weight:800}
html[data-theme="neon"] tr:hover td{background:#F6FEFF}
html[data-theme="neon"] tbody tr.active td{background:#E6FF3D}
html[data-theme="neon"] tbody tr.active{box-shadow:inset 4px 0 0 #12141A}
html[data-theme="neon"] .chip.pos{background:#F0FFFC;border-color:#00B8AC;color:#00706A;border-radius:6px}
html[data-theme="neon"] .tag.a{background:#F0FFFC;border-color:#00B8AC;color:#00706A;border-radius:6px}
html[data-theme="neon"] .btn{background:#fff;border:2px solid #12141A;border-radius:10px;color:#0C0E14;
  font-weight:700;box-shadow:2px 2px 0 #12141A}
html[data-theme="neon"] .btn.accent{color:#00706A;border-color:#00B8AC;background:#F0FFFC}
html[data-theme="neon"] .toolbar{background:#fff;border:2px solid #12141A;border-radius:10px}
html[data-theme="neon"] .theme-pick select{border:2px solid #12141A;border-radius:10px;background-color:#fff;
  color:#0C0E14;font-weight:700}

/* ===== 主題選擇下拉 ===== */
.theme-pick{display:inline-flex;align-items:center;gap:6px}
.theme-pick select{
  appearance:none;-webkit-appearance:none;-moz-appearance:none;
  min-width:118px;
  font:inherit;font-size:13px;line-height:1.2;padding:7px 32px 7px 12px;cursor:pointer;
  background-color:var(--card);color:var(--txt);border:1px solid var(--line);border-radius:6px;
  background-image:linear-gradient(45deg,transparent 50%,var(--txt-2) 50%),
                   linear-gradient(135deg,var(--txt-2) 50%,transparent 50%);
  background-position:calc(100% - 17px) 53%,calc(100% - 12px) 53%;
  background-size:5px 5px,5px 5px;background-repeat:no-repeat}
.theme-pick select:hover{border-color:var(--accent)}
.theme-pick select:focus-visible{outline:2px solid var(--accent);outline-offset:2px}
.theme-pick select option{background:var(--card);color:var(--txt)}

*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--txt);
  font-family:"Segoe UI","Microsoft JhengHei","PingFang SC","Noto Sans TC",sans-serif;
  font-size:15px;line-height:1.7;font-variant-numeric:tabular-nums;
  transition:background .2s,color .2s}
html[data-theme="light"] .stat{background:#fff;border-color:#E4E4DE}
html[data-theme="light"] .summary-card{box-shadow:0 2px 10px rgba(28,28,26,.05)}
html[data-theme="light"] tr:hover td{background:#FBFBF8}
html[data-theme="dark"] body{background-image:radial-gradient(ellipse 900px 340px at 50% -80px,rgba(227,179,65,.06),transparent 70%)}
.wrap{max-width:1080px;margin:0 auto;padding:0 16px 40px}
a{color:var(--accent)}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

/* ===== 頁眉 ===== */
header{padding:34px 0 6px}
.head-row{display:flex;align-items:flex-start;gap:16px;flex-wrap:wrap}
.title-block{min-width:0;flex:1 1 320px}
h1{font-size:28px;font-weight:700;letter-spacing:.08em;line-height:1.3}
.subtitle{color:var(--txt-2);font-size:14px;margin-top:6px}
.subtitle b{color:var(--txt);font-weight:600}
.seal{width:52px;height:52px;flex:0 0 auto;border-radius:8px;border:2px solid var(--accent);
  color:var(--accent);display:flex;align-items:center;justify-content:center;
  writing-mode:vertical-rl;letter-spacing:3px;font-size:19px;font-weight:700;line-height:1.1;
  box-shadow:0 0 14px rgba(227,179,65,.18)}
.report-nav{display:inline-flex;gap:6px;margin-left:10px;vertical-align:middle}
.report-nav a{font-size:12.5px;padding:2px 11px;border:1px solid var(--line);border-radius:999px;
  color:var(--txt-2);text-decoration:none;background:var(--card-2)}
.report-nav a:hover{color:var(--txt);border-color:var(--txt-3)}
.report-nav a.on{color:#000;background:var(--accent);border-color:var(--accent);font-weight:600}
.mode-badge{display:inline-block;margin-top:10px;padding:3px 12px;border:1px solid var(--accent-dim);
  color:var(--accent);border-radius:4px;font-size:13px;letter-spacing:.2em;background:rgba(227,179,65,.07)}
.head-rule{height:1px;margin-top:18px;
  background:linear-gradient(90deg,var(--accent) 0,var(--accent) 90px,var(--line) 90px,var(--line) 100%)}
.toolbar{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:12px}
.toolbar .spacer{flex:1 1 auto}
.btn{border:1px solid var(--line);background:var(--card-2);color:var(--txt-2);
  border-radius:6px;padding:5px 12px;font-size:13px;cursor:pointer;font-family:inherit;min-height:32px}
.btn:hover{border-color:var(--txt-3);color:var(--txt)}
.btn.accent{border-color:var(--accent-dim);color:var(--accent)}

/* ===== 區塊 ===== */
section{margin:34px 0}
.sec-head{display:flex;align-items:baseline;gap:12px;border-bottom:1px solid var(--line-soft);
  padding-bottom:8px;margin-bottom:16px;flex-wrap:wrap}
.sec-head h2{font-size:20px;font-weight:700;letter-spacing:.06em;display:flex;align-items:center}
.sec-head h2::before{content:"";width:6px;height:18px;background:var(--accent);border-radius:1px;
  margin-right:10px;flex:0 0 auto}
.sec-head .note{color:var(--txt-3);font-size:13px;border:0;background:none;padding:0;margin:0;border-radius:0}
h3{font-size:15px;font-weight:700;color:var(--txt);margin:18px 0 8px;letter-spacing:.03em}

/* ===== 總結卡 ===== */
.summary-card{border:1px solid var(--line);background:var(--card);padding:18px 20px;border-radius:8px}
.summary-card .headline{font-size:16px;line-height:1.9}
.summary-card ul{margin:6px 0 0 18px}
.summary-card li{margin:4px 0;color:var(--txt-2);font-size:14.5px}
.summary-card li b{color:var(--txt)}
.stat-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:14px}
.stat{border:1px solid var(--line-soft);background:var(--card-2);padding:8px 14px;
  border-radius:6px;min-width:118px}
.stat .k{font-size:12.5px;color:var(--txt-3);letter-spacing:.08em}
.stat .v{font-size:17px;font-weight:700;margin-top:2px}
.stat .v.up{color:var(--up)} .stat .v.down{color:var(--down)}
.stat .n{font-size:11.5px;color:var(--txt-3);margin-top:1px}

/* ===== 面板 / 表格 ===== */
.panel{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:14px}
.panel .hint{font-size:12.5px;color:var(--txt-3);margin-bottom:8px}
.tbl-scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:14px}
th{font-size:12.5px;color:var(--txt-3);font-weight:600;text-align:right;letter-spacing:.05em;
  padding:8px 10px;border-bottom:1px solid var(--line);white-space:nowrap;background:var(--card)}
th:first-child,td:first-child{text-align:left}
td{padding:8px 10px;border-bottom:1px solid var(--line-soft);text-align:right;white-space:nowrap}
tbody tr{transition:background .15s}
tr[data-sym]{cursor:pointer}
tbody tr:hover{background:var(--card-2)}
tbody tr.active{background:rgba(227,179,65,.09);box-shadow:inset 3px 0 0 var(--accent)}
td.name{font-weight:600;color:var(--txt);text-align:left}
td.left{text-align:left}
td.up,span.up{color:var(--up);font-weight:600}
td.down,span.down{color:var(--down);font-weight:600}
td.mut,.mut{color:var(--txt-3)}
.chip{display:inline-block;padding:1px 9px;border-radius:4px;font-size:12.5px;line-height:1.6;
  border:1px solid var(--line);background:var(--card-2);color:var(--txt-2)}
.chip.pos{background:rgba(227,179,65,.12);border-color:var(--accent-dim);color:var(--accent)}
.chip.neg{background:transparent;border-color:var(--line);color:var(--txt-2)}
.chip[data-sym]{cursor:pointer}
.chip[data-sym]:hover{border-color:var(--accent)}
.tag{display:inline-block;padding:1px 9px;border-radius:4px;font-size:12.5px;line-height:1.6;
  border:1px solid var(--line);background:var(--card-2);color:var(--txt-2);white-space:nowrap}
.tag.a{background:rgba(227,179,65,.12);border-color:var(--accent-dim);color:var(--accent)}
.tag.b{background:rgba(88,166,255,.10);border-color:#1F6FEB;color:var(--blue)}
.tag.c{background:transparent;border-style:dashed;color:var(--txt-3)}

/* ===== 滾動窗口 ===== */
.rank-scroll{max-height:432px;overflow-y:auto;border:1px solid var(--line);border-radius:8px;background:var(--card)}
.rank-scroll table{border:0}
.rank-scroll thead th{position:sticky;top:0;z-index:2;box-shadow:0 1px 0 var(--line)}
.chart-scroll{max-height:440px;overflow-y:auto;border:1px solid var(--line);border-radius:8px;background:var(--card);padding:8px}
.chart{width:100%;display:block}
.note{border:1px solid var(--line);border-left:3px solid var(--blue);border-radius:6px;
  padding:12px 14px;margin:12px 0;font-size:13.5px;color:var(--txt-2);background:var(--card)}
.note b{color:var(--txt)}
.warn{border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:6px;
  padding:12px 14px;margin:12px 0;font-size:13.5px;color:var(--txt-2);background:var(--card)}
.warn ul{margin:6px 0 0 18px}
.sub{color:var(--txt-3);font-size:12.5px;margin-top:8px;line-height:1.7}
.sector-filter{display:flex;align-items:center;gap:8px;margin:0 0 10px;flex-wrap:wrap;
  color:var(--txt-2);font-size:13.5px}
.sector-filter select{background:var(--card);border:1px solid var(--line);color:var(--txt);
  padding:5px 10px;border-radius:6px;font-family:inherit;font-size:13.5px;min-height:34px}
.cnt{font-size:12px;color:var(--txt-3);font-weight:400;margin-left:6px}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:16px}
@media(max-width:1040px){.grid-2{grid-template-columns:1fr}}
.mom-bar{display:flex;gap:14px;align-items:center;flex-wrap:wrap;margin:0 0 10px}
.mom-bar .range-toggle{flex-wrap:wrap}
.mom-bar .range-toggle button{font-size:13px;padding:4px 12px}
.mom-bar .range-toggle b{color:var(--txt-3);font-weight:600;margin-left:5px}
.mom-bar .range-toggle button.active b{color:rgba(0,0,0,.62)}

/* ===== K 線彈窗 ===== */
.modal-mask{position:fixed;inset:0;background:rgba(0,0,0,.62);display:none;align-items:center;
  justify-content:center;padding:18px;z-index:50}
.modal-mask.show{display:flex}
.modal{background:var(--card);border:1px solid var(--line);border-radius:10px;box-shadow:var(--shadow);
  width:min(940px,100%);max-height:92vh;overflow:auto;padding:16px 18px 12px}
.modal-head{display:flex;align-items:baseline;gap:12px;flex-wrap:wrap;margin-bottom:8px}
.modal-head b{font-size:17px;letter-spacing:.03em}
.modal-head .meta{color:var(--txt-3);font-size:12.5px}
.modal-close{margin-left:auto;border:1px solid var(--line);background:var(--card-2);color:var(--txt-2);
  width:32px;height:32px;border-radius:6px;cursor:pointer;font-size:15px;line-height:1;font-family:inherit}
.modal-close:hover{color:var(--txt);border-color:var(--txt-3)}
.range-toggle{display:inline-flex;gap:6px}
.range-toggle button{padding:2px 12px;border:1px solid var(--line);background:var(--card-2);
  color:var(--txt-2);border-radius:4px;font-size:12.5px;cursor:pointer;font-family:inherit;min-height:28px}
.range-toggle button.active{background:var(--accent);color:var(--bg);border-color:var(--accent);font-weight:600}
.cd-readout{display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px;color:var(--txt-2);
  border-top:1px solid var(--line-soft);padding-top:8px;margin-top:6px}
.cd-readout b{color:var(--txt)}

/* ===== 頁脚 ===== */
footer{margin:44px 0 30px;padding-top:16px;border-top:1px solid var(--line-soft);
  color:var(--txt-3);font-size:13px;line-height:1.9}
@media (min-width:768px){h1{font-size:32px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}html{scroll-behavior:auto}}
"""

JS = r"""
const P = JSON.parse(document.getElementById('payload').textContent);
const $ = id => document.getElementById(id);
let COL = {};
function readCols(){
  const cs = getComputedStyle(document.documentElement);
  const g = n => cs.getPropertyValue(n).trim();
  COL = {bg:g('--bg'), card:g('--card'), card2:g('--card-2'), line:g('--line'), soft:g('--line-soft'),
         txt:g('--txt'), txt2:g('--txt-2'), txt3:g('--txt-3'),
         accent:g('--accent'), down:g('--down'), blue:g('--blue'),
         candleUp:g('--candle-up'), candleDown:g('--candle-down'),
         barPos:g('--bar-pos'), barNeg:g('--bar-neg'),
         weak1:g('--weak1'), weak2:g('--weak2')};
}
const esc = s => String(s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
function nice(v){ return Math.abs(v) >= 100 ? v.toFixed(0) : (Math.abs(v) >= 10 ? v.toFixed(1) : v.toFixed(2)); }

/* ============ 橫條圖：板塊 20 日超額 ============ */
function hbar(el, rows){
  if(!el || !rows.length) return;
  const labelW = 96, padR = 64, rowH = 26, top = 8;
  const W = 1000, H = rows.length * rowH + top + 10;
  const maxPos = Math.max(0, ...rows.map(r => r.v)) || 1;
  const maxNeg = Math.max(0, ...rows.map(r => -r.v)) || 1;
  const span = W - labelW - padR;
  const zero = labelW + span * (maxNeg / (maxNeg + maxPos));
  const sc = span / (maxNeg + maxPos);
  let s = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="板塊超額橫條圖">`;
  s += `<line x1="${zero}" y1="${top-2}" x2="${zero}" y2="${H-10}" stroke="${COL.line}" stroke-width="1"/>`;
  rows.forEach((r, i) => {
    const y = top + i * rowH, h = 13;
    const x = r.v >= 0 ? zero : zero + r.v * sc;
    const w = Math.max(2, Math.abs(r.v) * sc);
    const col = r.v >= 0 ? (COL.barPos || COL.accent) : (COL.barNeg || COL.down);
    s += `<g class="hbar-row" data-sym="${esc(r.t || '')}" style="cursor:pointer">`
       + `<rect x="0" y="${y}" width="${W}" height="${rowH}" fill="transparent"/>`
       + `<rect x="${x.toFixed(1)}" y="${y+3}" width="${w.toFixed(1)}" height="${h}" rx="2" fill="${col}" opacity="${r.v>=0?0.9:0.75}"/>`;
    s += `<text x="${labelW-10}" y="${y+14}" font-size="12.5" fill="${COL.txt2}" text-anchor="end">${esc(r.name || r.n)}</text>`
       + ``;
    const tx = r.v >= 0 ? x + w + 7 : zero + 7;
    s += `<text x="${tx.toFixed(1)}" y="${y+14}" font-size="12" fill="${COL.txt3}" text-anchor="start">${(r.v/100)>=0?'+':''}${(r.v/100).toFixed(1)}%</text></g>`;
  });
  s += `<text x="${zero}" y="${H-1}" font-size="11" fill="${COL.txt3}" text-anchor="middle">0%</text>`;
  s += `</svg>`;
  el.innerHTML = s;
}

/* ============ 多線圖：60 日相對強弱 ============ */
function pathsChart(el){
  if(!el) return;
  const d = P.paths; if(!d || !d.dates.length) return;
  const W = 1000, H = 300, L = 46, R = 16, T = 14, B = 28;
  const pw = W - L - R, ph = H - T - B;
  let lo = Infinity, hi = -Infinity;
  d.series.forEach(x => x.v.forEach(v => { if(v < lo) lo = v; if(v > hi) hi = v; }));
  if(!isFinite(lo)) return;
  const pad = (hi - lo) * 0.12 || 0.01; lo -= pad; hi += pad;
  const sx = i => L + pw * i / Math.max(1, d.dates.length - 1);
  const sy = v => T + ph * (1 - (v - lo) / (hi - lo));
  let s = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="60 日相對強弱走勢">`;
  [0, .5, 1].forEach(f => {
    const v = lo + (hi - lo) * f, y = sy(v);
    s += `<line x1="${L}" y1="${y.toFixed(1)}" x2="${W-R}" y2="${y.toFixed(1)}" stroke="${COL.soft}" stroke-width="1"/>`;
    s += `<text x="${L-6}" y="${(y+4).toFixed(1)}" font-size="10.5" text-anchor="end" fill="${COL.txt3}">${(v*100).toFixed(0)}%</text>`;
  });
  if(lo < 0 && hi > 0){
    const y = sy(0);
    s += `<line x1="${L}" y1="${y.toFixed(1)}" x2="${W-R}" y2="${y.toFixed(1)}" stroke="${COL.line}" stroke-width="1" stroke-dasharray="4 3"/>`;
  }
  d.series.forEach(ser => {
    const col = ser.hi === 1 ? COL.accent : ser.hi === 2 ? COL.blue :
                ser.hi === 3 ? COL.weak1 : ser.hi === 4 ? COL.weak2 : COL.line;
    const wid = ser.hi ? 2.1 : 1.2, op = ser.hi ? 1 : 0.7;
    const pts = ser.v.map((v, i) => `${i ? 'L' : 'M'}${sx(i).toFixed(1)},${sy(v).toFixed(1)}`).join(' ');
    s += `<path d="${pts}" fill="none" stroke="${col}" stroke-width="${wid}" opacity="${op}" stroke-linejoin="round"/>`;
  });
  s += `<text x="${L}" y="${H-8}" font-size="10.5" fill="${COL.txt3}">${d.dates[0]}</text>`;
  s += `<text x="${W-R}" y="${H-8}" font-size="10.5" fill="${COL.txt3}" text-anchor="end">${d.dates[d.dates.length-1]}</text>`;
  let lx = L + 4, ly = H - 10;
  d.legend.forEach(it => {
    const c = {'@accent':COL.accent,'@blue':COL.blue,'@weak1':COL.weak1,'@weak2':COL.weak2}[it.c] || COL.txt3;
    s += `<line x1="${lx}" y1="${ly-4}" x2="${lx+12}" y2="${ly-4}" stroke="${c}" stroke-width="2.4"/>`;
    s += `<text x="${lx+16}" y="${ly}" font-size="11.5" fill="${COL.txt2}">${esc(it.n)} ${it.v>=0?'+':''}${(it.v*100).toFixed(1)}%</text>`;
    lx += 26 + it.n.length * 12.5 + 46;
  });
  s += `</svg>`;
  el.innerHTML = s;
}

/* ============ 四象限散點 ============ */
function scatterChart(el){
  if(!el || !P.scatter.length) return;
  const W = 1000, H = 380, L = 52, R = 16, T = 16, B = 34;
  const pw = W - L - R, ph = H - T - B;
  const cx = L + pw/2, cy = T + ph/2;
  const xmax = Math.max(...P.scatter.map(p => Math.abs(p.x))) * 1.3 || 1;
  const ymax = Math.max(...P.scatter.map(p => Math.abs(p.y))) * 1.25 || 1;
  const px = v => cx + v / xmax * (pw/2), py = v => cy - v / ymax * (ph/2);
  let s = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="資金流與超額四象限">`;
  s += `<line x1="${L}" y1="${cy}" x2="${W-R}" y2="${cy}" stroke="${COL.line}" stroke-width="1"/>`;
  s += `<line x1="${cx}" y1="${T}" x2="${cx}" y2="${H-B}" stroke="${COL.line}" stroke-width="1"/>`;
  const POS = COL.barPos || COL.accent, NEG = COL.barNeg || COL.down;
  const q = [[L+8, T+14, '漲＋流出　獲利了結', COL.txt3, 'start'],
             [W-R-8, T+14, '漲＋流入　資金追價', POS, 'end'],
             [L+8, H-B-10, '跌＋流出　撤離', NEG, 'start'],
             [W-R-8, H-B-10, '跌＋流入　越跌越買', COL.blue, 'end']];
  q.forEach(([x, y, t, c, a]) => s += `<text x="${x}" y="${y}" font-size="11.5" fill="${c}" opacity=".85" text-anchor="${a}">${t}</text>`);
  const boxes = [];
  P.scatter.slice().sort((a, b) => a.x - b.x || b.y - a.y).forEach(p => {
    const X = px(p.x), Y = py(p.y);
    s += `<circle cx="${X.toFixed(1)}" cy="${Y.toFixed(1)}" r="4.5" fill="${p.y>=0?POS:NEG}" opacity=".9"/>`;
    const tw = 12.5 * p.n.length + 6;
    let tx = X + 8, ty = Y - 4;
    for(let k = 0; k < 5; k++){
      if(!boxes.some(b => tx < b[0]+b[2] && tx+tw > b[0] && ty < b[1]+b[3] && ty+13 > b[1])) break;
      ty += 13.5;
    }
    boxes.push([tx, ty, tw, 13.5]);
    s += `<text x="${tx.toFixed(1)}" y="${(ty+10).toFixed(1)}" font-size="11" fill="${COL.txt2}">${esc(p.n)}</text>`;
  });
  s += `<text x="${cx}" y="${H-8}" font-size="11" fill="${COL.txt3}" text-anchor="middle">20 日淨申贖 / AUM（%）</text>`;
  s += `<text x="${L-10}" y="${T+10}" font-size="11" fill="${COL.txt3}" text-anchor="end">超額 %</text>`;
  s += `</svg>`;
  el.innerHTML = s;
}

/* ============ K 線彈窗 ============ */
let cdSym = null, cdBars = 250, cdHover = -1;
function candleOf(sym){
  const c = P.candles[sym]; if(!c) return null;
  const n = Math.min(cdBars, c.c.length);
  return {sym, d0: c.d0 + c.c.length - n,
          o: c.o.slice(-n), h: c.h.slice(-n), l: c.l.slice(-n), c: c.c.slice(-n),
          v: c.v.slice(-n), ma: c.ma.slice(-n)};
}
function drawCandle(){
  const box = $('cd-chart'), sym = cdSym; if(!box) return;
  const cd = candleOf(sym);
  if(!cd){ box.innerHTML = `<div class="sub">此標的沒有走勢資料</div>`; return; }
  const W = 920, H = 400, L = 54, R = 14, T = 14, BV = 62;
  const priceH = H - T - BV - 34, volTop = T + priceH + 16, volH = BV - 16;
  let hi = -Infinity, lo = Infinity;
  cd.h.forEach((v, i) => { hi = Math.max(hi, v); lo = Math.min(lo, cd.l[i]); });
  cd.ma.forEach(v => { if(v){ hi = Math.max(hi, v); lo = Math.min(lo, v); } });
  const pad = (hi - lo) * 0.06 || 1; hi += pad; lo -= pad;
  const n = cd.c.length, step = (W - L - R) / n;
  const bw = Math.max(1.2, Math.min(9, step * 0.62));
  const sx = i => L + step * (i + 0.5);
  const sy = v => T + priceH * (1 - (v - lo) / (hi - lo));
  const vmax = Math.max(...cd.v) || 1;
  const up = COL.candleUp || COL.accent, dn = COL.candleDown || COL.down;
  let s = `<svg viewBox="0 0 ${W} ${H}" class="chart" role="img" aria-label="價格走勢">`;
  [0, .25, .5, .75, 1].forEach(f => {
    const y = T + priceH * f;
    s += `<line x1="${L}" y1="${y.toFixed(1)}" x2="${W-R}" y2="${y.toFixed(1)}" stroke="${COL.soft}" stroke-width="1"/>`;
    s += `<text x="${L-6}" y="${(y+4).toFixed(1)}" font-size="10.5" text-anchor="end" fill="${COL.txt3}">${(hi-(hi-lo)*f).toFixed(2)}</text>`;
  });
  for(let i = 0; i < n; i++){
    const x = sx(i), o = cd.o[i], c = cd.c[i], h = cd.h[i], l = cd.l[i];
    const col = c >= o ? up : dn;
    s += `<line x1="${x.toFixed(1)}" y1="${sy(h).toFixed(1)}" x2="${x.toFixed(1)}" y2="${sy(l).toFixed(1)}" stroke="${col}" stroke-width="1"/>`;
    const yTop = sy(Math.max(o, c)), hgt = Math.max(1, Math.abs(sy(o) - sy(c)));
    s += `<rect x="${(x-bw/2).toFixed(1)}" y="${yTop.toFixed(1)}" width="${bw.toFixed(1)}" height="${hgt.toFixed(1)}" fill="${col}" opacity="${c>=o?0.95:0.8}"/>`;
    const vh = (cd.v[i] / vmax) * volH;
    s += `<rect x="${(x-bw/2).toFixed(1)}" y="${(volTop+volH-vh).toFixed(1)}" width="${bw.toFixed(1)}" height="${vh.toFixed(1)}" fill="${col}" opacity=".45"/>`;
  }
  let maPts = '', started = false;
  cd.ma.forEach((v, i) => {
    if(v === null || v === undefined) return;
    maPts += `${started ? 'L' : 'M'}${sx(i).toFixed(1)},${sy(v).toFixed(1)} `;
    started = true;
  });
  if(maPts) s += `<path d="${maPts}" fill="none" stroke="${COL.blue}" stroke-width="1.5" opacity=".95"/>`;
  s += `<line x1="${L}" y1="${volTop-6}" x2="${W-R}" y2="${volTop-6}" stroke="${COL.soft}" stroke-width="1"/>`;
  const tick = Math.max(1, Math.ceil(n / 7));
  for(let i = 0; i < n; i += tick){
    const dt = P.dates[cd.d0 + i]; if(!dt) continue;
    s += `<text x="${sx(i).toFixed(1)}" y="${H-8}" font-size="10.5" fill="${COL.txt3}" text-anchor="middle">${dt}</text>`;
  }
  if(cdHover >= 0 && cdHover < n){
    const x = sx(cdHover);
    s += `<line x1="${x.toFixed(1)}" y1="${T}" x2="${x.toFixed(1)}" y2="${volTop+volH}" stroke="${COL.txt3}" stroke-width="1" stroke-dasharray="3 3"/>`;
  }
  s += `</svg>`;
  box.innerHTML = s;
  const last = cd.c.length - 1;
  const chg = cd.c[last] / cd.c[0] - 1;
  const _th = document.documentElement.getAttribute('data-theme');
  const cdl = (_th === 'light' || _th === 'neon') ? '陽燭橘黃／陰燭黑'
    : (_th === 'gold' ? '陽燭琥珀／陰燭灰藍' : '陽燭琥珀／陰燭淺灰');
  $('cd-meta').textContent = `${n} 根日K · 區間 ${((chg>=0?'+':'')) + (chg*100).toFixed(1)}% · 藍線 MA200 · ${cdl}`;
  const idx = cdHover >= 0 && cdHover < n ? cdHover : last;
  const dt = P.dates[cd.d0 + idx] || '—';
  const pc = idx > 0 ? cd.c[idx] / cd.c[idx-1] - 1 : 0;
  $('cd-readout').innerHTML =
    `<span>${dt}</span>` +
    `<span>開 <b>${cd.o[idx].toFixed(2)}</b></span><span>高 <b>${cd.h[idx].toFixed(2)}</b></span>` +
    `<span>低 <b>${cd.l[idx].toFixed(2)}</b></span><span>收 <b>${cd.c[idx].toFixed(2)}</b></span>` +
    `<span class="${pc>=0?'up':'down'}">${(pc*100>=0?'+':'')}${(pc*100).toFixed(2)}%</span>` +
    `<span>量 <b>${(cd.v[idx]/1000).toFixed(2)}M</b></span>` +
    `<span>MA200 <b>${cd.ma[idx] ? cd.ma[idx].toFixed(2) : 'n/a'}</b></span>`;
}
function openCandle(sym){
  if(!P.candles[sym]) return;
  cdSym = sym; cdHover = -1;
  const nm = P.names[sym] || '';
  $('cd-name').textContent = nm ? `${sym} · ${nm}` : sym;
  $('cd-sector').textContent = P.sectorOf[sym] ? `板塊 ${P.sectorOf[sym]}` : '';
  $('candle').classList.add('show');
  document.querySelectorAll('tbody tr.active').forEach(t => t.classList.remove('active'));
  document.querySelectorAll(`tr[data-sym="${sym}"]`).forEach(t => t.classList.add('active'));
  drawCandle();
}
function closeCandle(){ $('candle').classList.remove('show'); cdSym = null; cdHover = -1; }

/* ============ 事件 ============ */
document.addEventListener('click', e => {
  const r = e.target.closest('tr[data-sym], .chip[data-sym]');
  if(r && r.dataset.sym){ e.preventDefault(); openCandle(r.dataset.sym); return; }
  if(e.target.classList && e.target.classList.contains('modal-mask')) closeCandle();
  const b = e.target.closest('.range-toggle button');
  if(b && b.closest('#candle')){ cdBars = parseInt(b.dataset.bars, 10);
    b.parentNode.querySelectorAll('button').forEach(x => x.classList.remove('active'));
    b.classList.add('active'); drawCandle(); }
});
document.addEventListener('keydown', e => { if(e.key === 'Escape') closeCandle(); });
const mask = $('candle');
if(mask){
  mask.addEventListener('mousemove', e => {
    if(!cdSym) return;
    const svg = $('cd-chart').querySelector('svg'); if(!svg) return;
    const box = svg.getBoundingClientRect();
    const W = 920, L = 54, R = 14;
    const rel = (e.clientX - box.left) / box.width * W;
    const cd = candleOf(cdSym); if(!cd) return;
    const n = cd.c.length, step = (W - L - R) / n;
    let i = Math.round((rel - L) / step - 0.5);
    i = Math.max(0, Math.min(n - 1, i));
    if(i !== cdHover){ cdHover = i; drawCandle(); }
  });
  mask.addEventListener('mouseleave', () => { if(cdSym){ cdHover = -1; drawCandle(); } });
}

/* ============ 主題切換（下拉選單） ============ */
const THEME_ORDER = ['dark', 'gold', 'neon', 'light'];
const THEME_LABEL = {dark:'☾ 黑夜', gold:'✦ 暗金', neon:'⚡ 霓虹', light:'☀ 白日'};
function applyTheme(t){
  if(THEME_ORDER.indexOf(t) < 0) t = 'dark';
  document.documentElement.setAttribute('data-theme', t);
  try{ localStorage.setItem('sr-theme', t); }catch(e){}
  const sel = $('theme-sel');
  if(sel && sel.value !== t) sel.value = t;
  const btn = $('theme-btn');
  if(btn) btn.textContent = THEME_LABEL[t];
  const cols = (t === 'light' || t === 'neon') ? '綠色為正、紅色為負'
    : (t === 'gold' ? '琥珀金為正、灰藍為負' : '琥珀為正、淺灰為負');
  document.querySelectorAll('[data-legend-cols]').forEach(el => { el.textContent = cols; });
  readCols(); renderCharts();
}
function renderCharts(){
  hbar($('chart-hbar'), P.hbar);
  hbar($('chart-hbar60'), P.hbar60 || []);
  hbar($('chart-theme'), P.themeBar || []);
  pathsChart($('chart-paths'));
  scatterChart($('chart-scatter'));
  if(cdSym) drawCandle();
}
let THEME = 'dark';
try{ THEME = localStorage.getItem('sr-theme') || 'dark'; }catch(e){}
/* 網址帶 ?theme=neon 可強制指定（給 Discord／外部連結、或主頁跳轉用），並寫回 localStorage */
try{
  const _q = new URLSearchParams(location.search).get('theme');
  if(_q && THEME_ORDER.indexOf(_q) >= 0) THEME = _q;
}catch(e){}
readCols();
applyTheme(THEME);
/* 同一網域下跨分頁同步：在分頁 A 切主題，已開著的分頁 B 會即時跟上（storage 事件只在其他分頁觸發） */
window.addEventListener('storage', e => {
  if(e.key === 'sr-theme' && e.newValue && THEME_ORDER.indexOf(e.newValue) >= 0) applyTheme(e.newValue);
});
/* 被入口主頁以 iframe 內嵌時，由主頁 postMessage 切換主題（跨來源只能用這個方式） */
const HUB_ORIGINS = ['https://hub.geminix.ccwu.cc', 'https://ogtyik.github.io', location.origin];
window.addEventListener('message', e => {
  if(HUB_ORIGINS.indexOf(e.origin) < 0) return;
  const d = e.data;
  const t = (typeof d === 'string') ? d : (d && (d.theme || d.value));
  if(!t || THEME_ORDER.indexOf(t) < 0) return;
  if(document.documentElement.getAttribute('data-theme') !== t) applyTheme(t);
});
const dm = location.hash.match(/#sym=([A-Za-z.\-]+)/);
if(dm) openCandle(dm[1].toUpperCase());
const _tsel = $('theme-sel');
if(_tsel){ _tsel.addEventListener('change', e => applyTheme(e.target.value)); }
const _tbtn = $('theme-btn');
if(_tbtn){ _tbtn.addEventListener('click', () => {
  const cur = document.documentElement.getAttribute('data-theme') || 'dark';
  applyTheme(THEME_ORDER[(THEME_ORDER.indexOf(cur) + 1) % THEME_ORDER.length]);
}); }
renderCharts();

/* ============ 板塊明細（核心／主題） ============ */
function fmtRel(v){ return (v === null || v === undefined) ? 'n/a' : (v >= 0 ? '+' : '') + (v * 100).toFixed(1) + '%'; }
function clsOf(v){ return (v === null || v === undefined) ? 'mut' : (v > 0 ? 'up' : (v < 0 ? 'down' : 'mut')); }
function chipShort(s){
  const m = {'轉強': 'pos', '輪入': 'pos', '鈍化': 'neg', '轉弱': 'neg'};
  return `<span class="chip ${m[s] || ''}">${esc(s)}</span>`;
}
function boardTable(key, rows){
  const tb = $('tbl-' + key); if(!tb) return;
  tb.innerHTML = (rows || []).map(r => `<tr data-sym="${r.t}">
      <td class="name">${esc(r.n)}<span class="mut" style="font-size:12px;margin-left:6px">${esc(r.t)}</span></td>
      <td class="${clsOf(r.day)}">${fmtRel(r.day)}</td>
      <td class="${clsOf(r.rel5)}">${fmtRel(r.rel5)}</td>
      <td class="${clsOf(r.rel20)}">${fmtRel(r.rel20)}</td>
      <td>${chipShort(r.short)}</td>
      <td class="mut">${esc(r.act)}</td></tr>`).join('');
  const c = $('cnt-' + key); if(c) c.textContent = `（${(rows || []).length}）`;
}
boardTable('core', P.coreRows);
boardTable('theme', P.themeRows);

/* ============ 動能表：類別 + 板塊篩選 ============ */
let momCat = 'cat1';
function renderMom(){
  const body = $('mom-body'); if(!body) return;
  const d = P.mom || {};
  const cat = ((d.cats || {})[momCat]) || [];
  const f = ($('mom-sector') || {}).value || '';
  const rows = f ? cat.filter(r => r.sector === f) : cat;
  body.innerHTML = rows.length ? rows.map((r, i) => `<tr data-sym="${r.ticker}">
      <td class="mut">${i + 1}</td>
      <td class="name">${esc(r.ticker)}</td>
      <td class="left">${esc(String(r.name || '').slice(0, 26))}</td>
      <td class="mut">${esc(r.sector || '')}</td>
      <td>${r.score_rank != null ? r.score_rank.toFixed(1) : 'n/a'}</td>
      <td class="mut">${r.rank20 != null ? r.rank20 : ''}</td>
      <td class="mut">${r.rank60 != null ? r.rank60 : ''}</td>
      <td class="mut">${r.rank120 != null ? r.rank120 : ''}</td>
      <td class="${clsOf(r.dist200_pct)}">${r.dist200_pct == null ? 'n/a' : (r.dist200_pct >= 0 ? '+' : '') + r.dist200_pct.toFixed(1) + '%'}</td>
      <td class="mut">${r.vol_ratio == null ? 'n/a' : r.vol_ratio.toFixed(2)}</td></tr>`).join('')
    : `<tr><td colspan="10" class="mut" style="text-align:center;padding:18px">此類別目前沒有符合條件的標的</td></tr>`;
}
(function initMom(){
  const d = P.mom; if(!d || !$('mom-body')) return;
  Object.keys(d.counts || {}).forEach(k => {
    const b = document.querySelector(`b[data-count="${k}"]`);
    if(b) b.textContent = `(${d.counts[k]})`;
  });
  const sel2 = $('mom-sector');
  const themeNames = (P.themeRows || []).map(r => r.n);
  const rest = (d.labels || []).filter(x => themeNames.indexOf(x) < 0).sort();
  if(sel2) sel2.innerHTML = '<option value="">全部</option>' +
    themeNames.concat(rest).map(n => `<option value="${esc(n)}">${esc(n)}</option>`).join('');
  if(sel2) sel2.addEventListener('change', renderMom);
  ['chart-hbar', 'chart-hbar60', 'chart-theme'].forEach(id => {
    const box = $(id); if(!box) return;
    box.addEventListener('click', ev => {
      const g = ev.target.closest('[data-sym]');
      const sym = g && g.getAttribute('data-sym');
      if(sym && P.candles[sym]) openCandle(sym);
    });
  });
  document.querySelectorAll('#mom-tabs button').forEach(b => b.addEventListener('click', () => {
    momCat = b.dataset.cat;
    document.querySelectorAll('#mom-tabs button').forEach(x => x.classList.toggle('active', x === b));
    renderMom();
  }));
  renderMom();
})();
"""
