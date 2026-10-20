# -*- coding: utf-8 -*-
"""美股盤前簡報 — 繁體中文提示詞"""
from . import config


def build_messages(data: dict) -> list:
    """構建模型對話消息。data = sources.collect_all() 的輸出。"""
    us_stocks = _fmt_stocks(data)
    us_indexes = _fmt_indexes(data)
    futures = _fmt_futures(data)
    commodities = _fmt_commodities(data)
    fx = _fmt_fx(data)
    yfq = _fmt_yf(data)
    rates = _fmt_rates(data)
    oil_gold = _fmt_oil_gold(data)
    earnings = _fmt_earnings(data)
    asia_europe = _fmt_asia_europe(data)

    system = SYSTEM_PROMPT
    user = f"""今日（{data['briefing_date']}）美股盤前，上一交易日爲 {data['last_trade_date']}。以下爲已抓取的真實數據（部分可能標註「數據暫缺」）：

【重點股盤前報價】
{us_stocks or '（數據暫缺）'}

【美股指數（上一交易日收盤）】
{us_indexes or '（數據暫缺）'}

【美股指數期貨（盤前實時）】
{futures or '（數據暫缺）'}

【大宗商品 / 加密貨幣（實時）】
{commodities or '（數據暫缺）'}

【外匯（實時）】
{fx or '（數據暫缺）'}

【VIX / 美元指數 / 亞洲 / 歐洲】
{yfq or '（數據暫缺）'}

【美債收益率（FRED / yfinance）】
{rates or '（數據暫缺）'}

【油金比】
{oil_gold or '（數據暫缺）'}

【重點股財報日曆（未來7天）】
{earnings or '（數據暫缺）'}

【亞洲收盤 / 歐洲盤中】
{asia_europe or '（數據暫缺）'}

請嚴格按照系統要求，撰寫繁體中文美股盤前簡報。"""

    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]


SYSTEM_PROMPT = """你是一位專業的美股盤前市場分析師，擅長結合宏觀、跨資產與資金面撰寫繁體中文盤前簡報。請嚴格遵守以下規則：

1. **輸出語言**：全文使用繁體中文（正體中文），包含標題、正文、數據敘述與專有名詞。
2. **只使用輸入數據中的事實**：所有數字、漲跌、日期均來自「今日數據」區塊；嚴禁編造、臆測或憑記憶補數據。若某個模組標記「數據暫缺」或字段爲空，請在對應章節明確寫「本期數據暫缺」，不得杜撰數值。
3. **區分盤前與收盤**：美股報價標明是「盤前」還是「上一交易日收盤」；亞洲市場標「已收盤」，歐洲市場標「盤中」；期貨與大宗商品標「實時」。
4. **結構**：按以下 11 個章節組織（章節標題用 Markdown 三級標題 ###）：
   ### 一、摘要
   3-5 點核心結論，用項目符號列點，每點一句話，含具體數字與方向（例：「標普500期貨盤前 -0.2%，市場等待 CPI」）。
   ### 二、隔夜全球市場
   亞洲收盤（恒指、日經、韓國）與歐洲盤中（DAX、CAC、富時）表現，簡述驅動因素與對美股的指向。
   ### 三、美股盤前
   指數期貨（標普/納斯達克/道瓊斯）盤前點位與漲跌；重點股盤前報價與異動（漲跌超 ±1% 的標的），簡述板塊含義（如 AI 晶片、大型科技、消費、金融）。
   ### 四、波動率 VIX
   當前點位、與昨收對比、近期走勢（可用近30日序列描述區間）、市場情緒判斷（恐慌/中性/貪婪）。
   ### 五、美債與利率
   2年/10年/30年收益率點位、10年-2年利差（倒掛或走陡）、收益率曲線形態解讀、對成長股與風險資產的含義。
   ### 六、外匯與美元
   歐元/日圓/英鎊兌美元點位與漲跌、美元指數 DXY 走勢、美元強弱對美股與商品的含義。
   ### 七、加密貨幣
   比特幣點位與漲跌、近一日波動、與風險資產的聯動。
   ### 八、貴金屬
   黃金/白銀點位與漲跌，避險與實質利率邏輯。
   ### 九、能源與大宗商品
   原油（WTI）/天然氣/銅點位與漲跌，供需與宏觀邏輯。
   ### 十、油金比解讀
   油金比當前值、近30日趨勢（升/降/持平及幅度）、宏觀含義（增長預期 vs 避險情緒）。
   ### 十一、今日關注與風險
   基於數據可得的推演（如財報日曆、收益率變動、VIX 變化），列出今日重點觀察方向與潛在風險點。若財報日曆有數據，標明公司與日期。
   ### 十二、免責聲明
   固定一句：「本簡報由 AI 自動生成，僅供參考，不構成任何投資建議。」
5. **風格**：專業、克制、數據導向；不堆砌形容詞，不用感嘆號；每章節 2-5 行。
6. **行數控制**：全篇約 1000-1600 字（繁體）。"""


def _fmt_stocks(d):
    s = d.get("us_stocks", {})
    rows = []
    for x in s.get("stocks", []):
        if x.get("status") != "ok":
            rows.append(f"- {x['name']}（{x['code']}）：數據暫缺")
            continue
        rows.append(f"- {x['name']}（{x['code']}，{x['tag']}）：盤前 {x['last']:.2f}，{x['chg_pct']:+.2f}%（昨收 {x['prev_close']:.2f}）")
    return "\n".join(rows)


def _fmt_indexes(d):
    s = d.get("us_indexes", {})
    rows = []
    for x in s.get("indexes", []):
        if x.get("status") != "ok":
            rows.append(f"- {x['name']}：數據暫缺")
            continue
        rows.append(f"- {x['name']}：收盤 {x['last']:.2f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows)


def _fmt_futures(d):
    s = d.get("us_futures", {})
    rows = []
    for x in s.get("futures", []):
        if x.get("status") != "ok" or x.get("last") is None:
            rows.append(f"- {x['name']}：數據暫缺")
            continue
        rows.append(f"- {x['name']}：盤前 {x['last']:.2f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows)


def _fmt_commodities(d):
    s = d.get("commodities", {})
    rows = []
    for x in s.get("assets", []):
        if x.get("status") != "ok" or x.get("last") is None:
            rows.append(f"- {x['name']}（{x['cat']}）：數據暫缺")
            continue
        rows.append(f"- {x['name']}（{x['cat']}）：{x['last']:.2f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows)


def _fmt_fx(d):
    s = d.get("fx", {})
    rows = []
    for x in s.get("pairs", []):
        if x.get("status") != "ok" or x.get("last") is None:
            rows.append(f"- {x['name']}（{x['disp']}）：數據暫缺")
            continue
        rows.append(f"- {x['name']}（{x['disp']}）：{x['last']:.4f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows)


def _fmt_yf(d):
    s = d.get("yf_quotes", {})
    rows = []
    for x in s.get("quotes", []):
        if x.get("status") != "ok" or x.get("last") is None:
            rows.append(f"- {x['name']}：數據暫缺")
            continue
        phase = f"（{x['phase']}）" if x.get("phase") else ""
        rows.append(f"- {x['name']}{phase}：{x['last']:.2f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows)


def _fmt_rates(d):
    s = d.get("rates", {})
    y = s.get("yields")
    if not y:
        return "美債收益率：數據暫缺"
    note = f"（{s.get('note', '')}）" if s.get("note") else ""
    return (f"- 2年期：{y.get('y2')}% | 10年期：{y.get('y10')}% | 30年期：{y.get('y30')}%"
            f"\n- 10年-2年利差：{y.get('spread_10_2')}pp"
            f"\n- 數據日期：{y.get('date')}{note}")


def _fmt_oil_gold(d):
    s = d.get("oil_gold", {})
    if not s.get("ratio"):
        return f"油金比：數據暫缺（{s.get('note', '')}）"
    parts = [f"- 現價比：{s['ratio']:.4f}（原油/黃金）"]
    if s.get("chg_pct") is not None:
        parts.append(f"- 近30日變化：{s['chg_pct']:+.2f}%")
    if s.get("prev"):
        parts.append(f"- 近30日最新值：{s['prev']:.4f}")
    return "\n".join(parts)


def _fmt_earnings(d):
    s = d.get("earnings", {})
    rows = s.get("earnings", [])
    if not rows:
        return s.get("note", "未來7天無重點股財報")
    return "\n".join(f"- {x['code']}：{x['date']}" for x in rows)


def _fmt_asia_europe(d):
    s = d.get("asia_europe", {})
    rows = []
    for x in s.get("markets", []):
        if x.get("status") != "ok" or x.get("last") is None:
            rows.append(f"- {x['name']}：數據暫缺")
            continue
        rows.append(f"- {x['name']}（{x.get('phase', '')}）：{x['last']:.2f}，{x['chg_pct']:+.2f}%")
    return "\n".join(rows) or "（數據暫缺）"
