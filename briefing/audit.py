# -*- coding: utf-8 -*-
"""v5.33：數字對賬閘（用戶 2026-12-24 追加要求）。

問題：12-24 線上簡報寫「升 1.5% 掃 410 張熊證（13.1%）」，而當日程式表係
548 張／6.3%（全邊 8,723 張）。410 同 13.1% 喺任何數據源都搵唔到——模型自己作。
之前只靠 prompt 叫佢「唔准復述程式表」，冇任何機器檢查。

做法（兩池，唔用「整份 data」做後備）：
- **通用池**＝真正餵給模型嘅 **slim digest**（`build_slim_user_prompt`）＋程式表＋牛熊分析
  ＋簡報一定會引用的子樹（derived／futures／沽空／南向／CCASS 差分／ADR／OI 日線等）。
  實測約 2,000 個值；曾經用完整 `build_user_prompt` 做池，池漲到 1.2 萬個數，
  容差 1% 之下「777 點」撞到「775 點」，閘直接失效——所以唔可以納入。
- **張數池**＝牛熊／期權持倉／期貨 OI 的張數。`410 張` 喺 ADR、CCASS 等子樹可能撞到
  同一個整數，但語意完全無關（12-24 事故正正係咁），所以「張」只對張數池。
- 兩池都搵唔到，而且唔屬排除類（<=10 細整數、年份、股票代碼、固定階梯 0.5/1/1.5/2/3%）
  → 判為**疑似自編**，寫入 `validation["number_audit"]`，正文頭部出警示（見 render.py）。

唔改正文：數字可能是模型自己算嘅合理推論（例如「相差 555 點」），硬刪會斷句；
但讀者要知邊幾個數查唔到來源。
"""
from __future__ import annotations

import bisect
import re

_NUM_UNIT_RE = re.compile(
    r"(?<![\dA-Za-z.])(-?\d[\d,]*(?:\.\d+)?)\s*(點|點子|張|%|厘|億元|億|百萬股|萬股|股|bps|bp|倍)?")
_UNITS_PTS = ("點", "點子")
_UNITS_LOTS = ("張", "股", "百萬股", "萬股")
# 固定階梯／口徑常數：牛熊掃蕩 0.5/1/1.5/2/3%、分位 20/50/80 等，唔算自編
_LADDER = {0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 10.0, 20.0, 50.0, 80.0, 100.0}


def _nums_of(obj, out: set, depth: int = 0) -> None:
    """遞歸抽所有數值（含字串內數字），取絕對值，保留 4 位小數。"""
    if depth > 14:
        return
    if isinstance(obj, dict):
        for v in obj.values():
            _nums_of(v, out, depth + 1)
    elif isinstance(obj, (list, tuple)):
        for v in obj:
            _nums_of(v, out, depth + 1)
    elif isinstance(obj, bool) or obj is None:
        return
    elif isinstance(obj, (int, float)):
        out.add(round(abs(float(obj)), 4))
    elif isinstance(obj, str):
        for s in re.findall(r"-?\d[\d,]*(?:\.\d+)?", obj):
            try:
                out.add(round(abs(float(s.replace(",", ""))), 4))
            except ValueError:
                pass


def _hit(v: float, pool: list[float], tol: float) -> bool:
    if not pool:
        return False
    i = bisect.bisect_left(pool, v)
    for j in (i - 2, i - 1, i, i + 1, i + 2):
        if 0 <= j < len(pool) and abs(pool[j] - v) <= tol:
            return True
    return False


def _codes() -> set[str]:
    from . import config
    out: set[str] = set()
    for src in (getattr(config, "HK_CORE", {}), getattr(config, "ADR_MAP", {})):
        for k in (src or {}):
            out.add(str(k).split(".")[0].zfill(5))
            out.add(str(k).split(".")[0])
    out.update(str(c) for c in (getattr(config, "CCASS_WATCH", []) or []))
    return out


_FENCE_RE = re.compile(r"^```.*?^```\s*$", re.S | re.M)


def strip_tables(md: str) -> str:
    """審計前剔除表格／程式塊／圍欄：只審**散文**（表內數字係程式自己寫，唔關模型事）。"""
    s = _FENCE_RE.sub("\n", md or "")
    out = []
    for ln in s.split("\n"):
        t = ln.strip()
        if t.startswith("|") or t.startswith("<!--") or t.startswith(">"):
            continue
        out.append(ln)
    return "\n".join(out)


def _prompt_nums(data: dict) -> set[float]:
    """模型實際見過嘅數字：**精簡 digest**（slim prompt）＋程式表＋牛熊分析。

    唔用完整 build_user_prompt：佢幾乎含整份 data（實測 1.2 萬個數），一納入就乜都命中，
    閘等於冇。slim digest 係真正餵給模型嘅壓縮版，個數少一個量級，仍然覆蓋佢應該引用嘅數。
    """
    from . import prompt as _p, render
    s: set[float] = set()
    try:
        _nums_of(_p.build_slim_user_prompt(data) or "", s)
    except Exception:  # noqa: BLE001
        pass
    try:
        for tbl in (render.build_tables(data) or {}).values():
            _nums_of(tbl, s)
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import cbbc
        _nums_of(cbbc.analysis(data) or "", s)
    except Exception:  # noqa: BLE001
        pass
    # 簡報一定會引用、但 slim digest 只寫摘要嘅子樹（derived 統計／期貨 OI／沽空／南向／CCASS 差分）
    for key in ("derived", "futures", "shorting", "southbound", "ccass_diff",
                "options_pos", "adr", "cbbc_street", "li_etf",
                "futures_oi_daily", "flow"):
        if isinstance(data, dict) and key in data:
            _nums_of(data.get(key), s)
    # 關鍵 scalar（prompt 可能用簡寫／表格冇）
    for path in (("futures", "hsi_cash", "last"), ("futures", "futures", "last"),
                 ("futures", "futures", "pct"), ("adr", "usdhkd", "last")):
        cur = data
        for p in path:
            cur = (cur or {}).get(p) if isinstance(cur, dict) else None
        if isinstance(cur, (int, float)) and not isinstance(cur, bool):
            s.add(round(abs(float(cur)), 4))
    return s


def pools(data: dict) -> tuple[list[float], list[float]]:
    """回 (通用池, 張數池)。張數單獨一池：410 呢類整數喺別的子樹（ADR／CCASS）可能撞到，
    但「410 張」係牛熊證張數，只應該對得住牛熊／期權持倉嘅張數。"""
    from . import render
    tables = {}
    try:
        tables = render.build_tables(data) or {}
    except Exception:  # noqa: BLE001
        tables = {}
    lot: set[float] = set()
    try:
        from . import cbbc, optionspos
        _nums_of(cbbc.analysis(data) or "", lot)
        _nums_of((data or {}).get("options_pos"), lot)
        _nums_of((data or {}).get("futures_oi_daily"), lot)
        _nums_of(optionspos.digest_short((data or {}).get("options_pos"),
                                         ((data or {}).get("futures") or {}).get("oi")) or "", lot)
    except Exception:  # noqa: BLE001
        pass
    for k in ("期權", "牛熊"):
        if tables.get(k):
            _nums_of(tables[k], lot)
    return sorted(_prompt_nums(data)), sorted(lot)


def audit(content: str, data: dict, max_report: int = 8) -> list[dict]:
    """檢查正文數字，結果寫入 data["validation"]["number_audit"]；回傳清單。"""
    pool, lot_pool = pools(data)
    codes = _codes()
    prose = strip_tables(content)
    bad: list[dict] = []
    for m in _NUM_UNIT_RE.finditer(prose):
        raw, unit = m.group(1), (m.group(2) or "")
        try:
            v = abs(float(raw.replace(",", "")))
        except ValueError:
            continue
        if v == 0:
            continue
        has_comma = "," in raw
        is_int = "." not in raw and not has_comma
        # 排除：細整數（4 升／1 跌／2 平）、年份、股票代碼、固定階梯
        if is_int and v <= 10:
            continue
        if 1900 <= v <= 2100 and is_int:
            continue
        if is_int and 1000 <= v <= 99999 and not raw.startswith("0"):
            continue                     # 無千分位嘅 4-5 位整數：多數係股票代碼
        if raw.startswith("0") and len(raw) >= 4 and is_int:
            continue                     # 00981 呢類有前導 0 → 一定係代碼
        if raw in codes or raw.zfill(5) in codes or raw.zfill(4) in codes:
            continue
        if unit == "%" and v in _LADDER:
            continue
        tol = max(1.0, 0.005 * v) if (unit in ("張",) or unit in _UNITS_PTS) else max(0.05, 0.003 * v)
        cand = lot_pool if unit == "張" and lot_pool else pool
        if _hit(v, cand, tol):
            continue
        ctx = (prose[max(0, m.start() - 26): m.end() + 26] or "").replace("\n", " ")
        bad.append({"v": v, "raw": raw, "unit": unit, "ctx": ctx.strip()})
        if len(bad) >= 40:
            break
    val = (data.setdefault("validation", {}) if isinstance(data, dict) else None)
    if val is not None:
        if bad:
            val["number_audit"] = bad[:max_report]
        else:
            val.pop("number_audit", None)
    return bad


def header_warning(data: dict) -> str:
    """給 render 用：頭部警示（冇問題回空字串）。"""
    bad = ((data.get("validation") or {}).get("number_audit") or []) if isinstance(data, dict) else []
    if not bad:
        return ""
    items = "；".join(f"`{b['raw']}{b['unit']}`" for b in bad[:5])
    return (f"> ⚠️ **數字對賬**：正文有 {len(bad)} 個數字喺當日程式表／數據都搵唔到來源"
            f"（{items}）→ 可能係模型推算或自編，判斷請以程式表為準。\n")
