"""core.chan_lib — 纏論結構引擎（純 pandas/numpy，自帶筆，不依賴 czsc）。

移植自本機 chanlun-diagnosis 技能（scripts/chan_engine.py、seg_layer.py）的
線段（特徵序列）、中樞（延伸升級＋擴展）與背馳三口徑；只把「筆」改成自寫，
因為 CI 的 requirements 不能加 czsc（Rust wheel，GitHub runner 裝不動）。

自寫筆的口徑（與技能版 czsc 筆同源，逐條可對照）：
  1. 包含處理：相鄰K線互相包含時合併——向上取「高高」、向下取「低低」，
     並記住合併後的最高/最低價落在哪一根原始K（決定筆端點的日期與價位）。
  2. 分型：頂分型＝中間那根的高與低都高於左右兩根；底分型反之。
  3. 筆：相鄰兩個異向分型，且兩端分型之間的原始K線根數（含兩端）≥ min_bi_len。
     （czsc `min_bi_len` 的實際行為：按原始K根數計，默認 6；實測 600519 697 根
      mbl=5 → 96 筆 / mbl=6 → 45 筆，本引擎逐檔對齊。）未確認的最後一筆標 provisional=True。

口徑分歧（原著多義處）一律參數化、不假裝唯一答案：
  gap_mode       no_gap（第一種情況，默认） / gap_confirm（第二種情況要缺口確認）
  merge_features 特徵序列是否做包含處理（默认 True，原著要求）
  center_promote log3（9 單元升 1 級、27 升 2 級，默认） / off
  expansion      gg_dd（同級中樞 ZG/ZD 相交才合併升級，默认） / off
同一份K線換開關，線段數可差數倍——這是定義分歧不是 bug；掃描器必須把開關寫進 detail。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

DEFAULTS = dict(
    min_bi_len=6,          # 筆最少「去包含後」K線根數（czsc 官方定義，預設 6；5≈新筆）
    min_seg_bi=3,          # 線段最少筆數
    fractal_mode="strict_both",   # strict_both / high_only
    gap_mode="no_gap",            # no_gap / gap_confirm
    merge_features=True,
    center_promote="log3",        # log3 / off
    expansion="gg_dd",            # gg_dd / off
    macd=(12, 26, 9),
)


# ---------------------------------------------------------------- 基礎元素
@dataclass
class MB:
    """包含處理後的合併K。h/l 是合併後的實際極值，hi_i/lo_i 指向原始K索引。"""
    h: float
    l: float
    i0: int
    i1: int
    hi_i: int
    lo_i: int


@dataclass
class Bi:
    i0: int          # 起點分型的合併K索引
    i1: int          # 終點分型的合併K索引
    r0: int          # 起點原始K索引
    r1: int          # 終點原始K索引
    p0: float
    p1: float
    d0: str
    d1: str
    provisional: bool = False

    @property
    def dirn(self) -> int:
        return 1 if self.p1 > self.p0 else -1

    @property
    def sdt(self) -> str:      # 與 Seg/Center 同名的起止日，讓 find_centers 能通用
        return self.d0

    @property
    def edt(self) -> str:
        return self.d1

    @property
    def high(self) -> float:
        return max(self.p0, self.p1)

    @property
    def low(self) -> float:
        return min(self.p0, self.p1)


@dataclass
class Feat:
    """線段特徵序列元素（也是合併特徵後的元素）。"""
    i0: int
    i1: int
    dirn: int
    high: float
    low: float
    n_bi: int


@dataclass
class Seg:
    i0: int          # 起筆在 bis 的下標
    i1: int          # 末筆在 bis 的下標
    dirn: int
    high: float
    low: float
    sdt: str
    edt: str
    r0: int
    r1: int
    n_bi: int
    provisional: bool = False


@dataclass
class Center:
    sdt: str
    edt: str
    zg: float
    zd: float
    gg: float
    dd: float
    n_unit: int
    level: int
    u0: int
    u1: int
    r0: int
    r1: int


# ---------------------------------------------------------------- 包含處理
def merge_bars(highs, lows) -> list[MB]:
    out: list[MB] = []
    dirn = 1
    for i in range(len(highs)):
        h, l = float(highs[i]), float(lows[i])
        if not np.isfinite(h) or not np.isfinite(l):
            continue
        if not out:
            out.append(MB(h, l, i, i, i, i))
            continue
        p = out[-1]
        contained = (h <= p.h and l >= p.l) or (h >= p.h and l <= p.l)
        if contained:
            if dirn >= 0:      # 向上：取高高
                nh, nl = max(h, p.h), max(l, p.l)
                hi_i = i if h >= p.h else p.hi_i
                lo_i = i if l >= p.l else p.lo_i
            else:              # 向下：取低低
                nh, nl = min(h, p.h), min(l, p.l)
                hi_i = i if h <= p.h else p.hi_i
                lo_i = i if l <= p.l else p.lo_i
            out[-1] = MB(nh, nl, p.i0, i, hi_i, lo_i)
        else:
            dirn = 1 if h > p.h else -1
            out.append(MB(h, l, i, i, i, i))
    return out


def _fractals(mbs: list[MB], mode="strict_both") -> list[tuple[str, int, float, int]]:
    """回傳 [(kind, merged_idx, price, raw_idx)]，kind ∈ {top, bot}。"""
    out = []
    for i in range(1, len(mbs) - 1):
        a, b, c = mbs[i - 1], mbs[i], mbs[i + 1]
        if mode == "high_only":
            top = b.h > a.h and b.h > c.h
            bot = b.l < a.l and b.l < c.l
        else:
            top = b.h > a.h and b.h > c.h and b.l > a.l and b.l > c.l
            bot = b.l < a.l and b.l < c.l and b.h < a.h and b.h < c.h
        if top:
            out.append(("top", i, b.h, b.hi_i))
        elif bot:
            out.append(("bot", i, b.l, b.lo_i))
    return out


# ---------------------------------------------------------------- 筆
def build_bi(mbs: list[MB], dates: list[str], P: dict | None = None) -> list[Bi]:
    P = dict(DEFAULTS, **(P or {}))
    min_bi_len = int(P["min_bi_len"])
    fxs = _fractals(mbs, str(P["fractal_mode"]))
    bis: list[Bi] = []
    last = None
    for kind, mi, price, ri in fxs:
        if last is None:
            last = (kind, mi, price, ri)
            continue
        if kind == last[0]:
            # 同向分型：更極端才替換（頂更高 / 底更低），否則忽略。
            # 若被替換的正是上一筆的終點，上一筆要一起延伸到新極值——否則筆與筆會斷開
            # （2026-12-18 實測踩過：bi36 收 18.77、bi37 卻從 19.76 起，中樞/三買全錯）。
            if (kind == "top" and price > last[2]) or (kind == "bot" and price < last[2]):
                if bis and bis[-1].r1 == last[3] and bis[-1].p1 == last[2]:
                    b = bis[-1]
                    b.i1, b.r1, b.p1, b.d1 = mi, ri, price, dates[ri]
                last = (kind, mi, price, ri)
            continue
        # 兩端分型之間的原始K線根數（含兩端）必須 ≥ min_bi_len
        if abs(ri - last[3]) + 1 < min_bi_len:
            continue
        bis.append(Bi(last[1], mi, last[3], ri, last[2], price,
                      dates[last[3]], dates[ri]))
        last = (kind, mi, price, ri)

    # 未確認的最後一筆：最後一個分型之後的極值（至少 1 根合併K），標 provisional
    if last is not None and last[1] < len(mbs) - 1:
        tail = mbs[last[1] + 1:]
        if last[0] == "top":
            j = int(np.argmin([x.l for x in tail]))
            if tail[j].l < last[2]:
                m = tail[j]
                bis.append(Bi(last[1], last[1] + 1 + j, last[3], m.lo_i,
                              last[2], m.l, dates[last[3]], dates[m.lo_i], True))
        else:
            j = int(np.argmax([x.h for x in tail]))
            if tail[j].h > last[2]:
                m = tail[j]
                bis.append(Bi(last[1], last[1] + 1 + j, last[3], m.hi_i,
                              last[2], m.h, dates[last[3]], dates[m.hi_i], True))
    # 方向斷言：嚴格交替（被負向對照測過，勿放寬）
    dirs = [b.dirn for b in bis]
    assert all(dirs[k] != dirs[k + 1] for k in range(len(dirs) - 1)), "筆方向未交替"
    return bis


# ---------------------------------------------------------------- 線段
def merge_features(feats: list[Feat], seg_dir: int) -> list[Feat]:
    out: list[Feat] = []
    for f in feats:
        if out:
            p = out[-1]
            contained = (f.high >= p.high and f.low <= p.low) or (p.high >= f.high and p.low <= f.low)
            if contained:
                if seg_dir == 1:
                    out[-1] = Feat(p.i0, f.i1, p.dirn, max(p.high, f.high),
                                   max(p.low, f.low), p.n_bi + f.n_bi)
                else:
                    out[-1] = Feat(p.i0, f.i1, p.dirn, min(p.high, f.high),
                                   min(p.low, f.low), p.n_bi + f.n_bi)
                continue
        out.append(f)
    return out


def _gap_confirmed(bis: list[Bi], seg_start: int, cur_i: int, gap_mode: str) -> bool:
    if gap_mode != "gap_confirm":
        return True
    counter = [bis[k] for k in range(seg_start, cur_i + 1) if bis[k].dirn != bis[cur_i].dirn]
    if len(counter) < 2:
        return False
    prev, lastb = counter[-2], counter[-1]
    return lastb.low < prev.low if lastb.dirn == -1 else lastb.high > prev.high


def _make_seg(bis: list[Bi], a: int, b: int, d: int) -> Seg:
    sub = bis[a:b + 1]
    return Seg(a, b, d, max(x.high for x in sub), min(x.low for x in sub),
               sub[0].d0, sub[-1].d1, sub[0].r0, sub[-1].r1, len(sub),
               provisional=any(x.provisional for x in sub))


def build_segments(bis: list[Bi], P: dict | None = None) -> list[Seg]:
    P = dict(DEFAULTS, **(P or {}))
    if len(bis) < 3:
        return []
    min_seg_bi = int(P["min_seg_bi"])
    segs: list[Seg] = []
    start, seg_dir = 0, bis[0].dirn
    for i in range(1, len(bis)):
        feats = [Feat(k, k, bis[k].dirn, bis[k].high, bis[k].low, 1)
                 for k in range(start, i + 1) if bis[k].dirn != seg_dir]
        if P["merge_features"]:
            feats = merge_features(feats, seg_dir)
        if len(feats) >= 3:
            a, m, c = feats[-3], feats[-2], feats[-1]
            if seg_dir == 1:
                hit = (m.high > a.high and m.high > c.high) and (m.low > a.low and m.low > c.low)
                if P["fractal_mode"] == "high_only":
                    hit = m.high > a.high and m.high > c.high
            else:
                hit = (m.low < a.low and m.low < c.low) and (m.high < a.high and m.high < c.high)
                if P["fractal_mode"] == "high_only":
                    hit = m.low < a.low and m.low < c.low
            if hit and _gap_confirmed(bis, start, i, str(P["gap_mode"])) and m.i0 - start >= min_seg_bi:
                j = m.i0
                segs.append(_make_seg(bis, start, j - 1, seg_dir))
                start, seg_dir = j, -seg_dir
    if len(bis) - start >= min_seg_bi:
        segs.append(_make_seg(bis, start, len(bis) - 1, seg_dir))
    return segs


# ---------------------------------------------------------------- 中樞
def _level(n_unit: int, mode: str) -> int:
    if mode == "off" or n_unit < 9:
        return 1
    return 1 + int(math.floor(math.log(n_unit / 3.0, 3)))


def find_centers(units, P: dict | None = None) -> list[Center]:
    P = dict(DEFAULTS, **(P or {}))
    n = len(units)
    out: list[Center] = []
    i = 0
    while i + 2 < n:
        win = units[i:i + 3]
        zg, zd = min(x.high for x in win), max(x.low for x in win)
        if zg <= zd:
            i += 1
            continue
        j = i + 3
        while j < n and units[j].high >= zd and units[j].low <= zg:
            j += 1
        span = units[i:j]
        out.append(Center(span[0].sdt, span[-1].edt, zg, zd,
                          max(x.high for x in span), min(x.low for x in span),
                          j - i, _level(j - i, str(P["center_promote"])), i, j - 1,
                          span[0].r0, span[-1].r1))
        i = j
    if P["expansion"] == "gg_dd":
        out = _expand(out)
    return out


def _expand(cs: list[Center]) -> list[Center]:
    """中樞擴展：同級、區間 [ZD,ZG] 本身相交、且中間有連接單元 → 合併升一級。"""
    changed = True
    while changed and len(cs) >= 2:
        changed = False
        for k in range(len(cs) - 1):
            a, b = cs[k], cs[k + 1]
            if a.level != b.level:
                continue
            if b.u0 - a.u1 - 1 < 1:
                continue
            zg, zd = min(a.zg, b.zg), max(a.zd, b.zd)
            if zg <= zd:
                continue
            cs[k:k + 2] = [Center(a.sdt, b.edt, zg, zd, max(a.gg, b.gg), min(a.dd, b.dd),
                                  b.u1 - a.u0 + 1, max(a.level, b.level) + 1,
                                  a.u0, b.u1, a.r0, b.r1)]
            changed = True
            break
    return cs


# ---------------------------------------------------------------- 背馳
def macd(close: pd.Series, fast=12, slow=26, sig=9):
    ef = close.ewm(span=int(fast), adjust=False).mean()
    es = close.ewm(span=int(slow), adjust=False).mean()
    dif = ef - es
    dea = dif.ewm(span=int(sig), adjust=False).mean()
    return dif, dea, (dif - dea)


def powers(unit, close: pd.Series, dif: pd.Series, hist: pd.Series) -> dict:
    """按單元覆蓋的原始K區間 [r0, r1] 算力度（比按日期查表更穩，避免時區/日期歧義）。"""
    n = len(close)
    s = max(0, min(int(unit.r0), n - 1))
    t = max(s, min(int(unit.r1), n - 1))
    h = hist.iloc[s:t + 1]
    d = dif.iloc[s:t + 1]
    bars = t - s + 1
    p0, p1 = float(close.iloc[s]), float(close.iloc[t])
    amp = abs(p1 - p0) / p0 * 100.0 if p0 else 0.0
    return dict(bars=bars,
                hist_area=float(np.abs(h.to_numpy()).sum()),
                dif_peak=float(np.abs(d.to_numpy()).max()) if len(d) else 0.0,
                amp_pct=amp,
                slope_power=amp / max(bars, 1))


def beichi(prev, new, close, dif, hist) -> dict:
    """三口徑比值 new/prev：hist_area / dif_peak / slope_power。三項全 <1 才是「一致背馳」。"""
    A, B = powers(prev, close, dif, hist), powers(new, close, dif, hist)
    r = {k: (B[k] / A[k] if A[k] else float("nan"))
         for k in ("hist_area", "dif_peak", "slope_power", "amp_pct")}
    flags = {k: bool(np.isfinite(r[k]) and r[k] < 1.0)
             for k in ("hist_area", "dif_peak", "slope_power")}
    agree = int(sum(flags.values()))
    verdict = "一致背馳" if agree == 3 else ("口徑分歧" if agree in (1, 2) else "無背馳")
    return dict(prev_start=str(getattr(prev, "sdt", "")), new_start=str(getattr(new, "sdt", "")),
                ratio=r, flags=flags, verdict=verdict, agree=agree, A=A, B=B)


# ---------------------------------------------------------------- 買賣點
def third_points(bis: list[Bi], centers: list[Center], min_gap_pct=0.0) -> list[dict]:
    """三買/三賣：中樞結束後，離開筆創出中樞外新高（新低），回抽筆不回到中樞內。

    離開筆的定義（2026-12-18 修正：原本只看 u1+1，實測多數中樞是「最後一個單元自己
    打出中樞」→ u1+1 只是中樞外的一次弱反彈，三買永遠抓不到）：
      · 三買：某一筆向上穿越 ZG（起點 ≤ ZG < 終點），下一筆（向下）低點 > ZG
      · 三賣：某一筆向下穿越 ZD（起點 ≥ ZD > 終點），下一筆（向上）高點 < ZD
    穿越筆候選只有 u1 與 u1+1 兩筆（u1 是最後一個重疊單元，它自己可以打出去）。
    """
    out = []
    gap = float(min_gap_pct)
    for c in centers:
        for k in (c.u1, c.u1 + 1):
            if k + 1 >= len(bis):
                continue
            b, back = bis[k], bis[k + 1]
            if (b.dirn == 1 and b.p0 <= c.zg < b.p1
                    and back.dirn == -1 and back.p1 > c.zg * (1 + gap)):
                out.append(dict(kind="third_buy", center=c, leave=b, back=back,
                                date=back.d1, price=back.p1, raw=back.r1,
                                gap_pct=(back.p1 / c.zg - 1.0) * 100.0))
                break
            if (b.dirn == -1 and b.p0 >= c.zd > b.p1
                    and back.dirn == 1 and back.p1 < c.zd * (1 - gap)):
                out.append(dict(kind="third_sell", center=c, leave=b, back=back,
                                date=back.d1, price=back.p1, raw=back.r1,
                                gap_pct=(1.0 - back.p1 / c.zd) * 100.0))
                break
    return out


def divergence_points(segs: list[Seg], close, dif, hist, min_beyond_pct=0.0) -> list[dict]:
    """線段層背馳（一買/一賣候選）：最後一段與前一同向段比較。

    條件（技能 beichi_struct 的前提門簡化版）：
      · 方向一致（線段嚴格交替，i 與 i-2 同向）
      · 必須嚴格創新極值：向下段新低更低 / 向上段新高更高（相等不算）
      · 三口徑比值全部 <1 → 一致背馳；1~2 項 <1 → 口徑分歧（照樣輸出，但 verdict 寫清楚）
    """
    out = []
    if len(segs) < 3:
        return out
    b = segs[-1]
    a = segs[-3]
    if a.dirn != b.dirn:
        return out
    by = float(min_beyond_pct)
    if b.dirn == -1:
        if not (b.low < a.low * (1 - by)):
            return out
        kind = "buy"
    else:
        if not (b.high > a.high * (1 + by)):
            return out
        kind = "sell"
    bc = beichi(a, b, close, dif, hist)
    if bc["agree"] == 0:
        return out
    out.append(dict(kind=kind, prev=a, seg=b, beichi=bc,
                    date=b.edt, price=b.low if b.dirn == -1 else b.high,
                    raw=b.r1, provisional=b.provisional))
    return out


# ---------------------------------------------------------------- 總入口
def analyze(df: pd.DataFrame, params: dict | None = None) -> dict:
    """一次算完 筆/線段/中樞/背馳 所需的全部結構。

    df：DatetimeIndex 的 OHLCV，已按口徑復權、已按 period 切片。
    回傳 dict：dates/mbs/bis/segs/zs_bi/zs_seg/dif/dea/hist/close/params。
    """
    P = dict(DEFAULTS, **(params or {}))
    d = df.dropna(subset=["Open", "High", "Low", "Close"])
    # 日期來源：優先用 Date 欄（vcp.py／combine 傳進來的是 RangeIndex + Date 欄，
    # 2026-12-18 踩到：只取 index 會讓筆/線段的 d0/d1 變成 "7"、"79" 這種行號）
    _src = d["Date"] if "Date" in d.columns else d.index
    dates = [x.strftime("%Y-%m-%d") if hasattr(x, "strftime") else str(x)[:10] for x in _src]
    highs = d["High"].to_numpy(dtype=float)
    lows = d["Low"].to_numpy(dtype=float)
    close = d["Close"].astype(float)
    mbs = merge_bars(highs, lows)
    bis = build_bi(mbs, dates, P)
    segs = build_segments(bis, P)
    zs_bi = find_centers(bis, P) if len(bis) >= 3 else []
    zs_seg = find_centers(segs, P) if len(segs) >= 3 else []
    dif, dea, hist = macd(close, *P["macd"])
    return dict(dates=dates, mbs=mbs, bis=bis, segs=segs, zs_bi=zs_bi, zs_seg=zs_seg,
                dif=dif, dea=dea, hist=hist, close=close, params=P)


def selftest(res: dict) -> list[tuple[str, bool, str]]:
    """結構健全性斷言（掃描器/CI 共用）。任何一條 False 都不該引用結構結論。"""
    chk = []

    def add(name, ok, detail=""):
        chk.append((name, bool(ok), detail))

    bis, segs = res["bis"], res["segs"]
    dirs = [b.dirn for b in bis]
    add("筆方向嚴格交替", all(dirs[k] != dirs[k + 1] for k in range(len(dirs) - 1)))
    add("筆原始索引單調", all(bis[k].r1 < bis[k + 1].r1 for k in range(len(bis) - 1)))
    add("筆端點連續（上一筆終點＝下一筆起點）",
        all(abs(bis[k].p1 - bis[k + 1].p0) < 1e-9 and bis[k].d1 == bis[k + 1].d0
            for k in range(len(bis) - 1)))
    sd = [s.dirn for s in segs]
    add("線段方向嚴格交替", all(sd[k] != sd[k + 1] for k in range(len(sd) - 1)), str(sd))
    add("線段筆數>=3", all(s.n_bi >= 3 for s in segs), str([s.n_bi for s in segs]))
    add("線段總筆數<=筆數", sum(s.n_bi for s in segs) <= len(bis),
        f"{sum(s.n_bi for s in segs)} vs {len(bis)}")
    for tag, cs in (("筆中樞", res["zs_bi"]), ("線段中樞", res["zs_seg"])):
        add(f"{tag} ZG>ZD", all(c.zg > c.zd for c in cs))
        add(f"{tag} GG>=ZG>ZD>=DD", all(c.gg >= c.zg > c.zd >= c.dd for c in cs))
        add(f"{tag} 單元區間不重疊",
            all(cs[k].u1 < cs[k + 1].u0 for k in range(len(cs) - 1)))
        add(f"{tag} 級別在 1..5", all(1 <= c.level <= 5 for c in cs), str([c.level for c in cs]))
    return chk
