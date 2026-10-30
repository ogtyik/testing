# -*- coding: utf-8 -*-
"""入口 v2：采集 → 生成 → 校验 → 渲染 → 落库（快照/预测/健康度）。

用法：
    python main.py                                  # 当天（Asia/Shanghai）
    BRIEFING_DATE=2026-10-20 python main.py         # 指定日期（注意：实时源拿不到历史行情）
    python main.py --collect-only                   # 只采集 + 落 data.json（不跑 LLM，本地调试/内地网络友好）
    python main.py --from-data output/2026-10-30/data.json   # 用已落盘快照重跑渲染/校验（真正的回测与 fixture）

环境变量：NVIDIA_API_KEY（必填，GitHub Secrets 或 .env）；数据源开关见 briefing/config.py。
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import logging
import os
import sys
import zoneinfo

try:
    from dotenv import load_dotenv
except ImportError:  # 未装 python-dotenv 时退化为「只读系统环境变量」，不阻断运行
    load_dotenv = None

from briefing import config, derived, llm, predict, prompt, render, sources, timing, verify

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("main")

# Windows 控制台默认 GBK，中文/符号输出会抛 UnicodeEncodeError；GitHub Runner 上无影响
for _s in ("stdout", "stderr"):
    try:
        getattr(sys, _s).reconfigure(encoding="utf-8", errors="replace")
    except Exception:  # noqa: BLE001
        pass

if load_dotenv:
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
    """落库：南向（兜底快照）、CCASS 上一期快照（次日差分）、开盘预测（次日回填）。"""
    # 1) 南向：主源已自带逐日历史；这里只再存一份精简快照，供接口挂掉时兜底
    hist = state.setdefault("southbound_history", [])
    latest = (data.get("southbound") or {}).get("latest") or {}
    if latest.get("date") and latest.get("total") is not None:
        if not [h for h in hist if h.get("date") == latest["date"]]:
            hist.append({"date": latest["date"], "total": latest["total"],
                         "sh2hk": latest.get("sh2hk"), "sz2hk": latest.get("sz2hk")})
            hist.sort(key=lambda h: h["date"])
            state["southbound_history"] = hist[-40:]

    # 2) CCASS 快照（v2 新增）：次日 ccass_diff 的对比基期
    cc = data.get("ccass") or {}
    if cc.get("status") in ("ok", "partial") and cc.get("data"):
        state["ccass_prev"] = cc

    # 3) 开盘预测（v2 新增）：由 predict 模块写入 state["predictions"]，这里只裁剪
    state["predictions"] = (state.get("predictions") or [])[-60:]

    # 4) 数据源连续缺失计数（v2 新增）：连续 3 期同源缺失 → 告警
    state["source_streak"] = _streaks(state, data)
    state["last_run"] = data["briefing_date"]
    config.STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


_HEALTH_KEYS = {
    "us": lambda d: (d.get("us_market") or {}).get("status"),
    "us_futures": lambda d: (d.get("us_futures") or {}).get("status"),
    "us_afterhours": lambda d: (d.get("us_afterhours") or {}).get("status"),
    "rates": lambda d: "ok" if (d.get("rates_assets") or {}).get("yields") else "missing",
    "adr": lambda d: (d.get("adr") or {}).get("status"),
    "futures": lambda d: (d.get("futures") or {}).get("status"),
    "southbound": lambda d: (d.get("southbound") or {}).get("status"),
    "global": lambda d: "ok" if ((d.get("global") or {}).get("asia") or (d.get("global") or {}).get("a_share")) else "missing",
    "hsi_history": lambda d: "ok" if (d.get("hsi_history") or {}).get("HSI") else "missing",
    "ccass": lambda d: (d.get("ccass") or {}).get("status"),
    "cbbc": lambda d: (d.get("cbbc_street") or {}).get("status"),
}


def _health(data: dict) -> dict:
    h = {"date": data["briefing_date"]}
    for k, fn in _HEALTH_KEYS.items():
        h[k] = fn(data) or "missing"
    return h


def _streaks(state: dict, data: dict) -> dict:
    prev = state.get("source_streak") or {}
    h = _health(data)
    cur = {}
    for k in _HEALTH_KEYS:
        bad = h[k] in ("missing", "partial")
        cur[k] = int(prev.get(k, 0)) + 1 if bad else 0
    return cur


def _streak_alerts(streak: dict) -> list[str]:
    return [f"{k} 已連續 {v} 期缺數/降級" for k, v in streak.items() if v >= 3]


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


def read_cli() -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="每日港股盘前简报")
    ap.add_argument("--collect-only", action="store_true", help="只采集并写 data.json，不调用 LLM")
    ap.add_argument("--from-data", metavar="PATH", help="用已落盘的 data.json 快照重跑（不重新采集）")
    ap.add_argument("--no-llm", action="store_true",
                    help="不调用模型，只用采集数据渲染程序生成的表格（无 Key / 内地网络 / CI 冒烟用）")
    ap.add_argument("--date", metavar="YYYY-MM-DD", help="简报日期（等同 BRIEFING_DATE）")
    ap.add_argument("--no-discord", action="store_true", help="本次不推送 Discord")
    return ap.parse_args()


def main() -> int:
    args = read_cli()

    # 1. 日期
    env_date = (args.date or os.environ.get("BRIEFING_DATE", "")).strip()
    try:
        today = dt.date.fromisoformat(env_date) if env_date else dt.datetime.now(TZ).date()
    except ValueError:
        log.error("BRIEFING_DATE/--date 格式非法：%r（应为 YYYY-MM-DD）", env_date)
        return 2
    ltd = last_trading_date(today)
    log.info("briefing_date=%s last_trade_date=%s", today, ltd)

    # 2. 采集（或从快照重放）
    state = load_state()
    if args.from_data:
        data = json.loads(open(args.from_data, encoding="utf-8").read())
        log.info("replay from snapshot: %s（不重新采集，适合回测/回归）", args.from_data)
    else:
        data = sources.collect_all(today, ltd.isoformat(), state)
    # v3：整体断网/接口全挂时不要发布一份「全暫缺」的简报，直接失败告警
    ok, got = sources.core_data_ok(data)
    if not ok:
        msg = (f"❌ 採集失敗：核心數據不足（可用組：{got}），已中止發佈。"
               f"常見原因：執行環境到新浪/東方財富/騰訊的網絡被切斷（本地調試常見），"
               f"或接口整體風控。date={today.isoformat()}")
        log.error(msg)
        (config.OUTPUT_DIR / today.isoformat()).mkdir(parents=True, exist_ok=True)
        (config.OUTPUT_DIR / today.isoformat() / "data.json").write_text(
            json.dumps(data, ensure_ascii=False, indent=1, default=str), encoding="utf-8")
        if not args.no_discord:
            try:
                from briefing import notify
                notify.send_alert(os.environ.get("DISCORD_WEBHOOK_URL"), msg)
            except Exception as e:  # noqa: BLE001
                log.warning("告警推送失敗：%s", e)
        save_state(state, data)
        print(msg)
        return 3

    log.info("data collected: us=%s ah=%s fut_idx=%s adr=%s fut=%s south=%s ccass=%s "
             "ccass_diff=%s cbbc=%s",
             data["us_market"].get("status"), data.get("us_afterhours", {}).get("status"),
             data.get("us_futures", {}).get("status"), data["adr"].get("status"),
             data["futures"].get("status"), data["southbound"].get("status"),
             data["ccass"].get("status"), data.get("ccass_diff", {}).get("status"),
             data["cbbc_street"].get("status"))

    # 2.5 预测回填（v2 新增）：先用恒指日 K 回填历史预测，再解析本期预测
    # v3：--from-data 复跑旧快照时，快照里可能没有 timing/derived → 就地补齐（口径按当前时刻）
    if not data.get("derived"):
        try:
            if not data.get("timing"):
                now_snap = timing.parse_collected(data.get("collected_at_utc")) \
                    or dt.datetime.now(dt.timezone.utc)
                data["timing"] = timing.describe(
                    now_snap,
                    (data.get("futures") or {}).get("hsi_cash") or {},
                    (data.get("us_market") or {}).get("indices") or {},
                    (data.get("us_afterhours") or {}).get("rows") or [])
            data["derived"] = derived.compute(data)
        except Exception as e:  # noqa: BLE001
            log.warning("derived/timing 補算失敗：%s", e)
    hsi_hist = (data.get("hsi_history") or {}).get("HSI") or []
    newly = predict.backfill(state, hsi_hist)
    if newly:
        log.info("prediction backfilled: %d 条（%s）", len(newly),
                 "、".join(p["date"] for p in newly))
    data["prediction_review"] = {"markdown": predict.review_markdown(state),
                                 "stats": predict.stats(state)}

    # 3. 生成
    out_dir = config.OUTPUT_DIR / today.isoformat()
    out_dir.mkdir(parents=True, exist_ok=True)
    # 采集快照先落盘：即使 LLM 失败，数据也可复现/做 fixture（README 的回测能力靠它成立）
    (out_dir / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=1, default=str),
                                       encoding="utf-8")
    if args.collect_only:
        log.info("--collect-only：跳过 LLM 与 Discord；快照见 %s", out_dir / "data.json")
        save_state(state, data)
        print(f"採集快照已寫入 {out_dir / 'data.json'}")
        return 0

    if args.no_llm:
        # 无 Key / 内地网络 / CI 冒烟：只验证采集与「程序生成表格」这段链路
        content = ("（--no-llm 試跑：本期未調用模型，僅展示程式採集到的數據表；"
                   "模組解讀章節在正式運行時由模型產生）")
        result = llm.LLMResult(content=content, reasoning="", finish_reason="no-llm")
        data.setdefault("validation", {}).setdefault("notes", []).append("--no-llm 試跑，跳過模型解讀")
    else:
        result = llm.generate_briefing(prompt.SYSTEM_PROMPT, prompt.build_user_prompt(data))
    content = result.content
    if not args.no_llm:
        check_output_modules(content, data)

    # 3.5 数字溯源（v2 新增）：正文数字必须能在本期数据里找到依据，否则列入 banner
    # 3.6 本期预测落库（v2 新增）：解析模块 11 的【預測】结构化行，供次日回填统计
    if not args.no_llm:
        bad = verify.verify_numbers(content, data)
        if bad:
            data.setdefault("validation", {})["number_check"] = bad
            log.warning("數字溯源：%d 個數字找不到依據 → %s", len(bad), "；".join(bad[:5]))

        ref_close = (data.get("futures") or {}).get("hsi_cash", {}).get("last")
        # v3：预测应指向「下一个待开盘的交易日」。盘前采集 = 今天；盘中/盘后采集 = 下一交易日，
        # 否则回填会拿已经发生过的开盘去「验证」，命中率统计失真（10-30 那次 15:36 触发就是这种）。
        tm = data.get("timing") or {}
        pr_date = tm.get("target_date") or today.isoformat()
        hist = (data.get("hsi_history") or {}).get("HSI") or []
        if hist:
            ref_close = hist[-1].get("close") or ref_close
        pr = predict.extract_prediction(content, pr_date, ref_close)
        if pr:
            pr["run_phase"] = tm.get("hk_phase")
            pr["run_target_date"] = pr_date
            data["prediction_today"] = pr      # Discord 摘要用
            state.setdefault("predictions", []).append(pr)
            log.info("prediction stored: %s", pr)
        else:
            data.setdefault("validation", {}).setdefault("notes", []).append(
                "模型未輸出【預測】結構化行 → 本期無法拉回測統計")

    # 4. 渲染
    render.render_markdown(content, result.reasoning, data, out_dir)
    render.render_html(data, content, out_dir)
    save_state(state, data)

    # 4.5 Discord 推送（可选：配置了 DISCORD_WEBHOOK_URL 才发送）
    if config.DISCORD_WEBHOOK_URL and not args.no_discord:
        from briefing import notify
        md_text = (out_dir / "briefing.md").read_text(encoding="utf-8")
        files = [out_dir / "briefing.md"]  # 用户要求：Discord 只发 briefing.md 附件
        ok = notify.send_discord(config.DISCORD_WEBHOOK_URL, md_text, files, date=today.isoformat())
        log.info("discord push: %s", "ok" if ok else "skipped/failed")
    else:
        log.info("DISCORD_WEBHOOK_URL 未配置或 --no-discord，跳過 Discord 推送")

    # 5. 摘要（GitHub Actions 日志可见）+ 数据源健康表（health.json 供回溯）
    health = _health(data)
    health["validation"] = data.get("validation", {}).get("notes", [])
    health["missing_modules"] = data.get("validation", {}).get("missing_modules", [])
    health["number_check"] = data.get("validation", {}).get("number_check", [])
    health["afterhours_count"] = (data.get("us_afterhours") or {}).get("n_with_ah")
    health["prediction_stats"] = data.get("prediction_review", {}).get("stats")
    streak = state.get("source_streak") or {}
    health["source_streak"] = streak
    alerts = _streak_alerts(streak)
    health["streak_alerts"] = alerts
    (out_dir / "health.json").write_text(json.dumps(health, ensure_ascii=False, indent=2), encoding="utf-8")

    if alerts and config.DISCORD_WEBHOOK_URL and not args.no_discord:
        from briefing import notify
        notify.send_alert(config.DISCORD_WEBHOOK_URL,
                          "⚠️ 數據源連續缺數提示（" + today.isoformat() + "）：" + "；".join(alerts))

    print("\n===== 簡報生成完成 =====")
    print(f"日期: {today}")
    print(f"輸出目錄: {out_dir}")
    print(f"正文: {len(result.content)} 字 | 推理鏈: {len(result.reasoning)} 字")
    print("檔案: briefing.md / briefing.html / data.json" + (" / reasoning.md" if result.reasoning else ""))
    print("數據源健康表:", " | ".join(f"{k}={v}" for k, v in health.items()
                                     if k in _HEALTH_KEYS or k in ("date", "afterhours_count")))
    if health["validation"]:
        print("數據校驗:", "；".join(health["validation"]))
    if health["number_check"]:
        print("數字溯源可疑:", "；".join(health["number_check"]))
    if health["missing_modules"]:
        print("輸出校驗: 缺少模組", "、".join(health["missing_modules"]))
    ps = health.get("prediction_stats") or {}
    if ps.get("n"):
        print(f"預測回填: n={ps['n']} 方向命中 {ps.get('direction_rate')}% "
              f"跳空區間命中 {ps.get('gap_range_rate')}% MAE {ps.get('gap_mae')} 點")
    if alerts:
        print("連續缺數提示:", "；".join(alerts))
    print("=" * 26)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except llm.LLMConfigError as e:
        # v2：缺 key / quota 问题也发 Discord 告警（原实现只 exit(2)，静默失败）
        log.error("%s", e)
        if config.DISCORD_WEBHOOK_URL:
            try:
                from briefing import notify
                notify.send_alert(config.DISCORD_WEBHOOK_URL,
                                  f"⚠️ 港股盤前簡報無法生成（配置錯誤）：{e}")
            except Exception:  # noqa: BLE001
                log.warning("failure alert to Discord also failed")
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
