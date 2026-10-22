#!/usr/bin/env python3
"""
US Sector Rotation - AI Independent Analysis (Nemotron-3-Ultra via NVIDIA API)
基於原始抓取數據（live_input.json）做獨立分析，作為與規則引擎並列的「第二意見」，
並把結果以「🤖 AI 獨立分析（第二意見）」段落插入基礎簡報（render_brief.py 輸出）。

設計原則：AI 是增強而非必需，任何失敗都不得中斷工作流。
- 成功：剝離規則引擎結論（headline/macro_headline/interpretation），只把純數據
  （大類資產/核心板塊/主題板塊/連續性/量價信號）送給 NVIDIA Nemotron（OpenAI 相容
  介面，streaming，啟用 thinking），生成獨立分析後插入「🪙 大類資產」之前。
- 失敗（未設定 NVIDIA_API_KEY / 未安裝 openai / 連線失敗 / 金鑰無效 401 /
  餘額不足 402 / 限流 429 / 數據檔讀取失敗 / 模型錯誤 等）：原封不動保留基礎簡報，
  程式以退出碼 0 正常結束，Discord 照常推送「目前設定的報告」。

用法：
    NVIDIA_API_KEY=xxx python3 scripts/ai_analysis.py \
        --data data/live_input.json \
        --brief output/brief.txt \
        --output output/brief.txt
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"

# 插入錨點：在「大類資產」區塊之前插入 AI 分析
ANCHOR_PREFIX = "🪙 大類資產"
SECTION_HEADER = "🤖 AI 獨立分析（第二意見）"

# live_input.json 中規則引擎產生的結論字段（給 AI 前必須剝離）
RULE_CONCLUSION_KEYS = ("headline", "macro_headline", "interpretation")

STATUS_WORDS = "強勢/改善/中性/偏弱/弱勢/鈍化/轉強/輪入/轉弱/整理"


def build_data_view(data: dict) -> str:
    """從 live_input.json 構造純數據視圖：剝離規則引擎結論，只留原始行情與量價數據。"""
    lines = []
    lines.append(f"報告日期：{data.get('report_date', '')}")
    lines.append(f"數據來源：{data.get('data_source', '')}")
    lines.append(f"說明：漲幅為相對 SPY 的單日超額報酬；5日/20日為狀態詞（{STATUS_WORDS}）；動作=基於狀態的觀察建議。")
    lines.append("")

    def table(title: str, rows: list[dict], cols: list[str], labels: list[str]) -> None:
        lines.append(f"【{title}】（{' '.join(labels)}）")
        for r in rows:
            lines.append(" ".join(str(r.get(c, "")).strip() for c in cols))
        lines.append("")

    table(
        "大類資產", data.get("macro_assets", []),
        ["資產", "代表", "漲幅", "5日", "20日", "動作"],
        ["資產", "代表", "漲幅", "5日", "20日", "動作"],
    )
    table(
        "核心板塊", data.get("core_sectors", []),
        ["板塊", "代碼", "漲幅", "5日", "20日", "動作"],
        ["板塊", "代碼", "漲幅", "5日", "20日", "動作"],
    )
    table(
        "主題板塊", data.get("theme_sectors", []),
        ["主題", "代碼", "漲幅", "5日", "20日", "動作"],
        ["主題", "代碼", "漲幅", "5日", "20日", "動作"],
    )

    streaks = data.get("streaks", [])
    if streaks:
        lines.append("【連續性】（連續跑贏 SPY 的板塊與天數）")
        for r in streaks:
            lines.append(f"{r.get('板塊', '')} {r.get('連續上漲天數', '')}天")
        lines.append("")

    volume_signals = data.get("volume_signals", {})
    if volume_signals:
        lines.append("【量價信號】（price_trend_pct=價格趨勢%，obv_trend_pct=量能趨勢%，volume_spike_ratio=量能突變倍數）")
        for sym, s in volume_signals.items():
            label = s.get("signal_label", s.get("signal", ""))
            lines.append(
                f"{sym}：價趨勢 {s.get('price_trend_pct', '')}%，量趨勢 {s.get('obv_trend_pct', '')}%，"
                f"量能突變 {s.get('volume_spike_ratio', '')} 倍，{label}"
            )
        lines.append("")

    return "\n".join(lines).strip()


def build_prompt(data_view: str, lang: str = "zh-Hant") -> str:
    """構造給模型的指令：基於純數據做獨立分析（不看規則引擎結論）。"""
    lang_instruction = {
        "zh-Hant": "使用繁體中文",
        "zh-Hans": "使用簡體中文",
    }.get(lang, "使用繁體中文")

    return (
        "你是一名獨立的美股板塊輪動分析師。以下是今日的原始行情與量價數據（純數據，不含任何既有分析結論）：\n"
        "\n"
        "---數據開始---\n"
        f"{data_view}\n"
        "---數據結束---\n"
        "\n"
        "請基於以上原始數據，獨立完成今日分析（作為與規則引擎並列的獨立第二意見），要求：\n"
        f"1. {lang_instruction}，語氣客觀，字數控制在 300–500 字以內；\n"
        "2. 結構化分點（每行以「- 」開頭），依次給出：\n"
        "   - 市場定性：今日市場處於何種狀態（如二八分化、防禦避險、普漲、普跌、有序輪動等），並簡述判斷依據；\n"
        "   - 資金態度：資金是在離場、內部輪動，還是風險偏好升溫，參考 HYG / TLT / IWM 及量價信號，並簡述依據；\n"
        "   - 強弱結構：最強與最弱的板塊 / 主題，以及值得注意的背離或量價異動；\n"
        "   - 關鍵觀察位：後市需盯緊的指標或支撐壓力位；\n"
        "   - 風險提示：數據中浮現的主要風險信號。\n"
        "3. 漲幅為相對 SPY 的單日超額報酬；5日/20日 狀態詞含義：強勢/改善=中線佔優，中性/偏弱/弱勢=中線欠佳，"
        "轉強/輪入=短線啟動，鈍化/轉弱=短線動能衰竭；\n"
        "4. 只基於數據做客觀獨立分析，不得給出具體買賣建議，不得編造數據中沒有的數字，"
        "結論允許與規則引擎不同（這是獨立第二意見）。"
    )


def call_nemotron(prompt: str, api_key: str, model: str, base_url: str,
                  timeout: int, max_tokens: int) -> str:
    """呼叫 NVIDIA Nemotron API（streaming），返回最終 content 文本。

    與使用者提供的官方範例一致：temperature=1、top_p=0.95、enable_thinking=True。
    reasoning_content 為思維過程，不寫入最終分析；任何異常向上拋出，由呼叫方降級。
    """
    from openai import OpenAI

    client = OpenAI(api_key=api_key, base_url=base_url, timeout=timeout)

    stream = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=1,
        top_p=0.95,
        max_tokens=max_tokens,
        extra_body={"chat_template_kwargs": {"enable_thinking": True}},
        stream=True,
    )

    parts: list[str] = []
    for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if delta is None:
            continue
        content = getattr(delta, "content", None)
        if content is not None:
            parts.append(content)

    content = "".join(parts).strip()
    if not content:
        raise RuntimeError("Model returned empty content (only reasoning or no output)")
    return content


def clean_ai_content(content: str) -> str:
    """清理模型輸出：
    1. 去掉模型自帶的段落標題行（腳本會統一插入標題），避免重複；
    2. 移除替換字符（U+FFFD）與 emoji 變體選擇符（U+FE0F）等異常字符。
    """
    lines = [ln for ln in content.strip().split("\n")]
    if lines and any(k in lines[0] for k in (
        "AI 輔助分析總結", "AI 辅助分析总结", "AI 獨立分析", "AI 独立分析",
    )):
        lines = lines[1:]
    lines = [ln.replace("\ufffd", "").replace("\ufe0f", "").strip() for ln in lines]
    return "\n".join(lines).strip()


def merge_ai_section(base_text: str, ai_content: str) -> str:
    """把 AI 分析段落插入「🪙 大類資產」之前；找不到錨點時附加到文末。"""
    cleaned = clean_ai_content(ai_content)
    if not cleaned:
        raise RuntimeError("AI content empty after cleaning")
    section = f"{SECTION_HEADER}：\n{cleaned}"
    sections = [s.strip("\n") for s in base_text.split("\n\n")]
    for i, s in enumerate(sections):
        if s.startswith(ANCHOR_PREFIX):
            sections.insert(i, section)
            return "\n\n".join(sections)
    # 錨點不存在：附加到文末（保留原結尾，如風險提示）
    return base_text.rstrip("\n") + "\n\n" + section + "\n"


def fallback_write(out_path: Path, brief_bytes: bytes, reason: str) -> None:
    """AI 不可用時：以二進位原封不動輸出基礎簡報，工作流照常繼續（退出碼 0）。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(brief_bytes)
    print(f"[FALLBACK] {reason} → 輸出保留原簡報：{out_path}", file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="AI 獨立分析：基於原始數據生成第二意見並插入簡報（任何失敗都保留原簡報，不中斷工作流）"
    )
    ap.add_argument("--data", required=True, help="結構化數據 JSON（build_market_data.py 輸出 live_input.json）")
    ap.add_argument("--brief", required=True, help="基礎簡報路徑（render_brief.py 輸出）")
    ap.add_argument("--output", required=True, help="輸出路徑（成功=含 AI 獨立分析的增強版；失敗=與基礎簡報相同）")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="NVIDIA API 模型名稱")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OpenAI 相容 base_url")
    ap.add_argument("--lang", choices=["zh-Hant", "zh-Hans"], default="zh-Hant", help="AI 分析語言")
    ap.add_argument("--timeout", type=int, default=180, help="API 請求超時（秒）")
    ap.add_argument("--max-tokens", type=int, default=16384, help="API 最大生成 token 數")
    args = ap.parse_args()

    out_path = Path(args.output)

    # ── 讀取基礎簡報（任何失敗都降級，保證工作流不中斷）──
    try:
        brief_bytes = Path(args.brief).read_bytes()
    except Exception as e:
        fallback_write(out_path, b"", f"讀取基礎簡報失敗：{e}")
        return
    brief_text = brief_bytes.decode("utf-8")

    api_key = os.environ.get("NVIDIA_API_KEY", "").strip()

    # ── 前置條件：缺金鑰 → 直接降級 ──
    if not api_key:
        fallback_write(out_path, brief_bytes, "未設定環境變數 NVIDIA_API_KEY")
        return

    # ── 前置條件：缺 openai 套件 → 直接降級 ──
    try:
        import openai  # noqa: F401
    except ImportError:
        fallback_write(out_path, brief_bytes, "未安裝 openai 套件")
        return

    # ── 讀取數據檔並構造純數據視圖 ──
    try:
        data = json.loads(Path(args.data).read_bytes().decode("utf-8"))
    except Exception as e:
        fallback_write(out_path, brief_bytes, f"讀取數據檔失敗：{e}")
        return

    data_view = build_data_view(data)
    if not data_view:
        fallback_write(out_path, brief_bytes, "數據視圖為空（數據檔缺少行情欄位）")
        return

    # ── 呼叫模型：連線類錯誤重試一次；401/402/403 類錯誤不重試 ──
    prompt = build_prompt(data_view, args.lang)
    last_err: Exception | None = None
    for attempt in range(2):
        try:
            ai_content = call_nemotron(
                prompt, api_key, args.model, args.base_url, args.timeout, args.max_tokens
            )
            merged = merge_ai_section(brief_text, ai_content)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(merged, encoding="utf-8")
            print(f"[OK] AI 獨立分析已生成並寫入 {out_path}")
            return
        except Exception as e:  # noqa: BLE001 - 任何失敗都降級，保證工作流不中斷
            last_err = e
            status = getattr(e, "status_code", None)
            if status is None:
                status = getattr(e, "status", None)
            if status in (401, 402, 403) or attempt == 1:
                break
            print(f"[WARN] AI 呼叫失敗（{e}），3 秒後重試...", file=sys.stderr)
            time.sleep(3)

    fallback_write(out_path, brief_bytes, f"AI 呼叫失敗：{last_err}")


if __name__ == "__main__":
    main()
