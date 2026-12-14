#!/usr/bin/env python3
"""summary_line — 從 site/data/summary.json 產出一行摘要，給 Discord 訊息用。

用法: python scripts/summary_line.py [site/data/summary.json]
輸出例: 假突破／破底翻 353｜破底翻回踩（回調買點） 271｜VCP／杯柄 214｜雙頂雙底回調 135
"""
from __future__ import annotations

import json
import sys


def main() -> int:
    path = sys.argv[1] if len(sys.argv) > 1 else "site/data/summary.json"
    try:
        data = json.load(open(path, encoding="utf-8"))
    except Exception as exc:  # noqa: BLE001
        print(f"({path} 讀取失敗: {exc})", end="")
        return 0
    parts = []
    for v in (data.get("summary") or {}).values():
        parts.append(f"{v.get('label', '?')} {v.get('ranked_hits', 0)}")
    asof = (data.get("meta") or {}).get("as_of_trade_date", "")
    line = "｜".join(parts)
    if asof:
        line = f"数据日 {asof}：" + line
    print(line, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
