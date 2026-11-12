# -*- coding: utf-8 -*-
"""派生指标与「反转线索」计算（v3 新增）。

模块 11 原来的情景只有 基准/乐观/悲観（方向单一），缺少「高開低走 / 低開高走」这类
日内反转路径的判断。反转判断需要的是「开盘方向」与「开盘后的持续性」两组不同的证据，
而这些证据应该由程序算出来给模型，而不是让模型自己心算（它会编数字、也会漏看背离）。

本模块输出：
1. 汇总值：ADR 均值折溢价（正式盘 / 盘后）、七巨头 AH 均值、期指隔夜变动、基差；
2. 背离信号（→ 反转线索）：开盘指向 vs 持续性指向；
3. 结构位置：现货距牛证重货带 / 熊证重货带的点数（杀牛/杀熊风险），以及六日街货趋势方向；
4. 资金与情绪：南向 5 日累计与连续天数、VIX/VIX 期货变动；
5. 技术位置：恒指 5 日涨跌、收盘在当日区间的位置（贴近日低 → 反弹概率，贴近日高 → 回吐概率）。

全部是「事实描述 + 阈值提示」，不预测价格；模型据此写四情景（高開高走 / 高開低走 /
低開高走 / 低開低走 + 區間震盪）并给出触发条件。
"""
from __future__ import annotations

import datetime as dt
import re
from typing import Any, Optional

try:  # v4.1：技术指标周期从 config 读（可用环境变量覆盖）；取不到时用 _TA_DEF 兜底
    from . import config  # type: ignore
except Exception:  # pragma: no cover - 单测桩/旧配置下也不崩
    config = None  # type: ignore

# 与 predict.py 保持同口径：|点数| 小于该值视为「平开/横盘」，不认定为反转路径
DIR_FLAT = 30.0


def _mean(vals: list[float]) -> Optional[float]:
    vals = [_num(v) for v in vals if _num(v) is not None]
    return round(sum(vals) / len(vals), 3) if vals else None


def _num(v) -> Optional[float]:
    """兼容把数值当字符串返回的源（恒生街货、CCASS 持股）。"""
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    try:
        return float(str(v).replace(",", "").strip())
    except (TypeError, ValueError):
        return None


def _sign(v) -> int:
    v = _num(v)
    if v is None:
        return 0
    return 1 if v > 0 else (-1 if v < 0 else 0)


def compute(data: dict) -> dict:
    out: dict[str, Any] = {}

    # ---------- 1) 开盘指向（隔夜证据） ----------
    us = data.get("us_market") or {}
    ah_rows = (data.get("us_afterhours") or {}).get("rows") or []
    ah_map = {r.get("ticker"): r for r in ah_rows}

    def _ext_pct(ticker: str) -> Optional[float]:
        """取某只票的延展时段（盘后/盘前）涨跌幅。

        v3.2 修复（实测 10-30 21:54 线上崩溃）：collect_us_afterhours 会把没有延展时段报价的行
        写成 `after_hours: None`（键存在但值是 None），`.get("after_hours", {})` 于是返回 None，
        紧接着 .get("pct") 就 AttributeError。必须在每一层都 `or {}`。
        """
        row = ah_map.get(ticker) or {}
        return ((row.get("after_hours") or {}) or {}).get("pct")

    reg_pct = [(v or {}).get("pct") for v in (us.get("megacap") or {}).values()]
    ah_pct = [_ext_pct(t) for t in (us.get("megacap") or {})]
    fut = (data.get("us_futures") or {}).get("futures") or {}
    nq = (fut.get("納斯達克期貨") or {}).get("pct")
    es = (fut.get("標普500期貨") or {}).get("pct")
    a50 = (fut.get("富時A50期貨") or {}).get("pct")
    vix_f = (fut.get("VIX期貨") or {}).get("pct")

    adr = (data.get("adr") or {}).get("rows") or []
    adr_reg = _mean([(r.get("regular") or {}).get("discount_pct") for r in adr])
    adr_ah = _mean([(r.get("after_hours") or {}).get("discount_pct") for r in adr])
    adr_ah_n = sum(1 for r in adr if (r.get("after_hours") or {}).get("discount_pct") is not None)
    kweb = _ext_pct("KWEB")
    fxi = _ext_pct("FXI")

    out["open_bias"] = {
        "us_megacap_close_pct_mean": _mean(reg_pct),
        "us_megacap_ah_pct_mean": _mean(ah_pct),
        "es_pct": es, "nq_pct": nq, "a50_pct": a50, "vix_fut_pct": vix_f,
        "adr_discount_mean": adr_reg,
        "adr_discount_ah_mean": adr_ah, "adr_ah_coverage": adr_ah_n,
        "kweb_ah_pct": kweb, "fxi_ah_pct": fxi,
    }

    # ---------- 2) 持续性 / 反转线索（背离） ----------
    clues: list[str] = []
    risk = 0

    # 2.1 常规盘与延展时段反向 → 隔夜情绪未确认，开盘容易反复
    # v3：新浪 gb_ 的 f[21..24] 在美股盘前时段(ET 04:00–09:30)会被盘前价占用，
    # 这时它不是「盘后确认」，只能当「盘前风向」，且不计入反转共振分。
    mix = (data.get("us_afterhours") or {}).get("window_mix") or {}
    out["open_bias"]["ext_window_mix"] = mix
    ext_is_pre = bool(mix.get("pre_market")) and not mix.get("after_hours")
    # 全局口径标签：gb_ 的 f[21..24] 在美股盘前时段会被盘前价占用，ADR/KWEB/FXI 同源，必须一起改名
    ext_lbl = "盤前" if ext_is_pre else "盤後"
    _el = ext_lbl
    out["ext_label"] = ext_lbl
    if ext_is_pre:
        out["open_bias"]["ext_is_pre_market"] = True
        out["open_bias"]["adr_ext_mean_is_pre"] = True
    # v3.4（fix.txt 一.2）：均值必须同口径比较。延展时段只覆盖部分 ADR，
    # 拿「4 只的延展均值」去比「6 只的常规盘均值」会得出假的「明显偏负」。
    _both = [r for r in adr if (r.get("after_hours") or {}).get("discount_pct") is not None
             and (r.get("regular") or {}).get("discount_pct") is not None]
    _reg_common = _mean([(r.get("regular") or {}).get("discount_pct") for r in _both])
    out["open_bias"]["adr_common_n"] = len(_both)
    out["open_bias"]["adr_discount_mean_common"] = _reg_common
    if _both and adr_ah is not None and _reg_common is not None:
        _d = adr_ah - _reg_common
        out["open_bias"]["adr_common_delta"] = round(_d, 3)
        _sent = ("基本持平（变化不足 0.15pp），**不得寫「明顯偏負/折價擴大」**"
                 if abs(_d) < 0.15 else f"同口径下延展較常規盤{'擴大' if _d < 0 else '收窄'} {abs(_d):.2f}pp")
        clues.append(f"ADR 同口径比較（{len(_both)} 只同時有常規盤與延展報價）：常規盤均值 {_reg_common:+.2f}% vs "
                     f"延展均值 {adr_ah:+.2f}% → {_sent}；"
                     f"（全樣本 {len(adr)} 只的常規盤均值 {adr_reg:+.2f}% 口径不同，不可直接對比）")
    a, b = _sign(_mean(reg_pct)), _sign(_mean(ah_pct))
    if ext_is_pre:
        out["open_bias"]["ext_is_pre_market"] = True
        clues.append("注意：gb_ f[21..24] 本期為美股**盤前**報價（ET 04:00–09:30），不是盤後確認 → "
                     "它對「下一交易日港股開盤」的时点反而更贴近，但口徑必須寫「盤前」；"
                     "「常規盤 vs 盤後」的背离判斷本期不計分，改以 ES/NQ/A50 期指為準")
    elif a and b and a != b:
        clues.append(f"美股七巨頭常規盤（{'+' if a > 0 else '-'}）與盤後（{'+' if b > 0 else '-'}）方向相反 → "
                     "隔夜方向未獲盤后確認，高/低開後延續性存疑")
        risk += 1
    elif a and b and a == b:
        clues.append("美股常規盤與盤後同向 → 开盘方向延续性较强")

    # 2.2 期指与 ADR 盘后折溢价反向 → 科网与大市分歧
    c = _sign(nq)
    d = _sign(adr_ah)
    if c and d and c != d:
        clues.append(f"納指期貨 {nq:+.2f}% 與 ADR {_el}均值折溢價 {adr_ah:+.2f}% 方向相反 → "
                     "大市与中概/科网权重背离，指数容易被权重股带偏")
        risk += 1

    # 2.3 夜期升水 + 恒指前一日尾盘走弱（收在当日区间下沿）→ 高开后回吐
    f4 = data.get("futures") or {}
    cash = f4.get("hsi_cash") or {}
    basis = _num(f4.get("basis"))
    # 盘中采集时程序会把基差标 suspect（期现同为盘中值，不能当「夜期指向」用）
    basis_ok = basis is not None and not f4.get("basis_suspect")
    if basis is not None and not basis_ok:
        clues.append("基差為盤中口徑（basis_suspect=true），本期不用它判斷隔夜指向")
    hist = (data.get("hsi_history") or {}).get("HSI") or []
    last_bar = hist[-1] if hist else {}
    day_pos = None
    hi, lo, cl = _num(last_bar.get("high")), _num(last_bar.get("low")), _num(last_bar.get("close"))
    if hi and lo and cl is not None and (hi - lo):
        rng = hi - lo
        day_pos = round((cl - lo) / rng, 2)   # 0=贴日低, 1=贴日高
    if day_pos is not None:
        out["last_day_close_position"] = day_pos
        if basis_ok and day_pos <= 0.25 and _sign(basis) > 0:
            clues.append(f"恒指上一交易日收在當日區間下沿（位置 {day_pos:.2f}）但夜期升水 "
                         f"{basis:+.0f} 點 → 低開拉回後若上攻乏力的概率上升；"
                         "若高开則高開低走風險上升")
            risk += 1
        elif basis_ok and day_pos >= 0.75 and _sign(basis) < 0:
            clues.append(f"恒指上一交易日收在當日區間上沿（位置 {day_pos:.2f}）但夜期貼水 {basis:+.0f} 點 → "
                         "高開低走（獲利回吐）概率上升")
            risk += 1

    # 2.4 隐含跳空指向（只在盘前窗口有意义）：夜期最新价 − 上一交易日现货收盘
    tm = data.get("timing") or {}
    fut_last = _num((f4.get("futures") or {}).get("last"))
    prev_close = _num(last_bar.get("close"))
    if tm.get("hk_phase") == "pre_open" and fut_last and prev_close:
        out["open_bias"]["implied_gap_pts"] = round(fut_last - prev_close, 1)
        out["open_bias"]["implied_gap_note"] = "夜期最新 vs 上一交易日現貨收盤＝盤前窗口的隱含跳空指向"
    else:
        out["open_bias"]["implied_gap_pts"] = None
        out["open_bias"]["implied_gap_note"] = (
            "非盤前窗口（" + str(tm.get("hk_phase") or "未標注") +
            "）：期貨與現貨同為當日數據，兩者之差只是期現基差，不能當作開盤指向")
    if prev_close:
        out["open_bias"]["hk_reference_close"] = prev_close

    # 2.5 上一交易日自身的路径（反转形态是否已在盘中演练过）
    if len(hist) >= 2:
        pcl = _num(hist[-2].get("close"))
        op = _num(last_bar.get("open"))
        cl2 = _num(last_bar.get("close"))
        if pcl and op is not None and cl2 is not None:
            g, mv = op - pcl, cl2 - op
            path = (("高開" if g > DIR_FLAT else "低開" if g < -DIR_FLAT else "平開")
                    + ("高走" if mv > DIR_FLAT else "低走" if mv < -DIR_FLAT else "震盪"))
            out["last_day_path"] = {"gap_pts": round(g, 1), "close_minus_open_pts": round(mv, 1),
                                    "path": path, "date": last_bar.get("date")}
            if path in ("高開低走", "低開高走"):
                clues.append(f"上一交易日（{last_bar.get('date')}）本身即為「{path}」"
                             f"（跳空 {g:+.0f} 點、收盤較開盤 {mv:+.0f} 點）→ 反轉形態剛在盤中演練過，"
                             "今日重復同一形态的概率上升")
                risk += 1
            elif path in ("高開高走", "低開低走"):
                clues.append(f"上一交易日為「{path}」单边（跳空 {g:+.0f} 點、收盤較開盤 {mv:+.0f} 點）→ "
                             "趋势延续中，反轉需要新的催化")

    # 2.6 箱体/震荡度量（v3.2：模块 11 缺「盘整震荡」这条路径，需要程序给出可判定的量化依据）
    vol = data.get("hk_stocks") or {}
    ranges, amounts = [], []
    for b in hist:
        hi_b, lo_b = _num(b.get("high")), _num(b.get("low"))
        if hi_b and lo_b and hi_b > lo_b:
            ranges.append(hi_b - lo_b)
        am = _num(b.get("amount_yi_hkd"))
        if am is None:
            raw_amt = _num(b.get("amount_hkd"))
            am = round(raw_amt / 1e8, 2) if raw_amt else None   # 港元 → 億港元
        if am:
            amounts.append(am)
    box: dict[str, Any] = {}
    if ranges:
        avg5 = sum(ranges[-5:]) / len(ranges[-5:])
        box["avg_range_5d_pts"] = round(avg5, 1)
        box["last_range_pts"] = round(ranges[-1], 1)
        box["range_vs_avg5_pct"] = round((ranges[-1] / avg5 - 1) * 100, 1)
        box["range_shrinking"] = ranges[-1] < avg5
    if amounts:   # amounts 已统一为「億港元」
        a_avg5 = sum(amounts[-5:]) / len(amounts[-5:])
        box["avg_turnover_5d_yi_hkd"] = round(a_avg5, 1)
        box["last_turnover_yi_hkd"] = round(amounts[-1], 1)
        box["turnover_ratio_vs_5d"] = round(amounts[-1] / a_avg5, 2) if a_avg5 else None
        box["turnover_shrinking"] = bool(box["turnover_ratio_vs_5d"] and box["turnover_ratio_vs_5d"] < 0.9)
    # 开盘方向「均衡度」：用票差衡量，票差小 → 平开/箱体概率上升
    votes_up = sum(1 for v in (a50, nq, es, adr_ah, kweb, fxi) if v is not None and v > 0)
    votes_dn = sum(1 for v in (a50, nq, es, adr_ah, kweb, fxi) if v is not None and v < 0)
    box["open_votes"] = {"up": votes_up, "down": votes_dn, "balance": abs(votes_up - votes_dn)}
    ig = out["open_bias"].get("implied_gap_pts")
    if ig is not None and ranges:
        box["implied_gap_vs_avg_range"] = round(abs(ig) / (sum(ranges[-5:]) / len(ranges[-5:])), 2)
    osc = 0
    osc_clues = []
    if box.get("open_votes", {}).get("balance", 9) <= 1:
        osc += 1
        osc_clues.append(f"開盤方向票多{votes_up}/空{votes_dn}，接近平衡 → 平開或箱體整理的概率上升")
    if box.get("implied_gap_vs_avg_range") is not None and box["implied_gap_vs_avg_range"] < 0.5:
        osc += 1
        osc_clues.append(f"隱含跳空只相當於近5日平均振幅的 {box['implied_gap_vs_avg_range']:.2f} 倍（<0.5）"
                         "→ 跳空幅度本身不足以形成单边")
    if box.get("range_shrinking"):
        osc += 1
        osc_clues.append(f"昨日振幅 {box['last_range_pts']:.0f} 點 < 近5日均值 {box['avg_range_5d_pts']:.0f} 點"
                         "（波動收縮）→ 容易走出區間震盪，突破後才谈趋势")
    if box.get("turnover_shrinking"):
        osc += 1
        osc_clues.append(f"恒指成交 {box['last_turnover_yi_hkd']} 億港元，為近5日均量的 "
                         f"{box['turnover_ratio_vs_5d']} 倍（縮量）→ 承接与抛压都有限，倾向拉锯")
    if box:
        box["oscillation_score"] = osc          # 0-4，与 reversal_risk_score 并列看
        box["oscillation_clues"] = osc_clues
        # v3.3（fix.txt 四.3）：程序直接给出「开盘箱体」上下沿，避免模型把箱体和全日区间混用
        # 参考收盘价：优先日 K 最后一根，其次 hsi 快照的 prev_close（v3.7：修掉
        # 「hsi_history 缺失时引用后面才定义的 closes」导致的 UnboundLocalError）
        _ref = (_num(hist[-1].get("close")) if hist else None) \
            or _num(((data.get("hsi") or {}).get("prev_close"))) \
            or _num(((data.get("hsi") or {}).get("last")))
        _avg5 = box.get("avg_range_5d_pts")
        if _ref and _avg5:
            _half = _avg5 / 2.0
            box["ref_close"] = round(_ref, 2)
            box["box_low"] = round(_ref - _half)
            box["box_high"] = round(_ref + _half)
            box["box_note"] = (f"開盤箱体＝参考收盤 {_ref:,.0f} ± 0.5×近5日平均振幅（{_half:.0f} 點）"
                               f"＝{box['box_low']:,.0f}–{box['box_high']:,.0f}（不是全日区間，別與 base_low/base_high 混用）")
        out["box"] = box
        out["oscillation_score"] = osc
        clues.extend(osc_clues)

    # ---------- 3) 结构位置：牛熊街货带（杀牛/杀熊） ----------
    cs = data.get("cbbc_street") or {}
    spot = _num(cash.get("last"))
    bh = (cs.get("bull_heavy") or {}).get("band")
    sh = (cs.get("bear_heavy") or {}).get("band")

    def _mid(band: Optional[str]) -> Optional[float]:
        if not band:
            return None
        try:
            lo, hi = band.split("-")
            return (float(lo) + float(hi)) / 2
        except (ValueError, AttributeError):
            return None

    bull_mid, bear_mid = _mid(bh), _mid(sh)
    struct: dict[str, Any] = {"bull_heavy_band": bh, "bear_heavy_band": sh,
                              "bull_heavy_mid": bull_mid, "bear_heavy_mid": bear_mid,
                              "spot": spot, "basis": basis}
    # v3.4（fix.txt 一.4）：「牛证重货带相对稀疏」这种说法要靠单带量与总街货两个数支撑，
    # 实测牛证单带 1,003.7 张 > 熊证单带 986.3 张，但牛证总街货 < 熊证总街货 —— 两者不能混为一谈。
    # v3.9 修正：源头给的重货带是 {"band":…, "count":…}，不是 {"oi":…}。读错键让
    # bull_heavy_oi/bear_heavy_oi 一直是 None → band_oi_note、「稀疏」矛盾复核、
    # 以及街货图上的重货带张数全都静默失效（11-02~11-09 每天如此）。
    def _heavy_oi(h: Any) -> Optional[float]:
        h = h or {}
        v = h.get("oi")
        if v is None:
            v = h.get("count")
        return _num(v)

    _bo, _so = _heavy_oi(cs.get("bull_heavy")), _heavy_oi(cs.get("bear_heavy"))
    struct["bull_heavy_oi"], struct["bear_heavy_oi"] = _bo, _so
    _bt = sum(v for _, v in (cs.get("bull") or []) if isinstance(v, (int, float)))
    _st = sum(v for _, v in (cs.get("bear") or []) if isinstance(v, (int, float)))
    struct["bull_total_oi"], struct["bear_total_oi"] = round(_bt, 1), round(_st, 1)
    struct["listed_bands_note"] = ("此處合計＝街貨圖展示的 10 檔合計，不是全场街貨；"
                                   "全场口径以網站披露的占比為準")
    _pcts = [float(x) for x in re.findall(r"([0-9.]+)\s*%", str(cs.get("ratio") or ""))]
    if len(_pcts) >= 2:
        struct["bull_share_pct"], struct["bear_share_pct"] = _pcts[0], _pcts[1]

    # v3.9：为「把牛熊街货叠加到恒指图上」准备的数据层（归一化档位 + 攻击目标候选）。
    # 攻击目标的定义：该侧**张数前三**的档位里，离现价最近的那一档——牛证在现价下方（下破可杀牛）、
    # 熊证在现价上方（上破可杀熊）。这不是预测，只是「哪一边更容易被当靶子打」的位置描述。
    def _bands_of(rows: Any) -> list:
        outb: list = []
        for r in (rows or []):
            k = v = None
            if isinstance(r, dict):
                k = r.get("band") or r.get("strike") or r.get("low")
                v = r.get("oi") if r.get("oi") is not None else r.get("count")
                k = str(k).split("-")[0] if k is not None else None
            elif isinstance(r, (list, tuple)) and len(r) >= 2:
                k, v = r[0], r[1]
            k2, v2 = _num(k), _num(v)
            if k2 and v2 is not None:
                low = int(k2) // 100 * 100
                outb.append({"band_low": low, "band": f"{low}-{low + 99}", "oi": float(v2)})
        return outb

    struct["bull_bands"], struct["bear_bands"] = _bands_of(cs.get("bull")), _bands_of(cs.get("bear"))

    def _nearest_target(bands: list, side: str) -> Optional[dict]:
        if not bands or spot is None:
            return None
        top = sorted(bands, key=lambda b: b["oi"], reverse=True)[:3]
        if side == "bear":
            cand = [b for b in top if b["band_low"] >= spot]
            pick = min(cand, key=lambda b: b["band_low"] - spot) if cand else max(top, key=lambda b: b["band_low"])
        else:
            cand = [b for b in top if b["band_low"] + 99 <= spot]
            pick = min(cand, key=lambda b: spot - b["band_low"]) if cand else min(top, key=lambda b: b["band_low"])
        if not pick:
            return None
        mid = pick["band_low"] + 50
        d = round(mid - spot, 1)
        return {"band": pick["band"], "oi": pick["oi"], "mid": mid, "dist_pts": d, "side": side,
                "why": (f"熊證張數前三的檔位中距現貨最近（{abs(d):,.0f} 點）→ 上破至此易殺熊"
                        if side == "bear" else
                        f"牛證張數前三的檔位中距現貨最近（{abs(d):,.0f} 點）→ 回落至此易殺牛")}

    struct["attack_bear"] = _nearest_target(struct["bear_bands"], "bear")
    struct["attack_bull"] = _nearest_target(struct["bull_bands"], "bull")
    if _bo and _so:
        struct["band_oi_note"] = (f"單帶街貨：牛 {struct['bull_heavy_band']}＝{_bo:,.1f} "
                                  f"{'≥' if _bo >= _so else '<'} 熊 {struct['bear_heavy_band']}＝{_so:,.1f}；"
                                  f"總街貨：牛 {_bt:,.1f} {'<' if _bt < _st else '≥'} 熊 {_st:,.1f}。"
                                  "「單帶不稀疏」與「總量较少」是两件事，措辞不要混用")
    if spot and bull_mid:
        struct["dist_to_bull_heavy_pts"] = round(spot - bull_mid, 1)
        if 0 <= spot - bull_mid <= 250:
            clues.append(f"現貨距牛證重貨帶 {bh} 僅 {spot - bull_mid:.0f} 點 → 一旦回落到該帶可能引發"
                         "「殺牛」加速下跌（高開低走 / 低開低走的放大因子）")
            risk += 1
    if spot and bear_mid:
        struct["dist_to_bear_heavy_pts"] = round(bear_mid - spot, 1)
        if 0 <= bear_mid - spot <= 250:
            clues.append(f"現貨距熊證重貨帶 {sh} 僅 {bear_mid - spot:.0f} 點 → 上破該帶可能引發"
                         "「殺熊」加速上行（低開高走 / 高開高走的放大因子）")
            risk += 1
    # 六日街货趋势（v3：sources 已统一为「舊→新」，最后一项＝最新交易日）
    # 旧快照（v2 及更早）没有 order 标注 → 顺序不确定，不据此判趋势，避免给出方向错误的线索
    h6 = cs.get("history") or {}
    ordered = str(h6.get("order") or "").startswith("舊")
    bull6 = [_num(v) for v in (h6.get("bull") or [])]
    bull6 = [v for v in bull6 if v is not None]
    bear6 = [_num(v) for v in (h6.get("bear") or [])]
    bear6 = [v for v in bear6 if v is not None]
    if not ordered and (bull6 or bear6):
        struct_note = "未知（快照未標注序列方向）"
    else:
        struct_note = None
    if len(bull6) >= 2 and len(bear6) >= 2 and struct_note is None:
        # v3.3（fix.txt #7）：不能用「首→尾」两点就写「递增」。
        # 实测牛证序列 7505→7035→7102→7819→7469→7709：首尾是增，但中间两次回落，
        # 写成「递增」会夸大拥挤程度。现在区分：嚴格遞增/嚴格遞減/整體增加（中間有回落）/整体减少/大致持平。
        def _trend6(seq: list[float]) -> tuple[str, float]:
            net = (seq[-1] / seq[0] - 1) * 100 if seq[0] else 0.0
            if all(seq[i] >= seq[i - 1] for i in range(1, len(seq))):
                return "嚴格遞增", net
            if all(seq[i] <= seq[i - 1] for i in range(1, len(seq))):
                return "嚴格遞減", net
            if net > 1:
                return f"整體增加（中間有回落，{net:+.1f}%）", net
            if net < -1:
                return f"整體減少（中間有反彈，{net:+.1f}%）", net
            return "大致持平", net
        struct["bull_6d_trend"], _bn = _trend6(bull6)
        struct["bear_6d_trend"], _rn = _trend6(bear6)
        struct["bull_6d_net_pct"], struct["bear_6d_net_pct"] = round(_bn, 1), round(_rn, 1)
        # 供逻辑判断用的布尔量（别再拿字符串做等值比较）
        struct["bull_6d_up"], struct["bear_6d_up"] = _bn > 1, _rn > 1
        struct["bull_6d_strict"], struct["bear_6d_strict"] = (struct["bull_6d_trend"] == "嚴格遞增",
                                                              struct["bear_6d_trend"] == "嚴格遞增")
        struct["bull_6d_from_to"] = [round(bull6[0], 1), round(bull6[-1], 1)]
        struct["bear_6d_from_to"] = [round(bear6[0], 1), round(bear6[-1], 1)]
        if struct["bear_6d_up"] and not struct["bull_6d_up"]:
            clues.append("六日街貨：熊證增加、牛證減少 → 悲观拥挤，上破熊證重貨帶易觸發軋空式反彈（低開高走催化）")
            risk += 1
        elif struct["bull_6d_up"] and not struct["bear_6d_up"]:
            clues.append("六日街貨：牛證增加、熊證減少 → 乐观拥挤，回落至牛證重貨帶易觸發多頭踩踏（高開低走催化）")
            risk += 1
    if struct_note:
        struct["bull_6d_trend"] = struct["bear_6d_trend"] = struct_note
    out["structure"] = struct

    # ---------- 4) 资金与情绪 ----------
    sbh = [h for h in ((data.get("southbound") or {}).get("history") or []) if h.get("total") is not None]
    flow: dict[str, Any] = {"south_5d_sum": None, "south_streak": None}
    if sbh:
        tots = [_num(h.get("total")) for h in sbh[-5:]]
        tots = [t for t in tots if t is not None]
        if tots:
            flow["south_5d_sum"] = round(sum(tots), 2)
        s0 = _sign(sbh[-1].get("total"))
        n = 0
        for h in reversed(sbh):
            if _sign(h["total"]) == s0 and s0:
                n += 1
            else:
                break
        flow["south_streak_days"], flow["south_streak_dir"] = n, ("流入" if s0 > 0 else "流出")
        # 连续天数受历史窗口限制（sources 只回传近 10 条），触及窗口上限时要标「≥」
        flow["south_streak_capped"] = (n >= len(sbh))
        streak_txt = f"{'≥' if flow['south_streak_capped'] else ''}{n} 日{flow['south_streak_dir']}"
        if s0 < 0 and n >= 3:
            clues.append(f"南向連續 {streak_txt}淨流出（5 日合計 {flow['south_5d_sum']:+.2f} 億）→ "
                         "承接力弱，反彈高度受限（高開低走概率上升）")
            risk += 1
        elif s0 > 0 and n >= 3:
            clues.append(f"南向連續 {streak_txt}淨流入（5 日合計 {flow['south_5d_sum']:+.2f} 億）→ "
                         "回落有承接（低開高走概率上升）")
            risk += 1
    if vix_f is not None and vix_f >= 5:
        clues.append(f"VIX 期貨 {vix_f:+.2f}%（升波）→ 波動放大，日內反抽/杀跌更容易走扩")
        risk += 1
    out["flow"] = flow

    # ---------- 5) 技术位置 ----------
    if len(hist) >= 6:
        closes = [_num(x.get("close")) for x in hist]
        closes = [c for c in closes if c is not None]
    else:
        closes = []
    if len(closes) >= 6:
        hs = [_num(x.get("high")) or _num(x.get("close")) for x in hist]
        ls = [_num(x.get("low")) or _num(x.get("close")) for x in hist]
        hs = [v for v in hs if v is not None]
        ls = [v for v in ls if v is not None]
        out["technicals"] = {"hsi_5d_change_pct": round((closes[-1] / closes[-6] - 1) * 100, 2),
                             "ma5": round(sum(closes[-5:]) / 5, 2),
                             "ma10": round(sum(closes[-10:]) / 10, 2) if len(closes) >= 10 else None,
                             # v3.9：日 K 扩到 30 根后，「最高/最低」必须写清窗口，
                             # 否则「近5日最高」会变成“近30日最高”（11-05 之前只有 12 根，误差小）
                             "recent_high_5d": max(hs[-5:]) if hs else None,
                             "recent_low_5d": min(ls[-5:]) if ls else None,
                             "window_bars": len(hs),
                             "recent_high": max(hs) if hs else None,
                             "recent_low": min(ls) if ls else None}
        ma5 = out["technicals"]["ma5"]
        if ma5 and spot:
            out["technicals"]["spot_vs_ma5_pct"] = round((spot / ma5 - 1) * 100, 2)

    # ---------- 4.6) 散户拥挤度：三个独立代理投票（v3.6）----------
    # 单一代理噪音大（牛熊证街货含发行商对冲、T+1；南向不是纯散户；杠反ETF份额才是散户申赎），
    # 所以要求≥2 票同向才定义「散户方向」，否则记中性、不下注。
    prox: dict[str, Any] = {"votes": {}, "watch": {}, "detail": [], "crowd": None,
                            "contrarian_side": None}
    # ① 牛熊證：优先用「网站自身披露的街货占比」，与模块 9 同一口径。
    #    上一版用 bands 求和（牛 6,290.7 vs 熊 5,069.2）而模块 9 用占比（43.2% vs 56.8%），
    #    两处数字不同 → 读者以为结论翻转（fix.txt 三.2）。
    _rs = str((data.get("cbbc_street") or {}).get("ratio") or "")
    _pct = [float(x) for x in re.findall(r"([0-9.]+)\s*%", _rs)]
    _bt, _stt = struct.get("bull_total_oi"), struct.get("bear_total_oi")
    if len(_pct) >= 2:
        _bp, _sp = _pct[0], _pct[1]
        _v = "偏多" if _bp > _sp else ("偏空" if _sp > _bp else "中性")
        prox["votes"]["cbbc"] = _v
        _alt = (f"（附 bands 求和口径：牛 {_bt:,.1f} vs 熊 {_stt:,.1f}；两个口径定义不同，不是结论翻转）"
                if _bt and _stt else "")
        prox["detail"].append(f"① 牛熊證街貨占比（與模塊 9 同口径）：牛 {_bp:.1f}% vs 熊 {_sp:.1f}% → 散户{_v}"
                              f"{_alt}；含发行商对冲、T+1 披露，纯度有限")
    elif _bt and _stt:
        _v = "偏多" if _bt > _stt else "偏空"
        prox["votes"]["cbbc"] = _v
        prox["detail"].append(f"① 牛熊證街貨（bands 求和口径，网站占比缺失时的兜底）：牛 {_bt:,.1f} vs "
                              f"熊 {_stt:,.1f} → 散户{_v}；含发行商对冲、T+1，纯度有限")
    # ② 南向：明确这是「散户方向票」，不是「反向操作票」（fix.txt 三.3）
    if sbh:
        _sv = _num(sbh[-1].get("total"))
        if _sv is not None:
            _v2 = "偏多" if _sv > 0 else "偏空"
            prox["votes"]["south"] = _v2
            prox["detail"].append(f"② 南向（港股通）最新 {_sv:+.2f} 億、連續 "
                                  f"{flow.get('south_streak_days') or 0} 日{flow.get('south_streak_dir') or '—'}"
                                  f" → 散户方向{_v2}（此为方向票；反向操作方向见表内「反向方向」列）。"
                                  "研报口径提示：南向的反向价值集中在**买端**（大幅流入后表现差），"
                                  "卖端更接近顺向 → 这一票纯度中等，最终胜率以我们自己的样本为准")
    # ③ 杠反 ETF：份额差分未就绪前**只观察、不计入正式票**（fix.txt 三.4）
    li = data.get("li_etf") or {}
    lrows = li.get("rows") or []
    if lrows:
        lg = [r for r in lrows if r.get("side") == "long"]
        sh = [r for r in lrows if r.get("side") == "short"]

        def _mean_key(rows_, key):
            vals = [_num(r.get(key)) for r in rows_ if _num(r.get(key)) is not None]
            return (sum(vals) / len(vals)) if vals else None
        lc, sc = _mean_key(lg, "units_chg_pct"), _mean_key(sh, "units_chg_pct")
        basis = "units_chg_pct"
        formal = lc is not None or sc is not None
        if not formal:
            lc, sc = _mean_key(lg, "turnover_ratio_vs_5d"), _mean_key(sh, "turnover_ratio_vs_5d")
            basis = "turnover_ratio_vs_5d"
        if lc is not None or sc is not None:
            lc = lc if lc is not None else 0.0
            sc = sc if sc is not None else 0.0
            _v3 = "偏多" if lc > sc else ("偏空" if sc > lc else "中性")
            prox["li_detail"] = {"long_mean": round(lc, 3), "short_mean": round(sc, 3), "basis": basis,
                                 "n_long": len(lg), "n_short": len(sh), "formal": formal,
                                 "note": li.get("note") or ""}
            if formal:
                prox["votes"]["li_etf"] = _v3
                prox["detail"].append(f"③ 杠反 ETF **份額變化**：多方工具 {lc:+.2f}% vs 空方工具 {sc:+.2f}%"
                                      f"（{len(lg)} 多 / {len(sh)} 空）→ 散户{_v3}（正式票）")
            else:
                prox["watch"]["li_etf"] = _v3
                prox["detail"].append(f"③ 杠反 ETF（**观察，不计入正式票**）：成交額放量 多方 {lc:.2f}× vs "
                                      f"空方 {sc:.2f}×（{len(lg)} 多 / {len(sh)} 空，样本偏少）→ 方向提示{_v3}；"
                                      "份額差分就绪后才转为正式票（样本与口径都还在建立中，不说「纯度最高」这种话）")
    if prox["votes"]:
        from collections import Counter as _C2
        cnt = _C2(prox["votes"].values())
        top, n_top = cnt.most_common(1)[0]
        prox["crowd"] = top if n_top >= 2 else "中性"
        prox["n_votes"] = len(prox["votes"])
        prox["agree"] = n_top
        prox["vote_detail"] = prox["votes"]
        prox["counts"] = dict(cnt)
        prox["contrarian_side"] = ({"偏多": "偏空（反指：做空/避高开）", "偏空": "偏多（反指：做多/避低开）"}
                                   .get(prox["crowd"]))
        prox["label"] = (f"{prox['crowd']}（正式票 {prox['n_votes']} 票 = {prox['counts']}，"
                         f"最大同向 {n_top} 票，{'达到' if n_top >= 2 else '未达到'} ≥2 票门槛）")
    elif prox["watch"]:
        prox["crowd"] = "中性"
        prox["label"] = f"中性（无正式票，仅观察 {list(prox['watch'].items())}）"
    out["retail_proxies"] = prox

    # ---------- 5) 利率曲线（v3.4，fix.txt 一.1）：防止把 10Y>3M 说成「倒挂」 ----------
    yl = (data.get("rates_assets") or {}).get("yields") or {}
    y10, y5, y3m, y2 = _num(yl.get("y10")), _num(yl.get("y5")), _num(yl.get("y3m")), _num(yl.get("y2"))
    cur: dict[str, Any] = {"y10": y10, "y5": y5, "y3m": y3m, "y2": y2,
                           "spread_10y3m_bp": (round((y10 - y3m) * 100, 1)
                                               if y10 is not None and y3m is not None else None),
                           "spread_5y10y_bp": (round((y5 - y10) * 100, 1)
                                               if y5 is not None and y10 is not None else None),
                           "spread_2y10y_bp": None,
                           "can_judge_2s10s": y2 is not None,
                           "curve_state": "數據不足（關鍵期限缺失）"}
    if cur["spread_10y3m_bp"] is not None:
        if cur["spread_10y3m_bp"] > 0:
            cur["curve_state"] = (f"10Y-3M = {cur['spread_10y3m_bp']:+.1f}bp，**正斜率（未倒挂）**；"
                                  "正文不得寫「長短利差倒挂」"
                                  + ("；2Y 缺失 → 2s10s 無法判斷" if y2 is None else ""))
            clues.append(f"利率曲線：10Y-3M {cur['spread_10y3m_bp']:+.1f}bp 為正 → 無「倒挂」一说"
                         + ("（2Y 暫缺，2s10s 不判）" if y2 is None else ""))
        else:
            cur["curve_state"] = f"10Y-3M = {cur['spread_10y3m_bp']:+.1f}bp，曲線倒挂"
    if y2 is not None and y10 is not None:
        cur["spread_2y10y_bp"] = round((y10 - y2) * 100, 1)
    out["rates_curve"] = cur

    # ---------- 5b) 恒指技术分析（v4.1）：程序一次算好均线/MACD/RSI/KDJ/布林/波段/缺口/周线 ----------
    # 用户要求「简报里也提供恒指的技术分析」。沿用 v2 起的硬规则：指标由程序从日K（前复权）
    # 计算并给出结论，模型只能引用，不得自算。日K只有 260 根 → 预热不足的指标明写「數據不足」。
    ta = _ta_block(hist, struct.get("spot"))
    out["technicals_ta"] = ta

    # ---------- 6) 支持/阻力阶梯（v3.4，fix.txt 一.5/六；v4.1 并入技术指标位）：按距离排序 ----------
    _spot = struct.get("spot") or (closes[-1] if closes else None)
    _tech = out.get("technicals") or {}          # 数据不足时 technicals 可能不存在，别 KeyError
    cands: list[tuple[float, str]] = []
    for lvl, lab in [(_num(_tech.get("ma5")), "MA5"), (_num(_tech.get("ma10")), "MA10"),
                     (_num(box.get("box_high")), "開盤箱体上沿"), (_num(box.get("box_low")), "開盤箱体下沿"),
                     (_num(struct.get("bull_heavy_mid")), f"牛證重貨帶({struct.get('bull_heavy_band')})"),
                     (_num(struct.get("bear_heavy_mid")), f"熊證重貨帶({struct.get('bear_heavy_band')})"),
                     # v3.9：把「攻击目标」档位（该侧张数前三中离现价最近的一档）也纳入阶梯，
                     # 这样模块 10 的支持/阻力与叠加图上的标注是同一批位置，不会各说各话。
                     (_num((struct.get("attack_bull") or {}).get("mid")),
                      f"牛證攻擊目標({(struct.get('attack_bull') or {}).get('band')})"),
                     (_num((struct.get("attack_bear") or {}).get("mid")),
                      f"熊證攻擊目標({(struct.get('attack_bear') or {}).get('band')})")]:
        if lvl:
            cands.append((lvl, lab))
    if len(hist) >= 5:
        _hi = _num(max((b.get("high") or 0) for b in hist[-5:]))
        _lo = _num(min((b.get("low") or 0) for b in hist[-5:]))
        if _hi:
            cands.append((_hi, "近5日最高"))
        if _lo:
            cands.append((_lo, "近5日最低"))
    # v4.1：技术指标位也进同一张阶梯表——同一条支持/阻力表里既有结构位（牛熊街货）也有
    # 技术位（均线/布林/52周/波段共振），全部按离现价距离排序，杜绝模型另起一套价位。
    _ta_cand: list[tuple[float, str]] = []
    for _p, _v in ((ta.get("mas") or {}).items()):
        _v = _num(_v)
        if _v:
            _ta_cand.append((_v, f"TA MA{_p}"))
    for _k, _lab in (("boll_mid", "布林中軌(MA20)"), ("boll_up", "布林上軌"), ("boll_low", "布林下軌"),
                     ("week52_high", "52週最高"), ("week52_low", "52週最低")):
        _v = _num(ta.get(_k))
        if _v:
            _ta_cand.append((_v, _lab))
    for _c in ((ta.get("clusters") or {}).get("top") or []) + ((ta.get("clusters") or {}).get("bottom") or []):
        _v = _num(_c.get("level"))
        if _v:
            _ta_cand.append((_v, _c.get("label") or "波段高低"))
    # 同一条 MA 可能与旧 technicals 里的 MA5/MA10 数值重复：先去重（先到先得，保留短标签）。
    _pre = {round(l, 2) for l, _ in cands}
    for _v, _lab in _ta_cand:
        if round(_v, 2) not in _pre:
            cands.append((_v, _lab))
    ladder: dict[str, Any] = {"resistances": [], "supports": []}
    if _spot and cands:
        seen: set[float] = set()
        for lvl, lab in sorted(cands, key=lambda x: abs(x[0] - _spot)):
            if lvl in seen:
                continue
            seen.add(lvl)
            row = {"level": round(lvl, 2), "label": lab, "dist_pts": round(lvl - _spot, 1),
                   "dist_pct": round((lvl / _spot - 1) * 100, 2)}
            (ladder["resistances"] if lvl >= _spot else ladder["supports"]).append(row)
        # v4.1：4 → 6 档：并入均线/布林/52周/波段共振后，只留 4 条会把「開盤箱体上下沿」挤掉。
        ladder["resistances"] = sorted(ladder["resistances"], key=lambda r: r["level"])[:6]
        ladder["supports"] = sorted(ladder["supports"], key=lambda r: -r["level"])[:6]
        ladder["spot"] = round(_spot, 2)
    out["ladder"] = ladder
    # 阶梯表出来后回填「离现价最近的技术位」：与模块 10 用同一批价位，不会两套附近。
    if ta.get("status") == "ok":
        _na, _nb = _ta_near_levels(ta, ladder)
        ta["near_above"] = [{"level": _na[0], "label": _na[1]}] if _na else []
        ta["near_below"] = [{"level": _nb[0], "label": _nb[1]}] if _nb else []

    out["reversal_risk_score"] = risk          # 0-4：背离/结构/资金共振程度
    out["reversal_clues"] = clues
    return out


# ================= v4.1：恒指技术分析（纯程序，无第三方 TA 库） =================
# 口径全部写进表格下方「可复核」脚注与派生表口径区：
#   - 前复权日K收盘序列（腾讯 fqkline，与走势图同源；复权只影响绝对价位、不影响形态）；
#   - MA=SMA；EMA 递推 α=2/(N+1)，首值=首日收盘（预热偏差随样本衰减）；MACD=EMA12-EMA26、DEA=EMA9(DIF)；
#   - RSI=Wilder(14)；KDJ(9,3,3)：RSV=(C-LL9)/(HH9-LL9)*100，K=(2K'+RSV)/3、D=(2D'+K)/3，K、D 初值 50；
#   - BOLL=MA20±2·σ20（总体标准差 ddof=0）；
#   - 波段高低＝分形法：某根 high 严格高于左右各 TA_PIVOT_LEN(2) 根即为波段高点（low 反之）；
#   - 週線由日K按 ISO 周聚合（当周可能不完整）；
#   - 260 根上限：EMA26≈180 根后可用，RSI14≈90 根，MA250 只剩 11 个数据点 → 只给最新值不给交叉。
_TA_DEF = {"ma": [5, 10, 20, 60, 120, 250], "rsi": 14, "kdj": 9, "boll": 20, "mult": 2.0,
           "pivot": 2, "swing": 60, "tol": 150.0, "gap": 20}


def _cfg(name: str, default):
    """config 里缺该键（旧配置/单测桩）时回退到 _TA_DEF，保证派生层不因此崩。"""
    v = getattr(config, name, None) if config else None
    return default if v is None else v


def _avg(vals: list) -> Optional[float]:
    vals = [_num(v) for v in vals if _num(v) is not None]
    return sum(vals) / len(vals) if vals else None


def _std(vals: list) -> Optional[float]:
    vals = [_num(v) for v in vals if _num(v) is not None]
    if not vals:
        return None
    m = sum(vals) / len(vals)
    return (sum((x - m) ** 2 for x in vals) / len(vals)) ** 0.5


def _ema_series(vals: list[float], n: int) -> list[float]:
    if not vals:
        return []
    a = 2.0 / (n + 1.0)
    out = [vals[0]]
    for v in vals[1:]:
        out.append(a * v + (1 - a) * out[-1])
    return out


def _sma_at(vals: list[float], i: int, n: int) -> Optional[float]:
    if i + 1 < n:
        return None
    return sum(vals[i - n + 1:i + 1]) / n


def _cross_signal(a: list[Optional[float]], b: list[Optional[float]], lookback: int = 5) -> Optional[dict]:
    """最近 lookback 根内 a/b 是否刚交叉。bars_ago=0 即最后一根当日发生。"""
    for back in range(lookback):
        i = len(a) - 1 - back
        if i < 1 or i >= len(b):
            break
        a1, a0, b1, b0 = _num(a[i]), _num(a[i - 1]), _num(b[i]), _num(b[i - 1])
        if None in (a1, a0, b1, b0):
            continue
        if a0 <= b0 and a1 > b1:
            return {"state": "金叉", "bars_ago": back}
        if a0 >= b0 and a1 < b1:
            return {"state": "死叉", "bars_ago": back}
    return None


def _rsi_series(cl: list[float], n: int) -> list[Optional[float]]:
    """Wilder RSI：前 n 段涨跌幅的均值起算，其后 avg=(prev*(n-1)+x)/n。"""
    if len(cl) < n + 1:
        return [None] * len(cl)
    d = [cl[i] - cl[i - 1] for i in range(1, len(cl))]
    up = _avg([x for x in d[:n] if x > 0]) or 0.0
    dn = _avg([-x for x in d[:n] if x < 0]) or 0.0

    def _r(u: float, v: float) -> float:
        if v == 0:
            return 100.0 if u > 0 else 50.0
        return round(100.0 - 100.0 / (1.0 + u / v), 2)

    rs = [None] * n + [_r(up, dn)]
    for x in d[n:]:
        up = (up * (n - 1) + (x if x > 0 else 0.0)) / n
        dn = (dn * (n - 1) + (-x if x < 0 else 0.0)) / n
        rs.append(_r(up, dn))
    return rs


def _kdj_series(hs: list[float], ls: list[float], cs: list[float], n: int) -> tuple[list, list, list]:
    """KDJ(9,3,3)：RSV=(C-LLn)/(HHn-LLn)*100，K=(2K'+RSV)/3，D=(2D'+K)/3，J=3K-2D；K、D 初值 50。"""
    ks: list[float] = []
    ds: list[float] = []
    kp = dp = 50.0
    for i in range(len(cs)):
        if i + 1 < n:
            ks.append(None)
            ds.append(None)
            continue
        hh = max(hs[i - n + 1:i + 1])
        ll = min(ls[i - n + 1:i + 1])
        rsv = 50.0 if hh == ll else (cs[i] - ll) / (hh - ll) * 100.0
        kp = (2.0 * kp + rsv) / 3.0
        dp = (2.0 * dp + kp) / 3.0
        ks.append(kp)
        ds.append(dp)
    js = [round(3 * k - 2 * d, 2) if k is not None and d is not None else None
          for k, d in zip(ks, ds)]
    return ks, ds, js


def _swings(hs: list[float], ls: list[float], k: int) -> tuple[list, list]:
    """分形波段：high 严格高于左右各 k 根＝波段高点（low 反之）。返回 [(下标,价位), ...]。"""
    tops, bots = [], []
    for i in range(k, len(hs) - k):
        if all(hs[i] > hs[i - j] and hs[i] > hs[i + j] for j in range(1, k + 1)):
            tops.append((i, hs[i]))
        if all(ls[i] < ls[i - j] and ls[i] < ls[i + j] for j in range(1, k + 1)):
            bots.append((i, ls[i]))
    return tops, bots


def _gaps_info(os_: list[float], hs: list[float], ls: list[float], lookback: int,
               dates: Optional[list] = None, ref: Optional[float] = None) -> dict:
    """近 lookback 根内的跳空缺口及是否已被回补（向上缺口：之后任意一根 low 跌回前日 high 之下＝回补）。

    nearest_above / nearest_below 一律**相对参考价（现价，缺省取最后一根收盘）**说方向，
    不是按缺口形成方向：向上跳空的缺口带通常挂在现价**下方**（回补＝跌回来），
    向下跳空的缺口带挂在现价**上方**。按形成方向命名会把「上方/下方」写反，读者照做就反了。
    """
    out = {"detected": 0, "unfilled": 0, "nearest_above": None, "nearest_below": None, "items": []}
    n = len(hs)
    for i in range(max(1, n - lookback), n):
        if hs[i - 1] is None or ls[i] is None or hs[i] is None or ls[i - 1] is None:
            continue
        if ls[i] > hs[i - 1]:          # 向上跳空：缺口带 = 前日high ~ 当日low，回补位＝前日 high
            g, b_lo, b_hi, typ = hs[i - 1], hs[i - 1], ls[i], "up"
        elif hs[i] < ls[i - 1]:        # 向下跳空：缺口带 = 当日high ~ 前日low，回补位＝前日 low
            g, b_lo, b_hi, typ = ls[i - 1], hs[i], ls[i - 1], "down"
        else:
            continue
        unfilled = all((ls[j] is not None and ls[j] > g) if typ == "up"
                       else (hs[j] is not None and hs[j] < g) for j in range(i + 1, n))
        out["detected"] += 1
        if unfilled:
            out["unfilled"] += 1
            out["items"].append({"date": (dates[i] if dates and i < len(dates) else None),
                                 "band_lo": round(b_lo, 2), "band_hi": round(b_hi, 2),
                                 "fill_level": round(g, 2), "gap_level": round(g, 2),
                                 "type": typ, "gap_bars_ago": n - 1 - i})
    ref = ref if ref is not None else (hs[-1] if hs and hs[-1] is not None else None)
    if ref is not None:
        _ab = [it["fill_level"] for it in out["items"] if it["fill_level"] > ref]
        _bl = [it["fill_level"] for it in out["items"] if it["fill_level"] < ref]
        out["nearest_above"] = min(_ab) if _ab else None    # 现价上方、离现价最近的回补位
        out["nearest_below"] = max(_bl) if _bl else None    # 现价下方、离现价最近的回补位
    return out


def _cluster_levels(levels: list[float], tol: float) -> list[dict]:
    """把相距 ≤tol 的波段位并成一条（按高→低），返回 [{level, n}]（n=共振的波段个数）。"""
    lv = sorted(levels, reverse=True)
    out: list[dict] = []
    for v in lv:
        if out and abs(out[-1]["level"] - v) <= tol:
            out[-1]["sum"] += v
            out[-1]["n"] += 1
            out[-1]["level"] = round(out[-1]["sum"] / out[-1]["n"], 1)
        else:
            out.append({"level": round(v, 1), "n": 1, "sum": v})
    for c in out:
        c.pop("sum", None)
    return out


def _ta_block(hist: list[dict], spot: Optional[float]) -> dict:
    """恒指技术分析总入口：输入按时间升序的前复权日K，输出指标＋程序结论（全部可复核）。"""
    src = "恒指日K（前復權·騰訊 fqkline，與走勢圖同源）"
    note = "日K不足 20 根 → 本節暫缺"
    if not hist or len(hist) < 20:
        return {"status": "insufficient", "source": src, "note": note}
    cs = [_num(b.get("close")) for b in hist]
    os_ = [_num(b.get("open")) for b in hist]
    hs = [_num(b.get("high")) for b in hist]
    ls = [_num(b.get("low")) for b in hist]
    qs = [_num(b.get("amount_yi_hkd")) for b in hist]      # 成交额（亿港元），源缺时整行暂缺
    if None in cs:
        return {"status": "insufficient", "source": src,
                "note": "日K收盤序列有缺口 → 本節暫缺"}
    spot = _num(spot) or cs[-1]
    P = _cfg("TA_MA_PERIODS", _TA_DEF["ma"]) or _TA_DEF["ma"]
    P = sorted({int(x) for x in P if int(x) > 0})
    n_rsi = int(_cfg("TA_RSI_PERIOD", _TA_DEF["rsi"]))
    n_kdj = int(_cfg("TA_KDJ_PERIOD", _TA_DEF["kdj"]))
    n_boll = int(_cfg("TA_BOLL_PERIOD", _TA_DEF["boll"]))
    mult = float(_cfg("TA_BOLL_MULT", _TA_DEF["mult"]))
    pk = max(1, int(_cfg("TA_PIVOT_LEN", _TA_DEF["pivot"])))
    swing_w = max(2 * pk + 1, int(_cfg("TA_SWING_BARS", _TA_DEF["swing"])))
    tol = float(_cfg("TA_CLUSTER_TOL", _TA_DEF["tol"]))
    gap_n = max(1, int(_cfg("TA_GAP_LOOKBACK", _TA_DEF["gap"])))
    n = len(cs)

    res: dict[str, Any] = {"status": "ok", "bars": n, "source": src, "spot": round(spot, 2),
                           "as_of": hist[-1].get("date"),
                           "mas": {}, "ma_valid_periods": [], "trend_pattern": None,
                           "ma_cross": [], "macd": {}, "rsi": {}, "kdj": {}, "boll": {},
                           "vol": {}, "week52": {}, "swings": {}, "clusters": {},
                           "gaps": {}, "weekly": {}, "trend_score": 0,
                           "trend_summary": "", "clues": [], "notes": []}

    # ---- 均线族与多头/空头排列 ----
    mas: dict[int, Optional[float]] = {}
    for p in P:
        v = _sma_at(cs, n - 1, p)
        mas[int(p)] = None if v is None else round(v, 2)
        if v is not None:
            res["mas"][int(p)] = round(v, 2)
            res["ma_valid_periods"].append(int(p))
    res["mas"] = {int(p): mas[int(p)] for p in P}
    valid = res["ma_valid_periods"]
    seq = [mas[p] for p in valid]                     # 按周期升序
    if len(valid) >= 3:
        # 周期升序后：短均线在长均线「上方」才是多頭排列（先前写反过一次，务必按此口径核对）
        if all(seq[i] > seq[i + 1] for i in range(len(seq) - 1)):
            res["trend_pattern"] = "多頭排列"
        elif all(seq[i] < seq[i + 1] for i in range(len(seq) - 1)):
            res["trend_pattern"] = "空頭排列"
        else:
            res["trend_pattern"] = "纠缠（無明確多空排列）"
    for i in range(len(valid) - 1):
        pa, pb = valid[i], valid[i + 1]           # pa=短周期、pb=长周期
        # 长周期均线在本序列里有效点太少（MA250 仅 11 点）→ 交叉没有统计意义，跳过
        if (n - pb + 1) < 30:
            continue
        sig = _cross_signal([_sma_at(cs, j, pb) for j in range(n)],
                            [_sma_at(cs, j, pa) for j in range(n)], 5)
        if sig:
            res["ma_cross"].append(f"MA{pb} 於 {sig['bars_ago']} 根前{sig['state']} MA{pa}（日線級）")

    # ---- MACD（EMA 首值=首日收盘，属递推口径，非官方「前复权指标」值） ----
    need_macd = 12 + 26 + 9
    if n >= need_macd:
        e12 = _ema_series(cs, 12)
        e26 = _ema_series(cs, 26)
        dif = [a - b for a, b in zip(e12, e26)]
        dea = _ema_series(dif, 9)
        h = [a - b for a, b in zip(dif, dea)]
        hist5 = [round(2 * x, 2) for x in h[-5:]]
        dif5 = [round(x, 2) for x in dif[-5:]]
        sig = _cross_signal(dif, dea, 5)
        res["macd"] = {"dif": round(dif[-1], 2), "dea": round(dea[-1], 2),
                       "hist": round(2 * h[-1], 2), "hist_prev": round(2 * h[-2], 2),
                       "hist_recent5": hist5, "dif_recent5": dif5,
                       "cross": (sig or {}).get("state"), "cross_bars_ago": (sig or {}).get("bars_ago"),
                       "note": f"預熱需 {need_macd} 根，现有 {n} 根，可用"}
        m = res["macd"]
        if m["hist"] > 0:
            res["clues"].append(f"MACD：DIF {m['dif']:+.1f} 在零軸上方、柱體在零上（近5根柱 {hist5}）")
        elif m["hist"] < 0:
            res["clues"].append(f"MACD：DIF {m['dif']:+.1f} 在零軸下方、柱體在零下（近5根柱 {hist5}）")
        if m["cross"]:
            res["clues"].append(f"MACD {m['cross']}（{m['cross_bars_ago']} 根前，日線級，僅為背景）")
    else:
        res["macd"] = {"note": f"樣本不足：MACD(12,26,9) 預熱約需 {need_macd} 根，現有 {n} 根 → 暫缺"}

    # ---- RSI（Wilder） ----
    rs = _rsi_series(cs, n_rsi)
    rv = [x for x in rs[-6:] if x is not None]
    if len(rv) >= 2:
        state = ("超買區（>70）" if rv[-1] > 70 else "超賣區（<30）" if rv[-1] < 30 else "中性（30~70）")
        res["rsi"] = {"period": n_rsi, "value": round(rv[-1], 2), "recent6": [round(x, 2) for x in rv],
                      "state": state, "bars": len(rv)}
        if rv[-1] > 70:
            res["clues"].append(f"RSI{n_rsi}={rv[-1]:.1f} 進入超買區（>70）")
        elif rv[-1] < 30:
            res["clues"].append(f"RSI{n_rsi}={rv[-1]:.1f} 進入超賣區（<30）")
    else:
        res["rsi"] = {"note": f"樣本不足：RSI{n_rsi}（Wilder）預熱約需 {n_rsi * 7} 根，現有 {n} 根 → 暫缺"}

    # ---- KDJ(9,3,3) ----
    ks, ds, js = _kdj_series(hs, ls, cs, n_kdj)
    if n >= n_kdj + 40:              # K、D 是从 50 递推的，给足预热再下结论
        sig = _cross_signal(ks, ds, 5)
        res["kdj"] = {"k": round(ks[-1], 2), "d": round(ds[-1], 2), "j": js[-1],
                      "cross": (sig or {}).get("state"), "cross_bars_ago": (sig or {}).get("bars_ago"),
                      "state": ("高位（K>80）" if ks[-1] > 80 else "低位（K<20）" if ks[-1] < 20 else "中性")}
        if sig:
            res["clues"].append(
                f"KDJ：K={ks[-1]:.1f} {'上穿' if sig['state'] == '金叉' else '下穿'}"
                f" D={ds[-1]:.1f}（{sig['bars_ago']} 根前，日線級）")
    else:
        res["kdj"] = {"note": "樣本不足：KDJ 遞推預熱不夠 → 暫缺"}

    # ---- 布林带（MA20±2σ，总体标准差） ----
    if n >= n_boll:
        mid = _avg(cs[-n_boll:])
        sd = _std(cs[-n_boll:])
        up, low = mid + mult * sd, mid - mult * sd
        bw = (up - low) / mid * 100 if mid else None
        pctb = (spot - low) / (up - low) if up > low else None
        bw52 = [b for b in (
            (lambda mm, ss: ((mm + mult * ss) - (mm - mult * ss)) / mm * 100 if mm else None)(
                _avg(cs[i - n_boll + 1:i + 1]), _std(cs[i - n_boll + 1:i + 1]))
            for i in range(n_boll - 1, n)) if b is not None]
        bw_rank = (sum(1 for b in bw52 if b <= (bw or 0)) / len(bw52) * 100) if bw52 and bw is not None else None
        res["boll"] = {"period": n_boll, "mid": round(mid, 2), "up": round(up, 2), "low": round(low, 2),
                       "bandwidth_pct": round(bw, 2) if bw is not None else None,
                       "pctb": round(pctb, 2) if pctb is not None else None,
                       "bandwidth_rank_pct": round(bw_rank, 1) if bw_rank is not None else None,
                       "sample_n": len(bw52)}
        if pctb is not None:
            if spot > up:
                res["clues"].append(f"收盤 {spot:.0f} 收在布林上軌 {up:.0f} 之外（%B={pctb:.2f}）")
            elif spot < low:
                res["clues"].append(f"收盤 {spot:.0f} 收在布林下軌 {low:.0f} 之外（%B={pctb:.2f}）")
            if bw_rank is not None and bw_rank <= 20:
                res["clues"].append(f"布林帶寬處於近 {len(bw52)} 日偏低區（分位 {bw_rank:.0f}%）＝波動收縮，後續可能放大波動（不是方向信號）")
    else:
        res["boll"] = {"note": f"樣本不足：布林({n_boll},{mult:g}σ) 需 {n_boll} 根 → 暫缺"}

    # ---- 量能（成交额口径，与「近5日均量」同口径） ----
    if all(x is not None for x in qs[-10:]):
        a5 = _avg(qs[-5:])
        a10 = _avg(qs[-10:])
        ratio = (qs[-1] / a5) if a5 else None
        res["vol"] = {"last_yi_hkd": qs[-1], "avg5_yi_hkd": round(a5, 1), "avg10_yi_hkd": round(a10, 1),
                      "last_vs_5d": round(ratio, 2) if ratio is not None else None,
                      "avg5_vs_10d": round(a5 / a10, 2) if a10 else None,
                      "rise": (cs[-1] - cs[-2]) > 0,
                      "unit": "億港元（成交額口徑，非成交量）"}
        if ratio is not None and a5 and a10:
            chg_up = cs[-1] > cs[-2]
            if ratio >= 1.3 and chg_up:
                res["clues"].append(f"放量上行：恒指成交 {qs[-1]:.0f} 億＝近5日均量 {ratio:.2f} 倍")
            elif ratio >= 1.3 and not chg_up:
                res["clues"].append(f"放量下行：恒指成交 {qs[-1]:.0f} 億＝近5日均量 {ratio:.2f} 倍")
            elif ratio <= 0.7:
                res["clues"].append(f"量能萎縮：恒指成交 {qs[-1]:.0f} 億＝近5日均量 {ratio:.2f} 倍")
    else:
        res["vol"] = {"note": "源未給成交額 → 量能維度暫缺"}

    # ---- 52 周高低 ----
    w52 = [b for b in hist[-252:]]
    wh = [_num(b.get("high")) for b in w52]
    wl = [_num(b.get("low")) for b in w52]
    if all(x is not None for x in wh) and all(x is not None for x in wl):
        hi, lo = max(wh), min(wl)
        hi_d = max(i for i, x in enumerate(wh) if x == hi)
        lo_d = max(i for i, x in enumerate(wl) if x == lo)
        res["week52"] = {"high": round(hi, 2), "high_date": w52[hi_d].get("date"),
                         "low": round(lo, 2), "low_date": w52[lo_d].get("date"),
                         "vs_high_pct": round((spot / hi - 1) * 100, 2),
                         "vs_low_pct": round((spot / lo - 1) * 100, 2),
                         "bars": len(w52)}
    else:
        res["week52"] = {"note": "日K高/低序列不全 → 暫缺"}
    # 20 日新高/新低（比 52 周更贴近日內）
    if all(x is not None for x in hs[-20:]) and all(x is not None for x in cs[-20:]):
        res["week52"]["high20"] = round(max(hs[-20:]), 2)
        res["week52"]["low20"] = round(min([x for x in ls[-20:] if x is not None]), 2)
        if cs[-1] >= max(cs[-20:]):
            res["clues"].append(f"收盤 {spot:.0f} 創近 20 日收盤新高")
        elif cs[-1] <= min(cs[-20:]):
            res["clues"].append(f"收盤 {spot:.0f} 創近 20 日收盤新低")

    # ---- 波段高低（分形）与共振聚类 ----
    w = min(swing_w, n)
    hs_w, ls_w, cs_w = hs[-w:], ls[-w:], cs[-w:]
    tops, bots = _swings(hs_w, ls_w, pk)
    tops = [(i, v) for i, v in tops if v > cs_w[i]]      # 剔除已收穿自身的失效波段高
    bots = [(i, v) for i, v in bots if v < cs_w[i]]      # 剔除已收穿自身的失效波段低
    res["swings"] = {"top_n": len(tops), "bottom_n": len(bots), "window_bars": w, "pivot_len": pk}
    cl = {"top": [dict(c, label=f"波段高低（{c['n']}個波段共振）") if c["n"] > 1
                  else {"level": c["level"], "n": 1, "label": "波段高低點"}
                  for c in _cluster_levels([v for _, v in tops], tol)],
          "bottom": [dict(c, label=f"波段高低（{c['n']}個波段共振）") if c["n"] > 1
                     else {"level": c["level"], "n": 1, "label": "波段高低點"}
                     for c in _cluster_levels([v for _, v in bots], tol)]}
    res["clusters"] = cl

    # ---- 未回补缺口 ----
    g = _gaps_info(os_, hs, ls, gap_n, [str(b.get("date") or "") for b in hist], ref=spot)
    res["gaps"] = dict(g, lookback=gap_n)
    if g["unfilled"]:
        res["clues"].append(f"近 {gap_n} 日未回補跳空缺口 {g['unfilled']} 個（缺口只作背景價位，不當觸發位）")
    else:
        res["clues"].append(f"近 {gap_n} 日無未回補缺口")

    # ---- 週線（程序由日K按 ISO 周聚合） ----
    wclos, wdates = [], []
    cur = None
    for b in hist:
        d = str(b.get("date") or "")
        c = _num(b.get("close"))
        if c is None or not d:
            continue
        y, m, dd = (int(d[0:4]), int(d[5:7]), int(d[8:10]))
        iso = dt.date(y, m, dd).isocalendar()
        key = (iso[0], iso[1])
        if cur is None or cur[0] != key:
            cur = [key, c]
            wclos.append(c)
            wdates.append(str(b.get("date")))
        else:
            cur[1] = c
            wclos[-1] = c
    w5 = _avg(wclos[-5:]) if len(wclos) >= 5 else None
    w10 = _avg(wclos[-10:]) if len(wclos) >= 10 else None
    wk = {"weeks": len(wclos), "this_week_partial": True,
          "this_week_note": "本週為進行中的不完整週（最後一個聚合點）"}
    if wdates:
        wk["last_week_end"] = wdates[-1]
    if w5 is not None:
        wk["close"] = round(wclos[-1], 2)
        wk["ma5w"] = round(w5, 2)
        wk["ma10w"] = round(w10, 2) if w10 is not None else None
        wk["above5w"] = wclos[-1] > w5
        wk["above10w"] = (wclos[-1] > w10) if w10 is not None else None
        consec = 0
        for i in range(len(wclos) - 1, 0, -1):
            if wclos[i] > wclos[i - 1]:
                consec += 1
            else:
                break
        down = 0
        for i in range(len(wclos) - 1, 0, -1):
            if wclos[i] < wclos[i - 1]:
                down += 1
            else:
                break
        wk["consec_up"] = consec
        wk["consec_down"] = down
        if wk["above5w"] and wk["above10w"]:
            res["clues"].append("週線：收盤高於 MA5w 與 MA10w（大級別背景偏多）")
        elif (not wk["above5w"]) and (not wk["above10w"]):
            res["clues"].append("週線：收盤低於 MA5w 與 MA10w（大級別背景偏空）")
        if consec >= 3:
            res["clues"].append(f"週線連漲 {consec} 週（注意本週進行中，未收週）")
        if down >= 3:
            res["clues"].append(f"週線連跌 {down} 週（注意本週進行中，未收週）")
    else:
        wk["note"] = "日K日期缺失 → 週線暫缺"
    res["weekly"] = wk

    # ---- 程序结论：趋势计分与摘要（日線級背景，不是开盘方向） ----
    score = 0
    nbull = sum(1 for p in valid if spot > mas[p])
    nsup = len(valid) - nbull
    score += nbull - nsup
    mv = res["macd"]
    if mv.get("hist") is not None:
        score += 1 if mv["hist"] > 0 else -1
    if mv.get("dif") is not None:
        score += 1 if mv["dif"] > 0 else -1
    if res["rsi"].get("value") is not None:
        score += 1 if res["rsi"]["value"] > 50 else -1
    if wk.get("above5w") is True and wk.get("above10w") is True:
        score += 1
    elif wk.get("above5w") is False and wk.get("above10w") is False:
        score -= 1
    if res["boll"].get("pctb") is not None:
        score += 1 if res["boll"]["pctb"] > 0.5 else -1
    res["trend_score"] = score
    bull_ev = []
    if res["trend_pattern"] == "多頭排列":
        bull_ev.append("均線多頭排列")
    if nbull:
        bull_ev.append(f"現價在 {nbull}/{len(valid)} 條可用均線上方")
    if mv.get("hist") is not None and mv["hist"] > 0:
        bull_ev.append("MACD 柱在零上（DIF 零上）" if (mv.get("dif") or 0) > 0 else "MACD 柱在零上（DIF 仍在零下）")
    if wk.get("above5w") and wk.get("above10w"):
        bull_ev.append("週線背景偏多")
    bear_ev = []
    if res["trend_pattern"] == "空頭排列":
        bear_ev.append("均線空頭排列")
    if nsup:
        bear_ev.append(f"現價在 {nsup}/{len(valid)} 條可用均線下方")
    if mv.get("hist") is not None and mv["hist"] < 0:
        bear_ev.append("MACD 柱在零下（DIF 零下）" if (mv.get("dif") or 0) < 0 else "MACD 柱在零下（DIF 仍在零上）")
    if (wk.get("above5w") is False) and (wk.get("above10w") is False):
        bear_ev.append("週線背景偏空")
    if score >= 5:
        res["trend_summary"] = ("技術背景多頭占優（計分 " + f"{score:+d}" + "）："
                                + "；".join(bull_ev or ["—"]) + "。背景偏多不等於今日高開。")
    elif score <= -5:
        res["trend_summary"] = ("技術背景空頭占優（計分 " + f"{score:+d}" + "）："
                                + "；".join(bear_ev or ["—"]) + "。背景偏空不等於今日低開。")
    else:
        res["trend_summary"] = (f"多空拉鋸、方向中性（計分 {score:+d}）："
                                + ("；".join(bull_ev) if bull_ev else "無多頭證據")
                                + " vs "
                                + ("；".join(bear_ev) if bear_ev else "無空頭證據"))
        if bull_ev and bear_ev:
            res["clues"].append("多頭與空頭线索并存 → 技術背景不給方向，只作背景")
    res["notes"] = [
        "EMA 首值=首日收盤（遞推近似）；MA250 僅 11 個數據點、EMA26 預熱約 180 根 → 長週期指標只給最新值，不做交叉判定",
        "前復權日K：復權只影響絕對價位、均線與現價同序列內比較，形態與漲跌幅不受影響",
        "技術分析為日線級背景，不預測開盤方向；與五條路徑（日內）分開表述",
    ]
    return res


def _ta_near_levels(ta: dict, ladder: dict) -> tuple:
    """离现价最近的技术位（上/下各一）：候选=全部技术指标位∪阶梯表，保证与模块 10 同一批价位。"""
    pts: list[tuple[float, str]] = []
    for r in (ladder.get("resistances") or []) + (ladder.get("supports") or []):
        v = _num(r.get("level"))
        if v is not None:
            pts.append((v, str(r.get("label") or "")))
    spot = _num(ladder.get("spot")) or _num(ta.get("spot"))
    if not pts or not spot:
        return None, None
    above = [(v, lab) for v, lab in pts if v > spot]
    below = [(v, lab) for v, lab in pts if v < spot]
    na = min(above, key=lambda x: x[0] - spot) if above else None
    nb = max(below, key=lambda x: x[0]) if below else None
    return na, nb


def ta_markdown_table(ta: dict) -> str:
    """v4.1：模块 10 下方注入的「恒指技术分析」表（程序算好并给结论，模型只能引用）。"""
    if not ta or ta.get("status") != "ok":
        note = (ta or {}).get("note") or "恒指日K缺失"
        return (f"> ⚠️ 恒指技術分析暫缺：{note}\n\n"
                "模組 10 請標註「程序未給出技術指標」，支持/阻力只用「支持/阻力階梯」表里的结构位"
                "（牛熊證重貨帶／攻擊目標／開盤箱体／近5日高低），不得自算任何均線或指標。")
    spot = _num(ta.get("spot")) or 0.0

    def dist(v):
        # 正 = 現價高於該均線；負 = 現價低於該均線（口径写死，避免模型/读者反着读）
        return f"（現價{'高於' if spot >= v else '低於'} {abs(spot - v):,.0f} 點 / {(spot / v - 1) * 100:+.2f}%）" if v and spot else ""

    def d0(v):
        # 这些位置传的是「百分点」（如 52 週距离 -0.27%）：取整会把不足 0.5 个点的有效
        # 信息抹成 0，读者只会看到「距 +0%」这种无意义读数 → 保留一位小数。
        return f"{v:+,.1f}" if isinstance(v, (int, float)) else "暫缺"

    rows = ["| 恒指技術分析（程式計算，模型不得重算） | 數值與程序結論 |", "|---|---|"]
    ps = ta.get("ma_valid_periods") or []
    mas = ta.get("mas") or {}
    if ps:
        cells = []
        for p in ps:
            v = mas.get(p)
            if v is not None:
                cells.append(f"MA{p} {v:,.0f}{dist(v)}")
        rows.append(f"| 均線（前復權日K·收盤） | {'　'.join(cells)} |")
        rows.append(f"| 排列形態（程序判定） | {ta.get('trend_pattern') or '樣本不足'} |")
    if ta.get("ma_cross"):
        rows.append(f"| 近期均線交叉（日線級） | {'；'.join(ta['ma_cross'])} |")
    mv = ta.get("macd") or {}
    if mv.get("dif") is not None:
        rows.append(f"| MACD(12,26,9) | DIF {mv['dif']:+,.1f}　DEA {mv['dea']:+,.1f}　柱 {mv['hist']:+,.1f}"
                    f"（前值 {mv['hist_prev']:+,.1f}）　近5根柱 {mv['hist_recent5']} |")
        _c = mv.get("cross")
        rows.append(f"| 　MACD 程序判讀 | DIF 在零軸{'上' if mv['dif'] > 0 else '下'}方、柱體在零"
                    f"{'上' if mv['hist'] > 0 else '下'}；"
                    + (f"{mv['cross_bars_ago']} 根前{ _c}（日線級，僅為背景）" if _c else "近 5 根無交叉") + " |")
    elif mv.get("note"):
        rows.append(f"| MACD(12,26,9) | {mv['note']} |")
    rs = ta.get("rsi") or {}
    if rs.get("value") is not None:
        rows.append(f"| RSI({rs.get('period')})（Wilder） | {rs['value']:.1f}｜{rs['state']}　近6期 {rs['recent6']} |")
    elif rs.get("note"):
        rows.append(f"| RSI | {rs['note']} |")
    kd = ta.get("kdj") or {}
    if kd.get("k") is not None:
        rows.append(f"| KDJ(9,3,3) | K {kd['k']:.1f}　D {kd['d']:.1f}　J {kd['j']:.1f}｜{kd['state']}"
                    + (f"　{kd['cross_bars_ago']} 根前{kd['cross']}" if kd.get("cross") else "　近 5 根無交叉") + " |")
    elif kd.get("note"):
        rows.append(f"| KDJ | {kd['note']} |")
    bl = ta.get("boll") or {}
    if bl.get("mid") is not None:
        rows.append(f"| 布林帶(20,±2σ) | 上 {bl['up']:,.0f}　中 {bl['mid']:,.0f}　下 {bl['low']:,.0f}｜"
                    f"帶寬 {bl.get('bandwidth_pct')}%　%B {(bl.get('pctb') if bl.get('pctb') is not None else '—')}"
                    + (f"　帶寬處於近 {bl.get('sample_n')} 日 {bl.get('bandwidth_rank_pct')}% 分位"
                       if bl.get("bandwidth_rank_pct") is not None else "") + " |")
    elif bl.get("note"):
        rows.append(f"| 布林帶 | {bl['note']} |")
    w5 = ta.get("week52") or {}
    if w5.get("high") is not None:
        rows.append(f"| 52 週區間（{w5.get('bars')} 根日K） | 高 {w5['high']:,.0f}（{str(w5.get('high_date'))[:10]}）"
                    f" 距 {d0(w5.get('vs_high_pct'))}%　低 {w5['low']:,.0f}（{str(w5.get('low_date'))[:10]}）"
                    f" 距 {d0(w5.get('vs_low_pct'))}% |")
    if w5.get("high20") is not None:
        rows.append(f"| 近 20 日高/低 | {w5['high20']:,.0f} / {w5['low20']:,.0f} |")
    sv = ta.get("swings") or {}
    ct = ((ta.get("clusters") or {}).get("top") or [])
    cb = ((ta.get("clusters") or {}).get("bottom") or [])
    if sv:
        _cdef = (f"分形法：high 嚴格高於左右各 {sv.get('pivot_len')} 根才算波段高點（low 反之）；"
                 f"回看近 {sv.get('window_bars')} 根；共振＝相距 ≤ "
                 f"{int(_cfg('TA_CLUSTER_TOL', _TA_DEF['tol']))} 點內歸為一條。")
        rows.append(f"| 波段高點（上方共振） | 近 {sv.get('window_bars')} 根检出 {sv.get('top_n')} 個波段高點。"
                    + ("　".join(f"{c['level']:,.0f}（{c['n']} 個共振）" if c["n"] > 1 else f"{c['level']:,.0f}"
                                 for c in ct) if ct else "無") + f"｜{_cdef} |")
        rows.append(f"| 波段低點（下方共振） | 近 {sv.get('window_bars')} 根检出 {sv.get('bottom_n')} 個波段低點。"
                    + ("　".join(f"{c['level']:,.0f}（{c['n']} 個共振）" if c["n"] > 1 else f"{c['level']:,.0f}"
                                 for c in cb) if cb else "無") + " |")
    gp = ta.get("gaps") or {}
    if gp:
        _its = gp.get("items") or []
        # 上/下按「离现价的方位」分，不按缺口形成方向：向上跳空的缺口带一般挂在现价下方。
        _abv = sorted([it for it in _its if it["fill_level"] > spot], key=lambda it: it["fill_level"])[:4]
        _bel = sorted([it for it in _its if it["fill_level"] < spot], key=lambda it: -it["fill_level"])[:4]
        _shown = _abv + _bel
        rows.append(f"| 未回補跳空缺口（近 {gp.get('lookback')} 個交易日） | 檢出 {gp.get('detected')} 個、未回補 {gp.get('unfilled')} 個"
                    + ("；现价上方 " + "、".join(f"{it['band_lo']:,.0f}–{it['band_hi']:,.0f}（回補位 {it['fill_level']:,.0f}，{it['gap_bars_ago']} 根前）"
                                                for it in _abv) if _abv else "")
                    + ("；现价下方 " + "、".join(f"{it['band_lo']:,.0f}–{it['band_hi']:,.0f}（回補位 {it['fill_level']:,.0f}，{it['gap_bars_ago']} 根前）"
                                                for it in _bel) if _bel else "")
                    + (f"（每側最多列 4 個，共 {gp.get('unfilled')} 個未回補）" if gp.get('unfilled', 0) > len(_shown) else "")
                    + "｜缺口只作背景價位，不是觸發位 |")
    vl = ta.get("vol") or {}
    if vl.get("last_vs_5d") is not None:
        rows.append(f"| 量能（{vl.get('unit')}） | 昨 {vl['last_yi_hkd']:,.0f}　近5日均 {vl['avg5_yi_hkd']:,.0f}　"
                    f"近10日均 {vl['avg10_yi_hkd']:,.0f}｜昨日/近5日 {vl['last_vs_5d']:.2f} 倍　"
                    f"5日/10日 {vl['avg5_vs_10d']:.2f} 倍｜{('收漲' if vl.get('rise') else '收跌')}日"
                    + ("放量" if (vl['last_vs_5d'] or 0) >= 1.3 else "縮量" if (vl['last_vs_5d'] or 0) <= 0.7 else "平量") + " |")
    elif vl.get("note"):
        rows.append(f"| 量能 | {vl['note']} |")
    wk = ta.get("weekly") or {}
    if wk.get("ma5w") is not None:
        rows.append(f"| 週線（程式由日K聚合·本週進行中） | 收 {wk['close']:,.0f}　MA5w {wk['ma5w']:,.0f}"
                    f"　MA10w {wk['ma10w']:,.0f}｜{'高於' if wk.get('above5w') else '低於'} MA5w、"
                    f"{'高於' if wk.get('above10w') else '低於'} MA10w"
                    + (f"｜連漲 {wk['consec_up']} 週" if wk.get("consec_up") else "")
                    + (f"｜連跌 {wk['consec_down']} 週" if wk.get("consec_down") else "") + " |")
    # VHSI 无免费源：程序先把「暫缺」写死在表里，免得模型自己找个波动率数值冒充恒指波幅。
    rows.append("| 恒指波幅指數 VHSI / 恒指期權隱含波動率 | 暫缺（無免費源；不得用 VIX 或其他波動率指標冒充） |")
    na = (ta.get("near_above") or [{}])[0]
    nb = (ta.get("near_below") or [{}])[0]
    if na.get("level"):
        rows.append(f"| 上方最近關鍵位（與階梯表同一批價位） | {na['level']:,.0f}（{na.get('label')}，距現貨 {na['level'] - spot:+,.0f} 點） |")
    if nb.get("level"):
        rows.append(f"| 下方最近關鍵位（與階梯表同一批價位） | {nb['level']:,.0f}（{nb.get('label')}，距現貨 {nb['level'] - spot:+,.0f} 點） |")
    rows.append(f"| 趨勢計分（程序口徑見下方腳注） | {ta.get('trend_score'):+d} |")
    out = "\n".join(rows)
    out += (f"\n\n> 資料來源：{ta.get('source')}；样本 {ta.get('bars')} 根（截至 {ta.get('as_of')}）。"
            f"**程序技術結論（日線級背景）：{ta.get('trend_summary')}**")
    _cl = ta.get("clues") or []
    if _cl:
        out += "\n\n**技術線索（程式按閾值生成，模型只能引用）：**\n\n" + "\n".join(f"- {c}" for c in _cl)
    out += ("\n\n**技術分析口徑（可复核）：** "
            + "；".join(ta.get("notes") or [])
            + "；MACD=EMA12−EMA26、DEA=EMA9(DIF)、柱=2×(DIF−DEA)；EMA 遞推 α=2/(N+1)；"
              "布林帶用總體標準差(ddof=0)；%B=(現價−下軌)/(上軌−下軌)；帶寬分位按樣本內秩計；"
              "缺口口徑：向上跳空＝當日 low>前日 high（缺口帶＝前日high～當日low，回補位＝前日 high），"
              "向下跳空＝當日 high<前日 low（缺口帶＝當日high～前日low，回補位＝前日 low），"
              "之後任意一根觸及回補位即算已回補；表中的「現價上方／現價下方」按回補位相對現價的方位劃分，"
              "與缺口形成方向無關（向上跳空的缺口帶通常挂在現價下方）；"
              "趨勢計分＝現價高於(低於)可用均線各 ±1、MACD 柱與 DIF 零軸各 ±1、RSI(50 上/下) ±1、"
              "週線 MA5w/MA10w 同侧 ±1、%B(0.5 上/下) ±1，≥+5 判多頭占優、≤−5 判空頭占優，其間為拉鋸。"
            + "\n\n> 支持/阻力的**完整价位表以「支持/阻力階梯」為準**（技術位已與牛熊街貨結構位合併、按離現價距離排序）；"
              "本表不另起一套價位。技術分析是日線級背景，不能替代模块 11 的开盘指向（夜期/A50/ADR）。")
    return out


def path_grid(dv: dict) -> str:
    """四条开盘路径的「程序侧证据」骨架：开盘方向票 + 日内持续性证据，概率留给模型填。

    这一张表是为了修掉「只给多空两情景、缺高开低走/低开高走」的问题：
    开盘方向与日内走向是两组不同证据，程序先把它们分开摆出来，模型只做取舍与措辞。
    """
    ob = dv.get("open_bias") or {}
    st = dv.get("structure") or {}
    fl = dv.get("flow") or {}

    def vote(v, want_up):
        return v is not None and ((v > 0) if want_up else (v < 0))

    _EL = dv.get("ext_label") or "盤後"
    open_items = [("夜期隱含跳空", ob.get("implied_gap_pts")), ("A50期貨", ob.get("a50_pct")),
                  ("納指期貨", ob.get("nq_pct")), ("標普期貨", ob.get("es_pct")),
                  (f"ADR {_EL}均值折溢價", ob.get("adr_discount_ah_mean")),
                  (f"KWEB {_EL}", ob.get("kweb_ah_pct")), (f"FXI {_EL}", ob.get("fxi_ah_pct"))]
    up_open = [f"{n} {v:+.2f}" for n, v in open_items if v is not None and vote(v, True)]
    dn_open = [f"{n} {v:+.2f}" for n, v in open_items if v is not None and vote(v, False)]

    up_day, dn_day = [], []
    _tr = lambda key: st.get(key)  # noqa: E731
    # v3.3 硬错误修正（fix.txt #1，会反转交易含义）：上一版在「距离较远」的分支里
    # 直接把带子说成在现货的另一侧（实测：牛证带 22500-22599 在 23294 下方 745 点，
    # 却写成「已在現貨上方 745 點」；熊证带 23800-23899 在上方 555 点，却写成「已在現貨下方」）。
    # 现在按符号判定在哪一侧，按距离判定是否构成触发位。
    db = st.get("dist_to_bear_heavy_pts")     # 正 = 熊证带在现货上方
    du = st.get("dist_to_bull_heavy_pts")     # 正 = 牛证带在现货下方
    neutral: list[str] = []                   # v3.4（fix.txt 一.8）：不构成触发位的带子只做背景，不计入上行/下行票
    if db is not None:
        if db > 0:
            if db <= 250:
                up_day.append(f"熊證重貨帶在現貨上方 {db:.0f} 點（上破可觸發殺熊）")
            else:
                neutral.append(f"熊證重貨帶在現貨上方 {db:.0f} 點（距離較遠，**不計入走向票**）")
        else:
            neutral.append(f"熊證重貨帶已在現貨下方 {abs(db):.0f} 點（殺熊已兌現，**不計入走向票**）")
    if du is not None:
        if du > 0:
            if du <= 250:
                dn_day.append(f"牛證重貨帶在現貨下方 {du:.0f} 點（回落可觸發殺牛）")
            else:
                neutral.append(f"牛證重貨帶在現貨下方 {du:.0f} 點（距離較遠，**不計入走向票**）")
        else:
            neutral.append(f"牛證重貨帶已在現貨上方 {abs(du):.0f} 點（**不計入走向票**）")
    if (st.get("bear_6d_up") and not st.get("bull_6d_up")) or (st.get("bull_6d_up") and not st.get("bear_6d_up")):
        neutral.append(f"街貨擁擠方向：牛證{st.get('bull_6d_trend')}、熊證{st.get('bear_6d_trend')}"
                       "（背景信息，只有当价格进入重货带 ±250 点内才会兑现）")
    _cap = "≥" if fl.get("south_streak_capped") else ""
    if (fl.get("south_streak_dir") == "流入" and (fl.get("south_streak_days") or 0) >= 3):
        up_day.append(f"南向連續 {_cap}{fl['south_streak_days']} 日流入")
    if (fl.get("south_streak_dir") == "流出" and (fl.get("south_streak_days") or 0) >= 3):
        dn_day.append(f"南向連續 {_cap}{fl['south_streak_days']} 日流出")
    ext_lbl = "盤前" if ob.get("ext_is_pre_market") else "盤後"
    if (ob.get("us_megacap_ah_pct_mean") or 0) > 0:
        up_day.append(f"七巨頭{ext_lbl}均值轉漲")
    elif (ob.get("us_megacap_ah_pct_mean") or 0) < 0:
        dn_day.append(f"七巨頭{ext_lbl}均值續跌")
    if (ob.get("vix_fut_pct") or 0) >= 5:
        dn_day.append(f"VIX 期貨 {ob['vix_fut_pct']:+.1f}%（升波，殺跌易走擴）")

    def cell(lst):
        return "、".join(lst) if lst else "無支持證據"

    bx = dv.get("box") or {}
    osc = []
    if bx.get("open_votes", {}).get("balance", 9) <= 1:
        osc.append(f"開盤方向票多{bx['open_votes']['up']}/空{bx['open_votes']['down']}，接近平衡")
    if bx.get("implied_gap_vs_avg_range") is not None and bx["implied_gap_vs_avg_range"] < 0.5:
        osc.append(f"隱含跳空≈近5日平均振幅的 {bx['implied_gap_vs_avg_range']:.2f} 倍（<0.5）")
    if bx.get("range_shrinking"):
        osc.append(f"昨日振幅 {bx['last_range_pts']:.0f} 點 < 近5日均值 {bx['avg_range_5d_pts']:.0f} 點")
    if bx.get("turnover_shrinking"):
        osc.append(f"恒指成交 {bx['last_turnover_yi_hkd']} 億＝近5日均量 {bx['turnover_ratio_vs_5d']} 倍（縮量）")
    if bx.get("avg_range_5d_pts"):
        osc.append(f"近5日平均振幅 {bx['avg_range_5d_pts']:.0f} 點（約為箱體可用寬度）")

    rows = ["| 路徑 | 開盤方向證據（程序側） | 日內走向證據（程序側） | 概率傾向（模型填） |",
            "|---|---|---|---|"]
    rows.append(f"| 高開高走 | 多頭開盤票 {len(up_open)}：{cell(up_open)} | 上行日內票 {len(up_day)}：{cell(up_day)} | __ |")
    rows.append(f"| **高開低走（反轉）** | 多頭開盤票 {len(up_open)}：{cell(up_open)} | 下行日內票 {len(dn_day)}：{cell(dn_day)} | __ |")
    rows.append(f"| **低開高走（反轉）** | 空頭開盤票 {len(dn_open)}：{cell(dn_open)} | 上行日內票 {len(up_day)}：{cell(up_day)} | __ |")
    rows.append(f"| 低開低走 | 空頭開盤票 {len(dn_open)}：{cell(dn_open)} | 下行日內票 {len(dn_day)}：{cell(dn_day)} | __ |")
    rows.append(f"| **區間震盪（箱體拉鋸／平開）** | 無明確開盤指向：{cell(osc)} | "
                f"雙向皆無持續動力（上行票 {len(up_day)} vs 下行票 {len(dn_day)}） | __ |")
    if neutral:
        rows.append(f"| 中性/背景（**不計入走向票**） | {cell(neutral)} | —（不构成触发位，只是结构背景） | __ |")
    return ("\n".join(rows)
            + f"\n\n> 反轉共振計分 {dv.get('reversal_risk_score', 0)}/4；"
              f"震盪共振計分 {bx.get('oscillation_score', 0)}/4（"
              f"開盤票差 {bx.get('open_votes', {}).get('balance', '—')}、"
              f"昨日振幅/近5日均值 {bx.get('range_vs_avg5_pct', '—')}%、"
              f"量能/近5日 {bx.get('turnover_ratio_vs_5d', '—')} 倍）。"
              "五條路徑的概率之和應≈100%；反轉＝高開低走 或 低開高走；"
              "區間震盪要寫出箱體上下沿（可用「参考收盤 ± 近5日平均振幅的一半」交叉校验模块 10 的支持阻力位）。")


def markdown_table(derived: dict) -> str:
    # v3.2：派生层失败时（collect_all 会兜底成 {"error": ...}）不能连累渲染
    if derived.get("error"):
        return (f"> ⚠️ 程序側派生指標計算失敗：{derived['error']}\n\n"
                "請在模組 10/11 標註「程序未給出派生證據」，按原始表格自行判讀；"
                "五條路徑的概率仍需給出，但要說明缺少程序證據、可信度較低。")
    ob = derived.get("open_bias") or {}
    st = derived.get("structure") or {}
    fl = derived.get("flow") or {}
    tc = derived.get("technicals") or {}
    rows = ["| 派生指標（程式計算，模型不得重算） | 數值 |", "|---|---|"]

    def add(label, v, fmt="{:+.2f}"):
        if v is None:
            rows.append(f"| {label} | 暫缺 |")
        else:
            rows.append(f"| {label} | {fmt.format(v) if isinstance(v, (int, float)) else v} |")

    add("七巨頭常規盤漲跌幅均值 %", ob.get("us_megacap_close_pct_mean"))
    add(("七巨頭盤前漲跌幅均值 %（注意：非盤後）" if ob.get("ext_is_pre_market")
         else "七巨頭盤後漲跌幅均值 %"), ob.get("us_megacap_ah_pct_mean"))
    _EL = derived.get("ext_label") or "盤後"
    add("ADR 正式盤折溢價均值 %", ob.get("adr_discount_mean"))
    add(f"ADR {_EL}折溢價均值 %（覆蓋 {ob.get('adr_ah_coverage')}/有{_EL}之 ADR）", ob.get("adr_discount_ah_mean"))
    if ob.get("adr_discount_mean_common") is not None:
        add(f"　同口径比較（{ob.get('adr_common_n')} 只同時有兩段報價）：常規盤 vs {_EL}",
            f"{ob['adr_discount_mean_common']:+.2f}% vs {(ob.get('adr_discount_ah_mean') or 0):+.2f}%"
            + (f"（{(ob.get('adr_common_delta')):+.2f}pp）" if ob.get("adr_common_delta") is not None else ""),
            "{}")
    add(f"KWEB {_EL} %", ob.get("kweb_ah_pct"))
    add(f"FXI {_EL} %", ob.get("fxi_ah_pct"))
    add("標普期貨 %", ob.get("es_pct"))
    add("納指期貨 %", ob.get("nq_pct"))
    add("A50 期貨 %", ob.get("a50_pct"))
    add("VIX 期貨 %", ob.get("vix_fut_pct"))
    add("恒指参考收盤（上一交易日）", ob.get("hk_reference_close"), "{:,.2f}")
    add("隱含跳空指向（夜期−參考收盤，點）", ob.get("implied_gap_pts"), "{:+.1f}")
    if ob.get("implied_gap_note"):
        rows.append(f"| 指向口徑 | {ob['implied_gap_note']} |")
    add("夜期基差（點）", st.get("basis"), "{:+.1f}")
    add("上一交易日收盤在當日區間位置（0=日低,1=日高）", derived.get("last_day_close_position"), "{:.2f}")
    ldp = derived.get("last_day_path") or {}
    if ldp:
        add(f"上一交易日自身路徑（{ldp.get('date')}）", ldp.get("path"), "{}")
        add("　其開盤跳空 / 收盤較開盤（點）",
            f"{ldp.get('gap_pts'):+.0f} / {ldp.get('close_minus_open_pts'):+.0f}", "{}")
    add("牛證重貨帶相對現貨（點；正=帶在現貨下方，回落可殺牛）", st.get("dist_to_bull_heavy_pts"), "{:+.0f}")
    add("熊證重貨帶相對現貨（點；正=帶在現貨上方，上破可殺熊）", st.get("dist_to_bear_heavy_pts"), "{:+.0f}")
    for _k, _lbl in (("attack_bull", "牛證攻擊目標（張數前三中離現貨最近的一檔）"),
                     ("attack_bear", "熊證攻擊目標（張數前三中離現貨最近的一檔）")):
        _a = st.get(_k) or {}
        if _a:
            add(_lbl, f"{_a.get('band')}｜{_a.get('oi'):,.1f} 張｜距現貨 {_a.get('dist_pts'):+,.0f} 點", "{}")
    if st.get("bull_share_pct") is not None:
        add("牛熊街貨占比（網站披露，全场口径）",
            f"牛 {st.get('bull_share_pct'):.1f}% : 熊 {st.get('bear_share_pct'):.1f}%", "{}")
    add("牛證六日街貨趨勢", st.get("bull_6d_trend"), "{}")
    add("熊證六日街貨趨勢", st.get("bear_6d_trend"), "{}")
    if st.get("band_oi_note"):
        add("　單帶 vs 總街貨（勿混用）", st.get("band_oi_note"), "{}")
    rc = derived.get("rates_curve") or {}
    add("美債 10Y−3M（bp）", rc.get("spread_10y3m_bp"), "{:+.1f}")
    add("美債 5Y−10Y（bp）", rc.get("spread_5y10y_bp"), "{:+.1f}")
    add("美債 2Y（有無）", ("有" if rc.get("can_judge_2s10s") else "暫缺（無法判斷 2s10s）"), "{}")
    add("曲線狀態（程序判定）", rc.get("curve_state"), "{}")
    ld = derived.get("ladder") or {}
    if ld.get("resistances"):
        add("阻力階梯（由近到遠）", "、".join(f"{r['level']:,.0f}（{r['label']}，{r['dist_pts']:+.0f} 點）"
                                            for r in ld["resistances"]), "{}")
    if ld.get("supports"):
        add("支持階梯（由近到遠）", "、".join(f"{s['level']:,.0f}（{s['label']}，{s['dist_pts']:+.0f} 點）"
                                            for s in ld["supports"]), "{}")
    add("南向 5 日合計（億）", fl.get("south_5d_sum"))
    add("南向連續天數/方向", (f"{'≥' if fl.get('south_streak_capped') else ''}{fl.get('south_streak_days')} "
                              f"日{fl.get('south_streak_dir')}" if fl.get("south_streak_days") else None), "{}")
    add("恒指 5 日漲跌幅 %", tc.get("hsi_5d_change_pct"))
    add("現價 vs MA5 %", tc.get("spot_vs_ma5_pct"))
    bx = derived.get("box") or {}
    ov = bx.get("open_votes") or {}
    add("近5日平均振幅（點）", bx.get("avg_range_5d_pts"), "{:,.0f}")
    add("昨日振幅（點）/ 較均值 %",
        (f"{bx['last_range_pts']:,.0f} / {bx['range_vs_avg5_pct']:+.1f}"
         if bx.get("last_range_pts") is not None and bx.get("range_vs_avg5_pct") is not None else None), "{}")
    add("恒指成交額（億港元）：昨日 / 近5日均",
        (f"{bx['last_turnover_yi_hkd']:,.0f} / {bx['avg_turnover_5d_yi_hkd']:,.0f}"
         if bx.get("last_turnover_yi_hkd") is not None else None), "{}")
    add("量能比（昨日/近5日均）", bx.get("turnover_ratio_vs_5d"), "{:.2f}")
    add("隱含跳空 ÷ 近5日平均振幅", bx.get("implied_gap_vs_avg_range"), "{:.2f}")
    add("開盤方向票（多/空，差值）",
        (f"{ov.get('up')}/{ov.get('down')}，差 {ov.get('balance')}" if ov else None), "{}")
    add("反轉共振計分（0-4）", derived.get("reversal_risk_score"), "{}")
    add("震盪共振計分（0-4）", bx.get("oscillation_score"), "{}")
    if bx.get("box_low") and bx.get("box_high"):
        add("開盤箱体（程序口徑：参考收盤±0.5×近5日均振幅）", f"{bx['box_low']:,.0f}–{bx['box_high']:,.0f}", "{}")
    _leg = ["", "**口徑與閾值（可复核）**",
            "- `開盤方向票`：A50 / ES / NQ / ADR延展时段均值 / KWEB / FXI 六个指标各自按符号投票；`差值`＝|多票−空票|，差值 ≤1 记 1 分（震荡计分）。",
            "- `隱含跳空`：仅在 `timing.is_pre_open=true` 时计算（夜期−港股参考收盤）；否则一律「暫缺」——非盘前窗时期货与现货同为当日数据，其差只是**期现基差**，不是开盘指向。",
            "- `隱含跳空 ÷ 近5日平均振幅` < 0.5 记 1 分（跳空不足以形成单边）。",
            "- `昨日振幅 < 近5日均值`（波动收缩）记 1 分；`恒指成交額 < 0.9×近5日均量`（缩量）记 1 分。两者构成震荡计分的其余两票。",
            "- `反轉共振計分`：①七巨头常规盘与延展时段方向相反 ②上一交易日收在区间极端位置（≤0.15 或 ≥0.85）③**牛/熊证重货带落在现货 ±250 点内**（这是「可触发距离」的明确阈值；超出 250 点只作背景、不计分也不计走向票）④南向连续 ≥3 日净流出或流入。每条 1 分。",
            "- `prob` 的口径：＝`path_probs[intraday]`，即**基准情景那条路径**的概率；要表达「低开/高开的总概率」请另外把两条相加写出来（例：低開高走 0.25 + 低開低走 0.40 = 0.65）。",
            "- 利率曲线只有**当期水平**（没有前值序列）→ 不得写「陡峭化/平坦化」这类变化判断，只能写正斜率/倒挂与利差水平；2Y 缺失时 2s10s 不判。",
            "- 非 `pre_open` 时窗：**任何路径的触发/失效条件都不得引用夜期基差**（那时夜期与现货同为当日数据，差值只是基差）；引用为「暫缺」的指标（如隱含跳空）也不得写进触发条件。",
            "- 震盪計分 0 ＝ 缺乏箱体拉锯证据（日内容易走单边），**不等于趋势一定延续**；反轉分高时提示方向可能反覆（例如低開後低開高走）。",
            "- 路径判定口径（回填也用同一口径）：`|開盤−前收| ≤30 點`＝平開/區間震盪；`|收盤−開盤| ≤30 點`＝日內無方向（區間震盪）；`>120 點` 才记明显单边。",
            "- 散戶方向代理投票（≥2 张**正式票**同向才算方向，否则中性不下注）：①牛熊證街貨**占比**（与模块 9 同口径；注意它与「重货带 bands 求和」是两个不同口径，数字不同不是结论翻转）②南向港股通（纯度中等，研报称反向价值集中在买端）③杠反 ETF（**份额差分就绪前只观察、不计入正式票**）。表内「反向操作方向」列才是反指要做的那一边，别把方向票当操作信号。",
            "- 【v4.1 技術指標】全部由程序從同一條「恒指日K（前復權·騰訊 fqkline）」序列計算，口徑寫在模組 10 注入表（技術分析）下方腳注；模型不得自算 MA/EMA/MACD/RSI/KDJ/BOLL/波段/缺口，也不得從日K口算任何指標。日K只有 260 根：MA250 只剩 11 個數據點、EMA26 預熱約 180 根 → 長週期指標只給最新值、不做交叉判定；VHSI 無免費源 → 恒指波幅指數一律標「暫缺」。",
            "- 【v4.1】技術分析是**日線級背景**（趨勢排列、指標位置、波段結構），與模組 11 的**日內五條路徑**是两套证据：不得用「均線多頭排列」推今日高開，也不得用夜期指向推翻日線排列；兩者都要引用時請分開表述（例：「日線背景偏多，但今日開盤指向偏空」）。",
            "- 【v4.1】支持/阻力只有一張表：「支持/阻力階梯」已把技術位（TA MAx／布林上下軌／52週高低／波段共振）與結構位（牛熊重貨帶／攻擊目標／開盤箱体／近5日高低）合併、按離現價距離排序；引用時照抄標籤與距離，不得自行增删或宣稱「附近」。",
            ]
    # v3.6：散户拥挤度三代理（放进派生表，模型只需引用，不必自己凑代理变量）
    rp = derived.get("retail_proxies") or {}
    if rp.get("votes") or rp.get("watch"):
        add("散戶方向代理投票（≥2 票同向才算方向）", rp.get("label") or rp.get("crowd"), "{}")
        add("　反向操作方向（记录反指用）", rp.get("contrarian_side") or "中性（不下注，只记录）", "{}")
        if rp.get("li_detail"):
            _l = rp["li_detail"]
            add("　杠反 ETF 明细（份額差分就绪前仅作观察）",
                f"口径={_l.get('basis')}；多方均值 {_l.get('long_mean')} vs 空方均值 {_l.get('short_mean')}"
                f"（{_l.get('n_long')} 只多 / {_l.get('n_short')} 只空）；"
                f"{'计入正式票' if _l.get('formal') else '本期不计入正式票'}"
                + (f"；{_l.get('note')}" if _l.get("note") else ""), "{}")
    md = "\n".join(rows)
    if rp.get("detail"):
        md += "\n\n**散戶擁擠度三代理（程序判讀）：**\n\n" + "\n".join(f"- {d}" for d in rp["detail"])
    clues = derived.get("reversal_clues") or []
    if clues:
        md += "\n\n**反轉/延續線索（程式按閾值生成）：**\n\n" + "\n".join(f"- {c}" for c in clues)
    md += "\n" + "\n".join(_leg)
    md += "\n\n**五條開盤路徑 + 中性背景的證據骨架（程序側，概率由模型填）：**\n\n" + path_grid(derived)
    return md
