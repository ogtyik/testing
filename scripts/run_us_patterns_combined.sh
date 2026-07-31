#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
OUT_DIR="${OUT_DIR:-$ROOT_DIR/output}"
PYTHON_BIN="${HERMES_SCAN_PYTHON:-python}"
mkdir -p "$OUT_DIR"
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
RUN_DIR="$OUT_DIR/$STAMP"
ARTIFACT_ROOT="$RUN_DIR/artifacts"
FINAL_DIR="$RUN_DIR/final"
COMBINED_DIR="$RUN_DIR/combined_inputs"
COMBINED_STAGE1="$COMBINED_DIR/liquid_symbols.json"
COMBINED_SHARD_DIR="$COMBINED_DIR/stage2"
COMBINED_STDERR="$RUN_DIR/pullback_scan.stderr.log"
mkdir -p "$ARTIFACT_ROOT" "$FINAL_DIR" "$COMBINED_DIR" "$COMBINED_SHARD_DIR"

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

UNIVERSE_SHARDS="${HERMES_SCAN_UNIVERSE_SHARDS:-18}"
WORKER_CONCURRENCY="${HERMES_SCAN_WORKER_CONCURRENCY:-6}"
PER_WORKER_STAGE2_SHARDS="${HERMES_SCAN_STAGE2_SHARDS_PER_WORKER:-1}"
STAGE1_BATCH="${HERMES_SCAN_STAGE1_BATCH:-120}"
STAGE2_BATCH="${HERMES_SCAN_STAGE2_BATCH:-100}"
STAGE1_PERIOD="${HERMES_SCAN_STAGE1_PERIOD:-20d}"
WORKER_STAGGER="${HERMES_SCAN_WORKER_STAGGER:-0.5}"
MAX_SYMBOLS="${HERMES_SCAN_MAX_SYMBOLS:-}"
export ROOT_DIR OUT_DIR RUN_DIR ARTIFACT_ROOT FINAL_DIR COMBINED_DIR COMBINED_STAGE1 COMBINED_SHARD_DIR COMBINED_STDERR
export NASDAQ_LISTED_CACHE OTHER_LISTED_CACHE US_SYMBOLS_CACHE MONTHLY_EXCLUDED_JSON MANUAL_EXCLUDE_PATH UNIVERSE_SHARDS WORKER_CONCURRENCY PER_WORKER_STAGE2_SHARDS STAGE1_BATCH STAGE2_BATCH STAGE1_PERIOD WORKER_STAGGER MAX_SYMBOLS

"$PYTHON_BIN" - <<'PY'
import os
import sys
from pathlib import Path

root = Path(os.environ['ROOT_DIR'])
sys.path.insert(0, str(root))
import us_pattern_scan as scan  # noqa: E402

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
import us_pattern_scan as scan  # noqa: E402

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
import us_pattern_scan as scan  # noqa: E402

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
per_worker_stage2_shards = max(1, int(os.environ['PER_WORKER_STAGE2_SHARDS']))
open(stderr_path, 'w').close()
scan.append_log(str(stderr_path), f"WORKER_START worker={worker_index}/{worker_total} universe={len(yahoo_symbols)} symbols_file={symbols_file.name}")
stage1, miss1 = scan.download_bars(yahoo_symbols, stage1_period, str(stderr_path), batch=stage1_batch, phase=f'WORKER_{worker_index:02d}_STAGE1')
liquid = []
for ys, df in stage1.items():
    x = df.dropna(subset=['Close', 'Volume']).reset_index(drop=True)
    if len(x) == 0:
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
    'liquid_symbols': liquid,
    'universe_source': 'local_cache',
    'stage1_period': stage1_period,
    'stage1_batch': stage1_batch,
    'stage2_batch': stage2_batch,
    'stage2_shards_per_worker': per_worker_stage2_shards,
    'symbols_file': str(symbols_file),
}
(worker_dir / 'worker_stage1.json').write_text(json.dumps(stage1_summary, ensure_ascii=False, indent=2), encoding='utf-8')
scan.append_log(str(stderr_path), f"WORKER_STAGE1_DONE worker={worker_index}/{worker_total} universe={len(yahoo_symbols)} liquid={len(liquid)} misses={len(miss1)}")
args = SimpleNamespace(shards=per_worker_stage2_shards, stage2_batch=stage2_batch)
stage2_payload = scan.run_stage2_shards(liquid, mapped, args, str(stderr_path), worker_dir)
worker_result = {
    'generated_at_utc': datetime.now(timezone.utc).isoformat(),
    'worker': worker_index,
    'worker_total': worker_total,
    'stage1_summary': stage1_summary,
    'deep_scan_count': stage2_payload['deep_scan_count'],
    'stage2_misses': len(stage2_payload['miss2']),
    'candidate_total': len(stage2_payload['results']),
    'long_candidates': stage2_payload['long_count'],
    'short_candidates': stage2_payload['short_count'],
    'shard_count': len(stage2_payload['shard_summaries']),
}
(worker_dir / 'result.json').write_text(json.dumps(worker_result, ensure_ascii=False, indent=2), encoding='utf-8')
scan.append_log(str(stderr_path), f"WORKER_DONE worker={worker_index}/{worker_total} deep_scan={stage2_payload['deep_scan_count']} candidates={len(stage2_payload['results'])}")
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
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

worker_dirs = [Path(x) for x in os.environ['WORKER_DIRS_JOINED'].splitlines() if x.strip()]
combined_stage1 = Path(os.environ['COMBINED_STAGE1'])
combined_shard_dir = Path(os.environ['COMBINED_SHARD_DIR'])
combined_stderr = Path(os.environ['COMBINED_STDERR'])
combined_shard_dir.mkdir(parents=True, exist_ok=True)

stage1_payloads = []
all_liquid = []
for worker_dir in worker_dirs:
    stage1_path = worker_dir / 'worker_stage1.json'
    if stage1_path.exists():
        payload = json.loads(stage1_path.read_text(encoding='utf-8'))
        stage1_payloads.append(payload)
        all_liquid.extend(payload.get('liquid_symbols') or [])

if not stage1_payloads:
    raise SystemExit('No worker_stage1.json files were produced; cannot aggregate fake-breakout run')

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
    'liquid_symbols': unique_liquid,
    'universe_source': 'local_cache',
    'run_config': {
        'mode': 'vcp-style multi-worker',
        'universe_shards': int(os.environ.get('UNIVERSE_SHARDS', '0') or 0),
        'worker_concurrency': int(os.environ.get('WORKER_CONCURRENCY', '0') or 0),
        'stage1_period': os.environ.get('STAGE1_PERIOD', ''),
        'stage1_batch': int(os.environ.get('STAGE1_BATCH', '0') or 0),
        'stage2_batch': int(os.environ.get('STAGE2_BATCH', '0') or 0),
        'stage2_shards_per_worker': int(os.environ.get('PER_WORKER_STAGE2_SHARDS', '0') or 0),
        'worker_stagger_seconds': float(os.environ.get('WORKER_STAGGER', '0') or 0),
        'max_symbols': os.environ.get('MAX_SYMBOLS', '') or 'all',
    },
    'workers': [
        {
            'worker': int(p.get('worker') or 0),
            'universe_total': int(p.get('universe_total') or 0),
            'liquid_count': int(p.get('liquid_count') or 0),
            'stage1_misses': int(p.get('stage1_misses') or 0),
        }
        for p in stage1_payloads
    ],
}
combined_stage1.write_text(json.dumps(stage1_summary, ensure_ascii=False, indent=2), encoding='utf-8')

shard_counter = 0
stderr_chunks = []
for worker_dir in worker_dirs:
    stderr_path = worker_dir / 'pullback_scan.stderr.log'
    if stderr_path.exists():
        stderr_chunks.append(f"===== {worker_dir.name} =====\n" + stderr_path.read_text(encoding='utf-8'))
    worker_name = worker_dir.name
    worker_num = int(worker_name.split('_')[-1]) if '_' in worker_name and worker_name.split('_')[-1].isdigit() else None
    for path in sorted(worker_dir.glob('shard_*.json')):
        shard_counter += 1
        target = combined_shard_dir / f'shard_{shard_counter:02d}.json'
        payload = json.loads(path.read_text(encoding='utf-8'))
        summary = dict(payload.get('summary') or {})
        local_shard = int(summary.get('shard') or 0)
        summary['worker'] = worker_num
        summary['worker_label'] = worker_name
        summary['local_shard'] = local_shard
        summary['shard'] = shard_counter
        payload['summary'] = summary
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')

combined_stderr.write_text('\n\n'.join(stderr_chunks), encoding='utf-8')
print(json.dumps({
    'worker_count': len(worker_dirs),
    'worker_failures': int(os.environ.get('FAILURES', '0') or 0),
    'combined_shards': shard_counter,
    'combined_stage1': str(combined_stage1),
    'combined_stderr': str(combined_stderr),
}, ensure_ascii=False, indent=2))
PY

"$PYTHON_BIN" "$ROOT_DIR/scripts/aggregate_pattern_reports.py" \
  --stage1 "$COMBINED_STAGE1" \
  --shard-dir "$COMBINED_SHARD_DIR" \
  --stderr-path "$COMBINED_STDERR" \
  --output-dir "$FINAL_DIR" \
  --universe-source local_cache

printf '\n\n---\n產物目錄：%s\n最終輸出：%s\n合併Markdown：%s\n基底JSON：%s\n假突破JSON：%s\n破底翻JSON：%s\n合併stage1：%s\n合併stderr：%s\nWorker 目錄：%s\n' \
  "$RUN_DIR" "$FINAL_DIR" "$FINAL_DIR/us_patterns_combined.md" "$FINAL_DIR/pullback_scan.json" "$FINAL_DIR/us_false_breakout.json" "$FINAL_DIR/us_breakdown_reclaim.json" "$COMBINED_STAGE1" "$COMBINED_STDERR" "$ARTIFACT_ROOT"
