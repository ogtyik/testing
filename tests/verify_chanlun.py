"""tests/verify_chanlun.py — 第 7 引擎（纏論結構）自測。

分三層，全部離線可跑（CI 沒有 czsc、也不需要網路）：
  A) 結構層（core/chan_lib.py）：包含處理、分型→筆、特徵序列→線段、中樞、三段力度背馳。
     每一條用「人造K線只滿足它」的方式驗，外加負向對照（平盤、單邊、破位元）。
  B) 信號層（scanners/chanlun.py）：三買／三賣的正例、回抽破位反例、距離門檻反例，
     以及每筆 hit 的契約欄位、marks 型別/顏色/日期、score 範圍、dedup_key。
  C) 隨機不變式：30 組隨機漫步 × 600 根，任何一組結構不自洽就算失敗
     （筆交替、筆連續、線段≥3筆、中樞 ZG>ZD、GG≥ZG>ZD≥DD、單元不重疊）。

用法：python tests/verify_chanlun.py [--site <site目錄>]
  --site 有 site/data/klines 時，額外用真 K 線重放全部 hit 做同樣的不變式檢查。
"""
from __future__ import annotations

import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import os
import sys

import numpy as np
import pandas as pd

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, REPO)
os.chdir(REPO)

from core import chan_lib as CL          # noqa: E402
import scanners.chanlun as CH            # noqa: E402


# ---------------------------------------------------------------- 造K線
def frame(px, vols=None, start="2023-01-02") -> pd.DataFrame:
    n = len(px)
    idx = pd.bdate_range(start=start, periods=n)
    c = np.asarray(px, dtype=float)
    o = np.concatenate([[c[0]], c[:-1]])
    h = np.maximum(o, c) * 1.004
    l = np.minimum(o, c) * 0.996
    v = np.asarray(vols if vols is not None else [1_000_000] * n, dtype=float)
    return pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}, index=idx)


def seg_prices(target, n):
    """從當前價線性走到 target，共 n 根。"""
    return [round(target, 4)] * n


def path_walk(start, pts, steps):
    """start → 各轉折點，每段 steps 根線性插值（回傳 list）。"""
    out, cur = [], float(start)
    if isinstance(steps, int):
        steps = [steps] * len(pts)
    for p, k in zip(pts, steps):
        for i in range(1, k + 1):
            out.append(round(cur + (p - cur) * i / k, 4))
        cur = p
    return out


def zigzag(n_legs=6, amp=6.0, start=100.0, step=8):
    """先上後下的標準鋸齒，給筆/線段用；每段 step 根。"""
    px, cur = [start], start
    for i in range(n_legs):
        cur = cur * (1 + (amp / 100.0 if i % 2 == 0 else -amp / 100.0))
        px += path_walk(px[-1], [cur], step)
    return px


# ---------------------------------------------------------------- A) 結構層
def check_merge(problems, stats):
    # 第 2 根完全被第 1 根包住：向上處理要吃「高高」
    mbs = CL.merge_bars([10.0, 9.8, 12.0], [9.0, 9.2, 11.0])
    stats["merge"] = [(round(m.h, 2), round(m.l, 2)) for m in mbs]
    if len(mbs) != 2:
        problems.append(f"A1 包含處理後應剩 2 根，實得 {len(mbs)}")
    elif not (abs(mbs[0].h - 10.0) < 1e-9 and abs(mbs[0].l - 9.2) < 1e-9):
        problems.append(f"A2 向上包含應取 max(H)/max(L)，實得 {mbs[0].h}/{mbs[0].l}")
    # 向下包含：取 min(H)/min(L)
    mbs2 = CL.merge_bars([12.0, 11.0, 10.0], [10.0, 10.6, 8.5])
    stats["merge_down"] = [(round(m.h, 2), round(m.l, 2)) for m in mbs2]
    if len(mbs2) != 2 or abs(mbs2[-1].l - 8.5) > 1e-9:
        problems.append(f"A3 向下段包含處理異常 {stats['merge_down']}")


def check_bi(problems, stats):
    px = zigzag(n_legs=6, amp=8.0, step=9)
    df = frame(px)
    res = CL.analyze(df, dict(min_bi_len=5))
    stats["bi"] = len(res["bis"])
    if len(res["bis"]) < 4:
        problems.append(f"A4 標準鋸齒只跑出 {len(res['bis'])} 筆")
    # 每筆至少 5 根原始K；端點必須是區間內的實際極值
    for b in res["bis"]:
        if abs(b.r1 - b.r0) + 1 < 5:
            problems.append(f"A5 筆長不足：{b.d0}→{b.d1}（{b.r1-b.r0+1} 根）")
        hi, lo = float(df["High"].iloc[b.r0:b.r1 + 1].max()), float(df["Low"].iloc[b.r0:b.r1 + 1].min())
        if b.dirn == 1 and abs(b.p1 - hi) > 1e-6:
            problems.append(f"A6 向上筆終點 {b.p1} 不是區間高點 {hi}")
        if b.dirn == -1 and abs(b.p1 - lo) > 1e-6:
            problems.append(f"A7 向下筆終點 {b.p1} 不是區間低點 {lo}")
    # 單邊行情：不該有筆
    mono = frame([100.0 * (1.002 ** i) for i in range(120)])
    if CL.analyze(mono, dict(min_bi_len=5))["bis"]:
        problems.append("A8 單邊上漲被切出筆（分型判定失效）")
    # 平盤：微量噪聲會切出很多短筆（纏論本身不看幅度），關鍵是不該出信號
    flat = frame([100.0 + (i % 4) * 0.03 for i in range(260)])
    r = CL.analyze(flat, dict(min_bi_len=5))
    stats["flat"] = {"bi": len(r["bis"]), "zs": len(r["zs_bi"]),
                     "hits": len(CH.scan_symbol("FLAT", flat, {}))}
    if stats["flat"]["hits"]:
        problems.append(f"A9 平盤走出信號 {stats['flat']}")


def wave(n: int = 300) -> pd.DataFrame:
    """雙正弦波：有趨勢、有回抽、有反轉，結構層最難造假的那種 K 線。"""
    px = [100 * (1 + 0.10 * np.sin(2 * np.pi * i / 34) + 0.04 * np.sin(2 * np.pi * i / 13))
          for i in range(n)]
    return frame(px)


def check_seg_center(problems, stats):
    res = CL.analyze(wave(), dict(min_bi_len=5))
    stats["seg"] = {"bis": len(res["bis"]), "segs": len(res["segs"]),
                    "zs": len(res["zs_bi"])}
    if len(res["segs"]) < 2:
        problems.append(f"A10 正弦波只跑出 {len(res['segs'])} 段線段（分類過於保守）")
    if sum(s.n_bi for s in res["segs"]) != len(res["bis"]):
        problems.append("A11 線段沒有完整覆蓋筆（覆蓋率 %d/%d）"
                        % (sum(s.n_bi for s in res["segs"]), len(res["bis"])))
    for name, ok, detail in CL.selftest(res):
        if not ok:
            problems.append(f"A12 結構斷言失敗：{name} {detail}")
    # 中樞：3 段重疊 + 向上突破
    px2 = path_walk(90.0, [99.0, 96.0, 99.5, 96.2, 99.4, 96.1, 99.3], 10)
    res2 = CL.analyze(frame(px2), dict(min_bi_len=4))
    stats["box"] = {"bi": len(res2["bis"]), "zs": [(round(c.zg, 2), round(c.zd, 2)) for c in res2["zs_bi"]]}
    if not res2["zs_bi"]:
        problems.append("A13 三段重疊的箱體沒有識別出中樞")
    else:
        c = res2["zs_bi"][0]
        if not (c.zg > c.zd):
            problems.append(f"A14 中樞 ZG {c.zg} 未高於 ZD {c.zd}")


def seg_obj(r0, r1, dirn, close: pd.Series, dates) -> CL.Seg:
    """手搓一個線段，只用來單獨驗背馳（不依賴筆/線段推導，避免測試互相污染）。"""
    p = close.iloc[r0:r1 + 1]
    return CL.Seg(i0=r0, i1=r1, dirn=dirn, high=float(p.max()), low=float(p.min()),
                  sdt=dates[r0], edt=dates[r1], r0=r0, r1=r1, n_bi=5)


def beichi_frame(leg_c_end: float, leg_c_bars: int) -> pd.DataFrame:
    """前情：緩漲 → A 段急跌 → 反彈 → C 段下跌（參數化 C 段的終點與長度）。"""
    px = list(np.linspace(80.0, 96.0, 50))
    px += list(np.linspace(96.0, 86.0, 40))            # A：10 元 / 40 根
    px += list(np.linspace(86.0, 93.0, 20))            # 反彈
    px += list(np.linspace(93.0, leg_c_end, leg_c_bars))  # C
    return frame(px)


def beichi_case(leg_c_end: float, leg_c_bars: int):
    df = beichi_frame(leg_c_end, leg_c_bars)
    close = df["Close"].astype(float)
    dif, dea, hist = CL.macd(close)
    dates = [d.strftime("%Y-%m-%d") for d in df.index]
    n = len(df)
    segs = [seg_obj(0, 49, 1, close, dates), seg_obj(50, 89, -1, close, dates),
            seg_obj(90, 109, 1, close, dates), seg_obj(110, n - 1, -1, close, dates)]
    return CL.divergence_points(segs, close, dif, hist), df


def check_beichi(problems, stats):
    # 第二段緩跌（8 元 / 50 根 vs 第一段 10 元 / 40 根）→ 三力度全面轉弱
    dp, _ = beichi_case(85.0, 50)
    stats["beichi"] = [{"kind": d["kind"], "agree": d["beichi"]["agree"],
                        "ratio": {k: round(v, 3) for k, v in d["beichi"]["ratio"].items()}}
                       for d in dp]
    if not dp:
        problems.append("A15 緩跌創新低沒有報出線段背馳")
    else:
        d = dp[0]
        if d["kind"] != "buy":
            problems.append(f"A16 向下段背馳應為 buy，實得 {d['kind']}")
        if d["beichi"]["verdict"] != "一致背馳":
            problems.append(f"A17 三口徑應全部轉弱，實得 {d['beichi']}")
    # 反向對照：第二段加速（14 元 / 22 根）→ 斜率口徑必然轉強，不得算「一致背馳」
    dp2, df2 = beichi_case(79.0, 22)
    ag2 = [d["beichi"]["agree"] for d in dp2]
    stats["beichi_neg"] = ag2
    if any(a >= 3 for a in ag2):
        problems.append(f"A18 加速下跌被判成一致背馳 agree={ag2}")
    bad = [h["pattern"] for h in CH.scan_symbol("ACC", df2, {}) if "背馳" in h["pattern"]]
    stats["beichi_neg_hits"] = bad
    if bad:
        problems.append(f"A18b 加速下跌在掃描器層仍出背馳信號 {bad}")
    # 沒有創新低（C 段低點高於 A 段）→ 不該報
    dp3, _ = beichi_case(87.0, 50)
    stats["beichi_no_newlow"] = len(dp3)
    if dp3:
        problems.append("A19 沒創新低仍報背馳")



# ---------------------------------------------------------------- B) 信號層
def box_breakout(deep: bool = False, far: bool = False) -> pd.DataFrame:
    """200 根緩漲 → 40 根箱體 → 向上離開 → 回抽（預設守在 ZG 上方）。"""
    px = [60.0 * (1.0016 ** i) for i in range(200)]
    px += path_walk(px[-1], [100.0], 8)
    # 箱體：96–100 來回 4 趟，做出 ≥3 筆重疊
    px += path_walk(100.0, [96.6, 99.8, 96.8, 99.7, 97.0, 99.6], [6] * 6)
    px += path_walk(99.6, [104.0], 8)                 # 向上離開（穿越 ZG≈99.6）
    px += path_walk(104.0, [97.5 if deep else 101.2], 5)   # 回抽：破位 vs 守在 ZG 上
    tail = 106.0 if far else (98.0 if deep else 101.6)
    px += path_walk(px[-1], [tail], 4)
    return frame(px)


def check_signals(problems, stats):
    strong = dict(max_bars_after_signal=20, third_gap_max_pct=10.0,
                  third_close_max_pct=10.0, rr_min=0.0, div_min_agree=2)
    got = CH.scan_symbol("TB", box_breakout(), strong)
    kinds = [(h["pattern"], h["detail"]["provisional"]) for h in got]
    stats["third_buy"] = kinds
    if not any(k[0].startswith("三買") for k in kinds):
        problems.append(f"B1 標準三買案例未上榜：{kinds}")
    # 回抽跌回中樞內：不是三買
    got2 = CH.scan_symbol("TB2", box_breakout(deep=True), strong)
    stats["third_buy_deep"] = [h["pattern"] for h in got2]
    if any(h["pattern"].startswith("三買") for h in got2):
        problems.append("B2 回抽跌破 ZG 仍被報成三買")
    # 已離中樞太遠（追高）：預設門檻應擋掉
    got3 = CH.scan_symbol("TB3", box_breakout(far=True), dict(max_bars_after_signal=20, rr_min=0.0))
    stats["third_buy_far"] = [h["pattern"] for h in got3]
    if any(h["pattern"].startswith("三買") for h in got3):
        problems.append("B3 現價離 ZG 超過 third_close_max_pct 仍上榜（追高未擋）")
    # 三賣是鏡像：把價格翻過來
    df = box_breakout()
    flip = pd.DataFrame({"Open": 200.0 - df["Open"], "High": 200.0 - df["Low"],
                         "Low": 200.0 - df["High"], "Close": 200.0 - df["Close"],
                         "Volume": df["Volume"]}, index=df.index)
    got4 = CH.scan_symbol("TS", flip, strong)
    stats["third_sell"] = [h["pattern"] for h in got4]
    if not any(h["pattern"].startswith("三賣") for h in got4):
        problems.append(f"B4 鏡像三賣未上榜：{stats['third_sell']}")


def check_hit_contract(problems, stats, hits, symbol=""):
    """每一筆 hit 的欄位與 marks 契約（看板靠這些畫圖）。"""
    allowed_color = set(CH_web_colors())
    for h in hits:
        tag = f"{symbol}{h.get('_id','')} {h.get('pattern')}"
        for k in ("symbol", "scanner", "pattern", "direction", "date", "price", "score",
                  "detail", "marks", "levels", "dedup_key"):
            if k not in h:
                problems.append(f"B5 {tag} 缺欄位 {k}")
        if h["direction"] not in ("做多", "做空"):
            problems.append(f"B6 {tag} 方向 {h['direction']} 不是 做多/做空")
        if not (0 <= float(h["score"]) <= 100):
            problems.append(f"B7 {tag} 分數 {h['score']} 超界")
        if h["scanner"] != "chanlun" or not str(h["dedup_key"]).startswith("cl:"):
            problems.append(f"B8 {tag} scanner/dedup_key 不對")
        det = h["detail"]
        if "params" not in det or "caveat" not in det:
            problems.append(f"B9 {tag} detail 缺 params/caveat（口徑必須可回查）")
        types = {m["type"] for m in h["marks"]}
        if not {"path", "rect", "point"} <= types:
            problems.append(f"B10 {tag} marks 缺圖層 {types}")
        if not any(m.get("role") == "bi" for m in h["marks"]):
            problems.append(f"B11 {tag} 缺筆圖層")
        for m in h["marks"]:
            if m["type"] not in ("hline", "vline", "rect", "path", "point"):
                problems.append(f"B12 {tag} 未知 mark 型別 {m['type']}")
            c = m.get("color")
            if c and c not in allowed_color:
                problems.append(f"B13 {tag} 顏色 {c} 不在前端 COLORS")
            if m["type"] == "path":
                if len(m.get("pts") or []) < 2:
                    problems.append(f"B14 {tag} path 點數不足")
                for pt in m["pts"]:
                    if not isinstance(pt[0], str) or len(pt[0]) != 10:
                        problems.append(f"B15 {tag} path 日期格式 {pt[0]}")
        if det.get("provisional") and "（預備）" not in h["stage"] and "預備" not in h["stage"]:
            problems.append(f"B16 {tag} provisional 未在 stage 標示")
        # B17 線段徽章＝轉折點語義：向上段終點標「賣N」、向下段終點標「買N」
        for m in h["marks"]:
            if m["type"] == "point" and m.get("role") == "seg":
                lab = str(m.get("label") or "")
                if not (lab[:1] in ("買", "賣") and lab[1:].isdigit()):
                    problems.append(f"B17 {tag} 線段徽章 {lab!r} 不是「買N／賣N」")
                else:
                    stats["seg_badge"] = stats.get("seg_badge", 0) + 1
        # B18 歷史預警：空心小三角、shape=buy/sell、日期 10 碼、必須早於今天這筆
        past = [m for m in h["marks"] if m["type"] == "point" and m.get("hollow")]
        stats["past_marks"] = stats.get("past_marks", 0) + len(past)
        for m in past:
            if m.get("shape") not in ("buy", "sell"):
                problems.append(f"B18 {tag} 歷史預警 shape={m.get('shape')}")
            if len(str(m.get("d") or "")) != 10:
                problems.append(f"B19 {tag} 歷史預警日期 {m.get('d')}")
            if str(m.get("d")) >= str(h["date"]):
                problems.append(f"B20 {tag} 歷史預警 {m.get('d')} 不早於信號日 {h['date']}")


def CH_web_colors():
    """前端 COLORS 的鍵（讀 index.html，避免兩邊各寫一份漂移）。"""
    import re
    txt = open(os.path.join(REPO, "web", "index.html"), encoding="utf-8").read()
    m = re.search(r"const COLORS = \{(.*?)\};", txt, re.S)
    return set(re.findall(r"([A-Za-z_]+):\"#", m.group(1))) if m else set()


def check_marks_contract(problems, stats):
    strong = dict(max_bars_after_signal=20, third_gap_max_pct=10.0,
                  third_close_max_pct=10.0, rr_min=0.0, div_min_agree=2)
    hits = CH.scan_symbol("TB", box_breakout(), strong)
    stats["contract_hits"] = len(hits)
    check_hit_contract(problems, stats, hits, "TB")


# ---------------------------------------------------------------- C) 隨機不變式
def check_random(problems, stats):
    rng = np.random.default_rng(20261218)
    n_sym, n_bars = 30, 600
    idx = pd.bdate_range("2024-01-02", periods=n_bars)
    bad, hits_total, symbols_with = 0, 0, 0
    for k in range(n_sym):
        mu = rng.normal(0.0003, 0.0008)
        sig = rng.uniform(0.010, 0.028)
        ret = rng.normal(mu, sig, n_bars)
        c = 50 * np.exp(np.cumsum(ret))
        o = np.concatenate([[c[0]], c[:-1]]) * (1 + rng.normal(0, 0.0015, n_bars))
        h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.004, n_bars)))
        l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.004, n_bars)))
        v = rng.lognormal(13, 0.5, n_bars)
        df = pd.DataFrame({"Open": o, "High": h, "Low": l, "Close": c, "Volume": v}, index=idx)
        res = CL.analyze(df, dict(min_bi_len=4))
        for name, ok, detail in CL.selftest(res):
            if not ok:
                bad += 1
                problems.append(f"C1 seed{k} 結構斷言失敗：{name} {detail}")
                break
        hs = CH.scan_symbol(f"R{k}", df, {})
        hits_total += len(hs)
        symbols_with += 1 if hs else 0
        check_hit_contract(problems, stats, hs, f"R{k}")
        if len(problems) > 20:
            break
    stats["random"] = {"symbols": n_sym, "structure_fail": bad,
                       "hits": hits_total, "symbols_with_hits": symbols_with}
    if symbols_with == 0:
        problems.append("C2 隨機樣本一個信號都沒有（門檻可能過緊或偵測失效）")


# ---------------------------------------------------------------- D) 真資料重放
def check_live(site, problems, stats):
    kdir = os.path.join(site, "data", "klines")
    if not os.path.isdir(kdir):
        stats["live"] = "缺 site 快取，跳過"
        return
    sys.path.insert(0, os.path.join(REPO, "tools"))
    from replay_from_site import load_site_klines  # noqa: E402
    from core import hermes_core as hc  # noqa: E402
    cfg = dict((hc.load_config("config/scan_config.yaml").get("scanners") or {}).get("chanlun") or {})
    kls = load_site_klines(site)
    n = sig = 0
    for sym in sorted(kls):
        df = hc.slice_period(kls[sym]["df"], cfg.get("period", "2y"))
        if len(df) < CH.MIN_BARS:
            continue
        n += 1
        hs = CH.scan_symbol(sym, df, cfg) or []
        sig += len(hs)
        check_hit_contract(problems, stats, hs, sym)
        dates = {hc.date_str(x) for x in df.index}
        for h in hs:
            for m in h["marks"]:
                for key in ("d", "d1", "d2"):
                    v = m.get(key)
                    if v and v not in dates:
                        problems.append(f"{sym}: mark 日期 {v} 不在 K 線內")
    stats["live"] = {"symbols": n, "signals": sig}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--site", default=os.path.join("..", "_scratch", "chanlun_demo", "site"))
    a = ap.parse_args()
    problems: list = []
    stats: dict = {}
    check_merge(problems, stats)
    check_bi(problems, stats)
    check_seg_center(problems, stats)
    check_beichi(problems, stats)
    check_signals(problems, stats)
    check_marks_contract(problems, stats)
    check_random(problems, stats)
    check_live(a.site, problems, stats)
    print("=" * 72)
    for k, v in stats.items():
        print(f"{k:16s} {v}")
    print("=" * 72)
    if problems:
        print(f"[FAIL] {len(problems)} 項：")
        for p in problems[:40]:
            print("  -", p)
        return 1
    print("[PASS] 包含/筆/線段/中樞/背馳 結構可證、三買三賣正反例成立、"
          "marks 與 hit 契約自洽、隨機 30 檔結構零失敗")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
