#!/usr/bin/env python3
"""post_to_discord — 把掃描總榜（markdown）與可雙擊的單檔看板发到 Discord webhook。

用法:
  python scripts/post_to_discord.py reports/combined_top.md
  python scripts/post_to_discord.py reports/combined_top.md --attach site/board-standalone.html
  可選: --max-attach-mb 9.5   （超過先試 zip，再超過就跳過附件並說明）

Discord webhook 限制：content ≤ 2000 字元；附件大小約 10 MB（這裡預設留 9.5 MB 安全邊際）。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import uuid
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

MAX_CONTENT = 1900
UA = "us-all-scanner-github-action/1.0"


def post_json(webhook: str, payload: dict) -> int:
    req = Request(webhook, data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                  headers={"Content-Type": "application/json", "User-Agent": UA}, method="POST")
    with urlopen(req, timeout=60) as resp:
        body = resp.read().decode("utf-8", errors="replace")
        print(f"Discord(JSON) status={resp.status}")
        if body:
            print(body[:400])
        return resp.status


def post_multipart(webhook: str, payload: dict, files: list[tuple[str, bytes]]) -> int:
    b = uuid.uuid4().hex
    parts = []
    parts.append(f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\n"
                 f"Content-Type: application/json\r\n\r\n{json.dumps(payload, ensure_ascii=False)}\r\n".encode())
    for i, (name, blob) in enumerate(files):
        head = (f"--{b}\r\nContent-Disposition: form-data; name=\"files[{i}]\"; filename=\"{name}\"\r\n"
                f"Content-Type: application/octet-stream\r\n\r\n").encode()
        parts.append(head + blob + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    body = b"".join(parts)
    req = Request(webhook, data=body,
                  headers={"Content-Type": f"multipart/form-data; boundary={b}", "User-Agent": UA},
                  method="POST")
    with urlopen(req, timeout=180) as resp:
        print(f"Discord(multipart {len(files)} 附件, {len(body)/1e6:.2f} MB) status={resp.status}")
        out = resp.read().decode("utf-8", errors="replace")
        if out:
            print(out[:400])
        return resp.status


def zipped(path: Path) -> bytes:
    tmp = path.with_suffix(path.suffix + ".zip")
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        zf.write(path, path.name)
    blob = tmp.read_bytes()
    os.remove(tmp)
    return blob


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("report", help="reports/combined_top.md")
    ap.add_argument("--attach", action="append", default=[], help="要一起傳的檔案（可重複）")
    ap.add_argument("--link", default="", help="看板網址（有 Pages 時用這條，就不會傳附件）")
    ap.add_argument("--dry-run", action="store_true", help="不發網路，只印出訊息與附件計畫")
    ap.add_argument("--max-attach-mb", type=float, default=9.5)
    a = ap.parse_args()

    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook and not a.dry_run:
        raise SystemExit("DISCORD_WEBHOOK_URL is not set")

    text = Path(a.report).read_text(encoding="utf-8").strip()
    if not text:
        raise SystemExit("report markdown is empty")
    if len(text) > MAX_CONTENT:
        text = text[:MAX_CONTENT - 20].rstrip() + "\n\n[内容過長，已截斷]"

    limit = int(a.max_attach_mb * 1024 * 1024)
    files, notes = [], []
    if a.link:
        # 連結放最前面（截斷已做過，不會切到連結）；有連結就不帶附件，訊息也比較不會被 Discord 截
        text = f"看板連結：<{a.link}>\n\n" + text
        if a.attach:
            notes.append("已有 Pages 連結，略過附件")
    else:
        for p in a.attach:
            fp = Path(p)
            if not fp.exists():
                notes.append(f"附件不存在：{fp}")
                continue
            blob = fp.read_bytes()
            if len(blob) > limit:
                zb = zipped(fp)
                if len(zb) <= limit:
                    files.append((fp.name + ".zip", zb))
                    notes.append(f"{fp.name} {len(blob)/1e6:.1f} MB 過大，改傳 zip（{len(zb)/1e6:.1f} MB）")
                    continue
                notes.append(f"{fp.name} 壓縮後仍 {len(zb)/1e6:.1f} MB > {a.max_attach_mb} MB，跳過附件")
                continue
            files.append((fp.name, blob))

    payload = {"content": text}
    if a.dry_run:
        print("DRY-RUN（未發送）  連結:", a.link or "(無)",
              "  附件:", ", ".join(n for n, _ in files) or "(無)")
        print("訊息開頭:", text[:220].replace("\n", " / "))
    else:
        try:
            if files:
                post_multipart(webhook, payload, files)
            else:
                post_json(webhook, payload)
        except Exception as exc:  # noqa: BLE001
            print(f"::error::Discord 發送失敗：{exc!r}")
    for n in notes:
        print("note:", n)
    if files and not any(n.startswith("Discord") for n in notes):
        print(f"已附 {len(files)} 個檔案：" + ", ".join(n for n, _ in files))


if __name__ == "__main__":
    main()
