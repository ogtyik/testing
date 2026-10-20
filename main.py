# -*- coding: utf-8 -*-
"""入口：采集 → 生成 → 渲染 → 输出。

用法：
    python main.py                 # 用当天（Asia/Shanghai）日期运行
    BRIEFING_DATE=2026-10-20 python main.py   # 指定日期（回测/调试）
环境变量：NVIDIA_API_KEY（必填，GitHub Secrets 或 .env）
"""
from __future__ import annotations

import datetime as dt
import json
import logging
import os
import sys
import zoneinfo

from dotenv import load_dotenv

from briefing import config, llm, prompt, render, sources

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("main")

load_dotenv(config.BASE_DIR / ".env")

TZ = zoneinfo.ZoneInfo("Asia/Shanghai")


def last_trading_date(d: dt.date) -> dt.date:
    """最近一个交易日（周一→周五，其余 -1 天；节假日未精确处理，数据以实际可取得为准）。"""
    if d.weekday() == 0:      # 周一 → 上周五
        return d - dt.timedelta(days=3)
    if d.weekday() == 6:      # 周日 → 上周五
        return d - dt.timedelta(days=2)
    return d - dt.timedelta(days=1)


def load_state() -> dict:
    if config.STATE_FILE.exists():
        try:
            return json.loads(config.STATE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(state: dict, data: dict) -> None:
    """把本期南向资金追加进历史，形成跨天连续趋势。"""
    hist = state.setdefault("southbound_history", [])
    today = data["southbound"].get("today") or {}
    if today.get("date") and today.get("total") is not None:
        exists = [h for h in hist if h.get("date") == today["date"]]
        if not exists:
            hist.append({"date": today["date"], "total": round(today["total"], 2),
                         "sh2hk": today.get("sh2hk"), "sz2hk": today.get("sz2hk")})
            hist.sort(key=lambda h: h["date"])
            state["southbound_history"] = hist[-30:]
    state["last_run"] = data["briefing_date"]
    config.STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    # 1. 日期
    env_date = os.environ.get("BRIEFING_DATE", "").strip()
    today = dt.date.fromisoformat(env_date) if env_date else dt.datetime.now(TZ).date()
    ltd = last_trading_date(today)
    log.info("briefing_date=%s last_trade_date=%s", today, ltd)

    # 2. 采集
    state = load_state()
    data = sources.collect_all(today, ltd.isoformat(), state)
    log.info("data collected: us=%s adr=%s fut=%s south=%s ccass=%s cbbc=%s",
             data["us_market"].get("status"), data["adr"].get("status"),
             data["futures"].get("status"), data["southbound"].get("status"),
             data["ccass"].get("status"), data["cbbc_street"].get("status"))

    # 3. 生成
    result = llm.generate_briefing(prompt.SYSTEM_PROMPT, prompt.build_user_prompt(data))

    # 4. 渲染
    out_dir = config.OUTPUT_DIR / today.isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)
    render.render_markdown(result.content, result.reasoning, data, out_dir)
    render.render_html(data, result.content, out_dir)
    save_state(state, data)

    # 4.5 Discord 推送（可选：配置了 DISCORD_WEBHOOK_URL 才发送）
    if config.DISCORD_WEBHOOK_URL:
        from briefing import notify
        md_text = (out_dir / "briefing.md").read_text(encoding="utf-8")
        summary = notify.build_summary(data, md_text)
        files = [out_dir / "briefing.md", out_dir / "briefing.html"]
        if (out_dir / "reasoning.md").exists():
            files.append(out_dir / "reasoning.md")
        ok = notify.send_discord(config.DISCORD_WEBHOOK_URL, summary, files)
        log.info("discord push: %s", "ok" if ok else "skipped/failed")
    else:
        log.info("DISCORD_WEBHOOK_URL 未配置，跳过 Discord 推送")

    # 5. 摘要（GitHub Actions 日志可见）
    print("\n===== 简报生成完成 =====")
    print(f"日期: {today}")
    print(f"输出目录: {out_dir}")
    print(f"正文: {len(result.content)} 字 | 推理链: {len(result.reasoning)} 字")
    print("文件: briefing.md / briefing.html" + (" / reasoning.md" if result.reasoning else ""))
    print("=" * 26)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except llm.LLMConfigError as e:
        log.error("%s", e)
        sys.exit(2)
    except Exception as e:  # noqa: BLE001
        log.exception("运行失败: %s", e)
        sys.exit(1)
