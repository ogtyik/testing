// tools/check_board.js — 港版看板產物完整性檢查（site/data 與單檔版 board-standalone.html）
// 用法: node tools/check_board.js [siteDir]
const fs = require('fs'), path = require('path'), zlib = require('zlib');

const siteDir = process.argv[2] || 'site';
const readJSON = p => JSON.parse(fs.readFileSync(p, 'utf8'));
let fail = 0;
const bad = (...a) => { console.log('FAIL', ...a); fail++; };
const ok = (...a) => console.log('ok  ', ...a);

// 1) 分離版
const res = readJSON(path.join(siteDir, 'data', 'results.json'));
const sum = readJSON(path.join(siteDir, 'data', 'summary.json'));
const ranks = fs.existsSync(path.join(siteDir, 'data', 'ranks.json')) ? readJSON(path.join(siteDir, 'data', 'ranks.json')) : null;
const meta = res.meta || {};
if (meta.market !== 'HK') bad('meta.market 不是 HK:', meta.market);
if (meta.benchmark !== '2800.HK') bad('meta.benchmark 不是 2800.HK:', meta.benchmark);
if (meta.ma_long !== 250) bad('meta.ma_long 不是 250:', meta.ma_long);
ok(`results: hits=${res.hits.length} as_of=${meta.as_of_trade_date} benchmark=${meta.benchmark} ma${meta.ma_long}`);

// 2) 所有啟用的引擎都要在 summary 裡（空榜也要出現）
// 2026-12-17：原本硬編碼 5 個引擎，bottom_base 上線後它的每一筆 hit 都被判「不在 SC_ORDER」
// （14 筆 → exit 1，整個 job 掛掉、不推送）。改為「預設清單 ∪ summary ∪ meta.scanner_order」，
// 之後再加引擎只要 combine 有寫 summary 就不會漏。
const DEFAULT_SC = ['fake_breakout', 'pullback', 'vcp', 'head_shoulder', 'momentum', 'bottom_base'];
const SC = Array.from(new Set([].concat(
  DEFAULT_SC,
  Object.keys(sum.summary || {}),
  meta.scanner_order || []
)));
for (const s of SC) {
  if (!sum.summary[s]) bad(`summary 缺引擎 ${s}`);
  else ok(`engine ${s}: raw=${sum.summary[s].stats && sum.summary[s].stats.pool_in_shard} liquid=${sum.summary[s].stats && sum.summary[s].stats.liquid} hits=${sum.summary[s].ranked_hits} patterns=${JSON.stringify(sum.summary[s].patterns)}`);
}

// 3) 每一筆 hit 的方向只能是 做多/做空；符號要有 name/code5；klines 要存在且 ma250 有值
const klDir = path.join(siteDir, 'data', 'klines');
const seenKl = new Set(), shortHist = new Set();
for (const h of res.hits) {
  if (!['做多', '做空'].includes(h.direction)) bad('direction 非法:', h.symbol, h.direction);
  if (!h.code5 || !/^\d{5}$/.test(h.code5)) bad('code5 缺失/非法:', h.symbol, h.code5);
  if (h.name === undefined) bad('name 欄缺失:', h.symbol);
  if (!SC.includes(h.scanner)) bad('scanner 不在 SC_ORDER:', h.scanner);
  if (h.momentum && h.momentum.cat4_near_sma200 !== undefined) bad('ranks 用了舊鍵 cat4_near_sma200');
  const f = path.join(klDir, /\~\.json$/.test(h.symbol) ? h.symbol : `${h.symbol}.json`);
  if (!seenKl.has(h.symbol)) {
    if (!fs.existsSync(f)) bad('缺 K 線檔:', h.symbol);
    else {
      const kl = JSON.parse(fs.readFileSync(f, 'utf8'));
      if (!kl.ma250) bad('kline 缺 ma250:', h.symbol);
      else if (kl.dates.length >= 250 && !kl.ma250.some(x => x !== null)) bad('ma250 全空(根數夠):', h.symbol);
      else if (kl.dates.length < 250) shortHist.add(h.symbol);   // 新上市：不足 250 根，MA250 必然空
      if (kl.dates.length !== kl.c.length) bad('kline 長度不一致:', h.symbol);
      seenKl.add(h.symbol);
    }
  }
}
ok(`hit→kline 覆蓋 ${seenKl.size} 檔（其中 ${shortHist.size} 檔是不足 250 根的新股，MA250 留空）、hits ${res.hits.length} 筆檢查完`);

// 3b) 港版特有：做空列要有 HKEX 可賣空旗標（true/false/null 三態，缺欄位代表 combine 沒接上名單）
let sh = 0, shNo = 0, shUnk = 0;
for (const h of res.hits) {
  if (h.direction !== '做空') continue;
  sh++;
  if (h.short_eligible === undefined) bad('做空 hit 缺 short_eligible 欄位:', h.symbol);
  else if (h.short_eligible === false) shNo++;
  else if (h.short_eligible === null) shUnk++;
}
const ssm = meta.short_sell || {};
if (!sh) bad('沒有任何做空命中？（假突破引擎應該有）');
else if (!ssm.flags_as_of) bad('meta.short_sell.flags_as_of 缺失（名單未載入）');
ok(`做空 ${sh} 筆｜可賣空 ${sh - shNo - shUnk}｜不可賣空 ${shNo}｜名單查無 ${shUnk}｜名單版本 ${ssm.flags_as_of || '-'}（${ssm.flags_eligible || 0}/${ssm.flags_total || 0} 檔）`);

// 3c) 前端 JS 語法（內聯 script 逐段編譯，不執行）——避免註解吞掉 function 這種錯誤上線
const vm = require('vm');
for (const f of ['index.html', 'board-standalone.html']) {
  const p = path.join(siteDir, f);
  if (!fs.existsSync(p)) continue;
  const html = fs.readFileSync(p, 'utf8');
  const blocks = [...html.matchAll(/<script(?![^>]*\bsrc=)[^>]*>([\s\S]*?)<\/script>/g)].map(m => m[1]);
  let checked = 0;
  for (const b of blocks) {
    if (/^window\.__PACK__=/.test(b.trim())) continue;   // 內嵌資料不算程式碼
    try { new vm.Script(b, { filename: f }); checked++; }
    catch (e) { bad(`${f} 內聯 JS 語法錯誤:`, e.message); }
  }
  if (!checked) bad(`${f} 沒找到可檢查的內聯 script`);
  else if (!/可賣空/.test(html)) bad(`${f} 缺少「可賣空」旗標顯示`);
  else ok(`${f} 內聯 JS ${checked} 段編譯通過、含可賣空標記`);
}

// 4) 單檔版：解得出 pack、且 pack 內容與分離版一致
const sa = path.join(siteDir, 'board-standalone.html');
if (!fs.existsSync(sa)) {
  // CI 預設不產單檔版（build_standalone=off），缺它不是錯誤；要當 Discord 附件時才需要
  ok('單檔版未產（build_standalone=off）；Pages 用 index.html＋data/ 即可');
} else {
  const html = fs.readFileSync(sa, 'utf8');
  const m = html.match(/window\.__PACK__="([^"]+)"/);
  if (!m) bad('單檔版找不到 window.__PACK__');
  else {
    const buf = zlib.inflateSync(Buffer.from(m[1], 'base64'));
    const pack = JSON.parse(buf.toString('utf8'));
    if (pack.hits.length !== res.hits.length) bad('單檔版 hits 數不符', pack.hits.length, res.hits.length);
    const klNames = Object.keys(pack.klines || {});
    if (!klNames.length) bad('單檔版沒有內嵌 klines');
    else if (!pack.klines[klNames[0]].ma250) bad('單檔版 klines 缺 ma250');
    if (!/echarts/.test(html)) bad('單檔版似乎沒有 echarts');
    if (!/MA250/.test(html)) bad('單檔版圖層 label 不是 MA250');
    const shell = html.replace(/window\.__PACK__="[^"]+"/, 'PACK')
                 .replace(/kl\.ma250\|\|kl\.ma200/g, 'ma250');
    if (/MA200|美股|SPY/.test(shell)) bad('單檔版殘留美股用語/MA200');
    ok(`單檔版 ${(fs.statSync(sa).size / 1e6).toFixed(2)} MB｜pack ${(buf.length / 1e6).toFixed(2)} MB｜hits ${pack.hits.length}｜klines ${klNames.length}`);
  }
}
console.log(fail ? `\n== ${fail} 項失敗 ==` : '\n== 全部檢查通過 ==');
process.exit(fail ? 1 : 0);
