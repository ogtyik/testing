# -*- coding: utf-8 -*-
"""
把 payload 渲染成單一 HTML。版面：總覽 / 港股 / 美股 / A股 四個分頁，
每個市場各自一組陰陽燭與寬度圖，兩邊不共用時間軸。
方法與限制只寫在 README，頁面不再提供「方法」分頁。
"""
import html
import json
from datetime import datetime, timedelta, timezone

from style import CSS, JS


def hkt_label(s):
    """相容舊 payload：UTC 字串一律換算成香港時間再顯示。"""
    s = (s or "").strip()
    if not s or "UTC" not in s:
        return s
    try:
        dt = datetime.strptime(s.replace("UTC", "").strip(), "%Y-%m-%d %H:%M")
        dt = dt.replace(tzinfo=timezone.utc) + timedelta(hours=8)
        return dt.strftime("%Y-%m-%d %H:%M HKT")
    except ValueError:
        return s


def esc(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def pct(v, d=1, signed=True):
    if v is None:
        return "n/a"
    return f"{v:+.{d}f}%" if signed else f"{v:.{d}f}%"


def num(v, d=2):
    if v is None:
        return "n/a"
    return f"{v:,.{d}f}"


def intc(v):
    return "n/a" if v is None else f"{int(v):,}"


def stat(label, value, note="", cls=""):
    return (f'<div class="stat"><div class="k">{esc(label)}</div>'
            f'<div class="v {cls}">{value}</div>'
            f'<div class="n">{note}</div></div>')


def candle_card(mkey, m, idx):
    sym = idx["sym"]
    good = idx.get("above")
    proxy = (f'<span class="chip">{esc(idx["proxy"])}</span>'
             if idx.get("proxy") else "")
    return f"""
    <div class="candle-card">
      <div class="cd-head">
        <b>{esc(idx['name'])}</b><span class="sym">{esc(sym)}</span>
        <span class="px">{num(idx['last'])}</span>
      </div>
      <div class="cd-sub">
        <span class="{'up' if (idx['pct'] or 0) >= 0 else 'down'}">{pct(idx['pct'], 2)}</span>
        <span>MA{m['ma_long']} {num(idx['ma'])}</span>
        <span class="{'up' if (idx['dist'] or 0) >= 0 else 'down'}">距 {pct(idx['dist'], 1)}</span>
        <span class="chip {'pos' if good else ''}">{'站上均線' if good else '跌破均線'}</span>
        {proxy}
      </div>
      <div class="cd-host" data-market="{mkey}" data-sym="{esc(sym)}"></div>
      <div class="cd-readout">—</div>
    </div>"""


SECTOR_SHORT = {
    "Consumer Discretionary": "Cons Disc",
    "Consumer Staples": "Cons Staples",
    "Communication Services": "Comm Svcs",
    "Information Technology": "Info Tech",
    "Health Care": "Health Care",
    "Basic Materials": "Materials",
    "Real Estate": "Real Estate",
    "Financial": "Financials",
    "Financials": "Financials",
    "Industrials": "Industrials",
    "Technology": "Technology",
    "Energy": "Energy",
    "Utilities": "Utilities",
    "Telecommunications": "Telcos",
}


def table(rows, ma_long, mkey=None, clickable=None):
    if not rows:
        return '<div class="sub">沒有可用樣本</div>'
    has_sec = any(r.get("sector") for r in rows)
    body = []
    for r in rows:
        can = bool(clickable and r["sym"] in clickable)
        attrs = (f' class="rowk" data-market="{esc(mkey)}" data-sym="{esc(r["sym"])}"'
                 if can else "")
        sec_cell = (f'<td class="mut sec">'
                    f'{esc(SECTOR_SHORT.get(r.get("sector") or "", r.get("sector") or ""))}</td>'
                    if has_sec else "")
        body.append(
            f"<tr{attrs}>"
            f'<td class="name">{esc(r["name"])}<span class="mut"> · {esc(r["sym"])}</span></td>'
            f"{sec_cell}"
            f'<td>{num(r["close"])}</td>'
            f'<td class="{"up" if (r["pct"] or 0) >= 0 else "down"}">{pct(r["pct"], 2)}</td>'
            f'<td class="mut">{num(r["ma"])}</td>'
            f'<td class="{"up" if r["dist"] >= 0 else "down"}">{pct(r["dist"], 1)}</td>'
            "</tr>")
    head = "<th>名稱</th>" + ("<th>行業</th>" if has_sec else "") + \
           "<th>收盤</th><th>當日</th><th>均線</th><th>距離</th>"
    return ('<div class="tbl-scroll"><table><thead><tr>' + head +
            "</tr></thead><tbody>" + "".join(body) + "</tbody></table></div>")


CP_WINDOW_LABELS = {"1y": "1 年", "3y": "3 年", "10y": "10 年"}
CP_SERIES_ORDER = ["vix", "spread", "spx"]


def credit_panel_block(mkey, m):
    """美股信用面板：VIX（左軸）、S&P 500（右軸）、CCC 利差（獨立右軸）。

    三條線各自獨立縮放，避免量級差異把利差壓扁；下拉切 1／3／10 年，
    下面的 checkbox 獨立選要顯示哪幾條線；無資料時整塊隱藏。
    """
    cp = m.get("credit_panel")
    if not cp or not cp.get("series"):
        return ""
    windows = cp.get("windows") or {}
    default = cp.get("default_window", "10y")
    opts = "".join(
        f'<option value="{esc(k)}"{" selected" if k == default else ""}>'
        f'{esc(CP_WINDOW_LABELS.get(k, k))}</option>'
        for k in ("1y", "3y", "10y") if k in windows)
    checks = []
    series = cp["series"]
    for key in CP_SERIES_ORDER:
        sr = series.get(key)
        if not sr:
            continue
        checks.append(
            f'<label class="cp-toggle"><input type="checkbox" class="cp-toggle-in" '
            f'data-key="{esc(key)}" checked><i></i>{esc(sr.get("name") or key)}</label>')
    return f"""
      <div class="sec-head" style="margin-top:30px"><h2>{esc(m['label'])} · 信用利差 / VIX / S&P 500</h2>
        <span class="note">VIX 左軸、S&P 500 右軸、信用利差獨立右軸，三線各自縮放；下方可切換區間與顯示序列</span></div>
      <div class="panel">
        <div class="cp-controls" data-market="{esc(mkey)}">
          <select class="cp-window">{opts}</select>
          <span class="cp-checks">{''.join(checks)}</span>
        </div>
        <div id="chart-{esc(mkey)}-credit"></div>
      </div>"""


def reading_card(m):
    rd = m.get("interpret") or {}
    if not rd.get("verdict"):
        return ""
    pts = "".join(f"<li>{esc(x)}</li>" for x in (rd.get("points") or []))
    return f"""
    <div class="read-card {esc(rd.get('tone') or 'neutral')}">
      <div class="rc-head"><span class="rc-tag">寬度解讀</span>
        <span class="rc-verdict">{esc(rd['verdict'])}</span></div>
      <ul class="rc-list">{pts}</ul>
    </div>"""


def market_pane(mkey, m):
    s = m["stats"]
    ma = m["ma_long"]
    candle_syms = set((m.get("candles") or {}).keys())
    idx_cards = "".join(candle_card(mkey, m, i) for i in m["indices"]) or \
        '<div class="sub">指數走勢抓取失敗，只顯示寬度數據。</div>'

    kpis = "".join([
        stat(f"站上 MA{ma}", pct(s.get("pct_ma"), 1, False),
             f'20 日前 {pct(s.get("pct_ma_prev20"), 1, False)}'
             f'（{pct(s.get("pct_ma_chg20"), 1)}）',
             "up" if (s.get("pct_ma") or 0) >= 50 else "down"),
        stat("站上 MA50", pct(s.get("pct_ma50"), 1, False),
             f"樣本 {intc(s.get('n_latest'))} 檔"),
        stat("全市場漲／跌", f"{intc(s.get('market_adv'))} / {intc(s.get('market_dec'))}",
             f"上漲占比 {pct(s.get('adv_ratio'), 1, False)}"),
        stat("52 週新高／低", f"{intc(s.get('nh'))} / {intc(s.get('nl'))}",
             f"新高占比 {pct(s.get('pct_nh'), 1, False)}　分母 {intc(s.get('n_hl'))} 檔（滿 250 根）"),
        stat("A/D 淨漲跌（20 日）", pct(s.get("ad_pct20"), 1),
             "日均佔樣本 " + f"{intc(s.get('n_latest'))} 檔"
             + (f"｜20 日累計 {int(s.get('ad_line_chg20') or 0):+,}"
                if s.get("ad_line_chg20") is not None else ""),
             "up" if (s.get("ad_pct20") or 0) >= 0 else "down"),
        stat("McClellan", num(s.get("mcclellan"), 1),
             "19 EMA − 39 EMA", "up" if (s.get("mcclellan") or 0) >= 0 else "down"),
    ])

    sector_block = ""
    if m.get("sectors"):
        sector_block = f"""
      <div class="sec-head"><h2>行業寬度</h2>
        <span class="note">各行業樣本中站上 MA{ma} 的比例，右側為 50% 分界</span></div>
      <div class="panel"><div id="chart-{mkey}-sector"></div></div>"""
    elif m.get("sector_etf"):
        n_etf = len(m["sector_etf"])
        sector_block = f"""
      <div class="sec-head"><h2>行業強度（ETF 代理）</h2>
        <span class="note">A 股沒有穩定行業欄，改用 {n_etf} 檔行業／主題 ETF 的復權收盤；
          條長為距 MA{ma} 的偏離，右側為當日與 20 日漲跌，由上而下由強到弱</span></div>
      <div class="panel"><div id="chart-{mkey}-secetf"></div></div>"""
    else:
        sector_block = f"""
      <div class="note">港交所證券清單沒有行業欄，港股不做行業拆分；
        行業寬度只適用於美股（來源為 Nasdaq screener 的 sector 欄位）。</div>"""

    warn = ""
    if m.get("divergence"):
        warn = ('<div class="warn"><b>指數與寬度背離：</b>'
                f'基準指數仍在 MA{ma} 之上，但只有 {pct(s.get("pct_ma"), 1, False)} 的樣本站在均線上。'
                "這種組合通常代表漲勢集中在少數權值股，參與度在收窄。</div>")

    return f"""
    <section class="pane" id="pane-{mkey}">
      {reading_card(m)}

      <div class="sec-head"><h2>{esc(m['label'])} · 指數位置</h2>
        <span class="note">陰陽燭為原始價，藍線為 MA{ma}；資料截止 {esc(s.get('as_of'))}</span></div>
      <div class="grid-3">{idx_cards}</div>

      {credit_panel_block(mkey, m)}

      <div class="sec-head" style="margin-top:30px"><h2>{esc(m['label'])} · 關鍵讀數</h2>
        <span class="note">樣本池 {intc(s.get('n_latest'))} 檔；全市場共 {intc(s.get('listed_total'))} 檔</span></div>
      <div class="stat-row">{kpis}</div>
      {warn}

      <div class="sec-head" style="margin-top:30px"><h2>站上長均線比例</h2>
        <span class="note">琥珀為 MA{ma}、藍線為 MA50；虛線 40 / 60 為強弱分界</span></div>
      <div class="panel"><div id="chart-{mkey}-pct"></div>
        <div class="legend">
          <span><i style="background:var(--accent)"></i>站上 MA{ma}</span>
          <span><i style="background:var(--blue)"></i>站上 MA50</span>
          <span>高於 60% 為普漲，低於 40% 為普跌</span>
        </div>
      </div>

      <div class="grid-2" style="margin-top:16px">
        <div class="panel"><div class="sub" style="margin:0 0 6px">每日上漲家數佔比（上漲 ÷ 上漲＋下跌）</div>
          <div id="chart-{mkey}-adv"></div>
          <div class="legend"><span><i style="background:var(--accent)"></i>50% 以上＝上漲家數佔優</span>
            <span><i style="background:var(--down);opacity:.55"></i>50% 以下＝下跌家數佔優</span>
            <span>虛線 80% 偏強、20% 偏弱；50% 為漲跌持平</span></div></div>
        <div class="panel"><div class="sub" style="margin:0 0 6px">A/D Line（累計漲跌差）</div>
          <div id="chart-{mkey}-ad"></div>
          <div class="legend"><span>窗口第一天為 0，向上代表上漲家數持續多於下跌</span></div></div>
      </div>

      <div class="grid-2" style="margin-top:16px">
        <div class="panel"><div class="sub" style="margin:0 0 6px">McClellan Oscillator</div>
          <div id="chart-{mkey}-mcc"></div>
          <div class="legend"><span>零軸上方為短線動能偏多，持續負值代表賣壓未消化</span></div></div>
        <div class="panel"><div class="sub" style="margin:0 0 6px">樣本池分布</div>
          <div class="kv" style="margin-top:10px">
            <span>窗口最低 <b>{pct(s.get('pct_ma_min'), 1, False)}</b></span>
            <span>窗口最高 <b>{pct(s.get('pct_ma_max'), 1, False)}</b></span>
            <span>目前 <b>{pct(s.get('pct_ma'), 1, False)}</b></span>
          </div>
          <div class="sub">{esc(s.get('sector_note') or '')}</div>
        </div>
      </div>

      {sector_block}

      <div class="sec-head" style="margin-top:30px"><h2>個股距離均線</h2>
        <span class="note">以復權收盤計算，僅列樣本池；點擊任一列可看該檔 K 線</span></div>
      <div class="grid-2">
        <div class="panel"><div class="sub" style="margin:0 0 8px">最強 15 檔（距 MA{ma} 最遠）</div>
          {table(m.get('table'), ma, mkey, candle_syms)}</div>
        <div class="panel"><div class="sub" style="margin:0 0 8px">最弱 15 檔（跌破 MA{ma} 最遠）</div>
          {table(m.get('table_bottom'), ma, mkey, candle_syms)}</div>
      </div>
    </section>"""


def overview_card(mkey, m):
    s = m["stats"]
    idx = (m.get("indices") or [{}])[0]
    return f"""
    <div class="summary-card">
      <div class="headline">
        <b>{esc(m['label'])}</b>　{esc(idx.get('display') or idx.get('name') or '')}
        <b>{num(idx.get('last'))}</b>
        <span class="{'up' if (idx.get('pct') or 0) >= 0 else 'down'}">{pct(idx.get('pct'), 2)}</span>
        ｜ 站上 MA{m['ma_long']} <b>{pct(s.get('pct_ma'), 1, False)}</b>
        ｜ 全市場漲 {intc(s.get('market_adv'))} / 跌 {intc(s.get('market_dec'))}
      </div>
      <div class="rc-line">{esc((m.get('interpret') or {}).get('verdict') or '')}</div>
      <div id="spark-{mkey}" style="margin-top:10px"></div>
      <div class="stat-row">
        {stat('寬度 20 日變化',
              f"{s.get('pct_ma_chg20'):+.1f}%" if s.get('pct_ma_chg20') is not None else 'n/a',
              '站上長均線比例', 'up' if (s.get('pct_ma_chg20') or 0) >= 0 else 'down')}
        {stat('52 週新高／低', f"{intc(s.get('nh'))} / {intc(s.get('nl'))}",
              f"樣本池 {intc(s.get('n_hl'))} 檔可比（滿 250 根）")}
        {stat('McClellan', num(s.get('mcclellan'), 1), '19 EMA − 39 EMA',
              'up' if (s.get('mcclellan') or 0) >= 0 else 'down')}
      </div>
      <div style="margin-top:12px">
        <button class="tab-link" data-goto="{mkey}">查看{m['label']}明細 →</button>
      </div>
    </div>"""


def render(payload):
    meta = payload["meta"]
    keys = [k for k in ("hk", "us", "cn") if k in payload]
    nav_sector = meta.get("nav_sector") or ""
    nav = ('<span class="report-nav">'
           + (f'<a href="{esc(nav_sector)}">板塊輪動</a>' if nav_sector else "")
           + '<a class="on" href="#">市場寬度</a></span>')

    tabs = '<button class="tab on" data-tab="overview">總覽</button>'
    for k in keys:
        tabs += f'<button class="tab" data-tab="{k}">{esc(payload[k]["label"])}</button>'

    cards = "".join(overview_card(k, payload[k]) for k in keys)

    warns = ""
    if meta.get("warnings"):
        items = "".join(f"<li>{esc(w)}</li>" for w in meta["warnings"][:8])
        warns = f'<div class="warn"><b>本次抓取提示</b><ul>{items}</ul></div>'

    panes = "".join(market_pane(k, payload[k]) for k in keys)

    payload_json = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="zh-Hant" data-theme="dark">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>市場寬度 · 港股／美股／A股 · {esc(meta.get('as_of'))}</title>
<style>{CSS}</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="head-row">
      <div class="seal">寬度</div>
      <div class="title-block">
        <h1>市場寬度{nav}</h1>
        <div class="subtitle">港股 MA250 · 美股 MA200 · A股 MA250　｜　資料截止 <b>{esc(meta.get('as_of'))}</b>
          　｜　產生於 {esc(hkt_label(meta.get('generated')))}
          <span class="mut">（香港時間 UTC+8）</span></div>
        <div class="mode-badge">MARKET BREADTH</div>
      </div>
      <div class="toolbar" style="display:flex;gap:10px;align-items:center">
        <label class="theme-pick">
          <select id="theme-sel" aria-label="主題">
            <option value="dark">☾ 黑夜</option>
            <option value="gold">✦ 暗金</option>
            <option value="neon">⚡ 霓虹</option>
            <option value="light">☀ 白日</option>
          </select>
        </label>
      </div>
    </div>
    <div class="head-rule"></div>
  </header>

  <nav class="tabbar">{tabs}</nav>

  <main>
    <section class="pane on" id="pane-overview">
      <div class="sec-head"><h2>三個市場一起看</h2>
        <span class="note">港股、美股、A 股交易日不同，圖表分開繪製，不共用時間軸</span></div>
      <div class="grid-3">{cards}</div>
      {warns}
      <div class="note">
        <b>怎麼讀：</b>先看「站上長均線比例」的方向，再看 A/D Line 的斜率是否同向。
        指數創新高但寬度下滑，通常是少數權值股撐盤；指數橫盤但寬度回升，往往是下一波輪動的起點。
      </div>
    </section>

    {panes}
  </main>

  <footer>
    本頁由自動化流程產生，資料截止 {esc(meta.get('as_of'))}；所有時間均為香港時間（UTC+8）。數值可從
    <code>data/latest.json</code> 重算，指標定義與已知限制見倉庫 README。頁面只描述市場結構，不含投資建議。
  </footer>
</div>

<div class="modal" id="kline-modal" aria-hidden="true">
  <div class="modal-box">
    <div class="modal-head">
      <b id="km-title">—</b><span class="mut" id="km-sub"></span>
      <button class="modal-x" id="km-close" aria-label="關閉">✕</button>
    </div>
    <div class="cd-host" id="km-host"></div>
    <div class="cd-readout">—</div>
  </div>
</div>
<script id="payload" type="application/json">{payload_json}</script>
<script>{JS}</script>
</body>
</html>"""