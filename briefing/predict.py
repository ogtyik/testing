# -*- coding: utf-8 -*-
"""预测落库与回填统计：让「每日开盘预测」变成可评估的系统。

模型在模块 11 末尾输出结构化一行（见 prompt.MODULES_GUIDE）：

  【預測】direction=高開; gap_range=-120~-40; base_low=22850; base_high=23100; prob=0.55; key_signal=night_futures

流程：
1. 当天：extract_prediction() 解析该行 → 存入 state["predictions"]（保留最近 60 条）。
2. 以后：用恒指日 K（预测日当天的 open 与上一交易日 close）回填 → 判定方向命中、
   跳空区间命中、全日区间命中；已回填的记录不再重复处理。
3. review_markdown() 生成「近 N 次命中率」表格，渲染到简报里。

口径说明：
- 实际跳空 gap = 预测日 open - 上一交易日 close（恒指，单位：点）。
- direction 命中：预测 高開/低開 与实际 gap 符号一致；平開 认为 |gap|<=30 点即命中；
  區間震盪 认为 |gap|<=120 点即命中（可按需调整 DIR_FLAT_PT / DIR_RANGE_PT）。
"""
from __future__ import annotations

import logging
import re
from typing import Any, Optional

log = logging.getLogger("briefing.predict")

DIR_FLAT_PT = 30.0      # |gap| <= 此值视为「平開」
DIR_RANGE_PT = 120.0    # |gap| <= 此值视为「區間震盪」命中

_LINE = re.compile(r"【預測】(.+)")
_PAIR = re.compile(r"([a-zA-Z_]+)\s*=\s*([^;；]+)")


def _to_num(s: Any) -> Optional[float]:
    try:
        return float(str(s).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def extract_prediction(content: str, briefing_date: str, ref_close: Optional[float]) -> Optional[dict]:
    """从模型正文解析结构化预测行；解析失败返回 None（不影响简报发布）。"""
    m = _LINE.search(content or "")
    if not m:
        log.warning("未找到【預測】結構化行，本期不落庫")
        return None
    kv: dict[str, str] = {}
    for k, v in _PAIR.findall(m.group(1)):
        kv[k.strip()] = v.strip()
    direction = (kv.get("direction") or "").strip()
    if direction not in ("高開", "低開", "平開", "區間震盪"):
        log.warning("【預測】direction 非法：%r", direction)
        return None
    gap_low = gap_high = None
    gr = kv.get("gap_range") or ""
    mg = re.match(r"^(-?\d+(?:\.\d+)?)\s*[~-]\s*(-?\d+(?:\.\d+)?)$", gr.replace(",", ""))
    if mg:
        a, b = _to_num(mg.group(1)), _to_num(mg.group(2))
        gap_low, gap_high = (a, b) if a is not None and b is not None and a <= b else (b, a)
    elif _to_num(gr) is not None:
        gap_low = gap_high = _to_num(gr)
    return {
        "date": briefing_date,
        "direction": direction,
        "gap_low": gap_low, "gap_high": gap_high,
        "base_low": _to_num(kv.get("base_low")), "base_high": _to_num(kv.get("base_high")),
        "prob": _to_num(kv.get("prob")),
        "key_signal": kv.get("key_signal"),
        "ref_close": ref_close,
        "evaluated": False,
    }


def _actual_gap(hist: list[dict], date: str) -> Optional[dict]:
    """在恒指日 K 里找 date 当天的 open 与上一交易日 close → 实际跳空点数。"""
    for i, bar in enumerate(hist):
        if bar.get("date") == date:
            op = bar.get("open")
            if op is None or i == 0:
                return None
            prev_close = hist[i - 1].get("close")
            if prev_close is None:
                return None
            return {"open": op, "prev_close": prev_close, "close": bar.get("close"),
                    "gap": round(op - prev_close, 2)}
    return None


def backfill(state: dict, hsi_hist: list[dict]) -> list[dict]:
    """用日 K 回填历史预测，返回本次新回填的记录列表。"""
    preds = state.get("predictions") or []
    newly: list[dict] = []
    for p in preds:
        if p.get("evaluated"):
            continue
        act = _actual_gap(hsi_hist, p["date"])
        if not act:
            continue          # 该交易日还没进入日 K（或当天休市），下次再试
        gap = act["gap"]
        actual_dir = ("平開" if abs(gap) <= DIR_FLAT_PT
                      else ("高開" if gap > 0 else "低開"))
        d = p.get("direction")
        if d == "區間震盪":
            dir_hit = abs(gap) <= DIR_RANGE_PT
        else:
            dir_hit = (d == actual_dir)
        rng_hit = None
        if p.get("gap_low") is not None and p.get("gap_high") is not None:
            rng_hit = p["gap_low"] <= gap <= p["gap_high"]
        rngday_hit = None
        if p.get("base_low") is not None and p.get("base_high") is not None and act.get("close") is not None:
            rngday_hit = p["base_low"] <= act["close"] <= p["base_high"]
        p.update({"evaluated": True, "actual_open": act["open"], "actual_close": act["close"],
                  "actual_gap": gap, "actual_direction": actual_dir,
                  "direction_hit": dir_hit, "gap_range_hit": rng_hit, "day_range_hit": rngday_hit})
        newly.append(p)
    return newly


def stats(state: dict) -> dict:
    ev = [p for p in (state.get("predictions") or []) if p.get("evaluated")]
    if not ev:
        return {"n": 0}
    n = len(ev)
    dh = sum(1 for p in ev if p.get("direction_hit"))
    rh = sum(1 for p in ev if p.get("gap_range_hit"))
    rn = sum(1 for p in ev if p.get("gap_range_hit") is not None)
    bh = sum(1 for p in ev if p.get("day_range_hit"))
    bn = sum(1 for p in ev if p.get("day_range_hit") is not None)
    mae = round(sum(abs(p.get("actual_gap", 0) - ((p.get("gap_low", 0) + p.get("gap_high", 0)) / 2))
                    for p in ev if p.get("gap_low") is not None) / max(rn, 1), 1) if rn else None
    return {"n": n, "direction_hit": dh, "direction_rate": round(dh / n * 100, 1),
            "gap_range_hit": rh, "gap_range_n": rn,
            "gap_range_rate": round(rh / rn * 100, 1) if rn else None,
            "day_range_hit": bh, "day_range_n": bn,
            "day_range_rate": round(bh / bn * 100, 1) if bn else None,
            "gap_mae": mae}


def review_markdown(state: dict, limit: int = 10) -> str:
    """生成「预测 vs 实际」复盘表 + 累计命中率（渲染进简报）。"""
    ev = [p for p in (state.get("predictions") or []) if p.get("evaluated")]
    if not ev:
        return "## 附錄：開盤預測回填\n\n目前尚無可回填的歷史預測（首次運行，或日 K 還未覆蓋預測日）。\n"
    rows = ["| 預測日 | 預測方向 | 預測跳空(點) | 實際跳空(點) | 實際方向 | 方向 | 跳空區間 | 全日區間 |",
            "|---|---|---|---|---|---|---|---|"]
    for p in ev[-limit:]:
        gr = ("—" if p.get("gap_low") is None else f"{p['gap_low']:+.0f}~{p['gap_high']:+.0f}")
        mark = lambda b: "—" if b is None else ("✓" if b else "✗")  # noqa: E731
        rows.append(f"| {p['date']} | {p.get('direction')} | {gr} | {p.get('actual_gap'):+.0f} "
                    f"| {p.get('actual_direction')} | {mark(p.get('direction_hit'))} "
                    f"| {mark(p.get('gap_range_hit'))} | {mark(p.get('day_range_hit'))} |")
    s = stats(state)
    head = (f"**累計統計（n={s['n']}）**：方向命中率 {s.get('direction_rate')}%（{s.get('direction_hit')}/{s['n']}）"
            + (f"；跳空區間命中率 {s.get('gap_range_rate')}%（{s.get('gap_range_hit')}/{s.get('gap_range_n')}）" if s.get("gap_range_n") else "")
            + (f"；全日區間命中率 {s.get('day_range_rate')}%（{s.get('day_range_hit')}/{s.get('day_range_n')}）" if s.get("day_range_n") else "")
            + (f"；跳空預測平均絕對誤差 {s.get('gap_mae')} 點" if s.get("gap_mae") is not None else ""))
    return ("## 附錄：開盤預測回填（程式自動統計，非模型推演）\n\n" + head + "\n\n" + "\n".join(rows)
            + "\n\n> 口徑：實際跳空 = 預測日恒指開盤 − 上一交易日收盤（點）。"
            f"平開判定 |gap|≤{DIR_FLAT_PT:.0f} 點，區間震盪判定 |gap|≤{DIR_RANGE_PT:.0f} 點。")
