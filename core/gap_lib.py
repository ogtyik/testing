r"""gap_lib — 共用「上方未補下跌裂口」偵測（2026-12-03 從 scanners/vcp.py 搬進來）。

口徑（凍結）：
  向下跳空 = 當日 High < 前一日 Low；缺口區間 = [當日High, 前一日Low]，上緣 = 前一日 Low。
  已補    = 其後任一日 High >= 上緣 × (1 − fill_tol_pct/100)（預設容許 0.3% 臨界誤差）。
  只保留  ：上緣仍在「最後一根收盤」之上、且裂口落在 lookback_bars 之內、寬 >= min_gap_pct。
  排序    ：依上緣由低到高（= 離現價最近的排前面）。

Why：使用者要求「上方若還有一個大的下跌裂口沒補就更好（例 PSN）」，而且四個引擎都要用，
     所以放在 core 層，口徑只有一份；各引擎只負責掛 detail／marks／levels 與加分。

紀律：加分一律由呼叫端按 rules 決定（預設 0＝只標記不進分）；
     legacy 逐欄比對路徑必須把 gap_above 關掉，避免動到原倉輸出。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

DEFAULTS = {
    "gap_above_min_pct": 2.0,       # 裂口最小寬度（以上緣為基準）
    "gap_above_lookback": 250,      # 只回溯最近 N 根留下的裂口
    "gap_above_fill_tol_pct": 0.3,  # 觸及上緣 0.3% 以內算已補
    "gap_above_max_report": 5,      # 最多回傳幾個
}


def _date_at(frame: pd.DataFrame, pos: int) -> str | None:
    """位置 → 'YYYY-MM-DD'；有 Date 欄用欄位，否則用索引。"""
    try:
        if 'Date' in frame.columns:
            v = frame['Date'].iloc[pos]
        else:
            v = frame.index[pos]
        ts = pd.Timestamp(v)
        return None if pd.isna(ts) else ts.strftime('%Y-%m-%d')
    except Exception:
        return None


def find_gaps_above(df: pd.DataFrame, rules: dict | None = None,
                    report_ma_period: int = 0) -> dict:
    """回傳現價之上、尚未回補的向下跳空裂口。任何異常 → {'count': 0, 'gaps': []}。

    rules 可帶：gap_above_min_pct / gap_above_lookback / gap_above_fill_tol_pct / gap_above_max_report
    report_ma_period > 0 時順帶回現價相對該長天期均線的距離（只當資訊，不擋單）。
    """
    empty = {"count": 0, "gaps": []}
    try:
        ru = rules or {}
        n = len(df)
        if n < 30:
            return empty
        h = df['High'].astype(float).to_numpy()
        l = df['Low'].astype(float).to_numpy()
        c = df['Close'].astype(float).to_numpy()
        close = float(c[-1])
        if not np.isfinite(close) or close <= 0:
            return empty
        min_pct = float(ru.get('gap_above_min_pct') or DEFAULTS['gap_above_min_pct'])
        look = int(ru.get('gap_above_lookback') or DEFAULTS['gap_above_lookback'])
        tol = float(ru.get('gap_above_fill_tol_pct') if ru.get('gap_above_fill_tol_pct')
                    is not None else DEFAULTS['gap_above_fill_tol_pct']) / 100.0
        maxrep = int(ru.get('gap_above_max_report') or DEFAULTS['gap_above_max_report'])
        start = max(1, n - max(1, look))
        gaps = []
        for i in range(start, n):
            top, bot = float(l[i - 1]), float(h[i])
            if not (np.isfinite(top) and np.isfinite(bot)) or top <= 0:
                continue
            if bot >= top * (1.0 - 1e-9):            # 不是向下跳空
                continue
            size_pct = (top - bot) / top * 100.0
            if size_pct < min_pct:
                continue
            filled = any(float(h[k]) >= top * (1.0 - tol) for k in range(i + 1, n))
            if filled or top <= close:               # 已補 或 已在現價之下
                continue
            gaps.append({"date": _date_at(df, i), "top": round(top, 4), "bot": round(bot, 4),
                         "size_pct": round(size_pct, 2),
                         "room_pct": round((top / close - 1.0) * 100.0, 2),
                         "age_bars": int(n - 1 - i)})
        gaps.sort(key=lambda g: g["top"])
        out = {"count": len(gaps), "gaps": gaps[:max(1, maxrep)],
               "gap_count_total": len(gaps), "min_gap_pct": min_pct,
               "lookback_bars": look, "close": round(close, 4)}
        if gaps:
            out["nearest_top"] = gaps[0]["top"]
            out["nearest_date"] = gaps[0]["date"]
            out["nearest_room_pct"] = gaps[0]["room_pct"]
            out["widest_size_pct"] = max(g["size_pct"] for g in gaps)
        rp = int(report_ma_period or 0)
        if rp > 0 and n > rp:
            ma = float(np.mean(c[-rp:]))
            if np.isfinite(ma) and ma > 0:
                out["report_ma_period"] = rp
                out["report_ma"] = round(ma, 4)
                out["report_ma_dist_pct"] = round((close / ma - 1.0) * 100.0, 2)
                out["below_report_ma"] = bool(close < ma)
        return out
    except Exception:
        return empty


def gap_marks(info: dict) -> list[dict]:
    """把 find_gaps_above 的輸出組成前端 marks（hline，role=gap_above → 支持阻力圖層）。"""
    out = []
    for gg in (info or {}).get('gaps') or []:
        if gg.get('top') is None or not gg.get('date'):
            continue
        out.append({"type": "hline", "role": "gap_above", "p": gg['top'], "d1": gg['date'],
                    "d2": None,
                    "label": (f"未補下跌裂口 {gg['date']}｜寬 {gg['size_pct']}%｜"
                              f"上緣 {gg['top']}（距現價 +{gg['room_pct']}%）"),
                    "color": "resist", "dash": True})
    return out


def gap_levels(info: dict) -> dict:
    """levels 用的精簡摘要；nearest_top 另放 gap_target（自然壓力／目標）。"""
    info = info or {}
    if info.get('nearest_top') is None:
        return {}
    return {"gap_target": info['nearest_top'],
            "gap_above": {"count": info.get('count'), "nearest_top": info.get('nearest_top'),
                          "nearest_date": info.get('nearest_date'),
                          "room_pct": info.get('nearest_room_pct'),
                          "widest_size_pct": info.get('widest_size_pct'),
                          "gaps": (info.get('gaps') or [])[:3]}}


def attach_gaps(hits: list, df: pd.DataFrame, cfg: dict | None = None,
                report_ma_period: int = 0) -> list:
    """把「上方未補裂口」掛到 Hit 上：detail（含可被辨識力表展平的純量）、marks、levels、加分。

    開關讀各引擎在 scan_config.yaml 的 `gap_above:` 區段：
      enabled(false 關掉) / min_gap_pct / lookback_bars / fill_tolerance_pct /
      max_report / score_bonus(0=只標記) / score_bonus_cap
    cfg['legacy'] 為 True（原倉逐欄比對路徑）→ 原樣回傳，不掛任何新欄位。
    做多：裂口上緣＝自然目標／壓力；做空：上方還有未補裂口＝反彈有壓力，同向加分。
    """
    cfg = cfg or {}
    if not hits or cfg.get('legacy'):
        return hits
    g = cfg.get('gap_above') or {}
    if isinstance(g, bool):
        g = {"enabled": g}
    if not bool(g.get("enabled", True)):
        return hits
    rules = {
        "gap_above_min_pct": float(g.get("min_gap_pct", DEFAULTS["gap_above_min_pct"])),
        "gap_above_lookback": int(g.get("lookback_bars", DEFAULTS["gap_above_lookback"])),
        "gap_above_fill_tol_pct": float(g.get("fill_tolerance_pct", DEFAULTS["gap_above_fill_tol_pct"])),
        "gap_above_max_report": int(g.get("max_report", DEFAULTS["gap_above_max_report"])),
    }
    bonus = float(g.get("score_bonus", 0.0) or 0.0)
    cap = float(g.get("score_bonus_cap", 4.0) or 4.0)
    # 加分方向：「上方未補的下跌裂口」對**做多**是自然目標／磁鐵；對做空它是反彈壓力（對下單
    # 意義不同，不該同額加分）→ 預設只給做多，可用 config 的 score_bonus_dirs 改。
    dirs = g.get("score_bonus_dirs") or ("做多",)
    if isinstance(dirs, str):
        dirs = (dirs,)
    info = find_gaps_above(df, rules, report_ma_period=int(report_ma_period or 0))
    if not info.get('count'):
        return hits
    add = min(cap, bonus) if bonus > 0 else 0.0
    for hit in hits:
        if not isinstance(hit, dict):
            continue
        det = hit.setdefault('detail', {})
        if not isinstance(det, dict):
            det = {}
            hit['detail'] = det
        det['gap_above'] = info
        det['gap_above_count'] = int(info.get('count') or 0)
        det['nearest_gap_top'] = info.get('nearest_top')
        det['nearest_gap_date'] = info.get('nearest_date')
        det['nearest_gap_room_pct'] = info.get('nearest_room_pct')
        det['widest_gap_pct'] = info.get('widest_size_pct')
        if info.get('report_ma_dist_pct') is not None:
            det['report_ma_dist_pct'] = info.get('report_ma_dist_pct')
            det['below_report_ma'] = info.get('below_report_ma')
        mk = hit.setdefault('marks', [])
        if isinstance(mk, list):
            mk.extend(gap_marks(info))
        lv = hit.get('levels')
        if isinstance(lv, dict):
            lv.update(gap_levels(info))
            # 做多用 gap_target（自然目標）；做空把它標成 gap_resistance，避免被當成獲利目標
            if str(hit.get('direction') or '') != '做多' and 'gap_target' in lv:
                lv['gap_resistance_top'] = lv.pop('gap_target')
        if add > 0 and str(hit.get('direction') or '') in tuple(dirs):
            det['gap_bonus_applied'] = round(add, 2)
            hit['score'] = round(float(hit.get('score') or 0.0) + add, 2)
    return hits
