#!/usr/bin/env python3
"""
Discord 發送層：守著「靜默截斷」這個 bug。
舊版 MAX_EMBEDS=10 直接把排不進去的區塊丢掉（11-25 那份簡報的
太空/國防、元宇宙、水資源、連續性、交易解讀、風險提示全部消失且無提示）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import post_to_discord as ptd  # noqa: E402

SAMPLE = """📊 美股板塊輪動簡報｜2026-11-25
🗂 數據來源：test

🧭 一句話總結：
【普漲】測試。

🪙 大類資產
```text
資產   代表    漲幅
長債 TLT    +1.2%
```

🎯 主題板塊
```text
主題   代碼  漲幅
太空   ARKX  +1.0%
```

🔁 連續性
```text
板塊   天數
生科 7
```

📝 交易解讀：
這段很長""" + "\n行\n" * 400 + "\n⚠️ 風險提示：\n結尾。"


def collect_embeds(text):
    """重現 send_embed 的 embed 組裝邏輯（不發網路）。"""
    sections = ptd.split_sections(text)
    embeds = []
    for section in sections:
        lines = section.split("\n")
        title = lines[0].replace("```text", "").strip()
        body = ptd.wrap_body("\n".join(lines[1:]) if len(lines) > 1 else "")
        pieces = ptd.chunk_text(body, ptd.EMBED_DESC_LIMIT - 10) if body else [""]
        embeds.extend({"title": title, "description": piece} for piece in pieces)
    return embeds


def test_no_section_is_dropped():
    embeds = collect_embeds(SAMPLE)
    batches = [embeds[i:i + ptd.MAX_EMBEDS_PER_MESSAGE] for i in
               range(0, len(embeds), ptd.MAX_EMBEDS_PER_MESSAGE)]
    flat = [e for b in batches for e in b]
    assert len(flat) == len(embeds), "批次切分不该丢 embed"
    joined = "\n".join(f"{e['title']}\n{e['description']}" for e in flat)
    for probe in ("太空", "連續性", "風險提示", "這段很長", "生科 7"):
        assert probe in joined, f"{probe} 被丟掉了"


def test_code_fence_preserved_for_alignment():
    body = ptd.wrap_body("```\n資產  代表\n長債  TLT\n```")
    assert body.startswith("```text") and body.endswith("```")


def test_long_section_splits_instead_of_truncating():
    long_body = "\n".join(["x" * 60] * 200)
    pieces = ptd.chunk_text(long_body, 1000)
    assert len(pieces) > 1
    assert sum(len(p) for p in pieces) >= len(long_body) - 200  # 换行损耗可接受


def test_plain_mode_covers_everything():
    chunks = ptd.chunk_text(SAMPLE, ptd.DISCORD_LIMIT)
    assert "".join(chunks).replace("\n", "") == SAMPLE.replace("\n", "")
