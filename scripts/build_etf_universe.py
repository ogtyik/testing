#!/usr/bin/env python3
"""ETF 股票池构建器（月更，港股版 build_etf_universe.py 的 A 股適配）。

读 config/sectors.json（核心＋主題板块 ETF）：
- 每只 ETF 由东方财富 fundf10 自动抓最新一期前 N 大持股（季报披露口径）
- 各 ETF 持股去重（跨板块股票保留多重板块标签）后输出：
  - data/universe/momentum_universe.csv   symbol,name,sector（动量扫描池）
  - data/universe/etf_sector_map.json     symbol → {sector, sectors, etfs, weight}（报告筛选用）

降级：任何 ETF 抓取失败只跳过那只（告警）；全部失败回 exit 2 保留旧档案不覆蓋，
workflow 自动降级用 committed 池（data/universe/momentum_universe.csv 已入 repo）。

用法：
  python scripts/build_etf_universe.py --if-stale-days 25   # 池档案旧过 25 日先重建（CI 用）
  python scripts/build_etf_universe.py --force              # 强制重建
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
PCT_RE = re.compile(r"(\d+(?:\.\d+)?)%")
A_SHARE_CODE_RE = re.compile(r"\d{6}")


def log(msg):
    print(f"[universe] {msg}", file=sys.stderr)


def normalize_symbol(code: str) -> str:
    """A股持股代码一律 6 位数字。ETF 代码本身（5/1 开头基金代码）不收。"""
    digits = re.sub(r"\D", "", str(code))
    if not A_SHARE_CODE_RE.fullmatch(digits):
        raise ValueError(f"不合法 A 股代码（须 6 位数字）：{code}")
    if digits[0] in "51":
        raise ValueError(f"基金/ETF 代码不系股票持股，跳过：{code}")
    return digits


def map_age_days(map_path: Path):
    """用 etf_sector_map.json 入面的 built_at 计年龄（日）。

    不可用 file mtime：CI 的 actions/checkout 会将所有档案 mtime 重置为 checkout
    那一刻，age 水遠≈0，--if-stale-days 会水遠跳过重建。built_at 先系可信来源。
    读不到 built_at 回传 None（视为陳旧）。
    """
    try:
        data = json.loads(map_path.read_text(encoding="utf-8"))
        built = dt.datetime.fromisoformat(str(data.get("built_at", "")).replace("Z", "+00:00"))
        return (dt.datetime.now(dt.timezone.utc) - built).days
    except (ValueError, OSError, TypeError):
        return None


def parse_fundf10_holdings(raw: str, top: int):
    """解析 fundf10 持股明细 HTML。回传 [(symbol, name, weight_pct)] 同 as_of 日期。

    只解析第一个 boxitem（最新一期季报）的主持股表。
    栏位位置 defensively 处理：代码＝第一个 6 位数字 cell；名称＝其后第一个非空 cell；
    权重＝优先第 7 个 cell（fundf10 模板口径），不系百分数就扫成行第一个百分数 cell。
    """
    blocks = raw.split("<div class='boxitem")
    if len(blocks) < 2:
        raise RuntimeError("fundf10 无持股区块")
    block = blocks[1]
    tables = block.split("<table")
    if len(tables) < 2:
        raise RuntimeError("fundf10 无持股表")
    table = "<table" + tables[1]
    out = []
    seen = set()
    date_m = re.search(r"截止至：<font class='px12'>([\d-]+)</font>", block)
    as_of = date_m.group(1) if date_m else ""
    for row_m in re.finditer(r"<tr>(.*?)</tr>", table, re.S):
        row = row_m.group(1)
        tds = [re.sub(r"<[^>]+>", "", td).strip()
               for td in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(tds) < 4:
            continue
        # 代码 cell：預设第 2 个（模板口径），不合就扫成行第一个
        code_idx = 1 if len(tds) > 1 and A_SHARE_CODE_RE.fullmatch(tds[1]) else None
        if code_idx is None:
            for i, td in enumerate(tds):
                if A_SHARE_CODE_RE.fullmatch(td):
                    code_idx = i
                    break
        if code_idx is None:
            continue
        try:
            sym = normalize_symbol(tds[code_idx])
        except ValueError:
            continue
        if sym in seen:
            continue
        # 名称 cell：代码之后第一个非空 cell
        name = ""
        for td in tds[code_idx + 1:]:
            if td and not PCT_RE.fullmatch(td) and not re.fullmatch(r"[\d.,-]+", td):
                name = td
                break
        # 权重 cell：优先模板位置（代码+5），不合就扫第一个百分数
        weight = None
        cand = tds[code_idx + 5] if len(tds) > code_idx + 5 else None
        if cand:
            wm = PCT_RE.fullmatch(cand)
            if wm:
                weight = float(wm.group(1))
        if weight is None:
            for td in tds:
                wm = PCT_RE.fullmatch(td)
                if wm:
                    weight = float(wm.group(1))
                    break
        if weight is None:
            continue
        seen.add(sym)
        out.append((sym, name or sym, weight))
        if len(out) >= top:
            break
    if not out:
        raise RuntimeError("fundf10 解析后 0 笔持股")
    return out, as_of


def fetch_holdings_fundf10(code: str, top: int):
    """东方财富 fundf10 持股明细（网絡抓取＋解析）。"""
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
    ap.add_argument("--config", default=str(REPO / "config" / "sectors.json"))
    ap.add_argument("--outdir", default=str(REPO / "data" / "universe"))
    ap.add_argument("--if-stale-days", type=int, default=0,
                    help="输出档案旧于此天数才重建（0＝always）")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--top", type=int, default=0, help="覆蓋 config 的 top_holdings")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    csv_path = outdir / "momentum_universe.csv"
    map_path = outdir / "etf_sector_map.json"
    if not args.force and args.if_stale_days > 0:
        # 两份產物都要新先跳过；任何一份缺失/陳旧就重建。
        # 年龄用档案入面的 built_at 计（不用 mtime：CI checkout 会重置 mtime）
        age_map = map_age_days(map_path)
        if (csv_path.exists()
                and age_map is not None and age_map <= args.if_stale_days):
            log(f"股票池 built_at 仅 {age_map} 日，跳过重建")
            return 0
        if not csv_path.exists() or age_map is None:
            log("股票池档案缺失或 built_at 不可读，重建")

    cfg = json.loads(Path(args.config).read_text(encoding="utf-8"))
    top = args.top or int(cfg.get("top_holdings", 10))
    etf_items = []
    for group in ("core_sectors", "theme_sectors"):
        for x in cfg.get(group) or []:
            etf_items.append((str(x.get("etf", "")), x.get("name", ""),
                              x.get("etf_name", "")))
    if not etf_items:
        log("config 入面没板块 ETF，无池可建")
        return 2

    pool = {}          # symbol -> {name, sector, sectors, etfs, weight}
    etf_stats = []
    for code, sector, name in etf_items:
        if not code:
            continue
        try:
            holdings, as_of = fetch_holdings_fundf10(code, top)
        except Exception as e:  # noqa: BLE001
            log(f"警告：{code} {sector} 持股抓取失败：{e}")
            etf_stats.append({"code": code, "name": sector, "count": 0, "error": str(e)})
            continue
        log(f"{code} {sector}（{name}）：{len(holdings)} 笔（截至 {as_of or 'unknown'}）")
        etf_stats.append({"code": code, "name": sector, "count": len(holdings),
                          "as_of": as_of, "sector": sector})
        etf_label = f"{code}({name})"
        for sym, stock_name, weight in holdings:
            entry = pool.setdefault(sym, {"name": stock_name, "sector": sector,
                                          "sectors": [], "etfs": [], "weight": 0.0})
            if sector not in entry["sectors"]:
                entry["sectors"].append(sector)
            if etf_label not in entry["etfs"]:
                entry["etfs"].append(etf_label)
            entry["weight"] = max(entry["weight"], weight)

    if not pool:
        log("错误：股票池为空（所有 ETF 都失败），保留旧档案不覆蓋")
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
    map_path.write_text(json.dumps(
        {"built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
         "benchmark": (cfg.get("benchmark") or {}).get("code", "510300"),
         "etf_stats": etf_stats,
         "stocks": sector_map},
        ensure_ascii=False, indent=1), encoding="utf-8")
    multi = sum(1 for v in pool.values() if len(v["sectors"]) > 1)
    ok_n = sum(1 for s in etf_stats if s.get("count"))
    fail_n = sum(1 for s in etf_stats if s.get("error"))
    log(f"完成：{len(pool)} 档去重股票（{multi} 档跨板块）→ {csv_path.name} + {map_path.name}"
        f"｜ETF {ok_n} 只成功 / {fail_n} 只失败")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())