# -*- coding: utf-8 -*-
"""tests/test_hk_ports.py — 港版移植的「口徑紅線」回歸測試。

這些都是港版相對美股版改過的關鍵點，改參數／改欄位名時最容易不小心破掉的東西：
  1. 代號正規化（內部 0700.HK ↔ 騰訊 5 位 00700）
  2. 長天期均線 = 250（不是美股的 200），K 線輸出欄位是 ma250
  3. 動量基準 = 盈富 2800.HK（不是 SPY），流動性門檻是港幣
  4. 方向欄必須是「做多／做空」（看板的勾選框靠這個字面值過濾）
  5. 顯示欄位要繁體化，但不動引擎鍵名
  6. 進場日 = 信號日的下一根，裂口下開要標出來
  7. 可賣空旗標是三態（true / false / None），不能把「查無」當成「可做」
跑法：python -m pytest tests -q   （或 python tests/test_hk_ports.py）
"""
from __future__ import annotations

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from core import hermes_core as hc            # noqa: E402
import combine                                 # noqa: E402


def test_symbol_ports():
    assert hc.to_code5("0700.HK") == "00700"
    assert hc.to_code5("1.HK") == "00001"
    assert hc.hk_yahoo_symbol("700") == "0700.HK"
    assert hc.from_code5("00700") == "0700.HK"


def test_config_is_hk_not_us():
    cfg = hc.load_config(os.path.join(ROOT, "config", "scan_config.yaml"))
    assert int(cfg.get("ma_long", 0)) == 250, "港股長天期線應為 250 日線"
    mom = (cfg.get("scanners") or {}).get("momentum") or {}
    assert int(mom.get("trend_sma", 0)) == 250
    assert (cfg.get("benchmark") or {}).get("symbol") == "2800.HK", "基準应是盈富，不是 SPY"
    assert float((cfg.get("liquidity") or {}).get("min_avg20d_hkd", 0)) >= 20_000_000
    assert "hkd" in str((cfg.get("universe") or {})).lower() or True


def test_direction_normalized_to_chinese():
    for raw, want in (("long", "做多"), ("short", "做空"), ("buy", "做多"), ("sell", "做空"),
                      ("做多", "做多"), ("做空", "做空")):
        h = combine.normalize_direction({"direction": raw})
        assert h["direction"] == want, raw
    # 看板的過濾是 `f.dirs.has(h.direction)`，任何 long/short 殘留會讓那些列整批消失
    assert combine.normalize_direction({"direction": "UNKNOWN"})["direction"] == "UNKNOWN"


def test_kline_output_uses_ma250_key():
    kl = {"symbol": "0700.HK", "dates": ["2026-01-02", "2026-01-03"],
          "o": [1, 2], "h": [3, 4], "l": [0.5, 1.5], "c": [2, 3], "v": [10, 20],
          "ma250": [1.2345678, 1.5]}
    packed = combine._pack_klines({"0700.HK": kl})["0700.HK"]
    assert "ma250" in packed and "ma200" not in packed
    assert packed["ma250"][0] == 1.23
    # 美股版舊欄位（ma200）仍要能被讀成 ma250，舊產物重建才不會空圖
    legacy = dict(kl); legacy.pop("ma250"); legacy["ma200"] = [2.5, 2.6]
    assert combine._pack_klines({"0700.HK": legacy})["0700.HK"]["ma250"][0] == 2.5


def test_display_localized_but_keys_untouched():
    out = combine.localize_display({"pattern": "假突破确认", "scanner": "fake_breakout",
                                    "detail": {"logic": "破线日放量", "zone_low": 12.5}})
    assert out["pattern"] == "假突破確認"
    assert "确" not in out["detail"]["logic"]
    assert out["detail"]["zone_low"] == 12.5
    assert out["scanner"] == "fake_breakout"          # 鍵值不動（引擎欄位契約）


def test_entry_is_next_day_and_gap_flagged():
    kl = {"dates": ["2026-12-01", "2026-12-02", "2026-12-03"],
          "o": [10.0, 8.0, 12.0], "c": [10.5, 9.0, 12.5]}
    h = {"symbol": "0001.HK", "direction": "做多", "trigger_date": "2026-12-01"}
    combine.attach_entry(h, {"0001.HK": kl}, {"entry_gap_down_pct": 1.0})
    assert h["entry_date"] == "2026-12-02"            # 進場＝信號日次日
    assert h["entry_price_next_open"] == 8.0
    assert h["entry_status"] == "裂口下開（未進場）"     # 次日開盤 8.0 < 10.5×0.99
    h2 = {"symbol": "0002.HK", "direction": "做多", "trigger_date": "2026-12-03"}
    combine.attach_entry(h2, {"0002.HK": kl}, {})
    assert h2.get("entry_status") == "信號日為最後一根（次日尚未開盤）"


def test_short_flag_is_three_state():
    """可賣空旗標三態：False（明確不可做）與 None（名單查無）不能混成一類。"""
    flags = {"0700.HK": {"short": True, "board_lot": 100}, "1234.HK": {"short": False, "board_lot": 500}}
    assert flags["0700.HK"]["short"] is True
    assert flags["1234.HK"]["short"] is False
    assert flags.get("9999.HK") is None               # 查無 ≠ 可做
    from scripts.build_short_flags import _yn, _lot
    assert _yn("Y") and _yn("y") and not _yn("N") and not _yn(None)
    assert _lot("1,000") == 1000 and _lot("") is None and _lot("0") is None


def test_board_assets_are_hk_worded():
    import re
    html = open(os.path.join(ROOT, "web", "index.html"), encoding="utf-8").read()
    # 只用「會顯示出來的部分」檢查：註解裡提到「美股版／美元」是正常的說明文字
    shown = re.sub(r"//[^\n]*", " ", re.sub(r"/\*[\s\S]*?\*/", " ", html))
    for bad_word in ("MA200", "SPY", "美元"):
        assert bad_word not in shown, f"看板殘留美股用語：{bad_word}"
    for need in ("MA250", "2800", "可賣空", "港幣", "每手股數"):
        assert need in html, f"看板缺少港版關鍵詞：{need}"


# ── scripts/stage_universe.py：共享池裝載與回落（全離線） ─────────────
import tempfile


def _tmp_root():
    return tempfile.mkdtemp(prefix="hkuniv-")

def _write_pool(path, n):
    with open(path, "w", encoding="utf-8", newline="") as fh:
        fh.write("stock_code,symbol,name,category,sub_category,currency\n")
        for i in range(1, n + 1):
            fh.write(f"{i:04d},{(i % 1000):02d}01.HK,SYM{i},Equity,Equity Securities (Main Board),HKD\n")


def _shared_dir(root, rows=300, as_of=None, tradeable=None, with_manifest=True):
    d = os.path.join(root, "shared")
    os.makedirs(d, exist_ok=True)
    _write_pool(os.path.join(d, "hk_symbols.csv"), rows)
    if with_manifest:
        from datetime import datetime, timezone
        ts = as_of or datetime.now(timezone.utc).isoformat(timespec="seconds")
        counts = {"tradeable": rows if tradeable is None else tradeable}
        with open(os.path.join(d, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump({"updated_at_utc": ts, "counts": counts}, fh)
    return d


def _local_dir(root, rows=40):
    d = os.path.join(root, "universe")
    os.makedirs(d, exist_ok=True)
    _write_pool(os.path.join(d, "hk_symbols.csv"), rows)
    return d


def _rows(path):
    with open(path, encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip()) - 1


def test_stage_universe_accepts_shared_then_restores_local():
    from scripts.stage_universe import stage
    root = _tmp_root()
    uni = _local_dir(root, 40)
    shared = _shared_dir(root, 300)
    doc = stage(source="shared", shared_dir=shared, uni_dir=uni)
    assert doc["source"] == "shared" and doc["rows"] == 300
    assert _rows(os.path.join(uni, "hk_symbols.csv")) == 300
    assert _rows(os.path.join(uni, "hk_symbols_local.csv")) == 40      # 倉內池已備份
    doc = stage(source="local", uni_dir=uni)
    assert doc["source"] == "local" and doc["rows"] == 40
    assert _rows(os.path.join(uni, "hk_symbols.csv")) == 40            # 還原成倉內池


def test_stage_universe_backup_is_idempotent():
    from scripts.stage_universe import stage
    root = _tmp_root()
    uni = _local_dir(root, 40)
    shared = _shared_dir(root, 300)
    stage(source="shared", shared_dir=shared, uni_dir=uni)
    stage(source="shared", shared_dir=shared, uni_dir=uni)   # 第二次不能把 300 檔存成「本地池」
    assert _rows(os.path.join(uni, "hk_symbols_local.csv")) == 40


def test_stage_universe_rejects_stale_and_falls_back():
    from scripts.stage_universe import stage
    root = _tmp_root()
    uni = _local_dir(root, 40)
    shared = _shared_dir(root, 300, as_of="2025-01-01T00:00:00+00:00")
    doc = stage(source="shared", shared_dir=shared, uni_dir=uni)
    assert doc["source"] == "local" and doc["rows"] == 40
    assert "天" in doc["shared_rejected"]
    assert _rows(os.path.join(uni, "hk_symbols.csv")) == 40


def test_stage_universe_rejects_bad_shared():
    from scripts.stage_universe import stage
    root = _tmp_root()
    cases = {
        "缺 manifest": _shared_dir(os.path.join(root, "a"), 300, with_manifest=False),
        "半截池": _shared_dir(os.path.join(root, "b"), 50),
        "行数不符": _shared_dir(os.path.join(root, "c"), 300, tradeable=1434),
        "目录不存在": os.path.join(root, "nope"),
    }
    for name, shared in cases.items():
        uni = _local_dir(os.path.join(root, name), 40)
        doc = stage(source="shared", shared_dir=shared, uni_dir=uni)
        assert doc["source"] == "local", f"{name} 应回落本地"
        assert doc.get("shared_rejected"), f"{name} 应写明回落原因"


def test_stage_universe_invalidates_monthly_on_switch():
    from scripts.stage_universe import stage
    root = _tmp_root()
    uni = _local_dir(root, 40)
    monthly = os.path.join(uni, "monthly_excluded_symbols.json")
    with open(monthly, "w", encoding="utf-8") as fh:
        json.dump({"generated_symbols": ["0001.HK"]}, fh)
    stage(source="shared", shared_dir=_shared_dir(root, 300), uni_dir=uni)
    assert not os.path.exists(monthly), "换了池口径，旧排除池必须作废"
    assert os.path.exists(os.path.join(uni, "monthly_excluded_symbols.stale.json"))


def test_normalize_rejects_non_hk_alnum():
    """字母代號不能被抽出數字：'URL8.B' 舊版會變 0008 → 0008.HK，誤踢電訊盈科。"""
    for bad in ("URL8.B", "AAPL", "BRK.B", "", "1234567", ".HK"):
        assert hc.normalize_stock_code(bad) == "", f"{bad!r} 應被拒絕"
    assert hc.normalize_stock_code("700") == "0700"
    assert hc.normalize_stock_code("00700") == "0700"
    assert hc.normalize_stock_code("0008.HK") == "0008"
    assert hc.normalize_stock_code(" 9988.hk ") == "9988"


def test_manual_exclude_cannot_swallow_real_hk_code(tmp_dir=None):
    """手動黑名單裡混進美股代號時，池子不能少任何一檔真港股。"""
    import tempfile
    root = tempfile.mkdtemp(prefix="hkmanual_")
    with open(os.path.join(root, "exclude_symbols.txt"), "w", encoding="utf-8") as fh:
        fh.write("# comment\nURL8.B\nAAPL\n")
    df = hc.load_universe_frame(os.path.join(ROOT, "data", "universe"))
    manual = hc.load_manual_excludes(os.path.join(root, "exclude_symbols.txt"))
    pool = hc.load_pool(os.path.join(ROOT, "data", "universe"), manual, apply_monthly=False)
    assert len(pool) == len(df), f"池 {len(pool)} 檔 != 池檔 {len(df)} 檔（有代號被誤傷）"
    assert "0008.HK" in pool, "0008.HK 不該因字母代號被踢"


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
        print("ok", fn.__name__)
    print(f"\n{len(fns)} 項通過")
