#!/usr/bin/env python3
import argparse
import json
import re
import unicodedata
from pathlib import Path

try:
    from opencc import OpenCC
except ImportError:  # pragma: no cover
    OpenCC = None

SHORT_ALLOWED = {"轉強", "輪入", "鈍化", "整理", "轉弱"}
MID_ALLOWED = {"強勢", "改善", "中性", "偏弱", "弱勢"}
ACTION_ALLOWED = {"等回調", "可留意", "觀察", "不追高", "遠觀", "暫觀察", "暫回避"}
CC_T2HK = OpenCC("s2hk") if OpenCC else None


def load_json(path: Path):
    with path.open('r', encoding='utf-8') as f:
        return json.load(f)


def display_width(text: str) -> int:
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1
    return width


def ljust_display(text: str, width: int) -> str:
    pad = width - display_width(text)
    return text + (" " * max(pad, 0))


def compact_label(kind: str, text: str) -> str:
    mapping = {
        "macro": {
            "港股大盤": "大盤",
            "中資金融": "中資金融",
        },
        "core": {
            "交易所": "港交所",
        },
        "theme": {
            "平台互聯網": "平台網",
            "本地生活": "本地生活",
            "AI概念": "AI",
            "生物科技": "生科",
            "中概電商": "電商",
        },
    }
    return mapping.get(kind, {}).get(text, text)


def compact_stock_name(text: str) -> str:
    text = str(text)
    if CC_T2HK:
        text = CC_T2HK.convert(text)
    text = text.replace("集團－Ｗ", "集團").replace("控股", "").replace("國際", "")
    if len(text) > 6:
        return text[:6]
    return text


def compact_rows(rows, source_headers, compact_headers, kind):
    out = []
    for row in rows:
        new_row = {}
        for src, dst in zip(source_headers, compact_headers):
            value = str(row.get(src, ""))
            if src in {"資產群", "板塊", "主題板塊"}:
                value = compact_label(kind, value)
            new_row[dst] = value
        out.append(new_row)
    return out


def pad_rows(rows, headers):
    data = [headers] + [[str(row.get(h, "")) for h in headers] for row in rows]
    widths = [max(display_width(r[i]) for r in data) for i in range(len(headers))]
    lines = []
    for row in data:
        cells = [ljust_display(row[i], widths[i]) for i in range(len(headers))]
        lines.append(" ".join(cells))
    return "\n".join(lines)


def fenced_table(rows, headers):
    return "```text\n" + pad_rows(rows, headers) + "\n```"


def validate_rows(rows, title_field):
    for row in rows:
        s = row.get("短期", "")
        m = row.get("中期", "")
        a = row.get("動作", "")
        if s not in SHORT_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的短期狀態非法: {s}")
        if m not in MID_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的中期狀態非法: {m}")
        if a not in ACTION_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的動作非法: {a}")


def parse_pct(value: str) -> float:
    text = str(value).strip().replace('%', '')
    m = re.search(r'[-+]?\d+(?:\.\d+)?', text)
    return float(m.group(0)) if m else float('-inf')


def sort_by_daily(rows):
    return sorted(rows, key=lambda r: parse_pct(r.get("當日", "")), reverse=True)


def sort_streaks(rows):
    return sorted(rows, key=lambda r: int(r.get("連續上漲天數", 0)), reverse=True)


def render(data):
    report_date = data.get("report_date", "")
    data_source = data.get("data_source", "")
    southbound_flow = data.get("southbound_flow", [])
    southbound_stock_leaders = data.get("southbound_stock_leaders", {})
    core = sort_by_daily(data["core_sectors"])
    theme = sort_by_daily(data["theme_sectors"])
    streaks = [row for row in sort_streaks(data["streaks"]) if int(row.get("連續上漲天數", 0)) > 0]
    validate_rows(core, "板塊")
    validate_rows(theme, "主題板塊")

    core_rows = compact_rows(
        core,
        ["板塊", "代碼", "當日", "短期", "中期", "動作"],
        ["板塊", "代碼", "當日", "短期", "中期", "動作"],
        "core",
    )
    theme_rows = compact_rows(
        theme,
        ["主題板塊", "代碼", "當日", "短期", "中期", "動作"],
        ["主題", "代碼", "當日", "短期", "中期", "動作"],
        "theme",
    )
    streak_rows = [
        {
            "板塊": compact_label("theme", compact_label("core", row.get("板塊", ""))),
            "連漲": str(row.get("連續上漲天數", "")),
        }
        for row in streaks
    ]
    day_stock_rows = [
        {
            "代碼": row.get("代碼", ""),
            "股份": compact_stock_name(row.get("股份", "")),
            "持股佔比%": row.get("持股佔比%", row.get("增持比%", row.get("增持/前持股市值%", row.get("增持/前市值%", row.get("增持金額/前持股市值%", row.get("持股比例變化%", "")))))),
            "1日增持比%": row.get("1日增持比%", row.get("增持比%", row.get("增持/前持股市值%", row.get("增持/前市值%", row.get("增持金額/前持股市值%", ""))))),
        }
        for row in southbound_stock_leaders.get("day_top5", [])
    ]
    five_day_stock_rows = [
        {
            "代碼": row.get("代碼", ""),
            "股份": compact_stock_name(row.get("股份", "")),
            "持股佔比%": row.get("持股佔比%", row.get("增持比%", row.get("增持/前持股市值%", row.get("增持/前市值%", row.get("增持金額/前持股市值%", row.get("持股比例變化%", "")))))),
            "5日增持比%": row.get("5日增持比%", row.get("增持比%", row.get("增持/前持股市值%", row.get("增持/前市值%", row.get("增持金額/前持股市值%", ""))))),
        }
        for row in southbound_stock_leaders.get("five_day_top5", [])
    ]

    title = "📊 🇭🇰 港股板塊輪動簡報"
    if report_date:
        title += f"｜{report_date}"

    parts = []
    parts.append(title)
    if data_source:
        parts.append(f"🗂 數據來源：{data_source}")
    parts.append("")
    parts.append("🧭 一句話總結：")
    parts.append(data["headline"])
    parts.append("")

    if southbound_flow:
        parts.append("💸 北水資金流向")
        parts.append(fenced_table(southbound_flow, ["區間", "金額", "方向"]))
        parts.append("")

    if day_stock_rows:
        parts.append("🏷 南向持股市值變化前五（1日，按增持比排序）")
        parts.append(fenced_table(day_stock_rows, ["代碼", "股份", "持股佔比%", "1日增持比%"]))
        parts.append("")

    if five_day_stock_rows:
        latest_date = southbound_stock_leaders.get("latest_date", "")
        window_label = f"（截至 {latest_date}）" if latest_date else ""
        parts.append(f"📅 南向持股市值變化前五（5日，按增持比排序）{window_label}")
        parts.append(fenced_table(five_day_stock_rows, ["代碼", "股份", "持股佔比%", "5日增持比%"]))
        parts.append("")

    parts.append("🧱 核心板塊")
    parts.append(fenced_table(core_rows, ["板塊", "代碼", "當日", "短期", "中期", "動作"]))
    parts.append("")
    parts.append("🎯 主題板塊")
    parts.append(fenced_table(theme_rows, ["主題", "代碼", "當日", "短期", "中期", "動作"]))
    parts.append("")
    parts.append("🔁 連續性")
    parts.append(fenced_table(streak_rows, ["板塊", "連漲"]))
    parts.append("")
    parts.append("📝 交易解讀：")
    parts.append(data["interpretation"])
    parts.append("")
    parts.append("⚠️ 風險提示：")
    parts.append("本簡報只反映板塊相對表現與資金輪動跡象，不構成投資建議。")
    return "\n".join(parts) + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()

    data = load_json(Path(args.input))
    text = render(data)
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, encoding='utf-8')
    print(f"WROTE {out}")


if __name__ == "__main__":
    main()
