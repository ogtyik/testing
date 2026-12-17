#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ETF 持倉股票池生成器（月更）

攞每檔主題 ETF 嘅前 N 大持倉（預設 10），去重後做動量掃描股票池：
  - data/universe/momentum_universe.csv  → 掃描器 --universe-file（掃描池）
  - data/universe/etf_sector_map.json    → build_report --sector-map（股票表板塊標籤＋篩選）

數據源：stockanalysis.com 嘅 ETF holdings 頁面（HTML 表格解析，實測可用）。
非美股掛牌（例如 TYO:6861、SWX:ABBN 呢類帶交易所前綴嘅）會篩走。

降級處理：
  - 單一 ETF 失敗 → 跳過並記錄，其余照常
  - 全部失敗 → 保留舊檔案，退出碼 1（CI 會降級用committed池／共享池）
  - --if-stale-days N：现有池檔案嘅 generated_on 喺 N 日內就跳過重建（CI 月更判斷用）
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
ROOT = HERE.parent
CONFIG_PATH = ROOT / "config" / "etf_universe.yaml"
OUT_DIR = ROOT / "data" / "universe"

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36")
US_SYMBOL_RE = re.compile(r"^[A-Z][A-Z\-\.]{0,9}$")


def load_etf_config():
    import yaml
    with CONFIG_PATH.open(encoding="utf-8") as f:
        cfg = yaml.safe_load(f) or {}
    return cfg.get("etfs") or [], (cfg.get("settings") or {})


def fetch_html(url: str, timeout: int = 25) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read().decode("utf-8", errors="replace")


def parse_holdings(html: str, top_n: int):
    """解析 holdings 表格 → [(symbol, name, weight)]，只留美股掛牌，取前 top_n。"""
    tbl = re.search(r"<table.*?</table>", html, re.S)
    if not tbl:
        return []
    out = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", tbl.group(0), re.S):
        cells = [re.sub(r"<[^>]+>", "", c).strip()
                 for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)]
        if len(cells) < 4:
            continue
        no, symbol, name, weight_s = cells[0], cells[1], cells[2], cells[3]
        if not no.isdigit():          # 跳過表頭
            continue
        symbol = symbol.strip().upper()
        if ":" in symbol or not US_SYMBOL_RE.match(symbol):
            continue                  # 非美股掛牌（TYO:6861 等）
        wm = re.search(r"([\d.]+)", weight_s)
        weight = float(wm.group(1)) if wm else 0.0
        out.append((symbol, name, weight))
        if len(out) >= top_n:
            break
    return out


def main():
    ap = argparse.ArgumentParser(description="ETF 持倉股票池生成器")
    ap.add_argument("--if-stale-days", type=int, default=0,
                    help="现有池檔案喺呢只天數內就跳過重建（0= always rebuild）")
    ap.add_argument("--top-n", type=int, default=0, help="覆蓋每檔 ETF 嘅前 N 大持倉")
    args = ap.parse_args()

    etfs, settings = load_etf_config()
    top_n = args.top_n or int(settings.get("top_n", 10))
    csv_path = OUT_DIR / "momentum_universe.csv"
    map_path = OUT_DIR / "etf_sector_map.json"

    # 月更判斷：池檔案未过期就跳過
    if args.if_stale_days > 0 and csv_path.exists() and map_path.exists():
        try:
            blob = json.loads(map_path.read_text(encoding="utf-8"))
            gen = dt.date.fromisoformat(blob.get("generated_on", "1970-01-01"))
            age = (dt.date.today() - gen).days
            if age <= args.if_stale_days:
                print(f"[INFO] 池檔案只係 {age} 日前生成（≤{args.if_stale_days}），跳過重建")
                return 0
        except (ValueError, OSError, TypeError):
            pass

    holdings = {}   # symbol -> {name, sector, etf, weight}
    ok_etfs, fail_etfs = [], []
    for item in etfs:
        sym = str(item.get("symbol", "")).upper()
        name = item.get("name", "")
        if not sym:
            continue
        url = f"https://stockanalysis.com/etf/{sym}/holdings/"
        try:
            rows = parse_holdings(fetch_html(url), top_n)
        except Exception as e:  # noqa: BLE001
            print(f"[WARN] {sym}（{name}）持倉抓取失敗：{e}", file=sys.stderr)
            fail_etfs.append(sym)
            continue
        if not rows:
            print(f"[WARN] {sym}（{name}）解析到 0 個美股持倉", file=sys.stderr)
            fail_etfs.append(sym)
            continue
        ok_etfs.append(sym)
        for symbol, hname, weight in rows:
            prev = holdings.get(symbol)
            # 同一股票喺多檔 ETF：留權重最高嗰個（板塊歸屬最有代表性）
            if prev is None or weight > prev["weight"]:
                holdings[symbol] = {"name": hname, "sector": name,
                                    "etf": sym, "weight": weight}
        time.sleep(0.4)

    if not holdings:
        print("[ERROR] 全部 ETF 失敗，保留舊池檔案", file=sys.stderr)
        return 1

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    # CSV：掃描器股票池
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Symbol", "name", "etf_symbol", "sector", "weight"])
        for symbol in sorted(holdings):
            h = holdings[symbol]
            w.writerow([symbol, h["name"], h["etf"], h["sector"], h["weight"]])
    # JSON：板塊映射（報告用）
    map_blob = {
        "generated_on": dt.date.today().isoformat(),
        "etfs_ok": ok_etfs,
        "etfs_failed": fail_etfs,
        "stock_count": len(holdings),
        "map": {s: {"sector": h["sector"], "etf": h["etf"],
                    "name": h["name"], "weight": h["weight"]}
                for s, h in holdings.items()},
    }
    map_path.write_text(json.dumps(map_blob, ensure_ascii=False, indent=1),
                        encoding="utf-8")
    print(f"[INFO] 池建成：{len(ok_etfs)}/{len(etfs)} 檔 ETF 成功，"
          f"{len(holdings)} 隻去重股票 → {csv_path.name} + {map_path.name}")
    if fail_etfs:
        print(f"[WARN] 失敗 ETF：{', '.join(fail_etfs)}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())