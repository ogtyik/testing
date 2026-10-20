# -*- coding: utf-8 -*-
"""美股盤前簡報 — 主流程（採集 → LLM → 渲染 → 推送）"""
import datetime as dt
import json
import os
import sys
from pathlib import Path

from briefing import config, llm, notify, prompt, render, sources

ROOT = Path(__file__).resolve().parent


def last_trade_date(d: dt.date) -> dt.date:
    """最近一個交易日（週一→週五，其餘 -1 天；美股節假日未精確處理，數據以實際可取得爲準）。"""
    if d.weekday() == 0:      # 週一 → 上週五
        return d - dt.timedelta(days=3)
    if d.weekday() == 6:      # 週日 → 上週五
        return d - dt.timedelta(days=2)
    return d - dt.timedelta(days=1)


def main():
    print("=== 美股盤前簡報 ===")
    today = dt.date.fromisoformat(config.BRIEFING_DATE) if config.BRIEFING_DATE else dt.date.today()
    ltd = last_trade_date(today)
    print(f"簡報日期: {today} | 上一交易日: {ltd}")

    print("\n[1/5] 採集數據 ...")
    data = sources.collect_all(today, ltd)
    for k in ("us_stocks", "us_indexes", "us_futures", "commodities", "fx", "yf_quotes", "rates", "oil_gold", "earnings", "asia_europe", "vix_history"):
        v = data[k]
        st = v.get("status", "n/a") if isinstance(v, dict) else "n/a"
        print(f"  {k}: {st}")
    # 存原始數據（除錯用，不入 git）
    state_dir = ROOT / "state"
    state_dir.mkdir(exist_ok=True)
    (state_dir / f"raw_{today.isoformat()}.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n[2/5] 生成簡報（NVIDIA）...")
    messages = prompt.build_messages(data)
    mock = os.getenv("MOCK_LLM", "").lower() in ("1", "true", "yes")
    content, reasoning = llm.generate_briefing(messages, mock=mock)
    print(f"  LLM OK: content={len(content)} chars, reasoning={len(reasoning)} chars")

    print("\n[3/5] 渲染 ...")
    out_dir = ROOT / "output" / today.isoformat()
    render.write_outputs(data, content, reasoning, out_dir)
    print(f"  輸出目錄: {out_dir}")
    print(f"  檔案: briefing.md / briefing.html / reasoning.md")

    print("\n[4/5] 推送 Discord ...")
    files = [out_dir / "briefing.html"]
    ok, detail = notify.send_discord([str(f) for f in files])
    print(f"  Discord: {'成功' if ok else '失敗'} ({detail})")

    print("\n[5/5] 完成")
    if not ok:
        print(f"  ⚠️ Discord 推送未成功: {detail}")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
