// smoke3.js — 單檔版 board-standalone.html 的無頭檢查（file:// 情境：沒有 fetch、資料內嵌）
// 用法: node smoke3.js "D:\...\site\board-standalone.html"
const { JSDOM } = require("jsdom");

const FILE = process.argv[2];
(async () => {
  const dom = await JSDOM.fromFile(FILE, {
    runScripts: "dangerously",
    pretendToBeVisual: true,
    resources: undefined,
    beforeParse(window) {
      // jsdom 不帶這些瀏覽器內建物件，從 Node 補進來（真實瀏覽器本来就有）
      window.DecompressionStream = globalThis.DecompressionStream;
      window.TextDecoder = globalThis.TextDecoder;
      window.TextEncoder = globalThis.TextEncoder;
      window.Uint8Array = window.Uint8Array || globalThis.Uint8Array;
      window.__opts = null;
      // 單檔版把真的 echarts 內嵌在 html 裡；jsdom 沒有 canvas，會炸在 initContext。
      // 用 defineProperty 鎖住 echarts，讓內嵌庫的赋值無法覆蓋我們的 stub。
      const stub = {
        init() {
          return { setOption(o) { window.__opts = o; }, resize() {},
                   getDom() { return window.document.getElementById("kchart"); } };
        },
      };
      Object.defineProperty(window, "echarts", { configurable: true, get: () => stub, set: () => {} });
      window.addEventListener("error", e => console.log("PAGE JS ERROR:", e.message));
    },
  });
  const w = dom.window, doc = w.document;
  await new Promise(r => setTimeout(r, 3000));

  const results = [];
  const check = (n, c) => results.push([n, !!c]);
  const rows = () => [...doc.querySelectorAll("#tbody tr")];

  check("內嵌資料解壓成功（表格有列）", rows().length > 100);
  if (!rows().length) console.log("  空白原因: " + doc.getElementById("empty").textContent);
  check("標題 as-of", /\d{4}-\d{2}-\d{2}/.test(doc.getElementById("mAsOf").textContent));

  // 點第一列 → 圖與標記
  if (rows().length) rows()[0].click();
  await new Promise(r => setTimeout(r, 1500));
  const opt = w.__opts;
  check("chart option", !!opt);
  check("蠟燭 series", opt && opt.series.some(s => s.type === "candlestick"));
  check("成交量 bar series", opt && opt.series.some(s => s.type === "bar"));
  check("20日均量線 series", opt && opt.series.some(s => s.name === "20日均量"));
  check("markLine 有線", opt && opt.series.some(s => s.markLine && s.markLine.data.length));
  check("markArea 有框", opt && opt.series.some(s => s.markArea && s.markArea.data.length));
  const areas = opt ? opt.series.filter(s => s.markArea).reduce((a, s) => a + s.markArea.data.length, 0) : 0;
  check("量能區間也有著色（markArea > 1 個 series）",
        opt && opt.series.filter(s => s.markArea && s.markArea.data.length).length >= 2);
  check("詳情顯示箱體量能表", /箱體／整理段量能/.test(doc.getElementById("detail").textContent));
  check("詳情顯示標記清單", /標記（\d+ 個/.test(doc.getElementById("detail").textContent));

  // 圖層開關：關掉 0.618 後 markLine 應減少
  const before = ((opt && opt.series) || []).filter(s => s.markLine).reduce((a, s) => a + s.markLine.data.length, 0);
  const fib = doc.querySelector('#layerBox input[data-layer="fib"]');
  check("有 0.618 圖層勾選", !!fib);
  if (fib && opt) {
    fib.checked = false;
    fib.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 900));
    const after = (w.__opts.series || []).filter(s => s.markLine).reduce((a, s) => a + s.markLine.data.length, 0);
    check("關掉 0.618 層後標記變少", after < before);
  }
  const sr = doc.querySelector('#layerBox input[data-layer="sr"]');
  check("有 支撐／壓力 圖層勾選", !!sr);
  check("有 形態框 圖層勾選", !!doc.querySelector('#layerBox input[data-layer="struct"]'));
  check("有 買賣點 圖層勾選", !!doc.querySelector('#layerBox input[data-layer="trade"]'));

  const fails = results.filter(r => !r[1]);
  results.forEach(([n, ok]) => console.log((ok ? "PASS " : "FAIL ") + n));
  console.log(fails.length ? `FAILURES: ${fails.length}` : "ALL PASS");
  process.exit(fails.length ? 1 : 0);
})().catch(e => { console.error("HARNESS ERROR:", e); process.exit(2); });
