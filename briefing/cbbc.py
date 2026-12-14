# -*- coding: utf-8 -*-
"""v5.30（2026-12-14 口徑修正）：牛熊證街貨「累計掃蕩表」＋日內吸收行。

相對 v5.29 修正四處：
1) 分母：v5.29 用「前 10 條 band 合計」當全邊總量（牛 4,381／熊 3,135），
   真值係 furtherData.sumBull[0]／sumBear[0]（5,374.5／8,541.1）。
   分箱只覆蓋 37%–81%，令「1.5% 內佔比」被放大 2–3 倍
   （410/3,135 = 13.1%，真值 410/8,541 = 4.8%，精確 358/8,541 = 4.2%）。
2) 現貨價：v5.29 表格用 hsi_cash.last（22,227），文字點數距離卻用 22,178。
   本版 spot 只取一次，百分比與點數全部同源，並在表頭印出 spot 本值。
3) 表體：改「累計掃蕩表」——0.5/1/1.5/2/3% × 約幾點 × 觸發位 × 兩邊累計張數。
   累計＝該側所有收回價在門檻以內的張數合計（單調遞增，前後行相減＝該段新增）。
4) 結論：分行寫「近場／第二圈／全邊」，各自標明用邊把尺，
   唔再把「上近而薄、下遠而厚」壓成一句「上方料厚得多」再另句講「下行殺牛風險較大」。

數據優先序：
A. data["cbbc_street"]["ladder"] = {"bull":[[收回價, 張數],…], "bear":[…]}
   精確收回價（港交所 CBBC 月包，已按換股比率歸一、已剔除當日日內被收回者）。
   由 briefing/cbbc_ladder.py 產生，main.py 採集後自動注入。
B. 冇 ladder 就用恒生 cbbcBandChart（每邊最多 10 條、100 點一格），
   門檻落在格中間按寬度線性攤分；輸出會標「分箱攤分」並提示覆蓋率。

輸出三種：
- analysis(data)                → md 段（簡報模組 9／HTML）
- analysis(data, as_txt=True)   → 純文字（舊版相容）
- analysis(data, as_txt=True, md_table=True)
                                → 純文字＋圍欄內對齊 md 表（Discord 用：
                                  Discord 唔渲染表格語法，但 code block 用等寬字，
                                  欄位用 East-Asian 寬度補齊，貼落去仍然整齊）

自檢：分母／單調性／佔比合計／最近收回價是否在現價正確一側／現貨存在；
任何一條不過，輸出尾自動附「口徑自檢」警告，唔會靜靜出錯數。
"""
from __future__ import annotations

import unicodedata
from typing import Optional

STEPS = (0.5, 1.0, 1.5, 2.0, 3.0)
BAND_W = 100.0
HEADERS = ("幅度", "約點數", "向下掃到", "向上掃到", "累計掃牛證", "累計掃熊證")


# ---------------------------------------------------------------- 計算
def _cum(sel: list, threshold: float, below: bool, w: float) -> float:
    """累計被掃張數：整段在門檻內全計，跨界那一格按寬度比例攤分。"""
    s = 0.0
    for fr, q in sel:
        lo = float(fr)
        hi = lo + w
        if below:      # 牛證：價格跌到 threshold，收回價 ≥ threshold 的整段被掃
            if lo >= threshold:
                s += q
            elif hi > threshold and w > 0:
                s += q * (hi - threshold) / w
        else:          # 熊證：價格升至 threshold，收回價 ≤ threshold 的整段被掃
            if hi <= threshold:
                s += q
            elif lo < threshold and w > 0:
                s += q * (threshold - lo) / w
    return s


def _side(pairs: list, spot: float, below: bool, tot_side: float, w: float) -> dict:
    """below=True＝牛證側（收回價在現價下方）；False＝熊證側（上方）。"""
    if not pairs or not spot:
        return {}
    clean = [(float(fr), float(q or 0)) for fr, q in pairs if fr is not None]
    sel = [(fr, q) for fr, q in clean
           if ((fr + w <= spot) if below else (fr >= spot))]
    if not sel:
        return {"tot": tot_side, "curve": {}, "near": None, "dist": None,
                "n_near": 0, "covered": 0.0, "w": w}
    near = max(sel, key=lambda x: x[0]) if below else min(sel, key=lambda x: x[0])
    dist = ((spot - near[0]) if below else (near[0] - spot)) / spot * 100
    curve = {}
    for st in STEPS:
        t = spot * (1 - st / 100) if below else spot * (1 + st / 100)
        curve[st] = _cum(sel, t, below, w)
    return {"tot": tot_side, "curve": curve, "near": near, "dist": dist,
            "n_near": near[1], "covered": sum(q for _, q in clean), "w": w}


def _fmt_pct(v: float, tot: float) -> str:
    return f"{v / tot * 100:.1f}%" if tot else "-"


def _pos_text(near: tuple, w: float) -> str:
    lo = near[0]
    return f"{lo:,.0f}" if w <= 0 else f"{lo:,.0f}–{lo + w - 1:,.0f}"


# ---------------------------------------------------------------- 表格
def _rows(sb: dict, sa: dict, spot: float) -> list:
    rows = []
    for st in STEPS:
        b, a = sb["curve"][st], sa["curve"][st]
        rows.append((f"{st:.1f}%", f"{spot * st / 100:.0f} 點",
                     f"{spot * (1 - st / 100):,.0f}", f"{spot * (1 + st / 100):,.0f}",
                     f"{b:,.0f}（{_fmt_pct(b, sb['tot'])}）",
                     f"{a:,.0f}（{_fmt_pct(a, sa['tot'])}）"))
    return rows


def _w(s: str) -> int:
    """顯示寬度：中日韓全形算 2 格。"""
    return sum(2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1 for ch in s)


def _pad(s: str, width: int, right: bool = False) -> str:
    gap = max(0, width - _w(s))
    return (" " * gap + s) if right else (s + " " * gap)


def _md_table(rows: list) -> str:
    cols = list(zip(*([HEADERS] + rows))) if rows else [HEADERS]
    widths = [max(_w(str(c)) for c in col) for col in cols]
    out = ["| " + " | ".join(_pad(h, w) for h, w in zip(HEADERS, widths)) + " |",
           "|" + "|".join("-" * (w + 2) for w in widths) + "|"]
    for r in rows:
        out.append("| " + " | ".join(_pad(c, w, right=(i > 0))
                                     for i, (c, w) in enumerate(zip(r, widths))) + " |")
    return "\n".join(out)


# ---------------------------------------------------------------- 文字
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


def _readings(sb: dict, sa: dict) -> list:
    out = []
    if not sb.get("curve") or not sa.get("curve"):
        return out
    d15b, d15a = sb["curve"][1.5], sa["curve"][1.5]
    if d15a > d15b:
        lead = (f"上方 {d15a:,.0f} 張（{_fmt_pct(d15a, sa['tot'])}）／"
                f"下方 {d15b:,.0f} 張（{_fmt_pct(d15b, sb['tot'])}），"
                f"最近一道係 {_pos_text(sa['near'], sa['w'])}"
                f"（距 {sa['dist']:.2f}%，該檔 {sa['n_near']:,.0f} 張）")
        head = "日內先受考驗的是上方"
    elif d15b > d15a:
        lead = (f"下方 {d15b:,.0f} 張（{_fmt_pct(d15b, sb['tot'])}）／"
                f"上方 {d15a:,.0f} 張（{_fmt_pct(d15a, sa['tot'])}），"
                f"最近一道係 {_pos_text(sb['near'], sb['w'])}"
                f"（距 {sb['dist']:.2f}%，該檔 {sb['n_near']:,.0f} 張）")
        head = "日內先受考驗的是下方"
    else:
        lead, head = f"上下各 {d15a:,.0f} 張，兩邊都薄", "近場兩邊均衡"
    out.append(f"近場 0–1.5%：{lead} → {head}。")

    i2b = sb["curve"][2.0] - d15b
    i2a = sa["curve"][2.0] - d15a
    side2 = "下方" if i2b > i2a else "上方"
    out.append(f"第二圈 1.5–2%：下方 +{i2b:,.0f} 張（累計 {sb['curve'][2.0]:,.0f}，"
               f"{_fmt_pct(sb['curve'][2.0], sb['tot'])}）／上方 +{i2a:,.0f} 張"
               f"（累計 {sa['curve'][2.0]:,.0f}，{_fmt_pct(sa['curve'][2.0], sa['tot'])}）"
               f" → 再走一段才掃到厚料，{side2}反超。")

    t = sb["tot"] + sa["tot"]
    out.append(f"全邊存量：牛 {sb['tot']:,.0f} 張（{_fmt_pct(sb['tot'], t)}）／"
               f"熊 {sa['tot']:,.0f} 張（{_fmt_pct(sa['tot'], t)}）；"
               f"3% 內可用彈藥 下 {sb['curve'][3.0]:,.0f}／上 {sa['curve'][3.0]:,.0f}。")
    return out


def _checks(mode: str, sb: dict, sa: dict, spot: float) -> list:
    warn = []
    if not spot:
        warn.append("缺現貨價，距離全部無意義")
    for name, side, bull in (("牛", sb, True), ("熊", sa, False)):
        tot, cov = side.get("tot") or 0, side.get("covered") or 0
        if mode == "band" and tot and cov / tot < 0.5:
            warn.append(f"{name}證分箱只覆蓋 {cov / tot * 100:.0f}% 全邊，"
                        f"佔比會偏高（band 每邊最多 10 條）")
        cur = side.get("curve") or {}
        if cur and any(cur[a] > cur[b] + 0.01 for a, b in zip(STEPS, STEPS[1:])):
            warn.append(f"{name}證累計曲線非單調，累計邏輯有 bug")
        if side.get("near"):
            fr = side["near"][0]
            if bull and fr >= spot:
                warn.append("牛證最近收回價高於現貨（死證未剔除）")
            if (not bull) and fr <= spot:
                warn.append("熊證最近收回價低於現貨（死證未剔除）")
    if sb.get("tot") and sa.get("tot"):
        r = sb["tot"] / (sb["tot"] + sa["tot"]) * 100
        if not (0 < r < 100):
            warn.append("牛熊佔比合計異常")
    return warn


# ---------------------------------------------------------------- 入口
def _prepare(data: dict) -> Optional[dict]:
    c = data.get("cbbc_street") or {}
    ladder = c.get("ladder") or {}
    has_ladder = bool(ladder.get("bull") or ladder.get("bear"))
    # v5.30.1：有 ladder 就唔理 status（恒生 band 源可能整站失效，ladder 已由 main 補上）
    if not has_ladder and c.get("status") not in ("ok", "partial", "stale"):
        return None
    spot = ((data.get("futures") or {}).get("hsi_cash") or {}).get("last")
    if not spot:
        return None

    if has_ladder:
        mode, w = "ladder", 0.0
        bulls, bears = ladder.get("bull") or [], ladder.get("bear") or []
    else:
        mode, w = "band", BAND_W
        bulls, bears = c.get("bull") or [], c.get("bear") or []
    if not bulls or not bears:
        return None

    # 全邊總量：ladder 模式用逐檔合計；band 模式用 sumBull/sumBear（history 最後一項），
    # 唔可以再用「前 10 條 band 合計」（v5.29 的錯）。
    if mode == "ladder":
        tb = sum(float(q or 0) for _, q in bulls)
        tr = sum(float(q or 0) for _, q in bears)
    else:
        hist = c.get("history") or {}
        tb = (hist.get("bull") or [None])[-1] or sum(float(q or 0) for _, q in bulls)
        tr = (hist.get("bear") or [None])[-1] or sum(float(q or 0) for _, q in bears)

    sb = _side(bulls, spot, True, float(tb), w)
    sa = _side(bears, spot, False, float(tr), w)
    if not sb or not sa:
        return None
    return {"spot": spot, "mode": mode, "sb": sb, "sa": sa,
            "date": c.get("date") or "",
            "readings": _readings(sb, sa),
            "warn": _checks(mode, sb, sa, spot)}


def analysis(data: dict, as_txt: bool = False, md_table: bool = False) -> str:
    """回傳分析文本；數據唔夠回空字串。

    as_txt=False                 → 簡報用 md 段
    as_txt=True                  → 純文字（舊版相容）
    as_txt=True, md_table=True   → 純文字＋圍欄對齊 md 表（Discord）
    """
    p = _prepare(data)
    if not p:
        return ""
    spot, sb, sa, warn = p["spot"], p["sb"], p["sa"], p["warn"]
    total = sb["tot"] + sa["tot"]
    src = "精確收回價" if p["mode"] == "ladder" else "恒生 100 點分箱（跨格按寬度攤分，±7%）"
    rows = _rows(sb, sa, spot)
    absorb = _absorption_line(data)

    if as_txt:
        lines = [f"牛熊證街貨（{p['date']}）：現貨 {spot:,.0f}｜全邊 牛 {sb['tot']:,.0f}"
                 f"（{_fmt_pct(sb['tot'], total)}）／熊 {sa['tot']:,.0f}"
                 f"（{_fmt_pct(sa['tot'], total)}）"]
        if md_table:
            lines += ["```", _md_table(rows), "```"]
        else:
            for st in STEPS:
                lines.append(
                    f"{st:.1f}%（約 {spot * st / 100:.0f} 點）：跌至 {spot * (1 - st / 100):,.0f} 掃牛 "
                    f"{sb['curve'][st]:,.0f}（{_fmt_pct(sb['curve'][st], sb['tot'])}）｜"
                    f"升至 {spot * (1 + st / 100):,.0f} 掃熊 "
                    f"{sa['curve'][st]:,.0f}（{_fmt_pct(sa['curve'][st], sa['tot'])}）")
        lines += p["readings"]
        if absorb:
            lines.append(absorb)
        if warn:
            lines.append("口徑自檢：" + "；".join(warn))
        return "\n".join(lines)

    md = ["### 牛熊證街貨結構（累計掃蕩表）", "",
          f"現貨 {spot:,.0f}（{p['date']} 收市）｜全邊：牛 {sb['tot']:,.0f} 張"
          f"（{_fmt_pct(sb['tot'], total)}）／熊 {sa['tot']:,.0f} 張"
          f"（{_fmt_pct(sa['tot'], total)}）｜口徑：{src}", "",
          _md_table(rows)]
    md += [""] + [f"- {r}" for r in p["readings"]]
    if absorb:
        md += ["", f"> {absorb}"]
    if warn:
        md += ["", "> 口徑自檢：" + "；".join(warn)]
    return "\n".join(md)


if __name__ == "__main__":
    import json
    import sys

    with open(sys.argv[1], encoding="utf-8") as fh:
        _d = json.load(fh)
    print(analysis(_d, as_txt=(len(sys.argv) > 2 and sys.argv[2] == "txt")))