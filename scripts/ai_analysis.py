#!/usr/bin/env python3
"""
US Sector Rotation - AI Assisted Analysis (Nemotron-3-Ultra via NVIDIA API)
為已渲染的簡報（render_brief.py 輸出）追加「🤖 AI 輔助分析總結」段落。

設計原則：AI 是增強而非必需，任何失敗都不得中斷工作流。
- 成功：呼叫 NVIDIA Nemotron（OpenAI 相容介面，streaming），在「🪙 大類資產」之前
  插入 AI 總結段落，輸出增強版簡報。
- 失敗（未設定 NVIDIA_API_KEY / 未安裝 openai / 連線失敗 / 金鑰無效 401 /
  餘額不足 402 / 限流 429 / 模型錯誤 等）：原封不動保留基礎簡報，
  程式以退出碼 0 正常結束，Discord 照常推送「目前設定的報告」。

用法：
    NVIDIA_API_KEY=xxx python3 scripts/ai_analysis.py \
        --input output/brief.txt --output output/brief.txt
"""

import argparse
import os
import sys
import time
from pathlib import Path

DEFAULT_MODEL = "nvidia/nemotron-3-ultra-550b-a55b"
DEFAULT_BASE_URL = "https://integrate.api.nvidia.com/v1"

# 插入錨點：在「大類資產」區塊之前插入 AI 總結
ANCHOR_PREFIX = "🪙 大類資產"
SECTION_HEADER = "🤖 AI 輔助分析總結"


def build_prompt(brief_text: str, lang: str = "zh-Hant") -> str:
    """構造給模型的指令：基於簡報內容生成客觀總結"""
    lang_instruction = {
        "zh-Hant": "使用繁體中文",
        "zh-Hans": "使用簡體中文",
    }.get(lang, "使用繁體中文")

    return (
        "你是一名美股板塊輪動分析助手。以下是今日的美股板塊輪動簡報全文：\n"
        "\n"
        "---簡報開始---\n"
        f"{brief_text}\n"
        "---簡報結束---\n"
        "\n"
        "請基於簡報內容，輸出「AI 輔助分析總結」，要求：\n"
        f"1. {lang_instruction}，語氣客觀，字數控制在 300–500 字以內；\n"
        "2. 結構化輸出，使用簡短分點（每行以「- 」開頭），涵蓋以下面向：\n"
        "   - 市場定性：今日市場處於何種狀態（如二八分化、防禦避險、普漲、普跌、有序輪動等）；\n"
        "   - 資金態度：資金是在離場、內部輪動，還是風險偏好升溫，參考 HYG / TLT / IWM 等信號；\n"
        "   - 強弱結構：最強與最弱的板塊 / 主題，以及值得注意的背離或量價異動；\n"
        "   - 關鍵觀察位：後市需盯緊的指標或支撐壓力位；\n"
        "   - 風險提示：簡報中出現的主要風險信號。\n"
        "3. 只做客觀總結與歸納，不得給出具體買賣建議，不得編造簡報中沒有的數據；\n"
        f"4. 第一行輸出「{SECTION_HEADER}：」，後續為分點內容。"
    )


def call_nemotron(prompt: str, api_key: str, model: str, base_url: str,
                  timeout: int, max_tokens: int) -> str:
    """呼叫 NVIDIA Nemotron API（streaming），返回最終 content 文本。

    與使用者提供的官方範例一致：temperature=1、top_p=0.95、enable_thinking=True。
    reasoning_content 為思維過程，不寫入最終總結；任何異常向上拋出，由呼叫方降級。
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


def merge_ai_section(base_text: str, ai_content: str) -> str:
    """把 AI 總結段落插入「🪙 大類資產」之前；找不到錨點時附加到文末。"""
    section = f"{SECTION_HEADER}：\n{ai_content}"
    sections = [s.strip("\n") for s in base_text.split("\n\n")]
    for i, s in enumerate(sections):
        if s.startswith(ANCHOR_PREFIX):
            sections.insert(i, section)
            return "\n\n".join(sections)
    # 錨點不存在：附加到文末（保留原結尾，如風險提示）
    return base_text.rstrip("\n") + "\n\n" + section + "\n"


def fallback_write(out_path: Path, base_bytes: bytes, reason: str) -> None:
    """AI 不可用時：以二進位原封不動輸出基礎簡報，工作流照常繼續（退出碼 0）。"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(base_bytes)
    print(f"[FALLBACK] {reason} → 輸出保留原簡報：{out_path}", file=sys.stderr)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="AI 輔助分析：為簡報追加 AI 總結（任何失敗都保留原簡報，不中斷工作流）"
    )
    ap.add_argument("--input", required=True, help="基礎簡報路徑（render_brief.py 輸出）")
    ap.add_argument("--output", required=True, help="輸出路徑（成功=增強版；失敗=與輸入相同）")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="NVIDIA API 模型名稱")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL, help="OpenAI 相容 base_url")
    ap.add_argument("--lang", choices=["zh-Hant", "zh-Hans"], default="zh-Hant", help="AI 總結語言")
    ap.add_argument("--timeout", type=int, default=180, help="API 請求超時（秒）")
    ap.add_argument("--max-tokens", type=int, default=16384, help="API 最大生成 token 數")
    args = ap.parse_args()

    in_path = Path(args.input)
    out_path = Path(args.output)
    base_bytes = in_path.read_bytes()
    base_text = base_bytes.decode("utf-8")

    api_key = os.environ.get("NVIDIA_API_KEY", "").strip()

    # ── 前置條件：缺金鑰 → 直接降級 ──
    if not api_key:
        fallback_write(out_path, base_bytes, "未設定環境變數 NVIDIA_API_KEY")
        return

    # ── 前置條件：缺 openai 套件 → 直接降級 ──
    try:
        import openai  # noqa: F401
    except ImportError:
        fallback_write(out_path, base_bytes, "未安裝 openai 套件")
        return

    # ── 呼叫模型：連線類錯誤重試一次；401/402/403 類錯誤不重試 ──
    prompt = build_prompt(base_text, args.lang)
    last_err: Exception | None = None
    for attempt in range(2):
        try:
            ai_content = call_nemotron(
                prompt, api_key, args.model, args.base_url, args.timeout, args.max_tokens
            )
            merged = merge_ai_section(base_text, ai_content)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(merged, encoding="utf-8")
            print(f"[OK] AI 總結已生成並寫入 {out_path}")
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

    fallback_write(out_path, base_bytes, f"AI 呼叫失敗：{last_err}")


if __name__ == "__main__":
    main()
