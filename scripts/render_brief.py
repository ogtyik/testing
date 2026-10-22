#!/usr/bin/env python3
"""
US Sector Rotation - Brief Renderer (Jinja2 版)
從 JSON 輸出固定寬度對齊的文字版簡報
支援：模板渲染、中文對齊、分類顯示
"""
import argparse
import json
import unicodedata
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape


TEMPLATES_DIR = Path(__file__).parent.parent / "templates"


def display_width(text: str) -> int:
    """計算字串顯示寬度（中文算 2，英文算 1）"""
    width = 0
    for ch in text:
        width += 2 if unicodedata.east_asian_width(ch) in {"W", "F"} else 1
    return width


def ljust_disp(text: str, width: int) -> str:
    """按顯示寬度左對齊填充"""
    pad = width - display_width(str(text))
    return str(text) + (" " * max(pad, 0))


def compact_label(kind: str, text: str) -> str:
    """板塊/主題名稱縮寫映射"""
    mapping = {
        "macro": {
            "高收益債": "高收債",
            "美股大盤": "大盤",
            "大型科技": "科技",
            "中國相關": "中國",
        },
        "core": {
            "公用事業": "公用",
            "必需消費": "必消",
            "原材料": "材料",
            "房地產": "房產",
            "通訊服務": "通訊",
            "非必需消費": "非必消",
        },
        "theme": {
            "比特幣概念": "比特幣",
            "生物科技": "生科",
            "太空概念": "太空",
            "網絡安全": "網安",
            "中概互聯網": "中概網",
            "清潔能源": "清能",
            "存儲概念": "存儲",
            "光通信": "光通",
            "人工智能": "AI",
            "半導體": "半導體",
            "半導體設備": "半導體裝",
            "雲計算": "雲計算",
            "機器人自動化": "機器人",
            "工業自動化": "工業自動",
            "基因組學": "基因組",
            "金融科技": "金融科技",
            "清潔能源": "清能",
            "太陽能": "太陽能",
            "鋰電池": "鋰電",
            "核電": "核電",
            "氫能": "氫能",
            "關鍵礦產": "關鍵礦",
            "數據中心": "數據中心",
            "5G通訊": "5G",
            "太空概念": "太空",
            "宇航國防": "宇航國防",
            "元宇宙/VR": "元宇宙",
            "水資源": "水資源",
        },
    }
    return mapping.get(kind, {}).get(text, text)


def prepare_data(data: dict) -> dict:
    """預處理：名稱縮寫、欄位重命名（冪等：已處理過的資料不再重覆處理）"""
    # 大類資產名稱縮寫 + 重命名欄位
    for row in data.get("macro_assets", []):
        # 只有在尚未處理過時才處理（檢查舊鍵是否存在、新鍵是否不存在）
        if "資產群" in row and "資產" not in row:
            row["資產"] = compact_label("macro", row.get("資產群", ""))
        if "代表" not in row:
            row["代表"] = row.get("代表", "")
        # 重命名欄位（僅當舊鍵存在時）
        if "短期" in row and "5日" not in row:
            row["5日"] = row.pop("短期")
        if "中期" in row and "20日" not in row:
            row["20日"] = row.pop("中期")
        if "當日" in row and "漲幅" not in row:
            row["漲幅"] = row.pop("當日")
    # 核心板塊名稱縮寫 + 重命名欄位
    for row in data.get("core_sectors", []):
        if "板塊" in row and "板塊_orig" not in row:
            # 保留原名以供參考，避免重覆縮寫
            row["板塊_orig"] = row["板塊"]
            row["板塊"] = compact_label("core", row["板塊"])
        if "短期" in row and "5日" not in row:
            row["5日"] = row.pop("短期")
        if "中期" in row and "20日" not in row:
            row["20日"] = row.pop("中期")
        if "當日" in row and "漲幅" not in row:
            row["漲幅"] = row.pop("當日")
    # 主題板塊名稱縮寫 + 重命名欄位
    for row in data.get("theme_sectors", []):
        if "主題板塊" in row and "主題" not in row:
            row["主題"] = compact_label("theme", row.get("主題板塊", ""))
        if "短期" in row and "5日" not in row:
            row["5日"] = row.pop("短期")
        if "中期" in row and "20日" not in row:
            row["20日"] = row.pop("中期")
        if "當日" in row and "漲幅" not in row:
            row["漲幅"] = row.pop("當日")
    # 連續性名稱縮寫（僅處理未處理過的）
    for row in data.get("streaks", []):
        if "板塊" in row and "板塊_orig" not in row:
            row["板塊_orig"] = row["板塊"]
            row["板塊"] = compact_label("theme", compact_label("core", row["板塊"]))
    return data


# 主題分類顯示名稱映射（供模板使用）
CAT_DISPLAY = {
    "ai_hardtech": "🤖 AI / 硬科技",
    "robotics": "🤖 機器人/自動化",
    "biotech": "🧬 生物醫藥創新",
    "crypto_fintech": "₿ 加密/金融科技",
    "china_geo": "🇨🇳 中概/地緣",
    "energy_transition": "⚡ 能源轉型",
    "digital_infra": "🏗️ 數據中心/數位基建",
    "space_defense": "🚀 太空/國防",
    "metaverse": "🕶️ 元宇宙/VR",
    "water_infra": "💧 水資源/基建",
    "other": "📦 其他",
}


def load_json(path: Path) -> dict:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True, help="輸入 JSON 路徑")
    ap.add_argument("--output", required=True, help="輸出 brief.txt 路徑")
    ap.add_argument("--template", default="brief.j2", help="Jinja2 模板名稱")
    args = ap.parse_args()

    # 載入數據
    data = load_json(Path(args.input))
    data = prepare_data(data)

    # 載入文案生成模組
    import sys
    sys.path.insert(0, str(Path(__file__).parent))
    from generate_narrative import generate_narrative

    with (Path(__file__).parent.parent / "config" / "sectors.yaml").open("r", encoding="utf-8") as f:
        import yaml
        sectors_cfg = yaml.safe_load(f)

    narrative = generate_narrative(data, sectors_cfg)

    # 渲染模板
    env = Environment(
        loader=FileSystemLoader(TEMPLATES_DIR),
        autoescape=select_autoescape(),
        trim_blocks=True,
        lstrip_blocks=True,
    )
    # 註冊自定義過濾器
    env.filters["ljust_disp"] = ljust_disp

    template = env.get_template(args.template)
    # 合併數據：narrative 優先（動態生成），但不覆蓋 data 中的結構化欄位
    render_ctx = {**data, **narrative, "cat_display": CAT_DISPLAY}
    text = template.render(**render_ctx)

    # 輸出
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(text, encoding="utf-8")
    print(f"[OK] Rendered brief to {out_path}")


if __name__ == "__main__":
    main()