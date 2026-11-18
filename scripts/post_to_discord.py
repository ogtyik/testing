#!/usr/bin/env python3
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError

MAX_RETRIES = 3
RETRY_DELAY = 2


def build_multipart(fields: dict[str, str], files: list[tuple[str, str, bytes]]) -> tuple[bytes, str]:
    """Discord webhook 带附件：payload_json 字段 + files[n] 多部分表单。"""
    import uuid
    boundary = '----ShelfScanBoundary' + uuid.uuid4().hex
    out = bytearray()
    for name, value in fields.items():
        out += f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode('utf-8')
    for idx, (name, filename, blob) in enumerate(files):
        out += (f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; '
                f'filename="{filename}"\r\nContent-Type: image/png\r\n\r\n').encode('utf-8')
        out += blob + b'\r\n'
    out += f'--{boundary}--\r\n'.encode('utf-8')
    return bytes(out), f'multipart/form-data; boundary={boundary}'


def post_discord(webhook: str, payload: dict, files: list[tuple[str, str, bytes]] | None = None) -> None:
    """Post Discord embed payload with retry on 429. files 非空时改用 multipart（可带截图）。"""
    import time

    if files:
        fields = {'payload_json': json.dumps(payload, ensure_ascii=False)}
        if payload.get('username'):
            fields['username'] = str(payload['username'])
        if payload.get('avatar_url'):
            fields['avatar_url'] = str(payload['avatar_url'])
        data, content_type = build_multipart(fields, files)
    else:
        data = json.dumps(payload, ensure_ascii=False).encode('utf-8')
        content_type = 'application/json'

    for attempt in range(1, MAX_RETRIES + 1):
        req = Request(
            webhook,
            data=data,
            headers={
                "Content-Type": content_type,
                "User-Agent": "pullback-scan-github-action/1.0"
            },
            method='POST',
        )
        try:
            with urlopen(req, timeout=30) as resp:
                body = resp.read().decode('utf-8', errors='replace')
                print(f"Discord webhook status={resp.status}")
                if body:
                    print(body)
                return
        except HTTPError as e:
            # 修（2026-11-10 晚三）：urlopen 遇 4xx/5xx 会抛 HTTPError，原来写在 with 里的
            # `if resp.status == 429` 与 `>= 400` 两段永远不会执行（死代码），
            # 限流时只会掉进下面的 except Exception，用 RETRY_DELAY*attempt 盲等，
            # 把 Discord 回的 retry_after（webhook 常见 5s+）整个浪费掉。
            try:
                body = e.read().decode('utf-8', errors='replace')
            except Exception:
                body = ''
            if e.code == 429:
                retry_after = float(RETRY_DELAY)
                try:
                    retry_after = float(json.loads(body).get('retry_after', retry_after))
                except Exception:
                    try:
                        hdr = (e.headers.get('Retry-After') if e.headers else None)
                        if hdr:
                            retry_after = float(hdr)
                    except Exception:
                        pass
                retry_after = max(1.0, min(retry_after, 60.0))
                if attempt < MAX_RETRIES:
                    print(f"Rate limited (429), waiting {retry_after}s... (attempt {attempt}/{MAX_RETRIES})")
                    time.sleep(retry_after)
                    continue
                raise SystemExit(f"Discord webhook rate limited after {MAX_RETRIES} attempts: {body[:200]}")
            print(f"Discord webhook error: status={e.code}, body={body[:300]}")
            if attempt < MAX_RETRIES:
                time.sleep(RETRY_DELAY * attempt)
                continue
            raise SystemExit(f"Discord webhook failed after {MAX_RETRIES} attempts: HTTP {e.code}")
        except Exception as e:
            if attempt < MAX_RETRIES:
                print(f"Attempt {attempt} failed: {e}, retrying in {RETRY_DELAY * attempt}s...")
                time.sleep(RETRY_DELAY * attempt)
            else:
                raise SystemExit(f"Discord webhook failed after {MAX_RETRIES} attempts: {e}")


def main() -> None:
    argv = sys.argv[1:]
    files_opt = None
    if '--files' in argv:
        i = argv.index('--files')
        files_opt = argv[i + 1]
        del argv[i:i + 2]
    if len(argv) != 1:
        raise SystemExit('Usage: post_to_discord.py <discord_embed_payload.json> [--files file1.png file2.png ...]')

    webhook = os.environ.get('DISCORD_WEBHOOK_URL', '').strip()
    if not webhook:
        raise SystemExit('DISCORD_WEBHOOK_URL is not set')

    payload_path = Path(argv[0])
    payload = json.loads(payload_path.read_text(encoding='utf-8'))

    attachments = []
    if files_opt:
        for idx, raw in enumerate(files_opt.split(',')[:5]):
            p = Path(raw.strip())
            if p.exists() and p.stat().st_size > 0:
                attachments.append((f'files[{idx}]', p.name, p.read_bytes()))
        print(f'attaching {len(attachments)} chart image(s)')

    post_discord(webhook, payload, attachments or None)
    print("Discord embed posted successfully")


if __name__ == '__main__':
    main()
