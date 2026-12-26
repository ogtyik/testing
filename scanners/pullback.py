"""pullback — 破底翻回踩／回抽偵測器（US-pullback-scanner 的 retest_scan.py 忠實移植）。

契約見 docs/CONTRACT.md §3/§4：
  SCANNER / DEFAULT_PERIOD / MIN_BARS / scan_symbol(symbol, df, cfg) -> list[Hit] /
  get_list_filters() -> dict

移植規則：
  * `_eval_base` 的判定 + 打分 + 全部欄位（88 鍵）**逐行照抄**原 retest_scan.py，
    全部常數（含 R1..R10 風險旗標、獵人欄、雙均線欄、S200_* 開關）原值不動。
  * 做多與做空鏡像（mirror_bars / _unmirror_row / MIRROR_* 表）都保留，
    開關 = cfg.get("short_mirror", True)（原倉是環境變數 HERMES_SCAN_SHORT_MIRROR）。
  * 只改了三類地方：import 來源（base/shelf/line → scanners/_pullback_lib，
    只留判定路徑實際用到的函數）、df 介面（呼叫端給 DatetimeIndex OHLCV，
    本模組內部補出原碼依賴的 `Date` 欄並做 dropna/reset_index）、新增 marks/levels 輸出。
  * 砍掉原檔不在 CI 判定路徑上的函數：scan_retest_history / _raw_row_of /
    scan_shelf_dataset / watch_long / watch_dataset / write_watch_csv /
    find_base_v2 / base_pct_diff / box_before_break / prior_up_leg /
    find_base_all / find_base_first / write_diag_csv / render_shelf_chart /
    以及 run_scan.sh 的管线重導出段（download_bars / parse_nasdaq_listed / ...
    frame_health / gate_frames 等，抓數與門禁已由 core/hermes_core 分擔；
    單股門禁在 scan_symbol 內做）。
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

from core.numutil import slope1d

from . import _pullback_lib as lib
from .fake_breakout import (RULES_LEGACY, atr_series, feet_params, feet_pair_ok,
                            neck_already_broken, neck_any_broken, neck_depth_ok,
                            neckline_candidates, neck_prev_tol, neck_vs_prev_structure_ok,
                            prev_structure_level,
                            neckline_level, prior_level_touch_count,
                            resolve_rules, signal_on_open_side)

SCANNER = "pullback"
DEFAULT_PERIOD = "24mo"
# drop_zero_flat_bars + 去 NaN 之後再計（= 原 base.MIN_VALID_BARS_STAGE2）
MIN_BARS = lib.MIN_VALID_BARS_STAGE2

# ---- 結構參數（沿用原程序口徑）----
LOOKBACK = 170
PAIR_MAX_PCT = 0.045        # 原程序 3%，放寬到 4.5%（MRNA 多底價差較大）
# 左腳（2026-11-07 改）：用 ATR 水平帶 + 價差上限，並優先取**最早**能成立的那個
LEFT_TOL_ATR = 2.0          # 左腳價與右腳價之差 <= N×ATR 即算同一水平帶
LEFT_MAX_PCT = 0.08         # 價差上限（網格實測 8% 最好：左腳±5根 2/7、圈 12）
LEFT_MAX_GAP_BARS = 0       # 0 = 不設上限（靠「兩腳間無更低點」防錯配）
# 上升支撐線（長期相對低點連線，觸點越多越準）
ASC_TL_LOOKBACK = 300       # 連線窗口（要覆蓋跨年度的相對低點）
ASC_TL_PIVOT_NBR = 15       # 相對低點判定：±N 根內的最低
ASC_TL_MIN_TOUCHES = 3      # 至少 N 個觸點，且須分布在 >=3 個不同月份
ASC_TL_NEAR_ATR = 4.0       # 線離現價不超過 N×ATR（否則不是"今天在踩的那條"）
# 籌碼密集箱體（2026-11-07 修口徑）
CHIP_FROM_ABOVE_ATR = 1.2   # 命中前須曾在該水平上方 N×ATR（回落觸及，不是"本來就在箱體內"）
CHIP_LOOKBACK = 40          # 判斷"曾在上方"的回看根數
TRIGGER_MAX_AGE = 0         # 見頂後到水平的根數上限；0 = 不限制（用戶 2026-11-08）
# 回調段全是陰線時怎麼處理：'penalty' / 'neutral' / 'bonus'
ALL_BEAR_MODE = 'neutral'   # 用戶 2026-11-08 定案：全陰線只記錄，不加分不扣分、不吃風險標記
SUPPORT_BROKEN_ATR = 0.8    # 今天收盤跌破該支撐水平超過 N×ATR → 支撐已破，不算回踩
HIT_MAX_DIST_ATR = 2.6      # 到位判定上限
MAX_DROP_FROM_TOP = 0.25    # 圈掃描：0.15 會砍掉 3 個圈，0.25 起與不設限等價
FLIP_HOLD_ATR = 0.2         # 今天收盤須在「翻回位/底區高沿」下方不超過 N×ATR
NFLAG_MAX = 1               # 質量預篩：計入的 5 條標記最多中 1 條
SPEED_WINDOW = 45           # 算上漲段/回調段斜率時各取末 N 根
BREAK_MIN_PCT = 0.005       # 原程序：破底至少 0.5%
BREAK_MAX_PCT = 0.10        # 原程序 8%，放寬到 10%
RECLAIM_BARS = 60           # 破底後多少根內必須翻回
RECENT_BOTTOM_BARS = 100    # 雙底的右腳距今不得超過 N 根
TOP_WINDOW = 5
TOP_MIN_DROP_ATR = 0.4      # 見頂後至少回落 N 個 ATR
# ---- 觸發參數（區域 + overshoot）----
RECENT_TRIGGER = 8          # （保留常量；2026-11-08 起判定不再用它）
ZONE_ATR = 1.6              # 區域半寬（ATR 倍數）
MAX_BASE_CANDIDATES = 10    # hit-first 最多試多少個達標結構（控時）
NEAR_ZONE_ATR = 2.6         # 「很接近也提醒」：放寬檔
FIB = 0.618
FOOT_NEIGHBOR_BACK = 8      # 腳候選鄰域：往回看幾根
FOOT_NEIGHBOR_FWD = 3       # 腳候選鄰域：往前看幾根

# ---- 獵人口徑（2026-11-17 融入 hunter-trading-system 技能；只加描述與測量欄）----
HUNT_DEPTH_GOOD_LO = 0.618    # 好回踩帶下沿
HUNT_DEPTH_TREND_MAX = 0.70   # 趨勢回踩上限
HUNT_DEPTH_TOL = 0.73         # 容忍帶
HUNT_DEPTH_FLAT_MAX = 1.00    # 橫行狀態可去 1.00（僅作參考）
PB_DEPTH_BONUS = 6.0          # 回踩夠深 pb_depth >= 0.618 → 進分（0.0 = 關掉）
LEG_MIN_ATR = 2.0             # 「腿高」硬門檻：leg 高度 ÷ ATR < N → 判定不成立
# 入榜下限（不在判定層，由 combine 讀 get_list_filters() 套用）
LIST_SCORE_MIN = 80.0
LIST_CONF_MIN = 2
# 長天期均線窗口（港版＝250 日線；美股版 200）。欄名 s200_* / sma200_* 沿用 combine 契約不改。
MA_LONG = int(os.environ.get("HERMES_MA_LONG", "250"))

# 做空 ∧ 250 天線加分（2026-11-18 用戶提的规则；**開關預設 0 = 關**）
S200_SHORT_BELOW_BONUS = 0.0
S200_NEAR_ATR = 1.0
S200_SHORT_NEAR_BONUS = 0.0
# 做空 ∧「第 N 次回抽接近 200 天線」
S200_TOUCH_NEAR_ATR = 1.0
S200_TOUCH_GAP_BARS = 20
S200_TOUCH_PENALTY_FROM = 3   # （已停用，保留給開關）
S200_TOUCH_PENALTY = 0.0      # 改用**硬剔除**（見 S200_TOUCH_LIST_MAX）→ 扣分關掉
S200_TOUCH_LIST_MAX = 2       # 第 N 次 > N → 不進榜

# 禁區（2026-11-17 晚：**全相對**口徑，尺寸基準 = 停位段自身陰陽燭的中位實體/中位振幅）
FZ_AREA_MIN = 3
FZ_AREA_MAX = 12
FZ_FLAT_SPAN = 4.0
FZ_SMALL_BODY = 2.0
FZ_BIG_BODY = 2.0
FZ_BIG_RANGE = 1.5
FZ_FOLLOW = 2.0
FZ_FOLLOW_BARS = 10
FZ_TOL_AREA = 0.5
FZ_LIFE_BARS = 60
FZ_LOOKBACK = 120
# 前置假突破（2B）
B2B_LOOK = 120
B2B_PIERCE_ATR = 0.25
B2B_PRE_LOOK = 20
# 打錢目標
HUNT_TARGET_MIN_ATR = 0.5

# ---- 底部時長 / 位置 / 組合加分（2026-11-11：加進分數，**不進共振**）----
POS_REF_BARS = 250            # 位置參考窗口：觸發日往前 N 根 bar（含當日）的高低區間
POS_REF_MIN_BARS = 120        # 參考窗口不足 N 根 → 位置不可信，不加不扣
SPAN_TIER_BARS = (22, 37, 57, 88)
SPAN_TIER_PTS = (3.0, 6.0, 9.0, 12.0)
POS_TIER_PTS = ((0.105, 6.0), (0.217, 5.0), (0.412, 4.0), (0.65, 1.0))
POS_HIGH_PTS = -4.0
COMBO_SPAN_BARS = 88
COMBO_POS_LOW = 0.35
COMBO_LOW_PTS = 8.0
COMBO_POS_MID = 0.65
COMBO_MID_PTS = 3.0

# ---- too_deep（「跌破太多」硬閘門）----
FLAT_LOOKBACK = 40           # 橫向區 = 破底前 N 根的高低範圍
FLAT_DEEP_RATIO = 0.70       # 破底後跌超過 區高×此比例 → 作廢
DEEP_RECLAIM_BARS = 3        # 最低點後 N 根內站回則不算作廢
FLAT_MIN_BARS = 20           # 樣本不足 N 根就不判橫向區

# ---- 箱體幾何參數（2026-11-30：只影響畫出来的 marks，不改命中判定/分數；
#      cfg（scan_config.yaml 的 scanners.pullback 段）可用
#      box_max_bars / box_min_width_pct 覆蓋）----
BOX_MAX_BARS = 60            # 單個箱體日數上限；兩腳跨度超標 → 拆前箱/後箱各自計上限
BOX_MIN_WIDTH_PCT = 0.005    # 包絡帶寬 <0.5% → 不画長方形，改画 hline 窄帶對
# ↑ 2026-12-01：以兩腳跨度推導的箱體（雙底區/雙頂區 前箱+後箱）在 production 已停用，
#   改成只標 左腳/右腳（或 左頂/右頂）兩個 point + 連接兩腳的 feet_line/tops_line；
#   舊画法只在 cfg['legacy']=True 的原倉對照路徑保留（box_max_bars 僅該路徑使用）。
# ---- 兩腳配對 / 形態失效參數（2026-12-01；與 fake_breakout / head_shoulder 共用語意，
#      參數與判據實作在 scanners/fake_breakout.py）：
#      feet_max_level_diff_pct（預設 3.0 = 3%）、feet_min_bars（15）、feet_max_bars（80）、
#      break_invalid_pct（2.0 = 2%）、break_invalid_streak（2 根）----


def get_list_filters():
    """榜單準入門檻（原 get_list_filters() 的三個值，改 dict 供 combine.py 套用）。"""
    return {"score_min": float(LIST_SCORE_MIN),
            "conf_min": int(LIST_CONF_MIN),
            "s200_touch_list_max": int(S200_TOUCH_LIST_MAX)}


def _roundv(x, nd=2):
    """安全四捨五入：None / 非有限值（含 0.0）一律按原值處理，不用 `x or nan` 那種假值寫法。"""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return round(v, nd) if np.isfinite(v) else None


def base_span_pos(d: pd.DataFrame, feet, i_touch: int,
                  ref_bars: int = POS_REF_BARS, min_ref: int = POS_REF_MIN_BARS):
    """雙底「橫向時長」與「在參考區間裡的位置」。
    返回 (span_bars, pos_in_range 或 None, n_ref_bars)。"""
    li, lj = int(feet[0][0]), int(feet[1][0])
    span = lj - li
    k = int(i_touch)
    lo0 = max(0, k - int(ref_bars))
    n_ref = k - lo0 + 1
    if lj < li or n_ref < int(min_ref):
        return span, None, n_ref
    ref_hi = float(np.nanmax(d['High'].iloc[lo0:k + 1].to_numpy()))
    ref_lo = float(np.nanmin(d['Low'].iloc[lo0:k + 1].to_numpy()))
    base_low = float(np.nanmin(d['Low'].iloc[li:lj + 1].to_numpy()))
    if not (np.isfinite(ref_hi) and np.isfinite(ref_lo) and np.isfinite(base_low)) or ref_hi <= ref_lo:
        return span, None, n_ref
    return span, (base_low - ref_lo) / (ref_hi - ref_lo), n_ref


def span_bump(span_bars) -> float:
    """雙底橫向時長加分：橫得越久給分越多。"""
    try:
        s = float(span_bars)
    except (TypeError, ValueError):
        return 0.0
    if not np.isfinite(s):
        return 0.0
    pts = 0.0
    for th, p in zip(SPAN_TIER_BARS, SPAN_TIER_PTS):
        if s >= th:
            pts = p
    return pts


def pos_bump(pos) -> float:
    """雙底位置加分：離區間低點越近給越多，貼區間高點扣分；位置算不出來 → 不加不扣。"""
    try:
        p = float(pos)
    except (TypeError, ValueError):
        return 0.0
    if not np.isfinite(p):
        return 0.0
    for th, pts in POS_TIER_PTS:
        if p <= th:
            return pts
    return POS_HIGH_PTS


def combo_bump(span_bars, pos) -> float:
    """組合加分：橫得久 ∧ 位置低 → 額外加。"""
    try:
        s, p = float(span_bars), float(pos)
    except (TypeError, ValueError):
        return 0.0
    if not (np.isfinite(s) and np.isfinite(p)) or s < COMBO_SPAN_BARS:
        return 0.0
    if p <= COMBO_POS_LOW:
        return COMBO_LOW_PTS
    if p <= COMBO_POS_MID:
        return COMBO_MID_PTS
    return 0.0


def pivot_lows(d: pd.DataFrame, i: int, lookback: int = LOOKBACK):
    """不截斷的擺動低點（絕對索引）。"""
    lo_start = max(0, i - lookback)
    sub = d.iloc[lo_start:i + 1].reset_index(drop=True)
    _s, idxs = lib.find_pivots_uncapped(sub, 'low', len(sub), lib.SWING_WINDOW)
    return [int(j) + lo_start for j in idxs]


def pivot_highs(d: pd.DataFrame, a: int, b: int):
    """[a, b] 內的擺動高點（絕對索引）。"""
    a, b = int(max(0, a)), int(b)
    if b <= a:
        return []
    sub = d.iloc[a:b + 1].reset_index(drop=True)
    _s, idxs = lib.find_pivots_uncapped(sub, 'high', len(sub), lib.SWING_WINDOW)
    return [int(j) + a for j in idxs]


# =====================================================================================
# 2026-12-16 使用者新口徑（回調買上漲的三條硬條件）
#   ① 破底翻「翻回來」的那一刻，收盤必須同時**打破左邊的一個小箱體**（overhead box）；
#      箱體用 2026-12-16 定案的雙頂 ④ 中間箱體同一套標準：20–60 根、高度 ≤8%、
#      兩條邊＝第 k 高的高點／第 k 低的低點（影線尖頂不算邊）、影線容許、漂移、
#      上下沿各被觸及 k 次且交錯 ≥ alt 次、形狀准縮窄不准擴張。
#   ② 打破之後回調到 0.618 時，左邊要有箱體或支撐（不能只有 fib 線自己）。
#   ③ 日線級別只有**前兩次**觸碰 0.618 才出訊號，第三次及之後不再出（回調賣鏡像同理）。
# legacy（tests/verify_pullback.py 逐欄對照原倉）一律不套。
# =====================================================================================
PB_RULE_DEFAULTS = {
    'left_box_rule': True,          # ① 總開關
    'left_box_lookback': 120,       # 箱體搜尋窗上限：破底日前 N 根（還要再受左腳位置限制）
    'left_box_from_left_foot': True,  # 2026-12-16：窗起點不得早於左腳（＝箱體必須落在雙腳之間／自左腳連著算）
    'left_box_right_foot_slack': 1,   # 箱體終點要「連著右腳」：b ≥ 右腳 − 此值（0＝右腳那根就當箱體結尾）
    'minor_top_max_retr': 0.382,      # ①-b 階段性頂高度上限＝兩腳間最高點 − 0.382×(最高點−雙腳)；越高越嚴
    'left_box_min_bars': 5,         # 「小箱體」：5–40 根（破底前那塊平台）
    'left_box_max_bars': 40,
    'left_box_max_pct': 6.0,        # 箱體高度上限（%）
    'left_box_touches_each': 2,     # 上沿、下沿各自至少被觸及幾根
    'left_box_min_alt': 3,          # 上→下→上→下 的交錯次數（擋單邊趨勢切面）
    'left_box_touch_tol_pct': 0.4,  # 「觸及」容差
    'left_box_wick_tol_pct': 1.5,   # 影線容許：真正極值不得超出箱邊這麼多
    'left_box_max_drift': 0.55,     # |末收盤-首收盤|/(hi-lo)
    'left_box_expand_tol_pct': 10.0,  # 形狀：右段高度 ≤ 左段 ×(1+此值)
    'left_box_max_taper': 0.40,       # 形狀：|左-右|/左 上限
    'left_box_break_min_pct': 0.3,  # 破箱/收回的容差（%）
    'left_box_break_window': 3,     # 「同時」的容許：收復日往後 N 根內收回箱體都算
    'left_box_break_ref': 'bottom',  # bottom＝收回箱底之上 / mid＝中軸 / top＝穿箱頂
    'left_box_end_gap': 6,          # 破箱離箱體結尾最多幾根——箱體必須是「緊接著被跌破的那塊平台」
                                    #   （2026-12-16 第二版：40→6。EGP 箱體 09-15 結束、破底 10-07 隔 15 根，
                                    #    中間還衝到 203，那塊箱體不是被跌破的那塊 → 不算）
    'left_box_hold_feet': True,     # 箱體價格帶必須壓在雙腳水準上（＝「箱體在雙腳內」，破了才有意義）
    'feet_max_slope_pct_per_bar': 0.25,  # 雙底線斜率上限（%/根）：兩腳高低差 ÷ 間隔根數，太斜＝不是水平雙底
    'minor_top_max_gap': 15,        # ①-b 階段頂離破底最多幾根（小反彈要貼著破底，不能是很久以前的反彈）
                                    #     搜尋窗＝(右腳, 破底日)：右腳右邊、破底日左邊的階段頂
    'left_box_overhead': False,     # true＝箱底須在收復位之上（更嚴，實測幾乎無命中）
    # ①-② 貼右腳小平台（2026-12-16 第三條口徑）：箱體可在右腳右邊、破底日左邊。
    #   這種平台只有 3–8 根（MOH 5 根、VEEV 8 根、PANW 7 根），在「交替次數 ≥3」下排不進去，
    #   所以另開純結構口徑（flat_boxes）：全燭落在區間、容許縮窄、不容許擴大、左右高度差受限；
    #   箱頂箱底取第 2 高／第 2 低。
    'right_box_flat_enable': True,
    'right_box_min_bars': 3,
    'right_box_max_bars': 20,
    'right_box_max_pct': 7.0,       # 波幅上限（%）：PANW 那塊 6.3%
    'right_box_expand_tol': 0.10,   # 右端帶高最多比左端高 10%
    'right_box_max_taper': 0.60,    # 左右兩端帶高差上限
    'right_box_max_above_feet_pct': 6.0,  # 箱底最多高過雙腳幾 %
    'right_box_break_use_low': True,      # 破箱可用影線（VEEV 12-04 長下影穿箱底、當根收回）
    'right_box_back_bars': 10,      # 平台起點可往左吃到右腳前 N 根（PANW 右腳 11-16 貼著破底 11-17）
    # 做空鏡像（2026-12-16）：翻轉幀的「破箱→收回」窗口要比做多寬一點
    # （假突破頂部之後往往要 4–6 根才收回平台，做多 3 根就夠）。
    'short_box_window': 6,
    # 2026-12-16：拒絕「趨勢腿的切片」——MTCH 10-06..10-13、RLAY 11-20..11-27 都是
    # 連續上漲段裡走平幾天的段落，被硬裁成箱體。判據見 _trend_slice()。
    #   前綴 trend_slice_* 是刻意的：不與 box_tighten 的 box_max_slope_ratio 共用同一個鍵。
    'trend_slice_max_slope_ratio': 0.40,     # 箱內斜率 / 進箱腿斜率 之上限
    'trend_slice_max_dir_consistency': 0.75, # 箱內收盤同向比例之上限
    'trend_slice_leg_lookback': 20,          # 量「進箱腿」斜率時往左看幾根
    'fib_support_rule': True,       # ② 總開關
    'fib_support_tol_pct': 2.5,     # 箱體/支撐水平與 0.618 的距離上限（%）
    'fib_low_min_retr': 0.50,       # 回撤深度下限（0.50 = 半回撤）
    'fib_low_max_retr': 0.70,       # 上限（0.70 以下才算回調，跌破就不做）
    'fib_low_min_retr_confluence': 0.45,  # 0.45–0.50 之間：0.5 回撤若同時有前高/箱體共振，也算
    'fib_touch_max': 2,             # ③ 只前 N 次觸碰 0.618 出訊號（0＝關掉）
    'fib_touch_band_pct': 2.0,      # 「觸碰」判定帶：Low ≤ 0.618×(1+此值)
}


def pb_rules(cfg) -> dict:
    """把 cfg 上與本輪三條硬條件有關的鍵疊到預設值上。"""
    out = dict(PB_RULE_DEFAULTS)
    for k, v in (cfg or {}).items():
        if k in out and v is not None:
            out[k] = v
    return out


PB_DIAG: list = []          # 診斷用（cfg['diag']=true 時記錄每條閘門的落榜原因）


def _pb_diag(on, sym, why, **kw):
    if on:
        PB_DIAG.append((sym, why, kw))


def _pb_taper_ok(segH, segL, length: int, expand_tol: float, max_taper: float) -> bool:
    """箱體形狀（同 head_shoulder._dt_band_taper_ok）：准縮窄、不准擴張。"""
    k = max(3, length // 4)
    if length < 2 * k:
        k = max(2, length // 2)
    if k < 2 or length < 4:
        return True
    lh = float(np.max(segH[:k]) - np.min(segL[:k]))
    rh = float(np.max(segH[-k:]) - np.min(segL[-k:]))
    if lh <= 0:
        return False
    if rh > lh * (1.0 + expand_tol):
        return False
    if abs(lh - rh) / lh > max_taper:
        return False
    return True


def _trend_slice(C, a: int, b: int, hi: float, lo: float, p: dict) -> bool:
    """這塊「箱體」是不是**一條趨勢腿裡被硬裁出來的一小段**（2026-12-16 使用者口徑）。

    MTCH 2026-10-06..10-13、RLAY 2026-11-20..11-27 都屬這一類：價格正連續上漲，
    中間有幾天走平一點，就被當成「箱體」畫出來（使用者：那只是連續上漲段的一小段）。
    真平台的特徵是「箱內斜率遠小於進箱前那條腿的斜率」，且箱內漲跌方向雜亂；
    趨勢腿的切片則是「斜率與那條腿同級、收盤方向高度一致」。

    兩條判據（任一命中 → 不是箱體）：
      1) |箱內斜率| / |進箱腿斜率| > box_max_slope_ratio（預設 0.40）；
      2) 箱內收盤「同向」比例 > box_max_dir_consistency（預設 0.75）。
    鏡像幀（負價）也直接適用：斜率同時取絕對值、方向一致性與正負無關。
    """
    n = b - a + 1
    if n < 3:
        return False                       # 2 根以內算不出斜率（left_box_min_bars 最小是 3）
    seg = np.asarray(C[a:b + 1], dtype=float)
    if not np.all(np.isfinite(seg)):
        return False
    hgt = float(hi) - float(lo)
    if hgt <= 0:
        return True
    # 2026-12-19：np.polyfit 是 pullback 的最大熱點（被呼叫上萬次）；slope1d 是等距 x 的
    # 最小二乘斜率，與 polyfit(x,y,1)[0] 數值等價，但省掉 polyfit 的 SVD/矩陣装配。
    box_slope = float(slope1d(seg))
    # ② 方向一致性：收盤價同向推進的占比
    d = np.diff(seg)
    d = d[d != 0]
    if d.size >= 2:
        cons = max(float((d > 0).mean()), float((d < 0).mean()))
        if cons > float(p.get('trend_slice_max_dir_consistency', 0.75)):
            return True
    # ① 與進箱腿的斜率比
    look = int(p.get('trend_slice_leg_lookback', 20))
    a0 = max(0, a - look)
    if a - a0 >= 4:
        leg = np.asarray(C[a0:a + 1], dtype=float)
        if np.all(np.isfinite(leg)):
            leg_slope = float(slope1d(leg))
            if abs(leg_slope) > 1e-12:
                if abs(box_slope) / abs(leg_slope) > float(p.get('trend_slice_max_slope_ratio', 0.40)):
                    return True
    return False


def plateau_boxes(H, L, C, a_lo: int, b_hi: int, p: dict, cap: int = 24) -> list:
    """在 [a_lo, b_hi] 內枚舉合格「橫盤箱體」（雙頂 ④ 中間箱體的同口徑）。

    回傳 list（按 長度→交錯次數 由大到小），每項
    {'a','b','bars','hi','lo','height_pct','touches_alt'}。
    """
    mn = int(p['left_box_min_bars'])
    mx = int(p['left_box_max_bars'])
    maxp = float(p['left_box_max_pct'])
    need_each = int(p['left_box_touches_each'])
    need_alt = int(p['left_box_min_alt'])
    touch_tol = float(p['left_box_touch_tol_pct']) / 100.0
    wick_tol = float(p['left_box_wick_tol_pct']) / 100.0
    drift = float(p['left_box_max_drift'])
    exp_tol = float(p['left_box_expand_tol_pct']) / 100.0
    taper = float(p['left_box_max_taper'])
    a_lo = max(0, int(a_lo))
    b_hi = int(b_hi)
    out = []
    for a in range(a_lo, b_hi - mn + 2):
        for b in range(a + mn - 1, min(b_hi, a + mx - 1) + 1):
            segH = H[a:b + 1]
            segL = L[a:b + 1]
            length = b - a + 1
            k = min(need_each, length)
            if k <= 0:                      # 不要求觸邊（診斷用）→ 直接用極值當邊
                hi = float(segH.max())
                lo = float(segL.min())
            else:
                hi = float(np.partition(segH, length - k)[length - k])
                lo = float(np.partition(segL, k - 1)[k - 1])
            mid = abs((hi + lo) / 2.0)      # 做空鏡像幀價格為負 → 用絕對值量高度
            if mid <= 0 or hi <= lo:
                continue
            if (hi - lo) / mid * 100.0 > maxp:
                break                       # 第 k 高的高點只會越高，再往右不會縮
            if (float(segH.max()) > hi + abs(hi) * wick_tol
                    or float(segL.min()) < lo - abs(lo) * wick_tol):
                continue                    # 影線破得太遠＝那根就是突破，不是箱體内的影線
            if abs(float(C[b]) - float(C[a])) > drift * (hi - lo):
                continue
            if not _pb_taper_ok(segH, segL, length, exp_tol, taper):
                continue
            if _trend_slice(C, a, b, hi, lo, p):
                continue                    # 趨勢腿的切片（MTCH／RLAY）→ 不是箱體
            seq = []
            for t in range(a, b + 1):
                up = float(H[t]) >= hi - abs(hi) * touch_tol
                dn = float(L[t]) <= lo + abs(lo) * touch_tol
                if up and not dn:
                    seq.append(1)
                elif dn and not up:
                    seq.append(-1)
            if seq.count(1) < need_each or seq.count(-1) < need_each:
                continue
            alt = sum(1 for kk in range(1, len(seq)) if seq[kk] != seq[kk - 1])
            if alt < need_alt:
                continue
            out.append({'a': a, 'b': b, 'bars': length, 'hi': hi, 'lo': lo,
                        'height_pct': round((hi - lo) / mid * 100.0, 2), 'touches_alt': alt})
    if not out:
        return []
    out.sort(key=lambda x: (x['bars'], x['touches_alt']), reverse=True)
    return out[:cap]


def flat_boxes(H, L, C, a_lo: int, b_hi: int, p: dict, cap: int = 24) -> list:
    """①-② 專用：貼右腳小平台的**純結構**箱體（2026-12-16 使用者口徑）。

    只看結構、不計「陰陽燭交替次數」—— 短平台（MOH 5 根、VEEV 8 根）在交替條款下
    永遠排不出 3 次交替。條件：
      1) 所有陰陽燭的 High/Low 都落在 [lo, hi]（lo/hi 取區間極值，天生成立）；
      2) 高度 (hi-lo)/mid ≤ right_box_max_pct（要緊緻）；
      3) 容許「慢慢縮窄」，不容許「逐漸擴大」：右端帶高 ≤ 左端帶高 ×(1+right_box_expand_tol)；
      4) 左右兩端帶高差 ≤ right_box_max_taper（避免連續上漲／連續下跌被誤判成箱體）。
    回傳 [{'a','b','bars','hi','lo','height_pct','kind':'flat'}]（長→短）。
    """
    mn = int(p.get('right_box_min_bars', 3))
    mx = int(p.get('right_box_max_bars', 20))
    maxp = float(p.get('right_box_max_pct', 6.0))
    exp_tol = float(p.get('right_box_expand_tol', 0.10))
    taper = float(p.get('right_box_max_taper', 0.60))
    a_lo = max(0, int(a_lo))
    b_hi = int(b_hi)
    out = []
    if b_hi - a_lo + 1 < mn:
        return []
    for a in range(a_lo, b_hi - mn + 2):
        for b in range(a + mn - 1, min(b_hi, a + mx - 1) + 1):
            segH = H[a:b + 1]
            segL = L[a:b + 1]
            n = b - a + 1
            kk = min(2, n - 1)
            # 箱頂／箱底取「第 2 高 / 第 2 低」：至少要兩根燭碰到同一條邊，
            # 避免一根插針就把區間撐成箱體（2026-12-16）
            hi = float(np.partition(segH, n - 1 - kk)[n - 1 - kk])
            lo = float(np.partition(segL, kk - 1)[kk - 1])
            if hi <= lo:
                continue
            mid = abs((hi + lo) / 2.0)
            if mid <= 0:
                continue
            if (hi - lo) / mid * 100.0 > maxp:
                continue
            m = max(2, n // 3)
            lh = float(segH[:m].max() - segL[:m].min())
            rh = float(segH[-m:].max() - segL[-m:].min())
            if lh <= 0 or rh <= 0:
                continue
            if rh > lh * (1.0 + exp_tol):
                continue                                   # 逐漸擴大 → 不是箱體
            if abs(lh - rh) / max(lh, rh) > taper:
                continue                                   # 左右高度差太大 → 不是箱體
            if _trend_slice(C, a, b, hi, lo, p):
                continue                                   # 趨勢腿的切片 → 不是箱體
            out.append({'a': a, 'b': b, 'bars': n, 'hi': hi, 'lo': lo,
                        'height_pct': round((hi - lo) / mid * 100.0, 2),
                        'touches_alt': 0, 'kind': 'flat'})
    if not out:
        return []
    out.sort(key=lambda x: x['bars'], reverse=True)
    return out[:cap]


def left_box_break(d: pd.DataFrame, bidx: int, cidx: int, zone_high: float,
                   p: dict, memo: dict | None = None, left_foot: int | None = None,
                   right_foot: int | None = None, zone_low: float | None = None,
                   flip: bool = False):
    """① 破底翻是否「繞著左邊一個真箱體」完成：破底真的跌穿箱底、翻回真的收回箱底之上。

    ref 口徑（cfg: left_box_break_ref）：
      'bottom'（預設）＝收復日收盤回到**箱底之上**（經典破底翻：破平台 → 收回平台）；
      'mid'         ＝回到箱體中軸之上；
      'top'         ＝收盤直接穿箱頂（V 型收復整個平台；實測幾乎無命中）。
    overhead=True 時另外要求箱底在收復位（zone_high）之上，否則「收回箱體」是白送的。

    2026-12-16（使用者，第二版口徑）：要打破的那塊箱體要**連著右腳往左數**，
    而且要落在**兩腳之間**——起點不早於左腳、終點貼著右腳（中間不准空一段）。
    → left_box_from_left_foot=True 時：a ≥ 左腳索引；b ≥ 右腳索引 − left_box_right_foot_slack；
      窗的右端直接收到右腳（b ≤ 右腳），左端再受 left_box_lookback 限制。
    """
    if bidx is None or cidx is None:
        return None
    bidx, cidx = int(bidx), int(cidx)
    if bidx < int(p['left_box_min_bars']) + 2 or cidx < bidx:
        return None
    # 2026-12-16（修正）：**不要**在這裡再取負。做空側的 d 已經是 mirror_bars() 產生的
    # 鏡像幀（High=-Low、Low=-High、Close=-Close），價格雖為負，但「幀內高低」的語義
    # 與做多完全相同（幀內高＝真實低）——所以比較式直接沿用 long 寫法即可。
    # 之前版本的 _s=-1 是「二次取負」，會把每條方向判斷再反一次，做空因此永遠 0 命中。
    # 唯一需要處理的是「乘上百分比」的寫法：負價下 x*(1+pct) 會往反方向跑，
    # 一律改成 x + abs(x)*pct（下面 _up/_dn 兩個小工具）。
    if zone_low is not None:
        zone_low = float(zone_low)
    _lf = None if left_foot is None else int(left_foot)
    _rf = None if right_foot is None else int(right_foot)
    _from_lf = bool(p.get('left_box_from_left_foot', True)) and _lf is not None
    key = (bidx, _lf if _from_lf else None, _rf if _from_lf else None)
    boxes = None if memo is None else memo.get(key)
    if boxes is None:
        H = d['High'].astype(float).to_numpy()
        L = d['Low'].astype(float).to_numpy()
        C = d['Close'].astype(float).to_numpy()
        b_hi = bidx - 1
        a_lo = max(0, b_hi - int(p['left_box_lookback']) + 1)
        _slack = p.get('left_box_right_foot_slack', 1)
        _slack = None if _slack is None else int(_slack)
        if _from_lf:
            a_lo = max(a_lo, _lf)          # 起點不得早於左腳
            # 窗右端不再收在右腳：允許「右腳右邊、破底日左邊」的小平台（2026-12-16 第三條口徑）
            if b_hi - a_lo + 1 < int(p['left_box_min_bars']):
                p['_why'] = 'foot_window_too_short'
                return None
        boxes = plateau_boxes(H, L, C, a_lo, b_hi, p)
        for _bx in boxes:
            _bx.setdefault('kind', 'plateau')
        if _from_lf and _rf is not None and bool(p.get('right_box_flat_enable', False)):
            # 貼右腳小平台的純結構箱體（MOH 5 根 / VEEV 8 根 / PANW 7 根）。
            # 起點允許往左吃到右腳前 right_box_back_bars 根：PANW 的右腳 11-16 貼著破底 11-17，
            # 平台 11-06..11-16 整塊都在右腳左邊，若從「右腳+1」起算就沒有窗口。
            _back = int(p.get('right_box_back_bars', 10) or 0)
            _rlo = max(a_lo, _rf - _back)
            boxes = list(boxes) + flat_boxes(H, L, C, _rlo, b_hi, p)
            boxes = sorted(boxes, key=lambda x: (-x['bars'], -x.get('touches_alt', 0)))
        if _from_lf and _rf is not None and _slack is not None and _slack >= 0:
            # 窗右端放到破底前一根（2026-12-16 第三條）：箱體可以是「連著右腳往左」的那塊，
            # 也可以是「右腳右邊、破底日左邊」的小平台——兩者都滿足 b ≥ 右腳−slack。
            boxes = [bx for bx in boxes if int(bx['b']) >= _rf - _slack]
        if memo is not None:
            memo[key] = boxes
    if not boxes:
        p['_why'] = p.get('_why') if p.get('_why') == 'foot_window_too_short' else 'no_box'
        return None
    brk = float(p['left_box_break_min_pct']) / 100.0
    C = d['Close'].astype(float).to_numpy()
    Lo = d['Low'].astype(float).to_numpy()
    win = (max(0, int(p.get('short_box_window', 6))) if flip
           else max(0, int(p.get('left_box_break_window', 0))))
    seg = C[cidx:min(len(C), cidx + win + 1)]
    end_gap = int(p.get('left_box_end_gap', 6))
    _hold = bool(p.get('left_box_hold_feet', True))
    _zl = None if zone_low is None else float(zone_low)
    _bt = float(p.get('left_box_touch_tol_pct', 0.4)) / 100.0
    ref = str(p.get('left_box_break_ref', 'bottom')).lower()
    best = None
    why = 'box_not_broken'
    # 有號距離：+ 表示「朝形態內部」（＝腳的上方；鏡像幀同樣是「幀內腳的上方」）。
    # 幀座標只需一條式子，不再分做多／做空（2026-12-16 修正：見函式開頭註釋）。
    _span = abs(_zl) if _zl else 1.0

    def _rel(x: float) -> float:
        return (float(x) - _zl) / _span
    for bx in boxes:
        hi, lo = float(bx['hi']), float(bx['lo'])
        line = lo if ref == 'bottom' else ((hi + lo) / 2.0 if ref == 'mid' else hi)
        # 「箱體貼著腳」：箱體價格帶要壓在雙腳水準上（箱底不離腳太遠、箱頂要覆蓋腳位）
        if _hold and _zl is not None:
            if bx.get('kind') == 'flat':
                # 貼右腳小平台：允許箱底比雙腳高一點（MOH +2.5%、VEEV +1.4%）
                _lim = float(p.get('right_box_max_above_feet_pct', 6.0)) / 100.0
                if _rel(lo) > _lim or _rel(hi) < 0.0:
                    why = 'box_off_feet'
                    continue
            elif _rel(lo) > 8.0 * _bt or _rel(hi) < -_bt:
                why = 'box_off_feet'
                continue
        if bool(p.get('left_box_overhead', False)) and lo < float(zone_high) - abs(float(zone_high)) * 1e-9:
            continue                        # 箱底在收復位之下＝「收回箱體」是白送的 → 不算
        _tol = abs(line) * brk
        # 箱體成形之後、翻回日之前，必須真的有一根收盤跌破箱底（＝破箱）。
        # 鏡像幀價格為負但語義相同：幀內「跌破箱底」＝真實「升穿箱頂」。
        _down = [t for t in range(int(bx['b']) + 1, cidx + 1) if float(C[t]) < line - _tol]
        if (not _down and bx.get('kind') == 'flat'
                and bool(p.get('right_box_break_use_low', True))):
            # 貼右腳小平台：一根長影線穿箱、當根就收回（VEEV 12-04 低 242.35 收 274.73）也算破箱
            _down = [t for t in range(int(bx['b']) + 1, cidx + 1) if float(Lo[t]) < line - _tol]
        if not _down:
            why = 'no_down_break'
            continue
        if end_gap and (_down[0] - int(bx['b'])) > end_gap:
            why = 'box_stale'
            continue                        # 破箱離箱體太遠（中間又走了很久）→ 不算這塊平台
        # 翻回來（含往後 N 根）要收回箱體：收盤站上箱底
        _rec = (seg >= line + _tol).any()
        if not _rec:
            why = 'no_reclaim'
            continue
        if bx.get('kind') == 'flat' and bool(p.get('right_box_clear_top', True)):
            # 貼右腳小平台：要**整塊收復**（收盤站上箱頂）
            #   PANW 11-18 收 339.92 > 箱頂 332.89；VEEV 12-07 收 280.92 > 276.14；MOH 10-05 收 194.05 > 192.05
            _clr = (seg >= hi + abs(hi) * brk).any()
            if not _clr:
                why = 'no_clear_top'
                continue
        if best is None or bx['bars'] > best['bars']:
            best = bx
    if best is not None:
        best = dict(best)
        best['kind'] = 'box'
    if best is None:
        p['_why'] = why
    return best


def minor_top_break(d: pd.DataFrame, bidx: int, cidx: int, left_foot: int, right_foot: int,
                    zone_low: float, p: dict, flip: bool = False):
    """①-替補：左邊沒有合格箱體時，允許用「右腳右邊、破底日左邊的階段性頂部」交差
    （2026-12-16 使用者第二版口徑）。

    結構：右腳之後、破底之前，價格曾由某個階段頂（小反彈高點）回落；
    破底翻翻回來時收盤**升穿這個頂部** → 一樣成立。
    視窗＝(右腳, 破底日) 之間（**不再**是兩腳之間）。
    頂部高度上限：不得高於「兩腳之間最高點 − 0.382×(最高點−雙腳)」
    （cfg: minor_top_max_retr=0.382；越低越像平台內的小反彈，不是第二個頭）。
    回傳 {'kind':'peak','hi','idx','date','between_high','cap'}；不成立回 None。
    """
    if bidx is None or cidx is None or left_foot is None or right_foot is None:
        return None
    li, lj = int(left_foot), int(right_foot)
    start, end = lj + 1, int(bidx) - 1
    if end - start < 1:
        p['_why'] = 'peak_window_too_short'
        return None
    # 做空鏡像：同 left_box_break，d 已是鏡像幀（幀內語義＝做多語義），不可再乘 -1
    H = d['High'].astype(float).to_numpy()
    C = d['Close'].astype(float).to_numpy()
    zone_low = float(zone_low)
    _between_hi = float(np.nanmax(H[li:lj + 1]))
    retr = float(p.get('minor_top_max_retr', 0.382))
    # 上限口徑（2026-12-16 使用者第二版）：以「兩腳之間最高點」為尺，
    #   小反彈頂最多到 最高點 − 0.382×(最高點 − 雙腳) 的高度。
    if _between_hi <= zone_low:
        return None
    cap = float(_between_hi) - retr * (float(_between_hi) - zone_low)
    # 2026-12-16（第二版）：擺動高點在窗邊要留 SWING_WINDOW 根確認，
    #   所以往兩邊各補 SWING_WINDOW 根再篩回 (右腳, 破底日) 之間。
    _pad = int(getattr(lib, 'SWING_WINDOW', 3))
    cands = [h for h in pivot_highs(d, max(0, start - _pad), min(len(H) - 1, end + _pad))
             if start <= h <= end
             and float(H[h]) <= cap + 1e-9 and float(H[h]) > zone_low]
    if not cands:
        p['_why'] = 'no_minor_top'
        return None
    # 由破底日往左找最近的合格頂（＝貼著破底的那個小反彈）
    cands.sort(reverse=True)
    _max_gap = int(p.get('minor_top_max_gap', 15) or 0)
    cands = [h for h in cands if not _max_gap or (int(bidx) - int(h)) <= _max_gap]
    if not cands:
        p['_why'] = 'minor_top_too_far'
        return None
    brk = float(p['left_box_break_min_pct']) / 100.0
    win = (max(0, int(p.get('short_box_window', 6))) if flip
           else max(0, int(p.get('left_box_break_window', 0))))
    seg = C[cidx:min(len(C), cidx + win + 1)]
    for h in cands:
        line = float(H[h])
        _tol = abs(line) * brk
        # 翻回時收盤升穿小反彈的頂（在幀座標上兩個方向都是「向上」）
        _hit = (seg >= line + _tol).any()
        if not _hit:
            continue                       # 翻回來沒有升穿這個頂
        # 這個頂之後必須真的回落（一路跌到破底日，跌破該頂）
        _fell = float(np.nanmin(C[h + 1:bidx + 1])) <= line - _tol
        if not _fell:
            continue
        _dk = ('Date' if 'Date' in d.columns else None)
        _dt = str(pd.Timestamp(d[_dk].iloc[h] if _dk else d.index[h]).date())
        return {'kind': 'peak', 'hi': float(line), 'idx': int(h), 'date': _dt,
                'between_high': float(_between_hi), 'cap': float(cap)}
    p['_why'] = 'peak_not_broken'
    return None


def fib_touch_ordinal(d: pd.DataFrame, top: int, i: int, fib: float, band_pct: float,
                      flip: bool = False) -> int:
    """③ 從波段頂（top）到信號根（i），價格「跌進 0.618 帶」是第幾次。

    一次觸碰＝Low 由上方進入 ≤0.618×(1+band)，直到重新收在上方為止算同一次
    （連續多根在同一個低位區反覆震盪不重複計數）。

    2026-12-16（做空鏡像）：鏡像幀上回調是「向上反抽」，觸碰要用 High 由**下方**接觸
    fib 位，故 flip=True 時改用 High 並把帶子放到 fib 位下方
    （負價下 fib*(1+band) 會往反方向跑，改用 fib − |fib|×band 這種絕對量寫法）。"""
    if top is None or fib is None:
        return 0
    fib = float(fib)
    if not flip and fib <= 0:
        return 0
    tol = abs(fib) * float(band_pct) / 100.0
    if flip:
        px = d['High'].astype(float).to_numpy()
        thr = fib - tol                 # 價格（High）升到 fib 位下方 tol 以內即算觸碰
        z_of = lambda t: float(px[t]) >= thr
    else:
        px = d['Low'].astype(float).to_numpy()
        thr = fib + tol
        z_of = lambda t: float(px[t]) <= thr
    n, in_zone = 0, False
    for t in range(int(top) + 1, int(i) + 1):
        z = z_of(t)
        if z and not in_zone:
            n += 1
        in_zone = z
    return n


def find_base(d: pd.DataFrame, i: int, atr: float, rules: dict | None = None,
              cfg: dict | None = None, flip: bool = False) -> list:
    """最近那次底部結構：枚舉所有達標配對，按「跨度長 → 兩腳貼近 → 翻回/破底/右腳越新」排序。
    返回達標結構的 **list**（可能為空），每個元素是
    {'feet','zone_low','zone_high','break_idx','reclaim_idx'}。
    rules['feet_pair']（production 預設開）：兩腳間隔須在 feet_min_bars–feet_max_bars 根、
    兩腳價位差 ≤ feet_max_level_diff_pct%，否則**不宣稱雙底**（該配對直接不進候選）。
    排序（2026-12-04 使用者口徑，取代「價差最小優先」）：
      **更低面的配對優先 → 右腳更新優先 → 價差最小 → 間隔靠 feet_min/feet_max 中值**。
      「更低面」＝雙底取兩腳下沿更低者；做空鏡像幀（flip=True）取真實價位更低的雙頂對。
      動機：舊的高位雙底若仍留在候選裡，會以 0.1% 的價差壓過更新更低的真實支撐對
      （ESLT 2026-11：691/700 舊對壓過 650/650.68 新對；TXN：5-7/7-17 舊對已被反復穿插）。
    legacy 路徑（cfg['legacy']）排序與門檻全部保持原樣。"""
    rules = rules or resolve_rules(cfg)
    fp = feet_params(cfg)
    _pr = pb_rules(cfg)
    _lb_on = bool(_pr['left_box_rule']) and not rules.get('legacy')
    _box_memo: dict = {}
    closes = d['Close'].astype(float).to_numpy()
    lows = d['Low'].astype(float).to_numpy()
    piv = [j for j in pivot_lows(d, i) if j <= i]
    # 補候選：local_extrema 要嚴格局部極值，破底前那種「下跌坡底的最後低點」會被丟掉。
    extra = set()
    for j in list(piv):
        lo0, hi0 = max(0, j - FOOT_NEIGHBOR_BACK), min(i, j + FOOT_NEIGHBOR_FWD)
        if hi0 > lo0:
            extra.add(int(lo0 + int(np.nanargmin(lows[lo0:hi0 + 1]))))
    for j in range(max(1, i - 60), i + 1):          # 窗口尾段也掃一遍（右腳常在破底前幾日）
        lo0, hi0 = max(0, j - FOOT_NEIGHBOR_BACK), min(i, j + FOOT_NEIGHBOR_FWD)
        extra.add(int(lo0 + int(np.nanargmin(lows[lo0:hi0 + 1]))))
    piv = sorted(set(piv) | extra)
    if len(piv) < 2:
        return []          # 與「沒找到」同一口徑：空 list，不是 None
    found = []
    atr14 = atr_series(d, fp['atr_period']) if rules['feet_pair'] else None
    for r in range(1, len(piv)):
        lj = piv[r]
        if i - lj > RECENT_BOTTOM_BARS:
            continue
        pl = float(lows[lj])
        lefts = []
        for l in range(0, r):
            li = piv[l]
            if LEFT_MAX_GAP_BARS and lj - li > LEFT_MAX_GAP_BARS:   # 0 = 不限
                continue
            p1 = float(lows[li])
            if abs(p1 - pl) > LEFT_TOL_ATR * atr:      # 水平帶（ATR 口徑，不用固定百分比）
                continue
            if lib.pct_diff(p1, pl) > LEFT_MAX_PCT:    # 上限保險
                continue
            if lj - li < 2:
                continue
            _a14 = float(atr14[lj]) if atr14 is not None and lj < len(atr14) and np.isfinite(atr14[lj]) else 0.0
            if rules['feet_pair'] and not feet_pair_ok(lj - li, p1, pl, fp, min_gap=0, atr=_a14):
                continue   # 規則 2：間隔不在 feet_min_bars–feet_max_bars／價差 >feet_max_level_diff_pct%／>0.5×ATR14 → 不算雙底
            # 2026-12-16：雙底線不能太斜（兩腳高低差 ÷ 間隔根數 > 上限 → 不是水平雙底）
            if _pr.get('feet_max_slope_pct_per_bar') and not rules.get('legacy'):
                _sl = abs(p1 - pl) / max(abs(pl), 1e-9) / max(1, lj - li) * 100.0
                if _sl > float(_pr['feet_max_slope_pct_per_bar']):
                    continue
            mid = lows[li + 1:lj]
            if len(mid) == 0 or float(np.nanmin(mid)) < min(p1, pl) - 0.8 * atr:
                continue      # 中間有更低的價 = 不是雙底形狀（允許 0.8 ATR 的假摔）
            lefts.append((li, p1))
        if not lefts:
            continue
        for li, p1 in lefts:                           # 由最早往最近試，最早能成立的即勝出
            zl, zh = min(p1, pl), max(p1, pl)
            bidx = None
            for k in range(lj + 1, i + 1):
                bp = min(float(lows[k]), float(closes[k]))
                # 2026-12-06（魔搭複核 pullback BLOCKER，本地实证后修正；使用者確認要真鏡像）：
                # 做空鏡像幀 zl<0，原本 (zl-bp)/zl 会让「真实突破双顶」的 bar（鏡像 bp<zl）
                # 算出负 mag 被跳过、反而选中「真实价格回踩到双顶下方 0.5–3%」的 bar
                # （实证：DOV 2026-10-07 真实High 190.42 < 双顶 194.81 被选中）——做空侧的
                # 「假突破」元素等于没验。production 改用 abs(zl)：真实帧 zl>0 行为完全不变；
                # 鏡像幀选中的才是「真实 High 高出双顶 0.5–3%」的真假突破 bar（DOV 实证：
                # 10-16 起真实High 196.5–199.6 > 双顶）。修后做空＝真「假突破顶部→翻回」
                # 鏡像（破底翻回調買的鏡像）。
                # ⚠ 上游 retest_scan.py:391 同錯（mirror_bars 鏡像幀法＋同一公式；上游另檔
                #   us_pattern_scan.py:1411 的原生做空 (break_price-zone_high)/zone_high 才是
                #   符號正確——上游自己內部不一致，本 port 移植自 retest_scan.py）。故
                #   legacy 模式（cfg['legacy']=True，僅 tests/verify_pullback.py 用）保留原
                #   公式維持與上游逐欄 parity；production（非 legacy）用修正公式。
                # 同 file line ~748 zone_hold 早已用 abs(zl)，此處是漏改的那一处。
                _zl_den = zl if (cfg or {}).get('legacy') else abs(zl)
                mag = (zl - bp) / _zl_den
                if BREAK_MIN_PCT <= mag <= BREAK_MAX_PCT:
                    bidx = k
                    break
            if bidx is None:
                continue
            cidx = None
            sig_kind = 'reclaim'
            if rules['split_2b'] and float(closes[bidx]) >= zh:
                # 規則 7（2B 檔）：同一根就完成「插穿雙底水準 + 收盤返入區間上沿」→ 當根即翻回
                cidx = bidx
                sig_kind = '2B'
            else:
                for k in range(bidx + 1, i + 1):
                    if float(closes[k]) >= zh:
                        cidx = k
                        break
            # 規則 7（reclaim 窗口）：production 用 reclaim_max_bars（預設 12）收窄；
            # 原倉 RECLAIM_BARS=60 只屬 legacy 分支（skill_rules §6.2 第 8 條：60 根不能用來證明 2B）。
            _rbars = int(fp['reclaim_max_bars']) if rules['split_2b'] else int(RECLAIM_BARS)
            if cidx is None or cidx - bidx > _rbars:
                continue
            # ① 2026-12-16：翻回來的同一刻，收盤必須打破左邊那塊平台（否則這個破底翻不算）。
            #   平台兩種：①-a 連著右腳、夾在兩腳之間的小箱體；
            #             ①-b 右腳右邊、破底日左邊、被升穿的階段性頂部（2026-12-16 第二版）。
            _lbx = None
            if _lb_on:
                _lbx = left_box_break(d, bidx, cidx, zh, _pr, _box_memo,
                                      left_foot=li, right_foot=lj, zone_low=zl, flip=flip)
                _why_box = str(_pr.get('_why'))
                if _lbx is None:
                    _lbx = minor_top_break(d, bidx, cidx, li, lj, zl, _pr, flip=flip)
                    _why = ('left_peak:' if _lbx is not None
                            else 'left_box:%s|left_peak:%s' % (_why_box, _pr.get('_why')))
                    _pb_diag(bool((cfg or {}).get('diag')), '', _why, bidx=bidx, cidx=cidx)
                if _lbx is None:
                    continue
            found.append({'feet': [(li, p1), (lj, pl)], 'zone_low': zl, 'zone_high': zh,
                          'break_idx': bidx, 'reclaim_idx': cidx,
                          'signal_kind': sig_kind, 'reclaim_bars': int(cidx - bidx),
                          'left_box': _lbx})
    if not found:
        return []
    def _key(x):
        a, b = x['feet'][0][0], x['feet'][1][0]
        pl_, pr_ = x['feet'][0][1], x['feet'][1][1]
        ratio = abs(pl_ - pr_) / max(pl_, pr_)
        if rules['feet_pair']:
            # 2026-12-04 使用者口徑：更低面優先（flip 幀上取真實更低雙頂）→ 右腳更新 → 價差最小 → 間隔靠中值
            mid_gap = (int(fp['min_bars']) + int(fp['max_bars'])) / 2.0
            lvl_key = (-x['zone_high'] if flip else x['zone_low'])
            return (round(lvl_key, 8), -b, round(ratio, 8), abs((b - a) - mid_gap))
        return (-(b - a), ratio, -x['reclaim_idx'], -x['break_idx'], -b)
    found.sort(key=_key)
    uniq, seen = [], set()
    for x in found:                      # pivot 鄰域補候選會讓同一對腳重複出現
        k3 = (x['feet'][0][0], x['feet'][1][0], x['break_idx'])
        if k3 in seen:
            continue
        seen.add(k3)
        uniq.append(x)
    return uniq


def stage_top(d: pd.DataFrame, after: int, i: int, atr: float, floor_idx: int = 0):
    """「階段性見頂」= 破前高之後到今天的最高價，且其後的確有回落 >= TOP_MIN_DROP_ATR。"""
    highs = d['High'].astype(float).to_numpy()
    if after + 1 > i:
        return None
    seg = highs[after + 1:i + 1]
    if len(seg) == 0:
        return None
    j = int(after + 1 + int(np.nanargmax(seg)))
    if j >= i:                      # 最高點就是今天，還沒開始回落
        return None
    after_h = highs[j + 1:i + 1]
    if len(after_h) == 0:
        return None
    if (float(highs[j]) - float(np.nanmin(after_h))) / atr < TOP_MIN_DROP_ATR:
        return None
    return j


def descending_channel(d: pd.DataFrame, i: int, atr: float):
    """下降趨勢線：窗口最高高點 + 更低的高點；在 i 處貼近現價。返回含絕對索引 line_abs。"""
    lo_start = max(0, i - LOOKBACK)
    sub = d.iloc[lo_start:i + 1].reset_index(drop=True)
    n = len(sub)
    hi = sub['High'].astype(float).to_numpy()
    hp, _lp, _ = lib.leg_points(sub, n, atr)
    if not hp:
        return None
    top_i, top_p = max(hp, key=lambda x: x[1])
    last_close = float(sub['Close'].iloc[n - 1])
    best = None
    for (j, p) in hp:
        if j <= top_i or p >= top_p:
            continue
        m = (p - top_p) / (j - top_i)
        if m > -0.01 * atr:
            continue
        line = top_p + m * (np.arange(n) - top_i)
        if abs(float(line[n - 1]) - last_close) > 5.0 * atr:
            continue
        touches = sum(1 for (jj, pp) in hp if abs(pp - line[jj]) <= 1.3 * atr)
        if best is None or touches > best['touches']:
            best = {'top_i': top_i + lo_start, 'top_p': top_p, 'm': m,
                    'line_now': float(line[n - 1]), 'touches': touches}
    if best is None:
        return None
    full = np.empty(i + 1)
    full[lo_start:i + 1] = best['top_p'] + best['m'] * (np.arange(lo_start, i + 1) - best['top_i'])
    full[:lo_start] = full[lo_start]
    best['line_abs'] = full
    return best


def ascending_channel(d: pd.DataFrame, i: int, atr: float, lookback: int = ASC_TL_LOOKBACK,
                      flip: bool = False):
    """上升支撐線：取窗口內的長期相對低點（±ASC_TL_PIVOT_NBR 根內最低），
    枚舉點對定正斜率直線，要求在**不同月份簇**裡至少 ASC_TL_MIN_TOUCHES 個觸點。"""
    lo_start = max(0, i - lookback)
    if i - lo_start < 60:
        return None
    lows = d['Low'].astype(float).to_numpy()
    nb = ASC_TL_PIVOT_NBR
    pts = []
    for j in range(lo_start + nb, i + 1 - nb):
        w = lows[j - nb:j + nb + 1]
        if len(w) and float(np.nanargmin(w)) == nb:
            pts.append((j, float(lows[j])))
    if len(pts) < ASC_TL_MIN_TOUCHES:
        return None
    best = None
    for a in range(len(pts) - 1):
        ja, pa = pts[a]
        for b in range(a + 1, len(pts)):
            jb, pb = pts[b]
            m = (pb - pa) / (jb - ja)
            if m < 0.01 * atr:               # 必須是上升線
                continue
            line_now = pa + m * (i - ja)
            price_now = float(d['Low'].iloc[i])
            if flip:
                # 做空鏡像：這條線在翻轉幀上找的是「下降壓力線」，要在現價**上方**附近。
                if line_now >= 0 or line_now > price_now * 0.95:
                    continue
            elif line_now <= 0 or line_now > price_now * 1.05:
                continue                     # 支撐線应在價格下方（略允許刺穿）
            if abs(line_now - price_now) / atr > ASC_TL_NEAR_ATR:
                continue
            tol = 1.5 * atr
            near = [(j, p) for (j, p) in pts if abs((pa + m * (j - ja)) - p) <= tol]
            if len(near) < ASC_TL_MIN_TOUCHES:
                continue
            months = {str(pd.Timestamp(d['Date'].iloc[j]).to_period('M')) for j, _ in near}
            if len(months) < 3:              # 觸點必須散布在不同月份
                continue
            key = (len(months), len(near), -abs(line_now - price_now) / atr)
            if best is None or key > best['key']:
                best = {'key': key, 'm': m, 'line_now': float(line_now), 'touches': len(near),
                        'touch_months': len(months), 'first_i': near[0][0]}
    if best is None:
        return None
    best.pop('key', None)
    return best


def prior_break_exists(d: pd.DataFrame, base_: dict, ch, i: int, flip: bool = False):
    """翻回之後是否已「打破前高和趨勢線」：**兩條路任一成立即通過**。
    ① 收盤升破下降通道線；② 收盤升破「破底窗口內的最高點」win_hi（容差 0.5%）。"""
    closes = d['Close'].astype(float).to_numpy()
    highs = d['High'].astype(float).to_numpy()
    r = base_['reclaim_idx']
    if ch is not None:
        above = [j for j in range(r + 1, i + 1) if closes[j] > float(ch['line_abs'][j])]
        if above:
            return above[0]
    win_hi = float(np.nanmax(highs[max(0, base_['feet'][-1][0] - LOOKBACK):base_['feet'][-1][0] + 1]))
    tol = (1 + 0.005) if flip else (1 - 0.005)
    above = [j for j in range(r + 1, i + 1) if closes[j] > win_hi * tol]
    return above[0] if above else None


# 做空鏡像專用的風險標記**顯示名**映射（判定邏輯在 risk_flags_at 裡已 flip-aware）。
FLIP_FLAG_NAME = {
    'R2_均线过陡': 'R2_均线过陡(向下)',
    'R5_离52周高太远': 'R5_离52周低太远',
    'R6_前段涨幅过大': 'R6_前段跌幅过大',
    'R7_RSI偏高': 'R7_RSI偏低',
    'R9_近两月已大涨': 'R9_近两月已大跌',
    'R10_回调阴线实体偏大': 'R10_回调阳线实体偏大',
}


def risk_flags_at(d: pd.DataFrame, i: int, bs: dict, top: int, atr: float, hit_k: int,
                  flip: bool = False):
    """觸發日當時的「質量風險標記」（只用觸發日及之前的數據，不看未來）。
    返回 (命中标記數, 標記名列表, 各特徵值 dict)。"""
    C = d['Close'].astype(float).to_numpy()
    H = d['High'].astype(float).to_numpy()
    L = d['Low'].astype(float).to_numpy()
    V = d['Volume'].astype(float).to_numpy() if 'Volume' in d.columns else np.zeros(len(d))
    O = d['Open'].astype(float).to_numpy()
    if flip:
        # 本函數裡 hi52/lo52、MA50、成交量、ATR 這些「絕對量」在翻轉幀上不可比（價格在翻轉幀
        # 裡是負數）。先把價格列還原成真實正值（Volume/Date 不受影響），再只把**方向敏感**的
        # 讀數取反（_sv）。多頭路徑不進這個分支 → 數值逐字節不變。
        C = -C
        H = -H
        L = -L
        O = -O

    def _sv(x):
        """方向敏感讀數的鏡像：多頭原樣返回；做空取反（閾值仍寫多頭原值 → 語義對稱）。"""
        return x if not flip else -x

    c = float(C[i])
    look = min(i + 1, 252)
    hi52 = float(np.nanmax(H[i - look + 1:i + 1]))
    lo52 = float(np.nanmin(L[i - look + 1:i + 1]))
    m50 = float(np.nanmean(C[i - 49:i + 1])) if i >= 49 else np.nan
    m50_prev = float(np.nanmean(C[i - 110:i - 50])) if i >= 110 else np.nan
    v20 = float(np.nanmean(V[i - 19:i + 1])) if i >= 19 else np.nan
    v60 = float(np.nanmean(V[i - 59:i + 1])) if i >= 59 else np.nan
    rsi = np.nan
    if i >= 14:
        d14 = np.diff(C[i - 14:i + 1])
        g = np.clip(d14, 0, None).mean(); ls = -np.clip(d14, None, 0).mean()
        rsi = 100.0 - 100.0 / (1.0 + g / max(ls, 1e-9))
    if flip:
        # R7：做空的「超買」= 真實超賣 → 鏡像讀數 = 100 − 真實 RSI。
        rsi = (100.0 - rsi) if np.isfinite(rsi) else np.nan
    # R6：多頭看「破底點到階段頂這段漲了多少」；做空鏡像 = 這段跌了多少（取反後為正）。
    if top >= bs['break_idx']:
        leg_top = (float(np.nanmin(L[bs['break_idx']:top + 1])) if flip
                   else float(np.nanmax(H[bs['break_idx']:top + 1])))
    else:
        leg_top = np.nan
    leg_base = float(H[bs['break_idx']] if flip else L[bs['break_idx']])
    leg_gain = _sv((leg_top / max(leg_base, 1e-9) - 1) * 100) if np.isfinite(leg_top) else np.nan
    bb = np.nan
    all_bear = False
    if top < hit_k:
        body = np.abs(C - O)[top + 1:hit_k + 1]
        sgn = np.sign(C[top + 1:hit_k + 1] - O[top + 1:hit_k + 1])
        if flip:
            # R10 / 全陰線：做空的「不利實體」= 回調段裡的真實陽線 → 陰陽兩桶對調。
            sgn = -sgn
        bear = body[sgn < 0]; bull = body[sgn > 0]
        if len(bear) and len(bull) and float(np.nanmean(bull)) > 0:
            bb = float(np.nanmean(bear) / np.nanmean(bull))
        elif len(bear) and not len(bull):
            all_bear = True
    # R5：多頭比「離 52 週高多遠」；做空鏡像比「離 52 週低多遠」（取反後仍寫成 < -20）。
    anchor52 = lo52 if flip else hi52
    vals = {
        'range52_pct': (hi52 / lo52 - 1) * 100 if lo52 else np.nan,
        'ma50_slope60_pct': _sv((m50 / m50_prev - 1) * 100) if np.isfinite(m50) and m50_prev else np.nan,
        'vol_trend': (v20 / v60) if np.isfinite(v20) and np.isfinite(v60) and v60 > 0 else np.nan,
        'atr_pct': atr / c * 100 if c else np.nan,
        'dist_hi52_pct': _sv((c / anchor52 - 1) * 100) if anchor52 else np.nan,
        'leg_gain_pct': leg_gain,
        'rsi14': rsi,
        'adv20m': float(np.nansum(V[i - 19:i + 1] * C[i - 19:i + 1])) / 20 / 1e6 if i >= 19 else np.nan,
        'ret60_pct': _sv((c / float(C[i - 60]) - 1) * 100) if i >= 60 else np.nan,
        'bear_bull_body': bb,
        'all_bear_pullback': all_bear,
    }
    def fin(x):
        # x 恰好等於 0.0 時也要算有效（不能用 `x or np.nan`）。
        try:
            return x is not None and np.isfinite(float(x))
        except (TypeError, ValueError):
            return False
    names_all = {
        'R1_52周振幅过大': fin(vals['range52_pct']) and vals['range52_pct'] > 80,
        'R2_均线过陡': fin(vals['ma50_slope60_pct']) and vals['ma50_slope60_pct'] > 6,
        'R3_量能萎缩': fin(vals['vol_trend']) and vals['vol_trend'] < 0.85,
        'R4_波动过大': fin(vals['atr_pct']) and vals['atr_pct'] > 3.6,
        'R5_离52周高太远': fin(vals['dist_hi52_pct']) and vals['dist_hi52_pct'] < -20,
        'R6_前段涨幅过大': fin(vals['leg_gain_pct']) and vals['leg_gain_pct'] > 28,
        'R7_RSI偏高': fin(vals['rsi14']) and vals['rsi14'] > 62,
        'R8_超大市值': fin(vals['adv20m']) and vals['adv20m'] > 300,
        'R9_近两月已大涨': fin(vals['ret60_pct']) and vals['ret60_pct'] > 20,
        'R10_回调阴线实体偏大': (fin(vals['bear_bull_body']) and vals['bear_bull_body'] > 1.6)
        or (vals.get('all_bear_pullback') and ALL_BEAR_MODE == 'penalty'),
    }
    ACTIVE = ('R2_均线过陡', 'R3_量能萎缩', 'R6_前段涨幅过大', 'R9_近两月已大涨',
              'R10_回调阴线实体偏大')
    hit_names = [k for k in ACTIVE if names_all.get(k)]
    shown = [k for k, v in names_all.items() if v]
    if flip:
        hit_names = [FLIP_FLAG_NAME.get(k, k) for k in hit_names]
        shown = [FLIP_FLAG_NAME.get(k, k) for k in shown]
    vals['_flags_all'] = shown
    return len(hit_names), hit_names, vals


# ===================== 做空鏡像 =====================
# 做法：把 OHLC 上下翻轉（Open/Close 取負、High=-Low、Low=-High；Date/Volume 原樣），
#       在翻轉幀上跑**同一套多頭判定**，最後把輸出裡的價格取負還原成真實口徑。
SHORT_MIRROR = os.environ.get('HERMES_SCAN_SHORT_MIRROR', '1').strip().lower() not in ('0', 'off', 'no', 'false', '')
MIRROR_PRICE_KEYS = ('price', 'zone_level', 'stage_top', 'fib618', 'trendline_now',
                     'zone_low', 'zone_high', 'stop', 'target_618', 'target_full', 'target_zone',
                      'last_close',
                     'prior_high_level', 'chip_mid', 'chip_top', 'chip_lo', 'flat_lo', 'flat_hi',
                     'left_box_lo', 'left_box_hi', 'pre_peak_hi', 'pre_peak_cap',
                     'vp_mid', 'zone_lo', 'zone_hi', 'neckline',
                      'chan_mid', 'chan_mid_zg', 'chan_mid_zd')   # 2026-12-18 中樞中軸
MIRROR_SWAP_KEYS = (('zone_low', 'zone_high'), ('chip_top', 'chip_lo'), ('flat_lo', 'flat_hi'),
                    ('left_box_lo', 'left_box_hi'),
                    ('chan_mid_zg', 'chan_mid_zd'),
                    ('zone_hi', 'zone_lo'))
MIRROR_LEVEL_NAME = {'prior_high': 'prior_low', 'chip_top': 'chip_bottom', 'flat_top': 'flat_bottom',
                     'asc_trendline': 'desc_trendline'}


def mirror_bars(d: pd.DataFrame) -> pd.DataFrame:
    """上下翻轉：收/開取負，高低互換後取負。Date/Volume 不動（成交量與方向無關）。"""
    m = d.copy()
    hi = m['High'].astype(float).to_numpy()
    lo = m['Low'].astype(float).to_numpy()
    m['Open'] = -m['Open'].astype(float)
    m['Close'] = -m['Close'].astype(float)
    m['High'] = -lo
    m['Low'] = -hi
    return m


def _unmirror_row(row: dict) -> dict:
    """把鏡像幀上的結果還原成真實（未翻轉）價格口徑，並把水平名改成做空讀法。"""
    r = dict(row)
    for k in MIRROR_PRICE_KEYS:
        v = r.get(k)
        if v is not None:
            r[k] = -float(v)
    for a, b in MIRROR_SWAP_KEYS:
        va, vb = r.get(a), r.get(b)
        if va is not None and vb is not None:
            r[a], r[b] = vb, va            # 都已取負 → 對調才是「真實下沿 / 真實上沿」
    for k in ('zone_kind', 'touch_kind'):
        if r.get(k) in MIRROR_LEVEL_NAME:
            r[k] = MIRROR_LEVEL_NAME[r[k]]
    if r.get('hit_levels'):
        r['hit_levels'] = '+'.join(MIRROR_LEVEL_NAME.get(x, x) for x in str(r['hit_levels']).split('+'))
    ws = []
    for w in (r.get('recent_windows') or []):
        nw = dict(w)
        if nw.get('representative_price') is not None:
            nw['representative_price'] = -float(nw['representative_price'])
        ws.append(nw)
    r['recent_windows'] = ws
    return r


def _scan_on_clean(symbol: str, d: pd.DataFrame, flip: bool = False, liq_df=None,
                   rules: dict | None = None, cfg: dict | None = None,
                   real_centers: list | None = None) -> dict | None:
    """d 已 dropna/reset_index，且帶 'Date' 欄。flip=True 表示 d 是鏡像幀。"""
    d = d.copy()
    n = len(d); i = n - 1
    rules = rules or resolve_rules(cfg)
    atr = lib.atr_of(d, 20)
    if not atr or atr <= 0:
        return None
    # 與「用哪一對腳」無關的量只算一次
    ch = descending_channel(d, i, atr)
    asc = ascending_channel(d, i, atr, flip=flip)
    zp = None
    try:
        zp = lib.volume_profile_zone(d, i, flip=flip)
    except Exception:
        zp = None
    # 2026-12-18 使用者：纏論中樞的中軸＝籌碼密集區，可當回踩支撐做共振。
    # 中樞在**真實幀**上算（鏡像幀價格為負，會把寬度百分比算壞），再翻成工作幀口徑。
    _cm_p = dict(((cfg or {}).get('chan_mid') or {})) if isinstance(cfg, dict) else {}
    chan_centers = None
    # 2026-12-19（與美股版同口徑）：legacy 逐欄對照路徑不開中樞 ——
    # 多了中樞水平會改分數，欄位集也多出 10 欄，88 欄 parity 直接破。
    if bool(_cm_p.get('enabled', True)) and not rules.get('legacy'):
        try:
            from core import chan_levels as _clv
            # 同一檔的做多/做空共用一次 real_centers（scan_symbol 先算好傳進來），
            # 這裡只做「換幀」這個 O(n) 的小動作，不重跑纏論。
            if real_centers is None:
                real_centers = _clv.centers(liq_df if liq_df is not None else d, _cm_p)
            chan_centers = _clv.for_frame(real_centers, flip=flip)
        except Exception:
            chan_centers = None
    for bs in find_base(d, i, atr, rules, cfg, flip=flip)[:MAX_BASE_CANDIDATES]:
        r = _eval_base(symbol, d, i, atr, ch, asc, zp, bs, flip=flip, liq_df=liq_df,
                       rules=rules, cfg=cfg, chan_centers=chan_centers, chan_params=_cm_p)
        if r:
            return r
    return None


def scan_retest_long(symbol: str, df: pd.DataFrame, rules: dict | None = None,
                     cfg: dict | None = None, real_centers: list | None = None) -> dict | None:
    d = df.dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(d) < 120:
        return None
    return _scan_on_clean(symbol, d, rules=rules, cfg=cfg, real_centers=real_centers)


def scan_retest_short(symbol: str, df: pd.DataFrame, rules: dict | None = None,
                      cfg: dict | None = None, real_centers: list | None = None) -> dict | None:
    """做空鏡像：同一套判定在上下翻轉的 K 線上跑，結果取負還原。閾值與權重不改。
    規則 2/3 也在鏡像幀上對稱套用（雙頂在翻轉幀上就是「雙底」，頸線 = 兩頂之間
    的最低 Low 取負；「向上突破頸線」在鏡像幀 = 真實幀的「向下跌破頸線」）。"""
    d = df.dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(d) < 120:
        return None
    return _scan_on_clean(symbol, mirror_bars(d), flip=True, liq_df=d, rules=rules, cfg=cfg,
                          real_centers=real_centers)


def _eval_base(symbol: str, d, i, atr, ch, asc, zp, bs, flip: bool = False, liq_df=None,
               rules: dict | None = None, cfg: dict | None = None,
               chan_centers: list | None = None, chan_params: dict | None = None):
    '''在「給定這一对腳」的前提下走完整判定；不成立返回 None。'''
    rules = rules or resolve_rules(cfg)
    _fp = feet_params(cfg)
    _li, _lj = int(bs['feet'][0][0]), int(bs['feet'][1][0])
    _neck, _neck_idx = neckline_level(d, _li, _lj, 'bottom')
    _atr14 = (atr_series(d, _fp['atr_period'])
              if (rules['prior_level'] or rules['pattern_completed']) else None)

    def _a14_at(ix):
        if _atr14 is None or ix is None or ix >= len(_atr14) or not np.isfinite(_atr14[ix]):
            return float(atr)          # 算不出 ATR14 時退回傳入的 ATR（不放松條件）
        return float(_atr14[ix])

    neck_reclaimed = False
    # 防線二【課】：頸線（兩腳之間最高點）比兩腳均價深超過 neck_max_depth_* → 跨結構配對，不作數
    if rules.get('neck_depth') and not neck_depth_ok(
            _neck, float(d['Low'].iloc[_li]), float(d['Low'].iloc[_lj]), _a14_at(_lj),
            _fp['neck_max_depth_pct'], _fp['neck_max_depth_atr']):
        return None
    if rules['neck_invalidate']:
        # 規則 3（已被突破過的雙底一律失效）：在形態自身的破底日（不含）之前，
        # 收盤已越過「兩腳之間的中間高點＝頸線」break_invalid_pct%（用 |頸線| 算容差，
        # 因此在做空鏡像幀上也等價真實幀的「收盤跌破頸線 N%」），
        # 或連續 break_invalid_streak 根收盤在頸線另一側 → 該雙底作廢（不進榜、不画線）。
        # 規則 8（pattern_completed_invalidates）：突破之後又收回到未完成側 → 形態沒走完，保留，
        # 記 detail.neck_reclaimed=true（label 也會標出）。
        # 加嚴版（neck_all_candidates，預設開）：兩腳之間每一條候選頸線都要過規則 3，
        # 不只看「兩腳之間最高點」那一條 → 跨過已破頸線的配對一律不作數。
        _necks = (neckline_candidates(d, _li, _lj, 'bottom', mode=_fp['neck_candidate_mode'])
                  if rules.get('neck_all_candidates') else [_neck])
        # 防線三【課】：兩腳之間的反彈高點若比左腳之前的擺動高點還高 → 該 W 的頸線早被穿越，
        # 兩個腳是跨結構配對（做空側在鏡像幀上對稱等價）。
        if rules.get('neck_prev_structure'):
            _pv = prev_structure_level(d, _li, 'bottom')
            if _pv is not None and not neck_vs_prev_structure_ok(
                    _neck, _pv[1], 'bottom', neck_prev_tol(_pv[1], _fp['invalid_pct'])):
                return None
        _bad, _why, _bad_neck, _rec = neck_any_broken(
            d, _necks, int(i), 'bottom',          # 終點＝回踩/回抽信號根
            _fp['invalid_pct'], _fp['invalid_streak'], _fp['invalid_lookback'],
            allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
            atr=_a14_at(_lj), start_idx=_li)     # 起點＝左腳（形態自身起點，非整個 24mo 切片）
        if _bad is not None and not _rec:
            return None
        neck_reclaimed = bool(_rec)
    # 規則 10（2026-12-04 使用者口徑）：兩腳價位帶本身在形態完成後不得被收盤擊穿——
    # 翻回日（reclaim_idx，含 2B 同根）之後到信號根之間，若連續 invalid_streak 根
    # 收盤低於 zone_low×(1−invalid_pct%)（鏡像幀上＝真實雙頂被收盤上破同幅），
    # 雙底/雙頂已被打破 → 該配對作廢，改試更低/更新的配對。
    # 動機：ESLT 2026-11（10-14/11-04 對被 11-24/11-25 收盤 660.8/662.0 擊穿 −4~5%）、
    #       PTGX（135.62 下沿被 9 根收盤擊穿）、TXN（279 區間被 9–10 月反覆穿插）均屬此類。
    # 規則 3 查的是「頸線」被穿越；此閘查的是「兩腳水準帶」自身，鏡像幀自動對稱。
    if rules.get('zone_hold') and not rules.get('legacy'):
        _zl = float(bs['zone_low'])
        if _zl != 0:
            _pct9 = float(_fp['invalid_pct']) / 100.0
            _deep9 = float(_fp.get('zone_deep_pct', 3.0) or 0.0) / 100.0
            _stk9 = max(1, int(_fp['invalid_streak']))
            _closes9 = d['Close'].astype(float).to_numpy()
            _run9 = 0
            for k9 in range(int(bs['reclaim_idx']) + 1, int(i) + 1):
                _mag9 = (_zl - float(_closes9[k9])) / abs(_zl)
                if _deep9 > 0 and _mag9 > _deep9:
                    return None   # 單根深擊穿（≥3%）即作廢
                if _mag9 > _pct9:
                    _run9 += 1
                    if _run9 >= _stk9:
                        return None
                else:
                    _run9 = 0
    pb = prior_break_exists(d, bs, ch, i, flip=flip)
    if pb is None:
        return None
    top = stage_top(d, max(pb, bs['reclaim_idx']), i, atr)
    if top is None:
        return None
    leg_high = float(d['High'].iloc[top])
    leg_low = float(min(bs['zone_low'], float(np.nanmin(d['Low'].iloc[bs['break_idx']:top + 1]))))
    if leg_high <= leg_low:
        return None
    fib618 = leg_high - (leg_high - leg_low) * FIB
    # 獵人 F9 口徑的回踩深度（2026-11-17）：早算一次，因為**要參與加分**。
    pb_depth, pb_band = hunt_pb_depth(d, top, i, leg_high, leg_low)
    pb_bars_ratio = round((i - top) / max(top - int(bs['break_idx']), 1), 2)
    # ---- 支撐水平 ----
    flat = flat_region_before(d, bs['break_idx'], flip=flip)
    # 箱體品質閘（2026-12-03，使用者口徑）：明顯不是箱體的「破底前橫盤區」**不能當成條件**
    # （FSS 21.5%、SLG 25.5%、TXN 19.8%、FIVE 36.0% 那種落差是趨勢段，不是箱體）。
    # 過不了閘門 → flat 视为不存在：不進 levels（flat_top）、不進 zone 共振、不畫 rect；
    # 其他條件（fib 0.618、前高前低、籌碼帶、縮量…）仍照常判定，符合照樣上榜。
    # legacy 逐欄對照路徑不受影響；`box_count_in_rules: false` 可退回舊行為。
    if flat is not None and not rules.get('legacy') and bool(rules.get('box_count_in_rules', True)):
        from core import box_geom as _bg
        try:
            _Hb = d['High'].astype(float).to_numpy()
            _Lb = d['Low'].astype(float).to_numpy()
            _Cb = d['Close'].astype(float).to_numpy()
            _end = max(0, int(bs['break_idx']) - 1)
            _q = _bg.tight_box(_Hb, _Lb, _Cb, _end, rules,
                               dirn="resistance" if flip else "support")
        except Exception:
            _q = None
        if _q is None:
            flat = None
    levels = {}
    if zp:
        levels['chip_mid'] = zp['mid']
        levels['chip_top'] = zp['hi']
    if flat:
        # 橫向區上沿：回踩落在這裡算命中，並參與「同時命中」共振
        levels['flat_top'] = flat['hi']
    levels['fib618'] = fib618
    levels['prior_high'] = leg_high          # 注意：這是**本段見頂價**（=stage_top）
    _lbk = (bs.get('left_box') or {})
    if _lbk.get('kind') == 'peak':
        # 2026-12-16：兩腳之間被升穿的那個階段頂，回踩到它也算支撐（與箱體同權）
        levels['pre_peak'] = float(_lbk['hi'])
    elif _lbk.get('hi') is not None:
        # 2026-12-16：破底翻繞過的那塊箱體，回踩到它的**上沿**同樣算支撐共振
        #   （PANW 11-25 回踩 0.477，0.5 位 334.26，箱頂 332.89 差 0.41%）
        levels['left_box_hi'] = float(_lbk['hi'])
        if _lbk.get('lo') is not None:
            levels['left_box_lo'] = float(_lbk['lo'])
    if asc:
        levels['asc_trendline'] = asc['line_now']
    HIGHW = d['High'].astype(float).to_numpy()

    def was_above(k: int, z: float) -> bool:
        s0 = max(0, k - CHIP_LOOKBACK)
        return k > s0 and float(np.nanmax(HIGHW[s0:k])) >= z + CHIP_FROM_ABOVE_ATR * atr
    hit = None
    _px_now = float(d['Close'].astype(float).to_numpy()[i])
    # 2026-12-18 使用者：纏論中樞中軸當支撐。挑「價格在中樞內或之上、中軸在下方且不遠」的
    # 那一層（見 core/chan_levels.pick_support），加進 levels 就會自動進入共振計數與
    # 「回踩是否真的到位」的判定，不用另外寫一套命中邏輯。
    _cm = None
    if chan_centers:
        try:
            from core import chan_levels as _clv
            _cm = _clv.pick_support(chan_centers, _px_now, atr, chan_params or {})
        except Exception:
            _cm = None
        if _cm is not None:
            # 2026-12-18 使用者：用「框的下沿」當共振水平（chan_mid.level 可切 zd/mid/zg）
            levels['chan_mid'] = float(_cm['p'])
    if _px_now < bs['zone_high'] - FLIP_HOLD_ATR * atr:
        return None
    # 鏡像：這條是「現價離階段頂不能超過 MAX_DROP_FROM_TOP」的比例判據，負價格幀上乘數必須
    # 從 (1-0.25) 翻成 (1+0.25)。
    _drop_mult = (1.0 + MAX_DROP_FROM_TOP) if flip else (1.0 - MAX_DROP_FROM_TOP)
    if top is not None and _px_now < leg_high * _drop_mult:
        return None
    k_floor = top + 1 if TRIGGER_MAX_AGE <= 0 else max(top + 1, i - TRIGGER_MAX_AGE)
    for k in range(i, k_floor - 1, -1):
        lv = float(d['Low'].iloc[k])
        near_all, near_tight = [], []
        CLOSES = d['Close'].astype(float).to_numpy()
        now_c = float(CLOSES[i])
        for kind, z in levels.items():
            if abs(lv - z) / atr > NEAR_ZONE_ATR:
                continue
            # 箱體／中樞中軸：必須是「先在上方、回落才觸及」，否則這條水平不是支撐
            if (kind.startswith('chip') or kind.startswith('chan_mid')
                    or kind == 'flat_top') and not was_above(k, z):
                continue
            # 支撐必須**仍然成立**：今天的收盤不能已經跌穿該水平超過 SUPPORT_BROKEN_ATR×ATR。
            if now_c < z - SUPPORT_BROKEN_ATR * atr:
                continue
            dist = abs(lv - z) / atr
            near_all.append((dist, kind, z))
            if dist <= ZONE_ATR:
                near_tight.append((dist, kind, z))
        pool = near_tight or near_all
        if pool and pool[0][0] > HIT_MAX_DIST_ATR:
            continue          # 最近的水平也超過 HIT_MAX_DIST_ATR → 沒真到位
        if pool:
            pool.sort()
            dist, kind, z = pool[0]
            hit = {'k': k, 'zone': z, 'kind': kind, 'dist': dist, 'tight': bool(near_tight),
                   'hits': sorted([(dd, kk) for dd, kk, _ in pool], key=lambda x: x[0])}
            if _cm is not None:
                hit['chan_mid'] = _cm
            break
    if not hit:
        return None
    # ---- ②③ 2026-12-16 使用者口徑 ----
    #   ② 打破左箱體之後回調到 0.618：回撤深度須落在 0.50–0.70，且 0.618 處左邊要有
    #      箱體或支撐（不能只有 fib 線自己）。
    #   ③ 日線級別只有「前兩次」觸碰 0.618 才出訊號，第三次及以後一律不出（做空鏡像同理）。
    _pr2 = pb_rules(cfg)
    _fib_ord = None
    _retr2 = None
    _diag2 = bool((cfg or {}).get('diag'))
    if not rules.get('legacy'):
        _kk = int(hit['k'])
        # 2026-12-16（做空鏡像）：鏡像幀上的「回調」是向上反抽，量到的是 High，
        # 回撤深度改由下往上算（(High_k − leg_low)/span），與做多口徑完全對稱。
        _span2 = float(leg_high) - float(leg_low)
        if flip:
            _ext_k = float(d['High'].iloc[_kk])
            _retr2 = (_ext_k - float(leg_low)) / _span2 if _span2 > 0 else None
        else:
            _ext_k = float(d['Low'].iloc[_kk])
            _retr2 = (float(leg_high) - _ext_k) / _span2 if _span2 > 0 else None
        if _pr2['fib_support_rule']:
            _rmin = float(_pr2['fib_low_min_retr'])
            _rmax = float(_pr2['fib_low_max_retr'])
            # 2026-12-16 使用者：0.5 回撤如果能同時獲得「前高或箱體」的支撐共振，也算成立。
            #   → 回撤 0.45–0.50 之間時，改看 0.5 位有沒有支撐（PANW 11-25：0.477，
            #     0.5 位 335.64，箱頂 332.89 只差 0.8%）
            _rsoft = float(_pr2.get('fib_low_min_retr_confluence', 0.45))
            if _retr2 is None or _retr2 > _rmax or _retr2 < min(_rmin, _rsoft):
                _pb_diag(_diag2, symbol, 'retr', retr=_retr2)
                return None      # 回撤不到下限或超過 0.7 → 不是回調買
            _fib_used = float(fib618)
            if _retr2 < _rmin:
                # 0.5 位：做多＝由頂往下量；做空鏡像＝由底往上量（span 不變，位置對稱）
                _fib_used = (float(leg_low) + 0.5 * float(_span2)) if flip else \
                            (float(leg_high) - 0.5 * float(_span2))
                hit['fib_anchor'] = 0.5
            _sup2 = [float(z) for kk, z in levels.items()
                     if kk != 'fib618' and z is not None]
            _tol2 = float(_fib_used) * float(_pr2['fib_support_tol_pct']) / 100.0
            if not any(abs(z - _fib_used) <= abs(_tol2) for z in _sup2):
                _pb_diag(_diag2, symbol, 'fib_support', fib=_fib_used, sup=len(_sup2))
                return None      # 該 fib 位左邊沒有箱體/支撐，只有 fib 自己
        _tmax = int(_pr2['fib_touch_max'])
        if _tmax > 0:
            _fib_ord = fib_touch_ordinal(d, top, i, _fib_used,
                                         float(_pr2['fib_touch_band_pct']), flip=flip)
            if _fib_ord < 1 or _fib_ord > _tmax:
                _pb_diag(_diag2, symbol, 'touch_ord', ord=_fib_ord)
                return None      # 第 3 次（含）以後觸碰 0.618 → 不再出訊號
    prior_touches = prior_touches_before_break = 0
    if rules['prior_level']:
        # 規則 6（F7：實測唯一有區分力的單一條件，+42.6pp）：
        # 回踩（做空＝回抽）的那條水準必須是**先決**支撐／阻力 ——
        #   ① 觸發根之前至少 prior_level_touches 次「觸及且守住」（容差 prior_level_tol_atr×ATR14，
        #      相鄰兩次至少相隔 prior_level_touch_gap 根）；
        #   ② 其中至少一次发生在**破底日之前**（水平不是這段回踩自己造出來的）。
        # 做空在鏡像幀上跑，'support' 在鏡像空間 = 真實的壓力位，語意自動對稱。
        _lvl = float(hit['zone'])
        _a14h = _a14_at(int(hit['k']))
        prior_touches = prior_level_touch_count(d, _lvl, int(hit['k']), 'support', _a14h,
                                                _fp['prior_tol_atr'], _fp['prior_touch_gap'])
        prior_touches_before_break = prior_level_touch_count(
            d, _lvl, int(bs['break_idx']), 'support', _a14h,
            _fp['prior_tol_atr'], _fp['prior_touch_gap'])
        if prior_touches < _fp['prior_touches'] or prior_touches_before_break < 1:
            return None
    if rules['pattern_completed'] and _neck is not None:
        # 規則 8 位置判據：回踩（回抽）那根**與觸發根（今天）**的收盤都必須仍在形態未完成那一側。
        # 做多 = 雙底 → 收盤須 ≤ 頸線 + 0.5×ATR14；ATR14 錨在**右腳**（與規則 2/3 同一把尺，
        # 不用觸發根的 ATR，否則突破當日的寬 ATR 會把已走完的形態放進來）。
        # 做空在鏡像幀上跑，同一句式自動等於真實幀的「收盤須 ≥ 頸線 − 0.5×ATR14」。
        _tol8 = 0.5 * _a14_at(_lj)
        for _ix in (int(hit['k']), int(i)):
            _px = float(d['Close'].iloc[_ix])
            if not signal_on_open_side(_px, _neck, 'bottom', _tol8):
                return None
    deep = too_deep(d, i, hit['k'], top, bs['break_idx'], leg_high, leg_low, atr, flip=flip)
    if deep:
        return None
    # ---- 質量預篩：10 條風險標記，只留 nflag <= NFLAG_MAX ----
    nflag, flag_names, flag_vals = risk_flags_at(d, int(hit['k']), bs, top, atr, int(hit['k']),
                                                 flip=flip)
    if nflag > NFLAG_MAX:
        return None
    # ---- 雙均線口徑的測量字段（**不進分、不做淘汰**）；用真實幀算。----
    _ma = ma_overlay_fields(liq_df if liq_df is not None else d, int(hit['k']), atr, flip=flip)
    D = d['Date']
    LEVEL_W = {'asc_trendline': 13.0, 'fib618': 10.0, 'flat_top': 10.0,
               'chip_mid': 7.0, 'chip_top': 7.0, 'prior_high': 5.0,
               # 2026-12-18：纏論中樞中軸（籌碼密集區）—— 結構區，比量價帶稍低、
               # 比前高稍高；權重可在 config 的 chan_mid.bonus 覆寫。
               'chan_mid': float((chan_params or {}).get('bonus', 6.0))}
    CONF_BONUS = {1: 0.0, 2: 10.0, 3: 16.0, 4: 22.0, 5: 28.0}
    score = 25.0
    prox = (1.0 if hit['dist'] <= 0.3 else 0.8 if hit['dist'] <= 0.6
            else 0.6 if hit['dist'] <= 0.9 else 0.4 if hit['dist'] <= 1.2 else 0.2)
    conf = [kk for dd, kk in hit['hits'] if dd <= ZONE_ATR]
    for a, b in (('chip_mid', 'chip_top'),):
        if a in conf and b in conf:
            conf.remove(b)                     # 同一箱體的兩條邊 → 只計一次
    score += sum(LEVEL_W.get(kk, 4.0) for kk in conf) * prox
    score += CONF_BONUS.get(min(len(conf), 5), 0.0)
    if asc:                                    # 上升支撐線：觸點跨越多，越準 → 分越高
        score += (8.0 if asc['touch_months'] >= 4 else 5.0 if asc['touch_months'] == 3 else 2.0)
    if ch is not None:                         # 打破下降趨勢線 = 結構確認（不是回踩支撐）
        closes_ = d['Close'].astype(float).to_numpy()
        brs = [j for j in range(max(bs['reclaim_idx'], 0), i + 1)
               if closes_[j] > float(ch['line_abs'][j])]
        if brs:
            score += 8.0 if (i - brs[-1]) <= 30 else 3.0
    if flat:
        # 破底是否真的「打破了一個橫向區」：跌破處要比區下沿再深 5% 以上（相對區高）
        deep_low = float(np.nanmin(d['Low'].iloc[bs['break_idx']:i + 1]))
        pen = (float(flat['lo']) - deep_low) / max(flat['height'], 1e-9) * 100.0
        if pen > 5.0:
            score += 10.0
        else:
            score += 4.0
        flat_pen_pct = round(pen, 1)
    else:
        flat_pen_pct = None
    bbv = flag_vals.get('bear_bull_body')
    if bbv is not None and np.isfinite(bbv):
        score += 8.0 if bbv <= 1.0 else (4.0 if bbv <= 1.6 else 0.0)
    elif flag_vals.get('all_bear_pullback'):
        if ALL_BEAR_MODE == 'penalty':
            score -= 8.0
        elif ALL_BEAR_MODE == 'bonus':
            score += 6.0
    age = i - int(hit['k'])
    score += (6.0 if age <= 5 else 3.0 if age <= 15 else 0.0 if age <= 30
              else -8.0 if age <= 60 else -14.0)   # 到位但很舊的信號要扣分
    # ---- 底部時長 / 位置 / 組合加分（只加到分數，**不進 conf**）----
    base_span, base_pos, n_ref_bars = base_span_pos(d, bs['feet'], int(hit['k']))
    bump_s = span_bump(base_span)
    bump_p = pos_bump(base_pos)
    bump_x = combo_bump(base_span, base_pos)
    score += bump_s + bump_p + bump_x
    # ---- 回踩夠深加分（pb_depth >= 0.618 → +PB_DEPTH_BONUS；不進 conf、不改觸發）----
    if pb_depth is not None and pb_depth >= HUNT_DEPTH_GOOD_LO:
        score += PB_DEPTH_BONUS
    # ---- 做空 ∧ 200 天線加分（**默認關**：0/0）----
    if flip and _ma.get('sma200_dist_atr') is not None and _ma['sma200_dist_atr'] < 0:
        if S200_SHORT_BELOW_BONUS:
            score += S200_SHORT_BELOW_BONUS
        if S200_SHORT_NEAR_BONUS and abs(_ma['sma200_dist_atr']) <= S200_NEAR_ATR:
            score += S200_SHORT_NEAR_BONUS
    # ---- 做空 ∧「第 N 次回抽接近 200 天線」（減法版；0.0 = 整條關）----
    s200_touch = None
    if flip:
        _real_touch = liq_df if liq_df is not None else d
        s200_touch = s200_touch_count(_real_touch, int(hit['k']), flip=(liq_df is None))
        if s200_touch is not None and s200_touch >= S200_TOUCH_PENALTY_FROM and S200_TOUCH_PENALTY:
            score += S200_TOUCH_PENALTY
    # ---- 「腿高」硬門檻：leg_atr < LEG_MIN_ATR → 這段根本沒有像樣的行情，不做 ----
    leg_atr = (float(leg_high) - float(leg_low)) / atr
    if LEG_MIN_ATR and leg_atr < LEG_MIN_ATR:
        return None
    # ---- 回調段速度 vs 前面上漲段速度、回調段量能（**不進分數**）----
    closes_all = d['Close'].astype(float).to_numpy()
    seg = [s for s in ((bs['break_idx'], top, 'leg'), (top, hit['k'], 'pull')) if s[1] > s[0] >= 0]
    spd = {}
    for a0, b0, nm in seg:
        span = b0 - a0
        if span <= 0:
            continue
        a1 = max(a0, b0 - SPEED_WINDOW)               # 用近 N 根窗口，避免早期橫盤稀釋斜率
        dp = closes_all[b0] - closes_all[a1]
        spd[nm] = abs(dp) / (b0 - a1) / atr if b0 > a1 else 0.0
    up_spd, pull_spd = spd.get('leg', 0.0), spd.get('pull', 0.0)
    speed_ratio = round(pull_spd / up_spd, 2) if up_spd > 0 else None   # <1 = 回調比上漲慢
    vols_all = d['Volume'].astype(float).to_numpy() if 'Volume' in d.columns else None
    vol_ratio = None
    if vols_all is not None:
        pa = [x for x in vols_all[top + 1:hit['k'] + 1] if np.isfinite(x) and x > 0]
        ua = [x for x in vols_all[max(0, bs['break_idx']):top + 1] if np.isfinite(x) and x > 0]
        la = [x for x in vols_all[max(0, i - 60):i + 1] if np.isfinite(x) and x > 0]
        if pa and ua:
            vol_ratio = round(float(np.mean(pa)) / float(np.mean(ua)), 2)   # <1 = 回調段縮量
        if pa and la:
            pull_vol_vs_60d = round(float(np.mean(pa)) / float(np.mean(la)), 2)
        else:
            pull_vol_vs_60d = None
    else:
        pull_vol_vs_60d = None
    stop = float(min(bs['zone_low'], np.nanmin(d['Low'].iloc[bs['break_idx']:i + 1])))
    rng = float(d['High'].iloc[hit['k']]) - stop
    # ---- 獵人口徑的描述字段（只測量、不進 conf、不進分數、不做淘汰）----
    px_i = float(d['Close'].astype(float).to_numpy()[i])
    _fzs = forbidden_zones(d, i)
    fz_same, fz_opp, fz_dist, fz_age = fz_stats(_fzs, float(d['Low'].iloc[hit['k']]))
    _b2b = pre_fake_break(d, int(bs['break_idx']), i, atr)
    _tz = hunt_target_zone(levels, px_i, atr)
    trig_dt = pd.Timestamp(D.iloc[hit['k']].date())
    event_dt = pd.Timestamp(D.iloc[bs['reclaim_idx']].date())
    confirm_dt = pd.Timestamp(D.iloc[pb].date())
    windows: list = []
    try:
        pts = []
        for kk in range(top + 1, i + 1):
            lvk = float(d['Low'].iloc[kk])
            if abs(lvk - hit['zone']) <= NEAR_ZONE_ATR * atr:
                pts.append({'idx': int(kk), 'price_level': lvk})
        if pts:
            windows = lib.build_recent_windows(d, pts, bullish=True)
            # 流動性帶按「近 20 日平均成交額」分檔：公式是 Close×Volume，必須用**真實**價格，
            # 所以鏡像幀時傳真實幀 liq_df（兩幀的行位置與日期完全一致）。
            windows = lib.add_liquidity_band_to_windows(
                liq_df if liq_df is not None else d, windows) or windows
    except Exception:
        windows = []
    pullback_dt = pd.Timestamp(windows[-1]['representative_date']) if windows else trig_dt
    if flip:
        # 觸發那根的區間：鏡像幀 High = −真實Low、Low = −真實High → 取負並對調才是真實區間。
        zone_text = '%.2f-%.2f' % (-float(d['High'].iloc[hit['k']]), -float(d['Low'].iloc[hit['k']]))
    else:
        zone_text = '%.2f-%.2f' % (float(d['Low'].iloc[hit['k']]), float(d['High'].iloc[hit['k']]))
    row = {'symbol': symbol,
            'pattern': ('破底翻回踩提醒' if not flip else                        ('假突破回抽提醒（做空）' if rules.get('rename_terms', True)
                         else '破顶翻回抽提醒（做空镜像）')),
            'direction': '做多' if not flip else '做空',
            'zone': zone_text,
            'event_date': event_dt.strftime('%Y-%m-%d'),
            'confirm_date': confirm_dt.strftime('%Y-%m-%d'),
            'pullback_date': pullback_dt.strftime('%Y-%m-%d'),
            'price': round(float(d['Close'].iloc[i]), 2),
            'volume_feature': '缩量整理' if hit['tight'] else '量平/放量',
            'slowdown_feature': '踩线未破' if hit['kind'] == 'asc_trendline' else '破线收回',
            'recent_windows': windows,
            '_sort_pullback': pullback_dt, '_sort_event': event_dt, '_sort_confirm': confirm_dt,
            'trigger_date': str(D.iloc[hit['k']].date()), 'trigger_idx': int(hit['k']),
            'zone_level': round(hit['zone'], 4), 'zone_kind': hit['kind'],
            'tight': hit['tight'], 'dist_atr': round(hit['dist'], 2),
            'bottom_left': str(D.iloc[bs['feet'][0][0]].date()),
            'bottom_right': str(D.iloc[bs['feet'][1][0]].date()),
            'zone_low': round(bs['zone_low'], 4), 'zone_high': round(bs['zone_high'], 4),
            'break_date': str(D.iloc[bs['break_idx']].date()),
            'reclaim_date': str(D.iloc[bs['reclaim_idx']].date()),
            'prior_break_date': str(D.iloc[pb].date()),
            'stage_top_date': str(D.iloc[top].date()), 'stage_top': round(leg_high, 4),
            'fib618': round(fib618, 4),
            'fib_touch_ord': _fib_ord,
            'pull_retr': _roundv(_retr2, 3),
            'trendline_now': None if not ch else round(float(ch['line_now']), 4),
            'trendline_top_date': None if not ch else str(D.iloc[ch['top_i']].date()),
            'atr': round(atr, 4),
            'hit_levels': '+'.join(conf), 'hit_confluence': len(conf),
            # 共振池上限（hit_confluence_max）與 chan_mid* 都改到下面 legacy 判斷後才寫：
            # legacy 逐欄對照不能多欄位
            # 底部時長/位置（加分依據；不進共振，所以 conf 計數不變）
            'base_span_bars': int(base_span), 'base_pos_in_range': _roundv(base_pos, 3),
            'ref_bars': int(n_ref_bars),
            'bump_span': bump_s, 'bump_pos': bump_p, 'bump_combo': bump_x,
            'touch_kind': hit['kind'],
            'bars_since_touch': int(i - hit['k']), 'flat_pen_pct': flat_pen_pct,
            'all_bear_pullback': bool(flag_vals.get('all_bear_pullback')),
            'nflag': int(nflag), 'risk_flags': '+'.join(flag_names) if flag_names else '',
            'risk_flags_shown': '+'.join(flag_vals.get('_flags_all') or []),
            'bear_bull_body': _roundv(bbv), 'ma50_slope60_pct': _roundv(flag_vals.get('ma50_slope60_pct')),
            'vol_trend': _roundv(flag_vals.get('vol_trend')), 'leg_gain_pct': _roundv(flag_vals.get('leg_gain_pct')),
            'rsi14': _roundv(flag_vals.get('rsi14')), 'ret60_pct': _roundv(flag_vals.get('ret60_pct')),
            'up_speed_atr': round(up_spd, 3), 'pullback_speed_atr': round(pull_spd, 3),
            'speed_ratio': speed_ratio, 'pull_vol_ratio': vol_ratio,
            'pull_vol_vs_60d': pull_vol_vs_60d,
            'prior_high_level': round(leg_high, 4),
            'chip_mid': None if not zp else round(zp['mid'], 4),
            'chip_top': None if not zp else round(zp['hi'], 4),
            'chip_lo': None if not zp else round(zp['lo'], 4),
            'flat_before_break': bool(flat), 'flat_lo': None if not flat else round(flat['lo'], 4),
            'flat_hi': None if not flat else round(flat['hi'], 4),
            'flat_height': None if not flat else round(flat['height'], 4),
            'flat_break_depth_pct': None if not flat else round((float(flat['lo']) - float(np.nanmin(d['Low'].iloc[bs['break_idx']:i + 1]))) / flat['height'] * 100, 1),
            # 口徑：今收 >= **破底日前一根的高點**（不是"收復真前高"）
            'reclaimed_prior_high': bool(float(d['Close'].iloc[i]) >= float(d['High'].iloc[max(0, int(pb) - 1)])),
            'stop': round(stop, 4),
            'target_618': round(float(d['Close'].iloc[i]) + 0.618 * rng, 4),
            'target_full': round(float(d['Close'].iloc[i]) + rng, 4),
            # 獵人口徑（描述性；不參與分數、不參與淘汰）
            'pb_depth': pb_depth, 'pb_band': pb_band, 'pb_bars_ratio': pb_bars_ratio,
            # 本段腿高 ÷ ATR
            'leg_atr': _roundv(leg_atr, 2),
            # 雙均線口徑測量（只描述，不進分）
            'ma_spread_pct': _ma['ma_spread_pct'], 'ded_headroom_20': _ma['ded_headroom_20'],
            'ded_headroom_60': _ma['ded_headroom_60'], 'ded_below_frac_20': _ma['ded_below_frac_20'],
            'clock_band': _ma['clock_band'], 'clock_g250': _ma['clock_g250'],
            'px_vs_sma200_pct': _ma['px_vs_sma200_pct'], 'sma200_dist_atr': _ma['sma200_dist_atr'],
            # 做空側「第幾次回抽接近 200 天線」
            's200_touch_count': s200_touch,
            'fz_same_touch': int(fz_same), 'fz_opp_touch': int(fz_opp),
            'fz_dist_zone': fz_dist, 'fz_age_bars': fz_age,
            'pre_2b_bars': None if _b2b is None else int(i - _b2b),
            'target_zone': None if _tz is None else round(_tz, 4),
            'rr_ext618': hunt_rr(px_i, stop, px_i + 0.618 * rng),
            'rr_ext100': hunt_rr(px_i, stop, px_i + rng),
            'rr_money_zone': hunt_rr(px_i, stop, _tz),
            'last_close': round(float(d['Close'].iloc[i]), 4), 'score': round(score, 1)}
    if not rules.get('legacy'):
        # 2026-12-19（與美股版同口徑）：中樞水平＋共振池上限，只在 production 寫。
        # 上限用 bool(chan_centers)：只「算過但 0 個合格中樞」時分母仍是 5，不會出現 5/6。
        row['hit_confluence_max'] = 6 if chan_centers else 5
        # 2026-12-18：纏論中樞的水平（與 hit_levels 的 'chan_mid' 同一條水平）。
        # chan_mid 存的是「被選中的那一條」＝預設框的下沿 ZD（level 可切 mid/zg）。
        row['chan_mid'] = None if not hit.get('chan_mid') else round(float(hit['chan_mid']['p']), 4)
        row['chan_mid_kind'] = None if not hit.get('chan_mid') else str(hit['chan_mid'].get('kind') or 'zd')
        row['chan_mid_zg'] = None if not hit.get('chan_mid') else round(float(hit['chan_mid']['zg']), 4)
        row['chan_mid_zd'] = None if not hit.get('chan_mid') else round(float(hit['chan_mid']['zd']), 4)
        row['chan_mid_from'] = None if not hit.get('chan_mid') else str(hit['chan_mid']['sdt'])
        row['chan_mid_to'] = None if not hit.get('chan_mid') else str(hit['chan_mid']['edt'])
        row['chan_mid_units'] = None if not hit.get('chan_mid') else int(hit['chan_mid']['units'])
        row['chan_mid_level'] = None if not hit.get('chan_mid') else int(hit['chan_mid']['level'])
        row['chan_mid_width_pct'] = None if not hit.get('chan_mid') else float(hit['chan_mid']['width_pct'])
        row['chan_mid_age_bars'] = None if not hit.get('chan_mid') else int(hit['chan_mid'].get('age_bars') or 0)
    if rules['split_2b']:
        # production 才寫（legacy 的 88 欄欄位集必須與原倉一致）
        row['signal_kind'] = bs.get('signal_kind')
        row['reclaim_bars'] = int(bs.get('reclaim_bars') or 0)
    if rules['split_2b'] and not rules.get('legacy') and bs.get('left_box'):
        _lb = bs['left_box']                     # ① 被「翻回來」打破的左邊平台
        _fts = bs.get('feet') or []
        if len(_fts) >= 2:
            # 兩腳日期（核對「箱體是否夾在兩腳之間、連著右腳」用；看板也拿它畫點）
            row['foot_l_date'] = str(D.iloc[int(_fts[0][0])].date())
            row['foot_r_date'] = str(D.iloc[int(_fts[1][0])].date())
        if _lb.get('kind') == 'peak':
            # ①-b：兩腳之間被升穿的階段性頂部（沒有合格小箱體時的替補）
            row['pre_peak_hi'] = round(float(_lb['hi']), 4)
            row['pre_peak_date'] = str(_lb['date'])
            row['pre_peak_cap'] = round(float(_lb['cap']), 4)
            _ft = (bs.get('feet') or [(None, None)])[0][0]
            row['left_box_foot'] = None if _ft is None else str(D.iloc[int(_ft)].date())
        else:
            row['left_box_bars'] = int(_lb['bars'])
            row['left_box_hi'] = round(float(_lb['hi']), 4)
            row['left_box_lo'] = round(float(_lb['lo']), 4)
            row['left_box_from'] = str(D.iloc[int(_lb['a'])].date())
            row['left_box_to'] = str(D.iloc[int(_lb['b'])].date())
            row['left_box_height_pct'] = float(_lb['height_pct'])
            # 2026-12-16：記下左腳日期，方便核對「箱體是否真的在雙腳之間／自左腳起算」
            _ft = (bs.get('feet') or [(None, None)])[0][0]
            row['left_box_foot'] = None if _ft is None else str(D.iloc[int(_ft)].date())
    if rules['prior_level']:
        row['prior_level_touches'] = int(prior_touches)
        row['prior_level_touches_before_break'] = int(prior_touches_before_break)
    if rules['pattern_completed']:
        row['neck_reclaimed'] = bool(neck_reclaimed)
        row['neckline'] = None if _neck is None else round(float(_neck), 4)
    if flip:
        # 判定與打分都在鏡像幀上算完後，把輸出還原成真實價格口徑（見 _unmirror_row）。
        return _unmirror_row(row)
    return row


# ---- 獵人口徑的測量函數（2026-11-17；只算描述字段，不參與判定/分數）----
def hunt_pb_depth(d: pd.DataFrame, top: int, i: int, leg_high: float, leg_low: float):
    '''回踩深度（獵人口徑）=（見頂價 − 見頂後到今天的最低 Low）/（見頂價 − 本段 leg 低點）。
    返回 (depth, band)；band ∈ shallow_lt618 / good_618_70 / tol_le73 / deep_gt73。'''
    if leg_high <= leg_low:
        return None, None
    lo_after = float(np.nanmin(d['Low'].iloc[top + 1:i + 1])) if i > top else float(d['Low'].iloc[i])
    depth = round(max((leg_high - lo_after) / (leg_high - leg_low), 0.0), 3)
    if depth > HUNT_DEPTH_TOL:
        band = 'deep_gt73'
    elif depth > HUNT_DEPTH_TREND_MAX:
        band = 'tol_le73'
    elif depth >= HUNT_DEPTH_GOOD_LO:
        band = 'good_618_70'
    else:
        band = 'shallow_lt618'
    return depth, band


def forbidden_zones(d: pd.DataFrame, i: int) -> list:
    '''禁區探測器（2026-11-17 晚**全相對**版）。
    三步判據（基準全是**停位段自身**陰陽燭的中位實體 mb / 中位振幅 mr）：
      ① 停位段：連續 FZ_AREA_MIN..FZ_AREA_MAX 根小陰陽燭，段內每根實體 <=FZ_SMALL_BODY×mb，
         段內總高低區間 <=FZ_FLAT_SPAN×mr（橫得住）；
      ② 緊跟一根大陰陽燭：實體 >=FZ_BIG_BODY×mb 且 振幅 >=FZ_BIG_RANGE×mr；
      ③ 大陰陽燭之後 FZ_FOLLOW_BARS 根內，同向位移 >=FZ_FOLLOW×mr。
    禁區 = 停位段的 [最低 Low, 最高 High]；觸區帶與失效都用 FZ_TOL_AREA×區高。'''
    out: list = []
    H = d['High'].astype(float).to_numpy()
    L = d['Low'].astype(float).to_numpy()
    O = d['Open'].astype(float).to_numpy()
    C = d['Close'].astype(float).to_numpy()
    for j in range(max(FZ_AREA_MIN + 1, i - FZ_LOOKBACK), i + 1):
        rng_j = H[j] - L[j]
        body_j = abs(C[j] - O[j])
        if rng_j <= 0 or body_j <= 0:
            continue
        up = C[j] > O[j]
        got = None
        for k in range(FZ_AREA_MIN, FZ_AREA_MAX + 1):
            a0 = j - k
            if a0 < 1:
                break
            seg = range(a0, j)
            bodies = [abs(C[q] - O[q]) for q in seg]
            rngs = [H[q] - L[q] for q in seg]
            mb = float(np.median(bodies))
            mr = float(np.median(rngs))
            if mb <= 0 or mr <= 0:
                continue
            if max(bodies) > FZ_SMALL_BODY * mb:
                continue                                   # 段內必須都是「小」陰陽燭/十字星
            if (max(H[q] for q in seg) - min(L[q] for q in seg)) > FZ_FLAT_SPAN * mr:
                continue                                   # 段要橫得住（相對自身波幅）
            if body_j < FZ_BIG_BODY * mb or rng_j < FZ_BIG_RANGE * mr:
                continue                                   # 大陰陽燭要相對大
            tgt = FZ_FOLLOW * mr
            ext = 0.0
            for t in range(j + 1, min(i, j + FZ_FOLLOW_BARS) + 1):
                ext = max(ext, (C[t] - C[j]) if up else (C[j] - C[t]))
            if ext < tgt:
                continue                                   # 後面沒接一段比较大的走勢
            zlo, zhi = float(min(L[q] for q in seg)), float(max(H[q] for q in seg))
            if zhi <= zlo:
                continue
            got = (zlo, zhi, mb, mr)
            break                                          # 取最短成立的停位段
        if got is None:
            continue
        zlo, zhi, mb, mr = got
        hgt = zhi - zlo
        expired = None
        for t in range(j + 1, i + 1):
            if up and C[t] < zlo - FZ_TOL_AREA * hgt:
                expired = t
                break
            if (not up) and C[t] > zhi + FZ_TOL_AREA * hgt:
                expired = t
                break
        if i - j > FZ_LIFE_BARS:
            continue                                       # 有效期外
        out.append({'kind': 'up' if up else 'down', 'lo': zlo, 'hi': zhi, 'height': hgt,
                    'mb': mb, 'mr': mr, 'created_i': int(j), 'age': int(i - j), 'expired': expired})
    return out


def fz_stats(zones: list, lv: float, want_up: bool = True):
    '''觸區統計（相對口徑）：返回 (同向觸區 0/1, 反向觸區 0/1,
    最近同向區離 lv 的距離÷**該區自身區高**, age)。已失效（expired）的區一律不算。'''
    same_t = opp_t = 0
    best = None
    for z in zones:
        if z['expired'] is not None:
            continue
        tol = FZ_TOL_AREA * z['height']
        inside = (z['lo'] - tol) <= lv <= (z['hi'] + tol)
        same = (z['kind'] == 'up') == bool(want_up)
        if inside:
            if same:
                same_t = 1
            else:
                opp_t = 1
        if same:
            dist = max(z['lo'] - lv, lv - z['hi'], 0.0) / z['height']
            if best is None or dist < best[0]:
                best = (dist, z['age'])
    return same_t, opp_t, (None if best is None else round(best[0], 2)), (None if best is None else int(best[1]))


def pre_fake_break(d: pd.DataFrame, brk_idx: int, i: int, atr: float, want_up: bool = True):
    '''前置假突破（hunter F1 / 2B 版）：在 [brk_idx−B2B_LOOK, brk_idx] 內是否存在一根
    「插穿前面 B2B_PRE_LOOK 根極值 >=B2B_PIERCE_ATR×ATR、但收市退回極值內側」的 bar。'''
    if not atr or atr <= 0:
        return None
    H = d['High'].astype(float).to_numpy()
    L = d['Low'].astype(float).to_numpy()
    C = d['Close'].astype(float).to_numpy()
    s = max(B2B_PRE_LOOK, brk_idx - B2B_LOOK)
    for j in range(s, min(brk_idx, i) + 1):
        s0 = max(0, j - B2B_PRE_LOOK)
        if j <= s0:
            continue
        if want_up:
            prior = float(np.nanmax(H[s0:j]))
            if H[j] >= prior + B2B_PIERCE_ATR * atr and C[j] < prior:
                return int(j)
        else:
            prior = float(np.nanmin(L[s0:j]))
            if L[j] <= prior - B2B_PIERCE_ATR * atr and C[j] > prior:
                return int(j)
    return None


def hunt_target_zone(levels: dict, px: float, atr: float, want_up: bool = True):
    '''打錢目標：levels 裡在現價同向前方 >=HUNT_TARGET_MIN_ATR×ATR 的**最近**一個水平。'''
    cands = []
    for v in levels.values():
        if v is None or not np.isfinite(v):
            continue
        if want_up and v >= px + HUNT_TARGET_MIN_ATR * atr:
            cands.append((v - px, v))
        elif (not want_up) and v <= px - HUNT_TARGET_MIN_ATR * atr:
            cands.append((px - v, v))
    return min(cands)[1] if cands else None


def hunt_rr(px: float, stop: float, target) -> float | None:
    '''計劃盈虧比 R:R = (target − px)/(px − stop)。幀內不變 → 比值無需還原。'''
    risk = px - stop
    if target is None or not np.isfinite(target) or risk <= 0 or target <= px:
        return None
    return round((target - px) / risk, 2)


# ---- 雙均線口徑的測量字段（2026-11-18：**只測量、不進分、不做門檻**）----
_TOUCH_CACHE = {}


def s200_touch_count(d, k, flip: bool = False):
    '''第幾次回抽接近 200 天線（真實價格口徑）。
      接近   = 該根 `High >= SMA200 − S200_TOUCH_NEAR_ATR×ATR` **且** `Close < SMA200`；
      第幾次 = 相鄰間隔 <= S200_TOUCH_GAP_BARS 根的接近歸為同一次回抽；返回第 k 根所在簇的序號。
    只用 <=k 的數據往前數簇 → 無前視。鏡像幀（flip=True）先把 Close/High/Low 取負還原。'''
    if d is None or k is None:
        return None
    k = int(k)
    if k < 0:
        return None
    key = (id(d), bool(flip), float(S200_TOUCH_NEAR_ATR), int(S200_TOUCH_GAP_BARS))
    ent = _TOUCH_CACHE.get(key)
    if ent is None or ent[0] is not d:
        if len(_TOUCH_CACHE) > 64:
            _TOUCH_CACHE.clear()
        C = d['Close'].astype(float)
        H = d['High'].astype(float)
        L = d['Low'].astype(float)
        if flip:                                   # 鏡像幀 → 還原真實價格口徑
            C, H, L = -C, -L, -H
        sm = C.rolling(MA_LONG).mean().to_numpy()
        pc = C.shift(1)
        tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
        av = tr.rolling(19).mean().to_numpy()
        cv, hv = C.to_numpy(), H.to_numpy()
        flags = np.zeros(len(cv), dtype=bool)
        for j in range(MA_LONG - 1, len(cv)):      # SMA250 要 250 根，之前無從判起
            if not (np.isfinite(sm[j]) and np.isfinite(av[j])):
                continue
            if cv[j] < sm[j] and hv[j] >= sm[j] - S200_TOUCH_NEAR_ATR * av[j]:
                flags[j] = True
        idx = np.where(flags)[0]
        cl = []
        if len(idx):
            a = p = int(idx[0])
            for x in idx[1:]:
                x = int(x)
                if x - p <= S200_TOUCH_GAP_BARS:
                    p = x
                else:
                    cl.append((a, p)); a = p = x
            cl.append((a, p))
        ent = (d, cl)
        _TOUCH_CACHE[key] = ent
    for i, (a, b) in enumerate(ent[1], 1):
        if a <= k <= b:
            return i
    return None


def ma_overlay_fields(real_d, k, atr, flip: bool = False):
    '''全部在**觸發根 k** 上量，用真實幀（鏡像幀上 200 天線與帶符號的斜率都不可比）。
    抵扣價按雙均線技能附錄 H.2：未來 h=1..N−1 根要被踢出 SMA(N) 窗口的收盤 = C[k−N+1 .. k−1]。'''
    out = {'ma_spread_pct': None, 'ded_headroom_20': None, 'ded_headroom_60': None,
           'ded_below_frac_20': None, 'clock_band': None, 'clock_g250': None,
           'px_vs_sma200_pct': None, 'sma200_dist_atr': None}
    if real_d is None or not atr or k < 0:
        return out
    C = real_d['Close'].astype(float).to_numpy()
    if k >= len(C):
        return out
    px = float(C[k])
    sgn = -1.0 if flip else 1.0                 # 鏡像幀上「順向」反過來
    if k + 1 >= 120:
        lines = []
        for N in (20, 60, 120):
            lines.append(float(np.mean(C[k - N + 1:k + 1])))          # SMA(N)
            a = 2.0 / (N + 1.0)
            e = float(C[0])
            for t in range(1, k + 1):
                e = e + a * (float(C[t]) - e)                          # EMA(N)，與探針同遞推
            lines.append(e)
        if px:
            out['ma_spread_pct'] = round((max(lines) - min(lines)) / abs(px) * 100.0, 2)
    for N, key in ((20, 'ded_headroom_20'), (60, 'ded_headroom_60')):
        if k - N + 1 >= 0:
            win = C[k - N + 1:k]
            out[key] = round(sgn * (px - float(win.max())) / atr, 2)
            if N == 20:
                out['ded_below_frac_20'] = round(float((sgn * (px - win) > 0).mean()), 3)
    if k - (MA_LONG - 1) >= 0:
        s200 = float(np.mean(C[k - (MA_LONG - 1):k + 1]))
        if s200 != 0.0:
            out['px_vs_sma200_pct'] = round((px - s200) / s200 * 100.0, 2)
            out['sma200_dist_atr'] = round((px - s200) / atr, 2)       # 真實幀符號：<0 = 在 250 天線下方
    w = C[max(0, k - 119):k + 1].astype(float)
    if len(w) >= 60:
        x = np.arange(len(w), dtype=float)
        y = np.log(np.maximum(w, 1e-9))
        g = float(np.polyfit(x, y, 1)[0]) * 250.0
        out['clock_g250'] = round(g, 3)
        out['clock_band'] = ('12-1' if g >= 0.70 else '1-2:30' if g >= 0.18 else
                             '2:30-3:30' if g >= -0.10 else '3:30-5' if g >= -0.60 else '5-6')
    return out




# ============ 2026-12-20 使用者：回調買賣點「形態模板」（PSMT 做空樣本）============
# 模板不進分、不否決信號，只產生 0–100 的「到最近模板的距離 → 相似度」，
# 與 VCP 的 shape_template 同一套口徑（等權均方根、不做權重擬合）。
def wide_box_before(H, L, C, end_idx: int, p: dict):
    """在 [end_idx] 左側找「大橫行區」：高度 ≤wide_box_max_pct、收盤在區內 ≥wide_box_contain、
    長度 wide_box_min_bars~wide_box_max_bars、結尾離 end_idx ≤wide_box_end_gap；取最長者。

    PSMT 實測（max_pct=11／contain=0.90）：2026-09-10~12-01、58 根、高 10.98%、
    lo=159.02 —— 與使用者手畫的「8-10~10-27 橫行區」同一價格帶（實測 56 根、11.0%）。
    """
    min_bars = int(p.get('wide_box_min_bars', 40))
    max_bars = int(p.get('wide_box_max_bars', 150))
    max_pct = float(p.get('wide_box_max_pct', 11.0))
    contain = float(p.get('wide_box_contain', 0.90))
    end_gap = int(p.get('wide_box_end_gap', 25))
    if end_idx is None or end_idx < min_bars:
        return None
    best = None
    ends = [int(end_idx) - g for g in (1, 2, 4, 8, 12, 18, 24)]
    for b in ends:
        if b < min_bars:
            continue
        for a in range(max(0, b - max_bars + 1), b - min_bars + 2):
            n = b - a + 1
            if n < min_bars:
                continue
            segH, segL, segC = H[a:b + 1], L[a:b + 1], C[a:b + 1]
            hi, lo = float(np.nanmax(segH)), float(np.nanmin(segL))
            mid = abs((hi + lo) / 2.0)
            if mid <= 0 or hi <= lo:
                continue
            h = (hi - lo) / mid * 100.0
            if h > max_pct:
                continue
            if float(((segC >= lo) & (segC <= hi)).mean()) < contain:
                continue
            if best is None or n > best['bars']:
                best = {'a': int(a), 'b': int(b), 'bars': int(n), 'hi': hi, 'lo': lo,
                        'height_pct': round(h, 2)}
    return best


def flat_zone_forward(H, L, C, i_sig: int, px: float, short: bool, p: dict):
    """信號價「順向前方」的平底／平頂（做空＝下方、做多＝上方）＝**同一條水平線上的多次觸底**。

    使用者 2026-12-20 口徑（PSMT）：11-06 低 159.02 與 12-17 低 156.91 只差 1.33%，是同一條支撐線
    上的兩次觸底；12-17 那根插到 156.91 後收回 166.15，正是「獵殺下方流動性再拉回」的動機。
    故本函數不找「連續橫盤窗口」，也不逐點聚類（逐點會把 10 月底 161 附近那些點一起吸進來），而是：
      ① 在信號前 lookback 根內取 swing 低點（做空；做多用 swing 高點），相隔 <3 根視為同一次；
      ② **以最近一次觸底為錨**（平底＝最近回踩的那條線），把與錨相差 ≤tol% 的其他觸底納入；
      ③ 觸底次數 ≥min_touches、整條帶落在 px 順向一側、錨離信號 ≤end_gap 才算。
    回傳：bars＝觸底次數、height_pct＝帶寬%、px＝順向邊價（做空＝帶下沿）、gap＝錨距信號根數、
    dates＝各次觸底的行號（時間正序）。
    """
    lookback = int(p.get('pbt_flat_lookback', 60))
    tol = float(p.get('pbt_flat_tol_pct', 1.5)) / 100.0
    min_touch = int(p.get('pbt_flat_min_touches', 2))
    end_gap = int(p.get('pbt_flat_end_gap', 30))
    if i_sig is None or px is None or px <= 0:
        return None
    a0 = max(1, int(i_sig) - lookback)
    a1 = int(i_sig) - 1
    if a1 - a0 < 5:
        return None
    series = L if short else H
    n = len(series)
    swings = []
    for j in range(a0, min(a1, n - 2) + 1):
        v = series[j]
        if not np.isfinite(v) or v <= 0:
            continue
        if short:
            if v <= series[j - 1] and v <= series[j + 1]:
                swings.append(j)
        else:
            if v >= series[j - 1] and v >= series[j + 1]:
                swings.append(j)
    if not swings:
        return None
    # 相隔 <3 根算同一次觸底（一根插針帶出的相鄰低點，取更極端者）
    uniq = []
    for j in swings:
        if uniq and j - uniq[-1] < 3:
            if short and series[j] < series[uniq[-1]]:
                uniq[-1] = j
            elif (not short) and series[j] > series[uniq[-1]]:
                uniq[-1] = j
        else:
            uniq.append(j)
    anchor = max(uniq)                       # 最近一次觸底
    gap = int(i_sig) - anchor
    if gap > end_gap:
        return None
    base = float(series[anchor])
    grp = [k for k in uniq if abs(float(series[k]) - base) / abs(base) <= tol]
    if len(grp) < min_touch:
        return None
    lo_ = float(min(series[k] for k in grp))
    hi_ = float(max(series[k] for k in grp))
    mid = (lo_ + hi_) / 2.0
    if abs(mid) <= 0:
        return None
    h = (hi_ - lo_) / abs(mid) * 100.0
    if short and hi_ > px * 1.005:          # 整條帶要在信號價下方
        return None
    if (not short) and lo_ < px * 0.995:    # 做多：整條帶要在信號價上方
        return None
    grp = sorted(grp)
    return {'bars': int(len(grp)), 'height_pct': round(h, 2),
            'px': round(lo_ if short else hi_, 2),
            'lo': round(lo_, 2), 'hi': round(hi_, 2),
            'gap': int(gap), 'dates': grp, 'from': grp[0], 'to': grp[-1]}


def shape_template_features(d, pos_of: dict, row: dict, p: dict) -> dict:
    """回調模板五維（全部「順向座標」，做多／做空鏡像對稱）：
      lbox  突破前小平台高度%（已有 left_box_height_pct）
      wbox  左側大橫行區高度%
      wdev  信號價順向回抽到該箱邊的距離%（做空＝箱底之下多少、做多＝箱頂之上多少）
      s200  信號價距 SMA200 %（順向有利為正：做空在均線下方＝正）
      flat  順向前方平底根數
    """
    if not (p or {}).get('pbt_enable', True):
        return {}
    if d is None or not pos_of or not row:
        return {}
    short = (row.get('direction') == '做空')
    px = row.get('price')
    try:
        px = float(px)
    except Exception:
        return {}
    H = d['High'].astype(float).to_numpy()
    L = d['Low'].astype(float).to_numpy()
    C = d['Close'].astype(float).to_numpy()
    i_brk = pos_of.get(str(row.get('break_date')))
    i_sig = pos_of.get(str(row.get('trigger_date')))
    if i_sig is None:
        i_sig = pos_of.get(str(row.get('pullback_date')))
    out = {'pbt_lbox': row.get('left_box_height_pct'),
           'pbt_wbox': None, 'pbt_wbars': None, 'pbt_wdev': None,
           'pbt_wfrom': None, 'pbt_wto': None,
           'pbt_flat': None, 'pbt_flat_h': None,
           'pbt_flat_px': None, 'pbt_flat_gap': None, 'pbt_flat_at': None,
           'pbt_s200': None, 'pbt_slope': None,
           'shape_sim': None, 'shape_nearest': None, 'shape_d': None,
           'shape_skip': None}
    s200 = row.get('px_vs_sma200_pct')
    if s200 is not None:
        out['pbt_s200'] = round((-s200) if short else s200, 2)      # 順向有利為正
    g = row.get('clock_g250')
    if g is not None:
        out['pbt_slope'] = round((-g) if short else g, 3)            # 順向（做空＝下斜為正）
    if i_brk is not None:
        wb = wide_box_before(H, L, C, int(i_brk), p)
        if wb:
            out['pbt_wbox'] = wb['height_pct']
            out['pbt_wbars'] = wb['bars']
            out['pbt_wfrom'] = d['Date'].iloc[wb['a']].strftime('%Y-%m-%d') if 'Date' in d.columns else None
            out['pbt_wto'] = d['Date'].iloc[wb['b']].strftime('%Y-%m-%d') if 'Date' in d.columns else None
            ref = wb['lo'] if short else wb['hi']
            if ref and abs(ref) > 0:
                out['pbt_wdev'] = round(((px - ref) / ref * 100.0) if short else ((ref - px) / ref * 100.0), 2)
    if i_sig is not None:
        fz = flat_zone_forward(H, L, C, int(i_sig), px, short, p)
        if fz:
            out['pbt_flat'] = fz['bars']            # 觸底次數（PSMT = 2：11-06／12-17）
            out['pbt_flat_h'] = fz['height_pct']    # 這條平底帶的帶寬%（PSMT = 1.33）
            out['pbt_flat_px'] = fz['px']           # 順向邊價（做空＝帶下沿）
            out['pbt_flat_gap'] = fz['gap']         # 最近一次觸底距信號幾根
            if 'Date' in d.columns:
                out['pbt_flat_at'] = '／'.join(
                    d['Date'].iloc[k].strftime('%m-%d') for k in fz['dates'])
    # ---- 相似度 ----
    tpl = p.get('shape_template') or {}
    if tpl.get('enabled') and tpl.get('items'):
        sc = tpl.get('scale') or {}
        keys = ('lbox', 'wbox', 'wdev', 's200', 'flat', 'flat_h')
        key_of = {'lbox': 'pbt_lbox', 'wbox': 'pbt_wbox', 'wdev': 'pbt_wdev',
                  's200': 'pbt_s200', 'flat': 'pbt_flat', 'flat_h': 'pbt_flat_h'}
        best = None
        _dirn = row.get('direction')
        for it in tpl['items']:
            # 模板分方向：做空樣本只評做空 hit（反之亦然）；item 沒寫 direction 視為通用
            if it.get('direction') and _dirn and it['direction'] != _dirn:
                continue
            # 2026-12-20 使用者：缺「左側大橫行區」就不是同型。模板要 wbox 而這一檔沒有，
            #   這條模板直接不評分（否則只剩 3 維硬湊也會給到 90，像 ITW 那種假高分）。
            if it.get('wbox') is not None and out.get('pbt_wbox') is None:
                out['shape_skip'] = '缺左側大橫行區（不評分）'
                continue
            acc, cnt = 0.0, 0
            for k in keys:
                x, t = out.get(key_of[k]), it.get(k)
                if x is None or t is None:
                    continue
                s = float(sc.get(k, 1.0)) or 1.0
                acc += ((float(x) - float(t)) / s) ** 2
                cnt += 1
            if cnt < int(tpl.get('min_dims', 3) or 3):   # 太少維度不算（避免缺欄位硬湊高分）
                out['shape_skip'] = f'有效維 {cnt} < {tpl.get("min_dims", 3)}'
                continue
            dist = (acc / cnt) ** 0.5
            if best is None or dist < best[0]:
                best = (dist, it.get('name'))
        if best:
            out['shape_d'] = round(best[0], 3)
            out['shape_sim'] = int(round(100.0 * max(0.0, 1.0 - best[0] / 2.0)))
            out['shape_nearest'] = best[1]
    return out


def flat_region_before(d: pd.DataFrame, brk_idx: int, lookback: int = 0, flip: bool = False):
    """橫向區（用戶 2026-11-06 口徑）= 跌破位之前 FLAT_LOOKBACK 個交易日的高低範圍。
    lookback 參數保留但忽略（兼容舊調用）。

    flip=True（做空鏡像）：本函數在**翻轉幀**上跑（價格全為負），lo/hi/height 保持翻轉幀口徑。
    只有兩處跟符號有關，必須翻：① 守衛 `lo_ <= 0` 寫成 `hi_ >= 0`；② width_pct 的分母
    真實下沿 = |hi_| → 除以 abs(hi_)。
    """
    # 區必須**不含破底那根**：破底日通常就是 30 天裡的最低點，含進來會讓 lo == 破底價，
    # 於是「下方距離」恆為 0，條件2 永不觸發。
    end = brk_idx - 1
    n = min(FLAT_LOOKBACK, end + 1)
    if n < FLAT_MIN_BARS:
        return None
    s0 = end - n + 1
    hi_ = float(np.nanmax(d['High'].astype(float).to_numpy()[s0:end + 1]))
    lo_ = float(np.nanmin(d['Low'].astype(float).to_numpy()[s0:end + 1]))
    # 用戶口徑：區高 = 高低價差（不是收帶寬）
    if hi_ <= lo_ or (hi_ >= 0 if flip else lo_ <= 0):
        return None
    closes = d['Close'].astype(float).to_numpy()[s0:end + 1]
    mask = (closes >= lo_) & (closes <= hi_)          # 窗口內當然全在內，留作口徑透明
    tail = 0
    for v in reversed(mask):
        if v:
            tail += 1
        else:
            break
    denom = abs(hi_) if flip else lo_
    return {'lo': lo_, 'hi': hi_, 'height': hi_ - lo_, 'occupancy': float(mask.mean()),
            'run_bars': int(mask.sum()), 'tail_run_bars': tail, 'in_band_bars': int(mask.sum()),
            'width_pct': (hi_ - lo_) / denom * 100, 'window_bars': n}


def too_deep(d: pd.DataFrame, i: int, k: int, top: int, brk_idx: int,
             leg_high: float, leg_low: float, atr: float, flip: bool = False) -> dict | None:
    """「跌破太多」（用戶 2026-11-06 口徑）：
       橫盤區 = 破底前 FLAT_LOOKBACK 個交易日的高低範圍；
       破底之後曾跌到 區下沿 − 區高×FLAT_DEEP_RATIO 之下 → 整個結構作廢（後面翻回也不算）。
       豁免：最深點之後 DEEP_RECLAIM_BARS 根內收盤站回區下沿之上 → 不作廢。
       沒有橫盤區（樣本不足）→ 不判。
       flip 必須**透傳**給 flat_region_before，否則做空側這道硬閘門整段空轉。"""
    fr = flat_region_before(d, brk_idx, flip=flip)
    if not fr or fr['height'] <= 0:
        return None
    lows = d['Low'].astype(float).to_numpy()
    closes = d['Close'].astype(float).to_numpy()
    floor = fr['lo'] - FLAT_DEEP_RATIO * fr['height']
    j = int(brk_idx + int(np.nanargmin(lows[brk_idx:i + 1])))
    deep = float(lows[j])
    below = fr['lo'] - deep
    if below < FLAT_DEEP_RATIO * fr['height']:
        return None
    win = closes[j + 1:j + 1 + DEEP_RECLAIM_BARS]
    if len(win) and float(np.nanmax(win)) >= fr['lo']:
        return None
    return {'flat_lo': round(fr['lo'], 4), 'flat_hi': round(fr['hi'], 4),
            'flat_height': round(fr['height'], 4), 'flat_bars': fr['window_bars'],
            'deep_low': round(deep, 4), 'deep_low_date': str(d['Date'].iloc[j].date()),
            'below_flat_pct': round(below / fr['height'] * 100, 1),
            'invalid_level': round(floor, 4)}


# =====================================================================
#  Hit 封裝（CONTRACT §3）+ 圖上標記 marks（CONTRACT §4 pullback 行）
# =====================================================================

# hit_levels 裡的水平名 → row 欄位（做空行經 _unmirror_row 改名，先還原成基礎名）
_LEVEL_FIELD = {'chip_mid': 'chip_mid', 'chip_top': 'chip_top', 'flat_top': 'flat_hi',
                'fib618': 'fib618', 'prior_high': 'prior_high_level', 'asc_trendline': 'trendline_now',
                'chan_mid': 'chan_mid'}     # 2026-12-18 纏論中樞中軸
_LEVEL_LABEL = {'chip_mid': '筹码中轴', 'chip_top': '筹码上沿', 'chip_bottom': '筹码下沿',
                'flat_top': '箱体上沿', 'flat_bottom': '箱体下沿', 'fib618': '0.618',
                'prior_high': '本段见顶价', 'prior_low': '本段见底价',
                'asc_trendline': '上升支撑线', 'desc_trendline': '下降压力线',
                'chan_mid': '纏論中樞水平'}   # 2026-12-18（實際名稱看 chan_mid_kind）
# 中樞水平的三種取法 → 中文名（chan_mid.level 決定）
_CHAN_LEVEL_NAME = {'zd': '中樞下沿', 'mid': '中樞中軸', 'zg': '中樞上沿'}
_CHAN_LEVEL_NAME_SHORT = {'zd': '中樞上沿', 'mid': '中樞中軸', 'zg': '中樞下沿'}


def _chan_level_label(kind: str, direction: str | None) -> str:
    """工作幀的 zd 在做空鏡像裡是「原上沿」，所以做空要換名字，不然標籤會騙人。"""
    if str(direction or '').startswith('做空') or str(direction or '') == 'short':
        return _CHAN_LEVEL_NAME_SHORT.get(str(kind or 'zd'), '中樞上沿')
    return _CHAN_LEVEL_NAME.get(str(kind or 'zd'), '中樞下沿')
_NAME_REVERSE = {v: k for k, v in MIRROR_LEVEL_NAME.items()}


def _json_safe(v):
    """把 row 裡的 pandas / numpy 標量轉成 JSON 原生型別（數值不變，只是型別落盤）。"""
    if isinstance(v, dict):
        return {k: _json_safe(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_json_safe(x) for x in v]
    if isinstance(v, (pd.Timestamp,)):
        return str(v)
    if isinstance(v, np.bool_):
        return bool(v)
    if isinstance(v, np.integer):
        return int(v)
    if isinstance(v, np.floating):
        f = float(v)
        return f if np.isfinite(f) else None
    return v


def _price_at(d: pd.DataFrame, pos_of: dict, date_str, col: str):
    """從 frame 取某日該欄的實際價（找不到返回 None）。"""
    if not date_str:
        return None
    p = pos_of.get(str(date_str))
    if p is None:
        return None
    try:
        v = float(d[col].iloc[p])
    except (TypeError, ValueError, IndexError, KeyError):
        return None
    return round(v, 4) if np.isfinite(v) else None


def _support_from_hit_levels(row: dict) -> list:
    """levels.support = 共振命中水平（hit_levels），價格取原欄位。"""
    out = []
    for name in [x for x in str(row.get('hit_levels') or '').split('+') if x]:
        base_name = _NAME_REVERSE.get(name, name)
        field = _LEVEL_FIELD.get(base_name)
        val = row.get(field) if field else None
        if val is None:
            continue
        lbl = _LEVEL_LABEL.get(name, name)
        if base_name == 'chan_mid':        # 依 level 與方向顯示「中樞下沿／中樞中軸／中樞上沿」
            lbl = _chan_level_label(str(row.get('chan_mid_kind') or 'zd'), row.get('direction'))
        out.append({"price": float(val), "label": lbl})
    return out


def _band_or_box(d: pd.DataFrame, a: int, b: int, lo: float, hi: float, lbl: str,
                 min_width_pct: float = BOX_MIN_WIDTH_PCT) -> list:
    """單箱輸出：帶寬夠 → rect（價格帶 = 區間 actual High/Low 包絡）；
    帶寬 < min_width_pct（兩三根 K 線內的窄帶）→ 改画 hline 窄帶對，
    label 保留原語義。兩者都附「區間高/低、跨 N 根、寬 x.x%」方便核對。"""
    n = int(b) - int(a) + 1
    mid = (lo + hi) / 2.0
    w = (hi - lo) / mid * 100.0 if mid else 999.0
    stats = f"區間高{hi:.2f}/低{lo:.2f}·跨{n}根·寬{w:.2f}%"
    d1 = str(pd.Timestamp(d['Date'].iloc[a]).date())
    d2 = str(pd.Timestamp(d['Date'].iloc[b]).date())
    if w < float(min_width_pct):
        return [{'type': 'hline', 'p': round(lo, 4), 'd1': d1, 'd2': d2,
                 'label': f'窄帶|{lbl} {stats}', 'color': 'structure', 'role': 'box'},
                {'type': 'hline', 'p': round(hi, 4), 'd1': d1, 'd2': d2,
                 'label': f'窄帶|{lbl} {stats}', 'color': 'structure', 'role': 'box'}]
    return [{'type': 'rect', 'd1': d1, 'd2': d2, 'p1': round(lo, 4), 'p2': round(hi, 4),
             'label': f'{lbl} {stats}', 'color': 'structure', 'role': 'box'}]


def _feet_boxes(d: pd.DataFrame, pos_of: dict, dt_left, dt_right, base_lbl: str,
                box_max_bars: int = BOX_MAX_BARS,
                box_min_width_pct: float = BOX_MIN_WIDTH_PCT) -> list:
    """【legacy 對照路徑專用】兩腳結構的箱體（舊畫法 = 兩腳價 min/max 的水平帶 × 兩腳全跨度，
    兩腳相距 100+ 根時變成壓在整段走勢上的細長條）。
      * 跨度 ≤ box_max_bars → 一個箱：日期 = 兩腳，價格帶 = 該段 actual High/Low 包絡；
      * 跨度 > box_max_bars → 拆成前箱/後箱兩個各自合理的箱體：
          前箱 = [左腳, 兩腳中點]（超 box_max_bars 時保留靠左腳一段），
          後箱 = [兩腳中點, 右腳]（超 box_max_bars 時保留靠右腳一段），
          各自用自己的 actual High/Low 包絡與日期；
      * 任一箱包絡寬 < box_min_width_pct → 該箱改画 hline 窄帶對。
    2026-12-01：production **不呼叫本函數**（不画雙底區／雙頂區的前箱、後箱），
    只保留給 cfg['legacy']=True 的原倉對照路徑。"""
    li = pos_of.get(str(dt_left))
    lj = pos_of.get(str(dt_right))
    if li is None or lj is None or lj <= li:
        return []
    max_bars = max(int(box_max_bars), 3)
    if lj - li + 1 <= max_bars:
        lo = float(np.nanmin(d['Low'].iloc[li:lj + 1]))
        hi = float(np.nanmax(d['High'].iloc[li:lj + 1]))
        return _band_or_box(d, li, lj, lo, hi, f'{base_lbl}（突破前整理）', box_min_width_pct)
    mid = li + (lj - li) // 2
    a0, a1 = li, min(mid, li + max_bars - 1)          # 前箱：靠左腳，不越中點
    b0, b1 = max(mid, lj - max_bars + 1), lj          # 後箱：靠右腳，不越中點
    out = []
    for x0, x1, tag in ((a0, a1, '前箱'), (b0, b1, '後箱')):
        if x1 <= x0:
            continue
        lo = float(np.nanmin(d['Low'].iloc[x0:x1 + 1]))
        hi = float(np.nanmax(d['High'].iloc[x0:x1 + 1]))
        out.extend(_band_or_box(d, x0, x1, lo, hi, f'{base_lbl}{tag}', box_min_width_pct))
    return out


def _feet_line_marks(d: pd.DataFrame, pos_of: dict, dt_left, dt_right, short: bool,
                     reclaimed: bool = False) -> list:
    """production 的兩腳画法（取代「雙底區／雙頂區 前箱+後箱」）：
      * 兩個 point：左腳/右腳（做多＝雙底）或 左頂/右頂（做空＝雙頂），label 帶價位與日期，
        role = foot_point / top_point；價位取 frame 實際價（做多 Low、做空鏡像 High）；
      * 一條連接兩腳的線：type=path，端點 = 兩腳的 (日期, 價位)，
        role = feet_line（雙底）／tops_line（雙頂）；規則 2 已保證價差 ≤ 3% → 接近水平；
      * 頸線 hline：兩腳之間的中間極值（雙底 = 中間最高 High；雙頂 = 中間最低 Low），
        role = neckline —— 與規則 3 檢驗的是同一條線（能上榜代表它沒被提前突破）。"""
    li = pos_of.get(str(dt_left))
    lj = pos_of.get(str(dt_right))
    if li is None or lj is None or lj <= li:
        return []
    col = 'High' if short else 'Low'
    pl = round(float(d[col].iloc[li]), 4)
    pr = round(float(d[col].iloc[lj]), 4)
    dl = str(pd.Timestamp(d['Date'].iloc[li]).date())
    dr = str(pd.Timestamp(d['Date'].iloc[lj]).date())
    lbl1, lbl2 = ('左顶', '右顶') if short else ('左脚', '右脚')
    role_pt = 'top_point' if short else 'foot_point'
    role_leg = 'tops_line' if short else 'feet_line'
    leg_lbl = '雙頂兩頂連線' if short else '雙底兩腳連線'
    out = [
        {"type": "point", "d": dl, "p": pl, "label": f'{lbl1} {pl:.2f} {dl}',
         "color": "structure", "shape": "dot", "role": role_pt},
        {"type": "point", "d": dr, "p": pr, "label": f'{lbl2} {pr:.2f} {dr}',
         "color": "structure", "shape": "dot", "role": role_pt},
        {"type": "path", "pts": [[dl, pl], [dr, pr]],
         "label": f'{leg_lbl} {pl:.2f}-{pr:.2f} 價差{lib.pct_diff(pl, pr) * 100.0:.2f}%',
         "color": "structure", "role": role_leg},
    ]
    neck, neck_idx = neckline_level(d, li, lj, 'top' if short else 'bottom')
    if neck is not None and neck_idx is not None:
        nd = str(pd.Timestamp(d['Date'].iloc[neck_idx]).date())
        out.append({"type": "hline", "p": round(float(neck), 4), "d1": nd, "d2": None,
                    "label": f"頸線 {float(neck):.2f} {nd}"
                             f"（{'兩頂間低點' if short else '兩腳間高點'}）"
                             + ('（曾被突破後已收回）' if reclaimed else ''),
                    "color": "structure", "role": "neckline"})
    return out


def _build_marks(row: dict, d: pd.DataFrame, pos_of: dict,
                 box_max_bars: int = BOX_MAX_BARS,
                 box_min_width_pct: float = BOX_MIN_WIDTH_PCT,
                 rules: dict | None = None) -> list:
    """图上標記（CONTRACT §4 pullback 行）。原 row 只有日期的點，價格從 frame 取：
    做多取 Low（兩腳/觸發），做空鏡像取 High（那兩腳在真實口徑裡是頂）。
      * production（預設，rules['marks_new']=True）：兩腳／兩頂兩個 point
        + 連接兩腳的 feet_line/tops_line + 頸線 hline；**不画雙底區／雙頂區箱體**。
      * legacy（cfg['legacy']=True）：沿用舊画法（雙底区/双顶区箱體，跨度超標拆前箱/後箱），
        只附加 role 欄位，幾何不變。
    其餘標記（4 條 vline、zone/fib/stop/target/chip hline、flat 箱体 rect、
    阶段顶/回踩 point）兩條路相同，一律帶 role。"""
    rules = rules or resolve_rules(None)
    new_marks = bool(rules['marks_new'])
    short = row.get('direction') == '做空'
    foot_col = 'High' if short else 'Low'
    marks: list = []

    def add(mk):
        marks.append(mk)

    bl, br = row.get('bottom_left'), row.get('bottom_right')
    role_pt = 'top_point' if short else 'foot_point'
    role_leg = 'tops_line' if short else 'feet_line'
    if new_marks:
        for mk in _feet_line_marks(d, pos_of, bl, br, short,
                                   bool(row.get('neck_reclaimed'))):
            add(mk)
    else:
        for dt, lbl in ((bl, '左顶' if short else '左脚'), (br, '右顶' if short else '右脚')):
            p = _price_at(d, pos_of, dt, foot_col)
            if p is not None:
                add({"type": "point", "d": str(dt), "p": p, "label": lbl,
                     "color": "structure", "shape": "dot", "role": role_pt})
        if bl and br:
            _pl = _price_at(d, pos_of, bl, foot_col)
            _pr = _price_at(d, pos_of, br, foot_col)
            if _pl is not None and _pr is not None:
                add({"type": "path", "pts": [[str(bl), _pl], [str(br), _pr]],
                     "label": '雙頂兩頂連線' if short else '雙底兩腳連線',
                     "color": "structure", "role": role_leg})
            for mk in _feet_boxes(d, pos_of, bl, br, '双顶区' if short else '双底区',
                                  box_max_bars, box_min_width_pct):
                add(mk)

    _kind = row.get('signal_kind')
    _rb = int(row.get('reclaim_bars') or 0)
    for dt, lbl, role in ((row.get('break_date'), '破顶日' if short else '破底日', 'note'),
                          (row.get('reclaim_date'),
                           ('翻回日（2B：同一根插穿後收盤返入面）' if _kind == '2B'
                            else f'翻回日（{_rb} 根內收盤返入面）' if _kind == 'reclaim' else '翻回日'),
                           'note'),
                          (row.get('prior_break_date'), '破线日', 'note'),
                          (row.get('trigger_date'), '触发日', 'trigger')):
        if dt:
            add({"type": "vline", "d": str(dt), "label": lbl, "color": "note", "role": role})

    d_hline = str(bl or row.get('break_date') or row.get('trigger_date') or '')
    role_zone = 'tops_line' if short else 'feet_line'
    for key, lbl, color, role in (('zone_low', '顶区下沿' if short else '底区下沿', 'support', role_zone),
                                  ('zone_high', '顶区上沿' if short else '底区上沿', 'resist', role_zone),
                                  ('fib618', '0.618', 'fib', 'fib'),
                                  ('stop', '止损', 'stop', 'stop'),
                                  ('target_618', '目标0.618R', 'target', 'target'),
                                  ('target_full', '目标1R', 'target', 'target'),
                                  ('target_zone', '獵殺流動性', 'target', 'target')):
        v = row.get(key)
        if v is None:
            continue
        if new_marks and key in ('zone_low', 'zone_high'):
            continue      # production：底区/顶区上下沿就是兩腳價位本身，已由 feet_line 表達
        add({"type": "hline", "p": float(v), "d1": d_hline or None, "d2": None,
             "label": lbl, "color": color, "role": role})
    for key in ('chip_mid', 'chip_top', 'chip_lo'):
        v = row.get(key)
        if v is None:
            continue
        add({"type": "hline", "p": float(v), "d1": d_hline or None, "d2": None,
             "label": key, "color": "support", "role": "box"})

    # 2026-12-18 使用者：纏論中樞框＝籌碼密集區，而**框的下沿**才是支撐位（中軸只是半程），
    # 所以共振與圖上那條粗線都畫在框的下沿（chan_mid.level="zd"；若切成 mid/zg 這裡跟著改）。
    if row.get('chan_mid') is not None:
        _cm_lv = float(row['chan_mid'])
        _cm_kind = str(row.get('chan_mid_kind') or 'zd')
        _cm_zg, _cm_zd = row.get('chan_mid_zg'), row.get('chan_mid_zd')
        if _cm_zg is not None and _cm_zd is not None:
            _lo, _hi = min(float(_cm_zg), float(_cm_zd)), max(float(_cm_zg), float(_cm_zd))
            _w = row.get('chan_mid_width_pct')
            add({"type": "rect", "d1": row.get('chan_mid_from'), "d2": row.get('chan_mid_to'),
                 "p1": _lo, "p2": _hi,
                 # 2026-12-19（與美股版同口徑）：中樞框通常只有 10~20 根寬，長標籤會被裁，
                 # 圖上只留「中樞 L{級別}」；單元數／寬度留在 row。
                 "label": f"中樞 L{int(row.get('chan_mid_level') or 0)}",
                 "color": "center", "role": "center", "dash": True,
                 # 2026-12-19 使用者：豎邊會壓在陰陽燭上（尤其右邊那條），改成都不要四邊框，
                 # 只留上下兩條橫線（下面那條固定由 chan_mid 那條 hline 畫）
                 "border": False,
                 # 框裡那條粗線會佔掉框的一邊（做多下沿＝框底、做空時 zd 數值不鏡像、仍在下沿），
                 # 依「主線實際貼哪一邊」把框文字擺到另一邊，兩者才不會疊在一起
                 "rpos": ("insideTopLeft"
                          if abs(_cm_lv - _lo) <= abs(_cm_lv - _hi)
                          else "insideBottomLeft")})
            # 框的另一條橫邊（沒被 chan_mid 選中的那條）：不帶標籤、與主線同樣式，只當框的邊界
            _other = _hi if abs(_cm_lv - _lo) <= abs(_cm_lv - _hi) else _lo
            if abs(_other - _cm_lv) > 1e-9:
                add({"type": "hline", "p": _other, "d1": row.get('chan_mid_from'),
                     "d2": row.get('chan_mid_to'), "label": None,
                     "color": "center", "role": "center"})
        add({"type": "hline", "p": _cm_lv, "d1": row.get('chan_mid_from'),
             "d2": row.get('chan_mid_to'), "lpos": "end",
             "label": f"{_chan_level_label(_cm_kind, row.get('direction'))} {_cm_lv:.2f}",
             "color": "center", "role": "center"})

    # flat 箱體 rect：起訖用 frame 上 break_date 往前 FLAT_LOOKBACK 根（與 flat_region_before 同幾何）
    if row.get('flat_lo') is not None and row.get('flat_hi') is not None:
        f1 = f2 = None
        bp = pos_of.get(str(row.get('break_date'))) if row.get('break_date') else None
        if bp is not None:
            end = max(0, int(bp) - 1)
            start = max(0, end - FLAT_LOOKBACK + 1)
            if start < end and end < len(d):
                f1 = str(pd.Timestamp(d['Date'].iloc[start]).date())
                f2 = str(pd.Timestamp(d['Date'].iloc[end]).date())
        _lo, _hi = float(row['flat_lo']), float(row['flat_hi'])
        _mid = (_lo + _hi) / 2.0
        _bars = FLAT_LOOKBACK
        # 箱體品質閘（2026-12-03）：固定 N 根窗口在趨勢段上必然畫出落差 20–35% 的「假箱體」
        # （實測 FSS 21.5%、SLG 25.5%、TXN 22.0%、FIVE 36.0%，使用者判定＝不如不畫）。
        # production 預設改成「找緊緻子窗」：高度/核心帶/drift/觸邊/箱體之後未被破都過關才畫，
        # 找不到合格窗口就**不畫**（支撐、前高前低照樣給）。`box_tighten: false` 退回舊畫法。
        _rules = rules or {}
        # legacy 逐欄對照路徑不動（舊畫法是比對基準，不能被新閘門改寫）
        _legacy_rules = bool(_rules.get("legacy")) or _rules is RULES_LEGACY or dict(_rules) == dict(RULES_LEGACY)
        if bool(_rules.get("box_tighten", True)) and not _legacy_rules and bp is not None and f1 and f2:
            from core import box_geom as _bg
            try:
                _H = d["High"].astype(float).to_numpy()
                _L = d["Low"].astype(float).to_numpy()
                _C = d["Close"].astype(float).to_numpy()
            except Exception:
                _H = _L = _C = None
            if _H is not None:
                _got = _bg.tight_box(_H, _L, _C, int(end), _rules,
                                     dirn="resistance" if short else "support")
                if _got is None:
                    row["box_dropped"] = 1          # 只記標記，不改命中/分數
                    f1 = f2 = None
                else:
                    f1 = str(pd.Timestamp(d['Date'].iloc[_got["a"]]).date())
                    f2 = str(pd.Timestamp(d['Date'].iloc[_got["b"]]).date())
                    _lo, _hi = float(_got["lo"]), float(_got["hi"])
                    _mid = (_lo + _hi) / 2.0
                    _bars = _got["bars"]
                    row["box_tight"] = {"d1": f1, "d2": f2, "bars": _bars,
                                        "height_pct": _got["height_pct"],
                                        "core_pct": _got["core_pct"],
                                        "touches": _got["touches"]}
        if f1 and f2:
            add({"type": "rect", "d1": f1, "d2": f2,
                 "p1": _lo, "p2": _hi,
                 "label": (f"箱体（横盘区，緊緻化後） "
                           f"區間高{_hi:.2f}/低{_lo:.2f}·跨{_bars}根"
                           f"·寬{(_hi - _lo) / _mid * 100:.2f}%" if _mid else "箱体"),
                 "color": "structure", "role": "box"})

    # ① 2026-12-16：破底翻繞著的那個「左邊小箱體」（破底跌穿箱底、翻回收回箱底之上）
    if row.get('left_box_hi') is not None and row.get('left_box_lo') is not None:
        _lh, _ll = float(row['left_box_hi']), float(row['left_box_lo'])
        _lmid = abs((_lh + _ll) / 2.0)
        add({"type": "rect", "d1": row.get('left_box_from'), "d2": row.get('left_box_to'),
             "p1": _ll, "p2": _lh,
             "label": (f"{'左箱体（假突破绕它）' if short else '左箱体（破底翻绕它）'} "
                       f"{_lh:.2f}/{_ll:.2f}·跨{int(row.get('left_box_bars') or 0)}根"
                       f"·宽{(abs(_lh - _ll) / _lmid * 100):.2f}%" if _lmid else "左箱体"),
             "color": "resist" if short else "support", "role": "box"})

    # ①-b 2026-12-16：沒有合格箱體時，改用「兩腳之間被升穿的階段性頂部」
    if row.get('pre_peak_hi') is not None:
        # 2026-12-16：使用者要「破底翻升穿的前高」用圓圈圈出來（role=peak，看板可單獨勾選/關閉）
        if row.get('pre_peak_date'):
            add({"type": "point", "d": str(row['pre_peak_date']), "p": float(row['pre_peak_hi']),
                 "label": f"前高（破底翻升穿）{float(row['pre_peak_hi']):.2f}",
                 "color": "resist" if short else "support", "shape": "circle", "role": "peak"})
        add({"type": "hline", "p": float(row['pre_peak_hi']), "role": "sr",
             "color": "resist" if short else "support",
             "label": f"前高 {float(row['pre_peak_hi']):.2f}"})

    stp, stp_dt = row.get('stage_top'), row.get('stage_top_date')
    if stp is not None and stp_dt:
        add({"type": "point", "d": str(stp_dt), "p": float(stp),
             "label": "阶段底" if short else "阶段顶", "color": "structure",
             "shape": "dot", "role": "note"})

    td = row.get('trigger_date')
    tp = _price_at(d, pos_of, td, foot_col)
    if td and tp is not None:
        add({"type": "point", "d": str(td), "p": tp, "label": "回踩" if not short else "回抽",
             "color": "trigger", "shape": "sell" if short else "buy", "role": "trigger"})
    return marks


def _to_hit(row: dict, d: pd.DataFrame, pos_of: dict, box_cfg=None,
            rules: dict | None = None, cfg: dict | None = None) -> dict:
    """原 row（88 欄全集）→ 統一 Hit：detail 原樣保留 + levels + marks。"""
    detail = _json_safe(dict(row))
    box_max_bars, box_min_width_pct = box_cfg or (BOX_MAX_BARS, BOX_MIN_WIDTH_PCT)
    levels = {
        "zone_low": row.get('zone_low'), "zone_high": row.get('zone_high'),
        "fib618": row.get('fib618'), "stop": row.get('stop'),
        "target_618": row.get('target_618'), "target_full": row.get('target_full'),
        "target_zone": row.get('target_zone'),
        "retest_level": row.get('zone_level'),
        "chip_mid": row.get('chip_mid'), "chip_top": row.get('chip_top'),
        "chip_lo": row.get('chip_lo'),
        "chan_mid": row.get('chan_mid'),          # 2026-12-18 纏論中樞中軸（籌碼密集區）
        "chan_mid_zone": ([row.get('chan_mid_zd'), row.get('chan_mid_zg')]
                          if row.get('chan_mid_zd') is not None else None),
        "chan_mid_from": row.get('chan_mid_from'), "chan_mid_to": row.get('chan_mid_to'),
        "flat_lo": row.get('flat_lo'), "flat_hi": row.get('flat_hi'),
        "support": _support_from_hit_levels(row),
        "targets": [{"price": row[k], "label": lbl} for k, lbl in
                    (('target_618', '目标0.618R'), ('target_full', '目标1R'),
                     ('target_zone', '獵殺流動性')) if row.get(k) is not None],
    }
    # 頸線（兩腳之間的中間極值）：production 規則 3/8 檢驗的就是這一條
    _li = pos_of.get(str(row.get('bottom_left')))
    _lj = pos_of.get(str(row.get('bottom_right')))
    if row.get('neckline') is not None:
        levels['neckline'] = float(row['neckline'])
        levels['neck_reclaimed'] = bool(row.get('neck_reclaimed'))
    elif _li is not None and _lj is not None and _lj > _li:
        _neck, _ = neckline_level(d, _li, _lj,
                                  'top' if row.get('direction') == '做空' else 'bottom')
        if _neck is not None:
            levels['neckline'] = round(float(_neck), 4)
    band = avg = None
    for w in (row.get('recent_windows') or [])[::-1]:
        if w.get('liquidity_band'):
            band, avg = w['liquidity_band'], w.get('avg_20d_dollar_volume')
            break
    hit = {
        "symbol": row.get('symbol'),
        "scanner": SCANNER,
        "pattern": row.get('pattern'),
        "direction": row.get('direction'),
        "score": row.get('score'),
        "event_date": row.get('event_date'),
        "confirm_date": row.get('confirm_date'),
        "trigger_date": row.get('trigger_date'),
        "pullback_date": row.get('pullback_date'),
        "price": row.get('price'),
        "levels": levels,
        "marks": _build_marks(row, d, pos_of, box_max_bars, box_min_width_pct, rules),
        "detail": detail,
    }
    # _build_marks 會把「箱體緊緻化」的結果寫回 row（marks 先於 detail 求值，故在這裡補進兩處）
    if row.get('box_dropped'):
        hit["box_dropped"] = 1
        if isinstance(detail, dict):
            detail["box_dropped"] = 1
    if row.get('box_tight'):
        hit["box_tight"] = row['box_tight']
        if isinstance(detail, dict):
            detail["box_tight"] = row['box_tight']
    if band:                      # 缺 recent_windows 時不寫 band，讓 scanner_worker 的
        hit["band"] = band        # setdefault 用 core 算出的 20 日均額補上
    if avg is not None:
        hit["avg_20d_dollar_volume"] = avg
    if row.get('signal_kind'):
        # 榜單 extra 欄：reclaim＝破底後 N 根內收盤翻回；2B＝同一根插穿＋收盤返入面
        hit["signal_kind"] = row.get('signal_kind')
        hit["reclaim_bars"] = int(row.get('reclaim_bars') or 0)
    if row.get('prior_level_touches') is not None:
        hit["prior_level_touches"] = int(row.get('prior_level_touches'))
    if row.get('neckline') is not None:
        hit["neck_reclaimed"] = bool(row.get('neck_reclaimed'))
    # 2026-12-20：回調形態模板（PSMT 樣本）——特徵與相似度只做顯示／排序，不否決信號
    try:
        _tf = shape_template_features(d, pos_of, row, dict(cfg or {}))
        if _tf:
            detail.update({k: v for k, v in _tf.items() if v is not None})
            hit["shape_sim"] = _tf.get('shape_sim')
            hit["shape_nearest"] = _tf.get('shape_nearest')
    except Exception:
        import os as _os
        if _os.environ.get('PB_DEBUG'):
            raise
    return hit


def prepare_frame(df: pd.DataFrame) -> pd.DataFrame:
    """呼叫端可能給 DatetimeIndex（新流程）或自帶 Date 欄（原 pkl）的幀：
    統一成 frame_health 清洗後、帶 datetime `Date` 欄、RangeIndex 的形態。"""
    if df is None or len(df) == 0:
        return df
    d = df
    if 'Date' not in d.columns:
        d = d.copy()
        d['Date'] = pd.to_datetime(pd.Series(d.index)).values
    d, _valid, _dn, _df = lib.frame_health(d)
    if d is None or len(d) == 0:
        return d
    d = d.copy()
    d['Date'] = pd.to_datetime(d['Date']).dt.normalize()
    return d


def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict) -> list:
    """回傳該股全部命中（做多 + 做空鏡像，不去重互相吃掉）。
    門禁：drop-zero-flat-bars + 有效根數 >= MIN_BARS（170），不夠回傳 []。
    cfg['legacy']=True → 原倉逐欄一致路徑（不做規則 2/3、沿用雙底區前箱/後箱画法），
    tests/verify_pullback.py 用它比對原 retest_scan 的 shard 輸出；
    預設（production）套用兩腳配對容差（規則 2）與頸線已被突破作廢（規則 3）。"""
    cfg = cfg or {}
    rules = resolve_rules(cfg)
    d = prepare_frame(df)
    if d is None or len(d) < MIN_BARS:
        return []
    pos_of = {}
    for i, dt in enumerate(d['Date']):
        pos_of[pd.Timestamp(dt).strftime('%Y-%m-%d')] = i   # 日期重複時取最後一次

    box_cfg = (int(cfg.get('box_max_bars', BOX_MAX_BARS)),
               float(cfg.get('box_min_width_pct', BOX_MIN_WIDTH_PCT)))

    # ---- 第八輪步驟 1（wave_limit）：超過第二個上漲波段不做 ----
    #      使用者口徑：「找回調，超過第二個波段的不要做」。波段用 ATR14 折線數（core.momentum_lib），
    #      從窗戶内最低那個 pivot 往後數低→高腿；第 3 腿起就不出買點。
    #      legacy 路徑（tests/verify_pullback.py 逐欄對照）不開這條。
    _wg = {}
    if rules.get('wave_limit'):
        from core import momentum_lib as _ml
        # 方向要分開數：做多數上漲波段、做空數下跌波段（同一檔在下跌趨勢裡
        # 可能有 5 個上漲波段、但那只是第 1 個下跌波段，空頭信號不該被誤擋）
        _wg = {'long': _ml.wave_gate(symbol, d, cfg, direction='long'),
               'short': _ml.wave_gate(symbol, d, cfg, direction='short')}

    hits: list = []
    # 2026-12-18 使用者：纏論中樞中軸。做多／做空共用同一份真實幀中樞（只跑一次纏論）。
    _cm_p = dict((cfg.get('chan_mid') or {})) if isinstance(cfg, dict) else {}
    _rc = None
    if bool(_cm_p.get('enabled', True)):
        try:
            from core import chan_levels as _clv
            _rc = _clv.centers(d, _cm_p)
        except Exception:
            _rc = None
    r = scan_retest_long(symbol, d, rules, cfg, real_centers=_rc)
    if r and _wg:
        _g = _wg['long']
        r['wave_gate'] = _g
        if not _g['ok']:
            r = None
    if r:
        r['symbol'] = symbol
        hits.append(_to_hit(r, d, pos_of, box_cfg, rules, cfg))
    if cfg.get('short_mirror', SHORT_MIRROR):
        # 做空鏡像：同一隻標的在翻轉 K 線上再跑一遍（獨立 try，做多行已落地）。
        r2 = scan_retest_short(symbol, d, rules, cfg, real_centers=_rc)
        if r2 and _wg:
            _g2 = _wg['short']
            r2['wave_gate'] = _g2
            if not _g2['ok']:
                r2 = None
        if r2:
            r2['symbol'] = symbol
            hits.append(_to_hit(r2, d, pos_of, box_cfg, rules, cfg))
    # 2026-12-03：上方未補的下跌裂口（core/gap_lib.py）→ detail／marks／levels＋可選加分。
    # cfg['legacy']（tests/verify_pullback.py 的逐欄比對路徑）→ 完全不掛，原倉輸出不動。
    from core import gap_lib as _gl
    return _gl.attach_gaps(hits, d, cfg)
