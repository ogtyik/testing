#!/usr/bin/env python3
"""
US Sector Rotation - Discord Webhook Sender
支援：Embed、Thread、MarkdownV2、分段發送、自動重試
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DISCORD_LIMIT = 2000  # Discord 單訊息字元限制
EMBED_LIMIT = 6000    # Embed description 限制
MAX_EMBEDS = 10       # 單次 webhook 最大 embed 數


def split_sections(text: str) -> list[str]:
    """按雙換行分割區塊"""
    return [s.strip("\n") for s in text.strip().split("\n\n") if s.strip()]


def chunk_sections(text: str, limit: int = DISCORD_LIMIT) -> list[str]:
    """將區塊組合成不超過 limit 的 chunks"""
    sections = split_sections(text)
    chunks = []
    current = ""
    for section in sections:
        candidate = section if not current else current + "\n\n" + section
        if len(candidate) <= limit:
            current = candidate
            continue
        if current:
            chunks.append(current)
        if len(section) > limit:
            # 單區塊過長，強制切分
            for i in range(0, len(section), limit):
                chunks.append(section[i:i+limit])
        else:
            current = section
    if current:
        chunks.append(current)
    return chunks or [""]


def build_embed(title: str, description: str, color: int = 0x0099FF) -> dict:
    """構建 Discord Embed"""
    return {
        "title": title[:256],
        "description": description[:EMBED_LIMIT],
        "color": color,
        "footer": {"text": "美股板塊輪動簡報 · 僅供參考"},
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    }


def post(webhook: str, payload: dict, part_label: str = "") -> None:
    """發送 webhook，支援重試"""
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        webhook,
        data=data,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 SectorBrief/1.0",
        },
        method="POST",
    )
    last_err = None
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                if resp.status >= 400:
                    raise urllib.error.HTTPError(req.full_url, resp.status, resp.reason, resp.headers, None)
                print(f"Discord webhook OK {part_label}: status={resp.status}")
                return
        except urllib.error.HTTPError as e:
            last_err = e
            body = e.read().decode("utf-8", errors="replace")
            print(f"Discord webhook HTTP {e.code} {part_label}: {body}", file=sys.stderr)
            if e.code == 429:  # Rate limited
                retry_after = float(e.headers.get("Retry-After", "5"))
                print(f"Rate limited, waiting {retry_after}s...", file=sys.stderr)
                time.sleep(retry_after)
                continue
            if 400 <= e.code < 500:
                break  # Client error, don't retry
        except urllib.error.URLError as e:
            last_err = e
            print(f"Discord webhook network error {part_label}: {e}", file=sys.stderr)
        time.sleep(2 * (attempt + 1))
    raise last_err or RuntimeError("Discord webhook failed")


def send_plain(webhook: str, text: str) -> None:
    """發送純文字訊息（分段）"""
    chunks = chunk_sections(text)
    for i, chunk in enumerate(chunks, 1):
        label = f"part={i}/{len(chunks)}" if len(chunks) > 1 else ""
        payload = {"content": chunk}
        post(webhook, payload, label)


def send_embed(webhook: str, text: str, thread_id: str | None = None) -> None:
    """發送 Embed 格式（適合長文、結構化展示）"""
    sections = split_sections(text)

    # 第一個 embed 放標題 + 一句話總結 + 大環境
    header_sections = sections[:3]  # title, headline, macro
    header_content = "\n\n".join(header_sections)
    embeds = [build_embed("📊 🇺🇸 美股板塊輪動簡報", header_content, 0x0099FF)]

    # 後續區塊每個一個 embed
    colors = [0x2ECC71, 0x3498DB, 0x9B59B6, 0xE67E22, 0xE74C3C, 0xF39C12]
    for i, section in enumerate(sections[3:]):
        if not section.strip():
            continue
        # 提取標題行
        lines = section.strip().split("\n")
        title = lines[0].replace("```text", "").replace("```", "").strip()
        content = "\n".join(lines[1:])[:EMBED_LIMIT]
        color = colors[i % len(colors)]
        embeds.append(build_embed(title, content, color))

        if len(embeds) >= MAX_EMBEDS:
            break

    payload = {"embeds": embeds}
    if thread_id:
        payload["thread_id"] = thread_id

    post(webhook, payload, "embed")


def send_markdown_v2(webhook: str, text: str) -> None:
    """發送 MarkdownV2 格式（Discord 不原生支援，這裡指代碼塊+粗體美化）"""
    # Discord 只支援基本 Markdown，這裡直接用代碼塊包裹表格部分
    # 已經在模板中處理，這裡只是普通發送
    send_plain(webhook, text)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--webhook", required=True)
    ap.add_argument("--file", required=True)
    ap.add_argument("--mode", choices=["plain", "embed", "markdown"], default="embed",
                    help="發送模式：plain=純文字分段, embed=Embed結構化, markdown=代碼塊美化")
    ap.add_argument("--thread-id", help="Discord Thread ID（在指定 thread 中發送）")
    args = ap.parse_args()

    text = Path(args.file).read_text(encoding="utf-8")

    if args.mode == "embed":
        send_embed(args.webhook, text, args.thread_id)
    elif args.mode == "markdown":
        send_markdown_v2(args.webhook, text)
    else:
        send_plain(args.webhook, text)


if __name__ == "__main__":
    main()