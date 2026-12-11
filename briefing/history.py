# -*- coding: utf-8 -*-
"""歷史基線數據加載（v5.0，2026-12-09；用戶提供歷史庫 data/history/）。

兩份 CSV（用戶自 `D:\\AI working place\\Doubao\\data get` 提供）：
  data/history/southbound_flow.csv  南向資金日頻淨買入（東財 RPT_MUTUAL_DEAL_HISTORY，
                                    與 runtime 採集同源同口徑，所以 runtime 抓新日可以直接接落去）
  data/history/cbbc_ratio_2026.csv  恒指牛熊證街貨（HKEX 月度包「份數」口徑，2026-01-02 起；
                                    runtime 補唔到份數口徑的新日——HKEX 免費頁係「相對期指張數」——
                                    所以一年圖只用这份基線，覆蓋範圍喺圖脚標明）
再加 options_data/hkex/iv_daily.csv（日頻 IV／skew，runtime 自己逐日累積）。

分工：**長歷史＝呢個基線；新日＝runtime 抓來補全**（南向：collect_southbound pageSize=300
已含最新日；牛熊份數口徑：基線到幾多就畫到幾多，脚註明）。基線檔缺失時各圖獨立降級，
唔拖整份簡報。生成腳本見 scripts/generate_southbound_history.py / generate_cbbc_ratio_history.py。
"""
from __future__ import annotations

import csv
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
HIST_DIR = BASE / "data" / "history"
SOUTH_CSV = HIST_DIR / "southbound_flow.csv"
CBBC_CSV = HIST_DIR / "cbbc_ratio_2026.csv"
IV_CSV = BASE / "options_data" / "hkex" / "iv_daily.csv"


def _f(v):
    try:
        s = str(v).strip()
        if not s:
            return None
        return float(s.replace(",", ""))
    except (TypeError, ValueError):
        return None


def southbound_history(tail: int = 244) -> list[dict]:
    """南向合計日頻淨買入（億港元）{date, total}，升序，取最近 tail 條。"""
    if not SOUTH_CSV.exists():
        return []
    rows = []
    with open(SOUTH_CSV, encoding="utf-8-sig") as f:  # utf-8-sig：CSV 帶 BOM，直读 utf-8 首列键名会中 BOM
        for r in csv.DictReader(f):
            d = (r.get("日期") or "")[:10]
            t = _f(r.get("南向合计净买入(亿港元)"))
            if d and t is not None:
                rows.append({"date": d, "total": t})
    rows.sort(key=lambda x: x["date"])
    return rows[-tail:]


def cbbc_history(tail: int = 244) -> dict:
    """恒指牛熊證街貨（份數口徑）{dates, bull, bear, ratio, bull_active, bear_active, unit, coverage}，升序。

    bull/bear＝街貨份數 ÷ 1e8（億份）；ratio＝CSV「牛熊街貨比(牛/熊)」（牛/熊）。
    v5.23：bull_active/bear_active＝「活躍牛/熊證数目」（殺倉識別用——用户 kill report：
    街貨量不能用（跌市反升），活躍證數目先係乾淨痕跡；收回 T+1 先移除）。
    """
    if not CBBC_CSV.exists():
        return {}
    dates, bull, bear, ratio, ba, bea = [], [], [], [], [], []
    with open(CBBC_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            d = (r.get("日期") or "")[:10]
            b, be = _f(r.get("恒指牛证街货量(份)")), _f(r.get("恒指熊证街货量(份)"))
            rt = _f(r.get("牛熊街货比(牛/熊)"))
            if not d or b is None or be is None:
                continue
            dates.append(d)
            bull.append(round(b / 1e8, 1))
            bear.append(round(be / 1e8, 1))
            ratio.append(rt)
            ba.append(_f(r.get("活跃牛证数目")) if "活跃牛证数目" in r else
                      _f(r.get("活躍牛證数目")))
            bea.append(_f(r.get("活跃熊证数目")) if "活跃熊证数目" in r else
                        _f(r.get("活躍熊證数目")))
    if not dates:
        return {}
    sl = slice(max(0, len(dates) - tail), len(dates))
    return {"dates": dates[sl], "bull": bull[sl], "bear": bear[sl], "ratio": ratio[sl],
            "bull_active": ba[sl], "bear_active": bea[sl],
            "unit": "街貨份數（億份，HKEX 月度包口徑；唔係相對期指張數）",
            "coverage": f"{dates[0]} → {dates[-1]}"}


def iv_skew_history(tail: int = 244) -> list[dict]:
    """HSI 日頻 IV skew（put IV − call IV，RP006 內在價值擬合推導）{date, skew, atm}，升序。

    注意：HKEX 免費檔**冇** per-strike 未平仓量／期權成交，所以冇真 put/call ratio；
    skew 係「put 定 call 定價邊側貴」嘅日頻代理，圖脚要標明口徑。
    """
    if not IV_CSV.exists():
        return []
    rows = []
    with open(IV_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if (r.get("u") or "") != "HSI":
                continue
            d = (r.get("date") or "")[:10]
            sk = _f(r.get("skew"))
            if d and sk is not None:
                rows.append({"date": d, "skew": sk, "atm": _f(r.get("atm"))})
    rows.sort(key=lambda x: x["date"])
    return rows[-tail:]


def ma(vals: list, win: int = 20) -> list:
    """簡單移動平均：未滿窗＝None；窗內缺值跳過但要求 ≥win//2 個有效值先出數。"""
    out = []
    for i in range(len(vals)):
        if i + 1 < win:
            out.append(None)
            continue
        w = [v for v in vals[i - win + 1:i + 1] if v is not None]
        out.append(round(sum(w) / len(w), 2) if len(w) >= win // 2 else None)
    return out


# --------------------------------------------------------------------------
# v5.1（2026-12-09 用戶第二輪要求）：期權日度匯總／多因子面板／底部頂部警示
# --------------------------------------------------------------------------
PANEL_CSV = HIST_DIR / "hsiopt_panel.csv"
OPTION_DAILY_CSV = HIST_DIR / "hsioption_daily.csv"


def hsioption_history(tail: int = 244) -> list[dict]:
    """恒指期權日度匯總 {date, pcr_vol, pcr_oi, iv, n_series, amt}，升序。

    PCR＝認沽/認購（成交量與持仓量兩口徑）；iv＝成交量加權引申波幅(%)。
    来源＝HKEX「恒生指數期權每日市場報告」彙編（用戶 scripts/fetch_hsioption_daily.py）。
    """
    if not OPTION_DAILY_CSV.exists():
        return []
    rows = []
    with open(OPTION_DAILY_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            d = (r.get("日期") or "")[:10]
            if not d:
                continue
            rows.append({"date": d,
                         "pcr_vol": _f(r.get("PCR_成交量")),
                         "pcr_oi": _f(r.get("PCR_持仓量")),
                         "iv": _f(r.get("成交量加权引申波幅(%)")),
                         "n_series": _f(r.get("合约序列数")),
                         "amt": _f(r.get("成交金额估算(亿港元)"))})
    rows.sort(key=lambda x: x["date"])
    return rows[-tail:]


_PANEL_COLS = ("skew", "z_skew", "bull_share", "z_bull_share", "pcr_oi", "z_pcr_oi",
               "iv", "z_iv", "sb_20", "z_sb_20", "收盘")  # 面板冇 score 欄（v5.6 复核移除幽靈欄位）


def panel_history() -> dict[str, dict]:
    """恒指多因子面板（用戶回測產物 `恒指多因子面板.csv`，2026-01-02 起）：
    日頻 skew／z 值／牛證街貨佔比／持仓PCR／南向20日。z 值＝用戶回測腳本的滾動 60 日 z-score；
    面板頭部 z 值未滿窗留空（None）。**警示規則直接用呢啲 z，唔自己重算。**"""
    if not PANEL_CSV.exists():
        return {}
    out: dict[str, dict] = {}
    with open(PANEL_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            d = (r.get("日期") or "")[:10]
            if not d:
                continue
            out[d] = {k: _f(r.get(k)) for k in _PANEL_COLS}
    return out


def rolling_z(vals: list, win: int = 60, min_n: int = 30) -> list:
    """滾動 z-score（口徑對齊用戶回測：min 30 個樣本）；未滿窗或零方差 → None。"""
    out = []
    for i in range(len(vals)):
        if vals[i] is None:
            out.append(None)
            continue
        w = [v for v in vals[max(0, i - win + 1):i + 1] if v is not None]
        if len(w) < min_n:
            out.append(None)
            continue
        mu = sum(w) / len(w)
        sd = (sum((v - mu) ** 2 for v in w) / len(w)) ** 0.5
        out.append(round((vals[i] - mu) / sd, 3) if sd > 1e-9 else None)
    return out


def southbound_20d(data: dict | None = None) -> float | None:
    """南向資金 20 日累計淨買入（億港元）：runtime history_full 優先，不足退基線 CSV。"""
    sb = ((data or {}).get("southbound") or {}).get("history_full") or []
    if len(sb) < 20:
        sb = southbound_history(400)
    if len(sb) < 20:
        return None
    return round(sum((r.get("total") or 0) for r in sb[-20:]), 1)


def warning_signals(data: dict | None = None) -> dict:
    """底部/頂部警示日＋當前狀態（用戶回測規則；可靠性評級 B+/B 級，見研究結論_可靠性評級.md）。

    底部＝**skew > 2（絕對閾值）**——用戶 2026-12-09 指定「大於2比較少噪音」：回測分檔 skew 2–3
    未來20日 +2.15%／勝率 67%（n=24）、>3 +4.56%／83%（n=6）；滾動 z 版（z>1 且牛證z<0，84%）
    喺 2026H2「skew 持續盤高 1.5–2.5」時會誤觸（H2 條件收益 -1.79%），故改絕對閾值。
    頂部＝(z_bull_share>0.5 且 z_pcr_oi>0.5) 或 sb_20<-300（未來 20 日勝率 0%；B 級防守濾網）。
    基線期（面板覆蓋 2026-01-02→2026-12-08）用面板 skew；面板尾後的 runtime 新日：
    底部＝iv_daily（RP006）接龍嘅 skew>2（絕對閾值唔需要 z，可以延長）；頂部只剩 sb_20<-300
    （套喺 data.briefing_date 嗰日）；牛證份數／期權PCR 補唔到 → 嗰組頂部規則唔觸發。
    """
    pan = panel_history()
    dates = sorted(pan)
    bottom: list[str] = []
    top: list[str] = []
    for d in dates:
        row = pan[d]
        sk = row.get("skew")
        zb, zp, sb = row.get("z_bull_share"), row.get("z_pcr_oi"), row.get("sb_20")
        if sk is not None and sk > 2:
            bottom.append(d)
        if ((zb is not None and zp is not None and zb > 0.5 and zp > 0.5)
                or (sb is not None and sb < -300)):
            top.append(d)
    # runtime 新日（面板尾之後）：skew 接龍（iv_daily）跑絕對閾值；頂部只剩南向規則
    last = dates[-1] if dates else None
    for r in iv_skew_history(400):
        d = r["date"]
        if last and d <= last:
            continue
        if (r.get("skew") or 0) > 2:
            bottom.append(d)
    sb20_rt = southbound_20d(data)
    bd = (data or {}).get("briefing_date")
    if sb20_rt is not None and sb20_rt < -300 and bd and bd not in top:
        top.append(bd)
    row = pan.get(last) or {}
    _sk_rt = iv_skew_history()
    sk_rt = _sk_rt[-1] if _sk_rt else None
    state = {
        "as_of": last,
        "skew": row.get("skew"), "skew_z": row.get("z_skew"),
        "bull_share": row.get("bull_share"), "bull_z": row.get("z_bull_share"),
        "pcr_oi": row.get("pcr_oi"), "pcr_oi_z": row.get("z_pcr_oi"),
        "iv": row.get("iv"),
        "sb_20": row.get("sb_20") if row.get("sb_20") is not None else sb20_rt,
        "runtime_sb_20": sb20_rt,
        "runtime_skew": (sk_rt or {}).get("skew"),
        "bottom_now": bool(last and last in bottom),
        "top_now": bool(last and last in top),
        "rule": "底＝skew>2；頂＝(牛證z>0.5 且PCR z>0.5) 或 南向20日<-300",
    }
    return {"bottom": bottom, "top": top, "state": state,
            "coverage": f"{dates[0]} → {last}" if dates else ""}


# --------------------------------------------------------------------------
# v5.9（2026-12-10 用戶 CCASS 研究）：席位日度累積（top-10 seats/股）
# --------------------------------------------------------------------------
CCASS_SEAT_CSV = HIST_DIR / "ccass_seats.csv"


def append_ccass_seats(data: dict, date: str) -> int:
    """把當日 CCASS top-30 席位落 `data/history/ccass_seats.csv`（同日重跑覆蓋）。

    v5.25（M3）：top-30 口徑統一（主路徑／backfill／seed 一致）——bp 分母先可比。
    入場日期／建倉速度靠呢份累積計。回傳寫入行数。
    """
    snap = (data or {}).get("ccass") or {}
    if snap.get("status") not in ("ok", "partial"):
        return 0
    rows = []
    seen = set()
    for code, c in (snap.get("data") or {}).items():
        for r in (c.get("top") or []):
            key = (date, code, r.get("id"))
            if key in seen:
                continue
            seen.add(key)
            rows.append([date, code, r.get("id"), r.get("participant"),
                         r.get("shares"),
                         # v5.25（m13）：佔比欄統一寫 pct_issued（佔已發行）——
                         # runner 重算嘅「佔 CCASS 內」pct 唔好混入同一欄
                         r.get("pct_issued") or r.get("pct")])
    if not rows:
        return 0
    existing = []
    if CCASS_SEAT_CSV.exists():
        with open(CCASS_SEAT_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    with open(CCASS_SEAT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "參與者ID", "名稱", "持股", "佔比%"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1], r[2])) + rows)
    return len(rows)


def ccass_seat_history() -> dict:
    """{code: {pid: [{date, shares, pct}]}}，升序。供 ccass.analyze 計入場/建倉速度。"""
    out: dict = {}
    if not CCASS_SEAT_CSV.exists():
        return out
    with open(CCASS_SEAT_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            code = r.get("股票") or ""
            pid = r.get("參與者ID") or ""
            d = (r.get("日期") or "")[:10]
            if not code or not pid or not d:
                continue
            out.setdefault(code, {}).setdefault(pid, []).append(
                {"date": d, "shares": _f(r.get("持股")), "pct": _f(r.get("佔比%"))})
    for code in out:
        for pid in out[code]:
            out[code][pid].sort(key=lambda h: h["date"])
    return out


# --------------------------------------------------------------------------
# v5.17（用戶 2026-12-10 源清單）：北水（A00003/A00004）日頻序列＋dqe 逐股期权 OI
# --------------------------------------------------------------------------
CCASS_NB_CSV = HIST_DIR / "ccass_northbound.csv"
DQE_OI_CSV = HIST_DIR / "dqe_opt_oi.csv"


def append_ccass_northbound(results: dict, date: str) -> int:
    """把當日 CCASS 快照入面嘅北水席位（A00003/A00004＝中國結算滬/深港通通道）落盤。
    同日重跑覆蓋。回傳寫入股數。"""
    rows = []
    for code, c in (results or {}).items():
        nb = (c or {}).get("northbound") or {}
        if not nb:
            continue
        rows.append([date, code, nb.get("shares"), nb.get("pct_issued")])
    if not rows:
        return 0
    existing = []
    if CCASS_NB_CSV.exists():
        with open(CCASS_NB_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    with open(CCASS_NB_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "北水持股(股)", "北水佔已發行%"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) + rows)
    return len(rows)


def append_dqe_opt_oi(rows: list[dict], date: str) -> int:
    """dqe 逐股期权汇总落盤（同日重跑覆蓋）。"""
    if not rows:
        return 0
    existing = []
    if DQE_OI_CSV.exists():
        with open(DQE_OI_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    out_rows = [[date, r["code"], r["name"], r["vol_t"], r["vol_c"], r["vol_p"],
                 r["oi_t"], r["oi_c"], r["oi_p"], r["iv"]] for r in rows]
    with open(DQE_OI_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "名稱", "成交T", "成交C", "成交P",
                    "持仓T", "持仓C", "持仓P", "IV%"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) + out_rows)
    return len(out_rows)


# --------------------------------------------------------------------------
# v5.18（用戶數據源手冊）：沽空日頻＋期貨期權 OI 日頻
# --------------------------------------------------------------------------
SHORT_CSV = HIST_DIR / "short_selling.csv"
FUT_OI_CSV = HIST_DIR / "futures_oi_daily.csv"


def append_short_selling(rows: list[dict], date: str) -> int:
    if not rows:
        return 0
    existing = []
    if SHORT_CSV.exists():
        with open(SHORT_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    out_rows = [[date, r["code"], r["name"], r["short_sh"], r["short_amt"],
                 r["total_sh"], r["total_amt"], r["ratio"], r.get("flag") or ""]
                for r in rows]
    with open(SHORT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "名稱", "沽空股數", "沽空金額", "總成交股數",
                    "總成交金額", "沽空比率%", "標記"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) + out_rows)
    return len(out_rows)


MARKET_SHORT_CSV = HIST_DIR / "market_short.csv"
# v5.21：個股股價日頻（散戶 vs 機構背離圖嘅右軸）
STOCK_PX_CSV = HIST_DIR / "stock_px.csv"


def append_stock_px(rows: list[list], date: str = "") -> int:
    """rows = [[date, code, close]]；覆蓋同 (date,code)。"""
    existing = []
    if STOCK_PX_CSV.exists():
        keys = {(r[0], r[1]) for r in rows}
        with open(STOCK_PX_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                        if r and r[0] != "日期" and (r[0], r[1]) not in keys]
    with open(STOCK_PX_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "股票", "收盤"])
        w.writerows(sorted(existing, key=lambda r: (r[1], r[0])) +
                    sorted(rows, key=lambda r: (r[1], r[0])))
    return len(rows)


def stock_px_history(code: str) -> list[dict]:
    """[{date, close}] 升序。"""
    out = []
    if not STOCK_PX_CSV.exists():
        return out
    with open(STOCK_PX_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r.get("股票") != code:
                continue
            out.append({"date": (r.get("日期") or "")[:10], "close": _f(r.get("收盤"))})
    out.sort(key=lambda h: h["date"])
    return out


def append_market_short(row: dict, date: str) -> int:
    existing = []
    if MARKET_SHORT_CSV.exists():
        with open(MARKET_SHORT_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    out = [[date, row.get("n_sec"), row.get("turnover"), row.get("short_amt"),
            row.get("ratio")]]
    with open(MARKET_SHORT_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "成交證券數", "市場成交額", "沽空金額", "沽空比率%"])
        w.writerows(sorted(existing, key=lambda r: r[0]) + out)
    return 1


def market_short_history() -> list[dict]:
    """[{date, ratio}] 升序——全市場沽空比率日頻序列（相對倍數／中位帶用）。"""
    out = []
    if not MARKET_SHORT_CSV.exists():
        return out
    with open(MARKET_SHORT_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            out.append({"date": (r.get("日期") or "")[:10],
                        "ratio": _f(r.get("沽空比率%"))})
    out.sort(key=lambda h: h["date"])
    return out


def short_selling_history(code: str = "") -> list[dict]:
    """[{date, code, ratio}] 升序；code 空＝全部。供沽空 z-score／趨勢。"""
    out = []
    if not SHORT_CSV.exists():
        return out
    with open(SHORT_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if code and r.get("股票") != code:
                continue
            out.append({"date": (r.get("日期") or "")[:10], "code": r.get("股票"),
                        "ratio": _f(r.get("沽空比率%"))})
    out.sort(key=lambda h: h["date"])
    return out


def append_futures_oi_daily(out: dict, date: str) -> int:
    rows = [[date, k, v.get("label") or "", v.get("total_oi"), v.get("chg_oi"),
             v.get("contracts")] for k, v in (out or {}).items()
            if v.get("status") == "ok"]
    if not rows:
        return 0
    existing = []
    if FUT_OI_CSV.exists():
        with open(FUT_OI_CSV, encoding="utf-8-sig") as f:
            existing = [r for r in csv.reader(f)
                    if r and r[0] != date and r[0] != "日期"]  # v5.25 M2：header 行唔好混入數據體
    with open(FUT_OI_CSV, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["日期", "series", "名稱", "總OI", "日變化", "合約數"])
        w.writerows(sorted(existing, key=lambda r: (r[0], r[1])) + rows)
    return len(rows)


def futures_oi_history(series: str = "") -> list[dict]:
    out = []
    if not FUT_OI_CSV.exists():
        return out
    with open(FUT_OI_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if series and r.get("series") != series:
                continue
            out.append({"date": (r.get("日期") or "")[:10], "series": r.get("series"),
                        "oi": _f(r.get("總OI")), "chg": _f(r.get("日變化"))})
    out.sort(key=lambda h: h["date"])
    return out


def dqe_opt_oi_history(code: str = "") -> dict:
    """{code: [{date, oi_t}]} 升序——個股期权 OI Δ 用（flow 判定）。"""
    out: dict = {}
    if not DQE_OI_CSV.exists():
        return out
    with open(DQE_OI_CSV, encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if code and r.get("股票") != code:
                continue
            out.setdefault(r.get("股票") or "", []).append(
                {"date": (r.get("日期") or "")[:10], "oi_t": _f(r.get("持仓T"))})
    for k in out:
        out[k].sort(key=lambda h: h["date"])
    return out