# -*- coding: utf-8 -*-
"""數據源可達性探測（v4.9，2026-12-09 用戶要求保留原源、只加備源時實測用）。

逐條 GET morning-report 常用數據源的代表性端點，打印 HTTP 狀態／耗時／前段報文。
用途：換環境（本機↔Runner）排查「邊個源喺邊度連唔到」；**唔改任何採集代碼**，
探測結果只作降級鏈決策參考（原多層降級鏈照舊：東財 push2 被 WAF → yfinance → 新浪）。

實測基線（2026-12-09 本機＝內地板 Windows）：
  新浪 rt_hk/gb_/hf_ ✅ ｜ 騰訊 qt ✅ ｜ 騰訊 fqkline（web.ifzq 同 ifzq 两个域名）✅
  東財 datacenter ✅ ｜ HKEX ✅（約 8s，慢）｜ stockanalysis ✅
  騰訊 mkline web3.ifzq ❌ DNS ｜ 東財 push2/push2his ❌ WAF ｜ Yahoo ❌ 403 ｜ FRED ❌ timeout
用法：python scripts/probe_reachability.py
"""
import socket
import ssl
import sys
import time
import urllib.request

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:  # noqa: BLE001
    pass

socket.setdefaulttimeout(15)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Referer": "https://finance.sina.com.cn/"}

PROBES = [
    ("新浪港股 rt_hk", "https://hq.sinajs.cn/list=rt_hkHSI", UA),
    ("新浪美股 gb_", "https://hq.sinajs.cn/list=gb_aapl", UA),
    ("新浪期貨 hf_", "https://hq.sinajs.cn/list=hf_ES", UA),
    ("騰訊港股 qt", "https://qt.gtimg.cn/q=r_hkHSI", {"User-Agent": UA["User-Agent"]}),
    ("騰訊日K web.ifzq", "https://web.ifzq.gtimg.cn/appstock/app/fqkline/get?param=hkHSI,day,,,5,qfq",
     {"User-Agent": UA["User-Agent"]}),
    ("騰訊日K ifzq（備域名）", "https://ifzq.gtimg.cn/appstock/app/fqkline/get?param=hkHSI,day,,,5,qfq",
     {"User-Agent": UA["User-Agent"]}),
    ("東財 push2", "https://push2.eastmoney.com/api/qt/stock/get?ut=fa5fd1943c7b386f172d6893dbfba10b"
                   "&invt=2&fltt=2&fields=f43,f57,f58,f86,f169,f170&secid=100.HSI",
     {"User-Agent": UA["User-Agent"]}),
    ("東財 datacenter 南向", "https://datacenter-web.eastmoney.com/api/data/v1/get?reportName=RPT_MUTUAL_DEAL_HISTORY"
                            "&columns=ALL&pageSize=5&sortColumns=TRADE_DATE&sortTypes=-1"
                            "&filter=(MUTUAL_TYPE%3D%22002%22)", {"User-Agent": UA["User-Agent"]}),
    ("Yahoo chart ^HSI", "https://query1.finance.yahoo.com/v8/finance/chart/%5EHSI?range=5d&interval=1d",
     {"User-Agent": UA["User-Agent"]}),
    ("FRED csv DFF", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF", {"User-Agent": UA["User-Agent"]}),
    ("HKEX 南向頁", "https://www.hkexnews.hk/sdw/search/mutualmarket.aspx?t=hk", {"User-Agent": UA["User-Agent"]}),
    ("stockanalysis.com", "https://stockanalysis.com/quote/hkg/0700/", {"User-Agent": UA["User-Agent"]}),
]


def main() -> int:
    failed = 0
    for name, url, hdr in PROBES:
        t0 = time.time()
        try:
            req = urllib.request.Request(url, headers=hdr)
            with urllib.request.urlopen(req, context=ssl.create_default_context(), timeout=15) as r:
                body = r.read(200)
                note = body[:60].decode("utf-8", "replace").replace("\n", " ")
                print(f"{name:26s} {r.status:>4} {round(time.time() - t0, 1):>5}s  {note}")
        except Exception as e:  # noqa: BLE001
            failed += 1
            print(f"{name:26s}  ERR {round(time.time() - t0, 1):>5}s  {type(e).__name__}: {e}"[:100])
    print(f"\n共 {len(PROBES)} 條，ERR {failed} 條。ERR 不等於故障：對照上面 docstring 嘅基線"
          "（本機/Runner 環境差異屬正常），降級鏈自會接手。")
    return 0


if __name__ == "__main__":
    sys.exit(main())