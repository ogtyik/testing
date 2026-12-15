# -*- coding: utf-8 -*-
"""verify_double_top — 「雙頂回調買點」6 條新規則的結構斷言（合成資料）。

使用者 2026-12-15 晚間重新定義（舊的 box_top_dt／box_under_tops 兩條分支已整段刪除）：
  ① 兩頂之間必須 > 60 個交易日；兩頂之間不得有更高點。
  ② 右頂後回調最深要落在 50–65% 之間、上限不得超過 70%，且不得低過兩頂之間的最低點。
  ④ 兩頂之間的最低點要升穿「位於兩頂之間、且在它左邊」的那個箱體（破底 → 破底翻）。
  ⑤ 買點一：回撤 > 0.5、在 0.618 左右、不低於 0.70，且該位同時落在左邊箱體／支撐上。
  ⑥ 買點二：右頂右側貼上沿的小箱體（在雙頂之下、5–20 個交易日）→ 待突破／突破。

斷言：
  A 買點一（0.618 回踩）命中，fib 錨點、箱體位置、檢查旗標、marks 標籤自洽；
  B 買點二「待突破」命中：小箱體在雙頂之下、波幅 ≤3%、貼上沿 ≤3%、5–20 根；
  C 買點二「突破」命中：收盤站上箱頂 >0.5%、仍未破雙頂、突破日在最近 5 根內；
  D 反例一律不命中：①間距不足 ①兩頂之間有更高點 ②回撤過深（破谷）②回撤太淺
    ④沒有箱體／0.618 不落在箱體 ⑥箱體太寬 ⑥箱體太短 ⑥假突破（+0.1%）
    以及「回調後已收盤站上雙頂」（形態已兌現）、「右頂太久以前」（fresh_bars）；
  E scan_symbol 接進 Hit 清單、score=0、score_mode='structural'；
  F 參數契約：DOUBLE_TOP_DEFAULTS 與 YAML scanners.head_shoulder.double_top 同步。

跑法:  cd us-all-scanner && python tests\\verify_double_top.py
"""

from __future__ import annotations

import sys as _sys

for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import sys
from pathlib import Path

import numpy as np
import pandas as pd

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO))

from scanners import head_shoulder as hs  # noqa: E402

TOP1 = 4051.68          # 左頂（圖上 4,051.68）
TOP2 = 4058.00          # 右頂（略高，仍在 top_diff_pct 2% 內）
VALLEY = 3800.00        # 兩頂之間的最低點（＝fib 0）
FIB618 = TOP2 - 0.618 * (TOP2 - VALLEY)   # 3,898.56
BOX_LO, BOX_HI = 3880.0, 3920.0           # 兩頂之間、谷左邊的箱體（籌碼區）

PROBLEMS: list[str] = []


def problem(msg: str) -> None:
    PROBLEMS.append(msg)
    print(f"  ✗ {msg}")


def build(mode: str = "buy1", gap2: int = 165, spike: float | None = None,
          pb_low: float = FIB618, valley: float = VALLEY,
          box_lo: float = BOX_LO, box_hi: float = BOX_HI,
          box: bool = True, flat_mid: bool = False,
          tail_lo: float = 4035.0, tail_hi: float = 4045.0,
          tail_bars: int = 7, breakout_pct: float | None = None,
          reclaim: bool = False, stale_pad: int = 0) -> pd.DataFrame:
    """按規則幾何造一條日線（收盤路徑分段線性，OHLC 由收盤＋小影線補出）。

    mode='buy1'   ：右頂後回調到 0.618、最後幾根貼著 0.618 收（買點一）
    mode='box'    ：回調到 0.618 後重新上漲、逼近雙頂不破，貼上沿橫出小箱體（買點二）
    """
    pts: list[tuple[int, float]] = [(0, 5200.0), (39, 4100.0), (95, 4030.0), (99, TOP1)]
    # ① 左頂之後：橫出箱體（兩頂之間、谷的左邊）→ 谷跌破箱底 → 再收復箱頂 → 右頂
    if box:
        pts.append((104, 3990.0))
        pts.append((107, box_hi))
        i, k = 107, 0
        while i <= 135:                       # 箱內來回，波幅 = box_hi-box_lo（1%）
            seq = [box_hi, box_lo, box_hi * 0.999, box_lo * 1.002]
            pts.append((i, seq[k % 4]))
            i += 4
            k += 1
        pts.append((137, box_hi * 0.995))
    else:
        pts.append((104, 3990.0))
        pts.append((137, 3900.0))             # 單邊下滑：沒有任何水平箱體
    if flat_mid:
        pts.append((139, valley))
    pts.append((141, valley))
    if spike is not None:
        pts.append((150, spike))              # 反例（MAA 型）：兩頂之間冒出更高的頂
    pts.append((gap2, TOP2))

    n_end = gap2
    if mode == "buy1":
        pts += [(gap2 + 6, pb_low), (gap2 + 10, pb_low * 1.002)]
    else:
        pts += [(gap2 + 6, pb_low), (gap2 + 20, tail_hi)]
        a = gap2 + 21                          # 貼上沿小箱體
        bw = tail_hi - tail_lo
        seq = [tail_hi, tail_lo, tail_hi - bw * 0.15, tail_lo + bw * 0.40]
        for j in range(tail_bars):
            pts.append((a + j, seq[j % 4]))
        if breakout_pct is not None:
            pts.append((a + tail_bars, tail_hi * (1.0 + breakout_pct / 100.0)))
    n_end = max(p[0] for p in pts)
    if reclaim:
        pts.append((n_end + 1, TOP2 * 1.004))
    if stale_pad:
        pts.append((max(p[0] for p in pts) + stale_pad, TOP2 * 0.98))

    idxs = np.array([p[0] for p in pts], dtype=float)
    vals = np.array([p[1] for p in pts], dtype=float)
    n = int(idxs[-1]) + 1
    close = np.interp(np.arange(n, dtype=float), idxs, vals)
    open_ = np.concatenate([[close[0]], close[:-1]])
    wick = close * 0.0006
    high = np.maximum(open_, close) + wick
    low = np.minimum(open_, close) - wick
    dates = pd.bdate_range("2025-06-02", periods=n)
    return pd.DataFrame({"Open": open_, "High": high, "Low": low,
                         "Close": close, "Volume": np.full(n, 2_000_000.0)}, index=dates)


CFG = {"double_top": {"enabled": True}}


def hits_of(df, cfg=None):
    return hs.scan_double_top("TEST", df, cfg or CFG)


def phases(hits_):
    return [h["detail"]["phase"] for h in hits_]


def check_buy1() -> None:
    print("A 買點一：0.618 回踩（箱體＝兩頂之間、谷的左邊）")
    hs_ = hits_of(build("buy1"))
    if len(hs_) != 1:
        problem(f"買點一應命中 1 條，實得 {len(hs_)}（{phases(hs_)}）")
        return
    h = hs_[0]
    d = h["detail"]
    if h["pattern"] != hs.DT_BUY1_PATTERN:
        problem(f"pattern 錯：{h['pattern']}")
    if d["phase"] != "0.618 回踩" or d["signal_state"] != "pullback":
        problem(f"階段欄錯：{d['phase']}/{d['signal_state']}")
    if d["double_top_gap_days"] <= 60:
        problem(f"兩頂間距應 >60 根，實得 {d['double_top_gap_days']}")
    if abs(d["tops_high"] / TOP2 - 1.0) > 0.002:
        problem(f"tops_high 應為右頂 {TOP2}（含影線），實得 {d['tops_high']}")
    if abs(d["valley_low"] / VALLEY - 1.0) > 0.002:
        problem(f"谷應為 {VALLEY}（含影線），實得 {d['valley_low']}")
    if not (50.0 <= d["retr_pct"] <= 70.0):
        problem(f"回撤 {d['retr_pct']}% 應落在 50–70%")
    if not (d["fib_070"] < d["fib_0618"] < d["tops_high"]):
        problem("0.70 應比 0.618 更低、且兩者都在雙頂之下")
    if not (d["mid_box_low"] <= d["fib_0618"] * 1.04
            and d["fib_0618"] * 0.96 <= d["mid_box_high"]):
        problem(f"0.618 {d['fib_0618']} 沒有落在中間箱體 "
                f"{d['mid_box_low']}-{d['mid_box_high']}")
    if not (d["mid_box_low"] > d["valley_low"]):
        problem("中間箱體應在谷之上（谷跌破它、之後才收復）")
    if d["mid_box_end_date"] >= d["valley_date"]:
        problem("中間箱體必須出現在谷之前（＝在谷的左邊）")
    if d["mid_box_break_date"] is None or d["mid_box_break_date"] <= d["valley_date"]:
        problem("箱體必須在谷之後被收復（破底翻）")
    for k in ("gap_over_60_bars", "no_higher_high_between_tops", "mid_box_broken_up",
              "pullback_in_50_70", "pullback_above_valley", "fib_0618_at_mid_box"):
        if not d["checks"].get(k):
            problem(f"checks['{k}'] 應為 True")
    if d["checks"].get("small_box_5_20_below_tops"):
        problem("買點一不該帶小箱體")
    if not (d["stop_price"] < d["entry_price"] < d["target_1"] < d["target_2"]):
        problem(f"止損/進場/目標次序不對：{d['stop_price']}/{d['entry_price']}/"
                f"{d['target_1']}/{d['target_2']}")
    if abs(d["stop_price"] - d["fib_070"] * 0.99) > 0.05:
        problem(f"止損應貼在 0.70（{d['fib_070']}）之下，實得 {d['stop_price']}")
    labels = " ".join(str(m.get("label") or "") for m in h["marks"])
    for kw in ("雙頂", "中間箱體", "0.618", "止損", "目標1"):
        if kw not in labels:
            problem(f"marks 標籤缺「{kw}」")
    print(f"  兩頂 {d['double_top_1_date']}/{d['double_top_2_date']}（間距 "
          f"{d['double_top_gap_days']} 根）谷 {d['valley_low']}、箱體 "
          f"{d['mid_box_low']}-{d['mid_box_high']}（{d['mid_box_bars']} 根、升穿 "
          f"{d['mid_box_break_pct']}%）、回撤 {d['retr_pct']}%、0.618 {d['fib_0618']}"
          f"、0.70 {d['fib_070']}")


def check_pending() -> None:
    print("B 買點二 待突破：雙頂下方貼上沿的小箱體")
    hs_ = hits_of(build("box"))
    if len(hs_) != 1:
        problem(f"待突破應命中 1 條，實得 {len(hs_)}（{phases(hs_)}）")
        return
    h, d = hs_[0], hs_[0]["detail"]
    if h["pattern"] != hs.DT_PENDING_PATTERN:
        problem(f"pattern 錯：{h['pattern']}")
    if d["phase"] != "待突破" or d["signal_state"] != "watch":
        problem(f"階段欄錯：{d['phase']}/{d['signal_state']}")
    if d["breakout_date"] is not None:
        problem("待突破不該有突破日")
    if not (d["box_low"] < d["box_high"] <= d["tops_high"]):
        problem("小箱體要整條在雙頂之下")
    if not (5 <= d["box_bars"] <= 20):
        problem(f"小箱體應 5–20 根，實得 {d['box_bars']}")
    if d["box_height_pct"] > 3.0:
        problem(f"小箱體波幅應 ≤3%，實得 {d['box_height_pct']}%")
    if d["box_hug_tops_pct"] > 3.0:
        problem(f"小箱體應貼上沿 ≤3%，實得 {d['box_hug_tops_pct']}%")
    if abs(d["trigger_price"] - d["box_high"]) > 1e-6:
        problem("待突破的觸發價應等於箱頂")
    if d["box_start_date"] <= d["pullback_date"]:
        problem("小箱體必須在回調低點之後（先回調、再上漲貼上沿）")
    if not d["checks"].get("small_box_5_20_below_tops"):
        problem("checks['small_box_5_20_below_tops'] 應為 True")
    print(f"  箱體 {d['box_low']}-{d['box_high']}（{d['box_bars']} 根、波幅 "
          f"{d['box_height_pct']}%、貼上沿 {d['box_hug_tops_pct']}%）、觸發 "
          f"{d['trigger_price']}、止損 {d['stop_price']}、RR {d['risk_reward_1']}")


def check_breakout() -> None:
    print("C 買點二 突破：收盤站上箱頂（仍未破雙頂）")
    hs_ = hits_of(build("box", tail_lo=4010.0, tail_hi=4020.0, breakout_pct=0.8))
    br = [h for h in hs_ if h["detail"]["phase"] == "突破"]
    if len(br) != 1:
        problem(f"突破應命中 1 條，實得 {len(br)}（{phases(hs_)}）")
        return
    h, d = br[0], br[0]["detail"]
    if h["pattern"] != hs.DT_BREAK_PATTERN:
        problem(f"pattern 錯：{h['pattern']}")
    if d["signal_state"] != "breakout":
        problem(f"signal_state 應為 breakout，實得 {d['signal_state']}")
    if d["breakout_bars_ago"] != 0:
        problem(f"突破日應為最後一根，實得 ago={d['breakout_bars_ago']}")
    if d["entry_price"] <= d["box_high"]:
        problem("突破的進場價應高於箱頂")
    if d["entry_price"] > d["tops_high"]:
        problem("突破小箱體時收盤不得已穿雙頂")
    if not d["checks"].get("breakout_of_box"):
        problem("checks['breakout_of_box'] 應為 True")
    print(f"  突破日 {d['breakout_date']}、進場 {d['entry_price']}（箱頂 "
          f"{d['box_high']}）、止損 {d['stop_price']}、目標 {d['target_1']}/{d['target_2']}")


def check_negatives() -> None:
    print("D 反例：都不該命中")
    cases = {
        "①兩頂間距只有 31 根": dict(gap2=130),
        "①兩頂之間有更高的頂（MAA 型）": dict(spike=TOP2 * 1.03),
        "②回撤過深、跌破谷底": dict(pb_low=VALLEY * 0.99),
        "②回撤太淺（只到 0.22）": dict(pb_low=TOP2 - 0.22 * (TOP2 - VALLEY)),
        "④沒有箱體（單邊下滑）": dict(box=False),
        "④0.618 不落在箱體上": dict(box_lo=3960.0, box_hi=3985.0),
        "回調後已收盤站上雙頂（形態已兌現）": dict(reclaim=True),
        "右頂在 200 根以前（fresh_bars）": dict(stale_pad=200),
    }
    for name, kw in cases.items():
        hs_ = hits_of(build(**kw))
        print(f"  {name} → {len(hs_)} 條 {phases(hs_)}")
        if hs_:
            problem(f"反例「{name}」不該命中，實得 {len(hs_)} 條（{phases(hs_)}）")

    # ①-b 右頂之後被站上去（更高點）→ 雙頂不成立（ROLY／TROW／FCNCA／FE／URBN 型）
    df = build("buy1")
    gp = list(df.index).index(df.index[-1])
    df2 = df.copy()
    df2.iloc[-3:, df2.columns.get_loc("High")] = TOP2 * 1.02
    hs_ = hits_of(df2)
    print(f"  ①-b 右頂之後 High 超過雙頂 → {len(hs_)} 條 {phases(hs_)}")
    if hs_:
        problem(f"反例「右頂後被站上去」不該命中，實得 {len(hs_)} 條（{phases(hs_)}）")

    # ④ 中間箱體太短（只有 12 根）→ 兩週的停頓不算箱體（LAMR／PNW 型：下跌中繼）
    # ④ 影線尖頂不算邊（第 3 高／第 3 低）→ HLI 那種中間插一根衝出去又回來的影線，仍要抓到箱體
    P = dict(hs.DOUBLE_TOP_DEFAULTS)
    H = np.concatenate([np.full(20, 100.0), np.linspace(99.0, 96.5, 12), np.full(20, 100.0)])
    L = H - 1.0
    Cb = (H + L) / 2.0
    short = hs._dt_mid_box(H, L, Cb, 0, 44, 45, 90.0, 97.0, P)
    print(f"  ④中間箱體只有 12 根 → {short}")
    if short:
        problem(f"反例「箱體只有 12 根」不該算箱體，實得 {short['bars']} 根")

    n2 = 60
    Hh = np.full(n2, 147.0)
    Ll = np.full(n2, 126.0)
    Cc = np.full(n2, 147.0)
    for i in range(15, 41):              # 26 根橫盤：142 / 132 兩條邊輪流被打
        if i % 4 in (0, 1):
            Hh[i], Ll[i] = 142.0, 133.5
        else:
            Hh[i], Ll[i] = 140.5, 132.0
        Cc[i] = 137.0
    Hh[25] = 144.5                       # 影線尖頂（+1.8%）
    Ll[30] = 130.2                       # 影線尖底（-1.4%）
    Ll[55] = 110.0                       # 谷：跌破箱底
    Cc[55] = 111.0
    Cc[56:] = 150.0                      # 谷之後收復（收盤升穿箱頂）
    P2 = dict(P, mid_box_min_bars=20)
    wick = hs._dt_mid_box(Hh, Ll, Cc, 0, 55, 59, 110.0, 137.0, P2)
    print(f"  ④箱體中間插一根影線 → "
          f"{'抓到 %s 根 %s–%s' % (wick['bars'], wick['lo'], wick['hi']) if wick else None}")
    if not wick:
        problem("影線尖頂不該把整段橫盤判成「不夠橫」（HLI 型）")

    # ④ 形狀單元：准縮窄、不准擴張、左右高度差 ≤ box_max_taper
    P3 = dict(P, mid_box_min_bars=20)
    ex_tol = float(P['box_expand_tol_pct']) / 100.0
    taper = float(P['box_max_taper'])
    flat_H = np.array([140.0, 138.0] * 10)
    flat_L = np.array([132.0, 134.0] * 10)
    cases = {
        "齊平（左右同高）": (flat_H, flat_L, True),
        "慢慢縮窄（右＝左的 75%）": (np.concatenate([np.full(10, 140.0), np.full(10, 139.0)]),
                                    np.concatenate([np.full(10, 132.0), np.full(10, 133.0)]), True),
        "逐漸擴大（右＝左的 150%）": (np.concatenate([np.full(10, 138.0), np.full(10, 143.0)]),
                                     np.concatenate([np.full(10, 134.0), np.full(10, 130.0)]), False),
        "左右差 60%（斜帶）": (np.concatenate([np.full(10, 142.0), np.full(10, 137.0)]),
                               np.concatenate([np.full(10, 132.0), np.full(10, 133.0)]), False),
    }
    for name, (Hc, Lc, want) in cases.items():
        got = hs._dt_band_taper_ok(Hc, Lc, len(Hc), ex_tol, taper)
        print(f"  ④形狀 {name} → {'成立' if got else '不成立'}")
        if got != want:
            problem(f"形狀「{name}」應為{'成立' if want else '不成立'}")

    # ④ 整合：左右同高、上下沿輪流被踩的箱體 → 仍然要抓到（形狀規則不能誤殺真箱體）
    Hf = np.full(60, 147.0); Lf = np.full(60, 126.0); Cf = np.full(60, 147.0)
    for i in range(15, 41):
        if i % 4 in (0, 1):
            Hf[i], Lf[i] = 142.0, 133.5
        else:
            Hf[i], Lf[i] = 140.5, 132.0
        Cf[i] = 137.0
    Lf[55] = 110.0
    Cf[55] = 111.0
    Cf[56:] = 150.0
    flat_box = hs._dt_mid_box(Hf, Lf, Cf, 0, 55, 59, 110.0, 137.0, P3)
    print(f"  ④整合：齊平箱體 → {'抓到 %s 根' % flat_box['bars'] if flat_box else None}")
    if not flat_box:
        problem("齊平箱體被形狀規則誤殺")

    # ⑥ 小箱體太寬（不緊緻）→ 不准報買點二；假突破（+0.1%）→ 不准報「突破」（最多待突破）
    hs_ = hits_of(build("box", tail_lo=3900.0, tail_hi=4035.0))
    bad = [h for h in hs_ if h["detail"]["phase"] in ("待突破", "突破")]
    print(f"  ⑥小箱體太寬（不緊緻）→ 買點二 {len(bad)} 條／全部 {len(hs_)} 條 {phases(hs_)}")
    if bad:
        problem(f"反例「小箱體太寬」不該報買點二，實得 {len(bad)} 條（{phases(bad)}）")
    hs_ = hits_of(build("box", tail_lo=4010.0, tail_hi=4020.0, breakout_pct=0.1))
    br = [h for h in hs_ if h["detail"]["phase"] == "突破"]
    print(f"  ⑥假突破（只高出箱頂 0.1%）→ 突破 {len(br)} 條／全部 {len(hs_)} 條 {phases(hs_)}")
    if br:
        problem(f"貼線假突破卻仍報「突破」{len(br)} 條")


def check_box_units() -> None:
    print("G 單元：_dt_small_box 的 5–20 根／波幅／貼上沿／在雙頂之下")
    P = dict(hs.DOUBLE_TOP_DEFAULTS)
    n = 40
    C = np.full(n, 4040.0)
    H = C + 2.0
    L = C - 2.0
    RIGHT_TOP = 4058.0
    box = hs._dt_small_box(H, L, C, n - 1, P, RIGHT_TOP)
    if not box:
        problem("G 正常 40 根橫盤應抓到箱體")
    elif not (5 <= box["bars"] <= 20):
        problem(f"G 箱體長度應 5–20 根，實得 {box['bars']}")
    # 只有 3 根橫盤（前面是大幅波動）→ 不該有箱體
    H2, L2, C2 = H.copy(), L.copy(), C.copy()
    C2[-3:] = 4040.0
    C2[-4] = 4030.0
    H2[-4], L2[-4] = 4032.0, 4028.0
    C2[:-3] = np.linspace(3900.0, 4030.0, n - 3)
    H2[:-3] = C2[:-3] + 2.0
    L2[:-3] = C2[:-3] - 2.0
    if hs._dt_small_box(H2, L2, C2, n - 1, P, RIGHT_TOP):
        problem("G 只有 3 根橫盤（前段是趨勢）不該判成小箱體")
    # 波幅 6% → 太寬
    C3 = np.tile(np.array([4010.0, 4070.0]), n // 2)
    if hs._dt_small_box(C3 + 2, C3 - 2, C3, n - 1, P, RIGHT_TOP * 1.2):
        problem("G 波幅 6% 的箱子不該入選（box_max_pct=3）")
    # 離雙頂 8% → 不夠貼上沿
    Cs = np.full(n, 3720.0)
    if hs._dt_small_box(Cs + 2, Cs - 2, Cs, n - 1, P, RIGHT_TOP):
        problem("G 距雙頂 8% 的箱子不該入選（hug_pct=3）")
    # 箱頂高過雙頂 → 不算「在雙頂之下」
    Ct = np.full(n, 4070.0)
    if hs._dt_small_box(Ct + 2, Ct - 2, Ct, n - 1, P, RIGHT_TOP):
        problem("G 箱頂高過雙頂不該入選")
    print(f"  正常 → 箱體 {box and box['bars']} 根；3 根／6% 波幅／離頂 8%／高過雙頂 → 全剔")


def check_scan_symbol() -> None:
    print("E scan_symbol：接進 Hit 清單、不評分")
    hits_ = hs.scan_symbol("TEST", build("buy1"),
                           {"double_top": {"enabled": True},
                            "gap_above": {"enabled": True, "score_bonus": 3.0}})
    mine = [h for h in hits_ if str(h.get("pattern", "")).startswith("雙頂回調買點")]
    if not mine:
        problem("scan_symbol 沒帶出雙頂分支")
        return
    for h in mine:
        if float(h["score"]) != 0.0:
            problem(f"結構分支不該有分數：{h['score']}")
        if h.get("score_mode") != "structural":
            problem("score_mode 應為 structural")
    print(f"  scan_symbol 回 {len(hits_)} 條，其中雙頂 {len(mine)} 條")


def check_params_contract() -> None:
    print("F 參數契約：程式預設 = YAML 設定")
    cfg_path = REPO / "config" / "scan_config.yaml"
    try:
        import yaml
        doc = yaml.safe_load(cfg_path.read_text(encoding="utf-8"))
        block = doc["scanners"]["head_shoulder"]["double_top"]
    except Exception as exc:                      # noqa: BLE001
        problem(f"讀不到 YAML 的 double_top：{exc}")
        return
    for k, v in block.items():
        if k not in hs.DOUBLE_TOP_DEFAULTS:
            problem(f"YAML 有程式不認得的 key：{k}")
            continue
        if isinstance(v, bool) or isinstance(hs.DOUBLE_TOP_DEFAULTS[k], bool):
            if bool(v) != bool(hs.DOUBLE_TOP_DEFAULTS[k]):
                problem(f"{k}: YAML {v} ≠ 預設 {hs.DOUBLE_TOP_DEFAULTS[k]}")
        elif isinstance(v, str) or isinstance(hs.DOUBLE_TOP_DEFAULTS[k], str):
            if str(v) != str(hs.DOUBLE_TOP_DEFAULTS[k]):
                problem(f"{k}: YAML {v} ≠ 預設 {hs.DOUBLE_TOP_DEFAULTS[k]}")
        elif float(v) != float(hs.DOUBLE_TOP_DEFAULTS[k]):
            problem(f"{k}: YAML {v} ≠ 預設 {hs.DOUBLE_TOP_DEFAULTS[k]}")
    missing = [k for k in hs.DOUBLE_TOP_DEFAULTS if k not in block]
    if missing:
        problem(f"YAML 少了 key：{missing}")
    if hs.btdt_long_period({"double_top": {"enabled": True}}) != "2y":
        problem("btdt_long_period 應回 2y")
    if hs.btdt_long_period({"double_top": {"enabled": False}}) != "":
        problem("關掉時 btdt_long_period 應回空字串")
    print(f"  YAML {len(block)} 個 key 與預設一致；btdt_long_period={hs.btdt_long_period({})}")


def main() -> int:
    check_buy1()
    check_pending()
    check_breakout()
    check_negatives()
    check_box_units()
    check_scan_symbol()
    check_params_contract()
    print()
    if PROBLEMS:
        print(f"FAIL：{len(PROBLEMS)} 項")
        return 1
    print("PASS：雙頂回調買點（0.618 回踩／待突破／突破）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
