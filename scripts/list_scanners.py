"""list_scanners — 印出 config 裡啟用的引擎（逗號分隔），給 run_all.sh 用。

2026-12-14：run_all.sh 原本硬編碼六個引擎，yaml 的 enabled:false 完全無效。現在
CI 的清單由 config 決定（唯一真源 = core/registry.py + scan_config.yaml）。

用法: python scripts/list_scanners.py [--config config/scan_config.yaml] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core import hermes_core as hc  # noqa: E402
from core import registry  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default="config/scan_config.yaml")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    names = registry.enabled_names(hc.load_config(a.config))
    if a.json:
        print(json.dumps({"scanners": names,
                          "labels": {n: registry.SCANNER_LABELS[n] for n in names}},
                         ensure_ascii=False))
    else:
        print(",".join(names))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
