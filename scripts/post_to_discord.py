#!/usr/bin/env python3
"""
Post text file to Discord webhook with smart chunking, retry, and rate-limit handling.
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


MAX_CONTENT = 1900  # Discord limit is 2000, leave margin
MAX_RETRIES = 3
BASE_DELAY = 2  # seconds


def chunk_text(text: str, limit: int = MAX_CONTENT) -> list[str]:
    """Split text into chunks under limit, preserving line boundaries."""
    chunks = []
    current = []
    current_len = 0

    for line in text.splitlines():
        add_len = len(line) + (1 if current else 0)  # +1 for newline
        if current and current_len + add_len > limit:
            chunks.append("\n".join(current))
            current = [line]
            current_len = len(line)
        else:
            current.append(line)
            current_len += add_len

    if current:
        chunks.append("\n".join(current))

    return chunks or [""]


def post_chunk(webhook: str, content: str, part_num: int, total_parts: int) -> bool:
    """Post a single chunk with retry logic."""
    prefix = f"[第 {part_num}/{total_parts} 段] " if total_parts > 1 else ""
    payload = json.dumps({"content": prefix + content}, ensure_ascii=False).encode("utf-8")

    req = urllib.request.Request(
        webhook,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        },
        method="POST",
    )

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                print(f"  ✅ Discord webhook status={resp.status} part={part_num}/{total_parts}")
                return True
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            print(f"  ❌ HTTP {e.code} part={part_num}/{total_parts}: {body}", file=sys.stderr)
            if e.code == 429:  # Rate limited
                retry_after = e.headers.get("Retry-After")
                wait = int(retry_after) + 1 if retry_after else BASE_DELAY * attempt
                print(f"  ⏳ Rate limited, waiting {wait}s...", file=sys.stderr)
                time.sleep(wait)
                continue
            if e.code >= 500:
                time.sleep(BASE_DELAY * attempt)
                continue
            return False  # Client error (400, 401, 403, 404) - don't retry
        except Exception as e:
            print(f"  ❌ Error part={part_num}/{total_parts}: {e}", file=sys.stderr)
            if attempt < MAX_RETRIES:
                time.sleep(BASE_DELAY * attempt)
            else:
                return False

    return False


def main():
    parser = argparse.ArgumentParser(description="Post file to Discord webhook")
    parser.add_argument("--webhook", required=True, help="Discord webhook URL")
    parser.add_argument("--file", required=True, help="Text file to post")
    parser.add_argument("--prefix", default="", help="Prefix for each message")
    args = parser.parse_args()

    webhook = args.webhook.strip()
    file_path = Path(args.file)

    if not webhook:
        print("❌ Webhook URL is empty", file=sys.stderr)
        sys.exit(1)

    if not file_path.exists():
        print(f"❌ File not found: {file_path}", file=sys.stderr)
        sys.exit(1)

    text = file_path.read_text(encoding="utf-8").strip()
    if not text:
        print("❌ File is empty", file=sys.stderr)
        sys.exit(1)

    # Prepend prefix to full text, then chunk
    full_text = (args.prefix + "\n" + text) if args.prefix else text
    chunks = chunk_text(full_text)

    print(f"📤 Posting {len(chunks)} chunk(s) to Discord...")
    success = True
    for idx, chunk in enumerate(chunks, 1):
        ok = post_chunk(webhook, chunk, idx, len(chunks))
        if not ok:
            success = False
            print(f"❌ Failed to post chunk {idx}/{len(chunks)}", file=sys.stderr)
        time.sleep(0.5)  # Be nice to Discord

    if success:
        print("✅ All chunks posted successfully")
        sys.exit(0)
    else:
        print("❌ Some chunks failed", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()