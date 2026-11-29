#!/usr/bin/env python3
"""
US Sector Rotation - Discord Webhook Sender

【本版修正】
1. 舊版 MAX_EMBEDS=10 會靜默丟掉排不進去的區塊。11-25 那份簡報切出 17 個 section，
   embed 裝到「水資源/基建」就 break → 太空/國防、元宇宙、水資源、連續性、
   交易解讀、風險提示全部不見，而且沒有任何提示。
   現在：超過 10 個 embed 會自動分成多則訊息發送，永不靜默截斷。
2. 舊版把 ```text 從 embed description 裡拔掉 → 對齊好的表格在 Discord 用比例字體渲染，
   整個歪掉。現在保留 ```text 圍欄，表格維持等寬。
3. webhook 預設從環境變數讀取（不再強制把 secret 放到 command line）。
4. 429 處理修正：讀 Retry-After、有上限與總等待預算；非 2xx 一律由例外路徑處理
   （舊版 `if resp.status >= 400` 永遠不會觸發，urlopen 早就丟例外了）。
5. 新增 --fail-note：工作流失敗時也能發一條明確的失敗提醒，而不是靜默無訊息。

模式：embed（預設，結構化、等寬保留）／plain（分段純文字）／file（附件完整文字檔）。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

DISCORD_LIMIT = 2000          # 單則 content 上限
EMBED_DESC_LIMIT = 4096       # embed description 上限
EMBED_TITLE_LIMIT = 256
MAX_EMBEDS_PER_MESSAGE = 10   # 單則訊息的 embed 上限（超過 → 換一則，不是丟掉）
MAX_WAIT_ON_429 = 90          # 429 累計等待預算（秒）
SEND_ATTEMPTS = 3


def log(msg: str) -> None:
    print(msg, file=sys.stderr)


# ──────────────────────────────────────────────
# 切分
# ──────────────────────────────────────────────
def split_sections(text: str) -> list[str]:
    return [s.strip("\n") for s in text.strip().split("\n\n") if s.strip()]


def ensure_code_fence(body: str) -> str:
    """把 ```text 片段正規化為一個完整的 ```text 圍欄（Discord embed 內會等寬渲染）。"""
    cleaned = body.replace("```text", "").replace("```", "").strip("\n")
    if not cleaned:
        return body
    return f"```text\n{cleaned}\n```"


def wrap_body(body: str) -> str:
    """含 ``` 的區塊正規化為圍欄；其餘原樣（去掉 markdown 粗體之類 Discord 支援但不穩定的標記）。"""
    if "```" in body:
        return ensure_code_fence(body)
    return body


def chunk_text(text: str, limit: int) -> list[str]:
    """按行組合成不超過 limit 的段，單行過長時硬切。"""
    out: list[str] = []
    cur = ""
    for line in text.split("\n"):
        candidate = line if not cur else cur + "\n" + line
        if len(candidate) <= limit:
            cur = candidate
            continue
        if cur:
            out.append(cur)
        while len(line) > limit:
            out.append(line[:limit])
            line = line[limit:]
        cur = line
    if cur:
        out.append(cur)
    return out or [""]


# ──────────────────────────────────────────────
# 送出
# ──────────────────────────────────────────────
def post(webhook: str, payload: dict, label: str) -> None:
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    waited = 0.0
    last_err: Exception | None = None
    for attempt in range(SEND_ATTEMPTS):
        req = urllib.request.Request(
            webhook,
            data=data,
            headers={"Content-Type": "application/json",
                     "User-Agent": "SectorBrief/2.0 (+github-actions)"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
                log(f"[OK] Discord {label}: status={resp.status}")
                return
        except urllib.error.HTTPError as e:
            body = ""
            try:
                body = e.read().decode("utf-8", errors="replace")[:300]
            except Exception:  # noqa: BLE001
                pass
            last_err = e
            log(f"[WARN] Discord {label}: HTTP {e.code} {body}")
            if e.code == 429:
                retry_after = float((e.headers or {}).get("Retry-After", "5"))
                if waited + retry_after > MAX_WAIT_ON_429:
                    break
                log(f"[WARN] 429，等待 {retry_after:.0f}s")
                time.sleep(retry_after)
                waited += retry_after
                continue
            if 400 <= e.code < 500:
                break   # 4xx（webhook 失效、內容被拒）重試通常沒用
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
            log(f"[WARN] Discord {label} 連線錯誤：{e}")
        if attempt < SEND_ATTEMPTS - 1:
            time.sleep(2 * (attempt + 1))
    raise last_err or RuntimeError("Discord webhook failed")


def build_embed(title: str, description: str, color: int, footer: str) -> dict:
    return {
        "title": title[:EMBED_TITLE_LIMIT],
        "description": description[:EMBED_DESC_LIMIT],
        "color": color,
        "footer": {"text": footer[:2048]},
        "timestamp": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
    }


def send_embed(webhook: str, text: str, footer: str, thread_id: str | None) -> None:
    sections = split_sections(text)
    colors = [0x0099FF, 0x2ECC71, 0x3498DB, 0x9B59B6, 0xE67E22, 0xE74C3C, 0xF39C12]

    embeds: list[dict] = []
    for i, section in enumerate(sections):
        lines = section.split("\n")
        title = lines[0].replace("```text", "").strip()[:EMBED_TITLE_LIMIT]
        body = wrap_body("\n".join(lines[1:]) if len(lines) > 1 else "")
        pieces = chunk_text(body, EMBED_DESC_LIMIT - 10) if body else [""]
        for k, piece in enumerate(pieces):
            suffix = f"（{k + 1}/{len(pieces)}）" if len(pieces) > 1 else ""
            embeds.append(build_embed(f"{title}{suffix}", piece or "（無內容）",
                                      colors[i % len(colors)], footer))

    # 一則訊息最多 10 個 embed；剩下的繼續發，不丟棄
    batches = [embeds[i:i + MAX_EMBEDS_PER_MESSAGE] for i in range(0, len(embeds), MAX_EMBEDS_PER_MESSAGE)]
    for b_idx, batch in enumerate(batches, 1):
        payload: dict = {"embeds": batch}
        if len(batches) > 1:
            payload["content"] = f"📄 簡報分段 {b_idx}/{len(batches)}"
        if thread_id:
            payload["thread_id"] = thread_id
        post(webhook, payload, f"embed part={b_idx}/{len(batches)}")


def send_plain(webhook: str, text: str) -> None:
    chunks = chunk_text(text, DISCORD_LIMIT)
    for i, chunk in enumerate(chunks, 1):
        payload = {"content": f"📄 {i}/{len(chunks)}\n{chunk}"} if len(chunks) > 1 else {"content": chunk}
        post(webhook, payload, f"plain part={i}/{len(chunks)}")


def send_file(webhook: str, file_path: Path, note: str) -> None:
    """用 multipart 上傳文字檔附件（長簡報最不失真的做法）。"""
    boundary = "----sectorbrief"
    content = file_path.read_bytes()
    safe = re.sub(rb"[^\x20-\x7e]", b"", file_path.name.encode("utf-8"))
    parts = [
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"payload\"\r\n\r\n"
        f"{json.dumps({'content': note[:DISCORD_LIMIT]}, ensure_ascii=False)}\r\n".encode("utf-8"),
        f"--{boundary}\r\nContent-Disposition: form-data; name=\"file\"; "
        f"filename=\"{safe.decode()}\"\r\nContent-Type: text/plain\r\n\r\n".encode("utf-8"),
        content + b"\r\n",
        f"--{boundary}--\r\n".encode("utf-8"),
    ]
    body = b"".join(parts)
    waited = 0.0
    last_err: Exception | None = None
    for attempt in range(SEND_ATTEMPTS):
        req = urllib.request.Request(
            webhook, data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}",
                     "User-Agent": "SectorBrief/2.0"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                resp.read()
                log(f"[OK] Discord file attach: status={resp.status}")
                return
        except urllib.error.HTTPError as e:
            last_err = e
            log(f"[WARN] Discord file: HTTP {e.code}")
            if e.code == 429:
                ra = float((e.headers or {}).get("Retry-After", "5"))
                if waited + ra <= MAX_WAIT_ON_429:
                    time.sleep(ra)
                    waited += ra
                    continue
            if 400 <= e.code < 500:
                break
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_err = e
        if attempt < SEND_ATTEMPTS - 1:
            time.sleep(2 * (attempt + 1))
    raise last_err or RuntimeError("Discord file upload failed")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--webhook", default=None,
                    help="Discord webhook URL；不給則讀環境變數 DISCORD_WEBHOOK_URL"
                         "（建議用環境變數，避免 secret 出現在命令列）")
    ap.add_argument("--file", required=True, help="要發送的 brief.txt")
    ap.add_argument("--mode", choices=["embed", "plain", "file"], default="embed")
    ap.add_argument("--thread-id", help="Discord Thread ID")
    ap.add_argument("--fail-note", default=None,
                    help="視為失敗提醒發送（不讀 --file 內容，只發這條）")
    args = ap.parse_args()

    webhook = args.webhook or os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
    if not webhook:
        log("[ERROR] 沒有 webhook（--webhook 或 DISCORD_WEBHOOK_URL）")
        return 1

    if args.fail_note:
        post(webhook, {"embeds": [build_embed("⚠️ 板塊輪動簡報生成失敗",
                                             args.fail_note[:EMBED_DESC_LIMIT], 0xE74C3C,
                                             "請檢查 GitHub Actions 的 Build Market Data 步驟")]},
             "fail-note")
        return 0

    path = Path(args.file)
    text = path.read_text(encoding="utf-8")
    footer = "美股板塊輪動簡報 · 僅供參考 · 不構成投資建議"

    if args.mode == "embed":
        send_embed(webhook, text, footer, args.thread_id)
    elif args.mode == "file":
        send_file(webhook, path, text.split("\n")[0][:DISCORD_LIMIT])
    else:
        send_plain(webhook, text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
