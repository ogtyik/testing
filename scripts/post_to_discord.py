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
    ap.add_argument("--link", default="", help="看板網址（有 Pages 時用這條）")
    ap.add_argument("--report-as-file", action="store_true",
                    help="榜單不貼進文字，改當 .md 附件送出（文字只留連結與提醒）")
    ap.add_argument("--note", default="建議用電腦開啟（日線圖與形態標記在手機上會擠）",
                    help="連結下方的提醒文字；傳空字串則不加")
    ap.add_argument("--summary", default="", help="一行摘要（例：假突破 353／回踩 271…）")
    ap.add_argument("--dry-run", action="store_true", help="不發網路，只印出訊息與附件計畫")
    ap.add_argument("--max-attach-mb", type=float, default=9.5)
    a = ap.parse_args()

    webhook = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook and not a.dry_run:
        raise SystemExit("DISCORD_WEBHOOK_URL is not set")

    report_path = Path(a.report)
    text = report_path.read_text(encoding="utf-8").strip() if report_path.exists() else ""

    limit = int(a.max_attach_mb * 1024 * 1024)
    files, notes = [], []

    def add_file(fp: Path):
        if not fp.exists():
            notes.append(f"附件不存在：{fp}")
            return
        blob = fp.read_bytes()
        if len(blob) > limit:
            zb = zipped(fp)
            if len(zb) <= limit:
                files.append((fp.name + ".zip", zb))
                notes.append(f"{fp.name} {len(blob)/1e6:.1f} MB 過大，改傳 zip（{len(zb)/1e6:.1f} MB）")
                return
            notes.append(f"{fp.name} 壓縮後仍 {len(zb)/1e6:.1f} MB > {a.max_attach_mb} MB，跳過附件")
            return
        files.append((fp.name, blob))

    if a.report_as_file:
        # 文字保持短：連結 + 提醒（+ 可選一行摘要），榜單整份當附件
        lines = []
        if a.link:
            lines.append(f"看板連結：<{a.link}>")
        if a.note:
            lines.append(a.note)
        if a.summary:
            lines.append(a.summary)
        msg = "\n".join(lines) if lines else (text[:MAX_CONTENT] or "掃描完成")
        add_file(report_path)
        text = msg
    else:
        if a.link:
            head = f"看板連結：<{a.link}>"
            if a.note:
                head += f"\n{a.note}"
            text = head + "\n\n" + text
            if a.attach:
                notes.append("已有 Pages 連結，略過 --attach")
        else:
            for p in a.attach:
                add_file(Path(p))

    if len(text) > MAX_CONTENT:
        text = text[:MAX_CONTENT - 20].rstrip() + "\n\n[內容過長，已截斷]"

    payload = {"content": text}
    if a.dry_run:
        print("DRY-RUN（未發送）  連結:", a.link or "(無)",
              "  附件:", ", ".join(n for n, _ in files) or "(無)")
        print("訊息全文:", text.replace("\n", " / "))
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
