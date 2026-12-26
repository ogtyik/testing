# -*- coding: utf-8 -*-
"""
報告樣式與前端腳本。

視覺沿用板塊輪動報告那套「深色專業終端風」：深底、琥珀強調、淺灰陰燭；
四套主題（黑夜／暗金／霓虹／白日）共用同一組 CSS 變數，圖表顏色全部從變數讀，
所以切主題時 SVG 會跟著重繪。圖表一律原生 SVG，不依賴任何 CDN。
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
html[data-theme="gold"] body{background:radial-gradient(820px 380px at 96% -8%,rgba(227,179,65,.16),transparent 62%),
  radial-gradient(700px 420px at 4% 108%,rgba(111,168,255,.10),transparent 66%),var(--bg)}
html[data-theme="gold"] h1{text-shadow:0 0 30px rgba(227,179,65,.20)}
html[data-theme="gold"] .seal{border-color:rgba(227,179,65,.45);color:#F3D688;
  background:radial-gradient(circle at 30% 20%,rgba(227,179,65,.16),transparent 70%);
  box-shadow:0 0 22px rgba(227,179,65,.18),inset 0 0 16px rgba(227,179,65,.10)}
html[data-theme="gold"] .panel,html[data-theme="gold"] .summary-card,
html[data-theme="gold"] .candle-card{
  border-color:rgba(227,179,65,.13);
  background:linear-gradient(180deg,rgba(227,179,65,.055),transparent 46%),var(--card)}
html[data-theme="neon"]{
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
html[data-theme="neon"] .panel,html[data-theme="neon"] .summary-card,
html[data-theme="neon"] .candle-card{border:2px solid #12141A;border-radius:14px;
  box-shadow:5px 5px 0 #12141A}
html[data-theme="neon"] th{border-bottom:2px solid #12141A}
html[data-theme="neon"] .tab{border:2px solid #12141A;border-radius:10px;color:#454B57;background:#fff}
html[data-theme="neon"] .tab.on{background:#12141A;color:#E6FF3D;box-shadow:3px 3px 0 #00D1C1}

.theme-pick{display:inline-flex;align-items:center;gap:6px}
.theme-pick select{appearance:none;-webkit-appearance:none;min-width:118px;font:inherit;font-size:13px;
  line-height:1.2;padding:7px 32px 7px 12px;cursor:pointer;background-color:var(--card);color:var(--txt);
  border:1px solid var(--line);border-radius:6px;
  background-image:linear-gradient(45deg,transparent 50%,var(--txt-2) 50%),
                   linear-gradient(135deg,var(--txt-2) 50%,transparent 50%);
  background-position:calc(100% - 17px) 53%,calc(100% - 12px) 53%;
  background-size:5px 5px,5px 5px;background-repeat:no-repeat}
.theme-pick select:hover{border-color:var(--accent)}
.theme-pick select option{background:var(--card);color:var(--txt)}

*{box-sizing:border-box;margin:0;padding:0}
html{scroll-behavior:smooth}
body{background:var(--bg);color:var(--txt);
  font-family:"Segoe UI","Microsoft JhengHei","PingFang SC","Noto Sans TC",sans-serif;
  font-size:15px;line-height:1.7;font-variant-numeric:tabular-nums;transition:background .2s,color .2s}
html[data-theme="dark"] body{background-image:radial-gradient(ellipse 900px 340px at 50% -80px,rgba(227,179,65,.06),transparent 70%)}
.wrap{max-width:1180px;margin:0 auto;padding:0 16px 40px}
a{color:var(--accent);text-decoration:none}
a:hover{text-decoration:underline}
:focus-visible{outline:2px solid var(--accent);outline-offset:2px}

header{padding:34px 0 6px}
.head-row{display:flex;align-items:flex-start;gap:16px;flex-wrap:wrap}
.title-block{min-width:0;flex:1 1 320px}
h1{font-size:28px;font-weight:700;letter-spacing:.08em;line-height:1.3;display:flex;align-items:center;
  gap:12px;flex-wrap:wrap}
.subtitle{color:var(--txt-2);font-size:14px;margin-top:6px}
.subtitle b{color:var(--txt);font-weight:600}
.seal{width:52px;height:52px;flex:0 0 auto;border-radius:8px;border:2px solid var(--accent);
  color:var(--accent);display:flex;align-items:center;justify-content:center;
  writing-mode:vertical-rl;letter-spacing:3px;font-size:19px;font-weight:700;line-height:1.1;
  box-shadow:0 0 14px rgba(227,179,65,.18)}
.report-nav{display:inline-flex;gap:6px;margin-left:8px;vertical-align:middle}
.report-nav a{font-size:12.5px;padding:2px 11px;border:1px solid var(--line);border-radius:999px;
  color:var(--txt-2);background:var(--card-2)}
.report-nav a.on{color:#000;background:var(--accent);border-color:var(--accent);font-weight:600}
.mode-badge{display:inline-block;margin-top:10px;padding:3px 12px;border:1px solid var(--accent-dim);
  color:var(--accent);border-radius:4px;font-size:13px;letter-spacing:.2em;background:rgba(227,179,65,.07)}
.head-rule{height:1px;margin-top:18px;
  background:linear-gradient(90deg,var(--accent) 0,var(--accent) 90px,var(--line) 90px,var(--line) 100%)}

/* ===== 分頁 ===== */
.tabbar{display:flex;gap:8px;flex-wrap:wrap;margin:22px 0 6px;border-bottom:1px solid var(--line-soft);
  padding-bottom:10px}
.tab{border:1px solid var(--line);background:var(--card-2);color:var(--txt-2);border-radius:999px;
  padding:6px 18px;font:inherit;font-size:13.5px;cursor:pointer;transition:all .15s}
.tab:hover{color:var(--txt);border-color:var(--txt-3)}
.tab.on{background:var(--accent);border-color:var(--accent);color:#000;font-weight:700}
.pane{display:none;animation:fade .18s ease}
.pane.on{display:block}
@keyframes fade{from{opacity:0}to{opacity:1}}

/* ===== 區塊 ===== */
section{margin:26px 0}
.sec-head{display:flex;align-items:baseline;gap:12px;border-bottom:1px solid var(--line-soft);
  padding-bottom:8px;margin-bottom:16px;flex-wrap:wrap}
.sec-head h2{font-size:19px;font-weight:700;letter-spacing:.06em;display:flex;align-items:center}
.sec-head h2::before{content:"";width:6px;height:17px;background:var(--accent);border-radius:1px;
  margin-right:10px;flex:0 0 auto}
.sec-head .note{color:var(--txt-3);font-size:13px}
h3{font-size:15px;font-weight:700;margin:16px 0 8px;letter-spacing:.03em}

/* ===== 卡片 ===== */
.panel{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:14px}
.summary-card{border:1px solid var(--line);background:var(--card);padding:16px 18px;border-radius:8px}
.summary-card .headline{font-size:15px;line-height:1.9;color:var(--txt-2)}
.summary-card .headline b{color:var(--txt)}
.stat-row{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
.stat{border:1px solid var(--line-soft);background:var(--card-2);padding:8px 14px;border-radius:6px;min-width:120px}
.stat .k{font-size:12px;color:var(--txt-3);letter-spacing:.08em}
.stat .v{font-size:18px;font-weight:700;margin-top:2px}
.stat .v.up{color:var(--up)} .stat .v.down{color:var(--down)}
.stat .n{font-size:11.5px;color:var(--txt-3);margin-top:1px}

/* ===== K 線卡 ===== */
.candle-card{border:1px solid var(--line);background:var(--card);border-radius:8px;padding:12px 12px 8px;
  min-width:0;display:flex;flex-direction:column}
.cd-head{display:flex;align-items:baseline;gap:10px;flex-wrap:wrap}
.cd-head b{font-size:15px;letter-spacing:.03em}
.cd-head .sym{color:var(--txt-3);font-size:12px}
.cd-head .px{margin-left:auto;font-size:17px;font-weight:700}
.cd-sub{color:var(--txt-3);font-size:12.5px;margin-top:2px;display:flex;gap:10px;flex-wrap:wrap}
.cd-host{position:relative;margin-top:6px;flex:1 1 auto;display:flex;align-items:center}
.cd-readout{display:flex;gap:10px;flex-wrap:wrap;font-size:11.5px;color:var(--txt-2);
  border-top:1px solid var(--line-soft);padding-top:6px;margin-top:6px;min-height:22px}
.cd-readout b{color:var(--txt)}
.cd-tip{position:absolute;pointer-events:none;background:var(--card-2);border:1px solid var(--line);
  border-radius:6px;padding:6px 10px;font-size:12px;color:var(--txt-2);line-height:1.6;
  box-shadow:var(--shadow);opacity:0;transition:opacity .1s;white-space:nowrap;z-index:5}
.cd-tip b{color:var(--txt)}
.up{color:var(--up)} .down{color:var(--down)} .mut{color:var(--txt-3)}

/* ===== 寬度解讀 ===== */
.read-card{background:var(--card);border:1px solid var(--line);border-left:3px solid var(--accent);
  border-radius:8px;padding:14px 18px 12px;margin:0 0 18px}
.read-card.pos{border-left-color:var(--up)}
.read-card.up{border-left-color:var(--blue)}
.read-card.down{border-left-color:var(--weak1)}
.read-card.neg{border-left-color:#E5534B}
.rc-head{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}
.rc-tag{font-size:11px;letter-spacing:.14em;font-weight:700;color:var(--accent)}
.read-card.pos .rc-tag{color:var(--up)}
.read-card.up .rc-tag{color:var(--blue)}
.read-card.neg .rc-tag{color:#E5534B}
.rc-verdict{font-size:14.5px;line-height:1.65;color:var(--txt);flex:1 1 460px}
.rc-list{margin:8px 0 0;padding-left:18px;color:var(--txt-2);font-size:12.8px;line-height:1.8}
.rc-line{margin-top:9px;padding-top:8px;border-top:1px dashed var(--line);
  font-size:12.5px;line-height:1.65;color:var(--txt-2)}

/* ===== K 線彈窗 ===== */
tr.rowk{cursor:pointer}
tr.rowk:hover td{background:var(--card-2)}
.modal{position:fixed;inset:0;z-index:90;display:none;align-items:center;justify-content:center;
  padding:24px;background:rgba(1,4,9,.76)}
.modal.on{display:flex}
.modal-box{width:min(1180px,100%);max-height:90vh;overflow:auto;background:var(--card);
  border:1px solid var(--line);border-radius:12px;padding:16px 20px 12px;box-shadow:var(--shadow)}
.modal-head{display:flex;align-items:baseline;gap:10px;margin-bottom:8px}
.modal-head b{font-size:16px;color:var(--txt)}
.modal-head .mut{font-size:12px;color:var(--txt-3)}
.modal-x{margin-left:auto;background:none;border:1px solid var(--line);color:var(--txt-2);
  border-radius:6px;padding:3px 10px;cursor:pointer;font-size:13px}
.modal-x:hover{color:var(--txt);border-color:var(--accent-dim)}
body.lock{overflow:hidden}

/* ===== 表格 ===== */
.tbl-scroll{overflow-x:auto}
table{width:100%;border-collapse:collapse;font-size:13px}
th{font-size:12px;color:var(--txt-3);font-weight:600;text-align:right;letter-spacing:.05em;
  padding:8px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
th:first-child,td:first-child{text-align:left}
td{padding:7px 8px;border-bottom:1px solid var(--line-soft);text-align:right;white-space:nowrap}
td.name{max-width:200px;overflow:hidden;text-overflow:ellipsis}
td.sec{max-width:104px;overflow:hidden;text-overflow:ellipsis}
tbody tr:hover{background:var(--card-2)}
td.name{font-weight:600;color:var(--txt);text-align:left}
.chip{display:inline-block;padding:1px 9px;border-radius:4px;font-size:12px;line-height:1.6;
  border:1px solid var(--line);background:var(--card-2);color:var(--txt-2)}
.chip.pos{background:rgba(227,179,65,.12);border-color:var(--accent-dim);color:var(--accent)}

.note{border:1px solid var(--line);border-left:3px solid var(--blue);border-radius:6px;
  padding:12px 14px;margin:12px 0;font-size:13.5px;color:var(--txt-2);background:var(--card)}
.note b{color:var(--txt)}
.warn{border:1px solid var(--line);border-left:3px solid var(--accent);border-radius:6px;
  padding:12px 14px;margin:12px 0;font-size:13.5px;color:var(--txt-2);background:var(--card)}
.warn ul{margin:6px 0 0 18px}
.sub{color:var(--txt-3);font-size:12.5px;margin-top:8px;line-height:1.7}
.chart{width:100%;display:block}
.grid-2{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.grid-3{display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:14px}
@media(max-width:900px){.grid-2{grid-template-columns:1fr}}
.legend{display:flex;gap:16px;flex-wrap:wrap;font-size:12.5px;color:var(--txt-2);margin-top:6px}
.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;
  vertical-align:middle}

/* ===== 信用面板：區間下拉 + 序列開關 ===== */
.cp-controls{display:flex;gap:16px;flex-wrap:wrap;align-items:center;margin-bottom:10px}
.cp-checks{display:inline-flex;gap:14px;flex-wrap:wrap}
.cp-toggle{display:inline-flex;align-items:center;gap:6px;cursor:pointer;font-size:13px;color:var(--txt-2)}
.cp-toggle input{accent-color:var(--accent)}
.cp-toggle i{display:inline-block;width:14px;height:3px;border-radius:2px}
.cp-window{appearance:none;-webkit-appearance:none;font:inherit;font-size:13px;line-height:1.2;
  padding:6px 30px 6px 12px;cursor:pointer;background-color:var(--card);color:var(--txt);
  border:1px solid var(--line);border-radius:6px;
  background-image:linear-gradient(45deg,transparent 50%,var(--txt-2) 50%),
  linear-gradient(135deg,var(--txt-2) 50%,transparent 50%);
  background-position:calc(100% - 17px) 53%,calc(100% - 12px) 53%;
  background-size:5px 5px,5px 5px;background-repeat:no-repeat}
.cp-window:hover{border-color:var(--accent)}
.cp-window option{background:var(--card);color:var(--txt)}
footer{margin:44px 0 30px;padding-top:16px;border-top:1px solid var(--line-soft);
  color:var(--txt-3);font-size:13px;line-height:1.9}
.kv{display:flex;gap:8px;flex-wrap:wrap;font-size:13px;color:var(--txt-2)}
.kv span{background:var(--card-2);border:1px solid var(--line-soft);border-radius:5px;padding:3px 10px}
.kv b{color:var(--txt)}
.tab-link{border:1px solid var(--accent-dim);background:transparent;color:var(--accent);
  border-radius:6px;padding:5px 13px;font:inherit;font-size:13px;cursor:pointer}
.tab-link:hover{background:rgba(227,179,65,.10)}
html[data-theme="light"] .tab-link:hover{background:rgba(235,104,52,.08)}
@media (min-width:768px){h1{font-size:31px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}html{scroll-behavior:auto}}
"""

JS = r"""
const P = JSON.parse(document.getElementById('payload').textContent);
const $ = s => document.querySelector(s);
const $$ = s => Array.from(document.querySelectorAll(s));
const esc = s => String(s == null ? '' : s).replace(/[&<>"]/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const NULL = v => v === null || v === undefined;
const f1 = v => NULL(v) ? 'n/a' : Number(v).toFixed(1);
const f2 = v => NULL(v) ? 'n/a' : Number(v).toFixed(2);
const pct = (v, d) => NULL(v) ? 'n/a' : (v >= 0 ? '+' : '') + Number(v).toFixed(d == null ? 1 : d) + '%';

let COL = {};
function readCols(){
  const cs = getComputedStyle(document.documentElement);
  const g = n => cs.getPropertyValue(n).trim();
  COL = {bg:g('--bg'), card:g('--card'), card2:g('--card-2'), line:g('--line'), soft:g('--line-soft'),
         txt:g('--txt'), txt2:g('--txt-2'), txt3:g('--txt-3'), accent:g('--accent'),
         down:g('--down'), blue:g('--blue'), cUp:g('--candle-up'), cDown:g('--candle-down'),
         pos:g('--bar-pos'), neg:g('--bar-neg'), weak1:g('--weak1')};
}

/* ============ 分頁 ============ */
$$('.tab').forEach(btn => btn.addEventListener('click', () => {
  $$('.tab').forEach(b => b.classList.toggle('on', b === btn));
  $$('.pane').forEach(p => p.classList.toggle('on', p.id === 'pane-' + btn.dataset.tab));
  try { history.replaceState(null, '', '#' + btn.dataset.tab); } catch (e) {}
  window.scrollTo({top: 0, behavior: 'smooth'});
}));
$$('[data-goto]').forEach(el => el.addEventListener('click', () => {
  const t = document.querySelector('.tab[data-tab="' + el.dataset.goto + '"]');
  if (t) t.click();
}));

/* ============ 陰陽燭 ============ */
function drawCandle(host){
  const mkey = host.dataset.market, sym = host.dataset.sym;
  const m = P[mkey]; if (!m) return;
  const cd = (m.candles || {})[sym]; if (!cd || !cd.c.length) return;
  const n = Math.min(300, cd.c.length);
  const d = cd.d.slice(-n), o = cd.o.slice(-n), h = cd.h.slice(-n),
        l = cd.l.slice(-n), c = cd.c.slice(-n), v = cd.v.slice(-n), ma = cd.ma.slice(-n);
  const W = 1000, H = 300, L = 52, R = 14, T = 12, B = 22, BV = 46;
  const ph = H - T - B - BV - 8, volTop = H - B - BV;
  let hi = -Infinity, lo = Infinity;
  for (let i = 0; i < n; i++) { hi = Math.max(hi, h[i]); lo = Math.min(lo, l[i]); }
  ma.forEach(x => { if (!NULL(x)) { hi = Math.max(hi, x); lo = Math.min(lo, x); } });
  const pad = (hi - lo) * 0.07 || 1; hi += pad; lo -= pad;
  const step = (W - L - R) / n, bw = Math.max(1.1, Math.min(9, step * 0.62));
  const sx = i => L + step * (i + 0.5), sy = x => T + ph * (1 - (x - lo) / (hi - lo));
  const vmax = Math.max.apply(null, v) || 1;
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  [0, .25, .5, .75, 1].forEach(f => {
    const y = T + ph * f;
    s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
         '" stroke="' + COL.soft + '"/>';
    s += '<text x="' + (L - 6) + '" y="' + (y + 4).toFixed(1) + '" font-size="10.5" text-anchor="end" fill="' +
         COL.txt3 + '">' + (hi - (hi - lo) * f).toFixed(2) + '</text>';
  });
  for (let i = 0; i < n; i++) {
    const x = sx(i), col = c[i] >= o[i] ? (COL.cUp || COL.accent) : (COL.cDown || COL.down);
    s += '<line x1="' + x.toFixed(1) + '" y1="' + sy(h[i]).toFixed(1) + '" x2="' + x.toFixed(1) +
         '" y2="' + sy(l[i]).toFixed(1) + '" stroke="' + col + '"/>';
    const yt = sy(Math.max(o[i], c[i])), hg = Math.max(1, Math.abs(sy(o[i]) - sy(c[i])));
    s += '<rect x="' + (x - bw / 2).toFixed(1) + '" y="' + yt.toFixed(1) + '" width="' + bw.toFixed(1) +
         '" height="' + hg.toFixed(1) + '" fill="' + col + '" opacity="' + (c[i] >= o[i] ? .95 : .8) + '"/>';
    const vh = v[i] / vmax * (BV - 10);
    s += '<rect x="' + (x - bw / 2).toFixed(1) + '" y="' + (volTop + BV - 4 - vh).toFixed(1) +
         '" width="' + bw.toFixed(1) + '" height="' + vh.toFixed(1) + '" fill="' + col + '" opacity=".35"/>';
  }
  let pts = '', started = false;
  ma.forEach((x, i) => {
    if (NULL(x)) return;
    pts += (started ? 'L' : 'M') + sx(i).toFixed(1) + ',' + sy(x).toFixed(1) + ' ';
    started = true;
  });
  if (pts) s += '<path d="' + pts + '" fill="none" stroke="' + COL.blue + '" stroke-width="1.5" opacity=".95"/>';
  s += '<line x1="' + L + '" y1="' + (volTop - 2) + '" x2="' + (W - R) + '" y2="' + (volTop - 2) +
       '" stroke="' + COL.soft + '"/>';
  const tick = Math.max(1, Math.ceil(n / 7));
  for (let i = 0; i < n; i += tick) {
    s += '<text x="' + sx(i).toFixed(1) + '" y="' + (H - 6) + '" font-size="10.5" text-anchor="middle" fill="' +
         COL.txt3 + '">' + esc(d[i].slice(2)) + '</text>';
  }
  s += '<line class="cross" x1="0" y1="' + T + '" x2="0" y2="' + (volTop + BV) + '" stroke="' + COL.txt3 +
       '" stroke-dasharray="3 3" opacity="0"/>';
  s += '</svg><div class="cd-tip"></div>';
  host.innerHTML = s;

  const svg = host.querySelector('svg'), tip = host.querySelector('.cd-tip'),
        cross = host.querySelector('.cross'),
        readout = host.parentElement.querySelector('.cd-readout');
  const last = n - 1;
  if (readout) {
    const ch0 = last > 0 ? (c[last] / c[last - 1] - 1) * 100 : 0;
    readout.innerHTML = '<span>' + esc(d[last]) + '</span>' +
      '<span>收 <b>' + f2(c[last]) + '</b></span>' +
      '<span class="' + (ch0 >= 0 ? 'up' : 'down') + '">' + pct(ch0, 2) + '</span>' +
      '<span>MA' + cd.ma_n + ' <b>' + f2(ma[last]) + '</b></span>' +
      '<span>量 <b>' + (v.some(x => x > 0)
        ? (v[last] / 1e6).toFixed(2) + 'M' : '—') + '</b></span>';
  }
  svg.addEventListener('mousemove', e => {
    const box = svg.getBoundingClientRect();
    const rel = (e.clientX - box.left) / box.width * W;
    let i = Math.round((rel - L) / step - 0.5);
    i = Math.max(0, Math.min(n - 1, i));
    const x = sx(i);
    cross.setAttribute('x1', x.toFixed(1)); cross.setAttribute('x2', x.toFixed(1));
    cross.setAttribute('opacity', '0.8');
    tip.style.opacity = '1';
    tip.innerHTML = '<b>' + esc(d[i]) + '</b><br>開 ' + f2(o[i]) + '　高 ' + f2(h[i]) +
      '<br>低 ' + f2(l[i]) + '　收 ' + f2(c[i]) +
      '<br>MA' + cd.ma_n + ' ' + f2(ma[i]);
    const left = Math.min(Math.max(e.clientX - box.left + 14, 8), box.width - 150);
    tip.style.left = left + 'px'; tip.style.top = '8px';
    if (readout) {
      const ch = i > 0 ? (c[i] / c[i - 1] - 1) * 100 : 0;
      readout.innerHTML = '<span>' + esc(d[i]) + '</span>' +
        '<span>開 <b>' + f2(o[i]) + '</b></span><span>高 <b>' + f2(h[i]) + '</b></span>' +
        '<span>低 <b>' + f2(l[i]) + '</b></span><span>收 <b>' + f2(c[i]) + '</b></span>' +
        '<span class="' + (ch >= 0 ? 'up' : 'down') + '">' + pct(ch, 2) + '</span>' +
        '<span>MA' + cd.ma_n + ' <b>' + f2(ma[i]) + '</b></span>';
    }
  });
  svg.addEventListener('mouseleave', () => {
    tip.style.opacity = '0'; cross.setAttribute('opacity', '0');
  });
}

/* ============ 折線圖 ============ */
function lineChart(host, dates, series, opt){
  opt = opt || {};
  if (!host || !dates || !dates.length) return;
  const W = 1000, H = opt.h || 230, L = 48, R = 16, T = 14, B = 26;
  const pw = W - L - R, ph = H - T - B;
  let lo = Infinity, hi = -Infinity;
  series.forEach(sr => sr.values.forEach(v => { if (!NULL(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } }));
  if (!isFinite(lo)) return;
  if (opt.yMin != null) lo = opt.yMin;
  if (opt.yMax != null) hi = opt.yMax;
  if (opt.zero && lo > 0) lo = 0;
  const pad = (hi - lo) * 0.08 || 1;
  if (opt.yMin == null) lo -= pad;
  if (opt.yMax == null) hi += pad;
  const n = dates.length;
  const sx = i => L + pw * i / Math.max(1, n - 1);
  const sy = v => T + ph * (1 - (v - lo) / (hi - lo));
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  [0, .25, .5, .75, 1].forEach(f => {
    const v = lo + (hi - lo) * f, y = sy(v);
    s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
         '" stroke="' + COL.soft + '"/>';
    s += '<text x="' + (L - 6) + '" y="' + (y + 4).toFixed(1) + '" font-size="10.5" text-anchor="end" fill="' +
         COL.txt3 + '">' + (opt.fmt ? opt.fmt(v) : v.toFixed(0)) + '</text>';
  });
  (opt.bands || []).forEach(b => {
    const y = sy(b.v);
    s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
         '" stroke="' + (b.color || COL.txt3) + '" stroke-width="' + (b.width || 1) +
         '" stroke-dasharray="' + (b.dash || '4 3') + '" opacity="' + (b.opacity != null ? b.opacity : .55) + '"/>';
    if (b.label) {
      s += '<text x="' + (W - R) + '" y="' + (y - 4).toFixed(1) + '" font-size="10.5" text-anchor="end" fill="' +
           (b.color || COL.txt3) + '">' + b.label + '</text>';
    }
  });
  const bandAt0 = (opt.bands || []).some(b => Math.abs((+b.v) || 0) < 1e-9);
  if (lo < 0 && hi > 0 && !bandAt0) {
    s += '<line x1="' + L + '" y1="' + sy(0).toFixed(1) + '" x2="' + (W - R) + '" y2="' + sy(0).toFixed(1) +
         '" stroke="' + COL.line + '"/>';
  }
  series.forEach(sr => {
    let d = '', pen = false;
    sr.values.forEach((v, i) => {
      if (NULL(v)) { pen = false; return; }
      d += (pen ? 'L' : 'M') + sx(i).toFixed(1) + ',' + sy(v).toFixed(1) + ' ';
      pen = true;
    });
    s += '<path d="' + d + '" fill="none" stroke="' + (sr.color || COL.accent) + '" stroke-width="' +
         (sr.width || 1.9) + '" opacity="' + (sr.opacity || 1) + '" stroke-linejoin="round"/>';
    const li = sr.values.reduce((acc, v, i) => NULL(v) ? acc : i, -1);
    if (li >= 0) s += '<circle cx="' + sx(li).toFixed(1) + '" cy="' + sy(sr.values[li]).toFixed(1) +
      '" r="3" fill="' + (sr.color || COL.accent) + '"/>';
  });
  s += '<text x="' + L + '" y="' + (H - 6) + '" font-size="10.5" fill="' + COL.txt3 + '">' + esc(dates[0]) + '</text>';
  s += '<text x="' + (W - R) + '" y="' + (H - 6) + '" font-size="10.5" text-anchor="end" fill="' + COL.txt3 +
       '">' + esc(dates[n - 1]) + '</text>';
  s += '</svg>';
  host.innerHTML = s;
}

/* ============ 漲跌家數佔比：上漲 ÷ (上漲＋下跌)，0–100%，50% 為中軸 ============ */
/* 50% ＝ 漲跌家數持平；80% / 20% 兩條彩色虛線為強弱分界。 */
function advChart(host, dates, adv, dec){
  if (!host || !dates || !dates.length) return;
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
  const W = 1000, H = 210, L = 52, R = 62, T = 14, B = 26;
  const pw = W - L - R, ph = H - T - B;
  const n = dates.length;
  const r = [];
  for (let i = 0; i < n; i++) {
    const a = +adv[i] || 0, d = +dec[i] || 0;
    r.push(a + d > 0 ? a / (a + d) * 100 : null);
  }
  const sx = i => L + pw * i / Math.max(1, n - 1);
  const sy = v => T + ph * (1 - v / 100);          // 固定 0–100%
  const colAt = v => (v >= 50 ? (COL.pos || COL.accent) : (COL.neg || COL.down));
  const y50 = sy(50);
  const UP = COL.pos || COL.accent, DN = COL.neg || COL.down;

  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  [0, 20, 40, 60, 80, 100].forEach(v => {
    const y = sy(v);
    if (v !== 20 && v !== 50 && v !== 80) {        // 20/50/80 由下面的虛線負責
      s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
           '" stroke="' + COL.soft + '"/>';
    }
    s += '<text x="' + (L - 8) + '" y="' + (y + 4).toFixed(1) + '" font-size="10.5" text-anchor="end" fill="' +
         COL.txt3 + '">' + v + '%</text>';
  });

  // 棒型圖：每根從 0% 基線往上長到當日佔比，50% 以上琥珀、以下灰藍
  const y0 = sy(0);
  const slot = pw / Math.max(1, n);
  const barW = Math.max(1, slot * 0.72);
  for (let i = 0; i < n; i++) {
    if (r[i] === null) continue;
    const y = sy(r[i]);
    s += '<rect x="' + (sx(i) - barW / 2).toFixed(2) + '" y="' + y.toFixed(1) +
         '" width="' + barW.toFixed(2) + '" height="' + Math.max(0.8, y0 - y).toFixed(1) +
         '" fill="' + colAt(r[i]) + '" opacity=".86"/>';
  }

  // 三條虛線：80%（偏強）、50%（持平，中性）、20%（偏弱）
  const dash = (v, color, label, w, op) => {
    const y = sy(v);
    s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
         '" stroke="' + color + '" stroke-width="' + w + '" stroke-dasharray="6 4" opacity="' + op + '"/>';
    if (label) {
      s += '<text x="' + (W - R + 6) + '" y="' + (y + 3.5).toFixed(1) + '" font-size="10" fill="' +
           color + '">' + label + '</text>';
    }
  };
  dash(80, UP, '80% 偏強', 1.4, .95);
  dash(50, COL.txt3, '', 1.2, 1);
  dash(20, DN, '20% 偏弱', 1.6, 1);

  s += '<rect class="hbar" x="0" y="0" width="0" height="0" fill="' + COL.txt +
       '" opacity="0"/>';
  s += '<line class="cross" x1="0" y1="' + T + '" x2="0" y2="' + (H - B) + '" stroke="' + COL.txt3 +
       '" stroke-dasharray="3 3" opacity="0"/>';
  s += '<text x="' + L + '" y="' + (H - 6) + '" font-size="10.5" fill="' + COL.txt3 + '">' + esc(dates[0]) + '</text>';
  s += '<text x="' + (W - R) + '" y="' + (H - 6) + '" font-size="10.5" text-anchor="end" fill="' +
       COL.txt3 + '">' + esc(dates[n - 1]) + '</text>';
  s += '</svg><div class="cd-tip"></div>';
  host.innerHTML = s;

  const svg = host.querySelector('svg'), tip = host.querySelector('.cd-tip'),
        cross = host.querySelector('.cross');
  if (!svg) return;
  const hover = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  hover.setAttribute('x', L); hover.setAttribute('y', T);
  hover.setAttribute('width', pw); hover.setAttribute('height', ph);
  hover.setAttribute('fill', 'transparent');
  svg.appendChild(hover);
  hover.addEventListener('mousemove', e => {
    const box = svg.getBoundingClientRect();
    const rel = (e.clientX - box.left) / box.width * W;
    let i = Math.round((rel - L) / pw * Math.max(1, n - 1));
    i = Math.max(0, Math.min(n - 1, i));
    if (r[i] === null) { tip.style.opacity = '0'; cross.setAttribute('opacity', '0'); return; }
    cross.setAttribute('x1', sx(i).toFixed(1)); cross.setAttribute('x2', sx(i).toFixed(1));
    cross.setAttribute('opacity', '.55');
    const hb = svg.querySelector('.hbar');
    const yv = sy(r[i]), bw = Math.max(barW, 3);
    hb.setAttribute('x', (sx(i) - bw / 2).toFixed(2));
    hb.setAttribute('y', yv.toFixed(1));
    hb.setAttribute('width', bw.toFixed(2));
    hb.setAttribute('height', Math.max(1, y0 - yv).toFixed(1));
    hb.setAttribute('opacity', '.35');
    const a = +adv[i] || 0, d = +dec[i] || 0;
    tip.innerHTML = '<b>' + esc(dates[i]) + '</b><br>上漲 ' + a.toLocaleString() +
      '　下跌 ' + d.toLocaleString() +
      '<br>上漲佔比 <b style="color:' + colAt(r[i]) + '">' + r[i].toFixed(1) + '%</b>';
    const left = Math.min(Math.max(e.clientX - box.left + 14, 8), box.width - 150);
    tip.style.left = left + 'px'; tip.style.top = '8px'; tip.style.opacity = '1';
  });
  svg.addEventListener('mouseleave', () => {
    tip.style.opacity = '0'; cross.setAttribute('opacity', '0');
    const hb = svg.querySelector('.hbar');
    if (hb) hb.setAttribute('opacity', '0');
  });
}

/* ============ 橫條：行業寬度 ============ */
function hbar(host, rows){
  if (!host || !rows || !rows.length) return;
  const labelW = 172, padR = 62, rowH = 27, top = 8;
  const W = 1000, H = rows.length * rowH + top + 12;
  const span = W - labelW - padR, sc = span / 100;
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  [0, 25, 50, 75, 100].forEach(v => {
    const x = labelW + v * sc;
    s += '<line x1="' + x.toFixed(1) + '" y1="' + (top - 2) + '" x2="' + x.toFixed(1) + '" y2="' + (H - 12) +
         '" stroke="' + (v === 50 ? COL.line : COL.soft) + '"/>';
  });
  rows.forEach((r, i) => {
    const y = top + i * rowH;
    const w = Math.max(2, r.pct_ma * sc);
    const col = r.pct_ma >= 50 ? (COL.pos || COL.accent) : (COL.neg || COL.down);
    s += '<rect x="' + labelW + '" y="' + (y + 6) + '" width="' + w.toFixed(1) + '" height="13" rx="2" fill="' +
         col + '" opacity="' + (r.pct_ma >= 50 ? .9 : .7) + '"/>';
    s += '<text x="' + (labelW - 10) + '" y="' + (y + 16) + '" font-size="12" fill="' + COL.txt2 +
         '" text-anchor="end">' + esc(r.name) + '</text>';
    s += '<text x="' + Math.min(labelW + w + 7, W - 6).toFixed(1) + '" y="' + (y + 16) +
         '" font-size="12" fill="' + COL.txt3 + '" text-anchor="' + (labelW + w + 7 > W - 6 ? 'end' : 'start') + '">' +
         r.pct_ma.toFixed(0) + '%</text>';
  });
  s += '<text x="' + (labelW + 50 * sc).toFixed(1) + '" y="' + (H - 2) + '" font-size="10.5" text-anchor="middle" fill="' +
       COL.txt3 + '">50%</text>';
  s += '</svg>';
  host.innerHTML = s;
}

/* 行業 ETF 代理：以 0 為中心的正負偏離條，右側固定三欄（距均線／當日／20 日） */
function sbar(host, rows){
  if (!host || !rows || !rows.length) return;
  const labelW = 148, barL = 160, barR = 600, rowH = 26, top = 24;
  const colD = 618, colP = 742, colP20 = 872;
  const W = 1000, H = rows.length * rowH + top + 18;
  const span = barR - barL;
  const hi = Math.max(0, ...rows.map(r => r.dist || 0)) * 1.08 || 8;
  const lo = Math.min(0, ...rows.map(r => r.dist || 0)) * 1.08 || -8;
  const sx = v => barL + ((v || 0) - lo) / (hi - lo) * span;
  const xz = sx(0);
  const tone = v => (v || 0) >= 0 ? (COL.pos || COL.accent) : (COL.neg || COL.down);
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  s += '<line x1="' + xz.toFixed(1) + '" y1="' + (top - 8) + '" x2="' + xz.toFixed(1) + '" y2="' + (H - 16) +
       '" stroke="' + COL.line + '"/>';
  [['距 MA', colD], ['當日', colP], ['20 日', colP20]].forEach(c => {
    s += '<text x="' + c[1] + '" y="' + (top - 10) + '" font-size="10.5" fill="' + COL.txt3 + '">' + c[0] + '</text>';
  });
  rows.forEach((r, i) => {
    const y = top + i * rowH, cy = y + rowH / 2;
    const xv = sx(r.dist);
    s += '<rect x="' + Math.min(xz, xv).toFixed(1) + '" y="' + (cy - 5).toFixed(1) +
         '" width="' + Math.max(1.5, Math.abs(xv - xz)).toFixed(1) + '" height="10" rx="2" fill="' + tone(r.dist) +
         '" opacity="' + ((r.dist || 0) >= 0 ? .92 : .72) + '"/>';
    s += '<text x="' + (labelW - 10) + '" y="' + (cy + 4).toFixed(1) + '" font-size="12" fill="' + COL.txt2 +
         '" text-anchor="end">' + esc(r.name) + '</text>';
    s += '<text x="' + colD + '" y="' + (cy + 4).toFixed(1) + '" font-size="11.5" fill="' + tone(r.dist) +
         '">' + pct(r.dist, 1) + '</text>';
    s += '<text x="' + colP + '" y="' + (cy + 4).toFixed(1) + '" font-size="11.5" fill="' + tone(r.pct) +
         '">' + pct(r.pct, 2) + '</text>';
    s += '<text x="' + colP20 + '" y="' + (cy + 4).toFixed(1) + '" font-size="11.5" fill="' + tone(r.pct20) +
         '">' + pct(r.pct20, 1) + '</text>';
  });
  s += '<text x="' + xz.toFixed(1) + '" y="' + (H - 4) + '" font-size="10.5" text-anchor="middle" fill="' +
       COL.txt3 + '">MA 基準 0%</text>';
  s += '</svg>';
  host.innerHTML = s;
}

/* ============ 信用面板：VIX（左軸）／SPX（右軸）／CCC 利差（獨立右軸） ============ */
const cpState = {};
function cpColor(k){ return k === 'vix' ? COL.weak1 : k === 'spread' ? COL.accent : COL.blue; }
/* 各序列獨立縮放：VIX 量級 9–80、利差 6–15、SPX 數千，共用一軸會把利差壓在底部，
   故按固定位置分三軸，每條線各自適應縱向區間。舊快取裡的 axis 標註不影響版面。 */
const CP_AXIS_OF = { vix: 'left', spx: 'right', spread: 'right2' };

function drawCredit(host, cp, st){
  if (!host) return;
  const wins = cp.windows || {"1y": 252, "3y": 756, "10y": 2528};
  const total = cp.dates.length;
  const keep = Math.min(wins[st.window] || total, total);
  const dates = cp.dates.slice(total - keep);
  const series = cp.series;
  const keys = Object.keys(series).filter(k =>
    st.visible[k] && series[k].values.some(v => !NULL(v)));
  if (!keys.length) { host.innerHTML = '<div class="sub">沒有可顯示的序列</div>'; return; }
  const axisOf = k => CP_AXIS_OF[k] || series[k].axis || 'left';
  const groups = {};
  keys.forEach(k => { (groups[axisOf(k)] = groups[axisOf(k)] || []).push(k); });
  const scale = ks => {
    let lo = Infinity, hi = -Infinity;
    ks.forEach(k => series[k].values.forEach(v => {
      if (!NULL(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); }
    }));
    if (!isFinite(lo)) { lo = 0; hi = 1; }
    const pad = (hi - lo) * 0.08 || 1;
    return [lo - pad, hi + pad];
  };
  const axis = {};
  Object.keys(groups).forEach(a => {
    const [lo, hi] = scale(groups[a]);
    axis[a] = { lo, hi, keys: groups[a] };
  });
  const W = 1000, H = 260, L = 56, R = 110, T = 16, B = 26;
  const pw = W - L - R, ph = H - T - B;
  const sx = i => L + pw * i / Math.max(1, dates.length - 1);
  const syFor = k => {
    const g = axis[axisOf(k)];
    return v => T + ph * (1 - (v - g.lo) / (g.hi - g.lo));
  };
  const AXIS_POS = {
    left:   { x: L - 6,     anchor: 'end' },
    right:  { x: W - R + 8, anchor: 'start' },
    right2: { x: W - R + 48, anchor: 'start' }
  };
  const fmt = (k, v) => k === 'spx' ? v.toFixed(0) : v.toFixed(1);
  let s = '<svg viewBox="0 0 ' + W + ' ' + H + '" class="chart" role="img">';
  [0, .25, .5, .75, 1].forEach(f => {
    const y = T + ph * (1 - f);
    s += '<line x1="' + L + '" y1="' + y.toFixed(1) + '" x2="' + (W - R) + '" y2="' + y.toFixed(1) +
         '" stroke="' + COL.soft + '"/>';
  });
  Object.keys(axis).forEach(a => {
    const g = axis[a], k0 = g.keys[0], pos = AXIS_POS[a] || AXIS_POS.right;
    const col = cpColor(k0);
    [0, .25, .5, .75, 1].forEach(f => {
      const y = T + ph * (1 - f);
      const val = g.lo + (g.hi - g.lo) * f;
      s += '<text x="' + pos.x + '" y="' + (y + 4).toFixed(1) + '" font-size="10.5" text-anchor="' +
           pos.anchor + '" fill="' + col + '">' + fmt(k0, val) + '</text>';
    });
  });
  keys.forEach(k => {
    const sy = syFor(k);
    const vals = series[k].values.slice(series[k].values.length - keep);
    let d = '', pen = false, lastI = -1, lastV = null;
    vals.forEach((v, i) => {
      if (NULL(v)) { pen = false; return; }
      d += (pen ? 'L' : 'M') + sx(i).toFixed(1) + ',' + sy(v).toFixed(1) + ' ';
      pen = true; lastI = i; lastV = v;
    });
    s += '<path d="' + d + '" fill="none" stroke="' + cpColor(k) +
         '" stroke-width="1.9" stroke-linejoin="round" opacity=".95"/>';
    if (lastI >= 0) s += '<circle cx="' + sx(lastI).toFixed(1) + '" cy="' + sy(lastV).toFixed(1) +
      '" r="3" fill="' + cpColor(k) + '"/>';
  });
  s += '<text x="' + L + '" y="' + (H - 6) + '" font-size="10.5" fill="' + COL.txt3 + '">' +
       esc(dates[0]) + '</text>';
  s += '<text x="' + (W - R) + '" y="' + (H - 6) + '" font-size="10.5" text-anchor="end" fill="' +
       COL.txt3 + '">' + esc(dates[dates.length - 1]) + '</text>';
  s += '</svg>';
  host.innerHTML = s;
}

function renderCreditPanel(mkey){
  const m = P[mkey]; if (!m || !m.credit_panel) return;
  const cp = m.credit_panel;
  const host = $('#chart-' + mkey + '-credit'); if (!host) return;
  cpState[mkey] = cpState[mkey] || {
    window: cp.default_window || '10y',
    visible: Object.keys(cp.series).reduce((a, k) => { a[k] = true; return a; }, {})
  };
  drawCredit(host, cp, cpState[mkey]);
}

function bindCreditControls(){
  $$('.cp-controls').forEach(wrap => {
    const mkey = wrap.dataset.market;
    const sel = wrap.querySelector('.cp-window');
    if (sel) sel.addEventListener('change', () => {
      if (!cpState[mkey]) return;
      cpState[mkey].window = sel.value;
      drawCredit($('#chart-' + mkey + '-credit'), P[mkey].credit_panel, cpState[mkey]);
    });
    wrap.querySelectorAll('.cp-toggle-in').forEach(cb => {
      cb.addEventListener('change', () => {
        if (!cpState[mkey]) return;
        cpState[mkey].visible[cb.dataset.key] = cb.checked;
        drawCredit($('#chart-' + mkey + '-credit'), P[mkey].credit_panel, cpState[mkey]);
      });
      const dot = cb.parentElement.querySelector('i');
      if (dot) dot.style.background = cpColor(cb.dataset.key);
    });
  });
}

/* ============ 繪製全部 ============ */
function renderAll(){
  readCols();
  /* 主題切換後重畫 SVG（顏色來自 CSS 變數） */
  $$('.cd-host').forEach(h => drawCandle(h));

  ['hk', 'us', 'cn'].filter(k => P[k]).forEach(k => {
    const m = P[k]; if (!m) return;
    const d = m.dates, sr = m.series;

    lineChart($('#spark-' + k), d, [
      { values: sr.pct_ma, color: COL.accent, width: 1.8 }
    ], { h: 110, yMin: 0, yMax: 100, bands: [{ v: 50, label: '' }], fmt: v => v.toFixed(0) + '%' });
    lineChart($('#chart-' + k + '-pct'), d, [
      { name: '站上 MA' + m.ma_long, values: sr.pct_ma, color: COL.accent, width: 2.1 },
      { name: '站上 MA50', values: sr.pct_ma50, color: COL.blue, width: 1.4, opacity: .85 }
    ], { h: 240, yMin: 0, yMax: 100, bands: [{ v: 60, label: '60' }, { v: 40, label: '40' }],
         fmt: v => v.toFixed(0) + '%' });

    lineChart($('#chart-' + k + '-ad'), d, [
      { name: 'A/D Line', values: sr.ad_line, color: COL.accent, width: 1.9 }
    ], { h: 210, zero: true, fmt: v => (Math.abs(v) >= 1000 ? (v / 1000).toFixed(1) + 'k' : v.toFixed(0)) });

    advChart($('#chart-' + k + '-adv'), d, sr.adv, sr.dec);

    lineChart($('#chart-' + k + '-mcc'), d, [
      { name: 'McClellan', values: sr.mcclellan, color: COL.blue, width: 1.8 }
    ], { h: 190, zero: true,
         bands: [{ v: 0, color: COL.accent, width: 1.2, opacity: .95, dash: '6 4' }],
         fmt: v => v.toFixed(0) });

    hbar($('#chart-' + k + '-sector'), m.sectors);
    sbar($('#chart-' + k + '-secetf'), m.sector_etf);
  });

  Object.keys(P).forEach(k => { if (P[k] && P[k].credit_panel) renderCreditPanel(k); });
}

/* ============ 個股 K 線彈窗 ============ */
function openKline(mkey, sym){
  const m = P[mkey]; if (!m) return;
  const cd = (m.candles || {})[sym]; if (!cd || !cd.c || !cd.c.length) return;
  const box = $('#kline-modal'); if (!box) return;
  $('#km-title').textContent = cd.name || sym;
  $('#km-sub').textContent = (m.label || '') + ' · ' + sym + (cd.ma_n ? ' · MA' + cd.ma_n : '');
  const host = $('#km-host');
  host.dataset.market = mkey; host.dataset.sym = sym;
  box.classList.add('on');
  box.setAttribute('aria-hidden', 'false');
  document.body.classList.add('lock');
  try { drawCandle(host); } catch (err) { console.error('kline', err); }
}
function closeKline(){
  const box = $('#kline-modal'); if (!box) return;
  box.classList.remove('on');
  box.setAttribute('aria-hidden', 'true');
  document.body.classList.remove('lock');
}
document.addEventListener('click', e => {
  const tr = e.target.closest ? e.target.closest('tr[data-sym]') : null;
  if (tr) { openKline(tr.dataset.market, tr.dataset.sym); return; }
  if (e.target.id === 'km-close' || e.target.id === 'kline-modal') closeKline();
});
document.addEventListener('keydown', e => {
  if (e.key === 'Escape') closeKline();
});

/* ============ 主題 ============ */
const THEMES = ['dark', 'gold', 'neon', 'light'];
const LABEL = {dark: '☾ 黑夜', gold: '✦ 暗金', neon: '⚡ 霓虹', light: '☀ 白日'};
function applyTheme(t, persist){
  if (THEMES.indexOf(t) < 0) t = 'dark';
  document.documentElement.setAttribute('data-theme', t);
  if (persist !== false) { try { localStorage.setItem('mb-theme', t); } catch (e) {} }
  const sel = $('#theme-sel'); if (sel) sel.value = t;
  renderAll();
}
/* 主題來源優先序：?theme= → 入口主頁共用的 sr-theme → 本站自存 mb-theme → 黑夜
   （用 ?theme= 是為了 iframe 一載入就是對的顏色，不會先閃一下黑夜） */
function themeFromQuery(){
  try {
    const q = new URLSearchParams(location.search).get('theme');
    return THEMES.indexOf(q) >= 0 ? q : null;
  } catch (e) { return null; }
}
let saved = themeFromQuery();
if (!saved) { try { const s = localStorage.getItem('sr-theme'); if (THEMES.indexOf(s) >= 0) saved = s; } catch (e) {} }
if (!saved) { try { saved = localStorage.getItem('mb-theme') || 'dark'; } catch (e) { saved = 'dark'; } }
if ($('#theme-sel')) $('#theme-sel').addEventListener('change', e => {
  applyTheme(e.target.value);
  try { localStorage.setItem('sr-theme', e.target.value); } catch (err) {}
});
applyTheme(saved);
bindCreditControls();
/* 與入口主頁（hub）同步：主頁切主題 → postMessage；同一網域時也走 storage
   主頁送的是 {type:'sr-theme', theme}；本站只認這個 type，不理其他訊息 */
window.addEventListener('message', e => {
  const d = e.data;
  if (!d || d.type !== 'sr-theme') return;
  if (THEMES.indexOf(d.theme) >= 0) applyTheme(d.theme, false);
});
window.addEventListener('storage', e => {
  if (e.key === 'sr-theme' && THEMES.indexOf(e.newValue) >= 0) applyTheme(e.newValue, false);
});

/* 支援以網址锚點直接開某一頁：#hk / #us / #cn */
const initTab = (location.hash || '').replace('#', '');
if (initTab) {
  const b = document.querySelector('.tab[data-tab="' + initTab + '"]');
  if (b) b.click();
}
/* 深連結直接打開某檔 K 線：?k=cn:sh600519 */
try {
  const kv = new URLSearchParams(location.search).get('k');
  if (kv) {
    const i = kv.indexOf(':');
    if (i > 0) {
      const mk = kv.slice(0, i), sy = kv.slice(i + 1);
      const tb = document.querySelector('.tab[data-tab="' + mk + '"]');
      if (tb) tb.click();
      openKline(mk, sy);
    }
  }
} catch (e) {}
"""