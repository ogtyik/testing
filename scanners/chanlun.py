"""scanners.chanlun — 第 7 引擎：纏論結構（筆／線段／中樞／三買三賣／背馳）。

來源：本機 chanlun-diagnosis 技能（SKILL.md + scripts/chan_engine.py、seg_layer.py、
beichi_struct.py）。技能的引擎跑在 czsc 上，CI 裝不了 czsc，所以結構層改寫進
`core/chan_lib.py`（純 pandas/numpy），本檔只負責「把結構變成掃描器信號 + 圖上標記」。

輸出四種 pattern（方向欄一律「做多／做空」，看板方向勾選框才吃得下）：
  · 三買·中樞回抽不破ZG  —— 向上離開中樞後回抽筆低點仍在 ZG 上方（做多）
  · 三賣·中樞反抽不上ZD  —— 向下離開中樞後反抽筆高點仍在 ZD 下方（做空）
  · 背馳一買·線段層      —— 最後一段向下線段創新低但 MACD 三力度轉弱（做多）
  · 背馳一賣·線段層      —— 最後一段向上線段創新高但三力度轉弱（做空）

口徑紀律（照技能 §3/§4 的要求，寫進 detail 而不是藏起來）：
  1. 參數一律來自 config（scanners.chanlun 段），detail.params 原樣回填；
  2. 線段／中樞本身有定義分歧（特徵序列兩種情況、中樞起點回溯深度），detail.caveat 明寫；
  3. 序列末端推得的筆/線段一律 provisional=True，信號標「（預備）」，不得當確認樣本；
  4. 本引擎自寫筆，筆數與 czsc 不同（README 有實測對照表），不與 czsc 的筆數混用。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from core import chan_lib
from core import momentum_lib as ml

DEFAULT_PERIOD = "2y"
MIN_BARS = 220

# 【未】= 我定的工程數字（全部可在 config 覆蓋）；【課】= 技能/原著口徑
P_DEFAULT = dict(
    min_bi_len=4,              # 【未】原始K根數（含兩端）。4≈新筆、6≈czsc 老筆
    min_seg_bi=3,              # 【課】線段至少 3 筆
    fractal_mode="strict_both",  # 【課】
    gap_mode="no_gap",           # 【課】第一種情況（第二種＝gap_confirm）
    merge_features=True,         # 【課】特徵序列做包含處理
    center_promote="log3",       # 【課】9 單元升 1 級
    expansion="gg_dd",           # 【課】同級中樞 ZG/ZD 相交才合併升級
    macd=(12, 26, 9),            # 【課】
    max_bars_after_signal=5,     # 【未】信號後超過 N 根就不報（避免榜單塞滿舊信號）
    third_gap_max_pct=2.0,       # 【未】三買回抽高於 ZG 超過 2% 算追高，不報
    third_close_max_pct=2.0,     # 【未】現價離 ZG/ZD 超過 2% 算已走完，不報
    third_min_units=3,           # 【課】中樞至少 3 個單元
    third_vol_max=1.30,          # 【未】回抽段均量 / 離開段均量 上限
    div_min_agree=3,             # 【未】三口徑全 <1（一致背馳）才報；2＝口徑分歧，可在 config 放寬
    div_min_amp_pct=4.0,         # 【未】背馳段的價格振幅下限，過濾微小波動
    div_bounce_min_pct=2.0,      # 【未】背馳後要離低點 2% 以上才算轉向（等確認，不搶反轉）
    level_min=1,                 # 【未】只報該級別以上的中樞
    rr_min=0.8,                  # 【未】風報下限
    max_bi_marks=70,             # 【未】圖上最多畫幾筆（控制 results.json 體積）
    max_seg_marks=10,            # 【未】
    max_center_marks=4,          # 【未】
    max_past_marks=40,           # 【未】圖上最多標幾個「歷史預警」（同口徑、只去掉 recency 門）
    past_close_max_pct=0.0,      # 【未】歷史預警的「離中樞多遠」門；0＝不看（時效門只管今天能不能追）
    past_rr_min=0.0,             # 【未】歷史預警的風報下限；0＝不看風報（風報是下單用的，
                                 #      設成與 rr_min 相同才與榜單/回測完全同口徑）
)


def _p(cfg: dict) -> dict:
    out = dict(P_DEFAULT)
    for k, v in (cfg or {}).items():
        if k in out:
            out[k] = v
    macd = (int(out.get("macd_fast", 12)), int(out.get("macd_slow", 26)),
            int(out.get("macd_sig", 9)))
    out["macd"] = macd
    return out


def _d(x) -> str:
    return x.strftime("%Y-%m-%d") if hasattr(x, "strftime") else str(x)[:10]


def _r(x, n=4):
    try:
        return round(float(x), n)
    except Exception:
        return None


def _seg_vol_ratio(df: pd.DataFrame, leave, back) -> float | None:
    """回抽段均額 / 離開段均額（用成交額，避免低價股股數扭曲）。"""
    try:
        v = (df["Close"] * df["Volume"]).to_numpy(dtype=float)
        a = v[max(0, leave.r0):leave.r1 + 1]
        b = v[max(0, back.r0):back.r1 + 1]
        if not len(a) or not len(b) or a.mean() <= 0:
            return None
        return float(b.mean() / a.mean())
    except Exception:
        return None


def _mark_bi(res, P):
    bis = res["bis"]
    if not bis:
        return []
    tail = bis[-int(P["max_bi_marks"]):]
    pts = [[tail[0].d0, _r(tail[0].p0)]] + [[b.d1, _r(b.p1)] for b in tail]
    return [{"type": "path", "role": "bi", "pts": pts,
             "label": f"筆 {len(bis)} 筆", "color": "bi", "width": 1.0, "dots": False}]


def _mark_seg(res, P):
    segs, bis = res["segs"], res["bis"]
    if not segs or not bis:
        return []
    n = min(len(segs), int(P["max_seg_marks"]))
    tail = segs[-n:]
    pts = [[bis[tail[0].i0].d0, _r(bis[tail[0].i0].p0)]]
    for s in tail:
        pts.append([bis[s.i1].d1, _r(bis[s.i1].p1)])
    out = [{"type": "path", "role": "seg", "pts": pts,
            "label": f"線段 {len(segs)} 段", "color": "seg", "width": 2.4, "dots": False}]
    # 線段徽章畫在「該段終點」＝轉折點：向上段結束＝頂＝賣點（紅），
    # 向下段結束＝底＝買點（綠）。數字仍是這段在全序列的序號，方便對著段數數。
    for i, s in enumerate(segs[-n:], start=len(segs) - n + 1):
        is_top = s.dirn == 1
        out.append({"type": "point", "role": "seg", "d": bis[s.i1].d1, "p": _r(bis[s.i1].p1),
                    "label": f"{'賣' if is_top else '買'}{i}",
                    "color": "resist" if is_top else "support", "shape": "dot",
                    "size": 7,
                    "note": f"第{i}段{'向上→頂' if is_top else '向下→底'}（{bis[s.i1].d1}）"})
    return out


def _mark_centers(res, P):
    zs = res["zs_bi"]
    if not zs:
        return []
    out = []
    for c in zs[-int(P["max_center_marks"]):]:
        out.append({"type": "rect", "role": "center", "d1": c.sdt, "d2": c.edt,
                    "p1": _r(c.zd), "p2": _r(c.zg),
                    # 只寫級別（L1/L2）：寫 ZG/ZD 數字會比框還寬、壓到隔壁框，數值放 detail
                    "label": f"L{c.level}",
                    "color": "center"})
    return out


def _past_marks(d, res, P, live_keys):
    """歷史預警點：把「當時真的會跳出來」的三買／三賣／背馳標回圖上。

    口徑與 scan_symbol 完全一致（同一組 config 門檻），只去掉一條：「信號必須落在
    最後 max_bars_after_signal 根」。每個歷史信號都用它**當下**的收盤價、ATR、中樞
    位置重判有效性，所以圖上的點＝當時會發的預警，而不是拿今天的價位回看
    （那樣會把一堆事後才成立的點畫上去，數字好看但沒法複盤）。
    """
    bis, zs, segs = res["bis"], res["zs_bi"], res["segs"]
    if not bis or len(d) < 30:
        return []
    dates = res["dates"]
    close = d["Close"].to_numpy(dtype=float)
    atr = ml.atr14(d).astype(float).to_numpy()
    n = len(d)
    gap_cap = float(P["third_gap_max_pct"])
    # 圖上歷史層的「時效門」與榜單分開：close 距離／風報只決定「今天還能不能追」，
    # 不決定「當時有沒有出過這個信號」。0＝不看（預設），設成與 third_close_max_pct 相同
    # 就是與榜單/回測的 224 筆完全同口徑。
    pmax = float(P.get("past_close_max_pct") or 0.0) / 100.0
    prr = float(P.get("past_rr_min") or 0.0)
    found = []

    # ---- 三買／三賣（結構門檻同實盤，價格改用信號當根收盤）----
    for s in chan_lib.third_points(bis, zs, min_gap_pct=0.0):
        c, leave, back = s["center"], s["leave"], s["back"]
        if int(c.n_unit) < int(P["third_min_units"]) or int(c.level) < int(P["level_min"]):
            continue
        if float(s["gap_pct"]) > gap_cap:
            continue
        vr = _seg_vol_ratio(d, leave, back)
        if vr is not None and vr > float(P["third_vol_max"]):
            continue
        r = int(s["raw"])
        if r + 1 >= n:
            continue
        px = float(close[r])
        is_buy = s["kind"] == "third_buy"
        if pmax > 0:
            if is_buy and not (c.zg < px <= c.zg * (1 + pmax)):
                continue
            if not is_buy and not (c.zd * (1 - pmax) <= px < c.zd):
                continue
        box = max(c.gg - c.dd, c.zg - c.zd)
        a = float(atr[r]) if np.isfinite(atr[r]) else 0.0
        stop = px - max(0.5 * a, 0.002 * px) if is_buy else px + max(0.5 * a, 0.002 * px)
        target = leave.p1 + box if is_buy else leave.p1 - box
        risk = abs(px - stop)
        if risk <= 0 or abs(target - px) / risk < prr:
            continue
        found.append(dict(date=dates[r], price=px, is_buy=is_buy,
                          pattern="三買·中樞回抽不破ZG" if is_buy else "三賣·中樞反抽不上ZD",
                          label="三買" if is_buy else "三賣",
                          note=f"三{'買' if is_buy else '賣'} {dates[r]} @ {px:.2f}"
                               f"（中樞L{c.level} {c.zd:.2f}–{c.zg:.2f}）"))

    # ---- 線段層背馳（相鄰同向段對，等 div_bounce_min_pct 確認後才算信號）----
    if len(segs) >= 3:
        need = float(P["div_bounce_min_pct"]) / 100.0
        for k in range(2, len(segs)):
            a_seg, b_seg = segs[k - 2], segs[k]
            if a_seg.dirn != b_seg.dirn:
                continue
            if b_seg.dirn == -1 and not (b_seg.low < a_seg.low):
                continue
            if b_seg.dirn == 1 and not (b_seg.high > a_seg.high):
                continue
            bc = chan_lib.beichi(a_seg, b_seg, res["close"], res["dif"], res["hist"])
            if int(bc["agree"]) < int(P["div_min_agree"]):
                continue
            if float(bc["B"]["amp_pct"]) < float(P["div_min_amp_pct"]):
                continue
            is_buy = b_seg.dirn == -1
            j = None
            for t in range(int(b_seg.r1) + 1, min(int(b_seg.r1) + 11, n)):
                if is_buy and float(close[t]) >= b_seg.low * (1 + need):
                    j = t
                    break
                if not is_buy and float(close[t]) <= b_seg.high * (1 - need):
                    j = t
                    break
            if j is None or j + 1 >= n:
                continue
            px = float(close[j])
            a14 = float(atr[j]) if np.isfinite(atr[j]) else 0.0
            amp = float(bc["B"]["amp_pct"]) / 100.0
            stop = b_seg.low - max(0.5 * a14, 0.002 * px) if is_buy \
                else b_seg.high + max(0.5 * a14, 0.002 * px)
            target = px * (1 + 2 * amp) if is_buy else px * (1 - 2 * amp)
            risk = abs(px - stop)
            if risk <= 0 or abs(target - px) / risk < prr:
                continue
            found.append(dict(date=dates[j], price=px, is_buy=is_buy,
                              pattern="背馳一買·線段層" if is_buy else "背馳一賣·線段層",
                              label="一買" if is_buy else "一賣",
                              note=f"背馳一{'買' if is_buy else '賣'} {dates[j]} @ {px:.2f}"
                                   f"（{bc['agree']}/3 {bc['verdict']}，振幅 {bc['B']['amp_pct']:.1f}%）"))

    found = [f for f in found if (f["pattern"], f["date"]) not in live_keys]
    found.sort(key=lambda f: f["date"])
    found = found[-int(P["max_past_marks"]):]
    return [{"type": "point", "role": "signal", "d": f["date"], "p": _r(f["price"]),
             "label": f["label"], "color": "support" if f["is_buy"] else "resist",
             "shape": "buy" if f["is_buy"] else "sell",
             "size": 9, "hollow": True, "note": f["note"]} for f in found]


def _ma(df, n):
    if len(df) < n:
        return None
    v = df["Close"].rolling(n).mean().iloc[-1]
    return None if not np.isfinite(v) else float(v)


def _score(level, units, gap_pct, vol_ratio, close, ma50, ma200, agree) -> float:
    s = 55.0
    s += min(12.0, (float(level) - 1.0) * 6.0)
    s += min(8.0, max(0.0, (float(units) - 3.0) * 1.5))
    s += max(0.0, 8.0 - abs(float(gap_pct)) * 1.5)
    if vol_ratio is not None:
        s += 6.0 if vol_ratio <= 0.7 else (3.0 if vol_ratio <= 1.0 else 0.0)
    if ma50 and close > ma50:
        s += 5.0
    if ma200 and close > ma200:
        s += 4.0
    s += float(agree) * 2.0
    return round(min(100.0, s), 1)


def _caveat(P) -> str:
    return ("口徑：本引擎自寫筆（min_bi_len=%d 原始K，含兩端）＋技能版特徵序列線段／"
            "中樞（gap_mode=%s、merge_features=%s、center_promote=%s、expansion=%s）。"
            "線段與中樞存在原著定義分歧（第一/第二種情況、中樞起點回溯深度），不同開關下"
            "線段數可差數倍；序列末端的筆/線段標 provisional，信號帶「預備」不得當確認樣本。"
            % (int(P["min_bi_len"]), P["gap_mode"], P["merge_features"],
               P["center_promote"], P["expansion"]))


def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict | None = None) -> list:
    cfg = cfg or {}
    P = _p(cfg)
    if df is None or len(df) < MIN_BARS:
        return []
    d = df.dropna(subset=["Open", "High", "Low", "Close"])
    if len(d) < MIN_BARS or "Volume" not in d.columns:
        return []
    res = chan_lib.analyze(d, P)
    chk = chan_lib.selftest(res)
    if any(not ok for _, ok, _ in chk):     # 結構不健全：整個標的都不引用
        return []
    bis, segs, zs_bi = res["bis"], res["segs"], res["zs_bi"]
    if len(bis) < 4:
        return []
    idx = d.index
    n = len(d)
    close = float(d["Close"].iloc[-1])
    atr = ml.atr14(d).astype(float)
    atr_last = float(atr.iloc[-1]) if len(atr) else 0.0
    ma50, ma200 = _ma(d, 50), _ma(d, 200)
    max_after = int(P["max_bars_after_signal"])
    marks_common = _mark_bi(res, P) + _mark_seg(res, P) + _mark_centers(res, P)
    caveat = _caveat(P)
    hits = []
    params_out = {k: (list(v) if isinstance(v, tuple) else v) for k, v in P.items()}

    def pack(kind, direction, pattern, sig_date, sig_price, sig_raw, detail_extra, levels, stage):
        provisional = bool(detail_extra.pop("_provisional", False))
        detail = {
            "symbol": symbol, "pattern": pattern, "direction": direction,
            "date": sig_date, "stage": stage,
            "kind": kind, "provisional": provisional,
            "structure": {"bis": len(bis), "segs": len(segs),
                          "zs_bi": len(zs_bi), "zs_seg": len(res["zs_seg"])},
            "params": params_out, "atr14": _r(atr_last), "ma50": _r(ma50), "ma200": _r(ma200),
            "caveat": caveat,
        }
        detail.update(detail_extra)
        score = _score(detail.get("center_level", 1), detail.get("center_units", 3),
                       detail.get("gap_pct") or 0.0, detail.get("vol_ratio"),
                       close, ma50, ma200, detail.get("beichi_agree") or 0)
        detail["score"] = score
        marks = list(marks_common)
        marks.append({"type": "point", "role": "signal", "d": sig_date, "p": _r(sig_price),
                      "label": f"{pattern.split('·')[0]} {sig_price:.2f}",
                      "color": "support" if direction == "做多" else "resist",
                      "shape": "buy" if direction == "做多" else "sell"})
        marks.append({"type": "vline", "role": "note", "d": sig_date,
                      "label": f"{pattern.split('·')[0]}{'（預備）' if provisional else ''}",
                      "color": "trigger"})
        return {
            "symbol": symbol, "scanner": "chanlun", "pattern": pattern,
            "direction": direction, "date": sig_date, "price": _r(close),
            "score": score, "stage": stage, "detail": detail, "marks": marks,
            "levels": levels,
            "event_date": detail_extra.get("center_end") or sig_date,
            "confirm_date": sig_date, "pullback_date": sig_date, "trigger_date": sig_date,
            "dedup_key": f"cl:{kind}:{(detail_extra.get('center_start') or '')}:{sig_date}",
        }

    # ---- 三買／三賣 ----
    for s in chan_lib.third_points(bis, zs_bi, min_gap_pct=0.0):
        c, leave, back = s["center"], s["leave"], s["back"]
        if n - 1 - s["raw"] > max_after:
            continue
        if int(c.n_unit) < int(P["third_min_units"]) or int(c.level) < int(P["level_min"]):
            continue
        gap = float(s["gap_pct"])
        if gap > float(P["third_gap_max_pct"]):
            continue
        vr = _seg_vol_ratio(d, leave, back)
        if vr is not None and vr > float(P["third_vol_max"]):
            continue
        is_buy = s["kind"] == "third_buy"
        # 結構仍有效：現價還在樞軸正確的一側（三買跌破 ZG 就是失敗），且沒走太遠
        cmax = float(P["third_close_max_pct"]) / 100.0
        if is_buy and not (c.zg < close <= c.zg * (1 + cmax)):
            continue
        if not is_buy and not (c.zd * (1 - cmax) <= close < c.zd):
            continue
        box = max(c.gg - c.dd, c.zg - c.zd)
        # 進場＝現價（已經是回抽後的價），停損放在回抽極值外 0.5ATR，
        # 目標＝離開筆極值 ＋ 中樞箱高（量度升幅）。用 ZG 當進場會把 RR 算成幾十倍，失真。
        if is_buy:
            stop = s["price"] - max(0.5 * atr_last, 0.002 * s["price"])
            target = leave.p1 + box
        else:
            stop = s["price"] + max(0.5 * atr_last, 0.002 * s["price"])
            target = leave.p1 - box
        risk = abs(s["price"] - stop)
        reward = abs(target - s["price"])
        rr = reward / risk if risk > 0 else 0.0
        if rr < float(P["rr_min"]):
            continue
        provisional = bool(back.provisional or leave.provisional)
        stage = (f"中樞L{c.level}（{c.n_unit}單元）{'向上' if is_buy else '向下'}離開後"
                 f"{'回抽' if is_buy else '反抽'}不破 {'ZG' if is_buy else 'ZD'}"
                 f"（距 {gap:.2f}%{'，預備' if provisional else ''}）")
        extra = {
            "_provisional": provisional,
            "center_start": c.sdt, "center_end": c.edt,
            "center_zg": _r(c.zg), "center_zd": _r(c.zd), "center_gg": _r(c.gg),
            "center_dd": _r(c.dd), "center_level": int(c.level), "center_units": int(c.n_unit),
            "leave_date": leave.d1, "leave_price": _r(leave.p1),
            "back_date": back.d1, "back_price": _r(back.p1), "gap_pct": round(gap, 3),
            "vol_ratio": None if vr is None else round(vr, 3),
            "zone": (f"中樞 [{c.zd:.2f}, {c.zg:.2f}]｜離開 {leave.d1}→{_r(leave.p1)}｜"
                     f"{'回抽' if is_buy else '反抽'}低/高 {_r(back.p1)}（{back.d1}）"),
            "logic": ("三買：向上離開中樞後回抽不回到中樞內（原著三類買點之一）；"
                      if is_buy else
                      "三賣：向下離開中樞後反抽不回到中樞內（三類賣點鏡像）；")
                     + (f"回抽均額 {vr:.2f}×離開段，" if vr is not None else "")
                     + f"風報 {rr:.2f}。",
        }
        hits.append(pack(s["kind"], "做多" if is_buy else "做空",
                         "三買·中樞回抽不破ZG" if is_buy else "三賣·中樞反抽不上ZD",
                         s["date"], s["price"], s["raw"], extra,
                         {"zg": _r(c.zg), "zd": _r(c.zd), "stop": _r(stop),
                          "target": _r(target), "rr": round(rr, 2),
                          "center_level": int(c.level)}, stage))

    # ---- 線段層背馳（一買／一賣候選）----
    for s in chan_lib.divergence_points(segs, res["close"], res["dif"], res["hist"]):
        bc = s["beichi"]
        if int(bc["agree"]) < int(P["div_min_agree"]):
            continue
        if float(bc["B"]["amp_pct"]) < float(P["div_min_amp_pct"]):
            continue
        if n - 1 - s["raw"] > max_after:
            continue
        is_buy = s["kind"] == "buy"
        bounce = abs(close / s["price"] - 1.0) * 100.0
        if bounce < float(P["div_bounce_min_pct"]):
            continue
        if is_buy and close < s["price"]:
            continue
        if not is_buy and close > s["price"]:
            continue
        prev = s["prev"]
        # 目標＝本段起點（跌段起點＝反彈要收復的起跌位；漲段起點＝回落要回踩的起漲位），
        # 不用前一同向段的極值——那可能是幾個月前的高/低，RR 會算成幾十倍，失真。
        seg_start_px = bis[s["seg"].i0].p0
        stop = s["price"] * (0.99 if is_buy else 1.01)
        target = float(seg_start_px)
        risk = abs(s["price"] - stop)
        reward = abs(target - s["price"])
        rr = reward / risk if risk > 0 else 0.0
        if rr < float(P["rr_min"]):
            continue
        provisional = bool(s["provisional"])
        verdict = bc["verdict"]
        stage = (f"線段層{'底' if is_buy else '頂'}背馳 {bc['agree']}/3（{verdict}）"
                 f"{'，預備' if provisional else ''}")
        extra = {
            "_provisional": provisional,
            "beichi_agree": int(bc["agree"]), "beichi_verdict": verdict,
            "beichi_ratio": {k: _r(v, 3) for k, v in bc["ratio"].items()},
            "prev_seg": [prev.sdt, prev.edt, _r(prev.low if is_buy else prev.high)],
            "cur_seg": [s["seg"].sdt, s["seg"].edt, _r(s["price"])],
            "gap_pct": 0.0,
            "zone": (f"前段 {prev.sdt}→{prev.edt} {'低' if is_buy else '高'}"
                     f"{_r(prev.low if is_buy else prev.high)} vs 本段 {_r(s['price'])}；"
                     f"三比值 " + "/".join(f"{bc['ratio'][k]:.2f}" for k in
                                           ("hist_area", "dif_peak", "slope_power"))),
            "logic": ("一買候選：向下線段創新低但 MACD 柱面積／DIF 峰／價格速度三力度同步轉弱"
                      if is_buy else
                      "一賣候選：向上線段創新高但三力度同步轉弱")
                     + f"（{verdict}，比值 <1 的項數 {bc['agree']}/3）。",
        }
        hits.append(pack("div_buy" if is_buy else "div_sell", "做多" if is_buy else "做空",
                         "背馳一買·線段層" if is_buy else "背馳一賣·線段層",
                         s["date"], s["price"], s["raw"], extra,
                         {"stop": _r(stop), "target": _r(target), "rr": round(rr, 2),
                          "beichi_agree": int(bc["agree"])}, stage))

    # ---- 圖上的歷史預警（同口徑、只去掉 recency 門）：每筆 hit 都掛上，方便複盤 ----
    if hits:
        past = _past_marks(d, res, P, {(h["pattern"], h["date"]) for h in hits})
        if past:
            for h in hits:
                # 2026-12-18 港版實測（1177.HK）：同一檔可能同時有 12-14 的榜單信號與
                # 12-15 的歷史信號，兩者都成立，但「歷史」不該比這筆 hit 的信號還新
                # （否則圖上會出現一個空心點壓在實心徽章右邊）。所以逐筆只留更早的點。
                keep = [m for m in past if str(m.get("d")) < str(h["date"])]
                h["marks"].extend(keep)
                h["detail"]["past_signals"] = len(keep)
    return hits


def get_list_filters() -> dict:
    """榜單門檻（分數/級別）都在 scan_symbol 內用 config 判掉，這裡不額外過濾。"""
    return {}
