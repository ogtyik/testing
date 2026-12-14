# -*- coding: utf-8 -*-
"""stage_universe — 把共享港股池（ogtyik/hk-data-share）装进 data/universe/。

为什么要有这一步
  美股版早就改成「池仓先筛流动性，六个引擎共用一份池」。港股这边一直是自己
  从 HKEX《ListOfSecurities》拉全名单、再让 stage1 对 3000+ 档逐个算成交额，
  同一个「可扫池」两套数。本脚本把港股也接上共享池：

    · source=shared（默认）：优先用共享仓的 hk_symbols.csv
      —— 它已经过「30 日均成交额 ≥ 1500 万 HKD」的月度过滤，且默认剔 ETF
    · 校验不过就回落仓内自带池（HKEX 全名单），扫描照跑，不会因为上游挂掉就整轮失败
    · source=local：强制用仓内自带池（等价于改之前的行为）

校验项（任一不过即回落，原因写进日志与 pool_source.json）
  1. 文件在、表头含 stock_code/symbol/name/category/sub_category/currency
  2. 行数落在 [min_pool_rows, max_pool_rows]（防止拉到半个池或全名单冒充）
  3. 所有 symbol 以 .HK 结尾
  4. manifest.json 的 as_of 不旧于 max_pool_age_days（默认 45 天）

副作用（都可逆）
  · 第一次切到 shared 时，把仓内自带池备份成 hk_symbols_local.csv
  · 切换来源时，把上一轮 stage1 算出的 monthly_excluded_symbols.json 改名作废
    —— 那份是对「另一套池」算的，直接套到新池上会误删（池从 3000 档变 559 档时尤其致命）
  · 写 data/universe/pool_source.json 记录本轮用的哪套、as_of、行数、sha256

用法
  python scripts/stage_universe.py                        # 默认 shared，没有共享目录就留本地
  python scripts/stage_universe.py --source local          # 强制本地
  python scripts/stage_universe.py --shared-dir .tmp/hk_universe_shared/data/universe
  python scripts/stage_universe.py --max-age-days 60 --json
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UNI_DIR = os.path.join(HERE, "data", "universe")
POOL = os.path.join(UNI_DIR, "hk_symbols.csv")
LOCAL_BAK = os.path.join(UNI_DIR, "hk_symbols_local.csv")
STATE = os.path.join(UNI_DIR, "pool_source.json")
MONTHLY = os.path.join(UNI_DIR, "monthly_excluded_symbols.json")
DEFAULT_SHARED = os.path.join(HERE, ".tmp", "hk_universe_shared", "data", "universe")
REQ_COLS = ["stock_code", "symbol", "name", "category", "sub_category", "currency"]

DEFAULTS = {
    "pool_source": "shared",
    "shared_universe_dir": DEFAULT_SHARED,
    "max_pool_age_days": 45,
    "min_pool_rows": 200,
    "max_pool_rows": 2000,
    "require_manifest": True,
    "fallback_to_local": True,
}

_AS_OF_KEYS = ("as_of", "as_of_date", "generated_at", "generated_at_utc",
               "updated_at_utc", "run_at_utc", "run_date")


# ------------------------------------------------------------------ 小工具

def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_state(uni_dir: str = UNI_DIR) -> dict:
    try:
        with open(os.path.join(uni_dir, os.path.basename(STATE)), encoding="utf-8") as fh:
            return json.load(fh) or {}
    except Exception:
        return {}


def _write_state(doc: dict, uni_dir: str = UNI_DIR) -> None:
    os.makedirs(uni_dir, exist_ok=True)
    path = os.path.join(uni_dir, os.path.basename(STATE))
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, ensure_ascii=False, indent=1)


def _parse_ts(value):
    """尽量把 manifest 里的时间字段解析成 aware datetime；解析不了就回 None。"""
    if not value:
        return None
    text = str(value).strip().replace("Z", "+00:00")
    for cand in (text, text[:19], text[:10]):
        try:
            dt = datetime.fromisoformat(cand)
        except Exception:
            continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    return None


def _read_manifest(shared_dir: str) -> dict:
    for name in ("manifest.json", "pool_manifest.json"):
        path = os.path.join(shared_dir, name)
        if os.path.exists(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    return json.load(fh) or {}
            except Exception:
                return {}
    return {}


def _manifest_as_of(manifest: dict):
    counts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    srcs = (manifest, counts, manifest.get("meta") or {})
    for src in srcs:
        if not isinstance(src, dict):
            continue
        for key in _AS_OF_KEYS:
            dt = _parse_ts(src.get(key))
            if dt:
                return dt
    return None


def _count_rows(path: str):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        reader = csv.reader(fh)
        header = next(reader, [])
        rows = list(reader)
    return header, [r for r in rows if r and r[0].strip()]


def _load_universe_cfg(config_path: str) -> dict:
    cfg = dict(DEFAULTS)
    try:
        import yaml  # 仓里 requirements 已带；没装就只用默认值
    except Exception:
        return cfg
    try:
        with open(config_path, encoding="utf-8") as fh:
            doc = yaml.safe_load(fh) or {}
    except Exception:
        return cfg
    uni = doc.get("universe") or {}
    for key in cfg:
        if key in uni and uni[key] is not None:
            cfg[key] = uni[key]
    if not os.path.isabs(str(cfg["shared_universe_dir"])):
        cfg["shared_universe_dir"] = os.path.join(HERE, str(cfg["shared_universe_dir"]))
    return cfg


def _invalidate_monthly(reason: str, uni_dir: str = UNI_DIR) -> str:
    """上一轮 stage1 的排除池作废（改名而不是删，方便事后对账）。"""
    monthly = os.path.join(uni_dir, os.path.basename(MONTHLY))
    if not os.path.exists(monthly):
        return ""
    dst = os.path.join(uni_dir, "monthly_excluded_symbols.stale.json")
    try:
        os.replace(monthly, dst)
        note = f"作废旧排除池 → {os.path.basename(dst)}（{reason}）"
    except Exception as exc:
        note = f"旧排除池改名失败（{type(exc).__name__}: {exc}），请手动删除 {monthly}"
    print(f"[stage_universe] {note}", flush=True)
    return note


# ------------------------------------------------------------------ 校验

def _validate_shared(shared_dir: str, cfg: dict):
    """回 (ok, reason, info)。"""
    csv_path = os.path.join(shared_dir, "hk_symbols.csv")
    if not os.path.isdir(shared_dir):
        return False, f"共享目录不存在：{shared_dir}", {}
    if not os.path.exists(csv_path):
        return False, f"缺 hk_symbols.csv：{csv_path}", {}

    header, rows = _count_rows(csv_path)
    missing = [c for c in REQ_COLS if c not in header]
    if missing:
        return False, f"表头缺列 {missing}（实际 {header}）", {}

    n = len(rows)
    lo, hi = int(cfg["min_pool_rows"]), int(cfg["max_pool_rows"])
    if not (lo <= n <= hi):
        return False, f"行数 {n} 不在 [{lo}, {hi}]（半截池或全名单冒充？）", {}

    sym_col = header.index("symbol")
    bad = [r[sym_col] for r in rows if not str(r[sym_col]).strip().upper().endswith(".HK")]
    if bad:
        return False, f"{len(bad)} 档代码不是 .HK 结尾（例：{bad[:3]}）", {}

    manifest = _read_manifest(shared_dir)
    as_of = _manifest_as_of(manifest)
    max_age = int(cfg["max_pool_age_days"])
    if not manifest:
        if bool(cfg.get("require_manifest", True)):
            return False, "缺 manifest.json（无法校验池的新鲜度与口径）", {}
        print("[stage_universe] WARN 共享池没有 manifest.json，跳过新鲜度校验", flush=True)
    elif as_of is None:
        return False, "manifest.json 里找不到可用时间字段（旧格式？）", {}
    else:
        age = (datetime.now(timezone.utc) - as_of).days
        if age > max_age:
            return False, f"池 as_of={as_of.date()} 已 {age} 天（上限 {max_age}）", {"as_of": as_of.date().isoformat()}

    mcounts = manifest.get("counts") if isinstance(manifest.get("counts"), dict) else {}
    tradeable = mcounts.get("tradeable")
    info = {
        "rows": n,
        "as_of": as_of.date().isoformat() if as_of else "",
        "manifest_counts": mcounts,
        "sha256": _sha256(csv_path),
        "path": csv_path,
    }
    if isinstance(tradeable, int) and tradeable not in (n, n - 1):
        # 不致命：池行数和 manifest 的 tradeable 对不上，说明上游自己改了契约
        return False, f"manifest.tradeable={tradeable} 与 csv 行数 {n} 不一致", info
    return True, "", info


# ------------------------------------------------------------------ 主流程

def _use_local(reason: str, state: dict, uni_dir: str = UNI_DIR) -> dict:
    pool = os.path.join(uni_dir, os.path.basename(POOL))
    bak = os.path.join(uni_dir, os.path.basename(LOCAL_BAK))
    restored = ""
    if os.path.exists(bak) and state.get("source") == "shared":
        shutil.copy2(bak, pool)
        restored = bak
        _invalidate_monthly("从 shared 切回 local", uni_dir)
    rows = 0
    if os.path.exists(pool):
        _, rows = _count_rows(pool)
    doc = {
        "source": "local",
        "staged_at_utc": _now(),
        "rows": len(rows) if isinstance(rows, list) else int(rows),
        "path": pool,
        "restored_from": restored,
        "reason": reason,
    }
    if os.path.exists(pool):
        doc["sha256"] = _sha256(pool)
    _write_state(doc, uni_dir)
    return doc


def stage(source: str = "", shared_dir: str = "", config_path: str = "",
          max_age_days: int = 0, min_rows: int = 0, max_rows: int = 0,
          uni_dir: str = "") -> dict:
    cfg = _load_universe_cfg(config_path or os.path.join(HERE, "config", "scan_config.yaml"))
    if source:
        cfg["pool_source"] = source
    if shared_dir:
        cfg["shared_universe_dir"] = shared_dir if os.path.isabs(shared_dir) else os.path.join(HERE, shared_dir)
    if max_age_days:
        cfg["max_pool_age_days"] = max_age_days
    if min_rows:
        cfg["min_pool_rows"] = min_rows
    if max_rows:
        cfg["max_pool_rows"] = max_rows

    uni = uni_dir or UNI_DIR
    pool = os.path.join(uni, os.path.basename(POOL))
    bak = os.path.join(uni, os.path.basename(LOCAL_BAK))

    wanted = str(cfg.get("pool_source") or "shared").strip().lower()
    state = _read_state(uni)
    os.makedirs(uni, exist_ok=True)

    if wanted != "shared":
        doc = _use_local("source=local（配置指定用仓内自带池）", state, uni)
        print(f"[stage_universe] source=local rows={doc['rows']}（{doc['reason']}）", flush=True)
        return doc

    ok, why, info = _validate_shared(str(cfg["shared_universe_dir"]), cfg)
    if not ok:
        msg = f"共享池不可用，回落本地池：{why}"
        print(f"[stage_universe] WARN {msg}", flush=True)
        doc = _use_local(msg, state, uni)
        doc["shared_rejected"] = why
        _write_state(doc, uni)
        if not bool(cfg.get("fallback_to_local", True)):
            raise SystemExit(2)
        print(f"[stage_universe] source=local rows={doc['rows']}（回落）", flush=True)
        return doc

    # 备份仓内自带池：只有「当前装的还是本地池」时才备份，避免把共享池存成 local
    if not os.path.exists(bak) and state.get("source") != "shared" and os.path.exists(pool):
        shutil.copy2(pool, bak)
        print(f"[stage_universe] 已备份仓内池 → {os.path.basename(bak)}", flush=True)

    if state.get("source") != "shared":
        _invalidate_monthly("切到 shared 池，池口径不同", uni)

    shutil.copy2(info["path"], pool)
    doc = {
        "source": "shared",
        "staged_at_utc": _now(),
        "as_of": info.get("as_of", ""),
        "rows": info["rows"],
        "sha256": info["sha256"],
        "path": pool,
        "from": info["path"],
        "manifest_counts": info.get("manifest_counts") or {},
    }
    _write_state(doc, uni)
    try:
        shown = os.path.relpath(pool, HERE)
    except ValueError:      # Windows 跨盘符（测试用临时目录）
        shown = pool
    print(f"[stage_universe] source=shared rows={doc['rows']} as_of={doc['as_of'] or '-'}"
          f" → {shown}", flush=True)
    return doc


def main(argv=None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="把共享港股池装进 data/universe/（校验不过回落本地）")
    ap.add_argument("--source", default=os.environ.get("HK_UNIVERSE_SOURCE", ""),
                    choices=["", "shared", "local"], help="shared（默认，见 config）/ local")
    ap.add_argument("--shared-dir", default=os.environ.get("HK_SHARED_UNIVERSE_DIR", ""),
                    help="共享仓 data/universe 的本地路径")
    ap.add_argument("--universe-dir", default="", help="目标目录（默认 data/universe）")
    ap.add_argument("--config", default="")
    ap.add_argument("--max-age-days", type=int, default=0)
    ap.add_argument("--min-rows", type=int, default=0)
    ap.add_argument("--max-rows", type=int, default=0)
    ap.add_argument("--json", action="store_true", help="最后一行输出 JSON（给 CI 解析）")
    args = ap.parse_args(argv)

    cfg_path = args.config
    if cfg_path and not os.path.isabs(cfg_path):
        cfg_path = os.path.join(HERE, cfg_path)
    uni_dir = args.universe_dir
    if uni_dir and not os.path.isabs(uni_dir):
        uni_dir = os.path.join(HERE, uni_dir)
    doc = stage(source=args.source, shared_dir=args.shared_dir, config_path=cfg_path,
                max_age_days=args.max_age_days, min_rows=args.min_rows, max_rows=args.max_rows,
                uni_dir=uni_dir)
    if args.json:
        print(json.dumps(doc, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
