"""core/chan_levels.py — 纏論中樞的「中軸」當成籌碼密集區／支撐水平（2026-12-18 使用者）。

想法（使用者原話）：黃色中樞框的中軸，很適合當籌碼密集區與支撐，可以進回調
買賣引擎做共振。所以這裡只做一件事：把 2 年 K 線跑一次纏論，把**夠密、夠新**
的中樞整理成 {mid, zg, zd, sdt, edt, level, units, width_pct}，交給掃描器決定
「哪一條中軸離回踩位最近、算不算共振」。

刻意保持無狀態、不依賴 scanner：chanlun.py（引擎）與 pullback.py（共振）共用
同一份結果口徑，改參數只改 chan_lib，不會出現兩套數字。
"""
from __future__ import annotations

from core import chan_lib

# 預設值＝config/scanners/<引擎>/chan_mid 的預設（掃描器可覆寫）
DEFAULTS = {
    "min_units": 3,        # 中樞至少 3 個單元（＝9 段）才算「密集區」
    "max_width_pct": 35.0,  # 中樞寬度（ZG−ZD）/中軸 太大＝趨勢段不是密集區
    "max_age_bars": 250,   # 中樞在最後 N 根內結束才算現役（2 年窗口約半年）
    "lookback_bars": 0,    # 0＝用整段 K 線（與「纏論指標」圖層同一個窗口，框才會重合）
    "max_out": 4,          # 最多留幾個中樞（＝纏論指標層 max_center_marks，畫面上同一批框）
    # 2026-12-18 使用者：黃框「下沿」才是支撐位（中軸只是半程）。所以共振取框的下沿：
    #   level="zd"  → 工作幀的下沿（做多＝ZD、做空鏡像＝−ZG，也就是原上沿，語意正確）
    #   level="mid" → 退回中軸（舊口徑）
    #   level="zg"  → 工作幀的上沿
    "level": "zd",
    "touch_tol_atr": 0.5,  # 水平可以高於現價多少（×ATR）仍算「貼著下沿插破」，超過＝已跌穿
}


def _params(params: dict | None) -> dict:
    p = dict(DEFAULTS)
    for k, v in (params or {}).items():
        if k in p and v is not None:
            p[k] = v
    return p


def _analyze_params() -> dict:
    """跟「纏論指標」圖層（tools/build_chan_marks.py）吃同一組 production 參數。

    2026-12-18 修：這裡原本傳 `{}`，chan_lib 會退回自己的預設（min_bi_len=6…），
    跟 chanlun.py 的 P_DEFAULT（min_bi_len=4…）不是同一套筆/線段，於是指標層畫出
    來的中樞跟回調引擎的黃框對不上（使用者回報「中軸跟黃框不同位置」）。
    現在兩邊共用 CL._p({})，同一個窗口 → 同一個中樞物件。
    """
    try:
        from scanners import chanlun as _CL
        return _CL._p({})
    except Exception:
        return {}


def centers(df, params: dict | None = None) -> list[dict]:
    """回傳最近的中樞（由舊到新）。價格全部為「傳入 df 的口徑」。

    單檔出錯一律回空 list：callers 都是加分/畫圖用途，不能拖垮掃描。
    """
    p = _params(params)
    try:
        sub = df if not int(p["lookback_bars"]) else df.tail(int(p["lookback_bars"]))
        sub = sub.reset_index(drop=True)
        if len(sub) < 60:
            return []
        res = chan_lib.analyze(sub, _analyze_params())
    except Exception:
        return []
    dates = [str(x)[:10] for x in res.get("dates") or []]
    pos = {d: i for i, d in enumerate(dates)}
    n = len(dates)
    raw: list[dict] = []
    for c in res.get("zs_bi") or []:
        try:
            zd, zg = float(c.zd), float(c.zg)
            mid = (zd + zg) / 2.0
            if mid <= 0 or zg <= zd:
                continue
            width = (zg - zd) / mid * 100.0
            sdt, edt = str(c.sdt)[:10], str(c.edt)[:10]
            i1, i2 = pos.get(sdt), pos.get(edt)
            if i1 is None or i2 is None:
                continue
            raw.append({"mid": mid, "zg": zg, "zd": zd, "sdt": sdt, "edt": edt,
                        "i1": i1, "i2": i2, "level": int(getattr(c, "level", 0) or 0),
                        "units": int(c.n_unit), "width_pct": round(width, 2),
                        "age_bars": int(n - 1 - i2)})
        except Exception:
            continue
    raw.sort(key=lambda x: x["i2"])
    # 先跟「纏論指標」層取同一批框（最近 max_out 個，預設 4＝指標層 max_center_marks），
    # 再做「密集區」過濾。順序很重要：先過濾再截斷的話，可能留下一個指標層根本沒畫的
    # 第 5 個中樞，使用者又會看到「黃框跟指標層的框對不上」。
    window = raw[-int(p["max_out"]):]
    out: list[dict] = []
    for c in window:
        if c["width_pct"] > float(p["max_width_pct"]):
            continue
        if c["units"] < int(p["min_units"]):
            continue
        if c["age_bars"] > int(p["max_age_bars"]):
            continue
        out.append(c)
    return out


def for_frame(centers_: list[dict], flip: bool = False) -> list[dict]:
    """把真實口徑的中樞換成「工作幀」口徑。

    做空是上下翻轉後在鏡像幀上判定的（pullback 的既有做法）：價格全部取負，
    所以 ZG/ZD 對調、中軸取負。日期不動。
    """
    if not flip:
        return list(centers_ or [])
    out = []
    for c in centers_ or []:
        out.append({**c, "mid": -float(c["mid"]),
                    "zg": -float(c["zd"]),      # 翻轉後「上沿」＝原本下沿取負
                    "zd": -float(c["zg"])})
    return out


def pick_support(centers_: list[dict], px: float, atr: float,
                 params: dict | None = None) -> dict | None:
    """挑「這一段回踩的中樞水平」：預設用框的**下沿**（level="zd"）。

    * 水平線 = 工作幀的中樞下沿（做多是 ZD；做空在鏡像幀上就是原 ZG，語意對稱）
    * 水平可以略高於現價（≤ touch_tol_atr×ATR）→ 容許「貼著下沿插破一下」的經典回踩
    * 水平不能在現價上方太遠（那是壓力，不是支撐）
    * |px − 水平| ≤ max_below_atr × ATR（太遠的水平跟這次回踩無關）
    * px 必須 ≥ 中樞下沿 − 0.5×ATR（跌穿整個中樞＝該密集區已失效）
    多個合格時取**離現價最近**的那條（回踩實際貼到的那條線；同距離取較高者）。
    """
    p = _params(params)
    max_atr = float(p.get("max_below_atr", 10.0))
    tol = float(p.get("touch_tol_atr", 0.5))
    kind = str(p.get("level") or "zd").lower()
    if kind not in ("zd", "mid", "zg"):
        kind = "zd"
    best = None            # (排序鍵, 水平價, centers)
    for c in centers_ or []:
        lv = float(c[kind])
        d = lv - px
        if d > tol * atr:                # 水平在現價上方太多 → 已跌穿，不當支撐
            continue
        if -d > max_atr * atr:           # 水平在現價下方太遠 → 與這次回踩無關
            continue
        if px < float(c["zd"]) - 0.5 * atr:
            continue
        key = (abs(d), -lv)              # 最近者優先；同距離取較高（較貼近現價的上一層）
        if best is None or key < best[0]:
            best = (key, lv, c)
    if best is None:
        return None
    out = dict(best[2])
    out["p"] = float(best[1])
    out["kind"] = kind
    return out
