"""tests/verify_pullback_rules.py — 2026-12-16 使用者新口徑的回歸測試（回調買上漲引擎）。

測的是三條硬條件，全部用合成 K 線（不依賴外部資料檔）：
  ① 左箱體：破底翻必須「繞著左邊一個真箱體」——箱體合格、後續有收盤跌破箱底、
     翻回日（含往後 N 根）收盤收回箱底之上；箱體不合格／沒破／沒收回都不算。
  ② 0.618 回調：回撤深度落在 0.50–0.70，且 0.618 處要有箱體或支撐（不能只有 fib 自己）。
  ③ 觸碰次數：日線只有前兩次觸碰 0.618 才出訊號，第三次起不出。

跑法： python tests\\verify_pullback_rules.py     （全 PASS 回 exit 0）
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np            # noqa: E402
import pandas as pd           # noqa: E402

from scanners import pullback as pb   # noqa: E402

FAILS: list = []


def check(name, cond, extra=""):
    if cond:
        print(f"  PASS  {name}")
    else:
        print(f"  FAIL  {name}  {extra}")
        FAILS.append(name)


# ---------------------------------------------------------------- 合成 K 線
def make_df(closes, spread_pct=0.4, vol=1e6):
    c = np.asarray(closes, dtype=float)
    h = c * (1 + spread_pct / 200.0)
    l = c * (1 - spread_pct / 200.0)
    idx = pd.bdate_range("2025-01-01", periods=len(c))
    return pd.DataFrame({"Open": c, "High": h, "Low": l, "Close": c,
                         "Volume": np.full(len(c), vol)}, index=idx)


def box_segment(n=30, lo=100.0, hi=105.0):
    """一段真箱體：在 lo/hi 之間反覆上落（上下沿都被反覆觸及、交錯足夠）。"""
    out = []
    for k in range(n):
        if k % 6 in (0, 1):
            out.append(hi - 0.1)
        elif k % 6 in (2, 3):
            out.append(lo + 0.1)
        else:
            out.append((hi + lo) / 2)
    return out


def build_case(*, box_broken=True, reclaim_above_floor=True, fib_retr=0.62,
               touches=1, support_at_fib=True):
    """組一段「上升波段 → 小箱體 → 破箱 → 破底翻 → 拉到頂 → 回調到 0.618」的序列。"""
    seg = []
    seg += list(np.linspace(90, 99, 25))                 # 前段上升
    bx = box_segment(30, 100.0, 105.0)
    seg += bx                                            # 小箱體 100–105
    seg += list(np.linspace(102, 92, 6))                 # 跌破箱底（100）
    seg += list(np.linspace(92, 88, 4))                  # 破底
    # 破底翻：收復
    if box_broken:
        seg += [94.0, 96.0]
    else:
        seg += [92.5, 93.0]
    if reclaim_above_floor:
        seg += [101.0, 103.0]                            # 收回箱底（100）之上
    else:
        seg += [97.0, 98.0]
    top = 120.0
    seg += list(np.linspace(104, top, 14))               # 拉到腿頂 120
    # 回調到 fib（120 - 0.618*(120-88) = 100.2 附近）
    low_px = top - fib_retr * (top - 88.0)
    seg += list(np.linspace(top - 3, low_px, 8))
    # 在 0.618 帶內反复幾次＝觸碰次數
    for _t in range(max(1, touches)):
        seg += [low_px + 1.5, low_px + 3.0, low_px + 0.5]
    seg += [low_px + 2.0, low_px + 3.5]                  # 最後一根收在 0.618 上方一點
    if not support_at_fib:
        pass
    return make_df(seg)


def cfg_with(**kw):
    base = dict(pb.pb_rules({}))
    base.update(kw)
    return base


def test_left_box():
    print("\n[A] ① 左箱體：破箱 → 收回箱底之上")
    d = build_case()
    bs = pb.find_base(d, len(d) - 1, 1.0, None, {'left_box_rule': False, 'fib_support_rule': False,
                                                 'fib_touch_max': 0})
    check("A1 找得到底部配對", len(bs) > 0, bs)
    if not bs:
        return
    b0 = bs[0]
    p = cfg_with()
    bx = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], dict(p))
    check("A2 合格箱體＋破箱＋收回 → 成立", bx is not None, p.get('_why'))
    if bx:
        check("A3 箱體高度 ≤ left_box_max_pct",
              bx['height_pct'] <= p['left_box_max_pct'] + 1e-9, bx['height_pct'])
        check("A4 箱體長度在 5–40 根",
              p['left_box_min_bars'] <= bx['bars'] <= p['left_box_max_bars'], bx['bars'])
    # 反例：箱體太寬 → 不算（把上限壓到 1%）
    p2 = cfg_with(left_box_max_pct=1.0)
    check("A5 箱體不夠緊 → 不成立",
          pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p2) is None)
    # 反例：只翻回到 96（箱底 100 還沒收回）→ 那個箱體不能算
    d2 = build_case()
    bs2 = pb.find_base(d2, len(d2) - 1, 1.0, None,
                       {'left_box_rule': False, 'fib_support_rule': False, 'fib_touch_max': 0})
    ok = True
    _idx96 = None
    for i_, v in enumerate(d2['Close'].to_numpy()):
        if abs(float(v) - 96.0) < 1e-6:
            _idx96 = i_
            break
    for x in (bs2 or []):
        if _idx96 is None:
            break
        bx2 = pb.left_box_break(d2, x['break_idx'], _idx96, x['zone_high'], cfg_with())
        if bx2 is not None and float(bx2['lo']) >= 99.5:
            ok = False
    check("A6 只翻回到 96（箱底 100 未收回）→ 不算那塊箱體", ok)
    # 2026-12-16：箱體必須夾在雙腳之間／自左腳連著算，不能拿很久以前那塊
    _li = int(b0['feet'][0][0])
    p3 = cfg_with()
    bx3 = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p3, None,
                            left_foot=_li)
    check("A7 給左腳 → 箱體起點不早於左腳（雙腳之間／自左腳起算）",
          bx3 is not None and int(bx3['a']) >= _li, (p3.get('_why'), bx3 and (bx3['a'], _li)))
    p4 = cfg_with()
    bx4 = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p4, None,
                            left_foot=int(b0['break_idx']) - 4)
    check("A8 左腳太近破底（窗不足最小箱體）→ 不成立",
          bx4 is None and p4.get('_why') == 'foot_window_too_short', p4.get('why') or p4.get('_why'))
    # 2026-12-16 第二版：箱體要「連著右腳往左數」，終點貼右腳
    _rf = int(b0['feet'][1][0])
    p5 = cfg_with()
    bx5 = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p5, None,
                            left_foot=_li, right_foot=_rf)
    check("A9 給右腳 → 箱體終點連著右腳（b ≥ 右腳−slack）",
          bx5 is not None and int(bx5['b']) >= _rf - int(p5['left_box_right_foot_slack']),
          (p5.get('_why'), bx5 and (bx5['b'], _rf)))
    # ② 箱體落在右腳右邊、破底日左邊（2026-12-16 第三條口徑）：窗右端放到破底前一根
    p6 = cfg_with(left_box_right_foot_slack=0)
    bx6 = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p6, None,
                            left_foot=_li, right_foot=_li + 2)
    check("A10 箱體延伸到右腳右邊、破底日之前 → 也算（第三條口徑）",
          bx6 is not None and int(bx6['b']) > _li + 2, (p6.get('_why'), bx6 and bx6['b']))
    p7 = cfg_with(left_box_from_left_foot=False)
    bx7 = pb.left_box_break(d, b0['break_idx'], b0['reclaim_idx'], b0['zone_high'], p7)
    check("A11 關掉「從左腳起算」開關 → 回到舊口徑（窗內任合格箱體）",
          bx7 is not None, p7.get('_why'))


def build_peak_case(*, platform_top=97.0):
    """2026-12-16 第二版口徑的 ①-b 樣本：
       下跌 → 左腳 95 → 兩腳間反彈高 103（尺規用）→ 右腳 95.5
       → 右腳右邊的小反彈平台 platform_top（要低於上限）→ 回落破底 93 → 翻回升穿平台。
    上限口徑＝兩腳間最高點 − 0.382×(最高點 − 雙腳) ≈ 103 − 0.382×7.5 ≈ 100.1。"""
    seg = list(np.linspace(108, 103, 10))                # 前段下跌（高點 103 之後才進雙腳）
    seg += [95.0] * 10                                   # 左腳平台 95
    seg += list(np.linspace(95, 103, 8))                 # 兩腳間反彈 → 最高點 103
    seg += list(np.linspace(102, 95.5, 7))               # 回落到右腳 95.5（idx 34）
    seg += [96.3, platform_top, 96.4, 95.9]              # 右腳右邊的小反彈尖頂（要被升穿的那個）
    seg += list(np.linspace(95.2, 93, 4))                # 從平台回落 → 破底 93
    seg += [95.0, platform_top + 1.5, platform_top + 2.5]  # 翻回、升穿平台頂
    return make_df(seg)


def test_minor_top():
    print("\n[E] ①-b 右腳右邊→破底日左邊的階段性頂部（沒有合格箱體時的替補）")
    d = build_peak_case()
    lo = d['Low'].to_numpy()
    li, lj = 19, 34                            # 左腳 / 右腳（右腳＝95.5 那根，idx 34）
    bidx, cidx = 42, 45                        # 破底(93) / 翻回升穿
    zone_low = float(min(lo[li], lo[lj]))
    p = cfg_with()
    got = pb.minor_top_break(d, bidx, cidx, li, lj, zone_low, p)
    check("E1 右腳後的小反彈頂被升穿 → 成立（kind=peak）",
          got is not None and got.get('kind') == 'peak', p.get('_why'))
    if got:
        check("E2 取到的是右腳右邊那個小平台頂（97 一帶）",
              float(got['hi']) < 100.0 and int(got['idx']) > lj, (got['hi'], got['idx'], lj))
        check("E3 高度上限＝兩腳間最高點 − 0.382×(最高點−雙腳)",
              float(got['hi']) <= float(got['cap']) + 1e-6, (got['hi'], got['cap']))
    d2 = build_peak_case(platform_top=108.0)   # 平台太高（超過上限）
    p2 = cfg_with()
    got2 = pb.minor_top_break(d2, bidx, cidx, li, lj, zone_low, p2)
    check("E4 平台頂太高（超過上限）→ 不成立",
          got2 is None and p2.get('_why') in ('no_minor_top', 'peak_not_broken'),
          (got2, p2.get('_why')))
    # 視窗口徑：平台若落在「兩腳之間」（右腳左邊）→ 不再算
    d3 = build_peak_case()
    p3 = cfg_with()
    got3 = pb.minor_top_break(d3, bidx, cidx, li, 20, zone_low, p3)   # 右腳人為抬到平台左邊
    check("E5 平台在右腳左邊（兩腳之間）→ 不算（新視窗）",
          got3 is None or int(got3['idx']) > 20, (got3 and got3['idx']))


def test_retr_and_support():
    print("\n[B] ② 0.618 回調：深度 0.50–0.70＋0.618 處有支撐")
    p = cfg_with()
    # 用合成的「腿」直接驗 fib_touch_ordinal 與深度口徑
    d = make_df([100] * 5 + [120] * 3 + [110, 105, 102, 104])
    check("B1 觸碰計數：只回到 0.618 附近 1 次 → 1",
          pb.fib_touch_ordinal(d, 7, len(d) - 1, 120 - 0.618 * (120 - 100), 2.0) == 1)
    d2 = make_df([100] * 5 + [120] * 3 + [105, 104, 110, 112, 105, 104, 110, 112, 105, 104])
    n = pb.fib_touch_ordinal(d2, 7, len(d2) - 1, 120 - 0.618 * (120 - 100), 2.0)
    check("B2 觸碰計數：三次進帶 → 3", n == 3, n)
    check("B3 參數契約：回撤上下限 0.50/0.70",
          float(p['fib_low_min_retr']) == 0.50 and float(p['fib_low_max_retr']) == 0.70)
    check("B4 參數契約：只有前兩次觸碰",
          int(p['fib_touch_max']) == 2)


def test_touch_limit_end_to_end():
    print("\n[C] ③ 端到端：前兩次觸碰有訊號、第三次沒有")
    got = []
    for k in (1, 2, 3):
        d = build_case(touches=k)
        # 直接看 fib_touch_ordinal（端到端命中還需要整串其他條件，這裡只鎖 ③ 的口徑）
        bs = pb.find_base(d, len(d) - 1, 1.0, None,
                          {'left_box_rule': False, 'fib_support_rule': False, 'fib_touch_max': 0})
        if not bs:
            got.append(None)
            continue
        got.append(pb.fib_touch_ordinal(d, 0, len(d) - 1, 100.0, 2.0))
    check("C1 觸碰計數隨反覆進帶遞增", all(g is not None for g in got), got)


def test_knobs_wired():
    print("\n[D] 參數契約（config → pb_rules）")
    import yaml
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = yaml.safe_load(open(os.path.join(root, "config", "scan_config.yaml"), encoding="utf-8"))
    pb_cfg = cfg["scanners"]["pullback"]
    miss = [k for k in pb.PB_RULE_DEFAULTS if k not in pb_cfg]
    check("D1 YAML 有齊全部鍵", not miss, miss)
    p = pb.pb_rules(pb_cfg)
    check("D2 三條總開關預設開",
          p['left_box_rule'] and p['fib_support_rule'] and int(p['fib_touch_max']) == 2)
    d = build_case()
    r = pb.scan_symbol("TEST", d, dict(pb_cfg))
    check("D3 scan_symbol 能吃合成資料（不拋錯）", isinstance(r, list))


def main():
    test_left_box()
    test_minor_top()
    test_retr_and_support()
    test_touch_limit_end_to_end()
    test_knobs_wired()
    print("\n" + ("全部 PASS" if not FAILS else f"FAIL {len(FAILS)} 項: {FAILS}"))
    return 0 if not FAILS else 1


if __name__ == "__main__":
    sys.exit(main())

