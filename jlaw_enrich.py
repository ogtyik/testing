#!/usr/bin/env python3
"""
J.Law 交易系統融合富化模塊

在原有 VCP / 杯柄信號之上，補三類參考信息（均為參考欄位，**不參與硬過濾、
不關閉任何信號**）：

1. 大盤環境（MRA-Market）：下載基準指數日線，判斷 MA50/MA200 多空與斜率，
   輸出「適合做多 / 觀望 / 不適合做多」文字提醒。**只提醒，不過濾信號。**
2. RS 相對強度：個股 vs 大盤 60 日（可配）相對強度評級。
3. 風控與倉位：ATR 止損、風回比、按賬戶風險百分比的建議倉位。

純計算口徑對齊 J.Law 技能包：relative_strength / risk_calculator /
position_sizer / mra_analyzer。

容錯原則：任一富化步驟失敗只留空欄位並記日誌，不中斷掃描、不影響原有信號。
"""

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import pandas as pd

# ============================================================
# 配置載入（yaml 默認值 + 環境變量覆蓋）
# ============================================================
_CONFIG_PATH = Path(__file__).parent / "config" / "vcp_params.yaml"


def _load_yaml() -> dict:
    try:
        import yaml
        with open(_CONFIG_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    except Exception:
        return {}


def _env_float(key: str, default: float) -> float:
    try:
        return float(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


def _env_int(key: str, default: int) -> int:
    try:
        return int(os.environ.get(key, default))
    except (TypeError, ValueError):
        return default


def _env_str(key: str, default: str) -> str:
    return os.environ.get(key, default)


def load_config() -> dict:
    """讀取富化配置，環境變量優先於 yaml。"""
    yaml_cfg = _load_yaml().get("jlaw_enrich", {}) or {}
    market = yaml_cfg.get("market_index", {}) or {}
    stop = yaml_cfg.get("stop", {}) or {}
    target = yaml_cfg.get("target", {}) or {}
    account = yaml_cfg.get("account", {}) or {}
    features = yaml_cfg.get("features", {}) or {}
    return {
        "market_symbol": _env_str("HERMES_VCP_MARKET_INDEX", market.get("symbol", "SPY")),
        "rs_period": _env_int("HERMES_VCP_RS_PERIOD", market.get("rs_period", 60)),
        "atr_period": _env_int("HERMES_VCP_ATR_PERIOD", stop.get("atr_period", 14)),
        "atr_multiple": _env_float("HERMES_VCP_ATR_MULT", stop.get("atr_multiple", 2.5)),
        "target_rr": _env_float("HERMES_VCP_TARGET_RR", target.get("target_rr", 2.0)),
        "capital": _env_float("HERMES_VCP_ACCOUNT_CAPITAL", account.get("capital", 100000.0)),
        "risk_pct": _env_float("HERMES_VCP_RISK_PCT", account.get("risk_pct", 1.0)),
        "enable_rs": str(features.get("enable_rs", "true")).lower() != "false",
        "enable_position": str(features.get("enable_position", "true")).lower() != "false",
        "far_pivot_pct": _env_float("HERMES_VCP_FAR_PIVOT_PCT", yaml_cfg.get("far_pivot_pct", -5.0)),
    }


# ============================================================
# 純計算函數（口徑對齊 J.Law 技能包）
# ============================================================
def _atr(df: pd.DataFrame, period: int) -> Optional[float]:
    """最新 ATR（TR 的週期均值，與掃描器現有 calculate_atr 同口徑）。"""
    try:
        high = df["High"].astype(float)
        low = df["Low"].astype(float)
        close = df["Close"].astype(float)
        prev_close = close.shift(1)
        tr1 = high - low
        tr2 = (high - prev_close).abs()
        tr3 = (low - prev_close).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(period).mean()
        val = atr.iloc[-1]
        return None if pd.isna(val) else float(val)
    except Exception:
        return None


def calc_rs(stock_close: list, market_close: list, period: int = 60) -> dict:
    """相對強度：返回漲跌幅差值與簡化 RS 評級 / 解讀。"""
    n = min(len(stock_close), len(market_close), period)
    if n < 20:
        return {"rs_rating": None, "rs_ratio": None, "rs_interpretation": "數據不足"}
    s_start, s_end = stock_close[-n], stock_close[-1]
    m_start, m_end = market_close[-n], market_close[-1]
    if s_start == 0 or m_start == 0:
        return {"rs_rating": None, "rs_ratio": None, "rs_interpretation": "數據異常"}
    stock_return = (s_end - s_start) / s_start * 100
    market_return = (m_end - m_start) / m_start * 100
    rs_ratio = stock_return - market_return
    if rs_ratio > 20:
        rating, interpretation = 95, "極強勢，領導股級別"
    elif rs_ratio > 10:
        rating, interpretation = 85, "很強勢，優先考慮"
    elif rs_ratio > 5:
        rating, interpretation = 70, "偏強，可以考慮"
    elif rs_ratio > 0:
        rating, interpretation = 55, "略強於大盤"
    elif rs_ratio > -5:
        rating, interpretation = 45, "略弱於大盤"
    elif rs_ratio > -10:
        rating, interpretation = 30, "偏弱"
    else:
        rating, interpretation = 15, "很弱，避開"
    return {
        "stock_return": round(stock_return, 2),
        "market_return": round(market_return, 2),
        "rs_ratio": round(rs_ratio, 2),
        "rs_rating": rating,
        "rs_interpretation": interpretation,
    }


def calc_risk_reward(entry: float, stop: float, target: Optional[float]) -> dict:
    """風回比計算。"""
    risk_per_share = abs(entry - stop)
    if risk_per_share == 0:
        return {"risk_per_share": None, "risk_reward": None, "rr_qualified": None}
    out = {"risk_per_share": round(risk_per_share, 2)}
    if target:
        reward_per_share = abs(target - entry)
        rr = reward_per_share / risk_per_share
        out["risk_reward"] = f"{rr:.2f}:1"
        out["rr_qualified"] = "✓ 合格" if rr >= 2 else "✗ 不合格（需≥2:1）"
    else:
        out["risk_reward"] = None
        out["rr_qualified"] = None
    return out


def calc_position(capital: float, risk_pct: float, entry: float, stop: float,
                  target: Optional[float] = None) -> dict:
    """按賬戶風險百分比計算建議倉位（股數 / 倉位佔比）。"""
    risk_per_share = abs(entry - stop)
    if risk_per_share == 0 or capital <= 0:
        return {"suggested_shares": None, "position_pct": None}
    risk_amount = capital * (risk_pct / 100)
    shares = int(risk_amount / risk_per_share)
    position_value = shares * entry
    position_pct = (position_value / capital) * 100 if capital > 0 else 0.0
    out = {
        "risk_amount": round(risk_amount, 2),
        "suggested_shares": shares,
        "position_pct": f"{position_pct:.1f}%",
    }
    if target:
        reward_per_share = abs(target - entry)
        rr = reward_per_share / risk_per_share
        out["target_price"] = round(target, 2)
        out["risk_reward"] = f"{rr:.2f}:1"
    return out


def _market_direction(above_ma50: bool, above_ma200: bool, price_above_ma50: bool,
                       trend_strength: str) -> str:
    """對齊 J.Law analyze_market_direction：uptrend / sideways / downtrend。"""
    score = sum([above_ma50, above_ma200, price_above_ma50])
    if score >= 2 and trend_strength in ("strong", "medium"):
        return "uptrend"
    if score <= 1 and trend_strength in ("strong", "medium"):
        return "downtrend"
    return "sideways"


# ============================================================
# 大盤環境分析（純提醒，不過濾）
# ============================================================
def analyze_market_env(index_df: Optional[pd.DataFrame], symbol: str) -> dict:
    """
    根據指數日線判斷大盤環境。

    返回 dict：market_direction / market_label / market_note / 指標細節。
    指數數據缺失時返回 unknown，不拋異常。
    """
    empty = {
        "market_direction": "unknown",
        "market_label": "環境數據不足",
        "market_note": "無法取得大盤指數日線，略過環境判斷。",
        "index_symbol": symbol,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }
    if index_df is None or len(index_df) < 60:
        return empty

    close = index_df["Close"].astype(float).reset_index(drop=True)
    ma50 = close.rolling(50).mean()
    ma200 = close.rolling(200).mean() if len(close) >= 200 else None
    latest_close = float(close.iloc[-1])
    latest_ma50 = float(ma50.iloc[-1]) if not pd.isna(ma50.iloc[-1]) else None
    latest_ma200 = float(ma200.iloc[-1]) if ma200 is not None and not pd.isna(ma200.iloc[-1]) else None

    above_ma50 = latest_ma50 is not None and latest_close > latest_ma50
    above_ma200 = latest_ma200 is not None and latest_close > latest_ma200
    price_above_ma50 = above_ma50

    # 斜率：MA50 今日 vs 20 日前；MA200 同理（若可得）
    ma50_slope_up = bool(len(ma50) > 20 and not pd.isna(ma50.iloc[-1]) and not pd.isna(ma50.iloc[-21])
                          and ma50.iloc[-1] > ma50.iloc[-21])
    ma200_slope_up = None
    if ma200 is not None and len(ma200) > 20 and not pd.isna(ma200.iloc[-1]) and not pd.isna(ma200.iloc[-21]):
        ma200_slope_up = bool(ma200.iloc[-1] > ma200.iloc[-21])

    if latest_ma50 is not None and latest_ma200 is not None and latest_ma50 > latest_ma200 and ma50_slope_up:
        trend_strength = "strong"
    elif above_ma50 or above_ma200:
        trend_strength = "medium"
    else:
        trend_strength = "weak"

    direction = _market_direction(above_ma50, above_ma200, price_above_ma50, trend_strength)
    label_map = {
        "uptrend": "適合做多",
        "sideways": "觀望（橫盤，降低操作頻率）",
        "downtrend": "不適合做多",
    }
    note_map = {
        "uptrend": "大盤處於上升結構，做多環境相對配合；仍需逐個檢查個股形態與風控。",
        "sideways": "大盤橫盤整理，屬於難賺錢時期，建議降低操作頻率、收緊條件。",
        "downtrend": "大盤處於下行結構，做多環境不配合，請格外謹慎、控制倉位。",
    }
    return {
        "market_direction": direction,
        "market_label": label_map[direction],
        "market_note": note_map[direction],
        "index_symbol": symbol,
        "close": round(latest_close, 2),
        "ma50": round(latest_ma50, 2) if latest_ma50 else None,
        "ma200": round(latest_ma200, 2) if latest_ma200 else None,
        "above_ma50": above_ma50,
        "above_ma200": above_ma200,
        "ma50_slope_up": ma50_slope_up,
        "ma200_slope_up": ma200_slope_up,
        "trend_strength": trend_strength,
        "computed_at": datetime.now(timezone.utc).isoformat(),
    }


def fetch_index_bars(symbol: str, period: str = "10mo") -> Optional[pd.DataFrame]:
    """下載大盤指數日線（yfinance）；失敗返回 None。"""
    try:
        import yfinance as yf
        data = yf.download(tickers=symbol, period=period, interval="1d",
                           auto_adjust=False, progress=False, threads=False, prepost=False)
        if data is None or len(data) == 0:
            return None
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = [c[0] for c in data.columns]
        data = data.reset_index().rename(columns={data.index.name or "Date": "Date"})
        return data
    except Exception:
        return None


# ============================================================
# 候選富化
# ============================================================
def _close_list(df: pd.DataFrame) -> list:
    try:
        return [float(x) for x in df["Close"].astype(float).tolist()]
    except Exception:
        return []


def enrich_row(row: dict, stock_df: Optional[pd.DataFrame], market_close: list, cfg: dict) -> dict:
    """對單一候選行補 RS / 止損 / 風回比 / 倉位 / 提示欄位（原地修改 row）。"""
    notes = []

    # --- RS ---
    if cfg["enable_rs"] and stock_df is not None:
        try:
            rs = calc_rs(_close_list(stock_df), market_close, period=cfg["rs_period"])
            row["rs_rating"] = rs.get("rs_rating")
            row["rs_ratio"] = rs.get("rs_ratio")
            row["rs_interpretation"] = rs.get("rs_interpretation")
        except Exception:
            row.setdefault("rs_rating", None)
            row.setdefault("rs_ratio", None)
            row.setdefault("rs_interpretation", None)
    else:
        row.setdefault("rs_rating", None)
        row.setdefault("rs_ratio", None)
        row.setdefault("rs_interpretation", None)

    # --- 止損 / 目標 / 風回比 / 倉位 ---
    entry = row.get("price")
    stop = None
    target = None
    if cfg["enable_position"] and stock_df is not None and entry is not None:
        try:
            atr = _atr(stock_df, cfg["atr_period"])
            if atr is not None and atr > 0:
                stop = round(float(entry) - atr * cfg["atr_multiple"], 2)
                target = round(float(entry) + (float(entry) - stop) * cfg["target_rr"], 2)
                rr = calc_risk_reward(float(entry), stop, target)
                row["stop_price"] = stop
                row["target_price"] = target
                row["risk_per_share"] = rr.get("risk_per_share")
                row["risk_reward"] = rr.get("risk_reward")
                row["rr_qualified"] = rr.get("rr_qualified")
                pos = calc_position(cfg["capital"], cfg["risk_pct"], float(entry), stop, target)
                row["suggested_shares"] = pos.get("suggested_shares")
                row["position_pct"] = pos.get("position_pct")
            else:
                row.update(_position_blank())
        except Exception:
            row.update(_position_blank())
    else:
        row.update(_position_blank())

    # --- 偏遠提示（不收緊門檻，僅文字提示） ---
    dist = row.get("distance_to_pivot_pct")
    try:
        if dist is not None and float(dist) < cfg["far_pivot_pct"]:
            notes.append("距樞紐偏遠")
    except (TypeError, ValueError):
        pass
    row["setup_note"] = "；".join(notes) if notes else ""

    return row


def _position_blank() -> dict:
    return {
        "stop_price": None, "target_price": None, "risk_per_share": None,
        "risk_reward": None, "rr_qualified": None,
        "suggested_shares": None, "position_pct": None,
    }


def enrich_results(results: list, dfs_by_key: dict, index_df: Optional[pd.DataFrame],
                   cfg: Optional[dict] = None, logger=None) -> dict:
    """
    批量富化候選列表。

    參數：
        results: 候選行列表（原地補字段）
        dfs_by_key: 個股 df 映射，key 可為原始代碼或 yahoo 形式（. → -）
        index_df: 大盤指數日線 DataFrame（可為 None）
        cfg: 可覆蓋配置；默認調用 load_config()
        logger: 可調用 logger(msg) 記日誌

    返回：大盤環境 dict（掛到 merged 頂層 market_env）。
    """
    def log(msg: str):
        if logger:
            try:
                logger(msg)
            except Exception:
                pass
        else:
            print(f"[jlaw_enrich] {msg}")

    cfg = cfg or load_config()
    market_env = analyze_market_env(index_df, cfg["market_symbol"])

    market_close = _close_list(index_df) if index_df is not None else []

    enriched = 0
    for row in results:
        if not isinstance(row, dict):
            continue
        symbol = str(row.get("symbol", ""))
        stock_df = _lookup_df(dfs_by_key, symbol)
        try:
            enrich_row(row, stock_df, market_close, cfg)
            enriched += 1
        except Exception as e:
            log(f"ENRICH_ERROR {symbol}: {e}")

    log(f"富化完成：候選 {enriched} 筆；大盤環境={market_env.get('market_label', 'unknown')}")
    return market_env


def _lookup_df(dfs_by_key: dict, symbol: str) -> Optional[pd.DataFrame]:
    """先按原始代碼找，再按 yahoo 形式（. → -）找。"""
    if not symbol:
        return None
    if symbol in dfs_by_key:
        return dfs_by_key[symbol]
    yahoo_form = symbol.replace(".", "-")
    if yahoo_form in dfs_by_key:
        return dfs_by_key[yahoo_form]
    dash_form = symbol.replace("-", ".")
    if dash_form in dfs_by_key:
        return dfs_by_key[dash_form]
    return None
