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
  const grp = [...doc.querySelectorAll("#filterGroups input[data-sc]:not([data-pat])")];
  check("五個引擎過濾組存在（含動量、空榜也要列）", grp.length === 5);
  check("過濾組含 momentum", grp.some(c => c.dataset.sc === "momentum"));
  check("頂部 badge 含第五引擎", /動量回調買點/.test(doc.getElementById("mBadges").textContent));
  check("badge 五個引擎都在", ["假突破/破底翻","回調買賣點","VCP/杯柄","雙頂雙底回調","動量回調買點"]
          .every(t => doc.getElementById("mBadges").textContent.includes(t)));

  // 圖層預設值檢查（使用者指定：預設只有 形態框 / 雙頂雙底線 / 買賣點 開）
  const lay = {};
  doc.querySelectorAll("#layerBox input").forEach(c => { lay[c.dataset.layer] = c.checked; });
  check("預設開: 形態框", lay.box === true);
  check("預設開: 雙頂雙底連線", lay.struct === true);
  check("預設開: 買賣點", lay.trade === true);
  check("預設關: 0.618", lay.fib === false);
  check("預設關: 支撐壓力", lay.sr === false);
  check("預設關: 止損目標", lay.stop === false);
  check("預設關: 籌碼箱體線（chip）", lay.chip === false);
  check("圖層至少 8 個開關", Object.keys(lay).length >= 8);

  // 之後要驗標記，先把全部圖層打開
  doc.querySelectorAll("#layerBox input").forEach(c => { c.checked = true; });
  doc.querySelectorAll("#layerBox input")[0].dispatchEvent(new w.Event("change", { bubbles: true }));

  // 收縮次數 / 共振次數 篩選存在
  check("有 VCP 收縮次數篩選", !!doc.getElementById("minContr"));
  check("有共振次數篩選", !!doc.getElementById("minConf"));
  const mc = doc.getElementById("minContr");
  if (mc) {
    mc.value = "3"; mc.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    const n3 = rows().length;
    const cc3 = res.hits.filter(h => h.scanner === "vcp" && ((h.detail || {}).contraction_count || 0) >= 3).length;
    const vcpLess = res.hits.filter(h => h.scanner === "vcp" &&
        (((h.detail || {}).contraction_count == null) || ((h.detail || {}).contraction_count || 0) < 3)).length;
    // 收縮次數篩選只作用于 VCP 列：非 VCP 一律留，VCP 不足段數的才消失
    check(`VCP 三段收縮可篩出（cc≥3 ${cc3} 筆；應減少 ${vcpLess} 列，實際 ${nHits - n3} 列）`,
          nHits - n3 === vcpLess);
    // 第五輪（2026-12-02）兩條新規則的資料級斷言：低點必須逐段抬升、上升腿 0.618 失守 ≤ 上限
    const badRise = res.hits.filter(h => h.scanner === "vcp" && (h.detail || {}).contractions_dated &&
        (h.detail.contractions_dated.slice(1).some((c, i) =>
          !(Number(c.low_price) > Number(h.detail.contractions_dated[i].low_price))))).length;
    const badFib = res.hits.filter(h => h.scanner === "vcp" && (h.detail || {}).contractions_dated &&
        h.detail.contractions_dated.some(c => !c.fib618 || c.fib618.held !== true ||
          Number(c.fib618.days_below) > Number(c.fib618.max_days_below))).length;
    check(`VCP 新規則全部合規（低點未遞升 ${badRise} 筆／0.618 失守 ${badFib} 筆）`,
          badRise === 0 && badFib === 0);
    if (cc3 === 0) console.log("  提示: 這批快取沒有 cc≥3 的 VCP（0.618 失守規則擋掉了原本的三段樣本）");
    mc.value = "0"; mc.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    check("收縮次數篩選生效", n3 <= nHits && rows().length === nHits);
  }
  // ---- 第八輪（2026-12-02）：動量層（排名欄＋篩選）與第 5 引擎 ----
  check("有動量排名篩選", !!doc.getElementById("minRank"));
  check("表格有動量欄", /動量/.test(doc.querySelector("thead").textContent));
  const withMom = res.hits.filter(h => h.momentum && h.momentum.rank_pct != null);
  const badRank = res.hits.filter(h => h.momentum && h.momentum.rank_pct != null &&
      !(Number(h.momentum.rank_pct) >= 0 && Number(h.momentum.rank_pct) <= 100)).length;
  check(`動量排名值域正確（帶排名 ${withMom.length} 筆、越界 ${badRank} 筆）`, badRank === 0);
  const mr = doc.getElementById("minRank");
  if (mr) {
    mr.value = "60"; mr.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    const nRank = rows().length;
    const want = res.hits.filter(h => h.momentum && h.momentum.rank_pct != null &&
        Number(h.momentum.rank_pct) >= 60).length;
    check(`動量排名≥60 過濾生效（榜上 ${nHits} 筆、应有 ${want} 筆、實際 ${nRank} 列）`,
          nRank === want);
    mr.value = "0"; mr.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    check("動量篩選還原後列數恢復", rows().length === nHits);
  }
  const momHits = res.hits.filter(h => h.scanner === "momentum");
  const badMom = momHits.filter(h => {
    const d = h.detail || {};
    return !(Number(d.wave_no) >= 1 && Number(d.wave_no) <= Number(d.wave_max)) ||
           !(Number(d.stop) < Number(d.trigger) && Number(d.trigger) < Number(d.target)) ||
           !Array.isArray(h.marks) || !h.marks.some(m => m.type === "rect" && m.role === "pullback") ||
           !h.marks.some(m => m.type === "path" && m.role === "wave_leg");
  }).length;
  check(`動量引擎上榜筆數合規（${momHits.length} 筆，違規 ${badMom}）`, badMom === 0);
  // Regression（2026-12-02）：方向欄寫成 "long" 會被看板的方向勾選框整批濾掉，
  // 結果第五個引擎有命中也看不見——所以既查資料也查實際渲染。
  const badDir = res.hits.filter(h => !["做多", "做空"].includes(h.direction)).length;
  check(`方向欄只有 做多/做空（異常 ${badDir} 筆）`, badDir === 0);
  if (momHits.length) {
    const momRows = rows().filter(tr => /動量回調買點/.test(tr.textContent)).length;
    check(`動量列真的渲染上榜（資料 ${momHits.length} 筆 → 榜上 ${momRows} 列）`, momRows === momHits.length);
  }
  // 波段閘門（第八輪步驟 1）：回調買賣點类引擎的每筆都要帶 wave_gate 且沒有超過上限
  const gated = res.hits.filter(h => (h.scanner === "pullback" || h.scanner === "head_shoulder") &&
      (h.detail || {}).wave_gate);
  const badGate = gated.filter(h => Number(h.detail.wave_gate.wave_no) > Number(h.detail.wave_gate.max)).length;
  check(`波段閘門上榜即合規（帶 wave_gate ${gated.length} 筆、超段 ${badGate} 筆）`,
        gated.length > 0 && badGate === 0);

  const cf = doc.getElementById("minConf");
  if (cf) {
    check("共振次數的單位是「種」不是「線」",
          Array.from(cf.options).every(o => !/線/.test(o.text)) &&
          Array.from(cf.options).some(o => /種/.test(o.text)));
  }
  // 顯示字詞（2026-12-02 使用者指令）：破頂翻→假突破、打錢位→獵殺流動性、提示不出现來源字樣
  {
    const txt = res.hits.map(h => [h.pattern, (h.detail || {}).logic, (h.detail || {}).zone,
                                   ...((h.marks || []).map(m => m.label || ""))].join("|")).join("#");
    const bad = /破顶翻|破頂翻|打钱位|打錢位|獵人|猎人|JLAW|hunter/i.exec(txt);
    check(`榜單/看板文字已改名（殘留：${bad ? bad[0] : "無"}）`, !bad);
    const pbShort = res.hits.filter(h => h.scanner === "pullback" && h.direction === "做空");
    check(`破頂翻叫法已改成假突破（做空回抽 ${pbShort.filter(h => /假突破回抽/.test(h.pattern)).length}/${pbShort.length}）`,
          pbShort.length > 0 && pbShort.every(h => /假突破回抽/.test(h.pattern)));
    const labs = res.hits.flatMap(h => (h.marks || []).map(m => m.label || ""))
      .concat(res.hits.flatMap(h => (((h.levels || {}).targets) || []).map(t => t.label || "")));
    check(`打錢位標籤已改成獵殺流動性（${labs.filter(x => /獵殺流動性/.test(x)).length} 處）`,
          labs.some(x => /獵殺流動性/.test(x)) && !labs.some(x => /打钱位|打錢位/.test(x)));
  }
  if (cf) {
    cf.value = "3"; cf.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
    const c3 = rows().length;
    check("共振次數篩選生效", c3 <= nHits);
    cf.value = "0"; cf.dispatchEvent(new w.Event("change", { bubbles: true }));
    await new Promise(r => setTimeout(r, 400));
  }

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

  // 籌碼箱體線（chip_top/mid/lo）應只屬於 chip 圖層：關掉它 markLine 要少 3 條
  const chipHit = res.hits.find(h => (h.marks || []).some(m => /^chip_(top|mid|lo)/i.test(String(m.label || ""))));
  if (chipHit) {
    const ctr = rows().find(x => x.dataset.id === chipHit.id);
    if (ctr) { ctr.dispatchEvent(new w.MouseEvent("click", { bubbles: true })); await new Promise(r => setTimeout(r, 1200)); }
    const allOn = () => { doc.querySelectorAll("#layerBox input").forEach(c => { c.checked = true; });
      doc.querySelectorAll("#layerBox input")[0].dispatchEvent(new w.Event("change", { bubbles: true })); };
    const toggle = (layer, on) => { const c = [...doc.querySelectorAll("#layerBox input")].find(x => x.dataset.layer === layer);
      if (!c) return false; c.checked = on; c.dispatchEvent(new w.Event("change", { bubbles: true })); return true; };
    allOn(); await new Promise(r => setTimeout(r, 900));
    const onN = ((w.__opts.series.find(s => s.type === "candlestick") || {}).markLine || {}).data.length || 0;
    check("chip 圖層開關存在", toggle("chip", false));
    await new Promise(r => setTimeout(r, 900));
    const offN = ((w.__opts.series.find(s => s.type === "candlestick") || {}).markLine || {}).data.length || 0;
    check(`chip 只影響 chip 圖層（開 ${onN} 條 → 關 ${offN} 條）`, onN - offN >= 3);
    toggle("chip", true); await new Promise(r => setTimeout(r, 600));
    // 重新選回原本那條，後續檢查照舊
    if (tr) { tr.dispatchEvent(new w.MouseEvent("click", { bubbles: true })); await new Promise(r => setTimeout(r, 1200)); }
  }

  // 深連結：#sym=<代碼> 應直接选中該股並畫圖（Discord 裡可以直接貼到某檔）
  {
    const sym = res.hits[0].symbol;
    const dom2 = await JSDOM.fromURL(`${BASE}#sym=${encodeURIComponent(sym)}`, {
      runScripts: "dangerously", pretendToBeVisual: true,
      beforeParse(window) {
        window.fetch = (u, ...rest) => fetch(new URL(String(u), BASE).href, ...rest);
        window.__opts = null;
        window.echarts = { init: () => ({ setOption(o) { window.__opts = o; }, resize() {},
          getDom() { return window.document.getElementById("kchart"); } }) };
      },
    });
    const w2 = dom2.window; await new Promise(r => setTimeout(r, 1600));
    const sel = w2.document.querySelector("#tbody tr.sel");
    check(`深連結 #sym=${sym} 自動選取`, !!sel && sel.textContent.includes(sym));
    check("深連結會畫圖", !!(w2.__opts && w2.__opts.series && w2.__opts.series.length));
    // 不要 dom2.window.close()：頁面還有 in-flight 的 fetch，關掉視窗會讓非同步回呼拿到
    // undefined document，node 直接崩（之前那個 TypeError 就是這樣來的）。
  }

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
