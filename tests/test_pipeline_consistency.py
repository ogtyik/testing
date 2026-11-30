#!/usr/bin/env python3
"""
守著兩個舊版真實發生過的 bug：
1. live_input.json 把 _rel20/_day_rel 洗掉，render_brief 又重算 narrative
   → 同一天出現兩個互相矛盾的結論（股債同漲 vs 防禦避險）。
2. 狀態詞被改名成「5日」「20日」→ 表頭寫數字、格子裡卻是「轉強/弱勢」。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import pytest  # noqa: E402

from generate_narrative import generate_narrative  # noqa: E402
from render_brief import prepare_data  # noqa: E402
import yaml  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SAMPLE = ROOT / "data" / "sample_input.json"


@pytest.fixture(scope="module")
def data():
    d = json.loads(SAMPLE.read_text(encoding="utf-8"))
    if d.get("core_sectors") and "_day_rel" not in d["core_sectors"][0]:
        pytest.skip("sample_input.json 是舊格式（缺少內部欄位），請用新版 build_market_data 重產")
    return d


@pytest.fixture(scope="module")
def sectors_cfg():
    return yaml.safe_load((ROOT / "config" / "sectors.yaml").read_text(encoding="utf-8"))


def test_internal_fields_survive_into_json(data):
    """保留內部欄位，第二次算 narrative 才不會退化。"""
    for key in ("_day_rel", "_rel5", "_rel20", "_raw_day"):
        assert key in data["core_sectors"][0]
        assert key in data["macro_assets"][0]


def test_numeric_columns_are_numbers_not_status_words(data):
    for row in data["core_sectors"] + data["theme_sectors"] + data["macro_assets"]:
        for col in ("漲幅", "絕對", "5日", "20日"):
            assert str(row[col]).endswith("%"), f"{col} 應該是數字，实际：{row[col]}"
        for col in ("短期", "中期"):
            assert not str(row[col]).endswith("%")


def test_narrative_is_reproducible_from_json(data, sectors_cfg):
    """build 端與 render 端必須算出同一份結論。"""
    prepared = prepare_data(json.loads(json.dumps(data)))
    first = generate_narrative(prepared, sectors_cfg)
    second = generate_narrative(prepare_data(json.loads(json.dumps(data))), sectors_cfg)
    assert first["headline"] == second["headline"]
    assert first["interpretation"] == second["interpretation"]
    assert first["headline"] == data["headline"], "JSON 存的結論與重算結果不一致"


def test_breadth_uses_absolute_returns_not_relative(data, sectors_cfg):
    """廣度的升跌家數要用「絕對」；9 升 2 跌時不該被判成收斂。"""
    core = prepare_data(json.loads(json.dumps(data)))["core_sectors"]
    ups = sum(1 for r in core if r["_raw_day"] > 0)
    downs = sum(1 for r in core if r["_raw_day"] < 0)
    nar = generate_narrative(prepare_data(json.loads(json.dumps(data))), sectors_cfg)
    breadth = nar["breadth"]
    assert breadth["ups"] == ups and breadth["downs"] == downs
    if ups / len(core) >= 0.72:
        assert "普漲" in nar["headline"], f"廣度擴散卻被判成：{nar['headline'][:60]}"


def test_headline_has_no_double_period(data, sectors_cfg):
    n = generate_narrative(prepare_data(json.loads(json.dumps(data))), sectors_cfg)
    assert "。。" not in n["headline"] and "。。" not in n["interpretation"]


def test_data_quality_present_and_rendered(data):
    assert "data_quality" in data
    from render_brief import build_data_quality_lines

    lines = build_data_quality_lines(data["data_quality"])
    if data["data_quality"].get("missing_symbols"):
        assert any(("當日抓取失敗" in ln) or ("缺檔" in ln) for ln in lines)
