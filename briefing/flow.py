# -*- coding: utf-8 -*-
"""三源合流判定（用戶《港股機構資金流：四大日頻數據源實戰手冊》2026-12-09 §5 矩陣）。

判斷「對沖平倉 vs 真實減持 vs 真實建倉」唔係單源信號——要交叉：
  序列 A（籌碼結構）：CCASS 席位按類加總 Δ——A1 外資託管／A2 南向／A3 零售／A4 中資券商／A5 外資投行
  序列 B（賣壓性質）：Daily Quotations 沽空比率（＋20 日 z-score）
  序列 C（槓桿情緒）：dqe 逐股期权 OI Δ＋期貨期權日報 HSI 期貨總 OI Δ
規則（手冊 §4/§5 矩陣）：
  投行席位 ↓ ＋ 沽空↑/OI↑   → 對沖平倉（中性）
  投行席位 ↓ ＋ 沽空平/OI平  → 真實減持（高）
  投行席位 ↑ ＋ 沽空↑/OI↑   → 對沖建倉（中性、非方向）
  投行席位 ↑ ＋ 平            → 真實外資建倉（高）
  託管行 ↓ ＋ 南向 ↑         → 外資賣、北水接（做多高）
  託管行 ↑ ＋ 南向 ↓         → 外資接、北水撤（做空高）
  零售 ↑ ＋ 沽空平/OI平      → 散戶接貨、機構派（反向高）
  恒指期貨總 OI ↑ ＋ 價跌 ＋ 全市場沽空↑ → 新空進場（順勢）
數據唔夠（源缺／歷史短）就標「數據不足」並列缺邊啲源——唔准猜。
"""
from __future__ import annotations

from typing import Any, Optional

from . import ccass as ccassmod
from . import config
from . import history as histmod

# 手冊 §5 序列定義（席位 ID 分組）
# v5.25（M11）：分組直接由 ccass.SEAT_CLASS 推導——分類單一來源，
# 避免 flow 同 ccass.analyze 兩套口徑（C00019=mixed、C00040=local_bank 等唔再各計各）
def _ids_for(classes: tuple) -> tuple:
    return tuple(pid for pid, cl in ccassmod.SEAT_CLASS.items() if cl in classes)


CUSTODY_IDS = _ids_for(("custodian", "local_bank", "mixed"))  # 託管類（含本地銀行/混合最大戶）
RETAIL_IDS = _ids_for(("retail",))
CNB_IDS = _ids_for(("cn_broker",))
IB_IDS = _ids_for(("ibank",))
NB_IDS = _ids_for(("northbound",))

_Z_UP = 2.0          # 沽空比率 z-score 異常閾（手冊：z>2 為異常）
_RATIO_UP = 1.5      # 或 今日比率 ≥ 20日均值×1.5
_OI_UP_PCT = 5.0     # 個股期权 OI 日變化 ≥ +5% 算「跳升」
_Z_WIN = 20


def _mean_std(vals: list[float]) -> tuple[Optional[float], Optional[float]]:
    if len(vals) < 5:
        return None, None
    n = len(vals)
    mu = sum(vals) / n
    var = sum((v - mu) ** 2 for v in vals) / max(n - 1, 1)
    return mu, var ** 0.5


def _median(vals: list[float]) -> Optional[float]:
    """v5.25（m6）：真中位數——之前「20日中位」其實係算術平均，名實不符。"""
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    return s[mid] if n % 2 else (s[mid - 1] + s[mid]) / 2.0


def _hsi_chip(px1: Optional[float], oi_chg_d: Optional[float],
              oi_5d: Optional[float], ratios20: list[float]) -> dict:
    """v5.22（用戶報告 2026-12-11 §3/§6）四象限＋假買盤判定——純函數版供單元測試。

    四象限（價 1 日 × OI 日變化）：只有兩格有 edge——價跌OI減＝5日技術反彈（勝率60%、
    20日無效）；價升OI減＝漲勢不可持續（20日超額 -0.22%）。新多/新空≈零。
    假買盤：散戶偏多（牛證街貨佔比 ≥ 20日中位×1.3）＋ OI 5日↑ → 發行商對沖被動多頭、
    之後 5 日偏弱（n=99, t=-3.43, 前後半一致）；散戶偏多但 OI↓ → 中性。
    """
    out: dict = {"quad": None, "quad_note": "", "fake_buy": None, "fake_note": "",
                 "bull_bias": None, "ratio_cur": None, "ratio_med20": None}
    if px1 is not None and oi_chg_d is not None:
        if px1 == 0 or oi_chg_d == 0:
            # v5.25（m7）：零值唔入四象限（之前 else 分支會將持平歸錯格）
            out["quad"] = "持平（零值不入象限）"
            out["quad_note"] = "價格或 OI 當日零變動——四象限不適用"
        elif px1 < 0 and oi_chg_d < 0:
            out["quad"] = "價跌OI減（多頭平倉）"
            out["quad_note"] = "5日技術反彈（勝率60%）、20日無效——只做短線、唔當左側抄底"
        elif px1 > 0 and oi_chg_d < 0:
            out["quad"] = "價升OI減（空頭回補）"
            out["quad_note"] = "漲勢靠平倉推動、無新錢——漲勢不可持續（20日超額 -0.22%）"
        elif px1 > 0 and oi_chg_d > 0:
            out["quad"] = "價升OI增（新多）"
            out["quad_note"] = "近零 edge（5日超額 -0.05%）；OI 增加本身無方向信息"
        else:
            out["quad"] = "價跌OI增（新空）"
            out["quad_note"] = "近零 edge（20日超額 +0.16%）；必須配價格讀"
    if ratios20:
        med = _median(ratios20)  # v5.25（m6）：真中位
        out["ratio_med20"] = round(med, 2)
        cur = ratios20[-1]
        out["ratio_cur"] = cur
        out["bull_bias"] = bool(cur >= med * 1.3)
        if out["bull_bias"] and oi_5d is not None:
            out["fake_buy"] = bool(oi_5d > 0)
            if oi_5d > 0:
                out["fake_note"] = ("散戶偏多＋OI同步↑＝假買盤（發行商對沖被動多頭）；"
                                    "之後5日偏弱、唔好追多（n=99, t=-3.43, 前後半一致）")
            else:
                out["fake_note"] = "散戶偏多但 OI↓＝對沖盤沒跟上、結構中性"
    return out


def _class_delta(rows: list[dict], ids: tuple) -> Optional[float]:
    if not rows:
        return None
    return sum(r.get("delta") or 0 for r in rows if r.get("id") in ids)


def compute(data: dict) -> dict:
    ss_watch = ((data.get("short_selling") or {}).get("watch")) or {}
    fut = data.get("futures_oi_daily") or {}
    hsif = (fut.get("series") or {}).get("hsif") or {}
    diff = (data.get("ccass_diff") or {}).get("moved") or {}
    # v5.25（n18）：全檔 load 一次，唔好喺 per-code 循环反复重解析
    _mkt_map = {h["date"]: h["ratio"] for h in histmod.market_short_history()}
    _seat_hist = histmod.ccass_seat_history()
    _dqe_hist = histmod.dqe_opt_oi_history()
    signals: list[dict] = []
    for code in config.CCASS_WATCH:
        rows = diff.get(code) or []
        miss: list[str] = []
        if not rows:
            miss.append("CCASS 差分")
        d_ib = _class_delta(rows, IB_IDS)
        d_cu = _class_delta(rows, CUSTODY_IDS)
        d_re = _class_delta(rows, RETAIL_IDS)
        d_nb_seat = _class_delta(rows, NB_IDS)
        # 南向序列（獨立日頻 CSV，比席位差分準）
        nb_h = (_seat_hist.get(code) or {}).get("A00003") or []
        nb_sh = 0.0
        if len(nb_h) >= 2:
            a, b = nb_h[-2].get("shares"), nb_h[-1].get("shares")
            if a and b:
                nb_sh = b - a
        else:
            miss.append("北向/南向歷史")
            nb_sh = d_nb_seat or 0.0
        # 沽空比率＋z＋相對倍數（手冊 v5.20 校正：個股比率÷當日全市場比率才係可比強弱指標；
        # 全市場中位 ~20.06%、區間 16~31%——唔用固定 15% 閾值）
        ratio = (ss_watch.get(code) or {}).get("ratio")
        mkt_ratio = (data.get("short_selling") or {}).get("market_ratio")
        ss_hist = [h["ratio"] for h in histmod.short_selling_history(code)
                   if h["ratio"] is not None][-_Z_WIN - 1:-1]
        mu, sd = _mean_std(ss_hist)
        z = None
        if ratio is not None and mu and sd:
            z = (ratio - mu) / sd
        if ratio is None:
            miss.append("沽空比率")
        mkt_map = _mkt_map  # v5.25（n18）：loop 外 load 一次
        rel_hist = []
        # v5.25（m8）：基線剔走當日自身（同 ss_hist 口徑對齊），z_rel 唔会被自身值稀釋
        for h in histmod.short_selling_history(code)[- _Z_WIN - 1:-1]:
            mr = mkt_map.get(h["date"])
            if h["ratio"] is not None and mr:
                rel_hist.append(h["ratio"] / mr)
        rel = (ratio / mkt_ratio) if (ratio is not None and mkt_ratio) else None
        mu_r, sd_r = _mean_std(rel_hist)
        z_rel = ((rel - mu_r) / sd_r) if (rel is not None and mu_r and sd_r) else None
        if z_rel is not None:
            short_up = bool(z_rel > _Z_UP or (mu_r and rel >= mu_r * _RATIO_UP))
        else:
            # 相對倍數歷史唔夠 → 退個股自身比率 z（v5.18 路徑）
            short_up = bool((z is not None and z > _Z_UP)
                            or (ratio is not None and mu and ratio >= mu * _RATIO_UP))
        # 個股期权 OI Δ（dqe 歷史）
        oi_h = _dqe_hist.get(code) or []
        oi_pct = None
        if len(oi_h) >= 2:
            a, b = oi_h[-2].get("oi_t"), oi_h[-1].get("oi_t")
            if a and b:
                oi_pct = (b - a) / a * 100.0
        else:
            miss.append("dqe 期权 OI 歷史")
        oi_up = bool(oi_pct is not None and oi_pct >= _OI_UP_PCT)
        flat = (z is None or abs(z) <= 1.0) and (oi_pct is None or abs(oi_pct) < _OI_UP_PCT)
        # 判定（手冊矩陣）——targeted gating：缺源只封依賴嗰條規則，唔一刀切
        hedge_ok = (z is not None) or (oi_pct is not None)  # 對沖判定可唔可評
        verdict, trad = "無明確信號", ""
        if d_ib is not None and d_ib < 0:
            if short_up or oi_up:
                verdict, trad = "對沖平倉（中性）", "無"
            elif hedge_ok and flat and ratio is not None:
                # v5.25（m9）：沽空缺時唔准出「已驗證」嘅真實減持——降級未驗證
                verdict, trad = "真實減持（高）", "高"
            else:
                verdict, trad = "真實減持（對沖未驗證：沽空/OI 缺）", "高（未驗證）"
        elif d_ib is not None and d_ib > 0:
            if short_up or oi_up:
                verdict, trad = "對沖建倉（中性、非方向）", "無"
            elif hedge_ok and flat and ratio is not None:
                verdict, trad = "真實外資建倉（高）", "高"
            else:
                verdict, trad = "真實外資建倉（對沖未驗證：沽空/OI 缺）", "高（未驗證）"
        elif d_cu is not None and nb_h and d_cu < 0 and nb_sh > 0:
            verdict, trad = "外資賣、北水接（做多高）", "高"
        elif d_cu is not None and nb_h and d_cu > 0 and nb_sh < 0:
            verdict, trad = "外資接、北水撤（做空高）", "高"
        elif d_re is not None and d_re > 0 and hedge_ok and flat:
            verdict, trad = "散戶接貨、機構派（反向高）", "高"
        if verdict == "無明確信號" and miss:
            verdict = f"數據不足（缺：{'、'.join(miss)}）"
            trad = ""
        signals.append({
            "code": code, "verdict": verdict, "tradeability": trad,
            "d_ibank": d_ib, "d_custody": d_cu, "d_retail": d_re, "d_nb_seat": nb_sh,
            "nb_delta": nb_sh, "short_ratio": ratio, "short_z": z,
            "oi_delta_pct": oi_pct, "missing": miss,
        })
    # 市場級（手冊矩陣第 8 行）
    mkt = {}
    mkt_ratio = (data.get("short_selling") or {}).get("market_ratio")
    hsi_chg = ((data.get("futures") or {}).get("hsi_cash") or {}).get("pct")
    mkt["hsi_fut_oi"] = hsif.get("total_oi")
    mkt["hsi_fut_oi_chg"] = hsif.get("chg_oi")
    mkt["market_short_ratio"] = mkt_ratio
    mkt["hsi_pct"] = hsi_chg
    # 全市場沽空 vs 20 日中位帶（手冊校正：中位 ~20.06%，唔用固定 15%）
    mkt_ratios = [h["ratio"] for h in histmod.market_short_history()
                  if h["ratio"]][-_Z_WIN:]
    med_m = _median(mkt_ratios)  # v5.25（m6）：中位帶（手冊校正：中位 ~20.06%）
    elevated = bool(mkt_ratio is not None and med_m and mkt_ratio > med_m * 1.25)
    sig8 = ""
    if (hsif.get("chg_oi") and hsif["chg_oi"] > 0 and hsi_chg is not None
            and hsi_chg < 0 and elevated):
        sig8 = (f"恒指期貨 OI↑＋價跌＋全市場沽空偏高（{mkt_ratio}% vs 20日中位 "
                f"{mu_m:.1f}%）→ 新空進場、下跌有增量（順勢）")
    mkt["signal8"] = sig8
    mkt["market_ratio_med20"] = round(med_m, 2) if med_m else None
    # v5.22：恒指籌碼結構（用戶報告 2026-12-11）：四象限＋假買盤
    foi = histmod.futures_oi_history("hsif")
    oi_5d = None
    if len(foi) >= 6 and foi[-1].get("oi") and foi[-6].get("oi"):
        oi_5d = foi[-1]["oi"] - foi[-6]["oi"]
    oi_chg_d = foi[-1].get("chg") if foi else None
    cb_hist = histmod.cbbc_history()
    cb_ratios = [r for r in (cb_hist.get("ratio") or []) if r is not None][-_Z_WIN:]
    chip = _hsi_chip(hsi_chg, oi_chg_d, oi_5d, cb_ratios)
    chip["oi_5d"] = oi_5d
    mkt["hsi_chip"] = chip
    # v5.23：CBBC 殺倉事件＋週內信号（用戶 kill report 2026-12-11）
    # 殺倉：活躍牛/熊證數目單日 ≤-8% ＋ 當日或前一日恒指反向 ≥0.3%；
    # 注意收回 T+1 移除——見事件時價格已反向走完一日；極端強度（≤-15%）僅參考、不顯著。
    ba = cb_hist.get("bull_active") or []
    bea = cb_hist.get("bear_active") or []
    kill = None
    if len(ba) >= 2 and ba[-1] and ba[-2]:
        chg_b = (ba[-1] - ba[-2]) / ba[-2] * 100
        chg_e = None
        if len(bea) >= 2 and bea[-1] and bea[-2]:
            chg_e = (bea[-1] - bea[-2]) / bea[-2] * 100
        if chg_b <= -8 and (hsi_chg or 0) <= -0.3:
            kill = {"type": "殺牛", "chg": round(chg_b, 1), "strong": chg_b <= -15}
        elif chg_e is not None and chg_e <= -8 and (hsi_chg or 0) >= 0.3:
            kill = {"type": "殺熊", "chg": round(chg_e, 1), "strong": chg_e <= -15}
    mkt["kill"] = kill
    # 週內：週四系統性偏弱；週一收漲 → 週三至週五偏弱（p=0.011 / 0.014）
    import datetime as _dtm
    try:
        _bd = _dtm.date.fromisoformat(data.get("briefing_date") or "")
    except ValueError:
        _bd = None
    wk: list[str] = []
    if _bd is not None:
        if _bd.weekday() == 3:
            wk.append("週四系統性偏弱（−0.45%、70% 下跌、p=0.011）")
        hs = ((data.get("hsi_history") or {}).get("HSI")) or []
        mon_i = None
        for i, r in enumerate(hs):
            try:
                if _dtm.date.fromisoformat(r.get("date")).weekday() == 0:
                    mon_i = i
            except (ValueError, TypeError):
                continue
        if mon_i is not None and mon_i > 0 and _bd.weekday() in (2, 3, 4):
            c0, c1 = hs[mon_i].get("close"), hs[mon_i - 1].get("close")
            if c0 and c1 and c0 > c1:
                wk.append("週一收漲 → 週三至週五歷史上偏弱（−0.76%、勝率 31%、p=0.014）")
    mkt["weekday_note"] = wk
    return {"signals": signals, "market": mkt, "rules": "manual-2026-12-09 §5 + v5.20/v5.22/v5.23 校正"}


def options_lead_md(data: dict) -> str:
    """v5.29（用戶 2026-12-11）：期權 module 嘅「倉位規模」leading 句——放模組標題下最前。

    大戶長/短倉總數（options_pos.participant.tables.long_oi/short_oi.total = [上期, 最新]）
    ＋增減%＋長短淨差＋規模判定（長短同增＝倉位規模擴大非方向性／同減＝縮細／分歧＝方向候選）。
    """
    op = (data.get("options_pos") or {}).get("participant") or {}
    tb = op.get("tables") or {}
    lt = (tb.get("long_oi") or {}).get("total") or []
    st = (tb.get("short_oi") or {}).get("total") or []
    if not lt or not st:
        return ""
    lc = lt[-1]
    sc = st[-1]
    lp = lt[0] if len(lt) > 1 else None
    sp = st[0] if len(st) > 1 else None
    try:
        lc, sc = float(lc), float(sc)
    except (TypeError, ValueError):
        return ""
    pl = ((lc / float(lp) - 1) * 100) if lp else None
    ps = ((sc / float(sp) - 1) * 100) if sp else None
    if pl is not None and ps is not None:
        if pl > 0 and ps > 0:
            verdict = "長短同增→倉位規模擴大，非方向性"
        elif pl < 0 and ps < 0:
            verdict = "長短同減→倉位規模縮細，非方向性"
        else:
            verdict = "長短分歧→方向性候選（睇淨差）"
    else:
        verdict = "增減%缺（單期快照）"
    net = lc - sc
    line = (f"> 倉位規模：大戶長倉 {lc:,.0f} 張"
            + (f"（{pl:+.1f}%）" if pl is not None else "")
            + f"、短倉 {sc:,.0f} 張" + (f"（{ps:+.1f}%）" if ps is not None else "")
            + f"，{verdict}；長短淨差 {net:+,.0f} 張（描述非預測）。")
    return line


def appendix_md(data: dict) -> str:
    """判定表 markdown（附錄用）。v5.29（用戶）：數據不足嘅股唔顯示；全唔夠就成塊唔出。"""
    fl = data.get("flow") or {}
    sigs = [s for s in (fl.get("signals") or [])
            if not str(s.get("verdict") or "").startswith("數據不足")]
    if not sigs:
        return ""
    lines = ["## 附錄：三源合流判定（對沖平倉 vs 真實減持）", "",
             "| 股票 | 判定 | 可交易性 | 投行Δ | 託管Δ | 零售Δ | 南向Δ(股) | 沽空比率% | z | 期权OIΔ% |",
             "|---|---|---|---|---|---|---|---|---|---|"]
    for s in sigs:
        def _f(v):
            return "—" if v is None else f"{v:+,.0f}" if abs(v) >= 100 else f"{v:+.2f}"
        _sr = "—" if s["short_ratio"] is None else f"{s['short_ratio']}"
        _sz = "—" if s["short_z"] is None else f"{s['short_z']:+.1f}"
        _oi = "—" if s["oi_delta_pct"] is None else f"{s['oi_delta_pct']:+.1f}"
        lines.append(f"| {s['code']} | {s['verdict']} | {s['tradeability'] or '—'} "
                     f"| {_f(s['d_ibank'])} | {_f(s['d_custody'])} | {_f(s['d_retail'])} "
                     f"| {_f(s['nb_delta'])} | {_sr} | {_sz} | {_oi} |")
    mkt = fl.get("market") or {}
    tail = []
    if mkt.get("hsi_fut_oi") is not None:
        tail.append(f"恒指期貨總 OI {mkt['hsi_fut_oi']:,} 張（日 {mkt.get('hsi_fut_oi_chg'):+,}）")
    if mkt.get("market_short_ratio") is not None:
        tail.append(f"全市場沽空佔比 {mkt['market_short_ratio']}%")
    if mkt.get("signal8"):
        tail.append(mkt["signal8"])
    if tail:
        lines += ["", "> 市場級：" + "；".join(tail) + "。"]
    chip = (fl.get("market") or {}).get("hsi_chip") or {}
    if chip.get("quad"):
        lines += ["", f"> 恒指四象限：{chip['quad']}——{chip['quad_note']}。"]
    if chip.get("fake_buy") is not None:
        lines += [f"> 假買盤判定：散戶偏多＝{'係' if chip.get('bull_bias') else '唔係'}、"
                  f"OI 5日＝{chip.get('oi_5d')} → "
                  f"{chip.get('fake_note') or '中性'}。"]
    if chip.get("ratio_cur") is not None:
        lines += [f"> 牛證街貨佔比 {chip['ratio_cur']} vs 20日中位 {chip.get('ratio_med20')}"
                  "（樣本係單邊跌市，見用戶報告 §8 局限——升市環境會唔會反轉答唔到）。"]
    _mkt = fl.get("market") or {}
    if _mkt.get("kill"):
        _k = _mkt["kill"]
        lines += [f"> CBBC 殺倉事件：{_k['type']}（活躍證數目單日 {_k['chg']}%"
                  f"{'，極端強度' if _k.get('strong') else ''}）——收回 T+1 移除，見事件時價格已反向走完一日；極端強度格僅參考（p 不顯著）。"]
    if _mkt.get("weekday_note"):
        lines += ["> 週內信号：" + "；".join(_mkt["weekday_note"]) + "。"]
    if tail or chip:
        lines += ["", "> 注：散戶 vs 機構係**同期描述**（實測相關強但無領先力，見用戶實測報告 §1）；",
                  "> 沽空強弱用**相對倍數**（個股比率÷當日全市場比率）vs 自身 20 日帶，唔用固定閾值。",
                  "", "> 規則＝用戶數據源手冊 §5 矩陣＋v5.20/v5.22 校正；數據不足嘅股會列缺邊啲源，唔准猜。"]
    return "\n".join(lines)


def futures_notes_md(data: dict) -> str:
    """v5.27（用戶 2026-12-11）：期貨/夜期「可能性最高嘅結論同影響」文字塊。

    用戶話四象限/假買盤底圖太亂唔顯示——結論直接寫入模組 3（期貨/夜期分析）正文。
    數據源＝flow.compute 嘅 market 信号（hsi_chip/kill/weekday/OI/沽空帶）；
    data 冇 flow 鍵（舊快照）就即場 compute。
    """
    fl = data.get("flow") or {}
    mkt = fl.get("market") or {}
    if not mkt:
        try:
            mkt = (compute(data) or {}).get("market") or {}
        except Exception:  # noqa: BLE001
            mkt = {}
    chip = mkt.get("hsi_chip") or {}
    # v5.27：guard 用「有冇任何有意義信号」——chip dict 有鍵但全空值唔算信号
    has_any = bool(chip.get("quad") or chip.get("fake_buy") is not None
                   or mkt.get("kill") or mkt.get("weekday_note")
                   or mkt.get("hsi_fut_oi") or mkt.get("market_short_ratio"))
    if not has_any:
        return ""
    lines = ["### 期貨/夜期影響（可能性最高嘅結論）", ""]
    if chip.get("quad"):
        lines.append(f"- 四象限：**{chip['quad']}**——{chip.get('quad_note') or ''}")
    if chip.get("fake_buy") is not None:
        lines.append(f"- 假買盤：散戶偏多＝{'係' if chip.get('bull_bias') else '唔係'}、"
                     f"OI 5日＝{chip.get('oi_5d')} → {chip.get('fake_note') or '中性'}")
    k = mkt.get("kill")
    if k:
        lines.append(f"- 殺倉事件：**{k['type']}**（活躍證數目單日 {k['chg']}%"
                     f"{'，極端強度' if k.get('strong') else ''}）——見事件時價格已反向走完一日；"
                     "只值當天、唔延續隔夜")
    else:
        lines.append("- 殺倉事件：今日冇（殺倉/吸收信号只喺殺倉日有意義）")
    if mkt.get("weekday_note"):
        lines.append("- 週內：" + "；".join(mkt["weekday_note"]))
    oi = mkt.get("hsi_fut_oi")
    if oi:
        lines.append(f"- 槓桿情緒：恒指期貨總 OI {oi:,} 張（日 {mkt.get('hsi_fut_oi_chg'):+,} 張）")
    mr = mkt.get("market_short_ratio")
    mm = mkt.get("market_ratio_med20")
    if mr and mm:
        lines.append(f"- 沽空情緒：全市場沽空比率 {mr}% vs 20日中位 {mm}%"
                     f"（{'偏高' if mr > mm * 1.25 else '中性帶'}）")
    lines += ["", "> 口徑：四象限/假買盤/殺倉見用戶實測報告；結論係概率標籤、唔係方向預測。"]
    return "\n".join(lines)