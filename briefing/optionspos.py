# -*- coding: utf-8 -*-
"""模組 11：期權與大戶持倉（HKEX 免費官方數據）。

口徑紀律（同全專案一致）：
  · 只報**事實與口径**，唔報方向建議。IV 係風險定價描述，唔係訊號。
  · 參與者持倉要寫明三個限制：匿名、每週、只恒指期貨。
  · 參與者可能**同時**擴大長倉同短倉 → 嗰個係倉位規模擴大（做市／對沖），唔係方向。
    方向性讀法只用「長倉變化 − 短倉變化」呢一欄，並標明係描述唔係預測。
  · 推導得出嘅嘢（call/put 分類）要標口径；互證唔過嘅底層標「口径可疑」並唔准入結論。
  · 冇 per-strike OI（HKEX 免費檔冇呢個欄）→ 唔准用 IV 或成交量冒充持倉。
"""
from __future__ import annotations

from typing import Optional

from . import hkexdata

TITLE = "期權與大戶持倉"
UNDERLYINGS = ("HSI", "PHS", "MHI", "TCH", "ALB")
NAME_CN = {"HSI": "恒指期貨", "PHS": "恒指期貨期權", "MHI": "小恒指期權",
           "TCH": "騰訊期權", "ALB": "阿里期權"}


def analyze(data: dict) -> dict:
    """讀已累積嘅 HKEX 檔；缺檔就標 missing，唔會扮到有結果。"""
    days = hkexdata.load_rp006(int(data.get("_opt_days", 10)))
    part = hkexdata.participant_moves()
    out: dict = {"status": "missing", "iv": None, "participant": part}
    if days:
        out["iv"] = hkexdata.iv_surface(days, UNDERLYINGS)
        out["iv_dates"] = [d["date"] for d in days]
        out["status"] = "ok"
    if part.get("status") == "ok":
        out["status"] = "ok"
    if out["status"] == "missing":
        out["note"] = ("未搵到 HKEX 期權檔 → 先跑 scripts/collect_hkex_derivatives.py "
                       "同 scripts/collect_hkex_participant_oi.py（每日簡報會自動補）")
    return out


def table(res: dict) -> str:
    lines = [f"### {TITLE}", ""]
    iv = res.get("iv")
    if iv and iv.get("by_underlying"):
        lines += ["**期權隱含波動率（HKEX 官方 RP006 檔，日終結算口径）**", "",
                  "| 產品 | 系列數 | 參考價（來源） | ATM IV | 5 日 IV 變化 | Skew | Skew 口径 | 標記 |",
                  "|---|---|---|---|---|---|---|---|"]
        for u, rec in iv["by_underlying"].items():
            ser = rec.get("series") or []
            if not ser:
                continue
            last = ser[-1]
            ivs = [s["atm"] for s in ser if s.get("atm")]
            chg = f"{ivs[-1] - ivs[0]:+.2f}" if len(ivs) >= 2 else "—"
            tag = "⚠️ 口径可疑" if last.get("suspect") else ""
            lines.append(f"| {NAME_CN.get(u, u)} | {last['n']:,} | {last['ref']}（{rec['ref_src']}） "
                         f"| {last['atm']}% | {chg} | {last['skew']} | {last['skew_basis']} | {tag} |")
        lines.append("")
        lines.append("> IV 係**市場點樣定價風險**嘅描述，唔係方向訊號。Skew「退化口径」= 未分 call/put，"
                     "只比較低/高行使價側。")
    for w in (iv or {}).get("warnings", []):
        lines += ["", f"> ⚠️ {w}"]
    part = res.get("participant") or {}
    if part.get("status") == "ok":
        lines += ["", "**恒指期貨 Top 10 參與者持倉（HKEX 每週披露，真未平仓張數）**", ""]
        if part.get("weeks"):
            lines.append(f"> 週期：{' ／ '.join(part['weeks'])}｜已累積 {part.get('n_weeks_stored', 0)} 個週期")
        for key, cn in (("long_oi", "長倉"), ("short_oi", "短倉")):
            t = (part.get("tables") or {}).get(key)
            if not t:
                continue
            tot = t["total"]
            lines.append(f"> {cn}合計 {tot[0]:,} → {tot[1]:,} 張（{(tot[1] - tot[0]) / max(1, tot[0]) * 100:+.1f}%）"
                         f"｜佔市場 OI {t['pct_of_market'][0]}% → {t['pct_of_market'][1]}%")
        sc = part.get("spread_change") or {}
        if sc:
            lines += ["", "| 參與者 | 長倉變化 | 短倉變化 | 長−短（方向性讀法） |", "|---|---|---|---|"]
            L = (part["tables"].get("long_oi") or {}).get("moves") or {}
            Sh = (part["tables"].get("short_oi") or {}).get("moves") or {}
            for p, v in list(sc.items())[:6]:
                lines.append(f"| {p} | {L.get(p, {}).get('delta_pp', 0):+.2f}pp "
                             f"| {Sh.get(p, {}).get('delta_pp', 0):+.2f}pp | {v:+.2f}pp |")
            lines += ["", "> ⚠️ 三個硬限制：參與者**匿名**（唔係券商名）、**每週**、只**恒指期貨**（冇期權行權價維度）。"
                      "長倉同短倉**同時**擴大＝倉位規模擴大（做市／對沖性質），唔係方向性睇多；"
                      "要睇方向只可以用「長−短」呢一欄，而且佢係描述唔係預測。"]
    if res.get("status") == "missing":
        lines += [f"> {res.get('note', '數據缺失')}", "",
                  "> ⚠️ HKEX 免費檔**冇 per-strike 未平仓量**；要行使價層級持倉只能付费或用券商 API。"
                  "唔會用 IV 或成交量冒充持倉。"]
    return "\n".join(lines)


def digest(res: Optional[dict]) -> str:
    if not res or res.get("status") == "missing":
        return f"**{TITLE}：** 數據缺失（HKEX 期權檔未累積）。"
    bits = []
    iv = res.get("iv") or {}
    for u, rec in (iv.get("by_underlying") or {}).items():
        ser = rec.get("series") or []
        if ser and ser[-1].get("atm"):
            tag = "（口径可疑）" if ser[-1].get("suspect") else ""
            bits.append(f"{NAME_CN.get(u, u)} ATM IV {ser[-1]['atm']}%{tag}")
    part = res.get("participant") or {}
    if part.get("status") == "ok":
        sc = (part.get("spread_change") or {})
        top = list(sc.items())[0] if sc else None
        if top:
            bits.append(f"參與者持倉：{top[0]} 長−短 {top[1]:+.2f}pp")
    return f"**{TITLE}：** " + "；".join(bits) if bits else f"**{TITLE}：** 已取檔，但可算指標不足。"


def appendix(res: Optional[dict]) -> str:
    if not res:
        return ""
    lines = [f"### 附錄：{TITLE} 口径與限制", ""]
    if res.get("iv_dates"):
        lines.append(f"- 期權檔日期：{res['iv_dates'][0]} → {res['iv_dates'][-1]}"
                     f"（{len(res['iv_dates'])} 日）。HKEX RP006 起點約 2023 年末"
                     "（實測 2024-01-02 有、2023-10-03 404）→ 回測可用約 2 年。")
    part = res.get("participant") or {}
    if part.get("status") == "ok":
        lines.append(f"- 參與者持倉：已累積 {part.get('n_weeks_stored', 0)} 個週期。"
                     "頁面只渲染最新兩週 → 要每週向前累積，唔係歷史庫。")
    lines += ["- 數據源：HKEX 官方免費檔（RP006 Series Prices Raw Data File）"
              "＋ HKEX 官網「Market Share Data on HSI Futures」。",
              "- RP006 欄位含**結算價＋隱含波動率**，**冇未平仓量**；"
              "call/put 分類係內在價值擬合推導（官方 File Format 規格未攞到），推唔到嘅系列唔入 skew。",
              "- 期權乘數與期貨乘數未計：恒指期貨 1 點 = 50 港元、小恒指 10 港元；"
              "未計手續費、滑點、按金。"]
    for w in ((res.get("iv") or {}).get("warnings") or []):
        lines.append(f"- ⚠️ {w}")
    return "\n".join(lines)
