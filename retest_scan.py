"""A 版扫描器：破底翻已确认 → 监控回踩提醒
==========================================
分工（按用户 2026-11-03 的路线 A）：
  结构识别（双底/破底/翻回/见顶）用**原程序的百分比口径**，但修掉它挑错低点、
  强制两脚间隔≥20 根这两个缺陷；
  触发只负责后半段：见顶回调后，价格进入「下降趋势线 ∧ 0.618 回撤」重合区域就提醒
  （区域而非点，允许 overshoot，"很接近也提醒"）。

修掉的原程序缺陷：
  1) local_extrema 的 `idxs[-10:]` 截断 + 分形窗口 → 改用 find_pivots_uncapped（不截断）。
  2) MIN_DOUBLE_STRUCTURE_GAP>=20 → 双底两脚可以相邻（TSLA 03-14/04-05 只差 2 根），
     改为「两脚之间必须有一次高于两脚的低点（即真正的双底形状）」，不设最小间隔。
  3) 破底只取 lj+1 之后的**第一次**，且要求这是**最近一次底部结构**（原程序会去配 1 月的旧对）。
"""
from __future__ import annotations

import io
import json
import os
import sys
import numpy as np
import pandas as pd

import us_pattern_scan as base
import shelf_scan as v1
import line_scan as L2

# ---- 结构参数（沿用原程序口径）----
LOOKBACK = 170
PAIR_MAX_PCT = 0.045        # 原程序 3%，放宽到 4.5%（MRNA 多底价差较大）
# 左脚（2026-11-07 改）：用 ATR 水平带 + 价差上限，并优先取**最早**能成立的那个
LEFT_TOL_ATR = 2.0          # 左脚价与右脚价之差 <= N×ATR 即算同一水平带
LEFT_MAX_PCT = 0.08         # 价差上限（网格实测 8% 最好：左脚±5根 2/7、圈 12）
LEFT_MAX_GAP_BARS = 0      # 0 = 不设上限（用户 2026-11-10：脚距长一点确定性更强；靠「两脚间无更低点」防错配）      # 左脚最多往前 N 根（网格实测 20 最优；再大就拖到窗口边缘）
# 上升支撑线（长期相对低点连线，触点越多越准）
ASC_TL_LOOKBACK = 300       # 连线窗口（要覆盖跨年度的相对低点）
ASC_TL_PIVOT_NBR = 15       # 相对低点判定：±N 根内的最低
ASC_TL_MIN_TOUCHES = 3      # 至少 N 个触点，且须分布在 >=3 个不同月份
ASC_TL_NEAR_ATR = 4.0       # 线离现价不超过 N×ATR（否则不是"今天在踩的那条"）
# 筹码密集箱体（2026-11-07 修口径）
CHIP_FROM_ABOVE_ATR = 1.2   # 命中前须曾在该水平上方 N×ATR（回落触及，不是"本来就在箱体内"）
CHIP_LOOKBACK = 40          # 判断"曾在上方"的回看根数
TRIGGER_MAX_AGE = 0      # 见顶后到水平的根数上限；0 = 不限制（用户 2026-11-08）
# 回调段全是阴线时怎么处理：'penalty'=扣分并吃掉 1 个风险标记（用户 2026-11-08 要求）
#   / 'neutral'=只记录不加分不扣分 / 'bonus'=加分。
#   2026-11-08 回测（470 条）：全阴线 136 条胜率 74% vs 有阳线 334 条 59% —— penalty 口径与数据相反，切 'neutral' 只需改这里。
ALL_BEAR_MODE = 'neutral'   # 用户 2026-11-08 定案：全阴线只记录，不加分不扣分、不吃风险标记
SUPPORT_BROKEN_ATR = 0.8   # 今天收盘跌破该支撑水平超过 N×ATR → 支撑已破，不算回踩
HIT_MAX_DIST_ATR = 2.6     # 到位判定上限（2026-11-09：1.2 会误杀 PLMR/CPNG/SPOT 这类认可的形态，放宽到 2.6）
MAX_DROP_FROM_TOP = 0.25   # 圈扫描：0.15 会砍掉 3 个圈，0.25 起与不设限等价（见 2026-11-09 记录）
FLIP_HOLD_ATR = 0.2        # 今天收盘须在「翻回位/底区高沿」下方不超过 N×ATR；=99 表示关不掉这条
#   2026-11-17 晚用户定案：0.5 → 0.2。依据（run 44092117252 的 736 只 pkl 本机重放，基准四张榜与线上逐位一致）：
#   F 收 11.57 已在底区上沿 11.6487 **下方** 0.23 ATR、且 11-16 低 11.48 比双底右脚 11.6487 更低（=翻回已失守），
#   0.5 的容差刚好把它放过；0.2 之后 F 出榜（补进 DAL），507 行候选里只少 27 行（5.3%）。
#   同口径 0.0 会少 39 行、并把做空 DPZ 一起踢掉，本轮不取。做空侧经 mirror 自动对称
#   （等价于「今收不得高于破顶区下沿 0.2×ATR」），DPZ 在 0.2 下仍在名单内。
NFLAG_MAX = 1               # 质量预筛：计入的 5 条标记最多中 1 条（2026-11-09 去 R7 后实测：胜率 60%、大亏 9%）
SPEED_WINDOW = 45           # 算上涨段/回调段斜率时各取末 N 根（避免早期横盘稀释斜率）
# 2026-11-07 网格结论：左脚在 GAP×MAXPCT 全平面上只有 0~2/7 命中，
# 因为用户选的左脚是一个「水平区带」而不是单个 pivot → 此路已到上限，不再调。
BREAK_MIN_PCT = 0.005       # 原程序：破底至少 0.5%
BREAK_MAX_PCT = 0.10        # 原程序 8%，放宽到 10%
RECLAIM_BARS = 60           # 破底后多少根内必须翻回
RECENT_BOTTOM_BARS = 100    # 双底的右脚距今不得超过 N 根（保证是「最近那次」底部）
TOP_WINDOW = 5
TOP_MIN_DROP_ATR = 0.4     # 见顶后至少回落 N 个 ATR（原先按 3%% 固定百分比：MRNA 2.4%%、棉花 0.5%% 都被误杀）
# ---- 触发参数（区域 + overshoot）----
RECENT_TRIGGER = 8          # 触发 bar 必须在最新 N 根内
ZONE_ATR = 1.6              # 区域半宽（ATR 倍数）
MAX_BASE_CANDIDATES = 10   # hit-first 最多试多少个达标结构（控时）
NEAR_ZONE_ATR = 2.6         # 「很接近也提醒」：放宽档
FIB = 0.618
FOOT_NEIGHBOR_BACK = 8       # 脚候选邻域：往回看几根（补 local_extrema 漏掉的坡底右脚）
FOOT_NEIGHBOR_FWD = 3        # 脚候选邻域：往前看几根
LONG_BOX_BARS = 60
BOX_MIN_OCCUPANCY = 0.34
BOX_MIN_WIDTH_PCT = 2.0
BOX_MAX_WIDTH_PCT = 13.0

# ---- 猎人口径（2026-11-17 融入 hunter-trading-system 技能）----
#   本轮只加**描述与测量字段**：不进 conf、不进分数、不做淘汰（要改分按规矩先给你数据）。
#   同源已核实：本模块 FIB=0.618 单比率，与 hunter 信条 3「回調只用 61.8，0.382/0.5 唔准出现」一致。
HUNT_DEPTH_GOOD_LO = 0.618    # 好回踩带下沿（L02 [00:21:27]-[00:21:39]）
HUNT_DEPTH_TREND_MAX = 0.70   # 趋势回踩上限（L02 [00:21:45]/[01:54:08]）
HUNT_DEPTH_TOL = 0.73         # 容忍带（L02 [00:33:25]-[00:33:36]）；hunter 引擎硬门槛 PB_DEPTH_MAX 就是它
HUNT_DEPTH_FLAT_MAX = 1.00    # 横行状态可去 1.00（hunter 自己标注属「推定」，唔係课堂原话 → 只作参考）
# 2026-11-17 用户定案（§5.34）：回踩够深 pb_depth ≥ 0.618 → **进分**，幅度 PB_DEPTH_BONUS。
#   依据（口径：样本内、无成本、nextopen_20、做空取负）：57 只选择偏差样本 65.1% vs 55.4%（p=0.0231，n=175）；
#   线上预筛宇宙 735 只 49.5% vs 44.0%（p=0.0117，n=763），四分位单调 42.9→45.0→47.0→48.1%。
#   ⚠ 但 10 假设 Holm 校正后 adj=0.105（不过 α=.05）、前后半段各自不显著（0.072/0.382）、做空 p=0.216 →
#     属「方向一致的弱证据」，所以取小档 +6.0（约为一次共振 conf=2 的量级），并保留一键归零开关。
PB_DEPTH_BONUS = 6.0          # 0.0 = 关掉这条加分（其余判据不变）
# 「腿高」硬门槛（2026-11-18 用户定案）：本段 leg 高度 ÷ ATR < LEG_MIN_ATR → 判定不成立。
#   与 too_deep 同一类（结构性作废），所以在判定层；0 = 整条关掉。
#   依据与反证都写在 _eval_base 那段注释里（百分比口径上碎腿不差、按 R 归一才差）。
LEG_MIN_ATR = 2.0             # XEL(1.27)、PRMB(1.80) 这种「没有腿」的行就是被这条挡掉
# 入榜下限（2026-11-17 晚定案「80 分以上、共振 2 个以上」；2026-11-18 改口径：
#   **不在判定层**，挪到 run_scan.sh 切前十之前过滤 —— 候选池、Excel 明细、回测样本都保持全量，
#   只有四张榜单受下限约束。run_scan.sh 通过 get_list_filters() 读本模块的值，
#   别的判定器模块（us_pattern_scan / shelf_scan）不实现这个钩子就不受任何影响。
#   同一处还做「同一天同一只只留分高的一侧」（分带之后按 (symbol, 回調日) 再去一次重）。
LIST_SCORE_MIN = 80.0         # 分低于此 → 不入榜（0 = 不设分数下限）
LIST_CONF_MIN = 2             # hit_confluence 低于此 → 不入榜（0 = 不设共振下限）
# 做空 ∧ 200 天线加分（2026-11-18 用户提的规则；**开关默认 0 = 关**，理由与读数在下面）。
#   规则：做空回抽中价格在 SMA200 下方 → +BELOW；又在下方且离 SMA200 ≤ NEAR_ATR×ATR → 再 +NEAR_BONUS。
#   读数（同一份 pkl 全历史回放；池 = 入榜下限 ∧ 腿高≥2；SMA200 需要 200 根 → 只有 k≥199 算得出来，
#   做空 724 条可用，而这些 k≥199 的触发**全部落在最近 52 根里** = 只覆盖当前这段行情）：
#     价在 200 下方 n=265 41.9% / −3.45%、大亏 34.0%｜价在 200 上方 n=458 50.7% / −0.04%、大亏 19.4%（p=0.0208）
#     下方∧离200≤1.0ATR n=66 45.5%（p=0.80）｜下方∧离200>1.0ATR n=199 40.7% / −3.60%、大亏 36.2%（p=0.030）
#     加分反事实（+4/+4、+6/+6、+4/+4@0.8ATR）：门槛 90/100/110 处整组胜率 −0.5/−0.7/−1.6pp，新进组 40~51%
#   同一份数据里另外两条独立读数同向：做空在 SMA60 向上的结构里更好（56.8% vs 45.6%，p<0.0001）、
#   做空在空头排列里反而差（39.7%，n=58）。也就是说「做空要在长均线下方」这套趋势跟随口径，
#   与本仓「破顶翻回抽」的反转口径方向相反 → 等窗口拉到 2y/5y 再判，别用近两个月的样本定权重。
#   要照用户原话启用：把下面两个改成 4.0 / 4.0（其余判据不变）。
S200_SHORT_BELOW_BONUS = 0.0  # 做空 ∧ 价在 200 天线下方 → 加分（0 = 关）
S200_NEAR_ATR = 1.0           # 「接近 200 天线」= |现价 − SMA200| ≤ N×ATR
S200_SHORT_NEAR_BONUS = 0.0   # 做空 ∧ 在下方 ∧ 接近 → 再加（0 = 关）
# 做空 ∧「第 N 次回抽接近 200 天线」→ **扣分**（2026-11-18 晚用户定案：SET1 走减法版，不做加法）
#   口径：接近 = 该根 High ≥ SMA200 − S200_TOUCH_NEAR_ATR×ATR 且 Close < SMA200；
#        「第几次」= 相邻间隔 ≤ S200_TOUCH_GAP_BARS 根的接近归为同一次（当前这次计入），回看全可用历史（k≥199）。
#   依据（run 44262102082 的 736 只 × 501 根 pkl 全历史重放；入榜池 ∧ 线下；口径 A nextopen_20 做空取负）：
#     前提  第1∪2次 n=1003 胜41.2%／−2.36%／大亏24.7%  vs  第3次及以上 n=378 胜33.6%／−4.65%／大亏34.1%
#           P2 胜率 Δ+7.6pp（p=0.0101，Holm adj 0.0302 **过**）；P3 均值 Δ+2.29pp（Welch p=0.0012，Holm 0.0049 **过**，d=0.21）；
#           P4 首触 R Δ+0.081R（p=0.0485，Holm 0.0969 不过）
#     敏感性 t=0.5/1.0/1.5 × d=20/30 六格方向全为正（Δ +3.1 ~ +7.6pp）；⚠ **d=10 时衰减消失** → d 必须写死，本处取 20
#     分段  前半 Δ+8.4pp（3+ 组只有 29 条，判不出来）/ 后半 Δ+4.5pp（p=0.214）→ 两段同向，单独都不显著
#   ⚠ 名单层很轻：−4 分在门槛 80/90/100/110 处整组只 Δ胜 +0.07/+0.10/+0.26/+0.16pp（bootstrap CI 全含 0），
#      当天四张榜只动 `做空前10(50m+)` 一处（AEP 进、CMS 出）。要更狠只能走**硬剔除**（N≥3 不进榜）：
#      同一池门槛 80 处 43.90%→44.45%（+0.55pp）、大亏率 24.4%→23.9%，代价是砍掉 5.0% 的做空信号。
#      也就是说这条的定位和 `LEG_MIN_ATR` 一样：**压尾部暴露的可交易性减法，不是提整组胜率的杠杆**。
S200_TOUCH_NEAR_ATR = 1.0      # 「回抽接近 200 天线」的触及带（×ATR）
S200_TOUCH_GAP_BARS = 20       # 相邻接近根间隔 ≤ N 根算同一次回抽（=10 时衰减消失，见上面 ⚠）
S200_TOUCH_PENALTY_FROM = 3    # （已停用，保留给开关）第几次起扣分
S200_TOUCH_PENALTY = 0.0       # 2026-11-18 晚3：改用**硬剔除**（见 S200_TOUCH_LIST_MAX）→ 扣分关掉，避免双重处理
# 榜单层硬剔除（2026-11-18 晚3 用户定案「N≥3 直接不进榜」）：与入榜下限同一处过滤，
#   候选池、`shard_*.json`、Excel 明细、回测样本全部保持全量，只有四张榜受约束。
#   依据（同口径重放）：门槛 80 处整组 43.90%→44.45%（Δ+0.55pp）、大亏率 24.4%→23.9%；
#   代价 = 砍掉该门槛 5.0%（378/7514）的做空信号，而这批自己 胜33.6%／均−4.65%／大亏34.1%。
#   0 = 不限制（整条关掉）。
S200_TOUCH_LIST_MAX = 2        # 第 N 次 > N → 不进榜


def get_list_filters():
    """供 run_scan.sh 聚合段读取：(分数下限, 共振下限, 第 N 次回抽上限)。改 0 即关掉对应那条。
    第三位是 2026-11-18 晚3 新增；老模块只返两个值时调用方按「不限制」处理，向后兼容。"""
    return float(LIST_SCORE_MIN), int(LIST_CONF_MIN), int(S200_TOUCH_LIST_MAX)
# 禁区（2026-11-17 晚改：**按用户口径重写成「全相对」**，不再用 ATR 或固定 %）：
#   用户原话：「禁区其实就是一个小阳或小阴或十字星，后面跟着一根大阳或大阴，大小是相对前面一段
#   横行的阴阳烛，而不是一个绝对的尺寸，出现后，后面接着一段比较大的上涨或下跌」。
#   → 所以尺寸基准 = **停位段（前面那段横行）自己阴阳烛的中位实体 / 中位振幅**，
#     全部判据都表达成「相对这个基准的倍数」；换品种、换周期、换波动状态都自动缩放。
FZ_AREA_MIN = 3             # 停位段（横行）最少几根小阴阳烛
FZ_AREA_MAX = 12            # 停位段最多回看几根（取最短成立的那一段）
FZ_FLAT_SPAN = 4.0          # 段内总高低区间 ≤4.0× 段内单根中位振幅 → 才算「横得住」
FZ_SMALL_BODY = 2.0         # 段内每根实体 ≤2.0× 段内中位实体 → 才算「小阳/小阴/十字星」
FZ_BIG_BODY = 2.0           # 大阴阳烛实体 ≥2.0× 段内中位实体
FZ_BIG_RANGE = 1.5          # 大阴阳烛振幅 ≥1.5× 段内单根中位振幅
FZ_FOLLOW = 2.0             # 大阴阳烛之后 FZ_FOLLOW_BARS 根内，同向位移 ≥2.0× 段内中位振幅（「接一段比较大的上涨/下跌」）
FZ_FOLLOW_BARS = 10         # 后续确认的观察根数（日线≈两周）
FZ_TOL_AREA = 0.5           # 触区/失效容差 = 0.5× **禁区自身区高**（相对值）
FZ_LIFE_BARS = 60           # 禁区有效期：形成后 N 根内仍算有效（超过作废）
FZ_LOOKBACK = 120           # 只回看 N 根内形成的禁区（控时，不是尺寸判据）
# 前置假突破（2B）：hunter F1「方向匹配的假突破」。PIERCE 取 0.25×ATR —— hg 的 PIERCE_BP=0.0008
#   在日线上太松，实际绑死的是它那句「且 >0.25×med」；B2B_LOOK_BARS=240 是 60m 尺度 → 日线换 120 根。
#   注：本仓的破底翻本身就是一次「跌破→翻回」（=2B），这条测的是**在那之前是否另有一次**假突破。
B2B_LOOK = 120
B2B_PIERCE_ATR = 0.25
B2B_PRE_LOOK = 20             # 判「前极值」的回看根数
# 打钱目标（目标 = 对家「有钱」的区，L08 [00:33:48]、hg nearest_money_band）：
#   取 levels 里在现价同向前方 ≥HUNT_TARGET_MIN_ATR×ATR 的最近一个；取不到 = 图上没有对面区。
HUNT_TARGET_MIN_ATR = 0.5

# ---- 底部时长 / 位置 / 组合加分（2026-11-11 用户定案：加进分数，但**不进共振计数**）----
#   用户原话：「时长有加多一些的分，位置低也加分，但少一点，时长多位置又低的时候，
#   有额外加分，但这些不算入之前的共振里」→ hit_levels / hit_confluence 一律不动。
#   口径：span = 双底两脚之间的根数；
#         pos = (两脚之间的最低 Low − 参考区间最低) / (参考区间最高 − 参考区间最低)，
#         0 = 双底踩在区间最低点、1 = 双底顶在区间最高点；参考区间 = **触发那根 bar**
#         往前 POS_REF_BARS 根（含当日）。
#   实测依据（57 只历史 CSV / 826 条触发 / 可评 744 条（nextopen+20 日），
#   2022-06-05 ~ 2026-11-04，复权价口径，examples/backtest_history.py）：
#     时长档  <22 根 n=141 胜率 44% 均 −1.72% 大亏(<−10%) 13% | 22-36 56%/+1.13%
#             37-56 64%/+3.41% | 57-87 59%/+1.95% | ≥88 63%/+4.92%
#     位置档  0-0.105 n=185 54%/+0.50% 大亏 17% | 0.105-0.217 57%/+2.65%
#             0.217-0.412 n=185 69%/+4.52% 大亏 3% | 0.412-0.65 56%/+0.70%
#             >0.65 n=40 32%/−1.21%
#     组合    横 ≥88 根 且 pos ≤0.35：n=143 64%/+5.18%；横 ≥88 根 且 pos 0.35-0.65：只有 7 条；
#             横 ≥88 根 且 pos >0.65：样本 0 条 → 「长横盘能救高位」这条无法验证。
#   加分前后（同 744 条，按分数取前 200 条）：胜率 62%→68%、平均 +2.92%→+4.74%；
#   分数与 20 日前景的 Spearman +0.104→+0.142。换入 53 条里换入组 66%/+6.19%、换出组 43%/−0.67%。
#   ⚠ 档位是在这 744 条里挑的（样本内），只按 2024-07-01 切两半粗查过：改善几乎全在后半 727 条
#     （前半只有 17 条可评，四方案全 35%/−3.06% 无差别）→ **没有真正的样本外验证**。
#   ⚠ 分数会整体抬高（加分中位 +10、最大 +26）→ 原来按「分数 ≥85」划的口径会变松
#     （同样本里 ≥85 从 154 条变 321 条），要维持原规模得把门槛挪到 ≈105。
POS_REF_BARS = 250            # 位置参考窗口：触发日往前 N 根 bar（含当日）的高低区间
POS_REF_MIN_BARS = 120        # 参考窗口不足 N 根 → 位置不可信，不加不扣（744 条里只有 1 条）
SPAN_TIER_BARS = (22, 37, 57, 88)      # 时长档位（根），越高档给越多
SPAN_TIER_PTS = (3.0, 6.0, 9.0, 12.0)
POS_TIER_PTS = ((0.105, 6.0), (0.217, 5.0), (0.412, 4.0), (0.65, 1.0))   # 越低越多（用户口径）
POS_HIGH_PTS = -4.0           # 双底低点在区间上沿（pos > 0.65）：更像见顶后的反弹，扣分
COMBO_SPAN_BARS = 88          # 组合加分：横得够久 且 位置够低 → 额外加
COMBO_POS_LOW = 0.35
COMBO_LOW_PTS = 8.0
COMBO_POS_MID = 0.65
COMBO_MID_PTS = 3.0           # 这一档样本只有 7 条，证据最弱


def _roundv(x, nd=2):
    """安全四舍五入：None / 非有限值（含 0.0）一律按原值处理，不用 `x or nan` 那种假值写法。"""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return round(v, nd) if np.isfinite(v) else None


def base_span_pos(d: pd.DataFrame, feet, i_touch: int,
                  ref_bars: int = POS_REF_BARS, min_ref: int = POS_REF_MIN_BARS):
    """双底「横向时长」与「在参考区间里的位置」。
    返回 (span_bars, pos_in_range 或 None, n_ref_bars)。
    与 2026-11-11 加分实验（feat_position.py）逐格同口径：区间以**触发那根 bar**收尾并含当日。"""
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
    """双底横向时长加分：横得越久给分越多（档位见 SPAN_TIER_BARS 注释的实测表）。"""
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
    """双底位置加分：离区间低点越近给越多，贴区间高点扣分；位置算不出来 → 不加不扣。"""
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
    """组合加分：横得久 ∧ 位置低 → 额外加（用户：大底部出现后后期上涨空间大）。"""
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


def box_before_break(d: pd.DataFrame, brk_idx: int, lookback: int = 120):
    """破底之前的箱体：收盘价直方图上**连续**最密带，要求持续足够长且带宽合理。
    返回 {'lo','hi','occupancy','span','width_pct'} 或 None。"""
    a = max(0, brk_idx - lookback)
    seg = d.iloc[a:brk_idx]
    closes = seg['Close'].astype(float).to_numpy()
    if len(closes) < 40:
        return None
    lo, hi = float(np.nanmin(closes)), float(np.nanmax(closes))
    if not (np.isfinite(lo) and np.isfinite(hi)) or hi <= lo:
        return None
    nb = 20
    edges = np.linspace(lo, hi, nb + 1)
    w, _ = np.histogram(closes, bins=edges)
    w = w.astype(float)
    width = hi - lo
    max_bins = max(2, int(np.ceil(width * BOX_MAX_WIDTH_PCT / 100.0 / (edges[1] - edges[0]))))
    min_bins = max(1, int(np.floor(width * BOX_MIN_WIDTH_PCT / 100.0 / (edges[1] - edges[0]))))
    best_j, best_s = None, -1.0
    for n_bins in range(min_bins, min(max_bins, nb - 1) + 1):
        for j in range(0, nb - n_bins + 1):
            s = float(w[j:j + n_bins].sum())
            if s > best_s:
                best_s, best_j = s, (j, j + n_bins)
    if best_j is None:
        return None
    j0, j1 = best_j
    b_lo, b_hi = float(edges[j0]), float(edges[j1])
    inside = (closes >= b_lo) & (closes <= b_hi)
    occ = float(inside.mean())
    where = np.where(inside)[0]
    span = int(where[-1] - where[0] + 1) if len(where) else 0
    width_pct = (b_hi - b_lo) / max(b_lo, 1e-9) * 100.0
    if width_pct > BOX_MAX_WIDTH_PCT or width_pct < BOX_MIN_WIDTH_PCT:
        return None
    if occ < BOX_MIN_OCCUPANCY or span < 30:
        return None
    return {'lo': b_lo, 'hi': b_hi, 'occupancy': round(occ, 3), 'span': span,
            'width_pct': round(width_pct, 2)}



def pivot_lows(d: pd.DataFrame, i: int, lookback: int = LOOKBACK):
    """不截断的摆动低点（绝对索引）。"""
    lo_start = max(0, i - lookback)
    sub = d.iloc[lo_start:i + 1].reset_index(drop=True)
    _s, idxs = v1.find_pivots_uncapped(sub, 'low', len(sub), base.SWING_WINDOW)
    return [int(j) + lo_start for j in idxs]


def find_base(d: pd.DataFrame, i: int, atr: float) -> list:
    """最近那次底部结构：枚举所有达标配对，按「跨度长 → 两脚贴近 → 翻回/破底/右脚越新」排序。
    返回达标结构的 **list**（可能为空），每个元素是
    {'feet','zone_low','zone_high','break_idx','reclaim_idx'}。
    2026-11-11：候选不足时也返回 []，不再返回 None——调用方一律
    `find_base(...)[:MAX_BASE_CANDIDATES]`，返回 None 会在切片处 TypeError。

    注意：之前写成「最近的摆动低点必须当右脚，不行就返回 None」，结果 0/13 ——
    因为右脚不一定是最后一个分形低点（反弹后常出现略高的次要低点）。
    """
    closes = d['Close'].astype(float).to_numpy()
    lows = d['Low'].astype(float).to_numpy()
    piv = [j for j in pivot_lows(d, i) if j <= i]
    # 补候选：local_extrema 要严格局部极值，破底前那种「下跌坡底的最后低点」会被丢掉
    # （用户 7/7 的右脚全部漏抓）。把每个锚点邻域内最低的那根也当脚候选。
    extra = set()
    for j in list(piv):
        lo0, hi0 = max(0, j - FOOT_NEIGHBOR_BACK), min(i, j + FOOT_NEIGHBOR_FWD)
        if hi0 > lo0:
            extra.add(int(lo0 + int(np.nanargmin(lows[lo0:hi0 + 1]))))
    for j in range(max(1, i - 60), i + 1):          # 窗口尾段也扫一遍（右脚常在破底前几日）
        lo0, hi0 = max(0, j - FOOT_NEIGHBOR_BACK), min(i, j + FOOT_NEIGHBOR_FWD)
        extra.add(int(lo0 + int(np.nanargmin(lows[lo0:hi0 + 1]))))
    piv = sorted(set(piv) | extra)
    if len(piv) < 2:
        return []          # 与「没找到」同一口径：空 list，不是 None
    found = []
    # 2026-11-07 修正：实测「右脚」偏差中位仅 +2 根、「破底日」+1 根，错的几乎全是**左脚**
    #（范围 −141~+55）。原因：左脚容差用固定 4.5% 价差，且在多个达标左脚里选了较近的。
    # 用户选的左脚是**整个底部区的起点**（可以离右脚很远），所以改成：
    #   ① 先固定右脚（取最近、且能成立的那根 pivot）
    #   ② 左脚 = 右脚之前**最早**的、落在 ATR 容差带内的低点（价差上限放宽到 LEFT_MAX_PCT）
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
            if abs(p1 - pl) > LEFT_TOL_ATR * atr:      # 水平带（ATR 口径，不用固定百分比）
                continue
            if base.pct_diff(p1, pl) > LEFT_MAX_PCT:   # 上限保险，避免跨大半个价格区间乱配
                continue
            if lj - li < 2:
                continue
            mid = lows[li + 1:lj]
            if len(mid) == 0 or float(np.nanmin(mid)) < min(p1, pl) - 0.8 * atr:
                continue      # 中间有更低的价 = 不是双底形状（允许 0.8 ATR 的假摔）
            lefts.append((li, p1))
        if not lefts:
            continue
        for li, p1 in lefts:                           # 由最早往最近试，最早能成立的即胜出
            zl, zh = min(p1, pl), max(p1, pl)
            bidx = None
            for k in range(lj + 1, i + 1):
                bp = min(float(lows[k]), float(closes[k]))
                mag = (zl - bp) / zl
                if BREAK_MIN_PCT <= mag <= BREAK_MAX_PCT:
                    bidx = k
                    break
            if bidx is None:
                continue
            cidx = None
            for k in range(bidx + 1, i + 1):
                if float(closes[k]) >= zh:
                    cidx = k
                    break
            if cidx is None or cidx - bidx > RECLAIM_BARS:
                continue
            found.append({'feet': [(li, p1), (lj, pl)], 'zone_low': zl, 'zone_high': zh,
                          'break_idx': bidx, 'reclaim_idx': cidx})
    if not found:
        return []
    # hit-first 的尝试顺序（用户 2026-11-10）：
    #   ① 脚对跨度最长的优先——跨度长 = 长时间底，确定性更强；
    #   ② 两脚价格越贴近越好（同一水平测两次）；
    #   ③ 其次才是翻回 / 破底 / 右脚更新。
    def _key(x):
        a, b = x['feet'][0][0], x['feet'][1][0]
        pl_, pr_ = x['feet'][0][1], x['feet'][1][1]
        ratio = abs(pl_ - pr_) / max(pl_, pr_)
        return (-(b - a), ratio, -x['reclaim_idx'], -x['break_idx'], -b)
    found.sort(key=_key)
    uniq, seen = [], set()
    for x in found:                      # pivot 邻域补候选会让同一对脚重复出现
        k3 = (x['feet'][0][0], x['feet'][1][0], x['break_idx'])
        if k3 in seen:
            continue
        seen.add(k3)
        uniq.append(x)
    return uniq


def find_base_all(d, i, atr):
    '''该日全部达标结构（已按 hit-first 顺序排好）。'''
    return find_base(d, i, atr)


def find_base_first(d, i, atr):
    '''只取第一个（旧单结构口径，观察名单 watch_long 用它）。'''
    c = find_base(d, i, atr)
    return c[0] if c else None


def stage_top(d: pd.DataFrame, after: int, i: int, atr: float, floor_idx: int = 0):
    """「阶段性见顶」= 破前高之后到今天的最高价，且其后确有回落 >= TOP_MIN_DROP_ATR。

    改掉的缺陷：原先要求它是个已走出右侧的局部高点，但用户的 SIRI 例子中
    见顶就是 2026-02-05（恰好是打破前高和趋势线那一天），右侧当时还没走出来 → 判不出。
    现在直接取推进段的最高点：top = argmax(High[after+1 .. i])，
    回落要求 = 该高点 − 其后的最低价 >= TOP_MIN_DROP_ATR × ATR。
    floor_idx：见顶下界（供 watch_long 传「翻回日」，默认 0 不改变原行为）。
    """
    highs = d['High'].astype(float).to_numpy()
    if after + 1 > i:
        return None
    seg = highs[after + 1:i + 1]
    if len(seg) == 0:
        return None
    j = int(after + 1 + int(np.nanargmax(seg)))
    if j >= i:                      # 最高点就是今天，还没开始回落
        return None
    after_h = highs[j + 1:i + 1]
    if len(after_h) == 0:
        return None
    if (float(highs[j]) - float(np.nanmin(after_h))) / atr < TOP_MIN_DROP_ATR:
        return None
    return j


def descending_channel(d: pd.DataFrame, i: int, atr: float):
    """下降趋势线：窗口最高高点 + 更低的高点；在 i 处贴近现价。返回含绝对索引 line_abs。"""
    lo_start = max(0, i - LOOKBACK)
    sub = d.iloc[lo_start:i + 1].reset_index(drop=True)
    n = len(sub)
    hi = sub['High'].astype(float).to_numpy()
    hp, _lp, _ = L2.leg_points(sub, n, atr)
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
    """上升支撑线（用户 2026-11-07）：**不看最近的上升低点，看长时间跨度的相对低点**，
    连线的触点越多越准。做法：取窗口内的长期相对低点（±ASC_TL_PIVOT_NBR 根内最低），
    枚举点对定正斜率直线，要求在**不同月份簇**里至少 ASC_TL_MIN_TOUCHES 个触点，
    且线今天在现价下方附近（支撑）。返回 {'m','line_now','touches','touch_months','top_i'} 或 None。
    """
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
            if m < 0.01 * atr:               # 必须是上升线
                continue
            line_now = pa + m * (i - ja)
            price_now = float(d['Low'].iloc[i])
            if flip:
                # 做空镜像：这条线在翻转帧上找的是「下降压力线」（真实口径），要在现价**上方**
                # 附近。守卫与 5% 容忍都跟着翻边：负价格下 line_now<=0 会把它整条判死（= 做空侧
                # 直接丢掉权重最高的 13 分水平），price*1.05 要写成 price*0.95 才是精确镜像。
                if line_now >= 0 or line_now > price_now * 0.95:
                    continue                 # 压力线应在价格上方（略允许刺穿）
            elif line_now <= 0 or line_now > price_now * 1.05:
                continue                     # 支撑线应在价格下方（略允许刺穿）
            if abs(line_now - price_now) / atr > ASC_TL_NEAR_ATR:
                continue
            tol = 1.5 * atr
            near = [(j, p) for (j, p) in pts if abs((pa + m * (j - ja)) - p) <= tol]
            if len(near) < ASC_TL_MIN_TOUCHES:
                continue
            months = {str(pd.Timestamp(d['Date'].iloc[j]).to_period('M')) for j, _ in near}
            if len(months) < 3:              # 触点必须散布在不同月份（同月挤一起不算）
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
    """翻回之后是否已「打破前高和趋势线」：**两条路任一成立即通过**（2026-11-10 用户确认保留此口径）。

    ① 收盘升破下降通道线（有下降通道时先试这条，命中就返回该日 —— 不必碰过前高）；
    ② 收盘升破「破底窗口内的最高点」win_hi（窗口 = 右脚前 LOOKBACK 根，容差 0.5%）。
    所以「只破通道线、win_hi 从未收盘破」也会通过：2026-11-10 run 42790746586 榜上 20 只里
    15 只属此类（ENVA win_hi 267.45、COF 228.14 均从未收盘破）。想收紧成只认②见 HANDOFF §5.12。

    flip=True（做空镜像）：在翻转帧上跑，win_hi 变成「窗口内最低点」，0.5% 容差要跟着翻边成
    *(1+0.005)，否则做空侧会比多头的镜像更严。
    """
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


# 做空镜像专用的风险标记**显示名**映射（判定逻辑在 risk_flags_at 里已 flip-aware，
# 这里只把名字换成镜像的那一面；R1/R3/R4/R8 四条本身对称，不改名）。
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
    """触发日当时的「质量风险标记」（只用触发日及之前的数据，不看未来）。

    2026-11-07 由 1,615 条历史信号回测得出：标记越少越好，0 个的组 69% 胜率 / 大亏 1%，
    4 个以上的组大亏率 20%。检验做了两重互验（按时间切、按标的切一半）方向都一致。
    返回 (命中标记数, 标记名列表, 各特征值 dict)。

    flip=True（做空镜像）：**阈值原值不动**，把方向敏感的读数按真实价格口径重算后取反，
    使「同一形态在两个方向上得到同一组标记」。具体做法见下面 flip 分支里的逐条注释。
    """
    C = d['Close'].astype(float).to_numpy()
    H = d['High'].astype(float).to_numpy()
    L = d['Low'].astype(float).to_numpy()
    V = d['Volume'].astype(float).to_numpy() if 'Volume' in d.columns else np.zeros(len(d))
    O = d['Open'].astype(float).to_numpy()
    if flip:
        # 本函数里 hi52/lo52、MA50、成交量、ATR 这些「绝对量」在翻转帧上不可比（价格在翻转帧
        # 里是负数）。先把价格列还原成真实正值（Volume/Date 不受影响），再只把**方向敏感**的
        # 读数取反（_sv）。多头路径不进这个分支 → 数值逐字节不变。
        C = -C
        H = -H
        L = -L
        O = -O

    def _sv(x):
        """方向敏感读数的镜像：多头原样返回；做空取反（阈值仍写多头原值 → 语义对称）。"""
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
        # R7：做空的「超买」= 真实超卖 → 镜像读数 = 100 − 真实 RSI（在翻转帧上直接算也是这个值）。
        rsi = (100.0 - rsi) if np.isfinite(rsi) else np.nan
    # R6：多头看「破底点到阶段顶这段涨了多少」；做空镜像 = 这段跌了多少（取反后为正）。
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
            # R10 / 全阴线：做空的「不利实体」= 回调段里的真实阳线 → 阴阳两桶对调。
            sgn = -sgn
        bear = body[sgn < 0]; bull = body[sgn > 0]
        if len(bear) and len(bull) and float(np.nanmean(bull)) > 0:
            bb = float(np.nanmean(bear) / np.nanmean(bull))
        elif len(bear) and not len(bull):
            all_bear = True                   # 回调段一根阳线都没有 → 后续按惩罚处理
    # R5：多头比「离 52 周高多远」；做空镜像比「离 52 周低多远」（取反后仍写成 < -20）。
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
        # 修掉的缺陷：原先写 np.isfinite(x or np.nan)，x 恰好等于 0.0 时会被当成缺失
        #（例：近 20 根成交量为 0 → vol_trend=0.0，本应命中 R3，却被跳过）。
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
    # 用户 2026-11-07 定案（折中）：R1/R4/R5/R8 与用户的选股口味冲突（会误杀 9/12 个手绘圈），
    # 这四条只作显示、不计入 nflag。
    # 2026-11-09 采纳「甲」：**R7_RSI偏高 也移到仅显示**。理由：强者回踩里 RSI>62 几乎是常态
    #（PLMR/SPOT/TGTX/SRAD/CPNG 五只全中它），而它本身在回测里没有杀伤；把它计入筛选会误杀
    # 用户认可、且手绘圈也认的形态。移出后（其余 5 条仍 ≤1）：圈 7→9/13、胜率不变 60%、
    # 大亏率 9%、最差仍 −33.2%；而直接放宽到 nflag≤2 会放进一批 50% 胜率、−43.7% 灾难样本。
    ACTIVE = ('R2_均线过陡', 'R3_量能萎缩', 'R6_前段涨幅过大', 'R9_近两月已大涨',
              'R10_回调阴线实体偏大')
    hit_names = [k for k in ACTIVE if names_all.get(k)]
    shown = [k for k, v in names_all.items() if v]
    if flip:
        # 做空镜像下这六条的**判定语义**已经翻过来了（均线向下、离 52 周低点太远、
        # 前段是跌、近两月已大跌、回调里是阳线、RSI 偏低）。键名不改（ACTIVE 仍按原键取），
        # 只把写进结果的显示名换成对应的那一面，免得报告里挂着一个反着的名字。
        hit_names = [FLIP_FLAG_NAME.get(k, k) for k in hit_names]
        shown = [FLIP_FLAG_NAME.get(k, k) for k in shown]
    vals['_flags_all'] = shown
    return len(hit_names), hit_names, vals


def _raw_row_of(df: pd.DataFrame, date_str: str, fallback: int) -> int:
    """把 trigger_date 反查回**调用方那份 df** 的行位置（日期重复时取最后一次；查不到退回 fallback）。"""
    if 'Date' not in df.columns:
        return fallback
    try:
        target = pd.Timestamp(str(date_str)).normalize()
    except (ValueError, TypeError):
        return fallback
    col = pd.to_datetime(df['Date'], errors='coerce')
    mask = (col.dt.normalize() == target).to_numpy()
    pos = np.flatnonzero(mask)
    return int(pos[-1]) if len(pos) else fallback


def scan_retest_history(symbol: str, df: pd.DataFrame, min_bars: int = 120,
                        dedup_within: int = 15) -> list:
    """走完整段历史，把**每一个**成立过的触发日都列出来（供回测/复盘）。

    与 scan_retest_long 同一套判定，只是把「观察窗右端」逐日往前推。
    同一段结构里连续几天都会触发，故用 dedup_within（N 根内同一 zone_kind 只留第一次
    = 最早触发那天，也就是价格第一次碰到水平的那天）。
    返回按触发日升序的 list[dict]，每条多两个字段：
      trigger_index       触发日在**传进来的这份 df** 里的行位置（回测按这个位置去 df 的
                          Open/Close 数组取前向收益，所以必须是原始那份的行位置）
      bars_to_last        距数据末端还有几根（回测时用来判断前向数据够不够）
    """
    out = []
    n = len(df)
    # 2026-11-11 补（同一类「会出错但不报错」，review 没点出但实测到了）：
    #   调用方若忘记 parse_dates(['Date'])，D.iloc[k] 拿到的是 str，
    #   下游 D.iloc[k].date() 会抛 AttributeError，而下面的 except 把它吞掉，
    #   结果整只股票一条信号都没有、也不报错（SIRI 实测 359 根里 171 根这样被吞）。
    #   ① 这里把 Date 统一成 datetime（本来就是 datetime 时是 no-op，不影响结果）；
    #   ② 被吞掉的异常计数写一行 stderr，不再静默。
    if 'Date' in df.columns and not pd.api.types.is_datetime64_any_dtype(df['Date']):
        df = df.copy()
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    nerr, first_err = 0, None
    seen_sig = set()      # 按「结构签名」去重：同一段破底翻只留第一次触发
    last_k, last_kind = -10**9, None
    for i in range(min_bars, n):
        try:
            # 2026-11-11：去掉多余的 reset_index —— scan_retest_long 内部第一件事就是
            # dropna(subset=[OHLC]).reset_index(drop=True)，外面这次 reset 等于每根 bar
            # 多复制一份整表（n 根历史 → 白做多 n-min_bars 次全表拷贝）。
            r = scan_retest_long(symbol, df.iloc[:i + 1])
        except Exception as exc:
            nerr += 1
            if first_err is None:
                first_err = '%r' % (exc,)
            continue
        if not r:
            continue
        k = int(r['trigger_idx'])
        kind = r['zone_kind']
        # 修掉的缺陷（2026-11-07 探针实测）：原来只按 zone_kind 去重，同一段结构会因命中
        # 不同水平（fib618 / chip_mid / chip_top…）被重复计入回测，导致样本虚高
        # （v6 1,070 行里有 699 行属于重复结构）。现按结构签名去重。
        sig = (r['break_date'], r['bottom_left'], r['bottom_right'], r['stage_top_date'])
        if sig in seen_sig:
            continue
        if k == last_k and kind == last_kind:
            continue
        if (k - last_k) <= dedup_within and kind == last_kind and last_k >= 0:
            continue
        seen_sig.add(sig)
        last_k, last_kind = k, kind
        # 修（2026-11-11 第三轮 review · 潜在错位）：上面的 k = r['trigger_idx'] 是
        # scan_retest_long 内部 **dropna(OHLC).reset_index 之后那份表** 的行号（去重用它在
        # 清洗口径下前后一致，没问题）；但原来把它直接写进 trigger_index/bars_to_last，
        # 而 trigger_index 的下游（examples/backtest_history.py）拿它去**调用方那份原始 df**
        # 的 Open/Close 数组按位置取前向收益。两份表只在「没有任何一根 bar 的 OHLC 缺失」
        # 时才等价 —— 只要有一份 NaN，整段索引就前移一位以上，取到的是别的日期的收益，
        # 且不报错（现有 57 只 history CSV 实测无 NaN，所以历史上没受影响；这是保险）。
        # 现在用 trigger_date 反查原始那份 df 的行位置，查不到才退回清洗口径的 k。
        k_raw = _raw_row_of(df, r['trigger_date'], k)
        r['trigger_index'] = k_raw
        r['bars_to_last'] = n - 1 - k_raw
        r['structure_sig'] = sig
        out.append(r)
    if nerr:
        # 不改变返回值（仍只返回成立的结构），但把「静默跳过」这件事说出来。
        sys.stderr.write('[scan_retest_history] %s：%d/%d 根 bar 抛异常被跳过；首例 %s\n'
                         % (symbol, nerr, max(1, n - min_bars), (first_err or '')[:120]))
    return out


# ===================== 做空镜像（2026-11-11 用户：「把做空的镜像也做出来」）=====================
# 做法：把 OHLC 上下翻转（Open/Close 取负、High=-Low、Low=-High；Date/Volume 原样），
#       在翻转帧上跑**同一套多头判定**，最后把输出里的价格取负还原成真实口径。
# 这样阈值、权重、共振、S1 加分全部沿用多头原值，不存在第二套逻辑；实测逐函数核对后，
# 只有下面这几处「乘以价格的容差 / 判正负价的守卫」在负价帧上会走偏，已加 flip 分支
# 改成对称写法：ascending_channel、flat_region_before、prior_break_exists、
# _eval_base 的 MAX_DROP_FROM_TOP、too_deep（2026-11-13 补：它自己不碰符号，但必须把 flip
# 透传给 flat_region_before，否则做空侧「跌破太多」这道硬闸门整段空转）；
# 外加 risk_flags_at 的方向敏感读数、line_scan.volume_profile_zone 的 width_pct 分母。
# 其余（ATR、find_base、stage_top、prior_up_leg、通道几何、fib、base_span_pos
# 的 pos→1-pos、RSI→100-RSI、阴阳实体比）在纯取负下自动等价于镜像，已逐个验证。
SHORT_MIRROR = os.environ.get('HERMES_SCAN_SHORT_MIRROR', '1').strip().lower() not in ('0', 'off', 'no', 'false', '')
# 输出里「是价格」的字段：做空行取负。注意 atr / flat_height / flat_pen_pct 是幅度或百分比，不取负。
# 末尾三个（vp_mid / zone_lo / zone_hi）是 line_scan.volume_profile_zone 那套字段的**兜底**：
# 现在 retest_scan 的行里没有它们（筹码区只出 chip_mid/chip_top/chip_lo），所以这行是 no-op；
# 万一以后把它们透传到行里，不用取负的漏洞就不会出现（fix.txt 第 4 条：代码事实成立、
# 线上无落点）。vp_width_pct 是百分比，不进这个表。
MIRROR_PRICE_KEYS = ('price', 'zone_level', 'stage_top', 'fib618', 'trendline_now',
                     'zone_low', 'zone_high', 'stop', 'target_618', 'target_full', 'target_zone',
                      'last_close',
                     'prior_high_level', 'chip_mid', 'chip_top', 'chip_lo', 'flat_lo', 'flat_hi',
                     'vp_mid', 'zone_lo', 'zone_hi')
# 取负之后上下沿要对调（镜像把上下沿互换）：
MIRROR_SWAP_KEYS = (('zone_low', 'zone_high'), ('chip_top', 'chip_lo'), ('flat_lo', 'flat_hi'),
                    ('zone_hi', 'zone_lo'))
# 水平名在镜像帧上是反着叫的，报告里按真实方向改名（**分数与共振计数不变**）：
MIRROR_LEVEL_NAME = {'prior_high': 'prior_low', 'chip_top': 'chip_bottom', 'flat_top': 'flat_bottom',
                     'asc_trendline': 'desc_trendline'}


def mirror_bars(d: pd.DataFrame) -> pd.DataFrame:
    """上下翻转：收/开取负，高低互换后取负。Date/Volume 不动（成交量与方向无关）。"""
    m = d.copy()
    hi = m['High'].astype(float).to_numpy()
    lo = m['Low'].astype(float).to_numpy()
    m['Open'] = -m['Open'].astype(float)
    m['Close'] = -m['Close'].astype(float)
    m['High'] = -lo
    m['Low'] = -hi
    return m


def _unmirror_row(row: dict) -> dict:
    """把镜像帧上的结果还原成真实（未翻转）价格口径，并把水平名改成做空读法。"""
    r = dict(row)
    for k in MIRROR_PRICE_KEYS:
        v = r.get(k)
        if v is not None:
            r[k] = -float(v)
    for a, b in MIRROR_SWAP_KEYS:
        va, vb = r.get(a), r.get(b)
        if va is not None and vb is not None:
            r[a], r[b] = vb, va            # 都已取负 → 对调才是「真实下沿 / 真实上沿」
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


def _scan_on_clean(symbol: str, d: pd.DataFrame, flip: bool = False, liq_df=None) -> dict | None:
    """d 已 dropna/reset_index。flip=True 表示 d 是镜像帧。"""
    d = d.copy()
    n = len(d); i = n - 1
    atr = v1.atr_of(d, 20)
    if not atr or atr <= 0:
        return None
    # 与「用哪一对脚」无关的量只算一次（否则每个候选都要重跑 300 根的上升线枚举）
    ch = descending_channel(d, i, atr)
    asc = ascending_channel(d, i, atr, flip=flip)
    zp = None
    try:
        zp = L2.volume_profile_zone(d, i, flip=flip)
    except Exception:
        zp = None
    for bs in find_base(d, i, atr)[:MAX_BASE_CANDIDATES]:
        r = _eval_base(symbol, d, i, atr, ch, asc, zp, bs, flip=flip, liq_df=liq_df)
        if r:
            return r
    return None


def scan_retest_long(symbol: str, df: pd.DataFrame) -> dict | None:
    d = df.dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(d) < 120:
        return None
    return _scan_on_clean(symbol, d)


def scan_retest_short(symbol: str, df: pd.DataFrame) -> dict | None:
    """做空镜像：同一套判定在上下翻转的 K 线上跑，结果取负还原。阈值与权重不改。"""
    d = df.dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(d) < 120:
        return None
    return _scan_on_clean(symbol, mirror_bars(d), flip=True, liq_df=d)


def _eval_base(symbol: str, d, i, atr, ch, asc, zp, bs, flip: bool = False, liq_df=None):
    '''在「给定这一对脚」的前提下走完整判定；不成立返回 None。

    flip=True（做空镜像）：此时 d 是**翻转帧**（Open/Close 取负、High=-Low、Low=-High，
    Date/Volume 原样）。判定流程、阈值与打分权重**全部沿用多头原值**，只在符号敏感的地方
    改成对称写法：prior_break_exists / flat_region_before / ascending_channel 三处调用点
    传 flip，加上下面的 MAX_DROP_FROM_TOP 乘数；返回前经 _unmirror_row 还原成真实价格口径。
    liq_df：真实帧，只给 add_liquidity_band_to_windows 用（流动性带按成交额分档，
    翻转帧上 Close 是负数 → 金额会算成负数，带位判错、两带榜单会把做空行全丢掉）。
    多头路径 flip 恒为 False → 行为与改动前逐字节一致。
    '''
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
    # 猎人 F9 口径的回踩深度（2026-11-17）：早算一次，因为**要参与加分**（见下面 score 段），
    # 禁区 / 2B / 打钱目标 / R:R 这些仍只测量，留在行装配前算。
    pb_depth, pb_band = hunt_pb_depth(d, top, i, leg_high, leg_low)
    pb_bars_ratio = round((i - top) / max(top - int(bs['break_idx']), 1), 2)
    # ---- 支撑水平（2026-11-07 两处口径修正 + 新增上升线）----
    #   ① 筹码密集箱体：中轴与上沿算**同一个水平**（同一箱体的两条边，旧版算两个 → confluence 虚增）
    #   ② 箱体必须「从上方回落触及」：命中前 N 根内最高价须在该水平上方 ≥CHIP_FROM_ABOVE_ATR×ATR，
    #      否则只是"价格本来就在宽箱体内"，天天都算命中（实测信号从 713 暴涨到 1,786 的主因）
    #   ③ 下降趋势线**不再当回踩支撑**（用户：支撑力弱；回测 trendline 触发 49% 胜率/平均 −0.6%），
    #      改为只看"是否已打破下降趋势线"加分（见 score 段）
    #   ④ 新增上升支撑线：连长期相对低点、触点跨月、越多越准（用户 PLUR 例子）
    flat = flat_region_before(d, bs['break_idx'], flip=flip)
    levels = {}
    if zp:
        levels['chip_mid'] = zp['mid']
        levels['chip_top'] = zp['hi']
    if flat:
        # 横向区上沿：回踩落在这里算命中，并参与「同时命中」共振
        levels['flat_top'] = flat['hi']
    levels['fib618'] = fib618
    levels['prior_high'] = leg_high          # 注意：这是**本段见顶价**（=stage_top），不是破底前的真前高
    if asc:
        levels['asc_trendline'] = asc['line_now']
    HIGHW = d['High'].astype(float).to_numpy()

    def was_above(k: int, z: float) -> bool:
        s0 = max(0, k - CHIP_LOOKBACK)
        return k > s0 and float(np.nanmax(HIGHW[s0:k])) >= z + CHIP_FROM_ABOVE_ATR * atr
    hit = None
    _px_now = float(d['Close'].astype(float).to_numpy()[i])
    if _px_now < bs['zone_high'] - FLIP_HOLD_ATR * atr:
        # 用户 2026-11-09：名单里一批「翻回其实已经失守、还在下跌」的（AAON/EQT/DOCN/PL/SNDK/AXON/
        # AAOI/AMAT/POWL/SANM/ONTO/ORCL/NFG/SNX/PTEN…）不该进。判据：今天收盘离翻回位（底区高沿）太远。
        return None
    # 镜像：这条是「现价离阶段顶不能超过 MAX_DROP_FROM_TOP」的比例判据，负价格帧上乘数必须
    # 从 (1-0.25) 翻成 (1+0.25)：F 帧 leg_high = −(真实阶段底)，条件等价于「真实现价高于
    # 阶段底 25% 以上就剔除」——与多头「低于阶段顶 25% 以上就剔除」逐格对称。
    _drop_mult = (1.0 + MAX_DROP_FROM_TOP) if flip else (1.0 - MAX_DROP_FROM_TOP)
    if top is not None and _px_now < leg_high * _drop_mult:
        # 用户 2026-11-09：名单里一批「见顶后已经跌掉一大截、还在下跌」的（PTGX/AAON/EQT/DOCN/PL/SNDK/
        # AXON/SPXC/AMAT/POWL/SANM/ORCL…）不该进。判据：现价比阶段性见顶价低超过 MAX_DROP_FROM_TOP。
        return None
    # 2026-11-08 用户：见顶后到水平的时间不设限制（回调有时很久，重点是「到位」）。
    # 原来这里用 RECENT_TRIGGER=8 根，会把晚到的回踩全部判不成立 → 现改为向后一直找到 top。
    k_floor = top + 1 if TRIGGER_MAX_AGE <= 0 else max(top + 1, i - TRIGGER_MAX_AGE)
    for k in range(i, k_floor - 1, -1):
        lv = float(d['Low'].iloc[k])
        near_all, near_tight = [], []
        CLOSES = d['Close'].astype(float).to_numpy()
        now_c = float(CLOSES[i])
        for kind, z in levels.items():
            if abs(lv - z) / atr > NEAR_ZONE_ATR:
                continue
            if (kind.startswith('chip') or kind == 'flat_top') and not was_above(k, z):
                continue                      # 箱体：必须是回落触及
            # 支撑必须**仍然成立**：今天的收盘不能已经跌穿该水平超过 SUPPORT_BROKEN_ATR×ATR。
            # 修掉的缺陷：距离用 abs()，分不清在水平上方还是下方，于是价格已在支撑下方 2 个 ATR
            #（= 支撑已破、该结构作废）也会被当成回踩候选（2026-11-08 实跑 NFG 案例）。
            if now_c < z - SUPPORT_BROKEN_ATR * atr:
                continue
            dist = abs(lv - z) / atr
            near_all.append((dist, kind, z))
            if dist <= ZONE_ATR:
                near_tight.append((dist, kind, z))
        pool = near_tight or near_all
        if pool and pool[0][0] > HIT_MAX_DIST_ATR:
            continue          # 最近的水平也超过 HIT_MAX_DIST_ATR → 没真到位
        if pool:
            pool.sort()
            dist, kind, z = pool[0]
            hit = {'k': k, 'zone': z, 'kind': kind, 'dist': dist, 'tight': bool(near_tight),
                   # 同时命中：当天最低价离多个支撑水平都在带内（confluence）
                   'hits': sorted([(dd, kk) for dd, kk, _ in pool], key=lambda x: x[0])}
            break
    if not hit:
        return None
    deep = too_deep(d, i, hit['k'], top, bs['break_idx'], leg_high, leg_low, atr, flip=flip)
    if deep:
        return None
    # ---- 质量预筛（用户 2026-11-07 采纳）：10 条风险标记，只留 nflag <= NFLAG_MAX ----
    #      回测（1,615 条，按时间切与按标的切两重互验）：nflag<=1 胜率 60% / 大亏 5%，
    #      nflag>=4 大亏率 20%。标记一律在**触发那根**上算，与回测口径一致。
    nflag, flag_names, flag_vals = risk_flags_at(d, int(hit['k']), bs, top, atr, int(hit['k']),
                                                 flip=flip)
    if nflag > NFLAG_MAX:
        return None
    # ---- 双均线口径的测量字段（2026-11-18：**不进分、不做淘汰**，只有 200 天线那两条加分开关
    #      默认 0 = 关；见常量块里的读数）。用真实帧算，镜像帧上 200 天线与斜率符号不可比。----
    _ma = ma_overlay_fields(liq_df if liq_df is not None else d, int(hit['k']), atr, flip=flip)
    D = d['Date']
    # 排序（2026-11-07 批次 B：权重改按回测实测强度，箱体降到 0.618 之下）
    #   实测（1,600+ 信号）：asc_trendline 61%/+4.0% > fib618 58%/+2.4% > chip 54~55% > prior_high 51%
    #   下降趋势线：回踩不给分（支撑力弱，实测 49%/−0.6%），只有「已打破」作结构确认加分
    LEVEL_W = {'asc_trendline': 13.0, 'fib618': 10.0, 'flat_top': 10.0,
               'chip_mid': 7.0, 'chip_top': 7.0, 'prior_high': 5.0}
    CONF_BONUS = {1: 0.0, 2: 10.0, 3: 16.0, 4: 22.0, 5: 28.0}
    score = 25.0
    prox = (1.0 if hit['dist'] <= 0.3 else 0.8 if hit['dist'] <= 0.6
            else 0.6 if hit['dist'] <= 0.9 else 0.4 if hit['dist'] <= 1.2 else 0.2)
    conf = [kk for dd, kk in hit['hits'] if dd <= ZONE_ATR]
    for a, b in (('chip_mid', 'chip_top'),):
        if a in conf and b in conf:
            conf.remove(b)                     # 同一箱体的两条边 → 只计一次
    score += sum(LEVEL_W.get(kk, 4.0) for kk in conf) * prox
    score += CONF_BONUS.get(min(len(conf), 5), 0.0)
    if asc:                                    # 上升支撑线：触点跨越多，越准 → 分越高
        score += (8.0 if asc['touch_months'] >= 4 else 5.0 if asc['touch_months'] == 3 else 2.0)
    if ch is not None:                         # 打破下降趋势线 = 结构确认（不是回踩支撑）
        closes_ = d['Close'].astype(float).to_numpy()
        brs = [j for j in range(max(bs['reclaim_idx'], 0), i + 1)
               if closes_[j] > float(ch['line_abs'][j])]
        if brs:
            score += 8.0 if (i - brs[-1]) <= 30 else 3.0
    if flat:
        # 破底是否真的「打破了一个横向区」：跌破处要比区下沿再深 5% 以上（相对区高）
        deep_low = float(np.nanmin(d['Low'].iloc[bs['break_idx']:i + 1]))
        pen = (float(flat['lo']) - deep_low) / max(flat['height'], 1e-9) * 100.0
        if pen > 5.0:
            score += 10.0                     # 打破横向区（用户：理应加分，且已计入同时命中）
        else:
            score += 4.0                      # 只算擦过区下沿
        flat_pen_pct = round(pen, 1)
    else:
        flat_pen_pct = None
    # 回调段内部「阴线实体 / 阳线实体」（用户 2026-11-07 口径修正后有效的版本）：
    #   回测 1,018 条，比值最低组胜率 62% → 最高组 50%，四个切分方向一致（Spearman 均为负）。
    bbv = flag_vals.get('bear_bull_body')
    if bbv is not None and np.isfinite(bbv):
        score += 8.0 if bbv <= 1.0 else (4.0 if bbv <= 1.6 else 0.0)
    elif flag_vals.get('all_bear_pullback'):
        if ALL_BEAR_MODE == 'penalty':
            score -= 8.0                       # 用户 2026-11-08 要求扣分（回测与此相反，见 ALL_BEAR_MODE 注释）
        elif ALL_BEAR_MODE == 'bonus':
            score += 6.0                       # 回测口径：全阴线回调反而更好
    age = i - int(hit['k'])
    score += (6.0 if age <= 5 else 3.0 if age <= 15 else 0.0 if age <= 30
              else -8.0 if age <= 60 else -14.0)   # 到位但很旧的信号要扣分
    # ---- 底部时长 / 位置 / 组合加分（2026-11-11 用户定案：只加到分数，**不进 conf**）----
    #      conf 与 CONF_BONUS 在这之后不再改动 → hit_levels / hit_confluence 保持原口径。
    base_span, base_pos, n_ref_bars = base_span_pos(d, bs['feet'], int(hit['k']))
    bump_s = span_bump(base_span)
    bump_p = pos_bump(base_pos)
    bump_x = combo_bump(base_span, base_pos)
    score += bump_s + bump_p + bump_x
    # ---- 回踩够深加分（2026-11-17 用户定案 §5.34：pb_depth ≥ 0.618 → +PB_DEPTH_BONUS）----
    #      与 base_span/pos 那批同样处理：**只加到分数，不进 conf、不改触发**。
    if pb_depth is not None and pb_depth >= HUNT_DEPTH_GOOD_LO:
        score += PB_DEPTH_BONUS
    # ---- 做空 ∧ 200 天线加分（2026-11-18 用户提的规则，**默认关**：0/0；读数见常量块注释）----
    if flip and _ma.get('sma200_dist_atr') is not None and _ma['sma200_dist_atr'] < 0:
        if S200_SHORT_BELOW_BONUS:
            score += S200_SHORT_BELOW_BONUS
        if S200_SHORT_NEAR_BONUS and abs(_ma['sma200_dist_atr']) <= S200_NEAR_ATR:
            score += S200_SHORT_NEAR_BONUS
    # ---- 做空 ∧「第 N 次回抽接近 200 天线」扣分（2026-11-18 晚用户定案：减法版；0.0 = 整条关）----
    #      只在做空侧（flip）生效；判定用的是真实帧（镜像帧上价格取过负，接近关系会反过来）。
    #      注意：这是**分数**处理，不是结构性作废 —— 与 too_deep / LEG_MIN_ATR 不同，它不否决判定。
    s200_touch = None
    if flip:
        _real_touch = liq_df if liq_df is not None else d
        s200_touch = s200_touch_count(_real_touch, int(hit['k']), flip=(liq_df is None))
        if s200_touch is not None and s200_touch >= S200_TOUCH_PENALTY_FROM and S200_TOUCH_PENALTY:
            score += S200_TOUCH_PENALTY
    # ---- 「腿高」硬门槛（2026-11-18 用户定案：开 leg_atr ≥ 2.0）----
    #      本段 leg 高度 = stage_top − leg_low（= fib618 与 stage_top 换算是同一个量：
    #      fib618 = stage_top − FIB×leg → leg = (stage_top − fib618)/FIB）。
    #      低于 LEG_MIN_ATR 个 ATR → 这段根本没有像样的行情，回踩/回抽是在量噪声，不做。
    #      依据：run 44092117252 的 7,596 条历史回放（多 3,157 / 空 4,439）里，
    #      leg_atr<2.0 只有 73/2,235（多）与 52/3,437（空）；线上那次 40 档中最小的是 XEL 1.27
    #      （leg 只有 1.94 美元 = 1.27 ATR，回抽 133% 穿过起点，止损就是当日最高价），次小 PRMB 1.80。
    #      ⚠ 同时记下反证：这批「碎腿」在百分比收益口径上**不是**更差（多头 leg<2.5 59.2%/+4.07%
    #        vs 44.0%/−0.55%，p<0.0001），按 R 归一后优势才消失（+0.028R vs +0.049R）→
    #        这条是「可交易性」门槛，不是「历史胜率」门槛。LEG_MIN_ATR = 0 即整条关掉。
    leg_atr = (float(leg_high) - float(leg_low)) / atr
    if LEG_MIN_ATR and leg_atr < LEG_MIN_ATR:
        return None
    # ---- 入榜下限不在这里（2026-11-18 改）：分数/共振的下限由 run_scan.sh 聚合段在切前十
    #      之前过滤（读 get_list_filters()），这样候选池 / Excel 明细 / 回测样本都还是全量。
    # ---- 回调段速度 vs 前面上涨段速度、回调段量能（2026-11-07 新增，**先不进分数**）
    #      用户假设：回调慢=有减速迹象=好；回调缩量=好。先当独立特征跑回测，验证后再决定权重。
    closes_all = d['Close'].astype(float).to_numpy()
    seg = [s for s in ((bs['break_idx'], top, 'leg'), (top, hit['k'], 'pull')) if s[1] > s[0] >= 0]
    spd = {}
    for a0, b0, nm in seg:
        span = b0 - a0
        if span <= 0:
            continue
        a1 = max(a0, b0 - SPEED_WINDOW)               # 用近 N 根窗口，避免早期横盘稀释斜率
        dp = closes_all[b0] - closes_all[a1]
        spd[nm] = abs(dp) / (b0 - a1) / atr if b0 > a1 else 0.0
    up_spd, pull_spd = spd.get('leg', 0.0), spd.get('pull', 0.0)
    speed_ratio = round(pull_spd / up_spd, 2) if up_spd > 0 else None   # <1 = 回调比上涨慢（减速）
    vols_all = d['Volume'].astype(float).to_numpy() if 'Volume' in d.columns else None
    vol_ratio = None
    if vols_all is not None:
        pa = [x for x in vols_all[top + 1:hit['k'] + 1] if np.isfinite(x) and x > 0]
        ua = [x for x in vols_all[max(0, bs['break_idx']):top + 1] if np.isfinite(x) and x > 0]
        la = [x for x in vols_all[max(0, i - 60):i + 1] if np.isfinite(x) and x > 0]
        if pa and ua:
            vol_ratio = round(float(np.mean(pa)) / float(np.mean(ua)), 2)   # <1 = 回调段缩量
        if pa and la:
            pull_vol_vs_60d = round(float(np.mean(pa)) / float(np.mean(la)), 2)
        else:
            pull_vol_vs_60d = None
    else:
        pull_vol_vs_60d = None
    stop = float(min(bs['zone_low'], np.nanmin(d['Low'].iloc[bs['break_idx']:i + 1])))
    rng = float(d['High'].iloc[hit['k']]) - stop
    # ---- 猎人口径的描述字段（2026-11-17：**只测量、不进 conf、不进分数、不做淘汰**）----
    #   同源对照的依据写在 README 2026-11-17 那节；pb_depth/pb_bars_ratio/rr_* 是比值，flip 不变；
    #   target_zone 是帧内价格 → 已进 MIRROR_PRICE_KEYS 由 _unmirror_row 还原。
    px_i = float(d['Close'].astype(float).to_numpy()[i])
    _fzs = forbidden_zones(d, i)
    fz_same, fz_opp, fz_dist, fz_age = fz_stats(_fzs, float(d['Low'].iloc[hit['k']]))
    _b2b = pre_fake_break(d, int(bs['break_idx']), i, atr)
    _tz = hunt_target_zone(levels, px_i, atr)
    # ---- 管线契约：run_scan.sh 聚合段按 _sort_* 排序、按 做多/做空 分流；
    #      clone_row_for_liquidity_band 需要 recent_windows 里带 liquidity_band，
    #      否则候选会被流动性分组步骤全部丢掉（报告变空表）。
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
            windows = base.build_recent_windows(d, pts, bullish=True)
            # 流动性带按「近 20 日平均成交额」分档：公式是 Close×Volume，必须用**真实**价格。
            # 镜像帧上 Close 为负 → 成交额算成负数 → 带位判错 → 两带榜单会把做空行全部丢掉，
            # 所以这里传真实帧 liq_df（两帧的行位置与日期完全一致，只有价格符号不同）。
            windows = base.add_liquidity_band_to_windows(
                liq_df if liq_df is not None else d, windows) or windows
    except Exception:
        windows = []
    pullback_dt = pd.Timestamp(windows[-1]['representative_date']) if windows else trig_dt
    if flip:
        # 触发那根的区间：镜像帧 High = −真实Low、Low = −真实High → 取负并对调才是真实区间。
        zone_text = '%.2f-%.2f' % (-float(d['High'].iloc[hit['k']]), -float(d['Low'].iloc[hit['k']]))
    else:
        zone_text = '%.2f-%.2f' % (float(d['Low'].iloc[hit['k']]), float(d['High'].iloc[hit['k']]))
    row = {'symbol': symbol,
            'pattern': '破底翻回踩提醒' if not flip else '破顶翻回抽提醒（做空镜像）',
            'direction': '做多' if not flip else '做空',
            'zone': zone_text,
            'event_date': event_dt.strftime('%Y-%m-%d'),
            'confirm_date': confirm_dt.strftime('%Y-%m-%d'),
            'pullback_date': pullback_dt.strftime('%Y-%m-%d'),
            'price': round(float(d['Close'].iloc[i]), 2),
            'volume_feature': '缩量整理' if hit['tight'] else '量平/放量',
            # 修（2026-11-11 第三轮 review · 死代码）：条件原来写 hit['kind'] == 'trendline'，
            # 但 levels 里的键只有 chip_mid / chip_top / flat_top / fib618 / prior_high /
            # asc_trendline —— 2026-11-07 把「下降趋势线当支撑」撤掉后 'trendline' 这个取值
            # 就不存在了，条件恒 False，这个字段永远等于「破线收回」。
            # 后半 '+假摔' 同样是死的：too_deep 为真时在上面已经 return None，
            # 能走到这一行的 deep 必为假。
            # 现按现存键判定：踩的是上升通道下轨且没破（SUPPORT_BROKEN 已排除破线）→ 踩线未破。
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
            'trendline_now': None if not ch else round(float(ch['line_now']), 4),
            'trendline_top_date': None if not ch else str(D.iloc[ch['top_i']].date()),
            'atr': round(atr, 4),
            'hit_levels': '+'.join(conf), 'hit_confluence': len(conf),
            # 底部时长/位置（加分依据；不进共振，所以 conf 计数不变）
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
            # 口径：今收 ≥ **破底日前一根的高点**（不是"收复真前高"，Excel 表头已按此写明）
            'reclaimed_prior_high': bool(float(d['Close'].iloc[i]) >= float(d['High'].iloc[max(0, int(pb) - 1)])),
            'stop': round(stop, 4),
            'target_618': round(float(d['Close'].iloc[i]) + 0.618 * rng, 4),
            'target_full': round(float(d['Close'].iloc[i]) + rng, 4),
            # 猎人口径（2026-11-17 新增，描述性；不参与分数、不参与淘汰、暂时不进 Excel/榜单列）
            'pb_depth': pb_depth, 'pb_band': pb_band, 'pb_bars_ratio': pb_bars_ratio,
            # 本段腿高 ÷ ATR（2026-11-18：既是 LEG_MIN_ATR 门槛的依据，也进字段供榜单/明细显示）
            'leg_atr': _roundv(leg_atr, 2),
            # 双均线口径测量（2026-11-18：只描述，不进分；200 天线那两条加分开关默认 0）
            'ma_spread_pct': _ma['ma_spread_pct'], 'ded_headroom_20': _ma['ded_headroom_20'],
            'ded_headroom_60': _ma['ded_headroom_60'], 'ded_below_frac_20': _ma['ded_below_frac_20'],
            'clock_band': _ma['clock_band'], 'clock_g250': _ma['clock_g250'],
            'px_vs_sma200_pct': _ma['px_vs_sma200_pct'], 'sma200_dist_atr': _ma['sma200_dist_atr'],
            # 2026-11-18 晚：做空侧「第几次回抽接近 200 天线」（S200_TOUCH_PENALTY 从第 3 次起扣分）
            's200_touch_count': s200_touch,
            'fz_same_touch': int(fz_same), 'fz_opp_touch': int(fz_opp),
            'fz_dist_zone': fz_dist, 'fz_age_bars': fz_age,
            'pre_2b_bars': None if _b2b is None else int(i - _b2b),
            'target_zone': None if _tz is None else round(_tz, 4),
            'rr_ext618': hunt_rr(px_i, stop, px_i + 0.618 * rng),
            'rr_ext100': hunt_rr(px_i, stop, px_i + rng),
            'rr_money_zone': hunt_rr(px_i, stop, _tz),
            'last_close': round(float(d['Close'].iloc[i]), 4), 'score': round(score, 1)}
    if flip:
        # 判定与打分都在镜像帧上算完后，把输出还原成真实价格口径（见 _unmirror_row）。
        return _unmirror_row(row)
    return row


# ---- 猎人口径的测量函数（2026-11-17；只算描述字段，不参与判定/分数）----
def hunt_pb_depth(d: pd.DataFrame, top: int, i: int, leg_high: float, leg_low: float):
    '''回踩深度（猎人口径）=（见顶价 − 见顶后到今天的最低 Low）/（见顶价 − 本段 leg 低点）。
    分子分母在镜像帧上会一起取负 → **比值对 flip 不变**，做空侧直接就是「反弹占整段的比例」，
    所以这两个字段不进 MIRROR_PRICE_KEYS。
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
    '''禁区探测器（2026-11-17 晚改成**全相对**版，按用户口径）。
    用户原话：「禁区其实就是一个小阳或小阴或十字星，后面跟着一根大阳或大阴，大小是相对前面一段
    横行的阴阳烛，而不是一个绝对的尺寸，出现后，后面接着一段比较大的上涨或下跌」。
    三步判据（基准全是**停位段自身**阴阳烛的中位实体 mb / 中位振幅 mr，没有任何 ATR／绝对百分比）：
      ① 停位段：连续 FZ_AREA_MIN..FZ_AREA_MAX 根小阴阳烛，段内每根实体 ≤FZ_SMALL_BODY×mb，
         段内总高低区间 ≤FZ_FLAT_SPAN×mr（横得住）；
      ② 紧跟一根大阴阳烛：实体 ≥FZ_BIG_BODY×mb 且 振幅 ≥FZ_BIG_RANGE×mr；
      ③ 大阴阳烛之后 FZ_FOLLOW_BARS 根内，同向位移 ≥FZ_FOLLOW×mr（「接了一段比较大的上涨/下跌」）。
    禁区 = 停位段的 [最低 Low, 最高 High]；触区带与失效都用 **FZ_TOL_AREA×区高**（还是相对值）。
    ⚠ 停位段取「最短成立」的那一段（离大阴阳烛最近的那一段横行）。
    镜像帧上实体方向会自然翻转 → 调用侧一律 want_up=True 就是「同向」，做空不需要另写一套。
    返回 [{'kind','lo','hi','height','mb','mr','created_i','age','expired'}...]。'''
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
                continue                                   # 段内必须都是「小」阴阳烛/十字星
            if (max(H[q] for q in seg) - min(L[q] for q in seg)) > FZ_FLAT_SPAN * mr:
                continue                                   # 段要横得住（相对自身波幅）
            if body_j < FZ_BIG_BODY * mb or rng_j < FZ_BIG_RANGE * mr:
                continue                                   # 大阴阳烛要相对大
            tgt = FZ_FOLLOW * mr
            ext = 0.0
            for t in range(j + 1, min(i, j + FZ_FOLLOW_BARS) + 1):
                ext = max(ext, (C[t] - C[j]) if up else (C[j] - C[t]))
            if ext < tgt:
                continue                                   # 后面没接一段比较大的走势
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
    '''触区统计（相对口径）：返回 (同向触区 0/1, 反向触区 0/1, 最近同向区离 lv 的距离÷**该区自身区高**, age)。
    距离用带外距离（落在带内 = 0）；已失效（expired）的区一律不算。'''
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
    '''前置假突破（hunter F1 / 2B 版）：在 [brk_idx−B2B_LOOK, brk_idx] 内是否存在一根
    「插穿前面 B2B_PRE_LOOK 根极值 ≥B2B_PIERCE_ATR×ATR、但收市退回极值内侧」的 bar。
    命中返回那根的 idx（给 age 用），否则 None。镜像帧上方向自动翻转 → 调用侧一律 want_up=True。'''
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
    '''打钱目标（hg nearest_money_band 的本仓版）：levels 里在现价同向前方 ≥HUNT_TARGET_MIN_ATR×ATR
    的**最近**一个水平。镜像帧上同一句逻辑等价于「真实帧里现价下方最近的一个」，
    所以取到的值是帧内价格 → 必须进 MIRROR_PRICE_KEYS 还原。取不到返回 None。'''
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
    '''计划盈亏比 R:R = (target − px)/(px − stop)。
    帧内不变：多头帧 px>stop、target>px；镜像帧上三个数一起取负后仍是 px'>stop'、target'>px'
    → 同一根公式两侧都成立，比值无需还原（这就是它能直接用在做空镜像上的原因）。'''
    risk = px - stop
    if target is None or not np.isfinite(target) or risk <= 0 or target <= px:
        return None
    return round((target - px) / risk, 2)


# ---- 双均线口径的测量字段（2026-11-18 用户定案：**只测量、不进分、不做门槛**）----
#   用户口径原话：「做多时，短期均线的抵扣价都在下方 → 价格往上拉容易把均线带成向上发散 →
#   破底翻的确定性更强；做空同理（反向）。」测完的读数（同一份 pkl 全历史回放 7,596 条，
#   入榜池内）：做多侧方向相反——「20 根抵扣价全在下方」= 已创阶段新高那批 44.3%/−2.14%、
#   大亏率 36.1%（vs 47.6%/+0.32%、22.2%）；所有抵扣价分层的 Holm adj 全 = 1.000 → 不进分。
#   唯一像样的信号在「均线纠缠」这一维、而且在做空侧：spread≤2% 的做空 36 条 75.0%/+3.77%、
#   大亏 5.6%、首触 R +0.453（p=0.0167，Holm 后 0.117 不过）→ 立为新假设，等长窗口再判。
# ---- 做空「第几次回抽接近 200 天线」（2026-11-18 晚；扣分处见 _eval_base 的 S200_TOUCH_PENALTY 段）----
_TOUCH_CACHE = {}


def s200_touch_count(d, k, flip: bool = False):
    '''第几次回抽接近 200 天线（真实价格口径）。
      接近   = 该根 `High ≥ SMA200 − S200_TOUCH_NEAR_ATR×ATR` **且** `Close < SMA200`；
      第几次 = 相邻间隔 ≤ S200_TOUCH_GAP_BARS 根的接近归为同一次回抽；返回第 k 根所在簇的序号
               （当前这次计入，1 = 第一次）；k 本身不构成接近 → None。
    只用 ≤k 的数据往前数簇 → 无前视。镜像帧（flip=True）先把 Close/High/Low 取负还原成真实口径再判。
    ATR 用 `shelf_scan.atr_of(df,20)` 的等价口径：每根 = 前 19 个 TR 的均值（tail(20) 后 dropna 就是 19 个）。
    簇表按 (帧对象, flip, 两个常数) 缓存，缓存超过 64 项就整表清掉，不无限涨。'''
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
        if flip:                                   # 镜像帧 → 还原真实价格口径
            C, H, L = -C, -L, -H
        sm = C.rolling(200).mean().to_numpy()
        pc = C.shift(1)
        tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
        av = tr.rolling(19).mean().to_numpy()
        cv, hv = C.to_numpy(), H.to_numpy()
        flags = np.zeros(len(cv), dtype=bool)
        for j in range(199, len(cv)):              # SMA200 要 200 根，之前无从判起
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
    '''全部在**触发根 k** 上量，用真实帧（镜像帧上 200 天线与带符号的斜率都不可比）。
    抵扣价按双均线技能附录 H.2：未来 h=1..N−1 根要被踢出 SMA(N) 窗口的收盘 = C[k−N+1 .. k−1]
    （**不含今收**，含进去 headroom 恒 ≤0）。语义统一成「顺向一侧」：
      long  顺向 = 下方 → headroom = (今收 − max(窗口)) / ATR、below_frac = 低于今收的比例
      short 顺向 = 上方 → headroom = (min(窗口) − 今收) / ATR、below_frac = 高于今收的比例
    返回的都是比值/百分比/标签，不是帧内价格 → 不需要进 MIRROR_PRICE_KEYS 还原。'''
    out = {'ma_spread_pct': None, 'ded_headroom_20': None, 'ded_headroom_60': None,
           'ded_below_frac_20': None, 'clock_band': None, 'clock_g250': None,
           'px_vs_sma200_pct': None, 'sma200_dist_atr': None}
    if real_d is None or not atr or k < 0:
        return out
    C = real_d['Close'].astype(float).to_numpy()
    if k >= len(C):
        return out
    px = float(C[k])
    sgn = -1.0 if flip else 1.0                 # 镜像帧上「顺向」反过来
    if k + 1 >= 120:
        lines = []
        for N in (20, 60, 120):
            lines.append(float(np.mean(C[k - N + 1:k + 1])))          # SMA(N)
            a = 2.0 / (N + 1.0)
            e = float(C[0])
            for t in range(1, k + 1):
                e = e + a * (float(C[t]) - e)                          # EMA(N)，与探针同递推
            lines.append(e)
        if px:
            out['ma_spread_pct'] = round((max(lines) - min(lines)) / abs(px) * 100.0, 2)
    for N, key in ((20, 'ded_headroom_20'), (60, 'ded_headroom_60')):
        if k - N + 1 >= 0:
            win = C[k - N + 1:k]
            out[key] = round(sgn * (px - float(win.max())) / atr, 2)
            if N == 20:
                out['ded_below_frac_20'] = round(float((sgn * (px - win) > 0).mean()), 3)
    if k - 199 >= 0:
        s200 = float(np.mean(C[k - 199:k + 1]))
        if s200 != 0.0:
            out['px_vs_sma200_pct'] = round((px - s200) / s200 * 100.0, 2)
            out['sma200_dist_atr'] = round((px - s200) / atr, 2)       # 真实帧符号：<0 = 在 200 天线下方
    w = C[max(0, k - 119):k + 1].astype(float)
    if len(w) >= 60:
        x = np.arange(len(w), dtype=float)
        y = np.log(np.maximum(w, 1e-9))
        g = float(np.polyfit(x, y, 1)[0]) * 250.0
        out['clock_g250'] = round(g, 3)
        out['clock_band'] = ('12-1' if g >= 0.70 else '1-2:30' if g >= 0.18 else
                             '2:30-3:30' if g >= -0.10 else '3:30-5' if g >= -0.60 else '5-6')
    return out


# ---- 与现有 run_scan.sh / Actions 管线对接的接口（与 shelf_scan 同名）----
base_ = base
v1mod = v1



WAVE_RETRACE_MAX = 0.70              # 前浪回撤超过此比例即过深（用户：0.7）
PRIOR_WAVE_TOP_LOOKBACK = 90         # 前浪顶在破底前 N 根内取最高
PRIOR_WAVE_BOTTOM_LOOKBACK = 250     # 往前找浪底的窗口
PRIOR_WAVE_MIN_ATR = 4.0             # 浪高至少 N 个 ATR 才算一段上升浪
DEEP_BOX_RATIO = 0.70        # 条件2：跌破处往下的距离 >= 横向区高度×此比例即过深
DEEP_RECLAIM_BARS = 3        # 最低点后 N 根内站回则不算作废
FLAT_MIN_OCCUPANCY = 0.22    # 横向区最低占比
FLAT_LOOKBACK = 40           # 横向区 = 破底前 N 根的高低范围（实测 40 最干净）
FLAT_DEEP_RATIO = 0.70       # 破底后跌超过 区高×此比例 → 作废（实测 0.7 零误杀）
FLAT_MIN_BARS = 20           # 样本不足 N 根就不判横向区
FLAT_MAX_WIDTH_PCT = 13.0    # 横向区最大带宽（%）


A_PIV = None   # 指向本模块 pivot_lows（见文件末尾赋值）


def flat_region_before(d: pd.DataFrame, brk_idx: int, lookback: int = 0, flip: bool = False):
    """横向区（用户 2026-11-06 口径）= 跌破位之前 FLAT_LOOKBACK 个交易日的高低范围。
       不搜最密带、不设百分比带宽上限——区就是「跌破之前价格待的那段范围」。
       lookback 参数保留但忽略（兼容旧调用）。返回 lo/hi/height/run_bars/tail_run_bars/
       in_band_bars/width_pct/window_bars。

       flip=True（做空镜像）：本函数在**翻转帧**上跑（价格全为负），lo/hi/height 保持翻转帧
       口径（调用方要在同一帧上比价格）。只有两处跟符号有关，必须翻：
         ① 守卫 `lo_ <= 0` 判的是「非正价格不是有效区」——负价帧下永远成立，做空侧横向区
            会**永远判不出**（连带 too_deep 空转、flat_top 水平与破横向区加分全丢），
            镜像写法是判 `hi_ >= 0`；
         ② width_pct 的分母是区下沿；翻转把上下沿对调，真实下沿 = |hi_| → 除以 abs(hi_)。
    """
    import numpy as _np
    # 区必须**不含破底那根**：破底日通常就是 30 天里的最低点，含进来会让 lo == 破底价，
    # 于是「下方距离」恒为 0，条件2 永不触发（实测 6/6 全部 0%%，等于空转）。
    end = brk_idx - 1
    n = min(FLAT_LOOKBACK, end + 1)
    if n < FLAT_MIN_BARS:
        return None
    s0 = end - n + 1
    hi_ = float(_np.nanmax(d['High'].astype(float).to_numpy()[s0:end + 1]))
    lo_ = float(_np.nanmin(d['Low'].astype(float).to_numpy()[s0:end + 1]))
    # 用户口径：区高 = 高低价差（不是收盘带宽）
    if hi_ <= lo_ or (hi_ >= 0 if flip else lo_ <= 0):
        return None
    closes = d['Close'].astype(float).to_numpy()[s0:end + 1]
    mask = (closes >= lo_) & (closes <= hi_)          # 30 根内当然全在内，留作口径透明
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


def prior_up_leg(d: pd.DataFrame, brk_idx: int, i: int, atr: float):
    """「前一段上升浪」（用户口径）。
       顶 = 破底前 PRIOR_WAVE_TOP_LOOKBACK 根内的最高价。
       底 = 该顶之前、离顶最近但**必须显著低于顶**的那个低点：往前扫 pivot，
           取第一个满足 (顶−底) >= PRIOR_WAVE_MIN_ATR × ATR 的（= 撑起整段上升的那个大浪底）。
       找不到 = 无前浪（长期底部横着、破底又收回那类，如 SIRI）→ 返回 None。
    """
    import numpy as _np
    if brk_idx < 30:
        return None
    highs = d['High'].astype(float).to_numpy()
    lows = d['Low'].astype(float).to_numpy()
    s0 = max(0, brk_idx - PRIOR_WAVE_TOP_LOOKBACK)
    it = int(s0 + int(_np.nanargmax(highs[s0:brk_idx + 1])))
    if it <= 0:
        return None
    hi_ = float(highs[it])
    piv = [p for p in A_PIV(d, it, PRIOR_WAVE_BOTTOM_LOOKBACK) if p < it]
    for p in reversed(piv):
        lo_ = float(lows[p])
        if hi_ - lo_ >= PRIOR_WAVE_MIN_ATR * atr and hi_ > lo_:
            return {'top': hi_, 'bottom': lo_, 'height': hi_ - lo_,
                    'top_idx': it, 'bottom_idx': int(p)}
    return None


def too_deep(d: pd.DataFrame, i: int, k: int, top: int, brk_idx: int,
             leg_high: float, leg_low: float, atr: float, flip: bool = False) -> dict | None:
    """「跌破太多」（用户 2026-11-06 口径）：
       横盘区 = 破底前 FLAT_LOOKBACK 个交易日的高低范围；
       破底之后曾跌到 区下沿 − 区高×FLAT_DEEP_RATIO 之下 → 整个结构作废（后面翻回也不算）。
       豁免：最深点之后 DEEP_RECLAIM_BARS 根内收盘站回区下沿之上 → 不作废。
       没有横盘区（样本不足）→ 不判。

       flip=True（做空镜像，本函数在翻转帧上跑）：下面的几何在纯取负下自动对称——
       fr['lo']（翻转帧的区下沿）= 真实横盘区的**上沿**、argmin(lows) 取到的是真实最高那根
       （= 做空侧「涨破太多」的最远点）、`below` 与「规定根数内收回」的判据同向 —— 都不用改。
       唯一必须翻的是 flat_region_before 里的守卫与分母，所以 flip 要**透传**给它。
       2026-11-13 修（fix.txt 第 1 条，成立）：原先没透传，负价帧上 `lo_ <= 0` 恒真 →
       横向区永远判不出 → too_deep 对做空**永远不否决**，这道硬闸门整段空转。
       实测（run 43009582930 的 18 个 worker pkl、bars 截至 2026-11-11、735 只）：
       做空候选 229 → 222，剔掉 BMRN/DT/E/SBLK/STAG/TENB/XP，5 只换到另一对脚，新增 0 只；
       多头（flip=False）逐行不变。
    """
    import numpy as _np
    fr = flat_region_before(d, brk_idx, flip=flip)
    if not fr or fr['height'] <= 0:
        return None
    lows = d['Low'].astype(float).to_numpy()
    closes = d['Close'].astype(float).to_numpy()
    floor = fr['lo'] - FLAT_DEEP_RATIO * fr['height']
    j = int(brk_idx + int(_np.nanargmin(lows[brk_idx:i + 1])))
    deep = float(lows[j])
    below = fr['lo'] - deep
    if below < FLAT_DEEP_RATIO * fr['height']:
        return None
    win = closes[j + 1:j + 1 + DEEP_RECLAIM_BARS]
    if len(win) and float(_np.nanmax(win)) >= fr['lo']:
        return None
    return {'flat_lo': round(fr['lo'], 4), 'flat_hi': round(fr['hi'], 4),
            'flat_height': round(fr['height'], 4), 'flat_bars': fr['window_bars'],
            'deep_low': round(deep, 4), 'deep_low_date': str(d['Date'].iloc[j].date()),
            'below_flat_pct': round(below / fr['height'] * 100, 1),
            'invalid_level': round(floor, 4)}


def scan_shelf_dataset(stage2: dict, mapped: dict, stderr_path: str):
    """与 run_scan.sh 管线的对接接口（签名/返回值与 us_pattern_scan 一致）。"""
    import traceback
    results, long_n, short_n = [], 0, 0
    for key, rows in stage2.items():
        sym = mapped.get(key, key) if mapped else key
        try:
            df = pd.DataFrame(rows)
        except Exception as exc:
            with io.open(stderr_path, 'a', encoding='utf-8') as f:
                f.write('%s: %s\n%s\n' % (sym, exc, traceback.format_exc()))
            continue
        try:
            r = scan_retest_long(sym, df)
            if r:
                r.setdefault('direction', '做多')
                r['symbol'] = sym
                results.append(r)
                long_n += 1
        except Exception as exc:
            with io.open(stderr_path, 'a', encoding='utf-8') as f:
                f.write('%s: %s\n%s\n' % (sym, exc, traceback.format_exc()))
        if SHORT_MIRROR:
            # 做空镜像：同一只标的在翻转 K 线上再跑一遍（耗时翻倍，事实见 PROGRESS_LOG）。
            # 独立 try：做多行已经落地，做空报错不能把它带下水。
            try:
                r2 = scan_retest_short(sym, df)
                if r2:
                    r2.setdefault('direction', '做空')
                    r2['symbol'] = sym
                    results.append(r2)
                    short_n += 1
            except Exception as exc:
                with io.open(stderr_path, 'a', encoding='utf-8') as f:
                    f.write('%s short: %s\n%s\n' % (sym, exc, traceback.format_exc()))
    return results, long_n, short_n


# 兼容旧名字
scan_retest_dataset = scan_shelf_dataset


DIAG_FIELDS = ['symbol', 'direction', 'pattern', 'trigger_date', 'zone_kind', 'zone',
               'dist_atr', 'tight', 'bottom_left', 'bottom_right', 'zone_low', 'zone_high',
               'break_date', 'reclaim_date', 'prior_break_date', 'stage_top_date', 'stage_top',
               'fib618', 'trendline_now', 'long_box_before_flip', 'atr', 'stop',
               'target_618', 'target_full', 'last_close', 'score']


def write_diag_csv(rows, path):
    import csv
    with io.open(str(path), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=DIAG_FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return len(rows)


def render_shelf_chart(rows_or_df, row, png_path):
    """把候选画成 PNG（matplotlib，标题用 ASCII：Actions 上没有中文字体）。"""
    try:
        import matplotlib
        matplotlib.use('Agg')
        import matplotlib.pyplot as plt
        import os
        df = rows_or_df
        if hasattr(df, 'empty'):
            x = range(len(df))
            fig, ax = plt.subplots(figsize=(11, 5.5))
            ax.plot(x, df['Close'].to_numpy(), lw=1.1, color='#222')
            hi = df['High'].to_numpy(); lo = df['Low'].to_numpy()
            ax.fill_between(x, lo, hi, color='#bbb', alpha=0.45)
            def hline(val, color, label):
                if val is None:
                    return
                try:
                    v = float(val)
                except (TypeError, ValueError):
                    return
                ax.axhline(v, color=color, ls='--', lw=1.0, label=label)
            hline(row.get('fib618'), '#e07b00', 'fib 0.618')
            hline(row.get('trendline_now'), '#7b0000', 'trendline(now)')
            # 修（2026-11-11 第三轮 review）：原来传的是 row['zone']，那是文本
            # 「当日低-当日高」（形如 '12.34-56.78'，给 md 表格显示用的），float() 必抛
            # ValueError，被 hline 里的 except 吞掉 —— 这条线在图上从来没出现过。
            # 改传浮点的触发水平 zone_level（Excel 里也有这列：触发水平）。
            hline(row.get('zone_level'), '#00703c', 'retest level')
            hline(row.get('zone_low'), '#0050a0', 'base zone low')
            hline(row.get('zone_high'), '#0050a0', 'base zone high')
            hline(row.get('stop'), '#666666', 'stop')
            ax.legend(fontsize=7, loc='upper left')
            ax.set_title('%s retest score=%s' % (row.get('symbol'), row.get('score')),
                       fontsize=10)
            ax.set_xticks([])
            fig.tight_layout()
            fig.savefig(str(png_path), dpi=110)
            plt.close(fig)
            return os.path.exists(str(png_path))
    except Exception:
        return False
    return False

def watch_long(symbol: str, df: pd.DataFrame) -> dict | None:
    """观察名单条目：只要到今天就一条破底翻链成立，就输出事实，不要求价格进入任何区域。"""
    d = df.dropna(subset=['Open', 'High', 'Low', 'Close']).reset_index(drop=True)
    if len(d) < 120:
        return None
    d = d.copy()
    if 'Volume' not in d.columns:
        d['Volume'] = 0.0
    d['Volume'] = d['Volume'].fillna(0)
    n = len(d); i = n - 1
    atr = v1.atr_of(d, 20)
    if not atr or atr <= 0:
        return None
    bs = find_base_first(d, i, atr)
    if not bs:
        return None
    ch = descending_channel(d, i, atr)
    pb = prior_break_exists(d, bs, ch, i)
    if pb is None:
        return None
    top = stage_top(d, max(pb, bs['reclaim_idx']), i, atr, floor_idx=bs['reclaim_idx'])
    if top is None:
        return None
    lows_np = d['Low'].astype(float).to_numpy()
    closes_np = d['Close'].astype(float).to_numpy()
    highs_np = d['High'].astype(float).to_numpy()
    leg_high = float(highs_np[top])
    # 两种 0.618 锚：箱体/底部区上沿（深）与被打破处（浅）
    deep_leg = float(bs['zone_high'])
    broken_level = float(closes_np[pb])
    if ch:
        broken_level = max(broken_level, float(ch['line_abs'][pb]))
    fibs = {}
    if leg_high > deep_leg:
        fibs['deep'] = leg_high - (leg_high - deep_leg) * FIB
    if leg_high > broken_level:
        fibs['shallow'] = leg_high - (leg_high - broken_level) * FIB
    lv = float(lows_np[i])
    cl = float(closes_np[i])
    D = d['Date']
    # 是否已失效：收盘跌破底部区上沿（不判 3 根规则，只报事实）
    broken_base = cl < bs['zone_high']
    # 见顶后是否曾深破 0.618 且未收回：只报告，不做淘汰
    deep_fib = fibs.get('deep')
    pierce = None
    if deep_fib:
        ks = [k for k in range(top + 1, i + 1) if lows_np[k] < deep_fib - 1.5 * atr]
        if ks:
            k = ks[-1]
            win = closes_np[k + 1:k + 4]
            pierce = {'date': str(D.iloc[k].date()),
                      'recovered': bool(len(win) and float(np.nanmax(win)) >= deep_fib)}
    box = None
    if 'box_before_break' in globals():
        try:
            box = box_before_break(d, bs['break_idx'])
        except Exception:
            box = None
    return {'symbol': symbol, 'trigger_date': str(D.iloc[i].date()),
            'bottom_left_date': str(D.iloc[bs['feet'][0][0]].date()),
            'bottom_right_date': str(D.iloc[bs['feet'][1][0]].date()),
            'base_low': round(bs['zone_low'], 4), 'base_high': round(bs['zone_high'], 4),
            'break_date': str(D.iloc[bs['break_idx']].date()),
            'reclaim_date': str(D.iloc[bs['reclaim_idx']].date()),
            'prior_break_date': str(D.iloc[pb].date()),
            'stage_top_date': str(D.iloc[top].date()), 'stage_top': round(leg_high, 4),
            'bars_since_top': int(i - top), 'fib_deep': None if 'deep' not in fibs else round(fibs['deep'], 4),
            'fib_shallow': None if 'shallow' not in fibs else round(fibs['shallow'], 4),
            'trendline_now': None if not ch else round(float(ch['line_now']), 4),
            'trendline_top_date': None if not ch else str(D.iloc[ch['top_i']].date()),
            'today_low': round(lv, 4), 'today_close': round(cl, 4), 'atr': round(atr, 4),
            'dist_fib_deep': None if 'deep' not in fibs else round((lv - fibs['deep']) / atr, 2),
            'dist_fib_shallow': None if 'shallow' not in fibs else round((lv - fibs['shallow']) / atr, 2),
            'dist_trendline': None if not ch else round((lv - float(ch['line_now'])) / atr, 2),
            'long_box_before_flip': bool(box and box.get('span', 0) >= LONG_BOX_BARS),
            'box_span': None if not box else box.get('span'),
            'base_broken_close': broken_base,
            'deep_fib_pierced': None if pierce is None else pierce['date'],
            'deep_fib_recovered': None if pierce is None else pierce['recovered'],
            'note': '仅陈述事实：是否进入回踩区/该不该进由你判断'}


WATCH_FIELDS = ['symbol', 'trigger_date', 'stage_top_date', 'bars_since_top', 'stage_top',
                'fib_deep', 'fib_shallow', 'trendline_now', 'today_low', 'today_close', 'atr',
                'dist_fib_deep', 'dist_fib_shallow', 'dist_trendline',
                'bottom_left_date', 'bottom_right_date', 'base_low', 'base_high',
                'break_date', 'reclaim_date', 'prior_break_date',
                'long_box_before_flip', 'box_span', 'base_broken_close',
                'deep_fib_pierced', 'deep_fib_recovered', 'note']


def watch_dataset(stage2: dict, mapped: dict, stderr_path: str):
    import io as _io
    import traceback
    rows, err = [], 0
    for key, recs in stage2.items():
        sym = mapped.get(key, key) if mapped else key
        try:
            r = watch_long(sym, pd.DataFrame(recs))
            if r:
                rows.append(r)
        except Exception as exc:
            err += 1
            with _io.open(stderr_path, 'a', encoding='utf-8') as f:
                f.write('%s: %s\n%s\n' % (sym, exc, traceback.format_exc()))
    return rows, err


def write_watch_csv(rows, path):
    import csv
    import io as _io
    with _io.open(str(path), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=WATCH_FIELDS, extrasaction='ignore')
        w.writeheader()
        for r in rows:
            w.writerow(r)
    return len(rows)

WIDE_LOOKBACK = 250          # 宽窗：两脚可相距 4~5 个月（OZK/SBUX 实测需要）
FLOOR_TOL_ATR = 1.2          # 脚必须贴着「箱体下沿」±该 ATR 数
BOX_BEFORE_BREAK_BARS = 25   # 箱体须在破底前至少存在 N 根

def find_base_v2(d: pd.DataFrame, i: int, atr: float, lookback: int = WIDE_LOOKBACK):
    """箱体锚定版：地板来自破底前的箱体，两脚贴地板，破底在箱体之后。返回同 find_base 结构。"""
    piv_all = [j for j in pivot_lows(d, i, lookback) if j <= i]
    if len(piv_all) < 2:
        return None
    lows = d['Low'].astype(float).to_numpy()
    closes = d['Close'].astype(float).to_numpy()
    found = []
    # 1) 候选破底：最近的一次「明显跌破某个脚」
    for b in range(i, max(1, i - 90) - 1, -1):
        floor = float(lows[b])
        # 2) 破底之前的箱体（宽窗），用它的下沿当地板
        box = box_before_break(d, b, lookback=lookback)
        if box is None:
            continue
        floor_ref = box['lo']
        if abs(floor - floor_ref) > FLOOR_TOL_ATR * atr:
            # 破底那根本身不必贴地板，但地板必须在箱体附近
            pass
        # 3) 贴地板的两脚（在 b 之前，箱体内优先）
        near = [j for j in piv_all if j < b and abs(float(lows[j]) - floor_ref) <= FLOOR_TOL_ATR * atr]
        if len(near) < 2:
            continue
        # 取最近的两个脚作为双底
        lj = near[-1]
        li = near[-2]
        p1, p2 = float(lows[li]), float(lows[lj])
        if base_pct_diff(p1, p2) > PAIR_MAX_PCT:
            continue
        zl, zh = min(p1, p2, floor), max(p1, p2)
        # 破底深度：相对地板带
        depth = (min(p1, p2) - float(lows[b])) / max(min(p1, p2), 1e-9)
        if not (BREAK_MIN_PCT <= depth <= BREAK_MAX_PCT):
            continue
        # 4) 翻回：b 之后收盘站回 zh
        rec = [k for k in range(b + 1, i + 1) if closes[k] >= zh]
        if not rec:
            continue
        r = rec[0]
        if r - b > RECLAIM_BARS:
            continue
        found.append({'feet': [(li, p1), (lj, p2)], 'zone_low': zl, 'zone_high': zh,
                      'break_idx': b, 'reclaim_idx': r, 'box': box})
        if len(found) >= 1:
            break
    if not found:
        return None
    # 搜索是从最新破底往旧、第一个命中即 break，故 found[0] 就是最新；不得 reverse 取最旧
    return found[0]


def base_pct_diff(a: float, b: float) -> float:
    return abs(a - b) / max(abs(a), abs(b), 1e-9)

A_PIV = pivot_lows


# ============================================================
# 管线契约：run_scan.sh 用 scan.<name> 访问共享工具与导入的模块，
#   例如 scan.json / scan.pd / scan.np / scan.download_bars / scan.yahoo_symbol。
#   原版 us_pattern_scan 自带这些；本模块必须重导出，否则 worker AttributeError。
#   （2026-11-06 实测：缺这段 → `module 'retest_scan' has no attribute 'json'`）
# ============================================================
json = json
np = np
pd = pd
append_log = base.append_log
clone_row_for_liquidity_band = base.clone_row_for_liquidity_band
download_bars = base.download_bars
is_regular_security = base.is_regular_security
parse_nasdaq_listed = base.parse_nasdaq_listed
parse_other_listed = base.parse_other_listed
split_into_shards = base.split_into_shards
trailing_avg_dollar_volume = base.trailing_avg_dollar_volume
yahoo_symbol = base.yahoo_symbol
# 2026-11-18 数据门禁：run_scan.sh 的 worker 段要用 scan.frame_health / scan.gate_frames，
#   并且把两个阈值回显进 run_config（所以也重导出常量本身）。
frame_health = base.frame_health
gate_frames = base.gate_frames
MIN_VALID_BARS_STAGE1 = base.MIN_VALID_BARS_STAGE1
MIN_VALID_BARS_STAGE2 = base.MIN_VALID_BARS_STAGE2
DROP_ZERO_FLAT_BARS = base.DROP_ZERO_FLAT_BARS
scan_stage2_dataset = base.scan_stage2_dataset
base.scan_retest_dataset = scan_retest_dataset
