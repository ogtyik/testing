"""fake_breakout — 假突破／破底翻 偵測器（統一掃描器模組）。

由 us-fake-breakout-scanner 的 us_pattern_scan.py 逐行忠實移植（CONTRACT §3）：
判定邏輯與全部打分常數照抄原檔，改動只有：
  1) 資料介面：df = DatetimeIndex 的 OHLCV 切片（無 Date 欄、無 AdjClose）。
     原 ``df.iloc[k]['Date']`` → ``df.index[k]``（同一 Timestamp，值不變）。
  2) 去重鍵修復：做多、做空各留最高分一條（原 downstream 按 symbol 單鍵去重
     會互吃多空兩條，本模組不複製該缺陷；方向內部行為與原檔一致）。
  3) 新增標記輸出：scan_long/scan_short 在选中最佳候選時把兩腳 idx、
     突破/破底 idx、confirm idx 與水準值記入 '_fb_idx'，scan_symbol 轉成
     marks/levels（CONTRACT §4 fake_breakout 行）。
股票池/抓數/榜單分帶等外圍邏輯由 core + worker + combine 提供，不在本模組。
"""
from __future__ import annotations

import os

import numpy as np
import pandas as pd

SCANNER = "fake_breakout"
DEFAULT_PERIOD = "8mo"
MIN_BARS = 140

# ---- 原檔模組級常數（行 23-29，逐字照抄）----
SWING_WINDOW = 3
SHORT_TREND_LOOKBACK = 30
LONG_TREND_LOOKBACK = 90
LONG_TERM_TREND_BONUS = 5
MIN_DOUBLE_STRUCTURE_GAP = 20
DOUBLE_STRUCTURE_WIDE_GAP_BONUS = 5
DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD = 60

# 原檔打分硬編碼常數（scan_long/scan_short 內）
BREAK_MAG_MIN = 0.005
BREAK_MAG_MAX = 0.08
DOUBLE_STRUCTURE_PCT_MAX = 0.03
CONFIRM_RECENT_BARS = 30

# ---- 箱體幾何參數（2026-11-30：只影響畫出来的 marks，不改命中判定/分數；
#      cfg（scan_config.yaml 的 scanners.fake_breakout 段）可用
#      box_max_bars / box_min_width_pct 覆蓋）----
BOX_MAX_BARS = 60            # 箱體日數上限（以靠近突破/破底日的腳為準往回含）
BOX_MIN_WIDTH_PCT = 0.005    # 包絡帶寬 <0.5% → 不画長方形，改画 hline 窄帶對

# ---- 兩腳配對 / 形態失效參數（2026-12-01；三個引擎共用語意，
#      cfg（scan_config.yaml 各引擎段）可用 feet_max_level_diff_pct /
#      feet_min_bars / feet_max_bars / break_invalid_pct / break_invalid_streak 覆蓋）----
#      只在 production（預設）套用；cfg['legacy']=True 走原倉逐欄一致路徑（tests/verify_*）。
FEET_MAX_LEVEL_DIFF_PCT = 3.0    # 兩腳價位差上限（百分點，3.0 = 3%）
FEET_MAX_ATR_MULTIPLE = 0.5      # 兩腳價位差上限（×ATR14）；與 % 門檻 **AND**
ATR_PERIOD = 14                  # 上面兩條容差的 ATR 週期
FEET_MIN_BARS = 15               # 兩腳最小間隔（根）
FEET_MAX_BARS = 80               # 兩腳最大間隔（根）
BREAK_INVALID_PCT = 2.0          # 頸線已被收盤越過 N% → 形態作廢
BREAK_INVALID_STREAK = 2         # 或連續 N 根收盤在頸線另一側 → 形態作廢

# ---- 2026-12-01 追加（來源 _scratch\skill_rules.md §5 表、§6.1/§6.2）----
BOX_MIN_ATR_MULTIPLE = 3.0       # 箱體波幅(兩腳之間 High/Low 包絡) ≥ N×ATR14 才算有效箱體【課】E3／N【未】
RECLAIM_MAX_BARS = 12            # 破底翻 reclaim：破底後 N 根內**收盤**返入面（建議 6–15）【未】
RECLAIM_INTRADAY_BONUS = 6.0     # 只有盤中 high 觸及（收盤未返）→ 降為加分，不再等於收盤口徑【統】v2.3:91
PRIOR_LEVEL_TOUCHES = 2          # F7：回踩／插穿位必須是**先決**支撐/阻力 → 之前至少 N 次觸及且守住【課】E1/E2＋【統】F7(+42.6pp)
PRIOR_LEVEL_TOL_ATR = 0.5        # 觸及判定容差（×ATR14）【未】
PRIOR_LEVEL_MIN_SPAN = 10        # 計入的觸及须跨至少 N 根（不是一段橫盤算多次）【未】
PRIOR_LEVEL_TOUCH_GAP = 5        # 相鄰兩次觸及至少相隔 N 根【未】
NECK_RECLAIM_TOL_ATR = 0.5       # 「跌破/突破頸線後又收回」的判定容差（×ATR14）【未】
# 規則 3 的第二條防線【課】使用者批准（2026-12-01）：頸線相對「兩腳均價／兩頂均價」的深度上限，
# 超過 → 那兩腳（兩頂）之間根本不是回檔而是跨結構反轉，不宣稱雙底/雙頂。
# ALSN 2026-11 就是這型：兩頂 132.08/131.21，中間先跌到 104.84（深度 20.4%、27×ATR14）。
# 兩種口徑都要能配：%（neck_max_depth_pct）與 ×ATR14（neck_max_depth_atr_multiple）；0＝該口徑不設限。
NECK_MAX_DEPTH_PCT = 0.0          # 百分點【未】（工程判斷，取決於快取分布，见 config 註解）
NECK_MAX_DEPTH_ATR_MULTIPLE = 0.0  # ×ATR14【未】

# 規則 8 例外（頸線曾被完成突破後又收回，是否仍准留榜）的環境覆蓋。
# 三個引擎共用這一個變數（pullback / head_shoulder 都 import 本檔 resolve_rules）。
# 命名對齊倉內既有 HERMES_* 風格（pullback 的 HERMES_SCAN_SHORT_MIRROR、vcp 的 HERMES_VCP_*）。
#   未設定 → 用 config 的 keep_reclaimed_neck；config 也沒有 → 預設 False＝嚴格。
#   0/off/no/false/空字串 → 嚴格（曾被突破過就失效，不因後來收回而留）【課】使用者明確指令
#   1/on/yes/true        → 寬口徑（保留「破而復返」例外，記 detail.neck_reclaimed）
NECK_RECLAIM_ENV = 'HERMES_KEEP_RECLAIMED_NECK'
# 規則 3 加嚴（頸線候選全檢查）的環境覆蓋：HERMES_BREAK_CHECK_ALL_NECKLINES=0 → 退回
# 「只看兩腳之間最深谷/最高峰那一條頸線」的舊口徑；1 → 全檢查（預設）。
NECK_ALL_ENV = 'HERMES_BREAK_CHECK_ALL_NECKLINES'
# 防線三（上一段結構頸線）的環境覆蓋：HERMES_BREAK_CHECK_PREV_STRUCTURE=0 → 關掉
NECK_PREV_ENV = 'HERMES_BREAK_CHECK_PREV_STRUCTURE'
_ENV_TRUE = ('1', 'on', 'yes', 'true')
_ENV_FALSE = ('0', 'off', 'no', 'false', '')


def env_flag(name):
    """回傳 True/False；環境變數未設定或無法解讀 → None（表示不覆蓋 config）。"""
    raw = os.environ.get(name)
    if raw is None:
        return None
    s = raw.strip().lower()
    if s in _ENV_TRUE:
        return True
    if s in _ENV_FALSE:
        return False
    return None


# 規則開關：預設 production 全開；cfg['legacy']=True（或直接傳 RULES_LEGACY 語意的 cfg）
# → 原倉逐欄一致路徑，判定與舊画法都不變，tests/verify_*.py 用它跟原倉比對。
RULES_DEFAULT = {'feet_pair': True,        # 規則 2：兩腳配對容差（% + ATR 雙條件）
                 'neck_invalidate': True,  # 規則 3：頸線已被突破 → 形態作廢
                 'marks_new': True,        # 規則 1：只標兩腳 + 連接兩腳的線（不画雙底/雙頂區箱體）
                 'box_atr': True,          # 規則 5：箱體波幅 ≥ box_min_atr_multiple×ATR14
                 'prior_level': True,      # 規則 6（F7）：回踩／插穿位必須是先決支撐/阻力
                 'split_2b': True,         # 規則 7：2B（同一根收回）與 reclaim（破底後 N 根收盤返入面）拆開
                 'pattern_completed': True,  # 規則 8：形態被「完成突破」才失效（已收回則留 + 信號點須在未完成側）
                 'keep_reclaimed': False,  # 規則 8 例外：突破後又收回是否仍准留榜（使用者口徑＝曾被突破就失效，預設不留）
                 'neck_all_candidates': False,  # 規則 3 對照開關（預設關）：兩腳之間每一條候選頸線都驗
                                          #   已量測：開啟後 kill 75.1%（fb 78%／pullback 74%／hs 76%），僅供對照
                 'neck_depth': True,      # 規則 3 防線二：頸線深度上限（參數預設 0＝不設限）
                                          #   已量測：深度口徑無法分辨 ALSN 型配對（ALSN 19–20% 落在 p50 16% 附近）
                  'fib_direct_signal': True,  # 規則 9（2026-12-02）：回調達 0.618 附近＋籌碼/支撐即出信號
                  'rename_terms': True,
                  'wave_limit': True,   # 第八輪步驟1（2026-12-02）：超過第二個上漲波段不做（回調買點只用第 1、2 段）
                  'zone_hold': True,   # 規則 10（2026-12-04）：兩腳/兩頂水準帶形態完成後被收盤連續擊穿 → 配對作廢
                  'neck_prev_structure': False}  # 規則 3 對照開關（預設關）：形態起點之前的頸線也不能被穿越
                                          #   已量測：開啟後 kill 61.2%（fb 75%／pullback 47%／hs 88%），僅供對照 規則 3 加嚴：兩腳之間每一條候選頸線都被檢查過，任一在信號日前被完成突破 → 形態作廢
RULES_LEGACY = {'feet_pair': False, 'neck_invalidate': False, 'marks_new': False,
                'box_atr': False, 'prior_level': False, 'split_2b': False,
                'pattern_completed': False, 'keep_reclaimed': False,
                'neck_all_candidates': False, 'neck_depth': False,
                'neck_prev_structure': False,
                'rename_terms': False,
                'wave_limit': False,
                'zone_hold': False,
                'fib_direct_signal': False}


def resolve_rules(cfg) -> dict:
    """規則開關解析。cfg['legacy']=True → 全關（原倉逐欄一致路徑）。
    個別開關支援別名（呼叫端寫法與 skill_rules 的用詞對齊）：
      feet_pair / neck_invalidate / marks_new
      box_atr            ← require_box_min_atr
      prior_level        ← require_prior_level
      pattern_completed  ← pattern_completed_invalidates
      keep_reclaimed     ← keep_reclaimed_neck / pattern_completed_keep_reclaimed
    keep_reclaimed（預設 False＝嚴格）另外可用環境變數 HERMES_KEEP_RECLAIMED_NECK 覆蓋，
    環境變數優先於 config；legacy 路徑不受影響（pattern_completed 在 legacy 恆 False，
    allow_reclaim 一律 False，原倉行為完整保留）。"""
    cfg = cfg or {}
    r = dict(RULES_LEGACY) if cfg.get('legacy') else dict(RULES_DEFAULT)
    # 把 legacy 標記帶進 rules：marks 層的新畫法（箱體緊緻化 2026-12-03）必須跳過，
    # 否則「原倉逐欄一致」的比對基準會被 marks 衍生欄位污染。
    r["legacy"] = bool(cfg.get('legacy'))
    # box_* （箱體品質閘，2026-12-03）不在 RULES_DEFAULT 白名單內 → 從 cfg 透傳進 rules，
    # 否則 config 寫的 box_tighten / box_count_in_rules 永遠讀不到（這個坑實測踩過：
    # A/B 兩組跑出來一模一樣）。legacy 路徑一律關掉，保住逐欄比對基準。
    if r["legacy"]:
        r["box_tighten"] = False
        r["box_count_in_rules"] = False
    else:
        for _k, _v in cfg.items():
            if str(_k).startswith("box_"):
                r[_k] = _v
    aliases = {'box_atr': ('box_atr', 'require_box_min_atr'),
               'prior_level': ('prior_level', 'require_prior_level'),
               'pattern_completed': ('pattern_completed', 'pattern_completed_invalidates'),
               'keep_reclaimed': ('keep_reclaimed', 'keep_reclaimed_neck',
                                  'pattern_completed_keep_reclaimed'),
               'neck_all_candidates': ('neck_all_candidates', 'break_check_all_necklines'),
               'neck_depth': ('neck_depth', 'require_neck_max_depth'),
               'neck_prev_structure': ('neck_prev_structure', 'break_check_prev_structure')}
    for k in RULES_DEFAULT:
        for key in aliases.get(k, (k,)):
            if key in cfg:
                r[k] = bool(cfg[key])
    _env = env_flag(NECK_RECLAIM_ENV)
    if _env is not None:
        r['keep_reclaimed'] = _env
    _env2 = env_flag(NECK_ALL_ENV)
    if _env2 is not None:
        r['neck_all_candidates'] = _env2
    _env3 = env_flag(NECK_PREV_ENV)
    if _env3 is not None:
        r['neck_prev_structure'] = _env3
    return r


def get_list_filters() -> dict:
    """榜單門檻沿用原倉：主掃描段無門檻（分帶/榜單在 combine），回 {}。"""
    return {}


def zone_hold_ok(frame, start_idx: int, level: float, pct: float, streak: int,
                 side: str, deep_pct: float = 0.0) -> bool:
    """規則 10（2026-12-04 使用者口徑）：雙底/雙頂「水準帶自身」在形態完成後不得被
    收盤連續擊穿——side='bottom'：start_idx 之後不得連續 streak 根收盤低於
    level×(1−pct/100)（雙底下沿）；side='top'：不得連續 streak 根收盤高於
    level×(1+pct/100)（雙頂上沿）。被击穿 → False（配對作廢）。
    deep_pct>0 時複合生效：單一根收盘越過 level×(1∓deep_pct/100) 即作廢，不必湊連續。
    只查收盤、只查形態完成之後的窗口（破底/假突破那根本身屬形態程序，不計）。
    pullback 掃描器有鏡像版本（翻轉幀內聯判），本函數用於真實價格幀（fb/hs）。"""
    try:
        lvl = float(level)
    except (TypeError, ValueError):
        return True
    if not np.isfinite(lvl) or lvl <= 0:
        return True
    closes = frame['Close'].astype(float).to_numpy()
    p = float(pct) / 100.0
    pd_ = float(deep_pct) / 100.0
    run = 0
    for k in range(int(start_idx) + 1, len(closes)):
        c = float(closes[k])
        if side == 'bottom':
            bad = (lvl - c) / lvl > p
            deep = pd_ > 0 and (lvl - c) / lvl > pd_
        else:
            bad = (c - lvl) / lvl > p
            deep = pd_ > 0 and (c - lvl) / lvl > pd_
        if deep:
            return False
        if bad:
            run += 1
            if run >= max(1, int(streak)):
                return False
        else:
            run = 0
    return True


# ------------------------------------------------ 兩腳配對 / 頸線失效（三引擎同語意）

def feet_params(cfg) -> dict:
    cfg = cfg or {}
    return {
        'max_diff_pct': float(cfg.get('feet_max_level_diff_pct', FEET_MAX_LEVEL_DIFF_PCT)),
        'max_atr_mult': float(cfg.get('feet_max_atr_multiple', FEET_MAX_ATR_MULTIPLE)),
        'atr_period': int(cfg.get('feet_atr_period', ATR_PERIOD)),
        'min_bars': int(cfg.get('feet_min_bars', FEET_MIN_BARS)),
        'max_bars': int(cfg.get('feet_max_bars', FEET_MAX_BARS)),
        'invalid_pct': float(cfg.get('break_invalid_pct', BREAK_INVALID_PCT)),
        'invalid_streak': int(cfg.get('break_invalid_streak', BREAK_INVALID_STREAK)),
        'invalid_lookback': int(cfg.get('break_invalid_lookback_bars', 0)),
        'box_min_atr_mult': float(cfg.get('box_min_atr_multiple', BOX_MIN_ATR_MULTIPLE)),
        'reclaim_max_bars': int(cfg.get('reclaim_max_bars', RECLAIM_MAX_BARS)),
        'reclaim_intraday_bonus': float(cfg.get('reclaim_intraday_bonus', RECLAIM_INTRADAY_BONUS)),
        'prior_touches': int(cfg.get('prior_level_touches', PRIOR_LEVEL_TOUCHES)),
        'prior_tol_atr': float(cfg.get('prior_level_tol_atr', PRIOR_LEVEL_TOL_ATR)),
        'prior_min_span': int(cfg.get('prior_level_min_span', PRIOR_LEVEL_MIN_SPAN)),
        'prior_touch_gap': int(cfg.get('prior_level_touch_gap', PRIOR_LEVEL_TOUCH_GAP)),
        'neck_max_depth_pct': float(cfg.get('neck_max_depth_pct', NECK_MAX_DEPTH_PCT) or 0.0),
        'neck_max_depth_atr': float(cfg.get('neck_max_depth_atr_multiple',
                                             NECK_MAX_DEPTH_ATR_MULTIPLE) or 0.0),
        'neck_candidate_mode': str(cfg.get('neck_candidate_mode', 'first')).strip().lower(),
        # 規則 10（2026-12-04）：zone_hold 閘門的複合深擊穿口徑（單位 %；0＝關）。
        # 连续 invalid_streak 根收盘越過水準帶 invalid_pct% **或** 單一根越過 zone_hold_deep_pct%
        # → 配對作廢。ESLT/PTGX/TXN 那類 -5%~-10% 的深擊穿不依賴湊滿連續根數。
        'zone_deep_pct': float(cfg.get('zone_hold_deep_pct', 3.0) or 0.0),
    }


def atr_at(frame, idx: int, period: int = ATR_PERIOD) -> float:
    """第 idx 根（含）往前 period 根的 TR 均值（與 _pullback_lib.atr_of 同一算法，
    只是錨在指定根、週期可給 14）。回傳 0.0 表示算不出來（該關掉 ATR 容差，不放松）。"""
    i = int(idx)
    if i < period:
        return 0.0
    seg = frame.iloc[i - period + 1:i + 1]
    if len(seg) < period:
        return 0.0
    prev_close = seg['Close'].shift(1)
    tr = pd.concat([
        seg['High'] - seg['Low'],
        (seg['High'] - prev_close).abs(),
        (seg['Low'] - prev_close).abs(),
    ], axis=1).max(axis=1).dropna()
    if len(tr) == 0:
        return 0.0
    val = float(tr.mean())
    return val if np.isfinite(val) and val > 0 else 0.0


def atr_series(frame, period: int = ATR_PERIOD):
    """整段 frame 的 ATR 序列（TR 的 rolling mean），位置索引對齊 frame。"""
    prev_close = frame['Close'].shift(1)
    tr = pd.concat([
        frame['High'] - frame['Low'],
        (frame['High'] - prev_close).abs(),
        (frame['Low'] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return tr.rolling(int(period), min_periods=int(period)).mean().to_numpy()


def feet_pair_ok(gap: int, p_left: float, p_right: float, fp: dict,
                 min_gap: int = MIN_DOUBLE_STRUCTURE_GAP, atr: float | None = None) -> bool:
    """雙頂/雙底「兩腳配得準」硬門檻（超過容許範圍 → 不宣稱雙頂/雙底、不進榜）：
      * 間隔 gap ∈ [max(結構最小間隔, feet_min_bars), feet_max_bars]
      * 兩腳價位差 pct_diff(左腳, 右腳) × 100 <= feet_max_level_diff_pct
      * **AND**（給到 atr 時）兩腳絕對價差 <= feet_max_atr_multiple × ATR14
        → 低價股 3% 太鬆、高價股太緊的尺度問題用 ATR 正規化補（skill_rules §5 第 3 列）。
    打分裡 `max(0, 15 - pct_diff*500)` 本來就偏好價差最小 → 候選中差最小者勝出。"""
    lo = max(int(min_gap), int(fp['min_bars']))
    if not (lo <= int(gap) <= int(fp['max_bars'])):
        return False
    if pct_diff(p_left, p_right) * 100.0 > fp['max_diff_pct'] + 1e-12:
        return False
    mult = float(fp.get('max_atr_mult', 0.0) or 0.0)
    if mult > 0 and atr and atr > 0:
        if abs(float(p_left) - float(p_right)) > mult * float(atr) + 1e-12:
            return False
    return True


def box_envelope_atr(frame, li: int, lj: int):
    """箱體 = 兩腳跨度 [li, lj]（含端點）的 actual High/Low 包絡；
    回傳 (lo, hi, 波幅 hi-lo)。"""
    seg = frame.iloc[int(li):int(lj) + 1]
    if len(seg) == 0:
        return None, None, 0.0
    lo = float(seg['Low'].min())
    hi = float(seg['High'].max())
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return None, None, 0.0
    return lo, hi, hi - lo


def prior_level_touch_count(frame, level: float, before_idx: int, side: str, atr: float,
                            tol_atr: float = PRIOR_LEVEL_TOL_ATR,
                            touch_gap: int = PRIOR_LEVEL_TOUCH_GAP,
                            first_idx: int = 0) -> int:
    """F7「先決支撐/阻力」的觸及計數：在 before_idx（不含）之前，數「觸及該水準**且守住**」的根。
      * side='support'：Low ≤ level + tol 且 Close ≥ level − tol（踩上去收回上方）
      * side='resist' ：High ≥ level − tol 且 Close ≤ level + tol（頂上去收回下方）
      * tol = tol_atr × ATR；相鄰兩次觸及至少相隔 touch_gap 根（一段橫盤只算一次）。
    回傳計數（呼叫端再用 prior_level_touches / prior_level_min_span 判是否成立）。
    註：pullback 做空在鏡像幀上跑，'support' 在鏡像空間 = 真實的壓力位，語意自動對稱。"""
    if level is None or before_idx <= 0 or not atr or atr <= 0:
        return 0
    tol = float(tol_atr) * float(atr)
    hi_a = frame['High'].to_numpy()
    lo_a = frame['Low'].to_numpy()
    cl_a = frame['Close'].to_numpy()
    last = None
    n = 0
    for i in range(max(0, int(first_idx)), min(int(before_idx), len(cl_a))):
        lv, hv, cv = float(lo_a[i]), float(hi_a[i]), float(cl_a[i])
        if not (np.isfinite(lv) and np.isfinite(hv) and np.isfinite(cv)):
            continue
        if side == 'support':
            hit = (lv <= level + tol) and (cv >= level - tol)
        else:
            hit = (hv >= level - tol) and (cv <= level + tol)
        if not hit:
            continue
        if last is not None and i - last < int(touch_gap):
            continue
        last = i
        n += 1
    return n


def neckline_level(frame, li: int, lj: int, side: str):
    """兩腳之間的中間極值 = 該雙頂/雙底的頸線水準（傳入幀的本地索引）。
    side='bottom'（雙底）→ 中間最高 High；side='top'（雙頂）→ 中間最低 Low。
    回傳 (level, idx)；兩腳相鄰（無中間段）回傳 (None, None)。"""
    if lj - li < 2:
        return None, None
    seg = frame.iloc[li + 1:lj]
    if len(seg) == 0:
        return None, None
    lo = float(seg['Low'].min())
    hi = float(seg['High'].max())
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return None, None
    if side == 'bottom':
        idx = li + 1 + int(np.nanargmax(seg['High'].to_numpy()))
        return hi, idx
    idx = li + 1 + int(np.nanargmin(seg['Low'].to_numpy()))
    return lo, idx


def neck_already_broken(df, neck: float, anchor_idx: int, side: str,
                        invalid_pct: float = BREAK_INVALID_PCT,
                        streak: int = BREAK_INVALID_STREAK,
                        lookback_bars: int = 0,
                        allow_reclaim: bool = False,
                        atr: float = 0.0,
                        tol_atr: float = NECK_RECLAIM_TOL_ATR,
                        start_idx: int = 0):
    """「已被突破過的雙頂/雙底一律失效」：在 anchor_idx（形態自身的破底日／突破日，含）
    之前，只要收盤已**有效**越過該形態的頸線，該形態作廢（不進榜、不画線）。
      * 雙底（side='bottom'）頸線在兩腳之上 → 向上突破（形態完成方向）：
          收盤 > 頸線 + break_invalid_pct%×|頸線|  或  連續 streak 根收盤 > 頸線
      * 雙頂（side='top'）頸線在兩頂之下 → 向下突破（形態完成方向）：
          收盤 < 頸線 − break_invalid_pct%×|頸線|  或  連續 streak 根收盤 < 頸線
    allow_reclaim=True（規則 8 pattern_completed_invalidates）：突破後又**收回**未完成側
      （收回幅度 ≥ tol_atr×ATR14）→ 不作廢，回傳 reclaimed=True（呼叫端記 neck_reclaimed）。
    lookback_bars > 0 時只回看 anchor_idx 前 N 根（0 = 整個掃描切片，預設）。
    回傳 (首次成立的 idx 或 None, 判據名, 是否已收回)。"""
    if neck is None or anchor_idx <= 0:
        return None, None, False
    closes = df['Close'].astype(float).to_numpy()
    p = float(invalid_pct) / 100.0
    # 容差用 |頸線水準| 計算 → 在 pullback 做空鏡像幀（價格為負）上也等價於
    # 真實幀的「收盤越過頸線 N%」，不會因符號跑掉。
    mag = p * abs(float(neck))
    up_line = float(neck) + mag
    dn_line = float(neck) - mag
    tol = (float(tol_atr) * float(atr)) if (allow_reclaim and atr) else mag
    lb = int(lookback_bars or 0)
    # 【課】使用者口徑（2026-12-01）：只問「這個形態從成形（左腳／左頂）到信號日之間，
    # 頸線是否曾被完成突破」→ 起點 = 形態自身起點（呼叫端傳 start_idx）；
    # 形態成形之前的價格穿越不算（那時候還沒有這個形態）。
    # break_invalid_lookback_bars>0 = 額外再往前多看 N 根（對照檔用，預設 0）。
    start = max(0, int(start_idx or 0))
    if lb > 0:
        start = max(0, start - lb)
    end = min(int(anchor_idx), len(closes))
    run = 0
    first_i = None
    rule = None
    for i in range(start, end):
        c = float(closes[i])
        if not np.isfinite(c):
            run = 0
            continue
        if side == 'bottom':
            if c > up_line:
                first_i, rule = i, 'pct'
                break
            run = run + 1 if c > neck else 0
        else:
            if c < dn_line:
                first_i, rule = i, 'pct'
                break
            run = run + 1 if c < neck else 0
        if streak and run >= int(streak):
            first_i, rule = i, 'streak'
            break
    if first_i is None:
        return None, None, False
    if not allow_reclaim:
        return first_i, rule, False
    # 規則 8：突破之後又收回到「未完成」那一側（含 tol）→ 形態沒有真正走完，保留。
    for i in range(first_i + 1, end):
        c = float(closes[i])
        if not np.isfinite(c):
            continue
        if side == 'bottom' and c <= float(neck) - tol:
            return first_i, rule, True
        if side == 'top' and c >= float(neck) + tol:
            return first_i, rule, True
    return first_i, rule, False


def neckline_candidates(frame, li: int, lj: int, side: str, pivot_window: int = SWING_WINDOW,
                        mode: str = 'first'):
    # 回傳 [(idx, level), ...]：兩腳之間每一條候選頸線＋它在傳入幀里的位置（突破只從該日起算）。
    """兩腳 [li, lj]（本地索引，不含端點）之間**所有**可以畫成頸線的擺動極值水準。
      * side='bottom'（雙底，頸線在腳之上）→ 中間的擺動高點（±pivot_window 的局部最高 High）
      * side='top'   （雙頂，頸線在腳之下）→ 中間的擺動低點（±pivot_window 的局部最低 Low）
    回傳依「最容易被收盤穿越」排序的清單：雙底由低到高、雙頂由高到低，
    第一條就是**最淺**的那條頸線；清單最後補上 neckline_level() 的絕對極值，
    因此本函數的口徑永遠比「只取中間最深谷/最高峰」更嚴，不會更鬆。
    動機【課】使用者指令「所有雙頂或雙底只要曾被突破過就失效」＋「你找的腳不够準」：
    只盯最深的那條頸線，會讓 ALSN 2026-11 那種「兩個頂之間先跌了 20%（132→104.84）
    再收回 131」的跨結構配對被當成沒被突破的雙頂留榜。"""
    i, j = int(min(li, lj)), int(max(li, lj))
    if j - i < 2 or frame is None or len(frame) == 0:
        return []
    hi_a = pd.to_numeric(frame['High'], errors='coerce').to_numpy(dtype=float)
    lo_a = pd.to_numeric(frame['Low'], errors='coerce').to_numpy(dtype=float)
    w = max(1, int(pivot_window or SWING_WINDOW))
    n = len(frame)
    out = []          # [(本地 idx, 水準)]
    for k in range(i + 1, j):
        if k < 0 or k >= n:
            continue
        a, b = max(0, k - w), min(n, k + w + 1)
        if side == 'bottom':
            v = hi_a[k]
            seg = hi_a[a:b]
            if np.isfinite(v) and np.isfinite(seg).any() and v >= float(np.nanmax(seg)) - 1e-12:
                out.append((int(k), float(v)))
        else:
            v = lo_a[k]
            seg = lo_a[a:b]
            if np.isfinite(v) and np.isfinite(seg).any() and v <= float(np.nanmin(seg)) + 1e-12:
                out.append((int(k), float(v)))
    abs_level, abs_idx = neckline_level(frame, i, j, side)
    if abs_level is not None:
        out.append((None, float(abs_level)))   # None＝沿用呼叫端起點（全切片回看，原嚴格語意）
    best = {}                      # 同一水準只留一個：絕對極值（idx=None＝全切片回看）優先
    for idx_x, lvl in out:
        key = round(lvl, 6)
        if key not in best or (idx_x is None and best[key][0] is not None):
            best[key] = (idx_x, float(lvl))
    uniq = list(best.values())
    if not uniq:
        return []
    uniq.sort(key=lambda t: t[1], reverse=(side == 'top'))   # 最容易被穿越的排前面
    m = str(mode or 'first').strip().lower()
    if m == 'extreme':      # 舊口徑：只驗兩腳之間的絕對極值
        return [t for t in uniq if t[0] is None] or uniq[-1:]
    if m == 'first':        # 絕對極值＋左腳之後第一條中間擺動極值（形態最初的頸線）
        piv = [t for t in uniq if t[0] is not None]
        keep = [t for t in uniq if t[0] is None]
        if piv:
            keep.append(min(piv, key=lambda t: t[0]))
        return keep
    return uniq            # all：中間每一條擺動極值


def neck_depth_ok(neck, level_a: float, level_b: float, atr: float,
                  max_pct: float = 0.0, max_atr: float = 0.0) -> bool:
    """頸線深度：depth = ||頸線| − |兩腳(兩頂)均價||；回傳 False = 太深（跨結構配對）。
      * depth / 均價 × 100 > neck_max_depth_pct → False
      * depth > neck_max_depth_atr_multiple × ATR14 → False
    基準取 abs()，所以在 pullback 的做空鏡像幀（負價）上也等價真實幀口徑。
    max_pct/max_atr 為 0 → 該口徑不設限；頸線缺失或均價為 0 → 不拦（不放松別的條件）。"""
    if neck is None:
        return True
    base = (abs(float(level_a)) + abs(float(level_b))) / 2.0
    if not base or base <= 0:
        return True
    depth = abs(abs(float(neck)) - base)
    if max_pct and depth / base * 100.0 > float(max_pct) + 1e-9:
        return False
    if max_atr and atr and float(atr) > 0 and depth > float(max_atr) * float(atr) + 1e-9:
        return False
    return True


def prev_structure_level(frame, li: int, side: str, pivot_window: int = SWING_WINDOW,
                           lookback: int = 120):
    """形態起點（左腳／左頂 li）**之前**最近的一個擺動極值：
      * side='top'   （雙頂）→ li 之前最近的擺動**低點**（上一段上升結構的頸線）
      * side='bottom'（雙底）→ li 之前最近的擺動**高點**
    回傳 (idx, level)；找不到回傳 None。
    用途：形態成形之後收盤若穿越了這條「上一段結構」的頸線，說明兩個頂（腳）之間發生的不是回檔，
    而是整段結構已破＋另起一頭 → 該雙頂/雙底屬跨結構配對，不作數【課】ALSN 2026-11。"""
    i = int(li)
    if frame is None or i <= 0:
        return None
    hi_a = pd.to_numeric(frame['High'], errors='coerce').to_numpy(dtype=float)
    lo_a = pd.to_numeric(frame['Low'], errors='coerce').to_numpy(dtype=float)
    w = max(1, int(pivot_window or SWING_WINDOW))
    n = len(frame)
    for k in range(i - 1, max(-1, i - 1 - int(lookback)), -1):
        if k < w or k >= n - w:
            continue
        if side == 'top':
            v = lo_a[k]
            seg = lo_a[k - w:k + w + 1]
            if np.isfinite(v) and np.isfinite(seg).any() and v <= float(np.nanmin(seg)) + 1e-12:
                return (int(k), float(v))
        else:
            v = hi_a[k]
            seg = hi_a[k - w:k + w + 1]
            if np.isfinite(v) and np.isfinite(seg).any() and v >= float(np.nanmax(seg)) - 1e-12:
                return (int(k), float(v))
    return None


def neck_prev_tol(prev_level, invalid_pct: float = None) -> float:
    """防線三的容差：沿用同一把尺 break_invalid_pct%（對 |prev_level| 取比例），
    避免擦線 0.1% 也判跨結構配對。"""
    p = float(invalid_pct if invalid_pct is not None else BREAK_INVALID_PCT)
    return abs(float(prev_level)) * p / 100.0


def neck_vs_prev_structure_ok(neck, prev_level, side: str, tol: float = 0.0) -> bool:
    """形態自己的頸線 vs「形態起點之前那段結構的擺動極值」：
      * side='top'   （雙頂）：兩頂之間的谷若比左頂之前的擺動低點**還低** → 上一段結構已被跌破，
        兩個頂屬跨結構配對 → False（ALSN 2026-11：左頂 132.08 之前的擺動低點 120.28，
        兩頂之間的谷 104.84 < 120.28 → 這組雙頂作廢）。
      * side='bottom'（雙底）：對稱 — 兩腳之間的反彈高點若比左腳之前的擺動高點**還高** → False。
    用水準 abs() 比較，所以在 pullback 的做空鏡像幀（負價）上等價真實幀口徑。"""
    if neck is None or prev_level is None:
        return True
    # 鏡像幀（pullback 做空把價格取負）→ 先還原成真實價的方向再比較，否則不等號會反向
    sgn = -1.0 if (float(neck) < 0 or float(prev_level) < 0) else 1.0
    n, pv = sgn * float(neck), sgn * float(prev_level)
    if side == 'top':
        return n >= pv - float(tol or 0.0)     # 雙頂：谷底不得低於左頂之前的擺動低點
    return n <= pv + float(tol or 0.0)         # 雙底：反彈高點不得高於左腳之前的擺動高點


def neck_any_broken(df, necks, anchor_idx: int, side: str,
                    invalid_pct: float = BREAK_INVALID_PCT,
                    streak: int = BREAK_INVALID_STREAK,
                    lookback_bars: int = 0,
                    allow_reclaim: bool = False,
                    atr: float = 0.0,
                    tol_atr: float = NECK_RECLAIM_TOL_ATR,
                    start_idx: int = 0):
    """規則 3（曾被突破過就失效）對**每一條候選頸線**都做一遍：
    只要有任何一條頸線在 anchor_idx 之前被「完成突破」→ 整個雙頂/雙底作廢。
    回傳 (首個成立的 idx, 判據名, 被突破的那條頸線水準, 是否已收回)。
    allow_reclaim（寬口徑，keep_reclaimed_neck=true 才用）：突破後又收回 → 該條頸線不算作廢，
    繼續看下一條更深的頸線（收回例外只救「同一條頸線破而復返」，不放過別的頸線已被穿越）。"""
    rescued = False                            # 寬口徑：曾被突破但已收回（要留痕跡給 detail/label）
    for item in (necks or []):
        if isinstance(item, (tuple, list)):
            lvl = float(item[1])
            at = int(start_idx or 0) if item[0] is None else max(int(start_idx or 0), int(item[0]))
        # （at 已在上面算好：絕對極值頸線用形態起點；較淺擺動頸線用它自己成立那天）
        else:                                  # 只給水準（舊呼叫端）→ 起點照 start_idx
            lvl, at = float(item), int(start_idx or 0)
        first_i, rule, rec = neck_already_broken(df, lvl, anchor_idx, side, invalid_pct, streak,
                                                 lookback_bars, allow_reclaim, atr, tol_atr, at)
        if first_i is not None:
            if allow_reclaim and rec:
                rescued = True
                continue
            return first_i, rule, lvl, rec
    return None, None, None, rescued


def signal_on_open_side(price: float, neck: float, side: str, tol: float = 0.0) -> bool:
    """規則 8 的位置判據：信號點必須還在「形態未完成」那一側。
      * 雙頂（side='top'，回調買點＝做多）→ 買點必須 ≥ 頸線（−tol）；跌破頸線就是 M 已走完。
      * 雙底（side='bottom'，回調賣點＝做空）→ 賣點必須 ≤ 頸線（+tol）。
    price/neck 皆為真實（未鏡像）價格。"""
    if price is None or neck is None:
        return True
    if side == 'top':
        return float(price) >= float(neck) - float(tol)
    return float(price) <= float(neck) + float(tol)



# ---------------------------------------------------------------- 輔助函數（照抄原檔）

def local_extrema(df: pd.DataFrame, kind: str, lookback=90, window=SWING_WINDOW):
    sdf = df.tail(lookback).reset_index(drop=True)
    arr = sdf['Low'].to_numpy() if kind == 'low' else sdf['High'].to_numpy()
    idxs = []
    for i in range(window, len(sdf)-window):
        segment = arr[i-window:i+window+1]
        if kind == 'low':
            if arr[i] == np.nanmin(segment):
                if int(np.argmin(segment)) == window:
                    idxs.append(i)
        else:
            if arr[i] == np.nanmax(segment):
                if int(np.argmax(segment)) == window:
                    idxs.append(i)
    return sdf, idxs[-10:]


def avg_body(df):
    s = (df['Close'] - df['Open']).abs()
    return float(s.mean()) if len(s) else 0.0


def avg_tr(df):
    prev_close = df['Close'].shift(1)
    tr = pd.concat([
        df['High'] - df['Low'],
        (df['High'] - prev_close).abs(),
        (df['Low'] - prev_close).abs(),
    ], axis=1).max(axis=1)
    return float(tr.mean()) if len(tr.dropna()) else 0.0


def score_confirm_day(df, idx, bullish=True):
    if idx <= 0 or idx >= len(df):
        return 0.0
    row = df.iloc[idx]
    trailing = df.iloc[max(0, idx-20):idx]
    body = abs(row['Close'] - row['Open'])
    avg20_body = avg_body(trailing)
    avg20_vol = float(trailing['Volume'].mean()) if len(trailing) else 0.0
    score = 0.0
    if bullish and row['Close'] > row['Open']:
        score += 12
    if (not bullish) and row['Close'] < row['Open']:
        score += 12
    if avg20_body > 0 and body > avg20_body:
        score += 8
    if avg20_vol > 0 and row['Volume'] > avg20_vol:
        score += 8
    return score


def trailing_avg_dollar_volume(df, idx, days=20):
    if idx < 0 or idx >= len(df):
        return None
    left = max(0, idx - days + 1)
    seg = df.iloc[left:idx+1].dropna(subset=['Close', 'Volume'])
    if len(seg) == 0:
        return None
    dv = seg['Close'].astype(float) * seg['Volume'].astype(float)
    if len(dv) == 0:
        return None
    return float(dv.mean())


def liquidity_band_from_avg_dollar_volume(avg_dollar_volume):
    if avg_dollar_volume is None or not np.isfinite(avg_dollar_volume):
        return None
    if avg_dollar_volume >= 50_000_000:
        return '50m_plus'
    if avg_dollar_volume >= 20_000_000:
        return '20m_to_50m'
    return None


def pct_diff(a, b):
    denom = (abs(a)+abs(b))/2.0
    return abs(a-b)/denom if denom else 999


def valid_double_bottom_structure(sdf: pd.DataFrame, li: int, lj: int) -> bool:
    if lj <= li:
        return False
    if (lj - li) < MIN_DOUBLE_STRUCTURE_GAP:
        return False
    middle = sdf.iloc[li+1:lj]
    if len(middle) == 0:
        return False
    left_low = float(sdf.iloc[li]['Low'])
    right_low = float(sdf.iloc[lj]['Low'])
    threshold = min(left_low, right_low)
    if float(middle['Low'].min()) < threshold:
        return False
    return True


def valid_double_top_structure(sdf: pd.DataFrame, hi: int, hj: int) -> bool:
    if hj <= hi:
        return False
    if (hj - hi) < MIN_DOUBLE_STRUCTURE_GAP:
        return False
    middle = sdf.iloc[hi+1:hj]
    if len(middle) == 0:
        return False
    left_high = float(sdf.iloc[hi]['High'])
    right_high = float(sdf.iloc[hj]['High'])
    threshold = max(left_high, right_high)
    if float(middle['High'].max()) > threshold:
        return False
    return True


def _reclaim_strength(df, ev_idx: int, cf_idx: int, lookback: int = 20,
                      direction: str = '做多') -> dict:
    """2026-12-20（使用者）：「力度」——主導段 vs 反轉段的根數、燭身與跳空對比。

    做多（破底翻，使用者原話）：「翻回去的陽燭相對破底後下跌段的陰燭大，力度也就越強」、
    「上漲的根數少過下跌的根數就能收復失地」→ 破底段陰燭 vs 收復段陽燭。
    做空（假突破，2026-12-20 使用者第 3 點「SRRK 假突破的陰陽燭力度差也明顯」）→ 鏡像：
    突破段陽燭 vs 跌回段陰燭（跌回的陰燭根數越少、燭身越大、有沒有向下跳空 → 力度越強）。

    共同維度：
      rb_depth_pct   主導段幅度（做多：破底跌幅；做空：突破漲幅）
      rb_rebound_pct 反轉段幅度（做多：收復；做空：跌回）
      rb_eff         反轉效率 = 反轉幅度 / 主導段幅度（>1 代表全部收復／全部跌回）
      rb_rev_bars    反轉段根數（越少越強）
      rb_main_bars   主導段根數
      rb_body_ratio  反轉段平均燭身 / 主導段平均燭身
      rb_gap_pct     反轉那根相對前一日的跳空（做多向上跳空／做空向下跳空）
    合成分 reclaim_strength 0–100；**只做顯示、排序與前端篩選，不單獨否決任何信號**。
    """
    try:
        ev = int(ev_idx)
        cf = int(cf_idx)
        if cf < ev:
            cf = ev
        if ev < 1 or cf >= len(df):
            return {}
        st = max(0, ev - lookback)
        H = df['High'].values
        L = df['Low'].values
        O = df['Open'].values
        C = df['Close'].values
        short = (direction == '做空')
        if short:
            lo_pos = int(np.argmin(L[st:ev + 1])) + st      # 起漲點
            hi_pos = int(np.argmax(H[ev:cf + 1])) + ev      # 突破高（右頂）
            hi_px, lo_px = float(H[hi_pos]), float(L[lo_pos])
            if hi_px <= lo_px or lo_px <= 0:
                return {}
            depth = (hi_px - lo_px) / lo_px * 100.0
            rebound = (hi_px - float(C[cf])) / hi_px * 100.0
            eff = rebound / depth if depth > 1e-9 else 0.0
            # 反轉段 = 突破高之後的跌回段（陰燭）
            rev_o = O[hi_pos:cf + 1]
            rev_c = C[hi_pos:cf + 1]
            rev = rev_c < rev_o
            rev_bars = int(rev.sum())
            rev_bodies = (rev_o - rev_c) / np.where(rev_o > 0, rev_o, 1.0) * 100.0
            rev_max = float(rev_bodies[rev].max()) if rev_bars else 0.0
            rev_avg = float(rev_bodies[rev].mean()) if rev_bars else 0.0
            # 主導段 = 起漲點到突破高（陽燭）
            main_o = O[lo_pos:hi_pos + 1]
            main_c = C[lo_pos:hi_pos + 1]
            main_up = main_c > main_o
            main_bars = int(main_up.sum())
            main_bodies = (main_c - main_o) / np.where(main_o > 0, main_o, 1.0) * 100.0
            main_avg = float(main_bodies[main_up].mean()) if main_bars else 0.0
            gap = 0.0
            if cf > 0 and float(L[cf - 1]) > 0:
                gap = (float(L[cf - 1]) - float(O[cf])) / float(L[cf - 1]) * 100.0
            v_seg = float(df['Volume'].values[lo_pos:cf].mean()) if cf > lo_pos else float(df['Volume'].values[cf])
        else:
            hi_pos = int(np.argmax(H[st:ev + 1])) + st      # 起跌點（左頂）
            lo_pos = int(np.argmin(L[ev:cf + 1])) + ev      # 破底低
            hi_px, lo_px = float(H[hi_pos]), float(L[lo_pos])
            if hi_px <= lo_px or lo_px <= 0:
                return {}
            depth = (hi_px - lo_px) / hi_px * 100.0
            rebound = (float(C[cf]) - lo_px) / lo_px * 100.0
            eff = rebound / depth if depth > 1e-9 else 0.0
            rev_o = O[lo_pos:cf + 1]
            rev_c = C[lo_pos:cf + 1]
            rev = rev_c > rev_o                             # 收復段陽燭
            rev_bars = int(rev.sum())
            rev_bodies = (rev_c - rev_o) / np.where(rev_o > 0, rev_o, 1.0) * 100.0
            rev_max = float(rev_bodies[rev].max()) if rev_bars else 0.0
            rev_avg = float(rev_bodies[rev].mean()) if rev_bars else 0.0
            main_o = O[hi_pos:lo_pos + 1]
            main_c = C[hi_pos:lo_pos + 1]
            main_dn = main_c < main_o                       # 破底段陰燭
            main_bars = int(main_dn.sum())
            main_bodies = (main_o - main_c) / np.where(main_o > 0, main_o, 1.0) * 100.0
            main_avg = float(main_bodies[main_dn].mean()) if main_bars else 0.0
            gap = 0.0
            if cf > 0 and float(H[cf - 1]) > 0:
                gap = (float(O[cf]) - float(H[cf - 1])) / float(H[cf - 1]) * 100.0
            v_seg = float(df['Volume'].values[hi_pos:cf].mean()) if cf > hi_pos else float(df['Volume'].values[cf])
        # 2026-12-20（使用者）：燭身比 = 反轉段平均燭身比 與 最強單根燭身比 兩者取較大值
        _br_avg = (rev_avg / main_avg) if main_avg > 1e-9 else 0.0
        _br_max = (rev_max / main_avg) if main_avg > 1e-9 else 0.0
        body_ratio = max(_br_avg, _br_max)
        v_cf = float(df['Volume'].values[cf])
        vol_ratio = v_cf / v_seg if v_seg > 0 else 1.0
        s_eff = float(np.clip(eff / 1.2, 0, 1)) * 100.0
        s_bars = float(np.clip(1 - (rev_bars - 1) / 4.0, 0, 1)) * 100.0
        # 燭身分兩口徑取較大：單根反轉燭絕對幅度（/8%）與 相對主導段平均的倍數（/3 倍）
        s_body = float(np.clip(max(rev_max / 8.0, body_ratio / 3.0), 0, 1)) * 100.0
        s_gap = float(np.clip(gap / 5.0, 0, 1)) * 100.0
        return {
            'rb_depth_pct': round(depth, 2),
            'rb_rebound_pct': round(rebound, 2),
            'rb_eff': round(eff, 2),
            'rb_rev_bars': rev_bars,
            'rb_main_bars': main_bars,
            'rb_bull_bars': rev_bars if not short else main_bars,
            'rb_bear_bars': main_bars if not short else rev_bars,
            'rb_body_ratio': round(body_ratio, 2),
            'rb_body_ratio_avg': round(_br_avg, 2),
            'rb_max_body_pct': round(rev_max, 2),
            'rb_gap_pct': round(gap, 2),
            'rb_vol_ratio': round(vol_ratio, 2),
            'reclaim_strength': round(0.35 * s_eff + 0.25 * s_bars + 0.25 * s_body + 0.15 * s_gap, 1),
        }
    except Exception:
        return {}


def btdt_long_period(cfg) -> str:
    """破底翻「位置」要看的是破底前的**左側老箱體**（使用者指認的 MMSI 2026-01-14~02-25 箱體
    距 12 月破底已 230+ 根），8mo 切片（約 170 根）看不到。
    worker 會 getattr 到這個函數並多切一份長 frame 只餵 _breakout_position；
    **命中判定仍在原本 8mo 切片上跑，不被拉長**（不改變任何進榜結果）。
    """
    from core import hermes_core as _hc
    pm = getattr(_hc, 'PERIOD_MONTHS', {}) or {}
    p = (cfg or {}).get('position') or {}
    if not bool(p.get('enabled', True)):
        return ''
    per = str(p.get('long_period') or '2y').strip()
    return per if (per and per in pm) else ''


def _support_zone(df, ev_idx: int, px: float, tol_pct: float = 6.0, lookback: int = 250,
                  min_bars: int = 20, max_trend_pct: float = 15.0, side: str = 'both') -> dict | None:
    """2026-12-20（使用者）：破底翻「位置」——左側支撐區（做空時為壓力區）。

    使用者原話：「ZTS 破底的時候獲得左邊一個很大的橫行區支撐（2026-5-13 到 9-4）」、
    「MMSI 破底的時候獲得（1-14 到 2-25）箱體同時也算前高的支撐」、
    「箱體和支撐我覺得也可以用纏論的箱底線來輔助判斷」。

    做法：在破底前 lookback 根內，找「收盤一直在 px±tol% 內、且整段淨趨勢 <= max_trend_pct」
    的最長連續區間（容忍 3 個斷點）；該區間的 low（做空取 high）就是支撐（壓力）線，
    區間根數 = 這塊橫行區有多大，區間結束到破底的距離 = 這塊支撐還新不新鮮。
    """
    try:
        st = max(0, int(ev_idx) - int(lookback))
        C = df['Close'].values
        H = df['High'].values
        L = df['Low'].values
        n = len(df)
        hi_b = px * (1 + tol_pct / 100.0)
        lo_b = px * (1 - tol_pct / 100.0)
        if side == 'below':      # 做空（假突破）：箱體在突破高點**下方**（超買回落後跌破的那塊）
            hi_b, lo_b = px * 1.03, px * (1 - tol_pct / 100.0)
        elif side == 'above':    # 做多（破底翻）：箱體在破底低點**上方**
            hi_b, lo_b = px * (1 + tol_pct / 100.0), px * 0.97
        mask = [lo_b <= C[k] <= hi_b for k in range(st, n)]
        m = len(mask)
        best = None
        i = 0
        while i < m:
            if not mask[i]:
                i += 1
                continue
            j, gaps = i, 0
            while j + 1 < m:
                if mask[j + 1]:
                    j += 1
                elif gaps < 3:
                    j += 1
                    gaps += 1
                else:
                    break
            bars = j - i + 1
            if bars >= min_bars:
                a, b = st + i, st + j
                cc = C[a:b + 1]
                slope = float(np.polyfit(np.arange(len(cc)), cc, 1)[0])
                trend = slope * len(cc) / float(np.mean(cc)) * 100.0 if np.mean(cc) > 0 else 0.0
                if abs(trend) <= max_trend_pct:
                    cand = {'bars': int(bars), 'i1': int(a), 'i2': int(b),
                            'hi': float(np.max(H[a:b + 1])), 'lo': float(np.min(L[a:b + 1])),
                            'trend_pct': round(trend, 1), 'gap': int(ev_idx - b)}
                    if best is None or bars > best['bars']:
                        best = cand
            i = j + 1
        return best
    except Exception:
        return None


def _ma_pressure(df, idx: int, px: float, direction: str = '做空', period: int = 200,
                 slope_bars: int = 20, slope_full: float = 6.0, dev_full: float = 8.0) -> dict:
    """2026-12-20（使用者）長天期均線的「壓制／支撐」位置分。

    使用者原話：「PEG／LEN／BIRK 突破的時候受到斜率向下 200 天線壓制」——
    實測這三隻事件日 MA200 20 根斜率分別是 −0.63%／−3.01%／−2.10%，突破高點距均線
    +1.1%／+5.6%／+2.7%，全部貼在均線上方被壓回；PSMT／USFD 則是均線向上（+1.28%／+2.22%）、
    高點距均線 +8%／+19%，屬於「頂部假突破」型，這項自然拿 0 分。
    做空：斜率向下 + 高點貼均線 → 高分；做多鏡像（斜率向上 + 低點回踩均線）。
    **只做顯示與位置分，不否決任何信號。**
    """
    try:
        i = int(idx)
        if i < period + slope_bars:
            return {}
        ma = pd.Series(df['Close'].values[:i + 1]).rolling(period).mean().values
        now = float(ma[i])
        prev = float(ma[i - slope_bars])
        if np.isnan(now) or np.isnan(prev) or now <= 0 or prev <= 0:
            return {}
        slope = (now - prev) / prev * 100.0
        dev = (px - now) / now * 100.0
        if direction == '做空':
            s_slope = float(np.clip(-slope / slope_full, 0, 1)) if slope < 0 else 0.0
        else:
            s_slope = float(np.clip(slope / slope_full, 0, 1)) if slope > 0 else 0.0
        s_dev = float(np.clip(1 - abs(dev) / dev_full, 0, 1))
        return {
            'ma200': round(now, 2),
            'ma200_slope_pct': round(slope, 2),
            'ma200_dev_pct': round(dev, 2),
            'ma_score': round(100.0 * (0.5 * s_slope + 0.5 * s_dev), 1),
        }
    except Exception:
        return {}


def _prior_advance(df, ev_idx: int, lookback: int = 180, direction: str = '做多'):
    """破底（做空：突破）之前的主升（主跌）段：回傳 (幅度%, 起點價, 終點價)。

    用途一：區分「ATEN 那種強勁上漲段的回調」與「PINS 那種高位急跌」。
    用途二：據此算 0.618 回撤位（使用者：「處於第一段上漲的回調的 0.618 支撐處」）。
    """
    try:
        st = max(0, int(ev_idx) - int(lookback))
        H = df['High'].values
        L = df['Low'].values
        if direction == '做空':
            hi_pos = int(np.argmax(H[st:ev_idx + 1])) + st
            lo_pos = int(np.argmin(L[hi_pos:ev_idx + 1])) + hi_pos
            hi_px, lo_px = float(H[hi_pos]), float(L[lo_pos])
            return ((hi_px / lo_px - 1) * 100.0 if lo_px > 0 else 0.0), lo_px, hi_px
        lo_pos = int(np.argmin(L[st:ev_idx + 1])) + st
        hi_pos = int(np.argmax(H[lo_pos:ev_idx + 1])) + lo_pos
        lo_px, hi_px = float(L[lo_pos]), float(H[hi_pos])
        return ((hi_px / lo_px - 1) * 100.0 if lo_px > 0 else 0.0), lo_px, hi_px
    except Exception:
        return 0.0, 0.0, 0.0


def _breakout_position(df, ev_idx: int, cf_idx: int, fib_px: float, direction: str = '做多',
                       touches_before_foot=None, cfg: dict | None = None,
                       long_df=None) -> dict:
    """2026-12-20（使用者）：破底翻「位置」分（0–100）與其四個分項。

    使用者要求把破底翻分成**位置**與**力度**兩個方面各自判斷（不合成單一分數）：
      position_zone    左側支撐區：區間多大(bars) × 低點貼不貼支撐線(dev) × 支撐新不新鮮(gap)
      position_touch   左腳之前該水平被反覆測試的次數（ZTS 的 2026-05~09 大橫盤被測 16 次）
      position_fib     收復區中值貼合 0.618 的程度
      position_adv     破底前主升段幅度（強勁上漲的回調，位置意義更大）

    **只做顯示、排序與前端篩選，不否決任何信號**（使用者：形態成立才是唯一否決條件）。
    """
    p = dict(cfg or {})
    try:
        ev = int(ev_idx)
        cf = max(int(cf_idx), ev)
        if ev < 1 or cf >= len(df):
            return {}
        if direction == '做空':
            px = float(np.max(df['High'].values[ev:cf + 1]))
            px_pos = int(np.argmax(df['High'].values[ev:cf + 1])) + ev
        else:
            px = float(np.min(df['Low'].values[ev:cf + 1]))
            px_pos = int(np.argmin(df['Low'].values[ev:cf + 1])) + ev
        # 位置用長窗口找「左側老箱體」（命中判定不受影響：px/ev/cf 仍取自 8mo 短切片）
        zone_src, zone_ev = df, ev
        if long_df is not None and len(long_df) > len(df):
            try:
                _j = int(long_df.index.get_loc(df.index[ev]))
                if _j > 0:
                    zone_src, zone_ev = long_df, _j
            except Exception:
                pass
        z = _support_zone(zone_src, zone_ev, px,
                          tol_pct=float(p.get('zone_tol_pct_short' if direction == '做空' else 'zone_tol_pct',
                                            8.0 if direction == '做空' else 6.0)),
                          lookback=int(p.get('zone_lookback', 250)),
                          min_bars=int(p.get('zone_min_bars', 20)),
                          max_trend_pct=float(p.get('zone_max_trend_pct', 15.0)),
                          side='below' if direction == '做空' else 'both')
        adv, adv_lo, adv_hi = _prior_advance(zone_src, zone_ev,
                                            int(p.get('adv_lookback', 180)), direction)
        ma = _ma_pressure(zone_src, zone_ev, px, direction,
                          period=int(p.get('ma_period', 200)),
                          slope_bars=int(p.get('ma_slope_bars', 20)),
                          slope_full=float(p.get('ma_slope_full_pct', 6.0)),
                          dev_full=float(p.get('ma_dev_full_pct', 8.0)))
        if z:
            if direction == '做空':
                dev = (z['hi'] - px) / z['hi'] * 100.0 if z['hi'] > 0 else 0.0
            else:
                dev = (px - z['lo']) / z['lo'] * 100.0 if z['lo'] > 0 else 0.0
            s_bars = float(np.clip(z['bars'] / float(p.get('zone_bars_full', 60.0)), 0, 1))
            s_dev = float(np.clip(1 - abs(dev) / float(p.get('zone_dev_full_pct', 15.0)), 0, 1))
            s_gap = float(np.clip(1 - z['gap'] / float(p.get('zone_gap_full', 250.0)), 0, 1))
            zone = 100.0 * (0.45 * s_bars + 0.35 * s_dev + 0.20 * s_gap)
        else:
            dev = None
            zone = 0.0
        touch = 100.0 * float(np.clip((touches_before_foot or 0) / float(p.get('touch_full', 12.0)), 0, 1))
        # 0.618 回撤位（只用來顯示：破底低點落在前段主升段的 0.618 回撤附近，位置意義更強）。
        # 不進位置分——引擎本身已要求貼近 618 才出信號，這一項沒有鑑別力（2026-12-20 實測）。
        fib_dev = None
        if adv_hi > adv_lo > 0:
            if direction == '做空':
                fib_adv = adv_lo + 0.618 * (adv_hi - adv_lo)
            else:
                fib_adv = adv_hi - 0.618 * (adv_hi - adv_lo)
            if fib_adv > 0:
                fib_dev = (px - fib_adv) / fib_adv * 100.0
        s_adv = 100.0 * float(np.clip(adv / float(p.get('adv_full_pct', 80.0)), 0, 1))
        # 做空（假突破）多一項 MA200 壓制；做多維持 zone/touch/adv（實測破底翻多發生在 MA200 下方，
        # 均線對它是壓制而非支撐，加進來只會誤傷 ZTS 這種公認樣本）。
        if direction == '做空':
            w = p.get('weights_short') or {}
            w_zone = float(w.get('zone', 0.40))
            w_touch = float(w.get('touch', 0.20))
            w_adv = float(w.get('adv', 0.10))
            w_ma = float(w.get('ma', 0.30))
        else:
            w = p.get('weights') or {}
            w_zone = float(w.get('zone', 0.50))
            w_touch = float(w.get('touch', 0.30))
            w_adv = float(w.get('adv', 0.20))
            w_ma = 0.0
        ma_score = float(ma.get('ma_score') or 0.0)
        return {
            'pos_px': round(px, 4),
            'pos_zone_bars': int(z['bars']) if z else None,
            'pos_zone_lo': round(z['lo'], 4) if z else None,
            'pos_zone_hi': round(z['hi'], 4) if z else None,
            'pos_zone_dev_pct': None if dev is None else round(dev, 2),
            'pos_zone_gap_bars': int(z['gap']) if z else None,
            'pos_zone_trend_pct': z['trend_pct'] if z else None,
            'pos_adv_pct': round(adv, 1),
            'pos_fib_dev_pct': None if fib_dev is None else round(fib_dev, 2),
            'pos_f_zone': round(zone, 1),
            'pos_f_touch': round(touch, 1),
            'pos_f_fib': None,
            'pos_f_adv': round(s_adv, 1),
            'pos_f_ma': round(ma_score, 1),
            'ma200': ma.get('ma200'),
            'ma200_slope_pct': ma.get('ma200_slope_pct'),
            'ma200_dev_pct': ma.get('ma200_dev_pct'),
            'position_score': round(w_zone * zone + w_touch * touch + w_adv * s_adv + w_ma * ma_score, 1),
        }
    except Exception:
        return {}


def make_result(symbol, direction, pattern, zone, event_date, confirm_date, pullback_date, price, fib618, volume_feature, slowdown_feature, score, logic, recent_windows=None):
    return {
        'symbol': symbol,
        'direction': direction,
        'pattern': pattern,
        'zone': zone,
        'event_date': event_date.strftime('%Y-%m-%d'),
        'confirm_date': confirm_date.strftime('%Y-%m-%d'),
        'pullback_date': pullback_date.strftime('%Y-%m-%d'),
        'price': round(float(price), 2),
        'fib618': round(float(fib618), 2),
        'volume_feature': volume_feature,
        'slowdown_feature': slowdown_feature,
        'score': round(float(score), 1),
        'logic': logic,
        'recent_windows': recent_windows or [],
        '_sort_pullback': pullback_date,
        '_sort_event': event_date,
        '_sort_confirm': confirm_date,
    }


def build_recent_windows(df, points, bullish=True, max_windows=3, max_gap_days=3):
    if not points:
        return []
    ordered = sorted(points, key=lambda x: x['idx'])
    grouped = []
    current = [ordered[0]]
    for point in ordered[1:]:
        prev_date = df.index[current[-1]['idx']]
        point_date = df.index[point['idx']]
        gap_days = int((point_date - prev_date).days)
        if gap_days <= max_gap_days:
            current.append(point)
        else:
            grouped.append(current)
            current = [point]
    grouped.append(current)

    out = []
    for group in grouped[-max_windows:]:
        if bullish:
            rep = min(group, key=lambda x: (x['price_level'], x['idx']))
        else:
            rep = max(group, key=lambda x: (x['price_level'], -x['idx']))
        out.append({
            'start_date': df.index[group[0]['idx']].strftime('%Y-%m-%d'),
            'end_date': df.index[group[-1]['idx']].strftime('%Y-%m-%d'),
            'representative_date': df.index[rep['idx']].strftime('%Y-%m-%d'),
            'representative_price': round(float(rep['price_level']), 2),
            'count': len(group),
        })
    return out


# ---------------------------------------------------------------- 主掃描

def scan_long(symbol, df, rules: dict | None = None, cfg: dict | None = None, long_df=None):
    """破底翻做多：與原檔 scan_long 逐行一致，只在選中最佳 candidate 前
    把兩腳/破底/收復 idx 與水準值塞進 '_fb_idx'（供 marks 用）。
    rules（預設 production）套的新規則（legacy 路徑原判定逐字保留）：
      規則 2 兩腳配對容差（feet_min_bars / feet_max_bars / feet_max_level_diff_pct
            **AND** feet_max_atr_multiple×ATR14）
      規則 3 頸線已被突破 → 該雙底作廢（break_invalid_pct / break_invalid_streak）
      規則 5 箱體波幅 ≥ box_min_atr_multiple×ATR14
      規則 6 F7：被插穿的雙底水準必須是**先決支撐**（prior_level_touches 次、且至少一次在左腳之前）
      規則 7 拆 2B 與 reclaim：同一根插穿＋收盤返入面＝2B；真破底後 reclaim_max_bars 根內
            **收盤**返入面＝reclaim（盤中 high 觸及只算加分 reclaim_intraday_bonus，不再同等）"""
    if len(df) < 140:
        return None
    sdf, lows = local_extrema(df, 'low', 90, SWING_WINDOW)
    candidates = []
    base_offset = len(df) - len(sdf)
    rules = rules or resolve_rules(cfg)
    fp = feet_params(cfg)
    for i in range(len(lows)):
        for j in range(i+1, len(lows)):
            li, lj = lows[i], lows[j]
            if not valid_double_bottom_structure(sdf, li, lj):
                continue
            p1, p2 = float(sdf.iloc[li]['Low']), float(sdf.iloc[lj]['Low'])
            if pct_diff(p1, p2) > 0.03:
                continue
            atr14 = atr_at(df, base_offset + lj, fp['atr_period']) if (
                rules['feet_pair'] or rules['box_atr'] or rules['prior_level']
                or rules['pattern_completed']) else 0.0
            if rules['feet_pair'] and not feet_pair_ok(lj - li, p1, p2, fp, atr=atr14):
                continue   # 規則 2：間隔不在 15–80 根／價差 >3%／>0.5×ATR14 → 不宣稱雙底
            box_lo = box_hi = None
            box_width = box_width_atr = None
            if rules['box_atr']:
                box_lo, box_hi, box_width = box_envelope_atr(sdf, li, lj)
                if not box_width or not atr14 or box_width < fp['box_min_atr_mult'] * atr14:
                    continue     # 規則 5：箱體波幅 < box_min_atr_multiple×ATR14 → 小箱，不算有效箱體
            zone_low = min(p1, p2)
            post = sdf.iloc[lj+1:].copy()
            if len(post) < 3:
                continue
            breakdown_idx = None
            breakdown_mag = None
            confirm_idx = None
            signal_kind = None
            intraday_touch = False
            reclaim_low = reclaim_high = None
            if rules['split_2b']:
                # 規則 7：先分 2B（同一根插穿＋收盤返入面）與真破底（收盤也在水準下方）
                for k in range(lj+1, len(sdf)):
                    low = float(sdf.iloc[k]['Low'])
                    close = float(sdf.iloc[k]['Close'])
                    mag = (zone_low - min(low, close)) / zone_low
                    if not (0.005 <= mag <= 0.08):
                        continue
                    if low < zone_low * (1 - 0.005) and close >= zone_low:
                        breakdown_idx = k
                        breakdown_mag = mag
                        signal_kind = '2B'
                        confirm_idx = k          # 同一根收盤返入面即確認
                        body_lo = min(float(sdf.iloc[k]['Open']), float(sdf.iloc[k]['Close']))
                        body_hi = max(float(sdf.iloc[k]['Open']), float(sdf.iloc[k]['Close']))
                        reclaim_low, reclaim_high = body_lo, body_hi
                        break
                    if close < zone_low:
                        breakdown_idx = k
                        breakdown_mag = mag
                        signal_kind = 'reclaim'
                        break
                if breakdown_idx is None or breakdown_idx <= 0:
                    continue
                if signal_kind == 'reclaim':
                    prev_bar = sdf.iloc[breakdown_idx - 1]
                    reclaim_low = min(float(prev_bar['Open']), float(prev_bar['Close']))
                    reclaim_high = max(float(prev_bar['Open']), float(prev_bar['Close']))
                    lim = min(len(sdf), breakdown_idx + max(int(fp['reclaim_max_bars']), 1) + 1)
                    for k in range(breakdown_idx + 1, lim):
                        close = float(sdf.iloc[k]['Close'])
                        high = float(sdf.iloc[k]['High'])
                        if close >= reclaim_low:
                            confirm_idx = k
                            break
                        if high >= reclaim_low:
                            intraday_touch = True   # 只有盤中觸及 → 只算加分，不算收回
                    if confirm_idx is None:
                        continue     # reclaim_max_bars 根內收盤沒返入面 → 不成立（原倉可拖到幾十根）
            else:
                for k in range(lj+1, len(sdf)):
                    low = float(sdf.iloc[k]['Low'])
                    close = float(sdf.iloc[k]['Close'])
                    break_price = min(low, close)
                    mag = (zone_low - break_price) / zone_low
                    if 0.005 <= mag <= 0.08:
                        breakdown_idx = k
                        breakdown_mag = mag
                        break
                if breakdown_idx is None or breakdown_idx <= 0:
                    continue
                prev_bar = sdf.iloc[breakdown_idx - 1]
                reclaim_low = min(float(prev_bar['Open']), float(prev_bar['Close']))
                reclaim_high = max(float(prev_bar['Open']), float(prev_bar['Close']))
                for k in range(breakdown_idx + 1, len(sdf)):
                    close = float(sdf.iloc[k]['Close'])
                    high = float(sdf.iloc[k]['High'])
                    if close >= reclaim_low or high >= reclaim_low:
                        confirm_idx = k
                        break
                if confirm_idx is None:
                    continue
            if confirm_idx is None or breakdown_idx is None:
                continue
            if rules.get('zone_hold') and not rules.get('legacy'):
                if not zone_hold_ok(sdf, confirm_idx, zone_low,
                                    fp['invalid_pct'], fp['invalid_streak'], 'bottom',
                                    fp['zone_deep_pct']):
                    continue   # 規則 10：翻回之後雙底水準帶又被收盤連續擊穿 → 該配對作廢
            neck_price = None
            neck_idx = None
            neck_reclaimed = False
            if rules['neck_invalidate'] or rules['marks_new']:
                neck_price, neck_idx = neckline_level(sdf, li, lj, 'bottom')
                if rules.get('neck_depth') and not neck_depth_ok(
                        neck_price, p1, p2, atr14,
                        fp['neck_max_depth_pct'], fp['neck_max_depth_atr']):
                    continue   # 防線二：頸線比兩腳均價深太多 → 不是雙底，是跨結構配對【課】
                if rules['neck_invalidate']:
                    # 規則 3（曾被突破過就失效）＋加嚴版：兩腳之間**每一條**候選頸線都要過關
                    # （ALSN 那類「跨過一條已被收盤穿越的淺頸線再配對兩腳」的画法一律作廢）。
                    _necks = (neckline_candidates(sdf, li, lj, 'bottom', mode=fp['neck_candidate_mode'])
                              if rules.get('neck_all_candidates') else [neck_price])
                    # ⚠ 已知潛在限制（2026-12-06 魔搭複核 FB-1，開關預設關、未修）：
                    # neckline_candidates 回 sdf 本地索引，neck_any_broken 内 max(start_idx全域,
                    # item[0]本地) 混用两种索引——base_offset>0 时 per-颈线起点退化、=0 时窗口
                    # 提前起算。若将来要开 neck_all_candidates／break_check_all_necklines，
                    # 先把候選索引換算成全域（base_offset+item[0]）並補測試。1184 行另一呼叫點同。
                    if rules.get('neck_prev_structure'):
                        _pv = prev_structure_level(sdf, li, 'bottom')
                        if _pv is not None and not neck_vs_prev_structure_ok(
                                neck_price, _pv[1], 'bottom', neck_prev_tol(_pv[1], fp['invalid_pct'])):
                            continue   # 防線三：兩腳之間的反彈已穿越上一段結構的擺動高點 → 跨結構配對
                    bad_i, _bad_rule, _bad_neck, _reclaimed = neck_any_broken(
                        df, _necks, base_offset + confirm_idx, 'bottom',   # 終點＝信號根（確認日）
                        fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                        allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                        atr=atr14, start_idx=base_offset + li)   # 起點＝左腳（形態自身起點）
                    if bad_i is not None and not _reclaimed:
                        continue      # 規則 3：雙底頸線在破底日之前已被收盤突破（且未收回）→ 形態作廢
                    neck_reclaimed = bool(_reclaimed)
            prior_touches = prior_touches_before_foot = 0
            if rules['pattern_completed'] and neck_price is not None:
                # 規則 8 位置判據（做多）：確認收盤必須仍在該雙底頸線之下——
                # 收盤已在頸線之上＝這個 W 早已向上完成突破，破底翻變成追高，不作多。
                if not signal_on_open_side(float(df.iloc[base_offset + confirm_idx]['Close']),
                                           neck_price, 'bottom',
                                           0.5 * float(atr14 or 0.0)):
                    continue
            if rules['prior_level']:
                # 規則 6（F7）：被插穿的雙底水準必須是先決支撐——破底日之前至少 prior_level_touches
                # 次「觸及且守住」，且其中至少一次发生在**左腳之前**（不是這段雙底自己造的水平）。
                prior_touches = prior_level_touch_count(
                    df, zone_low, base_offset + breakdown_idx, 'support', atr14,
                    fp['prior_tol_atr'], fp['prior_touch_gap'])
                prior_touches_before_foot = prior_level_touch_count(
                    df, zone_low, base_offset + li, 'support', atr14,
                    fp['prior_tol_atr'], fp['prior_touch_gap'])
                if prior_touches < fp['prior_touches'] or prior_touches_before_foot < 1:
                    continue
            global_breakdown = base_offset + breakdown_idx
            global_confirm = base_offset + confirm_idx
            if global_confirm < len(df) - 30:
                continue
            avg_dollar_volume = trailing_avg_dollar_volume(df, global_confirm, days=20)
            liquidity_band = liquidity_band_from_avg_dollar_volume(avg_dollar_volume)
            if not liquidity_band or avg_dollar_volume is None:
                continue
            confirm_close = float(df.iloc[global_confirm]['Close'])
            confirm_high = float(df.iloc[global_confirm]['High'])
            confirm_low = float(df.iloc[global_confirm]['Low'])
            fib618 = reclaim_low + 0.618 * (reclaim_high - reclaim_low)
            avg20_vol = float(df.iloc[max(0, global_confirm - 20):global_confirm]['Volume'].mean()) if global_confirm > 0 else 0.0
            confirm_vol = float(df.iloc[global_confirm]['Volume'])
            volume_feature = '确认放量' if avg20_vol > 0 and confirm_vol > avg20_vol else '一般'
            recent_windows = [{
                'start_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'end_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_price': round(confirm_close, 2),
                'count': 1,
                'avg_20d_dollar_volume': round(float(avg_dollar_volume), 2),
                'liquidity_band': liquidity_band,
            }]
            score = 50
            score += max(0, 15 - pct_diff(p1, p2) * 500)
            if (lj - li) >= DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD:
                score += DOUBLE_STRUCTURE_WIDE_GAP_BONUS
            score += max(0, 10 - abs(float(breakdown_mag or 0.0) - 0.025) * 120)
            score += score_confirm_day(df, global_confirm, bullish=True)
            if confirm_close >= reclaim_high:
                score += 6
            elif confirm_high >= reclaim_high:
                score += 3
            if confirm_low >= zone_low:
                score += 4
            if intraday_touch:
                # 規則 7：盤中 high 觸及不再等於收盤口徑 → 只加分（reclaim_intraday_bonus）
                score += float(fp['reclaim_intraday_bonus'])
            if signal_kind == '2B':
                zone_text = f"同一根陰陽燭區間 {reclaim_low:.2f}-{reclaim_high:.2f}（2B：插穿後收盤返入面）"
                logic = ('2B 破底翻：同一根 K 線插穿雙底水準後收盤返入面（2B 口徑，'
                         '不要求之後幾根才收回）；插穿位為先決支撐')
            elif signal_kind == 'reclaim':
                zone_text = f"前一日陰陽燭區間 {reclaim_low:.2f}-{reclaim_high:.2f}"
                logic = ('破底翻 reclaim：近似雙底被向下跌破後，'
                         f'{int(fp["reclaim_max_bars"])} 根內收盤返入跌破日前一天陰陽燭區間'
                         '（盤中觸及只算加分）；插穿位為先決支撐；'
                         '不包含突破趨勢線後再找回調的延伸條件')
            else:
                zone_text = f"前一日陰陽燭區間 {reclaim_low:.2f}-{reclaim_high:.2f}"
                logic = '破底翻本體：近似雙底被向下跌破後，價格拉回至跌破日前一天陰陽燭區間；不包含突破趨勢線後再找回調的延伸條件'
            cand = make_result(
                symbol=symbol,
                direction='做多',
                pattern='破底翻确认',
                zone=zone_text,
                event_date=df.index[global_breakdown],
                confirm_date=df.index[global_confirm],
                pullback_date=df.index[global_confirm],
                price=df.iloc[-1]['Close'],
                fib618=fib618,
                volume_feature=volume_feature,
                slowdown_feature='不適用',
                score=score,
                logic=logic,
                recent_windows=recent_windows,
            )
            # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
            cand['_fb_idx'] = {
                'foot1_idx': base_offset + li,
                'foot2_idx': base_offset + lj,
                'event_idx': global_breakdown,
                'confirm_idx': global_confirm,
                'p1': p1, 'p2': p2,
                'structure_low': zone_low,          # 雙底低線（原 zone_low）
                'zone_low': reclaim_low,            # 收復區間下沿（原 zone 字串）
                'zone_high': reclaim_high,          # 收復區間上沿
                'reclaim_low': reclaim_low,
                'reclaim_high': reclaim_high,
                'neck_price': None if neck_price is None else round(float(neck_price), 4),
                'neck_idx': None if neck_idx is None else base_offset + neck_idx,
                'signal_kind': signal_kind,
                'intraday_touch': bool(intraday_touch),
                'reclaim_bars': int(confirm_idx - breakdown_idx),
                'box_lo': None if box_lo is None else round(float(box_lo), 4),
                'box_hi': None if box_hi is None else round(float(box_hi), 4),
                'box_width': None if box_width is None else round(float(box_width), 4),
                'box_width_atr': (None if not box_width or not atr14
                                  else round(float(box_width) / float(atr14), 2)),
                'atr14': round(float(atr14), 4) if atr14 else None,
                'prior_level_touches': int(prior_touches) if rules['prior_level'] else None,
                'prior_level_touches_before_foot': (int(prior_touches_before_foot)
                                                    if rules['prior_level'] else None),
                'neck_reclaimed': bool(neck_reclaimed),
            }
            if signal_kind is not None:
                # production 才寫進記錄（legacy 的 detail 欄位集必須與原倉完全一致）
                cand['signal_kind'] = signal_kind
                cand['reclaim_bars'] = int(confirm_idx - breakdown_idx)
                # 2026-12-20（使用者）：現價距收復區間上沿的偏離（「漲太多還在出信號就不合理」）
                # 與收復力度（陰燭 vs 陽燭的根數／燭身／跳空）。皆只做顯示與排序，不改判定。
                cand['zone_low'] = round(float(reclaim_low), 4)
                cand['zone_high'] = round(float(reclaim_high), 4)
                cand['chase_from_zone_pct'] = (
                    round((float(df.iloc[-1]['Close']) / float(reclaim_high) - 1) * 100.0, 2)
                    if reclaim_high else None)
                cand.update(_reclaim_strength(df, int(global_breakdown), int(global_confirm)))
                # 2026-12-20（使用者）：「位置」與「力度」分兩方面各自判斷，這裡補位置分。
                cand.update(_breakout_position(
                    df, int(global_breakdown), int(global_confirm), fib618, '做多',
                    prior_touches_before_foot, (cfg or {}).get('position'), long_df=long_df))
                cand['intraday_touch'] = bool(intraday_touch)
                if rules['prior_level']:
                    cand['prior_level_touches'] = int(prior_touches)
                    cand['prior_level_touches_before_foot'] = int(prior_touches_before_foot)
                if rules['box_atr']:
                    cand['box_width'] = None if box_width is None else round(float(box_width), 4)
                    cand['box_width_atr'] = (None if not box_width or not atr14
                                             else round(float(box_width) / float(atr14), 2))
                if rules['pattern_completed']:
                    cand['neck_reclaimed'] = bool(neck_reclaimed)
            candidates.append(cand)
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x['score'], x['_sort_confirm'], x['_sort_event']), reverse=True)
    return candidates[0]


def scan_short(symbol, df, rules: dict | None = None, cfg: dict | None = None, long_df=None):
    """假突破做空：與原檔 scan_short 逐行一致，只在選中最佳 candidate 前
    把兩腳/突破/確認 idx 與水準值塞進 '_fb_idx'（供 marks 用）。
    production（預設）套規則 2（兩頂配對容差）與規則 3（雙頂頸線已被收盤跌破 →
    形態作廢）；legacy 路徑逐字保留原判定。"""
    if len(df) < 140:
        return None
    sdf, highs = local_extrema(df, 'high', 90, SWING_WINDOW)
    candidates = []
    base_offset = len(df) - len(sdf)
    rules = rules or resolve_rules(cfg)
    fp = feet_params(cfg)
    for i in range(len(highs)):
        for j in range(i+1, len(highs)):
            hi, hj = highs[i], highs[j]
            if not valid_double_top_structure(sdf, hi, hj):
                continue
            p1, p2 = float(sdf.iloc[hi]['High']), float(sdf.iloc[hj]['High'])
            if pct_diff(p1, p2) > 0.03:
                continue
            atr14 = atr_at(df, base_offset + hj, fp['atr_period']) if (
                rules['feet_pair'] or rules['box_atr'] or rules['prior_level']
                or rules['pattern_completed']) else 0.0
            if rules['feet_pair'] and not feet_pair_ok(hj - hi, p1, p2, fp, atr=atr14):
                continue   # 規則 2：間隔不在 15–80 根／價差 >3%／>0.5×ATR14 → 不宣稱雙頂
            box_lo = box_hi = None
            box_width = box_width_atr = None
            if rules['box_atr']:
                box_lo, box_hi, box_width = box_envelope_atr(sdf, hi, hj)
                if not box_width or not atr14 or box_width < fp['box_min_atr_mult'] * atr14:
                    continue     # 規則 5：箱體波幅 < box_min_atr_multiple×ATR14 → 小箱混入，作廢
            zone_low = min(p1, p2)
            zone_high = max(p1, p2)
            post = sdf.iloc[hj+1:].copy()
            if len(post) < 3:
                continue
            breakout_idx = None
            breakout_mag = None
            confirm_idx = None
            signal_kind = None
            intraday_touch = False
            if rules['split_2b']:
                # 規則 7（做空對稱）：同一根插穿雙頂水準＋收盤返入面＝2B；
                # 收盤也衝上水準之上＝真突破 → 需 reclaim_max_bars 根內**收盤**跌回水準下方。
                for k in range(hj+1, len(sdf)):
                    high = float(sdf.iloc[k]['High'])
                    close = float(sdf.iloc[k]['Close'])
                    mag = (max(high, close) - zone_high) / zone_high
                    if not (0.005 <= mag <= 0.08):
                        continue
                    if high > zone_high * (1 + 0.005) and close <= zone_high:
                        breakout_idx = k
                        breakout_mag = mag
                        signal_kind = '2B'
                        confirm_idx = k              # 同一根收盤返入面即確認
                        break
                    if close > zone_high:
                        breakout_idx = k
                        breakout_mag = mag
                        signal_kind = 'reclaim'
                        break
                if breakout_idx is None:
                    continue
                if signal_kind == 'reclaim':
                    lim = min(len(sdf), breakout_idx + max(int(fp['reclaim_max_bars']), 1) + 1)
                    for k in range(breakout_idx + 1, lim):
                        close = float(sdf.iloc[k]['Close'])
                        low = float(sdf.iloc[k]['Low'])
                        if close <= zone_low:
                            confirm_idx = k
                            break
                        if low <= zone_low:
                            intraday_touch = True     # 只有盤中下插觸及 → 只算加分，不算收回
                    if confirm_idx is None:
                        continue
            else:
                for k in range(hj+1, len(sdf)):
                    high = float(sdf.iloc[k]['High'])
                    close = float(sdf.iloc[k]['Close'])
                    break_price = max(high, close)
                    mag = (break_price - zone_high) / zone_high
                    if 0.005 <= mag <= 0.08:
                        breakout_idx = k
                        breakout_mag = mag
                        break
                if breakout_idx is None:
                    continue
            if rules.get('zone_hold') and not rules.get('legacy'):
                _anchor10 = confirm_idx if confirm_idx is not None else breakout_idx
                if not zone_hold_ok(sdf, _anchor10, zone_high,
                                    fp['invalid_pct'], fp['invalid_streak'], 'top',
                                    fp['zone_deep_pct']):
                    continue   # 規則 10：形態完成後雙頂上沿被收盤連續上破（真突破已完成）→ 作廢
            neck_price = None
            neck_idx = None
            neck_reclaimed = False
            if rules['neck_invalidate'] or rules['marks_new']:
                neck_price, neck_idx = neckline_level(sdf, hi, hj, 'top')
                if rules.get('neck_depth') and not neck_depth_ok(
                        neck_price, p1, p2, atr14,
                        fp['neck_max_depth_pct'], fp['neck_max_depth_atr']):
                    continue   # 防線二：頸線比兩頂均價深太多 → 不是雙頂，是跨結構配對【課】
                if rules['neck_invalidate']:
                    # 規則 3（曾被突破過就失效）＋加嚴版：見 scan_long 同樣的說明。
                    _necks = (neckline_candidates(sdf, hi, hj, 'top', mode=fp['neck_candidate_mode'])
                              if rules.get('neck_all_candidates') else [neck_price])
                    if rules.get('neck_prev_structure'):
                        _pv = prev_structure_level(sdf, hi, 'top')
                        if _pv is not None and not neck_vs_prev_structure_ok(
                                neck_price, _pv[1], 'top', neck_prev_tol(_pv[1], fp['invalid_pct'])):
                            continue   # 防線三：兩頂之間的谷已跌破上一段結構的擺動低點 → 跨結構配對
                    bad_i, _bad_rule, _bad_neck, _reclaimed = neck_any_broken(
                        df, _necks, base_offset + confirm_idx, 'top',      # 終點＝信號根（確認日）
                        fp['invalid_pct'], fp['invalid_streak'], fp['invalid_lookback'],
                        allow_reclaim=bool(rules['pattern_completed'] and rules.get('keep_reclaimed', False)),
                        atr=atr14, start_idx=base_offset + hi)   # 起點＝左頂（形態自身起點）
                    if bad_i is not None and not _reclaimed:
                        continue      # 規則 3：雙頂頸線在突破日之前已被收盤跌破（且未收回）→ 形態作廢
                    neck_reclaimed = bool(_reclaimed)
            prior_touches = prior_touches_before_foot = 0
            if rules['pattern_completed'] and neck_price is not None:
                # 規則 8 位置判據（做空）：確認收盤必須仍在該雙頂頸線之上——
                # 收盤已在頸線之下＝這個 M 早已向下完成突破，假突破空變成追殺，不作空。
                if not signal_on_open_side(float(df.iloc[base_offset + confirm_idx]['Close']),
                                           neck_price, 'top',
                                           0.5 * float(atr14 or 0.0)):
                    continue
            if rules['prior_level']:
                # 規則 6（F7）：被插穿的雙頂水準必須是先決壓力——突破日之前至少 prior_level_touches
                # 次「頂到且收回下方」，且至少一次发生在**左頂之前**。
                prior_touches = prior_level_touch_count(
                    df, zone_high, base_offset + breakout_idx, 'resist', atr14,
                    fp['prior_tol_atr'], fp['prior_touch_gap'])
                prior_touches_before_foot = prior_level_touch_count(
                    df, zone_high, base_offset + hi, 'resist', atr14,
                    fp['prior_tol_atr'], fp['prior_touch_gap'])
                if prior_touches < fp['prior_touches'] or prior_touches_before_foot < 1:
                    continue
            confirm_idx = confirm_idx if signal_kind else None
            if not signal_kind:
                for k in range(breakout_idx + 1, len(sdf)):
                    close = float(sdf.iloc[k]['Close'])
                    if close <= zone_low:
                        confirm_idx = k
                        break
            if confirm_idx is None:
                continue
            global_breakout = base_offset + breakout_idx
            global_confirm = base_offset + confirm_idx
            if global_confirm < len(df) - 30:
                continue
            avg_dollar_volume = trailing_avg_dollar_volume(df, global_confirm, days=20)
            liquidity_band = liquidity_band_from_avg_dollar_volume(avg_dollar_volume)
            if not liquidity_band or avg_dollar_volume is None:
                continue
            confirm_close = float(df.iloc[global_confirm]['Close'])
            confirm_high = float(df.iloc[global_confirm]['High'])
            confirm_low = float(df.iloc[global_confirm]['Low'])
            fib618 = zone_low + 0.618 * (zone_high - zone_low)
            avg20_vol = float(df.iloc[max(0, global_confirm - 20):global_confirm]['Volume'].mean()) if global_confirm > 0 else 0.0
            confirm_vol = float(df.iloc[global_confirm]['Volume'])
            volume_feature = '确认放量' if avg20_vol > 0 and confirm_vol > avg20_vol else '一般'
            recent_windows = [{
                'start_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'end_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_date': df.index[global_confirm].strftime('%Y-%m-%d'),
                'representative_price': round(confirm_close, 2),
                'count': 1,
                'avg_20d_dollar_volume': round(float(avg_dollar_volume), 2),
                'liquidity_band': liquidity_band,
            }]
            score = 50
            score += max(0, 15 - pct_diff(p1, p2) * 500)
            if (hj - hi) >= DOUBLE_STRUCTURE_WIDE_GAP_THRESHOLD:
                score += DOUBLE_STRUCTURE_WIDE_GAP_BONUS
            score += max(0, 10 - abs(float(breakout_mag) - 0.025) * 120)
            score += score_confirm_day(df, global_confirm, bullish=False)
            if confirm_close <= zone_low:
                score += 6
            elif confirm_low <= zone_low:
                score += 3
            if confirm_high <= zone_high:
                score += 4
            if intraday_touch:
                # 規則 7：只有盤中下插觸及（收盤未返）不再等於收盤口徑 → 只加分
                score += float(fp['reclaim_intraday_bonus'])
            if signal_kind == '2B':
                zone_text = f"原阻力區 {zone_low:.2f}-{zone_high:.2f}（2B：插穿後收盤返入面）"
                logic = ('2B 假突破：同一根 K 線插穿雙頂水準後收盤返入面（2B 口徑，'
                         '不要求之後幾根才跌回）；插穿位為先決壓力')
            elif signal_kind == 'reclaim':
                zone_text = f"原阻力區 {zone_low:.2f}-{zone_high:.2f}"
                logic = ('假突破 reclaim：近似雙頂被向上突破後，'
                         f'{int(fp["reclaim_max_bars"])} 根內收盤跌回原阻力區下方'
                         '（盤中下插觸及只算加分）；插穿位為先決壓力；'
                         '不包含跌破趨勢線後再等回抽的延伸條件')
            else:
                zone_text = f"原阻力區 {zone_low:.2f}-{zone_high:.2f}"
                logic = '假突破本體：近似雙頂被向上假突破後，價格重新跌回原阻力區下方；不包含跌破趨勢線後再等回抽的延伸條件'
            cand = make_result(
                symbol=symbol,
                direction='做空',
                pattern='假突破确认',
                zone=zone_text,
                event_date=df.index[global_breakout],
                confirm_date=df.index[global_confirm],
                pullback_date=df.index[global_confirm],
                price=df.iloc[-1]['Close'],
                fib618=fib618,
                volume_feature=volume_feature,
                slowdown_feature='不適用',
                score=score,
                logic=logic,
                recent_windows=recent_windows,
            )
            # 新增（僅供 marks/levels，不改判定）：選中候補的內部 idx 與水準
            cand['_fb_idx'] = {
                'foot1_idx': base_offset + hi,
                'foot2_idx': base_offset + hj,
                'event_idx': global_breakout,
                'confirm_idx': global_confirm,
                'p1': p1, 'p2': p2,
                'structure_low': zone_low,          # 雙頂低沿（= zone_low）
                'zone_low': zone_low,
                'zone_high': zone_high,
                'neck_price': None if neck_price is None else round(float(neck_price), 4),
                'neck_idx': None if neck_idx is None else base_offset + neck_idx,
                'signal_kind': signal_kind,
                'intraday_touch': bool(intraday_touch),
                'reclaim_bars': int(confirm_idx - breakout_idx),
                'box_lo': None if box_lo is None else round(float(box_lo), 4),
                'box_hi': None if box_hi is None else round(float(box_hi), 4),
                'box_width': None if box_width is None else round(float(box_width), 4),
                'box_width_atr': (None if not box_width or not atr14
                                  else round(float(box_width) / float(atr14), 2)),
                'atr14': round(float(atr14), 4) if atr14 else None,
                'prior_level_touches': int(prior_touches) if rules['prior_level'] else None,
                'prior_level_touches_before_foot': (int(prior_touches_before_foot)
                                                    if rules['prior_level'] else None),
                'neck_reclaimed': bool(neck_reclaimed),
            }
            if signal_kind is not None:
                cand['signal_kind'] = signal_kind
                cand['reclaim_bars'] = int(confirm_idx - breakout_idx)
                cand['intraday_touch'] = bool(intraday_touch)
                # 2026-12-20：做空對稱加力度（突破段陽燭 vs 跌回段陰燭）與位置分。
                cand.update(_reclaim_strength(df, int(global_breakout), int(global_confirm),
                                              direction='做空'))
                cand.update(_breakout_position(
                    df, int(global_breakout), int(global_confirm), fib618, '做空',
                    prior_touches_before_foot, (cfg or {}).get('position'), long_df=long_df))
                if rules['prior_level']:
                    cand['prior_level_touches'] = int(prior_touches)
                    cand['prior_level_touches_before_foot'] = int(prior_touches_before_foot)
                if rules['box_atr']:
                    cand['box_width'] = None if box_width is None else round(float(box_width), 4)
                    cand['box_width_atr'] = (None if not box_width or not atr14
                                             else round(float(box_width) / float(atr14), 2))
                if rules['pattern_completed']:
                    cand['neck_reclaimed'] = bool(neck_reclaimed)
            candidates.append(cand)
    if not candidates:
        return None
    candidates.sort(key=lambda x: (x['score'], x['_sort_confirm'], x['_sort_event']), reverse=True)
    return candidates[0]


# 原檔 scan_stage2_dataset（行 728）的照抄版（stderr 日誌改由 worker 分派）。
# 統一流程中由 scanner_worker 直接逐股調 scan_symbol，本函數僅保留對照用。
def scan_stage2_dataset(stage2, mapped):
    results = []
    long_count = 0
    short_count = 0
    for ys, df in stage2.items():
        try:
            df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True)
            if len(df) < 120:
                continue
            long_r = scan_long(mapped[ys], df, RULES_LEGACY)
            short_r = scan_short(mapped[ys], df, RULES_LEGACY)
            if long_r:
                results.append(long_r)
                long_count += 1
            if short_r:
                results.append(short_r)
                short_count += 1
        except Exception:
            continue
    return results, long_count, short_count


# ---------------------------------------------------------------- Hit 組裝

def _d(df, idx) -> str:
    return pd.Timestamp(df.index[idx]).strftime('%Y-%m-%d')


def _box_envelope(df, a, b):
    """[a, b]（含端點，位置索引）內實際 High/Low 的包絡 (lo, hi)。"""
    lo = float(df['Low'].iloc[a:b + 1].min())
    hi = float(df['High'].iloc[a:b + 1].max())
    return lo, hi


def _box_width_pct(lo, hi):
    mid = (lo + hi) / 2.0
    return (hi - lo) / mid * 100.0 if mid else 999.0


def _consolidation_marks(df, mi, box_lbl, band_lbl,
                         box_max_bars=BOX_MAX_BARS,
                         box_min_width_pct=BOX_MIN_WIDTH_PCT):
    """取代舊「兩腳等高線帶 × 兩腳全跨度」細長條 rect。
    新箱體 = 突破/破底前的實際整理段落：
      * 日期段 [foot1_idx, foot2_idx]（結構兩腳即整理段），跨度超過
        box_max_bars 根時從左端截斷，保留靠近突破日的一段；
      * 價格帶 = 該段 actual High/Low 包絡（不是兩腳突破水準的 min/max）；
      * 包絡寬 < box_min_width_pct（本来就是兩三根 K 線內的窄帶）→ 不画
        長方形壓在走勢上，改画 hline 窄帶對（label 保留原箱體語義）；
      * label 一律附「區間高/低、跨 N 根、寬 x.x%」方便核對。
    ⚠ 2026-12-01：這是 **legacy 專用画法**（原倉一致路徑）。production 不再画
    以兩腳跨度推導的箱體，改画兩腳 point + 連接兩腳的 feet_line/tops_line。"""
    a, b = sorted((int(mi['foot1_idx']), int(mi['foot2_idx'])))
    a = max(a, b - max(int(box_max_bars), 3) + 1)
    lo, hi = _box_envelope(df, a, b)
    n = b - a + 1
    w = _box_width_pct(lo, hi)
    stats = f"區間高{hi:.2f}/低{lo:.2f}·跨{n}根·寬{w:.2f}%"
    if w < float(box_min_width_pct):
        return [
            {'type': 'hline', 'p': round(lo, 2), 'd1': _d(df, a), 'd2': _d(df, b),
             'label': f'窄帶|{band_lbl} {stats}', 'color': 'structure', 'role': 'box'},
            {'type': 'hline', 'p': round(hi, 2), 'd1': _d(df, a), 'd2': _d(df, b),
             'label': f'窄帶|{band_lbl} {stats}', 'color': 'structure', 'role': 'box'},
        ]
    return [{'type': 'rect', 'd1': _d(df, a), 'd2': _d(df, b),
             'p1': round(lo, 2), 'p2': round(hi, 2),
             'label': f'{box_lbl} {stats}', 'color': 'structure', 'role': 'box'}]


def _feet_marks(df, mi, direction):
    """production 的兩腳画法（只標腳，不画雙底區/雙頂區箱體）：
      * 兩個 point：label = 「左腳/右腳」（雙底）或「左頂/右頂」（雙頂）+ 價位 + 日期，
        role = foot_point / top_point；
      * 一條連接兩腳的線：type=path（兩端 = 兩腳實際日期與價位，由規則 2 保證
        價差 ≤ feet_max_level_diff_pct → 视觉上接近水平），
        role = feet_line（雙底）／tops_line（雙頂）。"""
    d1, d2 = _d(df, mi['foot1_idx']), _d(df, mi['foot2_idx'])
    p1, p2 = round(float(mi['p1']), 2), round(float(mi['p2']), 2)
    if direction == '做多':
        lbl1, lbl2, leg_lbl, role_pt, role_leg = '左腳', '右腳', '雙底兩腳連線', 'foot_point', 'feet_line'
    else:
        lbl1, lbl2, leg_lbl, role_pt, role_leg = '左頂', '右頂', '雙頂兩頂連線', 'top_point', 'tops_line'
    atr14 = mi.get('atr14')
    diff_txt = f"價差{pct_diff(p1, p2) * 100:.2f}%"
    if atr14:
        diff_txt += f"·{abs(p1 - p2) / float(atr14):.2f}×ATR14"
    return [
        {'type': 'point', 'd': d1, 'p': p1, 'label': f'{lbl1} {p1:.2f} {d1}',
         'color': 'structure', 'shape': 'dot', 'role': role_pt},
        {'type': 'point', 'd': d2, 'p': p2, 'label': f'{lbl2} {p2:.2f} {d2}',
         'color': 'structure', 'shape': 'dot', 'role': role_pt},
        {'type': 'path', 'pts': [[d1, p1], [d2, p2]],
         'label': f'{leg_lbl} {p1:.2f}-{p2:.2f} {diff_txt}',
         'color': 'structure', 'role': role_leg},
    ]


def _neckline_mark(df, mi, direction):
    """production 才画：該形態的頸線（兩腳之間的中間高點/低點水平線）。
    規則 3/8：頸線被**完成突破且未收回**的形態不進榜，所以能画出來的這條線代表
    形態仍有效；若曾經被突破但之後收回（規則 8 的例外），label 標「已收回」。"""
    np_ = mi.get('neck_price')
    ni = mi.get('neck_idx')
    if np_ is None or ni is None:
        return []
    side = '雙底頸線（兩腳間高點）' if direction == '做多' else '雙頂頸線（兩頂間低點）'
    tag = '（曾被突破後已收回）' if mi.get('neck_reclaimed') else ''
    return [{'type': 'hline', 'p': round(float(np_), 2), 'd1': _d(df, ni), 'd2': None,
             'label': f'{side} {float(np_):.2f} {_d(df, ni)}{tag}',
             'color': 'structure', 'role': 'neckline'}]


def _build_marks(df, mi, direction, fib618,
                 box_max_bars=BOX_MAX_BARS, box_min_width_pct=BOX_MIN_WIDTH_PCT,
                 rules: dict | None = None):
    """CONTRACT §4 fake_breakout。
      * production（預設，rules['marks_new']=True）：兩腳 point（左腳/右腳、左頂/右頂，
        label 含價位與日期）+ 連接兩腳的 feet_line/tops_line（role）+ 頸線 hline
        （role neckline）；**不再画以兩腳跨度推導的箱體**（舊「破底前箱體（雙底整理區）」消失）。
      * legacy（cfg['legacy']=True）：保留原画法（兩腳 point + 兩腳連線 +
        突破/破底前整理箱 rect），只附加 role 欄位，幾何不變。
    兩條路都保留：突破(破底)日 vline、收復/跌回水準 hline、fib618 hline、確認日 vline。"""
    rules = rules or resolve_rules(None)
    d1, d2 = _d(df, mi['foot1_idx']), _d(df, mi['foot2_idx'])
    p1, p2 = float(mi['p1']), float(mi['p2'])
    zl, zh = float(mi['zone_low']), float(mi['zone_high'])
    if direction == '做多':
        foot_lbl1, foot_lbl2, leg_lbl = '底1', '底2', '雙底兩腳'
        box_lbl, band_lbl = '破底前箱體（雙底整理區）', '雙底區'
        ev_lbl, lvl_lbls = '破底日', ('收復水準（前一日K線下沿）', '前一日K線上沿')
        lvl_colors = ('support', 'resist')
        role_pt, role_leg = 'foot_point', 'feet_line'
    else:
        foot_lbl1, foot_lbl2, leg_lbl = '頂1', '頂2', '雙頂兩腳'
        box_lbl, band_lbl = '突破前箱體（雙頂整理區）', '原阻力區（突破區）'
        ev_lbl, lvl_lbls = '突破日', ('跌回水準（原阻力區下沿）', '原阻力區上沿')
        lvl_colors = ('support', 'resist')
        role_pt, role_leg = 'top_point', 'tops_line'
    if rules['marks_new']:
        marks = _feet_marks(df, mi, direction)
        marks += _neckline_mark(df, mi, direction)
    else:
        marks = [
            {'type': 'point', 'd': d1, 'p': round(p1, 2), 'label': foot_lbl1,
             'color': 'structure', 'shape': 'dot', 'role': role_pt},
            {'type': 'point', 'd': d2, 'p': round(p2, 2), 'label': foot_lbl2,
             'color': 'structure', 'shape': 'dot', 'role': role_pt},
            {'type': 'path', 'pts': [[d1, round(p1, 2)], [d2, round(p2, 2)]],
             'label': leg_lbl, 'color': 'structure', 'role': role_leg},
        ]
        marks += _consolidation_marks(df, mi, box_lbl, band_lbl,
                                      box_max_bars, box_min_width_pct)
    kind = mi.get('signal_kind')
    cf_lbl = '確認日'
    if rules['marks_new'] and kind == '2B':
        ev_lbl = ev_lbl + '（2B：同一根插穿後收盤返入面）'
        cf_lbl = '確認日（同一根收盤返入面）'
    elif rules['marks_new'] and kind == 'reclaim':
        rb = int(mi.get('reclaim_bars') or 0)
        ev_lbl = ev_lbl + f'（收盤破底，{rb} 根後收盤返入面）'
        cf_lbl = '確認日（收盤返入面）'
    marks += [
        {'type': 'vline', 'd': _d(df, mi['event_idx']), 'label': ev_lbl,
         'color': 'trigger', 'role': 'trigger'},
        {'type': 'hline', 'p': round(zl, 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': lvl_lbls[0], 'color': lvl_colors[0], 'role': lvl_colors[0]},
        {'type': 'hline', 'p': round(zh, 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': lvl_lbls[1], 'color': lvl_colors[1], 'role': lvl_colors[1]},
        {'type': 'hline', 'p': round(float(fib618), 2), 'd1': _d(df, mi['event_idx']), 'd2': None,
         'label': 'fib618', 'color': 'fib', 'role': 'fib'},
        {'type': 'vline', 'd': _d(df, mi['confirm_idx']), 'label': cf_lbl,
         'color': 'note', 'role': 'note'},
    ]
    return marks


def _to_hit(symbol, r, df, box_cfg=None, rules: dict | None = None):
    """把原 make_result 記錄包裝成 CONTRACT §3 Hit；原欄位全進 detail。"""
    mi = r.pop('_fb_idx')
    box_max_bars, box_min_width_pct = box_cfg or (BOX_MAX_BARS, BOX_MIN_WIDTH_PCT)
    detail = dict(r)
    # _sort_* 是 Timestamp（原欄位），轉成字串以便 JSON 序列化（值不變）
    for k in ('_sort_pullback', '_sort_event', '_sort_confirm'):
        if k in detail and not isinstance(detail[k], str):
            detail[k] = str(detail[k])
    win = (r.get('recent_windows') or [{}])[0]
    levels = {
        'zone_low': round(float(mi['zone_low']), 2),
        'zone_high': round(float(mi['zone_high']), 2),
        'fib618': float(r['fib618']),
        'structure_low': round(float(mi['structure_low']), 2),
    }
    if mi.get('neck_price') is not None:
        levels['neckline'] = round(float(mi['neck_price']), 2)
        levels['neck_reclaimed'] = bool(mi.get('neck_reclaimed'))
    if mi.get('box_width') is not None:
        levels['box_lo'] = round(float(mi['box_lo']), 2)
        levels['box_hi'] = round(float(mi['box_hi']), 2)
        levels['box_width'] = round(float(mi['box_width']), 2)
        levels['box_width_atr'] = mi.get('box_width_atr')
    if mi.get('prior_level_touches') is not None:
        levels['prior_level_touches'] = int(mi['prior_level_touches'])
    if r['direction'] == '做多':
        levels['reclaim_high'] = round(float(mi['reclaim_high']), 2)
        levels['reclaim_low'] = round(float(mi['reclaim_low']), 2)
    hit = {
        'symbol': symbol,
        'scanner': SCANNER,
        'pattern': r['pattern'],
        'direction': r['direction'],
        'score': r['score'],
        'event_date': r['event_date'],
        'confirm_date': r['confirm_date'],
        'trigger_date': r['confirm_date'],
        'pullback_date': r['pullback_date'],
        'price': r['price'],
        'levels': levels,
        'marks': _build_marks(df, mi, r['direction'], r['fib618'],
                              box_max_bars, box_min_width_pct, rules),
        'band': win.get('liquidity_band') or '20m_to_50m',
        'avg_20d_dollar_volume': win.get('avg_20d_dollar_volume'),
        'detail': detail,
    }
    if mi.get('signal_kind'):
        # 榜單 extra 欄：2B（同一根插穿＋收盤返入面）／reclaim（破底後 N 根內收盤返入面）
        hit['signal_kind'] = mi['signal_kind']
        hit['reclaim_bars'] = int(mi.get('reclaim_bars') or 0)
        hit['intraday_touch'] = bool(mi.get('intraday_touch'))
    if mi.get('prior_level_touches') is not None:
        hit['prior_level_touches'] = int(mi['prior_level_touches'])
    if mi.get('neck_price') is not None:
        hit['neck_reclaimed'] = bool(mi.get('neck_reclaimed'))
    return hit


def scan_symbol(symbol, df, cfg, long_df=None):
    """df = 已按 8mo 切片、已復權、流動性已在 combine 前過濾的 OHLCV
    （DatetimeIndex，欄 Open/High/Low/Close/Volume；不用 AdjClose）。
    做多、做空各留最高分一條（原按整股單鍵去重吃條的缺陷不複製）。
    cfg['legacy']=True → 走原倉逐欄一致路徑（不做規則 2/3/5/6/7/8、沿用舊箱體画法），
    tests/verify_fake_breakout.py 就是用它比對原 us_pattern_scan.py；
    預設（production）另套：兩腳配對容差（% ∧ ATR14）、頸線完成突破未收回即作廢、
    箱幅 ≥3×ATR14、插穿位須是先決支撐/阻力、2B 與 reclaim 拆分。"""
    hits = []
    cfg = cfg or {}
    rules = resolve_rules(cfg)
    box_cfg = (int(cfg.get('box_max_bars', BOX_MAX_BARS)),
               float(cfg.get('box_min_width_pct', BOX_MIN_WIDTH_PCT)))
    long_r = scan_long(symbol, df, rules, cfg, long_df)
    if long_r:
        hits.append(_to_hit(symbol, long_r, df, box_cfg, rules))
    short_r = scan_short(symbol, df, rules, cfg, long_df)
    if short_r:
        hits.append(_to_hit(symbol, short_r, df, box_cfg, rules))
    # 2026-12-03：上方未補的下跌裂口（core/gap_lib.py）→ detail／marks／levels＋可選加分。
    # cfg['legacy']（tests/verify_fake_breakout.py 的逐欄比對路徑）→ 完全不掛新欄位。
    from core import gap_lib as _gl
    return _gl.attach_gaps(hits, df, cfg)
