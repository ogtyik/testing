// smoke.js — jsdom headless 檢查看板渲染與互動（echarts 用 stub）
const { JSDOM } = require("jsdom");
const BASE = process.argv[2] || "http://127.0.0.1:8765/index.html";

(async () => {
  const dom = await JSDOM.fromURL(BASE, {
    runScripts: "dangerously",
    resources: undefined, // 不載入外部 assets/echarts.min.js
    pretendToBeVisual: true,
    beforeParse(window) {
      window.fetch = (u, ...rest) => fetch(new URL(String(u), BASE).href, ...rest);
      window.addEventListener("error", e => console.error("PAGE JS ERROR:", e.message));
      window.__opts = null;
      window.echarts = {
        init() {
          return {
            setOption(o) { window.__opts = o; },
            resize() {}, getDom() { return window.document.getElementById("kchart"); },
          };
        },
      };
      // jsdom 無 layout：給 chart div 一個尺寸即可
    },
  });
  const w = dom.window;
  await new Promise(r => setTimeout(r, 1200));
  const doc = w.document;
  const rows = () => [...doc.querySelectorAll("#tbody tr")];
  const results = [];
  const check = (name, cond) => results.push([name, !!cond]);

  check("表格渲染 3 筆", rows().length === 3);
  check("標題 as-of", doc.getElementById("mAsOf").textContent.length >= 10);
  check("過濾器分組生成", doc.querySelectorAll("#filterGroups input[data-sc]").length >= 3);
  check("pattern 子項生成", doc.querySelectorAll("#filterGroups input[data-pat]").length >= 3);

  // 點擊 FAKE 行（含 point/path 標記）→ 觸發圖表
  const fakeRow = rows().find(tr => tr.textContent.includes("FAKE"));
  if (fakeRow) {
    fakeRow.dispatchEvent(new w.MouseEvent("click", { bubbles: true }));
    await new Promise(r => setTimeout(r, 800));
  }
  const opt = w.__opts;
  check("點擊後有 chart option", !!opt);
  const candle = opt && opt.series.find(s => s.type === "candlestick");
  check("蠟燭 series", !!candle && candle.data.length > 200);
  check("markLine 有線", candle && candle.markLine.data.length >= 2);
  check("markArea 有矩形", candle && candle.markArea.data.length >= 1);
  check("scatter/path 標記", opt && opt.series.some(s => s.type === "scatter" || (s.type === "line" && s.name !== "MA200")));
  check("hitTabs 生成", doc.querySelectorAll("#hitTabs button").length >= 1);
  check("detail 卡片有內容", doc.getElementById("detail").textContent.includes("分數"));

  // 過濾：取消勾選 fake_breakout 大類
  const fb = doc.querySelector('#filterGroups input[data-sc="fake_breakout"]:not([data-pat])');
  if (fb) { fb.checked = false; fb.dispatchEvent(new w.Event("change", { bubbles: true })); }
  await new Promise(r => setTimeout(r, 300));
  check("取消大類後只剩 2 筆", rows().length === 2);

  // 搜索
  const sb = doc.getElementById("searchBox");
  sb.value = "DEMO"; sb.dispatchEvent(new w.Event("input", { bubbles: true }));
  await new Promise(r => setTimeout(r, 300));
  check("搜索 DEMO 只剩 1 筆", rows().length === 1 && rows()[0].textContent.includes("DEMO"));

  let fail = 0;
  for (const [n, ok] of results) { console.log((ok ? "PASS " : "FAIL ") + n); if (!ok) fail++; }
  console.log(fail ? `FAILURES: ${fail}` : "ALL PASS");
  process.exit(fail ? 1 : 0);
})().catch(e => { console.error("HARNESS ERROR:", e); process.exit(2); });
