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


def _tol(v: float, unit: str) -> float:
    """容差按單位分（v5.34 收緊）。

    12-24 线上第二宗事故：正文寫「夜期收報 21,850、跌 120 點、貼水 35 點」，
    而程式表係 22,772.40／+0.67%／基差 +74.99。舊容差對「點」用 0.5%（21,850 允許 ±109 點），
    一撞到池內 21,8xx 嘅檔位就放過——閘形同虛設。
    點位同點數係精確值，容差只留四捨五入空間；張數留 0.2%（8,723 張＝±17 張）。
    """
    if unit in _UNITS_PTS:
        return max(1.0, 0.0005 * v)
    if unit == "張":
        return max(1.0, 0.002 * v)
    return max(0.05, 0.003 * v)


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
        tol = _tol(v, unit)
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


_CLAIM_SKIP = ("OI", "2Y", "VHSI", "未平倉", "per-strike")


def _cn_num(s: str) -> int:
    """「五」→5、「12」→12；認唔到回 0。"""
    s = (s or "").strip()
    if s.isdigit():
        return int(s)
    tab = {"一": 1, "二": 2, "兩": 2, "三": 3, "四": 4, "五": 5, "六": 6, "七": 7, "八": 8, "九": 9, "十": 10}
    if s == "十":
        return 10
    if len(s) == 1:
        return tab.get(s, 0)
    if len(s) == 2 and s[0] == "十":
        return 10 + tab.get(s[1], 0)
    return 0


def _sections_of(md: str) -> list[tuple[str, str]]:
    """按 `## ` 切（標題, 段內文字），保留程式塊（用嚟判斷該節有冇表）。"""
    out: list[tuple[str, str]] = []
    title, buf = "", []
    for ln in (md or "").split("\n"):
        if ln.startswith("## "):
            if title or buf:
                out.append((title, "\n".join(buf)))
            title, buf = ln[3:].strip(), []
        else:
            buf.append(ln)
    if title or buf:
        out.append((title, "\n".join(buf)))
    return out


def claims(content: str, data: dict) -> list[str]:
    """v5.34：文字層對賬（唔止數字）——三類「講法同程式數據相反」嘅情況。

    12-24 线上第二宗事故（v5.33 已出街仍然中招）：
    1. 牛熊段**明明有完整累計掃蕩表**，正文寫「數據暫缺，無法評估」；
       期權段有「參與者持倉合計」表，正文寫「數據暫缺具體大戶持倉變動細節」；
    2. 夜期段程式表 22,772.40（+0.67%）、基差 **+74.99（升水）**，正文寫「收報 21,850、跌 120 點、貼水 35 點」；
    3. 南向表 5 日有 2 日淨流入，正文寫「連續五日淨流出」。
    """
    issues: list[str] = []
    if not isinstance(data, dict):
        return issues
    secs = _sections_of(content)
    for title, body in secs:
        prose = strip_tables(body)
        has_table = ("PROGRAM-BLOCK-BEGIN" in body
                     or sum(1 for ln in body.split("\n") if ln.strip().startswith("|")) >= 3)
        if not has_table:
            continue
        for m in re.finditer(r"[^\n。；;]{0,18}(數據暫缺|數據缺失|無法評估|未取到|無數據)[^\n。；;]{0,18}", prose):
            seg = m.group(0)
            if any(k in seg for k in _CLAIM_SKIP):
                continue
            # 只算「整節判死」：要麼同節主題詞一齊出現，要麼明講「無法評估」；
            # 個別標的缺資料（例如「拼多多數據暫缺」）唔算矛盾。
            topic = re.sub(r"^\d+\s*[.、]\s*", "", title)
            topic_kw = [w for w in ("牛熊", "街貨", "期權", "大戶", "美股", "夜期", "期指", "ADR", "南向", "CCASS", "持倉") if w in topic]
            if not (any(w in seg for w in topic_kw) or re.search(r"無法評估|無法判斷|無法分析|未能評估", seg)):
                continue
            issues.append(f"「{title}」有程式表，但正文寫「{seg.strip()}」")
            break

    # 夜期升貼水方向
    basis = ((data.get("futures") or {}).get("basis"))
    try:
        basis = float(basis)
    except (TypeError, ValueError):
        basis = None
    if basis is not None and abs(basis) >= 5:
        night = " ".join(b for t, b in secs if "夜期" in t or "期指" in t)
        pn = strip_tables(night)
        want, wrong = ("升水", "貼水") if basis > 0 else ("貼水", "升水")
        if wrong in pn and want not in pn:
            issues.append(f"夜期段正文寫「{wrong}」，但程式基差 {basis:+.2f} 點（{want}）")
        # 期指點位：正文自報「收報 X 點」而遠離程式最新價 → 明顯用舊值／記憶值
        fut = ((data.get("futures") or {}).get("futures") or {}).get("last")
        try:
            fut = float(fut)
        except (TypeError, ValueError):
            fut = None
        if fut:
            for m in re.finditer(r"(?:收報|報|報收|最新)\s*(\d[\d,]*(?:\.\d+)?)\s*點", pn):
                try:
                    v = float(m.group(1).replace(",", ""))
                except ValueError:
                    continue
                if v > 5000 and abs(v - fut) / fut > 0.003:
                    issues.append(f"夜期段正文寫期指「{m.group(0)}」，但程式最新 {fut:,.2f}（差 {v - fut:+,.0f} 點）")
                    break
        # 方向：程式 pct 同正文升跌講法相反
        pct = ((data.get("futures") or {}).get("futures") or {}).get("pct")
        try:
            pct = float(pct)
        except (TypeError, ValueError):
            pct = None
        if pct is not None and abs(pct) >= 0.3:
            if pct > 0 and re.search(r"(夜期|期指)[^。]{0,14}(下跌|跌|回落|走低)", pn):
                issues.append(f"夜期段正文寫「跌」，但程式期指 {pct:+.2f}%")
            elif pct < 0 and re.search(r"(夜期|期指)[^。]{0,14}(上升|升|上漲|走高)", pn):
                issues.append(f"夜期段正文寫「升」，但程式期指 {pct:+.2f}%")

    # 南向「連續 N 日淨流出／流入」
    hist = ((data.get("southbound") or {}).get("history") or [])
    latest = ((data.get("southbound") or {}).get("latest") or {})
    rows: dict[str, float] = {}
    for r in hist:
        if r.get("date") and r.get("total") is not None:
            rows[str(r["date"])] = float(r["total"])
    if latest.get("date") and latest.get("total") is not None:
        rows[str(latest["date"])] = float(latest["total"])
    seq = [rows[d] for d in sorted(rows)][-5:]
    if len(seq) >= 2:
        flow_txt = " ".join(b for t, b in secs if "資金" in t)
        m = re.search(r"連續\s*([一二三四五六七八九十\d]+)\s*日?[^\n。；;]{0,6}淨(流出|流入)", strip_tables(flow_txt))
        if m:
            n = _cn_num(m.group(1))
            want_neg = m.group(2) == "流出"
            if n and n > len(seq):
                issues.append(f"資金流段正文寫「{m.group(0)}」，但只有 {len(seq)} 個已結算交易日數據")
            elif n:
                seg = seq[-n:]
                ok = all((x < 0) if want_neg else (x > 0) for x in seg)
                if not ok:
                    up = sum(1 for x in seg if x > 0)
                    issues.append(f"資金流段正文寫「{m.group(0)}」，但最近 {n} 個已結算交易日係 "
                                  f"{up} 日流入 / {n - up} 日流出")
    val = (data.get("validation") or {})
    if isinstance(data.get("validation"), dict):
        if issues:
            val["claim_audit"] = issues[:5]
        else:
            val.pop("claim_audit", None)
    return issues


def header_warning(data: dict) -> str:
    """給 render 用：頭部警示（冇問題回空字串）。"""
    if not isinstance(data, dict):
        return ""
    vl = data.get("validation") or {}
    out = ""
    bad = vl.get("number_audit") or []
    if bad:
        items = "；".join(f"`{b['raw']}{b['unit']}`" for b in bad[:5])
        out += (f"> ⚠️ **數字對賬**：正文有 {len(bad)} 個數字喺當日程式表／數據都搵唔到來源"
                f"（{items}）→ 可能係模型推算或自編，判斷請以程式表為準。\n")
    cl = vl.get("claim_audit") or []
    if cl:
        out += (f"> ⚠️ **說法對賬**：正文有 {len(cl)} 處同程式數據相反或無依據"
                f"（{'；'.join(cl[:3])}）→ 以程式表／程式事實句為準。\n")
    return out
