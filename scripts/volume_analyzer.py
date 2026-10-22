#!/usr/bin/env python3
"""
Volume & OBV Analyzer for US Sector Rotation
從 Nasdaq API 抓取 OHLCV（含成交量），計算 OBV 與量價背離信號
完全兼容 build_market_data.py 現有架構
"""
import datetime as dt
import json
import statistics
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Optional


# ─── 沿用現有 API 配置 ──────────────────────────────────
BASE_HEADERS = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
    "Accept": "application/json",
    "Origin": "https://www.nasdaq.com",
    "Referer": "https://www.nasdaq.com/",
}


def fetch_ohlcv(
    symbol: str,
    assetclass: str,
    days: int = 40,
    fromdate_offset_days: int = 120,
    timeout_seconds: int = 30,
    max_retries: int = 3,
    retry_backoff_base: float = 1.5,
) -> list[dict[str, Any]]:
    """
    抓取單標的 OHLCV 歷史數據（含成交量）
    返回按日期升序排列的列表：[{"date": "2026-07-24", "open": 100, "high": 101, "low": 99, "close": 100.5, "volume": 12345}, ...]
    失敗時返回空列表
    """
    fromdate = (dt.date.today() - dt.timedelta(days=fromdate_offset_days)).isoformat()
    params = urllib.parse.urlencode({
        "assetclass": assetclass,
        "fromdate": fromdate,
        "limit": str(days),
    })
    url = f"https://api.nasdaq.com/api/quote/{symbol}/historical?{params}"
    req = urllib.request.Request(url, headers=BASE_HEADERS)

    last_err = None
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                payload = json.load(resp)
            break
        except Exception as e:
            last_err = e
            sleep_time = retry_backoff_base * (attempt + 1)
            time.sleep(sleep_time)
    else:
        print(f"[WARN] fetch_ohlcv {symbol} 失敗: {last_err}")
        return []

    if not payload or payload.get("data") is None:
        return []

    rows = payload["data"]["tradesTable"]["rows"]
    if not rows:
        return []

    result = []
    for row in reversed(rows):  # 按日期升序
        try:
            close = float(str(row["close"]).replace(",", "").replace("$", ""))
            open_ = float(str(row["open"]).replace(",", "").replace("$", ""))
            high = float(str(row["high"]).replace(",", "").replace("$", ""))
            low = float(str(row["low"]).replace(",", "").replace("$", ""))
            volume = int(str(row["volume"]).replace(",", ""))
            date = dt.datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat()
            result.append({
                "date": date,
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
            })
        except (ValueError, TypeError, KeyError):
            continue

    # 至少保留 20 個交易日才有意義
    if len(result) < 20:
        print(f"[WARN] {symbol} OHLCV 數據不足: {len(result)}")
        return []
    return result


def calculate_obv(ohlcv: list[dict]) -> list[float]:
    """
    計算 OBV（On-Balance Volume）
    返回與輸入等長的 OBV 序列
    """
    if len(ohlcv) < 2:
        return [0.0] * len(ohlcv)

    obv_list = [0.0]
    for i in range(1, len(ohlcv)):
        prev_close = ohlcv[i - 1]["close"]
        curr_close = ohlcv[i]["close"]
        volume = ohlcv[i]["volume"]

        if curr_close > prev_close:
            obv_list.append(obv_list[-1] + volume)
        elif curr_close < prev_close:
            obv_list.append(obv_list[-1] - volume)
        else:
            obv_list.append(obv_list[-1])
    return obv_list


def calculate_slope(values: list[float]) -> float:
    """
    用最小二乘法計算序列斜率（單位：每交易日變動率）
    返回斜率值（正值表示上升）
    """
    n = len(values)
    if n < 2:
        return 0.0
    x = list(range(n))
    mean_x = sum(x) / n
    mean_y = sum(values) / n
    numerator = sum((x[i] - mean_x) * (values[i] - mean_y) for i in range(n))
    denominator = sum((x[i] - mean_x) ** 2 for i in range(n))
    if denominator == 0:
        return 0.0
    # 斜率歸一化為「每交易日變動率 / 均值」，便於橫向比較
    slope = numerator / denominator
    return slope / (abs(mean_y) + 1e-9) if mean_y != 0 else slope


def analyze_volume(
    ohlcv: list[dict],
    window: int = 20,
    spike_threshold: float = 1.5,
) -> dict[str, Any]:
    """
    核心分析函數，返回量價信號字典
    - 最近 window 個交易日的量價趨勢
    - 量價背離（價格漲但 OBV 跌 / 價格跌但 OBV 漲）
    - 成交量異動（當日 > 均量 * spike_threshold）
    """
    if len(ohlcv) < window + 5:
        return {"error": "數據不足", "signal": "neutral"}

    # 取最近 N 天的數據
    recent = ohlcv[-window:]

    # 1. 收盤價序列
    closes = [d["close"] for d in recent]
    price_change_pct = (closes[-1] / closes[0] - 1.0)

    # 2. 成交量均量（不含當日，避免當日異常影響基準）
    vol_ma = statistics.mean([d["volume"] for d in recent[:-1]])
    current_vol = recent[-1]["volume"]
    vol_spike_ratio = current_vol / vol_ma if vol_ma > 0 else 1.0

    # 3. OBV 序列
    full_obv = calculate_obv(ohlcv)
    obv_recent = full_obv[-window:]
    obv_change_pct = (obv_recent[-1] / (obv_recent[0] + 1e-9) - 1.0)

    # 4. OBV 斜率（最近 20 天）
    obv_slope = calculate_slope(obv_recent)

    # 5. 量價背離判定
    divergence = "none"
    if price_change_pct > 0.02 and obv_change_pct < -0.02:
        divergence = "bearish_divergence"   # 價格漲，OBV 跌 → 資金派發
    elif price_change_pct < -0.02 and obv_change_pct > 0.02:
        divergence = "bullish_divergence"   # 價格跌，OBV 漲 → 資金吸籌

    # 6. 綜合信號
    if divergence == "bearish_divergence" and vol_spike_ratio > spike_threshold:
        signal = "strong_exit"   # 放量滯漲 / 派發
    elif divergence == "bullish_divergence" and vol_spike_ratio > spike_threshold:
        signal = "strong_accumulation"  # 放量吸籌
    elif divergence == "bearish_divergence":
        signal = "weak_exit"
    elif divergence == "bullish_divergence":
        signal = "weak_accumulation"
    elif vol_spike_ratio > spike_threshold:
        signal = "volume_spike"  # 純粹放量，方向不明
    else:
        signal = "neutral"

    return {
        "price_trend_pct": round(price_change_pct * 100, 2),
        "obv_trend_pct": round(obv_change_pct * 100, 2),
        "obv_slope": round(obv_slope, 4),
        "volume_spike_ratio": round(vol_spike_ratio, 2),
        "divergence": divergence,
        "signal": signal,
        "signal_label": {
            "strong_exit": "🔥 放量派發，資金加速離場",
            "strong_accumulation": "🚀 放量吸籌，聰明錢在佈局",
            "weak_exit": "⚠️ 量價背離，資金逐步撤離",
            "weak_accumulation": "🔍 底部背離，關注左側機會",
            "volume_spike": "📊 成交量異動，方向待確認",
            "neutral": "➖ 量價關係正常",
        }.get(signal, "➖ 量價關係正常"),
    }


def get_all_volume_signals(
    symbols: list[str],
    assetclass_map: dict[str, str],
    window: int = 20,
    spike_threshold: float = 1.5,
) -> dict[str, dict]:
    """
    批量獲取多個標的的量價信號
    返回 {symbol: analysis_result, ...}
    """
    results = {}
    for sym in symbols:
        ohlcv = fetch_ohlcv(sym, assetclass_map[sym])
        if ohlcv:
            results[sym] = analyze_volume(ohlcv, window, spike_threshold)
        else:
            results[sym] = {"error": "數據獲取失敗", "signal": "neutral"}
        time.sleep(0.25)  # 防封
    return results


def fetch_ohlcv(
    symbol: str,
    assetclass: str,
    days: int = 40,
    fromdate_offset_days: int = 120,
    timeout_seconds: int = 30,
    max_retries: int = 3,
    retry_backoff_base: float = 1.5,
) -> list[dict[str, Any]]:
    """
    抓取單標的 OHLCV 歷史數據（含成交量）
    返回按日期升序排列的列表：[{"date": "2026-07-24", "open": 100, "high": 101, "low": 99, "close": 100.5, "volume": 12345}, ...]
    失敗時返回空列表
    """
    fromdate = (dt.date.today() - dt.timedelta(days=fromdate_offset_days)).isoformat()
    params = urllib.parse.urlencode({
        "assetclass": assetclass,
        "fromdate": fromdate,
        "limit": str(days),
    })
    url = f"https://api.nasdaq.com/api/quote/{symbol}/historical?{params}"
    req = urllib.request.Request(url, headers=BASE_HEADERS)

    last_err = None
    for attempt in range(max_retries):
        try:
            with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
                payload = json.load(resp)
            break
        except Exception as e:
            last_err = e
            sleep_time = retry_backoff_base * (attempt + 1)
            time.sleep(sleep_time)
    else:
        print(f"[WARN] fetch_ohlcv {symbol} 失敗: {last_err}")
        return []

    if not payload or payload.get("data") is None:
        return []

    rows = payload["data"]["tradesTable"]["rows"]
    if not rows:
        return []

    result = []
    for row in reversed(rows):  # 按日期升序
        try:
            close = float(str(row["close"]).replace(",", "").replace("$", ""))
            open_ = float(str(row["open"]).replace(",", "").replace("$", ""))
            high = float(str(row["high"]).replace(",", "").replace("$", ""))
            low = float(str(row["low"]).replace(",", "").replace("$", ""))
            volume = int(str(row["volume"]).replace(",", ""))
            date = dt.datetime.strptime(row["date"], "%m/%d/%Y").date().isoformat()
            result.append({
                "date": date,
                "open": open_,
                "high": high,
                "low": low,
                "close": close,
                "volume": volume,
            })
        except (ValueError, TypeError, KeyError):
            continue

    # 至少保留 20 個交易日才有意義
    if len(result) < 20:
        print(f"[WARN] {symbol} OHLCV 數據不足: {len(result)}")
        return []
    return result


# ─── 測試入口（可選）───────────────────────────────────
if __name__ == "__main__":
    # 測試 SPY 和 HYG
    import yaml
    from pathlib import Path

    CONFIG_DIR = Path(__file__).parent.parent / "config"
    with (CONFIG_DIR / "assets.yaml").open("r", encoding="utf-8") as f:
        cfg = yaml.safe_load(f)

    test_syms = ["SPY", "HYG", "TLT", "IWM", "XLU", "XLK"]
    results = get_all_volume_signals(test_syms, cfg["asset_class"])
    for sym, data in results.items():
        print(f"{sym}: {data.get('signal_label', data.get('signal'))}")