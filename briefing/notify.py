# -*- coding: utf-8 -*-
"""美股盤前簡報 — Discord 推送（只發 briefing.html）"""
import mimetypes
from pathlib import Path

import requests

from . import config


def _mime_for(fp: Path) -> str:
    if fp.suffix == ".html":
        return "text/html; charset=utf-8"
    return mimetypes.guess_type(str(fp))[0] or "application/octet-stream"


def send_discord(files, title="🇺🇸 美股盤前簡報"):
    """推送簡報到 Discord。files = 要上傳的本地文件路徑列表。
    返回 (ok, detail)。webhook 未配置時返回 (False, '未配置')。
    """
    if not config.DISCORD_WEBHOOK_URL:
        return False, "未配置 DISCORD_WEBHOOK_URL"
    payload = {"username": "美股盤前簡報", "content": title}
    fs = [("file", (Path(f).name, open(f, "rb"), _mime_for(Path(f)))) for f in files]
    try:
        r = requests.post(config.DISCORD_WEBHOOK_URL, data=payload, files=fs, timeout=60)
        ok = r.status_code in (200, 204)
        detail = f"HTTP {r.status_code}" + ("" if ok else f": {r.text[:200]}")
        return ok, detail
    except Exception as e:
        return False, f"異常: {e}"
