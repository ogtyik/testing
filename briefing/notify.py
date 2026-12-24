# -*- coding: utf-8 -*-
"""港股盤前簡報 — Discord 推送（v5.5 精簡格式）。

send_discord()：訊息 content ＝ 標題行 ＋ md 連接 ＋ html 連接；附件 ＝ **Only** 恒指×牛熊證
疊加圖（png）。唔發 html 檔案、唔發 embed／其他文字內容（用戶 2026-12-09 指定）。
連接 URL 由 main._site_links() 組（Pages 站 briefing/latest.md／latest.html；冇 Pages 退
GitHub raw output/<date>/…）。
_build_embed() 保留做舊版 Embed 四欄位實作（回退／其他用途用），send_discord 唔再調佢；
send_alert() 係失敗告警純文字通道，維持不變。
"""
from __future__ import annotations

import json
import logging
import re
from pathlib import Path
from typing import Optional

import requests

from . import config

log = logging.getLogger("briefing.notify")

DISCORD_URL = config.DISCORD_WEBHOOK_URL
MAX_CONTENT = 2000

# 欄位長度上限（Discord field value 上限 1024、整个 embed 上限 4096；留余量）
_FIELD_MAX = 1000
_EMBED_TOTAL_MAX = 3800

# 欄位與章節關鍵詞（顺序即 Discord 里的显示顺序）
# v5.32（用戶 2026-12-24）：同步簡報新 8 段——期權置首、取消技術面／重點觀察清單。
_SECTIONS = [
    ("牛熊街貨結構", ["牛熊", "街貨", "街货"]),
    ("期權與大戶持倉", ["期權", "大戶持倉"]),
    ("隔夜美股與盤後", ["隔夜", "美股盤後", "美股"]),
    ("夜期與期指", ["夜期", "期指"]),
    ("港股 ADR", ["ADR"]),
    ("宏觀利率與匯率", ["宏觀", "利率"]),
    ("資金流向與持倉結構", ["資金流向", "持倉結構", "CCASS"]),
    ("風險提示", ["風險"]),
]
# 只给「結論」段的短章节（避免把程序注入的证据再搬一遍）
_CONCLUDE_ONLY = ("牛熊街貨結構",)


def _conclusion_of(body: str, limit: int = 700) -> str:
    """只取章节里的「結論/结论」段落；没有结论段时退化为第一段非空文字。"""
    if not body:
        return ""
    lines = [ln.strip() for ln in body.splitlines()]
    idx = next((i for i, ln in enumerate(lines)
                if ln.startswith(("結論", "结论")) or ln.startswith(("**結論", "**结论"))), None)
    if idx is not None:
        chunk: list[str] = []
        for ln in lines[idx:]:
            if not ln and chunk:
                break
            if ln.startswith(("#", "|", "<!--", "**反轉", "**口徑")):
                break
            chunk.append(ln)
        return "\n".join(chunk)[:limit]
    for ln in lines:
        if ln and not ln.startswith(("#", "|", "<!--", ">")):
            return ln[:limit]
    return ""


def _strip_tables(text: str) -> str:
    """剥离 Markdown 表格与注入标记。

    v2 起数据表由程序注入到各模块正文里，而 Discord 不渲染表格语法（会糊成一堆竖线），
    因此推送摘要只保留文字解读；完整表格在附件 briefing.md / briefing.html 里。
    """
    if not text:
        return text
    out: list[str] = []
    dropped = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("<!--") or s.startswith("|"):
            dropped = True
            continue
        if dropped and not s:
            continue
        dropped = False
        out.append(ln)
    body = "\n".join(out).strip()
    if body and "|" in text:
        body += "\n\n（完整數據表見附件 briefing.md）"
    return body


def build_summary(data: dict, md_text: str) -> str:
    """（保留兼容）從簡報正文提取摘要文本（前 2000 字符內的關鍵開頭）。"""
    date = data.get("briefing_date", "-")
    head = md_text.strip().splitlines()
    lines = []
    for line in head:
        s = line.strip()
        if not s:
            continue
        if s.startswith("## ") and lines:
            break
        lines.append(s)
    body = "\n".join(lines)
    if len(body) > MAX_CONTENT:
        body = body[: MAX_CONTENT - 1] + "…"
    return f"📊 港股盤前簡報 {date}\n\n{body}"


def _mime_for(fp: Path) -> str:
    """按擴展名給出附件 MIME 類型（Discord 里 HTML 附件可正確打開渲染）。"""
    ext = fp.suffix.lower()
    return {
        ".html": "text/html; charset=utf-8",
        ".md": "text/markdown; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".pdf": "application/pdf",
    }.get(ext, "application/octet-stream")


def _extract_sections(md_text: str):
    """定位簡報正文並按 '## ' 標題切分。

    簡報 md 結構：頭部（# 標題/引用/可用性提示）→ 開篇總判斷（可無標題）→
    正文（LLM 的 11 個模組，## 標題）→ 推理鏈（<details>）。
    返回 [(標題, 正文)]；開篇無標題段落視為「開盤總判斷（開篇）」。
    """
    lines = md_text.splitlines()
    # 推理鏈起點
    detail_idx = len(lines)
    for i, ln in enumerate(lines):
        if "<details>" in ln or "推理鏈" in ln or "思考過程" in ln:
            detail_idx = i
            break

    def _is_head_line(s: str) -> bool:
        """頭部模式行（引用/加粗提示/列表/分隔線），非開篇正文。"""
        return (s.startswith("> ") or s.startswith("**") or s.startswith("- ")
                or s.startswith("* ") or s == "---" or s == "***")

    sections = []
    cur_title, cur_body = None, []
    prelude = []
    # v3.4：模型常把模块写成 h3（### 1. 隔夜…）而不是 h2 → 旧代码只认 "## " 会让
    # 所有分组都变空（实测 Discord 三个字段全是「本期無此部分內容」）。h2/h3 都当模块边界，
    # h4 及更深（#### 五條路徑機率…）留在正文里不切分。
    _head = re.compile(r"^\s*#{2,3}\s+\S")
    for ln in lines[:detail_idx]:
        if _head.match(ln):
            title = re.sub(r"^\s*#{2,3}\s+", "", ln).strip()
            if cur_title:
                sections.append((cur_title, "\n".join(cur_body).strip()))
            elif prelude:
                sections.append(("開盤總判斷（開篇）", "\n".join(prelude).strip()))
                prelude = []
            cur_title, cur_body = title, []
        elif ln.startswith("# "):
            continue  # 主標題跳過
        elif cur_title:
            cur_body.append(ln)
        elif ln.strip() and not _is_head_line(ln):
            prelude.append(ln)
    if cur_title:
        sections.append((cur_title, "\n".join(cur_body).strip()))
    elif prelude:
        sections.append(("開盤總判斷（開篇）", "\n".join(prelude).strip()))
    return sections


def _group_sections(md_text: str):
    """把正文章節歸入四大欄位。返回 {欄位名: 文字}。"""
    groups = {name: "" for name, _ in _SECTIONS}
    for title, body in _extract_sections(md_text):
        for name, keys in _SECTIONS:
            if any(k in title for k in keys):
                groups[name] = (groups[name] + "\n\n" + body).strip()
                break
    return groups


def _clip(text: str, limit: int) -> str:
    """截斷到 limit 字符（優先在換行處截，保證不切斷句子）。"""
    if len(text) <= limit:
        return text
    cut = text[:limit]
    idx = cut.rfind("\n")
    if idx > limit * 0.6:
        cut = cut[:idx]
    return cut.rstrip() + "…（完整內容見附件 briefing.md）"


def _strip_reasoning(md_text: str) -> str:
    """截掉 briefing.md 末尾的推理鏈（<details>…），Discord Markdown 不渲染該標籤，
    原樣發送會讓附件首屏被 HTML 標籤+推理鏈淹沒。返回純正文。"""
    idx = md_text.find("<details>")
    if idx >= 0:
        return md_text[:idx].rstrip() + "\n"
    return md_text


def _path_line(pred: Optional[dict]) -> Optional[str]:
    """把程序解析出的结构化预测拼成一行（不再依赖正文正则）。"""
    if not pred:
        return None
    parts = [f"目標交易日 {pred.get('date') or pred.get('run_target_date') or '-'}"]
    if pred.get("direction"):
        parts.append(f"開盤 {pred['direction']}")
    if pred.get("gap_low") is not None and pred.get("gap_high") is not None:
        parts.append(f"跳空 {pred['gap_low']:+.0f}~{pred['gap_high']:+.0f} 點")
    if pred.get("intraday"):
        parts.append(f"全日 {pred['intraday']}")
    pp = pred.get("path_probs")
    if pp:
        parts.append("概率 " + "/".join(f"{k.replace('高開','高').replace('低開','低').replace('高走','高').replace('低走','低').replace('區間震盪','震')}{v:.2f}"
                                        for k, v in pp.items()))
    if pred.get("reversal_prob") is not None:
        parts.append(f"反轉 {float(pred['reversal_prob']) * 100:.0f}%")
    if pred.get("osc_prob") is not None:
        parts.append(f"區間震盪 {float(pred['osc_prob']) * 100:.0f}%")
    if pred.get("base_low") and pred.get("base_high"):
        parts.append(f"全日區間 {pred['base_low']:,.0f}~{pred['base_high']:,.0f}")
    if pred.get("key_signal"):
        parts.append(f"關鍵驅動 {pred['key_signal']}")
    if pred.get("consistency_notes"):
        parts.append("⚠️ 自洽性提示 " + str(len(pred["consistency_notes"])) + " 條（見附件校验）")
    return " ｜ ".join(parts) if len(parts) > 1 else None


def _digest_line(md_text: str, label: str) -> Optional[str]:
    """从正文里抽出程序生成的「时窗 / 结构化预测」摘要（兼容 【預測】k=v 与 JSON 两种写法）。"""
    if label == "window":
        m = re.search(r"採集時窗：(.+)", md_text)
        return m.group(1).strip() if m else None
    m = re.search(r"【預測】(.+)", md_text)
    if m:
        kv = dict(re.findall(r"([a-z_]+)=([^;]+)", m.group(1)))
    else:
        ln = next((l for l in md_text.splitlines()
                   if '"direction"' in l and "{" in l and "}" in l), None)
        if not ln:
            return None
        obj = None
        try:
            obj = json.loads(ln[ln.find("{"): ln.rfind("}") + 1])
        except Exception:  # noqa: BLE001
            return None
        kv = {k: (f"{v[0]}~{v[1]}" if isinstance(v, (list, tuple)) else str(v))
              for k, v in obj.items() if isinstance(v, (str, int, float, list))}
    parts = []
    if kv.get("direction"):
        parts.append(f"開盤 {kv['direction'].strip()}")
    if kv.get("gap_range"):
        parts.append(f"跳空 {kv['gap_range'].strip()} 點")
    if kv.get("intraday"):
        parts.append(f"全日 {kv['intraday'].strip()}")
    rp = kv.get("reversal_prob")
    if rp:
        try:
            parts.append(f"反轉概率 {float(rp) * 100:.0f}%")
        except ValueError:
            pass
    if kv.get("base_low") and kv.get("base_high"):
        parts.append(f"區間 {kv['base_low'].strip()}~{kv['base_high'].strip()}")
    return " ｜ ".join(parts) if parts else None


def _accuracy_line(md_text: str) -> Optional[str]:
    """从附录「開盤預測回填」里抓程序统计行（已评估 N 条：方向命中 x/y、路径命中、反轉/震盪 Brier）。"""
    m = re.search(r"(?:已評估|尚無可回填)[^\n]*", md_text)
    if not m:
        m = re.search(r"回填[^\n]*命中率[^\n]*", md_text)
    return m.group(0).strip() if m else None


def _build_embed(md_text: str, date: str, pred: Optional[dict] = None, data: Optional[dict] = None):
    """構建單個 Embed：程序解析的開盤路徑/準確度/反指胜率 在前，正文结论在后。

    pred = main 里已解析的结构化预测（data["prediction_today"]）；给了就不再去正文里正则，
    模型换成 JSON 写法也不会丢字段（v3.6.1）。
    """
    # v3.5：程序注入的证据（派生表、反轉線索、口径阈值、五路径骨架）不再进 Discord——
    # 用户要求「文字讯息只要结论」，证据在附件 md/html 里看。
    try:
        from . import render as _render
        md_text = _render.strip_program_blocks(md_text)
    except Exception:  # noqa: BLE001
        log.warning("剔除程序注入块失敗（不影响推送，可能夹带证据段）")
    groups = _group_sections(md_text)
    if not any(groups.get(n, "").strip() for n, _ in _SECTIONS):
        plain = _clip(_strip_tables(_strip_reasoning(md_text)), _FIELD_MAX * 2)
        if plain:
            groups = {name: "" for name, _ in _SECTIONS}
            groups["風險提示"] = plain + "\n\n（未能按模块分组，以上为正文截取）"
    fields = []
    # v5.33（用戶 2026-12-24）：數字對賬閘結果要一齊推上 Discord——正文被標記的數，
    # 讀者喺 Discord 睇摘要時就要見到，唔可以只藏在附件頭部。
    if isinstance(data, dict):
        _bad = ((data.get("validation") or {}).get("number_audit") or [])
        if _bad:
            _items = "；".join(f"`{b['raw']}{b['unit']}`" for b in _bad[:5])
            fields.append({"name": f"⚠️ 數字對賬（{len(_bad)} 個數搵唔到來源）",
                           "value": (f"正文有 {len(_bad)} 個數字喺當日程式表／數據都搵唔到來源："
                                     f"{_items} → 判斷請以程式表為準。")[:400], "inline": False})
        _cl = ((data.get("validation") or {}).get("claim_audit") or [])
        if _cl:
            fields.append({"name": f"⚠️ 說法對賬（{len(_cl)} 處同數據相反）",
                           "value": ("；".join(_cl[:3]))[:600], "inline": False})
    # v4.2：用戶要求移除【預測】結構化行 → 「開盤路徑」「歷史預測準確度」兩個字段預設不再出現
    # （config.PREDICTION_LINE=1 可恢復）。散戶反指與三系統字段不受影響。
    path = None
    if config.PREDICTION_LINE:
        path = _path_line(pred) or _digest_line(md_text, "path")
        fields.append({"name": "🎯 開盤路徑（程式解析結構化預測）",
                       "value": path or "（本期模型未輸出【預測】或 JSON 預測行，程式無法解析路徑）",
                       "inline": False})
    used = sum(len(f["value"]) + len(f["name"]) for f in fields)
    m_rt = re.search(r"已評估[^\n]*散户单边拥挤信号[^\n]*", md_text)
    if m_rt:
        # v4.8.4：用戶要 Discord 精簡 → 反指只留統計一句（17 條／命中率），唔再搬 600 字
        fields.append({"name": "🔄 散戶反指（記錄用）",
                       "value": m_rt.group(0).replace("**", "")[:260], "inline": False})
        used += 300
    # v4.3：三系統技術判斷今日結論＋實盤累計；v4.8 起三系統預設退用 → 只有 SYSTEMS_ON=1 先攞字段
    # v4.8.3：唔再靠正则碰运气——開關關咗就唔應該出現呢個字段（之前正則喺模型殘留輸出時會誤抓）
    m_sy = re.search(r"\S*系統(綜合)?今日判斷[^\n]*", md_text) if config.SYSTEMS_ON else None
    m_tk = re.search(r"\S*系統(綜合)?實盤累計[^\n]*", md_text) if config.SYSTEMS_ON else None
    m_lg = re.search(r"逐日方向記帳[^\n]*", md_text) if config.SYSTEMS_ON else None
    if m_sy:
        val = m_sy.group(0).replace("**", "")
        if m_lg:
            val += "\n" + m_lg.group(0).replace("**", "")
        if m_tk:
            val += "\n" + m_tk.group(0).replace("**", "")
        fields.append({"name": "🎯 三系統技術判斷（量價／動量／纏論）＋綜合",
                       "value": val[:900], "inline": False})
        used += 940
    # v4.8.4：期權／期貨持倉摘要改做**程序生成**（optionspos.digest_short），唔再搬模型正文。
    #         用戶：新增嘅期權和期貨相關分析個總結應該要有簡要文字信息到 discord。
    _opt_val = ""
    if data is not None:
        try:
            from . import optionspos as _op
            _opt_val = _op.digest_short(data.get("options_pos"),
                                        (data.get("futures") or {}).get("oi"))
        except Exception as e:  # noqa: BLE001
            log.warning("期權摘要生成失敗：%s", e)
    if not _opt_val:
        m_opt = re.search(r"\*\*期權與大戶持倉：\*\*[^\n]*", md_text)
        _opt_val = m_opt.group(0).replace("**", "")[:300] if m_opt else ""
    if _opt_val:
        fields.append({"name": "🧩 期權與期貨持倉（HKEX／主連，狀態非訊號）",
                       "value": _opt_val[:320]})
        used += len(_opt_val) + 40
    # v4.7：日內執行層（日線 → 5m 切入 → 30m 止損；四角色）
    # v4.8.4（用戶 2026-11-26）：日內層全部退出簡報＋Discord → INTRA_ON=0 時唔出呢個字段
    m_i30 = re.search(r"日內層（[^\n]*）：[^\n]*", md_text) if config.INTRA_ON else None
    if m_i30:
        # 唔喺標籤寫死日數：樣本長度由源決定（Yahoo/TDX 上限 60 日；本地 Wind 集可 492 日）
        fields.append({"name": "⏱ 日內執行層（5m 切入／30m 止損／四角色）",
                       "value": m_i30.group(0).replace("**", "")[:400], "inline": False})
        used += 420
    acc = _accuracy_line(md_text) if config.PREDICTION_LINE else None
    if acc:
        fields.append({"name": "📈 歷史預測準確度（程式回填）", "value": acc[:600], "inline": False})
        used += 640
    # 正文结论字段：按剩余预算均分，保证整个 embed 不超 Discord 的 4096 硬上限
    # v5.32：新 8 段各自上限（期權／夜期／ADR／資金流都是表格主導，只留短結論）。
    _PROSE_CAPS = {"期權與大戶持倉": 320, "隔夜美股與盤後": 300, "夜期與期指": 260,
                   "港股 ADR": 300, "宏觀利率與匯率": 240, "資金流向與持倉結構": 300,
                   "牛熊街貨結構": 300, "風險提示": 260}
    prose = [(n, groups.get(n, "").strip()) for n, _ in _SECTIONS]
    prose = [(n, (_conclusion_of(b) if n in _CONCLUDE_ONLY else b)) for n, b in prose]
    prose = [(n, b) for n, b in prose if n not in _CONCLUDE_ONLY or b]
    remain = max(900, _EMBED_TOTAL_MAX - used)
    cap = max(240, int(remain / max(1, len(prose))))
    for name, body in prose:
        if used > _EMBED_TOTAL_MAX - 120:
            break
        if not (body or "").strip():
            continue          # v5.32：冇內容就唔出字段（唔再用「本期無此部分內容」佔位）
        own = min(cap, _PROSE_CAPS.get(name, cap))
        body = _clip(_strip_tables(body), own)
        fields.append({"name": f"📌 {name}", "value": body, "inline": False})
        used += len(name) + len(body)
    desc = "文字版為重點摘要（數據表與程序证据见附件 briefing.md / briefing.html）"
    win = _digest_line(md_text, "window")
    if win:
        desc += f"\n採集時窗：{win[:200]}"
    return {
        "title": f"📊 港股盤前簡報 {date}",
        "description": desc[:600],
        "color": 0xDC2626,
        "fields": fields,
    }


def table_md_embeds(data: dict) -> list[dict]:
    """v5.32（用戶 2026-12-24）：Discord 一併發 md 文字表格（ADR 漲跌／CCASS 股票層）。

    用 embed 而唔塞入 content：content 硬上限 2000 字，塞兩張表會逼走 headline 同連結；
    embed description 各自 4096，唔會互相擠。Discord 唔渲染 md 表格語法，所以照樣出 `|` 行，
    手機上一行一行讀得明（用戶指定要 md 形式）。
    """
    if not isinstance(data, dict):
        return []
    out: list[dict] = []
    # ADR：只出「漲跌幅」同「折溢價」兩欄（線上次事故就係兩者搞亂）
    rows = ((data.get("adr") or {}).get("rows") or [])
    if rows:
        lines = ["| 股票 | ADR隔夜漲跌 | 折溢價 |", "|---|---|---|"]
        for r in rows[:10]:
            p = (r.get("adr") or {}).get("pct")
            if p == 0 and str(r.get("ah_note") or "").startswith("OTC"):
                p_txt = "—"
            else:
                p_txt = "—" if p is None else f"{p:+.2f}%"
            d = (r.get("regular") or {}).get("discount_pct")
            d_txt = "—" if d is None else f"{d:+.2f}%"
            lines.append(f"| {r.get('name')} | {p_txt} | {d_txt} |")
        lines.append("")
        lines.append("（漲跌＝ADR 自己；折溢價＝相對港股收市，負數＝折價，唔係跌幅）")
        out.append({"title": "📋 ADR 隔夜表現（md）", "description": "\n".join(lines)[:1800],
                    "color": 0x2563EB})
    # CCASS：股票層合計淨變動（唔好再被單一席位 -53% 誤導）
    cd = data.get("ccass_diff") or {}
    moved = cd.get("moved") or {}
    if moved:
        from . import render as _render
        lines = ["| 股票（代碼） | 合計淨變動(股) | 佔上期% |", "|---|---|---|"]
        for code in list(moved)[:6]:
            net = None
            try:
                net = _render._stock_net(data, code)
            except Exception:  # noqa: BLE001
                net = None
            if not net:
                continue
            delta, pct, _note = net
            p_txt = "—" if pct is None else f"{pct:+.2f}%"
            lines.append(f"| {code} {((getattr(config, 'HK_CORE', {}) or {}).get(str(code).zfill(5), ''))} "
                         f"| {delta:+,} | {p_txt} |")
        if len(lines) > 2:
            lines.append("")
            lines.append(f"（前 N 大參與者合計，{cd.get('prev_date')}→{cd.get('cur_date')}；席位自身變動%見附件）")
            out.append({"title": "📋 CCASS 持倉淨變動（md）", "description": "\n".join(lines)[:1800],
                        "color": 0x059669})
    return out[:4]


def send_alert(webhook_url: Optional[str], message: str) -> bool:
    """发送纯文本告警（任务失败通知）。消息长度控制在 2000 字符内，不发长日志。"""
    if not webhook_url:
        return False
    try:
        r = requests.post(webhook_url,
                          json={"username": "港股盤前簡報", "content": message[:1900]},
                          timeout=30)
        return r.status_code in (200, 204)
    except Exception as e:  # noqa: BLE001
        log.warning("Discord alert 推送異常: %s", e)
        return False


def _fit_extra(extra: str, room: int) -> str:
    """把 extra_text 壓到 room 字元以內；有圍欄表格就保留表格、先削前面文字。

    v5.30：Discord content 硬上限 2000，而牛熊證 md 表（5 行＋框線）約 500 字。
    直接整段截斷會把表格削成半截，反而更難讀，所以優先保住 ``` 包住嘅表。
    """
    import re

    if room <= 40:
        return ""
    if len(extra) <= room:
        return extra
    m = re.search(r"(^```[^\n]*\n.*?^```\s*$)", extra, re.S | re.M)
    if m and len(m.group(1)) <= room:
        keep = room - len(m.group(1)) - 2
        head = extra[: m.start()].rstrip()
        if keep > 40 and head:
            return head[:keep].rstrip() + "\n…\n" + m.group(1).strip()
        return m.group(1).strip()
    return extra[: room - 1].rstrip() + "…"


def send_discord(
    webhook_url: Optional[str],
    date: str = "",
    png_fp=None,
    md_url: str = "",
    html_url: str = "",
    headline: str = "",
    extra_text: str = "",
    embeds: Optional[list] = None,
) -> bool:
    """發送到 Discord（v5.5 精簡格式＋v5.8 headline＋v5.26 牛熊分析＋v5.30 md 表）：

    content ＝ 標題行 ＋ headline ＋ md 連接 ＋ html 連接 ＋ extra_text（牛熊證街貨分析，
    含圍欄內對齊嘅累計掃蕩表）；附件 ＝ **Only** 恒指×牛熊證疊加圖（png）。
    總長超 2000 時只削 extra_text、且優先保住表格（見 `_fit_extra`），
    連接與 headline 一定保留。
    **唔發** html 檔案、**唔發** embed。舊版 `_build_embed` 保留供回退。
    失敗返回 False（不拋異常，不阻斷主流程）。
    """
    if not webhook_url:
        log.info("DISCORD_WEBHOOK_URL 未配置，跳過 Discord 推送")
        return False
    head = [f"📊 港股盤前簡報 {date}".rstrip()]
    if headline:
        head.append(headline)
    if md_url:
        head.append(f"md: {md_url}")
    if html_url:
        head.append(f"html: {html_url}")
    body = "\n".join(head)
    if extra_text:
        # 留 1 個換行 + 少量餘量，避免剛好 2000 被 Discord 判超長
        extra_text = _fit_extra(extra_text, MAX_CONTENT - len(body) - 2)
        if extra_text:
            body = body + "\n" + extra_text
    if len(body) > MAX_CONTENT:      # 兜底：head 本身已超長（幾乎不可能）
        body = body[: MAX_CONTENT - 1] + "…"
    payload: dict = {"username": "港股盤前簡報", "content": body}
    if embeds:
        payload["embeds"] = list(embeds)[:4]     # v5.32：md 文字表格
    try:
        png = Path(png_fp) if png_fp else None
        if png is not None and png.exists():
            multipart = {
                "payload_json": (None, json.dumps(payload, ensure_ascii=False), "application/json"),
                "files[0]": (png.name, png.read_bytes(), _mime_for(png)),
            }
            r = requests.post(webhook_url, files=multipart, timeout=30)
            if r.status_code in (200, 204):
                log.info("Discord 推送成功（圖＋連接，1 個附件）")
                return True
            log.warning("Discord multipart 失敗 HTTP %s: %s", r.status_code, r.text[:200])
        r = requests.post(webhook_url, json=payload, timeout=30)
        if r.status_code in (200, 204):
            log.info("Discord 推送成功（僅連接，冇圖）")
            return True
        log.warning("Discord 推送失敗 HTTP %s: %s", r.status_code, r.text[:200])
        return False
    except Exception as e:  # noqa: BLE001
        log.warning("Discord 推送異常: %s", e)
        return False
