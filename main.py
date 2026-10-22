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
    """最近一个交易日。

    优先用腾讯恒指日 K 的最后日期反推真实交易日（自动覆盖香港公众假期，
    如佛诞/重阳等非周末休市）；K 线拉取失败时退回周末跳过逻辑。
    """
    try:
        k = sources.tencent_kline("hkHSI", days=4)
        if k:
            last_date = max(x["date"] for x in k)
            ld = dt.date.fromisoformat(last_date)
            if ld < d:
                log.info("last_trading_date via tencent kline: %s", ld)
                return ld
    except Exception as e:  # noqa: BLE001
        log.warning("tencent kline fallback unavailable: %s", e)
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
                         "sh2hk": today.get("sh2hk"), "sz2hk": today.get("sz2hk"),
                         "placeholder": bool(today.get("placeholder"))})
            hist.sort(key=lambda h: h["date"])
            state["southbound_history"] = hist[-30:]
    state["last_run"] = data["briefing_date"]
    config.STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


# 简报应覆盖的 11 个模块标题（输出校验用）。
# 用关键词组匹配而非精确字符串：LLM 措辞变体（如「關鍵支撐與阻力位」「支持及阻力位」）
# 只要关键词都在即算命中，避免误报 missing。
MODULE_TITLE_KEYS = [
    ("隔夜美股盤後分析", ["隔夜", "美股"]),
    ("宏觀與資產", ["宏觀"]),
    ("ADR 盤前折價", ["ADR"]),
    ("夜期與期指", ["夜期"]),
    ("南向資金", ["南向"]),
    ("權重板塊速覽", ["權重", "板塊"]),
    ("港股今日焦點", ["焦點"]),
    ("CCASS 持倉變動", ["CCASS"]),
    ("牛熊證街貨分布", ["牛熊"]),
    ("關鍵支持/阻力位", ["支持", "阻力"]),
    ("開盤預測總結", ["預測總結", "開盤預測"]),
]


def check_output_modules(content: str, data: dict) -> None:
    """轻量输出校验：模型是否生成全部模块；缺的在简报头部提示。"""
    missing = [name for name, keys in MODULE_TITLE_KEYS if not all(k in content for k in keys)]
    if missing:
        data.setdefault("validation", {})["missing_modules"] = missing
        log.warning("输出校验：缺少模块 %s", "、".join(missing))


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

    # 3. 生成（失败时 __main__ 会发 Discord 告警）
    result = llm.generate_briefing(prompt.SYSTEM_PROMPT, prompt.build_user_prompt(data))
    check_output_modules(result.content, data)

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
        files = [out_dir / "briefing.md"]  # 用户要求：Discord 只发 briefing.md 附件
        ok = notify.send_discord(config.DISCORD_WEBHOOK_URL, md_text, files, date=today.isoformat())
        log.info("discord push: %s", "ok" if ok else "skipped/failed")
    else:
        log.info("DISCORD_WEBHOOK_URL 未配置，跳过 Discord 推送")

    # 5. 摘要（GitHub Actions 日志可见）+ 数据源健康表（health.json 供回溯）
    health = {
        "date": today.isoformat(),
        "us": data["us_market"].get("status"),
        "rates": "ok" if data["rates_assets"].get("yields") else "missing",
        "adr": data["adr"].get("status"),
        "futures": data["futures"].get("status"),
        "southbound": data["southbound"].get("status"),
        "global": "ok" if (data["global"].get("asia") or data["global"].get("a_share")) else "missing",
        "hsi_history": "ok" if data["hsi_history"].get("HSI") else "missing",
        "ccass": data["ccass"].get("status"),
        "cbbc": data["cbbc_street"].get("status"),
        "validation": data.get("validation", {}).get("notes", []),
        "missing_modules": data.get("validation", {}).get("missing_modules", []),
    }
    (out_dir / "health.json").write_text(json.dumps(health, ensure_ascii=False, indent=2), encoding="utf-8")

    print("\n===== 簡報生成完成 =====")
    print(f"日期: {today}")
    print(f"輸出目錄: {out_dir}")
    print(f"正文: {len(result.content)} 字 | 推理鏈: {len(result.reasoning)} 字")
    print("檔案: briefing.md / briefing.html" + (" / reasoning.md" if result.reasoning else ""))
    print("數據源健康表:", " | ".join(f"{k}={v}" for k, v in health.items() if k not in ("date", "validation", "missing_modules")))
    if health["validation"]:
        print("數據校驗:", "；".join(health["validation"]))
    if health["missing_modules"]:
        print("輸出校驗: 缺少模組", "、".join(health["missing_modules"]))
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
        # 失败告警：Discord 收不到简报时也要收到一条纯文本通知（不发长日志）
        if config.DISCORD_WEBHOOK_URL:
            try:
                from briefing import notify
                notify.send_alert(config.DISCORD_WEBHOOK_URL,
                                  f"⚠️ 今日港股盤前簡報生成失敗：{type(e).__name__}: {e}（詳情見 GitHub Actions 日誌）")
            except Exception:  # noqa: BLE001
                log.warning("failure alert to Discord also failed")
        sys.exit(1)
