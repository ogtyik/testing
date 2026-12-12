# -*- coding: utf-8 -*-
"""
主題板塊：ETF 清單、前 N 大持倉、股票→主題映射。

為什麼需要
  核心板塊只有 11 檔，回答「錢在大類之間怎麼走」；主題板塊回答「錢在題材之間怎麼走」。
  個股動能表若只用核心板塊標籤，篩選時看不到「中概互聯網」「水資源」這種題材分組，
  也無法從題材回推成分股。

資料源
  持倉：stockanalysis.com 的 ETF holdings 頁（前 10 大，只留美股掛牌）。
        失敗或過期（> max_age_days）才重抓，快取在 data/theme_holdings.json（可 commit，CI 不必每次抓）。
  價格：由 L1 一併抓（Nasdaq 優先、Yahoo 備援），本模組不碰價格。

股票→主題的歸屬規則
  同一檔股票出現在多個主題時，取「權重最高」的那個主題（與原版一致）。
  只在有持倉的 ETF（holdings=true）才產生映射；LITE / MU 這種個股型題材不產生持倉映射。
"""
import json
import os
import re
import sys
import time
import urllib.request
from datetime import date

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(ROOT, "config", "themes.json")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
US_SYMBOL_RE = re.compile(r"^[A-Z][A-Z.\-]{0,9}$")
CACHE_NAME = "theme_holdings.json"
CACHE_DIR = os.path.join(ROOT, "data")
MAX_AGE_DAYS = int(os.environ.get("THEME_MAX_AGE_DAYS", "25"))


def load_themes():
    with open(CFG, encoding="utf-8") as f:
        cfg = json.load(f)
    return cfg.get("themes") or [], int(cfg.get("top_n_holdings", 10))


def theme_meta():
    themes, _ = load_themes()
    return {t["ticker"]: t for t in themes}


def theme_assetclass():
    themes, _ = load_themes()
    return {t["ticker"]: t.get("assetclass", "etf") for t in themes}


def _rows_of(table_html):
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.S):
        cells = [re.sub(r"<[^>]+>", "", c).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) < 4 or not cells[0].isdigit():
            continue
        sym = cells[1].strip().upper()
        if ":" in sym or not US_SYMBOL_RE.fullmatch(sym):
            continue
        m = re.search(r"([\d.]+)", cells[3])
        if not m:
            continue
        out.append((sym, cells[2], float(m.group(1))))
    return out


def parse_holdings(html, top_n):
    """頁面上可能有多個 table（導航表、比較表…）。取解析出最多有效持股的那張，
    stockanalysis.com 改版加表時不會靜默變成 0 筆。"""
    best = []
    for tbl in re.findall(r"<table.*?</table>", html, re.S):
        rows = _rows_of(tbl)
        if len(rows) > len(best):
            best = rows
    return best[:top_n]


def _fetch_html(url, timeout=25):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def _read_cache(path):
    try:
        with open(path, encoding="utf-8") as f:
            blob = json.load(f)
        age = (date.today() - date.fromisoformat(blob.get("generated_on", "1970-01-01"))).days
        return blob, age
    except (OSError, ValueError, TypeError):
        return None, 10 ** 6


def theme_holdings(force=False):
    """回傳 {"generated_on", "map": {sym: {theme, etf, weight, name}}, "ok", "failed"}。"""
    path = os.path.join(CACHE_DIR, CACHE_NAME)
    blob, age = _read_cache(path)
    if blob and not force and age <= MAX_AGE_DAYS:
        return blob

    themes, top_n = load_themes()
    mapping, ok, failed = {}, [], []
    for t in themes:
        if not t.get("holdings"):
            continue
        sym, name = t["ticker"], t["name"]
        rows = []
        for attempt in range(3):
            try:
                rows = parse_holdings(_fetch_html(
                    f"https://stockanalysis.com/etf/{sym}/holdings/"), top_n)
                if rows:
                    break
            except Exception as e:  # noqa: BLE001
                if attempt == 2:
                    print(f"  [WARN] 主題 {sym}（{name}）持倉失敗：{type(e).__name__}",
                          file=sys.stderr)
                time.sleep(0.6)
        if not rows:
            failed.append(sym)
            continue
        ok.append(sym)
        for hs, hname, w in rows:
            prev = mapping.get(hs)
            if prev is None or w > prev["weight"]:
                mapping[hs] = {"theme": name, "etf": sym, "weight": w, "name": hname}

    if not mapping:
        if blob:
            print("  [WARN] 主題持倉全數失敗，沿用舊快取", file=sys.stderr)
            return blob
        return {"generated_on": "1970-01-01", "map": {}, "ok": [], "failed": failed}

    blob = {"generated_on": date.today().isoformat(), "map": mapping,
            "ok": ok, "failed": failed}
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(blob, f, ensure_ascii=False, separators=(",", ":"))
    print(f"  主題持倉 {len(ok)}/{len(ok) + len(failed)} 檔 ETF、{len(mapping)} 檔去重股票")
    return blob


def theme_symbols(force=False):
    """回傳 (etf_tickers, stock_tickers, holdings_blob)，供 L1 併入價格抓取清單。"""
    ac = theme_assetclass()
    etfs = {t: a for t, a in ac.items() if a == "etf"}
    blob = theme_holdings(force=force)
    stocks = set(blob["map"]) - set(ac)
    return etfs, stocks, blob