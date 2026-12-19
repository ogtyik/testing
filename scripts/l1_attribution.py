# -*- coding: utf-8 -*-
"""
L1 歸因：把「板塊相對強弱」拆成「誰貢獻的」，並用等權重價差判斷廣度。

兩個量
  板塊超額(bp) = Σ wᵢ (rᵢ − r_SPY) × 10000            wᵢ 只用有價成分歸一化
  等權價差(bp) = (r_RSP − r_XL) × 10000                  RSP 系列，同一窗口

為什麼需要兩個
  超額回答「這個板塊比大盤強多少」；
  價差回答「這個強勢是龍頭帶動，還是一整片」。
  只有超額時，XLC（META 佔 21%）與 XLU（最大 12.9%）看起來一樣，但內涵完全不同。

已知偏差（必須揭露）
  權重取自當日持股快照，套用到整個窗口。急漲急跌的成分股權重會漂移，
  在 20 日窗口上實測造成 XLK +169bp、XLC +70bp 的回推誤差，其餘板塊多在 ±35bp 內。
  要完全消除需要 point-in-time 權重，本套件每日把持股快照寫入 data/weights/ 逐步累積。

資料
  權重：SSGA holdings-daily（每日）
  價格：Nasdaq 優先、Yahoo 備援（Yahoo 帶 adjclose，可消除除息偏差）

輸出
  out/attribution.json（含 5/20/60 三個窗口）
  out/weights/<as_of>/<ticker>.json（PIT 快照，供日後回補）
"""
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (fetch_price, http_get, load_price_cache, load_universe, num,
                    relative_path, ret_between, save_price_cache, set_price_budget,
                    trading_window, xlsx_rows)  # noqa: E402
from themes import theme_symbols  # noqa: E402

HOLD_URL = ("https://www.ssga.com/us/en/intermediary/library-content/"
            "products/fund-data/etfs/us/holdings-daily-us-en-{t}.xlsx")

TRACK_WARN_BP = 45
WORKERS = int(os.environ.get("WORKERS", "8"))


def fetch_holdings(ticker):
    blob = http_get(HOLD_URL.format(t=ticker.lower()), referer="https://www.ssga.com/",
                    accept="*/*")
    rows = xlsx_rows(blob)
    hdr = next(i for i, r in enumerate(rows) if r and str(r[0]).strip() == "Name")
    asof = None
    for r in rows[:hdr]:
        m = re.search(r"As of (\d{1,2}-[A-Za-z]{3}-\d{4})", " ".join(str(x) for x in r))
        if m:
            asof = datetime.strptime(m.group(1), "%d-%b-%Y").date().isoformat()
            break
    out = []
    for r in rows[hdr + 1:]:
        if len(r) < 5:
            continue
        sym = str(r[1]).strip()
        # 只接受純字母（可含 . 或 -）；帶數字的通常是內部識別碼（IXCZ6 之類）
        if not sym or not re.fullmatch(r"[A-Z][A-Z.\-]{0,9}", sym):
            continue
        w = num(r[4])
        if w is None or not (0 < w <= 100):
            continue
        out.append({"ticker": sym, "name": str(r[0]).strip(), "weight": w})
    return out, asof


def load_weights_fallback(t):
    """SSGA 抓不到時，退回 repo 已提交的最新 data/weights/<as_of>/<t>.json 快照。

    成分權重變化慢（再平衡以季為單位），落後幾天對歸因影響極小；
    這樣單一交易日 SSGA 掛掉不會讓整個 L1 歸零。找不到快照回 ([], None)。
    """
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "data", "weights")
    if not os.path.isdir(root):
        return [], None
    days = sorted(d for d in os.listdir(root) if os.path.isdir(os.path.join(root, d)))
    for asof in reversed(days):
        p = os.path.join(root, asof, f"{t}.json")
        if not os.path.exists(p):
            continue
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
        except (ValueError, OSError):
            continue
        hs = d.get("holdings") or []
        if hs:
            return hs, d.get("as_of") or asof
    return [], None


def build_window(holdings, prices, r_spy, d0, d1, tickers_meta, rsp_map):
    sectors = []
    for t, hs in holdings.items():
        priced, miss, w_priced = [], [], 0.0
        for h in hs:
            p = prices.get(h["ticker"])
            r = ret_between(p[0], d0, d1) if p else None
            if r is None:
                miss.append(h["ticker"])
                continue
            w_priced += h["weight"]
            priced.append({"ticker": h["ticker"], "name": h["name"],
                           "weight": h["weight"], "ret": r})
        if not priced or w_priced <= 0:
            continue

        total_bp = 0.0
        for c in priced:
            c["contrib_bp"] = round(c["weight"] / w_priced * (c["ret"] - r_spy) * 10000, 2)
            total_bp += c["contrib_bp"]

        priced.sort(key=lambda x: -x["contrib_bp"])
        abs_sum = sum(abs(c["contrib_bp"]) for c in priced)
        sq = sum(c["contrib_bp"] ** 2 for c in priced)
        pos_bp = sum(c["contrib_bp"] for c in priced if c["contrib_bp"] > 0)
        breadth = sum(c["weight"] for c in priced if c["ret"] > r_spy) / w_priced

        etf_ret = ret_between(prices[t][0], d0, d1) if t in prices else None
        implied = total_bp / 10000 + r_spy
        gap = round((implied - etf_ret) * 10000, 1) if etf_ret is not None else None

        rsp = rsp_map.get(t)
        eq = None
        if rsp and rsp in prices:
            r_rsp = ret_between(prices[rsp][0], d0, d1)
            if r_rsp is not None:
                eq = {
                    "ticker": rsp,
                    "ret": round(r_rsp, 6),
                    "excess_bp": round((r_rsp - r_spy) * 10000, 1),
                    "spread_bp": round((r_rsp - etf_ret) * 10000, 1) if etf_ret is not None else None,
                    "note": tickers_meta.get(rsp, {}).get("note", ""),
                }

        sectors.append({
            "ticker": t,
            "name": holdings[t][0].get("_sector_name") or t,
            "excess_bp": round(total_bp, 1),
            "sector_ret": round(implied, 6),
            "etf_ret": round(etf_ret, 6) if etf_ret is not None else None,
            "tracking_gap_bp": gap,
            "tracking_warn": bool(gap is not None and abs(gap) > TRACK_WARN_BP),
            "coverage_pct": round(w_priced / sum(h["weight"] for h in hs) * 100, 2),
            "constituents": len(hs),
            "priced": len(priced),
            "breadth_pct": round(breadth * 100, 1),
            "effective_n": round(abs_sum ** 2 / sq, 1) if sq else None,
            "top1_share_pct": round(priced[0]["contrib_bp"] / pos_bp * 100, 1) if pos_bp else None,
            "top3": priced[:3],
            "bottom2": priced[-2:],
            "missing": miss[:25],
            "missing_n": len(miss),
            "equal_weight": eq,
            # 這檔板塊 ETF 的價格基準：close＝未調整（Nasdaq）、adjclose＝已調整（Yahoo）
            "price_basis": (prices[t][2] if t in prices and prices[t] else None),
        })
    sectors.sort(key=lambda x: -x["excess_bp"])
    return sectors


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    u = load_universe()
    windows = u.get("windows", [5, 20, 60])
    override = os.environ.get("WINDOWS", "").strip()
    if override:
        try:
            windows = sorted({int(x) for x in override.split(",") if x.strip()})
        except ValueError:
            print(f"  WINDOWS 格式錯誤（{override}），改用預設 {windows}")
    bench = u["benchmark"]
    t_start = time.time()

    print(f"[L1] 歸因 | 窗口 {windows} | {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}")

    holdings, sector_names, hd_err = {}, {}, {}
    weights_fallback = {}  # ticker -> 用的快照 as_of（SSGA 掛掉時的降級紀錄）
    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = {ex.submit(fetch_holdings, t): t for t in u["sectors"]}
        for f in futs:
            t = futs[f]
            hs, asof = None, None
            try:
                hs, asof = f.result()
            except Exception as e:
                hd_err[t] = f"{type(e).__name__}: {str(e)[:120]}"
                print(f"  {t} 持股失敗 {hd_err[t]}")
            if not hs:
                # SSGA 不可達或解析不出成分：改用 repo 裡最新的 PIT 權重快照
                hs, asof = load_weights_fallback(t)
                if hs:
                    weights_fallback[t] = asof
                    print(f"  {t} 改用 repo 權重快照（as of {asof}，{len(hs)} 檔）")
            if hs:
                for h in hs:
                    h["_sector_name"] = u["sectors"][t]["name"]
                holdings[t] = hs
                sector_names[t] = u["sectors"][t]["name"]
    if not holdings:
        print("ERROR: 全部持股檔失敗，且 repo 內沒有可回退的權重快照")
        return 1
    n_const = len({h["ticker"] for hs in holdings.values() for h in hs})
    print(f"  持股 {len(holdings)} 個板塊、去重 {n_const} 檔")

    # 價格：成分股 + 11 檔 ETF + RSP 系列 + 基準 + 宏觀
    cache_path = os.path.join(outdir, ".price_cache.json")
    prices = load_price_cache(cache_path)
    todo = set()
    for hs in holdings.values():
        todo.update(h["ticker"] for h in hs)
    todo.update(holdings)
    todo.update(u["sectors"][t]["rsp"] for t in u["sectors"])
    todo.add(bench)
    todo.update(u.get("macros", {}))
    th_etfs, th_stocks, th_blob = theme_symbols()
    todo.update(th_etfs)
    todo.update(th_stocks)
    etf_like = set(holdings) | {u["sectors"][t]["rsp"] for t in u["sectors"]} \
        | {bench} | set(u.get("macros", {})) | set(th_etfs)
    todo = sorted(s for s in todo if s not in prices)
    print(f"  價格：快取 {len(prices)} 檔，待抓 {len(todo)} 檔")

    if todo:
        # 抓價全域預算（預設 600s，可用 PRICE_BUDGET_SECONDS 覆寫）：
        # 用盡後不再發新請求，用已抓到的部分繼續，避免單一來源掛死拖到 GitHub job timeout。
        set_price_budget()
        t0 = time.time()
        ok, fail = 0, []
        with ThreadPoolExecutor(max_workers=WORKERS) as ex:
            futs = {}
            for s in todo:
                ac = "etf" if s in etf_like else "stocks"
                futs[ex.submit(fetch_price, s, ac)] = s
            done = 0
            for f in futs:
                s = futs[f]
                try:
                    series, src, adj = f.result()
                    if series:
                        prices[s] = (series, src, adj)
                        ok += 1
                    else:
                        fail.append(s)
                        print(f"  ✗ {s} 無資料", flush=True)
                except Exception as e:
                    fail.append(s)
                    print(f"  ✗ {s} 例外：{type(e).__name__}: {str(e)[:80]}", flush=True)
                done += 1
                # 增量落盤：被 job timeout 砍掉時，已抓到的部分留得下來，
                # 同日重跑只需補剩餘的檔（配合 workflow 的價格快取 artifact）。
                if done % 100 == 0:
                    try:
                        save_price_cache(cache_path, prices)
                    except OSError:
                        pass
        print(f"  {ok}/{len(todo)} 成功，耗時 {time.time()-t0:.0f}s，失敗 {len(fail)}")
        if fail:
            print("  失敗：" + ", ".join(fail[:12]) + (" …" if len(fail) > 12 else ""))
        save_price_cache(cache_path, prices)

    if bench not in prices:
        print("ERROR: 基準 SPY 抓不到")
        return 1

    dates = sorted(prices[bench][0])
    as_of = dates[-1].isoformat()
    src_count = {}
    for s, (_ser, src, _adj) in prices.items():
        src_count[src] = src_count.get(src, 0) + 1
    print(f"  資料截止 {as_of}；來源分佈 {src_count}")

    rsp_map = {t: u["sectors"][t]["rsp"] for t in u["sectors"]}
    rsp_meta = {}
    for t in u["sectors"]:
        rsp_meta[u["sectors"][t]["rsp"]] = {"note": u["sectors"][t].get("rsp_note", "")}

    out_windows = {}
    for n in windows:
        d0, d1 = trading_window(dates, n)
        if not d0:
            continue
        r_spy = prices[bench][0][d1] / prices[bench][0][d0] - 1
        sectors = build_window(holdings, prices, r_spy, d0, d1, rsp_meta, rsp_map)
        for s in sectors:
            s["name"] = sector_names.get(s["ticker"], s["name"])
        out_windows[str(n)] = {
            "start": d0.isoformat(), "end": d1.isoformat(), "trading_days": n,
            "spy_ret": round(r_spy, 6), "sectors": sectors,
        }
        print(f"\n  [{n} 日] {d0} → {d1}  SPY {r_spy*100:+.2f}%")
        for s in sectors:
            eq = s["equal_weight"]
            spr = "n/a" if not eq or eq["spread_bp"] is None else f"{eq['spread_bp']:+.0f}"
            flag = "⚠" if s["tracking_warn"] else " "
            print(f"    {s['name']:<5s} 超額{s['excess_bp']:>7.0f}bp  廣度{s['breadth_pct']:>5.1f}%"
                  f"  價差{spr:>6s}bp  覆蓋{s['coverage_pct']:>6.2f}%{flag}")

    # 近 10 個交易日的 20 日超額序列（用 ETF 價格，供 L4 判斷排名動能）
    rolling = {}
    tails = dates[-10:]
    for t in holdings:
        if t not in prices:
            continue
        row = []
        for d in tails:
            d0r, d1r = trading_window([x for x in dates if x <= d], 20)
            if not d0r:
                continue
            r = ret_between(prices[t][0], d0r, d1r)
            rb = ret_between(prices[bench][0], d0r, d1r)
            if r is None or rb is None:
                continue
            row.append({"date": d1r.isoformat(), "ex_bp": round((r - rb) * 10000, 1)})
        rolling[t] = row

    # 60 日相對強弱路徑（供報告畫走勢圖）
    paths = {}
    for t in holdings:
        if t in prices:
            paths[t] = [{"date": d.isoformat(), "rel": round(v, 6)}
                        for d, v in relative_path(prices[t][0], prices[bench][0], dates, 60)]

    # 價格基準統計：混用時要講清楚偏差方向（未調整者除息被低估）
    basis_count = {}
    for _t in list(holdings) + [bench]:
        _p = prices.get(_t)
        _b = _p[2] if _p else None
        if _b:
            basis_count[_b] = basis_count.get(_b, 0) + 1
    basis_mixed = len([k for k, v in basis_count.items() if v]) > 1
    basis_note = ("混用未調整（Nasdaq close）與已調整（Yahoo adjclose）：除息日落在窗口內的高息板塊"
                  "（XLE／XLU／XLP／XLRE）超額會被系統性低估，偏低幅度約等於窗口內股息率，"
                  "方向是「高息板塊偏弱」。設 PRICE_PREF=yahoo 可全部改用 adjclose。"
                  if basis_mixed else
                  "本次全部同一基準（adjclose 已調整，或全部 close 未調整），無跨板塊基準差。")

    payload = {
        "layer": "L1",
        "as_of": as_of,
        "windows": out_windows,
        "rolling_ex20": rolling,
        "strength_path": paths,
        "meta": {
            "benchmark": bench,
            "price_sources": src_count,
            "price_basis": {"counts": basis_count, "mixed": basis_mixed, "note": basis_note},
            "constituents": n_const,
            "holdings_errors": hd_err,
            "holdings_fallback": weights_fallback,
            "method": "excess_bp = Σ wᵢ(rᵢ − r_SPY)×10000，wᵢ 對有價成分歸一化；"
                      "equal_weight 為 RSP 系列與 XL 系列同窗口價差",
            "bias_note": f"權重為當日快照，套用整個窗口；追蹤差超過 {TRACK_WARN_BP}bp 標記 ⚠",
        },
    }
    with open(os.path.join(outdir, "attribution.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    # PIT 權重快照（供日後回補歷史權重）
    wdir = os.path.join(outdir, "weights", as_of)
    os.makedirs(wdir, exist_ok=True)
    for t, hs in holdings.items():
        with open(os.path.join(wdir, f"{t}.json"), "w", encoding="utf-8") as f:
            json.dump({"as_of": as_of, "ticker": t, "holdings": hs}, f, ensure_ascii=False, indent=1)

    print(f"\n[L1] 完成，耗時 {time.time()-t_start:.0f}s → {outdir}/attribution.json")
    return 0 if out_windows else 1


if __name__ == "__main__":
    sys.exit(main())