#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/output}"
PYTHON_BIN="${HERMES_SCAN_PYTHON:-python}"
mkdir -p "$OUT_DIR"

STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$OUT_DIR/$STAMP"
ARTIFACT_ROOT="$RUN_DIR/artifacts"
JSON_PATH="$RUN_DIR/pullback_scan.json"
MD_PATH="$RUN_DIR/pullback_scan.md"
COMBINED_STAGE1="$RUN_DIR/liquid_symbols.json"
FINAL_DIR="$RUN_DIR/final"
COMBINED_STDERR="$RUN_DIR/pullback_scan.stderr.log"
mkdir -p "$ARTIFACT_ROOT" "$FINAL_DIR"

export OMP_NUM_THREADS="${OMP_NUM_THREADS:-1}"
export OPENBLAS_NUM_THREADS="${OPENBLAS_NUM_THREADS:-1}"
export MKL_NUM_THREADS="${MKL_NUM_THREADS:-1}"
export NUMEXPR_NUM_THREADS="${NUMEXPR_NUM_THREADS:-1}"

NASDAQ_LISTED_CACHE="$ROOT_DIR/data/universe/nasdaqlisted.txt"
OTHER_LISTED_CACHE="$ROOT_DIR/data/universe/otherlisted.txt"
US_SYMBOLS_CACHE="$ROOT_DIR/data/universe/us_symbols.csv"
MONTHLY_EXCLUDED_JSON="$ROOT_DIR/data/universe/monthly_excluded_symbols.json"
MANUAL_EXCLUDE_PATH="$ROOT_DIR/config/exclude_symbols.txt"
if [[ ! -f "$NASDAQ_LISTED_CACHE" || ! -f "$OTHER_LISTED_CACHE" || ! -f "$US_SYMBOLS_CACHE" || ! -f "$MONTHLY_EXCLUDED_JSON" ]]; then
  echo "Local universe cache or monthly exclusions missing; refreshing once before scan." >&2
  "$PYTHON_BIN" "$ROOT_DIR/scripts/update_symbol_universe.py"
fi

UNIVERSE_SHARDS="${HERMES_SCAN_UNIVERSE_SHARDS:-${HERMES_SCAN_SHARDS:-18}}"
WORKER_CONCURRENCY="${HERMES_SCAN_WORKER_CONCURRENCY:-6}"
PER_WORKER_STAGE2_SHARDS="${HERMES_SCAN_STAGE2_SHARDS_PER_WORKER:-1}"
STAGE1_BATCH="${HERMES_SCAN_STAGE1_BATCH:-120}"
STAGE2_BATCH="${HERMES_SCAN_STAGE2_BATCH:-100}"
STAGE1_PERIOD="${HERMES_SCAN_STAGE1_PERIOD:-1mo}"
STAGE2_PERIOD="${HERMES_SCAN_STAGE2_PERIOD:-2y}"
WORKER_STAGGER="${HERMES_SCAN_WORKER_STAGGER:-0.5}"
MAX_SYMBOLS="${HERMES_SCAN_MAX_SYMBOLS:-}"
SCANNER_MODULE="${SHELF_SCAN_MODULE:-retest_scan}"
SHELF_SCAN_CHARTS="${SHELF_SCAN_CHARTS:-1}"
case "$SCANNER_MODULE" in
  us_pattern_scan|retest_scan) ;;
  *) echo "SHELF_SCAN_MODULE must be us_pattern_scan or retest_scan (got: $SCANNER_MODULE)" >&2; exit 2 ;;
esac

export ROOT_DIR OUT_DIR RUN_DIR ARTIFACT_ROOT JSON_PATH MD_PATH COMBINED_STAGE1 COMBINED_STDERR
export NASDAQ_LISTED_CACHE OTHER_LISTED_CACHE US_SYMBOLS_CACHE MONTHLY_EXCLUDED_JSON MANUAL_EXCLUDE_PATH UNIVERSE_SHARDS WORKER_CONCURRENCY PER_WORKER_STAGE2_SHARDS STAGE1_BATCH STAGE2_BATCH STAGE1_PERIOD STAGE2_PERIOD WORKER_STAGGER MAX_SYMBOLS
# 关键：判定器选择必须 export。worker 的 python 用 os.environ.get("SCANNER_MODULE", "us_pattern_scan")，
# 不 export 就会静默退回原版扫描器（不报错、照样出 60+ 条候选，极难发现）。
export SCANNER_MODULE SHELF_SCAN_CHARTS
echo "scanner module: $SCANNER_MODULE (charts=$SHELF_SCAN_CHARTS)"

"$PYTHON_BIN" - <<'PY'
import os
import sys
from pathlib import Path

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import importlib, os
scan = importlib.import_module(os.environ.get("SCANNER_MODULE", "us_pattern_scan"))  # noqa: E402

artifact_root = Path(os.environ['ARTIFACT_ROOT'])
max_symbols_raw = os.environ.get('MAX_SYMBOLS', '').strip()
max_symbols = int(max_symbols_raw) if max_symbols_raw else 0
us_symbols_cache = Path(os.environ['US_SYMBOLS_CACHE'])
monthly_excluded_json = Path(os.environ['MONTHLY_EXCLUDED_JSON'])
manual_exclude_path = Path(os.environ['MANUAL_EXCLUDE_PATH'])
if us_symbols_cache.exists():
    uni = scan.pd.read_csv(us_symbols_cache)
else:
    nasdaq_text = Path(os.environ['NASDAQ_LISTED_CACHE']).read_text(encoding='utf-8')
    other_text = Path(os.environ['OTHER_LISTED_CACHE']).read_text(encoding='utf-8')
    nasdaq = scan.parse_nasdaq_listed(nasdaq_text)
    other = scan.parse_other_listed(other_text)
    uni = scan.pd.concat([nasdaq, other], ignore_index=True)
    uni = uni.drop_duplicates(subset=['Symbol']).reset_index(drop=True)
    uni['keep'] = uni.apply(lambda r: scan.is_regular_security(r['Symbol'], r['name'], bool(r['etf']), bool(r['test_issue'])), axis=1)
    uni = uni[uni['keep']].copy()
manual_exclusions = set()
if manual_exclude_path.exists():
    for raw in manual_exclude_path.read_text(encoding='utf-8').splitlines():
        line = raw.strip().upper()
        if not line or line.startswith('#'):
            continue
        manual_exclusions.add(line)
        manual_exclusions.add(line.replace('-', '.'))
        manual_exclusions.add(line.replace('.', '-'))
generated_exclusions = set()
if monthly_excluded_json.exists():
    payload = scan.json.loads(monthly_excluded_json.read_text(encoding='utf-8'))
    for sym in payload.get('generated_symbols', []) or []:
        s = str(sym).strip().upper()
        if not s:
            continue
        generated_exclusions.add(s)
        generated_exclusions.add(s.replace('-', '.'))
        generated_exclusions.add(s.replace('.', '-'))
uni['Symbol'] = uni['Symbol'].astype(str).str.upper()
pre_filter_count = len(uni)
uni = uni[~uni['Symbol'].isin(manual_exclusions | generated_exclusions)].copy().reset_index(drop=True)
if max_symbols and max_symbols > 0:
    uni = uni.head(max_symbols).copy()
all_symbols = uni['Symbol'].tolist()
(artifact_root / 'all_symbols.txt').write_text('\n'.join(all_symbols) + ('\n' if all_symbols else ''), encoding='utf-8')
print(f'Prepared universe: {len(all_symbols)} symbols (pre-filter {pre_filter_count}, manual excludes {len(manual_exclusions)}, generated excludes {len(generated_exclusions)})')
PY

mapfile -t SHARD_SYMBOL_FILES < <("$PYTHON_BIN" - <<'PY'
import os
import sys
from pathlib import Path

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import importlib, os
scan = importlib.import_module(os.environ.get("SCANNER_MODULE", "us_pattern_scan"))  # noqa: E402

artifact_root = Path(os.environ['ARTIFACT_ROOT'])
universe_shards = max(1, int(os.environ.get('UNIVERSE_SHARDS', '1')))
symbols = [line.strip() for line in (artifact_root / 'all_symbols.txt').read_text(encoding='utf-8').splitlines() if line.strip()]
for idx, shard in enumerate(scan.split_into_shards(symbols, universe_shards), start=1):
    path = artifact_root / f'symbols_{idx:02d}.txt'
    path.write_text('\n'.join(shard) + ('\n' if shard else ''), encoding='utf-8')
    print(path)
PY
)

WORKER_DIRS=()
ACTIVE_JOBS=0
FAILURES=0
WORKER_TOTAL="${#SHARD_SYMBOL_FILES[@]}"
export WORKER_TOTAL
for ((i=0; i<WORKER_TOTAL; i++)); do
  WORKER_INDEX=$((i+1))
  WORKER_DIR="$ARTIFACT_ROOT/worker_$(printf '%02d' "$WORKER_INDEX")"
  mkdir -p "$WORKER_DIR"
  WORKER_DIRS+=("$WORKER_DIR")
  SYMBOLS_FILE="${SHARD_SYMBOL_FILES[$i]}"
  (
    export WORKER_INDEX SYMBOLS_FILE WORKER_DIR
    "$PYTHON_BIN" - <<'PY'
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import importlib, os
scan = importlib.import_module(os.environ.get("SCANNER_MODULE", "us_pattern_scan"))  # noqa: E402

worker_index = int(os.environ['WORKER_INDEX'])
worker_total = int(os.environ.get('WORKER_TOTAL', '1'))
worker_dir = Path(os.environ['WORKER_DIR'])
symbols_file = Path(os.environ['SYMBOLS_FILE'])
stderr_path = worker_dir / 'pullback_scan.stderr.log'
original_symbols = [line.strip() for line in symbols_file.read_text(encoding='utf-8').splitlines() if line.strip()]
mapped = {scan.yahoo_symbol(sym): sym for sym in original_symbols}
yahoo_symbols = list(mapped.keys())
stage1_period = os.environ['STAGE1_PERIOD']
stage1_batch = int(os.environ['STAGE1_BATCH'])
stage2_batch = int(os.environ['STAGE2_BATCH'])
# 修（2026-11-10 晚三）：stage2 的周期原来在下面 download_bars 里硬编码 '1y'，
# STAGE2_PERIOD 虽然 export 了但没人读 → workflow 的 stage2_period input 完全不生效。
stage2_period = os.environ.get('STAGE2_PERIOD', '1y')
per_worker_stage2_shards = max(1, int(os.environ['PER_WORKER_STAGE2_SHARDS']))
open(stderr_path, 'w').close()
scan.append_log(str(stderr_path), f"WORKER_START worker={worker_index}/{worker_total} universe={len(yahoo_symbols)} symbols_file={symbols_file.name}")
stage1, miss1 = scan.download_bars(yahoo_symbols, stage1_period, str(stderr_path), batch=stage1_batch, phase=f'WORKER_{worker_index:02d}_STAGE1')
liquid = []
# 2026-11-18 数据门禁（stage1）：20 日均额最少要 20 根有效行情。ROKU/NWE 这种「整段只剩 2 根」的
# 历史断标的，原来会用它算出 20 日均额并被判成有流动性 → 这里先按有效根数挡住，并逐只记进产物。
stage1_short = []
for ys, df in stage1.items():
    x, valid, _dn, _dfl = scan.frame_health(df, str(stderr_path), f'WORKER_{worker_index:02d}_STAGE1 {ys}')
    if valid < scan.MIN_VALID_BARS_STAGE1:
        stage1_short.append({'symbol': ys, 'valid_bars': valid})
        scan.append_log(str(stderr_path), f"WORKER_{worker_index:02d}_STAGE1_DATA_GATE symbol={ys} valid_bars={valid} need={scan.MIN_VALID_BARS_STAGE1} -> 不做流动性判定")
        continue
    avg_dollar_vol_20d = scan.trailing_avg_dollar_volume(x, len(x) - 1, days=20)
    if avg_dollar_vol_20d is not None and avg_dollar_vol_20d >= 20_000_000:
        liquid.append(ys)
stage1_summary = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'worker': worker_index,
    'worker_total': worker_total,
    'universe_total': len(yahoo_symbols),
    'liquid_count': len(liquid),
    'stage1_misses': len(miss1),
    'stage1_data_gated': len(stage1_short),
    'stage1_short_history': stage1_short,
    'liquid_symbols': liquid,
    'universe_source': 'local_cache',
    'stage1_period': stage1_period,
    'stage2_period': stage2_period,
    'stage1_batch': stage1_batch,
    'stage2_batch': stage2_batch,
    'stage2_shards_per_worker': per_worker_stage2_shards,
    'min_valid_bars_stage1': scan.MIN_VALID_BARS_STAGE1,
    'min_valid_bars_stage2': scan.MIN_VALID_BARS_STAGE2,
    'drop_zero_flat_bars': bool(scan.DROP_ZERO_FLAT_BARS),
    'symbols_file': str(symbols_file),
}
(worker_dir / 'worker_stage1.json').write_text(json.dumps(stage1_summary, ensure_ascii=False, indent=2), encoding='utf-8')
scan.append_log(str(stderr_path), f"WORKER_STAGE1_DONE worker={worker_index}/{worker_total} universe={len(yahoo_symbols)} liquid={len(liquid)} misses={len(miss1)} data_gated={len(stage1_short)}")
results = []
long_count = 0
short_count = 0
deep_scan_count = 0
miss2 = set()
shard_summaries = []
data_gated_all = []
for local_shard_idx, shard_symbols in enumerate(scan.split_into_shards(liquid, per_worker_stage2_shards), start=1):
    scan.append_log(str(stderr_path), f"WORKER_STAGE2_SHARD_START worker={worker_index}/{worker_total} shard={local_shard_idx}/{per_worker_stage2_shards} symbols={len(shard_symbols)}")
    stage2_raw, shard_miss = scan.download_bars(shard_symbols, stage2_period, str(stderr_path), batch=stage2_batch, phase=f'WORKER_{worker_index:02d}_STAGE2_SHARD_{local_shard_idx:02d}')
    # 2026-11-18 数据门禁（stage2）：先删「整行 NaN」与「Volume=0 且 O=H=L=C 的补位平 bar」（只删不补），
    # 再要求有效根 ≥ MIN_VALID_BARS_STAGE2（= 判定层自己的 LOOKBACK 170）。被挡掉的记进 data_gated，
    # 与 misses 分开：原来 stage2_misses=0 的产物里看不出「下载成功但没有行情」这一格。
    stage2, gated2 = scan.gate_frames(stage2_raw, stage2_period, str(stderr_path),
                                      f'WORKER_{worker_index:02d}_STAGE2_SHARD_{local_shard_idx:02d}')
    data_gated_all += [{'symbol': k, 'valid_bars': v} for k, v in sorted(gated2.items())]

    # ========== 新增：儲存 stage2 原始資料供視覺分析使用 ==========
    # 注：存的是**门禁后**的帧（与判定器实际吃进去的一致），离线重放才不会拿到脏 bar 去复算。
    import pickle
    stage2_pickle_path = worker_dir / f'shard_{local_shard_idx:02d}_data.pkl'
    with open(stage2_pickle_path, 'wb') as f:
        pickle.dump(stage2, f)
    # ===========================================

    shard_results, shard_long, shard_short = (scan.scan_retest_dataset if os.environ.get('SCANNER_MODULE') == 'retest_scan' else scan.scan_stage2_dataset)(stage2, mapped, str(stderr_path))
    deep_scan_count += len(stage2)
    miss2.update(shard_miss)
    results.extend(shard_results)
    long_count += shard_long
    short_count += shard_short
    shard_summary = {
        'shard': local_shard_idx,
        'input_symbols': len(shard_symbols),
        'downloaded_symbols': len(stage2_raw),
        'scanned_symbols': len(stage2),
        'misses': len(shard_miss),
        'data_gated': len(gated2),
        'candidates': len(shard_results),
        'long_candidates': shard_long,
        'short_candidates': shard_short,
    }
    shard_summaries.append(shard_summary)
    shard_path = worker_dir / f'shard_{local_shard_idx:02d}.json'
    shard_path.write_text(
        json.dumps({
            'generated_at_utc': datetime.now(timezone.utc).isoformat(),
            'summary': shard_summary,
            'deep_scan_count': len(stage2),
            'results': shard_results,
            'miss_symbols': sorted(list(shard_miss)),
            'data_gated_symbols': [{'symbol': k, 'valid_bars': v} for k, v in sorted(gated2.items())],
        }, ensure_ascii=False, indent=2, default=str),
        encoding='utf-8',
    )
    scan.append_log(str(stderr_path), f"WORKER_STAGE2_SHARD_DONE worker={worker_index}/{worker_total} shard={local_shard_idx}/{per_worker_stage2_shards} downloaded={len(stage2_raw)} scanned={len(stage2)} misses={len(shard_miss)} data_gated={len(gated2)} candidates={len(shard_results)}")
worker_result = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'worker': worker_index,
    'worker_total': worker_total,
    'stage1_summary': stage1_summary,
    'deep_scan_count': deep_scan_count,
    'stage2_misses': len(miss2),
    'stage2_data_gated': len(data_gated_all),
    'stage2_data_gated_symbols': data_gated_all,
    'candidate_total': len(results),
    'long_candidates': long_count,
    'short_candidates': short_count,
    'shard_count': len(shard_summaries),
}
(worker_dir / 'result.json').write_text(json.dumps(worker_result, ensure_ascii=False, indent=2), encoding='utf-8')
scan.append_log(str(stderr_path), f"WORKER_DONE worker={worker_index}/{worker_total} deep_scan={deep_scan_count} candidates={len(results)}")
PY
  ) &
  ACTIVE_JOBS=$((ACTIVE_JOBS+1))
  sleep "$WORKER_STAGGER"
  if (( ACTIVE_JOBS >= WORKER_CONCURRENCY )); then
    if ! wait -n; then
      FAILURES=$((FAILURES+1))
    fi
    ACTIVE_JOBS=$((ACTIVE_JOBS-1))
  fi
done

while (( ACTIVE_JOBS > 0 )); do
  if ! wait -n; then
    FAILURES=$((FAILURES+1))
  fi
  ACTIVE_JOBS=$((ACTIVE_JOBS-1))
done

WORKER_DIRS_JOINED="$(printf '%s\n' "${WORKER_DIRS[@]}")"
export WORKER_DIRS_JOINED FAILURES
"$PYTHON_BIN" - <<'PY'
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import importlib, os
scan = importlib.import_module(os.environ.get("SCANNER_MODULE", "us_pattern_scan"))  # noqa: E402


def _list_sort_key(row):
    """榜单排序键（**回调日倒序为主键，同回调日比分数**）。判定器模块自带就用它的
    （us_pattern_scan.list_sort_key），没有就用同口径的本地兜底，免得 SCANNER_MODULE 切走时这里直接 AttributeError。"""
    fn = getattr(scan, 'list_sort_key', None)
    if fn:
        return fn(row)
    return (row.get('_sort_pullback'), float(row.get('score') or 0.0),
            row.get('_sort_event'), row.get('_sort_confirm'))


def _clone_band(row, band_key):
    fn = getattr(scan, 'clone_row_for_liquidity_band', None)
    if fn:
        return fn(row, band_key)
    band_windows = [w for w in (row.get('recent_windows') or []) if w.get('liquidity_band') == band_key]
    if not band_windows:
        return None
    new_row = dict(row)
    new_row['recent_windows'] = band_windows
    new_row['liquidity_band'] = band_key
    new_row['pullback_date'] = band_windows[-1]['representative_date']
    new_row['_sort_pullback'] = band_windows[-1]['representative_date']
    return new_row

worker_dirs = [Path(x) for x in os.environ['WORKER_DIRS_JOINED'].splitlines() if x.strip()]
combined_stage1 = Path(os.environ['COMBINED_STAGE1'])
combined_stderr = Path(os.environ['COMBINED_STDERR'])
json_path = Path(os.environ['JSON_PATH'])

stage1_payloads = []
all_liquid = []
stderr_chunks = []
results = []
miss2 = set()
gated_all = []
shard_summaries = []
long_count = 0
short_count = 0
deep_scan_count = 0
original_symbols = []
original_seen = set()

for worker_dir in worker_dirs:
    stage1_path = worker_dir / 'worker_stage1.json'
    if stage1_path.exists():
        payload = json.loads(stage1_path.read_text(encoding='utf-8'))
        stage1_payloads.append(payload)
        all_liquid.extend(payload.get('liquid_symbols') or [])
        symbols_file = payload.get('symbols_file')
        if symbols_file and Path(symbols_file).exists():
            for sym in Path(symbols_file).read_text(encoding='utf-8').splitlines():
                sym = sym.strip()
                if sym and sym not in original_seen:
                    original_seen.add(sym)
                    original_symbols.append(sym)
    stderr_path = worker_dir / 'pullback_scan.stderr.log'
    if stderr_path.exists():
        stderr_chunks.append(f"===== {worker_dir.name} =====\n" + stderr_path.read_text(encoding='utf-8'))
    worker_name = worker_dir.name
    worker_num = int(worker_name.split('_')[-1]) if '_' in worker_name and worker_name.split('_')[-1].isdigit() else None
    for path in sorted(worker_dir.glob('shard_*.json')):
        payload = json.loads(path.read_text(encoding='utf-8'))
        summary = dict(payload.get('summary') or {})
        summary['worker'] = worker_num
        summary['worker_label'] = worker_name
        summary['local_shard'] = int(summary.get('shard') or 0)
        summary['shard'] = len(shard_summaries) + 1
        shard_summaries.append(summary)
        results.extend(payload.get('results') or [])
        miss2.update(payload.get('miss_symbols') or [])
        gated_all += [{'symbol': d.get('symbol'), 'valid_bars': d.get('valid_bars'),
                       'worker_label': worker_name} for d in (payload.get('data_gated_symbols') or [])]
        deep_scan_count += int(payload.get('deep_scan_count') or 0)
        long_count += int(summary.get('long_candidates') or 0)
        short_count += int(summary.get('short_candidates') or 0)

if not stage1_payloads:
    raise SystemExit('No worker_stage1.json files were produced; cannot aggregate pullback run')

unique_liquid = []
seen = set()
for sym in all_liquid:
    if sym and sym not in seen:
        seen.add(sym)
        unique_liquid.append(sym)

stage1_summary = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'universe_total': sum(int(p.get('universe_total') or 0) for p in stage1_payloads),
    'liquid_count': len(unique_liquid),
    'stage1_misses': sum(int(p.get('stage1_misses') or 0) for p in stage1_payloads),
    'stage1_data_gated': sum(int(p.get('stage1_data_gated') or 0) for p in stage1_payloads),
    'stage1_short_history': [d for p in stage1_payloads for d in (p.get('stage1_short_history') or [])],
    'liquid_symbols': unique_liquid,
    'universe_source': 'local_cache',
    'run_config': {
        'mode': 'vcp-style multi-worker',
        'universe_shards': int(os.environ.get('UNIVERSE_SHARDS', '0') or 0),
        'worker_concurrency': int(os.environ.get('WORKER_CONCURRENCY', '0') or 0),
        'stage1_period': os.environ.get('STAGE1_PERIOD', ''),
        # 2026-11-18 补：聚合段的 run_config 原来**没有 stage2_period**（只有 worker 侧的
        # worker_stage1.json 里有），所以最终 pullback_scan.json 看不到这次实际用的窗口；
        # 窗口现在是 2y，显示层（Discord 页脚）要读它，必须在这里落地。顺带记下判定器模块名。
        'stage2_period': os.environ.get('STAGE2_PERIOD', ''),
        'scanner_module': os.environ.get('SCANNER_MODULE', ''),
        'stage1_batch': int(os.environ.get('STAGE1_BATCH', '0') or 0),
        'stage2_batch': int(os.environ.get('STAGE2_BATCH', '0') or 0),
        'stage2_shards_per_worker': int(os.environ.get('PER_WORKER_STAGE2_SHARDS', '0') or 0),
        'worker_stagger_seconds': float(os.environ.get('WORKER_STAGGER', '0') or 0),
        'max_symbols': os.environ.get('MAX_SYMBOLS', '') or 'all',
        # 2026-11-18 数据门禁回显：读产物就能知道这次用没开门禁、门槛是多少
        'min_valid_bars_stage1': int(os.environ.get('MIN_VALID_BARS_STAGE1', '20') or 20),
        'min_valid_bars_stage2': int(os.environ.get('MIN_VALID_BARS_STAGE2', '170') or 170),
        'drop_zero_flat_bars': os.environ.get('DROP_ZERO_FLAT_BARS', '1') == '1',
    },
    'workers': [
        {
            'worker': int(p.get('worker') or 0),
            'universe_total': int(p.get('universe_total') or 0),
            'liquid_count': int(p.get('liquid_count') or 0),
            'stage1_misses': int(p.get('stage1_misses') or 0),
            'stage1_data_gated': int(p.get('stage1_data_gated') or 0),
        }
        for p in stage1_payloads
    ],
}
combined_stage1.write_text(json.dumps(stage1_summary, ensure_ascii=False, indent=2), encoding='utf-8')
combined_stderr.write_text('\n\n'.join(stderr_chunks), encoding='utf-8')

# 排序口径（2026-11-10 晚三定稿）：**回调日倒序为主键，同回调日比分数**，再事件日/确认日倒序。
# 当晚 M 版一度改成"评分优先"（11-06 的 115 分会排到 11-09 的 62 分前面），用户要求退回。
results.sort(key=_list_sort_key, reverse=True)
# 去重键（2026-11-12 用户定稿，取代原 symbol 单键）：**同一只 + 同一回调日** 只留一条，
# 留分数高的那条；回调日不同的两条（含同一标的做多/做空两条）**都保留**。
# 原口径是 symbol 单键，同一只只留排序第一条 → 多空两条互相吃掉：2026-11-11 那次线上
# 482 条（多 253 + 空 229）被压到 382 条，白丢 100 条（多 44 / 空 56），且丢的是分数低的那条。
# 上面 results 已按「回调日倒序 → 分数降序」排好（L412），所以同一 (symbol, 回调日)
# 第一次出现的就是分数最高那条 → 这里不需要再比分数。
# 注：去重在**分带之前**，用的是未分带的 pullback_date；_clone_band(L316) 之后才会把
#     pullback_date 覆写成该带的 representative_date。2026-11-11 那批 100 只双命里
#     未分带同日 0 只、分带后同一条带内显示同日也是 0 只，两个口径今天不冲突。
deduped = []
seen_pairs = set()
for row in results:
    key = (row['symbol'], row.get('pullback_date', ''))
    if key in seen_pairs:
        continue
    deduped.append(row)
    seen_pairs.add(key)

# 修（2026-11-11 第三轮 review）：这里原来把每个 worker 写的 shard_*_data.pkl 全部
# pickle.load 进 stage2_data，但**整个文件后面再没有任何一处用到 stage2_data** ——
# 视觉分析（nvidia_vision_analyzer）2026-11-07 已从流程移除，它是这份数据的唯一消费者。
# 于是每次运行都白把全市场 stage2（每只一根 DataFrame，最多 ~2500 只 × 170 根 OHLCV）
# 读进聚合进程的内存，峰值白涨一截，还拖慢聚合步。删掉这段读。
# 注：worker 侧仍然写 shard_*_data.pkl（那是 artifact 里的离线回放素材，
# shelf_scan.py --local-data 能直接吃这份 pickle），只是聚合步不再把它读回来。

# 视觉分析（nvidia_vision_analyzer）已按用户 2026-11-07 要求从流程移除：
#   该模块不在纯净包内，之前每次运行都会 print「Visual analysis error: No module named ...」，
#   且它只做 top20 的 final_score 覆写，对最终榜单排序没有实质作用。

# ---- 入榜过滤（2026-11-18 用户定案，两条）----
# ① 下限：分 ≥ score_min、共振 ≥ conf_min。数值由**各判定器模块自报**（get_list_filters 钩子），
#    没实现钩子的模块（us_pattern_scan / shelf_scan）不过滤 —— 它们的分数尺度跟 retest_scan 不同，
#    不能在这里硬写 80。位置放在「切前十之前」而不是判定层：
#    results / deduped 与 shard_*.json 里的候选池一字不动，所以 Excel 明细（读 shard）和
#    examples/backtest_history.py 的样本仍是全量，只有榜单受下限约束。
# ② 同一天同一只只留分高的一侧：_clone_band(L316) 会把 pullback_date 覆写成该带的 representative_date，
#    于是分带前回調日不同的两条（同一只同时有做多/做空两条时最常见）会在同一带里显示成同一天
#    （实测 run 44092117252：20M-50M 两张榜同时出现 BELFB 做多 100 / BELFB 做空 119、
#     BATRK 做多 100 / BATRK 做空 106.6）。所以在带内再按 (symbol, 回調日) 去一次重。
#    上面已按「回調日倒序 → 分数降序」排好（L412 + 带内 sort），每个 key 第一次出现的就是分数最高那条。
_fl = getattr(scan, 'get_list_filters', None)
_touch_max = 0
try:
    _flt = _fl() if callable(_fl) else (0.0, 0)
    _score_min, _conf_min = float(_flt[0]), int(_flt[1])
    # 2026-11-18 晚3 第三位：做空「第 N 次回抽接近 200 天线」的上限（0 = 不限制）。
    #   只在做空行上有值：s200_touch_count 由 retest_scan 在真实帧上数簇得出，且只在
    #   「收盘在 SMA200 下方」时才非空 → 这里不用再判方向/位置。老模块只返两个值 → 按不限制处理。
    _touch_max = int(_flt[2]) if len(_flt) > 2 else 0
except Exception:
    _score_min, _conf_min, _touch_max = 0.0, 0, 0


def _touch_gate_hits(row):
    c = row.get('s200_touch_count')
    return bool(_touch_max) and c is not None and int(c) > _touch_max


def _admits(row):
    if _score_min and float(row.get('score') or 0.0) < _score_min:
        return False
    if _conf_min and int(row.get('hit_confluence') or 0) < _conf_min:
        return False
    if _touch_gate_hits(row):
        return False
    return True


def _band_dedup(rows):
    keep, seen_pairs = [], set()
    for row in rows:
        key = (row['symbol'], str(row.get('pullback_date', '')))
        if key in seen_pairs:
            continue
        seen_pairs.add(key)
        keep.append(row)
    return keep


ranked = [row for row in deduped if _admits(row)]

top10 = ranked[:10]
top10_long = [row for row in ranked if row['direction'] == '做多'][:10]
top10_short = [row for row in ranked if row['direction'] == '做空'][:10]

band_rows_20m_to_50m = []
band_rows_50m_plus = []
for row in ranked:
    row_20m_to_50m = _clone_band(row, '20m_to_50m')
    row_50m_plus = _clone_band(row, '50m_plus')
    if row_20m_to_50m:
        band_rows_20m_to_50m.append(row_20m_to_50m)
    if row_50m_plus:
        band_rows_50m_plus.append(row_50m_plus)

band_rows_20m_to_50m.sort(key=_list_sort_key, reverse=True)
band_rows_50m_plus.sort(key=_list_sort_key, reverse=True)
band_rows_20m_to_50m = _band_dedup(band_rows_20m_to_50m)
band_rows_50m_plus = _band_dedup(band_rows_50m_plus)

top10_long_20m_to_50m = [row for row in band_rows_20m_to_50m if row['direction'] == '做多'][:10]
top10_short_20m_to_50m = [row for row in band_rows_20m_to_50m if row['direction'] == '做空'][:10]
top10_long_50m_plus = [row for row in band_rows_50m_plus if row['direction'] == '做多'][:10]
top10_short_50m_plus = [row for row in band_rows_50m_plus if row['direction'] == '做空'][:10]

out = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'data_sources': [
        'Nasdaq Trader 月更股票池快取（含 Yahoo-friendly universe filter）',
        'Yahoo Finance / yfinance 日線 OHLCV',
        '回調日過去20個交易日平均交易額分組（2000萬-5000萬美元；5000萬美元以上）',
    ],
    'universe_total': int(len(original_symbols)),
    'liquid_count': int(len(unique_liquid)),
    'deep_scan_count': int(deep_scan_count),
    'stage1_misses': int(stage1_summary['stage1_misses']),
    'stage2_misses': int(len(miss2)),
    # 2026-11-18：门禁挡掉的标的（下载成功但行情不够）单列，不混进 misses
    'stage1_data_gated': int(stage1_summary['stage1_data_gated']),
    'stage2_data_gated': int(len(gated_all)),
    'data_gated_symbols': gated_all,
    'candidate_total': int(len(results)),
    'long_candidates': int(long_count),
    'short_candidates': int(short_count),
    'stderr_log': str(combined_stderr),
    'artifact_dir': str(Path(os.environ['ARTIFACT_ROOT'])),
    'shard_count': len(shard_summaries),
    'shards': shard_summaries,
    'run_config': stage1_summary['run_config'],
    # 2026-11-18：把入榜过滤的实际取值写进产物，免得事后看榜单对不上候选池（候选池是全量）。
    'list_filters': {'score_min': float(_score_min), 'conf_min': int(_conf_min),
                     'band_dedup_key': '(symbol, pullback_date)',
                     's200_touch_list_max': int(_touch_max),
                     's200_touch_excluded_rows': int(sum(1 for row in deduped if _touch_gate_hits(row))),
                     'pool_rows': int(len(deduped)), 'ranked_rows': int(len(ranked))},
    'worker_stage1_summaries': stage1_summary['workers'],
    'top10': top10,
    'top10_long': top10_long,
    'top10_short': top10_short,
    'top10_long_20m_to_50m': top10_long_20m_to_50m,
    'top10_short_20m_to_50m': top10_short_20m_to_50m,
    'top10_long_50m_plus': top10_long_50m_plus,
    'top10_short_50m_plus': top10_short_50m_plus,
}
json_path.write_text(json.dumps(out, ensure_ascii=False, indent=2, default=str), encoding='utf-8')
print(json.dumps({
    'worker_count': len(worker_dirs),
    'worker_failures': int(os.environ.get('FAILURES', '0') or 0),
    'combined_stage1': str(combined_stage1),
    'combined_stderr': str(combined_stderr),
    'json_path': str(json_path),
}, ensure_ascii=False, indent=2))
PY

JSON_FINAL_PATH="$FINAL_DIR/pullback_scan.json"
MD_FINAL_PATH="$FINAL_DIR/pullback_scan.md"
cp "$JSON_PATH" "$JSON_FINAL_PATH"
"$PYTHON_BIN" "$ROOT_DIR/scripts/render_report.py" "$JSON_FINAL_PATH" "$MD_FINAL_PATH"
cp "$MD_FINAL_PATH" "$MD_PATH"

printf '\n\n---\n產物目錄：%s\n最終輸出目錄：%s\nMarkdown：%s\nJSON：%s\n日誌：%s\n合併stage1：%s\nWorker 目錄：%s\n' \
  "$RUN_DIR" "$FINAL_DIR" "$MD_FINAL_PATH" "$JSON_FINAL_PATH" "$COMBINED_STDERR" "$COMBINED_STAGE1" "$ARTIFACT_ROOT"
