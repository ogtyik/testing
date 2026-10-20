# -*- coding: utf-8 -*-
"""美股盤前簡報 — 配置（模型 / 標的 / 數據源 / 樣式）"""
import os
from dotenv import load_dotenv

load_dotenv()

# ---------- NVIDIA 模型（OpenAI 兼容、流式 + 思考鏈） ----------
NVIDIA_BASE_URL = "https://integrate.api.nvidia.com/v1"
NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
NVIDIA_MODEL = os.getenv("NVIDIA_MODEL", "nvidia/nemotron-3-ultra-550b-a55b")
LLM_TEMPERATURE = 1.0
LLM_TOP_P = 0.95
LLM_MAX_TOKENS = 16384
LLM_ENABLE_THINKING = True   # extra_body: chat_template_kwargs.enable_thinking
LLM_RETRIES = 3
LLM_TIMEOUT = 120

# ---------- 簡報日期環境變量（測試用） ----------
BRIEFING_DATE = os.getenv("BRIEFING_DATE", "")   # 空 = 使用系統日期

# ---------- 重點美股（新浪 gb_ 盤前實時） ----------
# 新浪 gb_ 字段：0名稱 1現價(盤前/收盤) 2漲跌幅% 4漲跌額 5今開 6最高 7最低 8-9 52周高低 10成交量 26昨收 27成交量
US_STOCKS = [
    # code, 繁體名, 備註
    ("AAPL", "蘋果", "iPhone/服務"),
    ("MSFT", "微軟", "雲端/AI"),
    ("NVDA", "輝達", "AI晶片"),
    ("GOOGL", "Alphabet", "搜尋/雲端/AI"),
    ("AMZN", "亞馬遜", "電商/雲端"),
    ("META", "Meta", "社群/AI"),
    ("TSLA", "特斯拉", "電動車"),
    ("AVGO", "博通", "晶片/基建"),
    ("AMD", "超微半導體", "CPU/GPU"),
    ("NFLX", "奈飛", "串流"),
]

# ---------- 美股指數（新浪 gb_$ 昨收） ----------
US_INDEXES = [
    # sina_code, 繁體名
    ("gb_$dji", "道瓊斯工業指數"),
    ("gb_$inx", "標普500指數"),
    ("gb_$ixic", "納斯達克綜合指數"),
]

# ---------- 美股期貨（新浪 hf_ 盤前實時） ----------
US_FUTURES = [
    # sina_code, 繁體名, 對應現貨
    ("hf_ES", "標普500期貨", "標普500指數"),
    ("hf_NQ", "納斯達克期貨", "納斯達克指數"),
    ("hf_YM", "道瓊斯期貨", "道瓊斯指數"),
]

# ---------- 大宗商品與資產（新浪 hf_ 實時） ----------
COMMODITIES = [
    # sina_code, 繁體名, 類別
    ("hf_BTC", "比特幣", "加密貨幣"),
    ("hf_GC", "紐約黃金", "貴金屬"),
    ("hf_SI", "紐約白銀", "貴金屬"),
    ("hf_HG", "美銅", "工業金屬"),
    ("hf_CL", "紐約原油", "能源"),
    ("hf_NG", "美國天然氣", "能源"),
]

# ---------- 外匯（新浪 fx_s 實時） ----------
FX_PAIRS = [
    # sina_code, 繁體名, 顯示方向（price = 每1單位外幣兌美元）
    ("fx_seurusd", "歐元兌美元", "EUR/USD"),
    ("fx_susdjpy", "美元兌日圓", "USD/JPY"),
    ("fx_sgbpusd", "英鎊兌美元", "GBP/USD"),
]

# ---------- yfinance 補充（VIX / DXY / 亞洲 / 歐洲；runner 可用，本機可能限流） ----------
YF_QUOTES = [
    # yf_sym, 繁體名, 類別
    ("^VIX", "VIX恐慌指數", "vol"),
    ("DX-Y.NYB", "美元指數DXY", "fx"),
    ("^N225", "日經225", "asia"),
    ("^KS11", "韓國KOSPI", "asia"),
    ("^GDAXI", "德國DAX", "europe"),
    ("^FCHI", "法國CAC40", "europe"),
    ("^FTSE", "英國富時100", "europe"),
]

# 亞洲/歐洲 yfinance 指數的收盤/盤中判斷
YF_INDEX_LAST = ["^N225", "^KS11"]     # 北京 20:30 時已收盤
YF_INDEX_INTRADAY = ["^GDAXI", "^FCHI", "^FTSE"]  # 北京 20:30 時歐洲盤中

# ---------- 美債收益率（FRED 主 + yfinance 備用） ----------
FRED_RATES_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
FRED_RATES_IDS = "DGS2,DGS10,DGS30"
FRED_RATES_NAMES = {"DGS2": "2年期", "DGS10": "10年期", "DGS30": "30年期"}
YF_RATES = [  # 備用（yfinance），與 FRED 一一對應
    ("^IRX", "13週", "DGS3M"),
    ("^FVX", "5年期", "DGS5"),
    ("^TNX", "10年期", "DGS10"),
    ("^TYX", "30年期", "DGS30"),
]

# ---------- 油金比 ----------
OIL_SYMBOL = "CL=F"     # yfinance 30日序列
GOLD_SYMBOL = "GC=F"

# ---------- 財報日曆（yfinance，未來7天） ----------
EARNINGS_STOCKS = ["AAPL", "MSFT", "NVDA", "GOOGL", "AMZN", "META", "TSLA", "AVGO", "AMD", "NFLX"]
EARNINGS_LOOKAHEAD_DAYS = 7

# ---------- 美東夏令時（影響"盤前"窗口判斷，僅用於標註，不影響 cron） ----------
US_DST_MONTHS = (3, 11)  # 3月第二個週日開始 / 11月第一個週日結束（含義上）

# ---------- 樣式 ----------
CHART_STYLE = {
    "up": "#DC2626",      # 美股慣例：紅漲
    "down": "#2563EB",    # 藍跌
    "flat": "#9CA3AF",
    "spot": "#111827",
    "grid": "#E5E7EB",
}
ECHARTS_CDN = "https://cdn.jsdelivr.net/npm/echarts@5/dist/echarts.min.js"

# ---------- Discord ----------
DISCORD_WEBHOOK_URL = os.getenv("DISCORD_WEBHOOK_URL", "")
