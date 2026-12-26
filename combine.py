"""combine — 合併所有 worker 產出 → 統一 results.json + klines/ + 榜單 MD + summary。

用法:
  python combine.py --shards-dir output/STAMP/shards --out-dir site [--web-dir web] [--keep-site]
"""

from __future__ import annotations


import sys as _sys
for _s in (_sys.stdout, _sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:
        pass

import argparse
import base64
import glob
import importlib
import json
import os
import re
import shutil
import sys
import zlib
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core import hermes_core as hc  # noqa: E402

SCANNER_MODULES = {
    "fake_breakout": "scanners.fake_breakout",
    "pullback": "scanners.pullback",
    "vcp": "scanners.vcp",
    "head_shoulder": "scanners.head_shoulder",
    "momentum": "scanners.momentum",
    "bottom_base": "scanners.bottom_base",   # 2026-12-07 自美股版移植
    "chanlun": "scanners.chanlun",           # 2026-12-18 自美股版移植（預設關閉）
}
SCANNER_LABELS = {
    "fake_breakout": "假突破／破底翻",
    "pullback": "破底翻回踩（回調買點）",
    "vcp": "VCP／杯柄",
    "head_shoulder": "雙頂雙底回調",
    "momentum": "動量回調買點",
    "bottom_base": "底部橫盤/歷史低點base",   # 2026-12-07 自美股版移植
    "chanlun": "纏論結構（筆／線段／中樞／三買三賣／背馳）",   # 2026-12-18 自美股版移植
}


# ---- 港版顯示標準化（combine 層，只影響顯示欄位，不動引擎鍵名與判定）----
#   引擎移植自美股版，pattern／label／logic 是簡繁混雜（例：假突破确认、破线日、缩量整理）。
#   這裡做一次單向簡→繁，只覆蓋實際出現过的簡體专属字，避免把「面／台／干」這類兩邊同形的字誤轉。
SIMP_TO_TRAD = {
    "线": "線", "确": "確", "顶": "頂", "缩": "縮", "阶": "階", "筹": "籌", "码": "碼",
    "轴": "軸", "盘": "盤", "动": "動", "调": "調", "体": "體", "图": "圖", "归": "歸",
    "号": "號", "术": "術", "难": "難", "观": "觀", "规": "規", "对": "對", "与": "與",
    "并": "並", "击": "擊", "极": "極", "额": "額", "货": "貨", "币": "幣", "风": "風",
    "险": "險", "报": "報", "计": "計", "进": "進", "趋": "趨", "势": "勢", "双": "雙",
    "买": "買", "卖": "賣", "汇": "匯", "证": "證", "无": "無", "为": "為", "让": "讓",
    "认": "認", "应": "應", "实": "實", "时": "時", "间": "間", "过": "過", "从": "從",
    "这": "這", "来": "來", "个": "個", "们": "們", "总": "總", "备": "備", "语": "語",
}
_TRAD_TABLE = str.maketrans(SIMP_TO_TRAD)
try:                                    # zhconv 是正規簡繁轉換器（處理「里/裡、干/幹、于/於」這種
    from zhconv import convert as _zh_convert   # 一字多形」的情況）；沒裝就退回上面的對照表

    def _to_trad(s: str) -> str:
        try:
            return _zh_convert(s, "zh-hant")
        except Exception:
            return s.translate(_TRAD_TABLE)
except Exception:  # pragma: no cover
    def _to_trad(s: str) -> str:
        return s.translate(_TRAD_TABLE)
# 顯示欄位白名單：這些 key 底下的「字串」會被轉換（鍵名本身不轉，引擎欄位契約不變）
_DISPLAY_KEYS = {"pattern", "stage", "logic", "zone", "label", "volume_feature",
                 "slowdown_feature", "signal_kind", "entry_status", "direction_text",
                 "note", "title"}
# 不要把數值欄或日期欄誤當文字轉
_SKIP_KEYS = {"symbol", "scanner", "direction", "color", "role", "type", "shape",
              "date", "dates", "d", "d1", "d2", "id", "band"}


def localize_display(obj, key_hint: str = ""):
    """遞迴把顯示欄位轉成繁體（只轉字串值；dict 的 key 一律不動）。"""
    if isinstance(obj, str):
        if key_hint in _DISPLAY_KEYS or key_hint == "":
            return _to_trad(obj)
        return obj
    if isinstance(obj, dict):
        return {k: (v if k in _SKIP_KEYS else localize_display(v, str(k))) for k, v in obj.items()}
    if isinstance(obj, list):
        return [localize_display(x, key_hint) for x in obj]
    return obj


def apply_list_filters(scanner: str, hits: list[dict]) -> list[dict]:
    try:
        mod = importlib.import_module(SCANNER_MODULES[scanner])
        lf = mod.get_list_filters() or {}
    except Exception:
        lf = {}
    out = []
    for h in hits:
        det = h.get("detail") or {}
        if "score_min" in lf and (h.get("score") or 0) < lf["score_min"]:
            continue
        if "conf_min" in lf:
            conf = det.get("hit_confluence")
            if conf is not None and conf < lf["conf_min"]:
                continue
        if "s200_touch_list_max" in lf:
            t = det.get("s200_touch_count")
            if t is not None and t > lf["s200_touch_list_max"]:
                continue
        out.append(h)
    return out


_DIR_MAP = {"long": "做多", "buy": "做多", "1": "做多",
            "short": "做空", "sell": "做空", "-1": "做空"}


def normalize_direction(h: dict) -> dict:
    """方向欄統一成「做多／做空」。看板的勾選框是 做多/做空，`render()` 用
    `!f.dirs.has(h.direction)` 過濾，所以任何引擎寫成 "long"/"short" 會讓那些列整批消失
    （動量引擎 2026-12-02 就是這樣被隱形）。舊產物在重建成 site 時也靠這裡補齊。"""
    d = str(h.get("direction") or "").strip()
    nd = _DIR_MAP.get(d.lower())
    if nd:
        h["direction"] = nd
        det = h.get("detail")
        if isinstance(det, dict) and _DIR_MAP.get(str(det.get("direction") or "").lower()):
            det["direction"] = nd
    return h


def attach_entry(h: dict, klines: dict, cfg: dict | None = None) -> None:
    """進場日＝信號日的**下一根**（使用者 2026-12-03：進場只是參考，統一設第二天）。

    信號日取 `trigger_date`（回調/回踩觸發日；head_shoulder 的 pullback_date 與之同根），
    沒有才退回 `confirm_date`。進場價參考值＝次日開盤；做多若次日開盤低於信號日收盤
    (1-entry_gap_down_pct%) 就標「裂口下開（未進場）」，不假裝成交；做空鏡像。
    注意：引擎原本的 `entry_price`（回踩價/買停損價）仍保留在 levels.entry，兩者並存、
    看板可直接對照，避免過去那種「11-24 的進場價配 12-01 的信號日」混用。
    """
    cfg = cfg or {}
    if not bool(cfg.get("next_day", cfg.get("entry_next_day", True))):
        return
    kl = klines.get(h.get("symbol")) or {}
    dts = kl.get("dates") or []
    sig = h.get("trigger_date") or h.get("pullback_date") or h.get("confirm_date")
    if not dts or not sig or not kl.get("o") or not kl.get("c"):
        return
    sig = str(sig)[:10]
    if sig not in dts:
        return
    i = dts.index(sig)
    if i + 1 >= len(dts):
        h["entry_status"] = "信號日為最後一根（次日尚未開盤）"
        return
    c_sig, o_next = float(kl["c"][i]), float(kl["o"][i + 1])
    tol = float(cfg.get("gap_down_pct", cfg.get("entry_gap_down_pct", 1.0))) / 100.0
    longish = str(h.get("direction")) != "做空"
    gapped = (o_next < c_sig * (1.0 - tol)) if longish else (o_next > c_sig * (1.0 + tol))
    h["signal_date_ref"] = sig
    h["entry_date"] = dts[i + 1]
    h["entry_price_next_open"] = round(o_next, 4)
    h["entry_status"] = "裂口下開（未進場）" if gapped else ("次日開盤進場" if longish else "次日開盤進場（空）")
    det = h.setdefault("detail", {})
    det.update({"signal_date_ref": sig, "entry_date": h["entry_date"],
                "entry_price_next_open": h["entry_price_next_open"], "entry_status": h["entry_status"]})
    h.setdefault("levels", {})["entry_date"] = h["entry_date"]
    for m in h.get("marks") or []:
        if m.get("type") == "point" and m.get("role") == "trigger" and not m.get("d"):
            m["d"] = h["entry_date"]


def signal_date(h: dict) -> str:
    for k in ("trigger_date", "pullback_date", "confirm_date", "event_date"):
        if h.get(k):
            return h[k]
    return ""


def attach_wave(h: dict, klines: dict) -> None:
    """2026-12-08 自美股版移植波浪資訊層（美股 2026-12-07 使用者核准採用）：
    wave_stage／wave_agreed／wave_alert／wave_stage5／wave_stage10。
    只加資訊欄位：不改命中數／排序／過濾。切片到信號日為止（防 look-ahead）。
    實測依據（美股日線 262 hits forward-return）：agreed win 66.7%/+3.40% vs disagree 52.0%/−0.27%；
    wave5_late win 14.3%/−6.37%；abc_corrective win 42.5%/med −0.70% → 警戒/觀察標籤。"""
    kl = klines.get(h.get("symbol")) or {}
    dates = kl.get("dates") or []
    if not dates:
        return
    sd = str(signal_date(h) or "")[:10]
    n = len(dates)
    if sd:
        for i in range(n - 1, -1, -1):
            if dates[i] <= sd:
                n = i + 1
                break
    if n < 60:
        return
    try:
        from core import wave_lib
        lay = wave_lib.wave_layer(kl["h"][:n], kl["l"][:n], kl["c"][:n], h.get("direction"))
        det = h.setdefault("detail", {})
        det["wave_stage"] = lay["stage"]
        det["wave_stage5"] = lay["stage5"]      # 雙閾值各自 stage（看板顯示用）
        det["wave_stage10"] = lay["stage10"]
        det["wave_agreed"] = bool(lay["agreed"])
        det["wave_alert"] = lay["alert"]
    except Exception:
        pass    # 資訊層壞了不拖垮 combine


# Windows 保留名不能當檔名（CON.json 這種在 Windows 解壓/讀取會失敗），
# 這類代號的 K 線寫成 <sym>~.json，前端 getKline() 會自動 fallback。
_WIN_RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$", re.I)


def prune_wave_lines(hits: list[dict]) -> int:
    """2026-12-18（自美股版移植）：VCP 圖上「只留收縮框」，前期上漲／纏論筆／線段不畫。

    只動 marks（畫什麼），不動 hit 本身、不動分數、不動命中數——把
    config/vcp_params.yaml 的 display.vcp_wave_lines 設 true 就整批回來。
    回傳被拿掉的 mark 數，方便在 stderr 留一行可核對的紀錄。
    """
    wave_roles = {"prior_advance", "advance", "wave_leg", "seg", "bi",
                  "chan_bi", "chan_seg", "chan_center"}
    dropped = 0
    for h in hits:
        if h.get("scanner") != "vcp":
            continue
        marks = h.get("marks") or []
        keep = [m for m in marks if str(m.get("role") or "") not in wave_roles]
        if len(keep) != len(marks):
            dropped += len(marks) - len(keep)
            h["marks"] = keep
    return dropped


def kline_file(sym: str) -> str:
    return f"{sym}~.json" if _WIN_RESERVED.match(sym or "") else f"{sym}.json"


BOARD_LAUNCHER = """@echo off
rem hk-all-scanner (HK board) launcher
rem The dashboard loads data with fetch(), which browsers block on file:// URLs.
rem Double-clicking index.html shows an empty page; run this instead.
cd /d "%~dp0"
set PORT=8765
echo Starting hk-all-scanner HK board at http://127.0.0.1:%PORT%/
echo Keep this window open while you browse. Close it (or Ctrl+C) to stop.
start "" /b cmd /c "timeout /t 2 /nobreak >nul && start "" http://127.0.0.1:%PORT%/ && exit"
where python >nul 2>nul
if %errorlevel%==0 (
  python -m http.server %PORT%
) else (
  py -3 -m http.server %PORT%
)
"""


def write_board_launcher(out_dir: str) -> None:
    """site/ 內產生可雙擊的 start_board.bat：看板用 fetch() 讀 data/，file:// 會被瀏覽器擋掉。"""
    with open(os.path.join(out_dir, "start_board.bat"), "w", encoding="ascii", newline="\r\n") as fh:
        fh.write(BOARD_LAUNCHER)


def _pack_klines(klines: dict) -> dict:
    """單檔版內嵌用的 K 線：價格 2 位、均線 2 位、量取整，減少內嵌體積（不影響判定，只影響顯示）。"""
    out = {}
    for sym, kl in klines.items():
        out[sym] = {
            "symbol": kl.get("symbol", sym), "dates": kl.get("dates", []),
            "o": [round(x, 2) if x is not None else None for x in kl.get("o", [])],
            "h": [round(x, 2) if x is not None else None for x in kl.get("h", [])],
            "l": [round(x, 2) if x is not None else None for x in kl.get("l", [])],
            "c": [round(x, 2) if x is not None else None for x in kl.get("c", [])],
            "v": [int(x) if x is not None else None for x in kl.get("v", [])],
            "ma250": [round(x, 2) if x is not None else None
                      for x in (kl.get("ma250") or kl.get("ma200") or [])],
        }
    return out


def build_chan_indicator(klines: dict) -> dict:
    """纏論「指標」層的離線預計算：{代碼: [筆/線段/中樞/歷史買賣點標記]}。

    2026-12-18（自美股版移植）：纏論不再只是第 7 個引擎 —— 任何引擎的圖勾一下就要看得到
    買賣點。所以對每一檔有 K 線的股票都算一次，寫成 data/chan_marks.json；
    前端預設不勾、不載入，勾了才疊圖。單檔出錯只跳過該檔，不影響掃描結果合併。
    """
    try:
        import pandas as pd
        from core import chan_lib
        from scanners import chanlun as CL
    except Exception as exc:                       # pragma: no cover
        print(f"warn: 纏論指標層跳過（{exc}）", file=sys.stderr)
        return {}
    role_map = {"bi": "chan_bi", "seg": "chan_seg", "center": "chan_center", "signal": "chan_signal"}
    P = CL._p({})
    out = {}
    for sym, kl in klines.items():
        try:
            if not kl.get("dates") or len(kl["dates"]) < 60:
                continue
            df = pd.DataFrame({"Date": pd.to_datetime(kl["dates"]), "Open": kl["o"],
                               "High": kl["h"], "Low": kl["l"], "Close": kl["c"],
                               "Volume": kl["v"]}).reset_index(drop=True)
            res = chan_lib.analyze(df, P)
            ms = (CL._mark_bi(res, P) + CL._mark_seg(res, P)
                  + CL._mark_centers(res, P) + CL._past_marks(df, res, P, set()))
            for m in ms:
                m["role"] = role_map.get(m.get("role"), "chan_signal")
            if ms:
                out[sym] = ms
        except Exception as exc:
            print(f"warn: chan_marks {sym} {exc}", file=sys.stderr)
    return out


def build_standalone(web_dir: str, out_dir: str, results: dict, klines: dict,
                     chan_marks: dict | None = None) -> int:
    """單檔版看板 board-standalone.html：把 meta/summary/hits/klines 與 echarts 一起內嵌，
    數據以 zlib+base64 放進 window.__PACK__（前端 inflatePack 解壓），雙擊即可看，
    不需要 http 服務，也能當 Discord 附件上傳。回傳 bytes。"""
    tpl = open(os.path.join(web_dir, "index.html"), encoding="utf-8").read()
    ech = os.path.join(web_dir, "assets", "echarts.min.js")
    if os.path.exists(ech):
        js = open(ech, encoding="utf-8").read()
        if "</script" in js.lower():
            print("warn: echarts 含 </script>，單檔版改用外部 assets", file=sys.stderr)
        else:
            tpl = tpl.replace('<script src="./assets/echarts.min.js"></script>',
                              "<script>" + js + "</script>")
    pack = json.dumps({"meta": results["meta"], "summary": results["summary"],
                       "hits": results["hits"], "klines": _pack_klines(klines),
                       "chan_marks": chan_marks or {}},
                      ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    b64 = base64.b64encode(zlib.compress(pack, 9)).decode()
    if len(b64) > 9_000_000:
        print(f"warn: 單檔版 base64 已 {len(b64)/1e6:.1f} MB，Discord webhook 附件上限約 10 MB，"
              f"必要時改傳 start_board.bat + site/ 的 zip", file=sys.stderr)
    marker = '<script>\n"use strict";'
    inject = f'<script>window.__PACK__="{b64}";</script>\n{marker}'
    if marker in tpl:
        tpl = tpl.replace(marker, inject, 1)
    else:
        tpl = tpl.replace("</head>", f"<script>window.__PACK__=\"{b64}\";</script>\n</head>", 1)
    out = os.path.join(out_dir, "board-standalone.html")
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(tpl)
    return os.path.getsize(out)


def _flag(v: str) -> str:
    """把 off/on、false/true、0/1、no/yes 一律正規化成 'off'/'on'（GitHub inputs 可能傳 'false'）。"""
    s = str(v or "").strip().lower()
    if s in {"on", "true", "1", "yes", "y", "enable", "enabled"}:
        return "on"
    return "off"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--shards-dir", required=True)
    ap.add_argument("--out-dir", default="site")
    ap.add_argument("--web-dir", default="web")
    ap.add_argument("--stamp", default=None)
    ap.add_argument("--standalone", default=os.environ.get("HERMES_BUILD_STANDALONE", "off"),
                    help="是否額外產單檔版 board-standalone.html（7-8 MB，預設 off；"
                         "off/on/false/true/0/1 都接受）")
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.shards_dir, "worker_*.json")))
    if not files:
        print(f"no worker json under {args.shards_dir}", file=sys.stderr)
        sys.exit(2)

    hits_by_scanner: dict[str, list] = {}
    mom_pool: dict[str, dict] = {}
    bench_meta = None
    klines: dict[str, dict] = {}
    stats: dict[str, dict] = {}
    meta_sc = {}
    last_hist: dict[str, int] = {}
    downloaded = misses = 0
    shard_count = 0
    for fp in files:
        try:
            w = json.load(open(fp, encoding="utf-8"))
        except Exception as exc:
            print(f"skip {fp}: {exc}", file=sys.stderr)
            continue
        shard_count += 1
        downloaded += w.get("downloaded_symbols", 0)
        misses += len(w.get("miss_symbols", []))
        for sc, lst in (w.get("hits") or {}).items():
            hits_by_scanner.setdefault(sc, []).extend(lst)
            st = stats.setdefault(sc, {"pool_in_shard": 0, "liquid": 0, "too_few_bars": 0, "hits": 0})
            ws = (w.get("stats") or {}).get(sc) or {}
            for k in list(st):
                st[k] += ws.get(k, 0)
        klines.update(w.get("klines") or {})
        for sym, rel in (w.get("mom_pool") or {}).items():
            mom_pool.setdefault(sym, rel)
        if w.get("benchmark"):
            bench_meta = w["benchmark"]
        last_hist.update({str(k): int(v) for k, v in (w.get("last_dates") or {}).items()})
        meta_sc = {"period": w.get("period"), "ma_long": w.get("ma_long"),
                 "universe_excluded": (meta_sc.get("universe_excluded") or 0)
                                    + len(w.get("miss_symbols") or [])}

    # as_of（2026-12-26）：改成「全池最後一根的多數票」。
    # 舊版在 klines（只有命中股）裡取 max，0 命中時直接填今天——那會讓看板聲稱資料是今天的，
    # 把「其實落後好幾天」藏起來，正是美股 12-25 那輪的同型問題。
    if last_hist:
        asof = max(last_hist.items(), key=lambda kv: (kv[1], kv[0]))[0]
        asof_basis = "mode"
    else:
        asof = ""
        for kl in klines.values():
            if kl.get("dates"):
                asof = max(asof, kl["dates"][-1])
        asof_basis = "kline_max" if asof else "none"
    if not asof:
        # 2026-12-26：沒有任何資料就別假裝是今天。留空 + as_of_basis=none，看板顯示「—」。
        print("::warning::沒有任何 K 線資料：as_of 留空（不再回填今天，避免掩蓋資料缺失）", flush=True)

    # ---- 2026-12-26：發布前的新鮮度硬閘 ----
    # 舊版只把「數據日期」寫進 report 就照發，於是把上一輪的榜單當新榜推出去了。
    # 以基準最後一根為市場真值：落後 > freshness.max_sessions_behind（預設 1，容資料源慢一格）
    # 就 exit 2，不發布。臨時要強制發：HERMES_ALLOW_STALE=1（降級為 warning）。
    _cfg_path = os.environ.get("HERMES_SCAN_CONFIG", "config/scan_config.yaml")
    _cfg_all = hc.load_config(_cfg_path) if os.path.exists(_cfg_path) else {}
    try:
        max_behind = int((_cfg_all.get("freshness") or {}).get("max_sessions_behind", 1))
    except Exception:
        max_behind = 1
    bench_last = (bench_meta or {}).get("last_date")
    behind_sessions = hc.sessions_behind(asof, bench_last)
    _allow_stale = str(os.environ.get("HERMES_ALLOW_STALE", "")).lower() in ("1", "true", "yes", "on")
    if behind_sessions is not None and behind_sessions > max_behind:
        _msg = (f"數據落後市場 {behind_sessions} 個交易日：as_of={asof}（{asof_basis}）< "
                f"基準 {bench_last}。K 線快取沒更新或行情抓取失敗，本輪不發布"
                f"（要強制發布：HERMES_ALLOW_STALE=1）")
        if _allow_stale:
            print(f"::warning::{_msg}（HERMES_ALLOW_STALE 已設，仍發布）", flush=True)
        else:
            print(f"::error::{_msg}", flush=True)
            return 2
    elif behind_sessions is None:
        print("::warning::沒有基準最後一根（benchmark.last_date 缺失），跳過發布前新鮮度閘", flush=True)

    # ---- 第八輪步驟 2：全池百分位（20R/60R/120R/Rank）----
    #      排名必須在 combine 算：worker 是一檔一档跑的，只看得到自己 shard 內的樣本。
    from core import momentum_lib as _ml
    ranks: dict[str, dict] = {}
    if mom_pool:
        pr = {n: _ml.percentile_ranks({s2: (v or {}).get(f"rel{n}") for s2, v in mom_pool.items()})
              for n in _ml.REL_WINDOWS}
        for sym in mom_pool:
            r20, r60, r120 = (pr[20].get(sym), pr[60].get(sym), pr[120].get(sym))
            ranks[sym] = {"rel20": (mom_pool[sym] or {}).get("rel20"),
                          "rel60": (mom_pool[sym] or {}).get("rel60"),
                          "rel120": (mom_pool[sym] or {}).get("rel120"),
                          "r20": r20, "r60": r60, "r120": r120,
                          "rank_pct": _ml.composite_rank(r20, r60, r120),
                          "momentum_category": _ml.momentum_category(
                              r20, r60, r120,
                              dist_sma250=(mom_pool[sym] or {}).get("dist_sma250_pct"),
                              sma250_slope=(mom_pool[sym] or {}).get("sma250_slope")),
                          # 【課】原掃描器 cat4 是「cat1∪cat2∪cat3 裡股價在長天期均線之上、斜率>0」的那批
                          #       （momentum_rank_scanner.py:573-579）。港版長天期線＝SMA250。
                          "cat4_near_sma250": bool(
                              (mom_pool[sym] or {}).get("dist_sma250_pct") is not None
                              and (mom_pool[sym] or {}).get("dist_sma250_pct") > 0
                              and ((mom_pool[sym] or {}).get("sma250_slope") is None
                                   or (mom_pool[sym] or {}).get("sma250_slope") > 0)
                              and _ml.momentum_category(r20, r60, r120) is not None)}
    #      momentum 榜單的 rank 過濾（【課】原掃描器 cat3 用 Rank≥90 這類口徑；這裡預設 0＝不过濾）
    _cfg_path = os.environ.get("HERMES_SCAN_CONFIG", "config/scan_config.yaml")
    _cfg_all = hc.load_config(_cfg_path) if os.path.exists(_cfg_path) else {}
    mom_cfg = (_cfg_all.get("scanners", {}) or {}).get("momentum", {}) or {}
    entry_cfg = _cfg_all.get("entry", {}) or {}
    rank_min = float(mom_cfg.get("rank_min", 0) or 0)
    if rank_min > 0 and "momentum" in hits_by_scanner:
        hits_by_scanner["momentum"] = [
            h for h in hits_by_scanner["momentum"]
            if (ranks.get(h.get("symbol")) or {}).get("rank_pct") is None
            or float((ranks[h["symbol"]]["rank_pct"])) >= rank_min]

    # 港版：替每一筆補上 5 位代碼、公司名稱、板塊／種類標記（看板顯示與搜尋用）
    uni_dir = os.environ.get("HERMES_UNIVERSE_DIR", "data/universe")
    meta_map = hc.load_meta_map(uni_dir)
    cn_names = hc.load_cn_name_map(uni_dir)   # 港版：HKEX 池只有英文名，看板改顯示中文簡稱
    for sym, nm in cn_names.items():
        meta_map.setdefault(sym, {})["name_zh"] = nm
    # 港版專屬：HKEX「可賣空」名單 + 每手股數（美股沒有這兩個概念）
    short_flags = hc.load_short_flags(uni_dir)
    sf_meta = hc.load_short_flags_meta(uni_dir)

    def _decorate(h: dict) -> dict:
        sym = str(h.get("symbol") or "")
        h["code5"] = hc.to_code5(sym)
        m = meta_map.get(sym) or {}
        h["name_en"] = m.get("name") or ""              # HKEX 池的英文名稱保留
        h.setdefault("name", _to_trad(m.get("name_zh") or "") or h["name_en"])
        h.setdefault("board", m.get("board") or "")
        h.setdefault("kind", m.get("kind") or "")
        f = short_flags.get(sym)
        # None＝名單查不到（新股/ETP/被剔除），不能當成「可以做空」
        h["short_eligible"] = None if f is None else bool(f.get("short"))
        if f and f.get("board_lot"):
            h["board_lot"] = f["board_lot"]
        return h

    hits_out = []
    summary = {}
    for sc, lst in hits_by_scanner.items():
        ranked = apply_list_filters(sc, [normalize_direction(h) for h in lst])
        # 去重：同 scanner/symbol/direction/pattern 保留分高者；同股不同事件（pullback_date 不同）都保留
        best = {}
        for h in ranked:
            key = (h.get("symbol"), h.get("direction"), h.get("pattern"), h.get("pullback_date") or h.get("event_date"))
            if key not in best or (h.get("score") or 0) > (best[key].get("score") or 0):
                best[key] = h
        # 港版：先在這一層補 5 位代碼／中文名，再把顯示欄位統一繁體化，
        # 之後的排名、summary.patterns、榜單附件、看板都用同一份物件（不要在從 best.values() 重建）。
        ranked = sorted((localize_display(_decorate(h)) for h in best.values()),
                        key=lambda h: (signal_date(h), h.get("score") or 0), reverse=True)
        for i, h in enumerate(ranked, 1):
            h["id"] = f"{sc}-{i:03d}-{h.get('symbol')}"
            h["rank"] = i
            sd = signal_date(h)
            try:
                h["days_since"] = (datetime.strptime(asof, "%Y-%m-%d") - datetime.strptime(sd[:10], "%Y-%m-%d")).days
            except Exception:
                h["days_since"] = None
            mk = ranks.get(h.get("symbol"))
            if mk:
                h["momentum"] = mk
                det = h.setdefault("detail", {})
                det["momentum"] = mk
                # 2026-12-08 自美股版移植 playbook Phase 2 條件 8（RS）：rank_pct ≥ 70 → Stage2 n/8。
                # verdict 仍用 scanner 的 7 條件口徑（stage2_min_count_7）；RS 只補顯示資訊。
                if det.get("stage2_conditions") and mk.get("rank_pct") is not None:
                    det["stage2_rs_ok"] = bool(float(mk["rank_pct"]) >= 70.0)
                    det["stage2_count_8"] = int(det.get("stage2_count") or 0) + (1 if det["stage2_rs_ok"] else 0)
                    det["stage2_of"] = 8
            attach_entry(h, klines, entry_cfg)
            attach_wave(h, klines)   # 2026-12-08 波浪資訊層（只加資訊欄位，不改命中數/排序/過濾）
            hits_out.append(h)   # 已在 ranked 這一層做過 _decorate + 繁體化
        patterns = {}
        for h in ranked:
            patterns[h.get("pattern")] = patterns.get(h.get("pattern"), 0) + 1
        summary[sc] = {"label": SCANNER_LABELS.get(sc, sc), "raw_hits": len(lst),
                       "ranked_hits": len(ranked), "patterns": patterns, "stats": stats.get(sc, {})}

    # 港版：做空信號能不能真的建倉，取決於 HKEX 可賣空名單（統計進 meta，看板與榜單都引用）
    short_hits = [h for h in hits_out if str(h.get("direction")) == "做空"]
    short_stats = {
        "short_hits": len(short_hits),
        "short_not_eligible": sum(1 for h in short_hits if h.get("short_eligible") is False),
        "short_unknown": sum(1 for h in short_hits if h.get("short_eligible") is None),
        "flags_as_of": sf_meta.get("updated_as_at") or "",
        "flags_total": sf_meta.get("symbols") or 0,
        "flags_eligible": sf_meta.get("short_eligible") or 0,
    }

    # ---- VCP 圖面瘦身（2026-12-18，自美股版移植）----
    # 只留收縮框：把 role=prior_advance/seg/bi… 的浪線從 marks 拿掉（見 prune_wave_lines）。
    # 開關在 config/vcp_params.yaml：display.vcp_wave_lines（預設 false＝不畫）。
    _vcp_cfg_path = os.environ.get("HERMES_VCP_PARAMS", "config/vcp_params.yaml")
    _vcp_cfg = hc.load_config(_vcp_cfg_path) if os.path.exists(_vcp_cfg_path) else {}
    _disp_cfg = (_vcp_cfg.get("display") or {})
    _show_wave = str(_disp_cfg.get("vcp_wave_lines", False)).strip().lower() in ("1", "true", "yes", "on")
    if not _show_wave:
        _dropped = prune_wave_lines(hits_out)
        print(f"vcp wave lines hidden: -{_dropped} marks (display.vcp_wave_lines=false)", file=sys.stderr)

    # results.json
    data_dir = os.path.join(args.out_dir, "data")
    kl_dir = os.path.join(data_dir, "klines")
    os.makedirs(kl_dir, exist_ok=True)
    renamed = [s for s in klines if kline_file(s) != f"{s}.json"]
    results = {
        "meta": {
            "generated_at_utc": hc.now_utc(),
            "run_stamp": args.stamp or os.path.basename(os.path.dirname(args.shards_dir.rstrip("/"))) or "",
            "as_of_trade_date": asof,
            # 2026-12-26：as_of 口徑與落後根數寫進 meta，事後查一輪「有沒有偷懶」不用翻日誌
            "as_of_basis": asof_basis,
            "benchmark_last_date": bench_last,
            "sessions_behind_benchmark": behind_sessions,
            "last_dates": dict(sorted(last_hist.items())[-5:]),
            "shard_files": shard_count,
            "downloaded_symbols": downloaded,
            "miss_symbols": misses,
            "kline_symbols": len(klines),
            "period": meta_sc.get("period"),
            "market": "HK",
            "currency": "HKD",
            "ma_long": meta_sc.get("ma_long") or 250,
            "benchmark": (bench_meta or {}).get("symbol") if bench_meta else None,
            "universe_excluded": meta_sc.get("universe_excluded", 0),
            "short_sell": short_stats,
        },
        "summary": summary,
        "hits": hits_out,
    }
    if renamed:
        results["meta"]["windows_reserved_symbols"] = renamed
    with open(os.path.join(data_dir, "results.json"), "w", encoding="utf-8") as fh:
        json.dump(results, fh, ensure_ascii=False, separators=(",", ":"))

    for sym, kl in klines.items():
        with open(os.path.join(kl_dir, kline_file(sym)), "w", encoding="utf-8") as fh:
            json.dump({"symbol": sym, **kl}, fh, ensure_ascii=False, separators=(",", ":"))

    # 纏論指標層（2026-12-18，自美股版移植）：對每一檔 K 線預算筆／線段／中樞／歷史買賣點，
    # 前端「纏論指標（全引擎）」勾選後才載入。HERMES_CHAN_IND=off 可整段關掉。
    chan_marks: dict = {}
    if _flag(os.environ.get("HERMES_CHAN_IND", "on")) == "on":
        chan_marks = build_chan_indicator(klines)
        with open(os.path.join(data_dir, "chan_marks.json"), "w", encoding="utf-8") as fh:
            json.dump(chan_marks, fh, ensure_ascii=False, separators=(",", ":"))
        print(f"chan_marks: {len(chan_marks)} 檔 -> data/chan_marks.json", file=sys.stderr)

    # 精簡榜單 MD（Discord／step summary 用）
    rep_dir = "reports"
    os.makedirs(rep_dir, exist_ok=True)
    with open(os.path.join(rep_dir, "combined_top.md"), "w", encoding="utf-8") as fh:
        fh.write(f"# 港股形態掃描總榜（{asof}）\n\n數據日期 {asof}｜命中 {len(hits_out)} 條｜K線覆蓋 {len(klines)} 檔"
                 f"｜池 {downloaded} 檔｜流動性入圍見各引擎 stats\n")
        if short_stats["short_hits"]:
            fh.write(f"\n做空信號 {short_stats['short_hits']} 筆：HKEX 可賣空 "
                     f"{short_stats['short_hits'] - short_stats['short_not_eligible'] - short_stats['short_unknown']} 筆、"
                     f"**不在可賣空名單（形態再標準也建不了空倉）** {short_stats['short_not_eligible']} 筆、"
                     f"名單查無此代號 {short_stats['short_unknown']} 筆"
                     f"（名單版本 {short_stats['flags_as_of'] or '未知'}，全池 {short_stats['flags_eligible']}/{short_stats['flags_total']} 檔可賣空；"
                     f"旗標可用看板左側「做空僅限 HKEX 可賣空名單」過濾）\n")
        # 2026-12-16 自美股版同步：報告只列「結構成立」的 VCP（A/B 級）；C 級不進榜。
        # 要看全部請設 HERMES_REPORT_SHOW_C=1。
        show_c = str(os.environ.get("HERMES_REPORT_SHOW_C", "0")).strip() in ("1", "true", "True")
        for sc in SCANNER_MODULES:
            if sc not in summary:
                continue    # 這次沒跑的引擎（例如預設關閉的 chanlun）不要留空章節
            pool = [h for h in hits_out if h["scanner"] == sc]
            if sc == "vcp" and not show_c:
                pool = [h for h in pool
                        if ((h.get("detail") or {}).get("contraction_grade") or "") != "C"]
            lst = pool[:15]
            if not lst:
                # 空榜也要列出來：否則附件看起來只有四個掃描器（第五個引擎其實跑過了）
                st = (summary.get(sc) or {}).get("stats") or {}
                fh.write(f"\n## {SCANNER_LABELS.get(sc, sc)}\n\n本次 0 筆"
                         f"（引擎已跑：流動性池 {st.get('liquid', 0)} 檔、根數不足 {st.get('too_few_bars', 0)} 檔）\n")
                continue
            fh.write(f"\n## {SCANNER_LABELS.get(sc, sc)}\n\n| # | 代碼 | 名稱 | 形態 | 品質 | 方向 | 信號日 | 分數 |\n|---|---|---|---|---|---|---|---|\n")
            for h in lst:
                gr = ((h.get("detail") or {}).get("contraction_grade") or "") if sc == "vcp" else ""
                fh.write(f"| {h['rank']} | {h.get('code5') or h['symbol']} | {h.get('name') or ''} "
                         f"| {h.get('pattern')} | {gr or '-'} | {h.get('direction')} |"
                         f" {signal_date(h)[:10]} | {h.get('score')} |\n")

    if ranks:
        with open(os.path.join(data_dir, "ranks.json"), "w", encoding="utf-8") as fh:
            json.dump({"meta": {"generated_at_utc": hc.now_utc(), "benchmark": bench_meta,
                                "pool_size": len(ranks)}, "ranks": ranks},
                      fh, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(data_dir, "summary.json"), "w", encoding="utf-8") as fh:
        json.dump({"meta": results["meta"], "summary": summary}, fh, ensure_ascii=False, indent=1)

    # web 靜態檔複製到 site/（保留已生成的 data/）
    if args.web_dir and os.path.isdir(args.web_dir):
        for entry in os.listdir(args.web_dir):
            src = os.path.join(args.web_dir, entry)
            dst = os.path.join(args.out_dir, entry)
            if os.path.isdir(src):
                if os.path.exists(dst):
                    shutil.rmtree(dst)
                shutil.copytree(src, dst)
            else:
                shutil.copy2(src, dst)

    # CNAME → site/：GitHub Pages 自訂域名靠倉庫根目錄的 CNAME 檔。
    # deploy_pages 是把 site/ 以 orphan 提交強推去 public 倉，倉裡其他檔案
    # （包含 GitHub 設域名時自動 commit 的 CNAME）每次都會被推掉、域名失效；
    # 把 CNAME 收進 site/ 一起推，域名就不會再消失（2026-12-08）。
    cname_src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "CNAME")
    if os.path.isfile(cname_src):
        shutil.copy2(cname_src, os.path.join(args.out_dir, "CNAME"))
    else:
        print("warn: 倉庫根目錄沒有 CNAME 檔，跳過（Pages 自訂域名會失效）", file=sys.stderr)

    write_board_launcher(args.out_dir)
    standalone = _flag(args.standalone)
    sa_bytes = 0
    if standalone == "on" and args.web_dir and os.path.isdir(args.web_dir):
        sa_bytes = build_standalone(args.web_dir, args.out_dir, results, klines, chan_marks)
    print(json.dumps({"as_of": asof, "hits": len(hits_out), "kline_files": len(klines),
                      "standalone": standalone, "standalone_bytes": sa_bytes,
                      "short_sell": short_stats,
                      "by_scanner": {k: v["ranked_hits"] for k, v in summary.items()}}, ensure_ascii=False))


if __name__ == "__main__":
    # 2026-12-26：main() 現在會回 2（數據落後閘）——原本直接呼叫會把返回值丟掉、恆為 exit 0，
    # CI 就看不到攔截。
    raise SystemExit(main() or 0)
