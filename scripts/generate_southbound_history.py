import json, csv, urllib.request, urllib.parse

BASE = "https://datacenter-web.eastmoney.com/api/data/v1/get"
HDR = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
       "Referer": "https://data.eastmoney.com/"}

def fetch_all(mutual_type):
    out = []
    page = 1
    while True:
        params = {
            "reportName": "RPT_MUTUAL_DEAL_HISTORY",
            "columns": "ALL", "source": "WEB", "client": "WEB",
            "pageNumber": page, "pageSize": 500,
            "sortColumns": "TRADE_DATE", "sortTypes": -1,
            "filter": f'(MUTUAL_TYPE="{mutual_type}")',
        }
        url = BASE + "?" + urllib.parse.urlencode(params)
        req = urllib.request.Request(url, headers=HDR)
        js = json.loads(urllib.request.urlopen(req, timeout=40).read().decode("utf-8"))
        if not js.get("success") or not js.get("result"):
            break
        data = js["result"]["data"]
        out.extend(data)
        if len(out) >= js["result"]["count"] or not data:
            break
        page += 1
    return out

sh = fetch_all("002")   # 港股通(沪)
sz = fetch_all("004")   # 港股通(深)

def index(rows):
    d = {}
    for r in rows:
        day = r["TRADE_DATE"][:10]
        d[day] = r
    return d

ish, isz = index(sh), index(sz)
dates = sorted(set(ish) | set(isz))
print("沪:", len(ish), "深:", len(isz), "合计日期:", len(dates),
      dates[0], "->", dates[-1])

out_path = r"D:\AI working place\Doubao\data get\南向资金_日频净买入.csv"
cum = 0.0
with open(out_path, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow([
        "日期", "港股通(沪)净买入(亿港元)", "港股通(深)净买入(亿港元)",
        "南向合计净买入(亿港元)", "南向累计净买入(亿港元)",
        "港股通(沪)成交额(亿港元)", "港股通(深)成交额(亿港元)", "南向成交额合计(亿港元)",
    ])
    for d in dates:
        a, b = ish.get(d), isz.get(d)
        na = a["NET_DEAL_AMT"] if a and a.get("NET_DEAL_AMT") is not None else None
        nb = b["NET_DEAL_AMT"] if b and b.get("NET_DEAL_AMT") is not None else None
        ta = a["DEAL_AMT"] if a and a.get("DEAL_AMT") is not None else None
        tb = b["DEAL_AMT"] if b and b.get("DEAL_AMT") is not None else None
        # 单位：百万元 -> 亿元
        to_yi = lambda x: None if x is None else x / 100.0
        na, nb, ta, tb = to_yi(na), to_yi(nb), to_yi(ta), to_yi(tb)
        net = None
        if na is not None or nb is not None:
            net = (na or 0) + (nb or 0)
            cum += net
        w.writerow([
            d,
            "" if na is None else round(na, 2),
            "" if nb is None else round(nb, 2),
            "" if net is None else round(net, 2),
            round(cum, 2),
            "" if ta is None else round(ta, 2),
            "" if tb is None else round(tb, 2),
            "" if (ta is None and tb is None) else round((ta or 0) + (tb or 0), 2),
        ])
print("written:", out_path, "累计净买入:", round(cum, 2), "亿")