#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen

MAX_CONTENT = 1900


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit('Usage: post_to_discord.py path/to/report.md')

    webhook = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
    if not webhook:
        raise SystemExit('DISCORD_WEBHOOK_URL is not set')

    report_path = Path(sys.argv[1])
    text = report_path.read_text(encoding='utf-8').strip()
    if not text:
        raise SystemExit('report markdown is empty')

    # Discord message limit is 2000 chars; keep some headroom.
    if len(text) > MAX_CONTENT:
        text = text[:MAX_CONTENT - 20].rstrip() + '\n\n[内容过长，已截断]'

    payload = json.dumps({"content": text}, ensure_ascii=False).encode('utf-8')
    req = Request(
        webhook,
        data=payload,
        headers={"Content-Type": "application/json", "User-Agent": "pullback-scan-github-action/1.0"},
        method='POST',
    )
    with urlopen(req, timeout=30) as resp:
        body = resp.read().decode('utf-8', errors='replace')
        print(f'Discord webhook status={resp.status}')
        if body:
            print(body)


if __name__ == '__main__':
    main()
