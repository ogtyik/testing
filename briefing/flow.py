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
CUSTODY_IDS = ("C00019", "C00010", "C00039", "C00074", "C00016", "C00093", "C00040")
RETAIL_IDS = ("B01955", "B02142", "B01590", "B01345", "B01284")
CNB_IDS = ("B01130", "B01565", "B01901")
IB_IDS = ("B01451", "B01274", "B01161", "B01224")
NB_IDS = ("A00003", "A00004")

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


def _class_delta(rows: list[dict], ids: tuple) -> Optional[float]:
    if not rows:
        return None
    return sum(r.get("delta") or 0 for r in rows if r.get("id") in ids)


def compute(data: dict) -> dict:
    ss_watch = ((data.get("short_selling") or {}).get("watch")) or {}
    fut = data.get("futures_oi_daily") or {}
    hsif = (fut.get("series") or {}).get("hsif") or {}
    diff = (data.get("ccass_diff") or {}).get("moved") or {}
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
        nb_h = histmod.ccass_seat_history().get(code, {}).get("A00003") or []
        nb_sh = 0.0
        if len(nb_h) >= 2:
            a, b = nb_h[-2].get("shares"), nb_h[-1].get("shares")
            if a and b:
                nb_sh = b - a
        else:
            miss.append("北向/南向歷史")
            nb_sh = d_nb_seat or 0.0
        # 沽空比率＋z
        ratio = (ss_watch.get(code) or {}).get("ratio")
        ss_hist = [h["ratio"] for h in histmod.short_selling_history(code)
                   if h["ratio"] is not None][-_Z_WIN - 1:-1]
        mu, sd = _mean_std(ss_hist)
        z = None
        if ratio is not None and mu and sd:
            z = (ratio - mu) / sd
        if ratio is None:
            miss.append("沽空比率")
        short_up = bool((z is not None and z > _Z_UP)
                        or (ratio is not None and mu and ratio >= mu * _RATIO_UP))
        # 個股期权 OI Δ（dqe 歷史）
        oi_h = histmod.dqe_opt_oi_history().get(code) or []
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
            elif hedge_ok and flat:
                verdict, trad = "真實減持（高）", "高"
            else:
                verdict, trad = "真實減持（對沖未驗證：沽空/OI 缺）", "高（未驗證）"
        elif d_ib is not None and d_ib > 0:
            if short_up or oi_up:
                verdict, trad = "對沖建倉（中性、非方向）", "無"
            elif hedge_ok and flat:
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
    sig8 = ""
    if hsif.get("chg_oi") and hsif["chg_oi"] > 0 and hsi_chg is not None and hsi_chg < 0:
        sig8 = "恒指期貨 OI↑＋價跌" + ("＋全市場沽空偏高" if (mkt_ratio or 0) > 15 else "") + \
               "→ 新空進場、下跌有增量（順勢）"
    mkt["signal8"] = sig8
    return {"signals": signals, "market": mkt, "rules": "manual-2026-12-09 §5"}


def appendix_md(data: dict) -> str:
    """判定表 markdown（附錄用）。"""
    fl = data.get("flow") or {}
    sigs = fl.get("signals") or []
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
        lines += ["", "> 市場級：" + "；".join(tail) + "。",
                  "", "> 規則＝用戶數據源手冊 §5 矩陣；數據不足嘅股會列缺邊啲源，唔准猜。"]
    return "\n".join(lines)