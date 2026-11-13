#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""離線端到端測試：假 http_get 餵五個來源嘅真實格式 payload，睇成條 pipeline（解析→CSV→
manifest→quality report）係咪啱。唔連網。

    python tests/test_fetch_gold_parsers.py
"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import fetch_gold as fg  # noqa: E402

YAHOO = {"chart": {"result": [{
    "timestamp": [1763003400, 1763005200, 1763007000],
    "meta": {"chartPreviousClose": 4000.0},
    "indicators": {"quote": [{
        "open": [4000.0, 4005.0, 4010.0], "high": [4008.0, 4012.0, 4020.0],
        "low": [3998.0, 4003.0, 4008.0], "close": [4005.0, 4010.0, 4018.0],
        "volume": [1200, 1500, None]}]}}]}}

STOOQ = ("Date,Time,Open,High,Low,Close\r\n"
         "2025-11-13,09:30:00,4000.0,4008.0,3998.0,4005.0\r\n"
         "2025-11-13,10:00:00,4005.0,4012.0,4003.0,4010.0\r\n"
         "2025-11-13,10:30:00,4010.0,4020.0,4008.0,4018.0\r\n")

EASTMONEY = {"rc": 0, "data": {
    "name": "沪金主力", "code": "AU0",
    "klines": ["2025-11-13 17:30,4000.0,4005.0,4008.0,3998.0,1234,4936000000",
               "2025-11-13 18:00,4005.0,4010.0,4012.0,4003.0,1400,5614000000",
               "2025-11-13 18:30,4010.0,4018.0,4020.0,4008.0,900,3616000000"]}}

SINA = ('var _x=([{"date":"2025-11-13 17:30:00","o":"4000.5","h":"4008.2","l":"3998.1",'
        '"c":"4005.3","v":"321"},{"date":"2025-11-13 18:00:00","o":"4005.3","h":"4012.4",'
        '"l":"4003.0","c":"4010.1","v":"400"}]);')

QQ = {"code": 0, "msg": "", "data": {"hfxau": {"m30": [
    ["202511131730", "4000.0", "4005.0", "4008.0", "3998.0", "17"],
    ["202511131800", "4005.0", "4010.0", "4012.0", "4003.0", "22"]]}}}


def fake_get(url, headers=None, timeout=25, tries=3):
    if "finance.yahoo.com" in url:
        return json.dumps(YAHOO).encode(), None
    if "stooq.com" in url:
        return STOOQ.encode(), None
    if "push2his.eastmoney.com" in url:
        return json.dumps(EASTMONEY).encode(), None
    if "sina.com.cn" in url:
        return SINA.encode(), None
    if "ifzq.gtimg.cn" in url:
        return json.dumps(QQ).encode(), None
    if "binance" in url:
        return json.dumps(BINANCE_PAGE).encode(), None
    return None, "unrouted url: %s" % url[:60]


BINANCE_PAGE = [[1763026200000, "4000.0", "4008.0", "3998.0", "4005.0", "12"],
                [1763028000000, "4005.0", "4012.0", "4003.0", "4010.0", "15"],
                [1763029800000, "4010.0", "4020.0", "4008.0", "4018.0", "9"]]


def fake_get_crash(url, headers=None, timeout=25, tries=3):
    """ simulate 一個源內部炸咗（第一輪 artifact 冇 manifest 就係呢種情況）。"""
    if "push2his.eastmoney.com" in url:
        raise RuntimeError("simulated source crash")
    return fake_get(url, headers=headers, timeout=timeout, tries=tries)


def test_binance_pagination():
    """分頁：第一頁照 startTime 畀 3 欄，跟住落去就返空陣 -> 應該停低唔會無限 loop。"""
    calls = {"n": 0}

    def get(url, headers=None, timeout=25, tries=1):
        calls["n"] += 1
        import urllib.parse as up
        q = dict(kv.split("=") for kv in up.urlparse(url).query.split("&"))
        if calls["n"] == 1:
            st = int(q["startTime"])
            return json.dumps([[st + i * 1800000, "4000.0", "4008.0", "3998.0", "4005.0", "12"]
                               for i in range(3)]).encode(), None
        return b"[]", None

    fg.http_get = get
    from datetime import date, datetime, timezone
    d0 = date(2025, 11, 13)
    t0 = int(datetime.combine(d0, datetime.min.time()).replace(
        tzinfo=timezone.utc).timestamp())
    rows, err = fg.binance_kline("PAXGUSDT", 30, d0, date(2025, 11, 15))
    ok = len(rows) == 3 and calls["n"] == 2 and rows[0][0] == t0
    print("  %-30s %s (pages=%d, rows=%d)" % ("binance 分頁 + 停止", "PASS" if ok else "FAIL",
                                              calls["n"], len(rows)))
    return ok


def main():
    print("\n[1] binance 分頁")
    pg_ok = test_binance_pagination()

    fg.http_get = fake_get
    tmp = tempfile.mkdtemp(prefix="gold_test_")
    rc = fg.main(["--out-dir", tmp, "--interval", "30",
                  "--start", "2025-11-01", "--end", "2025-11-15",
                  "--only", "yahoo,stooq,eastmoney,sina,tencent,binance"])
    print("\nmain() exit:", rc)

    checks = []
    man = json.load(open(os.path.join(tmp, "manifest.json"), encoding="utf-8"))
    by = {s["source"]: s for s in man["sources"]}
    checks.append(("所有源全部 OK", all(v["status"] == "OK" for v in by.values())))
    checks.append(("binance 3 行 + 有量", by["binance_PAXGUSDT"]["rows"] == 3
                   and by["binance_PAXGUSDT"]["volume_nonzero"] is True))
    checks.append(("binance 09:30 UTC", by["binance_PAXGUSDT"]["first_utc"] == "2025-11-13 09:30"))
    checks.append(("yahoo 3 行 / volume", by["yahoo_GC=F"]["rows"] == 3
                   and by["yahoo_GC=F"]["volume_nonzero"] is True))
    checks.append(("stooq 無 volume 欄 -> 0", by["stooq_xauusd"]["volume_nonzero"] is False))
    checks.append(("eastmoney 名+北京時間 -> UTC",
                   by["em_113_AU0"]["first_utc"] == "2025-11-13 09:30"
                   and "沪金主力" in by["em_113_AU0"]["note"]))
    checks.append(("sina XAU 北京->UTC", by["sina_XAU"]["first_utc"] == "2025-11-13 09:30"))
    checks.append(("yahoo UTC 唔轉", by["yahoo_GC=F"]["first_utc"] == "2025-11-13 03:10"))
    # Yahoo 60 分鐘 ladder：兩年主軸靠 60m，要有 aux 記錄 + 檔
    checks.append(("yahoo 60m aux 存在", by.get("yahoo_GC=F_60m", {}).get("kind") == "aux"
                   and by["yahoo_GC=F_60m"]["interval_min"] == 60))
    checks.append(("yahoo 日線 aux 存在", by.get("yahoo_GC=F_daily", {}).get("kind") == "aux"))
    checks.append(("manifest 有 kind 欄",
                   "kind" in open(os.path.join(tmp, "manifest.csv"), encoding="utf-8").readline()))
    files = sorted(os.listdir(tmp))
    checks.append(("CSV 全部出齊", len([f for f in files if f.endswith(".csv")]) >= 12))
    checks.append(("60m CSV 出檔", "yahoo_GC_F_60m.csv" in files))
    checks.append(("quality_report 有覆核",
                   "重疊" in open(os.path.join(tmp, "quality_report.md"), encoding="utf-8").read()))
    # 同一個 30m 時點，五個源應該對得住（fixture 收市價一致）
    qr = open(os.path.join(tmp, "quality_report.md"), encoding="utf-8").read()
    checks.append(("覆核判定『對得住』", "對得住" in qr))
    checks.append(("binance 分頁停止", pg_ok))

    print("\n[crash] 一個源內部炸咗，其餘源要照樣出數、manifest 照寫")
    fg.http_get = fake_get_crash
    tmp2 = tempfile.mkdtemp(prefix="gold_crash_")
    rc2 = fg.main(["--out-dir", tmp2, "--interval", "30", "--start", "2025-11-01",
                   "--end", "2025-11-15", "--only", "yahoo,eastmoney,binance"])
    man2 = json.load(open(os.path.join(tmp2, "manifest.json"), encoding="utf-8"))
    by2 = {s["source"]: s for s in man2["sources"]}
    checks.append(("崩潰源記入 manifest", "CRASH" in by2.get("eastmoney", {}).get("error", "")))
    checks.append(("崩潰後其餘源照樣 OK", by2.get("yahoo_GC=F", {}).get("status") == "OK"
                   and by2.get("binance_PAXGUSDT", {}).get("status") == "OK"))
    checks.append(("崩潰場景仍有 quality_report",
                   os.path.exists(os.path.join(tmp2, "quality_report.md"))))
    checks.append(("崩潰場景 exit 唔係 1", rc2 == 0))

    print("\nFILES:", ", ".join(files))
    bad = 0
    for k, v in checks:
        print("  %-30s %s" % (k, "PASS" if v else "FAIL"))
        bad += 0 if v else 1
    print("e2e:", "ALL PASS" if bad == 0 else "%d FAIL" % bad)
    return 0 if bad == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
