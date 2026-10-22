#!/usr/bin/env python3
"""
US Sector Rotation - Market Data Builder
從 Nasdaq API 抓取歷史數據，計算相對強弱指標，輸出結構化 JSON
配置檔：config/assets.yaml, config/thresholds.yaml, config/sectors.yaml
輸出：data/live_input.json（供 render_brief.py 使用）

【重構要點】
1. 所有配置外部化（YAML）
2. 統一採用「相對 SPY」計算（含大類資產）
3. 只輸出結構化 JSON，文案生成交給 generate_narrative.py
4. 支援 correlation_filter（主題板塊去重）
5. 完善錯誤處理、重試、日誌
6. 新增：量價分析（OBV、量價背離、成交量異動）
"""
import argparse
import datetime as dt
import json
import statistics
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

import yaml

# 導入量價分析模組
from volume_analyzer import fetch_ohlcv, analyze_volume

# ──────────────────────────────────────────────
# 配置讀取
# ──────────────────────────────────────────────
CONFIG_DIR = Path(__file__).parent.parent / "config"

with (CONFIG_DIR / "assets.yaml").open("r", encoding="utf-8") as f:
    ASSETS_CFG = yaml.safe_load(f)

with (CONFIG_DIR / "thresholds.yaml").open("r", encoding="utf-8") as f:
    THRESH = yaml.safe_load(f)

with (CONFIG_DIR / "sectors.yaml").open("r", encoding="utf-8") as f:
    SECTORS_CFG = yaml.safe_load(f)

CORE_SECTORS = SECTORS_CFG["core_sectors"]
THEME_SECTORS = SECTORS_CFG["theme_sectors"]
MACRO_ASSETS = ASSETS_CFG["macro_assets"]
ASSETCLASS = ASSETS_CFG["asset_class"]

# 合併所有需抓取的 symbol（去重）
ALL_SYMBOLS = sorted(ASSETCLASS.keys())

# API 設定
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
BASE_HEADERS = {
    "User-Agent": UA,
    "Accept": "application/json",
    "Origin": "https://www.nasdaq.com",
    "Referer": "https://www.nasdaq.com/",
}

API_CFG = THRESH["api"]
ST_CFG = THRESH["short_term"]
MT_CFG = THRESH["mid_term"]
STREAK_CFG = THRESH["streak"]
CORR_CFG = THRESH["correlation_filter"]
BREADTH_CFG = THRESH["breadth"]
VOL_CFG = THRESH.get("volume_analysis", {})

# ──────────────────────────────────────────────
# 工具函數
# ──────────────────────────────────────────────
def log(msg: str, level: str = "INFO") -> None:
    """簡易日誌"""
    prefix = {"INFO": "[INFO]", "WARN": "[WARN]", "ERROR": "[ERROR]"}[level]
    print(f"{prefix} {msg}", file=sys.stderr)


def fetch_history(symbol: str, assetclass: str, days: int = API_CFG["history_days"]) -> list[tuple[str, float]]:
    """抓取單一標的歷史收盤價，返回 [(date_str, close), ...] 按日期升序"""
    fromdate = (dt.date.today() - dt.timedelta(days=API_CFG["from_date_offset_days"])).isoformat()
    params = urllib.parse.urlencode({
        "assetclass": assetclass,
        "fromdate": fromdate,
        "limit": str(days),
    })
    url = f"https://api.nasdaq.com/api/quote/{symbol}/historical?{params}"
    req = urllib.request.Request(url, headers=BASE_HEADERS)

    last_err = None
    for attempt in range(API_CFG["max_retries"]):
        try:
            with urllib.request.urlopen(req, timeout=API_CFG["timeout_seconds"]) as resp:
                payload = json.load(resp)
            break
        except Exception as e:
            last_err = e
            sleep_time = API_CFG["retry_backoff_base"] * (attempt + 1)
            log(f"Fetch {symbol} attempt {attempt+1}/{API_CFG['max_retries']} failed: {e}, retry in {sleep_time}s", "WARN")
            time.sleep(sleep_time)
    else:
        raise RuntimeError(f"抓取 {symbol} 失敗: {last_err}")

    # 檢查 payload 結構
    if not payload or payload.get("data") is None:
        log(f"{symbol}: API 回傳 data 為 None，跳過", "WARN")
        return []  # 返回空列表，讓上層決定如何處理

    rows = payload["data"]["tradesTable"]["rows"]
    if not rows:
        log(f"{symbol}: tradesTable rows 為空，跳過", "WARN")
        return []

    history = []
    for row in reversed(rows):
        close = float(str(row["close"]).replace(",", "").replace("$", ""))
        day = dt.datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat()
        history.append((day, close))

    if len(history) < API_CFG["min_history_points"]:
        raise ValueError(f"{symbol} 歷史數據不足: {len(history)} < {API_CFG['min_history_points']}")
    return history


def pct(new: float, old: float) -> float:
    return new / old - 1.0


def fmt_pct(value: float) -> str:
    return f"{value * 100:+.1f}%"


# ──────────────────────────────────────────────
# 狀態判定邏輯（從 thresholds.yaml 讀取閾值）
# ──────────────────────────────────────────────
def short_status(day_rel: float, rel5: float) -> str:
    """短期狀態：轉強、輪入、鈍化、轉弱、整理"""
    if day_rel >= ST_CFG["turn_strong"]["day_rel_min"] and rel5 >= ST_CFG["turn_strong"]["rel5_min"]:
        return "轉強"
    if day_rel >= ST_CFG["rotate_in"]["day_rel_min"] and rel5 >= ST_CFG["rotate_in"]["rel5_min"]:
        return "輪入"
    if day_rel <= ST_CFG["fade"]["day_rel_max"] and rel5 >= ST_CFG["fade"]["rel5_min"]:
        return "鈍化"
    if rel5 <= ST_CFG["turn_weak"]["rel5_max"] and day_rel <= ST_CFG["turn_weak"]["day_rel_max"]:
        return "轉弱"
    return "整理"


def mid_status(rel20: float) -> str:
    """中期狀態：強勢、改善、中性、偏弱、弱勢"""
    if rel20 >= MT_CFG["strong_min"]:
        return "強勢"
    if rel20 >= MT_CFG["improve_min"]:
        return "改善"
    if rel20 > -MT_CFG["neutral_max"]:
        return "中性"
    if rel20 > MT_CFG["weak_max"]:
        return "偏弱"
    return "弱勢"


def action_status(short: str, mid: str) -> str:
    """動作建議：根據 thresholds.yaml 中的 action_rules"""
    rules = THRESH["action_rules"]
    return rules.get(short, {}).get(mid, "觀察")


# ──────────────────────────────────────────────
# 核心計算
# ──────────────────────────────────────────────
def build_relative_row(label_key: str, label: str, symbol: str,
                       history_map: dict, spy_day: float, spy_5: float, spy_20: float) -> dict:
    """核心/主題板塊：相對 SPY 的單日/5日/20日收益率"""
    closes = [c for _, c in history_map[symbol]]
    day = pct(closes[-1], closes[-2]) - spy_day
    rel5 = pct(closes[-1], closes[-6]) - spy_5
    rel20 = pct(closes[-1], closes[-21]) - spy_20
    short = short_status(day, rel5)
    mid = mid_status(rel20)
    return {
        label_key: label,
        "代碼": symbol,
        "當日": fmt_pct(day),
        "短期": short,
        "中期": mid,
        "動作": action_status(short, mid),
        # 內部用欄位（不輸出到最終 JSON，供相關性計算用）
        "_day_rel": day,
        "_rel5": rel5,
        "_rel20": rel20,
        "_category": next((s.get("category", "unknown") for s in CORE_SECTORS + THEME_SECTORS if s["symbol"] == symbol), "unknown"),
    }


def build_macro_row(group: str, symbols: list[str], display: str,
                    history_map: dict, spy_day: float, spy_5: float, spy_20: float,
                    weights: list[float] | None = None) -> dict:
    """
    大類資產：統一採用「相對 SPY」計算（修正原版只用絕對收益）
    多標的加權平均（預設等權，支援 weights 配置）
    僅使用 history_map 中存在的 symbol，自動重新分配權重
    """
    # 過濾出有數據的 symbol
    valid_symbols = [(sym, w) for sym, w in zip(symbols, weights or [1.0]*len(symbols)) if sym in history_map]
    if not valid_symbols:
        raise ValueError(f"Macro group '{group}' 沒有可用的 symbol 數據")
    
    # 重新歸一化權重
    valid_sym_list, valid_w_list = zip(*valid_symbols)
    total_w = sum(valid_w_list)
    valid_w_list = [w / total_w for w in valid_w_list]
    
    day_rets, ret5_list, ret20_list = [], [], []
    for sym, w in zip(valid_sym_list, valid_w_list):
        closes = [c for _, c in history_map[sym]]
        day_rets.append((pct(closes[-1], closes[-2]) - spy_day) * w)
        ret5_list.append((pct(closes[-1], closes[-6]) - spy_5) * w)
        ret20_list.append((pct(closes[-1], closes[-21]) - spy_20) * w)

    day = sum(day_rets)
    ret5 = sum(ret5_list)
    ret20 = sum(ret20_list)

    short = short_status(day, ret5)
    mid = mid_status(ret20)
    return {
        "資產群": group,
        "代表": display,
        "當日": fmt_pct(day),
        "短期": short,
        "中期": mid,
        "動作": action_status(short, mid),
        # 內部用
        "_day_rel": day,
        "_rel5": ret5,
        "_rel20": ret20,
    }


def streak_vs_spy(symbol_hist: list[tuple[str, float]], spy_hist: list[tuple[str, float]]) -> int:
    """連續跑贏 SPY 天數（當日相對收益 > 0）
    
    修正：按日期對齊，僅比較雙方都有數據的交易日
    """
    sym_closes = {d: c for d, c in symbol_hist}
    spy_closes = {d: c for d, c in spy_hist}
    
    # 取共同的交易日，按日期降序排列
    common_dates = sorted(set(sym_closes.keys()) & set(spy_closes.keys()), reverse=True)
    if len(common_dates) < 2:
        return 0
    
    streak = 0
    for i in range(len(common_dates) - 1):
        d_today = common_dates[i]
        d_yesterday = common_dates[i + 1]
        sym_ret = pct(sym_closes[d_today], sym_closes[d_yesterday])
        spy_ret = pct(spy_closes[d_today], spy_closes[d_yesterday])
        if sym_ret > spy_ret:
            streak += 1
        else:
            break
    return streak


def core_breadth_summary(core_rows: list[dict]) -> str:
    """核心板塊廣度描述"""
    ups = sum(parse_pct_str(r["當日"]) > 0 for r in core_rows)
    downs = sum(parse_pct_str(r["當日"]) < 0 for r in core_rows)
    total = len(core_rows)
    if ups >= BREADTH_CFG["expansion_threshold"]:
        verdict = "核心板塊擴散"
    elif downs >= BREADTH_CFG["contraction_threshold"]:
        verdict = "核心板塊收斂"
    else:
        verdict = "核心板塊分化"
    return f"{verdict}（{ups}升/{downs}跌/{total}個）"


def parse_pct_str(value: str) -> float:
    """解析 '+2.5%' -> 0.025"""
    if not value or value == "-":
        return 0.0
    return float(value.replace("%", "").replace("+", "")) / 100.0


def sort_by_daily(rows: list[dict]) -> list[dict]:
    return sorted(rows, key=lambda x: parse_pct_str(x["當日"]), reverse=True)


# ──────────────────────────────────────────────
# 相關性過濾（主題板塊去重）
# ──────────────────────────────────────────────
def filter_correlated_themes(theme_rows: list[dict], history_map: dict) -> list[dict]:
    """
    計算主題板塊間 60 日滾動相關性，若 > 0.95 只保留動能較強者
    動能定義：20日相對 SPY 收益率（_rel20）
    
    修正：按日期對齊收益率序列（以 SPY 日期為基準），避免停牌導致錯位
    """
    if not CORR_CFG["enabled"] or len(theme_rows) < 2:
        return theme_rows

    # 只取有效數據的標的
    valid = [r for r in theme_rows if r.get("_rel20") is not None]
    if len(valid) < 2:
        return theme_rows

    symbols = [r["代碼"] for r in valid]
    
    # 以 SPY 的最近 60 個交易日為基準日期列表
    spy_hist = history_map.get("SPY", [])
    if len(spy_hist) < 61:
        log(f"SPY 歷史數據不足 60 日，跳過相關性過濾", "WARN")
        return theme_rows
    spy_dates = [d for d, _ in spy_hist[-60:]]
    
    # 為每個標的建立 日期->收盤價 映射，並按 SPY 日期對齊
    rets_map = {}
    for sym in symbols:
        hist = history_map.get(sym, [])
        if len(hist) < 30:
            continue
        # 建立日期->收盤價映射
        close_map = {d: c for d, c in hist}
        # 按 SPY 日期序列提取收盤價（缺失則跳過該日）
        aligned_closes = [close_map[d] for d in spy_dates if d in close_map]
        if len(aligned_closes) < 30:
            continue
        # 計算日收益率
        rets = [pct(aligned_closes[i], aligned_closes[i-1]) for i in range(1, len(aligned_closes))]
        rets_map[sym] = rets

    if len(rets_map) < 2:
        return theme_rows

    # 計算相關性矩陣
    import itertools
    to_remove = set()
    sym_list = list(rets_map.keys())
    for a, b in itertools.combinations(sym_list, 2):
        ra, rb = rets_map[a], rets_map[b]
        n = min(len(ra), len(rb))
        if n < 20:
            continue
        # Pearson 相關性 - 修正版
        mean_a = sum(ra[-n:]) / n
        mean_b = sum(rb[-n:]) / n
        # 正確的 Pearson 相關係數公式
        num = sum((ra[-n:][i] - mean_a) * (rb[-n:][i] - mean_b) for i in range(n))
        sum_sq_a = sum((ra[-n:][i] - mean_a) ** 2 for i in range(n))
        sum_sq_b = sum((rb[-n:][i] - mean_b) ** 2 for i in range(n))
        denom = (sum_sq_a * sum_sq_b) ** 0.5
        if denom > 0:
            corr = num / denom
            if corr > CORR_CFG["threshold"]:
                # 找到對應行，比較 _rel20
                row_a = next(r for r in valid if r["代碼"] == a)
                row_b = next(r for r in valid if r["代碼"] == b)
                weaker = a if row_a["_rel20"] < row_b["_rel20"] else b
                to_remove.add(weaker)
                log(f"Correlation filter: {a}-{b} corr={corr:.3f} > {CORR_CFG['threshold']}, removing {weaker}")

    filtered = [r for r in theme_rows if r["代碼"] not in to_remove]
    log(f"Theme sectors: {len(theme_rows)} -> {len(filtered)} after correlation filter")
    return filtered


# ──────────────────────────────────────────────
# 主流程
# ──────────────────────────────────────────────
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--output", required=True, help="輸出 JSON 路徑")
    args = ap.parse_args()

    # 1. 抓取所有歷史數據（收盤價 + OHLCV 用於量價分析）
    log(f"Fetching {len(ALL_SYMBOLS)} symbols...")
    history_map = {}
    ohlcv_map = {}
    volume_signals = {}
    failed_symbols = []
    for sym in ALL_SYMBOLS:
        try:
            # 抓取 OHLCV（含成交量）
            ohlcv = fetch_ohlcv(sym, ASSETCLASS[sym])
            if not ohlcv:
                failed_symbols.append(sym)
                continue
            
            # 存收盤價（兼容現有代碼）
            history_map[sym] = [(d["date"], d["close"]) for d in ohlcv]
            ohlcv_map[sym] = ohlcv
            
            # 計算量價信號（使用 thresholds.yaml 中的參數）
            vol_cfg = THRESH.get("volume_analysis", {})
            vol_result = analyze_volume(
                ohlcv,
                window=vol_cfg.get("obv_window", 20),
                spike_threshold=vol_cfg.get("spike_threshold", 1.5),
            )
            volume_signals[sym] = vol_result
            
            time.sleep(API_CFG["rate_limit_sleep"])
        except Exception as e:
            log(f"Failed to fetch {sym}: {e}", "ERROR")
            failed_symbols.append(sym)

    if failed_symbols:
        log(f"Failed to fetch {len(failed_symbols)} symbols: {failed_symbols}", "WARN")

    # 確保 SPY 存在
    if "SPY" not in history_map:
        raise RuntimeError("SPY 數據抓取失敗，無法計算基準")

    # 2. 計算 SPY 基準
    spy_hist = history_map["SPY"]
    spy_closes = [c for _, c in spy_hist]
    report_date = spy_hist[-1][0]
    spy_day = pct(spy_closes[-1], spy_closes[-2])
    spy_5 = pct(spy_closes[-1], spy_closes[-6])
    spy_20 = pct(spy_closes[-1], spy_closes[-21])
    log(f"Report date: {report_date}, SPY day={spy_day:.4f}, 5d={spy_5:.4f}, 20d={spy_20:.4f}")

    # 只處理有歷史數據的標的
    valid_symbols = set(history_map.keys())

    # 3. 核心板塊
    core_rows = sort_by_daily([
        build_relative_row("板塊", item["name"], item["symbol"], history_map, spy_day, spy_5, spy_20)
        for item in CORE_SECTORS
        if item["symbol"] in valid_symbols
    ])

    # 4. 主題板塊（先算完再做相關性過濾）
    theme_rows_raw = sort_by_daily([
        build_relative_row("主題板塊", item["name"], item["symbol"], history_map, spy_day, spy_5, spy_20)
        for item in THEME_SECTORS
        if item["symbol"] in valid_symbols
    ])
    theme_rows = filter_correlated_themes(theme_rows_raw, history_map)

    # 5. 大類資產（統一相對 SPY）
    macro_rows = sort_by_daily([
        build_macro_row(
            item["group"], item["symbols"], item["display"],
            history_map, spy_day, spy_5, spy_20,
            item.get("weights")
        )
        for item in MACRO_ASSETS
        if any(s in valid_symbols for s in item["symbols"])  # 只要組內有任一 symbol 可用即處理
    ])

    # 記錄被跳過的 macro 組
    for item in MACRO_ASSETS:
        available = [s for s in item["symbols"] if s in valid_symbols]
        missing = [s for s in item["symbols"] if s not in valid_symbols]
        if not available:
            group_name = item["group"]
            symbols_str = str(item["symbols"])
            log(f"Macro group '{group_name}' 全部 symbol 失敗: {symbols_str}，跳過", "WARN")
        elif missing:
            group_name = item["group"]
            missing_str = str(missing)
            available_str = str(available)
            log(f"Macro group '{group_name}' 部分 symbol 失敗: {missing_str}，僅用可用 symbol 計算: {available_str}", "WARN")

    # 6. 連續性
    streaks = []
    for item in CORE_SECTORS + THEME_SECTORS:
        if item["symbol"] not in valid_symbols:
            continue
        streak = streak_vs_spy(history_map[item["symbol"]], spy_hist)
        if streak >= STREAK_CFG["min_days_for_output"]:
            streaks.append({"板塊": item["name"], "連續上漲天數": streak})
    streaks.sort(key=lambda x: x["連續上漲天數"], reverse=True)

    # 7. 生成文案（委派給 generate_narrative）
    # 先準備數據（重命名鍵名，與 render_brief 一致）
    from render_brief import prepare_data
    data_for_narrative = {
        "core_sectors": core_rows,
        "theme_sectors": theme_rows,
        "macro_assets": macro_rows,
        "streaks": streaks,
        "report_date": report_date,
        "volume_signals": volume_signals,  # 新增：量價信號
    }
    data_for_narrative = prepare_data(data_for_narrative)
    from generate_narrative import generate_narrative
    narrative = generate_narrative(data_for_narrative, SECTORS_CFG)

    # 8. 組裝最終輸出（使用準備後的數據，包含漲幅欄位）
    def clean_rows(rows, keep_keys):
        return [{k: v for k, v in r.items() if k in keep_keys} for r in rows]

    # 使用已經準備好的數據（已經有漲幅、5日、20日欄位）
    core_prepared = data_for_narrative["core_sectors"]
    theme_prepared = data_for_narrative["theme_sectors"]
    macro_prepared = data_for_narrative["macro_assets"]

    core_clean = clean_rows(core_prepared, ["板塊", "代碼", "漲幅", "5日", "20日", "動作"])
    theme_clean = clean_rows(theme_prepared, ["主題", "代碼", "漲幅", "5日", "20日", "動作"])
    macro_clean = clean_rows(macro_prepared, ["資產", "代表", "漲幅", "5日", "20日", "動作"])

    payload = {
        "report_date": report_date,
        "data_source": THRESH["report"]["data_source_template"],
        "headline": narrative["headline"],
        "macro_headline": narrative["macro_headline"],
        "macro_assets": macro_clean,
        "core_sectors": core_clean,
        "theme_sectors": theme_clean,
        "streaks": streaks,
        "interpretation": narrative["interpretation"],
        "volume_signals": volume_signals,  # 新增：量價信號
    }

    # 9. 寫入
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"WROTE {out_path}")
    log(f"REPORT_DATE={report_date}")


if __name__ == "__main__":
    main()