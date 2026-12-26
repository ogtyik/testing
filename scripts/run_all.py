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
from datetime import date, datetime, timezone, timedelta

# Windows 的 GBK 主控台／重定向會讓 log 裡的 emoji 直接 UnicodeEncodeError，
# 前面抓了半天資料全白費；一律改成 UTF-8 並容錯。
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import breadth
import build_report
import sources
from sources import int_to_iso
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


# ================================================================ 名單快取
# 清單源（Nasdaq screener／HKEX 清單＋快照／新浪 A 股清單）成功抓到時把名單
# 寫進 data/cache/；下輪清單源恰好掛掉就用上一份名單當樣本池與行業分類。
# 漲跌家數在降級輪一律用新抓的日線算，快取裡的價格／漲幅只當歷史參考、
# 不冒充當日數字。workflow 的 Commit history 會把 data/cache 一併提交，
# 所以只有成功的輪次會刷新快取。
CACHE_DIR = os.path.join(root_dir(), "data", "cache")
CACHE_WARN_AGE_DAYS = 7
# 信用面板（VIX／SPX／CCC 利差）的長序列增量快取；跨輪次保留，只補新觀測值。
CREDIT_PANEL_CACHE = os.path.join(CACHE_DIR, "credit_panel.json")


def save_universe(key, rows):
    blob = {"fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "rows": rows}
    try:
        write_json(os.path.join(CACHE_DIR, f"{key}_universe.json"), blob)
        log(f"  {key} 名單快取已更新（{len(rows)} 筆）")
    except OSError as e:
        warn(f"{key} 名單快取寫入失敗（不影響本輪）：{e}")


def load_universe(key):
    """讀上一份快取名單；不存在回 None。太舊照樣可用，只提醒。"""
    blob = read_json(os.path.join(CACHE_DIR, f"{key}_universe.json"))
    rows = (blob or {}).get("rows")
    if not rows:
        return None
    try:
        fetched = datetime.strptime(blob["fetched_at"], "%Y-%m-%dT%H:%M:%SZ")
        fetched = fetched.replace(tzinfo=timezone.utc)
        age = (datetime.now(timezone.utc) - fetched).days
        if age > CACHE_WARN_AGE_DAYS:
            warn(f"{key} 名單快取已 {age} 天舊（{blob['fetched_at']}），樣本池可能偏舊")
    except (KeyError, ValueError, TypeError):
        pass
    return blob


def _adv_dec_from_bars(bars):
    """降級輪用：對每檔日線的最後兩根收盤算漲跌。bars 值為 (dates, closes)。"""
    adv = dec = 0
    for _ds, cs in bars.values():
        if len(cs) >= 2 and cs[-2]:
            if cs[-1] > cs[-2]:
                adv += 1
            elif cs[-1] < cs[-2]:
                dec += 1
    return adv, dec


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
    min_amt = float(mcfg.get("min_amount", 0))

    listing = None
    try:
        listing = sources.hk_listing()
    except Exception as e:  # noqa: BLE001
        warn(f"HKEX 證券清單抓取失敗（{e}）")

    universe, names, snap, listed_total, degraded = [], {}, {}, 0, ""
    if listing:
        codes = [x["code"] for x in listing]
        names = {x["code"]: x["name"] for x in listing}
        snap = sources.hk_snapshot(codes)
        log(f"港股快照成功 {len(snap)}/{len(codes)} 檔")
        for c, v in snap.items():
            if v.get("name"):
                names[c] = v["name"]
        ranked = sorted(codes, key=lambda c: (snap.get(c) or {}).get("amount") or 0, reverse=True)
        universe = [c for c in ranked if ((snap.get(c) or {}).get("amount") or 0) >= min_amt][:cap]
        universe += [c for c in core if c not in universe]
        listed_total = len(codes)
        log(f"港股寬度樣本池 {len(universe)} 檔（成交額 ≥ {min_amt:,.0f} 取前 {cap}，另加保底名單）")

    # 清單掛掉、或快照覆蓋太少（成交額排名不可信）→ 改用快取名單；漲跌改由新日線算
    if not listing or len(snap) < 100:
        blob = load_universe("hk")
        if blob:
            warn(f"港股清單／快照不可用，降級用快取名單（{blob.get('fetched_at')}，{len(blob['rows'])} 檔）")
            universe = [r["code"] for r in blob["rows"]]
            for r in blob["rows"]:
                names.setdefault(r["code"], r.get("name") or r["code"])
            universe += [c for c in core if c not in universe]
            listed_total, degraded, snap = len(universe), "cache", {}
            log(f"港股寬度樣本池 {len(universe)} 檔（降級：快取名單）")
        elif not listing:
            universe = list(core)
            listed_total, degraded = len(core), "core"
            warn(f"亦無快取名單，港股樣本池只剩保底名單 {len(core)} 檔")
    else:
        save_universe("hk", [{"code": c, "name": names.get(c, c)} for c in universe])

    bars = fetcher.many([(f"hk:{c}", "hk", c) for c in universe], "港股")
    bars = {k.split(":", 1)[1]: v for k, v in bars.items()}
    if len(bars) < 20:
        raise RuntimeError(f"港股只有 {len(bars)} 檔有歷史價，無法計算寬度")

    candles = fetch_index_candles(fetcher, mcfg.get("indices", []))
    res = breadth.compute_market("hk", "港股", mcfg, bars, candles, names, None,
                                 listed_total=listed_total)

    if snap:
        adv = sum(1 for v in snap.values() if v["last"] > v["prev"])
        dec = sum(1 for v in snap.values() if v["last"] < v["prev"])
        total = len(snap)
    else:
        adv, dec = _adv_dec_from_bars(bars)
        total = len(bars)
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": total})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    res["stats"]["sector_note"] = (
        "港股未提供行業拆分（HKEX 清單無行業欄），以指數與全市場寬度呈現。"
        if not degraded else
        "本輪港股清單／快照不可用，樣本池採快取名單（降級執行），漲跌家數由樣本池日線計算。")
    return breadth.refresh_interpret(res)


# ================================================================ 美股
def build_us(cfg, fetcher, cap):
    mcfg = cfg["us"]
    core = (load_config("us_core.json", {}) or {}).get("symbols", [])
    degraded = ""
    min_price = float(mcfg.get("min_price", 3))
    min_mcap = float(mcfg.get("min_mcap", 0))
    try:
        # TradingView scanner 列第一順位：CI 上數秒完成，覆蓋 NASDAQ/NYSE/AMEX
        # 全市場，自帶當日 pct／市值／行業；Nasdaq screener 在 CI 頻繁
        # read timeout（每天白耗約 4 分鐘），降為備用。
        rows = sources.us_snapshot_tv(min_price=min_price, min_mcap=min_mcap)
    except Exception as exc:  # noqa: BLE001
        # TV 掛掉時改試 Nasdaq screener；再掛就退快取名單，
        # 最後退保底權值名單。
        # 報告照樣有三市場，只是覆蓋變小、sector_note 會標明降級。
        warn(f"美股 TradingView 掃描失敗（{exc}），改用 Nasdaq screener 備用")
        try:
            rows = sources.us_snapshot(min_price=min_price, min_mcap=min_mcap)
            degraded = "nasdaq"
        except Exception as exc2:  # noqa: BLE001
            warn(f"Nasdaq screener 備用也失敗（{exc2}）")
            blob = load_universe("us")
            if blob:
                rows = blob["rows"]
                degraded = "cache"
                warn(f"降級用快取名單（{blob.get('fetched_at')}，{len(rows)} 檔）")
            else:
                warn(f"也無快取名單，降級用保底名單 {len(core)} 檔")
                rows = sources.us_core_snapshot(core)
                degraded = "core"
                if not rows:
                    raise RuntimeError("美股 screener 與保底名單都未抓到")
    # TradingView 與 Nasdaq 都是当日全市場清單，成功抓到就刷新快取，
    # 之後降級轮才有得退；cache/core 降級輪不改寫快取。
    # 快取只留降級用得上的欄位（symbol/name/mcap 排名/sector），
    # 舊的 price/pct 不存，省檔size也不讓舊數字被誤用。
    if degraded in ("", "nasdaq"):
        save_universe("us", [{"symbol": r["symbol"], "name": r["name"],
                              "mcap": r.get("mcap"), "sector": r.get("sector")}
                             for r in rows])
    log(f"美股 screener 有效標的 {len(rows)} 檔"
        + ("（備用：Nasdaq screener）" if degraded == "nasdaq" else
           "（降級：快取名單）" if degraded == "cache" else
           "（降級：保底名單）" if degraded == "core" else ""))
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

    if degraded == "cache":
        # 快取名單的 pct 是抓取時點的舊數字，不能冒充當日；漲跌用新日線算。
        adv, dec = _adv_dec_from_bars(bars)
        total = len(bars)
    else:
        # TradingView 與 Nasdaq 的清單都自帶當日 pct，直接算全市場漲跌家數。
        adv = sum(1 for r in rows if (r.get("pct") or 0) > 0)
        dec = sum(1 for r in rows if (r.get("pct") or 0) < 0)
        total = len(rows)
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": total})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    try:
        res["credit_panel"] = build_credit_panel(cfg)
    except Exception as e:  # noqa: BLE001
        warn(f"信用利差/VIX/SPX 面板本輪略過：{e}")
        res["credit_panel"] = None
    res["stats"]["sector_note"] = (
        "行業為 TradingView 全市場掃描的分類，僅覆蓋樣本池個股。"
        if not degraded else
        "本輪 TradingView 不可用，改用 Nasdaq screener 全市場掃描（含 NASDAQ/NYSE/AMEX），行業為 Nasdaq 的分類。"
        if degraded == "nasdaq" else
        "本輪 TradingView 與 Nasdaq 皆不可用，樣本池與行業分類採快取名單（降級執行），漲跌家數由樣本池日線計算。"
        if degraded == "cache" else
        "本輪 TradingView 與 Nasdaq 皆不可用，樣本池為保底權值名單（降級執行），行業拆分與市值缺失。")
    return breadth.refresh_interpret(res)


# ================================================================ A 股
def build_cn(cfg, fetcher, cap):
    mcfg = cfg["cn"]
    min_amt = float(mcfg.get("min_amount", 0))
    degraded = ""
    try:
        rows = sources.cn_listing()
        # 快取只留降級用得上的欄位（symbol/name/amount 排名）；
        # 舊 price/prev 不存，漲跌家數在降級輪由新日線算。
        save_universe("cn", [{"symbol": r["symbol"], "name": r["name"],
                              "amount": r.get("amount")} for r in rows])
    except Exception as exc:  # noqa: BLE001
        # 新浪清單偶發掛掉時改用快取名單；漲跌家數改由新日線算，不冒充當日數字。
        blob = load_universe("cn")
        if not blob:
            raise RuntimeError(f"A 股清單抓取失敗（{exc}）且無快取名單，本輪不產報告")
        rows = blob["rows"]
        degraded = "cache"
        warn(f"A 股清單抓取失敗（{exc}），降級用快取名單（{blob.get('fetched_at')}，{len(rows)} 檔）")
    log(f"A 股有效標的 {len(rows)} 檔" + ("（降級：快取名單）" if degraded else ""))
    rows.sort(key=lambda r: -(r.get("amount") or 0))
    names = {r["symbol"]: r["name"] for r in rows}

    universe = [r["symbol"] for r in rows if (r.get("amount") or 0) >= min_amt][:cap]
    log(f"A 股寬度樣本池 {len(universe)} 檔（成交額 ≥ {min_amt:,.0f} 取前 {cap}）")

    bars = fetcher.many([(f"cn:{s}", "cn", s) for s in universe], "A股")
    bars = {k.split(":", 1)[1]: v for k, v in bars.items()}
    if len(bars) < max(20, int(len(universe) * 0.5)):
        raise RuntimeError(f"A 股只有 {len(bars)}/{len(universe)} 檔有歷史價（低於 50%），"
                           "多半是行情源限流；這次不產報告，等下一輪觸發")

    candles = fetch_index_candles(fetcher, mcfg.get("indices", []))
    res = breadth.compute_market("cn", "A股", mcfg, bars, candles, names, None,
                                 listed_total=len(rows))

    if degraded:
        adv, dec = _adv_dec_from_bars(bars)
        total = len(bars)
    else:
        adv = sum(1 for r in rows if r["price"] > r["prev"])
        dec = sum(1 for r in rows if r["price"] < r["prev"])
        total = len(rows)
    res["stats"].update({"market_adv": adv, "market_dec": dec, "market_total": total})
    if adv + dec:
        res["stats"]["adv_ratio"] = round(adv / (adv + dec) * 100, 1)
    res["stats"]["sector_note"] = ("A 股沒有穩定行業欄，行業強度改用行業／主題 ETF 代理（見下）；"
                                   "全市場漲跌仍以個股快照計算。"
                                   if not degraded else
                                   "本輪新浪 A 股清單不可用，樣本池採快取名單（降級執行），"
                                   "漲跌家數由樣本池日線計算。")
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


# ================================================================ 信用面板（VIX／SPX／CCC 利差）
def _merge_panel(prev, new):
    """prev/new: {dates, values}，按日期合併，本輪新值覆蓋舊值；回傳按日期排序的結構。"""
    merged = {}
    for i, d in enumerate((prev or {}).get("dates") or []):
        merged[d] = (prev.get("values") or [None])[i]
    for i, d in enumerate((new or {}).get("dates") or []):
        merged[d] = (new.get("values") or [None])[i]
    dates = sorted(merged)
    return {"dates": dates, "values": [merged[d] for d in dates]}


def build_credit_panel(cfg):
    """美股專用：VIX、S&P 500、CCC 信用利差的長序列面板。

    - VIX／SPX 走 Yahoo chart API（range=10y）；信用利差走 FRED CSV（免 key）。
    - 長序列不併進當日 bars 快取，單獨存在 data/cache/credit_panel.json，
      每輪只補新觀測值（FRED 用 cosd 從上次最後日期往前 7 天要增量）。
    - 任一序列失敗就沿用快取裡的舊值；三條都沒有才回 None。整個面板失敗
      不拖死主流程（呼叫端 try 包住）。
    """
    mcfg = cfg.get("us", {})
    pc = mcfg.get("credit_panel") or {}
    if not pc.get("enabled", True):
        return None

    windows = pc.get("windows") or {"1y": 252, "3y": 756, "10y": 2528}
    default = pc.get("default_window", "10y")
    cache = read_json(CREDIT_PANEL_CACHE, {}) or {}
    old = cache.get("series") or {}
    panel = {}

    # Yahoo：VIX（左軸）、SPX（右軸）
    for key, spec in (("vix", pc.get("vix") or {}), ("spx", pc.get("spx") or {})):
        sym = spec.get("sym")
        if not sym:
            continue
        meta = {"name": spec.get("name") or key, "axis": "right" if key == "spx" else "left"}
        try:
            ds, _, _, _, closes, _, _ = sources.yahoo_series(sym, "10y")
            new = {"dates": [int_to_iso(x) for x in ds], "values": closes}
            panel[key] = {**meta, **_merge_panel(old.get(key), new)}
            log(f"  信用面板 {spec.get('name') or key}（{sym}）{len(ds)} 根，來源 yahoo")
        except Exception as e:  # noqa: BLE001
            warn(f"信用面板 {key}（{sym}）抓取失敗：{e}")
            if old.get(key):
                panel[key] = {**meta, **old[key]}

    # 信用利差（獨立右軸 right2）：FRED 主源 → 鏡像備援。兩者口徑不同，來源切換時不混疊。
    sp = pc.get("spread") or {}
    fred = sp.get("fred") or {}
    mirror = sp.get("mirror") or {}
    if sp.get("series") and not fred.get("series"):  # 向舊配置相容
        fred = {"series": sp["series"], "name": sp.get("name")}
    old_sp = old.get("spread") or {}
    spread_new, spread_source, spread_name = None, None, None

    sid = fred.get("series")
    # key 優先讀環境變數（CI Secret），設定檔 api_key 僅本機方便用；不寫進公開包。
    api_key = (os.environ.get("FRED_API_KEY") or "").strip() or str(fred.get("api_key") or "")
    if sid:
        cosd = None
        if old_sp.get("dates"):
            try:
                cosd = (date.fromisoformat(old_sp["dates"][-1]) - timedelta(days=7)).isoformat()
            except ValueError:
                cosd = None
        fred_name = fred.get("name") or "CCC 信用利差（OAS）"
        attempts = []
        if api_key:
            attempts.append(("fred_api", fred_name,
                             lambda: sources.fred_api_series(sid, api_key, cosd)))
        attempts.append(("fred", fred_name, lambda: sources.fred_series(sid, cosd)))
        for src, nm, fn in attempts:
            try:
                ds, vals = fn()
                spread_new = {"dates": ds, "values": vals}
                spread_source = "fred"  # API 與 CSV 同一序列，快取合併視同同口徑
                spread_name = nm
                log(f"  信用面板 {nm}（{sid}）{len(ds)} 根，來源 {src}")
                break
            except Exception as e:  # noqa: BLE001
                warn(f"信用面板 spread（{sid}）{src} 失敗：{e}")

    if spread_new is None and mirror.get("slug"):
        try:
            ds, vals = sources.dollarliquidity_series(mirror["slug"], mirror.get("days", 1095))
            spread_new = {"dates": ds, "values": vals}
            spread_source = "mirror"
            spread_name = mirror.get("name") or "高收益債 OAS（HY 整體）"
            log(f"  信用面板 {spread_name}（mirror:{mirror['slug']}）{len(ds)} 根，來源 mirror")
        except Exception as e:  # noqa: BLE001
            warn(f"信用面板 spread 鏡像（{mirror['slug']}）失敗：{e}")

    if spread_new is not None:
        if old_sp.get("source") and old_sp.get("source") != spread_source:
            merged = spread_new  # 口徑不同，整包取代舊快取
        else:
            merged = _merge_panel(old_sp, spread_new)
        panel["spread"] = {"name": spread_name, "axis": "right2",
                           "source": spread_source, **merged}
    elif old_sp:
        panel["spread"] = {"name": old_sp.get("name") or "信用利差",
                           "axis": "right2", **old_sp}

    if not panel:
        return None

    # 統一時間軸：三條日期聯集，缺值給 null；只保留最長窗口的交易日。
    all_dates = sorted({d for sr in panel.values() for d in sr["dates"]})
    keep_n = max(windows.values())
    all_dates = all_dates[-keep_n:]
    for key, sr in panel.items():
        mp = dict(zip(sr["dates"], sr["values"]))
        sr["dates"] = all_dates
        sr["values"] = [mp.get(d) for d in all_dates]

    out = {"dates": all_dates, "windows": windows, "default_window": default,
           "series": panel}
    try:
        write_json(CREDIT_PANEL_CACHE, {"updated": utc_today().isoformat(), "series": panel})
    except OSError as e:
        warn(f"信用面板快取寫入失敗（不影響本輪）：{e}")
    return out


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
        row = {k: s.get(k) for k in ("as_of", "pct_ma", "pct_ma50", "pct_ma_chg20",
                                     "adv", "dec", "ad_line", "ad_pct20", "mcclellan",
                                     "nh", "nl", "n_latest",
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
        if s.get("pct_ma") is not None:
            bits.append(f"站上 MA{m['ma_long']} {s['pct_ma']}%")
        else:
            bits.append(f"MA{m['ma_long']} 寬度 n/a")
        if s.get("pct_ma_chg20") is not None:
            bits.append(f"20日 {s['pct_ma_chg20']:+.1f}%")
        lines.append(f"{m['label']}｜" + "｜".join(bits))
        adv, dec = s.get("market_adv"), s.get("market_dec")
        if adv is not None and dec is not None:
            lines.append(f"　全市場 漲 {adv:,} / 跌 {dec:,}；樣本池 {s.get('n_latest')} 檔")
    for s in (payload["meta"].get("skipped") or [])[:2]:
        lines.append(f"⚠️ {s}")
    if publish.get("latest"):
        # 優先用站台根網址：workflow 會把 latest.html 複製成 index.html，
        # 根網址永遠是最新一份，也不會因為改檔名而失效
        lines.append(publish.get("site") or publish["latest"])
    return "\n".join(lines)[:1900]


BUILDERS = {"hk": build_hk, "us": build_us, "cn": build_cn}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mock", action="store_true", help="不連網，用合成資料驗版面")
    ap.add_argument("--markets", default="", help="hk / us / hk,us")
    ap.add_argument("--cap-hk", type=int, default=0)
    ap.add_argument("--cap-us", type=int, default=0)
    ap.add_argument("--cap-cn", type=int, default=0)
    ap.add_argument("--out", default=os.environ.get("OUT_DIR", "out"))
    ap.add_argument("--merge-from", default=os.environ.get("MERGE_FROM", ""),
                    help="既有 payload（Pages 上的 data/latest.json）；補跑單一市場時把其他市場接回來")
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

        builders = BUILDERS
        labels = {"hk": "港股", "us": "美股", "cn": "A股"}
        markets = {}
        skipped = []
        for key in keys:
            log(f"=== {labels[key]} ===")
            cap = _cap(cfg, key, {"hk": args.cap_hk, "us": args.cap_us,
                                  "cn": args.cap_cn}[key])
            try:
                m = builders[key](cfg, fetcher, cap)
            except Exception as exc:  # noqa: BLE001
                # 單一市場掛掉不要拖死整條流水線：另外兩個市場照樣出報告
                log(f"!! {labels[key]} 本次未產出：{exc}")
                skipped.append(f"{labels[key]}：{exc}")
                continue
            try:
                attach_candles(fetcher, key, m, m["ma_long"])
            except Exception as exc:  # noqa: BLE001
                log(f"  明細 K 線失敗（不影響寬度數字）：{exc}")
            markets[key] = m
            log(f"完成：樣本池 {m['stats'].get('n_latest')} 檔，"
                f"站上 MA{m['ma_long']} {m['stats'].get('pct_ma')}%")

        if not markets:
            raise SystemExit("三個市場都沒抓到資料，這輪不產報告（多半是行情源整段不可用）")

        warnings = list(skipped) + [f"{f['key']}：{f['err']}" for f in fetcher.failures[:8]]

        # 補跑單一市場時，把其他市場從既有報告接回來，避免用只有 A 股的頁面覆蓋全站。
        if args.merge_from and os.path.exists(args.merge_from):
            prev = read_json(args.merge_from, {}) or {}
            carried = []
            for k in ("hk", "us", "cn"):
                if k not in markets and prev.get(k):
                    markets[k] = prev[k]
                    carried.append(f"{labels[k]}({prev[k].get('stats', {}).get('as_of')})")
            if carried:
                log("沿用既有報告：" + "、".join(carried))
                warnings.append("沿用上一輪資料：" + "、".join(carried))
        markets = {k: markets[k] for k in ("hk", "us", "cn") if k in markets}

        as_of = max(m["stats"]["as_of"] for m in markets.values())
        if fetcher.stats["fail"]:
            warnings.insert(0, f"共 {fetcher.stats['fail']} 檔價格抓取失敗，已從樣本池剔除")

        payload = {
            "meta": {
                "as_of": as_of,
                "generated": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M HKT"),
                "markets": list(markets.keys()),
                "sources": fetcher.summary(),
                "warnings": warnings,
                "skipped": skipped,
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