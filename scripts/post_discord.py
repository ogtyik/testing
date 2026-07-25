#!/usr/bin/env python3
"""Discord Webhook 發送腳本 - 支援 Embed、Thread、MarkdownV2、分段發送、自動重試
優化：代碼塊表格、圖標美化、結構化展示
"""
import os
import sys
import json
import time
import argparse
import requests
from typing import Optional

MAX_MSG_LEN = 1900  # Discord 限制 2000，留餘量

# 實際輸出存在的關鍵字（用於優先分段）
PRIORITY_KEYWORDS = [
    "真強勢 (Rank ≥ 90)",   # 實際輸出的強弱勢列表
    "🟡 滯漲/回調板塊",
    "🔄 反轉候選",
    "### 🟢 短中期同步強",
    "### 🔴 量價配合派發",
    "### ⚠️ 量價背離警示",
    "## 🏆 真強勢",
    "## 🎯 核心信號速覽",
    "## 🧭 一句話總結",
    "## 🌍 大類資產概覽",
    "## 🧱 市場結構分析",
    "## 🔄 板塊輪動訊號",
    "## 📊 量價配合信號",
    "## ✅ 閱讀重點",
    "## 👀 下周優先順序",
    "## 📝 交易解讀",
    "## ⚠️ 數據缺失告警",
]

def split_message(content: str, max_len: int = MAX_MSG_LEN) -> list[str]:
    """將長訊息按段落分割，每段不超過 max_len，優先保證關鍵段落在第一條"""
    if len(content) <= max_len:
        return [content]

    paragraphs = content.split('\n\n')
    priority_blocks = []
    normal_blocks = []

    for para in paragraphs:
        block = para + '\n\n'
        is_priority = any(kw in para for kw in PRIORITY_KEYWORDS)
        if is_priority:
            priority_blocks.append(block)
        else:
            normal_blocks.append(block)

    parts = []
    current = ""

    # 先放優先塊
    for block in priority_blocks:
        if len(current) + len(block) > max_len:
            if current:
                parts.append(current.strip())
                current = ""
        if len(block) > max_len:
            for i in range(0, len(block), max_len):
                parts.append(block[i:i+max_len])
        else:
            current += block

    # 再放普通塊
    for block in normal_blocks:
        if len(current) + len(block) > max_len:
            if current:
                parts.append(current.strip())
                current = ""
        if len(block) > max_len:
            for i in range(0, len(block), max_len):
                parts.append(block[i:i+max_len])
        else:
            current += block

    if current:
        parts.append(current.strip())

    return parts


def send_message(webhook_url: str, content: str, thread_id: Optional[str] = None, retries: int = 3) -> bool:
    """發送單條訊息（支援 thread）"""
    payload = {'content': content}
    if thread_id:
        payload['thread_id'] = thread_id
    
    for attempt in range(retries):
        try:
            resp = requests.post(webhook_url, json=payload, timeout=10)
            if resp.status_code == 204:
                return True
            elif resp.status_code == 429:
                # Rate limited
                wait = int(resp.headers.get('Retry-After', 1))
                time.sleep(wait)
            else:
                print(f"Send failed: {resp.status_code} - {resp.text}")
        except Exception as e:
            print(f"Send attempt {attempt+1} failed: {e}")
        if attempt < retries - 1:
            time.sleep(2 ** attempt)
    return False


def send_embed(webhook_url: str, title: str, description: str, color: int = 0x0099ff, 
               fields: list = None, thread_id: Optional[str] = None, retries: int = 3) -> bool:
    """發送 Discord Embed"""
    embed = {
        'title': title[:256],
        'description': description[:4096] if description else None,
        'color': color,
    }
    if fields:
        embed['fields'] = fields[:25]
    
    payload = {'embeds': [embed]}
    if thread_id:
        payload['thread_id'] = thread_id
    
    for attempt in range(retries):
        try:
            resp = requests.post(webhook_url, json=payload, timeout=10)
            if resp.status_code == 204:
                return True
            elif resp.status_code == 429:
                wait = int(resp.headers.get('Retry-After', 1))
                time.sleep(wait)
            else:
                print(f"Embed send failed: {resp.status_code} - {resp.text}")
        except Exception as e:
            print(f"Embed send attempt {attempt+1} failed: {e}")
        if attempt < retries - 1:
            time.sleep(2 ** attempt)
    return False


def send_file(webhook_url: str, filepath: str, filename: str, thread_id: Optional[str] = None, retries: int = 3) -> bool:
    """發送檔案附件"""
    for attempt in range(retries):
        try:
            with open(filepath, 'rb') as f:
                files = {'file': (filename, f, 'text/markdown')}
                data = {}
                if thread_id:
                    data['thread_id'] = thread_id
                resp = requests.post(webhook_url, files=files, data=data, timeout=30)
                if resp.status_code == 204:
                    return True
                elif resp.status_code == 429:
                    wait = int(resp.headers.get('Retry-After', 1))
                    time.sleep(wait)
                else:
                    print(f"File send failed: {resp.status_code} - {resp.text}")
        except Exception as e:
            print(f"File send attempt {attempt+1} failed: {e}")
        if attempt < retries - 1:
            time.sleep(2 ** attempt)
    return False


def send_adaptive(webhook_url: str, content: str, thread_id: Optional[str] = None) -> bool:
    """自適應模式：短文用 embed，長文用分段 markdown"""
    if len(content) <= MAX_MSG_LEN:
        return send_embed(webhook_url, "全市場每周簡報", content, 0x0099ff, thread_id=thread_id)
    
    parts = split_message(content)
    all_ok = True
    for i, part in enumerate(parts):
        title = f"全市場每周簡報 ({i+1}/{len(parts)})" if len(parts) > 1 else "全市場每周簡報"
        ok = send_embed(webhook_url, title, part, 0x0099ff, thread_id=thread_id)
        if not ok:
            # Fallback to plain text
            ok = send_message(webhook_url, part, thread_id=thread_id)
        if not ok:
            all_ok = False
        time.sleep(0.5)  # 避免 rate limit
    return all_ok


def send_markdown(webhook_url: str, content: str, thread_id: Optional[str] = None) -> bool:
    """發送 Markdown 格式（Discord 支援）"""
    return send_message(webhook_url, content, thread_id=thread_id)


def main():
    parser = argparse.ArgumentParser(description="Discord Webhook 發送器")
    parser.add_argument("--webhook", required=True, help="Discord Webhook URL")
    parser.add_argument("--file", required=True, help="Markdown 檔案路徑")
    parser.add_argument("--mode", choices=["plain", "embed", "markdown", "adaptive"], 
                        default="adaptive", help="發送模式")
    parser.add_argument("--thread-id", help="Discord Thread ID (發送到指定 thread)")
    args = parser.parse_args()
    
    if not os.path.isfile(args.file):
        print(f"File not found: {args.file}")
        return 1
    
    with open(args.file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    if args.mode == "plain":
        ok = send_message(args.webhook, content, args.thread_id)
    elif args.mode == "embed":
        ok = send_embed(args.webhook, "全市場每周簡報", content, 0x0099ff, thread_id=args.thread_id)
    elif args.mode == "markdown":
        ok = send_markdown(args.webhook, content, args.thread_id)
    elif args.mode == "adaptive":
        ok = send_adaptive(args.webhook, content, args.thread_id)
    
    print(f"Discord response: {'OK' if ok else 'FAILED'}")
    return 0 if ok else 1


if __name__ == '__main__':
    import os
    sys.exit(main())