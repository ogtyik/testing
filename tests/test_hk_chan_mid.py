"""港股版「纏論中樞下沿（ZD）當支撐共振」的契約測試（2026-12-19，對齊美股版）。

跑法：python -m pytest tests/test_hk_chan_mid.py -q
只驗口徑與圖上幾何，不需要連網、不需要 pkl。
"""
import os
import sys

import pandas as pd
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scanners import pullback as pb            # noqa: E402
from core import chan_levels as cl             # noqa: E402


def _frame(n=40):
    dates = pd.bdate_range("2026-01-01", periods=n)
    px = [10.0 + (k % 5) * 0.2 for k in range(n)]
    return pd.DataFrame({"Date": dates.date, "Open": px, "High": [x + 0.3 for x in px],
                         "Low": [x - 0.3 for x in px], "Close": px, "Volume": 1e6})


def _row(direction="做多"):
    return {"symbol": "0700", "direction": direction, "score": 100.0,
            "chan_mid": 10.5, "chan_mid_kind": "zd", "chan_mid_zd": 10.5, "chan_mid_zg": 11.5,
            "chan_mid_from": "2026-01-20", "chan_mid_to": "2026-02-10",
            "chan_mid_units": 5, "chan_mid_level": 2, "chan_mid_width_pct": 9.1}


# ── 1. chan_levels 口徑 ──────────────────────────────────────────────
def test_defaults_use_lower_edge():
    assert cl.DEFAULTS["level"] == "zd"


def test_for_frame_mirrors_zd_zg():
    c = [{"mid": 11.0, "zg": 11.5, "zd": 10.5, "sdt": "a", "edt": "b",
          "level": 2, "units": 5, "width_pct": 9.1, "age_bars": 10, "i1": 0, "i2": 1}]
    m = cl.for_frame(c, flip=True)[0]
    assert (m["zg"], m["zd"], m["mid"]) == (-10.5, -11.5, -11.0)


def test_pick_support_prefers_nearest_lower_edge():
    cs = [{"mid": 10.0, "zg": 10.5, "zd": 9.5, "sdt": "a", "edt": "b",
           "level": 1, "units": 4, "width_pct": 8.0, "age_bars": 5, "i1": 0, "i2": 9},
          {"mid": 11.0, "zg": 11.5, "zd": 10.5, "sdt": "c", "edt": "d",
           "level": 2, "units": 5, "width_pct": 9.1, "age_bars": 3, "i1": 0, "i2": 9}]
    sup = cl.pick_support(cs, 10.6, 0.5, {"level": "zd"})
    assert sup["p"] == 10.5 and sup["kind"] == "zd"


def test_pick_support_drops_broken_and_far_centers():
    broken = [{"mid": 10.0, "zg": 10.5, "zd": 9.5, "sdt": "a", "edt": "b",
               "level": 1, "units": 4, "width_pct": 8.0, "age_bars": 5, "i1": 0, "i2": 9}]
    assert cl.pick_support(broken, 8.0, 0.5, {"level": "zd"}) is None   # 水平在現價上方 3×ATR＝已跌穿
    assert cl.pick_support(broken, 9.2, 0.5, {"level": "zd"}) is None   # 插破下沿超過 touch_tol
    assert cl.pick_support(broken, 15.5, 0.5, {"level": "zd"}) is None  # 水平在現價下方 >10×ATR＝無關
    assert cl.pick_support(broken, 9.6, 0.5, {"level": "zd"})["p"] == 9.5  # 貼著下沿 → 採用


# ── 2. 圖上幾何 ──────────────────────────────────────────────────────
def test_marks_draw_box_and_lower_edge_line():
    d = _frame()
    pos = {str(x): i for i, x in enumerate(d["Date"])}
    marks = pb._build_marks(_row(), d, pos)
    cs = [m for m in marks if m.get("role") == "center"]
    rects = [m for m in cs if m["type"] == "rect"]
    hlines = [m for m in cs if m["type"] == "hline"]
    assert rects and hlines, "中樞框與水平線都要畫"
    assert (rects[0]["p1"], rects[0]["p2"]) == (10.5, 11.5)
    assert rects[0]["label"] == "中樞 L2"          # 框窄，標籤只留級別
    assert rects[0]["rpos"] == "insideTopLeft"      # 做多時下沿線佔框底，文字擺框頂
    assert rects[0]["border"] is False             # 不畫四邊框（豎邊會壓在陰陽燭上）
    main = [h for h in hlines if h.get("label")][0]
    assert main["p"] == 10.5                       # 主線＝框下沿
    assert main["lpos"] == "end"                   # 標籤掛右端點（前端貼邊時自動回退左端）
    assert "中樞下沿" in main["label"]
    edge = [h for h in hlines if not h.get("label")]
    assert len(edge) == 1 and edge[0]["p"] == 11.5  # 另一條橫邊（無標籤），框只剩兩條橫線


def test_short_label_reads_upper_edge():
    d = _frame()
    pos = {str(x): i for i, x in enumerate(d["Date"])}
    marks = pb._build_marks(_row("做空"), d, pos)
    cs = [m for m in marks if m.get("role") == "center"]
    hl = [m for m in cs if m["type"] == "hline" and m.get("label")][0]
    rc = [m for m in cs if m["type"] == "rect"][0]
    assert "中樞上沿" in hl["label"]                # 做空的 zd 是原上沿，標籤不能騙人
    # 做空的 zd 數值＝原框底（10.5），主水平線貼框底 → 框文字擺框頂，避免壓線
    assert rc["rpos"] == "insideTopLeft"
    assert rc["border"] is False
    edge = [m for m in cs if m["type"] == "hline" and not m.get("label")]
    assert len(edge) == 1 and edge[0]["p"] == 11.5  # 框的另一條橫邊（zd=10.5，補邊在 11.5）


def test_no_chan_fields_no_center_marks():
    d = _frame()
    pos = {str(x): i for i, x in enumerate(d["Date"])}
    row = _row()
    row["chan_mid"] = None
    assert not [m for m in pb._build_marks(row, d, pos) if m.get("role") == "center"]


# ── 3. row 欄位與 legacy parity（源碼層契約）─────────────────────────
def test_legacy_path_skips_centers_and_chan_fields():
    src = open(os.path.join(ROOT, "scanners", "pullback.py"), encoding="utf-8").read()
    # 中樞計算必須被 legacy 擋住
    assert "_cm_p.get('enabled', True)) and not rules.get('legacy')" in src
    # 共振池上限只在 production 寫，且空中樞清單時分母退回 5
    assert "row['hit_confluence_max'] = 6 if chan_centers else 5" in src
    # chan 欄位賦值必須全部落在 legacy 判斷之後（row 字面量裡不能再出現）
    import re
    m = re.search(r"row = \{(.*?)'score': round\(score, 1\)\}", src, re.S)
    assert m, "找不到 row 字面量"
    body = "\n".join(ln for ln in m.group(1).splitlines() if not ln.strip().startswith("#"))
    assert "'chan_mid" not in body and "hit_confluence_max" not in body


# ── 4. config 與前端接線 ─────────────────────────────────────────────
def test_config_section_is_wired():
    import yaml
    cfg = yaml.safe_load(open(os.path.join(ROOT, "config", "scan_config.yaml"), encoding="utf-8"))
    cm = (cfg["scanners"]["pullback"] or {}).get("chan_mid") or {}
    assert cm.get("enabled") is True
    assert cm.get("level") == "zd"
    assert float(cm.get("bonus") or 0) > 0 and int(cm.get("max_out") or 0) == 4
    html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
    assert "hit_confluence_max" in html
    assert 'lpos==="end"' in html and "dates.length-8" in html    # 貼右邊界時回退左端
    assert "mk.rpos" in html                                     # 中樞框文字位置聽後端
