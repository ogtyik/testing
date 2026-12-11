# -*- coding: utf-8 -*-
"""v5.26（用戶 2026-12-11）：牛熊證街貨分析表＋日內吸收行。

表格格式＝用戶截圖（牛證下方／熊證上方 × 最近收回價／距離／該檔張數／1% 內／1.5% 內／全遊張數）；
bullet＝掃蕩成本（1.5% 跌／升掃幾多張、邊側「料」厚）＋讀法（最近檔密度 vs 深檔有量嗰檔）；
吸收行＝收盤位置 (close−low)/(high−low) ＋ 殺倉日解讀（用戶日內吸收檢驗報告：
殺牛日收盤位置預期較高、殺熊日較低，雙匹配 p=0.006／0.015；**只值當天、唔延續隔夜**）。

口徑標注：band 數據＝恒生 cbbcBandChart（fr＝收回價、d1＝最新一日街貨張數）；
「1%／1.5% 內」＝收回價跌入／升入現價 ±X% 區間嘅 band 張數合計（proxy 口徑，
同用戶截圖嘅切割略有差異——佢嘅掃蕩數係另一種 cut，此處標明 proxy）。
"""
from __future__ import annotations

from typing import Any, Optional


def _side_stats(bands: list, spot: float, below: bool) -> dict:
    """below=True＝牛證側（收回價喺現價下方）；False＝熊證側（上方）。"""
    if not bands or not spot:
        return {}
    if below:
        sel = [b for b in bands if (b[0] or 0) <= spot]
        near = max(sel, key=lambda b: b[0]) if sel else None
        dist = (spot - near[0]) / spot * 100 if near else None
        in1 = [b for b in sel if b[0] >= spot * 0.99]
        in15 = [b for b in sel if b[0] >= spot * 0.985]
    else:
        sel = [b for b in bands if (b[0] or 0) >= spot]
        near = min(sel, key=lambda b: b[0]) if sel else None
        dist = (near[0] - spot) / spot * 100 if near else None
        in1 = [b for b in sel if b[0] <= spot * 1.01]
        in15 = [b for b in sel if b[0] <= spot * 1.015]
    tot = sum(b[1] or 0 for b in bands)
    return {"near": near, "dist": dist,
            "n_near": (near[1] or 0) if near else 0,
            "s1": sum(b[1] or 0 for b in in1),
            "s15": sum(b[1] or 0 for b in in15),
            "tot": tot, "in15": in15}


def _absorption_line(data: dict) -> str:
    hs = ((data.get("hsi_history") or {}).get("HSI")) or []
    if not hs:
        return ""
    last = hs[-1] or {}
    hi, lo, cl = last.get("high"), last.get("low"), last.get("close")
    if not hi or not lo or not cl or hi == lo:
        return ""
    pos = (cl - lo) / (hi - lo)
    kill = ((data.get("flow") or {}).get("market") or {}).get("kill")
    base = (f"日內吸收：今日收盤位置 {pos:.2f}"
            f"（收 {cl:,.0f}／高 {hi:,.0f}／低 {lo:,.0f}）")
    if kill:
        if kill.get("type") == "殺牛":
            return (base + f"＋今日係{kill['type']}日 → 收盤位置預期較高（牛側被接住）；"
                    "雙匹配 p=0.006；只值當天、唔延續隔夜（次日跳空≈0）")
        return (base + f"＋今日係{kill['type']}日 → 收盤位置預期較低（熊側被壓住）；"
                "雙匹配 p=0.015；只值當天、唔延續隔夜（次日跳空≈0）")
    return base + "；今日冇殺倉事件——吸收檢驗只喺殺倉日有意義"


def _bullets(sb: dict, sa: dict) -> list:
    out = []
    if sb.get("tot") and sa.get("tot"):
        pb = sb["s15"] / sb["tot"] * 100
        pa = sa["s15"] / sa["tot"] * 100
        side = "下方" if sb["s15"] >= sa["s15"] else "上方"
        out.append(f"掃蕩成本（proxy）：跌 1.5% 掃 {sb['s15']:,.0f} 張牛證（{pb:.1f}%）、"
                   f"升 1.5% 掃 {sa['s15']:,.0f} 張熊證（{pa:.1f}%）→ {side}「料」厚得多。")
    dens_b = (sb["n_near"] / sb["tot"]) if sb.get("tot") else 0
    dens_a = (sa["n_near"] / sa["tot"]) if sa.get("tot") else 0
    deep_b = max(sb.get("in15") or [], key=lambda b: b[1] or 0, default=None)
    deep_a = max(sa.get("in15") or [], key=lambda b: b[1] or 0, default=None)
    frag = []
    if deep_b:
        frag.append(f"牛 deepest {deep_b[0]:,.0f}（{deep_b[1]:,.0f} 張）")
    if deep_a:
        frag.append(f"熊 deepest {deep_a[0]:,.0f}（{deep_a[1]:,.0f} 張）")
    out.append("讀法：最近檔密度" + ("牛較密" if dens_b >= dens_a else "熊較密") +
               ("；真正有量嘅檔：" + "、".join(frag) if frag else "") + "。")
    return out


def analysis(data: dict, as_txt: bool = False) -> str:
    """回傳分析文本（md 表格版或 Discord 純文字版）；數據唔夠回空字串。"""
    c = data.get("cbbc_street") or {}   # v5.26 核對：實際鍵係 cbbc_street.bull/bear（[收回價, 張數]）
    if c.get("status") not in ("ok", "partial", "stale"):
        return ""
    bulls = c.get("bull") or []
    bears = c.get("bear") or []
    spot = ((data.get("futures") or {}).get("hsi_cash") or {}).get("last")
    if not spot or (not bulls and not bears):
        return ""
    sb = _side_stats(bulls, spot, True)
    sa = _side_stats(bears, spot, False)
    if not sb and not sa:
        return ""
    bullets = _bullets(sb, sa)
    absorb = _absorption_line(data)
    if as_txt:
        lines = []
        if sb.get("near"):
            lines.append(f"牛證(下方)：收回 {sb['near'][0]:,.0f}｜距離 {sb['dist']:.2f}%｜"
                         f"該檔 {sb['n_near']:,.0f} 張｜1.5%內 {sb['s15']/sb['tot']*100:.1f}%"
                         f"（{sb['s15']:,.0f} 張）｜全遊 {sb['tot']:,.0f}")
        if sa.get("near"):
            lines.append(f"熊證(上方)：收回 {sa['near'][0]:,.0f}｜距離 {sa['dist']:.2f}%｜"
                         f"該檔 {sa['n_near']:,.0f} 張｜1.5%內 {sa['s15']/sa['tot']*100:.1f}%"
                         f"（{sa['s15']:,.0f} 張）｜全遊 {sa['tot']:,.0f}")
        lines += bullets
        if absorb:
            lines.append(absorb)
        return "\n".join(lines)
    md = ["### 牛熊證街貨結構（最近收回檔＋掃蕩成本）", "",
          "| | 最近收回價 | 距離 | 該檔張數 | 1% 內 | 1.5% 內 | 全遊張數 |",
          "|---|---|---|---|---|---|---|"]
    if sb.get("near"):
        md.append(f"| 牛證（下方） | {sb['near'][0]:,.0f} | {sb['dist']:.2f}% "
                  f"| {sb['n_near']:,.0f} | {sb['s1']/sb['tot']*100:.1f}%（{sb['s1']:,.0f} 張） "
                  f"| {sb['s15']/sb['tot']*100:.1f}%（{sb['s15']:,.0f} 張） | {sb['tot']:,.0f} |")
    if sa.get("near"):
        md.append(f"| 熊證（上方） | {sa['near'][0]:,.0f} | {sa['dist']:.2f}% "
                  f"| {sa['n_near']:,.0f} | {sa['s1']/sa['tot']*100:.1f}%（{sa['s1']:,.0f} 張） "
                  f"| {sa['s15']/sa['tot']*100:.1f}%（{sa['s15']:,.0f} 張） | {sa['tot']:,.0f} |")
    md += [""] + [f"- {b}" for b in bullets]
    if absorb:
        md += ["", f"> {absorb}"]
    return "\n".join(md)