# -*- coding: utf-8 -*-
"""
Discord 推送。純標準庫。

用法
  python scripts/post_to_discord.py --text "訊息內容"
  python scripts/post_to_discord.py --fail-note "本輪失敗"
  python scripts/post_to_discord.py --text "..." --dry-run    # 只驗 payload 不發送

環境變數
  DISCORD_WEBHOOK_URL   頻道 webhook（Channel → Integrations → Webhooks）

為什麼用純文字而不是 embed
  Discord 只對訊息 content 保證自動 linkify，embed 的 title 在手機端點不開。
"""
import argparse
import json
import os
import sys
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except (AttributeError, ValueError):
        pass

LIMIT = 1900


def _post(url, payload):
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json", "User-Agent": "market-breadth-bot"},
    )
    with urllib.request.urlopen(req, timeout=20) as r:
        return r.status


def _chunks(text, size=LIMIT):
    out, buf = [], ""
    for line in text.splitlines(keepends=True):
        if len(buf) + len(line) > size:
            out.append(buf)
            buf = ""
        buf += line
    if buf:
        out.append(buf)
    return out or [""]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text")
    ap.add_argument("--fail-note")
    ap.add_argument("--webhook", default=os.environ.get("DISCORD_WEBHOOK_URL", ""))
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not args.text and not args.fail_note:
        print("nothing to send", file=sys.stderr)
        return 2

    if args.fail_note:
        # 一樣用純文字 content，理由見檔頭：embed 在手機端點不方便點開，
        # 失敗通知也可能夾帶 workflow run 連結，保持一致。
        payloads = [{"content": f"❌ {args.fail_note}"[:LIMIT]}]
    else:
        payloads = [{"content": c} for c in _chunks(args.text)]

    if args.dry_run:
        print(json.dumps(payloads, ensure_ascii=False, indent=1))
        return 0

    if not args.webhook:
        print("未設定 DISCORD_WEBHOOK_URL，跳過推送", file=sys.stderr)
        return 0

    for p in payloads:
        try:
            code = _post(args.webhook, p)
            print(f"discord {code}")
        except Exception as e:  # noqa: BLE001
            print(f"::warning::Discord 推送失敗：{e}")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())