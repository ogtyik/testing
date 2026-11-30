// smoke2.js — 通用看板檢核（真數據 site）：從 results.json 推斷期望值
const { JSDOM } = require("jsdom");
const BASE = process.argv[2] || "http://127.0.0.1:8765/index.html";

(async () => {
  const res = await (await fetch(new URL("data/results.json", BASE).href)).json();
  const nHits = res.hits.length;
  // 找一條 marks 類型最全的 hit
  const typeCount = h => new Set((h.marks || []).map(m => m.type)).size;
  const best = res.hits.slice().sort((a, b) => typeCount(b) - typeCount(a))[0];
  const bestTypes = [...new Set(best.marks.map(m => m.type))];

  const dom = await JSDOM.fromURL(BASE, {
    runScripts: "dangerously", pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = (u, ...rest) => fetch(new URL(String(u), BASE).href, ...rest);
      window.addEventListener("error", e => console.error("PAGE JS ERROR:", e.message));
      window.__opts = null;
      window.echarts = { init: () => ({ setOption(o) { window.__opts = o; }, resize() {},
        getDom() { return window.document.getElementById("kchart"); } }) };
    },
  });
  const w = dom.window; await new Promise(r => setTimeout(r, 1500));
  const doc = w.document;
  const rows = () => [...doc.querySelectorAll("#tbody tr")];
  const out = []; const check = (n, c) => out.push([n, !!c]);

  check(`表格渲染全數 ${nHits} 筆`, rows().length === nHits);
  check("四大引擎過濾組存在", doc.querySelectorAll("#filterGroups input[data-sc]:not([data-pat])").length === 4);

  // 點擊 marks 最全的那條
  const tr = rows().find(x => x.dataset.id === best.id);
  check(`找到目標列 ${best.id}`, !!tr);
  if (tr) { tr.dispatchEvent(new w.MouseEvent("click", { bubbles: true })); await new Promise(r => setTimeout(r, 1200)); }
  const opt = w.__opts;
  check("chart option", !!opt);
  if (!opt) {
    console.log(`  診斷: 表格列數=${rows().length}（期望 ${nHits}）目標列=${best.id} 找到=${!!tr} ` +
                `符號=${best.symbol} marks=${bestTypes}`);
  }
  const candle = opt && opt.series.find(s => s.type === "candlestick");
  check("蠟燭資料 >100 根", candle && candle.data.length > 100);
  check("成交量副圖", opt && opt.series.some(s => s.type === "bar" && s.xAxisIndex === 1));
  check("MA200 series", opt && opt.series.some(s => s.name === "MA200"));
  if (bestTypes.includes("hline") || bestTypes.includes("vline"))
    check("markLine 有內容", candle && candle.markLine.data.length >= 1);
  if (bestTypes.includes("rect")) check("markArea 有內容", candle && candle.markArea.data.length >= 1);
  if (bestTypes.includes("point") || bestTypes.includes("path"))
    check("scatter/line 標記存在", opt && opt.series.some(s => s.type === "scatter" || (s.type === "line" && s.name !== "MA200" && s.name !== "20日均量")));
  check("detail 顯示該股", doc.getElementById("detail").textContent.includes(best.symbol));

  // 搜索實際代碼
  const sb = doc.getElementById("searchBox");
  sb.value = best.symbol; sb.dispatchEvent(new w.Event("input", { bubbles: true }));
  await new Promise(r => setTimeout(r, 400));
  check(`搜索 ${best.symbol} 命中 ≥1`, rows().length >= 1 && rows()[0].textContent.includes(best.symbol));
  sb.value = ""; sb.dispatchEvent(new w.Event("input", { bubbles: true }));
  await new Promise(r => setTimeout(r, 300));

  // 分數滑桿
  const ms = doc.getElementById("minScore"); ms.value = "120";
  ms.dispatchEvent(new w.Event("input", { bubbles: true })); await new Promise(r => setTimeout(r, 400));
  const hi = rows().length;
  ms.value = "0"; ms.dispatchEvent(new w.Event("input", { bubbles: true })); await new Promise(r => setTimeout(r, 400));
  check("分數過濾生效", hi < nHits && rows().length === nHits);

  let fail = 0;
  for (const [n, ok] of out) { console.log((ok ? "PASS " : "FAIL ") + n); if (!ok) fail++; }
  console.log(fail ? `FAILURES: ${fail}` : `ALL PASS (best-marks hit: ${best.id} types=${bestTypes.join(",")})`);
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error("HARNESS ERROR:", e); process.exit(2); });
