# -*- coding: utf-8 -*-
"""v5.32：簡報結構規範化（程式強制，唔再靠模型自律）。

2026-12-24 線上事故（用戶回報 7 點）：
1. 模型自己改寫／新增模組（寫出「技術面與資金流向」「風險提示與觀察」），
   模組數同順序同 guide 完全對唔上，期權模組跌到第 6 位；
2. 補全續寫把**整份簡報**再寫一次，`# 港股盤前市場簡報` 出現兩次、
   1-7 模組同觀察清單全部重複；
3. 期權／CCASS／ADR 嘅名稱同代碼亂配（00941 寫成京東、02800 寫成恒生科技 ETF）。

做法：把模型輸出當「素材」，由本模組切成 section、按關鍵詞歸位到固定清單、
去重、重新編號、刪掉已取消嘅章節，最後校正「名稱（代碼）」配對。
模型再亂寫，出街結構都係固定嘅。
"""
from __future__ import annotations

import re

# ---------------------------------------------------------------- 固定結構
# (key, 標準標題, 歸位關鍵詞)；順序即出街順序。
# 用戶 2026-12-24：期權與大戶持倉搬去第一位；技術面與資金流向、今日重點觀察清單取消。
# 用戶 2026-12-24（同日第二輪）：牛熊證街貨分布分析搬去第一位（散戶最貼身的風險先講）。
ORDER: list[tuple[str, str, tuple[str, ...]]] = [
    ("cbbc", "牛熊證街貨分布分析", ("牛熊", "街貨")),
    ("opt", "期權與大戶持倉", ("期權", "大戶持倉")),
    ("us", "隔夜美股盤後分析", ("美股", "隔夜")),
    ("night", "夜期與期指", ("夜期", "期指", "期貨與基差", "基差")),
    ("adr", "港股 ADR 表現", ("ADR",)),
    ("macro", "宏觀利率與匯率", ("宏觀", "利率", "匯率")),
    ("flow", "資金流向與持倉結構", ("CCASS", "持倉結構", "持倉變動", "資金流")),
    ("risk", "風險提示", ("風險",)),
]

# 已取消／唔准出現嘅章節（標題命中即整段丟）
BANNED = ("技術面", "重點觀察", "觀察清單", "操作清單", "今日焦點", "開盤預測總結")

_SEC_RE = re.compile(r"^(#{1,4})\s*(\d+)\s*[.、]\s*(.+?)\s*$")
_HEAD_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
_H1_RE = re.compile(r"^#\s+\S")
_HR_RE = re.compile(r"^\s*(---|\*\*\*|___)\s*$")


def canon_titles() -> list[str]:
    return [t for _, t, _ in ORDER]


def _classify(title: str) -> str | None:
    t = title.replace(" ", "").lower()
    for kw in BANNED:
        if kw.replace(" ", "").lower() in t:
            return None
    best = None
    for key, _title, kws in ORDER:
        for kw in kws:
            if kw.replace(" ", "").lower() in t:
                # 命中即取（ORDER 已按優先級排：期權/美股/夜期... 唔會互相搶）
                if best is None:
                    best = key
                break
    return best


def _is_banned(title: str) -> bool:
    t = title.replace(" ", "").lower()
    return any(kw.replace(" ", "").lower() in t for kw in BANNED)


# 程式塊自己嘅小標題（render 注入）：模型文字唔應該帶住，重渲染時亦唔要留低
_PROG_TITLES = ("牛熊證街貨結構", "期貨/夜期影響", "倉位規模", "派生指標", "反轉/延續線索",
                "口徑與閾值", "累計掃蕩表", "ADR 隔夜表現", "CCASS 持倉淨變動")


def _is_prog_title(line: str) -> bool:
    t = line.replace("**", "").replace(" ", "")
    return any(p.replace(" ", "") in t for p in _PROG_TITLES)


def _clean_body(lines: list[str]) -> list[str]:
    """去掉尾部空行／分隔線，同埋程式塊殘留小標題（重渲染時會再注入）。"""
    out = [ln for ln in lines
           if not (_HEAD_RE.match(ln.strip()) and _is_prog_title(ln.strip()))]
    while out and (not out[-1].strip() or _HR_RE.match(out[-1])):
        out.pop()
    return out


def split(md: str) -> tuple[str, list[tuple[str, str, list[str]]]]:
    """回 (開篇, [(key, 原標題, 段內行)])；開篇＝第一個可識別章節標題之前嘅內容。"""
    lines = (md or "").split("\n")
    first = None
    for i, l in enumerate(lines):
        s = l.strip()
        m = _HEAD_RE.match(s)
        if not m:
            continue
        sec = _SEC_RE.match(s)
        title = sec.group(3).strip() if sec else m.group(2).strip()
        level = len(m.group(1))
        if level > 2 and not _is_banned(title):
            continue                    # level 3+ 除非係已取消章節，唔算段界
        if sec or _classify(title) is not None or _is_banned(title):
            first = i
            break
    if first is None:
        return (md or "").strip(), []
    head_lines = lines[:first]
    # 模型有時會出兩個 H1（第一份＋自我重寫）→ 開篇只保留最後一個 H1 之後嘅內容
    last_h1 = None
    for i, l in enumerate(head_lines):
        if _H1_RE.match(l.strip()):
            last_h1 = i
    if last_h1 is not None:
        head_lines = head_lines[last_h1:]
    return "\n".join(head_lines).strip(), _sections(lines[first:])


def _sections(lines: list[str]) -> list[tuple[str, str, list[str]]]:
    """切段。只有 `##`（level 2）先可以係模組邊界——程式注入嘅 `### 期貨/夜期影響`、
    `### 牛熊證街貨結構` 係模組內部塊，唔可以搶做新段（12-24 事故：ADR 段被佢截斷）。"""
    res: list[tuple[str, str, list[str]]] = []
    cur: tuple[str, str] | None = None
    buf: list[str] = []
    dead = False                        # 已取消章節／未知 ## 段：內容丟棄
    for ln in lines:
        s = ln.strip()
        if _H1_RE.match(s):
            break                       # 第二份簡報開頭 → 之後全部唔要
        m = _HEAD_RE.match(s)
        if not m:
            if not dead:
                buf.append(ln)
            continue
        sec = _SEC_RE.match(s)
        title = sec.group(3).strip() if sec else m.group(2).strip()
        level = len(m.group(1))
        if level > 2:
            if _is_banned(title):
                dead = True             # ### 今日重點觀察清單 之類：丟到段尾
            elif not dead:
                buf.append(ln)          # 模組內部小標題／程式塊標題，照留
            continue
        if cur is not None:
            res.append((cur[0], cur[1], _clean_body(buf)))
            cur, buf = None, []
        if _is_banned(title):
            dead = True
            continue
        key = _classify(title)
        if key is not None:
            cur, buf, dead = (key, title), [], False
        else:
            dead = True                 # 附錄／自創 ## 段：整段丟（用戶只想要固定 8 段）
    if cur is not None:
        res.append((cur[0], cur[1], _clean_body(buf)))
    return res


def normalize(md: str) -> str:
    """固定段序＋去重＋重新編號；同一節出現多次只留第一份有內容嘅。"""
    head, secs = split(md)
    # 開篇：丟掉模型自己寫嘅一級標題（render 會加正式標題）同程式塊殘留小標題
    if head:
        keep = []
        for ln in head.split("\n"):
            s = ln.strip()
            if _H1_RE.match(s):
                continue
            if _HEAD_RE.match(s) and _is_prog_title(s):
                continue
            keep.append(ln)
        head = "\n".join(keep).strip()
    picked: dict[str, list[str]] = {}
    for key, _title, body in secs:
        if not key or key in picked:
            continue
        if not "".join(body).strip():
            continue
        picked[key] = body
    if not picked and not head:
        return (md or "").strip()

    out: list[str] = []
    if head:
        out.append(head)
    n = 0
    for key, title, _kws in ORDER:
        body = picked.get(key)
        if body is None:
            continue
        n += 1
        out.append(f"## {n}. {title}")
        out.append("")
        out.extend(body)
        out.append("")
    return "\n".join(out).strip() + "\n"


def missing(md: str) -> list[str]:
    """按固定清單點名缺邊幾節（給 check_output_modules／補全續寫用）。"""
    _head, secs = split(md)
    have = {k for k, _t, b in secs if "".join(b).strip()}
    return [title for key, title, _kws in ORDER if key not in have]


# ------------------------------------------------------- 名稱（代碼）校正
_PAIR_RE = re.compile(r"([^\s（）()，,。；;：:|\d]{2,14})\s*[（(]\s*(\d{5}|\d{4})\s*[)）]")


def _registry() -> dict[str, str]:
    from . import config
    reg: dict[str, str] = {}
    for code, name in (getattr(config, "HK_CORE", {}) or {}).items():
        c = str(code).zfill(5)
        if name:
            reg[c] = str(name)
    for hk, meta in (getattr(config, "ADR_MAP", {}) or {}).items():
        c = str(hk).split(".")[0]
        if c.isdigit() and meta.get("name"):
            reg.setdefault(c.zfill(5), str(meta["name"]))
    return reg


def _same_entity(given: str, canon: str) -> bool:
    g = re.sub(r"[-－\s]", "", given)
    c = re.sub(r"[-－\s]", "", canon)
    if not g or not c:
        return True
    if g in c or c in g:
        return True
    # 「京東集團-SW」 vs 「京東集團」這類：取前 2 字比對
    return len(g) >= 2 and len(c) >= 2 and (g[:2] == c[:2])


def fix_name_code(md: str) -> tuple[str, list[str]]:
    """把「錯名（正確代碼）」改成「正確名（代碼）」；**冇名單嘅代碼只留代碼**。

    2026-12-24 用戶追加要求：模型唔知中文名就唔准自己配名——寧願只寫 `03033`，
    都唔好寫「恒生科技指數ETF（03033）」。所以：
    - 代碼在手冊（HK_CORE／ADR_MAP）→ 一律換成手冊嘅名；
    - 代碼唔在手冊 → 刪走模型自己配嘅名，只留 `（代碼）`。
    """
    reg = _registry()
    notes: list[str] = []

    def _sub(m: re.Match) -> str:
        given, code = m.group(1).strip(), m.group(2).zfill(5)
        canon = reg.get(code)
        if canon is None:
            notes.append(f"{given}（{code}）→ 只留代碼（手冊無此名）")
            return code
        if _same_entity(given, canon):
            return m.group(0)
        notes.append(f"{given}（{code}）→ {canon}（{code}）")
        return f"{canon}（{code}）"

    return _PAIR_RE.sub(_sub, md), notes
