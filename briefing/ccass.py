# -*- coding: utf-8 -*-
"""CCASS 席位分析（v5.9，用戶研究 2026-12-10）：席位分類＋閾值異常＋散戶/機構背離度。

口徑與坑（用戶 2026-12-10 實測筆記）：
- CCASS 記錄的是**託管通道**、不是**資金身份** → 分類係概率標籤、唔係身份證；
- 投行席位（高盛/摩根士丹利/UBS/美林）持倉好多係牛熊證/窩輪/accumulator 對沖倉 →
  變動唔係方向性看法，異常表**默认排除** ibank 類；
- A00003／A00004 ＝ 中國結算（滬/深港通通道）→ 北水，口徑最乾淨、每日更新；
- T+2 交收：CCASS 反映留倉意圖、過濾咗日內雜訊；
- 源頁返回 200+ 席位但快照只存 top-10 → 背離度係 **top-seat 口徑**，脚註要寫明；
- 入場日期/建倉速度靠 `data/history/ccass_seats.csv` 逐日累積（top-10 席位）。
"""
from __future__ import annotations

from typing import Any, Optional

# participant id → 類別（用戶 2026-12-10 提供嘅表；未列嘅 id 留空＝other）
SEAT_CLASS: dict[str, str] = {
    # 北水（滬/深港通托管通道）——口徑最乾淨
    "A00003": "northbound", "A00004": "northbound",
    # 散戶／互聯網券商
    "B01955": "retail", "B02142": "retail", "B01590": "retail",
    "B01345": "retail", "B01284": "retail",
    # 外資機構託管
    "C00010": "custodian", "C00039": "custodian", "C00074": "custodian",
    "C00016": "custodian", "C00093": "custodian",
    # 外資投行（含對沖）——異常表默认排除
    "B01451": "ibank", "B01274": "ibank", "B01161": "ibank", "B01224": "ibank",
    # 中資券商
    "B01130": "cn_broker", "B01565": "cn_broker", "B01901": "cn_broker",
    # 本地銀行／華資
    "C00033": "local_bank", "C00040": "local_bank", "C00003": "local_bank",
    "C00028": "local_bank", "C00011": "local_bank",
    # 混合最大戶（國際機構＋本地豪門＋零售全混）
    "C00019": "mixed",
}

CLASS_LABEL = {
    "northbound": "北水", "retail": "散戶券商", "custodian": "外資託管",
    "ibank": "投行(對沖)", "cn_broker": "中資券商", "local_bank": "本地銀行",
    "mixed": "混合最大戶", "other": "未分類",
}

# 背離度用嘅「託管銀行」合計＝外資託管＋本地銀行（用户：散户 vs 托管行）
_CUSTODIAN_CLASSES = ("custodian", "local_bank")


def classify(pid: str) -> str:
    return SEAT_CLASS.get((pid or "").strip().upper(), "other")


def _pct_of_total(r: dict) -> Optional[float]:
    """由席位自身 shares/pct_of_total 反推總持股，回傳 delta 佔總持股嘅 %。"""
    try:
        sh = float(r.get("shares"))
        pc = float(str(r.get("pct_of_total") or "").strip().rstrip("%"))
    except (TypeError, ValueError):
        return None
    if not sh or pc <= 0:
        return None
    total = sh / (pc / 100.0)
    return r["delta"] / total * 100.0


def analyze(cur: dict, diff: dict, prev: Optional[dict] = None,
            hist: Optional[dict] = None) -> dict:
    """由當日差分產出：異常席位變動表＋散戶/機構背離度＋入場/建倉注記。

    返回 {status, anomalies:[...], divergence:{...}, categories:{...}, note}。
    anomalies 規則（用戶 2026-12-10 設計）：
      1. 排除 ibank（對沖倉唔係方向）；
      2. |Δ 佔總持股| ≥ CCASS_ANOM_PCT（默认 0.05%）**或** 首次進入 top-10；
      3. 注記帶建倉速度（hist 累積够先有）。
    """
    out: dict[str, Any] = {"status": "missing", "anomalies": [],
                           "divergence": {}, "categories": {}, "note": ""}
    if not diff or diff.get("status") != "ok":
        out["note"] = (diff or {}).get("note") or "無差分可用"
        return out
    from . import config as _cfg
    anom_pct = float(getattr(_cfg, "CCASS_ANOM_PCT", 0.05))
    cur_data = (cur or {}).get("data") or {}
    prev_data = (prev or {}).get("data") or {}
    anomalies: list[dict] = []
    cat_delta: dict[str, float] = {}
    for code, rows in (diff.get("moved") or {}).items():
        prev_ids = {r.get("id") for r in ((prev_data.get(code) or {}).get("top") or [])}
        cur_ids = {r.get("id") for r in ((cur_data.get(code) or {}).get("top") or [])}
        for r in rows:
            pid = (r.get("id") or "").strip().upper()
            cl = classify(pid)
            cat_delta[cl] = cat_delta.get(cl, 0.0) + float(r.get("delta") or 0)
            if cl == "ibank":
                continue  # 對沖倉唔係方向性看法 → 唔入異常表
            dtp = _pct_of_total(r)
            notes: list[str] = []
            hit = dtp is not None and abs(dtp) >= anom_pct
            if dtp is not None:
                notes.append(f"Δ≈{dtp:+.3f}% 總持股")
            # 建倉速度：hist 入面同一席位連續同向增減天數
            _streak = _build_streak(hist or {}, code, pid)
            if _streak:
                notes.append(_streak)
            if hit:
                anomalies.append({
                    "code": code, "id": pid,
                    "name": r.get("participant") or "",
                    "class": cl, "class_label": CLASS_LABEL.get(cl, cl),
                    "delta": r.get("delta"), "delta_total_pct": dtp,
                    "pct_of_total": r.get("pct_of_total"),
                    "note": "；".join(notes) or "—",
                })
    # v5.25（m10）：新入席席位永遠唔會入差分表（diff 只輸出新舊都在嘅席位）→
    # 喺 analyze 層直接用 cur/prev top 清單判定（delta＝現持股、當新入由 0 起計）
    if prev is not None:
        for code, c in (cur_data or {}).items():
            prev_top = {r.get("id") for r in ((prev_data.get(code) or {}).get("top") or [])}
            for r in (c.get("top") or []):
                pid = (r.get("id") or "").strip().upper()
                if pid in prev_top:
                    continue
                cl = classify(pid)
                if cl == "ibank":
                    continue
                dtp = r.get("pct_of_total")
                if dtp is None:
                    dtp = r.get("pct")
                note = "首次進入 top-10"
                if dtp is not None:
                    note += f"（Δ≈{float(dtp):+.3f}% 總持股）"
                anomalies.append({
                    "code": code, "id": pid, "name": r.get("participant") or "",
                    "class": cl, "class_label": CLASS_LABEL.get(cl, cl),
                    "delta": r.get("shares"), "delta_total_pct": dtp,
                    "pct_of_total": r.get("pct_of_total"),
                    "note": note,
                })
    anomalies.sort(key=lambda a: -abs(a.get("delta_total_pct") or 0))
    out["anomalies"] = anomalies[:12]
    out["categories"] = {CLASS_LABEL.get(k, k): round(v) for k, v in cat_delta.items()}
    retail_d = cat_delta.get("retail", 0.0)
    cust_d = sum(cat_delta.get(c, 0.0) for c in _CUSTODIAN_CLASSES)
    nb_d = cat_delta.get("northbound", 0.0)
    out["divergence"] = {
        "retail": round(retail_d), "custodian": round(cust_d), "northbound": round(nb_d),
        "diff": round(retail_d - cust_d),
        "note": ("散戶券商合計 vs 託管銀行合計嘅差分（top-seat 口徑、T+1 披露；"
                 "散戶流入＋機構流出＝派發背離信号）"),
    }
    out["status"] = "ok"
    out["note"] = diff.get("note") or ""
    return out


def _build_streak(hist: dict, code: str, pid: str) -> str:
    """由 ccass_seats.csv 歷史計「連續 N 日同向增/減」或「新入場」注記。"""
    per = ((hist or {}).get(code) or {}).get(pid) or []
    if not per:
        return ""
    per = sorted(per, key=lambda h: h.get("date") or "")
    if len(per) < 2:
        return ""
    # 首次出現係咪近 5 個日曆日內 → 新入場
    dates = [h.get("date") or "" for h in per]
    last = dates[-1]
    first_recent = None
    try:
        import datetime as _dt
        _ld = _dt.date.fromisoformat(last)
        fd = _dt.date.fromisoformat(dates[0])
        if (_ld - fd).days <= 6:
            first_recent = dates[0]
    except ValueError:
        pass
    # 連續同向 delta（用相鄰日 shares 差）
    deltas = []
    for i in range(1, len(per)):
        a, b = per[i].get("shares"), per[i - 1].get("shares")
        try:
            deltas.append(float(a) - float(b))
        except (TypeError, ValueError):
            deltas.append(0.0)
    tail = deltas[-5:]
    sign = 1 if tail and tail[-1] > 0 else (-1 if tail and tail[-1] < 0 else 0)
    streak = 0
    for d in reversed(tail):
        if sign and ((d > 0) == (sign > 0)):
            streak += 1
        else:
            break
    notes = []
    if first_recent:
        notes.append(f"新入場（{first_recent} 起）")
    if streak >= 3:
        notes.append(f"連續 {streak} 日{'吸籌' if sign > 0 else '減倉'}")
    return "；".join(notes)