# -*- coding: utf-8 -*-
"""全局配置：行情代码、ADR 折算比、数据源开关、图表风格常量。

v2 变更（2026-10-30，实测于 AH 收市后 12:16 北京 = 美东 10-29 20:16）：
- 新增美股盘后（after-hours）字段配置：新浪 gb_ 的 f[21..24]/f[27]/f[33]
- 新增美股期指 + VIX 期货（新浪 hf_ES/hf_NQ/hf_YM/hf_VX，近 24h 连续 → 盘后方向代理）
- 新增 东财 push2 指数快照 secid 表（yfinance 的免 key 备份源，带 f86 时间戳）
- 新增 南向资金历史源（东财 datacenter RPT_MUTUAL_DEAL_HISTORY）与单位换算
- 明确列出「无盘后成交」的 OTC ADR（腾讯 TCEHY / 美团 MPNGY），避免当成采集故障
"""
from __future__ import annotations

import os
from pathlib import Path

# ---------- 路径 ----------
BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = BASE_DIR / "output"
STATE_DIR = BASE_DIR / "state"
STATE_FILE = STATE_DIR / "state.json"
STATE_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)

# ---------- .env 预加载（v2 修复）----------
# 原实现在 main.py 里「先 import config 再 load_dotenv」→ .env 的值永远读不到，
# 只有系统环境变量生效。这里在读取任何 env 之前先加载 .env（未装 python-dotenv 则跳过）。
try:
    from dotenv import load_dotenv as _load_dotenv
    _load_dotenv(BASE_DIR / ".env", override=False)
except ImportError:
    pass

# ---------- NVIDIA API ----------
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
# 金融简报需要稳定、可复现的判断 → 低温 0.3（若想恢复高多样性可改回 1.0 / 0.95）
NVIDIA_TEMPERATURE = 0.3
NVIDIA_TOP_P = 0.85
NVIDIA_MAX_TOKENS = 16384
NVIDIA_ENABLE_THINKING = True

# ---------- Discord 推送（可选）----------
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

# ---------- 数据源开关（内地网络下 Yahoo / stockanalysis 常被限流；GitHub runner 建议全开）----------
USE_STOCKANALYSIS_AH = os.environ.get("USE_STOCKANALYSIS_AH", "1") == "1"  # 盘后互证
USE_YF_AFTERHOURS = os.environ.get("USE_YF_AFTERHOURS", "1") == "1"        # yfinance prepost 兜底
USE_EM_INDEX = os.environ.get("USE_EM_INDEX", "1") == "1"                  # 东财 push2 指数快照
USE_YF_PRIMARY_ASIA = os.environ.get("USE_YF_PRIMARY_ASIA", "0") == "1"    # 亚太指数是否优先 yfinance
# 总开关：关掉所有 yfinance 调用（内地调试时 Yahoo 常被墙/限流，关掉可显著缩短采集时间）
USE_YF = os.environ.get("USE_YF", "1") == "1"

# ---------- 美股指数 / 行业板块 ETF（新浪 gb_ 代码）----------
US_INDEX_SINA = {"dji": "gb_dji", "spx": "gb_inx", "ixic": "gb_ixic"}
US_SECTOR_ETF = {
    "科技": "gb_xlk", "金融": "gb_xlf", "能源": "gb_xle",
    "可選消費": "gb_xly", "工業": "gb_xli", "必需消費": "gb_xlp",
    "公用事業": "gb_xlu", "醫療保健": "gb_xlv", "材料": "gb_xlb",
}
US_MEGACAP = {
    "NVDA": "gb_nvda", "AAPL": "gb_aapl", "MSFT": "gb_msft",
    "GOOGL": "gb_googl", "AMZN": "gb_amzn", "META": "gb_meta", "TSLA": "gb_tsla",
}

# ---------- 美股期指 / VIX 期货（新浪 hf_ 代码，近 24h 连续 → 盘后方向代理）----------
US_FUTURES_SINA = {"標普500期貨": "hf_ES", "納斯達克期貨": "hf_NQ",
                   "道瓊斯期貨": "hf_YM", "VIX期貨": "hf_VX"}
# 中概/中国资产可盘后交易的 ETF（OTC ADR 无盘后，用它们替代）
US_CHINA_ETF_SINA = {"KWEB中概互聯網": "gb_kweb", "FXI中國大型股": "gb_fxi"}
# A50 期货（新浪，夜盘连续，对港股/内房情绪有指向）
A50_SINA = "hf_CHA50CFD"

# ---------- 盘后（after-hours）采集标的 ----------
# 新浪 gb_ 的 f[21..24] = 盘后价 / 盘后涨跌% / 盘后涨跌额 / 盘后时刻；OTC ADR 该组字段恒为 0
AH_SYMBOLS_SINA = (list(US_MEGACAP.values()) + list(US_CHINA_ETF_SINA.values())
                   + list(US_SECTOR_ETF.values())
                   + ["gb_baba", "gb_jd", "gb_bidu", "gb_ntes", "gb_pdd",
                      # OTC ADR 也列入：实测确认它们无盘后字段；若日后开始有盘后，程序会自动带上
                      "gb_tcehy", "gb_mpngy"])
# stockanalysis.com 互证 ticker（OTC ADR 实测 404，不列入）
AH_TICKERS_SA = ["AAPL", "NVDA", "MSFT", "GOOGL", "AMZN", "META", "TSLA",
                 "BABA", "JD", "BIDU", "NTES", "PDD", "KWEB", "FXI"]
# yfinance prepost 兜底 ticker（含 OTC ADR：Yahoo 有常规行情，通常无盘后 bar）
AH_TICKERS_YF = ["AAPL", "NVDA", "MSFT", "TSLA", "BABA", "PDD", "KWEB", "TCEHY", "MPNGY"]
# 实测确认「无盘后成交」的 OTC ADR：输出时按此标注，不计入采集失败
AH_NO_AH_MAP = {"TCEHY": "OTC ADR，無正式盤後時段", "MPNGY": "OTC ADR，無正式盤後時段"}

# ---------- ADR 折算（新浪美股代码 + 与港股的兑换比例）----------
# 折算港股參考價(HKD) = ADR價(USD) × USDHKD ÷ ratio；折溢價 = (折算價 - 港股參考收) / 港股參考收
# 註：ratio 會因拆股/合股而變化，需定期核對（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5(2020-09-30起)）
ADR_MAP = {
    "0700.HK":  {"gb": "gb_tcehy", "name": "騰訊控股", "ratio": 1, "ticker": "TCEHY"},
    "9988.HK":  {"gb": "gb_baba",  "name": "阿里巴巴-W", "ratio": 8, "ticker": "BABA"},
    "3690.HK":  {"gb": "gb_mpngy", "name": "美團-W", "ratio": 2, "ticker": "MPNGY"},
    "9618.HK":  {"gb": "gb_jd",    "name": "京東集團-SW", "ratio": 2, "ticker": "JD"},
    "9888.HK":  {"gb": "gb_bidu",  "name": "百度集團-SW", "ratio": 8, "ticker": "BIDU"},
    "9999.HK":  {"gb": "gb_ntes",  "name": "網易-S", "ratio": 5, "ticker": "NTES"},
    "Pinduoduo": {"gb": "gb_pdd",  "name": "拼多多", "ratio": 4, "hk": None, "ticker": "PDD"},
}

# ---------- 港股核心权重股（新浪 rt_hk 代码，5 位补零）----------
HK_CORE = {
    "00700": "騰訊控股", "09988": "阿里巴巴-W", "03690": "美團-W",
    "09618": "京東集團-SW", "09888": "百度集團-SW", "01810": "小米集團-W",
    "00005": "滙豐控股", "00939": "建設銀行", "01398": "工商銀行",
    "03988": "中國銀行", "00941": "中國移動", "02318": "中國平安",
    "00883": "中國海洋石油", "01299": "友邦保險", "00388": "香港交易所",
    "00669": "創科實業", "01024": "快手-W", "02020": "安踏體育",
}
# CCASS 重点监控股票（5 位代码）
CCASS_WATCH = ["00700", "09988", "03690", "00005", "00939", "01398", "00941", "02318"]

# ---------- 亚太/全球指数（yfinance 代码，备用源）----------
GLOBAL_INDEX_YF = {
    "日經225": "^N225", "韓國KOSPI": "^KS11", "台灣加權": "^TWII",
    "VIX": "^VIX", "美元指數DXY": "DX-Y.NYB",
}
# 东财 push2 指数快照（实测可用、免 key、带 f86 时间戳）。
# 注：100.VIX 与 105..IXIC 实测返回 data=null，故不列入。
EM_INDEX_SECID = {
    "日經225": "100.N225", "韓國KOSPI": "100.KS11", "恆生指數": "100.HSI",
    "恆生科技": "124.HSTECH", "道瓊斯": "100.DJIA", "標普500": "100.SPX",
    "納指100": "100.NDX", "美元指數DXY": "100.UDI",
}
# yfinance 各标的「交易所收盘时刻」(UTC) → 用于剔除未收盘的当日 partial bar
# （08:30 北京采集时，东京/首尔已开盘 30~60 分钟，日线最后一根是当日盘中值，不能当收盘用）
YF_MARKET_CLOSE_UTC = {"^N225": (6, 30), "^KS11": (6, 30), "^TWII": (7, 0),
                       "^VIX": (21, 0), "DX-Y.NYB": (21, 0),
                       "^TNX": (22, 0), "^FVX": (22, 0), "^IRX": (22, 0),
                       "^HSI": (8, 0)}
# 收盘时刻(UTC) 按「显示名」再给一份：东财/新浪快照没有 ticker 口径，用它判断已收盘/盘中
INDEX_CLOSE_UTC = {"日經225": (6, 30), "韓國KOSPI": (6, 30), "台灣加權": (7, 0),
                   "恆生指數": (8, 0), "恆生科技": (8, 0), "道瓊斯": (21, 0),
                   "標普500": (21, 0), "納指100": (21, 0), "美元指數DXY": (21, 0),
                   "VIX": (21, 0)}
# 收盘后多少分钟内到达的 bar 视为「可能未结算」，丢弃
YF_CLOSE_BUFFER_MIN = 45

# ---------- 商品（新浪期货代码）----------
COMMODITY_SINA = {"WTI原油": "hf_CL", "COMEX黃金": "hf_GC"}

# ---------- 南向资金（东财 datacenter 历史；免 key，含已结算的上一交易日）----------
EM_MUTUAL_TYPES = {"002": "港股通(滬)", "004": "港股通(深)", "006": "南向合計"}
# 实测：DEAL_AMT / NET_DEAL_AMT 单位＝百万元 → ÷100 = 亿元
# 自证成立：006 = 002 + 004 在 10-27 / 10-28 / 10-29 三天精确相加
EM_MUTUAL_UNIT_TO_YI = 100.0

# ---------- 图表风格（牛熊街货双向条形图，与原豆包任务保持一致）----------
CHART_STYLE = {
    "bull_color": "#2563EB",   # 牛证：蓝色
    "bear_color": "#DC2626",   # 熊证：红色
    "spot_color": "#111827",   # 现货价
    "grid_color": "#E5E7EB",
}

# ---------- 杠反 ETF（散户拥挤度代理，v3.6）----------
# 为什么用它：港股没有「散户净头寸」官方数据；杠反 ETF 的持有人里散户浓度远高于普通 ETF
# （研报口径：富途在杠反 ETF 占比约 15%，普通 ETF 约 1.8%），且份额变化与指数随后走势呈
# 显著负相关（做多份额↑ → 后续偏弱）。免 key 实测：腾讯 hk07552 返回里带
# 「已发行单位 814,600,000」与「每单位净值 2.509」两列 → 可按日快照做份额差分。
# 名称/方向不在代码里硬编码（避免贴错名字）：由行情返回的名字判定，
# 名字含 XI/-2x/Reverse/反向/做空 → 空方工具；含 2x/XL/Long/多 → 多方工具。
# 实测可用（腾讯/新浪都有行情与份额）：07552 XI2 每日(-2x) 恒科、07500 FI2 每日反向(-2x) 恒指、
# 07200 FL2 每日(+2x) 恒指。07553/3431/3441 两个源都取不到 → 已从名单移除（以后确认代码再加）。
LI_ETF_CODES = ["07552", "07500", "07200"]
LI_ETF_ON = os.environ.get("LI_ETF_ON", "1") == "1"

# ---------- 利率曲线数据源（v3.8.1：按用户要求，FRED 不再默认调用）----------
# 实测 GitHub Runner 到 fred.stlouisfed.org 稳定读超时（11-05 那次 20s×2 白烧 40s）。
# 默认只用 yfinance：^TNX=10Y、^FVX=5Y、^IRX=13W（Yahoo 没有 2Y 指数 → 2s10s 不判）。
# 想要 2Y/2s10s 就打开 RATES_USE_TREASURY：treasury.gov 官方日频 CSV 一条链含 3M/2Y/5Y/10Y，
# 与 yfinance 同为「百分点」口径；Runner 在美国东部通常可达，但本仓库未验证其连通性。
RATES_PRIMARY = os.environ.get("RATES_PRIMARY", "yfinance")
RATES_USE_TREASURY = os.environ.get("RATES_USE_TREASURY", "0") == "1"
RATES_USE_FRED = os.environ.get("RATES_USE_FRED", "0") == "1"

# ---------- 恒指/恒生科技日 K 根数（v3.9.2）----------
# 用户要求「起码有近 1 年的走势图，牛熊分布的线画在上面」。实测腾讯 fqkline 给 260 根＝
# 2025-10-20 → 2026-11-09（约一年交易日），330 根也没问题。近5日/近6日类计算都按各自窗口取数，
# 加长不影响；只有「恒指/恒生科技走勢」对比图会裁到最近 60 根，避免 260 点挤在一起。
HSI_HIST_BARS = int(os.environ.get("HSI_HIST_BARS", "260"))
HSI_TREND_CHART_BARS = int(os.environ.get("HSI_TREND_CHART_BARS", "60"))
# 叠加图（恒指一年 + 牛熊街货横线）默认聚焦最近多少根（v3.9.4）：260 根全画时每根只有约 4px，
# 街货横线与重货带会被蜡烛压糊。默认只画最近 N 根（120 ≈ 半年），滑块/滚轮仍可拉回整年。
HSI_OVERLAY_ZOOM_BARS = int(os.environ.get("HSI_OVERLAY_ZOOM_BARS", "120"))

# ---------- 叠加图画几条街货线（v3.9.5，按用户反馈）----------
# 线上 21 条实线在一年尺度里彼此只隔 7~8px，线与标签互相压字，蜡烛上的文字也看不清。
# 默认 heavy：只画「该侧张数前三的重货档＋攻擊目標」那几条和現貨線，其余档位只在脚注列数字。
# 想看全部档位线：设 HSI_OVERLAY_LINE_MODE=all。
HSI_OVERLAY_LINE_MODE = os.environ.get("HSI_OVERLAY_LINE_MODE", "heavy").strip().lower()
# 标签避让：同侧两条标签的垂直距离小于这个像素数时，后面那条不写文字（线仍然画），并在脚注点名。
# 432 = 叠加图绘图区高度（CSS .chart.tall 520px − grid top 26 − bottom 62，SSR 实测一致）。
HSI_OVERLAY_LABEL_MIN_PX = int(os.environ.get("HSI_OVERLAY_LABEL_MIN_PX", "15"))
HSI_OVERLAY_PLOT_PX = int(os.environ.get("HSI_OVERLAY_PLOT_PX", "432"))

# ---------- 恒指技术分析（v4.1，按用户要求「简报里也提供恒指的技术分析」）----------
# 口径：全部由程序从「恒指日K（前复权·腾讯 fqkline，与走势图同源）」一次算好，
# 模型只能引用表格里的结论，不得自算指标（沿用 v2 起的硬规则）。
# 均线族：SMA 周期（布林带固定用 20±2σ，与 TA_MAS 里的 20 共用同一条中轨）。
TA_MA_PERIODS = [int(x) for x in os.environ.get("TA_MA_PERIODS", "5,10,20,60,120,250").split(",") if x.strip()]
TA_RSI_PERIOD = int(os.environ.get("TA_RSI_PERIOD", "14"))       # Wilder 平滑口径
TA_KDJ_PERIOD = int(os.environ.get("TA_KDJ_PERIOD", "9"))        # KDJ(9,3,3)，J=3K-2D
TA_BOLL_PERIOD = int(os.environ.get("TA_BOLL_PERIOD", "20"))     # 布林带周期（总体标准差 ddof=0）
TA_BOLL_MULT = float(os.environ.get("TA_BOLL_MULT", "2"))
# 波段高低点（分形法）：某根 high 严格高于左右各 TA_PIVOT_LEN 根才算一个波段高点（low 反之）。
TA_PIVOT_LEN = int(os.environ.get("TA_PIVOT_LEN", "2"))
# 波段位回看窗口（根数）与聚类容差：±TA_CLUSTER_TOL 点内的波段归为同一条「波段高低（N個波段共振）」。
TA_SWING_BARS = int(os.environ.get("TA_SWING_BARS", "60"))
TA_CLUSTER_TOL = float(os.environ.get("TA_CLUSTER_TOL", "150"))
# 未回补缺口检测：近 N 个交易日内，向上跳空缺口（当日 low > 前日 high）之后没有任何一根
# 回到前日 high 之下＝未回补；向下缺口反之。缺口只作背景价位，不当触发位。
TA_GAP_LOOKBACK = int(os.environ.get("TA_GAP_LOOKBACK", "20"))
# 叠加图均线（v4.1）：用户 11-10 反馈过「多余的实线太多、挡住字」→ 默认只加 MA20/MA120
# 两条细虚线；none=不加；也可写 "5,20,60,120,250"。均线不带标签，不进标签避让统计。
HSI_OVERLAY_MA = [x.strip() for x in os.environ.get("HSI_OVERLAY_MA", "20,120").split(",") if x.strip()]
if [x.lower() for x in HSI_OVERLAY_MA] == ["none"]:
    HSI_OVERLAY_MA = []

# ---------- Discord 图片附件：叠加图渲成 PNG（v4.0）----------
# 用户要求「发送到 Discord 的文字讯息可以加上这张恒指连牛熊线的图」。Discord 的文字消息
# 不能内嵌 HTML/JS，也不预览 SVG —— 图片只能作为**附件**（PNG/JPG）发出去才会显示。
# 做法：render.write_overlay_spec() 把叠加图同一份 option 落成 output/<日期>/chart_overlay.json，
# 交给 scripts/render_chart_png.cjs（echarts SSR 出 SVG → @resvg/resvg-js 转 PNG），
# main.py 再把 PNG 作为第一个附件交给 notify.send_discord。渲染失败就只发文字+md/html，不阻断。
CHART_PNG_ENABLED = os.environ.get("CHART_PNG_ENABLED", "1").strip().lower() not in ("0", "false", "no", "off")
# 1100×2 倍＝2200px 宽，手机上放大看标签不糊；单张 PNG 约 150~250KB（Discord 附件上限远大于此）。
CHART_PNG_WIDTH = int(os.environ.get("CHART_PNG_WIDTH", "1100"))
# PNG 版不放 dataZoom 滑块（静态图拖不动），省下底部 36px 给绘图区，标题走 ECharts title 画在图内。
CHART_PNG_HEIGHT = int(os.environ.get("CHART_PNG_HEIGHT", "520"))
CHART_PNG_SCALE = int(os.environ.get("CHART_PNG_SCALE", "2"))
# ubuntu-latest 上 workflow 会 apt-get install fonts-noto-cjk，族名即下面这个；
# 没装字体时中文会渲染成方块（豆腐块），脚本会在日志里提示。本机调试可设 "Microsoft YaHei"。
CHART_PNG_CJK_FAMILY = os.environ.get("CHART_PNG_CJK_FAMILY", "Noto Sans CJK SC")
CHART_PNG_NODE = os.environ.get("CHART_PNG_NODE", "node")
CHART_PNG_TIMEOUT = int(os.environ.get("CHART_PNG_TIMEOUT", "120"))
# 成品小于这个字节数基本就是「空白图」（例如字体缺失导致只剩坐标轴），宁可不发图片。
CHART_PNG_MIN_BYTES = int(os.environ.get("CHART_PNG_MIN_BYTES", "20000"))
