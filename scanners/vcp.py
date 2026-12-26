"""scanners/vcp.py — VCP + 杯柄 偵測器（us-all-scanner 統一掃描器）。

忠實移植自 `VCP-Scanner-main/us_vcp_scan.py`：
  - detect_vcp（原行 206–486）
  - detect_cup_handle（原行 488–759）
  - detect_best_pattern（原行 761–786）
  - calculate_atr / rolling_sma / pct / load_config / get_env_float / get_env_int（原行 28–58, 194–204）
  - local_extrema、trailing_avg_dollar_volume（原 `us_pattern_scan.py` 行 247–263 / 319–329，
    本模組自帶副本，因為 core/hermes_core.py 沒有同名同簽名函數）

依 CONTRACT.md §3/§4：
  - 判定與打分的全部常數逐行照抄，只改：import 來源、設定檔路徑、新增日期維度欄位與 marks。
  - Hit 結構：direction 一律 "做多"；trigger_date = breakout_date or last_pullback_date；
    levels 帶 pivot / distance_to_pivot_pct；marks 見 §4；detail 保留原 19 欄 + 擴充欄。
  - quality_filter（min_score_by_stage）由本模組內部套用（原 main() 行 1024–1030），
    get_list_filters() 回 {}。

新增（原代碼沒有輸出、CONTRACT §4 / ANALYSIS §C 要求補的日期維度）：
  detail.contractions_dated / first_high_date / pivot_date / tight_range_start_date ...
  detail.left_rim_date / right_rim_date / cup_low_date / handle_start_date / handle_end_date /
  handle_low_date / handle_low_price / handle_high_price / cup_high_price / pivot_date
（這些日期在原代碼內部的 idx 都已存在，只是沒輸出。）
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from core import hermes_core as hc      # 共用流動性分帶（CONTRACT §2）

# ---------------------------------------------------------------- CONTRACT §3 模組契約
SCANNER = "vcp"
DEFAULT_PERIOD = "10mo"          # 原 data_fetch.stage2_period / main() 行 1011 硬編碼 '10mo'
MIN_BARS = 180                   # VCP 最少根數；杯柄另自帶 len(df) >= 200 檢查
DIRECTION = "做多"               # VCP/杯柄全設做多（CONTRACT §3）

Hit = dict                       # CONTRACT §3 的 Hit 就是 dict

# ============================================================
# 參數配置加載（原 us_vcp_scan.py 行 39–49）
# 差異：CONFIG_PATH 由「相對本檔」改成「相對 repo root」，可用環境變數覆蓋。
# ============================================================
REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = Path(os.environ.get("HERMES_VCP_CONFIG_PATH",
                                  str(REPO_ROOT / "config" / "vcp_params.yaml")))


def load_config(config_path=None) -> dict:
    path = Path(config_path) if config_path else CONFIG_PATH
    try:
        with open(path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    except Exception as e:
        print(f"Warning: Failed to load config: {e}, using defaults")
        return {}


CONFIG = load_config()


# ============================================================
# 動態參數（環境變量優先）—— 原行 54–188，逐行照抄
# ============================================================
def get_env_float(key: str, default: float) -> float:
    # 2026-12-06（魔搭複核 vcp M8）：環境變数脏值（HERMES_VCP_XXX=abc）過去會在 import 期
    # 擲 ValueError 炸掉整個掃描器模組（worker 全部股票跳過）；改成逐鍵降級＋警告。
    raw = os.environ.get(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except (TypeError, ValueError):
        print(f"[vcp] 警告：環境變數 {key}={raw!r} 不是合法浮點，降級用預設 {default}", flush=True)
        return default


def get_env_int(key: str, default: int) -> int:
    raw = os.environ.get(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except (TypeError, ValueError):
        print(f"[vcp] 警告：環境變數 {key}={raw!r} 不是合法整數，降級用預設 {default}", flush=True)
        return default


def get_env_float_list(key: str, default) -> list:
    """逗號分隔的浮點列表（"0.05,0.05,0.03,0.03"）；環境變數未設 → 用 default（config 值）。
    設成空字串 = 明確關掉分級（回傳空列表）。"""
    raw = os.environ.get(key)
    if raw is None:
        return list(default or [])
    raw = raw.strip()
    if raw == "":
        return []
    return [float(x) for x in raw.replace(';', ',').split(',') if x.strip() != ""]


# 單段下限的環境變量覆蓋：HERMES_VCP_MIN_DRAWDOWN_1ST / _2ND / _3RD / _4TH
_MIN_DD_INDEX_ENV = (("HERMES_VCP_MIN_DRAWDOWN_1ST", 0), ("HERMES_VCP_MIN_DRAWDOWN_2ND", 1),
                     ("HERMES_VCP_MIN_DRAWDOWN_3RD", 2), ("HERMES_VCP_MIN_DRAWDOWN_4TH", 3))


def _apply_min_dd_index_env(vals: list) -> list:
    """把 HERMES_VCP_MIN_DRAWDOWN_1ST.._4TH 套到分級列表的對應位置（只改單段時不必寫整條列表）。
    設 0 = 該段不設下限（等同 min_drawdown 之外的完全放行，除錯用）。"""
    for key, i in _MIN_DD_INDEX_ENV:
        raw = os.environ.get(key)
        if raw is None or str(raw).strip() == "":
            continue
        while len(vals) <= i:
            vals.append(None)          # None → 該段沿用 min_drawdown
        vals[i] = float(raw)
    return vals


_vcp = CONFIG.get("vcp", {})
_near_pivot = CONFIG.get("near_pivot", {})
_volume = CONFIG.get("volume", {})
_structure = CONFIG.get("structure", {})
_fibonacci = CONFIG.get("fibonacci", {})
_confirmation = CONFIG.get("confirmation", {})
_scoring = CONFIG.get("scoring", {})
_dynamic = CONFIG.get("dynamic_adjustment", {})
_data_fetch = CONFIG.get("data_fetch", {})
_parallel = CONFIG.get("parallel", {})
_output = CONFIG.get("output", {})
_quality_filter = CONFIG.get("quality_filter", {})
_cup = CONFIG.get("cup_handle", {})
# ---- 2026-12-18 使用者：纏論口徑（筆＝收縮段、線段＝形態前上漲段）開關與參數 ----
_chan_seg = CONFIG.get("chan_seg", {}) or {}
CHAN_SEG_ENABLED = str(os.environ.get("HERMES_VCP_CHAN_SEG",
                                      _chan_seg.get("enabled", True))).lower() not in ("false", "0", "no")
CHAN_MIN_BI_LEN = get_env_int("HERMES_VCP_CHAN_MIN_BI_LEN", _chan_seg.get("min_bi_len", 4))
CHAN_MIN_SEG_BI = get_env_int("HERMES_VCP_CHAN_MIN_SEG_BI", _chan_seg.get("min_seg_bi", 3))
CHAN_DEDUP_BARS = get_env_int("HERMES_VCP_CHAN_DEDUP_BARS", _chan_seg.get("dedup_bars", 2))
CHAN_VOL_BONUS = get_env_float("HERMES_VCP_CHAN_VOL_BONUS", _chan_seg.get("vol_bonus", 4.0))
CHAN_SEQ_BONUS = get_env_float("HERMES_VCP_CHAN_SEQ_BONUS", _chan_seg.get("seq_bonus", 2.0))
CHAN_DRAW_BARS = get_env_int("HERMES_VCP_CHAN_DRAW_BARS", _chan_seg.get("draw_bars", 250))
CHAN_DRAW_SEGS = str(os.environ.get("HERMES_VCP_CHAN_DRAW_SEGS",
                                    _chan_seg.get("draw_segs", True))).lower() not in ("false", "0", "no")
# 2026-12-19 使用者：收縮段幾何口徑。
#   "chan_merged"（預設）＝ 把相鄰向下筆併成「一整段回調」（反彈未收復 chan_rebound_max 前跌幅就繼續延），
#                         判定與畫圖共用同一份幾何，覆蓋整段回調而不是最後幾根。
#   "swing"        ＝ 舊口徑（局部極值 window=3，每個低點配最近高點），只留給回歸測試與臨時對照。
CONTRACTION_GEOMETRY = (os.environ.get("HERMES_VCP_CONTRACTION_GEOMETRY")
                        or _chan_seg.get("geometry", "chan_merged")).strip().lower()
CHAN_REBOUND_MAX = get_env_float("HERMES_VCP_CHAN_REBOUND_MAX", _chan_seg.get("rebound_max", 0.618))

_risk = CONFIG.get("risk_disclaimer", "這是 AI 掃描出的參考買賣點，不涉及投資建議，做多/做空有風險。")

# VCP 核心參數（收紧版）
PRICE_HIGH_LOOKBACK = get_env_int("HERMES_VCP_PRICE_HIGH_LOOKBACK", _vcp.get("price_high_lookback", 120))
CONTRACTION_LOOKBACK = get_env_int("HERMES_VCP_CONTRACTION_LOOKBACK", _vcp.get("contraction_lookback", 80))
PIVOT_WINDOW = get_env_int("HERMES_VCP_PIVOT_WINDOW", _vcp.get("pivot_window", 15))
LAST_TIGHT_WINDOW = get_env_int("HERMES_VCP_LAST_TIGHT_WINDOW", _vcp.get("last_tight_window", 10))
CUP_LOOKBACK = get_env_int("HERMES_VCP_CUP_LOOKBACK", _vcp.get("cup_lookback", 180))
CUP_MIN_BARS = get_env_int("HERMES_VCP_CUP_MIN_BARS", _vcp.get("cup_min_bars", 30))
HANDLE_MIN_BARS = get_env_int("HERMES_VCP_HANDLE_MIN_BARS", _vcp.get("handle_min_bars", 3))
HANDLE_MAX_BARS = get_env_int("HERMES_VCP_HANDLE_MAX_BARS", _vcp.get("handle_max_bars", 25))

MIN_DRAWDOWN = get_env_float("HERMES_VCP_MIN_DRAWDOWN", _vcp.get("min_drawdown", 0.03))
# ---- 回撤下限「依段序分級」（第四輪，使用者明確要求的調校）----
# min_drawdown 仍是「沒有分級設定時」的統一下限；min_drawdown_by_index 給出第 n 段收縮
# （序列中的第 n 段，1-based）各自的最低回撤：列表第 n-1 個；超出長度沿用最後一個；
# 該位置設 None → 該段退回 min_drawdown；整條为空 → 全部段都用 min_drawdown（= 舊行為）。
# 段序口徑（兩層，詳見 detect_vcp / _search_best_contraction_sequence 的註解）：
#   ① 候選生成層：用「候選段在 recent 窗內依時間先後的 swing high→swing low 配對清單中的排序位置」
#      （chronological rank）決定下限——這是該段「可能坐到的最寬位置」，所以不會把第 1、2 段放寬。
#   ② 序列判定層：選出序列後，用「該段在序列中的序號」再驗一次下限（嚴格，真正生效的口徑）。
# 【課】JLAW 03-patterns.md:31-33（第1次 10–25%、第2次 5–12%、第3次 3–8%）→ 第 3 段下限 3%；
# 【未】第 1、2 段仍取 0.05（= 現行 min_drawdown，不為湊段數而放寬前兩段，工程判斷）。
# 環境變量（命名風格同本檔現有 HERMES_VCP_*）：
#   HERMES_VCP_MIN_DRAWDOWN_BY_INDEX="0.05,0.05,0.03,0.03"（整條覆蓋；設空字串＝關掉分級）
#   HERMES_VCP_MIN_DRAWDOWN_1ST / _2ND / _3RD / _4TH（只改單一段）
MIN_DRAWDOWN_BY_INDEX = _apply_min_dd_index_env(
    get_env_float_list("HERMES_VCP_MIN_DRAWDOWN_BY_INDEX", _vcp.get("min_drawdown_by_index", [])))
MAX_DRAWDOWN = get_env_float("HERMES_VCP_MAX_DRAWDOWN", _vcp.get("max_drawdown", 0.35))
DRAWDOWN_DECREASE_FACTOR = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_FACTOR", _vcp.get("drawdown_decrease_factor", 0.80))
DRAWDOWN_DECREASE_OFFSET = get_env_float("HERMES_VCP_DRAWDOWN_DECREASE_OFFSET", _vcp.get("drawdown_decrease_offset", 0.005))
LOW_PRICE_TOLERANCE = get_env_float("HERMES_VCP_LOW_PRICE_TOLERANCE", _vcp.get("low_price_tolerance", 0.95))
MIN_BARS_BETWEEN_LOWS = get_env_int("HERMES_VCP_MIN_BARS_BETWEEN_LOWS", _vcp.get("min_bars_between_lows", 5))
MIN_PULLBACKS = get_env_int("HERMES_VCP_MIN_PULLBACKS", _vcp.get("min_pullbacks", 3))
MAX_PULLBACKS = get_env_int("HERMES_VCP_MAX_PULLBACKS", _vcp.get("max_pullbacks", 4))
LAST_LOW_RECENCY = get_env_int("HERMES_VCP_LAST_LOW_RECENCY", _vcp.get("last_low_recency", 15))
TIGHT_RANGE_MAX_PCT = get_env_float("HERMES_VCP_TIGHT_RANGE_MAX_PCT", _vcp.get("tight_range_max_pct", 7.0))
# 2026-12-19（使用者）：ATR 收縮這條原本寫死 ATR20 <= ATR80*0.85，但實測 23 檔 VCP 命中的比值
#   落在 0.851–1.269，23/23 全部不過 → 等於對每一檔無條件扣一分（checklist 永遠拿不到 5/5）。
#   改成「波動不再明顯擴張」口徑並可 config：atr_contract_ratio_max（預設 1.10）。
ATR_CONTRACT_RATIO_MAX = get_env_float("HERMES_VCP_ATR_CONTRACT_RATIO_MAX", _vcp.get("atr_contract_ratio_max", 1.10))
# 2026-12-19（使用者）：「精選白名單」的先天問題——它是快照，股票下次形態變了還得手動取消。
#   改成「形態模板相似度」：把使用者當下認可的那幾檔的**幾何特徵凍結**成模板（只存數值，不存代碼），
#   之後每次掃描都算「到最近模板的距離 → 0–100 相似度」。模板不會過期（它是歷史樣本的長相），
#   而同一支股票若形態走壞，相似度自己就會掉下來，不需要人工維護名單。
SHAPE_TPL_CFG = dict(_vcp.get("shape_template") or {})
# 舊的 picks 保留相容（只影響前端 ★ 標記），不再參與任何判定。
VCP_PICKS = {str(s).strip().upper() for s in (_vcp.get("picks") or []) if str(s).strip()}
_SHAPE_TPL_KEYS = ('c1', 'c2', 'fb', 'dpiv', 's2')


def _shape_similarity(row: dict):
    """回傳 (相似度 0–100, 最近模板名稱)。模板未開啟或資料不足 → (None, None)。

    特徵＝第一段收縮深度 c1、末段深度 c2、最後整理區根數 fb、距 pivot 絕對值 dpiv、Stage2 條件數。
    距離＝各維差值除以 scale 後的均方根（等權，不對權重做擬合，避免過擬合 7 個樣本）。
    相似度＝100×(1−d/2)，d=0 即與模板同型，d≥2 記 0。
    """
    if not SHAPE_TPL_CFG.get('enabled'):
        return None, None
    items = SHAPE_TPL_CFG.get('items') or []
    if not items:
        return None, None
    scale = SHAPE_TPL_CFG.get('scale') or {}
    c = row.get('contractions') or []
    if len(c) < 2:
        return None, None
    f = {
        'c1': float(c[0]), 'c2': float(c[-1]),
        'fb': float(row.get('final_base_bars') or 0),
        'dpiv': abs(float(row.get('distance_to_pivot_pct') or 0)),
        's2': float(row.get('stage2_count') or 0),
    }
    best_d, best_name = 9.9, None
    for it in items:
        s = 0.0
        for k in _SHAPE_TPL_KEYS:
            sc = float(scale.get(k) or 1.0) or 1.0
            s += ((f[k] - float(it.get(k) or 0)) / sc) ** 2
        d = (s / len(_SHAPE_TPL_KEYS)) ** 0.5
        if d < best_d:
            best_d, best_name = d, it.get('name')
    return round(max(0.0, 100.0 * (1.0 - best_d / 2.0)), 1), best_name

# ---- 收縮段結構規則（port 新增；原倉無此過濾，詳見 config/vcp_params.yaml 註解）----
# 規則 1 disjoint：第 n 段收縮的起點（swing high 根）必須在第 n-1 段終點（swing low 根）之後，
#                  即 high_idx_n > low_idx_(n-1)；兩段时间上不重疊、依時間先後排列。
# 規則 2 decreasing（帶幅度）：d_n <= min(d_(n-1) * CONTRACTION_DECREASE_FACTOR,
#                  d_(n-1) - CONTRACTION_MIN_DECREASE_PP/100)，d 為回撤深度（小數）。
#                  关掉開關則退回原倉的「d_n < d_(n-1) 即可」。
REQUIRE_DISJOINT_CONTRACTIONS = str(_vcp.get("require_disjoint_contractions", True)).lower() not in ("false", "0", "no")
REQUIRE_DECREASING_CONTRACTIONS = str(_vcp.get("require_decreasing_contractions", True)).lower() not in ("false", "0", "no")
CONTRACTION_DECREASE_FACTOR = get_env_float("HERMES_VCP_CONTRACTION_DECREASE_FACTOR", _vcp.get("contraction_decrease_factor", 0.98))
CONTRACTION_MIN_DECREASE_PP = get_env_float("HERMES_VCP_CONTRACTION_MIN_DECREASE_PP", _vcp.get("contraction_min_decrease_pp", 0.2))
# 2026-12-07 使用者決定#1：收縮遞減模式 strict＝只要每段比前一段小（cur < prev），不再要求幅度
#   （factor/min_pp 不進條件）；margin＝舊口徑（cur <= min(prev*factor, prev-min_pp/100)）。
#   預設 strict；config contraction_decrease_mode / 環境變量 HERMES_VCP_CONTRACTION_DECREASE_MODE 可切回。
CONTRACTION_DECREASE_MODE = (os.environ.get("HERMES_VCP_CONTRACTION_DECREASE_MODE")
                             or str(_vcp.get("contraction_decrease_mode", "strict"))).strip().lower()

# ---- 收縮段「前置上漲段 / 嚴格遞減 / 收縮後盤整區」規則（使用者要求，可各自關掉）----
# 規則 3（require_upleg_before_contraction）：每一段收縮都必須是「一段明確上漲之後的回調」。
#   該段的 swing high 之前必須存在局部低點 L，滿足
#     (a) L 之後到該 swing high 之間沒有比它更高的高點（真正的 swing low → swing high 上腿），
#     (b) 漲幅 (swing_high - L) / L * 100 >= upleg_min_gain_pct，
#         或絕對漲幅 (swing_high - L) >= upleg_min_atr_multiple * ATR(atr_period)；
#     (c) L 與 swing high 至少間隔 upleg_min_bars 根，且 L 在 upleg_lookback 根之內。
#   找不到上腿的段不成立 → 湊不出合法序列就不進榜。
# 規則 4（require_strict_decreasing）：深度必須 d1 > d2 > d3 > d4，而且以顯示口徑
#   （1 位小數）也要嚴格遞減；不遞減 → 整筆不進榜，不會為了湊遞減去修剪段數
#   （段數只依結構條件——不重疊、低點不跌破前低、間隔——挑選，最深那段不會被刪掉）。
# 規則 5（require_final_base）：最後一段收縮低點之後到最後一根 K 之間，必須存在一段窄幅
#   盤整（高度 <= final_base_max_pct%、至少 final_base_min_bars 根、最多 final_base_max_bars 根）；
#   找不到 → 不進榜。找到就画 rect（role="base"），label 寫起訖日、根數與高度%。
REQUIRE_UPLEG_BEFORE_CONTRACTION = str(_vcp.get("require_upleg_before_contraction", True)).lower() not in ("false", "0", "no")
REQUIRE_STRICT_DECREASING = str(_vcp.get("require_strict_decreasing", True)).lower() not in ("false", "0", "no")
REQUIRE_FINAL_BASE = str(_vcp.get("require_final_base", True)).lower() not in ("false", "0", "no")
UPLEG_MIN_GAIN_PCT = get_env_float("HERMES_VCP_UPLEG_MIN_GAIN_PCT", _vcp.get("upleg_min_gain_pct", 15.0))
UPLEG_MIN_ATR_MULTIPLE = get_env_float("HERMES_VCP_UPLEG_MIN_ATR_MULTIPLE", _vcp.get("upleg_min_atr_multiple", 2.0))
UPLEG_MIN_BARS = get_env_int("HERMES_VCP_UPLEG_MIN_BARS", _vcp.get("upleg_min_bars", 5))
UPLEG_LOOKBACK = get_env_int("HERMES_VCP_UPLEG_LOOKBACK", _vcp.get("upleg_lookback", 90))
# upleg_require_leg_peak=true（預設）：上腿的最高點必須就是該段收縮的 swing high
#   （從上腿低點到該 swing high 之間不能出現更高的高點）→ 「上漲 → 高點 → 回檔」的順序是真的，
#   下跌中途反彈形成的較低高點不會被當成收縮起點。
#   設 false 放寬成「該 swing high 之前某處曾有過 ≥ 門檻的上漲就算」（較寬鬆，容易誤收）。
UPLEG_REQUIRE_LEG_PEAK = str(_vcp.get("upleg_require_leg_peak", True)).lower() not in ("false", "0", "no")
# upleg_peak_max_above_pct：allow 上腿區間內的前波高點比該段 swing high 高出幾個百分點。
#   0（預設）＝完全不得高出（最嚴）；1–2＝容許「差一點點的雙高點」（如 BNY 165.12 vs 164.51），
#   仍然會拒掉明显下跌結構（RTX 225.56 vs 212.69、FDS 320.48 vs 289.78）。
#   環境變量: HERMES_VCP_UPLEG_PEAK_MAX_ABOVE_PCT
UPLEG_PEAK_MAX_ABOVE_PCT = get_env_float("HERMES_VCP_UPLEG_PEAK_MAX_ABOVE_PCT",
                                         _vcp.get("upleg_peak_max_above_pct", 0.0))
FINAL_BASE_MAX_PCT = get_env_float("HERMES_VCP_FINAL_BASE_MAX_PCT", _vcp.get("final_base_max_pct", 10.0))
FINAL_BASE_MIN_BARS = get_env_int("HERMES_VCP_FINAL_BASE_MIN_BARS", _vcp.get("final_base_min_bars", 5))
FINAL_BASE_MAX_BARS = get_env_int("HERMES_VCP_FINAL_BASE_MAX_BARS", _vcp.get("final_base_max_bars", 60))

# ---- 第五輪（使用者指令 2026-12-02）：收縮段「低點遞升」＋「上升腿 0.618 不失守」----
# 規則 6（require_rising_contraction_lows）：第 n 段收縮**收在哪裡**（該段低點）必須嚴格高於
#   第 n-1 段收縮的低點。深度遞減（規則 2/4）只保證「回撤變淺」，不保證「重心往上移」——
#   一段比一段低的淺回撤仍然是下跌／震盪，不是上升趨勢裡的健康收縮。
#   本條開著時 low_price_tolerance 的容忍（config 0.995，允許比前段低點低 0.5%）不再生效，
#   改採嚴格口徑 cur_low > prev_low。
# 規則 7（require_upleg_fib618_held）：每段收縮都是「一段上升腿之後的回調」（規則 3 已找出那條腿）。
#   該腿 0.618 回撤位＝腿高 − 0.618×(腿高 − 腿低)。收縮期間收盤跌破這個水位的根數
#   超過 upleg_fib618_max_days_below（預設 3）→ 該段收縮不成立（跌破 0.618 且待在上面不算回調）。
#   upleg_fib618_below_mode：streak（預設）＝最長**連續**跌破天數；total＝段內累計跌破天數。
REQUIRE_RISING_CONTRACTION_LOWS = str(_vcp.get("require_rising_contraction_lows", True)).lower() not in ("false", "0", "no")
REQUIRE_UPLEG_FIB618_HELD = str(_vcp.get("require_upleg_fib618_held", True)).lower() not in ("false", "0", "no")
UPLEG_FIB618_LEVEL = get_env_float("HERMES_VCP_UPLEG_FIB618_LEVEL", _vcp.get("upleg_fib618_level", 0.618))
UPLEG_FIB618_MAX_DAYS_BELOW = get_env_int("HERMES_VCP_UPLEG_FIB618_MAX_DAYS_BELOW", _vcp.get("upleg_fib618_max_days_below", 3))
UPLEG_FIB618_BELOW_MODE = str(_vcp.get("upleg_fib618_below_mode", "streak")).strip().lower()
# 規則 3 加嚴＋規則 8（使用者 2026-12-02 回饋：PPLI／CASY 的上漲腿選錯、SEIC／EXPE／CVE 後段比前段低）
# 規則 3b：第 n 段的上漲腿起點不得早於第 n-1 段收縮低點那根，且腿低不得低於該低點
#   （腿必須是「前一段收縮之後重新長出來的腿」，不能沿用更早、位置更低的腿）
REQUIRE_UPLEG_FROM_PREV_CONTRACTION = str(_vcp.get("require_upleg_from_prev_contraction", True)).lower() not in ("false", "0", "no")
# 規則 8（2026-12-06 使用者調整）：每次收縮的底部不得低於前一次收縮的底部（low_floor，等高可）。
#   舊版要求「swing high 逐段抬高」——與 highs_converging 收斂加分（+8，高點逐段下降）互斥：
#   production 規則 8 開著時加分恆不觸發（魔搭複核 M2）。改後 high 可自由收斂（經典 VCP
#    tightening：高點下降＋低點抬高），底部不得低於前段。規則 6（rising_lows，嚴格高於）
#   比本規則強——規則 6 開著時本規則自動被涵蓋，關掉規則 6 時本規則仍是底部安全網。
REQUIRE_LOW_FLOOR = str(_vcp.get("require_low_floor", True)).lower() not in ("false", "0", "no")

# ---- 第三輪（JLAW 03-patterns 明文數字落地）----
# ①形態年齡：【課】03-patterns.md:43（5–15 週）→ pattern_min_bars/pattern_max_bars
PATTERN_MIN_BARS = get_env_int("HERMES_VCP_PATTERN_MIN_BARS", _vcp.get("pattern_min_bars", 25))
PATTERN_MAX_BARS = get_env_int("HERMES_VCP_PATTERN_MAX_BARS", _vcp.get("pattern_max_bars", 75))
REQUIRE_PATTERN_AGE = str(_vcp.get("require_pattern_age", True)).lower() not in ("false", "0", "no")
# pattern_start_anchor：形態起點取哪裡。
#   upleg_low（預設，使用者口徑）= 第一段收縮之前那條上腿的低點（含上腿本身，最嚴）；
#   first_high = 第一段收縮的 swing high（＝箱體頂，只量「整理段」本身的根數，較寬）。
PATTERN_START_ANCHOR = str(_vcp.get("pattern_start_anchor", "upleg_low"))
# ②形態之前的上漲段：【課】03-patterns.md:30/:44/:260（至少 20–25%）
PRIOR_ADVANCE_MIN_PCT = get_env_float("HERMES_VCP_PRIOR_ADVANCE_MIN_PCT", _vcp.get("prior_advance_min_pct", 20.0))
PRIOR_ADVANCE_LOOKBACK = get_env_int("HERMES_VCP_PRIOR_ADVANCE_LOOKBACK", _vcp.get("prior_advance_lookback", 120))
PRIOR_ADVANCE_ANCHOR = str(_vcp.get("prior_advance_anchor", "pattern_start"))
REQUIRE_PRIOR_ADVANCE = str(_vcp.get("require_prior_advance", True)).lower() not in ("false", "0", "no")
# 規則 3c（require_contraction_holds_upleg_low）：**2026-12-16 使用者指示刪除**。
#   原意「收縮不得跌破所屬上漲腿低點」已被規則 7（0.618 不失守）＋規則 6（低點嚴格遞升）覆蓋，
#   不可替代的全局地板改由形態層的 pattern_above_prior_advance 負責。
# 2026-12-16 使用者：上漲腿「第一段豁免、第 2 段起必備」。第一段的上漲前提交給 prior_advance
#   （形態前 ≥20% 上漲段）驗；關掉本開關（false）就回到舊口徑——每段都必須有自己的上漲腿。
UPLEG_EXEMPT_FIRST = str(os.environ.get("HERMES_VCP_UPLEG_EXEMPT_FIRST",
                                         _vcp.get("upleg_exempt_first", True))).lower() not in ("false", "0", "no")
UPLEG_PREFER_NEAREST = str(_vcp.get("upleg_prefer_nearest", True)).lower() not in ("false", "0", "no")
# prior_advance 也要「新鮮且接在形態之前」：高點距形態起點不超過 prior_advance_fresh_bars 根，
#   且高點不得比形態的 swing high 高出 prior_advance_max_above_pct%（高於太多的話那是另一段已破壞的結構）
PRIOR_ADVANCE_FRESH_BARS = get_env_int("HERMES_VCP_PRIOR_ADVANCE_FRESH_BARS", _vcp.get("prior_advance_fresh_bars", 60))
PRIOR_ADVANCE_MAX_ABOVE_PCT = get_env_float("HERMES_VCP_PRIOR_ADVANCE_MAX_ABOVE_PCT", _vcp.get("prior_advance_max_above_pct", 10.0))
PRIOR_ADVANCE_NEAREST = str(_vcp.get("prior_advance_nearest", True)).lower() not in ("false", "0", "no")
# 規則 3e：整個形態（含第一段收縮）不得跌破「前期上漲段」的低點——跌破了就不是那段上漲的回調，
#   原結構已破壞（PPLI 的前期上漲段低點 39.42，形態裡出現 34.79／38.07 都在它下面 → 擋）。
REQUIRE_PATTERN_ABOVE_PRIOR_ADVANCE = str(_vcp.get("require_pattern_above_prior_advance", True)).lower() not in ("false", "0", "no")
PATTERN_PRIOR_ADVANCE_TOL_PCT = get_env_float("HERMES_VCP_PATTERN_PRIOR_ADVANCE_TOL_PCT",
                                              _vcp.get("pattern_prior_advance_tol_pct", 0.0))


# ③分段深度帶（軟性）：【課】03-patterns.md:31-33（10–25 / 5–12 / 3–8）
CONTRACTION_DEPTH_BANDS = _vcp.get("contraction_depth_pct_bands", [[10, 25], [5, 12], [3, 8], [3, 8]]) or []
# 2026-12-16 使用者：收縮必須「嵌套」（後一段壓在前一段的上方、且不整段抬走）。
#   nest_hi ＝ 後段高點相對前段高點的上移%；nest_lo ＝ 後段低點相對前段低點的上移%。
#   階梯式（後段整段抬到前段上方 10%+）＝上漲途中的兩次回檔，不是壓縮，直接不算 VCP。
NEST_MAX_HIGH_RISE_PCT = get_env_float("HERMES_VCP_NEST_MAX_HIGH", _vcp.get("nest_max_high_rise_pct", 6.0))
NEST_MAX_LOW_RISE_PCT = get_env_float("HERMES_VCP_NEST_MAX_LOW", _vcp.get("nest_max_low_rise_pct", 8.0))
# 收縮品質等級門檻：A＝像樣（首段 ≤11%、末段 ≤6.6%、整段收縮區 ≤18%、且 SMA50>SMA150）
#   B＝可接受（首段 ≤15%、末段 ≤10%）
GRADE_A_FIRST_DEPTH_PCT = get_env_float("HERMES_VCP_GRADE_A_FIRST", _vcp.get("grade_a_first_depth_pct", 11.0))
GRADE_A_LAST_DEPTH_PCT = get_env_float("HERMES_VCP_GRADE_A_LAST", _vcp.get("grade_a_last_depth_pct", 6.6))
GRADE_A_MAX_PATTERN_HEIGHT_PCT = get_env_float("HERMES_VCP_GRADE_A_PAT_H", _vcp.get("grade_a_max_pattern_height_pct", 18.0))
GRADE_A_REQUIRE_MA_STACK = str(os.environ.get("HERMES_VCP_GRADE_A_MA_STACK",
                                             _vcp.get("grade_a_require_ma_stack", True))).lower() not in ("false", "0", "no")
GRADE_B_FIRST_DEPTH_PCT = get_env_float("HERMES_VCP_GRADE_B_FIRST", _vcp.get("grade_b_first_depth_pct", 15.0))
GRADE_B_LAST_DEPTH_PCT = get_env_float("HERMES_VCP_GRADE_B_LAST", _vcp.get("grade_b_last_depth_pct", 10.0))
# B 級也要站在趨勢線（SMA150）之上：INVH（現價 −2.7%）、UGI（−11.3%）收縮再緊也不算，
#   它們的 VCP 是在跌破中期均線之後畫出來的，屬於「下跌中的整理」而不是 Stage-2 的收縮。
GRADE_B_REQUIRE_ABOVE_TREND_MA = str(os.environ.get("HERMES_VCP_GRADE_B_ABOVE_MA",
                                                    _vcp.get("grade_b_require_above_trend_ma", True))).lower() not in ("false", "0", "no")
# 只要 A 級才進榜（硬閘，預設關）：設 true 等於把「一般」的收縮整批排除，不是只降級
REQUIRE_GRADE_A = str(os.environ.get("HERMES_VCP_REQUIRE_GRADE_A",
                                     _vcp.get("require_grade_a", False))).lower() in ("true", "1", "yes")
DEPTH_BAND_PENALTY = get_env_float("HERMES_VCP_DEPTH_BAND_PENALTY", _vcp.get("depth_band_penalty", -6.0))
# ④口袋樞紐點（軟性加分＋標籤）：【課】03-patterns.md:55-61、trading_checklist.md:12-14
POCKET_PIVOT_ENABLED = str(_vcp.get("pocket_pivot", True)).lower() not in ("false", "0", "no")
PP_VOL_WINDOW = get_env_int("HERMES_VCP_PP_VOL_WINDOW", _vcp.get("pp_vol_window", 50))
PP_MIN_PIVOT_AGE_BARS = get_env_int("HERMES_VCP_PP_MIN_PIVOT_AGE_BARS", _vcp.get("pp_min_pivot_age_bars", 3))
PP_MAX_ABOVE_PIVOT_PCT = get_env_float("HERMES_VCP_PP_MAX_ABOVE_PIVOT_PCT", _vcp.get("pp_max_above_pivot_pct", 2.0))
PP_BONUS = get_env_float("HERMES_VCP_PP_BONUS", _vcp.get("pp_bonus", 8.0))
# ⑤剛突破必須放量（只約束 stage=剛突破）：【課】03-patterns.md:46-52/:71-82 ＋【統】獵人突破認證
REQUIRE_BREAKOUT_VOLUME_ON_BREAKOUT = str(_vcp.get("require_breakout_volume_on_breakout", True)).lower() not in ("false", "0", "no")
# ⑥pivot 距離三档標記：【課】trading_checklist.md:30-32（<5%/<3%/<2%）
PIVOT_TIERS_PCT = _near_pivot.get("pivot_tiers_pct", [2.0, 3.0, 5.0]) or [2.0, 3.0, 5.0]

# ---- 原倉（CI 那次跑數）用的極度放寬數值：只給 RULES_LEGACY 釘住，
#      讓 tests/verify_vcp.py 的逐欄 fidelity 比對不受本輪 config 收緊影響。----
LEGACY_NUMS = {
    "min_drawdown": 0.03, "max_drawdown": 0.35,
    # 原倉只有一個統一下限 0.03，沒有「依段序分級」的概念 → 分級表釘回空（每段都用 min_drawdown=0.03）。
    "min_drawdown_by_index": [],
    "low_price_tolerance": 1.0,
    "tight_range_max_pct": 20.0,
    "near_pivot_min_pct": -30.0, "near_pivot_max_pct": 5.0,
    "min_price_to_year_high_pct": 0.0,
    "volume_dry_threshold": 1.0,
    "breakout_vol_multiplier": 0.5,
}

# ---- 2026-12-03 使用者回饋（兩條，必須定義在規則表之前）------------------------------
# ①「VCP 不要求一定要在 200 天線之上，之下也行」
#    事實核對：本模組的趨勢結構從來不是硬性門檻（detect_vcp 內註解「不再硬性要求，改為加分項」），
#    且它參照的是 **SMA150 ＋ 近 20 根斜率**，不是 SMA200（SMA200 只用在 momentum）。
#    實際會把「線下股」擋掉的是 52 週高門檻（min_price_to_year_high_pct=0.75）與前期上漲門檻，
#    所以這裡做三件事：把均線口徑顯式化、補一條長天期均線只當資訊／標記（不擋單）、
#    並允許「收盤在均線下方」時改用較寬的 52 週高門檻。
#      trend_ma_period  ：結構加分參照的均線週期（預設 150；設 200 需 MIN_BARS≥221，否則 SMA NaN 會被拒）
#      trend_ma_hard    ：True 才把「收盤低於該均線」變成硬性拒絕（預設 False＝線下也收）
#      report_ma_period ：detail／marks 裡報距離的長天期均線（預設 200，不參與判定）
#      min_price_to_year_high_pct_below_ma：在均線下方時改用的 52 週高門檻（null＝沿用原值）
# ②「上方如果還有一個大的下跌裂口沒補就更好」（例：PSN 2026-07-29 的 20% 向下跳空）
#    口徑：向下跳空＝當日 High < 前一日 Low；缺口區間 [當日High, 前一日Low]；
#    其後任一日 High >= 上緣×(1−tol) 視為已補；只計「上緣在現價之上、且在 lookback 根之內」。
#    一律寫進 detail／marks／levels（裂口上緣＝自然壓力與目標）；
#    **加分預設 0**：未過辨識力檢驗前只標記不進分（原則見 _scratch/cond_review_mom.md §4）。
_trendfilter = CONFIG.get("trend_filter", {}) or {}
TREND_MA_PERIOD = get_env_int("HERMES_VCP_TREND_MA_PERIOD", _trendfilter.get("trend_ma_period", 150))
REPORT_MA_PERIOD = get_env_int("HERMES_VCP_REPORT_MA_PERIOD", _trendfilter.get("report_ma_period", 200))
TREND_MA_HARD = bool(_trendfilter.get("trend_ma_hard", False))
_MIN_PYH_BMA = _trendfilter.get("min_price_to_year_high_pct_below_ma", None)
MIN_PRICE_TO_YH_BELOW_MA = None if _MIN_PYH_BMA is None else float(_MIN_PYH_BMA)
_ga = CONFIG.get("gap_above", {}) or {}
GAP_ABOVE_ENABLED = bool(_ga.get("enabled", True))
GAP_ABOVE_MIN_PCT = get_env_float("HERMES_VCP_GAP_ABOVE_MIN_PCT", _ga.get("min_gap_pct", 2.0))
GAP_ABOVE_LOOKBACK = get_env_int("HERMES_VCP_GAP_ABOVE_LOOKBACK", _ga.get("lookback_bars", 250))
GAP_ABOVE_MAX_REPORT = get_env_int("HERMES_VCP_GAP_ABOVE_MAX_REPORT", _ga.get("max_report", 5))
GAP_ABOVE_BONUS = get_env_float("HERMES_VCP_GAP_ABOVE_BONUS", _ga.get("score_bonus", 0.0))
GAP_ABOVE_BONUS_CAP = get_env_float("HERMES_VCP_GAP_ABOVE_BONUS_CAP", _ga.get("score_bonus_cap", 4.0))
GAP_ABOVE_FILL_TOL = get_env_float("HERMES_VCP_GAP_ABOVE_FILL_TOL", _ga.get("fill_tolerance_pct", 0.3))

# ---- 2026-12-07 Playbook 層（使用者：Phase 1-5 全做，參考外部 Watchlist & Rule Matrix 掃描器）----
# 裁決（ACTIONABLE/WATCH/REJECTED）＋交易品質閘（停損寬度／追高距離）＋Stage-2 趨勢模板＋
# VCP n/5 清單＋Base-High AVWAP＋部位 shares。只在 production 模式掛（rules['playbook']）；
# RULES_LEGACY 與做空鏡像路徑為 False → 不掛，parity／鏡像 fidelity 不受影響。
# （常量定義必须在 CONTRACTION_RULES 之前——rules dict 会引用 PLAYBOOK_ENABLED）
PLAYBOOK_ENABLED = str(_vcp.get("playbook_enabled", True)).lower() not in ("false", "0", "no")
PLAYBOOK_MAX_STOP_PCT = get_env_float("HERMES_VCP_PLAYBOOK_MAX_STOP_PCT", _vcp.get("playbook_max_stop_pct", 4.0))
PLAYBOOK_MAX_CHASE_PCT = get_env_float("HERMES_VCP_PLAYBOOK_MAX_CHASE_PCT", _vcp.get("playbook_max_chase_pct", 3.0))
PLAYBOOK_STOP_REJECT_MULT = get_env_float("HERMES_VCP_PLAYBOOK_STOP_REJECT_MULT", _vcp.get("playbook_stop_reject_mult", 1.5))
PLAYBOOK_CHASE_REJECT_MULT = get_env_float("HERMES_VCP_PLAYBOOK_CHASE_REJECT_MULT", _vcp.get("playbook_chase_reject_mult", 2.0))
STAGE2_MIN_COUNT_7 = get_env_int("HERMES_VCP_STAGE2_MIN_COUNT_7", _vcp.get("stage2_min_count_7", 5))
POSITION_EQUITY = get_env_float("HERMES_VCP_POSITION_EQUITY", _vcp.get("position_equity", 80_000.0))
POSITION_RISK_PCT = get_env_float("HERMES_VCP_POSITION_RISK_PCT", _vcp.get("position_risk_pct", 0.5))

# 預設規則（production 走這條；數值門檻一律可由 config/HERMES_VCP_* 覆蓋）
CONTRACTION_RULES = {
    "disjoint": REQUIRE_DISJOINT_CONTRACTIONS,
    "decreasing_margin": REQUIRE_DECREASING_CONTRACTIONS and CONTRACTION_DECREASE_MODE == "margin",
    "decrease_factor": CONTRACTION_DECREASE_FACTOR,
    "min_decrease_pp": CONTRACTION_MIN_DECREASE_PP,
    "upleg": REQUIRE_UPLEG_BEFORE_CONTRACTION,
    "upleg_exempt_first": UPLEG_EXEMPT_FIRST,
    "upleg_min_gain_pct": UPLEG_MIN_GAIN_PCT,
    "upleg_min_atr_multiple": UPLEG_MIN_ATR_MULTIPLE,
    "upleg_min_bars": UPLEG_MIN_BARS,
    "upleg_lookback": UPLEG_LOOKBACK,
    "upleg_require_leg_peak": UPLEG_REQUIRE_LEG_PEAK,
    "upleg_peak_max_above_pct": UPLEG_PEAK_MAX_ABOVE_PCT,
    "strict_decreasing": REQUIRE_STRICT_DECREASING,
    # 2026-12-19（使用者 AAPL 實測）：最後一段收縮之後不得再出現比它更深的回撤
    "last_pullback_holds": bool((CONFIG.get("vcp") or {}).get("last_pullback_holds", True)),
    "final_base": REQUIRE_FINAL_BASE,
    "final_base_max_pct": FINAL_BASE_MAX_PCT,
    "final_base_min_bars": FINAL_BASE_MIN_BARS,
    "final_base_max_bars": FINAL_BASE_MAX_BARS,
    # ---- 第五輪（2026-12-02）：低點遞升＋上升腿 0.618 ----
    "rising_lows": REQUIRE_RISING_CONTRACTION_LOWS,
    "fib618_held": REQUIRE_UPLEG_FIB618_HELD,
    "fib618_level": UPLEG_FIB618_LEVEL,
    "fib618_max_days_below": UPLEG_FIB618_MAX_DAYS_BELOW,
    "fib618_below_mode": UPLEG_FIB618_BELOW_MODE,
    # ---- 第六輪（2026-12-02 回饋）：上升腿必須接在前一段收縮之後；收縮後的位置逐段抬高 ----
    "upleg_from_prev": REQUIRE_UPLEG_FROM_PREV_CONTRACTION,
    "low_floor": REQUIRE_LOW_FLOOR,
    # 2026-12-07 playbook 層開關（production 開；RULES_LEGACY 與鏡像路徑顯式關）
    "playbook": PLAYBOOK_ENABLED,
    # ---- 第三輪：把原先寫死在模組常數裡的放寬值也放進 rules，方便逐條開關做敏感度 ----
    "min_drawdown": MIN_DRAWDOWN, "max_drawdown": MAX_DRAWDOWN,
    # 第四輪：回撤下限依段序分級（空列表 = 不分級，全部段用 min_drawdown）
    "min_drawdown_by_index": list(MIN_DRAWDOWN_BY_INDEX),
    "low_price_tolerance": LOW_PRICE_TOLERANCE,
    "tight_range_max_pct": TIGHT_RANGE_MAX_PCT,
    "near_pivot_min_pct": None, "near_pivot_max_pct": None,      # None → 用 NEAR_PIVOT_*（config）
    "min_price_to_year_high_pct": None,                          # None → 用 MIN_PRICE_TO_YEAR_HIGH_PCT
    "volume_dry_threshold": None, "breakout_vol_multiplier": None,
    "pattern_age": REQUIRE_PATTERN_AGE,
    "pattern_min_bars": PATTERN_MIN_BARS, "pattern_max_bars": PATTERN_MAX_BARS,
    "pattern_start_anchor": PATTERN_START_ANCHOR,
    "prior_advance": REQUIRE_PRIOR_ADVANCE,
    "prior_advance_min_pct": PRIOR_ADVANCE_MIN_PCT,
    "prior_advance_lookback": PRIOR_ADVANCE_LOOKBACK,
    "prior_advance_anchor": PRIOR_ADVANCE_ANCHOR,
    "holds_upleg_low": False,     # 2026-12-16 已刪除（保留鍵值以免外部讀 rules 的舊程式炸掉）
    "upleg_nearest": UPLEG_PREFER_NEAREST,
    "prior_advance_fresh_bars": PRIOR_ADVANCE_FRESH_BARS,
    "prior_advance_max_above_pct": PRIOR_ADVANCE_MAX_ABOVE_PCT,
    "prior_advance_nearest": PRIOR_ADVANCE_NEAREST,
    "pattern_above_prior_advance": REQUIRE_PATTERN_ABOVE_PRIOR_ADVANCE,
    "pattern_prior_advance_tol_pct": PATTERN_PRIOR_ADVANCE_TOL_PCT,
    "depth_bands": CONTRACTION_DEPTH_BANDS, "depth_band_penalty": DEPTH_BAND_PENALTY,
    # ---- 2026-12-16 使用者：「像樣」收縮＝緊緻＋嵌套＋逐段收斂 ----
    "require_nested_contractions": str(os.environ.get("HERMES_VCP_REQUIRE_NESTED",
                                                     _vcp.get("require_nested_contractions", True))).lower() not in ("false", "0", "no"),
    "nest_max_high_rise_pct": NEST_MAX_HIGH_RISE_PCT,
    "nest_max_low_rise_pct": NEST_MAX_LOW_RISE_PCT,
    "grade_a_first_depth_pct": GRADE_A_FIRST_DEPTH_PCT,
    "grade_a_last_depth_pct": GRADE_A_LAST_DEPTH_PCT,    "grade_a_max_pattern_height_pct": GRADE_A_MAX_PATTERN_HEIGHT_PCT,
    "grade_a_require_ma_stack": GRADE_A_REQUIRE_MA_STACK,
    "require_grade_a": REQUIRE_GRADE_A,
    "grade_b_require_above_trend_ma": GRADE_B_REQUIRE_ABOVE_TREND_MA,
    "grade_b_first_depth_pct": GRADE_B_FIRST_DEPTH_PCT,
    "grade_b_last_depth_pct": GRADE_B_LAST_DEPTH_PCT,
    "grade_a_bonus": get_env_float("HERMES_VCP_GRADE_A_BONUS", _vcp.get("grade_a_bonus", 8.0)),
    "grade_c_penalty": get_env_float("HERMES_VCP_GRADE_C_PENALTY", _vcp.get("grade_c_penalty", -8.0)),
    "pocket_pivot": POCKET_PIVOT_ENABLED,
    "pp_vol_window": PP_VOL_WINDOW, "pp_min_pivot_age_bars": PP_MIN_PIVOT_AGE_BARS,
    "pp_max_above_pivot_pct": PP_MAX_ABOVE_PIVOT_PCT, "pp_bonus": PP_BONUS,
    "require_breakout_volume_on_breakout": REQUIRE_BREAKOUT_VOLUME_ON_BREAKOUT,
    # ---- 2026-12-03：線下股放寬（①）＋上方未補下跌裂口（②）----
    "gap_above": GAP_ABOVE_ENABLED,
    "gap_above_min_pct": GAP_ABOVE_MIN_PCT,
    "gap_above_lookback": GAP_ABOVE_LOOKBACK,
    "gap_above_max_report": GAP_ABOVE_MAX_REPORT,
    "gap_above_fill_tol_pct": GAP_ABOVE_FILL_TOL,
    "gap_above_bonus": GAP_ABOVE_BONUS,
    "trend_ma_hard": bool(_trendfilter.get("trend_ma_hard", False)),
    "trend_ma_period": TREND_MA_PERIOD,
    "report_ma_period": REPORT_MA_PERIOD,
    "min_price_to_year_high_pct_below_ma": MIN_PRICE_TO_YH_BELOW_MA,
    # ---- 2026-12-18 使用者：纏論口徑（筆＝收縮段、線段＝形態前上漲段）----
    #  只補候選與加分，不改任何硬門檻；chan_seg=False 時行為與舊版完全相同。
    "chan_seg": CHAN_SEG_ENABLED,
    "chan_min_bi_len": CHAN_MIN_BI_LEN,
    "chan_min_seg_bi": CHAN_MIN_SEG_BI,
    "chan_dedup_bars": CHAN_DEDUP_BARS,
    "chan_vol_bonus": CHAN_VOL_BONUS,
    "chan_seq_bonus": CHAN_SEQ_BONUS,
    "chan_draw_bars": CHAN_DRAW_BARS,
    "chan_draw_segs": CHAN_DRAW_SEGS,
    # 2026-12-19 使用者：收縮段幾何＝筆鏈合併的整段回調（判定與畫圖同一份）
    "contraction_geometry": CONTRACTION_GEOMETRY,
    "chan_rebound_max": CHAN_REBOUND_MAX,
}
# 原倉規則（只供測試做逐欄 fidelity 比對用）：結構規則全關 ＋ 數值門檻釘回 CI 那次跑的放寬值。
RULES_LEGACY = {
    "disjoint": False,
    "decreasing_margin": False,
    "decrease_factor": 1.0,
    "min_decrease_pp": 0.0,
    "upleg": False,
    "upleg_exempt_first": False,
    "upleg_min_gain_pct": UPLEG_MIN_GAIN_PCT,
    "upleg_min_atr_multiple": UPLEG_MIN_ATR_MULTIPLE,
    "upleg_min_bars": UPLEG_MIN_BARS,
    "upleg_lookback": UPLEG_LOOKBACK,
    "upleg_require_leg_peak": UPLEG_REQUIRE_LEG_PEAK,
    "upleg_peak_max_above_pct": UPLEG_PEAK_MAX_ABOVE_PCT,
    "strict_decreasing": False,
    "final_base": False,
    "final_base_max_pct": FINAL_BASE_MAX_PCT,
    "final_base_min_bars": FINAL_BASE_MIN_BARS,
    "final_base_max_bars": FINAL_BASE_MAX_BARS,
    "rising_lows": False, "fib618_held": False,
    "upleg_from_prev": False, "low_floor": False, "playbook": False,
    "holds_upleg_low": False, "upleg_nearest": False,
    "require_nested_contractions": False,      # 舊口徑（回歸測試用）不做嵌套閘
    "nest_max_high_rise_pct": 999.0, "nest_max_low_rise_pct": 999.0,
    "grade_a_bonus": 0.0, "grade_c_penalty": 0.0,
    "prior_advance_fresh_bars": 0, "prior_advance_max_above_pct": 999.0,
    "prior_advance_nearest": False,
    "pattern_above_prior_advance": False, "pattern_prior_advance_tol_pct": 0.0,
    "fib618_level": UPLEG_FIB618_LEVEL,
    "fib618_max_days_below": UPLEG_FIB618_MAX_DAYS_BELOW,
    "fib618_below_mode": UPLEG_FIB618_BELOW_MODE,
    "min_drawdown": LEGACY_NUMS["min_drawdown"], "max_drawdown": LEGACY_NUMS["max_drawdown"],
    # 原倉的單一下限 0.03 對所有段一致：分級表設空 → _min_dd_floors 每段都回 0.03，
    # tests/verify_vcp.py 的逐欄 fidelity 比對因此不受本輪分級影響。
    "min_drawdown_by_index": list(LEGACY_NUMS["min_drawdown_by_index"]),
    "low_price_tolerance": LEGACY_NUMS["low_price_tolerance"],
    "tight_range_max_pct": LEGACY_NUMS["tight_range_max_pct"],
    "near_pivot_min_pct": LEGACY_NUMS["near_pivot_min_pct"],
    "near_pivot_max_pct": LEGACY_NUMS["near_pivot_max_pct"],
    "min_price_to_year_high_pct": LEGACY_NUMS["min_price_to_year_high_pct"],
    "volume_dry_threshold": LEGACY_NUMS["volume_dry_threshold"],
    "breakout_vol_multiplier": LEGACY_NUMS["breakout_vol_multiplier"],
    "pattern_age": False, "pattern_min_bars": PATTERN_MIN_BARS, "pattern_max_bars": PATTERN_MAX_BARS,
    "prior_advance": False, "prior_advance_min_pct": PRIOR_ADVANCE_MIN_PCT,
    "prior_advance_lookback": PRIOR_ADVANCE_LOOKBACK, "prior_advance_anchor": PRIOR_ADVANCE_ANCHOR,
    "depth_bands": [], "depth_band_penalty": 0.0,
    "pocket_pivot": False,
    "pp_vol_window": PP_VOL_WINDOW, "pp_min_pivot_age_bars": PP_MIN_PIVOT_AGE_BARS,
    "pp_max_above_pivot_pct": PP_MAX_ABOVE_PIVOT_PCT, "pp_bonus": PP_BONUS,
    "require_breakout_volume_on_breakout": False,
    # 2026-12-03 新增項在原倉語意下不存在 → 全部關掉／釘回舊值，保住逐欄 fidelity 比對。
    "gap_above": False, "gap_above_bonus": 0.0,
    "gap_above_min_pct": GAP_ABOVE_MIN_PCT, "gap_above_lookback": GAP_ABOVE_LOOKBACK,
    "gap_above_max_report": GAP_ABOVE_MAX_REPORT, "gap_above_fill_tol_pct": GAP_ABOVE_FILL_TOL,
    "trend_ma_hard": False, "trend_ma_period": 150, "report_ma_period": 0,
    "min_price_to_year_high_pct_below_ma": None,
    # 2026-12-19：原倉沒有纏論 → 幾何釘回 swing、纏論候選與加分全關（fidelity 比對不受影響）
    "chan_seg": False, "contraction_geometry": "swing", "chan_rebound_max": 0.5,
}


def _rgate(rules: dict, key: str, default):
    """取 rules 裡的數值門檻；rules 沒帶（或帶 None）時退回模組常數（= config 值）。
    把 min_drawdown / tight_range / near_pivot / 52 週高 / 量能倍數這些原先寫死的門檻放進
    rules，才能「逐條開關」跑敏感度，也讓 RULES_LEGACY 釘回原倉數值。"""
    v = rules.get(key)
    if v is None:
        return default
    if isinstance(default, bool):
        return bool(v)
    if isinstance(default, int) and not isinstance(default, bool):
        return int(v)
    return float(v)


def _min_dd_floors(rules: dict, n: int = 0) -> list:
    """回撤「依段序分級」的下限表：回傳長度 n 的列表，第 i 個 = 第 (i+1) 段收縮的最低回撤（小數）。

    口徑：
      · rules['min_drawdown_by_index'] 有值 → 第 n 段下限 = 列表第 n-1 個；
        超出列表長度 → 沿用最後一個（跟 contraction_depth_pct_bands 的處理一致）；
        該位置是 None → 該段退回 min_drawdown。
      · 列表為空（原倉/legacy 口徑）→ 每一段都是 min_drawdown（0.03），行為與舊版完全相同。
    【課】JLAW 03-patterns.md:31-33：第1次 10–25%、第2次 5–12%、第3次 3–8% → 第 3 段下限 0.03。
    【未】第 1、2 段仍取 0.05（= 現行 min_drawdown）：分級只為了收下 JLAW 明文允許的
         3–8% 第 3/4 段，不順手放寬前兩段。
    注意：本函數只做「下限」，上限一律仍是 max_drawdown；深度帶 contraction_depth_pct_bands
         仍是軟性扣分，不因本項變成硬條件。
    """
    min_dd = float(_rgate(rules, 'min_drawdown', MIN_DRAWDOWN))
    graded = rules.get('min_drawdown_by_index')
    if graded is None:
        graded = MIN_DRAWDOWN_BY_INDEX
    graded = [x for x in (graded or [])]
    m = int(n)
    if m <= 0:
        m = max(len(graded), MAX_PULLBACKS)
    floors = []
    for i in range(m):
        if not graded:
            floors.append(min_dd)
            continue
        v = graded[i] if i < len(graded) else graded[-1]
        floors.append(min_dd if v is None else float(v))
    return floors

# 最後低點最小成交額（可配置，預設 1000 萬）
LAST_LOW_MIN_DOLLAR_VOLUME = get_env_float("HERMES_VCP_LAST_LOW_MIN_DOLLAR_VOLUME", _vcp.get("last_low_min_dollar_volume", 10_000_000))

NEAR_PIVOT_MIN_PCT = get_env_float("HERMES_VCP_NEAR_PIVOT_MIN_PCT", _near_pivot.get("window_min_pct", -6.0))
NEAR_PIVOT_MAX_PCT = get_env_float("HERMES_VCP_NEAR_PIVOT_MAX_PCT", _near_pivot.get("window_max_pct", 3.0))

VOLUME_DRY_THRESHOLD = get_env_float("HERMES_VCP_VOLUME_DRY_THRESHOLD", _volume.get("dry_threshold", 0.85))
BREAKOUT_VOL_MULTIPLIER = get_env_float("HERMES_VCP_BREAKOUT_VOL_MULTIPLIER", _volume.get("breakout_vol_multiplier", 1.2))
VOLUME_SHRINK_THRESHOLD = get_env_float("HERMES_VCP_VOLUME_SHRINK_THRESHOLD", _volume.get("shrink_threshold", 0.85))

SHORT_TREND_LOOKBACK = get_env_int("HERMES_VCP_SHORT_TREND_LOOKBACK", _structure.get("short_trend_lookback", 30))
LONG_TREND_LOOKBACK = get_env_int("HERMES_VCP_LONG_TREND_LOOKBACK", _structure.get("long_trend_lookback", 90))
SWING_WINDOW = get_env_int("HERMES_VCP_SWING_WINDOW", _structure.get("swing_window", 3))
MIN_BARS_BETWEEN_SWINGS = get_env_int("HERMES_VCP_MIN_BARS_BETWEEN_SWINGS", _structure.get("min_bars_between_swings", 5))
LONG_TERM_TREND_BONUS = get_env_float("HERMES_VCP_LONG_TERM_TREND_BONUS", _structure.get("long_term_trend_bonus", 5.0))

FIB_MAX_RECLAIM_DAYS = get_env_int("HERMES_VCP_FIB_MAX_RECLAIM_DAYS", _fibonacci.get("max_reclaim_days", 5))
FIB_RECLAIM_CLOSE_ABOVE = get_env_float("HERMES_VCP_FIB_RECLAIM_CLOSE_ABOVE", _fibonacci.get("reclaim_close_above", True))
FIB_RECLAIM_GAP_OK = get_env_float("HERMES_VCP_FIB_RECLAIM_GAP_OK", _fibonacci.get("reclaim_gap_ok", True))
FIB_TOUCH_TOLERANCE = get_env_float("HERMES_VCP_FIB_TOUCH_TOLERANCE", _fibonacci.get("touch_tolerance_pct", 0.015))

CONF_MIN_BODY_SHRINK = get_env_float("HERMES_VCP_CONF_MIN_BODY_SHRINK", _confirmation.get("min_body_shrink_pct", 0.85))
CONF_MIN_TR_SHRINK = get_env_float("HERMES_VCP_CONF_MIN_TR_SHRINK", _confirmation.get("min_tr_shrink_pct", 0.90))
CONF_VOL_SHRINK = get_env_float("HERMES_VCP_CONF_VOL_SHRINK", _confirmation.get("vol_shrink_threshold", 1.0))

VCP_BASE_SCORE = get_env_float("HERMES_VCP_BASE_SCORE", _scoring.get("vcp", {}).get("base_score", 50.0))
VCP_PER_CONTRACTION = get_env_float("HERMES_VCP_PER_CONTRACTION", _scoring.get("vcp", {}).get("per_contraction", 8.0))
VCP_DISTANCE_WEIGHT = get_env_float("HERMES_VCP_DISTANCE_WEIGHT", _scoring.get("vcp", {}).get("distance_weight", 2.0))
VCP_TIGHT_RANGE_WEIGHT = get_env_float("HERMES_VCP_TIGHT_RANGE_WEIGHT", _scoring.get("vcp", {}).get("tight_range_weight", 0.8))
VCP_TREND_STRENGTH_WEIGHT = get_env_float("HERMES_VCP_TREND_STRENGTH_WEIGHT", _scoring.get("vcp", {}).get("trend_strength_weight", 0.6))
VCP_VOLUME_DRY_BONUS = get_env_float("HERMES_VCP_VOLUME_DRY_BONUS", _scoring.get("vcp", {}).get("volume_dry_bonus", 8.0))
VCP_BREAKOUT_VOL_BONUS = get_env_float("HERMES_VCP_BREAKOUT_VOL_BONUS", _scoring.get("vcp", {}).get("breakout_vol_bonus", 8.0))
VCP_BREAKOUT_TODAY_BONUS = get_env_float("HERMES_VCP_BREAKOUT_TODAY_BONUS", _scoring.get("vcp", {}).get("breakout_today_bonus", 4.0))
VCP_STRONG_CONTRACTION_BONUS = get_env_float("HERMES_VCP_STRONG_CONTRACTION_BONUS", _scoring.get("vcp", {}).get("strong_contraction_bonus", 6.0))

CUP_BASE_SCORE = get_env_float("HERMES_CUP_BASE_SCORE", _scoring.get("cup_handle", {}).get("base_score", 56.0))
CUP_DISTANCE_WEIGHT = get_env_float("HERMES_CUP_DISTANCE_WEIGHT", _scoring.get("cup_handle", {}).get("distance_weight", 2.0))
CUP_DEPTH_WEIGHT = get_env_float("HERMES_CUP_DEPTH_WEIGHT", _scoring.get("cup_handle", {}).get("cup_depth_weight", 30.0))
CUP_HANDLE_DEPTH_WEIGHT = get_env_float("HERMES_CUP_HANDLE_DEPTH_WEIGHT", _scoring.get("cup_handle", {}).get("handle_depth_weight", 80.0))
CUP_TREND_STRENGTH_WEIGHT = get_env_float("HERMES_CUP_TREND_STRENGTH_WEIGHT", _scoring.get("cup_handle", {}).get("trend_strength_weight", 0.6))
CUP_VOLUME_DRY_BONUS = get_env_float("HERMES_CUP_VOLUME_DRY_BONUS", _scoring.get("cup_handle", {}).get("volume_dry_bonus", 6.0))
CUP_BREAKOUT_VOL_BONUS = get_env_float("HERMES_CUP_BREAKOUT_VOL_BONUS", _scoring.get("cup_handle", {}).get("breakout_vol_bonus", 8.0))
CUP_BREAKOUT_TODAY_BONUS = get_env_float("HERMES_CUP_BREAKOUT_TODAY_BONUS", _scoring.get("cup_handle", {}).get("breakout_today_bonus", 4.0))
CUP_HANDLE_DAYS_BONUS = get_env_float("HERMES_CUP_HANDLE_DAYS_BONUS", _scoring.get("cup_handle", {}).get("handle_days_bonus", 3.0))

DYNAMIC_ADJUSTMENT_ENABLED = _dynamic.get("enabled", True)
ATR_PERIOD = _dynamic.get("atr_period", 14)
HIGH_VOL_PERCENTILE = _dynamic.get("high_volatility_percentile", 80)
LOW_VOL_PERCENTILE = _dynamic.get("low_volatility_percentile", 20)

MIN_PRICE_TO_YEAR_HIGH_PCT = CONFIG.get("trend_filter", {}).get("min_price_to_year_high_pct", 0.65)
# 2026-12-03 新增的 trend／gap_above 常數必須在 CONTRACTION_RULES 之前定義，見該處上方區塊。
HANDLE_BELOW_MIDLINE_PENALTY = CONFIG.get("cup_handle", {}).get("handle_below_midline_penalty", -3.0)

# 杯柄严格参数
RIM_ALIGNMENT_MIN = get_env_float("HERMES_VCP_RIM_ALIGNMENT_MIN", _cup.get("rim_alignment_min", 0.85))
RIM_ALIGNMENT_MAX = get_env_float("HERMES_VCP_RIM_ALIGNMENT_MAX", _cup.get("rim_alignment_max", 1.08))
CUP_DEPTH_MIN = get_env_float("HERMES_VCP_CUP_DEPTH_MIN", _cup.get("cup_depth_min", 0.10))
CUP_DEPTH_MAX = get_env_float("HERMES_VCP_CUP_DEPTH_MAX", _cup.get("cup_depth_max", 0.45))
HANDLE_DEPTH_MIN = get_env_float("HERMES_VCP_HANDLE_DEPTH_MIN", _cup.get("handle_depth_min", 0.02))
HANDLE_DEPTH_MAX = get_env_float("HERMES_VCP_HANDLE_DEPTH_MAX", _cup.get("handle_depth_max", 0.20))
HANDLE_MAX_HEIGHT_PCT = get_env_float("HERMES_VCP_HANDLE_MAX_HEIGHT_PCT", _cup.get("handle_max_height_pct", 0.10))
HANDLE_ALLOW_BELOW_MIDLINE = get_env_float("HERMES_VCP_HANDLE_ALLOW_BELOW_MIDLINE", _cup.get("handle_allow_below_midline", False))
HANDLE_MAX_FIB_RETRACEMENT = get_env_float("HERMES_VCP_HANDLE_MAX_FIB_RETRACEMENT", _cup.get("handle_max_fib_retracement", 0.618))
# ---- 杯柄第六輪（2026-12-02 使用者要求：柄不得低於杯身 0.618、杯底要圓）----
HANDLE_RIM_TOL_PCT = get_env_float("HERMES_VCP_HANDLE_RIM_TOL_PCT", _cup.get("handle_rim_tol_pct", 0.005))
HANDLE_MAX_DEPTH_FRAC_OF_CUP = get_env_float("HERMES_VCP_HANDLE_MAX_DEPTH_FRAC_OF_CUP",
                                             _cup.get("handle_max_depth_frac_of_cup", 0.382))
CUP_ROUND_NEAR_PCT = get_env_float("HERMES_VCP_CUP_ROUND_NEAR_PCT", _cup.get("cup_round_near_pct", 0.05))
CUP_ROUND_MIN_FRAC = get_env_float("HERMES_VCP_CUP_ROUND_MIN_FRAC", _cup.get("cup_round_min_frac", 0.22))
CUP_ROUND_MIN_SPAN = get_env_int("HERMES_VCP_CUP_ROUND_MIN_SPAN", _cup.get("cup_round_min_span", 8))
CUP_ROUND_MAX_BAR_MOVE_PCT = get_env_float("HERMES_VCP_CUP_ROUND_MAX_BAR_MOVE_PCT",
                                           _cup.get("cup_round_max_bar_move_pct", 7.0))
CUP_SYMMETRY_MIN = get_env_float("HERMES_VCP_CUP_SYMMETRY_MIN", _cup.get("cup_symmetry_min", 0.55))
CUP_SYMMETRY_MAX = get_env_float("HERMES_VCP_CUP_SYMMETRY_MAX", _cup.get("cup_symmetry_max", 1.80))
# 杯寬上限與「右杯沿必須夠新」的窗口
CUP_MAX_BARS = get_env_int("HERMES_VCP_CUP_MAX_BARS", _cup.get("cup_max_bars", 150))
CUP_RIM_RECENT_BARS = get_env_int("HERMES_VCP_CUP_RIM_RECENT_BARS", _cup.get("cup_rim_recent_bars", 45))



STAGE1_PERIOD = os.environ.get('HERMES_VCP_STAGE1_PERIOD', _data_fetch.get("stage1_period", "20d"))
STAGE2_PERIOD = os.environ.get('HERMES_VCP_STAGE2_PERIOD', _data_fetch.get("stage2_period", "10mo"))
STAGE1_BATCH = get_env_int("HERMES_VCP_STAGE1_BATCH", _data_fetch.get("stage1_batch", 90))
STAGE2_BATCH = get_env_int("HERMES_VCP_STAGE2_BATCH", _data_fetch.get("stage2_batch", 100))
DOWNLOAD_TIMEOUT = get_env_int("HERMES_VCP_DOWNLOAD_TIMEOUT", _data_fetch.get("download_timeout", 30))
MAX_RETRIES = get_env_int("HERMES_VCP_MAX_RETRIES", _data_fetch.get("max_retries", 3))
RETRY_DELAY = get_env_float("HERMES_VCP_RETRY_DELAY", _data_fetch.get("retry_delay", 5.0))
NASDAQ_CACHE_HOURS = get_env_int("HERMES_VCP_NASDAQ_CACHE_HOURS", _data_fetch.get("nasdaq_cache_hours", 24))

STAGE1_BATCH_SIZE = get_env_int("HERMES_VCP_STAGE1_BATCH", _parallel.get("stage1_batch_size", 90))
STAGE2_BATCH_SIZE = get_env_int("HERMES_VCP_STAGE2_BATCH", _parallel.get("stage2_batch_size", 100))
MAX_WORKERS = get_env_int("HERMES_VCP_MAX_WORKERS", _parallel.get("max_workers", 8))
UNIVERSE_SHARD_COUNT = get_env_int("HERMES_VCP_UNIVERSE_SHARD_COUNT", _parallel.get("universe_shard_count", 18))
WORKER_CONCURRENCY = get_env_int("HERMES_VCP_WORKER_CONCURRENCY", _parallel.get("worker_concurrency", 6))

TOP_N = get_env_int("HERMES_VCP_TOP_N", _output.get("top_n", 10))
MARKDOWN_FORMAT = _output.get("markdown_format", True)
INCLUDE_LOGIC = _output.get("include_logic", True)
INCLUDE_RECENT_WINDOWS = _output.get("include_recent_windows", True)

QUALITY_FILTER_ENABLED = _quality_filter.get("enabled", True)
QUALITY_MIN_SCORE_BY_STAGE = _quality_filter.get("min_score_by_stage", {
    "剛突破": 65.0,
    "近突破點": 55.0,
    "整理末端": 40.0,
})
DEFAULT_QUALITY_MIN_SCORE = _quality_filter.get("default_min_score", 50.0)

RISK_DISCLAIMER = _risk


# ============================================================
# 核心函数（原行 28–34, 194–204；以及原 us_pattern_scan.py 的 local_extrema /
# trailing_avg_dollar_volume / append_log 副本）
# ============================================================

def pct(a, b):
    if b == 0:
        return 0.0
    return (a / b - 1.0) * 100.0


def rolling_sma(series: pd.Series, n: int) -> pd.Series:
    return series.rolling(n).mean()


def local_extrema(df: pd.DataFrame, kind: str, lookback=90, window=SWING_WINDOW, max_results=None):
    """原 us_pattern_scan.py 行 247–263，逐行照抄。"""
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
    if max_results is not None and len(idxs) > max_results:
        return sdf, idxs[-max_results:]
    return sdf, idxs


def trailing_avg_dollar_volume(df, idx, days=20):
    """原 us_pattern_scan.py 行 319–329（idx 版），逐行照抄。
    注意：core.hermes_core.trailing_avg_dollar_volume(df, days) 簽名不同（無 idx），不可代換。"""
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


def append_log(stderr_path: str, message: str):
    """原 us_pattern_scan.py 行 128–131。"""
    from datetime import datetime, timezone
    ts = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    with open(stderr_path, 'a', encoding='utf-8') as f:
        f.write(f"[{ts}] {message}\n")


def calculate_atr(df, period=14):
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    close = df['Close'].astype(float)
    prev_close = close.shift(1)
    tr1 = high - low
    tr2 = (high - prev_close).abs()
    tr3 = (low - prev_close).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(period).mean()
    return atr


# ---------------------------------------------------------------- 日期維度（本 port 新增）
# 原代碼把日期放在 df['Date'] 欄（yfinance 抓數後 reset_index 的形狀）。
# us-all-scanner 的 df 索引是交易日 DatetimeIndex（CONTRACT §3），此時先補出一個
# 'Date' 欄，讓原代碼所有 ['Date'] 取值照舊成立，且完全不影响數值計算。
def _attach_date_col(df: pd.DataFrame) -> pd.DataFrame:
    if 'Date' in df.columns:
        return df
    if isinstance(df.index, pd.DatetimeIndex):
        idx = df.index
        try:
            if getattr(idx, 'tz', None) is not None:
                idx = idx.tz_localize(None)
        except Exception:
            pass
        out = df.copy()
        out['Date'] = idx
        return out
    return df


def _dstr(value) -> str | None:
    """任何 pandas Timestamp/datetime → 'YYYY-MM-DD'；取不到回 None。"""
    try:
        if value is None or (isinstance(value, float) and pd.isna(value)):
            return None
        ts = pd.Timestamp(value)
        if pd.isna(ts):
            return None
        return ts.strftime('%Y-%m-%d')
    except Exception:
        return None


def _date_at(frame: pd.DataFrame, pos: int) -> str | None:
    """以「位置」取日期（frame 已 reset_index(drop=True) 或帶 DatetimeIndex）。"""
    try:
        row = frame.iloc[pos]
    except Exception:
        return None
    if 'Date' in frame.columns:
        return _dstr(row['Date'])
    return _dstr(frame.index[pos])


def _argmax_pos(series: pd.Series) -> int:
    return int(series.astype(float).idxmax())


def _group_pullbacks_by_swing_high(cands: list) -> list:
    """規則 1（disjoint）的收縮段切分。

    原倉把「每個局部低點」配對「它之前最近的局部高點」，所以同一個 swing high 後面的多個
    局部低點會各自成一段——兩段同一起點、後段把前段整段包住（實測 234 條命中裡 38 條有重疊框）。
    但兩段之間沒有 swing high，代表中間沒有反彈，本質上是同一段回檔。

    本函數把候選按 swing high 分組，一組只留「該段最深的那個低點」（同 high → 最低 low =
    最大回撤；平低點取較後者），其餘丟掉。分組後的段天然依時間先後排列、且
    high_idx_(n) > low_idx_(n-1)（段與段之間必定隔了一次 swing high），時間上不重疊。
    """
    grouped: dict[int, dict] = {}
    for p in cands:
        g = grouped.get(p['high_idx'])
        if g is None or (p['low_price'], p['low_idx']) < (g['low_price'], g['low_idx']):
            grouped[p['high_idx']] = p
    return sorted(grouped.values(), key=lambda p: p['low_idx'])


def _find_upleg(df: pd.DataFrame, g_hi: int, h_price: float, low_positions: list,
                atr_series, rules: dict, prev_low_pos: int | None = None,
                prev_low_price: float | None = None) -> dict | None:
    """規則 3：找該段收縮「之前的上漲段」（swing low → 該段的 swing high）。

    候選上腿低點 = 全 frame 的局部低點（local_extrema，window=SWING_WINDOW）。
    條件（全部成立才算一段明確的上漲）：
      a) 該低點在 swing high 之前，且兩者至少間隔 upleg_min_bars 根、不超過 upleg_lookback 根；
      b) 該低點到 swing high 之間沒有更高的高點（這條腿真的收在該 swing high，不是中途更高點回落）；
      c) 漲幅 (h_price - low) / low * 100 >= upleg_min_gain_pct
         或   絕對漲幅 (h_price - low) >= upleg_min_atr_multiple * ATR(該 high 那根)。
    回傳涨幅最大的合格上腿（含起訖日、根數、漲幅%、ATR 倍數），找不到回傳 None。
    """
    min_pct = float(rules.get('upleg_min_gain_pct', UPLEG_MIN_GAIN_PCT))
    min_atr = float(rules.get('upleg_min_atr_multiple', UPLEG_MIN_ATR_MULTIPLE))
    min_bars = int(rules.get('upleg_min_bars', UPLEG_MIN_BARS))
    lookback = int(rules.get('upleg_lookback', UPLEG_LOOKBACK))
    if g_hi < 1 or not low_positions:
        return None
    highs = df['High'].astype(float).to_numpy()
    lows = df['Low'].astype(float).to_numpy()
    lo_bound = max(0, g_hi - max(min_bars + 1, lookback))
    atr_at_hi = None
    if atr_series is not None:
        try:
            v = float(atr_series.iloc[g_hi])
            atr_at_hi = v if np.isfinite(v) and v > 0 else None
        except Exception:
            atr_at_hi = None
    best = None
    for j in low_positions:
        if j < lo_bound:
            continue
        if j > g_hi - min_bars:
            break
        # ---- 規則 3b（upleg_from_prev）：腿必須是「前一段收縮之後」重新長出來的腿 ----
        #      起點不得早於前一段收縮低點那根（同根可以：前一段低點就是這條腿的起點），
        #      且腿低不得低於前一段收縮低點 → 排除 PPLI 那种腿低 34.79 < 前段低點 38.07、
        #      CASY 那种跨過前一段整段、沿用更早更低腿的配對。
        if rules.get('upleg_from_prev') and prev_low_pos is not None:
            if j < int(prev_low_pos):
                continue
            if prev_low_price is not None and float(lows[j]) < float(prev_low_price) - 1e-9:
                continue
        l_price = float(lows[j])
        if l_price <= 0 or l_price >= h_price:
            continue
        # b) 這條腿的頂點就是該段的 swing high（上腿區間內不得出現比它更高的高點）。
        #    upleg_peak_max_above_pct 給一點容忍：allowed 前波高點比該段 swing high 高出 X%
        #    （0＝完全不得高出；1–2＝容許「差不多高」的雙高點，仍拒掉明顯下跌結構）。
        #    upleg_require_leg_peak=false 則整條放寬。
        if rules.get('upleg_require_leg_peak', UPLEG_REQUIRE_LEG_PEAK):
            tol_above = float(rules.get('upleg_peak_max_above_pct', UPLEG_PEAK_MAX_ABOVE_PCT)) / 100.0
            if float(highs[j:g_hi + 1].max()) > h_price * (1.0 + tol_above) + 1e-9:
                continue
        gain_abs = h_price - l_price
        gain_pct = gain_abs / l_price * 100.0
        ok_pct = gain_pct >= min_pct - 1e-9
        ok_atr = (min_atr > 0 and atr_at_hi is not None and gain_abs >= min_atr * atr_at_hi)
        if not (ok_pct or ok_atr):
            continue
        cand = {
            'low_pos': int(j),
            'low_date': _date_at(df, j),
            'low_price': round(l_price, 4),
            'high_date': _date_at(df, g_hi),
            'high_price': round(float(h_price), 4),
            'bars': int(g_hi - j),
            'gain_pct': round(gain_pct, 2),
            'gain_atr': round(gain_abs / atr_at_hi, 2) if atr_at_hi else None,
            'via': 'pct' if ok_pct else 'atr',
        }
        if best is None:
            best = cand
        elif rules.get('upleg_nearest'):
            # ---- 規則 3d（upleg_prefer_nearest）：取「離該段收縮最近」的合格腿（腿低那根最晚），
            #      同一起點才比漲幅。舊口徑取漲幅最大的腿，會把跨過前一段收縮的陳年長腿當成本段上腿
            #      （CASY 的 C2 之前用 9-23→11-16，其實該段的腿是 11-02→11-16）。----
            if (cand['low_pos'] > best['low_pos']
                    or (cand['low_pos'] == best['low_pos'] and cand['gain_pct'] > best['gain_pct'])):
                best = cand
        elif cand['gain_pct'] > best['gain_pct']:
            best = cand
    return best


def _find_final_base(df: pd.DataFrame, after_pos: int, rules: dict) -> dict | None:
    """規則 5：最後一段收縮低點（after_pos）之後的窄幅盤整區。

    在 (after_pos, len(df)-1] 內找「最長、且盡量貼著最後一根 K」的窗口，
    窗口高度 (區間最高 High - 區間最低 Low) / 最低 Low * 100 <= final_base_max_pct，
    根數介於 final_base_min_bars .. final_base_max_bars。找不到回傳 None。
    """
    max_pct = float(rules.get('final_base_max_pct', FINAL_BASE_MAX_PCT))
    min_bars = int(rules.get('final_base_min_bars', FINAL_BASE_MIN_BARS))
    max_bars = int(rules.get('final_base_max_bars', FINAL_BASE_MAX_BARS))
    last = len(df) - 1
    start_min = int(after_pos) + 1
    if start_min > last or min_bars < 1:
        return None
    highs = df['High'].astype(float).to_numpy()
    lows = df['Low'].astype(float).to_numpy()
    avail = last - start_min + 1
    for span in range(min(max_bars, avail), min_bars - 1, -1):
        for end in range(last, start_min + span - 2, -1):
            start = end - span + 1
            if start < start_min:
                break
            hi = float(highs[start:end + 1].max())
            lo = float(lows[start:end + 1].min())
            if lo <= 0:
                continue
            height_pct = (hi - lo) / lo * 100.0
            if height_pct <= max_pct + 1e-9:
                return {
                    'start_pos': int(start), 'end_pos': int(end), 'bars': int(span),
                    'start_date': _date_at(df, start), 'end_date': _date_at(df, end),
                    'high': round(hi, 4), 'low': round(lo, 4),
                    'height_pct': round(height_pct, 2),
                }
    return None



def _upleg_fib618_check(recent: pd.DataFrame, hi: int, li: int, upleg: dict | None,
                        rules: dict) -> dict | None:
    """規則 7：該段收縮的上升腿（規則 3 的 upleg）在收縮期間有沒有把 0.618 回撤位跌穿太久。

    水位 = 腿高 − fib618_level ×(腿高 − 腿低)。數的是**收盤**在該水位之下的根數
    （收盤口徑，避免單日長下影就把形態判死），窗口 = 該段 swing high → swing low。
    streak（預設）看最長連續跌破；total 看段內累計。回傳 None＝規則關掉或該段沒有上腿。
    """
    if not upleg:
        return None
    ratio = float(rules.get('fib618_level', UPLEG_FIB618_LEVEL))
    max_days = int(rules.get('fib618_max_days_below', UPLEG_FIB618_MAX_DAYS_BELOW))
    mode = str(rules.get('fib618_below_mode', UPLEG_FIB618_BELOW_MODE) or 'streak').strip().lower()
    leg_low = float(upleg['low_price'])
    leg_high = float(upleg['high_price'])
    if leg_high <= leg_low or ratio <= 0:
        return None
    level = leg_high - ratio * (leg_high - leg_low)
    closes = recent['Close'].astype(float).to_numpy()[int(hi):int(li) + 1]
    below = [bool(c < level - 1e-9) for c in closes]
    streak = run = 0
    for b in below:
        if b:
            run += 1
            streak = max(streak, run)
        else:
            run = 0
    total = int(sum(1 for b in below if b))
    days = streak if mode != 'total' else total
    return {'ratio': round(ratio, 4), 'level': round(level, 4),
            'leg_low': round(leg_low, 4), 'leg_high': round(leg_high, 4),
            'window_bars': int(len(below)), 'streak_below': int(streak),
            'total_below': total, 'days_below': int(days),
            'max_days_below': int(max_days), 'mode': ('total' if mode == 'total' else 'streak'),
            'held': bool(days <= max_days)}


def _find_prior_advance(df: pd.DataFrame, end_pos: int, rules: dict, ref_high: float | None = None) -> dict | None:
    """第三輪②：形態之前必須先有一段 ≥prior_advance_min_pct 的上漲（【課】03-patterns.md:30/:44）。

    在 [end_pos - prior_advance_lookback, end_pos] 這段窗口內找「最低 Low → 其後最高 High」的單段漲幅；
    不到門檻回 None。end_pos 由 prior_advance_anchor 決定：
      pattern_start（預設）= 形態起點（第一段收縮的上腿低點）之前，
      first_high            = 第一段收縮的 swing high 之前（把上腿本身也算進去，較寬）。

    第七輪（2026-12-02）加兩道「這段上漲必須就是本形態的上漲段」的濾網，并在候選裡優先取最近的那段：
      prior_advance_fresh_bars：上漲段的高點距 end_pos 不得超過這多根（0=不限制）。
      prior_advance_max_above_pct：上漲段高點不得比形態的 swing high（ref_high）高出這多%（999=不限制）。
      prior_advance_nearest：合格候選裡取「高點最晚」的那段（舊口徑取漲幅最大那段）。
    """
    look = int(rules.get('prior_advance_lookback', PRIOR_ADVANCE_LOOKBACK))
    min_pct = float(rules.get('prior_advance_min_pct', PRIOR_ADVANCE_MIN_PCT))
    last = len(df) - 1
    end_pos = int(min(max(end_pos, 0), last))
    start = max(0, end_pos - look)
    if end_pos - start < 5:
        return None
    lows = df['Low'].astype(float).to_numpy()
    highs = df['High'].astype(float).to_numpy()
    cands = []
    run_min = float(lows[start])
    run_min_pos = start
    for i in range(start, end_pos + 1):
        if float(lows[i]) < run_min:
            run_min = float(lows[i])
            run_min_pos = i
        if run_min <= 0:
            continue
        gain = (float(highs[i]) - run_min) / run_min * 100.0
        if gain >= min_pct - 1e-9:
            cands.append({'low_pos': int(run_min_pos), 'low_date': _date_at(df, run_min_pos),
                          'low_price': round(run_min, 4), 'high_pos': int(i),
                          'high_date': _date_at(df, i), 'high_price': round(float(highs[i]), 4),
                          'bars': int(i - run_min_pos), 'gain_pct': round(gain, 2)})
    if not cands:
        return None
    fresh = int(rules.get('prior_advance_fresh_bars', PRIOR_ADVANCE_FRESH_BARS) or 0)
    if fresh > 0:
        cands = [d for d in cands if (end_pos - d['high_pos']) <= fresh]
    max_above = float(rules.get('prior_advance_max_above_pct', PRIOR_ADVANCE_MAX_ABOVE_PCT))
    if ref_high and max_above < 900.0:
        cands = [d for d in cands if d['high_price'] <= float(ref_high) * (1.0 + max_above / 100.0) + 1e-9]
    if not cands:
        return None
    if rules.get('prior_advance_nearest'):
        cands.sort(key=lambda d: (d['high_pos'], d['gain_pct']), reverse=True)
    else:
        cands.sort(key=lambda d: (d['gain_pct'], d['high_pos']), reverse=True)
    return cands[0]


def _depth_band_check(depth_pcts: list, rules: dict) -> tuple:
    """第三輪③：分段深度帶（【課】03-patterns.md:31-33：d1 10–25%、d2 5–12%、d3 3–8%）。

    軟性：不剔除，只回 (ok, detail_list, 超出段數)；呼叫端按 depth_band_penalty 扣分。
    第 4 段來源未給數字（03-patterns.md:40）→ 沿用最後一條帶（屬【未】）。
    """
    bands = rules.get('depth_bands') or []
    detail, miss = [], 0
    for i, d in enumerate(depth_pcts):
        band = bands[i] if i < len(bands) else (bands[-1] if bands else None)
        if band is None:
            detail.append({'i': i + 1, 'depth_pct': d, 'band': None, 'in_band': True})
            continue
        lo, hi = float(band[0]), float(band[1])
        ok = (lo - 1e-9) <= d <= (hi + 1e-9)
        if not ok:
            miss += 1
        detail.append({'i': i + 1, 'depth_pct': d, 'band': [lo, hi], 'in_band': ok})
    return (miss == 0, detail, miss)


def _pocket_pivot_check(df: pd.DataFrame, pivot: float, rules: dict) -> dict:
    """第三輪④：口袋樞紐點（【課】03-patterns.md:55-61、trading_checklist.md:12-14）。

    四條件：①當日量 > 前 pp_vol_window 根均量 ②收高（close>open 且 close>前收）
    ③仍在收縮/盤整區（收盤不得高於 pivot 超過 pp_max_above_pivot_pct%）
    ④樞紐（pivot 那根）已運行 >= pp_min_pivot_age_bars 根。
    只做加分與標籤，不做硬門檻。回傳含各條旗標的 dict（pocket_pivot=全中與否）。
    """
    w = int(rules.get('pp_vol_window', PP_VOL_WINDOW))
    min_age = int(rules.get('pp_min_pivot_age_bars', PP_MIN_PIVOT_AGE_BARS))
    max_above = float(rules.get('pp_max_above_pivot_pct', PP_MAX_ABOVE_PIVOT_PCT))
    n = len(df)
    out = {'pocket_pivot': False, 'vol_ratio': None, 'pivot_age_bars': None,
           'above_pivot_pct': None, 'c_vol': False, 'c_up_close': False,
           'c_in_range': False, 'c_pivot_age': False, 'vol_window': w,
           'min_pivot_age_bars': min_age, 'max_above_pivot_pct': max_above}
    if n < w + 2 or pivot <= 0:
        return out
    vol = df['Volume'].astype(float)
    o_arr = df['Open'].astype(float).to_numpy()
    c_arr = df['Close'].astype(float).to_numpy()
    h_arr = df['High'].astype(float).to_numpy()
    avg_prev = float(vol.iloc[-(w + 1):-1].mean())          # 前 w 根均量（不含當日）
    today_v = float(vol.iloc[-1])
    out['vol_ratio'] = round(today_v / avg_prev, 3) if avg_prev > 0 else None
    out['c_vol'] = bool(avg_prev > 0 and today_v > avg_prev)
    out['c_up_close'] = bool(c_arr[-1] > o_arr[-1] and c_arr[-1] > c_arr[-2])
    above_pct = (float(c_arr[-1]) / pivot - 1.0) * 100.0
    out['above_pivot_pct'] = round(above_pct, 2)
    out['c_in_range'] = bool(above_pct <= max_above + 1e-9)
    seg = h_arr[-(w + 1):-1]                                 # 前 w 根裡最高點＝運行中的樞紐
    age = (n - 1) - (int(np.argmax(seg)) + (n - 1 - w)) if len(seg) else 0
    out['pivot_age_bars'] = int(max(age, 0))
    out['c_pivot_age'] = bool(out['pivot_age_bars'] >= min_age)
    out['pocket_pivot'] = bool(out['c_vol'] and out['c_up_close'] and out['c_in_range'] and out['c_pivot_age'])
    return out


def _contraction_depth_pair_ok(prev: dict, cur: dict, rules: dict, symbol: str = '',
                               stderr_path: str = None):
    """規則 2 / 規則 4：相鄰兩段的深度比較。回傳 (ok, reason)。

    decreasing_margin=False → 原倉語意（cur < prev 即可）。
    decreasing_margin=True  → 要「遞減到位」：cur <= min(prev*factor, prev - min_pp/100)。
    strict_decreasing=True  → 再加一條：以顯示口徑（1 位小數）也要嚴格遞減。
    """
    if rules.get('decreasing_margin'):
        factor = float(rules.get('decrease_factor', 1.0))
        min_pp = float(rules.get('min_decrease_pp', 0.0)) / 100.0
        limit = min(prev['drawdown'] * factor, prev['drawdown'] - min_pp)
        if cur['drawdown'] > limit + 1e-12:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail dd_not_shrink (prev_dd={prev['drawdown']:.2%}, cur_dd={cur['drawdown']:.2%}, limit={limit:.2%}, factor={factor}, min_pp={min_pp:.4f})")
            return False, 'dd_not_shrink'
    else:
        # 放寬：只要後波回撤 < 前波即可（factor=1.0, offset=0）
        if cur['drawdown'] >= prev['drawdown']:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail dd_not_decrease (prev_dd={prev['drawdown']:.2%}, cur_dd={cur['drawdown']:.2%})")
            return False, 'dd_not_decrease'

    if rules.get('strict_decreasing'):
        d_prev = round(prev['drawdown'] * 100.0, 1)
        d_cur = round(cur['drawdown'] * 100.0, 1)
        if d_cur >= d_prev:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail dd_not_strict_display (prev={d_prev}%, cur={d_cur}%)")
            return False, 'dd_not_strict_display'
    return True, ''


def _contraction_pair_ok(prev: dict, cur: dict, rules: dict, symbol: str = '', stderr_path: str = None,
                         check_depth: bool = True):
    """相鄰兩段收縮能不能排成同一組 VCP。回傳 (ok, reason)。

    rules['disjoint']            規則 1：cur 的起點必須在 prev 的終點之後（時間不重疊）。
                                 （候補已先用 _group_pullbacks_by_swing_high 切過，此處是保險 assertions。）
    rules['decreasing_margin']   規則 2：深度要「遞減到位」；False 時退回原倉的 d_n < d_(n-1)。
    rules['strict_decreasing']   規則 4：顯示口徑（1 位小數）也要嚴格遞減。
                                 開著時深度比對改在「整條序列」層級做（見 detect_vcp），
                                 這裡先跳過，免得把不遞減的段修剪掉而不是整筆擋掉。
    低點容忍與低點間隔兩條規則照原倉不動。
    """
    # ---- 規則 1：收縮段時間上不重疊（先擋結構性錯誤，再比深度）----
    if rules.get('disjoint') and cur['high_idx'] <= prev['low_idx']:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail overlap (prev_low_idx={prev['low_idx']}, cur_high_idx={cur['high_idx']}, prev_high_idx={prev['high_idx']})")
        return False, 'overlap'

    # ---- 規則 2 / 4：深度遞減（strict 模式改在序列層級把關）----
    if check_depth:
        ok, reason = _contraction_depth_pair_ok(prev, cur, rules, symbol, stderr_path)
        if not ok:
            return False, reason

    # ---- 規則 8（low_floor）：每次收縮的底部不得低於前一次收縮的底部（等高可）。
    #      2026-12-06 使用者調整：舊版「swing high 逐段抬高」與收斂加分互斥（M2），
    #      改底部地板規則——high 可收斂下降（經典 VCP），low 不得創新低。----
    if rules.get('low_floor') and cur['low_price'] < prev['low_price'] - 1e-9:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail low_below_prev (prev_low={prev['low_price']:.2f}, cur_low={cur['low_price']:.2f})")
        return False, 'low_below_prev'

    # ---- 規則 6（rising_lows）：收縮後的位置要一層比一層高（嚴格高於前段低點）----
    if rules.get('rising_lows') and cur['low_price'] <= prev['low_price'] + 1e-9:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail low_not_rising (prev_low={prev['low_price']:.2f}, cur_low={cur['low_price']:.2f})")
        return False, 'low_not_rising'

    # 低點容忍：cur_low >= prev_low * low_price_tolerance（第三輪 1.0 → 0.995，見 config 註解；
    #           rules 沒帶時退回模組常數，RULES_LEGACY 釘回 1.0）
    low_tol = _rgate(rules, 'low_price_tolerance', LOW_PRICE_TOLERANCE)
    if cur['low_price'] < prev['low_price'] * low_tol:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail low_not_higher (prev_low={prev['low_price']:.2f}, cur_low={cur['low_price']:.2f}, tolerance={low_tol})")
        return False, 'low_not_higher'

    if cur['low_idx'] - prev['low_idx'] < MIN_BARS_BETWEEN_LOWS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction fail bars_between_lows (prev_idx={prev['low_idx']}, cur_idx={cur['low_idx']}, min={MIN_BARS_BETWEEN_LOWS})")
        return False, 'bars_between_lows'

    return True, ''


def _search_best_contraction_sequence(pullbacks: list, recent_len: int, rules: dict,
                                      symbol: str = '', stderr_path: str = None):
    """在原倉的序列搜尋（MIN_PULLBACKS..MAX_PULLBACKS 的連續窗口 + 同 tie-break）裡，
    用 `rules` 決定相鄰兩段是否可排；回傳選中的序列或 None。

    strict_decreasing 開著時，深度比對不在這裡做（check_depth=False）：
    段數只按結構條件選，選完再由 detect_vcp 對「整條序列」驗嚴格遞減，
    不遞減就整筆擋掉，而不是回頭去修剪段數。

    第四輪「依段序分級的回撤下限」在這裡是嚴格口徑：第 i 段（i 從 1 起算＝這條 VCP 的第幾次
    收縮）的深度必須 >= floors[i-1]，floors 由 rules['min_drawdown_by_index'] 決定
    （見 _min_dd_floors）。候補生成層只按「候選段的時間序」預篩（該段可能坐到的最寬位置），
    真正決定段序的是這裡：一個時間上排第 3、深度 4% 的候選拿去當序列第 1 段（下限 5%）會被拒，
    所以分級不會把第 1、2 段變寬。floors 全部等於 min_drawdown（原倉/legacy 口徑）時本條
    永遠不會拒絕，行為與舊版完全相同。"""
    check_depth = not rules.get('strict_decreasing')
    floors = _min_dd_floors(rules, MAX_PULLBACKS)
    best = None
    max_len = min(MAX_PULLBACKS, len(pullbacks))
    for seq_len in range(MIN_PULLBACKS, max_len + 1):
        for start in range(0, len(pullbacks) - seq_len + 1):
            seq = pullbacks[start:start + seq_len]
            ok = True
            reject = ''
            # ---- 依段序的回撤下限（第 n 段收縮 → floors[n-1]）----
            for i, seg in enumerate(seq):
                f = float(floors[min(i, len(floors) - 1)])
                if seg['drawdown'] < f - 1e-12:
                    ok, reject = False, 'dd_below_floor'
                    if stderr_path:
                        append_log(stderr_path, f"DEBUG_VCP {symbol}: contraction #{i + 1} dd={seg['drawdown']:.2%} < 段序下限 {f:.2%} (high_idx={seg['high_idx']}, low_idx={seg['low_idx']})")
                    break
            if not ok:
                continue
            # ---- 2026-12-16 使用者：上漲腿「第一段豁免、第 2 段起必備」----
            #   第一段的上漲前提由 prior_advance（形態前 ≥20% 上漲段）負責；從第 2 段開始，
            #   每段收縮仍必須有自己的合格上漲腿（≥15% 且 ≥2×ATR14、腿峰＝該段 swing high）。
            if rules.get('upleg'):
                _from = 1 if rules.get('upleg_exempt_first') else 0
                _miss = [i for i in range(_from, len(seq)) if seq[i].get('upleg') is None]
                if _miss:
                    if stderr_path:
                        append_log(stderr_path, f"DEBUG_VCP {symbol}: no_upleg_nonfirst at seq pos {[i + 1 for i in _miss]}")
                    continue
            for i in range(1, len(seq)):
                ok, reject = _contraction_pair_ok(seq[i - 1], seq[i], rules, symbol, stderr_path,
                                                  check_depth=check_depth)
                if not ok:
                    break
            if not ok:
                continue
            last_low_idx = seq[-1]['low_idx']
            if last_low_idx < recent_len - LAST_LOW_RECENCY:
                if stderr_path:
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low too old (idx={last_low_idx}, recency_limit={LAST_LOW_RECENCY}, recent_len={recent_len})")
                continue
            if best is None or (len(seq), seq[-1]['low_idx'], -seq[-1]['drawdown']) > (len(best), best[-1]['low_idx'], -best[-1]['drawdown']):
                best = seq
    return best


def find_gaps_above(df: pd.DataFrame, rules: dict | None = None) -> dict:
    """上方未補的向下跳空裂口。實作已搬到 core/gap_lib.py（四引擎共用，口徑只有一份），
    這裡留 wrapper 讓 vcp 內部與既有腳本仍能呼叫。"""
    from core import gap_lib
    return gap_lib.find_gaps_above(
        df, rules,
        report_ma_period=int(_rgate(rules, 'report_ma_period', REPORT_MA_PERIOD) or 0))


def _detect_vcp_core(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 206–486。判定/打分逐行照抄；新增日期擴充欄（標「port 新增」）
    與收縮段結構規則（規則 1 disjoint / 規則 2 帶幅度的深度遞減 / 規則 3 前置上漲段 /
    規則 4 嚴格遞減 / 規則 5 收縮後盤整區），以及第三輪按 JLAW 03-patterns 明文數字落地的
    ①形態年齡 25–75 根、②形態前 ≥20% 上漲段、③分段深度帶（軟性扣分）、
    ④口袋樞紐點（加分＋stage 標籤）、⑤剛突破必須放量 ≥1.3×、並把 52 週高/深度帶/
    tightness/近突破窗口/量能倍數這些原先寫死的門檻收緊並放進 rules（可逐條開關）。

    rules=None → 用 CONTRACTION_RULES（config + HERMES_VCP_* 覆蓋，預設全開）。
    rules=RULES_LEGACY → 完全走原倉的相鄰段規則與原倉放寬數值（tests/verify_vcp.py 逐欄比對用）。
    """
    rules = dict(CONTRACTION_RULES) if rules is None else rules
    df = _attach_date_col(df)
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 180:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: insufficient data ({len(df)} < 180)")
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: SMA NaN (sma50={df.iloc[-1]['sma50']}, sma150={df.iloc[-1]['sma150']}, sma150_prev20={df.iloc[-21]['sma150']})")
        return None

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: year_high <= 0")
        return None

    # 趨勢結構：不再硬性要求，改為加分項
    trend_structure_ok = (latest_close > sma150 and sma150 > sma150_prev20)
    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    # 價格相對 52 週高點：min_price_to_year_high_pct=0 時不限制
    # 第三輪：預設 0.75（距 52 週高 ≤25%；【課】03-patterns.md:30/:44 的領導股口徑，
    #   百分比本身屬【未】）。數值走 rules，RULES_LEGACY 釘回原倉的 0.0 以保住逐欄 fidelity。
    min_price_to_year_high = _rgate(rules, 'min_price_to_year_high_pct', MIN_PRICE_TO_YEAR_HIGH_PCT)
    # 2026-12-16 使用者：取消這道 52 週高門檻（min_price_to_year_high_pct = 0 即關閉）。
    #   關閉時連動態調整也不做，否則高 ATR 股會被 max(0.55, 0-0.05)=0.55 重新打開門檻。
    if DYNAMIC_ADJUSTMENT_ENABLED and min_price_to_year_high > 0 and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, min_price_to_year_high - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, min_price_to_year_high + 0.05)

    # 2026-12-03 ①：收盤在趨勢均線（預設 SMA150）之下時，52 週高門檻改用較寬的值。
    # config 沒給（null）→ 沿用原值，行為與舊版一致；RULES_LEGACY 恆為 None。
    _bma = (rules or {}).get('min_price_to_year_high_pct_below_ma')
    if _bma is not None and min_price_to_year_high > 0 and latest_close < sma150:
        min_price_to_year_high = float(_bma)

    min_price_threshold = year_high * min_price_to_year_high
    if min_price_to_year_high > 0 and latest_close < min_price_threshold:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: price below {min_price_to_year_high:.0%} of year_high (close={latest_close:.2f}, year_high={year_high:.2f}, threshold={min_price_threshold:.2f})")
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: avg dollar vol < 20M ({avg_dollar_vol_20:,.0f})")
        return None

    recent = df.tail(CONTRACTION_LOOKBACK).reset_index(drop=True)
    _, highs = local_extrema(recent, 'high', lookback=len(recent), window=3, max_results=None)
    _, lows = local_extrema(recent, 'low', lookback=len(recent), window=3, max_results=None)
    if len(highs) < 2 or len(lows) < 2:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: insufficient extrema (highs={len(highs)}, lows={len(lows)})")
        return None

    # ---- 規則 3（require_upleg_before_contraction）：每段收縮之前必須先有一段明確的上漲。
    #      上腿候選低點取自「整個 frame」的局部低點，不只 recent，
    #      否則第一段收縮的上漲腿常被 contraction_lookback=80 的窗口切掉。
    upleg_low_positions: list = []
    upleg_atr = None
    if rules.get('upleg'):
        _, upleg_low_positions = local_extrema(df, 'low', lookback=len(df),
                                               window=SWING_WINDOW, max_results=None)
        upleg_atr = calculate_atr(df, ATR_PERIOD)
    recent_offset = len(df) - len(recent)
    # 第三輪：單段深度帶也走 rules（config 0.03/0.35 → 0.05/0.25，【課】03-patterns.md:31-33；
    #         RULES_LEGACY 釘回 0.03/0.35）
    min_dd = _rgate(rules, 'min_drawdown', MIN_DRAWDOWN)
    max_dd = _rgate(rules, 'max_drawdown', MAX_DRAWDOWN)
    # ---- 第四輪：回撤下限依「段序」分級（第 n 段收縮 → floors[n-1]，【課】03-patterns.md:31-33
    #      第 3 段 3–8% → 0.03；第 1、2 段仍 0.05）。
    #      候補生成層的段序口徑：cand_rank ＝「這個 swing high→swing low 配對在 recent 窗內
    #      依時間先後（low_idx 遞增）排到的第幾個」，也就是它「最早可能是第幾段收縮」。
    #      因為下限隨段序單調變寬（0.05→0.03），用 cand_rank 當下限＝該候選在任何序列位置
    #      所能拿到的最寬下限，只做預篩；真正按「該段在序列中的序號」把關的是
    #      _search_best_contraction_sequence（那里第 1、2 段仍要 ≥5%，所以第 1 段不會變寬）。
    #      cand_rank 只計「結構上成立的收縮」（有前置 swing high、間隔夠、高低價合理），
    #      深度不合格的那樣仍然佔一個序，才不會把後面的段誤當第 1 段。----
    dd_floors = _min_dd_floors(rules, MAX_PULLBACKS)

    pullbacks = []
    cand_rank = 0
    for li in lows:
        prev_highs = [h for h in highs if h < li]
        if not prev_highs:
            continue
        hi = prev_highs[-1]
        if li - hi < MIN_BARS_BETWEEN_LOWS:
            continue
        h_price = float(recent.iloc[hi]['High'])
        l_price = float(recent.iloc[li]['Low'])
        if h_price <= 0 or l_price <= 0 or l_price >= h_price:
            continue
        cand_rank += 1
        dd = (h_price - l_price) / h_price
        floor_dd = float(dd_floors[min(cand_rank - 1, len(dd_floors) - 1)])
        if not (floor_dd <= dd <= max_dd):
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: pullback dd={dd:.2%} out of range [{floor_dd:.0%},{max_dd:.0%}] (rank={cand_rank}, high_idx={hi}, low_idx={li})")
            continue
        # ---- 規則 3：該段的 swing high 之前必須有合格的上漲腿 ----
        #      2026-12-16 使用者：**第一段豁免**——第一段的上漲前提由 prior_advance（形態前 ≥20%
        #      上漲段）負責，這裡不再因為找不到腿就把候選丟掉。改成「先把候選留下、腿記成 None」，
        #      真正把關移到序列層（_search_best_contraction_sequence）：序列第 2 段起仍必須有腿。
        upleg = None
        if rules.get('upleg'):
            _pc = pullbacks[-1] if pullbacks else None      # 時間上紧邻的前一段收縮（候補層口徑）
            upleg = _find_upleg(df, recent_offset + hi, h_price, upleg_low_positions, upleg_atr, rules,
                                prev_low_pos=(recent_offset + int(_pc['low_idx']) if _pc else None),
                                prev_low_price=(float(_pc['low_price']) if _pc else None))
            if upleg is None and not rules.get('upleg_exempt_first'):
                if stderr_path:
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: pullback no_upleg (high_idx={hi}, high_price={h_price:.2f}, min_gain_pct={float(rules.get('upleg_min_gain_pct', UPLEG_MIN_GAIN_PCT)):.1f}, min_atr_mult={float(rules.get('upleg_min_atr_multiple', UPLEG_MIN_ATR_MULTIPLE)):.2f})")
                continue
            if upleg is None and stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: pullback no_upleg → 允許但只准當序列第 1 段 (high_idx={hi}, high_price={h_price:.2f}, min_gain_pct={float(rules.get('upleg_min_gain_pct', UPLEG_MIN_GAIN_PCT)):.1f}, min_atr_mult={float(rules.get('upleg_min_atr_multiple', UPLEG_MIN_ATR_MULTIPLE)):.2f})")
            # 2026-12-16 使用者：規則 3c（holds_upleg_low，收縮低不得跌破所屬上漲腿低點）**已刪除**。
            #   理由：它想防的事已被 規則 7（0.618 不失守）＋規則 6（低點逐段嚴格遞升）
            #   涵蓋大半，真正不可替代的是形態層的全局地板（pattern_above_prior_advance）。
        # ---- 規則 7（fib618_held）：該段收縮不能把上升腿 0.618 跌破超過 N 根 ----
        fib_chk = None
        if rules.get('fib618_held'):
            fib_chk = _upleg_fib618_check(recent, hi, li, upleg, rules)
            if fib_chk is not None and not fib_chk['held']:
                if stderr_path:
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: pullback fib618_broken (level={fib_chk['level']:.2f}, {fib_chk['mode']}_below={fib_chk['days_below']}>{fib_chk['max_days_below']}, streak={fib_chk['streak_below']}, total={fib_chk['total_below']}, high_idx={hi}, low_idx={li})")
                continue
        span = recent.iloc[hi:li + 1]
        pullbacks.append({
            'high_idx': hi,
            'low_idx': li,
            'high_price': h_price,
            'low_price': l_price,
            'drawdown': dd,
            'date': recent.iloc[li]['Date'],
            # port 新增（規則 3）：該段之前的上漲腿；None = 該規則關掉、未計算
            'upleg': upleg,
            # port 新增：該段區間內實際的高低極值（僅供画框/核對，深度仍用 swing high→low）
            'seg_high': float(span['High'].astype(float).max()),
            'seg_low': float(span['Low'].astype(float).min()),
            'seg_bars': int(li - hi + 1),
            # port 新增（規則 7）：該段 0.618 失守檢查；None = 規則關掉或無上腿
            'fib618_check': fib_chk,
        })

    if rules.get('disjoint'):
        pullbacks = _group_pullbacks_by_swing_high(pullbacks)

    # ---- 2026-12-18 使用者：用纏論的筆找「上漲段／收縮段」（波浪線比 swing 口徑乾淨）----
    #  規則 chan_seg 開著時，把「向下的筆」也轉成同 schema 的候選一起進序列搜尋：
    #    · 收縮段 = 向下的筆（深度＝筆起點價→終點價，就是圖上那條藍線的兩端）
    #    · 逐段上腿 = 該筆之前那一筆（向上）
    #    · 大級別上漲段 = 形態起點之前最近的向上「線段」（存進 detail.chan_seg.advance）
    #  與既有 swing 候選重疊（同一轉折，索引差 <= chan_dedup_bars）時只留一條並標 src='both'，
    #  所以 chan_seg 打開只會「補」候選、不會把原本能上的形態弄掉（序列仍要過同一套規則）。
    chan_view = None
    chan_added = 0
    pullbacks_swing = None
    if rules.get('chan_seg'):
        try:
            from core import vcp_chan as _vc
            chan_view = _vc.build(df, rules)
            if chan_view:
                # 先留一份「純 swing」候選：chan 只負責補，不能把原本能上榜的形態擠掉
                pullbacks_swing = [dict(p) for p in pullbacks]
                tol = int(rules.get('chan_dedup_bars', 2))
                extra = _vc.pullback_candidates(chan_view, df, rules, recent_offset,
                                                len(recent), dd_floors, max_dd)
                for e in extra:
                    dup = None
                    for p in pullbacks:
                        if (abs(int(p['high_idx']) - int(e['high_idx'])) <= tol
                                and abs(int(p['low_idx']) - int(e['low_idx'])) <= tol):
                            dup = p
                            break
                    if dup is not None:
                        dup['src'] = 'both'
                        dup.setdefault('chan_vol', e.get('chan_vol'))
                        dup.setdefault('chan_vol_ratio_upleg', e.get('chan_vol_ratio_upleg'))
                        continue
                    pullbacks.append(e)
                    chan_added += 1
                pullbacks.sort(key=lambda p: int(p['low_idx']))
        except Exception:
            chan_view = None
            pullbacks_swing = None

    # ---- 2026-12-19 使用者：收縮段幾何改用「筆鏈合併」的整段回調 ----
    #  問題：筆是纏論最小轉折單位，一次回調常拆成 2–3 條筆；拿單一筆當收縮段，
    #        畫出來只有 5–8 根（＝一個小方框），跟肉眼看到的「從 58 一路跌到 52」不是同一件事。
    #  做法：把「反彈未收復前段跌幅 chan_rebound_max」的相鄰向下筆併成一段（纏論線段的思路），
    #        判定與畫圖共用同一份幾何，不再出現「框和實際回撤對不上」。
    #  保底：合併後湊不到 MIN_PULLBACKS 段（或都太淺）就整批退回 swing 候選，命中不會整體消失。
    chan_primary = False
    # 2026-12-19：把「實際用了哪種幾何 / 纏論合併為何沒用上」帶進結果，
    #   前端與報表可直接看到（線上跑出來仍是短 swing 段時，一眼就知道是
    #   config 沒生效（geometry=swing）還是合併段數不足（chan_legs:N））。
    chan_note = ''
    if (rules.get('contraction_geometry') or '').strip() == 'chan_merged' and chan_view:
        try:
            from core import vcp_chan as _vc3
            _mg = _vc3.merged_pullbacks(chan_view, df, rules, recent_offset, len(recent),
                                        dd_floors, max_dd)
        except Exception as _e:
            _mg = []
            chan_note = f'chan_exc:{type(_e).__name__}'
        if len(_mg) >= MIN_PULLBACKS:
            # 上腿／0.618 一律用 vcp 自己的 _find_upleg / _upleg_fib618_check 重算：
            #   merged_pullbacks 只給幾何，規則口徑（pct 或 ×ATR 任一成立）跟 swing 段必須同一套，
            #   否則合併段會因為「純 pct 不到 15%」被序列層整條擋掉（MAIN 實測）。
            if rules.get('upleg') and upleg_atr is not None:
                _prev = None
                for _p in _mg:
                    _p['upleg'] = _find_upleg(
                        df, recent_offset + int(_p['high_idx']), float(_p['high_price']),
                        upleg_low_positions, upleg_atr, rules,
                        prev_low_pos=(recent_offset + int(_prev['low_idx'])) if _prev else None,
                        prev_low_price=(float(_prev['low_price']) if _prev else None))
                    if rules.get('fib618_held'):
                        _p['fib618_check'] = _upleg_fib618_check(
                            recent, int(_p['high_idx']), int(_p['low_idx']), _p['upleg'], rules)
                    _prev = _p
            pullbacks = _mg
            chan_primary = True
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: geometry=chan_merged legs={len(_mg)}")
        elif not chan_note:
            chan_note = f'chan_legs:{len(_mg)}'

    if len(pullbacks) < MIN_PULLBACKS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pullbacks={len(pullbacks)} < MIN_PULLBACKS={MIN_PULLBACKS}")
        return None

    best = _search_best_contraction_sequence(pullbacks, len(recent), rules, symbol, stderr_path)
    alt = None
    if pullbacks_swing:
        alt = _search_best_contraction_sequence(pullbacks_swing, len(recent), rules, symbol,
                                                stderr_path)
    if best is None:
        best = alt
    if best is None:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: no valid contraction sequence found")
        return None
    _alt = alt if (alt is not None and alt is not best and alt != best) else None

    # ---- 規則 4（require_strict_decreasing）：整條序列的深度必須 d1 > d2 > d3 > d4
    #      （1 位小數顯示口徑也遞減）。
    #  2026-12-18（纏論口徑）：序列搜尋本身不看深度（check_depth=False），加入纏論候選後
    #      可能選到一條更長、但不遞減的序列，舊寫法會把整筆命中判死（實測 197 檔掉了 7 筆）。
    #      現在同時算「併入筆候選」與「純 swing」兩條序列，按下面的順序取第一條合格者：
    #        ① 純 swing（＝開啟纏論前的原結果，保證不倒退）
    #        ② 併入筆候選（只有 ① 不存在／不遞減時才用，也就是「纏論幫到原本找不到的形態」）
    #      這樣 chan_seg 只會**多出**命中，不會把已經上榜的形態擠掉。
    def _seq_ok(seq) -> bool:
        if not rules.get('strict_decreasing'):
            return True
        for i in range(1, len(seq)):
            ok_i, why_i = _contraction_depth_pair_ok(seq[i - 1], seq[i], rules, symbol, stderr_path)
            if not ok_i:
                if stderr_path:
                    seq_pcts = [round(x['drawdown'] * 100.0, 1) for x in seq]
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: sequence not strictly decreasing (reason={why_i}, depths={seq_pcts})")
                return False
        return True

    ordered = [seq for seq in ((best, _alt) if chan_primary else (_alt, best)) if seq]
    legit = [seq for seq in ordered if _seq_ok(seq)]
    if not legit:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: no strictly decreasing sequence -> drop")
        return None
    _geom_used = 'chan_merged' if (chan_primary and legit[0] is best) else 'swing'
    best = legit[0]

    # ---- 2026-12-19 使用者（AAPL 實測）：最後一段收縮之後，價格不得再出現「比它更深」的回撤 ----
    #   AAPL 選了 10-23→11-03（7.51%）＋ 11-13→11-20（5.62%）兩段遞減，
    #   但 11-27→12-16 又跌了 10.10%（比第二段深），也就是**收縮根本還沒完成**，
    #   那兩段只是半山腰的兩次回檔。規則：末段之後的最大回撤 >= 末段深度 → 形態不成立。
    if rules.get('last_pullback_holds', True):
        _le = recent_offset + int(best[-1]['low_idx'])
        if _le < len(df) - 1:
            _after = df.iloc[_le + 1:]
            if len(_after):
                _hi = _after['High'].astype(float).cummax().to_numpy()
                _lo = _after['Low'].astype(float).to_numpy()
                _mdd = float(np.max((_hi - _lo) / _hi))
                _last_dd = float(best[-1]['drawdown'])
                if _mdd >= _last_dd - 1e-9:
                    if stderr_path:
                        append_log(stderr_path,
                                   f"DEBUG_VCP {symbol}: last pullback {_last_dd * 100:.2f}% "
                                   f"but later drawdown {_mdd * 100:.2f}% -> contraction not finished")
                    return None

    # ---- 2026-12-18：纏論口徑的序列統計（量能逐段收縮＋大級別上漲段）----
    #  只做「標記＋有限加分」，不改任何硬門檻：序列本身已經過同一套結構規則，
    #  這裡補的是 swing 口徑看不到的兩件事——每段收縮的量 vs 前一段量、形态前的段級上漲段。
    chan_seg_info = None
    if chan_view:
        try:
            from core import vcp_chan as _vc
            st = _vc.seq_stats(best)
            # 形態起點（第一段收縮的 swing high，df 絕對位置）之前最近的向上線段
            _anchor = recent_offset + int(best[0]['high_idx'])
            adv = _vc.advance_segment(chan_view, _anchor)
            # 畫圖往回多看一段（預設 250 根），讓波浪線鋪滿整張圖；找形態仍然只用 80 根窗口
            _draw_from = max(0, _anchor - int(rules.get('chan_draw_bars', 250)))
            _pm = _vc.bi_path_marks(chan_view, _draw_from)
            _path = (_pm[0].get('pts') if _pm else [])
            _sm = (_vc.seg_path_marks(chan_view, _draw_from)
                   if rules.get('chan_draw_segs', True) else [])
            _spath = (_sm[0].get('pts') if _sm else [])
            chan_seg_info = {
                'enabled': True,
                'n_bi': int(chan_view.get('n_bi') or 0),
                'n_seg': int(chan_view.get('n_seg') or 0),
                'candidates_added': int(chan_added),
                'seq_src': [p.get('src', 'swing') for p in best],
                'seq_from_chan': sum(1 for p in best if p.get('src') in ('chan', 'both')),
                'vols_m': [round(v / 1_000_000, 2) if v else None for v in st['vols']],
                'vol_ratios': st['vol_ratios'],
                'vol_shrink_all': bool(st['vol_shrink_all']),
                'vol_shrink_n': int(st['vol_shrink_n']),
                'vol_shrink_of': int(st['vol_shrink_of']),
                'last_vs_upleg': st['last_vs_upleg'],
                'advance': adv,
                'advance_pct': (adv or {}).get('gain_pct'),
                'path': _path,
                'spath': _spath,
                'min_bi_len': int((chan_view.get('params') or {}).get('min_bi_len', 4)),
            }
        except Exception:
            chan_seg_info = None


    #      形態起點 = 第一段收縮之前那條上腿的低點（規則 3 已算好，用的是全 frame 位置）；
    #      規則 3 關掉時退回第一段收縮的 swing high。終點 = 最後一根 K。----
    first_upleg = best[0].get('upleg')
    pat_anchor = str(rules.get('pattern_start_anchor', PATTERN_START_ANCHOR))
    if first_upleg and pat_anchor != 'first_high':
        pattern_start_pos = int(first_upleg['low_pos'])          # 預設：上腿低點（使用者口徑）
    else:
        pattern_start_pos = recent_offset + int(best[0]['high_idx'])   # 放寬：第一段收縮的 swing high
    pattern_bars = int(len(df) - pattern_start_pos)
    pattern_start_date = _date_at(df, pattern_start_pos)
    if rules.get('pattern_age'):
        pmin = int(rules.get('pattern_min_bars', PATTERN_MIN_BARS))
        pmax = int(rules.get('pattern_max_bars', PATTERN_MAX_BARS))
        if pattern_bars < pmin or pattern_bars > pmax:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: pattern age {pattern_bars} bars out of [{pmin},{pmax}] (start={pattern_start_date}, anchor={pat_anchor})")
            return None

    # ---- 第三輪②（require_prior_advance）：形態之前必須先有一段 ≥20% 的上漲
    #      （【課】03-patterns.md:30/:44/:260：VCP 步驟 1＝先有 20–25% 的上漲）。----
    prior_advance = None
    if rules.get('prior_advance'):
        anchor = str(rules.get('prior_advance_anchor', PRIOR_ADVANCE_ANCHOR))
        end_pos = pattern_start_pos if anchor != 'first_high' else (recent_offset + int(best[0]['high_idx']))
        prior_advance = _find_prior_advance(df, end_pos, rules,
                                            ref_high=max(float(x['high_price']) for x in best))
        # ---- 規則 3e（pattern_above_prior_advance）：形態裡的最低 Low 不得跌破前期上漲段的低點 ----
        if prior_advance is not None and rules.get('pattern_above_prior_advance'):
            _tol = float(rules.get('pattern_prior_advance_tol_pct', PATTERN_PRIOR_ADVANCE_TOL_PCT)) / 100.0
            _floor = float(prior_advance['low_price']) * (1.0 - _tol)
            _pat_low = float(df['Low'].astype(float).iloc[pattern_start_pos:].min())
            if _pat_low < _floor - 1e-9:
                if stderr_path:
                    append_log(stderr_path, f"DEBUG_VCP {symbol}: pattern below prior advance low (形態最低 {_pat_low:.2f} < 前期上漲段低 {_floor:.2f} @ {prior_advance['low_date']}，容差 {_tol * 100:.1f}%)")
                return None
        if prior_advance is None:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: no prior advance >= {float(rules.get('prior_advance_min_pct', PRIOR_ADVANCE_MIN_PCT)):.1f}% within {int(rules.get('prior_advance_lookback', PRIOR_ADVANCE_LOOKBACK))} bars before {anchor} (end_pos={end_pos})")
            return None

    # 高点收敛检查 - 改為加分項
    high_prices = [float(recent.iloc[p['high_idx']]['High']) for p in best]
    highs_converging = True
    for i in range(1, len(high_prices)):
        if high_prices[i] >= high_prices[i-1]:
            highs_converging = False
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: highs not converging (high_prices={high_prices}) - no bonus")
            break

    # 波动率收缩检查 - 改為加分項
    atr_80 = calculate_atr(df, 80).iloc[-1]
    atr_20 = calculate_atr(df, 20).iloc[-1]
    atr_contracted = False
    if not pd.isna(atr_80) and not pd.isna(atr_20) and atr_20 <= atr_80 * ATR_CONTRACT_RATIO_MAX:
        atr_contracted = True
    else:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: ATR not contracted (atr_20={atr_20:.4f}, atr_80={atr_80:.4f}, ratio={atr_20/atr_80:.2f}) - no bonus")

    latest_seg = df.tail(LAST_TIGHT_WINDOW)
    tight_range_pct = (float(latest_seg['High'].max()) - float(latest_seg['Low'].min())) / latest_close * 100.0
    tight_max_pct = _rgate(rules, 'tight_range_max_pct', TIGHT_RANGE_MAX_PCT)
    if tight_range_pct > tight_max_pct:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: tight_range_pct={tight_range_pct:.2f}% > max={tight_max_pct}%")
        return None

    pivot_seg = df.iloc[-(PIVOT_WINDOW + 1):-1].copy()
    if len(pivot_seg) < PIVOT_WINDOW:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pivot_seg too short ({len(pivot_seg)} < {PIVOT_WINDOW})")
        return None
    pivot = float(pivot_seg['High'].max())
    if pivot <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: pivot <= 0")
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    np_min = _rgate(rules, 'near_pivot_min_pct', NEAR_PIVOT_MIN_PCT)
    np_max = _rgate(rules, 'near_pivot_max_pct', NEAR_PIVOT_MAX_PCT)
    if distance_to_pivot_pct < np_min or distance_to_pivot_pct > np_max:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: distance_to_pivot={distance_to_pivot_pct:.2f}% out of range [{np_min},{np_max}] (pivot={pivot:.2f})")
        return None

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    dry_thr = _rgate(rules, 'volume_dry_threshold', VOLUME_DRY_THRESHOLD)
    brk_thr = _rgate(rules, 'breakout_vol_multiplier', BREAKOUT_VOL_MULTIPLIER)
    volume_dry = avg_vol_10 < avg_vol_50 * dry_thr
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * brk_thr if avg_vol_20 > 0 else False
    near_pivot = np_min <= distance_to_pivot_pct <= np_max

    # 量價位置組合：改為加分項，不再硬性要求
    volume_position_ok = breakout_today or volume_dry or near_pivot
    if not volume_position_ok and stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: volume/position combo fail (breakout_today={breakout_today}, volume_dry={volume_dry}, near_pivot={near_pivot}, vol10={avg_vol_10:.0f}, vol50={avg_vol_50:.0f}) - no bonus")

    # 突破日成交量：不再硬性要求 1.5 倍
    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        # 不再因 vol_ratio < 1.5 而拒絕

    breakout_date = None
    breakout_pos = -1
    if breakout_today:
        breakout_idx = len(df) - 1
        while breakout_idx > 0 and float(df.iloc[breakout_idx - 1]['Close']) > pivot:
            breakout_idx -= 1
        breakout_pos = int(breakout_idx)
        breakout_date = pd.Timestamp(df.iloc[breakout_idx]['Date'])

    contraction_pcts = [round(x['drawdown'] * 100.0, 1) for x in best]
    if contraction_pcts[-1] > contraction_pcts[0]:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last contraction > first ({contraction_pcts})")
        return None

    # ---- 2026-12-16 使用者：「像樣」的收縮＝緊緻＋嵌套＋逐段收斂 ----
    #   實測 2026-12-16 全池 32 筆 VCP，被使用者認定「像樣」的 AWR／MAIN／CUZ 共同特徵：
    #     後段收縮高點只比前段高 2.6–5.3%、低點只高 3.9–6.9%、最後一段深度 5.5–6.3%、首段 ≤10.1%。
    #   被評為「一般」的多數是「階梯式」：第二段整段抬到第一段上方（高 +8~22%、低 +11~27%），
    #   那只是上漲途中的兩次回檔，兩段之間沒有壓縮關係，不是 VCP 的收縮序列。
    nest_hi_pct = nest_lo_pct = None
    if len(best) >= 2:
        _c_prev, _c_last = best[-2], best[-1]
        _ph = float(_c_prev['high_price']) or 1e-9
        _pl = float(_c_prev['low_price']) or 1e-9
        nest_hi_pct = round((float(_c_last['high_price']) / _ph - 1.0) * 100.0, 2)
        nest_lo_pct = round((float(_c_last['low_price']) / _pl - 1.0) * 100.0, 2)
    if rules.get('require_nested_contractions') and nest_hi_pct is not None:
        _max_hi = float(rules.get('nest_max_high_rise_pct', NEST_MAX_HIGH_RISE_PCT))
        _max_lo = float(rules.get('nest_max_low_rise_pct', NEST_MAX_LOW_RISE_PCT))
        if nest_hi_pct > _max_hi or nest_lo_pct > _max_lo:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: 收縮階梯式 nest_hi={nest_hi_pct:.1f}% nest_lo={nest_lo_pct:.1f}% "
                                        f"(上限 {_max_hi:.1f}/{_max_lo:.1f}) → 不算嵌套收縮")
            return None

    last_low = best[-1]
    last_low_global = len(df) - len(recent) + last_low['low_idx']
    if last_low_global < 20:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low_global < 20 ({last_low_global})")
        return None

    # ---- 規則 5（require_final_base）：最後一段收縮低點之後必須出現窄幅盤整區
    #      （收縮 → 盤整 → 突破的順序）。找不到 → 整筆不進榜；找到則畫 rect(role="base")。----
    final_base = _find_final_base(df, last_low_global, rules)
    if rules.get('final_base') and final_base is None:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: no final base after last contraction (after_pos={last_low_global}, max_pct={float(rules.get('final_base_max_pct', FINAL_BASE_MAX_PCT)):.1f}, min_bars={int(rules.get('final_base_min_bars', FINAL_BASE_MIN_BARS))}, max_bars={int(rules.get('final_base_max_bars', FINAL_BASE_MAX_BARS))})")
        return None
    if stderr_path and final_base is not None:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: final_base {final_base['start_date']}→{final_base['end_date']} bars={final_base['bars']} height={final_base['height_pct']}%")
    last_low_avg_dv = trailing_avg_dollar_volume(df, last_low_global, days=20)
    # 最後低點流動性：改為可配置閾值，預設降為 1000 萬
    last_low_min_dv = LAST_LOW_MIN_DOLLAR_VOLUME
    if last_low_avg_dv is None or last_low_avg_dv < last_low_min_dv:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: last_low avg dollar vol < {last_low_min_dv/1e6:.0f}M ({last_low_avg_dv}) - no bonus")
        # 不再硬性拒絕，改為記錄

    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_VCP {symbol}: days_since_breakout={days_since_breakout} > 5")
            return None

    # ---- 第三輪⑤（require_breakout_volume_on_breakout）：只有 stage=剛突破 的候選才要求
    #      突破日放量 >= breakout_vol_multiplier(=1.3) × 突破日前 20 根均量；
    #      仍在整理中的候選不適用（會誤殺）。【課】03-patterns.md:46-52/:71-82。----
    breakout_vol_ratio = None
    if breakout_pos >= 0:
        b_left = max(0, breakout_pos - 20)
        b_avg = float(vol.iloc[b_left:breakout_pos].mean()) if breakout_pos > b_left else 0.0
        if b_avg > 0:
            breakout_vol_ratio = round(float(vol.iloc[breakout_pos]) / b_avg, 3)
    if (stage == '剛突破' and rules.get('require_breakout_volume_on_breakout')
            and breakout_vol_ratio is not None
            and breakout_vol_ratio < _rgate(rules, 'breakout_vol_multiplier', BREAKOUT_VOL_MULTIPLIER)):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: breakout vol ratio {breakout_vol_ratio} < "
                                    f"{_rgate(rules, 'breakout_vol_multiplier', BREAKOUT_VOL_MULTIPLIER)} -> drop")
        return None

    # ---- 第三輪③（contraction_depth_pct_bands）：d1 10–25 / d2 5–12 / d3 3–8 深度帶，
    #      軟性：超出只扣分（depth_band_penalty/段）並記錄，不剔除。----
    depth_band_ok, depth_band_detail, depth_band_miss = _depth_band_check(contraction_pcts, rules)
    if stderr_path and depth_band_miss:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: depth band misses={depth_band_detail} -6/段")

    # ---- 2026-12-16：收縮品質等級（A＝像樣、B＝可接受、C＝一般）----
    #   A：首段 ≤12%、末段 ≤7%、後段高點 ≤前段高+6%、後段低點 ≤前段低+8%（＝真壓縮）
    #   B：首段 ≤15%、末段 ≤10%，其餘同上不過關也給 B（結構仍在，只是不夠緊）
    contr_grade = 'C'
    pattern_height_pct = None
    ma_stack_ok = None
    above_trend_ma = None
    if nest_hi_pct is not None:
        _last_pct = contraction_pcts[-1]
        _first_pct = contraction_pcts[0]
        # 整段收縮區高度＝樞紐點到首段低點（VCP 的「底」有多深）；A 級要求 ≤18%
        pattern_height_pct = round((pivot - float(best[0]['low_price'])) / float(best[0]['low_price']) * 100.0, 2)
        # 均線多頭排列：SMA50 在 SMA150 之上（INVH 這種中期均線還沒翻正的，收縮再緊也只是 B）
        ma_stack_ok = bool(sma50 > sma150)
        # 現價是否站在趋势線之上（2026-12-16：UGI 現價比 SMA150 低 11%，是跌破後的低位整理）
        above_trend_ma = bool(latest_close > sma150)
        _a = (_last_pct <= float(rules.get('grade_a_last_depth_pct', GRADE_A_LAST_DEPTH_PCT))
              and _first_pct <= float(rules.get('grade_a_first_depth_pct', GRADE_A_FIRST_DEPTH_PCT))
              and pattern_height_pct <= float(rules.get('grade_a_max_pattern_height_pct', GRADE_A_MAX_PATTERN_HEIGHT_PCT))
              and (ma_stack_ok or not rules.get('grade_a_require_ma_stack', GRADE_A_REQUIRE_MA_STACK))
              and above_trend_ma
              and nest_hi_pct <= float(rules.get('grade_a_nest_high_pct', NEST_MAX_HIGH_RISE_PCT))
              and nest_lo_pct <= float(rules.get('grade_a_nest_low_pct', NEST_MAX_LOW_RISE_PCT)))
        _b = (_last_pct <= float(rules.get('grade_b_last_depth_pct', GRADE_B_LAST_DEPTH_PCT))
              and _first_pct <= float(rules.get('grade_b_first_depth_pct', GRADE_B_FIRST_DEPTH_PCT))
              and (above_trend_ma or not rules.get('grade_b_require_above_trend_ma', GRADE_B_REQUIRE_ABOVE_TREND_MA)))
        contr_grade = 'A' if _a else ('B' if _b else 'C')
    if stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: 收縮等級 {contr_grade} nest_hi={nest_hi_pct} nest_lo={nest_lo_pct} "
                                f"pat_h={pattern_height_pct} ma_stack={ma_stack_ok} above_ma150={above_trend_ma} depths={contraction_pcts}")
    # 2026-12-16 使用者：可選的硬閘——只要 A 級（像樣收縮）才進榜，其餘直接丟掉。
    #   預設關（false）；設 require_grade_a: true 或 HERMES_VCP_REQUIRE_GRADE_A=1 才生效。
    if str(rules.get('require_grade_a', REQUIRE_GRADE_A)).lower() in ("true", "1", "yes") and contr_grade != 'A':
        if stderr_path:
            append_log(stderr_path, f"DEBUG_VCP {symbol}: 只收 A 級 → 本筆為 {contr_grade}，丟棄")
        return None

    # ---- 第三輪④（pocket_pivot）：口袋樞紐點＝加分＋標籤，不做硬門檻。----
    pp = _pocket_pivot_check(df, pivot, rules) if rules.get('pocket_pivot') else None
    pocket_pivot = bool(pp['pocket_pivot']) if pp else False

    score = VCP_BASE_SCORE
    score += VCP_PER_CONTRACTION * len(best)
    score += max(0.0, 20.0 - abs(distance_to_pivot_pct) * VCP_DISTANCE_WEIGHT)
    score += max(0.0, 10.0 - tight_range_pct * VCP_TIGHT_RANGE_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * VCP_TREND_STRENGTH_WEIGHT)
    score += sma50_bonus
    # 新增加分項（配合 config.yaml）
    if trend_structure_ok:
        score += 10.0  # trend_structure_bonus
    if atr_contracted:
        score += 8.0   # atr_contraction_bonus
    if highs_converging:
        score += 8.0   # highs_convergence_bonus
    if volume_dry:
        score += VCP_VOLUME_DRY_BONUS
    if volume_position_ok:
        score += VCP_VOLUME_DRY_BONUS  # 量價位置組合加分
    if breakout_today and breakout_vol:
        score += VCP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += VCP_BREAKOUT_TODAY_BONUS
    if contraction_pcts[-1] <= contraction_pcts[0] * 0.60:
        score += VCP_STRONG_CONTRACTION_BONUS
    if pocket_pivot:
        score += float(rules.get('pp_bonus', PP_BONUS))          # 口袋樞紐點加分
    if depth_band_miss:
        score += float(rules.get('depth_band_penalty', DEPTH_BAND_PENALTY)) * depth_band_miss
    # 收縮品質：A 級（緊緻＋嵌套＋收斂）加權，C 級（一般）扣分，讓像樣的排前面
    score += {'A': float(rules.get('grade_a_bonus', 8.0)),
              'B': 0.0,
              'C': float(rules.get('grade_c_penalty', -8.0))}.get(contr_grade, 0.0)

    # ---- 2026-12-18：纏論口徑加分（只加分、不擋）----
    #  量能逐段收縮（筆的量 vs 前一段）＝VCP 教科書的核心，swing 口徑看不到；
    #  再加一條「序列有兩段以上來自纏論筆」的輕加分，讓乾淨結構排前面。
    if chan_seg_info:
        if chan_seg_info.get('vol_shrink_all'):
            score += float(rules.get('chan_vol_bonus', 4.0))
        elif int(chan_seg_info.get('seq_from_chan') or 0) >= 2:
            score += float(rules.get('chan_seq_bonus', 2.0))

    # pivot 距離三档標記（【課】trading_checklist.md:30-32：<2%/<3%/<5%）
    tiers = [float(t) for t in (rules.get('pivot_tiers_pct') or PIVOT_TIERS_PCT)]
    pivot_tier = ''
    for i, t in enumerate(sorted(tiers)):
        if distance_to_pivot_pct <= t:
            pivot_tier = f"<= {t:g}%"
            break
    else:
        pivot_tier = f"> {max(tiers):g}%" if tiers else ''
    stage_label = f"{stage}＋口袋樞紐" if pocket_pivot else stage

    if stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: PASS stage={stage} score={score:.1f} contractions={len(best)} pivot={pivot:.2f} dist={distance_to_pivot_pct:.2f}% tight={tight_range_pct:.2f}% vol_dry={volume_dry}")

    # ---- port 新增：日期維度（内部 idx 全在原代碼裡，只是沒輸出）----
    #      seg_high/seg_low/seg_bars 是本 port 再補的「該段自己的極值」，画框與核對用。
    contractions_dated = [{
        'start_date': _date_at(recent, p['high_idx']),
        # 2026-12-19：合併段起點可能早於 recent 窗口（high_idx 被夾到 0）。
        #   start_date 保持「窗口內索引」的原語意（形態年齡等規則照舊用），
        #   start_date_real 給畫圖／label 用＝圖上線真正應該從哪一天開始。
        'start_date_real': (p.get('start_date_real') or _date_at(recent, p['high_idx'])),
        'end_date': _date_at(recent, p['low_idx']),
        'high_price': round(float(p['high_price']), 4),
        'low_price': round(float(p['low_price']), 4),
        'depth_pct': round(float(p['drawdown']) * 100.0, 2),
        # 第四輪：該段在序列中的序號套用的回撤下限（%）；= _min_dd_floors(rules)[i]
        'min_dd_floor_pct': round(float(dd_floors[min(i, len(dd_floors) - 1)]) * 100.0, 2),
        'seg_high': round(float(p['seg_high']), 4),
        'seg_low': round(float(p['seg_low']), 4),
        'seg_bars': int(p['seg_bars']),
        # 規則 3：該段之前的上漲腿（swing low → 該段 swing high）；None = 規則關掉未計算
        'upleg': (dict(p['upleg']) if p.get('upleg') else None),
        # 規則 7：該段的 0.618 失守檢查結果（None = 規則關掉未計算）
        'fib618': (dict(p['fib618_check']) if p.get('fib618_check') else None),
        # 規則 6：該段低點相對前段低點的抬升 %（第一段為 None）
        'low_rise_pct': (None if i == 0 else round((float(p['low_price']) / float(best[i - 1]['low_price']) - 1.0) * 100.0, 2)),
        # 規則 8：該段 swing high 相對前段 swing high 的抬升%
        'high_rise_pct': (None if i == 0 else round((float(p['high_price']) / float(best[i - 1]['high_price']) - 1.0) * 100.0, 2)),
    } for i, p in enumerate(best)]
    pivot_pos = _argmax_pos(pivot_seg['High'])          # pivot_seg 保留 df 的位置索引
    pivot_date = _date_at(df, pivot_pos)
    tight_low = float(latest_seg['Low'].min())
    tight_high = float(latest_seg['High'].max())
    tight_start_date = _dstr(latest_seg['Date'].iloc[0]) if 'Date' in latest_seg.columns else _date_at(df, len(df) - len(latest_seg))
    tight_end_date = _dstr(latest_seg['Date'].iloc[-1]) if 'Date' in latest_seg.columns else _date_at(df, len(df) - 1)

    return {
        'symbol': symbol,
        'stage': stage,
        'stage_label': stage_label,
        'pattern': 'VCP',
        # ---- 2026-12-19：收縮段幾何實際來源（chan_merged＝纏論筆鏈合併、swing＝原始擺動段）----
        'geometry': _geom_used,
        'geometry_note': chan_note,
        'feature_label': (f"{len(contraction_pcts)}次收縮"
                          + ("＋口袋樞紐" if pocket_pivot else "")),
        'contractions': contraction_pcts,
        'contraction_count': len(contraction_pcts),
        # ---- 2026-12-16：「像樣」與「一般」的分級（A＝緊緻嵌套、B＝可接受、C＝一般）----
        'contraction_grade': contr_grade,
        'contraction_grade_label': {'A': 'A 像樣收縮', 'B': 'B 可接受', 'C': 'C 一般'}.get(contr_grade, contr_grade),
        'nest_high_rise_pct': nest_hi_pct,
        'nest_low_rise_pct': nest_lo_pct,
        'nest_high_max_pct': float(rules.get('nest_max_high_rise_pct', NEST_MAX_HIGH_RISE_PCT)),
        'nest_low_max_pct': float(rules.get('nest_max_low_rise_pct', NEST_MAX_LOW_RISE_PCT)),
        'pattern_height_pct': pattern_height_pct,
        'pattern_height_max_pct': float(rules.get('grade_a_max_pattern_height_pct', GRADE_A_MAX_PATTERN_HEIGHT_PCT)),
        'ma_stack_ok': ma_stack_ok,
        'above_trend_ma': above_trend_ma,
        'above_trend_ma_pct': (round((latest_close / sma150 - 1.0) * 100.0, 2) if sma150 else None),
        'pivot': round(pivot, 2),
        'price': round(latest_close, 2),
        'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
        'tight_range_pct_10d': round(tight_range_pct, 2),
        'volume_feature': '量縮乾淨' if volume_dry else ('突破放量' if breakout_today and breakout_vol else '一般'),
        'last_pullback_date': pd.Timestamp(last_low['date']).strftime('%Y-%m-%d'),
        'breakout_date': breakout_date.strftime('%Y-%m-%d') if breakout_date is not None else '',
        'avg_20d_dollar_volume_m': round(avg_dollar_vol_20 / 1_000_000, 1),
        'score': round(score, 1),
        '_sort_score': score,
        '_sort_breakout_date': breakout_date.isoformat() if breakout_date is not None else '',
        '_sort_pullback_date': pd.Timestamp(last_low['date']).isoformat(),
        # ---- 擴充欄（CONTRACT §4 / ANALYSIS §C 要求補的日期維度）----
        'contractions_dated': contractions_dated,
        'first_high_date': contractions_dated[0]['start_date'] if contractions_dated else None,
        'pivot_date': pivot_date,
        'pivot_price_raw': pivot,
        'tight_range_start_date': tight_start_date,
        'tight_range_end_date': tight_end_date,
        'tight_range_low': round(tight_low, 4),
        'tight_range_high': round(tight_high, 4),
        'as_of_date': _date_at(df, len(df) - 1),
        'last_contraction_low': contractions_dated[-1]['low_price'] if contractions_dated else None,
        # ---- 本 port 新增（規則 5）：收縮之後的盤整區（找不到時全部為 None）----
        'final_base': final_base,
        'final_base_start_date': final_base['start_date'] if final_base else None,
        'final_base_end_date': final_base['end_date'] if final_base else None,
        'final_base_bars': final_base['bars'] if final_base else None,
        'final_base_low': final_base['low'] if final_base else None,
        'final_base_high': final_base['high'] if final_base else None,
        'final_base_height_pct': final_base['height_pct'] if final_base else None,
        # ---- 第三輪①：形態年齡（起點＝第一段收縮的上腿低點；規則 3 關掉時退回該段 swing high）----
        'pattern_start_date': pattern_start_date,
        'pattern_start_pos': int(pattern_start_pos),
        'pattern_bars': int(pattern_bars),
        'pattern_weeks': round(pattern_bars / 5.0, 1),
        # ---- 第三輪②：形態之前的上漲段（None = 規則關掉未計算）----
        'prior_advance': prior_advance,
        'prior_advance_pct': prior_advance['gain_pct'] if prior_advance else None,
        'prior_advance_low_date': prior_advance['low_date'] if prior_advance else None,
        'prior_advance_high_date': prior_advance['high_date'] if prior_advance else None,
        # ---- 第三輪③：分段深度帶（軟性）----
        'depth_band_ok': bool(depth_band_ok),
        'depth_band_miss': int(depth_band_miss),
        'depth_band_detail': depth_band_detail,
        # ---- 第三輪④：口袋樞紐點（加分＋標籤，不是硬門檻）----
        'pocket_pivot': pocket_pivot,
        'pocket_pivot_detail': pp,
        # ---- 2026-12-18：纏論口徑（筆＝收縮段、段＝形態前上漲段）----
        'chan_seg': chan_seg_info,
        # ---- 第三輪⑤＋P3：剛突破的量比、距 pivot 的三档標記 ----
        'breakout_vol_ratio': breakout_vol_ratio,
        'pivot_tier': pivot_tier,
        # ---- 本 port 新增：這筆命中套用的收縮段結構規則（核對/除錯用）----
        'structure_rules': {
            'require_disjoint_contractions': bool(rules.get('disjoint')),
            'require_decreasing_contractions': bool(rules.get('decreasing_margin')),
            'contraction_decrease_factor': float(rules.get('decrease_factor', 1.0)),
            'contraction_min_decrease_pp': float(rules.get('min_decrease_pp', 0.0)),
            'require_upleg_before_contraction': bool(rules.get('upleg')),
            'upleg_min_gain_pct': float(rules.get('upleg_min_gain_pct', UPLEG_MIN_GAIN_PCT)),
            'upleg_min_atr_multiple': float(rules.get('upleg_min_atr_multiple', UPLEG_MIN_ATR_MULTIPLE)),
            'upleg_min_bars': int(rules.get('upleg_min_bars', UPLEG_MIN_BARS)),
            'upleg_lookback': int(rules.get('upleg_lookback', UPLEG_LOOKBACK)),
            'upleg_require_leg_peak': bool(rules.get('upleg_require_leg_peak', UPLEG_REQUIRE_LEG_PEAK)),
            'upleg_peak_max_above_pct': float(rules.get('upleg_peak_max_above_pct', UPLEG_PEAK_MAX_ABOVE_PCT)),
            # ---- 第五輪（2026-12-02）----
            'require_rising_contraction_lows': bool(rules.get('rising_lows')),
            # 2026-12-16：收縮必須嵌套（階梯式上移不算 VCP）＋品質分級
            'require_nested_contractions': bool(rules.get('require_nested_contractions')),
            'nest_max_high_rise_pct': float(rules.get('nest_max_high_rise_pct', NEST_MAX_HIGH_RISE_PCT)),
            'nest_max_low_rise_pct': float(rules.get('nest_max_low_rise_pct', NEST_MAX_LOW_RISE_PCT)),
            'contraction_grade': contr_grade,
            'require_upleg_fib618_held': bool(rules.get('fib618_held')),
            'upleg_fib618_level': float(rules.get('fib618_level', UPLEG_FIB618_LEVEL)),
            'upleg_fib618_max_days_below': int(rules.get('fib618_max_days_below', UPLEG_FIB618_MAX_DAYS_BELOW)),
            'upleg_fib618_below_mode': str(rules.get('fib618_below_mode', UPLEG_FIB618_BELOW_MODE)),
            # ---- 第六輪（2026-12-02 回饋）----
            'require_upleg_from_prev_contraction': bool(rules.get('upleg_from_prev')),
            'require_low_floor': bool(rules.get('low_floor')),
            'require_strict_decreasing': bool(rules.get('strict_decreasing')),
            'require_final_base': bool(rules.get('final_base')),
            'final_base_max_pct': float(rules.get('final_base_max_pct', FINAL_BASE_MAX_PCT)),
            'final_base_min_bars': int(rules.get('final_base_min_bars', FINAL_BASE_MIN_BARS)),
            'final_base_max_bars': int(rules.get('final_base_max_bars', FINAL_BASE_MAX_BARS)),
            # ---- 第三輪（JLAW 03-patterns 數字落地）----
            'require_pattern_age': bool(rules.get('pattern_age')),
            'pattern_min_bars': int(rules.get('pattern_min_bars', PATTERN_MIN_BARS)),
            'pattern_max_bars': int(rules.get('pattern_max_bars', PATTERN_MAX_BARS)),
            'require_prior_advance': bool(rules.get('prior_advance')),
            'require_upleg_from_second': bool(rules.get('upleg')),   # 2026-12-16：第 1 段豁免、第 2 段起必備
            'upleg_prefer_nearest': bool(rules.get('upleg_nearest')),
            'prior_advance_fresh_bars': int(rules.get('prior_advance_fresh_bars', PRIOR_ADVANCE_FRESH_BARS)),
            'prior_advance_max_above_pct': float(rules.get('prior_advance_max_above_pct', PRIOR_ADVANCE_MAX_ABOVE_PCT)),
            'prior_advance_nearest': bool(rules.get('prior_advance_nearest')),
            'require_pattern_above_prior_advance': bool(rules.get('pattern_above_prior_advance')),
            'pattern_prior_advance_tol_pct': float(rules.get('pattern_prior_advance_tol_pct', PATTERN_PRIOR_ADVANCE_TOL_PCT)),
            'prior_advance_min_pct': float(rules.get('prior_advance_min_pct', PRIOR_ADVANCE_MIN_PCT)),
            'prior_advance_lookback': int(rules.get('prior_advance_lookback', PRIOR_ADVANCE_LOOKBACK)),
            'prior_advance_anchor': str(rules.get('prior_advance_anchor', PRIOR_ADVANCE_ANCHOR)),
            'contraction_depth_pct_bands': list(rules.get('depth_bands') or []),
            'depth_band_penalty': float(rules.get('depth_band_penalty', DEPTH_BAND_PENALTY)),
            'pocket_pivot': bool(rules.get('pocket_pivot')),
            'pp_vol_window': int(rules.get('pp_vol_window', PP_VOL_WINDOW)),
            'pp_min_pivot_age_bars': int(rules.get('pp_min_pivot_age_bars', PP_MIN_PIVOT_AGE_BARS)),
            'pp_max_above_pivot_pct': float(rules.get('pp_max_above_pivot_pct', PP_MAX_ABOVE_PIVOT_PCT)),
            'pp_bonus': float(rules.get('pp_bonus', PP_BONUS)),
            'min_drawdown': _rgate(rules, 'min_drawdown', MIN_DRAWDOWN),
            # ---- 第四輪：回撤下限依段序分級（原始設定＋解析後實際套用的下限）----
            'min_drawdown_by_index': [None if v is None else float(v)
                                      for v in (rules.get('min_drawdown_by_index')
                                               if rules.get('min_drawdown_by_index') is not None
                                               else MIN_DRAWDOWN_BY_INDEX)],
            'min_drawdown_floors': [round(f, 6) for f in dd_floors],
            'max_drawdown': _rgate(rules, 'max_drawdown', MAX_DRAWDOWN),
            'low_price_tolerance': _rgate(rules, 'low_price_tolerance', LOW_PRICE_TOLERANCE),
            'tight_range_max_pct': _rgate(rules, 'tight_range_max_pct', TIGHT_RANGE_MAX_PCT),
            'near_pivot_min_pct': _rgate(rules, 'near_pivot_min_pct', NEAR_PIVOT_MIN_PCT),
            'near_pivot_max_pct': _rgate(rules, 'near_pivot_max_pct', NEAR_PIVOT_MAX_PCT),
            'min_price_to_year_high_pct': _rgate(rules, 'min_price_to_year_high_pct', MIN_PRICE_TO_YEAR_HIGH_PCT),
            'volume_dry_threshold': _rgate(rules, 'volume_dry_threshold', VOLUME_DRY_THRESHOLD),
            'breakout_vol_multiplier': _rgate(rules, 'breakout_vol_multiplier', BREAKOUT_VOL_MULTIPLIER),
            'require_breakout_volume_on_breakout': bool(rules.get('require_breakout_volume_on_breakout')),
        },
    }


def detect_vcp(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """VCP 對外入口。2026-12-19 起分兩軌跑，保證「命中只增不減」：

    ① 先用 `contraction_geometry`（預設 chan_merged：筆鏈合併＝一整段回調）跑一次；
    ② ① 失敗（合併段的形態年齡、上腿、深度帶等後段規則把它擋掉）時，退回 swing 幾何再跑一次。

    為什麼要這樣：合併段的起點更早、深度更深，過了序列層仍可能被「形態年齡 25–75 根」這類
    後段規則擋掉（MAIN 實測 78 根、差 3 根就整筆報廢）。舊寫法只有序列層 fallback，
    後段規則一擋就整筆沒了（184 檔實測：19 筆掉到 10 筆）。改成入口處 lazy fallback 後，
    chan 版能過就用 chan（畫出來的線＝整段回調），過不了就用 swing（＝改動前的結果），
    所以命中集合永遠是 ①∪②，不會比改動前少。
    """
    base = dict(CONTRACTION_RULES) if rules is None else rules
    geo = str(base.get('contraction_geometry') or 'swing').strip().lower()
    if geo != 'chan_merged' or not base.get('chan_seg'):
        return _detect_vcp_core(symbol, df, stderr_path, base)
    row = _detect_vcp_core(symbol, df, stderr_path, base)
    if row is not None:
        return row
    swing_rules = dict(base)
    swing_rules['contraction_geometry'] = 'swing'
    if stderr_path:
        append_log(stderr_path, f"DEBUG_VCP {symbol}: chan_merged -> None, fallback swing geometry")
    return _detect_vcp_core(symbol, df, stderr_path, swing_rules)


def detect_cup_handle(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 488–759。判定/打分逐行照抄；新增日期擴充欄（標「port 新增」）。
    rules 只供 detect_vcp 的收縮段結構規則使用，杯柄無收縮段概念，此處收下不用。"""
    df = _attach_date_col(df)
    df = df.dropna(subset=['Open', 'High', 'Low', 'Close', 'Volume']).reset_index(drop=True).copy()
    if len(df) < 200:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: insufficient data ({len(df)} < 200)")
        return None

    close = df['Close'].astype(float)
    high = df['High'].astype(float)
    low = df['Low'].astype(float)
    vol = df['Volume'].astype(float)
    df['sma50'] = rolling_sma(close, 50)
    df['sma150'] = rolling_sma(close, 150)
    if pd.isna(df.iloc[-1]['sma50']) or pd.isna(df.iloc[-1]['sma150']) or pd.isna(df.iloc[-21]['sma150']):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: SMA NaN (sma50={df.iloc[-1]['sma50']}, sma150={df.iloc[-1]['sma150']}, sma150_prev20={df.iloc[-21]['sma150']})")
        return None

    latest_close = float(close.iloc[-1])
    sma50 = float(df.iloc[-1]['sma50'])
    sma150 = float(df.iloc[-1]['sma150'])
    sma150_prev20 = float(df.iloc[-21]['sma150'])
    year_high = float(high.tail(PRICE_HIGH_LOOKBACK).max())
    if year_high <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: year_high <= 0")
        return None

    # 趨勢結構：不再硬性要求，改為加分項
    trend_structure_ok = (latest_close > sma150 and sma150 > sma150_prev20)
    sma50_bonus = 0.0
    if latest_close > sma50 > sma150:
        sma50_bonus = 3.0

    # 價格相對 52 週高點：min_price_to_year_high_pct=0 時不限制
    min_price_to_year_high = MIN_PRICE_TO_YEAR_HIGH_PCT
    if DYNAMIC_ADJUSTMENT_ENABLED and len(df) >= ATR_PERIOD + 20:
        atr_series = calculate_atr(df, ATR_PERIOD)
        if not pd.isna(atr_series.iloc[-1]):
            atr_pct = (atr_series.iloc[-1] / latest_close) * 100
            if atr_pct > 3.0:
                min_price_to_year_high = max(0.55, MIN_PRICE_TO_YEAR_HIGH_PCT - 0.05)
            elif atr_pct < 1.5:
                min_price_to_year_high = min(0.75, MIN_PRICE_TO_YEAR_HIGH_PCT + 0.05)

    # 2026-12-03 ①：同 detect_vcp——收盤在 SMA150 之下時改用較寬的 52 週高門檻（config null=沿用）
    _bma_c = (rules or {}).get('min_price_to_year_high_pct_below_ma')
    if _bma_c is not None and latest_close < sma150:
        min_price_to_year_high = float(_bma_c)

    min_price_threshold = year_high * min_price_to_year_high
    if min_price_to_year_high > 0 and latest_close < min_price_threshold:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: price below {min_price_to_year_high:.0%} of year_high (close={latest_close:.2f}, year_high={year_high:.2f}, threshold={min_price_threshold:.2f})")
        return None

    avg_dollar_vol_20 = float((close.tail(20) * vol.tail(20)).mean())
    if not np.isfinite(avg_dollar_vol_20) or avg_dollar_vol_20 < 20_000_000:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: avg dollar vol < 20M ({avg_dollar_vol_20:,.0f})")
        return None

    recent = df.tail(CUP_LOOKBACK).reset_index(drop=True)
    if len(recent) < CUP_MIN_BARS + HANDLE_MIN_BARS + 20:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: recent too short ({len(recent)} < {CUP_MIN_BARS + HANDLE_MIN_BARS + 20})")
        return None

    # ---- 第六輪（2026-12-02）：杯沿改用「局部極值成對搜尋」----
    #   舊版把左杯沿取成「窗口前半段的絕對最高點」、右杯沿取成「後半段的絕對最高點」，
    #   於是一檔只要正在形成柄、或已經突破創高，兩端就对不上 → 全 universe 杯柄 0 筆。
    #   現在改成：兩端都必須是局部高點（swing high），價差在 rim_alignment 之內、相距
    #   cup_min_bars..cup_max_bars 根，且右杯沿必須夠「新」（它後面有 3–25 根的柄、
    #   離最後一根 K 不超過 cup_rim_recent_bars 根）。多組候選裡挑「右沿最新、兩沿最等高、杯最寬」的那組。
    _, rim_pos = local_extrema(recent, 'high', lookback=len(recent), window=SWING_WINDOW, max_results=None)
    if len(rim_pos) < 2:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: no_rim_extrema (局部高點只有 {len(rim_pos)} 個)")
        return None
    hi_arr = recent['High'].astype(float)
    n_recent = len(recent)
    best_rim = None
    for _a in range(len(rim_pos) - 1):
        i = int(rim_pos[_a]); lv = float(hi_arr.iloc[i])
        if lv <= 0:
            continue
        for _b in range(_a + 1, len(rim_pos)):
            j = int(rim_pos[_b]); rv = float(hi_arr.iloc[j])
            gap = j - i
            if gap > CUP_MAX_BARS:
                break
            if gap < CUP_MIN_BARS:
                continue
            if not (RIM_ALIGNMENT_MIN <= rv / lv <= RIM_ALIGNMENT_MAX):
                continue
            if j > n_recent - HANDLE_MIN_BARS or (n_recent - 1 - j) > CUP_RIM_RECENT_BARS:
                continue                     # 右杯沿不夠新＝柄不在近端
            _hdl = recent.iloc[j + 1:j + 1 + HANDLE_MAX_BARS]
            if len(_hdl) < HANDLE_MIN_BARS:
                continue
            _hdl_low = float(_hdl['Low'].astype(float).min())
            _seg_low_pos = int(recent.iloc[i:j + 1]['Low'].astype(float).idxmin())
            if _seg_low_pos - i < 12 or j - _seg_low_pos < 12:
                continue                     # 杯底離杯沿太近＝不是杯（把這個檢查搬到配對階段，
                                             #   否則偏好會挑到「右沿離杯底只有幾根」的假配對）
            _peak0 = max(lv, rv)
            _low0 = min(float(recent.iloc[i:j + 1]['Low'].astype(float).min()), _hdl_low)
            if _peak0 - _low0 <= 0:
                continue
            if (rv - _hdl_low) > (_peak0 - _low0) * HANDLE_MAX_DEPTH_FRAC_OF_CUP + 1e-9:
                continue                     # 柄跌破杯身 0.618（使用者硬規則）
            # 偏好：右杯沿要先是「真正的高點」（rv 最大），再看新不新、兩沿多等高
            pref = (round(rv, 6), j, -abs(rv / lv - 1.0), gap)
            if best_rim is None or pref > best_rim[0]:
                best_rim = (pref, i, j)
    if best_rim is None:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: no_valid_rim_pair (局部高點 {len(rim_pos)} 個；杯寬 {CUP_MIN_BARS}-{CUP_MAX_BARS}、rim {RIM_ALIGNMENT_MIN}-{RIM_ALIGNMENT_MAX}、右沿須在近 {CUP_RIM_RECENT_BARS} 根內、柄不得跌破杯身 0.618)")
        return None
    _, left_peak_idx, right_peak_idx = best_rim
    left_peak = float(hi_arr.iloc[left_peak_idx])
    right_peak = float(hi_arr.iloc[right_peak_idx])

    cup_low_idx = int(recent.iloc[left_peak_idx:right_peak_idx + 1]['Low'].astype(float).idxmin())
    cup_low = float(recent.iloc[cup_low_idx]['Low'])
    cup_peak = max(left_peak, right_peak)
    if cup_peak <= 0 or cup_low >= cup_peak:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: invalid cup (cup_peak={cup_peak:.2f}, cup_low={cup_low:.2f})")
        return None
    cup_depth = (cup_peak - cup_low) / cup_peak
    if not (CUP_DEPTH_MIN <= cup_depth <= CUP_DEPTH_MAX):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup_depth={cup_depth:.2%} out of range [{CUP_DEPTH_MIN:.0%},{CUP_DEPTH_MAX:.0%}]")
        return None
    if cup_low_idx - left_peak_idx < 12 or right_peak_idx - cup_low_idx < 12:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup shape fail (left_to_low={cup_low_idx - left_peak_idx}, low_to_right={right_peak_idx - cup_low_idx})")
        return None

    bottom_left = max(left_peak_idx, cup_low_idx - 3)
    bottom_right = min(right_peak_idx, cup_low_idx + 3)
    bottom_zone = recent.iloc[bottom_left:bottom_right + 1]
    if len(bottom_zone) < 3 or int((bottom_zone['Low'].astype(float) <= cup_low * 1.05).sum()) < 3:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: bottom zone fail (len={len(bottom_zone)}, touches={(bottom_zone['Low'].astype(float) <= cup_low * 1.05).sum()})")
        return None

    # ---- 圓底（使用者：底部要圓一點；V 尖底、單根插針都不算杯）----
    cup_w = int(right_peak_idx - left_peak_idx)
    _low_arr = recent['Low'].astype(float).to_numpy()[left_peak_idx:right_peak_idx + 1]
    _cls_arr = recent['Close'].astype(float).to_numpy()[left_peak_idx:right_peak_idx + 1]
    near = _low_arr <= cup_low * (1.0 + CUP_ROUND_NEAR_PCT)
    round_frac = float(near.sum()) / max(cup_w, 1)
    run = best_run = 0
    for _b in near:
        run = run + 1 if _b else 0
        best_run = max(best_run, run)
    _mv = np.abs(np.diff(_cls_arr)) / np.maximum(np.abs(_cls_arr[:-1]), 1e-9) * 100.0
    worst_move = float(_mv.max()) if len(_mv) else 0.0
    cup_sym = float(cup_low_idx - left_peak_idx) / max(1, right_peak_idx - cup_low_idx)
    if round_frac < CUP_ROUND_MIN_FRAC or best_run < CUP_ROUND_MIN_SPAN:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: round_bottom fail (貼底 {int(near.sum())}/{cup_w}={round_frac:.2f} < {CUP_ROUND_MIN_FRAC}、最長連續 {best_run} < {CUP_ROUND_MIN_SPAN})")
        return None
    if worst_move > CUP_ROUND_MAX_BAR_MOVE_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: V_shaped_bottom (杯身內單根最大變動 {worst_move:.1f}% > {CUP_ROUND_MAX_BAR_MOVE_PCT}%)")
        return None
    if not (CUP_SYMMETRY_MIN <= cup_sym <= CUP_SYMMETRY_MAX):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: cup_asymmetry (左半/右半 = {cup_sym:.2f} 不在 [{CUP_SYMMETRY_MIN},{CUP_SYMMETRY_MAX}])")
        return None

    handle = recent.iloc[right_peak_idx + 1:right_peak_idx + 1 + HANDLE_MAX_BARS].copy()
    if len(handle) < HANDLE_MIN_BARS:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle too short ({len(handle)} < {HANDLE_MIN_BARS})")
        return None
    # 柄裡若出現「收盤/最高已经超过右杯沿」的 K，那是突破不是柄 → 把柄窗口縮到突破之前，
    #   縮完還夠 HANDLE_MIN_BARS 就照樣算柄（stage 會落到剛突破）；不夠才拒。
    _brk = [i for i in range(len(handle))
            if float(handle['High'].astype(float).iloc[i]) > right_peak * (1.0 + HANDLE_RIM_TOL_PCT)]
    if _brk and _brk[0] >= HANDLE_MIN_BARS:
        handle = handle.iloc[:_brk[0]]
    handle_low_idx = int(handle['Low'].astype(float).idxmin())
    handle_low = float(handle.loc[handle_low_idx, 'Low'])
    handle_depth = (right_peak - handle_low) / right_peak if right_peak > 0 else 0.0

    # 严格柄检查
    if not (HANDLE_DEPTH_MIN <= handle_depth <= HANDLE_DEPTH_MAX):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_depth={handle_depth:.2%} out of range [{HANDLE_DEPTH_MIN:.0%},{HANDLE_DEPTH_MAX:.0%}]")
        return None

    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_high = float(handle['High'].astype(float).max())
    cup_height = cup_peak - cup_low
    # 柄只能在右杯沿之下盤整（衝過杯沿＝突破，不是柄）。舊版另外要求「柄高點 ≤ cup_mid+20%×杯深」，
    #   與下面「柄低點 ≥ cup_low+0.618×杯深」互斥 → 可用帶只剩 0.08×杯深（約 1.6 個百分點），
    #   整份 universe 跑完杯柄 0 筆，这就是「榜上只有 VCP 沒有杯柄」的主因。
    if handle_high > cup_peak * (1.0 + HANDLE_RIM_TOL_PCT):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_above_rim (柄高 {handle_high:.2f} > 右杯沿 {cup_peak:.2f}×{1.0 + HANDLE_RIM_TOL_PCT:.3f})")
        return None
    # 使用者口徑：柄的深度不得低於杯身的 0.618 → 柄回撤 ≤ 杯深 × 0.382
    if (right_peak - handle_low) > cup_height * HANDLE_MAX_DEPTH_FRAC_OF_CUP + 1e-9:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_too_deep_vs_cup (柄回撤 {right_peak - handle_low:.2f} > 杯深 {cup_height:.2f}×{HANDLE_MAX_DEPTH_FRAC_OF_CUP})")
        return None
    if False:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_height fail (handle_high={handle_high:.2f}, cup_mid={cup_mid:.2f}, max_pct={HANDLE_MAX_HEIGHT_PCT})")
        return None

    # 計算 0.618 斐波那契回撤位：cup_low + 0.618 * (cup_peak - cup_low)
    fib_618 = cup_low + HANDLE_MAX_FIB_RETRACEMENT * (cup_peak - cup_low)
    if handle_low < fib_618:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle below 0.618 fib (handle_low={handle_low:.2f}, fib_618={fib_618:.2f}, cup_low={cup_low:.2f}, cup_peak={cup_peak:.2f})")
        return None

    handle_range_pct = (handle_high - handle_low) / handle_low * 100
    if handle_range_pct > TIGHT_RANGE_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_range_pct={handle_range_pct:.2f}% > max={TIGHT_RANGE_MAX_PCT}%")
        return None

    # 柄區域成交量：改為加分項，不再硬性要求 ≤ 50日均量 75%
    handle_vol = float(handle['Volume'].mean())
    avg_vol_50 = float(vol.tail(50).mean())
    handle_vol_dry = handle_vol <= avg_vol_50 * 0.75
    if not handle_vol_dry and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_vol not dry (handle_vol={handle_vol:.0f}, avg_vol_50={avg_vol_50:.0f}, ratio={handle_vol/avg_vol_50:.2f}) - no bonus")

    handle_days = int(handle_low_idx - right_peak_idx)
    if not (HANDLE_MIN_BARS <= handle_days <= HANDLE_MAX_BARS):
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: handle_days={handle_days} out of range [{HANDLE_MIN_BARS},{HANDLE_MAX_BARS}]")
        return None

    cup_mid = cup_low + 0.5 * (cup_peak - cup_low)
    handle_below_mid = handle_low < cup_mid

    pivot = float(max(right_peak, handle['High'].astype(float).max()))
    if pivot <= 0:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: pivot <= 0")
        return None
    distance_to_pivot_pct = pct(latest_close, pivot)
    if distance_to_pivot_pct < NEAR_PIVOT_MIN_PCT or distance_to_pivot_pct > NEAR_PIVOT_MAX_PCT:
        if stderr_path:
            append_log(stderr_path, f"DEBUG_CUP {symbol}: distance_to_pivot={distance_to_pivot_pct:.2f}% out of range [{NEAR_PIVOT_MIN_PCT},{NEAR_PIVOT_MAX_PCT}] (pivot={pivot:.2f})")
        return None

    # 高點收斂檢查 - 改為加分項
    high_prices = [left_peak, right_peak]
    highs_converging = (right_peak < left_peak)
    if not highs_converging and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: highs not converging (left={left_peak:.2f}, right={right_peak:.2f}) - no bonus")

    # 波動率收縮檢查 - 改為加分項
    atr_80 = calculate_atr(df, 80).iloc[-1]
    atr_20 = calculate_atr(df, 20).iloc[-1]
    atr_contracted = False
    if not pd.isna(atr_80) and not pd.isna(atr_20) and atr_20 <= atr_80 * ATR_CONTRACT_RATIO_MAX:
        atr_contracted = True
    elif stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: ATR not contracted (atr_20={atr_20:.4f}, atr_80={atr_80:.4f}, ratio={atr_20/atr_80:.2f}) - no bonus")

    avg_vol_10 = float(vol.tail(10).mean())
    avg_vol_20 = float(vol.tail(20).mean())
    avg_vol_50 = float(vol.tail(50).mean())
    volume_dry = avg_vol_10 < avg_vol_50 * VOLUME_DRY_THRESHOLD
    breakout_today = latest_close > pivot
    breakout_vol = float(vol.iloc[-1]) > avg_vol_20 * BREAKOUT_VOL_MULTIPLIER if avg_vol_20 > 0 else False
    near_pivot = NEAR_PIVOT_MIN_PCT <= distance_to_pivot_pct <= NEAR_PIVOT_MAX_PCT

    # 量價位置組合：改為加分項，不再硬性要求
    volume_position_ok = breakout_today or volume_dry or near_pivot
    if not volume_position_ok and stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: volume/position combo fail (breakout_today={breakout_today}, volume_dry={volume_dry}, near_pivot={near_pivot}, vol10={avg_vol_10:.0f}, vol50={avg_vol_50:.0f}) - no bonus")

    # 突破日成交量：不再硬性要求 1.5 倍
    if breakout_today:
        vol_ratio = float(vol.iloc[-1]) / avg_vol_20 if avg_vol_20 > 0 else 0
        # 不再因 vol_ratio < 1.5 而拒絕

    breakout_date = None
    if breakout_today:
        breakout_date = pd.Timestamp(df.iloc[-1]['Date'])

    handle_days = int(handle_low_idx - right_peak_idx)
    last_pullback_date = pd.Timestamp(recent.loc[handle_low_idx, 'Date'])
    stage = '剛突破' if breakout_today else ('近突破點' if near_pivot else '整理末端')

    if stage == '剛突破' and breakout_date is not None:
        days_since_breakout = (pd.Timestamp(df.iloc[-1]['Date']) - breakout_date).days
        if days_since_breakout > 5:
            if stderr_path:
                append_log(stderr_path, f"DEBUG_CUP {symbol}: days_since_breakout={days_since_breakout} > 5")
            return None

    score = CUP_BASE_SCORE
    score += max(0.0, 12.0 - abs(distance_to_pivot_pct) * CUP_DISTANCE_WEIGHT)
    score += max(0.0, 12.0 - cup_depth * CUP_DEPTH_WEIGHT)
    score += max(0.0, 10.0 - handle_depth * CUP_HANDLE_DEPTH_WEIGHT)
    score += min(10.0, pct(latest_close, sma50) * CUP_TREND_STRENGTH_WEIGHT)
    if handle_below_mid:
        score += HANDLE_BELOW_MIDLINE_PENALTY
    # 新增加分項（配合 config.yaml）
    if trend_structure_ok:
        score += 10.0  # trend_structure_bonus
    if atr_contracted:
        score += 8.0   # atr_contraction_bonus
    if highs_converging:
        score += 8.0   # highs_convergence_bonus
    if volume_dry:
        score += CUP_VOLUME_DRY_BONUS
    if handle_vol_dry:
        score += CUP_VOLUME_DRY_BONUS  # 柄區縮量同權重
    if volume_position_ok:
        score += CUP_VOLUME_DRY_BONUS  # 量價位置組合加分
    if breakout_today and breakout_vol:
        score += CUP_BREAKOUT_VOL_BONUS
    elif breakout_today:
        score += CUP_BREAKOUT_TODAY_BONUS
    if handle_days >= 5:
        score += CUP_HANDLE_DAYS_BONUS

    if stderr_path:
        append_log(stderr_path, f"DEBUG_CUP {symbol}: PASS stage={stage} score={score:.1f} cup_depth={cup_depth:.2%} handle_depth={handle_depth:.2%} handle_days={handle_days} pivot={pivot:.2f} dist={distance_to_pivot_pct:.2f}% vol_dry={volume_dry}")

    # ---- port 新增：杯身/柄的日期維度（idx 全在原代碼內部）----
    handle_high_idx = int(handle['High'].astype(float).idxmax())
    handle_start_idx = right_peak_idx + 1
    handle_end_idx = right_peak_idx + len(handle)
    pivot_from_handle = handle_high > right_peak
    return {
        'symbol': symbol,
        'stage': stage,
        'pattern': '杯柄',
        'feature_label': f'柄{handle_days}天',
        'cup_depth_pct': round(cup_depth * 100.0, 1),
        'handle_depth_pct': round(handle_depth * 100.0, 1),
        'handle_days': handle_days,
        'pivot': round(pivot, 2),
        'price': round(latest_close, 2),
        'distance_to_pivot_pct': round(distance_to_pivot_pct, 2),
        'volume_feature': '量縮乾淨' if volume_dry else ('突破放量' if breakout_today and breakout_vol else '一般'),
        'last_pullback_date': last_pullback_date.strftime('%Y-%m-%d'),
        'breakout_date': breakout_date.strftime('%Y-%m-%d') if breakout_date is not None else '',
        'avg_20d_dollar_volume_m': round(avg_dollar_vol_20 / 1_000_000, 1),
        'score': round(score, 1),
        '_sort_score': score,
        '_sort_breakout_date': breakout_date.isoformat() if breakout_date is not None else '',
        '_sort_pullback_date': last_pullback_date.isoformat(),
        # ---- 擴充欄（CONTRACT §4 / ANALYSIS §C 要求補的日期維度）----
        'left_rim_date': _date_at(recent, left_peak_idx),
        'left_rim_price': round(left_peak, 4),
        'right_rim_date': _date_at(recent, right_peak_idx),
        'right_rim_price': round(right_peak, 4),
        'cup_high_price': round(cup_peak, 4),
        'cup_low_date': _date_at(recent, cup_low_idx),
        'cup_low_price': round(cup_low, 4),
        'handle_start_date': _date_at(recent, handle_start_idx),
        'handle_end_date': _date_at(recent, handle_end_idx),
        'handle_low_date': _dstr(last_pullback_date),
        'handle_low_price': round(handle_low, 4),
        'handle_high_date': _dstr(handle.loc[handle_high_idx, 'Date']) if 'Date' in handle.columns else _date_at(recent, handle_high_idx),
        'handle_high_price': round(handle_high, 4),
        'fib618': round(fib_618, 4),
        'pivot_date': _date_at(recent, handle_high_idx) if pivot_from_handle else _date_at(recent, right_peak_idx),
        'as_of_date': _date_at(df, len(df) - 1),
        'last_contraction_low': round(handle_low, 4),
    }


def _attach_playbook(symbol: str, row: dict, df: pd.DataFrame, ru: dict) -> None:
    """2026-12-07 playbook 層（使用者：Phase 1-5 全做，參考外部「Watchlist & Rule Matrix」掃描器）：
    Phase 1 交易品質閘（停損寬度／追高距離）＋verdict＋audit note；
    Phase 2 Stage-2 趨勢模板條件 1-7（條件 8 RS 由 combine 用 rank_pct 補成 n/8）；
    Phase 3 VCP n/5 清單；Phase 4 Base-High AVWAP；Phase 5 部位 shares。
    直接寫進 row（detail／marks／levels 共用）。裁決分級（【未】工程數字，全部可 config）：
      REJECTED   停損 > cap×stop_reject_mult、或追高 > cap×chase_reject_mult、或清單 ≤2/5、或 Stage2 ≤2/7
      ACTIONABLE 停損與追高通過、且清單 5/5、且 Stage2 ≥ stage2_min_count_7
      WATCH      其餘——接近失誤明列缺什麼，不靜默丟棄
    """
    c = df['Close'].astype(float).to_numpy()
    n = len(df)
    close = float(c[-1])
    price = float(row.get('price') or close)
    pivot = row.get('pivot')

    # ---- Phase 1：停損寬度（結構停損＝末次收縮低點／柄低）與追高距離 ----
    stop_ref = row.get('last_contraction_low')
    stop_width_pct = round((close - float(stop_ref)) / close * 100.0, 2) if stop_ref is not None and close > 0 else None
    chase_pct = round((close - float(pivot)) / float(pivot) * 100.0, 2) if pivot is not None and float(pivot) > 0 else None
    cap = float(ru.get('playbook_max_stop_pct', PLAYBOOK_MAX_STOP_PCT))
    chase_cap = float(ru.get('playbook_max_chase_pct', PLAYBOOK_MAX_CHASE_PCT))
    row['stop_width_pct'] = stop_width_pct
    row['chase_pct'] = chase_pct

    # ---- Phase 3：VCP n/5 清單（c3-c5 是硬閘、hit 必過；c1/c2 是軟項 → hit 得 3-5/5）----
    atr_contracted = None
    try:
        a20 = calculate_atr(df, 20).iloc[-1]
        a80 = calculate_atr(df, 80).iloc[-1]
        if not pd.isna(a20) and not pd.isna(a80) and float(a80) > 0:
            atr_contracted = bool(float(a20) <= float(a80) * ATR_CONTRACT_RATIO_MAX)   # 與 ATR 收縮加分閘同口徑
            row['atr_contract_ratio'] = round(float(a20) / float(a80), 3)
    except Exception:
        atr_contracted = None
    vol_conf = bool(row.get('volume_feature') in ('量縮乾淨', '突破放量') or row.get('pocket_pivot'))
    tight_ok = bool(row.get('tight_range_pct_10d') is None or
                    float(row['tight_range_pct_10d']) <= float(ru.get('tight_range_max_pct', TIGHT_RANGE_MAX_PCT)))
    cpcts = row.get('contractions') or []
    # 2026-12-19（使用者 B 方案）：段數門檻由硬編碼 3 改為與序列層同一個 MIN_PULLBACKS。
    #   原因：改「筆鏈合併」幾何後，3–4 段小回檔會被併成 1 段（CUZ 18.1%＋7.8% 只剩 2 段），
    #   硬編碼 >=3 等於系統性否決合併口徑——實測 23 檔命中裡 13 檔全被這一條連同 ATR 卡成 REJECTED。
    #   Minervini 原文 VCP 本來就是「2–6 次收縮」，config min_pullbacks 預設 2 已是同一口徑，
    #   序列層也早就在用它（yaml min_pullbacks: 2），checklist 不該再自己另立一個 3。
    _min_legs = max(2, int(MIN_PULLBACKS))
    contr_ok = bool(len(cpcts) >= _min_legs and all(cpcts[i] < cpcts[i - 1] for i in range(1, len(cpcts))))
    cds = row.get('contractions_dated') or []
    lows_rising = bool(all((cds[i].get('low_rise_pct') or 0) > 0 for i in range(1, len(cds)))) if len(cds) >= 2 else True
    pa = row.get('prior_advance_pct')
    pa_ok = bool(pa is not None and float(pa) >= float(ru.get('prior_advance_min_pct', PRIOR_ADVANCE_MIN_PCT)))
    checklist = [
        ('atr_contracted', atr_contracted),
        ('volume_confirmation', vol_conf),
        ('tight_range_ok', tight_ok),
        ('contractions_decreasing', contr_ok),
        ('lows_rising_and_prior_advance', lows_rising and pa_ok),
    ]
    cc = sum(1 for _, ok in checklist if ok)
    row['vcp_checklist'] = {k: (None if ok is None else bool(ok)) for k, ok in checklist}
    row['vcp_check_count'] = cc

    # ---- Phase 2：Stage-2 趨勢模板條件 1-7（Minervini 模板；條件 8 RS 由 combine 補）----
    def _sma(k):
        return float(np.mean(c[-k:])) if n >= k else None
    s50, s150, s200 = _sma(50), _sma(150), _sma(200)
    win = min(252, n)
    lo252 = float(df['Low'].astype(float).to_numpy()[-win:].min())
    hi252 = float(df['High'].astype(float).to_numpy()[-win:].max())
    s2 = [
        ('close_above_150_200sma', bool(s150 is not None and s200 is not None and close > s150 and close > s200)),
        ('150sma_above_200sma', bool(s150 is not None and s200 is not None and s150 > s200)),
        ('200sma_rising_1mo', bool(n >= 221 and float(np.mean(c[-200:])) > float(np.mean(c[-221:-21])))),
        ('50sma_above_150_200', bool(s50 is not None and s150 is not None and s200 is not None and s50 > s150 and s50 > s200)),
        ('close_above_50sma', bool(s50 is not None and close > s50)),
        ('close_>=1.3x_52w_low', bool(lo252 > 0 and close >= 1.30 * lo252)),
        ('close_>=0.75x_52w_high', bool(hi252 > 0 and close >= 0.75 * hi252)),
    ]
    s2c = sum(1 for _, ok in s2 if ok)
    s2_min = int(ru.get('stage2_min_count_7', STAGE2_MIN_COUNT_7))
    row['stage2_conditions'] = {k: bool(ok) for k, ok in s2}
    row['stage2_count'] = s2c
    row['stage2_of'] = 7

    # ---- Phase 4：Base-High AVWAP（僅 VCP 列有 pattern_start_pos 錨點；杯柄列無 → 跳過）----
    psp = row.get('pattern_start_pos')
    if psp is not None and 'Volume' in df.columns:
        try:
            h = df['High'].astype(float).to_numpy()
            l = df['Low'].astype(float).to_numpy()
            v = df['Volume'].astype(float).to_numpy()
            start = max(0, min(int(psp), n - 1))
            a_pos = start + int(np.argmax(h[start:]))
            tp = (h[a_pos:] + l[a_pos:] + c[a_pos:]) / 3.0
            vv = v[a_pos:]
            if float(vv.sum()) > 0:
                avwap = float((tp * vv).sum() / vv.sum())
                row['base_high_avwap'] = round(avwap, 4)
                row['above_base_high_avwap'] = bool(close >= avwap)
        except Exception:
            pass

    # ---- Phase 1（續）：verdict ＋ audit note ----
    stop_mult = float(ru.get('playbook_stop_reject_mult', PLAYBOOK_STOP_REJECT_MULT))
    chase_mult = float(ru.get('playbook_chase_reject_mult', PLAYBOOK_CHASE_REJECT_MULT))
    stop_ok = stop_width_pct is not None and stop_width_pct <= cap
    chase_ok = chase_pct is not None and chase_pct <= chase_cap
    s2_pass = s2c >= s2_min
    # 2026-12-19（使用者）：「形態成立」是唯一的否決依據。停損過寬可以用注碼控制、Stage2 弱
    #   屬於趨勢/參數層，兩者都只降級為警示標籤，不再打成 REJECTED。
    #   REJECTED 只剩兩種真不可交易：VCP 形態證據不足（checklist ≤2/5）、買點已過（追高超硬上限）。
    shape_ok = bool(cc > 2)
    overtaken = bool(chase_pct is not None and chase_pct > chase_cap * chase_mult)
    hard = (not shape_ok) or overtaken
    warnings = []
    if stop_width_pct is not None and stop_width_pct > cap:
        warnings.append('stop_wide')
    if not s2_pass:
        warnings.append('s2_weak')
    if not chase_ok and not overtaken:
        warnings.append('chase_far')
    if atr_contracted is False:
        warnings.append('atr')
    if not vol_conf:
        warnings.append('vol')
    row['shape_ok'] = shape_ok
    row['vcp_warnings'] = warnings
    reasons = []
    if hard:
        if not shape_ok:
            reasons.append(f"形態證據不足：VCP checklist {cc}/5 ≤2")
        if overtaken:
            reasons.append(f"買點已過：chase {chase_pct}% > 硬上限 {round(chase_cap * chase_mult, 1)}%")
        verdict = 'REJECTED'
    elif stop_ok and chase_ok and cc == 5 and s2_pass:
        verdict = 'ACTIONABLE'
    else:
        verdict = 'WATCH'
        if not stop_ok and stop_width_pct is not None:
            reasons.append(f"stop {stop_width_pct}% > cap {cap}% — 用注碼控風險，形態成立")
        if not chase_ok and chase_pct is not None:
            reasons.append(f"chase {chase_pct}% > cap {chase_cap}% — 等回踩")
        if cc < 5:
            miss = [k for k, ok in checklist if not ok]
            reasons.append(f"VCP checklist {cc}/5 缺：{','.join(miss)}")
        if not s2_pass:
            reasons.append(f"Stage2 {s2c}/7 < {s2_min}")
    row['verdict'] = verdict
    # 2026-12-19：形態模板相似度（0–100）。只做顯示與排序，不參與命中/否決。
    try:
        _sim, _near = _shape_similarity(row)
        if _sim is not None:
            row['shape_sim'] = _sim
            row['shape_nearest'] = _near
    except Exception:
        pass
    if verdict == 'ACTIONABLE' and stop_width_pct is not None and chase_pct is not None:
        row['audit_note'] = (f"Ready: Stage2 {s2c}/7 + VCP {cc}/5 + stop {stop_width_pct}% ≤{cap}% "
                             f"+ chase {chase_pct}% ≤{chase_cap}%")
    else:
        row['audit_note'] = verdict + ": " + ("; ".join(reasons) if reasons else "near-miss")

    # ---- Phase 5：部位 shares = 風險額 / (價格 × 停損寬度%)（與外部 SHARES 欄口徑一致）----
    try:
        eq = float(ru.get('position_equity', POSITION_EQUITY) or 0)
        rp = float(ru.get('position_risk_pct', POSITION_RISK_PCT) or 0)
        if eq > 0 and rp > 0 and stop_width_pct and stop_width_pct > 0 and price > 0:
            row['position_shares'] = int(eq * rp / 100.0 / (price * stop_width_pct / 100.0))
    except Exception:
        pass


def _attach_pattern_extras(symbol: str, row: dict, df: pd.DataFrame,
                           rules: dict | None) -> dict | None:
    """2026-12-03：把「上方未補的下跌裂口」與長天期均線距離掛到 row（detail／marks／levels 共用）。

    rules['gap_above'] 為 False（RULES_LEGACY、原倉語意）→ 完全不掛，逐欄 fidelity 不受影響。
    加分預設 0（GAP_ABOVE_BONUS）：未過辨識力檢驗前只標記、不進分。
    rules['trend_ma_hard'] 為 True 時，收盤低於 trend_ma_period 均線 → 回 None（預設 False＝線下也收）。
    """
    ru = rules if isinstance(rules, dict) else CONTRACTION_RULES
    # 2026-12-07 playbook 層：放在 gap early-return 之前（與 gap 規則獨立）；由 rules['playbook']
    # 控制——RULES_LEGACY 與做空鏡像路徑是 False → 不掛，parity／鏡像 fidelity 不受影響。
    if ru.get('playbook'):
        try:
            _attach_playbook(symbol, row, df, ru)
        except Exception:
            pass    # playbook 是資訊層：坏了不拖垮形態偵測
    if not ru.get('gap_above', GAP_ABOVE_ENABLED):
        return row
    info = find_gaps_above(df, ru)
    row['gap_above'] = info
    row['gap_above_count'] = int(info.get('count') or 0)
    for k in ('nearest_top', 'nearest_date', 'nearest_room_pct', 'widest_size_pct',
              'report_ma_period', 'report_ma', 'report_ma_dist_pct', 'below_report_ma'):
        if k in info:
            row[k] = info[k]
    bonus = float(ru.get('gap_above_bonus', GAP_ABOVE_BONUS) or 0.0)
    if bonus > 0 and row['gap_above_count'] > 0:
        add = min(float(GAP_ABOVE_BONUS_CAP), bonus)
        row['gap_above_bonus_applied'] = round(add, 2)
        row['score'] = round(float(row.get('score') or 0.0) + add, 2)
    if ru.get('trend_ma_hard'):
        per = int(ru.get('trend_ma_period', TREND_MA_PERIOD) or 150)
        try:
            c = df['Close'].astype(float).to_numpy()
            if len(c) > per and float(c[-1]) < float(np.mean(c[-per:])):
                return None
        except Exception:
            pass
    return row


def detect_best_pattern(symbol: str, df: pd.DataFrame, stderr_path: str = None, rules: dict | None = None):
    """原 us_vcp_scan.py 行 761–786，逐行照抄（兩邊都中 → pattern='BOTH' + matched_patterns）。
    rules 傳給 detect_vcp（收縮段結構規則）；None = 用 config 的預設（兩條規則都開）。"""
    candidates = []
    for detector in (detect_vcp, detect_cup_handle):
        row = detector(symbol, df, stderr_path, rules)
        if row:
            candidates.append(row)
    if not candidates:
        return None
    if len(candidates) >= 2:
        patterns = [c.get('pattern') for c in candidates]
        best = sorted(
            candidates,
            key=lambda x: (x.get('_sort_score', 0.0), 1 if x.get('pattern') == '杯柄' else 0),
            reverse=True,
        )[0]
        best['pattern'] = 'BOTH'
        best['matched_patterns'] = patterns
        return _attach_pattern_extras(symbol, best, df, rules)
    best = sorted(
        candidates,
        key=lambda x: (x.get('_sort_score', 0.0), 1 if x.get('pattern') == '杯柄' else 0),
        reverse=True,
    )[0]
    matched = [x.get('pattern') for x in candidates if x.get('pattern')]
    best['matched_patterns'] = matched
    return _attach_pattern_extras(symbol, best, df, rules)


# ============================================================
# marks（CONTRACT §4）
# ============================================================

def _build_marks(row: dict) -> list[dict]:
    """由 detail 裡的日期擴充欄組出圖上標記；缺資料的標記直接跳過。"""
    marks: list[dict] = []
    pivot = row.get('pivot')
    pattern = row.get('pattern', '')

    if pattern in ('VCP', 'BOTH') or row.get('contractions_dated'):
        contractions = row.get('contractions_dated') or []
        pcts = row.get('contractions') or []
        for i, c in enumerate(contractions):
            if not c.get('start_date') or not c.get('end_date'):
                continue
            depth = pcts[i] if i < len(pcts) else c.get('depth_pct')
            hi_p = c.get('high_price')
            lo_p = c.get('low_price')
            # 畫線/標籤用真實起點日（合併段可能早於 recent 窗口）；規則仍用 start_date
            _sd = c.get('start_date_real') or c['start_date']
            span = f"{_sd}→{c['end_date']}"
            if c.get('seg_bars'):
                span += f"（{c['seg_bars']}日）"
            # ---- 2026-12-19 使用者：不再用方框，改畫「線」（參考纏論的筆）----
            #   ① 斜線（path）：這段回調的起點高 → 終點低，就是一條向下的筆，
            #      框的寬度問題一次解決（方框只有 7 根時看起來像雜訊，斜線一看就是「整段回調」）。
            #   ② 低點水平線（hline）：只跨這段，當這段收縮的支撐／買點參考。
            #   ③ 高點水平線：虛線、透明度低，標出這段從哪裡開始回。
            #   三者都掛 role="contraction"，前端圖層仍由「形態框／整理區」控制，可整組關掉。
            _ci = f"{i + 1}次收縮"
            marks.append({
                "type": "path", "role": "contraction",
                "pts": [[_sd, hi_p], [c['end_date'], lo_p]],
                "dots": False, "width": 2.0,
                "label": (f"{_ci} {depth:.1f}%｜{span}｜"
                          f"高 {hi_p:.2f} 低 {lo_p:.2f}"),
                "color": "target",
            })
            marks.append({
                "type": "hline", "role": "contraction", "p": lo_p,
                "d1": _sd, "d2": c['end_date'],
                "label": f"{_ci}低 {lo_p:.2f}", "color": "support", "dash": False,
            })
            marks.append({
                "type": "hline", "role": "contraction", "p": hi_p,
                "d1": _sd, "d2": c['end_date'],
                "label": None, "color": "structure", "dash": True, "thin": True,
            })
        if pivot is not None and row.get('first_high_date'):
            marks.append({"type": "hline", "p": pivot, "d1": row['first_high_date'], "d2": None,
                          "label": "pivot 樞紐點", "color": "resist", "dash": False})
        if row.get('pivot_date'):
            marks.append({"type": "vline", "d": row['pivot_date'], "label": "樞紐日", "color": "note"})
        if row.get('tight_range_start_date') and row.get('tight_range_end_date'):
            marks.append({"type": "rect", "role": "tight_range",
                          "d1": row['tight_range_start_date'], "d2": row['tight_range_end_date'],
                          "p1": row.get('tight_range_low'), "p2": row.get('tight_range_high'),
                          "label": f"近{LAST_TIGHT_WINDOW}日振幅 {row.get('tight_range_pct_10d')}%",
                          "color": "structure"})
        # ---- 規則 5：最後一段收縮之後的盤整區（role="base"，前端按 role 分圖層）----
        if row.get('final_base_start_date') and row.get('final_base_end_date'):
            fb_h = row.get('final_base_high')
            fb_l = row.get('final_base_low')
            marks.append({
                "type": "rect", "role": "base",
                "d1": row['final_base_start_date'], "d2": row['final_base_end_date'],
                "p1": fb_l, "p2": fb_h,
                "label": (f"盤整區 base｜{row['final_base_start_date']}→{row['final_base_end_date']}"
                          f"（{row.get('final_base_bars')}根）｜高度 {row.get('final_base_height_pct')}%"
                          f"｜高 {fb_h:.2f} 低 {fb_l:.2f}"),
                "color": "structure",
            })
        # ---- 形態之前的上漲段（第三輪②）與口袋樞紐點（第三輪④）----
        pa = row.get('prior_advance')
        if pa and pa.get('low_date') and pa.get('high_date'):
            _pa_word = '做空鏡像·前期下跌' if row.get('mirror_short') else '前期上漲'
            marks.append({
                "type": "path", "role": "prior_advance",
                "pts": [[pa['low_date'], pa['low_price']], [pa['high_date'], pa['high_price']]],
                "label": (f"{_pa_word} {abs(pa.get('gain_pct') or 0):.1f}%｜{pa['low_date']}→{pa['high_date']}"
                          f"（{pa['bars']}根）"),
                "color": "structure",
            })
        if row.get('pocket_pivot'):
            ppd = row.get('pocket_pivot_detail') or {}
            marks.append({
                "type": "point", "role": "pocket_pivot", "d": row.get('as_of_date'),
                "p": row.get('price'), "shape": "dot",
                "label": (f"口袋樞紐點｜量比 {ppd.get('vol_ratio')}｜樞紐已 {ppd.get('pivot_age_bars')} 根"),
                "color": "trigger",
            })
        # ---- 2026-12-18：纏論口徑（筆的波浪線 + 段級上漲段 + 每段量比）----
        cs = row.get('chan_seg') or {}
        if cs.get('enabled'):
            # 線段層（粗一級）先畫，筆層（細）疊在上面
            spts = cs.get('spath') or []
            adv = cs.get('advance') or {}
            if len(spts) >= 2:
                marks.append({"type": "path", "role": "seg", "pts": spts,
                              "label": (f"纏論線段 {cs.get('n_seg')} 段"
                                        + (f"（形態前上漲段 {adv.get('gain_pct')}%"
                                           f"｜{adv.get('sdt')}→{adv.get('edt')}）"
                                           if adv.get('sdt') else "")),
                              "color": "seg"})
            pts = cs.get('path') or []
            if len(pts) >= 2:
                marks.append({"type": "path", "role": "bi", "pts": pts,
                              "label": (f"纏論筆 {cs.get('n_bi')} 筆"
                                        f"（收縮段取自向下的筆，量比見各框）"),
                              "color": "bi"})
            if not (len(spts) >= 2) and adv.get('sdt') and adv.get('edt'):
                marks.append({
                    "type": "path", "role": "seg",
                    "pts": [[adv['sdt'], adv['low']], [adv['edt'], adv['high']]],
                    "label": (f"上漲段（段層 {adv.get('n_bi')} 筆）"
                              f"{adv.get('gain_pct')}%｜{adv['sdt']}→{adv['edt']}"),
                    "color": "seg",
                })
            ratios = cs.get('vol_ratios') or []
            if len(ratios) == len(contractions) and any(r is not None for r in ratios):
                for i, c in enumerate(contractions):
                    r = ratios[i]
                    if r is None or not c.get('end_date'):
                        continue
                    word = "量／前段" if i else "量／上腿"
                    marks.append({
                        "type": "point", "role": "chan_vol", "d": c['end_date'],
                        "p": c['low_price'], "shape": "dot",
                        "label": f"收縮{i + 1} {word} {r:.2f}×",
                        "color": "support" if (r <= 1.0) else "resist",
                    })

    if pattern in ('杯柄', 'BOTH') or row.get('left_rim_date'):
        pts = []
        for dkey, pkey in (('left_rim_date', 'left_rim_price'),
                           ('cup_low_date', 'cup_low_price'),
                           ('right_rim_date', 'right_rim_price')):
            if row.get(dkey) and row.get(pkey) is not None:
                pts.append([row[dkey], row[pkey]])
        if len(pts) == 3:
            _cup_word = '做空鏡像杯身（左沿-頂部-右沿）' if row.get('mirror_short') else '杯身（左沿-杯底-右沿）'
            marks.append({"type": "path", "pts": pts, "label": _cup_word, "color": "structure"})
        if pivot is not None and row.get('left_rim_date'):
            marks.append({"type": "hline", "p": pivot, "d1": row['left_rim_date'], "d2": None,
                          "label": "杯沿 / pivot", "color": "resist", "dash": False})
        if row.get('pivot_date'):
            marks.append({"type": "vline", "d": row['pivot_date'], "label": "樞紐日（右杯沿/柄高）", "color": "note"})
        if row.get('handle_start_date') and row.get('handle_end_date'):
            hd = row.get('handle_depth_pct')
            marks.append({"type": "rect", "d1": row['handle_start_date'], "d2": row['handle_end_date'],
                          "p1": row.get('handle_low_price'), "p2": row.get('handle_high_price'),
                          "label": f"柄 {hd}%" if hd is not None else "柄", "color": "structure"})
        if row.get('handle_low_date') and row.get('handle_low_price') is not None:
            marks.append({"type": "point", "d": row['handle_low_date'], "p": row['handle_low_price'],
                          "label": "柄低點", "color": "structure", "shape": "dot"})
        if row.get('fib618') is not None:
            marks.append({"type": "hline", "p": row['fib618'], "d1": row.get('cup_low_date'), "d2": None,
                          "label": "杯身 0.618", "color": "fib", "dash": True})

    # 2026-12-03 ②：上方尚未回補的下跌裂口（自然壓力／目標，PSN 2026-07-29 那種）
    from core import gap_lib as _gl
    marks.extend(_gl.gap_marks(row.get('gap_above') or {}))
    # 2026-12-03 ①：長天期均線只畫線＋標距離，不因為線下就踢掉
    if row.get('below_report_ma') and row.get('report_ma'):
        marks.append({"type": "hline", "role": "trend_ma", "p": row.get('report_ma'),
                      "d1": None, "d2": None,
                      "label": (f"SMA{row.get('report_ma_period')}（現價在線下 "
                                f"{row.get('report_ma_dist_pct')}%）"),
                      "color": "note", "dash": True})

    bd = row.get('breakout_date')
    if bd:
        _bd_word = '剛跌破（做空）' if row.get('mirror_short') else '剛突破'
        marks.append({"type": "vline", "d": bd, "label": _bd_word, "color": "trigger"})
    return marks


def _levels_of(row: dict) -> dict:
    lv = {
        "pivot": row.get('pivot'),
        "distance_to_pivot_pct": row.get('distance_to_pivot_pct'),
        "resistance": [{"price": row.get('pivot'), "label": "樞紐點 pivot"}] if row.get('pivot') is not None else [],
        "support": [],
    }
    if row.get('last_contraction_low') is not None:
        lv["support"].append({"price": row['last_contraction_low'],
                              "label": "柄低點" if row.get('pattern') == '杯柄' else "末次收縮低點"})
    if row.get('fib618') is not None:
        lv["fib618"] = row['fib618']
    if row.get('tight_range_low') is not None:
        lv["tight_range_low"] = row['tight_range_low']
        lv["tight_range_high"] = row['tight_range_high']
    # 2026-12-03 ②：上方未補裂口 → 裂口上緣當成自然目標／壓力（只做資訊，不改 stop/target）
    from core import gap_lib as _gl
    lv.update(_gl.gap_levels(row.get('gap_above') or {}))
    # 2026-12-03 ①：長天期均線距離（線下不擋單，但要把距離講清楚）
    if row.get('report_ma') is not None:
        lv["trend_ma"] = {"period": row.get('report_ma_period'), "price": row.get('report_ma'),
                          "dist_pct": row.get('report_ma_dist_pct'),
                          "below": bool(row.get('below_report_ma'))}
    return lv


def _to_hit(symbol: str, row: dict, direction: str | None = None) -> Hit:
    """原 row（19 欄 + 擴充欄）→ CONTRACT §3 的 Hit。
    direction=None → 做多（原倉預設）；做空鏡像（2026-12-05）傳 "做空"。"""
    breakout = row.get('breakout_date') or None
    last_pullback = row.get('last_pullback_date') or None
    dv_m = row.get('avg_20d_dollar_volume_m')
    adv = round((dv_m or 0.0) * 1_000_000, 2) if dv_m is not None else None
    detail = dict(row)
    detail.setdefault('matched_patterns', row.get('matched_patterns') or [row.get('pattern')])
    # 2026-12-19：精選白名單（config vcp.picks）只做標記，不影響命中/否決。
    is_pick = str(symbol or '').strip().upper() in VCP_PICKS
    detail['is_pick'] = is_pick
    return {
        "symbol": symbol,
        "scanner": SCANNER,
        "is_pick": is_pick,
        "pattern": row.get('pattern'),
        "direction": direction or DIRECTION,
        "score": row.get('score'),
        "event_date": breakout or last_pullback,
        "confirm_date": row.get('as_of_date'),
        "trigger_date": breakout or last_pullback,
        "pullback_date": last_pullback,
        "price": row.get('price'),
        "levels": _levels_of(row),
        "marks": _build_marks(row),
        "band": hc.liquidity_band(adv) if adv is not None else None,
        "avg_20d_dollar_volume": adv,
        "stage": row.get('stage'),          # VCP 專用分榜欄位（top10_* 依 stage 切）
        "stage_label": row.get('stage_label') or row.get('stage'),   # 含「＋口袋樞紐」標籤
        # 2026-12-07 playbook 層：裁決＋audit note（production 才有；legacy/鏡像路徑為 None）
        "verdict": row.get('verdict'),
        "audit_note": row.get('audit_note'),
        "pocket_pivot": bool(row.get('pocket_pivot')),
        "detail": detail,
    }


# ============================================================
# 做空鏡像（2026-12-05 使用者要求 #5）
# ============================================================
# 做法與 scanners/pullback.py 相同：把 OHLC 上下翻轉（Open/Close 取負、High=-Low、
# Low=-High；Date/Volume 原樣），在翻轉幀上跑**同一套多頭判定**（detect_best_pattern
# 一行不改），最後把輸出的價格還原成真實口徑、方向記「做空」。
# 鏡像幀上的「VCP 向上突破」＝真實幀的「向下跌破」；score／quality_filter 對稱沿用。
#
# 鏡像規則強行 gap_above=False：鏡像幀的「上方未補下跌裂口」實際是「下方未補上漲裂口」，
# 直接掛會把支撐標成壓力（標籤全錯）；關掉後 _attach_pattern_extras 提前 return，
# report_ma 系列欄位也一併跳過（同一個 early return）。
# trend_ma_hard 維持規則原樣：鏡像幀「收盤低於均線」＝真實幀「收盤高於均線」，
# 開啟時只留真實幀在線上的股票——做空方向本來就不想要線上股，語意對稱成立。
SHORT_MIRROR = os.environ.get('HERMES_SCAN_SHORT_MIRROR', '1').strip().lower() not in ('0', 'off', 'no', 'false', '')
SHORT_DIRECTION = "做空"

# 只取負的價格（各帶自己的日期鍵；取負後 (日期,價格) 仍是真實點，不可對調）
MIRROR_PRICE_KEYS = ('pivot', 'pivot_price_raw', 'price', 'fib618',
                     'left_rim_price', 'right_rim_price',
                     'cup_high_price', 'cup_low_price',
                     'handle_low_price', 'handle_high_price')
# 取負＋對調的價格對（無獨立日期鍵；鏡像幀的高/低語意剛好互換）
MIRROR_SWAP_KEYS = (('tight_range_low', 'tight_range_high'),
                    ('final_base_low', 'final_base_high'))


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


def _unmirror_leg(leg: dict) -> dict:
    """上腿／前期上漲段：鏡像幀的「低點」是真實幀的「高點」，日期與價格都要對調＋取負；
    gain_pct 取負（鏡像幀的「前期上漲」＝真實幀的前期下跌）。
    已知鍵清單（2026-12-06 魔搭複核 Q-4）：low_date/high_date/low_price/high_price/
    gain_pct/gain_atr/bars——upleg 只有這些鍵；若日后 leg 結構新增其他 *_price/*_date
    鍵，記得一併處理，否則會静默遺漏。"""
    l = dict(leg)
    if l.get('low_date') and l.get('high_date'):
        l['low_date'], l['high_date'] = l['high_date'], l['low_date']
    if l.get('low_price') is not None and l.get('high_price') is not None:
        l['high_price'], l['low_price'] = -float(l['low_price']), -float(l['high_price'])
    if l.get('gain_pct') is not None:
        l['gain_pct'] = -float(l['gain_pct'])
    if l.get('gain_atr') is not None:
        l['gain_atr'] = -float(l['gain_atr'])
    return l


def _unmirror_fib(f: dict) -> dict:
    """0.618 檢查：level/leg_low/leg_high 取負；leg_low/leg_high 對調。"""
    fc = dict(f)
    for k in ('level', 'leg_low', 'leg_high'):
        if fc.get(k) is not None:
            fc[k] = -float(fc[k])
    if fc.get('leg_low') is not None and fc.get('leg_high') is not None:
        fc['leg_low'], fc['leg_high'] = fc['leg_high'], fc['leg_low']
    return fc


def _unmirror_vcp_row(row: dict) -> dict:
    """把鏡像幀結果還原成真實（未翻轉）價格口徑，並標記做空。
    日期是位置量（鏡像幀上不變），只處理價格；比率量（score、depth、
    distance_to_pivot_pct、量比）與方向無關，原樣保留。

    cup／handle 鍵的命名說明（2026-12-06 魔搭複核 VM-1，本地復核：功能正確、命名是鏡像語意）：
    cup_high／low_price 與 handle_low／high_price 只取負、不與對偶鍵對調。原因：還原後
    （日期, 價格）仍指向同一個真實事件——鏡像幀的 cup_low_date 就是真實 cup 高點的日期、
    取負後的 cup_low_price 就是真實 cup 高點價 → 圖上「做空鏡像杯身」路徑的中點（標籤即
    「頂部」）、柄點、fib 錨點全部自洽。若對調成真實幀語意，需要 cup_high_date——偵測列
    根本沒存這個日期——反而把（日期, 價格）配對拆散。_levels_of 沒有把 cup／handle 暴露
    成具名水位（只 pivot／fib618／last_contraction_low／tight_range，皆已正確還原），
    故無顯示混淆；detail 原始欄位沿用鏡像語意，閱讀時留意。"""
    r = dict(row)
    for k in MIRROR_PRICE_KEYS:
        v = r.get(k)
        if v is not None:
            r[k] = -float(v)
    for a, b in MIRROR_SWAP_KEYS:
        va, vb = r.get(a), r.get(b)
        if va is not None and vb is not None:
            # 取負＋對調才是「真實下沿／真實上沿」：鏡像幀的 tight_range_high（絕對值最接近 0
            # 的負值）＝真實 tight_range_low，反之亦然（2026-12-05 修正：原本只對調未取負）
            r[a], r[b] = -float(vb), -float(va)
    fb = r.get('final_base')
    if isinstance(fb, dict):
        fb = dict(fb)
        if fb.get('high') is not None and fb.get('low') is not None:
            fb['high'], fb['low'] = -float(fb['low']), -float(fb['high'])
        r['final_base'] = fb
    pa = r.get('prior_advance')
    if isinstance(pa, dict):
        r['prior_advance'] = _unmirror_leg(pa)
        if pa.get('gain_pct') is not None:
            r['prior_advance_pct'] = -float(pa['gain_pct'])
        if pa.get('low_date') and pa.get('high_date'):
            r['prior_advance_low_date'], r['prior_advance_high_date'] = pa['high_date'], pa['low_date']
    cds = []
    for c in (r.get('contractions_dated') or []):
        c = dict(c)
        # 收縮段：start/end_date 是段內極值日（鏡像 high 日＝真實 low 日），
        # 取負＋對調價格後，d1→d2 仍是時間順序且框住正確區間；upleg/fib 各自還原。
        if c.get('high_price') is not None and c.get('low_price') is not None:
            c['high_price'], c['low_price'] = -float(c['low_price']), -float(c['high_price'])
        if c.get('seg_high') is not None and c.get('seg_low') is not None:
            c['seg_high'], c['seg_low'] = -float(c['seg_low']), -float(c['seg_high'])
        if c.get('upleg'):
            c['upleg'] = _unmirror_leg(c['upleg'])
        if c.get('fib618'):
            c['fib618'] = _unmirror_fib(c['fib618'])
        cds.append(c)
    r['contractions_dated'] = cds
    if cds and cds[-1].get('low_price') is not None:
        r['last_contraction_low'] = cds[-1]['low_price']
    # last_pullback_date／breakout_date／pivot_date 等是位置日期，原樣保留（語意自動反向）
    r['mirror_short'] = True
    r['feature_label'] = '做空鏡像·' + str(r.get('feature_label') or '')
    if r.get('stage_label'):
        r['stage_label'] = '做空鏡像·' + str(r['stage_label'])
    return r


# ============================================================
# CONTRACT §3 入口
# ============================================================

def scan_symbol(symbol: str, df: pd.DataFrame, cfg: dict | None = None,
                rules: dict | None = None) -> list[Hit]:
    """跑 detect_best_pattern → 依原 main() 的 quality_filter（min_score_by_stage）過濾
    → 回傳 Hit 列表（VCP/杯柄/BOTH 各最多一條；同股不會有多條）。

    cfg = scan_config.yaml 的 scanners.vcp 區段（enabled/pool/period/adjust）；
    形態判定與打分的參數一律取自 config/vcp_params.yaml + HERMES_VCP_* 環境覆蓋
    （與原 us_vcp_scan.py 的 load_config 一致），不用 cfg 覆蓋。
    rules=None → 收縮段結構規則走 config 預設（disjoint + 帶幅度的深度遞減都開）；
    測試要對原倉逐欄比對時傳 V.RULES_LEGACY（過濾前的原倉語意）。

    2026-12-05 做空鏡像：cfg['short_mirror']（或環境 HERMES_SCAN_SHORT_MIRROR，預設開）時，
    在上下翻轉的 K 線幀上再跑一遍同一套多頭判定 → 多輸出「做空」Hit。
    與做多 Hit 相互獨立（同股可同時存在；combine 的 dedup key 含 direction，不會誤刪）。
    """
    def _quality_ok(r: dict) -> bool:
        if not QUALITY_FILTER_ENABLED:
            return True
        min_score = QUALITY_MIN_SCORE_BY_STAGE.get(r.get('stage', '整理末端'), DEFAULT_QUALITY_MIN_SCORE)
        return (r.get('score') or 0) >= min_score

    hits: list[Hit] = []
    row = detect_best_pattern(symbol, df, None, rules)
    if row and _quality_ok(row):
        hits.append(_to_hit(symbol, row))
    if (cfg or {}).get('short_mirror', SHORT_MIRROR):
        # 做空鏡像：翻轉幀跑同一套判定（獨立 try，做多行已落地）。
        # 鏡像規則強行 gap_above=False（理由見上方鏡像區塊註解）；其餘門檻不改。
        try:
            m_rules = dict(CONTRACTION_RULES if rules is None else rules)
            m_rules['gap_above'] = False
            m_rules['playbook'] = False   # 2026-12-07：鏡像幀價格是負的，playbook 欄位（stop/chase/AVWAP）在鏡像幀上無意義 → 不掛
            row2 = detect_best_pattern(symbol, mirror_bars(df), None, m_rules)
        except Exception:
            row2 = None
        if row2 and _quality_ok(row2):
            # 2026-12-06（魔搭複核 NIT）：還原／hit 轉換也包獨立 try——它炸了不能連坐
            # 已落地的做多 hit（worker 只能記錯誤跳過整檔，做多訊號會陪葬）。
            try:
                hits.append(_to_hit(symbol, _unmirror_vcp_row(row2), direction=SHORT_DIRECTION))
            except Exception:
                pass
    for h in hits:
        h.setdefault('symbol', symbol)
    return hits


def get_list_filters() -> dict:
    """榜單門檻已由本模組 scan_symbol 內部的 quality_filter 套用，combine 不再重複擋。"""
    return {}
