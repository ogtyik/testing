# -*- coding: utf-8 -*-
"""
總控：抓數 → 計算 → 出報告 → 寫 JSON／publish／Discord 文案。

執行
  python scripts/run_all.py                # 兩個市場都跑（依 settings.json）
  python scripts/run_all.py --markets hk   # 只跑港股
  python scripts/run_all.py --mock         # 不連網，用合成資料驗版面

環境變數（CI 用）
  MARKETS=hk,us       覆寫市場
  CAP_HK / CAP_US     覆寫樣本池上限
  WORKERS             併發數
  SITE_BASE           報告對外網址，寫進 publish.json
  OUT_DIR             輸出目錄（預設 out）
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import breadth
import build_report
import sources
from common import (ensure_dir, load_config, log, read_json, root_dir, utc_today,
                    warn, write_json, write_text)


def settings():
    cfg = load_config("settings.json", {}) or {}
    cfg.setdefault("window_days", 260)
    cfg.setdefault("workers", 5)
    cfg.setdefault("hk", {}).setdefault("ma_long", 250)
    cfg.setdefault("us", {}).setdefault("ma_long", 200)
    cfg.setdefault("cn", {}).setdefault("ma_long", 250)
    cfg["hk"]["window"] = cfg["window_days"]
    cfg["us"]["window"] = cfg["window_days"]
    cfg["cn"]["window"] = cfg["window_days"]
    return cfg


def _cap(cfg, market, override):
    if override:
        return int(override)
    env = os.environ.get(f"CAP_{market.upper()}")
    if env:
        return int(env)
    return int(cfg[market].get("universe_cap", 400))


def fetch_index_candles(fetcher, specs):
    out = {}
    for spec in specs:
        cd, src = fetcher.candles(spec["sym"], spec.get("fallbacks"))
        if cd:
            out[spec["sym"]] = cd
            tag = cd.get("proxy")
            log(f"  指數 {spec['name']}（{spec['sym']}）{len(cd['c'])} 根，來源 {src}"
                + (f"，{tag}" if tag else ""))
        else:
            warn(f"指數 {spec['name']} 抓取失敗，報告中略過")
    return out


# ================================================================ 港股
def build_hk(cfg, fetcher, cap):
    mcfg = cfg["hk"]
    core = (load_config("hk_core.json", {}) or {}).get("codes", [])
    try:
        listing = sources.hk_listing()
    except Exception as e:  # noqa: BLE001
        warn(f"HKEX 證券清單抓取失敗（{e}），改用 config/hk_core.json 的名單")
        listing = [{"code": c, "name": c} for c in core]
    codes = [x["code"] for x in listing]
    names = {x["code"]: x["name"] for x in listing}
    log(f"港股掛牌股本證券 {len(codes)} 檔")

    snap = sources.hk_snapshot(codes)
    log(f"港股快照成功 {len(snap)}/{len(codes)} 檔")
    for c, v in snap.items():
        if v.get("name"):
            names[c] = v["name"]

    min_amt = float(mcfg.get("min_amount", 0))
    ranked = sorted(codes, key=lambda c: (snap.get(c) or {}).get("amount") or 0, reverse=True)
    universe = [c for c in ranked if ((snap.get(c) or {}).get("amount") or 0) >= min_amt][:cap]
    universe += [c for c in core if c not in universe]
    log(f"港股寬度樣本池 {len(universe)} 檔（成交額 ≥ {min_amt:,.0f} 取前 {cap}，另加保底名單）")

    bars = fetcher.many([(f"hk:{c}", "hk", c) for c in universe], "港股")
    bars = {k.split(":", 1)[1]: v for k, v in bars.items()}
    if len(bars) < 20:
        raise RuntimeError(f"港股只有 {len(bars)} 檔有歷史價，無法計算寬度")

    candles = fetch_index_candles(fetcher, mcfg.get("indices", []))
    res = breadth.compute_market("hk", "港股", mcfg, bars, candles, names, None,
                                 listed_total=len(codes))

    adv = sum(1 for v in snap.values() if v["last"] > v["prev"])
    dec = sum(1 for v in snap.values() if v["last"] < v["prev"])
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": len(snap)})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    res["stats"]["sector_note"] = "港股未提供行業拆分（HKEX 清單無行業欄），以指數與全市場寬度呈現。"
    return breadth.refresh_interpret(res)


# ================================================================ 美股
def build_us(cfg, fetcher, cap):
    mcfg = cfg["us"]
    core = (load_config("us_core.json", {}) or {}).get("symbols", [])
    rows = sources.us_snapshot(min_price=float(mcfg.get("min_price", 3)),
                               min_mcap=float(mcfg.get("min_mcap", 0)))
    log(f"美股 screener 有效標的 {len(rows)} 檔")
    rows.sort(key=lambda r: -(r.get("mcap") or 0))
    names = {r["symbol"]: r["name"] for r in rows}
    sectors = {r["symbol"]: r["sector"] for r in rows}

    universe = [r["symbol"] for r in rows[:cap]]
    universe += [s for s in core if s not in universe]
    log(f"美股寬度樣本池 {len(universe)} 檔（市值前 {cap} + 保底名單）")

    bars = fetcher.many([(f"us:{s}", "us", s) for s in universe], "美股")
    bars = {k.split(":", 1)[1]: v for k, v in bars.items()}
    if len(bars) < 20:
        raise RuntimeError(f"美股只有 {len(bars)} 檔有歷史價，無法計算寬度")

    candles = fetch_index_candles(fetcher, mcfg.get("indices", []))
    res = breadth.compute_market("us", "美股", mcfg, bars, candles, names, sectors,
                                 listed_total=len(rows))

    adv = sum(1 for r in rows if (r.get("pct") or 0) > 0)
    dec = sum(1 for r in rows if (r.get("pct") or 0) < 0)
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": len(rows)})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    res["stats"]["sector_note"] = "行業為 Nasdaq screener 的分類，僅覆蓋樣本池個股。"
    return breadth.refresh_interpret(res)


# ================================================================ A 股
def build_cn(cfg, fetcher, cap):
    mcfg = cfg["cn"]
    rows = sources.cn_listing()
    log(f"A 股有效標的 {len(rows)} 檔")
    rows.sort(key=lambda r: -(r.get("amount") or 0))
    names = {r["symbol"]: r["name"] for r in rows}

    min_amt = float(mcfg.get("min_amount", 0))
    universe = [r["symbol"] for r in rows if (r.get("amount") or 0) >= min_amt][:cap]
    log(f"A 股寬度樣本池 {len(universe)} 檔（成交額 ≥ {min_amt:,.0f} 取前 {cap}）")

    bars = fetcher.many([(f"cn:{s}", "cn", s) for s in universe], "A股")
    bars = {k.split(":", 1)[1]: v for k, v in bars.items()}
    if len(bars) < 20:
        raise RuntimeError(f"A 股只有 {len(bars)} 檔有歷史價，無法計算寬度")

    candles = fetch_index_candles(fetcher, mcfg.get("indices", []))
    res = breadth.compute_market("cn", "A股", mcfg, bars, candles, names, None,
                                 listed_total=len(rows))

    adv = sum(1 for r in rows if r["price"] > r["prev"])
    dec = sum(1 for r in rows if r["price"] < r["prev"])
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": len(rows)})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    res["stats"]["sector_note"] = ("A 股沒有穩定行業欄，行業強度改用行業／主題 ETF 代理（見下）；"
                                   "全市場漲跌仍以個股快照計算。")
    res["sector_etf"] = attach_cn_sectors(fetcher, mcfg, int(mcfg.get("ma_long", 250)))
    return breadth.refresh_interpret(res)


def attach_cn_sectors(fetcher, mcfg, ma_long):
    """A 股沒有穩定行業欄：用行業／主題 ETF 的復權收盤當行業強度代理。

    每個 ETF 一條：當日漲跌、20 日漲跌、距長均線偏離。抓不到或歷史不足的先跳過，
    全部失敗就回空 list，報告頁自動退回「無行業拆分」的說明文字。
    """
    items = mcfg.get("sector_etfs") or []
    rows = []
    for it in items:
        sym, name = it.get("sym"), it.get("name") or it.get("sym")
        if not sym:
            continue
        ds, cs = fetcher.closes(f"cnsec:{sym}", "cn", sym)
        n = len(cs or [])
        if n < ma_long:
            continue
        last, prev = cs[-1], cs[-2]
        ma = sum(cs[-ma_long:]) / ma_long
        pct20 = (last / cs[-21] - 1) * 100 if n > 21 and cs[-21] else None
        rows.append({
            "sym": sym, "name": name, "close": round(last, 3),
            "pct": round((last / prev - 1) * 100, 2) if prev else None,
            "pct20": round(pct20, 1) if pct20 is not None else None,
            "dist": round((last / ma - 1) * 100, 1),
        })
    rows.sort(key=lambda r: -r["dist"])
    log(f"  行業 ETF 代理 {len(rows)}/{len(items)} 檔")
    return rows


# ================================================================ 明細 K 線（表格彈窗用）
def attach_candles(fetcher, mkey, res, ma_long, bars=120):
    """為表格前後 15 名抓完整 OHLCV。多抓 ma_long 根算均線，只留最後 bars 根輸出。"""
    rows = (res.get("table") or []) + (res.get("table_bottom") or [])
    syms, name_of = [], {}
    for r in rows:
        name_of[r["sym"]] = r["name"]
        if r["sym"] not in syms:
            syms.append(r["sym"])
    got = 0
    for sym in syms:
        cd = fetcher.detail(mkey, sym, ma_long + bars + 10)
        if not cd:
            continue
        c = cd["c"]
        n = len(c)
        ma, run = [None] * n, 0.0
        for i, x in enumerate(c):
            run += x
            if i >= ma_long:
                run -= c[i - ma_long]
            if i >= ma_long - 1:
                ma[i] = round(run / ma_long, 4)
        keep = min(bars, n)
        cd = {k: (v[-keep:] if isinstance(v, list) else v) for k, v in cd.items()}
        cd["ma"] = ma[-keep:]
        cd["ma_n"] = ma_long
        cd["name"] = name_of.get(sym, sym)
        res["candles"][sym] = cd
        got += 1
    log(f"  明細 K 線 {got}/{len(syms)} 檔")


# ================================================================ 歸檔
def archive(markets):
    path = os.path.join(root_dir(), "data", "history")
    ensure_dir(path)
    for key, m in markets.items():
        fp = os.path.join(path, f"{key}.json")
        blob = read_json(fp, {"rows": []}) or {"rows": []}
        rows = blob.get("rows") or []
        s = m["stats"]
        row = {k: s.get(k) for k in ("as_of", "pct_ma", "pct_ma50", "adv", "dec",
                                     "ad_line", "mcclellan", "nh", "nl", "n_latest",
                                     "market_adv", "market_dec")}
        rows = [r for r in rows if r.get("as_of") != row["as_of"]] + [row]
        rows.sort(key=lambda r: r.get("as_of") or "")
        blob["rows"] = rows[-750:]
        write_json(fp, blob)


# ================================================================ 輸出
def discord_note(payload, publish):
    """一則 ≤2000 字元的純文字，Discord 才會自動 linkify（embed 標題在手機端點不開）。"""
    lines = [f"📊 市場寬度 · {payload['meta']['as_of']}"]
    for key in ("hk", "us", "cn"):
        m = payload.get(key)
        if not m:
            continue
        s = m["stats"]
        idx = (m.get("indices") or [{}])[0]
        bits = []
        if idx.get("name") and idx.get("last") is not None:
            bits.append(f"{idx.get('display') or idx['name']} {idx['last']:,.2f}")
        if idx.get("dist") is not None:
            bits.append(f"距 MA{m['ma_long']} {idx['dist']:+.1f}%")
        bits.append(f"站上 MA{m['ma_long']} {s.get('pct_ma')}%")
        if s.get("pct_ma_chg20") is not None:
            bits.append(f"20日 {s['pct_ma_chg20']:+.1f}pp")
        lines.append(f"{m['label']}｜" + "｜".join(bits))
        adv, dec = s.get("market_adv"), s.get("market_dec")
        if adv is not None and dec is not None:
            lines.append(f"　全市場 漲 {adv:,} / 跌 {dec:,}；樣本池 {s.get('n_latest')} 檔")
    if publish.get("latest"):
        lines.append(publish["latest"])
    return "\n".join(lines)[:1900]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="不連網，用合成資料驗版面")
    ap.add_argument("--markets", default="", help="hk / us / hk,us")
    ap.add_argument("--cap-hk", type=int, default=0)
    ap.add_argument("--cap-us", type=int, default=0)
    ap.add_argument("--cap-cn", type=int, default=0)
    ap.add_argument("--out", default=os.environ.get("OUT_DIR", "out"))
    args = ap.parse_args()

    cfg = settings()
    out_dir = args.out
    ensure_dir(out_dir)

    if args.mock:
        from mock_data import build_payload
        payload = build_payload(cfg)
        log("已用合成資料產生 payload（mock 模式）")
    else:
        want = (args.markets or os.environ.get("MARKETS", "hk,us,cn")).lower()
        order = ("hk", "us", "cn")
        keys = [k for k in order if k in want] or list(order)
        workers = int(os.environ.get("WORKERS", cfg.get("workers", 5)))
        cache = os.path.join(out_dir, ".bars_cache.gz")
        use_cache = os.environ.get("BREADTH_CACHE", "1") != "0"
        fetcher = sources.Fetcher(workers=workers, cache_path=cache, use_cache=use_cache)

        builders = {"hk": build_hk, "us": build_us, "cn": build_cn}
        labels = {"hk": "港股", "us": "美股", "cn": "A股"}
        markets = {}
        for key in keys:
            log(f"=== {labels[key]} ===")
            cap = _cap(cfg, key, {"hk": args.cap_hk, "us": args.cap_us,
                                  "cn": args.cap_cn}[key])
            markets[key] = builders[key](cfg, fetcher, cap)
            attach_candles(fetcher, key, markets[key], markets[key]["ma_long"])
            log(f"完成：樣本池 {markets[key]['stats'].get('n_latest')} 檔，"
                f"站上 MA{markets[key]['ma_long']} {markets[key]['stats'].get('pct_ma')}%")

        as_of = max(m["stats"]["as_of"] for m in markets.values())
        warnings = [f"{f['key']}：{f['err']}" for f in fetcher.failures[:8]]
        if fetcher.stats["fail"]:
            warnings.insert(0, f"共 {fetcher.stats['fail']} 檔價格抓取失敗，已從樣本池剔除")

        payload = {
            "meta": {
                "as_of": as_of,
                "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
                "markets": list(markets.keys()),
                "sources": fetcher.summary(),
                "warnings": warnings,
                "site": os.environ.get("SITE_BASE", "").rstrip("/"),
                "nav_sector": os.environ.get("NAV_SECTOR_URL", ""),
            },
            **markets,
        }

    # ---- 產物
    as_of = payload["meta"]["as_of"]
    html = build_report.render(payload)
    rep_dir = os.path.join(out_dir, "reports")
    dated = os.path.join(rep_dir, f"breadth-{as_of}.html")
    write_text(dated, html)
    write_text(os.path.join(rep_dir, "latest.html"), html)
    write_json(os.path.join(out_dir, "data", "latest.json"), payload, indent=1)

    base = os.environ.get("SITE_BASE", "").rstrip("/")
    publish = {
        "as_of": as_of,
        "site": base + "/" if base else "",
        "latest": f"{base}/latest.html" if base else "latest.html",
        "dated": f"{base}/breadth-{as_of}.html" if base else f"breadth-{as_of}.html",
    }
    write_json(os.path.join(out_dir, "publish.json"), publish)
    note = discord_note(payload, publish)
    write_text(os.path.join(out_dir, "discord-note.txt"), note)

    # mock 是合成資料，不進歷史檔；真實執行才累積，供日後算百分位
    if not args.mock:
        archive({k: payload[k] for k in ("hk", "us", "cn") if payload.get(k)})
    log("---- Discord 文案 ----")
    log(note)
    log(f"報告：{dated}（{len(html) / 1024:.0f} KB）")
    return 0


if __name__ == "__main__":
    sys.exit(main())