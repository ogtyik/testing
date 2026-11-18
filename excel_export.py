#!/usr/bin/env python3
"""
Excel 匯出模塊 — 把每次掃描抓到的候選信號與掃描摘要保存為 Excel，
方便事後跨日比較與回測。

設計要點：
- 每次掃描輸出一份當日快照：``vcp_signals_YYYYMMDD_HHMMSS.xlsx``
- 同時維護一份滾動歷史工作簿：``vcp_signals_history.xlsx``
  （候選信號歷史 + 掃描摘要歷史兩個 sheet）
- 預設只保留最近 7 天的記錄與快照檔，超過天數的自動清除
- 匯出失敗只記錄警告，不中斷主掃描流程

環境變量：
- HERMES_VCP_EXCEL_DIR       覆蓋 Excel 輸出目錄（預設 <root>/output/excel）
- HERMES_VCP_EXCEL_RETAIN_DAYS  歷史保留天數（預設 7）
"""

import os
import re
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd

# 候選信號表欄位：(中文表頭, row dict 鍵)
CANDIDATE_COLUMNS = [
    ("掃描日期", "_scan_date"),
    ("掃描時間", "_scan_time"),
    ("代碼", "symbol"),
    ("形態", "pattern"),
    ("匹配形態", "matched_patterns"),
    ("階段", "stage"),
    ("評分", "score"),
    ("現價", "price"),
    ("樞紐點", "pivot"),
    ("距樞紐點(%)", "distance_to_pivot_pct"),
    ("量能特徵", "volume_feature"),
    ("最近回調日", "last_pullback_date"),
    ("突破日", "breakout_date"),
    ("20日均成交額(百萬)", "avg_20d_dollar_volume_m"),
    ("收縮次數", "contraction_count"),
    ("收縮幅度(%)", "contractions"),
    ("10日波幅(%)", "tight_range_pct_10d"),
    ("杯深(%)", "cup_depth_pct"),
    ("柄深(%)", "handle_depth_pct"),
    ("柄天數", "handle_days"),
    ("特徵標籤", "feature_label"),
    ("RS評級", "rs_rating"),
    ("RS差值(%)", "rs_ratio"),
    ("RS解讀", "rs_interpretation"),
    ("止損價", "stop_price"),
    ("目標價", "target_price"),
    ("每股風險", "risk_per_share"),
    ("風回比", "risk_reward"),
    ("風回比合格", "rr_qualified"),
    ("建議股數", "suggested_shares"),
    ("倉位佔比", "position_pct"),
    ("形態提示", "setup_note"),
]

# 摘要表欄位：(中文表頭, merged dict 鍵)
SUMMARY_COLUMNS = [
    ("掃描時間", "generated_at_utc"),
    ("掃描日期", "_scan_date"),
    ("股票池總數", "universe_total"),
    ("流動性數", "liquid_count"),
    ("深度掃描數", "deep_scan_count"),
    ("階段1缺失", "stage1_misses"),
    ("階段2缺失", "stage2_misses"),
    ("候選總數", "candidate_total"),
    ("大盤環境", "_market_label"),
    ("環境備註", "_market_note"),
]

HISTORY_FILENAME = "vcp_signals_history.xlsx"
SNAPSHOT_PREFIX = "vcp_signals_"
SNAPSHOT_SUFFIX = ".xlsx"


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def _parse_scan_date(generated_at: str) -> str:
    """從 generated_at_utc 解析出 YYYY-MM-DD；失敗則用今天。"""
    if generated_at:
        try:
            dt = datetime.fromisoformat(str(generated_at).replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d")
        except Exception:
            pass
    return _now_utc().strftime("%Y-%m-%d")


def _parse_scan_time(generated_at: str) -> str:
    if generated_at:
        return str(generated_at)
    return _now_utc().isoformat()


def _normalize_value(value):
    """把 list/dict 轉成可寫入 Excel 的字符串，其餘原值返回。"""
    if isinstance(value, list):
        return ", ".join(str(v) for v in value)
    if isinstance(value, dict):
        return "; ".join(f"{k}={v}" for k, v in value.items())
    return value


def _build_candidate_rows(results: list[dict], scan_date: str, scan_time: str) -> list[dict]:
    rows = []
    for row in results or []:
        if not isinstance(row, dict):
            continue
        record = {"掃描日期": scan_date, "掃描時間": scan_time}
        for header, key in CANDIDATE_COLUMNS:
            if key in ("_scan_date", "_scan_time"):
                continue
            record[header] = _normalize_value(row.get(key))
        rows.append(record)
    return rows


def _build_summary_row(merged: dict, scan_date: str) -> dict:
    env = merged.get("market_env") or {}
    record = {"掃描日期": scan_date}
    for header, key in SUMMARY_COLUMNS:
        if key == "_scan_date":
            continue
        if key == "_market_label":
            record[header] = env.get("market_label")
        elif key == "_market_note":
            record[header] = env.get("market_note")
        else:
            record[header] = _normalize_value(merged.get(key))
    return record


def _excel_dir() -> Path:
    env = os.environ.get("HERMES_VCP_EXCEL_DIR")
    if env:
        return Path(env)
    return Path(__file__).parent / "output" / "excel"


def _retain_days() -> int:
    try:
        return int(os.environ.get("HERMES_VCP_EXCEL_RETAIN_DAYS", "7"))
    except ValueError:
        return 7


def _read_history(history_path: Path):
    """讀取歷史工作簿；不存在或失敗時返回 (候選空 df, 摘要空 df)。"""
    empty_cand = pd.DataFrame(columns=[h for h, _ in CANDIDATE_COLUMNS])
    empty_sum = pd.DataFrame(columns=[h for h, _ in SUMMARY_COLUMNS])
    if not history_path.exists():
        return empty_cand, empty_sum
    try:
        cand = pd.read_excel(history_path, sheet_name="候選信號歷史")
        summ = pd.read_excel(history_path, sheet_name="掃描摘要歷史")
        return cand, summ
    except Exception:
        return empty_cand, empty_sum


def _prune_by_date(df: pd.DataFrame, date_col: str, retain_days: int) -> pd.DataFrame:
    """刪除 scan_date 早於保留天數的行。"""
    if df is None or df.empty or date_col not in df.columns:
        return df if df is not None else pd.DataFrame()
    cutoff = (_now_utc().date() - timedelta(days=retain_days))
    kept = []
    for _, row in df.iterrows():
        raw = str(row.get(date_col) or "")
        try:
            d = datetime.strptime(raw[:10], "%Y-%m-%d").date()
            if d >= cutoff:
                kept.append(row)
        except Exception:
            # 日期無法解析的舊行保留，避免誤刪
            kept.append(row)
    if not kept:
        return pd.DataFrame(columns=df.columns)
    return pd.DataFrame(kept).reset_index(drop=True)


def _cleanup_old_snapshots(excel_dir: Path, retain_days: int) -> list[str]:
    """刪除超過保留天數的快照檔（不動歷史工作簿）。"""
    removed = []
    cutoff = _now_utc().date() - timedelta(days=retain_days)
    if not excel_dir.exists():
        return removed
    for path in excel_dir.glob(f"{SNAPSHOT_PREFIX}*{SNAPSHOT_SUFFIX}"):
        if path.name == HISTORY_FILENAME:
            continue
        m = re.search(r"(\d{8})_(\d{6})", path.name)
        try:
            if m:
                d = datetime.strptime(m.group(1), "%Y%m%d").date()
                if d < cutoff:
                    path.unlink(missing_ok=True)
                    removed.append(path.name)
            else:
                # 文件名無日期，依據修改時間判斷
                mtime = datetime.fromtimestamp(path.stat().st_mtime).date()
                if mtime < cutoff:
                    path.unlink(missing_ok=True)
                    removed.append(path.name)
        except Exception:
            continue
    return removed


def _atomic_write_excel(path: Path, sheets: dict) -> None:
    """先寫臨時檔再原子替換，避免中途異常留下半截損壞的 xlsx。"""
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    try:
        with pd.ExcelWriter(tmp_path, engine="openpyxl") as writer:
            for sheet_name, df in sheets.items():
                df.to_excel(writer, sheet_name=sheet_name, index=False)
        os.replace(tmp_path, path)
    except Exception:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
        raise


def export_signals(
    merged: dict,
    excel_dir: Optional[Path] = None,
    retain_days: Optional[int] = None,
    logger=None,
) -> dict:
    """
    把掃描結果匯出為 Excel。

    參數：
        merged: 最終輸出 dict（含 results 與統計欄位）
        excel_dir: 可覆蓋輸出目錄
        retain_days: 可覆蓋保留天數
        logger: 可調用 logger(msg) 記錄日誌；預設 print

    返回：
        dict 記錄快照路徑、歷史路徑、候選行數、摘要行數、清除檔案。
        若匯出失敗，返回帶 success=False 的 dict，不拋異常。
    """
    def log(msg: str):
        if logger:
            try:
                logger(msg)
            except Exception:
                pass
        else:
            print(f"[excel_export] {msg}")

    result = {"success": False, "snapshot": None, "history": None,
              "candidate_rows": 0, "summary_rows": 0, "removed_snapshots": []}

    try:
        excel_dir = Path(excel_dir) if excel_dir else _excel_dir()
        retain_days = retain_days if retain_days is not None else _retain_days()
        excel_dir.mkdir(parents=True, exist_ok=True)

        generated_at = str(merged.get("generated_at_utc") or "")
        scan_date = _parse_scan_date(generated_at)
        scan_time = _parse_scan_time(generated_at)

        results = merged.get("results", []) or []
        cand_rows = _build_candidate_rows(results, scan_date, scan_time)
        summary_row = _build_summary_row(merged, scan_date)

        cand_df = pd.DataFrame(cand_rows)
        sum_df = pd.DataFrame([summary_row])

        result["candidate_rows"] = len(cand_rows)
        result["summary_rows"] = 1

        # 1) 當日快照
        stamp = _now_utc().strftime("%Y%m%d_%H%M%S")
        snapshot_path = excel_dir / f"{SNAPSHOT_PREFIX}{stamp}{SNAPSHOT_SUFFIX}"
        _atomic_write_excel(snapshot_path, {"候選信號": cand_df, "掃描摘要": sum_df})
        result["snapshot"] = str(snapshot_path)
        log(f"快照已保存：{snapshot_path.name}（候選 {len(cand_rows)} 筆）")

        # 2) 滾動歷史工作簿
        history_path = excel_dir / HISTORY_FILENAME
        old_cand, old_sum = _read_history(history_path)

        # 合併並按 (日期, 代碼, 形態) 去重，本次覆蓋同日同鍵舊記錄
        if not old_cand.empty:
            merged_cand = pd.concat([old_cand, cand_df], ignore_index=True)
            dedup_keys = [c for c in ["掃描日期", "代碼", "形態"] if c in merged_cand.columns]
            if dedup_keys:
                merged_cand = merged_cand.drop_duplicates(subset=dedup_keys, keep="last")
        else:
            merged_cand = cand_df

        if not old_sum.empty:
            merged_sum = pd.concat([old_sum, sum_df], ignore_index=True)
            dedup_sum = [c for c in ["掃描日期"] if c in merged_sum.columns]
            if dedup_sum:
                merged_sum = merged_sum.drop_duplicates(subset=dedup_sum, keep="last")
        else:
            merged_sum = sum_df

        merged_cand = _prune_by_date(merged_cand, "掃描日期", retain_days)
        merged_sum = _prune_by_date(merged_sum, "掃描日期", retain_days)

        _atomic_write_excel(history_path, {"候選信號歷史": merged_cand, "掃描摘要歷史": merged_sum})
        result["history"] = str(history_path)
        log(f"歷史工作簿已更新：{history_path.name}（候選 {len(merged_cand)} 筆，摘要 {len(merged_sum)} 筆）")

        # 3) 清除過期快照
        removed = _cleanup_old_snapshots(excel_dir, retain_days)
        result["removed_snapshots"] = removed
        if removed:
            log(f"已清除 {len(removed)} 個超過 {retain_days} 天的舊快照")

        result["success"] = True
    except ModuleNotFoundError as e:
        log(f"缺少 Excel 依賴（openpyxl/pandas），略過匯出：{e}")
        result["error"] = f"missing dependency: {e}"
    except Exception as e:
        log(f"Excel 匯出失敗（不中斷掃描）：{e}")
        result["error"] = str(e)

    return result


if __name__ == "__main__":
    # 簡易自檢：用假數據生成一份 Excel
    demo_merged = {
        "generated_at_utc": _now_utc().isoformat(),
        "universe_total": 5000,
        "liquid_count": 1200,
        "deep_scan_count": 1200,
        "stage1_misses": 12,
        "stage2_misses": 5,
        "candidate_total": 3,
        "results": [
            {"symbol": "AAPL", "pattern": "VCP", "matched_patterns": ["VCP"], "stage": "剛突破",
             "score": 82.5, "price": 214.3, "pivot": 210.0, "distance_to_pivot_pct": 2.05,
             "volume_feature": "突破放量", "last_pullback_date": "2026-11-10", "breakout_date": "2026-11-17",
             "avg_20d_dollar_volume_m": 450.2, "contraction_count": 3, "contractions": ["18.2", "11.4", "6.8"],
             "tight_range_pct_10d": 7.2, "feature_label": "3次收縮"},
            {"symbol": "MSFT", "pattern": "杯柄", "matched_patterns": ["杯柄"], "stage": "近突破點",
             "score": 76.0, "price": 430.1, "pivot": 432.5, "distance_to_pivot_pct": -0.56,
             "volume_feature": "量縮乾淨", "last_pullback_date": "2026-11-12", "breakout_date": "",
             "avg_20d_dollar_volume_m": 380.9, "cup_depth_pct": 12.5, "handle_depth_pct": 4.1,
             "handle_days": 18, "feature_label": "柄18天"},
        ],
    }
    out = export_signals(demo_merged)
    print(out)
