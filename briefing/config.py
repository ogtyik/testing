# -*- coding: utf-8 -*-
"""全局配置：行情代码、ADR 折算比、图表风格常量。"""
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

# ---------- NVIDIA API ----------
NVIDIA_API_KEY = os.environ.get("NVIDIA_API_KEY", "")
NVIDIA_BASE_URL = os.environ.get("NVIDIA_BASE_URL", "https://integrate.api.nvidia.com/v1")
NVIDIA_MODEL = os.environ.get("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
# 金融简报需要稳定、可复现的判断 → 低温 0.3（原用户参考示例为 1.0，审查两轮建议降；
# 若想恢复高多样性可改回 1.0 / 0.95）
NVIDIA_TEMPERATURE = 0.3
NVIDIA_TOP_P = 0.85
NVIDIA_MAX_TOKENS = 16384
NVIDIA_ENABLE_THINKING = True

# ---------- Discord 推送（可选）----------
DISCORD_WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL", "")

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

# ---------- ADR 折算（新浪美股代码 + 与港股的兑换比例）----------
# 折算港股參考價(HKD) = ADR價(USD) × USDHKD ÷ ratio；折溢價 = (折算價 - 港股昨收) / 港股昨收
# 註：ratio 會因拆股/合股而變化，需定期核對（騰訊1:1、阿里1:8、美團1:2、京東1:2、百度1:8、網易1:5(2020-09-30起)）
ADR_MAP = {
    "0700.HK":  {"gb": "gb_tcehy", "name": "騰訊控股", "ratio": 1},
    "9988.HK":  {"gb": "gb_baba",  "name": "阿里巴巴-W", "ratio": 8},
    "3690.HK":  {"gb": "gb_mpngy", "name": "美團-W", "ratio": 2},
    "9618.HK":  {"gb": "gb_jd",    "name": "京東集團-SW", "ratio": 2},
    "9888.HK":  {"gb": "gb_bidu",  "name": "百度集團-SW", "ratio": 8},
    "9999.HK":  {"gb": "gb_ntes",  "name": "網易-S", "ratio": 5},
    "Pinduoduo": {"gb": "gb_pdd",  "name": "拼多多", "ratio": 4, "hk": None},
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

# ---------- 商品（新浪期货代码）----------
COMMODITY_SINA = {"WTI原油": "hf_CL", "COMEX黃金": "hf_GC"}

# ---------- 图表风格（牛熊街货双向条形图，与原豆包任务保持一致）----------
CHART_STYLE = {
    "bull_color": "#2563EB",   # 牛证：蓝色
    "bear_color": "#DC2626",   # 熊证：红色
    "spot_color": "#111827",   # 现货价
    "grid_color": "#E5E7EB",
}
