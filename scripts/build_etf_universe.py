#!/usr/bin/env python3
"""ETF 股票池構建器（月更）。

讀 config/etf_universe.json：
- A股上市的港股通 ETF：由東方財富 fundf10 自動抓最新一期前 N 大持股（季報披露）
- 港股本地 ETF：用 static_holdings 手動填（留空＝跳過）

各 ETF 持股去重後輸出：
- data/universe/momentum_universe.csv   symbol,name,sector（掃描池）
- data/universe/etf_sector_map.json     symbol → {sector, sectors, etfs, weight}（報告篩選用）
- data/universe/etf_holdings.json       etf code → {name, sector, holdings}（ETF 板塊 basket 用）

用法：
  python scripts/build_etf_universe.py --if-stale-days 25   # 池檔案舊過 25 日先重建（CI 用）
  python scripts/build_etf_universe.py --force              # 強制重建
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
FUND_URL = ("https://fundf10.eastmoney.com/FundArchivesDatas.aspx"
            "?type=jjcc&code={code}&topline=10&year=&month=&rt={rt}")


def log(msg):
    print(f"[universe] {msg}", file=sys.stderr)


def normalize_symbol(code: str) -> str:
    digits = re.sub(r"\D", "", str(code))
    if len(digits) != 5:
        # 港股通 ETF 持股應係 5 位港股代碼；6 位（A股）等唔合法代碼唔收
        raise ValueError(f"唔合法港股代碼（須 5 位數字）：{code}")
    return digits + ".HK"


def map_age_days(map_path: Path):
    """用 etf_sector_map.json 入面嘅 built_at 計年齡（日）。

    唔可用 file mtime：CI 嘅 actions/checkout 會將所有檔案 mtime 重置為 checkout
    嗰一刻，age 永遠≈0，--if-stale-days 會永遠跳過重建。built_at 先係可信來源。
    讀唔到 built_at 回傳 None（視為陳舊）。
    """
    try:
        data = json.loads(map_path.read_text(encoding="utf-8"))
        built = dt.datetime.fromisoformat(str(data.get("built_at", "")).replace("Z", "+00:00"))
        return (dt.datetime.now(dt.timezone.utc) - built).days
    except (ValueError, OSError, TypeError):
        return None


def parse_fundf10_holdings(raw: str, top: int):
    """解析 fundf10 持股明細 HTML。回傳 [(symbol, name, weight_pct)] 同 as_of 日期。

    只解析第一個 boxitem（最新一期季報）的主持股表；
    佔淨值比例欄必須是合法百分數（隔開另一張「持倉市值明細」表的雜行）。
    """
    blocks = raw.split("<div class='boxitem")
    if len(blocks) < 2:
        raise RuntimeError("fundf10 無持股區塊")
    block = blocks[1]
    tables = block.split("<table")
    if len(tables) < 2:
        raise RuntimeError("fundf10 無持股表")
    table = "<table" + tables[1]
    out = []
    seen = set()
    date_m = re.search(r"截止至：<font class='px12'>([\d-]+)</font>", block)
    as_of = date_m.group(1) if date_m else ""
    for row_m in re.finditer(r"<tr>(.*?)</tr>", table, re.S):
        row = row_m.group(1)
        tds = [re.sub(r"<[^>]+>", "", td).strip()
               for td in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(tds) < 7:
            continue
        code_m = re.fullmatch(r"(\d{5})", tds[1])
        if not code_m:
            continue
        weight_m = re.fullmatch(r"(\d+(?:\.\d+)?)%", tds[6])
        if not weight_m:
            continue
        sym = normalize_symbol(tds[1])
        if sym in seen:
            continue
        seen.add(sym)
        out.append((sym, tds[2], float(weight_m.group(1))))
        if len(out) >= top:
            break
    if not out:
        raise RuntimeError("fundf10 解析後 0 筆持股")
    return out, as_of


def fetch_holdings_fundf10(code: str, top: int):
    """東方財富 fundf10 持股明細（網絡抓取＋解析）。"""
    url = FUND_URL.format(code=code, rt=int(time.time() * 1000))
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Referer": f"https://fundf10.eastmoney.com/ccmx_{code}.html",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
    out, as_of = parse_fundf10_holdings(raw, top)
    return out, as_of


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(REPO / "config" / "etf_universe.json"))
    ap.add_argument("--outdir", default=str(REPO / "data" / "universe"))
    ap.add_argument("--if-stale-days", type=int, default=0,
                    help="輸出檔案舊於此天數才重建（0＝always）")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--top", type=int, default=0, help="覆蓋 config 的 top_holdings")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    csv_path = outdir / "momentum_universe.csv"
    map_path = outdir / "etf_sector_map.json"
    if not args.force and args.if_stale_days > 0:
        # 三份產物都要新先跳過；任何一份缺失/陳舊就重建。
        # 年齡用檔案入面嘅 built_at 計（唔用 mtime：CI checkout 會重置 mtime）
        age_map = map_age_days(map_path)
        age_hold = map_age_days(outdir / "etf_holdings.json")
        if (csv_path.exists()
                and age_map is not None and age_map <= args.if_stale_days
                and age_hold is not None and age_hold <= args.if_stale_days):
            log(f"股票池 built_at 僅 {age_map} 日，跳過重建")
            return 0
        if not csv_path.exists() or age_map is None or age_hold is None:
            log("股票池檔案缺失或 built_at 不可讀，重建")

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    top = args.top or int(cfg.get("top_holdings", 10))

    pool = {}          # symbol -> {name, sector, sectors, etfs, weight}
    etf_stats = []
    etf_holdings = {}  # etf code -> {name, sector, holdings:[{sym,name,weight}]}
    for etf in cfg.get("etfs", []):
        sector = etf.get("sector", "")
        code = str(etf.get("code", ""))
        name = etf.get("name", "")
        market = (etf.get("market") or "SH").upper()
        holdings = None
        as_of = ""
        if market == "HK":
            static = etf.get("static_holdings") or []
            if static:
                try:
                    holdings = [(normalize_symbol(h["code"]), h.get("name", ""),
                                 float(h.get("weight", 0))) for h in static]
                except (ValueError, KeyError, TypeError) as e:
                    log(f"警告：{code} {name} static_holdings 格式錯誤，跳過：{e}")
                    etf_stats.append({"code": code, "name": name, "count": 0, "error": str(e)})
                    continue
                as_of = etf.get("static_as_of", "static")
            else:
                log(f"跳過 {code} {name}：港股本地 ETF 冇 static_holdings")
                etf_stats.append({"code": code, "name": name, "count": 0, "skipped": True})
                continue
        else:
            try:
                holdings, as_of = fetch_holdings_fundf10(code, top)
            except Exception as e:  # noqa: BLE001
                log(f"警告：{code} {name} 持股抓取失敗：{e}")
                etf_stats.append({"code": code, "name": name, "count": 0, "error": str(e)})
                continue
        log(f"{code} {name}：{len(holdings)} 筆（截至 {as_of or 'unknown'}）")
        etf_stats.append({"code": code, "name": name, "count": len(holdings),
                          "as_of": as_of, "sector": sector})
        etf_holdings[code] = {
            "name": name, "sector": sector, "as_of": as_of,
            "holdings": [{"sym": s, "name": n, "weight": w} for s, n, w in holdings],
        }
        for sym, stock_name, weight in holdings:
            entry = pool.setdefault(sym, {"name": stock_name, "sector": sector,
                                          "sectors": [], "etfs": [], "weight": 0.0})
            if sector not in entry["sectors"]:
                entry["sectors"].append(sector)
            etf_label = f"{code}({name})" if market == "SH" else f"{code} HK({name})"
            if etf_label not in entry["etfs"]:
                entry["etfs"].append(etf_label)
            entry["weight"] = max(entry["weight"], weight)

    if not pool:
        log("錯誤：股票池為空（所有 ETF 都失敗），保留舊檔案唔覆蓋")
        return 2

    outdir.mkdir(parents=True, exist_ok=True)
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["symbol", "name", "sector"])
        for sym in sorted(pool):
            w.writerow([sym, pool[sym]["name"], pool[sym]["sector"]])
    sector_map = {sym: {"sector": v["sector"], "sectors": v["sectors"],
                        "etfs": v["etfs"], "weight": v["weight"]}
                  for sym, v in sorted(pool.items())}
    map_path.write_text(json.dumps({"built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                    "benchmark": cfg.get("benchmark", "2800.HK"),
                                    "stocks": sector_map},
                                   ensure_ascii=False, indent=1), encoding="utf-8")
    holdings_path = outdir / "etf_holdings.json"
    holdings_path.write_text(json.dumps({"built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                                         "benchmark": cfg.get("benchmark", "2800.HK"),
                                         "etfs": etf_holdings},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
    multi = sum(1 for v in pool.values() if len(v["sectors"]) > 1)
    ok_n = sum(1 for s in etf_stats if s.get("count"))
    fail_n = sum(1 for s in etf_stats if s.get("error") or s.get("skipped"))
    log(f"完成：{len(pool)} 檔去重股票（{multi} 檔跨板塊）→ {csv_path.name} + {map_path.name}"
        f"｜ETF {ok_n} 隻成功 / {fail_n} 隻失敗或跳過")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())