# -*- coding: utf-8 -*-
"""
合成資料，用來在沒有網路（或 Yahoo 被 403）的環境檢查版面與圖表。
產生的 payload 結構與 run_all.py 完全一致，走同一套 breadth.compute_market。
"""
import random
from datetime import date, timedelta

import breadth
from sources import dstr, ymd_int

US_NAMES = [
    ("AAPL", "Apple Inc.", "Technology"), ("MSFT", "Microsoft Corp.", "Technology"),
    ("NVDA", "NVIDIA Corp.", "Technology"), ("AVGO", "Broadcom Inc.", "Technology"),
    ("ORCL", "Oracle Corp.", "Technology"), ("CRM", "Salesforce Inc.", "Technology"),
    ("ADBE", "Adobe Inc.", "Technology"), ("AMD", "Adv Micro Devices", "Technology"),
    ("QCOM", "Qualcomm Inc.", "Technology"), ("CSCO", "Cisco Systems", "Technology"),
    ("AMZN", "Amazon.com Inc.", "Consumer Cyclical"), ("TSLA", "Tesla Inc.", "Consumer Cyclical"),
    ("HD", "Home Depot", "Consumer Cyclical"), ("MCD", "McDonald's Corp.", "Consumer Cyclical"),
    ("NKE", "Nike Inc.", "Consumer Cyclical"), ("SBUX", "Starbucks Corp.", "Consumer Cyclical"),
    ("GOOGL", "Alphabet Inc.", "Communication Services"), ("META", "Meta Platforms", "Communication Services"),
    ("NFLX", "Netflix Inc.", "Communication Services"), ("DIS", "Walt Disney Co.", "Communication Services"),
    ("JPM", "JPMorgan Chase", "Financial Services"), ("BAC", "Bank of America", "Financial Services"),
    ("V", "Visa Inc.", "Financial Services"), ("MA", "Mastercard Inc.", "Financial Services"),
    ("GS", "Goldman Sachs", "Financial Services"), ("BLK", "BlackRock Inc.", "Financial Services"),
    ("LLY", "Eli Lilly & Co.", "Healthcare"), ("UNH", "UnitedHealth", "Healthcare"),
    ("JNJ", "Johnson & Johnson", "Healthcare"), ("MRK", "Merck & Co.", "Healthcare"),
    ("ABBV", "AbbVie Inc.", "Healthcare"), ("TMO", "Thermo Fisher", "Healthcare"),
    ("XOM", "Exxon Mobil", "Energy"), ("CVX", "Chevron Corp.", "Energy"),
    ("COP", "ConocoPhillips", "Energy"), ("SLB", "SLB", "Energy"),
    ("CAT", "Caterpillar Inc.", "Industrials"), ("GE", "GE Aerospace", "Industrials"),
    ("UNP", "Union Pacific", "Industrials"), ("HON", "Honeywell", "Industrials"),
    ("BA", "Boeing Co.", "Industrials"), ("LMT", "Lockheed Martin", "Industrials"),
    ("PG", "Procter & Gamble", "Consumer Defensive"), ("KO", "Coca-Cola Co.", "Consumer Defensive"),
    ("PEP", "PepsiCo Inc.", "Consumer Defensive"), ("WMT", "Walmart Inc.", "Consumer Defensive"),
    ("COST", "Costco Wholesale", "Consumer Defensive"), ("PM", "Philip Morris", "Consumer Defensive"),
    ("LIN", "Linde plc", "Basic Materials"), ("SHW", "Sherwin-Williams", "Basic Materials"),
    ("FCX", "Freeport-McMoRan", "Basic Materials"), ("NEM", "Newmont Corp.", "Basic Materials"),
    ("NEE", "NextEra Energy", "Utilities"), ("DUK", "Duke Energy", "Utilities"),
    ("SO", "Southern Co.", "Utilities"), ("AEP", "American Electric", "Utilities"),
    ("AMT", "American Tower", "Real Estate"), ("PLD", "Prologis Inc.", "Real Estate"),
    ("SPG", "Simon Property", "Real Estate"), ("O", "Realty Income", "Real Estate"),
]

HK_NAMES = [
    ("00700", "騰訊控股"), ("09988", "阿里巴巴-W"), ("03690", "美團-W"), ("01810", "小米集團-W"),
    ("09618", "京東集團-SW"), ("09999", "網易-S"), ("01024", "快手-W"), ("09888", "百度集團-SW"),
    ("00005", "滙豐控股"), ("00939", "建設銀行"), ("01398", "工商銀行"), ("03988", "中國銀行"),
    ("02318", "中國平安"), ("01299", "友邦保險"), ("00388", "香港交易所"), ("00011", "恒生銀行"),
    ("00016", "新鴻基地產"), ("01109", "華潤置地"), ("00688", "中國海外發展"), ("00001", "長和"),
    ("00386", "中國石油化工"), ("00857", "中國石油股份"), ("00883", "中國海洋石油"), ("01211", "比亞迪股份"),
    ("02020", "安踏體育"), ("02331", "李寧"), ("06690", "海爾智家"), ("06862", "海底撈"),
    ("00291", "華潤啤酒"), ("00175", "吉利汽車"), ("00981", "中芯國際"), ("00992", "聯想集團"),
    ("02382", "舜宇光學科技"), ("02015", "理想汽車-W"), ("09961", "攜程集團-S"), ("09633", "農夫山泉"),
    ("00241", "阿里健康"), ("02269", "藥明生物"), ("01177", "中國生物製藥"), ("02359", "藥明康德"),
    ("02628", "中國人壽"), ("02688", "新奧能源"), ("02899", "紫金礦業"), ("01378", "中國宏橋"),
    ("00868", "信義玻璃"), ("00968", "信義光能"), ("00322", "康師傅控股"), ("00101", "恒隆地產"),
    ("00006", "電能實業"), ("00002", "中電控股"), ("00003", "香港中華煤氣"), ("00012", "恒基地產"),
    ("00017", "新世界發展"), ("00027", "銀河娛樂"), ("01928", "金沙中國"), ("01929", "周大福"),
    ("02313", "申洲國際"), ("02388", "中銀香港"), ("03968", "招商銀行"), ("01288", "農業銀行"),
    ("01658", "郵儲銀行"), ("06618", "京東健康"), ("06098", "碧桂園服務"), ("01044", "恒安國際"),
    ("01876", "百威亞太"), ("00267", "中信股份"), ("00288", "萬洲國際"), ("00316", "東方海外國際"),
    ("03692", "翰森製藥"), ("09901", "新東方-S"), ("01209", "華潤萬象生活"), ("01113", "長實集團"),
]


CN_NAMES = [
    ("sh600519", "貴州茅台"), ("sz000858", "五糧液"), ("sh601318", "中國平安"),
    ("sh600036", "招商銀行"), ("sh601398", "工商銀行"), ("sh601288", "農業銀行"),
    ("sh601988", "中國銀行"), ("sh600030", "中信證券"), ("sh601166", "興業銀行"),
    ("sh600000", "浦發銀行"), ("sz000001", "平安銀行"), ("sz000002", "萬科A"),
    ("sh600048", "保利發展"), ("sh601668", "中國建築"), ("sh601390", "中國中鐵"),
    ("sh600028", "中國石化"), ("sh601857", "中國石油"), ("sh600019", "寶鋼股份"),
    ("sh601899", "紫金礦業"), ("sh603993", "洛陽鉬業"), ("sz300750", "寧德時代"),
    ("sz300760", "邁瑞醫療"), ("sz300124", "匯川技術"), ("sz300059", "東方財富"),
    ("sz300015", "愛爾眼科"), ("sz300274", "陽光電源"), ("sz300308", "中際旭創"),
    ("sz300502", "新易盛"), ("sh688981", "中芯國際"), ("sh688111", "金山辦公"),
    ("sh688036", "傳音控股"), ("sh600276", "恒瑞醫藥"), ("sh603259", "藥明康德"),
    ("sh600887", "伊利股份"), ("sz000568", "瀘州老窖"), ("sz000333", "美的集團"),
    ("sz000651", "格力電器"), ("sz000063", "中興通訊"), ("sh600050", "中國聯通"),
    ("sh601728", "中國電信"), ("sh600941", "中國移動"), ("sh601088", "中國神華"),
    ("sh601225", "陝西煤業"), ("sh600900", "長江電力"), ("sh601985", "中國核電"),
    ("sh600031", "三一重工"), ("sh601766", "中國中車"), ("sh600104", "上汽集團"),
    ("sz002594", "比亞迪"), ("sz002415", "海康威視"), ("sz002475", "立訊精密"),
    ("sz002304", "洋河股份"), ("sh603288", "海天味業"), ("sh600690", "海爾智家"),
    ("sh601012", "隆基綠能"), ("sh600438", "通威股份"), ("sh601601", "中國太保"),
    ("sh601628", "中國人壽"), ("sh600016", "民生銀行"), ("sz000725", "京東方A"),
    ("sh600585", "海螺水泥"),
]


def _dates(n, end=date(2026, 12, 11)):
    out, d = [], end
    while len(out) < n:
        if d.weekday() < 5:
            out.append(d)
        d -= timedelta(days=1)
    return out[::-1]


def _drift(i, n, phase=0.0):
    """前半段普漲、後半段轉弱，讓寬度指標有故事可看。"""
    x = i / max(1, n - 1)
    if x < 0.55:
        return 0.0011
    if x < 0.75:
        return -0.0006
    return 0.0002 + 0.0004 * __import__("math").sin(i / 9.0 + phase)


def _walk(n, base, seed, phase=0.0, vol=0.016):
    r = random.Random(seed)
    p, closes = base, []
    for i in range(n):
        p *= (1 + _drift(i, n, phase) + r.gauss(0, vol))
        p = max(p, base * 0.2)
        closes.append(round(p, 3))
    o, h, l, v = [], [], [], []
    for i, c in enumerate(closes):
        op = closes[i - 1] * (1 + r.gauss(0, vol * 0.25)) if i else c
        hi = max(op, c) * (1 + abs(r.gauss(0, vol * 0.35)))
        lo = min(op, c) * (1 - abs(r.gauss(0, vol * 0.35)))
        o.append(round(op, 3))
        h.append(round(hi, 3))
        l.append(round(lo, 3))
        v.append(int(abs(r.gauss(1.0, 0.35)) * 1e7))
    return closes, o, h, l, v


def _market(key, label, ma_long, calendar, names, sectors, listed_total, cap):
    bars, name_map, sector_map = {}, {}, {}
    for i, row in enumerate(names[:cap]):
        sym, nm = row[0], row[1]
        sec = row[2] if len(row) > 2 else None
        closes, *_ = _walk(len(calendar), 40 + (i * 7) % 300,
                           seed=sum(map(ord, sym)) * 7 + i, phase=i / 11.0)
        bars[sym] = ([ymd_int(d) for d in calendar], closes)
        name_map[sym] = nm
        if sec:
            sector_map[sym] = sec
    cfg = {"ma_long": ma_long, "window": len(calendar),
           "indices": []}
    raises = {"hk": [("^HSI", "恒生指數", 26000), ("^HSCE", "國企指數", 9200), ("^HSTECH", "恒生科技", 5600)],
              "us": [("^GSPC", "S&P 500", 6800), ("^NDX", "Nasdaq 100", 24500), ("^RUT", "Russell 2000", 2500)],
              "cn": [("000001.SS", "上證指數", 3350), ("399001.SZ", "深證成指", 10600),
                     ("399006.SZ", "創業板指", 2200)]}
    candles = {}
    for j, (sym, nm, base) in enumerate(raises[key]):
        closes, o, h, l, v = _walk(len(calendar), base, seed=1000 + j, phase=0.4, vol=0.009)
        candles[sym] = {"d": [ymd_int(d) for d in calendar], "o": o, "h": h, "l": l,
                        "c": closes, "v": v}
        cfg["indices"].append({"sym": sym, "name": nm})
    res = breadth.compute_market(key, label, cfg, bars, candles, name_map, sector_map,
                                 listed_total=listed_total)
    s = res["stats"]
    s["market_adv"] = int(listed_total * 0.46)
    s["market_dec"] = int(listed_total * 0.51)
    s["market_total"] = listed_total
    s["adv_ratio"] = round(s["market_adv"] / (s["market_adv"] + s["market_dec"]) * 100, 1)
    s["sector_note"] = ("合成資料，僅供版面檢查。" if key == "us"
                        else ("合成資料；A 股行業強度用行業 ETF 代理。"
                              if key == "cn" else "合成資料；港股無行業拆分。"))
    _mock_detail_candles(res, calendar, bars)
    return breadth.refresh_interpret(res)


def _mock_detail_candles(res, calendar, bars):
    """給表格前後 15 名補上合成 OHLCV，讓彈窗在離線模式也能驗。"""
    r = random.Random(7)
    rows = (res.get("table") or []) + (res.get("table_bottom") or [])
    for row in rows:
        sym = row["sym"]
        d, c = bars.get(sym) or ([], [])
        if not c:
            continue
        keep = min(res["ma_long"] + 130, len(c))
        d, c = [dstr(x) for x in d[-keep:]], c[-keep:]
        o, h, l, v = [], [], [], []
        for i, cl in enumerate(c):
            op = c[i - 1] if i else cl
            o.append(round(op, 3))
            h.append(round(max(op, cl) * (1 + abs(r.gauss(0, .012))), 3))
            l.append(round(min(op, cl) * (1 - abs(r.gauss(0, .012))), 3))
            v.append(int(abs(r.gauss(1.0, .3)) * 1e7))
        n = len(c)
        ma, run = [None] * n, 0.0
        for i, x in enumerate(c):
            run += x
            if i >= res["ma_long"]:
                run -= c[i - res["ma_long"]]
            if i >= res["ma_long"] - 1:
                ma[i] = round(run / res["ma_long"], 4)
        keep = min(120, n)
        res["candles"][sym] = {"d": d[-keep:], "o": o[-keep:], "h": h[-keep:], "l": l[-keep:],
                               "c": c[-keep:], "v": v[-keep:], "ma": ma[-keep:],
                               "ma_n": res["ma_long"], "name": row["name"]}


def _mock_sector_etfs(seed=11):
    """A 股行業 ETF 代理的合成資料，讓離線模式也能看到這個區塊。"""
    names = ["證券", "銀行", "非銀金融", "半導體", "芯片", "醫藥", "醫療", "創新藥", "酒",
             "消費", "新能源車", "光伏", "軍工", "房地產", "煤炭", "有色金屬", "鋼鐵",
             "科技", "計算機", "通信", "人工智能", "機器人", "傳媒", "雲計算", "汽車",
             "化工", "農業", "環保", "黃金股", "紅利"]
    r = random.Random(seed)
    rows = []
    for i, nm in enumerate(names):
        dist = round(r.gauss(0, 22) - i * 0.6, 1)
        rows.append({"sym": f"etf{i:02d}", "name": nm, "close": 1.0,
                     "pct": round(r.gauss(0, 1.6), 2),
                     "pct20": round(r.gauss(0, 6), 1), "dist": dist})
    rows.sort(key=lambda x: -x["dist"])
    return rows


def _mock_credit_panel():
    """合成 10Y 信用面板序列：SPX 緩步上行，VIX 均值回歸＋間歇尖峰，利差隨波動拉開。"""
    dates = _dates(2528)
    r = random.Random(20260726)
    n = len(dates)
    spx, vix, spread = [], [], []
    p, v, s = 2400.0, 18.0, 6.0
    for i in range(n):
        p *= (1 + 0.00028 + r.gauss(0, 0.011))
        spx.append(round(p, 2))
        # VIX：圍繞 18 均值回歸，尖峰是單日加法而非連乘，避免序列吹爆
        v = 18 + (v - 18) * 0.85 + r.gauss(0, 1.5)
        if r.random() < 0.012:
            v += 12.0
        v = min(60.0, max(9.0, v))
        vix.append(round(v, 2))
        s = 6 + (s - 6) * 0.9 + r.gauss(0, 0.3) + (v - 18) * 0.02
        s = min(20.0, max(3.5, s))
        spread.append(round(s, 2))
    iso = [d.isoformat() for d in dates]
    return {
        "dates": iso,
        "windows": {"1y": 252, "3y": 756, "10y": 2528},
        "default_window": "10y",
        "series": {
            "vix": {"name": "VIX 恐慌指數", "axis": "left", "dates": iso, "values": vix},
            "spread": {"name": "CCC 信用利差（OAS）", "axis": "right2", "dates": iso, "values": spread},
            "spx": {"name": "S&P 500", "axis": "right", "dates": iso, "values": spx},
        },
    }


def build_payload(cfg=None):
    calendar = _dates(560)
    hk = _market("hk", "港股", 250, calendar, HK_NAMES, None, 2600, 200)
    us = _market("us", "美股", 200, calendar, US_NAMES, {}, 5100, 200)
    cn = _market("cn", "A股", 250, calendar, CN_NAMES, None, 5300, 200)
    cn["sector_etf"] = _mock_sector_etfs()
    us["credit_panel"] = _mock_credit_panel()
    return {
        "meta": {
            "as_of": max(hk["stats"]["as_of"], us["stats"]["as_of"], cn["stats"]["as_of"]),
            "generated": "mock 模式（合成資料）",
            "markets": ["hk", "us", "cn"],
            "sources": {"yahoo": 0, "nasdaq": 0, "tencent": 0, "cache": 0, "fail": 0},
            "warnings": [],
            "site": "",
            "nav_sector": "",
            "mock": True,
        },
        "hk": hk,
        "us": us,
        "cn": cn,
    }