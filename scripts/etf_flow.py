# -*- coding: utf-8 -*-
"""
產業 ETF 資金流（淨申贖）擷取器 —— 純標準庫，零第三方依賴。

用途：把「板塊相對強弱」升級成「板塊實際被買還是被賣」。價格告訴你誰在漲，
份額告訴你錢是不是真的進去；兩者背離（漲但贖回）通常比單純的漲跌更有信息量。

資料源（2026-12-12 實測，本機直連可用）
  SSGA / Select Sector SPDR
  https://www.ssga.com/us/en/intermediary/library-content/products/fund-data/etfs/us/navhist-us-en-{ticker}.xlsx
  表頭：Date | NAV | Shares Outstanding | Total Net Assets
  深度：多數 XL* 回溯至 2003-12（約 5,169 個交易日）；XLC 自 2018-06、XLRE 自 2015-10
  更新：T+1（收盤後次一工作日早上可見），單檔約 2.4 秒、約 270 KB

計算
  flow_t   = (shares_t − shares_{t−1}) × NAV_t          當日淨申贖（美元）
  flow_pct = flow_t / AUM_{t−1}                          佔前一日規模比重
  聚合     = 近 1 / 5 / 20 個交易日累計
  z20      = 近 20 日累計 flow_pct 在過去 252 交易日所有同長窗口中的標準分數

健全性檢查
  |shares_t × NAV_t − AUM_t| / AUM_t 應 ≈ 0；實測為 0.0 或 1e-8。

輸出
  out/etf_flow.json   結構化結果（含 source 與 method，便於回溯）
  out/etf_flow.csv    表格版
  $GITHUB_STEP_SUMMARY 若存在，附一段 Markdown 表格到 Actions 摘要
"""
import csv
import io
import json
import os
import re
import ssl
import sys
import time
import urllib.error
import urllib.request
import zipfile
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

SSGA_URL = ("https://www.ssga.com/us/en/intermediary/library-content/"
            "products/fund-data/etfs/us/navhist-us-en-{ticker}.xlsx")

CORE_SECTORS = {
    "XLK": "科技", "XLF": "金融", "XLV": "醫療", "XLI": "工業",
    "XLP": "必需消費", "XLY": "可選消費", "XLE": "能源",
    "XLB": "原材料", "XLU": "公用事業", "XLC": "通訊服務", "XLRE": "房地產",
}


def http_get(url, referer="https://www.ssga.com/", timeout=45, tries=3, backoff=2.0):
    last = None
    for i in range(tries):
        req = urllib.request.Request(url, headers={
            "User-Agent": UA,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": referer,
        })
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=CTX) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise  # 這類錯誤重試無用，交給上層記錄
            last = e
        except Exception as e:
            last = e
        time.sleep(backoff * (i + 1))
    raise last


def xlsx_rows(blob):
    """只依賴標準庫的 xlsx 讀取（sharedStrings + 第一個 worksheet）。"""
    z = zipfile.ZipFile(io.BytesIO(blob))
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall(f"{NS}si"):
            shared.append("".join(t.text or "" for t in si.iter(f"{NS}t")))
    sheets = sorted(n for n in z.namelist() if re.match(r"xl/worksheets/sheet\d+\.xml$", n))
    if not sheets:
        raise ValueError("xlsx 內找不到 worksheet")
    root = ET.fromstring(z.read(sheets[0]))
    rows = []
    for row in root.iter(f"{NS}row"):
        cells = {}
        for c in row.findall(f"{NS}c"):
            m = re.match(r"([A-Z]+)", c.get("r", ""))
            idx = 0
            if m:
                for ch in m.group(1):
                    idx = idx * 26 + (ord(ch) - 64)
            t, v = c.get("t"), c.find(f"{NS}v")
            if t == "s" and v is not None and v.text:
                n = int(v.text)
                val = shared[n] if n < len(shared) else ""
            else:
                val = v.text if v is not None else ""
            cells[idx] = val
        if cells:
            rows.append([cells.get(i, "") for i in range(1, max(cells) + 1)])
    return rows


def num(x):
    try:
        return float(str(x).replace(",", ""))
    except (TypeError, ValueError):
        return None


def parse_ssga_navhist(blob):
    rows = xlsx_rows(blob)
    header_idx = None
    for i, r in enumerate(rows[:10]):
        if r and str(r[0]).strip().lower() == "date":
            header_idx = i
            break
    if header_idx is None:
        raise ValueError("找不到表頭（第一欄應為 Date）")
    out = []
    for r in rows[header_idx + 1:]:
        if not r or not re.match(r"\d{1,2}-[A-Za-z]{3}-\d{4}", str(r[0]).strip()):
            continue
        d = datetime.strptime(str(r[0]).strip(), "%d-%b-%Y").date()
        nav = num(r[1]) if len(r) > 1 else None
        sh = num(r[2]) if len(r) > 2 else None
        aum = num(r[3]) if len(r) > 3 else None
        if nav is None or not nav:
            continue
        out.append({"date": d, "nav": nav, "shares": sh, "aum": aum})
    out.sort(key=lambda x: x["date"])
    return out


def compute_series(series):
    clean = [dict(p) for p in series if p.get("shares") is not None]
    for p in clean:
        if p.get("aum") is None:
            p["aum"] = p["shares"] * p["nav"]
    for i, p in enumerate(clean):
        if i == 0:
            p["flow"], p["flow_pct"] = None, None
            continue
        prev = clean[i - 1]
        p["flow"] = (p["shares"] - prev["shares"]) * p["nav"]
        base = prev["aum"] or prev["shares"] * prev["nav"]
        p["flow_pct"] = p["flow"] / base if base else None
    return clean


def window_sum(clean, n, field="flow"):
    vals = [p[field] for p in clean[-n:] if p.get(field) is not None]
    return sum(vals) if vals else None


def zscore_20d(clean, n=20, lookback=252):
    pct = [p["flow_pct"] for p in clean if p["flow_pct"] is not None]
    if len(pct) < n + 20:
        return None
    s = pct[-lookback:]
    if len(s) < n + 10:
        return None
    wins = [sum(s[i:i + n]) for i in range(0, len(s) - n + 1)]
    cur, mu = wins[-1], sum(wins) / len(wins)
    var = sum((w - mu) ** 2 for w in wins) / max(1, len(wins) - 1)
    sd = var ** 0.5
    return None if sd == 0 else (cur - mu) / sd


def fmt_money(v):
    if v is None:
        return "n/a"
    sign = "-" if v < 0 else "+"
    v = abs(v)
    if v >= 1e9:
        return f"{sign}{v / 1e9:.2f}B"
    if v >= 1e6:
        return f"{sign}{v / 1e6:.1f}M"
    return f"{sign}{v / 1e3:.0f}K"


def build_one(ticker, name):
    url = SSGA_URL.format(ticker=ticker.lower())
    t0 = time.time()
    clean = compute_series(parse_ssga_navhist(http_get(url)))
    if not clean:
        raise ValueError("解析後無有效資料")
    last = clean[-1]
    aum = last.get("aum") or last["shares"] * last["nav"]
    drift = abs(last["shares"] * last["nav"] - aum) / aum if aum else None
    z = zscore_20d(clean)
    return {
        "ticker": ticker,
        "name": name,
        "as_of": last["date"].isoformat(),
        "nav": round(last["nav"], 4),
        "shares": last["shares"],
        "aum": round(aum, 2),
        "history_start": clean[0]["date"].isoformat(),
        "history_days": len(clean),
        "flow_1d": round(last["flow"], 2) if last.get("flow") is not None else None,
        "flow_5d": round(window_sum(clean, 5) or 0, 2),
        "flow_20d": round(window_sum(clean, 20) or 0, 2),
        "flow_20d_pct_aum": round((window_sum(clean, 20) or 0) / aum, 6) if aum else None,
        "flow_20d_z": round(z, 3) if z is not None else None,
        "integrity_err": round(drift, 8) if drift is not None else None,
        "source": url,
        "elapsed_s": round(time.time() - t0, 1),
    }


def write_summary(payload, path):
    lines = [
        f"## 產業 ETF 資金流（as of {payload['as_of']}）",
        "",
        "| 板塊 | ETF | 20 日淨申贖 | 佔 AUM | z20 | 規模 |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for r in payload["rows"]:
        pct = f"{r['flow_20d_pct_aum'] * 100:+.2f}%" if r["flow_20d_pct_aum"] is not None else "n/a"
        z = f"{r['flow_20d_z']:+.2f}" if r["flow_20d_z"] is not None else "n/a"
        lines.append(
            f"| {r['name']} | {r['ticker']} | {fmt_money(r['flow_20d'])} | {pct} | {z} | "
            f"{r['aum'] / 1e9:.1f}B |"
        )
    if payload["errors"]:
        lines += ["", "**失敗標的**：" + "；".join(f"{e['ticker']}({e['error'][:60]})" for e in payload["errors"])]
    lines.append("")
    lines.append("> flow = Δshares × NAV；資料源 SSGA navhist，T+1。z20 為近 20 日累計佔比相對過去一年同長窗口的標準分。")
    with open(path, "a", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def main():
    outdir = os.environ.get("OUT_DIR", "out")
    os.makedirs(outdir, exist_ok=True)
    only = [t.strip().upper() for t in os.environ.get("TICKERS", "").split(",") if t.strip()]
    universe = {k: v for k, v in CORE_SECTORS.items() if not only or k in only}

    print(f"ETF flow | {len(universe)} tickers | {datetime.now(timezone.utc):%Y-%m-%d %H:%M UTC}")
    rows, errors = [], []
    for tk, nm in universe.items():
        try:
            r = build_one(tk, nm)
            rows.append(r)
            print(f"  {tk:5s} {nm:<5s} as_of={r['as_of']} 20d={fmt_money(r['flow_20d']):>9s} "
                  f"z20={r['flow_20d_z']}  rows={r['history_days']}  drift={r['integrity_err']}  {r['elapsed_s']}s")
        except Exception as e:
            errors.append({"ticker": tk, "error": f"{type(e).__name__}: {str(e)[:160]}"})
            print(f"  {tk:5s} FAIL {type(e).__name__}: {str(e)[:120]}")

    as_of = max((r["as_of"] for r in rows), default=None)
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "as_of": as_of,
        "rows": rows,
        "errors": errors,
        "method": "flow_t = (shares_t - shares_t-1) * NAV_t；來源 SSGA navhist（T+1）",
    }

    with open(os.path.join(outdir, "etf_flow.json"), "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)

    with open(os.path.join(outdir, "etf_flow.csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["ticker", "name", "as_of", "nav", "shares", "aum",
                    "flow_1d", "flow_5d", "flow_20d", "flow_20d_pct_aum", "flow_20d_z"])
        for r in rows:
            w.writerow([r["ticker"], r["name"], r["as_of"], r["nav"], r["shares"], r["aum"],
                        r["flow_1d"], r["flow_5d"], r["flow_20d"],
                        r["flow_20d_pct_aum"], r["flow_20d_z"]])

    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary and rows:
        write_summary(payload, summary)

    print(f"\nas_of={as_of}  rows={len(rows)}  errors={len(errors)}  -> {outdir}")
    if not rows:
        print("ERROR: 全部標的都失敗，沒有任何可用資料")
        return 1
    if errors:
        print(f"WARNING: {len(errors)} 個標的失敗，其餘已照常輸出")
    return 0


if __name__ == "__main__":
    sys.exit(main())