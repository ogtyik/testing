#!/usr/bin/env python3
"""A股板块轮动文字简报产生器（港股版 render_brief.py 的 A 股適配，简體输出）。

读 live_input.json（build_market_data.py 产物），输出固定宽度对齐的 code block 简报，
供 Discord／文字渠道使用。HTML 版见 rotation-html/。
"""
import argparse
import json
import re
import unicodedata
from pathlib import Path

SHORT_ALLOWED = {"转强", "轮入", "钝化", "整理", "转弱"}
MID_ALLOWED = {"强势", "改善", "中性", "偏弱", "弱势"}
ACTION_ALLOWED = {"等回调", "可留意", "观察", "不追高", "远观", "暂观察", "暂回避"}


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


def compact_stock_name(text: str) -> str:
    text = str(text)
    text = text.replace("Ａ股", "").replace("股份", "")
    if len(text) > 6:
        return text[:6]
    return text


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
        a = row.get("动作", "")
        if s and s not in SHORT_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的短期状态非法: {s}")
        if m and m not in MID_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的中期状态非法: {m}")
        if a and a not in ACTION_ALLOWED:
            raise ValueError(f"{title_field} {row.get(title_field, '')} 的动作非法: {a}")


def parse_pct(value: str) -> float:
    text = str(value).strip().replace('%', '')
    m = re.search(r'[-+]?\d+(?:\.\d+)?', text)
    return float(m.group(0)) if m else float('-inf')


def sort_by_daily(rows):
    return sorted(rows, key=lambda r: parse_pct(r.get("当日", "")), reverse=True)


def sort_streaks(rows):
    return sorted(rows, key=lambda r: int(r.get("连续上涨天数", 0)), reverse=True)


def render(data):
    report_date = data.get("report_date", "")
    data_source = data.get("data_source", "")
    bench_name = data.get("benchmark_name", "沪深300ETF")
    northbound_flow = data.get("northbound_flow", [])
    north_leaders = data.get("north_stock_leaders", {})
    national = data.get("national_team", {})
    core = sort_by_daily(data["core_sectors"])
    theme = sort_by_daily(data["theme_sectors"])
    streaks = [row for row in sort_streaks(data["streaks"]) if int(row.get("连续上涨天数", 0)) > 0]
    validate_rows(core, "板块")
    validate_rows(theme, "主题板块")

    core_rows = [{
        "板块": row.get("板块", ""),
        "代码": row.get("代码", row.get("代码", "")),
        "当日": row.get("当日", row.get("当日", "")),
        "短期": row.get("短期", ""),
        "中期": row.get("中期", ""),
        "动作": row.get("动作", row.get("动作", "")),
    } for row in core]
    theme_rows = [{
        "主题": row.get("主题板块", row.get("主题板块", "")),
        "代码": row.get("代码", row.get("代码", "")),
        "当日": row.get("当日", row.get("当日", "")),
        "短期": row.get("短期", ""),
        "中期": row.get("中期", ""),
        "动作": row.get("动作", row.get("动作", "")),
    } for row in theme]
    streak_rows = [
        {"板块": row.get("板块", row.get("板块", "")), "连涨": str(row.get("连续上涨天数", ""))}
        for row in streaks
    ]

    day_stock_rows = [
        {
            "代码": row.get("代码", row.get("代码", "")),
            "名称": compact_stock_name(row.get("名称", row.get("股份", ""))),
            "持股占流通比%": row.get("持股占流通比%", row.get("持股占比%", "")),
            "1日增持比%": row.get("1日增持比%", ""),
        }
        for row in north_leaders.get("day_top5", [])
    ]
    five_day_stock_rows = [
        {
            "代码": row.get("代码", row.get("代码", "")),
            "名称": compact_stock_name(row.get("名称", row.get("股份", ""))),
            "持股占流通比%": row.get("持股占流通比%", row.get("持股占比%", "")),
            "5日增持比%": row.get("5日增持比%", ""),
        }
        for row in north_leaders.get("five_day_top5", [])
    ]

    national_rows = [
        {
            "代码": row.get("code", ""),
            "名称": compact_stock_name(row.get("name", "")),
            "持股(亿股)": f"{row.get('hold_yi', 0):.1f}",
            "占流通比%": f"{row.get('ratio_pct', 0):.2f}",
            "较上期": row.get("change_text", ""),
        }
        for row in (national.get("stocks") or [])[:8]
    ]

    title = "📊 A股板块轮动简报"
    if report_date:
        title += f"｜{report_date}"

    parts = []
    parts.append(title)
    if data_source:
        parts.append(f"🗂 数据来源：{data_source}")
    parts.append("")
    parts.append("🧭 一句话总结：")
    parts.append(data["headline"])
    parts.append("")

    if northbound_flow:
        parts.append(f"💸 北向资金（{data.get('northbound_note', '成交额口径')}）")
        parts.append(fenced_table(northbound_flow, ["区间", "金额", "方向"]))
        parts.append("")

    if day_stock_rows:
        parts.append("🏷 北向持股变化前五（1日，按增持比排序）")
        parts.append(fenced_table(day_stock_rows, ["代码", "名称", "持股占流通比%", "1日增持比%"]))
        parts.append("")

    if five_day_stock_rows:
        latest_date = north_leaders.get("latest_date", "")
        window_label = f"（截至 {latest_date}）" if latest_date else ""
        parts.append(f"📅 北向持股变化前五（5日，按增持比排序）{window_label}")
        parts.append(fenced_table(five_day_stock_rows, ["代码", "名称", "持股占流通比%", "5日增持比%"]))
        parts.append("")

    if national_rows:
        parts.append(f"🛡 国家队持仓（{national.get('as_of', '季报')}，前8）")
        parts.append(fenced_table(national_rows, ["代码", "名称", "持股(亿股)", "占流通比%", "较上期"]))
        parts.append("")

    parts.append(f"🧱 核心板块（相对 {bench_name} 超额）")
    parts.append(fenced_table(core_rows, ["板块", "代码", "当日", "短期", "中期", "动作"]))
    parts.append("")
    parts.append("🎯 主题板块")
    parts.append(fenced_table(theme_rows, ["主题", "代码", "当日", "短期", "中期", "动作"]))
    parts.append("")
    parts.append("🔁 连续性")
    parts.append(fenced_table(streak_rows, ["板块", "连涨"]))
    parts.append("")
    parts.append("📝 交易解读：")
    parts.append(data["interpretation"])
    parts.append("")
    parts.append("⚠️ 风险提示：")
    parts.append("本简报只反映板块相对表现与资金轮动迹象，不构成投资建议。")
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