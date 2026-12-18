"""registry — 七個掃描引擎的唯一登記表（single source of truth）。

過去新增一個引擎要改五處（run_all.sh 的預設清單、scanner_worker 的 SCANNER_MODULES、
combine 的 SCANNER_MODULES/SCANNER_LABELS、web/index.html 的 SC_ORDER/SC_LABEL），
2026-12-02 就因為漏了前端那處讓動量引擎「消失」了一整輪。現在只有這裡一份：

  · scanner_worker / combine / make_shards / scripts/list_scanners 直接 import；
  · combine 把 order/labels 寫進 results.json 的 meta，前端從 meta 讀（舊產物沒有
    meta 時前端仍用內建 fallback，不會變白板）。
"""
from __future__ import annotations

# name          : 引擎鍵（config/hits/marks 都用它）
# module        : import 路徑
# report_label  : 榜單/詳情用的長標籤（combine、combined_top.md）
# board_label   : 看板徽章/篩選用的短標籤（web）
# default_period: 該引擎自己的切片深度（worker 下載深度取所有引擎最大值）
# pool          : 預設股票池（2026-12-14 起只有 universe_a：data-share / ogtyik 唯一真源）
SCANNERS = [
    {"name": "fake_breakout", "module": "scanners.fake_breakout",
     "report_label": "假突破／破底翻", "board_label": "假突破/破底翻",
     "default_period": "8mo", "pool": "universe_a"},
    {"name": "pullback", "module": "scanners.pullback",
     "report_label": "破底翻回踩（回調買點）", "board_label": "回調買賣點",
     "default_period": "24mo", "pool": "universe_a"},
    {"name": "vcp", "module": "scanners.vcp",
     "report_label": "VCP／杯柄", "board_label": "VCP/杯柄",
     "default_period": "1y", "pool": "universe_a"},
    {"name": "head_shoulder", "module": "scanners.head_shoulder",
     "report_label": "雙頂雙底回調", "board_label": "雙頂雙底回調",
     "default_period": "8mo", "pool": "universe_a"},
    {"name": "momentum", "module": "scanners.momentum",
     "report_label": "動量回調買點", "board_label": "動量回調買點",
     "default_period": "2y", "pool": "universe_a"},
    {"name": "bottom_base", "module": "scanners.bottom_base",
     "report_label": "底部橫盤（歷史低點base）", "board_label": "底部橫盤/歷史低點base",
     "default_period": "5y", "pool": "universe_a"},
    {"name": "chanlun", "module": "scanners.chanlun",
     "report_label": "纏論結構（筆／線段／中樞／三買三賣／背馳）", "board_label": "纏論結構",
     "default_period": "2y", "pool": "universe_a"},
]

ORDER = [s["name"] for s in SCANNERS]
BY_NAME = {s["name"]: s for s in SCANNERS}
SCANNER_MODULES = {s["name"]: s["module"] for s in SCANNERS}
SCANNER_LABELS = {s["name"]: s["report_label"] for s in SCANNERS}
BOARD_LABELS = {s["name"]: s["board_label"] for s in SCANNERS}


def default_scanner_cfg() -> dict:
    """scan_config.yaml 缺檔時的 scanners 段預設值（enabled/period/pool）。"""
    return {s["name"]: {"enabled": True, "pool": s["pool"],
                        "period": s["default_period"], "adjust": None}
            for s in SCANNERS}


def enabled_names(cfg: dict) -> list[str]:
    """依 config 的 enabled 決定要跑哪些引擎（順序固定為 ORDER）。

    2026-12-14：這是「config 是唯一真源」的入口。CI 的 run_all.sh 與 worker 的
    --scanners 預設值都走這裡，yaml 裡把某個引擎設 enabled: false 就真的不跑。
    """
    sc = (cfg or {}).get("scanners") or {}
    out = []
    for name in ORDER:
        sub = sc.get(name) or {}
        if sub.get("enabled", True):
            out.append(name)
    return out
