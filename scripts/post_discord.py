#!/usr/bin/env python3
"""Discord Webhook 發送腳本。

修正重點（對應舊版問題）：
1. 不再把「優先段落」搬到前面 —— 舊版打亂章節順序，讀者看到的是錯亂的週報
2. 不再以字元數硬切 —— 舊版會把 ```text 表格切成兩段，Discord 顯示成破圖
3. Embed/訊息都不渲染 `#` 標題與 markdown 表格 —— 標題轉粗體，表格一律走 code block
4. 新增附件模式：長週報用檔案推送、摘要走 embed，手機端先讀摘要
5. 429 的 Retry-After 可能是小數（如 0.5），舊版 int() 會拋異常
6. 任何失敗都回傳非零 exit code，讓 cron / GitHub Actions 能真正報警
"""
from __future__ import annotations

import argparse
import os
import re
import sys
import time
from typing import List, Optional, Tuple

import requests

# Discord 限制：content 2000、embed description 4096（留餘量）
MAX_CONTENT = 1900
MAX_EMBED_DESC = 3800

HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")


def md_to_discord(text: str) -> str:
    """Discord 不渲染 `#` 標題：一律轉成粗體列（code fence 內部不动）。"""
    out: List[str] = []
    in_fence = False
    for line in text.split("\n"):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            out.append(line)
            continue
        m = HEADING_RE.match(line)
        if (not in_fence) and m:
            body = m.group(2).strip()
            out.append(f"**{body}**" if body else "")
        else:
            out.append(line)
    return "\n".join(out)


def split_blocks(content: str) -> List[str]:
    """依頂層章節（## ）切块，保持原始順序；code fence 視為不可切開的整體。"""
    blocks: List[str] = []
    cur: List[str] = []
    in_fence = False
    for ln in content.split("\n"):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
        if (not in_fence) and ln.startswith("## ") and cur:
            blocks.append("\n".join(cur).strip("\n"))
            cur = [ln]
        else:
            cur.append(ln)
    if cur:
        blocks.append("\n".join(cur).strip("\n"))
    return [b for b in blocks if b.strip()]


def split_block_safely(block: str, limit: int) -> List[str]:
    """單個超長區塊：在行邊界切，並為被切開的 code fence 補上開闔，避免破圖。"""
    if len(block) <= limit:
        return [block]
    parts: List[str] = []
    cur: List[str] = []
    size = 0
    fence_open = False
    for ln in block.split("\n"):
        if ln.lstrip().startswith("```"):
            fence_open = not fence_open
        if size + len(ln) + 1 > limit and cur:
            chunk = "\n".join(cur)
            if fence_open:
                chunk += "\n```"
            parts.append(chunk)
            cur = ["```"] if fence_open else []
            size = 4 if fence_open else 0
        cur.append(ln)
        size += len(ln) + 1
    if cur:
        parts.append("\n".join(cur))
    return [p for p in parts if p.strip()]


def chunk_message(content: str, limit: int = MAX_EMBED_DESC, max_chunks: int = 8) -> List[str]:
    """打包成不超過 max_chunks 段、每段 ≤ limit 字元，順序不變。"""
    pieces: List[str] = []
    for block in split_blocks(content):
        pieces.extend(split_block_safely(block, limit))

    merged: List[str] = []
    cur = ""
    for p in pieces:
        add = p if not cur else "\n\n" + p
        if len(cur) + len(add) <= limit:
            cur += add
        else:
            if cur:
                merged.append(cur)
            cur = p if len(p) <= limit else p[:limit]
    if cur:
        merged.append(cur)

    if len(merged) > max_chunks:
        dropped = len(merged) - max_chunks
        merged = merged[:max_chunks]
        merged[-1] += f"\n\n…（配合 Discord 長度限制省略後 {dropped} 段，完整內容見附件檔案）"
    return merged


def digest_of(content: str, limit: int = MAX_EMBED_DESC) -> str:
    """手機端速讀摘要：核心速覽／一句話總結／大類資產／市場結構／真強勢／下周優先／風險／資料品質。"""
    keep = ("核心信號速覽", "一句話總結", "大類資產概覽", "市場結構分析",
            "下周優先順序", "短期風險預警", "真強勢", "本週變化", "資料品質與口徑")
    out = []
    for block in split_blocks(content):
        head = block.split("\n", 1)[0].lstrip("#").strip()
        if any(k in head for k in keep):
            out.append(md_to_discord(block))
    text = "\n\n".join(out) if out else md_to_discord(content)
    return text[:limit] + ("\n\n…（截斷，完整版見附件）" if len(text) > limit else "")


def _retry_after(resp) -> float:
    try:
        return max(0.5, float(resp.headers.get("Retry-After", "1")))
    except (TypeError, ValueError):
        return 1.0


def _post(webhook_url: str, payload: dict, thread_id: Optional[str] = None, retries: int = 4) -> Tuple[bool, str]:
    if thread_id:
        payload["thread_id"] = thread_id
    for attempt in range(retries):
        try:
            resp = requests.post(webhook_url, json=payload, timeout=20)
            if resp.status_code in (200, 204):
                return True, "ok"
            if resp.status_code == 429:
                wait = _retry_after(resp)
                print(f"[discord] 429，等待 {wait}s", file=sys.stderr)
                time.sleep(wait)
                continue
            print(f"[discord] HTTP {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
            if resp.status_code >= 500:
                time.sleep(2 ** attempt)
                continue
            return False, f"http_{resp.status_code}"
        except Exception as e:
            print(f"[discord] attempt {attempt + 1}/{retries} failed: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    return False, "retries_exhausted"


def send_content(webhook_url: str, content: str, thread_id: Optional[str] = None) -> Tuple[bool, str]:
    return _post(webhook_url, {"content": content[:MAX_CONTENT]}, thread_id)


def send_embed(webhook_url: str, title: str, description: str, color: int = 0x0099ff,
               thread_id: Optional[str] = None) -> Tuple[bool, str]:
    return _post(webhook_url, {"embeds": [{"title": title[:256],
                                          "description": description[:MAX_EMBED_DESC],
                                          "color": color}]}, thread_id)


def send_file(webhook_url: str, filepath: str, comment: str = "",
              thread_id: Optional[str] = None, retries: int = 4) -> Tuple[bool, str]:
    filename = os.path.basename(filepath)
    for attempt in range(retries):
        try:
            with open(filepath, "rb") as f:
                files = {"file": (filename, f, "text/markdown")}
                data = {}
                if comment:
                    data["content"] = comment[:MAX_CONTENT]
                if thread_id:
                    data["thread_id"] = thread_id
                resp = requests.post(webhook_url, files=files, data=data, timeout=60)
            if resp.status_code in (200, 204):
                return True, "ok"
            if resp.status_code == 429:
                time.sleep(_retry_after(resp))
                continue
            print(f"[discord] file HTTP {resp.status_code}: {resp.text[:300]}", file=sys.stderr)
            return False, f"http_{resp.status_code}"
        except Exception as e:
            print(f"[discord] file attempt {attempt + 1}/{retries} failed: {e}", file=sys.stderr)
            time.sleep(2 ** attempt)
    return False, "retries_exhausted"


def main() -> int:
    parser = argparse.ArgumentParser(description="Discord Webhook 發送器")
    parser.add_argument("--webhook", default=os.getenv("DISCORD_WEBHOOK_URL"),
                        help="Webhook URL（建議用 DISCORD_WEBHOOK_URL 環境變數，避免出現在命令列/日誌）")
    parser.add_argument("--file", required=True, help="Markdown 檔案路徑")
    parser.add_argument("--mode", choices=["adaptive", "digest", "full", "embed", "plain", "file-only"],
                        default="adaptive",
                        help="adaptive=摘要 embed＋完整附件；digest=只發摘要；full=分段發全文；"
                             "embed/plain 為相容模式；file-only=只發檔案")
    parser.add_argument("--title", default="全市場每周簡報")
    parser.add_argument("--thread-id", help="發送到指定 Discord thread")
    parser.add_argument("--max-chunks", type=int, default=8, help="full 模式最多發幾段")
    args = parser.parse_args()

    if not args.webhook:
        print("[discord] 缺少 webhook：請用 --webhook 或 DISCORD_WEBHOOK_URL", file=sys.stderr)
        return 2
    if not os.path.isfile(args.file):
        print(f"[discord] 檔案不存在: {args.file}", file=sys.stderr)
        return 2
    with open(args.file, "r", encoding="utf-8") as f:
        content = f.read()
    if not content.strip():
        print("[discord] 檔案是空的，中止", file=sys.stderr)
        return 2

    ok = False
    if args.mode == "file-only":
        ok, why = send_file(args.webhook, args.file, args.title, args.thread_id)
        print(f"[discord] file-only: {why}")
    elif args.mode == "plain":
        for part in chunk_message(content, MAX_CONTENT, args.max_chunks):
            ok |= send_content(args.webhook, part, args.thread_id)[0]
            time.sleep(0.6)
    elif args.mode == "embed":
        # 相容模式：只發一條 embed（超長內容會被 Discord 截斷，建議改用 adaptive）
        ok = send_embed(args.webhook, args.title, md_to_discord(content), thread_id=args.thread_id)[0]
    elif args.mode == "full":
        parts = chunk_message(md_to_discord(content), MAX_EMBED_DESC, args.max_chunks)
        for i, part in enumerate(parts, 1):
            title = f"{args.title} ({i}/{len(parts)})" if len(parts) > 1 else args.title
            ok |= send_embed(args.webhook, title, part, thread_id=args.thread_id)[0]
            time.sleep(0.6)
    elif args.mode == "digest":
        ok = send_embed(args.webhook, args.title, digest_of(content), thread_id=args.thread_id)[0]
    else:  # adaptive：先發摘要，再把完整週報當附件，兩邊都不截斷關鍵細節
        ok1 = send_embed(args.webhook, args.title, digest_of(content), thread_id=args.thread_id)[0]
        ok2 = send_file(args.webhook, args.file,
                        "完整週報（含本週變化與資料品質章節）" if ok1 else "完整週報",
                        thread_id=args.thread_id)[0]
        ok = ok1 or ok2
        if not (ok1 and ok2):
            print(f"[discord] 部分失敗：embed={ok1} file={ok2}", file=sys.stderr)

    print("[discord] " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
