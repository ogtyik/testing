# -*- coding: utf-8 -*-
"""Discord Webhook 推送：把生成的简报（摘要 + 附件）发送到 Discord 频道。

用法（main.py 集成）：
    from briefing import notify
    ok = notify.send_discord(webhook_url, summary, [md_path, html_path])

说明：
- Discord Webhook 通过 HTTP POST JSON 或 multipart 发送消息；
- content 字段上限 2000 字符，超出部分会被截断；
- 附件支持 multipart/form-data 上传（文件名 + payload_json），上限 8MB；
- 本模块失败只记录日志并返回 False，不阻断简报生成主流程。
"""
from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Optional

import requests

from . import config

log = logging.getLogger("briefing.notify")

DISCORD_URL = config.DISCORD_WEBHOOK_URL
MAX_CONTENT = 2000


def build_summary(data: dict, md_text: str) -> str:
    """从简报正文提取摘要文本（前 2000 字符内的关键开头）。"""
    date = data.get("briefing_date", "-")
    head = md_text.strip().splitlines()
    # 保留：标题、数据时点、数据可用性提示、首个模块结论
    lines = []
    for line in head:
        s = line.strip()
        if not s:
            continue
        if s.startswith("## ") and lines:
            break  # 只取到第一个模块之前
        lines.append(s)
    body = "\n".join(lines)
    if len(body) > MAX_CONTENT:
        body = body[: MAX_CONTENT - 1] + "…"
    return f"📊 港股盘前简报 {date}\n\n{body}"


def _mime_for(fp: Path) -> str:
    """按扩展名给出附件 MIME 类型（Discord 里 HTML 附件可正确打开渲染）。"""
    ext = fp.suffix.lower()
    return {
        ".html": "text/html; charset=utf-8",
        ".md": "text/markdown; charset=utf-8",
        ".txt": "text/plain; charset=utf-8",
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".pdf": "application/pdf",
    }.get(ext, "application/octet-stream")


def send_discord(
    webhook_url: Optional[str],
    summary: str,
    files: list[Path],
) -> bool:
    """发送到 Discord（content + 附件）。失败返回 False（不抛异常）。"""
    if not webhook_url:
        log.info("DISCORD_WEBHOOK_URL 未配置，跳过 Discord 推送")
        return False
    payload: dict = {"content": summary[:MAX_CONTENT]}
    try:
        # 方式一：带文件附件的 multipart
        if files:
            multipart = {
                "payload_json": (None, json.dumps(payload, ensure_ascii=False), "application/json"),
            }
            for i, fp in enumerate(files):
                if fp.exists():
                    mime = _mime_for(fp)
                    multipart[f"files[{i}]"] = (fp.name, fp.read_bytes(), mime)
            r = requests.post(webhook_url, files=multipart, timeout=30)
            if r.status_code in (200, 204):
                log.info("Discord 推送成功（content+附件，%d 个文件）", len([f for f in files if f.exists()]))
                return True
            log.warning("Discord multipart 失败 HTTP %s: %s", r.status_code, r.text[:200])
        # 方式二：纯文本（无附件）
        r = requests.post(webhook_url, json=payload, timeout=30)
        if r.status_code in (200, 204):
            log.info("Discord 推送成功（纯文本）")
            return True
        log.warning("Discord 推送失败 HTTP %s: %s", r.status_code, r.text[:200])
        return False
    except Exception as e:  # noqa: BLE001
        log.warning("Discord 推送异常: %s", e)
        return False
