#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""恒指牛熊證「精確收回價梯級」（v5.30・2026-12-14 新增）。

解決嘅問題：恒生 cbbcBandChart 每邊最多 10 條、100 點一格，計唔準「1.5% 內幾多張」。
例：12-11 熊證 1.5% 內，分箱口徑 410 張（含 22,500–22,599 整格），精確值 358 張。

做法：
1) 抓港交所當月包 https://www.hkex.com.hk/eng/cbbc/download/CBBC{MM}.zip
   （UTF-16 + tab；包內係當月至今全部交易日，漏跑幾日都補得返）
2) 只留 Underlying=HSI，街貨份數 ÷ 換股比率 ÷ 50 = 相當期指張數
3) 剔除當日已被收回嘅死證：牛證 收回價 < 當日最低、熊證 收回價 > 當日最高
   （高低點取騰訊 hkHSI 日線；只用收市價會漏掉日內插針掃走嘅一大批，
    例如 12-11 恒指低見 21,893，收市 22,227，用收市價計牛證會多算 2,352 張）
4) 回傳 {"date","spot","range","bull":[[call,張],…],"bear":[…]}，
   main.py 會塞入 data["cbbc_street"]["ladder"]，cbbc.analysis() 就轉精確口徑。

跨月處理：目標日唔在當月包（例如 12-01 跑、要 11-28）就抓上一個月包。

用法：
  python -m briefing.cbbc_ladder                  # 印最新交易日 JSON
  python -m briefing.cbbc_ladder --check          # 只印雙邊總量（對 sumBull/sumBear）
  python -m briefing.cbbc_ladder --date 2026-12-11 --out ladder.json
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import io
import json
import sys
import time
import zipfile
from collections import defaultdict

import requests

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
HKEX = "https://www.hkex.com.hk/eng/cbbc/download/CBBC%02d.zip"
HSI_K = ("https://web.ifzq.gtimg.cn/appstock/app/hkfqkline/get"
         "?param=hkHSI,day,,,120,qfq")
LOT = 50.0          # 恒指期貨每點 50 港元
TIMEOUT = 90


def _num(s, d=0.0):
    try:
        return float(str(s).replace(",", ""))
    except Exception:
        return d


def _get(url: str, tries: int = 3, headers: dict | None = None) -> "requests.Response":
    """帶退避重試（港交所偶發 TLS reset／SSLError，實測同一秒重試即成）。"""
    last = None
    hdr = headers or {"User-Agent": UA, "Referer": "https://www.hkex.com.hk/"}
    for i in range(tries):
        try:
            r = requests.get(url, headers=hdr, timeout=TIMEOUT)
            r.raise_for_status()
            return r
        except Exception as exc:  # noqa: BLE001
            last = exc
            if i + 1 < tries:
                time.sleep(1.5 * (i + 1))
    raise last  # type: ignore[misc]


def fetch_month(y: int, m: int) -> list:
    """抓某月包並解析成 [{date, side, shares, call}]（只含 HSI）。"""
    r = _get(HKEX % m)
    z = zipfile.ZipFile(io.BytesIO(r.content))
    out = []
    for name in z.namelist():
        if not name.lower().endswith(".csv"):
            continue
        text = z.read(name).decode("utf-16", errors="replace")
        rows = [x for x in csv.reader(io.StringIO(text), delimiter="\t") if len(x) >= 19]
        if not rows:
            continue
        idx = {h.strip(): i for i, h in enumerate(rows[0])}
        if "Call Level" not in idx:
            continue

        def g(r, k):
            i = idx.get(k)
            return r[i] if i is not None and i < len(r) else ""

        for r in rows[1:]:
            if g(r, "Underlying").strip().upper() != "HSI":
                continue
            units = _num(g(r, "No. of CBBC still out in market *"))
            call = _num(g(r, "Call Level"))
            ratio = _num(g(r, "Ent. Ratio^"))
            if units <= 0 or call <= 0 or ratio <= 0:
                continue
            out.append({"date": g(r, "Trade Date").strip(),
                        "side": g(r, "Bull/Bear").strip().lower(),
                        "shares": units / ratio / LOT,
                        "call": call})
    return out


def hsi_daily() -> dict:
    """{date: (close, high, low)}；騰訊日線列序 date/open/close/high/low。"""
    r = _get(HSI_K, headers={"User-Agent": UA})
    j = r.json()["data"]["hkHSI"]
    k = j.get("qfqday") or j.get("day") or []
    out = {}
    for row in k:
        if len(row) > 4 and row[2]:
            try:
                out[row[0]] = (float(row[2]), float(row[3]), float(row[4]))
            except Exception:
                continue
    return out


def build(date_str: str | None = None) -> dict:
    """回傳最新（或指定）交易日的精確梯級。抓不到就拋異常，由調用方退回分箱口徑。"""
    today = dt.date.today()
    want = dt.date.fromisoformat(date_str) if date_str else today
    months = [(want.year, want.month)]
    prev = want.replace(day=1) - dt.timedelta(days=1)
    if (prev.year, prev.month) not in months:
        months.append((prev.year, prev.month))
    if (today.year, today.month) not in months:
        months.append((today.year, today.month))

    rows, errs = [], []
    for y, m in months:
        try:
            got = fetch_month(y, m)
            if got:
                rows += got
        except Exception as exc:  # noqa: BLE001
            errs.append(f"{y}-{m:02d}: {type(exc).__name__}")
    if not rows:
        raise RuntimeError("港交所月包取不到：" + ("；".join(errs) or "空檔"))

    dates = sorted({r["date"] for r in rows})
    day = date_str if (date_str and date_str in dates) else dates[-1]
    day_rows = [r for r in rows if r["date"] == day]
    hl_all = hsi_daily()
    hl = hl_all.get(day)
    if not hl:
        raise RuntimeError(f"騰訊日線冇 {day}，無法剔除死證")
    close, high, low = hl

    def _agg(rows_of_day: list, lw: float, hg: float):
        agg = {"bull": defaultdict(float), "bear": defaultdict(float)}
        dropped = 0
        for r in rows_of_day:
            bull = r["side"].startswith("bull")
            if bull and r["call"] >= lw:      # 日內已 KO
                dropped += 1
                continue
            if (not bull) and r["call"] <= hg:
                dropped += 1
                continue
            agg["bull" if bull else "bear"][r["call"]] += r["shares"]
        return agg, dropped

    by_date = defaultdict(list)
    for r in rows:
        by_date[r["date"]].append(r)

    agg, dropped = _agg(by_date[day], low, high)

    # 六日趨勢（同一份月包，唔使再抓）：只用有港股日線高低點嘅日子，口徑同當日一致
    hist = []
    for d in dates[-8:]:
        if d not in hl_all:
            continue
        c2, h2, l2 = hl_all[d]
        a2, _ = _agg(by_date[d], l2, h2)
        hist.append({"date": d,
                     "bull": round(sum(a2["bull"].values()), 1),
                     "bear": round(sum(a2["bear"].values()), 1)})
    hist = hist[-6:]

    return {"date": day,
            "requested": date_str,
            "spot": close,
            "range": {"high": high, "low": low},
            "n_dropped": dropped,
            "bull": [[int(k), round(v, 1)] for k, v in sorted(agg["bull"].items())],
            "bear": [[int(k), round(v, 1)] for k, v in sorted(agg["bear"].items())],
            "hist": hist}


def as_street(lad: dict) -> dict:
    """把精確梯級轉成 `sources.collect_cbbc_street()` 同一結構的街貨 dict。

    用途：恒生 cbbcBandChart 全組源失效時（2026-12-14 實測整站只回 391 bytes HTML），
    港交所月包仍然可以重建成個模組——唔止總量，連 100 點檔位、重貨帶、六日趨勢都有，
    唔會因為一個源死就整段牛熊分析消失。
    """
    def _bands(pairs: list) -> list:
        m: dict = defaultdict(float)
        for call, q in pairs:
            m[int(float(call)) // 100 * 100] += float(q or 0)
        return [(lo, round(v, 1)) for lo, v in sorted(m.items(), key=lambda kv: -kv[0])]

    def _heavy(bands: list):
        if not bands:
            return None
        lo, v = max(bands, key=lambda kv: kv[1])
        return {"band": f"{lo}-{lo + 99}", "count": v}

    bull, bear = _bands(lad.get("bull") or []), _bands(lad.get("bear") or [])
    tb = round(sum(v for _, v in bull), 1)
    tr = round(sum(v for _, v in bear), 1)
    ratio = (f"牛證 {tb / (tb + tr) * 100:.1f}% : 熊證 {tr / (tb + tr) * 100:.1f}%"
             f"（數據日期 {lad.get('date')} 收市後）") if tb + tr else ""
    hist = lad.get("hist") or []
    day = lad.get("date") or ""
    url = HKEX % dt.date.fromisoformat(day).month if day else "https://www.hkex.com.hk/"
    return {"status": "ok", "bull": bull[:30], "bear": bear[:30],
            "date": day or None,
            "ratio": ratio, "note": ratio,
            "history": {"order": "舊→新（最後一項＝最新交易日）",
                        "dates": [h["date"] for h in hist],
                        "bull": [h["bull"] for h in hist],
                        "bear": [h["bear"] for h in hist]},
            "bull_heavy": _heavy(bull), "bear_heavy": _heavy(bear),
            "unit": "相對期指張數（港交所 CBBC 月包：街貨份數 ÷ 換股比率 ÷ 50；同恒生 band 同口徑）",
            "coverage": "全市場口徑（港交所牛熊證每日街貨報告，Underlying=HSI）",
            "cadence": "收市後 T-1 結算值（月包於下一個交易日更新）",
            "source": "hkex_cbbc_ladder",
            "source_url": url,
            "ladder": lad}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--date", help="YYYY-MM-DD，預設包內最新交易日")
    ap.add_argument("--out", help="寫出 JSON 路徑，預設印到 stdout")
    ap.add_argument("--check", action="store_true", help="只印雙邊總量")
    a = ap.parse_args()
    d = build(a.date)
    tb = sum(v for _, v in d["bull"])
    tr = sum(v for _, v in d["bear"])
    if a.check:
        print(f'{d["date"]} 現貨 {d["spot"]:.2f}｜牛 {tb:,.1f}｜熊 {tr:,.1f}'
              f'｜牛佔 {tb / (tb + tr) * 100:.1f}%｜剔除 {d["n_dropped"]} 隻')
        return
    txt = json.dumps(d, ensure_ascii=False)
    if a.out:
        with open(a.out, "w", encoding="utf-8") as fh:
            fh.write(txt)
        print(f'{d["date"]} 牛 {tb:,.1f}／熊 {tr:,.1f} → {a.out}', file=sys.stderr)
    else:
        print(txt)


if __name__ == "__main__":
    main()