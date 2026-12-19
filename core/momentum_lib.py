"""momentum_lib — 動量與波段結構的共用函式（第 1、2、3 步都吃這一份）。

為什麼要獨立一份：
  · 步驟 1「超過第二個波段不做」要同時套在 pullback／vcp／head_shoulder 上；
  · 步驟 2 的 20R/60R/120R 排名要在 combine（全池）算，不能在各引擎裡各算一份；
  · 步驟 3 的動量引擎要用同一套波段定義，不能另寫一套變成兩種「波段」。

出處標記：【課】= 照動量掃描器 momentum_rank_scanner.py 或使用者明示的口徑；
          【未】= 我（工程端）定的數字，全部可在 config 調。
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# ---------------------------------------------------------------- 相對強度
# 【課】momentum_rank_scanner.py:420-421、529-530：REL20/60/120 = 個股減基準的區間報酬%，
#       港版基準＝盈富基金 2800.HK（恆生指數 ETF，取代美股版的 SPY）。
#       再對全池取百分位 20R/60R/120R，Rank = 0.2*20R + 0.4*60R + 0.4*120R。
REL_WINDOWS = (20, 60, 120)
RANK_WEIGHTS = (0.2, 0.4, 0.4)


def pct_change_over(close: pd.Series, n: int):
    """n 個交易日前的報酬%（最後一根 vs n 根前）。資料不足回 None。"""
    if close is None or len(close) <= n:
        return None
    c0 = float(close.iloc[-1 - n])
    c1 = float(close.iloc[-1])
    if not np.isfinite(c0) or c0 <= 0:
        return None
    return (c1 / c0 - 1.0) * 100.0


def rel_to_benchmark(df: pd.DataFrame, bench: pd.DataFrame | None) -> dict:
    """REL{20,60,120}：個股區間報酬 − 基準（港版＝2800.HK 盈富基金）區間報酬，單位百分點。

    基準用「日期對齊」而不是「位置對齊」：個股可能缺某日（停牌），直接 iloc 對位會錯好幾天。
    """
    out = {}
    own = df["Close"].astype(float)
    for n in REL_WINDOWS:
        a = pct_change_over(own, n)
        out[f"rel{n}"] = None if a is None else round(a, 3)
        if a is not None and bench is not None and len(bench) > n:
            b = bench["Close"].astype(float)
            d0 = own.index[-1 - n] if len(own) > n else None
            if d0 is not None and d0 in b.index:
                base0 = float(b.loc[d0])
                base_last = float(b.loc[b.index[b.index <= own.index[-1]][-1]])
                if base0 > 0:
                    out[f"rel{n}"] = round(a - (base_last / base0 - 1.0) * 100.0, 3)
    return out


def percentile_ranks(values: dict) -> dict:
    """{sym: 數值} → {sym: 0-99 的百分位}。【課】原掃描器用 pandas rank(pct=True)*100 取整。
    None 一律給 None（不參加排名），排名分母只算有值的樣本。"""
    items = [(s, v) for s, v in values.items() if v is not None]
    if not items:
        return {}
    arr = np.array([v for _, v in items], dtype=float)
    order = arr.argsort(kind="mergesort")
    ranks = np.empty(len(arr), dtype=float)
    ranks[order] = np.arange(1, len(arr) + 1)
    # 平手取平均名次（跟 pandas rank(method='average') 一致）
    for v in np.unique(arr):
        idx = np.where(arr == v)[0]
        if len(idx) > 1:
            ranks[idx] = ranks[idx].mean()
    pct = np.round(ranks / len(arr) * 100.0).astype(int)
    out = {}
    for (s, _), p in zip(items, pct):
        out[s] = int(p)
    return out


def composite_rank(r20: int | None, r60: int | None, r120: int | None) -> float | None:
    if None in (r20, r60, r120):
        return None
    return round(RANK_WEIGHTS[0] * r20 + RANK_WEIGHTS[1] * r60 + RANK_WEIGHTS[2] * r120, 1)


# ---------------------------------------------------------------- 基準抓數
BENCHMARK_SYMBOL_DEFAULT = "2800.HK"   # 港版：恆生指數 ETF（盈富基金），取代美股版 SPY
MIN_BENCH_BARS = 300                   # 港版 250 日均線 + 120 根 REL 窗口，基準至少要 300 根


def fetch_benchmark(symbol: str = BENCHMARK_SYMBOL_DEFAULT, period: str = "30mo",
                    cache_dir: str = "data/cache/benchmark", quiet: bool = False):
    """基準 K 線（港版預設 2800.HK 盈富基金）。順序：當日快取 → core 抓數（騰訊→東方財富）→ yfinance 直抓。

    快取命中當天就抓過就不用網路；yfinance 在 CI 可用，本機偶爾會被限流，所以留一條 Nasdaq
    免 key 的備援（未復權，ETF 配息差异約 1%/年，對 REL 的影響在 ranking 上可忽略）。
    """
    import json
    import os
    import time

    os.makedirs(cache_dir, exist_ok=True)
    today = time.strftime("%Y-%m-%d")
    fp = os.path.join(cache_dir, f"{symbol}_{today}.json")
    frames = None
    if os.path.exists(fp):
        try:
            blob = json.load(open(fp, encoding="utf-8"))
            frames = _frame_from_rows(blob.get("dates") or [], blob.get("c") or [],
                                      blob.get("o") or [], blob.get("h") or [],
                                      blob.get("l") or [], blob.get("v") or [])
        except Exception:
            frames = None
    if frames is None or len(frames) < MIN_BENCH_BARS:
        frames = _bench_via_core(symbol, period)
        if frames is not None and len(frames) >= MIN_BENCH_BARS:
            _dump_bench(fp, frames)
    if frames is None or len(frames) < MIN_BENCH_BARS:
        try:
            alt = _bench_yfinance_direct(symbol, period)
        except Exception as exc:
            if not quiet:
                print(f"[benchmark] yfinance 備援也失敗：{exc!r}", flush=True)
            alt = None
        if alt is not None and len(alt) >= MIN_BENCH_BARS:
            frames = alt
            _dump_bench(fp, frames)
    if frames is None and not quiet:
        print(f"[benchmark] {symbol} 抓不到（騰訊／東方財富／yfinance 都失敗），動量層會退化", flush=True)
    return frames


def _bench_via_core(symbol: str, period: str):
    """港版主路徑：走 core.hermes_core（騰訊港股日線 → 東方財富備援，含本地快取）。"""
    try:
        from core import hermes_core as hc
        got = hc.download_daily([symbol], period=period, batch=1, retries=2)
        return got.get(symbol)
    except Exception:
        return None


def _bench_yfinance_direct(symbol: str, period: str):
    """最後一道備援：本機裝了 yfinance 時直接抓（2800.HK 在 Yahoo 有報價，
    但本機實測常被 YFRateLimitError 擋，所以只當備援、不當主路徑）。"""
    try:
        import yfinance as yf
        df = yf.download(symbol, period=period, interval="1d", auto_adjust=True,
                         progress=False, threads=False, prepost=False, timeout=30)
        if df is None or getattr(df, "empty", True):
            return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
        from core import hermes_core as hc
        return hc._normalize_frame(df)
    except Exception:
        return None


def _bench_nasdaq(symbol: str):
    import json
    import urllib.request
    from datetime import date, timedelta
    url = (f"https://api.nasdaq.com/api/quote/{symbol}/historical?assetclass=etf"
           f"&fromdate={(date.today() - timedelta(days=800)).isoformat()}&todate={date.today().isoformat()}&limit=9999")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            blob = json.loads(resp.read().decode("utf-8", "replace"))
    except Exception:
        return None
    rows = ((blob or {}).get("data") or {}).get("tradesTable", {}).get("rows") or []
    dates, o, h, l, c, v = [], [], [], [], [], []
    for r in reversed(rows):
        try:
            d = str(r.get("date", "")).split("/")
            if len(d) != 3:
                continue
            iso = f"{int(d[2]):04d}-{int(d[0]):02d}-{int(d[1]):02d}"
            vals = []
            for key in ("open", "high", "low", "close", "volume"):
                raw = str(r.get(key, "")).replace("$", "").replace(",", "")
                vals.append(float(raw))
            # 六个欄位要一起成立才能 append（先 append 日期再爆 float 會讓長度錯位）
            dates.append(iso)
            o.append(vals[0]); h.append(vals[1]); l.append(vals[2]); c.append(vals[3]); v.append(vals[4])
        except Exception:
            continue
    return _frame_from_rows(dates, c, o, h, l, v)


def _frame_from_rows(dates, c, o, h, l, v):
    if not dates or len(dates) != len(c):
        return None
    df = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c,
                       "Volume": [int(x) for x in v]}, index=pd.to_datetime(dates))
    idx = pd.to_datetime(df.index)
    df.index = idx.tz_localize(None) if getattr(idx, "tz", None) is not None else idx
    return df.sort_index()


def load_bench_file(fp):
    """讀回 _dump_bench 寫的 JSON 基準（runner 抓一次、各 shard 共用）。

    2026-12-19（與美股版同步）：過去每個 shard 各自 fetch_benchmark()，同一支 2800.HK
    被抓 N 次；被限流時 fetch 內部還要走備援並吃 30 秒 timeout，直接變成該片的牆鐘下限。
    """
    import json
    blob = json.load(open(fp, encoding="utf-8"))
    return _frame_from_rows(blob.get("dates") or [], blob.get("c") or [],
                            blob.get("o") or [], blob.get("h") or [],
                            blob.get("l") or [], blob.get("v") or [])


def _dump_bench(fp, df):
    import json
    import os
    try:
        os.makedirs(os.path.dirname(fp) or ".", exist_ok=True)
        json.dump({"dates": [d.strftime("%Y-%m-%d") for d in df.index],
                   "o": [round(float(x), 4) for x in df["Open"]],
                   "h": [round(float(x), 4) for x in df["High"]],
                   "l": [round(float(x), 4) for x in df["Low"]],
                   "c": [round(float(x), 4) for x in df["Close"]],
                   "v": [int(x) for x in df["Volume"]]}, open(fp, "w", encoding="utf-8"))
    except Exception:
        pass


# ---------------------------------------------------------------- 波段（zigzag）
# 【未】波段定義：以 ATR14 為尺的 zigzag 折線；翻轉必須超過 wave_atr_mult×ATR14 才算一段。
#      1.5×ATR14 是「一天多點的正常雜訊不算一段」與「連三天的小反彈也算一段」的中間值，
#      可在 config 調（越大越粗、數出的波段越少）。
# 【課】使用者的規則：「超過第二個波段的不要做」→ 從窗戶內最低點起算，上漲波段数 > 2 就不做。
def atr14(df: pd.DataFrame, n: int = 14) -> pd.Series:
    h = df["High"].astype(float)
    l = df["Low"].astype(float)
    c = df["Close"].astype(float)
    pc = c.shift(1)
    tr = pd.concat([(h - l), (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    return tr.rolling(n).mean()


def zigzag_pivots(df: pd.DataFrame, atr_mult: float = 1.5, atr_n: int = 14,
                  lookback: int = 120) -> list:
    """回傳 [(kind, pos, price), ...]，kind in ('low','high')，pos 是 df 內 positional index。

    用收盤做折線（不是 high/low），因為「波段」要看的是價格真的移了多遠，
    插針不該單獨算一段；突破日的最高價在後續規則裡另外用。
    """
    c = df["Close"].astype(float).to_numpy()
    a = atr14(df, atr_n).to_numpy()
    n = len(c)
    if n < atr_n + 5:
        return []
    start = max(0, n - int(lookback))
    piv: list = []
    trend = 0                       # 0 未定、1 往上、-1 往下
    ext = start                     # 目前這段極值的 positional index
    for i in range(start + 1, n):
        th = atr_mult * (a[i] if np.isfinite(a[i]) and a[i] > 0 else 0.0)
        if th <= 0:
            continue
        if trend == 0:
            if c[i] - c[ext] >= th:
                piv.append(("low", ext, float(c[ext])))
                trend, ext = 1, i
            elif c[ext] - c[i] >= th:
                piv.append(("high", ext, float(c[ext])))
                trend, ext = -1, i
            continue
        if trend == 1:
            if c[i] > c[ext]:
                ext = i
            elif c[ext] - c[i] >= th:
                piv.append(("high", ext, float(c[ext])))
                trend, ext = -1, i
        else:
            if c[i] < c[ext]:
                ext = i
            elif c[i] - c[ext] >= th:
                piv.append(("low", ext, float(c[ext])))
                trend, ext = 1, i
    if trend == 1:
        piv.append(("high", ext, float(c[ext])))
    elif trend == -1:
        piv.append(("low", ext, float(c[ext])))
    return piv


def advance_waves(df: pd.DataFrame, atr_mult: float = 1.5, atr_n: int = 14,
                  lookback: int = 120) -> dict:
    """數「上漲波段」：從窗戶内的最低低點往後，zigzag 的低→高腿算一個波段。

    回傳 {'count': n, 'waves': [{'i','low_date','low','high_date','high','gain_pct'}...],
          'last_high_date','last_high','anchor_low_date','anchor_low',
          'pulling_back': bool（最後一個 pivot 是 high 且目前收盤已从那里回落）}
    """
    piv = zigzag_pivots(df, atr_mult=atr_mult, atr_n=atr_n, lookback=lookback)
    if not piv:
        return {"count": 0, "waves": [], "last_high_date": None, "last_high": None,
                "anchor_low_date": None, "anchor_low": None, "pulling_back": False,
                "pivots": []}
    lows = [(pos, price) for kind, pos, price in piv if kind == "low"]
    if not lows:
        return {"count": 0, "waves": [], "last_high_date": None, "last_high": None,
                "anchor_low_date": None, "anchor_low": None, "pulling_back": False,
                "pivots": piv}
    anchor_pos, anchor_price = min(lows, key=lambda x: x[1])
    waves = []
    cur_low_pos, cur_low = anchor_pos, anchor_price
    for kind, pos, price in piv:
        if pos <= anchor_pos:
            continue
        if kind == "low":
            cur_low_pos, cur_low = pos, price
        else:
            if price > cur_low:
                waves.append({"i": len(waves) + 1,
                              "low_pos": int(cur_low_pos),
                              "low_date": _d(df, cur_low_pos), "low": round(cur_low, 4),
                              "high_pos": int(pos), "high_date": _d(df, pos),
                              "high": round(price, 4),
                              "gain_pct": round((price / cur_low - 1.0) * 100.0, 2) if cur_low > 0 else None,
                              "bars": int(pos - cur_low_pos)})
    last_kind, last_pos, last_price = piv[-1]
    return {"count": len(waves), "waves": waves,
            "last_high_date": waves[-1]["high_date"] if waves else None,
            "last_high": waves[-1]["high"] if waves else None,
            "anchor_low_date": _d(df, anchor_pos), "anchor_low": round(anchor_price, 4),
            "pulling_back": bool(last_kind == "high"),
            "last_pivot": {"kind": last_kind, "pos": int(last_pos), "date": _d(df, last_pos),
                           "price": round(float(last_price), 4)},
            "pivots": piv}


def _d(df: pd.DataFrame, pos: int) -> str:
    try:
        v = df.index[pos]
        return v.strftime("%Y-%m-%d") if hasattr(v, "strftime") else str(v)[:10]
    except Exception:
        return None



# ---------------------------------------------------------------- 波段位置（第幾個波段）
def wave_position(df: pd.DataFrame, direction: str = "long", atr_mult: float = 1.5,
                  atr_n: int = 14, lookback: int = 120) -> dict:
    """現在處在第幾個「推進波段」裡（做多數上漲波段、做空數下跌波段）。

    定義（跟使用者讲的「第二個波段」對齊，錨在信號端而不是窗戶内的極端點）：
      · 先取 zigzag 折線的極值點（翻轉幅度 ≥ atr_mult×ATR14 才算一個 pivot）。
      · 做多：以「最後一個高點 pivot」為當前波段頂，往前回溯——前一個高點更低、
        而且中間那個低點比再前面一個低點更高（HH＋HL）就把鏈拉長一格；斷掉就停。
        鏈長 1＝第 1 波段（第一次推進），2＝第 3 波段？——不，我們照使用者的說法計數：
        第 1 個上漲波段＝鏈長 1，第 2 個＝鏈長 2，鏈長 ≥3 就是「超過第二個波段」。
      · 做空：鏡像（LH＋LL，以最後一個低點 pivot 為當前波段底）。
    回傳 {'wave_no': n, 'ok_for': max_n 由呼叫端判, 'chain': [...], 'cur_high'/'cur_low',
          'anchor_low_date','anchor_high_date','pulling_back','pivots'}
    """
    piv = zigzag_pivots(df, atr_mult=atr_mult, atr_n=atr_n, lookback=lookback)
    empty = {"wave_no": 0, "chain": [], "pivots": piv, "cur_extreme": None,
             "anchor_low_date": None, "anchor_high_date": None, "pulling_back": False}
    if not piv:
        return empty
    long_side = str(direction).lower() in ("long", "l", "buy", "1")
    highs = [p for p in piv if p[0] == "high"]
    lows = [p for p in piv if p[0] == "low"]
    seq = highs if long_side else lows
    opp = lows if long_side else highs
    if not seq:
        return empty
    chain = [seq[-1]]
    # 往前一格一格比：需同向極值一路創新高（做多）/ 一路跌破新低（做空），
    # 且中間的反向 pivot 也要一路抬高（做多）/ 压低（做空）
    i_hi, i_opp = len(seq) - 1, len(opp) - 1
    while i_hi - 1 >= 0 and i_opp >= 0:
        prev_ext = seq[i_hi - 1]
        between = opp[i_opp]
        # 中間的反向 pivot 必頇位於 prev_ext 之後
        if between[1] <= prev_ext[1]:
            break
        if long_side:
            better_ext = prev_ext[2] < chain[-1][2]          # 前一個高點較低（HH）
            better_opp = True
            if i_opp - 1 >= 0 and opp[i_opp - 1][1] < prev_ext[1]:
                better_opp = opp[i_opp][2] > opp[i_opp - 1][2]   # 低點一路抬高（HL）
        else:
            better_ext = prev_ext[2] > chain[-1][2]          # 前一個低點較高（LH）
            better_opp = True
            if i_opp - 1 >= 0 and opp[i_opp - 1][1] < prev_ext[1]:
                better_opp = opp[i_opp][2] < opp[i_opp - 1][2]   # 高點一路压低（LL）
        if not (better_ext and better_opp):
            break
        chain.append(prev_ext)
        i_hi -= 1
        i_opp -= 1
    chain.reverse()
    last_kind = piv[-1][0]
    out = {"wave_no": len(chain),
           "chain": [{"kind": k, "pos": int(p), "date": _d(df, p), "price": round(float(v), 4)}
                     for k, p, v in chain],
           "pivots": piv,
           "cur_extreme": {"kind": seq[-1][0], "pos": int(seq[-1][1]),
                           "date": _d(df, seq[-1][1]), "price": round(float(seq[-1][2]), 4)},
           "anchor_low_date": _d(df, min(lows, key=lambda x: x[2])[1]) if lows else None,
           "anchor_high_date": _d(df, max(highs, key=lambda x: x[2])[1]) if highs else None,
           "pulling_back": bool((long_side and last_kind == "high") or (not long_side and last_kind == "low"))}
    return out


def wave_gate(symbol: str, df: pd.DataFrame, cfg: dict | None = None,
              direction: str = "long", atr_mult: float = 1.5, lookback: int = 120,
              max_waves: int = 2) -> dict:
    """共用閘門：把「超過第二個波段不做」做成一個判定。

    參數讀 cfg：max_advance_waves / wave_atr_mult / wave_lookback_bars（缺省用傳入值）。
    回傳 {'ok','wave_no','max','chain','cur_extreme','pulling_back','atr_mult','lookback_bars'}
    """
    cfg = cfg or {}
    mx = int(cfg.get("max_advance_waves", max_waves))
    am = float(cfg.get("wave_atr_mult", atr_mult))
    lb = int(cfg.get("wave_lookback_bars", lookback))
    info = wave_position(df, direction=direction, atr_mult=am, lookback=lb)
    no = int(info["wave_no"])
    # 找不到任何 pivot（走勢太平）時不擋：沒有「第 3 波段」的證據
    ok = (no == 0) or (no <= mx)
    return {"ok": ok, "wave_no": no, "max": mx, "direction": direction,
            "chain": info["chain"], "cur_extreme": info["cur_extreme"],
            "pulling_back": info["pulling_back"], "atr_mult": am, "lookback_bars": lb}


# ---------------------------------------------------------------- 全池統計與類別
def pool_stats(df: pd.DataFrame, bench: pd.DataFrame | None = None,
               sma_n: int = 250, slope_bars: int = 20, window: int = 120) -> dict:
    """worker 對每一檔都算的動量原始值（百分位留给 combine）。

    欄位對齊原掃描器輸出的 Symbol/Price/REL20/60/120/High120/VWAP120/SMA250/SMA250Slope/
    BreakoutPct/VWAPDev/DistToSMA250（momentum_rank_scanner.py:420-421、465-514）。
    港版把長天期均線從 200 改成 250（港股慣用 250 日線），欄位名稱也跟著叫 sma250。
    """
    out = rel_to_benchmark(df, bench)
    close = df["Close"].astype(float)
    out["price"] = round(float(close.iloc[-1]), 4)
    sma = close.rolling(sma_n).mean()
    if len(sma.dropna()):
        out["sma250"] = round(float(sma.iloc[-1]), 4)
        out["dist_sma250_pct"] = round((float(close.iloc[-1]) / float(sma.iloc[-1]) - 1.0) * 100.0, 2)
        y = sma.tail(slope_bars).to_numpy()
        if np.isfinite(y).all() and len(y) >= 2:
            x = np.arange(len(y), dtype=float)
            try:
                out["sma250_slope"] = round(float(np.polyfit(x, y, 1)[0]), 6)
            except Exception:
                out["sma250_slope"] = None
    hi = float(df["High"].astype(float).tail(window).max())
    if hi > 0:
        out["high_120"] = round(hi, 4)
        out["dist_high_pct"] = round((float(close.iloc[-1]) / hi - 1.0) * 100.0, 2)
    vol = df["Volume"].astype(float).tail(window) if "Volume" in df.columns else None
    if vol is not None and len(vol) == window and float(vol.sum()) > 0:
        vw = float((close.tail(window) * vol).sum() / vol.sum())
        out["vwap120"] = round(vw, 4)
        out["vwap_dev_pct"] = round((float(close.iloc[-1]) / vw - 1.0) * 100.0, 2)
    return out


def momentum_category(r20, r60, r120, dist_sma250=None, sma250_slope=None) -> str | None:
    """【課】momentum_rank_scanner.py:552-585 的四類；回 'cat1'..'cat4'，都不合回 None。

      cat1：20R 與 60R 同在 75–89，且 120R < 80          （剛啟動、還沒被炒過）
      cat2：20R 與 60R ≥ 90，且 120R < 80                （爆发中、年線還沒跟上）
      cat3：Rank ≥ 90                                    （综合实力前排）
      cat4：股價在 SMA250（港版長天期線）之上且斜率 > 0（按距該線近→遠排）
    """
    if None in (r20, r60, r120):
        return None
    c1 = 75 <= r20 <= 89 and 75 <= r60 <= 89 and r120 < 80
    c2 = r20 >= 90 and r60 >= 90 and r120 < 80
    rank = composite_rank(r20, r60, r120)
    c3 = rank is not None and rank >= 90
    if c1:
        return "cat1"
    if c2:
        return "cat2"
    if c3:
        return "cat3"
    # 【課】cat4 只從 cat1∪cat2∪cat3 的候選人裡挑（原檔 573-579 行：先 concat 三類再去重），
    #       條件是股價在 SMA250 之上且斜率>0；不是「全池所有站上 SMA250 的都算 cat4」。
    if (c1 or c2 or c3) and dist_sma250 is not None and dist_sma250 > 0 \
            and (sma250_slope is None or sma250_slope > 0):
        return "cat4"
    return None
